"""Angor Coordination, lot 1 (v0.33) : garde-fous du schéma supabase/coordination.sql, vérifiables sans base.
Les droits réels se testent sur un PostgreSQL local (doc/COORDINATION.md, section « Tester »)."""
import re
from pathlib import Path

SQL = (Path(__file__).resolve().parents[1] / "supabase" / "coordination.sql").read_text(encoding="utf-8")
TABLES = re.findall(r"create table if not exists public\.(\w+)", SQL)


def test_toutes_les_tables_ont_la_securite_par_ligne():
    assert len(TABLES) == 12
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
    assert 'data-need="data.js calendar.js"' in html and 'name="robots" content="noindex"' in html


def test_suivi_du_dossier_lot3():
    """v0.33 : toutes les décisions du dossier passent par les fonctions tracées ; fil en temps réel avec repli."""
    root = Path(__file__).resolve().parents[1]
    js = (root / "docs" / "coordination.js").read_text(encoding="utf-8")
    for f in ("ops_set_state", "ops_set_step", "ops_set_lever", "ops_close_case"):
        assert f"A.rpc('{f}'" in js, f
    assert "/realtime/v1/websocket" in js and "phx_join" in js and "15000" in js     # temps réel, sinon relecture
    assert "'ops_case_levers'" in SQL.split("temps réel (fil, journal, KPI)")[1]     # leviers diffusés en direct
    assert re.search(r"rest\('ops_messages', \{ method: 'POST', body: \{ case_id: C\.id, body \}", js)   # ni auteur ni « système » envoyés


def test_kpi_du_plateau_lot4():
    """v0.33 : KPI agrégés par plateau dans le dossier, seuils du plateau, capacité avec leviers, mise à jour en direct."""
    root = Path(__file__).resolve().parents[1]
    js = (root / "docs" / "coordination.js").read_text(encoding="utf-8")
    assert "ops_kpi_points?select=*&desk_id=in.(" in js and "table: 'ops_kpi_points'" in js
    for k in ("answer_rate_min", "avg_wait_max_s", "abandon_max"):
        assert k in js
    assert "Voir les chiffres" in js                                   # chiffres lisibles sans la courbe
    html = (root / "docs" / "coordination.html").read_text(encoding="utf-8")
    assert html.index("vendor/chartjs/chart.umd.min.js") < html.index("coordination.js")


def test_anticipation_faisceaux_lot6():
    """v0.33 : prévision ≠ fait ; un indice seul = « à surveiller », plusieurs indices qui convergent = pré-alerte ;
    vigilance orange comptée une fois ; hausse apprise (≥ 3 dossiers) prioritaire sur la hausse paramétrée."""
    import json
    import shutil
    import subprocess
    import pytest
    node = shutil.which("node")
    if not node:
        pytest.skip("node absent")
    root = Path(__file__).resolve().parents[1]
    script = r"""
const A = require(process.argv[1]); const H = 3600000, now = Date.parse('2026-12-01T21:00:00Z'), iso = t => new Date(t).toISOString();
const desks = [{ id: 'd1', code: 'HAB', name: 'Habitation', base_capacity: 60 }, { id: 'd3', code: 'TRAV', name: 'Travel', base_capacity: 40 }];
const kpi = []; for (let t = now - 7 * 24 * H; t <= now; t += H / 2) kpi.push({ desk_id: 'd1', at: iso(t), incoming: 40 });
const xs = A.indices({ watch: ['FR'], desks, kpi, data: {
  events: [{ id: 'm', source: 'Meteoalarm', title: 'Vigilance orange vent', category: 'storm', severity: 3, date: iso(now + 6 * H), country: 'FR' },
           { id: 'f', source: 'presse', title: 'Incendie', category: 'wildfire', severity: 2, date: iso(now - 2 * H), country: 'FR' }],
  news: [{ id: 'n', title: 'Des rafales attendues demain', category: 'storm', date: iso(now - H), country: 'FR' },
         { id: 'z', title: 'Le ministre commente le budget', category: 'political', date: iso(now - H), country: 'FR' }] },
  calendar: { events: [{ d: '2026-12-03', iso: 'FR', type: 'strike', t_fr: 'Grève' }] } }, now);
const P = c => A.DEFAULT_PATTERNS.find(p => p.code === c), learned = [{ family: P('TEMPETE').family, desk_id: 'd1', n: 3, median_uplift: 100 }];
const t = A.evaluate(P('TEMPETE'), xs, { desks, kpi, learned, levers: [{ name: 'L', capacity_gain: 14 }] }, now), g = A.evaluate(P('GREVE'), xs, { desks, kpi }, now);
console.log(JSON.stringify({ kinds: xs.map(x => x.origin + ':' + x.kind), t: [t.level, t.score, t.hits.length], hab: t.impacts.find(i => i.desk.code === 'HAB'), g: g.level }));
"""
    out = json.loads(subprocess.run([node, "-e", script, str(root / "docs" / "coordination-anticipation.js")], capture_output=True,
                                    text=True, check=True).stdout)
    assert "event:prevision" in out["kinds"] and "event:fait" in out["kinds"] and "calendar:prevision" in out["kinds"]
    assert not any(k.startswith("news") for k in out["kinds"] if "budget" in k) and out["kinds"].count("news:prevision") == 1
    assert out["t"] == ["alert", 4, 2]                     # vigilance orange (3, comptée une fois) + annonce (1)
    assert out["hab"]["uplift"] == 100 and out["hab"]["learned"] == 3 and out["hab"]["peak"] == 80 and out["hab"]["gap"] == 20
    assert out["g"] == "watch"                             # une grève à l'agenda seule : à surveiller, pas pré-alerte


