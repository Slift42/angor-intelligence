"""Jeu de test de fiches relues à la main (v0.84, plan qualité P0 n° 6) : tirage, contrôle de la relecture, mesure.

Le but : savoir, chiffres à l'appui, si Angor trie bien, range bien, donne la bonne gravité et le bon lieu.
1. `draw` tire des fiches variées dans la mémoire du robot (data/store.json) : pays, langues, familles, sources et
   gravités aussi équilibrés que possible, trois quarts de fiches PUBLIÉES et un quart de fiches ÉCARTÉES par le tri
   (pour repérer aussi ce qu'Angor écarte à tort). Chaque fiche porte une pré-étiquette (la réponse d'Angor) et ses
   motifs de doute (`doubts`).
2. Stef corrige dans un classeur Excel (tools/jeu_test.py tirer), puis l'importe (tools/jeu_test.py importer) dans
   config/jeu_test.csv. Seules les lignes marquées « relu = oui » sont importées : une pré-étiquette n'est pas une preuve.
3. `run`, appelé par collecte.py, mesure le jeu relu et garde un résultat par mois (store["state"]["jeu_test"]),
   affiché sur la page « Fiabilité mesurée » (docs/data/fiabilite.js, champ jeu_test).

Deux mesures, à ne pas confondre :
- « publie » : la fiche telle qu'Angor l'avait publiée (ou écartée) le jour du tirage ; fixe pour un jeu donné ;
- « regles » : les mêmes titres repassés dans les règles de tri DU JOUR (mots-clés, sans l'IA, qui est payante) ; c'est
  elle qui dit, mois après mois, si une modification des règles améliore ou abîme le tri.

Limites assumées : les fiches sont choisies pour leur variété, pas au hasard ; les taux ne sont donc pas ceux du flux
complet. Les titres que les mots-clés ignorent dès la lecture des flux n'entrent jamais en mémoire : ils échappent à la
mesure. Ce jeu ne doit jamais servir à régler les mots-clés ni les consignes de l'IA (sinon il se flatte lui-même).
Rien de personnel : titre d'article, lien, lieu, cotes ; ni résumé, ni texte d'article, ni nom de relecteur.
"""
import csv
import hashlib
import math
import random
from datetime import timedelta
from pathlib import Path

from . import press
from .config import ROOT
from .model import CATEGORIES, to_iso

PATH = ROOT / "config" / "jeu_test.csv"
# titre, pays, garder et categorie gardent les noms de tests/controle_tri.csv : tools/eval_ia.py --jeu config/jeu_test.csv marche
FIELDS = ["id", "lot", "date", "nature", "source", "langue", "titre", "url",
          "publie", "categorie_angor", "gravite_angor", "pays_angor", "lieu_angor", "precision_angor",
          "garder", "categorie", "gravite", "pays", "lieu", "commentaire"]
NATURES = ("presse", "gdelt", "officielle")
LIEUX = ("juste", "approximatif", "faux")
# parts visées ; une part non remplie (source désactivée…) est reportée sur les autres fiches du même côté
QUOTAS = {(True, "presse"): 0.45, (True, "gdelt"): 0.10, (True, "officielle"): 0.20,
          (False, "presse"): 0.20, (False, "gdelt"): 0.05}
DAYS = 30
MIN_ROWS = 30        # fiches relues ; en dessous, « trop tôt pour conclure »
MONTHS = 24
DROP = 0.05          # recul du tri signalé au journal et sur la page (5 points)
EXAMPLES = 8
# une « attaque » rangée en « terrorisme » n'est pas une erreur qui change la lecture : même regroupement que tools/eval_tri.py
FAMILY = {"attack": "violence", "armed_conflict": "violence", "terrorism": "violence", "crime": "violence",
          "unrest": "troubles", "political": "troubles", "diplomatic": "troubles",
          "cyclone": "tempête", "storm": "tempête"}


def family(cat):
    return FAMILY.get(cat, cat)


# ------------------------------------------------------------------ tirage
def nature(ev):
    if "press" in (ev.get("tags") or []):
        return "presse"
    return "gdelt" if ev.get("source") == "GDELT" else "officielle"


def title_of(ev):
    """Titre lu par le tri : celui de l'article pour GDELT, sinon le titre de la fiche."""
    return ((ev.get("headline") if ev.get("source") == "GDELT" else None) or ev.get("title") or "").strip()


def _source(ev):
    return ((ev.get("sources") or [{}])[0].get("name") or ev.get("source") or "?").strip()


def rules(row):
    """Réponse des règles du jour à un titre : {garder, categorie, gravite}, ou None pour une source officielle (pas de tri)."""
    if row["nature"] == "presse":
        cat, sev = press.classify(row["titre"])
        return {"garder": press.is_event(row["titre"], cat), "categorie": cat, "gravite": sev}
    if row["nature"] == "gdelt":    # catégorie et gravité viennent de GDELT : seul le tri se rejoue
        return {"garder": not press.gdelt_noise(row["titre"]), "categorie": None, "gravite": None}
    return None


