"""Apprend le second avis statistique (veille/avis.py) sur les titres étiquetés du dépôt → config/avis_modele.json.

    pip install scikit-learn ; python tools/build_avis.py
Jeux : tests/gold_tri.csv, tests/controle_tri.csv, tests/fiches_2027-01-02.json. Jamais tests/aveugle_*.json : ils servent à mesurer.
Le seuil est choisi par validation croisée : au moins RAPPEL des vrais incidents restent sur la carte.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
RAPPEL, N_LETTRES, N_MOTS = 0.94, 14000, 3000


def jeux():
    from veille import avis, press
    out = []
    for name, weight in (("gold_tri", 1), ("controle_tri", 3)):
        for r in csv.DictReader(open(ROOT / "tests" / f"{name}.csv", encoding="utf-8")):
            cat = press.classify(r["titre"])[0]
            if cat and press.is_event(r["titre"], cat):   # le modèle ne voit que ce que les règles laissent passer
                out.append((avis.texte(r["titre"], cat), int(r["garder"]), weight))
    for f in json.loads((ROOT / "tests" / "fiches_2027-01-02.json").read_text(encoding="utf-8"))["fiches"]:
        out.append((avis.texte(f["titre"], f["cat"]), f["garder"], 3))
    return out


def main():
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.feature_selection import chi2
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold
    from scipy.sparse import hstack
    from veille import avis
    rows = jeux()
    X, y, w = [r[0] for r in rows], np.array([r[1] for r in rows]), np.array([r[2] for r in rows])

    def fit(Xa, ya, wa):
        vecs = []
        for kw, k in (({"analyzer": lambda t: [g for g, n in avis.traits(t)[0].items() for _ in range(n)]}, N_LETTRES),
                      ({"analyzer": lambda t: [g for g, n in avis.traits(t)[1].items() for _ in range(n)]}, N_MOTS)):
            v = TfidfVectorizer(min_df=2, sublinear_tf=True, **kw).fit(Xa)
            score = np.nan_to_num(chi2(v.transform(Xa), ya)[0])
            names = np.array(v.get_feature_names_out())
            keep = sorted(names[np.argsort(-score)[:k]])
            vecs.append(TfidfVectorizer(vocabulary=keep, sublinear_tf=True, **kw).fit(Xa))
        m = LogisticRegression(C=3, max_iter=4000, class_weight="balanced").fit(hstack([v.transform(Xa) for v in vecs]), ya, sample_weight=wa)
        return vecs, m

    p = np.zeros(len(y))
    for a, b in StratifiedKFold(5, shuffle=True, random_state=1).split(X, y):
        vecs, m = fit([X[i] for i in a], y[a], w[a])
        p[b] = m.predict_proba(hstack([v.transform([X[i] for i in b]) for v in vecs]))[:, 1]
    recent = w == 3
    seuil = float(np.quantile(p[recent & (y == 1)], 1 - RAPPEL))
    print(f"{len(y)} titres ; validation croisée sur les jeux récents, seuil {seuil:.2f} : "
          f"{(p[recent & (y == 1)] >= seuil).mean():.0%} des incidents gardés, {(p[recent & (y == 0)] < seuil).mean():.0%} du bruit retenu")
    vecs, m = fit(X, y, w)
    coef, tables, at = m.coef_[0], [], 0
    for v in vecs:
        names = v.get_feature_names_out()
        tables.append({n: [round(float(i), 3), round(float(c), 3)] for n, i, c in zip(names, v.idf_, coef[at:at + len(names)])})
        at += len(names)
    (ROOT / "config" / "avis_modele.json").write_text(json.dumps(
        {"_comment": "Produit par tools/build_avis.py ; ne pas modifier à la main.", "titres": len(y), "seuil": round(seuil, 3), "biais": round(float(m.intercept_[0]), 4),
         "lettres": tables[0], "mots": tables[1]}, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
