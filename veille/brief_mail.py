"""Synthèse programmée par e-mail (v0.79, plan P0 du 15/12/2026, ligne 2) : « Mon briefing » envoyé à chaque compte.

Chaque utilisateur validé peut demander, dans « Mon compte » → Préférences, une synthèse chaque matin ou chaque lundi
(profiles.prefs.brief_email = "daily" | "weekly" ; absent ou "off" = aucun e-mail, c'est le réglage par défaut). Mêmes
rubriques que l'onglet « Mon briefing » de la carte (docs/app.js, briefData) :
1. nouveaux événements près des sites, trajets et points d'intérêt du compte (distance et nom du site) ;
2. niveaux de risque et avis officiels qui ont bougé dans les pays suivis et les pays des sites ;
3. événements graves (gravité élevée ou critique) dans ces pays.
Chaque ligne renvoie vers la carte. Titre et lieu seulement, jamais l'article.

Quand : entre HOUR_START et HOUR_END, heure de Paris, une seule fois par jour et par compte ; la synthèse couvre ce qui est
nouveau depuis la précédente (pas de trou si le robot passe quelques minutes plus tard). Un matin sans aucune
nouveauté, la synthèse quotidienne n'est pas envoyée ; celle du lundi part toujours.
Comparaison des niveaux : instantané quotidien des niveaux et avis (store["state"]["brief_snapshots"], 10 jours).

RGPD : lit seulement l'e-mail, les préférences, les sites et les trajets des comptes volontaires (clé
SUPABASE_SERVICE_KEY, robot en ligne uniquement). Le nom de la personne n'est ni lu ni écrit dans le message ; aucune
adresse ni aucun site n'est écrit dans le journal (public) ni dans la mémoire du robot (empreinte de l'identifiant).
Envoi par le serveur SMTP du robot (Secrets SMTP_*, Brevo). Sans clé, sans serveur d'envoi, sans volontaire : ne fait rien.
Ne fait jamais échouer la collecte.
"""
import hashlib
import os
import smtplib
import time
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage
from html import escape
from urllib.parse import quote

from .config import secret
from .coordination import EMAIL_RE, PARIS, SITE, Base
from .geo import distance_to
from .model import CATEGORIES, RISK_LEVELS, SEVERITY, parse_iso

WINDOWS = {"daily": timedelta(days=1), "weekly": timedelta(days=7)}
HOUR_START, HOUR_END = 6, 12     # heure de Paris ; au-delà de midi, on attend le lendemain (une synthèse du matin)
MAX_ITEMS = 10                   # par rubrique ; le reste se lit sur la carte
MAX_SITES = 300                  # sites, trajets et points d'intérêt examinés par compte
MAX_PER_RUN = 100                # offre gratuite de Brevo : 300 e-mails par jour, tous usages confondus
TIME_BUDGET_S = 120
SNAP_DAYS = 10
LATE_REPORT = timedelta(days=3)  # fait plus ancien découvert aujourd'hui (historique reconstruit) : pas une nouveauté
PATH = ("profiles?select=id,email,prefs,sites,corridors&status=eq.approved"
        "&prefs-%3E%3Ebrief_email=in.(daily,weekly)&order=id&limit=1000")

