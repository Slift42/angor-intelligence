"""Qualité de l'information : validation par l'analyste (« Vérifié Angor ») et cotation de l'Amirauté.

1. Validation par l'analyste – config/verified.json (exporté depuis la carte en mode analyste : angor.fr/?analyste=1)
   {"events": {"<id de l'incident>": {"status": "verified" | "false" | "corrected",
                                      "severity": 3, "category": "unrest", "title": "…", "place": "…",
                                      "note": "commentaire libre", "date": "2026-09-30"}}}
   - verified  : badge « Vérifié Angor », confiance haute, poids plein dans la note pays ;
   - corrected : mêmes effets, avec les champs corrigés (gravité, catégorie, titre, lieu) ;
   - false     : l'incident est retiré de la carte, des alertes et des calculs.

2. Cotation de l'Amirauté (grille OTAN, de A1 à F6) sur chaque incident :
   fiabilité de la source (lettre) × crédibilité de l'information (chiffre).
   A  totalement fiable     : capteurs et organismes officiels (USGS, GDACS, NASA, OMS, UCDP, services météo, CISA)
   B  habituellement fiable : médias de référence (catalogue config/press_outlets.json, grands flux RSS)
   C  assez fiable          : autre presse
   D  pas toujours fiable   : détection automatique GDELT (codage machine de la presse mondiale)
   E  peu fiable            : réseaux sociaux, canaux Telegram
   F  fiabilité inconnue
   1  confirmée (validée par l'analyste, ou mesure officielle)   2  probablement vraie (≥ 3 sources indépendantes,
                                                                  ou 2 de types différents : officiel + presse)
   3  possiblement vraie (2 sources, ou 1 source bien classée)    4  douteuse (source unique, classement incertain,
                                                                  démenti signalé, ou catastrophe sans mesure officielle)
   5  improbable (infirmée par l'analyste)                        6  invérifiable
Cotation automatique, indicative : l'analyste la corrige via verified.json (champ "admiralty").
"""
import re
from datetime import timedelta

from . import config
from .model import parse_iso

OFFICIAL = {"USGS", "EMSC", "CDC", "GDACS", "NASA EONET", "WHO", "IODA", "Cloudflare Radar", "UCDP", "NWS", "Meteoalarm", "CISA",
            "MEAE", "FCDO", "NOAA NHC", "Smithsonian GVP", "Copernicus EMS", "PTWC", "NTWC", "ECDC", "Auswärtiges Amt", "Vigicrues",
            "Bison Futé", "Préfectures"}
SENSORS = {"USGS", "EMSC", "GDACS", "IODA", "Cloudflare Radar", "NASA EONET", "NWS", "Meteoalarm", "CISA", "NOAA NHC", "PTWC",
           "NTWC", "Vigicrues", "Bison Futé"}  # mesure ou bulletin officiel direct
# v0.61 : réseaux géophysiques nationaux hors d'Europe (Nouvelle-Zélande, Indonésie), mesure directe comme l'USGS
OFFICIAL |= {"GeoNet", "BMKG"}
SENSORS |= {"GeoNet", "BMKG"}
REFERENCE_EXTRA = {
    "Reuters", "AFP", "Associated Press", "AP", "BBC", "BBC World", "The Guardian", "New York Times", "Le Monde",
    "Deutsche Welle", "DW", "France 24", "RFI", "Al Jazeera", "Euronews", "Franceinfo", "Le Figaro", "Financial Times",
    "The Economist", "Les Echos", "Ouest-France", "Le Parisien", "20 Minutes", "Jeune Afrique", "El País",
    "UN News", "International Crisis Group", "Radio Okapi", "Kyiv Independent", "The Hindu", "Dawn", "Japan Times",
}
# v0.53 : avis météo officiels du Brésil (service national, comme Meteoalarm et NWS)
OFFICIAL |= {"INMET"}
SENSORS |= {"INMET"}
# v0.108 : vigilances officielles des services nationaux (registre CAP de l'OMM), comme Meteoalarm, NWS et INMET
OFFICIAL |= {"Vigilances CAP (OMM)"}
SENSORS |= {"Vigilances CAP (OMM)"}
# bulletins maritimes officiels (signalements de navires recoupés par l'agence) : fiabilité A, mais pas des capteurs
OFFICIAL |= {"NGA ASAM"}
# agences de santé publique (v0.51) : messages de veille épidémique d'une autorité sanitaire, comme l'OMS et l'ECDC
OFFICIAL |= {"Taiwan CDC", "PAHO", "Africa CDC"}
# v0.58 : avis de cyclones du Joint Typhoon Warning Center (Pacifique Nord-Ouest, océan Indien, hémisphère Sud)
OFFICIAL |= {"JTWC"}
# v0.203 : bilans chiffrés des sociétés nationales de la Croix-Rouge et du Croissant-Rouge
OFFICIAL |= {"IFRC GO"}
# v0.204 : avis officiels de zone (cendres volcaniques, crues anglaises, protection civile allemande)
OFFICIAL |= {"SIGMET (AWC NOAA)", "Environment Agency", "BBK MoWaS", "JMA (Japon)", "NL-Alert", "Alertswiss (OFPP)"}   # + v0.207
SENSORS |= {"SIGMET (AWC NOAA)", "Environment Agency", "JMA (Japon)"}
SENSORS |= {"JTWC"}
# v0.159 : alertes de sécurité des ambassades des États-Unis (message officiel d'un gouvernement, comme les avis aux
# voyageurs) : fiabilité A, mais un avis, pas une mesure
OFFICIAL |= {"US Embassy"}
# v0.231 : annonces de sécurité d'un ministère, relayées par l'agence d'État (les commentaires politiques sont jetés à la lecture)
OFFICIAL |= {"QNA (agence d'État du Qatar)"}
_REF = None
_LETTER = None
_ADJ = {}   # source → décalage de lettre appris des décisions de l'analyste (+1 = moins fiable)
_AUTO_ADJ = {}   # v0.71 : décalage appris automatiquement (recoupements, démentis) quand l'analyste ne s'est pas prononcé
_WEIGHT = {}     # v0.71 : source → poids dans la note de risque des pays (0,5 à 1,15)
# v0.71 – pondération apprise : fiches de 3 à 60 jours (le recoupement a eu le temps de se faire), 15 fiches au moins
AUTO_DAYS, AUTO_MIN_N = (3, 60), 15
LETTERS = "ABCDEF"  # domaine ou nom du média → lettre de fiabilité (catalogue : 5e champ, sinon « B »)


