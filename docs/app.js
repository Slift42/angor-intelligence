/* Angor Intelligence – application cartographique (Leaflet, sans framework)
   Démarre quand les données sont chargées (docs/vault.js : fichiers publics, ou coffre Supabase pour les comptes validés). */
(window.AngorVault ? window.AngorVault.ready : f => f())(function () {
  'use strict';

  /* Ce que les modules app-*.js reçoivent (v0.229) : un accès, lu au moment de l'usage, à l'état et aux fonctions de ce fichier.
     Un nom ajouté dans un module et défini ici doit y figurer (tests/test_app_modules_v0229.py le vérifie). */
  const PARTS = {}, HUB = {
    get $() { return $; }, get $$() { return $$; }, get ACC() { return ACC; }, get AI_URL() { return AI_URL; },
    get CITY_INDEX() { return PARTS.buddy.CITY_INDEX; }, set CITY_INDEX(v) { PARTS.buddy.CITY_INDEX = v; }, get COUNTRIES() { return COUNTRIES; },
    get CRISES() { return CRISES; }, get CRISIS_OF() { return CRISIS_OF; }, get D() { return D; }, get EVENTS() { return EVENTS; },
    get GROUP_COLORS() { return GROUP_COLORS; }, get GUEST() { return GUEST; }, get HIDX() { return HIDX; }, get HIST_UNTIL() { return HIST_UNTIL; },
    get HOT() { return HOT; }, get HOT_OF() { return HOT_OF; }, get LOCAL_V() { return LOCAL_V; }, get MIN_COLORS() { return MIN_COLORS; },
    get MIN_SOURCES() { return MIN_SOURCES; }, get MUSLIM() { return MUSLIM; }, get NEWS() { return NEWS; }, get PARAMS() { return PARAMS; },
    get PROFILES_UI() { return PROFILES_UI; }, get PULSE() { return PULSE; }, get RISK() { return RISK; }, get STATUS() { return STATUS; },
    get TAX() { return TAX; }, get TR() { return TR; }, get admBadge() { return admBadge; }, get admText() { return admText; },
    get agTitle() { return agTitle; }, get agendaItems() { return agendaItems; }, get ago() { return ago; }, get aiCall() { return aiCall; },
    get allCorridors() { return allCorridors; }, get allSites() { return allSites; }, get analystPanel() { return analystPanel; },
    get analyticsPool() { return analyticsPool; }, get applyGuest() { return applyGuest; }, get baseFilter() { return baseFilter; },
    get buddy() { return buddy; }, get buddyExtras() { return buddyExtras; }, get cat() { return cat; }, get catLabel() { return catLabel; },
    get citiesSection() { return citiesSection; }, get cityPoint() { return cityPoint; }, get closePanelMobile() { return closePanelMobile; },
    get cluster() { return cluster; }, get collect() { return collect; }, get computeProximity() { return computeProximity; },
    get contextText() { return contextText; }, get countryAtPoint() { return countryAtPoint; }, get countryFacts() { return countryFacts; },
    get countryName() { return countryName; }, get countryProps() { return countryProps; }, get coverageMap() { return coverageMap; },
    get crLastUpd() { return crLastUpd; }, get crUpd() { return crUpd; }, get crisisTitle() { return crisisTitle; }, get cssVar() { return cssVar; },
    get dayShort() { return dayShort; }, get describe() { return describe; }, get ensureBuddyData() { return ensureBuddyData; },
    get ensureCalendar() { return ensureCalendar; }, get ensureDetail() { return ensureDetail; }, get ensureHistory() { return ensureHistory; },
    get ensureOlder() { return ensureOlder; }, get ensureOlderP() { return ensureOlderP; }, get ensureProviders() { return ensureProviders; },
    get ensureReports() { return ensureReports; }, get esc() { return esc; }, get evT() { return evT; }, get expandable() { return expandable; },
    get flagImg() { return flagImg; }, get fmtDate() { return fmtDate; }, get fmtDay() { return fmtDay; }, get fmtUTC() { return fmtUTC; },
    get gngAi() { return gngAi; }, get googleTr() { return googleTr; }, get guestPopup() { return guestPopup; }, get haversine() { return haversine; },
    get hiddenByReliable() { return hiddenByReliable; }, get histYears() { return histYears; }, get hostOf() { return hostOf; },
    get hotChip() { return hotChip; }, get hotSection() { return hotSection; }, get icon() { return icon; }, get inWindow() { return inWindow; },
    get isAuto() { return isAuto; }, get isOngoing() { return isOngoing; }, get lateRep() { return lateRep; }, get li() { return li; },
    get loc() { return loc; }, get map() { return map; }, get markerIcon() { return markerIcon; }, get markers() { return markers; },
    get mdToHtml() { return mdToHtml; }, get minLabel() { return minLabel; }, get minLevel() { return minLevel; },
    get olderPending() { return olderPending; }, get openCountry() { return openCountry; }, get openCrisis() { return openCrisis; },
    get openDrawer() { return openDrawer; }, get openEvent() { return openEvent; }, get openGng() { return openGng; },
    get openQueue() { return openQueue; }, get periodLabel() { return periodLabel; }, get persist() { return persist; },
    get providersSection() { return providersSection; }, get pulseColor() { return pulseColor; }, get pulseLabel() { return pulseLabel; },
    get refresh() { return refresh; }, get refreshRiskStyle() { return refreshRiskStyle; }, get regionName() { return regionName; },
    get renderAgenda() { return renderAgenda; }, get renderAll() { return renderAll; }, get renderBrief() { return renderBrief; },
    get renderBuddy() { return renderBuddy; }, get renderCountries() { return renderCountries; }, get renderMobileNav() { return renderMobileNav; },
    get renderProvidersTab() { return renderProvidersTab; }, get renderReports() { return renderReports; }, get renderTabs() { return renderTabs; },
    get reopenDrawer() { return reopenDrawer; }, get reportsSection() { return reportsSection; }, get riskColor() { return riskColor; },
    get riskLabel() { return riskLabel; }, get riskTrendChip() { return riskTrendChip; }, get routeLength() { return routeLength; },
    get saveCorridor() { return saveCorridor; }, get setMember() { return setMember; }, get sevColor() { return sevColor; },
    get sevLabel() { return sevLabel; }, get sitesLayer() { return sitesLayer; }, get situations() { return situations; }, get sorted() { return sorted; },
    get sourceLabel() { return sourceLabel; }, get srcLangOf() { return srcLangOf; }, get state() { return state; }, get store() { return store; },
    get summaryOf() { return summaryOf; }, get t() { return t; }, get toast() { return toast; }, get trHtml() { return trHtml; },
    get trSupported() { return trSupported; }, get transportSection() { return transportSection; }, get trendChip() { return trendChip; },
    get trendOf() { return trendOf; }, get trendSection() { return trendSection; }, get ttl() { return ttl; },
    get upcomingSection() { return upcomingSection; }, get verBadge() { return verBadge; }, get visible() { return visible; },
    get weekSection() { return weekSection; }, get when() { return when; }, get windowBounds() { return windowBounds; }
  };

  const D = window.VS_DATA || null;
  const COUNTRIES = window.VS_COUNTRIES || { type: 'FeatureCollection', features: [] };
  const ICONS = window.VS_ICONS || {};
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* stockage indisponible */ } }
  };

  /* ------------------------------------------------------------------ textes */
  const I18N = window.AngorTextes;   // docs/app-textes.js

  const FALLBACK_TAX = {
    severity: { 1: { fr: 'Faible', en: 'Low' }, 2: { fr: 'Modérée', en: 'Moderate' }, 3: { fr: 'Élevée', en: 'High' }, 4: { fr: 'Critique', en: 'Critical' } },
    risk_levels: { 1: { fr: 'Minimal', en: 'Minimal' }, 2: { fr: 'Faible', en: 'Low' }, 3: { fr: 'Modéré', en: 'Moderate' }, 4: { fr: 'Élevé', en: 'High' }, 5: { fr: 'Extrême', en: 'Extreme' } },
    groups: {}, categories: {}
  };
  const TAX = (D && D.taxonomy) || FALLBACK_TAX;
  const EVENTS = (D && D.events) || [];
  const RISK = (D && D.countries) || {};
  /* Chargement par période (v0.48) : data.js ne porte que les incidents des 8 derniers jours ; les plus anciens
     (data_older.js) sont chargés à la demande : période élargie, fiche pays, crise, Travel buddy, lien vers un incident. */
  const OLDER = (D && D.older) || null;
  const OLDER_UNTIL = OLDER && OLDER.until ? Date.parse(OLDER.until) : -Infinity;
  let olderStep = OLDER && OLDER.count && !OLDER.merged ? 'todo' : 'done';
  const olderWait = [];
  const olderPending = () => olderStep !== 'done';
  const NEWS = (D && D.news) || [];
  const STATUS = (D && D.status) || [];
  /* Base historique (5 ans) : sommaire chargé au démarrage, années et mois chargés à la demande */
  const HIDX = window.VS_HIST_INDEX || null;
  const HIST_UNTIL = HIDX ? Date.parse(HIDX.until + 'T23:59:59Z') : -Infinity;
  const HIST = [];
  const histYears = new Set();
  const HTAGS = [[], ['auto-detected'], ['multi-source'], ['auto-detected', 'multi-source']];
  const GROUP_COLORS = { security: '#A8322A', political: '#B8862F', natural: '#2F5D62', health: '#7A4E6E', infrastructure: '#5E5A52', diplomatic: '#4E5D7A' };   // v0.151 : charte

  const BASEMAPS = ['detail', 'bright', 'clean', 'realistic', 'satellite', 'topo', 'esri', 'plain'];
  /* ------------------------------------------------------------------ état */
  const state = {
    lang: store.get('vs-lang', (D && D.settings && D.settings.default_lang) || 'fr'),
    theme: store.get('vs-theme', window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'),
    basemap: (b => BASEMAPS.includes(b) ? b : b === 'vector' ? 'clean' : 'detail')(store.get('vs-basemap', 'detail')),
    hours: store.get('vs-hours', 72), range: null, tab: 'alerts', aCountry: '', aGroups: [], aSev: 1, aSource: '', aAuto: true, sort: store.get('vs-sort', null) || 'date', limit: 60,
    groupSits: store.get('vs-group-sit', true), openSits: new Set(),
    sev: store.get('vs-sev', { 1: true, 2: true, 3: true, 4: true }),
    cats: new Set(store.get('vs-cats', Object.keys(TAX.categories))),
    onlySites: false, onlyOngoing: false, hideAuto: store.get('vs-hideauto', false), reliable: store.get('vs-reliable', true),
    selected: null, drawer: null, localSites: store.get('vs-sites', []), picking: false, pick: null,
    countryFilter: '', newsFilter: '', analytics: false,
    legendOpen: store.get('vs-legend', true),
    countryLayer: (v => ['risk', 'meae', 'fcdo', 'us', 'de', 'none'].includes(v) ? v : 'risk')(store.get('vs-clayer', 'risk')),
    onlyVerified: false, onlyWatch: false, countrySort: 'risk', watch: new Set(store.get('vs-watch', [])),
    localCorridors: store.get('vs-corridors', []), drawing: null, crisisFocus: null, chronoAll: false,
    rep: { q: '', geo: '', type: '', theme: '', period: '90', shown: 60 },
    pb: { q: '', iso: '', cat: '', scope: 'all', verified: false, shown: 60 },
    agRange: 30, agScope: 'all', agTypes: new Set(['holiday', 'election', 'religious', 'other']),
    analyst: /[?&]analyste?=1/.test(location.search) || store.get('vs-analyst', false)
  };
  const PULSE = (D && D.pulse) || {};
  // v0.80 : points chauds (veille/hotspots.py) : au moins 3 familles de signaux dans un pays en 48 h
  const HOT = (D && Array.isArray(D.hotspots)) ? D.hotspots : [];
  const HOT_OF = Object.fromEntries(HOT.map(h => [h.iso, h]));
  const CRISES = (D && D.crises) || [];
  const CRISIS_OF = {};
  CRISES.forEach(c => c.events.forEach(id => { if (!CRISIS_OF[id] || CRISIS_OF[id].status !== 'active') CRISIS_OF[id] = c; }));
  const AI_URL = (D && D.settings && (D.settings.ai_url || D.settings.buddy_url)) || '';
  /** Appel au relais IA (Cloudflare Worker) pour une tâche : buddy, gonogo, brief. Lève une erreur si indisponible. */
  async function aiCall(task, q, context, history) {
    if (!AI_URL) throw new Error('no_ai');
    const r = await fetch(AI_URL, { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ task, q: task === 'buddy' ? q : `${q} ${state.lang === 'fr' ? 'Réponds entièrement en français.' : 'Answer entirely in English, even if the context is in French.'}`, lang: state.lang, context: String(context || '').slice(0, 14000), history: history || [] }) });
    const j = await r.json();
    if (!r.ok || !j.answer) throw new Error(j.error || r.status);
    return j.answer;
  }
  /* ------------------------------------------------------------------ liens partageables (paramètres d'URL) */
  const PARAMS = new URLSearchParams(location.search);
  (function applyParams() {
    const P = PARAMS;
    if (P.has('h')) { const h = P.get('h'); state.hours = h === 'all' ? 'all' : (+h || state.hours); }
    if (P.get('from') && P.get('to')) state.range = { from: P.get('from'), to: P.get('to') };
    if (P.has('sev')) { const v = P.get('sev'); state.sev = { 1: v.includes('1'), 2: v.includes('2'), 3: v.includes('3'), 4: v.includes('4') }; }
    if (P.has('cats')) { const c = P.get('cats').split(',').filter(k => TAX.categories[k]); if (c.length) state.cats = new Set(c); }
    if (P.has('auto')) state.hideAuto = P.get('auto') === '0';
    if (P.has('fiable')) state.reliable = P.get('fiable') !== '0';
    if (P.get('verified') === '1') state.onlyVerified = true;
    if (P.get('watch') === '1') state.onlyWatch = true;
    if (P.has('watchlist')) P.get('watchlist').split(',').filter(x => /^[A-Z]{2}$/.test(x)).forEach(x => state.watch.add(x));
    if (['risk', 'meae', 'fcdo', 'us', 'de', 'none'].includes(P.get('layer'))) state.countryLayer = P.get('layer');
    if (BASEMAPS.includes(P.get('base'))) state.basemap = P.get('base');
    if (['fr', 'en'].includes(P.get('lang'))) state.lang = P.get('lang');
    if (['brief', 'alerts', 'ongoing', 'countries', 'news', 'sites', 'agenda', 'reports', 'trends', 'ew', 'providers'].includes(P.get('tab'))) state.tab = P.get('tab');
    if (P.get('tab') === 'buddy') state.buddyOpen = true;   // v0.67 : le Travel buddy est une bulle de discussion sur la carte
    if (state.tab === 'ew') { state.tab = 'trends'; state.fsView = 'ew'; }   // v0.27 : l'alerte précoce est le niveau « subdivisions » des tendances
    if (P.get('focus')) state.crisisFocus = P.get('focus');
    if (P.get('analyste') === '0') state.analyst = false;
    try { localStorage.setItem('vs-analyst', JSON.stringify(state.analyst)); } catch (e) { /* stockage indisponible */ }
  })();

  const $ = s => document.querySelector(s);
  const $$ = s => Array.from(document.querySelectorAll(s));
  const t = (k, ...a) => { const v = I18N[state.lang][k]; return typeof v === 'function' ? v(...a) : (v ?? k); };
  const helpPage = () => (state.lang === 'en' ? 'help.html' : 'aide.html');   // aide en anglais générée (v0.29)
  // v0.174 : image introuvable (drapeau, carte officielle) retirée ; gestionnaire unique, les pages interdisent les scripts en ligne
  document.addEventListener('error', e => { const i = e.target; if (i.matches && i.matches('img.flag, img[data-fig]')) (i.hasAttribute('data-fig') ? i.parentNode : i).remove(); }, true);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const icon = (n, size) => `<svg viewBox="0 0 24 24"${size ? ` width="${size}" height="${size}"` : ''} fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[n] || ICONS['circle-alert'] || ''}</svg>`;
  const cssVar = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const sevColor = s => cssVar('--sev' + s);
  const riskColor = l => cssVar('--risk' + (l || 0));
  const cat = c => TAX.categories[c] || { icon: 'circle-alert', fr: c, en: c, group: 'natural' };
  const catLabel = c => cat(c)[state.lang];
  const sevLabel = s => (TAX.severity[s] || {})[state.lang] || s;
  const riskLabel = l => (TAX.risk_levels[l] || {})[state.lang] || '—';
  const isAuto = e => (e.tags || []).includes('auto-detected') && !e.verified;
  const hostOf = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return ''; } };

  const countryProps = {};
  COUNTRIES.features.forEach(f => { countryProps[f.properties.iso2] = f.properties; });
  const countryName = iso => iso && countryProps[iso] ? countryProps[iso]['name_' + state.lang] : '';
  const pulseColor = v => state.theme === 'dark' ? (v < 25 ? '#E5544A' : v < 45 ? '#E8813C' : v < 65 ? '#E6B84E' : v < 80 ? '#B9BE5A' : '#5FAE8C')
    : (v < 25 ? '#8E1F1F' : v < 45 ? '#C66A28' : v < 65 ? '#B8862F' : v < 80 ? '#7E8C3A' : '#3C7A57');   // v0.151 : charte
  const pulseLabel = v => t('pulse_scale')[v < 25 ? 0 : v < 45 ? 1 : v < 65 ? 2 : v < 80 ? 3 : 4];
  const flagImg = (iso, w = 20) => iso && iso.length === 2 ? `<img class="flag" src="vendor/flags/${iso.toLowerCase()}.svg" width="${w}" alt="" loading="lazy">` : '';
  /* Couverture des sources : incidents sûreté des 30 derniers jours comparés à la moyenne mensuelle
     de la base historique (12 derniers mois). Indicatif : signale les zones probablement sous-couvertes. */
  const SEC_CATS = new Set(['armed_conflict', 'attack', 'terrorism', 'crime', 'unrest', 'political']);
  function coverageMap() {
    const base = (HIDX && HIDX.baseline_month) || {};
    const since = Date.now() - 30 * 864e5, live = {};
    EVENTS.forEach(e => { if (!e.hist && e.country && e._t >= since && SEC_CATS.has(e.category)) live[e.country] = (live[e.country] || 0) + 1; });
    if (olderPending()) Object.entries(OLDER.sec_by_country || {}).forEach(([iso, n]) => { live[iso] = (live[iso] || 0) + n; });
    const out = {};
    Object.entries(base).forEach(([iso, b]) => {
      if (b < 15) return;
      const ratio = (live[iso] || 0) / b;
      out[iso] = { ratio, live: live[iso] || 0, base: b, level: ratio < 0.2 ? 'low' : ratio < 0.5 ? 'partial' : 'good' };
    });
    return out;
  }

  /* v0.185 : tout texte venu des données passe par ici : traduction du robot (docs/data/tr), sinon texte d'origine */
  const loc = x => (window.AngorLoc ? window.AngorLoc(x, state.lang) : x || '');
  const evT = e => (state.lang === 'fr' ? e.title_fr : e.title_en) || loc(e.title);
  /** Description lisible (liste) : résumé IA dans la langue choisie, chapeau de la source, titre d'article. */
  function describe(e) {
    const fr = state.lang === 'fr';
    let s = (fr ? e.summary_fr : e.summary_en) || (e.summary && !/^(Auto-detected|Detected in)/.test(e.summary) ? e.summary : '');
    // v0.210 : un chapeau resté dans une autre langue que celle de l'écran n'est pas affiché
    const mine = x => { const y = loc(x); return y !== x || !e.lang || e.lang === state.lang ? y : ''; };
    if (!s && e.snippet) s = mine(e.snippet);
    if (!s && e.headline && e.headline !== e.title) s = mine(e.headline);
    return s || '';
  }
  /** Bouton « Lire la suite » sous un texte coupé à quatre lignes (v0.212) ; absent si tout tient. */
  function expandable(p, b) {
    if (!p || !b) return;
    b.hidden = p.scrollHeight <= p.clientHeight + 2;
    b.onclick = () => { const on = p.classList.toggle('open'); b.setAttribute('aria-expanded', on); b.textContent = t(on ? 'sum_less' : 'sum_more'); };
  }
  /** Résumé de 2 à 4 lignes pour la fiche : { text, kind } (kind = ai | source | auto). */
  function summaryOf(e) {
    const s = describe(e);
    const ai = (e.tags || []).includes('ai') && (e.summary_fr || (e.summary && !/^(Auto-detected|Detected in)/.test(e.summary)));
    if (ai) return { text: s, kind: 'ai' };
    const fact = state.lang === 'fr' ? e.fact_fr : e.fact_en;   // v0.212 : le fait en une phrase (veille/recit.py), puis l'extrait de la source
    if (fact) { const x = s && s !== e.title ? s.trim() : ''; return { fact, text: x.length >= 295 && !/[.!?…»"”。]$/.test(x) ? x + '…' : x, kind: x ? 'source' : 'auto' }; }
    if (s && !isAuto(e)) return { text: s, kind: 'source' };
    const auto = autoSummary(e);
    return s && s !== e.title ? { text: `${s.replace(/[.\s]+$/, '')}. ${auto}`, kind: e.snippet ? 'source' : 'auto' } : { text: auto, kind: 'auto' };
  }
  function autoSummary(e) {
    const fr = state.lang === 'fr';
    const where = [loc(e.place), e.country && countryName(e.country) !== e.place ? countryName(e.country) : ''].filter(Boolean).join(', ') || t('at_sea');
    const day = new Date(e.date).toLocaleDateString(fr ? 'fr-FR' : 'en-GB', { day: 'numeric', month: 'long', year: 'numeric' });
    const outlets = [...new Set((e.sources || []).map(x => x.name === 'Press (via GDELT)' ? hostOf(x.url) : x.name).filter(Boolean))];
    let who;
    if (e.source === 'GDELT') {
      const m = /\((\d+) article\(s\), (\d+) outlet/.exec(e.summary || '');
      who = m ? (fr ? `repéré dans ${m[1]} article(s) de ${m[2]} média(s) (GDELT)` : `picked up in ${m[1]} article(s) from ${m[2]} outlet(s) (GDELT)`)
              : (fr ? 'repéré dans la presse (GDELT)' : 'picked up in the press (GDELT)');
    } else {
      const list = outlets.slice(0, 3).join(', ') + (outlets.length > 3 ? '…' : '');
      who = outlets.length > 1 ? (fr ? `rapporté par ${outlets.length} médias (${list})` : `reported by ${outlets.length} outlets (${list})`)
                               : (fr ? `rapporté par ${list || e.source}` : `reported by ${list || e.source}`);
    }
    return fr ? `${catLabel(e.category)} à ${where}, le ${day} : ${who}.${outlets.length > 1 ? ' Plusieurs sources concordent.' : ''}`
              : `${catLabel(e.category)} in ${where} on ${day}: ${who}.${outlets.length > 1 ? ' Several sources concur.' : ''}`;
  }
  /** Libellé clair des sources : « GDELT · 5 médias » ou « USGS + GDACS ». */
  function sourceLabel(e) {
    const srcs = e.sources || [];
    if (e.source === 'GDELT' || e.source === 'Press') {
      const outlets = new Set(srcs.map(s => s.name === 'Press (via GDELT)' ? hostOf(s.url) : s.name).filter(Boolean));
      if (e.source === 'Press') { const o = [...outlets]; return o.length > 2 ? `${o.slice(0, 2).join(', ')} +${o.length - 2}` : o.join(', ') || t('sources'); }
      return `GDELT · ${t('outlets', outlets.size || 1)}`;
    }
    const names = [...new Set(srcs.map(s => s.name))];
    return names.length > 1 ? names.join(' + ') : e.source;
  }

  function fmtDate(iso) {
    try { return new Intl.DateTimeFormat(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(iso)); }
    catch (e) { return iso; }
  }
  function fmtUTC(iso) { return new Date(iso).toISOString().slice(0, 16).replace('T', ' ') + ' UTC'; }
  function ago(iso) {
    const diff = Math.min(0, (Date.parse(iso) - Date.now()) / 1000);
    const rtf = new Intl.RelativeTimeFormat(state.lang, { numeric: 'auto', style: 'short' });
    const a = Math.abs(diff);
    if (a < 3600) return rtf.format(Math.round(diff / 60), 'minute');
    if (a < 86400) return rtf.format(Math.round(diff / 3600), 'hour');
    return rtf.format(Math.round(diff / 86400), 'day');
  }
  // Date de l'incident ≠ date de l'article (v0.123) : un compte rendu publié des jours après le fait affiche le jour du
  // fait et « signalé il y a … », jamais « il y a 12 h » pour une fusillade d'il y a six jours.
  function dayShort(iso) {
    try { return new Date(iso).toLocaleDateString(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { day: 'numeric', month: 'short' }); }
    catch (e) { return String(iso).slice(0, 10); }
  }
  const lateRep = e => !!(e && e.reported && Date.parse(e.reported) - Date.parse(e.date) > 24 * 3600e3);
  const when = e => lateRep(e) ? `${dayShort(e.date)} · ${t('reported_ago', ago(e.reported))}` : ago(e.date);
  function haversine(la1, lo1, la2, lo2) {
    const r = 6371, p1 = la1 * Math.PI / 180, p2 = la2 * Math.PI / 180;
    const dp = p2 - p1, dl = (lo2 - lo1) * Math.PI / 180;
    const a = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
    return 2 * r * Math.asin(Math.sqrt(a));
  }
  function toast(msg, ms = 2800, action) {
    const el = $('#toast'); el.textContent = msg; el.hidden = false;
    if (action) { const b = document.createElement('button'); b.className = 'toast-act'; b.textContent = action.label; b.onclick = () => { el.hidden = true; action.fn(); }; el.append(' ', b); }
    clearTimeout(toast._t); if (ms) toast._t = setTimeout(() => { el.hidden = true; }, ms);
  }

  /* ------------------------------------------------------------------ sites */
  function allSites() {
    const cfg = ((D && D.sites) || []).map((s, i) => ({ ...s, origin: 'config', key: 'c' + i }));
    const loc = state.localSites.map((s, i) => ({ ...s, origin: 'local', key: 'l' + i }));
    return cfg.concat(loc);
  }
  function allCorridors() {
    const cfg = ((D && D.corridors) || []).map((c, i) => ({ ...c, kind: 'corridor', origin: 'config', key: 'k' + i, radius_km: c.buffer_km || 25 }));
    const loc = state.localCorridors.map((c, i) => ({ ...c, kind: 'corridor', origin: 'local', key: 'r' + i, radius_km: c.buffer_km || 25 }));
    return cfg.concat(loc);
  }
  /** Distance (km) d'un point à un trajet : projection locale sur chaque segment. */
  function routeKm(lat, lon, pts) {
    let best = Infinity;
    const k = Math.cos(lat * Math.PI / 180);
    for (let i = 0; i < pts.length - 1; i++) {
      const ax = (pts[i][1] - lon) * 111.32 * k, ay = (pts[i][0] - lat) * 110.57, bx = (pts[i + 1][1] - lon) * 111.32 * k, by = (pts[i + 1][0] - lat) * 110.57;
      const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
      const tt = l2 ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / l2)) : 0;
      best = Math.min(best, Math.hypot(ax + tt * dx, ay + tt * dy));
    }
    return best;
  }
  const routeLength = pts => Math.round(pts.slice(1).reduce((n, p, i) => n + haversine(pts[i][0], pts[i][1], p[0], p[1]), 0));
  /** v0.67 : un point d'intérêt ne suit que les types de risques cochés, à partir de sa gravité minimale ;
      un site (ou un trajet) suit tout. Même règle côté robot (collecte.site_alerts). */
  function siteFollows(s, e) {
    if (s.kind !== 'poi') return true;
    if ((e.severity || 0) < (s.min_severity || 1)) return false;
    return !(s.categories && s.categories.length) || s.categories.includes(e.category);
  }
  function computeProximity() {
    const sites = allSites().concat(allCorridors());
    EVENTS.forEach(e => {
      e._t = Math.min(Date.parse(e.date), Date.now());
      e._near = e.lat == null ? [] : sites.map(s => ({ site: s, d: s.points ? routeKm(e.lat, e.lon, s.points) : haversine(s.lat, s.lon, e.lat, e.lon) }))
        .filter(x => (x.d <= (x.site.radius_km || 50) || (x.reach = AngorReach.covers(e, x.site))) && siteFollows(x.site, e)).sort((a, b) => a.d - b.d);
    });
  }

  /* ------------------------------------------------------------------ carte */
  // Rendu vectoriel étendu bien au-delà de l'écran : plus de zones vides (noires) pendant un déplacement de la carte
  const map = L.map('map', { zoomControl: false, worldCopyJump: true, minZoom: 2, maxZoom: 18, renderer: L.svg({ padding: 0.9 }) }).setView([28, 12], 3);
  // lien permanent vers les informations légales (obligation LCEN : accessibles depuis toutes les pages)
  map.attributionControl.setPrefix(`<a href="legal.html">${esc(t('m_legal'))}</a> | <a href="https://leafletjs.com" target="_blank" rel="noopener">Leaflet</a>`);
  L.control.zoom({ position: 'bottomright' }).addTo(map);
  const OSM_ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';
  const OFM_ATTR = '<a href="https://openfreemap.org">OpenFreeMap</a> ' + OSM_ATTR;
  let baseLayer = null;

  // Fond neutre : pays dessinés à partir de Natural Earth, fonctionne sans Internet
  const landLayer = L.geoJSON(COUNTRIES, { interactive: false, style: () => landStyle() });
  function landStyle() {
    return { fillColor: cssVar('--land'), fillOpacity: 1, color: cssVar('--land-line'), weight: 0.6 };
  }
  map.createPane('labels'); map.getPane('labels').style.zIndex = 450; map.getPane('labels').style.pointerEvents = 'none';
  const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/';
  const ESRI_ATTR = 'Tiles &copy; Esri — Esri, HERE, Garmin, ' + OSM_ATTR;
  let labelLayer = null;
  const ESRI_SVC = 'https://server.arcgisonline.com/ArcGIS/rest/services/';
  // Fonds vectoriels OpenFreeMap : nets à tous les zooms et sur écrans haute définition (routes, villes, relief)
  const OFM_STYLES = { detail: ['liberty', 'dark'], bright: ['bright', 'fiord'], clean: ['positron', 'dark'] };
  const DETAILED = new Set(['detail', 'bright', 'satellite', 'topo', 'realistic']);
  function setBasemap() {
    [baseLayer, labelLayer].forEach(l => { if (l) map.removeLayer(l); });
    baseLayer = labelLayer = null;
    map.removeLayer(landLayer);
    const mode = state.basemap;
    const dark = state.theme === 'dark';
    if (OFM_STYLES[mode] && !window.maplibregl && !setBasemap.tried) {
      // v0.175 : moteur du fond vectoriel (800 Ko) chargé après l'affichage ; d'ici là, les pays dessinés tiennent lieu de fond
      setBasemap.tried = true;
      landLayer.setStyle(landStyle()); landLayer.addTo(map); landLayer.bringToBack();
      const go = () => window.AngorLib('vendor/maplibre/maplibre-gl.js').then(() => window.AngorLib('vendor/maplibre/leaflet-maplibre-gl.js')).then(setBasemap, setBasemap);
      requestAnimationFrame(() => setTimeout(go, 0));
      refreshRiskStyle();
      return;
    }
    if (OFM_STYLES[mode] && window.maplibregl && L.maplibreGL && (!maplibregl.supported || maplibregl.supported())) {
      try {
        baseLayer = L.maplibreGL({ style: `https://tiles.openfreemap.org/styles/${OFM_STYLES[mode][dark ? 1 : 0]}`, attribution: OFM_ATTR, interactive: false, padding: 0.4, updateInterval: 16 });
        baseLayer.addTo(map);
        const gl = baseLayer.getMaplibreMap && baseLayer.getMaplibreMap();
        if (gl) {
          gl.on('error', ev => { if (!gl.isStyleLoaded || !gl.isStyleLoaded()) fallbackBasemap(); });
          const styled = () => { if (dark && OFM_STYLES[mode][1] === 'dark') nightStyle(gl); else if (!dark && mode !== 'bright') paperStyle(gl); tuneLabels(gl); };
          if (gl.isStyleLoaded && gl.isStyleLoaded()) styled(); else gl.once('load', styled);
        }
        refreshRiskStyle();
        return;
      } catch (e) { /* repli ci-dessous */ }
    }
    let ok = 0, ko = 0;
    const watch = l => { l.on('tileload', () => { ok++; }); l.on('tileerror', () => { ko++; if (ko >= 6 && ok === 0) fallbackBasemap(true); }); return l; };
    $('#map').classList.toggle('bm-realistic', mode === 'realistic');
    if (mode === 'realistic') {
      /* « Réaliste » : carte physique (relief ombré, teintes d'altitude, fonds marins – Esri / US National Park Service)
         jusqu'au zoom 8, puis imagerie satellite ; frontières et lieux par-dessus à tous les zooms. */
      const phys = watch(L.tileLayer(`${ESRI_SVC}World_Physical_Map/MapServer/tile/{z}/{y}/{x}`, { attribution: 'Tiles &copy; Esri — Source: US National Park Service', maxNativeZoom: 8, maxZoom: 8, className: 'bm-phys' }));
      const sat = L.tileLayer(`${ESRI_SVC}World_Imagery/MapServer/tile/{z}/{y}/{x}`, { attribution: 'Imagery &copy; Esri, Vantor, Earthstar Geographics', minZoom: 9, maxNativeZoom: 18, maxZoom: 18 });
      baseLayer = L.layerGroup([phys, sat]);
      // étiquettes « atlas » (grises, à empattements) sur la carte physique, étiquettes claires sur l'imagerie
      labelLayer = L.layerGroup([
        L.tileLayer(`${ESRI_SVC}Reference/World_Reference_Overlay/MapServer/tile/{z}/{y}/{x}`, { pane: 'labels', maxNativeZoom: 8, maxZoom: 8, className: 'bm-atlas', attribution: 'Esri, Garmin, USGS, NPS' }),
        L.tileLayer(`${ESRI_SVC}Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}`, { pane: 'labels', minZoom: 9, maxNativeZoom: 18, maxZoom: 18 })]);
    } else if (mode === 'satellite') {
      baseLayer = watch(L.tileLayer(`${ESRI_SVC}World_Imagery/MapServer/tile/{z}/{y}/{x}`, { attribution: 'Imagery &copy; Esri, Maxar, Earthstar Geographics', maxNativeZoom: 18, maxZoom: 18 }));
      labelLayer = L.tileLayer(`${ESRI_SVC}Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}`, { pane: 'labels', maxNativeZoom: 18, maxZoom: 18 });
    } else if (mode === 'topo') {
      baseLayer = watch(L.tileLayer(`${ESRI_SVC}World_Topo_Map/MapServer/tile/{z}/{y}/{x}`, { attribution: ESRI_ATTR, maxNativeZoom: 18, maxZoom: 18 }));
    } else if (mode !== 'plain') {
      const v = dark ? 'Dark' : 'Light';
      baseLayer = watch(L.tileLayer(`${ESRI}World_${v}_Gray_Base/MapServer/tile/{z}/{y}/{x}`, { attribution: ESRI_ATTR, maxNativeZoom: 16, maxZoom: 18 }));
      labelLayer = L.tileLayer(`${ESRI}World_${v}_Gray_Reference/MapServer/tile/{z}/{y}/{x}`, { pane: 'labels', maxNativeZoom: 16, maxZoom: 18 });
    }
    if (baseLayer) { baseLayer.addTo(map); if (labelLayer) labelLayer.addTo(map); refreshRiskStyle(); return; }
    landLayer.setStyle(landStyle()); landLayer.addTo(map); landLayer.bringToBack();
    refreshRiskStyle();
  }
  /* « Angor Night » : le style sombre d'OpenFreeMap est presque noir et gris. On le recolore en bleu nuit / ardoise
     (mers plus profondes que les terres, frontières lisibles), avec un léger relief coloré (Natural Earth) aux petits
     zooms pour redonner du volume et de la couleur aux pays. */
  const NIGHT = {
    background: { 'background-color': '#20242A' },
    water: { 'fill-color': '#101317' }, waterway: { 'line-color': '#14191E' },
    landcover_ice_shelf: { 'fill-color': '#2A2F36' }, landcover_glacier: { 'fill-color': '#2A2F36' },
    landuse_residential: { 'fill-color': '#24282E' }, landcover_wood: { 'fill-color': '#1F2622' }, landuse_park: { 'fill-color': '#1F2724' },
    building: { 'fill-color': '#2A2E35', 'fill-outline-color': '#33383F' },
    'aeroway-area': { 'fill-color': '#262A30' }, 'aeroway-runway': { 'line-color': '#3A4048' }, 'aeroway-taxiway': { 'line-color': '#30353C' }, 'aeroway-runway-casing': { 'line-color': 'rgba(80,84,90,0.6)' },
    road_area_pier: { 'fill-color': '#20242A' }, road_pier: { 'line-color': '#20242A' },
    highway_path: { 'line-color': '#2C3036' }, highway_minor: { 'line-color': '#2C3036' },
    highway_major_casing: { 'line-color': 'rgba(70,74,80,0.85)' }, highway_major_inner: { 'line-color': '#353A41' }, highway_major_subtle: { 'line-color': '#33383F' },
    highway_motorway_casing: { 'line-color': 'rgba(96,100,106,0.9)' }, highway_motorway_subtle: { 'line-color': '#3B4047' },
    highway_motorway_inner: { 'line-color': ['interpolate', ['linear'], ['zoom'], 5.8, 'hsla(40,10%,60%,0.4)', 6, '#444950'] },
    railway: { 'line-color': '#363B42' }, railway_minor: { 'line-color': '#363B42' }, railway_transit: { 'line-color': '#363B42' },
    railway_dashline: { 'line-color': '#20242A' }, railway_minor_dashline: { 'line-color': '#20242A' }, railway_transit_dashline: { 'line-color': '#20242A' },
    boundary_state: { 'line-color': '#3A4048' }, 'boundary_country_z0-4': { 'line-color': '#8A8476' }, 'boundary_country_z5-': { 'line-color': '#8A8476' },
    water_name: { 'text-color': '#56779C', 'text-halo-color': 'rgba(11,24,40,0.7)' },
    highway_name_other: { 'text-color': '#7D8CA2', 'text-halo-color': '#152031' }, highway_name_motorway: { 'text-color': '#8A9AB0' },
  };
  const NIGHT_PLACES = { country: ['#E6E0D2', 'rgba(16,19,23,0.9)'], city_large: ['#D6CFBF', 'rgba(16,19,23,0.85)'], city: ['#BDB6A6', 'rgba(16,19,23,0.85)'],
    state: ['#8A8476', 'rgba(16,19,23,0.8)'], other: ['#9C9586', 'rgba(16,19,23,0.8)'] };
  /* v0.151 : charte Cartographe en clair – le fond vectoriel prend les teintes papier (terres crème, eaux sarcelle pâle,
     frontières et noms à l'encre). Calques absents d'un style : ignorés. */
  const PAPER = {
    background: { 'background-color': '#F1EADC' }, water: { 'fill-color': '#C9D9D6' }, waterway: { 'line-color': '#B5CCC8' },
    landuse_residential: { 'fill-color': '#ECE3D2' }, landcover_wood: { 'fill-color': '#DDE2CC' }, landuse_park: { 'fill-color': '#DCE4CF' }, park: { 'fill-color': '#DCE4CF' },
    building: { 'fill-color': '#E3DACA' }, 'boundary_country_z0-4': { 'line-color': '#8A8476' }, 'boundary_country_z5-': { 'line-color': '#8A8476' }, boundary_state: { 'line-color': '#C9BFA9' } };
  const PAPER_PLACES = { country: ['#14171C', 'rgba(243,239,230,0.9)'], city_large: ['#3B3A36', 'rgba(243,239,230,0.85)'], city: ['#4E4B44', 'rgba(243,239,230,0.85)'],
    state: ['#8A8476', 'rgba(243,239,230,0.8)'], other: ['#6A655B', 'rgba(243,239,230,0.8)'] };
  function paperStyle(gl) {
    try {
      Object.entries(PAPER).forEach(([id, paint]) => { if (gl.getLayer(id)) Object.entries(paint).forEach(([k, v]) => gl.setPaintProperty(id, k, v)); });
      gl.getStyle().layers.filter(l => l.type === 'symbol' && l['source-layer'] === 'place').forEach(l => {
        const k = /country/.test(l.id) ? 'country' : /city_large/.test(l.id) ? 'city_large' : /city/.test(l.id) ? 'city' : /state/.test(l.id) ? 'state' : 'other';
        gl.setPaintProperty(l.id, 'text-color', PAPER_PLACES[k][0]); gl.setPaintProperty(l.id, 'text-halo-color', PAPER_PLACES[k][1]);
      });
    } catch (e) { /* style inattendu : on garde le style d'origine */ }
  }
  function nightStyle(gl) {
    try {
      Object.entries(NIGHT).forEach(([id, paint]) => { if (gl.getLayer(id)) Object.entries(paint).forEach(([k, v]) => gl.setPaintProperty(id, k, v)); });
      gl.getStyle().layers.filter(l => l.type === 'symbol' && l['source-layer'] === 'place').forEach(l => {
        const k = /country/.test(l.id) ? 'country' : /city_large/.test(l.id) ? 'city_large' : /city/.test(l.id) ? 'city' : /state/.test(l.id) ? 'state' : 'other';
        gl.setPaintProperty(l.id, 'text-color', NIGHT_PLACES[k][0]); gl.setPaintProperty(l.id, 'text-halo-color', NIGHT_PLACES[k][1]);
      });
      if (gl.getSource('ne2_shaded') && !gl.getLayer('angor-relief')) {
        gl.addLayer({ id: 'angor-relief', type: 'raster', source: 'ne2_shaded', maxzoom: 8,
          paint: { 'raster-opacity': ['interpolate', ['linear'], ['zoom'], 0, 0.5, 4, 0.42, 6.5, 0.18, 7.5, 0],
            'raster-saturation': -0.25, 'raster-brightness-max': 0.42, 'raster-brightness-min': 0.06, 'raster-contrast': 0.05, 'raster-fade-duration': 0 } }, 'water');
      }
    } catch (e) { /* style inattendu : on garde le style d'origine */ }
  }
  /* Étiquettes du fond vectoriel : noms en alphabet latin uniquement (français ou anglais), et affichage
     progressif – pays en vue monde, régions et capitales à partir du zoom 5, villes à 7, bourgs à 9, villages à 12.
     (Le zoom MapLibre vaut le zoom Leaflet moins 1.) */
  function tuneLabels(gl) {
    try {
      const pref = state.lang === 'fr' ? 'name:fr' : 'name:en';
      const nameExpr = ['coalesce', ['get', pref], ['get', 'name:en'], ['get', 'name_en'], ['get', 'name:latin'], ['get', 'name_int']];
      gl.getStyle().layers.forEach(l => {
        if (l.type !== 'symbol') return;
        const tf = gl.getLayoutProperty(l.id, 'text-field');
        if (tf && /name/.test(JSON.stringify(tf))) gl.setLayoutProperty(l.id, 'text-field', nameExpr);
        if (l['source-layer'] !== 'place') return;
        const id = l.id.toLowerCase();
        const min = /country/.test(id) ? null : /state|province/.test(id) ? 4 : /capital/.test(id) ? 4
          : /city/.test(id) ? 6 : /town/.test(id) ? 8 : /village|hamlet|suburb|quarter|neighbo|other|isolated|island/.test(id) ? 11 : 6;
        if (min != null) gl.setLayerZoomRange(l.id, Math.max(min, l.minzoom || 0), l.maxzoom || 24);
      });
    } catch (e) { /* style inattendu : on garde les étiquettes d'origine */ }
  }
  function fallbackBasemap(toPlain) {
    if (fallbackBasemap.done) return;
    fallbackBasemap.done = true;
    state.basemap = toPlain || state.basemap === 'esri' ? 'plain' : 'esri';
    toast(t('bm_fallback'));
    $('#basemap').value = state.basemap; setBasemap();
  }

  const riskLayer = L.geoJSON(COUNTRIES, {
    style: f => countryStyle(f.properties.iso2),
    onEachFeature: (f, layer) => {
      layer.on('click', ev => { if (state.picking || state.drawing) return; L.DomEvent.stopPropagation(ev); openCountry(f.properties.iso2); });
      layer.on('mouseover', () => { if (!state.picking) layer.setStyle({ weight: 1.6, color: cssVar('--ink-2') }); });
      layer.on('mouseout', () => riskLayer.resetStyle(layer));
      // pas d'étiquette au survol : seul le contour du pays est surligné (clic = fiche pays)
    }
  });
  /* Calques des ministères des affaires étrangères (niveaux par pays, couleurs de la carte MEAE) */
  const MIN_SOURCES = { meae: 'MEAE (France)', fcdo: 'FCDO (UK)', us: 'US State Dept', de: 'Auswärtiges Amt (DE)' };
  const MIN_COLORS = { 1: '#3C7A57', 2: '#C9A03A', 3: '#C66A28', 4: '#A8322A' };   // v0.151 : charte
  function advisoryOf(iso, mode) {
    const r = RISK[iso];
    return r && r.advisories ? r.advisories[MIN_SOURCES[mode]] || null : null;
  }
  const minLevel = (a, mode) => mode === 'us' ? a.level : (a.max || a.level);
  function minLabel(a, mode) {
    const lvl = minLevel(a, mode);
    if (mode === 'fcdo' && a.label) return loc(a.label);
    const base = mode === 'us' ? t('us_levels')[lvl] : t('min_levels')[lvl];
    return base + (a.parts && lvl > 1 ? ` (${t('parts')})` : '');
  }
  function countryStyle(iso) {
    const mode = state.countryLayer, dark = state.theme === 'dark';
    const line = dark ? '#3A4A5B' : 'rgba(59,58,54,.55)';   // v0.154 : frontières encre, lisibles sur le papier
    const k = state.basemap === 'realistic' ? 0.4 : DETAILED.has(state.basemap) ? 0.6 : 1;
    // thème sombre : couleurs lumineuses, voile plus dense et contour teinté (effet « néon » discret)
    const fill = (color, lightOp, darkOp) => dark
      ? { fillColor: color, fillOpacity: darkOp, color, opacity: 0.8, weight: 0.9, dashArray: null }
      : { fillColor: color, fillOpacity: Math.min(0.85, lightOp * k * 1.45), color: line, opacity: 1, weight: 0.8, dashArray: null };   // v0.154 : voile renforcé en clair
    if (mode === 'none') return { fillOpacity: 0, opacity: 0, weight: 0 };
    if (mode === 'pulse') {
      const p = PULSE[iso];
      return p ? fill(pulseColor(p.value), 0.5, 0.4) : { fillColor: '#9AA5B1', fillOpacity: dark ? 0.02 : 0.04, color: line, opacity: dark ? 0.35 : 1, weight: 0.6, dashArray: null };
    }
    if (mode === 'risk') {
      const r = RISK[iso];
      return r ? fill(riskColor(r.level), 0.42, 0.4) : { fillColor: '#9AA5B1', fillOpacity: dark ? 0.02 : 0.04, color: line, opacity: dark ? 0.35 : 1, weight: 0.6, dashArray: null };
    }
    const a = advisoryOf(iso, mode);
    if (!a) return { fillColor: '#9AA5B1', fillOpacity: dark ? 0.02 : 0.05, color: line, opacity: dark ? 0.35 : 1, weight: 0.5, dashArray: null };
    const c = MIN_COLORS[minLevel(a, mode)] || '#9AA5B1';
    if (a.parts) return { fillColor: c, fillOpacity: (dark ? 0.24 : Math.min(0.7, 0.32 * k * 1.45)), color: c, opacity: dark ? 0.8 : 1, weight: 1.4, dashArray: '4 3' };
    return fill(c, 0.55, 0.42);
  }
  function refreshRiskStyle() { try { riskLayer.setStyle(f => countryStyle(f.properties.iso2)); } catch (e) { /* couche pas encore créée */ } }

  /* ------------------------------------------------------------------ marqueurs (v0.21)
     Évènement : pastille en relief (dégradé), anneau translucide, icône de catégorie ; ondes concentriques pour les
     gravités 3 et 4, point « nouveau » pour moins de 6 h, contour pointillé pour la détection automatique, apparition
     animée. Groupe : anneau découpé par gravité autour du nombre ; au survol (souris), les catégories du groupe se
     déploient en étoile autour du nombre, reliées par des traits discrets (clic = zoom sur ces évènements). */
  const SEVC = {};
  const sevC = s => SEVC[state.theme + s] || (SEVC[state.theme + s] = sevColor(s));
  const HOVER = !!(window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches);
  const cluster = L.markerClusterGroup({
    showCoverageOnHover: false, maxClusterRadius: 46, disableClusteringAtZoom: 9, spiderfyOnMaxZoom: true, zoomToBoundsOnClick: true,
    spiderLegPolylineOptions: { weight: 1.2, color: '#8796A8', opacity: 0.7 },
    iconCreateFunction: clusterIcon
  });
  function clusterIcon(c) {
    const ms = c.getAllChildMarkers(), n = ms.length, by = [0, 0, 0, 0, 0];
    ms.forEach(m => { by[m.options.sev || 1] += 1; });
    const max = [4, 3, 2, 1].find(k => by[k]) || 1;
    const S = n < 10 ? 40 : n < 50 ? 46 : n < 200 ? 54 : 62, r = S / 2 - 3.5, C = 2 * Math.PI * r, gap = [1, 2, 3, 4].filter(k => by[k]).length > 1 ? 2.2 : 0;
    let off = 0;
    const segs = [4, 3, 2, 1].filter(k => by[k]).map(k => {
      const len = C * by[k] / n, d = `${Math.max(len - gap, 0.8).toFixed(2)} ${(C - Math.max(len - gap, 0.8)).toFixed(2)}`;
      const el = `<circle cx="${S / 2}" cy="${S / 2}" r="${r}" stroke="${sevC(k)}" stroke-dasharray="${d}" stroke-dashoffset="${(-off).toFixed(2)}"/>`;
      off += len; return el;
    }).join('');
    return L.divIcon({ className: 'clx-wrap', iconSize: [S, S],
      html: `<div class="clx m${max}" style="--c:${sevC(max)};--s:${S}px">${max === 4 ? '<span class="clx-halo"></span>' : ''}
        <svg class="clx-ring" viewBox="0 0 ${S} ${S}" width="${S}" height="${S}" aria-hidden="true"><g transform="rotate(-90 ${S / 2} ${S / 2})">${segs}</g></svg>
        <span class="clx-core"><b>${n}</b></span></div>` });
  }
  const markers = {};
  const sitesLayer = L.layerGroup();

  function markerIcon(e, selected) {
    const s = e.severity, size = s === 4 ? 34 : s === 3 ? 30 : 26;
    const fresh = Date.now() - (e._t || 0) < 6 * 3600e3;
    return L.divIcon({ className: 'mk2-wrap', iconSize: [size, size],
      html: `<div class="mk2 s${s}${isAuto(e) ? ' auto' : ''}${selected ? ' sel' : ''}${fresh ? ' new' : ''}" style="--c:${sevC(s)};--d:${Math.round(Math.random() * 220)}ms">${s >= 3 ? '<span class="mk2-halo"></span>' : ''}<span class="mk2-core">${icon(cat(e.category).icon)}</span></div>` });
  }

  /* Étoile des catégories au survol d'un groupe */
  let burst = null;
  function hideBurst() {
    if (!burst) return;
    const { el, icon: ic, z } = burst; burst = null;
    el.classList.add('out'); setTimeout(() => el.remove(), 160);
    if (ic) { ic.style.zIndex = z; ic.classList.remove('clx-open'); }
  }
  function showBurst(c) {
    const ic = c._icon; if (!ic || (burst && burst.c === c)) return;
    hideBurst();
    const ms = c.getAllChildMarkers(), by = {};
    ms.forEach(m => { const k = m.options.cat; const o = by[k] || (by[k] = { k, n: 0, sev: 1 }); o.n += 1; o.sev = Math.max(o.sev, m.options.sev || 1); });
    let cats = Object.values(by).sort((a, b) => b.n - a.n || b.sev - a.sev);
    if (cats.length < 2) return;                                      // une seule catégorie : rien à déplier
    const MAXB = 7;
    if (cats.length > MAXB) { const rest = cats.slice(MAXB - 1); cats = cats.slice(0, MAXB - 1).concat([{ k: '_more', n: rest.reduce((a, x) => a + x.n, 0), sev: Math.max(...rest.map(x => x.sev)), more: rest.length }]); }
    const S = ic.offsetWidth || 40, R = S / 2 + 40, B = 32, K = cats.length;
    const pts = cats.map((x, i) => { const a = -Math.PI / 2 + i * 2 * Math.PI / K; return { ...x, x: Math.cos(a) * R, y: Math.sin(a) * R, a }; });
    const W = 2 * (R + B);
    const el = document.createElement('div');
    el.className = 'burst'; el.style.setProperty('--w', W + 'px');
    el.innerHTML = `<span class="burst-disk"></span>
      <svg class="burst-links" width="${W}" height="${W}" viewBox="${-W / 2} ${-W / 2} ${W} ${W}" aria-hidden="true">${pts.map((p, i) =>
        `<line x1="${(Math.cos(p.a) * (S / 2 + 3)).toFixed(1)}" y1="${(Math.sin(p.a) * (S / 2 + 3)).toFixed(1)}" x2="${(p.x - Math.cos(p.a) * (B / 2 + 2)).toFixed(1)}" y2="${(p.y - Math.sin(p.a) * (B / 2 + 2)).toFixed(1)}" pathLength="1" style="--i:${i};stroke:${sevC(p.sev)}"/>`).join('')}</svg>
      ${pts.map((p, i) => `<button type="button" class="bb" data-bcat="${esc(p.k)}" style="--x:${p.x.toFixed(1)}px;--y:${p.y.toFixed(1)}px;--c:${sevC(p.sev)};--i:${i}"
        aria-label="${esc(p.k === '_more' ? t('g_cats') : catLabel(p.k))} (${p.n})">
        <span class="bb-ico">${p.k === '_more' ? `<small>+${p.more}</small>` : icon(cat(p.k).icon)}</span><b>${p.n}</b>
        <span class="bb-l ${p.y > 4 ? 'dn' : p.y < -4 ? 'up' : p.x > 0 ? 'rt' : 'lt'}">${esc(p.k === '_more' ? t('g_cats') : catLabel(p.k))}</span></button>`).join('')}`;
    el.querySelectorAll('.bb').forEach(btn => {
      L.DomEvent.disableClickPropagation(btn);
      L.DomEvent.on(btn, 'click', ev => { L.DomEvent.stop(ev); const k = btn.dataset.bcat; hideBurst(); zoomToCat(c, k === '_more' ? null : k); });
    });
    L.DomEvent.on(el.querySelector('.burst-disk'), 'click', ev => { L.DomEvent.stop(ev); hideBurst(); zoomToCat(c, null); });
    ic.appendChild(el);
    burst = { c, el, icon: ic, z: ic.style.zIndex };
    ic.style.zIndex = 100000; ic.classList.add('clx-open');
  }
  /** Zoom sur les évènements d'une catégorie du groupe (ou tout le groupe) ; un seul évènement : on l'ouvre. */
  function zoomToCat(c, k) {
    const ms = k ? c.getAllChildMarkers().filter(m => m.options.cat === k) : c.getAllChildMarkers();
    if (ms.length === 1 && ms[0].options.eid) {
      const e = EVENTS.find(x => x.id === ms[0].options.eid);
      if (e && GUEST.on) { cluster.zoomToShowLayer(ms[0], () => guestPopup(e)); return; }
      if (e) { openEvent(e.id, true); return; }
    }
    const b = L.latLngBounds(ms.map(m => m.getLatLng()));
    if (map.getBoundsZoom(b, false, L.point(80, 80)) <= map.getZoom()) { c.spiderfy(); return; }
    map.flyToBounds(b, { padding: [80, 80], maxZoom: 12, duration: 0.75 });
  }
  if (HOVER) {
    cluster.on('clustermouseover', ev => showBurst(ev.layer));
    cluster.on('clustermouseout', ev => { if (burst && burst.c === ev.layer) hideBurst(); });
    map.on('zoomstart movestart', hideBurst);
    cluster.on('animationend spiderfied', hideBurst);
  }

  /* ------------------------------------------------------------------ filtrage */
  function windowBounds() {
    if (state.range) return [Date.parse(state.range.from + 'T00:00:00'), Date.parse(state.range.to + 'T23:59:59')];
    return [state.hours === 'all' ? -Infinity : Date.now() - state.hours * 3600e3, Infinity];
  }
  const inWindow = e => { const [a, b] = windowBounds(); return e._t >= a && e._t <= b; };
  function periodLabel() {
    if (state.range) return `${fmtDay(state.range.from)} → ${fmtDay(state.range.to)}`;
    return t('period_lbl')[state.hours] || state.hours;
  }
  const fmtDay = d => new Date(d + 'T12:00:00').toLocaleDateString(state.lang === 'fr' ? 'fr-FR' : 'en-GB');
  /* Alerte « en cours » (72 h) : critique ; élevée et fiable ; catastrophe active ; recoupée ;
     évolutive ; ou proche d'un de vos sites. Les détections isolées de confiance faible sont exclues. */
  function isOngoing(e) {
    if (Date.now() - e._t > 72 * 3600e3) return false;
    const reliable = e.confidence !== 'low';
    const evolving = e.start && Date.parse(e.date) - Date.parse(e.start) > 6 * 3600e3;
    return e.severity >= 4 || (e.severity >= 3 && reliable) ||
      (e.source === 'GDACS' && e.severity >= 3) || (e.source === 'NASA EONET' && e.severity >= 2) ||
      ((e.tags || []).includes('multi-source') && e.severity >= 2) || (evolving && e.severity >= 2 && reliable) ||
      (e._near.length > 0 && e.severity >= 2 && reliable);
  }
  function crisisLevel(evs) {
    if (evs.some(e => e.severity >= 4) || evs.length >= 5) return 'major';
    return evs.length >= 2 ? 'crisis' : 'alert';
  }
  /* Mode fiable : une détection automatique d'une source peu fiable (D, E, F) reste masquée tant qu'elle n'est pas
     recoupée par une autre source, ni proche d'un de vos sites (on préfère alors la montrer, signalée « auto »). */
  function hiddenByReliable(e) {
    if (!state.reliable || !isAuto(e) || e.verified) return false;
    const letter = (e.admiralty || 'F')[0];
    if (!'DEF'.includes(letter)) return false;
    return !(e.tags || []).includes('multi-source') && e.confidence !== 'high' && !(e._near && e._near.length);
  }
  const baseFilter = e => (!state.onlyOngoing || isOngoing(e)) && inWindow(e) && state.cats.has(e.category) && !(state.hideAuto && isAuto(e)) && !hiddenByReliable(e) && !(state.onlySites && !e._near.length)
    && !(e._false && !state.analyst) && !(state.onlyVerified && !e.verified) && !(state.onlyWatch && !state.watch.has(e.country));
  const visible = () => state.crisisFocus ? EVENTS.filter(e => (CRISES.find(c => c.id === state.crisisFocus) || { events: [] }).events.includes(e.id))
    : EVENTS.filter(e => baseFilter(e) && state.sev[e.severity]);
  /* Pertinence (v0.75) : d'abord ce qui touche vos sites, trajets et points d'intérêt, par tranche de distance
     (10, 25, 50 km, puis dans le rayon), puis la gravité, puis la date. Sans site, revient à « plus graves ». */
  const nearBand = e => { const n = e._near && e._near[0]; return !n ? 9 : n.d <= 10 ? 0 : n.d <= 25 ? 1 : n.d <= 50 ? 2 : 3; };
  const SORTS = {
    date: (a, b) => b._t - a._t || b.severity - a.severity,
    severity: (a, b) => b.severity - a.severity || b._t - a._t,
    toll: (a, b) => (((b.toll || {}).dead || 0) - ((a.toll || {}).dead || 0)) || (((b.toll || {}).injured || 0) - ((a.toll || {}).injured || 0)) || b._t - a._t,   // v0.203
    relevance: (a, b) => nearBand(a) - nearBand(b) || b.severity - a.severity || b._t - a._t,
  };
  const sorted = list => list.slice().sort(SORTS[state.sort] || SORTS.date);
  // avec des sites, trajets ou points d'intérêt, la liste s'ouvre triée par pertinence (sauf choix déjà fait)
  if (!store.get('vs-sort', null) && ((D && ((D.sites || []).length || (D.corridors || []).length)) || state.localSites.length || (state.localCorridors || []).length)) state.sort = 'relevance';
  /* Situations (v0.75) : les fiches d'un même événement en cours (même pays, même famille, proches dans l'espace et à
     moins de 48 h les unes des autres, de proche en proche) forment UNE ligne ; la plus pertinente la représente et
     les autres se déplient. Les doublons stricts sont déjà fusionnés par le robot (veille/dedupe.py) ; les crises de
     plusieurs jours restent dans « En cours ». Familles et distances : celles des chronologies (veille/crises.py),
     plafonnées à 150 km. */
  const SIT_FAMILIES = { violence: [['armed_conflict', 'attack', 'terrorism'], 60], unrest: [['unrest', 'political'], 40], crime: [['crime'], 25],
    weather: [['storm', 'cyclone', 'flood', 'landslide', 'extreme_temp'], 150], earthquake: [['earthquake'], 150], wildfire: [['wildfire'], 60],
    volcano: [['volcano'], 80], health: [['health'], 150], cyber: [['cyber', 'infrastructure'], 150] };
  const SIT_OF = {}; Object.entries(SIT_FAMILIES).forEach(([f, [cats, km]]) => cats.forEach(c => { SIT_OF[c] = [f, km]; }));
  const SIT_GAP_MS = 48 * 3600e3, SIT_SPAN_MS = 72 * 3600e3;   // au-delà de 72 h, c'est une crise (onglet « En cours »)
  function situations(list) {
    const parent = new Map(list.map(e => [e.id, e.id]));
    const find = x => { while (parent.get(x) !== x) { parent.set(x, parent.get(parent.get(x))); x = parent.get(x); } return x; };
    const first = new Map(list.map(e => [e.id, e._t]));   // début de chaque situation (racine)
    const buckets = {};
    list.forEach(e => { const f = SIT_OF[e.category]; if (f && e.lat != null && e.country) (buckets[e.country + '|' + f[0]] = buckets[e.country + '|' + f[0]] || []).push(e); });
    Object.values(buckets).forEach(items => {
      if (items.length < 2) return;
      const km = SIT_OF[items[0].category][1];
      items.sort((a, b) => a._t - b._t);
      for (let i = 0; i < items.length; i++) {
        for (let j = i + 1; j < items.length && items[j]._t - items[i]._t <= SIT_GAP_MS; j++) {
          const ri = find(items[i].id), rj = find(items[j].id);
          if (ri === rj || haversine(items[i].lat, items[i].lon, items[j].lat, items[j].lon) > km) continue;
          const start = Math.min(first.get(ri), first.get(rj)), end = Math.max(items[j]._t, items[i]._t);
          if (end - start > SIT_SPAN_MS) continue;
          parent.set(rj, ri); first.set(ri, start);
        }
      }
    });
    const groups = new Map();
    sorted(list).forEach(e => { const r = find(e.id); if (!groups.has(r)) groups.set(r, []); groups.get(r).push(e); });
    return [...groups.values()].map(items => ({ id: 'sit-' + items[0].id, lead: items[0], items }));
  }

  /* ------------------------------------------------------------------ rendu */
  function renderAll() {
    const list = visible();
    renderSevSummary(); renderFilters(); renderAlerts(list); renderMap(list);
    renderCountries(); renderNews(); renderSites(); renderOngoing(); renderChrono(); renderLegend(); renderHealth(); renderTabs();
    $('#btn-analytics').innerHTML = icon('chart-column') + `<span>${esc(t('analytics'))}</span>`;
    $('#btn-export').innerHTML = icon('printer') + esc(t('export_pdf'));
    const ex = $('#btn-export-fmt'); if (ex) { ex.innerHTML = expButtons('data-exp-list'); ex.title = t('exp_title'); }
    if (state.analytics) renderAnalytics();
  }

  function renderOngoing() {
    const on = EVENTS.filter(e => isOngoing(e) && !(state.hideAuto && isAuto(e)) && !hiddenByReliable(e));
    const by = {};
    on.forEach(e => { const k = e.country || '_sea'; (by[k] = by[k] || []).push(e); });
    const crises = Object.entries(by).map(([iso, evs]) => ({ iso, evs: evs.sort((a, b) => b.severity - a.severity || b._t - a._t),
      max: Math.max(...evs.map(e => e.severity)), risk: (RISK[iso] || {}).level || 0 }))
      .sort((a, b) => ({ major: 2, crisis: 1, alert: 0 }[crisisLevel(b.evs)] - { major: 2, crisis: 1, alert: 0 }[crisisLevel(a.evs)]) || b.max - a.max || b.risk - a.risk || b.evs.length - a.evs.length);
    $('#ongoing-count').textContent = t('n_crises', crises.length, on.length);
    $('#only-ongoing').checked = state.onlyOngoing;
    $('#ongoing-list').innerHTML = crises.length ? crises.map(c => `<li class="crisis">
      <div class="c-head" data-country="${c.iso === '_sea' ? '' : c.iso}"><span class="lvl" style="background:${sevColor(c.max)}">${c.evs.length}</span>
        <div><div class="n">${c.iso === '_sea' ? '' : flagImg(c.iso)}${esc(c.iso === '_sea' ? t('at_sea') : countryName(c.iso))} <span class="crisis-tag ${crisisLevel(c.evs)}">${t('crisis_' + crisisLevel(c.evs))}</span></div><div class="s">${c.risk ? `${t('risk_level')} ${c.risk} · ${esc(riskLabel(c.risk))}` : ''}</div></div></div>
      <ul class="mini-list">${c.evs.slice(0, 5).map(e => `<li data-event="${esc(e.id)}"><span class="dot" style="background:${sevColor(e.severity)}"></span><span class="t">${ttl(e)}</span><span class="w">${esc(when(e))}</span></li>`).join('')}</ul>
      ${c.evs.length > 5 ? `<div class="hint">+ ${c.evs.length - 5}</div>` : ''}</li>`).join('') : `<li class="empty">${t('no_ongoing')}</li>`;
  }

  const crisisTitle = c => state.lang === 'fr' ? c.title : (c.title_en || c.title);
  function dailyBars(c, w = 120, h = 26) {
    const days = [];
    for (let d = new Date(c.start.slice(0, 10) + 'T12:00:00Z'); d.toISOString().slice(0, 10) <= c.last.slice(0, 10); d.setUTCDate(d.getUTCDate() + 1)) days.push(d.toISOString().slice(0, 10));
    const mx = Math.max(...days.map(d => (c.daily[d] || [0])[0]), 1), bw = w / days.length;
    return `<svg class="bars" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" preserveAspectRatio="none">${days.map((d, i) => { const v = (c.daily[d] || [0, 0]); const bh = Math.max(v[0] ? 2 : 0, v[0] / mx * (h - 2));
      return `<rect x="${(i * bw + 0.5).toFixed(1)}" y="${(h - bh).toFixed(1)}" width="${Math.max(1, bw - 1).toFixed(1)}" height="${bh.toFixed(1)}" fill="${v[1] ? sevColor(v[1]) : 'transparent'}"><title>${d} : ${v[0]}</title></rect>`; }).join('')}</svg>`;
  }
  const trendChip = c => c.status === 'ended' ? `<span class="trend t-ended">${esc(t('status_ended'))}</span>`
    : `<span class="trend t-${c.status === 'calmed' ? 'calmed' : c.trend}">${esc(c.status === 'calmed' ? t('status_calmed') : t('trend')[c.trend])}</span>`;
  // v0.93 : vie d'une situation (mises à jour notées par le robot, veille/crises.py → lifecycle)
  const crUpd = u => (state.lang === 'fr' ? u.fr : u.en) || u.fr || '';
  const crLastUpd = c => (c.updates && c.updates.length ? c.updates[0] : null);
  function renderChrono() {
    const list = CRISES.filter(c => state.chronoAll || c.status === 'active').filter(c => !(state.onlyWatch && !state.watch.has(c.country)));
    $('#chrono-count').textContent = t('chrono_n', CRISES.filter(c => c.status === 'active').length, CRISES.length);
    $('#chrono-all').textContent = state.chronoAll ? t('chrono_active') : t('chrono_all');
    $('#chrono-list').innerHTML = list.length ? list.map(c => `<li class="chrono" data-crisis="${c.id}">
      <span class="lvl" style="background:${sevColor(c.max_severity)}">${c.n}</span>
      <div><div class="n">${flagImg(c.country)}${esc(crisisTitle(c))}</div>
        <div class="s">${esc(fmtDay(c.start.slice(0, 10)))} → ${esc(fmtDay(c.last.slice(0, 10)))} · ${esc(t('chrono_days', Object.keys(c.daily).length))} ${trendChip(c)}</div>
        ${crLastUpd(c) ? `<div class="s cr-upd">${icon('refresh-cw', 12)} ${esc(t('cr_upd_last', ago(crLastUpd(c).at)))} : ${esc(crUpd(crLastUpd(c)))}</div>` : ''}</div>
      ${dailyBars(c, 70, 22)}</li>`).join('') : `<li class="empty">${t('chrono_none')}</li>`;
  }
  function openCrisis(id, fly = true) {
    const c = CRISES.find(x => x.id === id); if (!c) return;
    if (olderPending()) return ensureOlder(() => openCrisis(id, fly));   // chronologie complète de la crise
    closeAnalytics();
    const evs = EVENTS.filter(e => c.events.includes(e.id)).sort((a, b) => b._t - a._t);
    const byDay = {};
    evs.forEach(e => { (byDay[e.date.slice(0, 10)] = byDay[e.date.slice(0, 10)] || []).push(e); });
    if (fly) map.flyToBounds([[c.bbox[0], c.bbox[1]], [c.bbox[2], c.bbox[3]]], { padding: [60, 60], maxZoom: 9, duration: 0.8 });
    const sum = state.lang === 'fr' ? c.summary_fr : c.summary_en;
    openDrawer(`<div class="d-head">
        <div class="d-kicker">${icon('activity', 14)} ${esc(t('chrono_timeline'))} · ${trendChip(c)}</div>
        <h2 class="d-title">${flagImg(c.country, 26)}${esc(crisisTitle(c))}</h2>
        ${c.status === 'ended' && (c.bilan_fr || c.bilan_en) ? `<div class="notice cr-bilan" aria-label="${esc(t('cr_bilan'))}">${icon('clipboard-check', 14)} ${esc(state.lang === 'fr' ? c.bilan_fr : c.bilan_en)}</div>` : ''}
        <div class="d-sum"><p class="d-desc">${esc(sum)}</p><span class="d-sum-kind">${esc(c.summary_kind === 'ai' ? t('sum_ai_crisis') : t('sum_auto'))}</span></div>
        <div class="site-actions"><button class="btn primary" data-focus="${c.id}">${icon('map', 15)}${esc(t('chrono_show'))}</button>
          <a class="btn" href="#" data-country="${c.country}">${icon('globe', 15)}${esc(countryName(c.country))}</a></div>
      </div>
      <div class="d-sec"><div class="stats">
        <div class="stat"><div class="n">${c.n}</div><div class="l">${esc(t('incidents'))}</div></div>
        <div class="stat"><div class="n">${Object.keys(c.daily).length}</div><div class="l">${esc(t('chrono_days', Object.keys(c.daily).length).replace(/^\d+ /, ''))}</div></div>
        <div class="stat"><div class="n">${c.n_sources}</div><div class="l">${esc(t('sources'))}</div></div>
        <div class="stat"><div class="n" style="color:${sevColor(c.max_severity)}">${c.max_severity}/4</div><div class="l">${esc(t('max_sev'))}</div></div></div></div>
      ${c.updates && c.updates.length ? `<div class="d-sec"><h3>${icon('refresh-cw', 14)} ${esc(t('cr_upd_title'))}</h3><ul class="cr-updates">${c.updates.map(u => `<li class="k-${esc(u.kind)}"><span class="w">${esc(ago(u.at))}</span><span>${esc(crUpd(u))}</span></li>`).join('')}</ul>${c.tracked_since ? `<div class="hint">${esc(t('cr_tracked', fmtDay(c.tracked_since.slice(0, 10))))}</div>` : ''}</div>` : ''}
      <div class="d-sec"><h3>${t('chrono_daily')}</h3>${dailyBars(c, 320, 60)}<div class="hint">${esc(t('peak'))} : ${esc(fmtDay(c.peak))} · ${esc((c.places || []).join(', '))}</div></div>
      <div class="d-sec"><h3>${t('chrono_timeline')}</h3><div class="timeline">${Object.entries(byDay).map(([d, list]) => `<div class="tl-day"><div class="tl-date">${esc(fmtDay(d))}</div>
        <ul class="mini-list">${list.map(e => `<li data-event="${esc(e.id)}"><span class="dot" style="background:${sevColor(e.severity)}"></span><span class="t">${ttl(e)}<br><span class="muted small">${esc(new Date(e.date).toLocaleTimeString(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { hour: '2-digit', minute: '2-digit' }))} · ${esc(loc(e.place))}</span></span><span class="w">${admBadge(e)}</span></li>`).join('')}</ul></div>`).join('')}</div></div>`, 'crisis', id);
  }
  function focusCrisis(id) {
    state.crisisFocus = id; state.tab = 'alerts'; renderTabs(); renderAll();
    const c = CRISES.find(x => x.id === id);
    if (c) map.flyToBounds([[c.bbox[0], c.bbox[1]], [c.bbox[2], c.bbox[3]]], { padding: [60, 60], maxZoom: 9, duration: 0.8 });
  }

  /* ------------------------------------------------------------------ agenda */
  function ensureCalendar(done) {
    if (window.VS_CALENDAR || ensureCalendar.failed) return done();
    loadScript('data/calendar.js').then(() => { if (!window.VS_CALENDAR) ensureCalendar.failed = true; done(); }, () => { ensureCalendar.failed = true; done(); });
  }
  // pays à majorité musulmane (fêtes religieuses calculées affichées dans leur fiche)
  const MUSLIM = new Set('AF AL AZ BH BD BN BF TD KM DJ EG GM GN ID IR IQ JO KZ XK KW KG LB LY MY MV ML MR MA NE NG OM PK PS QA SA SN SL SO SD SY TJ TN TR TM AE UZ EH YE'.split(' '));
  const agTypeOf = e => ['holiday', 'election', 'religious'].includes(e.type) ? e.type : 'other';
  const agPlace = e => e.iso ? flagImg(e.iso) + esc(countryName(e.iso) || e.iso) : esc(e.type === 'religious' ? t('ag_muslim') : t('ag_world'));
  const agTitle = e => loc(state.lang === 'fr' ? e.t_fr : (e.t_en || e.t_fr));
  function agendaItems(from, to, isos) {
    return (((window.VS_CALENDAR || {}).events) || []).filter(e => (e.e || e.d) >= from && e.d <= to && (!isos || !e.iso || isos.has(e.iso)));
  }
  function renderAgenda() {
    const el = $('#agenda-list');
    if (!window.VS_CALENDAR) { el.innerHTML = `<li class="empty">${esc(ensureCalendar.failed ? t('ag_missing') : t('ag_loading'))}</li>`; if (!ensureCalendar.failed) ensureCalendar(renderAgenda); return; }
    $('#ag-range').value = String(state.agRange); $('#ag-scope').value = state.agScope;
    $('#ag-types').innerHTML = Object.entries(t('ag_types')).map(([k, v]) => `<button class="chip" data-agt="${k}" aria-pressed="${state.agTypes.has(k)}">${esc(v)}</button>`).join('');
    const today = new Date().toISOString().slice(0, 10), end = new Date(Date.now() + state.agRange * 864e5).toISOString().slice(0, 10);
    const isos = state.agScope === 'watch' ? state.watch : null;
    const items = agendaItems(today, end, isos).filter(e => state.agTypes.has(agTypeOf(e)));
    const dated = items.filter(e => e.prec !== 'year'), undated = agendaItems(today, new Date(Date.now() + 400 * 864e5).toISOString().slice(0, 10), isos).filter(e => e.prec === 'year' && state.agTypes.has('election'));
    const byDay = {};
    dated.forEach(e => { const d = e.d < today ? today : e.d; (byDay[d] = byDay[d] || []).push(e); });
    const row = e => `<li class="ag-item"${e.iso ? ` data-country="${e.iso}"` : ''}><span class="ag-type ag-${agTypeOf(e)}">${esc(t('ag_type')[e.type] || t('ag_type').other)}</span>
      <div><div class="n">${agPlace(e)}</div><div class="s">${esc(agTitle(e))}${e.e && e.e !== e.d ? ` → ${esc(fmtDay(e.e))}` : ''}${e.prec === 'month' ? ` <span class="muted">(${esc(t('ag_month'))})</span>` : ''}</div>
      ${e.note_fr ? `<div class="muted small">${esc(state.lang === 'fr' ? e.note_fr : e.note_en || e.note_fr)}</div>` : ''}</div></li>`;
    el.innerHTML = (Object.keys(byDay).length ? Object.entries(byDay).sort().map(([d, list]) => `<li class="ag-day">${esc(new Date(d + 'T12:00:00').toLocaleDateString(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { weekday: 'short', day: 'numeric', month: 'short' }))}</li>${list.map(row).join('')}`).join('')
      : `<li class="empty">${t('ag_empty')}</li>`) + (undated.length ? `<li class="ag-day">${esc(t('ag_year'))}</li>` + undated.map(e => row({ ...e, t_fr: e.t_fr, prec: 'year' })).join('') : '');
  }
  /* Prestataires de services aux voyageurs (annuaire : docs/providers-lib.js, docs/data/providers.js) */
  function ensureProviders(done) {
    if (window.VS_PROVIDERS || ensureProviders.failed) return done();
    loadScript('data/providers.js').then(() => { if (!window.VS_PROVIDERS) ensureProviders.failed = true; done(); });
  }
  /* v0.39 : avis officiels sur l'espace aérien (EASA) et les eaux (MARAD) du pays ; sans effet sur le niveau de risque.
     Chaque ligne de l'avis est une rangée de la grille .adv (pas de <br>). */
  function transportSection(r) {
    const items = (r && r.transport) || [];
    if (!items.length) return '';
    const fmt = d => d ? new Date(d + 'T12:00:00Z').toLocaleDateString(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) : '';
    const li = i => {
      const zones = (i.regions || []).map(z => z[state.lang] || z.en).join(' · ');
      const meta = [i.source, zones, state.lang === 'en' ? i.note_en : i.note_fr, i.until ? t('tr_until', fmt(i.until)) : ''].filter(Boolean).join(' · ');
      return `<li class="adv"><span class="dot" style="background:${i.kind === 'air' ? '#2F6FB3' : '#0E7C86'}"></span><span>
        <strong>${esc(t(i.kind === 'air' ? 'tr_air' : 'tr_sea'))}</strong>
        <a href="${esc(i.url)}" target="_blank" rel="noopener">${esc([i.ref, loc(i.title)].filter(Boolean).join(' – '))}</a>
        <span style="color:var(--muted)">${esc(meta)}</span></span></li>`;
    };
    return `<div class="d-sec"><h3>${icon('route', 14)} ${esc(t('tr_title'))}</h3>${r.air ? `<p class="air-line">${esc(t('air_title') + (state.lang === 'en' ? ': ' : ' : ') + (state.lang === 'en' ? r.air.en : r.air.fr))}</p>` : ''}<ul class="mini-list">${items.map(li).join('')}</ul>
      <div class="hint">${esc(t('tr_hint'))}</div></div>`;
  }
  function providersSection(iso) {
    const AP = window.AngorProviders;
    if (!AP || !window.VS_PROVIDERS) return '';
    const list = AP.forCountry(iso, countryProps[iso]), counts = AP.byCategory(list), lang = state.lang;
    const groups = Object.keys((AP.data().groups) || {}), cats = AP.data().categories || {};
    const order = Object.keys(counts).sort((a, b) => groups.indexOf((cats[a] || {}).group) - groups.indexOf((cats[b] || {}).group) || counts[b].n - counts[a].n);
    const chip = c => `<button class="pv-chip" type="button" data-pvcat="${esc(c)}" data-iso="${esc(iso)}" style="--pv:${AP.tierColor(counts[c].best)}"
      title="${esc(AP.tierLabel(counts[c].best, lang))}"><span class="pv-dot"></span>${esc(AP.catLabel(c, lang))}<b>${counts[c].n}</b></button>`;
    return `<div class="d-sec pv-sec"><h3>${icon('shield-check', 14)} ${esc(t('pv_title', list.length))}</h3>
      ${order.length ? `<details class="d-more pv-more"${state.pvOpen ? ' open' : ''}><summary>${esc(t('pv_show', order.length))}</summary><div class="pv-chips">${order.map(chip).join('')}</div></details><div class="pv-list" id="pv-list" hidden></div>
      <div class="hint pv-legend">${['A', 'B', 'C', 'D', 'E'].map(x => `<span class="pv-dot" style="--pv:${AP.tierColor(x)}" title="${esc(AP.tierLabel(x, lang))}"></span>`).join('')} ${esc(t('pv_legend'))}</div>`
        : `<div class="hint">${esc(t('pv_none'))}</div>`}
      ${order.length ? `<button class="btn small pv-all" type="button" data-pb-iso="${esc(iso)}">${icon('handshake', 14)} ${esc(t('pb_all_country'))}</button>` : ''}
      <a class="pv-join" href="compte.html?type=provider">${esc(t('pv_join'))} →</a></div>`;
  }
  /* ------------------------------------------------------------------ onglet Prestataires (v0.22) : annuaire complet,
     recherche, pays, catégorie, portée (locaux / régionaux / mondiaux), vérifiés seulement */
  const normTxt = x => String(x || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  function renderProvidersTab() {
    const el = $('#pb'); if (!el) return;
    const AP = window.AngorProviders;
    if (!AP) return;
    if (!window.VS_PROVIDERS && !ensureProviders.failed) { el.innerHTML = `<p class="hint">…</p>`; ensureProviders(renderProvidersTab); return; }
    const st = state.pb, lang = state.lang, D0 = AP.data(), cats = D0.categories || {}, groups = D0.groups || {};
    if (el.dataset.lang !== lang) {   // commandes construites une fois (le champ de recherche garde le focus)
      el.dataset.lang = lang;
      const isos = Object.keys(countryProps).filter(iso => /^[A-Z]{2}$/.test(iso)).sort((a, b) => countryName(a).localeCompare(countryName(b), lang));
      el.innerHTML = `<div class="pb-ctrl">
        <label class="pb-search">${icon('search', 15)}<input type="search" id="pb-q" autocomplete="off" placeholder="${esc(t('pb_q'))}"></label>
        <div class="pb-row"><select id="pb-iso" class="pb-sel"><option value="">${esc(t('pb_country'))}</option>${isos.map(iso => `<option value="${iso}">${esc(countryName(iso))}</option>`).join('')}</select>
          <select id="pb-cat" class="pb-sel"><option value="">${esc(t('pb_cat'))}</option>${Object.keys(groups).map(g => `<optgroup label="${esc(groups[g][lang] || groups[g].fr)}">${Object.keys(cats).filter(c => cats[c].group === g)
            .map(c => `<option value="${c}">${esc(cats[c][lang] || cats[c].fr)}</option>`).join('')}</optgroup>`).join('')}</select></div>
        <div class="seg pb-scope" id="pb-scope" role="group"></div>
        <label class="switch"><input type="checkbox" id="pb-ver"><span>${esc(t('pb_verified'))}</span></label></div>
        <div class="pb-sum" id="pb-sum"></div><ul class="pb-list" id="pb-list"></ul>
        <div class="pb-foot"><p class="hint">${esc(t('pb_scope_hint'))} ${esc(t('pb_rank'))}</p>
          <div class="hint pv-legend">${['A', 'B', 'C', 'D', 'E'].map(x => `<span class="pv-dot" style="--pv:${AP.tierColor(x)}"></span>${x}`).join(' ')} · <a href="annuaire.html">${esc(t('m_legal'))}</a></div>
          <a class="pv-join" href="compte.html?type=provider">${esc(t('pv_join'))} →</a></div>`;
      $('#pb-q').addEventListener('input', ev => { st.q = ev.target.value; renderProvidersTab(); });
      $('#pb-iso').addEventListener('change', ev => { st.iso = ev.target.value; renderProvidersTab(); });
      $('#pb-cat').addEventListener('change', ev => { st.cat = ev.target.value; renderProvidersTab(); });
      $('#pb-ver').addEventListener('change', ev => { st.verified = ev.target.checked; renderProvidersTab(); });
      $('#pb-scope').addEventListener('click', ev => { const b = ev.target.closest('[data-scope]'); if (b) { st.scope = b.dataset.scope; renderProvidersTab(); } });
      $('#pb-sum').addEventListener('click', ev => { const o = ev.target.closest('[data-pb-open]'); if (o) { openCountry(o.dataset.pbOpen); closePanelMobile(); } });
      $('#pb-list').addEventListener('click', ev => { if (ev.target.closest('[data-pb-more]')) { st.shown += 60; renderProvidersTab(); return; } const c = ev.target.closest('[data-pb-country]'); if (c) { openCountry(c.dataset.pbCountry); closePanelMobile(); } });
    }
    $('#pb-q').value === st.q || ($('#pb-q').value = st.q);
    $('#pb-iso').value = st.iso; $('#pb-cat').value = st.cat; $('#pb-ver').checked = st.verified;
    const propsOf = iso => countryProps[iso];
    const base = st.iso ? AP.forCountry(st.iso, countryProps[st.iso]).map(p => Object.assign(p, { scope: AP.scopeOf(p, propsOf) })) : AP.catalogue(propsOf);
    const q = normTxt(st.q.trim());
    const hit = p => !q || normTxt([p.name, p.note, p.hq, ...p.categories.map(c => AP.catLabel(c, lang)), ...(p.countries || []).map(countryName), ...(p.regions || [])].join(' ')).includes(q);
    const filt = base.filter(p => (!st.cat || p.categories.includes(st.cat)) && (!st.verified || p.tier === 'A' || p.tier === 'B') && hit(p));
    const n = { all: filt.length, local: 0, regional: 0, global: 0 };
    filt.forEach(p => { n[p.scope] += 1; });
    $('#pb-scope').innerHTML = ['all', 'local', 'regional', 'global'].map(k => `<button type="button" data-scope="${k}" aria-pressed="${st.scope === k}"><span>${esc(t('pb_scope')[k])}</span><b>${n[k]}</b></button>`).join('');
    const list = st.scope === 'all' ? filt : filt.filter(p => p.scope === st.scope);
    $('#pb-sum').innerHTML = `${esc(t('pb_n', list.length))}${st.iso ? ` · ${flagImg(st.iso, 16)} ${esc(countryName(st.iso))} <button class="btn small" type="button" data-pb-open="${st.iso}">${esc(t('pb_open_country'))}</button>` : ''}`;
    const regions6 = 6;
    const cover = p => p.countries && p.countries.length
      ? `${p.countries.slice(0, 8).map(iso => `<button type="button" class="pb-flag" data-pb-country="${iso}" title="${esc(countryName(iso))}">${flagImg(iso, 18) || iso}</button>`).join('')}${p.countries.length > 8 ? `<span class="pb-more">+${p.countries.length - 8}</span>` : ''}`
      : p.regions && p.regions.length ? esc(p.regions.length >= regions6 ? t('pb_world') : p.regions.join(' · ')) : '';
    const key = [st.q, st.iso, st.cat, st.scope, st.verified].join('|');
    if (st.key !== key) { st.key = key; st.shown = 60; }
    $('#pb-list').innerHTML = list.length ? list.slice(0, st.shown).map(p => {
      const href = AP.link(p), self = p.source === 'self';
      return `<li class="pb-card">
        <div class="pb-h"><span class="pb-tier" style="--pv:${AP.tierColor(p.tier)}" title="${esc(AP.tierLabel(p.tier, lang))}">${esc(p.tier)}</span>
          <div class="pb-n"><div class="pb-name">${href ? `<a href="${esc(href)}" target="_blank" rel="noopener">${esc(p.name)}</a>` : esc(p.name)}</div>
            <div class="pb-m"><span class="pb-scope-b s-${p.scope}">${esc(t('pb_scope1')[p.scope])}</span>${p.city ? `<span>${icon('map-pin', 11)} ${esc(p.city)}</span>` : ''}${p.hq ? `<span>${esc(t('pb_hq'))} : ${esc(p.hq.length === 2 ? countryName(p.hq) || p.hq : p.hq)}</span>` : ''}${self ? `<span>${p.score}/100</span>` : `<span class="pb-unv">${esc(t('pv_unverified'))}</span>`}</div></div></div>
        <div class="pb-cats">${p.categories.slice(0, 5).map(c => `<span class="pb-cat${c === st.cat ? ' on' : ''}">${esc(AP.catLabel(c, lang))}</span>`).join('')}${p.categories.length > 5 ? `<span class="pb-cat more">+${p.categories.length - 5}</span>` : ''}</div>
        ${cover(p) ? `<div class="pb-cov">${icon('globe', 13)}<span>${cover(p)}</span></div>` : ''}
        ${p.note ? `<div class="pb-note">${esc(loc(p.note))}</div>` : ''}
        <div class="pb-a">${href ? `<a class="btn small" href="${esc(href)}" target="_blank" rel="noopener">${esc(self ? t('pb_sheet') : t('pb_site'))} ${icon('external-link', 12)}</a>` : ''}${p.linkedin ? `<a class="btn small ghost" href="${esc(p.linkedin)}" target="_blank" rel="noopener">LinkedIn</a>` : ''}</div></li>`;
    }).join('') + (list.length > st.shown ? `<li><button class="more" type="button" data-pb-more>${t('show_more', Math.min(60, list.length - st.shown))}</button></li>` : '')
      : `<li class="empty">${esc(t('pb_empty'))}</li>`;
  }
  function showProviderList(iso, cat) {
    const box = $('#pv-list'); if (!box) return;
    if (box.dataset.cat === cat && !box.hidden) { box.hidden = true; return; }
    const AP = window.AngorProviders, lang = state.lang;
    const list = AP.forCountry(iso, countryProps[iso]).filter(p => p.categories.includes(cat));
    box.dataset.cat = cat; box.hidden = false;
    box.innerHTML = `<div class="pv-list-h">${esc(AP.catLabel(cat, lang))}</div><ul class="mini-list">${list.map(p => {
      const href = AP.link(p);
      return `<li><span class="dot" style="background:${AP.tierColor(p.tier)}" title="${esc(AP.tierLabel(p.tier, lang))}"></span>
        <span class="t">${href ? `<a href="${esc(href)}" target="_blank" rel="noopener">${esc(p.name)}</a>` : esc(p.name)}
        <br><span class="pv-sub">${esc(p.tier === 'E' ? t('pv_unverified') : AP.tierLabel(p.tier, lang))}${p.city ? '&nbsp;· ' + esc(p.city) : p.hq ? '&nbsp;· ' + esc(p.hq) : ''}</span></span>
        <span class="w">${p.source === 'self' ? `${p.score}/100` : ''}</span></li>`;
    }).join('')}</ul>`;
  }
  function upcomingSection(iso) {
    if (!window.VS_CALENDAR) return '';
    const today = new Date().toISOString().slice(0, 10), end = new Date(Date.now() + 90 * 864e5).toISOString().slice(0, 10);
    const items = agendaItems(today, end, new Set([iso])).filter(e => e.iso === iso || (e.type === 'religious' && MUSLIM.has(iso))).slice(0, 8);
    const later = agendaItems(end, new Date(Date.now() + 400 * 864e5).toISOString().slice(0, 10), new Set([iso])).filter(e => e.iso === iso && e.type === 'election').slice(0, 2);
    const all = items.concat(later);
    return `<div class="d-sec"><h3>${icon('calendar', 14)} ${t('upcoming')}</h3>${all.length ? `<ul class="mini-list">${all.map(e => `<li><span class="dot ag-${agTypeOf(e)}"></span><span class="t">${esc(agTitle(e))}</span><span class="w">${e.prec === 'year' ? esc(e.d.slice(0, 4)) : esc(fmtDay(e.d))}</span></li>`).join('')}</ul>` : `<div class="hint">${t('no_upcoming')}</div>`}</div>`;
  }

  /* ------------------------------------------------------------------ traduction automatique */
  // 1) titres traduits par le robot (IA, quand la clé Anthropic est branchée) ; 2) sinon, traduction dans le
  // navigateur (API Translator de Chrome / Edge : sur l'appareil, gratuite, rien n'est envoyé) ; 3) sinon, texte original.
  const TR = { mem: {}, jobs: [], busy: false, tr: {}, same: new Set(), gesture: false, count: 0, enabled: store.get('vs-autotr', true) };
  try { TR.mem = JSON.parse(localStorage.getItem('vs-tr') || '{}') || {}; } catch (e) { TR.mem = {}; }
  const trSupported = () => 'Translator' in self;
  const trHash = s => { let h = 5381; for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0; return (h >>> 0).toString(36); };
  const OFFICIAL_EN = new Set(['USGS', 'GDACS', 'NASA EONET', 'WHO', 'NWS', 'CISA', 'NOAA NHC', 'Smithsonian GVP', 'Copernicus EMS', 'PTWC', 'NTWC', 'ECDC', 'GDELT', 'UCDP', 'NGA ASAM', 'JTWC']);
  function srcLangOf(x) {
    const l = String(x.lang || x.l || '').slice(0, 2).toLowerCase();
    if (l) return l;
    return OFFICIAL_EN.has(x.source) || String(x.source || '').startsWith('UCDP') ? 'en' : '';
  }
  function trHtml(text, src, robot) {
    if (robot) return esc(robot);
    if (!text) return '';
    const tgt = state.lang;
    const known = TR.enabled && window.AngorMem ? window.AngorMem(text, tgt) : '';
    if (known) return `<span class="trd" title="${esc(t('tr_original'))} : ${esc(text)}">${esc(known)}</span>`;
    if (!TR.enabled || src === tgt) return esc(text);
    const k = tgt + '|' + text;
    if (TR.mem[k]) return `<span class="trd" title="${esc(t('tr_original'))} : ${esc(text)}">${esc(TR.mem[k])}</span>`;
    if (trSupported() && !TR.same.has(k) && TR.count < 800) trQueue(text, src, tgt, k);
    return `<span data-trk="${trHash(k)}">${esc(text)}</span>`;
  }
  const ttl = x => x.std ? esc(evT(x)).replace(/ – /g, '\u00a0– ') : trHtml(x.title, srcLangOf(x), TR.enabled ? (state.lang === 'fr' ? x.title_fr : x.title_en) : null);
  function trQueue(text, src, tgt, k) {
    if (TR.jobs.some(j => j.k === k)) return;
    TR.jobs.push({ text, src, tgt, k });
    if (!TR.busy) setTimeout(trRun, 30);
  }
  async function trDetect(text) {
    if (!('LanguageDetector' in self)) return '';
    try { TR.det = TR.det || await self.LanguageDetector.create(); const r = await TR.det.detect(text); return r && r[0] && r[0].confidence > 0.5 ? r[0].detectedLanguage.slice(0, 2) : ''; } catch (e) { return ''; }
  }
  async function trGet(src, tgt) {
    const key = src + '>' + tgt;
    if (key in TR.tr) return TR.tr[key];
    let av = 'unavailable';
    try { av = await self.Translator.availability({ sourceLanguage: src, targetLanguage: tgt }); } catch (e) { /* paire inconnue */ }
    if (av === 'unavailable') return (TR.tr[key] = null);
    if (av !== 'available' && !(navigator.userActivation && navigator.userActivation.isActive)) { TR.gesture = true; return undefined; }  // téléchargement du modèle : il faut un clic
    TR.tr[key] = self.Translator.create({ sourceLanguage: src, targetLanguage: tgt }).catch(() => null);
    return TR.tr[key];
  }
  async function trRun() {
    if (TR.busy) return; TR.busy = true;
    const waiting = [];
    while (TR.jobs.length) {
      const j = TR.jobs.shift();
      const src = j.src || await trDetect(j.text);
      if (!src) { TR.same.add(j.k); continue; }  // langue inconnue : on laisse le texte original
      if (src === j.tgt) { TR.same.add(j.k); continue; }
      const tr = await trGet(src, j.tgt);
      if (tr === undefined) { waiting.push(j); continue; }
      if (!tr) { TR.same.add(j.k); continue; }
      try {
        const out = await tr.translate(j.text); TR.count++;
        if (out && out !== j.text) {
          TR.mem[j.k] = out;
          document.querySelectorAll(`[data-trk="${trHash(j.k)}"]`).forEach(el => { el.textContent = out; el.className = 'trd'; el.title = `${t('tr_original')} : ${j.text}`; el.removeAttribute('data-trk'); });
        } else TR.same.add(j.k);
      } catch (e) { TR.same.add(j.k); }
    }
    TR.jobs.push(...waiting); TR.busy = false;
    clearTimeout(TR.saveT); TR.saveT = setTimeout(() => {
      const ks = Object.keys(TR.mem); if (ks.length > 3000) ks.slice(0, ks.length - 3000).forEach(k => delete TR.mem[k]);
      try { localStorage.setItem('vs-tr', JSON.stringify(TR.mem)); } catch (e) { /* stockage plein */ }
    }, 1500);
  }
  // premier clic : autorise le téléchargement des modèles de traduction (exigé par le navigateur)
  document.addEventListener('pointerdown', () => { if (TR.gesture && TR.jobs.length) { TR.gesture = false; trRun(); } }, true);
  function bindAutoTr() {
    const b = $('#btn-autotr'); if (!b) return;
    const paint = () => { b.innerHTML = icon('languages', 17); b.classList.toggle('on', TR.enabled); b.title = t('tr_title'); b.setAttribute('aria-pressed', String(TR.enabled)); };
    paint();
    b.addEventListener('click', () => { TR.enabled = !TR.enabled; store.set('vs-autotr', TR.enabled); paint(); toast(t(TR.enabled ? 'tr_on' : 'tr_off')); renderAll(); reopenDrawer(); });
  }
  const googleTr = text => `https://translate.google.com/?sl=auto&tl=${state.lang}&text=${encodeURIComponent(text)}&op=translate`;

  /* ------------------------------------------------------------------ actualiser */
  const readGenerated = txt => ((txt || '').slice(0, 400).match(/"generated"\s*:\s*"([^"]+)"/) || [])[1] || '';
  async function latestGenerated() {
    if (window.AngorVault && window.AngorVault.active) return window.AngorVault.text('data/data.js').then(readGenerated, () => '');
    try { const r = await fetch('data/data.js?t=' + Date.now(), { cache: 'no-store' }); return r.ok ? readGenerated(await r.text()) : ''; } catch (e) { return ''; }
  }
  function nextAutoRun() {
    const d = new Date(); d.setSeconds(0, 0);
    d.setMinutes(d.getMinutes() < 30 ? 30 : 60); d.setMinutes(d.getMinutes() + 8);  // robot toutes les 30 min, ~8 min de collecte et de mise en ligne
    return d.toLocaleTimeString(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { hour: '2-digit', minute: '2-digit' });
  }
  function reloadView() {
    if (!(window.AngorVault && window.AngorVault.active)) ['data/data.js', 'data/calendar.js', 'data/reports.js', 'data/early_warning.js'].forEach(u => fetch(u, { cache: 'reload' }).catch(() => {}));
    setTimeout(() => location.replace(viewUrl()), 500);
  }
  function pollNewData(since) {
    clearInterval(pollNewData.t); const t0 = Date.now();
    $('#btn-refresh').classList.add('spin'); $('#btn-refresh').title = t('rf_wait');
    pollNewData.t = setInterval(async () => {
      const g = await latestGenerated();
      if (g && g > since) { clearInterval(pollNewData.t); $('#btn-refresh').classList.remove('spin'); toast(t('rf_ready'), 0, { label: t('rf_show'), fn: reloadView }); }
      else if (Date.now() - t0 > 20 * 60000) { clearInterval(pollNewData.t); $('#btn-refresh').classList.remove('spin'); $('#btn-refresh').title = t('rf_title'); }
    }, 40000);
  }
  async function forceRefresh() {
    const btn = $('#btn-refresh'); if (btn.classList.contains('spin') && pollNewData.t) { toast(t('rf_running')); return; }
    btn.classList.add('spin'); toast(t('rf_checking'), 0);
    const cur = (D && D.generated) || '';
    const g = await latestGenerated();
    if (g && g > cur) { toast(t('rf_new')); reloadView(); return; }
    const A = window.AngorAccount;
    if (A && A.enabled && ACC.profile && ACC.profile.status === 'approved') {
      try {
        const r = await A.fn('trigger-collect', {});
        if (r && (r.status === 'started' || r.status === 'running')) { toast(t(r.status === 'started' ? 'rf_started' : 'rf_running'), 9000); pollNewData(cur); return; }
        toast(t('rf_recent'), 6000);
      } catch (e) { toast(t('rf_err'), 5000); }
    } else toast(t('rf_uptodate', fmtDate(cur), nextAutoRun()), 8000);
    btn.classList.remove('spin');
  }

  /* ------------------------------------------------------------------ rapports */
  function ensureReports(done) {
    if (window.VS_REPORTS || ensureReports.failed) return done();
    loadScript('data/reports.js').then(() => { if (!window.VS_REPORTS) ensureReports.failed = true; done(); });
  }
  const REP_TYPE_COLORS = { think_tank: '#2F5D62', io: '#6F9F98', ngo: '#A8322A', gov: '#7A4E6E', consultancy: '#B8862F', media: '#5E5A52' };   // v0.151 : charte
  const repOrg = r => ((window.VS_REPORTS || {}).orgs || {})[r.o] || { n: r.o, type: 'think_tank' };
  function reportRow(r) {
    const o = repOrg(r), geo = (r.c || []).slice(0, 4).map(iso => `<button class="rep-geo" data-rep-geo="${iso}" title="${esc(countryName(iso) || iso)}">${flagImg(iso)}${esc(countryName(iso) || iso)}</button>`).join('');
    return `<li class="rep-item"><a href="${esc(r.u)}" target="_blank" rel="noopener">
      <div class="m"><span class="rep-org" style="--c:${REP_TYPE_COLORS[o.type] || '#4A5A6B'}">${esc(o.n)}</span><span>${esc(fmtDay(r.d.slice(0, 10)))}</span>${r.l && r.l !== state.lang ? `<span class="muted">${esc(r.l.toUpperCase())}</span>` : ''}</div>
      <div class="t">${trHtml(r.t, r.l)}</div>${r.s ? `<div class="s">${trHtml(r.s, r.l)}</div>` : ''}</a>
      ${geo || (r.th || []).length ? `<div class="rep-tags">${geo}${(r.th || []).slice(0, 2).map(th => `<span class="rep-th">${esc((t('rep_themes') || {})[th] || th)}</span>`).join('')}</div>` : ''}</li>`;
  }
  function renderReports() {
    const el = $('#rep-list'), R = window.VS_REPORTS;
    if (!R) { el.innerHTML = `<li class="empty">${esc(ensureReports.failed ? t('rep_missing') : t('rep_loading'))}</li>`; if (!ensureReports.failed) ensureReports(renderReports); return; }
    const S = state.rep, items = R.items || [];
    // listes de choix : pays et régions présents, avec leur nombre de publications
    const cc = {}, rc = {};
    items.forEach(r => { (r.c || []).forEach(c => { cc[c] = (cc[c] || 0) + 1; }); (r.r || []).forEach(x => { rc[x] = (rc[x] || 0) + 1; }); });
    const regs = t('rep_regions') || {};
    $('#rep-geo').innerHTML = `<option value="">${esc(t('rep_all_geo'))}</option>` +
      (Object.keys(rc).length ? `<optgroup label="${esc(t('rep_regions_h'))}">${Object.entries(rc).sort((a, b) => b[1] - a[1]).map(([k, n]) => `<option value="r:${k}">${esc(regs[k] || k)} (${n})</option>`).join('')}</optgroup>` : '') +
      `<optgroup label="${esc(t('rep_countries_h'))}">${Object.entries(cc).sort((a, b) => (countryName(a[0]) || a[0]).localeCompare(countryName(b[0]) || b[0])).map(([k, n]) => `<option value="${k}">${esc(countryName(k) || k)} (${n})</option>`).join('')}</optgroup>`;
    $('#rep-type').innerHTML = `<option value="">${esc(t('rep_all_type'))}</option>` + Object.entries(t('rep_types') || {}).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join('');
    $('#rep-theme').innerHTML = `<option value="">${esc(t('rep_all_theme'))}</option>` + Object.entries(t('rep_themes') || {}).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join('');
    $$('#rep-period option').forEach(o => { o.textContent = t('rep_days', o.value); });
    $('#rep-geo').value = S.geo; $('#rep-type').value = S.type; $('#rep-theme').value = S.theme; $('#rep-period').value = S.period; $('#rep-q').value = S.q;
    const since = new Date(Date.now() - (+S.period || 365) * 864e5).toISOString();
    const q = norm(S.q || '').trim();
    const list = items.filter(r => r.d >= since
      && (!S.geo || (S.geo.startsWith('r:') ? (r.r || []).includes(S.geo.slice(2)) : (r.c || []).includes(S.geo)))
      && (!S.type || repOrg(r).type === S.type) && (!S.theme || (r.th || []).includes(S.theme))
      && (!q || norm(`${r.t} ${r.s} ${repOrg(r).n} ${(r.c || []).map(countryName).join(' ')}`).includes(q)));
    $('#rep-count').textContent = t('rep_count', list.length, new Set(list.map(r => repOrg(r).n)).size);
    el.innerHTML = list.length ? list.slice(0, S.shown).map(reportRow).join('') + (list.length > S.shown ? `<li><button class="btn small" data-rep-more>${esc(t('rep_more'))}</button></li>` : '')
      : `<li class="empty">${esc(t('rep_none'))}</li>`;
  }
  /* Villes du pays (fiche détaillée chargée à la demande) : niveau analyste ou activité des incidents sur 90 j */
  function ensureDetail(iso, done) {
    if ((window.VS_CDETAIL || {})[iso] || (ensureDetail.failed || new Set()).has(iso)) return done();
    loadScript(`data/country/${iso}.js?v=${encodeURIComponent(String((D && D.generated) || '').slice(0, 13))}`).then(done, () => { (ensureDetail.failed = ensureDetail.failed || new Set()).add(iso); });
  }
  function citiesSection(iso) {
    const dt = (window.VS_CDETAIL || {})[iso];
    if (!dt || !(dt.cities || []).length) return '';
    const act = [t('ci_none'), t('ci_low'), t('ci_mod'), t('ci_high'), t('ci_vhigh')];
    return `<div class="d-sec"><h3>${icon('building', 14)} ${t('ci_title')}</h3><ul class="mini-list">${dt.cities.map(c => {
      const lvl = c.note ? c.note.level : null;
      return `<li><span class="dot" style="background:${lvl ? riskColor(lvl) : ['var(--risk0)', 'var(--risk2)', 'var(--risk3)', 'var(--risk4)', 'var(--risk5)'][c.stats.level]}"></span>
        <a class="t" href="report.html#${iso}/ville-${esc(c.name.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim().replace(/ /g, '-'))}" target="_blank" rel="noopener">${esc(state.lang === 'fr' ? (c.name_fr || c.name) : c.name)}${c.capital ? ` <span style="color:var(--muted)">· ${t('ci_capital')}</span>` : ''}</a>
        <span class="w">${lvl ? `${t('ci_level')} ${lvl}` : esc(act[c.stats.level])} · ${c.stats.n90}</span></li>`; }).join('')}</ul><div class="hint">${t('ci_hint')}</div></div>`;
  }
  function reportsSection(iso) {
    const R = window.VS_REPORTS; if (!R) return '';
    const list = (R.items || []).filter(r => (r.c || []).includes(iso)).slice(0, 4);
    if (!list.length) return '';
    return `<div class="d-sec"><h3>${icon('book-open-text', 14)} ${t('rep_country')}</h3><ol class="rep-list compact">${list.map(reportRow).join('')}</ol>
      <button class="btn small" data-rep-country="${iso}">${esc(t('rep_all_country'))}</button></div>`;
  }

  /* ------------------------------------------------------------------ trajets surveillés */
  function cityPoint(name) {
    const k = norm(name).trim(); if (!k) return null;
    const c = PARTS.buddy.CITY_INDEX.find(x => x.key === k) || PARTS.buddy.CITY_INDEX.find(x => x.key.startsWith(k));
    return c ? [c.lat, c.lon, c.name, c.iso] : null;
  }
  function saveCorridor(c) {
    state.localCorridors.push(c); store.set('vs-corridors', state.localCorridors);
    computeProximity(); renderAll(); toast(t('cor_saved'));
    map.flyToBounds(L.latLngBounds(c.points), { padding: [60, 60], duration: 0.8 });
  }
  function startDrawing() {
    state.drawing = []; $('#app').classList.add('picking'); closePanelMobile();
    $('#draw-bar').hidden = false; renderDrawBar();
  }
  function renderDrawBar() {
    $('#draw-bar').innerHTML = `<span>${esc(t('cor_draw_hint'))}</span><strong>${esc(t('cor_points', state.drawing.length))}</strong>
      <button class="btn small primary" id="draw-finish"${state.drawing.length < 2 ? ' disabled' : ''}>${esc(t('cor_finish'))}</button><button class="btn small" id="draw-cancel">${esc(t('cancel'))}</button>`;
  }
  function stopDrawing(keep) {
    const pts = state.drawing; state.drawing = null; $('#draw-bar').hidden = true; $('#app').classList.remove('picking'); renderSiteLayer();
    if (keep && pts && pts.length >= 2) {
      saveCorridor({ name: $('#cor-name').value.trim() || `${t('on_route')} ${state.localCorridors.length + 1}`, points: pts.map(p => [+p[0].toFixed(4), +p[1].toFixed(4)]),
        buffer_km: +$('#cor-buffer').value || 25, min_severity: 1 });
      $('#corridor-form').hidden = true;
    }
  }
  function bindCorridors() {
    $('#btn-add-corridor').addEventListener('click', () => { $('#corridor-form').hidden = !$('#corridor-form').hidden; ensureBuddyData(); $('#cor-draw').innerHTML = icon('map', 14) + esc(t('cor_draw')); });
    $('#corridor-form').addEventListener('submit', async ev => {
      ev.preventDefault(); await ensureBuddyData();
      const names = [$('#cor-from').value, ...$('#cor-via').value.split(','), $('#cor-to').value].map(x => x.trim()).filter(Boolean);
      const pts = [];
      for (const n of names) { const p = cityPoint(n); if (!p) { toast(t('cor_city_err', n), 5000); return; } pts.push([p[0], p[1]]); }
      if (pts.length < 2) return;
      saveCorridor({ name: $('#cor-name').value.trim() || names[0] + ' – ' + names[names.length - 1], points: pts, buffer_km: +$('#cor-buffer').value || 25, min_severity: 1 });
      $('#corridor-form').hidden = true; $('#corridor-form').reset();
    });
    $('#cor-cancel').addEventListener('click', () => { $('#corridor-form').hidden = true; });
    $('#cor-draw').addEventListener('click', startDrawing);
    $('#draw-bar').addEventListener('click', ev => { if (ev.target.closest('#draw-finish')) stopDrawing(true); if (ev.target.closest('#draw-cancel')) stopDrawing(false); });
    map.on('click', ev => { if (!state.drawing) return; state.drawing.push([ev.latlng.lat, L.Util.wrapNum(ev.latlng.lng, [-180, 180], true)]); renderSiteLayer(); renderDrawBar(); });
    $('#corridor-list').addEventListener('click', ev => {
      const del = ev.target.closest('[data-cdel]');
      if (del) { state.localCorridors.splice(+del.dataset.cdel.slice(1), 1); store.set('vs-corridors', state.localCorridors); computeProximity(); renderAll(); return; }
      const row = ev.target.closest('[data-cor]'); const c = row && allCorridors().find(x => x.key === row.dataset.cor);
      if (c) { map.flyToBounds(L.latLngBounds(c.points), { padding: [60, 60], duration: 0.8 }); closePanelMobile(); }
    });
  }

  /* Quatre espaces (barre de gauche), chacun avec ses sous-onglets */
  PARTS.briefing = window.AngorAppBriefing(HUB);   // docs/app-briefing.js : Mon briefing : ce qui a changé pour mes pays et mes sites
  const { PROF, PROFILES_UI, SPACES, SPACE_ICON, TAB_ICON, bindBrief, clearNotifs, gotoSpace, poiForm, renderAlerts, renderBrief, renderCountries, renderFilters,
    renderHealth, renderLegend, renderMap, renderNews, renderSevSummary, renderSiteLayer, renderSites, renderTabs, setCollapsed, setProfile, spaceOf,
    tabBadge, toggleMorePop } = PARTS.briefing;

  PARTS.fiches = window.AngorAppFiches(HUB);   // docs/app-fiches.js : fiches pays et incidents, analyses, export de la liste
  const { closeAnalytics, closeDrawer, expButtons, exportEvents, exportList, openCountry, openDrawer, openEvent, openHealth, renderAnalytics, reopenDrawer } = PARTS.fiches;

  /* ------------------------------------------------------------------ recherche */
  /* Recherche unique : pays, villes, incidents, rapports, vos sites. */
  /* Palette Ctrl+K (v0.81, P0 n° 8 ; idée reprise de World Monitor, aucun code repris) : la recherche trouve aussi les
     onglets, les actions, les crises en cours et les points chauds ; flèches haut et bas, Entrée ; Ctrl+K, Cmd+K ou « / »
     l'ouvrent de partout, vide = accès rapide. */
  const paletteTabs = () => Object.values(SPACES).flat().map(k => ({ k, label: k === 'analytics' ? t('analytics') : t('tab_' + k) }));
  const PALETTE_ACTS = [['buddy', 'message-circle'], ['reliable', 'shield-check'], ['theme', 'moon'], ['lang', 'globe'], ['refresh', 'refresh-cw'], ['help', 'circle-help']];
  function runSearch(q) {
    const box = $('#search-results');
    const n = norm(q || '').trim();
    const head = k => `<div class="sr-h">${esc(t(k))}</div>`;
    const tabBtn = x => `<button data-tab-go="${x.k}">${icon(TAB_ICON[x.k] || 'layout-list', 14)}${esc(x.label)}<span class="kind">${esc(t('sr_tabs'))}</span></button>`;
    const actBtn = ([k, ic]) => `<button data-act="${k}">${icon(ic, 14)}${esc(t('act_' + k))}<span class="kind">${esc(t('sr_actions'))}</span></button>`;
    if (n.length < 2) {
      if (!box.dataset.palette) { box.hidden = true; return; }
      const hot = HOT.slice(0, 3).map(h => `<button data-country="${h.iso}">${icon('flame', 14)}${flagImg(h.iso)}${esc(countryName(h.iso) || h.iso)}<span class="kind">${esc(t('sr_hot'))}</span></button>`);
      box.innerHTML = head('sr_quick') + paletteTabs().slice(0, 6).map(tabBtn).join('') + PALETTE_ACTS.slice(0, 3).map(actBtn).join('') + (hot.length ? head('sr_hot') + hot.join('') : '');
      box.hidden = false; markSearch(0); return;
    }
    const has = txt => norm(txt || '').includes(n);
    const cs = COUNTRIES.features.map(f => f.properties).filter(p => has(p.name_fr) || has(p.name_en) || (p.iso2 || '').toLowerCase() === n).slice(0, 4)
      .map(p => `<button data-country="${p.iso2}">${RISK[p.iso2] ? `<span class="pill" style="background:${riskColor(RISK[p.iso2].level)}">${RISK[p.iso2].level}</span>` : ''}${flagImg(p.iso2)}${esc(p['name_' + state.lang])}<span class="kind">${t('country')}</span></button>`);
    const sites = allSites().concat(allCorridors()).filter(x => has(x.name)).slice(0, 3)
      .map(x => `<button data-site-key="${esc(x.key)}">${icon(x.kind === 'corridor' ? 'route' : 'building-2', 14)}${esc(x.name)}<span class="kind">${esc(t('sr_sites'))}</span></button>`);
    const cities = (n.length >= 3 ? PARTS.buddy.CITY_INDEX.filter(c => c.key.startsWith(n)).slice(0, 4) : [])
      .map(c => `<button data-city="${c.lat},${c.lon}">${flagImg(c.iso)}${esc(c.name)}<span class="kind">${esc(countryName(c.iso) || c.iso)}</span></button>`);
    const es = EVENTS.filter(e => !e._false && (has(e.title) || has(e.place) || has(e.headline) || has(e.title_fr) || has(e.title_en)))
      .sort((a, b) => b._t - a._t).slice(0, 6)
      .map(e => `<button data-event="${esc(e.id)}"><span class="pill" style="background:${sevColor(e.severity)}">${e.severity}</span>${ttl(e)}<span class="kind">${esc(when(e))}</span></button>`);
    const rs = ((window.VS_REPORTS || {}).items || []).filter(r => has(r.t) || has((repOrg(r) || {}).n) || (r.c || []).some(c => has(countryName(c)))).slice(0, 4)
      .map(r => `<button data-report-url="${esc(r.u)}">${icon('book-open-text', 14)}${trHtml(r.t, r.l)}<span class="kind">${esc(repOrg(r).n)}</span></button>`);
    const tabs = paletteTabs().filter(x => has(x.label)).slice(0, 4).map(tabBtn);
    const acts = PALETTE_ACTS.filter(([k]) => has(t('act_' + k))).slice(0, 3).map(actBtn);
    const crs = CRISES.filter(c => has(crisisTitle(c)) || has(countryName(c.country))).slice(0, 3)
      .map(c => `<button data-crisis-go="${esc(c.id)}">${icon('activity', 14)}${flagImg(c.country)}${esc(crisisTitle(c))}<span class="kind">${esc(t('sr_crises'))}</span></button>`);
    const blocks = [[cs, 'sr_countries'], [tabs, 'sr_tabs'], [acts, 'sr_actions'], [crs, 'sr_crises'], [sites, 'sr_sites'], [cities, 'sr_cities'], [es, 'sr_events'], [rs, 'sr_reports']].filter(([l]) => l.length);
    box.innerHTML = blocks.map(([l, k]) => head(k) + l.join('')).join('') || `<div class="empty">—</div>`;
    box.hidden = false; markSearch(0);
  }
  function markSearch(i) {
    const bs = $$('#search-results button'); if (!bs.length) return;
    const k = (i + bs.length) % bs.length;
    bs.forEach((b, j) => b.classList.toggle('kb', j === k));
    $('#search-results').dataset.sel = k;
    if (i !== 0) bs.at(k).scrollIntoView({ block: 'nearest' });
  }
  function openPalette() {
    const input = $('#search-input'); if (!input) return;
    prepareSearch(); $('#search-results').dataset.palette = '1'; input.focus(); input.select(); runSearch(input.value);
  }
  function prepareSearch() {  // villes et rapports chargés au premier usage de la recherche
    if (!PARTS.buddy.CITY_INDEX.length) ensureBuddyData().then(() => { const i = $('#search-input'); if (i.value) runSearch(i.value); });
    if (!window.VS_REPORTS && !ensureReports.failed) ensureReports(() => { const i = $('#search-input'); if (i.value) runSearch(i.value); });
  }

  /* ------------------------------------------------------------------ interactions */
  let markPeriod = null;
  function applyI18n() {
    document.documentElement.lang = state.lang;
    $$('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
    $$('[data-i18n-placeholder]').forEach(el => { el.placeholder = t(el.dataset.i18nPlaceholder); });
    $('#btn-lang').textContent = state.lang === 'fr' ? 'EN' : 'FR';
    $$('#period-menu button[data-h]').forEach(b => { b.innerHTML = `<span>${esc(t('period_long')[b.dataset.h])}</span><span class="pm-short">${esc(t('period_lbl')[b.dataset.h])}</span>`; });
    if (typeof markPeriod === 'function') markPeriod();
    $$('#ag-range option').forEach(o => { o.textContent = t('ag_range')[o.value]; });
    if ($('#btn-help')) { $('#btn-help').setAttribute('title', t('help')); $('#btn-help').setAttribute('aria-label', t('help')); $('#btn-help').setAttribute('href', helpPage()); }
  }
  function applyTheme(animate) {
    if (animate) { document.documentElement.classList.add('theme-anim'); setTimeout(() => document.documentElement.classList.remove('theme-anim'), 450); }   // v0.152 : fondu
    document.documentElement.dataset.theme = state.theme;
    Object.keys(SEVC).forEach(k => delete SEVC[k]);
    $('#btn-theme').innerHTML = icon(state.theme === 'dark' ? 'sun-medium' : 'moon');
    setBasemap();
    riskLayer.setStyle(f => countryStyle(f.properties.iso2));
  }
  function persist() {
    if (GUEST.on) { store.set('vs-lang', state.lang); store.set('vs-theme', state.theme); return; }
    store.set('vs-hours', state.hours); store.set('vs-sev', state.sev); store.set('vs-cats', [...state.cats]);
    store.set('vs-hideauto', state.hideAuto); store.set('vs-reliable', state.reliable); store.set('vs-lang', state.lang); store.set('vs-theme', state.theme); store.set('vs-basemap', state.basemap); store.set('vs-clayer', state.countryLayer);
    store.set('vs-watch', [...state.watch]);
  }
  /* Analyses sur plusieurs années : lignes compactes de la base historique (jusqu'à la veille de sa création) */
  function ensureHistory(done) {
    const [a0] = windowBounds();
    if (!HIDX || a0 > HIST_UNTIL) return done();
    const y0 = isFinite(a0) ? new Date(a0).getUTCFullYear() : 0;
    const need = Object.keys(HIDX.years || {}).filter(y => +y >= y0 && !histYears.has(y));
    if (!need.length) return done();
    toast(t('loading_hist'), 0);
    let left = need.length;
    need.forEach(y => {
      const sc = document.createElement('script');
      sc.src = `data/history/stats-${y}.js`;
      sc.onload = sc.onerror = () => {
        histYears.add(y);
        const d = (window.VS_HIST || {})[y];
        if (d) {
          d.rows.forEach(r => HIST.push({ _t: r[0] * 864e5 + 432e5, country: r[1] || null, category: HIDX.cats[r[2]], severity: r[3],
            source: HIDX.srcs[r[4]], tags: HTAGS[r[5] & 3], confidence: r[5] & 2 ? 'high' : r[5] & 4 ? 'low' : 'medium', place: d.places[r[6]] || '', hist: true }));
          delete window.VS_HIST[y];
        }
        if (--left === 0) { $('#toast').hidden = true; done(); }
      };
      document.head.appendChild(sc);
    });
  }
  /** Données des analyses : base historique jusqu'à sa date de fin, puis la veille en direct. */
  function analyticsPool() {
    const live = EVENTS.filter(e => !e.hist && e._t > HIST_UNTIL);
    return HIST.length ? HIST.concat(live) : live;
  }
  function ensureOlder(done) {
    if (!olderPending()) return done();
    olderWait.push(done);
    if (olderStep === 'loading') return;
    olderStep = 'loading'; toast(t('loading_archive'), 0);
    loadScript('data/data_older.js').then(() => {
      const list = window.VS_DATA_OLDER;
      if (Array.isArray(list)) {
        const known = new Set(EVENTS.map(e => e.id));
        list.forEach(e => { if (!known.has(e.id)) EVENTS.push(e); });
        window.VS_DATA_OLDER = null; olderStep = 'done'; computeProximity();
      } else olderStep = 'todo';   // fichier absent ou hors ligne : on réessaiera au prochain besoin
      $('#toast').hidden = true;
      olderWait.splice(0).forEach(f => f());
    });
  }
  const ensureOlderP = () => new Promise(r => ensureOlder(r));
  /* Historique au-delà de 30 jours : archives mensuelles chargées seulement si la période l'exige */
  const loadedMonths = new Set();
  function ensureArchives(done) {
    const [a] = windowBounds();
    if (olderPending() && a < OLDER_UNTIL) return ensureOlder(() => ensureArchives(done));
    const inWin = m => Date.parse(m + '-01T00:00:00Z') + 31 * 864e5 >= a;
    const need = Object.keys((D && D.archives) || {}).filter(m => !loadedMonths.has(m) && inWin(m)).map(m => ['a', m])
      .concat(Object.keys((HIDX && HIDX.map_months) || {}).filter(m => !loadedMonths.has('h' + m) && inWin(m)).map(m => ['h', m]));
    if (!need.length) return done();
    toast(t('loading_archive'), 0);
    let left = need.length;
    need.forEach(([kind, m]) => {
      loadScript(kind === 'a' ? `data/archive/${m}.js` : `data/history/map/${m}.js`).then(() => {
        loadedMonths.add(kind === 'a' ? m : 'h' + m);
        const known = new Set(EVENTS.map(e => e.id));
        const list = kind === 'a' ? (window.VS_ARCHIVE || {})[m] : (window.VS_HMAP || {})[m];
        (list || []).forEach(e => { if (!known.has(e.id)) { if (kind === 'h') e.hist = true; EVENTS.push(e); } });
        if (kind === 'h' && window.VS_HMAP) delete window.VS_HMAP[m];
        if (--left === 0) { computeProximity(); $('#toast').hidden = true; done(); }
      });
    });
  }
  function refresh() { persist(); state.limit = 60; ensureArchives(renderAll); }

  function bind() {
    bindBrief();
    $('#search .search-ico').innerHTML = icon('search');
    $('#drawer-close').innerHTML = icon('x');
    $('#btn-panel').innerHTML = icon('list');
    $('#basemap').value = state.basemap;
    markPeriod = () => {
      $$('#period-menu button[data-h]').forEach(x => x.setAttribute('aria-selected', String(!state.range && String(state.hours) === x.dataset.h)));
      $('#btn-range').setAttribute('aria-selected', String(!!state.range));
      $('#btn-range').innerHTML = icon('calendar', 15) + `<span>${esc(state.range ? periodLabel() : t('range_custom'))}</span>`;
      $('#period-btn').innerHTML = icon('clock', 15) + `<span class="pb-l">${esc(state.range ? periodLabel() : t('period_long')[state.hours] || periodLabel())}</span><span class="pb-s">${esc(state.range ? periodLabel() : periodLabel())}</span>` + icon('chevron-down', 14);
    };
    const periodMenu = open => {
      const m = $('#period-menu'); m.hidden = !open; $('#period-btn').setAttribute('aria-expanded', String(open));
      if (!open) return;
      $('#range-pop').hidden = true;
      const cur = m.querySelector('[aria-selected="true"]'); if (cur) cur.focus();
    };
    $('#period-btn').addEventListener('click', ev => { ev.stopPropagation(); periodMenu($('#period-menu').hidden); });
    $$('#period-menu button[data-h]').forEach(b => b.addEventListener('click', () => {
      state.hours = b.dataset.h === 'all' ? 'all' : +b.dataset.h; state.range = null; $('#range-pop').hidden = true; periodMenu(false); markPeriod(); refresh();
    }));
    $('#btn-range').addEventListener('click', ev => { ev.stopPropagation(); periodMenu(false); $('#range-pop').hidden = false; const f = $('#range-from'); if (f) f.focus(); });
    $('#period-menu').addEventListener('keydown', ev => {
      const items = $$('#period-menu button'); const i = items.indexOf(document.activeElement);
      if (ev.key === 'ArrowDown') { ev.preventDefault(); items[(i + 1) % items.length].focus(); }
      else if (ev.key === 'ArrowUp') { ev.preventDefault(); items[(i - 1 + items.length) % items.length].focus(); }
      else if (ev.key === 'Escape') { periodMenu(false); $('#period-btn').focus(); }
    });
    document.addEventListener('click', ev => {
      if (!ev.target.closest('#period-menu') && !ev.target.closest('#period-btn')) periodMenu(false);
      if (!ev.target.closest('#range-pop') && !ev.target.closest('#btn-range') && !ev.target.closest('#period-btn')) $('#range-pop').hidden = true;
    });
    $('#range-pop').addEventListener('submit', ev => {
      ev.preventDefault();
      const parse = v => { v = v.trim(); const m = v.match(/^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})$/); return m ? `${m[3]}-${m[2].padStart(2, '0')}-${m[1].padStart(2, '0')}` : (/^\d{4}-\d{2}-\d{2}$/.test(v) ? v : null); };
      const from = parse($('#range-from').value), to = parse($('#range-to').value);
      if (!from || !to || from > to) { toast(t('range_err')); return; }
      state.range = { from, to }; $('#range-pop').hidden = true; markPeriod(); refresh();
    });
    $('#range-pick-from').addEventListener('change', ev => { const [y, m, d] = ev.target.value.split('-'); $('#range-from').value = `${d}/${m}/${y}`; });
    $('#range-pick-to').addEventListener('change', ev => { const [y, m, d] = ev.target.value.split('-'); $('#range-to').value = `${d}/${m}/${y}`; });
    markPeriod();
    // v0.67 : un second clic sur l'espace actif replie le panneau (la carte prend la place) ; un clic le rouvre
    $('.tabs').addEventListener('click', ev => {
      if (ev.target.closest('#rail-more')) { ev.stopPropagation(); toggleMorePop(); return; }
      const b = ev.target.closest('button[data-space]'); if (!b) return;
      const app = $('#app'), same = b.dataset.space === spaceOf(state.tab);
      if (same && !app.classList.contains('panel-collapsed')) setCollapsed(true);
      else { setCollapsed(false); if (!same) gotoSpace(b.dataset.space); }
    });
    $('#notif-clear').addEventListener('click', clearNotifs);
    $('#subtabs').addEventListener('click', ev => { const b = ev.target.closest('button[data-tab]'); if (b) { state.tab = b.dataset.tab; renderTabs(); } });
    const mpop = $('#more-pop');
    if (mpop) {
      mpop.addEventListener('click', ev => {
        ev.stopPropagation();
        const sp = ev.target.closest('[data-more-space]'), pr = ev.target.closest('[data-profile]');
        if (sp) { toggleMorePop(false); setCollapsed(false); gotoSpace(sp.dataset.moreSpace); }
        else if (pr) { toggleMorePop(false); setProfile(pr.dataset.profile); }
      });
      document.addEventListener('click', ev => { if (!mpop.hidden && !ev.target.closest('#more-pop')) toggleMorePop(false); });
      document.addEventListener('keydown', ev => { if (ev.key === 'Escape' && !mpop.hidden) toggleMorePop(false); });
    }
    $('#sev-summary').addEventListener('click', ev => {
      const b = ev.target.closest('[data-sev]'); if (!b) return;
      const s = +b.dataset.sev; state.sev[s] = !state.sev[s];
      if (![1, 2, 3, 4].some(x => state.sev[x])) state.sev = { 1: true, 2: true, 3: true, 4: true };
      refresh();
    });
    $('#filter-groups').addEventListener('click', ev => {
      const chip = ev.target.closest('[data-cat]');
      const all = ev.target.closest('[data-gall]'); const none = ev.target.closest('[data-gnone]');
      const keysOf = g => Object.entries(TAX.categories).filter(([, c]) => c.group === g).map(([k]) => k);
      if (chip) { const k = chip.dataset.cat; state.cats.has(k) ? state.cats.delete(k) : state.cats.add(k); }
      else if (all) keysOf(all.dataset.gall).forEach(k => state.cats.add(k));
      else if (none) keysOf(none.dataset.gnone).forEach(k => state.cats.delete(k));
      else return;
      ev.preventDefault(); refresh();
    });
    $('#only-ongoing').addEventListener('change', ev => { state.onlyOngoing = ev.target.checked; refresh(); });
    $('#ongoing-list').addEventListener('click', ev => {
      const e = ev.target.closest('[data-event]'); const c = ev.target.closest('[data-country]');
      if (e) { openEvent(e.dataset.event); closePanelMobile(); } else if (c && c.dataset.country) { openCountry(c.dataset.country); closePanelMobile(); }
    });
    $('#only-sites').addEventListener('change', ev => { state.onlySites = ev.target.checked; refresh(); });
    $('#hide-auto').addEventListener('change', ev => { state.hideAuto = ev.target.checked; refresh(); });
    $('#reliable-chip').addEventListener('click', () => { state.reliable = !state.reliable; refresh(); });
    $('#only-verified').addEventListener('change', ev => { state.onlyVerified = ev.target.checked; refresh(); });
    $('#only-watch').addEventListener('change', ev => { state.onlyWatch = ev.target.checked; if (state.onlyWatch && !state.watch.size) toast(t('watch_empty')); refresh(); });
    $('#country-sort').value = state.countrySort;
    $('#country-sort').addEventListener('change', ev => { state.countrySort = ev.target.value; renderCountries(); });
    $('#country-watch').addEventListener('click', () => { state.countryWatch = !state.countryWatch; renderCountries(); });
    $('#watch-copy').addEventListener('click', () => copyText(JSON.stringify([...state.watch]), t('watch_copied'), 9000));
    bindShare();
    bindCorridors();
    bindGng();
    $('#btn-help').innerHTML = icon('circle-help', 17);
    $('#chrono-all').addEventListener('click', () => { state.chronoAll = !state.chronoAll; renderChrono(); });
    $('#chrono-list').addEventListener('click', ev => { const c = ev.target.closest('[data-crisis]'); if (c) { openCrisis(c.dataset.crisis); closePanelMobile(); } });
    $('#focus-bar').addEventListener('click', ev => { if (ev.target.closest('#focus-exit')) { state.crisisFocus = null; renderAll(); } });
    $('#ag-range').addEventListener('change', ev => { state.agRange = +ev.target.value; renderAgenda(); });
    $('#ag-scope').addEventListener('change', ev => { state.agScope = ev.target.value; if (state.agScope === 'watch' && !state.watch.size) toast(t('watch_empty')); renderAgenda(); });
    $('#ag-types').addEventListener('click', ev => { const b = ev.target.closest('[data-agt]'); if (!b) return; const k = b.dataset.agt; state.agTypes.has(k) ? state.agTypes.delete(k) : state.agTypes.add(k); renderAgenda(); });
    $('#agenda-list').addEventListener('click', ev => { const c = ev.target.closest('[data-country]'); if (c) { openCountry(c.dataset.country); closePanelMobile(); } });
    $('#sort').value = state.sort;
    $('#sort').addEventListener('change', ev => { state.sort = ev.target.value; store.set('vs-sort', state.sort); renderAlerts(visible()); });
    $('#group-sit').checked = state.groupSits;
    $('#group-sit').addEventListener('change', ev => { state.groupSits = ev.target.checked; store.set('vs-group-sit', state.groupSits); renderAlerts(visible()); });
    $('#btn-export').addEventListener('click', exportList);
    const exf = $('#btn-export-fmt');
    if (exf) exf.addEventListener('click', ev => { const b = ev.target.closest('[data-exp-list]'); if (b) exportEvents(sorted(visible()), b.dataset.expList, t('tab_alerts')); });
    $('#alert-list').addEventListener('click', ev => {
      if (ev.target.id === 'more') { state.limit += 60; renderAlerts(visible()); return; }
      const sb = ev.target.closest('[data-sit]');
      if (sb) { const id = sb.dataset.sit; if (state.openSits.has(id)) state.openSits.delete(id); else state.openSits.add(id); renderAlerts(visible()); return; }
      const li = ev.target.closest('.alert'); if (li) { openEvent(li.dataset.id); closePanelMobile(); }
    });
    $('#country-list').addEventListener('click', ev => { const li = ev.target.closest('[data-iso]'); if (li) { openCountry(li.dataset.iso); closePanelMobile(); } });
    $('#country-filter').addEventListener('input', ev => { state.countryFilter = ev.target.value; renderCountries(); });
    $('#news-filter').addEventListener('input', ev => { state.newsFilter = ev.target.value; renderNews(); });
    $('#rep-q').addEventListener('input', ev => { state.rep.q = ev.target.value; state.rep.shown = 60; renderReports(); });
    ['geo', 'type', 'theme', 'period'].forEach(k => $('#rep-' + k).addEventListener('change', ev => { state.rep[k] = ev.target.value; state.rep.shown = 60; renderReports(); }));
    $('#rep-list').addEventListener('click', ev => {
      const m = ev.target.closest('[data-rep-more]'); if (m) { state.rep.shown += 60; renderReports(); return; }
      const c = ev.target.closest('[data-rep-geo]'); if (c) { ev.preventDefault(); state.rep.geo = c.dataset.repGeo; state.rep.shown = 60; renderReports(); }
    });
    $('#drawer').addEventListener('click', ev => {
      if (ev.target.closest('#toggle-analyst')) { state.analyst = !state.analyst; store.set('vs-analyst', state.analyst); renderAnalystBar(); renderAll(); openHealth(); return; }
      const tr = ev.target.closest('[data-tg-restore]');
      if (tr) {   // faux refus du contrôle d'entrée : décision « validé » exportée dans verified.json, appliquée à la collecte suivante
        LOCAL_V[tr.dataset.tgRestore] = { status: 'verified', note: t('tg_restore_note'), date: new Date().toISOString().slice(0, 10) };
        store.set('vs-verified-local', LOCAL_V); renderAnalystBar(); openHealth();
        const d = $('#drawer .tg-recent'); if (d) d.open = true; return;
      }
      const wtd = ev.target.closest('[data-wtd]');
      if (wtd) { const e = EVENTS.find(x => x.id === wtd.dataset.wtd); if (e) { toggleBuddy(true); buddy.focus = e; sendBuddy(t('wtd_q', evT(e), loc(e.place) || countryName(e.country) || '')); } return; }
      const exc = ev.target.closest('[data-exp-country]');
      if (exc) { const iso = exc.dataset.expCountry, since = Date.now() - 7 * 864e5;
        exportEvents(EVENTS.filter(e => e.country === iso && e._t >= since && !hiddenByReliable(e)).sort((a, b) => b._t - a._t), exc.dataset.fmt, countryName(iso) || iso); return; }
      const wkd = ev.target.closest('[data-wk-day]');
      if (wkd) { const { days, by } = weekData(wkd.dataset.wkIso), i = +wkd.dataset.wkDay, sec = wkd.closest('.wk-sec'), on = wkd.classList.contains('on');
        sec.querySelectorAll('.wk-day.on').forEach(b => b.classList.remove('on'));
        if (!on) wkd.classList.add('on');
        sec.querySelector('.wk-list').innerHTML = on ? weekList(weekData(wkd.dataset.wkIso).evs, t('wk_top')) : weekList(by[i], t('wk_of', wkDay(days[i], true)));
        return; }
      const wka = ev.target.closest('[data-wk-ai]');
      if (wka) { weekAi(wka.dataset.wkAi, wka); return; }
      const hev = ev.target.closest('[data-hot-ev]');
      if (hev) { ev.preventDefault(); openEvent(hev.dataset.hotEv); return; }
      const pcl = ev.target.closest('[data-ctxload]');
      if (pcl) { ensureOlder(() => openEvent(pcl.dataset.ctxload, false)); return; }
      const c = ev.target.closest('[data-country]'); const e = ev.target.closest('[data-event]'); const z = ev.target.closest('[data-zoom]');
      const aq = ev.target.closest('[data-aq]');
      if (aq) { aq.disabled = true; analystAction(aq.dataset.aq, aq.dataset.id, true); return; }
      const w = ev.target.closest('[data-watch]'); const an = ev.target.closest('[data-an]');
      const cr = ev.target.closest('[data-crisis]'); const fo = ev.target.closest('[data-focus]');
      if (fo) { focusCrisis(fo.dataset.focus); return; }
      const pv = ev.target.closest('[data-pvcat]'); if (pv) { showProviderList(pv.dataset.iso, pv.dataset.pvcat); return; }
      const pa = ev.target.closest('[data-pb-iso]'); if (pa) { Object.assign(state.pb, { iso: pa.dataset.pbIso, cat: '', q: '', scope: 'all' }); state.tab = 'providers'; renderTabs(); $('#app').classList.add('panel-open'); if (window.innerWidth <= 860) closeDrawer(); return; }
      if (cr) { ev.preventDefault(); openCrisis(cr.dataset.crisis); return; }
      const rg = ev.target.closest('[data-rep-country],[data-rep-geo]');
      if (rg) { ev.preventDefault(); Object.assign(state.rep, { geo: rg.dataset.repCountry || rg.dataset.repGeo, q: '', shown: 60, period: '365' });
        state.tab = 'reports'; renderTabs(); $('#app').classList.add('panel-open'); return; }
      if (w) { toggleWatch(w.dataset.watch); return; }
      if (an) { analystAction(an.dataset.an, an.dataset.id); return; }
      if (c) { ev.preventDefault(); openCountry(c.dataset.country); }
      else if (e) openEvent(e.dataset.event);
      else if (z) { const x = EVENTS.find(y => y.id === z.dataset.zoom); if (x) map.flyTo([x.lat, x.lon], 9, { duration: 0.8 }); }
    });
    $('#drawer-close').addEventListener('click', closeDrawer);
    $('#health').addEventListener('click', openHealth);
    $('#btn-analytics').addEventListener('click', () => {
      if (state.analytics) { closeAnalytics(); return; }
      state.analytics = true; $('#btn-analytics').classList.add('on'); closeDrawer(); renderAnalytics();
    });
    $('#analytics').addEventListener('click', ev => {
      if (ev.target.closest('#a-close')) closeAnalytics();
      else if (ev.target.closest('#af-group-btn')) { state.aGroupOpen = !state.aGroupOpen; $('#af-group-pop').hidden = !state.aGroupOpen; $('#af-group-btn').setAttribute('aria-expanded', String(state.aGroupOpen)); }
      else if (ev.target.closest('#af-group-clear')) { state.aGroups = []; state.aGroupOpen = true; renderAnalytics(); }
      else if (state.aGroupOpen && !ev.target.closest('#af-group-pop')) { state.aGroupOpen = false; const p = $('#af-group-pop'); if (p) p.hidden = true; }
    });
    $('#legend').addEventListener('click', ev => { if (ev.target.closest('#legend-toggle')) { state.legendOpen = !state.legendOpen; store.set('vs-legend', state.legendOpen); renderLegend(); } });
    $('#analytics').addEventListener('change', ev => {
      const id = ev.target.id;
      if (id === 'af-country') state.aCountry = ev.target.value;
      else if (ev.target.closest('#af-group-pop')) {
        const v = ev.target.value;
        state.aGroups = ev.target.checked ? [...new Set(state.aGroups.concat(v))] : state.aGroups.filter(x => x !== v);
        state.aGroupOpen = true;
      }
      else if (id === 'af-sev') state.aSev = +ev.target.value;
      else if (id === 'af-source') state.aSource = ev.target.value;
      else if (id === 'af-auto') state.aAuto = ev.target.checked;
      else return;
      renderAnalytics();
    });
    $('#btn-lang').addEventListener('click', () => { state.lang = state.lang === 'fr' ? 'en' : 'fr'; persist(); applyI18n(); renderAll(); reopenDrawer(); if (window.AngorVault && window.AngorVault.setLang) window.AngorVault.setLang(state.lang).then(() => { renderAll(); reopenDrawer(); }); if (window.AngorEW) window.AngorEW.refresh(); if (window.AngorFS) window.AngorFS.refresh();
      const gl = baseLayer && baseLayer.getMaplibreMap && baseLayer.getMaplibreMap(); if (gl) tuneLabels(gl); });
    $('#btn-theme').addEventListener('click', () => { state.theme = state.theme === 'dark' ? 'light' : 'dark'; persist(); applyTheme(true); renderAll(); reopenDrawer(); if (window.AngorEW) window.AngorEW.refresh(); if (window.AngorFS) window.AngorFS.refresh(); });
    $('#btn-panel').addEventListener('click', () => $('#app').classList.toggle('panel-open'));
    $('#lyr-events').addEventListener('change', ev => ev.target.checked ? map.addLayer(cluster) : map.removeLayer(cluster));
    $('#country-layer').value = state.countryLayer;
    $('#country-layer').addEventListener('change', ev => { state.countryLayer = ev.target.value; persist(); refreshRiskStyle(); renderLegend(); });
    $('#lyr-sites').addEventListener('change', ev => ev.target.checked ? map.addLayer(sitesLayer) : map.removeLayer(sitesLayer));
    $('#basemap').addEventListener('change', ev => { state.basemap = ev.target.value; fallbackBasemap.done = false; persist(); setBasemap(); });

    const input = $('#search-input');
    input.addEventListener('focus', prepareSearch, { once: true });
    input.addEventListener('input', () => runSearch(input.value));
    input.addEventListener('keydown', ev => {
      const sel = +($('#search-results').dataset.sel || 0);
      if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); markSearch(sel + (ev.key === 'ArrowDown' ? 1 : -1)); return; }
      if (ev.key === 'Enter') { const b = $$('#search-results button').at(sel) || $('#search-results button'); if (b) b.click(); }
    });
    input.addEventListener('blur', () => setTimeout(() => { delete $('#search-results').dataset.palette; }, 200));
    document.addEventListener('keydown', ev => {
      const typing = /^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName || '') || (document.activeElement || {}).isContentEditable;
      if ((ev.key === 'k' || ev.key === 'K') && (ev.ctrlKey || ev.metaKey)) { ev.preventDefault(); openPalette(); }
      else if (ev.key === '/' && !typing) { ev.preventDefault(); openPalette(); }
    });
    $('#search-results').addEventListener('click', ev => {
      const c = ev.target.closest('[data-country]'); const e = ev.target.closest('[data-event]');
      const ci = ev.target.closest('[data-city]'), rp = ev.target.closest('[data-report-url]'), si = ev.target.closest('[data-site-key]');
      if (c) openCountry(c.dataset.country); if (e) openEvent(e.dataset.event);
      const tg = ev.target.closest('[data-tab-go]'), ac = ev.target.closest('[data-act]'), cr = ev.target.closest('[data-crisis-go]');
      if (tg) { state.tab = tg.dataset.tabGo; renderTabs(); $('#app').classList.add('panel-open'); closeDrawer(); }
      if (cr) openCrisis(cr.dataset.crisisGo);
      if (ac) {
        const k = ac.dataset.act;
        if (k === 'buddy') toggleBuddy(true);
        else if (k === 'reliable') { state.reliable = !state.reliable; refresh(); toast(state.reliable ? t('rel_on', 0) : t('rel_off')); }
        else if (k === 'theme') $('#btn-theme').click();
        else if (k === 'lang') $('#btn-lang').click();
        else if (k === 'refresh') forceRefresh();
        else if (k === 'help') location.href = helpPage();
      }
      if (ci) { const [la, lo] = ci.dataset.city.split(',').map(Number); map.flyTo([la, lo], 10, { duration: 0.8 }); closePanelMobile(); }
      if (rp) window.open(rp.dataset.reportUrl, '_blank', 'noopener');
      if (si) { const x = allSites().concat(allCorridors()).find(y => y.key === si.dataset.siteKey);
        if (x) { state.tab = 'sites'; renderTabs(); if (x.points) map.flyToBounds(L.latLngBounds(x.points), { padding: [60, 60], duration: 0.8 }); else map.flyTo([x.lat, x.lon], 10, { duration: 0.8 }); } }
      $('#search-results').hidden = true; input.value = '';
    });
    document.addEventListener('click', ev => { if (!ev.target.closest('#search')) $('#search-results').hidden = true; });
    document.addEventListener('keydown', ev => { if (ev.key === 'Escape') { closeDrawer(); closeAnalytics(); $('#search-results').hidden = true; stopPicking(); } });

    // sites
    $('#btn-add-site').addEventListener('click', () => { state.picking = true; state.pickKind = 'site'; $('#app').classList.add('picking'); closePanelMobile(); toast(t('pick_site'), 0); });
    $('#btn-add-poi').addEventListener('click', () => { state.picking = true; state.pickKind = 'poi'; $('#app').classList.add('picking'); closePanelMobile(); toast(t('pick_poi'), 0); });
    $('#poi-cats').addEventListener('click', ev => {
      const g = ev.target.closest('[data-poi-group]'); if (!g) return;
      const boxes = [...g.parentElement.querySelectorAll('input')], all = boxes.every(b => b.checked);
      boxes.forEach(b => { b.checked = !all; });
    });
    $('#poi-all').addEventListener('click', () => {
      const boxes = [...$$('#poi-cats input')], all = boxes.every(b => b.checked);
      boxes.forEach(b => { b.checked = !all; }); $('#poi-all').textContent = all ? t('poi_all') : t('poi_none');
    });
    map.on('click', ev => {
      if (!state.picking) return;
      state.pick = ev.latlng; stopPicking();
      $('#site-form').hidden = false; $('#site-name').value = ''; poiForm(state.pickKind === 'poi'); $('#site-name').focus();
      $('#site-coords').textContent = `${ev.latlng.lat.toFixed(4)}, ${ev.latlng.lng.toFixed(4)}`;
      state.tab = 'sites'; renderTabs(); $('#app').classList.add('panel-open');
    });
    $('#site-form').addEventListener('submit', ev => {
      ev.preventDefault();
      if (!state.pick) return;
      const poi = state.pickKind === 'poi';
      const item = { name: $('#site-name').value.trim() || (poi ? t('poi_badge') : 'Site'), lat: +state.pick.lat.toFixed(4), lon: +L.Util.wrapNum(state.pick.lng, [-180, 180], true).toFixed(4),
        radius_km: +$('#site-radius').value || 25, min_severity: poi ? +$('#poi-minsev').value || 1 : 1 };
      if (poi) { item.kind = 'poi'; item.categories = [...$$('#poi-cats input:checked')].map(b => b.value); }
      state.localSites.push(item);
      store.set('vs-sites', state.localSites); state.pick = null; state.pickKind = null; $('#site-form').hidden = true;
      computeProximity(); renderAll(); toast(t(poi ? 'poi_saved' : 'site_saved'));
    });
    $('#site-cancel').addEventListener('click', () => { $('#site-form').hidden = true; state.pick = null; });
    $('#site-list').addEventListener('click', ev => {
      const del = ev.target.closest('[data-del]');
      if (del) { state.localSites.splice(+del.dataset.del.slice(1), 1); store.set('vs-sites', state.localSites); computeProximity(); renderAll(); return; }
      const row = ev.target.closest('.site-row'); if (row) { map.flyTo([+row.dataset.lat, +row.dataset.lon], 9, { duration: 0.8 }); closePanelMobile(); }
    });
    $('#btn-import-sites').addEventListener('click', openImport);
    $('#btn-export-sites').addEventListener('click', () => {
      const sites = allSites().map(({ origin, key, ...s }) => s);
      const corridors = allCorridors().map(({ origin, key, kind, radius_km, ...c }) => ({ ...c, buffer_km: c.buffer_km || radius_km }));
      const blob = new Blob([JSON.stringify({ sites, corridors }, null, 2)], { type: 'application/json' });
      const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'sites.local.json';
      document.body.appendChild(a); a.click(); a.remove(); toast(t('export_done'), 6000);
    });
  }
  /** Import des sites en CSV (v0.104) : lecture, contrôle et aperçu dans import-sites.js ; ici, l'ajout au navigateur et au compte. */
  function openImport() {
    const A = window.AngorAccount, p = ACC.profile;
    window.AngorImport.open({
      lang: state.lang, countries: Object.values(countryProps), aliases: ALIASES, countryAt: countryAtPoint, existing: allSites, load: loadScript, toast,
      add(sites) {
        state.localSites.push(...sites); store.set('vs-sites', state.localSites); computeProximity(); renderAll();
        map.flyToBounds(L.latLngBounds(sites.map(s => [s.lat, s.lon])), { padding: [60, 60], maxZoom: 9, duration: 0.8 });
      },
      account: A && p && p.status === 'approved' ? async sites => {   // profil relu : on complète, sans écraser un ajout fait ailleurs
        const cur = (await A.profile()).sites || [], key = s => `${s.name}|${s.lat}|${s.lon}`, seen = new Set(cur.map(key));
        ACC.profile = await A.updateProfile({ sites: cur.concat(sites.filter(s => !seen.has(key(s)))) }) || ACC.profile;
      } : null,
    });
  }
  function stopPicking() { state.picking = false; $('#app').classList.remove('picking'); $('#toast').hidden = true; }
  function closePanelMobile() { if (window.innerWidth <= 860) { $('#app').classList.remove('panel-open'); renderMobileNav(); } }



  /* ------------------------------------------------------------------ mobile : barre de navigation basse */
  const MOBILE = () => window.innerWidth <= 860;
  function buildMobileNav() {
    const nav = document.createElement('nav');
    nav.className = 'mnav'; nav.id = 'mnav'; nav.setAttribute('aria-label', 'Navigation');
    document.body.appendChild(nav);
    const menu = document.createElement('div');
    menu.className = 'mmenu'; menu.id = 'mmenu'; menu.hidden = true;
    document.body.appendChild(menu);
    nav.addEventListener('click', ev => {
      ev.stopPropagation();  // le menu est reconstruit : la cible serait détachée pour l'écouteur du document
      const b = ev.target.closest('[data-m]'); if (!b) return;
      const m = b.dataset.m;
      if (m === 'more') { menu.hidden = !menu.hidden; renderMobileNav(); return; }
      menu.hidden = true;
      if (m === 'map') { $('#app').classList.remove('panel-open'); closeAnalytics(); }
      else if (m === spaceOf(state.tab) && $('#app').classList.contains('panel-open')) $('#app').classList.remove('panel-open');   // v0.67
      else { gotoSpace(m); $('#app').classList.add('panel-open'); closeDrawer(); }
      renderMobileNav();
    });
    menu.addEventListener('click', ev => {
      ev.stopPropagation();
      const b = ev.target.closest('[data-mm]'); if (!b) return;
      const k = b.dataset.mm; menu.hidden = true;
      if (k.startsWith('sp:')) { gotoSpace(k.slice(3)); $('#app').classList.add('panel-open'); closeDrawer(); }
      else if (k.startsWith('prof:')) setProfile(k.slice(5));
      else if (['countries', 'news', 'agenda', 'sites', 'reports', 'trends', 'providers'].includes(k)) { state.tab = k; renderTabs(); $('#app').classList.add('panel-open'); closeDrawer(); }
      else if (k === 'analytics') { $('#app').classList.remove('panel-open'); $('#btn-analytics').click(); }
      else if (k === 'refresh') forceRefresh();
      else if (k === 'reliable') { state.reliable = !state.reliable; refresh(); toast(state.reliable ? t('rel_on', 0) : t('rel_off')); }
      else if (k === 'analyst') { state.analyst = !state.analyst; store.set('vs-analyst', state.analyst); renderAnalystBar(); renderAll(); reopenDrawer(); }
      else if (k === 'lang') $('#btn-lang').click();
      else if (k === 'theme') $('#btn-theme').click();
      else if (k === 'share') $('#btn-share').click();
      else if (k === 'install' && installEvt) { installEvt.prompt(); installEvt = null; }
      renderMobileNav();
    });
    document.addEventListener('click', ev => { if (!ev.target.closest('#mmenu') && !ev.target.closest('#mnav')) { if (!menu.hidden) { menu.hidden = true; renderMobileNav(); } } });
    renderMobileNav();
  }
  function renderMobileNav() {
    renderAcctMenu();
    const nav = $('#mnav'), menu = $('#mmenu'); if (!nav) return;
    const open = $('#app').classList.contains('panel-open');
    const cur = !menu.hidden ? 'more' : !open ? 'map' : spaceOf(state.tab);
    nav.innerHTML = [['map', 'map', 'm_map'], ...PROF().spaces.slice(0, 4).map(k => [k, SPACE_ICON[k], 'sp_' + k])]
      .map(([k, ic, lb]) => { const n = SPACES[k] ? SPACES[k].reduce((a, x) => a + tabBadge(x), 0) : 0;
        return `<button data-m="${k}" class="${cur === k ? 'on' : ''}" aria-label="${esc(t(lb))}">${icon(ic, 22)}<span>${esc(t(lb))}</span>${n ? `<b class="nb">${n}</b>` : ''}</button>`; }).join('')
      + `<button data-m="more" class="${cur === 'more' ? 'on' : ''}" aria-label="${esc(t('m_more'))}">${icon('list', 22)}<span>${esc(t('m_more'))}</span></button>`;
    const acc = window.AngorAccount && window.AngorAccount.enabled;
    const extra = Object.keys(SPACES).filter(k => !PROF().spaces.slice(0, 4).includes(k));
    menu.innerHTML = [...extra.map(k => ['sp:' + k, SPACE_ICON[k], t('sp_' + k)]), ['refresh', 'refresh-cw', t('rf_title').split(' :')[0].split(':')[0]], ['reliable', state.reliable ? 'shield-check' : 'shield', state.reliable ? t('rel_off').split(' (')[0] : t('rel_on', 0)],
      ['analyst', 'clipboard-check', t('an_menu')], ['share', 'share-2', t('share')], ...(acc ? [['account', 'users', t('m_account')]] : []),
      ...(ACC.ops ? [['ops', 'radar', t('m_ops')]] : []), ...(ACC.profile && ACC.profile.role === 'admin' ? [['admin', 'shield', t('m_admin')]] : []), ['help', 'circle-help', t('help')], ['legal', 'scale', t('m_legal')],
      ['lang', 'globe', state.lang === 'fr' ? 'English' : 'Français'], ['theme', state.theme === 'dark' ? 'sun-medium' : 'moon', state.theme === 'dark' ? 'Clair' : 'Sombre'],
      ...(installEvt ? [['install', 'download', t('m_install')]] : []),
      ...Object.keys(PROFILES_UI).map(k => ['prof:' + k, k === state.profile ? 'check' : 'layout-dashboard', `${t('mp_profile')} : ${t('prof')[k]}`])]
      .map(([k, ic, lb]) => k === 'account' ? `<a class="mm" href="compte.html">${icon(ic, 20)}<span>${esc(lb)}</span></a>` : k === 'admin' ? `<a class="mm" href="admin.html">${icon(ic, 20)}<span>${esc(lb)}</span></a>`
        : k === 'ops' ? `<a class="mm" href="coordination.html">${icon(ic, 20)}<span>${esc(lb)}</span></a>`
        : k === 'help' ? `<a class="mm" href="${helpPage()}">${icon(ic, 20)}<span>${esc(lb)}</span></a>`
        : k === 'legal' ? `<a class="mm" href="legal.html">${icon(ic, 20)}<span>${esc(lb)}</span></a>` : `<button class="mm" data-mm="${k}">${icon(ic, 20)}<span>${esc(lb)}</span></button>`).join('');
  }
  /* Couches repliables sur mobile */
  function bindLayersToggle() {
    const card = $('#layers');
    const btn = document.createElement('button');
    btn.className = 'layers-toggle'; btn.type = 'button'; btn.innerHTML = icon('layers', 18) + `<span>${esc(t('layers_btn'))}</span>`;
    card.prepend(btn);
    btn.addEventListener('click', () => card.classList.toggle('open'));
  }

  /* ------------------------------------------------------------------ application installable (PWA) */
  let installEvt = null;
  window.addEventListener('beforeinstallprompt', ev => { ev.preventDefault(); installEvt = ev; renderMobileNav(); });
  if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').catch(() => {});
  /* v0.105 : hors ligne, un bandeau reste affiché (pas un simple message) avec l'âge de la situation enregistrée ; au
     retour du réseau, il disparaît et, si une collecte plus récente a été publiée entre-temps, on propose de l'afficher. */
  function offlineBar() {
    let bar = $('#offline-bar');
    const off = !navigator.onLine && !!D;
    document.body.classList.toggle('is-offline', off);
    if (!off) { if (bar) bar.hidden = true; return; }
    if (!bar) { bar = document.createElement('div'); bar.id = 'offline-bar'; bar.setAttribute('role', 'status'); document.body.appendChild(bar); }
    bar.hidden = false;
    bar.innerHTML = `${icon('wifi-off')}<span>${esc(t('offline', fmtDate(D.generated)))} ${esc(t('off_age', ago(D.generated)))}</span>`;
  }
  async function backOnline() {
    offlineBar();
    if (!D) return;
    const g = await latestGenerated();
    if (g && g > (D.generated || '')) toast(t('rf_ready'), 0, { label: t('rf_show'), fn: reloadView });
  }
  window.addEventListener('offline', offlineBar);
  window.addEventListener('online', backOnline);
  setInterval(() => { if (!navigator.onLine) offlineBar(); }, 60000);   // l'âge affiché avance

  PARTS.compte = window.AngorAppCompte(HUB);   // docs/app-compte.js : compte, préférences enregistrées, safety check
  const { ACC, countryAtPoint, initAccount, renderAcctMenu } = PARTS.compte;

  PARTS.suivis = window.AngorAppSuivis(HUB);   // docs/app-suivis.js : Pulse, cotation, vérification, suivis, partage, aide à la décision de voyage
  const { LOCAL_V, admBadge, admText, analystAction, analystPanel, applyLocalDecisions, bindGng, bindShare, buddyExtras, copyText, countryFacts, gngAi, hotChip,
    hotSection, openGng, openQueue, regionName, renderAnalystBar, riskTrendChip, toggleWatch, trendOf, trendSection, verBadge, viewUrl, weekAi, weekData,
    weekList, weekSection, wkDay } = PARTS.suivis;

  PARTS.buddy = window.AngorAppBuddy(HUB);   // docs/app-buddy.js : My travel buddy
  const { ALIASES, bindBuddy, buddy, collect, contextText, ensureBuddyData, li, loadScript, mdToHtml, norm, renderBuddy, sendBuddy, toggleBuddy } = PARTS.buddy;

  /* ------------------------------------------------------------------ mode visiteur (v0.21)
     Sans compte validé, seule la carte des évènements s'affiche : pas de panneau, de filtres, de couches, de fiches pays ni
     de détail (une bulle résume l'évènement et invite à se connecter). Les comptes ne sont actifs que si Supabase est
     configuré (sinon, usage local : outil complet). « vs-member » mémorise sur l'appareil qu'un compte validé s'y est
     connecté, pour éviter un affichage visiteur à chaque ouverture ; il est effacé à la déconnexion (account.js). */
  const GUEST = { on: false, pending: false };
  (function guestInitial() {
    const A = window.AngorAccount, V = window.AngorVault;
    if (!A || !A.enabled) return;
    if (V && V.active) { GUEST.on = V.mode !== 'member'; GUEST.pending = V.mode === 'pending'; }   // décision du coffre (accès réel aux données)
    else GUEST.on = !A.session || !store.get('vs-member', false);
    if (!GUEST.on) return;
    Object.assign(state, { hours: 168, range: null, sev: { 1: true, 2: true, 3: true, 4: true }, cats: new Set(Object.keys(TAX.categories)),
      onlySites: false, onlyOngoing: false, onlyVerified: false, onlyWatch: false, hideAuto: false, reliable: true, crisisFocus: null,
      analyst: false, tab: 'alerts', localSites: [], localCorridors: [] });
  })();
  function applyGuest() {
    document.body.classList.toggle('guest', GUEST.on);
    let cta = $('#guest-cta');
    if (!GUEST.on) { if (cta) cta.remove(); return; }
    map.removeLayer(riskLayer); map.removeLayer(sitesLayer);
    if (!cta) { cta = document.createElement('div'); cta.id = 'guest-cta'; cta.className = 'guest-cta'; $('.top-right').prepend(cta); }
    cta.innerHTML = GUEST.pending
      ? `<a class="btn ghost" href="compte.html">${icon('clock', 15)}<span>${esc(t('g_pending'))}</span></a>`
      : `<a class="btn ghost g-signup" href="compte.html?mode=signup">${esc(t('g_signup'))}</a><a class="btn primary" href="compte.html">${icon('log-in', 15)}<span>${esc(t('g_login'))}</span></a>`;
    let tag = $('#guest-tag');
    if (!tag) { tag = document.createElement('span'); tag.id = 'guest-tag'; tag.className = 'guest-tag'; $('.brand').appendChild(tag); }
    const gm = D && D.guest_mode, gs = (D && D.guest_scope) || {};
    tag.textContent = gm === 'teaser' ? t('g_teaser').replace('{d}', gs.days || 3) : gm === 'off' ? t('g_off') : t('g_tag');
    if (gm === 'off' && !GUEST.pending && !$('#guest-off')) {   // carte réservée : invitation au centre de la carte
      const box = document.createElement('div');
      box.id = 'guest-off';
      box.setAttribute('style', 'position:absolute;inset:0;z-index:500;display:grid;place-items:center;pointer-events:none;padding:16px');
      box.innerHTML = `<div style="pointer-events:auto;max-width:420px;background:var(--surface,#fff);color:var(--ink,#13263D);border-radius:16px;padding:22px;box-shadow:0 12px 40px rgba(0,0,0,.25)">
        <h2 style="margin:0 0 8px;font-size:19px">${esc(t('g_off'))}</h2><p style="margin:0 0 14px">${esc(t('g_off_text'))}</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap"><a class="btn primary" href="compte.html">${esc(t('g_login'))}</a><a class="btn ghost" href="compte.html?mode=signup">${esc(t('g_signup'))}</a></div></div>`;
      (document.getElementById('map') || document.body).appendChild(box);
    }
  }
  /** Changement de statut (connexion validée, déconnexion, compte non validé) : on recharge la carte dans le bon mode. */
  function setMember(ok) {
    store.set('vs-member', ok);
    if (ok === GUEST.on) { location.reload(); return true; }   // membre affiché en visiteur, ou l'inverse
    return false;
  }
  function guestPopup(e) {
    const place = loc(e.place) || countryName(e.country) || t('at_sea');
    L.popup({ className: 'vs-gpop', maxWidth: 300, minWidth: 240, offset: [0, -10], autoPanPadding: [20, 70] }).setLatLng([e.lat, e.lon]).setContent(`
      <div class="gp"><div class="gp-k"><span class="gp-ico" style="--c:${sevColor(e.severity)}">${icon(cat(e.category).icon, 14)}</span><span>${esc(catLabel(e.category))}</span>
        <span class="gp-sev" style="--c:${sevColor(e.severity)}">${esc(sevLabel(e.severity))}</span></div>
        <div class="gp-t">${ttl(e)}</div><div class="gp-m">${icon('map-pin', 12)} ${esc(place)} · ${esc(when(e))}</div>
        <div class="gp-lock">${icon('lock', 13)}<span>${esc(t('g_more'))}</span></div>
        <div class="gp-b"><a class="btn small ghost" href="compte.html?mode=signup">${esc(t('g_signup'))}</a><a class="btn small primary" href="compte.html">${esc(t('g_login'))}</a></div></div>`).openOn(map);
  }

  /* ------------------------------------------------------------------ démarrage */
  if (D && D.settings && D.settings.product_name) { $('#brand-name').textContent = D.settings.product_name; document.title = D.settings.product_name; }
  applyLocalDecisions();
  computeProximity();
  applyI18n();
  applyTheme();
  setTimeout(() => { const b = $('#boot'); if (b) b.classList.add('gone'); }, 1200);   // v0.152 : écran d'ouverture (repli CSS à 1,6 s)
  riskLayer.addTo(map); cluster.addTo(map); sitesLayer.addTo(map);
  applyGuest();
  bind();
  bindBuddy();
  buildMobileNav();
  bindLayersToggle();
  bindAutoTr();
  $('#btn-refresh').innerHTML = icon('refresh-cw', 17); $('#btn-refresh').title = t('rf_title');
  $('#btn-refresh').addEventListener('click', forceRefresh);
  const mapBridge = { map, esc, icon, flagImg, countryName, openDrawer, loadScript, countryAt: countryAtPoint,
    lang: () => state.lang, theme: () => state.theme, closeDrawer, closePanelMobile,
    enter: () => { map.removeLayer(riskLayer); $('#legend').hidden = true; },
    leave: () => { if (!map.hasLayer(riskLayer)) riskLayer.addTo(map); $('#legend').hidden = false; },
    showIncidents: b => { state.tab = 'alerts'; renderTabs(); closeDrawer(); map.flyToBounds(b, { padding: [40, 40], maxZoom: 8, duration: 0.8 }); } };
  if (window.AngorEW) window.AngorEW.init(mapBridge);
  if (window.AngorFS) window.AngorFS.init(mapBridge);
  if (state.tab === 'trends' || state.tab === 'reports') renderTabs();
  initAccount();
  offlineBar();
  renderAnalystBar();
  const mv = (PARAMS.get('m') || '').split(',').map(Number);
  if (mv.length === 3 && mv.every(isFinite)) map.setView([mv[0], mv[1]], mv[2]);
  ensureArchives(() => {
    renderAll();
    const ce = PARAMS.get('e'), cc = (PARAMS.get('c') || PARAMS.get('country') || '').toUpperCase(), ck = PARAMS.get('k');
    if (GUEST.on) { const ge = ce && EVENTS.find(x => x.id === ce); if (ge) { map.setView([ge.lat, ge.lon], Math.max(map.getZoom(), 6)); setTimeout(() => guestPopup(ge), 400); } return; }
    if (ck && CRISES.some(x => x.id === ck)) openCrisis(ck, mv.length !== 3);
    else if (ce && (EVENTS.some(x => x.id === ce) || olderPending())) openEvent(ce, !mv.length || mv.length !== 3);
    else if (cc && countryProps[cc]) openCountry(cc, mv.length !== 3);
  });
  const hash = decodeURIComponent(location.hash.slice(1));
  if (hash && countryProps[hash] && !GUEST.on) openCountry(hash);
  if (!D) {
    const el = $('#empty');
    el.innerHTML = `<div class="box"><h2>${t('empty_title')}</h2><p>${t('empty_body')}</p><p><code>python collecte.py</code></p><p>${t('empty_after')}</p></div>`;
    el.hidden = false;
  }
  window.addEventListener('resize', () => map.invalidateSize());
});
