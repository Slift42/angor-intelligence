"""v0.102 : export CSV du bilan des anticipations (onglet Bilan de Coordination) et correctif du chargement du bilan."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

JS = (Path(__file__).resolve().parent.parent / "docs" / "coordination.js").read_text(encoding="utf-8")


def test_noms_des_faisceaux_charges():
    """v0.89 avait avalé « BL.names = … ; BL.loaded = … » dans un commentaire : codes affichés au lieu des noms."""
    line = next(x for x in JS.splitlines() if "BL.names = Object.fromEntries" in x)
    assert not line.split("BL.names")[0].strip().startswith("//") and "//" not in line.split("BL.names")[0]
    assert "BL.loaded = S.org.id;" in line


def _block(start):
    i = JS.index(start)
    depth, j = 0, JS.index("{", i)
    for k in range(j, len(JS)):
        depth += {"{": 1, "}": -1}.get(JS[k], 0)
        if depth == 0:
            return JS[i:k + 1]
    raise AssertionError(start)


def test_export_csv_une_ligne_par_plateau():
    node = shutil.which("node")
    if not node:
        pytest.skip("node absent")
    consts = "\n".join(re.search(rf"  const {n} = .*", JS).group(0) for n in ("VERDICT", "FACTS", "FB", "FBI"))
    script = consts + "\n" + _block("function bilanCsv(desk)") + r"""
let out = '';
global.Blob = function (parts) { out = parts.join(''); };
global.URL = { createObjectURL: () => 'blob:', revokeObjectURL: () => {} };
global.document = { createElement: () => ({ click() {}, remove() {} }), body: { appendChild() {} } };
global.setTimeout = () => {};
const S = { desks: [{ id: 'd1', code: 'P75' }, { id: 'd2', code: 'P13' }] };
const BL = { names: { greve: 'Grève transports' }, fb: [{ signal_id: 's1', desk_id: 'd1', verdict: 'acted', impact: 'high' }],
  sigs: [{ id: 's1', created_at: '2026-12-10T08:00:00Z', expected_at: '2026-12-11T06:00:00Z',
           evidence: { pattern: 'greve', impacts: [{ desk: 'P75', uplift: 20 }, { desk: 'P13', uplift: 10 }],
             outcome: { verdict: 'confirme', from: '2026-12-11T06:00:00Z', until: '2026-12-11T20:00:00Z',
               facts: { status: 'confirme', places: ['Paris'] },
               desks: { P75: { verdict: 'confirme', predicted: 20, observed: 31.5, value: 420, ref: 320, lead_h: 22 } } } } },
         { id: 's2', created_at: '2026-12-15T08:00:00Z', evidence: { pattern: 'x;y', impacts: [] } }] };
const n = bilanCsv('');
const n75 = bilanCsv('P75');
console.log(JSON.stringify({ n, n75, csv: out }));
"""
    res = subprocess.run([node, "-e", script], capture_output=True, text=True, timeout=30)
    assert res.returncode == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["n"] == 3 and out["n75"] == 1          # s1 × 2 plateaux + s2 sans plateau ; filtre P75 : 1 ligne
    lines = out["csv"].lstrip("\ufeff").split("\r\n")
    assert lines[0].startswith("date;faisceau;debut;fin;plateau;hausse_annoncee_pct;hausse_mesuree_pct")
    row = lines[1].split(";")
    assert row[1] == "Grève transports" and row[4] == "P75" and row[5] == "20" and row[6] == "31,5"
    assert "Événement constaté" in lines[1] and "utile, on a agi" in lines[1] and "fort" in lines[1]
