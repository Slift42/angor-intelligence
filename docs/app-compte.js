/* Angor Intelligence – carte : compte, préférences enregistrées, safety check (v0.229, sorti de app.js).
   Appelé une fois par app.js, qui lui donne « HUB » : ses fonctions et son état. Les noms repris ci-dessous ne changent jamais ;
   ceux écrits « HUB.nom » peuvent changer (état) ou sont définis plus loin dans app.js. */
window.AngorAppCompte = function (HUB) {
  'use strict';
  const { $, COUNTRIES, PARAMS, PROFILES_UI, applyGuest, computeProximity, esc, icon, persist, renderAll, renderBrief, renderMobileNav, renderTabs, setMember,
    state, store, t, toast } = HUB;

  /* ------------------------------------------------------------------ compte, préférences, safety check */
  const ACC = { profile: null, ops: null, pendingUsers: 0 };   // ops : {rank, role} si l'utilisateur a accès à Angor Coordination
  const initials = p => esc((p.full_name || p.email || '?').trim().split(/\s+/).map(x => x[0]).slice(0, 2).join('').toUpperCase());
  /* Menu du compte (v0.38) : un clic sur l'avatar ouvre Mon compte, Angor Coordination (centre de pilotage, back-office)
     et l'administration selon les droits ; sans session, l'avatar mène toujours à la page de connexion. */
  function renderAcctMenu() {
    const pop = $('#acct-pop'), btn = $('#btn-account'), p = ACC.profile;
    if (!pop || !btn) return;
    const ok = p && p.status === 'approved', R = t('am_roles');
    const item = (href, ic, label, sub, extra = '', cls = '') => `<a role="menuitem" class="${cls}" href="${href}">${icon(ic, 18)}<span>${esc(label)}</span>${extra || '<span></span>'}${sub ? `<span class="ap-sub">${esc(sub)}</span>` : ''}</a>`;
    if (!p) { pop.innerHTML = ''; pop.hidden = true; return; }
    const role = p.role === 'admin' ? R.admin : ACC.ops && R[ACC.ops.role];
    let h = `<div class="ap-head"><span class="avatar${ok ? '' : ' pending'}">${initials(p)}</span><span class="ap-who"><b>${esc(p.full_name || p.email || '')}</b>
      <span>${esc(ok ? (p.organization || p.email || '') : t('acc_pending'))}</span></span>${role ? `<span class="ap-role">${esc(role)}</span>` : ''}</div>`;
    h += item('compte.html', 'user', t('m_account'), ok ? t('am_account_sub') : t('am_pending_sub'));
    if (ok && ACC.ops) {
      h += `<div class="ap-sec">${esc(t('am_ops'))}</div>`;
      h += item('coordination.html', 'radar', t('am_center'), t('am_center_sub'), '', 'ops');
      if (ACC.ops.rank >= 5) h += item('coordination-admin.html', 'settings-2', t('am_bo'), t('am_bo_sub'), '', 'ops');
    }
    if (ok && p.role === 'admin') {
      h += `<div class="ap-sec">${esc(t('am_platform'))}</div>`;
      h += item('admin.html', 'shield', t('m_admin'), t('am_admin_sub'), ACC.pendingUsers ? `<span class="ap-badge">${esc(t('am_to_validate', ACC.pendingUsers))}</span>` : '');
    }
    h += `<div class="ap-sep"></div><button type="button" role="menuitem" data-acct="logout">${icon('log-out', 18)}<span>${esc(t('am_logout'))}</span><span></span></button>`;
    pop.innerHTML = h;
  }
  function bindAcctMenu() {
    const btn = $('#btn-account'), pop = $('#acct-pop');
    if (!btn || !pop || btn.dataset.menu) return;
    btn.dataset.menu = '1';
    const close = () => { pop.hidden = true; btn.setAttribute('aria-expanded', 'false'); };
    btn.addEventListener('click', ev => {
      if (!ACC.profile) return;                     // pas de session : lien direct vers la connexion
      ev.preventDefault(); ev.stopPropagation();
      renderAcctMenu();
      pop.hidden = !pop.hidden; btn.setAttribute('aria-expanded', String(!pop.hidden));
      if (!pop.hidden) { const f = pop.querySelector('a,button'); if (f) f.focus(); }
    });
    pop.addEventListener('click', async ev => {
      const b = ev.target.closest('[data-acct="logout"]'); if (!b) return;
      b.disabled = true;
      try { await window.AngorAccount.signOut(); } catch (e) { /* session déjà close */ }
      store.set('vs-member', false); location.reload();
    });
    pop.addEventListener('keydown', ev => {
      const items = [...pop.querySelectorAll('a,button')], i = items.indexOf(document.activeElement);
      if (ev.key === 'Escape') { close(); btn.focus(); }
      else if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); const n = items[(i + (ev.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length]; if (n) n.focus(); }
    });
    document.addEventListener('click', ev => { if (!pop.hidden && !ev.target.closest('.acct-wrap')) close(); });
  }
  /* droits Angor Coordination (rôle le plus élevé parmi les organisations) et comptes en attente pour l'administrateur */
  async function loadAcctRights(A, p) {
    const RANK = { ops_admin: 5, coordinator: 4, supervisor: 3, agent: 2, viewer: 1 };
    try {
      const mine = await A.rest(`ops_members?select=ops_role&user_id=eq.${encodeURIComponent(p.id)}`) || [];
      const best = mine.map(m => m.ops_role).sort((a, b) => (RANK[b] || 0) - (RANK[a] || 0))[0];
      ACC.ops = p.role === 'admin' ? { rank: 5, role: best || 'ops_admin' } : best ? { rank: RANK[best] || 0, role: best } : null;
    } catch (e) { ACC.ops = p.role === 'admin' ? { rank: 5, role: 'ops_admin' } : null; }
    if (p.role === 'admin') {
      try { ACC.pendingUsers = ((await A.rest('profiles?status=eq.pending&select=id')) || []).length; } catch (e) { ACC.pendingUsers = 0; }
    }
  }
  async function initAccount() {
    const A = window.AngorAccount;
    const btn = $('#btn-account');
    if (!A || !A.enabled) { if (btn) btn.hidden = true; return; }
    btn.hidden = false;
    const paint = () => {
      const p = ACC.profile;
      const dot = ACC.pendingUsers ? `<b class="nb">${ACC.pendingUsers}</b>` : '';
      btn.innerHTML = p ? `<span class="avatar${p.status === 'approved' ? '' : ' pending'}${ACC.ops ? ' ops' : ''}">${initials(p)}</span>${dot}` : icon('users', 17);
      btn.title = p ? (p.status === 'approved' ? (p.full_name || p.email) : t('acc_pending')) : t('acc_login');
    };
    paint(); bindAcctMenu();
    if (!A.session) { setMember(false); return; }
    try { ACC.profile = await A.profile(); } catch (e) { ACC.profile = null; }
    if (ACC.profile && ACC.profile.status === 'approved') await loadAcctRights(A, ACC.profile);
    paint(); renderMobileNav();
    const p = ACC.profile;
    if (p && p.status === 'approved') { if (setMember(true)) return; }
    else if (p || !A.session) { if (setMember(false)) return; HUB.GUEST.pending = !!p; applyGuest(); }   // hors ligne : on garde l'affichage
    if (!p || p.status !== 'approved') return;
    // préférences du compte → cette session (pays suivis fusionnés, sites et trajets complétés)
    const pr = p.prefs || {};
    let changed = false;
    (pr.watch || []).forEach(iso => { if (!state.watch.has(iso)) { state.watch.add(iso); changed = true; } });
    const key = x => (x.name || '') + '|' + (x.lat || ((x.points || [[0]])[0] || [0])[0]);
    const addAll = (arr, from, k) => { const seen = new Set(arr.map(key)); from.forEach(x => { if (!seen.has(key(x))) { arr.push(x); changed = true; } }); store.set(k, arr); };
    addAll(state.localSites, p.sites || [], 'vs-sites'); addAll(state.localCorridors, p.corridors || [], 'vs-corridors');
    if (changed) { persist(); computeProximity(); renderAll(); }
    // v0.87 : profil d'affichage du compte, sur un appareil qui n'en a pas encore choisi
    if (PROFILES_UI[pr.view_profile] && store.get('vs-profile', null) == null && pr.view_profile !== state.profile) {
      state.profile = pr.view_profile; store.set('vs-profile', pr.view_profile); renderTabs(); renderBrief(); renderMobileNav(); }
    // position (volontaire), au plus toutes les 30 minutes
    if (p.consent_location && navigator.geolocation && (!p.location || Date.now() - Date.parse(p.location.at) > 30 * 60e3)) {
      navigator.geolocation.getCurrentPosition(pos => {
        const lat = +pos.coords.latitude.toFixed(3), lon = +pos.coords.longitude.toFixed(3);
        const f = COUNTRIES.features.find(ft => L.geoJSON(ft).getBounds().contains([lat, lon]) && pointIn(ft.geometry, lon, lat));
        A.updateProfile({ location: { lat, lon, iso: f ? f.properties.iso2 : null, at: new Date().toISOString() } }).then(np => { ACC.profile = np || ACC.profile; }).catch(() => {});
      }, () => {}, { timeout: 15000, maximumAge: 600000 });
    }
    // réponse directe depuis une notification (?safety=ID&answer=safe|help)
    const sid = PARAMS.get('safety'), ans = PARAMS.get('answer');
    if (sid && ['safe', 'help'].includes(ans)) { try { await A.respond(sid, ans); toast(t('sc_done')); } catch (e) { toast(t('sc_err')); } }
    pollChecks();
    setInterval(pollChecks, 120000);
  }
  /** Pays (ISO2) sous un point de la carte, ou null (v0.67 : clic sur un pays dans le Foresight). */
  const bboxCache = new Map();
  function countryAtPoint(lat, lng) {
    lng = L.Util.wrapNum(lng, [-180, 180], true);
    const f = COUNTRIES.features.find(ft => {
      let b = bboxCache.get(ft); if (!b) { b = L.geoJSON(ft).getBounds(); bboxCache.set(ft, b); }
      return b.contains([lat, lng]) && pointIn(ft.geometry, lng, lat);
    });
    return f ? f.properties.iso2 : null;
  }
  function pointIn(g, x, y) {
    const inRing = r => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { if (((r[i][1] > y) !== (r[j][1] > y)) && (x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0])) c = !c; } return c; };
    return (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).some(p => inRing(p[0]));
  }
  async function pollChecks() {
    const A = window.AngorAccount, p = ACC.profile;
    if (!A || !p || p.status !== 'approved' || document.hidden) return;
    try {
      const [checks, resp] = await Promise.all([A.openChecks(), A.myResponses()]);
      const answered = new Set((resp || []).map(r => r.check_id));
      const later = store.get('vs-sc-later', {});
      const c = (checks || []).find(x => !answered.has(x.id) && A.concerned(x, p) && !(later[x.id] > Date.now()));
      showCheck(c || null);
    } catch (e) { /* hors ligne */ }
  }
  function showCheck(c) {
    let el = $('#safety');
    if (!c) { if (el) el.remove(); return; }
    if (!el) { el = document.createElement('div'); el.id = 'safety'; el.className = 'safety'; el.setAttribute('role', 'alertdialog'); document.body.appendChild(el); }
    el.innerHTML = `<div class="sc-k">${icon('shield', 16)} ${esc(t('sc_title'))}</div><div class="sc-t">${esc(c.title)}</div>${c.message ? `<div class="sc-m">${esc(c.message)}</div>` : ''}
      <div class="sc-b"><button class="btn sc-safe" data-sc="safe">${esc(t('sc_safe'))}</button><button class="btn sc-help" data-sc="help">${esc(t('sc_help'))}</button></div>
      <div class="sc-b2"><button class="btn small ghost" data-sc="not_concerned">${esc(t('sc_nc'))}</button><button class="btn small ghost" data-sc="later">${esc(t('sc_later'))}</button></div>`;
    el.onclick = async ev => {
      const b = ev.target.closest('[data-sc]'); if (!b) return;
      if (b.dataset.sc === 'later') { const l = store.get('vs-sc-later', {}); l[c.id] = Date.now() + 30 * 60e3; store.set('vs-sc-later', l); el.remove(); return; }
      b.disabled = true;
      let pos = null;
      if (ACC.profile.consent_location && navigator.geolocation) pos = await new Promise(r => navigator.geolocation.getCurrentPosition(x => r({ lat: +x.coords.latitude.toFixed(3), lon: +x.coords.longitude.toFixed(3) }), () => r(null), { timeout: 8000, maximumAge: 300000 }));
      try { await window.AngorAccount.respond(c.id, b.dataset.sc, null, pos); el.remove(); toast(t('sc_done')); pollChecks(); }
      catch (e) { b.disabled = false; toast(t('sc_err')); }
    };
  }

  return { ACC, countryAtPoint, initAccount, renderAcctMenu };
};