def doubts(ev, row):
    """Motifs de doute montrés au relecteur (où regarder en premier), sans rien changer à la pré-étiquette."""
    out = []
    if row["publie"]:
        if row["gravite_angor"] >= 3 and row["nature"] != "officielle" and len(ev.get("sources") or []) < 2:
            out.append("gravité élevée, une seule source")
        if row["precision_angor"] == "country":
            out.append("placée au centre du pays")
        r = rules(row)
        if r and r["categorie"] and family(r["categorie"]) != family(row["categorie_angor"]):
            out.append(f"les mots-clés disent « {CATEGORIES[r['categorie']]['fr']} »")
    else:
        if press.casualty_toll(press.norm(row["titre"])):
            out.append("écartée alors que le titre donne un bilan")
        reason = (ev.get("triage") or {}).get("reason")
        if reason:
            out.append(f"écartée : {reason}")
    return out


def to_row(ev, lot):
    kept = (ev.get("triage") or {}).get("status") == "ok"
    cat = ev.get("category") or "other"
    row = {"id": ev["id"], "lot": lot, "date": ev["date"], "nature": nature(ev), "source": _source(ev),
           "langue": (ev.get("lang") or "").lower()[:2], "titre": title_of(ev), "url": ev.get("url") or "",
           "publie": kept, "categorie_angor": cat, "gravite_angor": int(ev.get("severity") or 1),
           "pays_angor": ev.get("country") or "", "lieu_angor": ev.get("place") or "",
           "precision_angor": ev.get("precision") or "", "garder": kept, "categorie": cat,
           "gravite": int(ev.get("severity") or 1), "pays": ev.get("country") or "", "lieu": "", "commentaire": ""}
    row["doutes"] = doubts(ev, row)          # « doutes » et « traduction » : aide à la relecture, jamais enregistrés
    row["traduction"] = "" if row["langue"] == "fr" else (ev.get("title_fr") or ("" if row["langue"] == "en" else ev.get("title_en")) or "")
    return row


def known_titles():
    """Titres des jeux de réglage et de contrôle : exclus du tirage, un jeu de test doit être neuf."""
    out = set()
    for name in ("gold_tri.csv", "controle_tri.csv"):
        path = ROOT / "tests" / name
        if path.exists():
            with open(path, encoding="utf-8") as fh:
                out |= {press.norm(r["titre"]) for r in csv.DictReader(fh)}
    return out


def candidates(store):
    """Fiches de la mémoire, plus les titres de presse classés « contexte » : ceux-là ne vivent que dans le Fil."""
    out = list((store.get("events") or {}).values())
    for n in (store.get("news") or {}).values():
        if str(n.get("id", "")).startswith("press-") and n.get("category") and n.get("context"):
            out.append({**n, "source": "Press", "sources": [{"name": n.get("source"), "url": n.get("url")}], "tags": ["press"],
                        "triage": {"status": "context", "reason": n["context"]}})
    return out


def _pool(events, now, skip_ids, skip_titles):
    since = to_iso(now - timedelta(days=DAYS))
    seen, out = set(skip_titles), []
    for ev in events:
        status = (ev.get("triage") or {}).get("status")
        if status not in ("ok", "context", "noise") or (ev.get("triage") or {}).get("analyst"):
            continue        # invalide, en attente, illisible ou déjà jugée par l'analyste : rien à mesurer
        if ev["id"] in skip_ids or not since <= (ev.get("date") or "") <= to_iso(now):
            continue
        if status != "ok" and nature(ev) == "officielle":
            continue
        key = press.norm(title_of(ev))
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(ev)
    return out


def _dims(ev):
    return (("pays", ev.get("country")), ("langue", (ev.get("lang") or "")[:2]), ("source", _source(ev)),
            ("groupe", CATEGORIES.get(ev.get("category"), CATEGORIES["other"])["group"]),
            ("categorie", ev.get("category")), ("gravite", ev.get("severity")))


