"""Angor Coordination : anticipation automatique par le robot de collecte (v0.33).

Après chaque collecte (toutes les 30 minutes), pour chaque organisation de coordination qui l'a activée dans son
back-office (onglet Organisation → « Anticipation automatique », réglage settings.auto_anticipation) :
1. lit ses faisceaux actifs, ses plateaux, ses signaux récents, ses KPI des 7 derniers jours, son catalogue de leviers et
   les hausses apprises sur ses dossiers (fonction ops_learned_impacts) ;
2. évalue les faisceaux avec le MÊME moteur que la page (docs/coordination-anticipation.js, exécuté par node via
   tools/anticipation_eval.js), sur les événements, actualités et agenda de la collecte qui vient de se terminer, et sur
   les chaînes de risque composées que veille/chains.py vient d'écrire dans data/chains.json (faisceaux « composés »,
   chaînes de risque étape 2, suivi n° 80 ; ignorées si elles ont plus de 12 h) ;
3. pour chaque faisceau en pré-alerte sans signal d'anticipation récent (même code, ou même famille : une tempête = un
   seul signal, le faisceau composé passant en premier), dans l'horizon du faisceau, crée le signal (nature « prévision »,
   état B, indices, « pourquoi » critère par critère et impacts joints, marqué « automatique ») ;
4. prévient l'équipe sur Telegram si l'organisation a renseigné l'identifiant de son groupe (settings.telegram_chat_id),
   avec le bot du robot (Secret TELEGRAM_BOT_TOKEN).

Clé : SUPABASE_SERVICE_KEY (Secret GitHub, déjà utilisé par le coffre), jamais écrite dans un fichier ni un journal.
Sans clé, sans node, sans tables de coordination ou sans organisation volontaire : ne fait rien. Ne fait jamais échouer
la collecte. Aucune donnée personnelle : faits publics, chiffres agrégés par plateau.
"""
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import requests

from .accounts import headers
from .config import redact, secret

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "tools" / "anticipation_eval.js"
CHAINS = ROOT / "data" / "chains.json"
SITE = "https://angor.fr"
try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:  # pragma: no cover - zoneinfo absent : heure UTC
    PARIS = timezone.utc


def _iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Base:
    """Accès REST minimal à Supabase avec la clé de service (contourne les règles d'accès : robot uniquement)."""

    def __init__(self, url, key, session=None):
        self.url, self.h = url.rstrip("/"), {**headers(key), "Content-Type": "application/json"}
        self.s = session or requests.Session()

    def get(self, path):
        r = self.s.get(f"{self.url}/rest/v1/{path}", headers=self.h, timeout=30)
        r.raise_for_status()
        return r.json()

    def post(self, path, body):
        r = self.s.post(f"{self.url}/rest/v1/{path}", headers={**self.h, "Prefer": "return=representation"},
                        data=json.dumps(body), timeout=30)
        r.raise_for_status()
        return r.json()


def evaluate(inp, node=None, timeout=60):
    """Appelle le moteur JavaScript ; renvoie la liste des résultats (ou lève l'erreur)."""
    node = node or shutil.which("node")
    if not node:
        raise FileNotFoundError("node")
    p = subprocess.run([node, str(ENGINE)], input=json.dumps(inp, ensure_ascii=False), capture_output=True, text=True,
                       timeout=timeout, check=True, encoding="utf-8")
    return json.loads(p.stdout)["results"]


def _calendar(agenda_events):
    return {"events": [{k: e[k] for k in ("d", "e", "iso", "type", "t_fr", "t_en") if k in e} for e in agenda_events or []]}


def _data(payload):
    keep_e = ("id", "source", "title", "title_fr", "category", "severity", "date", "country", "place", "tags")
    keep_n = ("id", "source", "title", "title_fr", "category", "severity", "date", "country", "place")
    return {"events": [{k: e[k] for k in keep_e if k in e} for e in payload.get("events", [])],
            "news": [{k: n[k] for k in keep_n if k in n} for n in payload.get("news", [])]}


