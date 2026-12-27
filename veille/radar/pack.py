"""Paquet d'édition du Radar : ce qu'Angor sait de la semaine écoulée, gelé à l'heure de clôture.

Entrées (aucun accès réseau) : la mémoire du robot (data/store.json : événements triés, cotés et recoupés, avis aux
voyageurs US / UK / FR / CA / DE), l'agenda (data/private/calendar.js ou docs/data/calendar.js) et l'édition précédente
(fiches, liste de suivi, niveaux d'avis, pour la continuité d'une semaine à l'autre).
Sortie : un dictionnaire par région (veille/radar/regions.py) avec les candidats classés, les avis et leurs changements,
l'agenda et les fiches de la semaine précédente. C'est ce paquet, et rien d'autre, que lit la rédaction (writer.py).
Licences : celles des sources de la collecte (doc/CONNECTEURS.md) ; seuls titre, date, lieu et lien sont transmis.
"""
import json
import re
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

from ..config import ROOT
from . import options as opt
from .regions import NAMES, region_of

SEV_POINTS = {1: 1, 2: 3, 3: 8, 4: 20}
CAT_WEIGHT = {"armed_conflict": 1.0, "attack": 1.2, "terrorism": 1.3, "crime": 0.8, "unrest": 0.9, "political": 0.7,
              "health": 1.3, "infrastructure": 1.0, "cyber": 0.9, "earthquake": 0.8, "cyclone": 1.1, "storm": 0.7,
              "flood": 0.8, "wildfire": 0.9, "volcano": 1.0, "drought": 0.4, "landslide": 0.6, "extreme_temp": 0.8,
              "diplomatic": 0.5, "other": 0.4}
NATURAL = {"earthquake", "cyclone", "storm", "flood", "wildfire", "volcano", "drought", "landslide", "extreme_temp"}
WARNING_FEEDS = {"NWS", "Meteoalarm"}   # avertissements météo : regroupés par pays (trop nombreux pour un par ligne)
ADMIRALTY_WEIGHT = {"A": 1.0, "B": 0.9, "C": 0.7, "D": 0.5, "E": 0.35, "F": 0.2}
ADVISORY_SOURCES = {"us_advisories": "US", "fcdo": "UK", "fcdo_advisories": "UK", "uk_advisories": "UK",
                    "meae": "France", "fr_advisories": "France", "ca_advisories": "Canada", "de_advisories": "Germany",
                    "au_advisories": "Australia"}


def week_bounds(now, end=None):
    """(début lundi 00:00, fin dimanche 23:59:59) UTC de la semaine close la plus récente (ou se terminant le jour `end`)."""
    if end:
        last = datetime.fromisoformat(str(end)[:10]).date()
    else:
        today = now.astimezone(timezone.utc).date()
        last = today - timedelta(days=today.weekday() + 1)      # dimanche précédent (lundi → la veille)
    start = last - timedelta(days=6)
    return (datetime.combine(start, time(0, 0), timezone.utc),
            datetime.combine(last, time(23, 59, 59), timezone.utc))


