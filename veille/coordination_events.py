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

Suivi (v0.176) : pendant 3 jours, un incident déjà alerté est relu à chaque passage. S'il s'aggrave (gravité plus haute),
est démenti, ou se confirme (une seule source au départ, puis 3 sources indépendantes ou une source officielle), les
mêmes plateaux reçoivent une mise à jour, au plus MAX_FOLLOW par incident. Le signal garde l'état annoncé et la liste des
mises à jour (evidence.updates) ; un signal « ignoré » n'est plus suivi.
"""
from datetime import timedelta
from html import escape
from urllib.parse import quote

from . import model, triage
from .geo import haversine_km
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
MAX_FOLLOW = 3
SEV = {1: ("faible", "low"), 2: ("modérée", "moderate"), 3: ("élevée", "high"), 4: ("critique", "critical")}
TXT = {
    "fr": {"lvl": ("faible", "modéré", "élevé", "critique"), "head": "🔔 Alerte événement · {org}",
           "why": "Ce plateau ({desk}) suit ce risque sur cette zone.", "map": "Sur la carte Angor : {url}", "src": "Source : {url}",
           "detail": "Détail de l'incident : {url}",
           "facts": ("Risque", "Gravité", "Lieu", "Quand", "Fiabilité"), "paris": "heure de Paris", "sources": "{n} sources indépendantes",
           "one": "une seule source", "to_check": "à confirmer avant de décider", "unread": "non relue par l'IA",
           "rel": {"A": "source officielle ou très fiable", "B": "source fiable", "C": "source assez fiable", "D": "source peu sûre", "E": "source peu fiable", "F": "fiabilité inconnue"},
           "up_short": {"worse": "aggravation", "withdrawn": "alerte retirée", "false": "démenti", "confirmed": "confirmé"}, "whys": "Ces plateaux ({desk}) suivent ce risque sur cette zone.", "up_head": "🔁 Mise à jour d'un incident déjà signalé · {org}", "since": "Premier signalement : {when}",
           "up": {"worse": "gravité relevée de « {a} » à « {b} »", "withdrawn": "alerte retirée : ce n'est pas un nouvel incident", "false": "information démentie", "confirmed": "information confirmée ({n} sources indépendantes)"},
           "up_do": {"worse": "Réévaluez les mesures déjà prises.", "withdrawn": "Après relecture, l'article ne rapporte pas de fait nouveau (réaction, analyse ou suites d'un fait connu). Aucune action n'est nécessaire.", "false": "Les mesures prises sur cette base peuvent être levées après vérification.", "confirmed": "L'incident reposait sur une seule source ; il est maintenant recoupé."}},
    "en": {"lvl": ("low", "moderate", "high", "critical"), "head": "🔔 Event alert · {org}",
           "why": "This desk ({desk}) follows this risk in this area.", "map": "On the Angor map: {url}", "src": "Source: {url}",
           "detail": "Incident details: {url}",
           "facts": ("Risk", "Severity", "Place", "When", "Reliability"), "paris": "Paris time", "sources": "{n} independent sources",
           "one": "single source", "to_check": "to be confirmed before deciding", "unread": "not reviewed by the AI",
           "rel": {"A": "official or very reliable source", "B": "reliable source", "C": "fairly reliable source", "D": "uncertain source", "E": "unreliable source", "F": "unknown reliability"},
           "up_short": {"worse": "worsening", "withdrawn": "alert withdrawn", "false": "denied", "confirmed": "confirmed"}, "whys": "These desks ({desk}) follow this risk in this area.", "up_head": "🔁 Update on an incident already reported · {org}", "since": "First reported: {when}",
           "up": {"worse": "severity raised from “{a}” to “{b}”", "withdrawn": "alert withdrawn: this is not a new incident", "false": "information denied", "confirmed": "information confirmed ({n} independent sources)"},
           "up_do": {"worse": "Reassess the measures already taken.", "withdrawn": "On review, the article does not report a new fact (reaction, analysis or aftermath of a known one). No action is needed.", "false": "Measures taken on this basis can be lifted after checking.", "confirmed": "The incident relied on a single source; it is now cross-checked."}},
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
                or brief_mail.doubtful(e) or not triage.alertable(e):
            continue
        out.append(e)
    return sorted(out, key=lambda e: (int(e.get("severity") or 1), e.get("date") or ""), reverse=True)


def desks_for(e, st, desks, profile):
    """Plateaux qui veulent cet événement : [(plateau, profil)]."""
    from .coordination import fr_region, in_scope, org_watch   # import local, comme brief_mail (pas d'import circulaire)
    watch = set(org_watch(st))
    out = []
    for d in desks or []:
        p = profile(st, d["id"])
        ev = p.get("events") or {}
        if not ev.get("on") or p.get("mode") != "pick" or e["category"] not in p.get("risks", []) or not p.get("emails"):
            continue
        if int(e.get("severity") or 1) < int(ev.get("min_sev") or 3):
            continue
        zones, where = p.get("countries") or [], e.get("country")
        if not zones:
            if where not in watch:
                continue
        else:   # v0.199 : régions françaises du plateau ; un fait placé au pays près vaut pour toutes
            fr = None
            if where == "FR" and e.get("precision") != "country" and e.get("lat") is not None and e.get("lon") is not None:
                fr = [fr_region(float(e["lat"]), float(e["lon"])) or "?"]
            if not in_scope(zones, [where], fr):
                continue
        out.append((d, p))
    return out


def reliability(e, lang):
    """Fiabilité en clair : source, nombre de sources indépendantes, et « à confirmer » si l'information reste fragile."""
    T, adm = TXT[lang], str(e.get("admiralty") or "")
    n = int((e.get("corroboration") or {}).get("independent") or 1)
    out = [T["rel"].get(adm[:1], T["rel"]["F"]), T["sources"].format(n=n) if n > 1 else T["one"]]
    if n < 2 and adm[:1] not in ("A", "B"):
        out.append(T["to_check"])
    if e.get("unread_ok"):
        out.append(T["unread"])
    return " · ".join(out)


