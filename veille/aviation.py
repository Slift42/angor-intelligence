"""Prévisions et état des aéroports pour les chaînes de risque (v0.34) : TAF mondiaux et état du trafic aux États-Unis.

Sources (aucune clé, aucune donnée personnelle : des aéroports) :
- TAF (prévisions d'aérodrome officielles, 24 à 30 h) : Aviation Weather Center de la NOAA,
  https://aviationweather.gov/data/api/ (`/api/data/taf?ids=…&format=json`), domaine public (gouvernement des États-Unis),
  couverture mondiale ; vent et rafales en nœuds, visibilité en miles terrestres (« 6+ » = plus de 6 SM) ;
- état des aéroports des États-Unis (arrêts au sol, programmes de retards, fermetures) : FAA NAS Status,
  https://nasstatus.faa.gov/api/airport-status-information (XML), domaine public.

Sorties : des séries horaires sur la grille des prévisions Open-Meteo (secondes Unix), par point de type « aeroport » :
taf_visibilite (m), taf_rafales (km/h), taf_orage, taf_neige, taf_verglacant (0 à 1 : 1 si prévu, la probabilité d'un
groupe PROB30/PROB40 sinon), perturbation_atc (0 à 1, aux aéroports des États-Unis, de maintenant à +4 h).
Hors de la validité d'un TAF, les valeurs sont absentes (null) : le moteur leur donne un degré nul.
"""
import re
import xml.etree.ElementTree as ET

from . import http

TAF_URL = "https://aviationweather.gov/api/data/taf"
FAA_URL = "https://nasstatus.faa.gov/api/airport-status-information"
KT = 1.852                    # nœud → km/h
SM = 1609.344                 # mile terrestre → m
TAF_BATCH = 100
FAA_HOURS = 4                 # un arrêt au sol ou un retard en cours compte pour les 4 prochaines heures
# OACI des aéroports de points_fr.json (le référentiel France ne porte que le code IATA)
FR_ICAO = {"CDG": "LFPG", "ORY": "LFPO", "BVA": "LFOB", "NCE": "LFMN", "LYS": "LFLL", "MRS": "LFML", "TLS": "LFBO",
           "BOD": "LFBD", "NTE": "LFRS", "BSL": "LFSB", "LIL": "LFQQ", "MPL": "LFMT", "BIQ": "LFBZ", "BES": "LFRB",
           "RNS": "LFRN", "SXB": "LFST", "AJA": "LFKJ", "BIA": "LFKB", "TLN": "LFTH", "PUF": "LFBP", "CFE": "LFLC",
           "FSC": "LFKF", "GNB": "LFLS", "CMF": "LFLB"}
WX = {"taf_orage": re.compile(r"TS"), "taf_neige": re.compile(r"SN|SG|PL"), "taf_verglacant": re.compile(r"FZ(RA|DZ)")}
TAF_VARS = ["taf_visibilite", "taf_rafales"] + list(WX)


def icao(point):
    return point.get("icao") or FR_ICAO.get(point.get("iata") or "")


# ------------------------------------------------------------------ TAF
def fetch_taf(codes, log):
    """{OACI: TAF décodé (dict AWC)} ; un lot en échec est sauté."""
    out, codes = {}, sorted({c for c in codes if c})
    for i in range(0, len(codes), TAF_BATCH):
        lot = codes[i:i + TAF_BATCH]
        try:
            data = http.get_json(TAF_URL, params={"ids": ",".join(lot), "format": "json"}, retries=1, timeout=30)
        except Exception as exc:
            log(f"  Chaînes monde : TAF lot {i // TAF_BATCH + 1} en échec ({type(exc).__name__})")
            continue
        for t in data if isinstance(data, list) else []:
            code = t.get("icaoId")
            # plusieurs TAF par aéroport possibles : le plus récent
            if code and (code not in out or (t.get("validTimeFrom") or 0) >= (out[code].get("validTimeFrom") or 0)):
                out[code] = t
    return out


