"""Fiche d'un événement : les boutons « Valider » / « Fausse alerte » disparaissent une fois la décision prise (v0.46)."""
from tests import app_js


def test_boutons_rapides_masques_apres_decision():
    js = app_js.source()
    i = js.index('<div class="an-quick">')
    cond = js[js.rindex("${", 0, i):i]
    assert "!(e.verified && e.verified.status)" in cond
    # l'annulation reste possible dans le panneau du mode analyste
    assert 'data-an="reset"' in js
