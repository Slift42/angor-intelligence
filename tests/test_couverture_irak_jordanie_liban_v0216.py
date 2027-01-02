"""Séance autonome du 29 décembre 2026, 2 h 36 (v0.216) : couverture pilotée Irak (un seul flux direct), Jordanie et Liban
(aucun flux direct le 29/12). 7 flux RSS ou Atom directs ; le tri de la presse lit les heurts tribaux d'Irak, les obus de
mortier, les engins explosifs en arabe (« انفجار عبوة ناسفة » passait pour un accident), les drones en arabe (« مسيرة إسرائيلية
تستهدف »), les heurts armés avec les contrebandiers de la frontière syrienne et les crues soudaines (« سيول جارفة ») ; un
différend tribal réglé, une marche (« مسيرة احتجاجية ») ou les liquidités des banques (« سيولة ») restent hors carte.
Aucun accès réseau : réponses simulées (titres de forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import acte, press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 29, 2, 36, tzinfo=timezone.utc)
NOUVEAUX = {"shafaq_iq": "IQ", "ina_iq": "IQ", "jordannews_jo": "JO", "alghad_jo": "JO", "jo24_jo": "JO",
            "naharnet_lb": "LB", "libnanews_lb": "LB"}

SHAFAQ = """<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel><title>Shafaq News</title>
<item><title>Tribal clash in Basra leaves three dead</title><link>https://shafaq.com/en/Security/a1</link>
<description><![CDATA[Shafaq News/ A tribal dispute in northern Basra turned deadly on Monday.]]></description>
<pubDate>Mon, 28 Dec 2026 21:28:56 +0000</pubDate></item>
<item><title>Mortar shells hit village in Saladin</title><link>https://shafaq.com/en/Security/a2</link>
<pubDate>Mon, 28 Dec 2026 15:11:29 +0000</pubDate></item>
<item><title>Iraqi Cabinet unlikely to vote on 2027 budget Tuesday</title><link>https://shafaq.com/en/Iraq/a3</link>
<pubDate>Mon, 28 Dec 2026 13:20:00 +0000</pubDate></item>
<item><title>Tribal dispute resolved in Maysan</title><link>https://shafaq.com/en/Iraq/a4</link>
<pubDate>Mon, 28 Dec 2026 11:46:48 +0000</pubDate></item>
</channel></rss>""".encode()

NAHARNET = """<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>Naharnet – Lebanon</title>
<entry><title>Israeli drone strike kills two in south Lebanon</title><link href="https://www.naharnet.com/stories/en/1"/>
<updated>2026-12-28T20:10:00Z</updated><summary>An Israeli drone strike hit a car near Bint Jbeil.</summary></entry>
<entry><title>Berri, Salam discuss cabinet agenda</title><link href="https://www.naharnet.com/stories/en/2"/>
<updated>2026-12-28T18:00:00Z</updated></entry>
<entry><title>Clashes erupt in Ain al-Hilweh camp</title><link href="https://www.naharnet.com/stories/en/3"/>
<updated>2026-12-28T16:00:00Z</updated></entry>
</feed>""".encode()

ALGHAD = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>الغد</title>
<item><title>سيول جارفة في البتراء</title><link>https://alghad.com/a1</link>
<pubDate>Mon, 28 Dec 2026 15:00:00 +0200</pubDate></item>
<item><title>مقتل مهربين في اشتباك مع قوات حرس الحدود</title><link>https://alghad.com/a2</link>
<pubDate>Mon, 28 Dec 2026 12:00:00 +0200</pubDate></item>
<item><title>سيولة البنوك ترتفع في نهاية العام</title><link>https://alghad.com/a3</link>
<pubDate>Mon, 28 Dec 2026 10:00:00 +0200</pubDate></item>
<item><title>مسيرة احتجاجية في عمان ضد رفع الأسعار</title><link>https://alghad.com/a4</link>
<pubDate>Mon, 28 Dec 2026 09:00:00 +0200</pubDate></item>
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
        assert "v0.216" in cfg["_comment"] and cfg["lang"] in ("fr", "ar", "en"), sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and x.get("enabled"))
              for iso in ("IQ", "JO", "LB")}
    assert min(actifs.values()) >= 1, actifs   # des flux muets sont coupés depuis (v0.224)


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_irak_sur_la_carte():
    c = run(sources()["shafaq_iq"], SHAFAQ)
    assert len(c.press) == 4 and all(p["country_hint"] == "IQ" for p in c.press)
    # le budget et un différend tribal réglé restent hors carte
    assert kept(c) == ["Tribal clash in Basra leaves three dead", "Mortar shells hit village in Saladin"]
    assert all(prouve(t) for t in kept(c))


def test_liban_atom_sur_la_carte():
    c = run(sources()["naharnet_lb"], NAHARNET)
    assert len(c.press) == 3 and all(p["country_hint"] == "LB" for p in c.press)
    assert kept(c) == ["Israeli drone strike kills two in south Lebanon", "Clashes erupt in Ain al-Hilweh camp"]


def test_jordanie_arabe_sur_la_carte():
    c = run(sources()["alghad_jo"], ALGHAD)
    assert all(p["country_hint"] == "JO" for p in c.press)
    # les liquidités des banques (« سيولة ») et une marche de protestation contre la vie chère ne sont pas des crues ni des combats
    assert kept(c)[:2] == ["سيول جارفة في البتراء", "مقتل مهربين في اشتباك مع قوات حرس الحدود"]
    assert "سيولة البنوك ترتفع في نهاية العام" not in kept(c)
    assert event("مسيرة احتجاجية في عمان ضد رفع الأسعار") != "armed_conflict"


def test_engin_explosif_en_arabe_n_est_plus_un_accident():
    for t in ["مقتل جنديين بانفجار عبوة ناسفة في ديالى", "انفجار عبوة ناسفة في العريش", "انفجار سيارة مفخخة في كركوك"]:
        assert event(t) == "attack" and prouve(t), t
    # une explosion de gaz reste un accident domestique, hors carte
    assert event("انفجار أسطوانة غاز في منزل") is None


def test_heurts_tribaux():
    for t in ["Tribal clash in Basra leaves three dead", "Tribal dispute erupts in Maysan, two killed",
              "نزاع عشائري في البصرة يخلف قتيلين"]:
        assert event(t) == "armed_conflict" and prouve(t), t
    for t in ["Tribal dispute resolved in Maysan", "Elders settle tribal conflict peacefully", "حل نزاع عشائري في البصرة",
              "Tribal leaders meet to end dispute"]:
        assert event(t) is None, t


def test_mortier_et_drones_en_arabe():
    for t in ["Mortar shells hit village in Saladin", "سقوط قذائف هاون على قرية في ديالى",
              "مسيرة إسرائيلية تستهدف دراجة نارية في بنت جبيل"]:
        assert event(t) == "armed_conflict" and prouve(t), t
    for t in ["Mortar team wins award", "مسيرة شعبية تستهدف دعم غزة"]:
        assert event(t) != "armed_conflict", t


def test_contrebandiers_a_la_frontiere():
    for t in ["Armed drug smugglers killed in clash with Jordanian army", "Clashes with smugglers on Syrian border leave soldier dead"]:
        assert event(t) == "armed_conflict" and prouve(t), t
