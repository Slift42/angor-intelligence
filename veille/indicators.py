"""Indicateurs structurels par pays (v0.27), pour les fiches pays des tendances de risques.

Sources publiques, sans clé, interrogées une fois par semaine (au plus) et gardées dans data/indicators.json :
- FMI, World Economic Outlook via l'API DataMapper : croissance du PIB réel, inflation, dette publique (% du PIB),
  chômage – année en cours et suivante (projections) ; si le FMI refuse (403 depuis les serveurs de GitHub, constaté
  depuis le 15/11/2026), repli sur la Banque mondiale (World Development Indicators, mêmes indicateurs, données
  observées des dernières années, sans projection) – la page le signale ;
- Banque mondiale, Worldwide Governance Indicators (source 3 de l'API) : stabilité politique et absence de violence,
  efficacité des pouvoirs publics, État de droit, maîtrise de la corruption (scores de 0 à 100) ;
- BCE, taux d'intérêt à long terme de convergence (jeu IRS, 10 ans, pays de l'UE) : rendement souverain et écart avec
  l'Allemagne ;
- PAM (Programme alimentaire mondial, suivi des marchés VAM), via l'API HDX HAPI de l'OCHA (v0.57) : prix de détail des
  céréales et tubercules et des carburants sur environ 90 pays (surtout Afrique, Moyen-Orient, Asie, Amérique latine) ;
  évolution médiane sur 12 mois et sur 3 mois, marché par marché. Licence CC BY-IGO (crédit : « WFP – World Food
  Programme, via HDX HAPI »). L'API demande un « app_identifier » (nom d'application et e-mail encodés, gratuit, pas un
  secret) : celui de l'alerte précoce (config/early_warning.json, `hapi_app_identifier`), ou la variable d'environnement
  HDX_HAPI_APP_IDENTIFIER si elle est définie ; sans aucun des deux, ce volet est sauté proprement ;
- HCR (Haut-Commissariat des Nations unies pour les réfugiés), base de statistiques sur les populations réfugiées, via
  HDX HAPI (v0.59) : réfugiés, personnes en situation assimilée, demandeurs d'asile et autres personnes ayant besoin
  d'une protection internationale, par pays d'accueil et par pays d'origine, chiffres annuels (fin d'année) et,
  quand le HCR les publie, semestriels. Licence CC BY 4.0 (crédit : « UNHCR Refugee Population Statistics Database,
  via HDX HAPI », avec un lien vers https://www.unhcr.org/terms-use-datasets) ; même app_identifier que le PAM.
Chaque pays reçoit des « signaux structurels » quand un seuil est franchi (récession, inflation forte, dette lourde,
chômage élevé, forte instabilité, écart de taux tendu). Ils éclairent les tendances économiques, financières et
politiques ; ils ne remplacent pas l'analyse.
"""
import csv
import io
import json
import os
import re
import statistics
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from pathlib import Path

from . import http

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "indicators.json"
IMF_URL = "https://www.imf.org/external/datamapper/api/v1/{code}"
IMF = {"growth": "NGDP_RPCH", "inflation": "PCPIPCH", "debt": "GGXWDG_NGDP", "unemployment": "LUR"}
WB_URL = "https://api.worldbank.org/v2/country/all/indicator/{code}"
WGI = {"stability": "GOV_WGI_PV.SC", "effectiveness": "GOV_WGI_GE.SC", "rule_of_law": "GOV_WGI_RL.SC",
       "corruption": "GOV_WGI_CC.SC"}
# repli du FMI : Banque mondiale, World Development Indicators (source 2), dernières valeurs observées
WDI = {"growth": "NY.GDP.MKTP.KD.ZG", "inflation": "FP.CPI.TOTL.ZG", "debt": "GC.DOD.TOTL.GD.ZS",
       "unemployment": "SL.UEM.TOTL.ZS"}
