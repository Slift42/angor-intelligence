"""Assemblage d'une édition du Radar à partir des sections régionales rédigées (veille/radar/writer.py).

Met chaque fiche au format, numérote fiches et références, relie suivi / clôtures / agenda à leurs fiches, contrôle
l'ensemble (veille/radar/checks.py), choisit le « 60-second read » et range le journal interne à part du contenu client.
Format produit (edition.json) : voir doc/DONNEES.md, partie « Radar hebdomadaire ». Aucune source extérieure.
"""
from datetime import datetime, timezone

from .. import __version__
from . import checks
from .options import DEFAULT, DOMAINS
from .regions import NAMES

LOG_KEYS = ("checked", "no_update", "unavailable", "unresolved", "review")


def _ids(text, local):
    return local.get(str(text)) if text not in (None, "", "null") else None


def assemble(pack, sections, budget=None, model=None, now=None):
    """Édition complète et contrôlée (dictionnaire sérialisable en JSON)."""
    now = now or datetime.now(timezone.utc)
    regions, log = [], {k: [] for k in LOG_KEYS}
    options = pack.get("options") or DEFAULT
    keep, names = DOMAINS[options["theme"]], {r["code"]: r["name"] for r in pack.get("regions", [])}
    for sec in sections:
        code = sec["code"]
        cards, notes = [], []
        for raw in sec.get("cards") or []:
            if not isinstance(raw, dict):
                continue
            card, n = checks.normalize_card(raw, code)
            if card["d"] not in keep:      # thème demandé : santé seule ou sûreté seule (v0.211)
                notes.append(f"{code} « {card['head'][:80]} » : hors du thème demandé, retirée")
                continue
            card["id"] = str(raw.get("id") or f"c{len(cards) + 1}")
            cards.append(card)
            notes += [f"{code} {card['id']} : {x}" for x in n]
        regions.append({"code": code, "name": names.get(code) or NAMES.get(code, sec.get("name")), "coverage": sec.get("coverage", "full"),
                        "health": str(sec.get("health") or ""), "security": str(sec.get("security") or ""),
                        "cards": cards, "refs": sec.get("refs") or {}, "_sec": sec})
        for k in LOG_KEYS:
            log[k] += [f"{code} · {x}" for x in (sec.get("log") or {}).get(k, []) if x]
        log["review"] += notes
    refs, ref_map = checks.merge_refs(regions)
    id_map = checks.renumber(regions)
    watch, closures, ahead = [], [], []
    for reg in regions:
        sec, local, rlocal = reg.pop("_sec"), id_map[reg["code"]], ref_map[reg["code"]]
        for w in sec.get("watch") or []:
            watch.append({"event": w.get("event", ""), "id": _ids(w.get("id"), local), "last_verified": w.get("last_verified", ""),
                          "uncertainty": w.get("uncertainty", ""), "trigger": w.get("trigger", "")})
        for c in sec.get("closures") or []:
            closures.append({"event": c.get("event", ""), "id": _ids(c.get("id"), local), "declared": c.get("declared", ""),
                             "shown_as": c.get("shown_as", ""), "ref": rlocal.get(str(c.get("ref")))})
        for a in sec.get("ahead") or []:
            ahead.append({"date": a.get("date", ""), "place": a.get("place", ""), "text": a.get("text", ""),
                          "id": _ids(a.get("id"), local)})
    edition = {
        "format": 1, "angor_version": __version__, "week_start": pack["week_start"], "week_end": pack["week_end"],
        "freeze": pack["freeze"], "generated": now.replace(microsecond=0).isoformat(), "model": model,
        "cost_usd": round(budget.usd, 2) if budget else 0, "searches": budget.searches if budget else 0,
        "regions": regions, "refs": refs, "watch": watch, "closures": closures,
        "ahead": sorted(ahead, key=lambda a: a["date"]), "advisories": pack.get("advisories", {}),
        "options": options, "codes": sorted(names) or sorted(NAMES),
        "log": log, "candidates": pack.get("events_in_week", 0),
    }
    checks.run(edition)
    edition["brief"] = checks.brief(edition)
    return edition


def counts(edition):
    """{priorité: nombre} et nombre total de fiches."""
    cards = [c for r in edition["regions"] for c in r["cards"]]
    out = {p: sum(1 for c in cards if c["pr"] == p) for p in checks.PRIORITIES}
    out["total"] = len(cards)
    return out


def card_index(edition):
    return {c["id"]: c for r in edition["regions"] for c in r["cards"]}
