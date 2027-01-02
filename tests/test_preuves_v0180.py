"""v0.180 : e-mail factuel et sourcé, regroupement et plafond, page de preuves."""
import re
import shutil
from datetime import timedelta
from pathlib import Path

import pytest

from test_prealertes_zones_v0172 import FLOOD, NICE, NOW, STORM, VAR, ev
from veille import coordination as C, mail_style as M

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node absent")


def real():
    a = ev("a", "flood", "FR", *VAR, sev=3, title="Le Gapeau déborde à Hyères", summary="Trois quartiers évacués.", url="https://presse.example/gapeau")
    b = ev("b", "storm", "FR", *NICE, sev=3, title="Vent violent", url="javascript:alert(1)")
    p = {"code": "T", "name": "Crue", "family": "f", "threshold": 4, "window_h": 48, "indicators": [{**FLOOD, "words": ["déborde"]}, STORM]}
    r = C.evaluate({"now": C._iso(NOW), "data": C._data({"events": [a, b]}), "patterns": [p]})[0]
    return {**C.focus(C.fresh(r)[0]), "signal_id": "sig-1"}


def test_chaque_fait_est_date_et_source():
    r = real()
    _, text, html = C.email_content({"name": "O"}, r, "l", "t" * 40, lang="fr")
    assert "1 incident relevé, le 21/12 à 07:00 (x)" not in text and "· gravité élevée." in text and "Sources :" in text
    assert "média a : https://presse.example/gapeau" in text and "Le Gapeau déborde" not in text.split("1. Ce qui")[1]   # v0.233 : lien court, pas le titre de l'article
    assert '>média a</a>' in html
    assert "ex. «" not in text and "javascript" not in html                               # plus d'exemples flous ; lien piégé écarté
    assert 'Le Gapeau déborde à Hyères. Trois quartiers évacués. Retenu pour : catégorie « Inondation », mot « déborde »."' in html
    assert "pas une note" not in text and "fois le seuil de déclenchement" in text and " / 4)" not in text
    assert "https://angor.fr/prealerte.html?s=sig-1" in html
    en = C.email_content({"name": "O"}, r, "l", None, lang="en")[1]
    assert "not a mark" not in en and "prealerte.html?s=sig-1&lang=en" in en
    items = C.signal_body("o", r)["evidence"]["indicators"][0]["items"]
    assert items[0]["url"] == "https://presse.example/gapeau" and items[0]["category_fr"] == "Inondation" and items[0]["word"] == "déborde"


def test_carte_cliquable():
    html = M.minimap_html("en", "https://angor.fr/prealerte.html?s=1")
    assert html.startswith('<a href="https://angor.fr/prealerte.html?s=1"><img') and "Click the map" in html and "<a" not in M.minimap_html("en")


class DB:
    def __init__(self):
        self.posts = []

    def post(self, table, body):
        self.posts.append(body)
        return [{}]


def zones(n, score=5):
    return [{**real(), "score": score, "threshold": 4, "code": "T", "signal_id": f"s{i}", "area": c, "countries": [c]} for i, c in enumerate(["FR", "ES", "IT", "GR", "PT"][:n])]


def test_au_dela_de_deux_zones_un_seul_e_mail(monkeypatch):
    mails = []
    monkeypatch.setattr(C, "send_email", lambda to, s, t, h, log, smtp=None, images=None: mails.append((s, t)) or True)
    st = {"alert_emails": ["a@x.fr"]}
    assert C.notify_zones(DB(), {"id": "o", "name": "O"}, st, zones(2), [], print) == 2
    mails.clear()
    db = DB()
    assert C.notify_zones(db, {"id": "o", "name": "O"}, st, zones(4), [], print) == 1 and len(db.posts) == 1
    assert "Autres zones au-dessus du seuil : Espagne, Italie, Grèce" in mails[0][1]


def test_plafond_par_jour_sauf_intensite_forte():
    old = [{"source": "Anticipation · T", "created_at": C._iso(NOW - timedelta(hours=h))} for h in (2, 5, 30)]
    assert len(C.mailable(old, zones(3), NOW)) == 1                                        # déjà deux en 24 h : il en reste une
    assert C.mailable(old + old, zones(3), NOW) == [] and len(C.mailable(old + old, zones(3, 6), NOW)) == 3


def test_page_de_preuves():
    docs = Path("docs")
    js, page = (docs / "prealerte.js").read_text(encoding="utf-8"), (docs / "prealerte.html").read_text(encoding="utf-8")
    assert "Content-Security-Policy" in page and "scrollWheelZoom: true" in js and "ops_signals?select=" in js
    assert not re.search(r"method: '(POST|PATCH|DELETE)'", js)                             # lecture seule
    assert "prealerte.html?s=" in (docs / "coordination.js").read_text(encoding="utf-8")
