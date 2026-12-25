"""v0.195 : les scripts d'une page sont annoncés en tête (la CSP en <meta> empêche le navigateur de les anticiper)."""
import re
from pathlib import Path

from veille.publish import preload_scripts

DOCS = Path(__file__).resolve().parent.parent / "docs"


def test_chaque_page_annonce_ses_scripts():
    n = 0
    for page in DOCS.glob("*.html"):
        t = page.read_text(encoding="utf-8")
        if "<!-- préchargement -->" not in t:
            continue
        n += 1
        pre = re.findall(r'<link rel="preload" as="script" href="([^"]+)">', t)
        assert pre == list(dict.fromkeys(re.findall(r'<script\b[^>]*\bsrc="([^"]+)"', t))), page.name
        assert t.index("Content-Security-Policy") < t.index("préchargement"), page.name
        assert preload_scripts(t) == t, page.name
    assert n > 20


def test_page_sans_csp_inchangee():
    t = '<head><meta name="viewport" content="x"></head><script src="a.js"></script><script src="b.js"></script>'
    assert preload_scripts(t) == t
