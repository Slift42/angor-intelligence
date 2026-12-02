"""Chaînes sécurité et politiques (v0.35) et apprentissage : registre des prévisions, vérification par les incidents
constatés, incidents manqués, fiabilité, ajustement borné des seuils."""
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import chains, chains_securite, foresight_verif as fv

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "docs" / "foresight-chains.js"
NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


def ev(cat, lat, lon, days_ago=1, source="Presse", title="Incident", precision="city", eid=None):
    d = (NOW - timedelta(days=days_ago)).isoformat()
    return {"id": eid or f"{cat}-{lat}-{lon}-{days_ago}", "category": cat, "lat": lat, "lon": lon, "date": d,
            "source": source, "sources": [{"name": source}], "title": title, "precision": precision}


# ------------------------------------------------------------------ chaînes sécurité
def test_configuration_securite():
    cs, pts = chains_securite.load()
    assert len(cs) == 6 and chains.validate(cs) == []
    assert chains.needed_vars(cs) <= set(chains.VARIABLES) and set(chains_securite.VARIABLES) == set(chains.SECURITY)
    assert all(c.get("verification", {}).get("categories") for c in cs)
    assert any(p["pays"] == "FR" for p in pts) and len({p["pays"] for p in pts}) > 200   # France comprise, monde entier
    assert all(p["dep"] == p["pays"] for p in pts)
    node = shutil.which("node")
    if not node:
        pytest.skip("node absent")
    js = "const C=require(process.argv[1]);let r='';process.stdin.on('data',c=>r+=c).on('end',()=>{const i=JSON.parse(r);" \
         "console.log(JSON.stringify(i.chains.flatMap(c=>C.validate(c,i.vars))))})"
    out = subprocess.run([node, "-e", js, str(ENGINE)], input=json.dumps({"chains": cs, "vars": chains.VARIABLES}),
                         capture_output=True, text=True, check=True, encoding="utf-8")
    assert json.loads(out.stdout) == []


def test_variables_incidents_agenda_pays():
    p = {"id": "w-ml-bamako", "nom": "Bamako", "pays": "ML", "lat": 12.65, "lon": -8.0}
    events = [ev("attack", 12.7, -8.1, d) for d in (1, 2, 3, 4)] + [ev("attack", 12.6, -8.0, 20)] \
        + [ev("attack", 14.0, -8.0, 1)] + [ev("unrest", 12.65, -8.0, 1, precision="country")]   # trop loin / pays entier
    agenda = [{"d": NOW.date().isoformat(), "iso": "ML", "type": "election"},
              {"d": (NOW + timedelta(days=5)).date().isoformat(), "iso": None, "type": "religious"}]
    s = chains_securite.series([p], events, agenda, {"ML": {"level": 5}}, {"ML": {"value": 30, "d7": -12}}, NOW)["w-ml-bamako"]
    v = s["vars"]
    assert v["violences_7j"][0] == 4 and v["violences_anomalie"][0] == round(4 / (1 / 23 * 7 + 1), 2)
    assert v["troubles_7j"][0] == 0 and v["terrorisme_30j"][0] == 6                           # 30 j, 200 km
    assert v["niveau_pays"][0] == 5 and v["pulse_baisse_7j"][0] == 12
    t = s["time"]
    i_now = t.index(int(NOW.timestamp()))
    assert v["election_proche"][i_now] == 1 and v["election_proche"][i_now + 24 * 4] == 0   # J+4 : hors fenêtre J±3
    assert v["rassemblement"][i_now + 24 * 5 + 2] == 1 and v["rassemblement"][i_now] == 0


