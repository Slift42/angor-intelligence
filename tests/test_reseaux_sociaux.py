"""Réseaux sociaux élargis (v0.96) : Telegram en rotation, en parallèle, avec mise en sommeil automatique des canaux sans
aperçu public ; nouveau connecteur Bluesky (API publique, sans compte). Aucun accès réseau : réponses simulées."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import requests

from veille.connectors import Context, REGISTRY, bluesky, telegram
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 16, 22, tzinfo=timezone.utc)
SRC = {s["id"]: s for s in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]}
PAGE = ('<div class="tgme_widget_message_wrap"><div class="tgme_widget_message" data-post="{n}/1">'
        '<div class="tgme_widget_message_text" dir="auto">'
        'Explosion signalée près du port de la ville, plusieurs blessés selon la police</div>'
        '<time datetime="2026-12-16T20:00:00+00:00">20:00</time></div></div>')


def test_rotation_toujours_et_sommeil():
    chans = [{"name": "a", "always": True}] + [{"name": f"c{k}"} for k in range(10)]
    mem = {"sleep": {"c3": NOW.timestamp() + 3600}}
    first = [c["name"] for c in telegram.pick(chans, mem, NOW, 4)]
    second = [c["name"] for c in telegram.pick(chans, mem, NOW, 4)]
    assert first[0] == "a" and second[0] == "a" and len(first) == 4
    assert not set(first[1:]) & set(second[1:]) and "c3" not in first + second   # à tour de rôle, sans les dormeurs
    assert [c["name"] for c in telegram.pick(chans[:3], {}, NOW, 50)] == ["a", "c0", "c1"]


def test_telegram_canal_sans_apercu_mis_en_sommeil(monkeypatch):
    def get(url, **kw):
        return SimpleNamespace(text="<html>Telegram: Contact @x</html>" if "absent" in url else PAGE.format(n=url.rsplit("/", 1)[-1]))
    monkeypatch.setattr(telegram.http, "get", get)
    state, logs = {}, []
    cfg = {"channels": [{"name": "absent", "candidate": True}, {"name": "ok", "country": "FR"}], "max_age_hours": 48}
    for k in range(2):
        c = Context(Countries(), state, logs.append, NOW)
        telegram.fetch(cfg, c)
        assert [p["url"] for p in c.press] == ["https://t.me/ok/1"]
    assert state["telegram"]["sleep"]["absent"] > NOW.timestamp() and any("mis en sommeil" in m for m in logs)
    c = Context(Countries(), state, logs.append, NOW + timedelta(hours=1))
    telegram.fetch(cfg, c)
    assert any("1/1 canal(aux) lus" in m for m in logs)                      # le dormeur n'est plus lu


FEED = {"feed": [
    {"post": {"uri": "at://did:plc:x/app.bsky.feed.post/3kabc",
              "record": {"text": "Breaking: explosion reported at the port of Beirut, several injured according to civil defence",
                         "createdAt": "2026-12-16T20:00:00Z"}}},
    {"post": {"uri": "at://did:plc:y/app.bsky.feed.post/3kdef",
              "record": {"text": "Someone else's post shared here about something", "createdAt": "2026-12-16T20:00:00Z"}},
     "reason": {"$type": "app.bsky.feed.defs#reasonRepost"}},
    {"post": {"uri": "at://did:plc:x/app.bsky.feed.post/3kold",
              "record": {"text": "An old post about a past event far outside the window", "createdAt": "2026-12-01T20:00:00Z"}}}]}


def test_bluesky_messages_propres_recents_et_comptes_absents(monkeypatch):
    def get(url, params=None, **kw):
        assert url == bluesky.API and params["filter"] == "posts_no_replies" and kw.get("robots") is True
        if params["actor"] == "absent.bsky.social":
            raise requests.HTTPError("400", response=SimpleNamespace(status_code=400))
        return SimpleNamespace(json=lambda: FEED)
    monkeypatch.setattr(bluesky.http, "get", get)
    state, logs = {}, []
    cfg = {"accounts": [{"handle": "reuters.com", "label": "Reuters", "reliability": "B", "lang": "en"},
                        {"handle": "absent.bsky.social", "candidate": True}], "max_age_hours": 48}
    for _ in range(2):
        c = Context(Countries(), state, logs.append, NOW)
        assert bluesky.fetch(cfg, c) == []
    p = c.press
    assert len(p) == 1 and p[0]["url"] == "https://bsky.app/profile/reuters.com/post/3kabc" and p[0]["social"] is False
    assert p[0]["outlet"] == "Bluesky · Reuters" and "Beirut" in p[0]["title"]
    assert state["bluesky"]["sleep"]["absent.bsky.social"] > NOW.timestamp()


def test_catalogue():
    tg, bs = SRC["telegram"], SRC["bluesky"]
    assert "bluesky" in REGISTRY and bs["enabled"] and len(bs["accounts"]) >= 40
    names = [c["name"].lower() for c in tg["channels"]]
    assert len(tg["channels"]) >= 110 and len(names) == len(set(names))                   # pas de doublon
    assert tg["per_run"] < len(tg["channels"]) and any(c.get("always") for c in tg["channels"])
    for banned in ("rian_ru", "rybar", "intelslava", "almayadeen", "middle_east_spectator", "qudsnen", "kpszsu"):
        assert banned not in names, banned                                                  # propagande écartée
    handles = [a["handle"] for a in bs["accounts"]]
    assert len(handles) == len(set(handles))
