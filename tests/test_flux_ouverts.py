"""Flux ouverts adaptés à un outil interne (v0.98, plan P0 n° 20) : exports CSV, JSON et RSS de la liste filtrée et de la
semaine d'un pays, construits dans le navigateur (rien de plus n'est publié) ; llms.txt décrit les données sans en
contenir ; le CSV du bilan des anticipations existe déjà (KPI alertes, v0.90)."""
from pathlib import Path

APP = Path("docs/app-textes.js").read_text(encoding="utf-8") + Path("docs/app.js").read_text(encoding="utf-8")
LLMS = Path("docs/llms.txt").read_text(encoding="utf-8")


def test_exports_trois_formats_dans_la_liste_et_le_pays():
    assert "function exportEvents(list, fmt, name)" in APP and "const EXP_COLS = [" in APP
    assert 'id="btn-export-fmt"' in Path("docs/index.html").read_text(encoding="utf-8")
    assert "data-exp-country=" in APP and "exportEvents(sorted(visible())" in APP
    assert "!hiddenByReliable(e)" in APP[APP.index("const exc = ev.target.closest('[data-exp-country]')"):][:400]   # mode fiable
    for k in ("exp_title", "exp_country", "exp_done", "exp_none"):
        assert APP.count(f" {k}: ") == 2, k
    assert "'\\uFEFF' + [EXP_COLS.join(';')" in APP                                  # CSV lisible par Excel


def test_rss_echappe_et_aucune_donnee_personnelle():
    block = APP[APP.index("function exportEvents"):APP.index("const expButtons")]
    assert "'&': '&amp;'" in block and "'<': '&lt;'" in block
    for private in ("email", "user", "site.name", "_near"):
        assert private not in block, private


def test_llms_txt_decrit_sans_donner():
    assert LLMS.startswith("# Angor Intelligence") and "des événements, jamais des personnes" in LLMS
    for k in ("date_utc", "gravite", "cote", "detection_auto", "lien"):
        assert f"`{k}`" in LLMS, k
    assert "couverture.js" in LLMS and "data.js" not in LLMS                         # rien de réservé n'est pointé
