"""v0.201 : rayon d'action des incidents (zones officielles, séismes, estimations), correction par les dégâts constatés."""
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from veille import cap_monde, dedupe, minimap, notify, portee as P
from veille.connectors import cap_carte, jtwc, meteoalarm, nws
from veille.model import make_event, to_iso

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 25, 18, tzinfo=timezone.utc)


def _box(lat, lon, d=0.5):
    return [[lat - d, lon - d], [lat - d, lon + d], [lat + d, lon + d], [lat + d, lon - d]]


def _ev(i, cat="flood", lat=45.0, lon=5.0, h=0, sev=3, **k):
    d = to_iso(NOW + timedelta(hours=h))
    return {**make_event(id=str(i), source="Press", category=cat, severity=sev, title=k.pop("title", "Homes damaged"), date=d, lat=lat, lon=lon, url="https://x/1",
                         precision="city", country="FR", tags=["press"]), **k}


# ------------------------------------------------------------------ le cas signalé par Stef
CAP = """<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><identifier>c1</identifier><msgType>Alert</msgType><info><language>en-CA</language><event>blizzard</event>
<severity>Severe</severity><onset>2026-12-25T14:43:00Z</onset><expires>2026-12-26T08:41:00Z</expires><senderName>Environment Canada</senderName><headline>orange warning - blizzard</headline>
{}</info></alert>"""
AREA = "<area><areaDesc>{}</areaDesc><polygon>{}</polygon></area>"


def test_trois_zones_eloignees_font_trois_fiches():
    zones = {"Nain and vicinity": (56.5, -61.7), "Quaqtaq": (61.0, -69.6), "Simcoe - Delhi - Norfolk": (42.8, -80.4)}
    a = cap_monde.parse_cap(CAP.format("".join(AREA.format(n, " ".join(f"{y},{x}" for y, x in [*_box(*c), _box(*c)[0]])) for n, c in zones.items())))
    a.update(source="ca", pays="CA")
    ctx = SimpleNamespace(now=NOW, countries=SimpleNamespace(name=lambda i, la: "Canada", label_point=lambda i: (60, -95)), log=print)
    out = cap_carte.events_from([a], ctx, {})
    assert len(out) == 3 and len({e["id"] for e in out}) == 3
    for e in out:
        lat, lon = zones[e["place"]]
        assert abs(e["lat"] - lat) < .1 and abs(e["lon"] - lon) < .1 and e["precision"] == "region"   # plus au milieu du Québec
        assert P.initial(e)["basis"] == "official" and 50 < P.initial(e)["km"] < 90 and e["zone"]["by"] == "Environment Canada"
    again = cap_carte.events_from([a], ctx, {})
    assert [e["id"] for e in again] == [e["id"] for e in out]


def test_zones_voisines_ensemble():
    assert P.clusters([[0, 0, 1, 1], [1, 1, 2, 2], [1.5, 2.5, 2, 3]]) == [[0, 1, 2]]
    assert len(P.clusters([[0, 0, 1, 1], [10, 0, 11, 1]])) == 2


# ------------------------------------------------------------------ calcul
def test_seismes():
    assert 40 < P.quake_km(6, 10, 5) < 75 and 15 < P.quake_km(6, 10, 6) < 35
    assert P.quake_km(6, 100, 5) < P.quake_km(6, 10, 5) and P.quake_km(4, 10, 6) == 0
    q = _ev(1, "earthquake", title="M 6.0 - 12 km SSE of X", summary="Magnitude 6.0 (mww), depth 10 km", precision="exact")
    assert P.magnitude(q) == (6.0, 10.0) and P.initial(q) == {"km": P.quake_km(6, 10, 5), "basis": "model", "core": P.quake_km(6, 10, 6)}
    assert P.initial({**q, "title": "Séisme en Turquie", "summary": ""}) is None


def test_seulement_quand_c_est_pertinent():
    assert P.initial(_ev(1))["basis"] == "estimate" and P.initial(_ev(1, sev=4))["km"] > P.initial(_ev(1, sev=2))["km"]
    for cat in ("terrorism", "crime", "political", "cyber", "health", "infrastructure", "drought"):
        assert P.initial(_ev(1, cat)) is None
    assert P.initial(_ev(1, precision="country")) is None
    assert P.initial(_ev(1, source="Meteoalarm", precision="region", tags=[])) is None   # vigilance sans zone connue : pas de cercle inventé


