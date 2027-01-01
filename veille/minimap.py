"""Mini-carte des e-mails d'alerte (v0.165, demande de Stef du 21/12) : où se trouve l'événement et le rayon de l'alerte.

v0.209 : la carte détaillée (rues, relief : veille/carte_mail.py) est essayée d'abord ; celle-ci est le secours.
Image PNG dessinée par le robot, sans service de tuiles extérieur (rien n'est demandé à un tiers, aucune clé) :
- fond : frontières simplifiées des pays (docs/data/countries.js, Natural Earth, domaine public), pays de l'événement teinté ;
- v0.180 : noms des pays, villes, et vignette de situation (la zone vue de loin, avec le cadre de la carte) ;
- villes de plus de 15 000 habitants pour se repérer (GeoNames, data/geonames/cities15000.txt, CC BY 4.0), si le
  fichier est là ;
- l'événement (point à la couleur de sa gravité) et le rayon de l'alerte : la zone d'incertitude du lieu (lieu exact,
  ville, région) ou, pour une alerte de site, le cercle de vigilance du site (point d'intérêt de l'utilisateur) ;
- une échelle en km et la mention des sources du fond.
L'image est jointe à l'e-mail (pièce « inline », Content-ID) : elle s'affiche dans Gmail, Outlook et les clients
mobiles sans lien extérieur. Si Pillow manque, ou en cas d'erreur, render() renvoie None et l'e-mail part sans carte.
"""
import math
from functools import lru_cache
from io import BytesIO

from . import fond_carte
from .geo import ROOT, Countries

W, H, SCALE = 560, 300, 2            # taille affichée dans l'e-mail ; dessin en ×2 pour les écrans haute densité
SEA, LAND, LAND_HI, BORDER = (220, 230, 228), (243, 239, 230), (236, 224, 204), (176, 168, 152)
INK, MUTED, RED, TEAL = (20, 23, 28), (107, 101, 88), (200, 69, 44), (47, 93, 98)
SEV = {1: (111, 159, 152), 2: (184, 134, 47), 3: (198, 106, 40), 4: (168, 50, 42)}
# rayon de l'alerte selon la précision du lieu (km) : ordre de grandeur de l'incertitude, pas une zone d'impact mesurée
PRECISION_KM = {"exact": 3, "city": 15, "region": 60}
TXT = {"fr": {"zone": "Rayon de l'alerte ≈ {r} km", "country": "Lieu connu au pays près", "reach": "Rayon d'action ≈ {r} km", "places": "Lieux cités par la presse (25 km autour)", "official": "Zone officielle de l'alerte", "site": "Votre site · rayon {r} km",
              "credit": "Fond : Natural Earth · villes : GeoNames"},
       "en": {"zone": "Alert radius ≈ {r} km", "country": "Location known to country level", "reach": "Action radius ≈ {r} km", "places": "Places reported by the press (25 km around)", "official": "Official alert area", "site": "Your site · {r} km radius",
              "credit": "Basemap: Natural Earth · cities: GeoNames"}}


@lru_cache(maxsize=1)
def _countries():
    return Countries()


@lru_cache(maxsize=1)
def _cities():
    """[(nom, lat, lon, population)] des villes GeoNames > 15 000 habitants ; [] si le fichier n'est pas téléchargé."""
    out = []
    try:
        with open(ROOT / "data" / "geonames" / "cities15000.txt", encoding="utf-8") as fh:
            for line in fh:
                f = line.split("\t")
                if len(f) > 14:
                    out.append((f[1], float(f[4]), float(f[5]), int(f[14] or 0)))
    except (OSError, ValueError):
        return []
    return out


def _font(size, bold=False):
    from PIL import ImageFont
    for name in (("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"), ("Arial Bold.ttf" if bold else "Arial.ttf")):
        for d in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/", "C:/Windows/Fonts/", ""):
            try:
                return ImageFont.truetype(d + name, size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size)
    except TypeError:          # Pillow ancien
        return ImageFont.load_default()


def near_city(lat, lon):
    """v0.173 : ville qui nomme un secteur : la plus peuplée à moins de 60 km, sinon la plus proche de plus de 100 000 habitants
    à moins de 200 km ; None sinon (ou si le fichier des villes manque)."""
    from .geo import haversine_km
    box = [(n, p, haversine_km(lat, lon, a, b)) for n, a, b, p in _cities() if abs(a - lat) < 2]
    close = [c for c in box if c[2] <= 60]
    if close:
        return max(close, key=lambda c: c[1])[0]
    far = [c for c in box if c[1] >= 100000 and c[2] <= 200]
    return min(far, key=lambda c: c[2])[0] if far else None


