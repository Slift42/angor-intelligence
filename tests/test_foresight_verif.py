"""Chaînes sécurité et politiques (v0.35) et apprentissage : registre des prévisions, vérification par les incidents
constatés, incidents manqués, fiabilité, ajustement borné des seuils."""
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import chains, chains_securite, foresight_verif as fv

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "docs" / "foresight-chains.js"
NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


def ev(cat, lat, lon, days_ago=1, source="Presse", title="Incident", precision="city", eid=None, country="ML", severity=3):
    d = (NOW - timedelta(days=days_ago)).isoformat()
    return {"id": eid or f"{cat}-{lat}-{lon}-{days_ago}", "category": cat, "lat": lat, "lon": lon, "date": d, "country": country,
            "source": source, "sources": [{"name": source}], "title": title, "precision": precision, "severity": severity}


# ------------------------------------------------------------------ chaînes sécurité
def test_configuration_securite():
    cs, pts = chains_securite.load()
    assert len(cs) == 13 and chains.validate(cs) == []   # v0.63 : + VIE_CHERE_TROUBLES ; v0.64 : + MENACE_MARITIME ; v0.113 : + CABLE_SOUS_MARIN
    assert chains.needed_vars(cs) <= set(chains.VARIABLES) and set(chains_securite.VARIABLES) == set(chains.SECURITY)
    assert all(c.get("verification", {}).get("categories") for c in cs)
    assert any(p["pays"] == "FR" for p in pts) and len({p["pays"] for p in pts}) > 200   # France comprise, monde entier
    assert all(p["dep"] == p["pays"] for p in pts)
    node = shutil.which("node")
    if not node:
        pytest.skip("node absent")
    js = "const C=require(process.argv[1]);let r='';process.stdin.on('data',c=>r+=c).on('end',()=>{const i=JSON.parse(r);" \
         "console.log(JSON.stringify(i.chains.flatMap(c=>C.validate(c,i.vars))))})"
    out = subprocess.run([node, "-e", js, str(ENGINE)], input=json.dumps({"chains": cs, "vars": chains.VARIABLES}),
                         capture_output=True, text=True, check=True, encoding="utf-8")
    assert json.loads(out.stdout) == []


def test_variables_incidents_agenda_pays():
    p = {"id": "w-ml-bamako", "nom": "Bamako", "pays": "ML", "lat": 12.65, "lon": -8.0}
    events = [ev("attack", 12.7, -8.1, d) for d in (1, 2, 3, 4)] + [ev("attack", 12.6, -8.0, 20)] \
        + [ev("attack", 14.0, -8.0, 1)] + [ev("unrest", 12.65, -8.0, 1, precision="country")]   # trop loin / pays entier
    agenda = [{"d": NOW.date().isoformat(), "iso": "ML", "type": "election"},
              {"d": (NOW + timedelta(days=5)).date().isoformat(), "iso": None, "type": "religious"}]
    s = chains_securite.series([p], events, agenda, {"ML": {"level": 5}}, {"ML": {"value": 30, "d7": -12}}, NOW)["w-ml-bamako"]
    v = s["vars"]
    assert v["violences_7j"][0] == 4 and v["violences_anomalie"][0] == round(4 / (1 / 23 * 7 + 1), 2)
    assert v["troubles_7j"][0] == 0 and v["terrorisme_30j"][0] == 6                           # 30 j, 200 km
    assert v["niveau_pays"][0] == 5 and v["pulse_baisse_7j"][0] == 12
    t = s["time"]
    i_now = t.index(int(NOW.timestamp()))
    assert v["election_proche"][i_now] == 1 and v["election_proche"][i_now + 24 * 4] == 0   # J+4 : hors fenêtre J±3
    assert v["rassemblement"][i_now + 24 * 5 + 2] == 1 and v["rassemblement"][i_now] == 0


