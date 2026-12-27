"""Réglages d'une édition du Radar demandée depuis l'onglet « Analyste IA » (v0.211) : thème, zones, langue, dates, format.

Entrée : un dictionnaire {theme, zones, lang, period, from, to, format} venu de la base (donc à vérifier : clean() refuse
toute valeur inconnue). Sorties : zones par région (scope), dates (bounds), consigne ajoutée à la rédaction (brief), nom de
l'édition (title), coût estimé (estimate) et clé de série (series : deux éditions de même série se suivent d'une fois sur
l'autre). Aucune source extérieure ; noms de pays : config/radar_countries.json (CLDR).
"""
import json
from datetime import date, datetime, time, timedelta, timezone

from ..config import ROOT
from .regions import NAMES, REGIONS, countries_of, region_of

THEMES = ("both", "health", "security")
LANGS = ("fr", "en", "es")
FORMATS = ("short", "long")
AUTO_PERIODS = ("week", "two_weeks", "month")     # périodes qui se répètent : seules acceptées pour l'envoi automatique
PERIODS = AUTO_PERIODS + ("last7", "custom")
MAX_DAYS = 31
DEFAULT = {"theme": "both", "zones": [], "lang": "en", "period": "week", "from": None, "to": None, "format": "short"}

# domaines des fiches gardés selon le thème (HS : un fait de sûreté qui touche les soins ; G : situation de fond)
DOMAINS = {"both": ("H", "S", "HS", "G"), "health": ("H", "HS", "G"), "security": ("S", "HS", "G")}
HEALTH_LEADS = {"health", "earthquake", "cyclone", "storm", "flood", "wildfire", "volcano", "drought", "landslide",
                "extreme_temp", "infrastructure"}     # catégories proposées à la rédaction pour une édition santé
TITLES = {"both": {"en": "Health & Security Radar", "fr": "Radar Santé et Sûreté", "es": "Radar de Salud y Seguridad"},
          "health": {"en": "Health Radar", "fr": "Radar Santé", "es": "Radar de Salud"},
          "security": {"en": "Security & Safety Radar", "fr": "Radar Sûreté et Sécurité", "es": "Radar de Seguridad"}}
MARKS = {"both": {"en": "H&S", "fr": "S&S", "es": "S&S"}, "health": {"en": "H", "fr": "S", "es": "S"},
         "security": {"en": "S&S", "fr": "S&S", "es": "S"}}
LANG_NAME = {"fr": "French (France), with correct accents", "es": "Spanish (international, usted form)", "en": "American English"}


def _names():
    return json.loads((ROOT / "config" / "radar_countries.json").read_text(encoding="utf-8"))["names"]


def country(iso, lang="en"):
    row = _names().get(iso)
    return (row or {}).get(lang) or iso


def clean(raw):
    """Réglages vérifiés et complétés. Lève ValueError si une valeur est inconnue ou une date impossible."""
    raw = raw if isinstance(raw, dict) else {}
    o = {**DEFAULT, **{k: raw[k] for k in DEFAULT if raw.get(k) is not None}}
    for key, allowed in (("theme", THEMES), ("lang", LANGS), ("format", FORMATS), ("period", PERIODS)):
        if o[key] not in allowed:
            raise ValueError(f"{key} inconnu")
    if not isinstance(o["zones"], list) or len(o["zones"]) > 260:
        raise ValueError("zones illisibles")
    zones = sorted({str(z).upper() for z in o["zones"]})
    if any(z not in NAMES and not region_of(z) for z in zones):
        raise ValueError("zone inconnue")
    o["zones"] = zones
    if o["period"] == "custom":
        a, b = date.fromisoformat(str(o["from"])[:10]), date.fromisoformat(str(o["to"])[:10])
        if not 0 <= (b - a).days < MAX_DAYS:
            raise ValueError(f"période de 1 à {MAX_DAYS} jours")
        o["from"], o["to"] = a.isoformat(), b.isoformat()
    else:
        o["from"] = o["to"] = None
    return o


def scope(o):
    """{code de région: None (région entière) ou liste triée de pays} ; toutes les régions si aucune zone n'est choisie."""
    if not o["zones"]:
        return {code: None for code, _ in REGIONS}
    out = {}
    for code, _ in REGIONS:
        isos = sorted(z for z in o["zones"] if region_of(z) == code)
        if code in o["zones"] or (isos and set(isos) == set(countries_of(code))):
            out[code] = None
        elif isos:
            out[code] = isos
    return out