def _visib_m(v):
    """Visibilité AWC → mètres : « 6+ » = 10 km ; un nombre ≤ 15 est en miles terrestres, au-delà en mètres."""
    if v is None or v == "":
        return None
    s = str(v).strip()
    if s.endswith("+"):
        return 10000.0
    try:
        x = float(s)
    except ValueError:
        return None
    return round(x * SM) if x <= 15 else x


def _weight(g):
    ch = (g.get("fcstChange") or "").upper()
    if ch == "PROB":
        return max(0.0, min(1.0, float(g.get("probability") or 30) / 100))
    return 1.0


def taf_series(taf, times):
    """Séries horaires d'un TAF sur la grille `times` (secondes Unix)."""
    groups = [g for g in (taf or {}).get("fcsts") or [] if g.get("timeFrom") and g.get("timeTo")]
    out = {v: [None] * len(times) for v in TAF_VARS}
    for i, t in enumerate(times):
        live = [g for g in groups if g["timeFrom"] <= t < g["timeTo"]]
        if not live:
            continue
        base = [g for g in live if (g.get("fcstChange") or "").upper() not in ("TEMPO", "PROB")]
        prevailing = max(base, key=lambda g: g["timeFrom"]) if base else None
        vis = _visib_m(prevailing.get("visib")) if prevailing else None
        gust = None
        if prevailing:
            gust = max([x for x in (prevailing.get("wspd"), prevailing.get("wgst")) if isinstance(x, (int, float))], default=None)
        wx = {k: 0.0 for k in WX}
        for g in live:
            w = _weight(g)
            strong = g is prevailing or (g.get("fcstChange") or "").upper() == "TEMPO" or w >= 0.4
            if strong and g is not prevailing:   # TEMPO et PROB40 : le pire cas compte pour la visibilité et le vent
                v = _visib_m(g.get("visib"))
                if v is not None:
                    vis = v if vis is None else min(vis, v)
                gg = max([x for x in (g.get("wspd"), g.get("wgst")) if isinstance(x, (int, float))], default=None)
                if gg is not None:
                    gust = gg if gust is None else max(gust, gg)
            for k, rx in WX.items():
                if rx.search(str(g.get("wxString") or "")):
                    wx[k] = max(wx[k], w)
        out["taf_visibilite"][i] = vis
        out["taf_rafales"][i] = round(gust * KT) if gust is not None else None
        for k in WX:
            out[k][i] = wx[k]
    return out


# ------------------------------------------------------------------ FAA (États-Unis)
def _local(tag):
    return tag.rsplit("}", 1)[-1]


def parse_faa(xml_text):
    """{IATA: degré} : fermeture ou arrêt au sol = 1, programme de retards = 0,8, retards arrivées/départs = 0,6."""
    if not xml_text or "<!ENTITY" in xml_text:
        return {}
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return {}
    out = {}

    def walk(el, ctx):
        name = _local(el.tag).lower()
        if "closure" in name or "ground_stop" in name:
            ctx = 1.0
        elif "ground_delay" in name:
            ctx = max(ctx, 0.8)
        elif "arrival_departure" in name or name == "delay":
            ctx = max(ctx, 0.6)
        if name == "arpt" and (el.text or "").strip():
            code = el.text.strip().upper()
            out[code] = max(out.get(code, 0), ctx or 0.6)
        for k in el:
            walk(k, ctx)
    walk(root, 0)
    return out


def fetch_faa(log):
    try:
        return parse_faa(http.get(FAA_URL, retries=1, timeout=20).text)
    except Exception as exc:
        log(f"  Chaînes monde : état FAA indisponible ({type(exc).__name__})")
        return {}


def faa_series(degree, times, now_s):
    return [degree if now_s - 3600 <= t <= now_s + FAA_HOURS * 3600 else 0 for t in times]
