/* Angor Coordination – page de travail, lots 2 à 6 (v0.33) : registre des signaux (veille Angor + saisie manuelle),
   qualification (surveiller, ignorer) et ouverture d'un dossier (fonction ops_open_case). Lot 3 : vue du dossier
   (état motivé, cycle en 5 étapes, leviers, RACI de l'état, fil de coordination en temps réel, journal, clôture). Tables et droits : supabase/coordination.sql. */
(function () {
  'use strict';
  const A = window.AngorAccount;
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  try { const th = JSON.parse(localStorage.getItem('vs-theme')); if (th) document.documentElement.dataset.theme = th; } catch (e) { /* */ }
  const main = $('#main');
  const q = encodeURIComponent;
  const hm = d => new Date(d).toLocaleString('fr-FR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
  const store = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } };
  const RANK = { ops_admin: 5, coordinator: 4, supervisor: 3, agent: 2, viewer: 1 };
  const STATES = { A: 'Normal', B: 'Surveillance', C: 'Perturbation', D: 'Incident', E: 'Crise' };
  const STATUS = { new: 'nouveau', watch: 'surveillé', qualified: 'dossier', ignored: 'écarté' };
  const DIMS = { demande: 'Demande (afflux d\'appels)', capacite: 'Capacité (moyens réduits)', combinee: 'Combinée' };
  const SOURCES = ['Indicateur interne', 'Superviseur de plateau', 'Prestataire', 'Client ou partenaire', 'Autorités', 'Autre'];
  // v0.133 : une phrase sous les onglets dit ce qu'on fait dans l'onglet ouvert
  const TAB_HELP = {
    signals: 'Tout ce qui vient d\'être signalé ou détecté et attend une décision : l\'ignorer, le surveiller ou ouvrir un dossier.',
    cases: 'Les perturbations prises en charge : état (B à E), responsable, leviers activés, fil de discussion et bilan à la clôture.',
    antic: 'Les hausses d\'appels que vos scénarios prévoient pour les prochains jours, plateau par plateau, à partir des indices faibles.',
    manual: 'Notez un fait observé ou annoncé (appel d\'un client, alerte d\'un prestataire…) : il rejoint les signaux à trier.',
    angor: 'Les événements de la carte Angor dans vos pays suivis : choisissez ceux à transformer en signaux.',
    add: 'Deux façons d\'ajouter un signal : importer un événement de la carte Angor, ou saisir un fait observé ou annoncé. Il rejoint les signaux à trier.',
    bilan: 'Ce que les pré-alertes passées annonçaient, ce qui est vraiment arrivé et l\'impact mesuré sur vos plateaux.',
    kpi: 'Alertes envoyées et retours des plateaux, plateau par plateau : choisissez le plateau dans le menu.' };
  // v0.133 : intitulés explicites ; v0.143 : rangés dans l'ordre du circuit, en trois groupes (au quotidien · alimenter · apprendre)
  // v0.147 : « Signaler un fait » et « Événements Angor à importer » réunis dans « Ajouter un signal » (deux modes)
  const TABS = { signals: 'Signaux à trier', cases: 'Dossiers en cours', add: 'Ajouter un signal', antic: 'Pics d\'appels prévus', bilan: 'Bilan des prévisions', kpi: 'Rapports & Analytics' };
  const TAB_GROUP_START = { add: 'Alimenter', bilan: 'Apprendre' };
  const ADD_MODES = { angor: 'Depuis la carte Angor', manual: 'Saisir un fait' };
  const S = { me: null, rank: 0, orgs: [], roles: {}, org: null, desks: [], signals: [], cases: [], tab: 'signals', filter: 'open', sel: null, timer: null };

  function msg(text, kind) { const el = $('#m'); if (el) el.innerHTML = text ? `<div class="msg ${kind || 'err'}">${esc(text)}</div>` : ''; }
  async function act(btn, fn, ok) {
    if (btn) btn.disabled = true;
    try { await fn(); await loadOrg(); render(); if (ok) msg(ok, 'ok'); }
    catch (e) { msg(e.message); if (btn) btn.disabled = false; }
  }
  const deskName = id => (S.desks.find(d => d.id === id) || {}).name || '';
  const settings = () => S.org.settings || {};

  /* ------------------------------------------------ données */
  async function loadOrgs() {
    S.orgs = await A.rest('ops_orgs?select=*&order=name');
    const mine = await A.rest(`ops_members?select=org_id,ops_role,function&user_id=eq.${q(S.me.id)}`);
    S.roles = Object.fromEntries(mine.map(m => [m.org_id, m.ops_role]));
    S.funcs = Object.fromEntries(mine.map(m => [m.org_id, m.function]));
    S.org = S.orgs.find(o => o.id === store('angor-ops-org')) || S.orgs[0] || null;
  }
  async function loadOrg() {
    if (!S.org) return;
    S.rank = S.me.role === 'admin' ? 5 : RANK[S.roles[S.org.id]] || 0;
    const o = q(S.org.id), since = new Date(Date.now() - 14 * 86400000).toISOString();
    [S.desks, S.signals, S.cases] = await Promise.all([
      A.rest(`ops_desks?select=id,code,name,active,base_capacity,thresholds&org_id=eq.${o}&order=code`),
      A.rest(`ops_signals?select=*&org_id=eq.${o}&or=(created_at.gte.${q(since)},status.in.(new,watch))&order=created_at.desc&limit=500`),
      A.rest(`ops_cases?select=id,ref,title,state,dimension,family,desk_ids,perimeter,owner_function,opened_at&org_id=eq.${o}&closed_at=is.null&order=opened_at.desc`)]);
    $('#to-admin').hidden = S.rank < 5;
  }

  /* événements Angor proposés : pays suivis, gravité minimale, 72 dernières heures, pas déjà importés */
  function angorEvents() {
    const D = window.VS_DATA || {}, st = settings();
    const countries = new Set(st.watch_countries && st.watch_countries.length ? st.watch_countries : ['FR']);
    const minSev = st.watch_min_severity || 2, since = new Date(Date.now() - 72 * 3600000).toISOString();
    const taken = new Set(S.signals.map(s => s.angor_event).filter(Boolean));
    return (D.events || []).filter(e => e.id && countries.has(e.country) && (e.severity || 0) >= minSev && String(e.date || '') >= since.slice(0, 19) && !taken.has(String(e.id)))
      .sort((a, b) => String(b.date).localeCompare(String(a.date))).slice(0, 80);
  }
  const catLabel = c => { const t = ((window.VS_DATA || {}).taxonomy || {}).categories || {}; return (t[c] && (window.AngorPick || (o => o && o.fr))(t[c])) || c || ''; };

  const PL = k => window.AngorLang === 'en' ? k !== 1 : k > 1;   // v0.145 : pluriel selon la langue (0 case / 0 dossier)
  /* ------------------------------------------------ v0.142 : logigramme du circuit, en bannière (docs/coord-ui.js) */
  const FLOW = { id: 'flow', key: 'angor-coord-flow', heading: 'Le circuit de la coordination', sub: 'Cliquez une étape pour ouvrir son onglet.',
    loop: 'Boucle d\'apprentissage : les hausses mesurées et les retours des plateaux recalent les scénarios et leurs seuils.' };
  const curTab = () => (S.tab === 'add' ? S.addMode || 'angor' : S.tab);   // le logigramme distingue les deux modes d'ajout
  function flowBanner(n) {
    if (!window.AngorFlow) return '';
    const ladder = `<span class="fl-ladder" aria-hidden="true">${['B', 'C', 'D', 'E'].map(x => `<span class="state ${x}">${x}</span>`).join('<i>›</i>')}</span>`;
    let nAngor = 0; try { nAngor = angorEvents().length; } catch (e) { /* données de la carte absentes */ }
    return window.AngorFlow.banner([
      { icon: 'in', title: 'Alimenter', desc: 'Les indices arrivent : événements de la carte, pics d\'appels prévus par vos scénarios, faits signalés.',
        chips: [{ tab: 'angor', label: 'Événements Angor', count: nAngor }, { tab: 'antic', label: 'Pics prévus' }, { tab: 'manual', label: 'Signaler un fait' }] },
      { icon: 'sort', title: 'Trier', desc: 'Chaque signal est qualifié : ignoré, surveillé (état B) ou transformé en dossier.', tab: 'signals', count: n },
      { icon: 'case', title: 'Piloter', desc: 'Le dossier monte ou descend d\'état ; leviers et RACI s\'appliquent, le fil garde la trace.', tab: 'cases', count: S.cases.length, extra: ladder },
      { icon: 'learn', title: 'Tirer le bilan', desc: 'Ce que la pré-alerte annonçait, ce qui est arrivé, l\'impact mesuré sur les plateaux.', tab: 'bilan' },
      { icon: 'report', title: 'Rendre compte', desc: 'Alertes envoyées, retours et tendances, plateau par plateau.', tab: 'kpi' }],
      Object.assign({ current: curTab() }, FLOW));
  }

  /* ------------------------------------------------ cadre */
  function render() {
    if (C.id) return renderCase();
    if (!S.org) {
      main.innerHTML = '<div class="card"><h2>Aucune organisation</h2><p>Vous n\'êtes membre d\'aucune organisation de coordination. Demandez à l\'administrateur des opérations de votre centre de vous ajouter.</p><a class="btn" href="compte.html">Mon compte</a></div>';
      return;
    }
    const n = S.signals.filter(s => s.status === 'new' && Date.now() - Date.parse(s.created_at) < 72 * 36e5).length;
    const role = ({ 5: 'administrateur', 4: 'coordinateur', 3: 'superviseur', 2: 'agent', 1: 'lecteur' })[S.rank] || '—';
    main.innerHTML = `<div class="card"><div class="orgbar">${window.AngorFlow ? window.AngorFlow.hero(S.org.name, [   // v0.145
          { n: S.cases.length, label: PL(S.cases.length) ? 'dossiers ouverts' : 'dossier ouvert' },
          { n, label: PL(n) ? 'signaux nouveaux' : 'signal nouveau', tone: n ? 'hot' : '' },
          { n: S.desks.filter(d => d.active !== false).length, label: 'plateaux actifs' }], `${esc((window.AngorTr || (x => x))('votre rôle'))}${window.AngorLang === 'en' ? ':' : ' :'} <span>${esc(role)}</span>`)
        : `<div><h1>${esc(S.org.name)}</h1><span class="hint">${S.cases.length} dossier(s) ouvert(s) · ${n} signal(aux) nouveau(x) · votre rôle : <span>${esc(role)}</span></span></div>`}
        ${S.orgs.length > 1 ? `<select class="i" id="org" aria-label="Organisation" style="width:auto">${S.orgs.map(o => `<option value="${esc(o.id)}" ${o.id === S.org.id ? 'selected' : ''}>${esc(o.name)}</option>`).join('')}</select>` : ''}</div></div>
      <div class="row sc-links"><a class="btn small" href="salle.html" target="_blank" rel="noopener">Salle de crise</a><a class="btn small" href="comparer.html" target="_blank" rel="noopener">Comparer des pays, critères de départ et de retour</a></div>
      ${flowBanner(n)}
      <div class="tabs grouped" role="tablist">${Object.entries(TABS).map(([k, l]) => `${TAB_GROUP_START[k] ? '<span class="tab-sep" aria-hidden="true"></span>' : ''}<button role="tab" data-tab="${k}" aria-selected="${S.tab === k}">${l}${k === 'signals' && n ? `<span class="badge">${n}</span>` : ''}${k === 'cases' && S.cases.length ? `<span class="badge">${S.cases.length}</span>` : ''}</button>`).join('')}</div>
      <p class="tab-help">${esc(TAB_HELP[S.tab] || '')}</p>
      <div id="m"></div><div id="body"></div>`;
    const goTab = t => {   // v0.144 : transition ; v0.147 : #angor et #manual ouvrent « Ajouter un signal » dans le bon mode
      if (ADD_MODES[t]) { S.addMode = t; t = 'add'; }
      S.ink = window.AngorFlow ? window.AngorFlow.mark(main) : null; S.tab = t; history.replaceState(null, '', '#' + (t === 'add' ? S.addMode : t)); render(); };
    main.querySelector('.tabs').onclick = ev => { const b = ev.target.closest('[data-tab]'); if (b && b.dataset.tab !== S.tab) goTab(b.dataset.tab); };
    if (window.AngorFlow) window.AngorFlow.bind(main, FLOW, t => { if (t !== curTab()) goTab(t); });
    if ($('#org')) $('#org').onchange = async ev => { S.org = S.orgs.find(o => o.id === ev.target.value); store('angor-ops-org', S.org.id); S.sel = null; AN.loaded = null; BL.loaded = null; await loadOrg(); render(); };
    ({ signals: renderSignals, antic: renderAntic, bilan: renderBilan, kpi: renderAlertKpi, add: renderAdd, cases: renderCases })[S.tab]();
    if (window.AngorFlow) window.AngorFlow.settle(main, S.ink); S.ink = null;
  }

  /* ------------------------------------------------ anticipation (lot 6) : scénarios d'indicateurs faibles */
  const LEVEL = { alert: ['Pré-alerte', 'E'], watch: ['À surveiller', 'C'], calm: ['Calme', 'A'] };
  const AN = { loaded: null, patterns: [], learned: [], kpi: [], levers: [], open: {} };
  async function loadAntic() {
    const o = q(S.org.id), since = new Date(Date.now() - 7 * 86400000 - 3600000).toISOString();
    const since90 = new Date(Date.now() - 90 * 86400000).toISOString();
    let measured;
    [AN.patterns, AN.learned, AN.kpi, AN.levers, measured] = await Promise.all([
      A.rest(`ops_patterns?select=*&org_id=eq.${o}&active=is.true&order=code`).catch(() => []),
      A.rpc('ops_learned_impacts', { p_org: S.org.id }).catch(() => []),
      A.rest(`ops_kpi_points?select=desk_id,at,incoming&org_id=eq.${o}&at=gte.${q(since)}&order=at.asc&limit=5000`).catch(() => []),
      A.rest(`ops_lever_catalog?select=name,capacity_gain,owner_function&org_id=eq.${o}`).catch(() => []),
      A.rest(`ops_signals?select=family,evidence&org_id=eq.${o}&nature=eq.prevision&source=like.Anticipation*&created_at=gte.${q(since90)}&limit=500`).catch(() => [])]);
    // v0.73 : hausses mesurées par le bilan, ajoutées à celles des dossiers (même calcul que le robot)
    AN.learned = window.AngorAnticipation.mergeLearned(AN.learned, measured, S.desks);
    AN.loaded = S.org.id;
  }
  const when = t => { const h = Math.round((t - Date.now()) / 3600000); return h > 1 ? `dans ${h} h (${hm(t)})` : h < -1 ? `il y a ${-h} h` : 'maintenant'; };
  const kindBadge = x => x.kind === 'prevision' ? '<span class="st watch">prévision</span>' : '<span class="st ignored">fait</span>';
  // v0.127 : pays suivis de l'organisation + pays des zones de ses plateaux actifs (même règle que le robot :
  // veille/coordination.py, effective_watch)
  function effectiveWatch(st) {
    const out = [...(st.watch_countries && st.watch_countries.length ? st.watch_countries : ['FR'])];
    const regs = (window.AngorZones || {}).regions || [], add = c => { c = c.slice(0, 2); if (/^[A-Z]{2}$/.test(c) && !out.includes(c)) out.push(c); };
    for (const d of S.desks.filter(x => x.active !== false)) {
      const p = (st.desk_alerts || {})[d.id] || {};
      (p.regions || []).forEach(r => ((regs.find(x => x.id === r) || {}).countries || []).forEach(add));
      (p.countries || []).map(c => String(c).toUpperCase()).forEach(add);
    }
    Object.keys(st.pattern_zones || {}).forEach(k => zonesOf(st.pattern_zones[k]).forEach(add));
    return out;
  }
  // v0.194 : pays d'un choix {regions, countries} ; métier et pays des plateaux, zones des scénarios (comme veille/coordination.py)
  const zonesOf = z => [...new Set([...((z || {}).regions || []).flatMap(r => (((window.AngorZones || {}).regions || []).find(x => x.id === r) || {}).countries || []), ...((z || {}).countries || []).map(c => String(c).toUpperCase())])];
  const scopedDesks = () => S.desks.filter(d => d.active).map(d => { const p = (settings().desk_alerts || {})[d.id] || {}; return Object.assign({}, d, { trade: p.trade || '', countries: zonesOf(p) }); });
  function anticIndices() {
    const st = settings();
    return window.AngorAnticipation.indices({ data: window.VS_DATA || {}, calendar: window.VS_CALENDAR || {}, watch: effectiveWatch(st),
      signals: S.signals, desks: S.desks.filter(d => d.active), kpi: AN.kpi, chains: window.VS_CHAINS || null });
  }
  // v0.172 : nom de la zone qui déclenche (pays ; « sans lieu » pour des indices internes ou d'agenda mondial)
  const zoneName = z => {
    const c = ((window.AngorZones || {}).countries || {})[z.country], en = window.AngorLang === 'en';
    return z.country ? `${c ? c[en ? 1 : 0] : z.country} (${fmtN(z.score)})` : `${en ? 'no location' : 'sans lieu'} (${fmtN(z.score)})`;
  };
  async function renderAntic() {
    if (!window.AngorAnticipation) { $('#body').innerHTML = '<div class="card"><p>Module d\'anticipation absent.</p></div>'; return; }
    if (AN.loaded !== S.org.id) { $('#body').innerHTML = '<div class="card"><p class="hint">Calcul des scénarios…</p></div>'; try { await loadAntic(); } catch (e) { msg(e.message); } }
    const xs = anticIndices(), opts = { desks: scopedDesks(), kpi: AN.kpi, learned: AN.learned, levers: AN.levers, base: settings().base_countries || [] };
    const res = AN.patterns.map(p => window.AngorAnticipation.evaluate(Object.assign({}, p, { zones: zonesOf((settings().pattern_zones || {})[p.code]) }), xs, opts)).sort((a, b) => (b.score / b.threshold) - (a.score / a.threshold));
    // un signal d'anticipation par zone et par scénario, ou par famille (même scénario : scénario type et scénario composé)
    // v0.173 : un signal ouvert ne couvre que sa zone (300 km, ou le pays) ; zone encore à annoncer, sinon le signal qui couvre
    const status = r => {
      const open = window.AngorAnticipation.openAreas(r.pattern, S.signals), by = z => open.find(o => window.AngorAnticipation.covers(o, z));
      const zone = r.zones.find(z => !by(z));
      return { zone, signal: !zone && r.zones.length ? by(r.zones[0]).signal : null };
    };
    const whyList = w => w && w.length ? `<div class="meta" style="margin-left:10px">Pourquoi : ${w.map(esc).join('<br>')}</div>` : '';
    const prev = xs.filter(x => x.kind === 'prevision' && x.at >= Date.now() - 24 * 3600000).sort((a, b) => a.at - b.at), done = xs.filter(x => x.kind === 'fait').sort((a, b) => b.at - a.at);
    const limited = window.AngorVault && window.AngorVault.mode === 'guest';
    const card = r => {
      const p = r.pattern, [lab, col] = r.level === 'alert' && r.stage === 'now' ? ['Situation en cours', 'E'] : LEVEL[r.level], tk = status(r).signal, pct = Math.min(100, Math.round(r.score / r.threshold * 100)), capa = p.effect === 'capacite';
      return `<div class="card"${r.level === 'alert' ? ' style="border-color:var(--bad)"' : ''}><div class="orgbar"><div><span class="state ${col}">${esc(lab)}</span> <strong>${esc(p.name)}</strong>
          <div class="meta">${r.composed ? '<strong>composé</strong> (chaîne de risque) · ' : ''}${capa ? '<strong>baisse de nos moyens</strong> · ' : ''}${esc(p.family || '')} · score ${fmtN(r.score)} <span>(seuil de déclenchement : ${fmtN(r.threshold)})</span>${r.level !== 'calm' ? ` · pic attendu ${r.from > Date.now() + 3600000 ? 'à partir de ' + hm(r.from) : 'dès maintenant'}, jusqu'à ${hm(r.until)}` : ''}</div></div>
          ${r.level !== 'calm' && S.rank >= 3 ? (tk ? `<span class="meta">signal créé ${hm(tk.created_at)}</span> ${lifeBadge(tk)}` : `<button class="btn small ${r.level === 'alert' ? 'ok' : ''}" data-anticipate="${esc(p.code)}">Créer un signal d'anticipation</button>`) : ''}</div>
        <div style="height:6px;border-radius:3px;background:var(--line);margin:8px 0"><div style="height:6px;border-radius:3px;width:${pct}%;background:${r.level === 'alert' ? 'var(--bad)' : r.level === 'watch' ? 'var(--warn)' : 'var(--muted)'}"></div></div>
        ${r.level !== 'calm' && r.zones.length ? `<div class="meta"><strong>Zone</strong> : ${esc(zoneName(r.zones[0]))}${r.zones.length > 1 ? ` · <strong>Autres zones au même niveau</strong> : ${esc(r.zones.slice(1, 9).map(zoneName).join(', '))}${r.zones.length > 9 ? ' …' : ''}` : ''}</div>` : ''}
        ${r.hits.length ? `<ul style="margin:4px 0 8px;padding-left:18px">${r.hits.map(h => `<li><strong>${esc(h.label)}</strong> <span class="meta">+${fmtN(h.points)} <span>(poids ${h.weight} × force ${fmtN(h.force)})</span></span><div class="meta">${h.items.map(x => `${x.kind === 'prevision' ? 'prévision' : 'fait'} · ${esc(x.source)} · ${esc(String(factLabel(x)).slice(0, 110))} · ${x.kind === 'prevision' ? when(x.at) : hm(x.at)}${whyList(x.why)}`).join('<br>')}${h.more ? `<br>+ ${h.more} autre(s)` : ''}</div></li>`).join('')}</ul>` : '<p class="meta">Aucun indicateur présent.</p>'}
        ${r.level !== 'calm' && r.impacts.length ? `<div class="scroll"><table class="t"><thead><tr><th>Plateau</th>${capa ? '<th>Baisse de capacité</th><th>Demande habituelle / 30 min</th><th>Capacité restante</th>' : '<th>Hausse attendue</th><th>Pic estimé / 30 min</th><th>Capacité</th>'}<th>Leviers pour couvrir</th></tr></thead><tbody>
          ${r.impacts.map(i => `<tr><td>${esc(i.desk.code)} · ${esc(i.desk.name)}</td><td>${i.effect === 'capacite' ? '−' : '+'}${fmtN(i.uplift)} % <span class="meta">${i.learned ? `(appris sur ${i.learned} cas : dossiers et bilans)` : i.from_chain ? '(chaîne, selon son intensité)' : '(paramétrée)'}</span></td>
            <td>${i.peak != null ? fmtN(i.peak) + ` <span class="meta">(réf. ${fmtN(i.base)})</span>` : '<span class="meta">KPI insuffisants</span>'}</td><td>${i.capacity != null ? fmtN(i.capacity) + (i.effect === 'capacite' && i.normal_capacity != null ? ` <span class="meta">(au lieu de ${fmtN(i.normal_capacity)})</span>` : '') : '—'}</td>
            <td>${i.gap > 0 ? `<strong style="color:var(--bad)">manque ≈ ${fmtN(i.gap)}</strong>${i.levers.length ? '<div class="meta">' + i.levers.map(l => esc(l.name) + ' (+' + fmtN(l.capacity_gain) + ')').join(', ') + '</div>' : ''}` : i.gap != null ? 'couvert' : '—'}</td></tr>`).join('')}</tbody></table></div>` : ''}</div>`;
    };
    const row = x => `<div class="ev"><div><div class="meta">${kindBadge(x)} ${esc(x.source)}${x.country ? ' · ' + esc(x.country) : ''}${x.place ? ' · ' + esc(placeOf(x.place)) : ''}</div><div style="font-size:14px">${esc(factLabel(x))}</div></div><span class="meta">${x.kind === 'prevision' ? when(x.at) : hm(x.at)}</span></div>`;
    $('#body').innerHTML = `<div class="card"><h2>Anticipation des pics d'activité</h2>
        <p class="hint antic-how">Chaque scénario additionne, zone par zone, des indicateurs faibles (vigilances, annonces, agenda, signaux internes, hausse naissante d'un plateau) : seuls comptent ensemble les indices proches (100 à 200 km selon le scénario) ou nationaux par nature, et chacun pèse selon sa source, sa gravité et leur nombre. Les scénarios « composés » suivent une chaîne de risque : conditions prévues réunies au même lieu, dans la même fenêtre (rafales, pluie puis gel, brouillard…), avec le pourquoi critère par critère (carte : <a href="risques.html">Risques à venir</a>). Un indice seul met « à surveiller » ; plusieurs indices qui convergent déclenchent la pré-alerte. La hausse attendue est apprise dès 3 cas sur vos dossiers passés et sur les hausses mesurées après chaque pré-alerte (onglet Bilan), sinon elle vient du paramétrage (back-office, onglet Scénarios). <a href="methode-prealertes.html">Méthode détaillée des pré-alertes</a>.</p>
        ${settings().auto_anticipation ? '<div class="msg info"><span>Anticipation automatique active : le robot crée les signaux de pré-alerte toutes les 30 minutes</span>' + (((settings().alert_emails || []).length || Object.keys(settings().desk_emails || {}).length) ? ' <span>et les envoie par e-mail aux listes de diffusion</span>' : '') + '.</div>' : ''}
        ${limited ? '<div class="msg warn">Données détaillées indisponibles : seuls les événements publics sont lus (pas le fil ni l\'agenda).</div>' : ''}
        ${!AN.patterns.length ? '<div class="msg info">Aucun scénario paramétré : Réglages → Scénarios & plan de réponse → « Charger les scénarios types ».</div>' : ''}</div>
      <div style="display:grid;gap:14px">${res.map(card).join('')}</div>
      <div class="split"><div class="card"><h2>Ce qui pourrait arriver (${prev.length})</h2>${prev.slice(0, 60).map(row).join('') || '<p class="empty">Aucune prévision.</p>'}</div>
        <div class="card"><h2>Ce qui est arrivé, 24 h (${done.length})</h2>${done.slice(0, 60).map(row).join('') || '<p class="empty">Aucun fait récent.</p>'}</div></div>`;
    $('#body').onclick = ev => {
      const b = ev.target.closest('[data-anticipate]'); if (!b) return;
      const r0 = res.find(x => x.pattern.code === b.dataset.anticipate); if (!r0) return;
      const z0 = status(r0).zone || r0.zones[0], r = Object.assign({}, r0, z0, { pattern: r0.pattern, zones: [z0] }), zname = z0.country ? ' · ' + zoneName(z0).replace(/ \([^)]*\)$/, '') : '';   // la zone pas encore annoncée
      const top = r.impacts.filter(i => i.peak != null).sort((a, c) => (c.gap || -1e9) - (a.gap || -1e9))[0] || r.impacts[0];
      const evidence = { pattern: r.pattern.code, until: new Date(r.until).toISOString(), window_h: r.pattern.window_h || 48, score: r.score, threshold: r.threshold, level: r.level, stage: r.stage || 'pre',
        countries: [...new Set(r.zones.flatMap(z => z.countries))].sort(), zones: r.zones.slice(0, 20).map(z => ({ country: z.country, countries: z.countries, lat: z.lat, lon: z.lon, score: z.score })),
        indicators: r.hits.map(h => ({ label: h.label, weight: h.weight, force: h.force, points: h.points, n: h.n, items: h.items.map(x => Object.assign({ kind: x.kind, source: x.source, label: String(x.label_fr || x.label).slice(0, 200), label_fr: x.label_fr ? String(x.label_fr).slice(0, 200) : null, label_en: x.label_en ? String(x.label_en).slice(0, 200) : null, summary_en: x.summary_en ? String(x.summary_en).slice(0, 260) : null, at: new Date(x.at).toISOString(), origin: x.origin, ref: x.ref || null, url: x.url || null,
          place: x.place || null, country: x.country || null, reach: x.reach || null, severity: x.severity || null, admiralty: x.admiralty || null, outlets: (x.outlets || []).slice(0, 4), summary: x.summary_fr || x.summary ? String(x.summary_fr || x.summary).slice(0, 260) : null,
          lat: x.lat ?? null, lon: x.lon ?? null, precision: x.precision || null, category: x.category || null, word: window.AngorAnticipation.matchedWord(window.AngorAnticipation.indicatorsOf(r.pattern)[h.i] || {}, x) }, x.why ? { why: x.why } : {})) })),
        chain: r.chain ? { code: r.chain.chain, level: r.chain.chain_level, why: r.chain.why, exposition: r.chain.exposition } : null,
        effect: r.pattern.effect || 'demande', impacts: r.impacts.map(i => ({ desk: i.desk.code, uplift: i.uplift, learned: i.learned, from_chain: i.from_chain, peak: i.peak, capacity: i.capacity, gap: i.gap })) };
      act(b, () => A.rest('ops_signals', { method: 'POST', body: { org_id: S.org.id, source: 'Anticipation · ' + r.pattern.code, nature: 'prevision', status: 'watch',
        expected_at: new Date(r.from).toISOString(), family: r.pattern.family || null, dimension: r.pattern.effect === 'capacite' ? 'capacite' : 'demande', desk_id: top ? top.desk.id : null, evidence,
        title: (r.stage === 'now' ? `Situation en cours : ${r.pattern.name}${zname}${top ? ` · ${top.desk.code} ${r.pattern.effect === 'capacite' ? '−' : '+'}${Math.round(top.uplift)} %` : ''}` : r.pattern.effect === 'capacite' ? `Baisse de capacité attendue : ${r.pattern.name}${zname}${top ? ` · ${top.desk.code} −${Math.round(top.uplift)} %` : ''}` : `Pic attendu : ${r.pattern.name}${zname}${top ? ` · ${top.desk.code} +${Math.round(top.uplift)} %` : ''}`).slice(0, 300) } }),
        'Signal d\'anticipation créé (état B, surveillance) : à qualifier dans l\'onglet Signaux, éventuellement en dossier préventif.');
    };
  }

  /* ------------------------------------------------ bilan des anticipations (v0.70) : annoncé → arrivé → impact mesuré → retour */
  const VERDICT = { confirme: ['Impact confirmé', 'ok'], faible: ['Hausse faible', 'weak'], non: ['Pas d\'impact mesuré', 'no'], sans_kpi: ['KPI absents', 'na'] };
  const FACTS = { confirme: 'Événement constaté', non: 'Aucun événement constaté', ailleurs: 'Constaté ailleurs dans le pays', inverifiable: 'Invérifiable (zone peu couverte)', inconnu: 'Non vérifiable automatiquement' };
  const FB = { acted: 'utile, on a agi', known: 'déjà su', irrelevant: 'pas pertinent' };
  const FBI = { none: 'aucun', low: 'faible', medium: 'moyen', high: 'fort' };
  const BL = { loaded: null, sigs: [], fb: [], names: {}, pats: [] };
  const median = xs => { const v = xs.filter(x => x != null && Number.isFinite(+x)).map(Number).sort((a, b) => a - b); if (!v.length) return null; const m = v.length >> 1; return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2; };
  const pctOf = (a, b) => b ? Math.round(a / b * 100) + ' %' : '—';
  const sgn = n => n == null ? '—' : (n > 0 ? '+' : n < 0 ? '−' : '') + fmtN(Math.abs(n));
  const leadTxt = h => h == null ? '—' : `${fmtN(Math.round(Math.abs(h)))} h <span>${h >= 0 ? 'avant' : 'après'}</span>`;   // v0.164 : « avant » traduisible
  async function loadBilan() {
    const o = q(S.org.id), since = q(new Date(Date.now() - 60 * 86400000).toISOString());
    const [sigs, pats] = await Promise.all([
      A.rest(`ops_signals?select=id,source,title,created_at,expected_at,evidence,status&org_id=eq.${o}&nature=eq.prevision&source=like.Anticipation*&created_at=gte.${since}&order=created_at.desc&limit=500`),
      A.rest(`ops_patterns?select=id,code,name,threshold&org_id=eq.${o}`)]);
    BL.pats = pats;   // v0.103 : seuils pour le recalage
    let fb = [];
    try { fb = await A.rest(`ops_signal_feedback?select=signal_id,desk_id,verdict,impact,answered_at&org_id=eq.${o}&sent_at=gte.${since}&limit=2000`); } catch (e) { /* table pas encore créée */ }
    BL.sigs = sigs.filter(s => s.evidence && s.evidence.pattern); BL.fb = fb.filter(f => BL.sigs.some(s => s.id === f.signal_id));   // v0.89 : ni essais ni signaux hors bilan
    BL.names = Object.fromEntries(pats.map(p => [p.code, p.name])); BL.loaded = S.org.id;   // v0.102 : ligne avalée par le commentaire depuis la v0.89
  }
  /* v0.102 (P0 n° 1, reste) : export CSV du bilan pour les plateaux, une ligne par pré-alerte et par plateau
     (hausse annoncée, hausse mesurée, avance, événement constaté, retour du plateau). Filtre : un plateau ou tous. */
  function bilanCsv(desk) {
    const code = id => (S.desks.find(d => d.id === id) || {}).code || 'liste générale';
    const q2 = String.fromCharCode(34);
    const cell = v => { const x = v == null ? '' : String(v); return [q2, ';', '\n'].some(c => x.includes(c)) ? q2 + x.split(q2).join(q2 + q2) + q2 : x; };
    const day = d => d ? String(d).slice(0, 16).replace('T', ' ') : '';
    const num = n => n == null || !Number.isFinite(+n) ? '' : String(Math.round(+n * 10) / 10).replace('.', ',');
    const rows = [['date', 'scenario', 'debut', 'fin', 'plateau', 'hausse_annoncee_pct', 'hausse_mesuree_pct', 'valeur_pic', 'valeur_habituelle',
      'avance_h', 'impact', 'evenement', 'lieux', 'retour_plateau', 'impact_selon_plateau', 'bilan']];
    BL.sigs.forEach(s => {
      const ev = s.evidence, o = ev.outcome || {}, f = o.facts || {}, name = BL.names[ev.pattern] || ev.pattern;
      const announced = Object.fromEntries((ev.impacts || []).map(i => [i.desk, i.uplift]));
      const desks = [...new Set([...Object.keys(announced), ...Object.keys(o.desks || {})])];
      (desks.length ? desks : ['']).filter(k => !desk || k === desk).forEach(k => {
        const d = (o.desks || {})[k] || {}, fbk = BL.fb.find(x => x.signal_id === s.id && code(x.desk_id) === k) || {};
        rows.push([day(s.created_at), name, day(o.from || s.expected_at), day(o.until || ev.until), k, num(announced[k] ?? d.predicted), num(d.observed),
          num(d.value), num(d.ref), num(d.lead_h), d.verdict ? (VERDICT[d.verdict] || [d.verdict])[0] : '', FACTS[f.status] || f.status || (o.verdict ? '' : 'en attente'),
          (f.places || []).join(', '), fbk.verdict ? FB[fbk.verdict] : (fbk.signal_id ? 'sans réponse' : ''), fbk.impact ? FBI[fbk.impact] : '',
          o.verdict ? (VERDICT[o.verdict] || [o.verdict])[0] : 'en attente']);
      });
    });
    const blob = new Blob(['\uFEFF' + rows.map(r => r.map(cell).join(';')).join('\r\n')], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    a.download = `bilan-anticipations-${desk ? desk + '-' : ''}${new Date().toISOString().slice(0, 10)}.csv`; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    return rows.length - 1;
  }

  function recalCard() {
    const rows = window.AngorAnticipation ? window.AngorAnticipation.recalage(BL.sigs, BL.fb, BL.pats) : [];
    if (!rows.length) return '';
    const admin = S.rank >= 5;
    return `<div class="card"><h2>Recalage des seuils</h2>
      <p class="hint">Proposé à partir des bilans mesurés sur les KPI et des retours des plateaux (au moins ${window.AngorAnticipation.RECAL_MIN} bilans mesurés par scénario). Rien n'est changé sans votre accord ; un seuil plus haut = moins de pré-alertes, plus bas = plus tôt.</p>
      <div class="scroll"><table class="t"><thead><tr><th>Scénario</th><th>Bilans mesurés</th><th>Impact confirmé</th><th>Seuil</th><th>Proposition</th><th></th></tr></thead><tbody>
      ${rows.map(r => `<tr><td>${esc(r.name)}</td><td>${r.measured}</td><td>${pctOf(r.confirmed, r.measured)}</td><td>${fmtN(r.threshold)}</td>
        <td>${r.proposed != null ? `<strong>${fmtN(r.threshold)} → ${fmtN(r.proposed)}</strong> <span class="meta">${esc(r.reason)}</span>` : `<span class="meta">${esc(r.reason)}</span>`}</td>
        <td>${r.proposed != null && admin && r.id ? `<button class="btn small" data-recal="${esc(r.id)}" data-thr="${r.proposed}">Appliquer</button>` : ''}</td></tr>`).join('')}</tbody></table></div>
      ${rows.some(r => r.proposed != null) && !admin ? '<p class="meta">Seul l\'administrateur des opérations peut appliquer un nouveau seuil.</p>' : ''}</div>`;
  }

  async function renderBilan() {
    if (BL.loaded !== S.org.id) { $('#body').innerHTML = '<div class="card"><p class="hint">Chargement du bilan…</p></div>'; try { await loadBilan(); } catch (e) { msg(e.message); return; } }
    const code = id => (S.desks.find(d => d.id === id) || {}).code || 'liste générale';
    const fbOf = id => BL.fb.filter(f => f.signal_id === id);
    const done = BL.sigs.filter(s => s.evidence.outcome), wait = BL.sigs.filter(s => !s.evidence.outcome);
    const measured = done.filter(s => s.evidence.outcome.verdict !== 'sans_kpi');
    const facts = done.filter(s => ['confirme', 'ailleurs', 'non'].includes((s.evidence.outcome.facts || {}).status));
    const answered = BL.fb.filter(f => f.verdict);
    const stat = (n, l) => `<div class="stat"><div class="n">${n}</div><div class="meta">${l}</div></div>`;
    const tally = list => {
      const o = list.map(s => s.evidence.outcome), m = o.filter(x => x.verdict !== 'sans_kpi'), f = o.filter(x => ['confirme', 'ailleurs', 'non'].includes((x.facts || {}).status));
      const fbs = list.flatMap(s => fbOf(s.id)).filter(x => x.verdict);
      return `<td>${list.length}</td><td>${pctOf(f.filter(x => x.facts.status === 'confirme').length, f.length)} <span class="meta">(${f.length})</span></td>
        <td>${pctOf(m.filter(x => x.verdict === 'confirme').length, m.length)} <span class="meta">(${m.length})</span></td><td>${leadTxt(median(o.map(x => x.lead_h)))}</td>
        <td>${fbs.length ? Object.keys(FB).map(k => `${fbs.filter(x => x.verdict === k).length} ${FB[k]}`).join(' · ') : '<span class="meta">aucun</span>'}</td>`;
    };
    const byPat = {}; done.forEach(s => (byPat[s.evidence.pattern] = byPat[s.evidence.pattern] || []).push(s));
    const byDesk = {};
    done.forEach(s => Object.entries(s.evidence.outcome.desks || {}).forEach(([k, d]) => { (byDesk[k] = byDesk[k] || []).push({ s, d }); }));
    const deskRow = ([k, xs]) => {
      const m = xs.filter(x => x.d), fbs = BL.fb.filter(f => f.verdict && code(f.desk_id) === k);
      return `<tr><td>${esc(k)}</td><td>${xs.length}</td><td>${pctOf(m.filter(x => x.d.verdict === 'confirme').length, m.length)} <span class="meta">(${m.length} mesurés)</span></td>
        <td>${sgn(median(m.map(x => x.d.predicted)))} %</td><td>${sgn(median(m.map(x => x.d.observed)))} %</td><td>${leadTxt(median(m.filter(x => x.d.verdict !== 'non').map(x => x.d.lead_h)))}</td>
        <td>${fbs.length ? Object.keys(FB).map(f => `${fbs.filter(x => x.verdict === f).length} ${FB[f]}`).join(' · ') : '<span class="meta">aucun</span>'}</td></tr>`;
    };
    const item = s => {
      const ev = s.evidence, o = ev.outcome, capa = (o && o.effect || ev.effect) === 'capacite', name = BL.names[ev.pattern] || ev.pattern;
      const ann = (ev.impacts || []).map(i => `${esc(i.desk)} ${capa ? '−' : '+'}${fmtN(Math.round(i.uplift))} %`).join(', ');
      const fbs = fbOf(s.id);
      const fbHtml = fbs.length ? fbs.map(f => f.verdict ? `${esc(code(f.desk_id))} : <strong>${FB[f.verdict]}</strong>${f.impact ? ` (impact ${FBI[f.impact]})` : ''}` : `${esc(code(f.desk_id))} : sans réponse`).join('<br>') : '<span class="meta">aucun e-mail envoyé</span>';
      if (!o) return `<tr><td class="meta">${hm(s.created_at)}</td><td><strong>${esc(name)}</strong> ${lifeBadge(s)}<div class="meta">${ann}</div></td><td colspan="2" class="meta">En attente : période annoncée ${s.expected_at ? 'à partir du ' + hm(s.expected_at) : ''}${ev.until ? ' jusqu\'au ' + hm(ev.until) : ''} ; bilan des faits 6 h après la fin, impact dès que les chiffres d'appels sont importés.</td><td>${fbHtml}</td><td><span class="vd na">en attente</span></td></tr>`;
      const f = o.facts || {}, [vl, vc] = VERDICT[o.verdict] || [o.verdict, 'na'];
      const proofs = (f.proofs || []).map(p => `<div class="meta">« ${esc(String(p.title || '').slice(0, 120))} » · ${esc(p.source || '')}</div>`).join('');
      const imp = Object.entries(o.desks || {}).map(([k, d]) => d ? `${esc(k)} : <strong>${sgn(d.observed)} %</strong> <span class="meta">(annoncé ${capa ? '−' : '+'}${fmtN(d.predicted)} %, ${d.metric === 'incoming' ? 'pic' : 'creux'} ${fmtN(d.value)} pour ${fmtN(d.ref)} habituellement, ${leadTxt(d.lead_h)})</span>` : `${esc(k)} : <span class="meta">KPI absents</span>`).join('<br>');
      return `<tr><td class="meta">${hm(s.created_at)}</td><td><strong>${esc(name)}</strong> ${(lifeOf(s) || {}).hours != null ? lifeBadge(s) : ''}<div class="meta">du ${hm(o.from)} au ${hm(o.until)} · annoncé ${ann}</div></td>
        <td>${esc(FACTS[f.status] || f.status || '—')}${f.deja && f.status === 'confirme' ? ' <span class="meta">Situation déjà en cours à l\'envoi</span>' : ''}${f.places && f.places.length ? ` <span class="meta">(${f.places.map(esc).join(', ')})</span>` : ''}${proofs}</td><td>${imp || '<span class="meta">aucun plateau</span>'}</td><td>${fbHtml}</td><td><span class="vd ${vc}">${esc(vl)}</span></td></tr>`;
    };
    $('#body').innerHTML = `<div class="card"><h2>Bilan des anticipations, 60 jours</h2>
        <p class="hint">Pour chaque pré-alerte envoyée, le robot vérifie après coup, sans attendre un appel : l'événement annoncé a-t-il eu lieu (incidents constatés par nos sources, pas les vigilances) et quel impact a-t-il eu sur chaque plateau (pic d'appels reçus comparé aux mêmes heures des trois semaines précédentes ; creux de capacité pour une baisse de nos moyens) ? L'impact est « confirmé » quand la hausse mesurée atteint la moitié de la hausse annoncée et au moins 10 %. L'avance compte les heures entre le signal et le pic. Les retours des plateaux (boutons de l'e-mail) complètent la mesure.</p>
        <div class="stats">${stat(BL.sigs.length, 'pré-alertes')}${stat(pctOf(facts.filter(s => s.evidence.outcome.facts.status === 'confirme').length, facts.length), 'événement constaté')}${stat(pctOf(measured.filter(s => s.evidence.outcome.verdict === 'confirme').length, measured.length), 'impact confirmé (KPI)')}${stat(leadTxt(median(done.map(s => s.evidence.outcome.lead_h))), 'avance médiane')}</div>
        <p class="meta" style="margin:8px 0 0">${done.length} bilan(s) écrit(s) · ${wait.length} en attente · retours des plateaux : ${answered.length} réponse(s) sur ${BL.fb.length} e-mail(s) (${pctOf(answered.filter(f => f.verdict === 'acted').length, answered.length)} « utile, on a agi »)</p>
        ${BL.sigs.length ? `<div class="row" style="margin-top:10px;gap:8px;flex-wrap:wrap;align-items:center"><label class="meta" for="bl-desk">Export pour</label>
          <select id="bl-desk"><option value="">tous les plateaux</option>${[...new Set(BL.sigs.flatMap(s => (s.evidence.impacts || []).map(i => i.desk)))].sort().map(k => `<option>${esc(k)}</option>`).join('')}</select>
          <button class="btn" id="bl-csv">Exporter le bilan (CSV)</button><span class="meta" id="bl-csv-st"></span></div>` : ''}
        ${!settings().auto_anticipation ? '<div class="msg info">Le bilan est écrit par le robot de collecte : activez l\'anticipation automatique (Réglages, onglet Organisation & e-mails).</div>' : ''}</div>
      ${recalCard()}
      ${done.length ? `<div class="card"><h2>Par scénario</h2><div class="scroll"><table class="t"><thead><tr><th>Scénario</th><th>Bilans</th><th>Événement constaté</th><th>Impact confirmé</th><th>Avance médiane</th><th>Retours</th></tr></thead><tbody>
        ${Object.entries(byPat).sort((a, b) => b[1].length - a[1].length).map(([k, xs]) => `<tr><td>${esc(BL.names[k] || k)}</td>${tally(xs)}</tr>`).join('')}</tbody></table></div></div>
      <div class="card"><h2>Par plateau</h2><div class="scroll"><table class="t"><thead><tr><th>Plateau</th><th>Annonces</th><th>Impact confirmé</th><th>Hausse annoncée (médiane)</th><th>Hausse mesurée (médiane)</th><th>Avance médiane</th><th>Retours</th></tr></thead><tbody>
        ${Object.entries(byDesk).sort((a, b) => b[1].length - a[1].length).map(deskRow).join('')}</tbody></table></div></div>` : ''}
      <div class="card"><h2>Annoncé → arrivé → impact</h2>${BL.sigs.length ? `<div class="scroll"><table class="t"><thead><tr><th>Signal</th><th>Annoncé</th><th>Arrivé</th><th>Impact mesuré</th><th>Retour des plateaux</th><th>Bilan</th></tr></thead><tbody>${BL.sigs.slice(0, 60).map(item).join('')}</tbody></table></div>` : '<p class="empty">Aucune pré-alerte sur 60 jours.</p>'}</div>`;
    const btn = $('#bl-csv');
    if (btn) btn.onclick = () => { const n = bilanCsv($('#bl-desk').value); $('#bl-csv-st').textContent = `${n} ligne(s) exportée(s)`; };
    document.querySelectorAll('[data-recal]').forEach(b => { b.onclick = async () => {
      b.disabled = true;
      try {
        await A.rest(`ops_patterns?id=eq.${q(b.dataset.recal)}`, { method: 'PATCH', body: { threshold: +b.dataset.thr, updated_at: new Date().toISOString() } });
        const p = BL.pats.find(x => x.id === b.dataset.recal); if (p) p.threshold = +b.dataset.thr;
        msg('Seuil mis à jour : la prochaine évaluation l\'utilise.', 'ok'); renderBilan();
      } catch (e) { b.disabled = false; msg(e.message); }
    }; });
  }

  /* ------------------------------------------------ v0.90 : tableau de bord « KPI alertes » (rendu : docs/kpi-lib.js)
     Lu en direct avec le compte du membre (tout membre, lecteur compris : lien coordination.html#kpi). v0.91 : la même
     vue est partageable hors Angor par un lien de lecture seule secret (Réglages → Organisation & e-mails → partage). */
  const KP = { loaded: null, days: 90, sigs: [], fb: [], names: {}, desk: '', kind: 'prealert', sigsE: [], fbAll: [] };   // v0.128 : desk ; v0.135 : kind
  async function loadAlertKpi() {
    const o = q(S.org.id), since = q(new Date(Date.now() - KP.days * 86400000).toISOString());
    const [sigs, pats] = await Promise.all([
      A.rest(`ops_signals?select=id,source,title,created_at,expected_at,evidence,status,family&org_id=eq.${o}&nature=eq.prevision&source=like.Anticipation*&created_at=gte.${since}&order=created_at.asc&limit=3000`),
      A.rest(`ops_patterns?select=code,name&org_id=eq.${o}`)]);
    let fb = [], evs = [];
    try { fb = await A.rest(`ops_signal_feedback?select=signal_id,desk_id,verdict,impact,comment,relevance,sent_at,answered_at&org_id=eq.${o}&sent_at=gte.${since}&limit=5000`); }   // v0.155 : note 1-10
    catch (e) { try { fb = await A.rest(`ops_signal_feedback?select=signal_id,desk_id,verdict,impact,comment,sent_at,answered_at&org_id=eq.${o}&sent_at=gte.${since}&limit=5000`); } catch (e2) { /* table pas encore créée */ } }
    try {   // v0.135 : alertes événements des plateaux (veille/coordination_events.py), groupées par risque
      evs = await A.rest(`ops_signals?select=id,source,title,created_at,evidence,status,family&org_id=eq.${o}&source=eq.${q('Alerte Angor')}&created_at=gte.${since}&order=created_at.asc&limit=3000`);
    } catch (e) { evs = []; }
    KP.sigs = sigs.filter(s => s.evidence && s.evidence.pattern);
    KP.sigsE = evs.filter(s => s.evidence && s.evidence.category).map(s => Object.assign(s, { evidence: Object.assign({}, s.evidence, { pattern: 'risk:' + s.evidence.category }) }));
    const ids = new Set([...KP.sigs, ...KP.sigsE].map(s => s.id));
    KP.fbAll = fb.filter(f => ids.has(f.signal_id));   // e-mails d'essai (v0.89) exclus
    KP.names = Object.fromEntries(pats.map(p => [p.code, p.name]));
    const R = window.AngorRisks; if (R) Object.keys(R.RISKS).forEach(k => { KP.names['risk:' + k] = R.name(k); });
    KP.loaded = S.org.id + ':' + KP.days;
  }
  async function renderAlertKpi() {
    if (!window.AngorKpi) { $('#body').innerHTML = '<div class="card"><p>Module des KPI absent.</p></div>'; return; }
    if (KP.loaded !== S.org.id + ':' + KP.days) { $('#body').innerHTML = '<div class="card"><p class="hint">Chargement des indicateurs…</p></div>'; try { await loadAlertKpi(); } catch (e) { msg(e.message); return; } }
    try { const k = localStorage.getItem('angor-kpi-desk'); if (k != null && KP.desk === '' && (k === 'general' || S.desks.some(d => d.id === k))) KP.desk = k; } catch (e) { /* */ }
    try { const k = localStorage.getItem('angor-kpi-kind'); if (k === 'events' || k === 'prealert') KP.kind = k; } catch (e) { /* */ }
    const list = KP.kind === 'events' ? KP.sigsE : KP.sigs, lid = new Set(list.map(s => s.id));
    window.AngorKpi.render($('#body'), { sigs: list, fb: KP.fbAll.filter(f => lid.has(f.signal_id)), names: KP.names, desks: S.desks, days: KP.days, auto: !!settings().auto_anticipation, desk: KP.desk, kind: KP.kind,
      onKind: v => { KP.kind = v; try { localStorage.setItem('angor-kpi-kind', v); } catch (e) { /* */ } renderAlertKpi(); },
      onDesk: v => { KP.desk = v; try { localStorage.setItem('angor-kpi-desk', v); } catch (e) { /* */ } renderAlertKpi(); },
      note: 'Visible par tous les membres de l\'organisation, lecteurs compris (lien : coordination.html#kpi).' + (S.rank >= 5 ? ' Pour le montrer hors Angor : Réglages → Organisation & e-mails → lien de partage.' : ''),
      onDays: d => { KP.days = d; renderAlertKpi(); } });
    // v0.125 : import des KPI des plateaux, venu du back-office (écriture réservée aux administrateurs, rang 5)
    if (S.rank >= 5 && window.AngorKpiImport) {
      const box = document.createElement('div'); box.id = 'kpi-import'; $('#body').appendChild(box);
      window.AngorKpiImport.render(box, { A, org: S.org, desks: S.desks.filter(d => d.active !== false), onDone: () => { KP.loaded = null; } });
    }
  }

  /* ------------------------------------------------ registre des signaux */
  // v0.185 : titres enregistrés en français, avec leur version anglaise dans la preuve ; anciens signaux : l'incident lui-même, puis le dictionnaire
  function sigTitle(s) {
    if (window.AngorLang !== 'en') return s.title;
    const ev = s.evidence || {}, id = ev.event_id || s.angor_event, e = id && ((window.VS_DATA || {}).events || []).find(x => String(x.id) === String(id));
    return ev.title_en || (e && e.title_en) || (window.AngorMem && AngorMem(s.title, 'en')) || (window.AngorTr ? AngorTr(s.title) : s.title);
  }
  const placeOf = p => (window.AngorLoc ? AngorLoc(p) : p);
  const factLabel = x => (window.AngorLang === 'en' ? x.label_en : x.label_fr) || (window.AngorMem && AngorMem(x.label)) || x.label;
  // v0.227 : pré-alerte encore active, levée ou de courte durée
  const lifeOf = s => window.AngorAnticipation && window.AngorAnticipation.life ? window.AngorAnticipation.life(s) : null;
  const hrs = h => (h < 1 ? 'moins d\'une heure' : `${Math.round(h)} h`);
  const lifeBadge = s => { const l = lifeOf(s); return l ? `<span class="st ${l.cls}">${esc(l.label)}</span>` : ''; };
  function lifeNote(s) {
    const l = lifeOf(s); if (!l || l.code === 'active') return '';
    if (l.code === 'finie') return `<div class="msg info"><span>La période annoncée est terminée</span> (${hm(l.at)}).</div>`;
    if (l.code === 'reprise') return `<div class="msg warn"><span>Pré-alerte levée puis reprise : les indices sont revenus</span> (${hm(l.at)}).</div>`;
    return `<div class="msg ok"><strong>${l.code === 'courte' ? 'Pré-alerte de courte durée, levée' : 'Pré-alerte levée'}</strong> · ${hm(l.at)} · <span>durée :</span> <span>${hrs(l.hours)}</span>. <span>Les indices ne dépassent plus le seuil dans la zone annoncée. Sans autre information, les mesures prises peuvent être relâchées.</span></div>`;
  }
  function renderSignals() {
    /* v0.232 : « À traiter » ne garde que ce qui peut encore demander une décision : 72 h, ou une pré-alerte dont la période court toujours.
       Le reste passe dans « Anciens », sans rien effacer (231 signaux attendaient le 02/01, dont des routes fermées depuis onze jours). */
    const todo = s => ['new', 'watch'].includes(s.status), live = s => { const l = lifeOf(s); return l && l.code !== 'finie' ? !['levee', 'courte'].includes(l.code) || Date.now() - Date.parse(l.at) < 72 * 36e5 : Date.now() - Date.parse(s.created_at) < 72 * 36e5; };
    const F = { open: ['À traiter', s => todo(s) && live(s)], old: ['Anciens', s => todo(s) && !live(s)], qualified: ['Dossiers', s => s.status === 'qualified'], ignored: ['Écartés', s => s.status === 'ignored'], all: ['Tous (14 j)', () => true] };
    const list = S.signals.filter(F[S.filter][1]);
    $('#body').innerHTML = `<div class="split"><div class="card"><div class="seg" id="flt" style="margin-bottom:10px;flex-wrap:wrap">${Object.entries(F).map(([k, [l, f]]) => `<button data-f="${k}" aria-pressed="${S.filter === k}">${l} (${S.signals.filter(f).length})</button>`).join('')}</div>
      ${list.length ? list.map(s => `<button class="sig" data-s="${esc(s.id)}" aria-current="${S.sel === s.id}"><div class="meta">${hm(s.created_at)} · ${esc(s.source)}${s.desk_id ? ' · ' + esc(deskName(s.desk_id)) : ''}</div>
        <div class="t"><span translate="no">${esc(sigTitle(s))}</span></div><span class="st ${esc(s.status)}">${STATUS[s.status] || esc(s.status)}</span> ${lifeBadge(s)} ${s.nature === 'prevision' ? `<span class="meta">⏱ prévision${s.expected_at ? ' · ' + hm(s.expected_at) : ''}${s.evidence && s.evidence.auto ? ' · robot' : ''}</span>` : ''}${s.place ? ` <span class="meta">${esc(placeOf(s.place))}</span>` : ''}</button>`).join('')
        : `<p class="empty">Aucun signal dans cette liste.${S.filter === 'open' ? ' Les signaux viennent de la veille Angor ou de la saisie manuelle.' : ''}</p>`}</div>
      <div class="card" id="detail">${detail()}</div></div>`;
    $('#flt').onclick = ev => { const b = ev.target.closest('[data-f]'); if (b) { S.filter = b.dataset.f; renderSignals(); } };
    $('#body').querySelector('.split > .card').addEventListener('click', ev => { const b = ev.target.closest('[data-s]'); if (b) { S.sel = b.dataset.s; renderSignals(); if (window.innerWidth <= 860) $('#detail').scrollIntoView({ block: 'start' }); } });
    bindDetail();
  }
  function detail() {
    const s = S.signals.find(x => x.id === S.sel);
    if (!s) return '<h2>Qualification</h2><p class="empty">Choisissez un signal dans la liste pour le qualifier : le surveiller, l\'écarter ou ouvrir un dossier.</p>';
    const c = s.case_id && S.cases.find(x => x.id === s.case_id);
    const head = `<button type="button" class="btn small to-list" data-to-list>← Retour à la liste</button><div class="meta">${hm(s.created_at)} · ${esc(s.source)}${s.angor_event ? ' · événement Angor' : ''}</div><h2 style="margin:4px 0 6px"><span translate="no">${esc(sigTitle(s))}</span></h2>
      <p class="hint">${[s.nature === 'prevision' ? 'prévision' + (s.expected_at ? ', attendue ' + hm(s.expected_at) : '') : 'fait survenu', placeOf(s.place), s.desk_id && 'plateau ' + deskName(s.desk_id), s.dimension && DIMS[s.dimension], s.family].filter(Boolean).map(esc).join(' · ')}</p>
      ${lifeNote(s)}
      ${s.evidence && s.evidence.indicators && s.evidence.pattern ? `<p><a class="btn small" href="prealerte.html?s=${encodeURIComponent(s.id)}">Preuves, sources et carte</a></p>` : ''}
      ${s.evidence && s.evidence.indicators ? `<details><summary class="hint">Indices du scénario (score ${esc(s.evidence.score)}, <span>seuil ${esc(s.evidence.threshold)}</span>)${s.evidence.auto ? ' · créé automatiquement par le robot' : ''}</summary><ul style="margin:4px 0;padding-left:18px">${s.evidence.indicators.map(i => `<li>${esc(i.label)}<div class="meta">${(i.items || []).map(x => esc(x.source + ' · ' + factLabel(x)) + (x.why && x.why.length ? '<br>Pourquoi : ' + x.why.map(esc).join('<br>') : '')).join('<br>')}</div></li>`).join('')}</ul>
        <div class="meta">${(s.evidence.impacts || []).map(i => `${esc(i.desk)} : +${esc(i.uplift)} %${i.gap > 0 ? ', manque ≈ ' + esc(i.gap) + ' appels / 30 min' : ''}`).join(' · ')}</div></details>` : ''}`;
    if (s.status === 'qualified') return head + `<div class="msg info">Rattaché au dossier ${c ? `<strong>${esc(c.ref)}</strong>, état <span class="state ${esc(c.state)}">${esc(c.state)}</span> ${esc(STATES[c.state])}` : '(clos)'}. </div>${c ? `<button class="btn primary" data-open-case="${esc(c.id)}">Suivre le dossier</button>` : ''}`;
    if (S.rank < 3) return head + '<p class="hint">La qualification est réservée aux superviseurs, coordinateurs et administrateurs.</p>';
    const fams = settings().families || [];
    return head + `<div class="row" style="margin:6px 0 4px">${s.status !== 'watch' ? '<button class="btn small" data-to="watch">Surveiller (état B)</button>' : ''}
        ${s.status !== 'ignored' ? '<button class="btn small" data-to="ignored">Écarter</button>' : '<button class="btn small" data-to="new">Remettre à traiter</button>'}</div>
      <h3>Ouvrir un dossier</h3>
      <form id="f-case"><div class="ladder" role="radiogroup" aria-label="État">${['C', 'D', 'E'].map(k => `<label><input type="radio" name="state" value="${k}" ${k === 'C' ? 'checked' : ''} ${k === 'E' && S.rank < 4 ? 'disabled' : ''} hidden><span class="state ${k}">${k}</span>${STATES[k]}</label>`).join('')}</div>
        ${S.rank < 4 ? '<p class="hint">Le passage direct en crise (E) est réservé aux coordinateurs.</p>' : ''}
        <div class="grid2"><label class="f">Dimension<select class="i" id="c-dim" required>${Object.entries(DIMS).map(([k, l]) => `<option value="${k}" ${k === (s.dimension || 'demande') ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select></label>
        <label class="f">Famille<input class="i" id="c-fam" list="fams" maxlength="80" value="${esc(s.family || '')}" placeholder="Ex. Demande · météo"><datalist id="fams">${fams.map(f => `<option value="${esc(f)}">`).join('')}</datalist></label>
        <label class="f">Plateau impacté<select class="i" id="c-desk"><option value="">Plusieurs / à préciser</option>${S.desks.filter(d => d.active).map(d => `<option value="${esc(d.id)}" ${d.id === s.desk_id ? 'selected' : ''}>${esc(d.code)} · ${esc(d.name)}</option>`).join('')}</select></label>
        <label class="f">Responsable (fonction)<input class="i" id="c-owner" maxlength="80" placeholder="Ex. Superviseur du plateau"></label></div>
        <label class="f">Périmètre<input class="i" id="c-per" maxlength="200" value="${esc(s.place || '')}" placeholder="Zone, clients, prestations concernés"></label>
        <button class="btn primary">Ouvrir le dossier</button></form>`;
  }
  function bindDetail() {
    const s = S.signals.find(x => x.id === S.sel); if (!s) return;
    $('#detail [data-to-list]').onclick = () => { const b = $('#body .sig[aria-current="true"]'); (b || $('#body')).scrollIntoView({ block: 'center' }); };
    const oc = $('#detail [data-open-case]'); if (oc) oc.onclick = () => openCase(oc.dataset.openCase);
    $('#detail').querySelectorAll('[data-to]').forEach(b => { b.onclick = () => act(b, () => A.rest(`ops_signals?id=eq.${q(s.id)}`, { method: 'PATCH', body: { status: b.dataset.to } }), 'Signal mis à jour.'); });
    const f = $('#f-case'); if (!f) return;
    f.onsubmit = ev => {
      ev.preventDefault();
      const state = f.querySelector('input[name=state]:checked').value;
      let id;
      act(ev.submitter, async () => {
        id = await A.rpc('ops_open_case', { p_signal: s.id, p_state: state, p_dimension: $('#c-dim').value, p_family: $('#c-fam').value.trim() || null,
          p_desk: $('#c-desk').value || null, p_perimeter: $('#c-per').value.trim(), p_owner_function: $('#c-owner').value.trim() || null });
      }).then(() => { const c = S.cases.find(x => x.id === id); if (c) { openCase(c.id); setTimeout(() => msg(`Dossier ${c.ref} ouvert en état ${c.state}. Décision tracée dans le journal.`, 'ok'), 400); } });
    };
  }

  /* ------------------------------------------------ v0.147 : ajouter un signal (deux modes) */
  function renderAdd() {
    let nAngor = 0; try { nAngor = angorEvents().length; } catch (e) { /* données absentes */ }
    if (!S.addMode) S.addMode = nAngor ? 'angor' : 'manual';
    $('#body').innerHTML = `<div class="add-modes"><div class="seg" role="radiogroup" aria-label="${esc(TABS.add)}">${Object.entries(ADD_MODES).map(([k, l]) =>
        `<button type="button" role="radio" data-mode="${k}" aria-pressed="${S.addMode === k}" aria-checked="${S.addMode === k}">${esc(l)}${k === 'angor' && nAngor ? `<span class="badge">${nAngor}</span>` : ''}</button>`).join('')}</div></div><div id="addb"></div>`;
    $('#body').querySelector('.add-modes').onclick = ev => { const b = ev.target.closest('[data-mode]'); if (!b || b.dataset.mode === S.addMode) return;
      S.addMode = b.dataset.mode; history.replaceState(null, '', '#' + S.addMode); render(); };
    const box = $('#addb');
    (S.addMode === 'manual' ? renderManual : renderAngor)(box);
  }

  /* ------------------------------------------------ veille Angor */
  function renderAngor(box) {
    box = box || $('#body');
    const V = window.AngorVault, st = settings(), evs = angorEvents();
    const limited = V && V.mode === 'guest';
    box.innerHTML = `<div class="card"><h2>Événements Angor à transformer en signaux</h2>
      <p class="hint">Pays suivis : ${esc(((w, n) => n > 10 ? w.slice(0, 10).join(', ') + ` +${n - 10}` : w.join(', '))(st.watch_countries || ['FR'], (st.watch_countries || ['FR']).length))} · gravité ${st.watch_min_severity || 2} et plus · 72 dernières heures. Réglages dans le back-office (onglet Organisation & e-mails). Un événement déjà importé n'est plus proposé.</p>
      ${limited ? '<div class="msg warn">Données détaillées indisponibles (compte non validé ou données pas encore publiées) : liste réduite aux événements publics.</div>' : ''}
      ${S.rank < 3 ? '<div class="msg info">La création de signaux est réservée aux superviseurs, coordinateurs et administrateurs.</div>' : ''}
      ${evs.length ? evs.map(e => `<div class="ev"><div><div class="meta">${hm(e.date)} · ${esc(catLabel(e.category))} · <span class="sev s${+e.severity || 0}">gravité ${+e.severity || '?'}</span>${e.source ? ' · ' + esc(e.source) : ''}</div>
        <div style="font-weight:600" translate="no">${esc(window.AngorTitle ? AngorTitle(e) : e.title_fr || e.title)}</div><div class="meta">${esc([window.AngorLoc ? AngorLoc(e.place) : e.place, e.country].filter(Boolean).join(', '))}</div></div>
        ${S.rank >= 3 ? `<div class="row"><select class="i" data-desk-for="${esc(e.id)}" aria-label="Plateau" style="min-height:34px;width:auto"><option value="">Plateau ?</option>${S.desks.filter(d => d.active).map(d => `<option value="${esc(d.id)}">${esc(d.code)}</option>`).join('')}</select><button class="btn small ok" data-take="${esc(e.id)}">Créer un signal</button></div>` : ''}</div>`).join('')
        : '<p class="empty">Aucun nouvel événement correspondant aux réglages.</p>'}</div>`;
    box.onclick = ev => {
      const b = ev.target.closest('[data-take]'); if (!b) return;
      const e = angorEvents().find(x => String(x.id) === b.dataset.take); if (!e) return;
      const desk = $(`[data-desk-for="${CSS.escape(b.dataset.take)}"]`).value || null;
      const isPrev = window.AngorAnticipation && (window.AngorAnticipation.WARNING_SOURCES.includes(e.source) || (e.tags || []).includes('warning'));
      act(b, () => A.rest('ops_signals', { method: 'POST', body: { org_id: S.org.id, source: 'Angor · ' + (catLabel(e.category) || 'veille'), angor_event: String(e.id),
        nature: isPrev ? 'prevision' : 'fait', expected_at: isPrev ? new Date(e.date).toISOString() : null,
        title: String(e.title_fr || e.title).slice(0, 300), evidence: { title_en: String(e.title_en || '').slice(0, 300) || null }, place: [e.place, e.country].filter(Boolean).join(', ') || null, lat: e.lat ?? null, lon: e.lon ?? null, desk_id: desk, status: 'new' } })
        .catch(err => { throw /ops_signals_angor|duplicate/i.test(err.raw || err.message) ? new Error('Cet événement vient d\'être transformé en signal par un autre membre.') : err; }),
        'Signal créé : à qualifier dans l\'onglet Signaux.');
    };
  }

  /* ------------------------------------------------ saisie manuelle */
  function renderManual(box) {
    box = box || $('#body');
    if (S.rank < 3) { box.innerHTML = '<div class="card"><p>La saisie de signaux est réservée aux superviseurs, coordinateurs et administrateurs.</p></div>'; return; }
    const fams = settings().families || [];
    box.innerHTML = `<div class="card"><h2>Nouveau signal</h2>
      <p class="hint">Un fait opérationnel, pas une personne : pas de nom ni de coordonnées de bénéficiaire.</p>
      <form id="f-sig"><div class="seg" id="s-nature" role="radiogroup" aria-label="Nature" style="margin-bottom:6px"><button type="button" data-n="fait" aria-pressed="true">Fait survenu</button><button type="button" data-n="prevision" aria-pressed="false">Prévision : pourrait arriver</button></div>
      <label class="f" id="s-when" hidden>Début attendu<input class="i" id="s-exp" type="datetime-local"></label>
      <label class="f">Ce qui se passe<input class="i" id="s-title" required minlength="3" maxlength="300" placeholder="Ex. Hausse des appels « dégât des eaux » sur la Gironde depuis 7 h"></label>
      <div class="grid2"><label class="f">Source<select class="i" id="s-src">${SOURCES.map(x => `<option>${esc(x)}</option>`).join('')}</select></label>
      <label class="f">Lieu ou zone<input class="i" id="s-place" maxlength="120" placeholder="Ex. Bordeaux, Gironde"></label>
      <label class="f">Plateau<select class="i" id="s-desk"><option value="">À préciser</option>${S.desks.filter(d => d.active).map(d => `<option value="${esc(d.id)}">${esc(d.code)} · ${esc(d.name)}</option>`).join('')}</select></label>
      <label class="f">Dimension<select class="i" id="s-dim"><option value="">À préciser</option>${Object.entries(DIMS).map(([k, l]) => `<option value="${k}">${esc(l)}</option>`).join('')}</select></label></div>
      <label class="f">Famille<input class="i" id="s-fam" list="fams2" maxlength="80"><datalist id="fams2">${fams.map(f => `<option value="${esc(f)}">`).join('')}</datalist></label>
      <div class="row"><button class="btn primary">Enregistrer le signal</button><label class="desks"><input type="checkbox" id="s-watch"> déjà en surveillance (état B)</label></div></form></div>`;
    $('#s-nature').onclick = ev => { const b = ev.target.closest('[data-n]'); if (!b) return; $('#s-nature').querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', String(x === b))); $('#s-when').hidden = b.dataset.n !== 'prevision'; };
    $('#f-sig').onsubmit = ev => {
      ev.preventDefault();
      act(ev.submitter, async () => {
        const [row] = await A.rest('ops_signals', { method: 'POST', body: { org_id: S.org.id, source: $('#s-src').value, title: $('#s-title').value.trim(), place: $('#s-place').value.trim() || null,
          desk_id: $('#s-desk').value || null, dimension: $('#s-dim').value || null, family: $('#s-fam').value.trim() || null, status: $('#s-watch').checked ? 'watch' : 'new',
          nature: $('#s-nature [aria-pressed="true"]').dataset.n, expected_at: $('#s-nature [aria-pressed="true"]').dataset.n === 'prevision' && $('#s-exp').value ? new Date($('#s-exp').value).toISOString() : null } });
        S.sel = row && row.id; S.tab = 'signals'; S.filter = 'open';
      }, 'Signal enregistré.');
    };
  }

  /* ------------------------------------------------ dossiers ouverts */
  function renderCases() {
    $('#body').innerHTML = `<div class="card"><h2>Dossiers ouverts</h2>
      ${S.cases.length ? `<div class="scroll"><table class="t"><thead><tr><th>État</th><th>Dossier</th><th>Plateau</th><th>Responsable</th><th>Ouvert</th></tr></thead><tbody>
      ${S.cases.map(c => `<tr data-case="${esc(c.id)}" style="cursor:pointer"><td><span class="state ${esc(c.state)}">${esc(c.state)}</span> ${esc(STATES[c.state])}</td><td><a href="#case-${esc(c.id)}" data-case="${esc(c.id)}"><strong>${esc(c.ref)}</strong></a><br><span translate="no">${esc(c.title)}</span><div class="meta">${esc([c.dimension && DIMS[c.dimension], c.family, c.perimeter].filter(Boolean).join(' · '))}</div></td>
        <td>${esc((c.desk_ids || []).map(deskName).join(', ') || 'plusieurs')}</td><td>${esc(c.owner_function || '—')}</td><td class="meta">${hm(c.opened_at)}</td></tr>`).join('')}</tbody></table></div>
      <p class="hint" style="margin-top:8px">Cliquez sur un dossier pour le suivre : état, étapes, leviers, fil de coordination, journal. KPI du plateau et SitRep : lots 4 et 5.</p>` : '<p class="empty">Aucun dossier ouvert.</p>'}</div>`;
    $('#body').onclick = ev => { const r = ev.target.closest('[data-case]'); if (r) { ev.preventDefault(); openCase(r.dataset.case); } };
  }

  /* ------------------------------------------------ dossier (lot 3) : état, workflow, leviers, RACI, fil, journal */
  const STEPS = [['Détecter et qualifier', ['Collecter les signaux', 'Vérifier les faits', 'Définir le périmètre']],
    ['Répondre', ['Créer une référence', 'Évaluer les options', 'Tracer la décision']],
    ['Communiquer', ['Adapter les messages', 'Identifier les destinataires', 'Tracer les échanges']],
    ['Suivre', ['Mesurer l\'impact', 'Réviser la gravité', 'Suivre les actions']],
    ['Clore et améliorer', ['Valider la résolution', 'Archiver les décisions', 'Capitaliser les enseignements']]];
  const LEV = { proposed: 'proposé', active: 'activé', released: 'levé' };
  const C = { id: null, c: null, events: [], levers: [], catalog: [], raci: [], msgs: [], side: 'feed', ws: null, live: false, poll: null, kpi: [], kpiDesk: null, chart: null };
  const hhmm = d => new Date(d).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });

  async function loadCase() {
    const id = q(C.id), o = q(S.org.id);
    let rows;
    [rows, C.events, C.levers, C.catalog, C.raci, C.msgs] = await Promise.all([
      A.rest(`ops_cases?select=*&id=eq.${id}`),
      A.rest(`ops_case_events?select=*&case_id=eq.${id}&order=at.desc&limit=300`),
      A.rest(`ops_case_levers?select=*&case_id=eq.${id}`),
      A.rest(`ops_lever_catalog?select=*&org_id=eq.${o}&order=min_state,code`),
      A.rest(`ops_raci?select=*&org_id=eq.${o}`),
      A.rest(`ops_messages?select=*&case_id=eq.${id}&order=at.desc&limit=300`)]);
    C.c = rows[0] || null; C.msgs.reverse();
    if (C.c) await loadKpi();
  }
  /* KPI du plateau (lot 4) : dernière demi-heure face aux seuils, courbe reçus / traités face à la capacité normale et à
     la capacité attendue avec les leviers activés. Données : ops_kpi_points (import CSV, puis connecteur). */
  function caseDesks() { const ids = (C.c.desk_ids || []).length ? C.c.desk_ids : S.desks.filter(d => d.active).map(d => d.id); return S.desks.filter(d => ids.includes(d.id)); }
  async function loadKpi() {
    const ds = caseDesks(); if (!ds.length) { C.kpi = []; return; }
    const since = new Date(new Date(C.c.opened_at).getTime() - 6 * 3600000).toISOString();
    C.kpi = await A.rest(`ops_kpi_points?select=*&desk_id=in.(${ds.map(d => q(d.id)).join(',')})&at=gte.${q(since)}&order=at.asc&limit=2000`);
    if (!ds.some(d => d.id === C.kpiDesk)) C.kpiDesk = ds[0].id;
  }
  function breaches(p, t) {
    const out = [];
    if (p.answer_rate != null && t.answer_rate_min != null && +p.answer_rate < +t.answer_rate_min) out.push(`taux de réponse ${fmtN(p.answer_rate)} % (seuil ${t.answer_rate_min} %)`);
    if (p.avg_wait_s != null && t.avg_wait_max_s != null && +p.avg_wait_s > +t.avg_wait_max_s) out.push(`attente moyenne ${p.avg_wait_s} s (seuil ${t.avg_wait_max_s} s)`);
    if (p.abandon_rate != null && t.abandon_max != null && +p.abandon_rate > +t.abandon_max) out.push(`abandon ${fmtN(p.abandon_rate)} % (seuil ${t.abandon_max} %)`);
    return out;
  }
  const fmtN = n => n == null ? '—' : Number(n).toLocaleString('fr-FR', { maximumFractionDigits: 1 });
  function vizColors() {
    const dark = document.documentElement.dataset.theme === 'dark' || (!document.documentElement.dataset.theme && matchMedia('(prefers-color-scheme: dark)').matches);
    const cs = getComputedStyle(document.body);
    return { a: dark ? '#8FBFC0' : '#2F5D62', b: dark ? '#E0613F' : '#C8452C',   // v0.151 : séries aux couleurs de la charte
      ref: cs.getPropertyValue('--muted').trim() || '#7A8694',
      text: cs.getPropertyValue('--ink-2').trim() || '#3A4A5B', grid: cs.getPropertyValue('--line').trim() || '#E2E8F0', surface: cs.getPropertyValue('--surface').trim() || '#fff' };
  }
  function paintKpi() {
    const box = $('#c-kpi'); if (!box || box.contains(document.activeElement)) return;
    if (C.chart) { C.chart.destroy(); C.chart = null; }
    const ds = caseDesks(), d = ds.find(x => x.id === C.kpiDesk);
    if (!d) { box.innerHTML = '<h2>Performance du plateau</h2><p class="empty">Aucun plateau rattaché à ce dossier.</p>'; return; }
    const pts = C.kpi.filter(p => p.desk_id === d.id), last = pts[pts.length - 1], t = d.thresholds || {};
    const gain = C.levers.filter(l => l.status === 'active').reduce((a, l) => a + (+((C.catalog.find(x => x.id === l.lever_id) || {}).capacity_gain) || 0), 0);
    const cap = d.base_capacity != null ? +d.base_capacity : null;
    const pick = ds.length > 1 ? `<div class="seg" id="kpi-desk" style="margin-bottom:8px">${ds.map(x => `<button data-d="${esc(x.id)}" aria-pressed="${x.id === d.id}">${esc(x.code)}</button>`).join('')}</div>` : '';
    if (!last) { box.innerHTML = `<h2>Performance du plateau · ${esc(d.name)}</h2>${pick}<p class="empty">Aucun indicateur reçu depuis 6 h avant l'ouverture du dossier. Import CSV : onglet Rapports & Analytics (administrateurs).</p>`; bindKpi(); return; }
    const br = breaches(last, t), prev = pts[pts.length - 2], br2 = prev ? breaches(prev, t) : [];
    const short = cap != null && last.incoming != null ? +last.incoming - (cap + gain) : null;
    const tile = (n, l, bad) => `<div class="stat"${bad ? ' style="border-color:var(--bad)"' : ''}><div class="n"${bad ? ' style="color:var(--bad)"' : ''}>${n}</div><div class="l">${bad ? '⚠ ' : ''}${l}</div></div>`;
    const age = Math.round((Date.now() - new Date(last.at).getTime()) / 60000);
    box.innerHTML = `<div class="orgbar"><h2 style="margin:0">Performance du plateau · ${esc(d.name)}</h2><span class="meta">tranche de ${hhmm(last.at)}${age > 45 ? ` · <span style="color:var(--bad)">dernier point il y a ${age} min</span>` : ''}</span></div>${pick}
      <div class="stats" style="margin:10px 0">${tile(fmtN(last.answer_rate) + ' %', 'taux de réponse · min. ' + esc(t.answer_rate_min ?? '—') + ' %', br.some(x => x.startsWith('taux')))}
        ${tile(fmtN(last.avg_wait_s) + ' s', 'attente moyenne · max. ' + esc(t.avg_wait_max_s ?? '—') + ' s', br.some(x => x.startsWith('attente')))}
        ${tile(fmtN(last.abandon_rate) + ' %', 'abandon · max. ' + esc(t.abandon_max ?? '—') + ' %', br.some(x => x.startsWith('abandon')))}
        ${tile(fmtN(last.incoming) + ' / ' + fmtN(last.handled), 'reçus / traités (30 min)' + (last.backlog != null ? ' · file ' + fmtN(last.backlog) : ''), false)}</div>
      ${br.length ? `<div class="msg ${br2.length ? 'err' : 'warn'}">Seuil dépassé : ${esc(br.join(' ; '))}.${br2.length && C.c.state < 'D' && !C.c.closed_at ? ' Deux demi-heures de suite : envisager le passage en D.' : ''}</div>` : ''}
      ${short != null ? `<p class="hint">${short > 0 ? `Il manque environ <strong>${short} appels / 30 min</strong> de capacité, leviers activés compris (capacité normale ${cap}${gain ? ` + ${gain} des leviers` : ''}).` : `Capacité suffisante pour la dernière demi-heure (${cap}${gain ? ` + ${gain} des leviers` : ''} pour ${fmtN(last.incoming)} reçus).`}</p>` : ''}
      <div style="position:relative;height:220px"><canvas id="kpi-chart" role="img" aria-label="Appels reçus et traités par demi-heure, face à la capacité"></canvas></div>
      <details style="margin-top:8px"><summary class="hint">Voir les chiffres</summary><div class="scroll"><table class="t"><thead><tr><th>Tranche</th><th>Reçus</th><th>Traités</th><th>Réponse %</th><th>Attente s</th><th>Abandon %</th><th>File</th></tr></thead><tbody>
        ${pts.slice().reverse().slice(0, 48).map(p => `<tr><td>${hm(p.at)}</td><td>${fmtN(p.incoming)}</td><td>${fmtN(p.handled)}</td><td>${fmtN(p.answer_rate)}</td><td>${fmtN(p.avg_wait_s)}</td><td>${fmtN(p.abandon_rate)}</td><td>${fmtN(p.backlog)}</td></tr>`).join('')}</tbody></table></div></details>`;
    bindKpi();
    if (!window.Chart) { window.AngorLib('vendor/chartjs/chart.umd.min.js').then(() => { if (window.Chart && $('#kpi-chart')) paintKpi(); }, () => {}); return; }   // v0.175 : à la demande
    const col = vizColors(), labels = pts.map(p => hhmm(p.at)), line = (label, data, c, extra) => Object.assign({ label, data, borderColor: c, backgroundColor: c, borderWidth: 2, pointRadius: 0, pointHoverRadius: 5, tension: 0.25, spanGaps: true }, extra || {});
    const sets = [line('Reçus', pts.map(p => p.incoming), col.a), line('Traités', pts.map(p => p.handled), col.b)];
    if (cap != null) sets.push(line('Capacité normale', pts.map(() => cap), col.ref, { borderDash: [6, 4], borderWidth: 1.5, pointHoverRadius: 0 }));
    if (cap != null && gain) sets.push(line('Capacité avec leviers', pts.map(() => cap + gain), col.ref, { borderDash: [2, 3], borderWidth: 1.5, pointHoverRadius: 0 }));
    C.chart = new window.Chart($('#kpi-chart'), { type: 'line', data: { labels, datasets: sets },
      options: { responsive: true, maintainAspectRatio: false, animation: false, interaction: { mode: 'index', intersect: false },
        plugins: { legend: { position: 'bottom', labels: { color: col.text, boxWidth: 14, boxHeight: 2, usePointStyle: false } },
          tooltip: { callbacks: { label: c => `${c.dataset.label} : ${fmtN(c.parsed.y)}` } } },
        scales: { x: { ticks: { color: col.text, maxTicksLimit: 8, autoSkip: true }, grid: { display: false } },
          y: { beginAtZero: true, title: { display: true, text: 'appels / 30 min', color: col.text }, ticks: { color: col.text }, grid: { color: col.grid } } } } });
  }
  function bindKpi() { const s = $('#kpi-desk'); if (s) s.onclick = ev => { const b = ev.target.closest('[data-d]'); if (b) { C.kpiDesk = b.dataset.d; paintKpi(); } }; }


  function openCase(id) {
    C.id = id; C.side = 'feed'; history.replaceState(null, '', '#case-' + id);
    loadCase().then(() => { renderCase(); live(); }).catch(e => msg(e.message));
  }
  function closeCaseView() { if (C.chart) { C.chart.destroy(); C.chart = null; } C.id = null; C.c = null; stopLive(); history.replaceState(null, '', '#' + S.tab); loadOrg().then(render); }

  // un bloc n'est pas redessiné pendant qu'on y écrit (motif, message, résumé de clôture)
  function paint(sel, html) { const el = $(sel); if (el && !el.contains(document.activeElement)) el.innerHTML = html; }

  function renderCase() {
    if (!C.c) { main.innerHTML = '<div class="card"><p>Dossier introuvable.</p><button class="btn" id="back">← Retour</button></div>'; $('#back').onclick = closeCaseView; return; }
    main.innerHTML = `<div class="row"><button class="btn small" id="back">← ${esc(S.org.name)}</button><span class="meta" id="live"></span><span style="flex:1"></span><button class="btn small primary" id="sitrep">SitRep</button></div>
      <div id="m"></div><div class="card" id="c-head"></div>
      <div class="split" style="grid-template-columns:minmax(0,3fr) minmax(0,2fr)"><div style="display:grid;gap:14px;min-width:0"><div class="card" id="c-kpi"></div><div class="card" id="c-steps"></div><div class="card" id="c-levers"></div><div class="card" id="c-raci"></div></div>
      <div class="card" style="position:sticky;top:8px;min-width:0"><div class="tabs" id="c-side"></div><div id="c-feed"></div>
        ${S.rank >= 2 && !C.c.closed_at ? '<form id="f-msg" class="row" style="margin-top:8px;flex-wrap:nowrap"><input class="i" id="msg-in" maxlength="2000" autocomplete="off" placeholder="Message à l\'équipe…" aria-label="Message"><button class="btn primary">Envoyer</button></form>' : ''}</div></div>`;
    $('#back').onclick = closeCaseView;
    $('#sitrep').onclick = openSitrep;
    if ($('#f-msg')) $('#f-msg').onsubmit = async ev => {
      ev.preventDefault(); const inp = $('#msg-in'), body = inp.value.trim(); if (!body) return;
      inp.disabled = true;
      try { await A.rest('ops_messages', { method: 'POST', body: { case_id: C.id, body }, headers: { Prefer: 'return=minimal' } }); inp.value = ''; await refreshCase(); }
      catch (e) { msg(e.message); } finally { inp.disabled = false; inp.focus(); }
    };
    paintCase(true);
  }
  function paintCase(all) {
    const c = C.c, open = !c.closed_at, can = S.rank >= 3 && open;
    const st = Object.keys(STATES).filter(k => k !== c.state && (S.rank >= 4 || (k !== 'E' && c.state !== 'E')))
      .sort((a, b) => (a < c.state) - (b < c.state) || (a < c.state ? b.localeCompare(a) : a.localeCompare(b)));   // escalade suivante d'abord
    const gain = C.levers.filter(l => l.status === 'active').reduce((a, l) => a + (+((C.catalog.find(x => x.id === l.lever_id) || {}).capacity_gain) || 0), 0);
    paint('#c-head', `<div class="orgbar"><div><span class="state ${esc(c.state)}">${esc(c.state)}</span> <strong>${esc(STATES[c.state])}</strong> <span class="meta">· ${esc(c.ref)} · ouvert le ${hm(c.opened_at)}${c.closed_at ? ' · clos le ' + hm(c.closed_at) : ''}</span>
        <h1 style="margin:6px 0 4px"><span translate="no">${esc(c.title)}</span></h1><p class="hint" style="margin:0">${esc([(c.desk_ids || []).map(deskName).join(', ') || 'plusieurs plateaux', c.dimension && DIMS[c.dimension], c.family, c.perimeter, c.owner_function && (window.AngorTr || (x => x))('responsable :') + ' ' + c.owner_function].filter(Boolean).join(' · '))}</p></div>
        ${gain ? `<div class="stat"><div class="n">+${gain}</div><div class="l">appels / 30 min attendus<br>des leviers activés</div></div>` : ''}</div>
      ${can && st.length ? `<form id="f-state" class="row" style="margin-top:10px;align-items:end"><label class="f" style="margin:0">Changer l'état<select class="i" id="s-to">${st.map(k => `<option value="${k}">${k} · ${STATES[k]}</option>`).join('')}</select></label>
        <label class="f" style="margin:0;flex:1 1 260px">Motif (obligatoire, tracé)<input class="i" id="s-why" required minlength="5" maxlength="300" placeholder="Ex. débordement attendu sur le plateau Auto"></label><button class="btn primary">Valider</button></form>` : ''}
      ${S.rank >= 4 && open ? `<details style="margin-top:10px"><summary class="hint">Clore le dossier</summary><form id="f-close"><label class="f">Résumé de clôture (au moins 10 caractères : situation finale, leviers levés, enseignements)<textarea class="i" id="close-sum" required minlength="10" maxlength="2000"></textarea></label><button class="btn bad">Clore le dossier</button></form></details>` : ''}`);
    const done = (i, j) => !!((c.steps || {})[String(i + 1)] || [])[j];
    paint('#c-steps', `<h2>Cycle de traitement</h2><div style="display:grid;gap:10px">${STEPS.map(([n, acts], i) => `<div><strong>${i + 1}. ${esc(n)}</strong> ${acts.every((_, j) => done(i, j)) ? '<span class="pill approved">fait</span>' : ''}
      <div class="desks" style="margin-top:4px">${acts.map((a, j) => `<label><input type="checkbox" data-step="${i + 1}" data-item="${j}" ${done(i, j) ? 'checked' : ''} ${can ? '' : 'disabled'}>${esc(a)}</label>`).join('')}</div></div>`).join('')}</div>`);
    paint('#c-levers', `<h2>Leviers</h2>${C.catalog.length ? C.catalog.map(l => { const cl = C.levers.find(x => x.lever_id === l.id), s = cl ? cl.status : null, early = c.state < l.min_state;
      return `<div class="ev"><div><div style="font-weight:600">${esc(l.name)}</div><div class="meta">${l.capacity_gain != null ? `+${esc(l.capacity_gain)} appels / 30 min · ` : ''}${esc((cl && cl.owner_function) || l.owner_function || '')}${early ? ` · prévu à partir de l'état ${esc(l.min_state)}` : ''}</div></div>
        <div class="row">${s ? `<span class="st ${s === 'active' ? 'qualified' : s === 'proposed' ? 'watch' : 'ignored'}">${LEV[s]}</span>` : ''}
        ${can ? (s === 'active' ? `<button class="btn small" data-lev="${esc(l.id)}" data-to="released">Lever</button>` : `${s !== 'proposed' ? `<button class="btn small" data-lev="${esc(l.id)}" data-to="proposed">Proposer</button>` : ''}<button class="btn small ${s === 'proposed' ? 'ok' : ''}" data-lev="${esc(l.id)}" data-to="active">Activer</button>`) : ''}</div></div>`; }).join('')
      : '<p class="empty">Aucun levier au catalogue (Réglages → Scénarios & plan de réponse).</p>'}`);
    const r = s => C.raci.find(x => x.state === c.state && x.step === s);
    paint('#c-raci', `<h2>Qui fait quoi · état ${esc(c.state)}</h2>${C.raci.some(x => x.state === c.state) ? `<div class="scroll"><table class="t"><thead><tr><th>Étape</th><th>R · exécute</th><th>A · valide</th><th>C · consulté</th><th>I · informé</th></tr></thead><tbody>
      ${STEPS.map(([n], i) => { const x = r(i + 1) || {}; return `<tr><td><strong>${i + 1}. ${esc(n)}</strong></td>${['r', 'a', 'c', 'i'].map(k => `<td>${esc(x[k] || '—')}</td>`).join('')}</tr>`; }).join('')}</tbody></table></div>`
      : `<p class="empty">${c.state < 'C' ? 'En surveillance, le superviseur du plateau suit seul le signal.' : 'RACI de cet état non saisie (back-office → RACI).'}</p>`}`);
    paint('#c-side', `<button data-side="feed" aria-selected="${C.side === 'feed'}">Fil (${C.msgs.length})</button><button data-side="log" aria-selected="${C.side === 'log'}">Journal (${C.events.length})</button>`);
    paintSide();
    paintKpi();
    bindCase(all);
  }
  function paintSide() {
    const notice = settings().chat_notice || 'Pas de données personnelles de bénéficiaires dans le fil : seulement des faits opérationnels.';
    const box = $('#c-feed'); if (!box) return;
    box.innerHTML = C.side === 'feed'
      ? `<p class="meta" style="margin:8px 0">${esc(notice)}</p><div id="feed" style="max-height:60vh;overflow:auto;display:grid;gap:8px">${C.msgs.length ? C.msgs.map(m => m.system
          ? `<div class="meta" style="border-left:3px solid var(--line);padding-left:8px">${hhmm(m.at)} · <span translate="no">${esc(m.body)}</span></div>`
          : `<div style="background:var(--bg);border-radius:10px;padding:8px 10px${m.author === S.me.id ? ';margin-left:24px' : ';margin-right:24px'}"><div class="meta">${esc(m.author_label || '—')} · ${hhmm(m.at)}</div><div style="white-space:pre-wrap;overflow-wrap:anywhere"><span translate="no">${esc(m.body)}</span></div></div>`).join('')
          : '<p class="empty">Aucun message.</p>'}</div>`
      : `<div style="max-height:66vh;overflow:auto">${C.events.map(e => `<div class="ev" style="grid-template-columns:auto minmax(0,1fr)"><span class="meta">${hm(e.at)}</span><span style="font-size:14px">${esc(e.text)}</span></div>`).join('') || '<p class="empty">Journal vide.</p>'}</div>`;
    const f = $('#feed'); if (f) f.scrollTop = f.scrollHeight;
  }
  function bindCase() {
    const id = C.id;
    $('#c-side').onclick = ev => { const b = ev.target.closest('[data-side]'); if (b) { C.side = b.dataset.side; paintCase(); } };
    const fs = $('#f-state'); if (fs && !fs.onsubmit) fs.onsubmit = ev => { ev.preventDefault(); caseAct(ev.submitter, () => A.rpc('ops_set_state', { p_case: id, p_state: $('#s-to').value, p_reason: $('#s-why').value.trim() }), 'État changé, décision tracée.', () => { $('#s-why').value = ''; }); };
    const fc = $('#f-close'); if (fc && !fc.onsubmit) fc.onsubmit = ev => {
      ev.preventDefault(); const b = ev.submitter;
      if (b.dataset.confirm !== '1') { b.dataset.confirm = '1'; b.textContent = 'Confirmer la clôture (définitive)'; return; }
      caseAct(b, () => A.rpc('ops_close_case', { p_case: id, p_summary: $('#close-sum').value.trim() }), 'Dossier clos.', () => { $('#close-sum').value = ''; });
    };
    $('#c-steps').onchange = ev => { const x = ev.target.closest('[data-step]'); if (x) caseAct(x, () => A.rpc('ops_set_step', { p_case: id, p_step: +x.dataset.step, p_item: +x.dataset.item, p_done: x.checked })); };
    $('#c-levers').onclick = ev => { const b = ev.target.closest('[data-lev]'); if (b) caseAct(b, () => A.rpc('ops_set_lever', { p_case: id, p_lever: b.dataset.lev, p_status: b.dataset.to, p_owner_function: null }), 'Levier mis à jour.'); };
  }
  async function caseAct(el, fn, ok, after) {
    if (el) el.disabled = true;
    try { await fn(); if (after) after(); if (document.activeElement && document.activeElement !== document.body) document.activeElement.blur(); await refreshCase(); if (ok) msg(ok, 'ok'); }
    catch (e) { msg(e.message); await refreshCase().catch(() => {}); }
    finally { if (el) el.disabled = false; }
  }
  async function refreshCase() {
    if (!C.id) return;
    const chat = !!$('#f-msg'); await loadCase();
    if (C.c) { if (chat && C.c.closed_at) { renderCase(); showLive(); } else paintCase(); }   // dossier clos (ici ou ailleurs) : plus de saisie
  }

  /* SitRep (lot 5) : point de situation composé à partir du dossier (état, décisions, leviers, étapes, KPI, indices
     d'anticipation), à copier (e-mail, Teams), imprimer en PDF, télécharger ou publier dans le fil. Aucune donnée
     personnelle : fonctions, plateaux et chiffres agrégés seulement. */
  function sitrepData() {
    const c = C.c, now = new Date(), me = ((S.funcs || {})[S.org.id] || S.me.full_name || '');   // fonction, jamais l'e-mail
    const stateEv = C.events.filter(e => e.kind === 'state').slice().reverse();
    const since = stateEv.length ? stateEv[stateEv.length - 1].at : c.opened_at;
    const lev = st => C.levers.filter(l => l.status === st).map(l => { const x = C.catalog.find(k => k.id === l.lever_id) || {}; return { name: x.name || '?', owner: l.owner_function || x.owner_function || '', gain: x.capacity_gain }; });
    const done = (i, j) => !!((c.steps || {})[String(i + 1)] || [])[j];
    const kpi = caseDesks().map(d => {
      const pts = C.kpi.filter(p => p.desk_id === d.id), last = pts[pts.length - 1];
      if (!last) return { d, none: true };
      const during = pts.filter(p => new Date(p.at) >= new Date(new Date(c.opened_at).getTime() - 6 * 3600000));
      const peak = during.reduce((m, p) => p.incoming != null && (!m || +p.incoming > +m.incoming) ? p : m, null);
      return { d, last, peak, br: breaches(last, d.thresholds || {}) };
    });
    const gain = lev('active').reduce((a, l) => a + (+l.gain || 0), 0);
    const sig = S.signals.find(s => s.case_id === c.id);
    const todo = STEPS.flatMap(([n, a], i) => a.map((x, j) => ({ n, x, ok: done(i, j) }))).filter(z => !z.ok);
    return { c, now, me, stateEv, since, active: lev('active'), proposed: lev('proposed'), released: lev('released'), kpi, gain, sig, todo,
      progress: STEPS.map(([n, a], i) => ({ n, k: a.filter((_, j) => done(i, j)).length, t: a.length })),
      closing: c.closed_at ? (C.events.find(e => e.kind === 'closed') || {}).text : null };
  }
  function sitrepText(R) {
    // v0.37 : composé dans la langue de la page (les données saisies, titres, fonctions, plateaux, restent telles quelles)
    const EN = window.AngorLang === 'en', t = (fr, en) => EN ? en : fr, T = window.AngorTr || (x => x);
    const c = R.c, L = [], d = x => new Date(x).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' });
    L.push(`SITREP · ${c.ref} · ${c.title}`);
    L.push(`${t('Émis le', 'Issued on')} ${d(R.now)}${R.me ? t(' par ', ' by ') + R.me : ''} · ${S.org.name}`);
    L.push(`${t('État', 'State')} ${c.state} · ${T(STATES[c.state] || '')} (${t('depuis', 'since')} ${d(R.since)}) · ${t('ouvert le', 'opened on')} ${d(c.opened_at)}${c.closed_at ? ' · ' + t('clos le', 'closed on') + ' ' + d(c.closed_at) : ''}`, '');
    L.push(t('1. SITUATION', '1. SITUATION'));
    L.push(`- ${[c.dimension && T(DIMS[c.dimension]), c.family].filter(Boolean).join(' · ') || t('Nature à préciser', 'Type to be specified')}`);
    L.push(`- ${t('Plateaux', 'Desks')} : ${caseDesks().map(x => x.name).join(', ') || t('à préciser', 'to be specified')}${c.perimeter ? ' · ' + t('périmètre', 'scope') + ' : ' + c.perimeter : ''}`);
    if (c.owner_function) L.push(`- ${t('Responsable', 'Owner')} : ${c.owner_function}`);
    if (R.sig) L.push(`- ${t('Origine', 'Origin')} : ${R.sig.nature === 'prevision' ? t('prévision', 'forecast') : t('fait', 'fact')} ${t('signalé par', 'reported by')} ${R.sig.source} ${t('le', 'on')} ${d(R.sig.created_at)}`);
    if (R.sig && R.sig.evidence && R.sig.evidence.indicators) L.push(`- ${t('Indices d\'anticipation', 'Early-warning indicators')} (${R.sig.evidence.score} / ${R.sig.evidence.threshold}) : ${R.sig.evidence.indicators.map(i => T(i.label)).join(' ; ')}`);
    L.push('', t('2. IMPACT OPÉRATIONNEL', '2. OPERATIONAL IMPACT'));
    for (const k of R.kpi) {
      if (k.none) { L.push(`- ${k.d.name} : ${t('pas d\'indicateur reçu', 'no indicator received')}`); continue; }
      const p = k.last;
      L.push(`- ${k.d.name} (${t('tranche de', 'slot')} ${hhmm(p.at)}) : ${t('réponse', 'answered')} ${fmtN(p.answer_rate)} %, ${t('attente', 'wait')} ${fmtN(p.avg_wait_s)} s, ${t('abandon', 'abandoned')} ${fmtN(p.abandon_rate)} %, ${t('reçus', 'received')} ${fmtN(p.incoming)} / ${t('traités', 'handled')} ${fmtN(p.handled)}${p.backlog != null ? ', ' + t('file', 'queue') + ' ' + fmtN(p.backlog) : ''}`);
      if (k.peak) L.push(`  ${t('pic', 'peak')} : ${fmtN(k.peak.incoming)} ${t('appels reçus à', 'calls received at')} ${hhmm(k.peak.at)}${k.d.base_capacity != null ? ` ${t('pour une capacité normale de', 'against a normal capacity of')} ${fmtN(k.d.base_capacity)}${R.gain ? ` (+ ${R.gain} ${t('attendus des leviers', 'expected from levers')})` : ''}` : ''}`);
      L.push(k.br.length ? `  ${t('seuils dépassés', 'thresholds exceeded')} : ${k.br.map(T).join(' ; ')}` : '  ' + t('seuils respectés', 'thresholds met'));
    }
    L.push('', t('3. DÉCISIONS', '3. DECISIONS'));
    if (R.stateEv.length) R.stateEv.forEach(e => L.push(`- ${d(e.at)} · ${e.text}`)); else L.push('- ' + t('Aucun changement d\'état depuis l\'ouverture', 'No change of state since opening'));
    L.push('', t('4. LEVIERS', '4. LEVERS'));
    L.push(R.active.length ? R.active.map(l => `- ${t('Activé', 'Activated')} : ${l.name}${l.owner ? ' (' + l.owner + ')' : ''}${l.gain ? ', +' + l.gain + ' ' + t('appels / 30 min', 'calls / 30 min') : ''}`).join('\n') : '- ' + t('Aucun levier activé', 'No lever activated'));
    if (R.proposed.length) L.push(R.proposed.map(l => `- ${t('Proposé, à décider', 'Proposed, to be decided')} : ${l.name}${l.owner ? ' (' + l.owner + ')' : ''}`).join('\n'));
    if (R.released.length) L.push(R.released.map(l => `- ${t('Levé', 'Released')} : ${l.name}`).join('\n'));
    L.push('', t('5. AVANCEMENT DU CYCLE', '5. CYCLE PROGRESS'));
    L.push(R.progress.map((p, i) => `${i + 1}. ${T(p.n)} : ${p.k}/${p.t}`).join(' · '));
    if (!c.closed_at) { L.push('', t('6. PROCHAINES ACTIONS', '6. NEXT ACTIONS')); L.push(R.todo.slice(0, 6).map(z => `- ${T(z.n)} : ${T(z.x)}`).join('\n') || '- ' + t('Cycle complet : préparer la clôture', 'Cycle complete: prepare the closure')); }
    if (R.closing) L.push('', t('6. CLÔTURE', '6. CLOSURE'), R.closing);
    L.push('', t(`Source : journal du dossier ${c.ref} (Angor Coordination). Document opérationnel interne.`, `Source: log of case ${c.ref} (Angor Coordination). Internal operational document.`));
    return EN ? L.join('\n').replace(/ : /g, ': ') : L.join('\n');
  }
  function sitrepHtml(text) {
    return text.split('\n').map(l => /^\d\. [A-ZÉÈÔ ]+$/.test(l) ? `<h3>${esc(l)}</h3>` : l.startsWith('SITREP') ? `<h2 style="margin:0">${esc(l)}</h2>` : l ? `<div${l.startsWith('  ') ? ' style="padding-left:16px"' : ''}>${esc(l)}</div>` : '<div style="height:6px"></div>').join('');
  }
  function openSitrep() {
    const text = sitrepText(sitrepData());
    const box = document.createElement('div');
    box.id = 'sitrep-box';
    box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', 'SitRep');
    box.style.cssText = 'position:fixed;inset:0;z-index:2000;background:rgba(13,24,40,.55);display:grid;place-items:center;padding:16px';
    box.innerHTML = `<div class="card" style="width:min(820px,100%);max-height:92vh;overflow:auto"><div class="orgbar"><h2 style="margin:0">Point de situation</h2>
        <div class="row"><button class="btn small" data-sr="copy">Copier le texte</button><button class="btn small" data-sr="print">Imprimer / PDF</button><button class="btn small" data-sr="dl">Télécharger</button>
        ${S.rank >= 2 && !C.c.closed_at ? '<button class="btn small ok" data-sr="post">Publier dans le fil</button>' : ''}<button class="btn small" data-sr="close" aria-label="Fermer">✕</button></div></div>
      <p class="hint">Composé à partir du dossier à l'instant. Relisez avant de diffuser ; vous pouvez retoucher le texte ci-dessous.</p>
      <textarea class="i" id="sr-text" spellcheck="true" style="min-height:52vh;font:13px/1.45 ui-monospace,Consolas,monospace">${esc(text)}</textarea><div id="sr-m"></div></div>`;
    document.body.appendChild(box);
    const close = () => { box.remove(); document.removeEventListener('keydown', onKey); };
    const onKey = ev => { if (ev.key === 'Escape') close(); };
    document.addEventListener('keydown', onKey);
    const note = (t, k) => { box.querySelector('#sr-m').innerHTML = `<div class="msg ${k || 'ok'}">${esc(t)}</div>`; };
    box.onclick = async ev => {
      if (ev.target === box) return close();
      const b = ev.target.closest('[data-sr]'); if (!b) return;
      const t = box.querySelector('#sr-text').value;
      if (b.dataset.sr === 'close') return close();
      if (b.dataset.sr === 'copy') { try { await navigator.clipboard.writeText(t); note('Texte copié : collez-le dans un e-mail ou dans Teams.'); } catch (e) { box.querySelector('#sr-text').select(); note('Copie automatique refusée par le navigateur : le texte est sélectionné, faites Ctrl+C.', 'warn'); } }
      if (b.dataset.sr === 'dl') { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['﻿' + t], { type: 'text/plain;charset=utf-8' })); a.download = `SitRep_${C.c.ref}_${new Date().toISOString().slice(0, 16).replace(/[-:T]/g, '')}.txt`; document.body.appendChild(a); a.click(); a.remove(); }
      if (b.dataset.sr === 'print') {
        const p = document.createElement('div'); p.id = 'sitrep-print'; p.innerHTML = sitrepHtml(t); document.body.appendChild(p);
        const st = document.createElement('style'); st.textContent = '@media print{body>*:not(#sitrep-print){display:none!important}#sitrep-print{display:block!important;font:11pt/1.45 Inter,Arial,sans-serif;color:#000}#sitrep-print h3{margin:12px 0 4px;font-size:11pt}}@media screen{#sitrep-print{display:none}}';
        document.head.appendChild(st); window.print(); setTimeout(() => { p.remove(); st.remove(); }, 500);
      }
      if (b.dataset.sr === 'post') {
        b.disabled = true;
        try { await A.rest('ops_messages', { method: 'POST', body: { case_id: C.id, body: t.slice(0, 2000) }, headers: { Prefer: 'return=minimal' } }); note(t.length > 2000 ? 'Publié dans le fil (tronqué à 2 000 caractères ; le texte complet reste téléchargeable).' : 'Publié dans le fil.'); await refreshCase(); }
        catch (e) { note(e.message, 'err'); } finally { b.disabled = false; }
      }
    };
    box.querySelector('[data-sr="copy"]').focus();
  }

  /* temps réel : client minimal du protocole Supabase Realtime (Phoenix), changements de la base filtrés par dossier.
     La base applique les mêmes règles d'accès qu'aux lectures (jeton de l'utilisateur). Sans connexion : relecture toutes les 15 s. */
  function live() {
    stopLive();
    let t = null; const kick = () => { clearTimeout(t); t = setTimeout(() => refreshCase().catch(() => {}), 300); };
    C.poll = setInterval(() => { if (!C.live && !document.hidden) refreshCase().catch(() => {}); }, 15000);
    const cfg = A.config || {}, base = (cfg.supabase_url || '').replace(/\/$/, '').replace(/^http/, 'ws');
    if (!base || !window.WebSocket || !A.session) return;
    let ws, ref = 0, hb = null, token = A.session.access_token;
    try { ws = new WebSocket(`${base}/realtime/v1/websocket?apikey=${q(cfg.supabase_anon_key || '')}&vsn=1.0.0`); } catch (e) { return; }
    C.ws = ws;
    const topic = 'realtime:ops-case-' + C.id, f = 'case_id=eq.' + C.id;
    const send = (event, payload, tp) => { if (ws.readyState === 1) ws.send(JSON.stringify({ topic: tp || topic, event, payload, ref: String(++ref), join_ref: '1' })); };
    ws.onopen = () => {
      send('phx_join', { access_token: token, config: { broadcast: { self: false }, presence: { key: '' }, postgres_changes: [
        { event: '*', schema: 'public', table: 'ops_messages', filter: f }, { event: '*', schema: 'public', table: 'ops_case_events', filter: f },
        { event: '*', schema: 'public', table: 'ops_case_levers', filter: f }, { event: 'UPDATE', schema: 'public', table: 'ops_cases', filter: 'id=eq.' + C.id },
        { event: '*', schema: 'public', table: 'ops_kpi_points', filter: 'org_id=eq.' + S.org.id }] } });
      hb = setInterval(() => {
        send('heartbeat', {}, 'phoenix');
        const now = A.session && A.session.access_token;   // jeton renouvelé par account.js : transmis au canal
        if (now && now !== token) { token = now; send('access_token', { access_token: token }); }
      }, 25000);
    };
    ws.onmessage = ev => {
      let m; try { m = JSON.parse(ev.data); } catch (e) { return; }
      if (m.event === 'phx_reply' && m.topic === topic && m.ref === '1') { C.live = m.payload && m.payload.status === 'ok'; showLive(); }
      else if (m.event === 'postgres_changes' && m.topic === topic) kick();
      else if (m.event === 'phx_error' || m.event === 'phx_close' || m.event === 'system' && m.payload && m.payload.status === 'error') { C.live = false; showLive(); }
    };
    ws.onclose = () => { clearInterval(hb); if (C.ws === ws) { C.live = false; showLive(); } };
  }
  function showLive() { const el = $('#live'); if (el) el.textContent = C.live ? '● en direct' : '○ actualisation toutes les 15 s'; }
  function stopLive() { clearInterval(C.poll); C.poll = null; C.live = false; if (C.ws) { const w = C.ws; C.ws = null; try { w.close(); } catch (e) { /* */ } } }

  /* ------------------------------------------------ démarrage */
  async function start() {
    if (!A || !A.enabled) { main.innerHTML = '<div class="card"><h2>Comptes pas encore activés</h2><p>Voir le guide de mise en ligne, partie H, puis doc/COORDINATION.md.</p></div>'; return; }
    if (!A.session) { location.href = 'compte.html'; return; }
    try { S.me = await A.profile(); } catch (e) { S.me = null; }
    if (!S.me || S.me.status !== 'approved') { main.innerHTML = '<div class="card"><h2>Accès réservé</h2><p>Votre compte doit être validé.</p><a class="btn" href="compte.html">Mon compte</a></div>'; return; }
    const h = location.hash.slice(1); if (TABS[h]) S.tab = h; else if (h === 'analytics') S.tab = 'kpi';   // v0.128
    else if (ADD_MODES[h]) { S.tab = 'add'; S.addMode = h; }   // v0.147 : anciens liens #angor et #manual
    try {
      await loadOrgs(); await loadOrg();
      const m = h.match(/^case-([0-9a-f-]{36})$/i); if (m && S.org) { openCase(m[1]); } else render();
    }
    catch (e) {
      const notInstalled = /ops_|relation|schema cache|function/i.test(e.raw || e.message);
      main.innerHTML = `<div class="card"><h2>${notInstalled ? 'Base de coordination absente' : 'Erreur'}</h2><div class="msg err">${esc(e.message)}</div>${notInstalled ? '<p>Exécuter <code>supabase/coordination.sql</code> dans Supabase (doc/COORDINATION.md).</p>' : ''}</div>`;
      return;
    }
    clearInterval(S.timer);   // les autres superviseurs créent et qualifient aussi : rafraîchissement discret (temps réel au lot 3)
    S.timer = setInterval(async () => {
      if (C.id || document.hidden || !S.org || document.activeElement && /INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) return;
      try { await loadOrg(); if (S.tab === 'signals' || S.tab === 'cases') render(); } catch (e) { /* réseau */ }
    }, 30000);
  }
  if (window.AngorVault) window.AngorVault.ready(start); else start();
})();
