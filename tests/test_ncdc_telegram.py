"""Séance autonome du 14 décembre 2026 (v0.63) : canal Telegram officiel du NCDC (Nigeria Centre for Disease Control),
options `keep` et `drop` par canal du connecteur telegram (bulletins de situation gardés, prévention écartée), cotation A.
Aucun accès réseau : page d'aperçu t.me/s/ simulée."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from veille import press, quality
from veille.connectors import Context, telegram
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)


def post(n, text, when="2026-12-14T08:00:00+00:00"):
    return (f'<div class="tgme_widget_message_wrap js-widget_message_wrap"><div class="tgme_widget_message" data-post="ncdcgov/{n}">'
            f'<div class="tgme_widget_message_text js-message_text" dir="auto">{text}</div>'
            f'<a class="tgme_widget_message_date" href="https://t.me/ncdcgov/{n}"><time datetime="{when}" class="time">08:00</time></a>'
            f'</div></div>')


PAGE = "<html><body>" + "".join([
    post(4701, "In Week 48 of 2026, Nigeria recorded 31 new confirmed #LassaFever cases and 5 deaths in Ondo, Edo and Bauchi States."),
    post(4702, "Cholera situation update: 412 suspected cases and 9 deaths reported from Borno and Adamawa States this week."),
    post(4703, "Ebola: Know the Facts. Stay Prepared. Nigeria has no confirmed Ebola cases."),
    post(4704, "Symptoms of #Cholera include watery diarrhoea and vomiting. Wash your hands with soap."),
    post(4705, "Travelling to Nigeria? Don't leave your Health Declaration Form until the last minute!"),
    post(4706, "Antibiotics save lives, but only when they are used responsibly. Finish the dosage."),
    post(4707, "NCDC activates national Emergency Operations Centre as diphtheria outbreak spreads in Kano.",
         when="2026-12-01T08:00:00+00:00"),                                                     # trop ancien (48 h)
]) + "</body></html>"


def channel():
    src = {s["id"]: s for s in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]}
    return src["telegram"], next(c for c in src["telegram"]["channels"] if c["name"] == "ncdcgov")


def run(monkeypatch, ch, page=PAGE):
    seen = []

    def get(url, **kw):
        seen.append((url, kw.get("robots")))
        return SimpleNamespace(text=page)
    monkeypatch.setattr(telegram.http, "get", get)
    c = Context(Countries(), {}, lambda *_: None, NOW)
    assert telegram.fetch({"channels": [ch], "max_age_hours": 48}, c) == []
    return c, seen


def test_canal_declare():
    tg, ch = channel()
    assert tg["enabled"] and ch["country"] == "NG" and ch["lang"] == "en" and ch["reliability"] == "A"
    assert re.compile(ch["keep"], re.I) and re.compile(ch["drop"], re.I) and "NCDC" in ch["label"]


def test_bulletins_gardes_prevention_ecartee(monkeypatch):
    _, ch = channel()
    c, seen = run(monkeypatch, ch)
    assert seen == [("https://t.me/s/ncdcgov", True)]                      # robots.txt respecté
    titles = [p["title"] for p in c.press]
    assert len(titles) == 2 and "LassaFever" in titles[0] and "Cholera situation update" in titles[1]
    for p in c.press:
        assert p["country_hint"] == "NG" and p["social"] is False and p["url"].startswith("https://t.me/ncdcgov/")
        assert press.classify(p["title"])[0] == "health"


def test_sans_filtre_la_prevention_passerait(monkeypatch):
    """Témoin : sans keep/drop, la prévention serait classée « santé » (faux incident) : le filtre est nécessaire."""
    _, ch = channel()
    c, _ = run(monkeypatch, {k: v for k, v in ch.items() if k not in ("keep", "drop")})
    assert len(c.press) == 6 and press.classify("Ebola: Know the Facts. Stay Prepared.")[0] == "health"


def test_cotation_a():
    """Lettre de l'Amirauté lue par veille/quality.py pour le site t.me/ncdcgov (autorité de santé : A, comme OMS et OPS)."""
    assert quality._letter({"site": "t.me/ncdcgov", "name": "Telegram · NCDC Nigeria"}) == "A"
