"""Zones des plateaux d'Angor Coordination (v0.126) : régions du monde et pays, pour les menus de la fenêtre « Plateau ».

Écrit docs/coordination-zones.js (window.AngorZones = {regions: [{id, fr, en, countries}], countries: {ISO2: [fr, en]}})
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


def content():
    names = countries()
    regs = [dict(r, countries=[c for c in r["countries"] if c in names]) for r in regions()]   # pas CYN, KAS, SOL…
    data = {"regions": regs, "countries": names}
    return ("/* Généré par tools/coord_zones_build.py : ne pas modifier à la main. Régions Angor et noms de pays (v0.126). */\n"
            "window.AngorZones = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    OUT.write_text(content(), encoding="utf-8")
    d = json.loads(content().split("= ", 1)[1].rstrip().rstrip(";"))
    missing = sorted({c for r in d["regions"] for c in r["countries"]} - set(d["countries"]))
    print(f"{len(d['regions'])} régions, {len(d['countries'])} pays ; codes de région sans nom : {missing or 'aucun'}")
