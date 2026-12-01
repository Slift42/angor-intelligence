/* Angor Coordination – page de travail, lots 2 et 3 (v0.33) : registre des signaux (veille Angor + saisie manuelle),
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
  const TABS = { signals: 'Signaux', angor: 'Veille Angor', manual: 'Saisie manuelle', cases: 'Dossiers ouverts' };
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
    const mine = await A.rest(`ops_members?select=org_id,ops_role&user_id=eq.${q(S.me.id)}`);
    S.roles = Object.fromEntries(mine.map(m => [m.org_id, m.ops_role]));
    S.org = S.orgs.find(o => o.id === store('angor-ops-org')) || S.orgs[0] || null;
  }
  async function loadOrg() {
    if (!S.org) return;
    S.rank = S.me.role === 'admin' ? 5 : RANK[S.roles[S.org.id]] || 0;
    const o = q(S.org.id), since = new Date(Date.now() - 14 * 86400000).toISOString();
    [S.desks, S.signals, S.cases] = await Promise.all([
      A.rest(`ops_desks?select=id,code,name,active&org_id=eq.${o}&order=code`),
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
  const catLabel = c => { const t = ((window.VS_DATA || {}).taxonomy || {}).categories || {}; return (t[c] && t[c].fr) || c || ''; };

  /* ------------------------------------------------ cadre */
  function render() {
    if (C.id) return renderCase();
    if (!S.org) {
      main.innerHTML = '<div class="card"><h2>Aucune organisation</h2><p>Vous n\'êtes membre d\'aucune organisation de coordination. Demandez à l\'administrateur des opérations de votre centre de vous ajouter.</p><a class="btn" href="compte.html">Mon compte</a></div>';
      return;
    }
    const n = S.signals.filter(s => s.status === 'new').length;
    main.innerHTML = `<div class="card"><div class="orgbar"><div><h1>${esc(S.org.name)}</h1>
        <span class="hint">${S.cases.length} dossier(s) ouvert(s) · ${n} signal(aux) nouveau(x) · votre rôle : ${esc(({ 5: 'administrateur', 4: 'coordinateur', 3: 'superviseur', 2: 'agent', 1: 'lecteur' })[S.rank] || '—')}</span></div>
        ${S.orgs.length > 1 ? `<select class="i" id="org" aria-label="Organisation" style="width:auto">${S.orgs.map(o => `<option value="${esc(o.id)}" ${o.id === S.org.id ? 'selected' : ''}>${esc(o.name)}</option>`).join('')}</select>` : ''}</div></div>
      <div class="tabs" role="tablist">${Object.entries(TABS).map(([k, l]) => `<button role="tab" data-tab="${k}" aria-selected="${S.tab === k}">${l}${k === 'signals' && n ? `<span class="badge">${n}</span>` : ''}${k === 'cases' && S.cases.length ? `<span class="badge">${S.cases.length}</span>` : ''}</button>`).join('')}</div>
      <div id="m"></div><div id="body"></div>`;
    main.querySelector('.tabs').onclick = ev => { const b = ev.target.closest('[data-tab]'); if (b) { S.tab = b.dataset.tab; history.replaceState(null, '', '#' + S.tab); render(); } };
    if ($('#org')) $('#org').onchange = async ev => { S.org = S.orgs.find(o => o.id === ev.target.value); store('angor-ops-org', S.org.id); S.sel = null; await loadOrg(); render(); };
    ({ signals: renderSignals, angor: renderAngor, manual: renderManual, cases: renderCases })[S.tab]();
  }

  /* ------------------------------------------------ registre des signaux */
  function renderSignals() {
    const F = { open: ['À traiter', s => ['new', 'watch'].includes(s.status)], qualified: ['Dossiers', s => s.status === 'qualified'], ignored: ['Écartés', s => s.status === 'ignored'], all: ['Tous (14 j)', () => true] };
    const list = S.signals.filter(F[S.filter][1]);
    $('#body').innerHTML = `<div class="split"><div class="card"><div class="seg" id="flt" style="margin-bottom:10px;flex-wrap:wrap">${Object.entries(F).map(([k, [l, f]]) => `<button data-f="${k}" aria-pressed="${S.filter === k}">${l} (${S.signals.filter(f).length})</button>`).join('')}</div>
      ${list.length ? list.map(s => `<button class="sig" data-s="${esc(s.id)}" aria-current="${S.sel === s.id}"><div class="meta">${hm(s.created_at)} · ${esc(s.source)}${s.desk_id ? ' · ' + esc(deskName(s.desk_id)) : ''}</div>
        <div class="t">${esc(s.title)}</div><span class="st ${esc(s.status)}">${STATUS[s.status] || esc(s.status)}</span>${s.place ? ` <span class="meta">${esc(s.place)}</span>` : ''}</button>`).join('')
        : `<p class="empty">Aucun signal dans cette liste.${S.filter === 'open' ? ' Les signaux viennent de la veille Angor ou de la saisie manuelle.' : ''}</p>`}</div>
      <div class="card" id="detail">${detail()}</div></div>`;
    $('#flt').onclick = ev => { const b = ev.target.closest('[data-f]'); if (b) { S.filter = b.dataset.f; renderSignals(); } };
    $('#body').querySelector('.split > .card').addEventListener('click', ev => { const b = ev.target.closest('[data-s]'); if (b) { S.sel = b.dataset.s; renderSignals(); } });
    bindDetail();
  }
  function detail() {
    const s = S.signals.find(x => x.id === S.sel);
    if (!s) return '<h2>Qualification</h2><p class="empty">Choisissez un signal dans la liste pour le qualifier : le surveiller, l\'écarter ou ouvrir un dossier.</p>';
    const c = s.case_id && S.cases.find(x => x.id === s.case_id);
    const head = `<div class="meta">${hm(s.created_at)} · ${esc(s.source)}${s.angor_event ? ' · événement Angor' : ''}</div><h2 style="margin:4px 0 6px">${esc(s.title)}</h2>
      <p class="hint">${[s.place, s.desk_id && 'plateau ' + deskName(s.desk_id), s.dimension && DIMS[s.dimension], s.family].filter(Boolean).map(esc).join(' · ') || 'Lieu et plateau non précisés'}</p>`;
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

  /* ------------------------------------------------ veille Angor */
  function renderAngor() {
    const V = window.AngorVault, st = settings(), evs = angorEvents();
    const limited = V && V.mode === 'guest';
    $('#body').innerHTML = `<div class="card"><h2>Événements Angor à transformer en signaux</h2>
      <p class="hint">Pays suivis : ${esc((st.watch_countries || ['FR']).join(', '))} · gravité ${st.watch_min_severity || 2} et plus · 72 dernières heures. Réglages dans le back-office (onglet Organisation). Un événement déjà importé n'est plus proposé.</p>
      ${limited ? '<div class="msg warn">Données détaillées indisponibles (compte non validé ou données pas encore publiées) : liste réduite aux événements publics.</div>' : ''}
      ${S.rank < 3 ? '<div class="msg info">La création de signaux est réservée aux superviseurs, coordinateurs et administrateurs.</div>' : ''}
      ${evs.length ? evs.map(e => `<div class="ev"><div><div class="meta">${hm(e.date)} · ${esc(catLabel(e.category))} · <span class="sev s${+e.severity || 0}">gravité ${+e.severity || '?'}</span>${e.source ? ' · ' + esc(e.source) : ''}</div>
        <div style="font-weight:600">${esc(e.title_fr || e.title)}</div><div class="meta">${esc([e.place, e.country].filter(Boolean).join(', '))}</div></div>
        ${S.rank >= 3 ? `<div class="row"><select class="i" data-desk-for="${esc(e.id)}" aria-label="Plateau" style="min-height:34px;width:auto"><option value="">Plateau ?</option>${S.desks.filter(d => d.active).map(d => `<option value="${esc(d.id)}">${esc(d.code)}</option>`).join('')}</select><button class="btn small ok" data-take="${esc(e.id)}">Créer un signal</button></div>` : ''}</div>`).join('')
        : '<p class="empty">Aucun nouvel événement correspondant aux réglages.</p>'}</div>`;
    $('#body').onclick = ev => {
      const b = ev.target.closest('[data-take]'); if (!b) return;
      const e = angorEvents().find(x => String(x.id) === b.dataset.take); if (!e) return;
      const desk = $(`[data-desk-for="${CSS.escape(b.dataset.take)}"]`).value || null;
      act(b, () => A.rest('ops_signals', { method: 'POST', body: { org_id: S.org.id, source: 'Angor · ' + (catLabel(e.category) || 'veille'), angor_event: String(e.id),
        title: String(e.title_fr || e.title).slice(0, 300), place: [e.place, e.country].filter(Boolean).join(', ') || null, lat: e.lat ?? null, lon: e.lon ?? null, desk_id: desk, status: 'new' } })
        .catch(err => { throw /ops_signals_angor|duplicate/i.test(err.raw || err.message) ? new Error('Cet événement vient d\'être transformé en signal par un autre membre.') : err; }),
        'Signal créé : à qualifier dans l\'onglet Signaux.');
    };
  }

  /* ------------------------------------------------ saisie manuelle */
  function renderManual() {
    if (S.rank < 3) { $('#body').innerHTML = '<div class="card"><p>La saisie de signaux est réservée aux superviseurs, coordinateurs et administrateurs.</p></div>'; return; }
    const fams = settings().families || [];
    $('#body').innerHTML = `<div class="card"><h2>Nouveau signal</h2>
      <p class="hint">Un fait opérationnel, pas une personne : pas de nom ni de coordonnées de bénéficiaire.</p>
      <form id="f-sig"><label class="f">Ce qui se passe<input class="i" id="s-title" required minlength="3" maxlength="300" placeholder="Ex. Hausse des appels « dégât des eaux » sur la Gironde depuis 7 h"></label>
      <div class="grid2"><label class="f">Source<select class="i" id="s-src">${SOURCES.map(x => `<option>${esc(x)}</option>`).join('')}</select></label>
      <label class="f">Lieu ou zone<input class="i" id="s-place" maxlength="120" placeholder="Ex. Bordeaux, Gironde"></label>
      <label class="f">Plateau<select class="i" id="s-desk"><option value="">À préciser</option>${S.desks.filter(d => d.active).map(d => `<option value="${esc(d.id)}">${esc(d.code)} · ${esc(d.name)}</option>`).join('')}</select></label>
      <label class="f">Dimension<select class="i" id="s-dim"><option value="">À préciser</option>${Object.entries(DIMS).map(([k, l]) => `<option value="${k}">${esc(l)}</option>`).join('')}</select></label></div>
      <label class="f">Famille<input class="i" id="s-fam" list="fams2" maxlength="80"><datalist id="fams2">${fams.map(f => `<option value="${esc(f)}">`).join('')}</datalist></label>
      <div class="row"><button class="btn primary">Enregistrer le signal</button><label class="desks"><input type="checkbox" id="s-watch"> déjà en surveillance (état B)</label></div></form></div>`;
    $('#f-sig').onsubmit = ev => {
      ev.preventDefault();
      act(ev.submitter, async () => {
        const [row] = await A.rest('ops_signals', { method: 'POST', body: { org_id: S.org.id, source: $('#s-src').value, title: $('#s-title').value.trim(), place: $('#s-place').value.trim() || null,
          desk_id: $('#s-desk').value || null, dimension: $('#s-dim').value || null, family: $('#s-fam').value.trim() || null, status: $('#s-watch').checked ? 'watch' : 'new' } });
        S.sel = row && row.id; S.tab = 'signals'; S.filter = 'open';
      }, 'Signal enregistré.');
    };
  }

  /* ------------------------------------------------ dossiers ouverts */
  function renderCases() {
    $('#body').innerHTML = `<div class="card"><h2>Dossiers ouverts</h2>
      ${S.cases.length ? `<div class="scroll"><table class="t"><thead><tr><th>État</th><th>Dossier</th><th>Plateau</th><th>Responsable</th><th>Ouvert</th></tr></thead><tbody>
      ${S.cases.map(c => `<tr data-case="${esc(c.id)}" style="cursor:pointer"><td><span class="state ${esc(c.state)}">${esc(c.state)}</span> ${esc(STATES[c.state])}</td><td><a href="#case-${esc(c.id)}" data-case="${esc(c.id)}"><strong>${esc(c.ref)}</strong></a><br>${esc(c.title)}<div class="meta">${esc([c.dimension && DIMS[c.dimension], c.family, c.perimeter].filter(Boolean).join(' · '))}</div></td>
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
  const C = { id: null, c: null, events: [], levers: [], catalog: [], raci: [], msgs: [], side: 'feed', ws: null, live: false, poll: null };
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
  }
  function openCase(id) {
    C.id = id; C.side = 'feed'; history.replaceState(null, '', '#case-' + id);
    loadCase().then(() => { renderCase(); live(); }).catch(e => msg(e.message));
  }
  function closeCaseView() { C.id = null; C.c = null; stopLive(); history.replaceState(null, '', '#' + S.tab); loadOrg().then(render); }

  // un bloc n'est pas redessiné pendant qu'on y écrit (motif, message, résumé de clôture)
  function paint(sel, html) { const el = $(sel); if (el && !el.contains(document.activeElement)) el.innerHTML = html; }

  function renderCase() {
    if (!C.c) { main.innerHTML = '<div class="card"><p>Dossier introuvable.</p><button class="btn" id="back">← Retour</button></div>'; $('#back').onclick = closeCaseView; return; }
    main.innerHTML = `<div class="row"><button class="btn small" id="back">← ${esc(S.org.name)}</button><span class="meta" id="live"></span></div>
      <div id="m"></div><div class="card" id="c-head"></div>
      <div class="split" style="grid-template-columns:minmax(0,3fr) minmax(0,2fr)"><div style="display:grid;gap:14px;min-width:0"><div class="card" id="c-steps"></div><div class="card" id="c-levers"></div><div class="card" id="c-raci"></div></div>
      <div class="card" style="position:sticky;top:8px;min-width:0"><div class="tabs" id="c-side"></div><div id="c-feed"></div>
        ${S.rank >= 2 && !C.c.closed_at ? '<form id="f-msg" class="row" style="margin-top:8px;flex-wrap:nowrap"><input class="i" id="msg-in" maxlength="2000" autocomplete="off" placeholder="Message à l\'équipe…" aria-label="Message"><button class="btn primary">Envoyer</button></form>' : ''}</div></div>`;
    $('#back').onclick = closeCaseView;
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
        <h1 style="margin:6px 0 4px">${esc(c.title)}</h1><p class="hint" style="margin:0">${esc([(c.desk_ids || []).map(deskName).join(', ') || 'plusieurs plateaux', c.dimension && DIMS[c.dimension], c.family, c.perimeter, c.owner_function && 'responsable : ' + c.owner_function].filter(Boolean).join(' · '))}</p></div>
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
      : '<p class="empty">Aucun levier au catalogue (back-office → Leviers).</p>'}`);
    const r = s => C.raci.find(x => x.state === c.state && x.step === s);
    paint('#c-raci', `<h2>Qui fait quoi · état ${esc(c.state)}</h2>${C.raci.some(x => x.state === c.state) ? `<div class="scroll"><table class="t"><thead><tr><th>Étape</th><th>R · exécute</th><th>A · valide</th><th>C · consulté</th><th>I · informé</th></tr></thead><tbody>
      ${STEPS.map(([n], i) => { const x = r(i + 1) || {}; return `<tr><td><strong>${i + 1}. ${esc(n)}</strong></td>${['r', 'a', 'c', 'i'].map(k => `<td>${esc(x[k] || '—')}</td>`).join('')}</tr>`; }).join('')}</tbody></table></div>`
      : `<p class="empty">${c.state < 'C' ? 'En surveillance, le superviseur du plateau suit seul le signal.' : 'RACI de cet état non saisie (back-office → RACI).'}</p>`}`);
    paint('#c-side', `<button data-side="feed" aria-selected="${C.side === 'feed'}">Fil (${C.msgs.length})</button><button data-side="log" aria-selected="${C.side === 'log'}">Journal (${C.events.length})</button>`);
    paintSide();
    bindCase(all);
  }
  function paintSide() {
    const notice = settings().chat_notice || 'Pas de données personnelles de bénéficiaires dans le fil : seulement des faits opérationnels.';
    const box = $('#c-feed'); if (!box) return;
    box.innerHTML = C.side === 'feed'
      ? `<p class="meta" style="margin:8px 0">${esc(notice)}</p><div id="feed" style="max-height:60vh;overflow:auto;display:grid;gap:8px">${C.msgs.length ? C.msgs.map(m => m.system
          ? `<div class="meta" style="border-left:3px solid var(--line);padding-left:8px">${hhmm(m.at)} · ${esc(m.body)}</div>`
          : `<div style="background:var(--bg);border-radius:10px;padding:8px 10px${m.author === S.me.id ? ';margin-left:24px' : ';margin-right:24px'}"><div class="meta">${esc(m.author_label || '—')} · ${hhmm(m.at)}</div><div style="white-space:pre-wrap;overflow-wrap:anywhere">${esc(m.body)}</div></div>`).join('')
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
        { event: '*', schema: 'public', table: 'ops_case_levers', filter: f }, { event: 'UPDATE', schema: 'public', table: 'ops_cases', filter: 'id=eq.' + C.id }] } });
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
    const h = location.hash.slice(1); if (TABS[h]) S.tab = h;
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
