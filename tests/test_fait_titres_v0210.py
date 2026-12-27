"""v0.210 : les cinq fiches signalées par Stef le 27/12, et 380 titres réels publiés ce jour-là."""
import json
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import coordination as C, fait, press, titres, triage

NOW = datetime(2026, 12, 27, 1, 0, tzinfo=timezone.utc)
CORPUS = json.loads((Path(__file__).parent / "titres_2026-12-27.json").read_text(encoding="utf-8"))
CAIRO = "Cairo condemns Lake Chad attack that killed 56 Chadian soldiers"
IRAQ = "Iraq sends a senior security delegation led by Hadi al-Amiri to Tehran after 13 drones hit oil tankers off Basra, causing an estimated $700M in damage"
GAZA = "⚡️ Two Palestinians were killed in an Israeli airstrike targeting the al-Safatawi neighborhood north of Gaza City. 💧 Rainbet.com the #1 Non-KYC Crypto Casino & Sportsbook…"
SUDAN = "🇸🇩 Three killed in Gedaref drone strike as Sudan army accuses RSF of crossing from Ethiopia Three people were killed Friday when a drone struck a house in Gedaref, eastern…"
KYIV = "У Києві кількість постраждалих зросла до 14, загинула людина. Ось що відомо про наслідки атак в інших населених пунктах: 🔴 Запоріжжя . Через удар по багатоповерхівці загинула…"


def ev(title, cat="attack", iso="EG", place="Cairo", lat=30.04, lon=31.24, tags=(), **k):
    return {"id": k.pop("id", "press-x"), "source": "Press", "category": cat, "severity": 3, "country": iso, "place": place, "lat": lat, "lon": lon, "precision": "city", "title": title,
            "tags": ["auto-detected", "press", *tags], "date": (NOW - timedelta(hours=5)).isoformat(), "confidence": "low", "sources": [{"name": "m", "title": title}], **k}


class Gaz:
    """Dictionnaire de lieux réduit : le vrai (GeoNames) n'est pas livré avec les tests."""
    class countries:  # noqa: N801
        by_iso2 = {"TD": {"name_en": "Chad", "label": [18.6, 15.3]}}
    spots = [("Basra", {"country": "IQ", "place": "Basrah", "lat": 30.5, "lon": 47.8, "precision": "city"}), ("Chad", {"country": "TD"}), ("Tehran", {"country": "IR", "place": "Tehran", "lat": 35.7, "lon": 51.4, "precision": "city"})]

    def locate(self, t, *a):
        return next((dict(v) for k, v in self.spots if k in t), None)


def test_publicite_et_formules_de_canal():
    assert fait.clean(GAZA) == "Two Palestinians were killed in an Israeli airstrike targeting the al-Safatawi neighborhood north of Gaza City."
    assert fait.clean("Rainbet.com the #1 Non-KYC Crypto Casino & Sportsbook") == ""
    assert "למבזק" not in fait.clean("🔴 ‏רחובות בתל אביב כבר נחסמו לקראת ההפגנה נגד הממשלה למבזק המלא ב-ynet >") and len(fait.clean("🔴 ‏רחובות בתל אביב כבר נחסמו למבזק המלא ב-ynet >")) > 20
    for t in ("Fire at casino in Las Vegas kills two", "Thousands join the protest in Lima", "Residents donate blood after attack in Kabul", "Crypto exchange hacked, $200M stolen", "Protesters support our farmers in Lyon"):
        assert fait.clean(t) == t
    assert triage.verdict(ev("Rainbet.com casino", said="publicite"), NOW) == ("noise", "publicité")


def test_le_caire_condamne():
    kind, text, _ = fait.frame(CAIRO)
    assert kind == "rapporte" and text.startswith("Lake Chad attack")
    e = ev(CAIRO)
    fait.run([e], Gaz(), NOW, lambda *_: None)
    assert e["said"] == "rapporte" and e["country"] == "TD" and e["precision"] == "country"       # plus jamais au Caire
    assert titres.build({**e, "toll": {"dead": 56}})["fr"] == "Attaque armée – Tchad – 56 morts" and not triage.alertable(e)
    seul = ev("Cairo condemns the terrorist rhetoric of Tel Aviv")
    fait.run([seul], Gaz(), NOW, lambda *_: None)
    assert triage.verdict(seul, NOW)[0] != "ok"


def test_bilan_a_la_voix_active():
    from veille import bilan_humain
    assert bilan_humain.read(CAIRO) == (56, None) and bilan_humain.read("Israeli fire has killed at least four people in Gaza") == (4, None)
    assert bilan_humain.read("Man killed, 3 injured in crash")[1] == 3 and bilan_humain.read("Police say man killed 2 days ago")[0] is None


def test_irak_l_incident_est_l_attaque_de_drones():
    kind, text, _ = fait.frame(IRAQ)
    assert kind == "rapporte" and text.startswith("13 drones hit oil tankers off Basra")
    e = ev(IRAQ, "armed_conflict", "IQ", "Baghdad", 33.3, 44.4)
    fait.run([e], Gaz(), NOW, lambda *_: None)
    assert e["place"] == "Basrah" and titres.build(e) == {"fr": "Attaque de drones contre des pétroliers – Basrah, Irak", "en": "Drone attack on oil tankers – Basrah, Iraq"}


