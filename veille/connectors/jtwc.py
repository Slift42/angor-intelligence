"""JTWC – cyclones tropicaux du Pacifique Nord-Ouest, de l'océan Indien et de l'hémisphère Sud (v0.58).

https://www.metoc.navy.mil/jtwc/jtwc.html
Le Joint Typhoon Warning Center (Pearl Harbor, US Navy et US Air Force) émet des avis toutes les 6 heures pour chaque
cyclone tropical des bassins que la NOAA ne couvre pas : Pacifique Nord-Ouest (typhons : Philippines, Taïwan, Chine,
Japon, Vietnam, Micronésie ; numéros « 26W »), nord de l'océan Indien (mer d'Arabie « 05A », golfe du Bengale « 03B ») et
hémisphère Sud (océan Indien Sud « 12S » : Madagascar, Mozambique, Maurice, La Réunion, Australie occidentale ;
Pacifique Sud « 18P » : Fidji, Vanuatu, Nouvelle-Calédonie, Tonga, Queensland). Ces bassins portent la plupart des
cyclones du monde ; Angor n'en voyait jusqu'ici que les alertes GDACS.

Lecture : flux RSS public (`jtwc.rss`, sans clé) dont chaque élément liste, en HTML, les cyclones actifs d'un groupe de
bassins (« Typhoon 26W (Man-yi) Warning #33 », « Issued at 18/0300Z », lien « TC Warning Text » vers `wp2624web.txt`).
Le texte de l'avis donne la position (« WARNING POSITION: 180000Z --- NEAR 16.0N 120.5E »), le vent maximal soutenu
sur une minute (« MAX SUSTAINED WINDS - 075 KT, GUSTS 090 KT ») et le déplacement. Les numéros 90 à 99 (zones
perturbées « Invest ») et les alertes de formation (TCFA) ne sont pas des cyclones : écartés. Les bassins E et C
(Pacifique Est et central) restent à la NOAA (`nhc_epac`, `nhc_cpac`), que le JTWC ne fait que relayer.

Sorties : une fiche par cyclone (identifiant stable `jtwc-<année>-<numéro>`, mise à jour à chaque avis), catégorie
« cyclone », à la position du centre ; gravité 2 (dépression ou tempête tropicale), 3 (typhon, cyclone ou ouragan,
vent ≥ 64 kt), 4 (« super typhon » ou vent ≥ 96 kt, équivalent d'un ouragan majeur, comme pour la NOAA).
Ces fiches sont des incidents constatés : elles confirment ou infirment la chaîne `TEMPETE_MONDE` (catégorie cyclone,
100 km), dont GDACS est exclu parce qu'il l'alimente.

Licence : œuvre du gouvernement fédéral des États-Unis (17 U.S.C. § 105), domaine public ; le site précise que ses
produits ne sont pas les avis officiels des pays concernés (ceux des services météo nationaux font foi) et qu'aucune
caution n'est sous-entendue. Source citée « JTWC ». Titre, résumé court et lien uniquement ; robots.txt respecté.
"""
import html
import re
from datetime import datetime, timedelta, timezone

from .. import http
from ..model import make_event, to_iso
from .rss import TAG_RE, _date, _local, parse_xml

KIND = "events"
URL = "https://www.metoc.navy.mil/jtwc/rss/jtwc.rss"
SITE = "https://www.metoc.navy.mil/jtwc/jtwc.html"
SOURCE = "JTWC"
BASINS = {"W": "Northwest Pacific", "A": "Arabian Sea", "B": "Bay of Bengal", "S": "South Indian Ocean",
          "P": "South Pacific"}
FILE_PREFIX = {"W": "wp", "A": "io", "B": "io", "S": "sh", "P": "sh"}
HEAD = re.compile(r"\b(super typhoon|typhoon|tropical storm|tropical depression|tropical cyclone|subtropical storm|"
                  r"cyclone|hurricane)\s+(\d{2})([a-z])\b\s*(?:\(([^)]{1,40})\))?\s*warning\s*(?:#|nr\.?|no\.?)?\s*(\d+)",
                  re.I)
