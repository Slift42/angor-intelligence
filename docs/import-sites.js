/* Angor Intelligence – import des sites depuis un fichier CSV (v0.104, plan P0 du 15/12/2026, ligne 10).
   Entrée : un fichier CSV (Excel « CSV UTF-8 » ou ancien format Windows, séparateur ; , ou tabulation) : nom, adresse, ville,
   code postal, pays, latitude, longitude, rayon, type (site ou point d'intérêt), gravité minimale.
   Localisation, dans cet ordre :
   1. coordonnées du fichier, contrôlées (limites, pays annoncé, latitude et longitude inversées) ;
   2. adresse en France, SEULEMENT si l'utilisateur le demande par un bouton : service de géocodage de la Géoplateforme (IGN,
      Base Adresse Nationale ; gratuit, sans clé, 50 requêtes par seconde et par adresse IP). Le bouton n'apparaît que si le
      service est déclaré dans config/legal.json (tiers_techniques) : pas de service tiers non annoncé aux utilisateurs ;
   3. centre de la ville, dictionnaire data/villes.js (GeoNames, CC BY 4.0, villes de plus de 15 000 habitants), lu dans le
      navigateur : rien n'est envoyé.
   Sortie : aperçu ligne par ligne, puis ajout des lignes cochées aux sites du navigateur (et du compte si demandé).
   Rien n'est deviné : homonymes, coordonnées douteuses et doublons sont signalés et restent décochés.
   Utilisé par app.js : AngorImport.open(ctx). Les fonctions de calcul sont testées sous Node (tests/test_import_sites.py). */
