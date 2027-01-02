"""Chaînes de risque composées, étape 1 (v0.33) : prévisions horaires → condition → conséquence → impact métier.

Pour chaque point de veille France (config/foresight/chains/points_fr.json : préfectures, sous-préfectures, grands
aéroports) :
1. lit les prévisions horaires Open-Meteo (https://open-meteo.com, gratuit pour un usage non commercial, données sous
   licence CC BY 4.0 ; usage validé par Stef le 02/12/2026) : rafales, vent, pluie, neige, température, humidité,
   visibilité, code de temps (pluie verglaçante), 2 jours passés et 7 jours à venir, par lots de 100 points ;
   relu au plus toutes les `refresh_h` heures (3 par défaut), sinon la dernière lecture est réutilisée ;
2. ajoute les variables qualitatives déjà collectées : vigilances Meteoalarm (orange, rouge) par département et
   Vigicrues près du point (niveau 0 à 4), grèves du contrôle aérien inscrites à l'agenda (0 ou 1) ;
3. évalue les chaînes de config/foresight/chains/*.json avec le MÊME moteur que la page (docs/foresight-chains.js, exécuté
   par node via tools/chains_eval.js) ;
4. écrit le résultat dans data/chains.json (mémoire du robot, non publiée à cette étape) et une ligne dans le journal.

Plafonné (nombre de points, temps, une requête par lot) et entièrement protégé : une panne ne bloque jamais la collecte.
Aucune donnée personnelle : des prévisions météo en des points fixes (communes, aéroports).
"""
import json
import re
import shutil
import subprocess
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import http, publish
from .geo import haversine_km

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "config" / "foresight" / "chains"
ENGINE = ROOT / "tools" / "chains_eval.js"
DATA = ROOT / "data"
URL = "https://api.open-meteo.com/v1/forecast"

# variable du moteur ← variable horaire Open-Meteo (unités : km/h, mm, cm, °C, %, m)
OPEN_METEO = {"rafales": "wind_gusts_10m", "vent": "wind_speed_10m", "pluie": "precipitation", "neige": "snowfall",
              "temperature": "temperature_2m", "humidite": "relative_humidity_2m", "visibilite": "visibility"}
FREEZING_CODES = {56, 57, 66, 67}   # codes de temps OMS/WMO : bruine et pluie verglaçantes
# variables qualitatives : vigilance (niveau 0 à 4) ou annonce (0 / 1)
QUALITATIVE = ["vigilance_vent", "vigilance_orages", "vigilance_pluie_crue", "vigilance_neige_verglas",
               "vigilance_canicule", "vigilance_feux", "greve_controle_aerien"]
# variables des chaînes mondiales (veille/chains_monde.py, v0.34) : relatives au climat local, vigilances CAP, aviation
WORLD = ["chaleur_rel", "froid_rel", "vent_rel", "pluie_rel", "vigilance_froid", "vigilance_cyclone", "cyclone_proche",
         "perturbation_atc", "feux_actifs", "taf_visibilite", "taf_rafales", "taf_orage", "taf_neige", "taf_verglacant"]
# variables des chaînes sécurité et politiques (veille/chains_securite.py, v0.35) : incidents, agenda, niveau, Pulse
SECURITY = ["troubles_7j", "troubles_anomalie", "violences_7j", "violences_anomalie", "crime_7j", "crime_anomalie",
            "politique_7j", "terrorisme_30j", "election_proche", "greve_annoncee", "rassemblement", "niveau_pays",
            "pulse", "pulse_baisse_7j", "epidemie_pays_7j", "epidemie_pays_30j", "epidemie_anomalie", "coupure_internet_7j",
            "czib_actif", "avis_maritime", "cyber_pays_7j", "cyber_pays_30j", "cyber_anomalie", "alerte_cert_7j",
            "panne_elec_7j", "panne_elec_30j", "panne_elec_nationale_7j", "prix_alim_12m", "prix_alim_3m",
            "prix_carbu_12m", "prix_carbu_3m", "troubles_pays_7j", "troubles_pays_anomalie", "maritime_30j",
            "maritime_7j", "maritime_anomalie", "cable_coupe_7j", "cable_coupe_30j"]
