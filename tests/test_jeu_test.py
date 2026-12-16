"""Jeu de test relu à la main (v0.84, plan qualité P0 n° 6) : veille/jeu_test.py et tools/jeu_test.py."""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import fiabilite, jeu_test, press

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 16, 10, tzinfo=timezone.utc)
COUNTRIES = ["FR", "NG", "MX", "IN", "BR", "KE", "PK", "US", "ID", "CO"]
CATS = ["attack", "unrest", "flood", "crime", "health", "infrastructure", "earthquake"]


def _ev(i, status="ok", nature="presse", days=1, **kw):
    ev = {"id": f"{nature}-{status}-{i}", "source": {"presse": "Press", "gdelt": "GDELT"}.get(nature, "USGS"),
          "sources": [{"name": f"Média {i % 12}", "url": "https://exemple.org"}], "tags": ["press"] if nature == "presse" else [],
          "category": CATS[i % len(CATS)], "severity": 1 + i % 4, "title": f"Titre {nature} {status} {i}",
          "date": (NOW - timedelta(days=days, hours=i % 20)).isoformat(), "lang": ["fr", "en", "es", "ar"][i % 4],
          "country": COUNTRIES[i % 10], "place": "Ville", "precision": "city", "url": f"https://exemple.org/{i}",
          "triage": {"status": status}}
    if nature == "gdelt":
        ev["headline"] = ev["title"]
    return {**ev, **kw}


def _events():
    out = []
    for i in range(400):
        out.append(_ev(i, days=1 + i % 25))
        if i % 3 == 0:
            out += [_ev(i, nature="gdelt", days=2 + i % 20), _ev(i, nature="officielle", days=3 + i % 20),
                    _ev(i, status="context", days=4 + i % 20), _ev(i, status="noise", nature="gdelt", days=5 + i % 20)]
    return out


def _row(i=0, **kw):
    row = {"id": f"p{i}", "lot": "2026-12", "date": NOW.isoformat(), "nature": "presse", "source": "Média", "langue": "en",
           "titre": "Bomb blast kills 12 at market in Maiduguri", "url": "https://exemple.org", "publie": True,
           "categorie_angor": "attack", "gravite_angor": 4, "pays_angor": "NG", "lieu_angor": "Maiduguri", "precision_angor": "city",
           "garder": True, "categorie": "attack", "gravite": 4, "pays": "NG", "lieu": "juste", "commentaire": ""}
    return {**row, **kw}


# ------------------------------------------------------------------ tirage
def test_tirage_varie_reproductible_et_parts_respectees():
    rows = jeu_test.draw(_events(), NOW)
    assert len(rows) == 100 and len({r["id"] for r in rows}) == 100
    assert rows == jeu_test.draw(list(reversed(_events())), NOW)         # même mois, même mémoire : même tirage
    assert sum(r["publie"] for r in rows) == 75
    assert {r["pays_angor"] for r in rows} == set(COUNTRIES)
    per = [sum(r["pays_angor"] == c for r in rows) for c in COUNTRIES]
    assert max(per) - min(per) <= 8                                      # aucun pays ne domine
    stories = [(r["pays_angor"], r["categorie_angor"], r["date"][:10]) for r in rows]
    assert len(set(stories)) == len(stories)                             # pas deux fois le même événement


def test_tirage_ecarte_ce_qui_ne_se_mesure_pas():
    evs = [_ev(1), _ev(2, days=45), _ev(3, status="pending"), _ev(4, status="invalid"),
           _ev(5, triage={"status": "ok", "analyst": True}), _ev(6), _ev(7, title="Déjà étiqueté")]
    rows = jeu_test.draw(evs, NOW, skip_ids={"presse-ok-6"}, skip_titles={press.norm("Déjà étiqueté")})
    assert [r["id"] for r in rows] == ["presse-ok-1"]


