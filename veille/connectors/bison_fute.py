"""Bison Futé (France, ministère chargé des Transports) – événements graves sur le réseau routier national (Lot 2, v0.31).

Source : flux DATEX II ouvert des directions interdépartementales des routes (DIR), réseau routier national :
https://tipi.bison-fute.gouv.fr/bison-fute-ouvert/publicationsDIR/Evenementiel-DIR/grt/RRN/content.xml (≈ 2 Mo,
sans clé, Licence Ouverte). Un flux de données publié pour la réutilisation : robots.txt ne s'applique pas.

Le flux contient des centaines de situations, surtout des restrictions durables (arrêtés, chantiers, cols fermés pour
l'hiver). Ne sont gardés que les faits récents et graves, utiles à un voyageur ou à un site :
- situation de gravité « high » ou « highest » ;
- ou fermeture de route (roadClosed, carriagewayClosures) sur une autoroute ou une nationale ;
- commencée depuis moins de max_age_hours (48 h par défaut) ; travaux et chantiers programmés exclus.
Sorties : une fiche « infrastructure » par situation, au point de l'événement, gravité 2 (3 pour « highest »).
v0.184 : une situation contient plusieurs enregistrements (l'accident, la coupure de chaque sens, la voie neutralisée…). Chacun
faisait une fiche : l'accident de la RN 59 à Saint-Dié (22/12/2026) en a donné huit. Ils sont réunis en une seule.
"""
import re
import xml.etree.ElementTree as ET
from datetime import timedelta

from .. import http
from ..model import make_event, parse_iso, to_iso

KIND = "events"
URL = "https://tipi.bison-fute.gouv.fr/bison-fute-ouvert/publicationsDIR/Evenementiel-DIR/grt/RRN/content.xml"
PAGE = "https://www.bison-fute.gouv.fr/"
XSI = "{http://www.w3.org/2001/XMLSchema-instance}type"
PLANNED = {"MaintenanceWorks", "ConstructionWorks", "RoadworksMaintenanceWorks"}
TYPES_FR = {"Accident": "accident", "VehicleObstruction": "véhicule en panne ou en travers",
            "AnimalPresenceObstruction": "animaux sur la chaussée", "GeneralObstruction": "obstacle sur la chaussée",
            "EnvironmentalObstruction": "obstacle naturel (éboulement, inondation…)",
            "WeatherRelatedRoadConditions": "conditions météo dangereuses", "PoorEnvironmentConditions": "visibilité ou météo dégradée",
            "RoadOrCarriagewayOrLaneManagement": "fermeture ou restriction", "AbnormalTraffic": "trafic perturbé",
            "PublicEvent": "manifestation sur la route", "Activity": "activité sur la route",
            "DisturbanceActivity": "action perturbant la circulation (manifestation, barrage…)",
            "NetworkManagement": "mesure de gestion du trafic", "ReroutingManagement": "déviation",
            "InfrastructureDamageObstruction": "dégâts sur l'infrastructure", "EquipmentOrSystemFault": "panne d'équipement"}
CLOSED = {"roadClosed", "carriagewayClosures", "closedPermanentlyForTheWinter"}
MAJOR_ROAD = re.compile(r"^(?:A|N|RN)\s?0*\d", re.I)


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _find(el, name):
    return next((x for x in el.iter() if _local(x.tag) == name), None)


def _text(el, name):
    x = _find(el, name)
    return (x.text or "").strip() if x is not None and x.text else ""


def _comments(rec):
    """Commentaires publics : (description, localisation)."""
    desc = loc = ""
    for c in (x for x in rec.iter() if _local(x.tag) == "generalPublicComment"):
        value = _text(c, "value")
        kind = _text(c, "commentType")
        if kind == "locationDescriptor" and not loc:
            loc = value
        elif not desc:
            desc = value
    return desc, loc


def situation_id(rec_id, sit_id=None):
    """Situation d'un enregistrement : « 261222-002230-108 » → « 261222-002230 » ; sinon l'identifiant du flux."""
    m = re.match(r"(\d{6}-\d+)-\d+$", rec_id or "")
    return m[1] if m else sit_id or rec_id or ""


def parse(xml_text, now, max_age_hours=48):
    """Situations retenues : [{id, type, severity, start, lat, lon, road, desc, loc}]."""
    root = ET.fromstring(xml_text)
    out = []
    oldest = now - timedelta(hours=max_age_hours)
    for sit in (x for x in root.iter() if _local(x.tag) == "situation"):
        severity = _text(sit, "overallSeverity")
        for rec in (x for x in sit if _local(x.tag) == "situationRecord"):
            kind = (rec.get(XSI) or "").split(":")[-1]
            if kind in PLANNED:
                continue
            start = parse_iso(_text(rec, "overallStartTime") or _text(rec, "situationRecordCreationTime"))
            if not start or start < oldest or start > now + timedelta(hours=1):
                continue
            road = _text(rec, "roadNumber") or _text(rec, "linkName")
            closed = _text(rec, "roadOrCarriagewayOrLaneManagementType") in CLOSED
            if severity not in ("high", "highest") and not (closed and MAJOR_ROAD.match(road or "")):
                continue
            try:
                lat, lon = float(_text(rec, "latitude")), float(_text(rec, "longitude"))
            except ValueError:
                continue
            desc, loc = _comments(rec)
            out.append({"id": rec.get("id") or "", "sit": situation_id(rec.get("id"), sit.get("id")), "type": kind, "severity": severity, "start": start, "lat": lat,
                        "lon": lon, "road": road, "closed": closed, "desc": desc, "loc": loc})
    return out


