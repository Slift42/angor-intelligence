"""v0.228 : main courante (calculs de docs/main-courante.js, sous Node) et confirmations de terrain (veille/terrain.py)."""
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from veille import terrain, triage

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2027, 1, 2, 12, tzinfo=timezone.utc)


def js(code):
    node = shutil.which("node")
    if not node:
        pytest.skip("node absent")
    src = "".join((ROOT / "docs" / f).read_text(encoding="utf-8") + "\n" for f in ("import-sites.js", "main-courante.js"))
    script = f"process.env.TZ='UTC';global.window={{}};\n{src}\nconst M=window.AngorMainCourante,I=window.AngorImport;console.log(JSON.stringify((()=>{{{code}}})()));"
    res = subprocess.run([node, "-"], input=script, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout)


def test_rien_de_personnel_ne_reste():
    out = js(r"""return [M.mask('Plainte de M. Jean Dupont, tél. 06 12 34 56 78, jean@x.fr, véhicule AB-123-CD'), M.mask('Vol de 1200 euros le 14 à Lille, quai 3'),
      (p => [p.ignored, Object.keys(p.rows[0]), p.masked])(M.parse('Date;Nom;Téléphone;Ville;Description\n14/12/2026;Dupont;0612345678;Lille;Appel de Mme Martin'))]""")
    assert not re.search(r"Dupont|06|jean|AB-123", out[0][0]) and out[0][1] == 4
    assert out[1] == ["Vol de 1200 euros le 14 à Lille, quai 3", 0]
    assert out[2][0] == ["Nom", "Téléphone"] and "Dupont" not in json.dumps(out[2]) and out[2][2] == 1


def test_lecture_des_dates_et_des_familles():
    out = js(r"""return [M.when('14/12/2026','21h30'), M.when('2026-12-14 08:15'), M.when('14/12/2026'), M.when('hier'), ['Vol','Greve','Inondation du local','Rien'].map(t => (M.familyOf({type:t})||{}).id||null)]""")
    assert out[0]["exact"] and out[1]["exact"] and not out[2]["exact"] and out[3] is None
    assert out[4] == ["malveillance", "social", "crue", None]


CAS = r"""const env = { countries: [{ iso2: 'FR', name_fr: 'France', name_en: 'France' }], aliases: {}, idx: I.index([['Lille','FR',50.63,3.06,230000],['Lyon','FR',45.75,4.85,520000]]) };
const ev = (o) => Object.assign({ id: 'e', lat: 50.65, lon: 3.1, precision: 'city', category: 'unrest', date: '2026-12-14T08:00:00Z', first_seen: '2026-12-14T09:00:00Z', title: 'x' }, o);
const run = (csv, events) => { const r = M.analyse(M.parse('date;heure;type;ville\n' + csv), events, env, 30); return [r.rows.map(x => x.state), r.n, r.vus, r.avant]; };"""


def test_vu_avant_apres_ou_pas_vu():
    out = js(CAS + r"""return [run('14/12/2026;12:00;Manifestation;Lille', [ev({})]), run('14/12/2026;07:00;Manifestation;Lille', [ev({})]),
      run('14/12/2026;12:00;Vol;Lille', [ev({})]), run('14/12/2026;12:00;Manifestation;Lyon', [ev({})]), run('14/12/2026;12:00;Manifestation;Lille', [ev({ precision: 'country' })]),
      run('01/01/2020;;Manifestation;Lille\n?;;Vol;Lille\n14/12/2026;;Vol;Atlantide', [ev({})])]""")
    assert out[0] == [["avant"], 1, 1, 1] and out[1] == [["apres"], 1, 1, 0]
    assert [o[0] for o in out[2:5]] == [["non"], ["non"], ["non"]]
    assert out[5] == [["ancien", "date", "lieu"], 0, 0, 0]


def test_le_fichier_ne_quitte_pas_la_page():
    src = (ROOT / "docs" / "main-courante.js").read_text(encoding="utf-8")
    assert not re.search(r"\bfetch\(|XMLHttpRequest|sendBeacon|localStorage|sessionStorage|\.rest\(|\.rpc\(", src)


# ---------------------------------------------------------------- terrain
class Base:
    def __init__(self, rows):
        self.rows, self.path = rows, ""

    def get(self, path):
        self.path = path
        return self.rows


def test_reponses_lues_sans_nom_ni_commentaire():
    b = Base([{"event_id": "a", "answer": "oui", "impact": "fort", "answered_at": "2027-01-02T10:00:00Z"}, {"event_id": "a", "answer": "non", "impact": None, "answered_at": "2027-01-02T11:00:00Z"}])
    assert terrain.remote({}, NOW, base=b) == {"a": {"oui": 1, "non": 1, "fort": 1, "at": "2027-01-02T11:00:00Z"}}
    assert "provider" not in b.path and "comment" not in b.path


def _ev(**k):
    return {"id": "x", "admiralty": "C3", "tags": ["press"], "confidence": "low", **k}


def test_effet_sur_la_cotation_et_les_alertes():
    oui, non = {"a": {"oui": 1, "non": 0, "fort": 0, "at": "z"}}, {"a": {"oui": 0, "non": 2, "fort": 0, "at": "z"}}
    e = _ev(merged=["a"])
    terrain.apply([e], oui, lambda *_: None)
    assert e["admiralty"] == "C2" and triage.alertable(e) and terrain.avis(e) is True
    e = _ev(id="a", confidence="high")
    terrain.apply([e], non, lambda *_: None)
    assert e["admiralty"] == "C4" and not triage.alertable(e)
    terrain.apply([e], {}, lambda *_: None)
    assert "terrain" not in e
    e = _ev(id="a", verified={"status": "verified"}, admiralty="C1")      # l'analyste garde le dernier mot
    terrain.apply([e], non, lambda *_: None)
    assert e["admiralty"] == "C1" and triage.alertable(e)


def test_sql_sans_jeton_lisible():
    sql = (ROOT / "supabase" / "terrain.sql").read_text(encoding="utf-8")
    grant = re.search(r"grant select \(([^)]*)\)\s+on public\.field_checks", sql)[1]
    assert "token_hash" not in grant and "enable row level security" in sql
    for f in re.findall(r"create or replace function public\.(\w+)", sql):
        assert re.search(rf"revoke execute on function [^;]*public\.{f}\(", sql), f
