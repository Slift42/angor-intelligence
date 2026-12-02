"""Chaînes de risque composées, étape 1 (v0.33) : configuration, moteur JS commun (node), lecture Open-Meteo simulée,
variables qualitatives (vigilances, grèves du contrôle aérien) et étape complète de la collecte (réseau coupé)."""
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import chains

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "docs" / "foresight-chains.js"
NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)
T0 = int((NOW - timedelta(days=2)).timestamp())          # past_days = 2
HOURS = 24 * 9                                           # 2 jours passés + 7 jours à venir


def node_js(script, payload):
    node = shutil.which("node")
    if not node:
        pytest.skip("node absent")
    out = subprocess.run([node, "-e", script, str(ENGINE)], input=json.dumps(payload), capture_output=True, text=True,
                         check=True, encoding="utf-8")
    return json.loads(out.stdout)


RUN = """
const C = require(process.argv[1]); let raw = '';
process.stdin.on('data', c => raw += c).on('end', () => { const inp = JSON.parse(raw); %s });
"""


# ------------------------------------------------------------------ configuration
def test_configuration_publiable():
    cs, pts = chains.load()
    assert chains.validate(cs, pts) == []
    assert {c["code"] for c in cs} == {"TEMPETE_HAB", "VERGLAS_AUTO", "FEU_HAB", "CRUE_HAB", "CANICULE_SANTE", "AEROPORT_TRAV"}
    assert 250 <= len(pts) <= 320
    assert len({p["dep"] for p in pts if p["type"] == "prefecture"}) == 96       # toutes les préfectures de métropole
    assert {"CDG", "ORY", "NCE", "LYS"} <= {p.get("iata") for p in pts}
    assert chains.needed_vars(cs) <= set(chains.VARIABLES)


def test_configuration_identique_cote_js():
    cs, _ = chains.load()
    out = node_js(RUN % "process.stdout.write(JSON.stringify(inp.chains.map(c => C.validate(c, inp.vars))))",
                  {"chains": cs, "vars": chains.VARIABLES})
    assert out == [[] for _ in cs]


def test_validate_signale_les_erreurs():
    bad = {"code": "X", "nom": {"fr": "x"}, "consequence": {"fr": "a", "en": "b"}, "impacts": [],
           "condition": {"op": "K", "k": 3, "items": [{"var": "inconnue", "de": 0, "a": 1, "label": {"fr": "a", "en": "b"}}]},
           "cascade": [{"code": "NULLE"}]}
    err = chains.validate([bad])
    assert any("nom" in e for e in err) and any("impact" in e for e in err)
    assert any("variable inconnue" in e for e in err) and any("1 ≤ k ≤ n" in e for e in err)
    assert any("cascade" in e for e in err)


# ------------------------------------------------------------------ moteur (node)
def test_rampes_operateurs_et_duree():
    script = RUN % """
      const s = {time: [0,1,2,3,4,5].map(h => h * 3600000), vars: {a: [0, 50, 100, 100, 100, 0], b: [1, 1, 0, 1, 1, 1], c: [0, 0, 0, 0, 0, 1]}};
      const A = {var: 'a', de: 0, a: 100}, B = {var: 'b', de: 0, a: 1}, Cc = {var: 'c', de: 0, a: 1};
      const deg = n => C.node(n, s).deg;
      process.stdout.write(JSON.stringify({
        ramp: [C.ramp(50, 0, 100), C.ramp(150, 0, 100), C.ramp(500, 1000, 200), C.ramp(1, 1, 1), C.ramp(null, 0, 1)],
        et: deg({op: 'ET', items: [A, B]}), ou: deg({op: 'OU', items: [A, Cc]}),
        k: deg({op: 'K', k: 2, items: [A, B, Cc]}),
        duree: deg(Object.assign({duree_h: 3}, A)),
        somme: C.node({var: 'a', agg: 'somme', sur_h: 2, de: 0, a: 200}, s).values,
        seq: deg({op: 'SEQ', ecart_h: 2, items: [Cc, A]}), seq2: deg({op: 'SEQ', ecart_h: 3, items: [{var: 'a', de: 99, a: 100}, Cc]}),
        absente: C.node({var: 'z', de: 0, a: 1}, s).missing }));"""
    out = node_js(script, {})
    assert out["ramp"] == [0.5, 1, 0.625, 1, 0]
    assert out["et"] == [0, 0.5, 0, 1, 1, 0]                 # minimum heure par heure
    assert out["ou"] == [0, 0.5, 1, 1, 1, 1]                 # maximum
    assert out["k"] == [0, 0.5, 0, 1, 1, 1]                  # 2e plus grand degré parmi 3 (b et c à l'heure 5)
    assert out["duree"] == [0, 0, 0, 0.5, 1, 0]              # minimum des 3 dernières heures (100 tenu de 2 à 4 h)
    assert out["somme"] == [0, 50, 150, 200, 200, 100]
    assert out["seq"] == [0, 0, 0, 0, 0, 0]                  # A (c) n'arrive qu'à la fin : pas de séquence
    assert out["seq2"] == [0, 0, 0, 0, 0, 1]                 # a = 100 aux heures 2-4, puis c à l'heure 5
    assert out["absente"] is True


