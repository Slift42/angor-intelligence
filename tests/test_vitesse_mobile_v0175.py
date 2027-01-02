"""v0.175 : bibliothèques lourdes à la demande, textes de la carte à part, règles pour le doigt."""
import re
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def read(f):
    return (DOCS / f).read_text(encoding="utf-8")


def test_bibliotheques_a_la_demande():
    for page in ("index.html", "coordination.html", "kpi.html"):
        s = read(page)
        assert "chart.umd" not in s and 'src="lib-lazy.js' in s, page
    assert "maplibre-gl.js" not in read("index.html") and "AngorLib('vendor/maplibre/maplibre-gl.js')" in read("app.js")
    for f in ("app-fiches.js", "coordination.js", "kpi-lib.js"):
        assert "AngorLib('vendor/chartjs/chart.umd.min.js')" in read(f), f


def test_textes_a_part_et_complets():
    app, txt, page = read("app.js"), read("app-textes.js"), read("index.html")
    assert "const I18N = window.AngorTextes" in app and page.index("app-textes.js") < page.index('src="app.js')
    fr, en = txt.split("\n  en: {", 1) if "\n  en: {" in txt else txt.split("\nen: {", 1)
    assert "'app-textes.js'" in read("sw.js") and len(fr) > 20000 and len(en) > 20000


def test_regles_mobiles():
    css = read("brand.css")
    assert re.search(r"textarea \{ font-size: 16px !important", css) and "min-height: 40px" in css
