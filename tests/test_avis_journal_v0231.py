"""v0.231 : journal des avis officiels, contrôle croisé, espace aérien par pays (DGAC), alertes officielles du Golfe."""
import json
from datetime import datetime, timedelta, timezone

from veille import avis_journal as J
from veille import transport
from veille.connectors import REGISTRY, Context, alertes_officielles, dgac_survol, embassy_alerts
from veille.geo import Countries

NOW = datetime(2027, 1, 2, 17, 0, tzinfo=timezone.utc)
COUNTRIES = Countries()
SRC = {s["id"]: s for s in json.load(open("config/sources.json", encoding="utf-8"))["sources"]}


def adv(base, mx=None, **k):
    return {"level": base, "base": base, "max": mx or base, **k}


def risk(**c):
    return {iso: {"advisories": a} for iso, a in c.items()}


def test_journal_premiere_lecture_muette_puis_changement_date_a_la_minute():
    st, log = {}, []
    assert J.relever(risk(QA={"FCDO (UK)": adv(1)}), st, NOW, log.append) == [] and not log
    out = J.relever(risk(QA={"FCDO (UK)": adv(3, url="https://x", updated="2027-01-02")}), st, NOW + timedelta(minutes=17), log.append)
    assert len(out) == 1 and out[0]["at"].startswith("2027-01-02T17:17") and (out[0]["from"], out[0]["to"], out[0]["dir"]) == (1, 3, "up")
    assert "QA FCDO 1→3" in log[0]
    # une région seulement se durcit : le niveau du pays ne bouge pas, le changement est noté quand même
    out = J.relever(risk(QA={"FCDO (UK)": adv(3, 4)}), st, NOW + timedelta(hours=1), log.append)
    assert (out[0]["from"], out[0]["to"], out[0]["from_max"], out[0]["to_max"], out[0]["dir"]) == (3, 3, 3, 4, "up")
    out = J.relever(risk(QA={"FCDO (UK)": adv(2)}), st, NOW + timedelta(hours=2), log.append)
    assert out[0]["dir"] == "down" and len(J.publier(st, NOW + timedelta(hours=2))) == 3
    assert J.publier(st, NOW + timedelta(hours=2))[0]["dir"] == "down"          # le plus récent d'abord
    assert J.publier(st, NOW + timedelta(days=31)) == []                         # 30 jours publiés
    J.relever(risk(QA={"FCDO (UK)": adv(2)}), st, NOW + timedelta(days=95), log.append)
    assert st["avis_journal"] == []                                              # 90 jours gardés


def test_notre_correction_de_lecture_n_est_pas_un_changement():
    st, log = {}, []
    J.relever(risk(BH={"MEAE (France)": adv(1)}), st, NOW, log.append)
    assert J.relever(risk(BH={"MEAE (France)": adv(3, lecture=2)}), st, NOW, log.append) == [] and "sans annonce" in log[-1]
    assert J.relever(risk(BH={"MEAE (France)": adv(4, lecture=2)}), st, NOW, log.append)[0]["from"] == 3


def test_reprise_des_changements_connus_sans_les_corrections_du_2_janvier():
    st = {"pulse_adv_changes": {"CU": [{"type": "advisory", "source": "MEAE (France)", "from": 2, "to": 3, "date": "2026-12-28"}],
                                "BH": [{"type": "advisory", "source": "MEAE (France)", "from": 1, "to": 3, "date": "2027-01-02"},
                                       {"type": "advisory", "source": "US State Dept", "from": 3, "to": 4, "date": "2027-01-01"}]}}
    J.relever({}, st, NOW, lambda *_: None)
    assert [(x["iso"], x["src"], x["day"]) for x in st["avis_journal"]] == [("CU", "MEAE (France)", True), ("BH", "US State Dept", True)]


def test_controle_croise_bahrein():
    st, log = {}, []
    r = risk(BH={"MEAE (France)": adv(1, url="u"), "US State Dept": adv(4), "FCDO (UK)": adv(3), "Canada": adv(3)},
             TN={"Auswärtiges Amt (DE)": adv(1), "FCDO (UK)": adv(1, 4), "US State Dept": adv(2, 4)},   # zones seulement : pas un écart
             RU={"MEAE (France)": adv(4), "US State Dept": adv(4)},
             XX={"Canada": adv(1), "US State Dept": adv(3)})                                            # un seul autre : rien
    out = J.ecarts(r, st, NOW, log.append)
    assert [(e["iso"], e["src"], e["others"][0]) for e in out] == [("BH", "MEAE (France)", ["US State Dept", 4])]
    assert J.ecarts(r, st, NOW + timedelta(days=2))[0]["since"] == out[0]["since"]
    r["BH"]["advisories"]["MEAE (France)"] = adv(3)
    assert J.ecarts(r, st, NOW) == [] and st["avis_ecarts"] == {}


