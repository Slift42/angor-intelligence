"""Séance autonome du 8 décembre 2026 (v0.60) : chaîne PANNE_ELECTRIQUE (famille infrastructures, échelle du pays),
variables de pannes de courant (Cloudflare Radar et presse, 20 langues), vérification « catégorie ET mot »
(`mots_requis`) et mots de délestage hors d'Europe dans le tri de la presse."""
import json
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import chains, chains_securite, foresight_verif as fv, press

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
CHAIN = ROOT / "config" / "foresight" / "chains" / "securite" / "panne_electrique.json"


def spec():
    return fv._spec(json.loads(CHAIN.read_text(encoding="utf-8")))


def ev(days_ago, country="ZA", title="Load shedding returns as Eskom units fail", cat="infrastructure", source="News24",
       tags=None, eid=None):
    return {"id": eid or f"p-{country}-{days_ago}-{title[:8]}", "category": cat, "lat": -26.2, "lon": 28.04,
            "country": country, "date": (NOW - timedelta(days=days_ago, hours=1)).isoformat(), "source": source,
            "sources": [{"name": source}], "title": title, "summary": "", "precision": "city", "tags": tags or []}


def radar(days_ago, country="ZA", nationwide=False):
    tags = ["internet", "outage", "power"] + (["nationwide"] if nationwide else [])
    return ev(days_ago, country, f"Internet disruption in {country}: power outage", source="Cloudflare Radar", tags=tags,
              eid=f"cf-{country}-{days_ago}")


# ------------------------------------------------------------------ configuration
def test_configuration_chaine_pannes():
    c = json.loads(CHAIN.read_text(encoding="utf-8"))
    assert chains.validate([c]) == [] and c["famille"] == "infrastructures" and c["pays"] == "MONDE"
    assert chains.needed_vars([c]) <= set(chains.VARIABLES) and set(chains_securite.VARIABLES) == set(chains.SECURITY)
    v = c["verification"]
    assert v["categories"] == ["infrastructure"] and v["mots_requis"] is True and v["echelle"] == "pays"
    # les mots de vérification sont ceux qui alimentent les variables : une même définition de la panne de courant
    assert v["mots"] == chains_securite.POWER_WORDS and v["mots_exclus"] == chains_securite.POWER_EXCLUDE
    assert len(v["mots"]) >= 50 and len(set(v["mots"])) == len(v["mots"])


