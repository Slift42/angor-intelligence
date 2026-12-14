"""Réfugiés et demandeurs d'asile du HCR via HDX HAPI (v0.59) : totaux par pays d'accueil et d'origine, ventilations sans
double compte, variation sur un an, signaux d'afflux et de départs, pagination par groupe, libellés de la page."""
import json
from datetime import datetime, timezone

from veille import indicators

ISO3 = {"TCD": "TD", "SDN": "SD", "COL": "CO", "VEN": "VE", "DEU": "DE", "SYR": "SY"}
NOW = datetime(2026, 12, 11, tzinfo=timezone.utc)


def _row(origin, asylum, group, year, pop, gender="all", age="all", end="12-31"):
    return {"resource_hdx_id": "x", "population_group": group, "gender": gender, "age_range": age, "min_age": None,
            "max_age": None, "population": pop, "reference_period_start": f"{year}-01-01T00:00:00",
            "reference_period_end": f"{year}-{end}T23:59:59", "origin_location_code": origin, "origin_location_name": origin,
            "asylum_location_code": asylum, "asylum_location_name": asylum}


def test_totaux_par_accueil_et_origine_et_variation():
    rows = [_row("SDN", "TCD", "REF", 2024, 600000), _row("SDN", "TCD", "REF", 2025, 1100000),
            _row("SDN", "TCD", "ASY", 2025, 20000), _row("SDN", "TCD", "IDP", 2025, 9999999),     # déplacés internes : hors champ
            _row("VEN", "COL", "OIP", 2024, 2800000), _row("VEN", "COL", "OIP", 2025, 2900000),
            _row("SYR", "DEU", "REF", 2025, 700000)]                                               # sans année précédente
    out = indicators.parse_unhcr(rows, ISO3, NOW)
    assert out["hosted"]["TD"] == {"n": 1120000, "prev": 600000, "chg": 86.7, "period": "2025"}
    assert out["origin"]["SD"] == {"n": 1120000, "prev": 600000, "chg": 86.7, "period": "2025"}
    assert out["hosted"]["CO"]["chg"] == 3.6 and out["origin"]["VE"]["n"] == 2900000
    assert out["hosted"]["DE"] == {"n": 700000, "prev": None, "chg": None, "period": "2025"}


def test_ventilations_sans_double_compte():
    """Ligne totale prioritaire ; sinon la somme par sexe ; sinon par âge ; jamais sexe et âge additionnés."""
    rows = [_row("SDN", "TCD", "REF", 2025, 1000), _row("SDN", "TCD", "REF", 2025, 600, gender="f"),
            _row("SDN", "TCD", "REF", 2025, 400, gender="m"),
            _row("VEN", "COL", "REF", 2025, 300, gender="f"), _row("VEN", "COL", "REF", 2025, 200, gender="m"),
            _row("VEN", "COL", "REF", 2025, 100, age="0-4"),                                       # ignorée : sexe présent
            _row("SYR", "DEU", "REF", 2025, 70, age="0-17"), _row("SYR", "DEU", "REF", 2025, 30, age="18+")]
    out = indicators.parse_unhcr(rows, ISO3, NOW)
    assert out["hosted"]["TD"]["n"] == 1000 and out["hosted"]["CO"]["n"] == 500 and out["hosted"]["DE"]["n"] == 100


def test_mi_annee_lignes_invalides_et_anciennes():
    rows = [_row("SDN", "TCD", "REF", 2025, 500000, end="06-30"), _row("SDN", "TCD", "REF", 2026, 800000, end="06-30"),
            _row("SDN", "TCD", "REF", 2025, 650000),                                                # fin 2025 : plus ancienne
            _row("UNK", "COL", "ASY", 2025, 50), _row("COL", "COL", "REF", 2025, 7),                # origine inconnue ou même pays
            _row("VEN", "COL", "REF", 2025, "n/a"), _row("VEN", "COL", "REF", 2025, -5), "pas une ligne",
            _row("SYR", "DEU", "REF", 2022, 900000)]                                                # plus de 30 mois
    out = indicators.parse_unhcr(rows, ISO3, NOW)
    assert out["hosted"]["TD"] == {"n": 800000, "prev": 500000, "chg": 60.0, "period": "2026-06"}
    assert out["hosted"]["CO"]["n"] == 50 and "CO" not in out["origin"]
    assert "DE" not in out["hosted"] and "SY" not in out["origin"]


