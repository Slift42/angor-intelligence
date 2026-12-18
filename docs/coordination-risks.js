/* Angor Coordination – catalogue des risques que suivent les plateaux (v0.134).
   Les risques sont ceux de la matrice Angor : les catégories d'événements de la carte (veille/model.py, CATEGORIES ;
   « Autre » exclu). Les 6 familles Angor (GROUPS) sont fournies d'office ; chaque organisation peut créer ses propres
   familles (settings.risk_families) et ses bundles (settings.risk_bundles = familles + risques un par un), puis les
   attribuer à ses plateaux. Chaque risque porte une description, montrée en infobulle partout où on le choisit.
   tests/test_catalogue_risques.py vérifie que la liste suit veille/model.py. */
(function () {
  'use strict';
  const RISKS = {
    attack: { g: 'security', fr: 'Attaque / attentat', en: 'Attack / bombing',
      d_fr: "Attaque violente ponctuelle contre des personnes ou des lieux : attentat à l'explosif, fusillade, attaque au couteau, voiture-bélier, incendie criminel.",
      d_en: 'A one-off violent attack on people or places: bombing, shooting, knife attack, vehicle ramming, arson.' },
    terrorism: { g: 'security', fr: 'Terrorisme', en: 'Terrorism',
      d_fr: 'Actes et menaces terroristes revendiqués ou attribués, arrestations et alertes liées (relèvement du niveau Vigipirate, menace sur un événement…).',
      d_en: 'Claimed or attributed terrorist acts and threats, related arrests and alerts (raised national threat level, threat to an event…).' },
    armed_conflict: { g: 'security', fr: 'Conflit armé', en: 'Armed conflict',
      d_fr: 'Combats entre forces armées ou groupes armés : frappes, offensives, bombardements, tirs de missiles ou de drones.',
      d_en: 'Fighting between armed forces or groups: strikes, offensives, shelling, missile or drone fire.' },
    crime: { g: 'security', fr: 'Criminalité', en: 'Crime',
      d_fr: 'Criminalité grave : enlèvements, homicides, vols avec violence, règlements de comptes, trafics.',
      d_en: 'Serious crime: kidnappings, homicides, violent robbery, gang killings, trafficking.' },
    unrest: { g: 'political', fr: 'Troubles civils', en: 'Civil unrest',
      d_fr: 'Manifestations, émeutes, grèves et blocages (routes, ports, raffineries, transports) qui perturbent la circulation et l\'activité.',
      d_en: 'Demonstrations, riots, strikes and blockades (roads, ports, refineries, transport) disrupting traffic and activity.' },
    political: { g: 'political', fr: 'Crise politique', en: 'Political crisis',
      d_fr: "Crise politique : coup d'État, état d'urgence, couvre-feu, chute de gouvernement, élection contestée.",
      d_en: 'Political crisis: coup, state of emergency, curfew, government collapse, contested election.' },
    storm: { g: 'natural', fr: 'Tempête', en: 'Severe storm',
      d_fr: 'Tempêtes, vents violents, orages, grêle, fortes chutes de neige : vigilances météo et dégâts constatés.',
      d_en: 'Storms, high winds, thunderstorms, hail, heavy snowfall: weather warnings and reported damage.' },
    flood: { g: 'natural', fr: 'Inondation', en: 'Flood',
      d_fr: 'Crues, inondations, submersions marines et fortes pluies, avec les vigilances crues.',
      d_en: 'River floods, flooding, coastal surges and heavy rain, with flood warnings.' },
    wildfire: { g: 'natural', fr: 'Feu de forêt', en: 'Wildfire',
      d_fr: "Feux de forêt et de végétation : départs de feu, évacuations, fumées et qualité de l'air. Un incendie de bâtiment ou d'usine relève d'« Infrastructure ».",
      d_en: 'Forest and vegetation fires: outbreaks, evacuations, smoke and air quality. A building or plant fire falls under “Infrastructure”.' },
    extreme_temp: { g: 'natural', fr: 'Température extrême', en: 'Extreme temperature',
      d_fr: 'Canicule, grand froid, verglas : températures dangereuses pour les personnes, les véhicules et les réseaux.',
      d_en: 'Heatwave, extreme cold, black ice: temperatures dangerous for people, vehicles and networks.' },
    earthquake: { g: 'natural', fr: 'Séisme', en: 'Earthquake',
      d_fr: 'Séismes et répliques, avec la magnitude, l\'intensité ressentie et les dégâts signalés.',
      d_en: 'Earthquakes and aftershocks, with magnitude, felt intensity and reported damage.' },
    cyclone: { g: 'natural', fr: 'Cyclone', en: 'Tropical cyclone',
      d_fr: 'Cyclones, ouragans et typhons : trajectoire prévue, vents, pluies et submersion.',
      d_en: 'Tropical cyclones, hurricanes and typhoons: forecast track, winds, rain and storm surge.' },
    volcano: { g: 'natural', fr: 'Volcan', en: 'Volcano',
      d_fr: 'Éruptions et alertes volcaniques, nuages de cendres qui perturbent le trafic aérien.',
      d_en: 'Volcanic eruptions and alerts, ash clouds disrupting air traffic.' },
    landslide: { g: 'natural', fr: 'Glissement de terrain', en: 'Landslide',
      d_fr: 'Glissements de terrain, coulées de boue, éboulements et effondrements de terrain.',
      d_en: 'Landslides, mudflows, rockfalls and ground collapses.' },
    drought: { g: 'natural', fr: 'Sécheresse', en: 'Drought',
      d_fr: "Sécheresse : restrictions d'eau, pénuries, effets sur l'agriculture et l'énergie.",
      d_en: 'Drought: water restrictions, shortages, effects on farming and energy.' },
    health: { g: 'health', fr: 'Épidémie', en: 'Disease outbreak',
      d_fr: "Épidémies et alertes sanitaires : maladies infectieuses, contaminations alimentaires ou de l'eau, alertes de l'OMS.",
      d_en: 'Disease outbreaks and health alerts: infectious diseases, food or water contamination, WHO alerts.' },
    infrastructure: { g: 'infrastructure', fr: 'Infrastructure', en: 'Infrastructure',
      d_fr: "Pannes et accidents d'infrastructures : électricité, télécoms, transports, incendie de bâtiment ou d'usine, explosion, accident industriel, effondrement.",
      d_en: 'Infrastructure failures and accidents: power, telecoms, transport, building or plant fire, explosion, industrial accident, collapse.' },
    cyber: { g: 'infrastructure', fr: 'Cyber', en: 'Cyber',
      d_fr: 'Cyberattaques, rançongiciels, fuites de données, campagnes visant des entreprises, des administrations ou des services en ligne.',
      d_en: 'Cyberattacks, ransomware, data leaks, campaigns targeting companies, administrations or online services.' },
    diplomatic: { g: 'diplomatic', fr: 'Diplomatie / politique', en: 'Diplomatic / political',
      d_fr: 'Décisions diplomatiques et politiques : sanctions, rupture de relations, élections, démissions, sommets.',
      d_en: 'Diplomatic and political decisions: sanctions, severed relations, elections, resignations, summits.' },
  };
  const GROUPS = [
    ['security', 'Sécurité & conflits', 'Security & conflict'], ['political', 'Politique & troubles', 'Political & unrest'],
    ['natural', 'Catastrophes naturelles', 'Natural hazards'], ['health', 'Santé', 'Health'],
    ['infrastructure', 'Infrastructures & cyber', 'Infrastructure & cyber'], ['diplomatic', 'Diplomatie & politique', 'Diplomacy & politics']];
  // familles Angor fournies d'office (id « angor: »), non modifiables ; les familles de l'organisation les complètent
  const FAMILIES = GROUPS.map(([g, fr, en]) => ({ id: 'angor:' + g, fr, en, angor: true, risks: Object.keys(RISKS).filter(k => RISKS[k].g === g) }));
  const en = () => window.AngorLang === 'en';
  const name = id => RISKS[id] ? RISKS[id][en() ? 'en' : 'fr'] : id;
  const desc = id => RISKS[id] ? RISKS[id][en() ? 'd_en' : 'd_fr'] : '';
  /** familles disponibles pour une organisation : Angor puis les siennes ({id, name, note, risks}) */
  function families(settings) {
    const own = ((settings || {}).risk_families || []).map(f => ({ id: f.id, name: f.name, note: f.note || '', risks: (f.risks || []).filter(r => RISKS[r]), angor: false }));
    return [...FAMILIES.map(f => ({ id: f.id, name: en() ? f.en : f.fr, note: '', risks: f.risks, angor: true })), ...own];
  }
  /** risques d'un choix {bundles, families, risks} : l'union, sans doublon, dans l'ordre du catalogue */
  function expand(settings, pick) {
    const fams = families(settings), bundles = (settings || {}).risk_bundles || [], out = new Set(pick.risks || []);
    const addFam = id => { const f = fams.find(x => x.id === id); if (f) f.risks.forEach(r => out.add(r)); };
    (pick.families || []).forEach(addFam);
    (pick.bundles || []).forEach(id => { const b = bundles.find(x => x.id === id); if (b) { (b.families || []).forEach(addFam); (b.risks || []).forEach(r => out.add(r)); } });
    return Object.keys(RISKS).filter(r => out.has(r));
  }
  window.AngorRisks = { RISKS, GROUPS, FAMILIES, name, desc, families, expand };
})();
