"""v0.195 : petites localités nommées par l'IA, capitale citée comme gouvernement et non comme lieu."""
import io
import zipfile

import pytest

from veille import admin1, geo, press, press_lieux


def _row(name, alts, lat, lon, iso):
    f = ["1", name, name, alts, str(lat), str(lon), "P", "PPL", iso] + [""] * 5 + ["900"]
    return "\t".join(f)


@pytest.fixture
def gaz(tmp_path, monkeypatch):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("cities500.txt", "\n".join([
            _row("Doka", "Doka,Dawkah", 13.52, 35.77, "SD"),
            _row("Hampi", "Hampi", 15.33, 76.46, "IN"),
            _row("Rampur", "", 28.8, 79.0, "IN"), _row("Rampur", "", 22.1, 82.5, "IN")]))
    calls = []

    class R:
        content = buf.getvalue()
    monkeypatch.setattr(press_lieux, "GEONAMES_DIR", tmp_path)
    monkeypatch.setattr(press.http, "get", lambda url, **k: calls.append(url) or R)
    monkeypatch.setitem(admin1._cache, "IN", [("chhattisgarh", "Chhattisgarh", 21.3, 82.0)])
    monkeypatch.setitem(admin1._cache, "SD", [])
    g = press.Gazetteer(None, log=lambda *_: None)
    g.ready, g.calls = True, calls
    g.locate = lambda *a, **k: None
    return g


def _loc(gaz, place, iso, title="Clash leaves two dead", snippet=""):
    return press.ai_location({"place": place}, {"title": title, "snippet": snippet}, iso, "security", gaz, None)


def test_petite_localite(gaz):
    assert _loc(gaz, "Hampi", "IN")["lat"] == 15.33
    k = _loc(gaz, "Dawkah, Gedaref", "SD")
    assert (k["place"], k["precision"], k["geo_from"]) == ("Doka", "city", "localite")
    assert len(gaz.calls) == 1   # téléchargé une seule fois


def test_homonymes(gaz):
    assert "lat" not in _loc(gaz, "Rampur", "IN")   # deux Rampur éloignés : aucun choix au hasard
    assert _loc(gaz, "Rampur", "IN", title="Clash in Rampur, Chhattisgarh")["lat"] == 22.1
    assert "lat" not in _loc(gaz, "Hampi", "SD")    # jamais dans un autre pays


def test_hors_ligne(gaz, monkeypatch):
    def boom(*a, **k):
        raise OSError("hors ligne")
    monkeypatch.setattr(press.http, "get", boom)
    assert _loc(gaz, "Hampi", "IN") == {"country": "IN"}


def test_capitale_gouvernement(monkeypatch):
    monkeypatch.setitem(geo._CAPITALS, "c", {"IQ": ("Baghdad", 33.3, 44.4)})
    monkeypatch.setitem(admin1._cache, "IQ", [("baghdad", "Baghdad", 33.3, 44.4), ("basra", "Basra", 30.5, 47.8)])
    f = lambda t: admin1.find(t, "IQ", None)
    assert f("Baghdad says 13 drones targeted Iraqi oil tankers in its waters") is None
    assert f("The aim was to pressure Baghdad over curbs on Tehran") is None
    assert f("Baghdad says drones hit tankers off Basra on Friday")["place"] == "Basra"
    assert f("Five killed in explosion in Baghdad on Friday")["place"] == "Baghdad"
    assert f("Baghdad")["place"] == "Baghdad"


def test_reponse_coupee_comptee(monkeypatch):
    """Réponse de l'IA coupée en plein milieu : l'appel reste compté et les fiches entières sont gardées."""
    from veille import ai
    text = '[{"i": 1, "relevant": true, "category": "flood", "severity": 2, "country": "FR"}, {"i": 2, "relev]'
    monkeypatch.setattr(ai.http, "post_json", lambda *a, **k: {"content": [{"type": "text", "text": text}], "usage": {"input_tokens": 9}})
    out, usage = ai.ask([{"title": "a"}, {"title": "b"}], {"model": "claude-haiku-5-5"}, "k")
    assert usage == {"input_tokens": 9} and out[0]["country"] == "FR" and out[1] is None
