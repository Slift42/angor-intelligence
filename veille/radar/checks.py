"""Contrôles automatiques d'une édition du Radar (sans IA, sans réseau) et mise au format.

Ce module garantit ce que le prompt d'origine demande de vérifier avant diffusion : les 14 régions avec une phrase santé
et une phrase sûreté, des identifiants uniques, des couleurs et des domaines valides, aucune source publiée après la
clôture, pas de vert (événement clos) sans autorité nommée, des références existantes, l'anglais américain, pas de
consigne creuse (« monitor the situation »). Il corrige ce qui peut l'être sans jugement (orthographe, numérotation,
vert sans autorité ramené en jaune) et consigne le reste dans le journal interne (edition["log"]["checks"]).
Sorties : normalize_card(), merge_refs(), run(), brief().
"""
import re
from datetime import datetime

from .regions import NAMES, REGIONS

PRIORITIES = ["red", "orange", "yellow", "green", "gray"]
DOMAINS = {"H": "HEALTH", "S": "SECURITY", "HS": "HEALTH & SECURITY", "G": "BASELINE"}
FIELDS = ("place", "head", "pr", "life", "adv", "ev", "date", "changed", "why", "trav", "desk")
TEXT_FIELDS = ("place", "head", "life", "adv", "ev", "date", "changed", "why", "trav", "desk", "x")
AUTHORITY_WORDS = ("ministry", "minister", "who", "cdc", "ecdc", "government", "president", "order", "decree", "authority",
                   "authorities", "agency", "ministère", "ministre", "oms", "gouvernement", "président", "décret", "autorité", "agence",
                   "préfecture", "ministerio", "ministro", "gobierno", "autoridad", "agencia", "comisión", "policía", "oficina", "africa cdc", "paho", "department", "office", "commission", "police")
GENERIC = re.compile(r"\b(monitor the situation|exercise caution|remain vigilant|stay alert)\b", re.I)

# Orthographe britannique → américaine (mots entiers ; la casse du premier caractère est conservée)
US_SPELLING = {
    "travellers": "travelers", "traveller": "traveler", "travelling": "traveling", "travelled": "traveled",
    "colour": "color", "colours": "colors", "centre": "center", "centres": "centers", "programme": "program",
    "programmes": "programs", "diarrhoea": "diarrhea", "haemorrhagic": "hemorrhagic", "anaemia": "anemia",
    "oesophageal": "esophageal", "paediatric": "pediatric", "defence": "defense", "offence": "offense",
    "licence": "license", "organisation": "organization", "organisations": "organizations", "organise": "organize",
    "organised": "organized", "recognised": "recognized", "prioritise": "prioritize", "prioritised": "prioritized",
    "neighbourhood": "neighborhood", "neighbourhoods": "neighborhoods", "neighbouring": "neighboring",
    "practise": "practice", "behaviour": "behavior", "labour": "labor", "favour": "favor", "honour": "honor",
    "cancelled": "canceled", "cancelling": "canceling", "fulfil": "fulfill", "enrol": "enroll", "analyse": "analyze",
    "analysed": "analyzed", "mobilise": "mobilize", "mobilised": "mobilized", "authorised": "authorized",
    "hospitalised": "hospitalized", "hospitalisation": "hospitalization", "immunisation": "immunization",
    "metres": "meters", "metre": "meter", "kilometres": "kilometers", "kilometre": "kilometer", "litres": "liters",
    "tonnes": "metric tons", "storey": "story", "kerb": "curb", "tyre": "tire", "tyres": "tires", "aluminium": "aluminum",
    "fuelling": "fueling", "modelling": "modeling", "cheque": "check", "grey": "gray", "manoeuvre": "maneuver",
}
_US_RE = re.compile(r"\b(" + "|".join(sorted(US_SPELLING, key=len, reverse=True)) + r")\b", re.I)


def americanize(text):
    """Remplace l'orthographe britannique courante par l'américaine."""
    def sub(m):
        word = m.group(0)
        new = US_SPELLING[word.lower()]
        return new[:1].upper() + new[1:] if word[:1].isupper() else new
    return _US_RE.sub(sub, text or "")


def _number(value, default):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _pin(pin):
    """[lat, lon] valide (arrondi au millième) ou None."""
    try:
        lat, lon = float(pin[0]), float(pin[1])
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    return [round(lat, 3), round(lon, 3)] if -90 <= lat <= 90 and -180 <= lon <= 180 else None


def normalize_card(c, code):
    """Fiche au format standard (champs manquants complétés, valeurs hors liste corrigées). Renvoie (fiche, remarques)."""
    notes = []
    out = {k: str(c.get(k) or "").strip() for k in FIELDS}
    out["r"] = code
    out["d"] = c.get("d") if c.get("d") in DOMAINS else "S"
    if out["pr"] not in PRIORITIES:
        notes.append(f"priorité « {out['pr']} » inconnue, ramenée à yellow")
        out["pr"] = "yellow"
    out["refs"] = [str(r) for r in (c.get("refs") or [])]
    out["impact"] = max(1, min(5, _number(c.get("impact"), 3)))
    out["pin"] = _pin(c.get("pin"))
    if c.get("x"):
        out["x"] = str(c["x"]).strip()
    out["iso"] = [str(i).upper()[:2] for i in (c.get("iso") or []) if isinstance(i, str) and len(i) == 2]
    if c.get("icon"):
        out["icon"] = str(c["icon"])
    for k in FIELDS:
        if not out[k] and k not in ("adv",):
            notes.append(f"champ « {k} » vide")
    if not out["adv"]:
        out["adv"] = "None"
    return out, notes


