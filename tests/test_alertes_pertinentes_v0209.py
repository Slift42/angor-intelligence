"""v0.209 : les trois cas signalés par Stef le 26/12 (Trappes, carte, Inde), avec les faits réels de la production."""
import json
import shutil
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

import pytest

from veille import ai, carte_mail, coordination as C, coordination_events as CE, fond_carte, mail_style, minimap, phrases, press, triage

NOW = datetime(2026, 12, 26, 15, 50, tzinfo=timezone.utc)
node = pytest.mark.skipif(not shutil.which("node"), reason="node absent")
ISO = C._iso
TRAPPES = "Après l’attentat de Trappes, le poison du racisme à Lisieux"


def ev(i, cat, iso, lat, lon, title, sev=3, tags=("press", "ai"), **k):
    return {"id": i, "source": "Press", "category": cat, "severity": sev, "country": iso, "lat": lat, "lon": lon, "precision": "city", "title": title,
            "title_fr": title, "title_en": title, "tags": ["auto-detected", *tags], "date": ISO(NOW - timedelta(hours=2)), "first_seen": ISO(NOW - timedelta(hours=1)),
            "confidence": "medium", "admiralty": "C3", "sources": [{"name": f"m{i}", "site": f"m{i}.org"}], "url": f"https://e.org/{i}", **k}


# ------------------------------------------------------------------ 1. pertinence
def test_titres_sur_l_apres_d_un_fait():
    rows = json.loads((Path(__file__).parent / "apres_2026-12-26.json").read_text(encoding="utf-8"))
    assert len(rows) == 110
    for r in rows:
        assert press.aftermath(r["titre"]) == bool(r["suites"]), r["titre"]
    assert press.context(TRAPPES, "terrorism") == "suites d'un fait connu"
    for t in ("Three days after the Lyon bombing, two killed in new attack", "Après l'explosion de l'usine, 3 morts et 12 blessés", "Attentat de Trappes : trois personnes tuées"):
        assert not press.aftermath(t), t


def test_trappes_n_est_plus_une_alerte():
    e = ev("t", "terrorism", "FR", 48.777, 2.0, TRAPPES, tags=("press", "unverified"), title_en=None, place="Trappes")
    assert triage.verdict(e, NOW) == ("context", "suites d'un fait connu")
    lue = ev("l", "attack", "IN", 23.8, 86.4, "Gunmen kill two in Dhanbad", physical=True)
    non_lue = ev("n", "attack", "IN", 23.8, 86.4, "Gunmen kill two in Dhanbad", tags=("press",))
    gdelt = {**ev("g", "attack", "IS", 64, -19, "Armed violence – Skagi", tags=()), "source": "GDELT"}
    assert [x["id"] for x in CE.fresh([lue, non_lue, gdelt], NOW)] == ["l"]
    assert triage.alertable({**non_lue, "confidence": "high"}) and triage.alertable({**non_lue, "read": True}) and triage.alertable({"source": "USGS"})


def test_alerte_deja_envoyee_retiree_une_seule_fois():
    e = ev("t", "terrorism", "FR", 48.777, 2.0, TRAPPES, place="Trappes", triage={"status": "context"})
    patched, mails = [], []

    class DB:
        def patch(self, path, body):
            patched.append(body)
    sig = {"id": "s1", "status": "new", "created_at": ISO(NOW - timedelta(hours=6)), "evidence": {"event_id": "t", "severity": 3, "desks": ["TRAV"]}}
    kw = dict(everything=[e], profile=lambda st, d: {"events": {"on": True}, "emails": ["a@b.fr"]}, lang_of=lambda st, d: "en",
              send=lambda to, subject, text, doc, log, **k: mails.append((subject, text)) or True, site="https://angor.fr", verdicts={k: C.TXT[k]["verdicts"] for k in C.TXT})
    desks = [{"id": "d", "code": "TRAV"}]
    assert CE.follow(DB(), {"id": "o", "name": "Centre"}, {}, [sig], [], desks, NOW, print, **kw) == 1
    assert patched[0]["status"] == "ignored" and patched[0]["evidence"]["updates"][0]["kind"] == "withdrawn"
    assert "alert withdrawn" in mails[0][0] and "No action is needed" in mails[0][1]
    assert CE.follow(DB(), {"id": "o", "name": "Centre"}, {}, [{**sig, **patched[0]}], [], desks, NOW, print, **kw) == 0
    vieux = {**sig, "created_at": ISO(NOW - timedelta(hours=30))}
    assert CE.follow(DB(), {"id": "o", "name": "Centre"}, {}, [vieux], [], desks, NOW, print, **kw) == 0 and len(patched) == 2   # noté, sans e-mail


