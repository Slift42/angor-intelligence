/* Angor Intelligence – réponse d'un prestataire à « confirmez-vous ? » (v0.228).
   terrain.html?t=<jeton>[&v=oui|non|nsp][&lang=en]. Rien n'est enregistré à l'ouverture (les antivirus de messagerie ouvrent les
   liens) : la réponse est cochée d'avance, la personne valide d'un clic. Fonctions publiques terrain_voir et terrain_repondre
   (supabase/terrain.sql) : elles n'acceptent que le jeton. Aucune donnée personnelle demandée. */
(function () {
  'use strict';
  const $ = s => document.querySelector(s);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const CFG = ((window.VS_CONFIG || {}).accounts) || {}, URL0 = (CFG.supabase_url || '').replace(/\/$/, ''), KEY = CFG.supabase_anon_key || '';
  const q = new URLSearchParams(location.search), token = q.get('t') || '', pre = q.get('v') || '', main = $('#main');
  const ANSWERS = [['oui', 'Oui, l’événement est confirmé sur place'], ['non', 'Non, rien de tel constaté sur place'], ['nsp', 'Je ne peux pas le dire']];
  const IMPACTS = [['aucun', 'Aucun'], ['limite', 'Limité'], ['fort', 'Fort : déplacements ou activité très gênés']];
  async function rpc(fn, body) {
    const r = await fetch(`${URL0}/rest/v1/rpc/${fn}`, { method: 'POST', headers: { apikey: KEY, Authorization: `Bearer ${KEY}`, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    if (!r.ok) throw new Error(String(r.status));
    return r.json();
  }
  const fail = t => { main.innerHTML = `<div class="card"><h2>Lien non valable</h2><p>${esc(t)}</p></div>`; };
  const when = iso => { try { return new Date(iso).toLocaleString(window.AngorLang === 'en' ? 'en-GB' : 'fr-FR', { dateStyle: 'long', timeStyle: 'short' }); } catch (e) { return iso || ''; } };
  const radios = (name, list, cur) => list.map(([v, l]) => `<label class="desks" style="display:flex;gap:10px;align-items:center;margin:8px 0;min-height:32px"><input type="radio" name="${name}" value="${v}" ${v === cur ? 'checked' : ''}> <span>${esc(l)}</span></label>`).join('');
  async function start() {
    if (!URL0 || !KEY) return fail('Le service de réponse n’est pas configuré sur ce site.');
    if (token.length < 20) return fail('Ce lien est incomplet. Ouvrez-le depuis le message reçu.');
    let s;
    try { s = await rpc('terrain_voir', { p_token: token }); } catch (e) { return fail('Service indisponible, réessayez dans quelques minutes.'); }
    if (!s) return fail('Ce lien a expiré (72 heures) ou n’est pas valable.');
    main.innerHTML = `<div class="card"><p class="hint">Angor a repéré cet événement dans des sources ouvertes. Vous êtes sur place ou proche : votre réponse nous aide.</p>
      <h2 class="notranslate" translate="no">${esc(s.title)}</h2><p class="hint">${[s.place && `<span translate="no">${esc(s.place)}</span>`, s.event_date && esc(when(s.event_date))].filter(Boolean).join(' · ')}</p>
      ${s.answered_at ? '<p class="msg ok">Réponse déjà enregistrée : vous pouvez la corriger.</p>' : ''}
      <form id="f"><h3>Confirmez-vous cet événement ?</h3>${radios('v', ANSWERS, s.answer || (ANSWERS.some(a => a[0] === pre) ? pre : ''))}
      <h3>Impact sur les déplacements ou l’activité</h3>${radios('i', IMPACTS, s.impact || '')}
      <label class="f"><span><b>Précision</b> (facultatif)</span><textarea class="i" id="c" rows="3" maxlength="300" placeholder="Ex. : rond-point nord bloqué, aéroport ouvert">${esc(s.comment || '')}</textarea>
      <span class="hint">Des faits seulement : aucun nom de personne.</span></label>
      <div class="row"><button class="btn primary" id="go">Envoyer ma réponse</button></div><p id="m" role="status"></p></form></div>`;
    $('#f').onsubmit = async ev => {
      ev.preventDefault();
      const val = n => (document.querySelector(`input[name=${n}]:checked`) || {}).value || null, v = val('v'), m = $('#m');
      if (!v) { m.className = 'msg err'; m.textContent = 'Choisissez une réponse.'; return; }
      $('#go').disabled = true;
      try {
        const ok = await rpc('terrain_repondre', { p_token: token, p_answer: v, p_impact: val('i'), p_comment: $('#c').value });
        m.className = ok ? 'msg ok' : 'msg err'; m.textContent = ok ? 'Merci, votre réponse est enregistrée.' : 'Ce lien a expiré.';
      } catch (e) { m.className = 'msg err'; m.textContent = 'Service indisponible, réessayez dans quelques minutes.'; }
      $('#go').disabled = false;
    };
  }
  start();
}());
