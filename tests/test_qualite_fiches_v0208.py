"""v0.208 : qualité des fiches (recoupement, bilans), mesurée et historisée ; bloc de la page « Fiabilité »."""
from datetime import datetime, timedelta, timezone

from veille import fiabilite, qualite_fiches

NOW = datetime(2026, 12, 26, 12, tzinfo=timezone.utc)


def _e(days=1, src="Press", n=1, sev=2, **kw):
    return {"source": src, "date": (NOW - timedelta(days=days)).isoformat(), "severity": sev, "precision": "city", "corroboration": {"independent": n}, **kw}


def test_mesure_et_historique():
    evs = [_e(n=3, sev=3, toll={"dead": 5, "lo": 3, "hi": 5}, merged=["a", "b"]), _e(sev=4), _e(), _e(n=2, precision="region"), _e(days=9, n=5), _e(src="USGS", n=5)]
    state = {"qualite_hist": {"2026-01-01": [1, 0, 0, 0, 0], "2026-12-25": [10, 0.2, 0.3, 0.1, 0.9]}}
    m = qualite_fiches.run(evs, state, NOW, lambda *_: None)
    assert (m["n"], m["recoupees"], m["graves"], m["graves_recoupees"], m["chiffrees"], m["divergentes"], m["ville"], m["reunies"]) == (4, 0.5, 2, 0.5, 0.25, 1, 0.75, 2)
    assert [h["jour"] for h in m["historique"]] == ["2026-12-25", "2026-12-26"]          # plus de 90 jours : oublié
    assert fiabilite.payload(None, {}, None, NOW, fiches=m)["fiches"]["recoupees"] == 0.5


def test_sans_fiche():
    m = qualite_fiches.run([], {}, NOW, lambda *_: None)
    assert m["n"] == 0 and m["recoupees"] is None