def test_etape_securite_de_bout_en_bout():
    if not shutil.which("node"):
        pytest.skip("node absent")
    events = [ev("attack", 12.7, -8.1, d) for d in (1, 2, 3, 4, 5, 6)]                    # Bamako s'embrase
    events += [ev("unrest", -1.29, 36.82, d) for d in (1, 2, 3)]                             # Nairobi
    agenda = [{"d": (NOW + timedelta(days=1)).date().isoformat(), "iso": "KE", "type": "election"}]
    logs = []
    res, n = chains_securite.run(events, agenda, {}, logs.append, now=NOW, context={"countries": {}, "pulse": {}})
    by = {r["code"]: r for r in res}
    assert n > 800 and len(by) == 13 and all(r["zone"] == "MONDE" for r in res)
    assert {r["famille"] for r in res} == {"securite", "sante", "cyber", "infrastructures", "economie", "maritime"} and by["EPIDEMIE_DEPLACEMENTS"]["famille"] == "sante"
    assert by["ESCALADE_VIOLENCE"]["level"] == "alerte" and "Bamako" in {p["nom"] for p in by["ESCALADE_VIOLENCE"]["points"]}
    assert by["TROUBLES_ELECTORAUX"]["level"] in ("prealerte", "alerte") and by["TROUBLES_ELECTORAUX"]["points"][0]["nom"] == "Nairobi"
    assert by["FLAMBEE_CRIMINALITE"]["level"] == "calme"
    assert by["VIE_CHERE_TROUBLES"]["level"] == "calme"   # sans prix du PAM, les troubles seuls ne suffisent pas
    assert any("Chaînes sécurité" in m for m in logs)
    assert chains_securite.run([], [], {"chains_securite": {"enabled": False}}, logs.append, now=NOW) == ([], 0)


# ------------------------------------------------------------------ apprentissage
CH = {"code": "ESCALADE_VIOLENCE", "verification": {"categories": ["attack"], "rayon_km": 100, "marge_h": 24}}
PT = {"id": "w-ml-bamako", "nom": "Bamako", "lat": 12.65, "lon": -8.0, "pays": "ML"}


def result(level="prealerte", score=0.7, debut=None, fin=None):
    d = debut or NOW - timedelta(days=5)
    return [{"code": "ESCALADE_VIOLENCE", "zone": "MONDE", "points": [
        {**PT, "level": level, "score": score, "pic": d.isoformat(), "debut": d.isoformat(),
         "fin": (fin or d + timedelta(hours=12)).isoformat()}]}]


def test_registre_prolonge_sans_doublon():
    led = {}
    assert fv.record(led, result(), NOW - timedelta(days=5)) == 1
    assert fv.record(led, result(debut=NOW - timedelta(days=5) + timedelta(hours=6), score=0.9, level="alerte"), NOW) == 0
    p = led["predictions"][0]
    assert p["level"] == "alerte" and p["fin"] - p["debut"] == 18 * 3600
    assert fv.record(led, result(debut=NOW), NOW) == 1                       # fenêtre disjointe : nouvelle prévision


def test_verification_confirme_ou_infirme_et_preuves():
    led = {}
    fv.record(led, result(), NOW)
    inc = fv.observed([ev("attack", 12.7, -8.1, 4.8, title="Attaque à Bamako"),
                       ev("attack", 12.7, -8.1, 4.8, source="Meteoalarm"),      # une vigilance n'est pas une preuve
                       ev("unrest", 12.7, -8.1, 4.8)])
    assert len(inc) == 2
    assert fv.verify(led, {"ESCALADE_VIOLENCE": CH}, inc, NOW) == 1
    p = led["predictions"][0]
    assert p["issue"] == "confirmee" and p["preuves"][0]["titre"] == "Attaque à Bamako"
    led2 = {}
    fv.record(led2, result(), NOW)
    fv.verify(led2, {"ESCALADE_VIOLENCE": CH}, fv.observed([ev("attack", 20.0, -8.0, 4.8)]), NOW)   # trop loin
    assert led2["predictions"][0]["issue"] == "non_confirmee"
    led3 = {}
    fv.record(led3, result(debut=NOW - timedelta(hours=6)), NOW)
    assert fv.verify(led3, {"ESCALADE_VIOLENCE": CH}, inc, NOW) == 0       # fenêtre pas encore close


