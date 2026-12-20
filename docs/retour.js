/* Angor Coordination – retour d'un plateau sur une pré-alerte reçue par e-mail (v0.66).
   Le lien de l'e-mail porte un jeton à usage simple (?t=…) et le choix cliqué (?v=acted|known|irrelevant). La page
   n'enregistre rien à l'ouverture (les antivirus de messagerie ouvrent les liens) : la personne confirme d'un clic, avec
   l'impact constaté. Fonctions publiques ops_feedback_view et ops_feedback_answer (supabase/coordination.sql) : elles
   ne montrent que ce que l'e-mail contenait déjà et n'acceptent que le jeton ; aucune donnée personnelle demandée. */
(function () {
  'use strict';
  const $ = s => document.querySelector(s);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const CFG = ((window.VS_CONFIG || {}).accounts) || {};
  const URL0 = (CFG.supabase_url || '').replace(/\/$/, ''), KEY = CFG.supabase_anon_key || '';
  const q = new URLSearchParams(location.search);
  const token = q.get('t') || '', pre = q.get('v') || '', preR = Math.round(+q.get('r') || 0);   // v0.155 : &r=1..10 depuis l'e-mail
  const VERDICTS = [['acted', 'Utile – actions engagées en conséquence'], ['known', 'Déjà connu – actions déjà engagées'],   // v0.155
    ['irrelevant', 'Non pertinent – à prendre en compte pour les prochaines pré-alertes']];
  const IMPACTS = [['none', 'Aucun'], ['low', 'Faible'], ['medium', 'Moyen'], ['high', 'Fort']];
  const main = $('#main');

  async function rpc(fn, body) {
    const r = await fetch(`${URL0}/rest/v1/rpc/${fn}`, { method: 'POST',
      headers: { apikey: KEY, Authorization: `Bearer ${KEY}`, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    if (!r.ok) throw new Error(String(r.status));
    return r.json();
  }
  const fail = t => { main.innerHTML = `<div class="card"><h2>Lien non valable</h2><p>${esc(t)}</p></div>`; };
  const when = iso => { try { return new Date(iso).toLocaleString(window.AngorLang === 'en' ? 'en-GB' : 'fr-FR', { dateStyle: 'full', timeStyle: 'short' }); } catch (e) { return iso || ''; } };
  const radios = (name, list, cur) => list.map(([v, l]) => `<label class="desks" style="display:flex;gap:8px;align-items:center;margin:6px 0">`
    + `<input type="radio" name="${name}" value="${v}" ${v === cur ? 'checked' : ''}> ${esc(l)}</label>`).join('');

  async function start() {
    if (!URL0 || !KEY) return fail('Le service de retours n’est pas configuré sur ce site.');
    if (token.length < 20) return fail('Ce lien est incomplet. Ouvrez-le depuis l’e-mail reçu.');
    let s;
    try { s = await rpc('ops_feedback_view', { p_token: token }); } catch (e) { return fail('Service indisponible, réessayez dans quelques minutes.'); }
    if (!s) return fail('Ce lien a expiré (30 jours) ou n’est pas valable.');
    const verdict = s.verdict || (VERDICTS.some(([v]) => v === pre) ? pre : '');
    const rel = preR >= 1 && preR <= 10 ? preR : (s.relevance || 0);
    const scale = Array.from({ length: 10 }, (_, k) => k + 1).map(n => `<label class="rel-n"><input type="radio" name="r" value="${n}" ${n === rel ? 'checked' : ''}><span>${n}</span></label>`).join('');
    main.innerHTML = `<div class="card"><h2 class="notranslate" translate="no">${esc(s.title)}</h2>
      <p class="hint">${esc(s.org || '')}${s.desk ? ' · ' + esc(s.desk) : ''} · début attendu ${esc(when(s.expected_at))}</p>
      ${s.answered_at ? `<p class="msg ok">Retour déjà enregistré le ${esc(when(s.answered_at))} : vous pouvez le corriger.</p>` : ''}
      <form id="f"><h3>Cette alerte vous a-t-elle servi ?</h3>${radios('v', VERDICTS, verdict)}
      <h3>Pertinence de l'alerte</h3><p class="hint" style="margin:0 0 8px">Notez de 1 (inexistante) à 10 (absolue) la pertinence de l'alerte et son utilité pour votre activité.</p>
      <div class="rel-scale" role="radiogroup" aria-label="Pertinence de 1 à 10">${scale}</div><p class="hint rel-ends"><span>1 · inexistante</span><span>10 · absolue</span></p>
      <h3>Impact constaté sur votre plateau</h3>${radios('i', IMPACTS, s.impact || '')}
      <label class="f" id="c-box"><span><b>Commentaires</b> (facultatif) : commentaire, réflexion ou retour</span><textarea class="i" id="c" rows="4" maxlength="500" placeholder="Ex. : renfort ouvert à 6 h, pic arrivé plus tard que prévu">${esc(s.comment || '')}</textarea>
      <span class="hint">Faits opérationnels seulement : pas de nom ni de donnée de client.</span></label>
      <div class="row"><button class="btn primary" id="go">Enregistrer mon retour</button></div><p id="m"></p></form></div>`;
    $('#f').onsubmit = async ev => {
      ev.preventDefault();
      const v = (document.querySelector('input[name=v]:checked') || {}).value || null, i = (document.querySelector('input[name=i]:checked') || {}).value || null;
      const r = +((document.querySelector('input[name=r]:checked') || {}).value || 0) || null;
      const m = $('#m');
      if (!v && !r) { m.className = 'msg err'; m.textContent = 'Choisissez une réponse ou une note de pertinence.'; return; }
      $('#go').disabled = true;
      try {
        let ok;
        try { ok = await rpc('ops_feedback_answer2', { p_token: token, p_verdict: v, p_impact: i, p_comment: $('#c').value, p_relevance: r }); }
        catch (e) {   // base pas encore migrée (v0.155) : réponse enregistrée sans la note
          if (!v) throw e;
          ok = await rpc('ops_feedback_answer', { p_token: token, p_verdict: v, p_impact: i, p_comment: $('#c').value });
        }
        m.className = ok ? 'msg ok' : 'msg err';
        m.textContent = ok ? 'Merci, c’est enregistré. Vous pouvez corriger votre retour avec le même lien pendant 30 jours.' : 'Ce lien a expiré.';
      } catch (e) { m.className = 'msg err'; m.textContent = 'Service indisponible, réessayez dans quelques minutes.'; }
      $('#go').disabled = false;
    };
  }
  start().then(() => { if (location.hash === '#c' && $('#c')) { $('#c-box').scrollIntoView({ block: 'center' }); $('#c').focus(); } });
}());