VARIABLES = sorted(OPEN_METEO) + ["pluie_verglacante"] + QUALITATIVE + WORLD + SECURITY

# vigilance Angor (titre de l'événement Meteoalarm « Vigilance orange vent – France … ») → variable
WARNING_WORDS = [("vigilance_neige_verglas", ("neige", "verglas")), ("vigilance_orages", ("orage",)),
                 ("vigilance_vent", ("vent",)), ("vigilance_canicule", ("chaleur", "canicule")),
                 ("vigilance_feux", ("feux", "feu de")), ("vigilance_pluie_crue", ("pluie", "crue", "inondation", "submersion"))]
WARNING_SOURCES = ("Meteoalarm", "Vigicrues")
WARNING_HOURS = 36           # durée supposée d'une vigilance sans date de fin (champ `end`) dans l'événement
VIGICRUES_KM = 40            # un tronçon en vigilance compte pour les points à moins de 40 km
ATC_WORDS = ("contrôle aérien", "controle aerien", "contrôleurs aériens", "controleurs aeriens", "aiguilleurs du ciel",
             "dgac", "air traffic control", "atc strike")
DEFAULTS = {"enabled": True, "refresh_h": 3, "max_points": 300, "batch": 100, "time_budget_s": 60, "past_days": 2,
            "forecast_days": 7, "node_timeout_s": 90}


def _norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def load(directory=DIR):
    """Chaînes (config/foresight/chains/*.json, sauf points_*.json) et points de veille France."""
    chains = []
    for p in sorted(Path(directory).glob("*.json")):
        if p.name.startswith("points_"):
            continue
        chains.append(json.loads(p.read_text(encoding="utf-8")))
    points = json.loads((Path(directory) / "points_fr.json").read_text(encoding="utf-8"))["points"]
    return chains, points


def validate(chains, points=None):
    """Anomalies de configuration (liste vide si tout est publiable). Même contrôle que AngorChains.validate (JS)."""
    err, codes = [], set()
    for c in chains:
        code = c.get("code") or "?"
        if code in codes:
            err.append(f"{code} : code en double")
        codes.add(code)
        for k in ("nom", "consequence"):
            if not (c.get(k) or {}).get("fr") or not (c.get(k) or {}).get("en"):
                err.append(f"{code} : {k} {{fr, en}} requis")
        if not c.get("impacts"):
            err.append(f"{code} : au moins un impact")
        for im in c.get("impacts") or []:
            if not im.get("secteur") or not isinstance(im.get("hausse"), (int, float)) or not isinstance(im.get("delai_h", 0), (int, float)):
                err.append(f"{code} : impact incomplet (secteur, delai_h, hausse)")
        err += _walk(code, c.get("condition"), "condition")
        for cas in c.get("cascade") or []:
            if cas.get("code") and cas["code"] not in {x.get("code") for x in chains}:
                err.append(f"{code} : cascade vers une chaîne inconnue « {cas['code']} »")
    if points is not None:
        ids = [p.get("id") for p in points]
        if len(ids) != len(set(ids)):
            err.append("points_fr.json : identifiants en double")
        for p in points:
            if not (41 <= float(p.get("lat", 0)) <= 51.5 and -5.5 <= float(p.get("lon", 0)) <= 10):
                err.append(f"points_fr.json : {p.get('id')} hors de France métropolitaine")
    return err


