"""Le temps annoncé est-il venu ? Prévisions météo des chaînes confrontées aux relevés des aéroports (v0.227).

Jusqu'ici, une prévision n'était jugée que sur ses conséquences rapportées par la presse. Or la presse ne raconte presque jamais le
verglas ou le brouillard : impossible de savoir si la chaîne annonçait un temps qui ne vient pas, ou un temps qui vient sans dégât.
Les relevés METAR (observations d'aérodrome, toutes les 30 à 60 min) répondent à la première question.

Source : Aviation Weather Center de la NOAA, https://aviationweather.gov/data/api/ (`/api/data/metar`), domaine public, sans clé.
Station : la plus proche du point à RAYON_KM au plus, découverte par zone et gardée dans le registre (`stations`).

Chaque prévision reçoit `obs`, un résumé tenu à jour à chaque passage (heures relevées, températures, rafales, visibilité, gel…),
puis, sa fenêtre passée, `meteo` :
  constatee  le phénomène annoncé a été relevé à la station ;
  absente    il ne l'a pas été, alors qu'au moins 60 % des heures ont un relevé.
Sans station ou sans assez de relevés : rien. Le verdict des faits (`issue`) ne change que dans un cas : aucun incident, temps jamais
venu → « non confirmée » (motif meteo_absente), même dans un pays que notre presse couvre mal. L'inverse n'est pas vrai : un verglas
constaté sans accident connu reste « non vérifiable » ou « non confirmé ».
Non jugés ici : crues et feux (un METAR ne donne ni cumul de pluie fiable, ni état de la végétation).
"""
import math
import re
import time

from . import cap_monde, http

URL = "https://aviationweather.gov/api/data/metar"
RAYON_KM = 40
MARGE = 3 * 3600          # une averse de neige peut arriver un peu avant ou après l'heure annoncée
COUVERTURE = 0.6
RETOUR_JOURS = 6          # les prévisions closes depuis moins de 6 jours sont jugées aussi
MAX_LIGNES = 380          # une réponse de l'API est limitée à 400 relevés
REQUETES = 14             # par passage
BUDGET_S = 40
KT = 1.852
FRANCE = (41.0, -5.5, 51.4, 9.9)
GEL_RE = re.compile(r"FZ(?:RA|DZ)|SN|SG|PL")
PLUIE_RE = re.compile(r"RA|DZ|SN")


def _gel(o):
    return bool(o.get("gel"))


def _vent(o, kmh):
    return (o.get("raf") or 0) >= kmh


# ce que la station doit avoir relevé pour que le phénomène de la chaîne soit constaté ; un peu sous le seuil de la chaîne,
# car la station est à quelques kilomètres du point
CRITERES = {
    "VERGLAS_AUTO": _gel,
    "VERGLAS_NEIGE_MONDE": _gel,
    "TEMPETE_HAB": lambda o: _vent(o, 65),
    "TEMPETE_MONDE": lambda o: _vent(o, 65),
    "AEROPORT_TRAV": lambda o: (o.get("vis") or 99999) <= 600 or _vent(o, 65),
    "AEROPORT_MONDE": lambda o: (o.get("vis") or 99999) <= 600 or _vent(o, 60) or _gel(o) or bool(o.get("orage")),
    "CANICULE_SANTE": lambda o: o.get("tmax") is not None and o["tmax"] >= 31,
    "CHALEUR_MONDE": lambda o: o.get("tmax") is not None and o["tmax"] >= 32,
    "FROID_MONDE": lambda o: o.get("tmin") is not None and o["tmin"] <= 0,
}


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def ajouter(o, r):
    """Ajoute un relevé au résumé `o` ; les relevés arrivent du plus ancien au plus récent."""
    t = r["t"]
    if t <= o.get("t", 0):
        return
    if t // 3600 != o.get("t", 0) // 3600:
        o["h"] = o.get("h", 0) + 1
    o["t"] = t
    temp, wx = r.get("temp"), r.get("wx") or ""
    if temp is not None:
        o["tmin"], o["tmax"] = min(o.get("tmin", temp), temp), max(o.get("tmax", temp), temp)
    if r.get("raf") is not None:
        o["raf"] = max(o.get("raf", 0), r["raf"])
    if r.get("vis") is not None:
        o["vis"] = min(o.get("vis", 99999), r["vis"])
    if "TS" in wx:
        o["orage"] = True
    if PLUIE_RE.search(wx):
        o["pluie"] = t
    if GEL_RE.search(wx) or (temp is not None and temp <= 0 and t - o.get("pluie", -1e12) <= 12 * 3600):
        o["gel"] = True


def lire(row):
    """Relevé normalisé depuis le JSON de l'API, ou None."""
    from .aviation import _visib_m
    t = _num(row.get("obsTime"))
    if not t or not row.get("icaoId"):
        return None
    vents = [x for x in (_num(row.get("wspd")), _num(row.get("wgst"))) if x is not None]
    return {"id": row["icaoId"], "t": int(t), "temp": _num(row.get("temp")), "wx": str(row.get("wxString") or ""),
            "raf": round(max(vents) * KT) if vents else None, "vis": _visib_m(row.get("visib")),
            "lat": _num(row.get("lat")), "lon": _num(row.get("lon"))}


def _get(params):
    data = http.get_json(URL, params={**params, "format": "json"}, retries=0, timeout=20)
    return [r for r in map(lire, data if isinstance(data, list) else []) if r]


