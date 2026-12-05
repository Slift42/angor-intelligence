"""Avis officiels sur les espaces aériens (EASA CZIB) et les routes maritimes (MARAD MSCI), v0.39."""
import json
from datetime import datetime, timezone

from veille import chains, chains_securite, transport
from veille.connectors import REGISTRY, Context, easa_czib, marad_msci
from veille.geo import Countries

NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
COUNTRIES = Countries()

EASA = {"conflict_zones": [
    {"Nid": "144230", "issued_date": "2026-09-30T00:00:00+0300", "valid_until_date": "16\\/11\\/2026",
     "name": "Airspace of Saudi Arabia", "status": "Active", "country": "Saudi Arabia", "coordinates": "",
     "updated": '<time datetime="2026-12-03T09:00:00+03:00">2026-12-03T09:00:00+0300</time>\n'},
    {"Nid": "143899", "issued_date": "2026-07-14T00:00:00+0300", "valid_until_date": "16/11/2026",
     "name": "Airspace of the Persian Gulf and Gulf of Oman", "status": "Active",
     "country": "Persian Gulf and Gulf of Oman", "updated": '<time datetime="2026-08-31T14:30:46+03:00">x</time>'},
    {"Nid": "20001", "issued_date": "2025-01-09T00:00:00+0300", "valid_until_date": "31/01/2027",
     "name": "Airspace of the Russian Federation", "status": "Active", "country": "Russian Federation",
     "updated": '<time datetime="2026-10-01T10:00:00+03:00">x</time>'},
    {"Nid": "9999", "issued_date": "2019-01-01T00:00:00+0300", "valid_until_date": "01/01/2020",
     "name": "Airspace of Egypt", "status": "Withdrawn", "country": "Egypt", "updated": ""},
]}
FEED = """<?xml version="1.0"?><rss version="2.0"><channel><title>Conflict Zones Advisories</title>
<item><title>Airspace of Saudi Arabia</title><link>https://www.easa.europa.eu/domains/air-operations/czibs/czib-2026-09-r1</link>
<guid isPermaLink="false">144230 on Wed, 30 Sep 2026 00:00:00 +0300</guid></item></channel></rss>"""

MARAD = """<h2>Active Advisories</h2><table><thead><tr><th>Title</th><th>Status</th><th>Effective</th><th>Expire</th></tr></thead>
<tbody>
<tr><td><a href="/msci/2026-015-global-us-maritime-advisory">2026-015-Global-U.S. Maritime Advisory Updates</a></td>
<td>Active</td><td>10/21/2026</td><td>04/19/2027</td></tr>
<tr><td><a href="/msci/2026-013-red-sea">2026-013-Red Sea, Bab el Mandeb Strait, Gulf of Aden, Arabian Sea, and Somali Basin-Houthi
Attacks on Commercial Vessels</a></td><td>Active</td><td>12/01/2026</td><td>03/22/2027</td></tr>
<tr><td><a href="https://www.maritime.dot.gov/msci/2026-009-gulf-guinea">2026-009-Gulf of Guinea-Piracy/Armed Robbery/
Kidnapping for Ransom</a></td>
<td>Active</td><td>06/24/2026</td><td>12/21/2026</td></tr>
</tbody></table>
<h2>Cancelled Advisories</h2><table><tr><td><a href="/msci/2025-001-black-sea">2025-001-Black Sea-Military Combat Operations</a></td>
<td>Cancelled</td><td>01/01/2025</td><td>06/30/2025</td></tr></table>"""


def ctx(state=None):
    return Context(COUNTRIES, state if state is not None else {}, lambda *_: None, NOW)


def test_connecteurs_enregistres_et_declares():
    assert REGISTRY["easa_czib"] is easa_czib and REGISTRY["marad_msci"] is marad_msci
    src = {s["id"]: s for s in json.load(open("config/sources.json", encoding="utf-8"))["sources"]}
    assert src["easa_czib"]["enabled"] and src["easa_czib"]["license"]
    # MARAD : robots.txt refusé au robot (403) lors de la première collecte en ligne → désactivée, motif écrit
    assert not src["marad_msci"]["enabled"] and "robots" in src["marad_msci"]["_disabled"]
    assert "?" not in easa_czib.URL and "?" not in easa_czib.FEED   # robots.txt de l'EASA : pas de « ? »