def _series(hours=HOURS, **vars_):
    t = [(T0 + 3600 * h) * 1000 for h in range(hours)]
    return {"time": t, "vars": {k: (v if isinstance(v, list) else [v] * hours) for k, v in vars_.items()}}


def test_chaine_sur_un_point_explication_et_frise():
    cs, _ = chains.load()
    tempete = next(c for c in cs if c["code"] == "TEMPETE_HAB")
    gusts = [20] * HOURS
    for h in range(48 + 30, 48 + 34):        # J+1, 18 h à 22 h UTC : rafales à 110 km/h
        gusts[h] = 110
    script = RUN % "process.stdout.write(JSON.stringify(C.evaluatePoint(inp.chain, inp.s, Date.parse(inp.now))))"
    out = node_js(script, {"chain": tempete, "s": _series(rafales=gusts), "now": NOW.isoformat()})
    assert out["score"] == 1 and out["level"] == "alerte"
    assert out["debut"] == (T0 + 3600 * 78) * 1000           # 1re heure ≥ pré-alerte
    assert out["jours"][1] == 1 and out["jours"][0] == 0 and len(out["jours"]) >= 7
    ex = out["explication"]
    assert ex["op"] == "OU" and ex["criteres"][0]["valeur"] == 110 and ex["criteres"][0]["degre"] == 1
    assert ex["criteres"][1]["absente"] is True               # vigilance absente : degré 0, signalée


def test_exposition_minimum_de_points_et_impacts():
    cs, pts = chains.load()
    tempete = next(c for c in cs if c["code"] == "TEMPETE_HAB")      # min_points = 2
    gusts = [20] * HOURS
    for h in range(60, 66):
        gusts[h] = 90
    one = {pts[0]["id"]: _series(rafales=gusts)}
    two = {**one, pts[1]["id"]: _series(rafales=gusts)}
    script = RUN % "process.stdout.write(JSON.stringify(inp.sets.map(s => C.evaluateChain(inp.chain, inp.points, s, Date.parse(inp.now)))))"
    a, b = node_js(script, {"chain": tempete, "points": pts[:5], "sets": [one, two], "now": NOW.isoformat()})
    assert a["level"] == "surveiller" and a["exposition"]["prealerte"] == 1           # un point isolé : pas de pré-alerte
    assert b["level"] == "prealerte" and b["exposition"]["prealerte"] == 2 and b["score"] == 0.67
    hab = next(i for i in b["impacts"] if i["plateau"] == "HAB")
    assert hab["hausse_estimee"] == round(60 * 0.67)
    assert hab["debut"] == (T0 + 3600 * 60) * 1000 + 2 * 3600000                      # début + délai de 2 h
    assert a["impacts"][0]["hausse_estimee"] == 0 and a["impacts"][0]["debut"] is None
    assert b["exposition"]["population"] == pts[0]["pop"] + pts[1]["pop"]