# --- espace aérien ------------------------------------------------------------------------------------------------------------
P = "il est demandé aux transporteurs aériens français "
CARTE = {
    "Irak": {"title": "Irak", "type": "NOTAM", "ref": "F2567/26", "date": "13/01/2027", "content": P + "de ne pas pénétrer dans la totalité de l'espace aérien D'IRAK (FIR BAGDAD (ORBB))."},
    "Emirats Arabes Unis": {"title": "Emirats Arabes Unis", "type": "NOTAM", "ref": "F2569/26", "date": "13/01/2027", "content": "IL EST DEMANDE D'EXERCER UNE VIGILANCE ACCRUE LORS DU SURVOL"},
    "Koweit": {"title": "Koweit", "type": "NOTAM", "ref": "F2571/26", "date": "13/01/2027", "content": P + "d'exercer une vigilance accrue lors du survol"},
    "Bahreïn": {"title": "Bahreïn", "type": "NOTAM", "ref": "F2572/26", "date": "13/01/2027", "content": P + "d'exercer une vigilance accrue lors du survol"},
    "Mali": {"title": "Mali", "type": "NOTAM", "ref": "F2462/26", "date": "20/01/2027", "content": P + "de maintenir en permanence un niveau de vol supérieur ou égal au FL320 et de ne pas desservir ni identifier en déroutement l'aérodrome Modibo - Keita de Bamako (GABS)."},
    "Yemen": {"title": "Yemen", "type": "AIC", "ref": "A019/26", "date": "19/11/2026", "content": P + "de ne pas faire pénétrer leurs aéronefs dans l’espace aérien du Yémen, à l’exception des routes maritimes, en maintenant un niveau de vol supérieur ou égal au FL320."},
    "Moldavie": {"title": "Moldavie", "type": "AIC", "ref": "A019/26", "date": "19/11/2026", "content": P + "de ne pas pénétrer dans la partie de l'espace aérien Moldave définie par les points 481502N"},
    "Ukraine": {"title": "Ukraine", "type": "AIC", "ref": "A019/26", "date": "19/11/2026", "content": P + "de ne pas pénétrer dans les FIR LVIV (UKLV) ; à moins de 200 Nm dans les FIR MOSCOW (UUWV) et ROSTOV-NA-DONU (URRV)"},
    "Niger": {"title": "Niger", "type": "NOTAM", "ref": "A0841/26", "date": "15/11/2026", "content": "OPEN TO ALL FLIGHTS EXCEPT FOR FRENCH AIRCRAFT"},
    "Cuba": {"title": "Cuba", "type": "NOTAM", "ref": "F2654/26", "date": "04-01-2027", "content": "DE NE PAS PENETRER DANS LA TOTALITE DE L'ESPACE AERIEN CUBAIN"}}


def svg(data):
    return "<svg><script>/*<![CDATA[*/ (function() {\n const countryData = " + json.dumps(data, ensure_ascii=False) + ";\n function attachEvents() {} })</script></svg>"


def test_dgac_regles_et_phrases(monkeypatch):
    assert REGISTRY["dgac_survol"] is dgac_survol and SRC["dgac_survol"]["enabled"]
    c = Context(COUNTRIES, {}, print, NOW)
    recs, perdus, echus = dgac_survol.parse(dgac_survol.lire(svg(CARTE)), c)
    by = {r["isos"][0]: r for r in recs}
    assert not perdus and echus == ["Niger"]
    assert {k: v["rule"] for k, v in by.items()} == {"IQ": "eviter", "AE": "vigilance", "KW": "vigilance", "BH": "vigilance", "ML": "altitude", "YE": "partiel",
                                                     "MD": "zone", "UA": "eviter", "RU": "zone", "CU": "eviter"}
    assert by["ML"]["fl"] == 320 and by["ML"]["not_served"] == "Modibo - Keita de Bamako" and by["CU"]["until"] == "2027-01-04" and by["YE"]["until"] is None
    assert "9800 m" in transport.phrase("altitude", 320)


