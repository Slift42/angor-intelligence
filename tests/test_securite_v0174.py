"""v0.174 : politique de sécurité des pages, liens publiés en http(s) seulement, données lues sans eval."""
import re
from pathlib import Path

from veille import publish

DOCS = Path(__file__).resolve().parents[1] / "docs"
PAGES = sorted(DOCS.glob("*.html"))


def test_chaque_page_a_la_politique_et_aucun_script_en_ligne():
    assert len(PAGES) > 25
    for p in PAGES:
        s = p.read_text(encoding="utf-8")
        csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', s)
        assert csp, p.name
        assert s.index("Content-Security-Policy") < s.index("<script"), p.name          # avant le premier script
        assert "wss:" in csp.group(1), p.name          # messagerie de crise (temps réel)
        assert "script-src 'self' blob:;" in csp.group(1) and "object-src 'none'" in csp.group(1), p.name
        assert not re.search(r"<script(?![^>]*\bsrc=)", s), p.name
        assert not re.search(r"<[^>]+\son[a-z]+=", s), p.name


def test_aucun_gestionnaire_ni_eval_dans_les_scripts():
    for p in DOCS.glob("*.js"):
        s = p.read_text(encoding="utf-8")
        assert not re.search(r"\son(error|load|click)=\"", s), p.name
        assert not re.search(r"\beval\)?\(|new Function\(", s), p.name


def test_liens_pieges_vides():
    d = publish.clean_links({"events": [{"url": "javascript:alert(1)", "sources": [{"url": "data:text/html,x"}, {"url": "https://a.fr"}]}],
                             "news": [{"url": "HTTPS://b.fr/x", "source_url": " javascript:1"}], "url": "http://c.fr"})
    e, n = d["events"][0], d["news"][0]
    assert e["url"] == "" and [s["url"] for s in e["sources"]] == ["", "https://a.fr"]
    assert n["url"] == "HTTPS://b.fr/x" and n["source_url"] == "" and d["url"] == "http://c.fr"


def test_liens_des_prestataires_filtres():
    lib, page = ((DOCS / f).read_text(encoding="utf-8") for f in ("providers-lib.js", "prestataire.js"))
    assert "const web = u =>" in lib and page.count("AP.web(") >= 4
