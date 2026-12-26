"""Alertes de la protection civile allemande : système MoWaS du BBK (v0.204), celui de l'application NINA et des sirènes.

https://warnung.bund.de/api31/mowas/mapData.json – interface publique du portail fédéral d'alerte, sans clé ; robots.txt absent
(lu le 26/12/2026). Grands incendies, fumées toxiques, bombes à désamorcer, eau contaminée, pannes du 112, évacuations : ce que les
préfectures et centres de secours décident de dire à la population, avec le contour de la zone.

Conditions de réutilisation non publiées : titre, dates, zone et lien seulement, jamais les consignes recopiées ; à demander au
BBK avant toute vente. Gravité CAP : Extreme → 4, Severe → 3, Moderate → 2 ; Minor (« information ») n'est repris que s'il date de
moins de 3 jours. Fin d'alerte (« Entwarnung », Cancel) : fiche retirée. La météo passe déjà par Meteoalarm.
"""
import re
from datetime import timedelta

from .. import http, portee
from ..model import make_event, parse_iso, to_iso
from .uk_floods import rings_of

KIND = "events"
BASE = "https://warnung.bund.de/api31/"
SOURCE = "BBK MoWaS"
SEV = {"Extreme": 4, "Severe": 3, "Moderate": 2, "Minor": 1}
RULES = [("flood", r"hochwasser|überflut|überschwemm|sturmflut|deich"), ("health", r"trinkwasser|keim|seuche|geflügelpest|legionell|badeverbot"),
         ("attack", r"amok|anschlag|schussw|bedrohungslage|geisel"), ("wildfire", r"waldbrand|flächenbrand|moorbrand"),
         ("infrastructure", r"brand|feuer|rauch|explosion|gefahrstoff|chemi|gasaustritt|gasleck|bombe|kampfmittel|entschärf|strom|notruf|112|ausfall|sperr|evaku|havarie")]
LAND = {"BW": "Bade-Wurtemberg", "BY": "Bavière", "BE": "Berlin", "BB": "Brandebourg", "HB": "Brême", "HH": "Hambourg", "HE": "Hesse", "MV": "Mecklembourg-Poméranie-Occidentale",
        "NI": "Basse-Saxe", "NW": "Rhénanie-du-Nord-Westphalie", "RP": "Rhénanie-Palatinat", "SL": "Sarre", "SN": "Saxe", "ST": "Saxe-Anhalt", "SH": "Schleswig-Holstein", "TH": "Thuringe"}
DONE = re.compile(r"entwarn|aufgehoben|aufhebung|beendet|probewarnung|warntag|übung", re.I)


def category(title):
    t = title.lower()
    return next((c for c, pat in RULES if re.search(pat, t)), None)


def to_event(w, rings, ctx):
    title = re.sub(r"\s+", " ", str((w.get("i18nTitle") or {}).get("de") or "")).strip()
    sev, when = SEV.get(w.get("severity")), parse_iso(w.get("startDate") or "")
    cat = category(title)
    end = parse_iso(w.get("expiresDate") or "")
    if not title or not cat or not sev or when is None or w.get("type") == "Cancel" or DONE.search(title) or (end and end < ctx.now):
        return None
    age = ctx.now - when
    if age > timedelta(days=3 if sev == 1 else 14):
        return None
    z = portee.zone_of(rings) if rings else None
    if not z:
        return None
    m = re.match(r"mow\.(DE-[A-Z]{2})", w.get("id") or "")
    land = LAND.get(m[1][3:], "") if m else ""
    ev = make_event(
        id=f"de_mowas-{w['id']}", source=SOURCE, category=cat, severity=sev, title=title[:200],
        summary=f"Alerte officielle de la protection civile allemande (MoWaS){f', {land}' if land else ''}, zone de {z['km']} km de rayon au plus.",
        date=to_iso(when), start=to_iso(when), lat=z["centre"][0], lon=z["centre"][1], url="https://warnung.bund.de/meldungen",
        place=land or "Allemagne", precision="city" if z["km"] <= 15 else "region", country="DE")
    ev["lang"] = "de"
    ev["zone"] = {"km": z["km"], "p": z["p"], "by": "BBK"}
    if end:
        ev["end"] = to_iso(end)
    return ev


def fetch(cfg, ctx):
    rows = http.get_json(cfg.get("url") or BASE + "mowas/mapData.json", retries=1, timeout=40, robots=True)
    out, failed = [], 0
    for w in (rows if isinstance(rows, list) else [])[: int(cfg.get("max_items", 60))]:
        if not re.fullmatch(r"[\w.\-]{5,90}", w.get("id") or "") or not category(str((w.get("i18nTitle") or {}).get("de") or "")):
            continue
        try:
            rings = rings_of(http.get_json(f"{BASE}warnings/{w['id']}.geojson", retries=1, timeout=30, robots=True))
        except Exception:
            failed += 1
            continue
        ev = to_event(w, rings, ctx)
        if ev:
            out.append(ev)
    ctx.log(f"  MoWaS : {len(rows) if isinstance(rows, list) else 0} alerte(s) en vigueur en Allemagne, {len(out)} retenue(s)" + (f", {failed} zone(s) en échec" if failed else ""))
    return out
