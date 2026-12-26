"""v0.204 : cendres volcaniques (SIGMET), crues anglaises, protection civile allemande, et lecture des flux selon le besoin.
Réponses au format lu en direct le 26/12/2026."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from veille import portee
from veille.connectors import REGISTRY, de_mowas, outlet_feeds, sigmet_cendres, uk_floods
from veille.geo import Countries

NOW = datetime(2026, 12, 25, 21, 0, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def ctx():
    return SimpleNamespace(now=NOW, countries=Countries(), log=lambda *_: None, state={})


def _va(series, coords, **kw):
    return {"firName": "SEFG GUAYAQUIL", "validTimeFrom": 1798228020, "validTimeTo": 1798249620, "seriesId": series, "hazard": "VA", "qualifier": "ERUPTION MT SANGAY",
            "top": 22000, "dir": "SW", "spd": "5", "coords": [{"lat": a, "lon": o} for a, o in coords], "rawSigmet": "VA ERUPTION MT SANGAY PSN S0200 W07820\nVA CLD OBS", **kw}


def test_cendres_une_fiche_par_volcan(ctx):
    obs, fcst = [(-2, -78.333), (-2.117, -78.467), (-2.033, -78.517)], [(-1.817, -78.283), (-1.883, -78.133), (-2.017, -78.333)]
    data = [_va("4", obs), _va("4F", fcst), _va("5", obs, hazard="TS"), _va("6", obs, qualifier="ERUPTION MT IBU", validTimeTo=1),
            _va("7", obs, qualifier="CLD MT VOLCAN PURACE", rawSigmet="CNL SIGMET 3")]
    out = sigmet_cendres.parse(data, ctx)
    assert len(out) == 1                                            # orage, avis expiré et avis annulé écartés
    e = out[0]
    assert "Sangay" in e["title"] and "niveau 220" in e["title"] and e["severity"] == 2 and e["country"] == "EC"
    assert (e["lat"], e["lon"]) == (-2.0, -78.333) and len(e["zone"]["p"]) == 2 and e["zone"]["km"] < 40
    assert "6 706 m" in e["summary"] and portee.initial(e)["basis"] == "official"


FLOOD = {"description": "South Hayling and South Eastoke seafront", "floodArea": {"county": "Hampshire", "riverOrSea": "The Solent"}, "floodAreaID": "065FWC1602", "isTidal": True,
         "message": "TEXTE LONG", "severity": "Flood warning", "severityLevel": 2, "timeMessageChanged": "2026-12-25T16:30:00", "timeSeverityChanged": "2026-12-23T16:11:00"}
GEO = {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [[[-1.009, 50.786], [-1.012, 50.786], [-1.0, 50.78], [-0.99, 50.783], [-1.009, 50.786]]]}}]}


def test_crues_anglaises(ctx, monkeypatch):
    calls = []

    def get(url, **kw):
        calls.append(url)
        return GEO if url.endswith("/polygon") else {"items": [FLOOD, {**FLOOD, "floodAreaID": "X", "severityLevel": 3}]}
    monkeypatch.setattr(uk_floods.http, "get_json", get)
    out = uk_floods.fetch({}, ctx)
    assert len(out) == 1 and out[0]["severity"] == 2 and out[0]["country"] == "GB" and out[0]["zone"]["p"] and "submersion marine" in out[0]["summary"]
    assert "TEXTE LONG" not in str(out)
    uk_floods.fetch({}, ctx)
    assert sum(u.endswith("/polygon") for u in calls) == 1           # contour gardé en mémoire
    assert uk_floods.to_event(FLOOD, None, NOW) is None              # sans contour, pas de position inventée


def _mow(titre, **kw):
    return {"id": "mow.DE-BW-S-SE018-20261225-18-000", "startDate": "2026-12-25T13:22:40+01:00", "expiresDate": None, "severity": "Severe", "type": "Alert", "i18nTitle": {"de": titre}, **kw}


def test_protection_civile_allemande(ctx):
    r = uk_floods.rings_of(GEO)
    e = de_mowas.to_event(_mow("Großbrand mit starker Rauchentwicklung in Reute"), r, ctx)
    assert e["category"] == "infrastructure" and e["severity"] == 3 and e["place"] == "Bade-Wurtemberg" and e["lang"] == "de" and e["zone"]["km"]
    for w in (_mow("Entwarnung: Großbrand"), _mow("Großbrand", type="Cancel"), _mow("Großbrand", expiresDate="2026-12-25T14:00:00+01:00"), _mow("Informationsveranstaltung"),
              _mow("Verunreinigung des Trinkwassers", severity="Minor", startDate="2026-12-01T10:00:00+01:00")):
        assert de_mowas.to_event(w, r, ctx) is None
    assert de_mowas.category("Entschärfung einer Weltkriegsbombe") == "infrastructure" and de_mowas.category("Verunreinigung des Trinkwassers") == "health"


def _rss(hours):
    items = "".join(f"<item><title>t{h}</title><link>https://x.org/{h}</link><pubDate>{(NOW - timedelta(hours=h)):%a, %d %b %Y %H:%M:%S} +0000</pubDate></item>" for h in hours)
    return f"<rss><channel>{items}</channel></rss>".encode()


def test_flux_qui_deborde():
    last = NOW - timedelta(hours=3)
    assert outlet_feeds.overflow(_rss([0.1, 0.5, 1, 1.5, 2]), last, 30) is True        # l'article le plus ancien est plus récent que la dernière lecture
    assert outlet_feeds.overflow(_rss([0.1, 0.5, 1, 2, 8]), last, 30) is False
    assert outlet_feeds.overflow(_rss([0.1, 0.5, 1, 1.5, 2]), None, 30) is False       # première lecture


def test_pays_mal_couverts_lus_a_chaque_fois():
    feeds = [("BF", "a", "bf.org"), ("ML", "b", "ml.org")] + [("FR", "x", f"fr{i}.org") for i in range(10)]
    mem = {r[2]: {"f": "u"} for r in feeds}
    mem["fr7.org"]["o"] = 1
    b1, c1, n1 = outlet_feeds.choose(feeds, mem, 0, 6, {"BF", "ML"}, 4)
    b2, _, _ = outlet_feeds.choose(feeds, mem, c1, 6, {"BF", "ML"}, 4)
    first = {"bf.org", "ml.org", "fr7.org"}
    assert n1 == 3 and first <= {r[2] for r in b1} and first <= {r[2] for r in b2}
    assert len({r[2] for r in b1}) == 6 and not ({r[2] for r in b1} & {r[2] for r in b2}) - first      # les autres tournent, sans doublon
    many = [("BF", "a", f"b{i}.org") for i in range(9)]
    mem = {r[2]: {"f": "u", "r": f"2026-12-2{i}"} for i, r in enumerate(many)}
    assert [r[2] for r in outlet_feeds.choose(many, mem, 0, 3, {"BF"}, 3)[0]] == ["b0.org", "b1.org", "b2.org"]     # le plus anciennement lu d'abord


def test_enregistres():
    assert REGISTRY["sigmet_cendres"] is sigmet_cendres and REGISTRY["uk_floods"] is uk_floods and REGISTRY["de_mowas"] is de_mowas
