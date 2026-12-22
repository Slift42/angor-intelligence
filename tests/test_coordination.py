"""Angor Coordination, lot 1 (v0.33) : garde-fous du schéma supabase/coordination.sql, vérifiables sans base.
Les droits réels se testent sur un PostgreSQL local (doc/COORDINATION.md, section « Tester »)."""
import re
from pathlib import Path

SQL = (Path(__file__).resolve().parents[1] / "supabase" / "coordination.sql").read_text(encoding="utf-8")
TABLES = re.findall(r"create table if not exists public\.(\w+)", SQL)


def test_toutes_les_tables_ont_la_securite_par_ligne():
    assert len(TABLES) == 15
    loop = re.search(r"foreach t in array array\[([^\]]+)\] loop\s+execute format\('alter table public\.%I enable row level", SQL)
    apart = {"ops_signal_feedback", "ops_kpi_shares", "analyst_verdicts"}   # v0.66, v0.91, v0.92 : ajoutées à part
    assert loop and set(re.findall(r"'(\w+)'", loop.group(1))) == set(TABLES) - apart
    for t in apart:
        assert f"alter table public.{t} enable row level security" in SQL, t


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
    # v0.125 : l'import des KPI est passé dans la Coordination (docs/coordination-kpi-import.js)
    imp = (root / "docs" / "coordination-kpi-import.js").read_text(encoding="utf-8")
    assert "on_conflict=desk_id,at" in imp and "resolution=merge-duplicates" in imp   # tranche réimportée = remplacée
    assert "Scénarios & plan de réponse" in js and "renderKpi" not in js   # v0.133 : intitulés explicites
    assert "coordination-kpi-import.js?v=" in (root / "docs" / "coordination.html").read_text(encoding="utf-8")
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
    assert 'data-need="data.js data_older.js calendar.js chains.js"' in html and 'name="robots" content="noindex"' in html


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
    assert html.index("lib-lazy.js") < html.index("coordination.js")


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
  calendar: { events: [{ d: '2026-12-03', iso: 'FR', type: 'strike', strike: 'transport', t_fr: 'Grève' }] } }, now);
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
  data: { events: [{ id: 'e', title: 'Panne nationale du réseau Orange', category: 'infrastructure', severity: 3, date: iso(now - H), country: 'FR', source: 'Press' }], news: [{ id: 'n', title: 'Panne géante chez un opérateur', category: 'infrastructure', date: iso(now - H), country: 'FR' }] } }, now);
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
    assert "'ops_import_episode'" in js and "auto_anticipation" in js and "alert_emails" in js and "desk_emails" in js


def test_faisceau_compose_chaine_de_risque():
    """Chaînes de risque, étape 2 (suivi n° 80) : une chaîne en pré-alerte devient un indice « prévision » qui déclenche
    son faisceau composé, avec le pourquoi critère par critère et la hausse de la chaîne pondérée par son intensité ;
    une hausse apprise sur les dossiers la remplace ; « à surveiller » ne fait que surveiller ; un résultat périmé
    (plus de 12 h) est ignoré ; les faisceaux composés suivent les chaînes de config/foresight/chains/."""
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
const desks = [{ id: 'd1', code: 'HAB', name: 'Habitation', base_capacity: 60 }, { id: 'd2', code: 'AUTO', name: 'Auto', base_capacity: 80 }];
const kpi = []; for (let t = now - 7 * 24 * H; t <= now; t += H / 2) kpi.push({ desk_id: 'd1', at: iso(t), incoming: 40 });
const exp = { op: 'OU', label: 'x', degre: 0.9, criteres: [
  { var: 'rafales', label: 'Rafales maximales sur 3 h (70 → 100 km/h)', valeur: 97, degre: 0.9 },
  { var: 'vigilance_vent', label: 'Vigilance vent orange', valeur: 0, degre: 0 }] };
const chain = level => ({ code: 'TEMPETE_HAB', nom: { fr: 'Tempête, vent violent → habitation' }, pays: 'FR', level, score: 0.9,
  exposition: { points: 300, surveiller: 4, prealerte: level === 'surveiller' ? 0 : 3, alerte: 0, departements: ['29'], population: 250000 },
  impacts: [{ secteur: 'habitation', plateau: 'HAB', hausse: 60, hausse_estimee: level === 'surveiller' ? 0 : 54, debut: iso(now + 8 * H), fin: iso(now + 90 * H) },
            { secteur: 'automobile', plateau: 'AUTO', hausse: 20, hausse_estimee: level === 'surveiller' ? 0 : 18, debut: iso(now + 6 * H), fin: iso(now + 40 * H) }],
  points: ['Brest', 'Quimper', 'Lorient'].map((nom, i) => ({ nom, dep: '29', level: level === 'surveiller' ? 'surveiller' : 'prealerte', score: 0.9 - i / 10,
    pic: iso(now + 12 * H), debut: iso(now + 6 * H), fin: iso(now + 20 * H), explication: exp })) });
