"""Séance autonome du 30 décembre 2026, 12 h 36 (v0.219) : couverture pilotée Ghana, Guinée et Sénégal (aucun flux direct le
30/12). 11 flux RSS directs (dont 3 flux RDF d'allAfrica) ; le tri de la presse lit les conflits de chefferie du Ghana, les
conflits domaniaux meurtriers de Guinée, les accrochages de Casamance (MFDC), les vols à main armée qui tuent, les fièvres de la
vallée du Rift, jaune et hémorragiques, et range en « troubles » un manifestant tué par balle (écarté jusque-là comme fait
divers) ; un conflit domanial au tribunal, un « accrochage verbal », la « fièvre acheteuse » ou des voleurs condamnés restent
hors carte. Aucun accès réseau : réponses simulées (titres de forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import acte, press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 30, 12, 36, tzinfo=timezone.utc)
NOUVEAUX = {"myjoyonline_gh": "GH", "ghanaiantimes_gh": "GH", "allafrica_gh": "GH", "guineenews_gn": "GN",
            "guineematin_gn": "GN", "mediaguinee_gn": "GN", "allafrica_gn": "GN", "dakaractu_sn": "SN", "aps_sn": "SN",
            "lequotidien_sn": "SN", "allafrica_sn": "SN"}

MYJOY = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>MyJoyOnline</title>
<item><title>Chieftaincy clash in Nkwanta leaves four dead</title><link>https://www.myjoyonline.com/a1/</link>
<description><![CDATA[<p>Police have deployed reinforcements to the town.</p>]]></description>
<pubDate>Wed, 30 Dec 2026 08:40:12 +0000</pubDate></item>
<item><title>Armed robbers kill bus driver on Kintampo highway</title><link>https://www.myjoyonline.com/a2/</link>
<pubDate>Wed, 30 Dec 2026 07:05:00 +0000</pubDate></item>
<item><title>Chieftaincy dispute: Kumasi traditional council settles case</title><link>https://www.myjoyonline.com/a3/</link>
<pubDate>Wed, 30 Dec 2026 06:00:00 +0000</pubDate></item>
<item><title>Armed robbers jailed 20 years</title><link>https://www.myjoyonline.com/a4/</link>
<pubDate>Wed, 30 Dec 2026 05:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

GUINEENEWS = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Guinéenews</title>
<item><title>Manifestation des Forces vives : un jeune tué par balle à Hamdallaye</title>
<link>https://guineenews.org/a1/</link><pubDate>Wed, 30 Dec 2026 10:00:00 +0000</pubDate></item>
<item><title>Conflit domanial à Kouroussa : deux morts</title><link>https://guineenews.org/a2/</link>
<pubDate>Wed, 30 Dec 2026 09:00:00 +0000</pubDate></item>
<item><title>Conflit domanial : le tribunal de Kankan tranche</title><link>https://guineenews.org/a3/</link>
<pubDate>Wed, 30 Dec 2026 08:00:00 +0000</pubDate></item>
<item><title>Fièvre acheteuse avant les fêtes au marché de Madina</title><link>https://guineenews.org/a4/</link>
<pubDate>Wed, 30 Dec 2026 07:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

ALLAFRICA_SN = """<?xml version="1.0" encoding="utf-8"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns="http://purl.org/rss/1.0/"
 xmlns:dc="http://purl.org/dc/elements/1.1/">
