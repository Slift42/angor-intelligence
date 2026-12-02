"""Apprentissage des chaînes de risque (v0.35) : chaque prévision est confrontée aux incidents réellement constatés, et
les seuils de chaque chaîne s'ajustent d'eux-mêmes, dans des bornes, au vu des résultats. Même principe que l'outil
d'anticipation de l'International Crisis Group : on ne croit une prévision que si elle se vérifie.

1. **Registre** (data/foresight_ledger.json) : à chaque collecte, chaque point d'une chaîne au moins « à surveiller »
   devient une prévision {chaîne, point, fenêtre, niveau, score}. Les collectes successives prolongent la même
   prévision tant que les fenêtres se touchent (pas de doublons toutes les 30 minutes).
2. **Vérification**, une fois la fenêtre close (+ `marge_h`) : un incident **constaté** (pas une vigilance ni une
   prévision : Meteoalarm, Vigicrues, NWS, vigilances CAP sont exclus) de la bonne famille, à moins de `rayon_km` du
   point, entre le début de la fenêtre moins 6 h et sa fin plus `marge_h`, confirme la prévision (« confirmée ») ; sinon
   elle est « non confirmée ». La famille est donnée par le bloc `verification` de la chaîne : `categories` (catégories
   Angor) et/ou `mots` (dans le titre).
3. **Incidents manqués** : un incident de la famille d'une chaîne, près d'un de ses points, que la chaîne n'avait pas
   vu venir (aucune prévision « à surveiller » ou plus ne couvrait ce lieu et ce moment).
4. **Fiabilité** sur 60 jours, par chaîne : précision (part des pré-alertes confirmées), détection (part des incidents
   vus venir), score de Brier (le score de la chaîne lu comme une probabilité).
5. **Ajustement** (data/foresight_learning.json), au plus une fois par semaine et par chaîne, à partir de 8 pré-alertes
   vérifiées : précision < 30 % → seuils relevés de 0,05 (moins de fausses alertes) ; précision > 70 % mais détection
   < 50 % avec au moins 3 incidents manqués → seuils abaissés de 0,05. Bornes : pré-alerte entre 0,35 et 0,75. Chaque
   ajustement est daté et motivé ; une chaîne à précision ≥ 60 % est marquée « validée par les faits ».

Limites assumées : un incident non relayé par nos sources compte comme une fausse alerte ; la couverture de la presse
varie selon les pays. Les ajustements restent donc prudents, bornés et lisibles (page « Risques à venir », journal).
"""
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from . import cap_monde

DEFAULT_THR = {"surveiller": 0.25, "prealerte": 0.5, "alerte": 0.8}
WARNINGS = re.compile(r"meteoalarm|vigicrues|\bnws\b|national weather service|vigilance|cap\b|swic", re.I)
KEEP_DAYS = 60
MIN_N = 8
STEP = 0.05
BOUNDS = {"surveiller": (0.2, 0.45), "prealerte": (0.35, 0.75), "alerte": (0.65, 0.95)}
MISS_LOOKBACK_D = 10


def _norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _ts(s):
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()
    except ValueError:
        return None