def test_incidents_manques_fiabilite_et_ajustement():
    led, learning = {}, {}
    by = {"ESCALADE_VIOLENCE": CH}
    for k in range(10):                                                    # 10 pré-alertes, 2 confirmées seulement
        d = NOW - timedelta(days=30 - 2 * k)
        fv.record(led, result(debut=d), NOW)
    inc = fv.observed([ev("attack", 12.7, -8.1, 30 - 2 * k - 0.2, eid=f"a{k}") for k in (0, 1)]
                      + [ev("attack", 12.7, -8.1, 2, eid="manque")])
    fv.verify(led, by, inc, NOW)
    assert fv.misses(led, by, {"ESCALADE_VIOLENCE": [PT]}, inc, NOW) == 1
    assert fv.misses(led, by, {"ESCALADE_VIOLENCE": [PT]}, inc, NOW) == 0        # pas compté deux fois
    st = fv.reliability(led, NOW)["ESCALADE_VIOLENCE"]
    assert (st["pre"], st["pre_ok"], st["manques"], st["precision"]) == (10, 2, 1, 0.2) and not st["validee"]
    done = fv.adjust(learning, {"ESCALADE_VIOLENCE": st}, NOW)
    assert done and learning["ESCALADE_VIOLENCE"]["niveaux"]["prealerte"] == 0.55
    assert fv.adjust(learning, {"ESCALADE_VIOLENCE": st}, NOW + timedelta(days=2)) == []    # une fois par semaine
    inj = fv.apply(learning)([{"code": "ESCALADE_VIOLENCE"}, {"code": "AUTRE"}])
    assert inj[0]["niveaux"]["prealerte"] == 0.55 and "niveaux" not in inj[1]
    res = result()
    fv.annotate(res, {"ESCALADE_VIOLENCE": st}, learning)
    assert res[0]["fiabilite"]["pre_ok"] == 2 and "trop de fausses alertes" in res[0]["apprentissage"]["dernier"]["raison"]
    # bornes : jamais au-delà de 0,75 pour la pré-alerte
    L = {"X": {"niveaux": {"surveiller": 0.45, "prealerte": 0.75, "alerte": 0.95}, "historique": []}}
    assert fv.adjust(L, {"X": {**st}}, NOW) == []


def test_seuils_appris_appliques_par_le_moteur():
    if not shutil.which("node"):
        pytest.skip("node absent")
    cs, pts = chains_securite.load()
    events = [ev("attack", 12.7, -8.1, d) for d in (1, 2, 3, 4)]                          # degré 0,5
    strict = fv.apply({"ESCALADE_VIOLENCE": {"niveaux": {"surveiller": 0.45, "prealerte": 0.75, "alerte": 0.95}}})
    loose, _ = chains_securite.run(events, [], {}, print, now=NOW)
    tight, _ = chains_securite.run(events, [], {}, print, now=NOW, learned=strict)
    a = next(r for r in loose if r["code"] == "ESCALADE_VIOLENCE")
    b = next(r for r in tight if r["code"] == "ESCALADE_VIOLENCE")
    assert a["score"] == b["score"] and fv.DEFAULT_THR["prealerte"] <= a["score"] < 0.75
    assert a["level"] == "prealerte" and b["level"] == "surveiller"


def test_etape_complete_ne_bloque_jamais(tmp_path):
    logs = []
    stats, changes, b = fv.run([{"code": "X", "points": [{"id": "p", "level": "alerte", "score": 1, "pic": NOW.isoformat()}]}],
                            [{"code": "X"}], {"X": []}, [], NOW, logs.append, tmp_path)
    assert (tmp_path / "foresight_ledger.json").exists() and any("Apprentissage" in m for m in logs)
    assert fv.run(None, None, None, None, NOW, logs.append, tmp_path) == ({}, [], None)
    src = (ROOT / "veille" / "chains.py").read_text(encoding="utf-8")
    assert "foresight_verif.run(" in src and "chains_securite.run(" in src
    src = (ROOT / "collecte.py").read_text(encoding="utf-8")
    assert 'context={"countries": country_risk, "pulse": pulse_idx, "transport": transport.flags(store["state"]),' in src
    assert '"news": payload["news"],' in src   # v0.49 : alertes des CERT nationaux pour la chaîne cyber
    assert '"indicators": ind})' in src        # v0.63 : prix du PAM pour la chaîne vie chère


