"""Séance autonome du 1er janvier 2027, 12 h 36 (v0.223) : couverture pilotée Arabie saoudite, Papouasie-Nouvelle-Guinée et
Sierra Leone (aucun flux direct actif le 01/01). 11 flux directs (dont trois en arabe) ; le tri de la presse lit les combats
tribaux des Hautes-Terres papoues (« Tribal fight in Enga leaves 12 dead » et « Tribal warfare claims 20 lives » passaient à
travers), les missiles et drones houthis interceptés (« اعتراض صاروخ باليستي » était rangé en manifestation : « اعتراض » veut
aussi dire objection) et le MERS-CoV ; un documentaire, un accord de paix tribal et « les mers du Sud » restent hors carte.
Aucun accès réseau : réponses simulées (titres de forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import acte, press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2027, 1, 1, 11, 36, tzinfo=timezone.utc)
NOUVEAUX = {"saudigazette_sa": "SA", "okaz_sa": "SA", "alyaum_sa": "SA", "almadina_sa": "SA", "postcourier_pg": "PG",
            "emtv_pg": "PG", "apr_pg": "PG", "sltelegraph_sl": "SL", "concordtimes_sl": "SL", "calabash_sl": "SL",
            "allafrica_sl": "SL"}
LANGUES = {"okaz_sa": "ar", "alyaum_sa": "ar", "almadina_sa": "ar"}

POSTCOURIER = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Post Courier</title>
<item><title>Tribal fight in Enga leaves 12 dead</title><link>https://www.postcourier.com.pg/tribal-fight-enga/</link>
<pubDate>Fri, 01 Jan 2027 08:00:00 +1000</pubDate></item>
<item><title>Tribal warfare claims 20 lives in Hela Province</title><link>https://www.postcourier.com.pg/tribal-warfare-hela/</link>
<pubDate>Fri, 01 Jan 2027 07:00:00 +1000</pubDate></item>
<item><title>Landslide buries village in Enga, dozens feared dead</title><link>https://www.postcourier.com.pg/landslide/</link>
<pubDate>Fri, 01 Jan 2027 06:00:00 +1000</pubDate></item>
<item><title>Tribal leaders sign peace deal in Enga</title><link>https://www.postcourier.com.pg/peace-deal/</link>
<pubDate>Fri, 01 Jan 2027 05:00:00 +1000</pubDate></item>
<item><title>Tribal war documentary premieres in Port Moresby</title><link>https://www.postcourier.com.pg/documentary/</link>
<pubDate>Fri, 01 Jan 2027 04:00:00 +1000</pubDate></item>
</channel></rss>""".encode()

OKAZ = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>عكاظ</title>
<item><title>اعتراض صاروخ باليستي أطلق باتجاه جازان</title><link>https://www.okaz.com.sa/news/local/2200001</link>
<pubDate>Fri, 01 Jan 2027 10:00:00 +0300</pubDate></item>
<item><title>سيول جارفة في جدة ووفاة شخصين</title><link>https://www.okaz.com.sa/news/local/2200002</link>
<pubDate>Fri, 01 Jan 2027 09:00:00 +0300</pubDate></item>
<item><title>الدفاع المدني يحذر من أمطار غزيرة على منطقة مكة</title><link>https://www.okaz.com.sa/news/local/2200003</link>
<pubDate>Fri, 01 Jan 2027 08:00:00 +0300</pubDate></item>
</channel></rss>""".encode()

CONCORD = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Concord Times</title>
<item><title>Mudslide in Freetown kills 15</title><link>https://slconcordtimes.com/mudslide-freetown/</link>
<pubDate>Fri, 01 Jan 2027 09:00:00 +0000</pubDate></item>
<item><title>Lassa fever kills three in Kenema</title><link>https://slconcordtimes.com/lassa-kenema/</link>
<pubDate>Fri, 01 Jan 2027 08:00:00 +0000</pubDate></item>
<item><title>Sierra Leone Stars beat Ghana in friendly</title><link>https://slconcordtimes.com/leone-stars/</link>
<pubDate>Fri, 01 Jan 2027 07:00:00 +0000</pubDate></item>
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
        assert "v0.223" in cfg["_comment"] and cfg["lang"] == LANGUES.get(sid, "en"), sid
    assert "crédit" in s["allafrica_sl"]["license"]
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and x.get("enabled"))
              for iso in ("SA", "PG", "SL")}
    assert min(actifs.values()) >= 1, actifs   # des flux muets sont coupés depuis (v0.224)


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_papouasie_sur_la_carte():
    c = run(sources()["postcourier_pg"], POSTCOURIER)
    assert len(c.press) == 5 and all(p["country_hint"] == "PG" for p in c.press)
    # un accord de paix et un documentaire sur la guerre tribale restent au Fil
    assert kept(c) == ["Tribal fight in Enga leaves 12 dead", "Tribal warfare claims 20 lives in Hela Province",
                       "Landslide buries village in Enga, dozens feared dead"]
    assert [event(t) for t in kept(c)] == ["armed_conflict", "armed_conflict", "landslide"]
    assert all(prouve(t) for t in kept(c)[:2])


def test_arabie_sur_la_carte():
    c = run(sources()["okaz_sa"], OKAZ)
    assert len(c.press) == 3 and all(p["country_hint"] == "SA" for p in c.press)
    # une alerte de la défense civile (pluies annoncées) reste une prévision
    assert kept(c) == ["اعتراض صاروخ باليستي أطلق باتجاه جازان", "سيول جارفة في جدة ووفاة شخصين"]
    assert [event(t) for t in kept(c)] == ["armed_conflict", "flood"]
    assert prouve(kept(c)[0])


def test_sierra_leone_sur_la_carte():
    c = run(sources()["concordtimes_sl"], CONCORD)
    assert len(c.press) == 3 and all(p["country_hint"] == "SL" for p in c.press)
    assert kept(c) == ["Mudslide in Freetown kills 15", "Lassa fever kills three in Kenema"]
    assert [event(t) for t in kept(c)] == ["landslide", "health"]


def test_interceptions_tribaux_et_mers_mieux_lus():
    for t, cat in [("Houthi drone intercepted over Jazan", "armed_conflict"),
                   ("اعتراض وتدمير طائرة مسيرة مفخخة أطلقت نحو خميس مشيط", "armed_conflict"),
                   ("Tribal violence erupts in Wabag, houses torched", "armed_conflict"),
                   ("MERS case reported in Riyadh", "health"),
                   ("تسجيل إصابات بمتلازمة الشرق الأوسط التنفسية في الرياض", "health")]:
        assert event(t) == cat, t
        if cat == "armed_conflict":
            assert prouve(t), t
    # jeu de référence : ces deux titres étaient rangés en manifestation (gold : armed_conflict)
    for t in ["قوات التحالف تعلن اعتراض وتدمير صاروخين باليستيين باتجاه مدينتي الطائف وينبع بالسعودية",
              "التحالف يعلن اعتراض صواريخ باليستية أطلقها الحوثيون باتجاه الرياض والمنطقة الشرقية وتدمير منصة إطلاق في صعدة"]:
        assert press.classify(t)[0] == "armed_conflict", t
    for t in ["Les mers du Sud en fête", "Tribal war documentary premieres in Port Moresby",
              "Tribal leaders sign peace deal in Enga"]:
        assert event(t) is None, t
