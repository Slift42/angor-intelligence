"""Séance autonome du 23 décembre 2026, 2 h 36 (v0.186) : couverture pilotée Pakistan (suite du tableau de couverture
du 20/12), Nigeria et Haïti (pays à risque élevé lus par 1 et 0 flux directs). 14 flux RSS directs et 1 canal
Telegram ; le tri de la presse lit les bandits et l'ISWAP du Nigeria, les coalitions de gangs d'Haïti, et en ourdou
les agents tués (« شہید »), les attaques de drone et les bilans chiffrés. Aucun accès réseau : réponses simulées."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from veille import press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 23, 2, 36, tzinfo=timezone.utc)
NOUVEAUX = {"tribune_pk": "PK", "dawn_balochistan": "PK", "frontier_post": "PK", "independent_urdu": "PK",
            "arabnews_pk": "PK", "vanguard_ng": "NG", "dailypost_ng": "NG", "channelstv_ng": "NG", "guardian_ng": "NG",
            "leadership_ng": "NG", "lenouvelliste_ht": "HT", "haitilibre_en": "HT", "juno7_ht": "HT",
            "haitian_times": "HT"}

DAILYPOST = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Daily Post Nigeria</title>
<item><title>Bandits kill 20 villagers in Zamfara community</title>
<link>https://dailypost.ng/2026/12/22/bandits-kill-20/</link><pubDate>Tue, 22 Dec 2026 17:10:00 +0000</pubDate>
<description>&lt;p&gt;Residents said the attackers arrived on motorcycles on Monday night.&lt;/p&gt;</description></item>
<item><title>ISWAP fighters overrun military base in Borno</title>
<link>https://dailypost.ng/2026/12/22/iswap-base/</link><pubDate>Tue, 22 Dec 2026 15:00:00 +0000</pubDate></item>
<item><title>Bandits beat Wolves in overtime thriller</title>
<link>https://dailypost.ng/2026/12/22/sport/</link><pubDate>Tue, 22 Dec 2026 12:00:00 +0000</pubDate></item>
<item><title>Ansaru commander arrested in Kaduna</title>
<link>https://dailypost.ng/2026/12/22/ansaru/</link><pubDate>Tue, 22 Dec 2026 10:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

URDU = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Independent Urdu</title>
<item><title>کوئٹہ میں فائرنگ سے 3 پولیس اہلکار شہید</title>
<link>https://www.independenturdu.com/node/100001</link><pubDate>Tue, 22 Dec 2026 18:00:00 +0500</pubDate></item>
<item><title>شمالی وزیرستان میں ڈرون حملہ، 4 افراد ہلاک</title>
<link>https://www.independenturdu.com/node/100002</link><pubDate>Tue, 22 Dec 2026 16:00:00 +0500</pubDate></item>
<item><title>زمین کے تنازع پر فائرنگ، 2 افراد زخمی</title>
<link>https://www.independenturdu.com/node/100003</link><pubDate>Tue, 22 Dec 2026 14:00:00 +0500</pubDate></item>
<item><title>کرکٹ: پاکستان نے انگلینڈ کو ہرا دیا</title>
<link>https://www.independenturdu.com/node/100004</link><pubDate>Tue, 22 Dec 2026 12:00:00 +0500</pubDate></item>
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
        assert "v0.186" in cfg["_comment"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and (x.get("enabled") or x.get("_disabled")))
              for iso in ("PK", "NG", "HT")}
    assert actifs["PK"] >= 7 and actifs["NG"] >= 6 and actifs["HT"] >= 4, actifs


def test_canal_telegram_punch():
    tg = sources()["telegram"]["channels"]
    names = [c["name"] for c in tg]
    assert names.count("PunchNewspaper") == 1
    ch = next(c for c in tg if c["name"] == "PunchNewspaper")
    assert ch["country"] == "NG" and ch["reliability"] == "C" and "candidate" not in ch


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_nigeria_bandits_et_iswap_sur_la_carte():
    c = run(sources()["dailypost_ng"], DAILYPOST)
    assert len(c.press) == 4 and all(p["country_hint"] == "NG" for p in c.press)
    # le match de hockey et l'arrestation restent hors carte
    assert kept(c) == ["Bandits kill 20 villagers in Zamfara community", "ISWAP fighters overrun military base in Borno"]
    assert press.classify("Bandits kill 20 villagers in Zamfara community") == ("attack", 3)   # 20 morts : gravité 3
    assert c.press[0]["snippet"].startswith("Residents said")


def test_ourdou_agents_drones_et_bilans():
    c = run(sources()["independent_urdu"], URDU)
    assert all(p["country_hint"] == "PK" for p in c.press)
    # la querelle de voisinage (2 blessés) et le cricket restent hors carte
    assert kept(c) == ["کوئٹہ میں فائرنگ سے 3 پولیس اہلکار شہید", "شمالی وزیرستان میں ڈرون حملہ، 4 افراد ہلاک"]


@pytest.mark.parametrize("title,cat", [
    ("Armed bandits abduct 25 worshippers in Katsina church", "attack"),
    ("Suspected bandits kidnap 12 passengers on Abuja-Kaduna road", "attack"),
    ("Lakurawa fighters attack Kebbi village, 13 dead", "attack"),
    ("Security forces kill 8 Fitna al-Khawarij terrorists in North Waziristan", "terrorism"),
    ("Kurram: 5 killed as gunmen open fire on passenger vehicles", "attack"),
    ("Des gangs armés incendient des maisons à Kenscoff", "attack"),
    ("Haïti : la coalition Viv Ansanm attaque Arcahaie", "attack"),
    ("Viv Ansanm gangs attack Mirebalais", "attack"),
    ("بلوچستان میں دہشت گردوں کا حملہ، 10 اہلکار شہید", "terrorism"),
    ("بنوں میں خوارج کا پولیس چوکی پر حملہ پسپا", "attack"),
    ("خیبرپختونخوا میں ڈرون حملہ", "armed_conflict"),
    ("پشاور میں دھماکہ، 5 افراد جاں بحق", "attack"),
])
def test_incidents_lus(title, cat):
    got, _ = press.classify(title)
    assert got == cat and press.is_event(title, got), title


@pytest.mark.parametrize("title", [
    "Bandits beat Wolves in overtime thriller",                 # équipe de sport
    "Nollywood's 'Bandits' tops box office",                    # film
    "Ansaru commander arrested in Kaduna",                      # arrestation : contexte, pas incident
    "کرکٹ: پاکستان نے انگلینڈ کو ہرا دیا",                       # cricket
    "کراچی میں 4 افراد زخمی",                                    # blessés sans fait de sûreté
    "زمین کے تنازع پر فائرنگ، 2 افراد زخمی",                     # querelle foncière : fait divers local
    "لاہور: ڈکیتی کے دوران فائرنگ سے دکاندار زخمی",              # braquage de boutique : fait divers local
])
def test_hors_carte(title):
    cat, _ = press.classify(title)
    assert not (cat and press.is_event(title, cat)), title


def test_bilans_ourdous_dans_casualty_toll():
    t = press.norm("بلوچستان میں 12 اہلکار شہید، 20 زخمی")
    assert press.casualty_toll(t, dead_only=True) == 12 and press.casualty_toll(t) == 20
    assert press.casualty_toll(press.norm("بلوچستان میں ۷ افراد جاں بحق"), dead_only=True) == 7   # chiffres arabo-persans
    assert press.classify("بلوچستان میں دہشت گردوں کا حملہ، 10 اہلکار شہید")[1] == 3
    assert press.casualty_toll(press.norm("2026 میں 3 نئے منصوبے")) == 0
