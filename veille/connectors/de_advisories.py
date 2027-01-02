"""Auswärtiges Amt (Allemagne) – Reise- und Sicherheitshinweise, données ouvertes (sans clé).
https://www.auswaertiges-amt.de/opendata/travelwarning → {"response": {"contentList": [...], "<id>": {...}}}
Chaque pays : countryCode (ISO2), warning (avertissement de voyage), partialWarning (avertissement partiel),
situationWarning / situationPartWarning (mise en garde liée à la situation, pays entier ou partie).
Niveaux Angor (échelle MEAE, 1 à 4) :
  4 Reisewarnung (tout le pays) · 3 Teilreisewarnung (une partie) · 2 mise en garde de situation · 1 aucune.
« base » = niveau du pays entier, « max » = niveau de la partie la plus sensible (v0.31) : une Teilreisewarnung est
un niveau 3 pour certaines zones seulement, le reste du pays étant au niveau 1 (ou 2 avec une mise en garde).
v0.230 : les quatre indicateurs ne disent pas tout. « Von Reisen nach Katar wird abgeraten » (voyages déconseillés) n'est pas une
Reisewarnung : tous les indicateurs sont à « faux » et Angor affichait « Pas d'avertissement ». Le texte du pays est donc lu
(`/opendata/travelwarning/<id>`), à la première fois puis à chaque modification, quelques dizaines par passage : voyages déconseillés
vers le pays, ou vers « les autres parties du pays » → base 3 ; vers une zone seulement → max 3."""
import html
import re
import time
from datetime import datetime, timezone

from .. import http

KIND = "advisories"
URL = "https://www.auswaertiges-amt.de/opendata/travelwarning"
LECTURE = 2   # v0.230 : phrase « wird abgeraten » lue dans le texte ; 1 tant que le texte d'un pays n'a pas été lu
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


ABGERATEN = re.compile(r"\b(?:Von|von)\s+((?:nicht\s+(?:unbedingt\s+)?(?:notwendigen|erforderlichen)\s+)?(?:touristischen\s+)?)(?:Reisen|Aufenthalten)\s+((?:nach|in)\s[^.]{2,420}?)\s*wird\s+(?:\w+\s+){0,2}?abgeraten")
RESTE = re.compile(r"^in\s+(?:alle\s+)?(?:das\s+|die\s+)?(?:andere[nr]?|übrigen?)\s+(?:\w+\s+){0,2}?(?:Landesteile|Gebiete|Regionen|Teile)")


def texte(content):
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", content or "", flags=re.S | re.I)
    t = html.unescape(re.sub(r"</(?:p|h\d|li|div)>", " . ", t, flags=re.I))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t).replace("\u200b", "")).strip()


def deconseille(text, name):
    """« pays » (voyages déconseillés vers le pays ou tout le reste du pays), « zones », ou None."""
    mots = [re.escape(m[:max(4, len(m) - 2)]) + r"\w*" for m in re.split(r"[\s]+", name.strip()) if m]
    entier = re.compile(r"^(?:nach|in)\s+(?:die\s+|den\s+|das\s+)?" + r"\s+".join(mots) + r"(?:\s+und\s[^,]{0,40})?$") if mots else None
    out = None
    for m in ABGERATEN.finditer(text):
        lieu = m.group(2).strip()
        if RESTE.match(lieu) or (entier and entier.match(lieu)):
            return "pays"
        out = "zones"
    return out


def _details(cfg, ctx, items):
    """{id: « pays », « zones » ou ""} pour les avis lus ; mémoire ctx.state["de_adv"], relue quand la date de modification change."""
    mem = ctx.state.setdefault("de_adv", {})
    fin, n, ko = time.time() + float(cfg.get("time_budget_s", 40)), 0, 0
    todo = [(cid, it) for cid, it in items if (mem.get(cid) or {}).get("m") != it.get("lastModified")]
    todo.sort(key=lambda x: -(x[1].get("lastModified") or 0))     # les avis modifiés le plus récemment d'abord
    for cid, it in todo[:int(cfg.get("details_per_run", 60))]:
        if time.time() > fin or ko >= 4:
            break
        try:
            d = http.get_json(f"{URL}/{cid}", retries=0, timeout=15)
            full = (d.get("response", d) or {}).get(cid) or {}
            name = it.get("countryName") or (it.get("title") or "").split(":")[0]
            mem[cid] = {"m": it.get("lastModified"), "d": deconseille(texte(full.get("content")), name) or ""}
            n += 1
        except Exception:
            ko += 1
    for cid in set(mem) - {c for c, _ in items}:
        del mem[cid]
    if todo:
        ctx.log(f"  Auswärtiges Amt : {n} texte(s) lu(s), {len(todo) - n} en attente" + (f", {ko} sans réponse" if ko else ""))
    return {cid: v["d"] for cid, v in mem.items()}


def fetch(cfg, ctx):
    data = http.get_json(cfg.get("url", URL), timeout=40)
    resp = data.get("response", data)
    ids = resp.get("contentList") or [k for k, v in resp.items() if isinstance(v, dict)]
    out = {}
    details = _details(cfg, ctx, [(str(c), resp[str(c)]) for c in ids if isinstance(resp.get(str(c)), dict) and not resp[str(c)].get("warning")])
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
        lab = LABELS[mx] + (" – certaines zones" if mx > base else "")
        dec = details.get(str(cid))
        if dec == "pays" and base < 3:
            base, lvl, lab = 3, max(lvl, 3), "Von Reisen wird abgeraten (voyages déconseillés)" + (" ; Teilreisewarnung" if it.get("partialWarning") else "")
            mx = 4 if it.get("partialWarning") else 3
        elif dec == "zones" and mx < 3:
            mx, lvl, lab = 3, max(lvl, 2), "Von Reisen wird abgeraten (voyages déconseillés) – certaines zones"
        out[item["iso2"]] = {"level": lvl, "base": base, "max": mx, "scale": 4,
                             "label": lab,
                             "parts": mx > base, "lecture": LECTURE if it.get("warning") or str(cid) in details else 1,
                             "url": PAGE, "title": it.get("title", ""), "updated": updated}
    if not out:
        raise RuntimeError("aucun pays reconnu dans la réponse")
    return out
