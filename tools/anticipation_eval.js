/* Angor Coordination – évaluation des faisceaux par le robot de collecte (v0.33).
   Lit sur l'entrée standard {now, data: {events, news}, calendar: {events}, watch, signals, desks, kpi, patterns, learned,
   levers, chains} (chains = data/chains.json du moteur des chaînes de risque, facultatif) et écrit sur la sortie standard la liste des résultats. Même moteur que la page (docs/coordination-anticipation.js),
   pour que le robot et l'écran ne divergent jamais. Appelé par veille/coordination.py. */
'use strict';
const path = require('path');
globalThis.window = globalThis;
require(path.join(__dirname, '..', 'docs', 'coordination-zones.js'));   // régions françaises (v0.199)
const A = require(path.join(__dirname, '..', 'docs', 'coordination-anticipation.js'));

// indices qui ont un lieu : les signaux internes et les KPI d'un plateau n'en ont pas (pays par défaut de l'organisation)
const LOCATED = new Set(['event', 'news', 'calendar', 'chain', 'officiel', 'ciel', 'avis']);
let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', c => { raw += c; });
process.stdin.on('end', () => {
  const inp = JSON.parse(raw || '{}');
  if (inp.catalogue) {   // v0.181 : scénarios types demandés par le robot (mise à jour du catalogue)
    process.stdout.write(JSON.stringify({ results: A.patternRows(A.DEFAULT_PATTERNS.filter(p => inp.catalogue.includes(p.code)), inp.org) }));
    return;
  }
  const now = inp.now ? Date.parse(inp.now) : Date.now();
  const xs = A.indices({ data: inp.data || {}, calendar: inp.calendar || {}, watch: inp.watch, signals: inp.signals || [],
    desks: inp.desks || [], kpi: inp.kpi || [], chains: inp.chains || null }, now);
  // v0.73 : hausses mesurées par le bilan des anticipations (inp.measured = signaux d'anticipation avec evidence.outcome)
  const learned = A.mergeLearned(inp.learned || [], inp.measured || [], inp.desks || []);
  const opts = { desks: inp.desks || [], kpi: inp.kpi || [], learned, levers: inp.levers || [], base: inp.base || [] };
  const chainOf = c => c ? { code: c.chain, level: c.chain_level, why: c.why, exposition: c.exposition } : null;
  const impactsOf = list => (list || []).map(i => ({ desk_id: i.desk.id, desk: i.desk.code, desk_name: i.desk.name, effect: i.effect, uplift: i.uplift,
    learned: i.learned, from_chain: i.from_chain, base: i.base, peak: i.peak, capacity: i.capacity, normal_capacity: i.normal_capacity, gap: i.gap,
    levers: i.levers.map(l => ({ name: l.name, gain: +l.capacity_gain })) }));
  const hitsOf = (hits, p) => hits.map(h => ({ label: h.label, weight: h.weight, force: h.force, points: h.points, n: h.n, more: h.more, ...(h.loose ? { loose: true } : {}),
    items: h.items.map(x => Object.assign({ kind: x.kind, source: x.source, label: String(x.label).slice(0, 200), at: new Date(x.at).toISOString(),
      // v0.180 : preuve vérifiable (lien, lieu, cotation, médias, extrait, motif)
      label_fr: x.label_fr ? String(x.label_fr).slice(0, 200) : null, label_en: x.label_en ? String(x.label_en).slice(0, 200) : null, summary_en: x.summary_en ? String(x.summary_en).slice(0, 260) : null, ref: x.ref || null, url: /^https?:/i.test(x.url || '') ? x.url : null, place: x.place || null, severity: x.severity || null, admiralty: x.admiralty || null,
      category: x.category || null, word: A.matchedWord((A.indicatorsOf(p)[h.i] || {}), x), outlets: (x.outlets || []).slice(0, 4), summary: x.summary ? String(x.summary).slice(0, 260) : null,
      origin: x.origin, country: LOCATED.has(x.origin) && x.country ? x.country : null },
      typeof x.lat === 'number' && typeof x.lon === 'number' && isFinite(x.lat) && isFinite(x.lon) ? { lat: +x.lat, lon: +x.lon, precision: x.precision || null } : {}, x.reach ? { reach: x.reach } : {},   // v0.169 : carte
      Array.isArray(x.pts) && x.pts.length ? { pts: x.pts } : {},
      x.why ? { why: x.why.map(w => String(w).slice(0, 240)) } : {})) }));
  // v0.173 : zones déjà annoncées par une pré-alerte ouverte de la même famille ; scénarios composés d'abord (leur signal porte
  // le « pourquoi » de la chaîne), et une zone annoncée par l'un n'est pas reprise par le suivant
  const news = [], res = new Map();
  for (const p of (inp.patterns || []).slice().sort((a, b) => (A.isComposed(b) ? 1 : 0) - (A.isComposed(a) ? 1 : 0))) {
    const r = A.evaluate(p, xs, opts, now);
    const seen = A.openAreas(p, (inp.signals || []).concat(news), now);
    const open = r.zones.map(z => seen.some(o => A.covers(o, z)));
    const mine = r.zones.filter((z, i) => !open[i]);
    if (r.level === 'alert' && mine.length) news.push({ source: 'Anticipation · ' + p.code, family: p.family || null, status: 'watch', created_at: new Date(now).toISOString(), evidence: { zones: mine } });
    res.set(p, { r, open });
  }
  const out = (inp.patterns || []).map(p => {
    const { r, open } = res.get(p);
    // v0.127 : pays des indices situés, pour l'envoi aux plateaux selon leurs zones ; v0.172 : ceux de toutes les zones qui déclenchent
    const items = r.hits.flatMap(h => h.items);
    const countries = [...new Set((r.zones.length ? r.zones.flatMap(z => z.countries) : items.filter(x => LOCATED.has(x.origin) && x.country).map(x => x.country)))].sort();
    return { code: p.code, name: p.name, family: p.family || null, effect: p.effect || 'demande', window_h: p.window_h || 48, composed: r.composed,
      countries, unlocated: r.zones.length ? r.zones.some(z => !z.countries.length) : items.some(x => !LOCATED.has(x.origin) || !x.country),
      // v0.172 : une entrée par zone au-dessus du seuil, la plus forte d'abord (l'e-mail d'un plateau montre celle de ses pays)
      zones: r.zones.slice(0, 20).map((z, i) => ({ country: z.country, countries: z.countries, fr: z.fr || [], lat: z.lat, lon: z.lon, local: z.local, open: open[i], score: z.score, threshold: z.threshold, level: z.level, stage: z.stage, impacts: impactsOf(z.impacts),
        from: new Date(z.from).toISOString(), until: new Date(z.until).toISOString(), chain: chainOf(z.chain), hits: hitsOf(z.hits, p) })),
      risks: A.patternRisks(p, r.zones.length ? r.zones.flatMap(z => z.hits) : r.hits),   // v0.134 : risques Angor en jeu, pour les plateaux qui suivent ces risques
      chain: chainOf(r.chain),
      level: r.level, score: r.score, threshold: r.threshold, from: new Date(r.from).toISOString(), until: new Date(r.until).toISOString(),
      hits: hitsOf(r.hits, p),
      stage: r.stage, impacts: impactsOf(r.impacts) };
  });
  process.stdout.write(JSON.stringify({ indices: xs.length, results: out }));
});