TXT = {
    "fr": {"daily": "Votre synthèse du {d}", "weekly": "Votre synthèse de la semaine, au {d}",
           "since": "Depuis le {d} (heure de Paris)", "near": "Près de vos sites, trajets et points d'intérêt",
           "near_none": "Rien de nouveau près de vos sites.", "no_sites": "Aucun site enregistré dans votre compte.",
           "changes": "Niveaux de risque et avis officiels", "changes_none": "Aucun niveau ni avis n'a bougé.",
           "changes_na": "Comparaison disponible à partir de la prochaine synthèse.",
           "serious": "Événements graves dans vos pays", "serious_none": "Aucun nouvel événement grave dans vos pays.",
           "no_countries": "Aucun pays suivi : ajoutez-en dans « Mon compte ».",
           "km": "à {n} km de {s}", "more": "+ {n} autre(s) sur la carte", "level": "Niveau {a} → {b}",
           "adv_new": "Nouvel avis {s} : niveau {b}", "adv_move": "Avis {s} : niveau {a} → {b}", "adv_gone": "Avis {s} levé",
           "open": "Ouvrir mon briefing sur la carte", "sea": "En mer",
           "subject": "{n} près de vos sites, {c} changement(s) de niveau ou d'avis, {g} grave(s)", "calm": "rien de nouveau",
           "stop": "Vous recevez cet e-mail parce que vous avez demandé la synthèse dans « Mon compte ». Changer la fréquence "
                   "ou arrêter :",
           "warn": "Outil d'aide à la décision – informations non exhaustives, à vérifier."},
    "en": {"daily": "Your briefing for {d}", "weekly": "Your weekly briefing, {d}",
           "since": "Since {d} (Paris time)", "near": "Near your sites, routes and points of interest",
           "near_none": "Nothing new near your sites.", "no_sites": "No site saved in your account.",
           "changes": "Risk levels and official advisories", "changes_none": "No level or advisory has moved.",
           "changes_na": "Comparison available from the next briefing.",
           "serious": "Serious events in your countries", "serious_none": "No new serious event in your countries.",
           "no_countries": "No followed country: add some in “My account”.",
           "km": "{n} km from {s}", "more": "+ {n} more on the map", "level": "Level {a} → {b}",
           "adv_new": "New {s} advisory: level {b}", "adv_move": "{s} advisory: level {a} → {b}", "adv_gone": "{s} advisory lifted",
           "open": "Open my briefing on the map", "sea": "At sea",
           "subject": "{n} near your sites, {c} level or advisory change(s), {g} serious", "calm": "nothing new",
           "stop": "You receive this e-mail because you asked for the briefing in “My account”. Change the frequency or stop:",
           "warn": "Decision-support tool – information is not exhaustive and must be verified."}}


# ------------------------------------------------------------------ niveaux et avis : instantané du jour
def snapshot(country_risk):
    """{"levels": {iso: niveau}, "adv": {iso: {source: niveau de l'avis}}} à l'instant présent."""
    levels, adv = {}, {}
    for iso, r in (country_risk or {}).items():
        levels[iso] = r.get("level")
        a = {src: x["base"] if x.get("base") is not None else x.get("level") for src, x in (r.get("advisories") or {}).items()}
        if a:
            adv[iso] = a
    return {"levels": levels, "adv": adv}


def keep_snapshot(state, country_risk, local):
    """Premier instantané du matin (même heure que l'envoi) ; les SNAP_DAYS derniers jours sont gardés."""
    snaps = state.setdefault("brief_snapshots", {})
    if country_risk and local.hour >= HOUR_START:
        snaps.setdefault(local.date().isoformat(), snapshot(country_risk))
    oldest = (local.date() - timedelta(days=SNAP_DAYS)).isoformat()
    for d in [d for d in snaps if d < oldest]:
        del snaps[d]
    return snaps


def reference(snaps, since):
    """Instantané du jour de la synthèse précédente, ou le plus récent des 3 jours d'avant ; None sinon."""
    day = since.astimezone(PARIS).date()
    best = max((d for d in snaps if d <= day.isoformat()), default=None)
    return snaps[best] if best and (day - date.fromisoformat(best)).days <= 3 else None


