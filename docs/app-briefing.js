/* Angor Intelligence – carte : Mon briefing : ce qui a changé pour mes pays et mes sites (v0.229, sorti de app.js).
   Appelé une fois par app.js, qui lui donne « HUB » : ses fonctions et son état. Les noms repris ci-dessous ne changent jamais ;
   ceux écrits « HUB.nom » peuvent changer (état) ou sont définis plus loin dans app.js. */
window.AngorAppBriefing = function (HUB) {
  'use strict';
  const { $, $$, CRISES, CRISIS_OF, D, EVENTS, HOT, MIN_COLORS, MIN_SOURCES, NEWS, PULSE, RISK, STATUS, TAX, ago, allCorridors, allSites, baseFilter, cat,
    catLabel, closePanelMobile, cluster, countryName, coverageMap, crisisTitle, cssVar, dayShort, esc, evT, flagImg, guestPopup, hiddenByReliable, icon,
    inWindow, isAuto, isOngoing, loc, map, markerIcon, markers, persist, pulseColor, pulseLabel, refresh, refreshRiskStyle, renderAgenda, renderMobileNav,
    renderProvidersTab, renderReports, riskColor, riskLabel, routeLength, sevColor, sevLabel, sitesLayer, situations, sorted, sourceLabel, state, store, t,
    toast, ttl, when } = HUB;

  /* ------------------------------------------------------------------ Mon briefing (v0.74)
     « Ce qui a changé depuis votre dernière visite » : nouveaux événements près des sites, trajets et points d'intérêt,
     niveaux de risque et avis officiels qui bougent dans les pays suivis, événements graves dans ces pays. La dernière
     visite (date + niveaux et avis de chaque pays) est gardée sur l'appareil (localStorage « vs-brief ») quand on quitte
     la page ; pendant la visite, la référence ne bouge pas (sessionStorage), même après un rechargement. */
  const BRIEF_KEY = 'vs-brief';
  function briefSnapshot() {
    const levels = {}, adv = {};
    Object.entries(RISK).forEach(([iso, r]) => {
      levels[iso] = r.level;
      const a = {}; Object.entries(r.advisories || {}).forEach(([src, x]) => { a[src] = x.base != null ? x.base : x.level; });
      if (Object.keys(a).length) adv[iso] = a;
    });
    return { at: Date.now(), levels, adv };
  }
  const BRIEF = (() => {
    let ref = null;
    try { ref = JSON.parse(sessionStorage.getItem(BRIEF_KEY) || 'null'); } catch (e) { ref = null; }
    if (!ref) { ref = store.get(BRIEF_KEY, null); try { if (ref) sessionStorage.setItem(BRIEF_KEY, JSON.stringify(ref)); } catch (e) { /* navigation privée */ } }
    return { ref: ref && ref.at ? ref : null, mode: 'visit' };
  })();
  /* Profils d'affichage (v0.87, plan P0 n° 15, idée reprise des « variantes » de World Monitor) : un même outil, trois
     métiers. Chaque profil choisit les espaces de la barre (les autres passent derrière « Plus »), l'onglet d'ouverture,
     l'ordre des rubriques du briefing et, au moment du choix seulement, la couche des pays. Rien n'est caché pour de bon. */
  // v0.177 : accueil par métier – quatre métiers de l'assistance, avec leurs risques (cats) et leur zone par défaut (geo) ; la
  // carte se filtre au moment du choix seulement, et « Mon briefing » s'ouvre sur les incidents du métier
  const JOB_WEU = ['AD', 'AT', 'BE', 'CH', 'DE', 'ES', 'FR', 'GB', 'GG', 'IE', 'IM', 'IT', 'JE', 'LI', 'LU', 'MC', 'MT', 'NL', 'PT', 'SM', 'VA'];
  const PROFILES_UI = {
    complet: { spaces: ['veille', 'pays', 'sites', 'anticipation', 'prestataires'], start: null, brief: ['hot', 'sites', 'countries', 'serious'] },
    plateau: { spaces: ['veille', 'anticipation', 'pays'], start: 'brief', brief: ['hot', 'countries', 'serious', 'sites'], layer: 'risk' },
    sites: { spaces: ['sites', 'veille', 'pays'], start: 'sites', brief: ['sites', 'serious', 'hot', 'countries'], layer: 'risk' },
    voyageurs: { spaces: ['pays', 'veille', 'prestataires'], start: 'countries', brief: ['countries', 'serious', 'hot', 'sites'], layer: 'meae' },
    habitation: { spaces: ['veille', 'anticipation', 'pays'], start: 'brief', brief: ['job', 'hot', 'serious', 'countries', 'sites'], layer: 'risk', geo: JOB_WEU,
      cats: ['storm', 'flood', 'wildfire', 'extreme_temp', 'cyclone', 'earthquake', 'landslide', 'infrastructure'] },
    automobile: { spaces: ['veille', 'anticipation', 'pays'], start: 'brief', brief: ['job', 'hot', 'serious', 'countries', 'sites'], layer: 'risk', geo: JOB_WEU,
      cats: ['storm', 'flood', 'extreme_temp', 'landslide', 'wildfire', 'infrastructure', 'unrest'] },
    travel: { spaces: ['veille', 'pays', 'anticipation', 'prestataires'], start: 'brief', brief: ['job', 'countries', 'hot', 'serious', 'sites'], layer: 'meae',
      cats: ['storm', 'cyclone', 'volcano', 'earthquake', 'health', 'unrest', 'terrorism', 'attack', 'political', 'armed_conflict', 'infrastructure', 'diplomatic'] },
    surete: { spaces: ['veille', 'pays', 'sites', 'anticipation'], start: 'brief', brief: ['job', 'hot', 'sites', 'countries', 'serious'], layer: 'risk',
      cats: ['armed_conflict', 'terrorism', 'attack', 'political', 'unrest', 'crime', 'diplomatic', 'earthquake', 'cyclone', 'volcano'] },
  };
  state.profile = (v => PROFILES_UI[v] ? v : 'complet')(new URLSearchParams(location.search).get('profil') || store.get('vs-profile', 'complet'));
  const PROF = () => PROFILES_UI[state.profile] || PROFILES_UI.complet;
  if (!new URLSearchParams(location.search).get('tab') && PROF().start) state.tab = PROF().start;
  // visiteur qui revient : la carte s'ouvre sur son briefing (sauf lien vers un onglet précis)
  if (BRIEF.ref && !new URLSearchParams(location.search).get('tab') && state.tab === 'alerts') state.tab = 'brief';
  function saveBriefVisit() { if (D && Object.keys(RISK).length) store.set(BRIEF_KEY, briefSnapshot()); }
  window.addEventListener('pagehide', saveBriefVisit);
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') saveBriefVisit(); });
  function briefSince() {
    if (BRIEF.mode === '7d') return Date.now() - 7 * 864e5;
    if (BRIEF.mode === '24h' || !BRIEF.ref) return Date.now() - 864e5;
    return BRIEF.ref.at;
  }
  const isNewSince = (e, since) => Date.parse(e.first_seen || e.date) > since;
  function briefCountries() {
    const set = new Set(state.watch);
    allSites().forEach(s => { const iso = s.country || (s.lat != null ? HUB.countryAtPoint(s.lat, s.lon) : null); if (iso) set.add(iso); });
    return set;
  }
  function briefData() {
    const since = briefSince(), visit = BRIEF.mode === 'visit' && BRIEF.ref, follow = briefCountries();
    const ok = e => !e._false && !hiddenByReliable(e) && isNewSince(e, since);
    const near = EVENTS.filter(e => ok(e) && e._near && e._near.length)
      .sort((a, b) => b.severity - a.severity || a._near[0].d - b._near[0].d).slice(0, 25);
    const nearIds = new Set(near.map(e => e.id));
    const serious = EVENTS.filter(e => ok(e) && !nearIds.has(e.id) && e.severity >= 3 && follow.has(e.country))
      .sort((a, b) => b.severity - a.severity || Date.parse(b.date) - Date.parse(a.date)).slice(0, 20);
    const changes = [];
    if (visit) {
      const scope = follow.size ? [...follow] : Object.keys(RISK);
      scope.forEach(iso => {
        const r = RISK[iso]; if (!r) return;
        const was = BRIEF.ref.levels[iso], items = [];
        // sans pays suivi : seuls les mouvements qui touchent « Modéré » ou plus
        if (was != null && was !== r.level && (follow.size || Math.max(was, r.level) >= 3)) items.push({ kind: r.level > was ? 'up' : 'down', text: t('br_level', riskLabel(was), riskLabel(r.level)) });
        if (follow.size) {
          const before = BRIEF.ref.adv[iso] || {}, now = {};
          Object.entries(r.advisories || {}).forEach(([src, x]) => { now[src] = x.base != null ? x.base : x.level; });
          Object.entries(now).forEach(([src, l]) => {
            const b = before[src], name = src.split(' ')[0];
            if (b == null && Object.keys(before).length) items.push({ kind: 'up', text: t('br_adv_new', name, l) });
            else if (b != null && l !== b) items.push({ kind: l > b ? 'up' : 'down', text: t('br_adv_move', name, b, l) });
          });
          Object.keys(before).forEach(src => { if (now[src] == null) items.push({ kind: 'down', text: t('br_adv_gone', src.split(' ')[0]) }); });
        }
        if (items.length) changes.push({ iso, level: r.level, items });
      });
      changes.sort((a, b) => b.level - a.level);
    }
    return { since, visit, follow, near, serious, changes };
  }
  /** Incidents du métier (v0.177) : ses risques, dans les pays suivis, à défaut sa zone, à défaut partout ; 72 h, les plus graves d'abord. */
  function jobEvents() {
    const P = PROF(), follow = briefCountries(), geo = follow.size ? follow : P.geo ? new Set(P.geo) : null, since = Date.now() - 72 * 36e5;
    const sc = geo && window.VS_COUNTRIES ? geo : null;
    return EVENTS.filter(e => (P.cats || []).includes(e.category) && e.severity >= 2 && !e._false && !hiddenByReliable(e) && Date.parse(e.date) >= since && (!sc || sc.has(e.country)))
      .sort((a, b) => b.severity - a.severity || Date.parse(b.date) - Date.parse(a.date));
  }
  function briefCount() {
    if (!BRIEF.ref) return 0;
    const b = briefData();
    return b.near.length + b.changes.length + b.serious.length + HOT.filter(h => b.follow.has(h.iso)).length;
  }
  function briefItem(e) {
    const place = loc(e.place) || countryName(e.country) || t('at_sea'), n = e._near && e._near[0];
    return `<li class="alert${e._false ? ' is-false' : ''}" data-id="${esc(e.id)}"><span class="stripe" style="background:${sevColor(e.severity)}"></span>
      <span class="ico" style="background:${sevColor(e.severity)}">${icon(cat(e.category).icon)}</span>
      <div><div class="t">${ttl(e)}</div>${n ? `<div class="why near">${icon('map-pin', 13)}<span>${esc(t('br_near', Math.round(n.d), n.site.name || ''))}</span></div>` : ''}
        <div class="m">${(x => x ? `<span class="toll-chip">${esc(x)}</span>` : '')(AngorFacts.chip(e, state.lang === 'en'))}<span>${esc(catLabel(e.category))}</span><span>${esc(place)}</span><span>${esc(when(e))}</span><span class="rel">${e.verified && e.verified.status !== 'false' ? HUB.verBadge(e) : HUB.admBadge(e)}</span></div></div></li>`;
  }
  /* v0.204 : pourquoi ce pays est chaud : les deux faits les plus graves, pas seulement le nom des familles */
  function hotWhy(h) {
    const fam = f => (t('hot_fam') || {})[f.kind] || f.kind, facts = h.families.filter(f => f.top && f.top.title).sort((a, b) => b.sev - a.sev).slice(0, 2);
    const rest = h.families.filter(f => !facts.includes(f)).map(fam);
    return facts.map(f => { const e = EVENTS.find(x => x.id === f.top.id), ti = (state.lang === 'fr' ? f.top.title_fr : f.top.title_en) || loc(f.top.title), c = e && !AngorFacts.told(e, ti) ? AngorFacts.chip(e, state.lang === 'en') : '';
      return `<div class="s hot-why"><span class="dot" style="background:${sevColor(f.sev)}"></span><span class="hw-t">${c ? `<b class="toll-chip">${esc(c)}</b> · ` : ''}${esc(ti)}</span></div>`; }).join('')
      + (rest.length ? `<div class="s muted">${esc(t('hot_also', rest.join(', ')))}</div>` : '');
  }
  /* v0.231 : avis officiels qui bougent (24 h, 7 j, 30 j) ; bandeau sur la carte quand un pays est déconseillé ou durci */
  const ajEnv = () => ({ lang: state.lang, name: iso => countryName(iso) || iso, flag: iso => flagImg(iso) });
  let ajH = 24;
  function avisSection(follow) {
    const A = window.AngorAvis; if (!A || !D || !D.avis_journal) return '';
    const all = A.changes(D, ajH), rows = all.slice().sort((a, b) => follow.has(b.iso) - follow.has(a.iso));
    return `<div class="brief-sec" id="brief-avis"><h3>${esc(t('aj_title'))}</h3><div class="seg small" role="group">${[[24, '24 h'], [168, state.lang === 'en' ? '7 d' : '7 j'], [720, state.lang === 'en' ? '30 d' : '30 j']].map(([h, l]) => `<button data-aj="${h}" aria-pressed="${ajH === h}">${l} · ${A.changes(D, h).length}</button>`).join('')}</div>
      ${rows.length ? A.list(rows, ajEnv(), 8) : `<p class="empty">${esc(t('aj_none'))}</p>`}<p class="hint">${esc(t('aj_hint'))}</p>
      <div class="row-links"><a class="btn small" href="salle.html" target="_blank" rel="noopener">${icon('layout-dashboard', 13)}${esc(t('aj_room'))}</a> <a class="btn small" href="comparer.html" target="_blank" rel="noopener">${icon('git-compare', 13)}${esc(t('aj_cmp'))}</a></div></div>`;
  }
  function avisBanner() {
    const A = window.AngorAvis, el = $('#avis-banner'); if (!A || !el || !D) return;
    const b = A.banner(D), key = b.last || ''; let seen = ''; try { seen = localStorage.getItem('vs-avis-vu') || ''; } catch (e) { /* navigation privée */ }
    el.hidden = !b.up.length || (key && seen >= key); if (el.hidden) return;
    const names = b.up.slice(0, 4).map(o => countryName(o.iso) || o.iso).join(', ');
    el.innerHTML = `<span class="ab-dot" aria-hidden="true"></span><span class="ab-t">${esc(t('aj_banner', b.up.length, names, Math.max(0, b.up.length - 4)))}</span><button type="button" class="ab-see">${esc(t('aj_see'))}</button><button type="button" class="ab-x" aria-label="${esc(t('aj_close'))}" title="${esc(t('aj_close'))}">×</button>`;
    el.onclick = ev => {
      if (ev.target.closest('.ab-x')) { try { localStorage.setItem('vs-avis-vu', key); } catch (e) { /* */ } el.hidden = true; }
      else if (ev.target.closest('.ab-see')) { state.tab = 'brief'; renderTabs(); setTimeout(() => { const s = $('#brief-avis'); if (s) s.scrollIntoView({ block: 'start', behavior: 'smooth' }); }, 60); }
    };
  }
  function renderBrief() {
    const el = $('#brief'); if (!el) return;
    const b = briefData(), hasSites = allSites().length + allCorridors().length > 0;
    const when = BRIEF.ref ? new Date(BRIEF.ref.at).toLocaleString(state.lang === 'en' ? 'en-GB' : 'fr-FR', { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : '';
    const head = BRIEF.mode === 'visit' && BRIEF.ref ? t('br_since_visit', when) : BRIEF.mode === '7d' ? t('br_since_7d') : t('br_since_24h');
    const total = b.near.length + b.changes.length + b.serious.length;
    HOT.forEach(h => { h.follow = b.follow.has(h.iso) ? 1 : 0; });   // pays suivis et pays des sites d'abord
    const hotFollow = HOT.filter(h => h.follow).length;
    const sec = (title, body) => `<div class="brief-sec"><h3>${esc(title)}</h3>${body}</div>`;
    const job = PROF().cats ? jobEvents() : [];
    const parts = {   // v0.87 : rubriques dans l'ordre du profil d'affichage
      job: PROF().cats ? sec(t('br_job', t('prof')[state.profile]), `<p class="hint">${esc(t('br_job_d', job.length, b.follow.size ? 'follow' : PROF().geo ? 'weu' : 'all'))}</p>`
        + (job.length ? `<ol class="alert-list">${job.slice(0, 8).map(briefItem).join('')}</ol>` : `<p class="empty">${esc(t('br_job_none'))}</p>`)) : '',
      hot: HOT.length ? sec(t('hot_title'), `<ul class="brief-changes">${HOT.slice().sort((a, b) => b.follow - a.follow || b.score - a.score).slice(0, 6)
        .map(h => `<li data-iso="${esc(h.iso)}"><span class="lvl hot">${icon('flame', 14)}</span><div><div class="n">${flagImg(h.iso)}${esc(countryName(h.iso) || h.iso)}</div>${hotWhy(h)}</div></li>`).join('')}</ul>`) : '',
      sites: sec(t('br_sites'), !hasSites ? `<p class="empty">${esc(t('br_no_sites'))}</p>` : b.near.length ? `<ol class="alert-list">${b.near.map(briefItem).join('')}</ol>` : `<p class="empty">${esc(t('br_sites_none'))}</p>`),
      countries: sec(t('br_countries'), !b.visit ? `<p class="empty">${esc(t('br_visit_only'))}</p>` : b.changes.length ? `<ul class="brief-changes">${b.changes.map(c => `<li data-iso="${esc(c.iso)}"><span class="lvl" style="background:${riskColor(c.level)}">${c.level}</span><div><div class="n">${flagImg(c.iso)}${esc(countryName(c.iso) || c.iso)}</div>${c.items.map(x => `<div class="s ${x.kind}">${x.kind === 'up' ? '▲' : '▼'} ${esc(x.text)}</div>`).join('')}</div></li>`).join('')}</ul>` : `<p class="empty">${esc(t('br_countries_none'))}</p>`),
      serious: sec(t('br_serious'), !b.follow.size ? `<p class="empty">${esc(t('br_watch_hint'))}</p>` : b.serious.length ? `<ol class="alert-list">${b.serious.map(briefItem).join('')}</ol>` : `<p class="empty">${esc(t('br_serious_none'))}</p>`) };
    el.innerHTML = `<div class="brief-head"><div><div class="brief-title">${esc(head)}</div><div class="hint">${esc(total ? t('br_total', b.near.length, b.changes.length, b.serious.length) : hotFollow ? t('br_hot_only', hotFollow) : t('br_nothing'))}</div></div>
        <div class="seg small" id="brief-mode">${[['visit', 'br_mode_visit'], ['24h', 'br_mode_24'], ['7d', 'br_mode_7']].map(([k, l]) => `<button data-mode="${k}" aria-pressed="${BRIEF.mode === k}"${k === 'visit' && !BRIEF.ref ? ' disabled' : ''}>${esc(t(l))}</button>`).join('')}</div></div>
      ${!BRIEF.ref ? `<p class="hint">${esc(t('br_first'))}</p>` : ''}
      ${avisSection(b.follow)}
      ${PROF().brief.map(k => parts[k]).join('')}
      <div class="brief-foot"><button class="btn small" id="brief-read">${icon('check', 13)}${esc(t('br_mark'))}</button><span class="hint">${esc(t('br_device'))}</span></div>`;
  }
  function bindBrief() {
    const el = $('#brief'); if (!el) return;
    el.addEventListener('click', ev => {
      const m = ev.target.closest('[data-mode]'); if (m && !m.disabled) { BRIEF.mode = m.dataset.mode; renderBrief(); return; }
      const aj = ev.target.closest('[data-aj]'); if (aj) { ajH = +aj.dataset.aj; renderBrief(); return; }
      if (ev.target.closest('a')) return;
      if (ev.target.closest('#brief-read')) {
        BRIEF.ref = briefSnapshot(); BRIEF.mode = 'visit';
        try { sessionStorage.setItem(BRIEF_KEY, JSON.stringify(BRIEF.ref)); } catch (e) { /* navigation privée */ }
        store.set(BRIEF_KEY, BRIEF.ref); renderBrief(); renderTabs(); return;
      }
      const li = ev.target.closest('.alert'); if (li) { HUB.openEvent(li.dataset.id); closePanelMobile(); return; }
      const c = ev.target.closest('[data-iso]'); if (c) { HUB.openCountry(c.dataset.iso); closePanelMobile(); }
    });
  }

  const SPACES = { veille: ['brief', 'alerts', 'ongoing', 'news'], pays: ['countries', 'agenda', 'reports'], sites: ['sites'], anticipation: ['trends', 'analytics'], prestataires: ['providers'] };
  const SPACE_ICON = { veille: 'siren', pays: 'globe', sites: 'building-2', anticipation: 'radar', prestataires: 'handshake' };
  const TAB_ICON = { brief: 'sun', alerts: 'siren', ongoing: 'radio-tower', countries: 'globe', news: 'newspaper', sites: 'building-2', buddy: 'message-circle', agenda: 'calendar', reports: 'book-open-text', trends: 'trending-up', ew: 'radar', analytics: 'chart-column', air: 'plane', sea: 'ship', providers: 'handshake' };
  const spaceOf = tab => Object.keys(SPACES).find(k => SPACES[k].includes(tab)) || 'veille';
  const lastTab = store.get('vs-lasttab', {});
  /* v0.154 : « Effacer les notifications » de l'espace Veille. On garde les clés des éléments déjà comptés (navigateur
     seulement) ; la pastille ne compte plus que ce qui est apparu depuis. */
  let notifSeen = new Set(store.get('vs-notif-seen', []));
  function veilleKeys(tab) {
    if (tab === 'brief') {
      if (!BRIEF.ref) return [];
      const b = briefData();
      return [...b.near.map(e => 'n:' + e.id), ...b.changes.map(c => 'c:' + c.iso + ':' + c.items.map(x => x.text).join('|')),
        ...b.serious.map(e => 's:' + e.id), ...HOT.filter(h => b.follow.has(h.iso)).map(h => 'h:' + h.iso + ':' + (h.value != null ? h.value : ''))];
    }
    if (tab === 'ongoing') return EVENTS.filter(e => isOngoing(e) && !hiddenByReliable(e)).map(e => 'o:' + e.id);
    // v0.164 : la pastille « Mes analyses » (événements près des sites) se remet aussi à zéro
    if (tab === 'sites') return EVENTS.filter(e => inWindow(e) && e._near.length && e.severity >= 2 && !hiddenByReliable(e)).map(e => 'p:' + e.id);
    return [];
  }
  function clearNotifs() {
    const keys = [...veilleKeys('brief'), ...veilleKeys('ongoing'), ...veilleKeys('sites')];
    notifSeen = new Set(keys.slice(-3000)); store.set('vs-notif-seen', [...notifSeen]);
    renderTabs(); toast(t('notif_cleared'));
  }
  function tabBadge(tab) {
    if (tab === 'brief' || tab === 'ongoing' || tab === 'sites') return veilleKeys(tab).filter(k => !notifSeen.has(k)).length;
    return 0;
  }
  function setCollapsed(on) {
    const app = $('#app'); if (app.classList.contains('panel-collapsed') === on) return;
    app.classList.toggle('panel-collapsed', on);
    $$('.tabs button[data-space]').forEach(b => b.setAttribute('aria-expanded', String(!on)));
    setTimeout(() => map.invalidateSize(), 220);
  }
  function gotoSpace(sp) { state.tab = lastTab[sp] && SPACES[sp].includes(lastTab[sp]) ? lastTab[sp] : SPACES[sp][0]; renderTabs(); }
  function renderMorePop() {
    const pop = $('#more-pop'); if (!pop) return;
    const extra = Object.keys(SPACES).filter(k => !PROF().spaces.includes(k));
    pop.innerHTML = (extra.length ? `<div class="mp-h">${esc(t('mp_spaces'))}</div>${extra.map(k => `<button class="mp-sp" data-more-space="${k}">${icon(SPACE_ICON[k], 16)}<span>${esc(t('sp_' + k))}</span></button>`).join('')}` : '')
      + `<div class="mp-h">${esc(t('mp_profile'))}</div>${Object.keys(PROFILES_UI).map(k => `<button class="mp-prof" data-profile="${k}" aria-pressed="${k === state.profile}"><strong>${esc(t('prof')[k])}</strong><span>${esc(t('prof_d')[k])}</span></button>`).join('')}`;
  }
  function toggleMorePop(on) {
    const pop = $('#more-pop'), btn = $('#rail-more'); if (!pop || !btn) return;
    on = on == null ? pop.hidden : on;
    if (on) { renderMorePop(); pop.hidden = false; const r = btn.getBoundingClientRect();
      pop.style.left = (r.right + 8) + 'px'; pop.style.top = Math.max(8, Math.min(r.top, innerHeight - pop.offsetHeight - 8)) + 'px'; }
    else pop.hidden = true;
    btn.setAttribute('aria-expanded', String(on));
  }
  function setProfile(k) {
    if (!PROFILES_UI[k]) return;
    state.profile = k; store.set('vs-profile', k);
    const P = PROF();
    if (P.layer && P.layer !== state.countryLayer) { state.countryLayer = P.layer; const sel = $('#country-layer'); if (sel) sel.value = P.layer; persist(); refreshRiskStyle(); renderLegend(); }
    if (P.start) state.tab = P.start;
    state.cats = new Set(P.cats ? P.cats.filter(c => TAX.categories[c]) : Object.keys(TAX.categories));   // v0.177 : un métier filtre ses risques ; les autres profils rétablissent tout
    refresh(); renderTabs(); renderBrief(); toast(t('prof_set', t('prof')[k]));
  }
  function renderTabs() {
    if (!Object.values(SPACES).flat().includes(state.tab)) state.tab = 'alerts';
    if (renderTabs.ready) setCollapsed(false); renderTabs.ready = true;   // ouverture d'un onglet par le code : panneau visible
    const sp = spaceOf(state.tab);
    lastTab[sp] = state.tab; store.set('vs-lasttab', lastTab);
    const vis = PROF().spaces;
    $$('.tabs button[data-space]').forEach(b => {
      const k = b.dataset.space, n = SPACES[k].reduce((a, x) => a + tabBadge(x), 0), i = vis.indexOf(k);
      b.hidden = i < 0 && k !== sp; b.style.order = i < 0 ? 50 : i;   // v0.87 : espace hors profil, visible tant qu'il est ouvert
      b.setAttribute('aria-selected', String(k === sp));
      b.innerHTML = icon(SPACE_ICON[k], 20) + `<span>${esc(t('sp_' + k))}</span>` + (n ? `<span class="badge">${n}</span>` : '');
    });
    const rm = $('#rail-more');
    if (rm) { rm.style.order = 60; rm.innerHTML = icon('list', 20) + `<span>${esc(t('m_more'))}</span>`; }
    $('#subtabs').innerHTML = SPACES[sp].map(k => { const n = tabBadge(k);
      return `<button role="tab" data-tab="${k}" aria-selected="${k === state.tab}">${icon(TAB_ICON[k], 15)}${esc(k === 'analytics' ? t('analytics') : t('tab_' + k))}${n ? `<span class="badge">${n}</span>` : ''}</button>`; }).join('');
    // v0.165 : « Effacer les notifications » flotte en bas à gauche de la carte, au-dessus de la légende (demande de
    // Stef du 21/12 : dans les onglets, il chevauchait « En cours » et « Fil ») ; visible dès qu'une pastille compte
    { const total = Object.values(SPACES).flat().reduce((a, k) => a + tabBadge(k), 0), b = $('#notif-clear');
      if (b) { b.hidden = !total; b.innerHTML = `${icon('check-check', 15)}<span>${esc(t('notif_clear'))}</span><span class="badge">${total}</span>`;
        b.title = t('notif_clear_t'); b.setAttribute('aria-label', t('notif_clear') + ' (' + total + ')'); } }
    $$('.tab-body').forEach(s => { s.hidden = s.dataset.body !== state.tab; });
    if (state.tab === 'brief') renderBrief();
    avisBanner();
    if (state.tab === 'agenda') renderAgenda();
    if (state.tab === 'reports') renderReports();
    if (state.tab === 'providers') renderProvidersTab();
    if (state.tab === 'analytics') renderAnalyticsIntro();
    if (window.AngorFS) { if (state.tab === 'trends' && !window.AngorFS.active) { window.AngorFS.open(state.fsView); state.fsView = null; } else if (state.tab !== 'trends' && window.AngorFS.active) window.AngorFS.close(); }
    renderMobileNav();
  }
  /* v0.77 : l'onglet « Trafic » (aérien et maritime) est retiré : fenêtres vers des services tiers sans licence de
     données, peu utiles aux plateaux et aux PME. Les avis officiels aériens et maritimes (EASA, MARAD, ReCAAP) restent
     dans la fiche pays et le Travel buddy. */

  function renderAnalyticsIntro() {
    $('#analytics-intro').innerHTML = `<div class="analytics-intro"><p class="hint">${esc(t('an_intro'))}</p>
      <button class="btn primary" id="open-analytics">${icon('chart-column', 15)}${esc(t('an_open'))}</button></div>`;
    $('#open-analytics').onclick = () => { if (!state.analytics) $('#btn-analytics').click(); closePanelMobile(); };
    if (!state.analytics && window.innerWidth > 860) $('#btn-analytics').click();
  }

  function renderSevSummary() {
    const base = EVENTS.filter(baseFilter);
    $('#sev-summary').innerHTML = [4, 3, 2, 1].map(s => {
      const n = base.filter(e => e.severity === s).length;
      return `<button class="sev-tile" data-sev="${s}" aria-pressed="${!!state.sev[s]}"><div class="n">${n}</div><div class="l"><i style="background:${sevColor(s)}"></i>${esc(sevLabel(s))}</div></button>`;
    }).join('');
  }

  function renderFilters() {
    const counts = {};
    EVENTS.filter(inWindow).forEach(e => { counts[e.category] = (counts[e.category] || 0) + 1; });
    const groups = {};
    Object.entries(TAX.categories).forEach(([k, c]) => { (groups[c.group] = groups[c.group] || []).push(k); });
    $('#filter-groups').innerHTML = Object.entries(TAX.groups).map(([g, gl]) => {
      const cats = (groups[g] || []).filter(k => counts[k]);
      if (!cats.length) return '';
      const chips = cats.map(k => `<button class="chip" data-cat="${k}" aria-pressed="${state.cats.has(k)}">${icon(cat(k).icon)}${esc(catLabel(k))} <span class="c">${counts[k]}</span></button>`).join('');
      return `<div><div class="fgroup-title"><span>${esc(gl[state.lang])}</span><span><button data-gall="${g}">${t('all')}</button> · <button data-gnone="${g}">${t('none')}</button></span></div><div class="chips">${chips}</div></div>`;
    }).join('');
    const total = Object.keys(TAX.categories).length;
    $('#filter-count').textContent = state.cats.size < total ? `${state.cats.size}/${total}` : '';
    $('#only-sites').checked = state.onlySites; $('#hide-auto').checked = state.hideAuto;
    $('#only-verified').checked = state.onlyVerified; $('#only-watch').checked = state.onlyWatch;
    const nf = [state.onlyVerified, state.onlyWatch, state.onlySites, state.hideAuto].filter(Boolean).length;
    if (nf) $('#filter-count').textContent = ($('#filter-count').textContent ? $('#filter-count').textContent + ' · ' : '') + '+' + nf;
  }

  function nearLabel(e) {
    if (!e._near.length) return '';
    const n = e._near[0];
    return `<span class="near">${n.site.kind === 'corridor' ? '⟿ ' + esc(t('on_route')) + ' ' : '◉ '}${esc(n.site.name)} · ${Math.round(n.d)} ${t('km')}</span>`;
  }

  /** « Pourquoi c'est important » : la raison la plus utile, en une ligne. */
  function whyLine(e) {
    if (e._near && e._near.length) {
      const n = e._near[0], km = Math.round(n.d);
      return n.site.kind === 'corridor' ? { cls: 'site', icon: 'route', text: t('why_corr', n.site.name, km) } : { cls: 'site', icon: 'building-2', text: t('why_site', n.site.name, km) };
    }
    if (e.verified && e.verified.status !== 'false') return { cls: '', icon: 'badge-check', text: t('why_verified') };
    const ri = e.relu_ia;   // v0.101 : seconde lecture par l'IA des fiches graves non recoupées
    if (ri && ri.doute) return { cls: '', icon: 'circle-help', text: t('why_doubt_ia', loc(ri.motif)) };
    if (ri && ri.gravite_avant && ri.gravite !== ri.gravite_avant) return { cls: '', icon: 'circle-help', text: t('why_relu', ri.gravite_avant, ri.gravite) };
    const cr = CRISIS_OF[e.id];
    if (cr && (cr.events || []).length >= 3) return { cls: '', icon: 'activity', text: cr.status === 'ended' ? t('why_crisis_end', cr.events.length) : cr.updated ? t('why_crisis_upd', cr.events.length, t('cr_st')[cr.status] || '', ago(cr.updated)) : t('why_crisis', cr.events.length) };
    if (state.watch.has(e.country)) return { cls: 'watch', icon: 'star', text: t('why_watch') + (countryName(e.country) ? ' · ' + countryName(e.country) : '') };
    const outlets = new Set((e.sources || []).map(x => x.site || x.name)).size;
    if (outlets >= 2) return { cls: '', icon: 'layers', text: t('why_multi', outlets) };
    if (!isAuto(e) && e.severity >= 2) return { cls: '', icon: 'shield', text: t('why_official') + ' · ' + e.source };
    const r = RISK[e.country];
    if (r && r.level >= 4) return { cls: '', icon: 'triangle-alert', text: t('why_risk', riskLabel(r.level).toLowerCase()) };
    return null;
  }
  function renderReliableChip(list) {
    const el = $('#reliable-chip'); if (!el) return;
    const hidden = state.reliable ? EVENTS.filter(e => inWindow(e) && state.cats.has(e.category) && hiddenByReliable(e)).length : 0;
    el.className = 'reliable-chip' + (state.reliable ? ' on' : '');
    el.innerHTML = icon(state.reliable ? 'shield-check' : 'shield', 14) + `<span>${esc(state.reliable ? t('rel_on', hidden) : t('rel_off'))}</span>`;
    el.title = t('rel_title'); el.setAttribute('aria-pressed', String(state.reliable));
  }
  function alertItem(e, child) {
    const place = loc(e.place) || countryName(e.country) || t('at_sea');
    const why = whyLine(e);
    return `<li class="alert${child ? ' sit-child' : ''}${state.selected === e.id ? ' active' : ''}${e._false ? ' is-false' : ''}" data-id="${esc(e.id)}" title="${esc(sourceLabel(e))}">
        <span class="stripe" style="background:${sevColor(e.severity)}"></span>
        <span class="ico" style="background:${sevColor(e.severity)}">${icon(cat(e.category).icon)}</span>
        <div><div class="t">${ttl(e)}</div>
          ${why ? `<div class="why ${why.cls}">${icon(why.icon, 13)}<span>${esc(why.text)}</span></div>` : ''}
          <div class="m">${(x => x ? `<span class="toll-chip">${esc(x)}</span>` : '')(AngorFacts.chip(e, state.lang === 'en'))}<span>${esc(catLabel(e.category))}</span><span>${esc(place)}</span><span>${esc(when(e))}</span><span class="rel">${e.verified && e.verified.status !== 'false' ? HUB.verBadge(e) : HUB.admBadge(e)}</span></div></div></li>`;
  }
  function sitLine(g) {
    const places = [...new Set(g.items.map(e => loc(e.place) || countryName(e.country)).filter(Boolean))];
    const span = Math.max(1, Math.round((Math.max(...g.items.map(e => e._t)) - Math.min(...g.items.map(e => e._t))) / 3600e3));
    const open = state.openSits.has(g.id);
    return `<li class="sit-bar"><button type="button" class="sit-toggle" data-sit="${esc(g.id)}" aria-expanded="${open}">${icon('layers', 13)}<span>${esc(t('sit_line', g.items.length - 1, places.slice(0, 3).join(', ') + (places.length > 3 ? '…' : ''), span))}</span><span class="chev">${open ? '▴' : '▾'}</span></button></li>`;
  }
  function renderAlerts(list) {
    renderReliableChip(list);
    const all = sorted(list);
    const groups = state.groupSits && !state.crisisFocus ? situations(list) : all.map(e => ({ id: 'sit-' + e.id, lead: e, items: [e] }));
    const multi = groups.filter(g => g.items.length > 1).length;
    $('#alerts-count').textContent = multi ? t('n_alerts_sit', all.length, groups.length) : t('n_alerts', all.length);
    const fc = state.crisisFocus && CRISES.find(c => c.id === state.crisisFocus);
    $('#focus-bar').hidden = !fc;
    if (fc) $('#focus-bar').innerHTML = `${icon('activity', 14)}<span>${esc(t('chrono_focus', crisisTitle(fc)))}</span><button class="btn small" id="focus-exit">${esc(t('chrono_exit'))}</button>`;
    if (!all.length) { $('#alert-list').innerHTML = `<li class="empty">${t('no_alerts')}</li>`; return; }
    const shown = groups.slice(0, state.limit);
    $('#alert-list').innerHTML = shown.map(g => alertItem(g.lead) + (g.items.length > 1 ? sitLine(g) + (state.openSits.has(g.id) ? g.items.slice(1).map(e => alertItem(e, true)).join('') : '') : '')).join('')
      + (groups.length > shown.length ? `<li><button class="more" id="more">${t('show_more', Math.min(60, groups.length - shown.length))}</button></li>` : '');
  }

  function renderMap(list) {
    cluster.clearLayers();
    Object.keys(markers).forEach(k => delete markers[k]);
    const ms = list.map(e => {
      const m = L.marker([e.lat, e.lon], { icon: markerIcon(e, e.id === state.selected), sev: e.severity, cat: e.category, eid: e.id, riseOnHover: true, zIndexOffset: e.severity * 100 });
      m.bindTooltip(`<strong>${esc(evT(e))}</strong><br>${esc(sevLabel(e.severity))} · ${esc(when(e))} · ${esc(sourceLabel(e))}`, { className: 'vs-tip', direction: 'top', offset: [0, -14] });
      m.on('click', () => { if (HUB.GUEST.on) { m.closeTooltip(); guestPopup(e); } else HUB.openEvent(e.id, false); });
      markers[e.id] = m;
      return m;
    });
    cluster.addLayers(ms);
    renderSiteLayer();
  }

  /** Bande de vigilance d'un trajet : rectangles par segment + disques aux étapes (approximation à l'écran). */
  function corridorShapes(c) {
    const b = c.radius_km || 25, pts = c.points, out = [];
    const style = { stroke: false, fillColor: cssVar('--accent'), fillOpacity: 0.07, interactive: false };
    pts.forEach(p => out.push(L.circle(p, { ...style, radius: b * 1000 })));
    for (let i = 0; i < pts.length - 1; i++) {
      const [a, z] = [pts[i], pts[i + 1]];
      const k = Math.cos((a[0] + z[0]) / 2 * Math.PI / 180);
      const dx = (z[1] - a[1]) * 111.32 * k, dy = (z[0] - a[0]) * 110.57, len = Math.hypot(dx, dy) || 1;
      const ox = -dy / len * b / (111.32 * k), oy = dx / len * b / 110.57;
      out.push(L.polygon([[a[0] + oy, a[1] + ox], [z[0] + oy, z[1] + ox], [z[0] - oy, z[1] - ox], [a[0] - oy, a[1] - ox]], style));
    }
    out.push(L.polyline(pts, { color: cssVar('--accent'), weight: 2.5, dashArray: '6 5' })
      .bindTooltip(`<strong>${esc(c.name)}</strong><br>${esc(t('cor_km', routeLength(pts)))} · ± ${b} ${t('km')}`, { className: 'vs-tip', sticky: true }));
    return out;
  }
  function renderSiteLayer() {
    sitesLayer.clearLayers();
    allCorridors().forEach(c => corridorShapes(c).forEach(l => l.addTo(sitesLayer)));
    if (state.drawing && state.drawing.length) L.polyline(state.drawing, { color: cssVar('--accent'), weight: 3 }).addTo(sitesLayer);
    allSites().forEach(s => {
      const poi = s.kind === 'poi';
      L.circle([s.lat, s.lon], { radius: (s.radius_km || 50) * 1000, color: poi ? cssVar('--sev2') : cssVar('--accent'), weight: 1.2, dashArray: poi ? '2 5' : '4 4', fillOpacity: 0.05, interactive: false }).addTo(sitesLayer);
      L.marker([s.lat, s.lon], { icon: L.divIcon({ className: '', iconSize: [22, 22], html: `<div class="site-mk${poi ? ' poi' : ''}">${icon(poi ? 'crosshair' : 'building-2')}</div>` }), zIndexOffset: 1000 })
        .bindTooltip(`<strong>${esc(s.name)}</strong><br>${poi ? esc(t('poi_badge')) + ' · ' : ''}${t('radius')} ${s.radius_km || 50} ${t('km')}${poi ? '<br>' + esc(poiTypes(s)) : ''}`, { className: 'vs-tip', direction: 'top', offset: [0, -12] })
        .addTo(sitesLayer);
    });
  }

  function renderCountries() {
    const q = state.countryFilter.toLowerCase();
    const pv = iso => (PULSE[iso] || {}).value ?? 101, pd = iso => (PULSE[iso] || {}).d7 ?? 0;
    const rows = Object.entries(RISK)
      .map(([iso, r]) => ({ iso, r, name: countryName(iso) || iso }))
      .filter(x => (!q || x.name.toLowerCase().includes(q)) && (!state.countryWatch || state.watch.has(x.iso)))
      .sort(state.countrySort === 'trend' ? (a, b) => pd(a.iso) - pd(b.iso) || b.r.level - a.r.level || pv(a.iso) - pv(b.iso)
        : (a, b) => b.r.level - a.r.level || b.r.score - a.r.score || a.name.localeCompare(b.name));
    $('#country-watch').setAttribute('aria-pressed', String(!!state.countryWatch));
    $('#country-watch').innerHTML = icon('star', 13) + `${esc(t('watch_filter'))} <span class="c">${state.watch.size}</span>`;
    $('#watch-copy').hidden = !state.watch.size; $('#watch-copy').innerHTML = icon('clipboard-check', 13) + esc(t('watch_copy'));
    const cov = coverageMap();
    $('#country-list').innerHTML = rows.length ? rows.map(x => {
      const c = x.r.counts || {};
      // niveau du pays entier, puis celui des zones les plus sensibles s'il est plus élevé (« FR 2/4 (4*) ») (v0.31)
      const adv = Object.entries(x.r.advisories || {}).map(([src, a]) => { const b = a.base != null ? a.base : a.level;
        return `${esc(src.split(' ')[0])} ${b}/${a.scale || 4}${a.max > b ? ` (${a.max}*)` : ''}`; }).join(' · ');
      // v0.204 : une ligne lisible ; le détail par pays émetteur reste au survol et dans la fiche
      const av = Object.values(x.r.advisories || {}), lv = av.map(a => (a.max || a.level || 0)), sc = av.length && av.every(a => (a.scale || 4) === 4);
      const advLine = !av.length ? '' : sc ? t('adv_line', Math.min(...lv), Math.max(...lv), av.length) : t('adv_n', av.length);
      const n = (c.security || 0) + (c.hazards || 0);
      return `<li class="country-row" data-iso="${x.iso}"><span class="lvl" style="background:${riskColor(x.r.level)}">${x.r.level}</span>
        <div><div class="n">${flagImg(x.iso)}${esc(x.name)}${state.watch.has(x.iso) ? `<span class="star-mini">${icon('star', 11)}</span>` : ''}${cov[x.iso] && cov[x.iso].level === 'low' ? ` <span class="cov-low" title="${esc(t('cov_low_tip'))}">${esc(t('cov_low'))}</span>` : ''}</div><div class="s" title="${adv}">${esc(riskLabel(x.r.level))}${advLine ? ` · ${esc(advLine)}` : ''}</div></div>
        <div class="s cr-side">${HUB.hotChip(x.iso)}${HUB.riskTrendChip(x.iso)}${n ? `<div>${esc(t('n_alerts', n))}</div>` : ''}</div></li>`;
    }).join('') : `<li class="empty">${state.countryWatch && !state.watch.size ? t('watch_empty') : t('no_data')}</li>`;
  }

  function renderNews() {
    const q = state.newsFilter.toLowerCase();
    const items = NEWS.filter(n => !q || (n.title + ' ' + n.source + ' ' + countryName(n.country)).toLowerCase().includes(q)).slice(0, 200);
    $('#news-list').innerHTML = items.length ? items.map(n =>
      `<li class="news-item"><a href="${esc(n.url)}" target="_blank" rel="noopener"><div class="t">${ttl(n)}</div>
        <div class="m">${n.severity ? `<i class="dot" style="background:${sevColor(n.severity)}"></i>` : ''}${esc(n.source)} · ${esc(ago(n.date))}${n.event_date ? ' · ' + esc(t('incident_of', dayShort(n.event_date + 'T12:00:00Z'))) : ''}${n.country ? ' · ' + esc(countryName(n.country)) : ''}${n.category ? ' · ' + esc(catLabel(n.category)) : ''}${n.lang ? ' · ' + esc(n.lang.toUpperCase()) : ''}${n.context ? ` <span class="ctx" title="${esc(t('news_ctx_tip'))}">${esc(t('news_ctx'))}</span>` : ''}</div></a></li>`
    ).join('') : `<li class="empty">${t('no_news')}</li>`;
  }

  const poiTypes = s => (s.categories && s.categories.length) ? s.categories.map(catLabel).join(', ') : t('poi_all_types');
  /** Formulaire d'un point d'intérêt : types de risques par groupe (rien coché = tous) et gravité minimale. */
  function poiForm(on) {
    $('#poi-fields').hidden = !on;
    const lab = $('#site-name').previousElementSibling; if (lab) lab.textContent = t(on ? 'poi_name' : 'site_name');
    if (!on) return;
    const groups = {};
    Object.entries(TAX.categories).forEach(([k, c]) => { (groups[c.group] = groups[c.group] || []).push(k); });
    $('#poi-cats').innerHTML = Object.entries(groups).map(([g, ks]) => `<div class="poi-group"><button type="button" class="poi-g" data-poi-group="${esc(g)}">${esc(((TAX.groups || {})[g] || {})[state.lang] || g)}</button>`
      + ks.map(k => `<label class="poi-cat"><input type="checkbox" value="${esc(k)}">${icon(cat(k).icon, 13)}${esc(catLabel(k))}</label>`).join('') + '</div>').join('');
    $('#poi-minsev').innerHTML = [1, 2, 3, 4].map(n => `<option value="${n}"${n === 2 ? ' selected' : ''}>${esc(sevLabel(n))}${n < 4 ? ' +' : ''}</option>`).join('');
    $('#poi-all').textContent = t('poi_all');
  }
  function renderSites() {
    $('#btn-add-site').innerHTML = icon('plus') + esc(t('add_site'));
    $('#btn-export-sites').innerHTML = icon('download') + esc(t('export_sites'));
    $('#btn-import-sites').innerHTML = icon('layers') + esc(t('import_sites'));
    const win = EVENTS.filter(inWindow);
    $('#btn-add-poi').innerHTML = icon('crosshair') + esc(t('add_poi'));
    $('#site-list').innerHTML = allSites().map(s => {
      const hits = win.filter(e => e._near.some(n => n.site.key === s.key));
      const max = hits.length ? Math.max(...hits.map(e => e.severity)) : 0, poi = s.kind === 'poi';
      return `<li class="site-row${poi ? ' poi-row' : ''}" data-lat="${s.lat}" data-lon="${s.lon}">
        <div class="h"><span class="n">${poi ? icon('crosshair', 14) + ' ' : ''}${esc(s.name)}</span>${s.origin === 'local' ? `<button class="del" data-del="${s.key}" title="${t('delete')}">${icon('trash-2')}</button>` : ''}</div>
        <div class="s">${poi ? esc(t('poi_badge')) + ' · ' : ''}${t('radius')} ${s.radius_km || 50} ${t('km')} · ${s.origin === 'config' ? t('site_config') : t('site_local')}</div>
        ${poi ? `<div class="s">${esc(poiTypes(s))}${(s.min_severity || 1) > 1 ? ' · ≥ ' + esc(sevLabel(s.min_severity)) : ''}</div>` : ''}
        <div class="hits" style="color:${max ? sevColor(max) : 'var(--muted)'}">${t('hits', hits.length)}</div></li>`;
    }).join('');
    $('#btn-add-corridor').innerHTML = icon('plus') + esc(t('add_corridor'));
    const cors = allCorridors();
    $('#corridor-list').innerHTML = cors.map(c => {
      const hits = win.filter(e => e._near.some(n => n.site.key === c.key));
      const max = hits.length ? Math.max(...hits.map(e => e.severity)) : 0;
      return `<li class="site-row corridor-row" data-cor="${c.key}">
        <div class="h"><span class="n">⟿ ${esc(c.name)}</span>${c.origin === 'local' ? `<button class="del" data-cdel="${c.key}" title="${t('delete')}">${icon('trash-2')}</button>` : ''}</div>
        <div class="s">${esc(t('cor_km', routeLength(c.points)))} · ± ${c.radius_km} ${t('km')} · ${c.origin === 'config' ? t('site_config') : t('site_local')}</div>
        <div class="hits" style="color:${max ? sevColor(max) : 'var(--muted)'}">${t('cor_hits', hits.length)}</div></li>`;
    }).join('') || `<li class="hint">${esc(t('cor_hint'))}</li>`;
  }

  function renderLegend() {
    const open = state.legendOpen;
    $('#legend').classList.toggle('collapsed', !open);
    $('#legend').innerHTML = `<button class="legend-toggle" id="legend-toggle" type="button" aria-expanded="${open}">${esc(t('legend'))}<span class="chev">${icon('chevron-down', 14)}</span></button>` + (open ? `
      <div><div class="card-title">${t('legend_sev')}</div><div class="row">${[1, 2, 3, 4].map(s => `<span class="k"><i class="sw" style="background:${sevColor(s)}"></i>${esc(sevLabel(s))}</span>`).join('')}</div></div>
      ${MIN_SOURCES[state.countryLayer] ? `<div><div class="card-title">${esc(t('cl_' + state.countryLayer))}</div><div class="row">${[1, 2, 3, 4].map(l => `<span class="k"><i class="sq" style="background:${MIN_COLORS[l]}"></i>${esc((state.countryLayer === 'us' ? t('us_levels') : t('min_levels'))[l])}</span>`).join('')}</div>${state.countryLayer === 'us' ? '' : `<div class="legend-note">${t('zones_note')}</div>`}</div>`
        : state.countryLayer === 'pulse' ? `<div><div class="card-title">${t('legend_pulse')}</div><div class="row">${[10, 35, 55, 72, 90].map(v => `<span class="k"><i class="sq" style="background:${pulseColor(v)}"></i>${esc(pulseLabel(v))}</span>`).join('')}</div></div>`
        : state.countryLayer === 'risk' ? `<div><div class="card-title">${t('legend_risk')}</div><div class="row">${[1, 2, 3, 4, 5].map(l => `<span class="k"><i class="sq" style="background:${riskColor(l)}"></i>${esc(riskLabel(l))}</span>`).join('')}</div></div>` : ''}
      <div class="legend-note">${t('legend_auto')}</div>` : '');
  }

  function renderHealth() {
    const el = $('#health');
    if (!D) { el.hidden = true; return; }
    const active = STATUS.filter(s => !s.paused);
    const ok = active.filter(s => s.ok).length;
    const ageH = (Date.now() - Date.parse(D.generated)) / 3600e3;
    el.className = 'health' + (ok < active.length ? ' warn' : '') + (ageH > 3 || ok === 0 ? ' bad' : '');
    const cov = D.coverage;
    el.title = cov ? `${ok}/${active.length} flux OK` : '';
    el.innerHTML = `<span class="dot"></span><span>${cov ? t('sources_total', cov.total) : t('sources_ok', ok, STATUS.length)}</span><span class="lbl">· ${ageH > 3 ? t('stale') : t('updated')} ${esc(ago(D.generated))}</span>`;
  }

  return { PROF, PROFILES_UI, SPACES, SPACE_ICON, TAB_ICON, bindBrief, clearNotifs, gotoSpace, poiForm, renderAlerts, renderBrief, renderCountries, renderFilters,
    renderHealth, renderLegend, renderMap, renderNews, renderSevSummary, renderSiteLayer, renderSites, renderTabs, setCollapsed, setProfile, spaceOf,
    tabBadge, toggleMorePop };
};