def radius_for(e):
    """Rayon de l'alerte (km) d'un événement, ou None s'il n'est situé qu'au pays près."""
    if (e.get("reach") or {}).get("km"):   # v0.201 : rayon d'action de l'aléa (veille/portee.py), pas la précision du lieu
        return float(e["reach"]["km"])
    if e.get("radius_km"):
        return float(e["radius_km"])
    return PRECISION_KM.get(e.get("precision") or "city")


def render(e, lang="fr", site=None):
    """PNG (octets) de la mini-carte de l'événement e ; site = {lat, lon, radius_km, name} pour une alerte de site.
    None si l'événement n'a pas de coordonnées, si Pillow manque ou en cas d'erreur (l'e-mail part alors sans carte)."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    try:
        lat, lon = float(e["lat"]), float(e["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    lang = lang if lang in TXT else "fr"
    try:   # v0.209 : rues et relief ; sans fond détaillé, la carte dessinée ci-dessous
        from . import carte_mail
        full = carte_mail.event(e, lat, lon, lang, site)
        if full:
            return full
    except Exception as exc:   # dit dans le journal de la collecte (fond_carte.summary)
        fond_carte._STATE["error"] = f"{type(exc).__name__}: {exc}"[:120]
    try:
        return _render(Image, ImageDraw, e, lat, lon, lang, site)
    except Exception:          # une carte ratée ne doit jamais empêcher l'alerte de partir
        return None


def _references(dr, px, view, busy, lang, zone=(), n=9):
    """v0.180 : de quoi se situer – noms des pays visibles et villes les plus peuplées, sans chevauchement ni cadre caché."""
    lon0, lon1, lat0, lat1 = view
    S, w, h = SCALE, W * SCALE, H * SCALE
    boxes = [(0, 0, 250 * S, 52 * S), (w - 190 * S, 0, w, 116 * S), (0, h - 34 * S, 180 * S, h), (w - 220 * S, h - 20 * S, w, h)] + [
        (x - 14 * S, y - 14 * S, x + 14 * S, y + 14 * S) for x, y in busy]

    def free(b):
        return b[0] > 2 * S and b[2] < w - 2 * S and b[1] > 2 * S and b[3] < h - 2 * S and all(b[2] < c[0] or b[0] > c[2] or b[3] < c[1] or b[1] > c[3] for c in boxes)

    big, small = _font(12 * S, True), _font(10 * S)
    for it in sorted(_countries().items, key=lambda it: it["iso2"] not in zone):
        lab, box = it.get("label"), it["bbox"]
        if not lab or (it["iso2"] not in zone and (box[2] - box[0]) + (box[3] - box[1]) < 1.5):   # micro-États : seulement si concernés
            continue
        spots = [(lab[0], lab[1])]
        bx0, by0, bx1, by1 = it["bbox"]
        if bx1 > lon0 and bx0 < lon1 and by1 > lat0 and by0 < lat1:   # étiquette hors du cadre : un point du pays qui y est
            spots += [(p[0], p[1]) for poly in it["polys"] for p in poly[0] if lon0 < p[0] < lon1 and lat0 < p[1] < lat1][::7][:12]
        for lo, la in spots:
            if not (lon0 < lo < lon1 and lat0 < la < lat1):
                continue
            x, y = px(lo, la)
            name = str(it.get(f"name_{lang}") or it["name_en"])
            tw = dr.textlength(name, font=big)
            x = min(max(x, tw / 2 + 6 * S), w - tw / 2 - 6 * S)
            b = (x - tw / 2, y - 8 * S, x + tw / 2, y + 8 * S)
            if free(b):
                dr.text((b[0], b[1]), name, font=big, fill=(150, 140, 120))
                boxes.append(b)
                break
    drawn = 0
    for name, cla, clo, _pop in sorted((c for c in _cities() if lon0 < c[2] < lon1 and lat0 < c[1] < lat1), key=lambda c: -c[3])[:60]:
        x, y = px(clo, cla)
        b = (x - 4 * S, y - 7 * S, x + 7 * S + dr.textlength(name, font=small), y + 7 * S)
        if drawn >= n or not free(b):
            continue
        dr.ellipse((x - 2.5 * S, y - 2.5 * S, x + 2.5 * S, y + 2.5 * S), fill=INK)
        dr.text((x + 5 * S, y - 6 * S), name, font=small, fill=INK)
        boxes.append(b)
        drawn += 1


def _inset(Image, ImageDraw, im, cx, cy, span, zone, at=None):
    """v0.180 : vignette de situation (haut droite) – la même zone vue de loin, avec le cadre de la carte principale."""
    S, iw, ih = SCALE, 176 * SCALE, 104 * SCALE
    far = min(max(span * 7, 1500.0), 6000.0)
    kx = 111.32 * max(math.cos(math.radians(cy)), 0.2)
    ppk = iw / (2 * far)
    px = lambda lo, la: ((lo - cx) * kx * ppk + iw / 2, ih / 2 - (la - cy) * 110.57 * ppk)
    pic = Image.new("RGB", (iw, ih), SEA)
    dr = ImageDraw.Draw(pic)
    x0, x1, y0, y1 = cx - far / kx, cx + far / kx, cy - far * ih / iw / 110.57, cy + far * ih / iw / 110.57
    for it in _countries().items:
        bx0, by0, bx1, by1 = it["bbox"]
        if bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1:
            continue
        for poly in it["polys"]:
            q = [px(p[0], p[1]) for p in poly[0]]
            if len(q) > 2:
                dr.polygon(q, fill=ZONE if it["iso2"] in zone else LAND, outline=BORDER)
    a, b = max(span * ppk, 5 * S), max(span * H / W * ppk, 4 * S)
    dr.rectangle((iw / 2 - a, ih / 2 - b, iw / 2 + a, ih / 2 + b), outline=RED, width=2 * S)
    dr.rectangle((0, 0, iw - 1, ih - 1), outline=(120, 112, 96), width=S)
    im.paste(pic, at or (W * S - iw - 8 * S, 8 * S))


def _render(Image, ImageDraw, e, lat, lon, lang, site):
    T, S = TXT[lang], SCALE
    r_km = radius_for(e)
    cx, cy = lon, lat
    span = max((2.2 if (r_km or 0) > 60 else 4) * (r_km or 0), 130.0)                           # demi-largeur de la vue (km)
    if site:
        cx, cy = (lon + float(site["lon"])) / 2, (lat + float(site["lat"])) / 2
        d = math.hypot((lon - float(site["lon"])) * 111.32 * math.cos(math.radians(cy)), (lat - float(site["lat"])) * 110.57)
        span = max(span, d * 0.9 + float(site.get("radius_km") or 25) * 1.6)
    country = _countries().by_iso2.get(e.get("country") or "")
    if r_km is None and country:                                 # lieu au pays près : la vue cadre le pays
        # la partie du pays qui contient le point, à défaut la plus grande (pas les territoires d'outre-mer)
        parts = [[(q[0], q[1]) for q in poly[0]] for poly in country["polys"]]
        bb = [(min(x for x, _ in r), min(y for _, y in r), max(x for x, _ in r), max(y for _, y in r)) for r in parts]
        inside = [b for b in bb if b[0] <= lon <= b[2] and b[1] <= lat <= b[3]]
        x0, y0, x1, y1 = inside[0] if inside else max(bb, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        span = max(span, (x1 - x0) * 111.32 * math.cos(math.radians(cy)) * 0.62, (y1 - y0) * 110.57 * 1.1)
    kx = 111.32 * math.cos(math.radians(cy))                     # km par degré de longitude à cette latitude
    w, h = W * S, H * S
    ppk = w / (2 * span)                                         # pixels par km
    px = lambda lo, la: ((lo - cx) * kx * ppk + w / 2, h / 2 - (la - cy) * 110.57 * ppk)
    lon0, lon1 = cx - span / kx, cx + span / kx
    lat0, lat1 = cy - span * h / w / 110.57, cy + span * h / w / 110.57

    im = Image.new("RGB", (w, h), SEA)
    dr = ImageDraw.Draw(im, "RGBA")
    for it in _countries().items:
        bx0, by0, bx1, by1 = it["bbox"]
        if bx1 < lon0 or bx0 > lon1 or by1 < lat0 or by0 > lat1:
            continue
        fill = LAND_HI if country and it["iso2"] == country["iso2"] else LAND
        for poly in it["polys"]:
            for k, ring in enumerate(poly):
                pts = [px(p[0], p[1]) for p in ring]
                if len(pts) > 2:
                    dr.polygon(pts, fill=SEA if k else fill, outline=BORDER)
    f_lab, f_small = _font(12 * S, True), _font(10 * S)
    ex, ey = px(lon, lat)
    _references(dr, px, (lon0, lon1, lat0, lat1), [(ex, ey), (ex + 60 * S, ey - 18 * S), (ex + 110 * S, ey - 18 * S)], lang, {(country or {}).get("iso2")})
    # cercle de vigilance du site (alerte de site)
    if site:
        sx, sy = px(float(site["lon"]), float(site["lat"]))
        sr = float(site.get("radius_km") or 25) * ppk
        dr.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=TEAL + (28,), outline=TEAL + (220,), width=2 * S)
        dr.rectangle((sx - 4 * S, sy - 4 * S, sx + 4 * S, sy + 4 * S), fill=TEAL, outline=(255, 255, 255), width=S)
    # rayon de l'alerte et point de l'événement
    col = SEV.get(int(e.get("severity") or 1), SEV[2])
    polys = (e.get("zone") or {}).get("p") if (e.get("reach") or {}).get("basis") in ("official", "places") else None
    if polys:
        for ring in polys:
            dr.polygon([px(x, y) for y, x in ring], fill=RED + (40,), outline=RED + (235,))
            dr.line([px(x, y) for y, x in [*ring, ring[0]]], fill=RED + (235,), width=2 * S)
    elif r_km:
        rr = max(r_km * ppk, 10 * S)
        dr.ellipse((ex - rr, ey - rr, ex + rr, ey + rr), fill=RED + (40,), outline=RED + (235,), width=2 * S)
    dr.ellipse((ex - 7 * S, ey - 7 * S, ex + 7 * S, ey + 7 * S), fill=col, outline=(255, 255, 255), width=3 * S)
    place = str(e.get("place") or (country or {}).get("name_" + lang) or "")[:40]
    if place:
        tw = dr.textlength(place, font=f_lab)
        lx = min(max(ex + 12 * S, 8 * S), w - tw - 16 * S)
        ly = ey - 26 * S if ey > 40 * S else ey + 12 * S
        dr.rounded_rectangle((lx - 6 * S, ly - 3 * S, lx + tw + 6 * S, ly + 17 * S), 5 * S, fill=(255, 255, 255, 235), outline=BORDER)
        dr.text((lx, ly), place, font=f_lab, fill=INK)
    # légende (haut gauche), échelle (bas gauche), crédits (bas droite)
    leg = [(RED, (T["official"] if (e.get("reach") or {}).get("basis") == "official" else T["places"]) if polys else T["reach" if e.get("reach") else "zone"].format(r=round(r_km)) if r_km else T["country"])]
    if site:
        leg.append((TEAL, T["site"].format(r=round(float(site.get("radius_km") or 25)))))
    y = 8 * S
    for c, txt in leg:
        tw = dr.textlength(txt, font=f_small)
        dr.rounded_rectangle((8 * S, y, 8 * S + tw + 26 * S, y + 18 * S), 5 * S, fill=(255, 255, 255, 230))
        dr.ellipse((13 * S, y + 5 * S, 21 * S, y + 13 * S), fill=c)
        dr.text((25 * S, y + 3 * S), txt, font=f_small, fill=INK)
        y += 22 * S
    nice = [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000]
    km = max([n for n in nice if n * ppk <= w * 0.22] or [1])
    bx, by = 12 * S, h - 14 * S
    lab = f"{km} km"
    dr.rectangle((bx - 4 * S, by - 16 * S, bx + km * ppk + dr.textlength(lab, font=f_small) + 12 * S, by + 6 * S), fill=(255, 255, 255, 210))
    dr.line((bx, by, bx + km * ppk, by), fill=INK, width=2 * S)
    for xx in (bx, bx + km * ppk):
        dr.line((xx, by - 5 * S, xx, by), fill=INK, width=2 * S)
    dr.text((bx + km * ppk + 5 * S, by - 12 * S), lab, font=f_small, fill=INK)
    cred = T["credit"] if _cities() else T["credit"].split(" · ")[0]
    tw = dr.textlength(cred, font=f_small)
    dr.rectangle((w - tw - 14 * S, h - 18 * S, w, h), fill=(255, 255, 255, 200))
    dr.text((w - tw - 8 * S, h - 16 * S), cred, font=f_small, fill=MUTED)
    _inset(Image, ImageDraw, im, cx, cy, span, {(country or {}).get("iso2")})
    dr.rectangle((0, 0, w - 1, h - 1), outline=BORDER, width=S)
    buf = BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


ZONE = (233, 205, 160)                 # pays de la zone d'une pré-alerte (plus marqué que LAND_HI)
ZTXT = {"fr": {"zone": "Zone de la pré-alerte", "pts": "Indice localisé · rayon ≈ précision", "chain": "Point de la chaîne de risque"},
        "en": {"zone": "Pre-alert area", "pts": "Located clue · radius ≈ precision", "chain": "Risk-chain point"}}


def zone_points(r):
    """Indices localisés d'une pré-alerte : [(lat, lon, rayon km, libellé, type)] (événements, presse, points de chaîne)."""
    out = []
    for h in r.get("hits") or []:
        for x in h.get("items") or []:
            if x.get("lat") is not None and x.get("lon") is not None and x.get("precision") not in ("country", "zone"):   # pays seul : teinte, pas de point
                out.append((float(x["lat"]), float(x["lon"]), PRECISION_KM.get(x.get("precision") or "city"), "", "clue"))
            for p in x.get("pts") or []:
                out.append((float(p["lat"]), float(p["lon"]), None, str(p.get("nom") or ""), "chain"))
    seen, uniq = set(), []
    for p in out:
        k = (round(p[0], 2), round(p[1], 2))
        if k not in seen:
            seen.add(k)
            uniq.append(p)
    return uniq[:40]