def _dom(u):
    return re.sub(r"^(www|m|feeds)\.", "", re.sub(r"^https?://", "", u or "").split("/")[0].lower())


def _reference():
    """Noms des médias de référence : catalogue par pays + flux RSS configurés + grandes agences."""
    global _REF, _LETTER
    if _REF is None:
        names = set(REFERENCE_EXTRA)
        _LETTER = {}
        cat = config.load_json("press_outlets.json", {}) or {}
        for rows in (cat.get("countries") or {}).values():
            for row in rows:
                if row:
                    names.add(str(row[0]))
                    letter = row[4] if len(row) > 4 and row[4] in "ABCDEF" else "B"
                    _LETTER[str(row[0]).lower()] = _LETTER[_dom(row[1])] = letter
        for s in (config.load_json("sources.json", {}) or {}).get("sources", []):
            if s.get("type") == "telegram":
                for ch in s.get("channels") or []:
                    if ch.get("reliability") and ch.get("name"):
                        _LETTER["t.me/" + ch["name"].lstrip("@").lower()] = ch["reliability"].upper()
            if s.get("type") == "rss" and s.get("name"):
                names.add(s["name"].split(" – ")[0].split(" (")[0])
                if s.get("reliability"):
                    _LETTER[s["name"].lower()] = _LETTER[_dom(s.get("url"))] = s["reliability"]
        _REF = {n.lower() for n in names if n}
    return _REF


def _src_key(src):
    return (src.get("site") or _dom(src.get("url")) or (src.get("name") or "")).lower()


def _shift(letter, key):
    d = _ADJ[key] if key in _ADJ else _AUTO_ADJ.get(key, 0)
    if not d:
        return letter
    i = min(len(LETTERS) - 1, max(1, LETTERS.index(letter) + d))  # jamais « A » par apprentissage
    return LETTERS[i]


def _letter(src):
    """Lettre de fiabilité d'une source d'incident (domaine d'abord, puis nom), ou None si inconnue ;
    corrigée par l'historique des décisions de l'analyste sur cette source."""
    _reference()
    key = _src_key(src)
    for k in (src.get("site"), _dom(src.get("url")), (src.get("name") or "").lower()):
        if k and k in _LETTER:
            return _shift(_LETTER[k], key)
    if key in _ADJ or key in _AUTO_ADJ:  # hors catalogue mais jugée (analyste ou historique) : lettre de la presse (C)
        return _shift("C", key)
    return None


