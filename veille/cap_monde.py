"""Vigilances officielles du monde entier au format CAP, pour les chaînes de risque mondiales (v0.34).

Source : registre de l'OMM des services d'alerte (Severe Weather Information Centre 3.0,
https://severeweather.wmo.int/json/sources.json) : plus de 100 services météorologiques et de protection civile
nationaux publient leurs vigilances au format CAP (Common Alerting Protocol, norme OASIS/UIT X.1303), chacun dans un
flux RSS ou Atom (souvent recopié par l'OMM ou par le dépôt public cap-sources). Contenu public, publié pour être
diffusé ; l'attribution reste celle de chaque service émetteur (champ `sender` de l'alerte).

Fonctionnement, plafonné et sans exception vers l'appelant :
1. le registre est relu au plus une fois par semaine (data/cap_sources.json) ;
2. à chaque collecte, les flux les plus anciennement lus (au plus `feeds_per_run`, chacun au plus toutes les `refresh_h`
   heures) sont relus ; chaque nouvelle alerte CAP (au plus `alerts_per_run`) est téléchargée et réduite à : type de
   phénomène → variable du moteur, niveau 0 à 3 (Minor 0, Moderate 1 = jaune, Severe 2 = orange, Extreme 3 = rouge),
   début, fin, zones (polygones simplifiés, cercles, noms) ;
3. la mémoire (data/cap_monde.json) garde les alertes non expirées ; une alerte « Cancel » efface celle qu'elle vise.
Pour un point de veille, une alerte compte si le point est dans un de ses polygones ou cercles, ou, à défaut de
géométrie, si le nom du point (ville) figure dans la description de zone. Aucune donnée personnelle.
"""
import json
import math
import re
import time
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

from . import http

SOURCES_URL = "https://severeweather.wmo.int/json/sources.json"
DEFAULTS = {"enabled": True, "feeds_per_run": 40, "alerts_per_run": 150, "refresh_h": 3, "time_budget_s": 45,
            "sources_days": 7, "max_vertices": 120}
SEVERITY = {"minor": 0, "moderate": 1, "severe": 2, "extreme": 3}
# type de phénomène (texte de <event>, plusieurs langues) → variable du moteur ; le premier motif trouvé l'emporte
EVENT_VARS = [
    ("vigilance_cyclone", r"cyclon|typhoon|typhon|hurrican|ouragan|huracan|tropical storm|tempete tropicale|tormenta tropical"),
    ("vigilance_feux", r"\bfire|\bfeux?\b|incendi|bushfire|wildfire|\bfogo"),
    ("vigilance_neige_verglas", r"\bsnow|\bneige|\bnieve|\bneve\b|schnee|\bice\b|\bicy\b|verglas|\bglace|\bhielo|\bgelo\b|"
                                r"freezing|blizzard|avalanch"),
    ("vigilance_orages", r"thunder|\borage|tormenta|temporal|gewitter|storm surge|lightning|\bhail|grele|granizo|tornad"),
    ("vigilance_pluie_crue", r"\brain|\bpluie|lluvia|\bchuva|pioggia|\bregen|flood|\bcrue|inond|inunda|alluvion|hochwasser|"
                             r"banjir|precipit|landslide|glissement|deslizamiento"),
    ("vigilance_canicule", r"\bheat|chaleur|canicul|\bcalor|\bcaldo|\bhitze|high temperature|temperature elevee|temperaturas? altas?"),
    ("vigilance_froid", r"\bcold|\bfroid|\bfrio\b|freddo|\bkalte|low temperature|grand froid|\bfrost|\bgel\b|helada|geada"),
    ("vigilance_vent", r"\bwind|\bvent\b|\bvents\b|viento|\bvento|\bsturm|\bgale|squall|bourrasque|rafale|\bstorm|"
                       r"tempete|tempestad|tempesta"),
]
VARS = sorted({v for v, _ in EVENT_VARS})


def _norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def event_var(text):
    t = _norm(text)
    for var, rx in EVENT_VARS:
        if re.search(rx, t):
            return var
    return None


