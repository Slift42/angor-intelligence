"""v0.199 : régions françaises dans le périmètre d'un plateau, essai d'un périmètre (mêmes règles que le robot)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from veille import coordination as C
from veille import coordination_events as E

ROOT = Path(__file__).resolve().parents[1]
QUIMPER, LILLE = {"lat": 48.0, "lon": -4.1}, {"lat": 50.6, "lon": 3.06}


def _node(body):
    js = (f"globalThis.window=globalThis;require({json.dumps(str(ROOT / 'docs/coordination-zones.js'))});require({json.dumps(str(ROOT / 'docs/coordination-anticipation.js'))});"
          f"const A=AngorAnticipation;console.log(JSON.stringify((()=>{{{body}}})()));")
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)


def test_region_d_une_position():
    assert C.fr_region(48.0, -4.1) == "FR-BRE" and C.fr_region(41.9, 8.7) == "FR-COR" and C.fr_region(40.4, -3.7) is None


def test_perimetre():
    f = C.in_scope
    assert f([], ["FR"]) and f(["FR"], ["FR"], ["FR-HDF"])
    assert f(["FR-BRE"], ["FR"], ["FR-BRE", "FR-PDL"]) and not f(["FR-BRE"], ["FR"], ["FR-HDF"])
    assert f(["FR-BRE"], ["FR"], ["FR-*"])                 # grève nationale : toutes les régions
    assert not f(["FR-BRE"], ["ES"], []) and f(["FR-BRE", "ES"], ["ES"], [])


def test_profil_et_pays_suivis():
    st = {"watch_countries": ["ES"], "desk_alerts": {"d": {"countries": ["fr-bre", "FR-1", "x"]}}}
    assert C.desk_profile(st, "d")["countries"] == ["FR-BRE"]
    assert C.effective_watch(st, [{"id": "d"}]) == ["ES", "FR"]


def test_alertes_evenements_par_region():
    st = {"desk_alerts": {"d": {"mode": "pick", "risks": ["storm"], "emails": ["a@b.fr"], "countries": ["FR-BRE"], "events": {"on": True, "min_sev": 3}}}}
    who = lambda **k: bool(E.desks_for({"category": "storm", "severity": 3, "country": "FR", "precision": "city", **k}, st, [{"id": "d", "code": "HAB"}], C.desk_profile))
    assert who(**QUIMPER) and not who(**LILLE) and who(**{**LILLE, "precision": "country"}) and not who(country="ES", lat=40.4, lon=-3.7)


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_moteur_et_robot_d_accord():
    cases = [[["FR-BRE"], ["FR"], ["FR-BRE"]], [["FR-BRE"], ["FR"], ["FR-HDF"]], [["FR-BRE"], ["FR"], ["FR-*"]], [["FR-BRE"], ["ES"], []], [[], ["FR"], []], [["ES"], ["FR"], ["FR-HDF"]]]
    js = _node(f"return {json.dumps(cases)}.map(([z,c,f])=>A.covered({{countries:z}},c,f))")
    assert js == [C.in_scope(*c) for c in cases]
    assert _node("return [A.frRegion(48,-4.1),A.frRegions([{origin:'event',country:'FR',lat:50.6,lon:3.06,precision:'city'}]),A.frRegions([{origin:'calendar',country:'FR'}]),A.frRegions([{origin:'event',country:'ES'}])]") \
        == ["FR-BRE", ["FR-HDF"], ["FR-*"], []]


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_essai_d_un_perimetre():
    sig = lambda i, p, pt: {"id": i, "evidence": {"pattern": p, "countries": ["FR"], "indicators": [{"items": [{"origin": "event", "category": "storm", "country": "FR", "precision": "city", **pt}]}]}}
    data = {"signals": [sig("bre", "T", QUIMPER), sig("hdf", "T", LILLE), sig("autre", "AUTRE", QUIMPER)],
            "patterns": [{"code": "T", "impacts": {"HAB": 60}, "indicators": [{"categories": ["storm"]}]}, {"code": "AUTRE", "impacts": {"TRAV": 10}, "indicators": []}],
            "events": [{"id": "e1", "category": "storm", "severity": 3, "country": "FR", **QUIMPER}, {"id": "e2", "category": "storm", "severity": 3, "country": "FR", **LILLE},
                       {"id": "e3", "category": "storm", "severity": 2, "country": "FR", **QUIMPER}]}
    run = lambda d: _node(f"const r=A.replay({json.dumps(d)},{json.dumps(data)});return [r.pre.map(x=>x.id),r.evt.map(x=>x.id)]")
    assert run({"code": "HAB-BZH", "trade": "HAB", "mode": "auto", "countries": ["FR-BRE"]}) == [["bre"], []]
    assert run({"code": "X", "mode": "pick", "risks": ["storm"], "impact": False, "countries": ["FR-BRE"], "events": {"on": True, "min_sev": 3}}) == [["bre", "autre"], ["e1"]]
    assert run({"code": "HAB", "mode": "auto", "countries": []}) == [["bre", "hdf"], []]