def content(org, e, desk, token, lang, site, verdicts):
    """(objet, texte, html) de l'alerte événement pour un plateau ; boutons de retour si un jeton est fourni."""
    return content_full(org, e, desk, token, lang, site, verdicts, with_map=False)[:3]


def content_full(org, e, desk, token, lang, site, verdicts, with_map=True, update=None):
    """(objet, texte, html, images) : v0.165 – mini-carte (position, rayon de l'alerte) et lien vers la fiche de
    l'incident sur angor.fr ; images = [(cid, PNG)] à joindre, vide si la carte n'a pas pu être dessinée.
    v0.176 : fiche en cinq lignes (risque, gravité, lieu, quand, fiabilité) et résumé ; update = mise à jour d'un incident
    déjà signalé ({kind, from, to, n, first})."""
    T = TXT[lang]
    from . import mail_style as M   # v0.155 : charte et bloc de retour commun (réponses, note 1-10, commentaire)
    from . import minimap, phrases
    risk = model.CATEGORIES[e["category"]][lang]
    place = e.get("place") or e.get("country") or "?"
    when = f"{parse_iso(e['date']).astimezone(PARIS):%d/%m %H:%M}"
    title = " ".join(str(e.get(f"title_{lang}") or e.get("title_fr") or e["title"]).split())[:220]
    url_map = f"{site}/?e={quote(e['id'], safe='')}"
    url_detail = M.incident_url(e["id"], lang, site)
    sev = SEV[int(e.get("severity") or 1)][lang == "en"]
    summary = " ".join(str(e.get(f"summary_{lang}") or (e.get("summary_fr") if lang == "fr" else None) or e.get("summary") or "").split())
    if not summary or summary.startswith(phrases.GENERIC) or summary.startswith("Détecté dans la presse"):   # v0.209 : une phrase qui dit ce qui s'est passé
        summary = e.get(f"fact_{lang}") or phrases.event(e, lang, PARIS)
    summary = "" if summary[:80] == title[:80] else summary[:320] + ("…" if len(summary) > 320 else "")
    facts = list(zip(T["facts"], (risk, sev, place, f"{when} ({T['paris']})", reliability(e, lang)), strict=True))
    head = T["head"].format(org=org["name"])
    what = do = ""
    if update:
        what = T["up"][update["kind"]].format(a=SEV[update.get("from") or 1][lang == "en"], b=SEV[update.get("to") or 1][lang == "en"], n=update.get("n") or 1)
        do, head = T["up_do"][update["kind"]], T["up_head"].format(org=org["name"])
        if update.get("first"):
            do += " " + T["since"].format(when=f"{parse_iso(update['first']).astimezone(PARIS):%d/%m %H:%M}") + "."
    why = T["whys" if desk.get("many") else "why"].format(desk=desk.get("code") or desk.get("name"))
    colon = " : " if lang == "fr" else ": "
    lines = [head, title] + ([what[:1].upper() + what[1:] + ". " + do] if update else []) + ([summary] if summary else []) + [""]
    lines += [f"{k}{colon}{v}" for k, v in facts] + ["", why, T["detail"].format(url=url_detail), T["map"].format(url=url_map)]
    if e.get("url"):
        lines.append(T["src"].format(url=e["url"]))
    town = place.split(",")[0].strip()
    desc = (f"{T['up_short'][update['kind']]}{colon}" if update else "") + title + ("" if town.lower() in title.lower() or len(town) > 40 else f" ({town})")
    subject = M.subject("update" if update else "alert", risk, T["lvl"][int(e.get("severity") or 1) - 1], desc, lang)
    legal = {"fr": "Outil d'aide à la décision – informations non exhaustives, à vérifier.",
             "en": "Decision-support tool – information not exhaustive, to be checked."}[lang]
    fb_text, fb_html = M.feedback(token, lang, verdicts[lang], site) if token else ("", "")
    text = "\n".join(lines) + ("\n\n" + fb_text if fb_text else "") + "\n\n" + legal
    png = minimap.render(e, lang) if with_map else None
    src = (f'<p style="{M.NOTE};margin:6px 0 0">{escape(T["src"].split(":")[0].strip())} : '
           f'<a href="{escape(e["url"])}" style="color:{M.MUTED}">{escape(_host(e["url"]))}</a></p>') if e.get("url") else ""
    pill = f"display:inline-block;padding:1px 9px;border-radius:10px;color:#fff;background:{M.SEV[int(e.get('severity') or 1)]}"
    rows = "".join(f'<tr><td style="padding:3px 14px 3px 0;color:{M.MUTED};vertical-align:top;white-space:nowrap">{escape(k)}</td><td style="padding:3px 0">'
                   + (f'<span style="{pill}">{escape(v)}</span>' if i == 1 else escape(v)) + "</td></tr>" for i, (k, v) in enumerate(facts))
    banner = (f'<div style="border-left:4px solid {M.RED};background:#fff;padding:10px 14px;margin:0 0 12px"><b>{escape(what[:1].upper() + what[1:])}.</b> '
              f'{escape(do)}</div>') if update else ""
    inner = (f'<p style="{M.SMALL};margin:0 0 6px">{escape(head)}</p>'
             f'<h1 style="{M.H1};margin:0 0 8px">{escape(title)}</h1>'
             + banner + (f'<p style="margin:0 0 10px;color:{M.INK}">{escape(summary)}</p>' if summary else "")
             + f'<table role="presentation" style="border-collapse:collapse;font:14px/1.45 Arial,sans-serif;color:{M.INK}">{rows}</table>'
             + (M.minimap_html(lang, url_detail) if png else "")
             + M.actions_html(url_detail, url_map, lang)
             + f'<p style="{M.NOTE};margin:10px 0 0">{escape(why)}</p>{src}'
             + f'{fb_html}<p style="{M.SMALL};margin-top:14px">{escape(legal)}</p>')
    html_doc = M.shell(inner, lang, ("Mise à jour" if lang == "fr" else "Update") if update else ("Alerte" if lang == "fr" else "Alert"))
    return subject, text, html_doc, ([(M.MAP_CID, png)] if png else [])