def _ts(s):
    try:
        d = datetime.fromisoformat(str(s).strip().replace("Z", "+00:00"))
        return int((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp())
    except (TypeError, ValueError):
        return None


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _xml(text):
    if not text or "<!ENTITY" in text[:4000]:
        return None
    try:
        return ET.fromstring(text.encode("utf-8") if isinstance(text, str) else text)
    except ET.ParseError:
        return None


def _find(el, name):
    return [x for x in el.iter() if _local(x.tag) == name]


def _text(el, name):
    for x in el:
        if _local(x.tag) == name:
            return (x.text or "").strip()
    return ""


# ------------------------------------------------------------------ 1. registre OMM
def parse_sources(doc):
    """[{id, pays, feeds: [url…]}] des services en service, officiels ou enregistrés."""
    out = []
    for row in (doc or {}).get("sources") or []:
        s = row.get("source") or row
        if str(s.get("capAlertFeedStatus") or "").lower() not in ("operating", ""):
            continue
        feeds = [u.strip() for u in str(s.get("capAlertFeed") or "").split(",") if u.strip().startswith("http")]
        if feeds:
            out.append({"id": s.get("sourceId") or feeds[0], "pays": (s.get("authorityCountry") or "").upper()[:2],
                        "feeds": feeds})
    return out


def sources(state, now, cfg, log):
    cached = state.get("sources") or []
    at = _ts(state.get("sources_at"))
    if cached and at and now.timestamp() - at < float(cfg["sources_days"]) * 86400:
        return cached
    try:
        got = parse_sources(http.get_json(SOURCES_URL, retries=1, timeout=30))
    except Exception as exc:
        log(f"  Vigilances CAP monde : registre OMM indisponible ({type(exc).__name__})")
        return cached
    if got:
        state["sources"], state["sources_at"] = got, now.isoformat()
    return got or cached


# ------------------------------------------------------------------ 2. flux et alertes
def feed_links(text):
    """Liens des alertes d'un flux RSS ou Atom (ou l'alerte elle-même si le flux est une alerte CAP)."""
    root = _xml(text)
    if root is None:
        return []
    if _local(root.tag) == "alert":
        return [None]
    links = []
    for it in [x for x in root.iter() if _local(x.tag) in ("item", "entry")]:
        link = None
        for x in it:
            n = _local(x.tag)
            if n == "link":
                href = x.get("href") or (x.text or "").strip()
                if href and (not link or "cap" in (x.get("type") or "") or href.endswith(".xml")):
                    link = href
        if link:
            links.append(link)
    return links


def _polygon(text, max_v):
    pts = []
    for pair in str(text or "").split():
        try:
            la, lo = pair.split(",")[:2]
            pts.append((round(float(la), 3), round(float(lo), 3)))
        except ValueError:
            continue
    if len(pts) > max_v:
        step = math.ceil(len(pts) / max_v)
        pts = pts[::step]
    return pts if len(pts) >= 3 else None


def _circle(text):
    try:
        c, r = str(text).split()
        la, lo = c.split(",")
        return [round(float(la), 3), round(float(lo), 3), float(r)]
    except ValueError:
        return None


def parse_cap(text, max_v=120):
    """Alerte CAP → {id, ref, type, var, niveau, debut, fin, zones, polygones, cercles, emetteur, titre} ou None."""
    root = _xml(text)
    if root is None or _local(root.tag) != "alert":
        return None
    ident = _text(root, "identifier")
    msg = _text(root, "msgType").lower()
    refs = _text(root, "references")
    infos = [x for x in root if _local(x.tag) == "info"]
    if not infos:
        return {"id": ident, "type": msg, "ref": refs} if msg == "cancel" else None
    info = next((i for i in infos if _text(i, "language").lower().startswith("en")), infos[0])
    ev = " ".join(_text(i, "event") for i in infos)
    var = event_var(ev) or event_var(" ".join(_text(i, "headline") for i in infos))
    sev = SEVERITY.get(_text(info, "severity").lower())
    start = _ts(_text(info, "onset") or _text(info, "effective") or _text(root, "sent"))
    end = _ts(_text(info, "expires"))
    polys, circles, names, owner, c_owner = [], [], [], [], []   # owner : rang du nom de zone de chaque polygone (v0.201)
    for area in _find(info, "area"):
        names.append(_text(area, "areaDesc"))
        for p in _find(area, "polygon"):
            g = _polygon(p.text, max_v)
            if g:
                polys.append(g)
                owner.append(len(names) - 1)
        for c in _find(area, "circle"):
            g = _circle(c.text)
            if g:
                circles.append(g)
                c_owner.append(len(names) - 1)
    box = _bbox(polys, circles)
    return {"id": ident, "type": msg, "ref": refs, "var": var, "niveau": sev, "debut": start, "fin": end, "bbox": box,
            "zones": [n for n in names if n][:40], "noms": [names[i] for i in owner + c_owner], "polygones": polys, "cercles": circles,
            "emetteur": _text(info, "senderName") or _text(root, "sender"), "titre": _text(info, "headline") or _text(info, "event")}


def _bbox(polys, circles):
    """[lat min, lon min, lat max, lon max] des géométries (cercles : rayon converti en degrés, large), ou None."""
    la = [y for g in polys for y, _ in g] + [c[0] + s * c[2] / 111 for c in circles for s in (-1, 1)]
    lo = [x for g in polys for _, x in g] + [c[1] + s * c[2] / (111 * max(0.1, math.cos(math.radians(c[0]))))
                                             for c in circles for s in (-1, 1)]
    return [min(la), min(lo), max(la), max(lo)] if la else None


def _cancelled(refs):
    """Identifiants visés par <references> (« sender,identifiant,date » séparés par des espaces)."""
    return {r.split(",")[1] for r in str(refs or "").split() if r.count(",") >= 2}


def run(state, now, settings, log):
    """Met à jour `state` (mémoire) ; renvoie la liste des alertes actives. Jamais d'exception."""
    try:
        cfg = {**DEFAULTS, **((settings or {}).get("cap_monde") or {})}
        if not cfg.get("enabled", True):
            return []
        srcs = sources(state, now, cfg, log)
        feeds = [(s["id"], u) for s in srcs for u in s["feeds"]]
        country = {s["id"]: s.get("pays") or "" for s in srcs}
        polled = state.setdefault("polled", {})
        alerts = state.setdefault("alerts", {})
        seen = state.setdefault("seen", {})
        nows = now.timestamp()
        due = sorted((polled.get(u, 0), sid, u) for sid, u in feeds if nows - polled.get(u, 0) >= float(cfg["refresh_h"]) * 3600)
        budget, n_feeds, n_alerts, fails = time.time() + float(cfg["time_budget_s"]), 0, 0, 0
        for _, sid, url in due[:int(cfg["feeds_per_run"])]:
            if time.time() > budget:
                break
            polled[url] = nows
            try:
                text = http.get(url, retries=0, timeout=15).text
            except Exception:
                fails += 1
                continue
            n_feeds += 1
            for link in feed_links(text):
                if n_alerts >= int(cfg["alerts_per_run"]) or time.time() > budget:
                    break
                key = link or url
                if link and key in seen:
                    continue
                try:
                    body = text if link is None else http.get(link, retries=0, timeout=15).text
                except Exception:
                    continue
                seen[key] = nows
                n_alerts += 1
                a = parse_cap(body, int(cfg["max_vertices"]))
                if not a:
                    continue
                for ref in _cancelled(a.get("ref")) if a["type"] in ("cancel", "update") else ():
                    alerts.pop(ref, None)
                if a["type"] == "cancel" or not a.get("var") or a.get("niveau") is None or not a["id"]:
                    continue
                if a["fin"] and a["fin"] < nows:
                    continue
                a["source"], a["pays"] = sid, country.get(sid, "")
                alerts[a["id"]] = a
        # ménage : alertes expirées (ou sans fin depuis plus de 72 h), liens vus depuis plus de 7 jours
        for k in [k for k, a in alerts.items() if (a.get("fin") or (a.get("debut") or 0) + 72 * 3600) < nows]:
            del alerts[k]
        for k in [k for k, t in seen.items() if nows - t > 7 * 86400]:
            del seen[k]
        log(f"  Vigilances CAP monde : {n_feeds} flux lus ({fails} en échec) sur {len(feeds)}, {n_alerts} alerte(s) "
            f"téléchargée(s), {len(alerts)} active(s)")
        return list(alerts.values())
    except Exception as exc:
        log(f"  Vigilances CAP monde : sautées ({type(exc).__name__})")
        return list((state.get("alerts") or {}).values())


# ------------------------------------------------------------------ 3. alerte ↔ point
def _in_poly(lat, lon, poly):
    inside, j = False, len(poly) - 1
    for i in range(len(poly)):
        yi, xi = poly[i]
        yj, xj = poly[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi:
            inside = not inside
        j = i
    return inside


def _km(a, b, c, d):
    r = math.pi / 180
    x = math.sin((c - a) * r / 2) ** 2 + math.cos(a * r) * math.cos(c * r) * math.sin((d - b) * r / 2) ** 2
    return 12742 * math.asin(min(1, math.sqrt(x)))


def touches(a, p):
    lat, lon = float(p["lat"]), float(p["lon"])
    box = a.get("bbox")
    if box and not (box[0] <= lat <= box[2] and box[1] <= lon <= box[3]):
        return False
    if any(_in_poly(lat, lon, g) for g in a.get("polygones") or []):
        return True
    if any(_km(lat, lon, c[0], c[1]) <= c[2] for c in a.get("cercles") or []):
        return True
    if a.get("polygones") or a.get("cercles"):
        return False
    if a.get("pays") and p.get("pays") and a["pays"] != p["pays"]:
        return False
    name = _norm(re.sub(r"\s*\([A-Z]{3}\)$", "", p.get("nom") or ""))
    return bool(name) and len(name) >= 4 and any(re.search(rf"\b{re.escape(name)}\b", _norm(z)) for z in a.get("zones") or [])


def series(alerts, points, times):
    """{id_point: {variable: [niveau 0 à 3 par heure]}} pour les points touchés."""
    out = {}
    for a in alerts:
        t0, t1 = a.get("debut") or 0, a.get("fin") or (a.get("debut") or 0) + 36 * 3600
        for p in points:
            if not touches(a, p):
                continue
            row = out.setdefault(p["id"], {}).setdefault(a["var"], [0] * len(times))
            for i, t in enumerate(times):
                if t0 <= t <= t1:
                    row[i] = max(row[i], int(a["niveau"]))
    return out


def load_state(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_state(path, state):
    Path(path).write_text(json.dumps(state, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