def bounds(o, now):
    """(début 00:00, fin) UTC des dates retenues. Une période se termine toujours un jour clos, sauf « custom » jusqu'à aujourd'hui
    (l'édition est alors gelée à l'heure où elle est écrite)."""
    now = now.astimezone(timezone.utc)
    today = now.date()
    if o["period"] == "custom":
        a, b = date.fromisoformat(o["from"]), date.fromisoformat(o["to"])
        if a > today:
            raise ValueError("période à venir")
        b = min(b, today)
    elif o["period"] == "last7":
        a, b = today - timedelta(days=7), today - timedelta(days=1)
    elif o["period"] == "month":
        b = today.replace(day=1) - timedelta(days=1)
        a = b.replace(day=1)
    else:
        b = today - timedelta(days=today.weekday() + 1)     # dernier dimanche clos
        a = b - timedelta(days=13 if o["period"] == "two_weeks" else 6)
    end = datetime.combine(b, time(23, 59, 59), timezone.utc)
    return datetime.combine(a, time(0, 0), timezone.utc), min(end, now.replace(microsecond=0))


def due(o, now):
    """L'envoi automatique est-il attendu aujourd'hui ? Hebdomadaire : dès le lundi 5 h UTC ; deux semaines : un lundi sur deux
    (compte continu, sans saut au changement d'année) ; mois : dès le 1er. La base garde une seule édition par période (auto_key) : pas de doublon."""
    now = now.astimezone(timezone.utc)
    if o["period"] not in AUTO_PERIODS:
        return False
    if o["period"] == "month":
        return now.day <= 7 and (now.day > 1 or now.hour >= 5)
    monday = now.date() - timedelta(days=now.weekday())
    if o["period"] == "two_weeks" and (monday.toordinal() // 7) % 2:
        return False
    return now.weekday() <= 2 and (now.weekday() > 0 or now.hour >= 5)   # rattrapage jusqu'au mercredi si le robot a sauté


def series(o):
    return "|".join([o["theme"], ",".join(o["zones"]) or "world", o["lang"], o["format"], o["period"]])


def title(o):
    return TITLES[o["theme"]][o["lang"]]


def region_name(code, isos, lang):
    """« Europe », ou « Europe : France, Belgique » quand seuls certains pays sont demandés."""
    from .lang import tr
    base = tr(NAMES[code], lang)
    if not isos:
        return base
    names = [country(i, lang) for i in isos]
    more = f" +{len(names) - 4}" if len(names) > 4 else ""
    return f"{base}{' : ' if lang == 'fr' else ': '}{', '.join(names[:4])}{more}"


def estimate(o, settings):
    """Coût estimé en USD : nombre de régions × coût moyen constaté d'une région dans ce format (config/radar.json)."""
    return round(len(scope(o)) * settings["ai"]["formats"][o["format"]]["usd_per_region"], 2)


def engine(o, settings):
    """Réglages de l'édition : mise en page et effort de recherche du format, nom de l'édition."""
    ai = settings.get("ai") or {}
    fmt = (ai.get("formats") or {}).get(o["format"], {})
    return {**settings, "brand": title(o), "mark": MARKS[o["theme"]][o["lang"]],
            "layout": {"compact": "calm_regions" if o["format"] == "short" else "off"},
            "ai": {**ai, **{k: v for k, v in fmt.items() if not k.startswith("_")}}}


def brief(o, reg, days):
    """Consigne propre à cette édition, ajoutée à la fin de la consigne de rédaction (elle l'emporte sur elle)."""
    lines = ["## Edition settings (these take precedence over everything above)", "",
             f"- Reporting period: {days} day(s). Write \"this week\" only if it is a seven-day period."]
    if o["theme"] == "health":
        lines.append('- Theme: HEALTH ONLY. Keep domains H, HS and G; drop pure security entries (S). Set "security" to "".')
    elif o["theme"] == "security":
        lines.append('- Theme: SECURITY AND SAFETY ONLY. Keep domains S, HS and G; drop pure health entries (H). Set "health" to "".')
    if reg.get("only"):
        names = ", ".join(f"{country(i)} ({i})" for i in reg["only"])
        lines.append(f"- Geography: ONLY {names}. Drop any entry about another country, unless it directly blocks travel to or "
                     "care in these countries. Aim for 2–4 entries per country; say plainly when nothing material changed.")
    if o["format"] == "short":
        lines.append("- Format: SHORT. At most 4 entries for the region, the ones most likely to change a decision. One sentence of "
                     "at most 28 words for each of changed, why, trav and desk. At most 3 watch and 3 ahead rows.")
    else:
        lines.append("- Format: LONG. 4–6 substantive entries, up to 8–10 when distinct, documented developments justify it.")
    if o["lang"] != "en":
        lines += [f"- Language: write every reader-facing text value in {LANG_NAME[o['lang']]}: health, security, place, head, adv, "
                  "date, changed, why, trav, desk, x, watch, closures, ahead and the \"supports\" of refs. Search in any language; "
                  "keep source titles as published.",
                  "- Keep in English, because the layout translates them: JSON keys and codes, the first word of \"ev\" (Confirmed, "
                  "Corroborated, Early signal, Disputed, Corrected), the first word of \"life\", the two values of \"shown_as\", and "
                  "\"None\" in adv. Details in parentheses are in the edition language."]
    lines.append('- "date" of every ref: YYYY-MM-DD. "date" of ahead rows starts with the day and the month ("12 Jan").')
    return "\n".join(lines)
