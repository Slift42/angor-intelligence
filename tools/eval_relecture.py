"""Effet de la seconde lecture par l'IA (v0.101, P0 n° 11) sur le jeu de test relu à la main.

Prend dans config/jeu_test.csv les fiches que Stef a relues, publiées par Angor avec une gravité ≥ 3, les fait relire
par la consigne de veille/relecture.py, puis compare à la gravité de l'analyste :
- gravité exacte avant / après la seconde lecture ;
- gravités surestimées avant / après ;
- fiches jugées « douteuses » par l'IA alors que l'analyste les a écartées (bonne prise) ou gardées (fausse alerte).
Le jeu ne contient ni résumé ni texte d'article : l'IA relit ici le seul titre, ce qui la désavantage un peu (en
production elle lit aussi le résumé). Ce jeu MESURE seulement : il ne doit jamais servir à régler la consigne.

Usage (clé ANTHROPIC_API_KEY dans .env ; coût de l'ordre du centime avec Haiku 5.5) :
    python tools/eval_relecture.py [--jeu config/jeu_test.csv] [--modele claude-haiku-5-5]
"""
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from veille import jeu_test, relecture  # noqa: E402
from veille.config import secret  # noqa: E402

BATCH = 15


def pseudo_events(rows):
    return [{"id": f"jt{i}", "source": "Press", "title": r["titre"], "headline": r["titre"], "summary": "",
             "country": r.get("pays_angor"), "place": r.get("lieu_angor"), "category": r.get("categorie_angor"),
             "severity": r["gravite_angor"], "date": r.get("date") or "", "sources": [{"name": r.get("source") or "?"}]}
            for i, r in enumerate(rows)]


def score(rows, results):
    """rows : lignes relues ; results : {id: verdict de relecture.review}. Renvoie un petit tableau de bord."""
    evs = pseudo_events(rows)
    out = {"n": 0, "exacte_avant": 0, "exacte_apres": 0, "haute_avant": 0, "haute_apres": 0,
           "doute_ecartee": 0, "doute_gardee": 0}
    for r, e in zip(rows, evs):
        v = results.get(e["id"])
        if not v:
            continue
        out["n"] += 1
        after = min(v["severity"], 2) if not v["real"] else v["severity"]
        if r["garder"] and r["gravite"]:
            out["exacte_avant"] += r["gravite_angor"] == r["gravite"]
            out["exacte_apres"] += after == r["gravite"]
            out["haute_avant"] += r["gravite_angor"] > r["gravite"]
            out["haute_apres"] += after > r["gravite"]
        if not v["real"]:
            out["doute_gardee" if r["garder"] else "doute_ecartee"] += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jeu", default=str(jeu_test.PATH))
    ap.add_argument("--modele", default=None)
    a = ap.parse_args()
    rows = [r for r in jeu_test.load(a.jeu) if r["publie"] and r["gravite_angor"] >= 3]
    if not rows:
        print("Aucune fiche relue publiée en gravité ≥ 3 dans", a.jeu)
        return
    if not secret("ANTHROPIC_API_KEY"):
        print("Clé ANTHROPIC_API_KEY absente (.env) : mesure impossible.")
        return
    settings = {"ai": {"max_calls_per_run": 1000, "monthly_budget_usd": 1000, **({"model": a.modele} if a.modele else {})}}
    store, now, results = {}, datetime.now(timezone.utc), {}
    evs = pseudo_events(rows)
    for i in range(0, len(evs), BATCH):
        results.update(relecture.review(evs[i:i + BATCH], store, settings, now, print))
    s = score(rows, results)
    kept = sum(1 for r in rows if r["garder"] and r["gravite"])
    print(f"Fiches graves relues par l'analyste : {len(rows)} ({kept} gardées avec une gravité) ; relues par l'IA : {s['n']}")
    print(f"Gravité exacte    : {s['exacte_avant']} → {s['exacte_apres']} (sur {kept})")
    print(f"Gravité trop haute : {s['haute_avant']} → {s['haute_apres']}")
    print(f"Jugées douteuses par l'IA : {s['doute_ecartee']} que l'analyste avait écartées (bonnes prises), "
          f"{s['doute_gardee']} qu'il avait gardées (à tort)")
    print(f"Coût : {store.get('state', {}).get('relecture_usd', {})}")


if __name__ == "__main__":
    main()
