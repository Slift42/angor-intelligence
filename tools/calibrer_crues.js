/* Calibrage de la chaîne CRUE_HAB sur les arrêtés de catastrophe naturelle « Inondations » (v0.227).
   node tools/calibrer_crues.js > resultats.json   (Node 18+, réseau ouvert vers data.gouv.fr et open-meteo.com)
   Sources : « Arrêtés de catastrophe naturelle par commune » (data.gouv.fr, Licence Ouverte 2.0) ; pluie horaire de l'archive
   Open-Meteo (ERA5, CC BY 4.0) à la préfecture. Événement : au moins 3 communes du département reconnues pour une inondation qui
   commence le même jour. Un épisode de pluie (jours consécutifs au-dessus du seuil) est juste si un événement commence de la
   veille au lendemain. Quota gratuit d'Open-Meteo : environ 4 départements par minute et 35 par heure. */
const fs = require('fs'), path = require('path');
const CATNAT = 'https://www.data.gouv.fr/api/1/datasets/r/b3d02000-5f25-4967-a210-a4051dd620a1', FROM = '2020-01-01', TO = '2024-12-31';
const MED = new Set(['13', '06', '34', '83', '30', '66', '84', '11', '2B', '26', '07']);
const DEPS = '62 60 77 40 32 67 83 47 76 59 11 02 64 33 38 57 31 34 14 91 53 44 21 06 13 07 30 66 26 2B 35 69 08 49 84 17'.split(' ');
const points = JSON.parse(fs.readFileSync(path.join(__dirname, '../config/foresight/chains/points_fr.json'), 'utf8')).points;
const wait = ms => new Promise(s => setTimeout(s, ms));

function series(rain, events) {
  const n = Math.floor(rain.length / 24), top = h => {
    const m = new Array(n).fill(0); let s = 0;
    rain.forEach((v, i) => { s += (v || 0) - (i >= h ? rain[i - h] || 0 : 0); const d = Math.floor(i / 24); if (d < n) m[d] = Math.max(m[d], s); });
    return m;
  };
  return { n, h1: top(1), h24: top(24), h72: top(72), ev: new Set(Object.entries(events || {}).filter(([, c]) => c >= 3).map(([d]) => Math.round((Date.parse(d) - Date.parse(FROM)) / 864e5)).filter(i => i >= 0 && i < n)) };
}
function measure(rule, list) {
  let ep = 0, ok = 0, ev = 0, hit = 0;
  for (const s of list) {
    const on = Array.from({ length: s.n }, (_, d) => rule(s, d));
    for (let d = 0; d < s.n; d++) {
      if (!on[d]) continue;
      let e = d; while (on[e + 1]) e++;
      ep++; for (let q = d - 1; q <= e + 1; q++) if (s.ev.has(q)) { ok++; break; }
      d = e;
    }
    for (const q of s.ev) { ev++; hit += !!(on[q - 1] || on[q] || on[q + 1]); }
  }
  return { episodes_par_an: +(ep / list.length / 5).toFixed(1), justes: +(ok / ep).toFixed(2), vus: +(hit / ev).toFixed(2), evenements: ev };
}
(async () => {
  const floods = {};
  for (const l of (await (await fetch(CATNAT)).text()).split('\n')) {
    const c = l.split(';'), d = (c[13] || '').slice(0, 10);
    if (c.length >= 16 && /inondation/i.test(c[12]) && d >= FROM && d <= TO) { const f = floods[c[5]] = floods[c[5]] || {}; f[d] = (f[d] || 0) + 1; }
  }
  const all = [], med = [], rest = [];
  for (const dep of DEPS) {
    const p = points.find(x => x.type === 'prefecture' && x.dep === dep);
    const r = await fetch(`https://archive-api.open-meteo.com/v1/archive?latitude=${p.lat}&longitude=${p.lon}&start_date=${FROM}&end_date=${TO}&hourly=precipitation&timezone=Europe%2FParis`);
    if (!r.ok) { console.error(dep, r.status); await wait(60000); continue; }
    const s = series((await r.json()).hourly.precipitation, floods[dep]);
    all.push(s); (MED.has(dep) ? med : rest).push(s); await wait(15000);
  }
  const k2 = f => (s, d) => (s.h24[d] >= 40 * f) + (s.h72[d] >= 60 * f) + (s.h1[d] >= 15 * f) >= 2;
  console.log(JSON.stringify(Object.fromEntries([0.6, 0.7, 0.8, 1, 1.25, 1.5].map(f => [`deux critères, seuils × ${f}`, { tous: measure(k2(f), all), mediterranee: measure(k2(f), med), ailleurs: measure(k2(f), rest) }])), null, 1));
})();
