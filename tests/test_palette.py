"""Palette Ctrl+K (v0.81, P0 n° 8) : une seule recherche pour pays, onglets, actions, crises, points chauds, sites, villes,
événements et rapports ; raccourcis clavier."""
from pathlib import Path

APP = Path("docs/app-textes.js").read_text(encoding="utf-8") + Path("docs/app.js").read_text(encoding="utf-8")


def test_raccourcis_et_navigation_clavier():
    assert "(ev.key === 'k' || ev.key === 'K') && (ev.ctrlKey || ev.metaKey)" in APP
    assert "ev.key === '/' && !typing" in APP   # « / » ne vole pas la frappe dans un champ
    assert "ev.key === 'ArrowDown' || ev.key === 'ArrowUp'" in APP and "function markSearch(i)" in APP


def test_types_de_resultats_et_actions():
    for k in ("sr_tabs", "sr_actions", "sr_crises", "sr_hot", "sr_quick"):
        assert APP.count(f"{k}:") == 2, k          # français et anglais
    for a in ("buddy", "reliable", "theme", "lang", "refresh", "help"):
        assert APP.count(f"act_{a}:") == 2 and f"k === '{a}'" in APP
    assert "data-tab-go=" in APP and "data-crisis-go=" in APP and "openCrisis(cr.dataset.crisisGo)" in APP
