"""v0.227 : une pré-alerte levée ou de courte durée se voit (veille/coordination_suivi.py, life() du moteur)."""
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import coordination as C, coordination_suivi as S
from tests.test_coordination_robot import NOW as RNOW, PAYLOAD, FakeBase

NOW = datetime(2027, 1, 2, 12, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[1]


def _sig(h=-3, suivi=None, until=24, zones=None):
    return {"id": "s1", "source": "Anticipation · TEMPETE", "nature": "prevision", "status": "watch", "family": "Demande · météo",
            "created_at": S._iso(NOW + timedelta(hours=h)), "expected_at": S._iso(NOW + timedelta(hours=min(0, until - 1))),
            "evidence": {"pattern": "TEMPETE", "until": S._iso(NOW + timedelta(hours=until)), "window_h": 48,
                         "zones": zones or [{"country": "FR", "countries": ["FR"], "lat": 44.8, "lon": -0.6}], **({"suivi": suivi} if suivi else {})}}


def _res(level="calm", zones=None):
    return [{"code": "TEMPETE", "family": "Demande · météo", "level": level, "zones": zones or []}]


class Db:
    def __init__(self):
        self.patches = []

    def patch(self, path, body):
        self.patches.append((path, body))


def _passe(sig, res, now=NOW):
    db = Db()
    S.run_org(db, {"name": "x"}, [sig], res, now, lambda *_: None)
    return db.patches


def test_levee_apres_deux_passages_seulement():
    s = _sig()
    assert _passe(s, _res()) and s["evidence"]["suivi"] == {"absent_depuis": "2027-01-02T12:00:00Z"}
    assert not _passe(s, _res(), NOW + timedelta(minutes=30))
    _passe(s, _res(), NOW + timedelta(minutes=60))
    assert s["evidence"]["suivi"] == {"levee": {"at": "2027-01-02T12:00:00Z", "heures": 3.0}}
    assert S.phrase(s) == "levée au bout de 3 h" and S.phrase(s, "en") == "lifted after 3 h"
    assert not _passe(s, _res(), NOW + timedelta(minutes=90))       # plus rien à écrire


def test_toujours_active_dans_sa_zone_et_reprise():
    z = [{"level": "alert", "country": "FR", "countries": ["FR"], "lat": 45.2, "lon": 0.1}]
    s = _sig()
    assert not _passe(s, _res("alert", z))
    s = _sig(suivi={"levee": {"at": "2027-01-02T10:00:00Z", "heures": 1}})
    _passe(s, _res("alert", z))
    assert s["evidence"]["suivi"] == {"reprise": "2027-01-02T12:00:00Z"}


def test_une_alerte_ailleurs_ne_maintient_pas_la_zone():
    loin = [{"level": "alert", "country": "FR", "countries": ["FR"], "lat": 50.6, "lon": 3.1}]
    assert S.encore_active(_sig(), _res("alert", loin)) is False
    assert S.encore_active(_sig(), _res("watch", [{"country": "FR", "lat": 44.8, "lon": -0.6, "level": "watch"}])) is False


def test_rien_apres_la_periode_ni_pour_un_scenario_retire():
    assert not _passe(_sig(until=-1), _res())
    assert S.encore_active(_sig(), [{"code": "CRUE", "level": "calm"}]) is None


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_le_robot_marque_la_levee_sans_nouvel_email():
    db = FakeBase()
    db.patch = lambda path, body: next(s for s in db.signals if path.endswith(s["id"])).update(body)
    C.run(PAYLOAD, None, {}, log=lambda *_: None, now=RNOW, base=db)
    n = len(db.signals)
    assert n and "suivi" not in db.signals[0]["evidence"]
    vide = {"events": [], "news": []}
    for m in (30, 90):
        C.run(vide, None, {}, log=lambda *_: None, now=RNOW + timedelta(minutes=m), base=db)
    assert db.signals[0]["evidence"]["suivi"]["levee"]["heures"] == 0.5 and len(db.signals) == n


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_etiquettes_de_la_page():
    cas = [_sig(), _sig(suivi={"levee": {"at": "x", "heures": 2}}), _sig(suivi={"levee": {"at": "x", "heures": 9}}), _sig(suivi={"reprise": "x"}), _sig(until=-1)]
    js = f"require({json.dumps(str(ROOT / 'docs/coordination-anticipation.js'))}); const A=globalThis.AngorAnticipation||module.exports;" \
         f"console.log(JSON.stringify({json.dumps(cas)}.map(s=>A.life(s,{int(NOW.timestamp() * 1000)}).code)))"
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == ["active", "courte", "levee", "reprise", "finie"]
