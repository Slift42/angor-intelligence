"""Séance autonome du 31 décembre 2026, 2 h 36 (v0.220) : couverture pilotée Burundi, Rwanda et Madagascar (aucun flux direct le
31/12). 11 flux directs (dont 3 flux RDF d'allAfrica, un flux Atom de Blogger et un flux SPIP) ; le tri de la presse lit les
attaques des dahalo (voleurs de zébus de Madagascar), les violences des Imbonerakure (Burundi), les pluies meurtrières en anglais
(« Heavy rains kill 14 » passait à travers) et les feux de brousse ; un procès de dahalo, un rassemblement des Imbonerakure ou de
fortes pluies annoncées restent hors carte. Aucun accès réseau : réponses simulées (titres de forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import acte, press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 31, 2, 36, tzinfo=timezone.utc)
NOUVEAUX = {"iwacu_bi": "BI", "isanganiro_bi": "BI", "allafrica_bi": "BI", "taarifa_rw": "RW", "rwandatoday_rw": "RW",
            "allafrica_rw": "RW", "lexpress_mg": "MG", "midimadagasikara_mg": "MG", "newsmada_mg": "MG",
            "madagascartribune_mg": "MG", "allafrica_mg": "MG"}
ANGLAIS = {"iwacu_bi", "taarifa_rw", "rwandatoday_rw", "allafrica_rw"}

LEXPRESS = """<?xml version="1.0" encoding="UTF-8"?><feed xmlns="http://www.w3.org/2005/Atom">
<title>L'Express de Madagascar</title>
<entry><title>Tsiroanomandidy - Deux dahalo tués lors d'un accrochage avec les gendarmes</title>
<link rel="alternate" href="https://www.lexpress.mg/2026/12/a1.html"/><published>2026-12-31T01:10:00+03:00</published>
<summary>Les bandits tentaient de voler une centaine de zébus.</summary></entry>
<entry><title>Feux de brousse : 500 hectares ravagés à Ihorombe</title>
<link rel="alternate" href="https://www.lexpress.mg/2026/12/a2.html"/><published>2026-12-31T00:40:00+03:00</published></entry>
<entry><title>Procès des dahalo d'Ankazobe : verdict attendu</title>
<link rel="alternate" href="https://www.lexpress.mg/2026/12/a3.html"/><published>2026-12-30T23:00:00+03:00</published></entry>
<entry><title>Fortes pluies attendues sur la côte Est</title>
<link rel="alternate" href="https://www.lexpress.mg/2026/12/a4.html"/><published>2026-12-30T22:00:00+03:00</published></entry>
</feed>""".encode()

IWACU = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>IWACU English News</title>
<item><title>Imbonerakure attack villagers in Mugina, three dead</title>
<link>https://www.iwacu-burundi.org/englishnews/a1/</link><pubDate>Thu, 31 Dec 2026 00:20:00 +0000</pubDate></item>
<item><title>Grenade attack kills three in Bujumbura bar</title><link>https://www.iwacu-burundi.org/englishnews/a2/</link>
<pubDate>Wed, 30 Dec 2026 22:00:00 +0000</pubDate></item>
<item><title>Imbonerakure hold rally in Gitega ahead of party congress</title>
<link>https://www.iwacu-burundi.org/englishnews/a3/</link><pubDate>Wed, 30 Dec 2026 21:00:00 +0000</pubDate></item>
<item><title>Cholera: 12 deaths recorded in Bujumbura</title><link>https://www.iwacu-burundi.org/englishnews/a4/</link>
<pubDate>Wed, 30 Dec 2026 20:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

ALLAFRICA_RW = """<?xml version="1.0" encoding="utf-8"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns="http://purl.org/rss/1.0/"
 xmlns:dc="http://purl.org/dc/elements/1.1/">
