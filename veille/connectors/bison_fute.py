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
            out.append({"id": rec.get("id") or "", "type": kind, "severity": severity, "start": start, "lat": lat,
                        "lon": lon, "road": road, "closed": closed, "desc": desc, "loc": loc})
    return out


def fetch(cfg, ctx):
    r = http.get(cfg.get("url", URL), timeout=60)
    items = parse(r.content, ctx.now, float(cfg.get("max_age_hours", 48)))
    out = []
    for it in items:
        what = "route fermée" if it["closed"] else TYPES_FR.get(it["type"], "événement")
        where = f" ({it['loc'][:90]})" if it["loc"] else ""
        out.append(make_event(
            id=f"bisonfute-{it['id']}", source="Bison Futé", category="infrastructure",
            severity=3 if it["severity"] == "highest" else 2,
            title=f"{it['road'] or 'Route nationale'} : {what}{where}",
            summary=(it["desc"][:300] or f"Événement signalé par Bison Futé sur {it['road'] or 'le réseau national'}.")
                    + " Source : Bison Futé (DIR).",
            date=to_iso(it["start"]), lat=it["lat"], lon=it["lon"], url=PAGE, source_url=PAGE,
            place=(it["loc"] or it["road"])[:120], precision="exact", country="FR", tags=["official"]))
    ctx.log(f"  Bison Futé : {len(out)} événement(s) récent(s) et grave(s) sur le réseau national")
    return out
