"""FAA – interdictions et avis de vol au-dessus des zones de conflit (États-Unis, v0.43).

https://www.faa.gov/air_traffic/publications/us_restrictions
L'administration fédérale de l'aviation américaine interdit à ses exploitants certains espaces aériens (SFAR, NOTAM
« KICZ » d'interdiction : Afghanistan, Biélorussie, Haïti, Iran, Irak, Corée du Nord, Libye, Russie, Somalie, Syrie,
Ukraine, Yémen) ou les met en garde (NOTAM KICZ d'avis : Mali, Arabie saoudite, golfe Persique, Mexique, Colombie,
Équateur, Panama, Amérique centrale…). C'est le pendant américain des bulletins CZIB de l'EASA : les deux se recoupent
(un espace visé par les deux autorités est un signal plus fort) et se complètent (Haïti, Corée du Nord, Amérique
latine pour la FAA seule).

Lecture : la page (HTML, robots.txt sans restriction sur ce chemin) a une section par pays, titrée <h2>, suivie de
liens vers les documents. Un pays est retenu s'il a au moins un document « SFAR » ou « Prohibit… » (interdiction) ou
« Advisory » (avis) ; les entrées domestiques, procédurales ou réglementaires (Bahamas, Canada, Cuba, États-Unis,
océan Pacifique) sont ignorées. La page ne date pas ses entrées : la date de mise à jour de la page (« Last updated »)
sert de date de première lecture ; ensuite, un pays n'est daté de nouveau (et signalé « Revised ») que si sa liste de
documents change. Domaine public (gouvernement des États-Unis).

Sorties : section `transport.air_faa` (espaces aériens de la fiche pays, variable `czib_actif` du Foresight) et, dans le
Fil, une ligne pour chaque pays nouvellement visé.
"""
import hashlib
import html
import re
from datetime import datetime, timezone

from .. import http, transport
from ..model import to_iso
from .easa_czib import isos_of

KIND = "events"
URL = "https://www.faa.gov/air_traffic/publications/us_restrictions"
SITE = "https://www.faa.gov"
SOURCE = "FAA – KICZ / SFAR"
H2 = re.compile(r"<h2[^>]*>(.*?)</h2>", re.S | re.I)
LINK = re.compile(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
UPDATED = re.compile(r"Last updated:?\s*(?:<[^>]+>\s*)*(?:\w+day,\s*)?([A-Z][a-z]+ \d{1,2}, \d{4})", re.I)
SKIP = {"united states", "bahamas", "canada", "cuba", "pacific ocean"}
PROHIBIT = re.compile(r"\bSFAR\b|prohibit", re.I)
ADVISORY = re.compile(r"advisory", re.I)


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def page_date(page):
    m = UPDATED.search(page or "")
    if not m:
        return None
    try:
        return to_iso(datetime.strptime(m.group(1), "%B %d, %Y").replace(hour=12, tzinfo=timezone.utc))
    except ValueError:
        return None


def parse(page, ctx, aliases=None):
    """Pays visés : [{id, ref, title, isos, url, effective, updated, until, level}] (« prohibition » ou « advisory »)."""
    aliases = aliases if aliases is not None else transport.zones().get("easa_aliases", {})
    page = page or ""
    start = re.search(r"Alphabetical List by Country", page, re.I)
    body = page[start.end():] if start else page
    heads = list(H2.finditer(body))
    updated = page_date(page)
    out, seen = [], set()
    for k, h in enumerate(heads):
        name = _text(h.group(1))
        if not name or name.lower() in SKIP or len(name) > 60:
            continue
        chunk = body[h.end(): heads[k + 1].start() if k + 1 < len(heads) else len(body)]
        docs = [(href, _text(t)) for href, t in LINK.findall(chunk) if "back to top" not in _text(t).lower()]
        prohib = [d for d in docs if PROHIBIT.search(d[1]) or PROHIBIT.search(d[0])]
        advis = [d for d in docs if ADVISORY.search(d[1]) or ADVISORY.search(d[0])]
        main = (prohib or advis or [None])[0]
        if not main:
            continue
        isos = isos_of({"country": name, "name": name}, ctx, aliases)
        if not isos or name in seen:
            continue
        seen.add(name)
        level = "prohibition" if prohib else "advisory"
        href, label = main
        url = href if href.startswith("http") else SITE + ("" if href.startswith("/") else "/") + href
        ref = re.search(r"(SFAR\s*\d+|A\d{4}/\d{2})", label) or re.search(r"(SFAR[_\s-]*\d+|A\d{4}[-_/]\d{2})", href, re.I)
        out.append({"id": "faa-" + re.sub(r"\W+", "-", name.lower()).strip("-"), "level": level,
                    "sig": hashlib.sha1("|".join(sorted(d[0] for d in prohib + advis)).encode()).hexdigest()[:12],
                    "ref": "FAA " + (re.sub(r"[_-]", " ", ref.group(1)).upper() if ref else "KICZ"),
                    "title": f"{name}: " + ("US flight prohibition" if level == "prohibition" else "US advisory for operators"),
                    "isos": isos, "url": url.replace(" ", "%20"), "source": SOURCE, "effective": updated,
                    "updated": updated, "until": None,
                    "summary": "FAA " + ("prohibits US operators from flying in" if level == "prohibition" else
                                         "advises US operators to exercise caution in") + f" the airspace of {name}."})
    return out


def fetch(cfg, ctx):
    page = http.get(URL, retries=1, timeout=40, robots=True).text
    records = parse(page, ctx)
    if not records:
        raise ValueError(f"aucun pays lu sur la page (début de la réponse : {page[:120]!r})")
    # la page n'a qu'une date pour tous les pays : un pays garde sa date tant que ses documents ne changent pas
    before = transport.section(ctx.state, "air_faa")
    for r in records:
        old = before.get(r["id"])
        if old and old.get("sig") == r["sig"]:
            r["updated"], r["effective"] = old.get("updated"), old.get("effective")
        elif old or not r["updated"]:
            r["updated"] = to_iso(ctx.now)
    n = transport.replace(ctx, "air", records, SOURCE, lambda r: "armed_conflict", int(cfg.get("max_age_days", 7)),
                          key="air_faa")
    nb = sum(r["level"] == "prohibition" for r in records)
    ctx.log(f"  FAA : {len(records)} pays visés ({nb} interdiction(s), {len(records) - nb} avis), {n} nouveau(x)")
    return []