<channel rdf:about="https://allafrica.com/rwanda/"><title>AllAfrica - Rwanda</title>
<link>https://allafrica.com/rwanda/</link><description>Rwanda</description></channel>
<item rdf:about="https://allafrica.com/stories/202612310001.html"><title>Rwanda: Heavy Rains Kill 14, Destroy Houses in Western
Province</title><link>https://allafrica.com/stories/202612310001.html</link><dc:date>2026-12-31T01:00:00+00:00</dc:date></item>
<item rdf:about="https://allafrica.com/stories/202612310002.html"><title>Rwanda: Landslide Kills Five in Gakenke District</title>
<link>https://allafrica.com/stories/202612310002.html</link><dc:date>2026-12-31T00:00:00+00:00</dc:date></item>
<item rdf:about="https://allafrica.com/stories/202612310003.html"><title>Rwanda: Meteo Rwanda Warns of Heavy Rain This Week</title>
<link>https://allafrica.com/stories/202612310003.html</link><dc:date>2026-12-30T23:00:00+00:00</dc:date></item>
</rdf:RDF>""".encode()


class Resp:
    def __init__(self, content):
        self.content = content


def sources():
    return {s["id"]: s for s in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]}


def run(cfg, content):
    c = Context(Countries(), {}, lambda *_: None, NOW)
    c.prefetch = {cfg["url"]: Resp(content)}
    assert rss.fetch(cfg, c) == []
    return c


def event(title):
    cat, _ = press.classify(title)
    return cat if cat and press.is_event(title, cat) else None


def kept(c):
    return [" ".join(p["title"].split()) for p in c.press if event(p["title"])]


def prouve(title):
    """Une fiche violente doit raconter un acte (v0.212) : refus vide = elle reste sur la carte."""
    return acte.refus({"title": title, "category": event(title)}) is None


def test_flux_declares():
    s = sources()
    for sid, iso in NOUVEAUX.items():
        cfg = s[sid]
        assert (cfg["enabled"] or cfg.get("_disabled")) and cfg["type"] == "rss" and cfg["url"].startswith("https://"), sid
        assert cfg.get("country") == iso and cfg["filter"] == "security" and cfg["reliability"] in "BC", sid
        assert "robots.txt" in cfg["license"] and "aucun texte d'article" in cfg["license"], sid
        assert "v0.220" in cfg["_comment"] and cfg["lang"] == ("en" if sid in ANGLAIS else "fr"), sid
    for sid in ("allafrica_bi", "allafrica_rw", "allafrica_mg"):
        assert "crédit" in s[sid]["license"] and "allafrica.com/tools/headlines/rdf/" in s[sid]["url"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and x.get("enabled"))
              for iso in ("BI", "RW", "MG")}
    assert min(actifs.values()) >= 1, actifs   # des flux muets sont coupés depuis (v0.224)


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_madagascar_atom_sur_la_carte():
    c = run(sources()["lexpress_mg"], LEXPRESS)
    assert len(c.press) == 4 and all(p["country_hint"] == "MG" for p in c.press)
    assert all(p["url"].startswith("https://www.lexpress.mg/") for p in c.press)
    # un procès de dahalo et des pluies annoncées restent hors carte
    assert kept(c) == ["Tsiroanomandidy - Deux dahalo tués lors d'un accrochage avec les gendarmes",
                       "Feux de brousse : 500 hectares ravagés à Ihorombe"]
    assert [event(t) for t in kept(c)] == ["attack", "wildfire"]
    assert prouve(kept(c)[0])


def test_burundi_sur_la_carte():
    c = run(sources()["iwacu_bi"], IWACU)
    assert len(c.press) == 4 and all(p["country_hint"] == "BI" for p in c.press)
    # un rassemblement des Imbonerakure n'est pas un incident
    assert kept(c) == ["Imbonerakure attack villagers in Mugina, three dead", "Grenade attack kills three in Bujumbura bar",
                       "Cholera: 12 deaths recorded in Bujumbura"]
    assert [event(t) for t in kept(c)] == ["attack", "attack", "health"]
    assert all(prouve(t) for t in kept(c)[:2])


def test_rwanda_rdf_sur_la_carte():
    c = run(sources()["allafrica_rw"], ALLAFRICA_RW)
    assert len(c.press) == 3 and all(p["country_hint"] == "RW" for p in c.press)
    # une alerte météo (pluies annoncées) n'est pas un incident
    assert kept(c) == ["Rwanda: Heavy Rains Kill 14, Destroy Houses in Western Province",
                       "Rwanda: Landslide Kills Five in Gakenke District"]
    assert [event(t) for t in kept(c)] == ["flood", "landslide"]


def test_dahalo_imbonerakure_et_pluies():
    for t, cat in [("Madagascar: Tsiroanomandidy - Un mort et cinq blessés dans une attaque des dahalo", "attack"),
                   ("Attaque de dahalo à Ankazobe : trois villageois tués et 150 zébus volés", "attack"),
                   ("Des Imbonerakure attaquent des habitants à Bujumbura rural : trois morts", "attack"),
                   ("Torrential rains kill seven in Bujumbura", "flood")]:
        assert event(t) == cat, t
        assert cat == "flood" or prouve(t), t
    for t in ["Procès des dahalo d'Ankazobe : verdict attendu", "Imbonerakure : le parti au pouvoir organise un rassemblement",
              "Heavy rain expected across Rwanda this weekend", "Fortes pluies attendues sur la côte Est"]:
        assert event(t) is None, t


def test_un_seul_mort_reste_un_fait_divers():
    # comme ailleurs, un seul mort sans autre fait reste hors carte
    assert event("Des Imbonerakure attaquent des habitants à Bujumbura rural : un mort") is None