def _walk(code, n, path):
    if not isinstance(n, dict):
        return [f"{code} : nœud vide ({path})"]
    if n.get("var"):
        e = []
        if n["var"] not in VARIABLES:
            e.append(f"{code} : variable inconnue « {n['var']} » ({path})")
        if not isinstance(n.get("de"), (int, float)) or not isinstance(n.get("a"), (int, float)):
            e.append(f"{code} : rampe de/a requise ({path})")
        if n.get("agg") and n["agg"] not in ("max", "min", "somme", "moyenne"):
            e.append(f"{code} : agrégat inconnu « {n['agg']} » ({path})")
        if not (n.get("label") or {}).get("fr") or not (n.get("label") or {}).get("en"):
            e.append(f"{code} : libellé {{fr, en}} requis ({path})")
        return e
    op, items = n.get("op"), n.get("items") or []
    if op not in ("ET", "OU", "K", "SEQ"):
        return [f"{code} : opérateur inconnu « {op} » ({path})"]
    e = [] if items else [f"{code} : {op} sans critère ({path})"]
    if op == "SEQ" and len(items) != 2:
        e.append(f"{code} : SEQ demande exactement 2 critères ({path})")
    if op == "K" and not (isinstance(n.get("k"), int) and 1 <= n["k"] <= len(items)):
        e.append(f"{code} : K demande 1 ≤ k ≤ n ({path})")
    for i, k in enumerate(items):
        e += _walk(code, k, f"{path}.{i}")
    return e


def needed_vars(chains):
    """Variables utilisées par au moins une chaîne."""
    out = set()

    def walk(n):
        if n.get("var"):
            out.add(n["var"])
        for k in n.get("items") or []:
            walk(k)
    for c in chains:
        walk(c.get("condition") or {})
    return out


# ------------------------------------------------------------------ 1. prévisions Open-Meteo
def _series_from(item):
    """Une réponse Open-Meteo (un point) → {time: [s], vars: {variable: [...]}}."""
    h = item.get("hourly") or {}
    t = h.get("time") or []
    vars_ = {name: h.get(om) for name, om in OPEN_METEO.items() if isinstance(h.get(om), list)}
    if isinstance(h.get("weather_code"), list):
        vars_["pluie_verglacante"] = [None if c is None else int(int(c) in FREEZING_CODES) for c in h["weather_code"]]
    return {"time": [int(x) for x in t], "vars": vars_}


def fetch_forecast(points, cfg, log):
    """Prévisions horaires par lots ; renvoie {id_point: série}. Un lot en échec est sauté (journal), jamais d'exception."""
    hourly = ",".join(list(OPEN_METEO.values()) + ["weather_code"])
    out, budget, fails = {}, time.time() + float(cfg["time_budget_s"]), 0
    step = max(1, int(cfg["batch"]))
    for i in range(0, len(points), step):
        if time.time() > budget:
            log(f"  Chaînes de risque : budget de temps atteint après {len(out)} points")
            break
        lot = points[i:i + step]
        params = {"latitude": ",".join(f"{p['lat']:.3f}" for p in lot), "longitude": ",".join(f"{p['lon']:.3f}" for p in lot),
                  "hourly": hourly, "past_days": cfg["past_days"], "forecast_days": cfg["forecast_days"],
                  "timezone": "UTC", "timeformat": "unixtime", "wind_speed_unit": "kmh"}
        try:
            data = http.get_json(URL, params=params, retries=1, timeout=30)
        except Exception as exc:
            fails += 1
            log(f"  Chaînes de risque : lot {i // step + 1} Open-Meteo en échec ({type(exc).__name__})")
            if fails >= 2 and not out:
                break
            continue
        items = data if isinstance(data, list) else [data]
        for p, item in zip(lot, items):
            s = _series_from(item or {})
            if s["time"]:
                out[p["id"]] = s
    return out


# ------------------------------------------------------------------ 2. variables qualitatives
def _ts(s):
    try:
        return int(datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp())
    except (TypeError, ValueError):
        return None


def _warning_var(e):
    t = _norm(f"{e.get('title') or ''} {e.get('summary') or ''}")
    if e.get("source") == "Vigicrues":
        return "vigilance_pluie_crue"
    for var, words in WARNING_WORDS:
        if any(_norm(w) in t for w in words):
            return var
    return None


def _tok(s):
    """Nom de zone comparable : sans accents ni casse, ponctuation (tirets, apostrophes) ramenée à des espaces."""
    return " ".join(re.sub(r"[^a-z0-9]+", " ", _norm(s)).split())


