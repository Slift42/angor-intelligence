"""Australie (DFAT) – Smartraveller, conseils aux voyageurs de 175 à 180 destinations (v0.41, séance autonome du 04/12).

Source : export public et gratuit https://www.smartraveller.gov.au/destinations-export, annoncé par DFAT sur la page
« Resources » de Smartraveller (« free public API ») à côté des flux RSS de mises à jour.
Licence : « latest Creative Commons Attribution licence » (aujourd'hui CC BY 4.0) pour tout le site, sauf les armoiries,
les logos DFAT et Smartraveller et les marques (https://www.smartraveller.gov.au/copyright). Crédit demandé :
« Department of Foreign Affairs and Trade's Smartraveller website, www.smartraveller.gov.au ».
On ne lit que le niveau d'avis, le nom du pays, la date et le lien (pas de texte des avis).

Premier avis gouvernemental d'Océanie et d'Asie-Pacifique dans la note pays : Smartraveller suit de près le Pacifique
Sud, l'Asie du Sud-Est et la Papouasie-Nouvelle-Guinée, peu couverts par les avis européens et nord-américains.

Niveaux Smartraveller (même échelle 1-4 que les États-Unis et le Canada) :
  1 Exercise normal safety precautions · 2 Exercise a high degree of caution
  3 Reconsider your need to travel     · 4 Do not travel
« max » = niveau le plus sévère cité dans un champ d'avis de l'enregistrement (avis régionaux : « Do not travel to … »),
« base » = niveau général du pays, « parts » = max > base.

Le format exact de l'export n'est pas documenté (le cloud de développement n'y accède pas) : la lecture est tolérante.
Elle accepte du JSON (liste, objet, objets imbriqués) ou du XML, cherche dans chaque enregistrement un pays (code ISO
à 2 lettres ou nom) et un niveau (phrase officielle, de préférence, ou nombre de 1 à 4 dans un champ « level »).
Si rien n'est reconnu, la source lève une erreur explicite (visible dans « État des sources »).
Le serveur retient jusqu'au délai d'attente les requêtes dont l'en-tête User-Agent contient une adresse web ou
e-mail : l'agent de la veille n'en contient pas, ne pas en ajouter."""
import json
import re

from .. import http
from .rss import _local, parse_xml

KIND = "advisories"
URL = "https://www.smartraveller.gov.au/destinations-export"
WEB = "https://www.smartraveller.gov.au"
PHRASES = [(4, re.compile(r"\bdo not travel\b", re.I)),
           (3, re.compile(r"\breconsider (?:your )?need to travel\b", re.I)),
           (2, re.compile(r"\bexercise (?:a )?high degree of caution\b", re.I)),
           (1, re.compile(r"\bexercise normal safety precautions\b", re.I))]
LABELS = {1: "Exercise normal safety precautions", 2: "Exercise a high degree of caution",
          3: "Reconsider your need to travel", 4: "Do not travel"}
ISO_KEYS = ("alpha2", "iso2", "iso", "iso_code", "country_code", "countrycode", "code")
NAME_KEYS = ("country", "destination", "name", "title", "country_name")
# Champs du niveau général, par ordre de préférence (le premier trouvé l'emporte)
OVERALL_KEYS = ("overall_advice_level", "overall_level", "overall_advice", "overall", "advice_level", "level", "advice")
URL_KEYS = ("pageurl", "page_url", "url", "path", "link", "view_node")
DATE_KEYS = ("published", "updated", "last_updated", "changed", "date", "modified", "issued")
# Textes libres (« latest update ») : ils citent souvent un autre pays ou un ancien niveau, on ne les lit pas
FREE_TEXT = re.compile(r"update|summary|body|description|content", re.I)
ALIASES = {"timor-leste": "TL", "east timor": "TL", "türkiye": "TR", "turkiye": "TR", "burma": "MM",
           "myanmar (burma)": "MM", "democratic republic of the congo": "CD", "republic of the congo": "CG",
           "congo (republic of)": "CG", "côte d'ivoire": "CI", "cote d'ivoire": "CI", "eswatini": "SZ",
           "the bahamas": "BS", "the gambia": "GM", "federated states of micronesia": "FM", "micronesia": "FM",
           "palestinian territories": "PS", "israel and the palestinian territories": "IL",
           "north korea": "KP", "south korea": "KR", "laos": "LA", "vietnam": "VN", "cabo verde": "CV",
           "hong kong": "HK", "macau": "MO", "taiwan": "TW", "pacific islands": None}


def level_of_text(text, first=False):
    """Niveau (1-4) de la phrase officielle la plus sévère du texte (ou, avec first=True, de la première citée :
    « Exercise a high degree of caution in Thailand overall. Do not travel to … » → 2), ou None."""
    found = [(m.start(), lvl) for lvl, rx in PHRASES for m in [rx.search(str(text or ""))] if m]
    if not found:
        return None
    return min(found)[1] if first else max(lvl for _, lvl in found)