def test_signaux_afflux_et_departs():
    cache = {"unhcr": {"hosted": {"TD": {"n": 1120000, "prev": 600000, "chg": 86.7, "period": "2025"},
                                  "CO": {"n": 2900000, "prev": 2800000, "chg": 3.6, "period": "2025"},
                                  "DE": {"n": 40000, "prev": 20000, "chg": 100.0, "period": "2025"}},   # trop petit
                       "origin": {"SD": {"n": 1120000, "prev": 600000, "chg": 86.7, "period": "2025"},
                                  "VE": {"n": 2900000, "prev": None, "chg": None, "period": "2025"}}}}
    out = indicators.assemble(cache)
    assert out["TD"]["flags"] == ["refugee_influx"] and out["SD"]["flags"] == ["refugee_outflow"]
    assert out["CO"]["flags"] == [] and out["DE"]["flags"] == [] and out["VE"]["flags"] == []
    assert out["TD"]["unhcr"]["hosted"]["n"] == 1120000 and "origin" not in out["TD"]["unhcr"]


class FakeCountries:
    items = [{"iso2": v, "iso3": k} for k, v in ISO3.items()]


def _offline(monkeypatch, tmp_path, fake_json):
    monkeypatch.setattr(indicators, "CACHE", tmp_path / "indicators.json")
    # les autres volets ne sont pas dus : seul le HCR est interrogé
    fetched = {k: NOW.isoformat() for k in ("imf", "wgi", "ecb", "wfp")}
    (tmp_path / "indicators.json").write_text(json.dumps({"fetched": fetched}), encoding="utf-8")
    monkeypatch.setattr(indicators.http, "get_json", fake_json)


def test_mise_a_jour_groupes_et_pagination(tmp_path, monkeypatch):
    monkeypatch.setenv(indicators.HAPI_ENV, "YXBwOm1haWw=")
    monkeypatch.setattr(indicators, "HAPI_PAGE", 2)
    ref = [_row("SDN", "TCD", "REF", 2024, 600000), _row("SDN", "TCD", "REF", 2025, 1100000),
           _row("VEN", "COL", "REF", 2025, 10)]                                                      # 3 lignes : 2 pages
    calls = []

    def fake_json(url, params=None, **k):
        assert url == indicators.UNHCR_URL
        calls.append(params)
        rows = ref if params["population_group"] == "REF" else []
        return {"data": rows[params["offset"]:params["offset"] + params["limit"]]}
    _offline(monkeypatch, tmp_path, fake_json)
    logs = []
    out = indicators.update(FakeCountries(), logs.append, NOW)
    assert [(c["population_group"], c["offset"]) for c in calls] == [("REF", 0), ("REF", 2), ("ROC", 0), ("ASY", 0), ("OIP", 0)]
    assert all(c["app_identifier"] == "YXBwOm1haWw=" and c["start_date"] == "2023-01-01" for c in calls)
    assert out["TD"]["flags"] == ["refugee_influx"] and out["SD"]["flags"] == ["refugee_outflow"]
    assert any("réfugiés du HCR mis à jour (2 pays d'accueil, 2 pays d'origine)" in m for m in logs)
    calls.clear()
    indicators.update(FakeCountries(), logs.append, NOW)   # relu tous les 30 jours : rien n'est dû
    assert calls == []


def test_reponse_invalide_ou_vide(tmp_path, monkeypatch):
    monkeypatch.setenv(indicators.HAPI_ENV, "ZW52")
    _offline(monkeypatch, tmp_path, lambda url, params=None, **k: {"detail": "erreur"})
    logs = []
    indicators.update(FakeCountries(), logs.append, NOW)
    assert any("réfugiés du HCR indisponibles (ValueError :" in m for m in logs)
    assert "unhcr" not in json.loads((tmp_path / "indicators.json").read_text(encoding="utf-8"))["fetched"]
    _offline(monkeypatch, tmp_path, lambda url, params=None, **k: {"data": []})
    indicators.update(FakeCountries(), logs.append, NOW)
    assert "unhcr" not in json.loads((tmp_path / "indicators.json").read_text(encoding="utf-8"))["fetched"]


def test_sans_identifiant_le_volet_est_saute(tmp_path, monkeypatch):
    monkeypatch.delenv(indicators.HAPI_ENV, raising=False)
    monkeypatch.setattr(indicators, "EW_CONFIG", tmp_path / "absent.json")

    def boom(*a, **k):
        raise AssertionError("aucun appel attendu")
    _offline(monkeypatch, tmp_path, boom)
    logs = []
    indicators.update(FakeCountries(), logs.append, NOW)
    assert any("réfugiés du HCR sautés" in m for m in logs)


def test_source_declaree_et_libelles():
    src = json.loads((indicators.ROOT / "config" / "foresight" / "sources.json").read_text(encoding="utf-8"))
    assert src[indicators.SOURCES["unhcr"]]["rel"] == "A" and "CC BY 4.0" in src["unhcr"]["note_fr"]
    js = (indicators.ROOT / "docs" / "foresight.js").read_text(encoding="utf-8")
    assert js.count("refugee_influx:") == 2 and js.count("refugee_outflow:") == 2 and js.count("ind_src_unhcr:") == 2