def test_famille_sur_la_page_et_traduite():
    js = (ROOT / "docs" / "risques.js").read_text(encoding="utf-8")
    assert "['infrastructures', 'Infrastructures (électricité, câbles)']" in js
    assert "Infrastructures (électricité, câbles)" in json.loads((ROOT / "tools" / "i18n_en.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ variables
def test_variables_pannes_par_pays():
    pts = [{"id": "za", "pays": "ZA", "lat": -25.75, "lon": 28.19}, {"id": "cu", "pays": "CU", "lat": 23.13, "lon": -82.38},
           {"id": "fr", "pays": "FR", "lat": 48.85, "lon": 2.35}]
    events = [ev(1), ev(1, title="Power cut in Soweto"), radar(1), ev(2), ev(5, title="Eskom: Stage 4 loadshedding"),
              ev(20), ev(25, title="Rolling blackouts hit Pretoria")]                    # ZA : 3 jours sur 7, 5 sur 30
    events += [radar(3, "CU", nationwide=True)]                                           # Cuba : panne nationale
    events += [ev(1, "FR", "Itinéraire de délestage après l'effondrement d'un pont"),     # pas une panne de courant
               ev(1, "FR", "Train derails near Lyon"), ev(1, "FR", "Media blackout on talks"),
               ev(2, "FR", "Grève : coupures de courant revendiquées", cat="unrest"),      # catégorie hors infrastructure
               ev(40, "FR", "Blackout in Paris")]                                         # trop ancien
    v = {k: x["vars"] for k, x in chains_securite.series(pts, events, [], {}, {}, NOW).items()}
    assert (v["za"]["panne_elec_7j"][0], v["za"]["panne_elec_30j"][0], v["za"]["panne_elec_nationale_7j"][0]) == (3, 5, 0)
    assert (v["cu"]["panne_elec_7j"][0], v["cu"]["panne_elec_30j"][0], v["cu"]["panne_elec_nationale_7j"][0]) == (1, 1, 1)
    assert (v["fr"]["panne_elec_7j"][0], v["fr"]["panne_elec_30j"][0], v["fr"]["panne_elec_nationale_7j"][0]) == (0, 0, 0)


def test_panne_nationale_par_la_presse():
    pts = [{"id": "ec", "pays": "EC", "lat": -0.18, "lon": -78.47}]
    ser = chains_securite.series(pts, [ev(2, "EC", "Apagón nacional deja sin luz a todo Ecuador")], [], {}, {}, NOW)
    assert ser["ec"]["vars"]["panne_elec_nationale_7j"][0] == 1 and ser["ec"]["vars"]["panne_elec_7j"][0] == 1


# ------------------------------------------------------------------ vérification
@pytest.mark.parametrize("title", ["Load shedding: Eskom moves to Stage 6", "Nigeria national grid collapse plunges Lagos into darkness",
                                   "Massive blackout leaves Havana without power", "Cortes de luz de 14 horas en Quito",
                                   "Apagão atinge 25 estados do Brasil", "Le délestage électrique reprend à Dakar",
                                   "Coupures de courant à Kinshasa", "انقطاع التيار الكهربائي في بيروت",
                                   "کراچی میں لوڈشیڈنگ کا دورانیہ بڑھ گیا", "दिल्ली में बिजली गुल", "ঢাকায় লোডশেডিং",
                                   "台湾大停电", "Mất điện diện rộng tại Hà Nội", "Pemadaman listrik di Jakarta",
                                   "Kukatika kwa umeme Nairobi", "Brownout sa Luzon, walang kuryente", "Отключение электроэнергии в Киеве",
                                   "İstanbul'da elektrik kesintisi", "Stromausfall in Berlin"])
def test_pannes_multilingues_confirment(title):
    assert fv._matches({"cat": "infrastructure", "txt": fv._norm(title), "source": "Presse"}, spec())


@pytest.mark.parametrize("title,cat", [("Train derails near Durban", "infrastructure"),
                                       ("Bridge collapse in Lagos", "infrastructure"),
                                       ("Itinéraire de délestage mis en place après l'effondrement", "infrastructure"),
                                       ("Media blackout imposed on election talks", "infrastructure"),
                                       ("Internet blackout ordered in Iran", "infrastructure"),
                                       ("Load shedding protests turn violent in Soweto", "unrest"),   # catégorie requise
                                       ("Blackout Friday deals", "other")])
def test_faux_positifs_pannes_ecartes(title, cat):
    assert not fv._matches({"cat": cat, "txt": fv._norm(title), "source": "Presse"}, spec())


def test_mots_requis_ne_change_pas_les_autres_chaines():
    sp = {"categories": ["cyber"], "mots": ["ransomware"]}
    assert fv._matches({"cat": "cyber", "txt": "incident", "source": "x"}, sp)                    # catégorie seule
    assert fv._matches({"cat": "other", "txt": "ransomware hits", "source": "x"}, sp)             # mot seul
    assert not fv._matches({"cat": "cyber", "txt": "incident", "source": "x"}, {**sp, "mots_requis": True})


# ------------------------------------------------------------------ tri de la presse
@pytest.mark.parametrize("title", ["Load shedding returns to Johannesburg", "Brownout hits Luzon grid", "Cortes de luz en Ecuador",
                                   "Le délestage électrique reprend à Dakar", "Power cut in Lagos", "Nigeria national grid collapse",
                                   "Karachi: لوڈشیڈنگ کا دورانیہ", "Falta de energia em Manaus", "Listrik padam di Medan"])
def test_presse_classe_les_pannes_en_infrastructure(title):
    assert press.classify(title)[0] == "infrastructure"


def test_itineraire_de_delestage_n_est_pas_une_panne():
    assert press.classify("Itinéraire de délestage mis en place à Lyon")[0] is None


# ------------------------------------------------------------------ de bout en bout
def test_chaine_pannes_de_bout_en_bout_et_verification():
    if not shutil.which("node"):
        pytest.skip("node absent")
    events = [ev(d, eid=f"za{d}") for d in (1, 2, 4)] + [ev(d, eid=f"zb{d}") for d in (12, 20)]
    events += [radar(2, "CU", nationwide=True)]
    res, _ = chains_securite.run(events, [], {}, print, now=NOW, context={})
    r = next(x for x in res if x["code"] == "PANNE_ELECTRIQUE")
    assert r["famille"] == "infrastructures" and r["level"] == "alerte"
    by = {p["nom"]: p for p in r["points"]}
    assert by["Pretoria"]["level"] == "alerte" and by["La Havane" if "La Havane" in by else "Havana"]["level"] == "prealerte"
    # une seule panne isolée (pas de répétition, pas de panne nationale) → rien
    res2, _ = chains_securite.run([ev(1, "KE", eid="ke")], [], {}, print, now=NOW, context={})
    assert all(p["pays"] != "KE" for p in next(x for x in res2 if x["code"] == "PANNE_ELECTRIQUE")["points"])
    # vérification à l'échelle du pays : une nouvelle coupure en Afrique du Sud confirme, un déraillement non
    sp = json.loads(CHAIN.read_text(encoding="utf-8"))
    led = {}
    fv.record(led, [{**r, "points": [{**by["Pretoria"], "pays": "ZA"}]}], NOW - timedelta(days=10))
    led["predictions"][0].update(debut=(NOW - timedelta(days=10)).timestamp(), fin=(NOW - timedelta(days=9)).timestamp())
    fv.verify(led, {"PANNE_ELECTRIQUE": sp}, fv.observed([ev(8, title="Train derails in Durban", eid="d")]), NOW)
    assert led["predictions"][0]["issue"] != "confirmee"
    led["predictions"][0]["issue"] = None
    fv.verify(led, {"PANNE_ELECTRIQUE": sp}, fv.observed([ev(8, title="Eskom announces Stage 2 load shedding", eid="l")]), NOW)
    assert led["predictions"][0]["issue"] == "confirmee"