# cause affichée : la première présente dans la situation
CAUSES = ["Accident", "InfrastructureDamageObstruction", "EnvironmentalObstruction", "DisturbanceActivity", "PublicEvent", "WeatherRelatedRoadConditions",
          "PoorEnvironmentConditions", "GeneralObstruction", "AnimalPresenceObstruction", "VehicleObstruction", "EquipmentOrSystemFault", "AbnormalTraffic",
          "RoadOrCarriagewayOrLaneManagement", "ReroutingManagement", "NetworkManagement", "Activity"]
TYPES_EN = {"Accident": "accident", "VehicleObstruction": "broken-down or jackknifed vehicle", "AnimalPresenceObstruction": "animals on the road",
            "GeneralObstruction": "obstacle on the road", "EnvironmentalObstruction": "natural obstacle (landslide, flood…)",
            "WeatherRelatedRoadConditions": "dangerous weather conditions", "PoorEnvironmentConditions": "poor visibility or weather",
            "RoadOrCarriagewayOrLaneManagement": "closure or restriction", "AbnormalTraffic": "disrupted traffic", "PublicEvent": "public event on the road",
            "Activity": "activity on the road", "DisturbanceActivity": "action disrupting traffic (protest, blockade…)", "NetworkManagement": "traffic management measure",
            "ReroutingManagement": "diversion", "InfrastructureDamageObstruction": "damage to the infrastructure", "EquipmentOrSystemFault": "equipment failure"}
TOWN = re.compile(r"(?:du |de la |de l'|d'|des |de )((?:Le |La |Les |L')?[A-ZÉÈÎÔ][^,)]{2,40}?)\s*(?:,|\)|$)")
JUNK = re.compile(r"\s*(?:La mesure est obligatoire|GE_DIR\w*/[^\n]*)\.?", re.I)


def road_name(road):
    """« N0059 » → « RN 59 », « A0621 » → « A621 »."""
    m = re.match(r"^(A|N|RN)\s?0*(\d+)(.*)$", road or "", re.I)
    return road or "" if not m else ("A" if m[1].upper() == "A" else "RN ") + m[2] + m[3]


def town(items):
    """Commune la plus citée dans les localisations (« situé 717 m à l'est de Saint-Dié »)."""
    names = [n.strip() for it in items for n in TOWN.findall(it["loc"] or "")]
    return max(dict.fromkeys(names), key=names.count) if names else ""


def describe(items):
    """(titre français, titre anglais, lieu) d'une situation."""
    kinds, closed = {it["type"] for it in items}, any(it["closed"] for it in items)
    cause = next((c for c in CAUSES if c in kinds), None)
    road, city = road_name(next((it["road"] for it in items if it["road"]), "")), town(items)
    at = (road or "Route nationale") + (f" près de {city}" if city else ""), (road or "Main road") + (f" near {city}" if city else "")
    if closed:
        real = cause and cause not in ("RoadOrCarriagewayOrLaneManagement", "ReroutingManagement", "NetworkManagement", "AbnormalTraffic")
        what = "route fermée" + (f" ({TYPES_FR[cause]})" if real else ""), "road closed" + (f" ({TYPES_EN[cause]})" if real else "")
    else:
        what = TYPES_FR.get(cause, "événement"), TYPES_EN.get(cause, "incident")
    return f"{at[0]} : {what[0]}", f"{at[1]}: {what[1]}", city or road


def group(items):
    """Enregistrements réunis par situation, dans l'ordre du flux."""
    out = {}
    for it in items:
        out.setdefault(it["sit"], []).append(it)
    return out


def fold(events):
    """Mémoire d'avant la v0.184 : une seule fiche gardée par situation (la plus grave, puis la plus ancienne) ; aucune si la
    fiche réunie existe déjà. events = {id: fiche}."""
    best, drop = {}, set()
    for k, e in events.items():
        sit = situation_id(k.removeprefix("bisonfute-"), "") if e.get("source") == "Bison Futé" else ""
        if not sit or k == f"bisonfute-{sit}":     # autre source, ou fiche déjà réunie
            continue
        if f"bisonfute-{sit}" in events:
            drop.add(k)
            continue
        old = best.get(sit)
        if old and (-old[1]["severity"], old[1]["date"]) <= (-e["severity"], e["date"]):
            drop.add(k)
        else:
            drop |= {old[0]} if old else set()
            best[sit] = (k, e)
    return {k: v for k, v in events.items() if k not in drop}


def fetch(cfg, ctx):
    r = http.get(cfg.get("url", URL), timeout=60)
    out = []
    for sit, items in group(parse(r.content, ctx.now, float(cfg.get("max_age_hours", 48)))).items():
        main = min(items, key=lambda it: (it["severity"] != "highest", CAUSES.index(it["type"]) if it["type"] in CAUSES else 99, it["start"]))
        title, title_en, place = describe(items)
        descs = list(dict.fromkeys(d for it in items if (d := " ".join(JUNK.sub("", it["desc"] or "").split()))))
        ev = make_event(
            id=f"bisonfute-{sit}", source="Bison Futé", category="infrastructure",
            severity=3 if any(it["severity"] == "highest" for it in items) else 2, title=title,
            summary=(" · ".join(descs)[:420] or f"Événement signalé par Bison Futé sur {main['road'] or 'le réseau national'}.")
                    + " Source : Bison Futé (DIR).",
            date=to_iso(min(it["start"] for it in items)), lat=main["lat"], lon=main["lon"], url=PAGE, source_url=PAGE,
            place=place[:120], precision="exact", country="FR", tags=["official"])
        ev["title_en"] = title_en
        ev["merged"] = [f"bisonfute-{it['id']}" for it in items if it["id"] and it["id"] != sit]   # fiches d'avant : déjà alertées
        out.append(ev)
    ctx.log(f"  Bison Futé : {len(out)} événement(s) récent(s) et grave(s) sur le réseau national")
    return out