(function () {
  'use strict';
  const MAX_ROWS = 1000, MAX_BYTES = 2e6, GEO_URL = 'https://data.geopf.fr/geocodage/search', GEO_NAME = 'Géoplateforme';
  const BAN = ['FR', 'GP', 'MQ', 'GF', 'RE', 'YT', 'PM', 'BL', 'MF'];   // pays et territoires de la Base Adresse Nationale
  const norm = s => String(s ?? '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  const COLS = {
    name: ['nom', 'nom du site', 'site', 'name', 'site name', 'libelle'],
    address: ['adresse', 'address', 'rue', 'street'],
    postcode: ['code postal', 'cp', 'postcode', 'postal code', 'zip', 'zip code'],
    city: ['ville', 'city', 'commune', 'town'],
    country: ['pays', 'country', 'code pays', 'country code'],
    lat: ['latitude', 'lat'], lon: ['longitude', 'lon', 'lng', 'long'],
    coords: ['coordonnees', 'coordonnees gps', 'gps', 'coordinates'],
    radius: ['rayon', 'rayon km', 'radius', 'radius km', 'rayon de vigilance km'],
    type: ['type', 'kind'],
    severity: ['gravite', 'gravite minimale', 'gravite min', 'severity', 'minimum severity', 'min severity'],
  };
  const MODEL = { fr: ['nom;adresse;ville;code_postal;pays;latitude;longitude;rayon_km;type;gravite_min',
    'Siège (exemple);1 place de la Comédie;Lyon;69001;France;;;10;site;', 'Agence de Lagos (exemple);;Lagos;;Nigeria;;;25;site;',
    'Entrepôt (exemple);;;;Maroc;33,5731;-7,5898;15;point d\'intérêt;3'],
  en: ['name;address;city;postcode;country;latitude;longitude;radius_km;type;min_severity',
    'Head office (example);1 place de la Comédie;Lyon;69001;France;;;10;site;', 'Lagos branch (example);;Lagos;;Nigeria;;;25;site;',
    'Warehouse (example);;;;Morocco;33.5731;-7.5898;15;point of interest;3'] };

  /** Octets du fichier → texte : UTF-8, sinon l'ancien format d'Excel sous Windows (accents conservés). */
  function decode(buf) {
    try { return new TextDecoder('utf-8', { fatal: true }).decode(buf); } catch (e) { return new TextDecoder('windows-1252').decode(buf); }
  }
  /** Texte CSV → lignes de cellules [{line, cells}] ; guillemets, séparateurs et retours à la ligne dans une cellule acceptés. */
  function cells(text) {
    const src = String(text || '').replace(/^\uFEFF/, '');
    const first = (src.split(/\r?\n/).find(l => l.trim()) || '').replace(/"[^"]*"/g, '');
    const sep = [';', '\t', ','].map(c => [c, first.split(c).length]).sort((a, b) => b[1] - a[1])[0][0];
    const out = []; let row = [], cur = '', quoted = false, line = 1, start = 1;
    const endRow = () => { row.push(cur.trim()); cur = ''; if (row.some(c => c)) out.push({ line: start, cells: row }); row = []; };
    for (let i = 0; i < src.length; i++) {
      const c = src[i];
      if (c === '\n') line++;
      if (quoted) { if (c !== '"') cur += c; else if (src[i + 1] === '"') { cur += '"'; i++; } else quoted = false; }
      else if (c === '"' && !cur.trim()) { quoted = true; cur = ''; }
      else if (c === sep) { row.push(cur.trim()); cur = ''; }
      else if (c === '\n') { endRow(); start = line; }
      else if (c !== '\r') cur += c;
    }
    endRow();
    return out;
  }
  /** Nombre écrit à la française ou à l'anglaise ; null si vide, NaN si illisible. */
  function num(x) {
    const s = String(x ?? '').replace(/[\s\u00a0\u202f°]/g, '');
    if (!s) return null;
    return /^[+-]?\d+([.,]\d+)?$/.test(s) ? Number(s.replace(',', '.')) : NaN;
  }
  /** Fichier → {rows, error, left} : une fiche par ligne, colonnes reconnues en français et en anglais. */
  function parse(text) {
    const all = cells(text);
    if (!all.length) return { rows: [], error: 'empty', left: 0 };
    const head = all[0].cells.map(h => Object.keys(COLS).find(k => COLS[k].includes(norm(h))) || null), has = k => head.includes(k);
    if (!has('name')) return { rows: [], error: 'noname', left: 0 };
    if (!has('city') && !has('address') && !has('coords') && !(has('lat') && has('lon'))) return { rows: [], error: 'noplace', left: 0 };
    const body = all.slice(1);
    if (!body.length) return { rows: [], error: 'norows', left: 0 };
    const rows = body.slice(0, MAX_ROWS).map(r => {
      const o = { line: r.line };
      head.forEach((k, i) => { if (k && !o[k]) o[k] = r.cells[i] || ''; });
      return o;
    });
    return { rows, error: null, left: body.length - rows.length };
  }

  /** Pays écrit en toutes lettres (français, anglais, nom courant) ou en code → ISO2 ; null si inconnu. */
  function countryOf(txt, countries, aliases) {
    const n = norm(txt);
    if (!n) return null;
    const hit = countries.find(c => norm(c.iso2) === n || norm(c.name_fr) === n || norm(c.name_en) === n || (c.iso3 && norm(c.iso3) === n));
    if (hit) return hit.iso2;
    return Object.entries(aliases || {}).filter(([k]) => norm(k) === n).map(([, v]) => v)[0] || null;
  }
  /** Dictionnaire des villes : nom normalisé → villes ; le nom principal passe avant les autres noms. */
  function index(cities) {
    const main = new Map(), alt = new Map();
    const add = (m, k, c) => { if (k) { if (!m.has(k)) m.set(k, []); m.get(k).push(c); } };
    (cities || []).forEach(r => {
      const c = { name: r[0], iso: r[1], lat: r[2], lon: r[3], pop: r[4] };
      add(main, norm(r[0]), c); String(r[5] || '').split('|').forEach(a => add(alt, norm(a), c));
    });
    return { main, alt };
  }
  function km(a, b) {
    const r = Math.PI / 180, h = Math.sin((b.lat - a.lat) * r / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lon - a.lon) * r / 2) ** 2;
    return 12742 * Math.asin(Math.min(1, Math.sqrt(h)));
  }
  /** Villes possibles, de la plus peuplée à la moins peuplée ; une même ville inscrite deux fois (moins de 10 km) compte une fois. */
  function findCity(name, iso, idx) {
    const n = norm(name), get = m => (m.get(n) || []).filter(c => !iso || c.iso === iso);
    const hits = get(idx.main).length ? get(idx.main) : get(idx.alt);
    return [...hits].sort((a, b) => b.pop - a.pop).reduce((l, c) => (l.some(x => x.iso === c.iso && km(x, c) < 10) ? l : l.concat(c)), []);
  }

  const inRange = (la, lo) => Math.abs(la) <= 90 && Math.abs(lo) <= 180 && !(la === 0 && lo === 0);
  const r4 = x => +x.toFixed(4);
  /** Coordonnées d'une ligne : null (aucune), {bad: true} (illisibles ou impossibles) ou {lat, lon}. */
  function coordsOf(r) {
    let a = r.lat, b = r.lon;
    if (!a && !b && r.coords) {
      const m = r.coords.match(/^\s*([+-]?\d+(?:\.\d+)?)\s*[,; ]\s*([+-]?\d+(?:\.\d+)?)\s*$/) || r.coords.match(/^\s*([+-]?\d+,\d+)\s*[; ]\s*([+-]?\d+,\d+)\s*$/);
      if (!m) return { bad: true };
      a = m[1]; b = m[2];
    }
    const la = num(a), lo = num(b);
    if (la === null && lo === null) return null;
    if (la === null || lo === null || Number.isNaN(la) || Number.isNaN(lo) || !inRange(la, lo)) return { bad: true };
    return { lat: r4(la), lon: r4(lo) };
  }
  /** Contrôle et localisation d'une ligne. status : ok · city (centre-ville) · choose (homonymes) · check (douteux) · error.
      env : {countries, aliases, idx, countryAt(lat, lon)}. Seuls « ok » et « city » sont cochés d'office. */
  function locate(r, env) {
    const o = { line: r.line, name: (r.name || '').slice(0, 80), src: r, notes: [], status: 'error', radius_km: 25, kind: 'site', min_severity: 1 };
    const rad = num(r.radius);
    if (rad !== null) {
      o.radius_km = Number.isNaN(rad) ? 25 : Math.min(500, Math.max(1, Math.round(rad)));
      if (Number.isNaN(rad) || rad < 1 || rad > 500) o.notes.push(['radius', o.radius_km]);
    }
    const ty = norm(r.type);
    if (/^(poi|pi|point|point d ?interet|point of interest)$/.test(ty)) o.kind = 'poi';
    else if (ty && ty !== 'site') o.notes.push(['type']);
    const sv = num(r.severity);
    if (sv !== null) { if ([1, 2, 3, 4].includes(sv)) o.min_severity = sv; else o.notes.push(['severity']); }
    if (o.kind === 'poi' && sv === null) o.min_severity = 2;   // même valeur proposée que le formulaire
    if (o.kind === 'site') { if (o.min_severity > 1) o.notes.push(['sitesev']); o.min_severity = 1; }
    if (!o.name) { o.notes.push(['noname']); return o; }
    o.iso = countryOf(r.country, env.countries, env.aliases);
    if (r.country && !o.iso) o.notes.push(['country', r.country]);
    const c = coordsOf(r);
    if (c && c.bad) { o.notes.push(['coords']); return o; }
    if (c) {
      Object.assign(o, c, { status: 'ok', how: 'coords' });
      const at = env.countryAt(c.lat, c.lon);
      if (o.iso && at !== o.iso) {   // en mer : simple remarque (côte simplifiée), sauf si l'inversion tombe dans le bon pays
        const swapped = inRange(c.lon, c.lat) && env.countryAt(c.lon, c.lat) === o.iso;
        if (swapped || at) o.status = 'check';
        o.notes.push([swapped ? 'swapped' : at ? 'elsewhere' : 'sea', at]);
      }
      return o;
    }
    if (r.country && !o.iso) return o;                       // pays inconnu : on ne cherche pas la ville dans le monde entier
    if (!r.city) { o.notes.push([r.address ? 'addrcity' : 'noplace']); return o; }
    const hits = findCity(r.city, o.iso, env.idx);
    if (!hits.length) { o.notes.push(['nocity', r.city]); return o; }
    if (r.address) o.notes.push(['addr']);
    if (hits.length > 1) { o.status = 'choose'; o.options = hits.slice(0, 12); return o; }
    return pick(o, hits[0]);
  }
  const pick = (o, c) => Object.assign(o, { lat: r4(c.lat), lon: r4(c.lon), iso: c.iso, place: c.name, status: 'city', how: 'city' });
  /** Même nom à moins de 1 km : déjà enregistré, ou deux fois dans le fichier. */
  function duplicate(o, others) { return o.lat != null && others.some(s => s.lat != null && norm(s.name) === norm(o.name) && km(s, o) < 1); }
  /** Marque les doublons (avec les sites existants et entre lignes), après chaque changement de lieu. */
  function markDuplicates(rows, existing) {
    const seen = [...existing];
    rows.forEach(o => { o.dup = duplicate(o, seen); if (!o.dup && o.lat != null) seen.push(o); });
    return rows;
  }
  const ready = o => o.lat != null && !o.dup && o.status !== 'error' && o.status !== 'choose';
  /** Fiche au format des sites du navigateur et du compte (mêmes champs que le formulaire d'ajout). */
  function toSite(o) {
    const s = { name: o.name, lat: o.lat, lon: o.lon, radius_km: o.radius_km, min_severity: o.min_severity };
    if (o.kind === 'poi') { s.kind = 'poi'; s.categories = []; }   // aucune famille cochée = toutes
    return s;
  }

  /* ---- adresses françaises : Géoplateforme (IGN) ---- */
  const addressable = o => !!(o.name && o.src.address && BAN.includes(o.iso) && o.how !== 'coords' && o.how !== 'address' && !o.notes.some(n => n[0] === 'coords' || n[0] === 'addrnone'));
  /** Réponse du géocodeur → ligne. Score de 0,7 ou plus et rue trouvée : accepté ; sinon la ligne est à vérifier. */
  function applyAddress(o, json) {
    const f = ((json || {}).features || [])[0], p = (f || {}).properties || {}, g = ((f || {}).geometry || {}).coordinates || [];
    if (!f || !(p.score >= 0.4) || !inRange(g[1], g[0]) || !['housenumber', 'street', 'locality'].includes(p.type)) { o.notes.push(['addrnone']); return o; }
    Object.assign(o, { lat: r4(g[1]), lon: r4(g[0]), place: p.label || '', how: 'address', status: p.score >= 0.7 ? 'ok' : 'check', options: null });
    o.notes = o.notes.filter(n => !['addr', 'nocity', 'addrcity', 'addrnone'].includes(n[0])).concat(p.score >= 0.7 ? [] : [['addrweak']]);
    return o;
  }
  async function geocode(o) {
    const q = [o.src.address, o.src.postcode, o.src.city].filter(Boolean).join(' ').slice(0, 200);
    const r = await fetch(`${GEO_URL}?limit=1&q=${encodeURIComponent(q)}`, { credentials: 'omit', referrerPolicy: 'no-referrer' });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return applyAddress(o, await r.json());
  }

  /* ---- fenêtre ---- */
  const T = {
    fr: {
      title: 'Importer des sites (CSV)', close: 'Fermer', model: 'Modèle CSV',
      intro: 'Colonnes : nom, puis ville et pays, ou latitude et longitude ; en option adresse, code postal, rayon (km), type (site ou point d’intérêt) et gravité minimale. Le fichier est lu dans votre navigateur : il n’est pas envoyé.',
      file: 'Fichier CSV', loading: 'Lecture en cours…', cities: 'Dictionnaire des villes indisponible : seules les lignes avec coordonnées peuvent être placées.',
      geo: n => `Localiser ${n} adresse(s) en France`, geo_hint: 'Les adresses de ces lignes (pas les noms de sites) seront envoyées au service de géocodage de l’IGN (Géoplateforme).', geo_run: (i, n) => `Adresses : ${i} sur ${n}`,
      geo_ko: 'Service d’adresses indisponible : les positions au centre-ville sont gardées. Réessayez plus tard.',
      errors: { empty: 'Fichier vide.', noname: 'Colonne « nom » absente de la première ligne.', noplace: 'Il manque un lieu : colonne « ville », ou « latitude » et « longitude ».',
        norows: 'Aucune ligne sous les titres de colonnes.', size: 'Fichier trop lourd (2 Mo au plus).', excel: 'Classeur Excel : enregistrez-le d’abord au format « CSV UTF-8 ».' },
      left: n => `${n} ligne(s) au-delà de ${MAX_ROWS} ignorée(s) : faites un second fichier.`, sum: (a, b, c) => `${a} ligne(s) · ${b} cochée(s) · ${c} non importable(s)`,
      h: ['Ligne', 'Nom', 'Lieu retenu', 'Rayon', 'Type', 'Contrôle'], site: 'Site', poi: 'Point d’intérêt', line: n => 'Importer la ligne ' + n,
      st: { ok: 'Prêt', city: 'Centre-ville', choose: 'À choisir', check: 'À vérifier', error: 'Non importable', dup: 'Déjà présent' }, pick: 'Choisir la ville…',
      notes: { radius: v => `rayon hors limites (1 à 500 km) : ${v} km retenus`, type: () => 'type inconnu : site', severity: () => 'gravité illisible (1 à 4) : valeur par défaut',
        sitesev: () => 'gravité ignorée : un site suit tous les risques', noname: () => 'nom vide', country: v => `pays non reconnu : ${v}`, coords: () => 'coordonnées illisibles ou impossibles',
        swapped: () => 'latitude et longitude semblent inversées', elsewhere: v => `les coordonnées tombent dans un autre pays (${v})`, addrcity: () => 'ajoutez la ville et le pays, ou les coordonnées', noplace: () => 'aucun lieu', sea: () => 'point en mer ou en bord de côte',
        nocity: v => `ville non trouvée : ${v} (essayez une grande ville voisine ou des coordonnées)`, addr: () => 'adresse non utilisée', addrnone: () => 'adresse non trouvée', addrweak: () => 'adresse approchante' },
      account: 'Enregistrer aussi ces sites dans mon compte (nécessaire aux alertes par e-mail, Teams, Slack et webhook)', go: n => `Importer ${n} site(s)`,
      done: n => `${n} site(s) importé(s).`, done_acc: n => `${n} site(s) importé(s) et enregistré(s) dans votre compte.`, acc_ko: 'Sites importés dans ce navigateur, mais pas dans votre compte : réessayez depuis « Mon compte ».',
    },
    en: {
      title: 'Import sites (CSV)', close: 'Close', model: 'CSV template',
      intro: 'Columns: name, then city and country, or latitude and longitude; optionally address, postcode, radius (km), type (site or point of interest) and minimum severity. The file is read in your browser: it is not uploaded.',
      file: 'CSV file', loading: 'Reading…', cities: 'City dictionary unavailable: only rows with coordinates can be placed.',
      geo: n => `Locate ${n} address(es) in France`, geo_hint: 'The addresses of these rows (not the site names) will be sent to the geocoding service of IGN, the French mapping agency (Géoplateforme).', geo_run: (i, n) => `Addresses: ${i} of ${n}`,
      geo_ko: 'Address service unavailable: city-centre positions are kept. Try again later.',
      errors: { empty: 'Empty file.', noname: 'No “name” column in the first row.', noplace: 'No place: add a “city” column, or “latitude” and “longitude”.',
        norows: 'No row under the column titles.', size: 'File too large (2 MB at most).', excel: 'Excel workbook: first save it as “CSV UTF-8”.' },
      left: n => `${n} row(s) beyond ${MAX_ROWS} ignored: use a second file.`, sum: (a, b, c) => `${a} row(s) · ${b} ticked · ${c} cannot be imported`,
      h: ['Row', 'Name', 'Place used', 'Radius', 'Type', 'Check'], site: 'Site', poi: 'Point of interest', line: n => 'Import row ' + n,
      st: { ok: 'Ready', city: 'City centre', choose: 'Choose', check: 'To check', error: 'Cannot import', dup: 'Already there' }, pick: 'Choose the city…',
      notes: { radius: v => `radius out of range (1 to 500 km): ${v} km used`, type: () => 'unknown type: site', severity: () => 'unreadable severity (1 to 4): default used',
        sitesev: () => 'severity ignored: a site follows every risk', noname: () => 'empty name', country: v => `unknown country: ${v}`, coords: () => 'unreadable or impossible coordinates',
        swapped: () => 'latitude and longitude look swapped', elsewhere: v => `the coordinates fall in another country (${v})`, addrcity: () => 'add the city and country, or coordinates', noplace: () => 'no place', sea: () => 'point at sea or on the coast',
        nocity: v => `city not found: ${v} (try a large city nearby or coordinates)`, addr: () => 'address not used', addrnone: () => 'address not found', addrweak: () => 'approximate address' },
      account: 'Also save these sites in my account (needed for e-mail, Teams, Slack and webhook alerts)', go: n => `Import ${n} site(s)`,
      done: n => `${n} site(s) imported.`, done_acc: n => `${n} site(s) imported and saved in your account.`, acc_ko: 'Sites imported in this browser, but not in your account: try again from “My account”.',
    },
  };

  /** Ouvre la fenêtre. ctx : {lang, countries, aliases, countryAt, existing(), load(src), account, add(sites), toast}.
      account : null, ou fonction (sites) → promesse d'enregistrement dans le compte. */
  function open(ctx) {
    const t = T[ctx.lang] || T.fr, dlg = document.createElement('dialog');
    let rows = [], left = 0, error = null, busy = '', env = null, geoOk = false, geoErr = false, saveAcc = false;
    dlg.className = 'imp-dlg'; dlg.setAttribute('aria-label', t.title);
    dlg.innerHTML = `<div class="imp-head"><h2>${esc(t.title)}</h2><button type="button" class="btn small" data-x>${esc(t.close)}</button></div>
      <p class="hint">${esc(t.intro)}</p>
      <div class="site-actions"><label class="imp-file">${esc(t.file)} <input type="file" accept=".csv,.txt,text/csv"></label>
        <a class="btn small" download="${ctx.lang === 'en' ? 'angor_sites_template.csv' : 'modele_sites_angor.csv'}" href="data:text/csv;charset=utf-8,${encodeURIComponent('\uFEFF' + (MODEL[ctx.lang] || MODEL.fr).join('\r\n'))}">${esc(t.model)}</a></div>
      <div class="imp-body" aria-live="polite"></div>`;
    document.body.appendChild(dlg);
    const body = dlg.querySelector('.imp-body');
    const prepare = async () => {
      if (env) return;
      await Promise.all([window.VS_VILLES ? null : ctx.load('data/villes.js'), window.VS_LEGAL ? null : ctx.load('data/legal.js')].map(p => Promise.resolve(p).catch(() => {})));
      env = { countries: ctx.countries, aliases: ctx.aliases, countryAt: ctx.countryAt, idx: index((window.VS_VILLES || {}).cities) };
      geoOk = ((window.VS_LEGAL || {}).tiers_techniques || []).some(x => String(x.nom).includes(GEO_NAME));
    };
    const tick = o => { o.on = ready(o) && (o.status === 'ok' || o.status === 'city'); };
    const recheck = () => { markDuplicates(rows, ctx.existing()); rows.forEach(o => { if (!ready(o)) o.on = false; }); };
    function draw() {
      if (error || busy || !rows.length) { body.innerHTML = error ? `<p class="imp-msg">${esc(t.errors[error])}</p>` : `<p class="hint">${esc(busy)}</p>`; return; }
      const on = rows.filter(o => o.on).length, todo = geoOk ? rows.filter(addressable).length : 0;
      const place = o => (o.status === 'choose' ? `<select data-pick="${o.i}"><option value="">${esc(t.pick)}</option>${o.options.map((c, j) => `<option value="${j}">${esc(`${c.name} (${c.iso}) · ${c.lat.toFixed(2)}, ${c.lon.toFixed(2)}`)}</option>`).join('')}</select>`
        : o.lat == null ? '—' : `${o.place ? esc(o.place) + (o.iso ? ` (${esc(o.iso)})` : '') + '<br>' : ''}<span class="imp-xy">${o.lat}, ${o.lon}</span>`);
      body.innerHTML = `${left ? `<p class="imp-msg">${esc(t.left(left))}</p>` : ''}${env.idx.main.size ? '' : `<p class="imp-msg">${esc(t.cities)}</p>`}${geoErr ? `<p class="imp-msg">${esc(t.geo_ko)}</p>` : ''}
        ${todo ? `<div class="imp-geo"><button type="button" class="btn" data-geo>${esc(t.geo(todo))}</button><span class="hint">${esc(t.geo_hint)}</span></div>` : ''}
        <p><strong>${esc(t.sum(rows.length, on, rows.filter(o => !ready(o) && o.status !== 'choose').length))}</strong></p>
        <div class="imp-scroll"><table><thead><tr><th></th>${t.h.map(x => `<th>${esc(x)}</th>`).join('')}</tr></thead><tbody>${rows.map(o => `<tr>
          <td><input type="checkbox" data-on="${o.i}" aria-label="${esc(t.line(o.line))}"${o.on ? ' checked' : ''}${ready(o) ? '' : ' disabled'}></td><td>${o.line}</td><td>${esc(o.name)}</td><td>${place(o)}</td>
          <td>${o.radius_km} km</td><td>${esc(t[o.kind])}</td><td><b class="imp-st ${o.dup ? 'dup' : o.status}">${esc(t.st[o.dup ? 'dup' : o.status])}</b>${o.notes.map(n => `<br>${esc(t.notes[n[0]](n[1]))}`).join('')}</td></tr>`).join('')}</tbody></table></div>
        ${ctx.account ? `<label class="imp-acc"><input type="checkbox" data-acc${saveAcc ? ' checked' : ''}> ${esc(t.account)}</label>` : ''}
        <div class="site-actions"><button type="button" class="btn primary" data-go${on ? '' : ' disabled'}>${esc(t.go(on))}</button></div>`;
    }
    async function read(file) {
      rows = []; error = null; geoErr = false; left = 0;
      if (/\.(xlsx?|ods)$/i.test(file.name)) error = 'excel'; else if (file.size > MAX_BYTES) error = 'size';
      if (error) { draw(); return; }
      busy = t.loading; draw();
      const p = parse(decode(await file.arrayBuffer()));
      await prepare();
      busy = ''; error = p.error; left = p.left;
      rows = p.rows.map((r, i) => Object.assign(locate(r, env), { i }));
      markDuplicates(rows, ctx.existing()); rows.forEach(tick); draw();
    }
    async function runGeo() {
      const list = rows.filter(addressable);
      geoErr = false;
      for (let i = 0; i < list.length && dlg.isConnected; i++) {   // une adresse à la fois : loin sous la limite du service
        busy = t.geo_run(i + 1, list.length); draw();
        try { await geocode(list[i]); tick(list[i]); } catch (e) { geoErr = true; break; }
      }
      busy = ''; recheck(); draw();
    }
    async function save() {
      const sites = rows.filter(o => o.on && ready(o)).map(toSite);
      if (!sites.length) return;
      const acc = saveAcc && ctx.account;
      ctx.add(sites); dlg.close();
      if (!acc) { ctx.toast(t.done(sites.length)); return; }
      try { await acc(sites); ctx.toast(t.done_acc(sites.length)); } catch (e) { ctx.toast(t.acc_ko, 8000); }
    }
    dlg.addEventListener('close', () => dlg.remove());
    dlg.addEventListener('click', ev => {
      if (ev.target.closest('[data-x]')) dlg.close();
      else if (ev.target.closest('[data-geo]')) runGeo();
      else if (ev.target.closest('[data-go]')) save();
    });
    dlg.addEventListener('change', ev => {
      const el = ev.target;
      if (el.type === 'file') { if (el.files[0]) read(el.files[0]).catch(() => { busy = ''; error = 'empty'; draw(); }); return; }
      if (el.dataset.acc !== undefined) { saveAcc = el.checked; return; }
      if (el.dataset.on) rows[+el.dataset.on].on = el.checked;
      else if (el.dataset.pick && el.value !== '') { const o = rows[+el.dataset.pick]; pick(o, o.options[+el.value]); o.on = true; recheck(); }
      draw();
    });
    dlg.showModal();
  }

  window.AngorImport = { open, decode, cells, norm, km, coordsOf, parse, num, countryOf, index, findCity, locate, pick, markDuplicates, ready, toSite, addressable, applyAddress };
})();
