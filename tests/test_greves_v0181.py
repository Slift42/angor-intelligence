"""v0.181 : deux familles de grèves seulement – grosse grève des transports, mobilisation massive. Titres réels du 22/12/2026."""
import shutil
from datetime import date, datetime, timedelta, timezone

import pytest

from veille import agenda, coordination as C, greves

NOW = datetime(2026, 12, 30, 8, tzinfo=timezone.utc)
node = pytest.mark.skipif(not shutil.which("node"), reason="node absent")

TRANSPORT = ["Grève du métro londonien annoncée pour la Saint-Sylvestre", "Préavis de grève nationale à la SNCF à partir du 5 janvier",
             "Grève des agents de sécurité : files d'attente allant jusqu'à 40 minutes à l'aéroport d'El Prat", "Grève des contrôleurs aériens : 30 % des vols annulés jeudi",
             "Italian rail strike to hit trains on Friday", "Grève nationale des routiers à partir de lundi"]
MASSIVE = ["Grève générale en France jeudi : les syndicats appellent à bloquer le pays", "France: 73,000 protesters, 662 arrests in youth and cost-of-living protests",
           "600,000 protest in France over budget bill, highest since September", "Budget : 1,2 million de manifestants selon la CGT"]
IGNORED = ["« Les Pères Noël en colère » appellent à la grève illimitée à Auchan Noyelles-Godault", "Grève dans les supermarchés à enseigne Carrefour; piquet à Carugate mercredi 23 décembre",
           "Enseignants en grève : protestation à l’aéroport de Barajas T4 à Madrid", "SAA échoue à retirer aux pilotes le droit de grève",
           "SNCF: strike on line L, western Paris suburbs, extended until Monday", "Grève à Florianópolis : la justice ordonne le retour de 80 % des bus, amende quotidienne de 100 000 R$ maintenue",
           "La grève de 24 heures des dockers aux quais Cosco du Pirée a bien lieu", "Les internes donnent 72 heures au gouvernement avant une grève générale",
           "Siraha : les planteurs de canne à sucre entament une grève de la faim pour un prix minimum", "Russian strike hits railway station in Kharkiv",
           "Dans les data centers d'OVHcloud, la grève pour les salaires s'étend aux conditions de travail", "Fin de la grève à la SNCF, trafic normal lundi",
           "Lufthansa pilots strike called off", "Amende de 100 000 euros après la manifestation des bus", "Rassemblement de 300 personnes devant la mairie"]


def test_tri_sur_titres_reels():
    assert {t: greves.kind(t) for t in TRANSPORT} == {t: "transport" for t in TRANSPORT}
    assert {t: greves.kind(t) for t in MASSIVE} == {t: "massive" for t in MASSIVE}
    assert {t: greves.kind(t) for t in IGNORED} == {t: None for t in IGNORED}
    assert greves.kind("Interns give the government 72 hours before a general strike", IGNORED[7]) is None
    assert greves.kind("Pilots' stop work", "Grève de douze heures : les pilotes DHL de l'aéroport Leipzig/Halle arrêtent le travail") is None
    assert greves.kind("Sciopero generale il 12 gennaio, treni fermi") == "transport+massive"


def news(i, title, src="Média", cat="unrest", iso="GB", **k):
    return {"id": f"n{i}", "source": src, "title": title, "category": cat, "severity": 2, "country": iso, "date": C._iso(NOW - timedelta(hours=3)), "url": f"https://x.fr/{i}", **k}


def test_agenda_sans_les_petites_greves():
    rows = [news(1, IGNORED[0], announced="2026-12-31"), news(2, TRANSPORT[0], "BBC", announced="2026-12-31"), news(3, TRANSPORT[0] + " !", "Sky", announced="2026-12-31"),
            news(4, "Manifestation des agriculteurs à Lyon", announced="2026-12-31")]
    out = agenda.announced(rows, date(2026, 12, 30), date(2027, 1, 30))
    assert sorted(e["type"] for e in out) == ["other", "strike"]
    s = next(e for e in out if e["type"] == "strike")
    assert s["strike"] == "transport" and s["outlets"] == ["BBC", "Sky"]


def catalogue():
    return {p["code"]: p for p in C.evaluate({"catalogue": ["GREVE", "GREVE_EMEUTES"], "org": "o"})}


def run(code, items=(), events=(), cal=()):
    items, events = [dict(x) for x in items], [dict(x) for x in events]
    greves.tag(items), greves.tag(events)
    return C.evaluate({"now": C._iso(NOW), "data": C._data({"events": events, "news": items}), "calendar": C._calendar(cal), "watch": ["GB", "FR", "IT"], "patterns": [catalogue()[code]]})[0]


@node
def test_metro_de_londres_oui_supermarche_non():
    cal = [{"d": "2026-12-31", "iso": "GB", "type": "strike", "t_fr": TRANSPORT[0], "strike": "transport", "url": "https://x.fr/1", "outlets": ["BBC"]}]
    one = news(1, TRANSPORT[0], "BBC")
    assert run("GREVE", [one], cal=cal)["level"] == "watch"                                # le même article, lu deux fois
    r = run("GREVE", [one, news(2, "Tube strike to shut London Underground on New Year's Eve", "Sky")], cal=cal)
    assert r["level"] == "alert" and r["countries"] == ["GB"]
    shops = [news(3, IGNORED[1], "Il Giorno", iso="IT"), news(4, IGNORED[0], "La Voix du Nord", iso="FR")]
    assert run("GREVE", shops)["level"] == run("GREVE_EMEUTES", shops)["level"] == "calm"


@node
def test_mobilisation_massive_et_emeutes():
    riot = {**news(5, "Heurts et barricades à Paris, gaz lacrymogène", "Le Parisien", iso="FR"), "lat": 48.85, "lon": 2.35, "precision": "city", "admiralty": "B2"}
    r = run("GREVE_EMEUTES", [news(6, MASSIVE[1], "Le Monde", iso="FR")], [riot])
    assert r["level"] == "alert" and "unrest" in r["risks"] and "SUR" in catalogue()["GREVE_EMEUTES"]["impacts"]
    assert run("GREVE_EMEUTES", events=[riot])["level"] != "alert"                         # des heurts sans mobilisation massive


class DB:
    def __init__(self):
        self.posts, self.patches = [], []

    def post(self, t, b):
        self.posts.append((t, b))
        return [b]

    def patch(self, p, b):
        self.patches.append((p, b))


@node
def test_scenario_mis_a_jour_une_seule_fois():
    old = {"code": "GREVE", "name": "Grèves", "threshold": 6, "impacts": {"TRAV": 10}, "indicators": [{"label": x} for x in C.OLD_STRIKES]}
    db, org = DB(), {"id": "o", "name": "O"}
    out = C.upgrade_strikes(db, org, [old], print)
    assert [p["code"] for p in out] == ["GREVE", "GREVE_EMEUTES"] and out[0]["threshold"] == 6 and out[0]["impacts"] == {"TRAV": 10}
    assert out[0]["indicators"][0]["strike"] == "transport" and set(db.patches[0][1]) == {"name", "indicators"} and len(db.posts) == 1
    assert C.upgrade_strikes(db, org, out, print) == out and len(db.posts) == 1
    mine = [{**old, "indicators": [{"label": "à moi"}]}]
    assert C.upgrade_strikes(db, org, mine, print) == mine and len(db.posts) == 1          # réglage personnel : intact
