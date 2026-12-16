"""Alertes de seuil sur les pays suivis (v0.85, plan P0 du 15/12/2026, ligne 13 ; idée reprise de World Monitor).

Chaque utilisateur validé peut demander, dans « Mon compte » → Préférences, d'être prévenu sans attendre la synthèse quand,
dans un de ses pays suivis ou un pays de ses sites (même liste que « Mon briefing ») :
1. le niveau de risque change (montée ou baisse), confirmé sur CONFIRM_RUNS passages de suite pour ne pas alerter sur un
   aller-retour de quelques minutes ;
2. la tendance passe « en hausse » (indice de stabilité Pulse en baisse d'au moins 3 points sur 7 jours, même règle que la
   carte, trendOf dans docs/app.js), avec une hystérésis : nouvelle alerte seulement après un retour à -1 ou plus.
profiles.prefs.threshold_alerts = "email" | "webhook" | "both" ; absent ou "off" = rien (réglage par défaut).
Le webhook est celui de « Teams, Slack, webhook » (veille/webhooks.py, v0.83) : ses messages sont ajoutés là-bas.

Détection une seule fois par passage pour tous les pays (store["state"]["seuils"]) ; premier passage : mémoire initialisée
sans alerte. Chaque compte reçoit au plus un message par passage, regroupant les changements des 24 dernières heures pas
encore envoyés (empreintes seulement dans la mémoire du robot, jamais d'identifiant ni d'adresse). Robot en ligne
seulement ; sans clé, sans serveur d'envoi ou sans volontaire : ne fait rien. Ne fait jamais échouer la collecte.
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
from .coordination import EMAIL_RE, SITE, Base
from .model import RISK_LEVELS, parse_iso

CONFIRM_RUNS = 2              # passages de suite au nouveau niveau avant d'alerter (≈ 1 heure)
TREND_UP, TREND_REARM = -3, -1
WINDOW = timedelta(hours=24)  # changements proposés à un compte (rattrapage d'un envoi en panne, d'une préférence récente)
KEEP = timedelta(days=3)
MAX_ITEMS = 10
MAX_PER_RUN = 100             # offre gratuite de Brevo : 300 e-mails par jour, tous usages confondus
TIME_BUDGET_S = 60
CHANNELS = {"email": ("email",), "webhook": ("webhook",), "both": ("email", "webhook")}
PATH = ("profiles?select=id,email,prefs,sites,corridors&status=eq.approved"
        "&prefs-%3E%3Ethreshold_alerts=in.(email,both)&order=id&limit=1000")

TXT = {
    "fr": {"title1": "{c} : {w}", "titlen": "{n} changements dans vos pays suivis",
           "level_up": "risque en hausse : niveau {a} → {b} ({l})",
           "level_down": "risque en baisse : niveau {a} → {b} ({l})", "trend": "tendance en hausse : stabilité {d:+d} points en 7 jours",
           "open": "Ouvrir la fiche pays",
           "stop": "Vous recevez cet e-mail parce que vous avez demandé les alertes de seuil dans « Mon compte ». Arrêter :",
           "warn": "Outil d'aide à la décision – informations non exhaustives, à vérifier."},
    "en": {"title1": "{c}: {w}", "titlen": "{n} changes in your followed countries", "level_up": "risk rising: level {a} → {b} ({l})",
           "level_down": "risk easing: level {a} → {b} ({l})", "trend": "trend rising: stability {d:+d} points over 7 days",
           "open": "Open the country page",
           "stop": "You receive this e-mail because you asked for threshold alerts in “My account”. Stop:",
           "warn": "Decision-support tool – information is not exhaustive and must be verified."}}


def _stamp(now):
    return now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ détection, une fois par passage
def detect(country_risk, pulse, state, now):
    """Met à jour la mémoire et renvoie les changements nouveaux de ce passage :
    [{"id", "iso", "kind": "level" | "trend", "from", "to", "d7", "at"}]."""
    mem = state.setdefault("seuils", {})
    known, found = mem.setdefault("countries", {}), []
    for iso, r in (country_risk or {}).items():
        lvl = r.get("level")
        if not isinstance(lvl, int):
            continue
        c = known.get(iso)
        if c is None:                   # pays nouveau (ou premier passage) : on retient l'état, sans alerter
            c = known[iso] = {"level": lvl, "up": None}
        elif lvl != c["level"]:
            c["n"] = c["n"] + 1 if c.get("cand") == lvl else 1
            c["cand"] = lvl
            if c["n"] >= CONFIRM_RUNS:
                found.append({"iso": iso, "kind": "level", "from": c["level"], "to": lvl})
                c["level"] = lvl
                c.pop("cand", None), c.pop("n", None)
        else:
            c.pop("cand", None), c.pop("n", None)
        d7 = (pulse or {}).get(iso, {}).get("d7")
        if isinstance(d7, (int, float)):
            if d7 <= TREND_UP:
                if c["up"] is False:
                    found.append({"iso": iso, "kind": "trend", "d7": int(d7)})
                c["up"] = True
            elif d7 >= TREND_REARM:
                c["up"] = False
            elif c["up"] is None:
                c["up"] = False
    at = _stamp(now)
    for f in found:
        f.update(at=at, id=f"{f['iso']}:{f['kind']}:{at}")
    mem["events"] = [e for e in mem.get("events") or [] if parse_iso(e["at"]) > now - KEEP] + found
    return found


def recent(state, now):
    return [e for e in (state.get("seuils") or {}).get("events") or [] if parse_iso(e["at"]) > now - WINDOW]


def channels(prefs):
    return CHANNELS.get(str((prefs or {}).get("threshold_alerts") or "off"), ())


def pending(profile, events, sent, countries=None):
    """Changements des pays du compte pas encore envoyés à ce compte (`sent` : empreintes déjà parties)."""
    isos = brief_mail.followed(profile.get("prefs") or {}, brief_mail.places(profile), countries)
    return [e for e in events if e["iso"] in isos and sig("evt", e["id"]) not in sent]


def sig(*parts):
    """Empreinte courte : la mémoire du robot ne contient ni compte ni adresse."""
    return hashlib.sha256(":".join(("seuil", *map(str, parts))).encode()).hexdigest()[:16]


# ------------------------------------------------------------------ message
def message(items, lang, countries=None):
    """Message commun à l'e-mail et aux webhooks : {type, lang, title, text, url, sections}."""
    tr, rows = TXT[lang], []
    for e in sorted(items, key=lambda e: (e["kind"] != "level", -(e.get("to") or 0), e["iso"]))[:MAX_ITEMS]:
        name = brief_mail._country(e["iso"], lang, countries, brief_mail.TXT[lang])
        if e["kind"] == "level":
            what = tr["level_up" if e["to"] > e["from"] else "level_down"].format(
                a=e["from"], b=e["to"], l=RISK_LEVELS.get(e["to"], {}).get(lang, ""))
        else:
            what = tr["trend"].format(d=e["d7"])
        when = f"{parse_iso(e['at']).astimezone(brief_mail.PARIS):%d/%m %H:%M}"
        rows.append({"title": f"{name} – {what}", "detail": when, "url": f"{SITE}/?c={quote(e['iso'])}", "iso": e["iso"],
                     "kind": e["kind"], "from": e.get("from"), "to": e.get("to"), "d7": e.get("d7"), "at": e["at"],
                     "severity": e.get("to") or 3, "what": what, "name": name})
    first = rows[0]
    title = tr["title1"].format(c=first["name"], w=first["what"]) if len(items) == 1 else tr["titlen"].format(n=len(items))
    more = brief_mail.TXT[lang]["more"].format(n=len(items) - MAX_ITEMS) if len(items) > MAX_ITEMS else ""
    for r in rows:
        r.pop("what"), r.pop("name")
    return {"type": "threshold", "lang": lang, "title": title, "text": "",
            "url": first["url"] if len(items) == 1 else f"{SITE}/?tab=brief", "sections": [{"title": "", "items": rows, "more": more}]}


