"""Hausses apprises nourries par le bilan des anticipations (v0.73) : même calcul pour la page, le back-office et le robot."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="node absent")
DESKS = [{"id": "d1", "code": "HAB"}, {"id": "d2", "code": "AUTO"}]


def merge(learned, signals):
    js = ("const A=require(process.argv[1]);const i=JSON.parse(process.argv[2]);"
          "process.stdout.write(JSON.stringify(A.mergeLearned(i.learned,i.signals,i.desks)))")
    out = subprocess.run([NODE, "-e", js, str(ROOT / "docs" / "coordination-anticipation.js"),
                          json.dumps({"learned": learned, "signals": signals, "desks": DESKS})],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def sig(family, hab, facts="confirme", verdict="confirme", effect="demande"):
    return {"family": family, "evidence": {"pattern": "X", "effect": effect, "outcome": {
        "verdict": verdict, "effect": effect, "facts": {"status": facts}, "desks": {"HAB": {"observed": hab} if hab is not None else None}}}}


def test_mesures_seules_des_3_cas():
    rows = merge([], [sig("Demande · tempête", 40), sig("Demande · tempête", 60)])
    assert rows == [{"family": "Demande · tempête", "desk_id": "d1", "n": 2, "median_uplift": 50, "cases": 0, "measured": 2}]
    rows = merge([], [sig("Demande · tempête", x) for x in (40, 60, 90)])
    assert rows[0]["n"] == 3 and rows[0]["median_uplift"] == 60


def test_fausses_alertes_capacite_et_sans_preuve_ignorees():
    sigs = [sig("F", 5, facts="non"),                          # l'événement n'a pas eu lieu : rien à apprendre
            sig("F", 80, effect="capacite"),                   # baisse de moyens : pas une hausse de demande
            sig("F", 2, facts="inconnu", verdict="non"),       # ni preuve ni hausse mesurée
            sig("F", None),                                    # KPI absents
            sig(None, 70)]                                     # sans famille
    assert merge([], sigs) == []
    kept = merge([], [sig("F", 30, facts="inconnu", verdict="faible")])
    assert kept[0]["measured"] == 1 and kept[0]["median_uplift"] == 30


def test_mesures_et_dossiers_combines():
    learned = [{"family": "F", "desk_id": "d1", "n": 4, "median_uplift": 100},
               {"family": "G", "desk_id": "d2", "n": 3, "median_uplift": 20}]
    rows = {r["family"]: r for r in merge(learned, [sig("F", 20), sig("F", 900)])}   # 900 % plafonné à 500
    assert rows["F"] == {"family": "F", "desk_id": "d1", "n": 6, "median_uplift": 100, "cases": 4, "measured": 2}
    assert rows["G"]["cases"] == 3 and rows["G"]["measured"] == 0 and rows["G"]["median_uplift"] == 20
    rows = {r["family"]: r for r in merge(learned, [sig("F", 10)] * 6)}
    assert rows["F"]["median_uplift"] == 10 and rows["F"]["n"] == 10   # 6 mesures à +10 % l'emportent sur 4 dossiers à +100 %


def test_robot_utilise_les_hausses_mesurees():
    """tools/anticipation_eval.js (robot) : la hausse projetée vient des bilans dès 3 mesures."""
    pat = {"code": "T", "name": "Tempête", "family": "Demande · tempête", "impacts": {"HAB": 25}, "indicators": [], "threshold": 4}
    desks = [{"id": "d1", "code": "HAB", "name": "Habitation", "active": True, "base_capacity": 60}]
    base = {"now": "2026-12-15T00:00:00Z", "data": {}, "calendar": {}, "patterns": [pat], "desks": desks, "learned": []}
    run = lambda extra: json.loads(subprocess.run([NODE, str(ROOT / "tools" / "anticipation_eval.js")],  # noqa: E731
                                                  input=json.dumps({**base, **extra}), capture_output=True, text=True,
                                                  check=True).stdout)["results"][0]["impacts"][0]
    assert run({})["uplift"] == 25 and run({})["learned"] == 0
    got = run({"measured": [sig("Demande · tempête", x) for x in (50, 70, 90)]})
    assert got["uplift"] == 70 and got["learned"] == 3
