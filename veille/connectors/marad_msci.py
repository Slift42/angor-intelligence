"""MARAD – avis de sûreté maritime MSCI en vigueur (administration maritime des États-Unis, v0.39).

https://www.maritime.dot.gov/msci-advisories
Les avis MSCI (Maritime Security Communications with Industry) signalent aux navires de commerce les menaces dans une
zone : attaques contre les navires (mer Rouge, détroit d'Ormuz), opérations militaires (mer Noire), piraterie, vols à
main armée et enlèvements contre rançon (golfe de Guinée, golfe d'Aden, océan Indien). Chacun a un numéro (2026-013),
une date d'effet et une date d'expiration ; sept à dix sont en vigueur à un moment donné.

Lecture : tableau « Active Advisories » de la page (HTML, robots.txt respecté) ; colonnes titre (lien vers l'avis),
statut, date d'effet, date d'expiration (mm/jj/aaaa). Les zones nommées dans le titre donnent les pays riverains
exposés (config/transport_zones.json, `maritime_regions`) ; un avis « Global » ou « Worldwide » ne vise aucun pays et
n'est pas retenu. Domaine public (gouvernement des États-Unis).

Sorties : la liste des avis en vigueur (état `transport.sea`, voir veille/transport.py) et, dans le Fil, une ligne pour
chaque avis nouveau ou révisé (catégorie « criminalité » pour la piraterie, « conflit armé » sinon, gravité 2).
"""
import html
import re
from datetime import datetime, timezone

from .. import http, transport
from ..model import to_iso

KIND = "events"
URL = "https://www.maritime.dot.gov/msci-advisories"
SITE = "https://www.maritime.dot.gov"
SOURCE = "MARAD – MSCI"
ROW = re.compile(r"<tr\b.*?</tr>", re.S | re.I)
LINK = re.compile(r'<a[^>]+href="([^"]*/msci/[^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
REF = re.compile(r"\b(20\d\d-\d{3})\b")
PIRACY = re.compile(r"pira|robbery|kidnap", re.I)


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _iso(m):
    try:
        return to_iso(datetime(int(m.group(3)), int(m.group(1)), int(m.group(2)), 12, tzinfo=timezone.utc))
    except ValueError:
        return None


def regions_of(title, regions):
    low = title.lower()
    return [r for r in regions if any(w in low for w in r.get("mots") or [])]


def parse(page, regions=None):
    """Avis en vigueur visant au moins un pays : [{id, ref, title, isos, regions, url, effective, updated, until}]."""
    regions = regions if regions is not None else transport.zones().get("maritime_regions", [])
    active = re.split(r"Cancelled Advisories", page or "", flags=re.I)[0]   # le second tableau liste les avis levés
    out, seen = [], set()
    for row in ROW.findall(active):
        m = LINK.search(row)
        if not m:
            continue
        text = _text(row)
        if re.search(r"\bcancel", text, re.I):
            continue
        href, title = m.group(1), _text(m.group(2))
        ref = (REF.search(title) or REF.search(href) or [None, None])[1]
        title = re.sub(r"^\s*20\d\d-\d{3}\s*[-–:]?\s*", "", title)
        found = regions_of(title, regions)
        isos = sorted({iso for r in found for iso in r.get("pays") or []})
        key = ref or href
        if not isos or key in seen:
            continue
        seen.add(key)
        dates = [d for d in (_iso(x) for x in DATE.finditer(text)) if d]
        out.append({"id": key, "ref": f"MSCI {ref}" if ref else "", "title": title, "isos": isos,
                    "regions": [{"fr": r["fr"], "en": r["en"]} for r in found],
                    "url": href if href.startswith("http") else SITE + href, "source": SOURCE,
                    "effective": dates[0] if dates else None, "updated": dates[0] if dates else None,
                    "until": dates[1][:10] if len(dates) > 1 else None,
                    "summary": "US Maritime Administration security advisory for commercial shipping in this area."})
    return out


def fetch(cfg, ctx):
    records = parse(http.get(URL, retries=1, timeout=40, robots=True).text)
    cat = lambda r: "crime" if PIRACY.search(r["title"]) else "armed_conflict"  # noqa: E731
    n = transport.replace(ctx, "sea", records, SOURCE, cat, int(cfg.get("max_age_days", 7)))
    ctx.log(f"  MARAD MSCI : {len(records)} avis maritime(s) en vigueur, {n} nouveau(x) ou révisé(s)")
    return []
