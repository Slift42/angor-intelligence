"""v0.106 : langue des preuves des prévisions confirmées (mesure de l'apport des mots non anglais / non français)."""
from datetime import datetime, timezone

from veille import fiabilite
from veille import foresight_verif as fv

NOW = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)


def test_preuve_par_categorie_ou_par_mot():
    sp = {"categories": ["unrest"], "mots": ["huelga"]}
    assert fv._how({"cat": "unrest"}, sp) == "categorie"
    assert fv._how({"cat": "other"}, sp) == "mot"
    assert fv._how({"cat": "unrest"}, {**sp, "mots_requis": True}) == "mot"
    assert fv._how({"cat": "unrest", "routine": True}, sp) == "mot"


def test_observed_garde_la_langue():
    inc = fv.observed([{"id": "a", "category": "unrest", "date": "2026-12-16T10:00:00Z", "lat": 1, "lon": 2,
                        "country": "ES", "title": "Huelga general", "source": "Press", "lang": "es"}])
    assert inc[0]["lang"] == "es"


def test_languages_compte_les_preuves_recentes():
    ts = NOW.timestamp()
    ledger = {"predictions": [
        {"issue": "confirmee", "verifie": ts - 3600, "preuves": [{"lang": "es", "par": "mot"}, {"lang": "en", "par": "categorie"}]},
        {"issue": "confirmee", "verifie": ts - 7200, "preuves": [{"lang": "es", "par": "categorie"}, {"titre": "ancienne preuve"}]},
        {"issue": "confirmee", "verifie": ts - 30 * 86400, "preuves": [{"lang": "de", "par": "mot"}]},    # trop ancienne
        {"issue": "confirmee", "humain": True, "verifie": ts, "preuves": [{"lang": "ar", "par": "mot"}]},  # verdict humain
        {"issue": "non_confirmee", "verifie": ts, "preuves": []}]}
    g = fv.languages(ledger, NOW)
    assert g["confirmees"] == 2 and g["preuves"] == 3
    assert g["langues"][0] == {"lang": "es", "preuves": 2, "par_mot": 1}
    assert {"lang": "en", "preuves": 1, "par_mot": 0} in g["langues"]
    assert fiabilite.payload({"langues": g}, {}, [], NOW)["langues"]["preuves"] == 3
