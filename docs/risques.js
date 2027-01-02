/* Angor Intelligence – « Risques à venir » (chaînes de risque, étape 3, v0.33).
   Lit docs/data/chains.js (window.VS_CHAINS, écrit par veille/chains.py à chaque relecture des prévisions, réservé aux
   comptes validés par le coffre) : pour chaque chaîne, son niveau, son exposition, ses impacts projetés par secteur et
   les points de veille non calmes avec leur frise J0 à J+7 et l'explication critère par critère à l'heure du pic.
   La page montre, jour par jour, où une combinaison de conditions risque de provoquer un pic d'activité, et pourquoi.
   v0.34 : deux zones, France (300 points, vigilances Météo-France) et Monde (≈ 930 points, seuils relatifs au climat
   local, vigilances officielles CAP, TAF) ; #monde dans l'adresse ouvre directement la zone Monde. */
(function () {
  'use strict';
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  try { const th = JSON.parse(localStorage.getItem('vs-theme')); if (th) document.documentElement.dataset.theme = th; } catch (e) { /* */ }
  const main = $('#main');
  const LEVELS = ['calme', 'surveiller', 'prealerte', 'alerte'];
  const LV_FR = { calme: 'Calme', surveiller: 'À surveiller', prealerte: 'Pré-alerte', alerte: 'Alerte' };
  const LV_COLOR = { surveiller: '#B8862F', prealerte: '#C66A28', alerte: '#A8322A' };
  const THR = { surveiller: 0.25, prealerte: 0.5, alerte: 0.8 };
  const SECTORS = { habitation: 'Habitation', automobile: 'Automobile', voyage: 'Assistance voyage', sante: 'Santé', 'santé': 'Santé', 'sûreté': 'Sûreté' };
  const QUAL = /^(vigilance_|greve_|perturbation_|cyclone_|taf_(orage|neige|verglacant))/;
  const sector = s => SECTORS[s] || s;
  const levelOf = d => d >= THR.alerte ? 'alerte' : d >= THR.prealerte ? 'prealerte' : d >= THR.surveiller ? 'surveiller' : 'calme';
  const rank = l => LEVELS.indexOf(l);
  const fmtT = d => new Date(d).toLocaleString('fr-FR', { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
  const fmtDay = d => new Date(d).toLocaleDateString('fr-FR', { weekday: 'short', day: 'numeric' });
  const EN = window.AngorLang === 'en';
  const T = s => (window.AngorTr ? window.AngorTr(s) : s);
  const nom = o => (window.AngorPick ? AngorPick(o) : o && (o.fr || o.en)) || '';
  const S = { day: 0, sector: '', chain: null, data: null, map: null, layer: null, zone: 'FR', fam: '' };
  const famOf = c => c.famille || 'meteo';
  // v0.36 : mode analyste (?analyste=1) : confirmer ou infirmer une prévision, puis exporter config/foresight/verdicts.json
  const ANALYST = /[?&]analyste=1/.test(location.search);
  let MINE = {};
  try { MINE = JSON.parse(localStorage.getItem('vs-verdicts') || '{}') || {}; } catch (e) { MINE = {}; }
  const saveMine = () => { try { localStorage.setItem('vs-verdicts', JSON.stringify(MINE)); } catch (e) { /* */ } };
  const zoneOf = c => c.zone || (c.pays === 'MONDE' ? 'MONDE' : 'FR');
  const world = () => S.zone === 'MONDE';

  function dayLabel(k, gen) {
    if (k === 0) return ['Aujourd’hui', 'J0'];
    if (k === 1) return ['Demain', 'J+1'];
    return [fmtDay(gen + k * 86400000), `J+${k}`];
  }
  function visibleChains() {
    return (S.data.chains || []).filter(c => zoneOf(c) === S.zone && (!S.fam || famOf(c) === S.fam) && (!S.sector || (c.impacts || []).some(i => i.secteur === S.sector)));
  }
  function dayMax(c, k) { return Math.max(0, ...(c.points || []).map(p => (p.jours || [])[k] || 0)); }

  function why(e) {
    if (!e) return '';
    const unit = e.var ? (QUAL.test(e.var) ? (e.valeur ? '' : ' (aucune)') : ` (valeur ${e.valeur == null ? '—' : esc(e.valeur)})`) : e.op ? ` (${{ ET: 'toutes', OU: 'l’une', K: `${e.k} parmi`, SEQ: 'puis' }[e.op] || esc(e.op)})` : '';
    const kids = (e.criteres || []).map(why).join('');
    return `<li>${esc(e.label ? T(e.label) : (e.op === 'ET' ? 'Toutes les conditions' : e.op === 'OU' ? 'L’une des conditions' : 'Conditions'))}${unit} <span class="deg">· ${Math.round((e.degre || 0) * 100)} %</span>${e.absente ? ' <span class="deg">(donnée absente)</span>' : ''}${kids ? `<ul class="why">${kids}</ul>` : ''}</li>`;
  }

  function render() {
    const D = S.data, gen = Date.parse(D.generated) || Date.now();
    const chains = visibleChains();
    const horizon = Math.max(8, ...chains.flatMap(c => (c.points || []).map(p => (p.jours || []).length)));
    const days = Array.from({ length: Math.min(horizon, 8) }, (_, k) => k);
    const hot = chains.filter(c => rank(c.level) > 0).sort((a, b) => rank(b.level) - rank(a.level) || b.score - a.score);
    const calm = chains.filter(c => rank(c.level) === 0);
    const top = hot[0];
    const sectors = D.sectors || [];
    main.innerHTML = `<div class="card">
        <div class="rk-head"><h1>${top ? `${esc(LV_FR[top.level])} : ${esc(nom(top.nom))}` : 'Aucun risque composé prévu sur 7 jours'}</h1>
          <span class="meta">Calculé ${esc(fmtT(gen))} · ${world() ? `${D.points_monde || 0} points de veille dans le monde` : `${D.points} points de veille en France`}</span></div>
        <p class="lede">${hot.length ? `${hot.length} chaîne(s) sur ${chains.length} ne sont pas calmes. Chaque point coloré combine plusieurs conditions prévues au même endroit (vent, pluie, gel, chaleur, brouillard, vigilances, grèves) qui annoncent un pic de sollicitations pour un métier.` : 'Les prévisions des 7 prochains jours ne réunissent aucune des combinaisons suivies. La page se met à jour toutes les 3 heures.'}</p>
      </div>
      <div class="card"><div class="rk-ctrl">
        <div><div class="meta" style="margin-bottom:4px">Jour</div><div class="days" role="group" aria-label="Jour affiché">${days.map(k => {
          const m = Math.max(0, ...chains.map(c => dayMax(c, k))), l = levelOf(m), [a, b] = dayLabel(k, gen);
          return `<button type="button" data-day="${k}" aria-pressed="${k === S.day}">${esc(a)}<small>${esc(b)}</small><span class="bar" style="background:${LV_COLOR[l] || 'var(--line)'}"></span></button>`;
        }).join('')}</div></div>
        ${D.points_monde ? `<div><div class="meta" style="margin-bottom:4px">Zone</div><div class="days" role="group" aria-label="Zone">${[['FR', 'France'], ['MONDE', 'Monde']].map(([z, t]) =>
          `<button type="button" data-zone="${z}" aria-pressed="${S.zone === z}">${t}<small>${z === 'FR' ? D.points : D.points_monde} points</small></button>`).join('')}</div></div>` : ''}
        ${(D.chains || []).some(c => famOf(c) !== 'meteo' && zoneOf(c) === S.zone) ? `<label class="f">Famille<select class="i" id="rk-fam"><option value="">Toutes</option>${[['meteo', 'Météo et climat'], ['securite', 'Sécurité et politique'], ['sante', 'Santé'], ['cyber', 'Cyber'], ['infrastructures', 'Infrastructures (électricité, câbles)'], ['economie', 'Économie (vie chère)'], ['maritime', 'Maritime (piraterie, navires)']].map(([k, t]) => `<option value="${k}"${S.fam === k ? ' selected' : ''}>${t}</option>`).join('')}</select></label>` : ''}
        <label class="f">Secteur<select class="i" id="rk-sector"><option value="">Tous</option>${sectors.map(s => `<option value="${esc(s)}"${s === S.sector ? ' selected' : ''}>${esc(sector(s))}</option>`).join('')}</select></label>
        ${S.chain ? '<button class="btn small" id="rk-all" type="button">Toutes les chaînes</button>' : ''}
      </div></div>
      <div class="rk-grid">
        <div class="card"><div id="rk-map" role="region" aria-label="Carte des points de veille en vigilance"></div>
          <div class="legend"><span><i style="background:${LV_COLOR.surveiller}"></i>À surveiller</span><span><i style="background:${LV_COLOR.prealerte}"></i>Pré-alerte</span><span><i style="background:${LV_COLOR.alerte}"></i>Alerte</span><span class="meta">Niveau du jour choisi · cliquez un point pour le « pourquoi »</span></div></div>
        <div class="chains" id="rk-chains">
          ${hot.length ? hot.map(chainCard).join('') : '<div class="empty">Aucune chaîne en vigilance pour ce secteur.</div>'}
          ${calm.length ? `<div class="card"><h3 style="margin:0 0 6px;font-size:15px">Calmes</h3><p class="meta" style="margin:0">${calm.map(c => esc(nom(c.nom))).join(' · ')}</p></div>` : ''}
        </div>
      </div>
      ${bilanCard(chains)}
      <div class="card foot-note">
        <p style="margin:0 0 6px"><strong>Comment lire.</strong> Une chaîne relie des conditions prévues (par exemple pluie puis gel) à une conséquence (routes glissantes) et à une hausse d’activité attendue pour un métier (assistance automobile). Chaque condition reçoit un degré de 0 à 100 % ; « toutes » retient le plus faible, « l’une » le plus fort. À surveiller dès 25 %, pré-alerte dès 50 %, alerte dès 80 %. Les hausses affichées sont des hypothèses de départ, en cours de calibration sur l’historique.</p>
        ${world() ? `<p style="margin:0 0 6px"><strong>Monde.</strong> Les seuils de chaleur, de froid, de vent et de pluie sont relatifs au climat du lieu (« au-dessus de ce qui est rare ici ») ; ils s'ajoutent aux vigilances officielles des services météorologiques nationaux et, aux aéroports, aux prévisions d'aérodrome (TAF). Climat : ${esc((D.attribution || {}).climat || 'NASA POWER')} ; vigilances : ${esc((D.attribution || {}).vigilances_monde || '')} ; aviation : ${esc((D.attribution || {}).aviation || '')} ; points : ${esc((D.attribution || {}).points_monde || '')}${(D.attribution || {}).prix ? ` ; prix des denrées et des carburants : ${esc(D.attribution.prix)}` : ''}.</p>` : ''}
      <p style="margin:0">Sources : ${esc((D.attribution || {}).meteo || 'Open-Meteo.com')} – <a href="${esc((D.attribution || {}).meteo_url || 'https://open-meteo.com/')}" target="_blank" rel="noopener">open-meteo.com</a> ; vigilances ${esc((D.attribution || {}).vigilances || '')} ; points de veille ${esc((D.attribution || {}).points || 'GeoNames')}. Outil d’aide à la décision, sans garantie d’exhaustivité.</p>
      </div>`;
    main.querySelectorAll('.days button[data-day]').forEach(b => { b.onclick = () => { S.day = +b.dataset.day; render(); }; });
    main.querySelectorAll('.days button[data-zone]').forEach(b => { b.onclick = () => { S.zone = b.dataset.zone; S.chain = null; render(); }; });
    $('#rk-sector').onchange = e => { S.sector = e.target.value; S.chain = null; render(); };
    main.querySelectorAll('button[data-vid]').forEach(b => {
      b.onclick = () => { MINE[b.dataset.vid] = { verdict: b.dataset.v, date: new Date().toISOString().slice(0, 10) }; saveMine(); render(); };
    });
    if ($('#rk-export-verdicts')) $('#rk-export-verdicts').onclick = () => {
      const all = Object.assign({ _comment: 'Verdicts de l’analyste sur les prévisions des chaînes de risque (exporté depuis risques.html?analyste=1).' },
        (S.data.bilan || {}).verdicts || {}, MINE);
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([JSON.stringify(all, null, 2)], { type: 'application/json' }));
      a.download = 'verdicts.json'; document.body.appendChild(a); a.click(); a.remove();
    };
    if ($('#rk-fam')) $('#rk-fam').onchange = e => { S.fam = e.target.value; S.chain = null; render(); };
    if ($('#rk-all')) $('#rk-all').onclick = () => { S.chain = null; render(); };
    main.querySelectorAll('.chain[data-code]').forEach(el => {
      el.onclick = () => { S.chain = S.chain === el.dataset.code ? null : el.dataset.code; render(); };
      el.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); el.click(); } };
    });
    drawMap(chains);
  }

  function chainCard(c) {
    const ex = c.exposition || {}, imp = (c.impacts || []).filter(i => !S.sector || i.secteur === S.sector);
    const k = S.day, m = dayMax(c, k), l = levelOf(m);
    return `<div class="chain" role="button" tabindex="0" data-code="${esc(c.code)}" aria-pressed="${S.chain === c.code}">
      <h3><span>${esc(nom(c.nom))}</span><span class="lv ${esc(c.level)}">${esc(LV_FR[c.level])}</span></h3>
      <p>${esc(nom(c.consequence))}</p>
      <p class="meta">Jour choisi : ${l === 'calme' ? 'calme' : `${esc(LV_FR[l])} (${Math.round(m * 100)} %)`} · sur 7 jours : ${ex.prealerte || 0} point(s) en pré-alerte, ${ex.surveiller || 0} à surveiller${(ex.departements || []).length ? ` · ${world() ? 'pays' : 'dép.'} ${esc(ex.departements.slice(0, 15).join(', '))}${ex.departements.length > 15 ? '…' : ''}` : ''}${ex.population ? ` · ${Number(ex.population).toLocaleString('fr-FR')} hab. dans les ${world() ? 'villes' : 'communes'} en pré-alerte` : ''}</p>
      ${imp.length ? `<ul class="imp">${imp.map(i => `<li><span>${esc(sector(i.secteur))}${i.plateau ? ` <span class="meta">(${esc(i.plateau)})</span>` : ''}</span><span>${i.hausse_estimee ? `<b>+${i.hausse_estimee} %</b> <span class="meta">${i.debut ? `${EN ? 'from' : 'du'} ${esc(fmtT(i.debut))}` : ''}${i.fin ? ` ${EN ? 'to' : 'au'} ${esc(fmtT(i.fin))}` : ''}</span>` : `<span class="meta">jusqu’à +${esc(i.hausse)} % si pré-alerte</span>`}</span></li>`).join('')}</ul>` : ''}
      ${fiab(c)}
      ${(c.cascade || []).length ? `<p class="meta">Peut entraîner : ${c.cascade.map(x => esc(nom(x) || x.code)).join(' ; ')}</p>` : ''}
    </div>`;
  }

  // v0.36 : bilan des prévisions (14 jours) : vu venir (avec la preuve), non confirmé, incidents manqués
  function bilanCard() {
    const B = S.data.bilan;
    if (!B || !B.total) return '';
    const codes = new Set((S.data.chains || []).filter(c => zoneOf(c) === S.zone && (!S.fam || famOf(c) === S.fam)).map(c => c.code));
    const mine = xs => (xs || []).filter(x => codes.has(x.chaine)).slice(0, 6);
    const ok = mine(B.confirmees), ko = mine(B.non_confirmees), ms = mine(B.manques);
    const rows = Object.entries(B.chaines || {}).filter(([k, v]) => codes.has(k) && v.pre);
    if (!ok.length && !ko.length && !ms.length && !rows.length) {
      return '<div class="card"><h3 style="margin:0 0 6px;font-size:15px">Bilan des prévisions</h3><p class="meta" style="margin:0">Les premières prévisions sont en cours de vérification : chacune sera confrontée aux incidents réellement constatés une fois sa fenêtre passée.</p></div>';
    }
    const nm = c => esc(((S.data.chains || []).find(x => x.code === c.chaine) || {}).nom ? nom(((S.data.chains || []).find(x => x.code === c.chaine)).nom) : c.nom_chaine || c.chaine);
    const cur = x => (MINE[x.id] || (B.verdicts || {})[x.id] || {}).verdict;
    const act = x => !ANALYST || !x.id ? (x.humain ? ' <span class="meta">(analyste)</span>' : '') : [['confirmee', '✓ Confirmer'], ['non_confirmee', '✗ Infirmer']].map(([v, t]) => ` <button type="button" class="btn small" data-vid="${esc(x.id)}" data-v="${v}" aria-pressed="${cur(x) === v}"${cur(x) === v ? ' style="outline:2px solid currentColor;font-weight:700"' : ''}>${t}</button>`).join('');
    const li = (x, extra) => `<li><b>${esc(x.point || '')}</b> · ${nm(x)}${extra ? ` · ${extra}` : ''}${x.id ? act(x) : ''}</li>`;
    const pct = v => v == null ? '—' : `${Math.round(v * 100)} %`;
    return `<div class="card"><h3 style="margin:0 0 6px;font-size:15px">Bilan des prévisions : ce que nous avions vu venir</h3>
      <p class="meta" style="margin:0 0 8px">Chaque pré-alerte est confrontée aux incidents réellement constatés par la veille une fois sa fenêtre passée. Une prévision dans un pays où nos sources ne relèvent presque rien est « non vérifiable » et ne compte pas.</p>
      ${rows.length ? `<table class="rk-bilan" style="width:100%;border-collapse:collapse;font-size:13px;margin-bottom:8px"><tr><th style="text-align:left">Chaîne</th><th>Confirmées</th><th>Précision</th><th>Compétence</th><th>Manqués</th></tr>${rows.map(([k, v]) => `<tr><td>${esc(nom(((S.data.chains || []).find(c => c.code === k) || {}).nom) || k)}${v.validee ? ' ✓' : ''}</td><td style="text-align:center">${v.pre_ok}/${v.pre}</td><td style="text-align:center">${pct(v.precision)}</td><td style="text-align:center">${v.competence == null ? '—' : (v.competence > 0 ? '+' : '') + v.competence}</td><td style="text-align:center">${v.manques}</td></tr>`).join('')}</table>` : ''}
      ${ok.length ? `<p style="margin:6px 0 2px"><strong>Vu venir</strong></p><ul class="why">${ok.map(x => li(x, x.preuves && x.preuves[0] ? `« ${esc(AngorLoc(x.preuves[0].titre))} »` : '')).join('')}</ul>` : ''}
      ${ko.length ? `<p style="margin:6px 0 2px"><strong>Non confirmé</strong></p><ul class="why">${ko.map(x => li(x, esc(fmtT(x.debut)))).join('')}</ul>` : ''}
      ${ms.length ? `<p style="margin:6px 0 2px"><strong>Non anticipé</strong></p><ul class="why">${ms.map(x => li(x, `« ${esc(AngorLoc(x.titre))} »`)).join('')}</ul>` : ''}
      ${(B.pistes || []).filter(x => codes.has(x.chaine)).length ? `<p style="margin:6px 0 2px"><strong>Pistes d’amélioration</strong></p><ul class="why">${(B.pistes || []).filter(x => codes.has(x.chaine)).slice(0, 5).map(x => `<li>${nm(x)} · ${esc(x.pays)} : ${esc(AngorLoc(x.piste))}</li>`).join('')}</ul>` : ''}
      ${ANALYST ? `<p style="margin:8px 0 0"><button type="button" class="btn small" id="rk-export-verdicts">Exporter verdicts.json (${Object.keys(MINE).length})</button> <span class="meta">puis remplacez config/foresight/verdicts.json et lancez publier.bat ; votre verdict prime et compte double.</span></p>` : ''}
      <p class="meta" style="margin:6px 0 0">Compétence : gain par rapport à une prévision naïve (le rythme habituel des incidents au même endroit) ; au-dessus de 0, la chaîne apporte une information.</p></div>`;
  }

  // v0.35 : fiabilité mesurée (prévisions confrontées aux incidents constatés) et seuils appris
  function fiab(c) {
    const f = c.fiabilite, a = c.apprentissage;
    if (!f && !a) return '<p class="meta">Fiabilité : en cours de mesure (prévisions confrontées aux incidents constatés).</p>';
    const pct = x => x == null ? '—' : `${Math.round(x * 100)} %`;
    return `<p class="meta">${f ? `Fiabilité sur 60 jours : <b>${f.pre_ok}/${f.pre}</b> pré-alertes confirmées par des incidents (${pct(f.precision)}), ${f.manques} incident(s) non anticipé(s)${f.competence != null ? `, compétence ${f.competence > 0 ? '+' : ''}${f.competence}` : ''}${f.non_verifiables ? `, ${f.non_verifiables} non vérifiable(s)` : ''}${f.meteo_n ? ` · temps annoncé constaté par un aéroport voisin : <b>${f.meteo_ok}/${f.meteo_n}</b>` : ''}${f.validee ? ' · <b>validée par les faits</b>' : ''}${f.non_confirmee ? ' · <b>pas encore confirmée par les faits : elle ne déclenche plus de pré-alerte par e-mail</b>' : ''}` : ''}${a ? ` · seuils ajustés le ${esc(a.dernier.date)} (pré-alerte ${esc(a.niveaux.prealerte)}) : ${esc(a.dernier.raison)}` : ''}</p>`;
  }

  function drawMap(chains) {
    const L = window.L, el = $('#rk-map');
    if (!L || !el) return;
    if (S.map) { S.map.remove(); S.map = null; }
    const map = S.map = L.map(el, { zoomControl: true, scrollWheelZoom: false, attributionControl: true }).setView(world() ? [20, 10] : [46.6, 2.4], world() ? 2 : 5);
    const dark = document.documentElement.dataset.theme === 'dark' ||
      (!document.documentElement.dataset.theme && window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
    try {
      if (L.maplibreGL) L.maplibreGL({ style: `https://tiles.openfreemap.org/styles/${dark ? 'dark' : 'positron'}`, interactive: false,
        attribution: '<a href="https://openfreemap.org">OpenFreeMap</a> © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(map);
    } catch (e) { /* fond indisponible : les points restent lisibles */ }
    const k = S.day, pts = [];
    for (const c of chains) {
      if (S.chain && c.code !== S.chain) continue;
      for (const p of c.points || []) {
        const d = (p.jours || [])[k] || 0, l = levelOf(d);
        if (l === 'calme' || typeof p.lat !== 'number') continue;
        pts.push({ c, p, d, l });
      }
    }
    pts.sort((a, b) => a.d - b.d);   // les plus graves dessinés en dernier, au-dessus
    const bounds = [];
    for (const { c, p, d, l } of pts) {
      const m = L.circleMarker([p.lat, p.lon], { radius: 5 + rank(l) * 2.5, color: '#fff', weight: 2, fillColor: LV_COLOR[l], fillOpacity: 0.92 }).addTo(map);
      m.bindPopup(`<h4>${esc(p.nom)} <span class="lv ${l}">${esc(LV_FR[l])}</span></h4>
        <div><strong>${esc(nom(c.nom))}</strong> · ${Math.round(d * 100)} % ce jour-là</div>
        ${p.pic ? `<div class="meta">Pic prévu : ${esc(fmtT(p.pic))}${p.debut ? ` · <span>pré-alerte du</span> ${esc(fmtT(p.debut))} ${EN ? 'to' : 'au'} ${esc(fmtT(p.fin))}` : ''}</div>` : ''}
        ${p.explication ? `<div style="margin-top:6px"><strong>Pourquoi</strong> (au pic)</div><ul class="why">${why(p.explication)}</ul>` : ''}`);
      m.bindTooltip(`${esc(p.nom)} · ${esc(nom(c.nom))}`);
      bounds.push([p.lat, p.lon]);
    }
    if (S.chain && bounds.length) map.fitBounds(bounds, { padding: [40, 40], maxZoom: 8 });
    if (!pts.length) {
      const info = L.control({ position: 'topright' });
      info.onAdd = () => { const d = L.DomUtil.create('div', 'empty'); d.style.background = 'var(--surface)'; d.textContent = 'Aucun point en vigilance ce jour-là.'; return d; };
      info.addTo(map);
    }
  }

  function start() {
    const D = window.VS_CHAINS;
    if (!D || !Array.isArray(D.chains)) {
      main.innerHTML = '<div class="card"><div class="msg warn">Données indisponibles pour le moment : premier calcul en cours (toutes les 3 heures au plus), ou compte non validé.</div></div>';
      return;
    }
    S.data = D;
    try { const h = /^#(?:j|day)(\d)$/.exec(location.hash); if (h) S.day = +h[1]; if (/^#monde$/i.test(location.hash) && D.points_monde) S.zone = 'MONDE'; } catch (e) { /* */ }
    render();
  }
  if (window.AngorVault) window.AngorVault.ready(start); else start();
})();
