"""Cartes détaillées des e-mails d'alerte (v0.209, demande de Stef du 26/12) : rues, relief, noms de lieux.

- Alerte événement : deux vues l'une sous l'autre. « Vue rapprochée » (rues et quartiers autour du lieu) et « Vue
  d'ensemble » (villes, routes, relief), avec le rayon de l'alerte et le cadre de la vue rapprochée. Un lieu connu
  seulement à la région ou au pays n'a que la vue d'ensemble : zoomer sur une rue laisserait croire à une position précise.
- Pré-alerte : tous les indices situés, numérotés dans l'ordre du résumé, et la distance entre les deux plus proches.
Fond : veille/fond_carte.py. Sans fond disponible, les fonctions renvoient None et veille/minimap.py dessine sa carte simple.
"""
import math
from io import BytesIO

from . import fond_carte
from .geo import haversine_km

S = 2                                   # dessin en double définition
W, H_NEAR, H_WIDE, H_ZONE, GAP = 560, 300, 230, 360, 4
NEAR_KM = {"exact": 2.4, "city": 5.0}   # demi-largeur de la vue rapprochée
TXT = {"fr": {"near": "Vue rapprochée", "wide": "Vue d'ensemble", "city": "Lieu connu à la ville près", "exact": "Position de l'incident",
              "clue": "Indices numérotés, comme dans le résumé", "area": "Vigilance : zone officielle", "chain": "Point de la chaîne de risque", "gap": "{km} km"},
       "en": {"near": "Close-up", "wide": "Wider area", "city": "Location known to city level", "exact": "Incident position",
              "clue": "Clues numbered as in the summary", "area": "Warning: official area", "chain": "Risk-chain point", "gap": "{km} km"}}
WHITE, SHADE = (255, 255, 255), (20, 23, 28)


def _tools():
    from . import minimap as m
    return m


def _chip(dr, x, y, txt, font, dot=None, right=False, bottom=False):
    """Étiquette sur fond blanc ; renvoie sa hauteur."""
    m = _tools()
    tw, pad = dr.textlength(txt, font=font), 7 * S
    w, h = tw + 2 * pad + (13 * S if dot else 0), 20 * S
    x, y = x - w if right else x, y - h if bottom else y
    dr.rounded_rectangle((x, y, x + w, y + h), 5 * S, fill=WHITE + (238,), outline=(120, 112, 96, 160))
    if dot:
        dr.ellipse((x + pad - S, y + 6 * S, x + pad + 7 * S, y + 14 * S), fill=dot)
    dr.text((x + pad + (13 * S if dot else 0), y + 4 * S), txt, font=font, fill=m.INK)
    return h


def _pin(dr, x, y, col, label=None):
    """Repère en goutte, pointe sur le lieu ; numéro au centre pour les indices d'une pré-alerte."""
    m, r = _tools(), 12 * S
    cy = y - 24 * S
    dr.ellipse((x - 6 * S, y - 2.5 * S, x + 6 * S, y + 2.5 * S), fill=SHADE + (70,))
    dr.polygon([(x - r * 0.82, cy + r * 0.6), (x + r * 0.82, cy + r * 0.6), (x, y)], fill=col)
    dr.ellipse((x - r, cy - r, x + r, cy + r), fill=col, outline=WHITE, width=2 * S)
    if label:
        f = m._font(12 * S, True)
        dr.text((x - dr.textlength(label, font=f) / 2, cy - 7.5 * S), label, font=f, fill=WHITE)
    else:
        dr.ellipse((x - 4 * S, cy - 4 * S, x + 4 * S, cy + 4 * S), fill=WHITE)


