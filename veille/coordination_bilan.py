"""Bilan des anticipations, étape 2 (v0.70) : ce que nous avions annoncé aux plateaux → ce qui est arrivé → l'impact mesuré.

Le robot de collecte relit, après chaque collecte, les signaux d'anticipation (source « Anticipation · CODE », nature
« prévision », créés par le robot ou à la main depuis l'onglet Anticipation) des 30 derniers jours. Une fois la période
annoncée close (+ WAIT_H, le temps que les KPI soient importés), il écrit dans le signal (evidence.outcome) :

1. **Les faits** : l'événement annoncé a-t-il eu lieu ?
   - faisceau « composé » (chaîne de risque) : verdict du registre des chaînes (data/foresight_ledger.json, écrit par
     veille/foresight_verif.py juste avant), pour la même chaîne et une fenêtre qui se recoupe, avec ses preuves ;
   - autre faisceau : incident **constaté** (pas une vigilance) d'une des catégories de ses indicateurs « événement »,
     dans la zone annoncée (300 km ou le pays), de gravité ≥ 2, après l'envoi et jusqu'à 24 h après la fin de la période.
     Ailleurs dans le même pays : « ailleurs », compté comme non confirmé (v0.192).
2. **L'impact mesuré**, plateau par plateau, sur les KPI importés (ops_kpi_points) : pic d'appels reçus pendant la
   période comparé au pic des mêmes heures 1, 2 et 3 semaines plus tôt (médiane) ; pour un faisceau « capacité »,
   creux de la capacité (à défaut, des appels traités) comparé de la même façon. Verdict : « confirmé » si la hausse
   mesurée atteint la moitié de la hausse annoncée et au moins 10 % ; « faible » dès 5 % ; sinon « non ».
3. **L'avance** : heures entre la création du signal et le pic mesuré (négative si le signal est venu trop tard).

Les retours des plateaux (boutons de l'e-mail, ops_signal_feedback) sont lus par la page, onglet « Bilan », qui
rapproche les trois : annoncé → arrivé (avec preuves) → impact mesuré → retour du plateau ; taux de réussite et avance
par faisceau et par plateau.

Rien de personnel : faits publics, chiffres agrégés par plateau. Ne fait jamais échouer la collecte.
"""
import json
import statistics
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

from . import foresight_verif as fv
from .geo import haversine_km

LEDGER = Path(__file__).resolve().parents[1] / "data" / "foresight_ledger.json"
WAIT_H = 6            # après la fin de la période : KPI importés en différé
GIVE_UP_D = 7         # sans KPI ni verdict des faits 7 jours après la fin : bilan écrit tel quel
LOOKBACK_D = 30
REF_WEEKS = (1, 2, 3)
MAX_PER_RUN = 10      # quatre lectures de KPI par signal : on étale sur plusieurs collectes
CONFIRM_MIN, WEAK_MIN = 10, 5
ZONE_KM = 300         # même rayon que le moteur (docs/coordination-anticipation.js)
OUTCOME_VERSION = 1


