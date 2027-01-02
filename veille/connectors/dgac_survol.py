"""DGAC – restrictions de survol des zones de conflit pour les avions français (v0.231).

Page : https://www.ecologie.gouv.fr/politiques-publiques/restrictions-survol ; la « carte interactive » qu'elle propose
(https://salledelecture-ext.aviation-civile.gouv.fr/externe/DTA/carte_zones_conflits.html) affiche une image SVG qui contient,
en clair, une fiche par pays : {title, type « NOTAM » ou « AIC », ref, date, content}. C'est la source la plus parlante pour un
voyageur français : ce que la France demande aux compagnies françaises, pays par pays, avec la date de fin des NOTAM.

Lecture : l'adresse du SVG change à chaque mise à jour (date dans le nom) ; la page (quelques centaines d'octets) est lue à
chaque collecte, le SVG (1,2 Mo) seulement quand son nom change ou au bout de 12 heures. robots.txt : aucun sur ce serveur
(404) ; vérifié à chaque passage. Le texte officiel n'est pas recopié : Angor en tire une règle (`rule`) et une phrase à lui :
  eviter    : ne pas pénétrer dans l'espace aérien ;            partiel : idem, sauf routes ou dessertes précisées ;
  altitude  : rester au-dessus d'un niveau de vol (`fl`) ;      vigilance : vigilance accrue, analyse de risque ;
  zone      : une partie seulement du pays est visée ;
  ferme_fr  : fermé aux avions français (réciprocité).
Un NOTAM dont la date de fin est passée de plus de 3 jours n'est plus montré. Un NOTAM prolongé à l'identique (nouvelle
référence, même règle) n'est pas annoncé dans le Fil : seule une règle qui change l'est.
Sortie : section `transport.air_dgac`.
"""
import json
import re
from datetime import datetime, timedelta, timezone

from .. import http, transport
from ..model import parse_iso, to_iso

KIND = "events"
BASE = "https://salledelecture-ext.aviation-civile.gouv.fr/externe/DTA/"
URL = BASE + "carte_zones_conflits.html"
PAGE = "https://www.ecologie.gouv.fr/politiques-publiques/restrictions-survol"
SOURCE = "DGAC (France)"
SVG = re.compile(r'data="([\w./-]+\.svg)"', re.I)
REVOIR_H = 12
SAUF = re.compile(r"à l[’']exception|exception des|dans la partie de l[’']espace|54[eè]", re.I)
ZONE = re.compile(r"d[eé]finie? par les points|\bTMA\b", re.I)      # un morceau du pays, pas le pays
ENTRER = re.compile(r"ne pas (?:faire )?p[eé]n[eé]trer", re.I)
NIVEAU = re.compile(r"sup[eé]rieur ou [eé]gal au FL\s?(\d{2,3})", re.I)
DESSERTE = re.compile(r"ne pas desservir(?: ni [^.]{0,40})? l[’']a[eé]rodrome (?:de |d[’'])?([^(.]{3,50}?)\s*\(", re.I)


def regle(content):
    """(règle, niveau de vol, aérodrome non desservi) d'après le texte officiel, ou None si rien de connu."""
    t = re.sub(r"\s+", " ", content or "")
    if re.search(r"r[eé]ciprocit[eé]|except for french aircraft", t, re.I):
        return "ferme_fr", None, None
    d = DESSERTE.search(t)
    d = d.group(1).strip() if d else None
    fl = NIVEAU.search(t)
    fl = int(fl.group(1)) if fl else None
    if ENTRER.search(t) and ZONE.search(t) or fl and ZONE.search(t):
        return "zone", None, d
    if ENTRER.search(t):
        return ("partiel" if SAUF.search(t) else "eviter"), fl if SAUF.search(t) else None, d
    if fl:
        return "altitude", fl, d
    if re.search(r"vigilance accrue|extr[eê]me prudence", t, re.I):
        return "vigilance", None, d
    return None


