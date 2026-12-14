"""Chaînes de risque composées à l'échelle mondiale (étape 5, v0.34) : même moteur que la France, autres points, seuils
relatifs au climat local, vigilances officielles CAP du monde entier, TAF des aéroports.

Points de veille : config/foresight/chains/monde/points_monde.json (921 points : capitales, villes d'au moins un million
d'habitants, 211 grands aéroports ; tools/build_points_monde.py). Chaînes : config/foresight/chains/monde/*.json.

Données, toutes plafonnées en volume et en temps, aucune ne bloque la collecte :
1. prévisions horaires Open-Meteo (gratuit en usage non commercial, CC BY 4.0) : mêmes variables que la France, lues
   par rotation (au plus `lots_par_passage` lots de 100 points par collecte, chaque point au plus toutes les
   `refresh_h` heures), mémoire data/chains_forecast_monde.json ;
2. climat local (NASA POWER, données journalières 2014-2023, domaine public, https://power.larc.nasa.gov) : par maille
   de 0,5°, percentile 95 des maximales, percentile 5 des minimales, percentile 98 du vent maximal journalier,
   percentile 99 de la pluie journalière ; construit au fil des collectes (`climat_par_passage` mailles) dans
   data/chains_climat.json, ou d'un coup par tools/build_climat_monde.py (config/foresight/chains/monde/climat_monde.json) ;
   d'où les variables relatives : chaleur_rel (°C au-dessus du P95 local), froid_rel (°C sous le P5), vent_rel (vent /
   P98), pluie_rel (pluie horaire / P99 journalier : sa somme sur 24 h vaut 1 au niveau d'une pluie centennale… locale) ;
3. vigilances officielles CAP de plus de 100 pays (veille/cap_monde.py, registre OMM) ;
4. aéroports : TAF mondiaux et état FAA (veille/aviation.py), grèves du contrôle aérien de l'agenda (tous pays) ;
5. cyclones GDACS en cours à moins de 400 km (événements déjà collectés) ;
6. feux actifs NASA FIRMS à moins de 30 km (facultatif : clé gratuite FIRMS_MAP_KEY dans les secrets GitHub).
Résultats : data/chains_monde.json (mémoire) et, dans la page « Risques à venir », les chaînes de pays « MONDE ».
"""
import csv
import io
import json
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from . import aviation, cap_monde, chains, http

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "config" / "foresight" / "chains" / "monde"
POWER_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
FIRMS_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/VIIRS_NOAA20_NRT/world/1"
DEFAULTS = {"enabled": True, "refresh_h": 6, "batch": 100, "lots_par_passage": 2, "pause_s": 4, "time_budget_s": 60,
            "past_days": 1, "forecast_days": 7, "climat_par_passage": 10, "climat_budget_s": 40, "taf_refresh_h": 1,
            "node_timeout_s": 120, "max_points_out": 60}
DERIVED = ["chaleur_rel", "froid_rel", "vent_rel", "pluie_rel"]
OTHER = ["vigilance_froid", "vigilance_cyclone", "cyclone_proche", "perturbation_atc", "feux_actifs"]
VARIABLES = DERIVED + OTHER + aviation.TAF_VARS
CYCLONE_KM = 400
FIRE_KM = 30
ATTRIBUTION = {"climat": "NASA POWER (NASA Langley Research Center)", "vigilances_monde": "Services météorologiques nationaux "
               "(flux CAP, registre OMM SWIC)", "aviation": "NOAA Aviation Weather Center (TAF), FAA NAS Status",
               "points_monde": "GeoNames (CC BY 4.0), airportsdata (MIT)",
               # v0.63 : chaîne VIE_CHERE_TROUBLES (prix de détail par marché, synthèse par pays)
               "prix": "Programme alimentaire mondial (PAM), via HDX HAPI d'OCHA (CC BY-IGO)"}


def load(directory=DIR):
    chs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(directory).glob("*.json"))
           if not p.name.startswith(("points_", "climat_"))]
    pts = json.loads((Path(directory) / "points_monde.json").read_text(encoding="utf-8"))["points"]
    return chs, pts


def validate(chs, points):
    err = chains.validate(chs)
    ids = [p.get("id") for p in points]
    if len(ids) != len(set(ids)):
        err.append("points_monde.json : identifiants en double")
    for p in points:
        if not (-90 <= float(p.get("lat", 99)) <= 90 and -180 <= float(p.get("lon", 999)) <= 180) or not p.get("pays"):
            err.append(f"points_monde.json : {p.get('id')} coordonnées ou pays invalides")
    return err


