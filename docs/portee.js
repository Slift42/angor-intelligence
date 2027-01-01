/* Rayon d'action d'un incident (v0.201) : dessin et texte, communs à la carte et à la fiche. Calcul : veille/portee.py.
   e.reach = {km, basis, core, k} ; e.zone = {p: [[[lat, lon], …], …], by} ; e.reach_check = {n, inside, far, announced}. */
window.AngorReach = (function () {
  'use strict';
  const SITE = ['official', 'zones', 'model', 'places'];
  const rad = Math.PI / 180;
  function km(a, b, c, d) { const x = Math.sin((c - a) * rad / 2) ** 2 + Math.cos(a * rad) * Math.cos(c * rad) * Math.sin((d - b) * rad / 2) ** 2; return 12742 * Math.asin(Math.min(1, Math.sqrt(x))); }
  function inRing(la, lo, r) { let k = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][0] > la) !== (r[j][0] > la) && lo < (r[j][1] - r[i][1]) * (la - r[i][0]) / ((r[j][0] - r[i][0]) || 1e-12) + r[i][1]) k = !k; return k; }
  const polys = e => e.reach && ['official', 'places'].includes(e.reach.basis) && e.zone && e.zone.p && e.zone.p.length ? e.zone.p : null;
  // un site (ou un point d'un trajet) est-il dans la zone d'action ? Une simple estimation ne suffit pas (même règle que le robot)
  function covers(e, target) {
    const r = e.reach; if (!r || !SITE.includes(r.basis) || e.lat == null) return false;
    const pts = target.points || [[target.lat, target.lon]], p = polys(e);
    return pts.some(([la, lo]) => la != null && (p ? p.some(x => inRing(la, lo, x)) : km(e.lat, e.lon, la, lo) <= r.km));
  }
  function draw(L, e, color) {
    const r = e.reach; if (!r) return null;
    const halo = { color: '#fff', weight: 5, opacity: 0.75, fill: false, interactive: false };   // lisible sur tous les fonds
    const p = polys(e), st = { color, weight: 2, fillColor: color, fillOpacity: 0.13, interactive: false, dashArray: r.basis === 'estimate' ? '6 6' : null }, g = L.featureGroup();
    if (p) { p.forEach(x => L.polygon(x, halo).addTo(g)); p.forEach(x => L.polygon(x, st).addTo(g)); }
    else { if (r.basis !== 'estimate') L.circle([e.lat, e.lon], Object.assign({ radius: r.km * 1000 }, halo)).addTo(g); L.circle([e.lat, e.lon], Object.assign({ radius: r.km * 1000 }, st)).addTo(g); }
    if (r.core) L.circle([e.lat, e.lon], Object.assign({}, st, { radius: r.core * 1000, weight: 1, fillOpacity: 0.18 })).addTo(g);
    return g;
  }
  const n = (x, en) => Number(x).toLocaleString(en ? 'en-GB' : 'fr-FR');
  function text(e, en) {
    const r = e.reach; if (!r) return '';
    const T = (f, a) => en ? a : f, by = e.zone && e.zone.by ? ' (' + e.zone.by + ')' : '';
    if (r.basis === 'official') return polys(e) ? T(`Zone publiée par le service officiel${by}, jusqu'à ${n(r.km)} km du centre`, `Area published by the official service${by}, up to ${n(r.km, 1)} km from its centre`)
      : T(`${n(r.km)} km : vents de plus de 63 km/h${by}`, `${n(r.km, 1)} km: winds above 63 km/h${by}`);
    if (r.basis === 'places') return T(`${(e.lieux || []).length} lieux cités par la presse, 25 km autour de chacun`, `${(e.lieux || []).length} places reported by the press, 25 km around each`);   // v0.224 : une crise, une fiche
    if (r.basis === 'zones') return T(`≈ ${n(r.km)} km : cercle qui contient les zones officielles${by}`, `≈ ${n(r.km, 1)} km: circle containing the official areas${by}`);
    if (r.basis === 'model') return T(`≈ ${n(r.km)} km : secousse forte`, `≈ ${n(r.km, 1)} km: strong shaking`) + (r.core ? T(` ; dégâts possibles jusqu'à ${n(r.core)} km`, `; damage possible up to ${n(r.core, 1)} km`) : '') + T(' (calcul d\'après la magnitude et la profondeur)', ' (computed from magnitude and depth)');
    return T(`≈ ${n(r.km)} km : ordre de grandeur pour ce type d'aléa et cette gravité, pas une mesure`, `≈ ${n(r.km, 1)} km: order of magnitude for this hazard and severity, not a measurement`)
      + (r.k ? T(`, corrigé ×${n(r.k)} d'après les dégâts recensés`, `, corrected ×${n(r.k, 1)} from recorded damage`) : '');
  }
  function check(e, en) {
    const c = e.reach_check; if (!c || !e.reach) return '';
    return en ? `${c.n} damage report(s) recorded nearby since, ${c.inside} within the radius; the farthest ${n(c.far, 1)} km from the centre`
      : `${c.n} dégât(s) recensé(s) depuis à proximité, dont ${c.inside} dans le rayon ; le plus éloigné à ${n(c.far)} km du centre`;
  }
  return { covers, draw, text, check };
})();
