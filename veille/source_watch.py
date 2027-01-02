"""Veille des sources (v0.78, plan qualité P0 n° 4) : repère les sources muettes ou cassées, sans attendre qu'on s'en aperçoive.

À chaque collecte, pour chaque source activée de config/sources.json (état dans data/store.json → status) :
  - `track` note la première tentative suivie, les jours où la source a produit au moins un élément (60 derniers jours)
    et la date du dernier élément produit ;
  - `assess` classe la source dans l'un de ces états, ou ne dit rien si tout va bien :
      config   identifiants manquants (clé gratuite à créer, variable d'environnement absente) ;
      never    n'a jamais réussi depuis le début du suivi (plus de 24 h) : adresse morte, format changé, robots.txt… ;
      failing  a déjà réussi, mais plus aucun succès depuis 3 jours ou plus ;
      empty    répond, mais n'a jamais rien produit depuis 3 jours ou plus : flux vide, lecture cassée ;
      silent   produisait, et n'a plus rien produit depuis 3 jours, ou depuis 3 fois son intervalle habituel si elle
               ne produit que certains jours (alertes de cyclones, de tsunamis) : la source rare n'est pas signalée à tort.
    Les sources d'alertes qui peuvent rester vides des semaines (cyclones hors saison, tsunamis, vigilances rouges :
    QUIET_OK ci-dessous) ne sont jamais signalées comme vides ou muettes, seulement en échec. La liste est ici et non
    dans config/sources.json : y ajouter une clé changerait la signature de la source et reconstruirait son historique ;
  - `indicators_health` fait de même pour les indicateurs structurels (FMI, Banque mondiale, BCE, PAM, HCR :
    data/indicators.json) : jamais chargés, ou plus mis à jour depuis 3 fois leur période (cas d'école : prix du
    PAM jamais chargés faute d'identifiant HDX HAPI).
Le résultat est publié dans data.js (`sources_watch`, et `watch` dans chaque ligne de `status`), affiché en tête de
« État des sources », et envoyé à Stef chaque lundi (à partir de 7 h UTC, une fois par semaine ISO) sur les canaux des
alertes (Telegram, e-mail), avec le bilan du foresight. La séance autonome suivante répare la source ou la désactive avec
un motif (`"enabled": false` et `"_disabled"` dans config/sources.json), voir doc/A_FAIRE_CLAUDE.md.
"""
import math
from datetime import timedelta

from .model import parse_iso

SILENT_DAYS = 3        # muette ou en échec depuis 3 jours : signalée
NEVER_HOURS = 24       # délai de grâce avant de dire qu'une nouvelle source n'a jamais réussi
HISTORY_DAYS = 60      # jours de production gardés pour estimer le rythme habituel d'une source
GAP_FACTOR = 3         # une source rare est muette après 3 fois son intervalle habituel entre deux jours productifs
ORDER = {"never": 0, "failing": 1, "empty": 2, "silent": 3, "config": 4}
LABELS = {"config": "identifiants manquants", "never": "n'a jamais réussi", "failing": "en échec",
          "empty": "n'a jamais rien produit", "silent": "muette"}
QUIET_OK = {"prefectures", "sigmet_cendres", "uk_floods", "de_mowas", "nl_alert", "alertswiss", "nhc_atlantic", "nhc_epac", "nhc_cpac", "jtwc", "tsunami_ptwc", "tsunami_ntwc", "vigicrues", "inmet", "bison_fute",
            "recaap_alerts", "faa_restrictions", "geonet", "copernicus_ems", "easa_czib", "easa_czib_rss",
            "cccs_alerts", "hkcert_bulletins"}   # v0.200 : filtrées sur les alertes rares (exploitation active)
INDICATORS = {"imf": "FMI (croissance, inflation)", "wgi": "Banque mondiale (gouvernance)", "ecb": "BCE (taux souverains)",
              "wfp": "PAM (prix des marchés, HDX HAPI)", "unhcr": "HCR (réfugiés, HDX HAPI)"}


def _day(dt):
    return dt.strftime("%Y-%m-%d")


def track(status, count, now, ok=True):
    """Met à jour le suivi d'une source après une tentative (réussie si `ok`) ; `count` = éléments produits."""
    status.setdefault("first_attempt", now.isoformat())
    if ok and count:
        status["last_nonempty"] = now.isoformat()
        days = [d for d in status.get("produced_days") or [] if d >= _day(now - timedelta(days=HISTORY_DAYS))]
        if _day(now) not in days:
            days.append(_day(now))
        status["produced_days"] = days[-HISTORY_DAYS:]
    return status


def _days_since(iso, now):
    return (now - parse_iso(iso)).total_seconds() / 86400


def silent_after(status, now):
    """Nombre de jours sans production au-delà duquel la source est dite muette (au moins SILENT_DAYS)."""
    days = status.get("produced_days") or []
    if not days:
        return SILENT_DAYS
    start = max(parse_iso(status["first_attempt"]) if status.get("first_attempt") else now - timedelta(days=HISTORY_DAYS),
                now - timedelta(days=HISTORY_DAYS))
    end = parse_iso(status["last_nonempty"]) if status.get("last_nonempty") else now
    window = max(1.0, (end - start).total_seconds() / 86400)   # le silence en cours n'allonge pas le rythme habituel
    gap = window / len(days)                      # intervalle moyen entre deux jours productifs
    return max(SILENT_DAYS, math.ceil(GAP_FACTOR * gap))