def test_cyclone_nws_departements():
    t = "MAX SUSTAINED WINDS - 085 KT, GUSTS 105 KT\n RADIUS OF 064 KT WINDS - 030 NM NORTHEAST QUADRANT\n RADIUS OF 034 KT WINDS - 120 NM NORTHEAST QUADRANT\n 110 NM SOUTHEAST QUADRANT\n 090 NM SOUTHWEST QUADRANT\n 100 NM NORTHWEST QUADRANT\n REPEAT POSIT\n RADIUS OF 034 KT WINDS - 200 NM NORTHEAST QUADRANT"
    assert jtwc.warning_text(t)["r34"] == 120
    assert nws._rings({"type": "Polygon", "coordinates": [[[-90, 30], [-89, 30], [-89, 31], [-90, 30]]]}) == [[[30, -90], [30, -89], [31, -89], [30, -90]]]
    lat, lon, km = meteoalarm.locate(["Var", "Alpes-Maritimes"], "FR", None)
    assert 43 < lat < 44.5 and 45 < km < 130


def test_polygone_allege():
    import math
    ring = [[45 + math.sin(i / 100 * 6.283), 5 + math.cos(i / 100 * 6.283)] for i in range(100)]
    z = P.zone_of([ring])
    assert len(z["p"][0]) == P.MAX_VERTICES and P.in_ring(45, 5, z["p"][0]) and not P.in_ring(47, 5, z["p"][0]) and 100 < z["km"] < 140
    assert P.zone_of([]) is None


def test_fusion_de_vigilances_voisines():
    mk = lambda i, lat: {**_ev(i, "storm", lat, 5.0, source="NWS", tags=[]), "zone": {"km": 70, "p": [_box(lat, 5.0)], "by": "NWS"}, "end": f"2026-12-2{i}T00:00:00+00:00"}
    e = dedupe._combine([mk(6, 45.0), mk(7, 46.0)])
    assert len(e["zone"]["p"]) == 2 and e["lat"] == 45.5 and e["zone"]["km"] > 90 and e["end"].startswith("2026-12-27")


# ------------------------------------------------------------------ sites
def test_site_dans_la_zone():
    e = {**_ev(1, "storm"), "zone": {"km": 70, "p": [_box(45, 5)]}, "reach": {"km": 70, "basis": "official"}}
    assert P.covers(e, 45.4, 5.4) and not P.covers(e, 45.6, 5)          # dans le contour, pas seulement dans le cercle
    assert P.covers_target(e, {"points": [[48, 2], [45.1, 5.1]]})
    assert not P.covers({**e, "zone": {}, "reach": {"km": 70, "basis": "estimate"}}, 45, 5)   # une estimation ne déclenche rien
    assert notify._nearest_site(e, [{"name": "Dépôt", "lat": 45.45, "lon": 5.45, "radius_km": 10}])[0] == "Dépôt"


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_page_et_robot_d_accord():
    evs = [{"lat": 45, "lon": 5, "zone": {"p": [_box(45, 5)]}, "reach": {"km": 70, "basis": "official"}}, {"lat": 45, "lon": 5, "reach": {"km": 60, "basis": "model"}},
           {"lat": 45, "lon": 5, "reach": {"km": 60, "basis": "estimate"}}, {"lat": 45, "lon": 5}]
    sites = [{"lat": 45.4, "lon": 5.4}, {"lat": 45.6, "lon": 5}, {"lat": 45.52, "lon": 5}, {"points": [[50, 5], [45.1, 5]]}]
    js = f"globalThis.window=globalThis;require({json.dumps(str(ROOT / 'docs/portee.js'))});console.log(JSON.stringify({json.dumps(evs)}.map(e=>{json.dumps(sites)}.map(s=>AngorReach.covers(e,s)))))"
    out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert out == [[P.covers_target(e, s) for s in sites] for e in evs]


