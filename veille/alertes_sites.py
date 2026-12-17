"""Alertes près des sites, par compte (v0.100, plan P0 du 15/12/2026, ligne 9) : règles communes et envoi par e-mail.

Chaque utilisateur validé règle, dans « Mon compte » → Préférences → « Alertes près de mes sites » :
- l'envoi par e-mail : profiles.prefs.site_alerts = "email" ; absent ou "off" = aucun e-mail (réglage par défaut) ;
- la gravité minimale : prefs.site_alert_min = 2, 3 ou 4 ; absente : 3, ou 4 si la gravité minimale générale est « critique » ;
- les familles de risque : prefs.site_alert_groups (clés de model.GROUPS) ; absente ou vide = toutes.
Les deux derniers réglages valent aussi pour Teams, Slack et le webhook (veille/webhooks.py), qui appellent select().
Un point d'intérêt garde en plus ses propres catégories et sa propre gravité minimale : la règle la plus stricte l'emporte.

Bruit : un événement n'est envoyé qu'une fois par compte ; un e-mail regroupe tout ce qui est nouveau ; au plus un e-mail
par heure, sauf événement critique. Activation : pas de rattrapage des événements passés. Panne du serveur d'envoi :
nouvel essai pendant 6 h.

RGPD : lit seulement l'e-mail, les préférences, les sites et les trajets des comptes volontaires (clé SUPABASE_SERVICE_KEY,
robot en ligne uniquement). Ni adresse, ni site, ni compte dans le journal (public) ou dans la mémoire du robot (empreintes).
Le message cite le nom des sites, jamais celui de la personne. Ne fait jamais échouer la collecte.
"""
import hashlib
import os
import smtplib
import time
from datetime import datetime, timedelta, timezone
from html import escape
from urllib.parse import quote

from . import brief_mail
from .config import secret
from .coordination import EMAIL_RE, PARIS, SITE, Base
from .model import CATEGORIES, GROUPS, SEVERITY, parse_iso

FIRST_SEEN = timedelta(hours=6)    # une alerte non partie (panne, attente) est retentée pendant 6 h
MAX_AGE = timedelta(hours=24)      # fait plus ancien découvert aujourd'hui : dans la synthèse, pas en alerte
KEEP_IDS = timedelta(days=3)
PAUSE = timedelta(minutes=55)      # entre deux e-mails d'un compte, sauf événement critique (robot toutes les 30 min)
MAX_ITEMS = 10
MAX_PER_RUN = 50                   # offre gratuite de Brevo : 300 e-mails par jour, tous usages confondus
TIME_BUDGET_S = 60
PATH = ("profiles?select=id,email,prefs,sites,corridors&status=eq.approved"
        "&prefs-%3E%3Esite_alerts=eq.email&order=id&limit=1000")

TXT = {
    "fr": {"alert1": "Alerte près de {s}", "alertn": "{n} alertes près de vos sites", "more": "+ {n} autre(s) sur la carte",
           "open": "Ouvrir la carte",
           "stop": "Vous recevez cet e-mail parce que vous avez demandé les alertes près de vos sites dans « Mon compte ». "
                   "Régler ou arrêter :",
           "warn": "Outil d'aide à la décision – informations non exhaustives, à vérifier."},
    "en": {"alert1": "Alert near {s}", "alertn": "{n} alerts near your sites", "more": "+ {n} more on the map",
           "open": "Open the map",
           "stop": "You receive this e-mail because you asked for alerts near your sites in “My account”. Change or stop:",
           "warn": "Decision-support tool – information is not exhaustive and must be verified."}}
COLORS = {1: "#5b7a99", 2: "#b98900", 3: "#c8560b", 4: "#a3201f"}


# ------------------------------------------------------------------ choix des événements
def rules(prefs):
    """(gravité minimale, familles ou None pour toutes) du compte ; un réglage inconnu est ignoré."""
    prefs = prefs or {}
    floor = {"2": 2, "3": 3, "4": 4}.get(str(prefs.get("site_alert_min"))) or (4 if str(prefs.get("alert_min_severity")) == "4" else 3)
    groups = prefs.get("site_alert_groups")
    return floor, {g for g in groups if isinstance(g, str) and g in GROUPS} or None if isinstance(groups, list) else None


