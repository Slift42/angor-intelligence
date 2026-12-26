"""v0.206 : un même fait raconté dans plusieurs langues ou d'autres mots = une seule fiche ; deux faits distincts restent deux."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import eval_recoupement as E  # noqa: E402

from veille.dedupe import concepts, dedupe  # noqa: E402

ROWS = json.loads(E.PATH.read_text(encoding="utf-8"))


def test_seuils_sur_titres_reels():
    """Avant la v0.206 : rappel 23 % (titres anglais) et 5 % (autres langues). À relever quand le regroupement progresse."""
    for foreign in (False, True):
        res, wrong, _ = E.evaluate(ROWS, foreign)
        assert res["precision"] >= 0.95, wrong
        assert res["rappel"] >= 0.75


def _c(i, title, day, place="Khan Yunis", lat=31.34, lon=34.3, **kw):
    return {"id": i, "country": "PS", "category": "armed_conflict", "date": f"2026-12-{day}:00:00+00:00", "place": place, "lat": lat, "lon": lon, "precision": "city",
            "title_en": title, "groupe": "", **kw}


def _n(*rows):
    return len(dedupe(E.cards(rows, True)))


def test_bilan_plus_bas_ensuite_autre_fait():
    assert _n(_c("a", "Drone strike kills 16 in Khan Younis", "22T10"), _c("b", "At least 12 dead in drone strike in Khan Younis", "23T20")) == 2
    assert _n(_c("a", "Drone strike kills 16 in Khan Younis", "22T10"), _c("b", "Death toll from Khan Younis drone strike 16", "22T20")) == 1


def test_petits_bilans_de_jours_differents_restent_separes():
    assert _n(_c("a", "Drone strike kills 3 in Khan Younis", "22T10"), _c("b", "Drone strike kills 3 near Khan Younis school", "24T20")) == 2
    assert _n(_c("a", "Drone strike kills 14 in Khan Younis", "22T10"), _c("b", "Gunmen kill 14 in Khan Younis", "22T14")) == 2     # modes contradictoires


def test_idees_communes():
    assert concepts("Fourteen insurgents killed in mudslide") == ["14", "militant", "killed", "slide"]


def test_vitesse():
    rows = [_c(f"x{i}", f"Drone strike kills {i % 40} people near town{i % 97} market{i % 13}", f"{1 + i % 25:02d}T{i % 24:02d}", place=f"p{i % 300}", lat=31 + i % 50 / 10) for i in range(4000)]
    t = time.time()
    dedupe(E.cards(rows, True))
    assert time.time() - t < 25


def test_bruit_publie_renvoye_au_fil():
    """Fiches publiées le 26/12/2026, tirées au sort et relues à la main."""
    from veille import triage
    rows = json.loads((ROOT / "tests" / "bruit_publie_2026-12-26.json").read_text(encoding="utf-8"))
    wrong = [r["titre_en"] for r in rows if (triage.late(r | {"title_en": r["titre_en"]}) is None) != bool(r["garder"])]
    assert not wrong
