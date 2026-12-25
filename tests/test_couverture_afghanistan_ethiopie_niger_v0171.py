"""Séance autonome du 22 décembre 2026, 12 h 36 (v0.171) : couverture pilotée, 6e, 7e et 10e pays du tableau de
couverture du 20/12 (Afghanistan, Éthiopie, Niger). 12 flux RSS directs et 1 canal Telegram ; le tri de la presse lit
les groupes armés d'Éthiopie et d'Afghanistan, l'amharique (tués, morts, bilans chiffrés) et l'oromo. Aucun accès
réseau : réponses simulées."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from veille import langs, press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 22, 12, 36, tzinfo=timezone.utc)
NOUVEAUX = {"pajhwok": "AF", "amu_tv": "AF", "rukhshana": "AF", "zan_times": "AF", "bbc_pashto": None,
            "ethiopia_insight": "ET", "zehabesha": "ET", "reporter_et": "ET", "bbc_amharic": None,
            "bbc_afaanoromoo": None, "air_info": "NE", "bbc_hausa": None}

AMU = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Amu TV</title>
<item><title>Taliban fighters kill two former soldiers in Panjshir</title>
<link>https://amu.tv/123456/</link><pubDate>Tue, 22 Dec 2026 07:10:00 +0000</pubDate>
<description>&lt;p&gt;Local sources said the two men were detained and shot on Monday night.&lt;/p&gt;</description></item>
<item><title>ISKP claims suicide bombing in Kabul, 6 dead</title>
<link>https://amu.tv/123457/</link><pubDate>Tue, 22 Dec 2026 05:00:00 +0000</pubDate></item>
<item><title>Taliban fighters celebrate anniversary of takeover in Kabul</title>
<link>https://amu.tv/123458/</link><pubDate>Mon, 21 Dec 2026 15:00:00 +0000</pubDate></item>
<item><title>Afghanistan beat Ireland in T20 series opener</title>
<link>https://amu.tv/123459/</link><pubDate>Mon, 21 Dec 2026 12:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

BBC_AM = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>BBC News አማርኛ</title>
<item><title>በአማራ ክልል በተፈጸመ ጥቃት 15 ሰዎች ተገደሉ</title>
<link>https://www.bbc.com/amharic/articles/c000000001</link><pubDate>Tue, 22 Dec 2026 08:00:00 GMT</pubDate></item>
<item><title>በኦሮሚያ ክልል የታጠቁ ኃይሎች 20 ሰዎችን ገደሉ</title>
<link>https://www.bbc.com/amharic/articles/c000000002</link><pubDate>Tue, 22 Dec 2026 06:00:00 GMT</pubDate></item>
<item><title>የኢትዮጵያ እግር ኳስ ቡድን አሸነፈ</title>
<link>https://www.bbc.com/amharic/articles/c000000003</link><pubDate>Mon, 21 Dec 2026 18:00:00 GMT</pubDate></item>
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
        assert cfg.get("country") == iso and cfg["filter"] == "security" and cfg["reliability"] in "BCD", sid
        assert "robots.txt" in cfg["license"] and "aucun texte d'article" in cfg["license"], sid
        assert "v0.171" in cfg["_comment"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and (x.get("enabled") or x.get("_disabled")))
              for iso in ("AF", "ET", "NE")}
    assert actifs["AF"] >= 7 and actifs["ET"] >= 4 and actifs["NE"] >= 2, actifs


def test_canal_telegram_borkena():
    tg = sources()["telegram"]["channels"]
    names = [c["name"] for c in tg]
    assert names.count("borkena") == 1
    ch = next(c for c in tg if c["name"] == "borkena")
    assert ch["country"] == "ET" and ch["reliability"] == "D" and "candidate" not in ch


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_afghanistan_groupes_armes_sur_la_carte():
    c = run(sources()["amu_tv"], AMU)
    assert len(c.press) == 4 and all(p["country_hint"] == "AF" for p in c.press)
    # la célébration et le cricket restent hors carte
    assert kept(c) == ["Taliban fighters kill two former soldiers in Panjshir", "ISKP claims suicide bombing in Kabul, 6 dead"]
    assert c.press[0]["snippet"].startswith("Local sources said")


def test_amharique_bilans_lus():
    c = run(sources()["bbc_amharic"], BBC_AM)
    assert all(p["country_hint"] is None for p in c.press)
    assert kept(c) == ["በአማራ ክልል በተፈጸመ ጥቃት 15 ሰዎች ተገደሉ", "በኦሮሚያ ክልል የታጠቁ ኃይሎች 20 ሰዎችን ገደሉ"]
    assert press.classify("በአማራ ክልል በተፈጸመ ጥቃት 15 ሰዎች ተገደሉ") == ("attack", 3)          # 15 morts : gravité 3
    assert press.classify("በኦሮሚያ ክልል የታጠቁ ኃይሎች 20 ሰዎችን ገደሉ") == ("armed_conflict", 3)


def test_oromo_langue_du_tri():
    assert "om" in langs.LANGS
    from veille.connectors import gnews, outlets
    assert gnews.TERMS["security"]["om"] and outlets.LANG_EDITION["om"] in gnews.EDITIONS


@pytest.mark.parametrize("title,cat", [
    ("OLA fighters abduct passengers on Addis-Nekemte road", "armed_conflict"),
    ("Fano militia seizes town in North Wollo after heavy fighting", "armed_conflict"),
    ("Oromo Liberation Army attack kills 9 in West Shewa", "armed_conflict"),
    ("National Resistance Front says it attacked Taliban outpost in Andarab", "armed_conflict"),
    ("ISKP claims suicide bombing in Kabul, 6 dead", "terrorism"),
    ("የፋኖ ታጣቂዎች በጎንደር 7 ሰዎች ገደሉ", "armed_conflict"),
    ("Haleellaa Oromiyaa keessatti raawwateen namoonni 10 ajjeefaman", "attack"),
    ("Lolaa Baalee keessatti namoonni 5 du'an", "flood"),
    ("Hiriira mormii Finfinnee keessatti geggeeffame", "unrest"),
    ("په کابل کې د چاودنې له امله ۵ تنه ووژل شول", "attack"),
    ("'Yan bindiga sun kashe mutum 30 a jihar Zamfara", "attack"),
    ("Agadez : des bandits armés enlèvent trois commerçants", "attack"),
])
def test_incidents_lus(title, cat):
    got, _ = press.classify(title)
    assert got == cat and press.is_event(title, got), title


@pytest.mark.parametrize("title", [
    "Fano: incidente stradale sulla statale, due feriti",        # Fano, ville italienne
    "TPLF and federal government hold talks in Mekelle",
    "Taliban fighters celebrate anniversary of takeover in Kabul",
    "የኢትዮጵያ እግር ኳስ ቡድን አሸነፈ",                                # football
    "Kubbaa miillaa: Itoophiyaan Keeniyaa moo'atte",              # football en oromo
    "በአዲስ አበባ የትራፊክ አደጋ 8 ሰዎች ሞቱ",                            # accident de la route : hors carte, comme ailleurs
])
def test_hors_carte(title):
    cat, _ = press.classify(title)
    assert not (cat and press.is_event(title, cat)), title


def test_bilans_amhariques_dans_casualty_toll():
    t = press.norm("በአማራ ክልል ግጭት 12 ሰዎች ተገደሉ 30 ቆሰሉ")
    assert press.casualty_toll(t, dead_only=True) == 12 and press.casualty_toll(t) == 30
    assert press.casualty_toll(press.norm("በ2026 ዓ.ም. ሪፖርት ወጣ")) == 0
