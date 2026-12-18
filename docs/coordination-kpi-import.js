/* Angor Coordination – import des KPI des plateaux (CSV), v0.125. Déplacé de l'onglet KPI du back-office vers l'onglet
   « KPI alertes » de la Coordination, à côté des indicateurs qu'il alimente. Réservé aux administrateurs des opérations
   (règle ops_kpi_write de supabase/coordination.sql : rang 5). Une ligne par plateau et par demi-heure, chiffres agrégés
   uniquement. parseWhen sert aussi au back-office (épisodes historiques). */
(function () {
  'use strict';
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = d => d ? new Date(d).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' }) : '—';
  const KPI_COLS = ['plateau', 'debut', 'recus', 'traites', 'capacite', 'taux_reponse', 'attente_moy_s', 'taux_abandon', 'file'];
  const MAP = { incoming: 'recus', handled: 'traites', capacity: 'capacite', answer_rate: 'taux_reponse', avg_wait_s: 'attente_moy_s', abandon_rate: 'taux_abandon', backlog: 'file' };

  function parseNum(x) { if (x == null || String(x).trim() === '') return null; const n = Number(String(x).replace('%', '').replace(/\s/g, '').replace(',', '.')); return Number.isFinite(n) ? n : NaN; }
  function parseWhen(x) {
    const s = String(x || '').trim();
    let m = s.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})[ T](\d{1,2})[:h](\d{2})$/);
    if (m) return new Date(+m[3], +m[2] - 1, +m[1], +m[4], +m[5]);
    m = s.match(/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::\d{2})?$/);
    if (m) return new Date(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]);   // heure locale du navigateur
    const d = new Date(s); return isNaN(d) ? null : d;                 // ISO avec fuseau (Z, +01:00)
  }
  function parseCsv(text, orgId, desks) {
    const lines = text.replace(/^\uFEFF/, '').split(/\r?\n/).filter(l => l.trim());
    if (!lines.length) return { rows: [], errors: ['Fichier vide.'] };
    const sep = (lines[0].match(/;/g) || []).length >= (lines[0].match(/,/g) || []).length ? ';' : ',';
    const head = lines[0].split(sep).map(h => h.trim().toLowerCase());
    const missing = ['plateau', 'debut'].filter(c => !head.includes(c));
    if (missing.length) return { rows: [], errors: [`Colonnes obligatoires absentes : ${missing.join(', ')}. En-tête attendu : ${KPI_COLS.join(sep)}`] };
    const byCode = Object.fromEntries(desks.map(d => [d.code.toUpperCase(), d]));
    const rows = lines.slice(1).map((l, i) => {
      const c = Object.fromEntries(l.split(sep).map((v, j) => [head[j], v.trim()]));
      const desk = byCode[(c.plateau || '').toUpperCase()], at = parseWhen(c.debut), err = [];
      if (!desk) err.push(`plateau « ${c.plateau || ''} » inconnu`);
      if (!at) err.push('date illisible'); else if (at.getMinutes() % 30) err.push('la tranche doit commencer à h00 ou h30');
      const rec = Object.fromEntries(Object.entries(MAP).map(([k, col]) => [k, parseNum(c[col])]));
      Object.entries(rec).forEach(([k, v]) => { if (Number.isNaN(v)) { err.push(`${MAP[k]} : « ${c[MAP[k]]} » n'est pas un nombre`); rec[k] = null; } });
      ['incoming', 'handled', 'capacity', 'avg_wait_s', 'backlog'].forEach(k => { if (rec[k] != null && !Number.isNaN(rec[k])) rec[k] = Math.round(rec[k]); });
      return { line: i + 2, desk, at, err, rec: desk && at ? Object.assign({ org_id: orgId, desk_id: desk.id, at: at.toISOString(), source: 'import CSV' }, rec) : null };
    });
    return { rows, errors: [] };
  }

  /** ctx : { A (AngorAccount), org, desks, onDone(n) } ; charge lui-même les dernières tranches reçues (48 h). */
  async function render(el, ctx) {
    const { A, org, desks } = ctx, q = encodeURIComponent;
    let kpi = [];
    try {
      const since = new Date(Date.now() - 2 * 86400000).toISOString();
      kpi = await A.rest(`ops_kpi_points?select=desk_id,at,incoming,handled,answer_rate,source&org_id=eq.${q(org.id)}&at=gte.${q(since)}&order=at.desc&limit=2000`);
    } catch (e) { kpi = []; }
    const sep = ';', code0 = (desks[0] || { code: 'HAB' }).code;
    const sample = [KPI_COLS.join(sep), `${code0};01/12/2026 08:00;52;47;50;90,4;95;4,1;6`, `${code0};01/12/2026 08:30;61;49;50;80,3;140;7,9;14`].join('\n');
    let P = null, draft = '';
    const draw = () => {
      const last = desks.map(d => { const pts = kpi.filter(p => p.desk_id === d.id); return { d, n: pts.length, p: pts[0] }; });
      el.innerHTML = `<div class="card"><h2>Indicateurs des plateaux : derniers reçus (48 h)</h2>
        ${desks.length ? `<div class="scroll"><table class="t"><thead><tr><th>Plateau</th><th>Tranches</th><th>Dernière tranche</th><th>Reçus</th><th>Traités</th><th>Réponse</th><th>Source</th></tr></thead><tbody>
        ${last.map(({ d, n, p }) => `<tr><td><strong>${esc(d.code)}</strong> ${esc(d.name)}</td><td>${n}</td><td>${p ? fmt(p.at) : '—'}</td><td>${p ? esc(p.incoming ?? '—') : '—'}</td><td>${p ? esc(p.handled ?? '—') : '—'}</td><td>${p && p.answer_rate != null ? esc(p.answer_rate) + ' %' : '—'}</td><td class="hint">${p ? esc(p.source || '') : ''}</td></tr>`).join('')}</tbody></table></div>` : '<p class="hint">Créez d\'abord les plateaux (Réglages, onglet Plateaux & destinataires).</p>'}</div>
        <div class="card"><h2>Importer les indicateurs des plateaux (CSV)</h2>
        <p>Une ligne par plateau et par demi-heure, chiffres agrégés uniquement (jamais de données d'agent ou de bénéficiaire). Séparateur « ; » ou « , », décimales avec virgule ou point. Heure de début de tranche à h00 ou h30, heure de votre ordinateur si aucun fuseau n'est donné. Une tranche déjà importée est remplacée. Plusieurs mois d'historique permettent d'apprendre les hausses dès le premier jour.</p>
        <label class="f">Colonnes (plateau et debut obligatoires)<textarea class="i" id="k-txt" rows="5" spellcheck="false" placeholder="${esc(sample)}">${esc(draft)}</textarea></label>
        <div class="row"><input type="file" id="k-file" accept=".csv,text/csv"><button class="btn" id="k-check">Vérifier</button>
        <a class="btn small" download="modele_kpi_angor.csv" href="data:text/csv;charset=utf-8,${encodeURIComponent('\uFEFF' + sample)}">Modèle CSV</a></div>
        <div id="k-msg"></div>
        ${P ? `<h3>Vérification : ${P.rows.filter(r => !r.err.length).length} ligne(s) valide(s), ${P.rows.filter(r => r.err.length).length} en erreur</h3>
          ${P.errors.map(e => `<div class="msg err">${esc(e)}</div>`).join('')}
          ${P.rows.length ? `<div class="scroll"><table class="t kpi-prev"><thead><tr><th>Ligne</th><th>Plateau</th><th>Tranche</th><th>Reçus</th><th>Traités</th><th>Réponse %</th><th>Attente s</th><th>Abandon %</th><th>Contrôle</th></tr></thead><tbody>
          ${P.rows.slice(0, 50).map(r => `<tr class="${r.err.length ? 'bad' : ''}"><td>${r.line}</td><td>${esc(r.desk ? r.desk.code : '?')}</td><td>${r.at ? fmt(r.at) : '?'}</td><td>${esc(r.rec ? r.rec.incoming ?? '' : '')}</td><td>${esc(r.rec ? r.rec.handled ?? '' : '')}</td><td>${esc(r.rec ? r.rec.answer_rate ?? '' : '')}</td><td>${esc(r.rec ? r.rec.avg_wait_s ?? '' : '')}</td><td>${esc(r.rec ? r.rec.abandon_rate ?? '' : '')}</td><td>${r.err.length ? esc(r.err.join(' ; ')) : 'ok'}</td></tr>`).join('')}</tbody></table></div>${P.rows.length > 50 ? `<p class="hint">… ${P.rows.length - 50} ligne(s) de plus.</p>` : ''}` : ''}
          <div class="row" style="margin-top:10px"><button class="btn primary" id="k-go" ${P.rows.some(r => !r.err.length) ? '' : 'disabled'}>Importer les lignes valides</button></div>` : ''}</div>`;
      el.querySelector('#k-file').onchange = async ev => { const f = ev.target.files[0]; if (f) { el.querySelector('#k-txt').value = await f.text(); el.querySelector('#k-check').click(); } };
      el.querySelector('#k-check').onclick = () => { draft = el.querySelector('#k-txt').value; P = parseCsv(draft, org.id, desks); draw(); };
      const go = el.querySelector('#k-go');
      if (go) go.onclick = async () => {
        const recs = P.rows.filter(r => !r.err.length).map(r => r.rec);
        go.disabled = true;
        try {
          for (let i = 0; i < recs.length; i += 500)
            await A.rest('ops_kpi_points?on_conflict=desk_id,at', { method: 'POST', body: recs.slice(i, i + 500), headers: { Prefer: 'resolution=merge-duplicates,return=minimal' } });
          P = null; draft = '';
          await render(el, ctx);
          el.querySelector('#k-msg').innerHTML = `<div class="msg ok">${recs.length} tranche(s) importée(s).</div>`;
          if (ctx.onDone) ctx.onDone(recs.length);
        } catch (e) { go.disabled = false; el.querySelector('#k-msg').innerHTML = `<div class="msg err">${esc(e.message)}</div>`; }
      };
    };
    draw();
  }

  window.AngorKpiImport = { render, parseCsv, parseWhen, parseNum, KPI_COLS };
})();
