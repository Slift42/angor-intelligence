"""Meteoalarm (EUMETNET) – vigilances météo officielles orange et rouge de ~38 pays européens.

Chaque service météo national (Météo-France, DWD, AEMET, Met Office…) publie ses vigilances au format CAP,
agrégées par Meteoalarm : https://feeds.meteoalarm.org/api/v1/warnings/feeds-<pays>
Réutilisation : attribuer « Meteoalarm / EUMETNET » et le service national (voir meteoalarm.org, conditions).
Une fiche par pays, type de phénomène et niveau (ex. « Vigilance orange – Vent – France, 12 zones »),
placée au centre des zones touchées quand on sait les situer et qu'elles se tiennent (précision « région »), sinon au
centre du pays (précision « pays », v0.172) ; la liste des zones figure dans la fiche.
Les vigilances jaunes sont ignorées (trop nombreuses, faible enjeu sûreté).
"""
import hashlib
import json
import re
import time
from functools import lru_cache
from pathlib import Path

from .. import admin1, http
from ..geo import haversine_km
from ..model import make_event, parse_iso, to_iso

KIND = "events"
URL = "https://feeds.meteoalarm.org/api/v1/warnings/feeds-{slug}"
FEEDS = {
    "AT": "austria", "BE": "belgium", "BA": "bosnia-herzegovina", "BG": "bulgaria", "HR": "croatia", "CY": "cyprus",
    "CZ": "czechia", "DK": "denmark", "EE": "estonia", "FI": "finland", "FR": "france", "DE": "germany",
    "GR": "greece", "HU": "hungary", "IS": "iceland", "IE": "ireland", "IL": "israel", "IT": "italy", "LV": "latvia",
    "LT": "lithuania", "LU": "luxembourg", "MT": "malta", "MD": "moldova", "ME": "montenegro", "NL": "netherlands",
    "MK": "republic-of-north-macedonia", "NO": "norway", "PL": "poland", "PT": "portugal", "RO": "romania",
    "RS": "serbia", "SK": "slovakia", "SI": "slovenia", "ES": "spain", "SE": "sweden", "CH": "switzerland",
    "UA": "ukraine", "GB": "united-kingdom",
}
LEVELS = {"orange": 3, "red": 4}
LEVEL_FR = {3: "orange", 4: "rouge"}
TYPES = {"1": ("Vent", "storm"), "2": ("Neige / verglas", "storm"), "3": ("Orages", "storm"),
         "4": ("Brouillard", "other"), "5": ("Chaleur", "extreme_temp"), "6": ("Grand froid", "extreme_temp"),
         "7": ("Vagues-submersion", "flood"), "8": ("Feux de forêt", "wildfire"), "9": ("Avalanches", "landslide"),
         "10": ("Pluie", "flood"), "12": ("Crues", "flood"), "13": ("Pluie-inondation", "flood")}


# v0.28 : zones uniquement maritimes (« Northern Baltic Sea », « Sea - North ») : sans objet pour un site ou un voyageur
MARINE_AREA = re.compile(r"\b(?:sea|seas|mer|baltic|gulf of|golfe|offshore|marine|kattegat|skagerrak|bothnian|seegebiet|"
                         r"zee|meri|hav|open water|haute mer|large)\b", re.I)


def marine_only(areas):
    return bool(areas) and all(MARINE_AREA.search(a or "") for a in areas)


DEP_KM = 45             # rayon moyen d'un département (≈ 5 700 km²)
ZONE_SPREAD_KM = 200   # au-delà, les zones sont trop dispersées pour qu'un centre ait un sens
POINTS_FR = Path(__file__).resolve().parents[2] / "config" / "foresight" / "chains" / "points_fr.json"


@lru_cache(maxsize=1)
def _departements():
    """Centre de chaque département français (moyenne de ses points de veille) : la vigilance de Météo-France est par département."""
    dep = {}
    for p in json.loads(POINTS_FR.read_text(encoding="utf-8"))["points"]:
        dep.setdefault(admin1._norm(p["dep_nom"]), []).append((p["lat"], p["lon"]))
    return {k: (sum(a for a, _ in v) / len(v), sum(b for _, b in v) / len(v)) for k, v in dep.items()}


def locate(areas, iso, countries):
    """v0.172 : (lat, lon) au centre des zones touchées, ou None si on ne sait pas les situer ou si elles sont dispersées.

    v0.201 : renvoie aussi le rayon (km) du cercle qui contient ces zones, chacune comptée comme un département moyen.
    Avant, toute vigilance était posée au centre du pays avec la précision « région » : une vigilance du Var se trouvait
    dans le Cher. Les régions des autres pays ne sont lues que si elles sont déjà en mémoire (aucun téléchargement ici)."""
    pts = []
    cached = (admin1.DIR / f"{iso}.json").exists()
    for a in areas:
        p = _departements().get(admin1._norm(a)) if iso == "FR" else None
        if p is None and cached:
            r = admin1.find(a, iso, countries)
            p = (r["lat"], r["lon"]) if r else None
        if p:
            pts.append(p)
    if not pts or len(pts) * 2 < len(areas):
        return None
    c = (round(sum(p[0] for p in pts) / len(pts), 3), round(sum(p[1] for p in pts) / len(pts), 3))
    far = max(haversine_km(c[0], c[1], p[0], p[1]) for p in pts)
    return (*c, round(far + (DEP_KM if iso == "FR" else 60))) if far <= ZONE_SPREAD_KM else None


