"""Sources ouvertes (v0.97) : Mastodon (flux RSS public), YouTube (API officielle, clé gratuite), Wikipédia « Current
events » (faits sourcés). Aucun accès réseau : réponses simulées."""
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

from veille.connectors import REGISTRY, Context, mastodon, wikipedia_events, youtube
from veille.geo import Countries
from veille.http import AuthMissing

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 16, 22, tzinfo=timezone.utc)
SRC = {s["id"]: s for s in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]}


def ctx(state=None):
    return Context(Countries(), {} if state is None else state, lambda *_: None, NOW)


RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>tagesschau</title>
<item><link>https://ard.social/@tagesschau/1</link><pubDate>Wed, 16 Dec 2026 20:00:00 +0000</pubDate>
<description>&lt;p&gt;Explosion in einem Chemiewerk in Ludwigshafen: mehrere Verletzte,
die Feuerwehr warnt die Anwohner&lt;/p&gt;</description></item>
</channel></rss>"""


def test_mastodon_flux_public_et_compte_absent(monkeypatch):
    seen = []

    def get(url, **kw):
        seen.append((url, kw.get("robots")))
        if "absent" in url:
            raise requests.HTTPError("404", response=SimpleNamespace(status_code=404))
        return SimpleNamespace(content=RSS)
    monkeypatch.setattr(mastodon.http, "get", get)
    state = {}
    cfg = {"accounts": [{"acct": "tagesschau@ard.social", "label": "tagesschau", "reliability": "B", "lang": "de"},
                        {"acct": "absent@mastodon.social", "candidate": True}]}
    for _ in range(2):
        c = ctx(state)
        assert mastodon.fetch(cfg, c) == []
    assert ("https://ard.social/@tagesschau.rss", True) in seen                       # robots.txt de l'instance respecté
    p = c.press[0]
    assert p["title"].startswith("Explosion in einem Chemiewerk") and p["url"] == "https://ard.social/@tagesschau/1"
    assert p["social"] is False and p["outlet"] == "Mastodon · tagesschau"
    assert state["mastodon"]["sleep"]["absent@mastodon.social"] > NOW.timestamp()


def test_youtube_cle_requise_puis_videos(monkeypatch):
    monkeypatch.setattr(youtube, "secret", lambda k: None)
    with pytest.raises(AuthMissing):
        youtube.fetch({"channels": [{"id": "UCabc"}]}, ctx())
    monkeypatch.setattr(youtube, "secret", lambda k: "cle")
    doc = {"items": [{"snippet": {"title": "Flash : séisme de magnitude 6,8 au large du Chili", "description": "Plusieurs répliques.",
                                  "publishedAt": "2026-12-16T21:00:00Z", "resourceId": {"videoId": "v1"}}},
                     {"snippet": {"title": "Private video", "publishedAt": "2026-12-16T21:00:00Z", "resourceId": {"videoId": "v2"}}}]}
    calls = []

    def get(url, params=None, **kw):
        calls.append(params)
        return SimpleNamespace(json=lambda: doc)
    monkeypatch.setattr(youtube.http, "get", get)
    c = ctx()
    youtube.fetch({"channels": [{"id": "UCabc", "label": "France 24", "reliability": "B", "lang": "fr"}]}, c)
    assert calls[0]["playlistId"] == "UUabc" and calls[0]["key"] == "cle"            # liste « uploads » de la chaîne
    assert [p["url"] for p in c.press] == ["https://www.youtube.com/watch?v=v1"] and "Chili" in c.press[0]["title"]


WIKI = "\n".join([
    "{{Current events|year=2026|month=12|day=16|content=",
    "'''Armed conflicts and attacks'''",
    "* [[Russian invasion of Ukraine]]",
    "** A [[Russia|Russian]] drone strike on [[Odesa]] kills three people and damages the port. "
    "([https://www.reuters.com/x Reuters]) ([https://apnews.com/y AP])",
    "* Gunmen attack a village in [[Zamfara State]], [[Nigeria]], killing 12 people. "
    "([https://www.premiumtimesng.com/z Premium Times])",
    "'''Sports'''",
    "* [[Real Madrid]] wins the final against another club in Madrid. ([https://espn.com/a ESPN])",
    "}}"])


def test_wikipedia_faits_sources_rubriques_surete(monkeypatch):
    urls = []

    def get(url, **kw):
        urls.append(url)
        if "December_15" in url:
            raise requests.HTTPError("404", response=SimpleNamespace(status_code=404))
        return SimpleNamespace(json=lambda: {"source": WIKI})
    monkeypatch.setattr(wikipedia_events.http, "get", get)
    c = ctx()
    wikipedia_events.fetch({"days": 2}, c)
    assert urls[0].endswith("Portal:Current_events%2F2026_December_16")
    assert [p["title"] for p in c.press] == ["A Russian drone strike on Odesa kills three people and damages the port.",
                                             "Gunmen attack a village in Zamfara State, Nigeria, killing 12 people."]
    assert c.press[0]["url"] == "https://www.reuters.com/x" and c.press[0]["social"] is False   # lien vers la source citée


def test_catalogue():
    for k in ("mastodon", "youtube", "wikipedia_events"):
        assert k in REGISTRY and SRC[k]["enabled"], k
    assert len(SRC["mastodon"]["accounts"]) >= 12 and len(SRC["youtube"]["channels"]) >= 20
    assert all(c["id"].startswith("UC") and len(c["id"]) == 24 for c in SRC["youtube"]["channels"])
    assert "YOUTUBE_API_KEY" in (ROOT / ".env.example").read_text(encoding="utf-8")


def test_wikipedia_lien_nu_sans_parentheses():
    """v0.105 : 0 fait le 17/12 avec 7 rubriques lues ; on accepte aussi un lien externe sans parenthèses."""
    from veille.connectors.wikipedia_events import facts
    w = ("'''Disasters and accidents'''\n"
         "**A ferry capsizes off the coast of Sumatra, killing at least twelve people. [https://www.reuters.com/x Reuters]\n"
         "'''Sports'''\n**A team wins the cup after a long final against its rivals. [https://e.com/z ESPN]")
    out = facts(w)
    assert len(out) == 1 and out[0][2] == "https://www.reuters.com/x" and "Reuters" not in out[0][1]


def test_hors_ligne_v0105():
    """Service worker : version de cache relevée, pages récentes installées d'avance ; bandeau hors ligne persistant."""
    import re
    from pathlib import Path
    docs = Path(__file__).resolve().parent.parent / "docs"
    sw = (docs / "sw.js").read_text(encoding="utf-8")
    assert re.search(r"const CACHE = 'angor-v(1[5-9]|[2-9]\d)'", sw)   # v15 au moins (v16 : charte, v0.150)
    shell = re.findall(r"'([^']+)'", re.search(r"const SHELL = \[(.*?)\];", sw, re.S).group(1))
    generated = {"data/config.js", "data/legal.js", "data/data.js", "data/calendar.js"}   # écrits par la collecte
    assert {"fiabilite.html", "risques.html", "brief.html", "report.html"} <= set(shell)
    assert all(f == "./" or f in generated or (docs / f).exists() for f in shell)
    app = (docs / "app.js").read_text(encoding="utf-8")
    assert "function offlineBar()" in app and "addEventListener('online', backOnline)" in app and "offlineNotice" not in app
    assert '"wifi-off"' in (docs / "vendor" / "icons.js").read_text(encoding="utf-8")
