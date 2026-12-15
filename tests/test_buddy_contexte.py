"""Travel buddy personnalisé (v0.76) : sites en repères anonymes, à venir, avis aériens et maritimes, « Que faire ? »."""
from pathlib import Path

APP = Path("docs/app.js").read_text(encoding="utf-8")
WORKER = Path("tools/buddy-worker.js").read_text(encoding="utf-8")


def test_sites_anonymes_vers_le_relais():
    ctx = APP[APP.index("function contextText(c)"):APP.index("const li = xs =>")]
    # le contexte envoyé ne cite que les repères et la ville la plus proche, jamais le nom donné au site
    assert "x.label" in ctx and "x.s.name" not in ctx
    focus = APP[APP.index("function focusText(e)"):APP.index("function wtdLocal(e)")]
    assert "p.label" in focus and "n.site.name" not in focus
    assert "function siteLegend(answer)" in APP and "buddy_legend" in APP


def test_a_venir_avis_transport_et_que_faire():
    assert "À VENIR (annonces, vigilances et prévisions datées)" in APP and "AVIS ${i.kind === 'air' ? 'ESPACE AÉRIEN' : 'MARITIME'}" in APP
    assert "data-wtd=" in APP and "e.severity >= 3" in APP and "buddy.focus = e" in APP
    assert all(k in APP for k in ("violence:", "unrest:", "weather:", "quake:", "health:")) and "function wtdLocal(e)" in APP
    assert "upcoming: /a venir" in APP and "mysites: /mes sites" in APP
    assert "Date.parse(e.date) <= Date.now()" in APP   # une annonce future n'est pas un incident passé


def test_consigne_du_relais():
    assert "[Vos sites]" in WORKER and "[À venir]" in WORKER and "ÉVÉNEMENT EN QUESTION" in WORKER and "SITE A" in WORKER
