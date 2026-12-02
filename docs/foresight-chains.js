/* Angor – chaînes de risque composées (étape 1, v0.33) : variables → condition → conséquence → impact métier → exposition.

   Une CHAÎNE (config/foresight/chains/*.json, doc/FORESIGHT_CHAINES.md) décrit, pour un lieu (point de veille) :
     condition   : arbre de critères sur des variables horaires mesurées ou prévues (rafales, pluie, température,
                   visibilité…) ou qualitatives (vigilance 0 à 4, grève annoncée 0/1) ;
     consequence : ce qui arrive si la condition est remplie (dégâts aux toitures, routes glissantes…) ;
     impacts     : hausse d'activité par secteur ou plateau, avec délai et durée ;
     exposition  : quels points sont concernés et combien il en faut pour lever le niveau de la chaîne.

   Moteur (fonctions pures, sans réseau ni dépendance, partagé par la page et le robot via tools/chains_eval.js) :
     - critère   : valeur agrégée sur une fenêtre glissante (`sur_h`, agrégat max / min / somme / moyenne), transformée en
                   degré de 0 à 1 par une rampe de `de` à `a` (si `de` > `a`, plus la valeur est basse, plus c'est grave :
                   visibilité, humidité) ; `duree_h` : le degré doit tenir autant d'heures (minimum glissant) ;
                   `plafond` (0 à 1, sur tout nœud) : degré maximal (un indice peu fiable seul ne dépasse pas la pré-alerte) ;
     - ET = minimum, OU = maximum, K parmi n = k-ième plus grand degré, heure par heure, au même lieu ; « même fenêtre »
       s'obtient par l'agrégat glissant des critères (pluie cumulée sur 24 h ET rafales maximales sur 24 h) ;
     - SEQ [A, B] : B à l'heure t, précédé de A dans les `ecart_h` heures d'avant (pluie, puis gel) ;
     - niveaux   : à surveiller ≥ 0,25, pré-alerte ≥ 0,5, alerte ≥ 0,8 (réglables par chaîne) ;
     - explication critère par critère à l'heure la plus grave (valeur, seuils, degré).
   Module testé par tests/test_chains.py (node). */
