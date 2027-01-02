"""Angor Intelligence – collecte des sources et mise à jour de la carte.

Usage :
    python collecte.py              → collecte toutes les sources activées
    python collecte.py --only usgs gdacs
    python collecte.py --list       → liste les sources et leur état
    python collecte.py --profiles   → force la mise à jour des profils pays (sinon : 1 fois par semaine)
    python collecte.py --no-profiles

Ensuite, ouvrez docs/index.html dans votre navigateur.
"""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from datetime import datetime, timedelta, timezone

from veille import (__version__, accounts, agenda, ai, analyste, analytics, apport, avis_journal, bilan_humain, brief_mail, chains, config, coordination, corroborate, country_detail, couverture, licences, crises, early_warning, enrich, fait, greves, foresight, geoloc, indicators, jeu_test, legal, notify, portee, providers, qualite_fiches, robots,
                    hotspots, practical, press, profiles, reports, traduction, transport,
                    publish, pulse, quality, relecture, risk, risk_history, seuils, alertes_sites, source_watch, terrain, triage, vault, webhooks, titres)
from veille.connectors import REGISTRY, Context, alertes_officielles, bison_fute, ioda
from veille.dedupe import dedupe
from veille.geo import Countries, distance_to
from veille.http import AuthMissing
from veille.model import now_iso, parse_iso, taxonomy, to_iso


def log(msg):
    print(config.redact(msg), flush=True)   # v0.31 : jamais de secret dans le journal GitHub (public)


def id_prefix(src):
    """Préfixe des identifiants produits par une source (pour reconstruire son historique)."""
    return {"usgs": "usgs-", "gdacs": "gdacs-", "eonet": "eonet-", "gdelt_events": "gdelt-",
            "who_don": "who-", "rss": f"rss-{src['id']}-", "jsonapi": f"{src['id']}-",
            "acled": "acled-", "gnews": "gnews-", "cap_carte": "capmonde-"}.get(src["type"], f"{src['id']}-")


