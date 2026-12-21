"""Alertes événements des plateaux (v0.135) : un e-mail dès qu'un événement de la carte Angor touche un risque suivi.

Chaque plateau qui a activé « Alertes événements » dans sa fenêtre (settings.desk_alerts[id].events = {on, min_sev}) et
choisi des risques de la matrice Angor (bundles, familles, risques : veille/coordination.py, desk_profile) reçoit un
e-mail pour chaque nouvel événement :
- dont la catégorie est l'un de ses risques suivis ;
- d'une gravité au moins égale à son seuil (3 « élevée » par défaut) ;
- situé dans ses zones (pays de ses régions et pays choisis), ou, s'il n'a pas de zone, dans les pays suivis de
  l'organisation : jamais « partout » pour des événements, ce serait le monde entier ;
- récent : vu pour la première fois il y a moins de 6 h et daté de moins de 24 h (un compte rendu tardif d'un fait
  ancien n'est pas une alerte, comme pour les alertes de sites : veille/alertes_sites.py) ; ni démenti, ni détection
  isolée peu fiable.
Chaque événement alerté devient un signal (source « Alerte Angor », nature « fait », à trier dans le Centre de
coordination), avec une ligne de retour par plateau prévenu : mêmes boutons qu'une pré-alerte (utile, déjà su, pas
pertinent), mêmes rapports (Rapports & Analytics, type « Alertes événements »). Un événement n'est alerté qu'une fois par
organisation (evidence.event_id des signaux des 3 derniers jours). Au plus MAX_PER_RUN événements par organisation et
par passage : au-delà, le journal le dit (seuil trop bas ?).
"""
from datetime import timedelta
from html import escape
from urllib.parse import quote

from . import model
from .model import parse_iso

try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:  # pragma: no cover - base des fuseaux absente
    from datetime import timezone
    PARIS = timezone.utc

SOURCE = "Alerte Angor"
FIRST_SEEN = timedelta(hours=6)
MAX_AGE = timedelta(hours=24)
MAX_PER_RUN = 15
SEV = {1: ("faible", "low"), 2: ("modérée", "moderate"), 3: ("élevée", "high"), 4: ("critique", "critical")}
TXT = {
    "fr": {"subject": "[Angor] Alerte {risk} · {place}", "head": "🔔 Alerte événement · {org}",
           "line": "Risque : {risk} · gravité {sev} · {place} · {when} (heure de Paris)",
           "why": "Ce plateau ({desk}) suit ce risque sur cette zone.", "map": "Sur la carte Angor : {url}", "src": "Source : {url}",
           "detail": "Détail de l'incident : {url}"},
    "en": {"subject": "[Angor] Alert {risk} · {place}", "head": "🔔 Event alert · {org}",
           "line": "Risk: {risk} · severity {sev} · {place} · {when} (Paris time)",
           "why": "This desk ({desk}) follows this risk in this area.", "map": "On the Angor map: {url}", "src": "Source: {url}",
           "detail": "Incident details: {url}"},
}


def fresh(events, now):
    """Événements récents et fiables, les plus graves d'abord."""
    from . import brief_mail   # import tardif : brief_mail importe veille.coordination, qui importe ce module
    out = []
    for e in events or []:
        try:
            seen, date = parse_iso(e.get("first_seen") or e["date"]), parse_iso(e["date"])
        except (KeyError, ValueError, TypeError):
            continue
        if e.get("category") not in model.CATEGORIES or e.get("category") == "other" or seen < now - FIRST_SEEN \
                or date < now - MAX_AGE or e.get("confidence") == "low" or (e.get("verified") or {}).get("status") == "false" \
                or brief_mail.doubtful(e):
            continue
        out.append(e)
    return sorted(out, key=lambda e: (int(e.get("severity") or 1), e.get("date") or ""), reverse=True)


def desks_for(e, st, desks, profile):
    """Plateaux qui veulent cet événement : [(plateau, profil)]."""
    from .coordination import org_watch   # import local, comme brief_mail (pas d'import circulaire)
    watch = set(org_watch(st))
    out = []
    for d in desks or []:
        p = profile(st, d["id"])
        ev = p.get("events") or {}
        if not ev.get("on") or p.get("mode") != "pick" or e["category"] not in p.get("risks", []) or not p.get("emails"):
            continue
        if int(e.get("severity") or 1) < int(ev.get("min_sev") or 3):
            continue
        if e.get("country") not in (set(p.get("countries") or []) or watch):
            continue
        out.append((d, p))
    return out


def content(org, e, desk, token, lang, site, verdicts):
    """(objet, texte, html) de l'alerte événement pour un plateau ; boutons de retour si un jeton est fourni."""
    return content_full(org, e, desk, token, lang, site, verdicts, with_map=False)[:3]


