"""Séance autonome du 22 décembre 2026, 2 h 36 (v0.170) : couverture pilotée, 4e et 5e pays du tableau de couverture
(Cameroun, Chine). 9 flux RSS directs ; le tri de la presse lit la crise anglophone du Cameroun (« Separatist fighters »,
« Amba boys », « abduct ») et les bilans en chinois (« 5人死亡 », « 12名矿工遇难 »). Aucun accès réseau : réponses
simulées."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from veille import press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 22, 2, 36, tzinfo=timezone.utc)
NOUVEAUX = {"mimi_mefo": "CM", "cna_cameroon": "CM", "journal_du_cameroun": "CM", "lebledparle_en": "CM",
            "china_digital_times": "CN", "sixth_tone": "CN", "bbc_zhongwen": None, "rfi_cn": None, "hkfp": "HK"}

MIMI = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Mimi Mefo Info</title>
<item><title>Separatist fighters kill businessman and teacher in Bambili</title>
<link>https://mimimefoinfos.com/separatist-fighters-kill-businessman-and-teacher-in-bambili/</link>
<pubDate>Mon, 21 Dec 2026 18:12:00 +0000</pubDate>
<description>&lt;p&gt;The two men were shot dead on Sunday evening, according to residents.&lt;/p&gt;</description></item>
<item><title>Amba fighters abduct 10 students in Bamenda</title>
<link>https://mimimefoinfos.com/amba-fighters-abduct-10-students-in-bamenda/</link>
<pubDate>Mon, 21 Dec 2026 15:00:00 +0000</pubDate></item>
<item><title>Cameroon: Separatists accuse government of kidnapping journalist as 'counter liberation operation'</title>
<link>https://mimimefoinfos.com/separatists-accuse-government/</link><pubDate>Mon, 21 Dec 2026 12:00:00 +0000</pubDate></item>
<item><title>Indomitable Lions: Brys names squad for AFCON</title>
<link>https://mimimefoinfos.com/indomitable-lions-squad/</link><pubDate>Mon, 21 Dec 2026 10:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

BBC_ZH = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>BBC News 中文</title>
<item><title>新疆報告三例MERS 一人死亡 我們都知道甚麼</title>
<link>https://www.bbc.com/zhongwen/trad/chinese-news-00000001</link><pubDate>Mon, 21 Dec 2026 11:00:00 GMT</pubDate></item>
<item><title>山西一煤礦發生瓦斯爆炸 12名礦工遇難</title>
<link>https://www.bbc.com/zhongwen/trad/chinese-news-00000002</link><pubDate>Mon, 21 Dec 2026 09:00:00 GMT</pubDate></item>
<item><title>從農民工到零零後派對：「殺馬特」為何在中國重新流行？</title>
<link>https://www.bbc.com/zhongwen/trad/chinese-news-00000003</link><pubDate>Sun, 20 Dec 2026 09:00:00 GMT</pubDate></item>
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
        assert "v0.170" in cfg["_comment"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    # le Cameroun, qui n'avait aucune source propre, a désormais 4 flux directs ; la Chine 2 (+ 2 services en chinois)
    assert sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == "CM" and (x.get("enabled") or x.get("_disabled"))) >= 4
    assert sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == "CN" and (x.get("enabled") or x.get("_disabled"))) >= 2


def test_licences_traduites():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    json.loads(flat)
    for sid in NOUVEAUX:
        assert json.dumps(sources()[sid]["license"], ensure_ascii=False) in flat, sid


def test_registre_des_licences_a_jour():
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        assert not sources()[sid]["enabled"] or sources()[sid]["name"] in reg, sid   # une source désactivée sort du registre


def test_cameroun_attaques_separatistes_sur_la_carte():
    c = run(sources()["mimi_mefo"], MIMI)
    assert len(c.press) == 4 and all(p["country_hint"] == "CM" for p in c.press)
    assert kept(c) == ["Separatist fighters kill businessman and teacher in Bambili",
                       "Amba fighters abduct 10 students in Bamenda"]   # la déclaration et le football restent hors carte
    assert c.press[0]["snippet"].startswith("The two men were shot dead")


def test_chinois_bilans_lus():
    c = run(sources()["bbc_zhongwen"], BBC_ZH)
    assert all(p["country_hint"] is None and p["lang"] == "zh" for p in c.press)
    assert press.classify("山西一煤礦發生瓦斯爆炸 12名礦工遇難") == ("infrastructure", 3)   # 12 morts : gravité 3
    assert kept(c) == ["山西一煤礦發生瓦斯爆炸 12名礦工遇難"]


@pytest.mark.parametrize("title,cat", [
    ("Separatist fighters kill businessman and teacher in Bambili", "armed_conflict"),
    ("Bamenda: No casualties reported in Separatist bomb blast", "armed_conflict"),
    ("Ambazonia fighters ambush military convoy", "armed_conflict"),
    ("Separatists abduct 15 passengers on Bamenda-Bali road", "armed_conflict"),
    ("Des séparatistes armés tuent deux gendarmes à Bamenda", "armed_conflict"),
    ("四川宜宾化工厂爆炸 已造成5人死亡", "infrastructure"),        # explosion d'usine chimique, 5 morts
    ("江苏一化工厂爆炸致15人死亡 30人受伤", "infrastructure"),
    ("广东深圳发生持刀伤人事件 3人受伤", "attack"),
])
def test_incidents_reconnus(title, cat):
    got, _ = press.classify(title)
    assert got == cat and press.is_event(title, got)


@pytest.mark.parametrize("title", [
    "Catalan separatists rally in Barcelona",        # « séparatistes » seuls : pas un groupe armé
    "Separatist party wins regional election",
    "广州一小区发生燃气爆炸",                          # explosion de gaz domestique sans victime
    "春节鞭炮爆炸 2人受伤",                            # pétards
    "2026年中国经济增长5%",                            # une année n'est pas un bilan
    "北京举行新年音乐会",
])
def test_pas_de_faux_incident(title):
    cat, _ = press.classify(title)
    assert cat is None or not press.is_event(title, cat)


def test_manifestation_separatiste_reste_une_manifestation():
    assert press.classify("Thousands of Catalan separatists protest in Barcelona")[0] == "unrest"


def test_bilans_chinois():
    t = press.norm("江苏一化工厂爆炸致15人死亡 30人受伤")
    assert press.casualty_toll(t, dead_only=True) == 15 and press.casualty_toll(t) == 30
    assert press.casualty_toll(press.norm("2026年中国经济增长5%")) == 0
