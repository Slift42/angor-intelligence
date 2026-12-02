"""Chaînes de risque mondiales (étape 5, v0.34) : configuration, TAF, FAA, vigilances CAP, climat local NASA POWER,
rotation des prévisions et étape complète (réseau simulé)."""
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import aviation, cap_monde, chains, chains_monde

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "docs" / "foresight-chains.js"
NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)
T0 = int((NOW - timedelta(days=1)).timestamp())
HOURS = 24 * 8


# ------------------------------------------------------------------ configuration
def test_configuration_publiable_et_identique_cote_js():
    cs, pts = chains_monde.load()
    assert len(cs) == 7 and len(pts) > 800
    assert chains_monde.validate(cs, pts) == []
    assert chains.needed_vars(cs) <= set(chains.VARIABLES)
    assert set(chains_monde.VARIABLES) <= set(chains.VARIABLES)
    assert all(c["pays"] == "MONDE" and c["code"].endswith("_MONDE") for c in cs)
    assert {"w-apt-lhr", "w-apt-fra", "w-apt-gva"} <= {p["id"] for p in pts}
    assert not any(p["pays"] == "FR" and 41 <= p["lat"] <= 51.5 and -5.5 <= p["lon"] <= 10 for p in pts)   # métropole à part
    kinds = {p["type"] for p in pts}
    assert kinds == {"capitale", "ville", "aeroport"}
    assert all(p.get("icao") for p in pts if p["type"] == "aeroport")
    node = shutil.which("node")
    if not node:
        pytest.skip("node absent")
    js = "const C=require(process.argv[1]);let r='';process.stdin.on('data',c=>r+=c).on('end',()=>{const i=JSON.parse(r);" \
         "console.log(JSON.stringify(i.chains.flatMap(c=>C.validate(c,i.vars))))})"
    out = subprocess.run([node, "-e", js, str(ENGINE)], input=json.dumps({"chains": cs, "vars": chains.VARIABLES}),
                         capture_output=True, text=True, check=True, encoding="utf-8")
    assert json.loads(out.stdout) == []


# ------------------------------------------------------------------ aviation
def test_taf_groupes_tempo_et_prob():
    t = T0 + 24 * 3600
    taf = {"icaoId": "EGLL", "validTimeFrom": t, "validTimeTo": t + 24 * 3600, "fcsts": [
        {"timeFrom": t, "timeTo": t + 24 * 3600, "fcstChange": None, "wspd": 12, "wgst": None, "visib": "6+", "wxString": None},
        {"timeFrom": t + 3600, "timeTo": t + 4 * 3600, "fcstChange": "TEMPO", "wspd": 20, "wgst": 45, "visib": 0.12, "wxString": "FG"},
        {"timeFrom": t + 6 * 3600, "timeTo": t + 9 * 3600, "fcstChange": "PROB", "probability": 30, "wspd": 15, "visib": 3,
         "wxString": "TSRA"},
        {"timeFrom": t + 10 * 3600, "timeTo": t + 12 * 3600, "fcstChange": "FM", "wspd": 8, "visib": 800, "wxString": "FZDZ"},
    ]}
    times = [t - 3600 + h * 3600 for h in range(14)]
    s = aviation.taf_series(taf, times)
    assert s["taf_visibilite"][0] is None                       # avant la validité
    assert s["taf_visibilite"][1] == 10000 and s["taf_rafales"][1] == round(12 * 1.852)
    assert s["taf_visibilite"][3] == round(0.12 * 1609.344)     # TEMPO brouillard : le pire cas compte
    assert s["taf_rafales"][3] == round(45 * 1.852)
    assert s["taf_orage"][8] == 0.3 and s["taf_visibilite"][8] == 10000   # PROB30 : orage pondéré, visibilité ignorée
    assert s["taf_visibilite"][12] == 800 and s["taf_verglacant"][12] == 1  # FM : nouvelle situation, mètres
    assert aviation.icao({"iata": "CDG"}) == "LFPG" and aviation.icao({"icao": "KJFK"}) == "KJFK"