def _chains(path):
    """Résultats des chaînes de risque écrits par veille/chains.py juste avant ({generated, results}), ou None."""
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        return {"generated": doc["generated"], "chains": doc.get("results") or []}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _taken(signals, r, now):
    """Signal d'anticipation déjà ouvert pour ce faisceau, ou pour un autre faisceau de la même famille (même scénario)."""
    since = now - timedelta(hours=r["window_h"] or 48)
    for s in signals:
        src = str(s.get("source") or "")
        same = src == f"Anticipation · {r['code']}" or (r.get("family") and src.startswith("Anticipation · ")
                                                        and s.get("family") == r.get("family"))
        if not same or s.get("status") not in ("new", "watch", "qualified"):
            continue
        try:
            if datetime.fromisoformat(str(s["created_at"]).replace("Z", "+00:00")) >= since:
                return True
        except (KeyError, ValueError):
            continue
    return False


def signal_body(org_id, r):
    capa = r["effect"] == "capacite"
    top = sorted([i for i in r["impacts"] if i.get("peak") is not None], key=lambda i: -(i.get("gap") or -10**9)) or r["impacts"]
    top = top[0] if top else None
    sign = "−" if capa else "+"
    head = "Baisse de capacité attendue" if capa else "Pic attendu"
    title = f"{head} : {r['name']}" + (f" · {top['desk']} {sign}{round(top['uplift'])} %" if top else "")
    return {"org_id": org_id, "source": f"Anticipation · {r['code']}", "nature": "prevision", "status": "watch",
            "expected_at": r["from"], "family": r.get("family"), "dimension": "capacite" if capa else "demande",
            "desk_id": top["desk_id"] if top else None, "title": title[:300],
            "evidence": {"pattern": r["code"], "score": r["score"], "threshold": r["threshold"], "level": r["level"], "auto": True,
                         "effect": r["effect"], "indicators": r["hits"], "chain": r.get("chain"),
                         "impacts": [{k: i.get(k) for k in ("desk", "uplift", "learned", "from_chain", "peak", "capacity", "gap")}
                                     for i in r["impacts"]]}}


def message(org, r):
    """Texte Telegram : court, sans donnée personnelle, avec le lien vers l'onglet Anticipation."""
    start = datetime.fromisoformat(r["from"].replace("Z", "+00:00")).astimezone(PARIS)
    capa = r["effect"] == "capacite"
    lines = [f"⚠️ Pré-alerte · {org['name']}", f"{r['name']}" + (" (baisse de nos moyens)" if capa else ""),
             f"À partir du {start:%d/%m à %H:%M} (heure de Paris) · indices {r['score']:g} / {r['threshold']:g}", "", "Indices :"]
    lines += [f"• {h['label']}" for h in r["hits"][:5]]
    why = (r.get("chain") or {}).get("why") or []
    if why:   # faisceau composé : critère par critère, aux points les plus touchés (lieux publics, jamais de personne)
        lines += ["", "Pourquoi :"] + [f"• {w}" for w in why[:3]]
    imp = [i for i in r["impacts"] if i.get("peak") is not None]
    if imp:
        lines += ["", "Impact estimé :"]
        for i in imp:
            gap = f", manque ≈ {i['gap']} appels / 30 min" if (i.get("gap") or 0) > 0 else ", couvert"
            lev = f" → {', '.join(l['name'] for l in i['levers'])}" if i.get("levers") else ""
            lines.append(f"• {i['desk_name']} {'−' if capa else '+'}{round(i['uplift'])} % : "
                         f"{'demande' if capa else 'pic'} ≈ {i['peak']} pour {i['capacity']}{gap}{lev}")
    lines += ["", f"{SITE}/coordination.html#antic"]
    return "\n".join(lines)


def _telegram(chat, text, log, session=None):
    token = secret("TELEGRAM_BOT_TOKEN")
    if not (token and chat):
        return False
    try:
        (session or requests).post(f"https://api.telegram.org/bot{token}/sendMessage", timeout=20,
                                   json={"chat_id": chat, "text": text, "disable_web_page_preview": True}).raise_for_status()
        return True
    except Exception as exc:
        log(f"  Coordination : Telegram impossible ({type(exc).__name__}: {redact(str(exc).replace(token, '***'))[:160]})")
        return False


