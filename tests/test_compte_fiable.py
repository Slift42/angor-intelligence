"""Page « Mon compte » (v0.36.1) : messages clairs quand Supabase ou le réseau font défaut, renvoi du lien."""
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_lien_expire_renvoi_et_reseau():
    acc = (DOCS / "account.js").read_text(encoding="utf-8")
    page = (DOCS / "compte.js").read_text(encoding="utf-8")
    assert "/auth/v1/resend" in acc and "type: 'signup'" in acc                  # renvoi de l'e-mail de confirmation
    assert "error_code" in acc and "'error:'" in acc                             # lien expiré : plus ignoré en silence
    assert "load failed|failed to fetch|networkerror" in acc and "NETWORK_MSG" in acc
    assert "resendBox" in page and "not confirmed" in page and "already registered" in page
    assert (DOCS.parent / "doc" / "SUPABASE_CHECKLIST.md").exists()
