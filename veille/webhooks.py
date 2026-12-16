"""Alertes et synthèse dans Teams, Slack ou un webhook (v0.83, plan P0 du 15/12/2026, ligne 3).

Chaque utilisateur validé peut coller, dans « Mon compte » → « Teams, Slack, webhook », l'adresse d'un webhook entrant de
son canal. Le robot y envoie, au choix du compte :
1. les alertes : nouvel événement de gravité élevée ou critique dans le rayon d'un site, trajet ou point d'intérêt
   enregistré dans le compte (même règle de proximité que la carte et que la synthèse) ; message court et lien ;
2. « Mon briefing », chaque matin ou chaque lundi (mêmes rubriques et mêmes heures que l'e-mail : veille/brief_mail.py).
Premier passage après l'enregistrement d'une adresse : un message de confirmation, sans rattrapage des événements passés.

Formats : Slack (« incoming webhook », champ text en mrkdwn) ; Teams (application Workflows, carte adaptative : les anciens
connecteurs Office 365, *.webhook.office.com, ont été retirés par Microsoft en mai 2026) ; webhook libre (JSON décrit
dans doc/DONNEES.md). Titre, lieu et lien seulement, jamais l'article.

Sécurité et RGPD : l'adresse d'un webhook est un secret (qui la connaît peut écrire dans le canal). Elle est dans la table
Supabase `webhooks` (supabase/webhooks.sql), que l'utilisateur peut écrire mais pas relire, et que l'administrateur ne
voit pas ; elle n'est jamais écrite dans le journal (public) ni dans la mémoire du robot (empreintes seulement).
Adresse contrôlée avant chaque envoi : https, domaine de Slack ou de Microsoft, ou, pour un webhook libre, machine
publique (jamais un réseau interne) ; aucune redirection suivie. Robot en ligne seulement ; sans clé ou sans table : ne
fait rien. Ne fait jamais échouer la collecte.
"""
import hashlib
import ipaddress
import os
import re
import socket
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import requests

from . import brief_mail, http, seuils
from .config import secret
from .coordination import PARIS, SITE, Base
from .model import CATEGORIES, SEVERITY, parse_iso

PATH = ("webhooks?select=user_id,kind,url,alerts,brief,profiles!inner(id,prefs,sites,corridors)"
        "&profiles.status=eq.approved&order=user_id&limit=1000")
URL_RE = re.compile(r"https://([a-z0-9-]+(?:\.[a-z0-9-]+)+)(?::443)?(?:[/?][^\s\\<>\"]*)?", re.I)
HOSTS = {"slack": ("hooks.slack.com", "hooks.slack-gov.com"), "teams": (".api.powerplatform.com", ".logic.azure.com")}
MAX_ITEMS = 5                      # par message d'alerte et par rubrique de la synthèse ; le reste se lit sur la carte
FIRST_SEEN = timedelta(hours=6)    # une alerte non partie (canal en panne) est retentée pendant 6 h
MAX_AGE = timedelta(hours=24)      # fait plus ancien découvert aujourd'hui : dans la synthèse, pas en alerte
KEEP_IDS = timedelta(days=3)
MAX_FAILS, RETRY = 5, timedelta(hours=24)   # après 5 échecs de suite, un seul essai par jour
TIMEOUT, TIME_BUDGET_S = (5, 10), 120

TXT = {
    "fr": {"hello": "Angor Intelligence est relié à ce canal",
           "hello_alerts": "Vous recevrez ici les événements graves près des sites enregistrés dans le compte.",
           "hello_daily": "La synthèse arrivera chaque matin, les jours où il y a du nouveau.",
           "hello_weekly": "La synthèse arrivera chaque lundi matin.", "hello_none": "Aucun envoi n'est activé pour le moment.",
           "alert1": "Alerte près de {s}", "alertn": "{n} alertes près de vos sites", "more": "+ {n} autre(s) sur la carte",
           "open": "Ouvrir la carte", "warn": "Aide à la décision, informations à vérifier. Régler ou arrêter : "},
    "en": {"hello": "Angor Intelligence is connected to this channel",
           "hello_alerts": "Serious events near the sites saved in the account will be posted here.",
           "hello_daily": "The briefing will arrive every morning when there is something new.",
           "hello_weekly": "The briefing will arrive every Monday morning.", "hello_none": "Nothing is switched on yet.",
           "alert1": "Alert near {s}", "alertn": "{n} alerts near your sites", "more": "+ {n} more on the map",
           "open": "Open the map", "warn": "Decision support, to be verified. Change or stop: "}}


