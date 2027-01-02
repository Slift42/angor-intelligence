"""Version anglaise des pages hors carte (v0.37) : extraction des textes français et construction du dictionnaire.

Les pages « Mon compte », administration, Angor Coordination (centre et back-office), « Risques à venir », rapport
« Mes sites », fiche prestataire, annuaire et pages légales sont écrites en français. Plutôt que de dupliquer chaque
page, un traducteur léger (docs/i18n-pages.js) remplace au vol, dans le navigateur, chaque texte français par son
équivalent anglais quand la langue choisie est l'anglais (réglage partagé avec la carte : localStorage « vs-lang »).

Cet outil :
1. extrait tous les textes affichables des pages et scripts listés dans PAGES (chaînes JavaScript, gabarits, texte et
   attributs HTML : placeholder, title, aria-label, alt) ;
2. les confronte au dictionnaire tools/i18n_en.json (français → anglais, à compléter à la main) ;
3. écrit docs/data/i18n_en.js (window.VS_I18N_EN = {exact, parts}) que charge docs/i18n-pages.js.

Usage : python tools/i18n_build.py           # construit, et liste les textes sans traduction
        python tools/i18n_build.py --missing # écrit les textes manquants dans tools/i18n_missing.json
Un test (tests/test_i18n_pages.py) échoue si un texte affichable n'a pas de traduction : toute nouvelle phrase d'une
de ces pages doit être ajoutée à tools/i18n_en.json.
"""
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DICT = ROOT / "tools" / "i18n_en.json"
OUT = DOCS / "data" / "i18n_en.js"
PAGES = ["compte", "admin", "coordination", "coordination-admin", "risques", "rapport-sites", "prestataire", "annuaire",
         "legal", "retour", "terrain", "main-courante", "fiabilite", "carte-risques", "kpi", "cgu", "cgv", "confidentialite", "mentions-legales", "sous-traitance", "licences", "transparence-ia"]
EXTRA_JS = ["account.js", "coordination-anticipation.js", "coordination-kpi-import.js", "coordination-tips.js", "coordination-risks.js", "providers-lib.js", "legal.js", "kpi-lib.js", "coord-ui.js", "analyste.js", "rapport-ia.js"]
ATTRS = {"placeholder", "title", "aria-label", "alt"}
FR_HINT = re.compile(r"[àâäçéèêëîïôöùûüÿœæÀÂÇÉÈÊËÎÏÔÙÛÜŒ]|\b(le|la|les|des|du|un|une|et|ou|de|en|au|aux|pour|par|sur|"
                     r"avec|"
                     r"sans|dans|vos|votre|nos|notre|est|sont|pas|plus|à)\b|\b(qu|[ldnjsmtc])['’][a-zà-ÿ]{2,}", re.I)


# ------------------------------------------------------------------ lecture des chaînes JavaScript
def js_strings(src):
    """Chaînes d'un script : littéraux '…' et "…", parties fixes des gabarits `…${…}…` (chaque partie à part).
    Analyse lexicale simple : commentaires, chaînes, gabarits imbriqués, expressions régulières littérales."""
    out, i, n = [], 0, len(src)
    stack = []            # profondeur d'accolades dans un ${…} de gabarit
    prev = ""             # dernier caractère significatif (pour distinguer division et expression régulière)

    def read_template(j):
        """Lit un gabarit à partir de j (après `) ; renvoie (fin, parties)."""
        parts, buf = [], []
        while j < n:
            c = src[j]
            if c == "\\":
                buf.append(src[j:j + 2])
                j += 2
                continue
            if c == "`":
                parts.append("".join(buf))
                return j + 1, parts
            if c == "$" and j + 1 < n and src[j + 1] == "{":
                parts.append("".join(buf))
                buf = []
                j = read_expr(j + 2)
                parts.append(None)          # marque d'interpolation
                continue
            buf.append(c)
            j += 1
        return j, parts

    def read_expr(j):
        """Lit une expression ${…} jusqu'à l'accolade fermante ; les chaînes qu'elle contient sont aussi extraites."""
        depth = 1
        while j < n and depth:
            c = src[j]
            if c in "'\"":
                j = read_quoted(j)
                continue
            if c == "`":
                j, parts = read_template(j + 1)
                out.append(("tpl", parts))
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            j += 1
        return j

    def read_quoted(j):
        q, j0 = src[j], j + 1
        j += 1
        while j < n and src[j] != q:
            j += 2 if src[j] == "\\" else 1
        out.append(("str", src[j0:j]))
        return j + 1

    while i < n:
        c = src[i]
        if c == "/" and i + 1 < n and src[i + 1] == "/":
            i = src.find("\n", i)
            i = n if i < 0 else i
            continue
        if c == "/" and i + 1 < n and src[i + 1] == "*":
            i = src.find("*/", i + 2)
            i = n if i < 0 else i + 2
            continue
        after_kw = re.search(r"\b(return|typeof|case|in|of)\s*$", src[max(0, i - 8):i])
        if c == "/" and (prev in "(,=:[!&|?{};+-*%<>~^" or prev == "" or after_kw):
            j = i + 1                                   # expression régulière littérale
            cls = False
            while j < n and (src[j] != "/" or cls):
                if src[j] == "\\":
                    j += 1
                elif src[j] == "[":
                    cls = True
                elif src[j] == "]":
                    cls = False
                elif src[j] == "\n":
                    break
                j += 1
            i = j + 1
            prev = "x"
            continue
        if c in "'\"":
            i = read_quoted(i)
            prev = "x"
            continue
        if c == "`":
            i, parts = read_template(i + 1)
            out.append(("tpl", parts))
            prev = "x"
            continue
        if not c.isspace():
            prev = c if not (c.isalnum() or c in "_$") else "x"
            if c.isalnum() or c in "_$":
                # mot-clé précédant une expression régulière (return /…/)
                m = re.match(r"[A-Za-z_$][\w$]*", src[i:])
                if m:
                    word = m.group(0)
                    prev = "" if word in ("return", "typeof", "case") else "x"
                    i += len(word)
                    continue
        i += 1
    del stack
    return out


