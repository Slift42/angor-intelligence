"""v0.233 : phrase type comprise en cinq secondes, sources en liens courts, indices trop éloignés (Algérie et France, 1 103 km), alertes
israéliennes publiées seulement si une autre source les confirme."""
import json
import shutil
from datetime import datetime, timedelta, timezone

import pytest

from test_prealertes_crise_v0232 import patterns
from test_prealertes_zones_v0172 import NOW as N0, ev, ind
from veille import coordination as C
from veille.connectors import Context, alertes_officielles as A
from veille.geo import Countries

node = pytest.mark.skipif(not shutil.which("node"), reason="node absent")
NOW = datetime(2027, 1, 2, 16, 0, tzinfo=timezone.utc)


def run(events, indicators=None, news=None, thr=4, code="CRUE"):
    p = [{"code": code, "name": "Crues, inondations, fortes pluies", "family": "f", "threshold": thr, "window_h": 72, "indicators": indicators}] if indicators else [x for x in patterns() if x["code"] == code]
    return C.evaluate({"now": C._iso(N0), "data": C._data({"events": events, "news": news or []}), "calendar": {"events": []}, "base": ["FR"], "patterns": p,
                       "desks": [{"id": "1", "code": "HAB", "name": "Habitation"}, {"id": "2", "code": "SUR", "name": "Sûreté"}]})[0]


@node
def test_algerie_et_france_ne_forment_plus_une_zone():
    dz = ev("dz", "flood", "DZ", 35.581, 4.09, sev=3, title="Vigilance orange pluie / crues – Algérie (26 zones)", precision="region", zone={"km": 435})
    fr = ev("fr", "storm", "FR", 44.8412, -0.5805, sev=3, title="Tempête Éric – France (24 lieux)", zone={"km": 600})
    r = run([dz, fr], [ind("flood", 3), ind("storm", 2)])
    assert r["level"] != "alert" and all(len(z["countries"]) < 2 for z in r["zones"])
    # voisins réels, de part et d'autre d'une frontière : toujours ensemble (Fribourg et Bâle)
    a = ev("de", "flood", "DE", 47.996, 7.852, sev=3, title="Vigilance orange – Allemagne")
    b = ev("ch", "storm", "CH", 47.56, 7.624, sev=3, title="Tempête – Bâle", zone={"km": 31})
    assert set(run([a, b], [ind("flood", 3), ind("storm", 2)], thr=3.5)["countries"]) == {"CH", "DE"}


@node
def test_la_pre_alerte_deja_envoyee_est_retiree():
    evd = {"pattern": "CRUE", "indicators": [{"label": "a", "items": [{"origin": "event", "country": "DZ", "lat": 35.581, "lon": 4.09, "reach": 435, "precision": "region", "category": "flood"}]},
                                             {"label": "b", "items": [{"origin": "event", "country": "FR", "lat": 44.84, "lon": -0.58, "reach": 600, "precision": "city", "category": "storm"}]}]}
    assert C.too_far(evd)["km"] > 1000
    evd["indicators"][0]["items"][0].update(country="FR", lat=43.3, lon=6.1)
    assert C.too_far(evd) is None                                                       # une même intempérie dans un seul pays : inchangé


@node
def test_indices_sans_rapport_pour_la_securite():
    shot = ev("s", "attack", "US", 37.88, -121.27, sev=4, title="Shooting at French Camp church", read=True)
    gov = {"id": "g", "source": "Action News Jax", "title": "Governor declares state of emergency over historic flooding in South Georgia", "category": "flood", "severity": 2, "date": C._iso(N0), "country": "US"}
    assert run([shot], news=[gov], code="DEMO_EVAC")["level"] != "alert"
    clash = ev("k", "armed_conflict", "IN", 34.08, 74.8, sev=4, title="Armed clash in Kashmir", read=True)
    av = {"id": "v", "source": "Greater Kashmir", "title": "Gurez avalanche tragedy: Army deploys helicopters for evacuation", "category": "unrest", "severity": 2, "date": C._iso(N0), "country": "IN", "lat": 34.086, "lon": 74.806, "precision": "city", "place": "Srinagar"}
    assert run([clash], news=[av], code="DEMO_EVAC")["level"] != "alert"
    curfew = {**av, "id": "c", "title": "Curfew imposed in Srinagar after clashes"}
    assert run([clash], news=[curfew], code="DEMO_EVAC")["level"] == "alert"             # un vrai couvre-feu compte toujours