ECB_URL = "https://data-api.ecb.europa.eu/service/data/IRS/M..L.L40.CI.0000.EUR.N.Z"
# PAM via HDX HAPI (v0.57) : prix mensuels par marché ; seules les synthèses par pays sont gardées dans le cache
HAPI_URL = "https://hapi.humdata.org/api/v2/food-security-nutrition-poverty/food-prices-market-monitor"
HAPI_ENV = "HDX_HAPI_APP_IDENTIFIER"
EW_CONFIG = ROOT / "config" / "early_warning.json"   # porte déjà l'app_identifier HAPI de l'alerte précoce (v0.27)
HAPI_PAGE, HAPI_MAX_PAGES = 2000, 150
# v0.69 : le 14/12, la première page de 10 000 lignes répondait « 500 Internal Server Error » (requête mondiale trop
# lourde pour le serveur d'HDX) ; pages de 2 000 lignes et, sur une erreur 5xx, nouvel essai avec une page deux fois
# plus petite (jusqu'à HAPI_MIN_PAGE)
HAPI_MIN_PAGE = 250
# v0.72 : même à 250 lignes, la requête MONDIALE échouait (500) : le serveur d'HDX ne tient pas le filtre sur tous les
# pays à la fois. On interroge donc pays par pays (location_code), 4 à la fois, toutes catégories de produits d'un coup
# (tri par catégorie ensuite). Pays suivis par le PAM (VAM) ; ceux absents de notre carte sont sautés.
WFP_COUNTRIES = ("AFG", "AGO", "ARM", "BDI", "BEN", "BFA", "BGD", "BOL", "BTN", "CAF", "CIV", "CMR", "COD", "COG", "COL",
                 "DJI", "DOM", "DZA", "ECU", "EGY", "ETH", "GHA", "GIN", "GMB", "GNB", "GTM", "HND", "HTI", "IDN", "IND",
                 "IRN", "IRQ", "JOR", "KEN", "KGZ", "KHM", "LAO", "LBN", "LBR", "LBY", "LKA", "LSO", "MDA", "MDG", "MLI",
                 "MMR", "MOZ", "MRT", "MWI", "NAM", "NER", "NGA", "NIC", "NPL", "PAK", "PER", "PHL", "PSE", "RWA", "SDN",
                 "SEN", "SLE", "SLV", "SOM", "SSD", "SWZ", "SYR", "TCD", "TGO", "TJK", "TLS", "TUR", "TZA", "UGA", "UKR",
                 "VEN", "YEM", "ZAF", "ZMB", "ZWE")
HAPI_WORKERS, WFP_COUNTRY_PAGES, WFP_BUDGET_S = 4, 10, 300
# volet → (catégorie de produits HAPI, filtre sur le nom du produit, nombre minimal de séries par pays)
WFP_BASKETS = {"food": ("cereals and tubers", None, 3), "fuel": ("non-food", r"fuel|diesel|petrol|gasoline|kerosene", 2)}
FOOD_YOY, FOOD_M3 = 30.0, 20.0   # seuils (en %) de la flambée : sur 12 mois ou sur 3 mois
# HCR via HDX HAPI (v0.59) : populations relevant de la protection internationale (pas les déplacés internes, déjà lus
# par subdivision dans l'alerte précoce, ni les apatrides)
UNHCR_URL = "https://hapi.humdata.org/api/v2/affected-people/refugees-persons-of-concern"
UNHCR_GROUPS = ("REF", "ROC", "ASY", "OIP")
UNHCR_MIN, UNHCR_RISE = 50000, 25.0   # signal : au moins 50 000 personnes et +25 % en un an
UNHCR_BUDGET_S = 180
REFRESH_DAYS = {"imf": 7, "wgi": 30, "ecb": 3, "wfp": 7, "unhcr": 30}
# seuils des signaux structurels : (clé, test, libellé de l'indicateur)
FLAGS = {"recession": lambda r: _imf(r, "growth") is not None and _imf(r, "growth") < 0,
         "high_inflation": lambda r: _imf(r, "inflation") is not None and _imf(r, "inflation") >= 10,
         "heavy_debt": lambda r: _imf(r, "debt") is not None and _imf(r, "debt") >= 100,
         "high_unemployment": lambda r: _imf(r, "unemployment") is not None and _imf(r, "unemployment") >= 15,
         "unstable": lambda r: (r.get("wgi") or {}).get("stability") is not None and r["wgi"]["stability"][0] < 20,
         "spread": lambda r: r.get("spread") is not None and r["spread"] >= 150,
         "food_prices": lambda r: _surge((r.get("wfp") or {}).get("food")),
         "fuel_prices": lambda r: _surge((r.get("wfp") or {}).get("fuel")),
         "refugee_influx": lambda r: _rise((r.get("unhcr") or {}).get("hosted")),
         "refugee_outflow": lambda r: _rise((r.get("unhcr") or {}).get("origin"))}