def _host(url):
    from urllib.parse import urlparse
    try:
        return urlparse(url).netloc.removeprefix("www.") or url[:60]
    except ValueError:
        return url[:60]


SAME_KM, SAME_WINDOW = 10, timedelta(hours=6)


def recipients(hits, st, lang_of):
    """v0.184 : [(adresses, plateau(x), langue)] – une adresse inscrite sur plusieurs plateaux reçoit un seul e-mail, qui les cite."""
    by_addr = {}
    for d, p in hits:
        for a in p["emails"]:
            by_addr.setdefault(a.strip().lower(), (a, []))[1].append(d)
    groups = {}
    for a, desks in by_addr.values():
        groups.setdefault(tuple(d["id"] for d in desks), ([], desks))[0].append(a)
    return [(addr, {"id": desks[0]["id"], "code": ", ".join(d.get("code") or d.get("name") or "?" for d in desks), "many": len(desks) > 1}, lang_of(st, desks[0]["id"]))
            for addr, desks in groups.values()]


def same_incident(e, seen_at, sent):
    """Incident déjà annoncé tout près (même risque, moins de 10 km, moins de 6 h d'écart, pas plus grave) ? sent = preuves des
    alertes déjà parties. Un incident situé au pays près n'est jamais regroupé ainsi."""
    if e.get("precision") == "country" or e.get("lat") is None:
        return False
    return any(p.get("category") == e["category"] and p.get("lat") is not None and int(e.get("severity") or 1) <= int(p.get("severity") or 1)
               and abs(seen_at - p["_at"]) <= SAME_WINDOW and haversine_km(e["lat"], e["lon"], p["lat"], p["lon"]) <= SAME_KM for p in sent)