def _areas(e):
    """Zones d'une vigilance Meteoalarm : liste complète (champ `areas`, v0.33), sinon la liste du résumé
    (« Zones : Gironde, Landes (+3). »), qui peut être tronquée à 12 zones."""
    if isinstance(e.get("areas"), list) and e["areas"]:
        return {_tok(a) for a in e["areas"]}
    m = re.search(r"Zones\s*:\s*(.+?)(?:\.\s|\.$|$)", e.get("summary") or "")
    text = m.group(1) if m else (e.get("place") or "")
    return {_tok(re.sub(r"\(\+\d+\)", "", a)) for a in text.split(",") if a.strip()}


def _touches(e, p):
    """Une vigilance concerne-t-elle ce point ? Meteoalarm : le département du point est l'une des zones (égalité
    stricte : « Haute-Loire » ne touche pas la Loire) ; Vigicrues : distance."""
    if e.get("source") == "Vigicrues":
        try:
            return haversine_km(float(e["lat"]), float(e["lon"]), p["lat"], p["lon"]) <= VIGICRUES_KM
        except (KeyError, TypeError, ValueError):
            return False
    return bool(p.get("dep_nom")) and _tok(p["dep_nom"]) in _areas(e)


def qualitative(points, times, events, agenda):
    """Séries horaires des vigilances et des grèves du contrôle aérien pour chaque point (sur la grille `times`)."""
    warns = []
    for e in events or []:
        if e.get("source") not in WARNING_SOURCES or (e.get("country") or "FR") != "FR":
            continue
        var, start = _warning_var(e), _ts(e.get("start") or e.get("date"))
        if var and start:
            end = _ts(e.get("end")) if e.get("end") else None   # fin de validité Meteoalarm (v0.33), sinon 36 h
            warns.append((var, start, end if end and end > start else start + WARNING_HOURS * 3600,
                          int(e.get("severity") or 0), e))
    strikes = []
    for a in agenda or []:
        if a.get("type") != "strike" or (a.get("iso") or "FR") != "FR":
            continue
        if not any(_norm(w) in _norm(f"{a.get('t_fr') or ''} {a.get('t_en') or ''} {a.get('note_fr') or ''}") for w in ATC_WORDS):
            continue
        d0 = _ts(f"{a['d']}T00:00:00+00:00")
        d1 = _ts(f"{a.get('e') or a['d']}T23:59:59+00:00")
        if d0 and d1:
            strikes.append((d0, d1))
    out = {}
    for p in points:
        series = {}
        for var, t0, t1, sev, e in warns:
            if not _touches(e, p):
                continue
            row = series.setdefault(var, [0] * len(times))
            for i, t in enumerate(times):
                if t0 <= t <= t1:
                    row[i] = max(row[i], sev)
        if p.get("type") == "aeroport" and strikes:
            series["greve_controle_aerien"] = [int(any(a <= t <= b for a, b in strikes)) for t in times]
        out[p["id"]] = series
    return out


def merge(forecast, points, events, agenda):
    """Prévisions + variables qualitatives, sur la grille horaire de chaque point. Les variables qualitatives absentes
    valent 0 (aucune vigilance, aucune grève) dès qu'un point a des prévisions."""
    grid = next((s["time"] for s in forecast.values() if s.get("time")), [])
    qual = qualitative([p for p in points if p["id"] in forecast], grid, events, agenda)
    out = {}
    for pid, s in forecast.items():
        times = s["time"]
        q = qual.get(pid, {}) if times == grid else qualitative([p for p in points if p["id"] == pid], times, events, agenda).get(pid, {})
        vars_ = dict(s["vars"])
        for v in QUALITATIVE:
            vars_[v] = q.get(v) or [0] * len(times)
        out[pid] = {"time": times, "vars": vars_}
    return out


# ------------------------------------------------------------------ 3. évaluation (moteur JS commun)
def evaluate(chains, points, series, now, node=None, timeout=90, max_points_out=30):
    """Appelle tools/chains_eval.js ; renvoie la liste des résultats par chaîne (ou lève l'erreur)."""
    node = node or shutil.which("node")
    if not node:
        raise FileNotFoundError("node")
    inp = {"now": now.astimezone(timezone.utc).isoformat(), "chains": chains, "points": points, "series": series,
           "max_points_out": max_points_out}
    p = subprocess.run([node, str(ENGINE)], input=json.dumps(inp, ensure_ascii=False), capture_output=True, text=True,
                       timeout=timeout, check=True, encoding="utf-8")
    return json.loads(p.stdout)["results"]


