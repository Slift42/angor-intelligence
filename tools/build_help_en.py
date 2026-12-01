"""Pages anglaises générées depuis les pages françaises – v0.29 (aide), v0.31 (méthode).

    docs/aide.html          → docs/help.html          (traductions : tools/aide_en.json)
    docs/methodologie.html  → docs/methodology.html   (traductions : tools/methodo_en.json ; les tableaux remplis par
                              le script de la page lisent <html lang> et les champs anglais de foresight_method.js)


La page française reste la seule source : on la modifie, puis on relance ce script. Chaque texte de la page (nœud de
texte, aria-label, title, alt, placeholder) est cherché dans tools/aide_en.json (texte français, espaces normalisés →
texte anglais). Le balisage, les ancres (#apercu…) et le style sont recopiés à l'identique.

    python tools/build_help_en.py            # régénère docs/help.html et docs/methodology.html
    python tools/build_help_en.py --check    # liste les textes sans traduction (code de sortie 1), sans rien écrire

Un texte nouveau ou modifié dans aide.html sans traduction fait échouer tests/test_help_en.py : ajoutez la ligne
correspondante dans tools/aide_en.json (le message d'erreur donne le texte exact à traduire).
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "aide.html"
OUT = ROOT / "docs" / "help.html"
MAP = ROOT / "tools" / "aide_en.json"
PAGES = {"help": (SRC, OUT, MAP),
         "methodology": (ROOT / "docs" / "methodologie.html", ROOT / "docs" / "methodology.html",
                         ROOT / "tools" / "methodo_en.json")}
NOTICE = "<!-- Généré par tools/build_help_en.py depuis docs/{src} : ne pas modifier à la main. -->"

_TOKEN_RE = re.compile(r"(<!--.*?-->|<[^>]+>)", re.S)
_CONTENT_RE = re.compile(r'(\scontent=")([^"]*)(")')
_ATTR_RE = re.compile(r'(\s(?:aria-label|title|alt|placeholder)=")([^"]*)(")')
# liens entre les versions française et anglaise (aide, méthode), dans cet ordre
_SWAPS = [('<html lang="fr">', '<html lang="en">'),
          ('href="aide.html', 'href="help.html'),
          ('href="help.html" hreflang="en" lang="en"', 'href="aide.html" hreflang="fr" lang="fr"'),
          ('href="methodologie.html', 'href="methodology.html'),
          ('href="methodology.html" hreflang="en" lang="en"', 'href="methodologie.html" hreflang="fr" lang="fr"')]


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def load_map(path=MAP):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def translate(src, mapping, src_name="aide.html"):
    """(html anglais, textes sans traduction, clés utilisées)."""
    missing, used = [], set()

    def tr(raw, escape):
        text = norm(html.unescape(raw))
        if not text:
            return raw
        if text not in mapping:
            missing.append(text)
            return raw
        used.add(text)
        lead = raw[: len(raw) - len(raw.lstrip())]
        trail = raw[len(raw.rstrip()):]
        return lead + escape(mapping[text]) + trail

    out, skip = [], None
    for part in _TOKEN_RE.split(src):
        if not part:
            continue
        if part.startswith("<"):
            low = part.lower()
            if skip and low.startswith("</" + skip):
                skip = None
            elif not part.startswith("<!") and re.match(r"<(style|script)\b", low):
                skip = re.match(r"<(style|script)", low).group(1)
            if not part.startswith("<!") and not part.startswith("</") and not skip:   # pas dans les scripts
                for a, b in _SWAPS:
                    part = part.replace(a, b)
                part = _ATTR_RE.sub(lambda m: m.group(1) + tr(m.group(2), lambda t: html.escape(t, quote=True))
                                    + m.group(3), part)
                if low.startswith('<meta name="description"'):   # description de la page (moteurs de recherche)
                    part = _CONTENT_RE.sub(lambda m: m.group(1) + tr(m.group(2), lambda t: html.escape(t, quote=True))
                                           + m.group(3), part)
            out.append(part)
        elif skip:
            out.append(part)
        else:
            out.append(tr(part, lambda t: html.escape(t, quote=False)))
    page = "".join(out)
    page = page.replace("<!doctype html>", "<!doctype html>\n" + NOTICE.format(src=src_name), 1)
    return page, list(dict.fromkeys(missing)), used


def build(src_path=SRC, map_path=MAP):
    src_path = Path(src_path)
    return translate(src_path.read_text(encoding="utf-8"), load_map(map_path), src_path.name)


def build_page(name):
    src, _, mp = PAGES[name]
    return build(src, mp)


def main(argv):
    status = 0
    for name, (src, out, mp) in PAGES.items():
        page, missing, used = build(src, mp)
        unused = sorted(set(load_map(mp)) - used)
        if missing:
            print(f"{len(missing)} texte(s) de {src.name} sans traduction dans tools/{mp.name} :")
            for t in missing:
                print("  " + json.dumps(t, ensure_ascii=False))
        if unused:
            print(f"{len(unused)} traduction(s) inutilisée(s) (texte supprimé ou modifié dans {src.name}) :")
            for t in unused[:20]:
                print("  " + json.dumps(t, ensure_ascii=False)[:120])
        if missing:
            status = 1
            if "--check" not in argv:
                print(f"docs/{out.name} non régénéré : complétez d'abord les traductions.")
            continue
        if "--check" not in argv:
            out.write_text(page, encoding="utf-8")
            print(f"docs/{out.name} régénéré ({len(used)} textes traduits).")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