# identifiants dans config/foresight/sources.json
SOURCES = {"imf": "imf_datamapper", "wgi": "wgi", "ecb": "ecb_irs", "wfp": "wfp_food_prices", "unhcr": "unhcr"}


def _surge(rec):
    """Flambée des prix : médiane des marchés en hausse d'au moins FOOD_YOY % sur 12 mois ou FOOD_M3 % sur 3 mois."""
    if not rec:
        return False
    return (rec.get("yoy") is not None and rec["yoy"] >= FOOD_YOY) or (rec.get("m3") is not None and rec["m3"] >= FOOD_M3)


def _rise(rec):
    """Hausse forte : au moins UNHCR_MIN personnes et +UNHCR_RISE % par rapport à la même date un an plus tôt."""
    return bool(rec) and (rec.get("n") or 0) >= UNHCR_MIN and rec.get("chg") is not None and rec["chg"] >= UNHCR_RISE


def _imf(rec, key):
    """Valeur FMI de l'année en cours (projection), sinon de la plus récente disponible."""
    vals = (rec.get("imf") or {}).get(key) or {}
    year = str(datetime.now(timezone.utc).year)
    if year in vals:
        return vals[year]
    return vals[max(vals)] if vals else None


def parse_imf(data, code, iso3_to_iso2, years):
    out = {}
    for iso3, series in ((data.get("values") or {}).get(code) or {}).items():
        iso2 = iso3_to_iso2.get(iso3)
        if not iso2 or not isinstance(series, dict):
            continue
        vals = {y: round(float(series[y]), 1) for y in years if series.get(y) is not None}
        if vals:
            out[iso2] = vals
    return out


def parse_wgi(data, iso3_to_iso2):
    """Réponse de l'API Banque mondiale : [métadonnées, [lignes]] → {iso2: [score, année]}."""
    rows = data[1] if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list) else []
    out = {}
    for r in rows:
        iso2 = iso3_to_iso2.get(r.get("countryiso3code") or "")
        if iso2 and r.get("value") is not None:
            if iso2 not in out or str(r.get("date")) > out[iso2][1]:
                out[iso2] = [round(float(r["value"]), 1), str(r.get("date"))]
    return out


def parse_wdi(data, iso3_to_iso2):
    """Réponse WDI de la Banque mondiale → {iso2: {année: valeur}} (même forme que parse_imf)."""
    rows = data[1] if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list) else []
    out = {}
    for r in rows:
        iso2 = iso3_to_iso2.get(r.get("countryiso3code") or "")
        if iso2 and r.get("value") is not None and r.get("date"):
            out.setdefault(iso2, {})[str(r["date"])] = round(float(r["value"]), 1)
    return out


def _wdi(iso3_to_iso2):
    out = {}
    for key, code in WDI.items():
        data = http.get_json(WB_URL.format(code=code), params={"format": "json", "mrv": 3, "per_page": 2000},
                             timeout=60, retries=1)
        out[key] = parse_wdi(data, iso3_to_iso2)
    if not out.get("growth"):
        raise ValueError("réponse WDI vide")
    return out


def parse_ecb(text):
    """CSV SDMX de la BCE → {iso2: [taux, mois]} (dernière observation de chaque pays)."""
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        area, period, value = r.get("REF_AREA"), r.get("TIME_PERIOD"), r.get("OBS_VALUE")
        if not area or not period or value in (None, ""):
            continue
        if area not in out or period > out[area][1]:
            out[area] = [round(float(value), 2), period]
    return out


def _month_index(period):
    """« 2026-10-01 » (ou « 2026-10-01T00:00:00 ») → nombre de mois depuis l'an 0, None si illisible."""
    try:
        y, m = str(period)[:7].split("-")
        return int(y) * 12 + int(m) - 1
    except (ValueError, TypeError):
        return None


