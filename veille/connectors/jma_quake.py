"""Séismes ressentis au Japon : intensité par commune de l'Agence météorologique japonaise (v0.207).

https://www.jma.go.jp/bosai/quake/data/list.json – données publiques, sans clé. Conditions : Public Data License 1.0, compatible
CC BY 4.0, source à citer (https://www.jma.go.jp/jma/en/copyright.html, lu le 26/12/2026). Ce sont des mesures, pas des prévisions
(dont la rediffusion est encadrée par la loi japonaise).

Apport face à l'USGS et à l'EMSC : l'intensité OBSERVÉE (échelle shindo, 1 à 7) et le nombre de communes secouées, quelques minutes
après la secousse. C'est l'intensité, pas la magnitude, qui dit si des trains s'arrêtent ou si des murs tombent.
Un séisme donne plusieurs bulletins (première intensité, épicentre, mises à jour) : le plus récent et complet est gardé.
"""
import re
from datetime import timedelta

from .. import http
from ..model import make_event, parse_iso, to_iso

KIND = "events"
URL = "https://www.jma.go.jp/bosai/quake/data/list.json"
SOURCE = "JMA (Japon)"
# shindo → gravité, effets (description de l'agence, résumée)
SHINDO = {"3": (1, "ressenti par la plupart des habitants"), "4": (1, "objets suspendus fortement balancés"), "5-": (2, "chutes d'objets, trains arrêtés pour contrôle"),
          "5+": (3, "meubles renversés, murs fissurés possibles"), "6-": (4, "difficile de tenir debout, dégâts"), "6+": (4, "bâtiments fragiles effondrés possibles"),
          "7": (4, "destructions possibles")}
_COD = re.compile(r"([+-]\d+(?:\.\d+)?)([+-]\d+(?:\.\d+)?)([+-]\d+)?/")
_NUMJ = str.maketrans("１２３４５６７－＋", "1234567-+")


def parse(rows, ctx, days=7, minimum="3"):
    order = list(SHINDO)
    best = {}
    for r in rows if isinstance(rows, list) else []:
        m, shindo = _COD.match(r.get("cod") or ""), str(r.get("maxi") or "").translate(_NUMJ)
        if not m or shindo not in SHINDO or order.index(shindo) < order.index(minimum):
            continue
        key = r.get("eid") or r.get("at")
        if key not in best or str(r.get("ctt")) > str(best[key][0].get("ctt")):
            best[key] = (r, m, shindo)
    out = []
    for key, (r, m, shindo) in sorted(best.items(), reverse=True):
        when = parse_iso(r.get("at") or "")
        if when is None or when < ctx.now - timedelta(days=days):
            continue
        lat, lon, depth = float(m[1]), float(m[2]), abs(int(m[3])) // 1000 if m[3] else None
        towns = sum(len(p.get("city") or []) for p in r.get("int") or [])
        sev, effect = SHINDO[shindo]
        mag, area = str(r.get("mag") or "").strip(), (r.get("en_anm") or "").strip() or "Japan"
        label = shindo.replace("-", " faible").replace("+", " fort")
        ev = make_event(
            id=f"jma_quake-{key}", source=SOURCE, category="earthquake", severity=sev,
            title=(f"M {mag} – " if re.fullmatch(r"\d(?:\.\d)?", mag) else "Séisme – ") + f"{area} (intensité japonaise {label})",
            summary=f"Intensité maximale {label} sur 7 : {effect}." + (f" Magnitude {mag}." if mag else "") + (f" Profondeur {depth} km." if depth is not None else "")
                    + (f" Ressenti dans {towns} commune{'s' if towns > 1 else ''}." if towns else ""),
            date=to_iso(when), start=to_iso(when), lat=lat, lon=lon, url="https://www.jma.go.jp/bosai/map.html#contents=earthquake_map&lang=en",
            place=area, country="JP")
        out.append(ev)
    return out


def fetch(cfg, ctx):
    rows = http.get_json(cfg.get("url") or URL, retries=1, timeout=40)
    out = parse(rows, ctx, int(cfg.get("days", 7)), str(cfg.get("min_shindo", "3")))
    ctx.log(f"  JMA : {len(rows) if isinstance(rows, list) else 0} bulletins, {len(out)} séisme(s) ressenti(s) au Japon (intensité 3 ou plus)")
    return out
