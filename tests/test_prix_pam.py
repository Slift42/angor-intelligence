"""Prix des marchés du PAM via HDX HAPI (v0.57) : séries par marché, médiane par pays, signaux de flambée, pagination."""
import json
from datetime import datetime, timezone

from veille import indicators

ISO3 = {"SDN": "SD", "NGA": "NG", "HTI": "HT", "MLI": "ML"}
NOW = datetime(2026, 12, 11, tzinfo=timezone.utc)


def _row(iso3, market, commodity, month, price, unit="KG", cur="XOF", name=None, ptype="Retail"):
    return {"location_code": iso3, "location_name": iso3, "admin_level": 2, "market_code": market, "market_name": f"Marché {market}",
            "commodity_code": commodity, "commodity_name": name or f"Produit {commodity}", "commodity_category": "cereals and tubers",
            "currency_code": cur, "unit": unit, "price_flag": "actual", "price_type": ptype, "price": price,
            "lat": 12.6, "lon": -8.0, "reference_period_start": f"{month}-01T00:00:00", "reference_period_end": f"{month}-30T00:00:00"}


def _serie(iso3, market, commodity, base, last, mid=None, **kw):
    """Un an de prix : 2025-10 = base, 2026-07 = mid (ou base), 2026-10 = last."""
    return [_row(iso3, market, commodity, "2025-10", base, **kw), _row(iso3, market, commodity, "2026-07", mid or base, **kw),
            _row(iso3, market, commodity, "2026-10", last, **kw)]


def test_mediane_des_marches_et_mois():
    rows = (_serie("SDN", 1, 51, 100, 190, mid=120) + _serie("SDN", 2, 51, 100, 160, mid=150) + _serie("SDN", 3, 52, 50, 70, mid=60)
            + _serie("SDN", 4, 52, 100, 5000, mid=4000))   # erreur de saisie : écartée par la médiane
    out = indicators.parse_wfp(rows, ISO3, NOW)
    assert out == {"SD": {"yoy": 75.0, "m3": 20.8, "n": 4, "month": "2026-10"}}


def test_series_insuffisantes_anciennes_ou_illisibles():
    rows = (_serie("NGA", 1, 51, 100, 110) + _serie("NGA", 2, 51, 100, 105)                  # 2 séries seulement : pas de pays
            + [_row("HTI", m, 51, "2025-01", 10) for m in range(5)]                           # trop anciennes
            + [_row("HTI", m, 51, "2026-01", 10) for m in range(5)]
            + [_row("MLI", 1, 51, "2026-10", "n/a"), _row("MLI", 2, 51, "2026-10", 0), _row("XXX", 1, 51, "2026-10", 5),
               _row("MLI", 3, 51, "mauvais", 5), "pas une ligne"])
    assert indicators.parse_wfp(rows, ISO3, NOW) == {}
    assert indicators.parse_wfp(rows, ISO3, NOW, min_series=2)["NG"] == {"yoy": 7.5, "m3": 7.5, "n": 2, "month": "2026-10"}


def test_unites_et_monnaies_ne_se_melangent_pas():
    """Un même marché et un même produit en deux unités (ou deux monnaies) font deux séries distinctes."""
    rows = (_serie("MLI", 1, 51, 100, 130, unit="KG") + _serie("MLI", 1, 51, 5000, 6500, unit="50 KG")
            + _serie("MLI", 1, 51, 1, 1.3, cur="USD"))
    out = indicators.parse_wfp(rows, ISO3, NOW)
    assert out["ML"]["n"] == 3 and out["ML"]["yoy"] == 30.0


def test_filtre_carburants():
    rows = (_serie("HTI", 1, 70, 100, 150, name="Fuel (diesel)") + _serie("HTI", 2, 71, 100, 140, name="Fuel (petrol-gasoline)")
            + _serie("HTI", 3, 72, 100, 300, name="Soap"))
    out = indicators.parse_wfp(rows, ISO3, NOW, indicators.WFP_BASKETS["fuel"][1], 2)
    assert out == {"HT": {"yoy": 45.0, "m3": 45.0, "n": 2, "month": "2026-10"}}