def _param(info, name):
    for p in info.get("parameter") or []:
        if (p.get("valueName") or "").lower() == name:
            return p.get("value") or ""
    return ""


def _info(alert):
    infos = alert.get("info") or []
    return next((i for i in infos if str(i.get("language", "")).lower().startswith("en")), infos[0] if infos else {})


def parse(data, iso, now):
    """Regroupe les vigilances orange/rouge actives d'un pays : {(type, niveau): {...}}."""
    groups = {}
    for w in data.get("warnings") or []:
        alert = w.get("alert") or {}
        if (alert.get("msgType") or "Alert") == "Cancel":
            continue
        info = _info(alert)
        lvl_raw = _param(info, "awareness_level")  # ex. « 3; orange; Severe »
        color = next((c for c in LEVELS if c in lvl_raw.lower()), None)
        if not color:
            continue
        expires = parse_iso(info.get("expires"))
        if expires and expires < now:
            continue
        typ = (_param(info, "awareness_type").split(";")[0] or "").strip()
        label, cat = TYPES.get(typ, (info.get("event") or "Météo", "storm"))
        g = groups.setdefault((typ, LEVELS[color]), {"label": label, "category": cat, "areas": [], "sent": None,
                                                     "onset": None, "expires": None, "web": info.get("web"),
                                                     "event": info.get("event") or label, "sender": info.get("senderName")})
        for a in info.get("area") or []:
            name = a.get("areaDesc")
            if name and name not in g["areas"]:
                g["areas"].append(name)
        sent = parse_iso(alert.get("sent") or info.get("effective"))
        onset = parse_iso(info.get("onset") or info.get("effective"))
        if sent and (not g["sent"] or sent > g["sent"]):
            g["sent"] = sent
        if onset and (not g["onset"] or onset < g["onset"]):
            g["onset"] = onset
        if expires and (not g["expires"] or expires > g["expires"]):
            g["expires"] = expires
    return groups


def fetch(cfg, ctx):
    wanted = cfg.get("countries") or list(FEEDS)
    budget = time.time() + float(cfg.get("time_budget_s", 45))
    out, done, fails = [], 0, 0
    for iso in wanted:
        if time.time() > budget or (fails >= 4 and not done):
            break
        slug = FEEDS.get(iso)
        pt = ctx.countries.label_point(iso)
        if not slug or not pt:
            continue
        try:
            data = http.get_json(URL.format(slug=slug), retries=0, timeout=20)
        except Exception as exc:
            fails += 1
            ctx.log(f"  Meteoalarm {iso} : {type(exc).__name__}")
            continue
        done += 1
        for (typ, sev), g in parse(data, iso, ctx.now).items():
            if not g["sent"] or marine_only(g["areas"]):
                continue
            if typ == "4" and sev < 4:
                continue   # brouillard orange : gêne passagère, pas un incident (v0.28)
            n = len(g["areas"])
            areas = ", ".join(g["areas"][:12]) + (f" (+{n - 12})" if n > 12 else "")
            name = ctx.countries.name(iso, "fr")
            until = f" jusqu'au {g['expires']:%d/%m %H:%M} UTC" if g["expires"] else ""
            spot = locate(g["areas"], iso, ctx.countries)
            lat, lon = (spot or pt)[:2]
            uid = hashlib.sha1(f"{iso}{typ}{sev}{g['onset']:%Y%m%d}".encode()).hexdigest()[:10] if g["onset"] else typ
            ev = make_event(
                id=f"meteoalarm-{iso}-{uid}", source="Meteoalarm", category=g["category"], severity=sev,
                title=f"Vigilance {LEVEL_FR[sev]} {g['label'].lower()} – {name} ({n} zone{'s' if n > 1 else ''})",
                summary=f"{g['event']}{until}. Zones : {areas}." + (f" Source : {g['sender']}." if g["sender"] else ""),
                date=to_iso(g["sent"]), start=to_iso(g["onset"] or g["sent"]), lat=lat, lon=lon,
                url=g["web"] or "https://meteoalarm.org", source_url="https://meteoalarm.org",
                place=areas[:160], precision="region" if spot else "country", country=iso,
            )
            # v0.33 (chaînes de risque) : liste complète des zones et fin de validité, lues par veille/chains.py
            ev["areas"] = g["areas"]
            if spot:
                ev["zone"] = {"km": spot[2], "by": (g["sender"] or "Meteoalarm")[:80]}
            ev["end"] = to_iso(g["expires"]) if g["expires"] else None
            out.append(ev)
    if not done:
        raise RuntimeError("aucun flux Meteoalarm joignable")
    ctx.log(f"  Meteoalarm : {done} pays lus, {len(out)} vigilance(s) orange/rouge")
    return out
