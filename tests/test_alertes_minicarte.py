"""v0.165 : mini-carte des e-mails d'alerte, lien vers la fiche de l'incident, page incident.html, bouton des notifications."""
from email.message import EmailMessage
from pathlib import Path

from veille import coordination, coordination_events as ce, mail_style as M, minimap

DOCS = Path(__file__).resolve().parents[1] / "docs"
EV = {"id": "press-x1", "category": "armed_conflict", "severity": 3, "country": "AE", "date": "2026-12-14T13:21:35+00:00",
      "title": "Fire near Dubai airport", "place": "Dubai", "lat": 25.0772, "lon": 55.3093, "precision": "city",
      "url": "https://presse.example/1"}


def test_minicarte_png_rayon_et_repli():
    png = minimap.render(EV, "fr")
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) < 200_000
    from PIL import Image
    from io import BytesIO
    assert Image.open(BytesIO(png)).size == (minimap.W * minimap.SCALE, minimap.H * minimap.SCALE)
    assert minimap.radius_for(EV) == 15 and minimap.radius_for({"precision": "country"}) is None
    assert minimap.render(dict(EV, lat=None), "fr") is None                       # sans coordonnées : pas de carte
    assert minimap.render(dict(EV, precision="country", country="FR", lat=46.6, lon=2.4), "en")[:4] == b"\x89PNG"
    assert minimap.render(EV, "fr", site={"lat": 25.25, "lon": 55.36, "radius_km": 30, "name": "Hub"})[:4] == b"\x89PNG"


def test_email_alerte_carte_jointe_et_fiche_incident():
    v = {k: coordination.TXT[k]["verdicts"] for k in coordination.TXT}
    subj, text, html, imgs = ce.content_full({"name": "Démo"}, EV, {"code": "TRAV"}, "t" * 40, "fr", "https://angor.fr", v)
    assert imgs and imgs[0][0] == M.MAP_CID and f"cid:{M.MAP_CID}" in html
    assert "https://angor.fr/incident.html?e=press-x1" in text and "incident.html?e=press-x1" in html and "Voir le détail de l&#x27;incident" in html
    assert "Ouvrir sur la carte" in html and '<meta charset="utf-8">' in html
    _, t_en, h_en, _ = ce.content_full({"name": "Demo"}, EV, {"code": "TRAV"}, None, "en", "https://angor.fr", v)
    assert "incident.html?e=press-x1&lang=en" in t_en and "View incident details" in h_en
    # pièce « inline » : la partie HTML devient multipart/related avec l'image PNG
    msg = EmailMessage(); msg.set_content(text); msg.add_alternative(html, subtype="html")
    M.attach_images(msg, imgs)
    parts = [p.get_content_type() for p in msg.walk()]
    assert "multipart/related" in parts and "image/png" in parts
    img = next(p for p in msg.walk() if p.get_content_type() == "image/png")
    assert img["Content-ID"] == f"<{M.MAP_CID}>"


def test_page_incident_et_bouton_au_dessus_de_la_legende():
    html, js = (DOCS / "incident.html").read_text(encoding="utf-8"), (DOCS / "incident.js").read_text(encoding="utf-8")
    assert 'data-need="data.js data_older.js"' in html and "incident.js?v=" in html and 'name="robots" content="noindex"' in html
    assert "q.get('e')" in js and "Incident introuvable" in js and "PREC_KM = { exact: 3, city: 15, region: 60 }" in js
    assert minimap.PRECISION_KM == {"exact": 3, "city": 15, "region": 60}       # même rayon sur la page et dans l'e-mail
    idx = (DOCS / "index.html").read_text(encoding="utf-8")
    assert idx.index('id="notif-clear"') < idx.index('id="legend"')


def test_prealerte_carte_de_zone_v0169():
    """v0.169 : la pré-alerte joint une carte de sa zone (pays teintés, indices localisés et leur rayon, points de chaîne)."""
    r = {"code": "X", "name": "Tempête, vent violent, orages", "effect": "demande", "from": "2026-12-24T08:00:00Z",
         "until": "2026-12-27T08:00:00Z", "window_h": 72, "score": 4, "threshold": 4, "level": "alert", "countries": ["FR", "DK"],
         "hits": [{"label": "Jour férié dans les 3 jours", "weight": 2, "items": [{"label": "Christmas Eve", "source": "Agenda", "country": "DK"}]},
                  {"label": "Vigilance", "weight": 2, "items": [{"label": "N21 fermée", "source": "Bison Futé", "lat": 45.6, "lon": 0.98, "precision": "exact"},
                                                                {"label": "Chaîne", "source": "Chaînes de risque", "pts": [{"lat": 44.84, "lon": -0.58, "nom": "Bordeaux"}]}]}],
         "impacts": []}
    pts = minimap.zone_points(r)
    assert [(p[3], p[4]) for p in pts] == [("", "clue"), ("Bordeaux", "chain")] and pts[0][2] == 3
    assert minimap.render_zone(r, "en")[:8] == b"\x89PNG\r\n\x1a\n"
    assert minimap.render_zone({"countries": [], "hits": []}, "fr") is None
    s, t, h, imgs = coordination.email_content_full({"name": "Centre"}, r, "general list", "t" * 40, lang="en")
    assert imgs and imgs[0][0] == M.MAP_CID and f"cid:{M.MAP_CID}" in h and "Map: pre-alert area" in h
    assert h.index("2. What we anticipate") < h.index(f"cid:{M.MAP_CID}") < h.index("3. Estimated potential impact")
    assert coordination.email_content({"name": "Centre"}, r, "liste générale", None, lang="fr")[2].count("cid:") == 0
    _, _, h_test, i_test = coordination.email_content_full({"name": "Centre"}, None, "liste générale", "t" * 40, test=True)
    assert i_test == [] and "cid:" not in h_test
    eng = (DOCS.parent / "tools" / "anticipation_eval.js").read_text(encoding="utf-8")
    assert "{ lat: +x.lat, lon: +x.lon, precision: x.precision || null }" in eng and "{ pts: x.pts }" in eng
