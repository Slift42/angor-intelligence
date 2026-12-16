"""Tableau de bord « KPI alertes » (v0.90) : taux de conversion des pré-alertes du robot, de l'émission à l'impact
mesuré, lus en direct dans la base ; visible par tout membre de l'organisation ; export CSV ; essais exclus."""
from pathlib import Path

JS = Path("docs/coordination.js").read_text(encoding="utf-8")
LIB = Path("docs/kpi-lib.js").read_text(encoding="utf-8")
CSS = Path("docs/account.css").read_text(encoding="utf-8")
ADMIN = Path("docs/coordination-admin.js").read_text(encoding="utf-8")
PUB = Path("docs/kpi.js").read_text(encoding="utf-8")
PUB_HTML = Path("docs/kpi.html").read_text(encoding="utf-8")
SQL = Path("supabase/coordination.sql").read_text(encoding="utf-8")


def _block():
    i = JS.index("v0.90 : tableau de bord « KPI alertes »")
    return JS[i:JS.index("registre des signaux */", i)] + LIB


def test_onglet_et_lien_direct():
    assert "kpi: 'KPI alertes'" in JS and "kpi: renderAlertKpi" in JS
    assert "if (TABS[h]) S.tab = h" in JS            # coordination.html#kpi ouvre l'onglet


def test_noms_uniques_dans_la_page():
    # leçon de la v0.90 : deux « function loadKpi » dans le même fichier, la seconde (KPI d'un dossier) gagnait
    for name in ("loadAlertKpi", "renderAlertKpi"):
        assert JS.count(f"function {name}(") == 1, name
    assert "window.AngorKpi = { tally, render, csv }" in LIB and "window.AngorKpi.render($('#body')" in JS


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
    assert ".fn-row" in CSS and ".kp-c" in CSS


# ------------------------------------------------------------------ v0.91 : lien de lecture seule hors Angor
def test_lien_secret_jeton_hache_et_revocable():
    assert "create table if not exists public.ops_kpi_shares" in SQL and "token_hash text not null unique" in SQL
    assert "revoke all on public.ops_kpi_shares from anon, authenticated" in SQL          # jamais lisible sans droits
    assert "if private.ops_rank(p_org) < 5 then raise exception 'droits insuffisants'" in SQL   # administrateur seulement
    assert "grant execute on function public.ops_kpi_public(text, int) to anon, authenticated" in SQL
    pub = SQL[SQL.index("function public.ops_kpi_public"):]
    assert "sh.revoked_at is not null then return null" in pub and "length(p_token), 0) < 40" in pub
    for private in ("comment", "title", "proofs", "email", "full_name"):           # seulement des compteurs
        assert private not in pub.split("end $$;")[0], private


def test_page_publique_et_back_office():
    assert 'name="robots" content="noindex"' in PUB_HTML and 'name="referrer" content="no-referrer"' in PUB_HTML
    assert "rpc/ops_kpi_public" in PUB and "localStorage" not in PUB and "window.AngorKpi.render" in PUB
    assert 'id="kpi-share"' in ADMIN and "ops_kpi_share_create" in ADMIN and "ops_kpi_share_revoke" in ADMIN
    assert "b.dataset.sure !== '1'" in ADMIN                                       # révocation confirmée d'un second clic
