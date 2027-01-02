"""v0.194 : « pré-alerte » ou « situation en cours », et périmètre des plateaux et des scénarios (moteur réel, node)."""
import shutil

import pytest

from test_prealertes_zones_v0172 import NOW, ev, ind
from veille import coordination as C, coordination_bilan as B  # noqa: F401

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node absent")
VENT = {**ind("storm", 3), "kind": "prevision", "label": "Vigilance"}
DEGATS = {**ind("infrastructure", 2), "label": "Dégâts"}
DESKS = [{"id": "d1", "code": "HAB", "name": "Habitation France"}, {"id": "d2", "code": "HAB-ES", "name": "Habitation Espagne"}, {"id": "d3", "code": "AUTO", "name": "Auto"}]
ST = {"desk_alerts": {"d1": {"emails": ["fr@x.fr"], "countries": ["FR"], "mode": "auto"}, "d2": {"emails": ["es@x.fr"], "countries": ["ES"], "trade": "hab", "mode": "auto"}}}


def warn(country, lat, lon):
    return ev("w" + country, "storm", country, lat, lon, sev=3, source="Meteoalarm", tags=["warning"], title=f"Vigilance orange vent {country}")


def dmg(country, lat, lon):
    return ev("d" + country, "infrastructure", country, lat, lon, title=f"Toitures arrachées {country}")


def run(events, indicators=(VENT, DEGATS), st=ST, code="T"):
    p = {"code": code, "name": "Tempête", "family": "f", "threshold": 4, "window_h": 48, "indicators": list(indicators), "impacts": {"HAB": 60}}
    r = C.evaluate({"now": C._iso(NOW), "data": C._data({"events": events}), "desks": C.scoped_desks(st, DESKS), "patterns": [{**p, "zones": C.pattern_zones(st, code)}]})[0]
    return r, C.fresh(r)


def test_situation_en_cours_ou_prealerte():
    r, z = run([warn("FR", 48.8, 2.3), dmg("FR", 48.8, 2.3)])
    assert z[0]["stage"] == "pre" and C.signal_body("o", z[0])["title"].startswith("Pic attendu : Tempête · France")
    fort = {**DEGATS, "weight": 3.5}
    r, z = run([warn("FR", 48.8, 2.3), dmg("FR", 48.8, 2.3)], (VENT, fort))
    body = C.signal_body("o", z[0])
    assert z[0]["stage"] == body["evidence"]["stage"] == "now" and body["title"].startswith("Situation en cours : Tempête · France")
    for lang, kind, head in (("fr", "Situation en cours - ", "est en cours pour la zone"), ("en", "Ongoing situation - ", "situation is ongoing in the")):
        subject, text, html = C.email_content({"name": "O"}, C.focus(z[0]), "l", None, lang=lang)
        assert subject.startswith(kind) and head in text and kind[:-3] in html


def test_un_centre_par_pays_meme_metier():
    r, z = run([warn("ES", 40.4, -3.7), dmg("ES", 40.4, -3.7), warn("FR", 48.8, 2.3), dmg("FR", 48.8, 2.3)])
    assert {x["zones"][0]["country"]: [i["desk"] for i in x["impacts"]] for x in z} == {"ES": ["HAB-ES"], "FR": ["HAB"]}
    lists = {x["zones"][0]["country"]: [n for _, n, _ in C.mailing_lists(ST, x, DESKS)] for x in z}
    assert lists == {"ES": ["Habitation Espagne"], "FR": ["Habitation France"]}
    r, z = run([warn("KZ", 43.2, 76.9), dmg("KZ", 43.2, 76.9)])
    assert z and z[0]["impacts"] == [] and C.mailing_lists(ST, z[0], DESKS) == []       # aucun plateau Habitation au Kazakhstan


def test_plateau_sans_zone_reste_partout():
    st = {"desk_alerts": {"d1": {"emails": ["fr@x.fr"]}}}
    assert [i["desk"] for i in run([warn("KZ", 43.2, 76.9), dmg("KZ", 43.2, 76.9)], st=st)[1][0]["impacts"]] == ["HAB"]


def test_scenario_limite_a_des_zones():
    st = {**ST, "pattern_zones": {"T": {"regions": [], "countries": ["fr"]}}}
    assert C.pattern_zones(st, "T") == ["FR"] and "FR" in C.effective_watch(st, DESKS)
    assert run([warn("KZ", 43.2, 76.9), dmg("KZ", 43.2, 76.9)], st=st)[1] == []
    assert run([warn("FR", 48.8, 2.3), dmg("FR", 48.8, 2.3)], st=st)[1]
