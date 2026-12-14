"""Séance autonome du 7 décembre 2026 (v0.49) : CERT hors d'Europe (ACSC Australie, HKCERT Hong Kong) dans le Fil cyber
et chaîne de risque CYBER_CAMPAGNE (famille cyber, échelle du pays), vérifiée par les cyberattaques constatées."""
import json
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import chains, chains_securite, foresight_verif as fv
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
CHAIN = ROOT / "config" / "foresight" / "chains" / "securite" / "cyber_campagne.json"

ACSC = b"""<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel><title>ACSC - Alerts</title>
<item><title>Critical vulnerabilities in Fortinet products</title><link>https://www.cyber.gov.au/about-us/view-all-content/alerts-and-advisories/critical-vulnerabilities-fortinet</link>
<description>&lt;p&gt;ASD's ACSC is aware of critical vulnerabilities affecting Fortinet FortiOS being actively exploited.&lt;/p&gt;</description>
<pubDate>Fri, 04 Dec 2026 01:10:00 +1100</pubDate></item>
<item><title>Active exploitation of remote monitoring and management platform within Australia</title>
<link>https://www.cyber.gov.au/about-us/view-all-content/alerts-and-advisories/active-exploitation-rmm</link>
<pubDate>Mon, 30 Nov 2026 09:00:00 +1100</pubDate></item>
</channel></rss>"""

