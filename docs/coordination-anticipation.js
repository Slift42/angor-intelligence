/* Angor Coordination – anticipation (lot 6, v0.33) : des alertes aux faisceaux d'indicateurs faibles.

   1. INDICES : tout ce qui est connu est ramené à une forme commune {kind, at, label, source, category, severity,
      country, origin}, en séparant
        - « fait »      : déjà survenu (incident, accident, perturbation en cours) ;
        - « prevision » : pourrait arriver (vigilance météo ou crue, grève annoncée, jour férié, menace, signal interne
                          de prévision, hausse d'activité naissante d'un plateau).
      Sources : événements Angor (vigilances Meteoalarm / Vigicrues / NWS = prévisions), fil d'actualité Angor (articles
      sans fait physique : on ne garde que ceux qui annoncent quelque chose), agenda Angor (jours fériés, grèves annoncées),
      signaux de l'organisation, et KPI des plateaux (hausse naissante).
   2. FAISCEAUX : un scénario de pic (tempête, crue, grève…) additionne le poids de ses indicateurs présents. Score ≥ seuil
      → pré-alerte ; ≥ moitié du seuil → à surveiller. Chaque indicateur ne compte qu'une fois ; les indices retenus sont
      montrés (explicable).
   3. PROJECTION : hausse attendue par plateau (apprise sur les dossiers passés dès 3 cas, sinon paramétrée), pic estimé
      = référence (3e quartile des 7 derniers jours) × (1 + hausse), manque face à la capacité, leviers qui le couvrent.

   Module sans dépendance ni réseau : fonctions pures, testées par tests/test_coordination.py (node). */
