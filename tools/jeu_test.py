"""Jeu de test de fiches relues à la main (v0.84, plan qualité P0 n° 6) : outil de Stef, sur son PC.

1. python tools/jeu_test.py tirer            → classeur Excel à corriger (revue/Jeu_de_test_AAAA-MM.xlsx, 100 fiches)
   Options : --n 50 (nombre de fiches), --memoire chemin/store.json (autre mémoire du robot, par exemple une sauvegarde).
   Les fiches déjà relues (config/jeu_test.csv) ne sont jamais retirées ; un classeur existant n'est jamais écrasé.
2. Dans Excel : corriger les cellules jaunes, mettre « oui » dans la colonne « Relu », enregistrer.
3. python tools/jeu_test.py importer revue/Jeu_de_test_AAAA-MM.xlsx
   → contrôle chaque ligne relue et l'ajoute à config/jeu_test.csv (une fiche déjà présente est remplacée) ;
   les lignes en erreur sont listées avec leur numéro et ne sont pas importées.
4. python tools/jeu_test.py mesurer          → les chiffres et les écarts, à l'écran.
Ensuite publier config/jeu_test.csv : le robot refait la mesure tout seul et l'affiche sur « Fiabilité mesurée ».

Précision de l'IA sur le même jeu (payant, ≈ 0,02 $) : python tools/eval_ia.py --jeu config/jeu_test.csv
Aucun accès réseau. Dépendance : openpyxl (requirements-dev.txt).
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from veille import jeu_test, publish  # noqa: E402
from veille.geo import Countries  # noqa: E402
from veille.model import CATEGORIES, SEVERITY  # noqa: E402

TAB = "Fiches"
NATURE = {"presse": "Presse", "gdelt": "GDELT", "officielle": "Source officielle"}
# (champ, libellé, largeur, à corriger)
COLS = [("num", "N°", 5, False), ("date", "Date", 11, False), ("source", "Source", 18, False), ("langue", "Langue", 8, False),
        ("article", "Article", 8, False), ("titre", "Titre", 55, False),
        ("traduction", "Traduction", 40, False), ("publie", "Publiée par Angor ?", 11, False),
        ("doutes", "À regarder", 28, False), ("lieu_angor", "Lieu donné par Angor", 22, False),
        ("garder", "Vrai incident à publier ?", 12, True), ("categorie", "Catégorie", 22, True), ("gravite", "Gravité (1 à 4)", 10, True),
        ("pays", "Pays (2 lettres)", 10, True), ("lieu", "Lieu d'Angor", 14, True), ("commentaire", "Commentaire (facultatif)", 28, True),
        ("relu", "Relu ?", 9, True)]
LONG = ("titre", "traduction", "doutes", "lieu_angor", "commentaire")      # alignés à gauche
SHOWN = {c[0] for c in COLS}
HIDDEN = [f for f in jeu_test.FIELDS if f not in SHOWN] + ["date_iso"]   # nécessaires à l'import
HEAD_ROW = 3
NAVY = "0E1B2C"
THIN = Side(style="thin", color="D0D6DD")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HELP = [
    ("Le but", "Mesurer la fiabilité d'Angor sur des fiches que vous avez jugées vous-même. Comptez environ une heure pour 100 fiches."),
    ("Comment faire", "Onglet « Fiches », une ligne par fiche. Les cellules jaunes sont déjà remplies avec la réponse d'Angor : corrigez "
                      "ce qui est faux, puis mettez « oui » dans « Relu ». Une ligne sans « oui » n'est pas prise en compte."),
    ("Attention", "La réponse affichée est celle d'Angor, pas la bonne réponse. Lisez le titre d'abord, jugez, puis comparez."),
    ("Vrai incident à publier ?", "« oui » : un fait physique, récent, qui peut toucher un voyageur ou un site. "
                                  "« non » : arrestation, procès, hommage, déclaration, analyse, "
                                  "rétrospective, annonce, prévision, prévention. Si « non », laissez le reste."),
    ("Traduction", "Quand Angor n'a pas de traduction en mémoire, « traduire » ouvre le titre dans Google Traduction."),
    ("Catégorie", "Choisissez dans la liste celle qui décrit le mieux l'incident."),
    ("Gravité", " · ".join(f"{k} = {v['fr']}" for k, v in SEVERITY.items())),
    ("Pays", "Code à 2 lettres du pays où l'incident a lieu (FR, NG, MX…)."),
    ("Lieu d'Angor", "« juste » : la bonne ville, ou la bonne zone si le titre ne dit pas mieux. "
                     "« approximatif » : bonne région, ou centre du pays alors que le titre cite une ville. "
                     "« faux » : ailleurs. Inutile pour une fiche non publiée."),
    ("Commentaire", "Facultatif, et PUBLIC (le fichier relu va dans le dépôt GitHub) : aucun nom de personne, de client ou de site."),
    ("À la fin", "Enregistrez, puis : python tools/jeu_test.py importer <ce fichier>. Vous pouvez importer en plusieurs fois."),
]


def _text(cell, value):
    """Texte jamais lu comme une formule, même si un titre commence par « = »."""
    cell.value = value
    if isinstance(value, str):
        cell.data_type = "s"


def write_workbook(rows, path):
    wb = Workbook()
    guide = wb.active
    guide.title = "Mode d'emploi"
    guide.column_dimensions["A"].width, guide.column_dimensions["B"].width = 26, 100
    guide["A1"] = "Jeu de test Angor – mode d'emploi"
    guide["A1"].font = Font(name="Arial", size=16, bold=True, color=NAVY)
    for i, (k, v) in enumerate(HELP, 3):
        a, b = guide.cell(i, 1, k), guide.cell(i, 2, v)
        a.font, b.font = Font(name="Arial", size=11, bold=True), Font(name="Arial", size=11)
        a.alignment = b.alignment = Alignment(wrap_text=True, vertical="top")
        guide.row_dimensions[i].height = 32 if len(v) > 95 else 18
        if len(v) > 200:
            guide.row_dimensions[i].height = 48

    ws = wb.create_sheet(TAB)
    last = HEAD_ROW + len(rows)
    col = {f: i for i, f in enumerate([c[0] for c in COLS] + HIDDEN, 1)}
    relu = get_column_letter(col["relu"])
    ws["A1"] = "Corrigez les cellules jaunes, puis « oui » dans « Relu »."
    ws["A1"].font = Font(name="Arial", size=12, bold=True, color=NAVY)
    ws["A2"] = f'="Fiches relues : "&COUNTIF({relu}{HEAD_ROW + 1}:{relu}{last},"oui")&" sur {len(rows)}"'
    ws["A2"].font = Font(name="Arial", size=10, color="555555")
    for f, label, width, _ in COLS:
        c = ws.cell(HEAD_ROW, col[f], label)
        c.font, c.fill = Font(name="Arial", size=10, bold=True, color="FFFFFF"), PatternFill("solid", fgColor=NAVY)
        c.alignment, c.border = Alignment(horizontal="center", vertical="center", wrap_text=True), BOX
        ws.column_dimensions[get_column_letter(col[f])].width = width
    ws.row_dimensions[HEAD_ROW].height = 44
    for f in HIDDEN:
        ws.cell(HEAD_ROW, col[f], f)
        ws.column_dimensions[get_column_letter(col[f])].hidden = True
    for i, r in enumerate(rows, 1):
        shown = {**r, "num": i, "date_iso": r["date"], "date": f"{r['date'][8:10]}/{r['date'][5:7]}/{r['date'][:4]}",
                 "publie": "oui" if r["publie"] else "non", "garder": "oui" if r["garder"] else "non",
                 "categorie": CATEGORIES[r["categorie"]]["fr"], "doutes": " ; ".join(r.get("doutes") or []),
                 "lieu": "", "relu": ""}
        if r["lieu_angor"]:
            shown["lieu_angor"] = r["lieu_angor"] + (" (centre du pays)" if r["precision_angor"] == "country" else "")
        for f, _, _, edit in COLS:
            c = ws.cell(HEAD_ROW + i, col[f])
            _text(c, shown.get(f, ""))
            c.border, c.font = BOX, Font(name="Arial", size=10, color="0000FF" if edit else "000000")
            c.alignment = Alignment(wrap_text=True, vertical="top", horizontal=None if f in LONG else "center")
            if edit:
                c.fill = PatternFill("solid", fgColor="FFF2CC")
        if str(r["url"]).startswith(("http://", "https://")):
            c = ws.cell(HEAD_ROW + i, col["article"])     # lien à part : un titre avec lien ne revient pas à la ligne partout
            _text(c, "ouvrir")
            c.hyperlink = r["url"]
        if not r.get("traduction") and r["langue"] not in ("fr", "en"):     # pas de traduction en mémoire : un clic suffit
            c = ws.cell(HEAD_ROW + i, col["traduction"])
            _text(c, "traduire")
            c.hyperlink = "https://translate.google.com/?sl=auto&tl=fr&op=translate&text=" + quote(r["titre"][:300])
        # hauteur fixée : elle n'est pas toujours ajustée à l'ouverture
        lines = max(-(-len(str(shown.get(f) or "")) // (w * 0.95)) for f, _, w, _ in COLS)
        ws.row_dimensions[HEAD_ROW + i].height = 14 * max(1, min(6, lines)) + 2
        for f in HIDDEN:
            _text(ws.cell(HEAD_ROW + i, col[f]), shown.get(f, ""))
    lists = {"garder": ["oui", "non"], "relu": ["oui"], "gravite": ["1", "2", "3", "4"], "lieu": list(jeu_test.LIEUX)}
    choices = wb.create_sheet("Listes")      # les 20 catégories dépassent la taille d'une liste écrite dans la cellule
    for i, v in enumerate(CATEGORIES.values(), 1):
        choices.cell(i, 1, v["fr"])
    choices.sheet_state = "hidden"
    formulas = {f: '"' + ",".join(v) + '"' for f, v in lists.items()}
    formulas["categorie"] = f"Listes!$A$1:$A${len(CATEGORIES)}"
    for f, formula in formulas.items():
        dv = DataValidation(type="list", formula1=formula, allow_blank=True, showErrorMessage=True)
        dv.errorTitle, dv.error = "Valeur inconnue", "Choisissez une valeur de la liste."
        ws.add_data_validation(dv)
        dv.add(f"{get_column_letter(col[f])}{HEAD_ROW + 1}:{get_column_letter(col[f])}{max(last, HEAD_ROW + 1)}")
    ws.freeze_panes = ws.cell(HEAD_ROW + 1, col["publie"])
    ws.auto_filter.ref = f"A{HEAD_ROW}:{relu}{last}"
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def read_workbook(path, iso2):
    """(fiches relues et valides, erreurs [(ligne, message)], lignes non relues)."""
    ws = load_workbook(path, data_only=True)[TAB]
    labels = {label: f for f, label, _, _ in COLS}
    names = [labels.get(c.value, c.value) for c in ws[HEAD_ROW]]
    good, bad, left = [], [], 0
    for i, values in enumerate(ws.iter_rows(min_row=HEAD_ROW + 1, values_only=True), HEAD_ROW + 1):
        raw = dict(zip(names, values))
        if not any(values):
            continue
        if not jeu_test._bool(raw.get("relu")):
            left += 1
            continue
        raw["date"] = raw.get("date_iso")
        raw["lieu_angor"] = str(raw.get("lieu_angor") or "").removesuffix(" (centre du pays)")
        row, errors = jeu_test.check_row(raw, iso2)
        if errors:
            bad.append((i, " ; ".join(errors)))
        else:
            good.append(row)
    return good, bad, left


def free_path(path):
    """Un classeur existant peut contenir une relecture : jamais écrasé."""
    k, out = 2, path
    while out.exists():
        out = path.with_name(f"{path.stem}_{k}{path.suffix}")
        k += 1
    return out


def _pct(m):
    return "–" if m["taux"] is None else f"{m['taux']:.0%} ({m['ok']}/{m['n']}, entre {m['bas']:.0%} et {m['haut']:.0%})"


def cmd_tirer(args):
    now = datetime.now(timezone.utc)
    memory = Path(args.memoire) if args.memoire else publish.STORE
    if not memory.exists():
        sys.exit(f"Mémoire du robot introuvable ({memory}). Lancez d'abord « python collecte.py », ou indiquez --memoire.")
    store = json.loads(memory.read_text(encoding="utf-8"))
    done = {r["id"] for r in jeu_test.load()}
    rows = jeu_test.draw(jeu_test.candidates(store), now, args.n, skip_ids=done, skip_titles=jeu_test.known_titles())
    if not rows:
        sys.exit("Aucune fiche des 30 derniers jours à tirer dans cette mémoire.")
    out = free_path(Path(args.sortie) if args.sortie else ROOT / "revue" / f"Jeu_de_test_{now:%Y-%m}.xlsx")
    write_workbook(rows, out)
    print(f"{len(rows)} fiches ({sum(r['publie'] for r in rows)} publiées, {sum(not r['publie'] for r in rows)} écartées), "
          f"{len({r['pays_angor'] for r in rows})} pays, {len({r['langue'] for r in rows if r['langue']})} langues, "
          f"{len({r['source'] for r in rows})} sources")
    if len(rows) < args.n:
        print(f"  Moins que les {args.n} demandées : la mémoire ne contient pas assez de fiches différentes.")
    print(f"→ {out}")


def cmd_importer(args):
    good, bad, left = read_workbook(args.classeur, set(Countries().by_iso2))
    rows = {r["id"]: r for r in jeu_test.load()}
    rows.update({r["id"]: r for r in good})
    if good:
        jeu_test.save(sorted(rows.values(), key=lambda r: (r["lot"], r["id"])))
    print(f"{len(good)} fiche(s) importée(s), {left} non relue(s), {len(bad)} en erreur – {len(rows)} fiche(s) dans le jeu")
    for line, msg in bad:
        print(f"  ligne {line} : {msg}")
    return 1 if bad else 0


def cmd_mesurer(args):
    rows = jeu_test.load()
    if not rows:
        sys.exit("config/jeu_test.csv absent ou vide : importez d'abord un classeur relu.")
    m = jeu_test.measure(rows)
    p, r = m["publie"], m["regles"]
    print(f"Jeu de test : {m['n']} fiches relues" + ("" if m["n"] >= jeu_test.MIN_ROWS else " (trop peu pour conclure)"))
    print(f"Tel que publié\n  Publiées à raison : {_pct(p['tri'])}\n  Écartées à tort   : {_pct(p['ecartees_a_tort'])}")
    print(f"  Bonne catégorie   : {_pct(p['categorie'])}\n  Bonne gravité     : {_pct(p['gravite'])}"
          f" – {p['gravite_haute']} surestimée(s), {p['gravite_basse']} sous-estimée(s)")
    print(f"  Bon pays          : {_pct(p['pays'])}\n  Lieu juste        : {_pct(p['lieu'])}")
    print(f"Règles du jour (sans IA)\n  Tri juste         : {_pct(r['tri'])}\n  Bonne catégorie   : {_pct(r['categorie'])}\n"
          f"  Bonne gravité     : {_pct(r['gravite'])}")
    for e in jeu_test.errors(rows):
        print(f"  [{', '.join(g['type'] for g in e['ecarts'])}] {e['titre'][:100]} → "
              + " ; ".join(f"Angor {g['angor']}, relu {g['relu']}" for g in e["ecarts"]))


def main(argv=None):
    p = argparse.ArgumentParser(description="Jeu de test relu à la main")
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tirer", help="classeur Excel à corriger")
    t.add_argument("--n", type=int, default=100)
    t.add_argument("--memoire")
    t.add_argument("--sortie")
    sub.add_parser("importer", help="contrôle et importe un classeur relu").add_argument("classeur")
    sub.add_parser("mesurer", help="affiche les mesures")
    args = p.parse_args(argv)
    return {"tirer": cmd_tirer, "importer": cmd_importer, "mesurer": cmd_mesurer}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
