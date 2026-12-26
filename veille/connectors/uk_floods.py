"""Crues et submersions en Angleterre : avis en vigueur de l'Environment Agency (v0.204), avec le contour de chaque zone.

https://environment.data.gov.uk/flood-monitoring/doc/reference – API publique, sans clé, Open Government Licence v3.0 (mention :
« This uses Environment Agency flood and river level data from the real-time data API (Beta) »). Équivalent anglais de Vigicrues.

Niveaux : 1 = danger pour la vie (« Severe flood warning ») → gravité 4 ; 2 = inondation attendue (« Flood warning ») → 2, souvent
une rue ou un front de mer.
Le niveau 3 (« Flood alert », inondation possible) est quotidien en hiver et n'est pas repris ; le niveau 4 est une levée.
Pays de Galles, Écosse et Irlande du Nord ont leurs propres services : non couverts ici.
"""
from datetime import timedelta

from .. import http, portee
from ..model import make_event, parse_iso, to_iso

KIND = "events"
URL = "https://environment.data.gov.uk/flood-monitoring/id/floods"
SOURCE = "Environment Agency"
LEVEL = {1: (4, "Danger pour la vie : inondation grave"), 2: (2, "Inondation attendue")}


def rings_of(geo):
    """Contours extérieurs d'un GeoJSON (Polygon ou MultiPolygon), en [[lat, lon], …]."""
    out = []
    feats = (geo or {}).get("features") or ([geo] if (geo or {}).get("geometry") else [])
    for f in feats:
        g = f.get("geometry") or {}
        polys = [g.get("coordinates")] if g.get("type") == "Polygon" else g.get("coordinates") if g.get("type") == "MultiPolygon" else []
        for p in polys or []:
            if p and len(p[0]) >= 4:
                out.append([[c[1], c[0]] for c in p[0]])
    return out


def to_event(f, rings, now):
    lvl = LEVEL.get(f.get("severityLevel"))
    area, code = f.get("floodArea") or {}, f.get("floodAreaID") or ""
    z = portee.zone_of(rings) if rings else None
    when = parse_iso(f.get("timeSeverityChanged") or f.get("timeRaised") or "")
    if not lvl or not code or not z or when is None:   # sans contour, aucune position fiable : ne pas inventer
        return None
    name, county = str(f.get("description") or code).strip(), area.get("county") or ""
    water = area.get("riverOrSea") or ""
    upd = parse_iso(f.get("timeMessageChanged") or "") or when
    ev = make_event(
        id=f"uk_floods-{code}-{when:%Y%m%d}", source=SOURCE, category="flood", severity=lvl[0],
        title=f"{lvl[1]} – {name}"[:200],
        summary=f"Avis officiel de niveau {f['severityLevel']} sur 3 (1 = le plus grave){' : submersion marine' if f.get('isTidal') else ''}."
                + (f" Cours d'eau ou mer : {water}." if water else "") + (f" Comté : {county}." if county else "") + f" Mis à jour le {upd:%d/%m à %H:%M} UTC.",
        date=to_iso(min(max(when, now - timedelta(days=3)), now)), start=to_iso(when), lat=z["centre"][0], lon=z["centre"][1],
        url=f"https://check-for-flooding.service.gov.uk/target-area/{code}", place=", ".join(x for x in (name, county) if x)[:160],
        precision="region" if z["km"] > 10 else "city", country="GB")
    ev["zone"] = {"km": z["km"], "p": z["p"], "by": "Environment Agency"}
    ev["reported"] = to_iso(upd)
    return ev


def fetch(cfg, ctx):
    items = (http.get_json(cfg.get("url") or URL, params={"min-severity": 2}, retries=1, timeout=40) or {}).get("items") or []
    items = sorted((f for f in items if f.get("severityLevel") in LEVEL), key=lambda f: (f["severityLevel"], str(f.get("floodAreaID"))))
    shapes, out, failed = ctx.state.setdefault("uk_flood_areas", {}), [], 0
    budget = int(cfg.get("shapes_per_run", 40))
    for f in items[: int(cfg.get("max_items", 150))]:
        code = f.get("floodAreaID") or ""
        if code not in shapes and budget > 0:   # les contours ne changent pas : lus une seule fois
            budget -= 1
            try:
                z = portee.zone_of(rings_of(http.get_json(f"https://environment.data.gov.uk/flood-monitoring/id/floodAreas/{code}/polygon", retries=1, timeout=30)))
                if z:
                    shapes[code] = z["p"]
            except Exception:
                failed += 1
        ev = to_event(f, shapes.get(code), ctx.now)
        if ev:
            out.append(ev)
    while len(shapes) > 1500:
        shapes.pop(next(iter(shapes)))
    ctx.log(f"  Environment Agency : {len(items)} avis de crue de niveau 1 ou 2 en Angleterre, {len(out)} placé(s) avec leur contour"
            + (f", {failed} contour(s) en échec" if failed else ""))
    return out
