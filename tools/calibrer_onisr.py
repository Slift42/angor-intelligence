"""Calibration des chaînes de risque « route » sur l'historique des accidents (chaînes, étape 4, v0.33).

Source : bases annuelles des accidents corporels de la circulation routière (ONISR, data.gouv.fr, Licence Ouverte 2.0),
https://www.data.gouv.fr/datasets/53698f4ca3a729239d2036df/ – fichiers `caract-AAAA.csv` (date, département, conditions
atmosphériques) et `lieux-AAAA.csv` (état de la surface : verglacée, enneigée…), depuis 2019 (format actuel).

Question posée : un jour où un département connaît un épisode (au moins `--seuil` accidents sur chaussée verglacée,
ou par neige, vent fort, brouillard, pluie forte), combien d'accidents corporels y a-t-il par rapport à un jour normal
du même département et du même mois ? Le rapport (médiane, quartiles) donne une hausse mesurée, à comparer aux hausses
de départ des chaînes (`hausse` de VERGLAS_AUTO, impact AUTO de TEMPETE_HAB…).

Limites, écrites aussi dans le rapport : accidents CORPORELS seulement (les sinistres matériels et les pannes, qui font
l'essentiel des appels d'assistance, ne sont pas dans la base) ; par neige, on roule moins : le nombre d'accidents
corporels peut baisser alors que les appels de dépannage montent. C'est un ordre de grandeur, pas une vérité : les KPI
réels des plateaux (suivi n° 74) restent la meilleure calibration.

Usage, sur le PC (le cloud n'accède pas à data.gouv.fr) :
    python tools/calibrer_onisr.py                     # 2019 à l'année dernière, téléchargement dans data/onisr/
    python tools/calibrer_onisr.py --annees 2021-2024 --seuil 3
Sorties : doc/CALIBRATION_ONISR.md (rapport lisible) et config/foresight/calibration_onisr.json (chiffres).
Aucune donnée personnelle : on ne lit que la date, le département et les conditions de chaque accident.
"""
import argparse
import csv
import io
import json
import re
import statistics
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "onisr"
REPORT = ROOT / "doc" / "CALIBRATION_ONISR.md"
OUT = ROOT / "config" / "foresight" / "calibration_onisr.json"   # hors de chains/ : ce n'est pas une chaîne
DATASET = "https://www.data.gouv.fr/api/1/datasets/53698f4ca3a729239d2036df/"

# conditions (codes ONISR, guide « Description des bases de données annuelles ») → épisode
#   atm  : 1 normale, 2 pluie légère, 3 pluie forte, 4 neige-grêle, 5 brouillard-fumée, 6 vent fort-tempête, …
#   surf : 1 normale, 2 mouillée, 3 flaques, 4 inondée, 5 enneigée, 6 boue, 7 verglacée, 8 corps gras, 9 autre
CONDITIONS = {
    "verglas": {"surf": {7}, "fr": "Chaussée verglacée", "chaine": "VERGLAS_AUTO"},
    "neige": {"surf": {5}, "atm": {4}, "fr": "Neige ou grêle (chaussée enneigée)", "chaine": "VERGLAS_AUTO"},
    "vent": {"atm": {6}, "fr": "Vent fort, tempête", "chaine": "TEMPETE_HAB (impact AUTO)"},
    "brouillard": {"atm": {5}, "fr": "Brouillard, fumée", "chaine": "—"},
    "pluie_forte": {"atm": {3}, "fr": "Pluie forte", "chaine": "CRUE_HAB (impact AUTO éventuel)"},
}


# ------------------------------------------------------------------ lecture
def _rows(text):
    """CSV ONISR (séparateur ; ou , selon les années, guillemets facultatifs) → dictionnaires."""
    sample = text[:2000]
    delim = ";" if sample.count(";") >= sample.count(",") else ","
    rd = csv.DictReader(io.StringIO(text), delimiter=delim)
    for r in rd:
        yield {(k or "").strip().strip('"').lower(): (v or "").strip().strip('"') for k, v in r.items()}


