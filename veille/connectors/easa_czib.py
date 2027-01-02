"""EASA – bulletins d'information sur les zones de conflit (CZIB), espaces aériens à éviter (v0.39).

https://www.easa.europa.eu/en/domains/air-operations/czibs
L'Agence de l'Union européenne pour la sécurité aérienne publie, pour chaque pays dont l'espace aérien est exposé à un
conflit (missiles sol-air, drones, interférences GNSS, risque d'erreur d'identification), un bulletin qui recommande aux
compagnies d'éviter tout ou partie de cet espace. Une quinzaine de bulletins sont en vigueur à un moment donné (Russie,
Ukraine, Iran, Irak, golfe Persique, Liban, Soudan, Sahel…).

Lecture : export JSON de la liste (`/czibs/export-json`, sans paramètre : le robots.txt de l'EASA interdit les adresses
avec « ? ») et flux RSS (`/czibs/feed.xml`) pour l'adresse et le numéro de chaque bulletin. v0.40 : si l'export ne
répond pas en JSON (première collecte en ligne du 05/12/2026 : réponse vide ou HTML), le tableau « Active » de la page
de la liste est lu à la place (dates d'émission, de révision et de fin, « Airspace of …, CZIB-… (Active) », lien).
Champs de l'export : `Nid`,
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
        if "," in key:      # v0.230 : bulletin régional, « Bahrain, Iran, Iraq, Israel… » (CZIB-2027-01 : 12 pays)
            isos = []
            for name in re.split(r",|\band\b", key):
                item = ctx.countries.by_country_name(name.strip())
                isos += list(aliases.get(name.strip()) or ([item["iso2"]] if item else []))
            if isos:
                return list(dict.fromkeys(isos))
    return []


def perdus(data, records):
    """Bulletins en vigueur dans l'export, mais dont aucun pays n'a été reconnu : à signaler, jamais à taire."""
    rows = (data or {}).get("conflict_zones") if isinstance(data, dict) else data
    ok = {r["id"] for r in records}
    return [f"{r.get('name')} ({r.get('country')})" for r in rows or []
            if str(r.get("status") or "").lower() == "active" and str(r.get("Nid") or "") not in ok]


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


ROW = re.compile(r"<tr\b.*?</tr>", re.S | re.I)
ROW_LINK = re.compile(r'<a[^>]+href="([^"]*/czibs/[^"/]+)"', re.I)
DMY = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")
SUBJECT = re.compile(r"(Airspace of [^,<]+?),\s*((?:CZIB-)?\d{4}-\d{2}[^()<]*?)\s*\((\w+)\)", re.I)


def parse_page(page, ctx, aliases=None):
    """Bulletins « Active » du tableau HTML de la liste (repli quand l'export JSON ne répond pas)."""
    aliases = aliases if aliases is not None else transport.zones().get("easa_aliases", {})
    out, seen = [], set()
    for row in ROW.findall(page or ""):
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", row))
        m = SUBJECT.search(text)
        if not m or m.group(3).lower() != "active":
            continue
        name, ref = m.group(1).strip(), m.group(2).strip()
        lk = ROW_LINK.search(row)
        url = (lk.group(1) if lk.group(1).startswith("http") else "https://www.easa.europa.eu" + lk.group(1)) if lk else BASE
        slug = url.rstrip("/").rsplit("/", 1)[-1]
        key = re.sub(r"-?r\d+$", "", slug, flags=re.I) or ref
        country = re.sub(r"^Airspace of (the )?", "", name, flags=re.I)
        isos = isos_of({"country": country, "name": name}, ctx, aliases)
        if not isos or key in seen:
            continue
        seen.add(key)
        dates = [_date(f"{d}/{mo}/{y}") for d, mo, y in DMY.findall(text)]
        out.append({"id": key, "ref": ref.upper() if ref.lower().startswith("czib") else f"CZIB-{ref}", "title": name,
                    "isos": isos, "url": url, "source": SOURCE, "effective": dates[0] if dates else None,
                    "updated": (dates[1] if len(dates) > 2 else dates[0]) if dates else None,
                    "until": dates[-1][:10] if len(dates) > 1 else None,
                    "summary": "EASA Conflict Zone Information Bulletin: operators are advised to avoid all or part of "
                               "this airspace (risk to civil aviation from the conflict)."})
    return out


def _records(ctx):
    """Export JSON d'abord ; tableau de la page en repli (réponse vide, HTML ou sans bulletin)."""
    try:
        data = http.get_json(URL, retries=1, timeout=40, robots=True)
        try:
            links = feed_links(http.get(FEED, retries=1, timeout=30, robots=True).text)
        except Exception as exc:  # le flux ne sert qu'aux adresses : la liste reste utilisable sans lui
            ctx.log(f"  EASA CZIB : flux RSS illisible ({type(exc).__name__}), liens génériques")
            links = {}
        records = parse(data, ctx, links)
        for x in perdus(data, records):
            ctx.log(f"  ⚠ EASA CZIB : bulletin en vigueur SANS pays reconnu, absent des fiches pays : {x}")
        if records:
            return records
        ctx.log("  EASA CZIB : export JSON sans bulletin en vigueur, lecture de la page")
    except ValueError as exc:   # JSONDecodeError : page HTML, réponse vide…
        ctx.log(f"  EASA CZIB : export JSON illisible ({type(exc).__name__}), lecture de la page")
    page = http.get(BASE, retries=1, timeout=40, robots=True).text
    records = parse_page(page, ctx)
    if not records:
        raise ValueError(f"aucun bulletin lu sur la page (début de la réponse : {page[:120]!r})")
    return records


def fetch(cfg, ctx):
    records = _records(ctx)
    n = transport.replace(ctx, "air", records, SOURCE, lambda r: "armed_conflict", int(cfg.get("max_age_days", 7)),
                          announce=cfg.get("announce", True) or (lambda r: len(r["isos"]) > 1))   # régional : le flux RSS, sans pays, ne le place pas
    ctx.log(f"  EASA CZIB : {len(records)} bulletin(s) en vigueur ({sum(len(r['isos']) for r in records)} pays), "
            f"{n} nouveau(x) ou révisé(s)")
    return []
