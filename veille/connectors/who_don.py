"""OMS – Disease Outbreak News. Bulletins officiels d'épidémies. https://www.who.int
Les bulletins ne sont pas géolocalisés : on place l'événement au centre du pays cité dans le titre.
v0.70 : un bulletin qui cite plusieurs pays (« Ebola disease - Democratic Republic of the Congo, Kenya and Nigeria »)
donne un événement par pays ; « the », apostrophe typographique et « (update) » sont tolérés. Auparavant, ces bulletins
étaient ignorés en entier (« pays non reconnu »)."""
import re
from datetime import timedelta

from .. import http
from ..model import make_event, parse_iso, to_iso

KIND = "events"
URL = "https://www.who.int/api/news/diseaseoutbreaknews"
ITEM_URL = "https://www.who.int/emergencies/disease-outbreak-news/item/"
HIGH = ("ebola", "marburg", "plague", "nipah", "mers", "h5n1", "avian influenza", "lassa",
        "crimean-congo", "smallpox", "mpox clade i", "cholera", "yellow fever")


NAME_FIX = {"kingdom of saudi arabia": "Saudi Arabia", "republic of türkiye": "Türkiye"}


def _lookup(countries, name):
    n = re.sub(r"\s*\((?:update|updated|mise à jour)[^)]*\)\s*$", "", name.replace("’", "'"), flags=re.I).strip(" .;")
    n = re.sub(r"^the\s+", "", n, flags=re.I)
    return countries.by_country_name(NAME_FIX.get(n.lower(), n)) if n else None


def countries_in(countries, name):
    """Pays cités (« A, B and C », « A & B ») → (pays reconnus, morceaux non reconnus). Un nom qui contient « and »
    (Bosnia and Herzegovina, Trinidad and Tobago) est d'abord essayé en entier."""
    whole = _lookup(countries, name)
    if whole:
        return [whole], []
    found, missing = [], []
    for part in re.split(r"\s*[,;/]\s*", name):
        part = re.sub(r"^(?:and|&)\s+", "", part.strip(), flags=re.I)
        if not part:
            continue
        item = _lookup(countries, part)
        if item:
            found.append(item)
            continue
        pieces = [p for p in re.split(r"\s+(?:and|&)\s+", part, flags=re.I) if p]
        items = [_lookup(countries, p) for p in pieces]
        found += [i for i in items if i]
        missing += [p for p, i in zip(pieces, items) if not i]
    seen, uniq = set(), []
    for i in found:
        if i["iso2"] not in seen:
            seen.add(i["iso2"])
            uniq.append(i)
    return uniq, missing


def fetch(cfg, ctx):
    params = {"sf_culture": "en", "$orderby": "PublicationDateAndTime desc", "$top": cfg.get("limit", 40)}
    data = http.get_json(cfg.get("url", URL), params=params)
    items = data.get("value", data if isinstance(data, list) else [])
    max_age = timedelta(days=cfg.get("max_age_days", 60))
    out = []
    for it in items:
        title = (it.get("OverrideTitle") or it.get("Title") or "").strip()
        date = parse_iso(it.get("PublicationDateAndTime") or it.get("PublicationDate"))
        if not title or not date or ctx.now - date > max_age:
            continue
        parts = re.split(r"\s+[-–—]\s+", title)
        places, missing = countries_in(ctx.countries, parts[-1]) if len(parts) > 1 else ([], [title])
        if missing:
            ctx.log(f"  OMS : pays non reconnu dans « {title} » : {', '.join(missing)}"
                    + (" (ignoré)" if not places else f" ({len(places)} autre(s) pays retenu(s))"))
        severity = 3 if any(w in title.lower() for w in HIGH) else 2
        slug = it.get("UrlName") or it.get("DonId") or ""
        base_id = f"who-{it.get('DonId') or it.get('Id')}"
        for item in places:
            out.append(make_event(
                id=base_id if len(places) == 1 else f"{base_id}-{item['iso2']}", source="WHO", category="health",
                severity=severity, title=title, summary="WHO Disease Outbreak News bulletin.",
                date=to_iso(date), lat=item["label"][1], lon=item["label"][0], url=ITEM_URL + slug, place=item["name_en"],
                precision="country", country=item["iso2"],
            ))
    return out
