"""v0.212 (retours de Stef du 27/12) : un mot (« terroriste ») ne fait pas un incident ; un accident n'est pas un combat ; résumé en une phrase."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from veille import acte, fait, recit, titres, triage
from veille.model import excerpt

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 27, 14, 0, tzinfo=timezone.utc)
LIVE = json.loads((ROOT / "tests" / "actes_2026-12-27.json").read_text(encoding="utf-8"))   # 201 fiches violentes non lues par l'IA, relues une à une


def ev(title, cat="terrorism", **kw):
    return {"id": "x", "title": title, "category": cat, "severity": 3, "tags": ["press"], "source": "Press", "country": "NG", "place": "Maiduguri", "lat": 11.8, "lon": 13.1,
            "precision": "city", "date": "2026-12-26T10:00:00+00:00", "sources": [], **kw}


def status(e):
    fait.run([e], None, NOW, lambda *_: None)
    return triage.verdict(e, NOW)[0]


@pytest.mark.parametrize("title,snippet", [
    ("France: 16 years in prison for returnee for criminal association with terrorist intent. Her vehement propaganda on social networks had made her a figure of the group", ""),
    ("France: 16 ans de prison pour une revenante, pour association de malfaiteurs terroriste", ""),
    ("إحباط خطر إرهابي في الموصل.. ضبط 18 دائرة تفجير من مخلفات داعش", ""),
    ("Sustain pressure on terrorist hideouts - COAS to troops in Maiduguri", "The Chief of Army Staff has charged troops to sustain relentless pressure on terrorist hideouts")])
def test_les_cas_de_stef_quittent_la_carte(title, snippet):
    assert status(ev(title, snippet=snippet)) == "context"
    assert status(ev(title, snippet=snippet, physical=True, tags=["press", "ai"])) == "context"     # même si l'IA s'est trompée


def test_helicoptere_ecrase_est_un_accident():
    e = ev("SSPDF confirms helicopter crash while evacuating wounded in Warrap State", "armed_conflict", country="SS", place="Tonj", toll={"dead": 16, "lo": 15, "hi": 16})
    assert status(e) == "ok" and e["category"] == "infrastructure"
    assert titres.build(e)["en"] == "Helicopter crash – Tonj, South Sudan – 15–16 killed"
    down = ev("Rebels shot down army helicopter in Warrap, 15 killed in crash", "armed_conflict")
    assert status(down) == "ok" and down["category"] == "armed_conflict"


@pytest.mark.parametrize("title", ["Suicide bomber in Pakistan kills 27 people", "Attentat à Niamey : au moins 35 morts", "Six injured as troops foil terrorist ambush in Borno", "Troops kill Lakurawa terrorists, recover rifles in Sokoto",
                                   "Pelo menos oito mortos em Moçambique num ataque terrorista em Muidumbe", "Explosion at funeral in Pakistan kills 27", "قصف إسرائيلي على خان يونس", "Man jailed in 2019 sentenced again; gunmen attack court in Quetta"])
def test_les_vrais_actes_restent(title):
    assert acte.refus(ev(title)) is None


def test_mot_seul_puis_preuve():
    e = ev("Terrorism: the shadow over Maiduguri")
    assert acte.refus(e) == acte.UNPROVEN
    assert acte.refus({**e, "sources": [{"title": "Boko Haram gunmen kill 12 in Maiduguri"}]}) is None     # un autre média établit le fait
    assert acte.refus({**e, "tags": ["press", "ai"], "physical": True}) is None


def test_fiches_reelles_du_27_decembre():
    got = [acte.refus({"title": r["titre"], "category": r["categorie"], "tags": ["press"], **({"title_en": r["titre"]} if r["langue"] == "en" else {})}) is None for r in LIVE]
    keep = sum(r["garder"] for r in LIVE)
    assert sum(g for g, r in zip(got, LIVE, strict=True) if r["garder"]) >= keep - 1          # aucun vrai fait perdu
    assert sum(g for g, r in zip(got, LIVE, strict=True) if not r["garder"]) <= 2             # 50 fausses attaques avant, 2 au plus


def test_resume_en_une_phrase():
    e = ev("JNIM claims attack in Dogofry, Mali; says three pro-government militiamen killed", country="ML", place="Dogofry", toll={"dead": 3})
    assert recit.sentence(e, "fr") == "Une attaque armée, revendiquée par le JNIM, a fait 3 morts à Dogofry (Mali) le 26 décembre 2026."
    assert recit.sentence(e, "en") == "An armed attack, claimed by JNIM, left 3 dead in Dogofry (Mali) on 26 December 2026."
    none = ev("Drones attack Novorossiysk", "attack", country="RU", place="Novorossiysk")
    assert "ni bilan chiffré ni auteur" in recit.sentence(none, "fr")


@pytest.mark.parametrize("title", ["Airstrikes kill 14 ISWAP fighters after failed attack on Borno base", "Israeli strike on Hamas leader", "Saudi-led coalition intercepts two Houthi drones", "Two Taliban members killed in Herat attack"])
def test_la_victime_n_est_jamais_l_auteur(title):
    who = recit.author(ev(title))
    assert not who or who[1] not in ("Islamic State", "Hamas", "the Houthis", "the Taliban")


def test_extrait_coupe_proprement():
    t = "Première phrase assez longue pour compter. " * 20
    out = excerpt(t)
    assert len(out) <= 600 and out.endswith(".") and excerpt("court") == "court"
    assert excerpt("mot " * 400).endswith("…")