def draw(events, now, n=100, seed=None, skip_ids=(), skip_titles=()):
    """n fiches variées : à chaque pas, la fiche dont le pays, la langue, la source, la famille et la gravité sont les
    moins représentés jusque-là (égalités départagées au hasard, graine fixe). Jamais deux fiches du même pays, de la
    même catégorie et du même jour (souvent le même événement)."""
    lot = f"{now:%Y-%m}"
    rng = random.Random(seed if seed is not None else lot)
    pool = sorted(_pool(events, now, set(skip_ids), set(skip_titles)), key=lambda e: e["id"])
    rng.shuffle(pool)
    used, counts, stories, picked = set(), {}, set(), []

    def story(ev):
        return ev.get("country"), ev.get("category"), ev["date"][:10]

    def pick(cands, k):
        todo = [(e, _dims(e)) for e in cands if e["id"] not in used]
        while k > 0:
            todo = [(e, d) for e, d in todo if e["id"] not in used and story(e) not in stories]
            if not todo:
                break
            ev, dims = min(todo, key=lambda x: sum(counts.get(d, 0) for d in x[1]))
            used.add(ev["id"])
            stories.add(story(ev))
            for d in dims:
                counts[d] = counts.get(d, 0) + 1
            picked.append(ev)
            k -= 1

    def kept(ev):
        return ev["triage"]["status"] == "ok"
    for (pub, nat), share in QUOTAS.items():
        pick([e for e in pool if kept(e) == pub and nature(e) == nat], round(n * share))
    for pub, share in ((True, 0.75), (False, 0.25)):     # parts non remplies : même côté d'abord
        pick([e for e in pool if kept(e) == pub], round(n * share) - sum(1 for e in picked if kept(e) == pub))
    pick(pool, n - len(picked))
    picked = picked[:n]
    rng.shuffle(picked)      # publiées et écartées mêlées : le relecteur ne devine pas la réponse à la position
    return [to_row(e, lot) for e in picked]


# ------------------------------------------------------------------ relecture
YES, NO = {"oui", "1", "o", "yes", "vrai", "true", "x"}, {"non", "0", "n", "no", "faux", "false"}
CAT_BY_LABEL = {press.norm(v["fr"]): k for k, v in CATEGORIES.items()}


def _bool(value):
    v = str(value if value is not None else "").strip().lower()
    return True if v in YES else False if v in NO else None


def check_row(raw, iso2):
    """(fiche normalisée, erreurs) d'une ligne relue. iso2 : codes pays admis."""
    errors, row = [], {k: ("" if raw.get(k) is None else str(raw.get(k)).strip()) for k in FIELDS}
    for k in ("publie", "garder"):
        b = _bool(raw.get(k))
        if b is None:
            errors.append(f"{k} : « oui » ou « non » attendu")
        row[k] = b
    cat = row["categorie"]
    row["categorie"] = cat if cat in CATEGORIES else CAT_BY_LABEL.get(press.norm(cat), "")
    row["pays"], row["lieu"] = row["pays"].upper(), row["lieu"].lower()
    for k in ("gravite", "gravite_angor"):
        try:
            row[k] = int(float(row[k]))
        except ValueError:
            row[k] = 0
    if not row["id"] or not row["titre"] or row["nature"] not in NATURES:
        errors.append("colonnes masquées effacées (identifiant, titre ou nature)")
    if row["garder"]:            # le détail ne compte que pour un vrai incident
        if not row["categorie"]:
            errors.append(f"catégorie inconnue : « {cat} »")
        if row["gravite"] not in (1, 2, 3, 4):
            errors.append("gravité : 1 à 4 attendu")
        if row["pays"] and row["pays"] not in iso2:
            errors.append(f"pays inconnu : « {row['pays']} » (code à 2 lettres)")
        if row["publie"] and row["lieu"] not in LIEUX:
            errors.append("lieu : « juste », « approximatif » ou « faux » attendu")
    return row, errors


def load(path=None):
    path = Path(path or PATH)
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["publie"], r["garder"] = _bool(r.get("publie")) is True, _bool(r.get("garder")) is True
        r["gravite"], r["gravite_angor"] = int(r.get("gravite") or 0), int(r.get("gravite_angor") or 0)
    return rows


def save(rows, path=None):
    path = Path(path or PATH)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({**r, "publie": int(r["publie"]), "garder": int(r["garder"])})


# ------------------------------------------------------------------ mesure
def rate(ok, n):
    """{ok, n, taux, bas, haut} : taux et intervalle de confiance à 95 % (Wilson), indispensable sur 100 fiches."""
    if not n:
        return {"ok": 0, "n": 0, "taux": None, "bas": None, "haut": None}
    z, p = 1.96, ok / n
    mid, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    d = 1 + z * z / n
    return {"ok": ok, "n": n, "taux": round(p, 3), "bas": round(max(0, (mid - half) / d), 3),
            "haut": round(min(1, (mid + half) / d), 3)}


def _share(rows, test):
    return rate(sum(1 for r in rows if test(r)), len(rows))


