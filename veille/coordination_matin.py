"""Point du matin d'un plateau (v0.200) : un seul e-mail par jour, facultatif, à la place de rappels un par un.

Deux rubriques, chacune omise si elle est vide ; sans rien à dire, aucun e-mail ne part :
1. **Pré-alertes sans retour** : envoyées à cette liste depuis 6 h à 72 h, encore ouvertes, auxquelles personne n'a répondu.
2. **À surveiller** : scénarios entre 60 % et 100 % de leur seuil dans le périmètre du plateau (mêmes règles d'envoi qu'une
   pré-alerte : veille/coordination.py, desk_wants). Ce n'est pas une alerte ; c'est ce qui pourrait en devenir une.

Réglages : settings.desk_alerts[id].digest (plateau) et settings.daily_digest (liste générale), désactivés par défaut. Envoi à la
première collecte après 7 h (heure de Paris), jamais après midi ; settings.digest_done garde la date du dernier envoi.
"""
from datetime import datetime, timedelta, timezone
from html import escape
from urllib.parse import quote

try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:  # pragma: no cover - base des fuseaux absente
    PARIS = timezone.utc

FROM_H, TO_H = 7, 12
MIN_AGE, MAX_AGE = timedelta(hours=6), timedelta(hours=72)
MIN_RATIO, MAX_LINES = 0.6, 5
TXT = {
    "fr": {"subject": "[Angor] Point du matin · {desk} · {n}", "title": "Point du matin", "lead": "{desk}, {d:%d/%m} : ce qui attend une réponse, et ce qui monte sans être encore une alerte.",
           "open_h": "Pré-alertes sans retour", "open_p": "Répondez avec les boutons de l'e-mail d'origine : dix secondes suffisent à régler les suivantes.",
           "sent": "envoyée le {d:%d/%m à %H:%M}", "watch_h": "À surveiller", "watch_p": "Sous le seuil d'alerte : aucune action attendue.",
           "pct": "{p} % du seuil", "fact": "Principal indice : {f}", "btn": "Ouvrir la Coordination", "kicker": "Point du matin", "general": "liste générale",
           "n_open": "{n} sans retour", "n_watch": "{n} à surveiller", "legal": "Outil d'aide à la décision – informations non exhaustives, à vérifier."},
    "en": {"subject": "[Angor] Morning update · {desk} · {n}", "title": "Morning update", "lead": "{desk}, {d:%d/%m}: what is waiting for an answer, and what is rising without being an alert yet.",
           "open_h": "Pre-alerts without feedback", "open_p": "Answer with the buttons in the original email: ten seconds are enough to tune the next ones.",
           "sent": "sent on {d:%d/%m at %H:%M}", "watch_h": "To watch", "watch_p": "Below the alert threshold: no action expected.",
           "pct": "{p} % of the threshold", "fact": "Main clue: {f}", "btn": "Open Coordination", "kicker": "Morning update", "general": "general list",
           "n_open": "{n} without feedback", "n_watch": "{n} to watch", "legal": "Decision-support tool – information not exhaustive, to be checked."},
}


def _dt(v):
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def wanted(st, desks):
    """Listes qui ont demandé le point du matin : [(id du plateau ou None, nom, adresses)]."""
    from . import coordination as C   # import tardif : coordination importe ce module
    out, prof = [], st.get("desk_alerts") or {}
    if st.get("daily_digest"):
        out.append((None, None, C.clean_emails(st.get("alert_emails"))))
    for d in desks or []:
        if (prof.get(d["id"]) or {}).get("digest"):
            out.append((d["id"], d.get("name") or d.get("code"), C.desk_profile(st, d["id"])["emails"]))
    return [x for x in out if x[2]]


def due(st, now):
    loc = now.astimezone(PARIS)
    return FROM_H <= loc.hour < TO_H and st.get("digest_done") != f"{loc:%Y-%m-%d}"


def unanswered(signals, feedback, desk_id, now):
    """Pré-alertes de cette liste, ouvertes et sans réponse, les plus récentes d'abord."""
    mine = [f for f in feedback or [] if f.get("desk_id") == desk_id]
    waiting = {f["signal_id"] for f in mine if not f.get("verdict")} - {f["signal_id"] for f in mine if f.get("verdict")}
    out = [s for s in signals or [] if s.get("id") in waiting and str(s.get("source") or "").startswith("Anticipation") and s.get("status") in ("new", "watch")
           and (at := _dt(s.get("created_at"))) and MIN_AGE <= now - at <= MAX_AGE]
    return sorted(out, key=lambda s: str(s["created_at"]), reverse=True)


def rising(results, st, desk_id):
    """Zones « à surveiller » qui concernent la liste, les plus proches du seuil d'abord ; une seule par scénario."""
    from . import coordination as C
    prof, out = C.desk_profile(st, desk_id) if desk_id else None, []
    for r in results or []:
        if r.get("level") != "watch":
            continue
        zones = [z for z in C.fresh(r) if (z["score"] or 0) >= MIN_RATIO * (z["threshold"] or 1) and (prof is None or C.desk_wants(prof, z, desk_id))]
        if zones:
            out.append(max(zones, key=lambda z: z["score"] / (z["threshold"] or 1)))
    return sorted(out, key=lambda z: -z["score"] / (z["threshold"] or 1))