def parse_wfp(rows, iso3_to_iso2, now, name_filter=None, min_series=3):
    """Lignes HAPI (prix mensuels par marché et produit) → {iso2: {"yoy", "m3", "n", "month"}}.

    Une série = un marché, un produit, une unité, une monnaie, un type de prix. On compare le dernier mois connu (au plus
    4 mois avant `now`) au même mois un an plus tôt (yoy) et trois mois plus tôt (m3), dans la monnaie locale. Le pays
    reçoit la médiane des séries (au moins `min_series`), ce qui écarte les marchés isolés et les erreurs de saisie."""
    rx = re.compile(name_filter, re.I) if name_filter else None
    series = {}
    for r in rows or []:
        if not isinstance(r, dict) or (rx and not rx.search(str(r.get("commodity_name") or ""))):
            continue
        try:
            price = float(r.get("price"))
        except (TypeError, ValueError):
            continue
        mi = _month_index(r.get("reference_period_start"))
        if price <= 0 or mi is None or not r.get("location_code"):
            continue
        key = (r["location_code"], r.get("market_code") or r.get("market_name"), r.get("commodity_code") or r.get("commodity_name"),
               r.get("unit"), r.get("currency_code"), r.get("price_type"))
        series.setdefault(key, {})[mi] = price
    now_mi = now.year * 12 + now.month - 1
    per = {}
    for key, months in series.items():
        last = max(months)
        if now_mi - last > 4:
            continue
        rec = per.setdefault(key[0], {"yoy": [], "m3": [], "last": last})
        rec["last"] = max(rec["last"], last)
        for name, lag in (("yoy", 12), ("m3", 3)):
            if last - lag in months:
                rec[name].append((months[last] / months[last - lag] - 1) * 100)
    out = {}
    for iso3, rec in per.items():
        iso2 = iso3_to_iso2.get(iso3)
        n = max(len(rec["yoy"]), len(rec["m3"]))
        if not iso2 or n < min_series:
            continue
        y, m = divmod(rec["last"], 12)
        out[iso2] = {"yoy": round(statistics.median(rec["yoy"]), 1) if len(rec["yoy"]) >= min_series else None,
                     "m3": round(statistics.median(rec["m3"]), 1) if len(rec["m3"]) >= min_series else None,
                     "n": n, "month": f"{y:04d}-{m + 1:02d}"}
    return out


def _hapi_pages(params, deadline, max_pages):
    """Toutes les pages d'une requête HAPI ; sur une erreur 5xx, même position avec une page deux fois plus petite."""
    rows, size, offset = [], HAPI_PAGE, 0
    for _ in range(max_pages * 4):
        if time.monotonic() > deadline:
            raise TimeoutError("budget de temps épuisé")
        try:
            data = http.get_json(HAPI_URL, params={**params, "limit": size, "offset": offset}, timeout=60, retries=1)
        except Exception as exc:
            code = getattr(getattr(exc, "response", None), "status_code", None)
            if code and code >= 500 and size > HAPI_MIN_PAGE:
                size //= 2
                continue
            raise
        batch = (data or {}).get("data") if isinstance(data, dict) else None
        if not isinstance(batch, list):
            raise ValueError("réponse HAPI sans « data »")
        rows.extend(batch)
        offset += len(batch)
        if len(batch) < size or offset >= HAPI_PAGE * max_pages:
            break
    return rows


