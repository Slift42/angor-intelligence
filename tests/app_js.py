"""Code de la carte pour les tests de texte : app.js et les modules qui en sont sortis (v0.229)."""
import re
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
MODULES = ("app-briefing.js", "app-fiches.js", "app-compte.js", "app-suivis.js", "app-buddy.js")


def source():
    """Tout le code, sans le préfixe « HUB. » des modules : un test de texte ne dépend pas du fichier où vit la fonction."""
    return "".join(re.sub(r"(?<![\w$.])HUB\.(?=[\w$])", "", (DOCS / f).read_text(encoding="utf-8")) for f in ("app.js", *MODULES))