def _scale(dr, view):
    m, f = _tools(), _tools()._font(10 * S)
    nice = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000]
    km = max([n for n in nice if n * view.ppk <= view.w * 0.22] or [0.1])
    x, y, lab = 12 * S, view.h - 12 * S, f"{round(km * 1000)} m" if km < 1 else f"{km:g} km"
    dr.rounded_rectangle((x - 5 * S, y - 15 * S, x + km * view.ppk + dr.textlength(lab, font=f) + 12 * S, y + 5 * S), 4 * S, fill=WHITE + (225,))
    dr.line((x, y, x + km * view.ppk, y), fill=m.INK, width=2 * S)
    for a in (x, x + km * view.ppk):
        dr.line((a, y - 5 * S, a, y), fill=m.INK, width=2 * S)
    dr.text((x + km * view.ppk + 6 * S, y - 11 * S), lab, font=f, fill=m.INK)


def _credit(dr, view):
    m, f = _tools(), _tools()._font(8 * S)
    tw = dr.textlength(fond_carte.CREDIT, font=f)
    dr.rectangle((view.w - tw - 10 * S, view.h - 14 * S, view.w, view.h), fill=WHITE + (215,))
    dr.text((view.w - tw - 5 * S, view.h - 12.5 * S), fond_carte.CREDIT, font=f, fill=m.MUTED)


def _open(lon, lat, span, h):
    from PIL import ImageDraw
    view = fond_carte.View(lon, lat, span, W * S, h * S)
    im = fond_carte.background(view)
    return (view, im, ImageDraw.Draw(im, "RGBA")) if im else (view, None, None)


def _locator(im, view, cx, cy, countries, busy):
    """Vignette « où est-on dans le pays ? », dans un coin sans repère ; aucune si la vue est déjà large ou les coins pris."""
    from PIL import Image, ImageDraw
    if view.span > 900:
        return
    w, h = 176 * S, 104 * S
    for x, y in ((view.w - w - 8 * S, 8 * S), (view.w - w - 8 * S, view.h - h - 20 * S), (8 * S, view.h - h - 34 * S)):
        if not any(x - 16 * S < a < x + w + 16 * S and y - 4 * S < b < y + h + 40 * S for a, b in busy):
            _tools()._inset(Image, ImageDraw, im, cx, cy, view.span, countries, at=(x, y))
            return


def _circle(dr, view, lon, lat, km, col, fill=30):
    x, y = view.px(lon, lat)
    r = max(km * view.ppk, 9 * S)
    dr.ellipse((x - r, y - r, x + r, y + r), fill=col + (fill,), outline=col + (235,), width=2 * S)


def _polys(dr, view, polys, col, fill=34):
    for ring in polys or []:
        q = [view.px(lo, la) for la, lo in ring]
        if len(q) > 2:
            dr.polygon(q, fill=col + (fill,))
            dr.line([*q, q[0]], fill=col + (235,), width=2 * S)


def _jpeg(parts):
    from PIL import Image, ImageDraw
    h = sum(p.height for p in parts) + GAP * S * (len(parts) - 1)
    out, y = Image.new("RGB", (W * S, h), WHITE), 0
    for p in parts:
        out.paste(p, (0, y))
        ImageDraw.Draw(out).rectangle((0, y, W * S - 1, y + p.height - 1), outline=(120, 112, 96), width=S)
        y += p.height + GAP * S
    buf = BytesIO()
    out.save(buf, "JPEG", quality=82, optimize=True, progressive=True)
    return buf.getvalue()


