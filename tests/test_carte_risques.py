"""Carte mondiale des risques « à l'instant T » (docs/carte-risques.html, suivi n° 90) : deux versions (clients,
marketing), données réservées, aucune ressource externe, liens d'accès."""
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_page_et_donnees():
    html = (DOCS / "carte-risques.html").read_text(encoding="utf-8")
    assert 'name="robots" content="noindex"' in html and 'data-need="data.js data_older.js calendar.js risk_history.js"' in html
    assert "@page { size: A3 landscape" in html and "googleapis" not in html and "unpkg" not in html


def test_deux_versions_sans_sites_en_marketing():
    js = (DOCS / "carte-risques.js").read_text(encoding="utf-8")
    assert "['clients', 'Clients'], ['marketing', 'Marketing']" in js
    assert "if (!mkt) for (const s of S.sites)" in js and "const siteCol = !mkt ?" in js     # sites : version clients seulement
    assert "sans garantie d’exhaustivité" in js and "const esc = " in js
    assert "http://" not in js.replace("http://www.w3.org/2000/svg", "")


def test_liens():
    assert "carte-risques.html" in (DOCS / "compte.js").read_text(encoding="utf-8")
    assert "carte-risques.html" in (DOCS / "foresight.js").read_text(encoding="utf-8")
