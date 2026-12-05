"""Piraterie en Asie (ReCAAP ISC), épidémies dans les Amériques (OPS / PAHO) et en Afrique (Africa CDC), v0.40."""
import json
from datetime import datetime, timezone
from urllib.parse import quote

from veille import transport
from veille.connectors import REGISTRY, Context, official_rss, paho_alerts, recaap_alerts
from veille.geo import Countries

NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
COUNTRIES = Countries()

FILES = "/resources/ck/files/"
RECAAP_ITEMS = [   # (dossier, nom du PDF, texte du lien)
    ("alerts/2026/", "ReCAAP ISC IA 02-2026 Sea Robbery Incidents in Straits of Malacca  Singapore_10 Nov 26.pdf",
     "ReCAAP ISC IA 02-2026 Sea Robbery Incidents in Straits of Malacca &amp; Singapore_10 Nov 26"),
    ("others/", "ReCAAP ISC Advisory (1 Oct 2026)- Abduction of Crew from Ships in Sulu-Celebes Seas.pdf",
     "ReCAAP ISC Advisory (1 Oct 2026)- Abduction of Crew from Ships in Sulu-Celebes Seas"),
    ("alerts/2026/", "ReCAAP ISC IA 01-2026 Sea Robbery Incidents in Straits of Malacca & Singapore (19 March 2026).pdf",
     "ReCAAP ISC IA 01-2026 Sea Robbery Incidents in Straits of Malacca &amp; Singapore (19 March 2026)"),
    ("alerts/2025/", "ReCAAP ISC IA 06-2025 Sea Robbery -2 Jul.pdf", "ReCAAP ISC IA 06-2025 Sea Robbery -2 Jul"),
    ("reports/weekly/2026/", "Weekly Report.pdf", "Weekly Report (24-30 Nov 2026)"),
]
RECAAP = "<ul>" + "".join(f'<li><a href="{FILES}{d}{quote(f)}">\n{t}</a></li>' for d, f, t in RECAAP_ITEMS) + "</ul>"

PAHO_ITEMS = [
    ("epidemiological-update-arenavirus-hemorrhagic-fevers-americas-region-4-december-2026",
     "Epidemiological Update: Arenavirus Hemorrhagic Fevers in the Americas Region - 4 December 2026"),
    ("epidemiological-alert-oropouche-cuba-peru-28-november-2026",
     "Epidemiological Alert - Oropouche in Cuba and Peru - 28 November 2026"),
    ("epiemiological-alert-epidemiological-alert-avian-influenza-ah5n1-americas-region-24",
     "Epiemiological Alert - Avian Influenza A(H5N1) in the Americas Region - 24 November 2026"),
    ("epidemiological-alert-measles-americas-region-7-august-2026",
     "Epidemiological Alert Measles in the Americas Region - 7 August 2026"),
]
PAHO = "".join(f'<div class="views-row"><a href="/en/documents/{h}">\n{t}</a></div>' for h, t in PAHO_ITEMS) + \
    '<div><a href="/en/news/some-news">PAHO news</a></div>'