def event(e, lat, lon, lang, site=None):
    """JPEG de la carte d'un événement (deux vues), ou None si le fond détaillé n'est pas disponible."""
    if not fond_carte.enabled():
        return None
    m = _tools()
    T, M, prec = TXT[lang], m.TXT[lang], e.get("precision") or "city"
    r_km, col = m.radius_for(e), m.SEV.get(int(e.get("severity") or 1), m.SEV[2])
    polys = (e.get("zone") or {}).get("p") if (e.get("reach") or {}).get("basis") in ("official", "places") else None
    f, bold, parts, near = m._font(10.5 * S), m._font(11 * S, True), [], None
    place = str(e.get("place") or "").split(",")[0].strip()[:42]
    if prec in NEAR_KM and not polys:
        near, im, dr = _open(lon, lat, NEAR_KM[prec], H_NEAR)
        if im is None:
            return None
        _pin(dr, *near.px(lon, lat), col)
        _chip(dr, 8 * S, 8 * S, T["near"] + (f" · {place}" if place else ""), bold)
        _chip(dr, 8 * S, 32 * S, T[prec], f, dot=col)
        _scale(dr, near)
        _credit(dr, near)
        parts.append(im)
    cx, cy, span = lon, lat, max(1.9 * (r_km or 0), 40.0)
    if site:
        cx, cy = (lon + float(site["lon"])) / 2, (lat + float(site["lat"])) / 2
        span = max(span, haversine_km(lat, lon, float(site["lat"]), float(site["lon"])) * 1.1 + float(site.get("radius_km") or 25) * 1.5)
    if r_km is None:
        c = m._countries().by_iso2.get(e.get("country") or "")
        if c:
            x0, y0, x1, y1 = m._main_bbox(c)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            span = max(60.0, (x1 - x0) * 55.7 * math.cos(math.radians(cy)) * 1.1, (y1 - y0) * 55.3 * W / H_WIDE * 1.1)
    wide, im, dr = _open(cx, cy, span, H_WIDE if parts else H_ZONE)
    if im is None:
        return None
    if site:
        _circle(dr, wide, float(site["lon"]), float(site["lat"]), float(site.get("radius_km") or 25), m.TEAL)
        sx, sy = wide.px(float(site["lon"]), float(site["lat"]))
        dr.rectangle((sx - 5 * S, sy - 5 * S, sx + 5 * S, sy + 5 * S), fill=m.TEAL, outline=WHITE, width=2 * S)
    if polys:
        _polys(dr, wide, polys, m.RED)
    elif r_km:
        _circle(dr, wide, lon, lat, r_km, m.RED)
    if near:   # cadre de la vue rapprochée
        a, b = wide.px(near.lon0, near.lat1), wide.px(near.lon1, near.lat0)
        dr.rectangle((*a, *b), outline=m.INK + (230,), width=S)
    if r_km:
        _pin(dr, *wide.px(lon, lat), col)
    _chip(dr, 8 * S, 8 * S, T["wide"] + ("" if near or not place else f" · {place}"), bold)
    y = 32 * S
    if polys:
        y += _chip(dr, 8 * S, y, M["official"], f, dot=m.RED) + 4 * S
    else:
        y += _chip(dr, 8 * S, y, (M["reach" if e.get("reach") else "zone"].format(r=round(r_km))) if r_km else M["country"], f, dot=m.RED) + 4 * S
    if site:
        _chip(dr, 8 * S, y, M["site"].format(r=round(float(site.get("radius_km") or 25))), f, dot=m.TEAL)
    if r_km:
        _locator(im, wide, cx, cy, {e.get("country")}, [wide.px(lon, lat)])
    _scale(dr, wide)
    _credit(dr, wide)
    return _jpeg([*parts, im])


def clues(r):
    """Indices situés d'une pré-alerte, numérotés comme dans le résumé : [{n, lat, lon, km, zone}] et points de chaîne."""
    pts, chain, seen = [], [], set()
    for n, h in enumerate(r.get("hits") or [], 1):
        for x in (h.get("items") or [])[:3]:
            if x.get("lat") is not None and x.get("lon") is not None and x.get("precision") not in ("country", "zone"):
                k = (n, round(x["lat"], 2), round(x["lon"], 2))
                if k not in seen:
                    seen.add(k)
                    pts.append({"n": n, "lat": float(x["lat"]), "lon": float(x["lon"]), "reach": float(x.get("reach") or 0), "severity": int(x.get("severity") or 2)})
            chain += [(float(p["lat"]), float(p["lon"])) for p in x.get("pts") or []]
    return pts, chain[:40]


