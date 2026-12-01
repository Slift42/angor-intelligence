"""Angor Coordination, lot 1 (v0.33) : garde-fous du schéma supabase/coordination.sql, vérifiables sans base.
Les droits réels se testent sur un PostgreSQL local (doc/COORDINATION.md, section « Tester »)."""
import re
from pathlib import Path

SQL = (Path(__file__).resolve().parents[1] / "supabase" / "coordination.sql").read_text(encoding="utf-8")
TABLES = re.findall(r"create table if not exists public\.(\w+)", SQL)


def test_toutes_les_tables_ont_la_securite_par_ligne():
    assert len(TABLES) == 11
    loop = re.search(r"foreach t in array array\[([^\]]+)\] loop\s+execute format\('alter table public\.%I enable row level", SQL)
    assert loop and set(re.findall(r"'(\w+)'", loop.group(1))) == set(TABLES)


def test_journal_et_dossiers_sans_ecriture_directe():
    grants = " ".join(re.findall(r"grant [^;]+ to authenticated;", SQL))
    for t in ("ops_cases", "ops_case_events", "ops_case_levers"):
        assert not re.search(rf"grant (insert|update|delete)[^;]*public\.{t}\b", grants), t


def test_fonctions_de_decision_fermees_aux_anonymes():
    for f in ("ops_open_case", "ops_set_state", "ops_set_lever", "ops_set_step", "ops_close_case"):
        assert f"create or replace function public.{f}(" in SQL and "security definer" in SQL
        assert re.search(rf"revoke execute on function [^;]*public\.{f}\(", SQL), f
    assert "motif obligatoire" in SQL and "résumé de clôture obligatoire" in SQL


def test_relancable():
    assert "create table if not exists" in SQL and "drop policy if exists" in SQL and "create table public." not in SQL


def test_metronome_de_collecte():
    """v0.33 : la base relance la collecte toutes les 30 min (planification GitHub sautée 7 h dans la nuit du 1er/12)."""
    m = (Path(__file__).resolve().parents[1] / "supabase" / "metronome.sql").read_text(encoding="utf-8")
    assert "vault.decrypted_secrets" in m and "github_pat" not in m           # jeton dans le coffre, jamais dans le dépôt
    assert "btrim(decrypted_secret, E' \\t\\r\\n')" in m                          # saut de ligne collé avec le jeton retiré
    assert "revoke execute on function private.dispatch_collect() from public, anon, authenticated" in m
    assert "/actions/workflows/collecte.yml/dispatches" in m and "cron.schedule('angor-metronome'" in m


def test_back_office_des_operations():
    """v0.33 : back-office (docs/coordination-admin.html) et ses fonctions de base, réservées à l'ops_admin."""
    root = Path(__file__).resolve().parents[1]
    js = (root / "docs" / "coordination-admin.js").read_text(encoding="utf-8")
    for f in ("ops_member_list", "ops_add_member", "ops_seed_org"):
        assert f"create or replace function public.{f}(" in SQL and f"'{f}'" in js
        assert re.search(rf"revoke execute on function [^;]*public\.{f}\(", SQL), f
    assert SQL.count("if private.ops_rank(p_org) < 5 then raise exception 'droits insuffisants'") >= 3
    assert "dernier administrateur des opérations" in SQL                      # l'organisation garde un ops_admin
    assert "on_conflict=desk_id,at" in js and "resolution=merge-duplicates" in js   # tranche réimportée = remplacée
    html = (root / "docs" / "coordination-admin.html").read_text(encoding="utf-8")
    assert 'name="robots" content="noindex"' in html and "coordination-admin.js?v=" in html
    assert "coordination-admin.html" in (root / "docs" / "admin.html").read_text(encoding="utf-8")


def test_page_de_coordination_lot2():
    """v0.33 : registre des signaux, veille Angor et ouverture de dossier par la seule fonction ops_open_case."""
    root = Path(__file__).resolve().parents[1]
    js = (root / "docs" / "coordination.js").read_text(encoding="utf-8")
    assert "'ops_open_case'" in js and "ops_cases?" in js
    assert not re.search(r"rest\('ops_cases'|ops_cases\?id=eq[^']*PATCH|ops_case_events', \{ method", js)   # jamais d'écriture directe
    assert "create unique index if not exists ops_signals_angor" in SQL      # un événement Angor = un signal au plus
    assert "watch_countries" in js and "watch_min_severity" in js
    html = (root / "docs" / "coordination.html").read_text(encoding="utf-8")
    assert 'data-need="data.js"' in html and 'name="robots" content="noindex"' in html


def test_suivi_du_dossier_lot3():
    """v0.33 : toutes les décisions du dossier passent par les fonctions tracées ; fil en temps réel avec repli."""
    root = Path(__file__).resolve().parents[1]
    js = (root / "docs" / "coordination.js").read_text(encoding="utf-8")
    for f in ("ops_set_state", "ops_set_step", "ops_set_lever", "ops_close_case"):
        assert f"A.rpc('{f}'" in js, f
    assert "/realtime/v1/websocket" in js and "phx_join" in js and "15000" in js     # temps réel, sinon relecture
    assert "'ops_case_levers'" in SQL.split("temps réel (fil, journal, KPI)")[1]     # leviers diffusés en direct
    assert re.search(r"rest\('ops_messages', \{ method: 'POST', body: \{ case_id: C\.id, body \}", js)   # ni auteur ni « système » envoyés