def test_parts_manquantes_reportees():
    rows = jeu_test.draw([_ev(i, days=1 + i % 25) for i in range(400)], NOW, n=40)   # presse publiée seulement
    assert len(rows) == 40 and all(r["publie"] for r in rows)


def test_les_titres_de_contexte_du_fil_sont_tirables():
    store = {"events": {}, "news": {
        "press-1": {"id": "press-1", "source": "Média", "title": "Police arrest suspect", "url": "https://exemple.org", "category": "crime",
                    "severity": 2, "country": "KE", "place": "Nairobi", "lang": "en", "date": NOW.isoformat(),
                    "context": "arrestation ou suites"},
        "press-2": {"id": "press-2", "source": "Média", "title": "Sur la carte", "url": "u", "category": "crime", "date": NOW.isoformat()}}}
    rows = jeu_test.draw(jeu_test.candidates(store), NOW)
    assert [r["id"] for r in rows] == ["press-1"]
    assert rows[0]["publie"] is False and rows[0]["source"] == "Média" and "écartée : arrestation ou suites" in rows[0]["doutes"]


def test_titres_des_autres_jeux_exclus():
    assert len(jeu_test.known_titles()) > 1500


def test_motifs_de_doute():
    ev = _ev(1, title="Bomb blast kills 12 at market in Maiduguri", category="flood", severity=4, precision="country")
    d = jeu_test.to_row(ev, "2026-12")["doutes"]
    assert d[0] == "gravité élevée, une seule source" and d[1] == "placée au centre du pays" and "mots-clés" in d[2]
    d = jeu_test.to_row(_ev(1, status="noise", title="Bomb blast kills 12 at market"), "2026-12")["doutes"]
    assert d == ["écartée alors que le titre donne un bilan"]


# ------------------------------------------------------------------ mesure
def test_mesure_publie_et_regles_du_jour():
    rows = [_row(0), _row(1, gravite=3), _row(2, categorie="terrorism"),      # même famille : catégorie juste
            _row(3, pays="TD", lieu="faux"), _row(4, garder=False, titre="Minister visits market"),
            _row(5, publie=False), _row(6, publie=False, garder=False, titre="Recette de cuisine")]
    m = jeu_test.measure(rows)
    p = m["publie"]
    assert (p["tri"]["ok"], p["tri"]["n"]) == (4, 5)
    assert (p["ecartees_a_tort"]["ok"], p["ecartees_a_tort"]["n"]) == (1, 2)
    assert p["categorie"]["taux"] == 1 and p["gravite"]["ok"] == 3 and (p["gravite_haute"], p["gravite_basse"]) == (1, 0)
    assert p["pays"]["ok"] == 3 and p["lieu"]["ok"] == 3
    assert m["regles"]["tri"]["taux"] == 1        # les règles du jour jugent bien les 7 titres, y compris l'écartée à tort


def test_source_officielle_hors_du_tri_rejoue():
    m = jeu_test.measure([_row(0, nature="officielle", titre="M 5.2 - 10 km S of X")])
    assert m["regles"]["tri"] == {"ok": 0, "n": 0, "taux": None, "bas": None, "haut": None}


def test_intervalle_de_confiance():
    r = jeu_test.rate(80, 100)
    assert r["taux"] == 0.8 and 0.70 < r["bas"] < 0.72 and 0.86 < r["haut"] < 0.88
    assert jeu_test.rate(10, 10)["haut"] == 1 and jeu_test.rate(10, 10)["bas"] < 0.75


def test_erreurs_les_plus_genantes_d_abord():
    out = jeu_test.errors([_row(0), _row(1, gravite=2), _row(2, garder=False)])
    assert [e["ecarts"][0]["type"] for e in out] == ["tri", "gravite"]
    assert out[1]["ecarts"][0] == {"type": "gravite", "angor": 4, "relu": 2}


