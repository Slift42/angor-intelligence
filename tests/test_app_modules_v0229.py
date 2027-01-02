"""v0.229 : app.js découpé. Chaque nom qu'un module prend dans « HUB » existe bien dans app.js, et chaque module est chargé avant lui."""
import re

from tests.app_js import DOCS, MODULES


def test_acces_complet_et_ordre_de_chargement():
    app, page = (DOCS / "app.js").read_text(encoding="utf-8"), (DOCS / "index.html").read_text(encoding="utf-8")
    offered = set(re.findall(r"\bget ([\w$]+)\(\)", app[app.index("const PARTS = {}, HUB = {"):app.index("const D = window.VS_DATA")]))
    for f in MODULES:
        src = (DOCS / f).read_text(encoding="utf-8")
        src = src[src.index("'use strict';"):]
        taken = re.search(r"const \{([^}]*)\} = HUB;", src)
        names = {n.strip() for n in taken[1].split(",") if n.strip()} | set(re.findall(r"(?<![\w$.])HUB\.([\w$]+)", src))
        assert not names - offered, f"{f} : {sorted(names - offered)} absent(s) de « HUB » (docs/app.js)"
        assert page.index(f'src="{f}?v=') < page.index('src="app.js?v='), f
        name = "AngorApp" + f[4:-3].capitalize()
        assert f"window.{name}(HUB)" in app, f


def test_app_js_reste_lisible():
    """Garde-fou de la dette : une nouvelle rubrique va dans un module, pas dans app.js."""
    assert (DOCS / "app.js").read_text(encoding="utf-8").count("\n") < 2100