def learn(store, events, verified):
    """Qualité mesurée de chaque source : part des incidents confirmés ou infirmés par l'analyste.
    À partir de 5 décisions, une source souvent infirmée perd une lettre (deux si ≥ 80 % de fausses alertes),
    une source confirmée à ≥ 90 % sur 8 décisions en gagne une. Renvoie le tableau publié dans « État des sources »."""
    stats = store.setdefault("state", {}).setdefault("source_quality", {})
    for ev in events:
        v = verified.get(ev["id"]) or next((verified[m] for m in ev.get("merged") or [] if m in verified), None)
        if not v or v.get("status") not in ("verified", "corrected", "false"):
            continue
        for src in ev.get("sources") or []:
            key = _src_key(src)
            if not key or key in ("usgs", "gdacs", "nasa eonet", "nws", "who"):
                continue
            st = stats.setdefault(key, {"name": src.get("name") or key, "ok": 0, "false": 0, "ids": []})
            if ev["id"] in st["ids"]:
                continue
            st["ids"] = (st["ids"] + [ev["id"]])[-500:]
            st["false" if v["status"] == "false" else "ok"] += 1
    _ADJ.clear()
    table = []
    for key, st in stats.items():
        n = st["ok"] + st["false"]
        fr = st["false"] / n if n else 0
        adj = 0
        if n >= 5 and fr >= 0.8:
            adj = 2
        elif n >= 5 and fr >= 0.5:
            adj = 1
        elif n >= 8 and st["ok"] / n >= 0.9:
            adj = -1
        if adj:
            _ADJ[key] = adj
        table.append({"source": st["name"], "key": key, "decisions": n, "false_rate": round(fr, 2), "adjust": adj})
    table.sort(key=lambda r: (-r["decisions"], r["source"]))
    return table[:100]


def _status(ev):
    """Sort d'une fiche : « contredite » (démenti, capteurs muets, infirmée), « recoupée » (≥ 2 sources indépendantes
    ou validée par l'analyste) ou « seule »."""
    v = (ev.get("verified") or {}).get("status")
    if v == "false" or ev.get("disputed") or ev.get("unconfirmed"):
        return "contra"
    if v in ("verified", "corrected") or (ev.get("corroboration") or {}).get("independent", 0) >= 2:
        return "corr"
    return "alone"


def weight_for(n, corr, contra):
    """Poids d'une source d'après son historique. Une source souvent contredite pèse moins ; une source souvent
    recoupée et jamais contredite pèse un peu plus. Être seule à rapporter un fait (presse locale) n'est pas une faute."""
    if n < AUTO_MIN_N:
        return 1.0
    cr, rr = contra / n, corr / n
    if cr >= 0.3:
        return 0.5
    if cr >= 0.15:
        return 0.75
    if n >= 20 and rr >= 0.5 and cr < 0.05:
        return 1.15
    return 1.0


def learn_auto(events, now, verified=None):
    """Pondération apprise (v0.71), sans décision de l'analyste : pour chaque source de presse, part de ses fiches
    recoupées par d'autres sources indépendantes et part de ses fiches contredites (démenti, séisme ou cyclone sans
    mesure officielle, infirmée par l'analyste), sur les fiches de 3 à 60 jours. Fixe le poids de chaque source dans la
    note de risque des pays (source_weight) et, à poids 0,5, abaisse sa lettre de fiabilité (sauf avis de l'analyste)."""
    verified = verified or {}
    lo, hi = now - timedelta(days=AUTO_DAYS[1]), now - timedelta(days=AUTO_DAYS[0])
    official = {n.lower() for n in OFFICIAL}
    stats = {}
    for ev in events:
        try:
            d = parse_iso(ev["date"])
        except (KeyError, TypeError, ValueError):
            continue
        if not d or not lo <= d <= hi or ev.get("source") in OFFICIAL or ev.get("source") == "GDELT":
            continue
        v = verified.get(ev.get("id"))
        st = _status({**ev, "verified": v} if v else ev)
        seen = set()
        for src in ev.get("sources") or []:
            key = _src_key(src)
            if not key or key in official or key in seen:
                continue
            seen.add(key)
            row = stats.setdefault(key, {"name": src.get("name") or key, "n": 0, "corr": 0, "contra": 0})
            row["n"] += 1
            if st != "alone":
                row[st] += 1
    _WEIGHT.clear()
    _AUTO_ADJ.clear()
    table = {}
    for key, r in stats.items():
        w = weight_for(r["n"], r["corr"], r["contra"])
        if w != 1.0:
            _WEIGHT[key] = w
        if w <= 0.5:
            _AUTO_ADJ[key] = 1
        elif w > 1.0:
            _AUTO_ADJ[key] = -1
        table[key] = {"source": r["name"], "key": key, "n": r["n"], "corr_rate": round(r["corr"] / r["n"], 2),
                      "contra_rate": round(r["contra"] / r["n"], 2), "weight": w}
    return table


