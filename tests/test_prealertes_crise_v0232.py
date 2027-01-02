"""v0.232 : pré-alertes pendant la guerre du Golfe (02/01/2027) : indices officiels, gravité d'après le bilan, chiffres qui n'en sont pas."""
import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from veille import bilan_humain as B
from veille import coordination, press_lieux, titres

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2027, 1, 2, 15, 0, tzinfo=timezone.utc)


def t(h):
    return (NOW - timedelta(hours=h)).isoformat()


def ev(i, iso, lat, lon, sev, title, cat="armed_conflict", **k):
    return {"id": i, "source": "Press", "sources": [{"name": k.pop("media", "Reuters"), "url": "https://m/" + i}], "title": title, "title_fr": title, "title_en": title,
            "category": cat, "severity": sev, "date": t(k.pop("h", 2)), "country": iso, "place": iso, "lat": lat, "lon": lon, "precision": "city",
            "tags": ["press", "auto-detected"], "confidence": k.pop("conf", "low"), "url": "https://m/" + i, **k}


EVENTS = [ev("riy", "SA", 24.71, 46.67, 3, "12 killed in Riyadh from missile debris"), ev("doh", "QA", 25.28, 51.53, 3, "Drone strikes US Embassy building in Doha"),
          ev("kwi", "KW", 29.37, 47.98, 3, "Three killed in Iranian attacks on Kuwait"), ev("irq", "IQ", 33.31, 44.36, 3, "28 killed in air strikes in Baghdad"),
          ev("nga", "NG", 9.05, 7.49, 3, "Gunmen kill 12 near Abuja")]
OFF = [{"iso": "KW", "status": "active", "at": t(1), "source": "QNA", "url": "https://q/kw", "log": [{"at": t(1), "k": "defense"}]},
       {"iso": "QA", "status": "levee", "at": t(3.2), "lifted": t(2.9), "source": "QNA", "url": "https://q/qa", "log": [{"at": t(2.9), "k": "levee"}, {"at": t(3.2), "k": "alerte"}, {"at": t(7.4), "k": "alerte"}]},
       {"iso": "OM", "status": "levee", "at": t(4), "lifted": t(3.5), "source": "QNA", "url": "https://q/om", "log": [{"at": t(4), "k": "alerte"}]},
       {"iso": "IQ", "source": "QNA", "air": {"status": "ferme", "at": t(1), "url": "https://q/iq"}, "log": [{"at": t(1), "k": "ciel"}]}]
AVIS = [{"at": t(6), "iso": i, "src": "US State Dept", "from": 3, "to": 4, "from_max": 3, "to_max": 4, "dir": "up", "url": "https://s/" + i} for i in ("QA", "KW", "SA")] + [
    {"at": t(6), "iso": "FR", "src": "Canada", "from": 1, "to": 2, "from_max": 1, "to_max": 2, "dir": "up"},
    {"at": t(6), "iso": "TT", "src": "US State Dept", "from": 3, "to": 2, "from_max": 3, "to_max": 2, "dir": "down"}]


def patterns():
    src = "const window = {}; globalThis.window = window;" + (ROOT / "docs/coordination-demo.js").read_text(encoding="utf-8") + "\nconst A = require('./docs/coordination-anticipation.js');" \
          "\nconsole.log(JSON.stringify(A.DEFAULT_PATTERNS.concat(window.AngorDemo.PATTERNS).filter(p => ['ETRANGER', 'DEMO_EVAC', 'DEMO_AERIEN'].includes(p.code))));"
    r = subprocess.run(["node", "-e", src], capture_output=True, text=True, cwd=ROOT, timeout=30)
    assert r.returncode == 0, r.stderr[-600:]
    return json.loads(r.stdout)


def run(events, off=(), avis=(), watch=("FR", "QA", "KW", "SA", "IQ")):
    data = coordination._data({"events": events, "news": [], "alertes_locales": list(off), "avis_journal": list(avis)})
    desks = [{"id": "1", "code": "TRAV", "name": "Travel"}, {"id": "2", "code": "SUR", "name": "Sûreté"}]
    out = coordination.evaluate({"now": NOW.isoformat(), "data": data, "calendar": {"events": []}, "watch": list(watch), "signals": [], "desks": desks, "kpi": [],
                                 "patterns": patterns(), "learned": [], "levers": [], "chains": None, "base": ["FR"]})
    return {r["code"]: r for r in out}