def test_dgac_memoire_et_annonces(monkeypatch):
    pages, calls = {"svg": svg(CARTE), "n": "a_291226.svg"}, []

    class R:
        def __init__(self, t):
            self.text = t

    def get(url, **k):
        assert k["robots"]
        calls.append(url)
        return R(pages["svg"] if url.endswith(".svg") else f'<object data="{pages["n"]}" type="image/svg+xml">')
    monkeypatch.setattr(dgac_survol.http, "get", get)
    st = {}
    c = Context(COUNTRIES, st, lambda *_: None, NOW)
    dgac_survol.fetch({}, c)
    assert not c.news and len(calls) == 2                       # première lecture : muette
    dgac_survol.fetch({}, Context(COUNTRIES, st, lambda *_: None, NOW + timedelta(minutes=30)))
    assert len(calls) == 3                                      # carte inchangée : le SVG n'est pas relu
    # prolongation à l'identique : rien ; règle durcie : annoncée
    d = json.loads(json.dumps(CARTE))
    d["Koweit"].update(ref="F9/27", date="27/01/2027")
    d["Bahreïn"]["content"] = P + "de ne pas pénétrer dans l'espace aérien du BAHREIN"
    pages.update(svg=svg(d), n="b_030127.svg")
    c = Context(COUNTRIES, st, lambda *_: None, NOW + timedelta(hours=1))
    dgac_survol.fetch({}, c)
    assert [n["country"] for n in c.news] == ["BH"] and c.news[0]["title"].startswith("Revised")
    st["transport"]["air_faa"] = {"f": {"id": "f", "ref": "FAA", "title": "Iraq: US flight prohibition", "isos": ["IQ"], "url": "u", "source": "FAA – KICZ / SFAR", "level": "prohibition"}}
    st["transport"]["air"] = {"e": {"id": "e", "ref": "CZIB-2027-01", "title": "x", "isos": ["IQ"], "url": "u", "source": "EASA – CZIB", "until": "2027-01-08"}}
    r = transport.attach({"IQ": {}, "FR": {}}, st)
    assert r["IQ"]["air"]["n"] == 3 and r["IQ"]["air"]["level"] == 5 and r["IQ"]["air"]["until"] == "2027-01-08" and "air" not in r["FR"]
    assert r["IQ"]["air"]["fr"] == ("France, ne pas entrer dans l'espace aérien (jusqu'au 13/01/2027) ; Europe (EASA), éviter tout ou partie de l'espace aérien "
                                    "(jusqu'au 08/01/2027) ; États-Unis, ne pas entrer dans l'espace aérien.")


# --- alertes officielles ------------------------------------------------------------------------------------------------------
def rss(rows):
    return ("<?xml version='1.0'?><rss><channel>" + "".join(
        f"<item><guid>{i}</guid><link>https://qna.org.qa/{i}</link><title>{t}</title><description>{v}, January 02 (QNA) - {d}</description><pubDate>{p}</pubDate></item>"
        for i, (p, t, v, d) in enumerate(rows)) + "</channel></rss>").encode()


JOUR = [("Sat, 2 Jan 2027 06:34:00 Z", "Ministry of Interior: Security Threat Level Elevated", "Doha", "remain in their homes"),
        ("Sat, 2 Jan 2027 07:02:48 Z", "Ministry of Interior Says Security Threat Eliminated", "Doha", "returned to normal"),
        ("Sat, 2 Jan 2027 11:50:18 Z", "Ministry of Interior: Security Threat Level Elevated", "Doha", "stay away from windows"),
        ("Sat, 2 Jan 2027 12:06:54 Z", "Ministry of Interior Says Security Threat Eliminated", "Doha", "returned to normal"),
        ("Sat, 2 Jan 2027 14:20:48 Z", "Ministry of Interior: US Embassy Building in Doha Targeted by Drone; No Injuries Reported", "Doha", "civil defence"),
        ("Sat, 2 Jan 2027 14:41:00 Z", "Kuwait: Three Killed by Falling Shrapnel Following Iranian Attacks", "Kuwait", "three killed"),
        ("Sat, 2 Jan 2027 15:04:00 Z", "Kuwaiti Army Announces Air Defenses Respond to Iranian Missile Attacks", "Kuwait", "currently responding"),
        ("Sat, 2 Jan 2027 14:48:00 Z", "Iraq Closes Airspace to All Flights for 24 Hours", "Baghdad", "precaution"),
        ("Sat, 2 Jan 2027 16:39:48 Z", "Qatar Condemns, in Strongest Terms, Targeting of US Embassies in Doha, Riyadh and Baghdad", "Doha", "condemned"),
        ("Sat, 2 Jan 2027 15:37:32 Z", "Prime Minister and Minister of Foreign Affairs, French Foreign Minister Hold Phone Call", "Doha", "call"),
        ("Fri, 1 Jan 2027 23:34:00 Z", "Eight Injured in Truck Explosion in New York City", "Washington", "truck"),
        ("Sat, 2 Jan 2027 00:35:00 Z", "Coalition Forces: Explosive-laden Boat Belonging to Houthi Group Destroyed in Southern Red Sea", "Riyadh", "boat"),
        ("Tue, 29 Dec 2026 10:00:00 Z", "Ministry of Interior: Security Threat Level Elevated", "Doha", "old")]