def merge_refs(regions):
    """Rassemble les références des régions en une seule liste R01, R02… et réécrit les renvois des fiches.
    Une même URL n'est numérotée qu'une fois. Chaque région arrive avec ses propres clés (ex. « 1 », « 2 »).
    Renvoie (annexe {R01: référence}, {code région: {clé locale: R..}})."""
    refs, by_url, locals_ = {}, {}, {}
    for reg in regions:
        local = locals_.setdefault(reg["code"], {})
        for key, ref in (reg.pop("refs", None) or {}).items():
            url = (ref.get("url") or "").strip()
            if url and url in by_url:
                local[str(key)] = by_url[url]
                continue
            new = f"R{len(refs) + 1:02d}"
            refs[new] = {k: str(ref.get(k) or "") for k in ("publisher", "issuer", "title", "date", "url", "supports")}
            local[str(key)] = new
            if url:
                by_url[url] = new
        for c in reg.get("cards", []):
            c["refs"] = [local[r] for r in c.get("refs", []) if r in local]
    return refs, locals_


def renumber(regions):
    """Identifiants stables et uniques : <région>-<domaine><nn> (04-S01, 07-HS01, 14-G01).
    Renvoie {code région: {ancien identifiant: nouveau}}."""
    mapping = {}
    for reg in regions:
        seen, local = {}, mapping.setdefault(reg["code"], {})
        for c in reg.get("cards", []):
            seen[c["d"]] = seen.get(c["d"], 0) + 1
            new = f"{reg['code']}-{c['d']}{seen[c['d']]:02d}"
            if c.get("id"):
                local[str(c["id"])] = new
            c["id"] = new
    return mapping


def _date(s):
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s or "")
    if m:
        return datetime(int(m[1]), int(m[2]), int(m[3])).date()
    m = re.search(r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (\d{4})", s or "")
    if m:
        return datetime.strptime(f"{m[1]} {m[2]} {m[3]}", "%d %b %Y").date()
    return None


def run(edition):
    """Contrôle et corrige l'édition en place. Renvoie la liste des remarques (aussi rangée dans log.checks)."""
    issues = []
    freeze = datetime.fromisoformat(edition["freeze"]).date()
    codes = [r.get("code") for r in edition["regions"]]
    options = edition.get("options") or {}
    us_english, theme = options.get("lang", "en") == "en", options.get("theme", "both")
    for code, name in REGIONS:
        if code not in codes and code in (edition.get("codes") or NAMES):
            issues.append(f"région {code} {name} absente : ajoutée comme lacune de couverture")
            edition["regions"].append({"code": code, "name": name, "health": "", "security": "", "cards": [],
                                       "coverage": "gap"})
    edition["regions"].sort(key=lambda r: r["code"])
    for reg in edition["regions"]:
        for k in ("health", "security"):
            if theme not in ("both", k):
                reg[k] = ""
                continue
            if not reg.get(k):
                reg[k] = "No assessment could be produced for this edition; see the coverage note."
                issues.append(f"région {reg['code']} : phrase {k} manquante")
            reg[k] = americanize(reg[k]) if us_english else reg[k]
        for c in reg.get("cards", []):
            for k in TEXT_FIELDS:
                if c.get(k) and us_english:
                    c[k] = americanize(c[k])
            if c["pr"] == "green" and (not c["refs"] or not any(w in c["ev"].lower() for w in AUTHORITY_WORDS)):
                issues.append(f"{c['id']} : vert sans autorité ni source nommée → ramené en jaune")
                c["pr"] = "yellow"
            for k in ("trav", "desk"):
                if GENERIC.search(c.get(k, "")) and not re.search(r"\b(if|when|until|trigger)\b", c[k], re.I):
                    issues.append(f"{c['id']} : consigne générique dans « {k} » sans indicateur précis")
            for r in c["refs"]:
                if r not in edition["refs"]:
                    issues.append(f"{c['id']} : référence {r} absente de l'annexe")
    for key, ref in edition["refs"].items():
        d = _date(ref.get("date"))
        if d and d > freeze:
            issues.append(f"{key} publiée le {d} après la clôture ({freeze}) : à retirer ou à garder pour la semaine suivante")
        if ref.get("url") and not ref["url"].startswith(("http://", "https://")):
            issues.append(f"{key} : adresse invalide « {ref['url'][:60]} »")
    ids = [c["id"] for r in edition["regions"] for c in r.get("cards", [])]
    if len(ids) != len(set(ids)):
        issues.append("identifiants en double")
    edition.setdefault("log", {})["checks"] = issues
    return issues


def brief(edition, n=10):
    """Les fiches du « 60-second read » : rouges puis oranges, par impact décroissant (6 à 10)."""
    cards = [c for r in edition["regions"] for c in r.get("cards", []) if c["pr"] in ("red", "orange")]
    cards.sort(key=lambda c: (PRIORITIES.index(c["pr"]), -c.get("impact", 3), c["id"]))
    return [c["id"] for c in cards[:n]]
