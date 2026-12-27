"""Écrit docs/radar-zones.js : régions et pays du Radar (anglais, français, espagnol) et coût moyen estimé d'une région, pour
le formulaire « Rapport hebdomadaire » de l'onglet Analyste IA (docs/rapport-ia.js). Sources : veille/radar/regions.py,
config/radar_countries.json, config/radar.json. À relancer après une modification de l'un des trois (tests/test_rapport_v0211.py
vérifie que le fichier est à jour).

    python tools/build_radar_zones.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from veille.radar.lang import tr  # noqa: E402
from veille.radar.options import MAX_DAYS, country  # noqa: E402
from veille.radar.regions import REGIONS, countries_of  # noqa: E402


def build():
    ai = json.loads((ROOT / "config" / "radar.json").read_text(encoding="utf-8"))["ai"]
    data = {"max_days": MAX_DAYS, "usd_per_region": {k: ai["formats"][k]["usd_per_region"] for k in ("short", "long")},
            "usd_per_month": ai["usd_per_month"],
            "regions": [{"code": c, "en": n, "fr": tr(n, "fr"), "es": tr(n, "es"),
                         "countries": [{"iso": i, "en": country(i), "fr": country(i, "fr"), "es": country(i, "es")} for i in countries_of(c)]}
                        for c, n in REGIONS]}
    return ("/* Généré par tools/build_radar_zones.py : ne pas modifier à la main. */\nwindow.AngorRadarZones = "
            + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    (ROOT / "docs" / "radar-zones.js").write_text(build(), encoding="utf-8")
    print("docs/radar-zones.js écrit")
