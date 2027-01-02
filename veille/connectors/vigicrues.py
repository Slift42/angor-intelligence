"""Vigicrues (France, ministère de la Transition écologique) – vigilance crues par tronçon de cours d'eau (Lot 2 France, v0.31).

Source : https://www.vigicrues.gouv.fr/services/1/InfoVigiCru.geojson (FeatureCollection, ≈ 2 Mo, sans clé),
mise à jour à chaque bulletin (10 h et 16 h, plus souvent en période de crue). Licence Ouverte / Open Licence (Etalab) :
attribuer « Vigicrues ». Une API documentée : robots.txt ne s'applique pas (doc/CONNECTEURS.md).

Champs lus : lbentcru (nom du tronçon), CdEntCru (code), NivInfViCr (1 vert, 2 jaune, 3 orange, 4 rouge),
géométrie MultiLineString (le tronçon) → position = point médian des coordonnées.
Sorties : une fiche « flood » par tronçon en vigilance orange ou rouge (min_level, 3 par défaut), datée du premier
bulletin où ce niveau a été vu (mémoire dans ctx.state["vigicrues"]) ; gravité 2 (orange) ou 3 (rouge).
La vigilance jaune (crue sans dommages significatifs) reste hors carte, comme pour Meteoalarm.
"""
from .. import http
from ..model import make_event, to_iso

KIND = "events"
URL = "https://www.vigicrues.gouv.fr/services/1/InfoVigiCru.geojson"
PAGE = "https://www.vigicrues.gouv.fr/"
COLORS = {2: "jaune", 3: "orange", 4: "rouge"}
SEVERITY = {2: 1, 3: 2, 4: 3}


def _coords(geom):
    """Toutes les positions [lon, lat] d'une géométrie (Point, LineString, MultiLineString, Polygon…)."""
    def walk(c):
        if isinstance(c, (list, tuple)) and len(c) >= 2 and all(isinstance(x, (int, float)) for x in c[:2]):
            yield c
        elif isinstance(c, (list, tuple)):
            for x in c:
                yield from walk(x)
    return list(walk((geom or {}).get("coordinates") or []))


def midpoint(geom):
    """Point médian du tracé (sur le cours d'eau, contrairement au barycentre d'un méandre) : (lat, lon) ou None."""
    pts = _coords(geom)
    if not pts:
        return None
    lon, lat = pts[len(pts) // 2][:2]
    return (lat, lon) if -90 <= lat <= 90 and -180 <= lon <= 180 else None


def parse(data, min_level=3):
    """Tronçons au niveau minimal : [{code, name, level, lat, lon}]."""
    out = []
    for f in (data or {}).get("features") or []:
        p = f.get("properties") or {}
        try:
            level = int(p.get("NivInfViCr") or 0)
        except (TypeError, ValueError):
            continue
        if level < min_level or level not in COLORS:
            continue
        pt = midpoint(f.get("geometry"))
        if not pt:
            continue
        out.append({"code": p.get("CdEntCru") or p.get("id") or "", "name": (p.get("lbentcru") or "").strip(),
                    "level": level, "lat": pt[0], "lon": pt[1]})
    return out


def fetch(cfg, ctx):
    data = http.get_json(cfg.get("url", URL), timeout=60)
    if not isinstance(data, dict) or not data.get("features"):
        raise RuntimeError("réponse Vigicrues vide ou illisible")
    seen = ctx.state.setdefault("vigicrues", {})
    now_iso = to_iso(ctx.now)
    active = parse(data, int(cfg.get("min_level", 3)))
    current = set()
    out = []
    for t in active:
        key = f"{t['code']}-{t['level']}"
        current.add(key)
        first = seen.setdefault(key, now_iso)          # premier bulletin où ce tronçon est à ce niveau
        color = COLORS[t["level"]]
        t["name"] = t["name"] or f"tronçon {t['code']}"   # v0.232 : nom absent du flux certains jours (« Vigilance orange crues – » sans lieu)
        out.append(make_event(
            id=f"vigicrues-{key}-{first[:10]}", source="Vigicrues", category="flood", severity=SEVERITY[t["level"]],
            title=f"Vigilance crues {color} – {t['name']}",
            summary=f"Vigilance {color} pour les crues sur le tronçon « {t['name']} » ({t['code']}), selon Vigicrues "
                    "(réseau de prévision des crues de l'État). Le niveau peut évoluer à chaque bulletin.",
            date=first, start=first, lat=t["lat"], lon=t["lon"], url=PAGE, source_url=PAGE,
            place=t["name"], precision="region", country="FR", tags=["official", "warning"]))
    for key in [k for k in seen if k not in current]:   # tronçon revenu au vert : nouvelle date au prochain passage
        del seen[key]
    ctx.log(f"  Vigicrues : {len(data['features'])} tronçons lus, {len(out)} en vigilance orange ou rouge")
    return out