const P = A.DEFAULT_PATTERNS.find(p => p.code === 'TEMPETE_HAB'), opts = { desks, kpi };
const run = (chains, o) => A.evaluate(P, A.indices({ watch: ['FR'], desks, kpi, chains }, now), Object.assign({}, opts, o || {}), now);
const r = run({ generated: iso(now - 2 * H), chains: [chain('prealerte')] }), hab = r.impacts.find(i => i.desk.code === 'HAB');
const learned = run({ generated: iso(now - 2 * H), chains: [chain('prealerte')] }, { learned: [{ family: P.family, desk_id: 'd1', n: 4, median_uplift: 100 }] });
const fams = Object.fromEntries(A.DEFAULT_PATTERNS.map(p => [p.code, p.family]));
console.log(JSON.stringify({ level: r.level, composed: r.composed, other: A.isComposed(A.DEFAULT_PATTERNS[0]), why: r.chain.why, until: iso(r.until), from: iso(r.from),
  hab: [hab.uplift, hab.from_chain, hab.peak], learned: learned.impacts.find(i => i.desk.code === 'HAB').uplift,
  watch: run([chain('surveiller')]).level, stale: run({ generated: iso(now - 13 * H), chains: [chain('alerte')] }).level, none: run(null).level,
  family: [fams.TEMPETE_HAB === fams.TEMPETE, fams.CRUE_HAB === fams.CRUE], chainsFr: A.CHAINS_FR }));
