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
    risks: 'Les risques de la matrice Angor, regroupés en familles et en bundles réutilisables, à attribuer ensuite à vos plateaux.',
    dispositif: 'Les scénarios qui prévoient les pics d\'appels, les leviers d\'action et qui fait quoi à chaque niveau d\'alerte.' };
  const TABS = { org: 'Organisation & e-mails', members: 'Équipe & droits', desks: 'Plateaux & destinataires', risks: 'Risques & bundles', dispositif: 'Scénarios & plan de réponse' };   // v0.133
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

  const PL = k => window.AngorLang === 'en' ? k !== 1 : k > 1;   // v0.145 : pluriel selon la langue
  /* ------------------------------------------------ v0.143 : les onglets deviennent les 5 étapes de la mise en place */
  function setupSteps() {
    const st = S.org.settings || {}, act = S.desks.filter(d => d.active !== false);
    const withMail = act.filter(d => deskProfile(d.id).emails.length).length, nb = (st.risk_bundles || []).length;
    const pick = act.filter(d => deskProfile(d.id).mode === 'pick').length, tr = window.AngorTr || (x => x);
    if (!window.AngorFlow) return `<div class="tabs" role="tablist">${Object.entries(TABS).map(([k, l]) => `<button role="tab" data-tab="${k}" aria-selected="${S.tab === k}">${l}</button>`).join('')}</div>`;
    return window.AngorFlow.stepper([
      { tab: 'org', icon: 'org', title: TABS.org, done: !!st.auto_anticipation && (st.alert_emails || []).length > 0,
        status: st.auto_anticipation ? ((st.alert_emails || []).length ? tr('anticipation active') : tr('liste générale vide')) : tr('anticipation coupée') },
      { tab: 'members', icon: 'team', title: TABS.members, done: S.members.length > 1, status: `${S.members.length} ${tr(PL(S.members.length) ? 'membres' : 'membre')}` },
      { tab: 'desks', icon: 'desk', title: TABS.desks, done: act.length > 0 && withMail === act.length,
        status: act.length ? `${act.length} ${tr(PL(act.length) ? 'plateaux' : 'plateau')} · ${withMail} ${tr('avec e-mails')}` : tr('aucun plateau') },
      { tab: 'risks', icon: 'risk', title: TABS.risks, done: nb > 0 || pick > 0, status: `${nb} ${tr(PL(nb) ? 'bundles' : 'bundle')}` },
      { tab: 'dispositif', icon: 'plan', title: TABS.dispositif, done: S.patterns.length > 0 && S.levers.length > 0,
        status: `${S.patterns.length} ${tr(PL(S.patterns.length) ? 'scénarios' : 'scénario')} · ${S.levers.length} ${tr(PL(S.levers.length) ? 'leviers' : 'levier')}` }],
      S.tab, 'Mise en place de la Coordination');
  }

  /* ------------------------------------------------ cadre */
  function render() {
    if (!S.org) return renderNoOrg();
    const nAct = S.desks.filter(d => d.active).length;
    main.innerHTML = `<div class="card"><div class="orgbar">${window.AngorFlow ? window.AngorFlow.hero(S.org.name, [   // v0.145
          { n: S.members.length, label: PL(S.members.length) ? 'membres' : 'membre' }, { n: nAct, label: PL(nAct) ? 'plateaux actifs' : 'plateau actif' },
          { n: (S.org.settings || {}).auto_anticipation ? '✓' : '—', label: 'anticipation automatique', tone: (S.org.settings || {}).auto_anticipation ? 'ok' : '' }],
          `${esc((window.AngorTr || (x => x))('Préfixe des dossiers'))}${EN() ? ':' : ' :'} ${esc(S.org.case_prefix)}`)
        : `<div><h1>${esc(S.org.name)}</h1><span class="hint">Préfixe des dossiers : ${esc(S.org.case_prefix)} · ${S.members.length} membre(s) · ${nAct} plateau(x) actif(s)</span></div>`}
        <div class="row">${S.orgs.length > 1 ? `<select class="i" id="org" aria-label="Organisation" style="width:auto">${S.orgs.map(o => `<option value="${esc(o.id)}" ${o.id === S.org.id ? 'selected' : ''}>${esc(o.name)}</option>`).join('')}</select>` : ''}
        ${S.me.role === 'admin' ? '<button class="btn small" id="new-org">Nouvelle organisation</button>' : ''}</div></div></div>
      ${setupSteps()}
      <p class="tab-help">${esc(TAB_HELP[S.tab] || '')}</p>
      <div id="m"></div><div id="body"></div>`;
    main.querySelector('.tabs').onclick = ev => { const b = ev.target.closest('[data-tab]'); if (b && b.dataset.tab !== S.tab) { S.ink = window.AngorFlow ? window.AngorFlow.mark(main) : null; S.tab = b.dataset.tab; history.replaceState(null, '', '#' + S.tab); render(); } };
    if ($('#org')) $('#org').onchange = async ev => { S.org = S.orgs.find(o => o.id === ev.target.value); store('angor-ops-org', S.org.id); await loadOrg(); render(); };
    if ($('#new-org')) $('#new-org').onclick = () => { S.org = null; renderNoOrg(true); };
    ({ org: renderOrg, members: renderMembers, desks: renderDesks, risks: renderRisks, dispositif: renderDispositif })[S.tab]();
    if (window.AngorFlow) window.AngorFlow.settle(main, S.ink); S.ink = null;   // v0.144 : transition d'onglet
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
    return done ? `Dernier essai le ${fmt(done)} : ${window.AngorLang === 'en' ? String(st.test_email_result || 'unknown result').replace(/(\d+) liste\(s\) sur (\d+) envoyée\(s\)/, '$1 of $2 list(s) sent').replace(', sans boutons de retour', ', without feedback buttons') : st.test_email_result || 'résultat inconnu'}.` : '';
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
    const ic = k => (window.AngorFlow ? window.AngorFlow.icon(k) : '');   // v0.146 : formulaire en quatre sections
    $('#body').innerHTML = `<div class="card"><h2>Organisation</h2><form id="f-o" class="secs">
      <fieldset class="sec"><legend>${ic('org')}<span>Identité</span></legend>
      <div class="grid2"><label class="f">Nom<input class="i" id="o-name" required maxlength="120" value="${esc(S.org.name)}"></label>
      <label class="f">Préfixe des dossiers<input class="i" id="o-prefix" required pattern="[A-Z]{2,8}" value="${esc(S.org.case_prefix)}"><span class="hint">Les dossiers seront numérotés ${esc(S.org.case_prefix)}-${new Date().getFullYear()}-001, -002…</span></label></div></fieldset>
      <fieldset class="sec"><legend>${ic('risk')}<span>Veille Angor</span></legend>
      <div class="grid2"><div class="fz">${multiZones('o-zones', 'Pays suivis dans la veille Angor', watchPick(st).regions, watchPick(st).countries)}</div>
      <label class="f">Gravité minimale des événements proposés<select class="i" id="o-sev">${[1, 2, 3, 4].map(n => `<option value="${n}" ${n === (st.watch_min_severity || 2) ? 'selected' : ''}>${n} · ${(window.AngorTr || (x => x))(['faible', 'modérée', 'élevée', 'critique'][n - 1])} ${(window.AngorTr || (x => x))('et plus')}</option>`).join('')}</select></label></div></fieldset>
      <fieldset class="sec"><legend>${ic('plan')}<span>Anticipation automatique et e-mails</span></legend>
        <label class="desks sw"><input type="checkbox" role="switch" id="o-auto" ${st.auto_anticipation ? 'checked' : ''}> Anticipation automatique</label>
        <p class="hint" style="margin:4px 0">Toutes les 30 minutes, le robot d'Angor évalue les scénarios (Réglages, onglet Scénarios & plan de réponse). En cas de pré-alerte, il crée un signal d'anticipation (état B, une seule fois par scénario et par horizon) et l'envoie par e-mail aux listes ci-dessous. Rien n'est créé tant que la case n'est pas cochée.</p>
        <div class="fz">${multiZones('o-base', 'Pays où travaillent vos équipes (France si vide)', [], st.base_countries || [])}</div>
        <p class="hint" style="margin:4px 0">Les scénarios « baisse de nos moyens » (panne de téléphonie, grève des transports, épidémie…) ne regardent que ces pays.</p>
        <label class="desks sw"><input type="checkbox" role="switch" id="o-monthly" ${st.monthly_review ? 'checked' : ''}> Bilan mensuel par e-mail</label>
        <label class="desks sw"><input type="checkbox" role="switch" id="o-digest" ${st.daily_digest ? 'checked' : ''}> Point du matin à la liste générale</label>
        <p class="hint" style="margin:4px 0">Au début de chaque mois, chaque liste reçoit le bilan du mois écoulé : alertes envoyées, réponses, pertinence, risques les plus fréquents et réglages à revoir.</p>
        <div class="dk-mails"><label class="f" style="margin:0">Liste de diffusion générale (une adresse par ligne)<textarea class="i" id="o-mails" rows="3" placeholder="cellule.crise@exemple.fr">${esc((st.alert_emails || []).join('\n'))}</textarea></label>
        <label class="f" style="margin:0">Langue des e-mails<select class="i" id="o-lang"><option value="fr" ${st.alert_lang !== 'en' ? 'selected' : ''}>Français</option><option value="en" ${st.alert_lang === 'en' ? 'selected' : ''}>English</option></select></label></div>
        <p class="hint" id="o-mails-msg" style="margin:4px 0 0"></p>
        <div class="row" style="margin-top:8px;align-items:center"><button type="button" class="btn" id="o-test">Envoyer un e-mail d'essai</button>
          <span class="hint" id="o-test-st">${esc(testStatus(st))}</span></div>
        <details class="more"><summary>En savoir plus sur les e-mails</summary>
        <p class="hint" style="margin:4px 0">Reçoit toutes les pré-alertes. Chaque plateau peut avoir sa propre liste, limitée à ses types de risque et à ses zones.</p>
        <p class="hint" style="margin:4px 0">Les listes, types de risque et zones de chaque plateau se règlent dans l'onglet Plateaux & destinataires (bouton « Paramétrer »).</p>
        <p class="hint" style="margin:6px 0 0">Chaque e-mail porte trois boutons de retour (« Utile, on a agi », « Déjà su », « Pas pertinent ») et l'impact constaté, sans connexion. Les retours sont enregistrés par plateau, jamais par personne, et alimentent le bilan des anticipations. Adresses professionnelles uniquement ; elles ne servent qu'à ces envois.</p>
        <p class="hint" style="margin:4px 0 0">Le robot envoie au prochain passage (30 minutes au plus) un e-mail marqué ESSAI à chaque liste enregistrée, avec de vrais boutons de retour. Les retours d'essai ne comptent pas dans le bilan. Enregistrez d'abord vos listes.</p></details></fieldset>
      <fieldset class="sec"><legend>${ic('case')}<span>Dossiers et fil de discussion</span></legend>
      <label class="f">Familles de perturbations (une par ligne)<textarea class="i" id="o-fam" rows="4" placeholder="Demande · météo&#10;Capacité · panne téléphonie">${esc((st.families || []).join('\n'))}</textarea></label>
      <label class="f">Rappel affiché en tête du fil de discussion<input class="i" id="o-notice" maxlength="300" value="${esc(st.chat_notice || 'Pas de données personnelles de bénéficiaires dans le fil : seulement des faits opérationnels.')}"></label></fieldset>
      <div class="row"><button class="btn primary">Enregistrer</button></div></form></div>
      <div class="card" id="kpi-share"><h2>Partager les rapports hors Angor</h2>
        <p class="hint">Un lien de lecture seule vers les « Rapports & Analytics », pour une personne sans compte Angor (direction, client, partenaire). Il montre seulement les compteurs : pas de titre de signal, de commentaire, d'adresse ni de nom. Le lien n'apparaît qu'une fois, à sa création : copiez-le aussitôt. Vous pouvez le révoquer à tout moment.</p>
        <form id="f-share" class="row" style="align-items:flex-end"><label class="f" style="margin:0;flex:1 1 220px">Nom du lien (pour vous y retrouver)<input class="i" id="sh-label" maxlength="80" required placeholder="Ex. Direction, Client X"></label>
          <button class="btn primary">Créer un lien</button></form>
        <div id="sh-new"></div><div id="sh-list" class="hint" style="margin-top:8px">Chargement des liens…</div></div>
      <div class="card"><h2>Paramétrage type</h2><p>Charge les plateaux (Habitation, Dépannage automobile, Travel management), les 6 leviers et la RACI des états C, D et E de la maquette validée. Rien n'est remplacé : seules les rubriques encore vides sont remplies.</p>
      <button class="btn" id="seed">Charger le paramétrage type</button></div>
      <div class="card" id="demo4"><h2>Jeu de démonstration : 4 plateaux</h2>
        <p>Prépare tout le circuit d'alerte pour quatre métiers de l'assistance : <b>Habitation</b> (tempêtes, inondations, coupures d'électricité), <b>Automobile</b> (intempéries, routes coupées, travaux, blocages), <b>Travel</b> (vols perturbés par tempêtes et volcans, aéroports touchés par un incident sécuritaire ou géopolitique) et <b>Sûreté</b> (expatriés, voyageurs d'affaires et sites : guerre, terrorisme, crise politique, couvre-feu, criminalité, jusqu'à la mise à l'abri ou l'évacuation).</p>
        <p class="hint">Pour chaque plateau : un bundle de risques, des scénarios d'anticipation (catalogue type et 4 scénarios mondiaux), les alertes événements à partir de la gravité « élevée » (3 sur 4, l'équivalent de 4/5) et les pré-alertes. Habitation et Automobile suivent l'Europe de l'Ouest, Travel et Sûreté le monde entier : modifiable ensuite dans chaque plateau. Conseil : créez d'abord une organisation de test (« Nouvelle organisation ») pour ne pas toucher à la vôtre.</p>
        <form id="f-demo" class="row" style="align-items:flex-end"><label class="f" style="margin:0;flex:1 1 260px">Adresse qui recevra les alertes des 4 plateaux<input class="i" id="demo-mail" type="email" required value="${esc((S.me && S.me.email) || (A.session && A.session.user && A.session.user.email) || '')}" placeholder="prenom.nom@exemple.fr"></label>
          <label class="f" style="margin:0">Langue des e-mails<select class="i" id="demo-lang"><option value="fr">Français</option><option value="en">English</option></select></label>
          <button class="btn primary">Charger le jeu de démonstration</button></form></div>`;
    $('#f-o').onsubmit = ev => {
      ev.preventDefault();
      const fam = $('#o-fam').value.split('\n').map(s => s.trim()).filter(Boolean);
      const zr = zonesChecked(document, 'o-zones'), countries = zoneCountries(zr);   // v0.141 : régions + pays, développés pour le robot
      const settings = Object.assign({}, st, { families: fam, chat_notice: $('#o-notice').value.trim(), watch_countries: countries.length ? countries : ['FR'], watch_regions: zr.regions, watch_countries_pick: zr.countries, watch_min_severity: +$('#o-sev').value,
        auto_anticipation: $('#o-auto').checked, monthly_review: $('#o-monthly').checked, daily_digest: $('#o-digest').checked, base_countries: zoneCountries(zonesChecked(document, 'o-base')), alert_emails: emails($('#o-mails').value), alert_lang: $('#o-lang').value });   // listes des plateaux : fenêtre Plateau (v0.126)
      const bad = [...document.querySelectorAll('#o-mails')].reduce((n, t) => n + t.value.split(/[\s,;]+/).filter(x => x && !MAIL.test(x)).length, 0);
      $('#o-mails-msg').textContent = bad ? `${bad} adresse(s) non valable(s) ignorée(s).` : '';
      act(ev.submitter, () => A.rest(`ops_orgs?id=eq.${q(S.org.id)}`, { method: 'PATCH', body: { name: $('#o-name').value.trim(), case_prefix: $('#o-prefix').value.trim().toUpperCase(), settings } }), 'Enregistré.');
    };
    $('#o-test').onclick = ev => act(ev.target, () => A.rest(`ops_orgs?id=eq.${q(S.org.id)}`, { method: 'PATCH',
      body: { settings: Object.assign({}, S.org.settings || {}, { test_email_at: new Date().toISOString() }) } }),
      'Essai demandé : le robot l\'enverra à son prochain passage (30 minutes au plus). Rechargez la page ensuite pour voir le résultat.');
    bindZones(document, 'o-zones', 'France seulement');
    bindZones(document, 'o-base', 'France seulement');
    if (window.AngorFlow) window.AngorFlow.savebar($('#f-o'), () => render());   // v0.145
    bindShares();
    $('#seed').onclick = ev => { let r; act(ev.target, async () => { r = await A.rpc('ops_seed_org', { p_org: S.org.id }); }).then(() => r && msg(r, 'ok')); };
    $('#f-demo').onsubmit = ev => {   // v0.156 : jeu de démonstration 4 plateaux (docs/coordination-demo.js)
      ev.preventDefault();
      const to = $('#demo-mail').value.trim();
      if (!MAIL.test(to) || !window.AngorDemo) return msg('Adresse non valable.', 'err');
      act(ev.submitter, () => window.AngorDemo.run({ A, org: S.org, desks: S.desks, recipient: to, lang: $('#demo-lang').value }),
        'Jeu de démonstration chargé : 4 plateaux, leurs bundles, scénarios et alertes. Vérifiez-les dans « Plateaux & destinataires », puis envoyez un e-mail d\'essai.');
    };
  }

  /* ------------------------------------------------ membres */
  function renderMembers() {
    // v0.141 : menu déroulant à choix multiples (des dizaines de plateaux possibles), recherche dès 8 plateaux
    const deskBoxes = (m, i) => S.desks.length ? multi('m-dk-' + i, 'Plateaux suivis', S.desks.map(d => [d.id, d.code, d.name, '', d.name + (d.active === false ? ' inactif' : '')]), m.desk_ids || [], S.desks.length > 8) : '<span class="hint">aucun plateau</span>';
    $('#body').innerHTML = `<div class="card"><h2>Ajouter un membre</h2>
      <p class="hint">La personne doit d'abord avoir créé son compte Angor (compte.html) et l'avoir fait valider. Son rôle ici ne vaut que pour cette organisation.</p>
      <form id="f-add"><div class="grid2"><label class="f">Adresse e-mail du compte<input class="i" id="a-mail" type="email" required autocomplete="off"></label>
      <label class="f">Rôle<select class="i" id="a-role">${Object.entries(ROLES).map(([k, l]) => `<option value="${k}" ${k === 'agent' ? 'selected' : ''}>${l}</option>`).join('')}</select></label></div>
      <label class="f">Fonction affichée (utilisée par la RACI)<input class="i" id="a-func" maxlength="80" placeholder="Ex. Superviseur Habitation"></label>
      <button class="btn primary">Ajouter</button></form></div>
      <div class="card"><h2>Membres (${S.members.length})</h2>
      <p class="hint">Lecteur : lit tout · Agent : + écrit dans le fil · Superviseur : + signaux, dossiers jusqu'à D, leviers, étapes · Coordinateur : + crise (E) et clôture · Administrateur : + ce back-office. Plateaux suivis : aucun coché = tous.</p>
      ${S.members.length ? `<div class="scroll"><table class="t ed"><thead><tr><th>Personne</th><th>Rôle</th><th>Fonction</th><th>Plateaux suivis</th><th></th></tr></thead><tbody>
      ${S.members.map((m, i) => `<tr data-u="${esc(m.user_id)}"><td><strong>${esc(m.full_name || '—')}</strong><br><span class="hint">${esc(m.email)}</span>${m.account_status !== 'approved' ? '<br><span class="pill pending">compte non validé : aucun accès</span>' : ''}${m.user_id === S.me.id ? ' <span class="hint">(vous)</span>' : ''}</td>
        <td><select class="i" data-f="ops_role" aria-label="Rôle">${Object.entries(ROLES).map(([k, l]) => `<option value="${k}" ${k === m.ops_role ? 'selected' : ''}>${l}</option>`).join('')}</select></td>
        <td><input class="i" data-f="function" maxlength="80" value="${esc(m.function || '')}" aria-label="Fonction"></td>
        <td class="m-desks">${deskBoxes(m, i)}</td>
        <td><div class="row"><button class="btn small ok" data-save>Enregistrer</button><button class="btn small" data-del>Retirer</button></div></td></tr>`).join('')}</tbody></table></div>` : '<p class="hint">Aucun membre.</p>'}</div>`;
    $('#f-add').onsubmit = ev => {
      ev.preventDefault();
      act(ev.submitter, () => A.rpc('ops_add_member', { p_org: S.org.id, p_email: $('#a-mail').value, p_role: $('#a-role').value, p_function: $('#a-func').value }), 'Membre ajouté.');
    };
    S.members.forEach((m, i) => bindMulti(document, 'm-dk-' + i, 'tous les plateaux'));
    $('#body').querySelectorAll('tr[data-u]').forEach(tr => { const on = () => tr.classList.add('dirty'); tr.addEventListener('input', on); tr.addEventListener('change', on); });   // v0.145
    $('#body').querySelector('tbody') && ($('#body').querySelector('tbody').onclick = ev => {
      const b = ev.target.closest('button'); if (!b) return;
      const tr = b.closest('tr'), u = tr.dataset.u, path = `ops_members?org_id=eq.${q(S.org.id)}&user_id=eq.${q(u)}`;
      if (b.hasAttribute('data-save')) {
        const body = { ops_role: tr.querySelector('[data-f=ops_role]').value, function: tr.querySelector('[data-f=function]').value.trim() || null,
          desk_ids: [...tr.querySelectorAll('.m-desks input[type=checkbox]:checked')].map(x => x.value) };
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
  const frRegs = () => (Z().france || { regions: [] }).regions;   // v0.199 : régions françaises
  const countryName = c => { const n = Z().countries[c], f = !n && frRegs().find(x => x.id === c); return n ? n[EN() ? 1 : 0] : f ? f.name : c; };
  /* v0.134 : les plateaux suivent des risques de la matrice Angor (window.AngorRisks, docs/coordination-risks.js),
     assemblés en familles de risques (les 6 familles Angor + celles de l'organisation, settings.risk_families) et en
     bundles réutilisables (settings.risk_bundles = familles + risques un par un). Profil d'un plateau
     (settings.desk_alerts[id]) : mode « auto » (pré-alertes qui annoncent un impact sur lui, comme avant) ou « pick »
     (bundles, families, risks, et impact = recevoir aussi les pré-alertes qui l'impactent). Les anciens choix par
     scénario (patterns, sets, v0.131) restent lus par le robot tant que le plateau n'est pas réenregistré. */
  const R = () => window.AngorRisks || { RISKS: {}, FAMILIES: [], name: x => x, desc: () => '', families: () => [], expand: () => [] };
  function deskProfile(id) {
    const st = S.org.settings || {}, p = (st.desk_alerts || {})[id] || {};
    const legacy = (p.patterns || []).length + (p.sets || []).length;
    const pickN = (p.bundles || []).length + (p.families || []).length + (p.risks || []).length;
    return { emails: p.emails || (st.desk_emails || {})[id] || [], regions: p.regions || [], countries: p.countries || [], lang: p.lang || '', trade: p.trade || '', digest: !!p.digest,
      mode: p.mode || (pickN || legacy ? 'pick' : 'auto'), bundles: p.bundles || [], families: p.families || [], risks: p.risks || [],
      impact: p.impact !== false, legacy, events: Object.assign({ on: false, min_sev: 3 }, p.events || {}) };
  }
  const bundles = () => (S.org.settings || {}).risk_bundles || [];
  const fams = () => R().families(S.org.settings || {});
  const famName = id => (fams().find(f => f.id === id) || {}).name || id;
  const bundleName = id => (bundles().find(b => b.id === id) || {}).name || id;
  const riskOpts = () => Object.keys(R().RISKS).map(k => [k, R().name(k), '', 'risk:' + k, R().desc(k)]);
  const famOpts = () => fams().map(f => [f.id, f.name, `${f.risks.length} ${EN() ? 'risk(s)' : 'risque(s)'}${f.angor ? ' · Angor' : ''}`, '', f.risks.map(R().name).join(' ')]);
  const bundleOpts = () => bundles().map(b => [b.id, b.name, `${R().expand(S.org.settings || {}, { bundles: [b.id] }).length} ${EN() ? 'risk(s)' : 'risque(s)'}`, '', b.note || '']);
  // bundles types proposés au départ
  const STARTER_BUNDLES = [
    { name: 'Météo et climat', note: 'Tempête, inondation, feu de forêt, température extrême, cyclone, glissement de terrain, sécheresse.', families: [], risks: ['storm', 'flood', 'wildfire', 'extreme_temp', 'cyclone', 'landslide', 'drought'] },
    { name: 'Sûreté des personnes', note: 'Attaques, terrorisme, criminalité, conflits armés et troubles civils.', families: ['angor:security'], risks: ['unrest'] },
    { name: 'Voyageurs à l\'étranger', note: 'Sûreté, crises politiques, catastrophes majeures et épidémies, pour l\'assistance voyage.', families: ['angor:security', 'angor:political'], risks: ['earthquake', 'cyclone', 'volcano', 'health'] },
    { name: 'Continuité d\'activité', note: 'Pannes, incendies et accidents d\'infrastructure, cyber, grèves, épidémie, intempéries.', families: ['angor:infrastructure'], risks: ['unrest', 'health', 'storm', 'flood'] }];
  // catalogue type des scénarios d'anticipation (onglet Scénarios & plan de réponse)
  async function seedCatalog() {
    const D = (window.AngorAnticipation || {}).DEFAULT_PATTERNS || [];
    const fs = [...new Set([...(((S.org.settings || {}).families) || []), ...D.map(p => p.family)])];
    await A.rest('ops_patterns?on_conflict=org_id,code', { method: 'POST', body: window.AngorAnticipation.patternRows(D, S.org.id), headers: { Prefer: 'resolution=ignore-duplicates,return=minimal' } });
    await A.rest(`ops_orgs?id=eq.${q(S.org.id)}`, { method: 'PATCH', body: { settings: Object.assign({}, S.org.settings || {}, { families: fs }) } });
  }
  async function saveSettings(st) { await A.rest(`ops_orgs?id=eq.${q(S.org.id)}`, { method: 'PATCH', body: { settings: st } }); }
  const newId = pre => pre + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  function zonesTxt(p) {
    const parts = [...p.regions.map(regionName), ...p.countries.map(countryName)];
    return parts.length ? (parts.length > 4 ? parts.slice(0, 4).join(', ') + ` +${parts.length - 4}` : parts.join(', ')) : 'Partout';
  }
  function risksTxt(p) {
    if (p.mode !== 'pick') return 'Automatique (impact annoncé)';
    const names = [...p.bundles.map(bundleName), ...p.families.map(famName), ...p.risks.map(R().name)];
    if (!names.length) return p.legacy ? 'Choix d\'avant la v0.134 : à revoir' : 'Aucun risque choisi';
    const txt = names.length > 3 ? names.slice(0, 3).join(', ') + ` +${names.length - 3}` : names.join(', ');
    return p.events.on ? `${txt} · ${EN() ? 'event alerts' : 'alertes événements'} ≥ ${p.events.min_sev}` : txt;
  }
  const chips = ids => ids.map(r => `<span class="rchip" data-tip-key="risk:${esc(r)}">${esc(R().name(r))}</span>`).join(' ');
  function renderDesks() {
    $('#body').innerHTML = `<div class="card"><div class="orgbar"><h2 style="margin:0">Plateaux et ce qu'ils reçoivent</h2><button class="btn primary" id="d-add">+ Ajouter un plateau</button></div>
      <p class="hint">Chaque plateau reçoit par e-mail les alertes qui le concernent : vous choisissez ses adresses, ses risques suivis (bundles, familles ou risques un par un, créés dans l'onglet Risques & bundles) et ses zones dans sa fenêtre de paramétrage. Un plateau n'est jamais supprimé, pour garder son historique : décochez « actif ».</p>
      ${S.desks.length ? `<div class="scroll"><table class="t"><thead><tr><th>Plateau</th><th>E-mails</th><th>Risques suivis</th><th>Zones</th><th>Capacité / 30 min</th><th>État</th><th></th></tr></thead><tbody>
      ${S.desks.map(d => { const p = deskProfile(d.id); return `<tr><td><strong>${esc(d.code)}</strong> · ${esc(d.name)}${p.trade ? ` <span class="hint"><span>métier</span> ${esc(p.trade)}</span>` : ''}</td>
        <td>${p.emails.length ? `${p.emails.length} adresse(s)${p.lang === 'en' ? ' · EN' : ''}` : '<span class="hint">aucune</span>'}</td><td>${esc(risksTxt(p))}</td><td>${esc(zonesTxt(p))}</td>
        <td>${esc(d.base_capacity ?? '—')}</td><td>${d.active !== false ? 'actif' : '<span class="hint">inactif</span>'}</td>
        <td class="nowrap"><button class="btn small" data-edit="${esc(d.id)}">Paramétrer</button> <button class="btn small" data-dup="${esc(d.id)}" data-tip="Créer un autre centre du même métier : mêmes risques et seuils, avec ses propres zones et adresses.">Dupliquer</button></td></tr>`; }).join('')}</tbody></table></div>`
      : '<p class="empty">Aucun plateau. Ajoutez-en un, ou chargez le paramétrage type (onglet Organisation & e-mails).</p>'}</div>`;
    $('#d-add').onclick = () => deskDialog(null);
    $('#body').querySelectorAll('[data-dup]').forEach(b => { b.onclick = () => { const o = S.desks.find(d => d.id === b.dataset.dup); deskDialog({ active: true, thresholds: o.thresholds || {}, base_capacity: o.base_capacity }, o); }; });
    $('#body').querySelectorAll('[data-edit]').forEach(b => { b.onclick = () => deskDialog(S.desks.find(d => d.id === b.dataset.edit)); });
  }
  /* ------------------------------------------------ v0.134 : onglet Risques & bundles */
  function renderRisks() {
    const st = S.org.settings || {}, own = (st.risk_families || []), used = (k, id) => S.desks.filter(d => deskProfile(d.id)[k].includes(id)).map(d => d.code);
    $('#body').innerHTML = `<div class="card"><div class="orgbar"><h2 style="margin:0">Bundles de risques</h2><div class="row" style="margin:0">
        ${bundles().length ? '' : '<button class="btn" id="b-seed">Créer les bundles types</button>'}<button class="btn primary" id="b-add">+ Créer un bundle</button></div></div>
      <p class="hint">Un bundle rassemble des familles de risques et des risques choisis un par un sous un nom (ex. « Voyageurs à l'étranger »). Attribuez-le à autant de plateaux que vous voulez, quelle que soit leur zone ; le modifier met à jour tous ces plateaux.</p>
      ${bundles().length ? `<div class="scroll"><table class="t"><thead><tr><th>Bundle</th><th>Familles</th><th>Risques couverts</th><th>Plateaux</th><th></th></tr></thead><tbody>
      ${bundles().map(b => { const u = used('bundles', b.id); return `<tr><td><strong>${esc(b.name)}</strong>${b.note ? `<div class="hint">${esc(b.note)}</div>` : ''}</td>
        <td>${esc((b.families || []).map(famName).join(', ') || '—')}</td><td>${chips(R().expand(st, { bundles: [b.id] }))}</td>
        <td>${u.length ? esc(u.join(', ')) : '<span class="hint">aucun</span>'}</td><td><button class="btn small" data-bundle="${esc(b.id)}">Modifier</button></td></tr>`; }).join('')}</tbody></table></div>` : '<p class="empty">Aucun bundle pour l\'instant : créez-en un, ou partez des bundles types.</p>'}</div>
      <div class="card"><div class="orgbar"><h2 style="margin:0">Familles de risques</h2><button class="btn primary" id="f-add">+ Créer une famille</button></div>
      <p class="hint">Une famille regroupe des risques de même nature. Les 6 familles Angor sont fournies ; créez les vôtres (ex. « Risques industriels » = infrastructure + cyber + troubles civils) pour les réutiliser dans vos bundles et vos plateaux.</p>
      <div class="scroll"><table class="t"><thead><tr><th>Famille</th><th>Risques</th><th>Origine</th><th></th></tr></thead><tbody>
      ${fams().map(f => `<tr><td><strong>${esc(f.name)}</strong>${f.note ? `<div class="hint">${esc(f.note)}</div>` : ''}</td><td>${chips(f.risks)}</td>
        <td>${f.angor ? 'Angor' : 'Votre organisation'}</td><td>${f.angor ? '' : `<button class="btn small" data-fam="${esc(f.id)}">Modifier</button>`}</td></tr>`).join('')}</tbody></table></div></div>
      <div class="card"><h2>Les ${Object.keys(R().RISKS).length} risques de la matrice Angor</h2>
      <p class="hint">Ce sont les catégories d'événements de la carte Angor : chaque événement détecté porte l'une d'elles. Un plateau qui suit un risque reçoit les alertes des événements de ce risque dans ses zones et les pré-alertes de pics d'appels qu'il déclenche.</p>
      <div class="scroll"><table class="t"><thead><tr><th>Risque</th><th>Famille Angor</th><th>Ce que ça couvre</th></tr></thead><tbody>
      ${R().FAMILIES.flatMap(f => f.risks.map(k => `<tr><td><strong>${esc(R().name(k))}</strong></td><td>${esc(EN() ? f.en : f.fr)}</td><td>${esc(R().desc(k))}</td></tr>`)).join('')}</tbody></table></div></div>`;
    $('#b-add').onclick = () => bundleDialog(null);
    $('#f-add').onclick = () => familyDialog(null);
    $('#body').querySelectorAll('[data-bundle]').forEach(b => { b.onclick = () => bundleDialog(bundles().find(x => x.id === b.dataset.bundle)); });
    $('#body').querySelectorAll('[data-fam]').forEach(b => { b.onclick = () => familyDialog(own.find(x => x.id === b.dataset.fam)); });
    if ($('#b-seed')) $('#b-seed').onclick = ev => act(ev.target, () => saveSettings(Object.assign({}, st, { risk_bundles: STARTER_BUNDLES.map(b => Object.assign({ id: newId('rb_') }, b)) })),
      'Bundles types créés : attribuez-les à vos plateaux (onglet Plateaux & destinataires, bouton « Paramétrer »).');
  }
  // menu déroulant à choix multiples, avec recherche : <details> natif (clavier, lecteur d'écran)
  // option : [valeur, libellé, précision, clé d'infobulle, texte de recherche en plus]
  function multi(id, label, options, chosen, search) {
    const sel = new Set(chosen);
    return `<details class="ms" id="${id}"><summary><span class="ms-l">${esc(label)}</span><span class="ms-v" data-sum></span></summary><div class="ms-p">
      ${search ? `<input class="i ms-q" type="search" placeholder="Rechercher…" aria-label="Rechercher">` : ''}
      <div class="ms-list">${options.map(([v, l, sub, tip, more]) => `<label data-name="${esc(l)}" data-txt="${esc((l + ' ' + v + ' ' + (more || '')).toLowerCase())}"><input type="checkbox" value="${esc(v)}" ${sel.has(v) ? 'checked' : ''}> <span${tip ? ` data-tip-key="${esc(tip)}"` : ''}>${esc(l)}</span>${sub ? ` <span class="hint">${esc(sub)}</span>` : ''}</label>`).join('')}</div></div></details>`;
  }
  function bindMulti(root, id, none, onChange) {
    const el = root.querySelector('#' + id); if (!el) return;
    const sum = () => { const v = [...el.querySelectorAll('input[type=checkbox]:checked')].map(x => x.closest('label').dataset.name);
      el.querySelector('[data-sum]').textContent = v.length ? (v.length > 3 ? v.slice(0, 3).join(', ') + ` +${v.length - 3}` : v.join(', ')) : (window.AngorTr || (x => x))(none); };
    el.addEventListener('change', () => { sum(); if (onChange) onChange(); }); sum();
    const qi = el.querySelector('.ms-q');
    if (qi) qi.oninput = () => { const t = qi.value.trim().toLowerCase(); el.querySelectorAll('.ms-list label').forEach(l => { l.hidden = !!t && !(' ' + l.dataset.txt).includes(' ' + t); }); };
  }
  // v0.141 : un menu déroulant posé par-dessus la page se ferme d'un clic ailleurs ou avec Échap
  document.addEventListener('click', ev => { document.querySelectorAll('details.ms[open]').forEach(d => { if (!d.contains(ev.target) && !d.closest('dialog')) d.open = false; }); });
  document.addEventListener('keydown', ev => { if (ev.key !== 'Escape') return; const d = ev.target.closest && ev.target.closest('details.ms[open]'); if (d) { d.open = false; d.querySelector('summary').focus(); ev.preventDefault(); ev.stopPropagation(); } }, true);
  const checked = (root, id) => [...root.querySelectorAll(`#${id} input[type=checkbox]:checked`)].map(x => x.value);
  /* v0.141 : un seul menu déroulant pour les zones, d'abord les régions Angor puis tous les pays (recherche commune).
     Un pays compris dans une région cochée est marqué « inclus » ; le résumé donne le nombre de pays couverts. */
  function multiZones(id, label, regions, countries, france) {
    const sr = new Set(regions), sc = new Set(countries), tr = window.AngorTr || (x => x);
    const reg = Z().regions.map(r => `<label data-name="${esc(EN() ? r.en : r.fr)}" data-txt="${esc(((EN() ? r.en : r.fr) + ' ' + r.id).toLowerCase())}"><input type="checkbox" data-kind="r" value="${esc(r.id)}" ${sr.has(r.id) ? 'checked' : ''}> <span>${esc(EN() ? r.en : r.fr)}</span> <span class="hint">${r.countries.length} ${EN() ? 'countries' : 'pays'}</span></label>`).join('');
    const cty = Object.keys(Z().countries).sort((a, b) => countryName(a).localeCompare(countryName(b), EN() ? 'en' : 'fr'))
      .map(c => `<label data-name="${esc(countryName(c))}" data-c="${esc(c)}" data-txt="${esc((countryName(c) + ' ' + c).toLowerCase())}"><input type="checkbox" data-kind="c" value="${esc(c)}" ${sc.has(c) ? 'checked' : ''}> <span>${esc(countryName(c))}</span> <span class="hint">${esc(c)}</span><span class="ms-via"></span></label>`).join('');
    return `<details class="ms ms-zones" id="${id}"><summary><span class="ms-l">${esc(label)}</span><span class="ms-v" data-sum></span></summary><div class="ms-p">
      <input class="i ms-q" type="search" placeholder="${esc(tr('Rechercher une région ou un pays…'))}" aria-label="Rechercher">
      <div class="ms-list"><div class="ms-g" data-g="r">${esc(tr('Régions'))}</div>${reg}${france ? `<div class="ms-g" data-g="f">${esc(tr('Régions de France'))}</div>${frRegs().map(r => `<label data-name="${esc(r.name)}" data-c="${esc(r.id)}" data-txt="${esc((r.name + ' france').toLowerCase())}"><input type="checkbox" data-kind="f" value="${esc(r.id)}" ${sc.has(r.id) ? 'checked' : ''}> <span>${esc(r.name)}</span><span class="ms-via"></span></label>`).join('')}` : ''}<div class="ms-g" data-g="c">${esc(tr('Tous les pays'))}</div>${cty}</div>
      <div class="ms-foot"><button type="button" class="btn small" data-clear>${esc(tr('Tout décocher'))}</button><span class="hint" data-count></span></div></div></details>`;
  }
  function zonesChecked(root, id) {
    const v = k => [...root.querySelectorAll(`#${id} input[data-kind=${k}]:checked`)].map(x => x.value);
    return { regions: v('r'), countries: [...v('c'), ...v('f')] };
  }
  function zoneCountries(z) {
    const out = [];
    z.regions.forEach(r => ((Z().regions.find(x => x.id === r) || {}).countries || []).forEach(c => { if (!out.includes(c)) out.push(c); }));
    z.countries.forEach(c => { if (!out.includes(c)) out.push(c); });
    return out;
  }
  function watchPick(st) {   // avant la v0.141 : seulement watch_countries (liste de codes)
    if (st.watch_regions || st.watch_countries_pick) return { regions: st.watch_regions || [], countries: st.watch_countries_pick || [] };
    return { regions: [], countries: st.watch_countries || ['FR'] };
  }
  function bindZones(root, id, none) {
    const el = root.querySelector('#' + id); if (!el) return;
    const tr = window.AngorTr || (x => x);
    const sum = () => {
      const z = zonesChecked(root, id), n = new Set(zoneCountries(z).map(c => c.slice(0, 2))).size;
      const via = {}; z.regions.forEach(r => ((Z().regions.find(x => x.id === r) || {}).countries || []).forEach(c => { via[c] = via[c] || regionName(r); }));
      el.querySelectorAll('label[data-c]').forEach(l => { const v = via[l.dataset.c]; l.classList.toggle('inc', !!v); l.querySelector('.ms-via').textContent = v ? ' · ' + (EN() ? 'included: ' : 'inclus : ') + v : ''; });
      const names = [...z.regions.map(regionName), ...z.countries.map(countryName)];
      el.querySelector('[data-sum]').textContent = names.length ? (names.length > 3 ? names.slice(0, 3).join(', ') + ` +${names.length - 3}` : names.join(', ')) + ` · ${n} ${EN() ? (n === 1 ? 'country' : 'countries') : 'pays'}` : tr(none);
      el.querySelector('[data-count]').textContent = n ? `${n} ${EN() ? (n === 1 ? 'country covered' : 'countries covered') : (n === 1 ? 'pays couvert' : 'pays couverts')}` : '';
    };
    el.addEventListener('change', sum); sum();
    el.querySelector('[data-clear]').onclick = () => { el.querySelectorAll('input[type=checkbox]').forEach(x => { x.checked = false; }); sum(); el.dispatchEvent(new Event('input', { bubbles: true })); };
    const qi = el.querySelector('.ms-q');
    qi.oninput = () => { const t = qi.value.trim().toLowerCase();
      el.querySelectorAll('.ms-list label').forEach(l => { l.hidden = !!t && !(' ' + l.dataset.txt).includes(' ' + t); });
      el.querySelectorAll('.ms-g').forEach(g => { const k = g.dataset.g; g.hidden = !!t && ![...el.querySelectorAll(`.ms-list label:has(input[data-kind=${k}])`)].some(l => !l.hidden); }); };
  }
  // une fenêtre modale commune (plateau, bundle, famille)
  function openDialog(id, title, body, foot) {
    const dlg = document.createElement('dialog'); dlg.className = 'dlg'; dlg.setAttribute('aria-labelledby', id + '-t');
    dlg.innerHTML = `<form method="dialog" id="${id}"><div class="dlg-h"><h2 id="${id}-t">${title}</h2><button type="button" class="btn small" data-close aria-label="Fermer">✕</button></div>
      <div class="dlg-b">${body}<div data-m></div></div><div class="dlg-f">${foot}</div></form>`;
    document.body.appendChild(dlg);
    const close = () => { dlg.close(); dlg.remove(); };
    dlg.querySelectorAll('[data-close]').forEach(b => { b.onclick = close; });
    dlg.addEventListener('cancel', ev => { ev.preventDefault(); close(); });
    return { dlg, close, err: m => { dlg.querySelector('[data-m]').innerHTML = `<div class="msg err">${esc(m)}</div>`; } };
  }
  const FOOT = (del) => `${del ? `<button type="button" class="btn bad" data-del style="margin-right:auto">${del}</button>` : ''}<button type="button" class="btn" data-close>Annuler</button><button class="btn primary" data-save>Enregistrer</button>`;
  // v0.194 : métiers connus = codes visés par les hausses des scénarios, plus les plateaux qui n'ont pas de métier
  const trades = () => [...new Set([...S.patterns.flatMap(p => Object.keys(p.impacts || {})), ...S.desks.filter(x => !deskProfile(x.id).trade).map(x => x.code)])].sort();
  function deskDialog(d, from) {
    d = d || { active: true, thresholds: {} };
    const p = from ? Object.assign(deskProfile(from.id), { regions: [], countries: [], emails: [], trade: deskProfile(from.id).trade || from.code }) : d.id ? deskProfile(d.id) : deskProfile('__new__'), t = d.thresholds || {}, auto = p.mode !== 'pick';
    const { dlg, close, err } = openDialog('f-desk', d.id ? `Plateau ${esc(d.code)}` : 'Nouveau plateau', `
        <div class="grid2"><label class="f">Nom du plateau<input class="i" id="dk-name" required maxlength="80" value="${esc(d.name || '')}" placeholder="Ex. Habitation Sud-Ouest"></label>
          <label class="f">Code (2 à 12 caractères)<input class="i" id="dk-code" required maxlength="12" pattern="[A-Za-z0-9_\\-]{2,12}" value="${esc(d.code || '')}" placeholder="HAB"></label></div>
        <label class="f">Métier du plateau<select class="i" id="dk-trade"><option value="">Son propre code</option>${trades().filter(c => c !== d.code).map(c => `<option value="${esc(c)}" ${p.trade === c ? 'selected' : ''}>${esc(c)}</option>`).join('')}</select></label>
        <p class="hint" style="margin:0">Pour un centre d'appels par pays : créez un plateau par centre (HAB-ES, HAB-IT…), donnez-leur le même métier (HAB) et leurs propres zones. Chacun reprend les hausses prévues pour ce métier, seulement quand la zone touchée est dans son périmètre.</p>
        <label class="desks"><input type="checkbox" id="dk-active" ${d.active !== false ? 'checked' : ''}> Plateau actif</label>
        <h3>Qui reçoit les alertes</h3>
        <div class="dk-mails"><label class="f">Adresses e-mail (une par ligne)<textarea class="i" id="dk-mails" rows="3" placeholder="plateau@exemple.fr">${esc(p.emails.join('\n'))}</textarea></label>
          <label class="f">Langue des e-mails<select class="i" id="dk-lang"><option value="">Comme la liste générale</option><option value="fr" ${p.lang === 'fr' ? 'selected' : ''}>Français</option><option value="en" ${p.lang === 'en' ? 'selected' : ''}>English</option></select></label></div>
        <p class="hint" style="margin:0">Adresses professionnelles uniquement. La liste générale (onglet Organisation & e-mails) reçoit déjà toutes les pré-alertes : une adresse présente dans les deux ne reçoit qu'un e-mail.</p>
        <label class="desks"><input type="checkbox" id="dk-digest" ${p.digest ? 'checked' : ''}> Point du matin</label>
        <p class="hint" style="margin:0">Un seul e-mail par jour, après 7 h : les pré-alertes auxquelles personne n'a répondu, et les scénarios qui approchent de leur seuil dans ses zones. Rien à signaler : pas d'e-mail.</p>
        <h3>Risques suivis par ce plateau</h3>
        <div class="dk-mode" role="radiogroup" aria-label="Risques suivis">
          <label><input type="radio" name="dk-mode" value="auto" ${auto ? 'checked' : ''}> <span><strong>Automatique</strong><br><span class="hint">les pré-alertes de pics d'appels qui annoncent un impact sur ce plateau</span></span></label>
          <label><input type="radio" name="dk-mode" value="pick" ${auto ? '' : 'checked'}> <span><strong>Choisis</strong><br><span class="hint">des bundles, des familles de risques et/ou des risques Angor un par un</span></span></label></div>
        <div id="dk-pick" ${auto ? 'hidden' : ''}>
          ${multi('dk-bun', 'Bundles de risques', bundleOpts(), p.bundles, false)}
          ${bundles().length ? '' : '<p class="hint" style="margin:0">Aucun bundle : créez-en dans l\'onglet Risques & bundles.</p>'}
          ${multi('dk-fam', 'Familles de risques', famOpts(), p.families, false)}
          ${multi('dk-risk', 'Risques un par un', riskOpts(), p.risks, true)}
          <label class="desks"><input type="checkbox" id="dk-impact" ${p.impact ? 'checked' : ''}> Recevoir aussi les pré-alertes de pics d'appels qui annoncent un impact sur ce plateau</label>
          <p class="hint" id="dk-sum" style="margin:4px 0 0"></p>
          <div class="evbox"><label class="desks"><input type="checkbox" id="dk-ev" ${p.events.on ? 'checked' : ''}> Alertes événements</label>
            <p class="hint" style="margin:0 0 6px">Un e-mail à chaque nouvel événement de la carte Angor d'un de ces risques, dans les zones du plateau (sans zone choisie : les pays suivis de l'organisation). Avec les mêmes boutons de retour que les pré-alertes.</p>
            <label class="f" style="max-width:340px">Gravité minimale des alertes événements<select class="i" id="dk-evsev">${[[2, 'Modérée et plus'], [3, 'Élevée et plus'], [4, 'Critique seulement']].map(([v, l]) => `<option value="${v}" ${+p.events.min_sev === v ? 'selected' : ''}>${l}</option>`).join('')}</select></label></div></div>
        <h3>Zones couvertes</h3>
        ${multiZones('dk-zones', 'Régions puis pays', p.regions, p.countries, true)}
        <div class="row" style="margin-top:8px"><button type="button" class="btn small" id="dk-try">Essayer ce périmètre</button> <span class="hint">sans rien enregistrer ni envoyer</span></div><div id="dk-try-out" role="status"></div>
        <p class="hint" style="margin:4px 0 0">Pour un centre local, cochez une ou plusieurs régions de France : un fait national (grève, jour férié) compte pour toutes. Aucune zone : partout. Sinon, le plateau ne reçoit que les pré-alertes dont au moins un indice est situé dans ses zones (les indices sans lieu, comme une hausse de ses propres appels, comptent toujours). Les pays choisis ici s'ajoutent aux pays suivis de l'organisation pour l'évaluation des scénarios.</p>
        <details class="dlg-adv"${d.id ? '' : ' open'}><summary><strong>Capacité et seuils KPI du plateau</strong></summary>
          <div class="grid2"><label class="f">Capacité normale (appels traités / 30 min)<input class="i" id="dk-cap" type="number" min="0" step="1" value="${esc(d.base_capacity ?? '')}"></label>
            <label class="f">Taux de réponse minimal (%)<input class="i" id="dk-ar" type="number" min="0" max="100" value="${esc(t.answer_rate_min ?? 80)}"></label>
            <label class="f">Attente moyenne maximale (s)<input class="i" id="dk-wait" type="number" min="0" value="${esc(t.avg_wait_max_s ?? 120)}"></label>
            <label class="f">Abandon maximal (%)<input class="i" id="dk-ab" type="number" min="0" max="100" value="${esc(t.abandon_max ?? 8)}"></label></div>
          <p class="hint" style="margin:0">Les seuils déclenchent l'alerte KPI du plateau ; la capacité sert à estimer le manque d'agents face au pic annoncé.</p></details>`, FOOT(''));
    const pick = () => ({ bundles: checked(dlg, 'dk-bun'), families: checked(dlg, 'dk-fam'), risks: checked(dlg, 'dk-risk') });
    const summary = () => { const rs = R().expand(S.org.settings || {}, pick());
      dlg.querySelector('#dk-sum').textContent = rs.length ? `${rs.length} ${EN() ? 'risk(s) followed' : 'risque(s) suivi(s)'} : ${rs.map(R().name).join(', ')}.` : (EN() ? 'No risk chosen yet.' : 'Aucun risque choisi pour l\'instant.'); };
    bindMulti(dlg, 'dk-bun', 'aucun', summary); bindMulti(dlg, 'dk-fam', 'aucune', summary); bindMulti(dlg, 'dk-risk', 'aucun', summary); summary();
    bindZones(dlg, 'dk-zones', 'Partout');
    dlg.querySelector('#dk-try').onclick = ev => tryScope(ev.target, dlg.querySelector('#dk-try-out'), () => {
      const mode = dlg.querySelector('[name=dk-mode]:checked').value;
      return { code: dlg.querySelector('#dk-code').value.trim().toUpperCase(), trade: dlg.querySelector('#dk-trade').value, mode, risks: mode === 'pick' ? R().expand(S.org.settings || {}, pick()) : [],
        impact: dlg.querySelector('#dk-impact').checked, countries: zoneCountries(zonesChecked(dlg, 'dk-zones')), events: { on: dlg.querySelector('#dk-ev').checked, min_sev: +dlg.querySelector('#dk-evsev').value } };
    });
    dlg.querySelectorAll('[name=dk-mode]').forEach(r => { r.onchange = () => { dlg.querySelector('#dk-pick').hidden = dlg.querySelector('[name=dk-mode]:checked').value !== 'pick'; }; });
    dlg.querySelector('form').onsubmit = async ev => {
      ev.preventDefault();
      const v = id => dlg.querySelector(id).value.trim(), num = x => x === '' ? null : Number(x);
      const code = v('#dk-code').toUpperCase(), name = v('#dk-name');
      if (!name || !/^[A-Z0-9_-]{2,12}$/.test(code)) return err('Nom et code (2 à 12 lettres ou chiffres) obligatoires.');
      if (S.desks.some(x => x.code.toUpperCase() === code && x.id !== d.id)) return err(`Le code ${code} est déjà pris par un autre plateau.`);
      const raw = dlg.querySelector('#dk-mails').value, list = emails(raw), bad = raw.split(/[\s,;]+/).filter(x => x && !MAIL.test(x));
      if (bad.length) return err(`Adresse(s) non valable(s) : ${bad.slice(0, 3).join(', ')}.`);
      const body = { code, name, active: dlg.querySelector('#dk-active').checked, base_capacity: num(v('#dk-cap')),
        thresholds: Object.assign({}, t, { answer_rate_min: num(v('#dk-ar')), avg_wait_max_s: num(v('#dk-wait')), abandon_max: num(v('#dk-ab')) }) };
      const mode = dlg.querySelector('[name=dk-mode]:checked').value, pk = mode === 'pick' ? pick() : { bundles: [], families: [], risks: [] };
      if (mode === 'pick' && !R().expand(S.org.settings || {}, pk).length && !dlg.querySelector('#dk-impact').checked) return err('Choisissez au moins un bundle, une famille ou un risque, ou revenez à « Automatique ».');
      const old = ((S.org.settings || {}).desk_alerts || {})[d.id] || {};
      const prof = Object.assign({}, old, pk, { emails: list, mode, impact: mode === 'pick' ? dlg.querySelector('#dk-impact').checked : true,
        events: { on: mode === 'pick' && dlg.querySelector('#dk-ev').checked, min_sev: +dlg.querySelector('#dk-evsev').value },   // v0.135
        regions: zonesChecked(dlg, 'dk-zones').regions, countries: zonesChecked(dlg, 'dk-zones').countries, patterns: [], sets: [] });   // anciens choix par scénario remplacés
      prof.digest = dlg.querySelector('#dk-digest').checked;
      delete prof.trade; if (dlg.querySelector('#dk-trade').value) prof.trade = dlg.querySelector('#dk-trade').value;
      delete prof.lang; if (dlg.querySelector('#dk-lang').value) prof.lang = dlg.querySelector('#dk-lang').value;
      const btn = dlg.querySelector('[data-save]'); btn.disabled = true;
      try {
        let id = d.id;
        if (id) await A.rest(`ops_desks?id=eq.${q(id)}`, { method: 'PATCH', body });
        else { const [row] = await A.rest('ops_desks', { method: 'POST', body: Object.assign({ org_id: S.org.id }, body) }); id = row && row.id; }
        if (!id) throw new Error('Plateau non créé.');
        const st = Object.assign({}, S.org.settings || {});
        st.desk_alerts = Object.assign({}, st.desk_alerts || {}, { [id]: prof });
        st.desk_emails = Object.assign({}, st.desk_emails || {});
        if (list.length) st.desk_emails[id] = list; else delete st.desk_emails[id];   // miroir pour le robot d'avant la v0.127
        await saveSettings(st);
        close(); await loadOrg(); render(); msg(`Plateau ${code} enregistré.`, 'ok');
      } catch (e) { btn.disabled = false; err(e.message); }
    };
    dlg.showModal();
    if (!d.id) dlg.querySelector('#dk-name').focus();
  }
  /* v0.199 : ce que ce plateau aurait reçu avec les réglages affichés (pré-alertes créées sur 30 jours, événements encore en mémoire). */
  async function tryScope(btn, out, read) {
    btn.disabled = true; out.innerHTML = '<p class="hint">Calcul…</p>';
    try {
      const d = read(), since = new Date(Date.now() - 30 * 86400000).toISOString(), st = S.org.settings || {};
      const [signals] = await Promise.all([A.rest(`ops_signals?select=id,title,created_at,evidence&org_id=eq.${q(S.org.id)}&nature=eq.prevision&source=like.Anticipation*&created_at=gte.${q(since)}&order=created_at.desc&limit=500`),
        window.VS_DATA || !window.AngorVault ? null : window.AngorVault.script('data/data.js').catch(() => null)]);
      const events = (window.VS_DATA || {}).events || [], r = window.AngorAnticipation.replay(d, { signals, patterns: S.patterns, events, watch: zoneCountries(watchPick(st)) });
      const days = events.length ? Math.max(1, Math.round((Date.now() - Math.min(...events.map(e => Date.parse(e.date) || Date.now()))) / 86400000)) : 0, perDay = days ? Math.round(r.evt.length / days * 10) / 10 : 0;
      const tr = window.AngorTr || (x => x), en = EN(), loc = en ? 'en-GB' : 'fr-FR', day = x => new Date(x).toLocaleString(loc, { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
      const list = (xs, f) => xs.length ? `<ul class="try" translate="no">${xs.slice(0, 5).map(f).join('')}${xs.length > 5 ? `<li>+ ${xs.length - 5}</li>` : ''}</ul>` : '';
      out.innerHTML = `<div class="msg info"><p style="margin:0"><strong>${r.pre.length}</strong> ${en ? `of the ${signals.length} pre-alerts of the last 30 days` : `des ${signals.length} pré-alertes des 30 derniers jours`}</p>${list(r.pre, s => `<li>${esc(day(s.created_at))} · ${esc(s.title)}</li>`)}
        ${d.mode === 'pick' && d.events.on ? `<p style="margin:6px 0 0"><strong>${r.evt.length}</strong> ${en ? `event(s) over ${days} day(s), about ${perDay} per day` : `événement(s) sur ${days} jour(s), soit environ ${perDay.toLocaleString(loc)} par jour`}</p>${list(r.evt.sort((a, b) => (b.severity || 0) - (a.severity || 0)), e => `<li>${esc(day(e.date))} · ${esc(e.place || e.country)} · ${esc(window.AngorTitle ? window.AngorTitle(e) : e.title)}</li>`)}` : ''}
        ${perDay > 10 ? `<p style="margin:6px 0 0">${esc(tr('Beaucoup d\'e-mails : relevez la gravité minimale ou resserrez les zones.'))}</p>` : !r.pre.length && !r.evt.length ? `<p style="margin:6px 0 0">${esc(tr('Rien sur la période : vérifiez le métier, les risques suivis et les zones.'))}</p>` : ''}</div>`;
    } catch (e) { out.innerHTML = `<div class="msg err">${esc(e.message)}</div>`; }
    btn.disabled = false;
  }
  // attribue (ou retire) un bundle ou une famille aux plateaux cochés dans sa fenêtre
  function assign(st, key, id, want) {
    const da = Object.assign({}, st.desk_alerts || {});
    S.desks.forEach(d => {
      const cur = Object.assign({}, da[d.id] || {}), list = cur[key] || [], has = list.includes(id);
      if (want.has(d.id) && !has) da[d.id] = Object.assign(cur, { mode: 'pick', impact: cur.impact !== false, [key]: [...list, id], emails: cur.emails || deskProfile(d.id).emails });
      if (!want.has(d.id) && has) da[d.id] = Object.assign(cur, { [key]: list.filter(x => x !== id) });
    });
    st.desk_alerts = da;
  }
  function bundleDialog(b) {
    b = b || { name: '', note: '', families: [], risks: [] };
    const users = new Set(S.desks.filter(d => b.id && deskProfile(d.id).bundles.includes(b.id)).map(d => d.id));
    const { dlg, close, err } = openDialog('f-bun', b.id ? 'Bundle de risques' : 'Nouveau bundle de risques', `
        <label class="f">Nom du bundle<input class="i" id="bu-name" required maxlength="60" value="${esc(b.name)}" placeholder="Ex. Voyageurs à l'étranger"></label>
        <label class="f">Description (facultative)<input class="i" id="bu-note" maxlength="200" value="${esc(b.note || '')}" placeholder="Ce que couvre le bundle, pour qui"></label>
        <h3>Contenu du bundle</h3>
        ${multi('bu-fam', 'Familles de risques', famOpts(), b.families || [], false)}
        ${multi('bu-risk', 'Risques un par un', riskOpts(), b.risks || [], true)}
        <p class="hint" id="bu-sum" style="margin:4px 0 0"></p>
        <h3>Plateaux qui l'utilisent</h3>
        ${S.desks.length ? multi('bu-desks', 'Plateaux', S.desks.map(d => [d.id, `${d.code} · ${d.name}`, d.active !== false ? '' : 'inactif']), [...users], false) : '<p class="hint">Aucun plateau.</p>'}
        <p class="hint" style="margin:4px 0 0">Un plateau coché passe en mode « Choisis » et garde ses autres choix ; ses zones restent les siennes.</p>`, FOOT(b.id ? 'Supprimer' : ''));
    const pk = () => ({ families: checked(dlg, 'bu-fam'), risks: checked(dlg, 'bu-risk') });
    const summary = () => { const rs = R().expand(S.org.settings || {}, pk()); dlg.querySelector('#bu-sum').textContent = rs.length ? `${rs.length} ${EN() ? 'risk(s)' : 'risque(s)'} : ${rs.map(R().name).join(', ')}.` : ''; };
    bindMulti(dlg, 'bu-fam', 'aucune', summary); bindMulti(dlg, 'bu-risk', 'aucun', summary); bindMulti(dlg, 'bu-desks', 'aucun'); summary();
    const finish = async (st, ok) => { await saveSettings(st); close(); await loadOrg(); render(); msg(ok, 'ok'); };
    const del = dlg.querySelector('[data-del]');
    if (del) del.onclick = async () => {
      if (del.dataset.confirm !== '1') { del.dataset.confirm = '1'; del.textContent = users.size ? `Confirmer (retiré de ${users.size} plateau(x))` : 'Confirmer'; return; }
      const st = Object.assign({}, S.org.settings || {}); assign(st, 'bundles', b.id, new Set()); st.risk_bundles = bundles().filter(x => x.id !== b.id);
      try { await finish(st, 'Bundle supprimé.'); } catch (e) { err(e.message); }
    };
    dlg.querySelector('form').onsubmit = async ev => {
      ev.preventDefault();
      const name = dlg.querySelector('#bu-name').value.trim(), c = pk();
      if (!name) return err('Donnez un nom au bundle.');
      if (!c.families.length && !c.risks.length) return err('Choisissez au moins une famille ou un risque.');
      if (bundles().some(x => x.name.toLowerCase() === name.toLowerCase() && x.id !== b.id)) return err('Un autre bundle porte déjà ce nom.');
      const id = b.id || newId('rb_'), item = Object.assign({ id, name, note: dlg.querySelector('#bu-note').value.trim() }, c);
      const st = Object.assign({}, S.org.settings || {});
      st.risk_bundles = b.id ? bundles().map(x => x.id === id ? item : x) : [...bundles(), item];
      if (S.desks.length) assign(st, 'bundles', id, new Set(checked(dlg, 'bu-desks')));
      dlg.querySelector('[data-save]').disabled = true;
      try { await finish(st, `Bundle « ${name} » enregistré.`); } catch (e) { dlg.querySelector('[data-save]').disabled = false; err(e.message); }
    };
    dlg.showModal();
    if (!b.id) dlg.querySelector('#bu-name').focus();
  }
  function familyDialog(f) {
    f = f || { name: '', note: '', risks: [] };
    const { dlg, close, err } = openDialog('f-fam', f.id ? 'Famille de risques' : 'Nouvelle famille de risques', `
        <label class="f">Nom de la famille<input class="i" id="fa-name" required maxlength="60" value="${esc(f.name)}" placeholder="Ex. Risques industriels"></label>
        <label class="f">Description (facultative)<input class="i" id="fa-note" maxlength="200" value="${esc(f.note || '')}" placeholder="Ce que regroupe la famille"></label>
        ${multi('fa-risk', 'Risques de la famille', riskOpts(), f.risks || [], true)}
        <p class="hint" style="margin:4px 0 0">Une famille modifiée met à jour les bundles et les plateaux qui l'utilisent.</p>`, FOOT(f.id ? 'Supprimer' : ''));
    bindMulti(dlg, 'fa-risk', 'aucun');
    const finish = async (st, ok) => { await saveSettings(st); close(); await loadOrg(); render(); msg(ok, 'ok'); };
    const own = () => (S.org.settings || {}).risk_families || [];
    const del = dlg.querySelector('[data-del]');
    if (del) del.onclick = async () => {
      if (del.dataset.confirm !== '1') { del.dataset.confirm = '1'; del.textContent = 'Confirmer'; return; }
      const st = Object.assign({}, S.org.settings || {}); assign(st, 'families', f.id, new Set());
      st.risk_families = own().filter(x => x.id !== f.id);
      st.risk_bundles = bundles().map(b => Object.assign({}, b, { families: (b.families || []).filter(x => x !== f.id) }));
      try { await finish(st, 'Famille supprimée.'); } catch (e) { err(e.message); }
    };
    dlg.querySelector('form').onsubmit = async ev => {
      ev.preventDefault();
      const name = dlg.querySelector('#fa-name').value.trim(), risks = checked(dlg, 'fa-risk');
      if (!name) return err('Donnez un nom à la famille.');
      if (!risks.length) return err('Cochez au moins un risque.');
      if (fams().some(x => x.name.toLowerCase() === name.toLowerCase() && x.id !== f.id)) return err('Une autre famille porte déjà ce nom.');
      const id = f.id || newId('rf_'), item = { id, name, note: dlg.querySelector('#fa-note').value.trim(), risks };
      const st = Object.assign({}, S.org.settings || {});
      st.risk_families = f.id ? own().map(x => x.id === id ? item : x) : [...own(), item];
      dlg.querySelector('[data-save]').disabled = true;
      try { await finish(st, `Famille « ${name} » enregistrée.`); } catch (e) { dlg.querySelector('[data-save]').disabled = false; err(e.message); }
    };
    dlg.showModal();
    if (!f.id) dlg.querySelector('#fa-name').focus();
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
    // une case par métier : les plateaux rattachés à un métier suivent sa hausse, sauf s'ils ont déjà la leur
    const impactCodes = p => [...new Set([...S.desks.filter(d => d.active && (!deskProfile(d.id).trade || (p.impacts || {})[d.code] != null)).map(d => d.code), ...S.desks.filter(d => d.active).map(d => deskProfile(d.id).trade).filter(Boolean)])];
    const pz = code => ((S.org.settings || {}).pattern_zones || {})[code] || {};
    const card = p => `<div class="card" data-p="${esc(p.id || '')}"><div class="grid2">
        <label class="f">Nom<input class="i" data-f="name" required maxlength="120" value="${esc(p.name || '')}"></label>
        <label class="f">Code<input class="i" data-f="code" required maxlength="16" value="${esc(p.code || '')}"></label>
        <label class="f">Famille des dossiers (sert à l'apprentissage)<input class="i" data-f="family" list="fam-dl" maxlength="80" value="${esc(p.family || '')}"></label>
        <div class="row"><label class="f" style="flex:1">Horizon (heures)<input class="i" data-f="window_h" type="number" min="6" max="336" value="${esc(p.window_h ?? 48)}"></label>
          <label class="f" style="flex:1">Seuil de pré-alerte<input class="i" data-f="threshold" type="number" min="0.5" step="0.5" value="${esc(p.threshold ?? 4)}"></label>
          <label class="desks" style="margin-top:18px"><input type="checkbox" data-f="active" ${p.active !== false ? 'checked' : ''}> actif</label></div></div>
      <label class="f">Effet du scénario<select class="i" data-f="effect"><option value="demande" ${p.effect !== 'capacite' ? 'selected' : ''}>Hausse de la demande (afflux d'appels)</option><option value="capacite" ${p.effect === 'capacite' ? 'selected' : ''}>Baisse de nos moyens (capacité réduite)</option></select></label>
      <h3>${p.effect === 'capacite' ? 'Baisse de capacité par plateau (%)' : 'Hausse attendue par plateau (%)'}</h3><div class="row">${impactCodes(p).map(c => `<label class="f" style="margin:0">${esc(c)}<input class="i num" data-impact="${esc(c)}" type="number" min="0" max="500" value="${esc((p.impacts || {})[c] ?? '')}"></label>`).join('')}</div>
      <h3>Zones où ce scénario s'applique</h3>${multiZones('pz-' + (p.id || 'new'), 'Régions puis pays', pz(p.code).regions || [], pz(p.code).countries || [])}
      <p class="hint" style="margin:4px 0 0">Aucune zone : partout. Sinon, seuls les indices situés dans ces pays comptent. Exemple : tempête limitée à la France tant que vos plateaux Habitation et Auto ne couvrent qu'elle.</p>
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
    [...S.patterns, {}].forEach(p => bindZones(el, 'pz-' + (p.id || 'new'), 'Partout'));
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
      const zs = zonesChecked(box, 'pz-' + (id || 'new')), all = Object.assign({}, (S.org.settings || {}).pattern_zones || {});
      if (zs.regions.length + zs.countries.length) all[body.code] = zs; else delete all[body.code];
      act(b, async () => {
        await (id ? A.rest(`ops_patterns?id=eq.${q(id)}`, { method: 'PATCH', body }) : A.rest('ops_patterns', { method: 'POST', body: Object.assign({ org_id: S.org.id }, body) }));
        await saveSettings(Object.assign({}, S.org.settings || {}, { pattern_zones: all }));
      }, 'Scénario enregistré.');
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