def decode(raw):
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _int(v):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def dep_code(v):
    """« 75 », « 075 », « 2A », « 201 » (ancienne Corse-du-Sud), « 971 » → code département de métropole ou None."""
    v = str(v or "").strip().upper()
    if v in ("2A", "2B"):
        return v
    if v in ("201", "202"):
        return "2A" if v == "201" else "2B"
    if not v.isdigit():
        return None
    n = int(v)
    if n >= 970 or n == 0:
        return None                    # outre-mer : hors des points de veille (métropole)
    if n >= 100 and n % 10 == 0 and n // 10 <= 95:
        n //= 10                       # anciens fichiers : code sur 3 chiffres (« 750 »)
    return f"{n:02d}" if 1 <= n <= 95 else None


def read_surfaces(text):
    """lieux-AAAA.csv → {Num_Acc: {codes surf}}."""
    out = defaultdict(set)
    for r in _rows(text):
        acc, s = r.get("num_acc"), _int(r.get("surf"))
        if acc and s is not None:
            out[acc].add(s)
    return out


def read_accidents(text, surfaces):
    """caract-AAAA.csv (+ surfaces) → liste de (date, département, {conditions})."""
    out = []
    for r in _rows(text):
        acc = r.get("num_acc") or r.get("accident_id")
        y, m, d = _int(r.get("an")), _int(r.get("mois")), _int(r.get("jour"))
        dep = dep_code(r.get("dep"))
        if not (acc and y and m and d and dep):
            continue
        if y < 100:
            y += 2000
        try:
            day = date(y, m, d)
        except ValueError:
            continue
        atm, surf = _int(r.get("atm")), surfaces.get(acc, set())
        conds = {k for k, c in CONDITIONS.items() if (atm in c.get("atm", set())) or (surf & c.get("surf", set()))}
        out.append((day, dep, conds))
    return out


# ------------------------------------------------------------------ calcul
def analyse(accidents, years, seuil=2):
    """Rapport jour d'épisode / jour normal (même département, même mois), par condition."""
    total = defaultdict(int)                       # (dep, jour) → accidents
    cond = defaultdict(lambda: defaultdict(int))   # condition → (dep, jour) → accidents dans cette condition
    for day, dep, conds in accidents:
        total[(dep, day)] += 1
        for c in conds:
            cond[c][(dep, day)] += 1
    deps = sorted({dep for _, dep, _ in accidents})
    episode = {c: {k for k, n in cond[c].items() if n >= seuil} for c in CONDITIONS}
    any_ep = set().union(*episode.values()) if episode else set()
    # jours normaux : tous les jours de la période (zéro accident compris), sans aucun épisode
    first, last = date(min(years), 1, 1), date(max(years), 12, 31)
    normal = defaultdict(list)                     # (dep, mois) → accidents par jour normal
    d = first
    while d <= last:
        for dep in deps:
            if (dep, d) not in any_ep:
                normal[(dep, d.month)].append(total.get((dep, d), 0))
        d += timedelta(days=1)
    base = {k: statistics.mean(v) for k, v in normal.items() if v}
    out = {}
    for c, meta in CONDITIONS.items():
        ratios, by_dep = [], defaultdict(list)
        for dep, day in episode[c]:
            b = base.get((dep, day.month))
            if b:
                r = total[(dep, day)] / b
                ratios.append(r)
                by_dep[dep].append(r)
        if not ratios:
            out[c] = {"fr": meta["fr"], "chaine": meta["chaine"], "episodes": 0}
            continue
        q = statistics.quantiles(ratios, n=4) if len(ratios) >= 4 else [min(ratios), statistics.median(ratios), max(ratios)]
        med = statistics.median(ratios)
        top = sorted(((dep, statistics.median(v), len(v)) for dep, v in by_dep.items() if len(v) >= 3),
                     key=lambda x: -x[2])[:8]
        out[c] = {"fr": meta["fr"], "chaine": meta["chaine"], "episodes": len(ratios),
                  "departements": len(by_dep), "rapport_median": round(med, 2), "rapport_q1": round(q[0], 2),
                  "rapport_q3": round(q[-1], 2), "hausse_pct": round((med - 1) * 100),
                  "par_departement": [{"dep": d_, "rapport_median": round(m_, 2), "episodes": n_} for d_, m_, n_ in top]}
    return out


# ------------------------------------------------------------------ sorties
def _x(v):
    return str(v).replace(".", ",")


