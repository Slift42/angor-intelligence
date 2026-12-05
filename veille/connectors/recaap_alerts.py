"""ReCAAP ISC – alertes de piraterie et de vols à main armée contre les navires en Asie (v0.40).

https://www.recaap.org/alerts
Le centre d'échange d'informations de l'accord régional de coopération contre la piraterie en Asie (ReCAAP ISC,
Singapour, 21 États membres) publie des « Incident Alerts » et des avis quand une série d'attaques vise une zone :
vols à main armée dans les détroits de Malacca et de Singapour, enlèvements d'équipages en mers de Sulu et de Célèbes.

Lecture : liste de la page « Warnings and Alerts » (HTML, robots.txt sans restriction), chaque alerte étant un lien
vers un PDF (`/resources/ck/files/alerts/2026/ReCAAP ISC IA 02-2026 Sea Robbery Incidents in Straits of Malacca
Singapore_10 Nov 26.pdf`). La date est lue dans le titre (année du dossier à défaut). Une alerte n'a pas de date de
fin : elle est tenue pour en vigueur pendant `active_days` jours (90 par défaut). Les zones nommées dans le titre
donnent les pays riverains (config/transport_zones.json). Contenu public du ReCAAP ISC, cité avec attribution.

Sorties : les alertes en vigueur (section `transport.sea_recaap`, avis maritimes de la fiche pays et variable
`avis_maritime` du Foresight) et, dans le Fil, une ligne pour chaque alerte nouvelle (catégorie « criminalité »).
"""
import html
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote

from .. import http, transport
from ..model import to_iso

KIND = "events"
URL = "https://www.recaap.org/alerts"
SITE = "https://www.recaap.org"
SOURCE = "ReCAAP ISC"
LINK = re.compile(r'<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>', re.S | re.I)
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
DATE = re.compile(r"(\d{1,2})\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?(?:\s*(\d{4}|\d{2})\b)?", re.I)
YEAR_DIR = re.compile(r"/(20\d\d)/")
REF = re.compile(r"\bIA\s*(\d{2}-20\d\d)\b", re.I)


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def date_of(title, href):
    """Date de l'alerte : jour et mois du titre, année du titre ou du dossier (/alerts/2026/)."""
    found = list(DATE.finditer(title)) or list(DATE.finditer(unquote(href)))
    if not found:
        return None
    m = found[-1]
    year = m.group(3)
    if year:
        year = int(year) + (2000 if len(year) == 2 else 0)
    else:
        y = YEAR_DIR.search(href)
        year = int(y.group(1)) if y else None
    if not year:
        return None
    try:
        return datetime(year, MONTHS[m.group(2).lower()[:3]], int(m.group(1)), 12, tzinfo=timezone.utc)
    except ValueError:
        return None


def parse(page, now, active_days=90, regions=None):
    """Alertes en vigueur visant au moins un pays : [{id, ref, title, isos, regions, url, effective, updated, until}]."""
    regions = regions if regions is not None else transport.zones().get("maritime_regions", [])
    out, seen = [], set()
    for href, label in LINK.findall(page or ""):
        if "/alerts/" not in href and "/others/" not in href:
            continue
        title = _text(label) or unquote(href.rsplit("/", 1)[-1])
        when = date_of(title, href)
        if when is None or now - when > timedelta(days=active_days) or when > now + timedelta(days=1):
            continue
        low = title.lower().replace("&", " ")
        found = [r for r in regions if any(w in low for w in r.get("mots") or [])]
        isos = sorted({iso for r in found for iso in r.get("pays") or []})
        url = href if href.startswith("http") else SITE + ("" if href.startswith("/") else "/") + href
        if not isos or url in seen:
            continue
        seen.add(url)
        ref = REF.search(title)
        clean = re.sub(r"^ReCAAP ISC\s*(IA\s*\d{2}-20\d\d\s*)?", "", title).strip(" -_")
        out.append({"id": url.rsplit("/", 1)[-1][:120], "ref": f"ReCAAP IA {ref.group(1)}" if ref else "ReCAAP ISC",
                    "title": clean or title, "isos": isos, "regions": [{"fr": r["fr"], "en": r["en"]} for r in found],
                    "url": url.replace(" ", "%20"), "source": SOURCE, "effective": to_iso(when), "updated": to_iso(when),
                    "until": (when + timedelta(days=active_days)).date().isoformat(),
                    "summary": "ReCAAP ISC incident alert: a series of robberies or attacks against ships in this area."})
    return out


def fetch(cfg, ctx):
    page = http.get(URL, retries=1, timeout=40, robots=True).text
    days = int(cfg.get("active_days", 90))
    records = parse(page, ctx.now, days)
    n = transport.replace(ctx, "sea", records, SOURCE, lambda r: "crime", int(cfg.get("max_age_days", 7)), key="sea_recaap")
    ctx.log(f"  ReCAAP : {len(records)} alerte(s) en vigueur ({days} jours), {n} nouvelle(s)")
    return []