ISSUED = re.compile(r"issued\s+at\s+(\d{2})/(\d{2})(\d{2})\s*z", re.I)
TEXT_LINK = re.compile(r"""href\s*=\s*["']([^"']+?[a-z]{2}\d{4}web\.txt)["']""", re.I)
POSITION = re.compile(r"WARNING POSITION:\s*(\d{2})(\d{2})(\d{2})Z\s*-+\s*NEAR\s+(\d{1,2}(?:\.\d+)?)\s*([NS])\s+"
                      r"(\d{1,3}(?:\.\d+)?)\s*([EW])", re.I)
WINDS = re.compile(r"MAX SUSTAINED WINDS\s*-\s*(\d{2,3})\s*KT(?:\s*,\s*GUSTS\s*(\d{2,3})\s*KT)?", re.I)
MOVE = re.compile(r"MOVEMENT PAST SIX HOURS\s*-\s*(\d{1,3})\s*DEGREES\s*AT\s*(\d{1,3})\s*KTS?", re.I)


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", html.unescape(s or "")))).strip()


def _when(day, hour, minute, now):
    """Jour et heure « JJ/HHMMZ » rapportés au mois courant ou précédent (jamais plus d'un jour dans le futur)."""
    for back in range(0, 3):
        y, m = now.year, now.month - back
        while m < 1:
            y, m = y - 1, m + 12
        try:
            d = datetime(y, m, int(day), int(hour), int(minute), tzinfo=timezone.utc)
        except ValueError:
            continue
        if d <= now + timedelta(days=1):
            return d
    return None


def storms(description, basins=None):
    """Cyclones listés dans un élément du flux : [{kind, num, basin, name, warning, issued, text_url}].

    Le lien vers le texte de l'avis est reconnu à son nom de fichier, qui code le bassin et le numéro
    (« wp2624web.txt » = 26W de 2024-2026, « sh1226web.txt » = 12S, « io0526web.txt » = 05A ou 05B)."""
    basins = set(basins or BASINS)
    raw = html.unescape(description or "")
    plain = _text(raw)
    links = TEXT_LINK.findall(raw)
    heads = list(HEAD.finditer(plain))
    out, seen = [], set()
    for i, m in enumerate(heads):
        num, basin = m.group(2), m.group(3).upper()
        if basin not in basins or int(num) >= 90 or (num, basin) in seen:
            continue
        seen.add((num, basin))
        block = plain[m.start():heads[i + 1].start() if i + 1 < len(heads) else None]
        issued = ISSUED.search(block)
        prefix = FILE_PREFIX.get(basin, "")
        link = next((u for u in links if re.search(rf"{prefix}{num}\d\dweb\.txt$", u, re.I)), None)
        out.append({"kind": m.group(1).lower(), "num": num, "basin": basin,
                    "name": (m.group(4) or "").strip().title(), "warning": int(m.group(5)),
                    "issued": issued.groups() if issued else None, "text_url": link})
    return out


# v0.201 : rayon des vents de 34 nœuds (63 km/h), un à quatre quadrants : « RADIUS OF 034 KT WINDS - 110 NM NORTHEAST QUADRANT »
R34 = re.compile(r"RADIUS OF 034 KT WINDS\s*-(?:\s*\d{2,3}\s+NM\s+(?:(?:NORTH|SOUTH)(?:EAST|WEST)\s+QUADRANT|SEMICIRCLE)?){1,4}", re.I)


def warning_text(text):
    """Position, vent et déplacement lus dans le texte de l'avis (« wp2624web.txt »)."""
    out = {}
    p = POSITION.search(text or "")
    if p:
        out["lat"] = float(p.group(4)) * (1 if p.group(5).upper() == "N" else -1)
        out["lon"] = float(p.group(6)) * (1 if p.group(7).upper() == "E" else -1)
        out["dhm"] = p.group(1), p.group(2), p.group(3)
    w = WINDS.search(text or "")
    if w:
        out["wind"], out["gust"] = int(w.group(1)), int(w.group(2)) if w.group(2) else None
    r = R34.search(text or "")   # premier bloc : position actuelle (les prévisions viennent après)
    if r:
        out["r34"] = max(int(x) for x in re.findall(r"(\d{2,3})\s+NM", r.group(0)))
    mv = MOVE.search(text or "")
    if mv:
        out["heading"], out["speed"] = int(mv.group(1)), int(mv.group(2))
    return out


