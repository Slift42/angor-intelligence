"""Chronologies de crise : regroupe les incidents d'une même crise sur plusieurs jours.

Deux incidents appartiennent à la même crise s'ils sont dans le même pays, de la même famille
(violences armées, troubles, intempéries, séisme, feux, santé, cyber…), proches dans l'espace et séparés
de moins de 72 h ; les liens s'enchaînent (A~B, B~C → A, B, C). Une chronologie est retenue si elle
s'étend sur au moins 2 jours avec 3 incidents, ou 2 incidents dont un grave.

Chaque chronologie donne : dates de début et de fin, nombre d'incidents et de sources, gravité maximale,
lieux touchés, comptes par jour, statut (active / apaisée / terminée), tendance (escalade, stable, décrue) et une
synthèse (automatique ; rédigée par l'IA si la tâche « crisis_summaries » est active).

v0.93 – vie d'une situation (plan P0 du 15/12/2026, ligne 18) : une chronologie ne fait plus que vieillir. D'une collecte à
l'autre, le robot la reconnaît (incidents en commun : identifiant stable) et note ses mises à jour : nouveaux incidents,
gravité qui monte, tendance qui change, passage d'« active » à « apaisée » (48 h sans incident), puis « terminée » (7 jours
sans incident) ou reprise. Une chronologie terminée reçoit un bilan (durée, incidents, sources, pic, lieux) et reste
visible 30 jours. Mémoire : store["crisis_life"] (identifiants d'incidents et compteurs, rien de nominatif).
"""
import hashlib
from collections import Counter
from datetime import timedelta

from . import llm
from .geo import haversine_km
from .model import CATEGORIES, parse_iso

# famille : (catégories, distance max en km)
FAMILIES = {
    "violence": ({"armed_conflict", "attack", "terrorism"}, 60),
    "unrest": ({"unrest", "political"}, 40),
    "crime": ({"crime"}, 25),
    "weather": ({"storm", "cyclone", "flood", "landslide", "extreme_temp"}, 300),
    "earthquake": ({"earthquake"}, 150),
    "wildfire": ({"wildfire"}, 60),
    "volcano": ({"volcano"}, 80),
    "health": ({"health"}, 800),
    "cyber": ({"cyber", "infrastructure"}, 400),
}
FAMILY_OF = {c: f for f, (cats, _) in FAMILIES.items() for c in cats}
LABELS = {"violence": ("Violences armées", "Armed violence"), "unrest": ("Troubles et crise politique", "Unrest and political crisis"),
          "crime": ("Criminalité", "Crime"), "weather": ("Intempéries", "Severe weather"), "earthquake": ("Séisme et répliques", "Earthquake and aftershocks"),
          "wildfire": ("Feux de forêt", "Wildfires"), "volcano": ("Activité volcanique", "Volcanic activity"),
          "health": ("Épidémie", "Outbreak"), "cyber": ("Cyber et infrastructures", "Cyber and infrastructure")}
GAP_H = 72
CALM_H, END_DAYS = 48, 7      # apaisée après 48 h sans incident, terminée après 7 jours
MAX_UPDATES, LIFE_KEEP_DAYS = 15, 40


def _reliable(ev):
    tags = ev.get("tags") or []
    return ev.get("confidence") != "low" or "multi-source" in tags or ev.get("verified")


def _main_place(evs):
    places = Counter((e.get("place") or "").split(",")[0].strip() for e in evs if e.get("precision") != "country")
    places.pop("", None)
    return [p for p, _ in places.most_common(5)]