def test_la_crise_du_golfe_declenche_et_dit_pourquoi():
    r = run(EVENTS, OFF, AVIS)
    evac = {c for z in r["DEMO_EVAC"]["zones"] for c in z["countries"]}
    assert r["DEMO_EVAC"]["level"] == "alert" and {"KW", "QA", "SA", "IQ"} <= evac and "NG" not in evac
    etr = {c for z in r["ETRANGER"]["zones"] for c in z["countries"]}
    assert r["ETRANGER"]["level"] == "alert" and {"KW", "QA", "SA", "IQ"} <= etr     # pays suivis par l'organisation : toujours « à l'étranger »
    labels = {h["label"] for z in r["DEMO_EVAC"]["zones"] for h in z["hits"]}
    assert {"Alerte officielle à la population", "Avis de voyage durci par un gouvernement", "Espace aérien fermé"} <= labels
    items = [x for z in r["DEMO_EVAC"]["zones"] for h in z["hits"] for x in h["items"]]
    assert any("(États-Unis) : 3 → 4 (formellement déconseillé)" in (x.get("label_fr") or x["label"]) for x in items)
    assert any("répétées" in (x.get("label_fr") or x["label"]) for x in items)        # Qatar : la dernière est levée, mais c'est la deuxième


def test_le_message_dit_les_indices_officiels():
    r = run(EVENTS, OFF, AVIS)["DEMO_EVAC"]
    z = next(x for x in coordination.fresh(r) if "KW" in x["countries"])
    fr, en = (coordination.message({"id": "x", "name": "Test"}, coordination.focus(z), k) for k in ("fr", "en"))
    assert "est en cours pour la zone Koweït. Cela est dû à la convergence de trois indices :" in fr and "alerte officielle à la population et avis de voyage durci (États-Unis)" in fr
    assert "tension diplomatique" not in fr and "1 annonce officielle" in fr and "1 avis durci" in fr
    assert "official alert to the population and tightened travel advisory (United States)" in en and "1 official announcement" in en


def test_sans_indice_officiel_un_titre_non_lu_ne_suffit_toujours_pas():
    r = run(EVENTS)
    assert r["DEMO_EVAC"]["level"] == "calm" and r["ETRANGER"]["level"] == "calm"
    assert run([], OFF[2:3])["DEMO_EVAC"]["level"] == "calm"                            # Oman : une seule alerte, levée
    assert run([], [], AVIS)["DEMO_EVAC"]["level"] != "alert"                           # un avis seul : à surveiller au plus


def test_espace_aerien_ferme_et_vols():
    r = run(EVENTS, OFF, AVIS)["DEMO_AERIEN"]
    assert r["level"] in ("watch", "alert") and any(h["label"] == "Espace aérien fermé" for h in r["hits"])


def test_gravite_plancher():
    def g(sev, cat="armed_conflict", **k):
        e = {"category": cat, "severity": sev, "tags": ["press"], "confidence": "high", "title": "x", **k}
        return B.plancher(e)
    assert g(2, toll={"dead": 58, "n": 1}) == 4 and g(1, toll={"dead": 12, "n": 1}) == 3 and g(2, toll={"dead": 3, "n": 4}) == 3
    assert g(2, toll={"dead": 58, "n": 1}, confidence="low") == 3 and g(2, toll={"dead": 3, "n": 1}) == 0
    assert g(2, title="Drone strikes U.S. Embassy building in Doha, no casualties") == 3
    assert g(2, cat="health", toll={"dead": 65, "n": 2}) == 0                            # cumul d'une épidémie
    assert g(1, toll={"dead": 11, "n": 1}, tags=["press", "doute_ia"]) == 0 and g(1, toll={"dead": 11, "n": 1}, relu_ia={"gravite": 1}) == 0
    assert g(2, toll={"dead": 20, "n": 1}, tags=["press", "ai"]) == 0                    # l'IA a pesé la gravité


def test_chiffres_qui_ne_sont_pas_un_bilan():
    for x in ("A man about 50 was shot dead in Nazareth", "Horrific murder in Konya: mother of 11 children killed with 12 stab wounds",
              "29 dead or wounded as Colombia strikes targets, president says", "December ends with 10 attacks in Pénjamo; 11 dead and several injured",
              "Serbia Shoots Down Unidentified Drone Near Explosives Factory Where 20 People Were Killed"):
        assert B.read(x)[0] is None, x
    assert B.read("12 killed and 13 injured by fragments") == (12, 13) and B.read("Strike near school kills 14") == (14, None)


def test_sierra_nevada_et_bombardeo():
    assert "nevada" not in press_lieux.strip_media("Autodefensas de la Sierra Nevada").lower() and "Nevada" in press_lieux.strip_media("Shooting in Reno, Nevada")
    e = {"id": "a", "source": "Press", "sources": [{"name": "El Espectador", "url": "u"}], "category": "armed_conflict", "severity": 3, "tags": ["press"], "country": "CO", "place": "La Guajira", "precision": "region",
         "title": "Aumenta a 31 el número de muertos en el bombardeo contra autodefensas en La Guajira", "title_en": "Death toll from bombing in La Guajira rises to 31", "summary": "", "date": t(1), "lat": 11, "lon": -72}
    assert titres.publish([e], lambda *_: None)[0]["title_fr"].startswith("Frappe aérienne")