def test_easa_bulletins_en_vigueur_pays_et_liens():
    c = ctx()
    recs = easa_czib.parse(EASA, c, easa_czib.feed_links(FEED))
    by = {r["id"]: r for r in recs}
    assert set(by) == {"144230", "143899", "20001"}                      # bulletin levé écarté
    sa = by["144230"]
    assert sa["isos"] == ["SA"] and sa["ref"] == "CZIB-2026-09-R1" and sa["url"].endswith("czib-2026-09-r1")
    assert sa["until"] == "2026-11-16" and sa["updated"].startswith("2026-12-03T06:00")
    assert set(by["143899"]["isos"]) >= {"IR", "OM", "AE", "QA"} and by["20001"]["isos"] == ["RU"]
    assert by["143899"]["url"] == easa_czib.BASE                         # absent du flux : lien vers la liste


def test_marad_avis_en_vigueur_zones_et_pays():
    recs = marad_msci.parse(MARAD)
    by = {r["ref"]: r for r in recs}
    assert set(by) == {"MSCI 2026-013", "MSCI 2026-009"}                  # « Global » ne vise aucun pays ; levé écarté
    red = by["MSCI 2026-013"]
    assert {"YE", "ER", "DJ", "SO", "OM", "SA"} <= set(red["isos"]) and len(red["regions"]) == 2
    assert red["title"].startswith("Red Sea") and red["url"] == "https://www.maritime.dot.gov/msci/2026-013-red-sea"
    assert red["effective"].startswith("2026-12-01") and red["until"] == "2027-03-22"
    gog = by["MSCI 2026-009"]
    assert "NG" in gog["isos"] and gog["url"].startswith("https://www.maritime.dot.gov/msci/2026-009")
    assert marad_msci.PIRACY.search(gog["title"]) and not marad_msci.PIRACY.search(red["title"])


def test_annonces_nouveaux_revises_et_levees():
    state = {}
    c = ctx(state)
    recs = easa_czib.parse(EASA, c, easa_czib.feed_links(FEED))
    n = transport.replace(c, "air", recs, easa_czib.SOURCE, lambda r: "armed_conflict", 7)
    assert n == 1 and c.news[0]["country"] == "SA" and c.news[0]["title"].startswith("CZIB-2026-09-R1 – Airspace")
    assert c.news[0]["category"] == "armed_conflict" and c.news[0]["url"].endswith("czib-2026-09-r1")
    # collecte suivante : rien de neuf → aucune annonce
    c2 = ctx(state)
    assert transport.replace(c2, "air", recs, easa_czib.SOURCE, lambda r: "armed_conflict", 7) == 0 and not c2.news
    # révision d'un bulletin connu → « Revised: »
    rev = [dict(r, updated="2026-12-05T08:00:00+00:00") if r["id"] == "20001" else r for r in recs]
    c3 = ctx(state)
    assert transport.replace(c3, "air", rev, easa_czib.SOURCE, lambda r: "armed_conflict", 7) == 1
    assert c3.news[0]["title"].startswith("Revised: ") and c3.news[0]["country"] == "RU"
    # levée : le bulletin disparaît de l'état
    c4 = ctx(state)
    transport.replace(c4, "air", [r for r in rev if r["id"] != "20001"], easa_czib.SOURCE, lambda r: "x", 7)
    assert "20001" not in transport.section(state, "air")


def test_fiche_pays_et_variables_du_foresight():
    state = {}
    c = ctx(state)
    transport.replace(c, "air", easa_czib.parse(EASA, c, {}), easa_czib.SOURCE, lambda r: "armed_conflict")
    transport.replace(c, "sea", marad_msci.parse(MARAD), marad_msci.SOURCE, lambda r: "crime")
    flags = transport.flags(state)
    assert flags["SA"] == {"czib_actif": 1, "avis_maritime": 1} and flags["RU"] == {"czib_actif": 1, "avis_maritime": 0}
    assert flags["NG"] == {"czib_actif": 0, "avis_maritime": 1} and "FR" not in flags
    risk = {"SA": {"level": 3}, "FR": {"level": 2}}
    transport.attach(risk, state)
    kinds = [i["kind"] for i in risk["SA"]["transport"]]
    assert kinds[0] == "air" and "sea" in kinds and "transport" not in risk["FR"] and risk["SA"]["level"] == 3
    sea = [i for i in risk["SA"]["transport"] if i["kind"] == "sea"][0]
    assert sea["regions"][0]["fr"] and sea["url"].startswith("https://")
    # variables des chaînes sécurité
    pts = [{"id": "riyadh", "lat": 24.71, "lon": 46.68, "pays": "SA", "type": "capitale"},
           {"id": "paris", "lat": 48.86, "lon": 2.35, "pays": "FR", "type": "capitale"}]
    ser = chains_securite.series(pts, [], [], {}, {}, NOW, flags)
    assert ser["riyadh"]["vars"]["czib_actif"][0] == 1 and ser["riyadh"]["vars"]["avis_maritime"][0] == 1
    assert ser["paris"]["vars"]["czib_actif"][0] == 0


