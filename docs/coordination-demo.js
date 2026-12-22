/* Angor Coordination – jeu de démonstration « 4 plateaux » (v0.156), lancé depuis les Réglages (onglet Organisation & e-mails).
   Prépare, dans l'organisation ouverte, tout le circuit d'alerte pour quatre métiers de l'assistance :
   - HAB Habitation : tempêtes, inondations, coupures d'électricité… (assurance et assistance habitation) ;
   - AUTO Automobile : intempéries, routes coupées, travaux, blocages (assurance et assistance automobile) ;
   - TRAV Travel : vols perturbés par tempêtes et volcans, aéroports touchés par un incident sécuritaire ou politique ;
   - SUR Sûreté : expatriés, voyageurs d'affaires et sites exposés (guerre, terrorisme, coup politique, couvre-feu,
     criminalité), pouvant mener à une mise à l'abri ou une évacuation.
   Pour chacun : un bundle de risques, des scénarios d'anticipation (catalogue type + 4 scénarios de démonstration à
   l'échelle mondiale), une liste d'envoi (l'adresse saisie), les alertes événements à partir de la gravité « élevée »
   (3 sur l'échelle 1 à 4, l'équivalent de 4/5) et les pré-alertes (indices combinés). Rien n'est supprimé ; ce qui existe
   déjà (plateau, scénario de même code, bundle de même nom) est mis à jour ou laissé tel quel. Aucune adresse n'est écrite
   dans le code : elle est saisie au lancement. */