# ------------------------------------------------------------------ v0.36 : couverture, compétence, bilan, synthèse
def test_pays_muet_non_verifiable_et_competence():
    by = {"ESCALADE_VIOLENCE": CH}
    led = {}
    fv.record(led, result(), NOW)
    led["predictions"][0]["pays"] = "TD"                                    # Tchad : aucune source n'en parle
    fv.verify(led, by, fv.observed([ev("attack", 40.0, 2.0, 3, country="ES")]), NOW)
    assert led["predictions"][0]["issue"] == "non_verifiable"
    st = fv.reliability(led, NOW)["ESCALADE_VIOLENCE"]
    assert st["pre"] == 0 and st["non_verifiables"] == 1                     # hors du calcul de la précision
    # compétence : Bamako connaît une attaque tous les 3 jours, une fenêtre de 2 jours a donc ~50 % de chances naïves
    led = {}
    for k in range(4):
        fv.record(led, result(debut=NOW - timedelta(days=20 - 4 * k)), NOW)
    inc = fv.observed([ev("attack", 12.7, -8.1, d, eid=f"b{d}") for d in range(1, 30, 3)])
    fv.verify(led, by, inc, NOW)
    st = fv.reliability(led, NOW)["ESCALADE_VIOLENCE"]
    assert 0.2 < st["naive"] < 0.8 and st["competence"] is not None
    assert -1.5 <= st["competence"] <= 1


def test_bilan_et_synthese_hebdomadaire():
    by = {"ESCALADE_VIOLENCE": CH}
    led = {}
    fv.record(led, result(), NOW)
    fv.record(led, result(debut=NOW - timedelta(days=3)), NOW)
    inc = fv.observed([ev("attack", 12.7, -8.1, 4.8, title="Attaque à Bamako", eid="x1"),
                       ev("attack", 12.7, -8.1, 0.5, title="Embuscade près de Bamako", eid="x2")])
    fv.verify(led, by, inc, NOW)
    fv.misses(led, by, {"ESCALADE_VIOLENCE": [PT]}, fv.observed([ev("attack", 12.7, -8.1, 8, eid="m1", title="Raté")]), NOW)
    st = fv.reliability(led, NOW)
    b = fv.bilan(led, st, {"ESCALADE_VIOLENCE": "Escalade"}, NOW)
    assert b["confirmees"][0]["preuves"][0]["titre"] == "Attaque à Bamako" and b["confirmees"][0]["nom_chaine"] == "Escalade"
    assert b["manques"][0]["titre"] == "Raté" and b["total"]["pre"] >= 1
    sent = []
    deliver = lambda head, blocks, cfg, log: sent.append((head, blocks)) or True
    monday = datetime(2026, 12, 7, 8, 0, tzinfo=timezone.utc)
    state = {}
    assert not fv.weekly(state, b, [], NOW, print, deliver)                  # mercredi : rien
    assert fv.weekly(state, b, ["ESCALADE_VIOLENCE : trop de fausses alertes"], monday, print, deliver)
    assert not fv.weekly(state, b, [], monday + timedelta(hours=2), print, deliver)   # une fois par semaine
    head, blocks = sent[0]
    assert "bilan du foresight" in head and any("Vu venir" in x for x in blocks) and any("Manqué" in x for x in blocks)
    assert any("Seuils ajustés" in x for x in blocks)


def test_bilan_dans_les_donnees_de_la_page():
    page = chains.page_payload([], NOW, 300, [], 0, {"total": {"pre": 3, "pre_ok": 2}})
    assert page["bilan"]["total"]["pre_ok"] == 2


def test_sante_a_l_echelle_du_pays():
    if not shutil.which("node"):
        pytest.skip("node absent")
    who = [ev("health", 17.0, -4.0, d, source="WHO", precision="country", eid=f"w{d}") for d in (1, 2, 4)]
    res, _ = chains_securite.run(who, [], {}, print, now=NOW)
    e = next(r for r in res if r["code"] == "EPIDEMIE_DEPLACEMENTS")
    assert e["level"] == "alerte" and [p["nom"] for p in e["points"]] == ["Bamako"]
    # vérification : un cas signalé dans le pays (même sans position précise) confirme la prévision
    cs, pts = chains_securite.load()
    spec = next(c for c in cs if c["code"] == "EPIDEMIE_DEPLACEMENTS")
    led = {}
    fv.record(led, [{**e, "points": [{**p, "pays": "ML"} for p in e["points"]]}], NOW - timedelta(days=10))
    led["predictions"][0].update(debut=(NOW - timedelta(days=10)).timestamp(), fin=(NOW - timedelta(days=9)).timestamp())
    later = fv.observed([ev("health", 17.0, -4.0, 8, source="WHO", precision="country", eid="later")])
    fv.verify(led, {"EPIDEMIE_DEPLACEMENTS": spec}, later, NOW)
    assert led["predictions"][0]["issue"] == "confirmee"


