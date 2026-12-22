"""Profils d'affichage (v0.87, P0 n° 15) : Plateau, Sûreté des sites, Voyageurs ; espaces de la barre, onglet d'ouverture,
ordre du briefing, couche des pays au moment du choix ; le reste derrière « Plus », jamais supprimé."""
import re
from pathlib import Path

APP = Path("docs/app-textes.js").read_text(encoding="utf-8") + Path("docs/app.js").read_text(encoding="utf-8")
HTML = Path("docs/index.html").read_text(encoding="utf-8")
COMPTE = Path("docs/compte.js").read_text(encoding="utf-8")


def _profiles():
    block = APP[APP.index("const PROFILES_UI = {"):APP.index("  };", APP.index("const PROFILES_UI = {"))]
    return dict(re.findall(r"(\w+): \{ spaces: \[([^\]]*)\]", block))


def test_quatre_profils_et_tous_les_espaces_restent_accessibles():
    prof = _profiles()
    assert set(prof) == {"complet", "plateau", "sites", "voyageurs", "habitation", "automobile", "travel", "surete"}
    spaces = set(re.findall(r"'(\w+)'", prof["complet"]))
    assert spaces == set(re.findall(r"(\w+): \[", APP[APP.index("const SPACES = {"):APP.index("\n", APP.index("const SPACES = {"))]))
    for k, v in prof.items():
        assert set(re.findall(r"'(\w+)'", v)) <= spaces, k
    assert "Object.keys(SPACES).filter(k => !PROF().spaces.includes(k))" in APP     # autres espaces derrière « Plus »
    assert 'id="rail-more"' in HTML and 'id="more-pop"' in HTML


def test_briefing_dans_l_ordre_du_profil():
    assert "${PROF().brief.map(k => parts[k]).join('')}" in APP
    for k in ("hot", "sites", "countries", "serious"):
        assert f"      {k}: " in APP[APP.index("const parts = {"):APP.index("el.innerHTML", APP.index("const parts = {"))]


def test_choix_retenu_et_partage_avec_le_compte():
    assert "store.set('vs-profile', k)" in APP and "store.get('vs-profile', 'complet')" in APP
    assert "pr.view_profile" in APP and "store.get('vs-profile', null) == null" in APP   # le choix de l'appareil prime
    assert 'name="view_profile"' in COMPTE and "ls.set('vs-profile', np.view_profile)" in COMPTE


def test_textes_bilingues_et_mobile():
    for k in ("mp_spaces", "mp_profile", "prof_set", "prof", "prof_d"):
        assert APP.count(f" {k}: ") == 2, k
    assert "...PROF().spaces.slice(0, 4).map(k => [k, SPACE_ICON[k], 'sp_' + k])" in APP
    assert "k.startsWith('prof:')" in APP and "k.startsWith('sp:')" in APP


def test_accueil_par_metier_v0177():
    from veille import model
    block = APP[APP.index("const PROFILES_UI = {"):APP.index("  };", APP.index("const PROFILES_UI = {"))]
    cats = re.findall(r"cats: \[([^\]]*)\]", block)
    assert len(cats) == 4 and all(c in model.CATEGORIES for x in cats for c in re.findall(r"'(\w+)'", x))
    demo = Path("docs/coordination-demo.js").read_text(encoding="utf-8")
    assert [set(re.findall(r"'(\w+)'", x)) for x in cats] == [set(re.findall(r"'(\w+)'", x)) for x in re.findall(r"risks: \[([^\]]+)\]", demo)][:4]   # mêmes risques que les 4 plateaux
    assert block.count("brief: ['job'") == 4 and "function jobEvents()" in APP
    assert all(f'value="{k}"' in COMPTE for k in ("habitation", "automobile", "travel", "surete"))
