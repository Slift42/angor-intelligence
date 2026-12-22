"""Menu du compte sur la carte (v0.38) : accès visible à Angor Coordination et à l'administration."""
import re
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_menu_present_sur_la_carte():
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    assert 'id="acct-pop"' in html and 'aria-haspopup="menu"' in html
    assert 'href="compte.html"' in html          # sans session, l'avatar reste un lien vers la connexion


def test_menu_mene_aux_pages_operations_selon_les_droits():
    js = (DOCS / "app-textes.js").read_text(encoding="utf-8") + (DOCS / "app.js").read_text(encoding="utf-8")
    for page in ("coordination.html", "coordination-admin.html", "admin.html", "compte.html"):
        assert page in js
    assert "ACC.ops.rank >= 5" in js                       # back-office : administrateur des opérations
    assert "p.role === 'admin'" in js                      # administration : administrateur de la plateforme
    assert "ops_members?select=ops_role" in js


def test_libelles_dans_les_deux_langues():
    js = (DOCS / "app-textes.js").read_text(encoding="utf-8") + (DOCS / "app.js").read_text(encoding="utf-8")
    for k in ("am_center", "am_bo", "am_logout", "am_roles", "am_platform", "m_ops"):
        assert len(re.findall(rf"\b{k}:", js)) == 2, k


def test_icones_du_menu():
    icons = (DOCS / "vendor" / "icons.js").read_text(encoding="utf-8")
    for name in ("log-out", "radar", "settings-2", "shield", "user"):
        assert f'"{name}":' in icons
