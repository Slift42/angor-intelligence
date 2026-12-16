"""Couverture pilotée (v0.88, plan P0 du 15/12/2026, ligne 16) : quels pays Angor couvre mal, à traiter en premier.

À chaque collecte, pour chaque pays dont l'historique compte au moins MIN_BASE incidents de sécurité par mois (moyenne des
12 derniers mois, docs/data/history/index.js → baseline_month, même règle que « Couverture » d'« État des sources ») :
incidents de sécurité vus en 30 jours, rapport à l'habitude, nombre de médias suivis (config/press_outlets.json) et de
sources propres au pays (config/sources.json). Les pays sont classés par priorité : manque de couverture × enjeu, l'enjeu
étant plus fort pour un pays suivi par au moins un compte, pour un pays des sites enregistrés, et pour un pays
à risque élevé.

Publié dans docs/data/couverture.js (window.VS_COUV), fichier PUBLIC (veille/vault.py) : chaque séance autonome le lit
(https://angor.fr/data/couverture.js) et commence par les 3 premiers pays (doc/A_FAIRE_CLAUDE.md). Il ne contient que des
codes pays, des comptes d'incidents et de sources, et un rang : jamais quel compte suit quoi, ni même si un pays est
suivi (le classement mélange les raisons). Ne fait jamais échouer la collecte.
"""
import json
import os
from datetime import timedelta
from pathlib import Path

from . import brief_mail, publish
from .config import secret
from .coordination import Base
from .model import parse_iso

ROOT = Path(__file__).resolve().parents[1]
HIST = ROOT / "docs" / "data" / "history" / "index.js"
SEC_CATS = {"armed_conflict", "attack", "terrorism", "crime", "unrest", "political"}   # comme SEC_CATS de docs/app.js
MIN_BASE = 15
TOP = 30
FOLLOW_PATH = "profiles?select=prefs,sites,corridors&status=eq.approved&limit=1000"


def baseline(path=HIST):
    """{iso: incidents de sécurité par mois} tirés de l'historique publié ; {} si absent."""
    try:
        txt = Path(path).read_text(encoding="utf-8")
        return json.loads(txt[txt.index("{"):].rstrip().rstrip(";")).get("baseline_month") or {}
    except (OSError, ValueError):
        return {}


def outlets_by_country(root=ROOT):
    """({iso: médias suivis}, {iso: sources propres au pays}) d'après la configuration."""
    med, src = {}, {}
    try:
        for iso, rows in (json.loads((root / "config" / "press_outlets.json").read_text(encoding="utf-8")).get("countries") or {}).items():
            med[iso.upper()] = len(rows or [])
    except (OSError, ValueError, AttributeError):
        pass
    try:
        for s in json.loads((root / "config" / "sources.json").read_text(encoding="utf-8")).get("sources") or []:
            if s.get("enabled", True) and isinstance(s.get("country"), str):
                src[s["country"].upper()] = src.get(s["country"].upper(), 0) + 1
    except (OSError, ValueError, AttributeError):
        pass
    return med, src


def followed_all(settings, countries=None, base=None, log=print):
    """Pays suivis par au moins un compte validé, et pays des sites des comptes. Robot en ligne seulement ; l'ensemble
    n'est jamais publié tel quel."""
    out = set()
    if base is None:
        url, key = ((settings.get("accounts") or {}).get("supabase_url") or "").rstrip("/"), secret("SUPABASE_SERVICE_KEY")
        if not (url and key and os.environ.get("VS_PUBLIC") == "1"):
            return out
        base = Base(url, key)
    try:
        for p in base.get(FOLLOW_PATH):
            out |= brief_mail.followed(p.get("prefs") or {}, brief_mail.places(p), countries)
    except Exception as exc:
        log(f"  Couverture : comptes illisibles ({type(exc).__name__})")
    return out


def compute(events, base_month, country_risk, followed, now, med=None, src=None):
    """Lignes classées par priorité : [{rank, iso, live, base, ratio, level, outlets, sources, priority}]."""
    since = now - timedelta(days=30)
    live = {}
    for e in events:
        if e.get("country") and e.get("category") in SEC_CATS and "history" not in (e.get("tags") or []) \
                and parse_iso(e["date"]) >= since:
            live[e["country"]] = live.get(e["country"], 0) + 1
    rows = []
    for iso, b in (base_month or {}).items():
        if not isinstance(b, (int, float)) or b < MIN_BASE:
            continue
        n = live.get(iso, 0)
        ratio = n / b
        lvl = ((country_risk or {}).get(iso) or {}).get("level") or 0
        stake = 1 + (1.5 if iso in followed else 0) + (0.5 if lvl >= 4 else 0.25 if lvl == 3 else 0)
        rows.append({"iso": iso, "live": n, "base": round(b, 1), "ratio": round(ratio, 2), "level": lvl,
                     "outlets": (med or {}).get(iso, 0), "sources": (src or {}).get(iso, 0),
                     "priority": round(max(0.0, 1 - min(ratio, 1)) * stake, 3)})
    rows = [r for r in rows if r["ratio"] < 0.5]       # couverture partielle ou faible seulement
    rows.sort(key=lambda r: (-r["priority"], r["ratio"], r["iso"]))
    for i, r in enumerate(rows[:TOP], 1):
        r["rank"] = i
    return rows[:TOP]


def run(events, country_risk, settings, now, log=print, countries=None, base=None):
    """Étape de collecte.py : calcule et publie docs/data/couverture.js. Jamais d'exception."""
    try:
        med, src = outlets_by_country()
        rows = compute(events, baseline(), country_risk, followed_all(settings, countries, base, log), now, med, src)
        publish.write_js("couverture.js", "VS_COUV", {"generated": now.isoformat(), "min_base": MIN_BASE, "rows": rows,
                                                      "rule": "rang = manque de couverture (incidents de sécurité vus en 30 jours "
                                                              "rapportés à la moyenne mensuelle des 12 derniers mois) × enjeu"})
        if rows:
            log(f"  Couverture : {len(rows)} pays mal couverts ; à traiter d'abord : " + ", ".join(r["iso"] for r in rows[:3]))
        return rows
    except Exception as exc:
        log(f"  Couverture : sautée ({type(exc).__name__}: {exc})")
        return []