def test_etat_faa():
    xml = """<AIRPORT_STATUS_INFORMATION><Update_Time>x</Update_Time>
      <Delay_type><Name>Ground Stops</Name><Ground_Stop_List><Program><ARPT>SFO</ARPT></Program></Ground_Stop_List></Delay_type>
      <Delay_type><Name>Ground Delay Programs</Name><Ground_Delay_List><Ground_Delay><ARPT>EWR</ARPT></Ground_Delay>
      </Ground_Delay_List></Delay_type>
      <Delay_type><Name>General Arrival/Departure Delay Info</Name><Arrival_Departure_Delay_List><Delay><ARPT>ORD</ARPT></Delay>
      </Arrival_Departure_Delay_List></Delay_type></AIRPORT_STATUS_INFORMATION>"""
    assert aviation.parse_faa(xml) == {"SFO": 1.0, "EWR": 0.8, "ORD": 0.6}
    assert aviation.parse_faa("<!DOCTYPE x [<!ENTITY a 'b'>]><x/>") == {} and aviation.parse_faa("pas du xml") == {}
    now_s = T0 + 30 * 3600
    assert aviation.faa_series(1.0, [now_s - 7200, now_s, now_s + 5 * 3600], now_s) == [0, 1.0, 0]


# ------------------------------------------------------------------ vigilances CAP
CAP = """<?xml version="1.0"?><alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
<identifier>{ident}</identifier><sender>met@example.org</sender><sent>2026-12-02T06:00:00+00:00</sent>
<msgType>{msg}</msgType><references>{refs}</references>
<info><language>es</language><event>Aviso de vientos fuertes</event><severity>Severe</severity>
<onset>2026-12-03T00:00:00+00:00</onset><expires>2026-12-04T00:00:00+00:00</expires><senderName>SMN</senderName>
<area><areaDesc>Buenos Aires</areaDesc><polygon>-34,-59 -34,-58 -35,-58 -35,-59 -34,-59</polygon></area></info>
<info><language>en-US</language><event>Strong wind warning</event><severity>Severe</severity>
<onset>2026-12-03T00:00:00+00:00</onset><expires>2026-12-04T00:00:00+00:00</expires><headline>Strong winds</headline>
<area><areaDesc>Buenos Aires</areaDesc><polygon>-34,-59 -34,-58 -35,-58 -35,-59 -34,-59</polygon></area></info></alert>"""
RSS = """<rss><channel><item><title>a</title><link>https://cap.example.org/a1.xml</link></item>
<item><title>b</title><link>https://cap.example.org/a2.xml</link></item></channel></rss>"""
ATOM = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>x</id>
<link rel="alternate" type="text/html" href="https://x.org/page"/>
<link rel="related" type="application/cap+xml" href="https://x.org/a.cap"/></entry></feed>"""


def test_cap_lecture_zone_et_annulation():
    a = cap_monde.parse_cap(CAP.format(ident="A1", msg="Alert", refs=""))
    assert a["var"] == "vigilance_vent" and a["niveau"] == 2 and a["emetteur"] == "met@example.org"   # info anglaise
    assert a["fin"] - a["debut"] == 24 * 3600 and a["bbox"] == [-35.0, -59.0, -34.0, -58.0]
    ba = {"id": "x", "nom": "Buenos Aires", "pays": "AR", "lat": -34.6, "lon": -58.4}
    assert cap_monde.touches(a, ba) and not cap_monde.touches(a, {**ba, "lat": -33.0})
    nogeo = {**a, "polygones": [], "cercles": [], "bbox": None, "pays": "AR", "zones": ["Provincia de Buenos Aires"]}
    assert cap_monde.touches(nogeo, ba) and not cap_monde.touches(nogeo, {**ba, "pays": "UY"})
    assert cap_monde.feed_links(RSS) == ["https://cap.example.org/a1.xml", "https://cap.example.org/a2.xml"]
    assert cap_monde.feed_links(ATOM) == ["https://x.org/a.cap"]
    assert cap_monde.feed_links(CAP.format(ident="A1", msg="Alert", refs="")) == [None]
    assert cap_monde._cancelled("met@example.org,A1,2026-12-02T06:00:00+00:00") == {"A1"}
    ts = [datetime(2026, 12, 3, 0), datetime(2026, 12, 3, 12), datetime(2026, 12, 5)]
    times = [int(d.replace(tzinfo=timezone.utc).timestamp()) for d in ts]
    assert cap_monde.series([a], [ba], times) == {"x": {"vigilance_vent": [2, 2, 0]}}
    assert cap_monde.event_var("Public service notice") is None and cap_monde.event_var("Ukraine") is None


def test_cap_passage_complet(monkeypatch):
    class R:
        def __init__(self, text):
            self.text = text
    pages = {"https://feed.example.org/rss.xml": RSS,
             "https://cap.example.org/a1.xml": CAP.format(ident="A1", msg="Alert", refs=""),
             "https://cap.example.org/a2.xml": CAP.format(ident="A2", msg="Cancel", refs="met@example.org,A1,2026")}
    reg = {"sources": [{"source": {"sourceId": "ar-smn-es", "capAlertFeed": "https://feed.example.org/rss.xml",
                                   "capAlertFeedStatus": "operating", "authorityCountry": "AR"}}]}
    monkeypatch.setattr(cap_monde.http, "get_json", lambda url, **k: reg)
    monkeypatch.setattr(cap_monde.http, "get", lambda url, **k: R(pages[url]))
    state, logs = {}, []
    alerts = cap_monde.run(state, NOW, {}, logs.append)
    assert alerts == [] and "A1" not in state["alerts"]           # A2 annule A1
    pages["https://cap.example.org/a2.xml"] = CAP.format(ident="A2", msg="Alert", refs="")
    state["polled"], state["seen"] = {}, {}
    alerts = cap_monde.run(state, NOW, {}, logs.append)
    assert {a["id"] for a in alerts} == {"A1", "A2"} and alerts[0]["pays"] == "AR"
    assert cap_monde.run(state, NOW + timedelta(minutes=30), {}, logs.append)   # flux pas encore à relire : mémoire
    assert cap_monde.run(state, NOW + timedelta(days=3), {}, logs.append) == []  # expirées
    monkeypatch.setattr(cap_monde.http, "get", lambda *a, **k: (_ for _ in ()).throw(OSError("réseau")))
    assert cap_monde.run({"sources": reg and cap_monde.parse_sources(reg), "sources_at": NOW.isoformat()}, NOW, {}, logs.append) == []


# ------------------------------------------------------------------ climat local
def test_climat_power_et_variables_relatives():
    days = {f"2014{i:04d}": i for i in range(1, 1001)}
    doc = {"header": {"fill_value": -999}, "properties": {"parameter": {
        "T2M_MAX": {k: 20 + (v % 100) / 10 for k, v in days.items()},
        "T2M_MIN": {k: (v % 100) / 10 for k, v in days.items()},
        "WS10M_MAX": {k: 5 + (v % 10) for k, v in days.items()},
        "PRECTOTCORR": {k: (-999 if v == 1 else (v % 50)) for k, v in days.items()}}}}
    c = chains_monde.climate_from_power(doc)
    assert 29 < c["t95"] < 30 and c["t05"] < 1 and c["w98"] == pytest.approx(14 * 3.6) and 48 <= c["r99"] <= 49
    assert chains_monde.climate_from_power({"properties": {"parameter": {}}}) is None
    s = {"time": [0, 1], "vars": {"temperature": [c["t95"] + 2, None], "vent": [c["w98"] * 1.5, 0], "pluie": [c["r99"], 0]}}
    d = chains_monde.derived(s, c)
    assert d["chaleur_rel"] == [2.0, None] and d["vent_rel"][0] == 1.5 and d["pluie_rel"][0] == 1.0
    assert chains_monde.derived(s, None) == {}
    assert chains_monde.cell(48.86, 2.35) == "48.5,2.0" and chains_monde.cell(-33.9, -70.7) == "-34.0,-71.0"


# ------------------------------------------------------------------ prévisions par rotation
def _om(gust=30.0, wind=15.0, temp=12.0, vis=20000.0, rain=0.0):
    t = [T0 + h * 3600 for h in range(HOURS)]
    return {"hourly": {"time": t, "wind_gusts_10m": [gust] * HOURS, "wind_speed_10m": [wind] * HOURS,
                       "precipitation": [rain] * HOURS, "snowfall": [0.0] * HOURS, "temperature_2m": [temp] * HOURS,
                       "relative_humidity_2m": [70] * HOURS, "visibility": [vis] * HOURS, "weather_code": [3] * HOURS}}


def test_rotation_par_lots_et_fraicheur(monkeypatch):
    _, pts = chains_monde.load()
    calls = []

    def fake(url, params=None, **k):
        calls.append(len(params["latitude"].split(",")))
        return [_om() for _ in params["latitude"].split(",")]
    monkeypatch.setattr(chains_monde.http, "get_json", fake)
    monkeypatch.setattr(chains_monde.time, "sleep", lambda s: None)
    cfg, store = dict(chains_monde.DEFAULTS), {}
    assert chains_monde.fetch_rotation(pts, store, NOW, cfg, print) == 200 and calls == [100, 100]
    assert chains_monde.fetch_rotation(pts, store, NOW + timedelta(minutes=30), cfg, print) == 200   # les suivants
    first = sorted(store["at"])[:1]
    n = chains_monde.fetch_rotation(pts, store, NOW + timedelta(hours=7), cfg, print)
    assert n == 200 and len(store["series"]) == 600 and first
    # ordre : jamais lus d'abord, puis les plus anciens
    never = [p["id"] for p in pts if p["id"] not in store["at"]]
    assert len(never) == len(pts) - 600


# ------------------------------------------------------------------ étape complète
def test_etape_mondiale_de_bout_en_bout(monkeypatch, tmp_path):
    if not shutil.which("node"):
        pytest.skip("node absent")
    _, pts = chains_monde.load()
    by_ll = {(f"{p['lat']:.3f}", f"{p['lon']:.3f}"): p for p in pts}
    clim = {"t95": 30.0, "t05": -5.0, "w98": 40.0, "r99": 40.0}

    def get_json(url, params=None, **k):
        if "open-meteo" in url:
            out = []
            for la, lo in zip(params["latitude"].split(","), params["longitude"].split(",")):
                p = by_ll[(la, lo)]
                out.append(_om(wind=70.0 if p["nom"] == "Manila" else 15.0, vis=20000.0))
            return out
        if "power.larc" in url:
            raise OSError("pas de climat dans ce test : seuils relatifs fournis par le fichier")
        if "aviationweather" in url:
            t = T0 + 24 * 3600
            return [{"icaoId": "EGLL", "validTimeFrom": t, "fcsts": [{"timeFrom": t, "timeTo": t + 24 * 3600, "fcstChange": None,
                                                                    "wspd": 8, "visib": 0.06, "wxString": "FG"}]}]
        if "severeweather" in url:
            return {"sources": []}
        raise AssertionError(url)

    class R:
        text = ("<AIRPORT_STATUS_INFORMATION><Ground_Stop_List><Program><ARPT>JFK</ARPT></Program></Ground_Stop_List>"
                "</AIRPORT_STATUS_INFORMATION>")
    monkeypatch.setattr(chains_monde.http, "get_json", get_json)
    monkeypatch.setattr(cap_monde.http, "get_json", get_json)
    monkeypatch.setattr(aviation.http, "get_json", get_json)
    monkeypatch.setattr(aviation.http, "get", lambda *a, **k: R())
    monkeypatch.setattr(chains_monde.time, "sleep", lambda s: None)
    monkeypatch.setattr(chains_monde, "DIR", tmp_path / "cfg")
    (tmp_path / "cfg").mkdir()
    for f in (ROOT / "config/foresight/chains/monde").glob("*.json"):
        shutil.copy(f, tmp_path / "cfg" / f.name)
    cells = {chains_monde.cell(p["lat"], p["lon"]): clim for p in pts}
    (tmp_path / "cfg" / "climat_monde.json").write_text(json.dumps({"cells": cells}), encoding="utf-8")
    settings = {"chains_monde": {"lots_par_passage": 10}}
    logs = []
    res, n = chains_monde.run([{"source": "GDACS", "category": "cyclone", "severity": 4, "lat": 14.6, "lon": 121.0}],
                              [], settings, logs.append, now=NOW, data_dir=tmp_path)
    by = {r["code"]: r for r in res}
    assert n == len(pts) and len(by) == 7
    manila = {p["nom"] for p in by["TEMPETE_MONDE"]["points"]}
    assert "Manila" in manila and by["TEMPETE_MONDE"]["level"] == "alerte"          # vent 70/40 et cyclone rouge
    apt = {p["nom"]: p for p in by["AEROPORT_MONDE"]["points"]}
    assert apt["London (LHR)"]["level"] == "prealerte"                                # brouillard TAF plafonné
    assert apt["New York (JFK)"]["level"] == "alerte"                                 # arrêt au sol FAA
    assert all(r["zone"] == "MONDE" for r in res) and (tmp_path / "chains_monde.json").exists()
    assert any("Chaînes monde" in m and "TAF" in m for m in logs)
    assert by["CHALEUR_MONDE"]["level"] == "calme"


def test_page_regroupe_france_et_monde(monkeypatch, tmp_path):
    page = chains.page_payload([{"code": "TEMPETE_HAB", "impacts": [{"secteur": "habitation"}]}], NOW, 300,
                               [{"code": "TEMPETE_MONDE", "zone": "MONDE", "impacts": [{"secteur": "voyage"}]}], 900)
    assert [c["zone"] for c in page["chains"]] == ["FR", "MONDE"] and page["points_monde"] == 900
    assert page["sectors"] == ["habitation", "voyage"] and "NASA POWER" in page["attribution"]["climat"]


def test_mondiale_ne_bloque_jamais(tmp_path):
    logs = []
    assert chains_monde.run([], [], {}, logs.append, now=NOW, data_dir=tmp_path) == ([], 0)      # réseau coupé
    assert chains_monde.run([], [], {"chains_monde": {"enabled": False}}, logs.append, now=NOW, data_dir=tmp_path) == ([], 0)
    src = (ROOT / "collecte.py").read_text(encoding="utf-8")
    assert "world_step=True" in src