def _load(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _save(path, doc):
    Path(path).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


# ------------------------------------------------------------------ 1. registre
def record(ledger, results, now):
    """Ajoute ou prolonge les prévisions des résultats (points au moins « à surveiller »)."""
    preds = ledger.setdefault("predictions", [])
    open_by = {}
    for p in preds:
        if p.get("issue") is None:
            open_by.setdefault((p["chain"], p["point"]), []).append(p)
    nows, added = now.timestamp(), 0
    for r in results or []:
        for pt in r.get("points") or []:
            if pt.get("level") in (None, "calme"):
                continue
            pic = _ts(pt.get("pic")) or nows
            t0 = _ts(pt.get("debut")) or pic - 12 * 3600
            t1 = _ts(pt.get("fin")) or pic + 12 * 3600
            same = next((p for p in open_by.get((r["code"], pt["id"]), [])
                         if t0 <= p["fin"] + 12 * 3600 and t1 >= p["debut"] - 12 * 3600), None)
            if same:
                same["debut"], same["fin"] = min(same["debut"], t0), max(same["fin"], t1)
                if (pt.get("score") or 0) > same["score"]:
                    same["score"], same["level"] = pt.get("score") or 0, pt.get("level")
                continue
            p = {"chain": r["code"], "zone": r.get("zone") or "FR", "point": pt["id"], "nom": pt.get("nom"),
                 "lat": pt.get("lat"), "lon": pt.get("lon"), "debut": t0, "fin": t1, "score": pt.get("score") or 0,
                 "level": pt.get("level"), "created": nows, "issue": None}
            preds.append(p)
            open_by.setdefault((r["code"], pt["id"]), []).append(p)
            added += 1
    return added


# ------------------------------------------------------------------ 2. incidents
def observed(events):
    """Incidents constatés (les vigilances et prévisions ne valent pas preuve), avec position et date."""
    out = []
    for e in events or []:
        names = " ".join([str(e.get("source") or "")] + [str(s.get("name") or "") for s in e.get("sources") or []])
        if WARNINGS.search(names):
            continue
        t = _ts(e.get("date"))
        try:
            la, lo = float(e["lat"]), float(e["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if t is None or e.get("precision") == "country":
            continue
        out.append({"id": e.get("id"), "cat": e.get("category"), "t": t, "lat": la, "lon": lo,
                    "txt": _norm(f"{e.get('title') or ''} {e.get('summary') or ''}"), "title": (e.get("title") or "")[:140],
                    "source": e.get("source")})
    return out


def _matches(inc, spec):
    """L'incident est-il de la famille de la chaîne ? `exclure_sources` : sources qui alimentent déjà la prévision
    (GDACS pour les cyclones), dont les fiches ne peuvent pas la confirmer (raisonnement circulaire)."""
    if inc.get("source") in set(spec.get("exclure_sources") or []):
        return False
    cats, words = set(spec.get("categories") or []), [_norm(w) for w in spec.get("mots") or []]
    return (inc["cat"] in cats) or any(w and re.search(rf"\b{re.escape(w)}(s|e|es|ee|ees|x|d|ed|ing)?\b", inc["txt"]) for w in words)


def _spec(chain):
    return {**{"rayon_km": 75, "marge_h": 24}, **(chain.get("verification") or {})}


# ------------------------------------------------------------------ 3. vérification
def verify(ledger, chains_by_code, incidents, now):
    """Clôt les prévisions dont la fenêtre est passée ; renvoie le nombre de prévisions vérifiées."""
    nows, n = now.timestamp(), 0
    for p in ledger.get("predictions") or []:
        ch = chains_by_code.get(p["chain"])
        if p.get("issue") is not None or not ch or not ch.get("verification"):
            continue
        sp = _spec(ch)
        if nows < p["fin"] + sp["marge_h"] * 3600:
            continue
        t0, t1 = p["debut"] - 6 * 3600, p["fin"] + sp["marge_h"] * 3600
        hits = [i for i in incidents if t0 <= i["t"] <= t1 and _matches(i, sp)
                and p.get("lat") is not None and cap_monde._km(p["lat"], p["lon"], i["lat"], i["lon"]) <= sp["rayon_km"]]
        p["issue"] = "confirmee" if hits else "non_confirmee"
        p["preuves"] = [{"titre": i["title"], "source": i["source"], "id": i["id"]} for i in hits[:3]]
        p["verifie"] = nows
        n += 1
    return n


def misses(ledger, chains_by_code, points_by_chain, incidents, now):
    """Incidents des 10 derniers jours (hors dernières 24 h) qu'aucune prévision de la chaîne ne couvrait."""
    nows = now.timestamp()
    seen = ledger.setdefault("manques", [])
    known = {(m["chain"], m["incident"]) for m in seen}
    preds = ledger.get("predictions") or []
    n = 0
    for code, ch in chains_by_code.items():
        if not ch.get("verification"):
            continue
        sp = _spec(ch)
        pts = points_by_chain.get(code) or []
        cover = [p for p in preds if p["chain"] == code]
        for i in incidents:
            if not (nows - MISS_LOOKBACK_D * 86400 <= i["t"] <= nows - 86400) or (code, i["id"]) in known or not _matches(i, sp):
                continue
            dlat = sp["rayon_km"] / 111
            near = [q for q in pts if abs(q["lat"] - i["lat"]) <= dlat
                    and cap_monde._km(q["lat"], q["lon"], i["lat"], i["lon"]) <= sp["rayon_km"]]
            if not near:
                continue
            ids = {q["id"] for q in near}
            if any(p["point"] in ids and p["debut"] - 6 * 3600 <= i["t"] <= p["fin"] + sp["marge_h"] * 3600 for p in cover):
                continue
            seen.append({"chain": code, "incident": i["id"], "titre": i["title"], "t": i["t"], "point": near[0]["id"],
                         "nom": near[0].get("nom")})
            known.add((code, i["id"]))
            n += 1
    return n


# ------------------------------------------------------------------ 4. fiabilité et 5. ajustement
def reliability(ledger, now):
    """{code: {verifiees, confirmees, precision, manques, detection, brier, validee}} sur 60 jours."""
    since = now.timestamp() - KEEP_DAYS * 86400
    out = {}
    for p in ledger.get("predictions") or []:
        if p.get("issue") is None or p["fin"] < since:
            continue
        s = out.setdefault(p["chain"], {"verifiees": 0, "confirmees": 0, "pre": 0, "pre_ok": 0, "brier_sum": 0.0,
                                         "manques": 0})
        ok = p["issue"] == "confirmee"
        s["verifiees"] += 1
        s["confirmees"] += ok
        s["brier_sum"] += (min(1.0, p["score"]) - (1.0 if ok else 0.0)) ** 2
        if p["level"] in ("prealerte", "alerte"):
            s["pre"] += 1
            s["pre_ok"] += ok
    for m in ledger.get("manques") or []:
        if m["t"] >= since:
            out.setdefault(m["chain"], {"verifiees": 0, "confirmees": 0, "pre": 0, "pre_ok": 0, "brier_sum": 0.0,
                                        "manques": 0})["manques"] += 1
    for s in out.values():
        s["precision"] = round(s["pre_ok"] / s["pre"], 2) if s["pre"] else None
        s["detection"] = round(s["pre_ok"] / (s["pre_ok"] + s["manques"]), 2) if (s["pre_ok"] + s["manques"]) else None
        s["brier"] = round(s.pop("brier_sum") / s["verifiees"], 3) if s["verifiees"] else None
        s["validee"] = bool(s["pre"] >= MIN_N and (s["precision"] or 0) >= 0.6)
    return out


def adjust(learning, stats, now):
    """Ajuste les seuils des chaînes ; renvoie la liste des ajustements faits (texte)."""
    done = []
    for code, s in stats.items():
        L = learning.setdefault(code, {"niveaux": dict(DEFAULT_THR), "historique": []})
        last = _ts(L.get("ajuste_le"))
        if last and now.timestamp() - last < 7 * 86400:
            continue
        if s["pre"] < MIN_N or s["precision"] is None:
            continue
        sign, why = 0, ""
        if s["precision"] < 0.3:
            sign, why = 1, f"précision {round(s['precision'] * 100)} % sur {s['pre']} pré-alertes : trop de fausses alertes"
        elif s["precision"] > 0.7 and (s["detection"] or 1) < 0.5 and s["manques"] >= 3:
            sign, why = -1, f"précision {round(s['precision'] * 100)} % mais {s['manques']} incidents manqués : trop prudente"
        if not sign:
            continue
        old = dict(L["niveaux"])
        new = {k: round(min(BOUNDS[k][1], max(BOUNDS[k][0], v + sign * STEP)), 2) for k, v in old.items()}
        if new == old:
            continue
        L["niveaux"], L["ajuste_le"] = new, now.isoformat()
        L["historique"] = (L.get("historique") or [])[-19:] + [{"date": now.date().isoformat(), "de": old, "a": new, "raison": why}]
        done.append(f"{code} : pré-alerte {old['prealerte']} → {new['prealerte']} ({why})")
    return done


def apply(learning):
    """Fonction à passer aux étapes d'évaluation : injecte les seuils appris dans les chaînes (copie)."""
    def inject(chs):
        out = []
        for c in chs:
            L = (learning or {}).get(c.get("code"))
            out.append({**c, "niveaux": {**DEFAULT_THR, **(c.get("niveaux") or {}), **L["niveaux"]}} if L and L.get("niveaux") else c)
        return out
    return inject


def annotate(results, stats, learning):
    """Ajoute à chaque résultat sa fiabilité mesurée et ses seuils appris (affichés par la page)."""
    for r in results or []:
        s = stats.get(r["code"])
        if s:
            r["fiabilite"] = {k: s[k] for k in ("verifiees", "confirmees", "pre", "pre_ok", "precision", "manques",
                                                 "detection", "brier", "validee")}
        L = (learning or {}).get(r["code"]) or {}
        if L.get("historique"):
            r["apprentissage"] = {"niveaux": L["niveaux"], "dernier": L["historique"][-1]}


def run(results, chains_list, points_by_chain, events, now, log, data_dir):
    """Étape complète (jamais d'exception) : registre, vérification, manques, fiabilité, ajustement."""
    try:
        data_dir = Path(data_dir)
        lp, gp = data_dir / "foresight_ledger.json", data_dir / "foresight_learning.json"
        ledger, learning = _load(lp, {}), _load(gp, {})
        by_code = {c["code"]: c for c in chains_list}
        added = record(ledger, results, now)
        inc = observed(events)
        n_ver = verify(ledger, by_code, inc, now)
        n_miss = misses(ledger, by_code, points_by_chain, inc, now)
        keep = now.timestamp() - (KEEP_DAYS + 10) * 86400
        ledger["predictions"] = [p for p in ledger.get("predictions") or [] if p["fin"] >= keep][-20000:]
        ledger["manques"] = [m for m in ledger.get("manques") or [] if m["t"] >= keep][-5000:]
        stats = reliability(ledger, now)
        changes = adjust(learning, stats, now)
        _save(lp, ledger)
        _save(gp, learning)
        annotate(results, stats, learning)
        ok = sum(s["pre_ok"] for s in stats.values())
        pre = sum(s["pre"] for s in stats.values())
        log(f"  Apprentissage : {added} prévision(s) nouvelle(s), {n_ver} vérifiée(s), {n_miss} incident(s) manqué(s) ; "
            f"sur 60 jours {ok}/{pre} pré-alertes confirmées par les faits"
            + (" ; ajustements : " + " ; ".join(changes) if changes else ""))
        return stats, changes
    except Exception as exc:  # ne fait jamais échouer la collecte
        log(f"  Apprentissage : sauté ({type(exc).__name__}: {exc})")
        return {}, []


def learned(data_dir):
    return _load(Path(data_dir) / "foresight_learning.json", {})