def test_aeroport_seulement_aux_aeroports():
    cs, pts = chains.load()
    apt = next(c for c in cs if c["code"] == "AEROPORT_TRAV")
    fog = _series(visibilite=[100] * HOURS)
    ids = [p for p in pts if p["type"] == "aeroport"][:1] + [p for p in pts if p["type"] == "prefecture"][:1]
    script = RUN % "process.stdout.write(JSON.stringify(C.evaluateChain(inp.chain, inp.points, inp.s, Date.parse(inp.now))))"
    out = node_js(script, {"chain": apt, "points": ids, "s": {p["id"]: fog for p in ids}, "now": NOW.isoformat()})
    # brouillard seul : plafonné à la pré-alerte (visibilité des modèles peu fiable, réglage du 02/12)
    assert out["exposition"]["points"] == 1 and out["points"][0]["type"] == "aeroport" and out["level"] == "prealerte"
    assert out["points"][0]["explication"]["criteres"][0]["plafond"] == 0.65
    # brouillard + rafales de 110 km/h : l'alerte reste possible par le vent
    storm = _series(visibilite=[100] * HOURS, rafales=[115] * HOURS)
    out2 = node_js(script, {"chain": apt, "points": ids, "s": {p["id"]: storm for p in ids}, "now": NOW.isoformat()})
    assert out2["level"] == "alerte"


# ------------------------------------------------------------------ Open-Meteo simulé
def _om_item(n=HOURS, gust=20.0, code=3, rain=0.0, temp=10.0):
    return {"hourly": {"time": [T0 + 3600 * h for h in range(n)], "wind_gusts_10m": [gust] * n, "wind_speed_10m": [10.0] * n,
                       "precipitation": [rain] * n, "snowfall": [0.0] * n, "temperature_2m": [temp] * n,
                       "relative_humidity_2m": [80] * n, "visibility": [20000.0] * n, "weather_code": [code] * n}}


def test_lecture_open_meteo_par_lots(monkeypatch):
    _, pts = chains.load()
    calls = []

    def fake(url, params=None, **kw):
        calls.append(params)
        k = len(params["latitude"].split(","))
        return [_om_item(code=66) for _ in range(k)] if k > 1 else _om_item()
    monkeypatch.setattr(chains.http, "get_json", fake)
    cfg = {**chains.DEFAULTS, "batch": 100}
    out = chains.fetch_forecast(pts[:250], cfg, lambda m: None)
    assert len(calls) == 3 and len(out) == 250
    assert calls[0]["timeformat"] == "unixtime" and "wind_gusts_10m" in calls[0]["hourly"]
    s = out[pts[0]["id"]]
    assert set(s["vars"]) >= {"rafales", "pluie", "temperature", "visibilite", "pluie_verglacante"}
    assert s["vars"]["pluie_verglacante"][0] == 1                                    # code 66 = pluie verglaçante


def test_lot_en_echec_saute_sans_erreur(monkeypatch):
    _, pts = chains.load()
    n = {"i": 0}

    def flaky(url, params=None, **kw):
        n["i"] += 1
        if n["i"] == 1:
            raise TimeoutError
        return [_om_item() for _ in params["latitude"].split(",")]
    monkeypatch.setattr(chains.http, "get_json", flaky)
    logs = []
    out = chains.fetch_forecast(pts[:200], {**chains.DEFAULTS, "batch": 100}, logs.append)
    assert len(out) == 100 and any("lot 1" in m for m in logs)


