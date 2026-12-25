"""Séance autonome du 25 décembre 2026, 2 h 36 (v0.190) : couverture pilotée Ouganda, Tanzanie et Indonésie (aucun
flux direct le 25/12). 12 flux RSS directs et le canal Telegram officiel du Daily Monitor ; le tri de la presse lit les
attaques des groupes armés de Papouasie (KKB, TPNPB), les explosions à la bombe et les bilans en indonésien, les
razzias des guerriers karimojong (Ouganda) et les bilans en swahili (« Watu watano wauawa »). « mlipuko » (swahili)
veut dire explosion OU flambée épidémique : une flambée de choléra reste un fait de santé.
Aucun accès réseau : réponses simulées (titres de forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 25, 2, 36, tzinfo=timezone.utc)
NOUVEAUX = {"nilepost_ug": "UG", "ankoletimes_ug": "UG", "watchdog_ug": "UG", "allafrica_ug": "UG",
            "thecitizen_tz": "TZ", "mwananchi_tz": "TZ", "allafrica_tz": "TZ", "antara_en": "ID",
            "detiknews_id": "ID", "jpnn_id": "ID", "jpnn_papua": "ID", "waspada_id": "ID"}

PAPUA = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>JPNN Papua</title>
<item><title>KKB tembak mati dua prajurit TNI di Intan Jaya</title>
<link>https://papua.jpnn.com/a1</link><pubDate>Fri, 25 Dec 2026 01:00:00 +0900</pubDate>
<description>Kedua prajurit diserang saat berpatroli.</description></item>
<item><title>Kontak tembak TNI dan TPNPB di Puncak, satu warga terluka</title>
<link>https://papua.jpnn.com/a2</link><pubDate>Fri, 25 Dec 2026 00:30:00 +0900</pubDate></item>
<item><title>Persipura menang 2-0 atas Persija</title>
<link>https://papua.jpnn.com/a3</link><pubDate>Thu, 24 Dec 2026 22:00:00 +0900</pubDate></item>
<item><title>Gereja di Jayapura siap gelar misa Natal</title>
<link>https://papua.jpnn.com/a4</link><pubDate>Thu, 24 Dec 2026 21:00:00 +0900</pubDate></item>
</channel></rss>""".encode()

MWANANCHI = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Mwananchi</title>
<item><title>Watu watano wauawa katika shambulio Kibiti</title>
<link>https://www.mwananchi.co.tz/a1</link><pubDate>Thu, 24 Dec 2026 20:00:00 +0300</pubDate></item>
<item><title>Mlipuko wa kipindupindu waua watu 6 Mwanza</title>
<link>https://www.mwananchi.co.tz/a2</link><pubDate>Thu, 24 Dec 2026 19:00:00 +0300</pubDate></item>
<item><title>Mafuriko yaua watu 10 Dar es Salaam</title>
<link>https://www.mwananchi.co.tz/a3</link><pubDate>Thu, 24 Dec 2026 18:00:00 +0300</pubDate></item>
<item><title>Simba SC yaichapa Yanga 2-1</title>
<link>https://www.mwananchi.co.tz/a4</link><pubDate>Thu, 24 Dec 2026 17:00:00 +0300</pubDate></item>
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


def test_flux_declares():
    s = sources()
    for sid, iso in NOUVEAUX.items():
        cfg = s[sid]
        assert (cfg["enabled"] or cfg.get("_disabled")) and cfg["type"] == "rss" and cfg["url"].startswith("https://"), sid
        assert cfg.get("country") == iso and cfg["filter"] == "security" and cfg["reliability"] in "BC", sid
        assert "robots.txt" in cfg["license"] and "aucun texte d'article" in cfg["license"], sid
        assert "v0.190" in cfg["_comment"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and (x.get("enabled") or x.get("_disabled")))
              for iso in ("UG", "TZ", "ID")}
    assert actifs["UG"] >= 4 and actifs["TZ"] >= 3 and actifs["ID"] >= 5, actifs


def test_canal_telegram_daily_monitor():
    tg = sources()["telegram"]["channels"]
    assert [c["name"] for c in tg].count("DailyMonitor") == 1
    ch = next(c for c in tg if c["name"] == "DailyMonitor")
    assert ch["country"] == "UG" and ch["reliability"] == "B" and "candidate" not in ch


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_papouasie_attaques_sur_la_carte():
    c = run(sources()["jpnn_papua"], PAPUA)
    assert len(c.press) == 4 and all(p["country_hint"] == "ID" for p in c.press)
    # le football et la messe de Noël restent hors carte
    assert kept(c) == ["KKB tembak mati dua prajurit TNI di Intan Jaya",
                       "Kontak tembak TNI dan TPNPB di Puncak, satu warga terluka"]


def test_tanzanie_swahili_attaque_cholera_inondation():
    c = run(sources()["mwananchi_tz"], MWANANCHI)
    assert all(p["country_hint"] == "TZ" for p in c.press)
    assert kept(c) == ["Watu watano wauawa katika shambulio Kibiti", "Mlipuko wa kipindupindu waua watu 6 Mwanza",
                       "Mafuriko yaua watu 10 Dar es Salaam"]
    assert event("Mlipuko wa kipindupindu waua watu 6 Mwanza") == "health"   # flambée, pas explosion


def test_tri_indonesie():
    assert event("Ledakan bom di Makassar, tiga orang tewas") == "attack"
    assert event("KKB serang pos TNI di Puncak, satu prajurit gugur") == "armed_conflict"
    assert event("Bentrok antarwarga di Maluku, 4 orang tewas") == "armed_conflict"
    assert press.casualty_toll(press.norm("Ledakan bom di Makassar, tiga orang tewas"), dead_only=True) == 3


def test_tri_ouganda():
    assert event("Karimojong warriors raid kraal, two dead") == "attack"
    assert event("ADF rebels kill 12 in attack on village in Kasese") == "armed_conflict"


def test_tri_faux_sens_ecartes():
    # prénoms et noms propres (« Luka », « Dua Lipa », « Kumi Naidoo »), sport, annonces, « bom dia » portugais,
    # « Warriors » (basket), une visite officielle à une caserne, un marché de Noël
    for t in ["Luka Modric scores twice as Real Madrid win", "Dua Lipa announces world tour",
              "Kumi Naidoo to speak at climate summit", "Simba SC yaua Yanga 3-0", "Golden State Warriors raid Lakers",
              "Bom dia, Brasil: as notícias desta quinta", "Prabowo kunjungi markas TNI di Jakarta",
              "Pasar murah digelar di Medan jelang Natal", "Kapolri: KKB harus ditumpas"]:
        assert event(t) is None, t
    # « Lima » n'est pas un nombre indonésien ici : le bilan reste 3
    assert press.casualty_toll(press.norm("Lima: 3 muertos en balacera"), dead_only=True) == 3
