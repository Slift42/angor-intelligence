"""Navigation de la carte (v0.67) : panneau repliable au second clic, clic sur un pays dans le Foresight, Travel buddy en
bulle de discussion, espace « Mes analyses » avec points d'intérêt (même règle côté carte et côté robot)."""
from pathlib import Path

from collecte import site_alerts

APP = Path("docs/app-textes.js").read_text(encoding="utf-8") + Path("docs/app.js").read_text(encoding="utf-8")
FS = Path("docs/foresight.js").read_text(encoding="utf-8")
HTML = Path("docs/index.html").read_text(encoding="utf-8")
CSS = Path("docs/app.css").read_text(encoding="utf-8")


def test_second_clic_replie_le_panneau():
    assert "if (same && !app.classList.contains('panel-collapsed')) setCollapsed(true);" in APP
    assert ".app.panel-collapsed { grid-template-columns: 72px 1fr; }" in CSS
    assert "m === spaceOf(state.tab) && $('#app').classList.contains('panel-open')" in APP   # mobile : retour à la carte


def test_clic_sur_un_pays_dans_le_foresight():
    assert "countryAt: countryAtPoint" in APP
    assert "B.map.on('click', onMapClick)" in FS and "B.map.off('click', onMapClick)" in FS
    assert "if (iso && d.scopes[iso] && iso !== S.scope) setScope(iso);" in FS


def test_travel_buddy_en_bulle():
    assert 'id="buddy-fab"' in HTML and 'id="buddy-pop"' in HTML and 'data-body="buddy"' not in HTML
    assert "sites: ['sites']," in APP and "function toggleBuddy(on)" in APP
    assert "body.guest #buddy-fab" in CSS


def test_points_d_interet_cote_robot():
    ev = [{"id": "e1", "severity": 3, "lat": 48.85, "lon": 2.35, "title": "Manifestation", "category": "unrest"},
          {"id": "e2", "severity": 3, "lat": 48.86, "lon": 2.34, "title": "Incendie", "category": "fire"}]
    poi = {"name": "Siège", "lat": 48.855, "lon": 2.345, "radius_km": 5, "kind": "poi", "categories": ["unrest"], "min_severity": 2}
    site = {"name": "Entrepôt", "lat": 48.855, "lon": 2.345, "radius_km": 5}
    assert [h["event"] for h in site_alerts(ev, [poi], 1)] == ["e1"]
    assert sorted(h["event"] for h in site_alerts(ev, [site], 1)) == ["e1", "e2"]
    assert site_alerts(ev, [{**poi, "min_severity": 4}], 1) == []


def test_points_d_interet_cote_carte():
    assert "function siteFollows(s, e)" in APP and "siteFollows(x.site, e)" in APP
    assert "sp_sites: 'Mes analyses'," in APP and "sp_sites: 'My Analytics'," in APP
    assert 'id="btn-add-poi"' in HTML and 'id="poi-cats"' in HTML
