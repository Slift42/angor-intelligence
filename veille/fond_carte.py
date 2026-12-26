"""Fond détaillé des cartes d'e-mail (v0.209, demande de Stef du 26/12) : rues, relief et noms de lieux.

Source : carte topographique d'Esri (World_Topo_Map), la même que celle des pages de preuves. Esri autorise les cartes
statiques en usage interne, avec sa mention (doc.esri.com, « Static maps ») ; une vente de l'outil demanderait un accord.
OpenStreetMap et OpenFreeMap interdisent de lire leurs tuiles avec un programme : ils ne sont pas utilisés ici.

Prudence :
- quelques tuiles par carte (au plus MAX_TILES), gardées en mémoire pendant le passage, MAX_RUN par passage ;
- service en panne ou lent : après deux échecs, plus aucun appel pendant ce passage ; la carte dessinée (veille/minimap.py)
  prend le relais et l'e-mail part toujours ;
- ANGOR_FOND_CARTE=dessine coupe entièrement ces appels.
"""
import math
import os
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}"
CREDIT = "© Esri, HERE, Garmin, OpenStreetMap"
TILE, EQUATOR_KM = 256, 40075.017
MAX_TILES, MAX_RUN, MAX_ZOOM = 40, 900, 15
TIMEOUT = 8
_CACHE, _STATE = {}, {"asked": 0, "fails": 0, "maps": 0}


def enabled():
    return os.environ.get("ANGOR_FOND_CARTE") != "dessine" and _STATE["fails"] < 2 and _STATE["asked"] < MAX_RUN


def summary():
    """Ligne de journal : cartes détaillées dessinées, tuiles lues, échecs."""
    s = _STATE
    return f"{s['maps']} fond(s) détaillé(s), {s['asked']} tuile(s) lue(s), {s['fails']} échec(s)" + (f", erreur de dessin : {s['error']}" if s.get("error") else "")


def zoom_for(ppk, lat):
    """(zoom, agrandissement) pour ppk pixels par km. Les tuiles sont agrandies de 1,4 à 2 fois : leurs noms de rues et de
    villes restent lisibles sur une image dessinée en double définition. L'agrandissement est plafonné : la vue s'élargit un peu."""
    one = TILE / (EQUATOR_KM * max(math.cos(math.radians(lat)), 0.05))
    z = min(MAX_ZOOM, max(1, math.floor(math.log2(max(ppk / 1.4 / one, 1e-9)))))
    scale = ppk / (one * 2 ** z)
    return z, max(1.0, min(scale, 2.0) if z < MAX_ZOOM else min(scale, 3.0)), one * 2 ** z


class View:
    """Vue Mercator centrée : w × h pixels, demi-largeur d'environ span km."""

    def __init__(self, lon, lat, span, w, h):
        self.w, self.h = w, h
        lat = max(-80.0, min(80.0, lat))
        self.z, self.scale, base = zoom_for(w / (2 * span), lat)
        self.ppk = base * self.scale                     # pixels par km au centre
        self.span = w / (2 * self.ppk)
        self.gx, self.gy = self._world(lon, lat)
        self.lon0, self.lat1 = self.back(0, 0)
        self.lon1, self.lat0 = self.back(w, h)

    def _world(self, lon, lat):
        n = TILE * 2 ** self.z
        s = math.sin(math.radians(max(-85.0, min(85.0, lat))))
        return (lon + 180) / 360 * n, (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n

    def px(self, lon, lat):
        x, y = self._world(lon, lat)
        return (x - self.gx) * self.scale + self.w / 2, (y - self.gy) * self.scale + self.h / 2

    def back(self, x, y):
        n = TILE * 2 ** self.z
        gx, gy = (x - self.w / 2) / self.scale + self.gx, (y - self.h / 2) / self.scale + self.gy
        return gx / n * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * gy / n))))

    def bbox(self):
        return self.lon0, self.lat0, self.lon1, self.lat1


def _tile(key, session=None):
    if key in _CACHE:
        return _CACHE[key]
    from . import http
    z, x, y = key
    try:
        raw = (session or http).get(URL.format(z=z, x=x, y=y), timeout=TIMEOUT, retries=1).content
        from PIL import Image
        im = Image.open(BytesIO(raw)).convert("RGB")
    except Exception:
        return None
    if im.size != (TILE, TILE):
        return None
    _CACHE[key] = im
    return im


def background(view, session=None):
    """Image RGB du fond détaillé de la vue, ou None (service coupé, en panne, ou trop de tuiles manquantes)."""
    if not enabled():
        return None
    from PIL import Image
    s, n = view.scale, 2 ** view.z
    left, top = view.gx - view.w / 2 / s, view.gy - view.h / 2 / s
    x0, x1 = math.floor(left / TILE), math.floor((left + view.w / s) / TILE)
    y0, y1 = max(0, math.floor(top / TILE)), min(n - 1, math.floor((top + view.h / s) / TILE))
    cells = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    if not cells or len(cells) > MAX_TILES:
        return None
    keys = [(view.z, x % n, y) for x, y in cells]
    _STATE["asked"] += sum(1 for k in set(keys) if k not in _CACHE)
    with ThreadPoolExecutor(max_workers=6) as pool:
        tiles = list(pool.map(lambda k: _tile(k, session), keys))
    if sum(t is None for t in tiles) > len(cells) * 0.15:
        _STATE["fails"] += 1
        return None
    sheet = Image.new("RGB", ((x1 - x0 + 1) * TILE, (y1 - y0 + 1) * TILE), (226, 226, 220))
    for (x, y), t in zip(cells, tiles, strict=True):
        if t is not None:
            sheet.paste(t, ((x - x0) * TILE, (y - y0) * TILE))
    ox, oy = left - x0 * TILE, top - y0 * TILE
    _STATE["maps"] += 1
    return sheet.transform((view.w, view.h), Image.Transform.AFFINE, (1 / s, 0, ox, 0, 1 / s, oy), Image.Resampling.BICUBIC)
