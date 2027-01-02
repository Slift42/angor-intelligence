"""Apport de chaque source (v0.226) : ce qu'un média apporte vraiment, mesuré sur 30 jours, et la mise au repos de ceux qui n'apportent rien.

Pour chaque média (domaine du site, flux direct ou Google News confondus), à partir des fiches en mémoire :
  - lus       : titres reçus (compteur par jour, gardé 30 jours dans store["state"]["apport"]) ;
  - fiches    : titres devenus une fiche, affichée ou non ;
  - carte     : fiches affichées ; ecartees : fiches refusées par le contrôle d'entrée ;
  - recoupees : fiches affichées que confirme au moins une autre source indépendante ;
  - premier   : parmi elles, celles où ce média a publié le premier (heure de l'article, champ « at » des sources) ;
  - seul      : fiches affichées que lui seul porte ; google : fiches obtenues par Google News et non par son propre flux.
Mise au repos (`repos`) : au moins MIN_LUS titres en 30 jours et AUCUNE fiche, pas même de contexte. Ses titres ne sont plus
donnés à lire à l'IA pendant REPOS_JOURS, puis le média est réessayé. Jamais en dessous de MIN_PAYS médias actifs dans un pays :
une presse locale silencieuse vaut mieux que pas de presse. Aucun média n'est retiré du catalogue : la décision est réversible
d'elle-même, et la liste est publiée sur la page « Fiabilité ».
Dépendance à Google News (`google`) : part des fiches de presse des 30 derniers jours qui n'existeraient pas sans lui, et pays où
elle est la plus forte ; c'est là qu'un flux direct est à trouver en premier.
"""
from datetime import timedelta

from .corroborate import _domain, _group
from .model import parse_iso

JOURS = 30
MIN_LUS = 300
REPOS_JOURS = 30
MIN_PAYS = 3
MIN_FICHES = 8      # en dessous, aucune part n'est affichée pour un média
HAUT = 15
GOOGLE = "news.google.com"


def _memoire(state):
    return state.setdefault("apport", {"lus": {}, "repos": {}, "pays": {}})


def domaine(item):
    return _group(_domain({"site": item.get("site"), "url": "" if GOOGLE in (item.get("url") or "") else item.get("url"),
                           "name": item.get("outlet") or item.get("name")}))


def compter(items, state, now):
    """Ajoute les titres reçus au compteur du jour et oublie les jours de plus de 30 jours."""
    mem = _memoire(state)
    jour, limite = now.strftime("%Y-%m-%d"), (now - timedelta(days=JOURS)).strftime("%Y-%m-%d")
    for it in items:
        d = domaine(it)
        if not d:
            continue
        jours = mem["lus"].setdefault(d, {})
        jours[jour] = jours.get(jour, 0) + 1
        if it.get("country_hint"):
            mem["pays"][d] = it["country_hint"]
    for d in list(mem["lus"]):
        mem["lus"][d] = {j: n for j, n in mem["lus"][d].items() if j >= limite}
        if not mem["lus"][d]:
            del mem["lus"][d]
            mem["pays"].pop(d, None)


def filtrer(items, state, now, log=print):
    """Compte tous les titres, puis retire ceux des médias au repos (avant la lecture par l'IA)."""
    compter(items, state, now)
    repos = _memoire(state)["repos"]
    jour = now.strftime("%Y-%m-%d")
    for d in [d for d, fin in repos.items() if fin <= jour]:
        del repos[d]
        _memoire(state)["lus"].pop(d, None)      # réessayé sur de nouveaux titres, pas sur son passé
    if not repos:
        return items
    out = [it for it in items if domaine(it) not in repos]
    if len(out) < len(items):
        log(f"  Apport des sources : {len(items) - len(out)} titre(s) de média au repos non lus ({len(repos)} média(s))")
    return out


def _google(src):
    return GOOGLE in (src.get("url") or "")