def test_exemples_de_types_varies():
    gaps = jeu_test.errors([_row(i, garder=False) for i in range(20)] + [_row(30, gravite=2), _row(31, lieu="faux")])
    assert [e["ecarts"][0]["type"] for e in jeu_test.examples(gaps, 5)] == ["tri", "gravite", "lieu", "tri", "tri"]
    assert jeu_test.examples([]) == []


# ------------------------------------------------------------------ passage du robot
def test_run_sans_jeu_ne_fait_rien(tmp_path):
    state = {}
    assert jeu_test.run(state, NOW, path=tmp_path / "absent.csv") is None and state == {}


def test_run_une_mesure_par_mois_et_recul_signale(tmp_path, monkeypatch):
    path, state, logs = tmp_path / "jeu.csv", {}, []
    jeu_test.save([_row(i) for i in range(40)], path)
    first = jeu_test.run(state, NOW, logs.append, path)
    jeu_test.run(state, NOW + timedelta(days=3), logs.append, path)
    assert first["mesure"] and list(state["jeu_test"]) == ["2026-12"] and not logs
    monkeypatch.setattr(jeu_test.press, "is_event", lambda t, c: False)      # règle devenue trop stricte
    later = jeu_test.run(state, NOW + timedelta(days=31), logs.append, path)
    assert later["recul"] == 1.0 and "recule" in logs[0] and [h["mois"] for h in later["historique"]] == ["2026-12", "2027-01"]
    jeu_test.save([_row(i) for i in range(50)], path)                        # jeu agrandi : pas comparable
    assert jeu_test.run(state, NOW + timedelta(days=62), logs.append, path)["recul"] is None
    json.dumps(later)


def test_run_trop_peu_de_fiches(tmp_path):
    jeu_test.save([_row(0)], tmp_path / "jeu.csv")
    assert jeu_test.run({}, NOW, path=tmp_path / "jeu.csv")["mesure"] is False


def test_page_recoit_le_jeu(monkeypatch):
    assert fiabilite.payload({}, {}, [], NOW)["jeu_test"] is None
    seen = {}
    monkeypatch.setattr(fiabilite.publish, "write_js", lambda name, var, data: seen.update(data))
    fiabilite.write({}, {}, [], NOW, jeu={"n": 3})
    assert seen["jeu_test"] == {"n": 3}


def test_collecte_transmet_le_jeu_et_n_est_jamais_bloquee(monkeypatch):
    import collecte
    monkeypatch.setattr(collecte.jeu_test, "run", lambda *a: 1 / 0)
    monkeypatch.setattr(collecte, "log", lambda m: None)
    assert collecte._safe_jeu_test({"state": {}}, NOW) is None
    assert '"jeu_test": _safe_jeu_test(store, now)' in (ROOT / "collecte.py").read_text(encoding="utf-8")


