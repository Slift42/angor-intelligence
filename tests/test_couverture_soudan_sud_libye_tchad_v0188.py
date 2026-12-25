"""Séance autonome du 24 décembre 2026, 2 h 36 (v0.188) : couverture pilotée Soudan du Sud, Libye et Tchad (pays à
risque élevé sans aucun flux direct le 24/12). 8 flux RSS directs ; le tri de la presse lit les razzias de bétail,
les « jeunes armés », l'armée et l'opposition armée du Soudan du Sud et les conflits agriculteurs-éleveurs du Tchad ;
les dates sans fuseau de l'agence libyenne LANA sont ramenées en UTC. Aucun accès réseau : réponses simulées."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 24, 2, 36, tzinfo=timezone.utc)
NOUVEAUX = {"eyeradio_ss": "SS", "sudanspost_ss": "SS", "catholicradio_ss": "SS", "libyaherald_ly": "LY",
            "eanlibya_ly": "LY", "lana_ly": "LY", "tchadinfos_td": "TD", "lepays_td": "TD"}

# titres réels du flux d'Eye Radio lu le 24/12/2026, plus deux titres de sûreté simulés
EYE = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Eye Radio</title>
<item><title>Cattle raiders kill five in Lakes State</title>
<link>https://www.eyeradio.org/a1</link><pubDate>Wed, 23 Dec 2026 16:00:00 +0000</pubDate>
<description>&lt;p&gt;The attackers drove away hundreds of cattle from Cueibet county on Tuesday night.&lt;/p&gt;</description></item>
<item><title>SSPDF, SPLA-IO clash in Upper Nile, dozens killed</title>
<link>https://www.eyeradio.org/a2</link><pubDate>Wed, 23 Dec 2026 15:30:00 +0000</pubDate></item>
<item><title>AU–IGAD–UN Taskforce sets five priorities for South Sudan’s peace process and elections</title>
<link>https://www.eyeradio.org/a3</link><pubDate>Wed, 23 Dec 2026 14:24:50 +0000</pubDate></item>
<item><title>OPINION: Beyond Crisis Management: How South Sudan Can Break the Cycle</title>
<link>https://www.eyeradio.org/a4</link><pubDate>Wed, 23 Dec 2026 15:14:51 +0000</pubDate></item>
</channel></rss>""".encode()