def report(res, years, seuil, n_acc):
    lines = [
        "# Calibration des chaînes « route » sur les accidents corporels (ONISR)",
        "",
        f"*Généré le {datetime.now(timezone.utc):%d/%m/%Y} par `tools/calibrer_onisr.py` : années {min(years)} à {max(years)}, "
        f"{n_acc:,} accidents de métropole, épisode = au moins {seuil} accidents dans la condition, le même jour, "
        "dans le même département. Source : ONISR, data.gouv.fr (Licence Ouverte 2.0).*".replace(",", " "),
        "",
        "| Condition | Chaîne concernée | Jours d'épisode | Départements | Accidents ce jour-là / jour normal (médiane) | Quartiles | Hausse mesurée |",
        "|---|---|---|---|---|---|---|",
    ]
    for c, r in res.items():
        if not r.get("episodes"):
            lines.append(f"| {r['fr']} | {r['chaine']} | 0 | – | – | – | – |")
            continue
        lines.append(f"| {r['fr']} | {r['chaine']} | {r['episodes']} | {r['departements']} | × {_x(r['rapport_median'])} | "
                     f"× {_x(r['rapport_q1'])} à × {_x(r['rapport_q3'])} | {r['hausse_pct']:+d} % |")
    lines += ["", "**Lecture.** « × 2,1 » : un jour d'épisode compte 2,1 fois plus d'accidents corporels qu'un jour normal du "
              "même département et du même mois (moyenne des jours sans épisode, zéros compris).", "",
              "**Limites.** Accidents corporels seulement : les sinistres matériels, sorties de route sans blessé et pannes, "
              "qui font l'essentiel des appels d'assistance, n'y sont pas. Par neige on roule moins : le nombre d'accidents "
              "corporels peut baisser alors que les appels de dépannage montent. Ordre de grandeur à confronter aux KPI "
              "réels des plateaux (suivi n° 74) avant de modifier une `hausse`.", ""]
    for c, r in res.items():
        if r.get("par_departement"):
            lines.append(f"- {r['fr']}, départements les plus fréquents : " +
                         ", ".join(f"{x['dep']} (× {_x(x['rapport_median'])}, {x['episodes']} j)" for x in r["par_departement"]))
    return "\n".join(lines) + "\n"


def download(years, log=print):
    """Télécharge caract-AAAA.csv et lieux-AAAA.csv (cache data/onisr/). Sur le PC seulement."""
    import requests
    CACHE.mkdir(parents=True, exist_ok=True)
    meta = requests.get(DATASET, timeout=60).json()
    found = {}
    for res in meta.get("resources") or []:
        name = f"{res.get('title') or ''} {res.get('url') or ''}".lower()
        for kind in ("caract", "lieux"):
            for y in years:
                if re.search(rf"{kind}\w*[-_ ]{y}\b", name) and (res.get("format") or "csv").lower() in ("csv", ""):
                    found.setdefault((kind, y), res["url"])
    texts = {}
    for (kind, y), url in sorted(found.items()):
        f = CACHE / f"{kind}-{y}.csv"
        if not f.exists():
            log(f"  téléchargement {f.name}")
            f.write_bytes(requests.get(url, timeout=300).content)
        texts[(kind, y)] = decode(f.read_bytes())
    missing = [f"{k}-{y}" for k in ("caract", "lieux") for y in years if (k, y) not in texts]
    if missing:
        log(f"  fichiers introuvables sur data.gouv.fr : {', '.join(missing)}")
    return texts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    last = datetime.now(timezone.utc).year - 1
    ap.add_argument("--annees", default=f"2019-{last}", help="période, ex. 2019-2024 (format des fichiers depuis 2019)")
    ap.add_argument("--seuil", type=int, default=2, help="accidents dans la condition pour compter un jour d'épisode")
    a = ap.parse_args(argv)
    y0, _, y1 = a.annees.partition("-")
    years = list(range(int(y0), int(y1 or y0) + 1))
    texts = download(years)
    accidents = []
    for y in years:
        if ("caract", y) in texts:
            accidents += read_accidents(texts[("caract", y)], read_surfaces(texts.get(("lieux", y), "")))
    if not accidents:
        raise SystemExit("aucun accident lu : vérifier la connexion à data.gouv.fr")
    res = analyse(accidents, years, a.seuil)
    REPORT.write_text(report(res, years, a.seuil, len(accidents)), encoding="utf-8")
    OUT.write_text(json.dumps({"source": "ONISR, data.gouv.fr (Licence Ouverte 2.0)", "annees": [min(years), max(years)],
                               "seuil": a.seuil, "accidents": len(accidents), "conditions": res},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(accidents)} accidents lus. Rapport : {REPORT.relative_to(ROOT)} ; chiffres : {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
