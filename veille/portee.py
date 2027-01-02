"""Rayon d'action des incidents (v0.201, demande de Stef du 25/12/2026) : jusqu'où un aléa peut-il toucher un site ou un voyageur ?

À ne pas confondre avec la précision du lieu (« ville », « région »), qui dit où est l'incident, pas jusqu'où il porte.

1. **D'où vient le rayon** (`reach.basis`), du plus sûr au moins sûr :
   - `official` : zone publiée par le service émetteur (polygones et cercles des vigilances CAP, du NWS, de l'INMET ; rayon des
     vents de 34 nœuds des avis de cyclone du JTWC). Jamais corrigée : on ne redessine pas une zone officielle ;
   - `zones` : zones officielles connues par leur nom seulement (départements de Météo-France) : cercle qui les contient ;
   - `model` : séismes. Équation d'atténuation d'Allen, Wald et Worden (2012, J. Seismology 16, 409-433, distance
     hypocentrale), avec la magnitude et la profondeur : `km` = intensité V (secousse forte, dégâts très légers possibles),
     `core` = intensité VI (dégâts légers et plus) ;
   - `estimate` : ordre de grandeur par aléa et par gravité (table BASE), pour les incidents connus par la presse. Ce sont des
     hypothèses de départ, affichées comme telles, que l'étape 2 corrige.
   Sans objet : conflits, attaques, criminalité, politique, cyber, santé, pannes ; sécheresse (diffuse) ; lieu connu au pays près.

2. **Rétro-ingénierie** (`learn`) : chaque dégât recensé ensuite (incident de presse situé à la ville, de la même famille, avec des
   mots de dégâts) est rattaché à l'aléa le plus proche encore actif, et on mesure sa distance rapportée au rayon annoncé (ρ).
   Le bruit de fond (dégâts sans rapport, répartis au hasard) est estimé entre 2 et 3 rayons, par unité de surface, puis retiré.
   Le bon rayon contient 80 % des dégâts restants : c'est le facteur k de l'aléa, ramené vers 1 tant qu'il y a peu de cas
   (n / (n + 20)), borné entre 0,5 et 2, appliqué dès 10 dégâts et 5 aléas différents, revu au plus une fois par semaine.
   Pour les zones officielles, la part de dégâts à l'intérieur est mesurée et publiée, sans rien corriger.

3. **À quoi il sert** : dessin sur la carte, la fiche et l'e-mail ; un site situé dans une zone `official`, `zones` ou `model` est
   concerné même s'il est hors de son propre rayon de vigilance. Une simple estimation ne déclenche rien de plus.

Limites : la presse couvre mal les zones peu peuplées, donc un rayon peut être juste sans aucun dégât recensé (on ne compte jamais
l'absence de dégâts comme une erreur). Tout est recalculé à chaque collecte depuis la mémoire ; seuls les facteurs, leur historique
et le premier rayon annoncé sont gardés (store.state.portee). Aucune donnée personnelle.
"""
import math
import re
from datetime import timedelta

from .geo import haversine_km
from .model import parse_iso

# km par gravité (1 à 4) : hypothèses de départ, pas des mesures
BASE = {"storm": (10, 20, 40, 80), "flood": (5, 10, 20, 40), "wildfire": (3, 5, 10, 25), "landslide": (1, 2, 3, 5),
        "volcano": (5, 10, 20, 50), "extreme_temp": (30, 50, 100, 150), "cyclone": (100, 200, 300, 350)}
FAMILY = {"cyclone": {"cyclone", "storm", "flood", "landslide"}, "storm": {"storm", "flood", "landslide"}, "flood": {"flood", "landslide"},
          "wildfire": {"wildfire"}, "earthquake": {"earthquake", "landslide"}, "volcano": {"volcano"}, "landslide": {"landslide"},
          "extreme_temp": {"extreme_temp"}}
