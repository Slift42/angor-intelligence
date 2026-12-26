"""Copernicus EMS – cartographie rapide par satellite : zones analysées et dégâts mesurés (v0.203).

https://rapidmapping.emergency.copernicus.eu – API publique documentée, sans clé
(https://mapping.emergency.copernicus.eu/about/how-to-harvest-cems-mapping-data/emergency-response-data/). Après une catastrophe
majeure, l'Union européenne fait photographier la zone et publie des cartes : contours, surface inondée ou brûlée, bâtiments et
routes touchés, population exposée. Réutilisation libre avec mention « © European Union, Copernicus Emergency Management Service ».

Remplace le flux RSS « latest » (v0.11), qui ne donnait qu'un titre. Apport : (1) des CONTOURS réels, dessinés sur la carte et
utilisés pour comparer le rayon d'action annoncé aux dégâts (veille/portee.py) ; (2) des dégâts MESURÉS, pas racontés.
Une carte satellite confirme donc un incident de presse : la source est classée « capteur » (veille/corroborate.py).
"""
import re
from datetime import timedelta

from .. import http, portee
from ..model import make_event, parse_iso, to_iso

KIND = "events"
BASE = "https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api/"
SOURCE = "Copernicus EMS"
CATS = {"flood": ("flood", "Inondation"), "storm": ("storm", "Tempête"), "tropical cyclone": ("cyclone", "Cyclone"),
        "wind storm": ("storm", "Tempête"), "wildfire": ("wildfire", "Feu de forêt"), "fire": ("wildfire", "Feu de forêt"),
        "earthquake": ("earthquake", "Séisme"), "mass movement": ("landslide", "Mouvement de terrain"),
        "volcanic activity": ("volcano", "Éruption volcanique"), "industrial accident": ("infrastructure", "Accident industriel")}
_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def ring(wkt):
    """Premier contour d'un POLYGON WKT (« lon lat, lon lat… ») → [[lat, lon], …]."""
    m = re.search(r"\(\(([^()]+)\)", wkt or "")
    pts = [_NUM.findall(p) for p in m.group(1).split(",")] if m else []
    return [[float(p[1]), float(p[0])] for p in pts if len(p) >= 2]


def point(wkt):
    n = _NUM.findall(wkt or "")
    return (float(n[1]), float(n[0])) if len(n) >= 2 else None


def _val(v):
    try:
        return float(v)
    except (TypeError, ValueError):   # « - », « NA » : non mesuré, pas zéro
        return None


def damage(stats):
    """Totaux de l'activation → {ha, buildings, roads_km, affected}, seulement ce qui est mesuré et non nul."""
    s = stats or {}
    vals = {"ha": _val(s.get("max_extent")), "buildings": _val(s.get("Identified buildings [No.]")),
            "roads_km": _val(s.get("Roads [km]")), "affected": _val(s.get("Population [No.]"))}
    return {k: round(v) for k, v in vals.items() if v and v > 0}


def severity(d):
    p, b = d.get("affected", 0), d.get("buildings", 0)
    return 4 if p >= 100000 or b >= 5000 else 3 if p >= 5000 or b >= 200 or d.get("ha", 0) >= 5000 else 2


def _sp(n):
    return format(n, ",").replace(",", " ")


def sentence(d):
    parts = [(d.get("affected"), "habitants exposés"), (d.get("buildings"), "bâtiments touchés"),
             (d.get("roads_km"), "km de routes"), (d.get("ha"), "hectares")]
    return ", ".join(f"{_sp(n)} {t}" for n, t in parts if n)


def to_event(info, detail, countries):
    cat = CATS.get((info.get("category") or "").strip().lower())
    when, center = parse_iso(info.get("eventTime") or ""), point(info.get("centroid"))
    if not cat or when is None or center is None:
        return None
    detail = detail or {}
    aois = [(a.get("name") or "", ring(a.get("extent"))) for a in detail.get("aois") or []]
    rings = [r for _, r in aois if len(r) >= 3]
    names = list(dict.fromkeys(n for n, _ in aois if n))
    d = damage(detail.get("stats"))
    iso = (countries.locate(*center) or countries.by_country_name((info.get("countries") or [""])[0]))
    iso = iso.get("iso2") if isinstance(iso, dict) else iso
    code = info["code"]
    text = sentence(d)
    place = ", ".join(names[:6]) or info.get("name") or code
    url = f"https://rapidmapping.emergency.copernicus.eu/{code}"
    ev = make_event(
        id=f"copernicus_ems-{code}", source=SOURCE, category=cat[0], severity=severity(d),
        title=info.get("name") or f"{cat[1]} ({code})",
        summary=(f"Cartographie satellite {code} : {text}." if text else f"Cartographie satellite {code} activée, mesures en cours.")
        + (f" Zones analysées : {', '.join(names[:8])}." if names else ""),
        date=to_iso(when), start=to_iso(when), lat=center[0], lon=center[1], url=url, place=place[:160],
        precision="region", country=iso)
    if rings:
        z = portee.zone_of(rings)
        if z and z["km"] <= 400:   # archipel entier ou pays : le contour n'est plus une zone d'action
            ev["zone"] = {"km": z["km"], "p": z["p"], "by": "Copernicus EMS"}
            ev["lat"], ev["lon"] = z["centre"]
    if d:
        ev["impact"] = {**d, "by": SOURCE, "at": to_iso(parse_iso(info.get("lastUpdate") or "") or when), "url": url}
    if info.get("gdacsId"):
        ev["gdacs"] = info["gdacsId"]
    return ev


def fetch(cfg, ctx):
    days, limit = int(cfg.get("days", 45)), int(cfg.get("limit", 20))
    infos = (http.get_json(BASE + "public-activations-info/", params={"limit": limit, "format": "json"}, retries=1, timeout=60) or {}).get("results") or []
    since, out, failed = ctx.now - timedelta(days=days), [], 0
    for info in infos:
        when = parse_iso(info.get("eventTime") or "")
        if when is None or when < since or not re.fullmatch(r"EMSR\d+", info.get("code") or ""):
            continue
        try:
            res = (http.get_json(BASE + "public-activations/", params={"code": info["code"], "format": "json"}, retries=1, timeout=60) or {}).get("results") or []
        except Exception:   # le détail manque : la fiche reste, sans contour ni chiffres
            res, failed = [], failed + 1
        ev = to_event(info, res[0] if res else None, ctx.countries)
        if ev:
            out.append(ev)
    ctx.log(f"  Copernicus EMS : {len(out)} cartographie(s) satellite sur {days} jours, {sum(1 for e in out if e.get('zone'))} avec contour, "
            f"{sum(1 for e in out if e.get('impact'))} avec dégâts mesurés" + (f", {failed} détail(s) en échec" if failed else ""))
    return out
