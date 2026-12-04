"""NGA ASAM – incidents de sûreté maritime dans le monde (v0.36). https://msi.nga.mil/Piracy

Les « Anti-Shipping Activity Messages » de la National Geospatial-Intelligence Agency (États-Unis, service Maritime
Safety Information) recensent, avec leur position, les actes hostiles contre des navires partout dans le monde :
piraterie et vols à main armée (golfe de Guinée, détroit de Singapour, Somalie, Caraïbes, Amérique du Sud), abordages,
détournements, enlèvements d'équipage, attaques par missile, drone ou embarcation (mer Rouge, golfe d'Aden, Ormuz).
Base mise à jour au fil des signalements (navires, UKMTO, MDAT-GoG, ReCAAP, IMB…), souvent avec quelques jours de délai.

API publique, sans clé : `GET https://msi.nga.mil/api/publications/asam?sort=date&output=json&minOccurDate=AAAA-MM-JJ
&maxOccurDate=AAAA-MM-JJ` → `{"asam": [{"reference", "date", "latitude", "longitude", "position", "navArea", "subreg",
"hostility", "victim", "description"}]}`. Licence : œuvre du gouvernement fédéral américain, domaine public (17 U.S.C.
§ 105) ; source citée « NGA Maritime Safety Information ». Aucune donnée personnelle n'est gardée : les noms de navires
restent dans le résumé officiel, tronqué, comme dans le bulletin public ; pas de nom de personne dans les champs.

Catégorie : « attack » pour une attaque militaire ou assimilée (missile, drone, roquette, explosion), « crime » sinon
(piraterie, vol, abordage, détournement, enlèvement). Gravité : 3 pour un détournement, un enlèvement, des victimes ou
un navire touché ; 1 pour une simple approche suspecte ou une tentative repoussée ; 2 sinon. Le pays est celui des
eaux où se trouve le point (frontières terrestres élargies d'environ 1,5°), sinon le pays cité dans le texte (hors noms
de mers : « Gulf of Guinea » n'est pas la Guinée) ; en haute mer, aucun.

Sert au Foresight : incidents constatés pour la vérification des chaînes `FLAMBEE_CRIMINALITE` (catégorie « crime »,
ports et villes côtières) et `ESCALADE_VIOLENCE` (catégorie « attack ») ; à terme, chaîne maritime (axe A du plan).
"""
import re
from datetime import datetime, timedelta, timezone

from .. import http
from ..geo import normalize
from ..model import make_event, to_iso

KIND = "events"
URL = "https://msi.nga.mil/api/publications/asam"
SITE = "https://msi.nga.mil/Piracy"
DEFAULTS = {"days": 30, "summary_chars": 400}

ATTACK = re.compile(r"missile|drone|\buav\b|\busv\b|unmanned|projectile|rocket|explosi|naval mine|sea mine|limpet|"
                    r"struck by|airstrike", re.I)
SEVERE = re.compile(r"hijack|kidnap|abduct|hostage|taken (?:hostage|ashore)|killed|dead|injur|wounded|"
                    r"struck|hit by|damage|sank|sunk|fire on board|caught fire", re.I)
MINOR = re.compile(r"suspicious approach|approached|attempted|attempt to board|aborted|thwarted|repelled|"
                   r"moved away|retreated|no boarding|suspicious activity|irregular activity", re.I)
# « no injuries reported », « crew safe », « no damage » : ne comptent pas comme victimes ou dégâts
NEGATED = re.compile(r"\b(?:no|not|nor|without|nil|zero)\b[^.;]{0,40}?(?:injur\w*|damage\w*|casualt\w*|hurt|harmed|"
                     r"killed|wounded|struck|hit)|(?:crew|all)[^.;]{0,30}?\b(?:safe|unharmed|accounted for)", re.I)
# « Gulf of Guinea », « Gulf of Oman », « Strait of Singapore » : une mer, pas un pays
SEA_NAME = re.compile(r"\b(?:gulf|sea|strait|straits|bay|bight) of (?:the )?[a-z-]+", re.I)
_DMS = re.compile(r"(\d{1,3})\s*°\s*(\d{1,2}(?:\.\d+)?)?\s*['′]?\s*(\d{1,2}(?:\.\d+)?)?\s*[\"″]?\s*([NSEW])", re.I)


def _rows(data):
    if isinstance(data, list):
        return data
    rows = (data or {}).get("asam")
    return rows if isinstance(rows, list) else []


