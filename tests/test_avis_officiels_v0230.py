"""v0.230 : avis officiels mal lus lors des frappes du 2 janvier 2027 (Bahreïn, Qatar, Israël, bulletin EASA régional)."""
from datetime import datetime, timezone

import pytest

from veille.connectors import Context, de_advisories as DE, easa_czib as E, fr_advisories as FR

NOW = datetime(2027, 1, 2, 12, tzinfo=timezone.utc)
ME = {"Nid": "144757", "name": "Airspace of the Middle East", "status": "Active", "issued_date": "2027-01-02T00:00:00+0200", "valid_until_date": "04/01/2027",
      "country": "Bahrain, Iran, Iraq, Israel, Jordan, Kuwait, Lebanon, Oman, Qatar, United Arab Emirates, Saudi Arabia, Syria"}


def test_bulletin_easa_de_douze_pays(countries):
    ctx = Context(countries, {}, print, NOW)
    r = E.parse({"conflict_zones": [ME]}, ctx)
    assert len(r) == 1 and set(r[0]["isos"]) == {"BH", "IR", "IQ", "IL", "JO", "KW", "LB", "OM", "QA", "AE", "SA", "SY"}
    assert r[0]["until"] == "2027-01-04"


def test_bulletin_sans_pays_signale(countries):
    data = {"conflict_zones": [{**ME, "country": "Atlantis", "name": "Airspace of Atlantis"}]}
    assert E.perdus(data, E.parse(data, Context(countries, {}, print, NOW))) == ["Airspace of Atlantis (Atlantis)"]


@pytest.mark.parametrize("phrase,pays,niveau", [
    ("Il est déconseillé aux ressortissants français, sauf pour des raisons impératives, de se rendre à Bahreïn.", "Bahreïn", 3),
    ("Compte tenu de la situation régionale, les voyages vers Bahreïn sont déconseillés, sauf pour des raisons impératives.", "Bahreïn", 3),
    ("Il est déconseillé aux ressortissants français, sauf pour des raisons impératives, de se rendre au Koweït.", "Koweït", 3),
    ("Les ressortissants français présents au Qatar sont appelés à faire preuve de la plus grande vigilance.", "Qatar", 2),
    ("L’intégralité du pays est en zone de vigilance renforcée, à l'exception des régions de Salalah, de Douqm et de Moussandam, où les déplacements sont déconseillés, sauf raison impérative.", "Oman", 2),
    ("La plus grande vigilance est recommandée : les coordonnées bancaires ne doivent jamais être transmises lors d’un appel.", "Koweït", None),
    ("Le territoire allemand est placé en vigilance normale.", "Allemagne", None),
    ("Il est déconseillé sauf raison impérative de se rendre dans la zone frontalière avec le Libéria, la situation y demeurant instable.", "Sierra Leone", None),
    ("Les déplacements dans la ville de Cabinda et dans sa province sont déconseillés sauf raison impérative.", "Angola", None)])
def test_meae_niveau_du_pays_entier(phrase, pays, niveau):
    assert FR.pays_entier([phrase], pays) == niveau


def test_meae_bahrein_de_bout_en_bout(countries, monkeypatch):
    page = ("<html>Sécurité<p>Il est déconseillé aux ressortissants français, sauf pour des raisons impératives, de se rendre à Bahreïn.</p>"
            "<p>Dernière actualisation le 17/07/2026</p></html>")
    vert = "<html>Sécurité<p>Le territoire est placé en vigilance normale pour tous les voyageurs français.</p></html>"

    class R:
        status_code = 200

        def __init__(self, t):
            self.text = t
    monkeypatch.setattr(FR.http, "get", lambda url, **k: R(page if "bahrein" in url else vert))
    out = FR.fetch({"pages_per_run": 400, "pause_s": 0}, Context(countries, {}, lambda *_: None, NOW))
    assert (out["BH"]["level"], out["BH"]["base"], out["BH"]["label"]) == (3, 3, "Déconseillé sauf raison impérative")
    assert out["DE"]["level"] == 1


@pytest.mark.parametrize("phrase,pays,attendu", [   # phrases du 02/01/2027
    ("Von Reisen nach Katar wird abgeraten.", "Katar", "pays"), ("Von Reisen nach Bahrain wird dringend abgeraten.", "Bahrain", "pays"),
    ("Von nicht notwendigen Reisen in die Vereinigten Arabischen Emirate wird abgeraten.", "Vereinigte Arabische Emirate", "pays"),
    ("Von nicht notwendigen Reisen in andere Landesteile Jordaniens wird abgeraten.", "Jordanien", "pays"),
    ("Von Reisen in andere Landesteile Israels sowie nach Ost-Jerusalem wird abgeraten.", "Israel", "pays"),
    ("Von Reisen in alle anderen Gebiete Eritreas wird abgeraten.", "Eritrea", "pays"),
    ("Von Reisen in die Exklave Musandam an der Straße von Hormuz und in die unmittelbare Grenzregion zu Jemen wird abgeraten.", "Oman", "zones"),
    ("Vom Fahrradfahren auf öffentlichen Straßen wird abgeraten.", "Bahrain", None),
    ("Generell wird von Langstreckenfahrten/Überlandreisen in Nigeria abgeraten.", "Nigeria", None),
    ("Vor Reisen nach Irak wird gewarnt.", "Irak", None)])
def test_allemagne_voyages_deconseilles(phrase, pays, attendu):
    assert DE.deconseille(DE.texte(f"<h2>Aktuelles</h2><p>{phrase}</p>"), pays) == attendu


def test_allemagne_texte_lu_une_fois_puis_a_chaque_modification(countries, monkeypatch):
    liste = {"response": {"contentList": ["1", "2"], "1": {"countryCode": "QA", "countryName": "Katar", "title": "Katar: x", "lastModified": 1793282750},
                          "2": {"countryCode": "IQ", "countryName": "Irak", "title": "Irak: x", "lastModified": 1793282750, "warning": True}}}
    appels = []

    def get(url, **k):
        appels.append(url)
        return {"response": {"1": {"content": "<p>Von Reisen nach Katar wird abgeraten.</p>"}}} if url.endswith("/1") else liste
    monkeypatch.setattr(DE.http, "get_json", get)
    ctx = Context(countries, {}, lambda *_: None, NOW)
    out = DE.fetch({}, ctx)
    assert (out["QA"]["level"], out["QA"]["base"]) == (3, 3) and out["IQ"]["level"] == 4
    DE.fetch({}, ctx)
    assert sum(u.endswith("/1") for u in appels) == 1
    liste["response"]["1"]["lastModified"] += 1
    DE.fetch({}, ctx)
    assert sum(u.endswith("/1") for u in appels) == 2
