"""v0.203 : bilans humains chiffrés, rapports de la Croix-Rouge (IFRC GO) et cartes satellite (Copernicus EMS). Réponses au format lu
en direct le 26/12/2026 ; la séance n'accède pas aux API depuis le terminal."""
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from veille import bilan_humain as B
from veille import portee
from veille.connectors import REGISTRY, cems, ifrc_go
from veille.dedupe import dedupe
from veille.geo import Countries

NOW = datetime(2026, 12, 26, 12, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def ctx():
    return SimpleNamespace(now=NOW, countries=Countries(), log=lambda *_: None)


@pytest.mark.parametrize("titre, attendu", [
    ("Pakistan Funeral Blast Kills 13, Injures Dozens in Khyber", (13, None)),     # « des dizaines » n'est pas un chiffre
    ("14 killed, 32 injured in explosion during funeral prayers", (14, 32)),
    ("Three injured, five killed in Kabul", (5, 3)),
    ("Un muerto y dos heridos en una balacera", (1, 2)),
    ("Séisme : le bilan s'élève à 1 200 morts", (1200, None)),
    ("Israeli strikes kill 3, wound 12 in Gaza", (3, 12)),
    ("Explosion in Damascus kills three and wounds seven in Syria", (3, 7)),        # v0.206 : « and » n'est pas « an »
    ("Zehn Verletzte bei Explosion", (None, 10)),
    ("22,000 killed since war began", (None, None)),                               # cumul
    ("Homicides: 45 muertos en lo que va del año", (None, None)),
    ("A 36-year-old man killed in Lyon", (None, None)),                            # âge
    ("Drought claims eight cattle, threatens family livelihood", (None, None)), ("Storm kills 200 sheep and two shepherds", (None, None)),   # bêtes
    ("254 civilians killed by shelling in twenty days", (None, None)),              # cumul sur vingt jours
    ("Flood leaves 40 homeless", (None, None)), ("Killed in 1998", (None, None)),
    ("Four earthquakes killed no one", (None, None)), ("Police arrest 12 after two killed", (2, None))])
def test_lecture_des_bilans(titre, attendu):
    assert B.read(titre) == attendu


def _press(i, titre, name, **kw):
    return {"id": f"press-{i}", "source": "Press", "title": titre, "tags": ["press"], "sources": [{"name": name, "title": titre, "url": f"https://x.org/{i}"}], **kw}


def test_sources_divergentes_et_source_officielle():
    e = _press(1, "Blast kills 13", "A")
    e["sources"] += [{"name": "B", "title": "27 dead in blast", "url": "https://x.org/b"}, {"name": "C", "title": "Pakistan mourns", "url": ""}]
    t = B.of(e)
    assert (t["dead"], t["lo"], t["hi"], t["n"], t["by"]) == (27, 13, 27, 2, "B")
    e["impact"] = {"dead": 25, "injured": 50, "by": "IFRC GO", "url": "https://go.ifrc.org/field-reports/1"}
    t = B.of(e)
    assert t["official"] and t["dead"] == 25 and (t["lo"], t["hi"]) == (25, 27) and t["by"] == "IFRC GO"
    assert B.of(_press(2, "Several killed in clashes", "A")) is None      # rien d'écrit : rien d'inventé


def test_fourchette_sans_les_bilans_partiels():
    e = _press(1, "Rains kill at least 115 in Kinshasa", "A")
    e["sources"] += [{"name": "B", "title": "One dead in Kinshasa floods", "url": ""}]
    t = B.of(e)
    assert t["dead"] == 115 and "lo" not in t      # « 1–115 » laisserait croire à un désaccord


def _report(**kw):
    return {"id": 18743, "event": 8220, "visibility": 3, "status": 9, "is_covid_report": False, "start_date": "2026-12-23T00:00:00Z",
            "report_date": "2026-12-25T23:19:54.023219Z", "dtype_details": {"id": 12, "name": "Flood"}, "countries_details": [{"iso": "CD"}],
            "districts_details": [{"name": "Kinshasa"}], "num_dead": 17, "num_injured": 293, "num_affected": 129414, "gov_num_dead": None,
            "title": "TEXTE PROTÉGÉ", "description": "TEXTE PROTÉGÉ", "contacts": [{"name": "Personne Réelle", "email": "p@exemple.org"}], **kw}


def test_ifrc_go_garde_les_faits_pas_les_textes(ctx):
    data = {"results": [_report(), _report(id=2), _report(id=3, event=9, visibility=1), _report(id=4, event=10, num_dead=None, num_injured=None, num_affected=None),
                        _report(id=5, event=11, countries_details=[{"iso": "CD"}, {"iso": "CG"}]), _report(id=6, event=12, start_date="2026-09-01T00:00:00Z"),
                        _report(id=7, event=13, num_dead=2, gov_num_dead=10)]}
    out = ifrc_go.parse(data, ctx)
    assert [e["id"] for e in out] == ["ifrc_go-8220", "ifrc_go-13"]       # doublon, non public, sans chiffre, régional et ancien écartés
    e = out[0]
    assert e["country"] == "CD" and e["category"] == "flood" and e["severity"] == 3 and e["impact"]["dead"] == 17
    assert "17 morts" in e["title"] and "129 414 personnes touchées" in e["title"]
    assert out[1]["impact"]["dead"] == 10 and out[1]["impact"]["who"]["dead"] == "gouvernement"
    assert "PROTÉGÉ" not in str(out) and "Personne" not in str(out) and "exemple.org" not in str(out)
    assert B.of(e)["official"]


INFO = {"code": "EMSR939", "countries": ["Ecuador"], "eventTime": "2026-12-04T22:00:00", "name": "Flood in Manabi, Ecuador", "centroid": "POINT (-80.408174 -0.585691)",
        "category": "Flood", "lastUpdate": "2026-12-21T09:42:24.567940", "gdacsId": "FL1104167"}
DETAIL = {"aois": [{"name": "San Vicente", "extent": "POLYGON ((-80.4218 -0.6180, -80.4218 -0.5587, -80.3318 -0.5587, -80.3318 -0.6180, -80.4218 -0.6180))"}],
          "stats": {"Roads [km]": 50, "max_extent": 810, "Population [No.]": 6500, "Built-up area [ha]": "-", "Identified buildings [No.]": 299}}


def test_copernicus_contour_et_degats(ctx):
    e = cems.to_event(INFO, DETAIL, ctx.countries)
    assert e["id"] == "copernicus_ems-EMSR939" and e["country"] == "EC" and e["severity"] == 3
    assert e["impact"] | {} == {"ha": 810, "buildings": 299, "roads_km": 50, "affected": 6500, "by": "Copernicus EMS", "at": e["impact"]["at"], "url": e["url"]}
    r = portee.initial(e)
    assert r["basis"] == "official" and 4 <= r["km"] <= 9 and portee.covers({**e, "reach": r}, -0.59, -80.38)
    bare = cems.to_event(INFO, None, ctx.countries)          # détail en échec : la fiche reste, sans contour ni chiffre
    assert "zone" not in bare and "impact" not in bare


def test_fusion_garde_contour_et_bilan(ctx):
    a = cems.to_event(INFO, DETAIL, ctx.countries)
    b = ifrc_go.parse({"results": [_report(event=7, start_date="2026-12-05T00:00:00Z", countries_details=[{"iso": "EC"}], districts_details=[])]}, ctx)[0]
    b["lat"], b["lon"] = -0.6, -80.4
    out = dedupe([a, b])
    assert len(out) == 1 and out[0]["zone"]["km"] and out[0]["impact"]["dead"] == 17 and out[0]["impact"]["buildings"] == 299
    assert "IFRC GO" in out[0]["impact"]["by"] and "Copernicus EMS" in out[0]["impact"]["by"]


def test_enregistres():
    assert REGISTRY["cems"] is cems and REGISTRY["ifrc_go"] is ifrc_go
