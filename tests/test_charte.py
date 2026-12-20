"""Charte graphique « Cartographe » (v0.150) : polices auto-hébergées, jetons, logo sur chaque page."""
from pathlib import Path
import re

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_polices_de_la_charte_auto_hebergees():
    css = (DOCS / "vendor" / "fonts" / "fonts.css").read_text(encoding="utf-8")
    for fam in ("Newsreader", "Inter", "JetBrains Mono"):
        assert f"font-family: '{fam}'" in css, fam
    for u in re.findall(r"url\(files/([^)]+)\)", css):
        assert (DOCS / "vendor" / "fonts" / "files" / u).exists(), u
    assert "googleapis" not in css and "Instrument" not in css


def test_chaque_page_charge_la_charte_et_porte_le_logo():
    for p in DOCS.glob("*.html"):
        s = p.read_text(encoding="utf-8")
        assert "brand.css?v=" in s, p.name
        if 'class="brand"' in s or "brand-name" in s:
            assert 'class="logo-mark' in s, p.name


def test_jetons_papier_et_encre():
    acc = (DOCS / "account.css").read_text(encoding="utf-8")
    assert "--bg: #F3EFE6" in acc and "--bg: #14171C" in acc and '"Inter"' in acc
    brand = (DOCS / "brand.css").read_text(encoding="utf-8")
    assert "--brand-red: #C8452C" in brand and "--brand-red: #E0613F" in brand and "--serif:" in brand
    assert (DOCS / "icons" / "logo.svg").exists()


def test_carte_et_graphiques_aux_couleurs_v0151():
    app = (DOCS / "app.js").read_text(encoding="utf-8")
    assert "function paperStyle(gl)" in app and "else if (!dark && mode !== 'bright') paperStyle(gl)" in app
    assert "#1A2536" not in app and "'#257de0'" not in (DOCS / "coordination.js").read_text(encoding="utf-8")
    assert "--sev4: #F0584A" in (DOCS / "app.css").read_text(encoding="utf-8")


def test_animations_et_ornements_v0152():
    brand = (DOCS / "brand.css").read_text(encoding="utf-8")
    for k in ("@keyframes lm-draw", ".boot {", ".card h2::before", "--contour-img", "footer.foot-legal::before", "html.theme-anim"):
        assert k in brand, k
    assert brand.count("prefers-reduced-motion") >= 1 and ".boot { display: none; }" in brand
    idx = (DOCS / "index.html").read_text(encoding="utf-8")
    assert 'class="boot" id="boot"' in idx and 'pathLength="100"' in idx
    assert "b.classList.add('gone')" in (DOCS / "app.js").read_text(encoding="utf-8")
