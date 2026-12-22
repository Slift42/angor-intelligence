"""v0.134 : les plateaux suivent les risques de la matrice Angor, en familles et en bundles réutilisables."""
import json
import shutil
import subprocess
from pathlib import Path

from veille import coordination, model

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


def _risks_js():
    code = ("global.window={};require(process.argv[1]);const R=window.AngorRisks;"
            "process.stdout.write(JSON.stringify({risks:R.RISKS,fams:R.FAMILIES,"
            "exp:R.expand({risk_families:[{id:'rf1',risks:['cyber','crime']}],risk_bundles:[{id:'b1',families:['angor:health','rf1'],risks:['storm']}]},"
            "{bundles:['b1'],risks:['flood']})}))")
    return json.loads(subprocess.run([NODE, "-e", code, str(ROOT / "docs" / "coordination-risks.js")], capture_output=True, text=True,
                                     check=True).stdout)


def test_catalogue_suit_la_matrice_angor():
    if not NODE:
        return
    d = _risks_js()
    assert set(d["risks"]) == set(model.CATEGORIES) - {"other"}
    for k, r in d["risks"].items():
        assert r["fr"] == model.CATEGORIES[k]["fr"] and r["en"] == model.CATEGORIES[k]["en"], k
        assert r["g"] == model.CATEGORIES[k]["group"] and len(r["d_fr"]) > 40 and len(r["d_en"]) > 30, k
    assert [f["id"] for f in d["fams"]] == [f"angor:{g}" for g in model.GROUPS]
    assert d["exp"] == coordination.expand_risks(
        {"risk_families": [{"id": "rf1", "risks": ["cyber", "crime"]}],
         "risk_bundles": [{"id": "b1", "families": ["angor:health", "rf1"], "risks": ["storm"]}]}, {"bundles": ["b1"], "risks": ["flood"]})
    assert set(d["exp"]) == {"crime", "storm", "flood", "health", "cyber"}


DESKS = [{"id": "d1", "code": "HAB", "name": "Habitation"}, {"id": "d2", "code": "SUR", "name": "Sûreté"}]
ST = {"risk_bundles": [{"id": "b1", "name": "Sûreté", "families": ["angor:security"], "risks": ["unrest"]}],
      "desk_alerts": {"d1": {"emails": ["hab@x.fr"], "mode": "pick", "risks": ["storm"], "impact": False},
                      "d2": {"emails": ["sur@x.fr"], "mode": "pick", "bundles": ["b1"], "impact": True}}}


def test_envoi_selon_les_risques_suivis():
    greve = {"code": "GREVE", "risks": ["unrest"], "countries": ["FR"], "impacts": [{"desk_id": "d1", "peak": 80, "uplift": 40}]}
    tempete = {"code": "TEMPETE", "risks": ["storm"], "countries": ["FR"], "impacts": [{"desk_id": "d2", "peak": 50, "uplift": 20}]}
    assert [x[0] for x in coordination.mailing_lists(ST, greve, DESKS)] == ["d2"]          # HAB ne suit pas les troubles, impact refusé
    assert [x[0] for x in coordination.mailing_lists(ST, tempete, DESKS)] == ["d1", "d2"]  # SUR : impact annoncé sur lui accepté
    assert coordination.desk_profile(ST, "d2")["risks"] == ["armed_conflict", "attack", "terrorism", "crime", "unrest"]


def test_moteur_donne_les_risques_du_scenario():
    if not NODE:
        return
    code = ("const A=require(process.argv[1]);const P=A.DEFAULT_PATTERNS;const by=c=>P.find(p=>p.code===c);"
            "process.stdout.write(JSON.stringify({g:A.patternRisks(by('GREVE')),f:A.patternRisks(by('FEU_HAB')),"
            "d:A.patternRisks(by('DEPARTS'),[{items:[{origin:'event',category:'attack'}]}])}))")
    out = json.loads(subprocess.run([NODE, "-e", code, str(ROOT / "docs" / "coordination-anticipation.js")], capture_output=True, text=True,
                                    check=True).stdout)
    assert out == {"g": ["unrest"], "f": ["wildfire"], "d": ["attack"]}
    assert "risks: A.patternRisks(p, r.zones.length" in (ROOT / "tools" / "anticipation_eval.js").read_text(encoding="utf-8")


def test_infobulle_de_chaque_risque():
    tips = (ROOT / "docs" / "coordination-tips.js").read_text(encoding="utf-8")
    assert "[data-tip-key]" in tips and "key.startsWith('risk:')" in tips
    admin = (ROOT / "docs" / "coordination-admin.js").read_text(encoding="utf-8")
    assert "'risk:' + k" in admin and 'data-tip-key="risk:' in admin
    for page in ("coordination-admin.html", "coordination.html"):
        assert "coordination-risks.js?v=" in (ROOT / "docs" / page).read_text(encoding="utf-8")