# ------------------------------------------------------------------ variables qualitatives
def test_vigilances_et_greve_du_controle_aerien():
    _, pts = chains.load()
    brest = next(p for p in pts if p["nom"] == "Brest")
    quimper = next(p for p in pts if p["nom"] == "Quimper")
    lyon = next(p for p in pts if p["nom"] == "Lyon")
    cdg = next(p for p in pts if p.get("iata") == "CDG")
    times = [T0 + 3600 * h for h in range(HOURS)]
    events = [
        {"source": "Meteoalarm", "country": "FR", "severity": 3, "category": "storm", "start": "2026-12-03T06:00:00Z",
         "title": "Vigilance orange vent – France (2 zones)", "place": "Finistère, Morbihan", "summary": "Vent violent."},
        {"source": "Vigicrues", "country": "FR", "severity": 4, "category": "flood", "start": "2026-12-02T10:00:00Z",
         "title": "Vigilance rouge crues : Rhône", "lat": lyon["lat"] + 0.1, "lon": lyon["lon"], "place": "Rhône"},
        {"source": "Press", "country": "FR", "severity": 3, "category": "storm", "start": "2026-12-03T06:00:00Z",
         "title": "Tempête : vent violent dans le Finistère", "place": "Finistère"},
    ]
    agenda = [{"d": "2026-12-04", "iso": "FR", "type": "strike", "t_fr": "Grève des contrôleurs aériens (préavis DGAC)"},
              {"d": "2026-12-05", "iso": "FR", "type": "strike", "t_fr": "Grève SNCF"}]
    q = chains.qualitative([brest, quimper, lyon, cdg], times, events, agenda)
    h6 = times.index(int(datetime(2026, 12, 3, 6, tzinfo=timezone.utc).timestamp()))
    assert q[brest["id"]]["vigilance_vent"][h6] == 3 and q[brest["id"]]["vigilance_vent"][h6 - 1] == 0
    assert q[quimper["id"]]["vigilance_vent"][h6] == 3 and "vigilance_vent" not in q[lyon["id"]]
    assert max(q[lyon["id"]]["vigilance_pluie_crue"]) == 4                         # tronçon à ≈ 11 km
    assert "greve_controle_aerien" not in q[brest["id"]]                             # aéroports seulement
    g = q[cdg["id"]]["greve_controle_aerien"]
    d4 = times.index(int(datetime(2026, 12, 4, 12, tzinfo=timezone.utc).timestamp()))
    assert g[d4] == 1 and g[d4 + 24] == 0                                            # la grève SNCF ne compte pas


def test_vigilance_departement_exact_liste_complete_et_fin_de_validite():
    """Relecture du 02/12 : « Haute-Loire » ne touche pas la Loire ; zones au-delà des 12 du résumé (champ `areas`) ;
    fin de validité Meteoalarm (`end`) respectée au lieu des 36 h supposées."""
    _, pts = chains.load()
    by_dep = {}
    for p in pts:
        by_dep.setdefault(p["dep_nom"], p)
    loire, hloire, savoie = by_dep["Loire"], by_dep["Haute-Loire"], by_dep["Savoie"]
    times = [T0 + 3600 * h for h in range(HOURS)]
    zones = ["Ain", "Aisne", "Allier", "Ardèche", "Ardennes", "Ariège", "Aube", "Aude", "Aveyron", "Calvados",
             "Cantal", "Charente", "Haute-Loire", "Haute-Savoie"]
    ev = {"source": "Meteoalarm", "country": "FR", "severity": 3, "category": "storm",
          "start": "2026-12-03T06:00:00Z", "end": "2026-12-03T18:00:00Z", "areas": zones,
          "title": "Vigilance orange vent – France (14 zones)",
          "summary": "Wind warning. Zones : " + ", ".join(zones[:12]) + " (+2).", "place": ", ".join(zones[:12])}
    q = chains.qualitative([loire, hloire, savoie], times, [ev], [])
    h = lambda d, hh: times.index(int(datetime(2026, 12, d, hh, tzinfo=timezone.utc).timestamp()))  # noqa: E731
    assert max(q[hloire["id"]]["vigilance_vent"]) == 3                 # 13e zone : lue grâce à `areas`
    assert "vigilance_vent" not in q[loire["id"]] and "vigilance_vent" not in q[savoie["id"]]
    row = q[hloire["id"]]["vigilance_vent"]
    assert row[h(3, 18)] == 3 and row[h(3, 19)] == 0                   # fin à 18 h, pas 36 h plus tard
    # fiche ancienne (sans `areas`) : liste du résumé, tronquée mais sans confusion de noms
    old = {k: v for k, v in ev.items() if k not in ("areas", "end")}
    q2 = chains.qualitative([loire, hloire], times, [old], [])
    assert "vigilance_vent" not in q2[loire["id"]] and "vigilance_vent" not in q2[hloire["id"]]