HOURS = {"earthquake": 72, "cyclone": 72, "flood": 96, "volcano": 96}   # durée des dégâts quand la fin n'est pas annoncée (sinon 48 h)
DAMAGE = re.compile(r"\b(?:killed?|dead|deaths?|dies|died|injur\w+|hurt|missing|damag\w+|destroy\w+|collaps\w+|evacuat\w+|displaced|stranded|trapped|"
                    r"swept|submerg\w+|flooded|inundat\w+|uproot\w+|power cuts?|outages?|without power|blackouts?|cancel\w+|closed|closure|blocked|cut off|"
                    r"morts?|tu[ée]e?s?|bless[ée]\w*|disparus?|d[ée]g[âa]ts|d[ée]trui\w+|effondr\w+|[ée]vacu\w+|sinistr\w+|inond[ée]\w*|coup[ée]e?s|bloqu[ée]\w*)\b", re.I)
SITE_BASES = ("official", "zones", "model", "places")
TARGET, MIN_DAMAGE, MIN_EVENTS, SHRINK, BOUNDS = 0.8, 10, 5, 20, (0.5, 2.0)
MAX_POLYS, MAX_VERTICES = 8, 40


# ------------------------------------------------------------------ géométrie
def in_ring(lat, lon, ring):
    inside, j = False, len(ring) - 1
    for i in range(len(ring)):
        (yi, xi), (yj, xj) = ring[i], ring[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi:
            inside = not inside
        j = i
    return inside


def _edge_km(lat, lon, ring):
    """Distance (km) d'un point au bord d'un polygone (plan local, suffisant à cette échelle)."""
    kx, ky, best = 111.32 * math.cos(math.radians(lat)), 110.57, float("inf")
    pts = [((x - lon) * kx, (y - lat) * ky) for y, x in ring]
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1], strict=True):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, -(ax * dx + ay * dy) / ((dx * dx + dy * dy) or 1e-12)))
        best = min(best, math.hypot(ax + t * dx, ay + t * dy))
    return best


def simplify(ring, n=MAX_VERTICES):
    """Au plus `n` sommets, deux décimales (≈ 1 km) : retire à chaque fois le sommet qui change le moins la forme."""
    pts = []
    for y, x in ring:
        p = [round(float(y), 2), round(float(x), 2)]
        if not pts or p != pts[-1]:
            pts.append(p)
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts.pop()
    while len(pts) > n:
        k = len(pts)
        area = lambda i: abs((pts[i][1] - pts[i - 1][1]) * (pts[(i + 1) % k][0] - pts[i - 1][0]) - (pts[(i + 1) % k][1] - pts[i - 1][1]) * (pts[i][0] - pts[i - 1][0]))  # noqa: E731, B023
        pts.pop(min(range(k), key=area))
    return pts


def circle_ring(lat, lon, km, n=24):
    kx = 111.32 * max(0.05, math.cos(math.radians(lat)))
    return [[lat + km / 110.57 * math.sin(2 * math.pi * i / n), lon + km / kx * math.cos(2 * math.pi * i / n)] for i in range(n)]


def zone_of(rings, centre=None):
    """{centre, km, p} d'une zone : `p` = polygones simplifiés, `km` = distance du centre au point le plus éloigné ; None si vide."""
    rings = [r for r in rings if len(r) >= 3]
    if not rings:
        return None
    ys, xs = [y for r in rings for y, _ in r], [x for r in rings for _, x in r]
    c = centre or (round((min(ys) + max(ys)) / 2, 3), round((min(xs) + max(xs)) / 2, 3))
    big = sorted(rings, key=lambda r: -(max(y for y, _ in r) - min(y for y, _ in r)) * (max(x for _, x in r) - min(x for _, x in r)))[:MAX_POLYS]
    km = max(haversine_km(c[0], c[1], y, x) for y, x in zip(ys, xs, strict=True))
    return {"centre": c, "km": max(1, round(km)), "p": [s for r in big if len(s := simplify(r)) >= 3]}


def _gap_km(a, b):
    """Écart (km) entre deux rectangles [lat min, lon min, lat max, lon max] ; 0 s'ils se touchent."""
    dy = max(0.0, a[0] - b[2], b[0] - a[2])
    dx = max(0.0, a[1] - b[3], b[1] - a[3])
    return math.hypot(dy * 110.57, dx * 111.32 * math.cos(math.radians((a[0] + a[2] + b[0] + b[2]) / 4)))


