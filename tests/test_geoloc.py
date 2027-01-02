"""v0.99 (P0 n° 12) : lieu tiré de l'article pour les fiches placées au pays seul, et indicateur « pays seul »."""
from datetime import datetime, timezone

from veille import fiabilite, geoloc, press, press_lieux

NOW = datetime(2026, 12, 16, 12, tzinfo=timezone.utc)


class FakeGaz:
    CITIES = {"UA": {"kharkiv": (49.99, 36.23), "odesa": (46.48, 30.72)}}

    def find_city(self, text, iso, allow_capital_bare=False, lang=""):
        for name, (lat, lon) in self.CITIES.get(iso, {}).items():
            if name in text.lower():
                return {"place": name.title(), "lat": lat, "lon": lon}
        return None


def _ev(**kw):
    base = {"id": "x", "source": "Press", "category": "attack", "severity": 3, "title": "Drone strike overnight",
            "precision": "country", "country": "UA", "lat": 48.4, "lon": 31.2, "start": "2026-12-15T08:00:00+00:00"}
    base.update(kw)
    return base


def test_ville_dans_le_resume(monkeypatch):
    monkeypatch.setattr(press_lieux, "gazetteer", lambda *a, **k: FakeGaz())
    ev = _ev(summary="A drone hit an energy facility in Kharkiv overnight.")
    logs = []
    assert press.refine_regional([ev], {}, logs.append) == 1
    assert ev["precision"] == "city" and ev["place"] == "Kharkiv" and ev["geo_from"] == "resume"
    assert "1 par le résumé" in logs[0]


def test_titre_avant_resume(monkeypatch):
    monkeypatch.setattr(press_lieux, "gazetteer", lambda *a, **k: FakeGaz())
    ev = _ev(title="Strike on Odesa port", summary="Officials in Kharkiv said…")
    press.refine_regional([ev], {}, print)
    assert ev["place"] == "Odesa" and ev["geo_from"] == "titre"


def test_pays_seul_sans_limite_de_distance(monkeypatch):
    """Le centre du pays est loin de la ville citée : pour une fiche « pays », la distance ne compte pas."""
    monkeypatch.setattr(press_lieux, "gazetteer", lambda *a, **k: FakeGaz())
    far = _ev(lat=60.0, lon=20.0, summary="Shelling in Kharkiv.")
    region = _ev(precision="region", lat=60.0, lon=20.0, summary="Shelling in Kharkiv.")
    press.refine_regional([far, region], {}, print)
    assert far["precision"] == "city"
    assert region["precision"] == "region"   # une région garde la limite des 400 km


def test_resume_generique_ignore(monkeypatch):
    monkeypatch.setattr(press_lieux, "gazetteer", lambda *a, **k: FakeGaz())
    ev = _ev(summary=press.GENERIC_SUMMARY + " (3 outlet(s)). Kharkiv")
    assert press.refine_regional([ev], {}, print) == 0
    assert ev["precision"] == "country"


def test_mesure_et_historique():
    evs = [_ev(), _ev(precision="city", geo_from="resume"), _ev(precision="city"),
           _ev(category="earthquake"),                       # phénomène naturel : hors indicateur
           _ev(start="2026-11-01T00:00:00+00:00")]          # trop ancien
    m = geoloc.measure(evs, NOW)
    assert (m["total"], m["pays_seul"], m["par_article"]) == (3, 1, 1)
    assert m["part"] == round(1 / 3, 3)
    state = {"geoloc_hist": {"2026-08-01": [1, 2]}}
    hist = geoloc.track(state, m, NOW)
    assert hist == {"2026-12-16": [1, 3]}                    # l'ancien jour (> 90 j) est oublié


def test_run_publie_sur_fiabilite():
    state = {}
    g = geoloc.run([_ev(), _ev(precision="city")], state, NOW, log=lambda *_: None)
    assert g["historique"][-1] == {"jour": "2026-12-16", "part": 0.5, "n": 2}
    p = fiabilite.payload({}, {}, [], NOW, geoloc=g)
    assert p["geoloc"]["pays_seul"] == 1


def test_run_jamais_bloquant():
    logs = []
    assert geoloc.run([_ev()], None, NOW, log=logs.append) is None   # mémoire illisible : sauté, sans exception
    assert "indicateur sauté" in logs[0]
