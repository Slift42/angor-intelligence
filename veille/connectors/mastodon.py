"""Comptes Mastodon publics (v0.97), lus par leur flux RSS public (https://<instance>/@<compte>.rss), sans compte ni clé.

Le fédivers accueille des médias publics (ARD, ZDF), des institutions (UE, administrations allemandes) et beaucoup de
chercheurs en cybersécurité (infosec.exchange). Le robots.txt de chaque instance est respecté. Mécanique commune
(rotation, sommeil des comptes introuvables, tri comme la presse) : veille/connectors/social.py.

Options : "accounts": [{"acct": "tagesschau@ard.social", "lang": "de", "label": "tagesschau", "reliability": "B"}, …]
"""
import html
import re

from .. import http
from .rss import TAG_RE, _items, parse_xml
from .social import Absent, collect

KIND = "events"


def _url(acct):
    user, _, instance = acct.lstrip("@").partition("@")
    return f"https://{instance}/@{user}.rss"


def read(a):
    try:
        r = http.get(_url(a["acct"]), retries=1, timeout=20, robots=True)
    except Exception as exc:
        if getattr(getattr(exc, "response", None), "status_code", None) in (404, 410):
            raise Absent(a["acct"]) from exc
        raise
    out = []
    for it in _items(parse_xml(r.content)):
        raw = it.get("desc") or it.get("title") or ""
        text = html.unescape(re.sub(r"\s+", " ", TAG_RE.sub(" ", html.unescape(raw)))).strip()
        out.append((it.get("link") or "", text, it.get("date")))
    return out


def fetch(cfg, ctx):
    accounts = [{**a, "name": a["acct"].lstrip("@")} for a in cfg.get("accounts", []) if "@" in a.get("acct", "").lstrip("@")]
    collect(cfg, ctx, "mastodon", "Mastodon", accounts, read)
    return []
