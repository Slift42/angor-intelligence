"""v0.207 : Japon (JMA), Pays-Bas (NL-Alert), Suisse (Alertswiss), réseaux sociaux exclus. Réponses au format lu en direct le 26/12/2026."""
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from veille import portee, press, triage
from veille.connectors import REGISTRY, alertswiss, jma_quake, nl_alert
from veille.geo import Countries

NOW = datetime(2026, 12, 26, 3, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def ctx():
    return SimpleNamespace(now=NOW, countries=Countries(), log=lambda *_: None, state={})


def _q(**kw):
    return {"ctt": "20261225215246", "eid": "20261225214906", "at": "2026-12-25T21:49:00+09:00", "cod": "+32.3+130.8-10000/", "mag": "3.9", "maxi": "3",
            "int": [{"code": "43", "maxi": "3", "city": [{}, {}]}, {"code": "45", "maxi": "2", "city": [{}]}], "en_anm": "Kuma Region, Kumamoto Prefecture", **kw}


def test_jma_intensite_et_bulletins_reunis(ctx):
    rows = [_q(), _q(ctt="20261225215036", cod="", mag="", en_anm=""), _q(eid="b", maxi="2"), _q(eid="c", maxi="6+", mag="7.1", at="2026-12-25T10:00:00+09:00"),
            _q(eid="d", at="2026-11-01T00:00:00+09:00")]
    out = jma_quake.parse(rows, ctx)
    assert [e["id"] for e in out] == ["jma_quake-c", "jma_quake-20261225214906"]        # faible, ancien et doublon écartés
    e = out[1]
    assert e["title"].startswith("M 3.9 – Kuma Region") and e["severity"] == 1 and (e["lat"], e["lon"]) == (32.3, 130.8)
    assert "Profondeur 10 km" in e["summary"] and "3 communes" in e["summary"]
    assert out[0]["severity"] == 4 and "6 fort" in out[0]["title"] and portee.initial(out[0])["basis"] == "model"


def _a(i, start, msg):
    return {"id": i, "message": msg, "type": "alert", "start_at": start, "area": ["52.4949,6.2709 52.4261,6.3271 52.3595,6.2569 52.4596,6.1870 52.4949,6.2709"]}


def test_nl_alert_une_fiche_par_situation(ctx):
    data = {"data": [_a("3", "2026-12-24T20:07:23Z", "Eindbericht: Stroomuitval in omgeving Raalte. *** Final message: Power outage"),
                     _a("2", "2026-12-24T11:31:35Z", "Geen stroom in omgeving Raalte. Bel 112."), _a("1", "2026-12-24T07:04:29Z", "Geen stroom in omgeving Raalte, Heino. Kijk om naar mensen"),
                     _a("t", "2026-12-24T11:00:02Z", "Dit bericht is een test. Geen stroom."), _a("s", "2026-12-23T11:00:02Z", "De situatie met de brand is weer veilig in Alkmaar"),
                     _a("b", "2026-12-23T20:03:12Z", "Brand met rook in Huissen. Blijf uit de rook.")]}
    out = nl_alert.parse(data, ctx)
    assert [(e["title"], e["severity"]) for e in out] == [("Incendie avec fumée – Huissen (NL-Alert)", 2), ("Coupure de courant – Raalte (NL-Alert)", 2)]
    assert out[1]["end"].startswith("2026-12-24T20:07") and "3 messages" in out[1]["summary"] and out[1]["zone"]["p"]
    assert "Blijf uit" not in str(out)                                                  # message non recopié


def _s(**kw):
    return {"identifier": "POA-1-4", "title": {"title": "Fribourg : fumée toxique"}, "event": "Incendie", "severity": "severe", "allClear": False, "testAlert": False,
            "technicalTestAlert": False, "publisherName": "Canton de Fribourg", "description": {"description": "TEXTE"}, "contact": {"contact": "tel 000"},
            "areas": [{"description": {"description": "Fribourg"}, "polygons": [{"coordinates": [["46.80", "7.14"], ["46.82", "7.18"], ["46.79", "7.19"]]}], "circles": []}],
            "reference": "info@alertswiss.ch,POA-1-4,2026-12-25T16:07:09+02:00", **kw}


def test_alertswiss(ctx):
    data = {"alerts": [_s(), _s(allClear=True), _s(technicalTestAlert=True), _s(reference="x,y,2026-05-22T16:07:09+02:00"), _s(severity="unknown")]}
    out = alertswiss.parse(data, ctx)
    assert len(out) == 1 and out[0]["severity"] == 3 and out[0]["country"] == "CH" and out[0]["category"] == "infrastructure" and out[0]["zone"]["km"] <= 5
    assert "TEXTE" not in str(out) and "tel 000" not in str(out)


def test_reseaux_exclus():
    assert press.excluded_outlet({"outlet": "Facebook"}) and press.excluded_outlet({"outlet": "x", "site": "www.facebook.com"}) and press.excluded_outlet({"name": "x.com"})
    assert not press.excluded_outlet({"outlet": "Xinhua", "site": "xinhuanet.com"})
    assert press.clean_outlet("ABC News - Breaking News, Latest News and Videos") == "ABC News" and press.clean_outlet("Telegram · Conflict Intelligence Team") == "Telegram · Conflict Intelligence Team"
    assert press.clean_outlet("The Hindu (Inde)") == "The Hindu (Inde)"
    e = {"id": "x", "title": "Gunmen kill 5 in Kano market", "category": "attack", "tags": ["press"], "lat": 1, "lon": 1, "date": NOW.isoformat(), "sources": [{"name": "Facebook"}]}
    assert triage.verdict(e, NOW)[0] == "noise" and triage.verdict({**e, "sources": [{"name": "Facebook"}, {"name": "Punch"}]}, NOW)[0] == "ok"


def test_enregistres():
    assert all(REGISTRY[k] for k in ("jma_quake", "nl_alert", "alertswiss"))
