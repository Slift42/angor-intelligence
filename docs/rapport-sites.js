/* Angor Intelligence – rapport de mes sites (v0.33) : événements dans le rayon de chaque site sur la période choisie
   (7, 30 ou 90 jours), évolution face à la période précédente, historique des 13 dernières semaines, catégories, point
   d'attention, liste détaillée avec sources. Imprimable en PDF (une page par site). Comptes validés : données du coffre
   (vault.js) ; sites du compte, de ce navigateur et de la configuration. */
(function () {
  'use strict';
  const A = window.AngorAccount;
  let D = {}, CATS = {}, RISK = {};   // lus au démarrage : le coffre charge data.js après ce script
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  try { const th = JSON.parse(localStorage.getItem('vs-theme')); if (th) document.documentElement.dataset.theme = th; } catch (e) { /* */ }
  const ls = k => { try { return JSON.parse(localStorage.getItem(k)) || []; } catch (e) { return []; } };
  const main = $('#main'), DAY = 86400000;
  const cat = c => (CATS[c] && (window.AngorPick || (o => o && o.fr))(CATS[c])) || c || '—';
  const fmt = d => new Date(d).toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' });
  const fmtT = d => new Date(d).toLocaleString('fr-FR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
  const S = { days: 7, minSev: 1, sites: [], profile: null };

  function km(a, b, c, d) {
    const r = Math.PI / 180, x = Math.sin((c - a) * r / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin((d - b) * r / 2) ** 2;
    return 12742 * Math.asin(Math.sqrt(x));
  }
  function collectSites() {
    const seen = new Set(), out = [];
    const add = (arr, origin) => (arr || []).forEach(s => {
      if (typeof s.lat !== 'number' || typeof s.lon !== 'number') return;
      const key = `${(s.name || '').toLowerCase()}|${s.lat.toFixed(3)}|${s.lon.toFixed(3)}`;
      if (seen.has(key)) return; seen.add(key);
      out.push({ name: s.name || 'Site', lat: s.lat, lon: s.lon, radius: +s.radius_km || 50, origin });
    });
    add((S.profile || {}).sites, 'compte'); add(ls('vs-sites'), 'navigateur'); add(D.sites, 'configuration');
    return out;
  }
  function analyse(site, now) {
    const evs = (D.events || []).filter(e => typeof e.lat === 'number' && (e.severity || 1) >= S.minSev)
      .map(e => ({ e, d: km(site.lat, site.lon, e.lat, e.lon) })).filter(x => x.d <= site.radius);
    const t = x => new Date(x.e.date).getTime();
    const cur = evs.filter(x => t(x) >= now - S.days * DAY && t(x) <= now).sort((a, b) => (b.e.severity || 0) - (a.e.severity || 0) || t(b) - t(a));
    const prev = evs.filter(x => t(x) >= now - 2 * S.days * DAY && t(x) < now - S.days * DAY);
    const weeks = Array.from({ length: 13 }, (_, i) => { const end = now - (12 - i) * 7 * DAY; return evs.filter(x => t(x) > end - 7 * DAY && t(x) <= end).length; });
    const byCat = {}; cur.forEach(x => { byCat[x.e.category] = (byCat[x.e.category] || 0) + 1; });
    const grave = cur.filter(x => (x.e.severity || 0) >= 3);
    const attn = grave.slice().sort((a, b) => (b.e.severity || 0) - (a.e.severity || 0) || a.d - b.d)[0] || null;   // le plus grave, puis le plus proche
    const ctry = {}; evs.forEach(x => { if (x.e.country) ctry[x.e.country] = (ctry[x.e.country] || 0) + 1; });
    const iso = Object.entries(ctry).sort((a, b) => b[1] - a[1]).map(x => x[0])[0];
    return { site, cur, prev, weeks, byCat, grave, attn, iso, maxSev: cur.reduce((m, x) => Math.max(m, x.e.severity || 1), 0) };
  }
  function trend(a, b) {
    if (!b) return a ? '<span class="trend up">nouveau</span>' : '<span class="meta">stable</span>';
    const p = Math.round((a / b - 1) * 100);
    return p > 10 ? `<span class="trend up">↑ +${p} %</span>` : p < -10 ? `<span class="trend down">↓ ${p} %</span>` : '<span class="meta">stable</span>';
  }
  const sev = n => `<span class="sev s${n}">${n}</span>`;
  function riskLabel(iso) {   // niveau de risque pays d'Angor (1 minimal → 5), libellé de la taxonomie
    const r = RISK[iso], lv = r && ((D.taxonomy || {}).risk_levels || {})[r.level];
    return r ? `Pays : ${esc(iso)} · niveau de risque ${esc(r.level)}${lv && lv.fr ? ' (' + esc((window.AngorPick || (o => o && o.fr))(lv)) + ')' : ''}` : `Pays : ${esc(iso)}`;
  }

  function render() {
    const now = Date.now(), res = S.sites.map(s => analyse(s, now));
    const tot = res.reduce((a, r) => a + r.cur.length, 0), grave = res.reduce((a, r) => a + r.grave.length, 0);
    const period = `du ${fmt(now - S.days * DAY)} au ${fmt(now)}`;
    main.innerHTML = `<div class="card no-print"><div class="ctrl">
        <label class="f">Période<select class="i" id="p-days"><option value="7">7 derniers jours</option><option value="30">30 derniers jours</option><option value="90">90 derniers jours</option></select></label>
        <label class="f">Gravité minimale<select class="i" id="p-sev"><option value="1">Toutes</option><option value="2">2 et plus</option><option value="3">3 et plus (graves)</option></select></label>
        <button class="btn primary" id="p-print">Imprimer / PDF</button></div>
        <p class="hint" style="margin:8px 0 0">Sites pris en compte : ceux de votre compte, de ce navigateur et de la configuration (${S.sites.length}). Rayon : celui de chaque site. Pour un PDF, choisissez « Enregistrer au format PDF » dans la fenêtre d'impression.</p></div>
      <div class="card"><div class="rep-head"><h1>Rapport de mes sites</h1><span class="meta">${esc(period)} · généré le ${esc(fmtT(now))}${S.profile && S.profile.organization ? ' · ' + esc(S.profile.organization) : ''}</span></div>
        <p style="margin:10px 0 6px"><strong>${tot}</strong> événement(s) dans le rayon de vos ${res.length} site(s), dont <strong>${grave}</strong> grave(s) (gravité 3 ou 4).</p>
        ${res.length ? `<div class="scroll"><table class="t"><thead><tr><th>Site</th><th>Pays</th><th class="n">Événements</th><th class="n">Graves</th><th class="n">Max.</th><th>Évolution</th></tr></thead><tbody>
          ${res.map(r => `<tr><td><strong>${esc(r.site.name)}</strong><div class="meta">rayon ${r.site.radius} km</div></td><td>${esc(r.iso || '—')}</td><td class="n">${r.cur.length}</td><td class="n">${r.grave.length}</td><td class="n">${r.maxSev ? sev(r.maxSev) : '—'}</td><td>${trend(r.cur.length, r.prev.length)}</td></tr>`).join('')}
        </tbody></table></div><p class="meta">Évolution : comparaison avec les ${S.days} jours précédents.</p>` : `<div class="msg info">Aucun site enregistré. Ajoutez vos sites depuis la carte (onglet « Mes sites »), puis enregistrez-les dans votre compte (page Mon compte).</div>`}</div>
      ${res.map(siteCard).join('')}
      <p class="meta">Source : Angor Intelligence, à partir de sources ouvertes (presse, organismes officiels, bases publiques). Outil d'aide à la décision, sans garantie d'exhaustivité.</p>`;
    $('#p-days').value = String(S.days); $('#p-sev').value = String(S.minSev);
    $('#p-days').onchange = e => { S.days = +e.target.value; render(); };
    $('#p-sev').onchange = e => { S.minSev = +e.target.value; render(); };
    $('#p-print').onclick = () => window.print();
  }
  function siteCard(r) {
    const s = r.site, mx = Math.max(1, ...r.weeks);
    const cats = Object.entries(r.byCat).sort((a, b) => b[1] - a[1]);
    return `<section class="card site"><div class="rep-head"><h2>${esc(s.name)}</h2><span class="meta">${s.lat.toFixed(3)}, ${s.lon.toFixed(3)} · rayon ${s.radius} km · ${esc(s.origin)}</span></div>
      ${r.iso ? `<p class="meta" style="margin:4px 0 0">${riskLabel(r.iso)}</p>` : ''}
      <div class="stats" style="margin:10px 0"><div class="stat"><div class="n">${r.cur.length}</div><div class="l">événements (${S.days} j)</div></div>
        <div class="stat"><div class="n">${r.grave.length}</div><div class="l">graves (3-4)</div></div>
        <div class="stat"><div class="n">${r.maxSev ? r.maxSev : '—'}</div><div class="l">gravité maximale</div></div>
        <div class="stat"><div class="n" style="font-size:18px">${trend(r.cur.length, r.prev.length)}</div><div class="l">face aux ${S.days} j précédents</div></div></div>
      <h3>Historique : événements par semaine (13 semaines)</h3>
      <div class="bars" role="img" aria-label="Événements par semaine dans le rayon, 13 dernières semaines : ${r.weeks.join(', ')}">${r.weeks.map((n, i) => `<div class="${i === 12 ? 'cur' : ''}" style="height:${Math.round(n / mx * 100)}%" title="${n} événement(s)"></div>`).join('')}</div>
      <div class="bars-x"><span>il y a 13 semaines</span><span>max. ${mx} / semaine</span><span>cette semaine : ${r.weeks[12]}</span></div>
      ${cats.length ? `<h3>Catégories</h3><div class="cats">${cats.map(([c, n]) => `<span>${esc(cat(c))} · ${n}</span>`).join('')}</div>` : ''}
      ${r.attn ? `<h3>Point d'attention</h3><div class="attn">${sev(r.attn.e.severity)} <strong>${esc(window.AngorTitle ? AngorTitle(r.attn.e) : r.attn.e.title_fr || r.attn.e.title)}</strong><div class="meta">${esc(fmtT(r.attn.e.date))} · à ${Math.round(r.attn.d)} km · ${esc(AngorLoc(r.attn.e.place))}</div></div>` : ''}
      <h3>Événements de la période</h3>
      ${r.cur.length ? `<div class="scroll"><table class="t"><thead><tr><th>Date</th><th class="n">Distance</th><th>Gravité</th><th>Catégorie</th><th>Événement</th></tr></thead><tbody>
        ${r.cur.slice(0, 60).map(x => `<tr><td>${esc(fmtT(x.e.date))}</td><td class="n">${Math.round(x.d)} km</td><td>${sev(x.e.severity || 1)}</td><td>${esc(cat(x.e.category))}</td>
          <td translate="no">${esc(window.AngorTitle ? AngorTitle(x.e) : x.e.title_fr || x.e.title)}<div class="meta">${esc(AngorLoc(x.e.place))}${x.e.url ? ` · <a href="${esc(x.e.url)}" target="_blank" rel="noopener">source</a>` : ''}</div></td></tr>`).join('')}
      </tbody></table></div>${r.cur.length > 60 ? `<p class="meta">… et ${r.cur.length - 60} autre(s).</p>` : ''}` : '<p class="meta">Aucun événement dans le rayon sur la période.</p>'}</section>`;
  }

  async function start() {
    D = window.VS_DATA || {}; CATS = ((D.taxonomy || {}).categories) || {}; RISK = D.countries || {};
    if (A && A.enabled && A.session) { try { S.profile = await A.profile(); } catch (e) { S.profile = null; } }
    if (window.VS_DATA_MISSING || !(D.events || []).length) { main.innerHTML = '<div class="card"><div class="msg warn">Données indisponibles pour le moment (collecte en cours ou compte non validé).</div></div>'; return; }
    S.sites = collectSites();
    render();
  }
  if (window.AngorVault) window.AngorVault.ready(start); else start();
})();
