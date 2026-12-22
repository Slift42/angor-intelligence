"""Pertinence et situations (v0.75) : tri par distance aux sites puis gravité ; fiches d'une même situation regroupées."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

APP = Path("docs/app-textes.js").read_text(encoding="utf-8") + Path("docs/app.js").read_text(encoding="utf-8")
HTML = Path("docs/index.html").read_text(encoding="utf-8")
NODE = shutil.which("node")
_END = "lead: items[0], items }));\n  }\n"
CODE = APP[APP.index("  const nearBand = e =>"):APP.index(_END) + len(_END)]
H = 3600e3


def run(events, sort):
    stub = ("const state={sort:%s,localSites:[]};const store={get:()=>'x'};const D=null;"
            "function haversine(a,b,c,d){const r=x=>x*Math.PI/180;const h=Math.sin(r(c-a)/2)**2+Math.cos(r(a))*Math.cos(r(c))*"
            "Math.sin(r(d-b)/2)**2;return 12742*Math.asin(Math.sqrt(h));}") % json.dumps(sort)
    js = stub + CODE + ";const ev=JSON.parse(process.argv[1]);process.stdout.write(JSON.stringify({" \
        "order:sorted(ev).map(e=>e.id),sits:situations(ev).map(g=>g.items.map(e=>e.id))}))"
    out = subprocess.run([NODE, "-e", js, json.dumps(events)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def ev(i, cat, lat, lon, h, sev=2, near=None, country="FR"):
    return {"id": i, "category": cat, "lat": lat, "lon": lon, "_t": 1.8e12 + h * H, "severity": sev, "country": country,
            "_near": [{"d": near}] if near is not None else []}


@pytest.mark.skipif(not NODE, reason="node absent")
def test_pertinence_puis_gravite():
    evs = [ev("loin-critique", "attack", 43.3, 5.4, 0, sev=4), ev("site-40km", "crime", 48.5, 2.3, 0, sev=2, near=40),
           ev("site-5km", "crime", 48.85, 2.35, -5, sev=1, near=5), ev("site-8km-grave", "attack", 48.9, 2.3, -10, sev=3, near=8)]
    assert run(evs, "relevance")["order"] == ["site-8km-grave", "site-5km", "site-40km", "loin-critique"]
    assert run(evs, "severity")["order"][0] == "loin-critique" and run(evs, "date")["order"][0] in ("loin-critique", "site-40km")


@pytest.mark.skipif(not NODE, reason="node absent")
def test_situations_meme_pays_famille_lieu_et_temps():
    evs = [ev("a", "unrest", 48.85, 2.35, 0, sev=3), ev("b", "political", 48.86, 2.34, 10),      # même manif, Paris
           ev("c", "unrest", 48.87, 2.33, 40),                                                    # 40 h après : chaînée
           ev("d", "unrest", 45.76, 4.83, 5),                                                     # Lyon : trop loin
           ev("e", "crime", 48.85, 2.35, 1),                                                      # autre famille
           ev("f", "unrest", 48.85, 2.35, 2, country="BE"),                                       # autre pays
           ev("g", "unrest", 48.85, 2.35, 90)]                                                    # au-delà de 72 h
    sits = sorted(sorted(g) for g in run(evs, "severity")["sits"])
    assert sits == [["a", "b", "c"], ["d"], ["e"], ["f"], ["g"]]
    lead = next(g for g in run(evs, "severity")["sits"] if "a" in g)
    assert lead[0] == "a"   # la fiche la plus pertinente représente la situation


def test_interface():
    assert '<option value="relevance" data-i18n="sort_rel">' in HTML and 'id="group-sit"' in HTML
    assert "store.set('vs-sort', state.sort)" in APP and "store.set('vs-group-sit', state.groupSits)" in APP
    assert "sit_line: (n, p, h) =>" in APP and APP.count("n_alerts_sit:") == 2