def clusters(boxes, link_km=100):
    """Groupes d'indices de rectangles voisins (moins de `link_km` entre deux). Nain, Quaqtaq et Norfolk font trois groupes."""
    left, out = set(range(len(boxes))), []
    while left:
        stack = [left.pop()]
        group = list(stack)
        while stack:
            i = stack.pop()
            near = [j for j in left if _gap_km(boxes[i], boxes[j]) <= link_km]
            left.difference_update(near)
            stack += near
            group += near
        out.append(sorted(group))
    return sorted(out, key=lambda g: (-len(g), g[0]))


# ------------------------------------------------------------------ 1. rayon
def intensity(mag, dist_km):
    """Intensité (échelle de Mercalli modifiée) à une distance hypocentrale : Allen et al. (2012), version Rhypo, sans effet de site."""
    rm = -0.209 + 2.042 * math.exp(mag - 5)
    i = 2.085 + 1.428 * mag - 1.402 * math.log(math.sqrt(dist_km ** 2 + rm ** 2))
    return i + (0.078 * math.log(dist_km / 50) if dist_km > 50 else 0)


def quake_km(mag, depth, level):
    """Distance à l'épicentre (km) jusqu'où l'intensité atteint `level` ; 0 si elle ne l'atteint nulle part."""
    depth = max(1.0, float(depth))
    if intensity(mag, depth) < level:
        return 0
    lo, hi = depth, 1500.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if intensity(mag, mid) >= level else (lo, mid)
    return round(math.sqrt(max(0.0, lo * lo - depth * depth)))


_MAG = re.compile(r"\bM(?:agnitude|w|l|b)?\s*(\d(?:\.\d)?)\b")
_DEPTH = re.compile(r"(?:depth|profondeur|profundidad)\D{0,12}(\d{1,3})(?:\.\d+)?\s*km", re.I)


def magnitude(ev):
    """(magnitude, profondeur) d'un séisme mesuré, ou None ; 15 km par défaut (séisme superficiel ordinaire)."""
    text = f"{ev.get('title') or ''} · {ev.get('summary') or ''}"
    m = _MAG.search(text)
    if not m or not 3 <= float(m.group(1)) <= 9.9:
        return None
    d = _DEPTH.search(text)
    return float(m.group(1)), float(d.group(1)) if d else 15.0


def initial(ev):
    """Rayon annoncé avant toute correction : {km, basis, …} ou None si la notion n'a pas de sens pour cet incident."""
    cat, zone = ev.get("category"), ev.get("zone") or {}
    if ev.get("lat") is None or ev.get("lon") is None:
        return None
    if zone.get("km"):
        return {"km": zone["km"], "basis": "places" if zone.get("places") else "official" if zone.get("p") or zone.get("exact") else "zones"}
    if cat == "earthquake":
        q = magnitude(ev)
        km = quake_km(*q, 5) if q and ev.get("precision") == "exact" else 0
        return {"km": km, "basis": "model", "core": quake_km(*q, 6)} if km else None
    if cat not in BASE or ev.get("precision") == "country" or "vigilance" in (ev.get("tags") or []) \
            or ev.get("source") in ("Meteoalarm", "NWS", "INMET", "Vigicrues", "Environment Agency"):
        return None   # vigilance sans zone connue : ne pas inventer un cercle autour du centre d'un pays ou d'un État
    return {"km": BASE[cat][max(1, min(4, int(ev.get("severity") or 1))) - 1], "basis": "estimate"}


def covers(ev, lat, lon):
    """Ce lieu est-il dans la zone d'action (officielle, ou modélisée) de l'incident ? Une estimation ne suffit pas."""
    r = ev.get("reach") or {}
    if r.get("basis") not in SITE_BASES or lat is None or lon is None:
        return False
    polys = (ev.get("zone") or {}).get("p")
    if polys:
        return any(in_ring(lat, lon, p) for p in polys)
    return haversine_km(ev["lat"], ev["lon"], lat, lon) <= r["km"]


def covers_target(ev, target):
    """Même question pour un site ou pour un trajet (un de ses points)."""
    pts = target.get("points") or [[target.get("lat"), target.get("lon")]]
    return any(covers(ev, a, b) for a, b in pts)