def _wfp(app_id, iso3_to_iso2, now, log):
    """Prix du PAM par HDX HAPI, pays par pays (v0.72), HAPI_WORKERS requêtes à la fois, budget WFP_BUDGET_S s."""
    y, m = divmod(now.year * 12 + now.month - 1 - 16, 12)
    start = f"{y:04d}-{m + 1:02d}-01"
    deadline = time.monotonic() + WFP_BUDGET_S
    todo = [c for c in WFP_COUNTRIES if c in iso3_to_iso2]
    rows, failed, last_exc = [], [], None
    base = {"app_identifier": app_id, "price_type": "Retail", "start_date": start, "output_format": "json"}
    ex = ThreadPoolExecutor(HAPI_WORKERS)
    try:
        futs = {ex.submit(_hapi_pages, {**base, "location_code": c}, deadline, WFP_COUNTRY_PAGES): c for c in todo}
        pending = set(futs)
        while pending:
            done, pending = wait(pending, timeout=max(0.0, deadline - time.monotonic() + 5), return_when=FIRST_COMPLETED)
            if not done:
                break
            for f in done:
                try:
                    rows.extend(f.result())
                except Exception as exc:
                    failed.append(futs[f])
                    last_exc = exc
        failed += [futs[f] for f in pending]
    finally:
        ex.shutdown(wait=False, cancel_futures=True)
    if failed:
        log(f"  Indicateurs : PAM, {len(failed)} pays sur {len(todo)} sans réponse ({', '.join(sorted(failed)[:8])}"
            f"{'…' if len(failed) > 8 else ''}) ; dernière erreur : {type(last_exc).__name__ if last_exc else 'délai'}")
    if len(failed) == len(todo) and last_exc:
        raise last_exc
    out = {}
    for basket, (category, name_filter, min_series) in WFP_BASKETS.items():
        sub = [r for r in rows if isinstance(r, dict) and str(r.get("commodity_category") or "").lower() == category]
        out[basket] = parse_wfp(sub, iso3_to_iso2, now, name_filter, min_series)
    if not out.get("food"):
        raise ValueError("aucun prix alimentaire exploitable")
    return out


def _cell_value(cell):
    """Effectif d'une case (origine, accueil, groupe, période) : la ligne totale (sexe et âge « all ») si elle existe,
    sinon la somme par sexe (âge « all »), sinon la somme par tranche d'âge (sexe « all ») ; jamais les deux à la fois,
    pour ne pas compter deux fois."""
    if cell["total"] is not None:
        return cell["total"]
    if cell["gender"]:
        return sum(cell["gender"].values())
    if cell["age"]:
        return sum(cell["age"].values())
    return None


def parse_unhcr(rows, iso3_to_iso2, now):
    """Lignes HAPI du HCR → {"hosted": {iso2: rec}, "origin": {iso2: rec}}, rec = {"n", "prev", "chg", "period"}.

    `hosted` : personnes accueillies par le pays ; `origin` : personnes originaires du pays, accueillies ailleurs. On
    garde la période la plus récente du pays (fin de période au plus 30 mois avant `now`) et on la compare à la même
    date un an plus tôt. Les codes d'origine inconnus (apatrides, « UNK ») comptent dans l'accueil, pas dans l'origine."""
    cells = {}
    for r in rows or []:
        if not isinstance(r, dict) or r.get("population_group") not in UNHCR_GROUPS:
            continue
        try:
            pop = float(r.get("population"))
        except (TypeError, ValueError):
            continue
        end = str(r.get("reference_period_end") or "")[:10]
        if pop < 0 or len(end) != 10 or _month_index(end) is None:
            continue
        key = (r.get("origin_location_code") or "", r.get("asylum_location_code") or "", r["population_group"], end)
        cell = cells.setdefault(key, {"total": None, "gender": {}, "age": {}})
        gender, age = str(r.get("gender") or "all").lower(), str(r.get("age_range") or "all").lower()
        if gender == "all" and age == "all":
            cell["total"] = pop
        elif age == "all":
            cell["gender"][gender] = pop
        elif gender == "all":
            cell["age"][age] = pop
    sums = {"hosted": {}, "origin": {}}
    for (origin, asylum, _, end), cell in cells.items():
        v = _cell_value(cell)
        if v is None:
            continue
        for side, iso3 in (("hosted", asylum), ("origin", origin)):
            if iso3 and iso3 != (origin if side == "hosted" else asylum):
                by = sums[side].setdefault(iso3, {})
                by[end] = by.get(end, 0) + v
    now_mi = now.year * 12 + now.month - 1
    out = {"hosted": {}, "origin": {}}
    for side, by_iso in sums.items():
        for iso3, by_end in by_iso.items():
            iso2 = iso3_to_iso2.get(iso3)
            last = max(by_end)
            if not iso2 or now_mi - _month_index(last) > 30:
                continue
            prev = by_end.get(f"{int(last[:4]) - 1:04d}{last[4:]}")
            n = round(by_end[last])
            out[side][iso2] = {"n": n, "prev": round(prev) if prev is not None else None,
                               "chg": round((n / prev - 1) * 100, 1) if prev else None,
                               "period": last[:4] if last[5:] == "12-31" else last[:7]}
    return out


