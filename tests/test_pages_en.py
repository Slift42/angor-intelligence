"""v0.124 : le dictionnaire anglais des pages hors carte doit rester public, sinon Coordination, back-office, Mon compte,
Risques… restent en français en ligne (le coffre retirait docs/data/i18n_en.js du site publié)."""
from pathlib import Path

from veille import vault

ROOT = Path(__file__).resolve().parents[1]


def test_dictionnaire_anglais_public():
    assert vault.is_public("i18n_en.js")
    assert "i18n_en.js" not in vault.private_files(ROOT / "docs" / "data")
    assert "'i18n_en.js'" in (ROOT / "docs" / "vault.js").read_text(encoding="utf-8")


def test_pages_coordination_chargent_le_traducteur():
    for page in ("coordination.html", "coordination-admin.html", "compte.html", "risques.html"):
        html = (ROOT / "docs" / page).read_text(encoding="utf-8")
        assert "i18n-pages.js" in html, page