def _driver(r):
    """Critère le plus fort au pic du point le plus touché (« par Rafales maximales sur 3 h = 112 »), pour calibrer."""
    def leaves(e):
        return [e] if e.get("var") else [x for k in e.get("criteres") or [] for x in leaves(k)]
    pts = r.get("points") or []
    exp = (pts[0].get("explication") if pts else None) or {}
    best = max(leaves(exp), key=lambda e: e.get("degre") or 0, default=None)
    if not best or not best.get("degre"):
        return ""
    return f" ; par « {best.get('label', best.get('var'))} » = {best.get('valeur')}"


def summary(results):
    """Ligne de journal : chaînes en pré-alerte ou en alerte, avec leurs points."""
    hot = [r for r in results if r["level"] in ("prealerte", "alerte")]
    watch = [r for r in results if r["level"] == "surveiller"]
    parts = [f"{r['code']} {'alerte' if r['level'] == 'alerte' else 'pré-alerte'} ({r['exposition']['prealerte']} point(s), "
             f"{', '.join(p['nom'] for p in r['points'][:3])}{_driver(r)})" for r in hot]
    return (f"{len(results)} chaîne(s), {len(hot)} en pré-alerte ou alerte, {len(watch)} à surveiller"
            + (" : " + " ; ".join(parts) if parts else ""))


# ------------------------------------------------------------------ 4. page « Risques à venir » (étape 3)
ATTRIBUTION = {"meteo": "Weather data by Open-Meteo.com (CC BY 4.0)", "meteo_url": "https://open-meteo.com/",
               "points": "GeoNames (CC BY 4.0)", "vigilances": "Meteoalarm / EUMETNET, Météo-France, Vigicrues"}


def page_payload(results, now, n_points, world=None, n_world=0, bilan=None):
    """Données de docs/risques.html : résultats par chaîne (points non calmes avec frise J0 à J+7 et explication),
    secteurs touchés, date de calcul et attributions ; chaînes mondiales (zone « MONDE ») à la suite, v0.34.
    Rien de personnel : des prévisions en des points fixes."""
    for r in results:
        r.setdefault("zone", "FR")
    allr = list(results) + list(world or [])
    sectors = sorted({im.get("secteur") for r in allr for im in r.get("impacts") or [] if im.get("secteur")})
    attribution = dict(ATTRIBUTION)
    if world:
        from .chains_monde import ATTRIBUTION as WORLD_ATTR
        attribution.update(WORLD_ATTR)
    return {"generated": now.astimezone(timezone.utc).isoformat(), "points": n_points, "points_monde": n_world,
            "sectors": sectors, "chains": allr, "attribution": attribution, "bilan": bilan}