def test_signaux_de_flambee():
    cache = {"wfp": {"food": {"SD": {"yoy": 75.0, "m3": 5.0, "n": 4, "month": "2026-10"},
                              "ML": {"yoy": 4.0, "m3": 22.0, "n": 3, "month": "2026-10"},
                              "NG": {"yoy": 12.0, "m3": None, "n": 3, "month": "2026-09"}},
                     "fuel": {"HT": {"yoy": 45.0, "m3": 1.0, "n": 2, "month": "2026-10"}}}}
    out = indicators.assemble(cache)
    assert out["SD"]["flags"] == ["food_prices"] and out["ML"]["flags"] == ["food_prices"]
    assert out["NG"]["flags"] == [] and out["NG"]["wfp"]["food"]["yoy"] == 12.0
    assert out["HT"]["flags"] == ["fuel_prices"] and "food" not in out["HT"]["wfp"]


class FakeCountries:
    items = [{"iso2": v, "iso3": k} for k, v in ISO3.items()]


def _fuel(iso3, market, base, last):
    return [dict(r, commodity_category="non-food") for r in _serie(iso3, market, 70, base, last, name="Fuel (diesel)")]


def test_mise_a_jour_pays_par_pays_pagination_et_identifiant(tmp_path, monkeypatch):
    """v0.72 : une requête par pays (location_code), toutes catégories, triées ensuite ; pagination par pays."""
    monkeypatch.setattr(indicators, "CACHE", tmp_path / "indicators.json")
    (tmp_path / "ew.json").write_text(json.dumps({"hapi_app_identifier": "YXBwOm1haWw="}), encoding="utf-8")
    monkeypatch.setattr(indicators, "EW_CONFIG", tmp_path / "ew.json")
    monkeypatch.delenv(indicators.HAPI_ENV, raising=False)
    monkeypatch.setattr(indicators, "HAPI_PAGE", 6)
    rows = (_serie("SDN", 1, 51, 100, 190) + _serie("SDN", 2, 51, 100, 160) + _serie("SDN", 3, 52, 50, 70)   # 9 lignes : 2 pages
            + _fuel("HTI", 1, 100, 150) + _fuel("HTI", 2, 100, 140))
    calls = []

    def fake_json(url, params=None, **k):
        if "hapi.humdata.org" not in url or url == indicators.UNHCR_URL:   # HCR : tests/test_refugies_hcr.py
            raise OSError("hors ligne")
        calls.append(params)
        mine = [r for r in rows if r["location_code"] == params["location_code"]]
        return {"data": mine[params["offset"]:params["offset"] + params["limit"]]}

    def boom(*a, **k):
        raise OSError("hors ligne")
    monkeypatch.setattr(indicators.http, "get_json", fake_json)
    monkeypatch.setattr(indicators.http, "get", boom)
    logs = []
    out = indicators.update(FakeCountries(), logs.append, NOW)
    assert sorted((c["location_code"], c["offset"]) for c in calls) == [("HTI", 0), ("HTI", 6), ("MLI", 0), ("NGA", 0), ("SDN", 0), ("SDN", 6)]
    assert all(c["app_identifier"] == "YXBwOm1haWw=" and c["price_type"] == "Retail" and c["start_date"] == "2025-08-01"
               and "commodity_category" not in c for c in calls)
    assert out["SD"]["flags"] == ["food_prices"] and out["SD"]["wfp"]["food"]["yoy"] == 60.0
    assert out["HT"]["wfp"]["fuel"]["yoy"] == 45.0 and "food" not in out["HT"]["wfp"]
    assert any("prix du PAM mis à jour (1 pays alimentation, 1 pays carburant)" in m for m in logs)
    saved = json.loads((tmp_path / "indicators.json").read_text(encoding="utf-8"))
    assert "fetched" in saved and "wfp" in saved["fetched"] and saved["wfp"]["food"]["SD"]["n"] == 3
    # la semaine suivante n'est pas due : aucun nouvel appel
    calls.clear()
    indicators.update(FakeCountries(), logs.append, NOW)
    assert calls == []


