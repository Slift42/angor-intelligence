"""Confirmations de terrain (v0.228) : réponses des prestataires à « confirmez-vous ? », lues dans Supabase (supabase/terrain.sql).

Le robot ne lit que la fiche, la réponse, l'impact et la date : ni le nom du prestataire ni son commentaire ne sont publiés. Effet sur la fiche :
  - au moins un « oui » et aucun « non » : crédibilité 2 au plus (probablement vraie), la fiche peut alerter même non lue par l'IA ;
  - au moins un « non » et aucun « oui » : crédibilité 4 au moins (douteuse), plus d'alerte à elle seule ;
  - réponses contraires : signalées, sans effet.
Le prestataire ne remplace pas la décision de l'analyste, qui garde toujours le dernier mot. Ne fait jamais échouer la collecte.
"""
import os
from datetime import timedelta
from urllib.parse import quote

from .config import secret

JOURS = 30


def remote(settings, now, base=None, log=print):
    """{id de fiche: {"oui", "non", "fort", "at"}} ; {} hors ligne, sans clé ou sans table."""
    if base is None:
        url, key = ((settings.get("accounts") or {}).get("supabase_url") or "").rstrip("/"), secret("SUPABASE_SERVICE_KEY")
        if not (url and key and os.environ.get("VS_PUBLIC") == "1"):
            return {}
        from .coordination import Base
        base = Base(url, key)
    since = quote((now - timedelta(days=JOURS)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    try:
        rows = base.get(f"field_checks?select=event_id,answer,impact,answered_at&answer=in.(oui,non)&answered_at=gte.{since}&limit=5000")
    except Exception as exc:
        if getattr(getattr(exc, "response", None), "status_code", None) != 404:   # 404 : table pas encore créée
            log(f"  Confirmations de terrain : illisibles ({type(exc).__name__})")
        return {}
    out = {}
    for r in rows or []:
        o = out.setdefault(str(r["event_id"]), {"oui": 0, "non": 0, "fort": 0, "at": ""})
        o[r["answer"]] += 1
        o["fort"] += r["answer"] == "oui" and r.get("impact") == "fort"
        o["at"] = max(o["at"], str(r.get("answered_at") or ""))
    return out


def apply(events, answers, log=print):
    """Pose `terrain` sur les fiches (ou sur celle qui a absorbé la fiche interrogée) et ajuste la cotation."""
    n = 0
    for e in events:
        e.pop("terrain", None)
        got = [answers[i] for i in {e["id"], *(e.get("merged") or [])} if i in answers] if answers else []
        if not got:
            continue
        t = {k: sum(g[k] for g in got) for k in ("oui", "non", "fort")}
        e["terrain"] = {**t, "at": max(g["at"] for g in got)}
        n += 1
        adm = str(e.get("admiralty") or "")
        if len(adm) != 2 or (e.get("verified") or {}).get("status"):
            continue
        if t["oui"] and not t["non"] and adm[1] in "345":
            e["admiralty"] = adm[0] + "2"
        elif t["non"] and not t["oui"] and adm[1] in "23":
            e["admiralty"] = adm[0] + "4"
    if n:
        log(f"  Confirmations de terrain : {n} fiche(s) avec au moins une réponse de prestataire")
    return n


def avis(e):
    """True (confirmé), False (démenti) ou None."""
    t = e.get("terrain") or {}
    return None if bool(t.get("oui")) == bool(t.get("non")) else bool(t.get("oui"))
