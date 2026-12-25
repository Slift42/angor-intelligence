/* Angor Coordination – tableau de bord « KPI alertes » (v0.90), partagé depuis la v0.91 entre :
   - l'onglet « KPI alertes » de coordination.html (membres de l'organisation, données lues avec leur compte) ;
   - la page kpi.html (lien de lecture seule secret, sans connexion : fonction publique ops_kpi_public).
   Taux de conversion des pré-alertes du robot : émise → envoyée par e-mail → retour des plateaux (utile, déjà su,
   pas pertinent) → événement constaté par nos sources → impact confirmé sur les KPI ; par scénario, par plateau, par
   semaine ; export CSV. Ni nom ni adresse : des comptes. Les e-mails d'essai (v0.89) n'y entrent jamais.
   Entrée de render : { sigs, fb, names: {code: nom}, desks: [{id, code, name}], days, auto, shared, note,
   onDays(d) }. Chaque signal : { id, created_at, status, family, evidence: { pattern, impacts, outcome } }.
   v0.128 « Rapports & Analytics » : ctx.desk ('' = tous, 'general' = liste générale, ou id d'un plateau) et
   ctx.onDesk(v) : un menu en tête change toute la page (compteurs, entonnoir, graphiques, tableaux, journal). Vue d'un
   plateau : les pré-alertes reçues par sa liste ou qui annonçaient un impact sur lui, et seulement ses retours. Journal
   des pré-alertes : date, type de risque, pays, listes servies, retour (utile, déjà su, pas pertinent, sans réponse),
   impact déclaré, délai de réponse, commentaire (membres seulement : jamais sur le lien partagé), bilan. */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmtN = n => n == null ? '—' : Number(n).toLocaleString('fr-FR', { maximumFractionDigits: 1 });
  const median = xs => { const v = xs.filter(x => x != null && Number.isFinite(+x)).map(Number).sort((a, b) => a - b); if (!v.length) return null; const m = v.length >> 1; return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2; };
  // v0.164 : nombre et sens dans deux nœuds de texte, pour que la version anglaise traduise « avant » / « après »
  const leadTxt = h => h == null ? '—' : `${fmtN(Math.round(Math.abs(h)))} h <span>${h >= 0 ? 'avant' : 'après'}</span>`;
  const FB = { acted: 'utile, on a agi', known: 'déjà su', irrelevant: 'pas pertinent' };
  const FBI = { none: 'aucun', low: 'faible', medium: 'moyen', high: 'fort' };
  const charts = [];

  /** Compteurs d'une liste de pré-alertes : le même calcul sert au total, aux scénarios, aux plateaux et aux semaines. */
  function tally(sigs, fbs) {
    const sent = new Set(fbs.map(f => f.signal_id));
    const ans = fbs.filter(f => f.verdict);
    const out = s => (s.evidence && s.evidence.outcome) || {};
    const facts = sigs.map(s => (out(s).facts || {}).status).filter(x => x === 'confirme' || x === 'ailleurs' || x === 'non');
    const imp = sigs.map(s => out(s).verdict).filter(v => v && v !== 'sans_kpi');
    return { n: sigs.length, sent: sigs.filter(s => sent.has(s.id)).length, mails: fbs.length, answered: ans.length,
      acted: ans.filter(f => f.verdict === 'acted').length, known: ans.filter(f => f.verdict === 'known').length, irrelevant: ans.filter(f => f.verdict === 'irrelevant').length,
      qualified: sigs.filter(s => s.status === 'qualified').length, ignored: sigs.filter(s => s.status === 'ignored').length,
      decided: sigs.filter(s => s.status === 'qualified' || s.status === 'ignored').length,
      facts: facts.length, factsOk: facts.filter(x => x === 'confirme').length, imp: imp.length, impOk: imp.filter(v => v === 'confirme').length,
      lead: median(sigs.map(s => out(s).lead_h)) };
  }
  const pctTxt = (a, b) => (b ? `${Math.round(a / b * 100)} %` : '—');
  const VC = { acted: '#3C7A57', known: '#4E5D7A', irrelevant: '#A8322A', none: '#9C9586' };   // mêmes couleurs que les boutons de l'e-mail
  const hoursTxt = h => h == null ? '—' : h < 1 ? `${Math.max(1, Math.round(h * 60))} min` : `${fmtN(Math.round(h * 10) / 10)} h`;
  const delay = f => f.answered_at && f.sent_at ? (Date.parse(f.answered_at) - Date.parse(f.sent_at)) / 3600000 : null;
  /** Périmètre choisi dans le menu : signaux et retours de ce périmètre. */
  function scope(ctx) {
    const { sigs, fb, desks = [] } = ctx, k = ctx.desk || '';
    if (!k) return { sigs, fb, label: 'Tous les plateaux' };
    if (k === 'general') { const f = fb.filter(x => !x.desk_id), ids = new Set(f.map(x => x.signal_id)); return { sigs: sigs.filter(s => ids.has(s.id)), fb: f, label: 'Liste générale' }; }
    const d = desks.find(x => x.id === k) || { id: k, code: '?', name: '' };
    const f = fb.filter(x => x.desk_id === d.id), ids = new Set(f.map(x => x.signal_id));
    return { sigs: sigs.filter(s => ids.has(s.id) || ((s.evidence || {}).impacts || []).some(i => i.desk === d.code || i.desk_id === d.id)), fb: f,
      label: `${d.code} · ${d.name}`, desk: d };
  }
  function weekKey(d) { const x = new Date(d); x.setHours(0, 0, 0, 0); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x.toISOString().slice(0, 10); }

  function render(el, ctx) {
    charts.splice(0).forEach(c => c.destroy());
    const { names = {}, desks = [], days } = ctx, all = { sigs: ctx.sigs, fb: ctx.fb }, sc = scope(ctx), sigs = sc.sigs, fb = sc.fb;
    const listName = id => { if (!id) return 'Liste générale'; const d = desks.find(x => x.id === id); return d ? d.code : 'plateau'; };
    const T = tally(sigs, fb), fbOf = list => { const ids = new Set(list.map(s => s.id)); return fb.filter(f => ids.has(f.signal_id)); };
    const step = (label, n, of, hint) => { const r = of == null ? 1 : (of ? n / of : null);
      return `<div class="fn-row"><div class="fn-l"><strong>${esc(label)}</strong><span class="meta">${esc(hint)}</span></div><div class="fn-bar"><i style="width:${r == null ? 0 : Math.max(2, Math.round(r * 100))}%"></i></div>
        <div class="fn-n"><strong>${fmtN(n)}</strong><span class="meta">${of == null ? '' : pctTxt(n, of)}</span></div></div>`; };
    const EVK = ctx.kind === 'events';   // v0.135 : alertes événements (pas de bilan « constaté / impact KPI »)
    const funnel = `<div class="fn">${EVK ? step('Alertes événements émises', T.n, null, 'événements Angor d\'un risque suivi, dans les zones d\'un plateau') : step('Pré-alertes émises par le robot', T.n, null, 'scénarios passés en pré-alerte')}
      ${step('Envoyées par e-mail', T.sent, T.n, 'au moins une liste de diffusion servie')}
      ${step('Retours des plateaux', T.answered, T.mails, `réponses sur ${fmtN(T.mails)} e-mail(s) envoyé(s)`)}
      ${step('« Utile, on a agi »', T.acted, T.answered, `et ${fmtN(T.known)} « déjà su », ${fmtN(T.irrelevant)} « pas pertinent »`)}
      ${EVK ? '' : step('Événement constaté', T.factsOk, T.facts, 'par nos sources, après coup (hors vigilances)')}
      ${EVK ? '' : step('Impact confirmé sur les KPI', T.impOk, T.imp, 'pic d’appels ou creux de capacité mesuré')}</div>`;
    const stat = (n, l, x) => `<div class="stat"><div class="n">${n}</div><div class="meta"><span>${esc(l)}</span>${x ? `<span translate="no">${esc(x)}</span>` : ''}</div></div>`;
    const cells = t => `<td>${t.n}</td><td>${pctTxt(t.qualified, t.decided)} <span class="meta">(${t.decided})</span></td><td>${pctTxt(t.answered, t.mails)}</td>
        <td>${pctTxt(t.acted, t.answered)}</td><td>${pctTxt(t.known, t.answered)}</td><td>${pctTxt(t.irrelevant, t.answered)}</td>
        <td>${pctTxt(t.factsOk, t.facts)} <span class="meta">(${t.facts})</span></td><td>${pctTxt(t.impOk, t.imp)} <span class="meta">(${t.imp})</span></td>`;
    const head = '<thead><tr><th></th><th>Pré-alertes</th><th>Qualifiées par l’équipe</th><th>Taux de réponse</th><th>Utile, on a agi</th><th>Déjà su</th><th>Pas pertinent</th><th>Événement constaté</th><th>Impact confirmé</th></tr></thead>';
    const byPat = {}; sigs.forEach(s => (byPat[s.evidence.pattern] = byPat[s.evidence.pattern] || []).push(s));
    // par plateau : les pré-alertes qui annonçaient un impact sur ce plateau, et seulement les retours de sa liste
    const deskRows = desks.map(d => { const list = sigs.filter(s => (s.evidence.impacts || []).some(i => i.desk === d.code || i.desk_id === d.id));
      if (!list.length) return '';
      const ids = new Set(list.map(s => s.id));
      return `<tr><td>${esc(d.code)} · ${esc(d.name)}</td>${cells(tally(list, fb.filter(f => ids.has(f.signal_id) && f.desk_id === d.id)))}</tr>`; }).join('');
    // retours par liste (graphique) : liste générale puis plateaux, sur le périmètre choisi
    const lists = [...new Set(fb.map(f => f.desk_id || ''))].sort((a, b) => (a ? 1 : 0) - (b ? 1 : 0) || listName(a).localeCompare(listName(b)))
      .map(id => { const f = fb.filter(x => (x.desk_id || '') === id); return { name: listName(id), acted: f.filter(x => x.verdict === 'acted').length, known: f.filter(x => x.verdict === 'known').length,
        irrelevant: f.filter(x => x.verdict === 'irrelevant').length, none: f.filter(x => !x.verdict).length }; });
    const JMAX = 100, VL = { acted: 'utile, on a agi', known: 'déjà su', irrelevant: 'pas pertinent' };
    const OUT = { confirme: 'impact confirmé', faible: 'hausse faible', non: 'pas d’impact mesuré', sans_kpi: 'KPI absents' };
    const journal = sigs.slice().sort((a, b) => String(b.created_at).localeCompare(String(a.created_at))).slice(0, JMAX).map(s => {
      const ev = s.evidence || {}, o = ev.outcome || {}, f = fb.filter(x => x.signal_id === s.id);
      const ret = f.length ? f.map(x => `<span class="vchip${x.verdict ? '' : ' none'}" style="--c:${VC[x.verdict || 'none']}">${ctx.desk ? '' : `<span>${esc(listName(x.desk_id))}</span> : `}<span>${esc(x.verdict ? VL[x.verdict] : (x.relevance ? 'noté' : 'sans réponse'))}</span>${x.relevance ? ` · <b>${esc(x.relevance)}/10</b>` : ''}</span>`).join(' ') : '<span class="hint">non envoyée à cette liste</span>';
      const imp = f.filter(x => x.impact).map(x => (ctx.desk ? '' : `<span>${esc(listName(x.desk_id))}</span> : `) + `<span>${esc(FBI[x.impact])}</span>`).join(', ');
      const dl = f.map(delay).filter(x => x != null && x >= 0);
      const com = ctx.shared ? [] : f.filter(x => x.comment).map(x => `<div class="hint" translate="no">« ${esc(x.comment)} »</div>`);
      const fs = (o.facts || {}).status;
      const bil = o.verdict ? `<span>${esc(OUT[o.verdict] || o.verdict)}</span>${fs === 'confirme' || fs === 'non' || fs === 'ailleurs' ? ` · <span>${fs === 'confirme' ? 'événement constaté' : fs === 'ailleurs' ? 'constaté ailleurs dans le pays' : 'aucun événement constaté'}</span>` : ''}` : '<span class="hint">en attente</span>';
      return `<tr><td class="nowrap">${esc(new Date(s.created_at).toLocaleString('fr-FR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }))}</td>
        <td>${esc(names[ev.pattern] || ev.pattern || '')}</td><td>${esc((ev.countries || []).join(' ') || '—')}</td><td>${f.length ? [...new Set(f.map(x => listName(x.desk_id)))].map(n => `<span>${esc(n)}</span>`).join(', ') : '—'}</td>
        <td>${ret}${com.join('')}</td><td>${imp || '—'}</td>${ctx.shared ? '' : `<td class="nowrap">${dl.length ? hoursTxt(Math.min(...dl)) : '—'}</td>`}<td>${bil}</td></tr>`; }).join('');
    const weeks = {}; sigs.forEach(s => (weeks[weekKey(s.created_at)] = weeks[weekKey(s.created_at)] || []).push(s));
    const wk = Object.keys(weeks).sort(), wt = wk.map(k => tally(weeks[k], fbOf(weeks[k])));
    const opts = [['', 'Tous les plateaux'], ['general', 'Liste générale'], ...desks.map(d => [d.id, `${d.code} · ${d.name}`])];
    const delays = fb.map(delay).filter(x => x != null && x >= 0);
    const T2 = { noans: T.mails - T.answered, delay: median(delays) };
    el.innerHTML = `<div class="card"><div class="orgbar"><div><h2 style="margin:0">Rapports & Analytics</h2><span class="hint"><span>${esc(sc.label)}</span> · ${days} <span>derniers jours</span></span></div>
        <div class="row" style="margin:0">${ctx.onKind ? `<label class="kp-pick"><span class="hint">Type d'alerte</span><select class="i" id="kp-kind" aria-label="Type d'alerte affiché"><option value="prealert" ${EVK ? '' : 'selected'}>Pré-alertes de pics d'appels</option><option value="events" ${EVK ? 'selected' : ''}>Alertes événements Angor</option></select></label>` : ''}<label class="kp-pick"><span class="hint">Plateau</span><select class="i" id="kp-desk" aria-label="Plateau affiché">${opts.map(([v, l]) => `<option value="${esc(v)}" ${v === (ctx.desk || '') ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select></label>
        <div class="seg" id="kp-days">${[30, 90, 365].map(d => `<button data-d="${d}" aria-pressed="${days === d}">${d} j</button>`).join('')}</div>
        <button class="btn small" id="kp-csv">Exporter (CSV)</button></div></div>
        <p class="hint">${ctx.note ? esc(ctx.note) + ' ' : ''}Chaque pré-alerte du robot, de l'émission à l'impact mesuré, en direct depuis la base : ce tableau se met à jour tout seul. Les e-mails d'essai n'y entrent pas.</p>
        <div class="stats">${stat(fmtN(T.n), EVK ? 'alertes événements' : 'pré-alertes')}${stat(pctTxt(T.answered, T.mails), 'taux de réponse des plateaux')}${stat(pctTxt(T.acted, T.answered), '« utile, on a agi »')}${(() => { const rs = fb.map(x => +x.relevance).filter(n => n >= 1 && n <= 10); return rs.length ? stat((rs.reduce((x, y) => x + y, 0) / rs.length).toFixed(1).replace('.', ',') + ' / 10', 'pertinence moyenne', ' (' + rs.length + ' notes)') : ''; })()}${EVK ? stat(pctTxt(T.irrelevant, T.answered), '« pas pertinent »') : stat(pctTxt(T.impOk, T.imp), 'impact confirmé (KPI)')}</div>
        <div class="stats" style="margin-top:8px">${stat(pctTxt(T.qualified, T.decided), 'qualifiées en dossier (sur les signaux traités)')}${stat(pctTxt(T.ignored, T.decided), 'écartées par l’équipe')}${EVK ? '' : stat(pctTxt(T.factsOk, T.facts), 'événement constaté') + stat(leadTxt(T.lead), 'avance médiane')}</div>
        <div class="stats" style="margin-top:8px">${stat(fmtN(T.mails), 'e-mails envoyés')}${stat(fmtN(T2.noans), 'e-mails sans réponse')}${stat(pctTxt(T.known, T.answered), '« déjà su »')}${stat(hoursTxt(T2.delay), 'délai médian de réponse')}</div></div>
      ${T.n ? `<div class="card"><h2>Entonnoir de conversion</h2><p class="hint">Chaque barre rapporte l'étape à celle qui la précède (retours : sur les e-mails envoyés ; utiles : sur les retours ; constaté et confirmé : sur les pré-alertes dont le bilan est écrit).</p>${funnel}</div>
      <div class="card"><h2>Semaine par semaine</h2><div class="kp-charts"><div><h3>Pré-alertes émises</h3><div class="kp-c"><canvas id="kp-ch-n" aria-label="Pré-alertes émises par semaine"></canvas></div></div>
        <div><h3>Taux, en %</h3><div class="kp-c"><canvas id="kp-ch-r" aria-label="Taux de réponse, d'utilité et d'événement constaté par semaine"></canvas></div></div></div></div>
      <div class="card"><h2>${EVK ? 'Par risque' : 'Par scénario'}</h2><div class="scroll"><table class="t">${head}<tbody>${Object.entries(byPat).sort((a, b) => b[1].length - a[1].length).map(([k, xs]) => `<tr><td>${esc(names[k] || k)}</td>${cells(tally(xs, fbOf(xs)))}</tr>`).join('')}</tbody></table></div></div>
      ${deskRows && !ctx.desk ? `<div class="card"><h2>Par plateau</h2><p class="hint">Pré-alertes qui annonçaient un impact sur le plateau, et retours de sa propre liste de diffusion.</p><div class="scroll"><table class="t">${head}<tbody>${deskRows}</tbody></table></div></div>` : ''}
      ${lists.length ? `<div class="card"><h2>${ctx.desk ? 'Retours de cette liste' : 'Retours par liste de diffusion'}</h2><p class="hint">Chaque e-mail envoyé, selon la réponse de la liste : utile, on a agi · déjà su · pas pertinent · sans réponse.</p>
        <div class="kp-c" style="height:${Math.max(110, 46 * lists.length + 50)}px"><canvas id="kp-ch-l" aria-label="Retours par liste de diffusion"></canvas></div></div>` : ''}
      <div class="card"><h2>Journal des pré-alertes</h2><p class="hint"><span>${ctx.desk ? 'Pré-alertes reçues par cette liste ou qui annonçaient un impact sur ce plateau, de la plus récente à la plus ancienne.' : 'Toutes les pré-alertes, de la plus récente à la plus ancienne.'}</span>${ctx.shared ? '' : ' <span>Les commentaires sont ceux laissés par les plateaux sur la page de retour.</span>'}</p>
        <div class="scroll"><table class="t kp-j"><thead><tr><th>Date</th><th>Type de risque</th><th>Pays</th><th>Envoyée à</th><th>Retour</th><th>Impact déclaré</th>${ctx.shared ? '' : '<th>Délai</th>'}<th>Bilan</th></tr></thead><tbody>${journal}</tbody></table></div>
        ${sigs.length > JMAX ? `<p class="hint">… ${sigs.length - JMAX} pré-alerte(s) plus ancienne(s) : export CSV pour tout voir.</p>` : ''}</div>`
      : EVK ? `<div class="card"><p class="empty">Aucune alerte événement sur ${days} jours. Activez « Alertes événements » dans la fenêtre d'un plateau (Réglages → Plateaux & destinataires).</p></div>`
      : `<div class="card"><p class="empty">Aucune pré-alerte ${ctx.desk ? 'pour ce périmètre ' : 'du robot '}sur ${days} jours.${ctx.auto === false ? ' Activez l\'anticipation automatique (Réglages, onglet Organisation & e-mails).' : ''}</p></div>`}`;
    el.querySelector('#kp-days').onclick = ev => { const b = ev.target.closest('[data-d]'); if (b && ctx.onDays) ctx.onDays(+b.dataset.d); };
    el.querySelector('#kp-csv').onclick = () => csv(Object.assign({}, ctx, { sigs, fb }));
    if (el.querySelector('#kp-kind')) el.querySelector('#kp-kind').onchange = ev => ctx.onKind(ev.target.value);
    el.querySelector('#kp-desk').onchange = ev => { if (ctx.onDesk) ctx.onDesk(ev.target.value); else render(el, Object.assign({}, ctx, all, { desk: ev.target.value })); };
    const draw = () => {   // v0.175 : graphiques dessinés une fois la bibliothèque chargée, si la page est toujours affichée
      if (!window.Chart || !el.querySelector('#kp-ch-n')) return;
      const css = getComputedStyle(document.documentElement), col = v => css.getPropertyValue(v).trim();
      const labels = wk.map(k => new Date(k).toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit' }));
      const base = { responsive: true, maintainAspectRatio: false, animation: false, interaction: { mode: 'index', intersect: false },
        scales: { x: { grid: { display: false }, ticks: { color: col('--muted') } }, y: { beginAtZero: true, grid: { color: col('--line') }, ticks: { color: col('--muted'), precision: 0 } } } };
      charts.push(new window.Chart(el.querySelector('#kp-ch-n'), { type: 'bar', data: { labels, datasets: [{ label: 'Pré-alertes', data: wt.map(t => t.n), backgroundColor: col('--accent') || '#2F5D62', borderRadius: 4, maxBarThickness: 28 }] },
        options: { ...base, plugins: { legend: { display: false } } } }));
      const pct = (a, b) => (b ? Math.round(a / b * 100) : null);
      const line = (label, data, c) => ({ label, data, borderColor: c, backgroundColor: c, borderWidth: 2, pointRadius: 3, spanGaps: true });
      charts.push(new window.Chart(el.querySelector('#kp-ch-r'), { type: 'line', data: { labels, datasets: [
        line('Taux de réponse', wt.map(t => pct(t.answered, t.mails)), '#2F5D62'),
        line('« Utile, on a agi »', wt.map(t => pct(t.acted, t.answered)), '#3C7A57'),
        line('Événement constaté', wt.map(t => pct(t.factsOk, t.facts)), '#B8862F')] },
        options: { ...base, scales: { ...base.scales, y: { ...base.scales.y, max: 100 } }, plugins: { legend: { position: 'bottom', labels: { color: col('--ink'), boxWidth: 12 } } } } }));
      const cl = el.querySelector('#kp-ch-l');
      if (cl) {
        const surf = col('--surface') || '#fff';
        const bar = (label, k) => ({ label, data: lists.map(x => x[k]), backgroundColor: VC[k], borderColor: surf, borderWidth: { right: 2 }, borderSkipped: false, maxBarThickness: 26 });
        charts.push(new window.Chart(cl, { type: 'bar', data: { labels: lists.map(x => x.name), datasets: [bar('Utile, on a agi', 'acted'), bar('Déjà su', 'known'), bar('Pas pertinent', 'irrelevant'), bar('Sans réponse', 'none')] },
          options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, animation: false, interaction: { mode: 'index', intersect: false },
            scales: { x: { stacked: true, beginAtZero: true, grid: { color: col('--line') }, ticks: { color: col('--muted'), precision: 0 } }, y: { stacked: true, grid: { display: false }, ticks: { color: col('--ink') } } },
            plugins: { legend: { position: 'bottom', labels: { color: col('--ink'), boxWidth: 12 } } } } }));
      }
    };
    if (T.n) { if (window.Chart) draw(); else window.AngorLib('vendor/chartjs/chart.umd.min.js').then(draw, () => {}); }
  }

  /** Export CSV (une ligne par pré-alerte) : à ouvrir dans un tableur ou à déposer dans un dossier partagé. */
  function csv(ctx) {
    const { sigs, fb, names = {}, desks = [] } = ctx;
    const deskCode = id => (desks.find(d => d.id === id) || {}).code || 'Liste générale';
    const q2 = String.fromCharCode(34);
    const cell = v => { const x = v == null ? '' : String(v); return [q2, ';', '\n'].some(c => x.includes(c)) ? q2 + x.split(q2).join(q2 + q2) + q2 : x; };
    const rows = [['date', 'scenario', 'famille', 'statut', 'listes_envoyees', 'reponses', 'utile_on_a_agi', 'deja_su', 'pas_pertinent', 'retours_par_liste', 'evenement_constate', 'impact_kpi', 'avance_h']];
    sigs.forEach(s => { const fbs = fb.filter(f => f.signal_id === s.id), o = s.evidence.outcome || {};
      rows.push([String(s.created_at).slice(0, 16).replace('T', ' '), names[s.evidence.pattern] || s.evidence.pattern, s.family, s.status, fbs.length, fbs.filter(f => f.verdict).length,
        fbs.filter(f => f.verdict === 'acted').length, fbs.filter(f => f.verdict === 'known').length, fbs.filter(f => f.verdict === 'irrelevant').length,
        fbs.filter(f => f.verdict).map(f => `${deskCode(f.desk_id)}: ${FB[f.verdict]}${f.impact ? ' (' + FBI[f.impact] + ')' : ''}`).join(' | '),
        (o.facts || {}).status || '', o.verdict || '', o.lead_h == null ? '' : Math.round(o.lead_h)]); });
    const blob = new Blob(['\uFEFF' + rows.map(r => r.map(cell).join(';')).join('\r\n')], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    a.download = `kpi-alertes-${new Date().toISOString().slice(0, 10)}.csv`; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }

  window.AngorKpi = { tally, render, csv, scope };
})();
