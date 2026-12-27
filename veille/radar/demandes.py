"""File des rapports demandés depuis l'onglet « Analyste IA » (v0.211) : tables radar_settings et radar_editions de Supabase
(supabase/radar.sql), lues et écrites avec la clé SUPABASE_SERVICE_KEY du robot.

Cycle d'une édition : queued (demandée) → writing (en rédaction) → ready (à relire, ou envoi retenu) ou sent (partie) ;
to_send : l'administrateur envoie une édition déjà prête ; failed : échec, avec un motif court lu par la page (note).
Garde-fous : plafond de dépense par mois, une seule édition automatique par période, une édition interrompue est déclarée en
échec au lieu de rester bloquée, et un rapport trop incomplet n'est jamais envoyé seul. Les adresses sont effacées après l'envoi.
"""
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import requests

from ..config import load_json, redact, secret
from . import options as opt

STALE_MIN = 100             # au-delà, une édition « en rédaction » a été interrompue (le robot s'arrête à 90 minutes)
MAX_GAP_SHARE = 1 / 3       # part de régions non rédigées au-delà de laquelle l'envoi est retenu


class Base:
    def __init__(self, url, key, session=None):
        self.url, self.key, self.http = url.rstrip("/") + "/rest/v1/", key, session or requests.Session()

    def call(self, method, path, body=None, prefer="return=representation"):
        r = self.http.request(method, self.url + path, json=body, timeout=30, headers={
            "apikey": self.key, "Authorization": f"Bearer {self.key}", "Content-Type": "application/json", "Prefer": prefer})
        if r.status_code >= 400:
            raise RuntimeError(f"{r.status_code} {redact(r.text)[:200]}")
        return r.json() if r.text else []

    def get(self, path):
        return self.call("GET", path)

    def patch(self, row_id, body, only=None):
        cond = f"&status=eq.{only}" if only else ""
        return self.call("PATCH", f"radar_editions?id=eq.{quote(str(row_id))}{cond}", body)


def connect():
    url = ((load_json("settings.json", {}) or {}).get("accounts") or {}).get("supabase_url")
    key = secret("SUPABASE_SERVICE_KEY")
    return Base(url, key) if url and key else None


def _iso(d):
    return d.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def spent(db, now):
    """Dépense du mois en cours (USD), toutes éditions comprises."""
    first = now.astimezone(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return round(sum(float(r["cost_usd"] or 0) for r in db.get(f"radar_editions?select=cost_usd&created_at=gte.{_iso(first)}")), 2)


def settings_row(db):
    return (db.get("radar_settings?select=*&id=eq.1") or [{}])[0]


def fail_stale(db, now):
    old = _iso(now - timedelta(minutes=STALE_MIN))
    db.call("PATCH", f"radar_editions?status=eq.writing&started_at=lt.{old}", {"status": "failed", "note": "stopped", "done_at": _iso(now)})


def plan_auto(db, conf, now, log=print):
    """Ajoute l'édition automatique si elle est attendue et pas encore demandée pour cette période."""
    if not conf.get("auto"):
        return None
    try:
        o = opt.clean(conf.get("options"))
    except ValueError as exc:
        log(f"✘ Radar : réglages de l'envoi automatique illisibles ({exc})")
        return None
    if not opt.due(o, now) or not (conf.get("recipients") or "").strip():
        return None
    a, b = (d.date().isoformat() for d in opt.bounds(o, now))
    key = f"{o['period']}:{a}:{b}"
    if db.get(f"radar_editions?select=id&auto_key=eq.{quote(key)}"):
        return None
    row = {"origin": "auto", "auto_key": key, "options": o, "recipients": conf["recipients"], "created_by": conf.get("updated_by")}
    db.call("POST", "radar_editions?on_conflict=auto_key", row, prefer="resolution=ignore-duplicates,return=minimal")
    log(f"  Radar : édition automatique du {a} au {b} ajoutée à la file")
    return key


def waiting(db, limit=3):
    return db.get(f"radar_editions?select=*&status=in.(queued,to_send)&order=created_at.asc&limit={limit}")


def previous(db, row, series):
    """Dernière édition réussie de la même série (mêmes thème, zones, langue, format) : son identifiant, ou None."""
    got = db.get(f"radar_editions?select=id&status=in.(ready,sent,to_send)&series=eq.{quote(series, safe='')}&id=neq.{row['id']}"
                 "&order=period_to.desc&limit=1")
    return got[0]["id"] if got else None


def held(edition):
    """Motif pour ne pas envoyer seul : « empty » (aucune région rédigée), « gaps:N » (trop de lacunes), sinon None."""
    regs = edition["regions"]
    gaps = sum(1 for r in regs if r.get("coverage") == "gap")
    if gaps == len(regs):
        return "empty"
    return f"gaps:{gaps}" if gaps / len(regs) > MAX_GAP_SHARE else None


def failure(note, now=None):
    return {"status": "failed", "note": str(note)[:480], "done_at": _iso(now or datetime.now(timezone.utc)), "recipients": None}


def now_iso():
    return _iso(datetime.now(timezone.utc))