def email(msg):
    """(objet, texte, html) ; tout texte venu des données est échappé dans la version HTML."""
    tr, stop = TXT[msg["lang"]], f"{SITE}/compte.html#seuils"
    items = msg["sections"][0]["items"]
    text = [f"Angor Intelligence – {msg['title']}", ""] + [f"• {i['title']}\n  {i['detail']}\n  {i['url']}" for i in items]
    html = [f'<h1 style="font-size:19px;margin:0 0 14px">{escape(msg["title"])}</h1>']
    for i in items:
        worse = i["kind"] == "trend" or (i["to"] or 0) > (i["from"] or 0)
        html.append(f'<p style="margin:0 0 10px;padding-left:10px;border-left:4px solid {"#a3201f" if worse else "#5b7a99"}">'
                    f'<a href="{escape(i["url"])}" style="color:#13263d;font-weight:600;text-decoration:none">{escape(i["title"])}</a><br>'
                    f'<span style="color:#5b6478;font-size:13px">{escape(i["detail"])}</span></p>')
    more = msg["sections"][0]["more"]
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
    return f"[Angor] {msg['title']}", "\n".join(text), doc


# ------------------------------------------------------------------ envoi par e-mail
def run(country_risk, pulse, store, settings, log=print, now=None, countries=None, base=None, smtp=None):
    """Point d'entrée appelé par collecte.py, avant webhooks.run (qui lit les changements détectés ici).
    Renvoie {found, asked, sent, failed}, ou None si aucun envoi par e-mail n'était possible."""
    now = now or datetime.now(timezone.utc)
    state = store.setdefault("state", {})
    found = detect(country_risk, pulse, state, now)
    if found:
        log(f"  Alertes de seuil : {len(found)} changement(s) de niveau ou de tendance")
    events = recent(state, now)
    host, sender = secret("SMTP_HOST"), secret("SMTP_FROM") or secret("SMTP_USER")
    if base is None:
        url, key = ((settings.get("accounts") or {}).get("supabase_url") or "").rstrip("/"), secret("SUPABASE_SERVICE_KEY")
        # robot en ligne seulement : une collecte lancée sur un PC a une autre mémoire et enverrait tout en double
        if not (events and url and key and host and sender and os.environ.get("VS_PUBLIC") == "1"):
            return None
        base = Base(url, key)
    if not (events and host and sender):
        return None
    try:
        profiles = base.get(PATH)
    except Exception as exc:
        log(f"  Alertes de seuil : comptes illisibles ({type(exc).__name__})")
        return None
    sent_all = state.setdefault("seuils_sent", {})
    keys = {sig("compte", p["id"]) for p in profiles}
    for k in [k for k in sent_all if k not in keys]:     # compte supprimé ou alertes arrêtées : plus aucune trace
        del sent_all[k]
    out, t0, server = {"found": len(found), "asked": len(profiles), "sent": 0, "failed": 0}, time.monotonic(), None
    try:
        for p in profiles:
            if out["sent"] >= MAX_PER_RUN or time.monotonic() - t0 > TIME_BUDGET_S:
                break
            if not EMAIL_RE.match(str(p.get("email") or "")):
                continue
            k = sig("compte", p["id"])
            sent = {s: v for s, v in (sent_all.get(k) or {}).items() if parse_iso(v) > now - KEEP}
            sent_all[k] = sent
            try:
                todo = pending(p, events, sent, countries)
                if not todo:
                    continue
                lang = "en" if (p.get("prefs") or {}).get("lang") == "en" else "fr"
                mail = brief_mail._message(sender, p["email"], *email(message(todo, lang, countries)))
                mail.replace_header("List-Unsubscribe", f"<{SITE}/compte.html#seuils>")
            except Exception as exc:     # compte aux données inattendues : les autres sont servis quand même
                out["failed"] += 1
                log(f"  Alertes de seuil : contenu impossible pour un compte ({type(exc).__name__})")
                continue
            if server is None:
                server = (smtp or smtplib.SMTP)(host, int(secret("SMTP_PORT") or 587), timeout=30)
                server.starttls()
                if secret("SMTP_USER"):
                    server.login(secret("SMTP_USER"), secret("SMTP_PASSWORD") or "")
            try:
                server.send_message(mail)
                out["sent"] += 1
            except smtplib.SMTPRecipientsRefused:     # adresse refusée : pas de nouvel essai pour ces changements
                out["failed"] += 1
            sent.update({sig("evt", e["id"]): _stamp(now) for e in todo})
    except Exception as exc:     # serveur d'envoi injoignable : nouvel essai au prochain passage
        out["failed"] += 1
        log(f"  Alertes de seuil : envoi interrompu ({type(exc).__name__})")   # jamais le détail : il peut citer une adresse
    finally:
        if server is not None:
            try:
                server.quit()
            except Exception:     # connexion déjà fermée
                pass
    if out["sent"] or out["failed"]:
        log(f"  Alertes de seuil par e-mail : {out['asked']} compte(s) volontaire(s) · {out['sent']} envoyé(s) · "
            f"{out['failed']} échec(s)")
    return out