def config_signature(src):
    return hashlib.sha1(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def site_alerts(events, sites, min_severity):
    """Événements situés dans le rayon de vigilance d'un site ou le long d'un trajet surveillé."""
    hits = []
    for site in sites:
        for ev in events:
            if ev["severity"] < site.get("min_severity", min_severity) or ev.get("confidence") == "low":
                continue
            if site.get("kind") == "poi" and site.get("categories") and ev.get("category") not in site["categories"]:
                continue   # v0.67 : un point d'intérêt ne suit que les types de risques cochés
            d = distance_to(site, ev["lat"], ev["lon"])
            inside = portee.covers_target(ev, site)   # v0.201 : site dans la zone d'action de l'aléa, même loin de son centre
            if d <= site.get("radius_km", 50) or inside:
                hits.append({**({"in_reach": True} if inside else {}),
                             "site": site["name"], "kind": site.get("kind", "site"), "event": ev["id"],
                             "distance_km": round(d, 1), "severity": ev["severity"], "title": ev["title"]})
    return sorted(hits, key=lambda h: (-h["severity"], h["distance_km"]))


def coverage(sources, store):
    """Volume réel de sources surveillées : flux et API, médias de référence, canaux Telegram, producteurs de rapports."""
    on = [s for s in sources if s.get("enabled")]
    tg = sum(len(s.get("channels") or []) for s in on if s["type"] == "telegram")
    feeds = sum(1 for s in on if s["type"] not in ("telegram", "outlets", "gnews"))
    cat = (config.load_json("press_outlets.json", {}) or {}).get("countries") or {}
    outlets = sum(len(v) for v in cat.values())
    rep = [f for f in ((config.load_json("reports.json", {}) or {}).get("feeds") or []) if f.get("enabled", True)]
    ok = sum(1 for st in store["status"].values() if st.get("ok"))
    return {"feeds": feeds, "outlets": outlets, "telegram": tg, "report_feeds": len(rep), "countries": len(cat),
            "total": feeds + outlets + tg + len(rep), "ok": ok, "checked": len(store["status"])}


def prefetch_feeds(sources, store, args, now, log, workers=8):
    """Télécharge en parallèle les flux RSS / Atom (une centaine) : la collecte reste sous quelques minutes."""
    from concurrent.futures import ThreadPoolExecutor
    from veille import http
    urls = []
    for src in sources:
        if not src.get("enabled") or src.get("type") not in ("rss", "official_rss") or src.get("auth") \
                or (args.only and src["id"] not in args.only):
            continue
        st = store["status"].get(src["id"], {})
        if st.get("fail_streak", 0) >= 3 and st.get("last_attempt") and \
                (now - parse_iso(st["last_attempt"])).total_seconds() < 86400:
            continue
        urls.append(src["url"])
    out = {}

    def one(url):
        try:
            return url, http.get(url, retries=1, timeout=25, robots=True)
        except Exception as exc:  # l'erreur est rejouée par le connecteur, comme sans préchargement
            return url, exc
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for url, res in pool.map(one, sorted(set(urls))):
            out[url] = res
    if urls:
        log(f"  Flux RSS préchargés : {len(out)} en {time.time() - t0:.0f} s")
    return out


def outlets_health(store):
    """Médias de référence suivis et « médias muets » (jamais trouvés après 30 requêtes : domaine à vérifier), v0.25."""
    from veille.connectors import outlets
    stats = (store.get("state") or {}).get("outlet_stats") or {}
    if not stats:
        return None
    cat = (config.load_json("press_outlets.json", {}) or {}).get("countries") or {}
    live = sum(1 for st in stats.values() if st.get("hits"))
    from veille.connectors import outlet_feeds
    return {"tracked": len(stats), "live": live, "muted": outlets.muted(stats, cat)[:60],
            "direct": outlet_feeds.summary(store.get("state"), cat)}


def with_context(n):
    """Article du Fil : motif « contexte » recalculé (articles déjà en mémoire avant la v0.23, règles mises à jour)."""
    if n.get("category") and str(n.get("id", "")).startswith("press-"):
        ctx = press.context(n["title"], n["category"])
        if ctx != n.get("context"):
            n = dict(n)
            if ctx:
                n["context"] = ctx
            else:
                n.pop("context", None)
    return n


PAUSES_S = {3: 3600, 4: 3 * 3600, 5: 6 * 3600}   # au-delà : 24 h


def pause_seconds(streak, error=None):
    """Durée de pause d'une source après `streak` échecs de suite (0 : pas de pause)."""
    if streak < 3:
        return 0
    if error and "RobotsDisallowed" in error:
        return 86400   # interdit par le site : inutile de réessayer souvent
    return PAUSES_S.get(streak, 86400)


def _safe_hotspots(events, store, now):
    try:
        return hotspots.compute(events, store["state"], now, Path(__file__).resolve().parent / "data")
    except Exception as exc:   # jamais bloquant
        print(f"  Points chauds : sautés ({type(exc).__name__}: {exc})")
        return []


def _safe_jeu_test(store, now):
    try:
        return jeu_test.run(store["state"], now, log)
    except Exception as exc:   # jamais bloquant
        log(f"  Jeu de test : sauté ({type(exc).__name__}: {exc})")
        return None


CHAINS_DEADLINE_MIN = 14   # v0.95 : au-delà, les chaînes de risque sont reportées au passage suivant


def main():
    try:  # console Windows : ne jamais planter sur un caractère spécial
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    parser = argparse.ArgumentParser(description="Collecte de la veille sûreté")
    parser.add_argument("--only", nargs="*", help="identifiants des sources à collecter")
    parser.add_argument("--list", action="store_true", help="lister les sources")
    parser.add_argument("--profiles", action="store_true", help="forcer la mise à jour des profils pays")
    parser.add_argument("--no-profiles", action="store_true", help="ne pas mettre à jour les profils pays")
    args = parser.parse_args()

    config.load_dotenv()
    sources = config.load_json("sources.json")["sources"]
    settings = config.load_json("settings.json", {})
    # v0.94 : mode commercial (settings.commercial_mode) : sources sans licence commerciale coupées (doc/REGISTRE_LICENCES.md)
    blocked = licences.cut(sources, settings, log)
    sources = [{**s, "enabled": False} if s["id"] in blocked else s for s in sources]
    # vos vrais sites vont dans config/sites.local.json (jamais envoyé sur GitHub)
    site_cfg = config.load_json("sites.local.json") or config.load_json("sites.json", {"sites": []})
    if os.environ.get("SITES_JSON"):  # en ligne : vrais sites fournis par un Secret GitHub, jamais publiés
        site_cfg = json.loads(os.environ["SITES_JSON"])
    sites = site_cfg.get("sites", [])
    # trajets surveillés (corridors) : traités comme des sites en forme de ligne (« points » + zone tampon)
    corridors = [{**c, "kind": "corridor", "radius_km": c.get("buffer_km", 25)}
                 for c in site_cfg.get("corridors", []) if len(c.get("points") or []) >= 2]

    if args.list:
        for s in sources:
            flag = "ON " if s.get("enabled") else "off"
            log(f"[{flag}] {s['id']:<22} {s['type']:<15} {s.get('name', '')}")
        return 0

    vault.restore()  # en ligne : profils pays conservés d'une collecte à l'autre (coffre des données réservées)
    now = datetime.now(timezone.utc)
    countries = Countries()
    store = publish.load_store()
    product = settings.get("product_name", "Angor Intelligence")
    log(f"{product} {__version__} – collecte du {now:%d/%m/%Y %H:%M} UTC")

    new_events = []
    ctx = Context(countries, store["state"], log, now)
    ctx.advisories = {v["name"]: v["data"] for v in store["advisories"].values()}
    robots.configure(sources, store["state"])   # v0.28 : robots.txt respecté par les flux, médias et pages lus
    if robots.EXEMPT:
        log(f"  robots.txt : exemption temporaire pour {', '.join(sorted(robots.EXEMPT))} (voir config/sources.json)")
    ctx.prefetch = prefetch_feeds(sources, store, args, now, log)
    for src in sources:
        if not src.get("enabled") or (args.only and src["id"] not in args.only):
            continue
        module = REGISTRY.get(src["type"])
        # Réglages modifiés depuis la dernière collecte → on reconstruit l'historique de cette source
        sigs = store["state"].setdefault("config_signatures", {})
        sig = config_signature(src)
        prefix = id_prefix(src)
        if sigs.get(src["id"]) != sig and any(k.startswith(prefix) for k in store["events"]):
            log(f"  {src['id']} : réglages modifiés, historique reconstruit")
            ctx.purge.append(prefix)
            if src["type"] == "gdelt_events":
                store["state"].pop("gdelt_last", None)
        sigs[src["id"]] = sig
        status = store["status"].get(src["id"], {})
        # une source qui échoue 3 fois de suite est mise en pause, de plus en plus longtemps (1 h, 3 h, 6 h, puis 24 h ;
        # 24 h d'emblée si son robots.txt l'interdit) : ménage les serveurs sans perdre une journée de vigilances
        # pour une coupure de quelques minutes (Vigicrues, GDACS, 01/12/2026)
        streak = status.get("fail_streak", 0)
        pause_s = pause_seconds(streak, status.get("error"))
        if pause_s and status.get("last_attempt") and (now - parse_iso(status["last_attempt"])).total_seconds() < pause_s:
            status["paused"] = True
            store["status"][src["id"]] = status
            log(f"… {src['id']:<22} en pause ({streak} échecs consécutifs) – nouvel essai d'ici {pause_s // 3600} h")
            continue
        status["paused"] = False
        status.update({"id": src["id"], "name": src.get("name", src["id"]), "type": src["type"],
                       "kind": getattr(module, "KIND", "?"), "license": src.get("license", ""),
                       "last_attempt": now_iso()})
        if src.get("robots_exempt"):
            status["robots_exempt"] = src["robots_exempt"]
        else:
            status.pop("robots_exempt", None)
        t0 = time.time()
        try:
            if module is None:
                raise ValueError(f"type de connecteur inconnu : {src['type']}")
            before = len(ctx.news) + len(ctx.press) + len(ctx.econ)
            result = module.fetch(src, ctx)
            if module.KIND == "advisories":
                store["advisories"][src["id"]] = {"name": src.get("name", src["id"]), "data": result,
                                                  "updated": now_iso()}
                ctx.advisories[src.get("name", src["id"])] = result
                count = len(result)
            else:
                new_events.extend(result)
                count = len(result) + len(ctx.news) + len(ctx.press) + len(ctx.econ) - before
            status.update({"ok": True, "count": count, "error": None, "last_success": now_iso(), "fail_streak": 0})
            source_watch.track(status, count, now)   # v0.78 : jours productifs, pour repérer les sources muettes
            log(f"✔ {src['id']:<22} {count:>5} élément(s)  ({time.time() - t0:.1f} s)")
        except AuthMissing as exc:
            status.update({"ok": False, "count": 0, "error": f"Identifiants manquants : {exc}"})
            source_watch.track(status, 0, now, ok=False)
            log(f"– {src['id']:<22} ignorée : identifiants manquants ({exc})")
        except Exception as exc:  # une source en panne ne bloque jamais les autres
            status.update({"ok": False, "count": 0, "error": config.redact(f"{type(exc).__name__}: {exc}")[:300],
                           "fail_streak": status.get("fail_streak", 0) + 1})
            source_watch.track(status, 0, now, ok=False)
            log(f"✘ {src['id']:<22} ERREUR : {type(exc).__name__}: {exc}")
        status["duration_s"] = round(time.time() - t0, 1)
        store["status"][src["id"]] = status

    enabled_ids = {s["id"] for s in sources if s.get("enabled")}
    store["status"] = {k: v for k, v in store["status"].items() if k in enabled_ids}
    store["advisories"] = {k: v for k, v in store["advisories"].items() if k in enabled_ids}

    # Presse (flux RSS + Google News) : classement, géolocalisation, veille économique
    for it in ctx.press:   # v0.210 : publicité, émojis et formules de canal retirés avant toute lecture
        it["title"], it["snippet"] = fait.clean(it["title"]), fait.clean(it.get("snippet"))
    ctx.press = [it for it in ctx.press if len(it["title"]) >= 12]
    ctx.press = apport.filtrer(ctx.press, store["state"], now, log)   # v0.226 : médias au repos, non lus par l'IA
    ai_results = ai.analyze(ctx.press, store, settings, log, now)
    press_events, press_news, econ = press.build(ctx.press, ctx.econ, countries, log, now, ai_results)
    new_events.extend(press_events)

    # Contrôle d'entrée A PRIORI (v0.24) : chaque nouveauté reçoit un verdict avant d'entrer en mémoire et sur la carte.
    # GDELT : le titre réel de l'article est lu d'abord (sans lui, l'événement reste en attente, hors carte).
    fetch_budget = settings.get("headline_fetch_per_run", 150)
    fetch_budget -= enrich.add_headlines(new_events, store["headlines"], log, max_fetch=fetch_budget)
    verified = analyste.merge(quality.load_verified(), analyste.remote(settings, log=log), log)   # v0.92 : + décisions en ligne
    fait.run(new_events, press.gazetteer(countries, log), now, lambda *_: None)
    new_counts = triage.check(new_events, now, verified)
    if new_events:
        log(f"  Contrôle d'entrée : {len(new_events)} nouveauté(s) – {triage.summary(new_counts)}")
    alarm_list = triage.alarms(new_events)
    for a in alarm_list:
        log(f"✘ Contrôle d'entrée : {a} – flux devenu hors sujet ou règle trop stricte, à revoir")
    new_events = [e for e in new_events if e["triage"]["status"] != "invalid"]   # fiche inutilisable : pas en mémoire

    store["events"] = {k: v for k, v in store["events"].items() if not ioda.noise(v)}   # v0.179 : coupures sous le nouveau seuil
    for prefix in ctx.purge:
        store["events"] = {k: v for k, v in store["events"].items() if not k.startswith(prefix)}
    publish.merge(store, new_events, ctx.news + press_news, now, settings.get("retention_days", 95),
                  new_econ=econ)
    store["events"] = bison_fute.fold(store["events"])   # v0.184 : une fiche par situation routière
    if fetch_budget > 0:   # détections GDELT plus anciennes encore en attente de leur titre d'article
        enrich.add_headlines(list(store["events"].values()), store["headlines"], log, max_fetch=fetch_budget)
    # langue des titres de presse déjà en mémoire (traduction dans la plateforme) et précision des lieux
    for ev in store["events"].values():
        if not ev.get("lang") and "press" in (ev.get("tags") or []):
            ev["lang"] = press.guess_lang(ev.get("title", ""))
    press.refine_regional(list(store["events"].values()), countries, log)
    # Contrôle PERMANENT : toute la mémoire repasse le contrôle à chaque collecte (règles améliorées, titre d'article lu
    # depuis, décision de l'analyste) ; seuls les verdicts « ok » vont plus loin, et ce AVANT le regroupement des
    # doublons (un titre refusé ne peut pas servir de base à une fiche fusionnée), les alertes et les indices.
    stored = list(store["events"].values())
    fait.run(stored, press.gazetteer(countries, log), now, log)   # v0.210 : le fait, pas celui qui en parle
    all_counts = triage.check(stored, now, verified)
    fait.attach(stored, log)
    candidates = triage.on_map(stored)
    geo_quality = geoloc.run(candidates, store["state"], now, log)   # v0.99 : part des incidents placés au pays seul
    log(f"  Contrôle permanent : {len(stored)} fiche(s) en mémoire – {triage.summary(all_counts)}")
    triage.journal(store, now, new_counts, all_counts, stored, alarm_list)
    log(f"  Seconde lecture des rejets : {store['state']['triage']['second']} fiche(s) repêchée(s) (IA et règles d'accord sur la traduction)")
    all_events = dedupe(candidates)
    merged = sum(len(e.get("merged") or []) for e in all_events)
    if merged:
        log(f"  Doublons : {merged} fiche(s) rattachée(s) à un même événement (sources, jours ou lieux différents)")
    # recoupement (v0.25) : sources indépendantes, confirmation par les capteurs officiels, démentis
    context_items = [n for n in store["news"].values() if with_context(n).get("context")] + \
        [e for e in stored if (e.get("triage") or {}).get("status") == "context"]
    all_events = corroborate.run(all_events, context_items, log)
    try:   # v0.101 (P0 n° 11) : seconde lecture par l'IA des fiches graves non recoupées (gravité et lieu corrigés)
        relecture.run(all_events, store, settings, now, log, verified, press.gazetteer(countries, log))
    except Exception as exc:   # jamais bloquant
        log(f"  Seconde lecture : sautée ({type(exc).__name__}: {exc})")
    spared = triage.degraded(all_events, store["state"])
    if store["state"].get("ai_down"):
        log(f"  Alertes sans IA : {spared} fiche(s) de presse recoupée(s) et concrète(s) peuvent encore alerter")
    # validations de l'analyste (config/verified.json) + cotation de l'Amirauté sur chaque incident
    source_quality = quality.learn(store, all_events, verified)  # sources souvent infirmées : lettre abaissée
    # v0.71 : pondération apprise sans l'analyste (recoupements, démentis), poids dans la note de risque des pays
    source_quality = quality.merge_tables(source_quality, quality.learn_auto(all_events, now, verified))
    all_events = quality.filter_and_rate(all_events, verified)
    terrain.apply(all_events, terrain.remote(settings, now, log=log), log)   # v0.228 : « confirmez-vous ? » aux prestataires
    all_events.sort(key=lambda e: e["date"], reverse=True)
    try:   # v0.226 : ce que chaque média apporte (page « Fiabilité »), jamais bloquant
        source_value = apport.run(stored, all_events, store["state"], now, log)
    except Exception as exc:
        source_value = None
        log(f"  Apport des sources : sauté ({type(exc).__name__}: {exc})")
    # 30 derniers jours dans data.js (chargement rapide) ; au-delà, archives mensuelles chargées à la demande
    map_limit = to_iso(now - timedelta(days=settings.get("map_days", 30)))
    events = [e for e in all_events if e["date"] >= map_limit]
    # v0.185 : chaque incident et chaque article en français ET en anglais, avant les crises, les alertes et les e-mails
    tr = traduction.Translator(store, settings, now, log)
    try:
        traduction.events(tr, events, store["news"].values())
    except Exception as exc:   # jamais bloquant : les textes d'origine restent
        log(f"✘ traduction : {type(exc).__name__}: {exc}")
    try:   # v0.203 : bilan humain chiffré, source par source (après la traduction, qui aide à lire les titres)
        bilan_humain.run(all_events, log)
    except Exception as exc:   # jamais bloquant : les fiches restent sans bilan
        log(f"✘ bilans humains : {type(exc).__name__}: {exc}")
    reach_table = None
    try:   # v0.201 : rayon d'action de chaque aléa naturel, corrigé par les dégâts recensés ensuite
        reach_table = portee.run(all_events, store["state"], now, log)
    except Exception as exc:   # jamais bloquant : les fiches restent sans rayon
        log(f"✘ rayon d'action : {type(exc).__name__}: {exc}")
    fiches_quality = qualite_fiches.run(all_events, store["state"], now, log)   # v0.208 : recoupement et bilans, jour par jour
    events = titres.publish(events, log)   # v0.210 : titres analytiques ; copies, les règles lisent toujours les mots d'origine
    archives = publish.write_archives(titres.publish([e for e in all_events if e["date"] < map_limit], lambda *_: None))

    if not args.no_profiles and (args.profiles or profiles.is_stale(now)):
        try:
            profiles.build(countries, log, now)
        except Exception as exc:
            log(f"✘ profils pays : {type(exc).__name__}: {exc}")

    if not args.no_profiles:
        try:
            practical.update(countries, store, log, per_run=settings.get("practical_per_run", 25))
        except Exception as exc:
            log(f"✘ infos pratiques : {type(exc).__name__}: {exc}")

    advisories = {v["name"]: v["data"] for v in store["advisories"].values()}
    country_risk = risk.compute(all_events, advisories, now, config.load_json("risk.json", {}))
    transport.attach(country_risk, store["state"])   # v0.39 : avis aériens (EASA) et maritimes (MARAD), fiche pays
    risk_history.update(store, country_risk, now, log)   # instantanés datés (carte des risques, n° 90)
    watched = sites + corridors
    alerts = site_alerts(events, watched, settings.get("site_alert_min_severity", 2))
    alertes_officielles.corroborer(store["state"], all_events, now, log)   # v0.233 : alertes israéliennes, seulement si une autre source confirme
    avis_journal.relever(country_risk, store["state"], now, log)   # v0.231 : changements de niveau, datés à la minute
    avis_gaps = avis_journal.ecarts(country_risk, store["state"], now, log)
    pulse_idx = pulse.compute(all_events, country_risk, store, now)
    pulse.explain(pulse_idx, events, store, settings, now, log, countries)
    crisis_list = crises.build(events, now, store=store, settings=settings, log=log, countries=countries)
    try:
        agenda_events = traduction.calendar(tr, agenda.update(countries, store, settings, log, now) if not args.no_profiles else [])
    except Exception as exc:
        agenda_events = []
        log(f"✘ agenda : {type(exc).__name__}: {exc}")
    # rapports de fond (think tanks, OI, ONG) : toutes les 3 heures
    last = store["state"].get("reports_last", "")
    due = not last or (now - parse_iso(last)).total_seconds() > 3 * 3600
    if not args.no_profiles:
        try:
            reports.update(store, countries, log, now, fetch=due)  # fichier réécrit à chaque collecte
            if due:
                store["state"]["reports_last"] = now_iso()
        except Exception as exc:
            log(f"✘ rapports : {type(exc).__name__}: {exc}")
    # anticipation (v0.27) : alerte précoce par subdivision (monde, incrémental), indicateurs structurels par pays,
    # puis tendances de risques par région et par pays, reliées aux subdivisions les plus exposées
    ew_out = ind = None
    try:
        ew_out = early_warning.update(store, countries, all_events, settings, log, now, fetch=not args.no_profiles)
    except Exception as exc:
        log(f"✘ alerte précoce : {type(exc).__name__}: {exc}")
    if not args.no_profiles:
        try:
            ind = indicators.update(countries, log, now)
        except Exception as exc:
            log(f"✘ indicateurs structurels : {type(exc).__name__}: {exc}")
    else:
        ind = indicators.assemble(indicators.load_cache())
    try:
        foresight.update(store, all_events, log, now, ew=ew_out, ind=ind)
    except Exception as exc:
        log(f"✘ tendances de risques : {type(exc).__name__}: {exc}")

    # fiches pays détaillées (villes, aéroports, secours, santé, conseils FCDO) pour le rapport pays
    if not args.no_profiles:
        try:
            country_detail.build(all_events, countries, now, log)
        except Exception as exc:
            log(f"✘ fiches pays détaillées : {type(exc).__name__}: {exc}")

    # veille des sources (v0.78) : jamais réussies, en échec, vides ou muettes depuis 3 jours → « État des sources »
    try:
        sources_watch = source_watch.apply(store["status"], now, indicators.load_cache())
        log(f"  Veille des sources : {source_watch.summary(sources_watch)}")
    except Exception as exc:
        sources_watch = []
        log(f"✘ veille des sources : {type(exc).__name__}: {exc}")

    # En ligne (GitHub Pages), la localisation de vos sites ne doit jamais être publiée.
    public = os.environ.get("VS_PUBLIC") == "1" or not settings.get("publish_sites", True)
    payload = {
        "generated": now_iso(), "version": __version__, "taxonomy": taxonomy(),
        "events": events, "countries": country_risk,
        "news": sorted((with_context(n) for n in store["news"].values()
                        if not (n.get("category") and press.not_incident(n["title"], n["category"]))),
                       key=lambda n: n["date"], reverse=True),
        "status": [{k: v for k, v in st.items() if k != "produced_days"} for st in store["status"].values()],
        "coverage": coverage(sources, store),
        "sources_watch": sources_watch,
        "source_quality": source_quality,
        "triage": triage.payload(store),
        "outlets_health": outlets_health(store),
        "sites": [] if public else sites, "corridors": [] if public else corridors,
        "site_alerts": [] if public else alerts,
        "settings": {"product_name": product, "default_lang": settings.get("default_lang", "fr"),
                     "buddy_url": settings.get("buddy_url", ""),
                     "ai_url": settings.get("ai_url") or settings.get("buddy_url", ""),
                     "accounts": {k: (settings.get("accounts") or {}).get(k, "")
                                  for k in ("supabase_url", "supabase_anon_key", "vapid_public_key")}},
        "crises": crisis_list,
        "country_stats": analytics.country_stats(all_events, now), "archives": archives,
        "analytics": analytics.global_series(all_events, now),
        "pulse": pulse_idx,
        "avis_journal": avis_journal.publier(store["state"], now), "avis_ecarts": avis_gaps,
        "alertes_locales": alertes_officielles.etat(store["state"], None, now),
        # v0.80 : points chauds (au moins 3 familles de signaux en 48 h) ; chaînes du passage précédent (data/chains*.json)
        "hotspots": _safe_hotspots(events, store, now),
        "verified": {k: {x: v[x] for x in ("status", "severity", "category", "note", "date", "admiralty") if x in v}
                     for k, v in verified.items()},
    }
    # alertes (Telegram, e-mail) : une erreur d'envoi ne doit jamais empêcher la publication (incident du 02/12/2026)
    for name, fn in (("alertes", lambda: notify.send(events, watched, store, settings, log, now)),
                     ("Pulse", lambda: notify.send_pulse_alerts(pulse.alerts(pulse_idx, store, settings, now), settings, log,
                                                                countries)),
                     ("point quotidien", lambda: notify.send_digest(events, country_risk, pulse_idx, store, settings, log, now,
                                                                    countries, payload["news"], crisis_list, agenda_events)),
                     # v0.79 : « Mon briefing » par e-mail, aux comptes qui l'ont demandé (Mon compte → Préférences)
                     ("synthèse par e-mail", lambda: brief_mail.run(events, country_risk, store, settings, log, now, countries)),
                     # v0.85 : alertes de seuil (niveau ou tendance d'un pays suivi) ; avant les webhooks, qui les relaient
                     ("alertes de seuil", lambda: seuils.run(country_risk, pulse_idx, store, settings, log, now, countries)),
                     # v0.100 : alertes près des sites par e-mail, selon la gravité et les familles choisies par le compte
                     ("alertes près des sites", lambda: alertes_sites.run(events, store, settings, log, now)),
                     # v0.83 : mêmes contenus dans Teams, Slack ou un webhook, + alertes graves près des sites
                     ("Teams, Slack, webhook", lambda: webhooks.run(events, country_risk, store, settings, log, now, countries)),
                     ("veille des sources", lambda: source_watch.weekly(store["state"], sources_watch, now, log))):
        try:
            fn()
        except Exception as exc:
            log(f"  Notifications ({name}) : sautées ({type(exc).__name__}: {exc})")
    # v0.88 : couverture pilotée (docs/data/couverture.js, public) : les pays mal couverts que les séances autonomes traitent d'abord
    weak = couverture.run(events, country_risk, settings, now, log, countries)
    # v0.204 : leurs médias sont lus à chaque collecte (veille/connectors/outlet_feeds.py), pas à tour de rôle
    store["state"]["watch_countries"] = sorted({r["iso"] for r in weak} | {iso for iso, r in country_risk.items() if (r or {}).get("level", 0) >= 4})
    log(f"  Grèves : {greves.tag(payload['events']) + greves.tag(payload['news'])} fiche(s) sur une grosse grève de transport ou une mobilisation massive")
    split = publish.write_outputs(payload)
    log(f"  Chargement par période : {split['recent']} incident(s) dans data.js, {split['older']} chargé(s) à la demande ; "
        f"contexte du lieu pour {split['place_context']} incident(s)")
    vault.write_guest(payload, settings=settings)  # carte des visiteurs (sans compte validé) : aperçu public (guest_map)
    econ_by_country = {}
    for e in sorted(store["econ"].values(), key=lambda x: x["date"], reverse=True):
        econ_by_country.setdefault(e["country"], []).append(e)
    publish.write_js("econ.js", "VS_ECON", {"generated": now_iso(), "countries": econ_by_country})
    publish.write_cities()
    publish.write_towns()  # import des sites en CSV (v0.104)
    acc = settings.get("accounts") or {}
    publish.write_js("config.js", "VS_CONFIG", {  # réglages publics lus par les pages Compte et Administration
        "product_name": product, "tr": 1,   # traductions publiées dans data/tr/ (docs/vault.js)
        "ai_url": settings.get("ai_url") or settings.get("buddy_url", ""),
        "accounts": {k: acc.get(k, "") for k in ("supabase_url", "supabase_anon_key", "vapid_public_key")},
        # flux de trafic : seul le nom du fournisseur est publié, jamais une clé
        # coffre : les pages lisent les données réservées dans Supabase Storage (comptes validés uniquement)
        **({"vault": {"bucket": vault.BUCKET}} if vault.enabled(settings) else {})})
    legal.write(log)  # mentions légales, CGU, CGV… : config/legal.json → docs/data/legal.js
    accounts.ping(settings, log)  # signe de vie : le projet Supabase gratuit ne se met pas en pause
    providers.update(settings, log)  # annuaire : inscrits (Supabase) + repérés par Angor → docs/data/providers.js
    # chaînes de risque composées (étape 1) : prévisions Open-Meteo + vigilances + agenda → data/chains.json (jamais bloquant)
    # v0.95 : garde-fou de durée. GitHub arrête la collecte au bout de 20 minutes, et rien n'est alors publié ni envoyé
    # (e-mails aux plateaux compris) ; passé CHAINS_DEADLINE_MIN, les chaînes attendent le passage suivant.
    elapsed_min = (datetime.now(timezone.utc) - now).total_seconds() / 60
    if elapsed_min > float(settings.get("chains_deadline_min", CHAINS_DEADLINE_MIN)):
        log(f"  Chaînes de risque : reportées au passage suivant (collecte déjà longue de {elapsed_min:.0f} min)")
    else:
        chains.run(payload["events"], agenda_events, settings, log, now, world_step=True,   # + monde (v0.34), sécurité (v0.35)
                   context={"countries": country_risk, "pulse": pulse_idx, "transport": transport.flags(store["state"]),
                            "news": payload["news"],     # v0.49 : alertes des CERT nationaux (chaîne cyber)
                            "source_quality": payload.get("source_quality"),   # v0.82 : page « Fiabilité »
                            "jeu_test": _safe_jeu_test(store, now),   # v0.84 : fiches relues à la main (même page)
                            "apport": source_value,                   # v0.226 : ce que chaque média apporte
                            "fiches": fiches_quality,                 # v0.208 : recoupement, bilans
                            "portee": reach_table,                    # v0.201 : rayons d'action comparés aux dégâts
                            "geoloc": geo_quality,                    # v0.99 : part des incidents « pays seul »
                            "relecture": relecture.stats(store["state"].get("relecture") or {}),   # v0.101
                            "indicators": ind})          # v0.63 : prix du PAM (chaîne vie chère)
    try:  # Angor Coordination : faisceaux d'anticipation évalués par le robot (organisations volontaires seulement)
        coordination.run(payload, agenda_events, settings, log, everything=stored)
    except Exception as exc:  # ne fait jamais échouer la collecte
        log(f"  Coordination : sautée ({type(exc).__name__})")
    try:   # v0.185 : traductions des autres textes affichés (titres des sources, rapports, agenda, avis officiels, guides…)
        traduction.files(tr)
        tr.save()
    except Exception as exc:
        log(f"✘ traduction des fichiers : {type(exc).__name__}: {exc}")
    publish.bust_cache()
    vault.publish_private(settings, log)  # en ligne : données réservées → Supabase, retirées du site public
    for msg in robots.messages():
        log(f"  {msg}")
    robots.save(store["state"])   # robots.txt lus (une semaine de mémoire par site)
    publish.save_store(store)

    log(f"→ {len(events)} événements publiés, {len(country_risk)} pays notés, "
        f"{len(payload['news'])} articles dans le fil, {len(crisis_list)} chronologie(s) de crise, "
        f"{len(alerts)} alerte(s) près de vos sites et trajets.")
    for a in alerts[:5]:
        log(f"   ⚠ {a['site']} : {a['title']} à {a['distance_km']} km (gravité {a['severity']})")
    log("Ouvrez docs/index.html dans votre navigateur.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