def severity(kind, wind=None):
    """Gravité d'après le vent de l'avis le plus récent ; à défaut, d'après le type annoncé dans le flux."""
    if wind is not None:
        return 4 if wind >= 96 else 3 if wind >= 64 else 2
    if "super" in kind:
        return 4
    return 3 if kind in ("typhoon", "cyclone", "hurricane") else 2


def _abs(url):
    if url.startswith("http"):
        return url
    if url.startswith("/"):
        return "https://www.metoc.navy.mil" + url
    return "https://www.metoc.navy.mil/jtwc/" + re.sub(r"^(\./)+", "", url)


def fetch(cfg, ctx):
    r = (getattr(ctx, "prefetch", None) or {}).get(cfg.get("url", URL))
    if isinstance(r, Exception):
        raise r
    if r is None:
        r = http.get(cfg.get("url", URL), retries=1, timeout=30, robots=True)
    root = parse_xml(r.content)
    max_age = timedelta(days=int(cfg.get("max_age_days", 2)))
    basins = cfg.get("basins") or list(BASINS)
    found, skipped = {}, 0
    for el in root.iter():
        if _local(el.tag) != "item":
            continue
        desc, pub = "", None
        for c in el:
            name = _local(c.tag)
            if name == "description":
                desc = c.text or "".join(c.itertext())
            elif name == "pubDate":
                pub = _date((c.text or "").strip())
        for s in storms(desc, basins):
            found.setdefault((s["num"], s["basin"]), (s, pub))
    out = []
    for (num, basin), (s, pub) in list(found.items())[: int(cfg.get("max_storms", 12))]:
        info = {}
        if s["text_url"]:
            try:
                info = warning_text(http.get(_abs(s["text_url"]), retries=1, timeout=25, robots=True).text)
            except Exception as exc:  # avis illisible : le cyclone est ignoré cette fois, sans bloquer les autres
                ctx.log(f"  JTWC {num}{basin} : texte de l'avis illisible ({type(exc).__name__})")
        if "lat" not in info:
            skipped += 1
            continue
        stamp = info.get("dhm") or s["issued"]
        date = (_when(*stamp, ctx.now) if stamp else None) or pub or ctx.now
        if ctx.now - date > max_age:
            continue
        iso = ctx.countries.locate(info["lat"], info["lon"])
        label = s["kind"].title() + f" {num}{basin}" + (f" ({s['name']})" if s["name"] else "")
        bits = []
        if info.get("wind"):
            bits.append(f"Max sustained winds {info['wind']} kt" + (f", gusts {info['gust']} kt" if info.get("gust") else ""))
        if info.get("speed") is not None:
            bits.append(f"moving {info['heading']}° at {info['speed']} kt")
        lat_s = f"{abs(info['lat']):.1f}{'N' if info['lat'] >= 0 else 'S'}"
        lon_s = f"{abs(info['lon']):.1f}{'E' if info['lon'] >= 0 else 'W'}"
        bits.append(f"centre near {lat_s} {lon_s} ({BASINS.get(basin, basin)})")
        ev = make_event(
            id=f"{cfg.get('id', 'jtwc')}-{date.year}-{num}{basin}", source=SOURCE, category="cyclone",
            severity=severity(s["kind"], info.get("wind")), title=f"{label} – JTWC warning {s['warning']}",
            summary=("; ".join(bits) + ".")[:280], date=to_iso(date), lat=info["lat"], lon=info["lon"],
            url=_abs(s["text_url"]), place=(ctx.countries.name(iso) if iso else BASINS.get(basin, "At sea")),
            precision="exact", country=iso, source_url=SITE)
        if info.get("r34"):
            ev["zone"] = {"km": round(info["r34"] * 1.852), "exact": True, "by": "JTWC"}
        out.append(ev)
    if skipped:
        ctx.log(f"  JTWC : {skipped} cyclone(s) sans position lisible")
    return out