def test_l_ia_lit_d_abord_les_titres_graves(monkeypatch):
    seen = []
    monkeypatch.setattr(ai, "secret", lambda k: "x")
    monkeypatch.setattr(ai.llm, "available", lambda *a: True)
    monkeypatch.setattr(ai.llm, "month_usage", lambda *a: {"usd": 0})
    monkeypatch.setattr(ai.llm, "account", lambda *a: None)
    monkeypatch.setattr(ai, "ask", lambda batch, cfg, key: (seen.extend(b["title"] for b in batch) or [None] * len(batch), {}))
    monkeypatch.setattr(press, "classify", lambda t: ("attack", 3 if "tués" in t else 1))
    ai.analyze([{"title": f"titre {i}"} for i in range(9)] + [{"title": "dix tués"}], {}, {"ai": {"enabled": True, "max_items_per_run": 3, "parallel": 1}}, print, NOW)
    assert not seen or seen[0] == "dix tués"


def test_ia_arretee_les_vraies_alertes_partent_encore(monkeypatch):
    """Constaté le 26/12 : crédit épuisé à 03 h 37, aucun titre lu ensuite."""
    logs, calls = [], []

    def refus(batch, cfg, key):
        calls.append(1)
        raise RuntimeError("400 Your credit balance is too low to access the Anthropic API")
    monkeypatch.setattr(ai, "secret", lambda k: "x")
    monkeypatch.setattr(ai.llm, "available", lambda *a: True)
    monkeypatch.setattr(ai.llm, "month_usage", lambda *a: {"usd": 0})
    monkeypatch.setattr(ai, "ask", refus)
    store = {}
    items = [{"title": f"Gunmen kill {i + 2} people in Kano attack"} for i in range(200)]
    ai.analyze(items, store, {"ai": {"enabled": True}}, logs.append, NOW)
    assert store["state"]["ai_down"] == {"since": NOW.isoformat(), "reason": "crédit Anthropic épuisé"} and any("IA ARRÊTÉE" in x for x in logs)
    assert len(calls) <= 8 and sum("lot ignoré" in x for x in logs) == 1
    ai.analyze(items, store, {"ai": {"enabled": True}}, logs.append, NOW + timedelta(hours=5))
    assert store["state"]["ai_down"]["since"] == NOW.isoformat()
    two = {"corroboration": {"independent": 2}, "tags": ["press"]}
    vrai, seul = ev("v", "attack", "NG", 12, 8.5, "Gunmen kill nine people in Kano attack"), ev("s", "attack", "NG", 12, 8.5, "Gunmen kill nine people in Kano attack", tags=("press",))
    vague = {**ev("w", "terrorism", "NG", 12, 8.5, "Army chief briefs governor on terrorism"), **two}
    vrai.update(two)
    assert triage.degraded([vrai, seul, vague], store["state"]) == 1 and [x["id"] for x in CE.fresh([vrai, seul, vague], NOW)] == ["v"]
    assert "not reviewed by the AI" in CE.reliability(vrai, "en")
    monkeypatch.setattr(ai.llm, "account", lambda *a: None)
    monkeypatch.setattr(ai, "ask", lambda batch, cfg, key: ([{"relevant": True}] * len(batch), {}))
    ai.analyze(items, store, {"ai": {"enabled": True}}, logs.append, NOW)
    assert "ai_down" not in store["state"] and triage.degraded([vrai], store["state"]) == 0 and not triage.alertable(vrai)


# ------------------------------------------------------------------ 2. cartes
class Tuile:
    def __init__(self):
        from PIL import Image
        b = BytesIO()
        Image.new("RGB", (256, 256), (230, 236, 220)).save(b, "PNG")
        self.content = b.getvalue()


