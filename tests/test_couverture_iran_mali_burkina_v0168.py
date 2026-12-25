"""Séance autonome du 21 décembre 2026, 12 h 36 (v0.168) : couverture pilotée. Les 3 pays suivis les moins couverts
du tableau du 20/12 (Iran, Mali, Burkina Faso) reçoivent 11 flux RSS directs ; le tri de la presse lit mieux le persan
(tués, blessés, bombe, explosion). Aucun accès réseau : réponses simulées."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from veille import press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 21, 12, 36, tzinfo=timezone.utc)
NOUVEAUX = {"burkina24": "BF", "faso7": "BF", "studio_yafa": "BF", "le_pays_bf": "BF", "minute_bf": "BF",
            "libreinfo_bf": "BF", "bamada": "ML", "mali_tribune": "ML", "iranwire_en": "IR", "iranintl_fa": "IR",
            "amwaj": "IR"}

BURKINA = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Burkina24</title>
<item><title>Attaque terroriste à Djibo : une vingtaine de soldats tués</title>
<link>https://burkina24.com/2026/12/20/attaque-djibo/</link><pubDate>Sun, 20 Dec 2026 19:46:14 +0000</pubDate>
<description>&lt;p&gt;Des hommes armés ont attaqué un détachement militaire dans la matinée de dimanche, selon des sources locales.&lt;/p&gt;</description></item>
<item><title>Faso Loto 5/90 BARKA : résultats du tirage</title>
<link>https://burkina24.com/2026/12/20/loto/</link><pubDate>Sun, 20 Dec 2026 18:00:00 +0000</pubDate></item>
<item><title>Gaoua : les dolotières confrontées aux difficultés d'accès au bois de chauffe</title>
<link>https://burkina24.com/2026/12/21/gaoua/</link><pubDate>Mon, 21 Dec 2026 09:50:20 +0000</pubDate></item>
<item><title>Volleyball : le championnat national reprend</title>
<link>https://burkina24.com/2026/12/20/volley/</link><pubDate>Sun, 20 Dec 2026 17:32:00 +0000</pubDate></item>
</channel></rss>""".encode()

IRAN_FA = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Iran International</title>
<item><title>انفجار در بندرعباس؛ ۱۲ نفر کشته شدند</title>
<link>https://www.iranintl.com/fa/202612210001</link><pubDate>Mon, 21 Dec 2026 01:39:42 GMT</pubDate></item>
<item><title>تیراندازی در ایرانشهر؛ دو مأمور پلیس زخمی شدند</title>
<link>https://www.iranintl.com/fa/202612210002</link><pubDate>Mon, 21 Dec 2026 01:20:00 GMT</pubDate></item>
<item><title>جنگ اقتصادی آمریکا و چین</title>
<link>https://www.iranintl.com/fa/202612210003</link><pubDate>Mon, 21 Dec 2026 01:00:00 GMT</pubDate></item>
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


def test_flux_declares():
    s = sources()
    for sid, iso in NOUVEAUX.items():
        cfg = s[sid]
        assert (cfg["enabled"] or cfg.get("_disabled")) and cfg["type"] == "rss" and cfg["url"].startswith("https://"), sid
        assert cfg["country"] == iso and cfg["filter"] == "security" and cfg["reliability"] in "BC", sid
        assert "robots.txt" in cfg["license"] and "aucun texte d'article" in cfg["license"], sid
        assert "v0.168" in cfg["_comment"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))   # aucune adresse en double
    # chaque pays du tableau de couverture a désormais au moins 4 flux directs
    for iso in ("IR", "ML", "BF"):
        assert sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and (x.get("enabled") or x.get("_disabled"))) >= 4


def test_licences_traduites():
    en = json.loads((ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8"))
    flat = json.dumps(en, ensure_ascii=False)
    for sid in NOUVEAUX:
        assert json.dumps(sources()[sid]["license"], ensure_ascii=False) in flat, sid


def test_canal_telegram_iranwire_retire():
    # @iranwire n'était pas IranWire (agrégateur « Khabarkhan ») : IranWire est lu par son flux RSS
    assert "iranwire" not in {c["name"] for c in sources()["telegram"]["channels"]}


def test_burkina_seuls_les_titres_de_surete_vont_a_la_presse():
    cfg = sources()["burkina24"]
    c = run(cfg, BURKINA)
    assert len(c.press) == 4 and c.news == [] and c.econ == []   # le connecteur transmet, le tri de la presse choisit
    kept = [p for p in c.press if press.classify(p["title"])[0] and press.is_event(p["title"], press.classify(p["title"])[0])]
    assert [p["title"] for p in kept] == ["Attaque terroriste à Djibo : une vingtaine de soldats tués"]
    first = kept[0]
    assert first["country_hint"] == "BF" and first["site"] == "burkina24.com" and first["snippet"].startswith("Des hommes armés")


def test_iran_persan_incidents_reconnus():
    cfg = sources()["iranintl_fa"]
    c = run(cfg, IRAN_FA)
    res = {p["title"]: press.classify(p["title"]) for p in c.press}
    assert all(p["country_hint"] == "IR" and p["lang"] == "fa" for p in c.press)
    assert res["انفجار در بندرعباس؛ ۱۲ نفر کشته شدند"] == ("infrastructure", 3)   # 12 morts : bilan lu en chiffres persans
    assert res["تیراندازی در ایرانشهر؛ دو مأمور پلیس زخمی شدند"][0] == "attack"
    assert res["جنگ اقتصادی آمریکا و چین"] == (None, None)                        # « guerre économique » : pas un incident


@pytest.mark.parametrize("title,cat", [
    ("انفجار بمب در زاهدان", "attack"),                      # bombe : intention affichée
    ("3 کشته در درگیری مسلحانه در سراوان", "armed_conflict"),  # 3 tués dans un affrontement armé
    ("حمله مسلحانه در زاهدان؛ ۵ نفر کشته شدند", "attack"),
])
def test_persan_vocabulaire_de_violence(title, cat):
    got, _ = press.classify(title)
    assert got == cat and press.is_event(title, got)


@pytest.mark.parametrize("title", [
    "کشتی نفتکش در تنگه هرمز توقیف شد",   # « کشتی » (navire) n'est pas « کشته » (tué)
    "انفجار جمعیتی",                        # explosion démographique
    "انفجار الأسعار في مصر",                # arabe : flambée des prix
    "درگیری لفظی در مجلس",                  # dispute verbale au Parlement
])
def test_persan_pas_de_faux_incident(title):
    assert press.classify(title) == (None, None)
