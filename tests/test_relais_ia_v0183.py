"""v0.183 : le relais IA coupe la réflexion interne (elle mangeait toute la réponse) et signale une réponse vide."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_requete_et_reponse_vide(tmp_path):
    mod = tmp_path / "worker.mjs"
    mod.write_text((ROOT / "tools" / "buddy-worker.js").read_text(encoding="utf-8"), encoding="utf-8")
    script = """
const w = (await import(process.argv[1])).default, sent = [];
const call = async (task, reply, env = {}) => { globalThis.fetch = async (u, o) => { sent.push(JSON.parse(o.body)); return new Response(JSON.stringify(reply)); };
  const r = await w.fetch(new Request('https://x.dev', { method: 'POST', headers: { Origin: 'https://angor.fr' }, body: JSON.stringify({ task, q: 'Mexico', context: 'c' }) }), env);
  return [r.status, await r.json()]; };
const ok = { content: [{ type: 'text', text: 'Synthèse.' }], usage: {} }, empty = { content: [{ type: 'thinking', thinking: '' }], stop_reason: 'max_tokens', usage: { output_tokens: 600 } };
const out = { brief: await call('brief', ok), vide: await call('brief', empty) };
await call('buddy', ok); await call('gonogo', ok); await call('brief', ok, { MODEL: 'claude-sonnet-5-6' });
console.log(JSON.stringify({ out, think: sent.map(b => b.thinking && b.thinking.type) }));
"""
    r = json.loads(subprocess.run(["node", "--input-type=module", "-e", script, str(mod)], capture_output=True, text=True, check=True).stdout)
    assert r["out"]["brief"] == [200, {"answer": "Synthèse.", "usage": {}}]
    assert r["out"]["vide"][0] == 502 and r["out"]["vide"][1]["error"] == "empty_max_tokens"
    assert r["think"] == ["disabled"] * 4 + [None]                      # un modèle qui réfléchit toujours refuserait « disabled »


def test_message_utile_dans_le_brief():
    js = (ROOT / "docs" / "brief.js").read_text(encoding="utf-8")
    assert "Quota IA du jour atteint" in js and "Empty answer, retry" in js