def _date(s):
    m = re.match(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})$", (s or "").strip())
    try:
        return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)), 12, tzinfo=timezone.utc) if m else None
    except ValueError:
        return None


def lire(svg):
    """Fiches brutes {pays: {...}} contenues dans le SVG."""
    m = re.search(r"const\s+countryData\s*=\s*(?=\{)", svg or "")
    if not m:
        raise ValueError("fiches par pays introuvables dans la carte de la DGAC")
    return json.JSONDecoder().raw_decode(svg[m.end():])[0]


def parse(data, ctx):
    """([avis], [intitulés non reconnus], [NOTAM échus])"""
    out, perdus, echus = [], [], []
    alias = transport.zones().get("dgac_aliases", {})
    for name, x in (data or {}).items():
        item = ctx.countries.get(alias[name]) if name in alias else ctx.countries.by_country_name(x.get("title") or name)
        r = regle(x.get("content"))
        if not item or not r:
            perdus.append(name)
            continue
        notam, d = (x.get("type") or "").upper() == "NOTAM", _date(x.get("date"))
        if notam and d and d < ctx.now - timedelta(days=3):
            echus.append(name)
            continue
        isos = [item["iso2"]]
        rule, fl, sans = r
        ref = f"{(x.get('type') or '').upper()} {x.get('ref') or ''}".strip()
        out.append({"id": f"dgac-{isos[0].lower()}", "ref": ref, "title": f"{item['name_en']}: French notice to airlines", "isos": isos,
                    "url": PAGE, "source": SOURCE, "rule": rule, "fl": fl, "not_served": sans, "sig": f"{rule}|{fl}|{sans}",
                    "effective": None if notam or not d else to_iso(d), "updated": None,
                    "until": d.date().isoformat() if notam and d and d.year < 2035 else None,
                    "summary": "France (DGAC): " + transport.phrase(rule, fl, "en") + "."})
        if isos == ["UA"] and "ROSTOV" in (x.get("content") or "").upper():   # la même fiche vise l'ouest de la Russie
            out.append({**out[-1], "id": "dgac-ru-ouest", "isos": ["RU"], "title": "Western Russia: French notice to airlines",
                        "rule": "zone", "sig": "zone|200nm", "summary": "France (DGAC): " + transport.phrase("zone", None, "en") + "."})
    return out, perdus, echus


def fetch(cfg, ctx):
    page = http.get(URL, retries=1, timeout=30, robots=True).text
    m = SVG.search(page)
    if not m:
        raise ValueError(f"image de la carte introuvable (début de la réponse : {page[:120]!r})")
    mem = ctx.state.setdefault("dgac_survol", {})
    last = parse_iso(mem.get("at")) if mem.get("at") else None
    before = transport.section(ctx.state, "air_dgac")
    if before and mem.get("svg") == m.group(1) and last and ctx.now - last < timedelta(hours=REVOIR_H):
        ctx.log(f"  DGAC : carte inchangée ({len(before)} avis gardés)")
        return []
    records, perdus, echus = parse(lire(http.get(BASE + m.group(1), retries=1, timeout=60, robots=True).text), ctx)
    if not records:
        raise ValueError("aucun avis lu dans la carte de la DGAC")
    for r in records:    # datés de nouveau seulement si la règle change
        old = before.get(r["id"])
        r["updated"] = old["updated"] if old and old.get("sig") == r["sig"] and old.get("updated") else to_iso(ctx.now)
    n = transport.replace(ctx, "air", records, SOURCE, lambda r: "armed_conflict", int(cfg.get("max_age_days", 7)),
                          key="air_dgac", announce=bool(before))     # première lecture : apprise en silence
    mem.update(svg=m.group(1), at=to_iso(ctx.now))
    ctx.log(f"  DGAC : {len(records)} avis de survol, {n} nouveau(x) ou modifié(s)"
            + (f" ; échus, non repris : {', '.join(echus)}" if echus else "")
            + (f" ; ⚠ non compris : {', '.join(perdus)}" if perdus else ""))
    return []