# ------------------------------------------------------------------ adresse
def public_host(host, resolve=socket.getaddrinfo):
    """Toutes les adresses IP de la machine sont-elles publiques ? (jamais un réseau interne ni la machine du robot)"""
    try:
        ips = {ipaddress.ip_address(a[4][0].split("%")[0]) for a in resolve(host, 443, type=socket.SOCK_STREAM)}
    except (OSError, ValueError, UnicodeError):
        return False
    ips = {getattr(ip, "ipv4_mapped", None) or ip for ip in ips}
    return bool(ips) and all(ip.is_global and not ip.is_multicast for ip in ips)


def check_url(kind, url, resolve=socket.getaddrinfo):
    """None si l'adresse est acceptée, sinon un code : « url » (adresse invalide), « host » (mauvais service), « private »."""
    m = URL_RE.fullmatch(str(url or ""))
    if not m or len(url) > 1000 or kind not in ("slack", "teams", "generic"):
        return "url"
    host = m[1].lower()
    if kind in HOSTS:
        return None if any(host == h or (h[0] == "." and host.endswith(h)) for h in HOSTS[kind]) else "host"
    return None if public_host(host, resolve) else "private"


# ------------------------------------------------------------------ messages
def _slack(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _teams(text):
    """Texte sans mise en forme Markdown : un titre de presse ne peut ni créer un lien ni casser la carte."""
    return re.sub(r"([\\`*_\[\]#~|])", r"\\\1", str(text))


def payload(kind, msg):
    """Corps JSON à envoyer. msg : {type, title, text, url, lang, sections: [{title, items: [{title, detail, url, …}], more}]}."""
    tr, stop = TXT[msg["lang"]], f"{SITE}/compte.html#webhook"
    if kind == "generic":
        return {"source": "angor-intelligence", "version": 1, **msg}
    if kind == "slack":
        lines = [f"*{_slack(msg['title'])}*"] + ([_slack(msg["text"])] if msg["text"] else [])
        for s in msg["sections"]:
            lines += ["", f"*{_slack(s['title'])}*"] if s["title"] else [""]
            lines += [f"• <{_slack(i['url'])}|{_slack(i['title']).replace('|', '¦')}>\n   {_slack(i['detail'])}" for i in s["items"]]
            lines += [_slack(s["more"])] if s["more"] else []
        lines += ["", f"<{msg['url']}|{tr['open']}> · _{_slack(tr['warn'].strip())}_ <{stop}>"]
        return {"text": "\n".join(lines), "unfurl_links": False, "unfurl_media": False}

    def block(text, **kw):
        return {"type": "TextBlock", "text": text, "wrap": True, **kw}
    body = [block(_teams(msg["title"]), weight="Bolder", size="Medium")] + ([block(_teams(msg["text"]))] if msg["text"] else [])
    for s in msg["sections"]:
        body += [block(_teams(s["title"]), weight="Bolder", separator=True)] if s["title"] else []
        for i in s["items"]:
            body += [block(f"[{_teams(i['title'])}]({i['url']})", spacing="Small"),
                     block(_teams(i["detail"]), isSubtle=True, size="Small", spacing="None")]
        body += [block(_teams(s["more"]), isSubtle=True, size="Small")] if s["more"] else []
    body.append(block(f"{tr['warn']}[{stop.split('//')[1]}]({stop})", isSubtle=True, size="Small", separator=True))
    card = {"$schema": "http://adaptivecards.io/schemas/adaptive-card.json", "type": "AdaptiveCard", "version": "1.4", "body": body,
            "actions": [{"type": "Action.OpenUrl", "title": tr["open"], "url": msg["url"]}]}
    return {"type": "message", "attachments": [{"contentType": "application/vnd.microsoft.card.adaptive", "contentUrl": None,
                                               "content": card}]}


def hello(hook, lang):
    tr, brief = TXT[lang], hook.get("brief")
    parts = [tr["hello_alerts"]] if hook.get("alerts") else []
    parts += [tr[f"hello_{brief}"]] if brief in brief_mail.WINDOWS else []
    return {"type": "test", "lang": lang, "title": tr["hello"], "text": " ".join(parts) or tr["hello_none"], "url": f"{SITE}/",
            "sections": []}


def alert(hits, lang):
    """Message d'alerte : hits = [(événement, (distance, nom du site))], les plus graves et les plus proches d'abord."""
    tr, items = TXT[lang], []
    for e, (km, site) in hits[:MAX_ITEMS]:
        cat = CATEGORIES.get(e.get("category"), {}).get(lang, e.get("category") or "")
        detail = [brief_mail.TXT[lang]["km"].format(n=round(km), s=site or "?"), SEVERITY[e["severity"]][lang], cat, e.get("place"),
                  f"{parse_iso(e['date']).astimezone(PARIS):%d/%m %H:%M}"]
        items.append({"title": " ".join(str(e.get(f"title_{lang}") or e["title"]).split())[:200],
                      "detail": " · ".join(d for d in detail if d), "url": f"{SITE}/?e={quote(e['id'], safe='')}",
                      "id": e["id"], "severity": e["severity"], "category": e.get("category"), "country": e.get("country"),
                      "date": e["date"], "lat": e.get("lat"), "lon": e.get("lon"), "site": site, "distance_km": round(km, 1)})
    title = tr["alert1"].format(s=hits[0][1][1] or "?") if len(hits) == 1 else tr["alertn"].format(n=len(hits))
    more = tr["more"].format(n=len(hits) - MAX_ITEMS) if len(hits) > MAX_ITEMS else ""
    return {"type": "alert", "lang": lang, "title": title, "text": "", "url": items[0]["url"] if len(hits) == 1 else f"{SITE}/",
            "sections": [{"title": "", "items": items, "more": more}]}


def briefing(b, freq, lang, now, countries=None):
    title, count = brief_mail.heading(b, freq, lang, now)
    sections = [{"title": head, "items": [{"title": t, "detail": d, "url": u, "severity": lvl} for t, d, u, lvl in lines[:MAX_ITEMS]],
                 "more": TXT[lang]["more"].format(n=len(lines) - MAX_ITEMS) if len(lines) > MAX_ITEMS else ""}
                for head, lines, _ in brief_mail.rows(b, lang, countries) if lines]
    return {"type": "brief", "lang": lang, "title": title, "text": count, "url": f"{SITE}/?tab=brief", "sections": sections}


# ------------------------------------------------------------------ choix des alertes
def _sig(*parts):
    """Empreinte courte : la mémoire du robot ne contient ni compte, ni adresse, ni événement lié à un compte."""
    return hashlib.sha256(":".join(("webhook", *map(str, parts))).encode()).hexdigest()[:16]


def select(profile, events, mem, uid, now):
    """Nouveaux événements graves près des sites du compte, jamais envoyés, les plus graves et les plus proches d'abord."""
    sites = brief_mail.places(profile)
    floor = 4 if str((profile.get("prefs") or {}).get("alert_min_severity")) == "4" else 3
    start = max(parse_iso(mem["since"]), now - FIRST_SEEN)
    out = []
    for e in events if sites else []:
        if e["severity"] < floor or e.get("confidence") == "low" or (e.get("verified") or {}).get("status") == "false" \
                or brief_mail.doubtful(e) or parse_iso(e.get("first_seen") or e["date"]) < start \
                or parse_iso(e["date"]) < now - MAX_AGE or _sig(uid, e["id"]) in mem["ids"]:
            continue
        hit = brief_mail.nearest(e, sites)
        if hit:
            out.append((e, hit))
    return sorted(out, key=lambda x: (-x[0]["severity"], x[1][0]))


# ------------------------------------------------------------------ envoi
def send(kind, url, msg, post=None, resolve=socket.getaddrinfo):
    """None si le canal a accepté le message, sinon un code court (« host », « 404 », « timeout »…), jamais l'adresse."""
    bad = check_url(kind, url, resolve)
    if bad:
        return bad
    try:
        r = (post or requests.post)(url, json=payload(kind, msg), timeout=TIMEOUT, allow_redirects=False, stream=True,
                                    headers={"User-Agent": http.USER_AGENT})
        code = r.status_code
        r.close()     # la réponse n'est pas lue : rien à en tirer, et elle peut être très longue
    except requests.Timeout:
        return "timeout"
    except (requests.RequestException, ValueError):
        return "network"
    return None if 200 <= code < 300 else str(code)


def _stamp(now):
    return now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def messages(hook, profile, mem, uid, events, cur, snaps, now, countries, min_severity, thresholds=None):
    """Messages à envoyer à ce canal : [(message, fonction à appeler une fois le message accepté)]."""
    lang = "en" if (profile.get("prefs") or {}).get("lang") == "en" else "fr"
    out = []
    if mem.get("hello") is None:
        out.append((hello(hook, lang), lambda: mem.update(hello=_stamp(now))))
    if hook.get("alerts"):
        hits = select(profile, events, mem, uid, now)
        if hits:
            out.append((alert(hits, lang), lambda: mem["ids"].update({_sig(uid, e["id"]): _stamp(now) for e, _ in hits})))
    if "webhook" in seuils.channels(profile.get("prefs")):     # v0.85 : alertes de seuil sur les pays suivis
        todo = [e for e in seuils.pending(profile, thresholds or [], (), countries)
                if parse_iso(e["at"]) >= parse_iso(mem["since"]) and _sig(uid, "seuil", e["id"]) not in mem["ids"]]
        if todo:
            out.append((seuils.message(todo, lang, countries),
                        lambda: mem["ids"].update({_sig(uid, "seuil", e["id"]): _stamp(now) for e in todo})))
    freq = hook.get("brief")
    if brief_mail.due(freq, mem.get("brief"), now.astimezone(PARIS)):
        since = brief_mail.since_for(freq, mem.get("brief"), now)
        b = brief_mail.build(profile, events, cur, brief_mail.reference(snaps, since), since, countries, min_severity)
        mark = {"at": _stamp(now), "freq": freq}
        if freq == "daily" and not (b["near"] or b["changes"] or b["serious"]):
            mem["brief"] = mark
        else:
            out.append((briefing(b, freq, lang, now, countries), lambda: mem.update(brief=mark)))
    return out


def run(events, country_risk, store, settings, log=print, now=None, countries=None, base=None, post=None,
        resolve=socket.getaddrinfo):
    """Point d'entrée appelé par collecte.py, après brief_mail.run (qui garde l'instantané des niveaux).
    Renvoie {hooks, sent, failed, paused}, ou None si rien n'était à faire."""
    now = now or datetime.now(timezone.utc)
    if base is None:
        url, key = ((settings.get("accounts") or {}).get("supabase_url") or "").rstrip("/"), secret("SUPABASE_SERVICE_KEY")
        # robot en ligne seulement : une collecte lancée sur un PC a une autre mémoire et enverrait tout en double
        if not (url and key and os.environ.get("VS_PUBLIC") == "1"):
            return None
        base = Base(url, key)
    try:
        hooks = base.get(PATH)
    except Exception as exc:
        if getattr(getattr(exc, "response", None), "status_code", None) != 404:     # 404 : table pas encore créée
            log(f"  Teams, Slack, webhook : canaux illisibles ({type(exc).__name__})")
        return None
    state = store.setdefault("state", {})
    known, snaps, cur = state.setdefault("webhooks", {}), state.get("brief_snapshots") or {}, brief_mail.snapshot(country_risk)
    thresholds = seuils.recent(state, now)     # changements détectés par seuils.run, appelé juste avant
    current = {_sig("compte", h["user_id"]) for h in hooks}
    for k in [k for k in known if k not in current]:     # canal retiré ou compte supprimé : plus aucune trace
        del known[k]
    out, t0 = {"hooks": len(hooks), "sent": 0, "failed": 0, "paused": 0}, time.monotonic()
    # les canaux jamais servis ou servis il y a le plus longtemps d'abord : le budget de temps ne lèse pas toujours les mêmes
    for h in sorted(hooks, key=lambda h: (known.get(_sig("compte", h["user_id"])) or {}).get("run") or ""):
        if time.monotonic() - t0 > TIME_BUDGET_S:
            log("  Teams, Slack, webhook : temps écoulé, la suite au prochain passage")
            break
        uid, sig = _sig("compte", h["user_id"]), _sig("adresse", h["kind"], h["url"])
        mem = known.get(uid)
        if not mem or mem["sig"] != sig:     # nouvelle adresse : confirmation, et pas de rattrapage
            mem = known[uid] = {"sig": sig, "since": _stamp(now), "hello": None, "ids": {}, "brief": None, "fails": 0}
        mem["run"] = _stamp(now)
        mem["ids"] = {k: v for k, v in mem["ids"].items() if parse_iso(v) > now - KEEP_IDS}
        if mem["fails"] >= MAX_FAILS and parse_iso(mem["tried"]) > now - RETRY:
            out["paused"] += 1
            continue
        try:
            todo = messages(h, h["profiles"], mem, uid, events, cur, snaps, now, countries, settings.get("site_alert_min_severity", 2),
                            thresholds)
        except Exception as exc:     # compte aux données inattendues : les autres canaux sont servis quand même
            out["failed"] += 1
            log(f"  Teams, Slack, webhook : contenu impossible pour un canal ({type(exc).__name__})")
            continue
        error = None
        for msg, done in todo:
            error = send(h["kind"], h["url"], msg, post, resolve)
            mem["tried"] = _stamp(now)
            if error:     # rien n'est marqué comme envoyé : nouvel essai au prochain passage
                mem["fails"] += 1
                out["failed"] += 1
                break
            done()
            mem["fails"] = 0
            out["sent"] += 1
        if todo:     # état affiché dans « Mon compte » : dernier envoi réussi ou motif de l'échec
            try:
                base.patch(f"webhooks?user_id=eq.{quote(str(h['user_id']))}",
                           {"last_error": error, **({} if error else {"last_ok_at": _stamp(now)})})
            except Exception as exc:
                log(f"  Teams, Slack, webhook : état non enregistré ({type(exc).__name__})")
    if hooks:
        log(f"  Teams, Slack, webhook : {out['hooks']} canal(aux) · {out['sent']} message(s) · {out['failed']} échec(s)"
            + (f" · {out['paused']} en pause" if out["paused"] else ""))
    return out