# ------------------------------------------------------------------ étape complète
def test_etape_de_collecte_de_bout_en_bout(monkeypatch, tmp_path):
    if not shutil.which("node"):
        pytest.skip("node absent")
    _, pts = chains.load()
    windy = {"Brest", "Quimper", "Lorient"}

    def fake(url, params=None, **kw):
        lats = params["latitude"].split(",")
        lons = params["longitude"].split(",")
        out = []
        for la, lo in zip(lats, lons):
            p = next(p for p in pts if f"{p['lat']:.3f}" == la and f"{p['lon']:.3f}" == lo)
            out.append(_om_item(gust=120.0 if p["nom"] in windy else 30.0))
        return out
    monkeypatch.setattr(chains.http, "get_json", fake)
    monkeypatch.setattr(chains.publish, "OUT_DIR", tmp_path / "site")
    logs = []
    res = chains.run([], [], {}, logs.append, now=NOW, data_dir=tmp_path)
    by = {r["code"]: r for r in res}
    assert by["TEMPETE_HAB"]["level"] == "alerte" and by["TEMPETE_HAB"]["exposition"]["alerte"] == 3
    assert {p["nom"] for p in by["TEMPETE_HAB"]["points"]} == windy
    assert by["CANICULE_SANTE"]["level"] == "calme"
    assert by["AEROPORT_TRAV"]["level"] == "calme"                                  # rafales 30 km/h aux aéroports
    assert (tmp_path / "chains.json").exists() and (tmp_path / "chains_forecast.json").exists()
    assert any("TEMPETE_HAB alerte" in m and "par « Rafales" in m for m in logs)       # critère déclencheur au journal
    # étape 3 : données de la page « Risques à venir » (réservées aux comptes validés par le coffre)
    js = (tmp_path / "site" / "chains.js").read_text(encoding="utf-8")
    assert js.startswith("window.VS_CHAINS = ")
    page = json.loads(js[len("window.VS_CHAINS = "):].rstrip().rstrip(";"))
    assert len(page["chains"]) == 6 and page["points"] == 300 and "habitation" in page["sectors"]
    assert "Open-Meteo" in page["attribution"]["meteo"]
    brest = next(p for p in next(c for c in page["chains"] if c["code"] == "TEMPETE_HAB")["points"] if p["nom"] == "Brest")
    assert brest["lat"] and len(brest["jours"]) >= 7 and brest["explication"]["criteres"]
    # 2e passage dans les 3 h : prévisions relues dans la mémoire, aucune requête
    monkeypatch.setattr(chains.http, "get_json", lambda *a, **k: (_ for _ in ()).throw(AssertionError("réseau")))
    assert chains.run([], [], {}, logs.append, now=NOW + timedelta(hours=1), data_dir=tmp_path)


def test_ne_bloque_jamais_la_collecte(tmp_path):
    logs = []
    assert chains.run([], [], {}, logs.append, now=NOW, data_dir=tmp_path) == []      # réseau coupé par conftest
    assert any("Chaînes de risque" in m for m in logs)
    assert chains.run([], [], {"chains": {"enabled": False}}, logs.append, now=NOW, data_dir=tmp_path) == []


def test_branchee_dans_la_collecte():
    src = (ROOT / "collecte.py").read_text(encoding="utf-8")
    assert "chains.run(" in src


def test_donnees_de_la_page_reservees():
    """chains.js n'est pas dans la liste des fichiers publics du coffre : réservé aux comptes validés."""
    from veille import vault
    assert "chains.js" not in vault.PUBLIC
