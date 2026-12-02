"""IODA – coupures d'internet par pays, mesurées (v0.36). https://ioda.inetintel.cc.gatech.edu

Internet Outage Detection and Analysis (Internet Intelligence Lab, Georgia Tech, anciennement CAIDA) détecte les chutes de
connectivité à partir de trois mesures indépendantes (routage BGP, sondage actif, trafic du « télescope » réseau).
Une coupure nationale accompagne souvent une crise politique (élection, manifestations, coup d'État, examens) ou un
choc majeur (séisme, cyclone, panne électrique) : c'est un signal de premier ordre pour le Foresight (chaîne
« instabilité politique ») et un incident à part entière (catégorie « infrastructure »).

API publique, sans clé : `GET https://api.ioda.inetintel.cc.gatech.edu/v2/outages/events?from=&until=&entityType=country`
(spécification : https://github.com/CAIDA/ioda-api/wiki/API-Specification). Format « codf » : chaque événement porte
`location` (« country/IR »), `location_name`, `start` (secondes Unix), `duration` (secondes), `score`. Données
publiques de recherche, citées avec attribution (« IODA, Georgia Tech »). Aucune donnée personnelle : des pays.

L'événement est placé au centre du pays (précision « pays »). Gravité : 3 pour une coupure longue (≥ 6 h) ou de score
élevé (≥ `score_severe`), 2 sinon ; les coupures très brèves ou de score faible sont ignorées.
"""
from datetime import datetime, timedelta, timezone

from .. import http
from ..model import make_event, to_iso

KIND = "events"
URL = "https://api.ioda.inetintel.cc.gatech.edu/v2/outages/events"
SITE = "https://ioda.inetintel.cc.gatech.edu/country/"
DEFAULTS = {"days": 3, "min_score": 1000, "score_severe": 100000, "min_duration_min": 30, "limit": 300}


def _rows(data):
    """Liste d'événements, quelle que soit l'enveloppe ({data: [...]}, {data: {events: [...]}} ou liste)."""
    if isinstance(data, list):
        return data
    d = (data or {}).get("data")
    if isinstance(d, dict):
        d = d.get("events") or d.get("outages") or []
    return d if isinstance(d, list) else []


def _iso(row):
    loc = str(row.get("location") or "")
    if loc.startswith("country/"):
        return loc.split("/", 1)[1].upper()[:2]
    if str(row.get("entityType") or "").lower() == "country":
        return str(row.get("entityCode") or "").upper()[:2]
    return None


def parse(data, ctx, cfg):
    cfg = {**DEFAULTS, **(cfg or {})}
    out, seen = [], set()
    for row in _rows(data):
        iso = _iso(row)
        if not iso:
            continue
        start = row.get("start", row.get("from"))
        dur = row.get("duration")
        if dur is None and row.get("until") is not None and start is not None:
            dur = float(row["until"]) - float(start)
        try:
            start, dur, score = float(start), float(dur or 0), float(row.get("score") or 0)
        except (TypeError, ValueError):
            continue
        if score < cfg["min_score"] or dur < cfg["min_duration_min"] * 60:
            continue
        item = ctx.countries.get(iso)
        if not item:
            continue
        key = (iso, int(start) // 3600)
        if key in seen:
            continue
        seen.add(key)
        when = datetime.fromtimestamp(start, timezone.utc)
        if ctx.now - when > timedelta(days=cfg["days"] + 1):
            continue
        hours = dur / 3600
        severe = hours >= 6 or score >= cfg["score_severe"]
        lat, lon = item["label"][1], item["label"][0]
        name = row.get("location_name") or item["name_en"]
        out.append(make_event(
            id=f"ioda-{iso}-{int(start)}", source="IODA", category="infrastructure", severity=3 if severe else 2,
            title=f"Internet outage detected in {name}",
            summary=(f"IODA (Georgia Tech) measured a nationwide drop in Internet connectivity lasting about "
                     f"{hours:.1f} h (score {int(score)}). Possible causes: shutdown ordered by the authorities, "
                     f"power cut, cable damage or natural disaster."),
            date=to_iso(when), start=to_iso(when), lat=lat, lon=lon, url=SITE + iso, place=item["name_en"],
            precision="country", country=iso, tags=["internet", "outage"],
        ))
    return out


def fetch(cfg, ctx):
    cfg = {**DEFAULTS, **(cfg or {})}
    until = int(ctx.now.timestamp())
    params = {"from": until - int(cfg["days"]) * 86400, "until": until, "entityType": "country",
              "orderBy": "score/desc", "limit": cfg["limit"]}
    return parse(http.get_json(cfg.get("url", URL), params=params, timeout=40), ctx, cfg)
