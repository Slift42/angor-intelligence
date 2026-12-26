"""Mesure le regroupement des fiches qui racontent le même fait (tests/recoupement_2026-12-26.json, titres réels étiquetés à la main).

Usage : python tools/eval_recoupement.py [--erreurs]
Compté par PAIRES de fiches : précision = paires réunies qui devaient l'être ; rappel = paires à réunir qui l'ont été.
Réunir deux faits distincts est la faute la plus grave (un incident disparaît) : la précision passe avant le rappel.
"""
import json
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from veille.dedupe import dedupe  # noqa: E402

PATH = Path(__file__).resolve().parent.parent / "tests" / "recoupement_2026-12-26.json"


def cards(rows, foreign=False):
    """Fiches de presse ; foreign : le titre d'origine est illisible pour les règles (arabe, chinois…), seule la traduction l'est."""
    return [{**{k: v for k, v in r.items() if k != "groupe"}, "source": "Press", "start": r["date"], "severity": 2, "tags": ["press", "auto-detected"],
             "title": f"عنوان {r['id']}" if foreign else r["title_en"], "sources": [{"name": r["id"], "url": f"https://{r['id']}.org/a", "title": r["title_en"]}]}
            for r in rows]


def evaluate(rows, foreign=False):
    group = {}
    for e in dedupe(cards(rows, foreign)):
        for i in [e["id"], *(e.get("merged") or [])]:
            group[i] = e["id"]
    tp, wrong, missed = 0, [], []
    for a, b in combinations(rows, 2):
        want, got = bool(a["groupe"]) and a["groupe"] == b["groupe"], group[a["id"]] == group[b["id"]]
        tp += want and got
        if got and not want:
            wrong.append((a["title_en"], b["title_en"]))
        if want and not got:
            missed.append((a["title_en"], b["title_en"]))
    return {"paires": tp + len(missed), "precision": tp / (tp + len(wrong)) if tp + len(wrong) else 1.0, "rappel": tp / (tp + len(missed)),
            "fiches": len(set(group.values()))}, wrong, missed


if __name__ == "__main__":
    data = json.loads(PATH.read_text(encoding="utf-8"))
    for label, foreign in (("titres en anglais", False), ("titres d'origine illisibles, traduction seule", True)):
        res, wrong, missed = evaluate(data, foreign)
        print(f"{label} : {len(data)} fiches → {res['fiches']} ; précision {res['precision']:.0%}, rappel {res['rappel']:.0%} ({res['paires']} paires)")
        if "--erreurs" in sys.argv:
            for k, pairs in (("réunies à tort", wrong), ("manquées", missed)):
                for a, b in pairs:
                    print(f"  [{k}] {a} | {b}")
