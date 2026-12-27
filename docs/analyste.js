/* Angor Intelligence – onglet « Analyste IA » de l'administration (v0.196) : trois demandes à l'agent Angor, avec leur coût.
   La page prépare la matière (incidents et pré-alertes, jamais de personne ni d'adresse e-mail), la fonction Supabase
   « angor-analyst » lance l'agent avec un plafond de dépense, puis la page va chercher la réponse. */
window.AngorAnalyst = (function () {
  'use strict';
  const A = window.AngorAccount;
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const T = s => (window.AngorTr || (x => x))(s);
  const EN = () => window.AngorLang === 'en';
  const MAX = 29000;
  const usd = c => (c / 100).toLocaleString(EN() ? 'en-GB' : 'fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' $';
  const when = d => new Date(d).toLocaleString(EN() ? 'en-GB' : 'fr-FR', { dateStyle: 'short', timeStyle: 'short' });
  const MISSION = { hebdo: 'Note de la semaine', question: 'Question', prealerte: 'Lecture d\'une pré-alerte' };
  const ERR = { day_limit: 'Limite du jour atteinte : 10 demandes. Réessayez demain.', month_limit: 'Budget du mois atteint : la demande n\'a pas été envoyée.', forbidden: 'Réservé aux administrateurs.',
    key: 'La clé de l\'agent est refusée. Vérifiez le secret ANGOR_AGENT_KEY dans Supabase.', agent: 'Agent ou environnement introuvable. Vérifiez ANGOR_AGENT_ID et ANGOR_ENV_ID dans Supabase.',
    credit: 'Le crédit Anthropic est épuisé : rechargez-le dans la Console.', limit: 'La limite de dépense de l\'espace de travail Anthropic est atteinte : relevez-la dans la Console.', busy: 'L\'agent est très sollicité. Réessayez dans quelques minutes.', request: 'Demande incomplète.', agent_error: 'L\'agent n\'a pas répondu. Réessayez dans quelques minutes.' };
  const errText = e => (e && e.raw === 'malformed' && e.data ? `${T('Ce secret Supabase n\'a pas la bonne forme :')} ${e.data.name}. ${T('Il doit commencer par')} ${e.data.start}`
    : e && e.raw === 'agent_error' && e.data && e.data.reason ? `${T(ERR.agent_error)} (${e.data.reason})` : ERR[e && e.raw]) || (e && e.message) || ERR.agent_error;

  /* ---------------------------------------------------------------- texte de l'agent → HTML sûr (tout est échappé d'abord) */
  function html(text) {
    const inline = s => esc(s).replace(/\[([^\]\n]{1,200})\]\((https?:\/\/[^\s)]+)\)/g, (m, l, u) => `<a href="${u}" target="_blank" rel="noopener noreferrer">${l} ↗</a>`)
      .replace(/(^|[\s(])(https?:\/\/[^\s<)]+[^\s<).,;:])/g, (m, a, u) => `${a}<a href="${u}" target="_blank" rel="noopener noreferrer">${u.replace(/^https?:\/\//, '').slice(0, 50)} ↗</a>`)
      .replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>');
    const out = []; let list = null;
    const close = () => { if (list) { out.push(`</${list}>`); list = null; } };
    String(text || '').split('\n').forEach(l => {
      const b = l.match(/^\s*[-*•]\s+(.*)/), n = l.match(/^\s*\d+[.)]\s+(.*)/), h = l.match(/^\s*#{1,6}\s+(.*)/);
      if (b || n) { const k = b ? 'ul' : 'ol'; if (list !== k) { close(); out.push(`<${k}>`); list = k; } out.push(`<li>${inline((b || n)[1])}</li>`); return; }
      if (!l.trim()) return close();
      close(); out.push(h ? `<h3>${inline(h[1])}</h3>` : `<p>${inline(l)}</p>`);
    });
    close(); return out.join('');
  }

  /* ---------------------------------------------------------------- matière envoyée à l'agent */
  const cut = (s, n) => { s = String(s || '').replace(/\s+/g, ' ').trim(); return s.length > n ? s.slice(0, n - 1) + '…' : s; };
  const line = e => `- ${String(e.date || '').slice(0, 16)}Z | ${e.country || '?'} | ${cut(e.place, 40)} | ${e.category} | severity ${e.severity}/4 | source ${e.admiralty || '?'} ${cut(e.source, 30)} | ${cut(e.title_en || e.title, 160)}${e.summary ? ' — ' + cut(e.summary_en || e.summary, 220) : ''} | ${/^https?:/.test(e.url || '') ? cut(e.url, 200) : ''}`;
  const pre = s => { const v = s.evidence || {}; return `- ${String(s.created_at).slice(0, 16)}Z | ${cut(s.title, 160)} | scenario ${v.pattern || '?'} | ${v.stage === 'now' ? 'ongoing situation' : 'forecast'} | score ${v.score} for a threshold of ${v.threshold} | status ${s.status} | countries ${(v.countries || []).join(', ')}`; };
  const fill = (head, lines, max) => { let t = head; for (const l of lines) { if (t.length + l.length + 1 > max) break; t += '\n' + l; } return t; };
  async function events() {
    if (!window.VS_DATA && window.AngorVault) await window.AngorVault.script('data/data.js');
    return ((window.VS_DATA || {}).events || []).slice();
  }
  const signals = q => A.rest('ops_signals?select=id,title,created_at,status,evidence&nature=eq.prevision&' + q);
  const rank = (a, b) => (b.severity || 0) - (a.severity || 0) || String(b.date).localeCompare(String(a.date));
  async function weekly() {
    const since = new Date(Date.now() - 7 * 864e5).toISOString();
    const evs = (await events()).filter(e => String(e.date) >= since.slice(0, 19)), n = {};
    evs.forEach(e => { const k = `${e.country || '?'} ${e.category}`; n[k] = (n[k] || 0) + 1; });
    const sig = await signals(`created_at=gte.${encodeURIComponent(since)}&order=created_at.desc&limit=80`).catch(() => []);
    const top = Object.entries(n).sort((a, b) => b[1] - a[1]).slice(0, 25).map(([k, v]) => `${k}: ${v}`).join('; ');
    const a = fill(`PRE-ALERTS SENT IN THE LAST 7 DAYS (${sig.length})`, sig.map(pre), 9000);
    return fill(`${a}\n\nINCIDENTS OF THE LAST 7 DAYS: ${evs.length} in total. Most frequent (country, category): ${top}\nMost severe first:`, evs.sort(rank).map(line), MAX);
  }
  const STOP = new Set('avec dans pour quel quelle quels quelles sont est les des une que qui sur par plus cette ces the and what which with from this that are how why will about over quoi pourquoi comment entre depuis'.split(' '));
  const flat = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  /** Fiche du pays (v0.213) : note de risque, avis officiels de cinq États, situations suivies. Sans elle, l'agent ne voyait que la presse. */
  function fiche(iso, name) {
    const D = window.VS_DATA || {}, r = (D.countries || {})[iso] || {}, out = [`COUNTRY FILE: ${name} (${iso})${r.level ? ` | Angor risk level ${r.level}/5` : ''}`];
    Object.entries(r.advisories || {}).forEach(([who, a]) => {
      const base = a.base || a.level, max = a.max || base;
      out.push(`- Official advice, ${who}: ${cut(a.label, 120)} | whole country ${base}/${a.scale || 4}${max > base ? `, up to ${max} in some areas` : ''} | updated ${String(a.updated || '?').slice(0, 10)} | ${a.url || ''}`);
      [...(a.excerpt || []).slice(0, 5), ...(a.health || []).slice(0, 3)].forEach(x => out.push(`    ${cut(x, 330)}`));
    });
    (D.crises || []).filter(c => c.country === iso && c.status === 'active').slice(0, 4).forEach(c => out.push(`- Situation tracked: ${cut(c.title_en || c.title, 120)} | ${c.n} incidents since ${String(c.start).slice(0, 10)} | trend ${c.trend || '?'}`));
    return out.length > 1 ? out.join('\n') : '';
  }
  async function related(question) {
    const words = [...new Set(flat(question).match(/[a-z0-9]{3,}/g) || [])].filter(w => !STOP.has(w));
    const names = ((window.VS_COUNTRIES || {}).features || []).map(f => f.properties).filter(c => [c.name_fr, c.name_en].some(x => x && flat(question).includes(flat(x)))).map(c => c.iso2), byIso = i => ((window.VS_COUNTRIES || {}).features || []).map(f => f.properties).find(c => c.iso2 === i) || {};
    const score = e => { const t = flat([e.title, e.title_en, e.title_fr, e.place, e.category, e.summary].join(' ')); return words.filter(w => t.includes(w)).length + (names.includes(e.country) ? 3 : 0); };
    const all = await events(), files = names.slice(0, 3).map(i => fiche(i, byIso(i).name_en || i)).filter(Boolean).join('\n\n').slice(0, 9000);
    const floor = names.length ? 3 : 1;   // un pays est nommé : ses incidents seulement, pas ceux qui partagent un mot banal (« plane », « week »)
    const evs = all.map(e => ({ e, s: score(e) })).filter(x => x.s >= floor).sort((a, b) => b.s - a.s || rank(a.e, b.e)).slice(0, 60).map(x => x.e);
    const press = evs.length ? fill(`INCIDENTS OF THE LAST 8 DAYS CLOSEST TO THE QUESTION (${evs.length}):`, evs.map(line), MAX - files.length - 2) : 'No incident of the last 8 days matches the words of the question.';
    return files ? files + '\n\n' + press : press;
  }
  async function evidence(id) {
    const [s] = await signals(`id=eq.${encodeURIComponent(id)}`);
    if (!s || !s.evidence) return null;
    const facts = (s.evidence.indicators || []).flatMap(h => [`CLUE "${cut(h.label, 80)}": weight ${h.weight}, strength ${h.force ?? 1}, points ${h.points ?? h.weight}`,
      ...(h.items || []).map(x => `  - ${String(x.at || '').slice(0, 16)}Z | ${x.kind || ''} | ${x.country || ''} ${cut(x.place, 40)} | source ${x.admiralty || '?'} ${cut((x.outlets && x.outlets.length ? x.outlets : [x.source]).join(', '), 80)} | ${cut(x.label_en || x.label, 200)}${x.summary ? ' — ' + cut(x.summary_en || x.summary, 260) : ''} | ${/^https?:/.test(x.url || '') ? cut(x.url, 200) : ''}`)]);
    return { subject: s.title, text: fill('PRE-ALERT\n' + pre(s) + '\n\nCLUES', facts, MAX) };
  }

  /* ---------------------------------------------------------------- écran */
  let box = null, timer = null, st = null;
  const $ = s => box.querySelector(s);
  // adresse de la fonction dans Supabase : nom automatique donné au premier dépôt (code : supabase/functions/angor-analyst)
  const FN = 'smart-api';
  const call = body => A.fn(FN, body);
  const say = (t, kind) => { const m = $('#an-msg'); if (m) m.innerHTML = t ? `<div class="msg ${kind || 'err'}">${esc(T(t))}</div>` : ''; };

  // v0.201 : la fonction elle-même manque (404) : ses secrets ne sont pas en cause, ne pas les afficher comme manquants
  function absent() {
    box.innerHTML = `<div class="card"><h2>Analyste IA</h2><p>La fonction de l'analyste est introuvable dans Supabase. Vos secrets ne sont pas en cause : elle n'est pas déposée, ou elle porte un autre nom.</p>
      <ol><li>Supabase, Edge Functions : l'adresse de la fonction doit finir par <code translate="no">/functions/v1/${FN}</code></li><li>Sinon, supprimez-la et déposez-la de nouveau, en tapant ce nom avant de cliquer sur Deploy : l'adresse garde le premier nom, même après un changement de nom.</li></ol></div>`;
  }
  function setup(missing) {
    box.innerHTML = `<div class="card"><h2>Analyste IA</h2><p>L'agent n'est pas encore branché. Trois valeurs sont à placer dans Supabase ; la marche à suivre est dans le guide de mise en ligne, partie L.</p>
      <ul>${(missing || ['ANGOR_AGENT_KEY', 'ANGOR_AGENT_ID', 'ANGOR_ENV_ID']).map(x => `<li><code translate="no">${esc(x)}</code></li>`).join('')}</ul></div>`;
  }
  function frame(preId, sigs) {
    const left = Math.max(0, st.monthly - st.spent), cost = k => usd(st.missions[k]);
    box.innerHTML = `<div class="card"><h2>Analyste IA</h2>
      <p class="hint">L'agent lit les incidents et les pré-alertes d'Angor, cherche sur le web si besoin, et répond en quelques minutes. Il ne modifie rien. Une réponse d'IA peut se tromper : vérifiez les sources avant de vous en servir.</p>
      <p><strong>${esc(usd(st.spent))}</strong> <span>dépensés ce mois-ci sur</span> <strong>${esc(usd(st.monthly))}</strong> · <span>demandes aujourd'hui :</span> <strong>${esc(st.today)} / ${esc(st.per_day)}</strong></p>
      <div id="an-msg"></div>
      <div class="grid2"><div class="card"><h3>Poser une question</h3><label class="f"><span>Votre question</span><textarea class="i" id="an-q" rows="4" maxlength="1500" placeholder="Ex. : la situation au Mozambique peut-elle bloquer des retours cette semaine ?"></textarea></label>
          <button class="btn primary" data-ask="question">Envoyer la question</button> <span class="hint an-cost"><span>au plus</span> ${esc(cost('question'))}</span></div>
        <div class="card"><h3>Faire lire une pré-alerte</h3>${sigs.length ? `<label class="f"><span>Pré-alerte à lire</span><select class="i" id="an-s">${sigs.map(s => `<option value="${esc(s.id)}"${s.id === preId ? ' selected' : ''} translate="no">${esc(when(s.created_at) + ' · ' + cut(s.title, 80))}</option>`).join('')}</select></label>
          <button class="btn primary" data-ask="prealerte">Demander une lecture critique</button> <span class="hint an-cost"><span>au plus</span> ${esc(cost('prealerte'))}</span>` : '<p class="empty">Aucune pré-alerte ces 30 derniers jours.</p>'}
          <h3>Note de la semaine</h3><button class="btn" data-ask="hebdo">Écrire la note des 7 derniers jours</button> <span class="hint an-cost"><span>au plus</span> ${esc(cost('hebdo'))}</span></div></div></div>
      <div id="an-out"></div>
      <div class="card"><h2>Réponses du mois</h2>${st.sessions.length ? st.sessions.map(s => `<button type="button" class="sig" data-open="${esc(s.id)}"><span class="meta">${esc(when(s.created_at))} · ${esc(usd(s.cents))}</span><br><strong translate="no">${esc(T(MISSION[s.mission] || '') + (s.title && s.title.includes(' – ') ? ' – ' + s.title.split(' – ').slice(1).join(' – ') : ''))}</strong></button>`).join('') : '<p class="empty">Aucune demande ce mois-ci.</p>'}</div>`;
    if (left < st.missions.question) say(ERR.month_limit, 'info');
    box.querySelectorAll('[data-ask]').forEach(b => { b.onclick = () => ask(b.dataset.ask, b); });
    box.querySelectorAll('[data-open]').forEach(b => { b.onclick = () => follow(b.dataset.open, true); });
  }
  async function ask(mission, btn) {
    const question = mission === 'question' ? $('#an-q').value.trim() : '';
    if (mission === 'question' && question.length < 5) return say('Écrivez votre question.');
    const all = [...box.querySelectorAll('[data-ask]')]; all.forEach(b => { b.disabled = true; }); say('Préparation des données…', 'info');
    try {
      let context, subject = '';
      if (mission === 'hebdo') context = await weekly();
      else if (mission === 'question') context = await related(question);
      else { const e = await evidence($('#an-s').value); if (!e) throw new Error(T('Pré-alerte introuvable.')); context = e.text; subject = e.subject; }
      const r = await call({ action: 'ask', mission, question, context, subject, lang: EN() ? 'en' : 'fr' });
      say(''); await refresh(); follow(r.id, true);
    } catch (e) { say(errText(e)); }
    all.forEach(b => { b.disabled = false; });
  }
  async function follow(id, scroll) {
    clearTimeout(timer);
    const out = $('#an-out'); if (!out) return;   // onglet quitté
    if (scroll) { out.innerHTML = '<div class="card" role="status"><h2>Réponse de l\'analyste</h2><p>L\'agent travaille, en général moins de cinq minutes. Vous pouvez quitter la page : la réponse restera dans la liste.</p></div>'; out.scrollIntoView({ block: 'nearest' }); }
    let r;
    try { r = await call({ action: 'get', id }); } catch (e) { return say(errText(e)); }
    if (!out.isConnected) return;
    if (r.state === 'running') { timer = setTimeout(() => follow(id), 6000); return; }
    const note = r.stop === 'budget_reached' ? 'Plafond de dépense atteint : la réponse peut être incomplète.' : r.stop === 'requires_action' ? 'L\'agent attend une autorisation : dans la Console, réglez ses outils sur « toujours autoriser ».'
      : r.stop && r.stop !== 'end_turn' ? 'L\'agent s\'est arrêté avant la fin.' : '';
    out.innerHTML = `<div class="card"><div class="row" style="justify-content:space-between"><h2>Réponse de l'analyste</h2><span class="hint">${esc(when(r.created_at))} · ${esc(usd(r.cents))}</span></div>
      ${note ? `<div class="msg info">${esc(T(note))}</div>` : ''}${r.text ? `<div class="an-text" translate="no">${html(r.text)}</div><p><button class="btn small" id="an-copy">Copier le texte</button></p>` : '<p class="empty">Aucun texte reçu.</p>'}</div>`;
    const c = $('#an-copy'); if (c) c.onclick = () => navigator.clipboard.writeText(r.text).then(() => { c.textContent = T('Copié'); }, () => {});
  }
  async function refresh(preId) {
    const [r, sigs] = await Promise.all([call({ action: 'list' }), signals(`created_at=gte.${encodeURIComponent(new Date(Date.now() - 30 * 864e5).toISOString())}&order=created_at.desc&limit=60`).catch(() => [])]);
    if (r.configured === false) { setup(r.missing); return false; }
    const keep = $('#an-q') ? $('#an-q').value : ''; preId = preId || ($('#an-s') ? $('#an-s').value : '');   // la saisie et le choix restent
    if (preId && !sigs.some(s => s.id === preId)) { const [x] = await signals(`id=eq.${encodeURIComponent(preId)}`).catch(() => []); if (x) sigs.unshift(x); }
    st = r; frame(preId, sigs.filter(s => s.evidence && s.evidence.indicators)); $('#an-q').value = keep; return true;
  }
  async function render(el, preId) {
    clearTimeout(timer);
    el.innerHTML = '<div id="an-report"></div><div id="an-box"></div>'; box = el.querySelector('#an-box');
    if (window.AngorRapport) window.AngorRapport.render(el.querySelector('#an-report'));   // v0.211 : indépendant de l'agent
    box.innerHTML = '<div class="card"><p class="hint">Chargement…</p></div>';
    try { await refresh(preId); } catch (e) {
      // fonction pas encore déposée dans Supabase : 404 sans en-tête CORS, que le navigateur présente comme une panne de réseau.
      // Si la base répond, le réseau va bien : on affiche la marche à suivre (v0.197).
      if (e.status === 404 || (e.network && await A.profile().then(p => !!p, () => false))) return absent();
      box.innerHTML = `<div class="card"><h2>Analyste IA</h2><div class="msg err">${esc(T(errText(e)))}</div></div>`;
    }
  }
  return { render, html, stop: () => { clearTimeout(timer); if (window.AngorRapport) window.AngorRapport.stop(); } };
})();
