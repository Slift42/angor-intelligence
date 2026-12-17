"""v0.113 : chaîne CABLE_SOUS_MARIN (famille infrastructures) et variables de câbles sous-marins coupés."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from veille import chains, chains_securite, foresight_verif as fv

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
CHAIN = ROOT / "config" / "foresight" / "chains" / "securite" / "cable_sous_marin.json"


def ev(days_ago, country="SN", title="Submarine cable cut slows internet across Senegal", cat="infrastructure",
       source="Senego", tags=None, eid=None):
    return {"id": eid or f"p-{country}-{days_ago}-{title[:8]}", "category": cat, "lat": 14.7, "lon": -17.4, "country": country,
            "date": (NOW - timedelta(days=days_ago, hours=1)).isoformat(), "source": source, "sources": [{"name": source}],
            "title": title, "summary": "", "precision": "city", "tags": tags or []}


def test_configuration():
    c = json.loads(CHAIN.read_text(encoding="utf-8"))
    assert chains.validate([c]) == [] and c["famille"] == "infrastructures" and c["pays"] == "MONDE"
    assert chains.needed_vars([c]) <= set(chains.VARIABLES) and set(chains_securite.VARIABLES) == set(chains.SECURITY)
    assert c["verification"]["exclure_sources"] == ["Cloudflare Radar"] and c["verification"]["mots_requis"] is True


def test_variables_par_pays():
    pts = [{"id": "sn", "pays": "SN", "lat": 14.7, "lon": -17.4}, {"id": "ye", "pays": "YE", "lat": 15.35, "lon": 44.2},
           {"id": "fr", "pays": "FR", "lat": 48.85, "lon": 2.35}]
    events = [ev(1), ev(1, title="Câble sous-marin endommagé : internet perturbé"), ev(12, title="ACE cable repair ship arrives"),
              ev(3, "YE", "Internet disruption in Yemen: cable cut", source="Cloudflare Radar", tags=["internet", "cable-cut"]),
              ev(2, "FR", "Power cut in Lyon"), ev(2, "FR", "Undersea cable protest", cat="unrest"),   # hors sujet / catégorie
              ev(40, "FR", "Subsea cable cut off Marseille")]                                        # trop ancien
    v = {k: x["vars"] for k, x in chains_securite.series(pts, events, [], {}, {}, NOW).items()}
    assert (v["sn"]["cable_coupe_7j"][0], v["sn"]["cable_coupe_30j"][0]) == (1, 1)   # « repair ship » : pas un mot de câble
    assert (v["ye"]["cable_coupe_7j"][0], v["ye"]["cable_coupe_30j"][0]) == (1, 1)
    assert (v["fr"]["cable_coupe_7j"][0], v["fr"]["cable_coupe_30j"][0]) == (0, 0)


def test_verification():
    sp = fv._spec(json.loads(CHAIN.read_text(encoding="utf-8")))
    inc = fv.observed([ev(0, title="Internet slowdown persists in Dakar after cable cut"),
                       ev(0, title="Internet disruption in Senegal: cable cut", source="Cloudflare Radar", eid="cf"),
                       ev(0, title="Power cut and internet outage in Dakar"),
                       ev(0, title="Lenteur : connexion internet perturbée à Dakar")])
    ok = [fv._matches(i, sp) for i in inc]
    assert ok == [True, False, False, True]   # Cloudflare exclu (source de la prévision) ; panne de courant exclue