@pytest.fixture
def tuiles(monkeypatch):
    pytest.importorskip("PIL")
    from veille import http
    asked = []
    monkeypatch.setattr(fond_carte, "_CACHE", {})
    monkeypatch.setattr(fond_carte, "_STATE", {"asked": 0, "fails": 0, "maps": 0})
    monkeypatch.setattr(http, "get", lambda url, **k: asked.append(url) or Tuile())
    return asked


def test_carte_rues_et_relief(tuiles):
    from PIL import Image
    e = ev("a", "attack", "FR", 48.777, 2.0, "x", place="Trappes")
    png = minimap.render(e, "fr")
    im = Image.open(BytesIO(png))
    assert png[:2] == b"\xff\xd8" and im.size == (1120, (300 + 4 + 230) * 2) and len(png) < 900_000
    assert any("World_Topo_Map/MapServer/tile/13/" in u for u in tuiles) and len(tuiles) <= 45     # vue rapprochée : les rues
    assert Image.open(BytesIO(minimap.render({**e, "precision": "region"}, "fr"))).size == (1120, 720)   # lieu vague : pas de fausse précision
    assert minimap.render(e, "en", site={"lat": 48.85, "lon": 2.35, "radius_km": 20})[:2] == b"\xff\xd8"
    n = len(tuiles)
    minimap.render(e, "en")
    assert len(tuiles) == n                                                                      # mémoire du passage


def test_carte_dessinee_si_le_service_est_en_panne(monkeypatch):
    monkeypatch.setattr(fond_carte, "_CACHE", {})
    monkeypatch.setattr(fond_carte, "_STATE", {"asked": 0, "fails": 0, "maps": 0})
    e = ev("a", "attack", "FR", 48.777, 2.0, "x", place="Trappes")
    assert [minimap.render(e, "fr")[:4] for _ in range(3)] == [b"\x89PNG"] * 3 and fond_carte._STATE["fails"] == 2 and not fond_carte.enabled()


def test_vue_mercator():
    v = fond_carte.View(2.0, 48.777, 5, 1120, 600)
    assert v.z == 13 and 1.0 <= v.scale <= 2.0
    lo, la = v.back(*v.px(2.03, 48.76))
    assert abs(lo - 2.03) < 1e-6 and abs(la - 48.76) < 1e-6


def test_carte_de_prealerte_et_piece_jointe(tuiles):
    from email.message import EmailMessage
    r = {"countries": ["PE"], "hits": [{"items": [{"lat": -16.4, "lon": -71.54, "precision": "city"}]}, {"items": [{"lat": -16.6, "lon": -72.7, "precision": "city"}]}]}
    jpg = minimap.render_zone(r, "fr")
    assert jpg[:2] == b"\xff\xd8" and [p["n"] for p in carte_mail.clues(r)[0]] == [1, 2]
    m = EmailMessage()
    m.set_content("x")
    m.add_alternative("<p>x</p>", subtype="html")
    mail_style.attach_images(m, [("c", jpg)])
    assert any(p.get_content_type() == "image/jpeg" for p in m.walk())


# ------------------------------------------------------------------ 3. résumé
def hit(label, *items, **k):
    return {"label": label, "items": list(items), "n": len(items), "points": 2, "weight": 2, **k}


def test_resume_en_clair():
    a = {"origin": "event", "kind": "fait", "category": "terrorism", "label": "Attack", "place": "Ranchi", "country": "IN", "precision": "city", "lat": 23.35, "lon": 85.33, "at": "2026-12-26T08:40:00Z"}
    b = {"origin": "news", "kind": "prevision", "category": "infrastructure", "label": "Vols annulés", "label_en": "Flights cancelled at Dhanbad airport", "place": "Dhanbad", "country": "IN", "precision": "city",
         "lat": 23.8, "lon": 86.43, "at": "2026-12-26T09:00:00Z"}
    r = {"hits": [hit("A", a), hit("B", b)], "stage": "now", "effect": "demande", "impacts": [{"desk": "TRAV", "uplift": 60}], "name": "Crise à l'étranger"}
    r["code"] = "ETRANGER"
    en = phrases.prealert(r, "en", "Crisis abroad", C.PARIS, zone="Ranchi (India)")
    assert en == "A “Crisis abroad” situation is ongoing in the Ranchi (India) area. It is due to the convergence of two clues: terrorist attack and one news article (flight cancellations)."
    fr = phrases.prealert({**r, "stage": "pre"}, "fr", "Crise à l'étranger", C.PARIS, zone="Ranchi (Inde)")
    assert fr == "Une pré-alerte « Crise à l'étranger » est en cours pour la zone Ranchi (Inde). Cela est dû à la convergence de deux indices : attaque terroriste et un article de presse (annulations de vols)."
    assert phrases.where({"place": "Le Caire", "country": "EG", "precision": "city"}, "fr") == " au Caire (Égypte)"
    assert phrases.where({"country": "IN", "precision": "country"}, "en") == " in India (exact place not given)"
    assert phrases.prealert({"hits": []}, "fr", "x") == ""


