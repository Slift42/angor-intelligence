/* Angor – éléments d'interface communs au Centre de coordination et à ses Réglages (v0.142).
   AngorFlow : logigramme en bannière (étapes numérotées, cliquables vers leur onglet, étape courante mise en avant),
   repliable en une barre d'étapes ; le choix (déplié ou replié) est gardé dans le navigateur. */
(function () {
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const tr = s => (window.AngorTr || (x => x))(s);
  const get = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const put = (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* navigation privée */ } };
  const ICONS = {   // traits simples, couleur du texte (currentColor)
    in: '<path d="M4 12h10M10 6l6 6-6 6"/><path d="M20 4v16"/>',
    sort: '<path d="M4 6h16M7 12h10M10 18h4"/>',
    case: '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M9 5V3h6v2M8 11h8M8 15h5"/>',
    learn: '<path d="M4 18 9 12l4 3 7-9"/><path d="M15 6h5v5"/>',
    report: '<path d="M5 20V10M11 20V4M17 20v-7"/>',
    team: '<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><circle cx="17" cy="9" r="2.4"/><path d="M15.5 14.2c3 .2 5.5 2.6 5.5 5.8"/>',
    org: '<path d="M4 20V6l8-3 8 3v14"/><path d="M9 20v-5h6v5M8 9h2M14 9h2"/>',
    desk: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
    risk: '<path d="M12 3 2.5 20h19L12 3z"/><path d="M12 10v4M12 17h.01"/>',
    plan: '<path d="M6 4h12v16H6z"/><path d="M9 9l2 2 4-4M9 15h6"/>',
    check: '<path d="M5 12l4 4 10-10"/>' };
  const icon = k => `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICONS[k] || ''}</svg>`;

  /* steps : [{ icon, title, desc, tab, count, done, chips: [{tab, label, count}], extra (HTML déjà échappé) }]
     opts : { id, heading, current (onglet ouvert), loop (phrase de la boucle), key (localStorage), kind: 'flow' | 'setup' } */
  function banner(steps, opts) {
    const saved = get(opts.key), folded = saved === '0' || (saved === null && window.innerWidth < 700), cur = opts.current;   // téléphone : replié d'office
    const isCur = s => s.tab === cur || (s.chips || []).some(c => c.tab === cur);
    const count = n => n ? `<span class="fl-c">${esc(n)}</span>` : '';
    const strip = steps.map((s, i) => `<button type="button" class="fl-dot${isCur(s) ? ' on' : ''}${s.done ? ' done' : ''}" data-go="${esc(s.tab || (s.chips || [{}])[0].tab)}"${isCur(s) ? ' aria-current="step"' : ''}>
        <span class="fl-k">${s.done ? icon('check') : i + 1}</span><span>${esc(tr(s.title))}</span>${count(s.count)}</button>`).join('<span class="fl-sep" aria-hidden="true"></span>');
    const cards = steps.map((s, i) => `<li class="fl-s${isCur(s) ? ' on' : ''}${s.done ? ' done' : ''}"${isCur(s) ? ' aria-current="step"' : ''}>
        ${s.tab ? `<button type="button" class="fl-b" data-go="${esc(s.tab)}">` : '<div class="fl-b">'}
          <span class="fl-top"><span class="fl-k">${s.done ? icon('check') : i + 1}</span><span class="fl-i">${icon(s.icon)}</span>${count(s.count)}</span>
          <strong>${esc(tr(s.title))}</strong><span class="fl-d">${esc(tr(s.desc))}</span>${s.extra || ''}
          ${!s.tab && (s.chips || []).length ? `<span class="fl-chips">${s.chips.map(c => `<button type="button" class="fl-chip${c.tab === cur ? ' on' : ''}" data-go="${esc(c.tab)}">${esc(tr(c.label))}${count(c.count)}</button>`).join('')}</span>` : ''}
        ${s.tab ? '</button>' : '</div>'}</li>`).join('');
    return `<section class="flow ${opts.kind || 'flow'}${folded ? ' folded' : ''}" id="${esc(opts.id)}" aria-label="${esc(tr(opts.heading))}">
      <div class="fl-h"><strong>${esc(tr(opts.heading))}</strong>${opts.sub ? `<span class="hint">${esc(tr(opts.sub))}</span>` : ''}<span class="sp"></span>
        <button type="button" class="btn small fl-t" aria-expanded="${!folded}" aria-controls="${esc(opts.id)}-full">${esc(tr(folded ? 'Afficher le schéma' : 'Replier'))}</button></div>
      <div class="fl-strip" ${folded ? '' : 'hidden'}>${strip}</div>
      <div class="fl-full" id="${esc(opts.id)}-full" ${folded ? 'hidden' : ''}><ol class="fl-l">${cards}</ol>
        ${opts.loop ? `<div class="fl-loop" aria-hidden="false"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 4v4h-4"/></svg><span>${esc(tr(opts.loop))}</span></div>` : ''}</div></section>`;
  }
  function bind(root, opts, onGo) {
    const el = root.querySelector('#' + opts.id); if (!el) return;
    el.querySelectorAll('[data-go]').forEach(b => { b.onclick = () => onGo(b.dataset.go); });
    const t = el.querySelector('.fl-t');
    t.onclick = () => {
      const fold = !el.classList.contains('folded');
      el.classList.toggle('folded', fold); put(opts.key, fold ? '0' : '1');
      el.querySelector('.fl-full').hidden = fold; el.querySelector('.fl-strip').hidden = !fold;
      t.textContent = tr(fold ? 'Afficher le schéma' : 'Replier'); t.setAttribute('aria-expanded', String(!fold));
    };
  }
  /* v0.143 : étapes de mise en place, qui servent aussi d'onglets (Réglages). steps : [{ tab, icon, title, status, done }] */
  function stepper(steps, current, heading) {
    const n = steps.filter(s => s.done).length, pct = Math.round(100 * n / steps.length);
    return `<section class="stp-w" aria-label="${esc(tr(heading))}"><div class="stp-h"><strong>${esc(tr(heading))}</strong>
        <span class="hint">${n} / ${steps.length} ${esc(tr((window.AngorLang === 'en' ? n !== 1 : n > 1) ? 'étapes terminées' : 'étape terminée'))}</span>
        <span class="stp-bar" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}"><i style="width:${pct}%"></i></span></div>
      <div class="stp tabs" role="tablist">${steps.map((s, i) => `<button role="tab" data-tab="${esc(s.tab)}" aria-selected="${s.tab === current}" class="stp-s${s.done ? ' done' : ''}">
        <span class="fl-k">${s.done ? icon('check') : i + 1}</span><span class="stp-t"><span class="stp-n">${esc(tr(s.title))}</span><span class="stp-st">${esc(tr(s.status))}</span></span></button>`).join('')}</div></section>`;
  }
  /* v0.144 : transition d'onglet. mark() avant de redessiner (position du trait sous l'onglet actif), settle() après :
     le trait glisse de l'ancien onglet au nouveau et les cartes du nouvel onglet montent en fondu. */
  const reduced = () => window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function mark(root) {
    const t = root.querySelector('.tabs:not(.stp)'), b = t && t.querySelector('[aria-selected="true"]');
    return b ? { x: b.offsetLeft, w: b.offsetWidth, enter: true } : { enter: true };
  }
  function settle(root, prev) {
    const t = root.querySelector('.tabs:not(.stp)');
    if (t) {
      const b = t.querySelector('[aria-selected="true"]');
      if (b) {
        const ink = document.createElement('span'); ink.className = 'tab-ink'; ink.setAttribute('aria-hidden', 'true');
        const go = (x, w) => { ink.style.transform = `translateX(${x}px)`; ink.style.width = w + 'px'; };
        t.classList.add('has-ink'); t.appendChild(ink);
        if (prev && prev.w && !reduced()) { ink.style.transition = 'none'; go(prev.x, prev.w); ink.getBoundingClientRect(); ink.style.transition = ''; }
        requestAnimationFrame(() => go(b.offsetLeft, b.offsetWidth));
        if (prev && prev.enter && b.scrollIntoView && t.scrollWidth > t.clientWidth) b.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: reduced() ? 'auto' : 'smooth' });
      }
    }
    if (prev && prev.enter) ['#body', '.tab-help'].forEach(s => { const el = root.querySelector(s); if (el) el.classList.add('enter'); });
  }
  /* v0.145 : en-tête de l'organisation (initiales, nom, chiffres clés en pastilles) */
  function hero(name, kpis, sub) {
    const ini = String(name || '?').split(/[\s'’-]+/).filter(Boolean).slice(0, 2).map(w => w[0]).join('').toUpperCase();
    return `<div class="hero"><span class="ava" aria-hidden="true">${esc(ini)}</span><div class="hero-t"><h1>${esc(name)}</h1>
      <div class="kps">${kpis.map(k => `<span class="kp${k.tone ? ' ' + k.tone : ''}"><b>${esc(k.n)}</b> <span>${esc(tr(k.label))}</span></span>`).join('')}${sub ? `<span class="hint">${sub}</span>` : ''}</div></div></div>`;
  }
  /* v0.145 : barre « modifications non enregistrées » sous un formulaire (glisse du bas de l'écran) */
  function savebar(form, onCancel) {
    if (!form) return;
    const bar = document.createElement('div'); bar.className = 'savebar'; bar.hidden = true; bar.setAttribute('role', 'status');
    bar.innerHTML = `<span class="sb-dot" aria-hidden="true"></span><span>${esc(tr('Modifications non enregistrées'))}</span><span class="sp"></span>
      <button type="button" class="btn small" data-sb="cancel">${esc(tr('Annuler'))}</button><button type="button" class="btn small primary" data-sb="save">${esc(tr('Enregistrer'))}</button>`;
    form.after(bar);
    const on = () => { if (bar.hidden) { bar.hidden = false; window.onbeforeunload = () => true; } };
    form.addEventListener('input', on); form.addEventListener('change', on);
    form.addEventListener('submit', () => { bar.hidden = true; window.onbeforeunload = null; });
    bar.querySelector('[data-sb=save]').onclick = () => form.requestSubmit();
    bar.querySelector('[data-sb=cancel]').onclick = () => { window.onbeforeunload = null; bar.hidden = true; onCancel(); };
  }
  /* v0.148 : sur téléphone, chaque tableau devient une pile de cartes. Chaque cellule reçoit l'intitulé de sa colonne
     (data-label, affiché en petit à gauche) ; la première cellule sert de titre de carte. Les tableaux ajoutés plus tard
     (onglets chargés en différé) sont traités au fil de l'eau. Exclure un tableau : classe no-cards. */
  function cardify(root) {
    (root || document).querySelectorAll('table.t:not(.cardy):not(.no-cards):not(.resp)').forEach(t => {
      const hs = [...(t.tHead && t.tHead.rows[0] ? t.tHead.rows[0].cells : [])].map(th => { const c = th.cloneNode(true); c.querySelectorAll('button, .tip').forEach(x => x.remove()); return tr(c.textContent.trim()); });
      if (!hs.length) return;
      t.classList.add('cardy');
      t.querySelectorAll('tbody > tr').forEach(r => { let i = 0; [...r.children].forEach(td => { if (hs[i]) td.setAttribute('data-label', hs[i]); i += +td.colSpan || 1; }); });
    });
  }
  let cq = 0;
  const watch = () => { new MutationObserver(() => { if (!cq) cq = requestAnimationFrame(() => { cq = 0; cardify(document); }); }).observe(document.body, { childList: true, subtree: true }); cardify(document); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', watch); else watch();
  window.AngorFlow = { banner, bind, icon, stepper, mark, settle, hero, savebar, cardify };
})();