# ------------------------------------------------------------------ contenu
def places(profile):
    """Sites, points d'intérêt et trajets du compte, lus avec prudence (données saisies par l'utilisateur)."""
    out = []
    for kind, rows in (("site", profile.get("sites")), ("corridor", profile.get("corridors"))):
        for s in rows if isinstance(rows, list) else []:
            try:
                p = {"name": str(s.get("name") or "")[:80], "kind": s.get("kind") or kind, "country": s.get("country"),
                     "categories": s.get("categories") or [], "min_severity": int(s.get("min_severity") or 1)}
                if kind == "corridor":
                    p.update(kind="corridor", points=[[float(a), float(b)] for a, b in s["points"]],
                             radius_km=float(s.get("buffer_km") or 25))
                    if not p["points"]:
                        continue
                else:
                    p.update(lat=float(s["lat"]), lon=float(s["lon"]), radius_km=float(s.get("radius_km") or 50))
            except (AttributeError, KeyError, TypeError, ValueError):
                continue
            out.append(p)
    return out[:MAX_SITES]


def nearest(ev, sites):
    """(distance, nom) du lieu le plus proche qui suit cet événement, ou None (même règle que la carte, siteFollows)."""
    if ev.get("lat") is None or ev.get("lon") is None:
        return None
    best = None
    for s in sites:
        if s["kind"] == "poi" and (ev["severity"] < s["min_severity"] or (s["categories"] and ev.get("category") not in s["categories"])):
            continue
        d = distance_to(s, ev["lat"], ev["lon"])
        if d <= s["radius_km"] and (best is None or d < best[0]):
            best = (d, s["name"])
    return best


def doubtful(ev):
    """Détection automatique isolée et peu fiable : masquée par défaut sur la carte aussi (hiddenByReliable)."""
    tags = ev.get("tags") or []
    return ("auto-detected" in tags and not ev.get("verified") and (ev.get("admiralty") or "F")[0] in "DEF"
            and "multi-source" not in tags and ev.get("confidence") != "high")


def followed(prefs, sites, countries):
    """Pays suivis et pays des sites (comme briefCountries sur la carte)."""
    out = {str(c).upper() for c in prefs.get("watch") or []}
    for s in sites:
        iso = s.get("country") or (countries.locate(s["lat"], s["lon"]) if countries and "lat" in s else None)
        if iso:
            out.add(str(iso).upper())
    return out


def changes(isos, ref, cur, tr):
    """[(iso, niveau, [(sens, texte)])] : niveaux et avis qui ont bougé. Une source d'avis entièrement absente d'un des deux
    instantanés (panne, source ajoutée ou retirée) n'est pas comparée : ce n'est pas un avis « levé » ni « nouveau »."""
    known = {s for a in ref["adv"].values() for s in a} & {s for a in cur["adv"].values() for s in a}
    out = []
    for iso in isos:
        items, was, now = [], ref["levels"].get(iso), cur["levels"].get(iso)
        if was and now and was != now:
            items.append(("up" if now > was else "down", tr["level"].format(a=was, b=now)))
        a0, a1 = ref["adv"].get(iso, {}), cur["adv"].get(iso, {})
        for src in sorted(known & (set(a0) | set(a1))):
            b, n, name = a0.get(src), a1.get(src), src.split(" ")[0]
            if b == n:
                continue
            if b is None:
                items.append(("up", tr["adv_new"].format(s=name, b=n)))
            elif n is None:
                items.append(("down", tr["adv_gone"].format(s=name)))
            else:
                items.append(("up" if n > b else "down", tr["adv_move"].format(s=name, a=b, b=n)))
        if items:
            out.append((iso, now, items))
    return sorted(out, key=lambda c: (-(c[1] or 0), c[0]))


