"""Vigilances CAP du monde sur la carte (v0.108) : orange et rouge, hors des pays déjà couverts par un connecteur dédié.

Les vigilances officielles au format CAP de plus de 100 services nationaux (registre de l'OMM, voir veille/cap_monde.py)
étaient lues pour les chaînes de risque seulement. Ce connecteur les montre aussi sur la carte, comme Meteoalarm le fait
pour l'Europe : une fiche par service, phénomène et niveau, placée au centre de ses zones (polygones ou cercles), sinon au
centre du pays. C'est le « connecteur générique CAP vers la carte » demandé pour l'Amérique latine (SMN argentin,
CONAGUA, SENAMHI, DMC…) et l'Afrique, l'Asie, l'Océanie : un seul connecteur, mondial (axe D).

Aucun téléchargement ici : on relit la mémoire `data/cap_monde.json` tenue par la collecte précédente (retard d'un
passage au plus). Pays exclus par défaut : ceux de Meteoalarm (Europe), les États-Unis (NWS) et le Brésil (INMET), déjà
publiés par leurs connecteurs. Vigilances, pas incidents : la source porte « CAP », qui les écarte des preuves des
chaînes (veille/foresight_verif.py). Attribution : le service émetteur (champ `sender` de l'alerte). Rien de personnel.
"""
import hashlib
import json
from datetime import datetime, timezone

from ..model import make_event, to_iso
from . import meteoalarm

KIND = "events"
SOURCE = "Vigilances CAP (OMM)"
CATEGORY = {"vigilance_cyclone": ("cyclone", "cyclone"), "vigilance_feux": ("wildfire", "feux de forêt"),
            "vigilance_neige_verglas": ("storm", "neige / verglas"), "vigilance_orages": ("storm", "orages"),
            "vigilance_pluie_crue": ("flood", "pluie / crues"), "vigilance_canicule": ("extreme_temp", "chaleur"),
            "vigilance_froid": ("extreme_temp", "grand froid"), "vigilance_vent": ("storm", "vent")}
LEVEL = {2: (3, "orange"), 3: (4, "rouge")}           # niveau CAP (Severe, Extreme) → gravité Angor, couleur
DEFAULT_EXCLUDE = sorted(set(meteoalarm.FEEDS) | {"US", "BR"})


def _path():
    from ..chains import DATA
    return DATA / "cap_monde.json"


def _centre(a):
    box = a.get("bbox")
    if box and (box[2] - box[0]) < 25 and (box[3] - box[1]) < 40:   # une zone, pas la moitié d'un continent
        return round((box[0] + box[2]) / 2, 3), round((box[1] + box[3]) / 2, 3), "region"
    return None


def events_from(alerts, ctx, cfg):
    exclude = {c.upper() for c in (cfg.get("exclude") if cfg.get("exclude") is not None else DEFAULT_EXCLUDE)}
    nows = ctx.now.timestamp()
    groups = {}
    for a in alerts:
        iso = (a.get("pays") or "").upper()
        if a.get("niveau") not in LEVEL or a.get("var") not in CATEGORY or not iso or iso in exclude:
            continue
        if (a.get("fin") or nows + 1) < nows:
            continue
        key = (a.get("source") or iso, a["var"], a["niveau"])
        g = groups.setdefault(key, {"iso": iso, "alerts": []})
        g["alerts"].append(a)
    out = []
    for (src, var, lvl), g in groups.items():
        iso, al = g["iso"], g["alerts"]
        cat, label = CATEGORY[var]
        sev, colour = LEVEL[lvl]
        zones = sorted({z for a in al for z in a.get("zones") or [] if z})
        pts = [c for c in (_centre(a) for a in al) if c]
        if pts:
            lat, lon = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
            prec = "region"
        else:
            pt = ctx.countries.label_point(iso)
            if not pt:
                continue
            lat, lon, prec = pt[0], pt[1], "country"
        start = min((a.get("debut") or nows) for a in al)
        end = max((a.get("fin") or 0) for a in al) or None
        name = ctx.countries.name(iso, "fr")
        sender = next((a.get("emetteur") for a in al if a.get("emetteur")), "") or src
        head = next((a.get("titre") for a in al if a.get("titre")), "")
        n = len(zones)
        areas = ", ".join(zones[:12]) + (f" (+{n - 12})" if n > 12 else "")
        until = f" jusqu'au {datetime.fromtimestamp(end, timezone.utc):%d/%m %H:%M} UTC" if end else ""
        uid = hashlib.sha1(f"{src}{var}{lvl}{datetime.fromtimestamp(start, timezone.utc):%Y%m%d}".encode()).hexdigest()[:10]
        ev = make_event(
            id=f"capmonde-{iso}-{uid}", source=SOURCE, category=cat, severity=sev,
            title=f"Vigilance {colour} {label} – {name}" + (f" ({n} zone{'s' if n > 1 else ''})" if n else ""),
            summary=(f"{head}{until}." if head else f"Vigilance {colour}{until}.") + (f" Zones : {areas}." if areas else "")
            + f" Source : {sender}.",
            date=to_iso(datetime.fromtimestamp(start, timezone.utc)), start=to_iso(datetime.fromtimestamp(start, timezone.utc)),
            lat=lat, lon=lon, url="https://severeweather.wmo.int", source_url="https://severeweather.wmo.int",
            place=(areas or name)[:160], precision=prec, country=iso)
        ev["areas"] = zones
        ev["end"] = to_iso(datetime.fromtimestamp(end, timezone.utc)) if end else None
        ev["tags"] = list(ev.get("tags") or []) + ["vigilance"]
        out.append(ev)
    return out


def fetch(cfg, ctx):
    p = _path()
    if not p.exists():
        ctx.log("  Vigilances CAP (carte) : mémoire des vigilances pas encore écrite (première collecte des chaînes)")
        return []
    try:
        state = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"mémoire des vigilances illisible ({type(exc).__name__})") from exc
    alerts = list((state.get("alerts") or {}).values())
    out = events_from(alerts, ctx, cfg)
    countries = sorted({e["country"] for e in out})
    ctx.log(f"  Vigilances CAP (carte) : {len(out)} vigilance(s) orange/rouge dans {len(countries)} pays "
            f"({', '.join(countries[:15])}{'…' if len(countries) > 15 else ''}), sur {len(alerts)} alerte(s) en mémoire")
    return out
