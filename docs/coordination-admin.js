/* Angor Coordination – back-office des opérations (v0.33) : organisation, membres et rôles, plateaux et seuils,
   catalogue de leviers, RACI par état, import des KPI par plateau. Tables et droits : supabase/coordination.sql.
   Accès : administrateur des opérations (ops_admin) de l'organisation, ou administrateur Angor. */
(function () {
  'use strict';
  const A = window.AngorAccount;
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  try { const th = JSON.parse(localStorage.getItem('vs-theme')); if (th) document.documentElement.dataset.theme = th; } catch (e) { /* */ }
  const main = $('#main');
  const fmt = d => d ? new Date(d).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' }) : '—';
  const ROLES = { ops_admin: 'Administrateur des opérations', coordinator: 'Coordinateur', supervisor: 'Superviseur', agent: 'Agent', viewer: 'Lecteur' };
  const STATES = { B: 'Surveillance', C: 'Perturbation', D: 'Incident', E: 'Crise' };
  const STEPS = ['Détecter et qualifier', 'Répondre', 'Communiquer', 'Suivre', 'Clore et améliorer'];
  const TABS = { org: 'Organisation', members: 'Membres', desks: 'Plateaux', levers: 'Leviers', raci: 'RACI', kpi: 'KPI' };
  const KPI_COLS = ['plateau', 'debut', 'recus', 'traites', 'capacite', 'taux_reponse', 'attente_moy_s', 'taux_abandon', 'file'];
  const S = { me: null, orgs: [], org: null, tab: 'org', members: [], desks: [], levers: [], raci: [], kpi: [], raciState: 'C', kpiRows: null };
  const store = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } };
  const q = (v) => encodeURIComponent(v);

  function msg(text, kind) { const el = $('#m'); if (el) el.innerHTML = text ? `<div class="msg ${kind || 'err'}">${esc(text)}</div>` : ''; }
  async function act(btn, fn, ok) {
    if (btn) btn.disabled = true;
    try { await fn(); await loadOrg(); render(); if (ok) msg(ok, 'ok'); }
    catch (e) { msg(e.message); if (btn) btn.disabled = false; }
  }

  /* ------------------------------------------------ chargement */
  async function loadOrgs() {
    S.orgs = await A.rest('ops_orgs?select=*&order=name');
    const mine = await A.rest(`ops_members?select=org_id,ops_role&user_id=eq.${q(S.me.id)}`);
    const admin = new Set(mine.filter(m => m.ops_role === 'ops_admin').map(m => m.org_id));
    S.orgs = S.orgs.filter(o => S.me.role === 'admin' || admin.has(o.id));
    const keep = store('angor-ops-org');
    S.org = S.orgs.find(o => o.id === keep) || S.orgs[0] || null;
  }
  async function loadOrg() {
    if (!S.org) return;
    const o = q(S.org.id);
    const since = new Date(Date.now() - 2 * 86400000).toISOString();
    [S.members, S.desks, S.levers, S.raci, S.kpi, S.orgs] = await Promise.all([
      A.rpc('ops_member_list', { p_org: S.org.id }),
      A.rest(`ops_desks?select=*&org_id=eq.${o}&order=code`),
      A.rest(`ops_lever_catalog?select=*&org_id=eq.${o}&order=min_state,code`),
      A.rest(`ops_raci?select=*&org_id=eq.${o}`),
      A.rest(`ops_kpi_points?select=desk_id,at,incoming,handled,answer_rate,source&org_id=eq.${o}&at=gte.${q(since)}&order=at.desc&limit=2000`),
      A.rest('ops_orgs?select=*&order=name').then(all => all.filter(x => S.orgs.some(y => y.id === x.id)))]);
    S.org = S.orgs.find(x => x.id === S.org.id) || S.org;
  }

  /* ------------------------------------------------ cadre */
  function render() {
    if (!S.org) return renderNoOrg();
    main.innerHTML = `<div class="card"><div class="orgbar"><div><h1>${esc(S.org.name)}</h1>
        <span class="hint">Préfixe des dossiers : ${esc(S.org.case_prefix)} · ${S.members.length} membre(s) · ${S.desks.filter(d => d.active).length} plateau(x) actif(s)</span></div>
        <div class="row">${S.orgs.length > 1 ? `<select class="i" id="org" aria-label="Organisation" style="width:auto">${S.orgs.map(o => `<option value="${esc(o.id)}" ${o.id === S.org.id ? 'selected' : ''}>${esc(o.name)}</option>`).join('')}</select>` : ''}
        ${S.me.role === 'admin' ? '<button class="btn small" id="new-org">Nouvelle organisation</button>' : ''}</div></div></div>
      <div class="tabs" role="tablist">${Object.entries(TABS).map(([k, l]) => `<button role="tab" data-tab="${k}" aria-selected="${S.tab === k}">${l}</button>`).join('')}</div>
      <div id="m"></div><div id="body"></div>`;
    main.querySelector('.tabs').onclick = ev => { const b = ev.target.closest('[data-tab]'); if (b) { S.tab = b.dataset.tab; history.replaceState(null, '', '#' + S.tab); render(); } };
    if ($('#org')) $('#org').onchange = async ev => { S.org = S.orgs.find(o => o.id === ev.target.value); store('angor-ops-org', S.org.id); await loadOrg(); render(); };
    if ($('#new-org')) $('#new-org').onclick = () => { S.org = null; renderNoOrg(true); };
    ({ org: renderOrg, members: renderMembers, desks: renderDesks, levers: renderLevers, raci: renderRaci, kpi: renderKpi })[S.tab]();
  }
  function renderNoOrg(creating) {
    if (S.me.role !== 'admin') {
      main.innerHTML = '<div class="card"><h2>Accès réservé</h2><p>Ce back-office est réservé aux administrateurs des opérations d\'une organisation. Demandez à votre administrateur de vous nommer.</p><a class="btn" href="compte.html">Mon compte</a></div>';
      return;
    }
    main.innerHTML = `<div class="card"><h2>${creating ? 'Nouvelle organisation' : 'Aucune organisation pour l\'instant'}</h2>
      <p class="hint">Une organisation est un centre d'assistance (ou une entité) qui coordonne ses perturbations. Vous pourrez ensuite charger le paramétrage type et nommer son administrateur des opérations.</p>
      <form id="f-org"><div class="grid2"><label class="f">Nom<input class="i" id="o-name" required maxlength="120" placeholder="Ex. Centre d'assistance Lyon"></label>
      <label class="f">Préfixe des dossiers (2 à 8 lettres)<input class="i" id="o-prefix" required pattern="[A-Z]{2,8}" value="PERT"></label></div>
      <div id="m"></div><div class="row"><button class="btn primary">Créer</button>${creating && S.orgs.length ? '<button type="button" class="btn" id="o-cancel">Annuler</button>' : ''}</div></form></div>`;
    if ($('#o-cancel')) $('#o-cancel').onclick = () => { S.org = S.orgs[0]; render(); };
    $('#f-org').onsubmit = async ev => {
      ev.preventDefault();
      try {
        const [o] = await A.rest('ops_orgs', { method: 'POST', body: { name: $('#o-name').value.trim(), case_prefix: $('#o-prefix').value.trim().toUpperCase() } });
        await loadOrgs(); S.org = S.orgs.find(x => x.id === o.id) || S.org; store('angor-ops-org', S.org.id); S.tab = 'org';
        await loadOrg(); render(); msg('Organisation créée. Chargez le paramétrage type ou saisissez le vôtre.', 'ok');
      } catch (e) { msg(e.message); }
    };
  }

  /* ------------------------------------------------ organisation */
  function renderOrg() {
    const st = S.org.settings || {};
    $('#body').innerHTML = `<div class="card"><h2>Organisation</h2><form id="f-o">
      <div class="grid2"><label class="f">Nom<input class="i" id="o-name" required maxlength="120" value="${esc(S.org.name)}"></label>
      <label class="f">Préfixe des dossiers<input class="i" id="o-prefix" required pattern="[A-Z]{2,8}" value="${esc(S.org.case_prefix)}"><span class="hint">Les dossiers seront numérotés ${esc(S.org.case_prefix)}-${new Date().getFullYear()}-001, -002…</span></label></div>
      <label class="f">Familles de perturbations (une par ligne)<textarea class="i" id="o-fam" rows="5" placeholder="Demande · météo&#10;Capacité · panne téléphonie">${esc((st.families || []).join('\n'))}</textarea></label>
      <div class="grid2"><label class="f">Pays suivis dans la veille Angor (codes ISO séparés par des espaces)<input class="i" id="o-countries" maxlength="200" value="${esc((st.watch_countries || ['FR']).join(' '))}" placeholder="FR BE CH"></label>
      <label class="f">Gravité minimale des événements proposés<select class="i" id="o-sev">${[1, 2, 3, 4].map(n => `<option value="${n}" ${n === (st.watch_min_severity || 2) ? 'selected' : ''}>${n} · ${['faible', 'modérée', 'élevée', 'critique'][n - 1]} et plus</option>`).join('')}</select></label></div>
      <label class="f">Rappel affiché en tête du fil de discussion<input class="i" id="o-notice" maxlength="300" value="${esc(st.chat_notice || 'Pas de données personnelles de bénéficiaires dans le fil : seulement des faits opérationnels.')}"></label>
      <div class="row"><button class="btn primary">Enregistrer</button></div></form></div>
      <div class="card"><h2>Paramétrage type</h2><p>Charge les plateaux (Habitation, Dépannage automobile, Travel management), les 6 leviers et la RACI des états C, D et E de la maquette validée. Rien n'est remplacé : seules les rubriques encore vides sont remplies.</p>
      <button class="btn" id="seed">Charger le paramétrage type</button></div>`;
    $('#f-o').onsubmit = ev => {
      ev.preventDefault();
      const fam = $('#o-fam').value.split('\n').map(s => s.trim()).filter(Boolean);
      const countries = $('#o-countries').value.toUpperCase().split(/[\s,;]+/).filter(c => /^[A-Z]{2}$/.test(c));
      const settings = Object.assign({}, st, { families: fam, chat_notice: $('#o-notice').value.trim(), watch_countries: countries.length ? countries : ['FR'], watch_min_severity: +$('#o-sev').value });
      act(ev.submitter, () => A.rest(`ops_orgs?id=eq.${q(S.org.id)}`, { method: 'PATCH', body: { name: $('#o-name').value.trim(), case_prefix: $('#o-prefix').value.trim().toUpperCase(), settings } }), 'Enregistré.');
    };
    $('#seed').onclick = ev => { let r; act(ev.target, async () => { r = await A.rpc('ops_seed_org', { p_org: S.org.id }); }).then(() => r && msg(r, 'ok')); };
  }

  /* ------------------------------------------------ membres */
  function renderMembers() {
    const deskBoxes = (m) => S.desks.length ? `<div class="desks">${S.desks.map(d => `<label><input type="checkbox" data-desk="${esc(d.id)}" ${(m.desk_ids || []).includes(d.id) ? 'checked' : ''}>${esc(d.code)}</label>`).join('')}</div>` : '<span class="hint">aucun plateau</span>';
    $('#body').innerHTML = `<div class="card"><h2>Ajouter un membre</h2>
      <p class="hint">La personne doit d'abord avoir créé son compte Angor (compte.html) et l'avoir fait valider. Son rôle ici ne vaut que pour cette organisation.</p>
      <form id="f-add"><div class="grid2"><label class="f">Adresse e-mail du compte<input class="i" id="a-mail" type="email" required autocomplete="off"></label>
      <label class="f">Rôle<select class="i" id="a-role">${Object.entries(ROLES).map(([k, l]) => `<option value="${k}" ${k === 'agent' ? 'selected' : ''}>${l}</option>`).join('')}</select></label></div>
      <label class="f">Fonction affichée (utilisée par la RACI)<input class="i" id="a-func" maxlength="80" placeholder="Ex. Superviseur Habitation"></label>
      <button class="btn primary">Ajouter</button></form></div>
      <div class="card"><h2>Membres (${S.members.length})</h2>
      <p class="hint">Lecteur : lit tout · Agent : + écrit dans le fil · Superviseur : + signaux, dossiers jusqu'à D, leviers, étapes · Coordinateur : + crise (E) et clôture · Administrateur : + ce back-office. Plateaux suivis : aucun coché = tous.</p>
      ${S.members.length ? `<div class="scroll"><table class="t ed"><thead><tr><th>Personne</th><th>Rôle</th><th>Fonction</th><th>Plateaux suivis</th><th></th></tr></thead><tbody>
      ${S.members.map(m => `<tr data-u="${esc(m.user_id)}"><td><strong>${esc(m.full_name || '—')}</strong><br><span class="hint">${esc(m.email)}</span>${m.account_status !== 'approved' ? '<br><span class="pill pending">compte non validé : aucun accès</span>' : ''}${m.user_id === S.me.id ? ' <span class="hint">(vous)</span>' : ''}</td>
        <td><select class="i" data-f="ops_role" aria-label="Rôle">${Object.entries(ROLES).map(([k, l]) => `<option value="${k}" ${k === m.ops_role ? 'selected' : ''}>${l}</option>`).join('')}</select></td>
        <td><input class="i" data-f="function" maxlength="80" value="${esc(m.function || '')}" aria-label="Fonction"></td>
        <td>${deskBoxes(m)}</td>
        <td><div class="row"><button class="btn small ok" data-save>Enregistrer</button><button class="btn small" data-del>Retirer</button></div></td></tr>`).join('')}</tbody></table></div>` : '<p class="hint">Aucun membre.</p>'}</div>`;
    $('#f-add').onsubmit = ev => {
      ev.preventDefault();
      act(ev.submitter, () => A.rpc('ops_add_member', { p_org: S.org.id, p_email: $('#a-mail').value, p_role: $('#a-role').value, p_function: $('#a-func').value }), 'Membre ajouté.');
    };
    $('#body').querySelector('tbody') && ($('#body').querySelector('tbody').onclick = ev => {
      const b = ev.target.closest('button'); if (!b) return;
      const tr = b.closest('tr'), u = tr.dataset.u, path = `ops_members?org_id=eq.${q(S.org.id)}&user_id=eq.${q(u)}`;
      if (b.hasAttribute('data-save')) {
        const body = { ops_role: tr.querySelector('[data-f=ops_role]').value, function: tr.querySelector('[data-f=function]').value.trim() || null,
          desk_ids: [...tr.querySelectorAll('[data-desk]:checked')].map(x => x.dataset.desk) };
        act(b, () => A.rest(path, { method: 'PATCH', body }), 'Membre enregistré.');
      } else if (b.hasAttribute('data-del')) {
        if (b.dataset.confirm !== '1') { b.dataset.confirm = '1'; b.textContent = 'Confirmer le retrait'; b.classList.add('bad'); return; }
        act(b, () => A.rest(path, { method: 'DELETE' }), 'Membre retiré de l\'organisation (son compte Angor est conservé).');
      }
    });
  }

  /* ------------------------------------------------ plateaux */
  function renderDesks() {
    const row = d => { const t = d.thresholds || {}; return `<tr data-id="${esc(d.id || '')}">
      <td><input class="i code" data-f="code" required maxlength="12" value="${esc(d.code || '')}" aria-label="Code"></td>
      <td><input class="i" data-f="name" required maxlength="80" value="${esc(d.name || '')}" aria-label="Nom"></td>
      <td><input class="i num" data-f="base_capacity" type="number" min="0" step="1" value="${esc(d.base_capacity ?? '')}" aria-label="Capacité normale"></td>
      <td><input class="i num" data-t="answer_rate_min" type="number" min="0" max="100" value="${esc(t.answer_rate_min ?? 80)}" aria-label="Taux de réponse minimal"></td>
      <td><input class="i num" data-t="avg_wait_max_s" type="number" min="0" value="${esc(t.avg_wait_max_s ?? 120)}" aria-label="Attente moyenne maximale"></td>
      <td><input class="i num" data-t="abandon_max" type="number" min="0" max="100" value="${esc(t.abandon_max ?? 8)}" aria-label="Abandon maximal"></td>
      <td><label class="desks"><input type="checkbox" data-f="active" ${d.active !== false ? 'checked' : ''}> actif</label></td>
      <td><button class="btn small ok" data-save>${d.id ? 'Enregistrer' : 'Ajouter'}</button></td></tr>`; };
    $('#body').innerHTML = `<div class="card"><h2>Plateaux et seuils d'alerte</h2>
      <p class="hint">Capacité normale : appels traités par demi-heure en régime habituel. Les seuils déclenchent l'alerte KPI du plateau (taux de réponse en %, attente moyenne en secondes, abandon en %). Un plateau n'est jamais supprimé, pour garder son historique : décochez « actif ».</p>
      <div class="scroll"><table class="t ed"><thead><tr><th>Code</th><th>Nom</th><th>Capacité / 30 min</th><th>Réponse min. %</th><th>Attente max. s</th><th>Abandon max. %</th><th></th><th></th></tr></thead>
      <tbody>${S.desks.map(row).join('')}${row({})}</tbody></table></div></div>`;
    $('#body').querySelector('tbody').onclick = ev => {
      const b = ev.target.closest('[data-save]'); if (!b) return;
      const tr = b.closest('tr'), v = f => tr.querySelector(`[data-f=${f}]`), num = x => x === '' ? null : Number(x);
      const body = { code: v('code').value.trim().toUpperCase(), name: v('name').value.trim(), base_capacity: num(v('base_capacity').value), active: v('active').checked,
        thresholds: Object.fromEntries([...tr.querySelectorAll('[data-t]')].map(x => [x.dataset.t, num(x.value)])) };
      if (!body.code || !body.name) return msg('Code et nom obligatoires.');
      act(b, () => tr.dataset.id ? A.rest(`ops_desks?id=eq.${q(tr.dataset.id)}`, { method: 'PATCH', body })
        : A.rest('ops_desks', { method: 'POST', body: Object.assign({ org_id: S.org.id }, body) }), 'Plateau enregistré.');
    };
  }

  /* ------------------------------------------------ leviers */
  function renderLevers() {
    const row = l => `<tr data-id="${esc(l.id || '')}">
      <td><input class="i code" data-f="code" required maxlength="12" value="${esc(l.code || '')}" aria-label="Code"></td>
      <td><input class="i" data-f="name" required maxlength="120" value="${esc(l.name || '')}" aria-label="Levier"></td>
      <td><input class="i num" data-f="capacity_gain" type="number" step="1" value="${esc(l.capacity_gain ?? '')}" aria-label="Gain de capacité"></td>
      <td><input class="i" data-f="owner_function" maxlength="80" value="${esc(l.owner_function || '')}" aria-label="Fonction qui l'active"></td>
      <td><select class="i" data-f="min_state" aria-label="État minimal">${Object.entries(STATES).map(([k, n]) => `<option value="${k}" ${k === (l.min_state || 'C') ? 'selected' : ''}>${k} · ${n}</option>`).join('')}</select></td>
      <td><div class="row"><button class="btn small ok" data-save>${l.id ? 'Enregistrer' : 'Ajouter'}</button>${l.id ? '<button class="btn small" data-del>Supprimer</button>' : ''}</div></td></tr>`;
    $('#body').innerHTML = `<div class="card"><h2>Catalogue des leviers</h2>
      <p class="hint">Gain de capacité : appels traités en plus par demi-heure, indicatif (il alimente la projection du KPI). État minimal : le levier n'est proposé qu'à partir de cet état. Un levier déjà utilisé dans un dossier ne peut pas être supprimé.</p>
      <div class="scroll"><table class="t ed"><thead><tr><th>Code</th><th>Levier</th><th>Gain / 30 min</th><th>Activé par</th><th>À partir de</th><th></th></tr></thead>
      <tbody>${S.levers.map(row).join('')}${row({})}</tbody></table></div></div>`;
    $('#body').querySelector('tbody').onclick = async ev => {
      const b = ev.target.closest('button'); if (!b) return;
      const tr = b.closest('tr'), id = tr.dataset.id, v = f => tr.querySelector(`[data-f=${f}]`).value.trim();
      if (b.hasAttribute('data-del')) {
        if (b.dataset.confirm !== '1') { b.dataset.confirm = '1'; b.textContent = 'Confirmer'; b.classList.add('bad'); return; }
        return act(b, async () => {
          const used = await A.rest(`ops_case_levers?select=case_id&lever_id=eq.${q(id)}&limit=1`);
          if (used.length) throw new Error('Ce levier a servi dans un dossier : il reste au catalogue pour l\'historique.');
          await A.rest(`ops_lever_catalog?id=eq.${q(id)}`, { method: 'DELETE' });
        }, 'Levier supprimé.');
      }
      const body = { code: v('code').toUpperCase(), name: v('name'), capacity_gain: v('capacity_gain') === '' ? null : Number(v('capacity_gain')),
        owner_function: v('owner_function') || null, min_state: v('min_state') };
      if (!body.code || !body.name) return msg('Code et libellé obligatoires.');
      act(b, () => id ? A.rest(`ops_lever_catalog?id=eq.${q(id)}`, { method: 'PATCH', body })
        : A.rest('ops_lever_catalog', { method: 'POST', body: Object.assign({ org_id: S.org.id }, body) }), 'Levier enregistré.');
    };
  }

  /* ------------------------------------------------ RACI */
  function renderRaci() {
    const st = S.raciState, get = (step) => S.raci.find(r => r.state === st && r.step === step) || {};
    const funcs = [...new Set(S.members.map(m => m.function).filter(Boolean))];
    $('#body').innerHTML = `<div class="card"><h2>Matrice de responsabilités</h2>
      <p class="hint">Qui exécute (R), qui valide (A), qui est consulté (C) et qui est informé (I), à chaque étape du workflow et pour chaque état : les autorités changent avec la gravité. Saisir des fonctions, pas des noms de personnes.</p>
      <div class="seg" id="raci-st" style="margin-bottom:10px">${Object.entries(STATES).map(([k, n]) => `<button data-st="${k}" aria-pressed="${k === st}">${k} · ${n}</button>`).join('')}</div>
      <datalist id="funcs">${funcs.map(f => `<option value="${esc(f)}">`).join('')}</datalist>
      <div class="scroll"><table class="t ed"><thead><tr><th>Étape</th><th>R · exécute</th><th>A · valide</th><th>C · consulté</th><th>I · informé</th></tr></thead><tbody>
      ${STEPS.map((n, i) => { const r = get(i + 1); return `<tr data-step="${i + 1}"><td><strong>${i + 1}. ${esc(n)}</strong></td>${['r', 'a', 'c', 'i'].map(k => `<td><input class="i" list="funcs" data-k="${k}" maxlength="160" value="${esc(r[k] || '')}" aria-label="${k.toUpperCase()} étape ${i + 1}"></td>`).join('')}</tr>`; }).join('')}
      </tbody></table></div><div class="row" style="margin-top:10px"><button class="btn primary" id="raci-save">Enregistrer l'état ${st}</button>
      <button class="btn small" id="raci-fill">Recopier la ligne 1 sur les étapes vides</button></div></div>`;
    $('#raci-st').onclick = ev => { const b = ev.target.closest('[data-st]'); if (b) { S.raciState = b.dataset.st; renderRaci(); } };
    $('#raci-fill').onclick = () => {
      const first = [...document.querySelectorAll('tr[data-step="1"] [data-k]')];
      document.querySelectorAll('tr[data-step] [data-k]').forEach(x => { if (!x.value) x.value = first.find(f => f.dataset.k === x.dataset.k).value; });
    };
    $('#raci-save').onclick = ev => {
      const rows = [...document.querySelectorAll('tr[data-step]')].map(tr => Object.assign({ org_id: S.org.id, state: st, step: +tr.dataset.step },
        Object.fromEntries([...tr.querySelectorAll('[data-k]')].map(x => [x.dataset.k, x.value.trim() || null]))));
      act(ev.target, () => A.rest('ops_raci?on_conflict=org_id,state,step', { method: 'POST', body: rows, headers: { Prefer: 'resolution=merge-duplicates,return=minimal' } }), `RACI de l'état ${st} enregistrée.`);
    };
  }

  /* ------------------------------------------------ KPI */
  function parseNum(x) { if (x == null || String(x).trim() === '') return null; const n = Number(String(x).replace('%', '').replace(/\s/g, '').replace(',', '.')); return Number.isFinite(n) ? n : NaN; }
  function parseWhen(x) {
    const s = String(x || '').trim();
    let m = s.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})[ T](\d{1,2})[:h](\d{2})$/);
    if (m) return new Date(+m[3], +m[2] - 1, +m[1], +m[4], +m[5]);
    m = s.match(/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::\d{2})?$/);
    if (m) return new Date(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]);   // heure locale du navigateur
    const d = new Date(s); return isNaN(d) ? null : d;                 // ISO avec fuseau (Z, +01:00)
  }
  function parseCsv(text) {
    const lines = text.replace(/^﻿/, '').split(/\r?\n/).filter(l => l.trim());
    if (!lines.length) return { rows: [], errors: ['Fichier vide.'] };
    const sep = (lines[0].match(/;/g) || []).length >= (lines[0].match(/,/g) || []).length ? ';' : ',';
    const head = lines[0].split(sep).map(h => h.trim().toLowerCase());
    const missing = ['plateau', 'debut'].filter(c => !head.includes(c));
    if (missing.length) return { rows: [], errors: [`Colonnes obligatoires absentes : ${missing.join(', ')}. En-tête attendu : ${KPI_COLS.join(sep)}`] };
    const byCode = Object.fromEntries(S.desks.map(d => [d.code.toUpperCase(), d]));
    const rows = lines.slice(1).map((l, i) => {
      const c = Object.fromEntries(l.split(sep).map((v, j) => [head[j], v.trim()]));
      const desk = byCode[(c.plateau || '').toUpperCase()], at = parseWhen(c.debut), err = [];
      if (!desk) err.push(`plateau « ${c.plateau || ''} » inconnu`);
      if (!at) err.push('date illisible'); else if (at.getMinutes() % 30) err.push('la tranche doit commencer à h00 ou h30');
      const MAP = { incoming: 'recus', handled: 'traites', capacity: 'capacite', answer_rate: 'taux_reponse', avg_wait_s: 'attente_moy_s', abandon_rate: 'taux_abandon', backlog: 'file' };
      const rec = Object.fromEntries(Object.entries(MAP).map(([k, col]) => [k, parseNum(c[col])]));
      Object.entries(rec).forEach(([k, v]) => { if (Number.isNaN(v)) { err.push(`${MAP[k]} : « ${c[MAP[k]]} » n'est pas un nombre`); rec[k] = null; } });
      ['incoming', 'handled', 'capacity', 'avg_wait_s', 'backlog'].forEach(k => { if (rec[k] != null && !Number.isNaN(rec[k])) rec[k] = Math.round(rec[k]); });
      return { line: i + 2, desk, at, err, rec: desk && at ? Object.assign({ org_id: S.org.id, desk_id: desk.id, at: at.toISOString(), source: 'import CSV' }, rec) : null };
    });
    return { rows, errors: [] };
  }
  function renderKpi() {
    const last = S.desks.map(d => { const pts = S.kpi.filter(p => p.desk_id === d.id); return { d, n: pts.length, p: pts[0] }; });
    const sep = ';', sample = [KPI_COLS.join(sep), `${(S.desks[0] || { code: 'HAB' }).code};01/12/2026 08:00;52;47;50;90,4;95;4,1;6`, `${(S.desks[0] || { code: 'HAB' }).code};01/12/2026 08:30;61;49;50;80,3;140;7,9;14`].join('\n');
    const P = S.kpiRows;
    $('#body').innerHTML = `<div class="card"><h2>Derniers indicateurs reçus (48 h)</h2>
      ${S.desks.length ? `<div class="scroll"><table class="t"><thead><tr><th>Plateau</th><th>Tranches</th><th>Dernière tranche</th><th>Reçus</th><th>Traités</th><th>Réponse</th><th>Source</th></tr></thead><tbody>
      ${last.map(({ d, n, p }) => `<tr><td><strong>${esc(d.code)}</strong> ${esc(d.name)}</td><td>${n}</td><td>${p ? fmt(p.at) : '—'}</td><td>${p ? esc(p.incoming ?? '—') : '—'}</td><td>${p ? esc(p.handled ?? '—') : '—'}</td><td>${p && p.answer_rate != null ? esc(p.answer_rate) + ' %' : '—'}</td><td class="hint">${p ? esc(p.source || '') : ''}</td></tr>`).join('')}</tbody></table></div>` : '<p class="hint">Créez d\'abord les plateaux.</p>'}</div>
      <div class="card"><h2>Importer un fichier CSV</h2>
      <p>Une ligne par plateau et par demi-heure, chiffres agrégés uniquement (jamais de données d'agent ou de bénéficiaire). Séparateur « ; » ou « , », décimales avec virgule ou point. Heure de début de tranche à h00 ou h30, heure de votre ordinateur si aucun fuseau n'est donné. Une tranche déjà importée est remplacée.</p>
      <label class="f">Colonnes (plateau et debut obligatoires)<textarea class="i" id="k-txt" rows="5" spellcheck="false" placeholder="${esc(sample)}"></textarea></label>
      <div class="row"><input type="file" id="k-file" accept=".csv,text/csv"><button class="btn" id="k-check">Vérifier</button>
      <a class="btn small" id="k-model" download="modele_kpi_angor.csv" href="data:text/csv;charset=utf-8,${encodeURIComponent('﻿' + sample)}">Modèle CSV</a></div>
      ${P ? `<h3>Vérification : ${P.rows.filter(r => !r.err.length).length} ligne(s) valide(s), ${P.rows.filter(r => r.err.length).length} en erreur</h3>
        ${P.errors.map(e => `<div class="msg err">${esc(e)}</div>`).join('')}
        ${P.rows.length ? `<div class="scroll"><table class="t kpi-prev"><thead><tr><th>Ligne</th><th>Plateau</th><th>Tranche</th><th>Reçus</th><th>Traités</th><th>Réponse %</th><th>Attente s</th><th>Abandon %</th><th>Contrôle</th></tr></thead><tbody>
        ${P.rows.slice(0, 50).map(r => `<tr class="${r.err.length ? 'bad' : ''}"><td>${r.line}</td><td>${esc(r.desk ? r.desk.code : '?')}</td><td>${r.at ? fmt(r.at) : '?'}</td><td>${esc(r.rec ? r.rec.incoming ?? '' : '')}</td><td>${esc(r.rec ? r.rec.handled ?? '' : '')}</td><td>${esc(r.rec ? r.rec.answer_rate ?? '' : '')}</td><td>${esc(r.rec ? r.rec.avg_wait_s ?? '' : '')}</td><td>${esc(r.rec ? r.rec.abandon_rate ?? '' : '')}</td><td>${r.err.length ? esc(r.err.join(' ; ')) : 'ok'}</td></tr>`).join('')}</tbody></table></div>${P.rows.length > 50 ? `<p class="hint">… ${P.rows.length - 50} ligne(s) de plus.</p>` : ''}` : ''}
        <div class="row" style="margin-top:10px"><button class="btn primary" id="k-go" ${P.rows.some(r => !r.err.length) ? '' : 'disabled'}>Importer les lignes valides</button></div>` : ''}</div>`;
    $('#k-file').onchange = async ev => { const f = ev.target.files[0]; if (f) { $('#k-txt').value = await f.text(); $('#k-check').click(); } };
    $('#k-check').onclick = () => { const t = $('#k-txt').value; S.kpiRows = parseCsv(t); renderKpi(); $('#k-txt').value = t; };
    if ($('#k-go')) $('#k-go').onclick = ev => {
      const recs = S.kpiRows.rows.filter(r => !r.err.length).map(r => r.rec);
      act(ev.target, async () => {
        for (let i = 0; i < recs.length; i += 500)
          await A.rest('ops_kpi_points?on_conflict=desk_id,at', { method: 'POST', body: recs.slice(i, i + 500), headers: { Prefer: 'resolution=merge-duplicates,return=minimal' } });
        S.kpiRows = null;
      }, `${recs.length} tranche(s) importée(s).`);
    };
  }

  /* ------------------------------------------------ démarrage */
  async function start() {
    if (!A || !A.enabled) { main.innerHTML = '<div class="card"><h2>Comptes pas encore activés</h2><p>Voir le guide de mise en ligne, partie H, puis doc/COORDINATION.md.</p></div>'; return; }
    if (!A.session) { location.href = 'compte.html'; return; }
    try { S.me = await A.profile(); } catch (e) { S.me = null; }
    if (!S.me || S.me.status !== 'approved') { main.innerHTML = '<div class="card"><h2>Accès réservé</h2><p>Votre compte doit être validé.</p><a class="btn" href="compte.html">Mon compte</a></div>'; return; }
    const h = location.hash.slice(1); if (TABS[h]) S.tab = h;
    try { await loadOrgs(); await loadOrg(); render(); }
    catch (e) {
      const notInstalled = /ops_|relation|schema cache|function/i.test(e.raw || e.message);
      main.innerHTML = `<div class="card"><h2>${notInstalled ? 'Base de coordination absente' : 'Erreur'}</h2><div class="msg err">${esc(e.message)}</div>${notInstalled ? '<p>Exécuter <code>supabase/coordination.sql</code> dans Supabase (doc/COORDINATION.md).</p>' : ''}</div>`;
    }
  }
  start();
})();
