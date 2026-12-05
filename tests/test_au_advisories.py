"""Smartraveller (Australie, DFAT) : lecture tolérante de l'export destinations-export (v0.40).

Le format exact de l'export n'étant pas documenté, les réponses simulées couvrent les formes plausibles : liste JSON à
plat, objets imbriqués (« country »: {"name", "alpha2"}), enveloppe {"data": […]} et XML de vues Drupal."""
from datetime import datetime, timezone

import pytest

from veille.connectors import REGISTRY, Context, au_advisories

NOW = datetime(2026, 12, 4, tzinfo=timezone.utc)


def _ctx(countries):
    return Context(countries, {}, print, NOW)


class _Resp:
    def __init__(self, content):
        self.content = content


def test_enregistre_dans_le_registre():
    assert REGISTRY["au_advisories"] is au_advisories


def test_phrase_officielle_premiere_citee_et_plus_severe():
    text = "Exercise a high degree of caution in Thailand overall. Do not travel to Narathiwat, Pattani and Yala."
    assert au_advisories.level_of_text(text, first=True) == 2
    assert au_advisories.level_of_text(text) == 4
    assert au_advisories.level_of_text("Reconsider your need to travel to Papua New Guinea overall") == 3
    assert au_advisories.level_of_text("Nothing here") is None


def test_liste_json_a_plat_avec_zones(countries):
    sample = b"""[
      {"title": "Thailand", "advice": "Exercise a high degree of caution",
       "regional_advice": "Do not travel to Narathiwat, Pattani, Yala and Songkhla",
       "url": "/destinations/asia/thailand", "updated": "2026-11-28T03:00:00Z",
       "latest_update": "We continue to advise: Do not travel to Myanmar border areas."},
      {"title": "Papua New Guinea", "advice": "Reconsider your need to travel",
       "url": "https://www.smartraveller.gov.au/destinations/pacific/papua-new-guinea"},
      {"title": "New Zealand", "advice": "Exercise normal safety precautions"},
      {"title": "Atlantis", "advice": "Do not travel"}
    ]"""
    out = au_advisories.parse(sample, _ctx(countries))
    th = out["TH"]
    assert (th["level"], th["base"], th["max"], th["parts"], th["scale"]) == (2, 2, 4, True, 4)
    assert th["url"] == "https://www.smartraveller.gov.au/destinations/asia/thailand"
    assert th["updated"] == "2026-11-28T03:00:00Z"
    assert th["label"].startswith("Exercise a high degree of caution")
    assert out["PG"]["level"] == 3 and out["PG"]["parts"] is False
    assert out["NZ"]["level"] == 1
    assert len(out) == 3                                    # destination inconnue ignorée


def test_texte_libre_ne_change_pas_le_niveau(countries):
    """La rubrique « dernière mise à jour » cite parfois un autre niveau ou un pays voisin : ignorée."""
    sample = b'[{"title": "Fiji", "advice": "Exercise a high degree of caution", ' \
             b'"latestUpdate": "Do not travel to Gaza. We have reviewed our advice for Fiji."}]'
    out = au_advisories.parse(sample, _ctx(countries))
    assert (out["FJ"]["level"], out["FJ"]["max"], out["FJ"]["parts"]) == (2, 2, False)


def test_objets_imbriques_code_iso_et_niveau_numerique(countries):
    sample = b"""{"data": [
      {"country": {"name": "Solomon Islands", "alpha2": "SB"}, "level": 2,
       "published": "2026-11-30T00:00:00Z", "pageUrl": "https://www.smartraveller.gov.au/destinations/pacific/solomon-islands"},
      {"country": {"name": "Haiti", "alpha2": "HT"}, "level": "Level 4"},
      {"country": {"name": "Spain", "alpha2": "ES"}, "level": 7}
    ]}"""
    out = au_advisories.parse(sample, _ctx(countries))
    assert out["SB"]["level"] == 2 and out["SB"]["updated"] == "2026-11-30T00:00:00Z"
    assert out["HT"]["level"] == 4
    assert "ES" not in out                                  # niveau hors échelle ignoré


def test_alias_et_titre_avec_suffixe(countries):
    sample = b'[{"title": "Timor-Leste travel advice", "advice": "Exercise a high degree of caution"},' \
             b' {"name": "Laos", "overall_advice_level": "Exercise a high degree of caution"},' \
             b' {"name": "Pacific islands", "advice": "Exercise normal safety precautions"}]'
    out = au_advisories.parse(sample, _ctx(countries))
    assert out["TL"]["level"] == 2 and out["LA"]["level"] == 2
    assert len(out) == 2                                    # regroupement régional sans pays : ignoré


def test_export_xml(countries):
    sample = b"""<?xml version="1.0" encoding="utf-8"?>
    <response><item><title>Vanuatu</title><advice_level>Exercise a high degree of caution</advice_level>
      <path>/destinations/pacific/vanuatu</path></item>
    <item><title>Sudan</title><advice_level>Do not travel</advice_level></item></response>"""
    out = au_advisories.parse(sample, _ctx(countries))
    assert out["VU"]["level"] == 2 and out["VU"]["url"].endswith("/destinations/pacific/vanuatu")
    assert out["SD"]["level"] == 4


def test_fetch_sans_avis_reconnu_leve_une_erreur(monkeypatch, countries):
    monkeypatch.setattr(au_advisories.http, "get", lambda *a, **k: _Resp(b"<html><body>Maintenance</body></html>"))
    with pytest.raises(ValueError, match="aucun avis reconnu"):
        au_advisories.fetch({}, _ctx(countries))


def test_fetch_sans_adresse_web_dans_l_agent(monkeypatch, countries):
    """Le serveur retient les requêtes dont l'User-Agent contient une adresse web ou e-mail."""
    seen = {}

    def fake_get(url, **k):
        seen["url"] = url
        return _Resp(b'[{"title": "Tonga", "advice": "Exercise normal safety precautions"}]')
    monkeypatch.setattr(au_advisories.http, "get", fake_get)
    out = au_advisories.fetch({}, _ctx(countries))
    assert seen["url"] == au_advisories.URL and out["TO"]["level"] == 1
    ua = au_advisories.http.USER_AGENT
    assert "http" not in ua and "@" not in ua and "www." not in ua
