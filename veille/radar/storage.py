"""Archivage des éditions du Radar : dossier local data/radar/<fin de semaine>/ et compartiment privé Supabase « angor-radar ».

Le dépôt GitHub étant public, les fichiers d'une édition ne passent ni par le dépôt ni par les « artifacts » GitHub (lisibles
par tout le monde) : le robot du lundi les dépose dans le compartiment « angor-radar » (créé par supabase/schema.sql, sans
aucune règle de lecture : seule la clé secrète SUPABASE_SERVICE_KEY y accède, pas les comptes du site). L'étape de
diffusion et l'édition suivante (continuité du suivi) les y relisent. Sans clé : fonctionnement local uniquement.
Sorties : data/radar/<AAAA-MM-JJ>/{edition.json, radar.pdf, radar.docx, journal.md, radar.html}, objets du compartiment.
"""
import json
from pathlib import Path

import requests

from ..config import ROOT, load_json, redact, secret

BUCKET = "angor-radar"
LOCAL = ROOT / "data" / "radar"
TYPES = {".json": "application/json", ".pdf": "application/pdf", ".md": "text/markdown; charset=utf-8",
         ".html": "text/html; charset=utf-8",
         ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


def folder(week_end):
    return LOCAL / week_end


def _base():
    acc = (load_json("settings.json", {}) or {}).get("accounts") or {}
    url, key = (acc.get("supabase_url") or "").rstrip("/"), secret("SUPABASE_SERVICE_KEY")
    return (url, key) if url and key else (None, None)


def _headers(key, extra=None):
    h = {"apikey": key, "Authorization": f"Bearer {key}"}
    h.update(extra or {})
    return h


def upload(week_end, files, log=print, session=None):
    """Envoie les fichiers {nom dans le compartiment: chemin local} sous <fin de semaine>/. Renvoie le nombre envoyé."""
    url, key = _base()
    if not url:
        log("  Radar : SUPABASE_SERVICE_KEY absent – édition gardée en local seulement (data/radar)")
        return 0
    session, sent = session or requests.Session(), 0
    for name, path in files.items():
        ext = Path(name).suffix
        h = _headers(key, {"x-upsert": "true", "content-type": TYPES.get(ext, "application/octet-stream")})
        try:
            r = session.post(f"{url}/storage/v1/object/{BUCKET}/{week_end}/{name}", data=Path(path).read_bytes(),
                             headers=h, timeout=60)
            r.raise_for_status()
            sent += 1
        except Exception as exc:
            log(f"✘ Radar : envoi de {name} au compartiment {BUCKET} impossible ({type(exc).__name__}: {redact(exc)[:100]}) "
                "– supabase/schema.sql relancé ?")
    return sent


def download(week_end, names, log=print, session=None):
    """Rapatrie les fichiers d'une édition dans data/radar/<fin de semaine>/ (si absents). Renvoie {nom: chemin}."""
    out, dest = {}, folder(week_end)
    url, key = _base()
    session = session or requests.Session()
    for name in names:
        path = dest / name
        if not path.exists() and url:
            try:
                r = session.get(f"{url}/storage/v1/object/{BUCKET}/{week_end}/{name}", headers=_headers(key), timeout=60)
                if r.status_code == 200:
                    dest.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(r.content)
            except requests.RequestException as exc:
                log(f"  Radar : {name} illisible dans le compartiment ({type(exc).__name__})")
        if path.exists():
            out[name] = path
    return out


def load_edition(week_end, log=print):
    """Édition d'une semaine (local, sinon compartiment), ou None."""
    got = download(week_end, ["edition.json"], log)
    if "edition.json" not in got:
        return None
    return json.loads(got["edition.json"].read_text(encoding="utf-8"))


def mark_sent(week_end, recipients_count, when, log=print):
    """Trace de diffusion (évite un double envoi) : sent.json local et dans le compartiment."""
    p = folder(week_end) / "sent.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"sent": when, "recipients": recipients_count}), encoding="utf-8")
    upload(week_end, {"sent.json": p}, log)


def already_sent(week_end, log=print):
    return "sent.json" in download(week_end, ["sent.json"], log)