def test_etape_securite_de_bout_en_bout():
    if not shutil.which("node"):
        pytest.skip("node absent")
    events = [ev("attack", 12.7, -8.1, d) for d in (1, 2, 3, 4, 5, 6)]                    # Bamako s'embrase
    events += [ev("unrest", -1.29, 36.82, d) for d in (1, 2, 3)]                             # Nairobi
    agenda = [{"d": (NOW + timedelta(days=1)).date().isoformat(), "iso": "KE", "type": "election"}]
    logs = []
    res, n = chains_securite.run(events, agenda, {}, logs.append, now=NOW, context={"countries": {}, "pulse": {}})
    by = {r["code"]: r for r in res}
    assert n > 800 and len(by) == 6 and all(r["famille"] == "securite" and r["zone"] == "MONDE" for r in res)
    assert by["ESCALADE_VIOLENCE"]["level"] == "alerte" and "Bamako" in {p["nom"] for p in by["ESCALADE_VIOLENCE"]["points"]}
    assert by["TROUBLES_ELECTORAUX"]["level"] in ("prealerte", "alerte") and by["TROUBLES_ELECTORAUX"]["points"][0]["nom"] == "Nairobi"
    assert by["FLAMBEE_CRIMINALITE"]["level"] == "calme"
    assert any("Chaînes sécurité" in m for m in logs)
    assert chains_securite.run([], [], {"chains_securite": {"enabled": False}}, logs.append, now=NOW) == ([], 0)


# ------------------------------------------------------------------ apprentissage
CH = {"code": "ESCALADE_VIOLENCE", "verification": {"categories": ["attack"], "rayon_km": 100, "marge_h": 24}}
PT = {"id": "w-ml-bamako", "nom": "Bamako", "lat": 12.65, "lon": -8.0}


def result(level="prealerte", score=0.7, debut=None, fin=None):
    d = debut or NOW - timedelta(days=5)
    return [{"code": "ESCALADE_VIOLENCE", "zone": "MONDE", "points": [
        {**PT, "level": level, "score": score, "pic": d.isoformat(), "debut": d.isoformat(),
         "fin": (fin or d + timedelta(hours=12)).isoformat()}]}]


def test_registre_prolonge_sans_doublon():
    led = {}
    assert fv.record(led, result(), NOW - timedelta(days=5)) == 1
    assert fv.record(led, result(debut=NOW - timedelta(days=5) + timedelta(hours=6), score=0.9, level="alerte"), NOW) == 0
    p = led["predictions"][0]
    assert p["level"] == "alerte" and p["fin"] - p["debut"] == 18 * 3600
    assert fv.record(led, result(debut=NOW), NOW) == 1                       # fenêtre disjointe : nouvelle prévision


def test_verification_confirme_ou_infirme_et_preuves():
    led = {}
    fv.record(led, result(), NOW)
    inc = fv.observed([ev("attack", 12.7, -8.1, 4.8, title="Attaque à Bamako"),
                       ev("attack", 12.7, -8.1, 4.8, source="Meteoalarm"),      # une vigilance n'est pas une preuve
                       ev("unrest", 12.7, -8.1, 4.8)])
    assert len(inc) == 2
    assert fv.verify(led, {"ESCALADE_VIOLENCE": CH}, inc, NOW) == 1
    p = led["predictions"][0]
    assert p["issue"] == "confirmee" and p["preuves"][0]["titre"] == "Attaque à Bamako"
    led2 = {}
    fv.record(led2, result(), NOW)
    fv.verify(led2, {"ESCALADE_VIOLENCE": CH}, fv.observed([ev("attack", 20.0, -8.0, 4.8)]), NOW)   # trop loin
    assert led2["predictions"][0]["issue"] == "non_confirmee"
    led3 = {}
    fv.record(led3, result(debut=NOW - timedelta(hours=6)), NOW)
    assert fv.verify(led3, {"ESCALADE_VIOLENCE": CH}, inc, NOW) == 0       # fenêtre pas encore close