"""
    out = json.loads(subprocess.run([node, "-e", script, str(root / "docs" / "coordination-anticipation.js")], capture_output=True,
                                    text=True, check=True).stdout)
    assert out["level"] == "alert" and out["composed"] is True and out["other"] is False
    assert out["why"][0].startswith("Brest (29) : Rafales maximales sur 3 h (70 → 100 km/h) = 97 (90 %)")
    assert "Vigilance vent" not in out["why"][0]                    # critère à 0 : pas dans le pourquoi
    assert out["from"] == "2026-12-02T03:00:00.000Z" and out["until"] == "2026-12-05T15:00:00.000Z"
    assert out["hab"] == [54, True, 62]                              # 60 % × intensité 0,9 ; 40 × 1,54
    assert out["learned"] == 100                                     # hausse apprise (même famille) prioritaire
    assert out["watch"] == "watch" and out["stale"] == "calm" and out["none"] == "calm"
    assert out["family"] == [True, True]                             # une tempête = un seul signal (robot)
    # les faisceaux composés suivent les chaînes du dépôt (code, plateaux, hausses)
    conf = {}
    for f in (root / "config" / "foresight" / "chains").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        if "code" in d:
            conf[d["code"]] = {i["plateau"]: i["hausse"] for i in d["impacts"] if i.get("plateau")}
    assert {c["code"]: {i["plateau"]: i["hausse"] for i in c["impacts"]} for c in out["chainsFr"]} == conf
    js = (root / "docs" / "coordination.js").read_text(encoding="utf-8")
    assert "chains: window.VS_CHAINS" in js and "openAreas(r.pattern" in js
    assert "chains.js" in (root / "docs" / "coordination.html").read_text(encoding="utf-8")
    assert "chain: 'Chaîne de risque'" in (root / "docs" / "coordination-admin.js").read_text(encoding="utf-8")


def test_intitules_explicites_v0133():
    root = Path(__file__).resolve().parents[1]
    co = (root / "docs" / "coordination.js").read_text(encoding="utf-8")
    ad = (root / "docs" / "coordination-admin.js").read_text(encoding="utf-8")
    for t in ("'Signaux à trier'", "'Dossiers en cours'", "'Pics d\\'appels prévus'", "'Ajouter un signal'",
              "'Bilan des prévisions'", "'Rapports & Analytics'"):
        assert t in co, t
    for t in ("'Organisation & e-mails'", "'Équipe & droits'", "'Plateaux & destinataires'", "'Scénarios & plan de réponse'"):
        assert t in ad, t
    assert "TAB_HELP[S.tab]" in co and "TAB_HELP[S.tab]" in ad          # une phrase d'aide sous chaque onglet
    for f in ("coordination.js", "coordination-admin.js", "coordination-tips.js", "kpi-lib.js"):
        s = (root / "docs" / f).read_text(encoding="utf-8")
        assert "faisceau" not in s.lower(), f                           # jargon retiré de l'interface


def test_logigramme_coordination_v0142():
    root = Path(__file__).resolve().parents[1]
    co = (root / "docs" / "coordination.js").read_text(encoding="utf-8")
    ui = (root / "docs" / "coord-ui.js").read_text(encoding="utf-8")
    assert "${flowBanner(n)}" in co and "window.AngorFlow.bind(main, FLOW" in co
    for tab in ("'angor'", "'antic'", "'manual'", "'signals'", "'cases'", "'bilan'", "'kpi'"):
        assert f"tab: {tab}" in co, tab
    assert "function banner(" in ui and "aria-current=\"step\"" in ui and "localStorage" in ui
    assert "coord-ui.js?v=" in (root / "docs" / "coordination.html").read_text(encoding="utf-8")
    css = (root / "docs" / "account.css").read_text(encoding="utf-8")
    assert ".flow {" in css and "prefers-reduced-motion" in css


def test_reglages_en_etapes_et_onglets_groupes_v0143():
    root = Path(__file__).resolve().parents[1]
    ad = (root / "docs" / "coordination-admin.js").read_text(encoding="utf-8")
    co = (root / "docs" / "coordination.js").read_text(encoding="utf-8")
    assert "${setupSteps()}" in ad and "window.AngorFlow.stepper(" in ad
    for k in ("tab: 'org'", "tab: 'members'", "tab: 'desks'", "tab: 'risks'", "tab: 'dispositif'"):
        assert k in ad, k
    assert "coord-ui.js?v=" in (root / "docs" / "coordination-admin.html").read_text(encoding="utf-8")
    order = re.search(r"const TABS = \{([^}]*)\}", co).group(1)
    assert [k for k in re.findall(r"(\w+):", order)] == ["signals", "cases", "add", "antic", "bilan", "kpi"]   # v0.147
    assert "TAB_GROUP_START[k]" in co and "votre rôle : <span>" in co


def test_animations_legeres_v0144():
    root = Path(__file__).resolve().parents[1]
    ui = (root / "docs" / "coord-ui.js").read_text(encoding="utf-8")
    assert "function mark(" in ui and "function settle(" in ui and "prefers-reduced-motion" in ui
    for f in ("coordination.js", "coordination-admin.js"):
        assert "window.AngorFlow.settle(main, S.ink)" in (root / "docs" / f).read_text(encoding="utf-8"), f
    acc = (root / "docs" / "account.css").read_text(encoding="utf-8")
    app = (root / "docs" / "app.css").read_text(encoding="utf-8")
    assert "#body.enter > *" in acc and "dialog[open]" in acc and ".tab-ink" in acc
    assert ".tab-body:not([hidden]) { animation: vs-rise" in app
    # chaque feuille coupe ses animations pour qui les a désactivées dans son système
    assert acc.rstrip().endswith("}") and acc.count("prefers-reduced-motion") >= 2 and app.count("prefers-reduced-motion") >= 2


def test_finitions_v0145():
    root = Path(__file__).resolve().parents[1]
    ui = (root / "docs" / "coord-ui.js").read_text(encoding="utf-8")
    assert "function hero(" in ui and "function savebar(" in ui and "window.onbeforeunload" in ui
    ad = (root / "docs" / "coordination-admin.js").read_text(encoding="utf-8")
    assert "window.AngorFlow.savebar($('#f-o')" in ad and "tr.classList.add('dirty')" in ad
    for f in ("coordination.js", "coordination-admin.js"):
        js = (root / "docs" / f).read_text(encoding="utf-8")
        assert "window.AngorFlow.hero(S.org.name" in js and "const PL = k =>" in js, f
    css = (root / "docs" / "account.css").read_text(encoding="utf-8")
    assert ".savebar {" in css and ".hero {" in css and ".empty::before" in css


def test_organisation_en_sections_v0146():
    root = Path(__file__).resolve().parents[1]
    ad = (root / "docs" / "coordination-admin.js").read_text(encoding="utf-8")
    assert ad.count('<fieldset class="sec">') == 4 and 'role="switch" id="o-auto"' in ad
    for i in ("o-name", "o-prefix", "o-zones", "o-sev", "o-auto", "o-mails", "o-lang", "o-test", "o-fam", "o-notice"):
        assert f"'{i}'" in ad or f'id="{i}"' in ad, i
    assert "label.sw input[type=\"checkbox\"]" in (root / "docs" / "account.css").read_text(encoding="utf-8")


def test_ajouter_un_signal_v0147():
    root = Path(__file__).resolve().parents[1]
    co = (root / "docs" / "coordination.js").read_text(encoding="utf-8")
    assert "add: 'Ajouter un signal'" in co and "const ADD_MODES = { angor:" in co and "function renderAdd()" in co
    assert "manual: 'Signaler un fait'" not in co and "angor: 'Événements Angor à importer'" not in co
    assert "else if (ADD_MODES[h]) { S.tab = 'add'; S.addMode = h; }" in co   # anciens liens
    assert "function renderAngor(box)" in co and "function renderManual(box)" in co


def test_tableaux_en_cartes_sur_telephone_v0148():
    root = Path(__file__).resolve().parents[1]
    ui = (root / "docs" / "coord-ui.js").read_text(encoding="utf-8")
    assert "function cardify(" in ui and "new MutationObserver" in ui and "data-label" in ui
    assert "querySelectorAll('button, .tip')" in ui      # l'icône d'infobulle n'entre pas dans l'intitulé
    css = (root / "docs" / "account.css").read_text(encoding="utf-8")
    assert "table.t.cardy td::before { content: attr(data-label)" in css
