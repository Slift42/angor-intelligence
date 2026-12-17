"""v0.101 (P0 n° 11) : seconde lecture par l'IA des fiches graves non recoupées."""
import sys
from datetime import datetime, timezone
from pathlib import Path

from veille import fiabilite, llm, relecture

NOW = datetime(2026, 12, 17, 10, tzinfo=timezone.utc)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))


class Gaz:
    def geocode(self, place, iso):
        return {"place": "Kharkiv", "lat": 49.99, "lon": 36.23} if place.lower() == "kharkiv" and iso == "UA" else None


def _ev(i="a", **kw):
    e = {"id": i, "source": "Press", "severity": 3, "category": "armed_conflict", "country": "UA", "place": "",
         "precision": "country", "lat": 48.4, "lon": 31.2, "date": "2026-12-17T08:00:00Z", "title": f"Strike {i}",
         "summary": "", "sources": [{"name": "Outlet"}], "corroboration": {"independent": 1, "kinds": ["presse"]}}
    e.update(kw)
    return e


def test_eligibilite():
    cfg = relecture.config({})
    assert relecture.eligible(_ev(), NOW, cfg)
    assert not relecture.eligible(_ev(severity=2), NOW, cfg)
    assert not relecture.eligible(_ev(source="USGS"), NOW, cfg)
    assert not relecture.eligible(_ev(corroboration={"independent": 2, "kinds": ["presse"]}), NOW, cfg)
    assert not relecture.eligible(_ev(corroboration={"independent": 1, "kinds": ["presse", "capteur"]}), NOW, cfg)
    assert not relecture.eligible(_ev(date="2026-12-10T08:00:00Z"), NOW, cfg)
    assert not relecture.eligible(_ev(), NOW, cfg, verified={"a": {"status": "verified"}})   # l'analyste l'emporte


def _fake(monkeypatch, answer, calls):
    monkeypatch.setattr(llm, "available", lambda settings, task: True)

    def complete(task, system, prompt, store, settings, now, log=print, key=None, max_tokens=700, want_json=False):
        calls.append(prompt)
        llm.month_usage(store, now)["usd"] += 0.01
        return answer
    monkeypatch.setattr(llm, "complete", complete)


def test_relecture_corrige_gravite_lieu_et_doute(monkeypatch):
    calls = []
    _fake(monkeypatch, [{"i": 1, "real": True, "severity": 2, "place": "Kharkiv", "reason": "no deaths stated"},
                        {"i": 2, "real": False, "severity": 3, "place": None, "reason": "threat, not an event"}], calls)
    store = {"state": {}}
    evs = [_ev("a"), _ev("b", severity=4)]
    logs = []
    assert relecture.run(evs, store, {}, NOW, logs.append, gaz=Gaz()) == 2
    a, b = evs
    # gravité 4 relue d'abord (ordre du paquet) : b est l'item 1
    assert b["severity"] == 2 and b["place"] == "Kharkiv" and b["precision"] == "city"
    assert b["relu_ia"]["gravite_avant"] == 4 and not b["relu_ia"]["doute"]
    assert a["severity"] == 2 and "doute_ia" in a["tags"] and a["relu_ia"]["doute"]
    assert len(calls) == 1 and "Seconde lecture : 2 fiche(s)" in logs[0]
    assert store["state"]["relecture_usd"]["2026-12"] == 0.01


def test_lieu_et_memoire(monkeypatch):
    calls = []
    _fake(monkeypatch, [{"i": 1, "real": True, "severity": 3, "place": "Kharkiv", "reason": "ok"}], calls)
    store = {"state": {}}
    ev = _ev()
    relecture.run([ev], store, {}, NOW, print, gaz=Gaz())
    assert ev["place"] == "Kharkiv" and ev["precision"] == "city" and ev["geo_from"] == "relecture"
    again = _ev()                                        # collecte suivante : copie neuve de la fiche d'origine
    relecture.run([again], store, {}, NOW, print, gaz=Gaz())
    assert len(calls) == 1 and again["place"] == "Kharkiv"   # pas de second appel, correction réappliquée
    assert relecture.stats(store["state"]["relecture"]) == {"relues": 1, "baissees": 0, "montees": 0, "douteuses": 0, "lieux": 1}


def test_plafond_mensuel(monkeypatch):
    calls = []
    _fake(monkeypatch, [], calls)
    store = {"state": {"relecture_usd": {"2026-12": 5.0}}}
    logs = []
    relecture.run([_ev()], store, {}, NOW, logs.append)
    assert not calls and "plafond du mois atteint" in logs[0]


def test_sans_cle_rien_ne_change():
    store = {"state": {}}
    ev = _ev()
    assert relecture.run([ev], store, {"ai": {"enabled": False}}, NOW, lambda *_: None) == 0
    assert ev["severity"] == 3 and "relu_ia" not in ev


def test_reponse_illisible(monkeypatch):
    _fake(monkeypatch, {"oops": 1}, [])
    assert relecture.review([_ev()], {"state": {}}, {}, NOW) == {}
    _fake(monkeypatch, [{"i": 9, "severity": 2}, {"i": 1, "severity": "x"}], [])
    assert relecture.review([_ev()], {"state": {}}, {}, NOW) == {}


def test_fiabilite_et_eval():
    import eval_relecture
    p = fiabilite.payload({}, {}, [], NOW, relecture={"relues": 3})
    assert p["relecture"]["relues"] == 3
    rows = [{"titre": "x", "garder": True, "gravite": 2, "gravite_angor": 3, "publie": True},
            {"titre": "y", "garder": False, "gravite": 0, "gravite_angor": 3, "publie": True}]
    s = eval_relecture.score(rows, {"jt0": {"real": True, "severity": 2}, "jt1": {"real": False, "severity": 3}})
    assert (s["exacte_avant"], s["exacte_apres"], s["haute_avant"], s["haute_apres"]) == (0, 1, 1, 0)
    assert s["doute_ecartee"] == 1 and s["doute_gardee"] == 0
