"""v0.198 : chaînes jamais confirmées plafonnées, bilan des faits sans attendre les KPI, bilan du scénario dans l'e-mail."""
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import coordination as C
from veille import coordination_bilan as B
from veille import foresight_verif as fv

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)


def _p(h, issue, pays="FR", chain="X"):
    t = NOW.timestamp() - h * 3600
    return {"chain": chain, "pays": pays, "debut": t, "fin": t + 6 * 3600, "issue": issue, "level": "prealerte", "score": 0.7}


def test_episodes():
    # une tempête sur trois points, un seul confirmé, puis un autre épisode trois jours plus tôt, puis un autre pays
    ps = [_p(10, "non_confirmee"), _p(9, "confirmee"), _p(8, "non_confirmee"), _p(90, "non_confirmee"), _p(9, "non_confirmee", "DE")]
    assert fv.episodes(ps) == (3, 1)


def test_chaine_jamais_confirmee():
    s = fv.reliability({"predictions": [_p(10 + i % 5, "non_confirmee") for i in range(30)]}, NOW)["X"]
    assert s["non_confirmee"] and s["episodes"] == 1
    # large mais juste : 40 points annoncés, 3 constatés, un seul épisode → gardée
    s = fv.reliability({"predictions": [_p(10, "non_confirmee") for _ in range(40)] + [_p(10, "confirmee") for _ in range(3)]}, NOW)["X"]
    assert not s["non_confirmee"]
    s = fv.reliability({"predictions": [_p(40 * i + 10, "non_confirmee") for i in range(20)]}, NOW)["X"]
    assert s["non_confirmee"]                      # 20 épisodes, aucun confirmé
    assert not fv.reliability({"predictions": [_p(10, "non_confirmee")]}, NOW)["X"]["non_confirmee"]   # trop peu pour juger


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_moteur_plafonne_la_chaine():
    js = f"""global.window=global;require({json.dumps(str(ROOT / 'docs/coordination-anticipation.js'))});const A=globalThis.AngorAnticipation,H=3600000,now=Date.UTC(2026,11,25,12);
    const def=A.CHAINS_FR.find(c=>c.code==='VERGLAS_AUTO'),P=A.chainPattern(def),iso=t=>new Date(t).toISOString();
    const c=f=>({{code:'VERGLAS_AUTO',nom:def.nom,level:'prealerte',pays:'FR',fiabilite:f,exposition:{{prealerte:3}},impacts:[],points:[{{nom:'A',level:'prealerte',debut:iso(now+H),fin:iso(now+9*H)}}]}});
    const run=f=>A.evaluate(P,A.indices({{watch:['FR'],chains:{{generated:iso(now),chains:[c(f)]}}}},now),{{desks:[]}},now).level;
    console.log(JSON.stringify([run(null),run({{non_confirmee:true,pre:316,pre_ok:0}})]));"""
    assert json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout) == ["alert", "watch"]


SIG = {"id": "s1", "source": "Anticipation · CRUE", "created_at": "2026-12-20T00:00:00Z", "expected_at": "2026-12-20T00:00:00Z",
       "evidence": {"pattern": "CRUE", "until": "2026-12-22T00:00:00Z", "impacts": [{"desk": "HAB", "uplift": 60}], "zones": [{"country": "FR", "countries": ["FR"]}]}}


class Db:
    def __init__(self, sig, kpi=()):
        self.sig, self.kpi, self.out, self.reads = sig, list(kpi), [], 0

    def get(self, path):
        if path.startswith("ops_signals"):
            return [self.sig]
        if path.startswith("ops_patterns"):
            return [{"code": "CRUE", "window_h": 48, "indicators": [{"source": "event", "categories": ["flood"]}]}]
        if path.startswith("ops_desks"):
            return [{"id": "d1", "code": "HAB"}]
        self.reads += 1
        return self.kpi

    def patch(self, path, body):
        self.out.append(body["evidence"]["outcome"])


def test_faits_sans_attendre_les_kpi():
    org, log = {"id": "o", "name": "C", "settings": {}}, lambda *_: None
    db = Db(SIG)
    assert B.run_org(db, org, [], NOW, log, ledger={}) == 1
    first = db.out[0]
    assert first["kpi_pending"] and first["facts"]["status"] == "non" and first["verdict"] == "sans_kpi"
    later = {**SIG, "evidence": {**SIG["evidence"], "outcome": {**first, "facts": {"status": "confirme", "proofs": []}}}}
    db = Db(later)
    assert B.run_org(db, org, [], NOW, log, ledger={}) == 0 and db.reads == 1   # rien de neuf : pas de réécriture, une seule lecture
    db = Db(later)
    assert B.run_org(db, org, [], NOW + timedelta(days=6), log, ledger={}) == 1
    assert "kpi_pending" not in db.out[0] and db.out[0]["facts"]["status"] == "confirme"   # clos au bout de 7 jours, faits gardés


def test_bilan_du_scenario():
    s = lambda st, code="CRUE": {"evidence": {"pattern": code, "outcome": {"facts": {"status": st}}}}
    rows = [s("confirme"), s("confirme"), s("ailleurs"), s("non"), s("inverifiable"), s("confirme", "GREVE")]
    assert B.record_of(rows, "CRUE") is None                       # 4 vérifiées : trop peu
    assert B.record_of(rows + [s("non")], "CRUE") == {"ok": 2, "n": 5}
    r = {"code": "CRUE", "name": "Crue", "effect": "demande", "score": 5, "threshold": 4, "from": "2026-12-25T10:00:00Z", "hits": [], "countries": ["FR"],
         "record": {"ok": 2, "n": 5}}
    assert "2 pré-alerte(s) sur 5" in C.message({"name": "C"}, r) and "2 of 5" in C.message({"name": "C"}, r, "en")