def test_verdict_de_l_analyste_prime_et_compte_double():
    led = {}
    fv.record(led, result(), NOW)
    pid = led["predictions"][0]["id"]
    assert pid.startswith("ESCALADE_VIOLENCE|w-ml-bamako|")
    fv.verify(led, {"ESCALADE_VIOLENCE": CH}, [], NOW)                      # automatique : non confirmée (pays couvert ?)
    assert fv.apply_verdicts(led, {pid: {"verdict": "confirmee", "note": "Vu sur place"}}, NOW) == 1
    p = led["predictions"][0]
    assert p["issue"] == "confirmee" and p["humain"] and p["note"] == "Vu sur place"
    st = fv.reliability(led, NOW)["ESCALADE_VIOLENCE"]
    assert (st["pre"], st["pre_ok"]) == (2, 2)
    assert fv.apply_verdicts(led, {pid: {"verdict": "confirmee"}}, NOW) == 0          # déjà appliqué
    assert fv.apply_verdicts(led, {pid: {"verdict": "peut-être"}}, NOW) == 0          # verdict inconnu ignoré
    assert (ROOT / "config" / "foresight" / "verdicts.json").exists()


def test_coupure_internet_signal_d_instabilite():
    if not shutil.which("node"):
        pytest.skip("node absent")
    ioda = [{**ev("infrastructure", 32.4, 53.7, 1, source="IODA", precision="country", country="IR"), "id": "i1"}]
    unrest = [ev("unrest", 35.7, 51.4, d, country="IR") for d in (1, 2, 3)]
    res, _ = chains_securite.run(ioda + unrest, [], {}, print, now=NOW)
    inst = next(r for r in res if r["code"] == "INSTABILITE_POLITIQUE")
    assert inst["level"] in ("prealerte", "alerte") and inst["points"][0]["nom"] == "Tehran"


def test_pistes_d_amelioration():
    led = {"manques": [{"chain": "ESCALADE_VIOLENCE", "incident": f"m{k}", "titre": f"Attaque {k}",
                        "t": (NOW - timedelta(days=k + 1)).timestamp(), "point": "w-ml-bamako", "nom": "Bamako", "pays": "ML"}
                       for k in range(4)]
           + [{"chain": "ESCALADE_VIOLENCE", "incident": "x", "titre": "Isolé", "t": NOW.timestamp() - 86400, "pays": "NE"}]}
    p = fv.leads(led, {"ESCALADE_VIOLENCE": "Escalade"}, NOW)
    assert len(p) == 1 and p[0]["pays"] == "ML" and p[0]["manques"] == 4 and len(p[0]["exemples"]) == 3


def test_coupures_comptees_par_jour_et_par_cause():
    nows = NOW.timestamp()
    io = {**ev("infrastructure", 32.4, 53.7, 1, source="IODA", precision="country", country="IR"), "tags": ["internet"]}
    cf_same = {**ev("infrastructure", 32.4, 53.7, 1, source="Cloudflare Radar", precision="country", country="IR"),
               "id": "c1", "tags": ["internet", "government-directed"]}                    # même jour : une seule coupure
    cf_power = {**ev("infrastructure", 21.5, -79.5, 2, source="Cloudflare Radar", precision="country", country="CU"),
                "tags": ["internet", "power"]}                                            # panne électrique : pas politique
    cf_old = {**ev("infrastructure", 15.0, 30.0, 9, source="Cloudflare Radar", precision="country", country="SD"),
              "tags": ["internet", "military"]}                                           # plus de 7 jours
    assert chains_securite._outages_by_country([io, cf_same, cf_power, cf_old], nows) == {"IR": 1}


# ------------------------------------------------------------------ v0.68 : vérification assainie
def test_flux_routier_ne_prouve_que_par_les_mots():
    spec = {"categories": ["unrest", "infrastructure"], "mots": ["grève", "strike"], "rayon_km": 150, "marge_h": 24}
    route, = fv.observed([ev("infrastructure", 48.8, 2.3, source="Bison Futé", title="A0086 : route fermée (DIR Île-de-France)")])
    greve, = fv.observed([ev("infrastructure", 48.8, 2.3, source="Bison Futé", title="A1 : grève des péagistes, barrières levées")])
    presse, = fv.observed([ev("infrastructure", 48.8, 2.3, title="Panne géante sur le réseau électrique")])
    assert route["routine"] and not fv._matches(route, spec)
    assert fv._matches(greve, spec) and fv._matches(presse, spec)