# ------------------------------------------------------------------ rétro-ingénierie
def _history(ratio, n=8, per=4, noise=0):
    """n inondations estimées à 20 km ; pour chacune, `per` dégâts étalés jusqu'à ratio × 20 km."""
    out = []
    for i in range(n):
        lat = -40 + i * 10
        out.append(_ev(f"a{i}", lat=lat, lon=0.0, h=-60))
        for j in range(per):
            km = 20 * ratio * ((j + 1) / per) ** 0.5
            out.append(_ev(f"d{i}{j}", lat=lat + km / 110.57 * (1 if j % 2 else -1), lon=0.0, h=-50 + j))
    return out


def test_rayon_trop_petit_est_agrandi_et_inversement():
    big, small = P.learn(_history(1.8))[0]["flood|estimate"], P.learn(_history(0.4))[0]["flood|estimate"]
    assert big["events"] == 8 and big["k"] > 1.2 and small["k"] < 0.75
    assert P.learn(_history(1.8, n=2))[0]["flood|estimate"]["k"] == 1.0      # trop peu de cas : aucune correction


def test_bruit_de_fond_n_agrandit_pas_le_rayon():
    import random
    rnd = random.Random(3)
    assert P.factor([3 * rnd.random() ** .5 for _ in range(300)])[0] is None      # dégâts au hasard : rien à conclure
    k, _net = P.factor([rnd.random() ** .5 for _ in range(200)] + [3 * rnd.random() ** .5 for _ in range(60)])
    assert 0.8 < k < 1.05


def test_zone_officielle_mesuree_jamais_corrigee():
    evs = []
    for i in range(8):
        lat = -40 + i * 10
        evs.append({**_ev(f"w{i}", "storm", lat, 0.0, h=-20, source="NWS", tags=[]), "zone": {"km": 70, "p": [_box(lat, 0.0)]}, "end": to_iso(NOW)})
        evs += [_ev(f"x{i}", "storm", lat + .2, .2, h=-10), _ev(f"y{i}", "storm", lat + .9, 0.0, h=-8)]
    s = P.learn(evs)[0]["storm|official"]
    assert (s["n"], s["inside"], s["k"]) == (16, 8, 1.0)


def test_etape_complete_et_memoire():
    evs, state = _history(1.8), {}
    t = P.run(evs, state, NOW, log=lambda *_: None)
    k = state["portee"]["k"]["flood|estimate"]
    assert k > 1.2 and evs[0]["reach"] == {"km": round(20 * k), "basis": "estimate", "k": k}
    assert evs[0]["reach_check"]["n"] == 4 and t["rows"][0]["used"] == k and t["history"][0]["to"] == k
    P.run(_history(0.4), state, NOW + timedelta(days=2), log=lambda *_: None)
    assert state["portee"]["k"]["flood|estimate"] == k                       # revu une fois par semaine au plus
    P.run(_history(0.4), state, NOW + timedelta(days=8), log=lambda *_: None)
    assert state["portee"]["k"]["flood|estimate"] < 1
    assert not P.is_damage(_ev(1, title="Storm warning issued for the weekend")) and not P.is_damage(_ev(1, precision="region"))


def test_carte_de_l_email_et_telegram_en_veille(monkeypatch):
    e = {**_ev(1, "storm"), "zone": {"km": 70, "p": [_box(45, 5)]}, "reach": {"km": 70, "basis": "official"}}
    assert minimap.radius_for(e) == 70 and (minimap.render(e) or b"\x89PNG").startswith(b"\x89PNG")
    monkeypatch.setattr(notify, "secret", lambda k: "x")
    assert notify.TELEGRAM_ON is False and notify._telegram(["a"], print) is False


def test_tres_grande_zone_et_anciennes_fiches():
    """v0.202 : constaté en production. Un dégât à 300 km du bord d'une zone de 600 km n'est pas « proche » ; les fiches CAP d'avant
    la v0.201, mal placées, sont bien effacées quand la signature de la source change."""
    big = {**_ev(1, "storm", 0.0, 0.0), "zone": {"km": 600, "p": [_box(0, 0, 4)]}}
    b = P.initial(big)
    assert P.rho(big, b, 3.9, 0) <= 1 < P.rho(big, b, 4.5, 0) < 2 and P.rho(big, b, 6.8, 0) > 3
    import collecte
    src = next(s for s in json.loads((ROOT / "config/sources.json").read_text(encoding="utf-8"))["sources"] if s["id"] == "cap_carte")
    assert collecte.id_prefix(src) == "capmonde-"