def _unhcr(app_id, iso3_to_iso2, now, log):
    """Populations du HCR par HDX HAPI, groupe par groupe, page par page (budget UNHCR_BUDGET_S s au total)."""
    start = f"{now.year - 3:04d}-01-01"
    t0, rows, truncated = time.monotonic(), [], False
    for group in UNHCR_GROUPS:
        for page in range(HAPI_MAX_PAGES):
            if time.monotonic() - t0 > UNHCR_BUDGET_S:
                truncated = True
                break
            data = http.get_json(UNHCR_URL, params={"app_identifier": app_id, "population_group": group, "start_date": start,
                                                    "output_format": "json", "limit": HAPI_PAGE, "offset": page * HAPI_PAGE},
                                 timeout=90, retries=1)
            batch = (data or {}).get("data") if isinstance(data, dict) else None
            if not isinstance(batch, list):
                raise ValueError("réponse HAPI sans « data »")
            rows.extend(batch)
            if len(batch) < HAPI_PAGE:
                break
        else:
            truncated = True
    if truncated:
        log(f"  Indicateurs : HCR tronqué à {len(rows)} lignes (plafond de pages ou de temps)")
    out = parse_unhcr(rows, iso3_to_iso2, now)
    if not out["hosted"]:
        raise ValueError("aucune population réfugiée exploitable")
    return out


def hapi_app_id():
    """app_identifier HDX HAPI : variable d'environnement, sinon celui de l'alerte précoce, sinon chaîne vide."""
    env = os.environ.get(HAPI_ENV, "").strip()
    if env:
        return env
    try:
        return str(json.loads(EW_CONFIG.read_text(encoding="utf-8")).get("hapi_app_identifier") or "").strip()
    except (OSError, ValueError):
        return ""


RETRY_HOURS = 6   # après un échec, on ne réinterroge pas la source à chaque passage (toutes les 30 min)


def _due(cache, key, now):
    failed = (cache.get("failed") or {}).get(key)
    if failed and (now - datetime.fromisoformat(failed)).total_seconds() < RETRY_HOURS * 3600:
        return False
    last = (cache.get("fetched") or {}).get(key)
    return not last or (now - datetime.fromisoformat(last)).days >= REFRESH_DAYS[key]


