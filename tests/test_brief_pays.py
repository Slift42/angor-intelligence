"""Brief pays en un clic (v0.86, P0 n° 14) : frise des 7 derniers jours dans la fiche pays, résumé automatique, faits
marquants et synthèse rédigée par le relais IA (tâche « brief » existante), sources citées, rien de l'utilisateur envoyé."""
from pathlib import Path

APP = Path("docs/app-textes.js").read_text(encoding="utf-8") + Path("docs/app.js").read_text(encoding="utf-8")
CSS = Path("docs/app.css").read_text(encoding="utf-8")
WORKER = Path("tools/buddy-worker.js").read_text(encoding="utf-8")


def _fn(name):
    i = APP.index(f"function {name}(")
    return APP[i:APP.index("\n  }\n", i)]


def test_section_dans_la_fiche_pays_et_textes_bilingues():
    assert "${countryFacts(iso)}\n      ${hotSection(iso)}\n      ${weekSection(iso)}" in APP      # v0.208 : l'essentiel d'abord
    for k in ("wk_title", "wk_none", "wk_auto", "wk_top", "wk_of", "wk_ai", "wk_ai_busy", "wk_ai_fail", "wk_ai_note", "wk_q"):
        assert APP.count(f"{k}:") == 2, k          # français et anglais
    assert ".wk-strip" in CSS and "repeat(7, minmax(0, 1fr))" in CSS


def test_sept_jours_mode_fiable_respecte():
    f = _fn("weekData")
    assert "length: 7" in f and "hiddenByReliable(e)" in f and "e.country === iso" in f


def test_ia_par_la_tache_brief_existante_et_sources_citees():
    assert "aiCall('brief', t('wk_q'" in APP and "brief: {" in WORKER   # pas de nouvelle tâche à recopier dans le Worker
    ctx = _fn("weekContext")
    assert "srcNames(e)" in ctx and "advisories" in ctx and ".slice(0, 40)" in ctx
    assert "sites" not in ctx and "SITE" not in ctx and "prefs" not in ctx   # rien de l'utilisateur
    assert "Cite les sources entre crochets" in APP and "Cite sources in brackets" in APP


def test_reponse_de_l_ia_echappee():
    f = _fn("weekAiHtml")
    assert f.split("return ")[1].startswith("esc(text)")


def test_clic_sur_un_jour_et_bouton_ia():
    assert "closest('[data-wk-day]')" in APP and "closest('[data-wk-ai]')" in APP
    assert "AI_URL && evs.length" in APP           # bouton seulement si le relais IA est configuré
