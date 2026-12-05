"""NGA ASAM : incidents de sûreté maritime dans le monde, cotation et usage pour la vérification du Foresight.

Réponses simulées (le cloud n'accède pas à msi.nga.mil) ; champs de l'API publique : reference, date, latitude,
longitude, position, navArea, subreg, hostility, victim, description."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from veille import foresight_verif as fv
from veille.connectors import nga_asam

NOW = datetime(2026, 10, 23, 12, tzinfo=timezone.utc)


def _ctx(countries):
    return SimpleNamespace(now=NOW, countries=countries, log=print, state={}, purge=[], prefetch={}, advisories={})


def _asam(ref, date, lat, lon, hostility, victim, desc, **kw):
    return {"reference": ref, "date": date, "latitude": lat, "longitude": lon, "navArea": "II", "subreg": "57",
            "hostility": hostility, "victim": victim, "description": desc, **kw}


def test_nga_asam_incidents_maritimes(monkeypatch, countries):
    rows = {"asam": [
        _asam("2026-101", "2026-10-21", 6.15, 3.35, "Pirates", "Tanker",
              "GULF OF GUINEA: On 20 October, pirates boarded an anchored tanker 12 NM south of Lagos, Nigeria, "
              "and kidnapped three crew members."),
        _asam("2026-102", "2026-10-20", 13.3, 42.9, "Houthi", "Bulk carrier",
              "RED SEA: A bulk carrier was struck by an unmanned surface vessel west of Mokha, Yemen. Fire on board."),
        _asam("2026-103", "2026-10-22", None, None, "Robbers", "Container ship",
              "SINGAPORE STRAIT: Robbers boarded the ship and stole engine spares. No injuries reported, crew safe.",
              position="1°14'30\"N 104°03'00\"E"),
        _asam("2026-104", "2026-10-22", 1.2, 104.1, "Suspicious approach", "Tanker",
              "Strait of Singapore: a skiff approached the tanker, which moved away; no boarding."),
        _asam("2026-105", "2026-10-19", -5.0, 70.0, "Pirates", "Fishing vessel",
              "INDIAN OCEAN: pirates fired upon a fishing vessel far offshore."),
        _asam("2026-101", "2026-10-21", 6.15, 3.35, "Pirates", "Tanker", "Doublon."),            # même référence
        _asam("2026-001", "2026-07-01", 6.15, 3.35, "Pirates", "Tanker", "Trop ancien."),
        _asam("2026-106", "2026-10-21", None, None, "Pirates", "Tanker", "Sans position."),
        _asam("", "2026-10-21", 6.15, 3.35, "Pirates", "Tanker", "Sans référence."),
    ]}
    calls = {}

    def fake(url, params=None, timeout=None):
        calls.update(params or {}, url=url)
        return rows
    monkeypatch.setattr(nga_asam.http, "get_json", fake)
    ev = {e["id"]: e for e in nga_asam.fetch({}, _ctx(countries))}
    assert calls["output"] == "json" and calls["minOccurDate"] == "2026-09-23" and calls["maxOccurDate"] == "2026-10-23"
    assert set(ev) == {f"nga_asam-2026-10{i}" for i in range(1, 6)}
    lagos, redsea, sing, approach, high = (ev[f"nga_asam-2026-10{i}"] for i in range(1, 6))
    assert (lagos["category"], lagos["severity"], lagos["country"]) == ("crime", 3, "NG")
    assert lagos["source"] == "NGA ASAM" and "piracy" in lagos["tags"] and lagos["title"].endswith("off Nigeria")
    assert (redsea["category"], redsea["severity"], redsea["country"]) == ("attack", 3, "YE")
    assert (sing["category"], sing["severity"]) == ("crime", 2)                 # « no injuries » : pas de victime
    assert abs(sing["lat"] - 1.2417) < 0.001 and abs(sing["lon"] - 104.05) < 0.001  # position en degrés-minutes
    assert approach["severity"] == 1
    assert high["country"] is None and high["place"] == "NAVAREA II"            # haute mer


def test_nga_asam_mer_n_est_pas_un_pays(countries):
    # « Gulf of Guinea » ne désigne pas la Guinée ; le pays cité ensuite l'emporte
    assert nga_asam._country_in_text("GULF OF GUINEA: robbers boarded a vessel off Lome, Togo", countries) == "TG"
    assert nga_asam._country_in_text("Gulf of Guinea, 200 NM offshore", countries) is None
    assert nga_asam.classify("Pirates hijacked the tanker") == ("crime", 3)
    assert nga_asam.classify("Missile attack, the vessel reported no damage and no injuries") == ("attack", 2)


def test_nga_asam_cotation_officielle():
    from veille import quality
    ev = {"source": "NGA ASAM", "sources": [{"name": "NGA ASAM", "url": "https://msi.nga.mil/Piracy"}], "tags": ["maritime"]}
    assert quality.rate(ev) == "A1"


def test_nga_asam_confirme_une_prevision_de_criminalite(countries):
    """Un abordage au mouillage de Lagos confirme une pré-alerte « flambée de criminalité » sur Lagos ; une attaque de
    drone en mer Rouge confirme « escalade de violence » sur Hodeïda, pas la criminalité."""
    rows = [_asam("2026-201", "2026-10-21", 6.33, 3.40, "Pirates", "Tanker", "Pirates boarded a tanker off Lagos, Nigeria."),
            _asam("2026-202", "2026-10-21", 14.9, 42.8, "Houthi", "Bulk carrier",
                  "RED SEA: drone attack on a bulk carrier near Hodeidah, Yemen.")]
    inc = fv.observed(nga_asam.parse({"asam": rows}, _ctx(countries)))
    assert {i["source"] for i in inc} == {"NGA ASAM"} and len(inc) == 2      # incidents constatés, pas des vigilances
    t = int((NOW - timedelta(days=2)).timestamp())
    ledger = {"predictions": [
        {"chain": "FLAMBEE_CRIMINALITE", "lat": 6.45, "lon": 3.39, "pays": "NG", "debut": t, "fin": t + 86400},
        {"chain": "FLAMBEE_CRIMINALITE", "lat": 14.8, "lon": 42.95, "pays": "YE", "debut": t, "fin": t + 86400},
        {"chain": "ESCALADE_VIOLENCE", "lat": 14.8, "lon": 42.95, "pays": "YE", "debut": t, "fin": t + 86400}]}
    chains_by_code = {"FLAMBEE_CRIMINALITE": {"verification": {"categories": ["crime"], "rayon_km": 50, "marge_h": 0}},
                      "ESCALADE_VIOLENCE": {"verification": {"categories": ["attack", "terrorism", "armed_conflict"],
                                                             "rayon_km": 100, "marge_h": 0}}}
    assert fv.verify(ledger, chains_by_code, inc, NOW) == 3
    # Yémen : aucun incident « crime » connu dans le pays → la prévision est non vérifiable, pas une fausse alerte
    assert [p["issue"] for p in ledger["predictions"]] == ["confirmee", "non_verifiable", "confirmee"]
    assert ledger["predictions"][0]["preuves"][0]["source"] == "NGA ASAM"


def test_nga_asam_verifie_la_chaine_transport_menace(countries):
    """Les avis MARAD annoncent la menace (TRANSPORT_MENACE) ; un incident ASAM (« tanker ») la confirme : il passe le
    bloc `verification` réel de la chaîne, alors qu'il n'est pas de catégorie « infrastructure »."""
    import json
    from pathlib import Path
    chain = json.loads((Path(__file__).resolve().parents[1] / "config" / "foresight" / "chains" / "securite" /
                        "transport_menace.json").read_text(encoding="utf-8"))
    rows = [_asam("2026-301", "2026-10-21", 12.6, 43.4, "Houthi", "Tanker", "BAB-EL-MANDEB: drone attack on a tanker.")]
    inc = fv.observed(nga_asam.parse({"asam": rows}, _ctx(countries)))
    assert inc and inc[0]["cat"] == "attack" and fv._matches(inc[0], fv._spec(chain))
