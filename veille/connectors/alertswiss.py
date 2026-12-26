"""Alertswiss : alertes de la protection de la population en Suisse (v0.207), en français, avec le contour de la zone.

https://www.alert.swiss/content/alertswiss-internet/fr/home/_jcr_content/polyalert.alertswiss_alerts.actual.json – fichier public du
site de l'Office fédéral de la protection de la population (OFPP), sans clé, sans robots.txt (lu le 26/12/2026). Conditions non publiées
pour ce fichier : titre, date, zone et lien ; ni description, ni consignes, ni contacts ; à demander à l'OFPP avant toute vente.
La météo passe par Meteoalarm. Une alerte très ancienne toujours en vigueur (zone interdite de Blatten, mai 2026) n'est pas un fait
nouveau : seules les alertes de moins de 14 jours sont reprises.
"""
import re
from datetime import timedelta

from .. import http, portee
from ..model import make_event, parse_iso, to_iso

KIND = "events"
URL = "https://www.alert.swiss/content/alertswiss-internet/fr/home/_jcr_content/polyalert.alertswiss_alerts.actual.json"
SOURCE = "Alertswiss (OFPP)"
SEV = {"minor": 1, "moderate": 2, "severe": 3, "extreme": 4}
CATS = [("landslide", r"éboulement|glissement|laves torrentielles|avalanche"), ("flood", r"inondation|crue|hautes eaux"), ("wildfire", r"feu de forêt|incendie de forêt"),
        ("health", r"eau potable|épidémie|épizootie|santé"), ("attack", r"attentat|fusillade|menace|explosif"), ("earthquake", r"séisme|tremblement"),
        ("storm", r"tempête|orage|intempéries|neige"), ("infrastructure", r"incendie|fumée|panne|électri|chimi|gaz|trafic|numéro d.urgence|télécom|radioactiv|explosion")]


def parse(data, ctx, days=14):
    out = []
    for a in (data or {}).get("alerts") or []:
        ref = str(a.get("reference") or "").rsplit(",", 1)[-1]      # « expéditeur,identifiant,2026-05-22T16:07:09+02:00 »
        when = parse_iso(ref) if re.match(r"\d{4}-\d\d-\d\dT", ref) else None
        title = ((a.get("title") or {}).get("title") or "").strip()
        sev = SEV.get(str(a.get("severity") or "").lower())
        if not when or not title or not sev or a.get("allClear") or a.get("testAlert") or a.get("technicalTestAlert") or when < ctx.now - timedelta(days=days):
            continue
        words = f"{a.get('event') or ''} {title}".lower()
        cat = next((c for c, pat in CATS if re.search(pat, words)), None)
        rings, names = [], []
        for ar in a.get("areas") or []:
            names.append(((ar.get("description") or {}).get("description") or "").strip())
            for p in ar.get("polygons") or []:
                r = [[float(c[0]), float(c[1])] for c in p.get("coordinates") or [] if len(c) >= 2]
                if len(r) >= 3:
                    rings.append(r)
            for c in ar.get("circles") or []:
                try:
                    rings.append(portee.circle_ring(float(c["centerPosition"][0]), float(c["centerPosition"][1]), float(c["radius"])))
                except (KeyError, IndexError, TypeError, ValueError):
                    continue
        z = portee.zone_of(rings)
        if not cat or not z:
            continue
        who = str(a.get("publisherName") or "").strip()
        ev = make_event(
            id=f"alertswiss-{re.sub(r'[^A-Za-z0-9-]', '', str(a.get('identifier') or ''))}", source=SOURCE, category=cat, severity=sev, title=title[:200],
            summary=f"Alerte officielle Alertswiss{f' ({who})' if who else ''} : {a.get('event') or 'danger'}.", date=to_iso(when), start=to_iso(when),
            lat=z["centre"][0], lon=z["centre"][1], url="https://www.alert.swiss", place="; ".join(n for n in names if n)[:160] or who or "Suisse",
            precision="city" if z["km"] <= 15 else "region", country="CH")
        ev["zone"] = {"km": z["km"], "p": z["p"], "by": "Alertswiss"}
        ev["lang"] = "fr"
        out.append(ev)
    return out


def fetch(cfg, ctx):
    data = http.get_json(cfg.get("url") or URL, retries=1, timeout=40, robots=True)
    out = parse(data, ctx, int(cfg.get("days", 14)))
    ctx.log(f"  Alertswiss : {len((data or {}).get('alerts') or [])} alerte(s) en vigueur en Suisse, {len(out)} récente(s)")
    return out