def test_reaction_rattachee_a_l_incident_deja_sur_la_carte():
    e, b = ev(IRAQ, "armed_conflict", "IQ", "Baghdad", 33.3, 44.4, id="r"), ev("New attack targets oil tanker at Basra ports", "attack", "IQ", "Basrah", 30.5, 47.8, id="b")
    fait.run([e, b], Gaz(), NOW, lambda *_: None)
    for x in (e, b):
        x["triage"] = {"status": "ok"}
    assert fait.attach([e, b], lambda *_: None) == 1 and e["triage"]["status"] == "context" and b["triage"]["status"] == "ok"


def test_titre_analytique_sans_traduction():
    e = ev(fait.clean(KYIV), "armed_conflict", "UA", "Kyiv", toll={"dead": 1, "injured": 14}, lang="uk")
    t = titres.build(e)
    assert t["en"].startswith("Military strike") and t["en"].endswith("Kyiv, Ukraine – 1 killed, 14 injured") and not re.search("[а-яА-Я]", t["fr"] + t["en"])
    s = titres.build(ev(fait.clean(SUDAN), "armed_conflict", "SD", "Gedaref", toll={"dead": 3}))
    assert s == {"fr": "Attaque de drones contre une habitation – Gedaref, Soudan – 3 morts", "en": "Drone attack on a house – Gedaref, Sudan – 3 killed"}


def test_corpus_attributions_gardees_declarations_ecartees():
    say = [t for t in CORPUS["declarations"] if re.search(r"\b(?:says?|say)\b", t) and fait.EVENT.search(t)]
    assert len(say) > 80 and sum(fait.frame(t)[0] == "fait" for t in say) / len(say) > 0.93            # « X says… » rapporte un fait
    for t in ("Armed Forces ready to assist Kelantan residents if floods hit, says Defence Force chief", "Kinshasa accuses Rwanda of using mercenaries as rebels approach key city",
              "Army Chief Orders Troops to Intensify Offensive Against Terrorists’ Hideouts in North-East"):
        assert fait.frame(t)[0] == "declaration", t
    for t in ("Protests in Hamburg condemn aggression against Yemen", "Doctors protest, call for urgent action to save Dr Govinda KC", "Libyan protesters in Tripoli call for deportation of migrants",
              "Nepal condemns Israeli killing of four nationals; protests erupt in Kathmandu", "Petrol bomb attack on Fuad's house in Barishal, NCP condemns", "Army rejects complicity claim, says two soldiers killed in Plateau attacks"):
        assert fait.frame(t)[0] == "fait", t


def test_corpus_titres_courts_et_dans_la_bonne_langue():
    for c, iso, place, title in CORPUS["fiches"]:
        t = titres.build(ev(fait.clean(title), c, iso, place))
        for lang in ("fr", "en"):
            assert 5 < len(t[lang]) < 130 and not re.search(r"[\u0400-\u04ff\u0590-\u06ff\u3040-\u9fff]", t[lang]) and not t[lang].endswith("…"), (title, t)


def test_copies_pour_l_affichage_seulement():
    e = ev("Drone strike on market kills 14 in El Fasher", "armed_conflict", "SD", "El Fasher", title_en="Drone strike on market kills 14 in El Fasher", toll={"dead": 14})
    officiel = {"id": "u", "source": "USGS", "title": "M 5.1", "tags": []}
    out = titres.publish([e, officiel], lambda *_: None)
    assert out[0]["title_en"] == "Drone attack on a market – El Fasher, Sudan – 14 killed" and out[0]["src_en"].startswith("Drone strike") and out[0]["std"]
    assert e["title_en"].startswith("Drone strike") and "std" not in e and out[1] is officiel


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_les_scenarios_lisent_toujours_les_mots_du_journal():
    e = ev("Curfew declared in Kano after clashes", "unrest", "NG", "Kano", 12.0, 8.5, tags=("ai",), severity=3, admiralty="B2", physical=True)
    pat = {"code": "X", "name": "x", "family": "f", "threshold": 4, "window_h": 48, "indicators": [{"label": "Couvre-feu", "source": "event", "kind": "any", "scope": "all", "words": ["curfew"], "weight": 5}]}
    got = C.evaluate({"now": NOW.isoformat(), "data": C._data({"events": titres.publish([e], lambda *_: None), "news": []}), "calendar": [], "patterns": [pat], "base": ["NG"]})[0]
    got = C.focus(got)
    assert got["hits"] and got["hits"][0]["items"][0]["label_en"].startswith("Riot or clashes – Kano")


def test_travaux_programmes_speculation_et_sport():
    assert press.context("Corte de luz en Durango el lunes 28 de diciembre: horarios y comunidades afectadas por mantenimiento de la CFE", "infrastructure") == "travaux programmés"
    assert press.context("US Military Refuelling Flights to Florida Fuel Speculation Over Possible Cuba Strike", "unrest") == "spéculation"
    assert press.not_incident("Bruno Pinheiro suspenso um jogo por protestos ao árbitro", "unrest") and press.not_incident("Equipe de Belo se manifesta após cobrança por dívida", "unrest")
