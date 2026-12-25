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

from .. import portee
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


MAX_CARDS = 30   # fiches au plus par service, phénomène et niveau (les plus grandes zones d'abord)


def _shapes(al):
    """v0.201 : zones dessinées des alertes, une par une : [(contour, nom, alerte)]. Le nom suit son polygone (`noms`) ; pour une
    alerte mise en mémoire avant la v0.201, il n'est repris que si l'alerte n'a qu'une zone."""
    out = []
    for a in al:
        rings = list(a.get("polygones") or []) + [portee.circle_ring(c[0], c[1], c[2]) for c in a.get("cercles") or [] if c[2] > 0]
        zones, names = a.get("zones") or [], a.get("noms") or []
        for i, r in enumerate(rings):
            if len(r) >= 3:
                out.append((r, names[i] if i < len(names) else zones[0] if len(zones) == 1 else "", a))
    return out


def _parts(al):
    """Vigilance découpée en zones qui se tiennent : [(zone dessinée ou None, noms, alertes)].

    Avant la v0.201, une vigilance pour le Labrador, le Nunavik et le sud de l'Ontario était UNE fiche posée à la moyenne des
    trois, au milieu du Québec, où il n'y avait rien. Les alertes sans géométrie restent ensemble, au pays près."""
    shapes, out = _shapes(al), []
    boxes = [[min(y for y, _ in r), min(x for _, x in r), max(y for y, _ in r), max(x for _, x in r)] for r, _, _ in shapes]
    for g in portee.clusters(boxes):
        mine = list({id(shapes[i][2]): shapes[i][2] for i in g}.values())
        names = sorted({shapes[i][1] for i in g if shapes[i][1]}) or sorted({z for a in mine for z in a.get("zones") or [] if z})
        ys, xs = [v for i in g for v in boxes[i][::2]], [v for i in g for v in boxes[i][1::2]]
        wide = max(ys) - min(ys) >= 25 or max(xs) - min(xs) >= 40   # la moitié d'un continent : au pays près, pas de contour
        out.append((None if wide else portee.zone_of([shapes[i][0] for i in g]), names, mine))
    bare = [a for a in al if not a.get("polygones") and not a.get("cercles")]
    if bare:
        out.append((None, sorted({z for a in bare for z in a.get("zones") or [] if z}), bare))
    return out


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
    out, parts = [], []
    for key, g in groups.items():
        cut = _parts(g["alerts"])
        if len(cut) > MAX_CARDS:
            ctx.log(f"  Vigilances CAP (carte) : {key[0]} {key[1]}, {len(cut) - MAX_CARDS} petite(s) zone(s) non affichée(s)")
        parts += [(key, g["iso"], *p) for p in cut[:MAX_CARDS]]
    for (src, var, lvl), iso, zone, zones, al in parts:
        cat, label = CATEGORY[var]
        sev, colour = LEVEL[lvl]
        if zone:
            (lat, lon), prec = zone["centre"], "region"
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
        where = f"{round(lat)},{round(lon)}" if zone else ""   # une fiche par zone, stable d'une collecte à l'autre
        uid = hashlib.sha1(f"{src}{var}{lvl}{datetime.fromtimestamp(start, timezone.utc):%Y%m%d}{where}".encode()).hexdigest()[:10]
        ev = make_event(
            id=f"capmonde-{iso}-{uid}", source=SOURCE, category=cat, severity=sev,
            title=f"Vigilance {colour} {label} – {name}" + (f" ({n} zone{'s' if n > 1 else ''})" if n else ""),
            summary=(f"{head}{until}." if head else f"Vigilance {colour}{until}.") + (f" Zones : {areas}." if areas else "")
            + f" Source : {sender}.",
            date=to_iso(datetime.fromtimestamp(start, timezone.utc)), start=to_iso(datetime.fromtimestamp(start, timezone.utc)),
            lat=lat, lon=lon, url="https://severeweather.wmo.int", source_url="https://severeweather.wmo.int",
            place=(areas or name)[:160], precision=prec, country=iso)
        ev["areas"] = zones
        if zone:
            ev["zone"] = {"km": zone["km"], "p": zone["p"], "by": sender[:80]}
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