(function (root) {
  'use strict';
  const H = 3600000;
  const WARNING_SOURCES = ['Meteoalarm', 'Vigicrues', 'NWS'];
  // mots qui annoncent (titre d'actualité) : sans eux, un article du fil n'est pas une prévision utile
  const ANNOUNCE = ['vigilance', 'alerte', 'prévu', 'prévue', 'prévision', 'attendu', 'attendue', 'annonc', 'menace', 'risque',
    'préavis', 'appel à la grève', 'appelle à', 'mobilisation', 'grève', 'pourrait', 'devrait', 'à partir de', 'demain',
    'ce week-end', 'expected', 'forecast', 'warning', 'warns', 'threat', 'planned', 'set to', 'likely', 'brace', 'strike called',
    'tomorrow', 'this weekend', 'could', 'will '];
  const OPERATIONAL = ['storm', 'flood', 'extreme_temp', 'wildfire', 'earthquake', 'cyclone', 'volcano', 'landslide', 'drought',
    'infrastructure', 'cyber', 'health', 'unrest', 'attack', 'terrorism'];
  const norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  const has = (txt, words) => { const t = norm(txt); return (words || []).some(w => t.includes(norm(w))); };
  const ts = d => { const x = new Date(d).getTime(); return Number.isFinite(x) ? x : null; };

  /* ------------------------------------------------ 1. indices */
  function indices(input, now) {
    now = now || Date.now();
    const D = input.data || {}, watch = new Set(input.watch && input.watch.length ? input.watch : ['FR']);
    const out = [];
    const push = x => { if (x.at != null) out.push(Object.assign({ scope: watch.has(x.country) ? 'watch' : 'abroad' }, x)); };
    for (const e of D.events || []) {
      const at = ts(e.date); if (at == null) continue;
      const prevision = WARNING_SOURCES.includes(e.source) || (e.tags || []).includes('warning');
      // prévision : valable de 24 h avant à l'horizon ; fait : seulement les 24 dernières heures
      if (prevision ? at < now - 24 * H : at < now - 24 * H || at > now + H) continue;
      push({ origin: 'event', kind: prevision ? 'prevision' : 'fait', at, label: e.title_fr || e.title, source: e.source || 'Angor',
        category: e.category, severity: +e.severity || 1, country: e.country, place: e.place, ref: e.id });
    }
    for (const n of D.news || []) {
      const at = ts(n.date); if (at == null || at < now - 36 * H) continue;
      const t = (n.title_fr || '') + ' ' + n.title, announce = has(t, ANNOUNCE);
      // qui annonce → prévision ; qui décrit une perturbation opérationnelle en cours → fait ; le reste (politique…) est écarté
      if (!announce && !OPERATIONAL.includes(n.category)) continue;
      push({ origin: 'news', kind: announce ? 'prevision' : 'fait', at, label: n.title_fr || n.title, source: n.source || 'presse', category: n.category,
        severity: +n.severity || 1, country: n.country, place: n.place, ref: n.id });
    }
    const today = new Date(now); today.setHours(0, 0, 0, 0);
    for (const c of (input.calendar || {}).events || []) {
      const at = ts(c.d + 'T08:00:00'); if (at == null) continue;
      const end = ts((c.e || c.d) + 'T23:59:00');
      if (end < today.getTime() || at > now + 14 * 24 * H) continue;
      push({ origin: 'calendar', kind: 'prevision', at, label: c.t_fr || c.t_en, source: 'Agenda', category: c.type, severity: 1,
        country: c.iso, calendar_type: c.type, ref: 'cal-' + c.d + '-' + (c.iso || '') + '-' + c.type });
    }
    for (const s of input.signals || []) {
      if (!['new', 'watch', 'qualified'].includes(s.status) || String(s.source || '').startsWith('Anticipation')) continue;
      const prevision = s.nature === 'prevision';
      const at = ts(prevision && s.expected_at ? s.expected_at : s.created_at);
      if (at == null || (!prevision && at < now - 24 * H)) continue;
      push({ origin: 'signal', kind: prevision ? 'prevision' : 'fait', at, label: s.title, source: s.source, category: s.family || '',
        severity: 2, country: [...watch][0], place: s.place, desk: s.desk_id, ref: s.id });
    }
    // hausse naissante : dernière demi-heure ≥ 120 % de la référence du plateau (3e quartile des 7 derniers jours)
    for (const d of input.desks || []) {
      const pts = (input.kpi || []).filter(p => p.desk_id === d.id && p.incoming != null).sort((a, b) => ts(a.at) - ts(b.at));
      const last = pts[pts.length - 1], base = reference(pts.slice(0, -1), now);
      if (!last || !base || ts(last.at) < now - 2 * H) continue;
      const rise = Math.round((last.incoming / base - 1) * 100);
      if (rise >= 20) push({ origin: 'kpi', kind: 'prevision', at: ts(last.at), label: `${d.name} : ${last.incoming} appels reçus, +${rise} % sur une demi-heure chargée habituelle`,
        source: 'KPI du plateau', category: 'kpi_rise', severity: rise >= 50 ? 3 : 2, country: [...watch][0], desk: d.id, desk_code: d.code, rise, ref: 'kpi-' + d.id });
    }
    return out.sort((a, b) => a.at - b.at);
  }
  // référence d'un plateau : 3e quartile des appels reçus sur les 7 jours précédents (une demi-heure chargée normale)
  function reference(points, now) {
    const xs = points.filter(p => ts(p.at) >= (now || Date.now()) - 7 * 24 * H && p.incoming != null).map(p => +p.incoming).sort((a, b) => a - b);
    if (xs.length < 12) return null;
    const i = 0.75 * (xs.length - 1), lo = Math.floor(i);
    return xs[lo] + (xs[Math.min(lo + 1, xs.length - 1)] - xs[lo]) * (i - lo);
  }

  /* ------------------------------------------------ 2. faisceaux */
  function matches(ind, x, desks) {
    const src = ind.source || 'event';
    if (src !== 'any' && src !== x.origin) return false;
    if (ind.kind && ind.kind !== 'any' && ind.kind !== x.kind) return false;
    if ((ind.scope || 'watch') !== 'all' && x.scope !== (ind.scope || 'watch')) return false;
    if (ind.categories && ind.categories.length && !ind.categories.includes(src === 'calendar' ? x.calendar_type : x.category)) return false;
    if (ind.min_severity && (x.severity || 0) < ind.min_severity) return false;
    if (ind.max_severity && (x.severity || 0) > ind.max_severity) return false;   // « vigilance jaune » ≠ orange
    if (ind.words && ind.words.length && !has(x.label, ind.words)) return false;
    if (ind.sources && ind.sources.length && !ind.sources.includes(x.source)) return false;
    if (src === 'kpi' && ind.desk) { const d = (desks || []).find(z => z.id === x.desk); if (!d || d.code !== ind.desk) return false; }
    return true;
  }
  function evaluate(pattern, all, opts, now) {
    now = now || Date.now(); opts = opts || {};
    const win = (pattern.window_h || 48) * H;
    const pool = all.filter(x => x.kind === 'fait' ? x.at >= now - 24 * H : x.at <= now + win && x.at >= now - 24 * H);
    const hits = [];
    let score = 0;
    (pattern.indicators || []).forEach((ind, i) => {
      const m = pool.filter(x => matches(ind, x, opts.desks));
      if (m.length) { score += +ind.weight || 1; hits.push({ i, label: ind.label, weight: +ind.weight || 1, items: m.slice(0, 5), more: Math.max(0, m.length - 5) }); }
    });
    const thr = +pattern.threshold || 4;
    const level = score >= thr ? 'alert' : score >= thr / 2 ? 'watch' : 'calm';
    // fenêtre du pic attendu : de la première prévision retenue (ou maintenant) à + horizon
    const prev = hits.flatMap(h => h.items).filter(x => x.kind === 'prevision' && x.at > now);
    const from = prev.length ? Math.min(...prev.map(x => x.at)) : now;
    return { pattern, score, threshold: thr, level, hits, from, until: from + win, impacts: projection(pattern, opts, now) };
  }
  function projection(pattern, opts, now) {
    const out = [];
    for (const [code, pct] of Object.entries(pattern.impacts || {})) {
      const d = (opts.desks || []).find(x => x.code === code); if (!d) continue;
      const capa = pattern.effect === 'capacite';   // faisceau « capacité » : la demande reste habituelle, nos moyens baissent
      const l = capa ? null : (opts.learned || []).find(x => x.family === pattern.family && x.desk_id === d.id && x.n >= 3);
      const uplift = l ? +l.median_uplift : +pct;
      const base = reference((opts.kpi || []).filter(p => p.desk_id === d.id), now);
      const peak = base != null ? Math.round(capa ? base : base * (1 + uplift / 100)) : null;
      const cap0 = d.base_capacity != null ? +d.base_capacity : null;
      const cap = cap0 != null && capa ? Math.round(cap0 * (1 - uplift / 100)) : cap0;
      const gap = peak != null && cap != null ? peak - cap : null;
      const levers = [];
      if (gap > 0) { let left = gap; for (const v of (opts.levers || []).filter(x => +x.capacity_gain > 0).sort((a, b) => b.capacity_gain - a.capacity_gain)) { if (left <= 0) break; levers.push(v); left -= +v.capacity_gain; } }
      out.push({ desk: d, effect: capa ? 'capacite' : 'demande', uplift, learned: l ? l.n : 0, base: base != null ? Math.round(base) : null, peak, capacity: cap, normal_capacity: cap0, gap, levers });
    }
    return out;
  }

  /* ------------------------------------------------ faisceaux types (centre d'assistance : habitation, auto, travel) */
  const I = (label, source, kind, o, weight) => Object.assign({ label, source, kind, weight }, o);
  // Familles distinctes par scénario : l'apprentissage (hausse observée sur les dossiers passés) ne mélange pas tempête et canicule.
  // Seuils : un indice seul met « à surveiller » ; la pré-alerte demande au moins deux indices qui convergent.
  const DEFAULT_PATTERNS = [
    { code: 'TEMPETE', name: 'Tempête, vent violent, orages', family: 'Demande · tempête', window_h: 48, threshold: 4, impacts: { HAB: 60, AUTO: 30 }, indicators: [
      I('Vigilance orange ou rouge vent / orages', 'event', 'prevision', { categories: ['storm'], min_severity: 3 }, 3),
      I('Vigilance jaune vent / orages', 'event', 'prevision', { categories: ['storm'], min_severity: 2, max_severity: 2 }, 1),
      I('Tempête ou orages annoncés dans l\'actualité', 'news', 'prevision', { words: ['tempête', 'vent violent', 'rafales', 'orage', 'storm', 'gale', 'gusts'] }, 1),
      I('Tempête ou orages en cours', 'event', 'fait', { categories: ['storm'], min_severity: 2 }, 2),
      I('Hausse naissante sur le plateau Habitation', 'kpi', 'any', { desk: 'HAB' }, 1)] },
    { code: 'CRUE', name: 'Crues, inondations, fortes pluies', family: 'Demande · crue', window_h: 72, threshold: 4, impacts: { HAB: 80, AUTO: 20 }, indicators: [
      I('Vigilance orange ou rouge crue / pluie-inondation', 'event', 'prevision', { categories: ['flood'], min_severity: 3 }, 3),
      I('Vigilance jaune crue / pluie-inondation', 'event', 'prevision', { categories: ['flood'], min_severity: 2, max_severity: 2 }, 1),
      I('Fortes pluies ou crue annoncées dans l\'actualité', 'news', 'prevision', { words: ['inondation', 'crue', 'pluies', 'pluie-inondation', 'flood', 'heavy rain'] }, 1),
      I('Inondation en cours', 'event', 'fait', { categories: ['flood'], min_severity: 2 }, 2),
      I('Hausse naissante sur le plateau Habitation', 'kpi', 'any', { desk: 'HAB' }, 1)] },
    { code: 'FROID', name: 'Neige, verglas, grand froid', family: 'Demande · neige et verglas', window_h: 48, threshold: 4, impacts: { AUTO: 70, HAB: 20 }, indicators: [
      I('Vigilance neige, verglas ou grand froid', 'event', 'prevision', { categories: ['storm', 'extreme_temp'], words: ['neige', 'verglas', 'froid', 'gel', 'snow', 'ice', 'cold', 'frost'], min_severity: 2 }, 3),
      I('Neige ou verglas annoncés dans l\'actualité', 'news', 'prevision', { words: ['neige', 'verglas', 'grand froid', 'snow', 'icy'] }, 1),
      I('Hausse naissante sur le plateau Auto', 'kpi', 'any', { desk: 'AUTO' }, 1)] },
    { code: 'CHALEUR', name: 'Canicule', family: 'Demande · canicule', window_h: 72, threshold: 4, impacts: { AUTO: 25, HAB: 10 }, indicators: [
      I('Vigilance canicule', 'event', 'prevision', { categories: ['extreme_temp'], words: ['canicule', 'chaleur', 'heat', 'high-temperature', 'high temperature'], min_severity: 2 }, 3),
      I('Canicule annoncée dans l\'actualité', 'news', 'prevision', { words: ['canicule', 'vague de chaleur', 'heatwave', 'heat wave'] }, 1),
      I('Hausse naissante sur le plateau Auto', 'kpi', 'any', { desk: 'AUTO' }, 1)] },
    { code: 'DEPARTS', name: 'Grands départs, week-ends prolongés', family: 'Demande · trafic', window_h: 72, threshold: 4, impacts: { AUTO: 40, TRAV: 15 }, indicators: [
      I('Jour férié dans les 3 jours', 'calendar', 'prevision', { categories: ['holiday'] }, 2),
      I('Perturbations routières Bison Futé', 'event', 'any', { sources: ['Bison Futé'] }, 2),
      I('Trafic chargé annoncé dans l\'actualité', 'news', 'prevision', { words: ['bouchon', 'chassé-croisé', 'grands départs', 'bison futé', 'trafic', 'embouteillage'] }, 1),
      I('Hausse naissante sur le plateau Auto', 'kpi', 'any', { desk: 'AUTO' }, 1)] },
    { code: 'GREVE', name: 'Grèves et mouvements sociaux (transports)', family: 'Demande · grève', window_h: 72, threshold: 4, impacts: { TRAV: 50, AUTO: 15 }, indicators: [
      I('Grève inscrite à l\'agenda', 'calendar', 'prevision', { categories: ['strike'] }, 3),
      I('Grève ou mobilisation annoncée dans l\'actualité', 'news', 'prevision', { words: ['grève', 'préavis', 'mobilisation', 'blocage', 'strike', 'walkout'] }, 2),
      I('Manifestations ou blocages en cours', 'event', 'fait', { categories: ['unrest'] }, 1),
      I('Hausse naissante sur le plateau Travel', 'kpi', 'any', { desk: 'TRAV' }, 1)] },
    { code: 'ETRANGER', name: 'Crise à l\'étranger (voyageurs)', family: 'Demande · crise à l\'étranger', window_h: 48, threshold: 4, impacts: { TRAV: 60 }, indicators: [
      I('Événement grave à l\'étranger', 'event', 'any', { scope: 'abroad', categories: ['terrorism', 'armed_conflict', 'attack', 'earthquake', 'cyclone', 'volcano', 'unrest'], min_severity: 3 }, 3),
      I('Fermetures d\'aéroports, vols annulés, évacuations', 'news', 'any', { scope: 'all', words: ['aéroport fermé', 'vols annulés', 'évacuation', 'rapatriement', 'airport closed', 'flights cancelled', 'evacuation', 'airspace'] }, 2),
      I('Hausse naissante sur le plateau Travel', 'kpi', 'any', { desk: 'TRAV' }, 1)] },
    // Faisceaux « capacité » : impacts = baisse de capacité en % (pas de hausse de la demande)
    { code: 'CAPA_PRESTA', name: 'Grève ou défaillance des prestataires (dépanneurs, artisans)', family: 'Capacité · prestataires', effect: 'capacite', window_h: 72, threshold: 4, impacts: { AUTO: 40, HAB: 20 }, indicators: [
      I('Signal interne : préavis ou défaillance d\'un prestataire', 'signal', 'any', { scope: 'all', words: ['grève', 'préavis', 'dépanneur', 'remorqu', 'prestataire', 'artisan', 'réseau'] }, 3),
      I('Grève des dépanneurs ou artisans dans l\'actualité', 'news', 'any', { words: ['dépanneurs', 'remorqueurs', 'garagistes', 'artisans', 'tow truck'] }, 1),
      I('Grève inscrite à l\'agenda', 'calendar', 'prevision', { categories: ['strike'] }, 1)] },
    { code: 'CAPA_TEL', name: 'Panne téléphonie, réseau ou informatique', family: 'Capacité · panne téléphonie', effect: 'capacite', window_h: 24, threshold: 4, impacts: { HAB: 50, AUTO: 50, TRAV: 50 }, indicators: [
      I('Signal interne : panne téléphonie, SVI ou informatique', 'signal', 'any', { scope: 'all', words: ['panne', 'téléphonie', 'acd', 'svi', 'informatique', 'réseau', 'outage', 'incident technique'] }, 3),
      I('Panne d\'un opérateur ou cyberattaque en cours', 'event', 'any', { categories: ['cyber', 'infrastructure'], words: ['panne', 'outage', 'opérateur', 'orange', 'sfr', 'bouygues', 'free', 'réseau', 'cyber', 'rançongiciel', 'ransomware'] }, 2),
      I('Panne d\'opérateur annoncée dans l\'actualité', 'news', 'any', { words: ['panne géante', 'panne opérateur', 'panne réseau', 'appels d\'urgence', 'outage', 'cyberattaque'] }, 1)] },
    { code: 'CAPA_SANTE', name: 'Épidémie chez les agents (grippe, gastro, Covid)', family: 'Capacité · absentéisme', effect: 'capacite', window_h: 168, threshold: 4, impacts: { HAB: 15, AUTO: 15, TRAV: 15 }, indicators: [
      I('Signal interne : absentéisme en hausse', 'signal', 'any', { scope: 'all', words: ['absentéisme', 'absences', 'malades', 'arrêts maladie', 'épidémie'] }, 3),
      I('Épidémie saisonnière annoncée', 'news', 'any', { words: ['grippe', 'épidémie', 'gastro', 'bronchiolite', 'covid', 'santé publique france'] }, 2),
      I('Alerte sanitaire dans les pays suivis', 'event', 'any', { categories: ['health'] }, 1)] }];

  root.AngorAnticipation = { indices, evaluate, reference, matches, DEFAULT_PATTERNS, WARNING_SOURCES };
  if (typeof module !== 'undefined') module.exports = root.AngorAnticipation;
})(typeof window !== 'undefined' ? window : globalThis);
