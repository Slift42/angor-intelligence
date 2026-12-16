"""Tableau de bord « KPI alertes » (v0.90) : taux de conversion des pré-alertes du robot, de l'émission à l'impact
mesuré, lus en direct dans la base ; visible par tout membre de l'organisation ; export CSV ; essais exclus."""
from pathlib import Path

JS = Path("docs/coordination.js").read_text(encoding="utf-8")
HTML = Path("docs/coordination.html").read_text(encoding="utf-8")


def _block():
    i = JS.index("v0.90 : tableau de bord « KPI alertes »")
    return JS[i:JS.index("registre des signaux */", i)]


def test_onglet_et_lien_direct():
    assert "kpi: 'KPI alertes'" in JS and "kpi: renderAlertKpi" in JS
    assert "if (TABS[h]) S.tab = h" in JS            # coordination.html#kpi ouvre l'onglet


def test_noms_uniques_dans_la_page():
    # leçon de la v0.90 : deux « function loadKpi » dans le même fichier, la seconde (KPI d'un dossier) gagnait
    for name in ("loadAlertKpi", "renderAlertKpi", "alertKpiCsv", "kpiTally", "weekKey"):
        assert JS.count(f"function {name}(") == 1, name


def test_donnees_en_direct_et_essais_exclus():
    b = _block()
    assert "source=like.Anticipation*" in b and "nature=eq.prevision" in b      # pré-alertes du robot seulement
    assert "KP.fb = fb.filter(f => ids.has(f.signal_id))" in b                  # e-mails d'essai (v0.89) exclus
    assert "ops_signal_feedback?select=signal_id,desk_id,verdict,impact,sent_at,answered_at" in b   # aucune adresse lue


def test_etapes_de_l_entonnoir_et_export():
    b = _block()
    for step in ("Pré-alertes émises par le robot", "Envoyées par e-mail", "Retours des plateaux", "« Utile, on a agi »",
                 "Événement constaté", "Impact confirmé sur les KPI"):
        assert step in b, step
    assert "'\\uFEFF' + rows.map(r => r.map(cell).join(';'))" in b                # CSV lisible par Excel (BOM, « ; »)
    assert "\ufeff" not in b                                                    # pas de caractère invisible dans le code
    assert ".fn-row" in HTML and ".kp-c" in HTML
