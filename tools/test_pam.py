"""Essai immédiat des prix du PAM (HDX HAPI), sans attendre la collecte ni la pause de 6 h après un échec.

Usage, depuis la racine du dépôt : python -X utf8 tools/test_pam.py
Interroge les pays un par un (comme la collecte depuis la v0.72), affiche le résultat et, s'il est bon, l'enregistre
dans data/indicators.json (la prochaine collecte publie les signaux de flambée des prix). Rien n'est publié par cet outil.
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from veille import geo, indicators  # noqa: E402


def main():
    app_id = indicators.hapi_app_id()
    if not app_id:
        print("Aucun app_identifier HDX (variable HDX_HAPI_APP_IDENTIFIER ou config/early_warning.json).")
        return 1
    countries = geo.Countries()
    iso3_to_iso2 = {it["iso3"]: it["iso2"] for it in countries.items if it.get("iso3")}
    now, t0 = datetime.now(timezone.utc), time.monotonic()
    print(f"Prix du PAM : {sum(c in iso3_to_iso2 for c in indicators.WFP_COUNTRIES)} pays à interroger…")
    try:
        wfp = indicators._wfp(app_id, iso3_to_iso2, now, print)
    except Exception as exc:
        print(f"ÉCHEC après {time.monotonic() - t0:.0f} s : {type(exc).__name__} : {str(exc)[:300]}")
        return 1
    food, fuel = wfp.get("food") or {}, wfp.get("fuel") or {}
    print(f"OK en {time.monotonic() - t0:.0f} s : {len(food)} pays alimentation, {len(fuel)} pays carburant")
    top = sorted(food.items(), key=lambda kv: -(kv[1].get("yoy") or 0))[:5]
    for iso, v in top:
        print(f"  {iso} : céréales {v['yoy']:+} % sur 12 mois ({v['n']} séries, {v['month']})")
    cache = indicators.load_cache()
    cache["wfp"] = wfp
    cache.setdefault("fetched", {})["wfp"] = now.isoformat()
    (cache.get("failed") or {}).pop("wfp", None)
    indicators.CACHE.parent.mkdir(parents=True, exist_ok=True)
    indicators.CACHE.write_text(json.dumps(cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Enregistré dans data/indicators.json.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