def build(profile, events, cur, ref, since, countries=None, min_severity=2):
    """Contenu de la synthèse d'un compte : {near, changes, serious, sites, countries, compared}."""
    prefs = profile.get("prefs") or {}
    tr = TXT["en" if prefs.get("lang") == "en" else "fr"]
    sites = places(profile)
    isos = followed(prefs, sites, countries)
    grave = 4 if str(prefs.get("alert_min_severity")) == "4" else 3
    near, serious = [], []
    for e in events:
        if (e.get("verified") or {}).get("status") == "false" or parse_iso(e.get("first_seen") or e["date"]) <= since \
                or parse_iso(e["date"]) < since - LATE_REPORT:
            continue
        hit = nearest(e, sites) if e["severity"] >= min_severity else None
        if hit:
            near.append((e, hit))
        elif e["severity"] >= grave and e.get("country") in isos and not doubtful(e):
            serious.append(e)
    near.sort(key=lambda x: (-x[0]["severity"], x[1][0]))
    serious.sort(key=lambda e: e["date"], reverse=True)
    serious.sort(key=lambda e: -e["severity"])
    return {"near": near, "serious": serious, "changes": changes(isos, ref, cur, tr) if ref else [],
            "sites": len(sites), "countries": len(isos), "compared": ref is not None}


# ------------------------------------------------------------------ mise en forme
def _country(iso, lang, countries, tr):
    item = (countries.by_iso2.get(iso) if countries and iso else None) or {}
    return item.get(f"name_{lang}") or item.get("name_fr") or iso or tr["sea"]


def rows(b, lang, countries=None):
    """Les trois rubriques prêtes à afficher : [(titre, [(texte, détail, lien, niveau)], phrase si vide)].
    Partagé par l'e-mail et par les messages Teams, Slack et webhook (veille/webhooks.py)."""
    tr = TXT[lang]

    def event(e, hit=None):
        head = e.get(f"title_{lang}") or e["title"]
        meta = [SEVERITY[e["severity"]][lang], CATEGORIES.get(e.get("category"), {}).get(lang, e.get("category") or ""),
                e.get("place") or _country(e.get("country"), lang, countries, tr),
                f"{parse_iso(e['date']).astimezone(PARIS):%d/%m %H:%M}"]
        if hit:
            meta.insert(0, tr["km"].format(n=round(hit[0]), s=hit[1] or "?"))
        link = f"{SITE}/?e={quote(e['id'], safe='')}"
        return " ".join(str(head).split())[:200], " · ".join(m for m in meta if m), link, e["severity"]

    def change(iso, level, items):
        name = _country(iso, lang, countries, tr)
        label = RISK_LEVELS.get(level, {}).get(lang)
        return (name + (f" ({level}/5 – {label})" if label else ""), " · ".join(("▲ " if k == "up" else "▼ ") + t for k, t in items),
                f"{SITE}/?c={quote(iso)}", level or 1)

    near_empty = tr["near_none"] if b["sites"] else tr["no_sites"]
    moves_empty = tr["no_countries"] if not b["countries"] else tr["changes_none"] if b["compared"] else tr["changes_na"]
    serious_empty = tr["serious_none"] if b["countries"] else tr["no_countries"]
    return [(tr["near"], [event(e, h) for e, h in b["near"]], near_empty),
            (tr["changes"], [change(*c) for c in b["changes"]], moves_empty),
            (tr["serious"], [event(e) for e in b["serious"]], serious_empty)]


def heading(b, freq, lang, now):
    """(titre, résumé en une ligne) de la synthèse."""
    tr = TXT[lang]
    total = len(b["near"]) + len(b["changes"]) + len(b["serious"])
    count = tr["subject"].format(n=len(b["near"]), c=len(b["changes"]), g=len(b["serious"])) if total else tr["calm"]
    return tr[freq].format(d=f"{now.astimezone(PARIS):%d/%m/%Y}"), count


