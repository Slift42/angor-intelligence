"""v0.159 : sources de sûreté au-delà de la météo (ambassades des États-Unis, crime organisé, conflits, maritime, cyber)."""
import json
from datetime import datetime, timezone

from veille import quality
from veille.connectors import REGISTRY, Context, embassy_alerts
from veille.geo import Countries

NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
COUNTRIES = Countries()

FEED = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>Alerts</title>
<item><title>Demonstration Alert &#8211; U.S. Embassy Abuja (December 18, 2026)</title>
<link>https://ng.usembassy.gov/demonstration-alert-1/</link><pubDate>Fri, 18 Dec 2026 10:00:00 +0000</pubDate>
<description><![CDATA[<p>Location: Lagos. Event: protesters plan to gather near the Lekki toll gate.</p>]]></description></item>
<item><title>Security Alert: Mission Nigeria (December 15, 2026)</title>
<link>https://ng.usembassy.gov/security-alert-2/</link><pubDate>Tue, 15 Dec 2026 10:00:00 +0000</pubDate>
<description>Reports of a planned terrorist attack on places of worship; shelter in place.</description></item>
<item><title>Weather Alert: Harmattan dust (December 14, 2026)</title>
<link>https://ng.usembassy.gov/weather/</link><pubDate>Mon, 14 Dec 2026 10:00:00 +0000</pubDate><description>Dust.</description></item>
<item><title>Health Alert: U.S. Embassy Abuja (December 10, 2026)</title>
<link>https://ng.usembassy.gov/health/</link><pubDate>Thu, 10 Dec 2026 10:00:00 +0000</pubDate>
<description>Lassa fever outbreak reported in several states.</description></item>
<item><title>Security Alert: Mission Nigeria (October 1, 2026)</title>
<link>https://ng.usembassy.gov/old/</link><pubDate>Thu, 01 Oct 2026 10:00:00 +0000</pubDate><description>Old.</description></item>
</channel></rss>"""


class Resp:
    def __init__(self, content):
        self.content = content


def sources():
    return {s["id"]: s for s in json.load(open("config/sources.json", encoding="utf-8"))["sources"]}


def test_alertes_ambassades_pays_categorie_gravite():
    cfg = dict(sources()["us_embassy_alerts"], per_run=2, posts={"NG": "ng.usembassy.gov", "HT": "ht.usembassy.gov"})
    assert REGISTRY[cfg["type"]] is embassy_alerts
    state, logs = {}, []
    c = Context(COUNTRIES, state, logs.append, NOW)
    c.prefetch = {"https://ng.usembassy.gov/category/alert/feed/": Resp(FEED),
                  "https://ht.usembassy.gov/category/alert/feed/": OSError("403")}
    out = embassy_alerts.fetch(cfg, c)
    by = {e["title"].split(":")[0].split(" –")[0]: e for e in out}
    assert set(by) == {"Demonstration Alert", "Security Alert", "Health Alert"}   # météo et alerte ancienne écartées
    assert all(e["country"] == "NG" and e["precision"] == "country" and e["source"] == "US Embassy" for e in out)
    assert by["Demonstration Alert"]["category"] == "unrest" and by["Demonstration Alert"]["severity"] == 2
    assert by["Security Alert"]["category"] == "terrorism" and by["Security Alert"]["severity"] == 3
    assert by["Health Alert"]["category"] == "health"
    assert state["embassy_fails"]["HT"]["n"] == 1 and "HT (OSError)" in logs[-1]
    # 3 échecs de suite : l'ambassade est mise de côté 7 jours, sans bloquer les autres
    for _ in range(2):
        embassy_alerts.fetch(cfg, c)
    assert state["embassy_fails"]["HT"]["until"]
    embassy_alerts.fetch(cfg, c)
    assert "1 mise(s) de côté" in logs[-1]
    assert "US Embassy" in quality.OFFICIAL


def test_sources_specialisees_declarees():
    s = sources()
    for sid in ("insightcrime_en", "insightcrime_es", "defense_post", "long_war_journal", "gcaptain", "maritime_executive",
                "the_record"):
        assert s[sid]["enabled"] and s[sid]["url"].startswith("https://") and s[sid]["license"], sid
    assert s["the_record"]["category"] == "cyber" and s["the_record"]["keywords"]
    posts = s["us_embassy_alerts"]["posts"]
    assert len(posts) >= 80 and posts["GB"] == "uk.usembassy.gov" and all(h.endswith(".usembassy.gov") for h in posts.values())
