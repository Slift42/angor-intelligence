"""v0.117 : fiabilité par chaîne écrite dans le journal de collecte."""
from veille import foresight_verif as fv


def test_lignes_de_fiabilite():
    stats = {"PANNE_ELECTRIQUE": {"pre": 10, "pre_ok": 3, "precision": 0.3, "manques": 4, "non_verifiables": 1},
             "CYBER_CAMPAGNE": {"pre": 20, "pre_ok": 15, "precision": 0.75, "manques": 0, "non_verifiables": 0},
             "VIDE": {"pre": 0, "pre_ok": 0, "precision": None, "manques": 0, "non_verifiables": 0},
             "MANQUE_SEUL": {"pre": 0, "pre_ok": 0, "precision": None, "manques": 2, "non_verifiables": 0}}
    lines = fv.reliability_lines(stats)
    assert len(lines) == 1
    assert "CYBER_CAMPAGNE 15/20 (75 %) ; PANNE_ELECTRIQUE 3/10 (30 %), 4 manqué(s), 1 non vérifiable(s) ; MANQUE_SEUL 0/0, " \
           "2 manqué(s)" in lines[0] and "VIDE" not in lines[0]
    many = {f"C{i:02d}": {"pre": 1, "pre_ok": 1, "precision": 1.0} for i in range(23)}
    assert len(fv.reliability_lines(many)) == 3 and "[3]" in fv.reliability_lines(many)[2]
