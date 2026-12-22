/* Tableaux de la page « Méthode des tendances » (FR et EN), sortis de la page en v0.174. */
(function () {
  'use strict';
  const M = window.VS_FS_METHOD;
  // page française ou anglaise (docs/methodology.html, générée par tools/build_help_en.py) : mêmes données bilingues
  const EN = document.documentElement.lang === 'en';
  const L = (fr, en) => EN ? en : fr;
  const T = (o, k) => o ? (EN ? (o[(k || '') + 'en'] || o[(k || '') + 'fr']) : o[(k || '') + 'fr']) : '';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const $ = id => document.getElementById(id);
  if (!M) { ['drivers', 'biblio'].forEach(id => { $(id).innerHTML = `<p class="muted">${L('Données de méthode indisponibles : elles sont publiées par le robot à la prochaine collecte.', 'Method data unavailable: the robot publishes it at the next collection.')}</p>`; }); return; }
  const fmt = d => { if (!d || !/^\d{4}/.test(d)) return d || ''; const p = d.split('-'); const dt = new Date(Date.UTC(+p[0], p[1] ? +p[1] - 1 : 0, p[2] ? +p[2] : 1, 12));
    return dt.toLocaleDateString(L('fr-FR', 'en-GB'), p.length === 3 ? { day: 'numeric', month: 'long', year: 'numeric' } : p.length === 2 ? { month: 'long', year: 'numeric' } : { year: 'numeric' }); };
  const ids = Object.keys(M.sources).sort((a, b) => M.sources[a].t.localeCompare(M.sources[b].t, L('fr', 'en')));
  const num = {}; ids.forEach((k, i) => { num[k] = i + 1; });
  const ref = k => M.sources[k] ? `<a class="ref" href="#src-${esc(k)}" title="${esc(M.sources[k].pub)}">[${num[k]}]</a>` : '';
  $('ver').textContent = L(`Version ${M.version} · mise à jour le ${fmt(M.updated)}.`, `Version ${M.version} · updated ${fmt(M.updated)}.`);
  // facteurs
  const byFam = {};
  M.drivers.forEach(d => { (byFam[d.family] = byFam[d.family] || []).push(d); });
  $('drivers').innerHTML = `<table><tr><th>${L('Famille', 'Family')}</th><th>${L('Facteur', 'Driver')}</th><th>${L('Indicateurs suivis', 'Indicators monitored')}</th></tr>${Object.entries(M.families).map(([k, f]) => (byFam[k] || []).map((d, i) =>
    `<tr>${i === 0 ? `<td rowspan="${byFam[k].length}"><span class="fam"><i class="sw" style="background:${esc(f.color)}"></i>${esc(T(f))}</span></td>` : ''}<td>${esc(T(d))}</td><td><ul>${d.indicators.map(x => `<li>${esc(T(x))} ${(x.src || []).map(ref).join('')}${x.auto ? ` <span class="badge" title="${esc(T((M.auto || {})[x.auto]))}">${L('intégré', 'built in')}</span>` : ''}</li>`).join('')}</ul></td></tr>`).join('')).join('')}</table>`;
  // échelles
  const S = M.scales;
  $('sc-likelihood').innerHTML = `<table><tr><th>${L('Niveau', 'Level')}</th><th>${L('Terme', 'Term')}</th><th>${L('Probabilité', 'Probability')}</th><th>${L('Repère', 'Guide')}</th></tr>${[1, 2, 3, 4, 5].map(n => `<tr><td>${n}</td><td>${esc(T(S.likelihood[n]))}</td><td>${esc(S.likelihood[n].p)}</td><td>${esc(T(S.likelihood[n], 'd_'))}</td></tr>`).join('')}</table>`;
  $('sc-impact').innerHTML = `<table><tr><th>${L('Niveau', 'Level')}</th><th>${L('Terme', 'Term')}</th><th>${L('Entreprise', 'Business')}</th><th>${L('Voyageur', 'Traveller')}</th></tr>${[1, 2, 3, 4, 5].map(n => `<tr><td>${n}</td><td>${esc(T(S.impact_business[n]))}</td><td>${esc(T(S.impact_business[n], 'd_'))}</td><td>${esc(T(S.impact_travel[n], 'd_'))}</td></tr>`).join('')}</table>`;
  $('sc-other').innerHTML = `<table><tr><th>${L('Horizon', 'Horizon')}</th><th>${L('Révision au plus tard', 'Review at the latest')}</th></tr>${Object.values(S.horizon).map(h => `<tr><td>${esc(T(h))}</td><td>${h.review_days} ${L('jours', 'days')}</td></tr>`).join('')}</table>
    <table><tr><th>${L('Dynamique', 'Momentum')}</th><th>${L('Confiance', 'Confidence')}</th></tr><tr><td>↗ ${esc(T(S.momentum['1']))} · → ${esc(T(S.momentum['0']))} · ↘ ${esc(T(S.momentum['-1']))}</td>
    <td>${Object.values(S.confidence).reverse().map(c => `<strong>${esc(T(c))}</strong>${L(' : ', ': ')}${esc(T(c, 'd_'))}`).join('<br>')}</td></tr></table>`;
  // niveaux et matrice
  const levelOf = v => S.levels.find(l => v >= l.min && v <= l.max);
  let mat = '';
  for (let l = 5; l >= 1; l--) { mat += `<div class="ax">${l}</div>`; for (let i = 1; i <= 5; i++) mat += `<div style="background:${levelOf(l * i).color}">${l * i}</div>`; }
  mat += '<div class="ax"></div>' + [1, 2, 3, 4, 5].map(i => `<div class="ax">${i}</div>`).join('');
  $('mat').innerHTML = mat;
  $('levels').innerHTML = `<table><tr><th>${L('Niveau', 'Level')}</th><th>Score</th></tr>${S.levels.map(l => `<tr><td><i class="sw" style="background:${l.color}"></i>${esc(T(l))}</td><td>${l.min} ${L('à', 'to')} ${l.max}</td></tr>`).join('')}</table>`;
  $('topn').textContent = M.rules.pressure_top_n || 5;
  const lp = M.live_params;
  $('live').textContent = L(`sur les ${lp.window_days} derniers jours, et compare ce nombre à la moyenne des ${lp.baseline_days} jours précédents (ramenée à ${lp.window_days} jours). Une hausse nette correspond à un rapport d'au moins ${String(lp.up_ratio).replace('.', ',')} avec ${lp.min_events} incidents ou plus ; une baisse nette, à un rapport de ${String(lp.down_ratio).replace('.', ',')} ou moins`,
    `over the last ${lp.window_days} days, and compares this number with the average of the previous ${lp.baseline_days} days (scaled to ${lp.window_days} days). A clear rise means a ratio of at least ${lp.up_ratio} with ${lp.min_events} incidents or more; a clear fall, a ratio of ${lp.down_ratio} or less`);
  const R = M.rules;
  $('rules').innerHTML = (EN ? [`At least ${R.min_sources_per_trend} sources per trend, from at least ${R.min_independent_publishers} different publishers.`,
    `At most ${Math.round(R.max_low_grade_share * 100)}% of low-grade sources (D, E, F) per trend.`,
    'Every signal is dated, sourced and written in French and English; no date in the future.',
    'Drivers, families, sectors, incident categories and linked trends must exist; likelihood, impacts, horizon, momentum and confidence must follow the scales.',
    'A trend sheet past its review date is flagged “review due”.'] : [`Au moins ${R.min_sources_per_trend} sources par tendance, venant d'au moins ${R.min_independent_publishers} éditeurs différents.`,
    `Au plus ${Math.round(R.max_low_grade_share * 100)} % de sources de faible cotation (D, E, F) par tendance.`,
    'Chaque signal est daté, sourcé et rédigé en français et en anglais ; aucune date dans le futur.',
    'Facteurs, familles, secteurs, catégories d\'incidents et tendances liées doivent exister ; vraisemblance, impacts, horizon, dynamique et confiance doivent respecter les échelles.',
    'Une fiche dont la date de revue est dépassée est signalée « révision due ».']).map(x => `<li>${esc(x)}</li>`).join('');
  $('rel').innerHTML = `<table><tr><th>${L('Lettre', 'Letter')}</th><th>${L('Signification', 'Meaning')}</th></tr>${Object.entries(S.source_reliability).map(([k, v]) => `<tr><td><span class="badge">${k}</span></td><td>${esc(T(v))}</td></tr>`).join('')}</table>`;
  // couverture
  const cov = {}; (M.coverage || []).forEach(c => { cov[c.id] = c; });
  $('roadmap').innerHTML = `<table><tr><th>${L('Région', 'Region')}</th><th>${L('Pays', 'Countries')}</th><th>${L('Alerte précoce et indicateurs', 'Early warning and indicators')}</th><th>${L('Tendances', 'Trends')}</th><th>${L('Fiches pays', 'Country sheets')}</th></tr>${M.roadmap.map(r => { const c = cov[r.id] || {};
    const ctry = (M.coverage || []).filter(x => x.type === 'country' && x.parent === r.id).map(x => L(`${x.fr} (${x.n} tendance(s), revue le ${fmt(x.reviewed)})`, `${T(x)} (${x.n} trend(s), reviewed ${fmt(x.reviewed)})`));
    return `<tr><td>${esc(T(r))}</td><td>${c.nc || '—'}</td><td>${L('Oui', 'Yes')}</td><td>${c.n ? L(`<strong>${c.n} tendance(s)</strong>, revue le ${esc(fmt(c.reviewed))}`, `<strong>${c.n} trend(s)</strong>, reviewed ${esc(fmt(c.reviewed))}`) : `<span class="muted">${L('À rédiger', 'To be written')}</span>`}</td><td>${esc(ctry.join(', ') || '—')}</td></tr>`; }).join('')}</table>`;
  // bibliographie
  const KIND = EN ? { report: 'Foresight reports and barometers', official: 'Official assessments and publications', data: 'Data and monitoring tools', press: 'Press', aggregator: 'Aggregators (to cross-check)', method: 'Method' }
    : { report: 'Rapports de prospective et baromètres', official: 'Évaluations et publications officielles', data: 'Données et outils de suivi', press: 'Presse', aggregator: 'Agrégateurs (à recouper)', method: 'Méthode' };
  $('biblio').innerHTML = Object.entries(KIND).map(([k, label]) => { const list = ids.filter(id => M.sources[id].kind === k); if (!list.length) return '';
    return `<h3>${esc(label)}</h3><ul class="src-list">${list.map(id => { const s = M.sources[id];
      return `<li id="src-${esc(id)}"><span class="badge" title="${L('Cotation de la source', 'Source grading')}">${esc(s.rel)}</span><strong>[${num[id]}]</strong> <a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.t)}</a>
        <div class="meta">${esc(s.pub)}${s.d ? ` · ${esc(fmt(s.d))}` : ''}${T(s, 'note_') ? ` · ${esc(T(s, 'note_'))}` : ''}</div></li>`; }).join('')}</ul>`; }).join('');
  if (location.hash) { const el = document.querySelector(location.hash); if (el) el.scrollIntoView(); }
})();
