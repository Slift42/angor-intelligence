"""BMKG (Indonésie) – séismes ressentis, avec l'intensité par localité. v0.59 (séance autonome du 09/12/2026)

Badan Meteorologi, Klimatologi, dan Geofisika : service officiel de météorologie et de géophysique de l'Indonésie,
pays le plus exposé d'Asie aux séismes et aux tsunamis. Données ouvertes et gratuites, sans clé :
https://data.bmkg.go.id/gempabumi (fichiers JSON mis à jour en continu, dépôt github.com/infoBMKG/data-gempabumi).
Conditions : « Wajib mencantumkan BMKG sebagai sumber data dan menampilkannya pada aplikasi atau sistem Anda »
(obligation de citer BMKG comme source et d'afficher ce crédit dans l'application) ; conditions générales
https://www.bmkg.go.id/ketentuan-penggunaan.

Fichier lu : gempadirasakan.json (15 derniers séismes RESSENTIS, toutes magnitudes), champs Infogempa.gempa[] :
DateTime (ISO, UTC), Coordinates (« lat,lon »), Magnitude, Kedalaman (« 10 km »), Wilayah (épicentre, en indonésien),
Dirasakan (intensités MMI par localité : « III - IV Garut, II Tasikmalaya »), et parfois Potensi (tsunami).
Apport face à l'USGS et à l'EMSC : séismes modérés (M 3 à 4,5) ressentis en ville, que ni l'un ni l'autre ne
signalent sous M 4, et l'intensité observée par localité. Un séisme signalé aussi par l'USGS ou l'EMSC est fusionné
(veille/dedupe.py) : trois réseaux officiels, confiance haute.
"""
import re
from datetime import timedelta

from .. import http
from ..model import make_event, parse_iso, to_iso
from .usgs import gravite

KIND = "events"
URL = "https://data.bmkg.go.id/DataMKG/TEWS/gempadirasakan.json"
SOURCE = "BMKG"
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11, "XII": 12}
_ROMAN_RE = re.compile(r"\b(XII|XI|X|IX|VIII|VII|VI|V|IV|III|II|I)\b")
_NUM_RE = re.compile(r"-?\d+(?:[.,]\d+)?")


def max_mmi(felt):
    """Plus forte intensité MMI citée dans « Dirasakan » (« III - IV Garut, II Tasikmalaya » → 4), None sinon."""
    vals = [ROMAN[m] for m in _ROMAN_RE.findall(felt or "")]
    return max(vals) if vals else None


def _num(value):
    m = _NUM_RE.search(str(value or ""))
    return float(m.group().replace(",", ".")) if m else None


def severity(mag, mmi, tsunami=False):
    """Intensité ressentie d'abord (IV et moins → 1, V → 2, VI → 3, VII et plus → 4), magnitude sinon ; +1 si tsunami."""
    level = 4 if (mmi or 0) >= 7 else 3 if (mmi or 0) >= 6 else 2 if (mmi or 0) >= 5 else 1
    level = max(level, gravite(mag, None, False) if mag is not None else 1)
    return min(level + (1 if tsunami else 0), 4)


def _tsunami(potensi):
    """« Berpotensi tsunami » = oui ; « Tidak berpotensi tsunami » = non."""
    t = (potensi or "").lower()
    return "tsunami" in t and "tidak" not in t and "bukan" not in t


def fetch(cfg, ctx):
    data = http.get_json(cfg.get("url") or URL)
    quakes = ((data or {}).get("Infogempa") or {}).get("gempa") or []
    if isinstance(quakes, dict):          # un seul séisme : objet au lieu de liste
        quakes = [quakes]
    since = ctx.now - timedelta(hours=int(cfg.get("hours", 72)))
    min_mag = float(cfg.get("min_magnitude", 3.0))
    out = []
    for q in quakes:
        when = parse_iso(q.get("DateTime") or "")
        try:
            lat, lon = (float(x) for x in (q.get("Coordinates") or "").split(","))
        except ValueError:
            continue
        mag = _num(q.get("Magnitude"))
        if when is None or when < since or mag is None or mag < min_mag:
            continue
        felt = (q.get("Dirasakan") or "").strip()
        mmi, tsunami = max_mmi(felt), _tsunami(q.get("Potensi"))
        depth = _num(q.get("Kedalaman"))
        region = (q.get("Wilayah") or "").strip()
        summary = f"Magnitude {mag}" + (f", depth {round(depth)} km" if depth is not None else "")
        if felt:
            summary += f". Felt (MMI): {felt}"
        if tsunami:
            summary += ". BMKG: potential tsunami"
        if region:
            summary += f". Epicentre: {region}"
        out.append(make_event(
            id=f"bmkg-{when.strftime('%Y%m%d%H%M%S')}", source=SOURCE, category="earthquake",
            severity=severity(mag, mmi, tsunami), title=f"M {mag} – {region[:90]}" if region else f"M {mag} earthquake",
            summary=summary, date=to_iso(when), lat=lat, lon=lon, place=region[:120], precision="exact",
            url="https://www.bmkg.go.id/gempabumi/gempabumi-dirasakan", country=ctx.countries.locate(lat, lon),
            tags=["tsunami"] if tsunami else [],
        ))
    return out