# titres réels de Tchadinfos lus le 24/12/2026, plus un conflit agriculteurs-éleveurs simulé
TCHAD = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Tchadinfos</title>
<item><title>Conflit agriculteurs-éleveurs : 12 morts dans le Mandoul</title>
<link>https://tchadinfos.com/a1</link><pubDate>Wed, 23 Dec 2026 10:00:00 +0000</pubDate></item>
<item><title>Lac : Boko Haram attaque une position de l'armée, 20 soldats tués</title>
<link>https://tchadinfos.com/a2</link><pubDate>Wed, 23 Dec 2026 09:30:00 +0000</pubDate></item>
<item><title>Salamat : un homme assassiné sur le chemin de son champ, un suspect arrêté</title>
<link>https://tchadinfos.com/a3</link><pubDate>Wed, 23 Dec 2026 07:30:11 +0000</pubDate></item>
<item><title>Football scolaire U15 : le Tchad champion de la zone UNIFFAC</title>
<link>https://tchadinfos.com/a4</link><pubDate>Tue, 22 Dec 2026 20:38:40 +0000</pubDate></item>
</channel></rss>""".encode()

# forme réelle du flux de LANA (dates sans fuseau, à l'heure de Tripoli), titres simulés
LANA = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>وكالة الأنباء الليبية</title>
<item><title>مقتل 3 أشخاص في اشتباكات مسلحة بالزاوية</title>
<link>https://lana.gov.ly/post.php?lang=ar&amp;id=1</link><pubDate>2026-12-24 03:30:00</pubDate>
<description>ليبيا/الزاوية/اشتباكات</description></item>
<item><title>لاتسيو يفوز بكأس السوبر الإيطالي</title>
<link>https://lana.gov.ly/post.php?lang=ar&amp;id=2</link><pubDate>2026-12-23 00:03:35</pubDate></item>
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


def kept(c):
    out = []
    for p in c.press:
        cat, _ = press.classify(p["title"])
        if cat and press.is_event(p["title"], cat):
            out.append(p["title"])
    return out


def test_flux_declares():
    s = sources()
    for sid, iso in NOUVEAUX.items():
        cfg = s[sid]
        assert (cfg["enabled"] or cfg.get("_disabled")) and cfg["type"] == "rss" and cfg["url"].startswith("https://"), sid
        assert cfg.get("country") == iso and cfg["filter"] == "security" and cfg["reliability"] in "BC", sid
        assert "robots.txt" in cfg["license"] and "aucun texte d'article" in cfg["license"], sid
        assert "v0.188" in cfg["_comment"] and "lu le 24/12/2026" in cfg["_comment"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and (x.get("enabled") or x.get("_disabled")))
              for iso in ("SS", "LY", "TD")}
    assert actifs["SS"] >= 3 and actifs["LY"] >= 3 and actifs["TD"] >= 2, actifs


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_soudan_du_sud_razzias_et_affrontements_sur_la_carte():
    c = run(sources()["eyeradio_ss"], EYE)
    assert len(c.press) == 4 and all(p["country_hint"] == "SS" for p in c.press)
    assert kept(c) == ["Cattle raiders kill five in Lakes State", "SSPDF, SPLA-IO clash in Upper Nile, dozens killed"]
    assert c.press[0]["snippet"].startswith("The attackers drove away")


def test_tchad_conflits_et_boko_haram_sur_la_carte():
    c = run(sources()["tchadinfos_td"], TCHAD)
    assert all(p["country_hint"] == "TD" for p in c.press)
    # le meurtre isolé reste un fait divers hors carte
    assert kept(c) == ["Conflit agriculteurs-éleveurs : 12 morts dans le Mandoul",
                       "Lac : Boko Haram attaque une position de l'armée, 20 soldats tués"]


def test_lana_dates_sans_fuseau_ramenees_en_utc():
    cfg = sources()["lana_ly"]
    assert cfg["utc_offset"] == 2
    c = run(cfg, LANA)
    assert c.press[0]["date"] == datetime(2026, 12, 24, 1, 30, tzinfo=timezone.utc)   # 3 h 30 à Tripoli
    assert c.press[0]["date"] <= NOW
    assert kept(c) == ["مقتل 3 أشخاص في اشتباكات مسلحة بالزاوية"]


def test_date_avec_fuseau_jamais_decalee():
    cfg = dict(sources()["lana_ly"], url="https://exemple.test/rss")
    feed = (b'<rss version="2.0"><channel><item><title>Clashes in Tripoli leave 3 dead</title><link>https://x/1</link>'
            b'<pubDate>Wed, 23 Dec 2026 10:00:00 +0000</pubDate></item></channel></rss>')
    c = run(cfg, feed)
    assert c.press[0]["date"] == datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc)


def test_mots_soudan_du_sud_sans_faux_positifs():
    graves = ["Armed youth attack Tonj county headquarters", "White Army fighters attack Nasir barracks",
              "Intercommunal violence leaves 30 dead in Jonglei", "Vol de bétail : deux éleveurs tués au Batha"]
    for t in graves:
        cat, _ = press.classify(t)
        assert cat and press.is_event(t, cat), t
    calmes = ["SSPDF officer promoted to brigadier general", "Cattle raiding season: chiefs call for dialogue",
              "Armed youth sports tournament opens in Juba", "Cattle raiders arrested in Rumbek",
              "Conflit intercommunautaire : réunion de réconciliation à Abéché"]
    for t in calmes:
        cat, _ = press.classify(t)
        assert not (cat and press.is_event(t, cat)), t
