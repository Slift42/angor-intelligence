/* Angor Coordination – tableau de bord « KPI alertes » (v0.90), partagé depuis la v0.91 entre :
   - l'onglet « KPI alertes » de coordination.html (membres de l'organisation, données lues avec leur compte) ;
   - la page kpi.html (lien de lecture seule secret, sans connexion : fonction publique ops_kpi_public).
   Taux de conversion des pré-alertes du robot : émise → envoyée par e-mail → retour des plateaux (utile, déjà su,
   pas pertinent) → événement constaté par nos sources → impact confirmé sur les KPI ; par faisceau, par plateau, par
   semaine ; export CSV. Ni nom ni adresse : des comptes. Les e-mails d'essai (v0.89) n'y entrent jamais.
   Entrée de render : { sigs, fb, names: {code: nom}, desks: [{id, code, name}], days, auto, shared, note,
   onDays(d) }. Chaque signal : { id, created_at, status, family, evidence: { pattern, impacts, outcome } }. */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmtN = n => n == null ? '—' : Number(n).toLocaleString('fr-FR', { maximumFractionDigits: 1 });
  const median = xs => { const v = xs.filter(x => x != null && Number.isFinite(+x)).map(Number).sort((a, b) => a - b); if (!v.length) return null; const m = v.length >> 1; return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2; };
  const leadTxt = h => h == null ? '—' : h >= 0 ? `${fmtN(Math.round(h))} h avant` : `${fmtN(Math.round(-h))} h après`;
  const FB = { acted: 'utile, on a agi', known: 'déjà su', irrelevant: 'pas pertinent' };
  const FBI = { none: 'aucun', low: 'faible', medium: 'moyen', high: 'fort' };
  const charts = [];

  /** Compteurs d'une liste de pré-alertes : le même calcul sert au total, aux faisceaux, aux plateaux et aux semaines. */
  function tally(sigs, fbs) {
    const sent = new Set(fbs.map(f => f.signal_id));
    const ans = fbs.filter(f => f.verdict);
    const out = s => (s.evidence && s.evidence.outcome) || {};
    const facts = sigs.map(s => (out(s).facts || {}).status).filter(x => x === 'confirme' || x === 'non');
    const imp = sigs.map(s => out(s).verdict).filter(v => v && v !== 'sans_kpi');
    return { n: sigs.length, sent: sigs.filter(s => sent.has(s.id)).length, mails: fbs.length, answered: ans.length,
      acted: ans.filter(f => f.verdict === 'acted').length, known: ans.filter(f => f.verdict === 'known').length, irrelevant: ans.filter(f => f.verdict === 'irrelevant').length,
      qualified: sigs.filter(s => s.status === 'qualified').length, ignored: sigs.filter(s => s.status === 'ignored').length,
      decided: sigs.filter(s => s.status === 'qualified' || s.status === 'ignored').length,
      facts: facts.length, factsOk: facts.filter(x => x === 'confirme').length, imp: imp.length, impOk: imp.filter(v => v === 'confirme').length,
      lead: median(sigs.map(s => out(s).lead_h)) };
  }
  const pctTxt = (a, b) => (b ? `${Math.round(a / b * 100)} %` : '—');
  function weekKey(d) { const x = new Date(d); x.setHours(0, 0, 0, 0); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x.toISOString().slice(0, 10); }

  function render(el, ctx) {
    charts.splice(0).forEach(c => c.destroy());
    const { sigs, fb, names = {}, desks = [], days } = ctx;
    const T = tally(sigs, fb), fbOf = list => { const ids = new Set(list.map(s => s.id)); return fb.filter(f => ids.has(f.signal_id)); };
    const step = (label, n, of, hint) => { const r = of == null ? 1 : (of ? n / of : null);
      return `<div class="fn-row"><div class="fn-l"><strong>${esc(label)}</strong><span class="meta">${esc(hint)}</span></div><div class="fn-bar"><i style="width:${r == null ? 0 : Math.max(2, Math.round(r * 100))}%"></i></div>
        <div class="fn-n"><strong>${fmtN(n)}</strong><span class="meta">${of == null ? '' : pctTxt(n, of)}</span></div></div>`; };
    const funnel = `<div class="fn">${step('Pré-alertes émises par le robot', T.n, null, 'faisceaux passés en pré-alerte')}
      ${step('Envoyées par e-mail', T.sent, T.n, 'au moins une liste de diffusion servie')}
      ${step('Retours des plateaux', T.answered, T.mails, `réponses sur ${fmtN(T.mails)} e-mail(s) envoyé(s)`)}
      ${step('« Utile, on a agi »', T.acted, T.answered, `et ${fmtN(T.known)} « déjà su », ${fmtN(T.irrelevant)} « pas pertinent »`)}
      ${step('Événement constaté', T.factsOk, T.facts, 'par nos sources, après coup (hors vigilances)')}
      ${step('Impact confirmé sur les KPI', T.impOk, T.imp, 'pic d’appels ou creux de capacité mesuré')}</div>`;
    const stat = (n, l) => `<div class="stat"><div class="n">${n}</div><div class="meta">${esc(l)}</div></div>`;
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
    const weeks = {}; sigs.forEach(s => (weeks[weekKey(s.created_at)] = weeks[weekKey(s.created_at)] || []).push(s));
    const wk = Object.keys(weeks).sort(), wt = wk.map(k => tally(weeks[k], fbOf(weeks[k])));
    el.innerHTML = `<div class="card"><div class="orgbar"><h2 style="margin:0">KPI alertes</h2>
        <div class="row" style="margin:0"><div class="seg" id="kp-days">${[30, 90, 365].map(d => `<button data-d="${d}" aria-pressed="${days === d}">${d} j</button>`).join('')}</div>
        <button class="btn small" id="kp-csv">Exporter (CSV)</button></div></div>
        <p class="hint">${ctx.note ? esc(ctx.note) + ' ' : ''}Chaque pré-alerte du robot, de l'émission à l'impact mesuré, en direct depuis la base : ce tableau se met à jour tout seul. Les e-mails d'essai n'y entrent pas.</p>
        <div class="stats">${stat(fmtN(T.n), 'pré-alertes')}${stat(pctTxt(T.answered, T.mails), 'taux de réponse des plateaux')}${stat(pctTxt(T.acted, T.answered), '« utile, on a agi »')}${stat(pctTxt(T.impOk, T.imp), 'impact confirmé (KPI)')}</div>
        <div class="stats" style="margin-top:8px">${stat(pctTxt(T.qualified, T.decided), 'qualifiées en dossier (sur les signaux traités)')}${stat(pctTxt(T.ignored, T.decided), 'écartées par l’équipe')}${stat(pctTxt(T.factsOk, T.facts), 'événement constaté')}${stat(leadTxt(T.lead), 'avance médiane')}</div></div>
      ${T.n ? `<div class="card"><h2>Entonnoir de conversion</h2><p class="hint">Chaque barre rapporte l'étape à celle qui la précède (retours : sur les e-mails envoyés ; utiles : sur les retours ; constaté et confirmé : sur les pré-alertes dont le bilan est écrit).</p>${funnel}</div>
      <div class="card"><h2>Semaine par semaine</h2><div class="kp-charts"><div><h3>Pré-alertes émises</h3><div class="kp-c"><canvas id="kp-ch-n" aria-label="Pré-alertes émises par semaine"></canvas></div></div>
        <div><h3>Taux, en %</h3><div class="kp-c"><canvas id="kp-ch-r" aria-label="Taux de réponse, d'utilité et d'événement constaté par semaine"></canvas></div></div></div></div>
      <div class="card"><h2>Par faisceau</h2><div class="scroll"><table class="t">${head}<tbody>${Object.entries(byPat).sort((a, b) => b[1].length - a[1].length).map(([k, xs]) => `<tr><td>${esc(names[k] || k)}</td>${cells(tally(xs, fbOf(xs)))}</tr>`).join('')}</tbody></table></div></div>
      ${deskRows ? `<div class="card"><h2>Par plateau</h2><p class="hint">Pré-alertes qui annonçaient un impact sur le plateau, et retours de sa propre liste de diffusion.</p><div class="scroll"><table class="t">${head}<tbody>${deskRows}</tbody></table></div></div>` : ''}`
      : `<div class="card"><p class="empty">Aucune pré-alerte du robot sur ${days} jours.${ctx.auto === false ? ' Activez l\'anticipation automatique (back-office, onglet Organisation).' : ''}</p></div>`}`;
    el.querySelector('#kp-days').onclick = ev => { const b = ev.target.closest('[data-d]'); if (b && ctx.onDays) ctx.onDays(+b.dataset.d); };
    el.querySelector('#kp-csv').onclick = () => csv(ctx);
    if (T.n && window.Chart) {
      const css = getComputedStyle(document.documentElement), col = v => css.getPropertyValue(v).trim();
      const labels = wk.map(k => new Date(k).toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit' }));
      const base = { responsive: true, maintainAspectRatio: false, animation: false, interaction: { mode: 'index', intersect: false },
        scales: { x: { grid: { display: false }, ticks: { color: col('--muted') } }, y: { beginAtZero: true, grid: { color: col('--line') }, ticks: { color: col('--muted'), precision: 0 } } } };
      charts.push(new window.Chart(el.querySelector('#kp-ch-n'), { type: 'bar', data: { labels, datasets: [{ label: 'Pré-alertes', data: wt.map(t => t.n), backgroundColor: col('--accent') || '#1F5FD1', borderRadius: 4, maxBarThickness: 28 }] },
        options: { ...base, plugins: { legend: { display: false } } } }));
      const pct = (a, b) => (b ? Math.round(a / b * 100) : null);
      const line = (label, data, c) => ({ label, data, borderColor: c, backgroundColor: c, borderWidth: 2, pointRadius: 3, spanGaps: true });
      charts.push(new window.Chart(el.querySelector('#kp-ch-r'), { type: 'line', data: { labels, datasets: [
        line('Taux de réponse', wt.map(t => pct(t.answered, t.mails)), '#1F5FD1'),
        line('« Utile, on a agi »', wt.map(t => pct(t.acted, t.answered)), '#2F7D4F'),
        line('Événement constaté', wt.map(t => pct(t.factsOk, t.facts)), '#B7791F')] },
        options: { ...base, scales: { ...base.scales, y: { ...base.scales.y, max: 100 } }, plugins: { legend: { position: 'bottom', labels: { color: col('--ink'), boxWidth: 12 } } } } }));
    }
  }

  /** Export CSV (une ligne par pré-alerte) : à ouvrir dans un tableur ou à déposer dans un dossier partagé. */
  function csv(ctx) {
    const { sigs, fb, names = {}, desks = [] } = ctx;
    const deskCode = id => (desks.find(d => d.id === id) || {}).code || 'Liste générale';
    const q2 = String.fromCharCode(34);
    const cell = v => { const x = v == null ? '' : String(v); return [q2, ';', '\n'].some(c => x.includes(c)) ? q2 + x.split(q2).join(q2 + q2) + q2 : x; };
    const rows = [['date', 'faisceau', 'famille', 'statut', 'listes_envoyees', 'reponses', 'utile_on_a_agi', 'deja_su', 'pas_pertinent', 'retours_par_liste', 'evenement_constate', 'impact_kpi', 'avance_h']];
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

  window.AngorKpi = { tally, render, csv };
})();
