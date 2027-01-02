/* Angor Intelligence – main courante (v0.228, demande de Stef du 02/01).
   Vos propres incidents (fichier CSV, anonymisés) croisés avec la veille : Angor les avait-il vus, avant ou après vous ?
   TOUT SE PASSE DANS LE NAVIGATEUR : le fichier n'est ni envoyé, ni enregistré ; fermer la page l'efface. Colonnes de personnes
   (nom, téléphone, e-mail, matricule…) ignorées ; numéros, adresses et plaques restés dans le texte masqués.
   Colonnes : date (obligatoire), heure, type, description, ville, pays, latitude, longitude.
   Un incident est « vu » si Angor porte une fiche de la même famille, à moins du rayon choisi (ou dans le rayon d'action de la
   fiche), de DAYS jours avant à DAYS jours après. Calculs testés sous Node : tests/test_main_courante_v0228.py. */
(function () {
  'use strict';
  const I = window.AngorImport, norm = I.norm, MAX = 5000, DAYS = 2;
  const COLS = {
    date: ['date', 'jour', 'date incident', 'date de l incident', 'day'], time: ['heure', 'time', 'horaire'],
    type: ['type', 'categorie', 'nature', 'famille', 'category', 'type d incident'],
    text: ['description', 'titre', 'resume', 'libelle', 'incident', 'title', 'summary', 'faits'],
    city: ['ville', 'commune', 'city', 'lieu', 'site', 'place'], country: ['pays', 'country', 'code pays'],
    lat: ['latitude', 'lat'], lon: ['longitude', 'lon', 'lng', 'long'], coords: ['coordonnees', 'gps', 'coordinates'] };
  const PRIVATE = /^(nom|prenom|nom prenom|agent|victime|auteur|temoin|telephone|tel|portable|mobile|email|e mail|mail|courriel|matricule|immatriculation|plaque|adresse personnelle|name|first name|last name|phone|employee id)$/;
  // famille d'un incident interne → catégories d'Angor comparables
  const FAM = [
    ['malveillance', 'Malveillance', /\b(vol|vols|cambriol|intrusion|effraction|braquage|agression|degradation|vandalis|menace|rixe|violence|theft|burglary|robbery|assault|trespass)/, ['crime', 'attack', 'terrorism']],
    ['social', 'Mouvement social, manifestation', /\b(manifest|greve|blocage|occupation|barrage|emeute|protest|strike|riot|blockade)/, ['unrest', 'political']],
    ['cyber', 'Cyber', /\b(cyber|rancon|ransom|phishing|hamecon|piratage|hack)/, ['cyber']],
    ['crue', 'Inondation', /\b(inond|crue|submersion|degat des eaux|flood)/, ['flood', 'storm', 'cyclone']],
    ['meteo', 'Météo', /\b(tempete|vent|neige|verglas|orage|grele|canicule|froid|storm|snow|heat)/, ['storm', 'extreme_temp', 'cyclone', 'flood']],
    ['feu', 'Incendie, explosion', /\b(incendie|feu|explosion|fumee|fire|smoke)/, ['wildfire', 'infrastructure', 'crime', 'attack']],
    ['reseau', 'Panne, transport, accident', /\b(coupure|panne|accident|electri|reseau|transport|train|route|retard|outage|crash|closure|fermeture)/, ['infrastructure', 'storm', 'flood', 'unrest']],
    ['sante', 'Santé', /\b(malaise|epidemie|intoxication|sanitaire|covid|outbreak|poisoning)/, ['health']],
    ['naturel', 'Séisme, mouvement de terrain', /\b(seisme|tremblement|glissement|eboulement|volcan|earthquake|landslide)/, ['earthquake', 'landslide', 'volcano']]];
  const familyOf = r => { const t = norm(`${r.type || ''} ${r.text || ''}`); const f = FAM.find(x => x[2].test(norm(r.type || ''))) || FAM.find(x => x[2].test(t)); return f ? { id: f[0], label: f[1], cats: f[3] } : null; };

  /** Retire ce qui identifie une personne ; renvoie [texte, nombre de passages masqués]. */
  function mask(t) {
    let n = 0; const hit = () => { n++; return '[masqué]'; };
    const out = String(t || '').replace(/[\w.+-]+@[\w-]+\.[\w.-]+/g, hit).replace(/\b[A-Z]{2}[- ]?\d{3}[- ]?[A-Z]{2}\b/g, hit)
      .replace(/(?:\+|00)?\d(?:[ .-]?\d){8,13}/g, hit).replace(/\b(?:M\.|Mr\.?|Mme|Mlle|Monsieur|Madame|Mrs\.?|Ms\.?)\s+[A-ZÀ-Ý][\p{L}'’-]+(?:\s+[A-ZÀ-Ý][\p{L}'’-]+)?/gu, hit);
    return [out, n];
  }
  function when(d, h) {
    const s = String(d || '').trim(), t = String(h || '').trim().match(/^(\d{1,2})[:hH](\d{2})?/);
    let m = s.match(/^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})(?:[ T]+(\d{1,2})[:h](\d{2}))?/), y;
    if (m) y = [+m[3], +m[2], +m[1], m[4], m[5]];
    else { m = s.match(/^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2}))?/); if (!m) return null; y = [+m[1], +m[2], +m[3], m[4], m[5]]; }
    if (y[1] < 1 || y[1] > 12 || y[2] < 1 || y[2] > 31) return null;
    const hh = t ? +t[1] : y[3] != null ? +y[3] : null, mm = t ? +(t[2] || 0) : +(y[4] || 0);
    return { t: new Date(y[0], y[1] - 1, y[2], hh == null ? 12 : hh, mm).getTime(), exact: hh != null };
  }
  /** Fichier CSV → {rows, error, ignored (colonnes de personnes), masked, left} */
  function parse(text) {
    const all = I.cells(text); if (all.length < 2) return { rows: [], error: 'Fichier vide, ou sans ligne sous l’en-tête.' };
    const names = all[0].cells.map(norm), ignored = all[0].cells.filter((c, i) => PRIVATE.test(names[i]));
    const head = names.map(n => (PRIVATE.test(n) ? null : Object.keys(COLS).find(k => COLS[k].includes(n)) || null));
    if (!head.includes('date')) return { rows: [], error: 'Colonne « date » introuvable.' };
    if (!head.includes('city') && !head.includes('coords') && !(head.includes('lat') && head.includes('lon'))) return { rows: [], error: 'Aucune colonne de lieu : ajoutez « ville », ou « latitude » et « longitude ».' };
    let masked = 0;
    const rows = all.slice(1, MAX + 1).map(r => {
      const o = { line: r.line }; head.forEach((k, i) => { if (k && !o[k]) o[k] = r.cells[i] || ''; });
      const [t, n] = mask(o.text); o.text = t; masked += n; o.when = when(o.date, o.time); return o;
    });
    return { rows, error: null, ignored, masked, left: Math.max(0, all.length - 1 - MAX) };
  }
  /** Position d'une ligne : coordonnées, sinon ville (la plus peuplée du pays donné, France par défaut). */
  function place(r, env) {
    const c = I.coordsOf(r); if (c && !c.bad) return { lat: c.lat, lon: c.lon };
    if (!r.city) return null;
    const iso = r.country ? I.countryOf(r.country, env.countries, env.aliases) : 'FR', hits = I.findCity(r.city, iso, env.idx);
    return hits.length ? { lat: hits[0].lat, lon: hits[0].lon } : null;
  }
  const PREC = { exact: 0, city: 10, region: 50 };
  /** Meilleure fiche d'Angor pour un incident interne, ou null. */
  function match(r, events, radius) {
    const fam = familyOf(r); let best = null;
    for (const e of events) {
      if (e.lat == null || e.precision === 'country' || (fam && !fam.cats.includes(e.category))) continue;
      if (Math.abs(e.lat - r.pos.lat) > 5) continue;
      const dt = (Date.parse(e.date) - r.when.t) / 864e5; if (Math.abs(dt) > DAYS + (r.when.exact ? 0 : .5)) continue;
      const d = I.km(r.pos, e); if (d > Math.max(radius, +e.reach || 0) + (PREC[e.precision] || 0)) continue;
      const score = Math.abs(dt) * 20 + d; if (!best || score < best.score) best = { e, d, score };
    }
    if (!best) return null;
    const seen = Date.parse(best.e.first_seen || best.e.date), lead = (r.when.t - seen) / 36e5;
    return { e: best.e, km: Math.round(best.d), lead: r.when.exact ? Math.round(lead * 10) / 10 : null, avant: r.when.exact ? lead >= 0 : Math.floor(lead / 24) >= 1 };
  }
  function analyse(parsed, events, env, radius) {
    const from = events.reduce((m, e) => { const t = Date.parse(e.date); return t < m ? t : m; }, Infinity) - DAYS * 864e5;
    const out = parsed.rows.map(r => {
      const o = { ...r, fam: familyOf(r), pos: place(r, env) };
      o.state = !r.when ? 'date' : !o.pos ? 'lieu' : r.when.t < from ? 'ancien' : null;
      if (!o.state) { o.hit = match(o, events, radius); o.state = o.hit ? (o.hit.avant ? 'avant' : 'apres') : 'non'; }
      return o;
    });
    const ok = out.filter(o => ['avant', 'apres', 'non'].includes(o.state)), by = {};
    ok.forEach(o => { const k = o.fam ? o.fam.label : 'Sans famille reconnue', b = by[k] = by[k] || { n: 0, vus: 0, avant: 0 }; b.n++; b.vus += o.state !== 'non'; b.avant += o.state === 'avant'; });
    return { rows: out, n: ok.length, vus: ok.filter(o => o.state !== 'non').length, avant: ok.filter(o => o.state === 'avant').length, by, from };
  }
  const api = { parse, mask, when, familyOf, place, match, analyse };
  window.AngorMainCourante = api;
  if (typeof document === 'undefined' || !document.querySelector('#main')) return;

  /* ------------------------------------------------ page */
  const $ = s => document.querySelector(s), T = s => (window.AngorTr ? window.AngorTr(s) : s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const STATE = { avant: ['Vu avant vous', 'avant'], apres: ['Vu après vous', 'apres'], non: ['Pas vu', 'non'], date: ['Date illisible', ''], lieu: ['Lieu inconnu', ''], ancien: ['Trop ancien', ''] };
  const pct = (a, b) => (b ? Math.round(100 * a / b) + ' %' : '—'), loc = () => (window.AngorLang === 'en' ? 'en-GB' : 'fr-FR');
  const MODEL = ['date;heure;type;description;ville;pays', '14/12/2026;21:30;Vol;Intrusion dans l\'entrepôt, porte forcée;Lille;France', '18/12/2026;;Blocage;Accès au site bloqué par un cortège;Lyon;France'];
  let parsed = null, result = null, radius = 30, events = null, err = '';
  const save = (name, text) => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\uFEFF' + text], { type: 'text/csv;charset=utf-8' })); a.download = name; document.body.appendChild(a); a.click(); a.remove(); };
  const cell = v => { const s = String(v ?? ''), x = /^[=+\-@\t]/.test(s) ? "'" + s : s; return /[;"\n]/.test(x) ? '"' + x.replace(/"/g, '""') + '"' : x; };
  async function load() {   // incidents de 30 jours, puis archives mensuelles des mois présents dans le fichier
    const D = window.VS_DATA || {}, seen = new Map();
    const add = l => (l || []).forEach(e => { if (!seen.has(e.id)) seen.set(e.id, e); });
    add(D.events); add(Array.isArray(window.VS_DATA_OLDER) ? window.VS_DATA_OLDER : []);
    const months = new Set(parsed.rows.filter(r => r.when).map(r => new Date(r.when.t).toISOString().slice(0, 7)));
    for (const m of Object.keys(D.archives || {}).filter(x => months.has(x))) {
      try { await window.AngorVault.script(`data/archive/${m}.js`); add((window.VS_ARCHIVE || {})[m]); } catch (e) { /* mois absent : ses incidents resteront « pas vus » */ }
    }
    events = [...seen.values()];
  }
  function compute() {
    const C = ((window.VS_COUNTRIES || {}).features || []).map(f => f.properties);
    const env = { countries: C, aliases: {}, idx: compute.idx = compute.idx || I.index((window.VS_VILLES || {}).cities) };
    result = analyse(parsed, events, env, radius);
  }
  function draw() {
    const R = result, list = R ? R.rows : [];
    $('#main').innerHTML = `<div class="card"><h1 style="font-size:26px;margin:0 0 6px">Main courante</h1>
      <p>Comparez vos propres incidents à la veille d’Angor : les avait-il vus, et avant vous ?</p>
      <div class="msg info"><strong>Votre fichier reste sur votre ordinateur.</strong> <span>Il est lu dans cette page, jamais envoyé ni enregistré. Les colonnes de personnes sont ignorées ; téléphones, e-mails, plaques et noms précédés d’une civilité sont masqués.</span></div>
      <p class="hint">Fichier CSV. Colonnes : date et ville (ou latitude et longitude), puis heure, type, description, pays. Sans pays, la France est supposée.</p>
      <div class="row" style="gap:10px;flex-wrap:wrap;align-items:center"><label class="btn primary">Choisir un fichier CSV<input type="file" id="f" accept=".csv,text/csv,text/plain" hidden></label>
        <button class="btn" id="model">Modèle à remplir</button>
        <label class="hint">Distance maximale <select id="rad">${[10, 30, 50, 100].map(k => `<option value="${k}" ${k === radius ? 'selected' : ''}>${k} km</option>`).join('')}</select></label></div>
      ${err ? `<div class="msg err">${esc(T(err))}</div>` : ''}
      ${parsed && parsed.ignored.length ? `<p class="hint"><span>Colonnes ignorées :</span> ${parsed.ignored.map(esc).join(', ')}</p>` : ''}
      ${parsed && parsed.masked ? `<p class="hint"><span>Passages masqués :</span> ${parsed.masked}</p>` : ''}
      ${parsed && parsed.left ? `<p class="hint"><span>Lignes au-delà de 5 000, non lues :</span> ${parsed.left}</p>` : ''}</div>
      ${!R ? '' : `<div class="card"><h2>Résultat</h2><div class="kpis">${[[R.n, 'incidents comparés'], [pct(R.vus, R.n), 'vus par Angor'], [pct(R.avant, R.n), 'vus avant vous'], [list.length - R.n, 'non comparés (date, lieu, ancienneté)']]
        .map(([n, l]) => `<div class="kpi"><div class="n">${esc(n)}</div><div class="l">${esc(l)}</div></div>`).join('')}</div>
        <div class="scroll"><table class="fb"><thead><tr><th>Famille</th><th>Incidents</th><th>Vus</th><th>Avant vous</th></tr></thead><tbody>${Object.entries(R.by).sort((a, b) => b[1].n - a[1].n)
          .map(([k, b]) => `<tr><td>${esc(k)}</td><td>${b.n}</td><td>${pct(b.vus, b.n)}</td><td>${pct(b.avant, b.n)}</td></tr>`).join('')}</tbody></table></div>
        <p class="hint">Un vol ou une intrusion reste le plus souvent absent des sources ouvertes : « pas vu » n’est pas toujours un défaut d’Angor. Une fiche proche dans le temps et l’espace n’est pas toujours le même fait : vérifiez avant de conclure.</p>
        <button class="btn" id="csv">Exporter le résultat (CSV)</button></div>
      <div class="card"><h2>Ligne par ligne</h2><div class="scroll"><table class="fb"><thead><tr><th>Date</th><th>Votre incident</th><th>Verdict</th><th>Fiche d’Angor</th></tr></thead><tbody>${list.slice(0, 300).map(o => {
        const [l, c] = STATE[o.state], h = o.hit;
        return `<tr><td>${o.when ? esc(new Date(o.when.t).toLocaleDateString(loc())) : esc(o.date)}</td><td translate="no">${esc([o.type, o.text].filter(Boolean).join(' · ').slice(0, 160))}<div class="hint">${esc(o.city || '')}</div></td>
          <td><span class="tag ${c}">${esc(l)}</span>${h && h.lead != null ? `<div class="hint">${h.lead >= 0 ? '−' : '+'}${Math.abs(h.lead).toLocaleString(loc())} h</div>` : ''}</td>
          <td>${h ? `<a href="incident.html?e=${encodeURIComponent(h.e.id)}" target="_blank" rel="noopener" translate="no">${esc((window.AngorTitle ? window.AngorTitle(h.e) : h.e.title_fr || h.e.title || '').slice(0, 140))}</a><div class="hint">${h.km} km</div>` : ''}</td></tr>`; }).join('')}</tbody></table></div>
        ${list.length > 300 ? '<p class="hint">300 premières lignes affichées ; l’export les contient toutes.</p>' : ''}</div>`}`;
    $('#model').onclick = () => save('modele-main-courante.csv', MODEL.map(T).join('\n') + '\n');
    $('#rad').onchange = ev => { radius = +ev.target.value; if (parsed && events) { compute(); draw(); } };
    $('#f').onchange = async ev => {
      const f = ev.target.files[0]; if (!f) return;
      err = ''; result = null;
      if (f.size > 5e6) { err = 'Fichier trop lourd (5 Mo au plus).'; parsed = null; return draw(); }
      parsed = parse(I.decode(await f.arrayBuffer()));
      if (parsed.error) { err = parsed.error; parsed = null; return draw(); }
      await load();
      if (!events.length) err = 'Données d’Angor indisponibles : connectez-vous avec un compte validé.'; else compute();
      draw();
    };
    const x = $('#csv'); if (x) x.onclick = () => save('main-courante-angor.csv', ['date;type;description;ville;verdict;ecart_heures;distance_km;fiche;lien']
      .concat(list.map(o => [o.date, o.type, o.text, o.city, T(STATE[o.state][0]), o.hit && o.hit.lead != null ? -o.hit.lead : '', o.hit ? o.hit.km : '', o.hit ? o.hit.e.title_fr || o.hit.e.title : '', o.hit ? o.hit.e.url : ''].map(cell).join(';'))).join('\n'));
  }
  if (window.AngorVault) window.AngorVault.ready(draw); else draw();
})();
