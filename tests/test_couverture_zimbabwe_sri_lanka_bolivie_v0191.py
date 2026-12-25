"""Séance autonome du 25 décembre 2026, 12 h 36 (v0.191) : couverture pilotée Zimbabwe, Sri Lanka et Bolivie (aucun
flux direct le 25/12). 10 flux RSS directs ; le tri de la presse lit les embuscades contre la police et l'armée
(« Emboscada a policías en el Chapare »), les prises de terres armées de Bolivie (« avasalladores armados »), les heurts
avec la police et les « cachorros de dinamita » des mineurs, et en tamoul les attaques au sabre de Jaffna
(« வாள்வெட்டு ») et les fusillades (« துப்பாக்கிச் சூட்டில் »). « Emboscada » et « ambush » seuls restent hors carte
(sport, politique, cinéma). Aucun accès réseau : réponses simulées (titres de forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 25, 12, 36, tzinfo=timezone.utc)
NOUVEAUX = {"dailynews_zw": "ZW", "chat263_zw": "ZW", "allafrica_zw": "ZW", "adaderana_lk": "LK",
            "economynext_lk": "LK", "dailynews_lk": "LK", "island_lk": "LK", "uthayan_lk": "LK",
            "lostiempos_bo": "BO", "eju_bo": "BO"}

LOS_TIEMPOS = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Los Tiempos</title>
<item><title>Emboscada a policías en el Chapare deja tres muertos</title>
<link>https://www.lostiempos.com/a1</link><pubDate>Fri, 25 Dec 2026 06:00:00 -0400</pubDate>
<description>Los efectivos fueron atacados durante un operativo.</description></item>
<item><title>Cocaleros se enfrentan con policías en Yungas; hay 5 heridos</title>
<link>https://www.lostiempos.com/a2</link><pubDate>Fri, 25 Dec 2026 05:00:00 -0400</pubDate></item>
<item><title>Bolívar tiende una emboscada a The Strongest y gana 3-1</title>
<link>https://www.lostiempos.com/a3</link><pubDate>Thu, 24 Dec 2026 22:00:00 -0400</pubDate></item>
<item><title>Cochabamba celebra la Nochebuena con ferias navideñas</title>
<link>https://www.lostiempos.com/a4</link><pubDate>Thu, 24 Dec 2026 21:00:00 -0400</pubDate></item>
</channel></rss>""".encode()

UTHAYAN = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Uthayan</title>
<item><title>யாழ்ப்பாணத்தில் வாள்வெட்டு; இருவர் படுகாயம்</title>
<link>https://newuthayan.com/a1</link><pubDate>Fri, 25 Dec 2026 08:00:00 +0530</pubDate></item>
<item><title>துப்பாக்கிச் சூட்டில் ஒருவர் உயிரிழப்பு</title>
<link>https://newuthayan.com/a2</link><pubDate>Fri, 25 Dec 2026 07:00:00 +0530</pubDate></item>
<item><title>யாழில் கிரிக்கெட் போட்டி</title>
<link>https://newuthayan.com/a3</link><pubDate>Thu, 24 Dec 2026 20:00:00 +0530</pubDate></item>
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
        assert "v0.191" in cfg["_comment"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and (x.get("enabled") or x.get("_disabled")))
              for iso in ("ZW", "LK", "BO")}
    assert actifs["ZW"] >= 3 and actifs["LK"] >= 5 and actifs["BO"] >= 2, actifs


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_bolivie_embuscade_et_heurts_sur_la_carte():
    c = run(sources()["lostiempos_bo"], LOS_TIEMPOS)
    assert len(c.press) == 4 and all(p["country_hint"] == "BO" for p in c.press)
    # le football (« tiende una emboscada a The Strongest ») et les fêtes restent hors carte
    assert kept(c) == ["Emboscada a policías en el Chapare deja tres muertos",
                       "Cocaleros se enfrentan con policías en Yungas; hay 5 heridos"]


def test_sri_lanka_tamoul_sabre_et_fusillade():
    c = run(sources()["uthayan_lk"], UTHAYAN)
    assert all(p["country_hint"] == "LK" for p in c.press)
    assert kept(c) == ["யாழ்ப்பாணத்தில் வாள்வெட்டு; இருவர் படுகாயம்", "துப்பாக்கிச் சூட்டில் ஒருவர் உயிரிழப்பு"]


def test_tri_bolivie():
    assert event("Avasalladores armados toman predio y hieren a dos policías en San Julián") == "attack"
    assert event("Tres militares mueren en una emboscada en el trópico de Cochabamba") == "attack"
    assert event("Mineros detonan cachorros de dinamita frente a la Plaza Murillo") == "unrest"
    assert event("Enfrentamiento entre mineros y policías deja dos muertos en Llallagua") == "armed_conflict"


def test_tri_sri_lanka_et_zimbabwe():
    assert event("Two killed in shooting at Kotahena; underworld gang suspected") == "attack"
    assert event("Police ambushed in Chapare, two officers killed") == "attack"
    assert event("Armed men ambush on convoy kills four in Manicaland") == "attack"
    assert event("Machete gang kills two artisanal miners in Kwekwe") == "crime"
    assert event("Cholera outbreak: 15 dead in Harare") == "health"


def test_tri_faux_sens_ecartes():
    # « emboscada » et « ambush » seuls : sport, politique, marketing, cinéma
    for t in ["Ambush marketing: brands at the World Cup", "La emboscada de la oposición en la Asamblea Legislativa",
              "Bolívar tiende una emboscada a The Strongest y gana 3-1", "Ambushed: the inside story of a political betrayal",
              "Netflix estrena Emboscada, thriller de acción", "The Strongest se enfrenta a Bolívar en el clásico",
              "Highlanders ambush Dynamos in Bulawayo derby", "Sri Lanka cricket team wins series against Pakistan"]:
        assert event(t) is None, t