def test_faisceau_capacite_et_sitrep():
    """v0.33 : un faisceau « capacité » réduit nos moyens (demande habituelle face à la capacité restante) ; une
    actualité qui décrit une panne en cours compte comme un fait ; le SitRep reprend décisions, leviers, KPI, sans e-mail."""
    import json
    import shutil
    import subprocess
    import pytest
    node = shutil.which("node")
    if not node:
        pytest.skip("node absent")
    root = Path(__file__).resolve().parents[1]
    script = r"""
const A = require(process.argv[1]); const H = 3600000, now = Date.parse('2026-12-01T21:00:00Z'), iso = t => new Date(t).toISOString();
const desks = [{ id: 'd2', code: 'AUTO', name: 'Auto', base_capacity: 80 }];
const kpi = []; for (let t = now - 7 * 24 * H; t <= now; t += H / 2) kpi.push({ desk_id: 'd2', at: iso(t), incoming: 60 });
const xs = A.indices({ watch: ['FR'], desks, kpi, signals: [{ id: 's', status: 'watch', nature: 'fait', created_at: iso(now - H), title: 'Panne de la téléphonie (SVI)', source: 'Superviseur' }],
  data: { news: [{ id: 'n', title: 'Panne géante chez un opérateur', category: 'infrastructure', date: iso(now - H), country: 'FR' }] } }, now);
const r = A.evaluate(A.DEFAULT_PATTERNS.find(p => p.code === 'CAPA_TEL'), xs, { desks, kpi }, now), i = r.impacts[0];
console.log(JSON.stringify({ level: r.level, kinds: xs.map(x => x.origin + ':' + x.kind), effect: i.effect, peak: i.peak, cap: i.capacity, gap: i.gap }));
"""
    out = json.loads(subprocess.run([node, "-e", script, str(root / "docs" / "coordination-anticipation.js")], capture_output=True,
                                    text=True, check=True).stdout)
    assert out["level"] == "alert" and "news:fait" in out["kinds"] and "signal:fait" in out["kinds"]
    assert out["effect"] == "capacite" and out["peak"] == 60 and out["cap"] == 40 and out["gap"] == 20   # 80 × (1 − 50 %)
    assert "add column if not exists effect" in SQL
    js = (root / "docs" / "coordination.js").read_text(encoding="utf-8")
    for part in ("1. SITUATION", "2. IMPACT OPÉRATIONNEL", "3. DÉCISIONS", "4. LEVIERS", "5. AVANCEMENT DU CYCLE"):
        assert part in js, part
    assert "fonction, jamais l'e-mail" in js and "S.me.email" not in js.split("function sitrepData")[1].split("function sitrepText")[0]


def test_calibrage_sur_historique():
    """v0.33 : un épisode passé devient un dossier historique clos (fonction réservée au back-office, sans message
    dans le fil, sans doublon au réimport) ; le robot peut lire les hausses apprises avec la clé de service."""
    f = SQL.split("create or replace function public.ops_import_episode")[1].split("end $$;")[0]
    assert "private.ops_rank(p_org) < 5" in f and "p_end > now()" in f and "ref like 'HIST-%'" in f
    assert "ops_messages" not in f                                   # rien dans le fil
    assert re.search(r"revoke execute on function public\.ops_import_episode\(", SQL)
    assert "'service_role'" in SQL.split("function public.ops_learned_impacts")[1].split("end $$;")[0]
    js = (Path(__file__).resolve().parents[1] / "docs" / "coordination-admin.js").read_text(encoding="utf-8")
    assert "'ops_import_episode'" in js and "auto_anticipation" in js and "telegram_chat_id" in js