<channel rdf:about="https://fr.allafrica.com/senegal/"><title>AllAfrica - Sénégal</title>
<link>https://fr.allafrica.com/senegal/</link><description>Sénégal</description></channel>
<item rdf:about="https://fr.allafrica.com/stories/202612300101.html"><title>Sénégal: Accrochage entre l'armée et le MFDC à
Sindian</title><link>https://fr.allafrica.com/stories/202612300101.html</link><dc:date>2026-12-30T10:00:00+00:00</dc:date></item>
<item rdf:about="https://fr.allafrica.com/stories/202612300102.html"><title>Sénégal: Fièvre de la vallée du Rift - 5 décès à
Saint-Louis</title><link>https://fr.allafrica.com/stories/202612300102.html</link><dc:date>2026-12-30T09:00:00+00:00</dc:date></item>
<item rdf:about="https://fr.allafrica.com/stories/202612300103.html"><title>Sénégal: Le chef du MFDC appelle au dialogue</title>
<link>https://fr.allafrica.com/stories/202612300103.html</link><dc:date>2026-12-30T08:00:00+00:00</dc:date></item>
<item rdf:about="https://fr.allafrica.com/stories/202612300104.html"><title>Sénégal: Accrochage verbal entre deux députés à
l'Assemblée</title><link>https://fr.allafrica.com/stories/202612300104.html</link><dc:date>2026-12-30T07:00:00+00:00</dc:date></item>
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
        assert "v0.219" in cfg["_comment"] and cfg["lang"] == ("en" if iso == "GH" else "fr"), sid
    for sid in ("allafrica_gh", "allafrica_gn", "allafrica_sn"):
        assert "crédit" in s[sid]["license"] and "allafrica.com/tools/headlines/rdf/" in s[sid]["url"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and x.get("enabled"))
              for iso in ("GH", "GN", "SN")}
    assert min(actifs.values()) >= 1, actifs   # des flux muets sont coupés depuis (v0.224)


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_ghana_sur_la_carte():
    c = run(sources()["myjoyonline_gh"], MYJOY)
    assert len(c.press) == 4 and all(p["country_hint"] == "GH" for p in c.press)
    # un différend réglé par le conseil traditionnel et des voleurs condamnés restent hors carte
    assert kept(c) == ["Chieftaincy clash in Nkwanta leaves four dead", "Armed robbers kill bus driver on Kintampo highway"]
    assert [event(t) for t in kept(c)] == ["armed_conflict", "attack"]
    assert all(prouve(t) for t in kept(c))


def test_guinee_sur_la_carte():
    c = run(sources()["guineenews_gn"], GUINEENEWS)
    assert all(p["country_hint"] == "GN" for p in c.press)
    # le tribunal qui tranche un conflit domanial et la « fièvre acheteuse » restent hors carte
    assert kept(c) == ["Manifestation des Forces vives : un jeune tué par balle à Hamdallaye",
                       "Conflit domanial à Kouroussa : deux morts"]
    assert [event(t) for t in kept(c)] == ["unrest", "armed_conflict"]
    assert prouve("Conflit domanial à Kouroussa : deux morts")


def test_senegal_rdf_sur_la_carte():
    c = run(sources()["allafrica_sn"], ALLAFRICA_SN)
    assert len(c.press) == 4 and all(p["country_hint"] == "SN" for p in c.press)
    assert all(p["url"].startswith("https://fr.allafrica.com/stories/") for p in c.press)
    # un appel au dialogue et un « accrochage verbal » ne sont pas des incidents
    assert kept(c) == ["Sénégal: Accrochage entre l'armée et le MFDC à Sindian",
                       "Sénégal: Fièvre de la vallée du Rift - 5 décès à Saint-Louis"]
    assert [event(t) for t in kept(c)] == ["armed_conflict", "health"]
    assert prouve(kept(c)[0])


def test_chefferies_casamance_et_fievres():
    for t, cat in [("Bawku conflict: Three shot dead in fresh gunfire", "armed_conflict"),
                   ("Accrochage entre l'armée et des éléments du MFDC dans le Bignona", "armed_conflict"),
                   ("Fièvre jaune : 3 décès confirmés à Kankan", "health"),
                   ("Protesters shot dead as police disperse demonstration in Conakry", "unrest")]:
        assert event(t) == cat, t
        assert cat == "health" or prouve(t), t
    for t in ["Accrochage verbal entre deux députés à l'Assemblée", "Le chef du MFDC appelle au dialogue",
              "Yellow fever vaccination campaign launched in Northern Region", "Armed robbers jailed 20 years",
              "Conflit domanial : le tribunal de Kankan tranche"]:
        assert event(t) is None, t


def test_un_seul_mort_hors_manifestation_reste_un_fait_divers():
    # le passage en « troubles » ne vaut que pour un titre qui parle d'une manifestation
    assert event("Un jeune tué par balle à Conakry") is None
    assert event("Manifestation pacifique à Dakar contre la vie chère") == "unrest"
