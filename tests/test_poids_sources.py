"""Pondération apprise des sources (v0.71) : recoupements et démentis, sans décision de l'analyste."""
from datetime import datetime, timedelta, timezone

import pytest

from veille import quality, risk

NOW = datetime(2026, 12, 15, 12, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _propre():
    yield
    quality._WEIGHT.clear()
    quality._AUTO_ADJ.clear()


def ev(i, site, status="alone", days=10, **kw):
    e = {"id": f"e{i}", "source": "Presse", "date": (NOW - timedelta(days=days)).isoformat(), "category": "unrest",
         "severity": 3, "country": "FR", "sources": [{"name": site.title(), "site": site}], "tags": [], "confidence": "medium"}
    if status == "corr":
        e["corroboration"] = {"independent": 2}
    elif status == "contra":
        e["disputed"] = {"title": "Démenti"}
    return {**e, **kw}


def test_poids_selon_l_historique():
    assert quality.weight_for(10, 0, 9) == 1.0              # trop peu de fiches : on ne juge pas
    assert quality.weight_for(20, 2, 8) == 0.5 and quality.weight_for(20, 5, 3) == 0.75
    assert quality.weight_for(30, 20, 1) == 1.15
    assert quality.weight_for(30, 0, 0) == 1.0              # presse locale, seule sur ses sujets : neutre


def test_apprentissage_et_effet_sur_la_note():
    evs = ([ev(i, "rumeurs.example", "contra" if i < 8 else "alone") for i in range(20)]
           + [ev(100 + i, "solide.example", "corr" if i < 15 else "alone") for i in range(25)]
           + [ev(200 + i, "local.example") for i in range(30)]
           + [ev(300 + i, "rumeurs.example", "contra", days=1) for i in range(30)]   # trop récentes : pas encore jugées
           + [ev(400, "usgs", "contra", source="USGS")])
    table = quality.learn_auto(evs, NOW)
    assert table["rumeurs.example"]["n"] == 20 and table["rumeurs.example"]["contra_rate"] == 0.4
    assert table["rumeurs.example"]["weight"] == 0.5 and table["solide.example"]["weight"] == 1.15
    assert table["local.example"]["weight"] == 1.0 and "usgs" not in table
    # lettre : rumeurs abaissée d'un cran (C → D), solide relevée (C → B)
    assert quality.reliability(ev(1, "rumeurs.example")) == "D" and quality.reliability(ev(1, "solide.example")) == "B"
    # poids dans la note : la meilleure source de la fiche l'emporte ; validée par l'analyste = 1
    both = ev(9, "rumeurs.example", sources=[{"site": "rumeurs.example"}, {"site": "local.example"}])
    assert quality.source_weight(ev(1, "rumeurs.example")) == 0.5 and quality.source_weight(both) == 1.0
    assert quality.source_weight(ev(1, "rumeurs.example", verified={"status": "verified"})) == 1.0
    rated = quality.filter_and_rate([ev(1, "rumeurs.example"), ev(2, "local.example")], verified={})
    assert rated[0]["source_weight"] == 0.5 and "source_weight" not in rated[1]
    recent = NOW - timedelta(days=1)
    a = risk.compute([{**rated[0], "date": recent.isoformat()}], {}, NOW)
    b = risk.compute([{**rated[1], "date": recent.isoformat()}], {}, NOW)
    assert 0 < a["FR"]["components"]["security"] < b["FR"]["components"]["security"]


def test_avis_de_l_analyste_prioritaire():
    evs = [ev(i, "rumeurs.example", "contra") for i in range(20)]
    quality.learn_auto(evs, NOW)
    quality._ADJ["rumeurs.example"] = 0   # l'analyste a tranché : rien à corriger
    try:
        assert quality.reliability(ev(1, "rumeurs.example")) == "C"
    finally:
        quality._ADJ.pop("rumeurs.example", None)


def test_tableau_publie():
    analyst = [{"source": "A", "key": "a.example", "decisions": 6, "false_rate": 0.5, "adjust": 1}]
    auto = {"a.example": {"source": "A", "n": 30, "corr_rate": 0.1, "contra_rate": 0.2, "weight": 0.75},
            "b.example": {"source": "B", "n": 40, "corr_rate": 0.2, "contra_rate": 0, "weight": 1.0}}
    out = quality.merge_tables(analyst, auto)
    assert out[0]["key"] == "a.example" and out[0]["weight"] == 0.75 and out[0]["decisions"] == 6
    assert out[1] == {"source": "B", "key": "b.example", "decisions": 0, "false_rate": 0, "adjust": 0, "n": 40,
                      "corr_rate": 0.2, "contra_rate": 0, "weight": 1.0}