# ------------------------------------------------------------------ 2. rétro-ingénierie
def _window(ev):
    try:
        t0 = min(parse_iso(ev.get("start") or ev["date"]), parse_iso(ev["date"]))
        end = parse_iso(ev["end"]) if ev.get("end") else None
    except (KeyError, TypeError, ValueError):
        return None
    t1 = max(end or t0, parse_iso(ev["date"])) + timedelta(hours=24) if end else t0 + timedelta(hours=HOURS.get(ev["category"], 48))
    return t0 - timedelta(hours=6), t1


def is_damage(ev):
    """Dégât recensé : incident de presse situé à la ville, dont le texte parle de victimes, de destructions ou de coupures."""
    if "press" not in (ev.get("tags") or []) or ev.get("precision") not in ("city", "exact") or (ev.get("severity") or 0) < 2:
        return False
    return bool(DAMAGE.search(" ".join(str(ev.get(k) or "") for k in ("title", "title_en", "title_fr", "summary"))))


EDGE_KM = 100   # au-delà du bord d'une zone officielle, « proche » veut dire 100 km au plus, même pour une zone grande comme un État


def rho(ev, base, lat, lon):
    """Distance rapportée au rayon : ≤ 1 à l'intérieur ; pour un polygone, 1 + distance au bord / rayon (EDGE_KM au plus)."""
    polys = (ev.get("zone") or {}).get("p")
    if polys:
        if any(in_ring(lat, lon, p) for p in polys):
            return 0.5
        return 1 + min(_edge_km(lat, lon, p) for p in polys) / min(EDGE_KM, base["km"])
    return haversine_km(ev["lat"], ev["lon"], lat, lon) / base["km"]


def attribute(events):
    """Chaque dégât → l'aléa actif le plus proche (ρ ≤ 3). Renvoie {id de l'aléa: [(ρ, km, id du dégât)]} et les aléas retenus."""
    hazards = []
    for e in events:
        if e.get("category") in FAMILY and (b := initial(e)) and (w := _window(e)):
            hazards.append((e, b, w))
    found, taken = {}, set()   # taken : dégât déjà rattaché, qui n'est donc pas un nouvel aléa pour les suivants
    for d in sorted(events, key=lambda x: (str(x.get("date")), str(x.get("id")))):
        if d.get("category") not in FAMILY or not is_damage(d):
            continue
        t, best = parse_iso(d["date"]), None
        for e, b, (t0, t1) in hazards:
            if e["id"] == d["id"] or e["id"] in taken or d["category"] not in FAMILY[e["category"]] or not t0 <= t <= t1 or abs(e["lat"] - d["lat"]) > 3 * b["km"] / 110 + 5:
                continue
            if b["basis"] == "estimate" and (e["date"], e["id"]) >= (d["date"], d["id"]):
                continue   # entre deux récits de presse, le premier est l'aléa, le suivant un dégât
            r = rho(e, b, d["lat"], d["lon"])
            if r <= 3 and (best is None or r < best[0]):
                best = (r, haversine_km(e["lat"], e["lon"], d["lat"], d["lon"]), e["id"])
        if best:
            found.setdefault(best[2], []).append((best[0], round(best[1]), d["id"]))
            if best[0] <= 2:
                taken.add(d["id"])
    return found, {e["id"]: (e, b) for e, b, _ in hazards}


def factor(rhos):
    """(k brut, dégâts nets) : rayon relatif qui contient 80 % des dégâts, bruit de fond retiré ; (None, n) si rien ne dépasse le bruit."""
    noise = sum(1 for r in rhos if 2 < r <= 3) / 5            # par unité de surface (anneau 2-3 : 5 fois le disque unité)
    near = sorted(r for r in rhos if r <= 2)
    net = len(near) - 4 * noise
    if net < 0.5 * len(near) or net <= 0:                     # surtout du bruit : ne rien conclure
        return None, max(0, round(net, 1))
    for i, r in enumerate(near, 1):
        if i - noise * r * r >= TARGET * net:
            return r, round(net, 1)
    return near[-1], round(net, 1)