def build(events, now, days=30, store=None, settings=None, log=print, countries=None):
    since = now - timedelta(days=days)
    pool = [e for e in events if e.get("country") and e.get("lat") is not None and _reliable(e)
            and e["category"] in FAMILY_OF and parse_iso(e["date"]) >= since]
    groups = {}
    for e in pool:
        groups.setdefault((e["country"], FAMILY_OF[e["category"]]), []).append(e)
    crises = []
    for (iso, fam), evs in groups.items():
        evs.sort(key=lambda e: e["date"])
        ts = [parse_iso(e["date"]) for e in evs]
        parent = list(range(len(evs)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        dmax = FAMILIES[fam][1]
        for i in range(len(evs)):
            for j in range(i - 1, -1, -1):
                if (ts[i] - ts[j]).total_seconds() > GAP_H * 3600:
                    break
                same_place = evs[i].get("precision") == "country" or evs[j].get("precision") == "country"
                if same_place or haversine_km(evs[i]["lat"], evs[i]["lon"], evs[j]["lat"], evs[j]["lon"]) <= dmax:
                    parent[find(i)] = find(j)
        clusters = {}
        for i in range(len(evs)):
            clusters.setdefault(find(i), []).append(i)
        for idx in clusters.values():
            members = [evs[i] for i in idx]
            day_set = {e["date"][:10] for e in members}
            maxsev = max(e["severity"] for e in members)
            if len(day_set) < 2 or not (len(members) >= 3 or (len(members) >= 2 and maxsev >= 3)):
                continue
            crises.append(_describe(iso, fam, members, now, countries))
    crises.sort(key=lambda c: ({"active": 0, "calmed": 1}.get(c["status"], 2), -c["max_severity"], -c["n"]))
    crises = crises[:80]
    if store is not None:   # v0.93 : identifiant stable, mises à jour et bilan d'une collecte à l'autre
        lifecycle(crises, store, now, {e["id"]: e for e in pool})
    # synthèses IA (si activées) pour les chronologies actives les plus importantes
    if store is not None and settings is not None:
        by_id = {e["id"]: e for e in pool}
        for c in [c for c in crises if c["status"] == "active"][:12]:
            s = llm.crisis_summary(c, [by_id[i] for i in c["events"] if i in by_id], store, settings, now, log)
            if isinstance(s, dict) and s.get("fr"):
                c["summary_fr"], c["summary_en"], c["summary_kind"] = s["fr"], s.get("en") or s["fr"], "ai"
    return crises


def _describe(iso, fam, members, now, countries=None):
    members.sort(key=lambda e: e["date"])
    first, last = members[0], members[-1]
    places = _main_place(members)
    name = countries.name(iso, "fr") if countries else iso
    name_en = countries.name(iso, "en") if countries else iso
    daily = {}
    for e in members:
        d = daily.setdefault(e["date"][:10], [0, 0])
        d[0] += 1
        d[1] = max(d[1], e["severity"])
    last_t = parse_iso(last["date"])
    status = "active" if now - last_t <= timedelta(hours=CALM_H) else "calmed" if now - last_t <= timedelta(days=END_DAYS) else "ended"
    recent = sum(1 for e in members if parse_iso(e["date"]) >= now - timedelta(days=3))
    before = sum(1 for e in members if now - timedelta(days=6) <= parse_iso(e["date"]) < now - timedelta(days=3))
    trend = "escalating" if recent >= before + 2 and recent >= 1.5 * max(before, 1) else \
        "declining" if before >= recent + 2 else "stable"
    if status in ("calmed", "ended"):
        trend = "declining"
    elif now - parse_iso(first["date"]) <= timedelta(hours=72):
        trend = "new"
    peak_day = max(daily.items(), key=lambda kv: (kv[1][1], kv[1][0]))[0]
    cats = Counter(e["category"] for e in members)
    fr, en = LABELS[fam]
    where = places[0] if places else name
    sources = {s.get("name") if s.get("name") != "Press (via GDELT)" else s.get("url", "")[:40]
               for e in members for s in e.get("sources") or []}
    lats = [e["lat"] for e in members]
    lons = [e["lon"] for e in members]
    cid = "crisis-" + hashlib.sha1(f"{iso}{fam}{first['id']}".encode()).hexdigest()[:10]
    pl = ", ".join(places[:4]) or name
    summary_fr = (f"{len(members)} incidents ({', '.join(CATEGORIES[c]['fr'].lower() for c, _ in cats.most_common(3))}) "
                  f"du {first['date'][8:10]}/{first['date'][5:7]} au {last['date'][8:10]}/{last['date'][5:7]} : {pl}. "
                  f"Point culminant le {peak_day[8:10]}/{peak_day[5:7]} (gravité {daily[peak_day][1]}/4). "
                  + {"escalating": "Tendance à l'escalade sur les 3 derniers jours.", "declining": "Tendance à la décrue.",
                     "stable": "Activité stable.", "new": "Crise apparue ces 3 derniers jours."}[trend])
    summary_en = (f"{len(members)} incidents ({', '.join(CATEGORIES[c]['en'].lower() for c, _ in cats.most_common(3))}) "
                  f"from {first['date'][:10]} to {last['date'][:10]}: {pl}. Peak on {peak_day} (severity {daily[peak_day][1]}/4). "
                  + {"escalating": "Escalating over the last 3 days.", "declining": "De-escalating.", "stable": "Stable activity.",
                     "new": "Emerged in the last 3 days."}[trend])
    return {"id": cid, "country": iso, "family": fam, "category": cats.most_common(1)[0][0],
            "title": f"{fr} – {where}" + (f", {name}" if where != name else ""),
            "title_en": f"{en} – {where}" + (f", {name_en}" if where != name else ""),
            "start": first["date"], "last": last["date"], "n": len(members), "n_sources": len(sources),
            "max_severity": max(e["severity"] for e in members), "places": places, "daily": daily,
            "status": status, "trend": trend, "peak": peak_day,
            "bbox": [min(lats), min(lons), max(lats), max(lons)],
            "events": [e["id"] for e in members], "summary_fr": summary_fr, "summary_en": summary_en,
            "summary_kind": "auto"}


# ------------------------------------------------------------------ v0.93 : vie d'une situation
STATUS_TXT = {"active": ("active", "active"), "calmed": ("apaisée", "calmed"), "ended": ("terminée", "ended")}
TREND_TXT = {"escalating": ("en escalade", "escalating"), "declining": ("en décrue", "de-escalating")}


def _fmt(d):
    return f"{d[8:10]}/{d[5:7]}"


def _update_text(u):
    """(fr, en) d'une mise à jour."""
    k = u["kind"]
    if k == "start":
        return "Nouvelle chronologie détectée.", "New timeline detected."
    if k == "incidents":
        t = f" Dernier : « {u['title']} »." if u.get("title") else ""
        te = f" Latest: “{u.get('title_en') or u['title']}”." if u.get("title") else ""
        return f"+{u['n']} incident(s), {u['total']} au total.{t}", f"+{u['n']} incident(s), {u['total']} in total.{te}"
    if k == "severity":
        return f"Gravité en hausse : {u['from']}/4 → {u['to']}/4.", f"Severity up: {u['from']}/4 → {u['to']}/4."
    if k == "trend":
        fr, en = TREND_TXT.get(u["to"], (u["to"], u["to"]))
        return f"Tendance : {fr}.", f"Trend: {en}."
    if k == "status":
        if u["from"] in ("calmed", "ended") and u["to"] == "active":
            return "Reprise : nouveaux incidents après une accalmie.", "Flare-up: new incidents after a lull."
        fr, en = STATUS_TXT[u["to"]]
        return f"Statut : {fr}.", f"Status: {en}."
    return "", ""


def bilan(c):
    """Bilan d'une chronologie terminée (fr, en)."""
    days = (parse_iso(c["last"]).date() - parse_iso(c["start"]).date()).days + 1   # durée, jours calmes compris
    pl = ", ".join((c.get("places") or [])[:4])
    fr = (f"Terminée : aucun nouvel incident depuis le {_fmt(c['last'])}. Bilan : {c['n']} incidents sur {days} jour(s) "
          f"(du {_fmt(c['start'])} au {_fmt(c['last'])}), {c['n_sources']} source(s), gravité maximale {c['max_severity']}/4, "
          f"pic le {_fmt(c['peak'])}" + (f" ; lieux : {pl}" if pl else "") + ".")
    en = (f"Ended: no new incident since {c['last'][:10]}. Review: {c['n']} incidents over {days} day(s) "
          f"({c['start'][:10]} to {c['last'][:10]}), {c['n_sources']} source(s), peak severity {c['max_severity']}/4 "
          f"on {c['peak']}" + (f"; places: {pl}" if pl else "") + ".")
    return fr, en


def lifecycle(crises, store, now, by_id=None):
    """Reconnaît chaque chronologie d'une collecte à l'autre (incidents en commun), note ses mises à jour et, une fois
    terminée, son bilan. Modifie les chronologies sur place (id stable, updates, updated, bilan_fr/en)."""
    by_id = by_id or {}
    mem = store.setdefault("crisis_life", {})
    first_run = not mem
    owner = {}
    for cid, m in mem.items():
        for eid in m.get("events") or []:
            owner.setdefault(eid, cid)
    taken, stamp = set(), now.isoformat()
    for c in crises:
        votes = Counter(owner[e] for e in c["events"] if e in owner and owner[e] not in taken)
        prev_id = votes.most_common(1)[0][0] if votes else None
        if prev_id:
            c["id"] = prev_id
        taken.add(c["id"])
        m = mem.get(c["id"])
        ups = list((m or {}).get("updates") or [])
        new = []
        if m is None:
            if not first_run:
                new.append({"kind": "start"})
        else:
            fresh = [e for e in c["events"] if e not in set(m.get("events") or [])]
            if fresh and c["n"] > m.get("n", 0):
                latest = max((by_id[e] for e in fresh if e in by_id), key=lambda e: e["date"], default=None)
                new.append({"kind": "incidents", "n": len(fresh), "total": c["n"],
                            "title": (latest.get("title_fr") or latest.get("title") or "")[:140] if latest else "",
                            "title_en": (latest.get("title_en") or latest.get("title") or "")[:140] if latest else ""})
            if c["max_severity"] > m.get("max", 0):
                new.append({"kind": "severity", "from": m.get("max", 0), "to": c["max_severity"]})
            if c["status"] == "active" and c["trend"] != m.get("trend") and c["trend"] in ("escalating", "declining"):
                new.append({"kind": "trend", "to": c["trend"]})
            if c["status"] != m.get("status"):
                new.append({"kind": "status", "from": m.get("status"), "to": c["status"]})
        for u in new:
            u["at"] = stamp
            u["fr"], u["en"] = _update_text(u)
        ups = (new[::-1] + ups)[:MAX_UPDATES]          # la plus récente d'abord
        mem[c["id"]] = {"events": c["events"][-300:], "n": c["n"], "max": c["max_severity"], "status": c["status"],
                        "trend": c["trend"], "updates": ups, "seen": stamp,
                        "since": (m or {}).get("since") or stamp}
        c["updates"] = [{"at": u["at"], "kind": u["kind"], "fr": u["fr"], "en": u["en"]} for u in ups]
        c["updated"] = ups[0]["at"] if ups else c["last"]
        c["tracked_since"] = mem[c["id"]]["since"]
        if c["status"] == "ended":
            c["bilan_fr"], c["bilan_en"] = bilan(c)
    for cid in [k for k, m in mem.items() if now - parse_iso(m.get("seen") or stamp) > timedelta(days=LIFE_KEEP_DAYS)]:
        del mem[cid]
    return crises
