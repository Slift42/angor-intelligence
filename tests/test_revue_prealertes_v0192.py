"""v0.192 : leçons de la revue des 54 premières pré-alertes (21 au 25/12/2026). Moteur réel (node), données par _data()."""
import shutil
from datetime import datetime, timedelta, timezone

import pytest

from test_prealertes_zones_v0172 import NOW, ev
from veille import coordination as C, coordination_bilan as B, foresight_verif as fv

node = pytest.mark.skipif(not shutil.which("node"), reason="node absent")
GRAVE = {"label": "Attaque", "source": "event", "kind": "any", "scope": "all", "categories": ["attack", "unrest"], "min_severity": 3, "weight": 3}
COUVRE_FEU = {"label": "Couvre-feu", "source": "news", "kind": "any", "scope": "all", "words": ["couvre-feu", "évacuation", "coup"], "weight": 2}
CAL = {"label": "Vigilance", "source": "event", "kind": "prevision", "scope": "all", "categories": ["storm"], "min_severity": 3, "weight": 3}
PRESSE = {"label": "Presse", "source": "news", "kind": "any", "scope": "all", "words": ["tempête"], "weight": 1}


def news(i, title, country, **k):
    return {"id": i, "source": f"média {i}", "title": title, "title_fr": title, "country": country, "category": "attack", "severity": 2,
            "date": C._iso(NOW - timedelta(hours=1)), "url": f"https://e.org/{i}", **k}


def run(code, events, indicators, arts=(), base=("FR",), thr=4):
    p = {"code": code, "name": code, "family": "f", "threshold": thr, "window_h": 48, "indicators": indicators}
    return C.evaluate({"now": C._iso(NOW), "data": C._data({"events": events, "news": list(arts)}), "calendar": [], "patterns": [p], "base": list(base)})[0]


@node
def test_coupure_de_courant_n_est_pas_un_coup_d_etat():
    a = ev("a", "attack", "PE", -8.1, -79.0, sev=4, title="Un homme meurt dans l'attaque d'une discothèque")
    for t in ("Pluz annonce une coupure de courant à Lima", "Des coups de feu à la sortie d'une manifestation", "Un coup de feu entendu"):
        assert run("DEMO_EVAC", [a], [GRAVE, COUVRE_FEU], [news("n", t, "PE")])["level"] != "alert", t
    for t in ("Tentative de coup d'État déjouée", "Le toque de queda : couvre-feu prolongé", "Évacuations ordonnées dans la région"):
        assert run("DEMO_EVAC", [a], [GRAVE, COUVRE_FEU], [news("n", t, "PE", lat=-8.4, lon=-78.8, precision="city")])["level"] == "alert", t


@node
def test_meme_incident_compte_une_fois():
    a = ev("a", "attack", "SS", 8.1, 28.8, sev=3, title="Environ 20 personnes tuées dans des affrontements dans l'État de Warrap, au Soudan du Sud")
    b = ev("b", "unrest", "SS", 7.7, 28.0, sev=3, title="Des affrontements au Soudan du Sud font au moins 20 morts dans l'État de Warrap")
    un, deux = {**GRAVE, "categories": ["attack"]}, {**GRAVE, "categories": ["unrest"], "weight": 2}
    r = run("X", [a, b], [un, deux])
    assert r["level"] == "watch" and r["score"] == 3
    c = ev("c", "unrest", "SS", 7.7, 28.0, sev=3, title="Émeute à la prison de Wau : trois gardiens blessés")
    assert run("X", [a, c], [un, deux])["level"] == "alert"


