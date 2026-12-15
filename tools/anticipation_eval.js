/* Angor Coordination – évaluation des faisceaux par le robot de collecte (v0.33).
   Lit sur l'entrée standard {now, data: {events, news}, calendar: {events}, watch, signals, desks, kpi, patterns, learned,
   levers, chains} (chains = data/chains.json du moteur des chaînes de risque, facultatif) et écrit sur la sortie standard la liste des résultats. Même moteur que la page (docs/coordination-anticipation.js),
   pour que le robot et l'écran ne divergent jamais. Appelé par veille/coordination.py. */
'use strict';
const path = require('path');
const A = require(path.join(__dirname, '..', 'docs', 'coordination-anticipation.js'));

let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', c => { raw += c; });
process.stdin.on('end', () => {
  const inp = JSON.parse(raw || '{}');
  const now = inp.now ? Date.parse(inp.now) : Date.now();
  const xs = A.indices({ data: inp.data || {}, calendar: inp.calendar || {}, watch: inp.watch, signals: inp.signals || [],
    desks: inp.desks || [], kpi: inp.kpi || [], chains: inp.chains || null }, now);
  // v0.73 : hausses mesurées par le bilan des anticipations (inp.measured = signaux d'anticipation avec evidence.outcome)
  const learned = A.mergeLearned(inp.learned || [], inp.measured || [], inp.desks || []);
  const opts = { desks: inp.desks || [], kpi: inp.kpi || [], learned, levers: inp.levers || [] };
  const out = (inp.patterns || []).map(p => {
    const r = A.evaluate(p, xs, opts, now);
    return { code: p.code, name: p.name, family: p.family || null, effect: p.effect || 'demande', window_h: p.window_h || 48, composed: r.composed,
      chain: r.chain ? { code: r.chain.chain, level: r.chain.chain_level, why: r.chain.why, exposition: r.chain.exposition } : null,
      level: r.level, score: r.score, threshold: r.threshold, from: new Date(r.from).toISOString(), until: new Date(r.until).toISOString(),
      hits: r.hits.map(h => ({ label: h.label, weight: h.weight,
        items: h.items.map(x => Object.assign({ kind: x.kind, source: x.source, label: String(x.label).slice(0, 200), at: new Date(x.at).toISOString() },
          x.why ? { why: x.why.map(w => String(w).slice(0, 240)) } : {})) })),
      impacts: r.impacts.map(i => ({ desk_id: i.desk.id, desk: i.desk.code, desk_name: i.desk.name, effect: i.effect, uplift: i.uplift,
        learned: i.learned, from_chain: i.from_chain, base: i.base, peak: i.peak, capacity: i.capacity, normal_capacity: i.normal_capacity, gap: i.gap,
        levers: i.levers.map(l => ({ name: l.name, gain: +l.capacity_gain })) })) };
  });
  process.stdout.write(JSON.stringify({ indices: xs.length, results: out }));
});
