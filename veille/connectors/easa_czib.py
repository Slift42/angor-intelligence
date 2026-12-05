"""EASA – bulletins d'information sur les zones de conflit (CZIB), espaces aériens à éviter (v0.39).

https://www.easa.europa.eu/en/domains/air-operations/czibs
L'Agence de l'Union européenne pour la sécurité aérienne publie, pour chaque pays dont l'espace aérien est exposé à un
conflit (missiles sol-air, drones, interférences GNSS, risque d'erreur d'identification), un bulletin qui recommande aux
compagnies d'éviter tout ou partie de cet espace. Une quinzaine de bulletins sont en vigueur à un moment donné (Russie,
Ukraine, Iran, Irak, golfe Persique, Liban, Soudan, Sahel…).

Lecture : export JSON de la liste (`/czibs/export-json`, sans paramètre : le robots.txt de l'EASA interdit les adresses
avec « ? ») et flux RSS (`/czibs/feed.xml`) pour l'adresse et le numéro de chaque bulletin. Champs de l'export : `Nid`,
`name` (« Airspace of Iran »), `country`, `status` (Active / Withdrawn), `issued_date`, `valid_until_date` (jj/mm/aaaa),
`updated` (balise <time datetime=…>). La date de fin de validité de l'export peut retarder sur la page : le statut
« Active » fait foi. Contenu public de l'EASA, réutilisé avec attribution.

Sorties : la liste des bulletins en vigueur (état `transport.air`, voir veille/transport.py) et, dans le Fil, une ligne
pour chaque bulletin nouveau ou révisé (catégorie « conflit armé », gravité 2).
"""
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from .. import http, transport
from ..model import to_iso

KIND = "events"
BASE = "https://www.easa.europa.eu/en/domains/air-operations/czibs"
URL = BASE + "/export-json"
FEED = BASE + "/feed.xml"
SOURCE = "EASA – CZIB"
TIME = re.compile(r'datetime="([^"]+)"')


def _date(value):
    """« 2026-09-30T00:00:00+0300 », « <time datetime="2026-09-10T10:39:53+03:00">… » ou « 31/10/2026 » → ISO UTC."""
    s = str(value or "").strip()
    m = TIME.search(s)
    if m:
        s = m.group(1)
    s = re.sub(r"<[^>]+>", "", s).strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%d/%m/%Y"):
        try:
            d = datetime.strptime(s.replace("\\/", "/"), fmt)
            return to_iso(d if d.tzinfo else d.replace(tzinfo=timezone.utc))
        except ValueError:
            continue
    return None


def feed_links(xml_text):
    """{Nid: (lien, numéro CZIB)} d'après le flux RSS (guid « 144230 on Wed, 30 Sep 2026… »)."""
    out = {}
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    for it in root.iter("item"):
        guid = (it.findtext("guid") or "").split(" ")[0]
        link = (it.findtext("link") or "").strip()
        if guid and link:
            slug = link.rstrip("/").rsplit("/", 1)[-1]
            out[guid] = (link, slug.upper())
    return out


def isos_of(row, ctx, aliases):
    for key in (row.get("country"), re.sub(r"^Airspace of (the )?", "", row.get("name") or "")):
        if not key:
            continue
        if key in aliases:
            return list(aliases[key])
        item = ctx.countries.by_country_name(re.sub(r"\s*\(.*\)$", "", key))
        if item:
            return [item["iso2"]]
    return []


def parse(data, ctx, links=None, aliases=None):
    """Bulletins en vigueur : [{id, ref, title, isos, url, effective, updated, until}]."""
    links, aliases = links or {}, aliases if aliases is not None else transport.zones().get("easa_aliases", {})
    rows = (data or {}).get("conflict_zones") if isinstance(data, dict) else data
    out = []
    for row in rows or []:
        if str(row.get("status") or "").lower() != "active":
            continue
        nid = str(row.get("Nid") or "")
        isos = isos_of(row, ctx, aliases)
        if not nid or not isos:
            continue
        link, ref = links.get(nid, (BASE, ""))
        out.append({"id": nid, "ref": ref, "title": row.get("name") or f"Airspace of {row.get('country')}",
                    "isos": isos, "url": link, "source": SOURCE, "effective": _date(row.get("issued_date")),
                    "updated": _date(row.get("updated")) or _date(row.get("issued_date")),
                    "until": (_date(row.get("valid_until_date")) or "")[:10] or None,
                    "summary": "EASA Conflict Zone Information Bulletin: operators are advised to avoid all or part of "
                               "this airspace (risk to civil aviation from the conflict)."})
    return out


def fetch(cfg, ctx):
    data = http.get_json(URL, retries=1, timeout=40, robots=True)
    try:
        links = feed_links(http.get(FEED, retries=1, timeout=30, robots=True).text)
    except Exception as exc:  # le flux ne sert qu'aux adresses : la liste reste utilisable sans lui
        ctx.log(f"  EASA CZIB : flux RSS illisible ({type(exc).__name__}), liens génériques")
        links = {}
    records = parse(data, ctx, links)
    n = transport.replace(ctx, "air", records, SOURCE, lambda r: "armed_conflict", int(cfg.get("max_age_days", 7)))
    ctx.log(f"  EASA CZIB : {len(records)} bulletin(s) en vigueur ({sum(len(r['isos']) for r in records)} pays), "
            f"{n} nouveau(x) ou révisé(s)")
    return []
