"""Seconde lecture par l'IA (v0.101, plan qualité P0 n° 11) : les fiches graves qu'une seule source porte.

Une fiche de presse de gravité 3 ou 4, non recoupée (une seule source indépendante, ni capteur ni source officielle),
déclenche des alertes alors qu'elle repose sur un seul titre lu en lot de 25 par un modèle léger. On la fait relire,
seule ou par petits paquets, avec une consigne plus exigeante : fait réel et actuel ? gravité justifiée par les faits
écrits ? lieu le plus précis cité ?

Ce que la relecture change, et rien d'autre :
- la gravité (elle peut baisser ou monter) ; une fiche jugée douteuse (pas un fait réel et actuel) descend à 2 au plus,
  pour ne plus déclencher d'alerte grave, et porte l'étiquette « doute_ia » : l'analyste tranche dans sa file ;
- le lieu, seulement si la fiche était placée au pays seul ou à la région et que la ville citée est connue dans ce pays.
Le pays et la catégorie ne sont jamais changés (trace seulement). Une décision de l'analyste l'emporte toujours : ces
fiches ne sont pas relues.

Coût : un appel par collecte au plus (MAX_ITEMS fiches), fiches relues une seule fois (mémoire state.relecture,
30 jours), plafond mensuel propre (monthly_usd, 2 $ par défaut) en plus du budget IA commun. Sans clé, rien ne se passe.
Mesure de l'effet sur le jeu de test relu à la main : python tools/eval_relecture.py (clé nécessaire).
Rien de personnel : titre, résumé neutre, lieu.
"""
from datetime import timedelta

from . import llm
from .model import to_iso

TASK = "second_reading"
DEFAULTS = {"enabled": True, "min_severity": 3, "max_items": 15, "max_age_hours": 48, "monthly_usd": 2.0, "keep_days": 30}

SYSTEM = """You are a senior security analyst doing a SECOND READING of serious incident reports that only ONE source
carries. A first, fast triage rated them severity 3 (high) or 4 (critical); alerts will go to security managers on that
basis, so be strict and factual. Use ONLY the text given (headline, first-pass summary, outlet); never invent facts.

For each item decide:
- real: true only if it reports an ACTUAL, CURRENT physical security event (attack, clash, strike, riot, disaster
  with impact, outage, outbreak). false for: threats, warnings, forecasts, plans, anniversaries, trials and arrests
  after the fact, opinion, statistics, events older than about a week, satire, or text too vague to tell.
- severity, from the facts written: 1 low/local nuisance; 2 moderate: injuries or local disruption; 3 high: deaths
  or major disruption; 4 critical: mass casualties, war escalation, national emergency. If no death or major disruption
  is stated, it is not 3. Reports from inside an ongoing war count as 3 only for a notable strike with stated impact.
- place: the most precise city or locality where the event happens, in English, as written in the text, or null.
  Never the outlet's city; never the capital merely because a government spoke.
- reason: at most 15 words, English, why you kept or changed the severity.

Return ONLY a JSON array, one object per item, same order:
[{"i": <number>, "real": true|false, "severity": 1-4, "place": "..." or null, "reason": "..."}]"""


def config(settings):
    return {**DEFAULTS, **((settings.get("ai") or {}).get("second_reading") or {})}


def _kinds(e):
    return set((e.get("corroboration") or {}).get("kinds") or [])


def eligible(e, now, cfg, verified=None):
    """Fiche de presse grave, récente, non recoupée et non tranchée par l'analyste."""
    if e.get("source") != "Press" or int(e.get("severity") or 0) < int(cfg["min_severity"]):
        return False
    if int((e.get("corroboration") or {}).get("independent") or 1) >= 2 or _kinds(e) & {"capteur", "officiel"}:
        return False
    if verified and (e["id"] in verified or any(m in verified for m in e.get("merged") or [])):
        return False
    return (e.get("date") or "") >= to_iso(now - timedelta(hours=float(cfg["max_age_hours"])))


def prompt(items):
    lines = []
    for i, e in enumerate(items, 1):
        src = ((e.get("sources") or [{}])[0].get("name") or "?")
        summ = (e.get("summary") or "")[:400]
        lines.append(f"{i}. [{e.get('country') or '?'} | {src} | {str(e.get('date') or '')[:10]} | first pass: "
                     f"{e.get('category')}, severity {e.get('severity')}, place {e.get('place') or '?'}]\n"
                     f"   headline: {(e.get('headline') or e.get('title') or '')[:220]}\n   summary: {summ}")
    return "Items:\n" + "\n".join(lines)


def _month_spent(state, now):
    return float((state.get("relecture_usd") or {}).get(now.strftime("%Y-%m"), 0.0))