def _flat(rec, prefix=""):
    """Paires (clé en minuscules, valeur) de l'enregistrement, sous-objets compris (« country.alpha2 »…)."""
    for k, v in rec.items():
        key = f"{prefix}{str(k).lower()}"
        if isinstance(v, dict):
            yield key, v
            yield from _flat(v, key + ".")
        elif isinstance(v, list) and v and all(not isinstance(x, (dict, list)) for x in v):
            yield key, " ; ".join(str(x) for x in v)
        else:
            yield key, v


def _leaf(key):
    return key.rsplit(".", 1)[-1]


def _country(ctx, pairs):
    for key, v in pairs:
        if _leaf(key) in ISO_KEYS and isinstance(v, str) and len(v.strip()) == 2:
            item = ctx.countries.get(v.strip().upper())
            if item:
                return item
    for key, v in pairs:
        if (_leaf(key) in NAME_KEYS or key.split(".")[0] in NAME_KEYS) and isinstance(v, str) and v.strip():
            name = re.sub(r"\s+", " ", re.sub(r"(?i)\s*[-–|:]?\s*travel advi(?:ce|sory)\b.*$", "", v)).strip()
            low = name.lower()
            if low in ALIASES:
                if ALIASES[low] is None:
                    return None
                item = ctx.countries.get(ALIASES[low])
            else:
                item = ctx.countries.by_country_name(name)
            if item:
                return item
    return None


def _levels(pairs):
    """(niveau général, niveau le plus sévère cité dans un champ d'avis)."""
    overall, worst = None, None
    by_leaf = {}
    for key, v in pairs:
        if isinstance(v, (dict, list)) or FREE_TEXT.search(_leaf(key)):
            continue
        by_leaf.setdefault(_leaf(key), []).append(v)
    for k in OVERALL_KEYS:
        for v in by_leaf.get(k, []):
            lvl = level_of_text(v, first=True)
            if lvl is None and "level" in k:
                try:
                    n = int(str(v).strip().split()[-1] if str(v).strip().lower().startswith("level") else str(v).strip())
                    lvl = n if 1 <= n <= 4 else None
                except (TypeError, ValueError):
                    lvl = None
            if lvl:
                overall = lvl
                break
        if overall:
            break
    for k, vals in by_leaf.items():
        if "advice" in k or "level" in k or "region" in k:
            for v in vals:
                lvl = level_of_text(v)
                if lvl:
                    worst = max(worst or 0, lvl)
    return overall, max(worst or 0, overall or 0) or None


def _first(pairs, keys):
    for key, v in pairs:
        if _leaf(key) in keys and isinstance(v, str) and v.strip():
            return v.strip()
    return None


def _records(data):
    """Enregistrements candidats : tout objet (dict) du document, à n'importe quelle profondeur."""
    if isinstance(data, dict):
        yield data
        for v in data.values():
            if isinstance(v, (dict, list)):
                yield from _records(v)
    elif isinstance(data, list):
        for v in data:
            yield from _records(v)


def _xml_records(content):
    root = parse_xml(content)
    for el in root.iter():
        kids = list(el)
        if kids and all(len(list(c)) == 0 for c in kids):
            yield {_local(c.tag): (c.text or "").strip() for c in kids}


def parse(content, ctx):
    text = content.decode("utf-8", "replace") if isinstance(content, bytes) else str(content)
    try:
        records = list(_records(json.loads(text)))
    except ValueError:
        try:
            records = list(_xml_records(content if isinstance(content, bytes) else text.encode()))
        except Exception:   # page HTML (maintenance, blocage) : rien de lisible, erreur explicite plus bas
            records = []
    out = {}
    for rec in records:
        pairs = list(_flat(rec))
        overall, worst = _levels(pairs)
        if not overall:
            continue
        item = _country(ctx, pairs)
        if not item:
            continue
        url = _first(pairs, URL_KEYS) or ""
        url = url if url.startswith("http") else (WEB + url if url.startswith("/") else WEB + "/destinations")
        iso = item["iso2"]
        prev = out.get(iso)
        if prev and prev["max"] >= worst:
            continue
        parts = worst > overall
        out[iso] = {"level": overall, "base": overall, "max": worst, "parts": parts, "scale": 4,
                    "label": LABELS[overall] + (f" – {LABELS[worst].lower()} to parts" if parts else ""),
                    "url": url, "updated": _first(pairs, DATE_KEYS)}
    return out


def fetch(cfg, ctx):
    # export de ≈ 280 Ko produit à la volée : le serveur met parfois plus de 45 s à répondre (PC de Stef, 05/12)
    r = http.get(cfg.get("url", URL), retries=2, timeout=int(cfg.get("timeout", 120)))
    out = parse(r.content, ctx)
    if not out:
        raise ValueError("Smartraveller : aucun avis reconnu dans l'export (format changé ?)")
    return out