def test_resume_juste_sous_la_situation_en_cours():
    src = (Path(C.__file__)).read_text(encoding="utf-8")
    body = src[src.index("def prealert_html"):]
    assert body.index("_lead(T, r, org)") < body.index("{escape(first)}") < body.index("{escape(impact)}") < body.index("sections(org, r, lang)")
    page = (C.ROOT / "docs" / "prealerte.js").read_text(encoding="utf-8")
    assert page.index("Situation en cours") < page.index("pr-brief") < page.index("<h1>${esc(p && p.name")


def test_resume_d_un_evenement_sans_resume():
    e = ev("a", "attack", "FR", 48.777, 2.0, "x", place="Trappes", summary="Detected in local and international press (1 outlet(s)).")
    _, text, _, _ = CE.content_full({"name": "C"}, e, {"code": "TRAV"}, None, "en", "https://angor.fr", C.TXT["en"]["verdicts"] and {k: C.TXT[k]["verdicts"] for k in C.TXT}, with_map=False)
    assert "Detected in" not in text and "An attack was reported in Trappes (France) on 26/12 at 14:50. According to ma." in text


# ------------------------------------------------------------------ 4. distances
def etranger(events, news):
    pat = C.evaluate({"catalogue": ["ETRANGER"], "org": "o"})[0]
    return C.evaluate({"now": ISO(NOW), "data": C._data({"events": events, "news": news}), "calendar": [], "patterns": [pat], "watch": ["FR"], "base": ["FR"]})[0]


def art(i, title, place="", iso="IN", **k):
    return {"id": i, "source": f"journal {i}", "title": title, "title_en": title, "country": iso, "place": place, "category": "infrastructure", "severity": 2, "date": ISO(NOW - timedelta(hours=3)), "url": f"https://e.org/{i}", **k}


DHANBAD = ev("d", "attack", "IN", 23.80, 86.43, "200 Naxalites attack Dhanbad Intercity; sub-inspector and RPF jawan killed", sev=4, place="Dhanbad", physical=True, admiralty="B2")


@node
def test_inde_attaque_et_evacuation_a_1560_km():
    kulgam = "Flash Flood Threat: Evacuation underway in Kulgam's Devsar"
    assert etranger([DHANBAD], [art("k", kulgam, "Kulgam")])["level"] != "alert"                              # le cas réel : lieu cité, sans position
    assert etranger([DHANBAD], [art("k", "Flights cancelled at Srinagar airport", "Srinagar", lat=34.08, lon=74.8, precision="city")])["level"] != "alert"
    assert etranger([DHANBAD], [art("k", "Flights cancelled at Indian airports")])["level"] != "alert"         # lieu inconnu dans un grand pays
    ok = etranger([DHANBAD], [art("k", "Flights cancelled at Ranchi airport", "Ranchi", lat=23.35, lon=85.33, precision="city")])
    assert ok["level"] == "alert" and "It is due to the convergence of two clues" in C.brief({**C.focus(ok), "name": ok["name"], "stage": "now"}, "en")
    assert etranger([DHANBAD], [art("k", "Village evacuation after flood near Ranchi", "Ranchi", lat=23.35, lon=85.33, precision="city")])["level"] != "alert"   # ni aéroport ni rapatriement