def _iso(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _kept(e):
    """Événement retenu par le contrôle d'entrée d'Angor (veille/triage.py) ? Sans verdict : retenu."""
    status = (e.get("triage") or {}).get("status")
    return status in (None, "ok")


def score(e):
    """Priorité d'un candidat : gravité × catégorie × fiabilité × recoupement (sans unité, pour classer)."""
    sev = SEV_POINTS.get(int(e.get("severity") or 1), 1)
    cat = CAT_WEIGHT.get(e.get("category"), 0.5)
    adm = ADMIRALTY_WEIGHT.get(str(e.get("admiralty") or "C")[:1], 0.6)
    indep = ((e.get("corroboration") or {}).get("independent") or 1)
    return round(sev * cat * adm * (1 + 0.25 * min(indep - 1, 6)), 2)


def _urls(e, n=2):
    out = [s.get("url") for s in (e.get("sources") or []) if s.get("url")]
    if e.get("url") and e["url"] not in out:
        out.insert(0, e["url"])
    return [u for u in out if "news.google.com" not in u][:n] or out[:1]


def _line(e):
    return {"date": str(e.get("date"))[:16], "country": e.get("country"), "place": (e.get("place") or "")[:60],
            "category": e.get("category"), "severity": e.get("severity"), "grade": e.get("admiralty"),
            "independent": (e.get("corroboration") or {}).get("independent"), "source": e.get("source"),
            "title": re.sub(r"\s+", " ", (e.get("title_en") or e.get("title") or ""))[:170], "urls": _urls(e)}


def _warnings(events):
    """Avertissements météo officiels regroupés : {pays: {feed, nombre, niveaux, exemples}}."""
    out = {}
    for e in events:
        k = (e.get("country"), e.get("source"))
        w = out.setdefault(k, {"country": k[0], "feed": k[1], "count": 0, "max_severity": 0, "examples": []})
        w["count"] += 1
        w["max_severity"] = max(w["max_severity"], int(e.get("severity") or 0))
        if len(w["examples"]) < 4 and int(e.get("severity") or 0) >= 3:
            w["examples"].append(f"{str(e.get('date'))[:10]} {(e.get('title') or '')[:90]}")
    return [w for w in out.values() if w["max_severity"] >= 3]


def candidates(events, start, end, cfg):
    """Candidats de la semaine, par région : (lignes classées, avertissements regroupés)."""
    per, warn = {}, {}
    min_nat = int(cfg.get("min_severity_natural", 3))
    for e in events:
        d = _iso(e.get("date"))
        code = region_of(e.get("country"))
        if not d or not (start <= d <= end) or not code or not _kept(e):
            continue
        if e.get("source") in WARNING_FEEDS:
            warn.setdefault(code, []).append(e)
            continue
        if e.get("category") in NATURAL and int(e.get("severity") or 0) < min_nat:
            continue
        per.setdefault(code, []).append(e)
    limit = int(cfg.get("max_candidates_per_region", 45))
    lines = {c: [_line(e) for e in sorted(evs, key=score, reverse=True)[:limit]] for c, evs in per.items()}
    return lines, {c: _warnings(evs) for c, evs in warn.items()}


ISSUER_WORDS = (("state dept", "US"), ("fcdo", "UK"), ("meae", "France"), ("diplomatie", "France"), ("canada", "Canada"),
                ("auswärtiges", "Germany"), ("auswartiges", "Germany"))


def issuer_name(key, name=None):
    """Pays émetteur d'un avis (US, UK, France, Canada, Germany) à partir de la clé ou du nom de la source."""
    if key in ADVISORY_SOURCES:
        return ADVISORY_SOURCES[key]
    low = f"{key} {name or ''}".lower()
    return next((v for w, v in ISSUER_WORDS if w in low), name or key)


def zones(row):
    """(niveau du pays entier, niveau de la zone la plus sensible) d'une ligne d'avis, y compris les lignes d'avant
    la v0.31 (sans ces deux colonnes : le niveau publié sert pour les deux)."""
    base = row[6] if len(row) > 6 and row[6] else row[0]
    mx = row[7] if len(row) > 7 and row[7] else base
    return int(base), int(max(base, mx))


def advisories(store):
    """Niveaux d'avis officiels actuels :
    {iso: {pays émetteur: [niveau, échelle, libellé, mise à jour, url, partiel, niveau du pays entier, niveau maximal]}}.
    « partiel » : l'avis ne vise qu'une partie du pays (ex. MEAE « certaines zones »). Depuis la v0.31, l'édition
    affiche le niveau du pays entier et, à part, celui des zones les plus sensibles (veille/radar/pack.zones)."""
    out = {}
    for key, block in (store.get("advisories") or {}).items():
        issuer = issuer_name(key, block.get("name") if isinstance(block, dict) else None)
        data = block.get("data", {}) if isinstance(block, dict) else {}
        for iso, a in data.items():
            if isinstance(a, dict) and a.get("level") is not None:
                base = a.get("base") or a.get("level")
                out.setdefault(iso, {})[issuer] = [a.get("level"), a.get("scale", 4), (a.get("label") or "")[:90],
                                                   str(a.get("updated") or "")[:10], a.get("url"), bool(a.get("parts")),
                                                   base, max(base, a.get("max") or base)]
    return out


def advisory_changes(current, previous):
    """Changements de niveau depuis l'édition précédente : [{iso, issuer, before, after}]."""
    out = []
    for iso, by in current.items():
        for issuer, row in by.items():
            old = ((previous or {}).get(iso) or {}).get(issuer)
            if old and zones(old) != zones(row):
                (b0, m0), (b1, m1) = zones(old), zones(row)
                out.append({"iso": iso, "issuer": issuer, "before": b0, "after": b1, "label": row[2],
                            **({"zones_before": m0, "zones_after": m1} if (m0, m1) != (b0, b1) else {})})
    return out


def load_agenda():
    """Agenda des 12 mois (écrit par veille/agenda.py) ; [] s'il est absent."""
    for p in (ROOT / "data" / "private" / "calendar.js", ROOT / "docs" / "data" / "calendar.js"):
        if p.exists():
            text = p.read_text(encoding="utf-8")
            try:
                return json.loads(text[text.index("{"):text.rindex("}") + 1]).get("events", [])
            except ValueError:
                return []
    return []


def _wanted(e, scope, theme):
    """Un événement entre-t-il dans les zones et le thème demandés ? (v0.211)"""
    code = region_of(e.get("country"))
    if code not in scope or (scope[code] and str(e.get("country")).upper() not in scope[code]):
        return False
    return theme == "both" or (e.get("category") in opt.HEALTH_LEADS if theme == "health" else e.get("category") != "health")


def agenda_for(agenda, code, end, days):
    a, b = (end + timedelta(days=1)).date().isoformat(), (end + timedelta(days=days)).date().isoformat()
    keep = ("election", "strike", "summit", "religious", "anniversary", "other")
    return [{"date": e["d"], "country": e.get("iso"), "type": e["type"], "title": e.get("t_en") or e.get("t_fr")}
            for e in agenda if a <= e["d"] <= b and e["type"] in keep and (e.get("iso") is None or region_of(e["iso"]) == code)]


def previous_for(prev, code):
    """Fiches et suivi de l'édition précédente pour une région (continuité du cycle de vie)."""
    if not prev:
        return {"cards": [], "watch": []}
    reg = next((r for r in prev.get("regions", []) if r.get("code") == code), {})
    cards = [{"id": c["id"], "place": c.get("place"), "head": c.get("head"), "pr": c.get("pr"), "life": c.get("life")}
             for c in reg.get("cards", [])]
    ids = {c["id"] for c in cards}
    return {"cards": cards, "watch": [w for w in prev.get("watch", []) if w.get("id") in ids]}


def build(store, settings, now, prev=None, end=None, agenda=None, options=None):
    """Paquet complet de l'édition. settings : contenu de config/radar.json ; options : réglages demandés dans l'onglet
    « Analyste IA » (options.clean) ; sans eux, édition mondiale de la semaine en anglais."""
    o = options or opt.DEFAULT
    start, stop = opt.bounds(o, now) if options else week_bounds(now, end)
    scope = opt.scope(o)
    cfg = settings.get("pack") or {}
    events = [e for e in (store.get("events") or {}).values() if _wanted(e, scope, o["theme"])]
    lines, warns = candidates(events, start, stop, cfg)
    adv = {i: a for i, a in advisories(store).items() if region_of(i) in scope and i in (scope[region_of(i)] or [i])}
    changes = advisory_changes(adv, (prev or {}).get("advisories"))
    agenda = load_agenda() if agenda is None else agenda
    srcs = settings.get("sources") or {}
    regions = []
    for code, only in scope.items():
        isos = {i for i, _ in adv.items() if region_of(i) == code}
        regions.append({
            "code": code, "name": opt.region_name(code, only, o["lang"]), "name_en": NAMES[code], "only": only,
            "candidates": lines.get(code, []),
            "warnings": warns.get(code, []),
            "advisories": {i: adv[i] for i in sorted(isos)},
            "advisory_changes": [c for c in changes if region_of(c["iso"]) == code],
            "agenda": [a for a in agenda_for(agenda, code, stop, int(cfg.get("agenda_days", 14)))
                       if not only or a["country"] in only + [None]],
            "previous": previous_for(prev, code),
            "sources": srcs.get("global", []) + srcs.get(code, []),
        })
    return {"week_start": start.date().isoformat(), "week_end": stop.date().isoformat(), "freeze": stop.isoformat(),
            "built": now.astimezone(timezone.utc).replace(microsecond=0).isoformat(), "advisories": adv,
            "events_in_week": sum(len(v) for v in lines.values()), "regions": regions, "options": o,
            "days": (stop.date() - start.date()).days + 1}


def load_store(path=None):
    p = Path(path) if path else ROOT / "data" / "store.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
