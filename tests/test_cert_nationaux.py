"""CERT nationaux et européen dans le Fil cyber (v0.42) : NCSC, CERT-EU, BSI, JPCERT/CC, Centre canadien."""
import json
from datetime import datetime, timezone

from veille.connectors import Context, rss
from veille.geo import Countries

NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
IDS = ("ncsc_uk", "cert_eu", "bsi_wid", "jpcert", "cccs_alerts")

BSI = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>BSI WID</title>
<item><title>[NEU] [kritisch] Fortinet FortiOS: Schwachstelle erm\xc3\xb6glicht Codeausf\xc3\xbchrung</title>
<link>https://wid.cert-bund.de/portal/wid/securityadvisory?name=WID-SEC-2026-1</link><pubDate>Fri, 04 Dec 2026 13:16:51 GMT</pubDate></item>
<item><title>[UPDATE] [mittel] libTIFF: Schwachstelle erm\xc3\xb6glicht Denial of Service</title>
<link>https://wid.cert-bund.de/portal/wid/securityadvisory?name=WID-SEC-2026-2</link><pubDate>Fri, 04 Dec 2026 12:41:52 GMT</pubDate></item>
</channel></rss>"""

CCCS = b"""<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>Alerts and advisories</title>
<entry><title>Microsoft security advisory (AV26-1232)</title><link href="https://www.cyber.gc.ca/en/alerts-advisories/av26-1232"/>
<updated>2026-12-04T19:26:37Z</updated></entry>
<entry><title>Active exploitation of Cisco ASA vulnerabilities (AL26-021)</title>
<link href="https://www.cyber.gc.ca/en/alerts-advisories/al26-021"/><updated>2026-12-03T10:00:00Z</updated></entry>
</feed>"""


class Resp:
    def __init__(self, content):
        self.content = content


def sources():
    return {s["id"]: s for s in json.load(open("config/sources.json", encoding="utf-8"))["sources"]}


def run(cfg, content):
    c = Context(Countries(), {}, lambda *_: None, NOW)
    c.prefetch = {cfg["url"]: Resp(content)}
    rss.fetch(cfg, c)
    return c.news


def test_sources_declarees_dans_le_fil_cyber():
    src = sources()
    for k in IDS:
        s = src[k]
        assert s["enabled"] and s["type"] == "rss" and s["filter"] == "none" and s["category"] == "cyber" and s["license"]
        assert s["url"].startswith("https://") and "?" not in s["url"]
    assert {src[k].get("country") for k in IDS} == {"GB", None, "DE", "JP", "CA"}


def test_bsi_seulement_les_vulnerabilites_critiques():
    news = run(sources()["bsi_wid"], BSI)
    assert len(news) == 1 and "[kritisch]" in news[0]["title"] and news[0]["country"] == "DE"
    assert news[0]["category"] == "cyber" and news[0]["source"].startswith("BSI")


def test_centre_canadien_seulement_les_alertes():
    news = run(sources()["cccs_alerts"], CCCS)
    assert [n["title"] for n in news] == ["Active exploitation of Cisco ASA vulnerabilities (AL26-021)"]
    assert news[0]["url"].endswith("al26-021") and news[0]["country"] == "CA"