@node
def test_petit_pays_et_presse_non_lue():
    liban = ev("b", "attack", "LB", 34.43, 35.84, "Attack kills ten in Tripoli", sev=4, physical=True, admiralty="B2")
    assert etranger([liban], [art("k", "Beirut airport closed, all flights cancelled", iso="LB")])["level"] == "alert"
    assert etranger([{**liban, "tags": ["press"]}], [art("k", "Beirut airport closed, all flights cancelled", iso="LB")])["level"] != "alert"


@node
def test_distance_depuis_le_bord_de_la_vigilance():
    ind = [{"label": "Panne", "source": "event", "kind": "any", "scope": "all", "categories": ["infrastructure"], "weight": 2},
           {"label": "Tempête", "source": "event", "kind": "any", "scope": "all", "categories": ["storm"], "weight": 2}]
    pat = {"code": "DEMO_COUPURE", "name": "Coupure", "family": "f", "threshold": 4, "window_h": 48, "indicators": ind}
    panne = ev("p", "infrastructure", "AU", -30.75, 121.47, "Kalgoorlie hit by power outage", physical=True, admiralty="B2")
    storm = lambda lat, lon, km: {"id": "v", "source": "Vigilances CAP (OMM)", "category": "storm", "severity": 3, "country": "AU", "lat": lat, "lon": lon, "precision": "region",  # noqa: E731
                                  "title": "Orange warning – Australia", "zone": {"km": km, "p": []}, "tags": [], "date": ISO(NOW), "admiralty": "A1"}
    run = lambda e: C.evaluate({"now": ISO(NOW), "data": C._data({"events": [panne, e], "news": []}), "calendar": [], "patterns": [pat], "base": ["FR"]})[0]["level"]  # noqa: E731
    assert run(storm(-32.0, 118.0, 300)) == "alert" and run(storm(-17.0, 126.0, 300)) != "alert"      # Kimberley, 1 600 km
    assert C._data({"events": [storm(0, 0, 300)], "news": []})["events"][0]["zone"] == {"km": 300}


def test_prealertes_deja_envoyees_relues(monkeypatch):
    a = {"origin": "event", "kind": "fait", "category": "attack", "label": DHANBAD["title"], "place": "Dhanbad", "country": "IN", "precision": "city", "lat": 23.8, "lon": 86.43, "at": ISO(NOW)}
    b = {"origin": "news", "kind": "fait", "category": "flood", "label": "Evacuation underway in Kulgam", "place": "Kulgam", "country": "IN", "at": ISO(NOW)}

    class Gaz:
        def geocode(self, place, iso):
            return {"place": place, "lat": 33.64, "lon": 75.02} if place == "Kulgam" else None
    monkeypatch.setattr(press, "gazetteer", lambda *a: Gaz())
    sig = lambda i, x, **k: {"id": i, "source": "Anticipation · ETRANGER", "status": "watch", "evidence": {"pattern": "ETRANGER", "effect": "demande", "stage": "now", "indicators": [hit("A", a), hit("B", x)], **k}}  # noqa: E731
    got = {}

    class DB:
        def patch(self, path, body):
            got[path.split("eq.")[1]] = body
    near = {**b, "place": "Ranchi", "lat": 23.35, "lon": 85.33, "precision": "city"}
    rows = [sig("loin", dict(b)), sig("pres", near), sig("flou", {**b, "place": ""}), sig("agenda", {**b, "origin": "calendar", "place": ""})]
    assert C.revise(DB(), {"id": "o", "name": "C", "_patterns": [{"code": "ETRANGER", "name": "Crise à l'étranger (voyageurs)"}]}, rows, NOW, print) == 2
    assert got["loin"]["status"] == "ignored" and got["loin"]["evidence"]["withdrawn"]["km"] == 1558 and got["flou"]["evidence"]["withdrawn"]["km"] is None
    assert "status" not in got["pres"] and "status" not in got["agenda"] and "due to" in got["pres"]["evidence"]["brief"]["en"]
    assert C.revise(DB(), {"id": "o", "name": "C"}, rows, NOW, print) == 0                      # une seule fois
    assert len(C._small()) > 80 and "IN" not in C._small() and "LB" in C._small()


def test_un_article_du_fil_porte_sa_position():
    src = (C.ROOT / "veille" / "press.py").read_text(encoding="utf-8")
    assert '"precision": loc.get("precision", "city")} if loc and loc.get("lat") is not None' in src