def select(profile, events, start, seen, now):
    """Nouveaux événements à signaler près des sites du compte, les plus graves et les plus proches d'abord :
    [(événement, (distance, nom du site))]. `start` : début de la surveillance ; `seen(id)` : déjà envoyé à ce compte ?"""
    sites = brief_mail.places(profile)
    floor, groups = rules(profile.get("prefs"))
    start, out = max(start, now - FIRST_SEEN), []
    for e in events if sites else []:
        if e["severity"] < floor or (groups and CATEGORIES.get(e.get("category"), {}).get("group") not in groups) \
                or e.get("confidence") == "low" or (e.get("verified") or {}).get("status") == "false" \
                or brief_mail.doubtful(e) or parse_iso(e.get("first_seen") or e["date"]) < start \
                or parse_iso(e["date"]) < now - MAX_AGE or seen(e["id"]):
            continue
        hit = brief_mail.nearest(e, sites)
        if hit:
            out.append((e, hit))
    return sorted(out, key=lambda x: (-x[0]["severity"], x[1][0]))


# ------------------------------------------------------------------ message
def message(hits, lang, limit=MAX_ITEMS):
    """Message commun à l'e-mail et aux webhooks : {type, lang, title, text, url, sections}."""
    tr, items = TXT[lang], []
    for e, (km, site) in hits[:limit]:
        cat = CATEGORIES.get(e.get("category"), {}).get(lang, e.get("category") or "")
        detail = [brief_mail.TXT[lang]["km"].format(n=round(km), s=site or "?"), SEVERITY[e["severity"]][lang], cat, e.get("place"),
                  f"{parse_iso(e['date']).astimezone(PARIS):%d/%m %H:%M}"]
        items.append({"title": " ".join(str(e.get(f"title_{lang}") or e["title"]).split())[:200],
                      "detail": " · ".join(d for d in detail if d), "url": f"{SITE}/?e={quote(e['id'], safe='')}",
                      "id": e["id"], "severity": e["severity"], "category": e.get("category"), "country": e.get("country"),
                      "date": e["date"], "lat": e.get("lat"), "lon": e.get("lon"), "site": site, "distance_km": round(km, 1)})
    title = tr["alert1"].format(s=hits[0][1][1] or "?") if len(hits) == 1 else tr["alertn"].format(n=len(hits))
    more = tr["more"].format(n=len(hits) - limit) if len(hits) > limit else ""
    return {"type": "alert", "lang": lang, "title": title, "text": "", "url": items[0]["url"] if len(hits) == 1 else f"{SITE}/",
            "sections": [{"title": "", "items": items, "more": more}]}


def email(msg):
    """(objet, texte, html) ; tout texte venu des données est échappé dans la version HTML."""
    tr, stop, sec = TXT[msg["lang"]], f"{SITE}/compte.html#alertes-sites", msg["sections"][0]
    items, more = sec["items"], sec["more"]
    text = [f"Angor Intelligence – {msg['title']}", ""] + [f"• {i['title']}\n  {i['detail']}\n  {i['url']}" for i in items]
    html = [f'<h1 style="font-size:19px;margin:0 0 14px">{escape(msg["title"])}</h1>']
    for i in items:
        html.append(f'<p style="margin:0 0 10px;padding-left:10px;border-left:4px solid {COLORS.get(i["severity"], COLORS[1])}">'
                    f'<a href="{escape(i["url"])}" style="color:#13263d;font-weight:600;text-decoration:none">{escape(i["title"])}</a><br>'
                    f'<span style="color:#5b6478;font-size:13px">{escape(i["detail"])}</span></p>')
    if more:
        text.append(more)
        html.append(f'<p style="color:#5b6478;font-size:13px">{escape(more)}</p>')
    text += ["", f"{tr['open']} : {msg['url']}", "", f"{tr['stop']} {stop}", tr["warn"]]
    html.append(f'<p style="margin:20px 0"><a href="{escape(msg["url"])}" style="display:inline-block;padding:10px 16px;border-radius:6px;'
                f'background:#13263d;color:#fff;text-decoration:none;font-weight:600">{escape(tr["open"])}</a></p>'
                f'<p style="color:#5b6478;font-size:12px">{escape(tr["stop"])} <a href="{stop}" style="color:#5b6478">{stop}</a><br>'
                f'{escape(tr["warn"])}</p>')
    doc = (f'<!doctype html><html lang="{msg["lang"]}"><body style="margin:0;background:#fff"><div style="font:15px/1.5 Arial,sans-serif;'
           f'color:#1d2433;max-width:640px;padding:16px">{"".join(html)}</div></body></html>')
    title = " ".join(msg["title"].split())     # un nom de site ne peut pas ajouter de ligne à l'en-tête du message
    subject = f"[Angor] {title}" + (f" – {items[0]['title']}" if len(items) == 1 and not more else "")
    return subject[:200], "\n".join(text), doc


# ------------------------------------------------------------------ envoi par e-mail
def sig(*parts):
    """Empreinte courte : la mémoire du robot ne contient ni compte, ni adresse, ni événement lié à un compte."""
    return hashlib.sha256(":".join(("site", *map(str, parts))).encode()).hexdigest()[:16]