AFRICA_CDC = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>News Archive - Africa CDC</title>
<item><title>Ethiopia Declares Marburg Virus Disease Outbreak</title><link>https://africacdc.org/news-item/ethiopia-marburg/</link>
<pubDate>Wed, 02 Dec 2026 10:00:00 +0000</pubDate><description>Africa CDC supports the response.</description><guid>a1</guid></item>
<item><title>Africa CDC Welcomes Qatar's Decision to Lift Ebola-Related Travel and Visa Restrictions on Uganda</title>
<link>https://africacdc.org/news-item/qatar-uganda/</link><pubDate>Thu, 26 Nov 2026 06:16:57 +0000</pubDate><guid>a2</guid></item>
<item><title>CPHIA 2026 Closes in Addis Ababa</title><link>https://africacdc.org/news-item/cphia/</link>
<pubDate>Fri, 27 Nov 2026 14:21:04 +0000</pubDate><guid>a3</guid></item>
<item><title>Cholera cases rise in the Democratic Republic of the Congo</title><link>https://africacdc.org/news-item/cholera-drc/</link>
<pubDate>Tue, 01 Dec 2026 09:00:00 +0000</pubDate><guid>a4</guid></item>
</channel></rss>"""


def ctx(state=None):
    return Context(COUNTRIES, state if state is not None else {}, lambda *_: None, NOW)


def sources():
    return {s["id"]: s for s in json.load(open("config/sources.json", encoding="utf-8"))["sources"]}


def test_sources_declarees():
    src = sources()
    assert REGISTRY["recaap_alerts"] is recaap_alerts and REGISTRY["paho_alerts"] is paho_alerts
    for k in ("recaap_alerts", "paho_alerts", "africa_cdc"):
        assert src[k]["enabled"] and src[k]["license"]
    assert src["africa_cdc"]["type"] == "official_rss" and src["africa_cdc"]["country_anywhere"]


def test_recaap_alertes_en_vigueur_et_pays():
    recs = recaap_alerts.parse(RECAAP, NOW, 90)
    by = {r["ref"] + "|" + r["title"][:20]: r for r in recs}
    assert len(recs) == 2                                   # mars 2026 et juillet 2025 : plus de 90 jours ; rapport écarté
    mal = [r for r in recs if r["ref"] == "ReCAAP IA 02-2026"][0]
    assert {"SG", "MY", "ID"} <= set(mal["isos"]) and mal["effective"].startswith("2026-11-10")
    assert mal["until"] == "2027-02-08" and mal["url"].startswith("https://www.recaap.org/resources/ck/files/alerts/2026/")
    sulu = [r for r in recs if "Sulu" in r["title"]][0]
    assert "PH" in sulu["isos"] and sulu["effective"].startswith("2026-10-01") and by
    assert recaap_alerts.date_of("IA 06-2025 Sea Robbery -2 Jul", "/files/alerts/2025/x.pdf").date().isoformat() == "2025-07-02"


def test_recaap_et_marad_coexistent_dans_la_fiche_pays():
    state = {}
    c = ctx(state)
    transport.replace(c, "sea", recaap_alerts.parse(RECAAP, NOW), recaap_alerts.SOURCE, lambda r: "crime", key="sea_recaap")
    transport.replace(c, "sea", [{"id": "m1", "ref": "MSCI 2026-013", "title": "Red Sea", "isos": ["YE"], "url": "u",
                                  "updated": "2026-12-01T12:00:00+00:00"}], "MARAD – MSCI", lambda r: "armed_conflict")
    flags = transport.flags(state)
    assert flags["SG"]["avis_maritime"] == 1 and flags["YE"]["avis_maritime"] == 1 and flags["MY"]["czib_actif"] == 0
    # la MARAD ne remplace pas les alertes du ReCAAP (sections distinctes)
    transport.replace(c, "sea", [], "MARAD – MSCI", lambda r: "x")
    assert transport.flags(state)["SG"]["avis_maritime"] == 1 and "YE" not in transport.flags(state)
    assert not [n for n in c.news if n["source"] == "ReCAAP ISC"]   # alertes de plus de 7 jours : pas d'annonce
    fresh = [dict(recaap_alerts.parse(RECAAP, NOW)[0], id="new", updated="2026-12-04T12:00:00+00:00")]
    transport.replace(c, "sea", fresh, recaap_alerts.SOURCE, lambda r: "crime", key="sea_recaap")
    rec = [n for n in c.news if n["source"] == "ReCAAP ISC"]
    assert len(rec) == 1 and rec[0]["category"] == "crime" and rec[0]["country"] in ("ID", "MY", "SG")


def test_paho_pays_nommes_et_alertes_regionales():
    events, news = paho_alerts.parse(PAHO, ctx(), 30)
    isos = sorted(e["country"] for e in events)
    assert isos == ["CU", "PE"] and all(e["category"] == "health" and e["precision"] == "country" for e in events)
    assert all(e["severity"] == 3 for e in events)                            # « Alert » : gravité 3
    titles = [n["title"] for n in news]
    assert any("Arenavirus" in t for t in titles) and any("H5N1" in t for t in titles)
    assert not any("Measles" in t for t in titles)                            # août : trop ancien
    assert [n for n in news if "Arenavirus" in n["title"]][0]["severity"] == 2  # « Update » : gravité 2
    assert paho_alerts.countries_in("Yellow fever in Papua New Guinea", COUNTRIES)[0]["iso2"] == "PG"
    assert paho_alerts.countries_in("Mpox in the Americas Region", COUNTRIES) == []


class Resp:
    def __init__(self, content):
        self.content = content


def test_africa_cdc_epidemies_avec_pays_seulement():
    cfg = sources()["africa_cdc"]
    c = ctx()
    c.prefetch = {cfg["url"]: Resp(AFRICA_CDC)}
    events = official_rss.fetch(cfg, c)
    by = {e["country"]: e for e in events}
    assert set(by) == {"ET", "CD"}                    # levée de restrictions et conférence écartées
    assert by["ET"]["severity"] == 3 and by["ET"]["category"] == "health" and by["CD"]["precision"] == "country"
