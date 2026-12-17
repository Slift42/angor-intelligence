"""v0.107 : trace des cyclones – un typhon passé près d'une ville puis éloigné confirme encore la prévision."""
from datetime import datetime, timedelta, timezone

from veille import foresight_verif as fv

NOW = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
CHAIN = {"code": "TEMPETE_MONDE", "verification": {"categories": ["storm", "cyclone"], "rayon_km": 100, "marge_h": 24,
                                                   "exclure_sources": ["GDACS"]}}


def _cyc(t, lat, lon, source="JTWC"):
    return {"id": "jtwc-2026-29W", "category": "cyclone", "precision": "exact", "source": source, "title": "Typhoon Ofel",
            "date": t.isoformat(), "lat": lat, "lon": lon, "country": "PH", "severity": 3}


def test_trace_et_verification():
    ledger = {}
    t1, t2, t3 = NOW - timedelta(days=3), NOW - timedelta(days=2), NOW - timedelta(days=1)
    assert fv.track(ledger, [_cyc(t1, 14.6, 121.0)], NOW) == 1            # près de Manille
    assert fv.track(ledger, [_cyc(t1, 14.6, 121.0)], NOW) == 0            # même avis relu : rien
    fv.track(ledger, [_cyc(t2, 17.0, 125.0)], NOW)
    last = _cyc(t3, 21.0, 128.0)                                          # loin au nord-est
    fv.track(ledger, [last], NOW)
    assert len(ledger["traces"]["jtwc-2026-29W"]["pts"]) == 3
    pred = {"chain": "TEMPETE_MONDE", "debut": (t1 - timedelta(hours=12)).timestamp(), "fin": (t1 + timedelta(hours=12)).timestamp(),
            "lat": 14.6, "lon": 121.0, "pays": "PH"}
    led = {"predictions": [dict(pred)], **{k: v for k, v in ledger.items()}}
    inc = fv.observed([last])
    extra = fv.track_incidents(led, inc)
    assert len(extra) == 2 and all("@" in i["id"] for i in extra)       # la dernière position n'est pas répétée
    fv.verify(led, {"TEMPETE_MONDE": CHAIN}, inc + extra, NOW)
    assert led["predictions"][0]["issue"] == "confirmee"
    sans = {"predictions": [dict(pred)]}
    fv.verify(sans, {"TEMPETE_MONDE": CHAIN}, inc, NOW)                  # sans la trace : pas de confirmation
    assert sans["predictions"][0]["issue"] != "confirmee"


def test_gdacs_reste_exclu_et_traces_oubliees():
    ledger = {}
    old = NOW - timedelta(days=20)
    fv.track(ledger, [_cyc(old, 10, 120, source="GDACS")], old)
    assert fv.track(ledger, [], NOW) == 0 and ledger["traces"] == {}       # plus de 14 jours : oubliée
    fv.track(ledger, [_cyc(NOW - timedelta(days=2), 14.6, 121.0, source="GDACS"), _cyc(NOW, 20, 130, source="GDACS")], NOW)
    extra = fv.track_incidents(ledger, [])
    assert extra and not fv._matches(extra[0], fv._spec(CHAIN))           # source exclue (raisonnement circulaire)


def test_autres_categories_ignorees():
    ledger = {}
    e = _cyc(NOW, 1, 2)
    e["category"] = "flood"
    assert fv.track(ledger, [e], NOW) == 0
