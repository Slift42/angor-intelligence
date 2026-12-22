/* Angor Intelligence – carte mondiale des risques « à l'instant T » (suivi n° 90, v0.33).
   Affiche une carte imprimable (A3 ou A2 paysage, PDF par l'impression, PNG par téléchargement) :
   niveaux Angor par pays (1 à 5), foyers de conflit actifs (30 derniers jours), zones de vigilance maritime, pays
   dégradés / améliorés depuis un instantané passé (veille/risk_history.py), élections à surveiller par trimestre.
   Deux versions au choix (décision de Stef, 02/12/2026) :
     - « Clients »   : tout le détail, plus les sites du compte et leur niveau ;
     - « Marketing » : vitrine à diffuser (LinkedIn…) : niveaux, foyers, zones, évolutions, élections ; ni sites, ni
                       chiffres internes.
   Données : VS_COUNTRIES (public), VS_DATA, VS_CALENDAR et VS_RISK_HISTORY (coffre, comptes validés). Tout est dessiné
   en un seul SVG (projection Equal Earth), pour que le PDF et le PNG soient identiques à l'écran. */
(function () {
  'use strict';
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  try { const th = JSON.parse(localStorage.getItem('vs-theme')); if (th) document.documentElement.dataset.theme = th; } catch (e) { /* */ }
  const A = window.AngorAccount, main = $('#main'), DAY = 86400000;
  const W = 1680, H = 1188;                       // A3 paysage (420 × 297 mm) à 4 px/mm
  const LV = { 1: '#CFE0D6', 2: '#93B8A8', 3: '#E8B45A', 4: '#D0663A', 5: '#7A1D2D' };
  const NODATA = '#E4E1D9', INK = '#13263D', MUTED = '#5E6B78', PAPER = '#FBFAF7', ACCENT = '#C66A28';
  const SANS = "'Inter', Arial, Helvetica, sans-serif", SERIF = "'Newsreader', Georgia, serif";   // v0.150 : charte Cartographe
  const SEC = new Set(['armed_conflict', 'terrorism', 'attack']);
  // zones de vigilance maritime : sélection éditoriale Angor (centre, demi-axes en degrés)
  const SEA = [
    { lon: 3.5, lat: 2.5, rx: 9, ry: 5, fr: 'Golfe de Guinée', en: 'Gulf of Guinea' },
    { lon: 39.5, lat: 18.5, rx: 4, ry: 7, fr: 'Mer Rouge', en: 'Red Sea' },
    { lon: 50, lat: 11.5, rx: 8, ry: 4.5, fr: 'Golfe d’Aden, Somalie', en: 'Gulf of Aden, Somalia' },
    { lon: 56.8, lat: 25.8, rx: 3.5, ry: 2.5, fr: 'Ormuz', en: 'Hormuz' },
    { lon: 103, lat: 2, rx: 5, ry: 3.5, fr: 'Malacca, Singapour', en: 'Malacca, Singapore' },
    { lon: 121, lat: 6.5, rx: 4.5, ry: 4, fr: 'Sulu, Célèbes', en: 'Sulu, Celebes' },
    { lon: 34, lat: 43.5, rx: 6, ry: 2.6, fr: 'Mer Noire', en: 'Black Sea' },
    { lon: -66.5, lat: 12.5, rx: 6, ry: 2.6, fr: 'Caraïbes du Sud', en: 'Southern Caribbean' },
  ];
  const T = {
    fr: { kicker: 'ANGOR INTELLIGENCE · RISQUES SÉCURITAIRES PAR PAYS', title: m => `Carte des risques · ${m}`,
      at: d => `Situation au ${d}`, lv: ['', 'Minimal', 'Faible', 'Modéré', 'Élevé', 'Extrême'], legend: 'Niveau de risque',
      hot: 'Foyer de conflit actif (30 j)', sea: 'Zone de vigilance maritime', site: 'Vos sites',
      down: n => `${n} pays dégradés`, up: n => `${n} pays améliorés`, since: d => `depuis le ${d}`,
      downSub: 'Hausse du niveau ou d’une composante.',
      upSub: 'Baisse du niveau ou d’une composante.',
      none: 'Aucun', nohist: d => `Historique en constitution : premier instantané le ${d}. Les évolutions apparaîtront au fil des semaines.`,
      elec: 'Élections à surveiller', elecSub: 'Pays de niveau 3 ou plus, 12 prochains mois (agenda Angor).', q: (q, y) => `T${q} ${y}`,
      comp: { advisories: 'Avis aux voyageurs', security: 'Sécurité', hazards: 'Catastrophes, épidémies', level: 'Niveau global' },
      sites: 'Vos sites', sitesSub: 'Niveau du pays de chaque site.', more: n => `… et ${n} autre(s)`,
      method: 'Méthode : niveau Angor de 1 (minimal) à 5 (extrême) par pays : avis aux voyageurs officiels (60 %), activité sécuritaire des 7 derniers jours (30 %), catastrophes et épidémies (10 %) ; au moins « élevé » si un gouvernement déconseille tout voyage ; ajusté le cas échéant par un analyste.',
      foot: 'Source : Angor Intelligence, d’après des sources ouvertes. Outil d’aide à la décision, sans garantie d’exhaustivité ; à croiser avec une analyse à jour avant tout déplacement.',
      cta: 'Veille quotidienne, alertes et analyses : angor.fr', vClients: 'Version clients', vMkt: 'Version publique' },
    en: { kicker: 'ANGOR INTELLIGENCE · COUNTRY SECURITY RISK', title: m => `Risk map · ${m}`,
      at: d => `Situation as of ${d}`, lv: ['', 'Minimal', 'Low', 'Moderate', 'High', 'Extreme'], legend: 'Risk level',
      hot: 'Active conflict hotspot (30 d)', sea: 'Maritime watch area', site: 'Your sites',
      down: n => `${n} countries downgraded`, up: n => `${n} countries upgraded`, since: d => `since ${d}`,
      downSub: 'Higher level or component.',
      upSub: 'Lower level or component.',
      none: 'None', nohist: d => `History being built: first snapshot on ${d}. Changes will appear over the coming weeks.`,
      elec: 'Elections to watch', elecSub: 'Countries at level 3 or above, next 12 months (Angor calendar).', q: (q, y) => `Q${q} ${y}`,
      comp: { advisories: 'Travel advisories', security: 'Security', hazards: 'Disasters, epidemics', level: 'Overall level' },
      sites: 'Your sites', sitesSub: 'Country level of each site.', more: n => `… and ${n} more`,
      method: 'Method: Angor level from 1 (minimal) to 5 (extreme) per country: official travel advisories (60%), security activity over the last 7 days (30%), disasters and epidemics (10%); at least “high” when a government advises against all travel; adjusted by an analyst where needed.',
      foot: 'Source: Angor Intelligence, from open sources. Decision-support tool, not exhaustive; cross-check with up-to-date analysis before any travel.',
      cta: 'Daily monitoring, alerts and analysis: angor.fr', vClients: 'Client edition', vMkt: 'Public edition' },
  };
  const S = { version: 'clients', lang: window.AngorLang === 'en' ? 'en' : 'fr', cmp: 30, size: 'A3', title: '', sites: [] };
  let D = {}, G = { features: [] }, CAL = { events: [] }, HIST = null;

  // ------------------------------------------------------------------ projection Equal Earth
  const A1 = 1.340264, A2 = -0.081106, A3 = 0.000893, A4 = 0.003796, M = Math.sqrt(3) / 2, R = Math.PI / 180;
  function ee(lon, lat) {
    const th = Math.asin(M * Math.sin(lat * R)), t2 = th * th, t6 = t2 * t2 * t2;
    return [lon * R * Math.cos(th) / (M * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2))), -th * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))];
  }
  const MAP = { x: 30, y: 128, w: W - 60, h: 700 };
  let K = 1, OX = 0, OY = 0;
  function fit() {   // bornes du monde sans l'Antarctique (latitudes −57 à 84)
    const xs = [ee(-180, 0)[0], ee(180, 0)[0]], ys = [ee(0, 84)[1], ee(0, -57)[1]];
    K = Math.min(MAP.w / (xs[1] - xs[0]), MAP.h / (ys[1] - ys[0]));
    OX = MAP.x + (MAP.w - (xs[1] - xs[0]) * K) / 2 - xs[0] * K;
    OY = MAP.y + (MAP.h - (ys[1] - ys[0]) * K) / 2 - ys[0] * K;
  }
  const P = (lon, lat) => { const [x, y] = ee(lon, Math.max(-57, lat)); return [OX + x * K, OY + y * K]; };
  function pathOf(geom) {
    const polys = geom.type === 'Polygon' ? [geom.coordinates] : geom.type === 'MultiPolygon' ? geom.coordinates : [];
    let d = '';
    for (const poly of polys) for (const ring of poly) {
      if (ring.every(c => c[1] < -57)) continue;
      ring.forEach((c, i) => { const [x, y] = P(c[0], c[1]); d += (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1); });
      d += 'Z';
    }
    return d;
  }

  // ------------------------------------------------------------------ données
  const name = iso => { const f = G.features.find(x => x.properties.iso2 === iso); return f ? (S.lang === 'en' ? f.properties.name_en : f.properties.name_fr) || iso : iso; };
  const level = iso => ((D.countries || {})[iso] || {}).level || 0;
  const fmtD = (d, l) => new Date(d).toLocaleDateString(l === 'en' ? 'en-GB' : 'fr-BE', { day: '2-digit', month: '2-digit', year: 'numeric' });
  const monthY = (d, l) => new Date(d).toLocaleDateString(l === 'en' ? 'en-GB' : 'fr-BE', { month: 'long', year: 'numeric' });

  function hotspots(now) {
    const n = {};
    for (const e of D.events || []) {
      if (!SEC.has(e.category) || (e.severity || 0) < 3 || !e.country) continue;
      const t = Date.parse(e.date);
      if (!(t >= now - 30 * DAY && t <= now + DAY)) continue;
      n[e.country] = (n[e.country] || 0) + 1;
    }
    return Object.entries(n).filter(([, c]) => c >= 3).sort((a, b) => b[1] - a[1]).slice(0, 14).map(([iso]) => iso);
  }
  function changes(now) {
    const snaps = (HIST && HIST.snapshots) || [];
    if (!snaps.length) return { first: null, ref: null, down: [], up: [] };
    const target = now - S.cmp * DAY;
    const past = snaps.filter(s => Date.parse(s.date) <= now - 3 * DAY);
    const ref = past.sort((a, b) => Math.abs(Date.parse(a.date) - target) - Math.abs(Date.parse(b.date) - target))[0];
    if (!ref) return { first: snaps[0].date, ref: null, down: [], up: [] };
    const fields = HIST.fields || ['level', 'advisories', 'security', 'hazards'];
    const down = [], up = [];
    for (const [iso, r] of Object.entries(D.countries || {})) {
      const old = ref.levels[iso]; if (!old || !r.level) continue;
      const comp = r.components || {};
      let best = null;
      fields.slice(1).forEach((f, i) => {
        const a = old[i + 1], b = comp[f];
        if (a == null || b == null) return;
        const dlt = b - a;
        if (!best || Math.abs(dlt) > Math.abs(best.d)) best = { f, d: dlt };
      });
      const dl = r.level - old[0];
      const item = { iso, level: r.level, from: old[0], why: best && Math.abs(best.d) >= 0.05 ? best.f : 'level', strong: dl !== 0 };
      if (dl > 0 || (dl === 0 && best && best.d >= 0.15)) down.push(item);
      else if (dl < 0 || (dl === 0 && best && best.d <= -0.15)) up.push(item);
    }
    const ord = (a, b) => (b.strong - a.strong) || (b.level - a.level) || name(a.iso).localeCompare(name(b.iso));
    return { first: snaps[0].date, ref: ref.date, down: down.sort(ord), up: up.sort(ord) };
  }
  function elections(now) {
    const out = {};
    for (const e of CAL.events || []) {
      if (e.type !== 'election' || !e.iso) continue;
      const t = Date.parse(e.d); if (!(t >= now - DAY && t <= now + 366 * DAY)) continue;
      if (level(e.iso) < 3 && e.iso !== 'FR') continue;
      const d = new Date(t), key = `${d.getFullYear()}-${Math.floor(d.getMonth() / 3) + 1}`;
      (out[key] = out[key] || new Set()).add(e.iso);
    }
    return Object.keys(out).sort().slice(0, 4).map(k => ({ y: +k.slice(0, 4), q: +k.slice(5), isos: [...out[k]] }));
  }

  // ------------------------------------------------------------------ dessin
  function txt(x, y, s, o = {}) {
    return `<text x="${x}" y="${y}" font-family="${o.serif ? SERIF : SANS}" font-size="${o.size || 15}" font-weight="${o.w || 400}" fill="${o.fill || INK}"${o.anchor ? ` text-anchor="${o.anchor}"` : ''}${o.ls ? ` letter-spacing="${o.ls}"` : ''}>${esc(s)}</text>`;
  }
  function wrap(s, max) {
    const out = []; let cur = '';
    for (const w of String(s).split(/\s+/)) { if ((cur + ' ' + w).trim().length > max) { out.push(cur); cur = w; } else cur = (cur + ' ' + w).trim(); }
    if (cur) out.push(cur);
    return out;
  }
  function list(x, y, items, max, row) {   // [{sq, label, note}] → lignes, « … et n autres »
    let out = '';
    const off = 20 + Math.max(0, ...items.slice(0, max).map(it => it.label.length)) * 10.4 + 14;   // notes alignées en colonne
    items.slice(0, max).forEach((it, i) => {
      const yy = y + i * row;
      out += `<rect x="${x}" y="${yy - 11}" width="12" height="12" rx="2" fill="${it.sq}"/>` + txt(x + 20, yy, it.label, { size: 15, w: 600 }) +
        (it.note ? txt(x + off, yy, it.note, { size: 13.5, fill: MUTED }) : '');
    });
    if (items.length > max) out += txt(x + 20, y + max * row, T[S.lang].more(items.length - max), { size: 13.5, fill: MUTED });
    return out;
  }

  function build() {
    fit();
    const L = T[S.lang], now = Date.now(), mkt = S.version === 'marketing';
    const title = S.title || L.title(monthY(now, S.lang));
    let svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(title)}">
      <defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="7" stroke="#2F5D62" stroke-width="2" opacity=".55"/></pattern></defs>
      <rect width="${W}" height="${H}" fill="${PAPER}"/>
      <rect x="30" y="34" width="56" height="5" fill="${ACCENT}"/>`;
    svg += txt(30, 64, L.kicker, { size: 15, w: 700, fill: ACCENT, ls: 2.5 }) + txt(30, 112, title, { size: 46, serif: true }) +
      txt(W - 30, 64, 'ANGOR', { size: 30, w: 700, anchor: 'end', ls: 6 }) + txt(W - 30, 86, 'INTELLIGENCE', { size: 13, w: 600, anchor: 'end', fill: MUTED, ls: 4.5 }) +
      txt(W - 30, 112, `${L.at(fmtD(now, S.lang))} · ${mkt ? L.vMkt : L.vClients}`, { size: 15, anchor: 'end', fill: MUTED });
    // pays
    svg += '<g stroke="#FFFFFF" stroke-width="0.6" stroke-linejoin="round">';
    for (const f of G.features) {
      const d = pathOf(f.geometry); if (!d) continue;
      const lv = level(f.properties.iso2);
      svg += `<path d="${d}" fill="${LV[lv] || NODATA}"><title>${esc(name(f.properties.iso2))}${lv ? ' · ' + esc(L.lv[lv]) : ''}</title></path>`;
    }
    svg += '</g>';
    // zones maritimes
    for (const z of SEA) {
      const [cx, cy] = P(z.lon, z.lat), [ex] = P(z.lon + z.rx, z.lat), [, ey] = P(z.lon, z.lat + z.ry);
      svg += `<ellipse cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" rx="${Math.abs(ex - cx).toFixed(1)}" ry="${Math.abs(cy - ey).toFixed(1)}" fill="url(#hatch)" stroke="#2F5D62" stroke-width="1.2" stroke-dasharray="4 3"/>`;
    }
    // libellés des pays critiques et foyers de conflit
    const hot = hotspots(now);
    const boxes = hot.map(iso => { const f = G.features.find(x => x.properties.iso2 === iso), lb = f && f.properties.label; if (!lb) return null; const [x, y] = P(lb[0], lb[1]); return [x - 13, y - 13, x + 13, y + 13]; }).filter(Boolean);
    const clash = b => boxes.some(o => b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1]);
    for (const f of G.features) {   // nom des pays critiques, s'il tient sans chevaucher un foyer ou un autre nom
      const iso = f.properties.iso2, lb = f.properties.label;
      if (level(iso) !== 5 || !lb || hot.includes(iso)) continue;
      const nm = name(iso).toUpperCase(), [x, y] = P(lb[0], lb[1]), w = nm.length * 7.2, b = [x - w / 2 - 3, y - 8, x + w / 2 + 3, y + 7];
      if (nm.length > 12 || clash(b)) continue;
      boxes.push(b);
      svg += txt(x.toFixed(1), (y + 4).toFixed(1), nm, { size: 10.5, w: 700, fill: '#FFFFFF', anchor: 'middle' });
    }
    for (const iso of hot) {
      const f = G.features.find(x => x.properties.iso2 === iso); const lb = f && f.properties.label; if (!lb) continue;
      const [x, y] = P(lb[0], lb[1]);
      svg += `<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)})"><circle r="11.5" fill="#FFFFFF" stroke="${INK}" stroke-width="2"/><path d="M-5 -5L5 5M5 -5L-5 5" stroke="${INK}" stroke-width="2.2" stroke-linecap="round"/><title>${esc(name(iso))}</title></g>`;
    }
    // sites du compte (version clients)
    if (!mkt) for (const s of S.sites) {
      const [x, y] = P(s.lon, s.lat);
      svg += `<rect x="${(x - 5).toFixed(1)}" y="${(y - 5).toFixed(1)}" width="10" height="10" fill="${INK}" stroke="#fff" stroke-width="1.5" transform="rotate(45 ${x.toFixed(1)} ${y.toFixed(1)})"><title>${esc(s.name)}</title></rect>`;
    }
    // légende (sur le Pacifique Sud)
    const lx = 40, ly = 560, lh = mkt ? 230 : 256;
    svg += `<rect x="${lx}" y="${ly}" width="250" height="${lh}" rx="10" fill="#FFFFFF" stroke="#DAD6CC"/>` + txt(lx + 18, ly + 30, L.legend.toUpperCase(), { size: 13, w: 700, ls: 1.5, fill: MUTED });
    [5, 4, 3, 2, 1].forEach((lv, i) => { svg += `<rect x="${lx + 18}" y="${ly + 46 + i * 27}" width="20" height="18" rx="3" fill="${LV[lv]}"/>` + txt(lx + 48, ly + 60 + i * 27, `${lv} · ${L.lv[lv]}`, { size: 15 }); });
    let yy = ly + 46 + 5 * 27 + 14;
    svg += `<g transform="translate(${lx + 28} ${yy})"><circle r="10" fill="#fff" stroke="${INK}" stroke-width="2"/><path d="M-4.5 -4.5L4.5 4.5M4.5 -4.5L-4.5 4.5" stroke="${INK}" stroke-width="2" stroke-linecap="round"/></g>` + txt(lx + 48, yy + 5, L.hot, { size: 14 });
    yy += 28; svg += `<ellipse cx="${lx + 28}" cy="${yy}" rx="11" ry="8" fill="url(#hatch)" stroke="#2F5D62" stroke-dasharray="4 3"/>` + txt(lx + 48, yy + 5, L.sea, { size: 14 });
    if (!mkt) { yy += 26; svg += `<rect x="${lx + 23}" y="${yy - 5}" width="10" height="10" fill="${INK}" transform="rotate(45 ${lx + 28} ${yy})"/>` + txt(lx + 48, yy + 5, L.site, { size: 14 }); }
    // bandeau du bas : évolutions, élections, sites ou méthode
    const by = 850, ch = changes(now), cols = mkt ? 3 : 4, cw = (W - 60 - (cols - 1) * 30) / cols;
    svg += `<line x1="30" x2="${W - 30}" y1="${by}" y2="${by}" stroke="#DAD6CC"/>`;
    const head = (x, big, label, sub) => txt(x, by + 44, big, { size: 34, w: 700, fill: ACCENT }) + txt(x + (String(big).length * 21 + 12), by + 44, label, { size: 16, w: 700, ls: 1 }) + sub.slice(0, 2).map((l, i) => txt(x, by + 66 + i * 17, l, { size: 13, fill: MUTED })).join('');
    const col = i => 30 + i * (cw + 30), rows = 9, maxc = Math.floor(cw / 8.4);
    const item = c => ({ sq: LV[c.level], label: name(c.iso).toUpperCase(), note: L.comp[c.why] });
    if (!ch.ref) {
      svg += head(col(0), '—', S.lang === 'en' ? 'CHANGES' : 'ÉVOLUTIONS', wrap(ch.first ? L.nohist(fmtD(ch.first, S.lang)) : L.nohist(fmtD(now, S.lang)), maxc));
    } else {
      const since = L.since(fmtD(ch.ref, S.lang));
      svg += head(col(0), ch.down.length, L.down('').trim().toUpperCase(), wrap(`${since}. ${L.downSub}`, maxc)) + list(col(0) + 2, by + 120, ch.down.map(item), rows, 22);
      svg += head(col(1), ch.up.length, L.up('').trim().toUpperCase(), wrap(`${since}. ${L.upSub}`, maxc)) + list(col(1) + 2, by + 120, ch.up.map(item), rows, 22);
    }
    const el = elections(now), ex = ch.ref ? col(2) : col(1);
    svg += txt(ex, by + 44, L.elec.toUpperCase(), { size: 16, w: 700, ls: 1 }) + wrap(L.elecSub, maxc).map((l, i) => txt(ex, by + 66 + i * 17, l, { size: 13, fill: MUTED })).join('');
    let ey = by + 120;
    if (!el.length) svg += txt(ex, ey, L.none, { size: 15, fill: MUTED });
    for (const q of el) {
      svg += txt(ex, ey, L.q(q.q, q.y), { size: 18, w: 700, fill: ACCENT });
      const lines = wrap(q.isos.map(name).join(' · '), maxc - 8).slice(0, 2);
      lines.forEach((l, i) => { svg += txt(ex + 78, ey + i * 19, l, { size: 14.5 }); });
      ey += Math.max(1, lines.length) * 19 + 12;
    }
    const siteCol = !mkt ? col(cols - 1) : null;
    if (!ch.ref) {   // historique en constitution : la méthode prend la 3e colonne
      svg += wrap(L.method, maxc).map((l, i) => txt(col(2), by + 44 + i * 19, l, { size: 14, fill: MUTED })).join('');
    }
    if (siteCol != null) {
      const sl = S.sites.map(s => ({ ...s, lv: level(s.iso) })).sort((a, b) => b.lv - a.lv);
      svg += txt(siteCol, by + 44, L.sites.toUpperCase(), { size: 16, w: 700, ls: 1 }) + txt(siteCol, by + 66, L.sitesSub, { size: 13, fill: MUTED }) +
        (sl.length ? list(siteCol + 2, by + 120, sl.map(s => ({ sq: LV[s.lv] || NODATA, label: s.name.slice(0, 26), note: s.lv ? `${name(s.iso)} · ${s.lv}` : name(s.iso) })), rows, 22) : txt(siteCol, by + 120, L.none, { size: 15, fill: MUTED }));
    }
    // pied
    svg += `<line x1="30" x2="${W - 30}" y1="${H - 56}" y2="${H - 56}" stroke="#DAD6CC"/>` + txt(30, H - 30, L.foot, { size: 12.5, fill: MUTED }) + (ch.ref ? txt(30, H - 13, L.method, { size: 12.5, fill: MUTED }) : '') +
      txt(W - 30, H - 26, mkt ? L.cta : `© Angor Intelligence ${new Date(now).getFullYear()}`, { size: 14, w: 700, anchor: 'end', fill: mkt ? ACCENT : MUTED });
    return svg + '</svg>';
  }

  // ------------------------------------------------------------------ export
  async function fontCss() {   // polices incluses dans le PNG (une image SVG ne charge pas de police externe)
    try {
      const css = await (await fetch('vendor/fonts/fonts.css')).text(), out = [];
      for (const m of css.matchAll(/@font-face\s*{[^}]*}/g)) {
        const block = m[0]; if (!/(Inter|Newsreader)'/.test(block) || /latin-ext/.test(block)) continue;   // v0.150 : polices de la charte, latin seulement (PNG plus léger)
        const u = /url\(["']?([^"')]+\.woff2)["']?\)/.exec(block); if (!u) continue;
        const buf = await (await fetch(new URL(u[1], new URL('vendor/fonts/fonts.css', location.href)))).arrayBuffer();
        let bin = ''; new Uint8Array(buf).forEach(b => { bin += String.fromCharCode(b); });
        out.push(block.replace(u[0], `url(data:font/woff2;base64,${btoa(bin)})`));
      }
      return out.join('\n');
    } catch (e) { return ''; }
  }
  async function png() {
    const btn = $('#b-png'); btn.disabled = true; btn.textContent = 'Préparation…';
    try {
      const css = await fontCss();
      const src = build().replace('<defs>', `<defs><style>${css}</style>`);
      const img = new Image(), url = URL.createObjectURL(new Blob([src], { type: 'image/svg+xml' }));
      await new Promise((ok, ko) => { img.onload = ok; img.onerror = ko; img.src = url; });
      const scale = S.size === 'A2' ? 2.83 : 2, c = document.createElement('canvas');
      c.width = W * scale; c.height = H * scale;
      const g = c.getContext('2d'); g.scale(scale, scale); g.drawImage(img, 0, 0, W, H);
      URL.revokeObjectURL(url);
      const blob = await new Promise(ok => c.toBlob(ok, 'image/png'));
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob); a.download = `angor-carte-risques-${new Date().toISOString().slice(0, 10)}-${S.version}-${S.lang}.png`;
      document.body.appendChild(a); a.click(); a.remove();
    } catch (e) { alertMsg('Téléchargement impossible dans ce navigateur : utilisez « Imprimer / PDF ».'); }
    btn.disabled = false; btn.textContent = 'Télécharger en PNG';
  }
  function alertMsg(m) { const el = $('#msg'); if (el) { el.textContent = m; el.hidden = false; } }

  // ------------------------------------------------------------------ page
  function render() {
    const seg = (id, opts, cur) => `<span class="seg" id="${id}" role="group">${opts.map(([v, l]) => `<button type="button" data-v="${v}" aria-pressed="${String(v) === String(cur)}">${esc(l)}</button>`).join('')}</span>`;
    main.innerHTML = `<div class="card no-print">
        <div class="ctrl">
          <div><div class="meta">Version</div>${seg('o-version', [['clients', 'Clients'], ['marketing', 'Marketing']], S.version)}</div>
          <div><div class="meta">Langue</div>${seg('o-lang', [['fr', 'FR'], ['en', 'EN']], S.lang)}</div>
          <div><div class="meta">Évolutions depuis</div>${seg('o-cmp', window.AngorLang === 'en' ? [[30, '30 d'], [90, '90 d'], [365, '1 y']] : [[30, '30 j'], [90, '90 j'], [365, '1 an']], S.cmp)}</div>
          <div><div class="meta">Format</div>${seg('o-size', [['A3', 'A3'], ['A2', 'A2']], S.size)}</div>
          <label class="f">Titre<input class="i" id="f-title" maxlength="70" translate="no" placeholder="${esc(T[S.lang].title(monthY(Date.now(), S.lang)))}" value="${esc(S.title)}"></label>
          <button class="btn primary" id="b-print" type="button">Imprimer / PDF</button>
          <button class="btn" id="b-png" type="button">Télécharger en PNG</button>
        </div>
        <p class="hint" style="margin:10px 0 0"><span>${S.version === 'marketing' ? 'Version Marketing : à diffuser (LinkedIn, présentations). Elle ne montre ni vos sites ni de chiffres internes.' : 'Version Clients : avec vos sites et leur niveau. Réservée à vos destinataires.'}</span> Pour le PDF : « Enregistrer au format PDF », format ${S.size} paysage, marges « Aucune ».</p>
        <p class="msg warn" id="msg" hidden></p>
      </div>
      <div class="poster-box"><div id="poster" translate="no">${build()}</div></div>`;
    const bind = (id, key, num) => main.querySelectorAll(`#${id} button`).forEach(b => { b.onclick = () => { S[key] = num ? +b.dataset.v : b.dataset.v; render(); }; });
    bind('o-version', 'version'); bind('o-lang', 'lang'); bind('o-cmp', 'cmp', true);
    main.querySelectorAll('#o-size button').forEach(b => { b.onclick = () => { S.size = b.dataset.v; $('#page-size').textContent = `@page { size: ${S.size} landscape; margin: 0; }`; render(); }; });
    $('#f-title').onchange = e => { S.title = e.target.value.trim(); render(); };
    $('#b-print').onclick = () => window.print();
    $('#b-png').onclick = png;
  }

  function sitesOf(profile) {
    const seen = new Set(), out = [], ls = k => { try { return JSON.parse(localStorage.getItem(k)) || []; } catch (e) { return []; } };
    for (const s of [...((profile || {}).sites || []), ...ls('vs-sites'), ...(D.sites || [])]) {
      if (typeof s.lat !== 'number' || typeof s.lon !== 'number') continue;
      const k = `${s.lat.toFixed(3)}|${s.lon.toFixed(3)}`; if (seen.has(k)) continue; seen.add(k);
      out.push({ name: s.name || 'Site', lat: s.lat, lon: s.lon, iso: s.country || countryAt(s.lon, s.lat) });
    }
    return out;
  }
  function countryAt(lon, lat) {   // pays d'un site : point dans le polygone (contours simplifiés)
    const inRing = r => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / (yj - yi) + xi) c = !c; } return c; };
    for (const f of G.features) {
      const g = f.geometry, polys = g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [];
      if (polys.some(p => inRing(p[0]) && !p.slice(1).some(inRing))) return f.properties.iso2;
    }
    return '';
  }

  async function start() {
    D = window.VS_DATA || {}; G = window.VS_COUNTRIES || { features: [] }; CAL = window.VS_CALENDAR || { events: [] }; HIST = window.VS_RISK_HISTORY || null;
    if (window.VS_DATA_MISSING || !Object.keys(D.countries || {}).length || !G.features.length) {
      main.innerHTML = '<div class="card"><div class="msg warn">Données indisponibles pour le moment (collecte en cours ou compte non validé).</div></div>';
      return;
    }
    let profile = null;
    if (A && A.enabled && A.session) { try { profile = await A.profile(); } catch (e) { profile = null; } }
    S.sites = sitesOf(profile);
    try { if (/^#(marketing|clients)$/.test(location.hash)) S.version = location.hash.slice(1); } catch (e) { /* */ }
    render();
  }
  if (window.AngorVault) window.AngorVault.ready(start); else start();
})();
