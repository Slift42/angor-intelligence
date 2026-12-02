/* Angor – évaluation des chaînes de risque par le robot de collecte (étape 1, v0.33).
   Lit sur l'entrée standard {now, chains, points, series: {id_point: {time: [s], vars: {nom: [...]}}}} et écrit sur la sortie
   standard {results: [...]} (une entrée par chaîne). Même moteur que la page (docs/foresight-chains.js), pour que le robot et
   l'écran ne divergent jamais. Appelé par veille/chains.py. Les heures arrivent en secondes Unix et repartent en ISO. */
'use strict';
const path = require('path');
const C = require(path.join(__dirname, '..', 'docs', 'foresight-chains.js'));

const iso = ms => (ms == null ? null : new Date(ms).toISOString());
let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', c => { raw += c; });
process.stdin.on('end', () => {
  const inp = JSON.parse(raw || '{}');
  const now = inp.now ? Date.parse(inp.now) : Date.now();
  const series = {};
  for (const [id, s] of Object.entries(inp.series || {})) series[id] = { time: (s.time || []).map(t => t * 1000), vars: s.vars || {} };
  const results = (inp.chains || []).map(ch => {
    const r = C.evaluateChain(ch, inp.points || [], series, now, { horizon_h: inp.horizon_h });
    const keep = Math.max(0, +inp.max_points_out || 30);
    return Object.assign({}, r, {
      impacts: r.impacts.map(i => Object.assign({}, i, { debut: iso(i.debut), fin: iso(i.fin) })),
      // points en vigilance seulement (les points calmes ne servent à rien en aval), les plus graves d'abord
      points: r.points.filter(p => p.level !== 'calme').slice(0, keep)
        .map(p => Object.assign({}, p, { pic: iso(p.pic), debut: iso(p.debut), fin: iso(p.fin) })),
    });
  });
  process.stdout.write(JSON.stringify({ results }));
});
