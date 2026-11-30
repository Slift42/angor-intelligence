"""Auswärtiges Amt (Allemagne) – Reise- und Sicherheitshinweise, données ouvertes (sans clé).
https://www.auswaertiges-amt.de/opendata/travelwarning → {"response": {"contentList": [...], "<id>": {...}}}
Chaque pays : countryCode (ISO2), warning (avertissement de voyage), partialWarning (avertissement partiel),
situationWarning / situationPartWarning (mise en garde liée à la situation, pays entier ou partie).
Niveaux Angor (échelle MEAE, 1 à 4) :
  4 Reisewarnung (tout le pays) · 3 Teilreisewarnung (une partie) · 2 mise en garde de situation · 1 aucune.
« base » = niveau du pays entier, « max » = niveau de la partie la plus sensible (v0.31) : une Teilreisewarnung est
un niveau 3 pour certaines zones seulement, le reste du pays étant au niveau 1 (ou 2 avec une mise en garde)."""
from datetime import datetime, timezone

from .. import http

KIND = "advisories"
URL = "https://www.auswaertiges-amt.de/opendata/travelwarning"
PAGE = "https://www.auswaertiges-amt.de/de/ReiseUndSicherheit/reise-und-sicherheitshinweise"
LABELS = {4: "Reisewarnung (avertissement de voyage)", 3: "Teilreisewarnung (avertissement partiel)",
          2: "Sicherheitshinweis (mise en garde liée à la situation)", 1: "Pas d'avertissement"}


def level_of(it):
    if it.get("warning"):
        return 4
    if it.get("partialWarning"):
        return 3
    if it.get("situationWarning") or it.get("situationPartWarning"):
        return 2
    return 1


def zones(it):
    """(base, max) d'un pays."""
    if it.get("warning"):
        return 4, 4
    base = 2 if it.get("situationWarning") else 1
    mx = 3 if it.get("partialWarning") else 2 if it.get("situationPartWarning") else base
    return base, max(base, mx)


def fetch(cfg, ctx):
    data = http.get_json(cfg.get("url", URL), timeout=40)
    resp = data.get("response", data)
    ids = resp.get("contentList") or [k for k, v in resp.items() if isinstance(v, dict)]
    out = {}
    for cid in ids:
        it = resp.get(str(cid))
        if not isinstance(it, dict):
            continue
        item = ctx.countries.get((it.get("countryCode") or "").upper()) or \
            ctx.countries.by_iso3.get((it.get("iso3CountryCode") or "").upper())
        if not item:
            continue
        lvl = level_of(it)
        ts = it.get("lastModified") or it.get("effective")
        updated = datetime.fromtimestamp(ts / 1000 if ts and ts > 1e11 else ts, tz=timezone.utc).date().isoformat() if ts else None
        base, mx = zones(it)
        out[item["iso2"]] = {"level": lvl, "base": base, "max": mx, "scale": 4,
                             "label": LABELS[mx] + (" – certaines zones" if mx > base else ""),
                             "parts": mx > base,
                             "url": PAGE, "title": it.get("title", ""), "updated": updated}
    if not out:
        raise RuntimeError("aucun pays reconnu dans la réponse")
    return out