@node
def test_phrase_type_zone_impact_et_liens_courts():
    a = ev("a", "flood", "FR", 42.203, 9.172, sev=3, title="Vigilance orange pluie-inondation – France (2 zones)", title_fr="Vigilance orange pluie-inondation – France (2 zones)", title_en="Orange rain-flood alert – France (2 zones)",
           precision="region", place="Corse-du-Sud, Haute-Corse", url="https://meteoalarm.org/x")
    b = ev("b", "storm", "FR", 42.1, 9.0, sev=3, title="Tempête Éric – France", title_fr="Tempête Éric – France", title_en="Storm Éric – France", url="https://f.fr/1", place="Corse")
    r = run([a, b], [ind("flood", 3), ind("storm", 2)])
    z = {**C.focus(C.fresh(r)[0]), "signal_id": "s1", "stage": "pre", "impacts": [{"desk": "HAB", "desk_name": "Habitation", "uplift": 80, "desk_id": "1"}]}
    _, text, html = C.email_content({"name": "Test Centre"}, z, "l", None, lang="fr")
    lines = text.split("\n")
    assert lines[1] == "Une pré-alerte « Inondation » est en cours pour la zone Corse (France). Cela est dû à la convergence de deux indices : vigilance orange pluie-inondation et tempête Éric."
    assert lines[2].startswith("Impact attendu : +80 % d'appels pour Habitation, du ")
    assert "points. La pré-alerte se déclenche à partir de 4 points." in text and "note sur" not in text
    assert ">média a</a>" in html and "https://f.fr/1" in html and "est en cours pour la zone Corse (France).</h1>" in html
    now = C.email_content({"name": "Test Centre"}, {**z, "stage": "now"}, "l", None, lang="en")[1].split("\n")
    assert now[0] == "🔴 Ongoing situation · Test Centre"
    assert now[1] == "A “Flooding” situation is ongoing in the Corse (France) area. It is due to the convergence of two clues: orange rain-flood alert and storm Éric."


# --- alertes israéliennes -----------------------------------------------------------------------------------------------------
def page(rows):
    return "".join(f'<div class="tgme_widget_message_wrap"><div data-post="PikudHaOref_all/{i}"><div class="tgme_widget_message_text js-message_text" dir="auto">{t}</div><time datetime="{w}"></time></div></div>' for i, (w, t) in enumerate(rows, 1))


CANAL = page([("2027-01-02T10:00:00+00:00", "🚨 ירי רקטות וטילים (2/1/2027) 12:00 אזור נגב"), ("2027-01-02T14:34:12+00:00", "⚠️ מבזק (2/1/2027) 16:34 התקרבו למרחב מוגן אזור דן"),
              ("2027-01-02T14:35:39+00:00", "🚨 ירי רקטות וטילים (2/1/2027) 16:35 אזור דן אור יהודה, אזור"), ("2027-01-02T14:36:39+00:00", "🚨 ירי רקטות וטילים (2/1/2027) 16:36 אזור שרון"),
              ("2027-01-02T14:45:03+00:00", "✅ עדכון (2/1/2027) 16:45 האירוע הסתיים השוהים במרחב המוגן יכולים לצאת. אזור דן")])


def test_alerte_israelienne_jamais_sans_temoin(monkeypatch):
    class R:
        text = CANAL
    monkeypatch.setattr(A.http, "get", lambda url, **k: R())
    cfg = {s["id"]: s for s in json.load(open("config/sources.json", encoding="utf-8"))["sources"]}["alertes_israel"]
    st = {}
    assert A.fetch(cfg, Context(Countries(), st, lambda *_: None, NOW)) == [] and "IL" not in st.get("alertes_locales", {})
    assert [x["k"] for x in st["alertes_attente"]["IL"]["log"]] == ["alerte", "alerte", "levee"]      # préavis ignoré, deux messages d'un même tir réunis
    assert A.corroborer(st, [], NOW, lambda *_: None) == 0 and "IL" not in st["alertes_locales"]
    far = {"country": "IL", "category": "armed_conflict", "date": "2027-01-02T14:50:00+00:00"}
    assert A.corroborer(st, [{**far, "sources": [{"name": "Pikud HaOref"}]}], NOW, lambda *_: None) == 0   # il ne se confirme pas lui-même
    log = []
    assert A.corroborer(st, [{**far, "sources": [{"name": "ynet"}]}], NOW, log.append) == 1                 # le tir de 10 h, sans témoin, reste en attente
    e = A.etat(st, None, NOW)[0]
    assert e["iso"] == "IL" and e["status"] == "levee" and "confirmé par ynet" in e["source"] and len(e["log"]) == 2
    assert e["log"][1]["title"] == "Alerte aux tirs : Tel-Aviv, Sharon" and e["log"][1]["title_en"] == "Incoming fire alert: Tel Aviv, Sharon"
    assert "1 en attente" in log[-1]
    A.corroborer(st, [], NOW + timedelta(minutes=30), lambda *_: None)
    assert "IL" not in st["alertes_locales"]                                                              # fiche infirmée ou retirée : l'alerte aussi
