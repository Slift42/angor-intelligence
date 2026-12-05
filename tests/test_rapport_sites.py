"""Rapport de mes sites (v0.33) : page réservée (données du coffre), imprimable, sans donnée personnelle superflue."""
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_page_reservee_et_imprimable():
    html = (DOCS / "rapport-sites.html").read_text(encoding="utf-8")
    assert 'name="robots" content="noindex"' in html and 'data-need="data.js data_older.js"' in html
    assert "@media print" in html and "break-before: page" in html and "size: A4" in html


def test_calculs_et_echappement():
    js = (DOCS / "rapport-sites.js").read_text(encoding="utf-8")
    assert "12742 * Math.asin" in js                                   # distance (haversine)
    assert "now - 2 * S.days * DAY" in js and "length: 13" in js       # période précédente et 13 semaines
    assert "'compte'" in js and "'navigateur'" in js and "seen.has(key)" in js   # trois sources de sites, sans doublon
    assert "S.profile.email" not in js                                 # pas d'e-mail dans le rapport
    assert "rapport-sites.html" in (DOCS / "compte.js").read_text(encoding="utf-8")
