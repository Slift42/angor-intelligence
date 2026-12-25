"""Zones des plateaux d'Angor Coordination (v0.126) : régions du monde et pays, pour les menus de la fenêtre « Plateau ».

Écrit docs/coordination-zones.js (window.AngorZones = {regions: [{id, fr, en, countries}], countries: {ISO2: [fr, en]},
france: {regions: [{id, name}], points: [[lat, lon, rang de la région]]}})
depuis les 17 régions de config/foresight/regions/*.json et les noms de pays de docs/data/countries.js. Fichier public
(hors docs/data, donc hors coffre) : des noms de régions et de pays, aucune donnée. Le robot lit les mêmes régions
(veille/coordination.py, region_countries) pour savoir quels pays couvre un plateau.

Usage : python tools/coord_zones_build.py ; tests/test_coordination_plateaux.py vérifie que le fichier est à jour.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "coordination-zones.js"


def regions():
    out = []
    for p in sorted((ROOT / "config" / "foresight" / "regions").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out.append({"id": d["id"], "fr": d["fr"], "en": d["en"], "countries": sorted(d.get("countries") or [])})
    return sorted(out, key=lambda r: r["fr"])


def countries():
    raw = (ROOT / "docs" / "data" / "countries.js").read_text(encoding="utf-8")
    doc = json.loads(re.sub(r"^\s*window\.VS_COUNTRIES\s*=\s*", "", raw).rstrip().rstrip(";"))
    out = {}
    for f in doc["features"]:
        p = f["properties"]
        iso = p.get("iso2")
        if iso and re.fullmatch(r"[A-Z]{2}", iso):
            out[iso] = [p.get("name_fr") or p.get("name_en") or iso, p.get("name_en") or p.get("name_fr") or iso]
    return dict(sorted(out.items(), key=lambda kv: kv[1][0]))


# v0.199 : régions françaises (métropole), pour un centre d'appels local. Une position appartient à la région du point de veille
# le plus proche (300 villes de config/foresight/chains/points_fr.json) : assez précis pour trier des alertes.
FR = {"FR-ARA": ("Auvergne-Rhône-Alpes", "01 03 07 15 26 38 42 43 63 69 73 74"), "FR-BFC": ("Bourgogne-Franche-Comté", "21 25 39 58 70 71 89 90"),
      "FR-BRE": ("Bretagne", "22 29 35 56"), "FR-CVL": ("Centre-Val de Loire", "18 28 36 37 41 45"), "FR-COR": ("Corse", "2A 2B"),
      "FR-GES": ("Grand Est", "08 10 51 52 54 55 57 67 68 88"), "FR-HDF": ("Hauts-de-France", "02 59 60 62 80"),
      "FR-IDF": ("Île-de-France", "75 77 78 91 92 93 94 95"), "FR-NOR": ("Normandie", "14 27 50 61 76"),
      "FR-NAQ": ("Nouvelle-Aquitaine", "16 17 19 23 24 33 40 47 64 79 86 87"), "FR-OCC": ("Occitanie", "09 11 12 30 31 32 34 46 48 65 66 81 82"),
      "FR-PDL": ("Pays de la Loire", "44 49 53 72 85"), "FR-PAC": ("Provence-Alpes-Côte d'Azur", "04 05 06 13 83 84")}


def france():
    codes = {d: i for i, (_n, deps) in enumerate(FR.values()) for d in deps.split()}
    pts = json.loads((ROOT / "config" / "foresight" / "chains" / "points_fr.json").read_text(encoding="utf-8"))["points"]
    return {"regions": [{"id": k, "name": n} for k, (n, _d) in FR.items()],
            "points": [[round(p["lat"], 2), round(p["lon"], 2), codes[p["dep"]]] for p in pts]}


def content():
    names = countries()
    regs = [dict(r, countries=[c for c in r["countries"] if c in names]) for r in regions()]   # pas CYN, KAS, SOL…
    data = {"regions": regs, "countries": names, "france": france()}
    return ("/* Généré par tools/coord_zones_build.py : ne pas modifier à la main. Régions Angor et noms de pays (v0.126). */\n"
            "window.AngorZones = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    OUT.write_text(content(), encoding="utf-8")
    d = json.loads(content().split("= ", 1)[1].rstrip().rstrip(";"))
    missing = sorted({c for r in d["regions"] for c in r["countries"]} - set(d["countries"]))
    print(f"{len(d['regions'])} régions, {len(d['countries'])} pays ; codes de région sans nom : {missing or 'aucun'}")