def test_manque_seulement_si_incident_grave():
    chain = {"ESCALADE_VIOLENCE": {"code": "ESCALADE_VIOLENCE", "verification": {"categories": ["attack"], "rayon_km": 100, "marge_h": 24}}}
    pts = {"ESCALADE_VIOLENCE": [{"id": "w-ml-bamako", "nom": "Bamako", "lat": 12.65, "lon": -8.0, "pays": "ML"}]}
    inc = fv.observed([ev("attack", 12.7, -8.0, days_ago=3, eid="modere", severity=2), ev("attack", 12.7, -8.0, days_ago=3, eid="grave", severity=3)])
    led = {"predictions": [], "manques": []}
    assert fv.misses(led, chain, pts, inc, NOW) == 1 and led["manques"][0]["incident"] == "grave"
    chain["ESCALADE_VIOLENCE"]["verification"]["manques_gravite"] = 2   # réglable par chaîne
    assert fv.misses({"predictions": [], "manques": []}, chain, pts, inc, NOW) == 2


def test_reprise_du_registre_une_seule_fois():
    t = NOW.timestamp()
    led = {"predictions": [{"id": "a", "fin": t - 3 * 86400, "issue": "confirmee", "preuves": [1]},
                           {"id": "b", "fin": t - 3 * 86400, "issue": "non_confirmee", "humain": True},
                           {"id": "c", "fin": t - 40 * 86400, "issue": "confirmee"}], "manques": [{"t": t}] * 5}
    msg = fv.migrate(led, NOW)
    assert "1 prévision(s) revérifiée(s), 5 manque(s)" in msg and led["version"] == fv.LEDGER_VERSION
    assert "issue" not in led["predictions"][0] and led["predictions"][1]["issue"] == "non_confirmee"
    assert led["predictions"][2]["issue"] == "confirmee" and led["manques"] == []
    assert fv.migrate(led, NOW) == ""


# ------------------------------------------------------------------ v0.136 : famille absente de nos sources
def test_famille_absente_non_verifiable_pas_fausse_alerte():
    autres = [ev("crime", 12.7 + k / 100, -8.1, 3 + k / 10, eid=f"c{k}") for k in range(35)]     # pays très suivi (ML)
    led = {}
    fv.record(led, result(), NOW)
    fv.verify(led, {"ESCALADE_VIOLENCE": CH}, fv.observed(autres), NOW)
    p = led["predictions"][0]
    assert p["issue"] == "non_verifiable" and p["motif"] == "famille_absente"     # jamais vu d'attaque au Mali chez nous
    st = fv.reliability(led, NOW)["ESCALADE_VIOLENCE"]
    assert st["pre"] == 0 and st["sans_preuve"] == 1
    assert "faute de faits de cette famille" in fv.reliability_lines({"ESCALADE_VIOLENCE": st})[0]
    led2 = {}
    fv.record(led2, result(), NOW)
    fv.verify(led2, {"ESCALADE_VIOLENCE": CH}, fv.observed(autres + [ev("attack", 14.5, -4.2, 40, eid="old")]), NOW)
    assert led2["predictions"][0]["issue"] == "non_confirmee" and "motif" not in led2["predictions"][0]   # famille déjà vue ici


def test_migration_v0136_revérifie_les_non_confirmees_seulement():
    led = {"version": 68, "manques": [{"chain": "X", "t": NOW.timestamp()}], "predictions": [
        {"chain": "X", "issue": "non_confirmee", "fin": NOW.timestamp() - 86400, "base": 0.1},
        {"chain": "X", "issue": "confirmee", "fin": NOW.timestamp() - 86400},
        {"chain": "X", "issue": "non_confirmee", "fin": NOW.timestamp() - 40 * 86400}]}
    msg = fv.migrate(led, NOW)
    assert "1 prévision(s) non confirmée(s) revérifiée(s)" in msg and led["version"] == fv.LEDGER_VERSION
    assert [p.get("issue") for p in led["predictions"]] == [None, "confirmee", "non_confirmee"] and len(led["manques"]) == 1
    assert fv.migrate(led, NOW) == ""