def run(payload, agenda_events, settings, log=print, now=None, base=None, node=None, session=None, chains_path=None):
    """Point d'entrée appelé par collecte.py. Renvoie un résumé {orgs, alerts, created, notified} ou None si inactif."""
    acc = settings.get("accounts") or {}
    url, key = (acc.get("supabase_url") or "").rstrip("/"), secret("SUPABASE_SERVICE_KEY")
    if not (url and key) and base is None:
        return None
    now = now or datetime.now(timezone.utc)
    try:
        db = base or Base(url, key)
        orgs = [o for o in db.get("ops_orgs?select=id,name,settings") if (o.get("settings") or {}).get("auto_anticipation")]
    except Exception as exc:  # tables de coordination absentes (coordination.sql pas encore exécuté), réseau…
        log(f"  Coordination : base injoignable ou pas encore installée ({type(exc).__name__})")
        return None
    if not orgs:
        return {"orgs": 0, "alerts": 0, "created": 0, "notified": 0}
    if not ENGINE.exists() or not (node or shutil.which("node")):
        log("  Coordination : node absent, anticipation automatique sautée")
        return None
    data, cal, out = _data(payload), _calendar(agenda_events), {"orgs": len(orgs), "alerts": 0, "created": 0, "notified": 0}
    chains = _chains(chains_path or CHAINS)
    for org in orgs:
        o, st = quote(org["id"]), org.get("settings") or {}
        try:
            patterns = db.get(f"ops_patterns?select=*&org_id=eq.{o}&active=is.true")
            if not patterns:
                continue
            since7 = quote(_iso(now - timedelta(days=7, hours=1)))
            since14 = quote(_iso(now - timedelta(days=14)))
            desks = db.get(f"ops_desks?select=id,code,name,active,base_capacity,thresholds&org_id=eq.{o}&active=is.true")
            signals = db.get(f"ops_signals?select=id,source,status,nature,expected_at,created_at,title,family,place,desk_id"
                             f"&org_id=eq.{o}&or=(created_at.gte.{since14},status.in.(new,watch))&order=created_at.desc&limit=500")
            kpi = db.get(f"ops_kpi_points?select=desk_id,at,incoming&org_id=eq.{o}&at=gte.{since7}&order=at.asc&limit=5000")
            levers = db.get(f"ops_lever_catalog?select=name,capacity_gain&org_id=eq.{o}")
            try:
                learned = db.post("rpc/ops_learned_impacts", {"p_org": org["id"]})
            except Exception:
                learned = []
            results = evaluate({"now": _iso(now), "data": data, "calendar": cal, "watch": st.get("watch_countries") or ["FR"],
                                "signals": signals, "desks": desks, "kpi": kpi, "patterns": patterns, "learned": learned,
                                "levers": levers, "chains": chains}, node=node)
        except Exception as exc:
            log(f"  Coordination « {org['name']} » : évaluation impossible ({type(exc).__name__}: {redact(str(exc))[:160]})")
            continue
        # faisceaux composés d'abord : à scénario égal (même famille), le signal porte le « pourquoi » de la chaîne
        for r in sorted(results, key=lambda x: not x.get("composed")):
            if r["level"] != "alert":
                continue
            out["alerts"] += 1
            if _taken(signals, r, now):
                continue
            try:
                body = signal_body(org["id"], r)
                db.post("ops_signals", body)
                out["created"] += 1
                signals.append({**body, "created_at": _iso(now)})   # même famille plus loin dans la boucle : déjà prise
            except Exception as exc:
                log(f"  Coordination « {org['name']} » : signal non créé ({type(exc).__name__})")
                continue
            if _telegram(st.get("telegram_chat_id"), message(org, r), log, session):
                out["notified"] += 1
    log(f"  Coordination : {out['orgs']} organisation(s) en anticipation automatique · {out['alerts']} pré-alerte(s) · "
        f"{out['created']} signal(aux) créé(s) · {out['notified']} message(s) Telegram")
    return out
