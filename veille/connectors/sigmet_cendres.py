"""Cendres volcaniques en vol : SIGMET internationaux (v0.204), nuages dessinés par les centres météo de l'aviation.

https://aviationweather.gov/api/data/isigmet?format=json – NOAA Aviation Weather Center, domaine public (gouvernement des
États-Unis), sans clé, monde hors États-Unis. Un SIGMET « VA » dit qu'un nuage de cendres EST dans l'espace aérien, jusqu'à quel
niveau et vers où il va : c'est ce qui ferme des aéroports, bien plus que l'éruption elle-même.

Un même volcan donne plusieurs avis (zone observée, zone prévue, régions de contrôle voisines) : une fiche par volcan, contours
réunis, au point du volcan (« PSN S0200 W07820 ») quand il est donné. Les orages, turbulences et givrages, des dizaines par
jour et sans suite au sol, ne sont pas repris.
"""
import re
import unicodedata
from datetime import datetime, timezone

from .. import http, portee
from ..model import make_event, to_iso

KIND = "events"
URL = "https://aviationweather.gov/api/data/isigmet"
SOURCE = "SIGMET (AWC NOAA)"
_PSN = re.compile(r"\bPSN\s+([NS])(\d{2})(\d{2})\s*([EW])(\d{3})(\d{2})")
_JUNK = re.compile(r"\b(?:ERUPTION|CLD|VA|MT|VOLCAN|VOLCANO|OBS|FCST|ASH)\b")


def volcano(sig):
    """Nom du volcan, tel qu'écrit dans l'avis (« ERUPTION MT SANGAY » → « Sangay »)."""
    name = re.sub(r"\s+", " ", _JUNK.sub(" ", str(sig.get("qualifier") or "").upper())).strip()
    return unicodedata.normalize("NFC", name.title()) if len(name) >= 3 else ""


def position(raw):
    m = _PSN.search(raw or "")
    if not m:
        return None
    lat, lon = int(m[2]) + int(m[3]) / 60, int(m[5]) + int(m[6]) / 60
    return round(-lat if m[1] == "S" else lat, 3), round(-lon if m[4] == "W" else lon, 3)


def severity(top_ft):
    """Niveau de croisière (FL300) touché : vols longs courriers déroutés → 3 ; FL200 → 2 ; en dessous, vols locaux → 1."""
    return 3 if (top_ft or 0) >= 30000 else 2 if (top_ft or 0) >= 20000 else 1


def parse(data, ctx):
    now, groups = ctx.now.timestamp(), {}
    for s in data if isinstance(data, list) else []:
        raw = str(s.get("rawSigmet") or "")
        if s.get("hazard") != "VA" or (s.get("validTimeTo") or 0) < now or re.search(r"\bCNL\b", raw):
            continue
        pos, name = position(raw), volcano(s)
        if not (name or pos):
            continue
        groups.setdefault(name or f"{pos}", []).append((s, pos))
    out = []
    for name, rows in sorted(groups.items()):
        rings = [[[c["lat"], c["lon"]] for c in s.get("coords") or [] if isinstance(c, dict) and c.get("lat") is not None] for s, _ in rows]
        rings = [r for r in rings if len(r) >= 3 and max(x for _, x in r) - min(x for _, x in r) < 180]   # antiméridien : contour illisible
        pos = next((p for _, p in rows if p), None)
        z = portee.zone_of(rings, pos)
        if not (z or pos):
            continue
        lat, lon = pos or z["centre"]
        tops = [s.get("top") for s, _ in rows if isinstance(s.get("top"), (int, float))]
        top, first = max(tops, default=0), rows[0][0]
        start = min(s.get("validTimeFrom") or now for s, _ in rows)
        end = max(s["validTimeTo"] for s, _ in rows)
        firs = sorted({str(s.get("firName") or "").split(" ", 1)[-1].title() for s, _ in rows} - {""})
        way = f" Déplacement : {first['dir']}" + (f", {first['spd']} kt" if first.get("spd") else "") + "." if first.get("dir") else ""
        label = name if not name.startswith("(") else "volcan non nommé"
        key = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
        ev = make_event(
            id=f"sigmet_cendres-{key}-{datetime.fromtimestamp(start, timezone.utc):%Y%m%d}", source=SOURCE, category="volcano", severity=severity(top),
            title=f"Cendres volcaniques en vol – {label}" + (f", jusqu'au niveau {round(top / 100)}" if top else ""),
            summary=f"Nuage de cendres signalé à l'aviation{f', du sol à {round(top * 0.3048):,} m'.replace(',', ' ') if top else ''}, valable jusqu'au "
                    f"{datetime.fromtimestamp(end, timezone.utc):%d/%m %H:%M} UTC.{way} Espace aérien : {', '.join(firs) or '—'}.",
            date=to_iso(datetime.fromtimestamp(start, timezone.utc)), start=to_iso(datetime.fromtimestamp(start, timezone.utc)), lat=lat, lon=lon,
            url="https://aviationweather.gov/gfa/#isigmet", place=label, precision="exact" if pos else "region", country=ctx.countries.locate(lat, lon))
        ev["end"] = to_iso(datetime.fromtimestamp(end, timezone.utc))
        if z and z["km"] <= 1500:
            ev["zone"] = {"km": z["km"], "p": z["p"], "by": "SIGMET"}
        out.append(ev)
    return out


def fetch(cfg, ctx):
    data = http.get_json(cfg.get("url") or URL, params={"format": "json"}, retries=1, timeout=40)
    out = parse(data, ctx)
    ctx.log(f"  SIGMET cendres : {len(data) if isinstance(data, list) else 0} avis lus, {len(out)} volcan(s) avec un nuage en vol")
    return out
