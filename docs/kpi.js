/* Angor Coordination – « KPI alertes » en lecture seule par un lien secret (v0.91), pour une personne sans compte Angor.
   Le lien (kpi.html?t=…) est créé et révoqué par l'administrateur des opérations (Réglages → Organisation & e-mails). La page
   appelle la fonction publique ops_kpi_public (supabase/coordination.sql), qui ne renvoie que les compteurs du tableau de
   bord : jamais de titre libre, de commentaire, d'adresse ni de nom. Rendu commun avec l'onglet de coordination.html
   (docs/kpi-lib.js). Le jeton ne quitte pas cette page : ni journal, ni stockage local, ni lien sortant (no-referrer). */
(function () {
  'use strict';
  const $ = s => document.querySelector(s);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const CFG = ((window.VS_CONFIG || {}).accounts) || {};
  const URL0 = (CFG.supabase_url || '').replace(/\/$/, ''), KEY = CFG.supabase_anon_key || '';
  const token = new URLSearchParams(location.search).get('t') || '';
  const main = $('#main');
  let days = 90;

  const fail = t => { main.innerHTML = `<div class="card"><h2>Lien non valable</h2><p>${esc(t)}</p></div>`; };
  async function load() {
    const r = await fetch(`${URL0}/rest/v1/rpc/ops_kpi_public`, { method: 'POST',
      headers: { apikey: KEY, Authorization: `Bearer ${KEY}`, 'Content-Type': 'application/json' }, body: JSON.stringify({ p_token: token, p_days: days }) });
    if (!r.ok) throw new Error(String(r.status));
    return r.json();
  }
  async function show() {
    let d;
    try { d = await load(); } catch (e) { return fail('Service indisponible, réessayez dans quelques minutes.'); }
    if (!d) return fail('Ce lien n’existe pas ou a été révoqué. Demandez un nouveau lien à l’administrateur des opérations.');
    const when = new Date(d.generated).toLocaleString('fr-FR', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' });
    main.innerHTML = `<div class="card shared-head"><h1>${esc(d.org)}</h1><p class="hint" style="margin:0">Lien de lecture seule « ${esc(d.label)} » · données au ${esc(when)}</p></div><div id="kp"></div>`;
    window.AngorKpi.render($('#kp'), { sigs: d.sigs || [], fb: d.fb || [], names: d.names || {}, desks: d.desks || [], days: d.days || days,
      note: 'Lecture seule, sans compte.', shared: true, onDays: n => { days = n; show(); } });
  }
  if (!URL0 || !KEY) fail('Le service n’est pas configuré sur ce site.');
  else if (token.length < 40) fail('Lien incomplet : copiez-le en entier depuis le message reçu.');
  else show();
})();
