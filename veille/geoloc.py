"""Indicateur « pays seul » (v0.99, plan qualité P0 n° 12).

Une fiche placée au centre du pays (précision « country ») ne sert à rien pour l'alerte d'un site : elle n'est jamais à
moins de X km de quoi que ce soit de réel. On suit donc, à chaque collecte, la part de ces fiches parmi les incidents
affichés sur la carte depuis 7 jours, avec un historique quotidien (90 jours) dans la mémoire du robot.

Les phénomènes naturels et techniques (séismes, vigilances, coupures Internet) arrivent avec leurs coordonnées : ils
sont comptés à part pour ne pas diluer l'indicateur. Rien de personnel : des comptes de fiches.
"""
from collections import Counter
from datetime import timedelta

from .model import CATEGORIES

WINDOW_DAYS = 7
KEEP_DAYS = 90
TOP = 6


def _incident(e):
    return (CATEGORIES.get(e.get("category")) or {}).get("group") != "natural"


def _recent(e, since):
    d = e.get("start") or e.get("first_seen") or ""
    return not d or str(d)[:10] >= since


def measure(events, now):
    """Part des incidents « pays seul » sur 7 jours, et les sources qui en produisent le plus."""
    since = (now - timedelta(days=WINDOW_DAYS)).date().isoformat()
    evs = [e for e in events if _incident(e) and _recent(e, since)]
    alone = [e for e in evs if e.get("precision") == "country"]
    by_src = Counter(((e.get("sources") or [{}])[0].get("name") or e.get("source") or "?") for e in alone)
    by_country = Counter(e.get("country") or "?" for e in alone)
    return {"total": len(evs), "pays_seul": len(alone),
            "part": round(len(alone) / len(evs), 3) if evs else None,
            "par_article": sum(1 for e in evs if e.get("geo_from")),
            "sources": by_src.most_common(TOP), "pays": by_country.most_common(TOP)}


def track(state, m, now):
    """Historique quotidien (dernière mesure du jour), 90 jours. Renvoie l'historique."""
    hist = state.setdefault("geoloc_hist", {})
    if m.get("part") is not None:
        hist[now.date().isoformat()] = [m["pays_seul"], m["total"]]
    cut = (now.date() - timedelta(days=KEEP_DAYS)).isoformat()
    for d in [d for d in hist if d < cut]:
        del hist[d]
    return hist


def run(events, state, now, log=print):
    """Mesure, historise et journalise ; renvoie le bloc publié sur la page « Fiabilité » (jamais bloquant)."""
    try:
        m = measure(events, now)
        hist = track(state, m, now)
        if m["total"]:
            log(f"  Lieux : {m['pays_seul']} incident(s) sur {m['total']} placés au pays seul "
                f"({round(100 * m['part'])} %), {m['par_article']} précisé(s) grâce à l'article")
        m["historique"] = [{"jour": d, "part": round(a / t, 3) if t else None, "n": t} for d, (a, t) in sorted(hist.items())]
        return m
    except Exception as exc:
        log(f"  Lieux : indicateur sauté ({type(exc).__name__}: {exc})")
        return None