def render_zone(r, lang="fr"):
    """PNG de la carte d'une pré-alerte (v0.169) : pays de la zone teintés, indices localisés avec leur rayon, points de
    chaîne de risque. None si rien n'est localisable, si Pillow manque ou en cas d'erreur (l'e-mail part sans carte)."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    lang = lang if lang in ZTXT else "fr"
    try:
        from . import carte_mail
        full = carte_mail.prealert(r, lang)
        if full:
            return full
    except Exception as exc:   # dit dans le journal de la collecte (fond_carte.summary)
        fond_carte._STATE["error"] = f"{type(exc).__name__}: {exc}"[:120]
    try:
        return _render_zone(Image, ImageDraw, r, lang)
    except Exception:
        return None


def _main_bbox(it):
    """Emprise de la partie principale d'un pays (la plus grande), sans les territoires lointains."""
    bb = [(min(q[0] for q in poly[0]), min(q[1] for q in poly[0]), max(q[0] for q in poly[0]), max(q[1] for q in poly[0]))
          for poly in it["polys"] if poly and poly[0]]
    return max(bb, key=lambda b: (b[2] - b[0]) * (b[3] - b[1])) if bb else it["bbox"]


def _render_zone(Image, ImageDraw, r, lang):
    T, Z, S = TXT[lang], ZTXT[lang], SCALE
    by = _countries().by_iso2
    zone = [c for c in (r.get("countries") or []) if c in by]
    pts = zone_points(r)
    if not pts and not zone:
        return None
    xs, ys = [p[1] for p in pts], [p[0] for p in pts]
    if pts:
        # les pays de la zone sans indice localisé élargissent aussi la vue (agenda, vigilance nationale)
        located = {c for c in zone if any(_main_bbox(by[c])[0] <= p[1] <= _main_bbox(by[c])[2] and _main_bbox(by[c])[1] <= p[0] <= _main_bbox(by[c])[3] for p in pts)}
        extra = [c for c in zone if c not in located][:8]
    else:
        extra = zone[:12]
    for c in extra:
        x0, y0, x1, y1 = _main_bbox(by[c])
        xs += [x0, x1]
        ys += [y0, y1]
    lon0, lon1, lat0, lat1 = min(xs), max(xs), min(ys), max(ys)
    cx, cy = (lon0 + lon1) / 2, (lat0 + lat1) / 2
    kx = 111.32 * math.cos(math.radians(cy))
    w, h = W * S, H * S
    span = max((lon1 - lon0) * kx / 2 * 1.25, (lat1 - lat0) * 110.57 / 2 * 1.25 * w / h, 130.0)
    ppk = w / (2 * span)
    px = lambda lo, la: ((lo - cx) * kx * ppk + w / 2, h / 2 - (la - cy) * 110.57 * ppk)
    vx0, vx1 = cx - span / kx, cx + span / kx
    vy0, vy1 = cy - span * h / w / 110.57, cy + span * h / w / 110.57
    im = Image.new("RGB", (w, h), SEA)
    dr = ImageDraw.Draw(im, "RGBA")
    zs = set(zone)
    for it in _countries().items:
        bx0, by0, bx1, by1 = it["bbox"]
        if bx1 < vx0 or bx0 > vx1 or by1 < vy0 or by0 > vy1:
            continue
        fill = ZONE if it["iso2"] in zs else LAND
        for poly in it["polys"]:
            for k, ring in enumerate(poly):
                q = [px(p[0], p[1]) for p in ring]
                if len(q) > 2:
                    dr.polygon(q, fill=SEA if k else fill, outline=BORDER)
    f_small, f_lab = _font(10 * S), _font(11 * S, True)
    _references(dr, px, (vx0, vx1, vy0, vy1), [px(p[1], p[0]) for p in pts], lang, zs)
    labelled = 0
    for la, lo, rad, name, kind in pts:
        x, y = px(lo, la)
        if kind == "clue":
            rr = max((rad or 15) * ppk, 6 * S)
            dr.ellipse((x - rr, y - rr, x + rr, y + rr), fill=RED + (38,), outline=RED + (220,), width=max(1, S))
            dr.ellipse((x - 4 * S, y - 4 * S, x + 4 * S, y + 4 * S), fill=RED, outline=(255, 255, 255), width=S)
        else:
            dr.ellipse((x - 5 * S, y - 5 * S, x + 5 * S, y + 5 * S), fill=(184, 134, 47), outline=(255, 255, 255), width=S)
            if name and labelled < 4:
                dr.text((x + 7 * S, y - 7 * S), name[:24], font=f_lab, fill=INK)
                labelled += 1
    leg = [(ZONE, Z["zone"], "sq")]
    if any(p[4] == "clue" for p in pts):
        leg.append((RED, Z["pts"], "dot"))
    if any(p[4] == "chain" for p in pts):
        leg.append(((184, 134, 47), Z["chain"], "dot"))
    y = 8 * S
    for c, txt, shape in leg:
        tw = dr.textlength(txt, font=f_small)
        dr.rounded_rectangle((8 * S, y, 8 * S + tw + 26 * S, y + 18 * S), 5 * S, fill=(255, 255, 255, 230))
        if shape == "sq":
            dr.rectangle((13 * S, y + 4 * S, 21 * S, y + 14 * S), fill=c, outline=BORDER)
        else:
            dr.ellipse((13 * S, y + 5 * S, 21 * S, y + 13 * S), fill=c)
        dr.text((25 * S, y + 3 * S), txt, font=f_small, fill=INK)
        y += 22 * S
    nice = [5, 10, 20, 25, 50, 100, 200, 250, 500, 1000]
    km = max([n for n in nice if n * ppk <= w * 0.22] or [5])
    bx, bby, lab = 12 * S, h - 14 * S, f"{km} km"
    dr.rectangle((bx - 4 * S, bby - 16 * S, bx + km * ppk + dr.textlength(lab, font=f_small) + 12 * S, bby + 6 * S), fill=(255, 255, 255, 210))
    dr.line((bx, bby, bx + km * ppk, bby), fill=INK, width=2 * S)
    dr.text((bx + km * ppk + 5 * S, bby - 12 * S), lab, font=f_small, fill=INK)
    cred = T["credit"] if _cities() else T["credit"].split(" · ")[0]
    tw = dr.textlength(cred, font=f_small)
    dr.rectangle((w - tw - 14 * S, h - 18 * S, w, h), fill=(255, 255, 255, 200))
    dr.text((w - tw - 8 * S, h - 16 * S), cred, font=f_small, fill=MUTED)
    _inset(Image, ImageDraw, im, cx, cy, span, zs)
    dr.rectangle((0, 0, w - 1, h - 1), outline=BORDER, width=S)
    buf = BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()
