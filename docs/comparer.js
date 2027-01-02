/* Angor Intelligence – comparateur de pays (2 ou 3) et critères de départ et de retour (v0.231). comparer.html?pays=QA,BH,AE
   Les critères observables sont calculés par docs/avis-journal.js ; ceux qu'Angor ne peut pas voir se cochent à la main et restent sur
   l'appareil. La page recommande, elle ne décide pas : les seuils sont affichés pour être discutés et validés par votre direction sûreté. */
(window.AngorVault ? window.AngorVault.ready : f => f())(function () {
  'use strict';
  const A = window.AngorAvis, $ = s => document.querySelector(s), esc = A.esc, main = $('#main');
  const get = (k, d) => { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } }, put = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* navigation privée */ } };
  const th = get('vs-theme', null); if (th) document.documentElement.dataset.theme = th;
  const lang = (window.AngorLang || get('vs-lang', 'fr')) === 'en' ? 'en' : 'fr', L = (fr, en) => (lang === 'en' ? en : fr), LOC = lang === 'en' ? 'en-GB' : 'fr-FR';
  const C = {}; ((window.VS_COUNTRIES || {}).features || []).forEach(f => { C[f.properties.iso2] = f.properties; });
  const name = iso => (C[iso] || {})['name_' + lang] || iso, flag = iso => (/^[A-Z]{2}$/.test(iso) ? `<img class="flag" src="vendor/flags/${iso.toLowerCase()}.svg" alt="">` : '');
  const RISK_COLORS = { 1: '#5FA37C', 2: '#8E9F3C', 3: '#C08A2A', 4: '#C66A28', 5: '#C73E4D' };
  const D = window.VS_DATA || {}, TAX = D.taxonomy || { categories: {}, risk_levels: {} }, MAN = 'angor-criteres';
  const title = e => (lang === 'fr' ? e.title_fr : e.title_en) || (window.AngorLoc ? window.AngorLoc(e.title, lang) : e.title) || '';
  const asked = (new URLSearchParams(location.search).get('pays') || '').toUpperCase().split(',').filter(x => C[x]);
  let sel = (asked.length ? asked : get('angor-comparer', [])).slice(0, 3), crit = null;

  const graves = iso => (D.events || []).filter(e => e.country === iso && e.severity >= 3 && !(e.verified && e.verified.status === 'false')).sort((a, b) => b.severity - a.severity || Date.parse(b.date) - Date.parse(a.date));
  const ROWS = [
    [L('Risque Angor', 'Angor risk'), iso => { const r = D.countries[iso] || {}; return `<span class="cp-lv" style="background:${RISK_COLORS[r.level] || '#8A8476'}">${esc(r.level || '–')}</span>${esc((TAX.risk_levels[r.level] || {})[lang] || L('non noté', 'not rated'))}`; }],
    [L('Avis des gouvernements', 'Government advisories'), iso => { const a = (D.countries[iso] || {}).advisories || {}; const g = A.GOV.filter(x => a[x[0]]);
      return `<div class="cp-g">${g.map(([s]) => { const x = a[s], b = x.base != null ? x.base : x.level; return `<div><span class="g">${esc(A.govName(s, lang))}</span>${A.pill(b, lang)}<span>${esc(A.LEVELS[lang][b] || '')}${(x.max || b) > b ? esc(L(', zones à ', ', areas at ') + x.max) : ''}</span></div>`; }).join('') || esc(L('Aucun avis connu', 'No known advisory'))}</div>${(t => (t ? `<p class="hint">${esc(t)}</p>` : ''))(A.gap(D, iso, lang))}`; }],
    [L('Changements en 30 jours', 'Changes in 30 days'), iso => { const c = A.changes(D, 720, [iso]); return c.length ? A.list(c, { lang, name }, 5) : esc(L('Aucun', 'None')); }],
    [L('Alertes officielles', 'Official alerts'), iso => { const a = A.alert(D, iso, lang); return a && a.text ? `<a href="${esc(a.url)}" target="_blank" rel="noopener">${esc(a.text)}</a>` : esc(L('Aucune relevée par Angor', 'None seen by Angor')); }],
    [L('Espace aérien', 'Airspace'), iso => esc(A.air(D, iso, lang).text || L('Aucune restriction relevée', 'No restriction found'))],
    [L('Incidents en 7 jours', 'Incidents in 7 days'), iso => { const s = ((D.country_stats || {})[iso] || {})['7d'] || { total: 0, by_sev: {}, by_cat: {} }, g = (s.by_sev[3] || 0) + (s.by_sev[4] || 0);
      const top = Object.entries(s.by_cat || {}).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k, n]) => `${(TAX.categories[k] || {})[lang] || k} (${n})`).join(', ');
      return `<b>${s.total || 0}</b>${g ? esc(L(`, dont ${g} grave${g > 1 ? 's' : ''}`, `, ${g} serious`)) : ''}${top ? `<div class="hint">${esc(top)}</div>` : ''}`; }],
    [L('Faits les plus graves', 'Most serious incidents'), iso => graves(iso).slice(0, 3).map(e => `<div style="margin-bottom:6px"><a href="incident.html?e=${encodeURIComponent(e.id)}" target="_blank" rel="noopener">${esc(title(e))}</a><div class="hint">${esc(new Date(e.date).toLocaleDateString(LOC, { day: 'numeric', month: 'short' }))}</div></div>`).join('') || esc(L('Aucun dans la période chargée', 'None in the loaded period'))],
    [L('Stabilité (0 à 100)', 'Stability (0 to 100)'), iso => { const p = (D.pulse || {})[iso]; return p ? `<b>${p.value}</b>${p.d7 ? ` <span class="hint">${p.d7 > 0 ? '+' : '−'}${Math.abs(p.d7)} ${esc(L('en 7 jours', 'in 7 days'))}</span>` : ''}` : '—'; }],
    [L('Recommandation', 'Recommendation'), iso => { const a = A.advise(D, iso, get(MAN, {})[iso] || []); return esc(L(a.fr, a.en)); }]];

  function criteres() {
    const iso = crit, man = get(MAN, {})[iso] || [], c = A.criteria(D, iso), a = A.advise(D, iso, man), b = A.comeback(D, iso), i = lang === 'en' ? 1 : 0;
    const st = (cls, t) => `<span class="st ${cls}">${esc(t)}</span>`;
    return `<div class="card" id="criteres"><h2>${esc(L('Critères de départ et de retour', 'Departure and return criteria'))} – ${esc(name(iso))}</h2>
      ${sel.length > 1 ? `<div class="seg no-print">${sel.map(x => `<button data-crit="${x}" aria-pressed="${x === iso}">${esc(name(x))}</button>`).join('')}</div>` : ''}
      <div class="reco l${a.level}"><b>${esc(L(`Recommandation : ${a.hits} critère${a.hits > 1 ? 's' : ''} de départ atteint${a.hits > 1 ? 's' : ''} sur ${a.total}`, `Recommendation: ${a.hits} of ${a.total} departure triggers met`))}</b>${esc(L(a.fr, a.en))}</div>
      <div class="scroll"><table class="crit"><thead><tr><th>${esc(L('Critère', 'Criterion'))}</th><th>${esc(L('Constat', 'Observed'))}</th><th>${esc(L('Départ si', 'Leave if'))}</th><th>${esc(L('Retour si', 'Return if'))}</th></tr></thead><tbody>${c.map(x => `<tr><td>${esc(x[lang])}</td><td>${esc(x.now[i])}</td>
        <td>${x.out ? st('hit', L('Atteint', 'Met')) : st('ok', L('Non atteint', 'Not met'))}<div class="hint">${esc(x.seuil[i])}</div></td><td>${x.back === true ? st('ok', L('Rempli', 'Met')) : x.back === false ? st('no', L('Pas encore', 'Not yet')) : st('q', L('À vérifier', 'To check'))}<div class="hint">${esc(x.retour[i])}</div></td></tr>`).join('')}</tbody></table></div>
      <h3>${esc(L('Ce qu’Angor ne peut pas voir : cochez ce qui est vrai aujourd’hui', 'What Angor cannot see: tick what is true today'))}</h3>
      <div class="man">${A.MANUAL.map(m => `<label><input type="checkbox" data-man="${m.id}" ${man.includes(m.id) ? 'checked' : ''}><span>${esc(m[lang][0])}</span></label>`).join('')}</div>
      <h3>${esc(L('Avant d’autoriser un retour', 'Before allowing a return'))}</h3>
      <p>${esc(b.ready ? L('Les conditions qu’Angor peut observer sont remplies.', 'The conditions Angor can observe are met.') : L(`${b.no.length} condition${b.no.length > 1 ? 's' : ''} observable${b.no.length > 1 ? 's' : ''} pas encore remplie${b.no.length > 1 ? 's' : ''} : `, `${b.no.length} observable condition${b.no.length > 1 ? 's' : ''} not met yet: `) + b.no.map(x => x[lang].toLowerCase()).join(', ') + '.')} ${esc(L('À confirmer aussi sur place :', 'Also to confirm on site:'))}</p>
      <ul>${A.MANUAL.map(m => `<li>${esc(m[lang][1])}</li>`).join('')}</ul>
      <p class="hint">${esc(L('Retour par étapes : une reconnaissance, puis les fonctions indispensables, puis le reste. Ces seuils sont une base de discussion à valider par votre direction sûreté ; Angor décrit et recommande, il ne décide pas.', 'Return in stages: a reconnaissance, then essential functions, then the rest. These thresholds are a starting point to be approved by your security function; Angor describes and recommends, it does not decide.'))}</p></div>`;
  }
  function draw() {
    if (!D.countries) { main.innerHTML = `<div class="card"><div class="msg warn">${esc(L('Données indisponibles : connectez-vous avec un compte validé.', 'Data unavailable: sign in with an approved account.'))}</div></div>`; return; }
    const known = Object.keys(D.countries).filter(i => C[i]).sort((a, b) => name(a).localeCompare(name(b), lang));
    if (!sel.includes(crit)) crit = sel[0] || null;
    const pick = k => `<select class="i" data-k="${k}" aria-label="${esc(L('Pays ', 'Country ') + (k + 1))}"><option value="">${esc(k ? L('Ajouter un pays…', 'Add a country…') : L('Choisir un pays…', 'Choose a country…'))}</option>${known.map(i => `<option value="${i}" ${sel[k] === i ? 'selected' : ''}>${esc(name(i))}</option>`).join('')}</select>`;
    main.innerHTML = `<div class="card"><h1 style="font-size:26px;margin:0">${esc(L('Comparer des pays', 'Compare countries'))}</h1><div class="cp-pick no-print">${[0, 1, 2].filter(k => k <= sel.length).map(pick).join('')}${sel.length ? `<button class="btn small" id="print">${esc(L('Imprimer ou PDF', 'Print or PDF'))}</button>` : ''}</div>
        ${sel.length ? '' : `<p class="hint">${esc(L('Choisissez deux ou trois pays : avis officiels, espace aérien, incidents et recommandation côte à côte.', 'Choose two or three countries: official advisories, airspace, incidents and recommendation side by side.'))}</p>`}</div>
      ${sel.length ? `<div class="card"><div class="scroll"><table class="cp"><colgroup><col class="c0">${sel.map(() => '<col>').join('')}</colgroup><thead><tr><th></th>${sel.map(i => `<th>${flag(i)}${esc(name(i))}</th>`).join('')}</tr></thead><tbody>${ROWS.map(([l, f]) => `<tr><th scope="row">${esc(l)}</th>${sel.map(i => `<td>${f(i)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
        <p class="hint">${esc(L('Données Angor du ', 'Angor data from ') + new Date(D.generated).toLocaleString(LOC, { dateStyle: 'long', timeStyle: 'short' }))}</p></div>${criteres()}` : ''}`;
    main.querySelectorAll('[data-k]').forEach(s => { s.onchange = () => { const l = sel.slice(); l[+s.dataset.k] = s.value; sel = [...new Set(l.filter(Boolean))]; put('angor-comparer', sel); history.replaceState(null, '', sel.length ? '?pays=' + sel.join(',') : location.pathname); draw(); }; });
    main.querySelectorAll('[data-crit]').forEach(b => { b.onclick = () => { crit = b.dataset.crit; draw(); $('#criteres').scrollIntoView(); }; });
    main.querySelectorAll('[data-man]').forEach(x => { x.onchange = () => { const all = get(MAN, {}); all[crit] = [...main.querySelectorAll('[data-man]:checked')].map(y => y.dataset.man); put(MAN, all); const y = scrollY; draw(); scrollTo(0, y); }; });
    if ($('#print')) $('#print').onclick = () => print();
  }
  document.title = L('Comparer des pays', 'Compare countries') + ' – Angor Intelligence';
  draw(); if (location.hash === '#criteres' && $('#criteres')) $('#criteres').scrollIntoView();
});
