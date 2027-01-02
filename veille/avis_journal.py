"""Journal des avis officiels aux voyageurs (v0.231) : chaque changement de niveau d'un gouvernement, à l'heure où Angor le
relève, et contrôle croisé entre gouvernements.

Cinq gouvernements classent les pays de 1 (vigilance normale) à 4 (formellement déconseillé) : France, Royaume-Uni,
États-Unis, Allemagne, Canada (et d'autres selon la configuration). Jusqu'ici, Angor retenait seulement le JOUR d'un changement
et n'en gardait que quatre par pays, au fond de la fiche.

1. Le journal, `store["state"]["avis_journal"]` : {at, iso, src, from, to, from_max, to_max, dir, pub, url}.
   - `from` / `to` : niveau du pays entier ; `from_max` / `to_max` : pire zone du pays (un avis peut se durcir pour une région
     seulement). `dir` : « up » (plus strict) ou « down » (assoupli). `at` : heure de la collecte qui l'a relevé ; `pub` : date
     donnée par le gouvernement.
   - Jamais de faux changement : la première lecture d'un pays par une source s'apprend en silence, et quand ANGOR change sa
     façon de lire une source (champ `lecture` de l'avis), le nouveau niveau est appris en silence lui aussi : c'est notre
     correction, pas une décision du gouvernement.
2. Les écarts, `ecarts()` : un gouvernement affiche « vigilance normale » pour tout le pays alors qu'au moins deux autres
   déconseillent le pays entier. Soit un vrai désaccord, soit une lecture fautive d'Angor (cas réel : Bahreïn, niveau 1 pour la
   France alors que sa page déconseillait le pays en toutes lettres, corrigé en v0.230) : à vérifier sur la page officielle.

Des pays et des niveaux, jamais des personnes ; aucun appel réseau.
"""
from datetime import timedelta

from .model import parse_iso, to_iso

KEEP_DAYS = 90
MAX_ENTRIES = 800
PUBLISH_DAYS = 30
HIGH = 3          # « déconseillé sauf raison impérative » et plus
MIN_HIGH = 2      # nombre d'autres gouvernements qui déconseillent le pays entier
CORRIGES = ("MEAE (France)", "Auswärtiges Amt (DE)")   # lecture corrigée en v0.230 : leurs mouvements du 02/01/2027 ne sont pas repris
CORRIGES_LE = "2027-01-02"


def niveaux(a):
    """(niveau du pays entier, pire zone) d'un avis, ou None."""
    base = a.get("base") or a.get("level")
    if not base:
        return None
    return int(base), max(int(a.get("max") or base), int(base))


def _reprise(state):
    """Première collecte : reprend les changements déjà connus (au jour près) de l'ancien calcul de tendance."""
    out = []
    for iso, changes in (state.get("pulse_adv_changes") or {}).items():
        for c in changes:
            if c.get("type") != "advisory" or not c.get("from") or not c.get("to") or not c.get("date"):
                continue
            if c["source"] in CORRIGES and c["date"] >= CORRIGES_LE:
                continue
            out.append({"at": c["date"] + "T12:00:00+00:00", "day": True, "iso": iso, "src": c["source"], "from": c["from"],
                        "to": c["to"], "from_max": c["from"], "to_max": c["to"], "dir": "up" if c["to"] > c["from"] else "down"})
    return sorted(out, key=lambda x: x["at"])


def relever(country_risk, state, now, log=print):
    """Compare les avis du passage à ceux déjà vus ; complète le journal. Renvoie les changements de ce passage."""
    vus = state.setdefault("avis_vus", {})
    if "avis_journal" not in state:
        state["avis_journal"] = _reprise(state)
    journal, news, relus = state["avis_journal"], [], 0
    for iso, r in country_risk.items():
        mem = vus.setdefault(iso, {})
        for src, a in (r.get("advisories") or {}).items():
            n = niveaux(a)
            if not n:
                continue
            lecture, old = int(a.get("lecture") or 1), mem.get(src)
            mem[src] = [n[0], n[1], lecture]
            if not old or old[:2] == [n[0], n[1]]:
                continue
            if old[2] != lecture:      # notre lecture a changé, pas le gouvernement
                relus += 1
                continue
            news.append({"at": to_iso(now), "iso": iso, "src": src, "from": old[0], "to": n[0], "from_max": old[1], "to_max": n[1],
                         "dir": "up" if (n[0], n[1]) > (old[0], old[1]) else "down",
                         **({"pub": str(a["updated"])[:25]} if a.get("updated") else {}), **({"url": a["url"]} if a.get("url") else {})})
    limit = now - timedelta(days=KEEP_DAYS)
    state["avis_journal"] = [x for x in journal + news if (parse_iso(x["at"]) or now) >= limit][-MAX_ENTRIES:]
    if news or relus:
        names = ", ".join(f"{x['iso']} {x['src'].split(' ')[0]} {x['from']}→{x['to']}" for x in news[:8])
        log(f"  Avis officiels : {len(news)} changement(s) de niveau" + (f" ({names})" if names else "")
            + (f", {relus} relu(s) avec de nouvelles règles, sans annonce" if relus else ""))
    return news


def publier(state, now):
    """Journal publié : 30 derniers jours, le plus récent d'abord."""
    limit = now - timedelta(days=PUBLISH_DAYS)
    return sorted((x for x in state.get("avis_journal") or [] if (parse_iso(x["at"]) or now) >= limit),
                  key=lambda x: x["at"], reverse=True)


def recents(state, iso, now, days=30):
    """Changements d'un pays, du plus ancien au plus récent (causes de la tendance, points chauds)."""
    limit = now - timedelta(days=days)
    return [x for x in (state or {}).get("avis_journal") or [] if x["iso"] == iso and (parse_iso(x["at"]) or now) >= limit]


def ecarts(country_risk, state, now, log=print):
    """Pays où un gouvernement dit « normal » et au moins deux autres « déconseillé » (pays entier) : les plus nets d'abord."""
    since, out = state.setdefault("avis_ecarts", {}), []
    keys = set()
    for iso, r in country_risk.items():
        lv = {s: niveaux(a) for s, a in (r.get("advisories") or {}).items()}
        lv = {s: n for s, n in lv.items() if n}
        high = sorted((s for s, n in lv.items() if n[0] >= HIGH), key=lambda s: (-lv[s][0], s))
        if len(high) < MIN_HIGH:
            continue
        for s, n in lv.items():
            if n[1] > 1:
                continue
            key = f"{iso}|{s}"
            keys.add(key)
            since.setdefault(key, to_iso(now))
            out.append({"iso": iso, "src": s, "since": since[key], "url": r["advisories"][s].get("url"),
                        "others": [[x, lv[x][0]] for x in high]})
    for k in [k for k in since if k not in keys]:
        del since[k]
    out.sort(key=lambda e: (-len(e["others"]), -max(x[1] for x in e["others"]), e["iso"]))
    if out:
        log(f"  Avis officiels, contrôle croisé : {len(out)} écart(s) à vérifier ("
            + ", ".join(f"{e['iso']} {e['src'].split(' ')[0]}" for e in out[:12]) + ")")
    return out