# ------------------------------------------------------------------ morceaux de texte affichable
class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.texts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        for k, v in attrs:
            if k in ATTRS and v:
                self.texts.append(v)

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.texts.append(data)


def html_texts(markup):
    p = _Text()
    try:
        p.feed(markup)
        p.close()
    except Exception:
        return [markup]
    return p.texts


def norm(s):
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def displayable(s, html_text=False):
    """Texte en langue naturelle (pas un identifiant, une classe CSS, une adresse, un nom de colonne…).
    html_text : morceau de texte d'une page HTML (entre balises) : affiché tel quel, seuls les identifiants, adresses
    et noms propres sont écartés (une phrase y finit souvent par « ; » ou commence par « . » après une balise)."""
    s = norm(s)
    if len(s) < 2 or not re.search(r"[A-Za-zÀ-ÿ]{2}", s):
        return False
    if html_text and " " in s:
        return not re.match(r"^(https?:|mailto:|tel:|www\.)", s) and s not in NOT_TEXT_HTML
    if re.fullmatch(r"[\w.\-/:#?=&%+,;()\[\]{}*!|@$^~\"'<>\\]+", s) and not re.search(r"[À-ÿ]", s):
        # un seul « mot » sans espace : à garder seulement s'il ressemble à un libellé (« Membres », « Leviers »)
        return bool(re.fullmatch(r"[A-ZÀ-Ý][a-zà-ÿ]+(?:[’'-][a-zà-ÿ]+)*\.?", s)) and s not in NOT_TEXT
    if re.match(r"^(https?:|mailto:|tel:|data:|\.[\w-]|#|/)", s) or re.search(r"[{};]\s*$|^\s*[.#]?[a-z-]+\s*\{", s):
        return False
    if re.fullmatch(r"[a-z_]+(\.[a-z_]+)+", s) or "=eq." in s or "select=" in s or s.startswith("&"):
        return False
    return bool(FR_HINT.search(s)) or bool(re.search(r"[a-zà-ÿ]{3,} [a-zà-ÿ]{2,}", s))


NOT_TEXT = {"Bearer", "Content-Type", "POST", "GET", "PUT", "PATCH", "DELETE", "Prefer", "Authorization", "Accept", "Leaflet",
            "OpenStreetMap", "Angor", "Arial", "Helvetica", "Inter", "Supabase", "Telegram", "Brevo", "Esri", "Range",
            "Infinity", "Escape", "Enter", "None", "Date", "Error", "Object", "Number", "String", "Math", "Promise", "Blob",
            "Intl", "Set", "Map", "Array", "JSON", "Node", "Element", "Image", "File", "FormData", "Event", "Notification"}


NOT_TEXT_HTML = {"Angor Intelligence", "Angor Coordination"}
SENT = "\u2063"   # remplace les ${…} d'un gabarit le temps de l'analyse HTML


def fragments_of(raw):
    """Morceaux affichables d'une chaîne (balises HTML retirées, texte des attributs gardé) : [(texte, interpolé)]."""
    out = []
    if "<" not in raw and re.search(r'\b[\w-]+="', raw):     # morceau de balise (« disabled title="…" ») : attributs seuls
        pieces = [v for k, v in re.findall(r'\b([\w-]+)="([^"]*)"', raw) if k in ATTRS]
    else:
        pieces = html_texts(raw) if "<" in raw and ">" in raw else [raw]
    html_text = "<" in raw and ">" in raw
    for p in pieces:
        segs = p.split(SENT)
        for seg in segs:
            seg = norm(seg)
            if displayable(seg, html_text) and seg != "use strict":
                out.append((seg, len(segs) > 1))
    return out