def _stamp(now):
    return now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def due(profile, events, mem, uid, now):
    """Événements à envoyer maintenant à ce compte ; liste vide si le dernier e-mail date de moins d'une heure et que rien
    n'est critique (ils partiront groupés au passage suivant)."""
    hits = select(profile, events, parse_iso(mem["since"]), lambda i: sig(uid, i) in mem["ids"], now)
    wait = mem.get("last") and parse_iso(mem["last"]) > now - PAUSE
    return [] if wait and not any(e["severity"] >= 4 for e, _ in hits) else hits


def run(events, store, settings, log=print, now=None, base=None, smtp=None):
    """Point d'entrée appelé par collecte.py. Renvoie {asked, sent, failed}, ou None si rien n'était possible."""
    now = now or datetime.now(timezone.utc)
    host, sender = secret("SMTP_HOST"), secret("SMTP_FROM") or secret("SMTP_USER")
    if base is None:
        url, key = ((settings.get("accounts") or {}).get("supabase_url") or "").rstrip("/"), secret("SUPABASE_SERVICE_KEY")
        # robot en ligne seulement : une collecte lancée sur un PC a une autre mémoire et enverrait tout en double
        if not (url and key and os.environ.get("VS_PUBLIC") == "1"):
            return None
        base = Base(url, key)
    if not (host and sender):
        return None
    try:
        profiles = base.get(PATH)
    except Exception as exc:
        log(f"  Alertes près des sites : comptes illisibles ({type(exc).__name__})")
        return None
    known = store.setdefault("state", {}).setdefault("site_alerts", {})
    keys = {sig("compte", p["id"]) for p in profiles}
    for k in [k for k in known if k not in keys]:     # compte supprimé ou alertes arrêtées : plus aucune trace
        del known[k]
    out, t0, server, left = {"asked": len(profiles), "sent": 0, "failed": 0}, time.monotonic(), None, 0
    for p in profiles:     # tous les comptes commencent leur surveillance maintenant, même si le temps manque ensuite
        mem = known.setdefault(sig("compte", p["id"]), {"since": _stamp(now), "ids": {}, "last": None})
        mem["ids"] = {i: v for i, v in mem["ids"].items() if parse_iso(v) > now - KEEP_IDS}
    # les comptes jamais servis ou servis il y a le plus longtemps d'abord : les plafonds ne lèsent pas toujours les mêmes
    queue = sorted(profiles, key=lambda p: known[sig("compte", p["id"])]["last"] or "")
    try:
        for n, p in enumerate(queue):
            if out["sent"] >= MAX_PER_RUN or time.monotonic() - t0 > TIME_BUDGET_S:
                left = len(queue) - n
                break
            if not EMAIL_RE.match(str(p.get("email") or "")):
                continue
            uid = sig("compte", p["id"])
            mem = known[uid]
            try:
                hits = due(p, events, mem, uid, now)
                if not hits:
                    continue
                lang = "en" if (p.get("prefs") or {}).get("lang") == "en" else "fr"
                mail = brief_mail._message(sender, p["email"], *email(message(hits, lang)))
                mail.replace_header("List-Unsubscribe", f"<{SITE}/compte.html#alertes-sites>")
            except Exception as exc:     # compte aux données inattendues : les autres sont servis quand même
                out["failed"] += 1
                log(f"  Alertes près des sites : contenu impossible pour un compte ({type(exc).__name__})")
                continue
            if server is None:
                server = (smtp or smtplib.SMTP)(host, int(secret("SMTP_PORT") or 587), timeout=30)
                server.starttls()
                if secret("SMTP_USER"):
                    server.login(secret("SMTP_USER"), secret("SMTP_PASSWORD") or "")
            try:
                server.send_message(mail)
                out["sent"] += 1
            except smtplib.SMTPRecipientsRefused:     # adresse refusée : pas de nouvel essai pour ces événements
                out["failed"] += 1
            mem["last"] = _stamp(now)
            mem["ids"].update({sig(uid, e["id"]): _stamp(now) for e, _ in hits})
    except Exception as exc:     # serveur d'envoi injoignable : rien n'est marqué, nouvel essai au prochain passage
        out["failed"] += 1
        log(f"  Alertes près des sites : envoi interrompu ({type(exc).__name__})")   # jamais le détail : il peut citer une adresse
    finally:
        if server is not None:
            try:
                server.quit()
            except Exception:     # connexion déjà fermée
                pass
    if profiles:
        log(f"  Alertes près des sites par e-mail : {out['asked']} compte(s) volontaire(s) · {out['sent']} envoyé(s) · "
            f"{out['failed']} échec(s)" + (f" · {left} au prochain passage" if left else ""))
    return out
