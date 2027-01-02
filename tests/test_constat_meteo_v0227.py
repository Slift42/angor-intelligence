"""v0.227 : le temps annoncé par les chaînes est-il venu, d'après les relevés METAR (veille/constat_meteo.py)."""
from datetime import datetime, timezone

import pytest

from veille import constat_meteo as M, foresight_verif as V

NOW = datetime(2027, 1, 2, 12, tzinfo=timezone.utc)
T = NOW.timestamp()
H = 3600


def _p(chain="VERGLAS_AUTO", debut=-20, fin=-8, **k):
    return {"id": "x", "chain": chain, "point": "fr-44-nantes", "nom": "Nantes", "lat": 47.217, "lon": -1.553, "debut": T + debut * H,
            "fin": T + fin * H, "score": 0.6, "level": "prealerte", "pays": "FR", "issue": None, "created": T - 30 * H, **k}


def _row(h, temp=5, wx="", wspd=5, wgst=None, visib="6+", code="LFRS", lat=47.153, lon=-1.611):
    return {"icaoId": code, "obsTime": int(T + h * H), "temp": temp, "wxString": wx, "wspd": wspd, "wgst": wgst, "visib": visib, "lat": lat, "lon": lon}


def _serveur(monkeypatch, rows):
    appels = []

    def get(url, params=None, **k):
        appels.append(params)
        if "bbox" in params:
            la0, lo0, la1, lo1 = map(float, params["bbox"].split(","))
            return [r for r in rows if la0 <= r["lat"] <= la1 and lo0 <= r["lon"] <= lo1]
        return [r for r in rows if r["icaoId"] in params["ids"].split(",") and r["obsTime"] >= T - params["hours"] * H]
    monkeypatch.setattr(M.http, "get_json", get)
    return appels


def test_gel_constate_apres_la_pluie(monkeypatch):
    _serveur(monkeypatch, [_row(h, temp=3 if h < -15 else -1, wx="-RA" if h == -18 else "") for h in range(-24, 0)])
    led = {"predictions": [_p()]}
    assert M.update(led, NOW, lambda *_: None) > 10
    M.juger(led, NOW)
    p = led["predictions"][0]
    assert p["meteo"] == "constatee" and p["obs"]["id"] == "LFRS" and p["obs"]["tmin"] == -1


def test_froid_sec_ne_fait_pas_de_verglas_et_devient_fausse_alerte(monkeypatch):
    _serveur(monkeypatch, [_row(h, temp=-3) for h in range(-24, 0)])
    led = {"predictions": [_p(issue="non_verifiable", motif="famille_absente")]}
    M.update(led, NOW, lambda *_: None)
    M.juger(led, NOW)
    p = led["predictions"][0]
    assert (p["meteo"], p["issue"], p["motif"]) == ("absente", "non_confirmee", "meteo_absente")


def test_un_fait_constate_prime_et_le_temps_venu_ne_confirme_pas(monkeypatch):
    _serveur(monkeypatch, [_row(h, wspd=5) for h in range(-24, 0)])
    led = {"predictions": [_p("TEMPETE_HAB", issue="confirmee")]}
    M.update(led, NOW, lambda *_: None)
    M.juger(led, NOW)
    assert led["predictions"][0]["issue"] == "confirmee" and led["predictions"][0]["meteo"] == "absente"
    _serveur(monkeypatch, [_row(h, wgst=45) for h in range(-24, 0)])
    led = {"predictions": [_p("TEMPETE_HAB", issue="non_verifiable")]}
    M.update(led, NOW, lambda *_: None)
    M.juger(led, NOW)
    assert led["predictions"][0]["issue"] == "non_verifiable" and led["predictions"][0]["meteo"] == "constatee"


def test_trop_peu_de_releves_ne_dit_rien(monkeypatch):
    _serveur(monkeypatch, [_row(h) for h in (-15, -14)])
    led = {"predictions": [_p(issue="non_verifiable")]}
    M.update(led, NOW, lambda *_: None)
    M.juger(led, NOW)
    assert "meteo" not in led["predictions"][0] and led["predictions"][0]["issue"] == "non_verifiable"


def test_sans_station_proche_on_ne_redemande_pas(monkeypatch):
    appels = _serveur(monkeypatch, [_row(-10, lat=10, lon=10)])
    led = {"predictions": [_p()]}
    M.update(led, NOW, lambda *_: None)
    n = len(appels)
    M.update(led, NOW, lambda *_: None)
    assert led["sans_station"] and len(appels) == n


def test_panne_sans_effet(monkeypatch):
    def boum(*a, **k):
        raise OSError("coupé")
    monkeypatch.setattr(M.http, "get_json", boum)
    led = {"predictions": [_p()]}
    assert M.update(led, NOW, lambda *_: None) == 0
    M.juger(led, NOW)
    assert "meteo" not in led["predictions"][0]


def test_une_reponse_ne_depasse_jamais_la_limite_de_l_api(monkeypatch):
    rows = [_row(h, code=f"LF{i:02d}", lat=43 + i * 0.5, lon=2) for i in range(12) for h in range(-100, 0)]
    appels = _serveur(monkeypatch, rows)
    M.update({"predictions": [_p(debut=-90, fin=-10, lat=43 + i * 0.5, lon=2, point=f"p{i}") for i in range(12)]}, NOW, lambda *_: None)
    for p in appels:
        if "ids" in p:
            assert len(p["ids"].split(",")) * 2 * p["hours"] <= 400


@pytest.mark.parametrize("ok,attendu", [(1, True), (6, False)])
def test_chaine_suspendue_si_le_temps_ne_vient_pas(ok, attendu):
    preds = [_p(debut=-24 * 3 * (i + 1), fin=-24 * 3 * (i + 1) + 6, issue="non_verifiable", meteo="constatee" if i < ok else "absente") for i in range(10)]
    s = V.reliability({"predictions": preds}, NOW)["VERGLAS_AUTO"]
    assert (s["meteo_n"], s["meteo_ok"]) == (10, ok) and s["non_confirmee"] is attendu


def test_une_decision_prefectorale_ne_confirme_pas_une_prevision():
    assert V.observed([{"source": "Préfectures", "sources": [{"name": "Préfectures"}], "date": NOW.isoformat(), "lat": 43, "lon": 5, "category": "wildfire"}]) == []