def content(b, freq, lang, since, now, countries=None):
    """(objet, texte, html) de la synthèse ; tout texte venu des données est échappé dans la version HTML."""
    tr = TXT[lang]
    title, count = heading(b, freq, lang, now)
    since_txt = tr["since"].format(d=f"{since.astimezone(PARIS):%d/%m %H:%M}")
    text = [f"Angor Intelligence – {title}", since_txt]
    html = [f'<h1 style="font-size:20px;margin:0 0 4px">{escape(title)}</h1><p style="color:#5b6478;margin:0 0 18px">{escape(since_txt)}</p>']
    colors = {1: "#5b7a99", 2: "#b98900", 3: "#c8560b", 4: "#a3201f", 5: "#6d1414"}
    for head, lines, empty in rows(b, lang, countries):
        text += ["", head.upper()]
        html.append(f'<h2 style="font-size:16px;margin:20px 0 8px;border-bottom:1px solid #d9dee7;padding-bottom:4px">{escape(head)}</h2>')
        if not lines:
            text.append(empty)
            html.append(f'<p style="color:#5b6478;margin:0">{escape(empty)}</p>')
        for t, meta, url, level in lines[:MAX_ITEMS]:
            text += [f"• {t}", f"  {meta}", f"  {url}"]
            html.append(f'<p style="margin:0 0 10px;padding-left:10px;border-left:4px solid {colors.get(level, colors[1])}">'
                        f'<a href="{escape(url)}" style="color:#13263d;font-weight:600;text-decoration:none">{escape(t)}</a><br>'
                        f'<span style="color:#5b6478;font-size:13px">{escape(meta)}</span></p>')
        if len(lines) > MAX_ITEMS:
            more = tr["more"].format(n=len(lines) - MAX_ITEMS)
            text.append(more)
            html.append(f'<p style="color:#5b6478;font-size:13px;margin:0">{escape(more)}</p>')
    brief, stop = f"{SITE}/?tab=brief", f"{SITE}/compte.html#synthese"
    text += ["", f"{tr['open']} : {brief}", "", f"{tr['stop']} {stop}", tr["warn"]]
    html.append(f'<p style="margin:22px 0"><a href="{brief}" style="display:inline-block;padding:10px 16px;border-radius:6px;'
                f'background:#13263d;color:#fff;text-decoration:none;font-weight:600">{escape(tr["open"])}</a></p>'
                f'<p style="color:#5b6478;font-size:12px">{escape(tr["stop"])} <a href="{stop}" style="color:#5b6478">{stop}</a><br>'
                f'{escape(tr["warn"])}</p>')
    doc = (f'<!doctype html><html lang="{lang}"><body style="margin:0;background:#fff"><div style="font:15px/1.5 Arial,sans-serif;'
           f'color:#1d2433;max-width:640px;padding:16px">{"".join(html)}</div></body></html>')
    return f"[Angor] {title} – {count}", "\n".join(text), doc


# ------------------------------------------------------------------ envoi
def uid(profile):
    """Empreinte de l'identifiant du compte : la mémoire du robot ne contient ni identifiant ni adresse."""
    return hashlib.sha256(("brief:" + str(profile["id"])).encode()).hexdigest()[:20]


def due(freq, last, local):
    """La synthèse est-elle à envoyer maintenant ? `last` : {"at", "freq"} du dernier passage de ce compte."""
    if freq not in WINDOWS or not HOUR_START <= local.hour < HOUR_END or (freq == "weekly" and local.weekday() != 0):
        return False
    return not last or parse_iso(last["at"]).astimezone(PARIS).date() < local.date()


def since_for(freq, last, now):
    """Début de la période : la synthèse précédente de même fréquence, sinon 24 h ou 7 jours."""
    win = WINDOWS[freq]
    if last and last.get("freq") == freq and parse_iso(last["at"]) >= now - 2 * win:
        return parse_iso(last["at"])
    return now - win


def _message(sender, to, subject, text, html):
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, sender, to
    msg["List-Unsubscribe"] = f"<{SITE}/compte.html#synthese>"
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    return msg


