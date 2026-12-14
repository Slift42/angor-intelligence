"""Avis aux voyageurs : niveau du pays entier (« base ») et niveau des zones les plus sensibles (« max ») (v0.31).

Défaut corrigé : l'avis MEAE de l'Inde (formellement déconseillé dans certaines zones seulement) était présenté comme
un niveau 4 pour tout le pays.
"""
from veille.connectors import ca_advisories, de_advisories, fr_advisories, uk_advisories, us_advisories


def test_meae_inde_vigilance_renforcee_et_zones_rouges():
    baseline = {"1": 0, "2": 1, "3": 0, "4": 0}
    counts = {"1": 0, "2": 5, "3": 2, "4": 3}
    level, parts, mx = fr_advisories.assess(counts, baseline)
    base = fr_advisories.base_of(counts, baseline)
    assert (base, mx, parts) == (2, 4, True)
    assert level == 3                                     # note de risque inchangée
    assert fr_advisories.label(base, mx) == "Vigilance renforcée ; formellement déconseillé dans certaines zones"


def test_meae_pays_entier_formellement_deconseille():
    counts, baseline = {"4": 4}, {}
    assert fr_advisories.base_of(counts, baseline) == 4
    assert fr_advisories.label(4, 4) == "Formellement déconseillé"


def test_meae_vert_avec_zones_orange():
    counts, baseline = {"1": 2, "3": 1}, {}
    assert fr_advisories.base_of(counts, baseline) == 1
    assert fr_advisories.assess(counts, baseline)[2] == 3


def test_fcdo_pays_orange_avec_zones_rouges_est_partiel():
    status = ["avoid_all_but_essential_travel_to_whole_country", "avoid_all_travel_to_parts"]
    a = uk_advisories.with_zones({"level": 3, "parts": False, "status": status})
    assert (a["base"], a["max"], a["parts"]) == (3, 4, True)
    assert a["label"] == "Against all but essential travel (whole country); against all travel to parts of the country"


def test_fcdo_zones_rouges_seulement():
    a = uk_advisories.with_zones({"status": ["avoid_all_travel_to_parts"]})
    assert (a["level"], a["base"], a["max"], a["parts"]) == (3, 1, 4, True)
    assert a["label"] == "Against all travel to parts of the country"


def test_fcdo_sans_avertissement():
    a = uk_advisories.with_zones({"status": []})
    assert (a["base"], a["max"], a["parts"]) == (1, 1, False)


def test_auswaertiges_amt_avertissement_partiel():
    assert de_advisories.zones({"partialWarning": True}) == (1, 3)
    assert de_advisories.zones({"partialWarning": True, "situationWarning": True}) == (2, 3)
    assert de_advisories.zones({"warning": True, "partialWarning": True}) == (4, 4)
    assert de_advisories.zones({"situationPartWarning": True}) == (1, 2)


def test_departement_d_etat_zones_citees_dans_le_resume(monkeypatch, countries):
    from datetime import datetime, timezone

    from veille.connectors import Context
    sample = [{"Title": "India - Level 2: Exercise Increased Caution", "Link": "https://travel.state.gov/in",
               "Summary": "<p>Exercise increased caution in India due to crime and terrorism.</p>"
                          "<p><b>Do not travel to:</b> the union territory of Jammu and Kashmir.</p>"
                          "<p>Reconsider travel to: areas near the border.</p>"}]
    monkeypatch.setattr(us_advisories.http, "get_json", lambda *a, **k: sample)
    out = us_advisories.fetch({}, Context(countries, {}, print, datetime(2026, 12, 1, tzinfo=timezone.utc)))
    a = out["IN"]
    assert (a["level"], a["base"], a["max"], a["parts"]) == (2, 2, 4, True)


def test_canada_avertissements_regionaux(monkeypatch, countries):
    from datetime import datetime, timezone

    from veille.connectors import Context
    sample = {"data": {"IN": {"country-iso": "IN", "advisory-state": 1, "has-regional-advisory": 1,
                              "date-published": {"date": "2026-11-19 09:25:14"}}}}
    monkeypatch.setattr(ca_advisories.http, "get_json", lambda *a, **k: sample)
    out = ca_advisories.fetch({}, Context(countries, {}, print, datetime(2026, 12, 1, tzinfo=timezone.utc)))
    assert out["IN"]["parts"] is True and out["IN"]["base"] == 2


def test_us_territoires_neerlandais_ignores_sans_message():
    """v0.70 : le Département d'État publie « Saba and Sint Eustatius » d'un seul tenant ; ni pays ni « non rapproché »."""
    from types import SimpleNamespace

    from veille.connectors import us_advisories
    logs = []
    ctx = SimpleNamespace(countries=SimpleNamespace(by_country_name=lambda n: None, by_fips={}, by_iso2={}), log=logs.append)
    data = [{"Title": "Saba and Sint Eustatius - Level 1: Exercise Normal Precautions", "Summary": "", "Category": ["BQ"]}]
    orig = us_advisories.http.get_json
    us_advisories.http.get_json = lambda *a, **k: data
    try:
        assert us_advisories.fetch({}, ctx) == {} and logs == []
    finally:
        us_advisories.http.get_json = orig