def mesurer(stored, shown, state, now):
    """Une ligne par média et la dépendance à Google News. `stored` : fiches en mémoire ; `shown` : fiches publiées, recoupées."""
    mem, limite = _memoire(state), now - timedelta(days=JOURS)
    rows = {}

    def row(d):
        return rows.setdefault(d, {"media": d, "lus": 0, "fiches": 0, "ecartees": 0, "carte": 0, "recoupees": 0, "premier": 0, "seul": 0, "graves": 0, "google": 0})
    for d, jours in mem["lus"].items():
        row(d)["lus"] = sum(jours.values())
    for e in stored:
        if "press" not in (e.get("tags") or []) or parse_iso(e["date"]) < limite:
            continue
        ko = (e.get("triage") or {}).get("status") in ("noise", "invalid", "unverifiable")
        for d in {domaine(s) for s in e.get("sources") or []} - {""}:
            row(d)["fiches"] += 1
            row(d)["ecartees"] += ko
    total = seul_google = 0
    pays = {}
    for e in shown:
        if "press" not in (e.get("tags") or []) or parse_iso(e["date"]) < limite:
            continue
        srcs = [s for s in e.get("sources") or [] if domaine(s)]
        if not srcs:
            continue
        par = {}
        for s in srcs:
            par.setdefault(domaine(s), []).append(s)
        recoupee = int((e.get("corroboration") or {}).get("independent") or len(par)) > 1 and len(par) > 1
        dates = sorted((min(x["at"] for x in xs), d) for d, xs in par.items() if all(x.get("at") for x in xs))
        premier = dates[0][1] if recoupee and len(dates) == len(par) and dates[0][0] < dates[1][0] else None
        for d, xs in par.items():
            r = row(d)
            r["carte"] += 1
            r["recoupees"] += recoupee
            r["premier"] += d == premier
            r["seul"] += len(par) == 1
            r["graves"] += int(e.get("severity") or 1) >= 3
            r["google"] += all(_google(x) for x in xs)
        total += 1
        p = pays.setdefault(e.get("country") or "?", [0, 0])
        p[0] += 1
        if all(_google(s) for s in srcs):
            seul_google += 1
            p[1] += 1
    return rows, {"fiches": total, "seul": seul_google, "part": round(seul_google / total, 3) if total else None,
                  "pays": [[k, g, n] for k, (n, g) in sorted(pays.items(), key=lambda kv: -kv[1][1]) if g and k != "?"][:HAUT]}


def mettre_au_repos(rows, state, now, log=print):
    """Médias qui n'ont rien donné en 30 jours : au repos, sans vider un pays de sa presse."""
    mem = _memoire(state)
    actifs = {}
    for d in mem["lus"]:
        if d not in mem["repos"]:
            actifs[mem["pays"].get(d)] = actifs.get(mem["pays"].get(d), 0) + 1
    fin = (now + timedelta(days=REPOS_JOURS)).strftime("%Y-%m-%d")
    new = []
    for r in sorted(rows.values(), key=lambda r: -r["lus"]):
        d, iso = r["media"], mem["pays"].get(r["media"])
        if d in mem["repos"] or r["lus"] < MIN_LUS or r["fiches"] or r["carte"] or (iso and actifs.get(iso, 0) <= MIN_PAYS):
            continue
        mem["repos"][d] = fin
        actifs[iso] = actifs.get(iso, 0) - 1
        new.append(d)
    if new:
        log(f"  Apport des sources : {len(new)} média(s) mis au repos {REPOS_JOURS} jours, sans aucune fiche : {', '.join(new[:8])}")
    return new


def run(stored, shown, state, now, log=print):
    """Mesure publiée sur la page « Fiabilité »."""
    rows, google = mesurer(stored, shown, state, now)
    mettre_au_repos(rows, state, now, log)
    mem = _memoire(state)
    jours = {j for v in mem["lus"].values() for j in v}
    juges = [r for r in rows.values() if r["fiches"] >= MIN_FICHES]
    utiles = sorted((r for r in rows.values() if r["premier"] or r["recoupees"]), key=lambda r: (-r["premier"], -r["recoupees"], r["media"]))
    bruit = sorted((r for r in juges if r["ecartees"] / r["fiches"] >= 0.5), key=lambda r: (-r["ecartees"] / r["fiches"], -r["fiches"]))
    return {"jours": JOURS, "suivi": len(jours), "medias": len(rows), "utiles": len(utiles),
            "sans_fiche": sum(1 for r in rows.values() if r["lus"] and not r["fiches"]),
            "premiers": utiles[:HAUT], "bruit": bruit[:HAUT], "min_lus": MIN_LUS,
            "repos": sorted(mem["repos"].items())[:60], "google": google}
