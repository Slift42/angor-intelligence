/* Angor Intelligence – « Rapport hebdomadaire » de l'onglet Analyste IA (v0.211) : réglages d'une édition (thème, zones, langue,
   dates, format), envoi unique à une liste, envoi automatique, suivi et fichiers. La page écrit une demande dans la base
   (supabase/radar.sql, administrateurs seulement) ; le robot « Radar » (radar.py) écrit le rapport, l'archive et l'envoie. */
window.AngorRapport = (function () {
  'use strict';
  const A = window.AngorAccount, Z = window.AngorRadarZones;
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const T = s => (window.AngorTr || (x => x))(s);
  const EN = () => window.AngorLang === 'en', L = () => (EN() ? 'en' : 'fr'), LOC = () => (EN() ? 'en-GB' : 'fr-FR');
  const usd = n => Number(n || 0).toLocaleString(LOC(), { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' $';
  const when = d => new Date(d).toLocaleString(LOC(), { dateStyle: 'short', timeStyle: 'short' });
  const day = s => new Date(s + 'T12:00:00Z').toLocaleDateString(LOC(), { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
  const flat = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const DEFAULT = { theme: 'both', zones: [], lang: 'fr', period: 'week', from: null, to: null, format: 'short' };
  const THEME = { health: 'Santé', security: 'Sûreté et sécurité', both: 'Santé, sûreté et sécurité' };
  const PERIOD = { week: 'Semaine close (lundi à dimanche)', two_weeks: 'Deux semaines closes', month: 'Mois précédent', last7: 'Sept derniers jours', custom: 'Dates au choix' };
  const EVERY = { week: 'chaque lundi matin', two_weeks: 'un lundi matin sur deux', month: 'le 1er de chaque mois' };
  const FORMAT = { short: 'Court', long: 'Long' }, LANG = { fr: 'Français', en: 'English', es: 'Español' };
  const STATUS = { queued: 'En attente du robot', writing: 'En cours', ready: 'Prêt', to_send: 'Envoi demandé', sent: 'Envoyé', failed: 'Échec' };
  const NOTE = { budget: 'Le plafond du mois ne permet pas ce rapport : réduisez les zones, choisissez le format court ou relevez le plafond.',
    credit: 'Le crédit Anthropic est épuisé : rechargez-le dans la Console, puis relancez.', key: 'La clé Anthropic du robot est refusée : vérifiez le secret ANTHROPIC_API_KEY dans GitHub.',
    options: 'Réglages ou dates refusés.', store: 'La mémoire du robot est vide : attendez la prochaine collecte.', empty: 'Aucune région n\'a pu être écrite.', pdf: 'Le PDF n\'a pas pu être produit.',
    archive: 'Les fichiers n\'ont pas pu être archivés ou relus.', stopped: 'Le robot s\'est arrêté avant la fin.', crash: 'Erreur du robot : voir le journal « Radar » dans GitHub.',
    mail: 'Le rapport est prêt, mais l\'e-mail n\'est pas parti : vérifiez le serveur d\'envoi, puis renvoyez.', no_recipient: 'Aucune adresse valide : le rapport n\'est pas parti.',
    gaps: 'Envoi retenu : trop de régions incomplètes. Relisez-le, puis envoyez-le si vous le jugez utile.', partial: 'Certaines adresses ont refusé le message.' };
  let box = null, timer = null, open = false, S = null, o = null, list = '', auto = false, confirming = false;
  const $ = s => box.querySelector(s);

  /* ---------------------------------------------------------------- réglages (mêmes règles que veille/radar/options.py) */
  const iso = d => d.toISOString().slice(0, 10);
  function dates(x, now) {
    const t = new Date(now || Date.now()), at = n => new Date(Date.UTC(t.getUTCFullYear(), t.getUTCMonth(), t.getUTCDate() + n));
    if (x.period === 'custom') return [x.from, x.to];
    if (x.period === 'last7') return [iso(at(-7)), iso(at(-1))];
    if (x.period === 'month') return [iso(new Date(Date.UTC(t.getUTCFullYear(), t.getUTCMonth() - 1, 1))), iso(new Date(Date.UTC(t.getUTCFullYear(), t.getUTCMonth(), 0)))];
    const end = -(((t.getUTCDay() + 6) % 7) + 1);
    return [iso(at(end - (x.period === 'two_weeks' ? 13 : 6))), iso(at(end))];
  }
  function regionsOf(zones) {
    if (!zones.length) return Z.regions.map(r => r.code);
    return Z.regions.filter(r => zones.includes(r.code) || r.countries.some(c => zones.includes(c.iso))).map(r => r.code);
  }
  const mean = f => {   // coût constaté d'une région dans ce format, sinon l'estimation de config/radar.json
    const done = S.rows.filter(r => +r.cost_usd > 0 && r.counts && r.counts.regions > 0 && !r.counts.gaps && (r.options || {}).format === f);
    return done.length ? done.reduce((s, r) => s + +r.cost_usd / r.counts.regions, 0) / done.length : Z.usd_per_region[f];
  };
  // le plus prudent des deux : le robot, lui, compare toujours l'estimation de config/radar.json au plafond
  const estimate = x => regionsOf(x.zones).length * Math.max(mean(x.format), Z.usd_per_region[x.format]);
  function zoneText(zones) {
    if (!zones.length) return T('Monde entier');
    const n = [];
    Z.regions.forEach(r => { if (zones.includes(r.code)) n.push(r[L()]); else r.countries.forEach(c => { if (zones.includes(c.iso)) n.push(c[L()]); }); });
    return n.slice(0, 4).join(', ') + (n.length > 4 ? ' +' + (n.length - 4) : '');
  }
  const summary = x => [T(THEME[x.theme] || ''), zoneText(x.zones || []), LANG[x.lang], T(FORMAT[x.format] || '')].filter(Boolean).join(' · ');
  const mails = t => [...new Set(String(t || '').split(/[\s,;]+/).map(x => x.replace(/^<|>$/g, '').toLowerCase()).filter(Boolean))];
  const okMail = m => /^[^@\s<>]+@[^@\s<>]+\.[a-z]{2,}$/.test(m);
  const cap = () => (S.conf.monthly_usd == null ? Z.usd_per_month : +S.conf.monthly_usd);
  const left = () => Math.max(0, cap() - S.spent);
  function problem(x) {
    if (x.period !== 'custom') return '';
    if (!x.from || !x.to) return 'Indiquez les deux dates.';
    const n = (Date.parse(x.to) - Date.parse(x.from)) / 864e5 + 1;
    if (n < 1) return 'La date de fin est avant la date de début.';
    if (n > Z.max_days) return 'La période ne peut pas dépasser 31 jours.';
    return x.from > iso(new Date()) ? 'La période n\'a pas encore commencé.' : '';
  }

  /* ---------------------------------------------------------------- écran */
  const say = (t, kind) => { const m = $('#ra-msg'); if (m) m.innerHTML = t ? `<div class="msg ${kind || 'err'}" role="status">${esc(T(t))}</div>` : ''; };
  const opts = (m, v) => Object.keys(m).map(k => `<option value="${k}"${k === v ? ' selected' : ''}>${esc(m[k])}</option>`).join('');
  function install() {
    box.innerHTML = `<div class="card"><h2>Rapport hebdomadaire</h2><p>Le rapport n'est pas encore branché. Deux gestes, une seule fois ; le détail est dans le guide de mise en ligne, partie K.</p>
      <ol><li>Supabase, SQL Editor : coller et exécuter le fichier <code translate="no">supabase/radar.sql</code></li><li>GitHub : créer le fichier <code translate="no">.github/workflows/radar.yml</code> à partir du modèle <code translate="no">tools/github-actions-radar.yml</code></li></ol></div>`;
  }
  function zonesHtml() {
    const lang = L();
    return `<details class="ra-zones" id="ra-zones"><summary class="i"><span id="ra-zt" translate="no"></span></summary><div class="ra-pop">
      <input class="i" id="ra-zq" type="search" placeholder="Chercher un pays ou une région" aria-label="Chercher un pays ou une région" autocomplete="off">
      <div class="row"><button type="button" class="btn small" id="ra-all">Monde entier</button><span class="hint">Cochez des régions, des pays, ou les deux.</span></div>
      <div class="ra-list">${Z.regions.map(r => `<div class="ra-reg" data-reg="${r.code}"><div class="ra-rh"><label class="switch"><input type="checkbox" data-z="${r.code}"><strong translate="no">${esc(r[lang])}</strong></label><button type="button" class="btn small" data-more="${r.code}" aria-expanded="false">Choisir des pays</button></div>
        <div class="ra-cs" hidden>${r.countries.slice().sort((a, b) => a[lang].localeCompare(b[lang], lang)).map(c => `<label class="switch" data-n="${esc(flat(c[lang] + ' ' + c.en + ' ' + c.iso))}"><input type="checkbox" data-z="${c.iso}"><span translate="no">${esc(c[lang])}</span></label>`).join('')}</div></div>`).join('')}</div></div></details>`;
  }
  function frame() {
    const c = S.conf;
    box.innerHTML = `<div class="card ra"><div class="ra-top"><div><h2>Rapport hebdomadaire</h2>
        <p class="hint">Un bulletin santé et sûreté en PDF et en Word : priorités, carte, une fiche par fait important, sources datées. L'IA le rédige, une seconde IA vérifie les sources.</p>
        <p><span class="pill ${c.auto ? 'approved' : ''}">${c.auto ? 'Envoi automatique : oui' : 'Envoi automatique : non'}</span> ${c.auto ? `<span class="hint" translate="no">${esc(summary(Object.assign({}, DEFAULT, c.options)) + ' · ' + T(EVERY[(c.options || {}).period] || ''))}</span>` : ''}</p></div>
        <button class="btn primary" id="ra-open" aria-expanded="${open}" aria-controls="ra-form">Générer un rapport</button></div>
      <div id="ra-form"${open ? '' : ' hidden'}><div class="grid2">
        <div><h3>Contenu</h3>
          <label class="f"><span>Thème</span><select class="i" id="ra-theme">${opts(THEME, o.theme)}</select></label>
          <div class="f ra-f"><span id="ra-zl">Zones géographiques</span>${zonesHtml()}</div>
          <label class="f"><span>Langue du rapport</span><select class="i" id="ra-lang" translate="no">${opts(LANG, o.lang)}</select></label>
          <label class="f"><span>Périodicité et dates</span><select class="i" id="ra-period">${opts(PERIOD, o.period)}</select></label>
          <div class="row" id="ra-custom"><label class="f"><span>Du</span><input class="i" type="date" id="ra-from" value="${esc(o.from || '')}"></label><label class="f"><span>Au</span><input class="i" type="date" id="ra-to" value="${esc(o.to || '')}"></label></div>
          <p class="hint" id="ra-dates" translate="no"></p>
          <fieldset class="ra-fs"><legend>Format</legend><label class="switch"><input type="radio" name="ra-format" value="short"${o.format === 'short' ? ' checked' : ''}><span><strong>Court</strong> <span class="hint">quatre fiches au plus par région, régions calmes sur deux colonnes</span></span></label>
            <label class="switch"><input type="radio" name="ra-format" value="long"${o.format === 'long' ? ' checked' : ''}><span><strong>Long</strong> <span class="hint">quatre à dix fiches par région, toutes en grand</span></span></label></fieldset></div>
        <div><h3>Envoi</h3>
          <label class="f"><span>Destinataires</span><textarea class="i" id="ra-to-list" rows="4" maxlength="8000" placeholder="prenom.nom@exemple.fr, equipe@exemple.fr" spellcheck="false" autocomplete="off">${esc(list)}</textarea></label>
          <p class="hint" id="ra-count"></p>
          <fieldset class="ra-fs"><legend>Envoyer automatiquement</legend><div class="row"><label class="switch"><input type="radio" name="ra-auto" value="1"${auto ? ' checked' : ''}><span>Oui</span></label><label class="switch"><input type="radio" name="ra-auto" value="0"${auto ? '' : ' checked'}><span>Non</span></label></div></fieldset>
          <p class="hint" id="ra-every"></p>
          <label class="f"><span>Plafond de dépense par mois ($)</span><input class="i" id="ra-cap" type="number" min="0" max="500" step="1" value="${esc(cap())}"></label>
          <button class="btn" id="ra-save">Enregistrer ces réglages</button></div></div>
        <div class="ra-go"><p id="ra-sum" translate="no"></p><p id="ra-cost"></p><div id="ra-msg"></div><div class="row" id="ra-act"></div></div></div></div>
      <div class="card" id="ra-hist"></div>`;
    wire(); paint(); history();
  }
  function buttons() {
    const el = $('#ra-act'); if (!el) return;
    el.innerHTML = confirming ? `<button class="btn primary" id="ra-yes">${confirming === 'send' ? 'Confirmer et envoyer' : 'Confirmer'}</button><button class="btn" id="ra-no">Annuler</button>`
      : '<button class="btn primary" data-go="send">Générer et envoyer une fois</button><button class="btn" data-go="draft">Générer sans envoyer</button>';
    el.querySelectorAll('[data-go]').forEach(b => { b.onclick = () => ask(b.dataset.go); });
    if (confirming) { $('#ra-no').onclick = () => { confirming = false; say(''); buttons(); }; $('#ra-yes').onclick = generate; $('#ra-yes').focus(); }
  }
  function paint() {
    const all = !o.zones.length, est = estimate(o), n = mails(list).filter(okMail).length, bad = mails(list).filter(m => !okMail(m)), err = problem(o), [a, b] = dates(o);
    $('#ra-zt').textContent = zoneText(o.zones);
    box.querySelectorAll('[data-z]').forEach(i => {
      const reg = i.closest('.ra-reg').dataset.reg, whole = o.zones.includes(reg), self = i.dataset.z === reg;
      i.checked = o.zones.includes(i.dataset.z) || (!self && whole); i.disabled = !self && whole;
      if (self) i.indeterminate = !whole && Z.regions.find(r => r.code === reg).countries.some(c => o.zones.includes(c.iso));
    });
    $('#ra-all').disabled = all;
    $('#ra-custom').hidden = o.period !== 'custom';
    $('#ra-dates').textContent = err ? T(err) : EN() ? `From ${day(a)} to ${day(b)}` : `Du ${day(a)} au ${day(b)}`;
    $('#ra-count').textContent = bad.length ? `${T('Adresse illisible :')} ${bad.slice(0, 3).join(', ')}` : n ? `${n} ${T(n > 1 ? 'destinataires, chacun reçoit son propre message' : 'destinataire')}` : T('Séparez les adresses par une virgule ou un retour à la ligne.');
    $('#ra-every').textContent = !auto ? T('Rien ne part sans votre demande.') : EVERY[o.period] ? `${T('Envoi')} ${T(EVERY[o.period])}, ${T('avec les réglages enregistrés.')}` : T('Pour un envoi automatique, choisissez une semaine, deux semaines ou un mois.');
    $('#ra-sum').textContent = summary(o);
    $('#ra-cost').innerHTML = `<span>Coût estimé :</span> <strong>${esc(usd(est))}</strong> · <span>reste ce mois-ci :</span> <strong>${esc(usd(left()))}</strong> / ${esc(usd(cap()))}`;
    $('#ra-cost').classList.toggle('over', est > left());
    buttons();
  }
  function wire() {
    $('#ra-open').onclick = () => { open = !open; $('#ra-form').hidden = !open; $('#ra-open').setAttribute('aria-expanded', open); };
    const set = (k, v) => { o[k] = v; confirming = false; say(''); paint(); };
    $('#ra-theme').onchange = e => set('theme', e.target.value); $('#ra-lang').onchange = e => set('lang', e.target.value);
    $('#ra-period').onchange = e => { if (e.target.value === 'custom' && !o.from) { [o.from, o.to] = dates(o); $('#ra-from').value = o.from; $('#ra-to').value = o.to; } set('period', e.target.value); };
    $('#ra-from').onchange = e => set('from', e.target.value || null); $('#ra-to').onchange = e => set('to', e.target.value || null);
    box.querySelectorAll('[name=ra-format]').forEach(i => { i.onchange = () => set('format', i.value); });
    box.querySelectorAll('[name=ra-auto]').forEach(i => { i.onchange = () => { auto = i.value === '1'; paint(); }; });
    $('#ra-to-list').oninput = e => { list = e.target.value; confirming = false; paint(); };
    $('#ra-all').onclick = () => set('zones', []);
    box.querySelectorAll('[data-z]').forEach(i => { i.onchange = () => {
      const reg = Z.regions.find(r => r.code === i.dataset.z);
      let z = o.zones.filter(x => x !== i.dataset.z && !(reg && reg.countries.some(c => c.iso === x)));   // une région cochée remplace ses pays
      if (i.checked) z = z.concat(i.dataset.z);
      set('zones', z);
    }; });
    box.querySelectorAll('[data-more]').forEach(b => { b.onclick = () => { const cs = b.closest('.ra-reg').querySelector('.ra-cs'); cs.hidden = !cs.hidden; b.setAttribute('aria-expanded', !cs.hidden); }; });
    $('#ra-zq').oninput = e => {
      const q = flat(e.target.value).trim();
      box.querySelectorAll('.ra-reg').forEach(r => {
        const own = flat(r.querySelector('strong').textContent).includes(q); let hit = 0;
        r.querySelectorAll('[data-n]').forEach(l => { const ok = !q || own || l.dataset.n.includes(q); l.hidden = !ok; if (ok) hit++; });
        r.hidden = !!q && !own && !hit; const cs = r.querySelector('.ra-cs'); cs.hidden = !q || (own && hit > 12);
        r.querySelector('[data-more]').setAttribute('aria-expanded', !cs.hidden);
      });
    };
    $('#ra-zones').onkeydown = e => { if (e.key === 'Escape') { e.currentTarget.open = false; e.currentTarget.querySelector('summary').focus(); } };
    $('#ra-save').onclick = save;
  }
  async function save() {
    const max = Number($('#ra-cap').value), ok = mails(list).filter(okMail);
    if (mails(list).some(m => !okMail(m))) return say('Corrigez l\'adresse illisible avant d\'enregistrer.');
    if (!(max >= 0 && max <= 500)) return say('Le plafond doit être compris entre 0 et 500 $.');
    if (auto && !EVERY[o.period]) return say('Pour un envoi automatique, choisissez une semaine, deux semaines ou un mois.');
    if (auto && !ok.length) return say('Ajoutez au moins un destinataire pour l\'envoi automatique.');
    if (auto && estimate(o) > max) return say('Le plafond du mois est plus bas que le coût d\'un seul rapport : relevez-le, réduisez les zones ou choisissez le format court.');
    $('#ra-save').disabled = true;
    try {
      const body = { id: 1, auto, recipients: ok.join(', '), options: o, monthly_usd: max, updated_at: new Date().toISOString() };
      await A.rest('radar_settings?on_conflict=id', { method: 'POST', body, headers: { Prefer: 'resolution=merge-duplicates,return=minimal' } });
      list = body.recipients; await load(); frame(); say(auto ? 'Réglages enregistrés : l\'envoi automatique est actif.' : 'Réglages enregistrés. Aucun envoi automatique.', 'ok');
    } catch (e) { say(e.message || 'Enregistrement impossible.'); $('#ra-save').disabled = false; }
  }
  function ask(kind) {
    const err = problem(o), all = mails(list);
    if (err) return say(err);
    if (kind === 'send' && all.some(m => !okMail(m))) return say('Corrigez l\'adresse illisible avant d\'envoyer.');
    if (kind === 'send' && !all.length) return say('Ajoutez au moins un destinataire, ou générez sans envoyer.');
    if (estimate(o) > left()) return say(NOTE.budget);
    confirming = kind; buttons();
    say(kind === 'send' ? 'Le rapport partira à toute la liste dès qu\'il sera écrit, sans relecture. Pour relire d\'abord, choisissez « Générer sans envoyer ».' : 'Le rapport sera écrit et gardé ici : vous pourrez le relire, puis l\'envoyer.', 'info');
  }
  async function generate() {
    const kind = confirming; $('#ra-yes').disabled = true;
    try {
      await A.rest('radar_editions', { method: 'POST', body: { options: o, recipients: kind === 'send' ? mails(list).filter(okMail).join(', ') : null }, headers: { Prefer: 'return=minimal' } });
      A.fn('trigger-collect', {}).catch(() => {});   // le robot « Radar » passe après chaque collecte : on en demande une tout de suite
      confirming = false; await load(); history(); paint();
      say('Demande enregistrée. Le robot la prend sous 30 minutes environ, puis écrit pendant 10 à 40 minutes. Vous pouvez quitter la page.', 'ok');
    } catch (e) { confirming = false; buttons(); say(e.message || 'Demande impossible.'); }
  }
  function history() {
    const el = $('#ra-hist'); if (!el) return;
    const late = r => r.status === 'queued' && Date.now() - Date.parse(r.created_at) > 2 * 36e5;
    el.innerHTML = `<h2>Rapports</h2>${S.rows.length ? S.rows.map(r => {
      const x = Object.assign({}, DEFAULT, r.options), [k, extra] = String(r.note || '').split(':'), n = r.counts, f = r.files || {}, [a, b] = r.period_from ? [r.period_from, r.period_to] : dates(x, Date.parse(r.created_at));
      const btn = (key, label) => (f[key] ? `<button class="btn small" data-file="${esc(f[key])}">${label}</button>` : '');
      return `<div class="check-card"><div class="h"><strong translate="no">${esc(EN() ? `${day(a)} to ${day(b)}` : `${day(a)} au ${day(b)}`)}</strong><span class="pill ${r.status === 'sent' ? 'approved' : r.status === 'failed' ? 'rejected' : r.status === 'ready' ? 'admin' : 'pending'}">${STATUS[r.status] || ''}</span></div>
        <div class="hint" translate="no">${esc(summary(x))}</div>
        <div class="hint"><span translate="no">${esc(when(r.created_at))}</span> · <span>${r.origin === 'auto' ? 'automatique' : 'à la demande'}</span>${+r.cost_usd ? ` · <span translate="no">${esc(usd(r.cost_usd))}</span>` : ''}${n ? ` · <span translate="no">${esc(n.total)}</span> <span>fiches</span> · <span translate="no">${esc(n.sources)}</span> <span>sources</span>` : ''}${r.sent_count ? ` · <span>reçu par</span> <span translate="no">${esc(r.sent_count)}</span>` : ''}</div>
        ${NOTE[k] ? `<div class="msg ${r.status === 'failed' ? 'err' : 'info'}">${NOTE[k]}${extra ? ` <span translate="no">(${esc(extra)})</span>` : ''}</div>` : ''}${late(r) ? '<div class="msg info">Toujours pas pris par le robot : vérifiez que le robot « Radar » est installé dans GitHub (guide de mise en ligne, partie K).</div>' : ''}
        <div class="row">${btn('pdf', 'PDF')}${btn('docx', 'Word')}${btn('journal', 'Journal interne')}${['ready', 'sent'].includes(r.status) && f.pdf ? `<button class="btn small" data-send="${esc(r.id)}">${r.status === 'sent' ? 'Renvoyer à la liste' : 'Envoyer à la liste'}</button>` : ''}${r.status === 'queued' ? `<button class="btn small" data-cancel="${esc(r.id)}">Annuler la demande</button>` : ''}</div></div>`;
    }).join('') : '<p class="empty">Aucun rapport pour l\'instant.</p>'}`;
    el.querySelectorAll('[data-file]').forEach(b => { b.onclick = async () => {
      const w = window.open('', '_blank');   // ouvert pendant le clic : sinon le navigateur le bloque
      try { const u = await A.signedUrl('angor-radar', b.dataset.file, 300); if (w) { w.opener = null; w.location = u; } else location.href = u; } catch (e) { if (w) w.close(); open = true; $('#ra-form').hidden = false; say(e.message); }
    }; });
    el.querySelectorAll('[data-cancel]').forEach(b => { b.onclick = async () => { b.disabled = true; await A.rest(`radar_editions?id=eq.${b.dataset.cancel}&status=eq.queued`, { method: 'DELETE' }).catch(() => {}); await tick(true); }; });
    el.querySelectorAll('[data-send]').forEach(b => { b.onclick = async () => {
      const to = mails(list).filter(okMail);
      if (!to.length) { open = true; $('#ra-form').hidden = false; $('#ra-to-list').focus(); return say('Ajoutez au moins un destinataire.'); }
      if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = `${T('Confirmer l\'envoi :')} ${to.length} ${T(to.length > 1 ? 'destinataires' : 'destinataire')}`; return; }
      b.disabled = true;
      await A.rest(`radar_editions?id=eq.${b.dataset.send}`, { method: 'PATCH', body: { status: 'to_send', recipients: to.join(', '), note: null }, headers: { Prefer: 'return=minimal' } }).catch(e => say(e.message));
      A.fn('trigger-collect', {}).catch(() => {}); await tick(true);
    }; });
    clearTimeout(timer);
    if (S.rows.some(r => ['queued', 'writing', 'to_send'].includes(r.status))) timer = setTimeout(tick, 45000);
  }
  async function tick(now) {
    if (!box || !box.isConnected) return;
    if (!now && document.hidden) { timer = setTimeout(tick, 45000); return; }
    try { await load(); history(); if (!confirming) paint(); } catch (e) { timer = setTimeout(tick, 90000); }
  }
  async function load() {
    const d = new Date(), first = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1)).toISOString();
    const [conf, rows, month] = await Promise.all([A.rest('radar_settings?select=*&id=eq.1'), A.rest('radar_editions?select=*&order=created_at.desc&limit=20'),
      A.rest(`radar_editions?select=cost_usd&created_at=gte.${first}`)]);
    S = { conf: (conf || [])[0] || {}, rows: rows || [], spent: (month || []).reduce((s, r) => s + +(r.cost_usd || 0), 0) };
  }
  async function render(el) {
    box = el; clearTimeout(timer); confirming = false;
    box.innerHTML = '<div class="card"><p class="hint">Chargement…</p></div>';
    try { await load(); } catch (e) {
      if (e.status === 404 || /radar_/.test(e.message || '')) return install();
      box.innerHTML = `<div class="card"><h2>Rapport hebdomadaire</h2><div class="msg err">${esc(e.message)}</div></div>`; return;
    }
    if (!o) { o = Object.assign({}, DEFAULT, { lang: L() }, S.conf.options || {}); o.zones = (o.zones || []).slice(); list = S.conf.recipients || ''; auto = !!S.conf.auto; }
    frame();
  }
  return { render, dates, regionsOf, stop: () => clearTimeout(timer) };
})();
