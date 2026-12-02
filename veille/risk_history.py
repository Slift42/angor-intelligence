"""Instantanés datés des niveaux de risque par pays (carte des risques « à l'instant T », suivi n° 90, v0.33).

À chaque collecte, le niveau Angor de chaque pays (1 à 5) et ses trois composantes (avis aux voyageurs, sécurité,
aléas) sont notés dans la mémoire du robot, un instantané par jour : les 40 derniers jours, puis un par semaine (lundi)
sur 400 jours. La page `carte-risques.html` compare la situation du jour à celle d'il y a 30, 90 ou 365 jours pour
lister les pays dégradés ou améliorés, et pour quelle raison (composante qui a le plus bougé).

Publié : `docs/data/risk_history.js` (`window.VS_RISK_HISTORY`), réservé aux comptes validés par le coffre (absent de
la liste publique de vault.js). Seuls les instantanés utiles à la comparaison sont publiés (aujourd'hui, ≈ 7, 30, 90,
180 et 365 jours). Aucune donnée personnelle : des niveaux par pays.
"""
from datetime import date, timedelta

from . import publish

KEEP_DAILY = 40
KEEP_DAYS = 400
OFFSETS = (7, 30, 90, 180, 365)
COMPONENTS = ("advisories", "security", "hazards")


def snapshot(country_risk):
    """{iso: [niveau, avis, sécurité, aléas]} (composantes de 0 à 1, arrondies ; None si absente)."""
    out = {}
    for iso, r in (country_risk or {}).items():
        lv = r.get("level")
        if not lv:
            continue
        comp = r.get("components") or {}
        out[iso] = [int(lv)] + [None if comp.get(k) is None else round(float(comp[k]), 2) for k in COMPONENTS]
    return out


def prune(snaps, today):
    """Garde les KEEP_DAILY derniers jours, puis un instantané par semaine (le lundi) jusqu'à KEEP_DAYS jours."""
    keep = {}
    for d, s in snaps.items():
        try:
            age = (today - date.fromisoformat(d)).days
        except ValueError:
            continue
        if age <= KEEP_DAILY or (age <= KEEP_DAYS and date.fromisoformat(d).weekday() == 0):
            keep[d] = s
    return keep


def nearest(snaps, target):
    """Instantané le plus proche d'une date (± 10 jours), ou None."""
    best = None
    for d in snaps:
        gap = abs((date.fromisoformat(d) - target).days)
        if gap <= 10 and (best is None or gap < best[0]):
            best = (gap, d)
    return best[1] if best else None


def update(store, country_risk, now, log=print, publish_page=True):
    """Ajoute l'instantané du jour, élague, publie la sélection. Ne bloque jamais la collecte."""
    try:
        today = now.date()
        snaps = store.setdefault("risk_snapshots", {})
        snap = snapshot(country_risk)
        if not snap:
            return None
        snaps[today.isoformat()] = snap
        store["risk_snapshots"] = snaps = prune(snaps, today)
        picked = {today.isoformat()}
        for off in OFFSETS:
            d = nearest(snaps, today - timedelta(days=off))
            if d:
                picked.add(d)
        payload = {"generated": now.isoformat(), "fields": ["level"] + list(COMPONENTS),
                   "snapshots": [{"date": d, "levels": snaps[d]} for d in sorted(picked)]}
        if publish_page:
            publish.write_js("risk_history.js", "VS_RISK_HISTORY", payload)
        return payload
    except Exception as exc:   # instantanés : jamais bloquants
        log(f"  Historique des niveaux pays : sauté ({type(exc).__name__}: {exc})")
        return None
