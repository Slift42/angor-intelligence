"""Page « Risques à venir » (chaînes de risque, étape 3, v0.33) : données réservées, attribution Open-Meteo,
échappement, liens d'accès."""
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_page_reservee_et_attribuee():
    html = (DOCS / "risques.html").read_text(encoding="utf-8")
    assert 'name="robots" content="noindex"' in html and 'data-need="chains.js"' in html
    assert "vendor/leaflet/leaflet.js" in html and "unpkg" not in html and "googleapis" not in html
    js = (DOCS / "risques.js").read_text(encoding="utf-8")
    assert "Open-Meteo" in js and "open-meteo.com" in js and "sans garantie d’exhaustivité" in js


def test_echappement_et_niveaux():
    js = (DOCS / "risques.js").read_text(encoding="utf-8")
    assert "const esc = " in js and "innerHTML" in js
    # seuils identiques au moteur (docs/foresight-chains.js)
    eng = (DOCS / "foresight-chains.js").read_text(encoding="utf-8")
    assert "surveiller: 0.25, prealerte: 0.5, alerte: 0.8" in js and "surveiller: 0.25, prealerte: 0.5, alerte: 0.8" in eng


def test_liens_d_acces():
    assert "risques.html" in (DOCS / "compte.js").read_text(encoding="utf-8")
    assert "risques.html" in (DOCS / "foresight.js").read_text(encoding="utf-8")