def test_variable_d_environnement_prioritaire_et_reponse_invalide(tmp_path, monkeypatch):
    monkeypatch.setattr(indicators, "CACHE", tmp_path / "indicators.json")
    monkeypatch.setenv(indicators.HAPI_ENV, "ZW52")
    seen = []

    def fake_json(url, params=None, **k):
        if "hapi.humdata.org" not in url or url == indicators.UNHCR_URL:
            raise OSError("hors ligne")
        seen.append(params["app_identifier"])
        return {"detail": "erreur"}
    monkeypatch.setattr(indicators.http, "get_json", fake_json)
    monkeypatch.setattr(indicators.http, "get", fake_json)
    logs = []
    indicators.update(FakeCountries(), logs.append, NOW)
    assert set(seen) == {"ZW52"} and len(seen) == 4 and any("prix du PAM indisponibles (ValueError :" in m for m in logs)
    assert "wfp" not in json.loads((tmp_path / "indicators.json").read_text(encoding="utf-8")).get("fetched", {})


def test_source_declaree_et_libelles():
    src = json.loads((indicators.ROOT / "config" / "foresight" / "sources.json").read_text(encoding="utf-8"))
    assert src[indicators.SOURCES["wfp"]]["rel"] == "A"
    js = (indicators.ROOT / "docs" / "foresight.js").read_text(encoding="utf-8")
    assert js.count("food_prices:") == 2 and js.count("fuel_prices:") == 2 and js.count("ind_src_wfp:") == 2


class _Resp:
    def __init__(self, code):
        self.status_code = code


def _http_error(code):
    import requests
    return requests.HTTPError(f"{code} Server Error", response=_Resp(code))


def test_erreur_500_page_reduite_pays_en_echec_et_valeurs_conservees(tmp_path, monkeypatch):
    """Une erreur 500 réduit la page ; un pays qui ne répond pas n'empêche pas les autres ; panne totale : valeurs gardées."""
    monkeypatch.setattr(indicators, "CACHE", tmp_path / "indicators.json")
    monkeypatch.setenv(indicators.HAPI_ENV, "ZW52")
    monkeypatch.setattr(indicators, "HAPI_PAGE", 8)
    monkeypatch.setattr(indicators, "HAPI_MIN_PAGE", 2)
    food = _serie("SDN", 1, 51, 100, 190) + _serie("SDN", 2, 51, 100, 160) + _serie("SDN", 3, 52, 50, 70)   # 9 lignes
    calls = []

    def fake_json(url, params=None, **k):
        if "hapi.humdata.org" not in url or url == indicators.UNHCR_URL:
            raise OSError("hors ligne")
        calls.append((params["location_code"], params["offset"], params["limit"]))
        if params["location_code"] == "NGA":
            raise _http_error(503)
        if params["limit"] > 4:
            raise _http_error(500)
        mine = [r for r in food if r["location_code"] == params["location_code"]]
        return {"data": mine[params["offset"]:params["offset"] + params["limit"]]}

    def boom(*a, **k):
        raise OSError("hors ligne")
    monkeypatch.setattr(indicators.http, "get_json", fake_json)
    monkeypatch.setattr(indicators.http, "get", boom)
    logs = []
    out = indicators.update(FakeCountries(), logs.append, NOW)
    assert [c for c in calls if c[0] == "SDN"] == [("SDN", 0, 8), ("SDN", 0, 4), ("SDN", 4, 4), ("SDN", 8, 4)]
    assert out["SD"]["wfp"]["food"]["n"] == 3
    assert any("PAM, 1 pays sur 4 sans réponse (NGA)" in m for m in logs)

    # panne franche : valeurs précédentes gardées, pas de nouvel essai avant 6 h
    def down(url, params=None, **k):
        if "hapi.humdata.org" in url and url != indicators.UNHCR_URL:
            calls.append("x")
            raise _http_error(500)
        raise OSError("hors ligne")
    monkeypatch.setattr(indicators.http, "get_json", down)
    cache = json.loads((tmp_path / "indicators.json").read_text(encoding="utf-8"))
    cache["fetched"]["wfp"] = "2026-12-01T00:00:00+00:00"
    (tmp_path / "indicators.json").write_text(json.dumps(cache), encoding="utf-8")
    logs.clear()
    calls.clear()
    out = indicators.update(FakeCountries(), logs.append, NOW)
    assert out["SD"]["wfp"]["food"]["n"] == 3
    assert any("valeurs précédentes conservées" in m for m in logs)
    calls.clear()
    from datetime import timedelta
    indicators.update(FakeCountries(), logs.append, NOW + timedelta(hours=2))
    assert calls == []
    indicators.update(FakeCountries(), logs.append, NOW + timedelta(hours=7))
    assert calls