def load_cache():
    try:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def update(countries, log, now=None):
    """Met à jour ce qui est dû (FMI, Banque mondiale, BCE, PAM, HCR) et renvoie {iso2: indicateurs + signaux}."""
    now = now or datetime.now(timezone.utc)
    cache = load_cache()
    fetched = cache.setdefault("fetched", {})
    iso3_to_iso2 = {it["iso3"]: it["iso2"] for it in getattr(countries, "items", []) if it.get("iso3")}
    years = [str(now.year - 1), str(now.year), str(now.year + 1)]
    if _due(cache, "imf", now):
        try:
            imf = {}
            for key, code in IMF.items():
                imf[key] = parse_imf(http.get_json(IMF_URL.format(code=code), timeout=60, retries=1), code, iso3_to_iso2, years)
            cache["imf"], cache["imf_src"] = imf, "imf"
            fetched["imf"] = now.isoformat()
            log(f"  Indicateurs : FMI mis à jour ({len(imf.get('growth') or {})} pays)")
        except Exception as exc:
            try:  # repli : Banque mondiale (WDI), données observées ; le FMI sera retenté dans REFRESH_DAYS["imf"] jours
                wdi = _wdi(iso3_to_iso2)
                cache["imf"], cache["imf_src"] = wdi, "wdi"
                fetched["imf"] = now.isoformat()
                log(f"  Indicateurs : FMI indisponible ({type(exc).__name__}), repli Banque mondiale WDI "
                    f"({len(wdi.get('growth') or {})} pays)")
            except Exception as exc2:
                log(f"  Indicateurs : FMI indisponible ({type(exc).__name__}), Banque mondiale WDI aussi "
                    f"({type(exc2).__name__})")
    if _due(cache, "wgi", now):
        try:
            wgi = {}
            for key, code in WGI.items():
                data = http.get_json(WB_URL.format(code=code), params={"format": "json", "source": 3, "mrv": 1, "per_page": 500},
                                     timeout=60, retries=1)
                wgi[key] = parse_wgi(data, iso3_to_iso2)
            cache["wgi"] = wgi
            fetched["wgi"] = now.isoformat()
            log(f"  Indicateurs : Banque mondiale (gouvernance) mise à jour ({len(wgi.get('stability') or {})} pays)")
        except Exception as exc:
            log(f"  Indicateurs : Banque mondiale indisponible ({type(exc).__name__})")
    if _due(cache, "ecb", now):
        try:
            text = http.get(ECB_URL, params={"format": "csvdata", "lastNObservations": 1}, timeout=60, retries=1).text
            ecb = parse_ecb(text)
            if ecb:
                cache["ecb"] = ecb
                fetched["ecb"] = now.isoformat()
                log(f"  Indicateurs : taux souverains BCE mis à jour ({len(ecb)} pays)")
        except Exception as exc:
            log(f"  Indicateurs : BCE indisponible ({type(exc).__name__})")
    if _due(cache, "wfp", now):
        app_id = hapi_app_id()
        if not app_id:
            log(f"  Indicateurs : prix du PAM sautés (ni {HAPI_ENV} ni hapi_app_identifier dans config/early_warning.json)")
        else:
            try:
                wfp = _wfp(app_id, iso3_to_iso2, now, log)
                cache["wfp"] = wfp
                fetched["wfp"] = now.isoformat()
                (cache.get("failed") or {}).pop("wfp", None)
                log(f"  Indicateurs : prix du PAM mis à jour ({len(wfp.get('food') or {})} pays alimentation, "
                    f"{len(wfp.get('fuel') or {})} pays carburant)")
            except Exception as exc:
                cache.setdefault("failed", {})["wfp"] = now.isoformat()
                kept = "valeurs précédentes conservées" if cache.get("wfp") else "aucune valeur en mémoire"
                log(f"  Indicateurs : prix du PAM indisponibles ({type(exc).__name__} : {str(exc)[:160]}) ; {kept}, "
                    f"nouvel essai dans {RETRY_HOURS} h")
    if _due(cache, "unhcr", now):
        app_id = hapi_app_id()
        if not app_id:
            log(f"  Indicateurs : réfugiés du HCR sautés (ni {HAPI_ENV} ni hapi_app_identifier dans config/early_warning.json)")
        else:
            try:
                unhcr = _unhcr(app_id, iso3_to_iso2, now, log)
                cache["unhcr"] = unhcr
                fetched["unhcr"] = now.isoformat()
                log(f"  Indicateurs : réfugiés du HCR mis à jour ({len(unhcr['hosted'])} pays d'accueil, "
                    f"{len(unhcr['origin'])} pays d'origine)")
            except Exception as exc:
                log(f"  Indicateurs : réfugiés du HCR indisponibles ({type(exc).__name__} : {str(exc)[:160]})")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return assemble(cache)


def assemble(cache):
    out = {}
    for key, by_iso in (cache.get("imf") or {}).items():
        for iso, vals in by_iso.items():
            rec = out.setdefault(iso, {})
            rec.setdefault("imf", {})[key] = vals
            rec["imf_src"] = cache.get("imf_src") or "imf"   # "wdi" : repli Banque mondiale, sans projection
    for key, by_iso in (cache.get("wgi") or {}).items():
        for iso, val in by_iso.items():
            out.setdefault(iso, {}).setdefault("wgi", {})[key] = val
    ecb = cache.get("ecb") or {}
    de = (ecb.get("DE") or [None])[0]
    for iso, (v, period) in ecb.items():
        rec = out.setdefault(iso, {})
        rec["yield"] = [v, period]
        if de is not None and iso != "DE":
            rec["spread"] = round((v - de) * 100)
    for basket, by_iso in (cache.get("wfp") or {}).items():
        for iso, val in by_iso.items():
            out.setdefault(iso, {}).setdefault("wfp", {})[basket] = val
    for side, by_iso in (cache.get("unhcr") or {}).items():
        for iso, val in by_iso.items():
            out.setdefault(iso, {}).setdefault("unhcr", {})[side] = val
    for iso, rec in out.items():
        rec["flags"] = [k for k, test in FLAGS.items() if test(rec)]
    return out