@node
def test_manifestation_massive_puis_heurts_compte_deux_fois():
    """L'indice large voit les deux faits, l'indice précis un seul : les deux comptent (sinon une émeute passerait inaperçue)."""
    m = ev("m", "unrest", "GE", 41.7, 44.8, sev=3, title="Cent mille personnes défilent à Tbilissi contre le gouvernement")
    h = ev("h", "unrest", "GE", 41.7, 44.8, sev=3, title="Heurts et barricades devant le parlement géorgien, dix policiers blessés")
    large, precis = {**GRAVE, "categories": ["unrest"], "weight": 2}, {**GRAVE, "categories": ["unrest"], "words": ["heurts"], "weight": 2, "label": "Heurts"}
    assert run("X", [m, h], [large, precis])["level"] == "alert" and run("X", [h], [large, precis])["level"] != "alert"


@node
def test_meme_article_dans_la_carte_et_dans_le_fil():
    a = ev("a", "infrastructure", "AR", -26.8, -65.2, title="Coupure à Tucumán", url="https://e.org/x")
    ind = {"label": "Panne", "source": "event", "kind": "any", "scope": "all", "categories": ["infrastructure"], "weight": 3.5}
    fil = {"label": "Fil", "source": "news", "kind": "any", "scope": "all", "words": ["coupure"], "weight": 1}
    assert run("DEMO_COUPURE", [a], [ind, fil], [news("n", "Coupure à Tucumán", "AR", url="https://e.org/x")])["level"] != "alert"
    assert run("DEMO_COUPURE", [a], [ind, fil], [news("n", "Coupure géante à Aguilares", "AR", lat=-27.43, lon=-65.61, precision="city")])["level"] == "alert"


@node
def test_tempete_seuil_plus_haut_hors_des_pays_des_equipes():
    w = lambda c: ev("w", "storm", c, 48.0, 16.0, sev=3, precision="country", source="Meteoalarm", title="Vigilance orange vent")  # noqa: E731
    art = lambda c: [news("n", "Tempête attendue demain", c)]  # noqa: E731
    fr, at = run("TEMPETE", [w("FR")], [CAL, PRESSE], art("FR")), run("TEMPETE", [w("AT")], [CAL, PRESSE], art("AT"))
    assert (fr["level"], fr["threshold"]) == ("alert", 4) and (at["level"], at["threshold"]) == ("watch", 4.5)
    assert run("TEMPETE", [w("AT")], [CAL, PRESSE], art("AT"), base=("FR", "AT"))["level"] == "alert"
    assert run("TEMPETE", [w("FR")], [CAL, PRESSE], art("FR"), thr=6)["level"] != "alert"      # le réglage de Stef, plus haut, reste maître


T0 = datetime(2026, 12, 24, 3, 46, tzinfo=timezone.utc)
SPEC = {"indicators": [{"source": "event", "categories": ["attack"], "min_severity": 2, "scope": "all"}]}
ALEP = {"zones": [{"country": "SY", "countries": ["SY"], "lat": 36.2, "lon": 37.1}], "countries": ["SY"],
        "indicators": [{"items": [{"ref": "vu", "kind": "fait", "origin": "event"}]}]}


def fact(i, country, lat, lon, h=5):
    return {"id": i, "source": "Press", "title": f"Attaque {i}", "category": "attack", "severity": 3, "country": country, "lat": lat, "lon": lon,
            "date": C._iso(T0 + timedelta(hours=h))}


def status(*events):
    return B.facts_from_events(SPEC, fv.observed(list(events)), {"SY", "PK"}, T0, T0 + timedelta(hours=72), ALEP, T0)


def test_bilan_zone_et_moment():
    assert status(fact("a", "SY", 36.0, 36.8))["status"] == "confirme" and status(fact("a", "SY", 36.0, 36.8))["deja"]
    assert status(fact("d", "SY", 33.5, 36.3))["status"] == "ailleurs"        # Damas, à 300 km d'Alep
    assert status(fact("p", "PK", 34.0, 71.5))["status"] == "non"             # avant : « confirmé » par un attentat au Pakistan
    assert status(fact("v", "SY", 36.0, 36.8, h=-3))["status"] == "non"       # déjà arrivé avant l'envoi
    assert status(fact("vu", "SY", 36.0, 36.8))["status"] == "non"            # l'indice déclencheur ne se confirme pas lui-même
