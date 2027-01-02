"""Suivi d'une pré-alerte après son envoi : toujours active, levée, ou de courte durée (v0.227, demande de Stef du 02/01).

Une pré-alerte envoyée restait « à surveiller » jusqu'à la fin de la période annoncée, même quand ses indices avaient disparu. À
chaque passage, le robot regarde si le scénario dépasse encore son seuil dans la zone annoncée, et écrit dans le signal
(evidence.suivi) :
  absent_depuis : premier passage sans la zone. Un seul passage ne prouve rien (source en retard) ;
  levee         : {"at", "heures"}, après LEVEE_MIN minutes d'absence. « at » est le premier passage sans la zone, « heures » la
                  durée depuis l'envoi. Moins de COURTE_H heures : « de courte durée » à l'affichage ;
  reprise       : date où les indices sont revenus après une levée (la levée est alors effacée).
Rien n'est écrit après la fin de la période annoncée : l'affichage dit « période terminée ». La levée ne change pas le statut du
signal (une reprise dans la même zone ne renvoie donc pas d'e-mail) et n'envoie aucun message ; le point du matin la signale.
"""
import json
from datetime import timedelta
from urllib.parse import quote

from .coordination_bilan import ZONE_KM, _dt, _iso, is_anticipation, window
from .geo import haversine_km

LEVEE_MIN = 50      # deux passages du robot
COURTE_H = 6


def _precise(z):
    return isinstance(z.get("lat"), (int, float)) and isinstance(z.get("lon"), (int, float))


def _pays(z):
    return set([z["country"]] if z.get("country") else z.get("countries") or [])


def meme_zone(a, b):
    """La zone actuelle est-elle celle de la pré-alerte ? Même règle que covers() du moteur, sans l'exception des indices locaux."""
    if _precise(a) and _precise(b):
        return haversine_km(a["lat"], a["lon"], b["lat"], b["lon"]) <= ZONE_KM
    return not _pays(a) or not _pays(b) or bool(_pays(a) & _pays(b))


def encore_active(sig, results):
    """True / False ; None si le scénario n'a pas été évalué (retiré, désactivé)."""
    ev = sig.get("evidence") or {}
    rs = [r for r in results or [] if r.get("code") == ev["pattern"] or (sig.get("family") and r.get("family") == sig["family"])]
    if not any(r.get("code") == ev["pattern"] for r in rs):
        return None
    annoncees = ev.get("zones") or [{"countries": ev.get("countries") or []}]
    return any(r.get("level") == "alert" and any((z.get("level") or "alert") == "alert" and any(meme_zone(a, z) for a in annoncees)
                                                 for z in r.get("zones") or [{}]) for r in rs)


def etape(suivi, active, created, now):
    """Nouveau suivi, ou None si rien ne change."""
    s = dict(suivi or {})
    if active:
        if "levee" in s:
            return {"reprise": _iso(now)}
        return {k: v for k, v in s.items() if k != "absent_depuis"} if "absent_depuis" in s else None
    if "levee" in s:
        return None
    vu = _dt(s.get("absent_depuis"))
    if vu is None:
        return {**s, "absent_depuis": _iso(now)}
    if now - vu < timedelta(minutes=LEVEE_MIN):
        return None
    return {"levee": {"at": _iso(vu), "heures": round(max(0.0, (vu - created).total_seconds() / 3600), 1)}}


def run_org(db, org, signals, results, now, log):
    """Met à jour les pré-alertes ouvertes dont la période court encore ; renvoie (levées, reprises) de ce passage."""
    levees = reprises = 0
    for s in signals or []:
        if s.get("status") not in ("new", "watch", "qualified") or not s.get("id") or not is_anticipation(s):
            continue
        created, (_, fin) = _dt(s.get("created_at")), window(s)
        if created is None or fin is None or now >= fin or now - created < timedelta(minutes=20):
            continue
        active = encore_active(s, results)
        if active is None:
            continue
        neuf = etape(s["evidence"].get("suivi"), active, created, now)
        if neuf is None:
            continue
        ev = json.loads(json.dumps(s["evidence"]))
        ev["suivi"] = neuf
        try:
            db.patch(f"ops_signals?id=eq.{quote(str(s['id']))}", {"evidence": ev})
        except Exception as exc:
            log(f"  Coordination « {org['name']} » : suivi des pré-alertes arrêté ({type(exc).__name__})")
            break
        s["evidence"] = ev
        levees += "levee" in neuf
        reprises += "reprise" in neuf and "levee" not in neuf
    if levees or reprises:
        log(f"  Coordination « {org['name']} » : {levees} pré-alerte(s) levée(s), {reprises} reprise(s)")
    return levees, reprises


def phrase(sig, lang="fr"):
    """« levée au bout de 3 h » pour le point du matin ; "" si la pré-alerte court toujours."""
    L = ((sig.get("evidence") or {}).get("suivi") or {}).get("levee")
    if not L:
        return ""
    h = L.get("heures") or 0
    duree = "moins d'une heure" if h < 1 and lang == "fr" else "less than an hour" if h < 1 else f"{round(h)} h"
    return f"levée au bout de {duree}" if lang == "fr" else f"lifted after {duree}"