def test_chaine_transport_menace():
    chs, _ = chains_securite.load()
    ch = [c for c in chs if c["code"] == "TRANSPORT_MENACE"][0]
    assert chains.validate([ch]) == [] and {"czib_actif", "avis_maritime"} <= chains.needed_vars([ch])
    assert set(chains_securite.VARIABLES) == set(chains.SECURITY)
    v = ch["verification"]
    assert "airport" in v["mots"] and "vessel" in v["mots"] and v["rayon_km"] == 300


PAGE = """<h2>Active</h2><table><thead><tr><th>Issue date</th><th>Revision date</th><th>Valid until</th>
<th>Subject/CZIB number</th><th>More info</th></tr></thead><tbody>
<tr><td>30/09/2026</td><td>09/10/2026</td><td>16/11/2026</td><td>Airspace of Saudi Arabia, CZIB-2026-09-R1 (Active)</td>
<td><a href="/en/domains/air-operations/czibs/czib-2026-09-r1">view</a></td></tr>
<tr><td>14/07/2026</td><td>14/07/2026</td><td>16/11/2026</td>
<td>Airspace of the Persian Gulf and Gulf of Oman, CZIB-2026-07R3 (Active)</td>
<td><a href="/en/domains/air-operations/czibs/czib-2026-07r3">view</a></td></tr>
<tr><td>09/01/2025</td><td>01/10/2026</td><td>31/01/2027</td><td>Airspace of the Russian Federation, 2025-01 R3 (Active)</td>
<td><a href="/en/domains/air-operations/czibs/2025-01-r3">view</a></td></tr>
</tbody></table><h2>Withdrawn</h2><table><tr><td>01/01/2019</td><td>01/01/2019</td><td>01/01/2020</td>
<td>Airspace of Egypt, CZIB-2019-01R1 (Withdrawn)</td><td><a href="/en/domains/air-operations/czibs/czib-2019-01r1">view</a></td>
</tr></table>"""


def test_easa_repli_sur_la_page_quand_l_export_ne_repond_pas():
    recs = easa_czib.parse_page(PAGE, ctx())
    by = {r["id"]: r for r in recs}
    assert set(by) == {"czib-2026-09", "czib-2026-07", "2025-01"}               # identifiant stable d'une révision à l'autre
    sa = by["czib-2026-09"]
    assert sa["isos"] == ["SA"] and sa["ref"] == "CZIB-2026-09-R1" and sa["until"] == "2026-11-16"
    assert sa["updated"].startswith("2026-10-09") and sa["url"].endswith("/czibs/czib-2026-09-r1")
    assert {"IR", "OM"} <= set(by["czib-2026-07"]["isos"]) and by["2025-01"]["isos"] == ["RU"]
    assert by["2025-01"]["ref"] == "CZIB-2025-01 R3"


def test_easa_export_illisible_puis_page(monkeypatch):
    class R:
        text = PAGE

    def bad_json(*a, **k):
        raise ValueError("Expecting value: line 1 column 1 (char 0)")
    monkeypatch.setattr(easa_czib.http, "get_json", bad_json)
    monkeypatch.setattr(easa_czib.http, "get", lambda url, **k: R())
    logs = []
    c = Context(COUNTRIES, {}, logs.append, NOW)
    easa_czib.fetch({"max_age_days": 7}, c)
    assert len(transport.section(c.state, "air")) == 3 and any("lecture de la page" in m for m in logs)
