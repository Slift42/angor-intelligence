"""v0.77 : une seule note pays + sa tendance (au lieu du niveau et de Pulse côte à côte) ; onglet Trafic retiré."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

APP = Path("docs/app-textes.js").read_text(encoding="utf-8") + Path("docs/app.js").read_text(encoding="utf-8")
HTML = Path("docs/index.html").read_text(encoding="utf-8")
NODE = shutil.which("node")


def test_trafic_retire():
    assert 'data-space="trafic"' not in HTML and 'data-body="air"' not in HTML and "traffic-view" not in HTML
    assert "trafic: ['air', 'sea']" not in APP and "function renderTraffic" not in APP
    assert not Path("veille/traffic.py").exists()
    assert "function transportSection(r)" in APP   # les avis officiels aériens et maritimes restent


def test_une_note_et_une_tendance():
    assert 'value="pulse"' not in HTML and '<option value="trend" data-i18n="sort_trend">' in HTML
    assert "pulseChip(" not in APP and "pulseSection(" not in APP and "${riskTrendChip(x.iso)}" in APP
    assert APP.count("sort_trend:") == 2 and APP.count("trend_hint:") == 2


@pytest.mark.skipif(not NODE, reason="node absent")
def test_sens_de_la_tendance():
    code = APP[APP.index("  function trendOf(iso) {"):APP.index("  const TREND_ICON")]
    js = ("const PULSE=JSON.parse(process.argv[1]);" + code +
          ";process.stdout.write(JSON.stringify(['A','B','C','D'].map(i=>(trendOf(i)||{}).kind||null)))")
    pulse = {"A": {"value": 30, "d7": -8}, "B": {"value": 80, "d7": 4}, "C": {"value": 50, "d7": 1}, "D": {"value": 50, "d7": None}}
    out = subprocess.run([NODE, "-e", js, json.dumps(pulse)], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == ["up", "down", "flat", None]   # stabilité en baisse = risque en hausse
