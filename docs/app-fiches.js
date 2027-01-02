/* Angor Intelligence – carte : fiches pays et incidents, analyses, export de la liste (v0.229, sorti de app.js).
   Appelé une fois par app.js, qui lui donne « HUB » : ses fonctions et son état. Les noms repris ci-dessous ne changent jamais ;
   ceux écrits « HUB.nom » peuvent changer (état) ou sont définis plus loin dans app.js. */
window.AngorAppFiches = function (HUB) {
  'use strict';
  const { $, $$, COUNTRIES, CRISES, CRISIS_OF, D, EVENTS, GROUP_COLORS, HIDX, HIST_UNTIL, MIN_COLORS, RISK, STATUS, TAX, TR, ago, analyticsPool, cat, catLabel,
    citiesSection, cluster, countryName, countryProps, coverageMap, crLastUpd, crUpd, crisisTitle, cssVar, dayShort, describe, ensureCalendar,
    ensureDetail, ensureHistory, ensureOlder, ensureProviders, ensureReports, esc, evT, expandable, flagImg, fmtDate, fmtDay, fmtUTC, googleTr, histYears,
    hostOf, icon, inWindow, isAuto, lateRep, loc, map, markerIcon, markers, minLabel, minLevel, olderPending, openCrisis, periodLabel, providersSection,
    reportsSection, riskColor, riskLabel, sevColor, sevLabel, sorted, sourceLabel, srcLangOf, state, summaryOf, t, toast, trHtml, trSupported,
    transportSection, trendChip, ttl, upcomingSection, visible, when, windowBounds } = HUB;

  /* ------------------------------------------------------------------ fiches */
  function openDrawer(html, kind, id) { state.drawer = { kind, id }; $('#app').classList.add('drawer-open'); $('#drawer-body').innerHTML = html; $('#drawer').hidden = false; $('#drawer').scrollTop = 0; }
  function closeDrawer() {
    showReach(null);
    $('#drawer').hidden = true; state.drawer = null; $('#app').classList.remove('drawer-open');
    if (state.selected && markers[state.selected]) {
      const e = EVENTS.find(x => x.id === state.selected);
      if (e) markers[state.selected].setIcon(markerIcon(e, false));
    }
    state.selected = null;
    $$('.alert.active').forEach(el => el.classList.remove('active'));
  }

  /* Contexte du lieu (v0.48) : antécédents à moins de 25 km dans les 30 jours précédents, calculés par le robot
     (veille/place_context.py) ; rien pour un incident placé au centre d'une région ou d'un pays. */
  function placeContext(e) {
    if (!['exact', 'city'].includes(e.precision || 'city')) return '';
    const x = e.ctx;
    if (!x || !x.n) return `<div class="d-sec place-ctx"><h3>${esc(t('pc_title'))}</h3><p class="hint">${esc(t('pc_none'))}</p></div>`;
    const cats = Object.entries(x.c || {}).slice(0, 4).map(([c, n]) => `<span class="chip">${icon(cat(c).icon, 12)}${esc(catLabel(c))} · ${n}</span>`).join('');
    const prev = (x.ids || []).map(id => EVENTS.find(o => o.id === id)).filter(Boolean);
    const rows = prev.map(o => `<li data-event="${esc(o.id)}"><span class="dot" style="background:${sevColor(o.severity)}"></span>`
      + `<span class="t">${esc(evT(o))}</span><span class="w">${esc(fmtDay(o.date.slice(0, 10)))}</span></li>`).join('');
    const more = prev.length < (x.ids || []).length && olderPending()
      ? `<button class="btn small ghost" data-ctxload="${esc(e.id)}">${icon('clock', 13)}${esc(t('pc_load'))}</button>` : '';
    return `<div class="d-sec place-ctx"><h3>${esc(t('pc_title'))}</h3><p>${esc(t('pc_count', x.n))}</p>
      <div class="pc-cats">${cats}</div>${rows ? `<ul class="mini-list">${rows}</ul>` : ''}${more}</div>`;
  }
  /* v0.201 : zone d'action de l'incident ouvert, dessinée au-dessus de la teinte des pays, sous les repères ; une grande zone (plus de 60 km) cadre la vue */
  let reachLayer = null;
  function showReach(e, fly) {
    if (reachLayer) { reachLayer.remove(); reachLayer = null; }
    if (!e || !e.reach) return;
    reachLayer = AngorReach.draw(L, e, sevColor(e.severity)).addTo(map);
    if (fly && e.reach.km > 60) map.flyToBounds(reachLayer.getBounds(), { paddingTopLeft: [50, 50], paddingBottomRight: [window.innerWidth > 860 ? 420 : 30, window.innerWidth > 860 ? 50 : Math.round(window.innerHeight * 0.45)], maxZoom: 8, duration: 0.8 });
  }
  function openEvent(id, fly = true) {
    const e = EVENTS.find(x => x.id === id);
    if (!e) { if (olderPending()) ensureOlder(() => { if (EVENTS.some(x => x.id === id)) openEvent(id, fly); }); return; }
    closeAnalytics();
    if (state.selected && markers[state.selected]) {
      const prev = EVENTS.find(x => x.id === state.selected);
      if (prev) markers[state.selected].setIcon(markerIcon(prev, false));
    }
    state.selected = id;
    $$('.alert').forEach(el => el.classList.toggle('active', el.dataset.id === id));
    const m = markers[id];
    if (fly && !(e.reach && e.reach.km > 60)) map.flyTo([e.lat, e.lon], Math.max(map.getZoom(), e.precision === 'country' ? 5 : 7), { duration: 0.8 });
    if (m) {
      const show = () => { if (markers[id]) markers[id].setIcon(markerIcon(e, true)); };
      if (fly) cluster.zoomToShowLayer(m, show); else show();
    }
    showReach(e, fly);
    const r = RISK[e.country];
    const sum = summaryOf(e);
    const srcs = (e.sources || []).map(s => {
      const outlet = s.name === 'Press (via GDELT)' ? hostOf(s.url) : s.name;
      return `<li><strong>${esc(outlet)}</strong>${s.title ? ` — ${trHtml(s.title, '')}` : ''}<br><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(shortUrl(s.url))} ${icon('external-link', 11)}</a></li>`;
    }).join('');
    const near = e._near.length ? `<div class="d-sec"><h3>${t('near_sites')}</h3><ul class="mini-list">${e._near.map(n => `<li><span class="dot" style="background:var(--accent)"></span><span class="t">${esc(n.site.name)}</span><span class="w">${Math.round(n.d)} ${t('km')}${n.reach ? ' · ' + esc(t('in_reach')) : ''}</span></li>`).join('')}</ul></div>` : '';
    openDrawer(`
      <div class="d-head">
        <div class="d-kicker"><span class="pill" style="background:${sevColor(e.severity)}">${esc(sevLabel(e.severity))}</span>
          <span style="display:inline-flex;gap:5px;align-items:center">${icon(cat(e.category).icon, 14)}${esc(catLabel(e.category))}</span></div>
        <h2 class="d-title">${ttl(e)}</h2>
        ${e.std ? `<p class="d-src-title">${esc(t('src_title'))} <q translate="no">${esc((state.lang === 'fr' ? e.src_fr : e.src_en) || loc(e.title))}</q></p>` : ''}
        ${e.said === 'rapporte' ? `<div class="notice">${icon('triangle-alert', 14)} ${esc(t('said_note'))}</div>` : ''}
        ${(state.analyst || (HUB.ACC.profile && HUB.ACC.profile.role === 'admin')) && !(e.verified && e.verified.status) ? `<div class="an-quick">
          <button class="btn small primary" data-an="verified" data-id="${esc(e.id)}">${icon('check', 13)}${esc(t('an_quick_ok'))}</button>
          <button class="btn small danger" data-an="false" data-id="${esc(e.id)}">${icon('circle-x', 13)}${esc(t('an_quick_false'))}</button></div>` : ''}
        ${(src => TR.enabled && !trSupported() && !(state.lang === 'fr' ? e.title_fr : e.title_en) && (src ? src !== state.lang : (e.tags || []).includes('press'))
          ? `<a class="tr-link" href="${esc(googleTr(e.title))}" target="_blank" rel="noopener">${icon('languages', 13)} ${esc(t('tr_google'))} ↗</a>` : '')(srcLangOf(e))}
        <div class="d-sum">${sum.fact ? `<p class="d-fact">${esc(sum.fact)}</p>` : ''}<p class="d-desc" id="d-desc"${sum.text ? '' : ' hidden'}>${sum.kind === 'source' ? trHtml(sum.text, srcLangOf(e)) : esc(sum.text)}</p><button type="button" class="d-expand" id="d-expand" aria-expanded="false" aria-controls="d-desc" hidden>${esc(t('sum_more'))}</button><span class="d-sum-kind">${esc(t('sum_' + sum.kind))}</span></div>
        ${AngorFacts.html(e, { ago: ago(e.date), when: lateRep(e) ? dayShort(e.date) : fmtDate(e.date), place: (e.place || countryName(e.country) || t('at_sea')).split(' (')[0].slice(0, 70), prec: t('prec')[e.precision] || e.precision,
          adm: e.admiralty, admText: e.admiralty ? HUB.admText(e.admiralty) : '', indep: (e.corroboration || {}).independent || 0 }, state.lang === 'en')}
        <div class="d-source">${icon('newspaper', 14)}<span><strong>${t('source_lbl')} :</strong> ${esc(sourceLabel(e))}</span></div>
        ${isAuto(e) ? `<div class="notice">${t('auto_notice')}</div>` : ''}
        ${(e.tags || []).includes('multi-source') ? `<div class="notice" style="border-style:solid">✓ ${t('multi_source')}</div>` : ''}
        ${e.disputed ? `<div class="notice disputed-notice">${icon('triangle-alert', 14)} <strong>${esc(t('cr_disputed'))}</strong> : <a href="${esc(e.disputed.url || '#')}" target="_blank" rel="noopener">${esc(e.disputed.title || '')}</a>${e.disputed.source ? ` <span class="muted">(${esc(e.disputed.source)})</span>` : ''}</div>` : ''}
        ${e.unconfirmed ? `<div class="notice disputed-notice">${icon('triangle-alert', 14)} ${esc(t('cr_unconf'))}</div>` : ''}
        ${e.verified && e.verified.status !== 'false' ? `<div class="notice verified-notice">${icon('badge-check', 15)} ${esc(t('verified_notice', e.verified.date ? fmtDay(e.verified.date) : ''))}${e.verified.status === 'corrected' ? ' ' + esc(t('corrected_notice')) : ''}${e.verified.note ? `<br><span class="muted">${esc(e.verified.note)}</span>` : ''}</div>` : ''}
      </div>
      ${CRISIS_OF[e.id] ? `<div class="d-sec"><a href="#" class="crisis-link" data-crisis="${CRISIS_OF[e.id].id}">${icon('activity', 14)} ${esc(t('chrono_part'))} : <strong>${esc(crisisTitle(CRISIS_OF[e.id]))}</strong> (${esc(t('chrono_inc', CRISIS_OF[e.id].n))} · ${esc(t('cr_st')[CRISIS_OF[e.id].status] || '')}) →</a>${crLastUpd(CRISIS_OF[e.id]) ? `<div class="hint">${esc(t('cr_upd_last', ago(crLastUpd(CRISIS_OF[e.id]).at)))} : ${esc(crUpd(crLastUpd(CRISIS_OF[e.id])))}</div>` : ''}</div>` : ''}
      ${HUB.ACC.profile && HUB.ACC.profile.role === 'admin' && HUB.ACC.profile.status === 'approved' ? `<div class="d-sec"><a class="btn" href="admin.html?tab=checks&check_title=${encodeURIComponent(e.title.slice(0, 110))}&lat=${e.lat}&lon=${e.lon}&place=${encodeURIComponent((e.place || '').split(',')[0])}&iso=${e.country || ''}&event=${encodeURIComponent(e.id)}">${icon('shield', 15)}${esc(t('sc_launch'))}</a></div>` : ''}
      ${state.analyst ? HUB.analystPanel(e) : ''}
      <div class="d-sec"><dl class="kv">
        <dt>${t('country')}</dt><dd>${e.country ? `<a href="#" data-country="${e.country}">${esc(countryName(e.country))}</a>${r ? ` <span class="pill" style="background:${riskColor(r.level)}">${r.level} · ${esc(riskLabel(r.level))}</span>` : ''}` : esc(t('at_sea'))}</dd>
        ${e.reach ? `<dt>${t('reach_l')}</dt><dd>${esc(AngorReach.text(e, state.lang === 'en'))} <a href="methode-rayon.html?lang=${state.lang}" target="_blank" rel="noopener" title="${esc(t('reach_l'))}">?</a></dd>` : ''}
        ${e.reach_check ? `<dt>${t('reach_c')}</dt><dd>${esc(AngorReach.check(e, state.lang === 'en'))}</dd>` : ''}
        ${corroLine(e)}</dl>
      <details class="d-more"${state.moreOpen ? ' open' : ''}><summary>${esc(t('d_more'))}</summary><dl class="kv">
        <dt>${t('date')}</dt><dd>${lateRep(e) ? esc(dayShort(e.date)) : `${esc(fmtDate(e.date))} <span style="color:var(--muted)">(${esc(ago(e.date))})</span><br><span class="mono">${esc(fmtUTC(e.date))}</span>`}</dd>
        ${lateRep(e) ? `<dt>${t('reported_l')}</dt><dd>${esc(fmtDate(e.reported))} <span style="color:var(--muted)">(${esc(ago(e.reported))})</span></dd>` : ''}
        ${e.dating && (e.dating.basis !== 'article' || e.dating.check || e.dating.late) ? `<dt>${t('dating')}</dt><dd>${esc((t('dating_b') || {})[e.dating.basis] || e.dating.basis)}${e.dating.evidence ? ` <span class="mono">« ${esc(e.dating.evidence)} »</span>` : ''}${e.dating.check ? `<br><span class="muted">${icon('triangle-alert', 12)} ${esc(t('dating_check'))}</span>` : ''}${e.dating.late ? `<br><span class="muted">${esc(t('dating_late'))}</span>` : ''}</dd>` : ''}
        ${e.start && e.start.slice(0, 10) !== e.date.slice(0, 10) ? `<dt>${t('start')}</dt><dd>${esc(lateRep(e) ? dayShort(e.start) : fmtDate(e.start))}</dd>` : ''}
        <dt>${t('place')}</dt><dd>${esc(e.place || '—')}</dd>
        <dt>${t('precision')}</dt><dd>${esc(t('prec')[e.precision] || e.precision)}</dd>
        <dt>${t('coords')}</dt><dd class="mono">${e.lat.toFixed(3)}, ${e.lon.toFixed(3)}</dd>
        <dt>${t('confidence')}</dt><dd>${esc(t('conf')[e.confidence] || e.confidence)}</dd>
        ${e.admiralty ? `<dt>${t('adm')}</dt><dd>${HUB.admBadge(e, true)} ${esc(HUB.admText(e.admiralty))}<br><span class="muted small">${esc(t('adm_note'))}</span></dd>` : ''}
      </dl></details></div>
      ${near}
      ${placeContext(e)}
      <div class="d-sec"><h3>${t('sources')} (${(e.sources || []).length})</h3><ul class="src-list">${srcs}</ul>
        <div class="site-actions"><button class="btn" data-zoom="${esc(e.id)}">${icon('locate-fixed')}${t('zoom')}</button>
        ${e.country ? `<a class="btn" href="report.html#${e.country}" target="_blank" rel="noopener">${icon('file-text')}${t('country_report')}</a>` : ''}
        ${e.severity >= 3 ? `<button class="btn primary" data-wtd="${esc(e.id)}">${icon('message-circle')}${esc(t('wtd_btn'))}</button>` : ''}</div></div>`, 'event', id);
    expandable($('#d-desc'), $('#d-expand'));
  }

  document.addEventListener('click', ev => { const m = $('#exp-menu'); if (m && m.open && (!m.contains(ev.target) || ev.target.closest('.exp-pop button'))) m.open = false; });   // menu Exporter
  document.addEventListener('toggle', ev => { const c = ev.target.classList; if (c && c.contains('pv-more')) state.pvOpen = ev.target.open; else if (c && c.contains('d-more')) state.moreOpen = ev.target.open; }, true);   // garde le choix d'une fiche à l'autre
  function reopenDrawer() {
    const d = state.drawer; if (!d || $('#drawer').hidden) return;
    if (d.kind === 'event') openEvent(d.id, false);
    else if (d.kind === 'country') openCountry(d.id, false);
    else if (d.kind === 'health') openHealth();
    else if (d.kind === 'queue') HUB.openQueue();
    else if (d.kind === 'ew' && window.AngorEW) window.AngorEW.reopen(d.id);
    else if (d.kind === 'fs' && window.AngorFS) window.AngorFS.reopen(d.id);
    else if (d.kind === 'crisis') openCrisis(d.id, false);
  }
  function shortUrl(u) { try { const x = new URL(u); return x.hostname.replace(/^www\./, '') + (x.pathname.length > 1 ? x.pathname.slice(0, 32) + (x.pathname.length > 32 ? '…' : '') : ''); } catch (e) { return u; } }

  /** v0.231 : alerte officielle en cours ou levée, annonces du pays. */
  function alertSection(iso) {
    const A = window.AngorAvis, a = A && A.alert(D, iso, state.lang); if (!a || !a.log.length) return '';
    return `<div class="d-sec"><h3>${icon('siren', 14)} ${esc(t('al_title'))}</h3>${a.text ? `<div class="notice al-${a.state}">${esc(a.text)}</div>` : ''}
      <ul class="mini-list">${a.log.slice(0, 6).map(x => `<li><span class="t"><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(state.lang === 'en' && x.title_en || x.title)}</a></span><span class="w">${esc(A.when(x, state.lang))}</span></li>`).join('')}</ul>
      <div class="hint">${esc(a.source || '')}. ${esc(t('al_hint'))}</div></div>`;
  }
  /** v0.231 : désaccord entre gouvernements et changements de niveau de 30 jours. */
  function avisHistory(iso) {
    const A = window.AngorAvis; if (!A) return '';
    const rows = A.changes(D, 720, [iso]), g = A.gap(D, iso, state.lang);
    return (g ? `<div class="notice">${esc(g)}</div>` : '') + (rows.length ? `<h4 class="aj-h">${esc(t('aj_hist'))}</h4>${A.list(rows, { lang: state.lang, name: i => countryName(i) || i }, 6)}` : '')
      + `<a class="btn small" href="comparer.html?pays=${esc(iso)}" target="_blank" rel="noopener">${esc(t('aj_cmp'))}</a>`;
  }
  function openCountry(iso, fly = true) {
    if (olderPending()) return ensureOlder(() => openCountry(iso, fly));   // statistiques sur 30 jours
    closeAnalytics();
    const r = RISK[iso];
    const name = countryName(iso) || iso;
    const lvl = r ? r.level : 0;
    const desc = r ? (TAX.risk_levels[lvl] || {})['desc_' + state.lang] || '' : t('no_data');
    const recent = EVENTS.filter(e => e.country === iso && e._t >= Date.now() - 30 * 86400e3)
      .sort((a, b) => b.severity - a.severity || b._t - a._t).slice(0, 10);
    const stats = ((D && D.country_stats) || {})[iso] || {};
    const counts = ['24h', '72h', '7d', '90d'].map(w => `<div class="stat"><div class="n">${(stats[w] || {}).total || 0}</div><div class="l">${w.replace('d', state.lang === 'fr' ? ' j' : ' d').replace('h', ' h')}</div></div>`).join('');
    const bars = r ? [['comp_adv', r.components.advisories], ['comp_sec', r.components.security], ['comp_haz', r.components.hazards]]
      .map(([k, v]) => `<div class="bar"><span>${t(k)}</span><span class="track"><span class="fill" style="width:${v == null ? 0 : Math.round(v * 100)}%"></span></span><span class="v">${v == null ? '—' : Math.round(v * 100)}</span></div>`).join('') : '';
    const modeOf = { 'MEAE (France)': 'meae', 'FCDO (UK)': 'fcdo', 'US State Dept': 'us', 'Auswärtiges Amt (DE)': 'de' };
    const advs = r && Object.keys(r.advisories || {}).length ? Object.entries(r.advisories)
      .sort(([a], [b]) => (modeOf[b] === state.countryLayer) - (modeOf[a] === state.countryLayer)).map(([src, a]) => {
        const mode = modeOf[src];
        const lvl = mode ? minLevel(a, mode) : a.level;
        const color = mode ? MIN_COLORS[lvl] : riskColor(Math.min(5, a.level + 1));
        const label = mode ? minLabel(a, mode) : loc(a.label);
        return `<li class="adv"><span class="dot" style="background:${color}"></span><span><strong>${esc(src)}</strong> · ${t('level')} ${lvl} ${t('of')} ${a.scale || 4}<br><span style="color:var(--muted)">${esc(label)}${a.updated ? ` · ${t('updated_on')} ${esc(String(a.updated).slice(0, 10))}` : ''}</span>
          ${a.map ? `<a class="adv-map" href="${esc(a.map)}" target="_blank" rel="noopener" title="${esc(t('official_map'))}"><img src="${esc(a.map)}" alt="${esc(t('official_map'))} – ${esc(src)}" loading="lazy" referrerpolicy="no-referrer"></a>` : ''}</span><a class="w" href="${esc(a.url)}" target="_blank" rel="noopener">↗</a></li>`;
      }).join('') : '';
    const f = COUNTRIES.features.find(x => x.properties.iso2 === iso);
    if (f && fly) map.flyToBounds(L.geoJSON(f).getBounds(), { padding: [40, 40], maxZoom: 6, duration: 0.8 });
    openDrawer(`
      <div class="d-head">
        <div class="d-kicker">${esc(HUB.regionName((countryProps[iso] || {}).region))}</div>
        <h2 class="d-title">${flagImg(iso, 26)}${esc(name)}<button class="star-btn${state.watch.has(iso) ? ' on' : ''}" data-watch="${iso}" title="${esc(t(state.watch.has(iso) ? 'watch_remove' : 'watch_add'))}" aria-pressed="${state.watch.has(iso)}">${icon('star', 18)}</button></h2>
        ${(c => c && c.level !== 'good' ? `<div class="notice">${esc(t('cov_notice', c.live, c.base))}</div>` : '')(coverageMap()[iso])}
        <div class="risk-big"><span class="lvl" style="background:${riskColor(lvl)}">${lvl || '–'}</span>
          <div><div class="name">${r ? esc(riskLabel(lvl)) : t('no_data')}</div><div class="desc">${esc(desc)}</div></div></div>
        <div class="site-actions"><a class="btn primary" href="report.html#${iso}" target="_blank" rel="noopener">${icon('file-text')}${t('country_report')}</a>
        <a class="btn" href="brief.html#${iso}" target="_blank" rel="noopener">${icon('plane')}${t('brief')}</a></div>
        <div class="exp-row" title="${esc(t('exp_title'))}"><span class="hint">${icon('download', 13)} ${esc(t('exp_country'))}</span>${['csv', 'json', 'rss'].map(f => `<button class="btn small ghost" data-exp-country="${iso}" data-fmt="${f}">${f.toUpperCase()}</button>`).join('')}</div>
        ${r && r.basis === 'analyst' ? `<div class="notice" style="border-style:solid">${t('analyst')}</div>` : ''}
        ${r && r.data_quality === 'events-only' ? `<div class="notice">${t('events_only')}</div>` : ''}
      </div>
      ${alertSection(iso)}
      ${HUB.countryFacts(iso)}
      ${HUB.hotSection(iso)}
      ${HUB.weekSection(iso)}
      ${HUB.trendSection(iso)}
      ${(cs => cs.length ? `<div class="d-sec"><h3>${icon('activity', 14)} ${t('chrono_title')}</h3><ul class="mini-list">${cs.map(c => `<li data-crisis="${c.id}"><span class="dot" style="background:${sevColor(c.max_severity)}"></span><span class="t">${esc(crisisTitle(c))}</span><span class="w">${trendChip(c)}</span></li>`).join('')}</ul></div>` : '')(CRISES.filter(c => c.country === iso).slice(0, 5))}
      ${providersSection(iso)}
      ${upcomingSection(iso)}
      ${citiesSection(iso)}
      ${reportsSection(iso)}
      <div class="d-sec"><h3>${t('incidents')}</h3><div class="stats">${counts}</div></div>
      ${r ? `<div class="d-sec"><h3>${t('components')}</h3>${bars}</div>` : ''}
      ${advs ? `<div class="d-sec"><h3>${t('advisories')}</h3><ul class="mini-list">${advs}</ul>${avisHistory(iso)}</div>` : ''}
      ${transportSection(r)}
      <div class="d-sec"><h3>${t('recent')}</h3>${recent.length ? `<ul class="mini-list">${recent.map(e => `<li data-event="${esc(e.id)}"><span class="dot" style="background:${sevColor(e.severity)}"></span><span class="t">${ttl(e)}</span><span class="w">${esc(when(e))}</span></li>`).join('')}</ul>` : `<div class="hint">${t('no_recent')}</div>`}</div>
      <div class="d-sec"><div class="hint">${t('risk_notice')}</div></div>`, 'country', iso);
    if (!window.VS_CALENDAR && !ensureCalendar.failed) ensureCalendar(() => { if (state.drawer && state.drawer.kind === 'country' && state.drawer.id === iso) openCountry(iso, false); });
    if (!window.VS_PROVIDERS && !ensureProviders.failed) ensureProviders(() => { if (window.VS_PROVIDERS && state.drawer && state.drawer.kind === 'country' && state.drawer.id === iso) openCountry(iso, false); });
    if (!window.VS_REPORTS && !ensureReports.failed) ensureReports(() => { if (window.VS_REPORTS && state.drawer && state.drawer.kind === 'country' && state.drawer.id === iso) openCountry(iso, false); });
    if (!(window.VS_CDETAIL || {})[iso]) ensureDetail(iso, () => { if ((window.VS_CDETAIL || {})[iso] && state.drawer && state.drawer.kind === 'country' && state.drawer.id === iso) openCountry(iso, false); });
  }

  /** Recoupement d'un événement (v0.25) : sources indépendantes, types de sources, articles rattachés, écarts. */
  function corroLine(e) {
    const c = e.corroboration; if (!c) return '';
    const kinds = (c.kinds || []).map(k => (t('cr_kinds')[k]) || k).join(' + ');
    return `<dt>${t('cr_title')}</dt><dd>${esc(t('cr_ind', c.independent, c.outlets))}${kinds ? `<br><span class="muted small">${esc(kinds)}</span>` : ''}${e.press_reports ? `<br><span class="muted small">${esc(t('cr_press', e.press_reports))}</span>` : ''}${e.mag_spread ? `<br><span class="muted small">${esc(t('cr_magspread', e.mag_spread[0], e.mag_spread[1]))}</span>` : ''}</dd>`;
  }
  /** Santé du catalogue des médias de référence (v0.25) : médias suivis, médias muets. */
  function outletsSection() {
    const H = D && D.outlets_health; if (!H) return '';
    const m = H.muted || [];
    const X = H.direct;
    return `<div class="d-sec triage"><h3>${icon('newspaper', 14)} ${esc(t('oh_title'))}</h3><div class="hint">${esc(t('oh_line', H.tracked, H.live))}</div>
      ${X && X.checked ? `<div class="hint">${esc(t('oh_direct', X.feeds, X.checked, X.outlets, X.covered, X.countries))}</div>` : ''}
      ${X && (X.missing || []).length ? `<details class="tg-recent"><summary>${esc(t('oh_missing', X.missing.length))}</summary><div class="hint">${esc(t('oh_missing_hint'))}</div><div class="hint">${X.missing.map(c => `${flagImg(c)}${esc(countryName(c) || c)}`).join(' · ')}</div></details>` : ''}
      ${m.length ? `<details class="tg-recent"><summary>${esc(t('oh_muted', m.length))}</summary><div class="hint">${esc(t('oh_hint'))}</div><ul class="mini-list">${m.map(r =>
        `<li><span class="t">${flagImg(r.country)}${esc(r.name)} <span class="tg-why">${esc(r.domain)}</span></span><span class="w">${r.queries}</span></li>`).join('')}</ul></details>` : ''}</div>`;
  }

  /** Contrôle d'entrée des événements (v0.24) : chiffres et derniers refus, rétablissement en mode analyste. */
  function triageSection() {
    const T = D && D.triage; if (!T || !T.last) return '';
    const fmt = c => Object.entries(c || {}).sort((a, b) => b[1] - a[1]).map(([k, n]) => `${n.toLocaleString(state.lang)} ${esc((t('tg_st')[k]) || k)}`).join(' · ');
    const nNew = Object.values(T.last.new || {}).reduce((a, b) => a + b, 0);
    const rec = (T.recent || []).slice(0, 40);
    return `<div class="d-sec triage"><h3>${icon('shield-check', 14)} ${esc(t('tg_title'))}</h3><div class="hint">${esc(t('tg_hint'))}</div>
      <ul class="mini-list tg-counts">
        <li><span class="t">${esc(t('tg_last'))} · ${esc(t('tg_new', nNew))}</span><span class="w">${fmt(T.last.new) || '—'}</span></li>
        <li><span class="t">${esc(t('tg_today'))}</span><span class="w">${fmt(T.today) || '—'}</span></li>
        <li><span class="t">${esc(t('tg_mem'))}</span><span class="w">${fmt(T.last.all) || '—'}</span></li></ul>
      ${(T.alarms || []).length ? `<ul class="mini-list tg-alarms">${[...new Set(T.alarms)].map(a => `<li>${icon('triangle-alert', 13)} ${esc(a)}</li>`).join('')}</ul>` : ''}
      ${rec.length ? `<details class="tg-recent"><summary>${esc(t('tg_recent', rec.length))}</summary>${state.analyst ? `<div class="hint">${esc(t('tg_an_hint'))}</div>` : ''}<ul class="mini-list">${rec.map(r =>
        `<li><span class="t"><a href="${esc(r.url || '#')}" target="_blank" rel="noopener">${esc(loc(r.title) || r.id)}</a><br><span class="tg-why">${esc(r.source || '')}${r.country ? ' · ' + esc(countryName(r.country) || r.country) : ''} · ${esc((t('tg_st')[r.status]) || r.status)}${r.reason ? ' : ' + esc(r.reason) : ''} · ${esc(ago(r.date))}</span></span>${state.analyst ? (HUB.LOCAL_V[r.id]
          ? `<span class="w tg-ok">${icon('check', 12)} ${esc(t('tg_restored'))}</span>` : `<button class="btn small" data-tg-restore="${esc(r.id)}">${esc(t('tg_restore'))}</button>`) : ''}</li>`).join('')}</ul></details>` : ''}</div>`;
  }

  function openHealth() {
    const swLabel = w => `${esc((t('sw_st') || {})[w.state] || w.state)}${w.days && w.state !== 'never' ? ' ' + esc(t('sw_days', w.days)) : ''}`;
    const SW = (D && D.sources_watch) || [];
    const swSec = SW.length ? `<div class="d-sec" id="sources-watch"><h3>${icon('triangle-alert', 14)} ${esc(t('sw_title'))} (${SW.length})</h3><div class="hint">${esc(t('sw_hint'))}</div>
      <ul class="mini-list">${SW.slice(0, 40).map(w => `<li><span class="t"><strong>${esc(loc(w.name) || w.id)}</strong> · ${swLabel(w)}<br><span class="tg-why">${esc(loc(w.reason))}</span></span></li>`).join('')}</ul></div>` : '';
    const rows = STATUS.map(s => `<li><span class="dot" style="background:${s.paused ? 'var(--muted)' : s.watch && s.ok ? 'var(--sev3)' : s.ok ? 'var(--risk1)' : 'var(--sev4)'}"></span>
      <span><strong>${esc(loc(s.name))}</strong> <span style="color:var(--muted)">· ${esc(loc(s.license))}</span>${(s.robots_exempt || []).length ? ` <span class="tg-why" title="${esc(t('robots_exempt_hint'))}">${esc(t('robots_exempt'))}</span>` : ''}<br>
      <span style="color:var(--muted)">${s.paused ? t('paused') : s.ok ? `${s.count} ${t('items')}` : esc(s.error || t('error'))}${s.last_success ? ` · ${t('last_success')} ${esc(ago(s.last_success))}` : ''}${s.watch ? ` · <strong>${swLabel(s.watch)}</strong>` : ''}</span></span></li>`).join('');
    openDrawer(`<div class="d-head"><h2 class="d-title">${t('source_status')}</h2>
      <div class="hint">${t('updated')} ${esc(fmtDate(D.generated))} · v${esc(D.version)}</div>
      ${D.coverage ? `<p class="hint" style="margin-top:8px">${t('cov_breakdown', D.coverage)}</p>` : ''}
      <button class="btn small" id="toggle-analyst">${icon('clipboard-check', 13)}${esc(t('an_menu'))}${state.analyst ? ' ✓' : ''}</button></div>
      ${swSec}
      ${(D.source_quality || []).length ? `<div class="d-sec"><h3>${esc(t('sq_title'))}</h3><div class="hint">${esc(t('sq_hint'))}</div><ul class="mini-list">${D.source_quality.slice(0, 15).map(r =>
        { const adj = r.adjust || (r.weight != null && r.weight <= 0.5 ? 1 : r.weight > 1 ? -1 : 0);
          const parts = [r.n ? t('sq_row', r.n, Math.round(r.corr_rate * 100), Math.round(r.contra_rate * 100)) : '', r.decisions ? t('sq_dec', r.decisions, Math.round(r.false_rate * 100)) : '',
            r.weight != null && r.weight !== 1 ? `${t('sq_w')} ${String(r.weight).replace('.', state.lang === 'en' ? '.' : ',')}` : ''].filter(Boolean);
          return `<li><span class="t">${esc(r.source)}</span><span class="w">${esc(parts.join(' · '))}${adj ? (adj > 0 ? ' ↓' : ' ↑') : ''}</span></li>`; }).join('')}</ul></div>` : ''}
      ${triageSection()}
      ${outletsSection()}
      <div class="d-sec"><ul class="mini-list" style="gap:10px">${rows}</ul></div>
      ${(list => list.length ? `<div class="d-sec"><h3>${t('cov_title')}</h3><div class="hint">${t('cov_hint')}</div><ul class="mini-list">${list.map(([iso, c]) => `<li data-country="${iso}"><span class="t">${flagImg(iso)}${esc(countryName(iso) || iso)}</span><span class="w">${c.live} / ${Math.round(c.base)} ${t('per_month')}</span></li>`).join('')}</ul></div>` : '')(
        Object.entries(coverageMap()).filter(([, c]) => c.level !== 'good').sort((a, b) => a[1].ratio - b[1].ratio).slice(0, 25))}`, 'health');
  }

  /* ------------------------------------------------------------------ analyses */
  const charts = [];
  function closeAnalytics() {
    if (!state.analytics) return;
    state.analytics = false; $('#analytics').hidden = true; $('#btn-analytics').classList.remove('on');
    charts.splice(0).forEach(c => c.destroy());
  }
  // sélection multiple de catégories : « g:security » (tout un groupe) ou « c:terrorism » (une catégorie)
  const matchSel = (sel, e) => { const [k, v] = sel.split(':'); return k === 'g' ? cat(e.category).group === v : e.category === v; };
  const selLabel = sel => { const [k, v] = sel.split(':'); return k === 'g' ? ((TAX.groups[v] || {})[state.lang] || v) : catLabel(v); };
  function analyticsFilter(e) {
    if (!inWindow(e)) return false;
    if (!state.aAuto && isAuto(e)) return false;
    if (state.aCountry && e.country !== state.aCountry) return false;
    if (state.aGroups.length && !state.aGroups.some(sel => matchSel(sel, e))) return false;
    if (e.severity < state.aSev) return false;
    if (state.aSource && e.source !== state.aSource) return false;
    return true;
  }
  function renderAnalytics() {
    const el = $('#analytics');
    const [h0] = windowBounds();
    if (HIDX && h0 <= HIST_UNTIL && Object.keys(HIDX.years || {}).some(y => !histYears.has(y) && +y >= (isFinite(h0) ? new Date(h0).getUTCFullYear() : 0))) {
      ensureHistory(() => { if (state.analytics) renderAnalytics(); });
      return;
    }
    charts.splice(0).forEach(c => c.destroy());
    const pool = analyticsPool();
    const win = pool.filter(analyticsFilter);
    const inPeriod = pool.filter(inWindow);
    const countries = [...new Set(inPeriod.map(e => e.country).filter(Boolean))].sort((a, b) => countryName(a).localeCompare(countryName(b)));
    const sources = [...new Set(inPeriod.map(e => e.source))].sort();
    const selOn = v => state.aGroups.includes(v) ? ' checked' : '';
    const grpOpts = Object.entries(TAX.groups).map(([g, gl]) => `<div class="ms-grp"><label class="ms-g"><input type="checkbox" value="g:${g}"${selOn('g:' + g)}><i style="background:${GROUP_COLORS[g] || '#888'}"></i>${esc(gl[state.lang])} — ${t('all')}</label>${
      Object.entries(TAX.categories).filter(([, c]) => c.group === g).map(([k]) => `<label><input type="checkbox" value="c:${k}"${selOn('c:' + k)}>${esc(catLabel(k))}</label>`).join('')}</div>`).join('');
    const grpLbl = !state.aGroups.length ? t('all') : state.aGroups.slice(0, 2).map(selLabel).join(', ') + (state.aGroups.length > 2 ? ` +${state.aGroups.length - 2}` : '');
    const rC = state.aCountry ? RISK[state.aCountry] : null;
    const kpis = [
      [t('k_events'), win.length], [t('k_critical'), win.filter(e => e.severity >= 3).length],
      state.aCountry ? [t('risk_level'), rC ? `${rC.level} · ${riskLabel(rC.level)}` : '—'] : [t('k_countries'), Object.values(RISK).filter(r => r.level >= 4).length],
      [t('k_multi'), win.filter(e => (e.tags || []).includes('multi-source')).length], [t('k_auto'), win.length ? Math.round(100 * win.filter(isAuto).length / win.length) + ' %' : '—']
    ];
    el.innerHTML = `<div class="a-head"><div><h2>${t('a_title')}${state.aCountry ? ' — ' + esc(countryName(state.aCountry)) : ''}</h2><div class="hint">${esc(t('a_period', periodLabel()))}${HIDX && h0 <= HIST_UNTIL ? ' · ' + esc(t('hist_note', HIDX.from, HIDX.until)) : ''}</div></div>
      <button class="icon-btn" id="a-close" aria-label="${t('close')}">${icon('x')}</button></div>
      <div class="a-filters">
        <label>${t('country')}<select id="af-country"><option value="">${t('all_countries')}</option>${countries.map(c => `<option value="${c}">${esc(countryName(c))}</option>`).join('')}</select></label>
        <div class="ms-wrap"><span class="ms-lab">${t('risk_cat')}</span><button type="button" class="ms-btn" id="af-group-btn" aria-expanded="${!!state.aGroupOpen}">${esc(grpLbl)}${icon('chevron-down', 14)}</button>
          <div class="ms-pop" id="af-group-pop"${state.aGroupOpen ? '' : ' hidden'}><div class="ms-head"><span>${esc(t('ms_hint'))}</span><button type="button" class="btn small" id="af-group-clear">${esc(t('ms_clear'))}</button></div>${grpOpts}</div></div>
        <label>${t('min_sev')}<select id="af-sev">${[1, 2, 3, 4].map(v => `<option value="${v}">${v === 1 ? t('all') : '≥ ' + esc(sevLabel(v))}</option>`).join('')}</select></label>
        <label>${t('source_lbl')}<select id="af-source"><option value="">${t('all')}</option>${sources.map(x => `<option>${esc(x)}</option>`).join('')}</select></label>
        <label class="switch"><input type="checkbox" id="af-auto"${state.aAuto ? ' checked' : ''}><span>${t('incl_auto')}</span></label>
        ${state.aCountry ? `<a class="btn small" href="report.html#${state.aCountry}" target="_blank" rel="noopener">${icon('file-text')}${t('country_report')}</a>` : ''}
      </div>
      <div class="kpis">${kpis.map(([l, v]) => `<div class="kpi"><div class="n">${esc(v)}</div><div class="l">${esc(l)}</div></div>`).join('')}</div>
      <div class="a-grid">
        <div class="a-card wide"><h3>${t('c_daily')}</h3><div class="cv"><canvas id="ch-daily"></canvas></div></div>
        <div class="a-card"><h3>${t('c_cats')}</h3><div class="cv"><canvas id="ch-cats"></canvas></div></div>
        <div class="a-card"><h3>${state.aCountry ? t('c_places') : t('c_top')}</h3><div class="cv"><canvas id="ch-top"></canvas></div></div>
        <div class="a-card"><h3>${t('c_sev')}</h3><div class="cv"><canvas id="ch-sev"></canvas></div></div>
        <div class="a-card"><h3>${t('c_src')}</h3><div class="cv"><canvas id="ch-src"></canvas></div></div>
        ${state.aCountry ? '' : `<div class="a-card"><h3>${t('c_risk')}</h3><div class="cv"><canvas id="ch-risk"></canvas></div></div>`}
      </div>`;
    $('#af-country').value = state.aCountry; $('#af-sev').value = String(state.aSev); $('#af-source').value = state.aSource;
    el.hidden = false;
    if (!window.Chart) { window.AngorLib('vendor/chartjs/chart.umd.min.js').then(() => { if (window.Chart && state.analytics) renderAnalytics(); }, () => {}); return; }   // v0.175 : à la demande
    const ink = cssVar('--ink-2'), grid = cssVar('--line');
    Chart.defaults.font.family = cssVar('--font') || 'system-ui';
    Chart.defaults.color = ink;
    const base = { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { boxWidth: 10, boxHeight: 10 } } } };
    const axes = { x: { grid: { color: grid } }, y: { grid: { color: grid }, beginAtZero: true, ticks: { precision: 0 } } };
    // série temporelle calculée sur la période choisie (par jour, ou par semaine au-delà de 120 jours)
    let [a0, a1] = windowBounds();
    a1 = Math.min(a1, Date.now());
    if (!isFinite(a0)) a0 = win.length ? win.reduce((m, e) => Math.min(m, e._t), Infinity) : a1 - 30 * 864e5;
    const span = a1 - a0;
    const step = span > 730 * 864e5 ? 30.44 * 864e5 : span > 120 * 864e5 ? 7 * 864e5 : 864e5;
    const nb = Math.max(1, Math.ceil(span / step));
    const lfmt = step > 20 * 864e5 ? { month: 'short', year: '2-digit' } : span > 365 * 864e5 ? { day: 'numeric', month: 'short', year: '2-digit' } : { day: 'numeric', month: 'short' };
    const labels = Array.from({ length: nb }, (_, i) => new Date(a0 + i * step).toLocaleDateString(state.lang, lfmt));
    const series = {};
    Object.keys(GROUP_COLORS).forEach(g => { series[g] = new Array(nb).fill(0); });
    win.forEach(e => { const i = Math.min(nb - 1, Math.floor((e._t - a0) / step)); if (i >= 0) series[cat(e.category).group][i]++; });
    // plusieurs catégories choisies : une courbe par sélection, superposées (non empilées) pour comparer
    const overlay = state.aGroups.length > 0;
    const OVL = ['#2F5D62', '#C8452C', '#B8862F', '#6F9F98', '#7A4E6E', '#C66A28', '#4E5D7A', '#6E7F3A', '#5E5A52', '#A8556A'];   // v0.151 : charte
    const datasets = overlay ? state.aGroups.map((sel, i) => {
      const v = new Array(nb).fill(0);
      win.forEach(e => { if (!matchSel(sel, e)) return; const k = Math.min(nb - 1, Math.floor((e._t - a0) / step)); if (k >= 0) v[k]++; });
      const col = sel.startsWith('g:') ? (GROUP_COLORS[sel.slice(2)] || OVL[i % OVL.length]) : OVL[i % OVL.length];
      return { label: selLabel(sel), data: v, borderColor: col, backgroundColor: col + '22', fill: state.aGroups.length === 1, tension: 0.3, pointRadius: 0, borderWidth: 2 };
    }) : Object.entries(series).filter(([, v]) => v.some(Boolean)).map(([g, v]) => ({
      label: (TAX.groups[g] || {})[state.lang] || g, data: v, borderColor: GROUP_COLORS[g], backgroundColor: GROUP_COLORS[g] + '55', fill: true, tension: 0.3, pointRadius: 0, borderWidth: 1.5 }));
    charts.push(new Chart($('#ch-daily'), { type: 'line', data: { labels, datasets },
      options: { ...base, interaction: { mode: 'index', intersect: false }, scales: { x: { ...axes.x, ticks: { maxTicksLimit: 12 } }, y: { ...axes.y, stacked: !overlay } } } }));
    const count = f => { const o = {}; win.forEach(e => { const k = f(e); if (k) o[k] = (o[k] || 0) + 1; }); return Object.entries(o).sort((a, b) => b[1] - a[1]); };
    const cats = count(e => e.category);
    charts.push(new Chart($('#ch-cats'), { type: 'doughnut', data: { labels: cats.map(([c]) => catLabel(c)), datasets: [{
      data: cats.map(([, n]) => n), backgroundColor: cats.map(([c], i) => shade(GROUP_COLORS[cat(c).group] || '#888', i)), borderColor: cssVar('--surface'), borderWidth: 2 }] },
      options: { ...base, cutout: '62%', plugins: { legend: { position: 'right', labels: { boxWidth: 10, boxHeight: 10, filter: i => i.index < 9 } } } } }));
    const top = (state.aCountry ? count(e => e.place) : count(e => e.country)).slice(0, 10);
    charts.push(new Chart($('#ch-top'), { type: 'bar', data: { labels: top.map(([i]) => state.aCountry ? i : (countryName(i) || i)), datasets: [{ label: t('incidents'), data: top.map(([, n]) => n),
      backgroundColor: top.map(([i]) => state.aCountry ? cssVar('--accent') : riskColor((RISK[i] || {}).level || 0)), borderRadius: 4 }] },
      options: { ...base, indexAxis: 'y', plugins: { legend: { display: false } }, scales: { x: axes.y, y: { grid: { display: false } } } } }));
    charts.push(new Chart($('#ch-sev'), { type: 'bar', data: { labels: [1, 2, 3, 4].map(sevLabel), datasets: [{ data: [1, 2, 3, 4].map(v => win.filter(e => e.severity === v).length),
      backgroundColor: [1, 2, 3, 4].map(sevColor), borderRadius: 4 }] }, options: { ...base, plugins: { legend: { display: false } }, scales: axes } }));
    const srcs = count(e => e.source);
    charts.push(new Chart($('#ch-src'), { type: 'bar', data: { labels: srcs.map(([x]) => x), datasets: [{ data: srcs.map(([, n]) => n), backgroundColor: cssVar('--accent'), borderRadius: 4 }] },
      options: { ...base, indexAxis: 'y', plugins: { legend: { display: false } }, scales: { x: axes.y, y: { grid: { display: false } } } } }));
    if (!state.aCountry) charts.push(new Chart($('#ch-risk'), { type: 'bar', data: { labels: [1, 2, 3, 4, 5].map(riskLabel), datasets: [{ data: [1, 2, 3, 4, 5].map(l => Object.values(RISK).filter(r => r.level === l).length),
      backgroundColor: [1, 2, 3, 4, 5].map(riskColor), borderRadius: 4 }] }, options: { ...base, plugins: { legend: { display: false } }, scales: axes } }));
  }
  function shade(hex, i) {
    const n = parseInt(hex.slice(1), 16); const f = 1 - (i % 4) * 0.16;
    const r = Math.round(((n >> 16) & 255) * f), g = Math.round(((n >> 8) & 255) * f), b = Math.round((n & 255) * f);
    return `rgb(${r},${g},${b})`;
  }

  /* v0.98 (plan P0 n° 20, flux ouverts adaptés à un outil interne) : la liste filtrée ou la semaine d'un pays en CSV
     (tableur), JSON (outils, IA) ou RSS (lecteur de flux). Construit dans le navigateur à partir des fiches déjà
     chargées : rien de plus n'est publié, les données restent derrière le compte. */
  const EXP_COLS = ['date_utc', 'titre', 'categorie', 'gravite', 'pays', 'lieu', 'lat', 'lon', 'cote', 'verification', 'detection_auto', 'sources', 'lien'];
  function expRow(e) {
    return { date_utc: new Date(e.date).toISOString(), titre: evT(e), categorie: catLabel(e.category),
      gravite: e.severity, pays: e.country || '', lieu: loc(e.place), lat: e.lat, lon: e.lon, cote: e.admiralty || '',
      verification: (e.verified && e.verified.status) || '', detection_auto: isAuto(e) ? 'oui' : 'non', sources: sourceLabel(e), lien: e.url || '' };
  }
  function exportEvents(list, fmt, name) {
    if (!list.length) { toast(t('exp_none')); return; }
    const rows = list.map(expRow);
    let body, type;
    if (fmt === 'csv') {
      const q = String.fromCharCode(34), cell = v => { const x = v == null ? '' : String(v); return [q, ';', '\n'].some(c => x.includes(c)) ? q + x.split(q).join(q + q) + q : x; };
      body = '\uFEFF' + [EXP_COLS.join(';'), ...rows.map(r => EXP_COLS.map(k => cell(r[k])).join(';'))].join('\r\n'); type = 'text/csv;charset=utf-8';
    } else if (fmt === 'json') {
      body = JSON.stringify({ source: 'Angor Intelligence', generated: new Date().toISOString(), filter: name, items: rows }, null, 1); type = 'application/json';
    } else {
      const x = v => String(v == null ? '' : v).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' }[c]));
      body = `<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>${x('Angor Intelligence – ' + name)}</title><link>${x(location.origin + location.pathname)}</link>` +
        `<description>${x(t('exp_title'))}</description><lastBuildDate>${new Date().toUTCString()}</lastBuildDate>` +
        rows.map(r => `<item><title>${x(`[${r.gravite}/4] ${r.titre}`)}</title><link>${x(r.lien)}</link><guid isPermaLink="false">${x(r.lien || r.titre)}</guid>` +
          `<pubDate>${new Date(r.date_utc).toUTCString()}</pubDate><category>${x(r.categorie)}</category>` +
          `<description>${x([r.lieu, r.pays, r.cote && 'cote ' + r.cote, r.sources].filter(Boolean).join(' · '))}</description></item>`).join('') + '</channel></rss>';
      type = 'application/rss+xml';
    }
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([body], { type }));
    a.download = `angor-${String(name).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}-${new Date().toISOString().slice(0, 10)}.${fmt === 'rss' ? 'xml' : fmt}`;
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    toast(t('exp_done', rows.length));
  }
  const expButtons = attr => ['csv', 'json', 'rss'].map(f => `<button class="btn small ghost" ${attr}="${f}">${f.toUpperCase()}</button>`).join('');

  /* ------------------------------------------------------------------ export PDF de la liste */
  function exportList() {
    const list = sorted(visible());
    const cats = state.cats.size < Object.keys(TAX.categories).length ? [...state.cats].map(catLabel).join(', ') : t('all');
    const sevs = [1, 2, 3, 4].filter(s => state.sev[s]).map(sevLabel).join(', ');
    $('#print-area').innerHTML = `<header class="p-head"><div class="p-brand">${esc((D && D.settings && D.settings.product_name) || 'Angor Intelligence')}</div>
      <h1>${t('print_title')} — ${esc(periodLabel())}</h1>
      <div class="p-meta">${t('print_generated')} ${esc(fmtDate(new Date().toISOString()))} · ${t('n_alerts', list.length)} · ${t('print_filters')} : ${esc(cats)} / ${esc(sevs)}${state.hideAuto ? ' / ' + esc(t('hide_auto')) : ''}</div></header>
      <table class="p-table"><thead><tr><th>${t('legend_sev')}</th><th>${t('date')}</th><th>${t('description')}</th><th>${t('place')}</th><th>${t('sources')}</th></tr></thead><tbody>
      ${list.map(e => `<tr><td><span class="p-sev" style="background:${sevColor(e.severity)}"></span>${esc(sevLabel(e.severity))}</td><td>${esc(fmtUTC(e.date))}</td>
        <td><strong>${esc(evT(e))}</strong>${describe(e) ? `<br>${esc(describe(e))}` : ''}<br><em>${esc(catLabel(e.category))}${isAuto(e) ? ' · auto' : ''}</em></td>
        <td>${esc(e.place || '')}${e.country ? `<br>${esc(countryName(e.country))}` : ''}</td><td>${esc(sourceLabel(e))}<br><span class="p-url">${esc(shortUrl(e.url || ''))}</span></td></tr>`).join('')}
      </tbody></table>`;
    document.body.classList.add('printing');
    setTimeout(() => { window.print(); setTimeout(() => document.body.classList.remove('printing'), 500); }, 50);
  }

  return { closeAnalytics, closeDrawer, expButtons, exportEvents, exportList, openCountry, openDrawer, openEvent, openHealth, renderAnalytics, reopenDrawer };
};
