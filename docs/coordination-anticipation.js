/* Angor Coordination – anticipation (lot 6, v0.33) : des alertes aux scénarios d'indicateurs faibles.

   1. INDICES : tout ce qui est connu est ramené à une forme commune {kind, at, label, source, category, severity,
      country, origin}, en séparant
        - « fait »      : déjà survenu (incident, accident, perturbation en cours) ;
        - « prevision » : pourrait arriver (vigilance météo ou crue, grève annoncée, jour férié, menace, signal interne
                          de prévision, hausse d'activité naissante d'un plateau).
      Sources : événements Angor (vigilances Meteoalarm / Vigicrues / NWS = prévisions), fil d'actualité Angor (articles
      sans fait physique : on ne garde que ceux qui annoncent quelque chose), agenda Angor (jours fériés, grèves annoncées),
      signaux de l'organisation, KPI des plateaux (hausse naissante) et, depuis l'étape 2 des chaînes de risque (suivi
      n° 80), les CHAÎNES DE RISQUE COMPOSÉES (docs/foresight-chains.js, résultats data/chains.js) : une chaîne qui n'est pas
      calme devient un indice « prévision » (origine `chain`, catégorie = code de la chaîne, gravité 1 à surveiller, 3
      pré-alerte, 4 alerte) qui porte son « pourquoi » critère par critère et ses impacts par plateau.
   2. FAISCEAUX : un scénario de pic (tempête, crue, grève…) additionne le poids de ses indicateurs présents AU MÊME
      ENDROIT, chacun multiplié par sa force (v0.172, voir evaluate). Score ≥ seuil → pré-alerte ; ≥ moitié du seuil → à
      surveiller. Chaque indicateur ne compte qu'une fois ; les indices retenus sont
      montrés (explicable).
   3. PROJECTION : hausse attendue par plateau (apprise sur les dossiers passés dès 3 cas, sinon paramétrée), pic estimé
      = référence (3e quartile des 7 derniers jours) × (1 + hausse), manque face à la capacité, leviers qui le couvrent.

   4. FAISCEAUX « COMPOSÉS » : un par chaîne (chainPattern) ; il se déclenche quand la chaîne est en pré-alerte (ses
      conditions ET / OU réunies au même lieu, dans la même fenêtre). Sa hausse par plateau est celle de la chaîne
      pondérée par son intensité (hausse × score), sauf si une hausse a été apprise sur les dossiers (même famille).

   Module sans dépendance ni réseau : fonctions pures, testées par tests/test_coordination.py (node). */