def change(e, ev):
    """Ce qui a changé depuis l'alerte (evidence du signal) : {kind, from, to, n} ou None. Une seule mise à jour par passage."""
    was, now_ = int(ev.get("severity") or 1), int(e.get("severity") or 1)
    kinds = {u.get("kind") for u in ev.get("updates") or []}
    if kinds & {"false", "withdrawn"}:
        return None
    if (e.get("triage") or {}).get("status") in ("noise", "context", "invalid"):   # v0.209 : retirée de la carte après relecture
        return {"kind": "withdrawn"}
    if len(ev.get("updates") or []) >= MAX_FOLLOW:
        return None
    if (e.get("verified") or {}).get("status") == "false":
        return {"kind": "false"}
    if now_ > was:
        return {"kind": "worse", "from": was, "to": now_}
    c = e.get("corroboration") or {}
    n = int(c.get("independent") or 1)
    if "confirmed" not in kinds and ev.get("sources") == 1 and n > 1 and (n >= 3 or "officiel" in (c.get("kinds") or [])):
        return {"kind": "confirmed", "n": n}
    return None


def follow(db, org, st, signals, events, desks, now, log, *, everything=None, profile, lang_of, send, site, verdicts, smtp=None):
    """Mises à jour des incidents déjà alertés, aux plateaux déjà prévenus. Renvoie le nombre d'e-mails envoyés."""
    by_id = {}
    for e in [*(events or []), *(everything or [])]:   # la carte d'abord ; puis les fiches retirées, pour dire qu'elles le sont
        for i in [e.get("id"), *(e.get("merged") or [])]:
            by_id.setdefault(i, e)
    sent = 0
    for s in signals:
        ev = s.get("evidence") or {}
        e = by_id.get(ev.get("event_id"))
        up = change(e, ev) if e and s.get("id") and s.get("status") != "ignored" else None
        if not up:
            continue
        ups = [*(ev.get("updates") or []), {**up, "at": now.isoformat()}]
        try:   # noté avant l'envoi : au pire une mise à jour manque, jamais un e-mail répété toutes les 30 minutes
            db.patch(f"ops_signals?id=eq.{quote(str(s['id']))}", {"evidence": {**ev, "severity": max(int(ev.get("severity") or 1), int(e.get("severity") or 1)), "updates": ups},
                                                                          **({"status": "ignored"} if up["kind"] == "withdrawn" and s.get("status") == "new" else {})})
        except Exception as exc:
            log(f"  Coordination « {org['name']} » : mise à jour non enregistrée ({type(exc).__name__})")
            continue
        if up["kind"] == "withdrawn" and parse_iso(s.get("created_at") or now.isoformat()) < now - MAX_AGE:   # trop tard pour un e-mail : noté dans Angor
            continue
        hits = [(d, p) for d in desks if d.get("code") in (ev.get("desks") or []) and ((p := profile(st, d["id"])).get("events") or {}).get("on") and p.get("emails")]
        for emails, desk, lang in recipients(hits, st, lang_of):
            subject, text, html_doc, images = content_full(org, e, desk, None, lang, site, verdicts, update={**up, "first": s.get("created_at")})
            if send(emails, subject, text, html_doc, log, smtp=smtp, images=images):
                sent += 1
    return sent