def _load(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _save(path, doc):
    Path(path).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


# ------------------------------------------------------------------ 1. prévisions (rotation)
def fetch_rotation(points, store, now, cfg, log):
    """Met à jour store = {series: {id: série}, at: {id: horodatage}} pour les points les plus anciens ; renvoie le nombre lu."""
    series, at = store.setdefault("series", {}), store.setdefault("at", {})
    nows, stale_s = now.timestamp(), float(cfg["refresh_h"]) * 3600
    due = sorted((at.get(p["id"], 0), i, p) for i, p in enumerate(points) if nows - at.get(p["id"], 0) >= stale_s)
    step, n, budget = max(1, int(cfg["batch"])), 0, time.time() + float(cfg["time_budget_s"])
    todo = [p for _, _, p in due][:step * int(cfg["lots_par_passage"])]
    hourly = ",".join(list(chains.OPEN_METEO.values()) + ["weather_code"])
    for k in range(0, len(todo), step):
        if time.time() > budget:
            break
        if k:
            time.sleep(float(cfg["pause_s"]))   # limite Open-Meteo : 600 appels par minute (un point = un appel)
        lot = todo[k:k + step]
        params = {"latitude": ",".join(f"{p['lat']:.3f}" for p in lot), "longitude": ",".join(f"{p['lon']:.3f}" for p in lot),
                  "hourly": hourly, "past_days": cfg["past_days"], "forecast_days": cfg["forecast_days"],
                  "timezone": "UTC", "timeformat": "unixtime", "wind_speed_unit": "kmh"}
        try:
            data = http.get_json(chains.URL, params=params, retries=1, timeout=40)
        except Exception as exc:
            log(f"  Chaînes monde : lot Open-Meteo en échec ({type(exc).__name__})")
            break
        for p, item in zip(lot, data if isinstance(data, list) else [data]):
            s = chains._series_from(item or {})
            if s["time"]:
                series[p["id"]], at[p["id"]] = s, nows
                n += 1
    keep = {p["id"] for p in points}
    for d in (series, at):
        for k in [k for k in d if k not in keep]:
            del d[k]
    return n


# ------------------------------------------------------------------ 2. climat local (NASA POWER)
def cell(lat, lon):
    return f"{math.floor(float(lat) * 2) / 2:.1f},{math.floor(float(lon) * 2) / 2:.1f}"


def _pct(xs, q):
    xs = sorted(x for x in xs if x is not None)
    if len(xs) < 300:
        return None
    k = (len(xs) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return round(xs[lo] + (xs[hi] - xs[lo]) * (k - lo), 2)


def climate_from_power(doc):
    """Réponse POWER journalière → {t95, t05, w98 (km/h), r99 (mm/j)} ou None."""
    par = ((doc or {}).get("properties") or {}).get("parameter") or {}
    fill = ((doc or {}).get("header") or {}).get("fill_value", -999)

    def vals(name):
        return [None if v is None or v == fill or v <= -999 else float(v) for v in (par.get(name) or {}).values()]
    out = {"t95": _pct(vals("T2M_MAX"), 0.95), "t05": _pct(vals("T2M_MIN"), 0.05),
           "w98": _pct([None if v is None else v * 3.6 for v in vals("WS10M_MAX")], 0.98),
           "r99": _pct(vals("PRECTOTCORR"), 0.99)}
    return out if all(v is not None for v in out.values()) else None


def fetch_climate(lat, lon, timeout=60):
    params = {"parameters": "T2M_MAX,T2M_MIN,WS10M_MAX,PRECTOTCORR", "community": "RE", "longitude": f"{lon:.2f}",
              "latitude": f"{lat:.2f}", "start": "20140101", "end": "20231231", "format": "JSON"}
    return climate_from_power(http.get_json(POWER_URL, params=params, retries=1, timeout=timeout))


def fill_climate(points, clim, cfg, log):
    """Complète `clim` ({maille: valeurs}) : aéroports et capitales d'abord, puis les plus peuplés."""
    order = sorted(points, key=lambda p: (p.get("type") not in ("aeroport", "capitale"), -(p.get("pop") or 0)))
    todo, seen = [], set()
    for p in order:
        c = cell(p["lat"], p["lon"])
        if c not in clim and c not in seen:
            seen.add(c)
            todo.append((c, p))
    n, budget = 0, time.time() + float(cfg["climat_budget_s"])
    for c, p in todo[:int(cfg["climat_par_passage"])]:
        if time.time() > budget:
            break
        try:
            v = fetch_climate(float(p["lat"]), float(p["lon"]))
        except Exception as exc:
            log(f"  Chaînes monde : climat NASA POWER en échec ({type(exc).__name__})")
            break
        if v:
            clim[c] = v
            n += 1
    return n, len(todo) - n


def derived(s, clim_cell):
    """Variables relatives au climat local d'un point (absentes si son climat n'est pas encore connu)."""
    if not clim_cell:
        return {}
    v, out = s["vars"], {}
    t, w, r = v.get("temperature"), v.get("vent"), v.get("pluie")
    if t:
        out["chaleur_rel"] = [None if x is None else round(x - clim_cell["t95"], 2) for x in t]
        out["froid_rel"] = [None if x is None else round(clim_cell["t05"] - x, 2) for x in t]
    if w:
        w98 = max(clim_cell["w98"], 20.0)
        out["vent_rel"] = [None if x is None else round(x / w98, 3) for x in w]
    if r:
        r99 = max(clim_cell["r99"], 10.0)
        out["pluie_rel"] = [None if x is None else round(x / r99, 4) for x in r]
    return out


# ------------------------------------------------------------------ 3. cyclones, grèves, feux
def _km(a, b, c, d):
    return cap_monde._km(a, b, c, d)


def cyclones(events, points, times, now_s):
    out = {}
    for e in events or []:
        if e.get("source") != "GDACS" or e.get("category") != "cyclone":
            continue
        try:
            la, lo, sev = float(e["lat"]), float(e["lon"]), int(e.get("severity") or 1)
        except (KeyError, TypeError, ValueError):
            continue
        level = 3 if sev >= 4 else 2 if sev >= 3 else 1
        reach = CYCLONE_KM if level >= 2 else 250
        for p in points:
            if _km(la, lo, p["lat"], p["lon"]) <= reach:
                row = out.setdefault(p["id"], [0] * len(times))
                for i, t in enumerate(times):
                    if now_s - 6 * 3600 <= t <= now_s + 72 * 3600:
                        row[i] = max(row[i], level)
    return out


def strikes(agenda, points, times):
    """Grèves du contrôle aérien de l'agenda, par pays (aéroports seulement)."""
    by_country = {}
    for a in agenda or []:
        if a.get("type") != "strike":
            continue
        text = chains._norm(f"{a.get('t_fr') or ''} {a.get('t_en') or ''} {a.get('note_fr') or ''}")
        if not any(chains._norm(w) in text for w in chains.ATC_WORDS):
            continue
        d0, d1 = chains._ts(f"{a['d']}T00:00:00+00:00"), chains._ts(f"{a.get('e') or a['d']}T23:59:59+00:00")
        if d0 and d1:
            by_country.setdefault((a.get("iso") or "FR").upper(), []).append((d0, d1))
    out = {}
    for p in points:
        spans = by_country.get(p.get("pays"))
        if p.get("type") == "aeroport" and spans:
            out[p["id"]] = [int(any(x <= t <= y for x, y in spans)) for t in times]
    return out


def fetch_fires(log):
    key = os.environ.get("FIRMS_MAP_KEY", "").strip()
    if not key:
        return None
    try:
        text = http.get(FIRMS_URL.format(key=key), retries=1, timeout=60).text
    except Exception as exc:
        log(f"  Chaînes monde : FIRMS indisponible ({type(exc).__name__})")
        return None
    grid = {}
    for row in csv.DictReader(io.StringIO(text)):
        try:
            la, lo = float(row["latitude"]), float(row["longitude"])
        except (KeyError, TypeError, ValueError):
            continue
        if str(row.get("confidence", "")).lower() in ("l", "low"):
            continue
        grid.setdefault((math.floor(la * 2), math.floor(lo * 2)), []).append((la, lo))
    return grid


def fires(grid, points, times, now_s):
    out = {}
    for p in points:
        gy, gx = math.floor(p["lat"] * 2), math.floor(p["lon"] * 2)
        n = sum(1 for dy in (-1, 0, 1) for dx in (-1, 0, 1) for la, lo in grid.get((gy + dy, gx + dx), ())
                if _km(p["lat"], p["lon"], la, lo) <= FIRE_KM)
        if n:
            out[p["id"]] = [n if now_s - 24 * 3600 <= t <= now_s + 48 * 3600 else 0 for t in times]
    return out


# ------------------------------------------------------------------ 4. assemblage et étape
def assemble(points, forecast, clim, cap_alerts, events, agenda, tafs, faa, fire_grid, now, need):
    """Séries complètes {id: {time, vars}} limitées aux variables `need` des chaînes."""
    now_s = int(now.timestamp())
    by_id = {p["id"]: p for p in points}
    pts = [by_id[k] for k in forecast if k in by_id]
    out = {}
    grids = {}
    for p in pts:
        grids.setdefault(tuple(forecast[p["id"]]["time"]), []).append(p)
    for times, group in grids.items():
        times = list(times)
        capv = cap_monde.series(cap_alerts, group, times) if cap_alerts else {}
        cyc = cyclones(events, group, times, now_s)
        stk = strikes(agenda, group, times)
        fir = fires(fire_grid, group, times, now_s) if fire_grid is not None else {}
        for p in group:
            s = forecast[p["id"]]
            vars_ = dict(s["vars"])
            vars_.update(derived(s, clim.get(cell(p["lat"], p["lon"]))))
            for v in cap_monde.VARS:
                vars_[v] = (capv.get(p["id"]) or {}).get(v) or [0] * len(times)
            vars_["cyclone_proche"] = cyc.get(p["id"]) or [0] * len(times)
            vars_["greve_controle_aerien"] = stk.get(p["id"]) or [0] * len(times)
            if fire_grid is not None:
                vars_["feux_actifs"] = fir.get(p["id"]) or [0] * len(times)
            if p.get("type") == "aeroport":
                code = aviation.icao(p)
                if code in tafs:
                    vars_.update(aviation.taf_series(tafs[code], times))
                if p.get("pays") == "US" and p.get("iata"):
                    vars_["perturbation_atc"] = aviation.faa_series(faa.get(p["iata"], 0), times, now_s)
            out[p["id"]] = {"time": times, "vars": {k: v for k, v in vars_.items() if k in need}}
    return out


def run(events, agenda_events, settings, log, now=None, data_dir=chains.DATA, learned=None):
    """Étape mondiale ; ne lève jamais d'exception ; renvoie (résultats, nombre de points évalués)."""
    try:
        cfg = {**DEFAULTS, **((settings or {}).get("chains_monde") or {})}
        if not cfg.get("enabled", True):
            return [], 0
        now = now or datetime.now(timezone.utc)
        data_dir = Path(data_dir)
        data_dir.mkdir(parents=True, exist_ok=True)
        chs, points = load()
        bad = validate(chs, points)
        if bad:
            log(f"  Chaînes monde : configuration à corriger ({bad[0]}{' …' if len(bad) > 1 else ''})")
            chs = [c for c in chs if not any(m.startswith(f"{c.get('code')} :") for m in bad)]
        if learned:   # seuils appris par la vérification des prévisions (veille/foresight_verif.py)
            chs = learned(chs)
        # 1. prévisions par rotation
        fpath = data_dir / "chains_forecast_monde.json"
        store = _load(fpath, {})
        n_new = fetch_rotation(points, store, now, cfg, log)
        if n_new:
            _save(fpath, store)
        forecast = store.get("series") or {}
        # 2. climat local
        cpath = data_dir / "chains_climat.json"
        clim = {**_load(DIR / "climat_monde.json", {}).get("cells", {}), **_load(cpath, {})}
        before = len(clim)
        got, left = fill_climate(points, clim, cfg, log)
        if got:
            _save(cpath, {k: v for k, v in clim.items()})
        # 3. vigilances CAP, aviation, feux
        spath = data_dir / "cap_monde.json"
        state = cap_monde.load_state(spath)
        alerts = cap_monde.run(state, now, settings, log)
        cap_monde.save_state(spath, state)
        tpath = data_dir / "chains_taf.json"
        taf_doc = _load(tpath, {})
        airports = [p for p in points if p.get("type") == "aeroport"] + [p for p in chains.load()[1] if p.get("type") == "aeroport"]
        if now.timestamp() - (chains._ts(taf_doc.get("at")) or 0) >= float(cfg["taf_refresh_h"]) * 3600:
            tafs = aviation.fetch_taf([aviation.icao(p) for p in airports], log)
            if tafs:
                taf_doc = {"at": now.isoformat(), "taf": tafs}
                _save(tpath, taf_doc)
        tafs = taf_doc.get("taf") or {}
        faa = aviation.fetch_faa(log)
        fire_grid = fetch_fires(log)
        if not forecast:
            log("  Chaînes monde : aucune prévision encore disponible, étape sautée")
            return [], 0
        need = chains.needed_vars(chs)
        series = assemble(points, forecast, clim, alerts, events, agenda_events, tafs, faa, fire_grid, now, need)
        pts = [p for p in points if p["id"] in series]
        results = chains.evaluate(chs, pts, series, now, timeout=int(cfg["node_timeout_s"]),
                                  max_points_out=int(cfg["max_points_out"]))
        for r in results:
            r["zone"] = "MONDE"
        _save(data_dir / "chains_monde.json", {"generated": now.isoformat(), "points": len(series), "results": results})
        log(f"  Chaînes monde : {len(series)}/{len(points)} points ({n_new} relus), climat local {len(clim)} mailles "
            f"(+{len(clim) - before}, {left} restantes), {len(alerts)} vigilance(s) CAP, {len(tafs)} TAF, "
            f"{sum(1 for v in faa.values() if v)} aéroport(s) US perturbé(s){'' if fire_grid is None else ', feux FIRMS'} ; "
            f"{chains.summary(results)}")
        return results, len(series)
    except Exception as exc:  # ne fait jamais échouer la collecte
        log(f"  Chaînes monde : sautées ({type(exc).__name__}: {exc})")
        return [], 0