def run(events, country_risk, store, settings, log=print, now=None, countries=None, base=None, smtp=None):
    """Point d'entrée appelé par collecte.py. Renvoie {asked, sent, empty, failed}, ou None si rien n'était à faire."""
    now = now or datetime.now(timezone.utc)
    local = now.astimezone(PARIS)
    state = store.setdefault("state", {})
    snaps = keep_snapshot(state, country_risk, local)
    if not HOUR_START <= local.hour < HOUR_END:
        return None
    host, sender = secret("SMTP_HOST"), secret("SMTP_FROM") or secret("SMTP_USER")
    if base is None:
        url, key = ((settings.get("accounts") or {}).get("supabase_url") or "").rstrip("/"), secret("SUPABASE_SERVICE_KEY")
        # robot en ligne seulement : une collecte lancée sur un PC a une autre mémoire et enverrait tout en double
        if not (url and key and host and sender and os.environ.get("VS_PUBLIC") == "1"):
            return None
        base = Base(url, key)
    if not (host and sender):
        return None
    try:
        profiles = base.get(PATH)
    except Exception as exc:
        log(f"  Synthèse par e-mail : comptes illisibles ({type(exc).__name__})")
        return None
    sent = state.setdefault("brief_sent", {})
    keys = {uid(p) for p in profiles}
    for k in [k for k in sent if k not in keys]:     # compte supprimé ou synthèse arrêtée : plus aucune trace
        del sent[k]
    todo = [p for p in profiles if EMAIL_RE.match(str(p.get("email") or ""))
            and due((p.get("prefs") or {}).get("brief_email"), sent.get(uid(p)), local)]
    out = {"asked": len(profiles), "sent": 0, "empty": 0, "failed": 0}
    if not todo:
        return out
    cur, t0, server, left = snapshot(country_risk), time.monotonic(), None, 0
    try:
        for i, p in enumerate(todo):
            if out["sent"] >= MAX_PER_RUN or time.monotonic() - t0 > TIME_BUDGET_S:
                left = len(todo) - i
                break
            freq, k = p["prefs"]["brief_email"], uid(p)
            lang = "en" if p["prefs"].get("lang") == "en" else "fr"
            mark = {"at": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "freq": freq}
            try:
                since = since_for(freq, sent.get(k), now)
                b = build(p, events, cur, reference(snaps, since), since, countries, settings.get("site_alert_min_severity", 2))
                if freq == "daily" and not (b["near"] or b["changes"] or b["serious"]):
                    sent[k] = mark
                    out["empty"] += 1
                    continue
                msg = _message(sender, p["email"], *content(b, freq, lang, since, now, countries))
            except Exception as exc:     # compte aux données inattendues : les autres reçoivent quand même la leur
                out["failed"] += 1
                log(f"  Synthèse par e-mail : contenu impossible pour un compte ({type(exc).__name__})")
                continue
            if server is None:
                server = (smtp or smtplib.SMTP)(host, int(secret("SMTP_PORT") or 587), timeout=30)
                server.starttls()
                if secret("SMTP_USER"):
                    server.login(secret("SMTP_USER"), secret("SMTP_PASSWORD") or "")
            try:
                server.send_message(msg)
                out["sent"] += 1
                sent[k] = mark
            except smtplib.SMTPRecipientsRefused:     # adresse refusée : pas de nouvel essai avant la prochaine synthèse
                out["failed"] += 1
                sent[k] = mark
    except Exception as exc:     # serveur d'envoi injoignable ou coupé : les comptes restants repassent dans 30 minutes
        out["failed"] += 1
        log(f"  Synthèse par e-mail : envoi interrompu ({type(exc).__name__})")   # jamais le détail : il peut citer une adresse
    finally:
        if server is not None:
            try:
                server.quit()
            except Exception:     # connexion déjà fermée
                pass
    log(f"  Synthèse par e-mail : {out['asked']} compte(s) volontaire(s) · {out['sent']} envoyée(s) · {out['empty']} sans nouveauté · "
        f"{out['failed']} échec(s)" + (f" · {left} au prochain passage" if left else ""))
    return out
