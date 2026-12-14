"""OMS (Disease Outbreak News), v0.70 : un bulletin qui cite plusieurs pays n'est plus ignoré."""
from datetime import datetime, timezone
from types import SimpleNamespace

from veille import geo
from veille.connectors import who_don

C = geo.Countries()


def test_noms_composes_et_listes():
    iso = lambda n: [i["iso2"] for i in who_don.countries_in(C, n)[0]]  # noqa: E731
    assert iso("Democratic Republic of the Congo, Kenya and Nigeria") == ["CD", "KE", "NG"]
    assert iso("Bosnia and Herzegovina") == ["BA"] and iso("Chad & Sudan") == ["TD", "SD"]
    assert iso("Côte d’Ivoire") == ["CI"] and iso("the United Republic of Tanzania") == ["TZ"]
    assert iso("Uganda (update)") == ["UG"] and iso("Kingdom of Saudi Arabia") == ["SA"]
    assert who_don.countries_in(C, "Multi-country") == ([], ["Multi-country"])


def test_un_evenement_par_pays(monkeypatch):
    data = {"value": [
        {"DonId": "2026-DON600", "Title": "Ebola disease - Democratic Republic of the Congo, Kenya and Nigeria",
         "PublicationDateAndTime": "2026-12-10T10:00:00Z", "UrlName": "2026-DON600"},
        {"DonId": "2026-DON601", "Title": "Cholera – Haiti", "PublicationDateAndTime": "2026-12-11T10:00:00Z"},
        {"DonId": "2026-DON602", "Title": "Mpox - Multi-country", "PublicationDateAndTime": "2026-12-11T10:00:00Z"}]}
    monkeypatch.setattr(who_don.http, "get_json", lambda *a, **k: data)
    logs = []
    ctx = SimpleNamespace(countries=C, now=datetime(2026, 12, 12, tzinfo=timezone.utc), log=logs.append)
    ev = who_don.fetch({}, ctx)
    assert [(e["id"], e["country"]) for e in ev] == [("who-2026-DON600-CD", "CD"), ("who-2026-DON600-KE", "KE"),
                                                      ("who-2026-DON600-NG", "NG"), ("who-2026-DON601", "HT")]
    assert ev[0]["severity"] == 3 and ev[3]["severity"] == 3
    assert len(logs) == 1 and "Multi-country" in logs[0] and "(ignoré)" in logs[0]