def tpl_raw(parts):
    return SENT.join(SENT if x is None else x for x in parts).replace(SENT * 3, SENT)


PARTS = set()   # morceaux de gabarits voisins d'une interpolation : remplacés à l'intérieur d'un texte plus long


def extract():
    """{texte: [fichiers]} pour les pages listées ; PARTS reçoit les morceaux de gabarits interpolés."""
    found = {}
    PARTS.clear()

    def add(t, f, part=False):
        found.setdefault(t, set()).add(f)
        if part:
            PARTS.add(t)
    files = [f"{p}.html" for p in PAGES] + [f"{p}.js" for p in PAGES] + EXTRA_JS
    for name in files:
        path = DOCS / name
        if not path.exists():
            continue
        src = path.read_text(encoding="utf-8")
        if name.endswith(".html"):
            for t in html_texts(src):
                if displayable(t, True) and not displayable(t):
                    add(norm(t), name)
                for fr, _ in fragments_of(t):
                    add(fr, name)
            for block in re.findall(r"<script>(.*?)</script>", src, re.S):
                src_js = block
                for kind, val in js_strings(src_js):
                    raw = tpl_raw(val) if kind == "tpl" else val
                    for fr, part in fragments_of(raw):
                        add(fr, name, part)
            continue
        for kind, val in js_strings(src):
            raw = tpl_raw(val) if kind == "tpl" else val
            raw = raw.replace("\\'", "'").replace('\\"', '"').replace("\\n", " ").replace("\\`", "`")
            for fr, part in fragments_of(raw):
                add(fr, name, part)
    for t in legal_texts():   # v0.225 : tableaux des pages légales (prestataires, crédits…), écrits depuis config/legal.json
        add(t, "config/legal.json")
    return {k: sorted(v) for k, v in found.items()}


LEGAL_KEYS = {"role", "localisation", "service", "donnees", "garanties", "usage", "licence", "mention", "titre", "nom"}


def legal_texts():
    """Valeurs françaises affichées par docs/legal.js ; les noms propres et les textes déjà en anglais sont laissés."""
    out = set()

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k.startswith("_") or k in ("offres", "mediateur", "editeur"):
                    continue
                if isinstance(v, str) and k in LEGAL_KEYS and re.search(r"[à-ÿ]|\b(?:de|des|du|le|la|les|et|aux?|pour|domaine|sous|conditions|données)\b", v, re.I) and displayable(v):
                    out.add(norm(v))
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(json.loads((ROOT / "config" / "legal.json").read_text(encoding="utf-8")))
    return out


def load_dict():
    try:
        return json.loads(DICT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def config_pairs():
    """Libellés bilingues des chaînes de risque ({fr, en} dans config/foresight/chains) : la page « Risques à venir »
    reçoit des explications composées en français par la collecte ; leur traduction est déjà dans la configuration."""
    out = {}

    def walk(x):
        if isinstance(x, dict):
            fr, en = x.get("fr"), x.get("en")
            if isinstance(fr, str) and isinstance(en, str) and fr.strip() and en.strip() and fr != en:
                out.setdefault(norm(fr), norm(en))
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for path in sorted((ROOT / "config" / "foresight" / "chains").rglob("*.json")):
        try:
            walk(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return out


def build(write=True):
    texts = extract()
    d = load_dict()
    keep = set(d.get("_keep", []))
    missing = sorted(t for t in texts if t not in d and t not in keep)
    exact = {**config_pairs(), **{k: v for k, v in d.items() if not k.startswith("_") and isinstance(v, str) and v != k}}
    parts = {k: exact[k] for k in sorted(PARTS, key=lambda x: (-len(x), x)) if k in exact and len(k) >= 3}
    if write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("/* Généré par tools/i18n_build.py à partir de tools/i18n_en.json : ne pas modifier à la main. */\n"
                       "window.VS_I18N_EN = " + json.dumps({"exact": exact, "parts": list(parts.items())},
                                                          ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    return texts, missing


if __name__ == "__main__":
    texts, missing = build()
    print(f"{len(texts)} textes, {len(missing)} sans traduction")
    if "--missing" in sys.argv:
        (ROOT / "tools" / "i18n_missing.json").write_text(json.dumps({m: "" for m in missing}, ensure_ascii=False, indent=1),
                                                          encoding="utf-8")