# ------------------------------------------------------------------ classeur Excel : tirer → corriger → importer
@pytest.fixture
def tool(tmp_path, monkeypatch):
    pytest.importorskip("openpyxl")
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("outil_jeu_test", ROOT / "tools" / "jeu_test.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(jeu_test, "PATH", tmp_path / "jeu_test.csv")
    return mod


def _fill(path, tool, edits):
    """edits : {numéro de fiche: {colonne: valeur}}."""
    from openpyxl import load_workbook
    wb = load_workbook(path)
    ws = wb[tool.TAB]
    col = {c[0]: i for i, c in enumerate(tool.COLS, 1)}
    for num, values in edits.items():
        for f, v in values.items():
            ws.cell(tool.HEAD_ROW + num, col[f]).value = v
    wb.save(path)


def test_aller_retour_du_classeur(tool, tmp_path, capsys):
    evs = {e["id"]: e for e in _events()}
    first = next(iter(evs.values()))
    first["title"] = "=1+1 عنوان عربي"                                    # jamais une formule ; écriture non latine conservée
    recent = {"date": (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat(timespec="seconds")}
    store = tmp_path / "store.json"
    store.write_text(json.dumps({"events": {k: {**v, **recent} for k, v in evs.items()}}), encoding="utf-8")
    out = tmp_path / "jeu.xlsx"
    tool.main(["tirer", "--memoire", str(store), "--sortie", str(out), "--n", "20"])
    ok = {"relu": "oui", "lieu": "juste", "garder": "oui"}
    _fill(out, tool, {1: {**ok, "categorie": "Épidémie", "gravite": 3, "pays": "fr"}, 2: {"relu": "oui", "garder": "non"},
                      3: {**ok, "categorie": "Licorne"}, 4: {**ok, "pays": "ZZ"}})
    assert tool.main(["importer", str(out)]) == 1                          # 2 lignes en erreur, signalées
    text = capsys.readouterr().out
    assert "2 fiche(s) importée(s), 16 non relue(s), 2 en erreur" in text
    assert f"ligne {tool.HEAD_ROW + 3} : catégorie inconnue" in text and "pays inconnu : « ZZ »" in text
    rows = jeu_test.load()
    a = next(r for r in rows if r["garder"])
    assert (a["categorie"], a["gravite"], a["pays"]) == ("health", 3, "FR") and a["date"][:4] == recent["date"][:4]
    tool.main(["mesurer"])
    assert "2 fiches relues (trop peu pour conclure)" in capsys.readouterr().out
    # second tirage : classeur existant conservé, fiches déjà relues jamais retirées
    tool.main(["tirer", "--memoire", str(store), "--sortie", str(out), "--n", "20"])
    assert (tmp_path / "jeu_2.xlsx").exists()
    again, _, _ = tool.read_workbook(tmp_path / "jeu_2.xlsx", {"FR"})
    assert again == []


def test_titre_jamais_lu_comme_une_formule(tool, tmp_path):
    from openpyxl import load_workbook
    row = jeu_test.to_row(_ev(1, title='=HYPERLINK("x") عنوان'), "2026-12")
    tool.write_workbook([row], tmp_path / "x.xlsx")
    ws = load_workbook(tmp_path / "x.xlsx")[tool.TAB]
    c = ws.cell(tool.HEAD_ROW + 1, [x[0] for x in tool.COLS].index("titre") + 1)
    assert c.data_type == "s" and c.value == row["titre"]


def test_titre_etranger_traduit_ou_a_traduire(tool, tmp_path):
    from openpyxl import load_workbook
    evs = [_ev(1, title="폭우 피해", lang="ko"), _ev(2, title="Überschwemmung", lang="de", title_fr="Inondation"), _ev(3, lang="en")]
    tool.write_workbook([jeu_test.to_row(e, "2026-12") for e in evs], tmp_path / "x.xlsx")
    ws = load_workbook(tmp_path / "x.xlsx")[tool.TAB]
    k = [x[0] for x in tool.COLS].index("traduction") + 1
    cells = [ws.cell(tool.HEAD_ROW + i, k) for i in (1, 2, 3)]
    assert cells[0].value == "traduire" and "translate.google.com" in cells[0].hyperlink.target
    assert cells[1].value == "Inondation" and not cells[2].value


def test_jeu_publie_valide_s_il_existe():
    """Dès que Stef publie config/jeu_test.csv : aucun titre commun avec les jeux de réglage, étiquettes valides."""
    rows = jeu_test.load()
    assert not {press.norm(r["titre"]) for r in rows} & jeu_test.known_titles()
    assert all(r["categorie"] in jeu_test.CATEGORIES or not r["garder"] for r in rows)


def test_page_affiche_le_jeu():
    js = (ROOT / "docs" / "fiabilite.js").read_text(encoding="utf-8")
    assert "testSet(D.jeu_test)" in js
    sys.path.insert(0, str(ROOT / "tools"))
    d = json.loads((ROOT / "tools" / "i18n_en.json").read_text(encoding="utf-8"))
    for text in ("Tri juste", "Bon pays", "Bonne catégorie", "juste", "approximatif", "faux"):
        assert text in d, text      # libellés courts que l'extraction automatique ne repère pas
