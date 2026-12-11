"""GeoNet (Nouvelle-Zélande) – niveaux d'alerte volcanique et séismes ressentis. v0.59 (séance autonome du 09/12/2026)

Service public de surveillance géologique de la Nouvelle-Zélande (Earth Sciences New Zealand, ex-GNS Science, avec
NEMA, LINZ, MBIE et la Natural Hazards Commission). API publique et gratuite, sans clé : https://api.geonet.org.nz
Licence : Creative Commons Attribution 3.0 New Zealand (CC BY 3.0 NZ), https://www.geonet.org.nz/policy ;
crédit demandé : « GeoNet programme and its sponsors EQC/NHC, Earth Sciences New Zealand, LINZ, NEMA and MBIE ».

Deux services, en-tête Accept « application/vnd.geo+json;version=2 » :
- /volcano/val : niveau d'alerte volcanique officiel (0 à 5) des 12 volcans surveillés, avec le code couleur aviation
  (`acc`), l'activité et les dangers. Pas de date dans la réponse : la date retenue est la première collecte où le
  volcan est à ce niveau (mémoire `geonet_val`), si bien qu'un niveau inchangé ne repasse pas pour un fait nouveau.
  Niveau 1 (« minor volcanic unrest », état courant de Whakaari ou Ruapehu) écarté par défaut (`min_level` = 2).
- /quake?MMI=n : séismes qui ont pu faire ressentir une intensité ≥ n (échelle MMI) en Nouvelle-Zélande, 365 jours
  au plus ; on garde les `hours` dernières heures (48 par défaut) et `quality` ≠ « deleted ». L'intensité ressentie
  dit l'effet sur la population, ce que la magnitude seule ne dit pas ; la fiche est fusionnée avec celle de l'USGS ou
  de l'EMSC (veille/dedupe.py, même séisme à moins de 100 km et 3 h) → deux réseaux officiels, confiance haute.
"""
from datetime import timedelta

from .. import http
from ..model import make_event, parse_iso, to_iso
from .usgs import gravite

KIND = "events"
BASE = "https://api.geonet.org.nz"
HEADERS = {"Accept": "application/vnd.geo+json;version=2"}
SOURCE = "GeoNet"
# niveau d'alerte volcanique → gravité Angor (2 = agitation modérée à forte, 3 = éruption mineure, 4 et 5 = éruption)
VAL_SEVERITY = {2: 2, 3: 3, 4: 4, 5: 4}
ACC_SEVERITY = {"orange": 3, "red": 4}   # code couleur aviation : éruption en cours ou cendres probables
LEVEL_FR = {2: "agitation volcanique modérée à forte", 3: "éruption mineure", 4: "éruption modérée", 5: "éruption majeure"}


def mmi_severity(mmi):
    """Intensité ressentie (MMI) → gravité : 5 modérée → 2, 6 forte → 3, 7 et plus (dégâts) → 4."""
    if mmi is None:
        return 1
    mmi = float(mmi)
    return 4 if mmi >= 7 else 3 if mmi >= 6 else 2 if mmi >= 5 else 1


def _volcanoes(cfg, ctx):
    data = http.get_json(f"{BASE}/volcano/val", headers=HEADERS)
    min_level = int(cfg.get("min_level", 2))
    mem = ctx.state.setdefault("geonet_val", {})
    now = to_iso(ctx.now)
    out = []
    for f in data.get("features") or []:
        p = f.get("properties") or {}
        vid, coords = p.get("volcanoID"), (f.get("geometry") or {}).get("coordinates") or []
        try:
            level = int(p.get("level"))
        except (TypeError, ValueError):
            continue
        if not vid or len(coords) < 2:
            continue
        seen = mem.get(vid) or {}
        if seen.get("level") != level:
            seen = mem[vid] = {"level": level, "since": now}
        if level < min_level:
            continue
        acc = (p.get("acc") or "").strip()
        severity = max(VAL_SEVERITY.get(level, 4), ACC_SEVERITY.get(acc.lower(), 1))
        name = p.get("volcanoTitle") or vid
        summary = f"Volcanic Alert Level {level} ({LEVEL_FR.get(level, '')})"
        if p.get("activity"):
            summary += f". Activity: {p['activity']}"
        if p.get("hazards"):
            summary += f". Hazards: {p['hazards']}"
        if acc:
            summary += f". Aviation colour code: {acc}"
        lon, lat = float(coords[0]), float(coords[1])
        out.append(make_event(
            id=f"geonet-val-{vid}-{level}", source=SOURCE, category="volcano", severity=severity,
            title=f"{name} – Volcanic Alert Level {level}", summary=summary, date=seen["since"], lat=lat, lon=lon,
            url=f"https://www.geonet.org.nz/volcano/{vid}", place=name, precision="exact",
            country=ctx.countries.locate(lat, lon) or "NZ", tags=["official_alert"],
        ))
    return out


def _quakes(cfg, ctx):
    min_mmi = int(cfg.get("min_mmi", 5))
    data = http.get_json(f"{BASE}/quake", params={"MMI": min_mmi}, headers=HEADERS)
    since = ctx.now - timedelta(hours=int(cfg.get("hours", 48)))
    out = []
    for f in data.get("features") or []:
        p = f.get("properties") or {}
        coords = (f.get("geometry") or {}).get("coordinates") or []
        if not p.get("publicID") or not p.get("time") or len(coords) < 2 or p.get("quality") == "deleted":
            continue
        when = parse_iso(p["time"])
        if when is None or when < since or (p.get("mmi") is not None and float(p["mmi"]) < min_mmi):
            continue
        mag = round(float(p["magnitude"]), 1) if p.get("magnitude") is not None else None
        lon, lat = float(coords[0]), float(coords[1])
        locality = p.get("locality") or ""
        summary = (f"Magnitude {mag}" if mag is not None else "Earthquake")
        if p.get("depth") is not None:
            summary += f", depth {round(float(p['depth']))} km"
        if p.get("mmi") is not None:
            summary += f". Estimated shaking intensity: MMI {p['mmi']}"
        if p.get("quality"):
            summary += f" ({p['quality']} solution)"
        out.append(make_event(
            id=f"geonet-{p['publicID']}", source=SOURCE, category="earthquake",
            severity=max(mmi_severity(p.get("mmi")), gravite(mag, None, False)),
            title=f"M {mag} – {locality}" if locality and mag is not None else (locality or "Earthquake, New Zealand"),
            summary=summary, date=to_iso(when), lat=lat, lon=lon, place=locality, precision="exact",
            url=f"https://www.geonet.org.nz/earthquake/{p['publicID']}", country=ctx.countries.locate(lat, lon),
        ))
    return out


def fetch(cfg, ctx):
    out, errors = [], []
    parts = [(k, f) for k, f in (("volcanoes", _volcanoes), ("quakes", _quakes)) if cfg.get(k, True)]
    for wanted, part in parts:
        try:
            out += part(cfg, ctx)
        except Exception as exc:   # un service en panne ne doit pas priver de l'autre
            errors.append(exc)
            ctx.log(f"GeoNet {wanted} : {exc}")
    if errors and len(errors) == len(parts):   # tout est en panne : l'état des sources doit le dire
        raise errors[0]
    return out