(function (root) {
  'use strict';
  const H = 3600000;
  const WARNING_SOURCES = ['Meteoalarm', 'Vigicrues', 'NWS', 'INMET', 'Vigilances CAP (OMM)'];
  // mots qui annoncent (titre d'actualité) : sans eux, un article du fil n'est pas une prévision utile
  const ANNOUNCE = ['vigilance', 'alerte', 'prévu', 'prévue', 'prévision', 'attendu', 'attendue', 'annonc', 'menace', 'risque',
    'préavis', 'appel à la grève', 'appelle à', 'mobilisation', 'grève', 'pourrait', 'devrait', 'à partir de', 'demain',
    'ce week-end', 'expected', 'forecast', 'warning', 'warns', 'threat', 'planned', 'set to', 'likely', 'brace', 'strike called',
    'tomorrow', 'this weekend', 'could', 'will '];
  const OPERATIONAL = ['storm', 'flood', 'extreme_temp', 'wildfire', 'earthquake', 'cyclone', 'volcano', 'landslide', 'drought',
    'infrastructure', 'cyber', 'health', 'unrest', 'attack', 'terrorism'];
  const norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  /* v0.192 : début de mot obligatoire ; un mot de 4 lettres ou moins doit être entier (pluriel admis). Avant, « coup » (d'État)
     reconnaissait « coupure » de courant et « coups de feu » : 5 pré-alertes d'évacuation à tort du 22 au 24/12/2026. */
  const WORD_RX = {};
  function wordRx(w) {
    const k = norm(w).trim();
    if (!(k in WORD_RX)) {
      const e = k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      WORD_RX[k] = !k ? null : !/^[a-z0-9]/.test(k) ? { test: t => t.includes(k) } : k === 'coup' ? /(^|[^a-z0-9])coup(?! de |[a-z0-9])/
        : new RegExp('(^|[^a-z0-9])' + e + (k.length <= 4 ? '[sx]?(?![a-z0-9])' : ''));
    }
    return WORD_RX[k];
  }
  const has = (txt, words) => { const t = norm(txt); return (words || []).some(w => { const r = wordRx(w); return !!r && r.test(t); }); };
  const ts = d => { const x = new Date(d).getTime(); return Number.isFinite(x) ? x : null; };

  // v0.209 : étendue de l'incident (zone publiée par le service, ou rayon d'action modélisé), en km autour de son point
  const reachKm = e => e.precision === 'country' ? 0 : Math.min(600, Math.round(+(e.zone || {}).km || (['official', 'zones', 'model'].includes((e.reach || {}).basis) ? +e.reach.km || 0 : 0)));
  const LOC = (s, l) => (globalThis.AngorLoc ? globalThis.AngorLoc(s, l) : s);   // v0.185 : traduction du robot (page seulement)
  /* v0.232 : indices officiels (veille/avis_journal.py, connectors/alertes_officielles.py) :
       « officiel » : un ministère appelle la population à se protéger, ou sa défense aérienne est en action (24 h ; levée = plus d'indice, sauf répétition) ;
       « ciel »     : l'État a fermé son espace aérien (24 h) ;
       « avis »     : un gouvernement vient de durcir son avis jusqu'à « déconseillé » (3) ou « formellement déconseillé » (4), 48 h. */
  const GOV_FR = { 'MEAE (France)': 'France', 'FCDO (UK)': 'Royaume-Uni', 'US State Dept': 'États-Unis', 'Auswärtiges Amt (DE)': 'Allemagne', Canada: 'Canada' };
  const GOV_EN = { 'MEAE (France)': 'France', 'FCDO (UK)': 'United Kingdom', 'US State Dept': 'United States', 'Auswärtiges Amt (DE)': 'Germany', Canada: 'Canada' };
  function officialIndices(D, now) {
    const out = [], add = (x, fr, en) => out.push(Object.assign({ kind: 'fait', precision: 'country', label: globalThis.AngorLang === 'en' ? en : fr, label_fr: fr, label_en: en, outlets: [x.source] }, x));
    for (const a of D.alertes_locales || []) {
      // alerte levée au bout de vingt minutes puis reprise, plusieurs fois par jour (Qatar, 02/01) : deux alertes en 12 h valent une alerte en cours
      const at = ts(a.at), again = (a.log || []).filter(x => ['alerte', 'defense'].includes(x.k) && ts(x.at) >= now - 12 * H).length >= 2;
      if (at != null && at >= now - 24 * H && a.status !== 'active' && again) add({ origin: 'officiel', at, source: a.source, category: 'armed_conflict', severity: 3, country: a.iso, url: a.url, ref: 'off-' + a.iso },
        'Alertes officielles répétées à la population ces 12 dernières heures (la dernière est levée)', 'Repeated official alerts to the population in the last 12 hours (latest one lifted)');
      if (a.status === 'active' && at != null && at >= now - 24 * H) add({ origin: 'officiel', at, source: a.source, category: 'armed_conflict', severity: 4, country: a.iso, url: a.url, ref: 'off-' + a.iso },
        'Alerte officielle en cours, population appelée à se protéger ou défense aérienne en action', 'Official alert in progress: population told to take shelter or air defences engaged');
      const c = a.air, ct = c && ts(c.at);
      if (c && c.status === 'ferme' && ct != null && ct >= now - 24 * H) add({ origin: 'ciel', at: ct, source: a.source, category: 'infrastructure', severity: 4, country: a.iso, url: c.url, ref: 'ciel-' + a.iso },
        'Espace aérien fermé par les autorités', 'Airspace closed by the authorities');
    }
    for (const x of D.avis_journal || []) {
      const at = ts(x.at), zone = x.from === x.to, to = zone ? x.to_max : x.to, from = zone ? x.from_max : x.from;
      if (x.dir !== 'up' || !(to >= 3) || at == null || at < now - 48 * H) continue;
      add({ origin: 'avis', at: Math.max(at, now - 23 * H), source: x.src, category: 'diplomatic', severity: to, country: x.iso, url: x.url, ref: 'avis-' + x.iso + '-' + x.src },
        `Avis de voyage durci (${GOV_FR[x.src] || x.src}) : ${from} → ${to}${to >= 4 ? ' (formellement déconseillé)' : ' (déconseillé sauf raison impérative)'}${zone ? ', une partie du pays' : ''}`,
        `Travel advisory tightened (${GOV_EN[x.src] || x.src}): ${from} → ${to}${to >= 4 ? ' (against all travel)' : ' (against all but essential travel)'}${zone ? ', part of the country' : ''}`);
    }
    return out;
  }

  /* ------------------------------------------------ 1. indices */
  function indices(input, now) {
    now = now || Date.now();
    const D = input.data || {}, watch = new Set(input.watch && input.watch.length ? input.watch : ['FR']);
    const out = [];
    /* v0.232 : pays en crise avérée = un État vient d'alerter sa population ou de fermer son ciel, ou un gouvernement vient de
       déconseiller le pays. La règle « titre de presse non lu par l'IA » (ci-dessous) ne s'y applique plus : le 02/01/2027, avec l'IA
       arrêtée, la guerre dans le Golfe laissait le scénario « Crise à l'étranger » au calme. */
    const off = officialIndices(D, now), crisis = new Set(off.map(x => x.country));
    const push = x => { if (x.at != null) out.push(Object.assign({ scope: watch.has(x.country) ? 'watch' : 'abroad' }, x)); };
    for (const e of D.events || []) {
      const at = ts(e.date); if (at == null) continue;
      const prevision = WARNING_SOURCES.includes(e.source) || (e.tags || []).includes('warning');
      // v0.209 : un titre de presse que l'IA n'a pas encore lu et que personne ne recoupe ne fonde pas une pré-alerte
      const tg = e.tags || []; if (tg.includes('press') && !tg.includes('ai') && !e.read && !e.unread_ok && e.confidence !== 'high' && !(crisis.has(e.country) && (+e.severity || 1) >= 2) && !(e.verified && e.verified.status !== 'false')) continue;
      // prévision : valable de 24 h avant à l'horizon ; fait : seulement les 24 dernières heures
      if (prevision ? at < now - 24 * H : at < now - 24 * H || at > now + H) continue;
      push({ origin: 'event', kind: prevision ? 'prevision' : 'fait', at, label: globalThis.AngorTitle ? globalThis.AngorTitle(e) : e.title_fr || e.title, source: e.source || 'Angor',
        category: e.category, severity: +e.severity || 1, country: e.country, place: e.place, ref: e.id,
        outlets: [...new Set((e.sources || []).map(s => s.site || s.name).filter(Boolean))],
        text: [e.src_fr, e.src_en, e.title].filter(Boolean).join(' | '), ...(e.src_fr || e.std ? { gist: e.src_fr || e.title } : {}),
        label_fr: e.title_fr || null, label_en: e.title_en || null, strike: e.strike, url: e.url, summary: globalThis.AngorLang === 'en' ? e.summary_en || e.summary : e.summary_fr || e.summary,
        summary_fr: e.summary_fr || null, summary_en: e.summary_en || null,   // v0.185 : les deux langues suivent la preuve
        lat: e.lat, lon: e.lon, precision: e.precision, admiralty: e.admiralty, reach: reachKm(e) });   // v0.169 : position, pour la carte de la pré-alerte
    }
    off.forEach(push);
    for (const n of D.news || []) {
      const at = ts(n.date); if (at == null || at < now - 36 * H) continue;
      const t = (n.title_fr || '') + ' ' + n.title, announce = has(t, ANNOUNCE);
      // qui annonce → prévision ; qui décrit une perturbation opérationnelle en cours → fait ; le reste (politique…) est écarté
      if (!announce && !n.strike && !OPERATIONAL.includes(n.category)) continue;
      push({ origin: 'news', kind: announce ? 'prevision' : 'fait', at, label: globalThis.AngorTitle ? globalThis.AngorTitle(n) : n.title_fr || n.title, source: n.source || 'presse', category: n.category,
        severity: +n.severity || 1, country: n.country, place: n.place, ref: n.id, url: n.url, label_fr: n.title_fr || null, label_en: n.title_en || null, strike: n.strike, lat: n.lat, lon: n.lon, precision: n.precision });
    }
    const today = new Date(now); today.setHours(0, 0, 0, 0);
    for (const c of (input.calendar || {}).events || []) {
      const at = ts(c.d + 'T08:00:00'); if (at == null) continue;
      const end = ts((c.e || c.d) + 'T23:59:00');
      if (end < today.getTime() || at > now + 14 * 24 * H) continue;
      push({ origin: 'calendar', kind: 'prevision', at, label: LOC(globalThis.AngorLang === 'en' ? c.t_en || c.t_fr : c.t_fr || c.t_en), label_fr: LOC(c.t_fr, 'fr') || null, label_en: LOC(c.t_en, 'en') || null, source: 'Agenda', category: c.type, severity: 1,
        country: c.iso, calendar_type: c.type, strike: c.strike, url: c.url, outlets: c.outlets || [], ref: 'cal-' + c.d + '-' + (c.iso || '') + '-' + c.type });
    }
    for (const s of input.signals || []) {
      if (!['new', 'watch', 'qualified'].includes(s.status) || String(s.source || '').startsWith('Anticipation')) continue;
      // v0.179 : une « Alerte Angor » est déjà un événement de la carte ; la recompter comme signal interne, sans lieu, l'ajoutait à
      // toutes les zones du monde (22/12 : 11 pré-alertes « panne téléphonie », de Saint-Marin au Turkménistan)
      if (s.source === 'Alerte Angor' || (s.evidence && s.evidence.event_id)) continue;
      const prevision = s.nature === 'prevision';
      const at = ts(prevision && s.expected_at ? s.expected_at : s.created_at);
      if (at == null || (!prevision && at < now - 24 * H)) continue;
      push({ origin: 'signal', kind: prevision ? 'prevision' : 'fait', at, label: s.title, source: s.source, category: s.family || '',
        severity: 2, country: [...watch][0], place: s.place, desk: s.desk_id, ref: s.id });
    }
    // hausse naissante : dernière demi-heure ≥ 120 % de la référence du plateau (3e quartile des 7 derniers jours)
    for (const d of input.desks || []) {
      const pts = (input.kpi || []).filter(p => p.desk_id === d.id && p.incoming != null).sort((a, b) => ts(a.at) - ts(b.at));
      const last = pts[pts.length - 1], base = reference(pts.slice(0, -1), now);
      if (!last || !base || ts(last.at) < now - 2 * H) continue;
      const rise = Math.round((last.incoming / base - 1) * 100);
      if (rise >= 20) push({ origin: 'kpi', kind: 'prevision', at: ts(last.at), label: `${d.name} : ${last.incoming} appels reçus, +${rise} % sur une demi-heure chargée habituelle`,
        source: 'KPI du plateau', category: 'kpi_rise', severity: rise >= 50 ? 3 : 2, country: [...watch][0], desk: d.id, desk_code: d.code, rise, ref: 'kpi-' + d.id });
    }
    // chaînes de risque composées : résultats du moteur des chaînes (data/chains.js), ignorés s'ils ont plus de 12 h
    const CH = input.chains, list = Array.isArray(CH) ? CH : (CH && CH.chains) || [];
    const gen = CH && !Array.isArray(CH) && CH.generated ? ts(CH.generated) : null;
    if (gen == null || (gen >= now - CHAIN_MAX_AGE_H * H && gen <= now + H)) {
      for (const r of list) {
        if (!r || !CHAIN_SEV[r.level]) continue;
        const pts = (r.points || []).filter(p => p.level && p.level !== 'calme');
        const starts = pts.map(p => ts(p.debut)).filter(x => x != null), pics = pts.map(p => ts(p.pic)).filter(x => x != null);
        const at = starts.length ? Math.min(...starts) : pics.length ? Math.min(...pics) : null;
        // v0.198 : chaîne que les faits n'ont jamais confirmée (veille/foresight_verif.py, unproven) : visible, plafonnée à « à surveiller »
        const F = r.fiabilite || {}, weak = !!F.non_confirmee;
        const e = r.exposition || {}, nb = r.level === 'surveiller' ? e.surveiller : e.prealerte;
        // v0.173 : chaîne groupée (tous ses points à moins de ZONE_KM du centre) = zone localisée ; dispersée = tout le pays
        const loc = pts.filter(p => p.lat != null && p.lon != null), mid = loc.length ? { lat: loc.reduce((a, p) => a + +p.lat, 0) / loc.length, lon: loc.reduce((a, p) => a + +p.lon, 0) / loc.length } : null;
        const spot = mid && loc.every(p => km(mid, { lat: +p.lat, lon: +p.lon }) <= ZONE_KM) ? { lat: mid.lat, lon: mid.lon, precision: 'zone' } : {};
        push({ ...spot, origin: 'chain', kind: 'prevision', at, label: `${chainName(r)} : ${CHAIN_LEVEL_FR[r.level]} · ${nb || pts.length} point(s)${pts.length ? ' (' + pts.slice(0, 3).map(p => p.nom).join(', ') + ')' : ''}`,
          source: 'Chaînes de risque', category: r.code, severity: weak ? 1 : CHAIN_SEV[r.level], unproven: weak ? { ok: F.pre_ok || 0, n: F.pre || 0 } : undefined, country: r.pays || 'FR', chain: r.code, chain_level: r.level,
          pts: pts.filter(p => p.lat != null && p.lon != null).slice(0, 12).map(p => ({ lat: +p.lat, lon: +p.lon, nom: p.nom, level: p.level })),   // v0.169
          why: chainWhy(r, 3), exposition: { points: e.points, surveiller: e.surveiller, prealerte: e.prealerte, alerte: e.alerte, departements: e.departements || [], population: e.population || 0 },
          impacts: (r.impacts || []).map(i => ({ plateau: i.plateau || null, secteur: i.secteur, hausse: +i.hausse || 0, hausse_estimee: +i.hausse_estimee || 0, debut: ts(i.debut), fin: ts(i.fin) })),
          ref: 'chain-' + r.code });
      }
    }
    return out.sort((a, b) => a.at - b.at);
  }
  // référence d'un plateau : 3e quartile des appels reçus sur les 7 jours précédents (une demi-heure chargée normale)
  function reference(points, now) {
    const xs = points.filter(p => ts(p.at) >= (now || Date.now()) - 7 * 24 * H && p.incoming != null).map(p => +p.incoming).sort((a, b) => a - b);
    if (xs.length < 12) return null;
    const i = 0.75 * (xs.length - 1), lo = Math.floor(i);
    return xs[lo] + (xs[Math.min(lo + 1, xs.length - 1)] - xs[lo]) * (i - lo);
  }

  /* ------------------------------------------------ 2. scénarios */
  // v0.180 : le mot du scénario trouvé dans le titre (pour dire pourquoi l'indice a été retenu)
  // v0.210 : l'incident porte un titre analytique ; les mots des scénarios se cherchent aussi dans les titres du journal
  const words = x => (x.text ? x.label + ' | ' + x.text : x.label);
  const ABROAD_EVAC = ['aeroport', 'airport', 'vol', 'vols', 'flight', 'flights', 'ambassade', 'embassy', 'consulat', 'consulate', 'ressortissants', 'nationals', 'etrangers', 'foreigners', 'expatries', 'expatriates', 'touristes', 'tourists', 'voyageurs', 'travellers', 'travelers', 'airlift'];
  const matchedWord = (ind, x) => (ind.words || []).find(w => has(words(x), [w])) || null;
  function matches(ind, x, desks) {
    const src = ind.source || 'event';
    if (src !== 'any' && src !== x.origin) return false;
    if (ind.kind && ind.kind !== 'any' && ind.kind !== x.kind) return false;
    if ((ind.scope || 'watch') !== 'all' && x.scope !== (ind.scope || 'watch')) return false;
    if (ind.categories && ind.categories.length && !ind.categories.includes(src === 'calendar' ? x.calendar_type : x.category)) return false;
    if (ind.min_severity && (x.severity || 0) < ind.min_severity) return false;
    if (ind.max_severity && (x.severity || 0) > ind.max_severity) return false;   // « vigilance jaune » ≠ orange
    if (ind.strike && !String(x.strike || '').split('+').includes(ind.strike)) return false;   // v0.181 : grosse grève (veille/greves.py)
    if (ind.words && ind.words.length && !has(words(x), ind.words)) return false;
    // v0.209 : « évacuation » d'un village inondé n'est ni un aéroport fermé, ni un rapatriement (Kulgam, 26/12)
    if (ind.words && ind.words.includes('rapatriement') && !has(words(x), ind.words.filter(w => !/^[ée]vacuation$/i.test(w))) && !has(words(x), ABROAD_EVAC)) return false;
    if (ind.sources && ind.sources.length && !ind.sources.includes(x.source)) return false;
    if (src === 'kpi' && ind.desk) { const d = (desks || []).find(z => z.id === x.desk); if (!d || d.code !== ind.desk) return false; }
    return true;
  }
  /* v0.172 (demande de Stef du 22/12) : deux règles pour qu'une pré-alerte soit défendable.
     A. MÊME ZONE. Avant, le score additionnait des indices sans lien (un jour férié à Åland et une route fermée en
        Dordogne). Désormais il est calculé zone par zone, et la pré-alerte porte sur la ou les zones qui atteignent
        seules le seuil :
        - deux indices localisés vont ensemble s'ils sont à moins de ZONE_KM l'un de l'autre (frontière comprise) ;
        - un indice connu au pays près (agenda, actualité, chaîne) vaut pour tout ce pays ;
        - un indice interne (signal, KPI d'un plateau) n'a pas de lieu : il s'ajoute à chaque zone.
     v0.209 (question de Stef du 26/12) : une attaque à Dhanbad et une évacuation au Cachemire, à 1 560 km, formaient une
     pré-alerte « Inde », parce qu'un article sans position valait pour tout le pays. Désormais :
        - la distance se mesure du bord des zones (vigilance dessinée, rayon d'action), avec une limite par scénario (NEAR_KM) ;
        - un fait au lieu imprécis ne compte plus pour tout un pays, sauf petit pays (moins de 450 km) ou fait national par
          nature : agenda, grève nationale, panne d'internet du pays, « dans tout le pays » ;
        - sinon il reste visible, à force réduite (0,6), et ne peut mener qu'à « à surveiller ».
     B. FORCE DE L'INDICE. Le poids du scénario est multiplié par une force de 0,3 à 1,3 : fiabilité de la source et
        crédibilité (cotation de l'Amirauté), gravité, nombre d'incidents (ou de médias différents pour l'actualité).
        Un seul indicateur, même très fort, ne déclenche jamais seul un scénario qui en demande plusieurs. */
  /* v0.179, C. INDICES INDÉPENDANTS. Un même fait, ou une seule et même source, ne compte pas deux fois : la pré-alerte demande au
     moins deux faits distincts venant de deux sources différentes. D. CAPACITÉ. Un scénario « baisse de nos moyens » ne lit que
     les pays où travaillent les équipes (opts.base, France par défaut) : une panne à Saint-Marin ne coupe pas nos téléphones.
     E. SEUIL PLANCHER par scénario, quel que soit le réglage. */
  /* v0.192, F. SEUIL PAR TYPE DE RISQUE, d'après la revue des 54 premières pré-alertes (doc/COORDINATION.md) :
     - mise à l'abri ou évacuation : 5, le scénario le plus lourd (+70 % pour la sûreté) demande deux indices pleins ;
     - grands départs : 5, un jour férié et des pannes de voiture ordinaires ne suffisent plus ;
     - tempête et crue : 4 en France et dans les pays où travaillent les équipes (prévenir tôt), 4,5 ailleurs (une vigilance orange
       et une dépêche ne suffisent plus). */
  /* v0.232 : indices officiels ajoutés d'office aux trois scénarios de crise, sans toucher aux réglages de chaque organisation */
  const EXTRA = {
    DEMO_EVAC: [{ label: 'Alerte officielle à la population', source: 'officiel', kind: 'any', scope: 'all', weight: 3 }, { label: 'Avis de voyage durci par un gouvernement', source: 'avis', kind: 'any', scope: 'all', weight: 2 },
      { label: 'Espace aérien fermé', source: 'ciel', kind: 'any', scope: 'all', weight: 2 }],
    ETRANGER: [{ label: 'Alerte officielle à la population', source: 'officiel', kind: 'any', scope: 'abroad', weight: 2 }, { label: 'Avis de voyage durci par un gouvernement', source: 'avis', kind: 'any', scope: 'abroad', weight: 2 },
      { label: 'Espace aérien fermé', source: 'ciel', kind: 'any', scope: 'abroad', weight: 2 }],
    DEMO_AERIEN: [{ label: 'Espace aérien fermé', source: 'ciel', kind: 'any', scope: 'all', weight: 3 }, { label: 'Alerte officielle à la population', source: 'officiel', kind: 'any', scope: 'all', weight: 2 },
      { label: 'Compagnies qui suspendent leurs vols', source: 'news', kind: 'any', scope: 'all', words: ['suspend flights', 'suspends flights', 'suspends several flights', 'flights suspended', 'suspension of flights', 'suspend ses vols', 'vols suspendus', 'suspension des vols'], weight: 2 }] };
  const indicatorsOf = p => (p.indicators || []).concat((EXTRA[p.code] || []).filter(x => !(p.indicators || []).some(i => i.source === x.source && ['officiel', 'ciel', 'avis'].includes(x.source))));
  const OFFICIAL = ['officiel', 'ciel', 'avis'];
  const MIN_THRESHOLD = { CAPA_TEL: 5, DEMO_EVAC: 5, DEPARTS: 5 }, MIN_ABROAD = { TEMPETE: 4.5, CRUE: 4.5 };
  const floorOf = (code, country, home) => Math.max(MIN_THRESHOLD[code] || 0, country && !home.has(country) ? MIN_ABROAD[code] || 0 : 0);
  const outletsOf = x => x.outlets && x.outlets.length ? x.outlets : [x.origin === 'signal' ? 'interne' : x.origin === 'kpi' ? 'kpi' : x.source];
  // v0.181 : un même article lu par l'agenda et par le fil est un seul fait (même adresse, ou même titre)
  // v0.192 : ou deux articles sur le même incident (même pays, 36 h, l'essentiel des mots et des nombres en commun)
  const STOP = /^(dans|avec|pour|apres|avant|contre|selon|entre|leurs?|sont|sous|vers|plus|moins|fait|font|etat|jours?|personnes?)$/;
  const gist = x => x._gist || (x._gist = new Set(norm(x.gist || x.label_fr || x.label).split(/[^a-z0-9]+/).filter(w => (w.length > 3 || /^\d{2,}$/.test(w)) && !STOP.test(w)).map(w => w.replace(/s$/, ''))));
  function sameStory(x, y) {
    if (!['event', 'news'].includes(x.origin) || !['event', 'news'].includes(y.origin) || x.country !== y.country || x.kind !== y.kind || Math.abs(x.at - y.at) > 36 * H) return false;
    const a = gist(x), b = gist(y), n = Math.min(a.size, b.size);
    return n >= 3 && [...a].filter(w => b.has(w)).length / n >= 0.6;
  }
  const sameFact = (x, y) => sameStory(x, y) || (x.ref || x.label) === (y.ref || y.label) || !!(x.url && x.url === y.url) || (x.origin === 'calendar') !== (y.origin === 'calendar') && String(x.label).toLowerCase() === String(y.label).toLowerCase();
  function independent(all) {
    // trois faits par source suffisent à trancher (des milliers de fiches routières partagent la même source)
    const lists = all.map(m => { const n = {}; return m.filter(x => { const k = outletsOf(x).join('|'); n[k] = (n[k] || 0) + 1; return n[k] <= 3; }); });
    for (let a = 0; a < lists.length; a++) for (let b = a + 1; b < lists.length; b++) for (const x of lists[a]) for (const y of lists[b])
      if (!sameFact(x, y) && (outletsOf(x).some(o => !outletsOf(y).includes(o)) || outletsOf(y).some(o => !outletsOf(x).includes(o)))) return true;
    return false;
  }
  const ZONE_KM = 300, FORCE_MAX = 1.3;
  const REL = { A: 1, B: 1, C: 0.8, D: 0.6, E: 0.4, F: 0.4 }, CRED = { 4: 0.9, 5: 0.5 };
  const PLACELESS = ['signal', 'kpi'];
  // sans lieu : signaux internes, KPI, échéance mondiale de l'agenda (sans pays) ; ils renforcent n'importe quelle zone
  const placeless = x => PLACELESS.includes(x.origin) || (x.origin === 'calendar' && !x.country);
  const precise = x => typeof x.lat === 'number' && typeof x.lon === 'number' && x.precision !== 'country';
  function km(a, b) {
    const r = Math.PI / 180, s = Math.sin((b.lat - a.lat) * r / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lon - a.lon) * r / 2) ** 2;
    return 12742 * Math.asin(Math.min(1, Math.sqrt(s)));
  }
  function quality(ind, x) {
    if (x.origin === 'chain') return x.severity >= 4 ? 1.2 : 1;
    if (OFFICIAL.includes(x.origin)) return x.severity >= 4 ? 1.2 : 1;
    if (x.origin !== 'event') return 1;                        // agenda, signal interne, KPI ; presse : poids déjà bas dans les scénarios
    const a = String(x.admiralty || ''), rel = a ? (REL[a[0]] || 0.4) * (CRED[a[1]] || 1) : 1;
    const sev = ind.max_severity ? 1 : x.severity >= 4 ? 1.2 : x.severity <= 1 ? 0.8 : 1;
    return rel * sev;
  }
  function strength(ind, items) {
    const best = Math.max(...items.map(x => quality(ind, x))), o = items[0].origin;
    const n = o === 'news' ? new Set(items.map(x => x.source)).size : o === 'event' || o === 'avis' ? new Set(items.map(x => x.ref || x.label)).size : 1;
    return Math.max(0.3, Math.min(FORCE_MAX, best * (n >= 3 ? 1.3 : n === 2 ? 1.15 : 1)));
  }
  // un point d'ancrage par indice localisé (un seul par case d'un demi-degré) et un par pays
  function anchors(found) {
    const out = new Map();
    for (const x of found) {
      if (placeless(x)) continue;
      if (precise(x)) { const k = Math.round(x.lat * 2) + '|' + Math.round(x.lon * 2) + '|' + x.country; if (!out.has(k)) out.set(k, { lat: x.lat, lon: x.lon, country: x.country || null, reach: x.reach || 0 }); }
      else out.set('c|' + (x.country || ''), { country: x.country || null });
    }
    return out.size ? [...out.values()] : [{ country: null, internal: true }];
  }
  const NEAR_KM = { DEMO_ROUTES: 100, GREVE_EMEUTES: 100, DEMO_COUPURE: 150, DEMO_EVAC: 150, DEPARTS: 150 }, NEAR = 200, EDGE = 100;
  const SMALL = new Set('AD AG AI AL AM AS AW AX BA BB BE BH BI BL BM BN BS BT BZ CH CK CV CW CY DJ DK DM EE FK FM FO GD GG GM GQ GS GU GW HK HM HT IL IM IO JE JM KM KN KW KY LB LC LI LS LU MC MD ME MF MH MK MO MP MS MT MU MV NC NF NL NR NU PF PM PN PR PS PW QA RW SC SG SH SI SM ST SV SX SZ TC TF TL TO TT TV TW VA VC VG VI WF WS XK'.split(' '));
  const NATIONAL = /\b(nationwide|countrywide|across the country|national(?:e|ly)?|dans tout le pays|tout le territoire|state of emergency|etat d'urgence|martial law|loi martiale|coup d'etat|coup attempt|(?:\d+|several|plusieurs) (?:regions?|provinces?|states|oblasts?|departements?))\b/;
  // v0.233 : l'état d'urgence d'un gouverneur vaut pour son État, pas pour tout le pays (Géorgie et Californie, 28/12 : 4 000 km)
  const REGIONAL = /\b(governor|gouverneur|gobernador|county|comte de|mayor|maire)\b/;
  // v0.233 : une évacuation ou un état d'urgence dû à la nature n'est pas une dégradation sécuritaire (avalanche du Cachemire, 02/01)
  const NATURE = /\b(floods?|flooding|inondations?|crues?|inundacion\w*|storms?|tempetes?|nor'?easter|hurricanes?|ouragans?|cyclones?|typhoons?|typhons?|tornado\w*|avalanches?|snow\w*|neige|blizzards?|wildfires?|feux? de foret|incendies? de foret|earthquakes?|seismes?|landslides?|glissements? de terrain|volcan\w*|eruptions?|heat ?waves?|canicules?)\b/;
  // vigilance et annonce de la même intempérie, dans un pays où travaillent les équipes : deux lectures d'un même risque, pas deux
  // faits éloignés ; on y prévient tôt (décision du 25/12)
  const WEATHER = ['TEMPETE', 'CRUE', 'FROID', 'CHALEUR'];
  const national = (x, p) => x.origin === 'calendar' || x.origin === 'chain' || OFFICIAL.includes(x.origin) || !!x.strike || x.source === 'IODA' || (p || {}).effect === 'capacite'
    || SMALL.has(x.country) || (WEATHER.includes((p || {}).code) && ((p || {}).home || new Set(['FR'])).has(x.country)) || (!x.place && NATIONAL.test(norm(words(x))) && !REGIONAL.test(norm(words(x))));
  // distance d'un indice à la zone, de bord à bord (0 = dedans) ; une chaîne vaut par son point le plus proche
  /* v0.233 (pré-alerte « Algérie, France » du 02/01, indices à 1 103 km) : soustraire les DEUX rayons collait une vigilance sur 26 wilayas
     (435 km) à une tempête sur la moitié de la France (600 km). Un seul rayon compte, le plus grand ; d'un pays à l'autre, 100 km au plus. */
  const BORDER_KM = 100;
  const apart = (z, x) => { const r = Math.max(x.reach || 0, z.reach || 0); return Math.max(0, Math.min(...(x.pts && x.pts.length ? x.pts : [x]).map(p => km(z, p))) - (z.country && x.country && z.country !== x.country ? Math.min(r, BORDER_KM) : r)); };
  function inZone(z, x, p) {
    if (placeless(x)) return true;
    if (precise(x)) return z.lat != null && apart(z, x) <= (x.reach || z.reach ? Math.min(EDGE, near(p)) : near(p));
    return !z.internal && (x.country || null) === z.country && national(x, p);
  }
  const near = p => isComposed(p || {}) ? ZONE_KM : NEAR_KM[(p || {}).code] || NEAR;
  // même pays, sans qu'on sache où : indice à force réduite, qui ne déclenche rien
  const sameCountry = (z, x) => !placeless(x) && !precise(x) && !z.internal && (x.country || null) === z.country;
  /* v0.173 : la zone « o » (déjà annoncée) couvre-t-elle la zone « z » ?
     - à moins de ZONE_KM l'une de l'autre : oui (l'Île-de-France couvre la Picardie, pas Bordeaux) ;
     - l'une des deux n'est connue qu'au pays près : oui si c'est le même pays ; sans lieu du tout : oui ;
     - même pays mais plus loin : non si z tient par ses propres indices localisés (z.local) ; oui si elle ne tient que grâce
       à un indice national (jour férié, grève nationale), qui sinon serait répété dans chaque région. */
  const precisely = z => typeof z.lat === 'number' && typeof z.lon === 'number';
  function covers(o, z) {
    if (precisely(o) && precisely(z) && km(o, z) <= ZONE_KM) return true;
    const list = a => a.country ? [a.country] : a.countries || [], lo = list(o), lz = list(z);
    if ((!precisely(o) && !lo.length) || (!precisely(z) && !lz.length)) return true;
    if (precisely(o) && precisely(z) && z.local) return false;
    return lz.some(c => lo.includes(c));
  }
  /* v0.173 (demande de Stef du 22/12) : une pré-alerte ouverte ne bloque que SA zone. L'Île-de-France couvre la Picardie,
     pas Bordeaux ; Gaza ne masque pas le Niger. openAreas = zones des pré-alertes encore ouvertes du même scénario (ou de la
     même famille) ; un signal d'avant la v0.172, sans zone, couvre ses pays, ou tout s'il n'en indique aucun. */
  function openAreas(pattern, signals, now) {
    const since = (now || Date.now()) - (pattern.window_h || 48) * H, out = [];
    for (const s of signals || []) {
      const src = String(s.source || '');
      if (src !== 'Anticipation · ' + pattern.code && !(pattern.family && src.startsWith('Anticipation · ') && s.family === pattern.family)) continue;
      if (!['new', 'watch', 'qualified'].includes(s.status) || !(ts(s.created_at) >= since)) continue;
      const e = s.evidence || {}, zones = e.zones && e.zones.length ? e.zones : [{ countries: e.countries || [] }];
      for (const z of zones) out.push(Object.assign({ signal: s }, z));
    }
    return out;
  }
  function evaluate(pattern, all, opts, now) {
    now = now || Date.now(); opts = opts || {};
    const win = (pattern.window_h || 48) * H, asked = +pattern.threshold || 4, home = new Set(opts.base && opts.base.length ? opts.base : ['FR']);
    // v0.194 : pattern.zones = pays où le scénario s'applique (réglé au back-office) ; vide = partout
    const only = pattern.zones && pattern.zones.length ? new Set(pattern.zones) : null;
    const base = pattern.effect === 'capacite' ? new Set(opts.base && opts.base.length ? opts.base : ['FR']) : null;
    const pool = (base ? all.filter(x => placeless(x) || base.has(x.country)).map(x => Object.assign({}, x, { scope: 'watch' })) : all)
      // v0.232 : « à l'étranger » veut dire hors des pays des équipes, même si le pays est suivi (une organisation qui suit le Golfe n'y voyait plus de crise)
      .map(x => pattern.code === 'ETRANGER' && !placeless(x) && x.country ? Object.assign({}, x, { scope: home.has(x.country) ? 'watch' : 'abroad' }) : x)
      .filter(x => pattern.code !== 'DEMO_EVAC' || x.origin !== 'news' || !NATURE.test(norm(words(x))))
      .filter(x => !only || placeless(x) || only.has(x.country))   // v0.194 : zones du scénario
      .filter(x => x.kind === 'fait' ? x.at >= now - 24 * H : x.at <= now + win && x.at >= now - 24 * H);
    const P = Object.assign({}, pattern, { home });   // pour les règles de lieu
    const inds = indicatorsOf(pattern);
    const found = inds.map(ind => pool.filter(x => matches(ind, x, opts.desks)));
    const score = z => {
      const hits = [], thr = Math.max(asked, floorOf(pattern.code, z.country, home));
      found.forEach((m, i) => {
        const here = m.filter(x => inZone(z, x, P)), loose = !here.length, items = loose ? m.filter(x => sameCountry(z, x)) : here; if (!items.length) return;
        const ind = inds[i], weight = +ind.weight || 1, force = strength(ind, items) * (loose ? 0.6 : 1);
        items.sort((a, b) => quality(ind, b) - quality(ind, a) || (b.severity || 0) - (a.severity || 0) || a.at - b.at);
        hits.push({ i, label: ind.label, weight, force: Math.round(force * 100) / 100, points: Math.round(weight * force * 10) / 10, n: items.length, ...(loose ? { loose: true } : {}),
          items: items.slice(0, 5), more: Math.max(0, items.length - 5), all: items });
      });
      // v0.192 : chaque indice doit reposer sur un fait qui lui est propre (couplage : les plus forts d'abord). Un indice qui ne fait
      // que répéter le fait d'un autre (même article dans la carte et dans le fil, même incident vu par deux médias) est retiré.
      if (hits.length > 1) {
        const reps = [], taken = {}, idOf = x => { let k = reps.findIndex(y => sameFact(x, y)); if (k < 0) k = reps.push(x) - 1; return k; };
        const facts = new Map(hits.map(h => [h, [...new Set(h.all.slice(0, 12).map(idOf))]]));
        const claim = (h, seen) => facts.get(h).some(f => { if (seen.has(f)) return false; seen.add(f); if (!taken[f] || claim(taken[f], seen)) { taken[f] = h; return true; } return false; });
        for (const h of hits.slice().sort((a, b) => b.points - a.points)) if (!claim(h, new Set())) hits.splice(hits.indexOf(h), 1);
      }
      hits.forEach(h => { delete h.all; });
      const total = hs => Math.round(hs.reduce((a, h) => a + h.points, 0) * 10) / 10, firm = hits.filter(h => !h.loose);
      const enough = total(firm) >= thr && (firm.length > 1 && independent(found.map(m => m.filter(x => inZone(z, x, P))).filter(m => m.length))) || (firm.length === 1 && firm[0].weight >= thr);
      if (enough) hits.splice(0, hits.length, ...firm);   // les indices au lieu imprécis n'entrent pas dans une pré-alerte
      const s = total(hits);
      // tient-elle par des indices localisés (au moins deux, ou le seul qu'elle ait) ?
      const placed = found.filter(m => m.some(x => !placeless(x) && precise(x) && inZone(z, x, P))).length;
      return { country: z.country, lat: z.lat, lon: z.lon, local: placed >= Math.min(2, hits.length), score: s, threshold: thr, level: s >= thr && enough ? 'alert' : s >= thr / 2 ? 'watch' : 'calm', hits };
    };
    const rank = { alert: 2, watch: 1, calm: 0 };
    const cand = anchors(found.flat()).map(score).sort((a, b) => rank[b.level] - rank[a.level] || b.score - a.score || b.hits.reduce((n, h) => n + h.n, 0) - a.hits.reduce((n, h) => n + h.n, 0));
    // zones distinctes (v0.173) : à plus de ZONE_KM l'une de l'autre, même dans un pays (Paris et Bordeaux) ; une zone connue
    // au pays près se confond avec les autres zones de ce pays
    const zones = [];
    for (const z of cand) {
      if (zones.some(o => covers(o, z))) continue;
      const items = z.hits.flatMap(h => h.items);
      const prev = items.filter(x => x.kind === 'prevision' && x.at > now);
      z.from = prev.length ? Math.min(...prev.map(x => x.at)) : now;
      // scénario composé : la chaîne la plus grave retenue donne la fin de la période d'impact et la hausse estimée
      z.chain = items.filter(x => x.origin === 'chain').sort((a, b) => b.severity - a.severity)[0] || null;
      const fins = z.chain ? z.chain.impacts.map(i => i.fin).filter(x => x != null && x > z.from) : [];
      z.until = fins.length ? Math.max(...fins) : z.from + win;
      z.countries = [...new Set(items.filter(x => !placeless(x) && x.country).map(x => x.country))].sort();
      z.stage = stageOf(z.hits, now);
      z.fr = frRegions(items);
      z.impacts = projection(pattern, opts, now, z.chain, z.countries, z.fr);
      zones.push(z);
    }
    const top = zones[0] || { score: 0, level: 'calm', hits: [], from: now, until: now + win, chain: null };
    return { pattern, score: top.score, threshold: top.threshold || Math.max(asked, floorOf(pattern.code, null, home)), level: top.level, hits: top.hits, from: top.from, until: top.until, chain: top.chain,
      zones: zones.filter(z => z.level === top.level && z.level !== 'calm'),
      composed: isComposed(pattern), stage: top.stage || 'pre', impacts: top.impacts || projection(pattern, opts, now, top.chain) };
  }
  /* v0.194 (décision de Stef du 25/12) : « pre » = quelque chose est annoncé ; « now » = la situation a déjà commencé (les faits
     constatés pèsent plus que les prévisions). Dans 7 des 8 premières pré-alertes confirmées, elle avait commencé à l'envoi. */
  function stageOf(hits, now) {
    let past = 0, next = 0;
    for (const h of hits || []) if (h.items.some(x => x.kind === 'prevision')) next += h.points; else past += h.points;
    return past > next ? 'now' : 'pre';
  }
  /* v0.194 : un impact vise un métier (HAB, AUTO…). Il s'applique au plateau qui porte ce code et à tous ceux dont c'est le métier
     (d.trade), à condition que la zone touche leurs pays (d.countries ; vide = partout). Un centre d'appels par pays = un plateau
     par pays, sans dupliquer les scénarios. */
  /* v0.199 : un périmètre peut aussi se limiter à des régions françaises (d.countries contient « FR-BRE »). frRegions = régions des
     faits localisés en France d'une zone ; « FR-* » si la France n'est touchée que par un fait national (il vaut pour toutes). */
  const FRANCE = () => (root.AngorZones || {}).france || null;
  function frRegion(lat, lon) {
    const F = FRANCE(); if (!F) return null;
    let best = null, min = 150;   // au large ou à l'étranger : aucune région
    for (const p of F.points) { if (Math.abs(p[0] - lat) > 1.5) continue; const d = km({ lat, lon }, { lat: p[0], lon: p[1] }); if (d < min) { min = d; best = p[2]; } }
    return best == null ? null : F.regions[best].id;
  }
  function frRegions(items) {
    const fr = (items || []).filter(x => !placeless(x) && x.country === 'FR'), out = new Set();
    fr.forEach(x => (x.pts && x.pts.length ? x.pts : precise(x) ? [x] : []).forEach(p => { const r = frRegion(+p.lat, +p.lon); if (r) out.add(r); }));
    return out.size ? [...out].sort() : fr.length ? ['FR-*'] : [];
  }
  function covered(d, countries, fr) {
    const mine = d.countries || [];
    if (!mine.length || !(countries && countries.length) || countries.some(c => mine.includes(c))) return true;
    const local = mine.filter(c => c.startsWith('FR-'));
    return !!local.length && countries.includes('FR') && (!(fr && fr.length) || fr.includes('FR-*') || fr.some(c => local.includes(c)));
  }
  /* v0.199 : essai d'un périmètre au back-office. Rejoue les pré-alertes déjà créées et les événements en mémoire pour un plateau, avec les
     règles d'envoi du robot (veille/coordination.py, desk_wants ; veille/coordination_events.py, desks_for). */
  function replay(d, input) {
    const watch = new Set(input.watch || ['FR']), pats = Object.fromEntries((input.patterns || []).map(p => [p.code, p]));
    const pre = (input.signals || []).filter(s => {
      const e = s.evidence || {}, p = pats[e.pattern]; if (!p) return false;
      let items = (e.indicators || []).flatMap(h => h.items || []);
      if (!items.length) items = (e.zones || []).map(z => Object.assign({ origin: 'event' }, z));   // signal sans détail : le centre de sa zone
      const imp = p.impacts || {}, impacted = +imp[d.code] > 0 || (imp[d.code] == null && d.trade && +imp[d.trade] > 0);
      const wants = d.mode !== 'pick' ? impacted : (d.impact && impacted) || patternRisks(p, e.indicators || []).some(r => (d.risks || []).includes(r));
      return wants && covered(d, e.countries || [], frRegions(items));
    });
    const E = d.events || {}, evt = d.mode !== 'pick' || !E.on ? [] : (input.events || []).filter(e => (d.risks || []).includes(e.category) && (+e.severity || 1) >= (+E.min_sev || 3)
      && e.confidence !== 'low' && ((d.countries || []).length ? covered(d, [e.country || '?'], frRegions([Object.assign({ origin: 'event' }, e)])) : watch.has(e.country)));
    return { pre, evt };
  }
  function projection(pattern, opts, now, chain, countries, fr) {
    const out = [];
    for (const [code, pct] of Object.entries(pattern.impacts || {})) for (const d of (opts.desks || []).filter(x => (x.code === code || (x.trade === code && (pattern.impacts || {})[x.code] == null)) && covered(x, countries, fr))) {
      const capa = pattern.effect === 'capacite';   // scénario « capacité » : la demande reste habituelle, nos moyens baissent
      const l = capa ? null : (opts.learned || []).find(x => x.family === pattern.family && x.desk_id === d.id && x.n >= 3);
      // hausse de la chaîne pondérée par son intensité (pré-alerte seulement), sinon hausse paramétrée
      const est = !capa && chain ? (chain.impacts || []).find(i => i.plateau === code && i.hausse_estimee > 0) : null;
      const uplift = l ? +l.median_uplift : est ? +est.hausse_estimee : +pct;
      const base = reference((opts.kpi || []).filter(p => p.desk_id === d.id), now);
      const peak = base != null ? Math.round(capa ? base : base * (1 + uplift / 100)) : null;
      const cap0 = d.base_capacity != null ? +d.base_capacity : null;
      const cap = cap0 != null && capa ? Math.round(cap0 * (1 - uplift / 100)) : cap0;
      const gap = peak != null && cap != null ? peak - cap : null;
      const levers = [];
      if (gap > 0) { let left = gap; for (const v of (opts.levers || []).filter(x => +x.capacity_gain > 0).sort((a, b) => b.capacity_gain - a.capacity_gain)) { if (left <= 0) break; levers.push(v); left -= +v.capacity_gain; } }
      out.push({ desk: d, effect: capa ? 'capacite' : 'demande', uplift, learned: l ? l.n : 0, from_chain: !l && !!est, base: base != null ? Math.round(base) : null, peak, capacity: cap, normal_capacity: cap0, gap, levers });
    }
    return out;
  }

  /* ------------------------------------------------ hausses mesurées par le bilan des anticipations (v0.73)
     Les hausses apprises venaient seulement des dossiers clos (fonction ops_learned_impacts). Le bilan automatique
     (veille/coordination_bilan.py) mesure aussi la hausse réelle après chaque pré-alerte : on l'ajoute, par famille et
     par plateau, quand l'événement a bien eu lieu (faits confirmés) ou, faute de preuve, quand une hausse a été mesurée.
     Une pré-alerte dont l'événement n'a pas eu lieu n'apprend rien sur la hausse (c'est une fausse alerte, comptée
     ailleurs). Même calcul pour la page, le back-office et le robot. */
  const MEASURED_CLAMP = [-50, 500];
  function median(xs) { const v = xs.slice().sort((a, b) => a - b), m = v.length >> 1; return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2; }
  function measuredSamples(signals, desks) {
    const groups = {};
    for (const s of signals || []) {
      const ev = s.evidence || {}, o = ev.outcome;
      if (!o || !s.family || (o.effect || ev.effect) === 'capacite') continue;
      const f = (o.facts || {}).status;
      if (f === 'non' || (f !== 'confirme' && !['confirme', 'faible'].includes(o.verdict))) continue;
      for (const [code, d] of Object.entries(o.desks || {})) {
        const desk = (desks || []).find(x => x.code === code);
        if (!d || d.observed == null || !Number.isFinite(+d.observed) || !desk) continue;
        const k = s.family + '|' + desk.id;
        (groups[k] = groups[k] || { family: s.family, desk_id: desk.id, xs: [] }).xs.push(Math.max(MEASURED_CLAMP[0], Math.min(MEASURED_CLAMP[1], +d.observed)));
      }
    }
    return Object.values(groups);
  }
  // learned = lignes de ops_learned_impacts {family, desk_id, n, median_uplift} ; renvoie les mêmes lignes enrichies
  // (n = dossiers + mesures, cases = dossiers, measured = mesures) et les familles connues seulement par les mesures.
  function mergeLearned(learned, signals, desks) {
    const out = (learned || []).map(l => Object.assign({}, l, { cases: +l.n || 0, measured: 0 }));
    for (const g of measuredSamples(signals, desks)) {
      const cur = out.find(l => l.family === g.family && l.desk_id === g.desk_id);
      const xs = g.xs.concat(cur ? Array(Math.min(cur.cases, 50)).fill(+cur.median_uplift) : []);
      const row = { family: g.family, desk_id: g.desk_id, n: (cur ? cur.cases : 0) + g.xs.length, median_uplift: Math.round(median(xs)),
        cases: cur ? cur.cases : 0, measured: g.xs.length };
      if (cur) Object.assign(cur, row); else out.push(row);
    }
    return out;
  }

  /* ------------------------------------------------ chaînes de risque composées → scénarios « composés » (suivi n° 80) */
  const CHAIN_SEV = { surveiller: 1, prealerte: 3, alerte: 4 };
  const CHAIN_LEVEL_FR = { surveiller: 'à surveiller', prealerte: 'pré-alerte', alerte: 'alerte' };
  const CHAIN_MAX_AGE_H = 12;   // prévisions relues toutes les 3 h : au-delà de 12 h, le résultat est périmé
  const chainName = c => (c.nom && (globalThis.AngorPick || (o => o && o.fr))(c.nom)) || c.code;
  const chainLeaves = e => !e ? [] : e.var ? [e] : (e.criteres || []).flatMap(chainLeaves);
  // « pourquoi » : pour les points les plus touchés, les deux critères les plus forts au pic, valeur et degré (0 à 100 %)
  function chainWhy(r, n) {
    return (r.points || []).filter(p => p.level && p.level !== 'calme').slice(0, n || 3).map(p => {
      const crit = chainLeaves(p.explication).filter(e => e.degre > 0 && !e.absente).sort((a, b) => b.degre - a.degre).slice(0, 2)
        .map(e => `${e.label} = ${e.valeur == null ? '?' : e.valeur} (${Math.round(e.degre * 100)} %)`);
      return `${p.nom}${p.dep ? ' (' + p.dep + ')' : ''} : ${crit.join(' ; ') || 'conditions réunies'}`;
    });
  }
  const isComposed = p => !!p && (p.indicators || []).some(i => i.source === 'chain');
  // Les familles reprennent celles des scénarios types quand le scénario est le même : une tempête = un seul signal
  // d'anticipation (voir le robot), et les hausses apprises sur les dossiers « tempête » servent aux deux.
  const CHAIN_FAMILIES = { TEMPETE_HAB: 'Demande · tempête', VERGLAS_AUTO: 'Demande · neige et verglas', CRUE_HAB: 'Demande · crue',
    CANICULE_SANTE: 'Demande · canicule', FEU_HAB: 'Demande · feux de végétation', AEROPORT_TRAV: 'Demande · aérien' };
  // Une chaîne (définition config/foresight/chains/*.json ou résultat du moteur) → scénario « composé » enregistrable
  // tel quel dans ops_patterns (aucune colonne nouvelle : la source « chain » des indicateurs le distingue).
  function chainPattern(c) {
    const name = chainName(c), impacts = {};
    for (const i of c.impacts || []) if (i.plateau && Number.isFinite(+i.hausse)) impacts[i.plateau] = +i.hausse;
    const first = Object.keys(impacts)[0];
    const indicators = [
      I(`Chaîne « ${name} » en pré-alerte ou alerte (conditions réunies au même lieu)`, 'chain', 'prevision', { categories: [c.code], min_severity: 3 }, 3),
      I(`Chaîne « ${name} » à surveiller`, 'chain', 'prevision', { categories: [c.code], max_severity: 1 }, 1.5)];
    if (first) indicators.push(I(`Hausse naissante sur le plateau ${first}`, 'kpi', 'any', { desk: first }, 1));
    return { code: c.code, name: 'Chaîne · ' + name, family: CHAIN_FAMILIES[c.code] || 'Demande · ' + name, window_h: 72, threshold: 3, impacts, indicators };
  }
  // Les 6 chaînes France (étape 1) ; tests/test_coordination.py vérifie qu'elles suivent config/foresight/chains/*.json.
  const CHAINS_FR = [
    { code: 'TEMPETE_HAB', nom: { fr: 'Tempête, vent violent → habitation' }, impacts: [{ plateau: 'HAB', hausse: 60 }, { plateau: 'AUTO', hausse: 20 }] },
    { code: 'VERGLAS_AUTO', nom: { fr: 'Verglas, neige → automobile' }, impacts: [{ plateau: 'AUTO', hausse: 70 }] },
    { code: 'FEU_HAB', nom: { fr: 'Feu de végétation → habitation' }, impacts: [{ plateau: 'HAB', hausse: 30 }, { plateau: 'TRAV', hausse: 10 }] },
    { code: 'CRUE_HAB', nom: { fr: 'Fortes pluies, crue → habitation' }, impacts: [{ plateau: 'HAB', hausse: 80 }, { plateau: 'AUTO', hausse: 20 }] },
    { code: 'CANICULE_SANTE', nom: { fr: 'Canicule → santé' }, impacts: [{ plateau: 'SANTE', hausse: 30 }, { plateau: 'AUTO', hausse: 15 }] },
    { code: 'AEROPORT_TRAV', nom: { fr: 'Aéroport dégradé → assistance voyage' }, impacts: [{ plateau: 'TRAV', hausse: 40 }] }];

  /* ------------------------------------------------ scénarios types (centre d'assistance : habitation, auto, travel) */
  const I = (label, source, kind, o, weight) => Object.assign({ label, source, kind, weight }, o);
  // Familles distinctes par scénario : l'apprentissage (hausse observée sur les dossiers passés) ne mélange pas tempête et canicule.
  // Seuils : un indice seul met « à surveiller » ; la pré-alerte demande au moins deux indices qui convergent.
  const DEFAULT_PATTERNS = [
    { code: 'TEMPETE', name: 'Tempête, vent violent, orages', family: 'Demande · tempête', window_h: 48, threshold: 4, impacts: { HAB: 60, AUTO: 30 }, indicators: [
      I('Vigilance orange ou rouge vent / orages', 'event', 'prevision', { categories: ['storm'], min_severity: 3 }, 3),
      I('Vigilance jaune vent / orages', 'event', 'prevision', { categories: ['storm'], min_severity: 2, max_severity: 2 }, 1),
      I('Tempête ou orages annoncés dans l\'actualité', 'news', 'prevision', { words: ['tempête', 'vent violent', 'rafales', 'orage', 'storm', 'gale', 'gusts'] }, 1),
      I('Tempête ou orages en cours', 'event', 'fait', { categories: ['storm'], min_severity: 2 }, 2),
      I('Hausse naissante sur le plateau Habitation', 'kpi', 'any', { desk: 'HAB' }, 1)] },
    { code: 'CRUE', name: 'Crues, inondations, fortes pluies', family: 'Demande · crue', window_h: 72, threshold: 4, impacts: { HAB: 80, AUTO: 20 }, indicators: [
      I('Vigilance orange ou rouge crue / pluie-inondation', 'event', 'prevision', { categories: ['flood'], min_severity: 3 }, 3),
      I('Vigilance jaune crue / pluie-inondation', 'event', 'prevision', { categories: ['flood'], min_severity: 2, max_severity: 2 }, 1),
      I('Fortes pluies ou crue annoncées dans l\'actualité', 'news', 'prevision', { words: ['inondation', 'crue', 'pluies', 'pluie-inondation', 'flood', 'heavy rain'] }, 1),
      I('Inondation en cours', 'event', 'fait', { categories: ['flood'], min_severity: 2 }, 2),
      I('Hausse naissante sur le plateau Habitation', 'kpi', 'any', { desk: 'HAB' }, 1)] },
    { code: 'FROID', name: 'Neige, verglas, grand froid', family: 'Demande · neige et verglas', window_h: 48, threshold: 4, impacts: { AUTO: 70, HAB: 20 }, indicators: [
      I('Vigilance neige, verglas ou grand froid', 'event', 'prevision', { categories: ['storm', 'extreme_temp'], words: ['neige', 'verglas', 'froid', 'gel', 'snow', 'ice', 'cold', 'frost'], min_severity: 2 }, 3),
      I('Neige ou verglas annoncés dans l\'actualité', 'news', 'prevision', { words: ['neige', 'verglas', 'grand froid', 'snow', 'icy'] }, 1),
      I('Hausse naissante sur le plateau Auto', 'kpi', 'any', { desk: 'AUTO' }, 1)] },
    { code: 'CHALEUR', name: 'Canicule', family: 'Demande · canicule', window_h: 72, threshold: 4, impacts: { AUTO: 25, HAB: 10 }, indicators: [
      I('Vigilance canicule', 'event', 'prevision', { categories: ['extreme_temp'], words: ['canicule', 'chaleur', 'heat', 'high-temperature', 'high temperature'], min_severity: 2 }, 3),
      I('Canicule annoncée dans l\'actualité', 'news', 'prevision', { words: ['canicule', 'vague de chaleur', 'heatwave', 'heat wave'] }, 1),
      I('Hausse naissante sur le plateau Auto', 'kpi', 'any', { desk: 'AUTO' }, 1)] },
    { code: 'DEPARTS', name: 'Grands départs, week-ends prolongés', family: 'Demande · trafic', window_h: 72, threshold: 4, impacts: { AUTO: 40, TRAV: 15 }, indicators: [
      I('Jour férié dans les 3 jours', 'calendar', 'prevision', { categories: ['holiday'] }, 2),
      I('Perturbations routières Bison Futé', 'event', 'any', { sources: ['Bison Futé'] }, 2),
      I('Trafic chargé annoncé dans l\'actualité', 'news', 'prevision', { words: ['bouchon', 'chassé-croisé', 'grands départs', 'bison futé', 'trafic', 'embouteillage'] }, 1),
      I('Hausse naissante sur le plateau Auto', 'kpi', 'any', { desk: 'AUTO' }, 1)] },
    // v0.181 (Stef, 22/12) : seules deux familles de grèves comptent, triées par veille/greves.py ; le reste est écarté
    { code: 'GREVE', name: 'Grosse grève dans les transports', family: 'Demande · grève', window_h: 72, threshold: 4, impacts: { TRAV: 50, AUTO: 15 }, indicators: [
      I('Grosse grève des transports inscrite à l\'agenda', 'calendar', 'prevision', { strike: 'transport' }, 3),
      I('Grosse grève des transports dans l\'actualité', 'news', 'any', { strike: 'transport' }, 2),
      I('Grosse grève des transports en cours', 'event', 'any', { strike: 'transport' }, 2),
      I('Hausse naissante sur le plateau Travel', 'kpi', 'any', { desk: 'TRAV' }, 1)] },
    { code: 'GREVE_EMEUTES', name: 'Mobilisation massive : risque d\'émeutes', family: 'Demande · troubles sociaux', window_h: 72, threshold: 4, impacts: { SUR: 40, TRAV: 25, AUTO: 15 }, indicators: [
      I('Grève générale ou nationale inscrite à l\'agenda', 'calendar', 'prevision', { strike: 'massive' }, 2),
      I('Mobilisation massive dans l\'actualité', 'news', 'any', { strike: 'massive' }, 2),
      I('Mobilisation massive constatée', 'event', 'any', { strike: 'massive' }, 2),
      I('Émeutes, heurts ou pillages en cours', 'event', 'fait', { categories: ['unrest'], min_severity: 2, words: ['émeute', 'heurts', 'affrontements', 'pillage', 'barricade', 'gaz lacrymogène', 'interpellations', 'violences urbaines', 'riot', 'clashes', 'looting', 'tear gas', 'disturbios', 'scontri', 'ausschreitungen'] }, 2)] },
    { code: 'ETRANGER', name: 'Crise à l\'étranger (voyageurs)', family: 'Demande · crise à l\'étranger', window_h: 48, threshold: 4, impacts: { TRAV: 60 }, indicators: [
      I('Événement grave à l\'étranger', 'event', 'any', { scope: 'abroad', categories: ['terrorism', 'armed_conflict', 'attack', 'earthquake', 'cyclone', 'volcano', 'unrest'], min_severity: 3 }, 3),
      I('Fermetures d\'aéroports, vols annulés, évacuations', 'news', 'any', { scope: 'all', words: ['aéroport fermé', 'vols annulés', 'évacuation', 'rapatriement', 'airport closed', 'flights cancelled', 'evacuation', 'airspace'] }, 2),
      I('Hausse naissante sur le plateau Travel', 'kpi', 'any', { desk: 'TRAV' }, 1)] },
    // Scénarios « capacité » : impacts = baisse de capacité en % (pas de hausse de la demande)
    { code: 'CAPA_PRESTA', name: 'Grève ou défaillance des prestataires (dépanneurs, artisans)', family: 'Capacité · prestataires', effect: 'capacite', window_h: 72, threshold: 4, impacts: { AUTO: 40, HAB: 20 }, indicators: [
      I('Signal interne : préavis ou défaillance d\'un prestataire', 'signal', 'any', { scope: 'all', words: ['grève', 'préavis', 'dépanneur', 'remorqu', 'prestataire', 'artisan', 'réseau'] }, 3),
      I('Grève des dépanneurs ou artisans dans l\'actualité', 'news', 'any', { words: ['dépanneurs', 'remorqueurs', 'garagistes', 'artisans', 'tow truck'] }, 1),
      I('Grève inscrite à l\'agenda', 'calendar', 'prevision', { categories: ['strike'] }, 1)] },
    { code: 'CAPA_TEL', name: 'Panne téléphonie, réseau ou informatique', family: 'Capacité · panne téléphonie', effect: 'capacite', window_h: 24, threshold: 4, impacts: { HAB: 50, AUTO: 50, TRAV: 50 }, indicators: [
      I('Signal interne : panne téléphonie, SVI ou informatique', 'signal', 'any', { scope: 'all', words: ['panne', 'téléphonie', 'acd', 'svi', 'informatique', 'réseau', 'outage', 'incident technique'] }, 3),
      I('Panne d\'un opérateur ou cyberattaque en cours', 'event', 'any', { categories: ['cyber', 'infrastructure'], words: ['panne', 'outage', 'opérateur', 'orange', 'sfr', 'bouygues', 'free', 'réseau', 'cyber', 'rançongiciel', 'ransomware'] }, 2),
      I('Panne d\'opérateur annoncée dans l\'actualité', 'news', 'any', { words: ['panne géante', 'panne opérateur', 'panne réseau', 'appels d\'urgence', 'outage', 'cyberattaque'] }, 1)] },
    { code: 'CAPA_SANTE', name: 'Épidémie chez les agents (grippe, gastro, Covid)', family: 'Capacité · absentéisme', effect: 'capacite', window_h: 168, threshold: 4, impacts: { HAB: 15, AUTO: 15, TRAV: 15 }, indicators: [
      I('Signal interne : absentéisme en hausse', 'signal', 'any', { scope: 'all', words: ['absentéisme', 'absences', 'malades', 'arrêts maladie', 'épidémie'] }, 3),
      I('Épidémie saisonnière annoncée', 'news', 'any', { words: ['grippe', 'épidémie', 'gastro', 'bronchiolite', 'covid', 'santé publique france'] }, 2),
      I('Alerte sanitaire dans les pays suivis', 'event', 'any', { categories: ['health'] }, 1)] },
    // Scénarios « composés » : un par chaîne de risque (conditions physiques prévues au même lieu, dans la même fenêtre)
    ...CHAINS_FR.map(chainPattern)];

  /* v0.103 (P0 n° 2, reste) : recalage des seuils des scénarios sur leurs bilans. Rien n'est changé d'office : une
     proposition par scénario, que l'administrateur applique ou non (onglet Bilan). Mesure : bilans dont l'impact a pu
     être mesuré sur les KPI (confirmé, faible, non) et retours des plateaux.
     - seuil + 1 : au moins la moitié des pré-alertes mesurées sans impact, ou la moitié des retours « pas pertinent » ;
     - seuil − 1 (jamais sous 2) : 70 % d'impacts confirmés mais une avance médiane sous 12 h (on prévient trop tard).
     En dessous de RECAL_MIN bilans mesurés : trop tôt pour conclure. */
  const RECAL_MIN = 6;
  function recalage(sigs, fb, patterns) {
    const byCode = {}, out = [];
    (sigs || []).forEach(s => { const ev = s.evidence || {}; if (ev.pattern && ev.outcome) (byCode[ev.pattern] = byCode[ev.pattern] || []).push(s); });
    const med = xs => { const v = xs.filter(x => x != null && Number.isFinite(+x)).map(Number).sort((a, b) => a - b); if (!v.length) return null; const m = v.length >> 1; return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2; };
    Object.entries(byCode).forEach(([code, list]) => {
      const p = (patterns || []).find(x => x.code === code) || DEFAULT_PATTERNS.find(x => x.code === code) || {};
      const thr = +p.threshold || 4;
      const m = list.filter(s => ['confirme', 'faible', 'non'].includes(s.evidence.outcome.verdict));
      const ids = new Set(list.map(s => s.id)), ans = (fb || []).filter(f => ids.has(f.signal_id) && f.verdict);
      const ok = m.filter(s => s.evidence.outcome.verdict === 'confirme').length, no = m.filter(s => s.evidence.outcome.verdict === 'non').length;
      const irr = ans.filter(f => f.verdict === 'irrelevant').length, lead = med(m.filter(s => s.evidence.outcome.verdict === 'confirme').map(s => s.evidence.outcome.lead_h));
      const row = { code, name: p.name || code, id: p.id || null, measured: m.length, confirmed: ok, without: no, answers: ans.length, irrelevant: irr,
        lead_h: lead, threshold: thr, proposed: null, reason: '' };
      if (m.length < RECAL_MIN) row.reason = 'trop tôt pour conclure';
      else if (no / m.length >= 0.5 || (ans.length >= 3 && irr / ans.length >= 0.5)) {
        row.proposed = thr + 1;
        row.reason = no / m.length >= 0.5 ? `${no} pré-alerte(s) sur ${m.length} sans impact mesuré` : `${irr} retour(s) « pas pertinent » sur ${ans.length}`;
      } else if (ok / m.length >= 0.7 && lead != null && lead < 12 && thr > 2) {
        row.proposed = Math.max(2, thr - 1);
        row.reason = `fiable (${ok} impact(s) sur ${m.length}) mais avance médiane de ${Math.round(lead)} h seulement`;
      } else row.reason = 'seuil adapté';
      out.push(row);
    });
    return out.sort((a, b) => (b.proposed != null) - (a.proposed != null) || b.measured - a.measured);
  }

  /* v0.134 : risques de la matrice Angor (catégories de la carte) que met en jeu un scénario, pour l'envoi aux plateaux
     qui suivent ces risques : catégories filtrées par ses indicateurs, agenda des grèves → troubles civils, chaînes de
     risque → leur aléa, et catégories des événements et actualités qui l'ont réellement déclenché. */
  const ANGOR = ['armed_conflict', 'attack', 'terrorism', 'crime', 'unrest', 'political', 'earthquake', 'cyclone', 'storm', 'flood', 'wildfire',
    'volcano', 'drought', 'landslide', 'extreme_temp', 'health', 'cyber', 'infrastructure', 'diplomatic'];
  const CAL_RISK = { strike: 'unrest' };
  const CHAIN_RISK = { TEMPETE_HAB: ['storm'], VERGLAS_AUTO: ['extreme_temp', 'storm'], FEU_HAB: ['wildfire'], CRUE_HAB: ['flood'],
    CANICULE_SANTE: ['extreme_temp', 'health'], AEROPORT_TRAV: ['infrastructure'] };
  function patternRisks(p, hits) {
    const out = new Set();
    (p.indicators || []).forEach(i => {
      (i.categories || []).forEach(c => { if (ANGOR.includes(c)) out.add(c); if (CAL_RISK[c]) out.add(CAL_RISK[c]); });
      if (i.strike) out.add('unrest');
      if (i.source === 'chain') (CHAIN_RISK[(i.categories || [])[0]] || CHAIN_RISK[p.code] || []).forEach(c => out.add(c));
    });
    (hits || []).flatMap(h => h.items || []).forEach(x => {
      if ((x.origin === 'event' || x.origin === 'news') && ANGOR.includes(x.category)) out.add(x.category);
      if (x.origin === 'chain') (CHAIN_RISK[x.chain] || []).forEach(c => out.add(c));
    });
    return ANGOR.filter(c => out.has(c));
  }

  // lignes ops_patterns envoyées en un seul POST : Supabase (PostgREST) exige les mêmes colonnes sur chaque ligne
  // (« All object keys must match »), or certains scénarios types ont un « effect » et d'autres non (v0.164)
  function patternRows(list, orgId) {
    return (list || []).map(p => ({ org_id: orgId, code: p.code, name: p.name, family: p.family || null,
      window_h: p.window_h || 48, threshold: p.threshold || 4, indicators: p.indicators || [], impacts: p.impacts || {},
      effect: p.effect || 'demande' }));
  }

  /* v0.227 : vie d'une pré-alerte envoyée (evidence.suivi, écrit par veille/coordination_suivi.py).
     Renvoie { code, label, cls, hours, at } : active, reprise, levee, courte (levée en moins de 6 h), finie ; null si ce n'est pas une pré-alerte. */
  function life(s, now) {
    const e = (s || {}).evidence || {}, f = e.suivi || {}, L = f.levee;
    if (!e.pattern || !String(s.source || '').startsWith('Anticipation · ') || e.withdrawn) return null;
    const end = ts(e.until) || (ts(s.expected_at) || ts(s.created_at)) + (e.window_h || 48) * H;
    if (L) return L.heures < 6 ? { code: 'courte', label: 'Levée, courte durée', cls: 'lifted', hours: L.heures, at: L.at } : { code: 'levee', label: 'Levée', cls: 'lifted', hours: L.heures, at: L.at };
    if (end <= (now || Date.now())) return { code: 'finie', label: 'Période terminée', cls: 'ignored', at: new Date(end).toISOString() };
    return f.reprise ? { code: 'reprise', label: 'Active, reprise', cls: 'active', at: f.reprise } : { code: 'active', label: 'Active', cls: 'active' };
  }
  root.AngorAnticipation = { life, stageOf, frRegion, frRegions, covered, replay, indices, evaluate, matchedWord, indicatorsOf, strength, ZONE_KM, NEAR_KM, NEAR, apart, reachKm, covers, openAreas, reference, matches, DEFAULT_PATTERNS, WARNING_SOURCES, chainPattern, chainWhy, patternRows,
    isComposed, CHAINS_FR, CHAIN_FAMILIES, mergeLearned, measuredSamples, recalage, RECAL_MIN, patternRisks, ANGOR_RISKS: ANGOR };
  if (typeof module !== 'undefined') module.exports = root.AngorAnticipation;
})(typeof window !== 'undefined' ? window : globalThis);
