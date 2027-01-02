"""Séance autonome du 28 décembre 2026, 12 h 36 (v0.215) : couverture pilotée Algérie, Tunisie et Maroc (aucun flux
direct le 28/12). 12 flux RSS directs ; le tri de la presse lit les feux de forêt, les effondrements d'immeubles et les
mines en arabe, les tirs de projectiles du Sahara occidental (Smara, Mahbès) et le Front Polisario comme groupe armé ;
une prise de position du Polisario, une monnaie qui « s'effondre » (« انهيار الدينار ») ou des projectiles lancés par
des supporters restent hors carte. Aucun accès réseau : réponses simulées (titres de forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import acte, press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 28, 12, 36, tzinfo=timezone.utc)
NOUVEAUX = {"tsa_dz": "DZ", "algerie360_dz": "DZ", "lematindalgerie_dz": "DZ", "ouesttribune_dz": "DZ",
            "mosaiquefm_tn": "TN", "tunisienumerique_tn": "TN", "kapitalis_tn": "TN", "businessnews_tn": "TN",
            "hespress_ma": "MA", "akhbarona_ma": "MA", "aujourdhui_ma": "MA", "lnt_ma": "MA"}

MOSAIQUE = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Mosaique FM</title>
<item><title>Kasserine : des terroristes attaquent un poste de la garde nationale</title>
<link>https://www.mosaiquefm.net/fr/national-tunisie/1/a1</link><pubDate>Mon, 28 Dec 2026 11:10:00 +0100</pubDate></item>
<item><title>Inondations à Nabeul : trois morts</title>
<link>https://www.mosaiquefm.net/fr/national-tunisie/2/a2</link><pubDate>Mon, 28 Dec 2026 10:45:00 +0100</pubDate></item>
<item><title>Faux passeports : deux fonctionnaires écroués</title>
<link>https://www.mosaiquefm.net/fr/national-tunisie/3/a3</link><pubDate>Mon, 28 Dec 2026 10:17:00 +0100</pubDate></item>
<item><title>Ligue 1 : l'Espérance s'impose face au CSS</title>
<link>https://www.mosaiquefm.net/fr/sport/4/a4</link><pubDate>Mon, 28 Dec 2026 09:37:00 +0100</pubDate></item>
</channel></rss>""".encode()

HESPRESS = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>هسبريس</title>
<item><title>انهيار منزل بفاس يخلف 3 قتلى</title>
<link>https://www.hespress.com/a1</link><pubDate>Mon, 28 Dec 2026 11:00:00 +0100</pubDate></item>
<item><title>سقوط قذائف على مدينة السمارة</title>
<link>https://www.hespress.com/a2</link><pubDate>Mon, 28 Dec 2026 10:30:00 +0100</pubDate></item>
<item><title>انهيار الدرهم أمام الدولار؟ خبراء يجيبون</title>
<link>https://www.hespress.com/a3</link><pubDate>Mon, 28 Dec 2026 10:00:00 +0100</pubDate></item>
<item><title>البوليساريو ترفض قرار مجلس الأمن</title>
<link>https://www.hespress.com/a4</link><pubDate>Mon, 28 Dec 2026 09:00:00 +0100</pubDate></item>
</channel></rss>""".encode()

TSA = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>TSA</title>
<item><title>Lutte antiterroriste : deux terroristes neutralisés à Tipaza</title>
<link>https://www.tsa-algerie.com/a1/</link><pubDate>Mon, 28 Dec 2026 10:00:00 +0000</pubDate></item>
<item><title>Feux de forêt en Kabylie : 15 morts</title>
<link>https://www.tsa-algerie.com/a2/</link><pubDate>Mon, 28 Dec 2026 09:00:00 +0000</pubDate></item>
<item><title>Le président reçoit le ministre italien des Affaires étrangères</title>
<link>https://www.tsa-algerie.com/a3/</link><pubDate>Mon, 28 Dec 2026 08:00:00 +0000</pubDate></item>
</channel></rss>""".encode()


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
    return [p["title"] for p in c.press if event(p["title"])]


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
        assert "v0.215" in cfg["_comment"] and cfg["lang"] in ("fr", "ar"), sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and x.get("enabled"))
              for iso in ("DZ", "TN", "MA")}
    assert min(actifs.values()) >= 1, actifs   # des flux muets sont coupés depuis (v0.224)


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_tunisie_sur_la_carte():
    c = run(sources()["mosaiquefm_tn"], MOSAIQUE)
    assert len(c.press) == 4 and all(p["country_hint"] == "TN" for p in c.press)
    # une arrestation (faux passeports) et le football restent hors carte
    assert kept(c) == ["Kasserine : des terroristes attaquent un poste de la garde nationale", "Inondations à Nabeul : trois morts"]


def test_maroc_arabe_sur_la_carte():
    c = run(sources()["hespress_ma"], HESPRESS)
    assert all(p["country_hint"] == "MA" for p in c.press)
    # une monnaie qui « s'effondre » et une prise de position du Polisario restent hors carte
    assert kept(c) == ["انهيار منزل بفاس يخلف 3 قتلى", "سقوط قذائف على مدينة السمارة"]


def test_algerie_sur_la_carte():
    c = run(sources()["tsa_dz"], TSA)
    assert all(p["country_hint"] == "DZ" for p in c.press)
    assert kept(c) == ["Lutte antiterroriste : deux terroristes neutralisés à Tipaza", "Feux de forêt en Kabylie : 15 morts"]


def test_arabe_feux_de_foret():
    for t in ["حرائق الغابات تأتي على 500 هكتار بتيزي وزو", "اندلاع حريق في غابة بتيزي وزو", "حريق غابة في جبل بوقرنين"]:
        assert event(t) == "wildfire", t


def test_arabe_effondrements():
    assert event("انهيار مبنى في الدار البيضاء") == "infrastructure"
    assert event("انهيار عمارة بالقاهرة يخلف 4 قتلى") == "infrastructure"
    # l'effondrement d'une monnaie ou d'un cessez-le-feu n'est pas un fait physique
    for t in ["انهيار الدينار أمام الأورو", "انهيار وقف إطلاق النار"]:
        assert event(t) is None, t


def test_arabe_mines():
    t = "مقتل جندي في انفجار لغم بجبل الشعانبي"
    assert event(t) == "attack" and prouve(t)
    assert event("لغم الكلمات") is None


def test_sahara_occidental_projectiles_et_polisario():
    for t in ["Des projectiles tirés sur Smara par le Polisario", "سقوط قذائف على مدينة السمارة",
              "Smara : quatre projectiles tombent près d'un quartier, un mort"]:
        assert event(t) == "armed_conflict" and prouve(t), t
    t = "Le Polisario revendique une attaque contre Mahbès"
    assert event(t) == "attack" and prouve(t)
    # prises de position, supporters : hors carte
    for t in ["Le Polisario rejette la résolution du Conseil de sécurité", "البوليساريو ترفض قرار مجلس الأمن",
              "Jets de projectiles sur les policiers après le match", "Tirs de projectiles lors du derby Raja-Wydad"]:
        assert event(t) is None, t