def content_full(org, e, desk, token, lang, site, verdicts, with_map=True):
    """(objet, texte, html, images) : v0.165 – mini-carte (position, rayon de l'alerte) et lien vers la fiche de
    l'incident sur angor.fr ; images = [(cid, PNG)] à joindre, vide si la carte n'a pas pu être dessinée."""
    T = TXT[lang]
    from . import mail_style as M   # v0.155 : charte et bloc de retour commun (réponses, note 1-10, commentaire)
    from . import minimap
    risk = model.CATEGORIES[e["category"]][lang]
    place = e.get("place") or e.get("country") or "?"
    when = f"{parse_iso(e['date']).astimezone(PARIS):%d/%m %H:%M}"
    title = " ".join(str(e.get(f"title_{lang}") or e.get("title_fr") or e["title"]).split())[:220]
    url_map = f"{site}/?e={quote(e['id'], safe='')}"
    url_detail = M.incident_url(e["id"], lang, site)
    line = T["line"].format(risk=risk, sev=SEV[int(e.get("severity") or 1)][lang == "en"], place=place, when=when)
    why = T["why"].format(desk=desk.get("code") or desk.get("name"))
    lines = [T["head"].format(org=org["name"]), title, line, "", why, T["detail"].format(url=url_detail), T["map"].format(url=url_map)]
    if e.get("url"):
        lines.append(T["src"].format(url=e["url"]))
    subject = T["subject"].format(risk=risk, place=place)[:180]
    legal = {"fr": "Outil d'aide à la décision – informations non exhaustives, à vérifier.",
             "en": "Decision-support tool – information not exhaustive, to be checked."}[lang]
    fb_text, fb_html = M.feedback(token, lang, verdicts[lang], site) if token else ("", "")
    text = "\n".join(lines) + ("\n\n" + fb_text if fb_text else "") + "\n\n" + legal
    png = minimap.render(e, lang) if with_map else None
    src = (f'<p style="{M.NOTE};margin:6px 0 0">{escape(T["src"].split(":")[0].strip())} : '
           f'<a href="{escape(e["url"])}" style="color:{M.MUTED}">{escape(_host(e["url"]))}</a></p>') if e.get("url") else ""
    inner = (f'<p style="{M.SMALL};margin:0 0 6px">{escape(T["head"].format(org=org["name"]))}</p>'
             f'<h1 style="{M.H1};margin:0 0 8px">{escape(title)}</h1>'
             f'<p style="margin:0;color:{M.INK}">{escape(line)}</p>'
             + (M.minimap_html(lang) if png else "")
             + M.actions_html(url_detail, url_map, lang)
             + f'<p style="{M.NOTE};margin:10px 0 0">{escape(why)}</p>{src}'
             + f'{fb_html}<p style="{M.SMALL};margin-top:14px">{escape(legal)}</p>')
    html_doc = M.shell(inner, lang, "Alerte" if lang == "fr" else "Alert")
    return subject, text, html_doc, ([(M.MAP_CID, png)] if png else [])


def _host(url):
    from urllib.parse import urlparse
    try:
        return urlparse(url).netloc.removeprefix("www.") or url[:60]
    except ValueError:
        return url[:60]


def run_org(db, org, events, now, log, *, profile, lang_of, send, new_token, site, verdicts, smtp=None):
    """Alertes événements d'une organisation. Renvoie (signaux créés, e-mails envoyés)."""
    st, o = org.get("settings") or {}, quote(org["id"])
    desks = db.get(f"ops_desks?select=id,code,name,active&org_id=eq.{o}&active=is.true")
    if not any((profile(st, d["id"]).get("events") or {}).get("on") for d in desks or []):
        return 0, 0
    since = quote((now - timedelta(days=3)).isoformat())
    done = {((s.get("evidence") or {}).get("event_id")) for s in
            db.get(f"ops_signals?select=evidence&org_id=eq.{o}&source=eq.{quote(SOURCE)}&created_at=gte.{since}&limit=2000") or []}
    created = sent = skipped = 0
    for e in fresh(events, now):
        if e["id"] in done:
            continue
        hits = desks_for(e, st, desks, profile)
        if not hits:
            continue
        if created >= MAX_PER_RUN:
            skipped += 1
            continue
        body = {"org_id": org["id"], "source": SOURCE, "nature": "fait", "status": "new",
                "title": " ".join(str(e.get("title_fr") or e["title"]).split())[:300], "family": model.CATEGORIES[e["category"]]["fr"],
                "place": (e.get("place") or e.get("country") or "")[:120],
                "evidence": {"event_id": e["id"], "category": e["category"], "severity": e.get("severity"), "countries": [e.get("country")],
                             "risks": [e["category"]], "url": e.get("url"), "auto": True, "desks": [d.get("code") for d, _ in hits]}}
        try:
            rows = db.post("ops_signals", body)
            signal_id = (rows[0] if isinstance(rows, list) and rows else rows if isinstance(rows, dict) else {}).get("id")
        except Exception as exc:
            log(f"  Coordination « {org['name']} » : alerte événement non créée ({type(exc).__name__})")
            continue
        created += 1
        done.add(e["id"])
        for d, p in hits:
            token = None
            if signal_id:
                tok, digest = new_token()
                try:
                    db.post("ops_signal_feedback", {"org_id": org["id"], "signal_id": signal_id, "desk_id": d["id"], "token_hash": digest})
                    token = tok
                except Exception as exc:
                    log(f"  Coordination : lien de retour non créé ({type(exc).__name__})")
            lang = lang_of(st, d["id"])
            subject, text, html_doc, images = content_full(org, e, d, token, lang, site, verdicts)
            if send(p["emails"], subject, text, html_doc, log, smtp=smtp, images=images):
                sent += 1
    if created or skipped:
        log(f"  Coordination « {org['name']} » : {created} alerte(s) événement, {sent} e-mail(s)"
            + (f", {skipped} événement(s) de plus non alerté(s) (plafond de {MAX_PER_RUN} par passage : seuil de gravité trop bas ?)"
               if skipped else ""))
    return created, sent