def test_alertes_du_golfe_tri_etat_et_fiches(monkeypatch):
    class R:
        content = rss(JOUR)
    monkeypatch.setattr(alertes_officielles.http, "get", lambda url, **k: R())
    st, log = {}, []
    c = Context(COUNTRIES, st, log.append, NOW)
    out = alertes_officielles.fetch(SRC["alertes_golfe"], c)
    got = sorted((e["country"], e["category"], e["severity"]) for e in out)
    # Qatar : une fiche d'alerte pour la journée (pas quatre) et l'ambassade touchée ; Koweït : trois morts, défense ; Irak : ciel fermé
    assert got == [("IQ", "infrastructure", 3), ("KW", "armed_conflict", 3), ("KW", "armed_conflict", 4), ("QA", "armed_conflict", 3), ("QA", "armed_conflict", 3)]
    etat = {a["iso"]: a for a in alertes_officielles.etat(st, None, NOW)}
    assert etat["QA"]["status"] == "levee" and etat["QA"]["lifted"].startswith("2027-01-02T12:06") and etat["QA"]["at"].startswith("2027-01-02T11:50")
    assert etat["KW"]["status"] == "active" and etat["IQ"]["air"]["status"] == "ferme" and "status" not in etat["IQ"]
    assert "en cours : KW" in log[-1]
    alertes_officielles.fetch(SRC["alertes_golfe"], c)              # relecture : rien ne se répète
    assert len(st["alertes_locales"]["QA"]["log"]) == 5
    assert alertes_officielles.etat(st, None, NOW + timedelta(hours=49)) == []


def test_nature_des_depeches():
    n = alertes_officielles.nature
    assert n("Bahrain's Ministry of Interior Warns of Danger, Calls on Citizens to Seek Shelter") == "alerte"
    assert n("Kuwait Reopens Airspace After Temporary Closure") == "ciel_ok"
    assert n("MOI: Drone Attack Targets Aba Saleel Logistics Facility, No Casualties") == "fait"
    assert n("Jordan Intercepts Seven Ballistic Missiles Launched from Iran") == "defense"
    assert n("42 Killed, 165 Injured in Strikes Across 10 Iraqi Provinces") == "fait"
    assert n("Qatar Airways: Emergency Response Drills at Hamad International Airport") is None
    assert n("QCAA: Air Navigation Operations in the State of Qatar Continue") is None
    assert n("Three Injured in Road Accident") is None


def test_ambassades_lues_en_priorite_pendant_une_crise():
    posts = SRC["us_embassy_alerts"]["posts"]
    assert {"BH", "KW", "QA", "OM", "AE", "CY", "CU"} <= set(posts)
    st = {"alertes_locales": {"QA": {"log": [{"at": "x"}]}, "ZZ": {"log": [1]}},
          "avis_journal": [{"iso": "JO", "dir": "up", "at": "2027-01-02T10:00:00+00:00"}, {"iso": "CU", "dir": "up", "at": "2026-12-01T10:00:00+00:00"},
                           {"iso": "TT", "dir": "down", "at": "2027-01-02T10:00:00+00:00"}]}
    a = embassy_alerts._rotation(SRC["us_embassy_alerts"], st, NOW)
    b = embassy_alerts._rotation(SRC["us_embassy_alerts"], st, NOW)
    assert [x[0] for x in a[:2]] == ["QA", "JO"] == [x[0] for x in b[:2]] and a[2:] != b[2:] and len(a) <= 17
