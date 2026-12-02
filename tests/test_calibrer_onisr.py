"""Calibration ONISR (tools/calibrer_onisr.py, chaînes étape 4) : lecture des deux formats de fichiers, épisodes,
rapport à un jour normal du même département et du même mois. Données fabriquées, sans réseau."""
import importlib.util
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("calibrer_onisr", ROOT / "tools" / "calibrer_onisr.py")
cal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cal)


def test_codes_departement():
    vals = ("75", "075", "2A", "201", "750", "971", "", "13")
    assert [cal.dep_code(v) for v in vals] == ["75", "75", "2A", "2A", "75", None, None, "13"]


def test_lecture_deux_formats():
    caract = ('"Num_Acc";"jour";"mois";"an";"hrmn";"lum";"dep";"com";"agg";"int";"atm"\n'
              '"202300000001";"15";"01";"2023";"08:10";"1";"74";"74001";"1";"1";"8"\n'
              '"202300000002";"15";"01";"2023";"09:00";"1";"971";"97101";"1";"1";"4"\n')
    lieux = "Num_Acc,catr,surf\n202300000001,3,7\n202300000001,3,2\n"
    acc = cal.read_accidents(caract, cal.read_surfaces(lieux))
    assert acc == [(date(2023, 1, 15), "74", {"verglas"})]          # outre-mer écarté, surface verglacée lue


def test_hausse_mesuree():
    acc, d = [], date(2023, 1, 1)
    while d.year == 2023:
        acc += [(d, "74", set())] * 2                                 # 2 accidents par jour normal
        d += timedelta(days=1)
    for day in (date(2023, 1, 10), date(2023, 1, 20)):              # 2 jours de verglas : 6 accidents dont 3 verglas
        acc += [(day, "74", {"verglas"})] * 3 + [(day, "74", set())]
    acc.append((date(2023, 2, 5), "74", {"verglas"}))               # 1 seul accident : sous le seuil, pas un épisode
    res = cal.analyse(acc, [2023], seuil=2)
    v = res["verglas"]
    assert v["episodes"] == 2 and v["rapport_median"] == 3.0 and v["hausse_pct"] == 200
    assert res["brouillard"]["episodes"] == 0
    txt = cal.report(res, [2023], 2, len(acc))
    assert "× 3,0" in txt and "+200 %" in txt and "Accidents corporels seulement" in txt


def test_sortie_hors_des_chaines():
    assert cal.OUT.parent.name == "foresight"       # chains/*.json est lu comme une liste de chaînes