HKCERT = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>HKCERT Security Bulletin</title>
<item><title>Google Chrome Multiple Vulnerabilities</title><link>https://www.hkcert.org/security-bulletin/google-chrome-multiple-vulnerabilities_20261204</link>
<guid>a1</guid><pubDate>Fri, 04 Dec 2026 09:05:00 +0800</pubDate><category>security_bulletin</category>
<description>Multiple vulnerabilities were identified in Google Chrome.</description></item>
<item><title>Microsoft Windows Zero-Day Vulnerability (Exploited in the Wild)</title>
<link>https://www.hkcert.org/security-bulletin/microsoft-windows-zero-day_20261203</link><guid>a2</guid>
<pubDate>Thu, 03 Dec 2026 18:30:00 +0800</pubDate><category>security_bulletin</category>
<description>A zero-day vulnerability was identified in Microsoft Windows and is being exploited.</description></item>
</channel></rss>""".encode()


class Resp:
    def __init__(self, content):
        self.content = content


def sources():
    return {s["id"]: s for s in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]}


def run(cfg, content):
    c = Context(Countries(), {}, lambda *_: None, NOW)
    c.prefetch = {cfg["url"]: Resp(content)}
    assert rss.fetch(cfg, c) == []          # rien sur la carte : le Fil seulement
    return c.news


# ------------------------------------------------------------------ sources
def test_cert_hors_europe_declares():
    src = sources()
    for k, iso in (("acsc_alerts", "AU"), ("hkcert_bulletins", "HK")):
        s = src[k]
        assert (s["enabled"] or s.get("_disabled")) and s["type"] == "rss" and s["filter"] == "none" and s["category"] == "cyber"
        assert s["country"] == iso and s["license"] and s["reliability"] == "A" and s["url"].startswith("https://")


def test_acsc_toutes_les_alertes_dans_le_fil_australien():
    news = run(sources()["acsc_alerts"], ACSC)
    assert len(news) == 2 and {n["country"] for n in news} == {"AU"} and {n["category"] for n in news} == {"cyber"}
    assert news[0]["title"] == "Critical vulnerabilities in Fortinet products" and news[0]["source"].startswith("ASD")
    assert news[0]["date"].startswith("2026-12-03T14:10")          # fuseau de Sydney ramené en UTC


def test_hkcert_seulement_l_exploitation_active():
    news = run(sources()["hkcert_bulletins"], HKCERT)
    assert [n["title"] for n in news] == ["Microsoft Windows Zero-Day Vulnerability (Exploited in the Wild)"]
    assert news[0]["country"] == "HK" and news[0]["url"].endswith("_20261203")


# ------------------------------------------------------------------ chaîne cyber
def ev(days_ago, country="AU", lat=-33.87, lon=151.21, precision="country", title="Cyberattack", source="Presse", eid=None):
    return {"id": eid or f"c-{country}-{days_ago}", "category": "cyber", "lat": lat, "lon": lon, "country": country,
            "date": (NOW - timedelta(days=days_ago)).isoformat(), "source": source, "sources": [{"name": source}],
            "title": title, "precision": precision}


def news(days_ago, country):
    return {"category": "cyber", "country": country, "date": (NOW - timedelta(days=days_ago)).isoformat(), "title": "Alert"}


def test_variables_cyber_par_pays():
    pts = [{"id": "au", "pays": "AU", "lat": -35.28, "lon": 149.13}, {"id": "hk", "pays": "HK", "lat": 22.28, "lon": 114.17}]
    events = [ev(d) for d in (1, 2, 3)] + [ev(20, "HK")] + [{**ev(1), "category": "crime"}]
    nw = [news(2, "AU"), news(1, "HK"), news(10, "HK"), {**news(1, "AU"), "category": None},
          {"category": "cyber", "country": None, "date": NOW.isoformat()}]           # CISA KEV : sans pays, ne compte pas
    ser = chains_securite.series(pts, events, [], {}, {}, NOW, news=nw)
    au, hk = ser["au"]["vars"], ser["hk"]["vars"]
    assert au["cyber_pays_7j"][0] == 3 and au["cyber_pays_30j"][0] == 3 and au["cyber_anomalie"][0] == 3.0
    assert au["alerte_cert_7j"][0] == 1 and hk["alerte_cert_7j"][0] == 1      # l'alerte de 10 jours est trop ancienne
    assert hk["cyber_pays_7j"][0] == 0 and hk["cyber_pays_30j"][0] == 1
    # sans Fil (anciennes collectes) : variables à zéro, jamais d'erreur
    assert chains_securite.series(pts, [], [], {}, {}, NOW)["au"]["vars"]["alerte_cert_7j"][0] == 0


def test_configuration_chaine_cyber():
    c = json.loads(CHAIN.read_text(encoding="utf-8"))
    assert chains.validate([c]) == [] and c["famille"] == "cyber" and c["pays"] == "MONDE"
    assert chains.needed_vars([c]) <= set(chains.VARIABLES)
    v = c["verification"]
    assert v["categories"] == ["cyber"] and v["echelle"] == "pays" and len(v["mots"]) >= 20


@pytest.mark.parametrize("title", ["Ransomware attack cripples hospitals in Sydney", "Ciberataque paraliza el SAT en México",
                                   "Ataque hacker derruba sistemas do governo", "Кибератака на банк", "هجوم سيبراني على وزارة",
                                   "Serangan siber lumpuhkan PDN", "भारत में साइबर हमला", "医院遭网络攻击", "サイバー攻撃で欠航",
                                   "사이버 공격으로 서비스 중단", "Tấn công mạng vào ngân hàng", "Cyberattaque contre la mairie",
                                   "Siber saldırı: e-Devlet çöktü", "Massive DDoS hits Kenyan portals"])
def test_cyberattaques_multilingues_confirment(title):
    assert fv._matches({"cat": "other", "txt": fv._norm(title), "source": "Presse"}, fv._spec(json.loads(CHAIN.read_text("utf-8"))))


@pytest.mark.parametrize("title", ["Cyber Monday deals smash records", "Nairobi hackathon crowns winners",
                                   "Life hack: keep your phone cool", "Cyberbullying law passed",
                                   "Pirates attack tanker off Somalia", "Data centre opens in Nairobi"])
def test_faux_positifs_cyber_ecartes(title):
    sp = fv._spec(json.loads(CHAIN.read_text("utf-8")))
    assert not fv._matches({"cat": "other", "txt": fv._norm(title), "source": "Presse"}, sp)


def test_chaine_cyber_de_bout_en_bout_et_verification():
    if not shutil.which("node"):
        pytest.skip("node absent")
    events = [ev(d, eid=f"au{d}") for d in (1, 2, 4)]
    res, _ = chains_securite.run(events, [], {}, print, now=NOW, context={"news": [news(1, "HK")]})
    r = next(x for x in res if x["code"] == "CYBER_CAMPAGNE")
    assert r["famille"] == "cyber" and r["level"] == "alerte" and [p["nom"] for p in r["points"]] == ["Canberra"]
    # Hong Kong : alerte CERT sans cyberattaque récente → rien ; avec une attaque sur 30 jours → au plus pré-alerte
    res2, _ = chains_securite.run([ev(20, "HK", 22.3, 114.2, eid="hk")], [], {}, print, now=NOW, context={"news": [news(1, "HK")]})
    r2 = next(x for x in res2 if x["code"] == "CYBER_CAMPAGNE")
    assert r2["level"] == "prealerte" and [p["nom"] for p in r2["points"]] == ["Hong Kong"]
    # vérification à l'échelle du pays : une cyberattaque constatée plus tard en Australie confirme
    spec = json.loads(CHAIN.read_text(encoding="utf-8"))
    led = {}
    fv.record(led, [{**r, "points": [{**p, "pays": "AU"} for p in r["points"]]}], NOW - timedelta(days=10))
    led["predictions"][0].update(debut=(NOW - timedelta(days=10)).timestamp(), fin=(NOW - timedelta(days=9)).timestamp())
    later = fv.observed([ev(8, eid="later", title="Ransomware hits Medibank")])
    fv.verify(led, {"CYBER_CAMPAGNE": spec}, later, NOW)
    assert led["predictions"][0]["issue"] == "confirmee"
