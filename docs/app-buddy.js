/* Angor Intelligence – carte : My travel buddy (v0.229, sorti de app.js).
   Appelé une fois par app.js, qui lui donne « HUB » : ses fonctions et son état. Les noms repris ci-dessous ne changent jamais ;
   ceux écrits « HUB.nom » peuvent changer (état) ou sont définis plus loin dans app.js. */
window.AngorAppBuddy = function (HUB) {
  'use strict';
  const { $, AI_URL, CRISES, EVENTS, MUSLIM, RISK, agTitle, agendaItems, aiCall, allCorridors, allSites, buddyExtras, catLabel, countryAtPoint, countryName,
    countryProps, ensureCalendar, ensureOlderP, esc, evT, flagImg, fmtDay, gngAi, haversine, icon, isOngoing, loc, openEvent, openGng, riskLabel,
    saveCorridor, state, t, trendOf, when } = HUB;

  /* ------------------------------------------------------------------ My travel buddy */
  /* Assistant de voyage : repère le(s) pays et villes de la question, rassemble les données Angor
     (risque, avis MEAE/FCDO/US, incidents, fiche culturelle, santé, prestataires) puis :
     - avec un Worker IA configuré (settings.buddy_url) : réponse rédigée par Claude à partir de ce contexte ;
     - sinon : réponse structurée construite localement à partir des mêmes données (gratuit, hors ligne). */
  const buddy = { log: [], busy: false, loaded: null };
  const norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’']/g, ' ');
  function loadScript(src) {
    if (window.AngorVault) return window.AngorVault.script(src).catch(() => {});   // données réservées : coffre Supabase
    return new Promise(res => { const s = document.createElement('script'); s.src = src; s.onload = s.onerror = () => res(); document.head.appendChild(s); });
  }
  function ensureBuddyData() {
    if (!buddy.loaded) buddy.loaded = Promise.all(['data/guides.js', 'data/practical.js', 'data/providers.js', 'data/cities.js']
      .filter(src => !document.querySelector(`script[src="${src}"]`) && !(window.AngorVault && window.AngorVault.loaded(src))).map(loadScript)).then(buildIndex);
    return buddy.loaded;
  }
  const ALIASES = { usa: 'US', 'etats unis': 'US', amerique: 'US', uk: 'GB', angleterre: 'GB', 'grande bretagne': 'GB', rdc: 'CD', 'congo kinshasa': 'CD',
    'congo brazzaville': 'CG', 'cote d ivoire': 'CI', 'ivory coast': 'CI', birmanie: 'MM', burma: 'MM', emirats: 'AE', dubai: 'AE', 'hong kong': 'HK',
    'coree du sud': 'KR', 'coree du nord': 'KP', russie: 'RU', turquie: 'TR', turkiye: 'TR', holland: 'NL', hollande: 'NL', palestine: 'PS', gaza: 'PS' };
  let NAME_INDEX = [], CITY_INDEX = [];
  function buildIndex() {
    NAME_INDEX = [];
    Object.values(countryProps).forEach(p => [p.name_fr, p.name_en].forEach(n => { if (n && n.length > 3) NAME_INDEX.push([norm(n), p.iso2]); }));
    Object.entries(ALIASES).forEach(([k, v]) => NAME_INDEX.push([k, v]));
    NAME_INDEX.sort((a, b) => b[0].length - a[0].length);
    CITY_INDEX = ((window.VS_CITIES || {}).cities || []).filter(c => c[0].length >= 4).map(c => ({ key: norm(c[0]), name: c[0], iso: c[1], lat: c[2], lon: c[3] }));
  }
  const wordIn = (hay, w) => new RegExp(`(^|[^a-z])${w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}([^a-z]|$)`).test(hay);
  function detect(q) {
    const h = ' ' + norm(q) + ' ';
    const isos = [], cities = [];
    NAME_INDEX.forEach(([n, iso]) => { if (!isos.includes(iso) && wordIn(h, n)) isos.push(iso); });
    for (const c of CITY_INDEX) {
      if (cities.length >= 3) break;
      if (wordIn(h, c.key) && !cities.some(x => x.key === c.key)) { cities.push(c); if (!isos.includes(c.iso)) isos.push(c.iso); }
    }
    if (!isos.length && state.drawer && state.drawer.kind === 'country') isos.push(state.drawer.id);
    return { isos: isos.slice(0, 2), cities };
  }
  const INTENTS = {
    health: /vaccin|sante|health|paludisme|malaria|medecin|docteur|hopita|hospital|maladie|disease|medic|pharma|eau potable|moustique/,
    dress: /tenue|vetement|porter|habill|dress|wear|clothes|voile|foulard/,
    culture: /culture|geste|salu|poignee|greet|affaire|business|cadeau|gift|religion|ramadan|coutume|custom|etiquette|interdit|alcool|photo/,
    women: /femme|woman|women|voyageuse|female/,
    route: /trajet|route|itinera|aller de|entre .* et|voiture|convoi|transport|deplac|axe|road|drive|between|transfer|aeroport|airport/,
    emergency: /urgence|emergency|police|ambulance|numero|number|pompier/,
    security: /securi|risque|risk|danger|safe|sur\b|menace|threat|terror|enlev|kidnap|attentat|situation|manif|protest/,
    providers: /prestataire|protection rapprochee|garde du corps|bodyguard|escort|evacuation|provider|securite privee/,
    telecom: /telephone|sim|reseau|internet|4g|satellite|phone|prise|plug|voltage/,
    agenda: /ferie|holiday|election|vote|scrutin|referendum|ramadan|aid |eid|fete|agenda|calendrier|calendar|greve|strike/,
    upcoming: /a venir|prochain|prevu|annonce|upcoming|next|this week|cette semaine|demain|tomorrow|week-end|weekend/,
    mysites: /mes sites|nos sites|mon site|notre site|mes trajets|nos trajets|my sites|our sites|my site|my routes|nos bureaux|mes bureaux/,
  };
  const intentsOf = q => Object.entries(INTENTS).filter(([, re]) => re.test(norm(q))).map(([k]) => k);
  function kmToSegment(p, a, b) {
    let best = Infinity;
    for (let i = 0; i <= 20; i++) { const f = i / 20; best = Math.min(best, haversine(p.lat, p.lon, a.lat + (b.lat - a.lat) * f, a.lon + (b.lon - a.lon) * f)); }
    return best;
  }
  const REGION_OF = p => !p ? '' : p.region === 'Western Asia' ? 'Moyen-Orient'
    : ({ Africa: 'Afrique', Europe: 'Europe', Asia: 'Asie', 'North America': 'Amériques', 'South America': 'Amériques', Oceania: 'Océanie' }[p.continent] || '');
  /* v0.76 – réponses personnalisées sans donnée nominative : les sites, trajets et points d'intérêt de l'utilisateur
     partent vers le relais IA sous des repères anonymes (SITE A, SITE B…) situés par la ville la plus proche ; la
     correspondance repère → nom n'est affichée que sur l'écran de l'utilisateur, sous la réponse. */
  const SITE_LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
  const buddyPlaces = () => allSites().concat(allCorridors()).map((s, i) => ({ s, label: 'SITE ' + (SITE_LETTERS.at(i) || i + 1),
    lat: s.points ? s.points[0][0] : s.lat, lon: s.points ? s.points[0][1] : s.lon }));
  function placeIso(p) { return p.s.country || (p.lat != null ? countryAtPoint(p.lat, p.lon) : null); }
  function nearestCity(lat, lon) {
    let best = null, bd = 60;
    for (const c of CITY_INDEX) { const d = Math.abs(c.lat - lat) < 1 && Math.abs(c.lon - lon) < 1.5 ? haversine(lat, lon, c.lat, c.lon) : 999; if (d < bd) { bd = d; best = c.name; } }
    return best;
  }
  function sitesIn(iso) {
    const since = Date.now() - 7 * 864e5;
    return buddyPlaces().filter(p => placeIso(p) === iso).map(p => {
      const hits = EVENTS.filter(e => e._t >= since && Date.parse(e.date) <= Date.now() && !e._false && (e._near || []).some(n => n.site.key === p.s.key))
        .sort((a, b) => b.severity - a.severity || b._t - a._t);
      const kind = p.s.kind === 'corridor' ? 'trajet' : p.s.kind === 'poi' ? 'point d\'intérêt' : 'site';
      return { ...p, kind, city: p.lat != null ? nearestCity(p.lat, p.lon) : null, hits,
        km: e => ((e._near || []).find(n => n.site.key === p.s.key) || {}).d };
    });
  }
  const upcomingIn = iso => EVENTS.filter(e => e.country === iso && Date.parse(e.date) > Date.now() && !e._false)
    .sort((a, b) => Date.parse(a.date) - Date.parse(b.date)).slice(0, 8);
  // Conduite à tenir générale, par famille d'incident (réponse sans IA ; l'IA s'appuie sur le contexte complet)
  const WTD = {
    violence: { fr: ['Éloignez-vous de la zone et mettez-vous à l\'abri.', 'Suivez les consignes des autorités et de votre employeur.', 'Signalez-vous à vos proches et à votre responsable sûreté.', 'Évitez les rassemblements ; ne relayez pas de rumeurs.'],
      en: ['Move away from the area and take shelter.', 'Follow instructions from the authorities and your employer.', 'Check in with family and your security manager.', 'Avoid crowds; do not relay rumours.'] },
    unrest: { fr: ['Évitez les rassemblements et les axes concernés.', 'Prévoyez un itinéraire de repli et des horaires décalés.', 'Suivez les médias locaux et les messages de l\'ambassade.', 'Gardez sur vous papiers et téléphone chargé.'],
      en: ['Avoid gatherings and the affected roads.', 'Plan an alternative route and adjust timings.', 'Follow local media and embassy messages.', 'Keep documents and a charged phone with you.'] },
    crime: { fr: ['Évitez le secteur, surtout de nuit.', 'Ne résistez pas en cas d\'agression.', 'Privilégiez des transports sûrs (chauffeur connu, VTC reconnu).', 'Signalez tout incident à la police et à votre employeur.'],
      en: ['Avoid the area, especially at night.', 'Do not resist if attacked.', 'Use safe transport (known driver, reputable ride-hailing).', 'Report any incident to the police and your employer.'] },
    weather: { fr: ['Suivez les consignes de vigilance des autorités.', 'Limitez les déplacements ; ne vous engagez jamais sur une route inondée.', 'Prévoyez eau, lampe et batterie de secours.', 'Vérifiez l\'état des vols et des routes avant de partir.'],
      en: ['Follow the authorities\' warning instructions.', 'Limit travel; never drive onto a flooded road.', 'Keep water, a torch and a power bank.', 'Check flights and roads before leaving.'] },
    quake: { fr: ['Attendez-vous à des répliques ; éloignez-vous des bâtiments endommagés.', 'Suivez les consignes des secours.', 'Signalez-vous à vos proches et à votre employeur.'],
      en: ['Expect aftershocks; stay away from damaged buildings.', 'Follow the rescue services\' instructions.', 'Check in with family and your employer.'] },
    health: { fr: ['Respectez les mesures sanitaires locales.', 'Consultez un médecin du voyage et vérifiez vos vaccinations.', 'Évitez les zones de foyer signalées.'],
      en: ['Follow local health measures.', 'See a travel doctor and check your vaccinations.', 'Avoid reported outbreak areas.'] },
    other: { fr: ['Évitez la zone touchée et suivez les consignes des autorités.', 'Prévoyez des moyens de communication de secours.', 'Reportez les déplacements non essentiels si les transports sont touchés.'],
      en: ['Avoid the affected area and follow the authorities\' instructions.', 'Have backup means of communication.', 'Postpone non-essential travel if transport is affected.'] },
  };
  const wtdFamily = c => ['armed_conflict', 'attack', 'terrorism'].includes(c) ? 'violence' : ['unrest', 'political'].includes(c) ? 'unrest' : c === 'crime' ? 'crime'
    : ['storm', 'cyclone', 'flood', 'landslide', 'extreme_temp', 'wildfire', 'volcano', 'drought'].includes(c) ? 'weather' : c === 'earthquake' ? 'quake' : c === 'health' ? 'health' : 'other';
  /** Données Angor utiles à la question, pour un pays (et éventuellement un trajet entre deux villes). */
  function collect(iso, det, intents) {
    const r = RISK[iso] || {}, adv = r.advisories || {};
    const g = ((window.VS_GUIDES || {}).countries || {})[iso] || {};
    const pr = ((window.VS_PRACTICAL || {}).countries || {})[iso] || {};
    const prov = (window.VS_PROVIDERS || {}).providers || [];
    const local = ((window.VS_PROVIDERS || {}).local || {})[iso] || [];
    const cities = det.cities.filter(c => c.iso === iso);
    const since = Date.now() - 30 * 864e5;
    let evs = EVENTS.filter(e => !e.hist && e.country === iso && e._t >= since);
    let corridor = null;
    if (cities.length >= 2) {
      corridor = { from: cities[0].name, to: cities[1].name, km: Math.round(haversine(cities[0].lat, cities[0].lon, cities[1].lat, cities[1].lon)) };
      evs = evs.filter(e => kmToSegment(e, cities[0], cities[1]) <= 60);
    } else if (cities.length === 1) {
      evs = evs.filter(e => haversine(e.lat, e.lon, cities[0].lat, cities[0].lon) <= 100);
    }
    evs.sort((a, b) => b.severity - a.severity || b._t - a._t);
    const region = REGION_OF(countryProps[iso]);
    const provs = local.concat(prov.filter(p => !region || p.regions.includes(region)))
      .filter(p => !intents.includes('route') || p.services.some(s => ['ts', 'cp', 'ev'].includes(s))).slice(0, 5);
    const hospitals = (pr.hospitals || []).filter(h => !cities.length || cities.some(c => norm(h.city).includes(c.key))).concat(pr.hospitals || [])
      .filter((h, i, a) => a.findIndex(x => x.name === h.name) === i).slice(0, 5);
    return { iso, name: countryName(iso), level: r.level, levelLabel: r.level ? riskLabel(r.level) : '', adv, guide: g, practical: pr,
      hospitals, events: evs.slice(0, 8), nEvents: evs.length, corridor, cities, provs, ongoing: EVENTS.some(e => e.country === iso && isOngoing(e)),
      sites: sitesIn(iso), upcoming: upcomingIn(iso), transport: r.transport || [] };
  }
  function contextText(c) {
    const L = [];
    L.push(`PAYS: ${c.name} (${c.iso}) — niveau de risque Angor ${c.level || '?'}/5 (${c.levelLabel})${c.ongoing ? ' — crise/alerte en cours' : ''}`);
    Object.entries(c.adv).forEach(([src, a]) => {
      L.push(`AVIS ${src}: niveau ${a.level}/${a.scale || 4} — ${a.label || ''}${a.updated ? ' (maj ' + a.updated + ')' : ''}`);
      (a.excerpt || []).forEach(x => L.push(`  [${src} sécurité] ${x}`));
      (a.health || []).forEach(x => L.push(`  [${src} santé] ${x}`));
    });
    (c.transport || []).slice(0, 6).forEach(i => L.push(`AVIS ${i.kind === 'air' ? 'ESPACE AÉRIEN' : 'MARITIME'} ${i.source || ''}: ${[i.ref, i.title].filter(Boolean).join(' – ')}`
      + `${(i.regions || []).length ? ' — zones ' + i.regions.map(z => z.fr || z.en).join(', ') : ''}${i.until ? ' — jusqu\'au ' + i.until : ''}`));
    if (c.sites && c.sites.length) {
      L.push(`SITES DE L'UTILISATEUR DANS CE PAYS (${c.sites.length}) — repères anonymes, à reprendre tels quels (ex. « SITE A ») et à citer [Vos sites] :`);
      c.sites.forEach(x => L.push(`  ${x.label} — ${x.kind}${x.city ? ' près de ' + x.city : ''}, rayon ${x.s.radius_km || 50} km : ${x.hits.length} incident(s) sur 7 j`
        + (x.hits.length ? ` ; le plus grave : ${new Date(x.hits[0].date).toISOString().slice(0, 10)} ${catLabel(x.hits[0].category)} gravité ${x.hits[0].severity}/4 à ${Math.round(x.km(x.hits[0]) || 0)} km — ${x.hits[0].title}` : '')));
    }
    if (c.upcoming && c.upcoming.length) {
      L.push('À VENIR (annonces, vigilances et prévisions datées) — cite [À venir] :');
      c.upcoming.forEach(e => L.push(`  - ${new Date(e.date).toISOString().slice(0, 16).replace('T', ' ')} UTC ${catLabel(e.category)} gravité ${e.severity}/4 à ${e.place || '?'} : ${e.title}`));
    }
    if (c.corridor) L.push(`TRAJET: ${c.corridor.from} → ${c.corridor.to}, ~${c.corridor.km} km à vol d'oiseau`);
    L.push(`INCIDENTS ANGOR 30 J (${c.corridor ? 'corridor ±60 km' : c.cities.length ? 'rayon 100 km' : 'pays'}): ${c.nEvents}`);
    c.events.forEach(e => L.push(`  - ${new Date(e.date).toISOString().slice(0, 10)} ${catLabel(e.category)} gravité ${e.severity}/4 à ${e.place || '?'} : ${e.title}${e.confidence === 'low' ? ' (non vérifié)' : ''}`));
    Object.entries(c.guide).forEach(([k, v]) => L.push(`FICHE ${k.toUpperCase()}: ${(v || []).join(' | ')}`));
    const p = c.practical;
    if (p.emergency) L.push(`URGENCES: ${(p.emergency || []).join(', ')} ; indicatif ${(p.calling_code || []).join(', ')} ; prises ${(p.plugs || []).join(', ')} ; tension ${(p.voltage || []).join('/')} V ; opérateurs ${(p.operators || []).join(', ')}`);
    c.hospitals.forEach(h => L.push(`HÔPITAL: ${h.name} (${h.city || '?'})${h.beds ? ', ' + h.beds + ' lits' : ''}${h.web ? ', ' + h.web : ''}`));
    c.provs.forEach(pv => L.push(`PRESTATAIRE: ${pv.name} — ${(pv.services || []).join(',')} — ${pv.web || ''}`));
    const tr = trendOf(c.iso); if (tr) L.push(`TENDANCE DU RISQUE (7 j): ${{ up: 'en hausse', down: 'en baisse', flat: 'stable' }[tr.kind]} (stabilité ${tr.p.value}/100, variation ${tr.d7} en 7 j)`);
    CRISES.filter(x => x.country === c.iso && x.status === 'active').slice(0, 3).forEach(x => L.push(`CRISE EN COURS: ${x.title} — ${x.n} incidents depuis ${x.start.slice(0, 10)}, tendance ${x.trend} — ${x.summary_fr}`));
    const today = new Date().toISOString().slice(0, 10), end = new Date(Date.now() + 120 * 864e5).toISOString().slice(0, 10);
    agendaItems(today, end, new Set([c.iso])).filter(e => e.iso === c.iso || (e.type === 'religious' && MUSLIM.has(c.iso))).slice(0, 10)
      .forEach(e => L.push(`AGENDA: ${e.d}${e.e ? '→' + e.e : ''} ${e.type} — ${e.t_fr}${e.prec && e.prec !== 'day' ? ' (date approximative)' : ''}`));
    return L.join('\n');
  }
  const li = xs => `<ul>${xs.filter(Boolean).map(x => `<li>${x}</li>`).join('')}</ul>`;
  function routeAdvice(level) {
    const fr = state.lang === 'fr';
    if (level >= 4) return fr ? ['Privilégier un vol intérieur plutôt que la route lorsque c\'est possible.', 'Si la route est indispensable : chauffeur local expérimenté, deux véhicules (convoi), escorte ou prestataire de transport sécurisé.',
      'Rouler uniquement de jour (départ après le lever du soleil, arrivée avant la nuit), sans arrêt non planifié ; varier horaires et itinéraires.',
      'Points de contact (check-in) toutes les 1 à 2 h avec un correspondant, téléphone satellite, trousse de secours et plan d\'évacuation.', 'Se renseigner la veille sur les barrages, manifestations et incidents le long de l\'axe.']
      : ['Prefer a domestic flight over road travel where possible.', 'If road travel is essential: experienced local driver, two vehicles (convoy), escort or secure-transport provider.', 'Daylight only, no unplanned stops; vary times and routes.', 'Check-ins every 1–2 h, satellite phone, first-aid kit and evacuation plan.', 'Check checkpoints, protests and incidents along the route the day before.'];
    if (level === 3) return fr ? ['Véhicule avec chauffeur de confiance (société recommandée par l\'hôtel ou l\'entreprise), pas de taxi hélé dans la rue.', 'Éviter la route de nuit ; prévoir un itinéraire de repli et informer un contact de l\'heure d\'arrivée.', 'Vérifier l\'actualité locale (manifestations, barrages) avant le départ.']
      : ['Vehicle with a trusted driver (hotel/company-recommended), no street-hailed taxis.', 'Avoid night driving; plan an alternative route and share your ETA.', 'Check local news (protests, roadblocks) before departure.'];
    return fr ? ['Précautions usuelles : transports officiels ou VTC reconnus, vigilance aux vols dans les gares et aéroports.', 'Garder sur soi les numéros d\'urgence et une copie des documents.']
      : ['Usual precautions: official transport or reputable ride-hailing, watch for theft at stations and airports.', 'Keep emergency numbers and document copies with you.'];
  }
  function localAnswer(q, det, intents) {
    const fr = state.lang === 'fr';
    if (!det.isos.length) return fr ? `<p>Je n'ai pas reconnu de pays ou de ville dans votre question. Précisez la destination (ex. « Quelle tenue porter en Indonésie ? »), ou ouvrez d'abord la fiche d'un pays.</p>`
      : `<p>I could not recognise a country or city. Please name the destination, or open a country card first.</p>`;
    const out = [];
    const all = intents.length ? intents : ['security', 'culture', 'emergency'];
    det.isos.forEach(iso => {
      const c = collect(iso, det, all);
      const g = c.guide, p = c.practical, meae = c.adv['MEAE (France)'];
      const parts = [`<h4>${flagImg(iso)}${esc(c.name)} — ${t('risk_level')} ${c.level || '?'} · ${esc(c.levelLabel)}</h4>`];
      if (all.includes('security') || all.includes('route')) {
        parts.push(li(Object.entries(c.adv).map(([s, a]) => `<strong>${esc(s)}</strong> : ${esc(loc(a.label))}`)));
        if (meae && (meae.excerpt || []).length) parts.push(`<blockquote>${meae.excerpt.slice(0, 3).map(x => `« ${esc(loc(x))} »`).join('<br>')}</blockquote>`);
      }
      if (all.includes('route')) {
        if (c.corridor) parts.push(`<p><strong>${esc(c.corridor.from)} → ${esc(c.corridor.to)}</strong> (~${c.corridor.km} km ${fr ? 'à vol d\'oiseau' : 'as the crow flies'})</p>`);
        parts.push(`<p><strong>${fr ? 'Recommandations' : 'Recommendations'}</strong></p>` + li(routeAdvice(c.level || 2).map(esc)));
      }
      if (all.includes('security') || all.includes('route')) {
        parts.push(`<p><strong>${fr ? 'Incidents récents' : 'Recent incidents'} (30 ${fr ? 'j' : 'd'}${c.corridor ? (fr ? ', le long de l\'axe' : ', along the route') : ''}) : ${c.nEvents}</strong></p>`
          + li(c.events.slice(0, 5).map(e => `<a href="#" data-buddy-event="${esc(e.id)}">${esc(evT(e))}</a> <span class="muted">— ${esc(loc(e.place))}, ${esc(when(e))}</span>`)));
      }
      if (all.includes('dress') || all.includes('women')) parts.push(`<p><strong>${fr ? 'Tenue' : 'Dress'}</strong></p>` + li((g.tenue || []).map(x => esc(loc(x)))));
      if (all.includes('women')) parts.push(`<p><strong>${fr ? 'Voyageuses' : 'Women travellers'}</strong></p>` + li((g.voyageuses || []).map(x => esc(loc(x)))));
      if (all.includes('culture')) ['religion', 'gestes', 'salutations', 'affaires', 'interdits'].forEach(k => {
        if ((g[k] || []).length && (intents.length === 0 || new RegExp({ religion: 'religion|ramadan', gestes: 'geste', salutations: 'salu|greet|poignee', affaires: 'affaire|business|cadeau|gift', interdits: 'interdit|alcool|photo|loi' }[k]).test(norm(q)) || !/religion|ramadan|geste|salu|greet|affaire|business|cadeau|gift|interdit|alcool|photo/.test(norm(q))))
          parts.push(`<p><strong>${esc({ religion: 'Religion', gestes: fr ? 'Gestes à éviter' : 'Gestures', salutations: fr ? 'Salutations' : 'Greetings', affaires: fr ? 'Affaires' : 'Business', interdits: fr ? 'Interdits' : 'Red lines' }[k])}</strong></p>` + li(g[k].map(esc)));
      });
      if (all.includes('health')) {
        const h = (meae && meae.health) || [];
        parts.push(`<p><strong>${fr ? 'Santé' : 'Health'}</strong></p>` + li([
          ...h.slice(0, 4).map(x => `« ${esc(x)} » <span class="muted">(MEAE)</span>`),
          h.length ? '' : esc(fr ? 'Vaccins : consultez un centre de vaccinations internationales 4 à 6 semaines avant le départ (vaccins recommandés ou obligatoires selon la destination, prévention du paludisme).' : 'Vaccines: see a travel clinic 4–6 weeks before departure.'),
          ...c.hospitals.slice(0, 3).map(x => `${esc(x.name)}${x.city ? ' (' + esc(x.city) + ')' : ''}`)]));
      }
      if (all.includes('emergency') || all.includes('health')) parts.push(`<p><strong>${fr ? 'Urgences' : 'Emergency'}</strong> : ${esc((p.emergency || []).join(' · ') || '—')} · ${fr ? 'indicatif' : 'code'} ${esc((p.calling_code || []).join(', ') || '—')}</p>`);
      if (c.sites.length && (all.includes('mysites') || all.includes('security') || all.includes('upcoming'))) {
        parts.push(`<p><strong>${fr ? 'Vos sites dans ce pays' : 'Your sites in this country'}</strong></p>` + li(c.sites.map(x => `${esc(x.s.name || x.label)} — ${x.hits.length
          ? (fr ? `${x.hits.length} incident(s) en 7 j, le plus grave : ` : `${x.hits.length} incident(s) in 7 d, most serious: `) + `<a href="#" data-buddy-event="${esc(x.hits[0].id)}">${esc(x.hits[0].title)}</a>`
          : esc(fr ? 'rien de signalé en 7 j' : 'nothing reported in 7 d')}`)));
      }
      if (all.includes('upcoming') && c.upcoming.length) parts.push(`<p><strong>${fr ? 'À venir (annonces et vigilances)' : 'Coming up (announcements and warnings)'}</strong></p>`
        + li(c.upcoming.map(e => `${esc(fmtDay(e.date.slice(0, 10)))} — <a href="#" data-buddy-event="${esc(e.id)}">${esc(evT(e))}</a>`)));
      if (all.includes('agenda') || all.includes('upcoming')) {
        const today = new Date().toISOString().slice(0, 10), end = new Date(Date.now() + 120 * 864e5).toISOString().slice(0, 10);
        const items = agendaItems(today, end, new Set([iso])).filter(e => e.iso === iso || (e.type === 'religious' && MUSLIM.has(iso))).slice(0, 10);
        parts.push(`<p><strong>${fr ? 'Agenda (4 prochains mois)' : 'Agenda (next 4 months)'}</strong></p>` + (items.length ? li(items.map(e => `${e.prec === 'year' ? esc(e.d.slice(0, 4)) + ` (${fr ? 'date à préciser' : 'date tbc'})` : esc(fmtDay(e.d))} — ${esc(agTitle(e))}${e.type === 'religious' ? ` <span class="muted">(${fr ? 'date indicative' : 'indicative date'})</span>` : ''}`)) : `<p class="muted">${esc(t('no_upcoming'))}</p>`));
      }
      if (all.includes('telecom')) parts.push(`<p><strong>${fr ? 'Télécoms' : 'Telecoms'}</strong> : ${esc((p.operators || []).join(', ') || '—')} · ${fr ? 'prises' : 'plugs'} ${esc((p.plugs || []).join(', ') || '—')} · ${esc((p.voltage || []).join('/'))} V</p>`);
      if (all.includes('providers') || (all.includes('route') && (c.level || 0) >= 3)) parts.push(`<p><strong>${fr ? 'Prestataires (sécurité / évacuation)' : 'Providers (security / evacuation)'}</strong></p>` + li(c.provs.map(pv => `<a href="${esc(pv.web)}" target="_blank" rel="noopener">${esc(pv.name)}</a>`)));
      parts.push(`<p class="muted"><a href="report.html#${iso}" target="_blank" rel="noopener">${fr ? 'Rapport pays complet (PDF)' : 'Full country report (PDF)'}</a> · <a href="brief.html#${iso}${(cc => cc ? '|' + encodeURIComponent(cc.name) : '')((det.cities || []).find(x => x.iso === iso))}" target="_blank" rel="noopener">${fr ? 'Préparer un brief de mission' : 'Prepare a mission brief'}</a></p>`);
      out.push(parts.join(''));
    });
    return out.join('<hr>') + buddyExtras(det, intents) + `<p class="muted">${fr ? 'Réponse construite à partir des données Angor (avis officiels, incidents, fiches) — à vérifier avant décision.' : 'Answer built from Angor data — verify before deciding.'}</p>`;
  }
  /** « Que faire ? » sur un événement grave : l'événement en tête du contexte, avec sa distance aux sites (repères). */
  function focusText(e) {
    const L = [`ÉVÉNEMENT EN QUESTION (l'utilisateur demande la conduite à tenir) : ${new Date(e.date).toISOString().slice(0, 16).replace('T', ' ')} UTC — ${catLabel(e.category)}, gravité ${e.severity}/4, ${e.place || countryName(e.country) || '?'} (${e.country || '?'}) — ${e.title}`];
    const sum = e.summary_fr || (e.summary && !/^(Auto-detected|Detected in)/.test(e.summary) ? e.summary : '');
    if (sum) L.push(`  Résumé : ${String(sum).slice(0, 400)}`);
    L.push(`  Sources : ${(e.sources || []).length || 1} · cote ${e.admiralty || '?'}${e.verified ? ' · validé par l\'analyste' : ''}${isOngoing(e) ? ' · en cours' : ''}`);
    const places = buddyPlaces(), near = (e._near || []).map(n => { const p = places.find(x => x.s.key === n.site.key); return p ? `${p.label} à ${Math.round(n.d)} km` : ''; }).filter(Boolean);
    L.push(near.length ? `  Sites de l'utilisateur concernés : ${near.join(', ')}` : '  Aucun site de l\'utilisateur dans le rayon.');
    L.push('Réponds par une conduite à tenir courte et concrète (5 points au plus) : maintenant, dans les 24 h, à qui en parler ; puis ce qu\'il faut surveiller.');
    return L.join('\n');
  }
  function wtdLocal(e) {
    const fr = state.lang === 'fr', w = WTD[wtdFamily(e.category)][fr ? 'fr' : 'en'];
    const near = (e._near || []).slice(0, 3).map(n => `${esc(n.site.name)} (${Math.round(n.d)} km)`).join(', ');
    return `<h4>${esc(fr ? 'Que faire ?' : 'What to do?')} — ${esc(evT(e))}</h4>${near ? `<p>${esc(fr ? 'Vos sites concernés : ' : 'Your sites affected: ')}${near}</p>` : ''}${li(w.map(esc))}`
      + `<p class="muted">${esc(fr ? 'Conduite générale, à adapter aux consignes des autorités et de votre employeur.' : 'General guidance, to adapt to instructions from the authorities and your employer.')}</p><hr>`;
  }
  /** Sous une réponse IA : la correspondance des repères cités (SITE A…) avec les vrais noms, visible ici seulement. */
  function siteLegend(answer) {
    const cited = [...new Set((String(answer).match(/\bSITE ([A-Z])\b/g) || []))];
    if (!cited.length) return '';
    const places = buddyPlaces(), rows = cited.map(c => { const p = places.find(x => x.label === c); return p ? `${esc(c)} = ${esc(p.s.name || '?')}` : ''; }).filter(Boolean);
    return rows.length ? `<p class="muted">${esc(t('buddy_legend'))} ${rows.join(' · ')}</p>` : '';
  }
  function mdToHtml(md) {
    let h = esc(md).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/^#{1,4} (.+)$/gm, '<h4>$1</h4>');
    h = h.replace(/(?:^|\n)((?:[-•] .+(?:\n|$))+)/g, (m, block) => `\n<ul>${block.trim().split('\n').map(l => `<li>${l.replace(/^[-•] /, '')}</li>`).join('')}</ul>\n`);
    return h.split(/\n{2,}/).map(p => /^\s*<(ul|h4)/.test(p) ? p : `<p>${p.replace(/\n/g, '<br>')}</p>`).join('');
  }
  async function ask(q) {
    await ensureBuddyData();
    await ensureOlderP();
    await new Promise(r => ensureCalendar(r));
    const det = detect(q), intents = intentsOf(q), focus = buddy.focus; buddy.focus = null;
    if (focus && focus.country && !det.isos.includes(focus.country)) det.isos.unshift(focus.country);
    if (!det.isos.length && intents.includes('mysites')) {   // « mes sites » : les pays où l'utilisateur a le plus de sites
      const n = {}; buddyPlaces().forEach(p => { const iso = placeIso(p); if (iso) n[iso] = (n[iso] || 0) + 1; });
      det.isos.push(...Object.entries(n).sort((a, b) => b[1] - a[1]).slice(0, 2).map(x => x[0]));
    }
    det.isos = det.isos.slice(0, 2);
    if (det.isos.length) buddy.lastIso = det.isos[0];
    if (!AI_URL || !det.isos.length) return { html: (focus ? wtdLocal(focus) : '') + localAnswer(q, det, intents), mode: 'local' };
    const ctx = ((focus ? focusText(focus) + '\n\n' : '') + det.isos.map(iso => contextText(collect(iso, det, intents.length ? intents : ['security']))).join('\n\n')).slice(0, 14000);
    try {
      const answer = await aiCall('buddy', q, ctx, buddy.log.slice(-4).map(m => ({ role: m.role, content: m.text.slice(0, 1500) })));
      return { html: mdToHtml(answer) + siteLegend(answer) + buddyExtras(det, intents), mode: 'ai', text: answer };
    } catch (e) {
      return { html: `<p class="muted">${t('buddy_ai_down')}</p>` + (focus ? wtdLocal(focus) : '') + localAnswer(q, det, intents), mode: 'local' };
    }
  }
  function renderBuddy() {
    const log = $('#buddy-log');
    if (!log) return;
    log.innerHTML = buddy.log.length ? buddy.log.map(m => m.role === 'user'
      ? `<div class="bmsg me">${esc(m.text)}</div>`
      : `<div class="bmsg bot">${m.html}${m.mode ? `<div class="bmode">${esc(t('buddy_mode_' + m.mode))}</div>` : ''}</div>`).join('')
      + (buddy.busy ? `<div class="bmsg bot typing">${esc(t('buddy_thinking'))}</div>` : '')
      : `<div class="bmsg bot">${esc(t('buddy_hello'))}</div>`;
    log.scrollTop = log.scrollHeight;
    $('#buddy-suggest').innerHTML = buddy.log.length ? '' : t('buddy_examples').map(x => `<button type="button" class="chip">${esc(x)}</button>`).join('');
    $('#buddy-mode').textContent = AI_URL ? t('buddy_ai_on') : t('buddy_ai_off');
  }
  async function sendBuddy(q) {
    q = (q || '').trim();
    if (!q || buddy.busy) return;
    buddy.log.push({ role: 'user', text: q }); buddy.busy = true; renderBuddy();
    const a = await ask(q);
    buddy.busy = false;
    buddy.log.push({ role: 'assistant', html: a.html, text: a.text || '', mode: a.mode });
    renderBuddy();
  }
  function bindBuddy() {
    $('#buddy-form').addEventListener('submit', ev => { ev.preventDefault(); const v = $('#buddy-input').value; $('#buddy-input').value = ''; sendBuddy(v); });
    $('#buddy-input').addEventListener('keydown', ev => { if (ev.key === 'Enter' && !ev.shiftKey) { ev.preventDefault(); $('#buddy-form').requestSubmit(); } });
    $('#buddy-suggest').addEventListener('click', ev => { const b = ev.target.closest('.chip'); if (b) sendBuddy(b.textContent); });
    $('#buddy-log').addEventListener('click', ev => {
      const a = ev.target.closest('[data-buddy-event]'); if (a) { ev.preventDefault(); openEvent(a.dataset.buddyEvent); return; }
      const cor = ev.target.closest('[data-buddy-corridor]'); if (cor) { const c = JSON.parse(cor.dataset.buddyCorridor); saveCorridor({ ...c, buffer_km: 25, min_severity: 1 }); return; }
      const g = ev.target.closest('[data-gng-start]'); if (g) { openGng(g.dataset.gngStart, g.dataset.gngCity || ''); return; }
      const ai = ev.target.closest('[data-gng-ai]'); if (ai) { ai.disabled = true; gngAi(JSON.parse(ai.dataset.gngAi)); }
    });
    $('#buddy-clear').addEventListener('click', () => { buddy.log = []; renderBuddy(); });
    // v0.67 : bulle de discussion en bas à droite de la carte, ouverte depuis n'importe quel espace
    $('#buddy-fab').innerHTML = icon('message-circle', 22) + `<span>${esc(t('tab_buddy'))}</span>`;
    $('#buddy-fab').title = t('tab_buddy');
    $('#buddy-close').innerHTML = icon('x', 18); $('#buddy-close').setAttribute('aria-label', t('close'));
    $('#buddy-fab').addEventListener('click', () => toggleBuddy());
    $('#buddy-close').addEventListener('click', () => toggleBuddy(false));
    document.addEventListener('keydown', ev => { if (ev.key === 'Escape' && !$('#buddy-pop').hidden) toggleBuddy(false); });
    if (state.buddyOpen) toggleBuddy(true);
  }
  function toggleBuddy(on) {
    const pop = $('#buddy-pop'), open = on == null ? pop.hidden : on;
    pop.hidden = !open; $('#buddy-fab').setAttribute('aria-expanded', String(open)); $('#buddy-fab').classList.toggle('on', open);
    $('#app').classList.toggle('buddy-open', open);
    if (open) { renderBuddy(); ensureBuddyData(); setTimeout(() => $('#buddy-input').focus(), 50); }
  }

  return { ALIASES, get CITY_INDEX() { return CITY_INDEX; }, set CITY_INDEX(v) { CITY_INDEX = v; }, bindBuddy, buddy, collect, contextText, ensureBuddyData, li,
    loadScript, mdToHtml, norm, renderBuddy, sendBuddy, toggleBuddy };
};
