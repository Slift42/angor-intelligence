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
    assert "kpi: 'Rapports & Analytics'" in JS and "kpi: renderAlertKpi" in JS   # v0.128 : onglet renommé
    assert "if (TABS[h]) S.tab = h" in JS            # coordination.html#kpi ouvre l'onglet


def test_noms_uniques_dans_la_page():
    # leçon de la v0.90 : deux « function loadKpi » dans le même fichier, la seconde (KPI d'un dossier) gagnait
    for name in ("loadAlertKpi", "renderAlertKpi"):
        assert JS.count(f"function {name}(") == 1, name
    assert "window.AngorKpi = { tally, render, csv, scope }" in LIB and "window.AngorKpi.render($('#body')" in JS


def test_donnees_en_direct_et_essais_exclus():
    b = _block()
    assert "source=like.Anticipation*" in b and "nature=eq.prevision" in b      # pré-alertes du robot seulement
    assert "KP.fb = fb.filter(f => ids.has(f.signal_id))" in b                  # e-mails d'essai (v0.89) exclus
    assert "ops_signal_feedback?select=signal_id,desk_id,verdict,impact,comment,sent_at,answered_at" in b   # aucune adresse lue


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


# ------------------------------------------------------------------ v0.128 : Rapports & Analytics, menu du plateau
def test_rapports_par_plateau():
    assert "function scope(ctx)" in LIB and "id=\"kp-desk\"" in LIB and "ctx.onDesk" in LIB
    assert "Journal des pré-alertes" in LIB and "Retours par liste de diffusion" in LIB
    assert "ctx.shared ? [] : f.filter(x => x.comment)" in LIB     # commentaires jamais sur le lien partagé
    assert "shared: true" in PUB
    assert "onDesk: v => { KP.desk = v;" in JS and "h === 'analytics'" in JS


def test_perimetre_d_un_plateau_en_node():
    import json
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        return
    code = r"""
global.window = {}; global.document = {};
require(process.argv[1]);
const K = window.AngorKpi;
const sigs = [{ id: 'a', evidence: { pattern: 'X', impacts: [{ desk: 'HAB' }] } }, { id: 'b', evidence: { pattern: 'Y', impacts: [] } },
  { id: 'c', evidence: { pattern: 'Z', impacts: [] } }];
const fb = [{ signal_id: 'b', desk_id: 'd1' }, { signal_id: 'c', desk_id: null }, { signal_id: 'a', desk_id: null }];
const desks = [{ id: 'd1', code: 'HAB', name: 'Habitation' }];
const r = d => { const s = K.scope({ sigs, fb, desks, desk: d }); return [s.sigs.map(x => x.id), s.fb.length]; };
process.stdout.write(JSON.stringify([r(''), r('general'), r('d1')]));
"""
    out = subprocess.run([node, "-e", code, str(Path("docs/kpi-lib.js").resolve())], capture_output=True, text=True, check=True)
    assert json.loads(out.stdout) == [[["a", "b", "c"], 3], [["a", "c"], 2], [["a", "b"], 1]]
