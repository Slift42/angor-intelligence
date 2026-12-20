"""Alertes de sécurité des ambassades des États-Unis (v0.159) : manifestations, menaces, couvre-feux, épidémies, pays
par pays.

Chaque ambassade publie ses « Security Alert », « Demonstration Alert » et « Health Alert » dans un flux RSS public
(`https://<pays>.usembassy.gov/category/alert/feed/`, contenu du gouvernement des États-Unis, domaine public). Ce sont des
messages courts, datés, souvent publiés avant l'événement (manifestation annoncée, menace signalée) : une source
officielle de sûreté sur le terrain, au-delà des catastrophes naturelles.

Options (config/sources.json) :
  "posts"    : {ISO2: hôte} – ambassades lues (ex. {"NG": "ng.usembassy.gov"})
  "per_run"  : nombre d'ambassades lues par collecte (rotation, défaut 15) ; toutes sont relues en quelques heures
  "category_words", "severity", "severity_words", "drop", "max_age_days" : comme official_rss
Une ambassade dont le flux échoue 3 fois de suite est mise de côté 7 jours (journal), sans bloquer les autres.
Titre, lien et résumé court uniquement ; robots.txt respecté (http.get robots=True).
"""
from datetime import timedelta

from ..model import parse_iso, to_iso
from . import official_rss

KIND = "events"
SOURCE = "US Embassy"
FEED = "https://{host}/category/alert/feed/"


def _rotation(cfg, state):
    posts = sorted((cfg.get("posts") or {}).items())
    if not posts:
        return []
    per_run = min(int(cfg.get("per_run", 15)), len(posts))
    start = int(state.get("embassy_cursor", 0)) % len(posts)
    state["embassy_cursor"] = (start + per_run) % len(posts)
    return [posts[(start + i) % len(posts)] for i in range(per_run)]


def fetch(cfg, ctx):
    fails = ctx.state.setdefault("embassy_fails", {})
    out, done, skipped, errors = [], 0, 0, []
    for iso, host in _rotation(cfg, ctx.state):
        f = fails.get(iso) or {}
        until = parse_iso(f["until"]) if f.get("until") else None
        if until and until > ctx.now:
            skipped += 1
            continue
        sub = dict(cfg, id=f"{cfg['id']}-{iso.lower()}", url=FEED.format(host=host), country=iso,
                   source=cfg.get("source", SOURCE))
        try:
            out += official_rss.fetch(sub, ctx)
            fails.pop(iso, None)
            done += 1
        except Exception as e:  # une ambassade en panne ne bloque pas les autres
            n = int(f.get("n", 0)) + 1
            fails[iso] = {"n": n, "until": to_iso(ctx.now + timedelta(days=7)) if n >= 3 else None}
            errors.append(f"{iso} ({type(e).__name__})")
    ctx.log(f"  Ambassades des États-Unis : {done} flux lus, {len(out)} alerte(s)"
            + (f", {skipped} mise(s) de côté" if skipped else "") + (f", échecs : {', '.join(errors)}" if errors else ""))
    if errors and not done and not skipped:
        raise RuntimeError("aucun flux d'ambassade lisible : " + ", ".join(errors))
    return out
