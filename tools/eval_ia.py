"""Mesure honnête du tri par IA sur un jeu de titres classés à la main (v0.31).

Par défaut : tests/controle_tri.csv, 300 titres tirés au hasard sur la carte publique du 23 au 30/11/2026 et étiquetés
à la main. Ce jeu de CONTRÔLE ne sert jamais à régler les mots-clés ni les consignes : il ne mesure que.
Un titre est « retenu » par l'IA s'il est pertinent ET que l'IA n'a pas répondu physical=false (il irait alors au Fil,
pas sur la carte) – exactement la règle de veille/press.py et veille/triage.py.

Limite : ce jeu ne contient que des titres que les mots-clés avaient déjà mis sur la carte. Il mesure la PRÉCISION
(et ce que l'IA écarte à tort parmi eux), pas les incidents que les mots-clés auraient manqués.

Usage (clé ANTHROPIC_API_KEY dans .env ou dans l'environnement ; coût ≈ 0,05 $ avec Haiku 5.5) :
    python tools/eval_ia.py [--jeu tests/controle_tri.csv] [--modele claude-haiku-5-5] [--erreurs]
Les réponses sont gardées dans data/eval_ia_cache.json : relancer le script ne refacture rien.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from veille import ai, config, llm  # noqa: E402
from veille.config import secret  # noqa: E402

FAMILY = {"attack": "violence", "armed_conflict": "violence", "terrorism": "violence", "crime": "violence",
          "unrest": "troubles", "political": "troubles", "diplomatic": "troubles",
          "cyclone": "tempête", "storm": "tempête"}
CACHE = ROOT / "data" / "eval_ia_cache.json"


def fam(c):
    return FAMILY.get(c, c)


def kept(f):
    return bool(f and f.get("relevant") and f.get("physical") is not False)


def score(rows, fiches):
    tp = fp = fn = tn = cat_ok = loc_ok = 0
    errors = []
    for r, f in zip(rows, fiches):
        want, got = r["garder"].strip() == "1", kept(f)
        if want and got:
            tp += 1
            cat_ok += fam(f.get("category")) == fam(r["categorie"])
            loc_ok += (f.get("country") or "") == r["pays"]
            if fam(f.get("category")) != fam(r["categorie"]):
                errors.append(("catégorie", r["titre"], f"attendu {r['categorie']}, IA {f.get('category')}"))
            if (f.get("country") or "") != r["pays"]:
                errors.append(("pays", r["titre"], f"attendu {r['pays']}, IA {f.get('country')}"))
        elif want:
            fn += 1
            errors.append(("écarté à tort", r["titre"], json.dumps({k: (f or {}).get(k) for k in
                                                                     ("relevant", "physical", "category")})))
        elif got:
            fp += 1
            errors.append(("bruit gardé", r["titre"], f"IA {f.get('category')}"))
        else:
            tn += 1
    return {"titres": len(rows), "precision": tp / (tp + fp) if tp + fp else 0,
            "rappel": tp / (tp + fn) if tp + fn else 0, "categorie": cat_ok / tp if tp else 0,
            "pays": loc_ok / tp if tp else 0, "gardes": tp + fp, "utiles": tp + fn}, errors


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--jeu", default=str(ROOT / "tests" / "controle_tri.csv"))
    p.add_argument("--modele")
    p.add_argument("--erreurs", action="store_true")
    a = p.parse_args()
    config.load_dotenv()
    key = secret("ANTHROPIC_API_KEY")
    if not key:
        sys.exit("Clé ANTHROPIC_API_KEY absente (.env ou variable d'environnement).")
    settings = config.load_json("settings.json", {})
    if a.modele:
        settings.setdefault("ai", {})["model"] = a.modele
    cfg = ai.config(settings)
    rows = list(csv.DictReader(open(a.jeu, encoding="utf-8")))
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    bucket = cache.setdefault(cfg["model"], {})
    todo = [r for r in rows if r["titre"] not in bucket]
    spent = 0.0
    for start in range(0, len(todo), int(cfg["batch_size"])):
        batch = [{"title": r["titre"], "country_hint": r["pays"], "outlet": ""} for r in todo[start:start + 25]]
        fiches, usage = ai.ask(batch, cfg, key)
        spent += llm.cost(cfg, usage)
        for b, f in zip(batch, fiches):
            bucket[b["title"]] = f
        print(f"  lot {start // 25 + 1} : {sum(f is not None for f in fiches)}/{len(batch)} réponses", flush=True)
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    res, errors = score(rows, [bucket.get(r["titre"]) for r in rows])
    print(f"\nModèle {cfg['model']} sur {res['titres']} titres ({res['utiles']} incidents) – coût de ce passage {spent:.3f} $")
    print(f"  Précision : {res['precision']:.0%}  (mots-clés seuls : 65 % sur ce jeu)")
    print(f"  Rappel    : {res['rappel']:.0%}  (incidents du jeu que l'IA garde)")
    print(f"  Catégorie : {res['categorie']:.0%}  · Pays : {res['pays']:.0%}  (parmi les incidents gardés)")
    if a.erreurs:
        for kind, title, info in errors:
            print(f"  [{kind}] {title[:110]} → {info}")


if __name__ == "__main__":
    main()
