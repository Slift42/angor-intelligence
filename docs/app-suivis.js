/* Angor Intelligence – carte : Pulse, cotation, vérification, suivis, partage, aide à la décision de voyage (v0.229, sorti de app.js).
   Appelé une fois par app.js, qui lui donne « HUB » : ses fonctions et son état. Les noms repris ci-dessous ne changent jamais ;
   ceux écrits « HUB.nom » peuvent changer (état) ou sont définis plus loin dans app.js. */
window.AngorAppSuivis = function (HUB) {
  'use strict';
  const { $, ACC, AI_URL, D, EVENTS, HOT_OF, PULSE, RISK, TAX, ago, aiCall, catLabel, cityPoint, countryName, countryProps, ensureCalendar, esc, evT, flagImg,
    fmtDay, hiddenByReliable, hostOf, icon, isAuto, loc, map, openDrawer, openEvent, periodLabel, persist, pulseColor, refresh, renderAll, renderCountries,
    reopenDrawer, riskLabel, sevColor, sevLabel, sourceLabel, state, store, t, toast, ttl, when } = HUB;

  /* ------------------------------------------------------------------ Pulse, cotation, vérification, suivis, partage */
  /* v0.77 – une seule note pays (niveau 1 à 5) et sa tendance. La tendance vient de l'indice de stabilité calculé par le
     robot (data.pulse : 0 = très instable, 100 = stable) : une baisse de 3 points ou plus en 7 jours = risque « en hausse ». */
  function trendOf(iso) {
    const p = PULSE[iso]; if (!p || p.d7 == null) return null;
    return { kind: p.d7 <= -3 ? 'up' : p.d7 >= 3 ? 'down' : 'flat', d7: p.d7, d30: p.d30, p };
  }
  const TREND_ICON = { up: '↗', down: '↘', flat: '→' };
  function riskTrendChip(iso) {
    const tr = trendOf(iso); if (!tr) return '';
    return `<span class="trend-chip ${tr.kind}" title="${esc(t('trend_title'))}">${TREND_ICON[tr.kind]} ${esc(t('trend_' + tr.kind))}</span>`;
  }
  function spark(vals, w = 220, h = 44) {
    if (!vals || vals.length < 2) return '';
    const mn = Math.max(0, Math.min(...vals) - 5), mx = Math.min(100, Math.max(...vals) + 5), span = Math.max(1, mx - mn);
    const pts = vals.map((v, i) => `${(i / (vals.length - 1) * (w - 4) + 2).toFixed(1)},${(h - 2 - (v - mn) / span * (h - 4)).toFixed(1)}`).join(' ');
    const last = vals[vals.length - 1];
    return `<svg class="spark" viewBox="0 0 ${w} ${h}" width="100%" height="${h}" preserveAspectRatio="none"><polyline points="${pts}" fill="none" stroke="${pulseColor(100 - last)}" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>`;
  }
  function driverText(d) {
    if (d.type === 'category') return t('drv_cat', catLabel(d.category).toLowerCase(), d.delta);
    if (d.type === 'advisory') return t('drv_adv', d.source, d.from, d.to, fmtDay(d.date));
    return '';
  }
  function hotFamLine(f) {
    const label = (t('hot_fam') || {})[f.kind] || f.kind, top = f.top || {};
    const detail = f.kind === 'avis' ? t('hot_adv', String(top.source || '').split(' ')[0], top.from, top.to)
      : f.kind === 'chaine' ? t('hot_chain', top.code || '', top.place || '') : (top.id ? evT(top) : '');
    const link = top.id && EVENTS.some(e => e.id === top.id);
    return `<li><strong>${esc(label)}</strong>${f.n > 1 ? ` <span class="muted">×${f.n}</span>` : ''} — ${link ? `<a href="#" data-hot-ev="${esc(top.id)}">${esc(detail)}</a>` : esc(detail)}</li>`;
  }
  function hotSection(iso) {
    const h = HOT_OF[iso]; if (!h) return '';
    return `<div class="d-sec hot-sec"><h3>${icon('flame', 14)} ${esc(t('hot_title'))} · ${esc(t('hot_n', h.n))}</h3><ul class="plain">${h.families.map(hotFamLine).join('')}</ul><div class="hint">${esc(t('hot_hint'))}</div></div>`;
  }
  const hotChip = iso => HOT_OF[iso] ? `<span class="hot-chip" title="${esc(t('hot_n', HOT_OF[iso].n))}">${icon('flame', 11)}${esc(t('hot_chip'))}</span>` : '';
  /* Brief pays en un clic (v0.86, plan P0 n° 14, idée reprise de World Monitor) : frise des 7 derniers jours dans la fiche
     pays, résumé automatique, faits marquants, et synthèse rédigée par le relais IA (tâche « brief ») en citant les sources.
     Rien de l'utilisateur n'est envoyé à l'IA : le pays, ses avis officiels et les faits publics de la semaine. */
  const WEEK_AI = {};
  const srcNames = e => [...new Set((e.sources || []).map(x => x.name === 'Press (via GDELT)' ? hostOf(x.url) : x.name).filter(Boolean))];
  function weekData(iso) {
    const d0 = new Date(); d0.setHours(0, 0, 0, 0);
    const days = Array.from({ length: 7 }, (_, i) => { const d = new Date(d0); d.setDate(d0.getDate() - 6 + i); return d; });
    const evs = EVENTS.filter(e => e.country === iso && e._t >= days[0].getTime() && !hiddenByReliable(e));
    const by = days.map((d, i) => evs.filter(e => e._t >= d.getTime() && (i === 6 || e._t < days[i + 1].getTime())));
    return { days, evs, by };
  }
  const wkLoc = () => (state.lang === 'fr' ? 'fr-FR' : 'en-GB');
  const wkDay = (d, long) => d.toLocaleDateString(wkLoc(), long ? { weekday: 'long', day: 'numeric', month: 'long' } : { weekday: 'short', day: 'numeric' });
  function weekList(list, head) {
    const top = list.slice().sort((a, b) => b.severity - a.severity || b._t - a._t).slice(0, 6);
    return `<div class="small wk-head"><strong>${esc(head)}</strong></div><ul class="mini-list">${top.map(e => `<li data-event="${esc(e.id)}"><span class="dot" style="background:${sevColor(e.severity)}"></span><span class="t">${ttl(e)}</span><span class="w">${esc(new Date(e._t).toLocaleDateString(wkLoc(), { day: 'numeric', month: 'short' }))}</span></li>`).join('')}</ul>`;
  }
  function weekAiHtml(text) {
    return esc(text).split(/\n{2,}/).map(p => `<p>${p.replace(/\n/g, '<br>').replace(/\[([^\]\n]{1,60})\]/g, '<span class="wk-cite">[$1]</span>')}</p>`).join('');
  }
  function weekSection(iso) {
    const { days, evs, by } = weekData(iso);
    const max = Math.max(1, ...by.map(x => x.length));
    const cells = by.map((list, i) => {
      const top = list.reduce((m, e) => Math.max(m, e.severity), 0);
      return `<button type="button" class="wk-day${i === 6 ? ' today' : ''}" data-wk-day="${i}" data-wk-iso="${iso}" ${list.length ? '' : 'disabled'} aria-label="${esc(wkDay(days[i], true) + ' · ' + t('wk_day', list.length))}">
        <span class="wk-bar"><i style="height:${list.length ? Math.max(8, Math.round(list.length / max * 100)) : 0}%;background:${top ? sevColor(top) : 'transparent'}"></i></span>
        <span class="wk-n">${list.length}</span><span class="wk-d">${esc(wkDay(days[i]))}</span></button>`;
    }).join('');
    const peakI = by.reduce((b, x, i) => (x.length > by[b].length ? i : b), 0);
    const peak = by[peakI].length > 1 && by.filter(x => x.length === by[peakI].length).length === 1;   // pic net seulement
    const cats = Object.entries(evs.reduce((m, e) => (m[e.category] = (m[e.category] || 0) + 1, m), {})).sort((a, b) => b[1] - a[1]).slice(0, 3)
      .map(([c]) => catLabel(c)).join(', ');
    const auto = evs.length ? t('wk_auto', evs.length, evs.filter(e => e.severity >= 3).length, peak ? wkDay(days[peakI], true) : '', cats) : t('wk_none');
    const cached = WEEK_AI[iso + state.lang];
    return `<div class="d-sec wk-sec" id="wk-${iso}"><h3>${icon('calendar', 14)} ${t('wk_title')}</h3>
      <div class="wk-strip">${cells}</div><p class="small wk-auto">${esc(auto)}</p>
      <div class="wk-list">${evs.length ? weekList(evs, t('wk_top')) : ''}</div>
      ${AI_URL && evs.length ? `<div class="wk-ai-box">${cached ? `<div class="wk-ai">${weekAiHtml(cached)}</div><div class="hint">${esc(t('wk_ai_note'))}</div>`
        : `<button type="button" class="btn small" data-wk-ai="${iso}">${icon('message-circle', 13)}${esc(t('wk_ai'))}</button>`}</div>` : ''}</div>`;
  }
  function weekContext(iso) {
    const { days, evs } = weekData(iso), r = RISK[iso], tr = trendOf(iso), fr = state.lang === 'fr';
    const d = x => x.toLocaleDateString(wkLoc(), { day: '2-digit', month: '2-digit' });
    const lines = [`${fr ? 'PAYS' : 'COUNTRY'} : ${countryName(iso) || iso}.` + (r ? ` ${fr ? 'Niveau de risque Angor' : 'Angor risk level'} : ${r.level}/5 (${riskLabel(r.level)}).` : '')
      + (tr ? ` ${fr ? 'Tendance' : 'Trend'} : ${t('trend_' + tr.kind)} (${fr ? 'variation du risque' : 'risk change'} ${tr.d7 > 0 ? '-' : '+'}${Math.abs(tr.d7)} ${fr ? 'points sur 7 jours' : 'points over 7 days'}).` : '')];
    const adv = Object.entries((r && r.advisories) || {}).map(([src, a]) => `[${src}] ${fr ? 'niveau' : 'level'} ${a.level}/${a.scale || 4}${a.label ? ' – ' + loc(a.label) : ''}`);
    if (adv.length) lines.push((fr ? 'AVIS OFFICIELS : ' : 'OFFICIAL ADVISORIES: ') + adv.join(' ; '));
    lines.push(`${fr ? 'FAITS DES 7 DERNIERS JOURS' : 'EVENTS OF THE LAST 7 DAYS'} (${d(days[0])} – ${d(days[6])}), ${fr ? 'du plus grave au moins grave' : 'most serious first'} :`);
    evs.slice().sort((a, b) => b.severity - a.severity || b._t - a._t).slice(0, 40).forEach(e => {
      const title = evT(e);
      lines.push(`- ${d(new Date(e._t))} · ${sevLabel(e.severity)} · ${catLabel(e.category)}${e.place ? ' · ' + loc(e.place) : ''} · « ${String(title).slice(0, 200)} » [${srcNames(e).slice(0, 3).join(', ') || e.source || 'Angor'}]`);
    });
    return lines.join('\n');
  }
  async function weekAi(iso, btn) {
    btn.disabled = true; btn.textContent = t('wk_ai_busy');
    try {
      WEEK_AI[iso + state.lang] = await aiCall('brief', t('wk_q', countryName(iso) || iso), weekContext(iso));
      const box = btn.closest('.wk-ai-box');
      if (box) box.innerHTML = `<div class="wk-ai">${weekAiHtml(WEEK_AI[iso + state.lang])}</div><div class="hint">${esc(t('wk_ai_note'))}</div>`;
    } catch (e) { btn.textContent = t('wk_ai_fail'); }
  }
  const SUBREG = { 'Southern Asia': 'Asie du Sud', 'South-Eastern Asia': 'Asie du Sud-Est', 'Eastern Asia': 'Asie de l’Est', 'Central Asia': 'Asie centrale', 'Western Asia': 'Moyen-Orient',
    'Northern Africa': 'Afrique du Nord', 'Western Africa': 'Afrique de l’Ouest', 'Middle Africa': 'Afrique centrale', 'Eastern Africa': 'Afrique de l’Est', 'Southern Africa': 'Afrique australe',
    'Northern Europe': 'Europe du Nord', 'Western Europe': 'Europe de l’Ouest', 'Southern Europe': 'Europe du Sud', 'Eastern Europe': 'Europe de l’Est',
    'Northern America': 'Amérique du Nord', 'Central America': 'Amérique centrale', 'Caribbean': 'Caraïbes', 'South America': 'Amérique du Sud',
    'Australia and New Zealand': 'Australie et Nouvelle-Zélande', 'Melanesia': 'Mélanésie', 'Micronesia': 'Micronésie', 'Polynesia': 'Polynésie' };
  const regionName = r => state.lang === 'fr' ? SUBREG[r] || r || '' : r || '';
  /* v0.208 : le pays en quatre cases (incidents, bilan, tendance, avis officiels), puis les faits marquants de la semaine */
  function countryFacts(iso) {
    const { evs } = weekData(iso), p = PULSE[iso], tr = trendOf(iso), r = RISK[iso], en = state.lang === 'en';
    const grave = evs.filter(e => e.severity >= 3).length, dead = evs.filter(e => e.toll && e.toll.dead > 0), sum = dead.reduce((s, e) => s + e.toll.dead, 0);
    const av = Object.values((r && r.advisories) || {}), lv = av.map(a => a.max || a.level || 0), four = av.length && av.every(a => (a.scale || 4) === 4);
    const top = evs.slice().sort((a, b) => b.severity - a.severity || ((b.toll || {}).dead || 0) - ((a.toll || {}).dead || 0) || b._t - a._t).slice(0, 3);
    const n = x => x.toLocaleString(en ? 'en-GB' : 'fr-FR'), delta = p && p.d7 != null ? -p.d7 : null;
    return `<div class="d-sec cf"><h3>${esc(t('cf_title'))}</h3>${AngorFacts.grid([
      [t('cf_inc'), n(evs.length), [grave ? t('cf_grave', grave) : t('cf_nograve')]],
      [t('cf_toll'), dead.length ? t('cf_dead', n(sum), sum) : t('cf_notoll'), [dead.length ? t('cf_in', dead.length) : ''], dead.length > 0],
      [t('cf_trend'), tr ? t('trend_' + tr.kind) : '—', [delta == null ? '' : t('cf_delta', (delta > 0 ? '+' : '') + delta)]],
      [t('cf_adv'), av.length ? (four ? `${Math.max(...lv)}/4` : String(av.length)) : '—', [av.length ? (four ? t('cf_advn', av.length, Math.min(...lv), Math.max(...lv)) : '') : t('cf_noadv')]]])}
      ${top.length ? `<ul class="mini-list cf-top">${top.map(e => { const c = AngorFacts.told(e, evT(e)) ? '' : AngorFacts.chip(e, en);
        return `<li data-event="${esc(e.id)}"><span class="dot" style="background:${sevColor(e.severity)}"></span><span class="t">${c ? `<b class="toll-chip">${esc(c)}</b> · ` : ''}${ttl(e)}</span><span class="w">${esc(when(e))}</span></li>`; }).join('')}</ul>` : ''}</div>`;
  }
  function trendSection(iso) {
    const p = PULSE[iso], tr = trendOf(iso), r = RISK[iso]; if (!p && !r) return '';
    const fmt = v => v == null ? '—' : (v > 0 ? '+' : '') + v;
    return `<div class="d-sec"><h3>${icon('activity', 14)} ${t('trend_title')}</h3>
      <div class="pulse-big"><div><div class="name">${tr ? `<span class="trend-chip ${tr.kind}">${TREND_ICON[tr.kind]} ${esc(t('trend_' + tr.kind))}</span>` : ''}</div>
        ${p && p.d7 != null ? `<div class="desc">${esc(t('trend_line', fmt(p.d7 == null ? null : -p.d7), fmt(p.d30 == null ? null : -p.d30)))}</div>` : ''}</div></div>
      ${p && p.spark ? spark(p.spark.map(v => 100 - v)) : ''}
      ${!tr ? `<div class="hint">${t('trend_na')}</div>` : ''}
      ${p && (p.drivers || []).length ? `<div class="small"><strong>${t('trend_drivers')}</strong></div><ul class="plain">${p.drivers.map(d => `<li>${esc(driverText(d))}</li>`).join('')}</ul>` : ''}
      <div class="hint">${t('trend_hint')}</div></div>`;
  }

  function admText(code) {
    if (!code) return '';
    return `${t('adm_rel')[code[0]] || ''}, ${t('adm_cred')[code[1]] || ''}`;
  }
  function admBadge(e, big) {
    if (!e.admiralty) return '';
    const c = e.admiralty, cls = 'adm adm-' + c[0].toLowerCase() + (big ? ' big' : '');
    return `<span class="${cls}" title="${esc(t('adm_title') + ' : ' + c + ' – ' + admText(c))}">${esc(c)}</span>`;
  }
  const verBadge = e => e.verified && e.verified.status !== 'false' ? `<span class="tag verified" title="${esc(t('verified'))}">${icon('badge-check', 11)} ${esc(t('verified'))}</span>` : '';
  function toggleWatch(iso) {
    if (state.watch.has(iso)) { state.watch.delete(iso); toast(t('watch_removed')); } else { state.watch.add(iso); toast(t('watch_added')); }
    persist(); renderCountries(); reopenDrawer(); if (state.onlyWatch) refresh();
  }
  function copyText(text, msg, ms) {
    const done = () => toast(msg, ms || 4000);
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(done, () => fallbackCopy(text, done));
    else fallbackCopy(text, done);
  }
  function fallbackCopy(text, done) {
    const ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); } catch (e) { /* copie impossible */ }
    ta.remove(); done();
  }
  /** Paramètres d'URL décrivant la vue courante (période, filtres, calques, carte, fiche ouverte). */
  function viewParams() {
    const P = new URLSearchParams();
    if (state.range) { P.set('from', state.range.from); P.set('to', state.range.to); } else P.set('h', String(state.hours));
    const sev = [1, 2, 3, 4].filter(x => state.sev[x]).join(''); if (sev !== '1234') P.set('sev', sev);
    if (state.cats.size < Object.keys(TAX.categories).length) P.set('cats', [...state.cats].join(','));
    if (state.hideAuto) P.set('auto', '0');
    if (!state.reliable) P.set('fiable', '0');
    if (state.onlyVerified) P.set('verified', '1');
    if (state.onlyWatch) { P.set('watch', '1'); if (state.watch.size) P.set('watchlist', [...state.watch].join(',')); }
    if (state.countryLayer !== 'risk') P.set('layer', state.countryLayer);
    if (state.basemap !== 'detail') P.set('base', state.basemap);
    if (state.tab !== 'alerts') P.set('tab', state.tab);
    const c = map.getCenter(); P.set('m', `${c.lat.toFixed(3)},${L.Util.wrapNum(c.lng, [-180, 180], true).toFixed(3)},${map.getZoom()}`);
    if (state.crisisFocus) P.set('focus', state.crisisFocus);
    if (state.drawer && !$('#drawer').hidden) P.set({ event: 'e', country: 'c', crisis: 'k' }[state.drawer.kind] || 'x', state.drawer.id || '');
    P.delete('x');
    return P.toString();
  }
  const viewUrl = () => location.origin + location.pathname + '?' + viewParams();
  function renderViews() {
    const views = store.get('vs-views', []);
    $('#views-pop').innerHTML = `<div class="card-title">${t('views_title')}</div>
      <form id="view-form" class="view-form"><input class="field" id="view-name" maxlength="60" placeholder="${esc(t('view_ph'))}"><button class="btn primary small" type="submit">${icon('bookmark', 13)}${esc(t('view_save'))}</button></form>
      ${views.length ? `<ul class="views-list">${views.map((v, i) => `<li><a href="?${esc(v.q)}" data-view="${i}">${esc(v.name)}</a>
        <button class="icon-btn small" data-vlink="${i}" title="${esc(t('view_link'))}">${icon('link', 13)}</button><button class="icon-btn small" data-vdel="${i}" title="${esc(t('delete'))}">${icon('trash-2', 13)}</button></li>`).join('')}</ul>` : `<p class="hint">${t('views_empty')}</p>`}`;
  }
  function bindShare() {
    $('#btn-share').innerHTML = icon('share-2', 15) + `<span>${esc(t('share'))}</span>`;
    $('#btn-views').innerHTML = icon('bookmark', 15) + `<span>${esc(t('views'))}</span>`;
    $('#btn-share').addEventListener('click', () => { const u = viewUrl(); history.replaceState(null, '', '?' + viewParams()); copyText(u, t('share_done')); });
    $('#btn-views').addEventListener('click', ev => { ev.stopPropagation(); const pop = $('#views-pop'); pop.hidden = !pop.hidden; if (!pop.hidden) { renderViews(); $('#view-name').focus(); } });
    $('#views-pop').addEventListener('submit', ev => {
      ev.preventDefault();
      const name = $('#view-name').value.trim() || `${periodLabel()} – ${new Date().toLocaleDateString()}`;
      const views = store.get('vs-views', []); views.unshift({ name, q: viewParams() }); store.set('vs-views', views.slice(0, 30));
      renderViews(); toast(t('view_saved'));
    });
    $('#views-pop').addEventListener('click', ev => {
      ev.stopPropagation();
      const views = store.get('vs-views', []);
      const del = ev.target.closest('[data-vdel]'), lk = ev.target.closest('[data-vlink]');
      if (del) { views.splice(+del.dataset.vdel, 1); store.set('vs-views', views); renderViews(); }
      else if (lk) copyText(location.origin + location.pathname + '?' + views[+lk.dataset.vlink].q, t('share_done'));
    });
    document.addEventListener('click', ev => { if (!ev.target.closest('#views-pop') && !ev.target.closest('#btn-views')) $('#views-pop').hidden = true; });
  }
  /* Mode analyste (?analyste=1) : valider, infirmer ou corriger un incident ; décisions gardées dans ce navigateur
     puis exportées en config/verified.json (publiées par le robot à la collecte suivante). */
  const LOCAL_V = store.get('vs-verified-local', {});
  /* v0.92 : un administrateur connecté enregistre ses décisions en ligne (table analyst_verdicts) : le robot les applique
     et les publie à la collecte suivante, sans export ni publier.bat. Sinon, ou en cas d'échec : ce navigateur + export. */
  const REMOTE_V = store.get('vs-verified-remote', {});
  const canSaveOnline = () => !!(window.AngorAccount && window.AngorAccount.session && ACC.profile && ACC.profile.role === 'admin' && ACC.profile.status === 'approved');
  async function saveOnline(id, v) {
    const A = window.AngorAccount;
    if (!v) { await A.rest(`analyst_verdicts?event_id=eq.${encodeURIComponent(id)}`, { method: 'DELETE' }); return; }
    await A.rest('analyst_verdicts?on_conflict=event_id', { method: 'POST', headers: { Prefer: 'resolution=merge-duplicates,return=minimal' },
      body: { event_id: id, status: v.status, severity: v.severity || null, category: v.category || null, note: v.note || null, decided_at: new Date().toISOString() } });
  }
  const decisionOf = id => LOCAL_V[id] || REMOTE_V[id] || ((D && D.verified) || {})[id] || null;
  /** File de validation (v0.92, plan P0 n° 17) : fiches graves récentes sans décision, pré-triées. */
  const AQ_TARGET_H = { 4: 2, 3: 6 };
  function queueItems() {
    const since = Date.now() - 72 * 3600e3;
    return EVENTS.filter(e => (e.severity >= 3 || (e.relu_ia && e.relu_ia.doute)) && e._t >= since && !e.hist && !decisionOf(e.id) && !(e.verified && e.verified.status)).map(e => {
      const letter = (e.admiralty || 'F')[0], indep = (e.corroboration || {}).independent || 0;
      const corro = (e.tags || []).includes('multi-source') || indep >= 2;
      const sugg = e.relu_ia && e.relu_ia.doute ? 'doubt' : corro || 'AB'.includes(letter) ? 'ok' : isAuto(e) && 'DEF'.includes(letter) && e.confidence !== 'high' ? 'doubt' : 'check';
      const ageH = (Date.now() - Date.parse(e.first_seen || e.date)) / 3600e3;
      return { e, corro, sugg, ageH, late: ageH > (AQ_TARGET_H[e.severity] || 6) };
    }).sort((a, b) => a.corro - b.corro || b.e.severity - a.e.severity || b.ageH - a.ageH);
  }
  function decidedToday() {
    const d = new Date().toISOString().slice(0, 10);
    return [...Object.values(LOCAL_V), ...Object.values(REMOTE_V)].filter(v => v && v.date === d).length;
  }
  function openQueue() {
    const items = queueItems(), late = items.filter(x => x.late).length;
    openDrawer(`<div class="d-head"><h2 class="d-title">${icon('clipboard-check', 20)} ${esc(t('aq_title'))}</h2>
        <div class="hint">${esc(t('aq_stats', items.length, late, decidedToday()))}</div><p class="hint">${esc(t('aq_hint'))}</p></div>
      <div class="d-sec">${items.length ? `<ul class="aq-list">${items.slice(0, 80).map(({ e, sugg, ageH, late }) => `<li class="aq-item${late ? ' late' : ''}">
        <button class="aq-t" data-event="${esc(e.id)}"><span class="dot" style="background:${sevColor(e.severity)}"></span>${ttl(e)}</button>
        <div class="aq-m">${esc([sourceLabel(e), e.admiralty, loc(e.place) || countryName(e.country), ago(e.first_seen || e.date)].filter(Boolean).join(' · '))}${late ? ` · <strong class="aq-late">${esc(t('aq_late'))}</strong>` : ''}</div>
        <div class="aq-s ${sugg}">${esc(t('aq_sugg')[sugg])}${e.relu_ia && e.relu_ia.motif ? ` · ${esc(t('aq_ia'))} <span class="aq-ia" translate="no">${esc(loc(e.relu_ia.motif))}</span>` : ''}</div>
        <div class="aq-b"><button class="btn small primary" data-aq="verified" data-id="${esc(e.id)}">${icon('check', 13)}${esc(t('an_valid'))}</button>
          <button class="btn small danger" data-aq="false" data-id="${esc(e.id)}">${icon('circle-x', 13)}${esc(t('an_false'))}</button>
          <button class="btn small ghost" data-event="${esc(e.id)}">${icon('pencil', 13)}${esc(t('an_fix'))}</button></div></li>`).join('')}</ul>`
        : `<p class="empty">${esc(t('aq_empty'))}</p>`}</div>`, 'queue');
  }
  function applyDecision(e, v) {
    if (!e._orig) e._orig = { severity: e.severity, category: e.category, title: e.title, verified: e.verified, admiralty: e.admiralty, confidence: e.confidence };
    const o = e._orig;
    Object.assign(e, { severity: o.severity, category: o.category, title: o.title, verified: o.verified, admiralty: o.admiralty, confidence: o.confidence });
    e._false = false;
    if (!v) return;
    if (v.status === 'false') { e._false = true; e.verified = null; if (e.admiralty) e.admiralty = e.admiralty[0] + '5'; return; }
    if (v.severity) e.severity = +v.severity;
    if (v.category && TAX.categories[v.category]) e.category = v.category;
    e.verified = { status: v.status, note: v.note || '', date: v.date || '' };
    e.confidence = 'high';
    if (e.admiralty) e.admiralty = e.admiralty[0] + '1';
  }
  function applyLocalDecisions() {
    // décisions en ligne déjà publiées par le robot : plus besoin de les rejouer ici
    Object.keys(REMOTE_V).forEach(id => { if (((D && D.verified) || {})[id] || Date.now() - Date.parse(REMOTE_V[id].date || 0) > 3 * 864e5) delete REMOTE_V[id]; });
    store.set('vs-verified-remote', REMOTE_V);
    EVENTS.forEach(e => { const v = LOCAL_V[e.id] || REMOTE_V[e.id]; if (v || e._orig) applyDecision(e, v); });
  }
  function analystPanel(e) {
    const v = decisionOf(e.id);
    const sevOpts = [1, 2, 3, 4].map(s => `<option value="${s}"${s === e.severity ? ' selected' : ''}>${esc(sevLabel(s))}</option>`).join('');
    const catOpts = Object.keys(TAX.categories).map(k => `<option value="${k}"${k === e.category ? ' selected' : ''}>${esc(catLabel(k))}</option>`).join('');
    return `<div class="d-sec analyst-panel"><h3>${icon('clipboard-check', 14)} ${t('an_mode')}${v ? ` · <span class="an-st an-${v.status}">${esc(t('an_status')[v.status])}</span>` : ''}</h3>
      ${LOCAL_V[e.id] ? `<div class="hint">${t('an_local')}</div>` : ''}
      <div class="an-grid"><label>${t('an_sev')}<select class="field" id="an-sev">${sevOpts}</select></label><label>${t('an_cat')}<select class="field" id="an-cat">${catOpts}</select></label></div>
      <input class="field" id="an-note" maxlength="300" placeholder="${esc(t('an_note'))}" value="${esc((v && v.note) || '')}">
      <div class="site-actions"><button class="btn primary small" data-an="verified" data-id="${esc(e.id)}">${icon('check', 13)}${t('an_valid')}</button>
        <button class="btn small" data-an="corrected" data-id="${esc(e.id)}">${icon('pencil', 13)}${t('an_fix')}</button>
        <button class="btn small danger" data-an="false" data-id="${esc(e.id)}">${icon('circle-x', 13)}${t('an_false')}</button>
        ${LOCAL_V[e.id] ? `<button class="btn small ghost" data-an="reset" data-id="${esc(e.id)}">${t('an_reset')}</button>` : ''}</div></div>`;
  }
  async function analystAction(kind, id, fromQueue) {
    const e = EVENTS.find(x => x.id === id); if (!e) return;
    let v = null;
    if (kind !== 'reset') {
      v = { status: kind, note: (!fromQueue && $('#an-note') || {}).value || '', date: new Date().toISOString().slice(0, 10) };
      if (kind === 'corrected') { v.severity = +$('#an-sev').value; v.category = $('#an-cat').value; }
    }
    let online = false;
    if (canSaveOnline()) {
      try { await saveOnline(id, v); online = true; } catch (err) { toast(t('aq_remote_fail'), 6000); }
    }
    if (online) { if (v) REMOTE_V[id] = v; else delete REMOTE_V[id]; delete LOCAL_V[id]; store.set('vs-verified-remote', REMOTE_V); if (v) toast(t('aq_remote'), 4000); }
    else if (v) LOCAL_V[id] = v; else delete LOCAL_V[id];
    store.set('vs-verified-local', LOCAL_V);
    applyDecision(e, v);
    renderAll(); renderAnalystBar();
    if (fromQueue) openQueue(); else openEvent(id, false);
  }
  function renderAnalystBar() {
    let bar = $('#analyst-bar');
    if (!state.analyst) { if (bar) bar.remove(); return; }
    if (!bar) { bar = document.createElement('div'); bar.id = 'analyst-bar'; bar.className = 'analyst-bar'; $('.map-wrap').appendChild(bar);
      bar.addEventListener('click', ev => {
        if (ev.target.closest('#an-export')) exportVerified();
        if (ev.target.closest('#an-queue')) openQueue();
        if (ev.target.closest('#an-exit')) { state.analyst = false; store.set('vs-analyst', false); renderAnalystBar(); renderAll(); reopenDrawer(); }
      }); }
    const n = Object.keys(LOCAL_V).length;
    bar.title = t('an_hint');
    bar.innerHTML = `${icon('clipboard-check', 15)}<strong>${t('an_mode')}</strong>
      <button class="btn small" id="an-queue">${esc(t('aq_btn', queueItems().length))}</button>
      <button class="btn small primary" id="an-export">${icon(window.showSaveFilePicker ? 'save' : 'download', 13)}${esc(window.showSaveFilePicker ? t('an_save', n) : t('an_export', n))}</button><button class="btn small ghost" id="an-exit">${esc(t('an_exit'))}</button>`;
  }
  function idb() {
    return new Promise((res, rej) => { const r = indexedDB.open('angor', 1); r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
  }
  async function idbGet(k) { const db = await idb(); return new Promise(res => { const q = db.transaction('kv').objectStore('kv').get(k); q.onsuccess = () => res(q.result); q.onerror = () => res(null); }); }
  async function idbSet(k, v) { const db = await idb(); return new Promise(res => { const tx = db.transaction('kv', 'readwrite'); tx.objectStore('kv').put(v, k); tx.oncomplete = () => res(); tx.onerror = () => res(); }); }
  async function exportVerified() {
    const events = Object.assign({}, (D && D.verified) || {}, LOCAL_V);
    const out = { _comment: 'Décisions de l’analyste Angor (mode analyste de la carte). status : verified | corrected | false.', events };
    const text = JSON.stringify(out, null, 2);
    // Chrome / Edge : écrit directement dans config/verified.json (fichier choisi la première fois)
    if (window.showSaveFilePicker) {
      try {
        let h = await idbGet('verified-handle').catch(() => null);
        if (h && (await h.queryPermission({ mode: 'readwrite' })) !== 'granted' && (await h.requestPermission({ mode: 'readwrite' })) !== 'granted') h = null;
        if (!h) { h = await window.showSaveFilePicker({ suggestedName: 'verified.json', types: [{ description: 'JSON', accept: { 'application/json': ['.json'] } }] }); await idbSet('verified-handle', h); }
        const w = await h.createWritable(); await w.write(text); await w.close();
        toast(t('an_saved'), 8000); return;
      } catch (e) { if (e && e.name === 'AbortError') return; /* sinon : téléchargement classique */ }
    }
    const blob = new Blob([text], { type: 'application/json' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'verified.json';
    document.body.appendChild(a); a.click(); a.remove(); toast(t('an_done'), 8000);
  }


  /* ------------------------------------------------------------------ go / no-go guidé */
  const GNG = window.AngorGNG || null;
  /** Boutons d'action ajoutés sous une réponse du Travel buddy : surveiller le trajet, go/no-go guidé. */
  function buddyExtras(det, intents) {
    const btns = [];
    const cs = det.cities || [];
    if (intents.includes('route') && cs.length >= 2 && cs[0].iso === cs[1].iso) {
      const data = esc(JSON.stringify({ name: cs[0].name + ' – ' + cs[1].name, points: [[cs[0].lat, cs[0].lon], [cs[1].lat, cs[1].lon]] }));
      btns.push(`<button class="btn small" data-buddy-corridor="${data}">⟿ ${esc(t('cor_watch'))}</button>`);
    }
    if (GNG && det.isos.length) btns.push(`<button class="btn small" data-gng-start="${det.isos[0]}"${cs[0] ? ` data-gng-city="${esc(cs[0].name)}"` : ''}>${icon('clipboard-check', 13)}${esc(t('gng_open'))}</button>`);
    return btns.length ? `<div class="site-actions buddy-actions">${btns.join('')}</div>` : '';
  }
  function gngForm(iso, city) {
    const lang = state.lang, d0 = new Date(Date.now() + 7 * 864e5).toISOString().slice(0, 10), d1 = new Date(Date.now() + 11 * 864e5).toISOString().slice(0, 10);
    const opts = Object.values(countryProps).sort((a, b) => a['name_' + lang].localeCompare(b['name_' + lang]))
      .map(p => `<option value="${p.iso2}"${p.iso2 === iso ? ' selected' : ''}>${esc(p['name_' + lang])}</option>`).join('');
    const saved = store.get('vs-gng', {});
    $('#gng-panel').innerHTML = `<div class="buddy-head"><h3>${esc(t('gng_title'))}</h3></div><p class="hint">${esc(t('gng_intro'))}</p>
      <form id="gng-form" class="gng-form">
        <label>${esc(t('gng_country'))}<select class="field" name="iso">${opts}</select></label>
        <label>${esc(t('gng_city'))}<input class="field" name="city" value="${esc(city || '')}" list="gng-cities"></label>
        <label>${esc(t('gng_from'))}<input class="field" type="date" name="from" value="${d0}"></label>
        <label>${esc(t('gng_to'))}<input class="field" type="date" name="to" value="${d1}"></label>
        ${GNG.QUESTIONS.map(q => `<label class="wide">${esc(lang === 'fr' ? q.fr : q.en)}<select class="field" name="${q.id}">${q.opts.map(o => `<option value="${o[0]}"${(saved[q.id] || GNG.DEFAULTS[q.id]) === o[0] ? ' selected' : ''}>${esc(lang === 'fr' ? o[1] : o[2])}</option>`).join('')}</select></label>`).join('')}
        <div class="site-actions wide"><button class="btn primary" type="submit">${esc(t('gng_eval'))}</button><button class="btn" type="button" id="gng-cancel">${esc(t('gng_cancel'))}</button></div>
      </form><datalist id="gng-cities"></datalist>`;
    $('#gng-cities').innerHTML = HUB.CITY_INDEX.filter(c => c.iso === iso).slice(0, 50).map(c => `<option value="${esc(c.name)}">`).join('');
  }
  async function openGng(iso, city) {
    if (!GNG) return;
    await HUB.ensureBuddyData();
    await new Promise(r => ensureCalendar(r));
    iso = iso || (state.drawer && state.drawer.kind === 'country' ? state.drawer.id : '') || HUB.buddy.lastIso || 'FR';
    gngForm(iso, city);
    $('#gng-panel').hidden = false; $('#buddy-log').hidden = true; $('#buddy-suggest').hidden = true; $('#buddy-form').hidden = true;
    $('#gng-panel').scrollIntoView({ block: 'start' });
  }
  function closeGng() { $('#gng-panel').hidden = true; $('#buddy-log').hidden = false; $('#buddy-suggest').hidden = false; $('#buddy-form').hidden = false; }
  function gngResultHtml(f, th, res) {
    const lang = state.lang, fr = lang === 'fr';
    const q = new URLSearchParams({ c: f.iso, from: f.from, to: f.to, p: res.answers.profile, g: GNG.encode(res.answers) });
    if (f.city) q.set('city', f.city);
    return `<h4>${flagImg(f.iso)}${esc(countryName(f.iso))}${f.city ? ' · ' + esc(f.city) : ''} — ${esc(t('gng_title'))}</h4>
      <div class="gng-res"><div class="gng-dec" style="border-color:${res.color}"><span class="dl" style="background:${res.color}"></span><strong>${esc(res.label)}</strong></div>
        <div class="gng-grid">${GNG.matrix(res.T, res.V, lang, 170)}<div class="gng-nums"><div><span>${esc(t('gng_threat'))}</span><strong>${res.T}/5</strong></div>
          <div><span>${esc(t('gng_vuln'))}</span><strong>${res.V}/5</strong></div><div><span>${esc(t('gng_resid'))}</span><strong>${res.R}/25</strong></div></div></div></div>
      ${res.note ? `<p><strong>${esc(res.note)}</strong></p>` : ''}
      <p><strong>${esc(t('gng_factors'))}</strong></p>${HUB.li(th.factors.map(esc))}
      <p><strong>${esc(t('gng_conditions'))}</strong></p>${res.conditions.length ? HUB.li(res.conditions.map(esc)) : `<p>${esc(t('gng_noconds'))}</p>`}
      <div class="site-actions buddy-actions"><a class="btn small primary" href="brief.html?${q.toString()}" target="_blank" rel="noopener">${icon('file-text', 13)}${esc(t('gng_brief'))}</a>
        ${AI_URL ? `<button class="btn small" data-gng-ai="${esc(JSON.stringify({ iso: f.iso, city: f.city, from: f.from, to: f.to, T: res.T, V: res.V, R: res.R, label: res.label, cond: res.conditions, factors: th.factors }))}">${esc(t('gng_ai'))}</button>` : ''}</div>
      <p class="muted">${esc(t('gng_disclaimer'))}</p>`;
  }
  function evalGng(form) {
    const fd = Object.fromEntries(new FormData(form).entries());
    const f = { iso: fd.iso, city: (fd.city || '').trim(), from: fd.from, to: fd.to };
    const answers = {}; GNG.QUESTIONS.forEach(q => { answers[q.id] = fd[q.id]; });
    store.set('vs-gng', answers);
    const cp = f.city ? cityPoint(f.city) : null;
    const th = GNG.threat({ iso: f.iso, point: cp && cp[3] === f.iso ? { lat: cp[0], lon: cp[1] } : null, from: f.from, to: f.to, lang: state.lang });
    const res = GNG.evaluate(answers, th, state.lang);
    HUB.buddy.log.push({ role: 'user', text: `${t('gng_title')} : ${countryName(f.iso)}${f.city ? ' (' + f.city + ')' : ''}, ${f.from} → ${f.to}` });
    HUB.buddy.log.push({ role: 'assistant', html: gngResultHtml(f, th, res), text: `${res.label} (M${res.T} × V${res.V})`, mode: 'local' });
    closeGng(); HUB.renderBuddy();
  }
  async function gngAi(data) {
    HUB.buddy.busy = true; HUB.renderBuddy();
    const c = HUB.collect(data.iso, { cities: [], isos: [data.iso] }, ['security', 'route']);
    const cal = ((window.VS_CALENDAR || {}).events || []).filter(e => e.iso === data.iso && e.d >= data.from && e.d <= data.to).map(e => `AGENDA: ${e.d} ${e.t_fr}`).join('\n');
    const q = `Évaluation go/no-go : ${countryName(data.iso)}${data.city ? ' (' + data.city + ')' : ''}, du ${data.from} au ${data.to}. Menace ${data.T}/5, vulnérabilité ${data.V}/5, risque résiduel ${data.R}/25. Décision calculée : ${data.label}. Facteurs : ${data.factors.join(' ; ')}. Conditions : ${data.cond.join(' ; ') || 'aucune'}.`;
    try {
      const answer = await aiCall('gonogo', q, HUB.contextText(c) + (cal ? '\n' + cal : ''));
      HUB.buddy.log.push({ role: 'assistant', html: HUB.mdToHtml(answer), text: answer, mode: 'ai' });
    } catch (e) { HUB.buddy.log.push({ role: 'assistant', html: `<p class="muted">${esc(t('buddy_ai_down'))}</p>`, mode: 'local' }); }
    HUB.buddy.busy = false; HUB.renderBuddy();
  }
  function bindGng() {
    $('#gng-open').innerHTML = icon('clipboard-check', 13) + esc(t('gng_open'));
    $('#gng-open').hidden = !GNG;
    $('#gng-open').addEventListener('click', () => openGng());
    $('#gng-panel').addEventListener('submit', ev => { ev.preventDefault(); evalGng(ev.target); });
    $('#gng-panel').addEventListener('click', ev => { if (ev.target.closest('#gng-cancel')) closeGng(); });
    $('#gng-panel').addEventListener('change', ev => { if (ev.target.name === 'iso') $('#gng-cities').innerHTML = HUB.CITY_INDEX.filter(c => c.iso === ev.target.value).slice(0, 50).map(c => `<option value="${esc(c.name)}">`).join(''); });
  }

  return { LOCAL_V, admBadge, admText, analystAction, analystPanel, applyLocalDecisions, bindGng, bindShare, buddyExtras, copyText, countryFacts, gngAi, hotChip,
    hotSection, openGng, openQueue, regionName, renderAnalystBar, riskTrendChip, toggleWatch, trendOf, trendSection, verBadge, viewUrl, weekAi, weekData,
    weekList, weekSection, wkDay };
};