(function (root) {
  'use strict';
  const H = 3600000;
  const LEVELS = ['calme', 'surveiller', 'prealerte', 'alerte'];
  const DEFAULT_THRESHOLDS = { surveiller: 0.25, prealerte: 0.5, alerte: 0.8 };
  const OPS = ['ET', 'OU', 'K', 'SEQ'];
  const AGG = ['max', 'min', 'somme', 'moyenne'];

  const num = v => (v === null || v === undefined || v === '' || !Number.isFinite(+v)) ? null : +v;
  const round = (x, n) => { const p = Math.pow(10, n == null ? 2 : n); return Math.round(x * p) / p; };

  // rampe : 0 avant `de`, 1 après `a`, linéaire entre les deux ; sens inversé si de > a ; marche si de = a
  function ramp(v, de, a) {
    if (v == null) return 0;
    if (de === a) return v >= a ? 1 : 0;
    const x = (v - de) / (a - de);
    return x <= 0 ? 0 : x >= 1 ? 1 : x;
  }

  // agrégat glissant des `w` dernières heures (heure t comprise) ; null si aucune valeur
  function rolling(xs, w, agg) {
    if (!w || w <= 1) return xs.slice();
    return xs.map((_, t) => {
      const win = xs.slice(Math.max(0, t - w + 1), t + 1).filter(v => v != null);
      if (!win.length) return null;
      if (agg === 'min') return Math.min(...win);
      if (agg === 'somme') return win.reduce((s, v) => s + v, 0);
      if (agg === 'moyenne') return win.reduce((s, v) => s + v, 0) / win.length;
      return Math.max(...win);
    });
  }
  // durée minimale : le degré retenu à t est le plus faible des `d` dernières heures
  function sustain(deg, d) {
    if (!d || d <= 1) return deg;
    return deg.map((_, t) => t + 1 < d ? 0 : Math.min(...deg.slice(t - d + 1, t + 1)));
  }

  /* Évalue un nœud sur une série horaire {time: [ms], vars: {nom: [valeurs]}} → {deg: [0..1 par heure], node, values?, kids?} */
  function node(n, s) {
    const T = (s.time || []).length;
    let out;
    if (n.var) {
      const raw = (s.vars && s.vars[n.var]) ? s.vars[n.var].map(num) : new Array(T).fill(null);
      const values = rolling(raw, n.sur_h, n.agg || 'max');
      out = { node: n, values, missing: !(s.vars && s.vars[n.var]), deg: values.map(v => ramp(v, +n.de, +n.a)) };
    } else {
      const kids = (n.items || []).map(k => node(k, s));
      let deg;
      if (n.op === 'SEQ') {
        const [A, B] = kids, gap = +n.ecart_h || 24;
        deg = new Array(T).fill(0).map((_, t) => {
          if (!A || !B || t === 0) return 0;
          const before = Math.max(...A.deg.slice(Math.max(0, t - gap), t), 0);
          return Math.min(before, B.deg[t]);
        });
      } else {
        deg = new Array(T).fill(0).map((_, t) => {
          const xs = kids.map(k => k.deg[t]);
          if (!xs.length) return 0;
          if (n.op === 'ET') return Math.min(...xs);
          if (n.op === 'K') { const k = Math.max(1, Math.min(+n.k || 1, xs.length)); return xs.sort((a, b) => b - a)[k - 1]; }
          return Math.max(...xs);
        });
      }
      out = { node: n, kids, deg };
    }
    out.deg = sustain(out.deg, +n.duree_h || 0);
    if (n.plafond != null) { const cap = Math.max(0, Math.min(1, +n.plafond)); out.deg = out.deg.map(d => Math.min(d, cap)); }
    return out;
  }

  // explication à l'heure t : chaque critère avec sa valeur, ses seuils et son degré
  function explain(r, t, lang) {
    const n = r.node, lab = n.label ? (n.label[lang] || n.label.fr || '') : '';
    const base = { label: lab, degre: round(r.deg[t] || 0) };
    if (n.var) {
      return Object.assign(base, { var: n.var, valeur: r.values[t] == null ? null : round(r.values[t], 1), de: n.de, a: n.a,
        sur_h: n.sur_h || 1, agg: n.agg || 'max', duree_h: n.duree_h || 0, plafond: n.plafond, absente: r.missing || undefined });
    }
    return Object.assign(base, { op: n.op, k: n.op === 'K' ? n.k : undefined, ecart_h: n.op === 'SEQ' ? (n.ecart_h || 24) : undefined,
      duree_h: n.duree_h || 0, criteres: r.kids.map(k => explain(k, t, lang)) });
  }

  function levelOf(score, thr) {
    thr = Object.assign({}, DEFAULT_THRESHOLDS, thr || {});
    return score >= thr.alerte ? 'alerte' : score >= thr.prealerte ? 'prealerte' : score >= thr.surveiller ? 'surveiller' : 'calme';
  }

  /* Une chaîne en un point, de maintenant à l'horizon : score (degré maximal), heure du pic, période de pré-alerte,
     maximum par jour (J0 à J+n, pour une frise), explication au pic. */
  function evaluatePoint(chain, series, now, opts) {
    opts = opts || {};
    const lang = opts.lang || 'fr';
    const time = (series.time || []).map(Number);
    const r = node(chain.condition, series);
    const horizon = (+chain.horizon_h || +opts.horizon_h || 168) * H;
    const idx = time.map((t, i) => i).filter(i => time[i] >= now - H && time[i] <= now + horizon);
    let best = -1, score = 0;
    for (const i of idx) if (r.deg[i] > score) { score = r.deg[i]; best = i; }
    const thr = Object.assign({}, DEFAULT_THRESHOLDS, chain.niveaux || {});
    const pre = idx.filter(i => r.deg[i] >= thr.prealerte);
    const daily = [];
    for (const i of idx) {
      const k = Math.max(0, Math.floor((time[i] - now) / (24 * H)));   // J0 = les 24 prochaines heures
      daily[k] = Math.max(daily[k] || 0, round(r.deg[i]));
    }
    return {
      score: round(score), level: levelOf(score, thr), pic: best >= 0 ? time[best] : null,
      debut: pre.length ? time[pre[0]] : null, fin: pre.length ? time[pre[pre.length - 1]] : null,
      jours: Array.from(daily, v => v || 0), explication: best >= 0 ? explain(r, best, lang) : null,
    };
  }

  function applies(chain, point) {
    const types = ((chain.points || {}).types) || [];
    const deps = ((chain.points || {}).deps) || [];
    return (!types.length || types.includes(point.type)) && (!deps.length || deps.includes(point.dep));
  }

  /* Une chaîne sur tous les points : niveau de la chaîne, exposition, impacts projetés.
     Niveau de la chaîne : le plus haut niveau atteint par au moins `exposition.min_points` points (1 par défaut) ; à défaut,
     « à surveiller » dès qu'un point n'est pas calme. */
  function evaluateChain(chain, points, seriesById, now, opts) {
    const rows = [];
    for (const p of points || []) {
      if (!applies(chain, p) || !seriesById[p.id]) continue;
      rows.push(Object.assign({ id: p.id, nom: p.nom, dep: p.dep, type: p.type, pop: p.pop || 0, lat: p.lat, lon: p.lon },
        evaluatePoint(chain, seriesById[p.id], now, opts)));
    }
    rows.sort((a, b) => b.score - a.score);
    const need = Math.max(1, +((chain.exposition || {}).min_points) || 1);
    const at = lvl => rows.filter(r => LEVELS.indexOf(r.level) >= LEVELS.indexOf(lvl));
    let level = 'calme';
    for (const l of ['alerte', 'prealerte', 'surveiller']) if (at(l).length >= need) { level = l; break; }
    // trop peu de points pour lever le niveau : la chaîne reste « à surveiller » dès qu'un point bouge
    if (level === 'calme' && rows.some(r => r.level !== 'calme')) level = 'surveiller';
    const hot = at('prealerte');
    const exposition = {
      points: rows.length, surveiller: at('surveiller').length, prealerte: hot.length, alerte: at('alerte').length,
      min_points: need, departements: [...new Set(hot.map(r => r.dep))].sort(),
      population: hot.reduce((s, r) => s + (r.pop || 0), 0),
    };
    const top = rows.length ? rows[0].score : 0;
    const starts = hot.map(r => r.debut).filter(x => x != null), ends = hot.map(r => r.fin).filter(x => x != null);
    const impacts = (chain.impacts || []).map(im => {
      const active = LEVELS.indexOf(level) >= LEVELS.indexOf('prealerte') && starts.length;
      return { secteur: im.secteur, plateau: im.plateau || null, hausse: im.hausse, delai_h: im.delai_h || 0, duree_h: im.duree_h || 24,
        hausse_estimee: active ? Math.round((+im.hausse || 0) * top) : 0,
        debut: active ? Math.min(...starts) + (im.delai_h || 0) * H : null,
        fin: active ? Math.max(...ends) + ((im.delai_h || 0) + (im.duree_h || 24)) * H : null };
    });
    return { code: chain.code, nom: chain.nom, pays: chain.pays || null, level, score: top, exposition, impacts, consequence: chain.consequence || null,
      cascade: chain.cascade || [], points: rows };
  }

  /* Contrôle d'une chaîne (aussi joué côté Python par veille/chains.validate) : renvoie la liste des anomalies. */
  function validate(chain, knownVars) {
    const err = [], code = chain && chain.code || '?';
    if (!chain || !chain.code || !/^[A-Z0-9_]+$/.test(chain.code)) err.push(`${code} : code absent ou invalide (A-Z, 0-9, _)`);
    if (!chain.nom || !chain.nom.fr || !chain.nom.en) err.push(`${code} : nom {fr, en} requis`);
    if (!chain.consequence || !chain.consequence.fr || !chain.consequence.en) err.push(`${code} : conséquence {fr, en} requise`);
    if (!Array.isArray(chain.impacts) || !chain.impacts.length) err.push(`${code} : au moins un impact`);
    for (const im of chain.impacts || []) {
      if (!im.secteur || !Number.isFinite(+im.hausse) || !Number.isFinite(+(im.delai_h ?? 0))) err.push(`${code} : impact incomplet (secteur, delai_h, hausse)`);
    }
    const walk = (n, path) => {
      if (!n || typeof n !== 'object') { err.push(`${code} : nœud vide (${path})`); return; }
      if (n.var) {
        if (knownVars && !knownVars.includes(n.var)) err.push(`${code} : variable inconnue « ${n.var} » (${path})`);
        if (!Number.isFinite(+n.de) || !Number.isFinite(+n.a)) err.push(`${code} : rampe de/a requise (${path})`);
        if (n.agg && !AGG.includes(n.agg)) err.push(`${code} : agrégat inconnu « ${n.agg} » (${path})`);
        if (!n.label || !n.label.fr || !n.label.en) err.push(`${code} : libellé {fr, en} requis (${path})`);
        return;
      }
      if (!OPS.includes(n.op)) { err.push(`${code} : opérateur inconnu « ${n.op} » (${path})`); return; }
      if (!Array.isArray(n.items) || !n.items.length) err.push(`${code} : ${n.op} sans critère (${path})`);
      if (n.op === 'SEQ' && (n.items || []).length !== 2) err.push(`${code} : SEQ demande exactement 2 critères (${path})`);
      if (n.op === 'K' && !(+n.k >= 1 && +n.k <= (n.items || []).length)) err.push(`${code} : K demande 1 ≤ k ≤ n (${path})`);
      (n.items || []).forEach((k, i) => walk(k, `${path}.${i}`));
    };
    walk(chain.condition, 'condition');
    return err;
  }

  root.AngorChains = { ramp, rolling, sustain, node, explain, levelOf, evaluatePoint, evaluateChain, validate, applies,
    LEVELS, DEFAULT_THRESHOLDS };
  if (typeof module !== 'undefined') module.exports = root.AngorChains;
})(typeof window !== 'undefined' ? window : globalThis);