def content(name, waiting, watch, now, lang, site):
    """(objet, texte, html) du point du matin d'une liste."""
    from . import coordination as C
    from . import coordination_suivi as S, mail_style as M
    T, tr, sep = TXT[lang], (C.to_en if lang == "en" else (lambda x: x)), " : " if lang == "fr" else ": "
    name = name or T["general"]
    rows_open = []
    for s in waiting[:MAX_LINES]:
        title = str(s.get("title") or "")
        if lang == "en":   # titre du signal en français : on le recompose à partir du nom du scénario
            title = tr(title.split(" : ", 1)[-1].split(" · ", 1)[0]) + (" · " + title.split(" · ", 1)[1] if " · " in title else "")
        levee = S.phrase(s, lang)
        rows_open.append((title, T["sent"].format(d=_dt(s["created_at"]).astimezone(PARIS)) + (f" · {levee}" if levee else ""), C.proof_url({"signal_id": s["id"]}, lang)))
    rows_watch = []
    for z in watch[:MAX_LINES]:
        area = C._area(C.focus(z), lang) or C._zone(z, lang)
        fact = C._headline({**z, "countries": [], "zones": []}, lang)
        rows_watch.append((tr(z["name"]) + (f" · {area}" if area else ""), T["pct"].format(p=round(100 * z["score"] / (z["threshold"] or 1))), T["fact"].format(f=fact[:140]) if fact else ""))
    n = " · ".join(x for x in (T["n_open"].format(n=len(waiting)) if waiting else "", T["n_watch"].format(n=len(watch)) if watch else "") if x)
    lead, url = T["lead"].format(desk=name, d=now.astimezone(PARIS)), f"{site}/coordination.html#antic"
    text, body = [T["title"], lead], f'<h1 style="{M.H1}">{escape(T["title"])}</h1><p style="margin:0 0 4px">{escape(lead)}</p>'
    if rows_open:
        text += ["", T["open_h"]] + [f"• {t} ({w})\n     {u}" for t, w, u in rows_open] + [T["open_p"]]
        body += f'<h2 style="{M.H2}">{escape(T["open_h"])}</h2>' + "".join(
            f'<div style="{M.item(M.RED)}"><a href="{escape(u)}" style="{M.LINK}">{escape(t)}</a><div style="{M.SMALL}">{escape(w)}</div></div>' for t, w, u in rows_open) \
            + f'<p style="{M.NOTE}">{escape(T["open_p"])}</p>'
    if rows_watch:
        text += ["", T["watch_h"]] + [f"• {t}{sep}{p}" + (f"\n     {f}" if f else "") for t, p, f in rows_watch] + [T["watch_p"]]
        body += f'<h2 style="{M.H2}">{escape(T["watch_h"])}</h2>' + "".join(
            f'<div style="{M.item(M.TEAL)}"><strong>{escape(t)}</strong> <span style="{M.SMALL}">{escape(p)}</span>' + (f'<div style="{M.NOTE}">{escape(f)}</div>' if f else "") + "</div>"
            for t, p, f in rows_watch) + f'<p style="{M.NOTE}">{escape(T["watch_p"])}</p>'
    text += ["", f"{T['btn']}{sep}{url}", "", T["legal"]]
    body += f'<p style="margin:18px 0 0"><a href="{url}" style="{M.BUTTON}">{escape(T["btn"])}</a></p><p style="{M.SMALL};margin-top:14px">{escape(T["legal"])}</p>'
    return T["subject"].format(desk=name, n=n), "\n".join(text), M.shell(body, lang, T["kicker"])


def run_org(db, org, st, results, signals, desks, now, log, *, send, lang_of, site):
    """Point du matin de chaque liste qui l'a demandé. Renvoie le nombre d'e-mails envoyés."""
    lists = wanted(st, desks)
    if not lists or not due(st, now):
        return 0
    o = quote(org["id"])
    since = quote((now - MAX_AGE).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    feedback = db.get(f"ops_signal_feedback?select=signal_id,desk_id,verdict&org_id=eq.{o}&sent_at=gte.{since}&limit=5000") or []
    # noté avant l'envoi, sur des réglages relus à l'instant (comme le bilan mensuel) : ni doublon, ni réglage écrasé
    cur = (db.get(f"ops_orgs?select=settings&id=eq.{o}") or [{}])[0].get("settings") or st
    db.patch(f"ops_orgs?id=eq.{o}", {"settings": {**cur, "digest_done": f"{now.astimezone(PARIS):%Y-%m-%d}"}})
    sent = 0
    for desk_id, name, emails in lists:
        waiting, watch = unanswered(signals, feedback, desk_id, now), rising(results, st, desk_id)
        if not waiting and not watch:
            continue
        if send(emails, *content(name, waiting, watch, now, lang_of(st, desk_id), site), log):
            sent += 1
    log(f"  Coordination « {org['name']} » : point du matin envoyé à {sent} liste(s) sur {len(lists)}")
    return sent
