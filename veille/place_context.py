"""Contexte du lieu (v0.48) : ce qui s'est passé au même endroit dans les 30 jours qui précèdent un incident.

Calculé par le robot au moment de publier, pour chaque incident localisé à la ville ou plus finement : nombre d'autres
incidents à moins de 25 km dans les 30 jours précédents, répartition par catégorie et identifiants des 3 plus
récents. La fiche d'un incident l'affiche (« Contexte du lieu ») sans charger l'historique complet dans le navigateur
(chargement par période, même version). Les incidents localisés seulement à la région ou au pays sont exclus des deux
côtés : leur position est un centre de zone, pas un lieu.

Sortie compacte, ajoutée à la copie publiée de l'incident (jamais dans la mémoire du robot) :
  "ctx": {"n": 4, "c": {"crime": 3, "unrest": 1}, "ids": ["id le plus récent", …]}
"""
import math
from datetime import timedelta

from .geo import haversine_km
from .model import parse_iso

RADIUS_KM = 25
DAYS = 30
MAX_IDS = 3
PRECISE = {"exact", "city"}
CELL = 0.25   # degrés : une maille d'environ 28 km de haut, les voisins sont dans les 3 × 3 mailles autour


def _cell(lat, lon):
    return math.floor(lat / CELL), math.floor(lon / CELL)


def _usable(e):
    return e.get("lat") is not None and e.get("lon") is not None and e.get("precision", "city") in PRECISE


def compute(events, radius_km=RADIUS_KM, days=DAYS, max_ids=MAX_IDS):
    """{id: ctx} pour les incidents qui ont au moins un antécédent au même endroit."""
    pts = []
    for e in events:
        if not _usable(e):
            continue
        when = parse_iso(e.get("date"))
        if when is not None:
            pts.append((e, when, float(e["lat"]), float(e["lon"])))
    grid = {}
    for p in pts:
        grid.setdefault(_cell(p[2], p[3]), []).append(p)
    span = timedelta(days=days)
    lon_cells = 1   # aux latitudes extrêmes, 25 km couvrent plus d'une maille de longitude
    out = {}
    for e, when, lat, lon in pts:
        cy, cx = _cell(lat, lon)
        wide = max(lon_cells, math.ceil(radius_km / (111 * CELL * max(math.cos(math.radians(lat)), 0.05))))
        before = []
        for dy in (-1, 0, 1):
            for dx in range(-wide, wide + 1):
                for o, ow, olat, olon in grid.get((cy + dy, cx + dx), ()):
                    if o is e or o.get("id") == e.get("id") or not (when - span <= ow < when):
                        continue
                    if haversine_km(lat, lon, olat, olon) <= radius_km:
                        before.append((ow, o))
        if not before:
            continue
        before.sort(key=lambda x: x[0], reverse=True)
        cats = {}
        for _, o in before:
            c = o.get("category") or "other"
            cats[c] = cats.get(c, 0) + 1
        out[e["id"]] = {"n": len(before), "c": dict(sorted(cats.items(), key=lambda x: -x[1])),
                        "ids": [o["id"] for _, o in before[:max_ids]]}
    return out