def _apprendre(stations, rows):
    for r in rows:
        if r["lat"] is not None and r["lon"] is not None:
            stations[r["id"]] = [round(r["lat"], 3), round(r["lon"], 3)]


def proche(lat, lon, stations):
    best = None
    for code, (la, lo) in stations.items():
        if abs(la - lat) <= RAYON_KM / 111:
            d = cap_monde._km(lat, lon, la, lo)
            if d <= RAYON_KM and (best is None or d < best[0]):
                best = (d, code)
    return best[1] if best else None


def _a_suivre(ledger, now):
    nows = now.timestamp()
    return [p for p in ledger.get("predictions") or [] if p["chain"] in CRITERES and p.get("lat") is not None and not p.get("meteo")
            and p["debut"] - MARGE <= nows and p["fin"] >= nows - RETOUR_JOURS * 86400
            and p.get("obs", {}).get("t", 0) < p["fin"] + MARGE - 1800]


def update(ledger, now, log=print):
    """Complète `obs` des prévisions en cours ou closes depuis peu. Jamais d'exception ; le reste au passage suivant."""
    try:
        return _update(ledger, now, log)
    except Exception as exc:
        log(f"  Météo constatée : sautée ({type(exc).__name__}: {exc})")
        return 0


def _update(ledger, now, log):
    nows, fin, reste = now.timestamp(), time.monotonic() + BUDGET_S, REQUETES
    suivi = _a_suivre(ledger, now)
    if not suivi:
        return 0
    stations, vides = ledger.setdefault("stations", {}), ledger.setdefault("sans_station", {})
    for k in [k for k, t in vides.items() if t < nows - 30 * 86400]:
        del vides[k]
    echecs = 0
    # 1. stations : la France d'un coup, puis autour des points qui n'en ont pas
    zones = []
    if ledger.get("stations_fr", 0) < nows - 30 * 86400 and any(FRANCE[0] <= p["lat"] <= FRANCE[2] and FRANCE[1] <= p["lon"] <= FRANCE[3] for p in suivi):
        zones.append((None, FRANCE))
    points = {p["point"]: p for p in suivi if p["point"] not in vides}
    for pid, p in points.items():
        if not proche(p["lat"], p["lon"], stations):
            dlon = 0.4 / max(0.2, math.cos(math.radians(p["lat"])))
            zones.append((pid, (p["lat"] - 0.36, p["lon"] - dlon, p["lat"] + 0.36, p["lon"] + dlon)))
    for pid, z in zones:
        if reste <= REQUETES // 2 or time.monotonic() > fin:
            break
        if pid and proche(points[pid]["lat"], points[pid]["lon"], stations):   # trouvée entre-temps (France)
            continue
        reste -= 1
        try:
            _apprendre(stations, _get({"bbox": ",".join(f"{x:.2f}" for x in z)}))
        except Exception:
            echecs += 1
            continue
        if pid is None:
            ledger["stations_fr"] = nows
        elif not proche(points[pid]["lat"], points[pid]["lon"], stations):
            vides[pid] = nows
    # 2. relevés manquants, station par station, regroupés par profondeur
    besoin, par_station = {}, {}
    for p in suivi:
        s = proche(p["lat"], p["lon"], stations)
        if not s:
            continue
        p.setdefault("obs", {})["id"] = s
        depuis = max(p["debut"] - MARGE, p["obs"].get("t", 0))
        heures = max(1, math.ceil((nows - depuis) / 3600))
        besoin[s] = max(besoin.get(s, 0), heures)
        par_station.setdefault(s, []).append(p)
    file = sorted(besoin.items(), key=lambda kv: kv[1])
    n = 0
    while file and reste > 0 and time.monotonic() < fin:
        lot = [file.pop(0)]
        while file and (len(lot) + 1) * (2 * file[0][1] + 2) <= MAX_LIGNES and len(lot) < 60:
            lot.append(file.pop(0))
        reste -= 1
        try:
            rows = _get({"ids": ",".join(s for s, _ in lot), "hours": lot[-1][1]})
        except Exception:
            echecs += 1
            continue
        for r in sorted(rows, key=lambda r: r["t"]):
            for p in par_station.get(r["id"], ()):
                if p["debut"] - MARGE <= r["t"] <= p["fin"] + MARGE:
                    ajouter(p["obs"], r)
                    n += 1
    log(f"  Météo constatée : {len(suivi)} prévision(s) suivie(s), {n} relevé(s) ajouté(s), {len(stations)} station(s) connue(s)"
        + (f", {echecs} requête(s) sans réponse" if echecs else "") + (f", {len(file)} station(s) au prochain passage" if file else ""))
    return n


def juger(ledger, now):
    """Pose `meteo` sur les prévisions closes ; une prévision sans incident dont le temps n'est jamais venu est une fausse alerte."""
    nows, n = now.timestamp(), 0
    for p in ledger.get("predictions") or []:
        o, crit = p.get("obs"), CRITERES.get(p["chain"])
        if not o or not crit or nows < p["fin"] + MARGE:
            continue
        if not p.get("meteo"):
            if crit(o):
                p["meteo"] = "constatee"
            elif o.get("h", 0) >= COUVERTURE * max(1, (p["fin"] - p["debut"] + 2 * MARGE) / 3600):
                p["meteo"] = "absente"
            else:
                continue
            n += 1
        if p["meteo"] == "absente" and p.get("issue") == "non_verifiable" and not p.get("humain"):
            p["issue"], p["motif"] = "non_confirmee", "meteo_absente"
    return n