def run_org(db, org, events, now, log, *, everything=None, profile, lang_of, send, new_token, site, verdicts, smtp=None):
    """Alertes événements d'une organisation. Renvoie (signaux créés, e-mails envoyés)."""
    st, o = org.get("settings") or {}, quote(org["id"])
    desks = db.get(f"ops_desks?select=id,code,name,active&org_id=eq.{o}&active=is.true")
    if not any((profile(st, d["id"]).get("events") or {}).get("on") for d in desks or []):
        return 0, 0
    since = quote((now - timedelta(days=3)).isoformat())
    signals = (db.get(f"ops_signals?select=id,status,created_at,evidence&org_id=eq.{o}&source=eq.{quote(SOURCE)}&created_at=gte.{since}&limit=2000") or [])
    done = {(s.get("evidence") or {}).get("event_id") for s in signals}
    updates = follow(db, org, st, signals, events, desks, now, log, everything=everything, profile=profile, lang_of=lang_of, send=send, site=site, verdicts=verdicts, smtp=smtp)
    created = sent = skipped = twins = 0
    told = [{**(s.get("evidence") or {}), "_at": parse_iso(s["created_at"])} for s in signals if s.get("created_at")]
    for e in fresh(events, now):
        if e["id"] in done or any(m in done for m in e.get("merged") or []):   # même incident, fiches fusionnées depuis
            continue
        hits = desks_for(e, st, desks, profile)
        if not hits:
            continue
        if same_incident(e, parse_iso(e.get("first_seen") or e["date"]), told):   # visible sur la carte, sans nouvel e-mail
            twins += 1
            continue
        if created >= MAX_PER_RUN:
            skipped += 1
            continue
        body = {"org_id": org["id"], "source": SOURCE, "nature": "fait", "status": "new",
                "title": " ".join(str(e.get("title_fr") or e["title"]).split())[:300], "family": model.CATEGORIES[e["category"]]["fr"],
                "place": (e.get("place") or e.get("country") or "")[:120],
                "evidence": {"event_id": e["id"], "title_en": " ".join(str(e.get("title_en") or "").split())[:300] or None, "category": e["category"], "severity": e.get("severity"), "sources": int((e.get("corroboration") or {}).get("independent") or 1), "countries": [e.get("country")],
                             "lat": None if e.get("precision") == "country" else e.get("lat"), "lon": None if e.get("precision") == "country" else e.get("lon"),
                             "risks": [e["category"]], "url": e.get("url"), "auto": True, "desks": [d.get("code") for d, _ in hits]}}
        try:
            rows = db.post("ops_signals", body)
            signal_id = (rows[0] if isinstance(rows, list) and rows else rows if isinstance(rows, dict) else {}).get("id")
        except Exception as exc:
            log(f"  Coordination « {org['name']} » : alerte événement non créée ({type(exc).__name__})")
            continue
        created += 1
        done.add(e["id"])
        told.append({**body["evidence"], "_at": parse_iso(e.get("first_seen") or e["date"])})
        tokens = {}
        for d, _ in hits:   # une ligne de retour par plateau prévenu (bilans) ; l'e-mail porte le lien du premier
            if signal_id:
                tok, digest = new_token()
                try:
                    db.post("ops_signal_feedback", {"org_id": org["id"], "signal_id": signal_id, "desk_id": d["id"], "token_hash": digest})
                    tokens[d["id"]] = tok
                except Exception as exc:
                    log(f"  Coordination : lien de retour non créé ({type(exc).__name__})")
        for emails, desk, lang in recipients(hits, st, lang_of):
            subject, text, html_doc, images = content_full(org, e, desk, tokens.get(desk["id"]), lang, site, verdicts)
            if send(emails, subject, text, html_doc, log, smtp=smtp, images=images):
                sent += 1
    if updates:
        log(f"  Coordination « {org['name']} » : {updates} mise(s) à jour d'incident envoyée(s)")
    if twins:
        log(f"  Coordination « {org['name']} » : {twins} événement(s) voisin(s) d'une alerte déjà envoyée, sans nouvel e-mail")
    if created or skipped:
        log(f"  Coordination « {org['name']} » : {created} alerte(s) événement, {sent} e-mail(s)"
            + (f", {skipped} événement(s) de plus non alerté(s) (plafond de {MAX_PER_RUN} par passage : seuil de gravité trop bas ?)"
               if skipped else ""))
    return created, sent + updates