def measure(rows):
    """Mesures d'un jeu relu : telles que publiées, puis avec les règles du jour."""
    pub, out = [r for r in rows if r["publie"]], [r for r in rows if not r["publie"]]
    good = [r for r in pub if r["garder"]]
    replay = [(r, rules(r)) for r in rows if r["nature"] != "officielle"]
    both = [(r, v) for r, v in replay if r["garder"] and v["garder"] and v["categorie"]]
    return {
        "n": len(rows),
        "publie": {
            "tri": _share(pub, lambda r: r["garder"]),                       # publiées à raison
            "ecartees_a_tort": _share(out, lambda r: r["garder"]),
            "categorie": _share(good, lambda r: family(r["categorie"]) == family(r["categorie_angor"])),
            "gravite": _share(good, lambda r: r["gravite"] == r["gravite_angor"]),
            "gravite_haute": sum(1 for r in good if r["gravite_angor"] > r["gravite"]),    # surestimée
            "gravite_basse": sum(1 for r in good if r["gravite_angor"] < r["gravite"]),    # sous-estimée
            "pays": _share(good, lambda r: r["pays"] == r["pays_angor"]),
            "lieu": _share(good, lambda r: r["lieu"] == "juste"),
        },
        "regles": {
            "tri": rate(sum(1 for r, v in replay if r["garder"] == v["garder"]), len(replay)),
            "categorie": rate(sum(1 for r, v in both if family(r["categorie"]) == family(v["categorie"])), len(both)),
            "gravite": rate(sum(1 for r, v in both if r["gravite"] == v["gravite"]), len(both)),
        },
    }


def errors(rows):
    """Écarts entre Angor et le relecteur, les plus gênants d'abord : [{titre, url, ecarts: [{type, angor, relu}]}]."""
    out = []
    for r in rows:
        gaps = []
        if r["publie"] != r["garder"]:
            gaps.append({"type": "tri", "angor": r["publie"], "relu": r["garder"]})
        elif r["garder"]:
            if family(r["categorie"]) != family(r["categorie_angor"]):
                gaps.append({"type": "categorie", "angor": r["categorie_angor"], "relu": r["categorie"]})
            if r["gravite"] != r["gravite_angor"]:
                gaps.append({"type": "gravite", "angor": r["gravite_angor"], "relu": r["gravite"]})
            if r["pays"] != r["pays_angor"]:
                gaps.append({"type": "pays", "angor": r["pays_angor"], "relu": r["pays"]})
            elif r["lieu"] and r["lieu"] != "juste":
                gaps.append({"type": "lieu", "angor": r["lieu_angor"], "relu": r["lieu"]})
        if gaps:
            out.append({"titre": r["titre"], "url": r["url"], "source": r["source"], "date": r["date"], "ecarts": gaps})
    out.sort(key=lambda e: (e["ecarts"][0]["type"] != "tri", -len(e["ecarts"]), e["titre"]))
    return out


def examples(gaps, k=EXAMPLES):
    """k écarts de types variés (à tour de rôle : tri, catégorie, gravité, pays, lieu) : le tri ne masque pas le reste."""
    by = {}
    for e in gaps:
        by.setdefault(e["ecarts"][0]["type"], []).append(e)
    out = []
    while len(out) < min(k, len(gaps)):
        out += [by[t].pop(0) for t in ("tri", "categorie", "gravite", "pays", "lieu") if by.get(t)]
    return out[:k]


def run(state, now, log=print, path=None):
    """Mesure du mois (recalculée à chaque collecte, une ligne par mois) ; renvoie le bloc de la page, ou None sans jeu relu."""
    rows = load(path)
    if not rows:
        return None
    ids = hashlib.sha1("\n".join(sorted(r["id"] for r in rows)).encode()).hexdigest()[:10]
    m = measure(rows)
    history = state.setdefault("jeu_test", {})
    month = f"{now:%Y-%m}"
    history[month] = {"jeu": ids, "n": m["n"], "tri": m["regles"]["tri"]["taux"], "categorie": m["regles"]["categorie"]["taux"],
                      "gravite": m["regles"]["gravite"]["taux"]}
    for old in sorted(history)[:-MONTHS]:
        del history[old]
    # recul : comparé au mois précédent mesuré sur les MÊMES fiches (un jeu agrandi ne se compare pas)
    before = [history[k] for k in sorted(history) if k < month and history[k].get("jeu") == ids]
    ref, cur = (before[-1].get("tri") if before else None), m["regles"]["tri"]["taux"]
    drop = round(ref - cur, 3) if ref is not None and cur is not None and ref - cur >= DROP else None
    if drop:
        log(f"✘ Jeu de test : le tri recule de {drop:.0%} sur les mêmes fiches – règles de veille/press.py à revoir")
    gaps = errors(rows)
    return {**m, "mesure": m["n"] >= MIN_ROWS, "min": MIN_ROWS, "lots": sorted({r["lot"] for r in rows}),
            "historique": [{"mois": k, **{x: v[x] for x in ("n", "tri", "categorie", "gravite")}} for k, v in sorted(history.items())],
            "recul": drop, "erreurs": examples(gaps), "nb_erreurs": len(gaps)}