def prealert(r, lang):
    """JPEG de la carte d'une pré-alerte, ou None (fond indisponible, ou rien à situer)."""
    if not fond_carte.enabled():
        return None
    m, T = _tools(), TXT[lang]
    pts, chain = clues(r)
    by = m._countries().by_iso2
    xs, ys, pad = [], [], 1.35
    for p in pts:
        d, k = p["reach"] / 110.6, max(math.cos(math.radians(p["lat"])), 0.2)
        xs += [p["lon"] - d / k, p["lon"] + d / k]
        ys += [p["lat"] - d, p["lat"] + d]
    for la, lo in chain:
        xs.append(lo)
        ys.append(la)
    if not xs:
        for c in [c for c in r.get("countries") or [] if c in by][:6]:
            x0, y0, x1, y1 = m._main_bbox(by[c])
            xs += [x0, x1]
            ys += [y0, y1]
            pad = 1.05
    if not xs:
        return None
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    span = max((max(xs) - min(xs)) * 55.7 * math.cos(math.radians(cy)) * pad, (max(ys) - min(ys)) * 55.3 * pad * W / H_ZONE, 11.0)
    view, im, dr = _open(cx, cy, span, H_ZONE)
    if im is None:
        return None
    for p in pts:
        if p["reach"]:
            _circle(dr, view, p["lon"], p["lat"], p["reach"], m.RED, 26)
    for la, lo in chain:
        x, y = view.px(lo, la)
        dr.ellipse((x - 5 * S, y - 5 * S, x + 5 * S, y + 5 * S), fill=(184, 134, 47), outline=WHITE, width=S)
    f, bold = m._font(10.5 * S), m._font(11 * S, True)
    pair = min(((haversine_km(a["lat"], a["lon"], b["lat"], b["lon"]), a, b) for a in pts for b in pts if a["n"] < b["n"]), key=lambda t: t[0], default=None)
    if pair and pair[0] * view.ppk > 46 * S:   # trait et distance entre les deux indices les plus proches
        (x0, y0), (x1, y1) = view.px(pair[1]["lon"], pair[1]["lat"]), view.px(pair[2]["lon"], pair[2]["lat"])
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / (9 * S)))
        for i in range(0, n, 2):
            a, b = i / n, min(1, (i + 1) / n)
            dr.line((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), fill=m.INK + (230,), width=2 * S)
        lab = T["gap"].format(km=round(pair[0]))
        _chip(dr, (x0 + x1) / 2 - dr.textlength(lab, font=bold) / 2 - 7 * S, (y0 + y1) / 2 - 10 * S, lab, bold)
    placed = []
    for p in sorted(pts, key=lambda p: -p["n"]):   # le premier indice au-dessus
        x, y = view.px(p["lon"], p["lat"])
        x += 26 * S * sum(abs(x - a) < 20 * S and abs(y - b) < 20 * S for a, b in placed)   # même ville : repères côte à côte
        placed.append((x, y))
        _pin(dr, x, y, m.SEV.get(min(p["severity"], 4), m.SEV[2]), str(p["n"]))
    y = 8 * S
    if pts:
        y += _chip(dr, 8 * S, y, T["clue"], f) + 4 * S
        if any(p["reach"] for p in pts):
            y += _chip(dr, 8 * S, y, m.TXT[lang]["reach"].split(" ≈")[0], f, dot=m.RED) + 4 * S
    if chain:
        y += _chip(dr, 8 * S, y, T["chain"], f, dot=(184, 134, 47)) + 4 * S
    if not pts and not chain:
        _chip(dr, 8 * S, y, m.TXT[lang]["country"], f, dot=m.RED)
    _locator(im, view, cx, cy, set(r.get("countries") or []), placed + [view.px(lo, la) for la, lo in chain])
    _scale(dr, view)
    _credit(dr, view)
    return _jpeg([im])