# ------------------------------------------------------------------ 5. étape de la collecte
def _cached(path, now, refresh_h):
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        at = datetime.fromisoformat(doc["fetched"])
        if now - at < timedelta(hours=refresh_h) and doc.get("series"):
            return doc["series"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def points_for(chain, points):
    """Points auxquels une chaîne s'applique (même règle que AngorChains.applies)."""
    types, deps = (chain.get("points") or {}).get("types") or [], (chain.get("points") or {}).get("deps") or []
    return [p for p in points if (not types or p.get("type") in types) and (not deps or p.get("dep") in deps)]


def run(events, agenda_events, settings, log, now=None, data_dir=DATA, publish_page=True, world_step=False, context=None):
    """Étape de la collecte : ne lève jamais d'exception ; renvoie les résultats (liste vide si rien n'a pu être évalué)."""
    try:
        cfg = {**DEFAULTS, **((settings or {}).get("chains") or {})}
        if not cfg.get("enabled", True):
            return []
        now = now or datetime.now(timezone.utc)
        chains, points = load()
        bad = validate(chains, points)
        if bad:
            log(f"  Chaînes de risque : configuration à corriger ({bad[0]}{' …' if len(bad) > 1 else ''})")
            chains = [c for c in chains if not any(m.startswith(f"{c.get('code')} :") for m in bad)]
        points = points[:int(cfg["max_points"])]
        data_dir = Path(data_dir)
        data_dir.mkdir(parents=True, exist_ok=True)
        inject = None
        if world_step:   # v0.35 : seuils appris par la confrontation des prévisions aux incidents constatés
            from . import foresight_verif
            inject = foresight_verif.apply(foresight_verif.learned(data_dir))
            chains = inject(chains)
        cache = data_dir / "chains_forecast.json"
        forecast = _cached(cache, now, float(cfg["refresh_h"]))
        if forecast is None:
            forecast = fetch_forecast(points, cfg, log)
            if forecast:
                cache.write_text(json.dumps({"fetched": now.isoformat(), "series": forecast}, separators=(",", ":")),
                                 encoding="utf-8")
        if not forecast:
            log("  Chaînes de risque : aucune prévision disponible, étape sautée")
            return []
        series = merge(forecast, points, events, agenda_events)
        results = evaluate(chains, points, series, now, timeout=int(cfg["node_timeout_s"]))
        (data_dir / "chains.json").write_text(json.dumps({"generated": now.isoformat(), "points": len(series),
                                                          "results": results}, ensure_ascii=False), encoding="utf-8")
        log(f"  Chaînes de risque : {summary(results)}")
        world, n_world, bilan = [], 0, None
        if world_step:   # étape 5 : chaînes mondiales (jamais bloquant, résultats à part : data/chains_monde.json)
            from . import chains_monde, chains_securite, constat_meteo, foresight_verif
            world, n_world = chains_monde.run(events, agenda_events, settings, log, now=now, data_dir=data_dir, learned=inject)
            # v0.35 : chaînes sécurité et politiques (troubles, violence, terrorisme, criminalité, instabilité)
            sec, n_sec = chains_securite.run(events, agenda_events, settings, log, now=now, context=context, learned=inject)
            world = world + sec
            n_world = max(n_world, n_sec)
            # v0.35 : apprentissage (registre des prévisions, vérification par les incidents, seuils ajustés)
            try:
                wch, wpts = chains_monde.load()
                sch, spts = chains_securite.load()
                defs = list(chains) + wch + sch
                pbc = {c["code"]: points_for(c, points) for c in chains}
                pbc.update({c["code"]: points_for(c, wpts) for c in wch})
                pbc.update({c["code"]: points_for(c, spts) for c in sch})
                _, _, bilan = foresight_verif.run(results + world, defs, pbc, events, now, log, data_dir, releves=constat_meteo.update)
                # v0.198 : la fiabilité mesurée accompagne les résultats lus par le robot de coordination, juste après
                (data_dir / "chains.json").write_text(json.dumps({"generated": now.isoformat(), "points": len(series),
                                                                  "results": results}, ensure_ascii=False), encoding="utf-8")
                if publish_page and bilan:   # v0.82 : page « Fiabilité » (docs/data/fiabilite.js, réservé aux comptes)
                    from . import fiabilite
                    names = {c["code"]: (c.get("nom") or {}).get("fr") for c in defs}
                    fiabilite.write(bilan, names, (context or {}).get("source_quality"), now, log,
                                    jeu=(context or {}).get("jeu_test"), portee=(context or {}).get("portee"), fiches=(context or {}).get("fiches"), geoloc=(context or {}).get("geoloc"),
                                    relecture=(context or {}).get("relecture"), apport=(context or {}).get("apport"))
            except Exception as exc:
                log(f"  Apprentissage : sauté ({type(exc).__name__})")
        if publish_page:   # étape 3 : page « Risques à venir » (docs/data/chains.js, réservé aux comptes validés)
            publish.write_js("chains.js", "VS_CHAINS", page_payload(results, now, len(series), world, n_world, bilan))
        return results
    except Exception as exc:  # ne fait jamais échouer la collecte
        log(f"  Chaînes de risque : sautées ({type(exc).__name__})")
        return []