def _iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dt(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def is_anticipation(sig):
    ev = sig.get("evidence") or {}
    return str(sig.get("source") or "").startswith("Anticipation · ") and isinstance(ev, dict) and ev.get("pattern")


def window(sig, pattern=None):
    """Période annoncée (début, fin) : expected_at (sinon création) → evidence.until, sinon + horizon du faisceau."""
    ev = sig.get("evidence") or {}
    t0 = _dt(sig.get("expected_at")) or _dt(sig.get("created_at"))
    t1 = _dt(ev.get("until"))
    if t0 is None:
        return None, None
    if t1 is None or t1 <= t0:
        hours = ev.get("window_h") or (pattern or {}).get("window_h") or 48
        t1 = t0 + timedelta(hours=float(hours))
    return t0, t1


# ------------------------------------------------------------------ impact mesuré (KPI)
def _metric(effect, rows):
    if effect != "capacite":
        return "incoming"
    return "capacity" if any(r.get("capacity") is not None for r in rows) else "handled"


def _extreme(rows, key, low, a, b):
    pts = [(r[key], _dt(r["at"])) for r in rows if r.get(key) is not None and _dt(r.get("at")) and a <= _dt(r["at"]) <= b]
    if not pts:
        return None
    return (min if low else max)(pts, key=lambda x: (x[0], -x[1].timestamp() if not low else x[1].timestamp()))


def desk_outcome(effect, predicted, rows, t0, t1, created):
    """Mesure sur un plateau ; rows = points KPI de ce plateau couvrant la période et les 3 semaines précédentes."""
    key, low = _metric(effect, rows), effect == "capacite"
    a, b = t0 - timedelta(hours=6), t1
    cur = _extreme(rows, key, low, a, b)
    refs = [x[0] for w in REF_WEEKS if (x := _extreme(rows, key, low, a - timedelta(weeks=w), b - timedelta(weeks=w)))]
    if cur is None or not refs:
        return None
    ref = statistics.median(refs)
    if ref <= 0:
        return None
    observed = round((1 - cur[0] / ref) * 100) if low else round((cur[0] / ref - 1) * 100)
    pred = abs(float(predicted or 0))
    verdict = "confirme" if observed >= max(CONFIRM_MIN, pred / 2) else "faible" if observed >= WEAK_MIN else "non"
    lead = round((cur[1] - created).total_seconds() / 3600, 1) if created else None
    return {"metric": key, "predicted": round(pred), "observed": observed, "value": cur[0], "ref": round(ref, 1),
            "at": _iso(cur[1]), "lead_h": lead, "verdict": verdict}


# ------------------------------------------------------------------ faits
def _overlap(p, t0, t1, pad_h=12):
    return p["debut"] <= t1.timestamp() + pad_h * 3600 and p["fin"] >= t0.timestamp() - pad_h * 3600


def facts_from_ledger(chain_code, ledger, t0, t1):
    preds = [p for p in (ledger or {}).get("predictions") or [] if p.get("chain") == chain_code and _overlap(p, t0, t1)]
    if not preds:
        return {"status": "inconnu", "proofs": [], "via": "chaine"}
    issues = [p.get("issue") for p in preds]
    if None in issues and "confirmee" not in issues:
        return None   # vérification des chaînes pas encore faite : on attend
    status = "confirme" if "confirmee" in issues else "non" if "non_confirmee" in issues else "inverifiable"
    proofs = [x for p in preds if p.get("issue") == "confirmee" for x in p.get("preuves") or []][:3]
    places = sorted({p.get("nom") for p in preds if p.get("issue") == "confirmee" and p.get("nom")})[:5]
    return {"status": status, "proofs": [{"title": x.get("titre"), "source": x.get("source"), "id": x.get("id")} for x in proofs],
            "places": places, "via": "chaine"}


def _where(inc, ev):
    """« ici » (à moins de 300 km de la zone annoncée, ou dans le pays si la zone est un pays), « ailleurs » (même pays) ou None."""
    zones = [z for z in ev.get("zones") or [] if isinstance(z, dict)]
    countries = {c for z in zones for c in (z.get("countries") or [z.get("country")]) if c} | set(ev.get("countries") or [])
    if not countries and not zones:
        return "ici"          # ancien signal, sans zone
    for z in zones:
        if z.get("lat") is not None and not inc.get("pays_seul"):
            if haversine_km(z["lat"], z["lon"], inc["lat"], inc["lon"]) <= ZONE_KM:
                return "ici"
        elif z.get("lat") is None and inc["pays"] in (z.get("countries") or [z.get("country")]):
            return "ici"
    if not zones and inc["pays"] in countries:
        return "ici"
    return "ailleurs" if inc["pays"] in countries else None


def facts_from_events(pattern, incidents, watch, t0, t1, ev=None, created=None):
    """v0.192 : l'événement doit être arrivé APRÈS l'envoi, DANS la zone annoncée, et ne pas être un des indices qui ont déclenché
    la pré-alerte (avant : n'importe où dans les pays suivis, donc toujours confirmé). « deja » : la situation avait déjà
    commencé à l'envoi (l'alerte constate, elle n'anticipe pas)."""
    ev = ev or {}
    items = [x for h in ev.get("indicators") or [] for x in h.get("items") or []]
    used = {x.get("ref") for x in items if x.get("ref")}
    deja = any(x.get("kind") == "fait" and x.get("origin") == "event" for x in items)
    specs = [i for i in (pattern or {}).get("indicators") or [] if i.get("source") == "event" and i.get("categories")]
    if not specs:
        return {"status": "inconnu", "proofs": [], "via": "evenements"}
    start = max(t0 - timedelta(hours=6), created) if created else t0 - timedelta(hours=6)
    a, b = start.timestamp(), (t1 + timedelta(hours=24)).timestamp()
    abroad = any(i.get("scope") == "abroad" for i in specs)
    hits, away = [], []
    for inc in incidents:
        if inc["id"] in used or not a <= inc["t"] <= b or inc["sev"] < 2 or (not abroad and watch and inc["pays"] not in watch):
            continue
        for sp in specs:
            words = sp.get("words") or []
            if inc["cat"] not in sp["categories"] or (inc.get("routine") and not words):
                continue
            if words and not fv.word_match(inc["txt"], [fv._norm(w) for w in words]):
                continue
            if inc["sev"] < int(sp.get("min_severity") or 2):
                continue
            place = _where(inc, ev)
            (hits if place == "ici" else away if place else []).append(inc)
            break
    status = "confirme" if hits else "ailleurs" if away else "non"
    hits = sorted(hits or away, key=lambda i: (-i["sev"], i["t"]))
    return {"status": status, "deja": deja, "first_at": _iso(datetime.fromtimestamp(min(i["t"] for i in hits), timezone.utc))
            if hits else None, "proofs": [{"title": i["title"], "source": i["source"], "id": i["id"]} for i in hits[:3]],
            "via": "evenements"}


# ------------------------------------------------------------------ bilan d'un signal
def overall(desks, facts):
    vs = [d["verdict"] for d in desks.values() if d]
    if "confirme" in vs:
        return "confirme"
    if "faible" in vs:
        return "faible"
    if vs:
        return "non"
    return "sans_kpi"


def assess(sig, pattern, desk_ids, kpi_rows, ledger, incidents, watch, now):
    """Bilan d'un signal, ou None s'il est trop tôt. kpi_rows : points KPI des plateaux concernés."""
    t0, t1 = window(sig, pattern)
    if t0 is None or now < t1 + timedelta(hours=WAIT_H):
        return None
    ev = sig.get("evidence") or {}
    effect = ev.get("effect") or (pattern or {}).get("effect") or "demande"
    created = _dt(sig.get("created_at"))
    desks = {}
    for imp in ev.get("impacts") or []:
        code = imp.get("desk")
        did = desk_ids.get(code)
        if not code or not did:
            continue
        desks[code] = desk_outcome(effect, imp.get("uplift"), [r for r in kpi_rows if r.get("desk_id") == did], t0, t1, created)
    chain = (ev.get("chain") or {}).get("code")
    facts = facts_from_ledger(chain, ledger, t0, t1) if chain else facts_from_events(pattern, incidents, watch, t0, t1, ev, created)
    late = now >= t1 + timedelta(days=GIVE_UP_D)
    if facts is None and not late:
        return None
    # v0.198 : KPI pas encore importés → les faits sont écrits tout de suite, l'impact est complété s'il arrive avant GIVE_UP_D
    pending = bool(desks) and not any(desks.values()) and not late
    facts = facts or {"status": "inconnu", "proofs": [], "via": "chaine"}
    leads = [d["lead_h"] for d in desks.values() if d and d["verdict"] != "non" and d.get("lead_h") is not None]
    if not leads and facts.get("first_at") and created:
        leads = [round((_dt(facts["first_at"]) - created).total_seconds() / 3600, 1)]
    return {"v": OUTCOME_VERSION, "assessed_at": _iso(now), "from": _iso(t0), "until": _iso(t1), "effect": effect,
            "verdict": overall(desks, facts), "facts": facts, "desks": desks, "lead_h": min(leads) if leads else None,
            **({"kpi_pending": True} if pending else {})}


def record_of(signals, code, min_n=5):
    """v0.198 : bilan d'un scénario, {ok, n} : pré-alertes dont l'événement a été constaté dans la zone, parmi celles que le
    robot a pu vérifier. None sous `min_n` : trop peu pour en dire quelque chose."""
    seen = [f for s in signals or [] if (e := s.get("evidence") or {}).get("pattern") == code
            and (f := ((e.get("outcome") or {}).get("facts") or {}).get("status")) in ("confirme", "non", "ailleurs")]
    return {"ok": seen.count("confirme"), "n": len(seen)} if len(seen) >= min_n else None


# ------------------------------------------------------------------ robot
def _ledger(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _kpi(db, org_id, desk_ids, t0, t1):
    """Points KPI de la période et des mêmes heures 1 à 3 semaines plus tôt (4 lectures courtes : limite de 1 000 lignes)."""
    ids = ",".join(quote(d) for d in desk_ids)
    rows = []
    for w in (0,) + REF_WEEKS:
        a, b = t0 - timedelta(hours=6, weeks=w), t1 - timedelta(weeks=w)
        rows += db.get(f"ops_kpi_points?select=desk_id,at,incoming,handled,capacity&org_id=eq.{quote(org_id)}&desk_id=in.({ids})"
                       f"&and=(at.gte.{quote(_iso(a))},at.lte.{quote(_iso(b))})&order=at.asc&limit=1000")
    return rows


def run_org(db, org, events, now, log, ledger=None, incidents=None):
    """Écrit le bilan des signaux d'anticipation échus d'une organisation ; renvoie le nombre de bilans écrits."""
    o, st = quote(org["id"]), org.get("settings") or {}
    since = quote(_iso(now - timedelta(days=LOOKBACK_D)))
    sigs = [s for s in db.get(f"ops_signals?select=id,source,created_at,expected_at,evidence,status&org_id=eq.{o}"
                              f"&nature=eq.prevision&created_at=gte.{since}&order=created_at.asc&limit=500")
            if is_anticipation(s) and (not (s.get("evidence") or {}).get("outcome") or s["evidence"]["outcome"].get("kpi_pending"))]
    if not sigs:
        return 0
    patterns = {p["code"]: p for p in db.get(f"ops_patterns?select=code,window_h,indicators,effect&org_id=eq.{o}")}
    desks = {d["code"]: d["id"] for d in db.get(f"ops_desks?select=id,code&org_id=eq.{o}")}
    ledger = ledger if ledger is not None else _ledger(LEDGER)
    incidents = incidents if incidents is not None else fv.observed(events)
    from .coordination import org_watch   # import local : coordination importe déjà ce module
    watch = set(org_watch(st))
    done = 0
    try:   # une seule lecture : sans aucun chiffre d'appels récent, inutile de relire les KPI signal par signal
        fed = bool(db.get(f"ops_kpi_points?select=at&org_id=eq.{o}&at=gte.{since}&limit=1"))
    except Exception:
        fed = True
    for s in sigs:
        if done >= MAX_PER_RUN:
            break
        p = patterns.get(s["evidence"]["pattern"])
        t0, t1 = window(s, p)
        if t0 is None or now < t1 + timedelta(hours=WAIT_H):
            continue
        first = (s["evidence"].get("outcome") or {})   # bilan des faits déjà écrit, impact encore attendu
        if first and not fed and now < t1 + timedelta(days=GIVE_UP_D):
            continue
        ids = [desks[i["desk"]] for i in s["evidence"].get("impacts") or [] if i.get("desk") in desks]
        try:
            rows = _kpi(db, org["id"], ids, t0, t1) if ids and fed else []
            out = assess(s, p, desks, rows, ledger, incidents, watch, now)
            if out is None or (first and out.get("kpi_pending")):
                continue
            if first:   # les faits jugés à chaud restent : les incidents de la période ne sont plus tous chargés une semaine après
                out["facts"] = first["facts"]
            db.patch(f"ops_signals?id=eq.{quote(s['id'])}", {"evidence": {**s["evidence"], "outcome": out}})
            done += 1
        except Exception as exc:
            log(f"  Coordination « {org['name']} » : bilan d'un signal impossible ({type(exc).__name__})")
    return done
