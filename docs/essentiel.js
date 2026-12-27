/* L'essentiel d'un incident en quatre cases (v0.203) : bilan, moment, lieu, fiabilité. Commun à la carte et à la fiche.
   e.toll = {dead, injured, missing, affected, displaced, buildings, roads_km, ha, lo, hi, n, official, by, url} (veille/bilan_humain.py). */
window.AngorFacts = (function () {
  'use strict';
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const num = (x, en) => Number(x).toLocaleString(en ? 'en-GB' : 'fr-FR');
  const NOUN = { dead: ['mort', 'morts', 'dead', 'dead'], injured: ['blessé', 'blessés', 'injured', 'injured'], missing: ['disparu', 'disparus', 'missing', 'missing'],
    affected: ['personne touchée', 'personnes touchées', 'person affected', 'people affected'], displaced: ['déplacé', 'déplacés', 'displaced', 'displaced'],
    buildings: ['bâtiment touché', 'bâtiments touchés', 'building hit', 'buildings hit'], roads_km: ['km de route', 'km de routes', 'km of road', 'km of roads'], ha: ['hectare', 'hectares', 'hectare', 'hectares'] };
  const word = (k, n, en) => NOUN[k][(en ? 2 : 0) + (n > 1 ? 1 : 0)];
  const one = (t, k, en) => (k === 'dead' && t.lo != null ? num(t.lo, en) + '–' + num(t.hi, en) : num(t[k], en)) + ' ' + word(k, k === 'dead' && t.hi ? t.hi : t[k], en);
  const KEYS = Object.keys(NOUN);
  // chiffres présents, du plus grave au moins grave ; « 0 mort » n'est montré que s'il vient d'une source officielle
  const given = t => KEYS.filter(k => t && t[k] != null && (t[k] > 0 || (k === 'dead' && t.official)));
  function chip(e, en) { if (e.std) return '';   /* v0.210 : le bilan est déjà dans le titre analytique */ const t = e.toll, k = t && given(t).find(x => t[x] > 0); return k === 'dead' || k === 'injured' || k === 'missing' ? one(t, k, en) : ''; }
  function tollSub(t, keys, en) {
    const rest = keys.slice(1, 4).map(k => one(t, k, en)).join(' · ');
    const who = t.official ? (en ? 'official source: ' : 'source officielle : ') + t.by : t.lo != null ? (en ? 'sources disagree' : 'les sources divergent')
      : t.n > 1 ? (en ? t.n + ' sources give a figure' : t.n + ' sources donnent un chiffre') : (en ? 'according to ' : 'selon ') + t.by;
    return [rest, who].filter(Boolean);
  }
  /* o : { ago, when, place, prec, adm, admText, indep } déjà traduits par la page */
  function html(e, o, en) {
    const L = (fr, a) => en ? a : fr, t = e.toll, keys = t ? given(t) : [], cell = (k, big, subs, cls) =>
      `<div class="fx${cls ? ' ' + cls : ''}"><dt>${esc(k)}</dt><dd><b>${big}</b>${subs.filter(Boolean).map(s => `<span>${esc(s)}</span>`).join('')}</dd></div>`;
    const safe = t && /^https?:\/\//.test(t.url || '');
    return `<dl class="facts">${cell(L('Bilan', 'Toll'), keys.length ? (safe ? `<a href="${esc(t.url)}" target="_blank" rel="noopener noreferrer">${esc(one(t, keys[0], en))}</a>` : esc(one(t, keys[0], en))) : esc(L('Non chiffré', 'No figure')),
      keys.length ? tollSub(t, keys, en) : [L('aucune source ne donne de nombre', 'no source gives a number')], keys.length && t[keys[0]] > 0 && ['dead', 'injured', 'missing'].includes(keys[0]) ? 'fx-toll' : '')}
      ${cell(L('Quand', 'When'), esc(o.ago), [o.when])}
      ${cell(L('Où', 'Where'), esc(o.place || '—'), [o.prec])}
      ${cell(L('Fiabilité', 'Reliability'), o.adm ? esc(o.adm) : '—', [o.admText, o.indep > 1 ? L(o.indep + ' sources indépendantes', o.indep + ' independent sources') : L('une seule source', 'single source')])}</dl>`;
  }
  /* Grille libre de quatre cases (fiche pays) : [[titre, valeur, [précisions], rouge ?], …] */
  const grid = cells => `<dl class="facts">${cells.map(([k, big, subs, red]) => `<div class="fx${red ? ' fx-toll' : ''}"><dt>${esc(k)}</dt><dd><b>${esc(big)}</b>${(subs || []).filter(Boolean).map(s => `<span>${esc(s)}</span>`).join('')}</dd></div>`).join('')}</dl>`;
  // le titre donne-t-il déjà ce chiffre ? (évite « 3 morts · 3 morts, fillette… »)
  const told = (e, title) => { const t = e.toll; return !!t && [t.dead, t.hi, t.injured].some(n => n > 0 && new RegExp('(^|\\D)' + n + '(\\D|$)').test(String(title || '').replace(/(\d)[\s\u202f\u00a0.,](?=\d{3})/g, '$1'))); };
  return { html, chip, grid, told };
})();
