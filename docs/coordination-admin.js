/* Angor Coordination – back-office des opérations (v0.33) : organisation, membres et rôles, plateaux et seuils,
   catalogue de leviers, RACI par état, scénarios d'indicateurs faibles (anticipation). Tables et droits : supabase/coordination.sql.
   v0.125 : leviers, RACI et scénarios réunis dans un seul onglet ; l'import des KPI des plateaux est passé dans la
   Coordination (onglet Rapports & Analytics, docs/coordination-kpi-import.js).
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
  const TAB_HELP = {   // v0.133
    org: 'Nom, numérotation des dossiers, pays suivis, anticipation automatique et liste de diffusion générale.',
    members: 'Qui a accès à la Coordination, avec quel rôle, quelle fonction et quels plateaux.',
    desks: 'Vos plateaux : qui reçoit leurs alertes, quels risques ils suivent, sur quelles zones, avec quels seuils.',
    dispositif: 'Les scénarios qui prévoient les pics d\'appels, les leviers d\'action et qui fait quoi à chaque niveau d\'alerte.' };
  const TABS = { org: 'Organisation & e-mails', members: 'Équipe & droits', desks: 'Plateaux & destinataires', dispositif: 'Scénarios & plan de réponse' };   // v0.133
  const OLD_TABS = { levers: 'dispositif', raci: 'dispositif', patterns: 'dispositif' };   // anciens liens (avant v0.125)
  const parseWhen = x => window.AngorKpiImport.parseWhen(x);
  const MAIL = /^[^@\s<>"',;]+@[^@\s<>"',;]+\.[A-Za-z]{2,}$/;
  const emails = txt => [...new Set(String(txt || '').split(/[\s,;]+/).map(x => x.trim().toLowerCase()).filter(x => MAIL.test(x)))].slice(0, 50);
  const S = { me: null, orgs: [], org: null, tab: 'org', members: [], desks: [], levers: [], raci: [], patterns: [], learned: [], raciState: 'C' };
  const store = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } };
  const q = (v) => encodeURIComponent(v);

  function msg(text, kind) { const el = $('#m'); if (el) el.innerHTML = text ? `<div class="msg ${kind || 'err'}">${esc(text)}</div>` : ''; }
  async function act(btn, fn, ok) {
    if (btn) btn.disabled = true;
    const y = window.scrollY;   // v0.125 : onglets plus longs, on garde la position après l'enregistrement
    try { await fn(); await loadOrg(); render(); window.scrollTo(0, y); if (ok) msg(ok, 'ok'); }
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
    [S.members, S.desks, S.levers, S.raci, S.orgs] = await Promise.all([
      A.rpc('ops_member_list', { p_org: S.org.id }),
      A.rest(`ops_desks?select=*&org_id=eq.${o}&order=code`),
      A.rest(`ops_lever_catalog?select=*&org_id=eq.${o}&order=min_state,code`),
      A.rest(`ops_raci?select=*&org_id=eq.${o}`),
      A.rest('ops_orgs?select=*&order=name').then(all => all.filter(x => S.orgs.some(y => y.id === x.id)))]);
    const since90 = new Date(Date.now() - 90 * 86400000).toISOString();
    let measured;
    [S.patterns, S.learned, measured] = await Promise.all([A.rest(`ops_patterns?select=*&org_id=eq.${o}&order=code`).catch(() => []),
      A.rpc('ops_learned_impacts', { p_org: S.org.id }).catch(() => []),
      A.rest(`ops_signals?select=family,evidence&org_id=eq.${o}&nature=eq.prevision&source=like.Anticipation*&created_at=gte.${q(since90)}&limit=500`).catch(() => [])]);
    // v0.73 : hausses mesurées par le bilan des anticipations, ajoutées à celles des dossiers
    if (window.AngorAnticipation) S.learned = window.AngorAnticipation.mergeLearned(S.learned, measured, S.desks);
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
      <p class="tab-help">${esc(TAB_HELP[S.tab] || '')}</p>
      <div id="m"></div><div id="body"></div>`;
    main.querySelector('.tabs').onclick = ev => { const b = ev.target.closest('[data-tab]'); if (b) { S.tab = b.dataset.tab; history.replaceState(null, '', '#' + S.tab); render(); } };
    if ($('#org')) $('#org').onchange = async ev => { S.org = S.orgs.find(o => o.id === ev.target.value); store('angor-ops-org', S.org.id); await loadOrg(); render(); };
    if ($('#new-org')) $('#new-org').onclick = () => { S.org = null; renderNoOrg(true); };
    ({ org: renderOrg, members: renderMembers, desks: renderDesks, dispositif: renderDispositif })[S.tab]();
  }
  function renderNoOrg(creating) {
    if (S.me.role !== 'admin') {
      main.innerHTML = '<div class="card"><h2>Accès réservé</h2><p>Ces réglages sont réservés aux administrateurs des opérations d\'une organisation. Demandez à votre administrateur de vous nommer.</p><a class="btn" href="compte.html">Mon compte</a></div>';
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
  // v0.89 : état de l'e-mail d'essai (demandé par ce bouton, envoyé par le robot qui note le résultat dans les réglages)
  function testStatus(st) {
    const fmt = v => new Date(v).toLocaleString('fr-FR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
    const req = st.test_email_at, done = st.test_email_done_at;
    if (req && (!done || Date.parse(done) < Date.parse(req))) return Date.now() - Date.parse(req) > 864e5 ? `Essai du ${fmt(req)} non traité : le robot ne tourne pas ? Redemandez-le.` : `Essai demandé le ${fmt(req)} : envoi au prochain passage du robot.`;
    return done ? `Dernier essai le ${fmt(done)} : ${st.test_email_result || 'résultat inconnu'}.` : '';
  }
  // v0.91 : liens de lecture seule des « KPI alertes » (kpi.html?t=…), créés et révoqués ici ; jeton montré une seule fois
  async function loadShares() {
    const box = $('#sh-list'); if (!box) return;
    let rows;
    try { rows = await A.rest(`ops_kpi_shares?select=id,label,created_at,revoked_at,last_seen_at,views&org_id=eq.${q(S.org.id)}&order=created_at.desc`); }
    catch (e) { box.textContent = /ops_kpi_shares|relation|schema cache/i.test(e.raw || e.message) ? 'Relancez supabase/coordination.sql dans Supabase pour activer les liens de partage.' : e.message; return; }
    const day = v => new Date(v).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' });
    box.innerHTML = rows.length ? `<div class="scroll"><table class="t"><thead><tr><th>Lien</th><th>Créé</th><th>Consultations</th><th>État</th><th></th></tr></thead><tbody>${rows.map(r => `<tr>
      <td>${esc(r.label)}</td><td>${day(r.created_at)}</td><td>${r.views}${r.last_seen_at ? ` <span class="hint">(dernière le ${day(r.last_seen_at)})</span>` : ''}</td>
      <td>${r.revoked_at ? `révoqué le ${day(r.revoked_at)}` : 'actif'}</td><td>${r.revoked_at ? '' : `<button class="btn small" data-revoke="${esc(r.id)}">Révoquer</button>`}</td></tr>`).join('')}</tbody></table></div>`
      : 'Aucun lien pour le moment.';
  }
  function bindShares() {
    const f = $('#f-share'); if (!f) return;
    f.onsubmit = async ev => {
      ev.preventDefault();
      const btn = ev.submitter; if (btn) btn.disabled = true;
      try {
        const token = await A.rpc('ops_kpi_share_create', { p_org: S.org.id, p_label: $('#sh-label').value.trim() });
        const url = new URL('kpi.html', location.href); url.searchParams.set('t', String(token).replace(/"/g, ''));
        $('#sh-new').innerHTML = `<div class="msg ok" style="margin-top:8px">Lien créé. Copiez-le maintenant : il ne sera plus affiché.<div class="row" style="margin-top:6px"><input class="i" id="sh-url" readonly value="${esc(url.href)}" style="flex:1 1 260px"><button type="button" class="btn small" id="sh-copy">Copier</button></div></div>`;
        $('#sh-copy').onclick = async () => { const i = $('#sh-url'); try { await navigator.clipboard.writeText(i.value); $('#sh-copy').textContent = 'Copié'; } catch (e) { i.select(); $('#sh-copy').textContent = 'Faites Ctrl+C'; } };
        $('#sh-label').value = ''; loadShares();
      } catch (e) { msg(/ops_kpi_share|function|schema cache/i.test(e.raw || e.message) ? 'Relancez supabase/coordination.sql dans Supabase pour activer les liens de partage.' : e.message); }
      if (btn) btn.disabled = false;
    };
    $('#sh-list').onclick = async ev => {
      const b = ev.target.closest('[data-revoke]'); if (!b) return;
      if (b.dataset.sure !== '1') { b.dataset.sure = '1'; b.textContent = 'Confirmer la révocation'; return; }
      b.disabled = true;
      try { await A.rpc('ops_kpi_share_revoke', { p_id: b.dataset.revoke }); msg('Lien révoqué : il ne fonctionne plus.', 'ok'); } catch (e) { msg(e.message); }
      loadShares();
    };
    loadShares();
  }
  function renderOrg() {
    const st = S.org.settings || {};
    $('#body').innerHTML = `<div class="card"><h2>Organisation</h2><form id="f-o">
      <div class="grid2"><label class="f">Nom<input class="i" id="o-name" required maxlength="120" value="${esc(S.org.name)}"></label>
      <label class="f">Préfixe des dossiers<input class="i" id="o-prefix" required pattern="[A-Z]{2,8}" value="${esc(S.org.case_prefix)}"><span class="hint">Les dossiers seront numérotés ${esc(S.org.case_prefix)}-${new Date().getFullYear()}-001, -002…</span></label></div>
      <label class="f">Familles de perturbations (une par ligne)<textarea class="i" id="o-fam" rows="5" placeholder="Demande · météo&#10;Capacité · panne téléphonie">${esc((st.families || []).join('\n'))}</textarea></label>
      <div class="grid2"><label class="f">Pays suivis dans la veille Angor (codes ISO séparés par des espaces)<input class="i" id="o-countries" maxlength="200" value="${esc((st.watch_countries || ['FR']).join(' '))}" placeholder="FR BE CH"></label>
      <label class="f">Gravité minimale des événements proposés<select class="i" id="o-sev">${[1, 2, 3, 4].map(n => `<option value="${n}" ${n === (st.watch_min_severity || 2) ? 'selected' : ''}>${n} · ${(window.AngorTr || (x => x))(['faible', 'modérée', 'élevée', 'critique'][n - 1])} ${(window.AngorTr || (x => x))('et plus')}</option>`).join('')}</select></label></div>
      <div class="card" style="background:var(--bg);margin:8px 0"><label class="desks" style="font-weight:600"><input type="checkbox" id="o-auto" ${st.auto_anticipation ? 'checked' : ''}> Anticipation automatique</label>
        <p class="hint" style="margin:4px 0">Toutes les 30 minutes, le robot d'Angor évalue les scénarios (Réglages, onglet Scénarios & plan de réponse). En cas de pré-alerte, il crée un signal d'anticipation (état B, une seule fois par scénario et par horizon) et l'envoie par e-mail aux listes ci-dessous. Rien n'est créé tant que la case n'est pas cochée.</p>
        <label class="f" style="margin:0">Liste de diffusion générale (une adresse par ligne)<textarea class="i" id="o-mails" rows="3" placeholder="cellule.crise@exemple.fr">${esc((st.alert_emails || []).join('\n'))}</textarea></label>
        <label class="f" style="max-width:320px">Langue des e-mails<select class="i" id="o-lang"><option value="fr" ${st.alert_lang !== 'en' ? 'selected' : ''}>Français</option><option value="en" ${st.alert_lang === 'en' ? 'selected' : ''}>English</option></select></label>
        <p class="hint" style="margin:4px 0">Reçoit toutes les pré-alertes. Chaque plateau peut avoir sa propre liste, limitée à ses types de risque et à ses zones.</p>
        <p class="hint" style="margin:4px 0">Les listes, types de risque et zones de chaque plateau se règlent dans l'onglet Plateaux & destinataires (bouton « Paramétrer »).</p>
        <p class="hint" style="margin:6px 0 0">Chaque e-mail porte trois boutons de retour (« Utile, on a agi », « Déjà su », « Pas pertinent ») et l'impact constaté, sans connexion. Les retours sont enregistrés par plateau, jamais par personne, et alimentent le bilan des anticipations. Adresses professionnelles uniquement ; elles ne servent qu'à ces envois.</p>
        <p class="hint" id="o-mails-msg" style="margin:4px 0 0"></p>
        <div class="row" style="margin-top:8px;align-items:center"><button type="button" class="btn" id="o-test">Envoyer un e-mail d'essai</button>
          <span class="hint" id="o-test-st">${esc(testStatus(st))}</span></div>
        <p class="hint" style="margin:4px 0 0">Le robot envoie au prochain passage (30 minutes au plus) un e-mail marqué ESSAI à chaque liste enregistrée, avec de vrais boutons de retour. Les retours d'essai ne comptent pas dans le bilan. Enregistrez d'abord vos listes.</p></div>
      <label class="f">Rappel affiché en tête du fil de discussion<input class="i" id="o-notice" maxlength="300" value="${esc(st.chat_notice || 'Pas de données personnelles de bénéficiaires dans le fil : seulement des faits opérationnels.')}"></label>
      <div class="row"><button class="btn primary">Enregistrer</button></div></form></div>
      <div class="card" id="kpi-share"><h2>Partager les rapports hors Angor</h2>
        <p class="hint">Un lien de lecture seule vers les « Rapports & Analytics », pour une personne sans compte Angor (direction, client, partenaire). Il montre seulement les compteurs : pas de titre de signal, de commentaire, d'adresse ni de nom. Le lien n'apparaît qu'une fois, à sa création : copiez-le aussitôt. Vous pouvez le révoquer à tout moment.</p>
        <form id="f-share" class="row" style="align-items:flex-end"><label class="f" style="margin:0;flex:1 1 220px">Nom du lien (pour vous y retrouver)<input class="i" id="sh-label" maxlength="80" required placeholder="Ex. Direction, Client X"></label>
          <button class="btn primary">Créer un lien</button></form>
        <div id="sh-new"></div><div id="sh-list" class="hint" style="margin-top:8px">Chargement des liens…</div></div>
      <div class="card"><h2>Paramétrage type</h2><p>Charge les plateaux (Habitation, Dépannage automobile, Travel management), les 6 leviers et la RACI des états C, D et E de la maquette validée. Rien n'est remplacé : seules les rubriques encore vides sont remplies.</p>
      <button class="btn" id="seed">Charger le paramétrage type</button></div>`;
    $('#f-o').onsubmit = ev => {
      ev.preventDefault();
      const fam = $('#o-fam').value.split('\n').map(s => s.trim()).filter(Boolean);
      const countries = $('#o-countries').value.toUpperCase().split(/[\s,;]+/).filter(c => /^[A-Z]{2}$/.test(c));
      const settings = Object.assign({}, st, { families: fam, chat_notice: $('#o-notice').value.trim(), watch_countries: countries.length ? countries : ['FR'], watch_min_severity: +$('#o-sev').value,
        auto_anticipation: $('#o-auto').checked, alert_emails: emails($('#o-mails').value), alert_lang: $('#o-lang').value });   // listes des plateaux : fenêtre Plateau (v0.126)
      const bad = [...document.querySelectorAll('#o-mails')].reduce((n, t) => n + t.value.split(/[\s,;]+/).filter(x => x && !MAIL.test(x)).length, 0);
      $('#o-mails-msg').textContent = bad ? `${bad} adresse(s) non valable(s) ignorée(s).` : '';
      act(ev.submitter, () => A.rest(`ops_orgs?id=eq.${q(S.org.id)}`, { method: 'PATCH', body: { name: $('#o-name').value.trim(), case_prefix: $('#o-prefix').value.trim().toUpperCase(), settings } }), 'Enregistré.');
    };
    $('#o-test').onclick = ev => act(ev.target, () => A.rest(`ops_orgs?id=eq.${q(S.org.id)}`, { method: 'PATCH',
      body: { settings: Object.assign({}, S.org.settings || {}, { test_email_at: new Date().toISOString() }) } }),
      'Essai demandé : le robot l\'enverra à son prochain passage (30 minutes au plus). Rechargez la page ensuite pour voir le résultat.');
    bindShares();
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

  /* ------------------------------------------------ plateaux (v0.126) : liste + fenêtre de paramétrage
     Chaque plateau a son profil d'alerte, rangé dans les réglages de l'organisation (settings.desk_alerts, par id du
     plateau) : adresses e-mail, types de risque retenus (scénarios ; aucun coché = ceux qui annoncent un impact sur ce
     plateau), régions et pays couverts (aucun = partout). settings.desk_emails reste écrit en miroir (robot d'avant la
     v0.127). Le robot n'envoie à un plateau que les pré-alertes qui correspondent à son profil (veille/coordination.py).
     v0.131 : ensembles de risques réutilisables (settings.risk_sets = [{id, name, note, patterns}]) ; un plateau suit
     soit automatiquement les risques qui annoncent un impact sur lui, soit des ensembles (desk_alerts[id].sets) et/ou des
     risques choisis un par un (desk_alerts[id].patterns) ; le robot prend l'union des deux. */
  const EN = () => window.AngorLang === 'en';
  const Z = () => window.AngorZones || { regions: [], countries: {} };
  const regionName = id => { const r = Z().regions.find(x => x.id === id); return r ? (EN() ? r.en : r.fr) : id; };
  const countryName = c => { const n = Z().countries[c]; return n ? n[EN() ? 1 : 0] : c; };
  function deskProfile(id) {
    const st = S.org.settings || {}, p = (st.desk_alerts || {})[id] || {};
    return { emails: p.emails || (st.desk_emails || {})[id] || [], patterns: p.patterns || [], sets: p.sets || [], regions: p.regions || [], countries: p.countries || [], lang: p.lang || '' };
  }
  const riskSets = () => (S.org.settings || {}).risk_sets || [];
  const patName = c => (S.patterns.find(x => x.code === c) || {}).name || c;
  // ensembles types proposés au départ (seuls les risques présents dans le catalogue de l'organisation sont gardés)
  const STARTER_SETS = [
    { name: 'Météo et climat', note: 'Tempête, crue, neige et verglas, canicule, feux de végétation, et leurs chaînes de risque.', patterns: ['TEMPETE', 'CRUE', 'FROID', 'CHALEUR', 'TEMPETE_HAB', 'VERGLAS_AUTO', 'FEU_HAB', 'CRUE_HAB', 'CANICULE_SANTE'] },
    { name: 'Mobilité et voyage', note: 'Grands départs, grèves des transports, crise à l\'étranger, aéroport dégradé.', patterns: ['DEPARTS', 'GREVE', 'ETRANGER', 'AEROPORT_TRAV'] },
    { name: 'Mouvements sociaux', note: 'Grèves des transports et des prestataires.', patterns: ['GREVE', 'CAPA_PRESTA'] },
    { name: 'Continuité de nos moyens', note: 'Prestataires défaillants, panne téléphonie ou informatique, épidémie chez les agents.', patterns: ['CAPA_PRESTA', 'CAPA_TEL', 'CAPA_SANTE'] }];
  // catalogue type des risques (scénarios) : même chargement que l'onglet Scénarios & plan de réponse
  async function seedCatalog() {
    const D = (window.AngorAnticipation || {}).DEFAULT_PATTERNS || [];
    const fams = [...new Set([...(((S.org.settings || {}).families) || []), ...D.map(p => p.family)])];
    await A.rest('ops_patterns?on_conflict=org_id,code', { method: 'POST', body: D.map(p => Object.assign({ org_id: S.org.id }, p)), headers: { Prefer: 'resolution=ignore-duplicates,return=minimal' } });
    await A.rest(`ops_orgs?id=eq.${q(S.org.id)}`, { method: 'PATCH', body: { settings: Object.assign({}, S.org.settings || {}, { families: fams }) } });
  }
  async function saveSettings(st) { await A.rest(`ops_orgs?id=eq.${q(S.org.id)}`, { method: 'PATCH', body: { settings: st } }); }
  const newSetId = () => 'rs_' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  const PGROUP = p => p.effect === 'capacite' ? 'capa' : (p.indicators || []).some(i => i.source === 'chain') ? 'chain' : 'demande';
  const PGROUPS = { demande: 'Hausse de la demande', capa: 'Baisse de nos moyens', chain: 'Chaînes de risque (conditions réunies au même lieu)' };
  function zonesTxt(p) {
    const parts = [...p.regions.map(regionName), ...p.countries.map(countryName)];
    return parts.length ? (parts.length > 4 ? parts.slice(0, 4).join(', ') + ` +${parts.length - 4}` : parts.join(', ')) : 'Partout';
  }
  function risksTxt(p) {
    if (!p.patterns.length && !p.sets.length) return 'Automatique (impact annoncé)';
    const sets = p.sets.map(id => (riskSets().find(x => x.id === id) || {}).name).filter(Boolean);
    const names = [...sets, ...p.patterns.map(patName)];
    return names.length > 3 ? names.slice(0, 3).join(', ') + ` +${names.length - 3}` : names.join(', ');
  }
  // les trois menus de risques (demande, capacité, chaînes), réutilisés par la fenêtre Plateau et la fenêtre Ensemble
  function riskMenus(prefix, chosen) {
    const pats = S.patterns.filter(x => x.active !== false);
    const groups = Object.keys(PGROUPS).map(g => [g, pats.filter(x => PGROUP(x) === g)]).filter(([, xs]) => xs.length);
    return { groups, html: groups.map(([g, xs]) => multi(prefix + g, PGROUPS[g], xs.map(x => [x.code, x.name, x.code]), chosen, false)).join(''),
      bind: root => groups.forEach(([g]) => bindMulti(root, prefix + g, 'aucun')), read: root => groups.flatMap(([g]) => checked(root, prefix + g)) };
  }
  const EMPTY_CATALOG = `<div class="msg">Le catalogue des risques de l'organisation est vide. <button type="button" class="btn small" data-seed>Charger le catalogue type</button>
    <span class="hint">16 risques : tempête, crue, neige, canicule, grands départs, grèves, crise à l'étranger, défaillances de nos moyens, chaînes de risque.</span></div>`;
  function renderDesks() {
    $('#body').innerHTML = `<div class="card"><div class="orgbar"><h2 style="margin:0">Plateaux et ce qu'ils reçoivent</h2><button class="btn primary" id="d-add">+ Ajouter un plateau</button></div>
      <p class="hint">Chaque plateau reçoit par e-mail les pré-alertes qui le concernent : vous choisissez ses adresses, ses risques suivis et ses zones dans sa fenêtre de paramétrage. Un plateau n'est jamais supprimé, pour garder son historique : décochez « actif ».</p>
      ${S.desks.length ? `<div class="scroll"><table class="t"><thead><tr><th>Plateau</th><th>E-mails</th><th>Risques suivis</th><th>Zones</th><th>Capacité / 30 min</th><th>État</th><th></th></tr></thead><tbody>
      ${S.desks.map(d => { const p = deskProfile(d.id); return `<tr><td><strong>${esc(d.code)}</strong> · ${esc(d.name)}</td>
        <td>${p.emails.length ? `${p.emails.length} adresse(s)${p.lang === 'en' ? ' · EN' : ''}` : '<span class="hint">aucune</span>'}</td><td>${esc(risksTxt(p))}</td><td>${esc(zonesTxt(p))}</td>
        <td>${esc(d.base_capacity ?? '—')}</td><td>${d.active !== false ? 'actif' : '<span class="hint">inactif</span>'}</td>
        <td><button class="btn small" data-edit="${esc(d.id)}">Paramétrer</button></td></tr>`; }).join('')}</tbody></table></div>`
      : '<p class="empty">Aucun plateau. Ajoutez-en un, ou chargez le paramétrage type (onglet Organisation & e-mails).</p>'}</div>
      <div class="card"><div class="orgbar"><h2 style="margin:0">Ensembles de risques réutilisables</h2><div class="row" style="margin:0">
        ${riskSets().length ? '' : '<button class="btn" id="rs-seed">Créer les ensembles types</button>'}<button class="btn primary" id="rs-add">+ Créer un ensemble</button></div></div>
      <p class="hint">Un ensemble regroupe plusieurs risques sous un nom (ex. « Météo et climat ») : vous l'attribuez ensuite à autant de plateaux que vous voulez, quelle que soit leur zone. Modifier un ensemble met à jour tous les plateaux qui l'utilisent.</p>
      ${riskSets().length ? `<div class="scroll"><table class="t"><thead><tr><th>Ensemble</th><th>Risques</th><th>Plateaux</th><th></th></tr></thead><tbody>
      ${riskSets().map(rs => { const used = S.desks.filter(d => deskProfile(d.id).sets.includes(rs.id)); return `<tr><td><strong>${esc(rs.name)}</strong>${rs.note ? `<div class="hint">${esc(rs.note)}</div>` : ''}</td>
        <td>${esc(rs.patterns.map(patName).join(', ') || '—')}</td><td>${used.length ? esc(used.map(d => d.code).join(', ')) : '<span class="hint">aucun</span>'}</td>
        <td><button class="btn small" data-set="${esc(rs.id)}">Modifier</button></td></tr>`; }).join('')}</tbody></table></div>` : '<p class="empty">Aucun ensemble pour l\'instant.</p>'}</div>`;
    $('#d-add').onclick = () => deskDialog(null);
    $('#rs-add').onclick = () => setDialog(null);
    $('#body').querySelectorAll('[data-set]').forEach(b => { b.onclick = () => setDialog(riskSets().find(x => x.id === b.dataset.set)); });
    if ($('#rs-seed')) $('#rs-seed').onclick = ev => act(ev.target, async () => {
      if (!S.patterns.length) { await seedCatalog(); await loadOrg(); }
      const have = new Set(S.patterns.map(x => x.code));
      const sets = STARTER_SETS.map(x => Object.assign({}, x, { id: newSetId(), patterns: x.patterns.filter(c => have.has(c)) })).filter(x => x.patterns.length);
      await saveSettings(Object.assign({}, S.org.settings || {}, { risk_sets: sets }));
    }, 'Ensembles types créés : attribuez-les à vos plateaux (bouton « Paramétrer »).');
    $('#body').querySelectorAll('[data-edit]').forEach(b => { b.onclick = () => deskDialog(S.desks.find(d => d.id === b.dataset.edit)); });
  }
  // menu déroulant à choix multiples, avec recherche : <details> natif (clavier, lecteur d'écran)
  function multi(id, label, options, chosen, search) {
    const sel = new Set(chosen);
    return `<details class="ms" id="${id}"><summary><span class="ms-l">${esc(label)}</span><span class="ms-v" data-sum></span></summary><div class="ms-p">
      ${search ? `<input class="i ms-q" type="search" placeholder="Rechercher…" aria-label="Rechercher">` : ''}
      <div class="ms-list">${options.map(([v, l, sub]) => `<label data-txt="${esc((l + ' ' + v).toLowerCase())}"><input type="checkbox" value="${esc(v)}" ${sel.has(v) ? 'checked' : ''}> <span>${esc(l)}</span>${sub ? ` <span class="hint">${esc(sub)}</span>` : ''}</label>`).join('')}</div></div></details>`;
  }
  function bindMulti(root, id, none) {
    const el = root.querySelector('#' + id); if (!el) return;
    const sum = () => { const v = [...el.querySelectorAll('input[type=checkbox]:checked')].map(x => x.nextElementSibling.textContent);
      el.querySelector('[data-sum]').textContent = v.length ? (v.length > 3 ? v.slice(0, 3).join(', ') + ` +${v.length - 3}` : v.join(', ')) : (window.AngorTr || (x => x))(none); };
    el.addEventListener('change', sum); sum();
    const qi = el.querySelector('.ms-q');
    if (qi) qi.oninput = () => { const t = qi.value.trim().toLowerCase(); el.querySelectorAll('.ms-list label').forEach(l => { l.hidden = !!t && !(' ' + l.dataset.txt).includes(' ' + t); }); };
  }
  const checked = (root, id) => [...root.querySelectorAll(`#${id} input[type=checkbox]:checked`)].map(x => x.value);
  function deskDialog(d) {
    d = d || { active: true, thresholds: {} };
    const p = d.id ? deskProfile(d.id) : { emails: [], patterns: [], regions: [], countries: [], lang: '' }, t = d.thresholds || {};
    const RM = riskMenus('dk-p-', p.patterns), auto = !p.patterns.length && !p.sets.length;
    const dlg = document.createElement('dialog'); dlg.className = 'dlg'; dlg.setAttribute('aria-labelledby', 'dlg-t');
    dlg.innerHTML = `<form method="dialog" id="f-desk"><div class="dlg-h"><h2 id="dlg-t">${d.id ? `Plateau ${esc(d.code)}` : 'Nouveau plateau'}</h2><button type="button" class="btn small" data-close aria-label="Fermer">✕</button></div>
      <div class="dlg-b">
        <div class="grid2"><label class="f">Nom du plateau<input class="i" id="dk-name" required maxlength="80" value="${esc(d.name || '')}" placeholder="Ex. Habitation Sud-Ouest"></label>
          <label class="f">Code (2 à 12 caractères)<input class="i" id="dk-code" required maxlength="12" pattern="[A-Za-z0-9_\\-]{2,12}" value="${esc(d.code || '')}" placeholder="HAB"></label></div>
        <label class="desks"><input type="checkbox" id="dk-active" ${d.active !== false ? 'checked' : ''}> Plateau actif</label>
        <h3>Qui reçoit les pré-alertes</h3>
        <div class="dk-mails"><label class="f">Adresses e-mail (une par ligne)<textarea class="i" id="dk-mails" rows="3" placeholder="plateau@exemple.fr">${esc(p.emails.join('\n'))}</textarea></label>
          <label class="f">Langue des e-mails<select class="i" id="dk-lang"><option value="">Comme la liste générale</option><option value="fr" ${p.lang === 'fr' ? 'selected' : ''}>Français</option><option value="en" ${p.lang === 'en' ? 'selected' : ''}>English</option></select></label></div>
        <p class="hint" style="margin:0">Adresses professionnelles uniquement. La liste générale (onglet Organisation & e-mails) reçoit déjà toutes les pré-alertes : une adresse présente dans les deux ne reçoit qu'un e-mail.</p>
        <h3>Risques suivis par ce plateau</h3>
        <div class="dk-mode" role="radiogroup" aria-label="Risques suivis">
          <label><input type="radio" name="dk-mode" value="auto" ${auto ? 'checked' : ''}> <span><strong>Automatique</strong><br><span class="hint">les risques dont la pré-alerte annonce un impact sur ce plateau</span></span></label>
          <label><input type="radio" name="dk-mode" value="pick" ${auto ? '' : 'checked'}> <span><strong>Choisis</strong><br><span class="hint">des ensembles de risques et/ou des risques un par un, même sans impact annoncé</span></span></label></div>
        <div id="dk-pick" ${auto ? 'hidden' : ''}>
          ${S.patterns.length ? `${multi('dk-sets', 'Ensembles de risques', riskSets().map(rs => [rs.id, rs.name, `${rs.patterns.length} ${EN() ? 'risk(s)' : 'risque(s)'}`]), p.sets, false)}
            ${riskSets().length ? '' : '<p class="hint" style="margin:0">Aucun ensemble : créez-en dans l\'onglet Plateaux (« Ensembles de risques réutilisables »).</p>'}
            <p class="ms-sep">et/ou risques choisis un par un :</p>${RM.html}` : EMPTY_CATALOG}</div>
        <h3>Zones couvertes</h3>
        <div class="grid2">${multi('dk-reg', 'Régions', Z().regions.map(r => [r.id, EN() ? r.en : r.fr, `${r.countries.length} ${EN() ? 'countries' : 'pays'}`]), p.regions, false)}
          ${multi('dk-cty', 'Pays', Object.keys(Z().countries).map(c => [c, countryName(c), c]), p.countries, true)}</div>
        <p class="hint" style="margin:4px 0 0">Aucune zone : partout. Sinon, le plateau ne reçoit que les pré-alertes dont au moins un indice est situé dans ses zones (les indices sans lieu, comme une hausse de ses propres appels, comptent toujours). Les pays choisis ici s'ajoutent aux pays suivis de l'organisation pour l'évaluation des scénarios.</p>
        <details class="dlg-adv"${d.id ? '' : ' open'}><summary><strong>Capacité et seuils KPI du plateau</strong></summary>
          <div class="grid2"><label class="f">Capacité normale (appels traités / 30 min)<input class="i" id="dk-cap" type="number" min="0" step="1" value="${esc(d.base_capacity ?? '')}"></label>
            <label class="f">Taux de réponse minimal (%)<input class="i" id="dk-ar" type="number" min="0" max="100" value="${esc(t.answer_rate_min ?? 80)}"></label>
            <label class="f">Attente moyenne maximale (s)<input class="i" id="dk-wait" type="number" min="0" value="${esc(t.avg_wait_max_s ?? 120)}"></label>
            <label class="f">Abandon maximal (%)<input class="i" id="dk-ab" type="number" min="0" max="100" value="${esc(t.abandon_max ?? 8)}"></label></div>
          <p class="hint" style="margin:0">Les seuils déclenchent l'alerte KPI du plateau ; la capacité sert à estimer le manque d'agents face au pic annoncé.</p></details>
        <div id="dk-m"></div></div>
      <div class="dlg-f"><button type="button" class="btn" data-close>Annuler</button><button class="btn primary" id="dk-save" value="save">Enregistrer</button></div></form>`;
    document.body.appendChild(dlg);
    RM.bind(dlg); bindMulti(dlg, 'dk-sets', 'aucun');
    bindMulti(dlg, 'dk-reg', 'aucune'); bindMulti(dlg, 'dk-cty', 'aucun');
    dlg.querySelectorAll('[name=dk-mode]').forEach(r => { r.onchange = () => { dlg.querySelector('#dk-pick').hidden = dlg.querySelector('[name=dk-mode]:checked').value !== 'pick'; }; });
    const sb = dlg.querySelector('[data-seed]');
    if (sb) sb.onclick = async () => { sb.disabled = true; try { await seedCatalog(); await loadOrg(); close(); deskDialog(d); } catch (e) { sb.disabled = false; dlg.querySelector('#dk-m').innerHTML = `<div class="msg err">${esc(e.message)}</div>`; } };
    const close = () => { dlg.close(); dlg.remove(); };
    dlg.querySelectorAll('[data-close]').forEach(b => { b.onclick = close; });
    dlg.addEventListener('cancel', ev => { ev.preventDefault(); close(); });
    dlg.querySelector('#f-desk').onsubmit = async ev => {
      ev.preventDefault();
      const v = id => dlg.querySelector(id).value.trim(), num = x => x === '' ? null : Number(x), err = m => { dlg.querySelector('#dk-m').innerHTML = `<div class="msg err">${esc(m)}</div>`; };
      const code = v('#dk-code').toUpperCase(), name = v('#dk-name');
      if (!name || !/^[A-Z0-9_-]{2,12}$/.test(code)) return err('Nom et code (2 à 12 lettres ou chiffres) obligatoires.');
      if (S.desks.some(x => x.code.toUpperCase() === code && x.id !== d.id)) return err(`Le code ${code} est déjà pris par un autre plateau.`);
      const raw = dlg.querySelector('#dk-mails').value, list = emails(raw), bad = raw.split(/[\s,;]+/).filter(x => x && !MAIL.test(x));
      if (bad.length) return err(`Adresse(s) non valable(s) : ${bad.slice(0, 3).join(', ')}.`);
      const body = { code, name, active: dlg.querySelector('#dk-active').checked, base_capacity: num(v('#dk-cap')),
        thresholds: Object.assign({}, t, { answer_rate_min: num(v('#dk-ar')), avg_wait_max_s: num(v('#dk-wait')), abandon_max: num(v('#dk-ab')) }) };
      const pick = dlg.querySelector('[name=dk-mode]:checked').value === 'pick';
      const prof = { emails: list, patterns: pick ? RM.read(dlg) : [], sets: pick ? checked(dlg, 'dk-sets') : [], regions: checked(dlg, 'dk-reg'), countries: checked(dlg, 'dk-cty') };
      if (pick && !prof.patterns.length && !prof.sets.length) return err('Choisissez au moins un ensemble ou un risque, ou revenez à « Automatique ».');
      if (dlg.querySelector('#dk-lang').value) prof.lang = dlg.querySelector('#dk-lang').value;   // v0.129 : langue des e-mails
      const btn = dlg.querySelector('#dk-save'); btn.disabled = true;
      try {
        let id = d.id;
        if (id) await A.rest(`ops_desks?id=eq.${q(id)}`, { method: 'PATCH', body });
        else { const [row] = await A.rest('ops_desks', { method: 'POST', body: Object.assign({ org_id: S.org.id }, body) }); id = row && row.id; }
        if (!id) throw new Error('Plateau non créé.');
        const st = Object.assign({}, S.org.settings || {});
        st.desk_alerts = Object.assign({}, st.desk_alerts || {}, { [id]: prof });
        st.desk_emails = Object.assign({}, st.desk_emails || {});
        if (list.length) st.desk_emails[id] = list; else delete st.desk_emails[id];   // miroir pour le robot d'avant la v0.127
        await A.rest(`ops_orgs?id=eq.${q(S.org.id)}`, { method: 'PATCH', body: { settings: st } });
        close(); await loadOrg(); render(); msg(`Plateau ${code} enregistré.`, 'ok');
      } catch (e) { btn.disabled = false; err(e.message); }
    };
    dlg.showModal();
    if (!d.id) dlg.querySelector('#dk-name').focus();
  }

  // v0.131 : fenêtre d'un ensemble de risques (nom, description, risques, plateaux qui l'utilisent)
  function setDialog(rs) {
    rs = rs || { name: '', note: '', patterns: [] };
    const RM = riskMenus('rs-p-', rs.patterns);
    const users = S.desks.filter(d => rs.id && deskProfile(d.id).sets.includes(rs.id)).map(d => d.id);
    const dlg = document.createElement('dialog'); dlg.className = 'dlg'; dlg.setAttribute('aria-labelledby', 'rs-t');
    dlg.innerHTML = `<form method="dialog" id="f-set"><div class="dlg-h"><h2 id="rs-t">${rs.id ? 'Ensemble de risques' : 'Nouvel ensemble de risques'}</h2><button type="button" class="btn small" data-close aria-label="Fermer">✕</button></div>
      <div class="dlg-b">
        <label class="f">Nom de l'ensemble<input class="i" id="rs-name" required maxlength="60" value="${esc(rs.name)}" placeholder="Ex. Météo et climat"></label>
        <label class="f">Description (facultative)<input class="i" id="rs-note" maxlength="200" value="${esc(rs.note || '')}" placeholder="Ce que couvre l'ensemble, pour qui"></label>
        <h3>Risques de l'ensemble</h3>
        ${S.patterns.length ? RM.html : EMPTY_CATALOG}
        <h3>Plateaux qui l'utilisent</h3>
        ${S.desks.length ? multi('rs-desks', 'Plateaux', S.desks.map(d => [d.id, `${d.code} · ${d.name}`, d.active !== false ? '' : 'inactif']), users, false) : '<p class="hint">Aucun plateau.</p>'}
        <p class="hint" style="margin:4px 0 0">Un plateau coché passe en mode « Choisis » et garde ses autres ensembles et risques ; ses zones restent les siennes.</p>
        <div id="rs-m"></div></div>
      <div class="dlg-f">${rs.id ? '<button type="button" class="btn bad" id="rs-del" style="margin-right:auto">Supprimer</button>' : ''}<button type="button" class="btn" data-close>Annuler</button><button class="btn primary" id="rs-save">Enregistrer</button></div></form>`;
    document.body.appendChild(dlg);
    RM.bind(dlg); bindMulti(dlg, 'rs-desks', 'aucun');
    const close = () => { dlg.close(); dlg.remove(); }, err = m => { dlg.querySelector('#rs-m').innerHTML = `<div class="msg err">${esc(m)}</div>`; };
    dlg.querySelectorAll('[data-close]').forEach(b => { b.onclick = close; });
    dlg.addEventListener('cancel', ev => { ev.preventDefault(); close(); });
    const sb = dlg.querySelector('[data-seed]');
    if (sb) sb.onclick = async () => { sb.disabled = true; try { await seedCatalog(); await loadOrg(); close(); setDialog(rs.id ? rs : null); } catch (e) { sb.disabled = false; err(e.message); } };
    const finish = async (st, ok) => { await saveSettings(st); close(); await loadOrg(); render(); msg(ok, 'ok'); };
    const del = dlg.querySelector('#rs-del');
    if (del) del.onclick = async () => {
      if (del.dataset.confirm !== '1') { del.dataset.confirm = '1'; del.textContent = users.length ? `Confirmer (retiré de ${users.length} plateau(x))` : 'Confirmer'; return; }
      const st = Object.assign({}, S.org.settings || {}), da = Object.assign({}, st.desk_alerts || {});
      Object.keys(da).forEach(k => { if ((da[k].sets || []).includes(rs.id)) da[k] = Object.assign({}, da[k], { sets: da[k].sets.filter(x => x !== rs.id) }); });
      st.risk_sets = riskSets().filter(x => x.id !== rs.id); st.desk_alerts = da;
      try { await finish(st, 'Ensemble supprimé.'); } catch (e) { err(e.message); }
    };
    dlg.querySelector('#f-set').onsubmit = async ev => {
      ev.preventDefault();
      const name = dlg.querySelector('#rs-name').value.trim(), pats = RM.read(dlg);
      if (!name) return err('Donnez un nom à l\'ensemble.');
      if (!pats.length) return err('Cochez au moins un risque.');
      if (riskSets().some(x => x.name.toLowerCase() === name.toLowerCase() && x.id !== rs.id)) return err('Un autre ensemble porte déjà ce nom.');
      const id = rs.id || newSetId(), item = { id, name, note: dlg.querySelector('#rs-note').value.trim(), patterns: pats };
      const st = Object.assign({}, S.org.settings || {}), da = Object.assign({}, st.desk_alerts || {});
      const want = new Set(S.desks.length ? checked(dlg, 'rs-desks') : []);
      S.desks.forEach(d => {
        const cur = Object.assign({}, deskProfile(d.id), da[d.id] || {}), has = (cur.sets || []).includes(id);
        if (want.has(d.id) && !has) da[d.id] = Object.assign({}, da[d.id] || { emails: cur.emails }, { sets: [...(cur.sets || []), id] });
        if (!want.has(d.id) && has) da[d.id] = Object.assign({}, da[d.id], { sets: cur.sets.filter(x => x !== id) });
      });
      st.risk_sets = rs.id ? riskSets().map(x => x.id === id ? item : x) : [...riskSets(), item]; st.desk_alerts = da;
      dlg.querySelector('#rs-save').disabled = true;
      try { await finish(st, `Ensemble « ${name} » enregistré.`); } catch (e) { dlg.querySelector('#rs-save').disabled = false; err(e.message); }
    };
    dlg.showModal();
    if (!rs.id) dlg.querySelector('#rs-name').focus();
  }

  /* ------------------------------------------------ v0.125 : leviers, RACI et scénarios sur un seul onglet */
  function renderDispositif() {
    $('#body').innerHTML = `<div class="seg" id="dsp-nav" style="margin:0 0 12px;flex-wrap:wrap"><a class="btn small" href="#sec-patterns">Scénarios d'anticipation (pics d'appels)</a><a class="btn small" href="#sec-levers">Leviers d'action</a><a class="btn small" href="#sec-raci">Qui fait quoi (RACI)</a></div>
      <section id="sec-patterns"></section><section id="sec-levers"></section><section id="sec-raci"></section>`;
    $('#dsp-nav').onclick = ev => { const a = ev.target.closest('a'); if (!a) return; ev.preventDefault(); const t = $(a.getAttribute('href')); if (t) t.scrollIntoView({ behavior: 'smooth', block: 'start' }); };
    renderPatterns($('#sec-patterns')); renderLevers($('#sec-levers')); renderRaci($('#sec-raci'));
  }

  /* ------------------------------------------------ leviers */
  function renderLevers(el) {
    const row = l => `<tr data-id="${esc(l.id || '')}">
      <td><input class="i code" data-f="code" required maxlength="12" value="${esc(l.code || '')}" aria-label="Code"></td>
      <td><input class="i" data-f="name" required maxlength="120" value="${esc(l.name || '')}" aria-label="Levier"></td>
      <td><input class="i num" data-f="capacity_gain" type="number" step="1" value="${esc(l.capacity_gain ?? '')}" aria-label="Gain de capacité"></td>
      <td><input class="i" data-f="owner_function" maxlength="80" value="${esc(l.owner_function || '')}" aria-label="Fonction qui l'active"></td>
      <td><select class="i" data-f="min_state" aria-label="État minimal">${Object.entries(STATES).map(([k, n]) => `<option value="${k}" ${k === (l.min_state || 'C') ? 'selected' : ''}>${k} · ${n}</option>`).join('')}</select></td>
      <td><div class="row"><button class="btn small ok" data-save>${l.id ? 'Enregistrer' : 'Ajouter'}</button>${l.id ? '<button class="btn small" data-del>Supprimer</button>' : ''}</div></td></tr>`;
    el.innerHTML = `<div class="card"><h2>Leviers d'action</h2>
      <p class="hint">Gain de capacité : appels traités en plus par demi-heure, indicatif (il alimente la projection du KPI). État minimal : le levier n'est proposé qu'à partir de cet état. Un levier déjà utilisé dans un dossier ne peut pas être supprimé.</p>
      <div class="scroll"><table class="t ed"><thead><tr><th>Code</th><th>Levier</th><th>Gain / 30 min</th><th>Activé par</th><th>À partir de</th><th></th></tr></thead>
      <tbody>${S.levers.map(row).join('')}${row({})}</tbody></table></div></div>`;
    el.querySelector('tbody').onclick = async ev => {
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

  /* ------------------------------------------------ scénarios d'indicateurs faibles (lot 6) */
  const SRC = { event: 'Événement Angor', news: 'Actualité Angor', calendar: 'Agenda', signal: 'Signal interne', kpi: 'Hausse d\'un plateau', chain: 'Chaîne de risque', any: 'Toute source' };
  const KIND = { prevision: 'Prévision', fait: 'Fait', any: 'Les deux' };
  const SCOPE = { watch: 'Pays suivis', abroad: 'Étranger', all: 'Partout' };
  const list = v => String(v || '').split(',').map(x => x.trim()).filter(Boolean);
  function renderPatterns(el) {
    const learnedRows = S.learned.map(l => `<tr><td>${esc(l.family)}</td><td>${esc((S.desks.find(d => d.id === l.desk_id) || {}).code || '?')}</td><td>${esc(l.cases ?? l.n)}</td><td>${esc(l.measured || 0)}</td><td>${l.median_uplift >= 0 ? '+' : ''}${esc(l.median_uplift)} %</td><td class="hint">${l.n >= 3 ? 'utilisé' : 'pas encore (3 cas)'}</td></tr>`).join('');
    const indRow = (x, j) => `<tr data-j="${j}"><td><input class="i" data-k="label" maxlength="120" value="${esc(x.label || '')}" aria-label="Indicateur"></td>
      <td><select class="i" data-k="source" aria-label="Source">${Object.entries(SRC).map(([k, l]) => `<option value="${k}" ${k === (x.source || 'event') ? 'selected' : ''}>${l}</option>`).join('')}</select></td>
      <td><select class="i" data-k="kind" aria-label="Nature">${Object.entries(KIND).map(([k, l]) => `<option value="${k}" ${k === (x.kind || 'any') ? 'selected' : ''}>${l}</option>`).join('')}</select></td>
      <td><input class="i" data-k="categories" value="${esc((x.categories || []).join(', '))}" placeholder="storm, flood…" aria-label="Catégories"></td>
      <td><input class="i" data-k="words" value="${esc((x.words || []).join(', '))}" placeholder="tempête, rafales…" aria-label="Mots"></td>
      <td><input class="i num" data-k="min_severity" type="number" min="0" max="4" value="${esc(x.min_severity ?? '')}" aria-label="Gravité min."></td>
      <td><input class="i num" data-k="max_severity" type="number" min="0" max="4" value="${esc(x.max_severity ?? '')}" aria-label="Gravité max."></td>
      <td><select class="i" data-k="scope" aria-label="Zone">${Object.entries(SCOPE).map(([k, l]) => `<option value="${k}" ${k === (x.scope || 'watch') ? 'selected' : ''}>${l}</option>`).join('')}</select></td>
      <td><input class="i code" data-k="desk" maxlength="12" value="${esc(x.desk || '')}" placeholder="HAB" aria-label="Plateau (hausse)"></td>
      <td><input class="i num" data-k="weight" type="number" min="0.5" step="0.5" value="${esc(x.weight ?? 1)}" aria-label="Poids"></td>
      <td><button type="button" class="btn small" data-rm-ind>✕</button></td></tr>`;
    const card = p => `<div class="card" data-p="${esc(p.id || '')}"><div class="grid2">
        <label class="f">Nom<input class="i" data-f="name" required maxlength="120" value="${esc(p.name || '')}"></label>
        <label class="f">Code<input class="i" data-f="code" required maxlength="16" value="${esc(p.code || '')}"></label>
        <label class="f">Famille des dossiers (sert à l'apprentissage)<input class="i" data-f="family" list="fam-dl" maxlength="80" value="${esc(p.family || '')}"></label>
        <div class="row"><label class="f" style="flex:1">Horizon (heures)<input class="i" data-f="window_h" type="number" min="6" max="336" value="${esc(p.window_h ?? 48)}"></label>
          <label class="f" style="flex:1">Seuil de pré-alerte<input class="i" data-f="threshold" type="number" min="0.5" step="0.5" value="${esc(p.threshold ?? 4)}"></label>
          <label class="desks" style="margin-top:18px"><input type="checkbox" data-f="active" ${p.active !== false ? 'checked' : ''}> actif</label></div></div>
      <label class="f">Effet du scénario<select class="i" data-f="effect"><option value="demande" ${p.effect !== 'capacite' ? 'selected' : ''}>Hausse de la demande (afflux d'appels)</option><option value="capacite" ${p.effect === 'capacite' ? 'selected' : ''}>Baisse de nos moyens (capacité réduite)</option></select></label>
      <h3>${p.effect === 'capacite' ? 'Baisse de capacité par plateau (%)' : 'Hausse attendue par plateau (%)'}</h3><div class="row">${S.desks.filter(d => d.active).map(d => `<label class="f" style="margin:0">${esc(d.code)}<input class="i num" data-impact="${esc(d.code)}" type="number" min="0" max="500" value="${esc((p.impacts || {})[d.code] ?? '')}"></label>`).join('')}</div>
      <h3>Indicateurs faibles</h3><div class="scroll"><table class="t ed"><thead><tr><th>Indicateur</th><th>Source</th><th>Nature</th><th>Catégories</th><th>Mots</th><th>Grav. min.</th><th>Grav. max.</th><th>Zone</th><th>Plateau</th><th>Poids</th><th></th></tr></thead>
      <tbody>${(p.indicators || []).map(indRow).join('')}</tbody></table></div>
      <div class="row" style="margin-top:8px"><button type="button" class="btn small" data-add-ind>+ Indicateur</button><span class="sp" style="flex:1"></span>
        <button type="button" class="btn small ok" data-save-p>${p.id ? 'Enregistrer' : 'Créer le scénario'}</button>${p.id ? '<button type="button" class="btn small" data-del-p>Supprimer</button>' : ''}</div></div>`;
    el.innerHTML = `<div class="card"><h2>Scénarios d'anticipation (pics d'appels)</h2>
        <p>Un scénario décrit un pic d'activité possible. Il additionne le poids des indicateurs présents : à la moitié du seuil, « à surveiller » ; au seuil, « pré-alerte ». Les prévisions sont retenues jusqu'à l'horizon, les faits sur les 24 dernières heures.</p>
        <p class="hint">Catégories Angor : storm, flood, extreme_temp, wildfire, earthquake, cyclone, volcano, landslide, unrest, attack, terrorism, armed_conflict, crime, infrastructure, cyber, health, political, diplomatic. Agenda : holiday, strike, election, religious, summit. Chaîne de risque : code de la chaîne (TEMPETE_HAB, VERGLAS_AUTO, FEU_HAB, CRUE_HAB, CANICULE_SANTE, AEROPORT_TRAV) ; gravité 1 = à surveiller, 3 = pré-alerte, 4 = alerte. Une catégorie ou un mot de la liste suffit ; laisser vide = tous. Gravité : 1 faible (vigilance jaune = 2), 3 élevée (orange), 4 critique (rouge).</p>
        <div class="row"><button class="btn" id="seed-p">Charger les scénarios types</button><span class="hint">Demande : tempête, crue, neige, canicule, grands départs, grèves, crise à l'étranger. Capacité : prestataires, panne téléphonie, épidémie chez les agents. Composés (chaînes de risque, conditions prévues réunies au même lieu) : tempête, verglas, feu de végétation, crue, canicule, aéroport dégradé. Un scénario existant (même code) n'est pas remplacé.</span></div></div>
      <div class="card"><h2>Ce que vos dossiers et vos bilans ont appris</h2><p class="hint">Hausse médiane observée par famille et par plateau : sur vos dossiers clos (pic face à une demi-heure chargée habituelle) et sur les bilans des pré-alertes dont l'événement a eu lieu (pic face aux mêmes heures des trois semaines précédentes, onglet Bilan de la coordination). Elle remplace la hausse paramétrée dès 3 cas.</p>
        ${learnedRows ? `<div class="scroll"><table class="t"><thead><tr><th>Famille</th><th>Plateau</th><th>Dossiers</th><th>Bilans</th><th>Hausse médiane</th><th></th></tr></thead><tbody>${learnedRows}</tbody></table></div>` : '<p class="empty">Rien encore : il faut des dossiers clos ou des bilans de pré-alertes, avec une famille, un plateau et des KPI importés.</p>'}</div>
      <div class="card"><h2>Calibrer sur votre historique</h2>
        <p>Pour que les hausses soient apprises dès le premier jour : 1) importez l'historique des KPI des plateaux (Coordination, onglet Rapports & Analytics, plusieurs mois si possible) ; 2) listez ci-dessous les épisodes passés que vous connaissez. Chacun devient un dossier historique clos, sans message dans le fil ; la hausse réellement observée est alors mesurée (tableau ci-dessus, 3 épisodes par famille et par plateau).</p>
        <label class="f">Une ligne par épisode : debut;fin;famille;plateaux;titre<textarea class="i" id="h-txt" rows="5" spellcheck="false" placeholder="debut;fin;famille;plateaux;titre&#10;15/01/2026 06:00;16/01/2026 20:00;Demande · tempête;HAB AUTO;Tempête Ingrid&#10;03/03/2026 05:00;04/03/2026 22:00;Demande · grève;TRAV;Grève SNCF"></textarea></label>
        <div class="row"><button type="button" class="btn" id="h-check">Vérifier</button><span class="hint">Familles : celles des scénarios (ex. « Demande · tempête »). Plateaux : codes séparés par des espaces.</span></div>
        <div id="h-prev"></div></div>
      <datalist id="fam-dl">${((S.org.settings || {}).families || []).map(f => `<option value="${esc(f)}">`).join('')}</datalist>
      ${S.patterns.map(card).join('')}${card({ indicators: [{ label: '', source: 'event', kind: 'prevision', weight: 1 }] })}`;
    $('#h-check').onclick = () => {
      const codes = new Set(S.desks.map(d => d.code.toUpperCase())), fams = new Set([...S.patterns.map(p => p.family), ...(((S.org.settings || {}).families) || [])].filter(Boolean));
      const rows = $('#h-txt').value.replace(/^\uFEFF/, '').split(/\r?\n/).map(l => l.trim()).filter(l => l && !/^debut/i.test(l)).map((l, i) => {
        const c = l.split(l.includes(';') ? ';' : ','), a = parseWhen(c[0]), b = parseWhen(c[1]), fam = (c[2] || '').trim(), desks = (c[3] || '').toUpperCase().split(/[\s|,+]+/).filter(Boolean), title = (c.slice(4).join(' ') || '').trim() || fam;
        const err = [];
        if (!a || !b) err.push('date illisible'); else if (b <= a) err.push('fin avant début'); else if (b > new Date()) err.push('épisode pas terminé');
        if (fam.length < 3) err.push('famille manquante'); else if (fams.size && !fams.has(fam)) err.push('famille inconnue des scénarios (acceptée, mais rien ne l\'utilisera)');
        if (!desks.some(d => codes.has(d))) err.push('aucun plateau reconnu');
        return { n: i + 1, a, b, fam, desks: desks.filter(d => codes.has(d)), title, err, block: err.some(e => !e.startsWith('famille inconnue')) };
      });
      const ok = rows.filter(r => !r.block);
      $('#h-prev').innerHTML = rows.length ? `<div class="scroll"><table class="t" style="margin-top:8px"><thead><tr><th>#</th><th>Début</th><th>Fin</th><th>Famille</th><th>Plateaux</th><th>Titre</th><th>Contrôle</th></tr></thead><tbody>
        ${rows.map(r => `<tr${r.block ? ' style="color:var(--bad)"' : ''}><td>${r.n}</td><td>${r.a ? fmt(r.a) : '?'}</td><td>${r.b ? fmt(r.b) : '?'}</td><td>${esc(r.fam)}</td><td>${esc(r.desks.join(' '))}</td><td><span translate="no">${esc(r.title)}</span></td><td>${r.err.length ? esc(r.err.join(' ; ')) : 'ok'}</td></tr>`).join('')}</tbody></table></div>
        <div class="row" style="margin-top:8px"><button type="button" class="btn primary" id="h-go" ${ok.length ? '' : 'disabled'}>Importer ${ok.length} épisode(s)</button></div>` : '<p class="hint">Rien à importer.</p>';
      if ($('#h-go')) $('#h-go').onclick = ev => act(ev.target, async () => {
        for (const r of ok) await A.rpc('ops_import_episode', { p_org: S.org.id, p_title: r.title, p_family: r.fam, p_desks: r.desks, p_start: r.a.toISOString(), p_end: r.b.toISOString() });
      }, `${ok.length} épisode(s) historique(s) importé(s) : les hausses apprises sont recalculées.`);
    };
    $('#seed-p').onclick = ev => act(ev.target, seedCatalog, 'Scénarios types chargés ; leurs familles sont ajoutées à la liste des familles de dossiers.');
    el.onclick = ev => {
      const b = ev.target.closest('button'); if (!b) return;
      const box = b.closest('[data-p]'); if (!box) return;
      if (b.hasAttribute('data-add-ind')) { box.querySelector('tbody').insertAdjacentHTML('beforeend', indRow({ source: 'event', kind: 'prevision', weight: 1 }, Date.now())); return; }
      if (b.hasAttribute('data-rm-ind')) { b.closest('tr').remove(); return; }
      const id = box.dataset.p;
      if (b.hasAttribute('data-del-p')) {
        if (b.dataset.confirm !== '1') { b.dataset.confirm = '1'; b.textContent = 'Confirmer'; b.classList.add('bad'); return; }
        return act(b, () => A.rest(`ops_patterns?id=eq.${q(id)}`, { method: 'DELETE' }), 'Scénario supprimé.');
      }
      if (!b.hasAttribute('data-save-p')) return;
      const f = k => box.querySelector(`[data-f="${k}"]`), num = (v, d) => v === '' || v == null ? d : Number(v);
      const indicators = [...box.querySelectorAll('tbody tr')].map(tr => { const g = k => tr.querySelector(`[data-k="${k}"]`).value.trim();
        const o = { label: g('label'), source: g('source'), kind: g('kind'), scope: g('scope'), weight: num(g('weight'), 1) };
        if (list(g('categories')).length) o.categories = list(g('categories'));
        if (list(g('words')).length) o.words = list(g('words'));
        if (g('min_severity') !== '') o.min_severity = num(g('min_severity'), 0);
        if (g('max_severity') !== '') o.max_severity = num(g('max_severity'), 4);
        if (g('desk')) o.desk = g('desk').toUpperCase();
        return o; }).filter(o => o.label);
      const impacts = Object.fromEntries([...box.querySelectorAll('[data-impact]')].filter(x => x.value !== '').map(x => [x.dataset.impact, Number(x.value)]));
      const body = { name: f('name').value.trim(), code: f('code').value.trim().toUpperCase(), family: f('family').value.trim() || null, active: f('active').checked, effect: f('effect').value,
        window_h: num(f('window_h').value, 48), threshold: num(f('threshold').value, 4), indicators, impacts, updated_at: new Date().toISOString() };
      if (!body.name || !body.code) return msg('Nom et code obligatoires.');
      if (!indicators.length) return msg('Au moins un indicateur.');
      act(b, () => id ? A.rest(`ops_patterns?id=eq.${q(id)}`, { method: 'PATCH', body }) : A.rest('ops_patterns', { method: 'POST', body: Object.assign({ org_id: S.org.id }, body) }), 'Scénario enregistré.');
    };
  }

  /* ------------------------------------------------ RACI */
  function renderRaci(el) {
    const st = S.raciState, get = (step) => S.raci.find(r => r.state === st && r.step === step) || {};
    const funcs = [...new Set(S.members.map(m => m.function).filter(Boolean))];
    el.innerHTML = `<div class="card"><h2>Qui fait quoi (matrice RACI)</h2>
      <p class="hint">Qui exécute (R), qui valide (A), qui est consulté (C) et qui est informé (I), à chaque étape du workflow et pour chaque état : les autorités changent avec la gravité. Saisir des fonctions, pas des noms de personnes.</p>
      <div class="seg" id="raci-st" style="margin-bottom:10px">${Object.entries(STATES).map(([k, n]) => `<button data-st="${k}" aria-pressed="${k === st}">${k} · ${n}</button>`).join('')}</div>
      <datalist id="funcs">${funcs.map(f => `<option value="${esc(f)}">`).join('')}</datalist>
      <div class="scroll"><table class="t ed"><thead><tr><th>Étape</th><th>R · exécute</th><th>A · valide</th><th>C · consulté</th><th>I · informé</th></tr></thead><tbody>
      ${STEPS.map((n, i) => { const r = get(i + 1); return `<tr data-step="${i + 1}"><td><strong>${i + 1}. ${esc(n)}</strong></td>${['r', 'a', 'c', 'i'].map(k => `<td><input class="i" list="funcs" data-k="${k}" maxlength="160" value="${esc(r[k] || '')}" aria-label="${k.toUpperCase()} étape ${i + 1}"></td>`).join('')}</tr>`; }).join('')}
      </tbody></table></div><div class="row" style="margin-top:10px"><button class="btn primary" id="raci-save">Enregistrer l'état ${st}</button>
      <button class="btn small" id="raci-fill">Recopier la ligne 1 sur les étapes vides</button></div></div>`;
    $('#raci-st').onclick = ev => { const b = ev.target.closest('[data-st]'); if (b) { S.raciState = b.dataset.st; renderRaci(el); } };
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

  /* ------------------------------------------------ démarrage */
  async function start() {
    if (!A || !A.enabled) { main.innerHTML = '<div class="card"><h2>Comptes pas encore activés</h2><p>Voir le guide de mise en ligne, partie H, puis doc/COORDINATION.md.</p></div>'; return; }
    if (!A.session) { location.href = 'compte.html'; return; }
    try { S.me = await A.profile(); } catch (e) { S.me = null; }
    if (!S.me || S.me.status !== 'approved') { main.innerHTML = '<div class="card"><h2>Accès réservé</h2><p>Votre compte doit être validé.</p><a class="btn" href="compte.html">Mon compte</a></div>'; return; }
    const h = location.hash.slice(1);
    if (h === 'kpi') { location.replace('coordination.html#kpi'); return; }   // v0.125 : l'import des KPI est dans la Coordination
    if (TABS[h]) S.tab = h; else if (OLD_TABS[h]) S.tab = OLD_TABS[h];
    try { await loadOrgs(); await loadOrg(); render(); }
    catch (e) {
      const notInstalled = /ops_|relation|schema cache|function/i.test(e.raw || e.message);
      main.innerHTML = `<div class="card"><h2>${notInstalled ? 'Base de coordination absente' : 'Erreur'}</h2><div class="msg err">${esc(e.message)}</div>${notInstalled ? '<p>Exécuter <code>supabase/coordination.sql</code> dans Supabase (doc/COORDINATION.md).</p>' : ''}</div>`;
    }
  }
  start();
})();