def source_weight(ev):
    """Poids d'une fiche dans la note de risque : celui de sa meilleure source (1 pour les sources officielles et les
    fiches validées par l'analyste)."""
    if ev.get("source") in OFFICIAL or (ev.get("verified") or {}).get("status") in ("verified", "corrected"):
        return 1.0
    ws = [_WEIGHT.get(_src_key(s), 1.0) for s in ev.get("sources") or []]
    return max(ws) if ws else 1.0


def merge_tables(analyst, auto):
    """Tableau publié dans « État des sources » : décisions de l'analyste et historique automatique, source par source."""
    rows = {r["key"]: dict(r) for r in analyst}
    for key, a in auto.items():
        rows.setdefault(key, {"source": a["source"], "key": key, "decisions": 0, "false_rate": 0, "adjust": 0})
        rows[key].update({k: a[k] for k in ("n", "corr_rate", "contra_rate", "weight")})
    out = list(rows.values())
    out.sort(key=lambda r: (not (r.get("adjust") or r.get("weight", 1) != 1), -r.get("decisions", 0), -r.get("n", 0), r["source"]))
    return out[:100]


def _is_reference(name):
    n = (name or "").lower()
    if not n:
        return False
    ref = _reference()
    return n in ref or n.split(" – ")[0].split(" (")[0] in ref or any(n.startswith(r + " ") for r in ref if len(r) > 3)


def reliability(ev):
    src = ev.get("source") or ""
    if src in OFFICIAL or src.startswith("UCDP"):
        return "A"
    tags = ev.get("tags") or []
    if src == "GDELT" or "gdelt" in ev.get("id", "")[:6]:
        return "D"
    names = [s.get("name", "") for s in ev.get("sources") or []]
    letters = [x for x in (_letter(s) for s in ev.get("sources") or []) if x]
    if letters:  # fiabilité notée dans le catalogue (ex. médias d'État « D ») : la meilleure source l'emporte
        return min(letters)
    if "social" in tags and not any(_is_reference(n) for n in names):
        return "E"
    if any(_is_reference(n) for n in names) or _is_reference(src):
        return "B"
    if names or src:
        return "C"
    return "F"


def credibility(ev, rel):
    v = ev.get("verified") or {}
    if v.get("status") == "false":
        return 5
    if v.get("status") in ("verified", "corrected"):
        return 1
    if ev.get("disputed"):          # démenti signalé (veille/corroborate.py) : douteuse tant que l'analyste n'a pas tranché
        return 4
    if rel == "A" and (ev.get("source") in SENSORS or "auto-detected" not in (ev.get("tags") or [])):
        return 1
    if ev.get("unconfirmed") == "capteurs":   # séisme, cyclone, éruption sans mesure officielle correspondante
        return 4
    corr = ev.get("corroboration")
    if corr:   # v0.25 : sources réellement indépendantes (domaine, groupe de presse, reprise d'agence)
        n = corr["independent"]
        diverse = len(set(corr.get("kinds") or []) - {"détection automatique", "réseaux sociaux"}) >= 2
    else:
        n = len({(s.get("name") if s.get("name") != "Press (via GDELT)" else s.get("url", "")[:40])
                 for s in ev.get("sources") or []})
        diverse = False
    conf = ev.get("confidence", "medium")
    if (n >= 3 and conf != "low") or (n >= 2 and diverse):
        return 2
    if n >= 2 or conf == "high":
        return 3
    if conf == "low":
        return 4
    return 3 if rel in "AB" else 4


def rate(ev):
    rel = reliability(ev)
    return f"{rel}{credibility(ev, rel)}"


def load_verified():
    data = config.load_json("verified.json", {}) or {}
    return {k: v for k, v in (data.get("events") or {}).items() if isinstance(v, dict) and v.get("status")}


def filter_and_rate(events, verified=None):
    """Applique les décisions de l'analyste et la cotation ; renvoie la liste sans les incidents infirmés."""
    verified = load_verified() if verified is None else verified
    kept = []
    for ev in events:
        ev = dict(ev)  # copie : la mémoire du robot garde la version d'origine
        v = verified.get(ev["id"]) or next((verified[m] for m in ev.get("merged") or [] if m in verified), None)
        if v and v["status"] == "false":
            continue
        if v:
            for k in ("severity", "category", "title", "place"):
                if v.get(k) not in (None, ""):
                    ev[k] = int(v[k]) if k == "severity" else v[k]
            ev["verified"] = {"status": v["status"], "note": v.get("note", ""), "date": v.get("date", "")}
            ev["confidence"] = "high"
            ev["tags"] = [t for t in ev.get("tags") or [] if t not in ("unverified", "auto-detected")] + ["verified"]
        ev["admiralty"] = (v or {}).get("admiralty") or rate(ev)
        w = source_weight(ev)
        if w != 1.0:
            ev["source_weight"] = w
        kept.append(ev)
    return kept