def test_incidents_manques_fiabilite_et_ajustement():
    led, learning = {}, {}
    by = {"ESCALADE_VIOLENCE": CH}
    for k in range(10):                                                    # 10 pré-alertes, 2 confirmées seulement
        d = NOW - timedelta(days=30 - 2 * k)
        fv.record(led, result(debut=d), NOW)
    inc = fv.observed([ev("attack", 12.7, -8.1, 30 - 2 * k - 0.2, eid=f"a{k}") for k in (0, 1)]
                      + [ev("attack", 12.7, -8.1, 2, eid="manque")])
    fv.verify(led, by, inc, NOW)
    assert fv.misses(led, by, {"ESCALADE_VIOLENCE": [PT]}, inc, NOW) == 1
    assert fv.misses(led, by, {"ESCALADE_VIOLENCE": [PT]}, inc, NOW) == 0        # pas compté deux fois
    st = fv.reliability(led, NOW)["ESCALADE_VIOLENCE"]
    assert (st["pre"], st["pre_ok"], st["manques"], st["precision"]) == (10, 2, 1, 0.2) and not st["validee"]
    done = fv.adjust(learning, {"ESCALADE_VIOLENCE": st}, NOW)
    assert done and learning["ESCALADE_VIOLENCE"]["niveaux"]["prealerte"] == 0.55
    assert fv.adjust(learning, {"ESCALADE_VIOLENCE": st}, NOW + timedelta(days=2)) == []    # une fois par semaine
    inj = fv.apply(learning)([{"code": "ESCALADE_VIOLENCE"}, {"code": "AUTRE"}])
    assert inj[0]["niveaux"]["prealerte"] == 0.55 and "niveaux" not in inj[1]
    res = result()
    fv.annotate(res, {"ESCALADE_VIOLENCE": st}, learning)
    assert res[0]["fiabilite"]["pre_ok"] == 2 and "trop de fausses alertes" in res[0]["apprentissage"]["dernier"]["raison"]
    # bornes : jamais au-delà de 0,75 pour la pré-alerte
    L = {"X": {"niveaux": {"surveiller": 0.45, "prealerte": 0.75, "alerte": 0.95}, "historique": []}}
    assert fv.adjust(L, {"X": {**st}}, NOW) == []


def test_seuils_appris_appliques_par_le_moteur():
    if not shutil.which("node"):
        pytest.skip("node absent")
    cs, pts = chains_securite.load()
    events = [ev("attack", 12.7, -8.1, d) for d in (1, 2, 3, 4)]                          # degré 0,5
    strict = fv.apply({"ESCALADE_VIOLENCE": {"niveaux": {"surveiller": 0.45, "prealerte": 0.75, "alerte": 0.95}}})
    loose, _ = chains_securite.run(events, [], {}, print, now=NOW)
    tight, _ = chains_securite.run(events, [], {}, print, now=NOW, learned=strict)
    a = next(r for r in loose if r["code"] == "ESCALADE_VIOLENCE")
    b = next(r for r in tight if r["code"] == "ESCALADE_VIOLENCE")
    assert a["score"] == b["score"] and fv.DEFAULT_THR["prealerte"] <= a["score"] < 0.75
    assert a["level"] == "prealerte" and b["level"] == "surveiller"


def test_etape_complete_ne_bloque_jamais(tmp_path):
    logs = []
    stats, changes = fv.run([{"code": "X", "points": [{"id": "p", "level": "alerte", "score": 1, "pic": NOW.isoformat()}]}],
                            [{"code": "X"}], {"X": []}, [], NOW, logs.append, tmp_path)
    assert (tmp_path / "foresight_ledger.json").exists() and any("Apprentissage" in m for m in logs)
    assert fv.run(None, None, None, None, NOW, logs.append, tmp_path) == ({}, [])
    src = (ROOT / "veille" / "chains.py").read_text(encoding="utf-8")
    assert "foresight_verif.run(" in src and "chains_securite.run(" in src
    assert 'context={"countries": country_risk, "pulse": pulse_idx}' in (ROOT / "collecte.py").read_text(encoding="utf-8")