def review(items, store, settings, now, log=print):
    """Un appel pour un paquet de fiches → {id: verdict} (vide si l'IA est indisponible)."""
    state = store.setdefault("state", {})
    before = llm.month_usage(store, now)["usd"]
    out = llm.complete(TASK, SYSTEM, prompt(items), store, settings, now, log,
                       key=llm.cache_key(TASK, [(e["id"], e.get("severity"), e.get("title")) for e in items]),
                       max_tokens=150 + 90 * len(items), want_json=True)
    spent = round(llm.month_usage(store, now)["usd"] - before, 4)
    if spent:
        month = state.setdefault("relecture_usd", {})
        month[now.strftime("%Y-%m")] = round(month.get(now.strftime("%Y-%m"), 0.0) + spent, 4)
    if not isinstance(out, list):
        return {}
    res = {}
    for row in out:
        try:
            e = items[int(row["i"]) - 1]
            sev = max(1, min(4, int(row.get("severity"))))
        except (KeyError, ValueError, TypeError, IndexError):
            continue
        res[e["id"]] = {"real": row.get("real") is not False, "severity": sev,
                        "place": (str(row["place"])[:80] if row.get("place") else None),
                        "reason": str(row.get("reason") or "")[:160]}
    return res


def verdict(e, r, gaz=None):
    """Mémoire d'une relecture : gravité et lieu avant / après, lieu géocodé dans le pays de la fiche."""
    v = {"date": None, "gravite_avant": e.get("severity"), "gravite": r["severity"], "doute": not r["real"],
         "lieu_avant": e.get("place") or "", "motif": r["reason"]}
    if not r["real"]:
        v["gravite"] = min(r["severity"], 2)
    if r.get("place") and gaz and e.get("country") and e.get("precision") in ("country", "region"):
        g = gaz.geocode(r["place"], e["country"])
        if g:
            v.update(lieu=g["place"], lat=g["lat"], lon=g["lon"])
    return v


def apply(events, mem):
    """Reporte les relectures en mémoire sur les fiches (copies) de cette collecte ; renvoie le nombre de fiches modifiées."""
    n = 0
    for e in events:
        v = mem.get(e["id"])
        if not v:
            continue
        e["relu_ia"] = {k: v.get(k) for k in ("date", "gravite_avant", "gravite", "doute", "lieu_avant", "lieu", "motif")}
        changed = False
        if v.get("gravite") and v["gravite"] != e.get("severity"):
            e["severity"] = v["gravite"]
            changed = True
        if v.get("doute") and "doute_ia" not in (e.get("tags") or []):
            e["tags"] = list(e.get("tags") or []) + ["doute_ia"]
        if v.get("lat") is not None and e.get("precision") in ("country", "region"):
            e.update(lat=v["lat"], lon=v["lon"], place=v["lieu"], precision="city", geo_from="relecture")
            changed = True
        n += changed
    return n


def run(events, store, settings, now, log=print, verified=None, gaz=None):
    """Relit les nouvelles fiches éligibles (plafonds respectés) puis applique toutes les relectures en mémoire."""
    cfg = config(settings)
    state = store.setdefault("state", {})
    mem = state.setdefault("relecture", {})
    cut = to_iso(now - timedelta(days=int(cfg["keep_days"])))
    for k in [k for k, v in mem.items() if (v.get("date") or "") < cut]:
        del mem[k]
    todo = [e for e in events if e["id"] not in mem and eligible(e, now, cfg, verified)]
    todo.sort(key=lambda e: e.get("date") or "", reverse=True)          # les plus récentes d'abord,
    todo.sort(key=lambda e: -int(e.get("severity") or 0))              # gravité 4 avant 3 (tri stable)
    reviewed = 0
    if todo and cfg["enabled"] and llm.available(settings, TASK):
        if _month_spent(state, now) >= float(cfg["monthly_usd"]):
            log(f"  Seconde lecture : plafond du mois atteint ({cfg['monthly_usd']} $), {len(todo)} fiche(s) en attente")
        else:
            batch = todo[: int(cfg["max_items"])]
            res = review(batch, store, settings, now, log)
            for e in batch:
                if e["id"] in res:
                    v = verdict(e, res[e["id"]], gaz)
                    v["date"] = to_iso(now)
                    mem[e["id"]] = v
                    reviewed += 1
    changed = apply(events, mem)
    if reviewed or todo:
        down = sum(1 for e in events if (e.get("relu_ia") or {}).get("date") == to_iso(now)
                   and (e["relu_ia"]["gravite"] or 0) < (e["relu_ia"]["gravite_avant"] or 0))
        doubt = sum(1 for e in events if (e.get("relu_ia") or {}).get("date") == to_iso(now) and e["relu_ia"]["doute"])
        log(f"  Seconde lecture : {reviewed} fiche(s) grave(s) non recoupée(s) relue(s) sur {len(todo)} en attente – "
            f"{down} gravité(s) abaissée(s), {doubt} douteuse(s) ; {changed} fiche(s) corrigée(s) au total "
            f"· {_month_spent(state, now):.2f} $ / {cfg['monthly_usd']} $ ce mois-ci")
    return changed


def stats(mem):
    """Bilan de la relecture (page Fiabilité) : relues, gravités baissées / montées, douteuses, lieux précisés."""
    vs = list(mem.values())
    return {"relues": len(vs),
            "baissees": sum(1 for v in vs if (v.get("gravite") or 0) < (v.get("gravite_avant") or 0)),
            "montees": sum(1 for v in vs if (v.get("gravite") or 0) > (v.get("gravite_avant") or 0)),
            "douteuses": sum(1 for v in vs if v.get("doute")),
            "lieux": sum(1 for v in vs if v.get("lat") is not None)}