def _coord(value):
    """Degrés décimaux depuis un nombre, une chaîne décimale ou des degrés-minutes-secondes (« 13°24'00\"N »)."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        pass
    m = _DMS.search(str(value))
    if not m:
        return None
    deg = float(m.group(1)) + float(m.group(2) or 0) / 60 + float(m.group(3) or 0) / 3600
    return -deg if m.group(4).upper() in "SW" else deg


def _position(row):
    lat, lon = _coord(row.get("latitude")), _coord(row.get("longitude"))
    if (lat is None or lon is None) and row.get("position"):
        found = _DMS.findall(str(row["position"]))
        vals = {}
        for d, mi, s, h in found:
            deg = float(d) + float(mi or 0) / 60 + float(s or 0) / 3600
            vals["lat" if h.upper() in "NS" else "lon"] = -deg if h.upper() in "SW" else deg
        lat, lon = vals.get("lat"), vals.get("lon")
    if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


def _date(value):
    s = str(value or "").strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%d %b %Y", "%d %B %Y", "%m/%d/%Y"):
        try:
            d = datetime.strptime(s[:19] if "T" in s else s, fmt).replace(tzinfo=timezone.utc)
            return d if "T" in fmt else d.replace(hour=12)   # jour seul : midi UTC, au milieu de la journée
        except ValueError:
            continue
    return None


def _country_in_text(text, countries):
    """Pays cité dans le texte (« … off Lagos, Nigeria »), le nom le plus long l'emportant (« Guinea-Bissau »)."""
    words = SEA_NAME.sub(" ", normalize(text or ""))
    best = None
    for name, item in (getattr(countries, "by_name", None) or {}).items():
        if len(name) >= 4 and re.search(r"(?<![a-z])" + re.escape(name) + r"(?![a-z])", words):
            if best is None or len(name) > len(best[0]):
                best = (name, item)
    return best[1]["iso2"] if best else None


def _country(lat, lon, text, countries):
    exact = getattr(countries, "_locate", countries.locate)
    iso = exact(lat, lon)
    if iso:
        return iso
    cited = _country_in_text(text, countries)
    near = []   # pays dont la côte est à moins d'environ 1,5° (frontières simplifiées), du plus proche au plus lointain
    for d in (0.12, 0.25, 0.5, 1.0, 1.5):
        for dy, dx in ((d, 0), (-d, 0), (0, d), (0, -d), (d, d), (d, -d), (-d, d), (-d, -d)):
            iso = exact(lat + dy, lon + dx)
            if iso and iso not in near:
                near.append(iso)
    if cited in near:          # détroit entre deux pays (mer Rouge, Malacca) : le pays cité par le bulletin
        return cited
    return near[0] if near else cited


def classify(text):
    """(catégorie, gravité) d'après le type d'hostilité et le récit."""
    text = NEGATED.sub(" ", text or "")
    cat = "attack" if ATTACK.search(text) else "crime"
    if SEVERE.search(text):
        return cat, 3
    if MINOR.search(text):
        return cat, 1
    return cat, 2


def parse(data, ctx, cfg=None):
    cfg = {**DEFAULTS, **(cfg or {})}
    out, seen = [], set()
    for row in _rows(data):
        ref = str(row.get("reference") or "").strip()
        when = _date(row.get("date") or row.get("occurrenceDate"))
        pos = _position(row)
        if not ref or ref in seen or not when or not pos:
            continue
        if ctx.now - when > timedelta(days=cfg["days"] + 1) or when - ctx.now > timedelta(days=1):
            continue
        seen.add(ref)
        hostility = str(row.get("hostility") or "").strip()
        victim = str(row.get("victim") or "").strip()
        desc = re.sub(r"\s+", " ", str(row.get("description") or "")).strip()
        cat, sev = classify(" ".join((hostility, victim, desc)))
        lat, lon = pos
        iso = _country(lat, lon, desc, ctx.countries)
        place = ctx.countries.name(iso) if iso else (f"NAVAREA {row['navArea']}" if row.get("navArea") else "At sea")
        what = hostility or ("Attack" if cat == "attack" else "Hostile act")
        title = f"Maritime incident: {what}" + (f" against {victim.lower()}" if victim else "") + \
            (f" off {place}" if iso else "")
        cut = cfg["summary_chars"]
        summary = (desc[:cut].rsplit(" ", 1)[0] + "…") if len(desc) > cut else desc
        out.append(make_event(
            id=f"nga_asam-{ref}", source="NGA ASAM", category=cat, severity=sev, title=title,
            summary=summary or "NGA Anti-Shipping Activity Message.", date=to_iso(when), start=to_iso(when),
            lat=lat, lon=lon, url=SITE, place=place, precision="exact", country=iso,
            tags=["maritime", "piracy"] if cat == "crime" else ["maritime"],
        ))
    return out


def fetch(cfg, ctx):
    cfg = {**DEFAULTS, **(cfg or {})}
    params = {"sort": "date", "output": "json",
              "minOccurDate": (ctx.now - timedelta(days=int(cfg["days"]))).strftime("%Y-%m-%d"),
              "maxOccurDate": ctx.now.strftime("%Y-%m-%d")}
    return parse(http.get_json(cfg.get("url", URL), params=params, timeout=40), ctx, cfg)