def learn(events):
    """Mesure par aléa et par origine du rayon : {« flood|estimate »: {n, events, inside, k, applied}} et le constat de chaque aléa."""
    found, hazards = attribute(events)
    groups, checks = {}, {}
    for eid, rows in found.items():
        e, b = hazards[eid]
        g = groups.setdefault(f"{e['category']}|{b['basis']}", {"rhos": [], "events": 0})
        # même ville que l'aléa : distance nulle faute de précision, sans doute le même fait raconté deux fois ; n'apprend rien du rayon
        far = [r for r, km, _ in rows if km >= 1]
        g["rhos"] += far
        g["events"] += any(r <= 2 for r in far)
        close = [(r, km) for r, km, _ in rows if r <= 2]      # au-delà de deux rayons : sans doute un autre fait
        if close:
            checks[eid] = {"n": len(close), "inside": sum(r <= 1 for r, _ in close), "far": max(km for _, km in close)}
    out = {}
    for key, g in groups.items():
        raw, net = factor(g["rhos"])
        n = sum(r <= 2 for r in g["rhos"])
        row = {"n": n, "events": g["events"], "inside": sum(r <= 1 for r in g["rhos"]), "net": net, "raw": None if raw is None else round(raw, 2), "k": 1.0}
        if raw and not key.endswith(("|official", "|zones")) and n >= MIN_DAMAGE and g["events"] >= MIN_EVENTS:
            row["k"] = round(min(BOUNDS[1], max(BOUNDS[0], math.exp(math.log(max(raw, 0.05)) * net / (net + SHRINK)))), 2)
        out[key] = row
    return out, checks


# ------------------------------------------------------------------ étape de la collecte
def run(events, state, now, log=print):
    """Écrit `reach` (et `reach_check`) dans les fiches ; renvoie le tableau publié sur la page « Fiabilité mesurée »."""
    mem = state.setdefault("portee", {})
    stats, checks = learn(events)
    ks, last = mem.setdefault("k", {}), mem.get("updated")
    if not last or now - parse_iso(last) >= timedelta(days=7):
        hist = mem.setdefault("history", [])
        for key, s in stats.items():
            if s["k"] != ks.get(key, 1.0):
                hist.append({"date": f"{now:%Y-%m-%d}", "key": key, "from": ks.get(key, 1.0), "to": s["k"], "n": s["n"]})
                ks[key] = s["k"]
        mem["history"], mem["updated"] = hist[-60:], now.isoformat()
    first, counts, alive = mem.setdefault("first", {}), {}, set()
    for e in events:
        e.pop("reach", None)
        e.pop("reach_check", None)
        b = initial(e)
        if not b:
            continue
        k = ks.get(f"{e['category']}|{b['basis']}", 1.0)
        if k != 1.0:
            b.update(km=max(1, round(b["km"] * k)), k=k)
            if b.get("core"):
                b["core"] = round(b["core"] * k)
        e["reach"] = b
        counts[b["basis"]] = counts.get(b["basis"], 0) + 1
        alive.add(e["id"])
        first.setdefault(e["id"], b["km"])
        if e["id"] in checks:
            e["reach_check"] = {**checks[e["id"]], "announced": first[e["id"]]}
    mem["first"] = {i: v for i, v in first.items() if i in alive}
    rows = [{"category": key.split("|")[0], "basis": key.split("|")[1], **s, "used": ks.get(key, 1.0)} for key, s in stats.items() if s["n"]]
    rows.sort(key=lambda r: -r["n"])
    n, inside = sum(r["n"] for r in rows), sum(r["inside"] for r in rows)
    log(f"  Rayon d'action : {sum(counts.values())} incident(s) ({', '.join(f'{v} {k}' for k, v in sorted(counts.items()))}) ; "
        f"{n} dégât(s) rattaché(s) à {sum(r['events'] for r in rows)} aléa(s), {inside} dans le rayon"
        + "".join(f" ; {r['category']} {r['basis']} ×{r['used']:g}" for r in rows if r["used"] != 1))
    return {"rows": rows, "history": mem["history"][-12:], "updated": mem["updated"], "target": TARGET, "min": MIN_DAMAGE, "min_events": MIN_EVENTS,
            "base": {c: list(v) for c, v in BASE.items()}}
