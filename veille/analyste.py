"""Décisions de l'analyste enregistrées en ligne (v0.92, plan P0 du 15/12/2026, ligne 17 : file de validation).

La carte (mode analyste, administrateur connecté) écrit chaque décision dans la table Supabase `analyst_verdicts`
(supabase/coordination.sql) : valider, infirmer ou corriger une fiche. Le robot les lit ici avec la clé de service et les
ajoute aux décisions de config/verified.json ; une décision en ligne l'emporte sur le fichier pour la même fiche (elle est
plus récente). Elles sont ensuite appliquées et publiées comme celles du fichier (veille/quality.py), à la collecte même :
plus d'export ni de publier.bat. Robot en ligne seulement ; sans clé ou sans table : rien ne change. Ne fait jamais
échouer la collecte.
"""
import os

from .config import secret
from .coordination import Base

PATH = "analyst_verdicts?select=event_id,status,severity,category,note,decided_at&order=decided_at.asc&limit=20000"
STATUSES = {"verified", "corrected", "false"}


def remote(settings, base=None, log=print):
    """{id de fiche: décision au format de verified.json} ; {} hors ligne, sans clé ou sans table."""
    if base is None:
        url, key = ((settings.get("accounts") or {}).get("supabase_url") or "").rstrip("/"), secret("SUPABASE_SERVICE_KEY")
        if not (url and key and os.environ.get("VS_PUBLIC") == "1"):
            return {}
        base = Base(url, key)
    try:
        rows = base.get(PATH)
    except Exception as exc:
        if getattr(getattr(exc, "response", None), "status_code", None) != 404:     # 404 : table pas encore créée
            log(f"  Décisions de l'analyste en ligne : illisibles ({type(exc).__name__})")
        return {}
    out = {}
    for r in rows or []:
        if r.get("status") not in STATUSES or not r.get("event_id"):
            continue
        v = {"status": r["status"], "note": r.get("note") or "", "date": str(r.get("decided_at") or "")[:10]}
        if r["status"] == "corrected":
            v.update({k: r[k] for k in ("severity", "category") if r.get(k) not in (None, "")})
        out[str(r["event_id"])] = v
    return out


def merge(verified, online, log=print):
    """Décisions du fichier + décisions en ligne (prioritaires) ; nouvelle table, l'ancienne n'est pas modifiée."""
    if not online:
        return verified
    out = dict(verified or {})
    out.update(online)
    log(f"  Décisions de l'analyste : {len(online)} en ligne, {len(verified or {})} dans verified.json")
    return out