(function () {
  'use strict';
  const I = (label, source, kind, o, weight) => Object.assign({ label, source, kind, weight }, o);
  const DESKS = [
    { code: 'HAB', name: 'Habitation', base_capacity: 60 },
    { code: 'AUTO', name: 'Automobile', base_capacity: 80 },
    { code: 'TRAV', name: 'Travel', base_capacity: 40 },
    { code: 'SUR', name: 'Sûreté', base_capacity: 20 }];
  const BUNDLES = {
    HAB: { name: 'Démo · Habitation', note: 'Assurance et assistance habitation : tempêtes, inondations, feux, températures extrêmes, séismes, glissements de terrain, coupures d\'électricité et de réseaux.',
      risks: ['storm', 'flood', 'wildfire', 'extreme_temp', 'cyclone', 'earthquake', 'landslide', 'infrastructure'] },
    AUTO: { name: 'Démo · Automobile', note: 'Assurance et assistance automobile : intempéries, inondations, neige et verglas, routes coupées, travaux, blocages et manifestations.',
      risks: ['storm', 'flood', 'extreme_temp', 'landslide', 'wildfire', 'infrastructure', 'unrest'] },
    TRAV: { name: 'Démo · Travel', note: 'Assurance et assistance voyage : vols perturbés (tempêtes, cyclones, volcans, séismes), aéroports touchés par un incident sécuritaire ou géopolitique, épidémies.',
      risks: ['storm', 'cyclone', 'volcano', 'earthquake', 'health', 'unrest', 'terrorism', 'attack', 'political', 'armed_conflict', 'infrastructure', 'diplomatic'] },
    SUR: { name: 'Démo · Sûreté', note: 'Expatriés, voyageurs d\'affaires et sites : guerre, terrorisme, attaques, crise politique, couvre-feu, criminalité, catastrophes pouvant imposer une mise à l\'abri ou une évacuation.',
      risks: ['armed_conflict', 'terrorism', 'attack', 'political', 'unrest', 'crime', 'diplomatic', 'earthquake', 'cyclone', 'volcano'] } };
  // zones : habitation et automobile suivies en Europe de l'Ouest (portefeuille domestique), travel et sûreté partout
  const ZONES = { HAB: ['weu'], AUTO: ['weu'], TRAV: [], SUR: [] };
  const PATTERNS = [
    { code: 'DEMO_COUPURE', name: 'Coupures d\'électricité et de réseaux étendues', family: 'Demande · coupure d\'électricité', window_h: 48, threshold: 4, impacts: { HAB: 30 }, indicators: [
      I('Panne d\'électricité ou de réseau en cours', 'event', 'any', { scope: 'all', categories: ['infrastructure'], words: ['électricité', 'coupure de courant', 'panne de courant', 'panne d\'électricité', 'blackout', 'power outage', 'power cut', 'apagón', 'apagao'], min_severity: 2 }, 3),
      I('Tempête ou vague de froid ou de chaleur qui menace le réseau', 'event', 'prevision', { scope: 'all', categories: ['storm', 'extreme_temp', 'cyclone'], min_severity: 3 }, 2),
      I('Coupures annoncées dans l\'actualité', 'news', 'any', { scope: 'all', words: ['coupure d\'électricité', 'foyers privés d\'électricité', 'power outage', 'without power', 'load shedding', 'sin luz'] }, 1)] },
    { code: 'DEMO_ROUTES', name: 'Routes coupées, travaux, blocages', family: 'Demande · routes coupées', window_h: 48, threshold: 4, impacts: { AUTO: 35 }, indicators: [
      I('Route ou autoroute coupée (intempéries, accident, glissement)', 'event', 'any', { scope: 'all', categories: ['infrastructure', 'landslide', 'flood', 'storm'], words: ['route', 'autoroute', 'road', 'highway', 'motorway', 'carretera', 'rodovia', 'fermée', 'closed', 'cortada'], min_severity: 2 }, 3),
      I('Blocages ou manifestations sur les axes', 'event', 'any', { scope: 'all', categories: ['unrest'], words: ['blocage', 'barrage', 'blockade', 'roadblock', 'bloqueo', 'piquete'] }, 2),
      I('Travaux ou fermetures annoncés', 'news', 'prevision', { scope: 'all', words: ['travaux', 'fermeture', 'déviation', 'roadworks', 'road closure', 'detour', 'obras'] }, 1)] },
    { code: 'DEMO_AERIEN', name: 'Vols perturbés : tempêtes, volcans, espace aérien', family: 'Demande · perturbations aériennes', window_h: 48, threshold: 4, impacts: { TRAV: 50 }, indicators: [
      I('Tempête, cyclone ou éruption volcanique', 'event', 'any', { scope: 'all', categories: ['storm', 'cyclone', 'volcano'], min_severity: 3 }, 3),
      I('Incident sécuritaire ou géopolitique près d\'un aéroport', 'event', 'any', { scope: 'all', categories: ['terrorism', 'attack', 'armed_conflict', 'political'], words: ['aéroport', 'airport', 'aeropuerto', 'aeroporto', 'airspace', 'espace aérien'], min_severity: 3 }, 3),
      I('Vols annulés ou aéroport fermé dans l\'actualité', 'news', 'any', { scope: 'all', words: ['vols annulés', 'aéroport fermé', 'flights cancelled', 'flights canceled', 'airport closed', 'airspace closed', 'ash cloud', 'vuelos cancelados', 'voos cancelados'] }, 2)] },
    { code: 'DEMO_EVAC', name: 'Dégradation sécuritaire : mise à l\'abri ou évacuation', family: 'Demande · évacuation et mise à l\'abri', window_h: 72, threshold: 4, impacts: { SUR: 70, TRAV: 25 }, indicators: [
      I('Conflit, attentat ou attaque grave', 'event', 'any', { scope: 'all', categories: ['armed_conflict', 'terrorism', 'attack'], min_severity: 3 }, 3),
      I('Crise politique, coup d\'État ou troubles graves', 'event', 'any', { scope: 'all', categories: ['political', 'unrest'], min_severity: 3 }, 2),
      I('Couvre-feu, état d\'urgence ou évacuation annoncés', 'news', 'any', { scope: 'all', words: ['couvre-feu', 'état d\'urgence', 'évacuation', 'curfew', 'state of emergency', 'evacuation', 'toque de queda', 'estado de emergencia', 'coup'] }, 2),
      I('Criminalité violente en hausse (enlèvements, extorsion)', 'event', 'any', { scope: 'all', categories: ['crime'], min_severity: 3 }, 1)] }];

  async function run({ A, org, desks, recipient, lang }) {
    const q = encodeURIComponent, log = [];
    // 1. leviers et RACI de la maquette (seulement si l'organisation n'en a pas) ; crée HAB, AUTO, TRAV si aucun plateau
    try { await A.rpc('ops_seed_org', { p_org: org.id }); } catch (e) { /* droits ou fonction absents : on continue */ }
    let all = await A.rest(`ops_desks?select=id,code,name,active,base_capacity&org_id=eq.${q(org.id)}`);
    // 2. les quatre plateaux (créés s'ils manquent, réactivés sinon)
    for (const d of DESKS) {
      const cur = all.find(x => x.code === d.code);
      if (!cur) { const [n] = await A.rest('ops_desks', { method: 'POST', body: Object.assign({ org_id: org.id }, d), headers: { Prefer: 'return=representation' } }); all.push(n); log.push('plateau ' + d.code + ' créé'); }
      else if (cur.active === false) await A.rest(`ops_desks?id=eq.${q(cur.id)}`, { method: 'PATCH', body: { active: true } });
    }
    // 3. scénarios : catalogue type + scénarios de démonstration (un code existant n'est pas remplacé)
    const D = ((window.AngorAnticipation || {}).DEFAULT_PATTERNS || []).concat(PATTERNS);
    await A.rest('ops_patterns?on_conflict=org_id,code', { method: 'POST', body: window.AngorAnticipation.patternRows(D, org.id), headers: { Prefer: 'resolution=ignore-duplicates,return=minimal' } });
    // 4. bundles, listes d'envoi et seuils de chaque plateau, anticipation automatique
    const [fresh] = await A.rest(`ops_orgs?select=settings&id=eq.${q(org.id)}`);
    const st = Object.assign({}, (fresh || org).settings || {});
    const bl = (st.risk_bundles || []).filter(b => !Object.values(BUNDLES).some(x => x.name === b.name));
    const ids = {};
    Object.entries(BUNDLES).forEach(([code, b]) => { const id = 'rb_demo_' + code.toLowerCase(); ids[code] = id; bl.push(Object.assign({ id, families: [] }, b)); });
    const da = Object.assign({}, st.desk_alerts || {});
    DESKS.forEach(d => {
      const row = all.find(x => x.code === d.code); if (!row) return;
      da[row.id] = { emails: [recipient], lang: lang || '', regions: ZONES[d.code], countries: [], mode: 'pick', bundles: [ids[d.code]], families: [], risks: [],
        impact: true, events: { on: true, min_sev: 3 }, patterns: [], sets: [] };
    });
    const families = [...new Set([...(st.families || []), ...D.map(p => p.family).filter(Boolean)])];
    await A.rest(`ops_orgs?id=eq.${q(org.id)}`, { method: 'PATCH', body: { settings: Object.assign(st, { risk_bundles: bl, desk_alerts: da, auto_anticipation: true, families }) } });
    return log;
  }
  window.AngorDemo = { run, DESKS, BUNDLES, PATTERNS, ZONES };
})();