def assess(status, now):
    """État anormal d'une source ({"state", "days", "reason"}), ou None si elle va bien ou si c'est trop tôt pour juger."""
    first = status.get("first_attempt")
    if not first:
        return None
    error = status.get("error") or ""
    if error.startswith("Identifiants manquants"):
        return {"state": "config", "days": None, "reason": error[:200]}
    last_ok = status.get("last_success")
    if not last_ok:
        age = _days_since(first, now)
        if age * 24 < NEVER_HOURS:
            return None
        return {"state": "never", "days": int(age),
                "reason": f"aucun succès depuis le début du suivi ({int(age)} j)" + (f" : {error[:160]}" if error else "")}
    since_ok = _days_since(last_ok, now)
    if since_ok >= SILENT_DAYS:
        return {"state": "failing", "days": int(since_ok),
                "reason": f"aucun succès depuis {int(since_ok)} j" + (f" : {error[:160]}" if error else "")}
    if status.get("quiet_ok") or status.get("id") in QUIET_OK:
        return None
    last_item = status.get("last_nonempty")
    if not last_item:
        age = _days_since(first, now)
        if age < SILENT_DAYS:
            return None
        return {"state": "empty", "days": int(age),
                "reason": f"répond, mais aucun élément depuis le début du suivi ({int(age)} j) : flux vide ou lecture cassée"}
    quiet, limit = _days_since(last_item, now), silent_after(status, now)
    if quiet >= limit:
        rhythm = len(status.get("produced_days") or [])
        return {"state": "silent", "days": int(quiet),
                "reason": f"plus aucun élément depuis {int(quiet)} j alors qu'elle produisait ({rhythm} jour(s) productif(s) "
                          f"sur {HISTORY_DAYS} j ; seuil {limit} j)"}
    return None


def indicators_health(cache, now):
    """Indicateurs structurels jamais chargés, ou plus mis à jour depuis 3 fois leur période de rafraîchissement."""
    from .indicators import REFRESH_DAYS
    fetched, failed, out = cache.get("fetched") or {}, cache.get("failed") or {}, []
    for key, name in INDICATORS.items():
        last = fetched.get(key)
        if not last:
            out.append({"id": f"indicateurs:{key}", "name": f"Indicateurs – {name}", "state": "never", "days": None,
                        "reason": "jamais chargés" + (" (dernier échec le " + failed[key][:10] + ")" if failed.get(key) else "")})
            continue
        age, limit = _days_since(last, now), GAP_FACTOR * REFRESH_DAYS.get(key, 7)
        if age >= limit:
            out.append({"id": f"indicateurs:{key}", "name": f"Indicateurs – {name}", "state": "failing", "days": int(age),
                        "reason": f"pas de mise à jour depuis {int(age)} j (rafraîchis tous les {REFRESH_DAYS.get(key, 7)} j)"})
    return out


def apply(statuses, now, cache=None):
    """Ajoute `watch` à chaque ligne d'état concernée et renvoie la liste des problèmes, les plus graves d'abord."""
    out = []
    for st in statuses.values():
        w = assess(st, now)
        if w:
            st["watch"] = w
            out.append({"id": st.get("id"), "name": st.get("name") or st.get("id"), **w})
        else:
            st.pop("watch", None)
    if cache is not None:
        out += indicators_health(cache, now)
    return sorted(out, key=lambda p: (ORDER.get(p["state"], 9), -(p["days"] or 0), p["name"] or ""))


def summary(problems):
    """Phrase courte pour le journal : « 3 source(s) à réparer : 1 jamais réussie, 2 muettes »."""
    if not problems:
        return "toutes les sources répondent et produisent"
    counts = {}
    for p in problems:
        counts[p["state"]] = counts.get(p["state"], 0) + 1
    detail = ", ".join(f"{n} {LABELS[s]}" for s, n in sorted(counts.items(), key=lambda kv: ORDER.get(kv[0], 9)))
    return f"{len(problems)} source(s) à examiner : {detail}"


def weekly(state, problems, now, log, deliver=None, max_items=25):
    """Message du lundi à Stef (une fois par semaine ISO, à partir de 7 h UTC). Renvoie True si envoyé."""
    week = now.strftime("%G-W%V")
    if now.weekday() != 0 or now.hour < 7 or state.get("sources_semaine") == week or not problems:
        return False
    blocks = [summary(problems) + ". Chaque ligne : réparer la source (adresse, lecture) ou la désactiver avec un motif "
              "(« _disabled » dans config/sources.json) ; la séance autonome suivante s'en charge."]
    blocks += [f"• {p['name']} – {LABELS.get(p['state'], p['state'])} : {p['reason']}" for p in problems[:max_items]]
    if len(problems) > max_items:
        blocks.append(f"… et {len(problems) - max_items} autre(s) : voir « État des sources » sur la carte.")
    if deliver is None:
        from . import notify
        deliver = notify.deliver
    try:
        ok = deliver(f"Angor Intelligence – veille des sources, semaine {week}", blocks, {"telegram": True, "email": True}, log)
    except Exception as exc:
        log(f"  Veille des sources : message hebdomadaire non envoyé ({type(exc).__name__})")
        ok = False
    state["sources_semaine"] = week   # une seule tentative par semaine, même sans canal configuré
    return bool(ok)
