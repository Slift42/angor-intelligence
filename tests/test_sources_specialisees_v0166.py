"""Séance autonome du 21 décembre 2026 (v0.166) : sources spécialisées hors météo restées « à faire » depuis le 20/12
(BleepingComputer et SecurityWeek pour le cyber, Outbreak News Today pour la santé) et canal Telegram officiel du New
Straits Times (Malaisie, candidat). Aucun accès réseau : réponses simulées."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest

from veille import press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 21, 3, tzinfo=timezone.utc)

CYBER = b"""<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>BleepingComputer</title>
<item><title>Quest Diagnostics breach exposes health data of 2.45 million patients</title>
<link>https://www.bleepingcomputer.com/news/security/quest-diagnostics-breach/</link>
<pubDate>Fri, 18 Dec 2026 22:41:00 -0500</pubDate><description>Health data exposed.</description></item>
<item><title>Ransomware attack disrupts municipal services in Johannesburg</title>
<link>https://www.bleepingcomputer.com/news/security/ransomware-johannesburg/</link>
<pubDate>Sat, 19 Dec 2026 10:00:00 -0500</pubDate></item>
<item><title>Microsoft December 2026 Patch Tuesday fixes 57 flaws</title>
<link>https://www.bleepingcomputer.com/news/microsoft/patch-tuesday/</link>
<pubDate>Tue, 08 Dec 2026 13:00:00 -0500</pubDate></item>
<item><title>How to enable Windows 11 dark mode</title>
<link>https://www.bleepingcomputer.com/tutorials/dark-mode/</link>
<pubDate>Mon, 07 Dec 2026 13:00:00 -0500</pubDate></item>
<item><title>Fresh Acronis cPanel Backup Plugin Flaws Exploited in Attacks</title>
<link>https://www.securityweek.com/acronis-flaws-exploited/</link>
<pubDate>Sun, 20 Dec 2026 09:00:00 -0500</pubDate></item>
</channel></rss>"""

HEALTH = b"""<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Outbreak News Today</title>
<item><title>Cholera outbreak in Sudan: more than 1,200 cases reported in Kassala</title>
<link>https://outbreaknewstoday.com/cholera-sudan-kassala/</link>
<description>&lt;p&gt;The Federal Ministry of Health reported new cases in Kassala and Gedaref states this week.&lt;/p&gt;</description>
<pubDate>Sun, 20 Dec 2026 18:00:00 +0000</pubDate></item>
<item><title>Dengue fever cases surge in Bangladesh, deaths reach 410</title>
<link>https://outbreaknewstoday.com/dengue-bangladesh/</link><pubDate>Sat, 19 Dec 2026 18:00:00 +0000</pubDate></item>
<item><title>FDA approves new chikungunya vaccine for travelers</title>
<link>https://outbreaknewstoday.com/fda-chikungunya-vaccine/</link><pubDate>Sat, 19 Dec 2026 12:00:00 +0000</pubDate></item>
<item><title>Study links bird flu spread to wild bird migration</title>
<link>https://outbreaknewstoday.com/study-bird-flu/</link><pubDate>Fri, 18 Dec 2026 12:00:00 +0000</pubDate></item>
<item><title>Outbreak News Today podcast: measles in the Americas</title>
<link>https://outbreaknewstoday.com/podcast-measles/</link><pubDate>Fri, 18 Dec 2026 10:00:00 +0000</pubDate></item>
</channel></rss>"""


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


def test_sources_declarees():
    s = sources()
    for sid in ("bleepingcomputer", "securityweek", "outbreak_news_today"):
        cfg = s[sid]
        assert cfg["enabled"] and cfg["type"] == "rss" and cfg["url"].startswith("https://") and cfg["lang"] == "en", sid
        assert cfg["license"] and "robots.txt" in cfg["license"] and cfg["reliability"] in "BC", sid
        assert "v0.166" in cfg["_comment"], sid
    for sid in ("bleepingcomputer", "securityweek"):
        assert s[sid]["filter"] == "none" and s[sid]["category"] == "cyber" and s[sid]["keywords"]
    assert s["outbreak_news_today"]["filter"] == "security" and re.compile(s["outbreak_news_today"]["drop"], re.I)
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))   # aucune adresse en double


@pytest.mark.parametrize("sid", ["bleepingcomputer", "securityweek"])
def test_cyber_seuls_les_incidents_vont_au_fil(sid):
    cfg = sources()[sid]
    c = run(cfg, CYBER)
    titles = [n["title"] for n in c.news]
    assert titles == ["Quest Diagnostics breach exposes health data of 2.45 million patients",
                      "Ransomware attack disrupts municipal services in Johannesburg",
                      "Fresh Acronis cPanel Backup Plugin Flaws Exploited in Attacks"]
    assert all(n["category"] == "cyber" and n["source"] == cfg["name"] and n["id"].startswith(f"rss-{sid}-") for n in c.news)
    assert c.press == [] and c.econ == []


def test_sante_garde_les_flambees_et_ecarte_vaccins_et_recherche():
    cfg = sources()["outbreak_news_today"]
    c = run(cfg, HEALTH)
    assert [p["title"] for p in c.press] == ["Cholera outbreak in Sudan: more than 1,200 cases reported in Kassala",
                                             "Dengue fever cases surge in Bangladesh, deaths reach 410"]
    first = c.press[0]
    assert first["site"] == "outbreaknewstoday.com" and first["snippet"].startswith("The Federal Ministry of Health")
    for p in c.press:   # titres classés « santé » par le tri de la presse : preuves pour EPIDEMIE_DEPLACEMENTS
        cat, _ = press.classify(p["title"])
        assert cat == "health" and press.is_event(p["title"], cat)


@pytest.mark.parametrize("title", ["Measles outbreak in Mongolia: cases top 3,000",
                                   "Mpox clade Ib reported in Zambia",
                                   "Avian influenza H5N1 outbreak confirmed on Cambodian farm"])
def test_drop_ne_touche_pas_les_vrais_incidents(title):
    assert not re.search(sources()["outbreak_news_today"]["drop"], title, re.I)


def test_canal_telegram_nst_candidat():
    chans = {c["name"]: c for c in sources()["telegram"]["channels"]}
    nst = chans["nstmalaysia"]
    assert nst["country"] == "MY" and nst["candidate"] is True and nst["reliability"] == "B"
    assert len(chans) == len(sources()["telegram"]["channels"])   # pas de doublon
