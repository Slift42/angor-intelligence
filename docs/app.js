/* Angor Intelligence – application cartographique (Leaflet, sans framework)
   Démarre quand les données sont chargées (docs/vault.js : fichiers publics, ou coffre Supabase pour les comptes validés). */
(window.AngorVault ? window.AngorVault.ready : f => f())(function () {
  'use strict';

  const D = window.VS_DATA || null;
  const COUNTRIES = window.VS_COUNTRIES || { type: 'FeatureCollection', features: [] };
  const ICONS = window.VS_ICONS || {};
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* stockage indisponible */ } }
  };

  /* ------------------------------------------------------------------ textes */
  const I18N = {
    fr: {
      search_ph: 'Rechercher un pays, une ville, un événement… (Ctrl+K)', sr_quick: 'Accès rapide', sr_tabs: 'Onglets', sr_actions: 'Actions', sr_crises: 'En cours', sr_hot: 'Points chauds',
      act_buddy: 'Poser une question au Travel buddy', act_reliable: 'Mode fiable (activer ou couper)', act_theme: 'Thème clair ou sombre', act_lang: 'Passer en anglais', act_help: 'Aide', act_refresh: 'Recharger les données',
      crisis_major: 'Crise majeure', crisis_crisis: 'Crise', crisis_alert: 'Alerte', loading_archive: 'Chargement de l’historique…',
      pc_title: 'Contexte du lieu', pc_none: 'Aucun autre incident connu à moins de 25 km dans les 30 jours précédents.',
      pc_count: n => `${n} autre${n > 1 ? 's' : ''} incident${n > 1 ? 's' : ''} à moins de 25 km dans les 30 jours précédents`,
      pc_load: 'Afficher les incidents précédents',
      hot_title: 'Points chauds', hot_chip: 'point chaud', hot_n: n => `${n} familles de signaux convergent en 48 h`,
      hot_hint: 'Pays où au moins 3 natures de signaux indépendantes s’allument en 48 h : incidents de sécurité, aléas, santé, infrastructures, cyber, avis officiel relevé, chaîne de risque en pré-alerte.',
      hot_none: 'Aucun point chaud en ce moment.', hot_fam: { securite: 'Sécurité', avis: 'Avis officiel relevé', chaine: 'Chaîne de risque', aleas: 'Aléas naturels', sante: 'Santé', infrastructures: 'Infrastructures', cyber: 'Cyber' },
      hot_adv: (s, a, b) => `${s} : niveau ${a} → ${b}`, hot_chain: (c, p) => `${c}${p ? ' (' + p + ')' : ''}`,
      tab_brief: 'Mon briefing', br_since_visit: d => `Depuis votre dernière visite (${d})`, br_since_24h: 'Ces dernières 24 heures', br_since_7d: 'Ces 7 derniers jours',
      br_total: (a, b, c) => `${a} nouveauté(s) près de vos sites · ${b} pays qui bougent · ${c} événement(s) grave(s) dans vos pays`, br_nothing: 'Rien de nouveau : tout est calme sur vos sites et vos pays.', br_hot_only: n => `Rien de nouveau près de vos sites, mais ${n} de vos pays ${n > 1 ? 'sont des points chauds' : 'est un point chaud'}.`,
      br_mode_visit: 'Dernière visite', br_mode_24: '24 h', br_mode_7: '7 jours', br_first: 'Première visite sur cet appareil : voici les dernières 24 heures. La prochaine fois, vous ne verrez que ce qui a changé.',
      br_sites: 'Près de vos sites, trajets et points d’intérêt', br_sites_none: 'Rien de nouveau près de vos sites.', br_no_sites: 'Aucun site, trajet ni point d’intérêt enregistré : ajoutez-en dans « Mes analyses ».',
      br_near: (d, n) => `à ${d} km de ${n}`, br_countries: 'Niveaux de risque et avis officiels', br_countries_none: 'Aucun niveau de risque ni avis officiel n’a bougé.',
      br_visit_only: 'Les changements de niveau et d’avis se comparent à votre dernière visite : choisissez « Dernière visite ».', br_level: (a, b) => `Niveau ${a} → ${b}`,
      br_adv_new: (s, l) => `Nouvel avis ${s} : niveau ${l}`, br_adv_move: (s, a, b) => `Avis ${s} : niveau ${a} → ${b}`, br_adv_gone: s => `Avis ${s} levé`,
      br_serious: 'Événements graves dans vos pays', br_serious_none: 'Aucun nouvel événement grave dans vos pays.', br_watch_hint: 'Suivez des pays (étoile dans l’onglet Pays) ou enregistrez des sites pour voir ici leurs événements graves.',
      br_mark: 'Tout marquer comme lu', br_device: 'Votre dernière visite est gardée sur cet appareil.',
      tab_alerts: 'Alertes', tab_ongoing: 'En cours', tab_countries: 'Pays', tab_news: 'Fil', tab_sites: 'Sites et points d’intérêt', tab_buddy: 'Travel buddy',
      wtd_btn: 'Que faire ?', wtd_q: (t, p) => `Que faire face à : « ${t} »${p ? ' (' + p + ')' : ''} ?`, buddy_legend: 'Repères cités :',
      buddy_title: 'My travel buddy', buddy_ph: 'Votre question (pays, ville, trajet…)', buddy_send: 'Envoyer', buddy_clear: 'Effacer',
      buddy_hello: 'Bonjour ! Posez-moi une question sur une destination : sécurité, trajet, santé, tenue, usages, urgences… Je réponds à partir des avis officiels (MEAE, FCDO, US), des incidents récents et des fiches pays.',
      buddy_examples: ['Qu\'est-ce qui est prévu cette semaine près de mes sites ?', 'Quels vaccins faire avant d\'aller au Nigeria ?', 'Comment sécuriser mon trajet entre Lagos et Abuja ?', 'Quelle tenue porter en étant une femme en Indonésie ?', 'Numéros d\'urgence au Kenya ?'],
      buddy_thinking: 'Je rassemble les informations…', buddy_mode_ai: 'Réponse rédigée par IA à partir des données Angor – à vérifier', buddy_mode_local: 'Données Angor (sans IA)',
      buddy_ai_on: 'Assistant IA actif. Ne saisissez pas de données personnelles.', buddy_ai_off: 'Mode sans IA : réponses construites à partir des données Angor.', buddy_ai_down: 'Assistant IA indisponible : réponse construite à partir des données Angor.',
      legend: 'Légende',
      mp_spaces: 'Autres espaces', mp_profile: 'Profil d’affichage', prof_set: n => `Profil « ${n} » appliqué`,
      prof: { complet: 'Complet', plateau: 'Plateau', sites: 'Sûreté des sites', voyageurs: 'Voyageurs' },
      prof_d: { complet: 'Tous les espaces, comme avant.', plateau: 'Briefing, anticipation et pays : pour un plateau d’assistance.',
        sites: 'Vos sites d’abord : alertes de proximité et briefing des sites.', voyageurs: 'Pays, avis officiels et prestataires : préparer et suivre les déplacements.' },
      m_map: 'Carte', m_alerts: 'Alertes', m_ongoing: 'En cours', m_travel: 'Voyage', m_more: 'Plus', m_account: 'Mon compte', m_admin: 'Administration', m_legal: 'Informations légales',
      m_install: 'Installer l’application', layers_btn: 'Couches', offline: d => `Hors ligne : dernière situation enregistrée (${d}).`, off_age: a => `Mise à jour ${a} ; elle reprendra au retour du réseau.`,
      sc_title: 'Safety check', sc_safe: 'Je suis en sécurité', sc_help: 'J’ai besoin d’aide', sc_nc: 'Pas concerné', sc_later: 'Plus tard',
      sc_done: 'Réponse envoyée. Merci.', sc_err: 'Réponse non envoyée : vérifiez votre connexion.', sc_launch: 'Lancer un safety check',
      acc_login: 'Se connecter', acc_pending: 'Compte en attente de validation',
      am_account_sub: 'Profil, sites suivis, notifications, sécurité', am_ops: 'Angor Coordination', am_center: 'Centre de coordination',
      am_center_sub: 'Signaux à trier, dossiers en cours, pics d\'appels prévus, rapports', am_bo: 'Réglages de la Coordination',
      am_bo_sub: 'Organisation, équipe, plateaux et risques suivis, scénarios et plan de réponse', am_admin_sub: 'Comptes à valider, rôles, safety checks',
      am_to_validate: n => `${n} à valider`, am_logout: 'Se déconnecter', am_pending_sub: 'Votre demande est en cours d\'examen',
      am_roles: { admin: 'Administrateur', ops_admin: 'Administrateur des opérations', coordinator: 'Coordinateur', supervisor: 'Superviseur', agent: 'Agent', viewer: 'Lecteur' },
      am_platform: 'Administration de la plateforme', m_ops: 'Coordination',
      tab_agenda: 'Agenda', help: 'Aide', tab_reports: 'Rapports', tab_ew: 'Alerte précoce', tab_trends: 'Tendances · alerte précoce',
      notif_clear: 'Effacer les notifications', notif_clear_t: 'Remettre à zéro les pastilles de la Veille et de Mes analyses', notif_none: 'Aucune notification à effacer', notif_cleared: 'Compteur remis à zéro : seules les nouveautés seront comptées',
      sp_veille: 'Veille', sp_pays: 'Pays', sp_sites: 'Mes analyses', sp_anticipation: 'Anticipation', sp_prestataires: 'Prestataires', tab_providers: 'Annuaire des prestataires',
      pb_q: 'Nom, service, ville, note…', pb_country: 'Tous les pays', pb_cat: 'Toutes les catégories', pb_scope: { all: 'Tous', local: 'Locaux', regional: 'Régionaux', global: 'Mondiaux' },
      pb_scope1: { local: 'Local', regional: 'Régional', global: 'Mondial' }, pb_verified: 'Vérifiés par Angor seulement (niveaux A et B)',
      pb_n: n => `${n} prestataire${n > 1 ? 's' : ''}`, pb_empty: 'Aucun prestataire ne correspond à ces critères.', pb_world: 'Monde entier',
      pb_scope_hint: 'Local : un seul pays · Régional : une ou deux régions du monde · Mondial : trois régions ou plus.',
      pb_rank: 'Classement : niveau de fiabilité, puis qualité de la fiche. Aucune option payante.', pb_site: 'Site web', pb_sheet: 'Fiche',
      pb_open_country: 'Fiche pays', pb_all_country: 'Voir tous les prestataires du pays', pb_hq: 'siège',
      an_intro: 'Tableaux de bord : évolution des incidents par famille et par gravité, pays les plus touchés, contribution des sources, sur la période choisie.', an_open: 'Ouvrir les analyses',
      rel_on: n => `Mode fiable${n ? ` · ${n} détection(s) non recoupée(s) masquée(s)` : ''}`, rel_off: 'Toutes les détections (y compris non recoupées)',
      rel_title: 'Mode fiable : les détections automatiques de sources peu fiables (cotées D, E ou F) restent masquées tant qu’aucune autre source ne les confirme.',
      why_site: (s, km) => `À ${km} km de ${s}`, why_corr: (s, km) => `Sur votre trajet ${s} (${km} km)`, why_watch: 'Pays suivi',
      why_crisis: n => `Crise en cours · ${n} incidents liés`, why_crisis_upd: (n, st, a) => `Crise ${st} · ${n} incidents liés · mise à jour ${a}`, why_crisis_end: n => `Crise terminée · ${n} incidents liés · bilan disponible`,
      cr_upd_title: 'Mises à jour', cr_bilan: 'Bilan', cr_tracked: d => `Suivie depuis le ${d}`, cr_upd_last: a => `Mise à jour ${a}`,
      cr_st: { active: 'en cours', calmed: 'apaisée', ended: 'terminée' }, status_ended: 'Terminée', why_toll: 'Bilan humain signalé', why_multi: n => `Recoupé par ${n} sources`,
      why_risk: l => `Pays à risque ${l}`, why_official: 'Alerte officielle', why_verified: 'Vérifié par un analyste', why_doubt_ia: m => `Relu par l’IA : fait douteux, à vérifier${m ? ' · ' + m : ''}`, why_relu: (a, b) => `Relu par l’IA : gravité ${a} → ${b}`,
      sr_countries: 'Pays', sr_cities: 'Villes', sr_events: 'Incidents', sr_reports: 'Rapports', sr_sites: 'Mes sites',
      an_quick_ok: 'Valider', an_quick_false: 'Fausse alerte', sq_title: 'Qualité mesurée des sources', sq_hint: 'Fiches des 60 derniers jours · part recoupée par d’autres sources / part contredite (démenti, capteurs muets), et décisions de l’analyste. Poids : place de la source dans la note de risque des pays. ↓ : lettre de fiabilité abaissée, ↑ : relevée.', sq_row: (n, c, x) => `${n} fiches · ${c} % recoupées · ${x} % contredites`, sq_dec: (n, f) => `${n} décision(s) · ${f} % fausses`, sq_w: 'poids', an_menu: 'Mode analyste', an_save: n => `Enregistrer (${n})`,
      an_saved: 'Décisions enregistrées dans config/verified.json : double-cliquez sur publier.bat pour les appliquer.',
      rf_title: 'Actualiser : dernières données, ou lancer une collecte immédiate', rf_checking: 'Recherche des dernières données…',
      rf_new: 'Nouvelles données disponibles : rechargement…', rf_started: 'Collecte lancée : nouvelles données dans 5 minutes environ. La carte se mettra à jour toute seule.',
      rf_running: 'Une collecte est déjà en cours : la carte se mettra à jour dès qu’elle sera terminée.', rf_recent: 'Une collecte vient d’avoir lieu (il y a moins de 10 minutes) : les données sont à jour.',
      rf_uptodate: (a, b) => `Données à jour (collecte de ${a}). Prochaine collecte automatique vers ${b}. Connectez-vous pour lancer une collecte immédiate.`,
      rf_err: 'Collecte immédiate indisponible pour le moment.', rf_ready: 'Nouvelles données prêtes.', rf_show: 'Afficher', rf_wait: 'Collecte en cours…',
      tr_on: 'Traduction automatique activée', tr_off: 'Traduction automatique désactivée : titres dans leur langue d’origine',
      tr_title: 'Traduire automatiquement les titres dans la langue de la plateforme', tr_google: 'Traduire avec Google', tr_original: 'Texte original', tr_auto: 'traduction automatique',
      rep_hint: 'Les derniers rapports et analyses de fond sur les pays et les crises : think tanks, organisations internationales, ONG, cabinets. Titre, résumé de l’éditeur et lien vers la publication.',
      rep_ph: 'Rechercher un rapport, un pays, une organisation…', rep_all_geo: 'Tous pays et régions', rep_all_type: 'Tous producteurs', rep_all_theme: 'Tous thèmes',
      rep_days: n => `${n} derniers jours`, rep_count: (n, o) => `${n} publication(s) · ${o} producteur(s)`, rep_more: 'Afficher plus', rep_none: 'Aucun rapport pour ces critères.',
      sp_trafic: 'Trafic', tab_air: 'Aérien', tab_sea: 'Maritime',
      tr_air_intro: 'Suivi des vols en temps réel autour de la zone affichée sur la carte : déplacez ou zoomez la carte, les liens suivent. Utile pour vérifier une fermeture d\'espace aérien, un détournement, une évacuation ou une activité militaire.',
      tr_sea_intro: 'Suivi des navires (AIS) autour de la zone affichée : routes commerciales, détroits sensibles, ports. Utile pour la chaîne d\'approvisionnement, la piraterie et les zones de conflit maritime.',
      tr_view: 'Vue courante', tr_open: 'Ouvrir un traceur', tr_go: 'Ouvrir', tr_preview: 'Aperçu intégré', tr_zones: 'Zones d\'intérêt',
      tr_fr24: 'Référence grand public ; abonnement pour l\'historique et les alertes.', tr_adsbx: 'Données ADS-B non filtrées, y compris de nombreux vols militaires.',
      tr_adsblol: 'Réseau communautaire ouvert (licence ODbL), API gratuite.', tr_apl: 'Réseau communautaire, sans filtrage des vols militaires.',
      tr_mt: 'Référence AIS ; données détaillées et historique sur abonnement.', tr_vf: 'Alternative AIS, positions et escales.', tr_mst: 'Alternative AIS gratuite.',
      tr_embed_note: 'Si l\'aperçu reste vide, le service refuse l\'affichage intégré : utilisez « Ouvrir ».',
      tr_onmap: 'Sur la carte Angor', tr_l_emerg: 'En détresse (7500 / 7600 / 7700)', tr_l_mil: 'Militaires (monde)', tr_l_zones: 'Tous les vols des zones d\'intérêt',
      tr_snap: m => `Instantané d'il y a ${m} min (actualisé à chaque collecte, toutes les 30 min)`, tr_snap_missing: 'Instantané pas encore disponible : il apparaîtra après la prochaine collecte.',
      tr_mil: 'Aéronef militaire', tr_ground: 'au sol', tr_sq_hijack: '7500 – détournement', tr_sq_radio: '7600 – panne radio', tr_sq_emergency: '7700 – urgence',
      tr_l_baltic: 'Navires en Baltique (direct)', tr_ship_hint: 'AIS ouvert de Digitraffic (Finlande, CC BY 4.0), actualisé chaque minute : Baltique et golfe de Finlande. Autres mers : clé aisstream.io à brancher.',
      tr_ship_err: 'Digitraffic ne répond pas pour le moment : nouvel essai dans une minute.',
      tr_st_cargo: 'cargo', tr_st_tanker: 'pétrolier', tr_st_pass: 'passagers', tr_st_fish: 'pêche', tr_st_other: 'autre',
      tr_feed: 'Autres sources', tr_feed_on: p => `Flux branché : ${p}. Positions affichées sur la carte dès la prochaine version.`,
      tr_feed_air: 'Avions : adsb.lol (ODbL, sans inscription). Suivi en direct sur la carte possible avec OpenSky (compte gratuit, usage non commercial) ou un relais Supabase ; alertes de proximité de vos sites à venir.',
      tr_feed_sea: 'Navires : Digitraffic couvre la Baltique. Pour le monde entier : aisstream.io (clé gratuite) ou Global Fishing Watch (navires « éteints »), à brancher par le robot.',
      tz_ukraine: 'Ukraine', tz_levant: 'Levant', tz_gulf: 'Golfe', tz_sahel: 'Sahel', tz_redsea_air: 'Mer Rouge', tz_taiwan: 'Détroit de Taïwan', tz_baltic: 'Baltique',
      tz_bab: 'Bab el-Mandeb', tz_hormuz: 'Ormuz', tz_suez: 'Canal de Suez', tz_blacksea: 'Mer Noire', tz_guinea: 'Golfe de Guinée', tz_malacca: 'Malacca', tz_channel: 'Manche',
      ms_hint: 'Cochez plusieurs catégories pour superposer leurs courbes', ms_clear: 'Effacer', ci_title: 'Villes', ci_none: 'aucun incident', ci_low: 'activité faible', ci_mod: 'activité modérée', ci_high: 'activité élevée', ci_vhigh: 'activité très élevée', ci_capital: 'capitale', ci_level: 'niveau', ci_hint: 'Nombre = incidents à proximité sur 90 jours. Le détail (zones sensibles, conseils, aéroport, hôpitaux) est dans le rapport pays.',
      rep_loading: 'Chargement des rapports…', rep_missing: 'Rapports pas encore disponibles : le robot les rassemble toutes les 3 heures.', rep_country: 'Rapports récents', rep_all_country: 'Tous les rapports sur ce pays',
      rep_regions: { sahel: 'Sahel', horn: 'Corne de l’Afrique', great_lakes: 'Grands Lacs', west_africa: 'Afrique de l’Ouest', central_africa: 'Afrique centrale', north_africa: 'Afrique du Nord', middle_east: 'Moyen-Orient', gulf: 'Golfe et mer Rouge', balkans: 'Balkans', caucasus: 'Caucase', central_asia: 'Asie centrale', south_asia: 'Asie du Sud', southeast_asia: 'Asie du Sud-Est', indo_pacific: 'Indo-Pacifique', latin_america: 'Amérique latine', europe: 'Europe', arctic: 'Arctique' },
      rep_themes: { conflict: 'Conflits et sécurité', terrorism: 'Terrorisme', politics: 'Politique et gouvernance', economy: 'Économie', climate: 'Climat et environnement', food: 'Sécurité alimentaire', migration: 'Migrations et déplacements', crime: 'Criminalité organisée', cyber: 'Cyber et technologies', energy: 'Énergie et ressources', maritime: 'Maritime', health: 'Santé', rights: 'Droits humains', diplomacy: 'Diplomatie' },
      rep_types: { think_tank: 'Think tanks', io: 'Organisations internationales', ngo: 'ONG', gov: 'Agences publiques', consultancy: 'Cabinets', media: 'Revues spécialisées' },
      rep_regions_h: 'Régions', rep_countries_h: 'Pays',
      chrono_title: 'Chronologies de crise (30 j)', chrono_n: (a, b) => `${a} active${a > 1 ? 's' : ''} · ${b} au total`, chrono_all: 'Toutes', chrono_active: 'Actives',
      chrono_none: 'Aucune chronologie sur la période.', trend: { escalating: 'Escalade', stable: 'Stable', declining: 'Décrue', new: 'Nouvelle' },
      status_active: 'Active', status_calmed: 'Apaisée', chrono_days: n => `${n} jour${n > 1 ? 's' : ''}`, chrono_inc: n => `${n} incident${n > 1 ? 's' : ''}`,
      chrono_show: 'Afficher sur la carte', chrono_focus: t2 => `Chronologie affichée : ${t2}`, chrono_exit: 'Revenir à toutes les alertes',
      chrono_part: 'Fait partie de la chronologie', chrono_daily: 'Incidents par jour', chrono_timeline: 'Chronologie', sum_ai_crisis: 'Synthèse IA – à vérifier',
      n_sources: n => `${n} source${n > 1 ? 's' : ''}`, peak: 'Pic', max_sev: 'Gravité max',
      ag_hint: 'Jours fériés, élections et référendums nationaux, grandes fêtes religieuses et échéances ajoutées par l’analyste. Les rassemblements et fermetures peuvent perturber vos déplacements.',
      ag_range: { 7: '7 jours', 30: '30 jours', 90: '3 mois', 365: '12 mois' }, ag_scope_all: 'Tous les pays', ag_scope_watch: 'Mes pays suivis',
      ag_types: { holiday: 'Fériés', election: 'Élections', religious: 'Religieux', other: 'Analyste' }, ag_empty: 'Rien de prévu sur la période.',
      ag_loading: 'Chargement de l’agenda…', ag_missing: 'Agenda pas encore disponible : il sera créé à la prochaine collecte.',
      ag_world: 'Monde', ag_muslim: 'Pays à majorité musulmane', ag_month: 'date à préciser dans le mois', ag_year: 'Échéances sans date précise',
      ag_type: { holiday: 'Jour férié', election: 'Élection', religious: 'Fête religieuse', strike: 'Grève', summit: 'Sommet', anniversary: 'Anniversaire sensible', sport: 'Sport', other: 'Échéance' },
      upcoming: 'À venir (90 j)', no_upcoming: 'Rien de prévu dans nos sources.',
      pv_title: n => `${n} prestataire${n > 1 ? 's' : ''} de services disponible${n > 1 ? 's' : ''}`, pv_none: 'Aucun prestataire référencé pour ce pays.',
      pv_legend: 'Couleur : fiabilité du meilleur prestataire de la catégorie (vert = vérifié par Angor, rouge = non vérifié).',
      pv_join: 'Vous êtes prestataire ? Référencez-vous gratuitement', pv_unverified: 'non vérifié – à contacter séparément', pv_profile: 'Fiche',
      corridors: 'Trajets surveillés', add_corridor: 'Ajouter un trajet', cor_from: 'Départ (ville)', cor_to: 'Arrivée (ville)', cor_via: 'Étapes (facultatif, séparées par des virgules)',
      cor_buffer: 'Largeur de vigilance de part et d’autre (km)', cor_name: 'Nom du trajet', cor_draw: 'Tracer sur la carte', cor_draw_hint: 'Cliquez les étapes du trajet sur la carte, puis « Terminer ».',
      cor_finish: 'Terminer', cor_points: n => `${n} point${n > 1 ? 's' : ''}`, cor_saved: 'Trajet enregistré dans ce navigateur', cor_city_err: c => `Ville non reconnue : ${c}. Essayez une grande ville proche, ou tracez le trajet sur la carte.`,
      cor_km: n => `≈ ${n} km`, cor_hits: n => n ? `${n} alerte${n > 1 ? 's' : ''} le long du trajet` : 'Aucune alerte le long du trajet', cor_watch: 'Surveiller ce trajet',
      cor_hint: 'Un trajet surveillé est une bande de vigilance autour d’un itinéraire (ex. Lagos – Abuja). Les incidents dans cette bande sont signalés comme pour vos sites.',
      on_route: 'trajet',
      gng_open: 'Go / no-go guidé', gng_title: 'Go / no-go guidé', gng_intro: 'Répondez aux questions : la menace est calculée à partir des données Angor, la vulnérabilité à partir de vos réponses.',
      gng_country: 'Pays', gng_city: 'Ville principale', gng_from: 'Départ', gng_to: 'Retour', gng_eval: 'Évaluer', gng_cancel: 'Annuler',
      gng_threat: 'Menace', gng_vuln: 'Vulnérabilité', gng_resid: 'Risque résiduel', gng_factors: 'Facteurs de menace (données Angor)', gng_conditions: 'Conditions à remplir avant le départ',
      gng_noconds: 'Aucune condition supplémentaire : appliquer les mesures standard.', gng_brief: 'Ouvrir le brief de mission (avec cette évaluation)', gng_ai: 'Avis rédigé par l’IA',
      gng_disclaimer: 'Évaluation indicative : la décision finale revient au responsable sûreté ou à la direction.',
      pulse: 'Pulse', pulse_title: 'Pulse – indice de stabilité', cl_pulse: 'Pulse (stabilité)', legend_pulse: 'Pulse – stabilité (0 à 100)',
      pulse_hint: 'De 0 (très instable) à 100 (stable). Suit la dynamique : avis officiels, activité sécuritaire des 7 derniers jours, anomalie par rapport aux 3 semaines précédentes, catastrophes.',
      pulse_drivers: 'Causes principales', pulse_none: 'Pas de variation notable.', pulse_na: 'Tendance disponible après 7 jours d’historique.',
      drv_cat: (c, d) => `Hausse : ${c} (+${d} pts pondérés en 7 j)`, drv_adv: (s, a, b, d) => `Avis ${s} : niveau ${a} → ${b} (${d})`,
      pulse_scale: ['Très instable', 'Instable', 'Fragile', 'Plutôt stable', 'Stable'],
      sort_risk: 'Note (plus élevée)', sort_trend: 'Tendance (plus forte hausse)', trend_up: 'en hausse', trend_down: 'en baisse', trend_flat: 'stable',
      wk_title: 'La semaine en un coup d’œil', wk_none: 'Aucun incident sur les 7 derniers jours.', wk_day: n => `${n} incident(s)`,
      wk_auto: (n, g, peak, cats) => `${n} incident(s) en 7 jours, dont ${g} de gravité élevée ou critique${peak ? ` ; pic le ${peak}` : ''}${cats ? ` ; surtout : ${cats}` : ''}.`,
      wk_top: 'Faits marquants de la semaine', wk_of: d => `Incidents du ${d}`, wk_all: 'Toute la semaine',
      wk_ai: 'Brief de la semaine (IA)', wk_ai_busy: 'Rédaction…', wk_ai_fail: 'IA indisponible pour le moment.',
      wk_ai_note: 'Rédigé par l’IA à partir des seuls faits ci-dessus et des avis officiels ; sources entre crochets. À vérifier avant décision.',
      wk_q: name => `Brief de la semaine pour ${name} : en 4 à 6 phrases, ce qui s’est passé ces 7 derniers jours, la tendance et les points d’attention pour une entreprise présente dans le pays. Cite les sources entre crochets.`,
      trend_title: 'Note et tendance du risque', trend_line: (d7, d30) => `Variation du risque : ${d7} points sur 7 jours · ${d30} sur 30 jours`,
      trend_hint: 'Note de 1 à 5 : avis officiels et activité des 7 derniers jours. Tendance : la dynamique des 7 derniers jours (avis qui changent, activité sécuritaire comparée aux 3 semaines précédentes, aléas). « En hausse » = le risque augmente.',
      trend_drivers: 'Ce qui fait bouger la tendance', trend_na: 'Tendance disponible après 7 jours d’historique.',
      adm: 'Cotation', adm_title: 'Cotation (grille de l’Amirauté)', adm_rel: { A: 'Source totalement fiable', B: 'Source habituellement fiable', C: 'Source assez fiable', D: 'Source pas toujours fiable', E: 'Source peu fiable', F: 'Fiabilité inconnue' },
      adm_cred: { 1: 'information confirmée', 2: 'probablement vraie', 3: 'possiblement vraie', 4: 'douteuse', 5: 'improbable', 6: 'invérifiable' },
      adm_note: 'Lettre = fiabilité de la source, chiffre = crédibilité de l’information (grille OTAN, A1 à F6). Cotation automatique, corrigée par l’analyste.',
      verified: 'Vérifié Angor', verified_notice: d => `Incident vérifié par un analyste Angor${d ? ' le ' + d : ''}.`, corrected_notice: 'Fiche corrigée par l’analyste.',
      only_verified: 'Uniquement les incidents vérifiés Angor', only_watch: 'Uniquement mes pays suivis',
      watch_add: 'Suivre ce pays', watch_remove: 'Ne plus suivre ce pays', watch_filter: 'Suivis', watch_copy: 'Copier pour Telegram',
      watch_copied: 'Liste copiée : collez-la dans config/settings.json → "digest" → "countries", puis publier.bat. Le point quotidien Telegram suivra ces pays.',
      watch_empty: 'Aucun pays suivi : cliquez sur l’étoile dans la fiche d’un pays.', watch_added: 'Pays ajouté à vos pays suivis', watch_removed: 'Pays retiré de vos pays suivis',
      share: 'Partager', share_done: 'Lien copié : il ouvre la carte avec la même vue et les mêmes filtres.', views: 'Vues', views_title: 'Vues enregistrées',
      view_ph: 'Nom de la vue (ex. Sahel – 7 j)', view_save: 'Enregistrer la vue actuelle', views_empty: 'Aucune vue enregistrée.', view_saved: 'Vue enregistrée dans ce navigateur', view_link: 'Copier le lien',
      brief: 'Brief de mission',
      aq_title: 'File de validation', aq_btn: n => `File (${n})`, aq_empty: 'Rien à valider : toutes les fiches graves récentes ont une décision.',
      aq_hint: 'Fiches graves (élevée ou critique) des 72 dernières heures sans décision. Les moins recoupées d’abord, puis les plus graves et les plus anciennes. Délai cible : 2 h pour une fiche critique, 6 h pour une élevée.',
      aq_stats: (n, late, today) => `${n} à traiter · ${late} en retard · ${today} décision(s) aujourd’hui`, aq_late: 'en retard', aq_ia: 'Seconde lecture IA :',
      aq_sugg: { ok: 'Pré-tri : probable (source cotée A ou B, ou fiche recoupée), à valider', doubt: 'Pré-tri : douteuse (détection automatique, source peu fiable, seule), à vérifier ou infirmer', check: 'Pré-tri : à vérifier (une seule source)' },
      aq_remote: 'Décision enregistrée : publiée sur angor.fr à la prochaine collecte (30 min au plus).', aq_remote_fail: 'Enregistrement en ligne impossible : décision gardée dans ce navigateur, à exporter.',
      an_mode: 'Mode analyste', an_valid: 'Valider', an_false: 'Infirmer', an_fix: 'Corriger', an_reset: 'Annuler ma décision', an_note: 'Note : source de confirmation, commentaire…',
      an_export: n => `Exporter verified.json (${n})`, an_exit: 'Quitter', an_done: 'Fichier téléchargé : remplacez config/verified.json par ce fichier, puis double-cliquez sur publier.bat.',
      an_status: { verified: 'Validé', false: 'Infirmé', corrected: 'Corrigé' }, an_local: 'Décision enregistrée dans ce navigateur – à exporter', an_hint: 'Vos décisions s’appliquent tout de suite ici ; exportez-les pour les publier sur angor.fr.',
      an_sev: 'Gravité', an_cat: 'Catégorie',
      ongoing_hint: 'Alertes des 72 dernières heures jugées actives : gravité élevée ou critique, catastrophe en cours, situation évolutive, recoupée par plusieurs sources ou proche de vos sites. Regroupées par pays.',
      only_ongoing: 'Afficher uniquement les alertes en cours sur la carte', no_ongoing: 'Aucune crise en cours.',
      n_crises: (c, n) => `${c} pays · ${n} alerte${n > 1 ? 's' : ''} en cours`, range: 'Période personnalisée', range_from: 'Du', range_to: 'au', apply: 'Appliquer',
      range_err: 'Dates invalides : format JJ/MM/AAAA, date de début avant la date de fin.',
      all_countries: 'Tous les pays', risk_cat: 'Catégorie de risque', min_sev: 'Gravité', incl_auto: 'Inclure les détections auto',
      k_multi: 'Recoupées (multi-sources)', k_auto: 'Part de détections auto', c_places: 'Lieux les plus touchés',
      filters: 'Filtres', only_sites: 'Uniquement près de mes sites', hide_auto: 'Masquer les détections automatiques non vérifiées',
      sort_date: 'Plus récentes', sort_sev: 'Plus graves', sort_rel: 'Pertinence (mes sites)', group_sit: 'Situations',
      n_alerts_sit: (n, g) => `${n} alerte${n > 1 ? 's' : ''} · ${g} situation${g > 1 ? 's' : ''}`, sit_line: (n, p, h) => `+ ${n} autre${n > 1 ? 's' : ''} fiche${n > 1 ? 's' : ''} de la même situation · ${p} · sur ${h} h`, all: 'Tout', none: 'Aucun', export_pdf: 'PDF', exp_title: 'Exporter les fiches', exp_country: 'Exporter (7 jours)', exp_done: n => `${n} fiche(s) exportée(s)`, exp_none: 'Aucune fiche à exporter.',
      n_alerts: n => `${n} alerte${n > 1 ? 's' : ''}`, show_more: n => `Afficher ${n} de plus`,
      no_alerts: 'Aucune alerte ne correspond à ces filtres sur la période.',
      countries_hint: 'Niveau de risque pays de 1 (Minimal) à 5 (Extrême), calculé à partir des avis officiels et de l’activité récente. Cliquez sur un pays pour son rapport.',
      country_ph: 'Filtrer les pays…', news_hint: 'Titres de presse (≈ 140 pays, plus de 1 800 médias, 56 langues) relevant de la sûreté. Titre et lien uniquement.',
      news_ph: 'Filtrer le fil (pays, mot-clé)…', no_news: 'Aucun article pour le moment.', news_ctx: 'Contexte', news_ctx_tip: 'Article de contexte (arrestation, déclaration, analyse…) : dans le Fil, pas sur la carte',
      sites_hint: 'Vos sites et points d’intérêt, avec leur rayon de vigilance. Un site suit tous les risques ; un point d’intérêt seulement les types de risques cochés, à partir d’une gravité choisie. Les alertes concernées sont signalées partout dans l’outil.',
      add_poi: 'Ajouter un point d’intérêt', pick_poi: 'Cliquez sur la carte pour placer le point d’intérêt', poi_saved: 'Point d’intérêt enregistré',
      poi_types: 'Types de risques suivis', poi_types_hint: 'Rien de coché : tous les types. Cliquez sur un groupe pour tout cocher ou décocher.',
      poi_minsev: 'Gravité minimale', poi_all: 'Tout cocher', poi_none: 'Tout décocher', poi_badge: 'Point d’intérêt', poi_all_types: 'tous les risques',
      poi_name: 'Nom du point d’intérêt',
      add_site: 'Ajouter un site', import_sites: 'Importer (CSV)', export_sites: 'Exporter (sites.json)', site_name: 'Nom du site', site_radius: 'Rayon de vigilance (km)',
      save: 'Enregistrer', cancel: 'Annuler', pick_site: 'Cliquez sur la carte pour placer le site', site_saved: 'Site enregistré dans ce navigateur',
      site_config: 'Défini dans config/sites.json', site_local: 'Ajouté dans ce navigateur', delete: 'Supprimer',
      hits: n => n ? `${n} alerte${n > 1 ? 's' : ''} dans le rayon` : 'Aucune alerte dans le rayon', radius: 'rayon',
      export_done: 'Fichier téléchargé : copiez-le dans config/sites.local.json pour que le robot surveille ces sites.',
      layers: 'Couches', lyr_events: 'Alertes', lyr_risk: 'Risque pays', lyr_sites: 'Mes sites', lyr_country: 'Calque pays',
      cl_risk: 'Risque pays (Angor)', cl_meae: 'Heatmap MEAE (France)', cl_fcdo: 'FCDO (Royaume-Uni)', cl_us: 'State Dept (États-Unis)', cl_de: 'Auswärtiges Amt (Allemagne)', cl_none: 'Aucun',
      min_levels: { 1: 'Vigilance normale', 2: 'Vigilance renforcée', 3: 'Déconseillé sauf raison impérative', 4: 'Formellement déconseillé' },
      us_levels: { 1: 'Précautions normales', 2: 'Prudence accrue', 3: 'Voyage à reconsidérer', 4: 'Ne pas voyager' },
      zones_note: 'Pointillés : seules certaines zones sont concernées. Couleur = zone la plus sensible. La carte officielle fait foi.',
      official_map: 'Carte officielle', parts: 'certaines zones', no_adv: 'Pas d\'avis connu', updated_on: 'mis à jour',
      tr_title: 'Transport : espace aérien et routes maritimes', tr_air: 'Espace aérien à éviter', tr_sea: 'Avis de sûreté maritime',
      tr_until: d => `valable jusqu'au ${d}`, tr_hint: 'Avis officiels destinés aux compagnies aériennes (EASA, FAA) et aux navires (MARAD, ReCAAP). Ils ne changent pas le niveau de risque du pays.',
      loading_hist: 'Chargement de la base historique…', hist_note: (a, b) => `base historique ${a} → ${b} (UCDP, GDELT, USGS, GDACS, NASA, OMS) puis veille en direct`,
      cov_low: 'couverture faible', cov_low_tip: 'Nos sources remontent beaucoup moins d\'incidents que la moyenne historique : la situation est probablement sous-estimée.', cov_notice: (a, b) => `Couverture des sources faible : ${a} incident(s) sûreté sur 30 jours contre ${Math.round(b)} par mois en moyenne historique. Les incidents affichés sont probablement sous-estimés.`, cov_title: 'Zones sous-couvertes', cov_hint: 'Incidents sûreté sur 30 jours / moyenne mensuelle historique (UCDP, GDELT). Indicatif.', per_month: '/ mois',
      bm_fallback: 'Fond de carte indisponible : repli sur un fond plus simple.', sum_ai: 'Résumé IA – à vérifier', sum_source: 'Extrait de la source', sum_auto: 'Résumé automatique',
      basemap: 'Fond', bm_detail: 'Détaillé (routes, villes)', bm_bright: 'Contrasté', bm_clean: 'Épuré', bm_sat: 'Satellite', bm_topo: 'Topographique', bm_esri: 'Gris (Esri)', bm_plain: 'Neutre (hors ligne)', bm_real: 'Réaliste (relief)',
      g_login: 'Se connecter', g_signup: 'Créer un compte', g_pending: 'Compte en attente de validation', g_tag: 'Veille sûreté mondiale, actualisée en continu', g_teaser: 'Aperçu : événements notables des {d} derniers jours, positions approchées', g_off: 'Carte réservée aux comptes validés', g_off_text: 'Connectez-vous ou créez un compte pour voir les événements, leur détail et les analyses.',
      g_more: 'Détail, sources, fiches pays, filtres et alertes : réservés aux comptes validés.', g_cats: 'Catégories', g_zoom: 'Zoomer sur ces évènements',
      legend_sev: 'Gravité', legend_risk: 'Risque pays', legend_auto: 'Contour pointillé : détection automatique · point blanc : moins de 6 h · ondes : gravité élevée ou critique · survol d\'un groupe : ses catégories',
      sources_ok: (a, b) => `${a}/${b} <span class="src-word">sources</span>`, updated: 'Mise à jour', stale: 'Données anciennes',
      sources_total: n => `${n.toLocaleString('fr-FR')} <span class="src-word">sources</span>`,
      cr_title: 'Recoupement', cr_ind: (n, m) => `${n} source${n > 1 ? 's' : ''} indépendante${n > 1 ? 's' : ''}${m > n ? ` (${m} médias, dont ${m - n} reprise${m - n > 1 ? 's' : ''} d’une même dépêche ou d’un même groupe)` : ''}`,
      cr_kinds: { capteur: 'capteur officiel', officiel: 'organisme officiel', presse: 'presse', 'détection automatique': 'détection automatique', 'réseaux sociaux': 'réseaux sociaux' },
      cr_press: n => `${n} article${n > 1 ? 's' : ''} de presse rattaché${n > 1 ? 's' : ''} à cette mesure officielle`,
      cr_unconf: 'Non confirmé par les capteurs officiels (USGS, EMSC, GDACS, NOAA…) : prudence, l’information peut être ancienne ou erronée.',
      cr_disputed: 'Démenti signalé', cr_magspread: (a, b) => `Magnitude différente selon les réseaux : ${a} à ${b}`,
      oh_title: 'Médias de référence', oh_line: (n, l) => `${n.toLocaleString('fr-FR')} médias suivis · ${l.toLocaleString('fr-FR')} ont déjà fourni des titres`,
      oh_missing: n => `${n} pays sans aucun flux direct (tous leurs médias examinés)`, oh_missing_hint: 'Ajouter à la main un média de ces pays ayant un flux RSS dans config/press_outlets.json.', oh_direct: (f, c, o, k, n) => `Flux RSS directs (robots.txt respecté) : ${f.toLocaleString('fr-FR')} trouvés sur ${c.toLocaleString('fr-FR')} médias examinés (${o.toLocaleString('fr-FR')} au catalogue) · ${k} pays couverts sur ${n}`,
      oh_muted: n => `Médias muets à vérifier (${n})`,
      robots_exempt: 'robots.txt : exemption temporaire', robots_exempt_hint: 'Ce site interdit la lecture par les robots. Exemption provisoire, le temps que les flux directs des médias prennent le relais.', oh_hint: 'Aucun titre après 30 requêtes : domaine erroné, site fermé ou média sans actualité de sûreté.',
      tg_title: 'Contrôle des événements', tg_hint: 'Chaque nouveauté est vérifiée avant d’entrer sur la carte (fait physique, lieu et date plausibles, article lisible pour GDELT), puis revérifiée à chaque collecte. Seuls les événements retenus alimentent la carte, les alertes et les indices.',
      tg_st: { ok: 'retenus', context: 'contexte (Fil)', noise: 'écartés', invalid: 'invalides', pending: 'en attente', unverifiable: 'invérifiables' },
      tg_last: 'Dernière collecte', tg_today: 'Aujourd’hui', tg_mem: 'En mémoire', tg_new: n => `${n} nouveauté${n > 1 ? 's' : ''}`,
      tg_recent: n => `Derniers titres refusés (${n})`, tg_restore: 'Rétablir', tg_restored: 'Rétabli', tg_restore_note: 'Rétabli depuis le contrôle des événements',
      tg_an_hint: 'Mode analyste : « Rétablir » force l’entrée sur la carte à la prochaine collecte (après export de verified.json).',
      cov_breakdown: c => `<strong>${c.total.toLocaleString('fr-FR')} sources surveillées</strong> : ${c.feeds} flux officiels, de presse et API · ${c.outlets.toLocaleString('fr-FR')} médias de référence dans ${c.countries} pays · ${c.telegram} canaux Telegram · ${c.report_feeds} producteurs de rapports. Flux en service : ${c.ok}/${c.checked}.`,
      source_status: 'État des sources', ok: 'OK', error: 'Erreur', items: 'éléments', last_success: 'Dernier succès', paused: 'En pause (échecs répétés)', sw_title: 'À réparer ou désactiver', sw_hint: 'Sources qui n\'ont jamais réussi, en échec, vides ou muettes depuis 3 jours (ou 3 fois leur rythme habituel). Signalées chaque lundi et traitées par la séance autonome suivante.', sw_st: { config: 'identifiants manquants', never: 'jamais réussie', failing: 'en échec', empty: 'jamais rien produit', silent: 'muette' }, sw_days: n => `depuis ${n} j`,
      date: 'Date de l’incident', start: 'Début', reported_l: 'Signalé', reported_ago: a => `signalé ${a}`, incident_of: d => `fait du ${d}`, dating: 'Datation', dating_b: { recoupee: 'date de l’incident lue dans le texte et confirmée par l’IA', texte: 'date de l’incident lue dans le texte', ia: 'date de l’incident déduite par l’IA', article: 'date de publication (aucune date d’incident trouvée dans le texte)', gdelt: 'jour du fait codé par GDELT (antérieur à la lecture des articles)' }, dating_check: 'à vérifier : le texte et l’IA ne donnent pas la même date', dating_late: 'compte rendu tardif d’un fait antérieur', place: 'Lieu', country: 'Pays', precision: 'Précision', coords: 'Coordonnées',
      confidence: 'Confiance', sources: 'Sources', source_lbl: 'Source', outlets: n => `${n} média${n > 1 ? 's' : ''}`,
      near_sites: 'Sites concernés', zoom: 'Centrer la carte', open_source: 'Ouvrir la source', description: 'Description',
      auto_notice: 'Détection automatique à partir de la presse, non vérifiée. Lieu et nature de l’événement à confirmer avant toute décision.',
      multi_source: 'Recoupé par plusieurs sources',
      conf: { low: 'Faible', medium: 'Moyenne', high: 'Élevée' },
      prec: { exact: 'Point précis', city: 'Ville', region: 'Région', country: 'Pays (centre)' },
      risk_level: 'Niveau de risque', components: 'Composantes du score', comp_adv: 'Avis officiels', comp_sec: 'Activité sécuritaire (7 j)',
      comp_haz: 'Catastrophes et santé (7 j)', advisories: 'Avis aux voyageurs', recent: 'Alertes récentes dans le pays',
      no_recent: 'Aucune alerte récente.', no_data: 'Pas de données', risk_notice: 'Évaluation automatique d’aide à la décision. Votre analyse peut la corriger (config/risk.json → overrides).',
      analyst: 'Niveau fixé par l’analyste', events_only: 'Aucun avis officiel disponible : note fondée sur l’activité récente uniquement.',
      level: 'Niveau', of: 'sur', km: 'km', country_report: 'Rapport pays (PDF)', incidents: 'Incidents',
      empty_title: 'Aucune donnée pour l’instant', empty_body: 'Lancez la collecte dans le terminal, depuis le dossier du projet :',
      empty_after: 'puis rechargez cette page.', at_sea: 'En mer',
      analytics: 'Analyses', close: 'Fermer', a_title: 'Tableau de bord analytique', a_period: p => `Période : ${p}`,
      k_events: 'Alertes sur la période', k_critical: 'Critiques / élevées', k_countries: 'Pays à risque élevé ou extrême', k_sources: 'Sources actives', k_press: 'Titres de presse (3 j)',
      c_daily: 'Évolution des alertes par famille', c_cats: 'Répartition par catégorie', c_top: 'Pays les plus touchés', c_sev: 'Répartition par gravité',
      c_risk: 'Pays par niveau de risque', c_src: 'Contribution des sources',
      print_title: 'Extraction des alertes', print_filters: 'Filtres', print_generated: 'Généré le',
      period_lbl: { 24: '24 h', 72: '72 h', 168: '7 j', 720: '30 j', 2160: '3 mois', 4320: '6 mois', 8760: '1 an', all: 'Tout' },
      period_long: { 24: 'Dernières 24 heures', 72: 'Dernières 72 heures', 168: '7 derniers jours', 720: '30 derniers jours', 2160: '3 derniers mois', 4320: '6 derniers mois', 8760: '12 derniers mois', all: 'Tout l\'historique' }, range_custom: 'Période personnalisée…'
    },
    en: {
      search_ph: 'Search a country, city or event… (Ctrl+K)', sr_quick: 'Quick access', sr_tabs: 'Tabs', sr_actions: 'Actions', sr_crises: 'Ongoing', sr_hot: 'Hotspots',
      act_buddy: 'Ask the Travel buddy', act_reliable: 'Reliable mode (on or off)', act_theme: 'Light or dark theme', act_lang: 'Switch to French', act_help: 'Help', act_refresh: 'Reload the data',
      crisis_major: 'Major crisis', crisis_crisis: 'Crisis', crisis_alert: 'Alert', loading_archive: 'Loading history…',
      pc_title: 'Place context', pc_none: 'No other known incident within 25 km in the previous 30 days.',
      pc_count: n => `${n} other incident${n > 1 ? 's' : ''} within 25 km in the previous 30 days`,
      pc_load: 'Show previous incidents',
      hot_title: 'Hotspots', hot_chip: 'hotspot', hot_n: n => `${n} kinds of signals converging in 48 h`,
      hot_hint: 'Countries where at least 3 independent kinds of signals light up within 48 h: security incidents, hazards, health, infrastructure, cyber, a raised official advisory, a risk chain on pre-alert.',
      hot_none: 'No hotspot right now.', hot_fam: { securite: 'Security', avis: 'Official advisory raised', chaine: 'Risk chain', aleas: 'Natural hazards', sante: 'Health', infrastructures: 'Infrastructure', cyber: 'Cyber' },
      hot_adv: (s, a, b) => `${s}: level ${a} → ${b}`, hot_chain: (c, p) => `${c}${p ? ' (' + p + ')' : ''}`,
      tab_brief: 'My briefing', br_since_visit: d => `Since your last visit (${d})`, br_since_24h: 'In the last 24 hours', br_since_7d: 'In the last 7 days',
      br_total: (a, b, c) => `${a} new near your sites · ${b} countries moving · ${c} serious event(s) in your countries`, br_nothing: 'Nothing new: all quiet at your sites and in your countries.', br_hot_only: n => `Nothing new near your sites, but ${n} of your countries ${n > 1 ? 'are hotspots' : 'is a hotspot'}.`,
      br_mode_visit: 'Last visit', br_mode_24: '24 h', br_mode_7: '7 days', br_first: 'First visit on this device: here are the last 24 hours. Next time you will only see what has changed.',
      br_sites: 'Near your sites, routes and points of interest', br_sites_none: 'Nothing new near your sites.', br_no_sites: 'No site, route or point of interest saved: add some in “My Analytics”.',
      br_near: (d, n) => `${d} km from ${n}`, br_countries: 'Risk levels and official advisories', br_countries_none: 'No risk level or official advisory has moved.',
      br_visit_only: 'Level and advisory changes are compared with your last visit: choose “Last visit”.', br_level: (a, b) => `Level ${a} → ${b}`,
      br_adv_new: (s, l) => `New ${s} advisory: level ${l}`, br_adv_move: (s, a, b) => `${s} advisory: level ${a} → ${b}`, br_adv_gone: s => `${s} advisory lifted`,
      br_serious: 'Serious events in your countries', br_serious_none: 'No new serious event in your countries.', br_watch_hint: 'Follow countries (star in the Countries tab) or save sites to see their serious events here.',
      br_mark: 'Mark all as read', br_device: 'Your last visit is kept on this device.',
      tab_alerts: 'Alerts', tab_ongoing: 'Ongoing', tab_countries: 'Countries', tab_news: 'Feed', tab_sites: 'Sites & points of interest', tab_buddy: 'Travel buddy',
      wtd_btn: 'What to do?', wtd_q: (t, p) => `What should I do about: “${t}”${p ? ' (' + p + ')' : ''}?`, buddy_legend: 'Markers cited:',
      buddy_title: 'My travel buddy', buddy_ph: 'Your question (country, city, route…)', buddy_send: 'Send', buddy_clear: 'Clear',
      buddy_hello: 'Hi! Ask me about a destination: security, routes, health, dress code, customs, emergency numbers… I answer from official advice (MEAE, FCDO, US), recent incidents and country sheets.',
      buddy_examples: ['What is coming up this week near my sites?', 'Which vaccines before travelling to Nigeria?', 'How to secure a road trip from Lagos to Abuja?', 'What should a woman wear in Indonesia?', 'Emergency numbers in Kenya?'],
      buddy_thinking: 'Gathering information…', buddy_mode_ai: 'AI-written answer based on Angor data – to be verified', buddy_mode_local: 'Angor data (no AI)',
      buddy_ai_on: 'AI assistant on. Do not enter personal data.', buddy_ai_off: 'No-AI mode: answers built from Angor data.', buddy_ai_down: 'AI assistant unavailable: answer built from Angor data.',
      legend: 'Legend',
      mp_spaces: 'Other spaces', mp_profile: 'Display profile', prof_set: n => `“${n}” profile applied`,
      prof: { complet: 'Full', plateau: 'Operations desk', sites: 'Site security', voyageurs: 'Travellers' },
      prof_d: { complet: 'All spaces, as before.', plateau: 'Briefing, anticipation and countries: for an assistance desk.',
        sites: 'Your sites first: proximity alerts and site briefing.', voyageurs: 'Countries, official advisories and providers: prepare and follow trips.' },
      m_map: 'Map', m_alerts: 'Alerts', m_ongoing: 'Ongoing', m_travel: 'Travel', m_more: 'More', m_account: 'My account', m_admin: 'Administration', m_legal: 'Legal information',
      m_install: 'Install the app', layers_btn: 'Layers', offline: d => `Offline: last saved situation (${d}).`, off_age: a => `Updated ${a}; updates resume when the network is back.`,
      sc_title: 'Safety check', sc_safe: 'I am safe', sc_help: 'I need help', sc_nc: 'Not concerned', sc_later: 'Later',
      sc_done: 'Answer sent. Thank you.', sc_err: 'Answer not sent: check your connection.', sc_launch: 'Launch a safety check',
      acc_login: 'Sign in', acc_pending: 'Account awaiting approval',
      am_account_sub: 'Profile, followed sites, notifications, security', am_ops: 'Angor Coordination', am_center: 'Coordination centre',
      am_center_sub: 'Signals to sort, ongoing cases, forecast call peaks, reports', am_bo: 'Coordination settings',
      am_bo_sub: 'Organisation, team, desks and risks followed, scenarios and response plan', am_admin_sub: 'Accounts to approve, roles, safety checks',
      am_to_validate: n => `${n} to approve`, am_logout: 'Sign out', am_pending_sub: 'Your request is being reviewed',
      am_roles: { admin: 'Administrator', ops_admin: 'Operations administrator', coordinator: 'Coordinator', supervisor: 'Supervisor', agent: 'Agent', viewer: 'Viewer' },
      am_platform: 'Platform administration', m_ops: 'Coordination',
      tab_agenda: 'Agenda', help: 'Help', tab_reports: 'Reports', tab_ew: 'Early warning', tab_trends: 'Trends · early warning',
      notif_clear: 'Clear notifications', notif_clear_t: 'Reset the Monitoring and My Analytics badges', notif_none: 'No notifications to clear', notif_cleared: 'Counter reset: only new items will be counted',
      sp_veille: 'Monitoring', sp_pays: 'Countries', sp_sites: 'My Analytics', sp_anticipation: 'Foresight', sp_prestataires: 'Providers', tab_providers: 'Provider directory',
      pb_q: 'Name, service, city, note…', pb_country: 'All countries', pb_cat: 'All categories', pb_scope: { all: 'All', local: 'Local', regional: 'Regional', global: 'Global' },
      pb_scope1: { local: 'Local', regional: 'Regional', global: 'Global' }, pb_verified: 'Verified by Angor only (tiers A and B)',
      pb_n: n => `${n} provider${n > 1 ? 's' : ''}`, pb_empty: 'No provider matches these criteria.', pb_world: 'Worldwide',
      pb_scope_hint: 'Local: one country · Regional: one or two world regions · Global: three regions or more.',
      pb_rank: 'Ranking: reliability tier, then quality of the profile. No paid placement.', pb_site: 'Website', pb_sheet: 'Profile',
      pb_open_country: 'Country sheet', pb_all_country: 'See all providers in this country', pb_hq: 'HQ',
      an_intro: 'Dashboards: incidents by family and severity over time, most affected countries, source contribution, for the selected period.', an_open: 'Open analytics',
      rel_on: n => `Reliable mode${n ? ` · ${n} uncorroborated detection(s) hidden` : ''}`, rel_off: 'All detections (including uncorroborated)',
      rel_title: 'Reliable mode: automatic detections from low-reliability sources (graded D, E or F) stay hidden until another source confirms them.',
      why_site: (s, km) => `${km} km from ${s}`, why_corr: (s, km) => `On your route ${s} (${km} km)`, why_watch: 'Watched country',
      why_crisis: n => `Ongoing crisis · ${n} linked incidents`, why_crisis_upd: (n, st, a) => `Crisis ${st} · ${n} linked incidents · updated ${a}`, why_crisis_end: n => `Crisis ended · ${n} linked incidents · review available`,
      cr_upd_title: 'Updates', cr_bilan: 'Review', cr_tracked: d => `Tracked since ${d}`, cr_upd_last: a => `Updated ${a}`,
      cr_st: { active: 'ongoing', calmed: 'calmed', ended: 'ended' }, status_ended: 'Ended', why_toll: 'Casualties reported', why_multi: n => `Corroborated by ${n} sources`,
      why_risk: l => `${l} risk country`, why_official: 'Official alert', why_verified: 'Verified by an analyst', why_doubt_ia: m => `Second AI reading: doubtful, to be checked${m ? ' · ' + m : ''}`, why_relu: (a, b) => `Second AI reading: severity ${a} → ${b}`,
      sr_countries: 'Countries', sr_cities: 'Cities', sr_events: 'Incidents', sr_reports: 'Reports', sr_sites: 'My sites',
      an_quick_ok: 'Confirm', an_quick_false: 'False alarm', sq_title: 'Measured source quality', sq_hint: 'Items from the last 60 days · share corroborated by other sources / share contradicted (denial, silent sensors), and analyst decisions. Weight: the source’s share in country risk scores. ↓: reliability letter lowered, ↑: raised.', sq_row: (n, c, x) => `${n} items · ${c} % corroborated · ${x} % contradicted`, sq_dec: (n, f) => `${n} decision(s) · ${f} % false`, sq_w: 'weight', an_menu: 'Analyst mode', an_save: n => `Save (${n})`,
      an_saved: 'Decisions saved to config/verified.json: double-click publier.bat to apply them.',
      rf_title: 'Refresh: latest data, or start an immediate collection', rf_checking: 'Looking for the latest data…',
      rf_new: 'New data available: reloading…', rf_started: 'Collection started: new data in about 5 minutes. The map will update by itself.',
      rf_running: 'A collection is already running: the map will update as soon as it finishes.', rf_recent: 'A collection just ran (less than 10 minutes ago): data is up to date.',
      rf_uptodate: (a, b) => `Data up to date (collected ${a}). Next automatic collection around ${b}. Sign in to start an immediate collection.`,
      rf_err: 'Immediate collection unavailable right now.', rf_ready: 'New data ready.', rf_show: 'Show', rf_wait: 'Collecting…',
      tr_on: 'Automatic translation on', tr_off: 'Automatic translation off: titles in their original language',
      tr_title: 'Automatically translate titles into the platform language', tr_google: 'Translate with Google', tr_original: 'Original text', tr_auto: 'automatic translation',
      rep_hint: 'The latest in-depth reports and analysis on countries and crises: think tanks, international organisations, NGOs, consultancies. Title, publisher summary and link to the publication.',
      rep_ph: 'Search a report, country, organisation…', rep_all_geo: 'All countries and regions', rep_all_type: 'All publishers', rep_all_theme: 'All themes',
      rep_days: n => `Last ${n} days`, rep_count: (n, o) => `${n} publication(s) · ${o} publisher(s)`, rep_more: 'Show more', rep_none: 'No report for these criteria.',
      sp_trafic: 'Traffic', tab_air: 'Air', tab_sea: 'Maritime',
      tr_air_intro: 'Live flight tracking around the area shown on the map: pan or zoom the map and the links follow. Useful to check airspace closures, diversions, evacuations or military activity.',
      tr_sea_intro: 'Vessel tracking (AIS) around the area shown: trade routes, sensitive straits, ports. Useful for supply chains, piracy and maritime conflict zones.',
      tr_view: 'Current view', tr_open: 'Open a tracker', tr_go: 'Open', tr_preview: 'Embedded preview', tr_zones: 'Areas of interest',
      tr_fr24: 'Mainstream reference; subscription for history and alerts.', tr_adsbx: 'Unfiltered ADS-B data, including many military flights.',
      tr_adsblol: 'Open community network (ODbL licence), free API.', tr_apl: 'Community network, military flights not filtered.',
      tr_mt: 'AIS reference; detailed data and history on subscription.', tr_vf: 'AIS alternative, positions and port calls.', tr_mst: 'Free AIS alternative.',
      tr_embed_note: 'If the preview stays blank, the service refuses embedding: use “Open”.',
      tr_onmap: 'On the Angor map', tr_l_emerg: 'In distress (7500 / 7600 / 7700)', tr_l_mil: 'Military (worldwide)', tr_l_zones: 'All flights in areas of interest',
      tr_snap: m => `Snapshot from ${m} min ago (refreshed at each collection, every 30 min)`, tr_snap_missing: 'Snapshot not available yet: it will appear after the next collection.',
      tr_mil: 'Military aircraft', tr_ground: 'on ground', tr_sq_hijack: '7500 – hijack', tr_sq_radio: '7600 – radio failure', tr_sq_emergency: '7700 – emergency',
      tr_l_baltic: 'Vessels in the Baltic (live)', tr_ship_hint: 'Open AIS from Digitraffic (Finland, CC BY 4.0), refreshed every minute: Baltic and Gulf of Finland. Other seas: plug an aisstream.io key.',
      tr_ship_err: 'Digitraffic is not responding right now: retrying in a minute.',
      tr_st_cargo: 'cargo', tr_st_tanker: 'tanker', tr_st_pass: 'passenger', tr_st_fish: 'fishing', tr_st_other: 'other',
      tr_feed: 'Other sources', tr_feed_on: p => `Feed connected: ${p}. Positions shown on the map from the next version.`,
      tr_feed_air: 'Aircraft: adsb.lol (ODbL, no sign-up). Live tracking possible with OpenSky (free account, non-commercial) or a Supabase relay; proximity alerts for your sites to come.',
      tr_feed_sea: 'Vessels: Digitraffic covers the Baltic. Worldwide: aisstream.io (free key) or Global Fishing Watch (dark vessels), to be plugged via the robot.',
      tz_ukraine: 'Ukraine', tz_levant: 'Levant', tz_gulf: 'Gulf', tz_sahel: 'Sahel', tz_redsea_air: 'Red Sea', tz_taiwan: 'Taiwan Strait', tz_baltic: 'Baltic',
      tz_bab: 'Bab el-Mandeb', tz_hormuz: 'Hormuz', tz_suez: 'Suez Canal', tz_blacksea: 'Black Sea', tz_guinea: 'Gulf of Guinea', tz_malacca: 'Malacca', tz_channel: 'English Channel',
      ms_hint: 'Tick several categories to overlay their curves', ms_clear: 'Clear', ci_title: 'Cities', ci_none: 'no incident', ci_low: 'low activity', ci_mod: 'moderate activity', ci_high: 'high activity', ci_vhigh: 'very high activity', ci_capital: 'capital', ci_level: 'level', ci_hint: 'Number = nearby incidents over 90 days. Details (sensitive areas, advice, airport, hospitals) are in the country report.',
      rep_loading: 'Loading reports…', rep_missing: 'Reports not available yet: the robot gathers them every 3 hours.', rep_country: 'Recent reports', rep_all_country: 'All reports on this country',
      rep_regions: { sahel: 'Sahel', horn: 'Horn of Africa', great_lakes: 'Great Lakes', west_africa: 'West Africa', central_africa: 'Central Africa', north_africa: 'North Africa', middle_east: 'Middle East', gulf: 'Gulf & Red Sea', balkans: 'Balkans', caucasus: 'Caucasus', central_asia: 'Central Asia', south_asia: 'South Asia', southeast_asia: 'Southeast Asia', indo_pacific: 'Indo-Pacific', latin_america: 'Latin America', europe: 'Europe', arctic: 'Arctic' },
      rep_themes: { conflict: 'Conflict & security', terrorism: 'Terrorism', politics: 'Politics & governance', economy: 'Economy', climate: 'Climate & environment', food: 'Food security', migration: 'Migration & displacement', crime: 'Organised crime', cyber: 'Cyber & tech', energy: 'Energy & resources', maritime: 'Maritime', health: 'Health', rights: 'Human rights', diplomacy: 'Diplomacy' },
      rep_types: { think_tank: 'Think tanks', io: 'International organisations', ngo: 'NGOs', gov: 'Public agencies', consultancy: 'Consultancies', media: 'Specialist journals' },
      rep_regions_h: 'Regions', rep_countries_h: 'Countries',
      chrono_title: 'Crisis timelines (30 d)', chrono_n: (a, b) => `${a} active · ${b} in total`, chrono_all: 'All', chrono_active: 'Active',
      chrono_none: 'No timeline over the period.', trend: { escalating: 'Escalating', stable: 'Stable', declining: 'Declining', new: 'New' },
      status_active: 'Active', status_calmed: 'Calmed', chrono_days: n => `${n} day${n > 1 ? 's' : ''}`, chrono_inc: n => `${n} incident${n > 1 ? 's' : ''}`,
      chrono_show: 'Show on map', chrono_focus: t2 => `Timeline shown: ${t2}`, chrono_exit: 'Back to all alerts',
      chrono_part: 'Part of the timeline', chrono_daily: 'Incidents per day', chrono_timeline: 'Timeline', sum_ai_crisis: 'AI summary – to be verified',
      n_sources: n => `${n} source${n > 1 ? 's' : ''}`, peak: 'Peak', max_sev: 'Max severity',
      ag_hint: 'Public holidays, national elections and referendums, major religious festivals and analyst-added dates. Gatherings and closures may disrupt travel.',
      ag_range: { 7: '7 days', 30: '30 days', 90: '3 months', 365: '12 months' }, ag_scope_all: 'All countries', ag_scope_watch: 'My followed countries',
      ag_types: { holiday: 'Holidays', election: 'Elections', religious: 'Religious', other: 'Analyst' }, ag_empty: 'Nothing scheduled over the period.',
      ag_loading: 'Loading agenda…', ag_missing: 'Agenda not available yet: it will be created at the next collection.',
      ag_world: 'World', ag_muslim: 'Muslim-majority countries', ag_month: 'date to be confirmed within the month', ag_year: 'Dates not yet set',
      ag_type: { holiday: 'Public holiday', election: 'Election', religious: 'Religious festival', strike: 'Strike', summit: 'Summit', anniversary: 'Sensitive anniversary', sport: 'Sport', other: 'Event' },
      upcoming: 'Upcoming (90 d)', no_upcoming: 'Nothing scheduled in our sources.',
      pv_title: n => `${n} service provider${n > 1 ? 's' : ''} available`, pv_none: 'No provider listed for this country.',
      pv_legend: 'Colour: reliability of the best provider in the category (green = verified by Angor, red = unverified).',
      pv_join: 'Are you a service provider? Get listed for free', pv_unverified: 'unverified – to be contacted separately', pv_profile: 'Profile',
      corridors: 'Watched routes', add_corridor: 'Add a route', cor_from: 'From (city)', cor_to: 'To (city)', cor_via: 'Waypoints (optional, comma-separated)',
      cor_buffer: 'Watch width on each side (km)', cor_name: 'Route name', cor_draw: 'Draw on map', cor_draw_hint: 'Click the route waypoints on the map, then “Finish”.',
      cor_finish: 'Finish', cor_points: n => `${n} point${n > 1 ? 's' : ''}`, cor_saved: 'Route saved in this browser', cor_city_err: c => `City not recognised: ${c}. Try a nearby large city, or draw the route on the map.`,
      cor_km: n => `≈ ${n} km`, cor_hits: n => n ? `${n} alert${n > 1 ? 's' : ''} along the route` : 'No alert along the route', cor_watch: 'Watch this route',
      cor_hint: 'A watched route is a vigilance band around an itinerary (e.g. Lagos – Abuja). Incidents in the band are flagged like your sites.',
      on_route: 'route',
      gng_open: 'Guided go / no-go', gng_title: 'Guided go / no-go', gng_intro: 'Answer the questions: threat is computed from Angor data, vulnerability from your answers.',
      gng_country: 'Country', gng_city: 'Main city', gng_from: 'Departure', gng_to: 'Return', gng_eval: 'Assess', gng_cancel: 'Cancel',
      gng_threat: 'Threat', gng_vuln: 'Vulnerability', gng_resid: 'Residual risk', gng_factors: 'Threat factors (Angor data)', gng_conditions: 'Conditions to meet before departure',
      gng_noconds: 'No additional condition: apply standard measures.', gng_brief: 'Open the mission brief (with this assessment)', gng_ai: 'AI-written opinion',
      gng_disclaimer: 'Indicative assessment: the final decision lies with the security manager or management.',
      pulse: 'Pulse', pulse_title: 'Pulse – stability index', cl_pulse: 'Pulse (stability)', legend_pulse: 'Pulse – stability (0 to 100)',
      pulse_hint: 'From 0 (very unstable) to 100 (stable). Tracks momentum: official advisories, security activity over 7 days, anomaly versus the previous 3 weeks, hazards.',
      pulse_drivers: 'Main drivers', pulse_none: 'No significant change.', pulse_na: 'Trend available after 7 days of history.',
      drv_cat: (c, d) => `Rise: ${c} (+${d} weighted pts in 7 d)`, drv_adv: (s, a, b, d) => `${s} advisory: level ${a} → ${b} (${d})`,
      pulse_scale: ['Very unstable', 'Unstable', 'Fragile', 'Fairly stable', 'Stable'],
      sort_risk: 'Score (highest)', sort_trend: 'Trend (sharpest rise)', trend_up: 'rising', trend_down: 'easing', trend_flat: 'stable',
      wk_title: 'The week at a glance', wk_none: 'No incident over the last 7 days.', wk_day: n => `${n} incident(s)`,
      wk_auto: (n, g, peak, cats) => `${n} incident(s) in 7 days, ${g} of them high or critical${peak ? `; peak on ${peak}` : ''}${cats ? `; mostly: ${cats}` : ''}.`,
      wk_top: 'Key events of the week', wk_of: d => `Incidents on ${d}`, wk_all: 'Whole week',
      wk_ai: 'Brief of the week (AI)', wk_ai_busy: 'Writing…', wk_ai_fail: 'AI unavailable for now.',
      wk_ai_note: 'Written by AI from the facts above and official advisories only; sources in brackets. Check before deciding.',
      wk_q: name => `Brief of the week for ${name}: in 4 to 6 sentences, what happened over the last 7 days, the trend and the points of attention for a company operating in the country. Cite sources in brackets.`,
      trend_title: 'Risk score and trend', trend_line: (d7, d30) => `Risk change: ${d7} points over 7 days · ${d30} over 30 days`,
      trend_hint: 'Score from 1 to 5: official advisories and activity over the last 7 days. Trend: the momentum over 7 days (changing advisories, security activity versus the previous 3 weeks, hazards). “Rising” = risk is increasing.',
      trend_drivers: 'What moves the trend', trend_na: 'Trend available after 7 days of history.',
      adm: 'Rating', adm_title: 'Rating (Admiralty grading)', adm_rel: { A: 'Completely reliable source', B: 'Usually reliable source', C: 'Fairly reliable source', D: 'Not usually reliable source', E: 'Unreliable source', F: 'Reliability unknown' },
      adm_cred: { 1: 'confirmed', 2: 'probably true', 3: 'possibly true', 4: 'doubtful', 5: 'improbable', 6: 'cannot be judged' },
      adm_note: 'Letter = source reliability, digit = information credibility (NATO grading, A1 to F6). Automatic rating, corrected by the analyst.',
      verified: 'Angor verified', verified_notice: d => `Incident verified by an Angor analyst${d ? ' on ' + d : ''}.`, corrected_notice: 'Record corrected by the analyst.',
      only_verified: 'Angor-verified incidents only', only_watch: 'My followed countries only',
      watch_add: 'Follow this country', watch_remove: 'Unfollow this country', watch_filter: 'Followed', watch_copy: 'Copy for Telegram',
      watch_copied: 'List copied: paste it into config/settings.json → "digest" → "countries", then publier.bat. The daily Telegram digest will follow these countries.',
      watch_empty: 'No followed country: click the star on a country card.', watch_added: 'Country added to your followed countries', watch_removed: 'Country removed from your followed countries',
      share: 'Share', share_done: 'Link copied: it opens the map with the same view and filters.', views: 'Views', views_title: 'Saved views',
      view_ph: 'View name (e.g. Sahel – 7 d)', view_save: 'Save current view', views_empty: 'No saved view.', view_saved: 'View saved in this browser', view_link: 'Copy link',
      brief: 'Mission brief',
      aq_title: 'Review queue', aq_btn: n => `Queue (${n})`, aq_empty: 'Nothing to review: every recent serious item has a decision.',
      aq_hint: 'Serious items (high or critical) from the last 72 hours without a decision. Least corroborated first, then most serious and oldest. Target time: 2 h for a critical item, 6 h for a high one.',
      aq_stats: (n, late, today) => `${n} to review · ${late} overdue · ${today} decision(s) today`, aq_late: 'overdue', aq_ia: 'Second AI reading:',
      aq_sugg: { ok: 'Pre-sort: likely (source rated A or B, or corroborated item), to validate', doubt: 'Pre-sort: doubtful (auto-detected, low-reliability single source), check or reject', check: 'Pre-sort: to check (single source)' },
      aq_remote: 'Decision saved: published on angor.fr at the next collection (30 min at most).', aq_remote_fail: 'Could not save online: decision kept in this browser, to export.',
      an_mode: 'Analyst mode', an_valid: 'Validate', an_false: 'Reject', an_fix: 'Correct', an_reset: 'Undo my decision', an_note: 'Note: confirming source, comment…',
      an_export: n => `Export verified.json (${n})`, an_exit: 'Exit', an_done: 'File downloaded: replace config/verified.json with it, then double-click publier.bat.',
      an_status: { verified: 'Validated', false: 'Rejected', corrected: 'Corrected' }, an_local: 'Decision saved in this browser – export it', an_hint: 'Your decisions apply here immediately; export them to publish on angor.fr.',
      an_sev: 'Severity', an_cat: 'Category',
      ongoing_hint: 'Alerts from the last 72 hours considered active: high or critical severity, ongoing disaster, evolving situation, corroborated by several sources or close to your sites. Grouped by country.',
      only_ongoing: 'Show only ongoing alerts on the map', no_ongoing: 'No ongoing crisis.',
      n_crises: (c, n) => `${c} countries · ${n} ongoing alert${n > 1 ? 's' : ''}`, range: 'Custom period', range_from: 'From', range_to: 'to', apply: 'Apply',
      range_err: 'Invalid dates: use DD/MM/YYYY, start before end.',
      all_countries: 'All countries', risk_cat: 'Risk category', min_sev: 'Severity', incl_auto: 'Include auto-detections',
      k_multi: 'Corroborated (multi-source)', k_auto: 'Share of auto-detections', c_places: 'Most affected places',
      filters: 'Filters', only_sites: 'Only near my sites', hide_auto: 'Hide unverified auto-detections',
      sort_date: 'Most recent', sort_sev: 'Most severe', sort_rel: 'Relevance (my sites)', group_sit: 'Situations',
      n_alerts_sit: (n, g) => `${n} alert${n > 1 ? 's' : ''} · ${g} situation${g > 1 ? 's' : ''}`, sit_line: (n, p, h) => `+ ${n} more item${n > 1 ? 's' : ''} in the same situation · ${p} · over ${h} h`, all: 'All', none: 'None', export_pdf: 'PDF', exp_title: 'Export items', exp_country: 'Export (7 days)', exp_done: n => `${n} item(s) exported`, exp_none: 'Nothing to export.',
      n_alerts: n => `${n} alert${n > 1 ? 's' : ''}`, show_more: n => `Show ${n} more`,
      no_alerts: 'No alert matches these filters for the period.',
      countries_hint: 'Country risk level from 1 (Minimal) to 5 (Extreme), computed from official advisories and recent activity. Click a country for its report.',
      country_ph: 'Filter countries…', news_hint: 'Security-related headlines (≈ 140 countries, over 1,800 outlets, 56 languages). Title and link only.',
      news_ph: 'Filter the feed (country, keyword)…', no_news: 'No article yet.', news_ctx: 'Context', news_ctx_tip: 'Context article (arrest, statement, analysis…): in the feed, not on the map',
      sites_hint: 'Your sites and points of interest, with their watch radius. A site follows every risk; a point of interest only the ticked risk types, from a chosen severity. Matching alerts are flagged throughout the tool.',
      add_poi: 'Add a point of interest', pick_poi: 'Click on the map to place the point of interest', poi_saved: 'Point of interest saved',
      poi_types: 'Risk types followed', poi_types_hint: 'Nothing ticked: every type. Click a group to tick or untick it all.',
      poi_minsev: 'Minimum severity', poi_all: 'Tick all', poi_none: 'Untick all', poi_badge: 'Point of interest', poi_all_types: 'all risks',
      poi_name: 'Point of interest name',
      add_site: 'Add a site', import_sites: 'Import (CSV)', export_sites: 'Export (sites.json)', site_name: 'Site name', site_radius: 'Watch radius (km)',
      save: 'Save', cancel: 'Cancel', pick_site: 'Click on the map to place the site', site_saved: 'Site saved in this browser',
      site_config: 'Defined in config/sites.json', site_local: 'Added in this browser', delete: 'Delete',
      hits: n => n ? `${n} alert${n > 1 ? 's' : ''} within radius` : 'No alert within radius', radius: 'radius',
      export_done: 'File downloaded: copy it to config/sites.local.json so the collector monitors these sites.',
      layers: 'Layers', lyr_events: 'Alerts', lyr_risk: 'Country risk', lyr_sites: 'My sites', lyr_country: 'Country layer',
      cl_risk: 'Country risk (Angor)', cl_meae: 'MEAE heatmap (France)', cl_fcdo: 'FCDO (United Kingdom)', cl_us: 'State Dept (United States)', cl_de: 'Auswärtiges Amt (Germany)', cl_none: 'None',
      min_levels: { 1: 'Normal vigilance', 2: 'Increased vigilance', 3: 'Advised against except essential', 4: 'Advised against all travel' },
      us_levels: { 1: 'Exercise normal precautions', 2: 'Exercise increased caution', 3: 'Reconsider travel', 4: 'Do not travel' },
      zones_note: 'Dashed: only some areas are concerned. Colour = most sensitive area. The official map prevails.',
      official_map: 'Official map', parts: 'some areas', no_adv: 'No known advice', updated_on: 'updated',
      tr_title: 'Transport: airspace and sea lanes', tr_air: 'Airspace to avoid', tr_sea: 'Maritime security advisory',
      tr_until: d => `valid until ${d}`, tr_hint: 'Official advisories for airlines (EASA, FAA) and shipping (MARAD, ReCAAP). They do not change the country risk level.',
      loading_hist: 'Loading historical database…', hist_note: (a, b) => `historical database ${a} → ${b} (UCDP, GDELT, USGS, GDACS, NASA, WHO) then live monitoring`,
      cov_low: 'low coverage', cov_low_tip: 'Our sources report far fewer incidents than the historical average: the situation is probably under-reported.', cov_notice: (a, b) => `Low source coverage: ${a} security incident(s) in 30 days vs ${Math.round(b)} per month historically. Displayed incidents are probably under-reported.`, cov_title: 'Under-covered areas', cov_hint: 'Security incidents in 30 days / historical monthly average (UCDP, GDELT). Indicative.', per_month: '/ month',
      bm_fallback: 'Basemap unavailable: switched to a simpler one.', sum_ai: 'AI summary – to be verified', sum_source: 'From the source', sum_auto: 'Automatic summary',
      basemap: 'Basemap', bm_detail: 'Detailed (roads, towns)', bm_bright: 'High contrast', bm_clean: 'Clean', bm_sat: 'Satellite', bm_topo: 'Topographic', bm_esri: 'Grey (Esri)', bm_plain: 'Neutral (offline)', bm_real: 'Realistic (relief)',
      g_login: 'Sign in', g_signup: 'Create an account', g_pending: 'Account awaiting approval', g_tag: 'Worldwide security monitoring, continuously updated', g_teaser: 'Preview: notable events of the last {d} days, approximate positions', g_off: 'Map reserved for approved accounts', g_off_text: 'Sign in or create an account to see events, their details and analyses.',
      g_more: 'Details, sources, country sheets, filters and alerts are reserved for approved accounts.', g_cats: 'Categories', g_zoom: 'Zoom to these events',
      legend_sev: 'Severity', legend_risk: 'Country risk', legend_auto: 'Dashed outline: auto-detection · white dot: less than 6 h old · ripples: high or critical severity · hover a group: its categories',
      sources_ok: (a, b) => `${a}/${b} <span class="src-word">sources</span>`, updated: 'Updated', stale: 'Stale data',
      sources_total: n => `${n.toLocaleString('en-GB')} <span class="src-word">sources</span>`,
      cr_title: 'Cross-check', cr_ind: (n, m) => `${n} independent source${n > 1 ? 's' : ''}${m > n ? ` (${m} outlets, incl. ${m - n} copies of the same wire or media group)` : ''}`,
      cr_kinds: { capteur: 'official sensor', officiel: 'official body', presse: 'press', 'détection automatique': 'automatic detection', 'réseaux sociaux': 'social media' },
      cr_press: n => `${n} press article${n > 1 ? 's' : ''} attached to this official measurement`,
      cr_unconf: 'Not confirmed by official sensors (USGS, EMSC, GDACS, NOAA…): caution, the report may be old or wrong.',
      cr_disputed: 'Denial reported', cr_magspread: (a, b) => `Magnitude differs between networks: ${a} to ${b}`,
      oh_title: 'Reference outlets', oh_line: (n, l) => `${n.toLocaleString('en-GB')} outlets tracked · ${l.toLocaleString('en-GB')} have already returned headlines`,
      oh_missing: n => `${n} countries without any direct feed (all their outlets checked)`, oh_missing_hint: 'Add by hand an outlet with an RSS feed for these countries in config/press_outlets.json.', oh_direct: (f, c, o, k, n) => `Direct RSS feeds (robots.txt respected): ${f.toLocaleString('en-GB')} found among ${c.toLocaleString('en-GB')} outlets checked (${o.toLocaleString('en-GB')} in the catalogue) · ${k} of ${n} countries covered`,
      oh_muted: n => `Silent outlets to check (${n})`,
      robots_exempt: 'robots.txt: temporary exemption', robots_exempt_hint: 'This site does not allow robots. Temporary exemption until the outlets\' own feeds take over.', oh_hint: 'No headline after 30 queries: wrong domain, closed site or outlet without security news.',
      tg_title: 'Event control', tg_hint: 'Every new item is checked before it reaches the map (physical fact, plausible place and date, readable article for GDELT), then re-checked at every collection. Only accepted events feed the map, alerts and indices.',
      tg_st: { ok: 'accepted', context: 'context (feed)', noise: 'rejected', invalid: 'invalid', pending: 'pending', unverifiable: 'unverifiable' },
      tg_last: 'Last collection', tg_today: 'Today', tg_mem: 'In memory', tg_new: n => `${n} new item${n > 1 ? 's' : ''}`,
      tg_recent: n => `Latest rejected headlines (${n})`, tg_restore: 'Restore', tg_restored: 'Restored', tg_restore_note: 'Restored from event control',
      tg_an_hint: 'Analyst mode: “Restore” forces the item onto the map at the next collection (after exporting verified.json).',
      cov_breakdown: c => `<strong>${c.total.toLocaleString('en-GB')} monitored sources</strong>: ${c.feeds} official, press and API feeds · ${c.outlets.toLocaleString('en-GB')} reference outlets in ${c.countries} countries · ${c.telegram} Telegram channels · ${c.report_feeds} report publishers. Feeds working: ${c.ok}/${c.checked}.`,
      source_status: 'Source status', ok: 'OK', error: 'Error', items: 'items', last_success: 'Last success', paused: 'Paused (repeated failures)', sw_title: 'To fix or disable', sw_hint: 'Sources that never succeeded, are failing, empty or silent for 3 days (or 3 times their usual rhythm). Reported every Monday and handled by the next autonomous session.', sw_st: { config: 'missing credentials', never: 'never succeeded', failing: 'failing', empty: 'never produced anything', silent: 'silent' }, sw_days: n => `for ${n} d`,
      date: 'Incident date', start: 'Start', reported_l: 'Reported', reported_ago: a => `reported ${a}`, incident_of: d => `incident of ${d}`, dating: 'Dating', dating_b: { recoupee: 'incident date read in the text and confirmed by the AI', texte: 'incident date read in the text', ia: 'incident date inferred by the AI', article: 'publication date (no incident date found in the text)', gdelt: 'incident day coded by GDELT (earlier than the articles were read)' }, dating_check: 'to be checked: the text and the AI disagree on the date', dating_late: 'late report of an earlier incident', place: 'Location', country: 'Country', precision: 'Precision', coords: 'Coordinates',
      confidence: 'Confidence', sources: 'Sources', source_lbl: 'Source', outlets: n => `${n} outlet${n > 1 ? 's' : ''}`,
      near_sites: 'Affected sites', zoom: 'Center map', open_source: 'Open source', description: 'Description',
      auto_notice: 'Automatically detected from news coverage, unverified. Confirm location and nature before any decision.',
      multi_source: 'Corroborated by several sources',
      conf: { low: 'Low', medium: 'Medium', high: 'High' },
      prec: { exact: 'Exact point', city: 'City', region: 'Region', country: 'Country (centroid)' },
      risk_level: 'Risk level', components: 'Score components', comp_adv: 'Official advisories', comp_sec: 'Security activity (7 d)',
      comp_haz: 'Hazards and health (7 d)', advisories: 'Travel advisories', recent: 'Recent alerts in the country',
      no_recent: 'No recent alert.', no_data: 'No data', risk_notice: 'Automated decision-support rating. Your analysis can override it (config/risk.json → overrides).',
      analyst: 'Level set by analyst', events_only: 'No official advisory available: rating based on recent activity only.',
      level: 'Level', of: 'of', km: 'km', country_report: 'Country report (PDF)', incidents: 'Incidents',
      empty_title: 'No data yet', empty_body: 'Run the collector in the terminal, from the project folder:',
      empty_after: 'then reload this page.', at_sea: 'At sea',
      analytics: 'Analytics', close: 'Close', a_title: 'Analytics dashboard', a_period: p => `Period: ${p}`,
      k_events: 'Alerts in period', k_critical: 'Critical / high', k_countries: 'High or extreme risk countries', k_sources: 'Active sources', k_press: 'Press headlines (3 d)',
      c_daily: 'Alerts over time by family', c_cats: 'Breakdown by category', c_top: 'Most affected countries', c_sev: 'Breakdown by severity',
      c_risk: 'Countries by risk level', c_src: 'Source contribution',
      print_title: 'Alert extract', print_filters: 'Filters', print_generated: 'Generated on',
      period_lbl: { 24: '24 h', 72: '72 h', 168: '7 d', 720: '30 d', 2160: '3 months', 4320: '6 months', 8760: '1 year', all: 'All' },
      period_long: { 24: 'Last 24 hours', 72: 'Last 72 hours', 168: 'Last 7 days', 720: 'Last 30 days', 2160: 'Last 3 months', 4320: 'Last 6 months', 8760: 'Last 12 months', all: 'All history' }, range_custom: 'Custom range…'
    }
  };

  const FALLBACK_TAX = {
    severity: { 1: { fr: 'Faible', en: 'Low' }, 2: { fr: 'Modérée', en: 'Moderate' }, 3: { fr: 'Élevée', en: 'High' }, 4: { fr: 'Critique', en: 'Critical' } },
    risk_levels: { 1: { fr: 'Minimal', en: 'Minimal' }, 2: { fr: 'Faible', en: 'Low' }, 3: { fr: 'Modéré', en: 'Moderate' }, 4: { fr: 'Élevé', en: 'High' }, 5: { fr: 'Extrême', en: 'Extreme' } },
    groups: {}, categories: {}
  };
  const TAX = (D && D.taxonomy) || FALLBACK_TAX;
  const EVENTS = (D && D.events) || [];
  const RISK = (D && D.countries) || {};
  /* Chargement par période (v0.48) : data.js ne porte que les incidents des 8 derniers jours ; les plus anciens
     (data_older.js) sont chargés à la demande : période élargie, fiche pays, crise, Travel buddy, lien vers un incident. */
  const OLDER = (D && D.older) || null;
  const OLDER_UNTIL = OLDER && OLDER.until ? Date.parse(OLDER.until) : -Infinity;
  let olderStep = OLDER && OLDER.count && !OLDER.merged ? 'todo' : 'done';
  const olderWait = [];
  const olderPending = () => olderStep !== 'done';
  const NEWS = (D && D.news) || [];
  const STATUS = (D && D.status) || [];
  /* Base historique (5 ans) : sommaire chargé au démarrage, années et mois chargés à la demande */
  const HIDX = window.VS_HIST_INDEX || null;
  const HIST_UNTIL = HIDX ? Date.parse(HIDX.until + 'T23:59:59Z') : -Infinity;
  const HIST = [];
  const histYears = new Set();
  const HTAGS = [[], ['auto-detected'], ['multi-source'], ['auto-detected', 'multi-source']];
  const GROUP_COLORS = { security: '#A8322A', political: '#B8862F', natural: '#2F5D62', health: '#7A4E6E', infrastructure: '#5E5A52', diplomatic: '#4E5D7A' };   // v0.151 : charte

  const BASEMAPS = ['detail', 'bright', 'clean', 'realistic', 'satellite', 'topo', 'esri', 'plain'];
  /* ------------------------------------------------------------------ état */
  const state = {
    lang: store.get('vs-lang', (D && D.settings && D.settings.default_lang) || 'fr'),
    theme: store.get('vs-theme', window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'),
    basemap: (b => BASEMAPS.includes(b) ? b : b === 'vector' ? 'clean' : 'detail')(store.get('vs-basemap', 'detail')),
    hours: store.get('vs-hours', 72), range: null, tab: 'alerts', aCountry: '', aGroups: [], aSev: 1, aSource: '', aAuto: true, sort: store.get('vs-sort', null) || 'date', limit: 60,
    groupSits: store.get('vs-group-sit', true), openSits: new Set(),
    sev: store.get('vs-sev', { 1: true, 2: true, 3: true, 4: true }),
    cats: new Set(store.get('vs-cats', Object.keys(TAX.categories))),
    onlySites: false, onlyOngoing: false, hideAuto: store.get('vs-hideauto', false), reliable: store.get('vs-reliable', true),
    selected: null, drawer: null, localSites: store.get('vs-sites', []), picking: false, pick: null,
    countryFilter: '', newsFilter: '', analytics: false,
    legendOpen: store.get('vs-legend', true),
    countryLayer: (v => ['risk', 'meae', 'fcdo', 'us', 'de', 'none'].includes(v) ? v : 'risk')(store.get('vs-clayer', 'risk')),
    onlyVerified: false, onlyWatch: false, countrySort: 'risk', watch: new Set(store.get('vs-watch', [])),
    localCorridors: store.get('vs-corridors', []), drawing: null, crisisFocus: null, chronoAll: false,
    rep: { q: '', geo: '', type: '', theme: '', period: '90', shown: 60 },
    pb: { q: '', iso: '', cat: '', scope: 'all', verified: false, shown: 60 },
    agRange: 30, agScope: 'all', agTypes: new Set(['holiday', 'election', 'religious', 'other']),
    analyst: /[?&]analyste?=1/.test(location.search) || store.get('vs-analyst', false)
  };
  const PULSE = (D && D.pulse) || {};
  // v0.80 : points chauds (veille/hotspots.py) : au moins 3 familles de signaux dans un pays en 48 h
  const HOT = (D && Array.isArray(D.hotspots)) ? D.hotspots : [];
  const HOT_OF = Object.fromEntries(HOT.map(h => [h.iso, h]));
  const CRISES = (D && D.crises) || [];
  const CRISIS_OF = {};
  CRISES.forEach(c => c.events.forEach(id => { if (!CRISIS_OF[id] || CRISIS_OF[id].status !== 'active') CRISIS_OF[id] = c; }));
  const AI_URL = (D && D.settings && (D.settings.ai_url || D.settings.buddy_url)) || '';
  /** Appel au relais IA (Cloudflare Worker) pour une tâche : buddy, gonogo, brief. Lève une erreur si indisponible. */
  async function aiCall(task, q, context, history) {
    if (!AI_URL) throw new Error('no_ai');
    const r = await fetch(AI_URL, { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ task, q, lang: state.lang, context: String(context || '').slice(0, 14000), history: history || [] }) });
    const j = await r.json();
    if (!r.ok || !j.answer) throw new Error(j.error || r.status);
    return j.answer;
  }
  /* ------------------------------------------------------------------ liens partageables (paramètres d'URL) */
  const PARAMS = new URLSearchParams(location.search);
  (function applyParams() {
    const P = PARAMS;
    if (P.has('h')) { const h = P.get('h'); state.hours = h === 'all' ? 'all' : (+h || state.hours); }
    if (P.get('from') && P.get('to')) state.range = { from: P.get('from'), to: P.get('to') };
    if (P.has('sev')) { const v = P.get('sev'); state.sev = { 1: v.includes('1'), 2: v.includes('2'), 3: v.includes('3'), 4: v.includes('4') }; }
    if (P.has('cats')) { const c = P.get('cats').split(',').filter(k => TAX.categories[k]); if (c.length) state.cats = new Set(c); }
    if (P.has('auto')) state.hideAuto = P.get('auto') === '0';
    if (P.has('fiable')) state.reliable = P.get('fiable') !== '0';
    if (P.get('verified') === '1') state.onlyVerified = true;
    if (P.get('watch') === '1') state.onlyWatch = true;
    if (P.has('watchlist')) P.get('watchlist').split(',').filter(x => /^[A-Z]{2}$/.test(x)).forEach(x => state.watch.add(x));
    if (['risk', 'meae', 'fcdo', 'us', 'de', 'none'].includes(P.get('layer'))) state.countryLayer = P.get('layer');
    if (BASEMAPS.includes(P.get('base'))) state.basemap = P.get('base');
    if (['fr', 'en'].includes(P.get('lang'))) state.lang = P.get('lang');
    if (['brief', 'alerts', 'ongoing', 'countries', 'news', 'sites', 'agenda', 'reports', 'trends', 'ew', 'providers'].includes(P.get('tab'))) state.tab = P.get('tab');
    if (P.get('tab') === 'buddy') state.buddyOpen = true;   // v0.67 : le Travel buddy est une bulle de discussion sur la carte
    if (state.tab === 'ew') { state.tab = 'trends'; state.fsView = 'ew'; }   // v0.27 : l'alerte précoce est le niveau « subdivisions » des tendances
    if (P.get('focus')) state.crisisFocus = P.get('focus');
    if (P.get('analyste') === '0') state.analyst = false;
    try { localStorage.setItem('vs-analyst', JSON.stringify(state.analyst)); } catch (e) { /* stockage indisponible */ }
  })();

  const $ = s => document.querySelector(s);
  const $$ = s => Array.from(document.querySelectorAll(s));
  const t = (k, ...a) => { const v = I18N[state.lang][k]; return typeof v === 'function' ? v(...a) : (v ?? k); };
  const helpPage = () => (state.lang === 'en' ? 'help.html' : 'aide.html');   // aide en anglais générée (v0.29)
  // v0.174 : image introuvable (drapeau, carte officielle) retirée ; gestionnaire unique, les pages interdisent les scripts en ligne
  document.addEventListener('error', e => { const i = e.target; if (i.matches && i.matches('img.flag, img[data-fig]')) (i.hasAttribute('data-fig') ? i.parentNode : i).remove(); }, true);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const icon = (n, size) => `<svg viewBox="0 0 24 24"${size ? ` width="${size}" height="${size}"` : ''} fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[n] || ICONS['circle-alert'] || ''}</svg>`;
  const cssVar = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const sevColor = s => cssVar('--sev' + s);
  const riskColor = l => cssVar('--risk' + (l || 0));
  const cat = c => TAX.categories[c] || { icon: 'circle-alert', fr: c, en: c, group: 'natural' };
  const catLabel = c => cat(c)[state.lang];
  const sevLabel = s => (TAX.severity[s] || {})[state.lang] || s;
  const riskLabel = l => (TAX.risk_levels[l] || {})[state.lang] || '—';
  const isAuto = e => (e.tags || []).includes('auto-detected') && !e.verified;
  const hostOf = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return ''; } };

  const countryProps = {};
  COUNTRIES.features.forEach(f => { countryProps[f.properties.iso2] = f.properties; });
  const countryName = iso => iso && countryProps[iso] ? countryProps[iso]['name_' + state.lang] : '';
  const pulseColor = v => state.theme === 'dark' ? (v < 25 ? '#E5544A' : v < 45 ? '#E8813C' : v < 65 ? '#E6B84E' : v < 80 ? '#B9BE5A' : '#5FAE8C')
    : (v < 25 ? '#8E1F1F' : v < 45 ? '#C66A28' : v < 65 ? '#B8862F' : v < 80 ? '#7E8C3A' : '#3C7A57');   // v0.151 : charte
  const pulseLabel = v => t('pulse_scale')[v < 25 ? 0 : v < 45 ? 1 : v < 65 ? 2 : v < 80 ? 3 : 4];
  const flagImg = (iso, w = 20) => iso && iso.length === 2 ? `<img class="flag" src="vendor/flags/${iso.toLowerCase()}.svg" width="${w}" alt="" loading="lazy">` : '';
  /* Couverture des sources : incidents sûreté des 30 derniers jours comparés à la moyenne mensuelle
     de la base historique (12 derniers mois). Indicatif : signale les zones probablement sous-couvertes. */
  const SEC_CATS = new Set(['armed_conflict', 'attack', 'terrorism', 'crime', 'unrest', 'political']);
  function coverageMap() {
    const base = (HIDX && HIDX.baseline_month) || {};
    const since = Date.now() - 30 * 864e5, live = {};
    EVENTS.forEach(e => { if (!e.hist && e.country && e._t >= since && SEC_CATS.has(e.category)) live[e.country] = (live[e.country] || 0) + 1; });
    if (olderPending()) Object.entries(OLDER.sec_by_country || {}).forEach(([iso, n]) => { live[iso] = (live[iso] || 0) + n; });
    const out = {};
    Object.entries(base).forEach(([iso, b]) => {
      if (b < 15) return;
      const ratio = (live[iso] || 0) / b;
      out[iso] = { ratio, live: live[iso] || 0, base: b, level: ratio < 0.2 ? 'low' : ratio < 0.5 ? 'partial' : 'good' };
    });
    return out;
  }

  /** Description lisible (liste) : résumé IA dans la langue choisie, chapeau de la source, titre d'article. */
  function describe(e) {
    const fr = state.lang === 'fr';
    let s = (fr && e.summary_fr) || (e.summary && !/^(Auto-detected|Detected in)/.test(e.summary) ? e.summary : '');
    if (!s && e.snippet) s = e.snippet;
    if (!s && e.headline && e.headline !== e.title) s = e.headline;
    return s || '';
  }
  /** Résumé de 2 à 4 lignes pour la fiche : { text, kind } (kind = ai | source | auto). */
  function summaryOf(e) {
    const s = describe(e);
    const ai = (e.tags || []).includes('ai') && (e.summary_fr || (e.summary && !/^(Auto-detected|Detected in)/.test(e.summary)));
    if (ai) return { text: s, kind: 'ai' };
    if (s && !isAuto(e)) return { text: s, kind: 'source' };
    const auto = autoSummary(e);
    return s && s !== e.title ? { text: `${s.replace(/[.\s]+$/, '')}. ${auto}`, kind: e.snippet ? 'source' : 'auto' } : { text: auto, kind: 'auto' };
  }
  function autoSummary(e) {
    const fr = state.lang === 'fr';
    const where = [e.place, e.country && countryName(e.country) !== e.place ? countryName(e.country) : ''].filter(Boolean).join(', ') || t('at_sea');
    const day = new Date(e.date).toLocaleDateString(fr ? 'fr-FR' : 'en-GB', { day: 'numeric', month: 'long', year: 'numeric' });
    const outlets = [...new Set((e.sources || []).map(x => x.name === 'Press (via GDELT)' ? hostOf(x.url) : x.name).filter(Boolean))];
    let who;
    if (e.source === 'GDELT') {
      const m = /\((\d+) article\(s\), (\d+) outlet/.exec(e.summary || '');
      who = m ? (fr ? `repéré dans ${m[1]} article(s) de ${m[2]} média(s) (GDELT)` : `picked up in ${m[1]} article(s) from ${m[2]} outlet(s) (GDELT)`)
              : (fr ? 'repéré dans la presse (GDELT)' : 'picked up in the press (GDELT)');
    } else {
      const list = outlets.slice(0, 3).join(', ') + (outlets.length > 3 ? '…' : '');
      who = outlets.length > 1 ? (fr ? `rapporté par ${outlets.length} médias (${list})` : `reported by ${outlets.length} outlets (${list})`)
                               : (fr ? `rapporté par ${list || e.source}` : `reported by ${list || e.source}`);
    }
    return fr ? `${catLabel(e.category)} à ${where}, le ${day} : ${who}.${outlets.length > 1 ? ' Plusieurs sources concordent.' : ''}`
              : `${catLabel(e.category)} in ${where} on ${day}: ${who}.${outlets.length > 1 ? ' Several sources concur.' : ''}`;
  }
  /** Libellé clair des sources : « GDELT · 5 médias » ou « USGS + GDACS ». */
  function sourceLabel(e) {
    const srcs = e.sources || [];
    if (e.source === 'GDELT' || e.source === 'Press') {
      const outlets = new Set(srcs.map(s => s.name === 'Press (via GDELT)' ? hostOf(s.url) : s.name).filter(Boolean));
      if (e.source === 'Press') { const o = [...outlets]; return o.length > 2 ? `${o.slice(0, 2).join(', ')} +${o.length - 2}` : o.join(', ') || t('sources'); }
      return `GDELT · ${t('outlets', outlets.size || 1)}`;
    }
    const names = [...new Set(srcs.map(s => s.name))];
    return names.length > 1 ? names.join(' + ') : e.source;
  }

  function fmtDate(iso) {
    try { return new Intl.DateTimeFormat(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(iso)); }
    catch (e) { return iso; }
  }
  function fmtUTC(iso) { return new Date(iso).toISOString().slice(0, 16).replace('T', ' ') + ' UTC'; }
  function ago(iso) {
    const diff = Math.min(0, (Date.parse(iso) - Date.now()) / 1000);
    const rtf = new Intl.RelativeTimeFormat(state.lang, { numeric: 'auto', style: 'short' });
    const a = Math.abs(diff);
    if (a < 3600) return rtf.format(Math.round(diff / 60), 'minute');
    if (a < 86400) return rtf.format(Math.round(diff / 3600), 'hour');
    return rtf.format(Math.round(diff / 86400), 'day');
  }
  // Date de l'incident ≠ date de l'article (v0.123) : un compte rendu publié des jours après le fait affiche le jour du
  // fait et « signalé il y a … », jamais « il y a 12 h » pour une fusillade d'il y a six jours.
  function dayShort(iso) {
    try { return new Date(iso).toLocaleDateString(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { day: 'numeric', month: 'short' }); }
    catch (e) { return String(iso).slice(0, 10); }
  }
  const lateRep = e => !!(e && e.reported && Date.parse(e.reported) - Date.parse(e.date) > 24 * 3600e3);
  const when = e => lateRep(e) ? `${dayShort(e.date)} · ${t('reported_ago', ago(e.reported))}` : ago(e.date);
  function haversine(la1, lo1, la2, lo2) {
    const r = 6371, p1 = la1 * Math.PI / 180, p2 = la2 * Math.PI / 180;
    const dp = p2 - p1, dl = (lo2 - lo1) * Math.PI / 180;
    const a = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
    return 2 * r * Math.asin(Math.sqrt(a));
  }
  function toast(msg, ms = 2800, action) {
    const el = $('#toast'); el.textContent = msg; el.hidden = false;
    if (action) { const b = document.createElement('button'); b.className = 'toast-act'; b.textContent = action.label; b.onclick = () => { el.hidden = true; action.fn(); }; el.append(' ', b); }
    clearTimeout(toast._t); if (ms) toast._t = setTimeout(() => { el.hidden = true; }, ms);
  }

  /* ------------------------------------------------------------------ sites */
  function allSites() {
    const cfg = ((D && D.sites) || []).map((s, i) => ({ ...s, origin: 'config', key: 'c' + i }));
    const loc = state.localSites.map((s, i) => ({ ...s, origin: 'local', key: 'l' + i }));
    return cfg.concat(loc);
  }
  function allCorridors() {
    const cfg = ((D && D.corridors) || []).map((c, i) => ({ ...c, kind: 'corridor', origin: 'config', key: 'k' + i, radius_km: c.buffer_km || 25 }));
    const loc = state.localCorridors.map((c, i) => ({ ...c, kind: 'corridor', origin: 'local', key: 'r' + i, radius_km: c.buffer_km || 25 }));
    return cfg.concat(loc);
  }
  /** Distance (km) d'un point à un trajet : projection locale sur chaque segment. */
  function routeKm(lat, lon, pts) {
    let best = Infinity;
    const k = Math.cos(lat * Math.PI / 180);
    for (let i = 0; i < pts.length - 1; i++) {
      const ax = (pts[i][1] - lon) * 111.32 * k, ay = (pts[i][0] - lat) * 110.57, bx = (pts[i + 1][1] - lon) * 111.32 * k, by = (pts[i + 1][0] - lat) * 110.57;
      const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
      const tt = l2 ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / l2)) : 0;
      best = Math.min(best, Math.hypot(ax + tt * dx, ay + tt * dy));
    }
    return best;
  }
  const routeLength = pts => Math.round(pts.slice(1).reduce((n, p, i) => n + haversine(pts[i][0], pts[i][1], p[0], p[1]), 0));
  /** v0.67 : un point d'intérêt ne suit que les types de risques cochés, à partir de sa gravité minimale ;
      un site (ou un trajet) suit tout. Même règle côté robot (collecte.site_alerts). */
  function siteFollows(s, e) {
    if (s.kind !== 'poi') return true;
    if ((e.severity || 0) < (s.min_severity || 1)) return false;
    return !(s.categories && s.categories.length) || s.categories.includes(e.category);
  }
  function computeProximity() {
    const sites = allSites().concat(allCorridors());
    EVENTS.forEach(e => {
      e._t = Math.min(Date.parse(e.date), Date.now());
      e._near = e.lat == null ? [] : sites.map(s => ({ site: s, d: s.points ? routeKm(e.lat, e.lon, s.points) : haversine(s.lat, s.lon, e.lat, e.lon) }))
        .filter(x => x.d <= (x.site.radius_km || 50) && siteFollows(x.site, e)).sort((a, b) => a.d - b.d);
    });
  }

  /* ------------------------------------------------------------------ carte */
  // Rendu vectoriel étendu bien au-delà de l'écran : plus de zones vides (noires) pendant un déplacement de la carte
  const map = L.map('map', { zoomControl: false, worldCopyJump: true, minZoom: 2, maxZoom: 18, renderer: L.svg({ padding: 0.9 }) }).setView([28, 12], 3);
  // lien permanent vers les informations légales (obligation LCEN : accessibles depuis toutes les pages)
  map.attributionControl.setPrefix(`<a href="legal.html">${esc(t('m_legal'))}</a> | <a href="https://leafletjs.com" target="_blank" rel="noopener">Leaflet</a>`);
  L.control.zoom({ position: 'bottomright' }).addTo(map);
  const OSM_ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';
  const OFM_ATTR = '<a href="https://openfreemap.org">OpenFreeMap</a> ' + OSM_ATTR;
  let baseLayer = null;

  // Fond neutre : pays dessinés à partir de Natural Earth, fonctionne sans Internet
  const landLayer = L.geoJSON(COUNTRIES, { interactive: false, style: () => landStyle() });
  function landStyle() {
    return { fillColor: cssVar('--land'), fillOpacity: 1, color: cssVar('--land-line'), weight: 0.6 };
  }
  map.createPane('labels'); map.getPane('labels').style.zIndex = 450; map.getPane('labels').style.pointerEvents = 'none';
  const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/';
  const ESRI_ATTR = 'Tiles &copy; Esri — Esri, HERE, Garmin, ' + OSM_ATTR;
  let labelLayer = null;
  const ESRI_SVC = 'https://server.arcgisonline.com/ArcGIS/rest/services/';
  // Fonds vectoriels OpenFreeMap : nets à tous les zooms et sur écrans haute définition (routes, villes, relief)
  const OFM_STYLES = { detail: ['liberty', 'dark'], bright: ['bright', 'fiord'], clean: ['positron', 'dark'] };
  const DETAILED = new Set(['detail', 'bright', 'satellite', 'topo', 'realistic']);
  function setBasemap() {
    [baseLayer, labelLayer].forEach(l => { if (l) map.removeLayer(l); });
    baseLayer = labelLayer = null;
    map.removeLayer(landLayer);
    const mode = state.basemap;
    const dark = state.theme === 'dark';
    if (OFM_STYLES[mode] && window.maplibregl && L.maplibreGL && (!maplibregl.supported || maplibregl.supported())) {
      try {
        baseLayer = L.maplibreGL({ style: `https://tiles.openfreemap.org/styles/${OFM_STYLES[mode][dark ? 1 : 0]}`, attribution: OFM_ATTR, interactive: false, padding: 0.4, updateInterval: 16 });
        baseLayer.addTo(map);
        const gl = baseLayer.getMaplibreMap && baseLayer.getMaplibreMap();
        if (gl) {
          gl.on('error', ev => { if (!gl.isStyleLoaded || !gl.isStyleLoaded()) fallbackBasemap(); });
          const styled = () => { if (dark && OFM_STYLES[mode][1] === 'dark') nightStyle(gl); else if (!dark && mode !== 'bright') paperStyle(gl); tuneLabels(gl); };
          if (gl.isStyleLoaded && gl.isStyleLoaded()) styled(); else gl.once('load', styled);
        }
        refreshRiskStyle();
        return;
      } catch (e) { /* repli ci-dessous */ }
    }
    let ok = 0, ko = 0;
    const watch = l => { l.on('tileload', () => { ok++; }); l.on('tileerror', () => { ko++; if (ko >= 6 && ok === 0) fallbackBasemap(true); }); return l; };
    $('#map').classList.toggle('bm-realistic', mode === 'realistic');
    if (mode === 'realistic') {
      /* « Réaliste » : carte physique (relief ombré, teintes d'altitude, fonds marins – Esri / US National Park Service)
         jusqu'au zoom 8, puis imagerie satellite ; frontières et lieux par-dessus à tous les zooms. */
      const phys = watch(L.tileLayer(`${ESRI_SVC}World_Physical_Map/MapServer/tile/{z}/{y}/{x}`, { attribution: 'Tiles &copy; Esri — Source: US National Park Service', maxNativeZoom: 8, maxZoom: 8, className: 'bm-phys' }));
      const sat = L.tileLayer(`${ESRI_SVC}World_Imagery/MapServer/tile/{z}/{y}/{x}`, { attribution: 'Imagery &copy; Esri, Vantor, Earthstar Geographics', minZoom: 9, maxNativeZoom: 18, maxZoom: 18 });
      baseLayer = L.layerGroup([phys, sat]);
      // étiquettes « atlas » (grises, à empattements) sur la carte physique, étiquettes claires sur l'imagerie
      labelLayer = L.layerGroup([
        L.tileLayer(`${ESRI_SVC}Reference/World_Reference_Overlay/MapServer/tile/{z}/{y}/{x}`, { pane: 'labels', maxNativeZoom: 8, maxZoom: 8, className: 'bm-atlas', attribution: 'Esri, Garmin, USGS, NPS' }),
        L.tileLayer(`${ESRI_SVC}Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}`, { pane: 'labels', minZoom: 9, maxNativeZoom: 18, maxZoom: 18 })]);
    } else if (mode === 'satellite') {
      baseLayer = watch(L.tileLayer(`${ESRI_SVC}World_Imagery/MapServer/tile/{z}/{y}/{x}`, { attribution: 'Imagery &copy; Esri, Maxar, Earthstar Geographics', maxNativeZoom: 18, maxZoom: 18 }));
      labelLayer = L.tileLayer(`${ESRI_SVC}Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}`, { pane: 'labels', maxNativeZoom: 18, maxZoom: 18 });
    } else if (mode === 'topo') {
      baseLayer = watch(L.tileLayer(`${ESRI_SVC}World_Topo_Map/MapServer/tile/{z}/{y}/{x}`, { attribution: ESRI_ATTR, maxNativeZoom: 18, maxZoom: 18 }));
    } else if (mode !== 'plain') {
      const v = dark ? 'Dark' : 'Light';
      baseLayer = watch(L.tileLayer(`${ESRI}World_${v}_Gray_Base/MapServer/tile/{z}/{y}/{x}`, { attribution: ESRI_ATTR, maxNativeZoom: 16, maxZoom: 18 }));
      labelLayer = L.tileLayer(`${ESRI}World_${v}_Gray_Reference/MapServer/tile/{z}/{y}/{x}`, { pane: 'labels', maxNativeZoom: 16, maxZoom: 18 });
    }
    if (baseLayer) { baseLayer.addTo(map); if (labelLayer) labelLayer.addTo(map); refreshRiskStyle(); return; }
    landLayer.setStyle(landStyle()); landLayer.addTo(map); landLayer.bringToBack();
    refreshRiskStyle();
  }
  /* « Angor Night » : le style sombre d'OpenFreeMap est presque noir et gris. On le recolore en bleu nuit / ardoise
     (mers plus profondes que les terres, frontières lisibles), avec un léger relief coloré (Natural Earth) aux petits
     zooms pour redonner du volume et de la couleur aux pays. */
  const NIGHT = {
    background: { 'background-color': '#20242A' },
    water: { 'fill-color': '#101317' }, waterway: { 'line-color': '#14191E' },
    landcover_ice_shelf: { 'fill-color': '#2A2F36' }, landcover_glacier: { 'fill-color': '#2A2F36' },
    landuse_residential: { 'fill-color': '#24282E' }, landcover_wood: { 'fill-color': '#1F2622' }, landuse_park: { 'fill-color': '#1F2724' },
    building: { 'fill-color': '#2A2E35', 'fill-outline-color': '#33383F' },
    'aeroway-area': { 'fill-color': '#262A30' }, 'aeroway-runway': { 'line-color': '#3A4048' }, 'aeroway-taxiway': { 'line-color': '#30353C' }, 'aeroway-runway-casing': { 'line-color': 'rgba(80,84,90,0.6)' },
    road_area_pier: { 'fill-color': '#20242A' }, road_pier: { 'line-color': '#20242A' },
    highway_path: { 'line-color': '#2C3036' }, highway_minor: { 'line-color': '#2C3036' },
    highway_major_casing: { 'line-color': 'rgba(70,74,80,0.85)' }, highway_major_inner: { 'line-color': '#353A41' }, highway_major_subtle: { 'line-color': '#33383F' },
    highway_motorway_casing: { 'line-color': 'rgba(96,100,106,0.9)' }, highway_motorway_subtle: { 'line-color': '#3B4047' },
    highway_motorway_inner: { 'line-color': ['interpolate', ['linear'], ['zoom'], 5.8, 'hsla(40,10%,60%,0.4)', 6, '#444950'] },
    railway: { 'line-color': '#363B42' }, railway_minor: { 'line-color': '#363B42' }, railway_transit: { 'line-color': '#363B42' },
    railway_dashline: { 'line-color': '#20242A' }, railway_minor_dashline: { 'line-color': '#20242A' }, railway_transit_dashline: { 'line-color': '#20242A' },
    boundary_state: { 'line-color': '#3A4048' }, 'boundary_country_z0-4': { 'line-color': '#8A8476' }, 'boundary_country_z5-': { 'line-color': '#8A8476' },
    water_name: { 'text-color': '#56779C', 'text-halo-color': 'rgba(11,24,40,0.7)' },
    highway_name_other: { 'text-color': '#7D8CA2', 'text-halo-color': '#152031' }, highway_name_motorway: { 'text-color': '#8A9AB0' },
  };
  const NIGHT_PLACES = { country: ['#E6E0D2', 'rgba(16,19,23,0.9)'], city_large: ['#D6CFBF', 'rgba(16,19,23,0.85)'], city: ['#BDB6A6', 'rgba(16,19,23,0.85)'],
    state: ['#8A8476', 'rgba(16,19,23,0.8)'], other: ['#9C9586', 'rgba(16,19,23,0.8)'] };
  /* v0.151 : charte Cartographe en clair – le fond vectoriel prend les teintes papier (terres crème, eaux sarcelle pâle,
     frontières et noms à l'encre). Calques absents d'un style : ignorés. */
  const PAPER = {
    background: { 'background-color': '#F1EADC' }, water: { 'fill-color': '#C9D9D6' }, waterway: { 'line-color': '#B5CCC8' },
    landuse_residential: { 'fill-color': '#ECE3D2' }, landcover_wood: { 'fill-color': '#DDE2CC' }, landuse_park: { 'fill-color': '#DCE4CF' }, park: { 'fill-color': '#DCE4CF' },
    building: { 'fill-color': '#E3DACA' }, 'boundary_country_z0-4': { 'line-color': '#8A8476' }, 'boundary_country_z5-': { 'line-color': '#8A8476' }, boundary_state: { 'line-color': '#C9BFA9' } };
  const PAPER_PLACES = { country: ['#14171C', 'rgba(243,239,230,0.9)'], city_large: ['#3B3A36', 'rgba(243,239,230,0.85)'], city: ['#4E4B44', 'rgba(243,239,230,0.85)'],
    state: ['#8A8476', 'rgba(243,239,230,0.8)'], other: ['#6A655B', 'rgba(243,239,230,0.8)'] };
  function paperStyle(gl) {
    try {
      Object.entries(PAPER).forEach(([id, paint]) => { if (gl.getLayer(id)) Object.entries(paint).forEach(([k, v]) => gl.setPaintProperty(id, k, v)); });
      gl.getStyle().layers.filter(l => l.type === 'symbol' && l['source-layer'] === 'place').forEach(l => {
        const k = /country/.test(l.id) ? 'country' : /city_large/.test(l.id) ? 'city_large' : /city/.test(l.id) ? 'city' : /state/.test(l.id) ? 'state' : 'other';
        gl.setPaintProperty(l.id, 'text-color', PAPER_PLACES[k][0]); gl.setPaintProperty(l.id, 'text-halo-color', PAPER_PLACES[k][1]);
      });
    } catch (e) { /* style inattendu : on garde le style d'origine */ }
  }
  function nightStyle(gl) {
    try {
      Object.entries(NIGHT).forEach(([id, paint]) => { if (gl.getLayer(id)) Object.entries(paint).forEach(([k, v]) => gl.setPaintProperty(id, k, v)); });
      gl.getStyle().layers.filter(l => l.type === 'symbol' && l['source-layer'] === 'place').forEach(l => {
        const k = /country/.test(l.id) ? 'country' : /city_large/.test(l.id) ? 'city_large' : /city/.test(l.id) ? 'city' : /state/.test(l.id) ? 'state' : 'other';
        gl.setPaintProperty(l.id, 'text-color', NIGHT_PLACES[k][0]); gl.setPaintProperty(l.id, 'text-halo-color', NIGHT_PLACES[k][1]);
      });
      if (gl.getSource('ne2_shaded') && !gl.getLayer('angor-relief')) {
        gl.addLayer({ id: 'angor-relief', type: 'raster', source: 'ne2_shaded', maxzoom: 8,
          paint: { 'raster-opacity': ['interpolate', ['linear'], ['zoom'], 0, 0.5, 4, 0.42, 6.5, 0.18, 7.5, 0],
            'raster-saturation': -0.25, 'raster-brightness-max': 0.42, 'raster-brightness-min': 0.06, 'raster-contrast': 0.05, 'raster-fade-duration': 0 } }, 'water');
      }
    } catch (e) { /* style inattendu : on garde le style d'origine */ }
  }
  /* Étiquettes du fond vectoriel : noms en alphabet latin uniquement (français ou anglais), et affichage
     progressif – pays en vue monde, régions et capitales à partir du zoom 5, villes à 7, bourgs à 9, villages à 12.
     (Le zoom MapLibre vaut le zoom Leaflet moins 1.) */
  function tuneLabels(gl) {
    try {
      const pref = state.lang === 'fr' ? 'name:fr' : 'name:en';
      const nameExpr = ['coalesce', ['get', pref], ['get', 'name:en'], ['get', 'name_en'], ['get', 'name:latin'], ['get', 'name_int']];
      gl.getStyle().layers.forEach(l => {
        if (l.type !== 'symbol') return;
        const tf = gl.getLayoutProperty(l.id, 'text-field');
        if (tf && /name/.test(JSON.stringify(tf))) gl.setLayoutProperty(l.id, 'text-field', nameExpr);
        if (l['source-layer'] !== 'place') return;
        const id = l.id.toLowerCase();
        const min = /country/.test(id) ? null : /state|province/.test(id) ? 4 : /capital/.test(id) ? 4
          : /city/.test(id) ? 6 : /town/.test(id) ? 8 : /village|hamlet|suburb|quarter|neighbo|other|isolated|island/.test(id) ? 11 : 6;
        if (min != null) gl.setLayerZoomRange(l.id, Math.max(min, l.minzoom || 0), l.maxzoom || 24);
      });
    } catch (e) { /* style inattendu : on garde les étiquettes d'origine */ }
  }
  function fallbackBasemap(toPlain) {
    if (fallbackBasemap.done) return;
    fallbackBasemap.done = true;
    state.basemap = toPlain || state.basemap === 'esri' ? 'plain' : 'esri';
    toast(t('bm_fallback'));
    $('#basemap').value = state.basemap; setBasemap();
  }

  const riskLayer = L.geoJSON(COUNTRIES, {
    style: f => countryStyle(f.properties.iso2),
    onEachFeature: (f, layer) => {
      layer.on('click', ev => { if (state.picking || state.drawing) return; L.DomEvent.stopPropagation(ev); openCountry(f.properties.iso2); });
      layer.on('mouseover', () => { if (!state.picking) layer.setStyle({ weight: 1.6, color: cssVar('--ink-2') }); });
      layer.on('mouseout', () => riskLayer.resetStyle(layer));
      // pas d'étiquette au survol : seul le contour du pays est surligné (clic = fiche pays)
    }
  });
  /* Calques des ministères des affaires étrangères (niveaux par pays, couleurs de la carte MEAE) */
  const MIN_SOURCES = { meae: 'MEAE (France)', fcdo: 'FCDO (UK)', us: 'US State Dept', de: 'Auswärtiges Amt (DE)' };
  const MIN_COLORS = { 1: '#3C7A57', 2: '#C9A03A', 3: '#C66A28', 4: '#A8322A' };   // v0.151 : charte
  function advisoryOf(iso, mode) {
    const r = RISK[iso];
    return r && r.advisories ? r.advisories[MIN_SOURCES[mode]] || null : null;
  }
  const minLevel = (a, mode) => mode === 'us' ? a.level : (a.max || a.level);
  function minLabel(a, mode) {
    const lvl = minLevel(a, mode);
    if (mode === 'fcdo' && a.label) return a.label;
    const base = mode === 'us' ? t('us_levels')[lvl] : t('min_levels')[lvl];
    return base + (a.parts && lvl > 1 ? ` (${t('parts')})` : '');
  }
  function countryStyle(iso) {
    const mode = state.countryLayer, dark = state.theme === 'dark';
    const line = dark ? '#3A4A5B' : 'rgba(59,58,54,.55)';   // v0.154 : frontières encre, lisibles sur le papier
    const k = state.basemap === 'realistic' ? 0.4 : DETAILED.has(state.basemap) ? 0.6 : 1;
    // thème sombre : couleurs lumineuses, voile plus dense et contour teinté (effet « néon » discret)
    const fill = (color, lightOp, darkOp) => dark
      ? { fillColor: color, fillOpacity: darkOp, color, opacity: 0.8, weight: 0.9, dashArray: null }
      : { fillColor: color, fillOpacity: Math.min(0.85, lightOp * k * 1.45), color: line, opacity: 1, weight: 0.8, dashArray: null };   // v0.154 : voile renforcé en clair
    if (mode === 'none') return { fillOpacity: 0, opacity: 0, weight: 0 };
    if (mode === 'pulse') {
      const p = PULSE[iso];
      return p ? fill(pulseColor(p.value), 0.5, 0.4) : { fillColor: '#9AA5B1', fillOpacity: dark ? 0.02 : 0.04, color: line, opacity: dark ? 0.35 : 1, weight: 0.6, dashArray: null };
    }
    if (mode === 'risk') {
      const r = RISK[iso];
      return r ? fill(riskColor(r.level), 0.42, 0.4) : { fillColor: '#9AA5B1', fillOpacity: dark ? 0.02 : 0.04, color: line, opacity: dark ? 0.35 : 1, weight: 0.6, dashArray: null };
    }
    const a = advisoryOf(iso, mode);
    if (!a) return { fillColor: '#9AA5B1', fillOpacity: dark ? 0.02 : 0.05, color: line, opacity: dark ? 0.35 : 1, weight: 0.5, dashArray: null };
    const c = MIN_COLORS[minLevel(a, mode)] || '#9AA5B1';
    if (a.parts) return { fillColor: c, fillOpacity: (dark ? 0.24 : Math.min(0.7, 0.32 * k * 1.45)), color: c, opacity: dark ? 0.8 : 1, weight: 1.4, dashArray: '4 3' };
    return fill(c, 0.55, 0.42);
  }
  function refreshRiskStyle() { try { riskLayer.setStyle(f => countryStyle(f.properties.iso2)); } catch (e) { /* couche pas encore créée */ } }

  /* ------------------------------------------------------------------ marqueurs (v0.21)
     Évènement : pastille en relief (dégradé), anneau translucide, icône de catégorie ; ondes concentriques pour les
     gravités 3 et 4, point « nouveau » pour moins de 6 h, contour pointillé pour la détection automatique, apparition
     animée. Groupe : anneau découpé par gravité autour du nombre ; au survol (souris), les catégories du groupe se
     déploient en étoile autour du nombre, reliées par des traits discrets (clic = zoom sur ces évènements). */
  const SEVC = {};
  const sevC = s => SEVC[state.theme + s] || (SEVC[state.theme + s] = sevColor(s));
  const HOVER = !!(window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches);
  const cluster = L.markerClusterGroup({
    showCoverageOnHover: false, maxClusterRadius: 46, disableClusteringAtZoom: 9, spiderfyOnMaxZoom: true, zoomToBoundsOnClick: true,
    spiderLegPolylineOptions: { weight: 1.2, color: '#8796A8', opacity: 0.7 },
    iconCreateFunction: clusterIcon
  });
  function clusterIcon(c) {
    const ms = c.getAllChildMarkers(), n = ms.length, by = [0, 0, 0, 0, 0];
    ms.forEach(m => { by[m.options.sev || 1] += 1; });
    const max = [4, 3, 2, 1].find(k => by[k]) || 1;
    const S = n < 10 ? 40 : n < 50 ? 46 : n < 200 ? 54 : 62, r = S / 2 - 3.5, C = 2 * Math.PI * r, gap = [1, 2, 3, 4].filter(k => by[k]).length > 1 ? 2.2 : 0;
    let off = 0;
    const segs = [4, 3, 2, 1].filter(k => by[k]).map(k => {
      const len = C * by[k] / n, d = `${Math.max(len - gap, 0.8).toFixed(2)} ${(C - Math.max(len - gap, 0.8)).toFixed(2)}`;
      const el = `<circle cx="${S / 2}" cy="${S / 2}" r="${r}" stroke="${sevC(k)}" stroke-dasharray="${d}" stroke-dashoffset="${(-off).toFixed(2)}"/>`;
      off += len; return el;
    }).join('');
    return L.divIcon({ className: 'clx-wrap', iconSize: [S, S],
      html: `<div class="clx m${max}" style="--c:${sevC(max)};--s:${S}px">${max === 4 ? '<span class="clx-halo"></span>' : ''}
        <svg class="clx-ring" viewBox="0 0 ${S} ${S}" width="${S}" height="${S}" aria-hidden="true"><g transform="rotate(-90 ${S / 2} ${S / 2})">${segs}</g></svg>
        <span class="clx-core"><b>${n}</b></span></div>` });
  }
  const markers = {};
  const sitesLayer = L.layerGroup();

  function markerIcon(e, selected) {
    const s = e.severity, size = s === 4 ? 34 : s === 3 ? 30 : 26;
    const fresh = Date.now() - (e._t || 0) < 6 * 3600e3;
    return L.divIcon({ className: 'mk2-wrap', iconSize: [size, size],
      html: `<div class="mk2 s${s}${isAuto(e) ? ' auto' : ''}${selected ? ' sel' : ''}${fresh ? ' new' : ''}" style="--c:${sevC(s)};--d:${Math.round(Math.random() * 220)}ms">${s >= 3 ? '<span class="mk2-halo"></span>' : ''}<span class="mk2-core">${icon(cat(e.category).icon)}</span></div>` });
  }

  /* Étoile des catégories au survol d'un groupe */
  let burst = null;
  function hideBurst() {
    if (!burst) return;
    const { el, icon: ic, z } = burst; burst = null;
    el.classList.add('out'); setTimeout(() => el.remove(), 160);
    if (ic) { ic.style.zIndex = z; ic.classList.remove('clx-open'); }
  }
  function showBurst(c) {
    const ic = c._icon; if (!ic || (burst && burst.c === c)) return;
    hideBurst();
    const ms = c.getAllChildMarkers(), by = {};
    ms.forEach(m => { const k = m.options.cat; const o = by[k] || (by[k] = { k, n: 0, sev: 1 }); o.n += 1; o.sev = Math.max(o.sev, m.options.sev || 1); });
    let cats = Object.values(by).sort((a, b) => b.n - a.n || b.sev - a.sev);
    if (cats.length < 2) return;                                      // une seule catégorie : rien à déplier
    const MAXB = 7;
    if (cats.length > MAXB) { const rest = cats.slice(MAXB - 1); cats = cats.slice(0, MAXB - 1).concat([{ k: '_more', n: rest.reduce((a, x) => a + x.n, 0), sev: Math.max(...rest.map(x => x.sev)), more: rest.length }]); }
    const S = ic.offsetWidth || 40, R = S / 2 + 40, B = 32, K = cats.length;
    const pts = cats.map((x, i) => { const a = -Math.PI / 2 + i * 2 * Math.PI / K; return { ...x, x: Math.cos(a) * R, y: Math.sin(a) * R, a }; });
    const W = 2 * (R + B);
    const el = document.createElement('div');
    el.className = 'burst'; el.style.setProperty('--w', W + 'px');
    el.innerHTML = `<span class="burst-disk"></span>
      <svg class="burst-links" width="${W}" height="${W}" viewBox="${-W / 2} ${-W / 2} ${W} ${W}" aria-hidden="true">${pts.map((p, i) =>
        `<line x1="${(Math.cos(p.a) * (S / 2 + 3)).toFixed(1)}" y1="${(Math.sin(p.a) * (S / 2 + 3)).toFixed(1)}" x2="${(p.x - Math.cos(p.a) * (B / 2 + 2)).toFixed(1)}" y2="${(p.y - Math.sin(p.a) * (B / 2 + 2)).toFixed(1)}" pathLength="1" style="--i:${i};stroke:${sevC(p.sev)}"/>`).join('')}</svg>
      ${pts.map((p, i) => `<button type="button" class="bb" data-bcat="${esc(p.k)}" style="--x:${p.x.toFixed(1)}px;--y:${p.y.toFixed(1)}px;--c:${sevC(p.sev)};--i:${i}"
        aria-label="${esc(p.k === '_more' ? t('g_cats') : catLabel(p.k))} (${p.n})">
        <span class="bb-ico">${p.k === '_more' ? `<small>+${p.more}</small>` : icon(cat(p.k).icon)}</span><b>${p.n}</b>
        <span class="bb-l ${p.y > 4 ? 'dn' : p.y < -4 ? 'up' : p.x > 0 ? 'rt' : 'lt'}">${esc(p.k === '_more' ? t('g_cats') : catLabel(p.k))}</span></button>`).join('')}`;
    el.querySelectorAll('.bb').forEach(btn => {
      L.DomEvent.disableClickPropagation(btn);
      L.DomEvent.on(btn, 'click', ev => { L.DomEvent.stop(ev); const k = btn.dataset.bcat; hideBurst(); zoomToCat(c, k === '_more' ? null : k); });
    });
    L.DomEvent.on(el.querySelector('.burst-disk'), 'click', ev => { L.DomEvent.stop(ev); hideBurst(); zoomToCat(c, null); });
    ic.appendChild(el);
    burst = { c, el, icon: ic, z: ic.style.zIndex };
    ic.style.zIndex = 100000; ic.classList.add('clx-open');
  }
  /** Zoom sur les évènements d'une catégorie du groupe (ou tout le groupe) ; un seul évènement : on l'ouvre. */
  function zoomToCat(c, k) {
    const ms = k ? c.getAllChildMarkers().filter(m => m.options.cat === k) : c.getAllChildMarkers();
    if (ms.length === 1 && ms[0].options.eid) {
      const e = EVENTS.find(x => x.id === ms[0].options.eid);
      if (e && GUEST.on) { cluster.zoomToShowLayer(ms[0], () => guestPopup(e)); return; }
      if (e) { openEvent(e.id, true); return; }
    }
    const b = L.latLngBounds(ms.map(m => m.getLatLng()));
    if (map.getBoundsZoom(b, false, L.point(80, 80)) <= map.getZoom()) { c.spiderfy(); return; }
    map.flyToBounds(b, { padding: [80, 80], maxZoom: 12, duration: 0.75 });
  }
  if (HOVER) {
    cluster.on('clustermouseover', ev => showBurst(ev.layer));
    cluster.on('clustermouseout', ev => { if (burst && burst.c === ev.layer) hideBurst(); });
    map.on('zoomstart movestart', hideBurst);
    cluster.on('animationend spiderfied', hideBurst);
  }

  /* ------------------------------------------------------------------ filtrage */
  function windowBounds() {
    if (state.range) return [Date.parse(state.range.from + 'T00:00:00'), Date.parse(state.range.to + 'T23:59:59')];
    return [state.hours === 'all' ? -Infinity : Date.now() - state.hours * 3600e3, Infinity];
  }
  const inWindow = e => { const [a, b] = windowBounds(); return e._t >= a && e._t <= b; };
  function periodLabel() {
    if (state.range) return `${fmtDay(state.range.from)} → ${fmtDay(state.range.to)}`;
    return t('period_lbl')[state.hours] || state.hours;
  }
  const fmtDay = d => new Date(d + 'T12:00:00').toLocaleDateString(state.lang === 'fr' ? 'fr-FR' : 'en-GB');
  /* Alerte « en cours » (72 h) : critique ; élevée et fiable ; catastrophe active ; recoupée ;
     évolutive ; ou proche d'un de vos sites. Les détections isolées de confiance faible sont exclues. */
  function isOngoing(e) {
    if (Date.now() - e._t > 72 * 3600e3) return false;
    const reliable = e.confidence !== 'low';
    const evolving = e.start && Date.parse(e.date) - Date.parse(e.start) > 6 * 3600e3;
    return e.severity >= 4 || (e.severity >= 3 && reliable) ||
      (e.source === 'GDACS' && e.severity >= 3) || (e.source === 'NASA EONET' && e.severity >= 2) ||
      ((e.tags || []).includes('multi-source') && e.severity >= 2) || (evolving && e.severity >= 2 && reliable) ||
      (e._near.length > 0 && e.severity >= 2 && reliable);
  }
  function crisisLevel(evs) {
    if (evs.some(e => e.severity >= 4) || evs.length >= 5) return 'major';
    return evs.length >= 2 ? 'crisis' : 'alert';
  }
  /* Mode fiable : une détection automatique d'une source peu fiable (D, E, F) reste masquée tant qu'elle n'est pas
     recoupée par une autre source, ni proche d'un de vos sites (on préfère alors la montrer, signalée « auto »). */
  function hiddenByReliable(e) {
    if (!state.reliable || !isAuto(e) || e.verified) return false;
    const letter = (e.admiralty || 'F')[0];
    if (!'DEF'.includes(letter)) return false;
    return !(e.tags || []).includes('multi-source') && e.confidence !== 'high' && !(e._near && e._near.length);
  }
  const baseFilter = e => (!state.onlyOngoing || isOngoing(e)) && inWindow(e) && state.cats.has(e.category) && !(state.hideAuto && isAuto(e)) && !hiddenByReliable(e) && !(state.onlySites && !e._near.length)
    && !(e._false && !state.analyst) && !(state.onlyVerified && !e.verified) && !(state.onlyWatch && !state.watch.has(e.country));
  const visible = () => state.crisisFocus ? EVENTS.filter(e => (CRISES.find(c => c.id === state.crisisFocus) || { events: [] }).events.includes(e.id))
    : EVENTS.filter(e => baseFilter(e) && state.sev[e.severity]);
  /* Pertinence (v0.75) : d'abord ce qui touche vos sites, trajets et points d'intérêt, par tranche de distance
     (10, 25, 50 km, puis dans le rayon), puis la gravité, puis la date. Sans site, revient à « plus graves ». */
  const nearBand = e => { const n = e._near && e._near[0]; return !n ? 9 : n.d <= 10 ? 0 : n.d <= 25 ? 1 : n.d <= 50 ? 2 : 3; };
  const SORTS = {
    date: (a, b) => b._t - a._t || b.severity - a.severity,
    severity: (a, b) => b.severity - a.severity || b._t - a._t,
    relevance: (a, b) => nearBand(a) - nearBand(b) || b.severity - a.severity || b._t - a._t,
  };
  const sorted = list => list.slice().sort(SORTS[state.sort] || SORTS.date);
  // avec des sites, trajets ou points d'intérêt, la liste s'ouvre triée par pertinence (sauf choix déjà fait)
  if (!store.get('vs-sort', null) && ((D && ((D.sites || []).length || (D.corridors || []).length)) || state.localSites.length || (state.localCorridors || []).length)) state.sort = 'relevance';
  /* Situations (v0.75) : les fiches d'un même événement en cours (même pays, même famille, proches dans l'espace et à
     moins de 48 h les unes des autres, de proche en proche) forment UNE ligne ; la plus pertinente la représente et
     les autres se déplient. Les doublons stricts sont déjà fusionnés par le robot (veille/dedupe.py) ; les crises de
     plusieurs jours restent dans « En cours ». Familles et distances : celles des chronologies (veille/crises.py),
     plafonnées à 150 km. */
  const SIT_FAMILIES = { violence: [['armed_conflict', 'attack', 'terrorism'], 60], unrest: [['unrest', 'political'], 40], crime: [['crime'], 25],
    weather: [['storm', 'cyclone', 'flood', 'landslide', 'extreme_temp'], 150], earthquake: [['earthquake'], 150], wildfire: [['wildfire'], 60],
    volcano: [['volcano'], 80], health: [['health'], 150], cyber: [['cyber', 'infrastructure'], 150] };
  const SIT_OF = {}; Object.entries(SIT_FAMILIES).forEach(([f, [cats, km]]) => cats.forEach(c => { SIT_OF[c] = [f, km]; }));
  const SIT_GAP_MS = 48 * 3600e3, SIT_SPAN_MS = 72 * 3600e3;   // au-delà de 72 h, c'est une crise (onglet « En cours »)
  function situations(list) {
    const parent = new Map(list.map(e => [e.id, e.id]));
    const find = x => { while (parent.get(x) !== x) { parent.set(x, parent.get(parent.get(x))); x = parent.get(x); } return x; };
    const first = new Map(list.map(e => [e.id, e._t]));   // début de chaque situation (racine)
    const buckets = {};
    list.forEach(e => { const f = SIT_OF[e.category]; if (f && e.lat != null && e.country) (buckets[e.country + '|' + f[0]] = buckets[e.country + '|' + f[0]] || []).push(e); });
    Object.values(buckets).forEach(items => {
      if (items.length < 2) return;
      const km = SIT_OF[items[0].category][1];
      items.sort((a, b) => a._t - b._t);
      for (let i = 0; i < items.length; i++) {
        for (let j = i + 1; j < items.length && items[j]._t - items[i]._t <= SIT_GAP_MS; j++) {
          const ri = find(items[i].id), rj = find(items[j].id);
          if (ri === rj || haversine(items[i].lat, items[i].lon, items[j].lat, items[j].lon) > km) continue;
          const start = Math.min(first.get(ri), first.get(rj)), end = Math.max(items[j]._t, items[i]._t);
          if (end - start > SIT_SPAN_MS) continue;
          parent.set(rj, ri); first.set(ri, start);
        }
      }
    });
    const groups = new Map();
    sorted(list).forEach(e => { const r = find(e.id); if (!groups.has(r)) groups.set(r, []); groups.get(r).push(e); });
    return [...groups.values()].map(items => ({ id: 'sit-' + items[0].id, lead: items[0], items }));
  }

  /* ------------------------------------------------------------------ rendu */
  function renderAll() {
    const list = visible();
    renderSevSummary(); renderFilters(); renderAlerts(list); renderMap(list);
    renderCountries(); renderNews(); renderSites(); renderOngoing(); renderChrono(); renderLegend(); renderHealth(); renderTabs();
    $('#btn-analytics').innerHTML = icon('chart-column') + `<span>${esc(t('analytics'))}</span>`;
    $('#btn-export').innerHTML = icon('printer') + esc(t('export_pdf'));
    const ex = $('#btn-export-fmt'); if (ex) { ex.innerHTML = expButtons('data-exp-list'); ex.title = t('exp_title'); }
    if (state.analytics) renderAnalytics();
  }

  function renderOngoing() {
    const on = EVENTS.filter(e => isOngoing(e) && !(state.hideAuto && isAuto(e)) && !hiddenByReliable(e));
    const by = {};
    on.forEach(e => { const k = e.country || '_sea'; (by[k] = by[k] || []).push(e); });
    const crises = Object.entries(by).map(([iso, evs]) => ({ iso, evs: evs.sort((a, b) => b.severity - a.severity || b._t - a._t),
      max: Math.max(...evs.map(e => e.severity)), risk: (RISK[iso] || {}).level || 0 }))
      .sort((a, b) => ({ major: 2, crisis: 1, alert: 0 }[crisisLevel(b.evs)] - { major: 2, crisis: 1, alert: 0 }[crisisLevel(a.evs)]) || b.max - a.max || b.risk - a.risk || b.evs.length - a.evs.length);
    $('#ongoing-count').textContent = t('n_crises', crises.length, on.length);
    $('#only-ongoing').checked = state.onlyOngoing;
    $('#ongoing-list').innerHTML = crises.length ? crises.map(c => `<li class="crisis">
      <div class="c-head" data-country="${c.iso === '_sea' ? '' : c.iso}"><span class="lvl" style="background:${sevColor(c.max)}">${c.evs.length}</span>
        <div><div class="n">${c.iso === '_sea' ? '' : flagImg(c.iso)}${esc(c.iso === '_sea' ? t('at_sea') : countryName(c.iso))} <span class="crisis-tag ${crisisLevel(c.evs)}">${t('crisis_' + crisisLevel(c.evs))}</span></div><div class="s">${c.risk ? `${t('risk_level')} ${c.risk} · ${esc(riskLabel(c.risk))}` : ''}</div></div></div>
      <ul class="mini-list">${c.evs.slice(0, 5).map(e => `<li data-event="${esc(e.id)}"><span class="dot" style="background:${sevColor(e.severity)}"></span><span class="t">${ttl(e)}</span><span class="w">${esc(when(e))}</span></li>`).join('')}</ul>
      ${c.evs.length > 5 ? `<div class="hint">+ ${c.evs.length - 5}</div>` : ''}</li>`).join('') : `<li class="empty">${t('no_ongoing')}</li>`;
  }

  const crisisTitle = c => state.lang === 'fr' ? c.title : (c.title_en || c.title);
  function dailyBars(c, w = 120, h = 26) {
    const days = [];
    for (let d = new Date(c.start.slice(0, 10) + 'T12:00:00Z'); d.toISOString().slice(0, 10) <= c.last.slice(0, 10); d.setUTCDate(d.getUTCDate() + 1)) days.push(d.toISOString().slice(0, 10));
    const mx = Math.max(...days.map(d => (c.daily[d] || [0])[0]), 1), bw = w / days.length;
    return `<svg class="bars" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" preserveAspectRatio="none">${days.map((d, i) => { const v = (c.daily[d] || [0, 0]); const bh = Math.max(v[0] ? 2 : 0, v[0] / mx * (h - 2));
      return `<rect x="${(i * bw + 0.5).toFixed(1)}" y="${(h - bh).toFixed(1)}" width="${Math.max(1, bw - 1).toFixed(1)}" height="${bh.toFixed(1)}" fill="${v[1] ? sevColor(v[1]) : 'transparent'}"><title>${d} : ${v[0]}</title></rect>`; }).join('')}</svg>`;
  }
  const trendChip = c => c.status === 'ended' ? `<span class="trend t-ended">${esc(t('status_ended'))}</span>`
    : `<span class="trend t-${c.status === 'calmed' ? 'calmed' : c.trend}">${esc(c.status === 'calmed' ? t('status_calmed') : t('trend')[c.trend])}</span>`;
  // v0.93 : vie d'une situation (mises à jour notées par le robot, veille/crises.py → lifecycle)
  const crUpd = u => (state.lang === 'fr' ? u.fr : u.en) || u.fr || '';
  const crLastUpd = c => (c.updates && c.updates.length ? c.updates[0] : null);
  function renderChrono() {
    const list = CRISES.filter(c => state.chronoAll || c.status === 'active').filter(c => !(state.onlyWatch && !state.watch.has(c.country)));
    $('#chrono-count').textContent = t('chrono_n', CRISES.filter(c => c.status === 'active').length, CRISES.length);
    $('#chrono-all').textContent = state.chronoAll ? t('chrono_active') : t('chrono_all');
    $('#chrono-list').innerHTML = list.length ? list.map(c => `<li class="chrono" data-crisis="${c.id}">
      <span class="lvl" style="background:${sevColor(c.max_severity)}">${c.n}</span>
      <div><div class="n">${flagImg(c.country)}${esc(crisisTitle(c))}</div>
        <div class="s">${esc(fmtDay(c.start.slice(0, 10)))} → ${esc(fmtDay(c.last.slice(0, 10)))} · ${esc(t('chrono_days', Object.keys(c.daily).length))} ${trendChip(c)}</div>
        ${crLastUpd(c) ? `<div class="s cr-upd">${icon('refresh-cw', 12)} ${esc(t('cr_upd_last', ago(crLastUpd(c).at)))} : ${esc(crUpd(crLastUpd(c)))}</div>` : ''}</div>
      ${dailyBars(c, 70, 22)}</li>`).join('') : `<li class="empty">${t('chrono_none')}</li>`;
  }
  function openCrisis(id, fly = true) {
    const c = CRISES.find(x => x.id === id); if (!c) return;
    if (olderPending()) return ensureOlder(() => openCrisis(id, fly));   // chronologie complète de la crise
    closeAnalytics();
    const evs = EVENTS.filter(e => c.events.includes(e.id)).sort((a, b) => b._t - a._t);
    const byDay = {};
    evs.forEach(e => { (byDay[e.date.slice(0, 10)] = byDay[e.date.slice(0, 10)] || []).push(e); });
    if (fly) map.flyToBounds([[c.bbox[0], c.bbox[1]], [c.bbox[2], c.bbox[3]]], { padding: [60, 60], maxZoom: 9, duration: 0.8 });
    const sum = state.lang === 'fr' ? c.summary_fr : c.summary_en;
    openDrawer(`<div class="d-head">
        <div class="d-kicker">${icon('activity', 14)} ${esc(t('chrono_timeline'))} · ${trendChip(c)}</div>
        <h2 class="d-title">${flagImg(c.country, 26)}${esc(crisisTitle(c))}</h2>
        ${c.status === 'ended' && (c.bilan_fr || c.bilan_en) ? `<div class="notice cr-bilan" aria-label="${esc(t('cr_bilan'))}">${icon('clipboard-check', 14)} ${esc(state.lang === 'fr' ? c.bilan_fr : c.bilan_en)}</div>` : ''}
        <div class="d-sum"><p class="d-desc">${esc(sum)}</p><span class="d-sum-kind">${esc(c.summary_kind === 'ai' ? t('sum_ai_crisis') : t('sum_auto'))}</span></div>
        <div class="site-actions"><button class="btn primary" data-focus="${c.id}">${icon('map', 15)}${esc(t('chrono_show'))}</button>
          <a class="btn" href="#" data-country="${c.country}">${icon('globe', 15)}${esc(countryName(c.country))}</a></div>
      </div>
      <div class="d-sec"><div class="stats">
        <div class="stat"><div class="n">${c.n}</div><div class="l">${esc(t('incidents'))}</div></div>
        <div class="stat"><div class="n">${Object.keys(c.daily).length}</div><div class="l">${esc(t('chrono_days', Object.keys(c.daily).length).replace(/^\d+ /, ''))}</div></div>
        <div class="stat"><div class="n">${c.n_sources}</div><div class="l">${esc(t('sources'))}</div></div>
        <div class="stat"><div class="n" style="color:${sevColor(c.max_severity)}">${c.max_severity}/4</div><div class="l">${esc(t('max_sev'))}</div></div></div></div>
      ${c.updates && c.updates.length ? `<div class="d-sec"><h3>${icon('refresh-cw', 14)} ${esc(t('cr_upd_title'))}</h3><ul class="cr-updates">${c.updates.map(u => `<li class="k-${esc(u.kind)}"><span class="w">${esc(ago(u.at))}</span><span>${esc(crUpd(u))}</span></li>`).join('')}</ul>${c.tracked_since ? `<div class="hint">${esc(t('cr_tracked', fmtDay(c.tracked_since.slice(0, 10))))}</div>` : ''}</div>` : ''}
      <div class="d-sec"><h3>${t('chrono_daily')}</h3>${dailyBars(c, 320, 60)}<div class="hint">${esc(t('peak'))} : ${esc(fmtDay(c.peak))} · ${esc((c.places || []).join(', '))}</div></div>
      <div class="d-sec"><h3>${t('chrono_timeline')}</h3><div class="timeline">${Object.entries(byDay).map(([d, list]) => `<div class="tl-day"><div class="tl-date">${esc(fmtDay(d))}</div>
        <ul class="mini-list">${list.map(e => `<li data-event="${esc(e.id)}"><span class="dot" style="background:${sevColor(e.severity)}"></span><span class="t">${ttl(e)}<br><span class="muted small">${esc(new Date(e.date).toLocaleTimeString(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { hour: '2-digit', minute: '2-digit' }))} · ${esc(e.place || '')}</span></span><span class="w">${admBadge(e)}</span></li>`).join('')}</ul></div>`).join('')}</div></div>`, 'crisis', id);
  }
  function focusCrisis(id) {
    state.crisisFocus = id; state.tab = 'alerts'; renderTabs(); renderAll();
    const c = CRISES.find(x => x.id === id);
    if (c) map.flyToBounds([[c.bbox[0], c.bbox[1]], [c.bbox[2], c.bbox[3]]], { padding: [60, 60], maxZoom: 9, duration: 0.8 });
  }

  /* ------------------------------------------------------------------ agenda */
  function ensureCalendar(done) {
    if (window.VS_CALENDAR || ensureCalendar.failed) return done();
    loadScript('data/calendar.js').then(() => { if (!window.VS_CALENDAR) ensureCalendar.failed = true; done(); }, () => { ensureCalendar.failed = true; done(); });
  }
  // pays à majorité musulmane (fêtes religieuses calculées affichées dans leur fiche)
  const MUSLIM = new Set('AF AL AZ BH BD BN BF TD KM DJ EG GM GN ID IR IQ JO KZ XK KW KG LB LY MY MV ML MR MA NE NG OM PK PS QA SA SN SL SO SD SY TJ TN TR TM AE UZ EH YE'.split(' '));
  const agTypeOf = e => ['holiday', 'election', 'religious'].includes(e.type) ? e.type : 'other';
  const agPlace = e => e.iso ? flagImg(e.iso) + esc(countryName(e.iso) || e.iso) : esc(e.type === 'religious' ? t('ag_muslim') : t('ag_world'));
  const agTitle = e => state.lang === 'fr' ? e.t_fr : (e.t_en || e.t_fr);
  function agendaItems(from, to, isos) {
    return (((window.VS_CALENDAR || {}).events) || []).filter(e => (e.e || e.d) >= from && e.d <= to && (!isos || !e.iso || isos.has(e.iso)));
  }
  function renderAgenda() {
    const el = $('#agenda-list');
    if (!window.VS_CALENDAR) { el.innerHTML = `<li class="empty">${esc(ensureCalendar.failed ? t('ag_missing') : t('ag_loading'))}</li>`; if (!ensureCalendar.failed) ensureCalendar(renderAgenda); return; }
    $('#ag-range').value = String(state.agRange); $('#ag-scope').value = state.agScope;
    $('#ag-types').innerHTML = Object.entries(t('ag_types')).map(([k, v]) => `<button class="chip" data-agt="${k}" aria-pressed="${state.agTypes.has(k)}">${esc(v)}</button>`).join('');
    const today = new Date().toISOString().slice(0, 10), end = new Date(Date.now() + state.agRange * 864e5).toISOString().slice(0, 10);
    const isos = state.agScope === 'watch' ? state.watch : null;
    const items = agendaItems(today, end, isos).filter(e => state.agTypes.has(agTypeOf(e)));
    const dated = items.filter(e => e.prec !== 'year'), undated = agendaItems(today, new Date(Date.now() + 400 * 864e5).toISOString().slice(0, 10), isos).filter(e => e.prec === 'year' && state.agTypes.has('election'));
    const byDay = {};
    dated.forEach(e => { const d = e.d < today ? today : e.d; (byDay[d] = byDay[d] || []).push(e); });
    const row = e => `<li class="ag-item"${e.iso ? ` data-country="${e.iso}"` : ''}><span class="ag-type ag-${agTypeOf(e)}">${esc(t('ag_type')[e.type] || t('ag_type').other)}</span>
      <div><div class="n">${agPlace(e)}</div><div class="s">${esc(agTitle(e))}${e.e && e.e !== e.d ? ` → ${esc(fmtDay(e.e))}` : ''}${e.prec === 'month' ? ` <span class="muted">(${esc(t('ag_month'))})</span>` : ''}</div>
      ${e.note_fr ? `<div class="muted small">${esc(state.lang === 'fr' ? e.note_fr : e.note_en || e.note_fr)}</div>` : ''}</div></li>`;
    el.innerHTML = (Object.keys(byDay).length ? Object.entries(byDay).sort().map(([d, list]) => `<li class="ag-day">${esc(new Date(d + 'T12:00:00').toLocaleDateString(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { weekday: 'short', day: 'numeric', month: 'short' }))}</li>${list.map(row).join('')}`).join('')
      : `<li class="empty">${t('ag_empty')}</li>`) + (undated.length ? `<li class="ag-day">${esc(t('ag_year'))}</li>` + undated.map(e => row({ ...e, t_fr: e.t_fr, prec: 'year' })).join('') : '');
  }
  /* Prestataires de services aux voyageurs (annuaire : docs/providers-lib.js, docs/data/providers.js) */
  function ensureProviders(done) {
    if (window.VS_PROVIDERS || ensureProviders.failed) return done();
    loadScript('data/providers.js').then(() => { if (!window.VS_PROVIDERS) ensureProviders.failed = true; done(); });
  }
  /* v0.39 : avis officiels sur l'espace aérien (EASA) et les eaux (MARAD) du pays ; sans effet sur le niveau de risque.
     Chaque ligne de l'avis est une rangée de la grille .adv (pas de <br>). */
  function transportSection(r) {
    const items = (r && r.transport) || [];
    if (!items.length) return '';
    const fmt = d => d ? new Date(d + 'T12:00:00Z').toLocaleDateString(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) : '';
    const li = i => {
      const zones = (i.regions || []).map(z => z[state.lang] || z.en).join(' · ');
      const meta = [i.source, zones, i.until ? t('tr_until', fmt(i.until)) : ''].filter(Boolean).join(' · ');
      return `<li class="adv"><span class="dot" style="background:${i.kind === 'air' ? '#2F6FB3' : '#0E7C86'}"></span><span>
        <strong>${esc(t(i.kind === 'air' ? 'tr_air' : 'tr_sea'))}</strong>
        <a href="${esc(i.url)}" target="_blank" rel="noopener">${esc([i.ref, i.title].filter(Boolean).join(' – '))}</a>
        <span style="color:var(--muted)">${esc(meta)}</span></span></li>`;
    };
    return `<div class="d-sec"><h3>${icon('route', 14)} ${esc(t('tr_title'))}</h3><ul class="mini-list">${items.map(li).join('')}</ul>
      <div class="hint">${esc(t('tr_hint'))}</div></div>`;
  }
  function providersSection(iso) {
    const AP = window.AngorProviders;
    if (!AP || !window.VS_PROVIDERS) return '';
    const list = AP.forCountry(iso, countryProps[iso]), counts = AP.byCategory(list), lang = state.lang;
    const groups = Object.keys((AP.data().groups) || {}), cats = AP.data().categories || {};
    const order = Object.keys(counts).sort((a, b) => groups.indexOf((cats[a] || {}).group) - groups.indexOf((cats[b] || {}).group) || counts[b].n - counts[a].n);
    const chip = c => `<button class="pv-chip" type="button" data-pvcat="${esc(c)}" data-iso="${esc(iso)}" style="--pv:${AP.tierColor(counts[c].best)}"
      title="${esc(AP.tierLabel(counts[c].best, lang))}"><span class="pv-dot"></span>${esc(AP.catLabel(c, lang))}<b>${counts[c].n}</b></button>`;
    return `<div class="d-sec pv-sec"><h3>${icon('shield-check', 14)} ${esc(t('pv_title', list.length))}</h3>
      ${order.length ? `<div class="pv-chips">${order.map(chip).join('')}</div><div class="pv-list" id="pv-list" hidden></div>
      <div class="hint pv-legend">${['A', 'B', 'C', 'D', 'E'].map(x => `<span class="pv-dot" style="--pv:${AP.tierColor(x)}" title="${esc(AP.tierLabel(x, lang))}"></span>`).join('')} ${esc(t('pv_legend'))}</div>`
        : `<div class="hint">${esc(t('pv_none'))}</div>`}
      ${order.length ? `<button class="btn small pv-all" type="button" data-pb-iso="${esc(iso)}">${icon('handshake', 14)} ${esc(t('pb_all_country'))}</button>` : ''}
      <a class="pv-join" href="compte.html?type=provider">${esc(t('pv_join'))} →</a></div>`;
  }
  /* ------------------------------------------------------------------ onglet Prestataires (v0.22) : annuaire complet,
     recherche, pays, catégorie, portée (locaux / régionaux / mondiaux), vérifiés seulement */
  const normTxt = x => String(x || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  function renderProvidersTab() {
    const el = $('#pb'); if (!el) return;
    const AP = window.AngorProviders;
    if (!AP) return;
    if (!window.VS_PROVIDERS && !ensureProviders.failed) { el.innerHTML = `<p class="hint">…</p>`; ensureProviders(renderProvidersTab); return; }
    const st = state.pb, lang = state.lang, D0 = AP.data(), cats = D0.categories || {}, groups = D0.groups || {};
    if (el.dataset.lang !== lang) {   // commandes construites une fois (le champ de recherche garde le focus)
      el.dataset.lang = lang;
      const isos = Object.keys(countryProps).filter(iso => /^[A-Z]{2}$/.test(iso)).sort((a, b) => countryName(a).localeCompare(countryName(b), lang));
      el.innerHTML = `<div class="pb-ctrl">
        <label class="pb-search">${icon('search', 15)}<input type="search" id="pb-q" autocomplete="off" placeholder="${esc(t('pb_q'))}"></label>
        <div class="pb-row"><select id="pb-iso" class="pb-sel"><option value="">${esc(t('pb_country'))}</option>${isos.map(iso => `<option value="${iso}">${esc(countryName(iso))}</option>`).join('')}</select>
          <select id="pb-cat" class="pb-sel"><option value="">${esc(t('pb_cat'))}</option>${Object.keys(groups).map(g => `<optgroup label="${esc(groups[g][lang] || groups[g].fr)}">${Object.keys(cats).filter(c => cats[c].group === g)
            .map(c => `<option value="${c}">${esc(cats[c][lang] || cats[c].fr)}</option>`).join('')}</optgroup>`).join('')}</select></div>
        <div class="seg pb-scope" id="pb-scope" role="group"></div>
        <label class="switch"><input type="checkbox" id="pb-ver"><span>${esc(t('pb_verified'))}</span></label></div>
        <div class="pb-sum" id="pb-sum"></div><ul class="pb-list" id="pb-list"></ul>
        <div class="pb-foot"><p class="hint">${esc(t('pb_scope_hint'))} ${esc(t('pb_rank'))}</p>
          <div class="hint pv-legend">${['A', 'B', 'C', 'D', 'E'].map(x => `<span class="pv-dot" style="--pv:${AP.tierColor(x)}"></span>${x}`).join(' ')} · <a href="annuaire.html">${esc(t('m_legal'))}</a></div>
          <a class="pv-join" href="compte.html?type=provider">${esc(t('pv_join'))} →</a></div>`;
      $('#pb-q').addEventListener('input', ev => { st.q = ev.target.value; renderProvidersTab(); });
      $('#pb-iso').addEventListener('change', ev => { st.iso = ev.target.value; renderProvidersTab(); });
      $('#pb-cat').addEventListener('change', ev => { st.cat = ev.target.value; renderProvidersTab(); });
      $('#pb-ver').addEventListener('change', ev => { st.verified = ev.target.checked; renderProvidersTab(); });
      $('#pb-scope').addEventListener('click', ev => { const b = ev.target.closest('[data-scope]'); if (b) { st.scope = b.dataset.scope; renderProvidersTab(); } });
      $('#pb-sum').addEventListener('click', ev => { const o = ev.target.closest('[data-pb-open]'); if (o) { openCountry(o.dataset.pbOpen); closePanelMobile(); } });
      $('#pb-list').addEventListener('click', ev => { if (ev.target.closest('[data-pb-more]')) { st.shown += 60; renderProvidersTab(); return; } const c = ev.target.closest('[data-pb-country]'); if (c) { openCountry(c.dataset.pbCountry); closePanelMobile(); } });
    }
    $('#pb-q').value === st.q || ($('#pb-q').value = st.q);
    $('#pb-iso').value = st.iso; $('#pb-cat').value = st.cat; $('#pb-ver').checked = st.verified;
    const propsOf = iso => countryProps[iso];
    const base = st.iso ? AP.forCountry(st.iso, countryProps[st.iso]).map(p => Object.assign(p, { scope: AP.scopeOf(p, propsOf) })) : AP.catalogue(propsOf);
    const q = normTxt(st.q.trim());
    const hit = p => !q || normTxt([p.name, p.note, p.hq, ...p.categories.map(c => AP.catLabel(c, lang)), ...(p.countries || []).map(countryName), ...(p.regions || [])].join(' ')).includes(q);
    const filt = base.filter(p => (!st.cat || p.categories.includes(st.cat)) && (!st.verified || p.tier === 'A' || p.tier === 'B') && hit(p));
    const n = { all: filt.length, local: 0, regional: 0, global: 0 };
    filt.forEach(p => { n[p.scope] += 1; });
    $('#pb-scope').innerHTML = ['all', 'local', 'regional', 'global'].map(k => `<button type="button" data-scope="${k}" aria-pressed="${st.scope === k}"><span>${esc(t('pb_scope')[k])}</span><b>${n[k]}</b></button>`).join('');
    const list = st.scope === 'all' ? filt : filt.filter(p => p.scope === st.scope);
    $('#pb-sum').innerHTML = `${esc(t('pb_n', list.length))}${st.iso ? ` · ${flagImg(st.iso, 16)} ${esc(countryName(st.iso))} <button class="btn small" type="button" data-pb-open="${st.iso}">${esc(t('pb_open_country'))}</button>` : ''}`;
    const regions6 = 6;
    const cover = p => p.countries && p.countries.length
      ? `${p.countries.slice(0, 8).map(iso => `<button type="button" class="pb-flag" data-pb-country="${iso}" title="${esc(countryName(iso))}">${flagImg(iso, 18) || iso}</button>`).join('')}${p.countries.length > 8 ? `<span class="pb-more">+${p.countries.length - 8}</span>` : ''}`
      : p.regions && p.regions.length ? esc(p.regions.length >= regions6 ? t('pb_world') : p.regions.join(' · ')) : '';
    const key = [st.q, st.iso, st.cat, st.scope, st.verified].join('|');
    if (st.key !== key) { st.key = key; st.shown = 60; }
    $('#pb-list').innerHTML = list.length ? list.slice(0, st.shown).map(p => {
      const href = AP.link(p), self = p.source === 'self';
      return `<li class="pb-card">
        <div class="pb-h"><span class="pb-tier" style="--pv:${AP.tierColor(p.tier)}" title="${esc(AP.tierLabel(p.tier, lang))}">${esc(p.tier)}</span>
          <div class="pb-n"><div class="pb-name">${href ? `<a href="${esc(href)}" target="_blank" rel="noopener">${esc(p.name)}</a>` : esc(p.name)}</div>
            <div class="pb-m"><span class="pb-scope-b s-${p.scope}">${esc(t('pb_scope1')[p.scope])}</span>${p.city ? `<span>${icon('map-pin', 11)} ${esc(p.city)}</span>` : ''}${p.hq ? `<span>${esc(t('pb_hq'))} : ${esc(p.hq.length === 2 ? countryName(p.hq) || p.hq : p.hq)}</span>` : ''}${self ? `<span>${p.score}/100</span>` : `<span class="pb-unv">${esc(t('pv_unverified'))}</span>`}</div></div></div>
        <div class="pb-cats">${p.categories.slice(0, 5).map(c => `<span class="pb-cat${c === st.cat ? ' on' : ''}">${esc(AP.catLabel(c, lang))}</span>`).join('')}${p.categories.length > 5 ? `<span class="pb-cat more">+${p.categories.length - 5}</span>` : ''}</div>
        ${cover(p) ? `<div class="pb-cov">${icon('globe', 13)}<span>${cover(p)}</span></div>` : ''}
        ${p.note ? `<div class="pb-note">${esc(p.note)}</div>` : ''}
        <div class="pb-a">${href ? `<a class="btn small" href="${esc(href)}" target="_blank" rel="noopener">${esc(self ? t('pb_sheet') : t('pb_site'))} ${icon('external-link', 12)}</a>` : ''}${p.linkedin ? `<a class="btn small ghost" href="${esc(p.linkedin)}" target="_blank" rel="noopener">LinkedIn</a>` : ''}</div></li>`;
    }).join('') + (list.length > st.shown ? `<li><button class="more" type="button" data-pb-more>${t('show_more', Math.min(60, list.length - st.shown))}</button></li>` : '')
      : `<li class="empty">${esc(t('pb_empty'))}</li>`;
  }
  function showProviderList(iso, cat) {
    const box = $('#pv-list'); if (!box) return;
    if (box.dataset.cat === cat && !box.hidden) { box.hidden = true; return; }
    const AP = window.AngorProviders, lang = state.lang;
    const list = AP.forCountry(iso, countryProps[iso]).filter(p => p.categories.includes(cat));
    box.dataset.cat = cat; box.hidden = false;
    box.innerHTML = `<div class="pv-list-h">${esc(AP.catLabel(cat, lang))}</div><ul class="mini-list">${list.map(p => {
      const href = AP.link(p);
      return `<li><span class="dot" style="background:${AP.tierColor(p.tier)}" title="${esc(AP.tierLabel(p.tier, lang))}"></span>
        <span class="t">${href ? `<a href="${esc(href)}" target="_blank" rel="noopener">${esc(p.name)}</a>` : esc(p.name)}
        <br><span class="pv-sub">${esc(p.tier === 'E' ? t('pv_unverified') : AP.tierLabel(p.tier, lang))}${p.city ? '&nbsp;· ' + esc(p.city) : p.hq ? '&nbsp;· ' + esc(p.hq) : ''}</span></span>
        <span class="w">${p.source === 'self' ? `${p.score}/100` : ''}</span></li>`;
    }).join('')}</ul>`;
  }
  function upcomingSection(iso) {
    if (!window.VS_CALENDAR) return '';
    const today = new Date().toISOString().slice(0, 10), end = new Date(Date.now() + 90 * 864e5).toISOString().slice(0, 10);
    const items = agendaItems(today, end, new Set([iso])).filter(e => e.iso === iso || (e.type === 'religious' && MUSLIM.has(iso))).slice(0, 8);
    const later = agendaItems(end, new Date(Date.now() + 400 * 864e5).toISOString().slice(0, 10), new Set([iso])).filter(e => e.iso === iso && e.type === 'election').slice(0, 2);
    const all = items.concat(later);
    return `<div class="d-sec"><h3>${icon('calendar', 14)} ${t('upcoming')}</h3>${all.length ? `<ul class="mini-list">${all.map(e => `<li><span class="dot ag-${agTypeOf(e)}"></span><span class="t">${esc(agTitle(e))}</span><span class="w">${e.prec === 'year' ? esc(e.d.slice(0, 4)) : esc(fmtDay(e.d))}</span></li>`).join('')}</ul>` : `<div class="hint">${t('no_upcoming')}</div>`}</div>`;
  }

  /* ------------------------------------------------------------------ traduction automatique */
  // 1) titres traduits par le robot (IA, quand la clé Anthropic est branchée) ; 2) sinon, traduction dans le
  // navigateur (API Translator de Chrome / Edge : sur l'appareil, gratuite, rien n'est envoyé) ; 3) sinon, texte original.
  const TR = { mem: {}, jobs: [], busy: false, tr: {}, same: new Set(), gesture: false, count: 0, enabled: store.get('vs-autotr', true) };
  try { TR.mem = JSON.parse(localStorage.getItem('vs-tr') || '{}') || {}; } catch (e) { TR.mem = {}; }
  const trSupported = () => 'Translator' in self;
  const trHash = s => { let h = 5381; for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0; return (h >>> 0).toString(36); };
  const OFFICIAL_EN = new Set(['USGS', 'GDACS', 'NASA EONET', 'WHO', 'NWS', 'CISA', 'NOAA NHC', 'Smithsonian GVP', 'Copernicus EMS', 'PTWC', 'NTWC', 'ECDC', 'GDELT', 'UCDP', 'NGA ASAM', 'JTWC']);
  function srcLangOf(x) {
    const l = String(x.lang || x.l || '').slice(0, 2).toLowerCase();
    if (l) return l;
    return OFFICIAL_EN.has(x.source) || String(x.source || '').startsWith('UCDP') ? 'en' : '';
  }
  function trHtml(text, src, robot) {
    if (robot) return esc(robot);
    if (!text) return '';
    const tgt = state.lang;
    if (!TR.enabled || src === tgt) return esc(text);
    const k = tgt + '|' + text;
    if (TR.mem[k]) return `<span class="trd" title="${esc(t('tr_original'))} : ${esc(text)}">${esc(TR.mem[k])}</span>`;
    if (trSupported() && !TR.same.has(k) && TR.count < 800) trQueue(text, src, tgt, k);
    return `<span data-trk="${trHash(k)}">${esc(text)}</span>`;
  }
  const ttl = x => trHtml(x.title, srcLangOf(x), TR.enabled ? (state.lang === 'fr' ? x.title_fr : x.title_en) : null);
  function trQueue(text, src, tgt, k) {
    if (TR.jobs.some(j => j.k === k)) return;
    TR.jobs.push({ text, src, tgt, k });
    if (!TR.busy) setTimeout(trRun, 30);
  }
  async function trDetect(text) {
    if (!('LanguageDetector' in self)) return '';
    try { TR.det = TR.det || await self.LanguageDetector.create(); const r = await TR.det.detect(text); return r && r[0] && r[0].confidence > 0.5 ? r[0].detectedLanguage.slice(0, 2) : ''; } catch (e) { return ''; }
  }
  async function trGet(src, tgt) {
    const key = src + '>' + tgt;
    if (key in TR.tr) return TR.tr[key];
    let av = 'unavailable';
    try { av = await self.Translator.availability({ sourceLanguage: src, targetLanguage: tgt }); } catch (e) { /* paire inconnue */ }
    if (av === 'unavailable') return (TR.tr[key] = null);
    if (av !== 'available' && !(navigator.userActivation && navigator.userActivation.isActive)) { TR.gesture = true; return undefined; }  // téléchargement du modèle : il faut un clic
    TR.tr[key] = self.Translator.create({ sourceLanguage: src, targetLanguage: tgt }).catch(() => null);
    return TR.tr[key];
  }
  async function trRun() {
    if (TR.busy) return; TR.busy = true;
    const waiting = [];
    while (TR.jobs.length) {
      const j = TR.jobs.shift();
      const src = j.src || await trDetect(j.text);
      if (!src) { TR.same.add(j.k); continue; }  // langue inconnue : on laisse le texte original
      if (src === j.tgt) { TR.same.add(j.k); continue; }
      const tr = await trGet(src, j.tgt);
      if (tr === undefined) { waiting.push(j); continue; }
      if (!tr) { TR.same.add(j.k); continue; }
      try {
        const out = await tr.translate(j.text); TR.count++;
        if (out && out !== j.text) {
          TR.mem[j.k] = out;
          document.querySelectorAll(`[data-trk="${trHash(j.k)}"]`).forEach(el => { el.textContent = out; el.className = 'trd'; el.title = `${t('tr_original')} : ${j.text}`; el.removeAttribute('data-trk'); });
        } else TR.same.add(j.k);
      } catch (e) { TR.same.add(j.k); }
    }
    TR.jobs.push(...waiting); TR.busy = false;
    clearTimeout(TR.saveT); TR.saveT = setTimeout(() => {
      const ks = Object.keys(TR.mem); if (ks.length > 3000) ks.slice(0, ks.length - 3000).forEach(k => delete TR.mem[k]);
      try { localStorage.setItem('vs-tr', JSON.stringify(TR.mem)); } catch (e) { /* stockage plein */ }
    }, 1500);
  }
  // premier clic : autorise le téléchargement des modèles de traduction (exigé par le navigateur)
  document.addEventListener('pointerdown', () => { if (TR.gesture && TR.jobs.length) { TR.gesture = false; trRun(); } }, true);
  function bindAutoTr() {
    const b = $('#btn-autotr'); if (!b) return;
    const paint = () => { b.innerHTML = icon('languages', 17); b.classList.toggle('on', TR.enabled); b.title = t('tr_title'); b.setAttribute('aria-pressed', String(TR.enabled)); };
    paint();
    b.addEventListener('click', () => { TR.enabled = !TR.enabled; store.set('vs-autotr', TR.enabled); paint(); toast(t(TR.enabled ? 'tr_on' : 'tr_off')); renderAll(); reopenDrawer(); });
  }
  const googleTr = text => `https://translate.google.com/?sl=auto&tl=${state.lang}&text=${encodeURIComponent(text)}&op=translate`;

  /* ------------------------------------------------------------------ actualiser */
  const readGenerated = txt => ((txt || '').slice(0, 400).match(/"generated"\s*:\s*"([^"]+)"/) || [])[1] || '';
  async function latestGenerated() {
    if (window.AngorVault && window.AngorVault.active) return window.AngorVault.text('data/data.js').then(readGenerated, () => '');
    try { const r = await fetch('data/data.js?t=' + Date.now(), { cache: 'no-store' }); return r.ok ? readGenerated(await r.text()) : ''; } catch (e) { return ''; }
  }
  function nextAutoRun() {
    const d = new Date(); d.setSeconds(0, 0);
    d.setMinutes(d.getMinutes() < 30 ? 30 : 60); d.setMinutes(d.getMinutes() + 8);  // robot toutes les 30 min, ~8 min de collecte et de mise en ligne
    return d.toLocaleTimeString(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { hour: '2-digit', minute: '2-digit' });
  }
  function reloadView() {
    if (!(window.AngorVault && window.AngorVault.active)) ['data/data.js', 'data/calendar.js', 'data/reports.js', 'data/early_warning.js'].forEach(u => fetch(u, { cache: 'reload' }).catch(() => {}));
    setTimeout(() => location.replace(viewUrl()), 500);
  }
  function pollNewData(since) {
    clearInterval(pollNewData.t); const t0 = Date.now();
    $('#btn-refresh').classList.add('spin'); $('#btn-refresh').title = t('rf_wait');
    pollNewData.t = setInterval(async () => {
      const g = await latestGenerated();
      if (g && g > since) { clearInterval(pollNewData.t); $('#btn-refresh').classList.remove('spin'); toast(t('rf_ready'), 0, { label: t('rf_show'), fn: reloadView }); }
      else if (Date.now() - t0 > 20 * 60000) { clearInterval(pollNewData.t); $('#btn-refresh').classList.remove('spin'); $('#btn-refresh').title = t('rf_title'); }
    }, 40000);
  }
  async function forceRefresh() {
    const btn = $('#btn-refresh'); if (btn.classList.contains('spin') && pollNewData.t) { toast(t('rf_running')); return; }
    btn.classList.add('spin'); toast(t('rf_checking'), 0);
    const cur = (D && D.generated) || '';
    const g = await latestGenerated();
    if (g && g > cur) { toast(t('rf_new')); reloadView(); return; }
    const A = window.AngorAccount;
    if (A && A.enabled && ACC.profile && ACC.profile.status === 'approved') {
      try {
        const r = await A.fn('trigger-collect', {});
        if (r && (r.status === 'started' || r.status === 'running')) { toast(t(r.status === 'started' ? 'rf_started' : 'rf_running'), 9000); pollNewData(cur); return; }
        toast(t('rf_recent'), 6000);
      } catch (e) { toast(t('rf_err'), 5000); }
    } else toast(t('rf_uptodate', fmtDate(cur), nextAutoRun()), 8000);
    btn.classList.remove('spin');
  }

  /* ------------------------------------------------------------------ rapports */
  function ensureReports(done) {
    if (window.VS_REPORTS || ensureReports.failed) return done();
    loadScript('data/reports.js').then(() => { if (!window.VS_REPORTS) ensureReports.failed = true; done(); });
  }
  const REP_TYPE_COLORS = { think_tank: '#2F5D62', io: '#6F9F98', ngo: '#A8322A', gov: '#7A4E6E', consultancy: '#B8862F', media: '#5E5A52' };   // v0.151 : charte
  const repOrg = r => ((window.VS_REPORTS || {}).orgs || {})[r.o] || { n: r.o, type: 'think_tank' };
  function reportRow(r) {
    const o = repOrg(r), geo = (r.c || []).slice(0, 4).map(iso => `<button class="rep-geo" data-rep-geo="${iso}" title="${esc(countryName(iso) || iso)}">${flagImg(iso)}${esc(countryName(iso) || iso)}</button>`).join('');
    return `<li class="rep-item"><a href="${esc(r.u)}" target="_blank" rel="noopener">
      <div class="m"><span class="rep-org" style="--c:${REP_TYPE_COLORS[o.type] || '#4A5A6B'}">${esc(o.n)}</span><span>${esc(fmtDay(r.d.slice(0, 10)))}</span>${r.l && r.l !== state.lang ? `<span class="muted">${esc(r.l.toUpperCase())}</span>` : ''}</div>
      <div class="t">${trHtml(r.t, r.l)}</div>${r.s ? `<div class="s">${trHtml(r.s, r.l)}</div>` : ''}</a>
      ${geo || (r.th || []).length ? `<div class="rep-tags">${geo}${(r.th || []).slice(0, 2).map(th => `<span class="rep-th">${esc((t('rep_themes') || {})[th] || th)}</span>`).join('')}</div>` : ''}</li>`;
  }
  function renderReports() {
    const el = $('#rep-list'), R = window.VS_REPORTS;
    if (!R) { el.innerHTML = `<li class="empty">${esc(ensureReports.failed ? t('rep_missing') : t('rep_loading'))}</li>`; if (!ensureReports.failed) ensureReports(renderReports); return; }
    const S = state.rep, items = R.items || [];
    // listes de choix : pays et régions présents, avec leur nombre de publications
    const cc = {}, rc = {};
    items.forEach(r => { (r.c || []).forEach(c => { cc[c] = (cc[c] || 0) + 1; }); (r.r || []).forEach(x => { rc[x] = (rc[x] || 0) + 1; }); });
    const regs = t('rep_regions') || {};
    $('#rep-geo').innerHTML = `<option value="">${esc(t('rep_all_geo'))}</option>` +
      (Object.keys(rc).length ? `<optgroup label="${esc(t('rep_regions_h'))}">${Object.entries(rc).sort((a, b) => b[1] - a[1]).map(([k, n]) => `<option value="r:${k}">${esc(regs[k] || k)} (${n})</option>`).join('')}</optgroup>` : '') +
      `<optgroup label="${esc(t('rep_countries_h'))}">${Object.entries(cc).sort((a, b) => (countryName(a[0]) || a[0]).localeCompare(countryName(b[0]) || b[0])).map(([k, n]) => `<option value="${k}">${esc(countryName(k) || k)} (${n})</option>`).join('')}</optgroup>`;
    $('#rep-type').innerHTML = `<option value="">${esc(t('rep_all_type'))}</option>` + Object.entries(t('rep_types') || {}).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join('');
    $('#rep-theme').innerHTML = `<option value="">${esc(t('rep_all_theme'))}</option>` + Object.entries(t('rep_themes') || {}).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join('');
    $$('#rep-period option').forEach(o => { o.textContent = t('rep_days', o.value); });
    $('#rep-geo').value = S.geo; $('#rep-type').value = S.type; $('#rep-theme').value = S.theme; $('#rep-period').value = S.period; $('#rep-q').value = S.q;
    const since = new Date(Date.now() - (+S.period || 365) * 864e5).toISOString();
    const q = norm(S.q || '').trim();
    const list = items.filter(r => r.d >= since
      && (!S.geo || (S.geo.startsWith('r:') ? (r.r || []).includes(S.geo.slice(2)) : (r.c || []).includes(S.geo)))
      && (!S.type || repOrg(r).type === S.type) && (!S.theme || (r.th || []).includes(S.theme))
      && (!q || norm(`${r.t} ${r.s} ${repOrg(r).n} ${(r.c || []).map(countryName).join(' ')}`).includes(q)));
    $('#rep-count').textContent = t('rep_count', list.length, new Set(list.map(r => repOrg(r).n)).size);
    el.innerHTML = list.length ? list.slice(0, S.shown).map(reportRow).join('') + (list.length > S.shown ? `<li><button class="btn small" data-rep-more>${esc(t('rep_more'))}</button></li>` : '')
      : `<li class="empty">${esc(t('rep_none'))}</li>`;
  }
  /* Villes du pays (fiche détaillée chargée à la demande) : niveau analyste ou activité des incidents sur 90 j */
  function ensureDetail(iso, done) {
    if ((window.VS_CDETAIL || {})[iso] || (ensureDetail.failed || new Set()).has(iso)) return done();
    loadScript(`data/country/${iso}.js?v=${encodeURIComponent(String((D && D.generated) || '').slice(0, 13))}`).then(done, () => { (ensureDetail.failed = ensureDetail.failed || new Set()).add(iso); });
  }
  function citiesSection(iso) {
    const dt = (window.VS_CDETAIL || {})[iso];
    if (!dt || !(dt.cities || []).length) return '';
    const act = [t('ci_none'), t('ci_low'), t('ci_mod'), t('ci_high'), t('ci_vhigh')];
    return `<div class="d-sec"><h3>${icon('building', 14)} ${t('ci_title')}</h3><ul class="mini-list">${dt.cities.map(c => {
      const lvl = c.note ? c.note.level : null;
      return `<li><span class="dot" style="background:${lvl ? riskColor(lvl) : ['var(--risk0)', 'var(--risk2)', 'var(--risk3)', 'var(--risk4)', 'var(--risk5)'][c.stats.level]}"></span>
        <a class="t" href="report.html#${iso}/ville-${esc(c.name.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim().replace(/ /g, '-'))}" target="_blank" rel="noopener">${esc(state.lang === 'fr' ? (c.name_fr || c.name) : c.name)}${c.capital ? ` <span style="color:var(--muted)">· ${t('ci_capital')}</span>` : ''}</a>
        <span class="w">${lvl ? `${t('ci_level')} ${lvl}` : esc(act[c.stats.level])} · ${c.stats.n90}</span></li>`; }).join('')}</ul><div class="hint">${t('ci_hint')}</div></div>`;
  }
  function reportsSection(iso) {
    const R = window.VS_REPORTS; if (!R) return '';
    const list = (R.items || []).filter(r => (r.c || []).includes(iso)).slice(0, 4);
    if (!list.length) return '';
    return `<div class="d-sec"><h3>${icon('book-open-text', 14)} ${t('rep_country')}</h3><ol class="rep-list compact">${list.map(reportRow).join('')}</ol>
      <button class="btn small" data-rep-country="${iso}">${esc(t('rep_all_country'))}</button></div>`;
  }

  /* ------------------------------------------------------------------ trajets surveillés */
  function cityPoint(name) {
    const k = norm(name).trim(); if (!k) return null;
    const c = CITY_INDEX.find(x => x.key === k) || CITY_INDEX.find(x => x.key.startsWith(k));
    return c ? [c.lat, c.lon, c.name, c.iso] : null;
  }
  function saveCorridor(c) {
    state.localCorridors.push(c); store.set('vs-corridors', state.localCorridors);
    computeProximity(); renderAll(); toast(t('cor_saved'));
    map.flyToBounds(L.latLngBounds(c.points), { padding: [60, 60], duration: 0.8 });
  }
  function startDrawing() {
    state.drawing = []; $('#app').classList.add('picking'); closePanelMobile();
    $('#draw-bar').hidden = false; renderDrawBar();
  }
  function renderDrawBar() {
    $('#draw-bar').innerHTML = `<span>${esc(t('cor_draw_hint'))}</span><strong>${esc(t('cor_points', state.drawing.length))}</strong>
      <button class="btn small primary" id="draw-finish"${state.drawing.length < 2 ? ' disabled' : ''}>${esc(t('cor_finish'))}</button><button class="btn small" id="draw-cancel">${esc(t('cancel'))}</button>`;
  }
  function stopDrawing(keep) {
    const pts = state.drawing; state.drawing = null; $('#draw-bar').hidden = true; $('#app').classList.remove('picking'); renderSiteLayer();
    if (keep && pts && pts.length >= 2) {
      saveCorridor({ name: $('#cor-name').value.trim() || `${t('on_route')} ${state.localCorridors.length + 1}`, points: pts.map(p => [+p[0].toFixed(4), +p[1].toFixed(4)]),
        buffer_km: +$('#cor-buffer').value || 25, min_severity: 1 });
      $('#corridor-form').hidden = true;
    }
  }
  function bindCorridors() {
    $('#btn-add-corridor').addEventListener('click', () => { $('#corridor-form').hidden = !$('#corridor-form').hidden; ensureBuddyData(); $('#cor-draw').innerHTML = icon('map', 14) + esc(t('cor_draw')); });
    $('#corridor-form').addEventListener('submit', async ev => {
      ev.preventDefault(); await ensureBuddyData();
      const names = [$('#cor-from').value, ...$('#cor-via').value.split(','), $('#cor-to').value].map(x => x.trim()).filter(Boolean);
      const pts = [];
      for (const n of names) { const p = cityPoint(n); if (!p) { toast(t('cor_city_err', n), 5000); return; } pts.push([p[0], p[1]]); }
      if (pts.length < 2) return;
      saveCorridor({ name: $('#cor-name').value.trim() || names[0] + ' – ' + names[names.length - 1], points: pts, buffer_km: +$('#cor-buffer').value || 25, min_severity: 1 });
      $('#corridor-form').hidden = true; $('#corridor-form').reset();
    });
    $('#cor-cancel').addEventListener('click', () => { $('#corridor-form').hidden = true; });
    $('#cor-draw').addEventListener('click', startDrawing);
    $('#draw-bar').addEventListener('click', ev => { if (ev.target.closest('#draw-finish')) stopDrawing(true); if (ev.target.closest('#draw-cancel')) stopDrawing(false); });
    map.on('click', ev => { if (!state.drawing) return; state.drawing.push([ev.latlng.lat, L.Util.wrapNum(ev.latlng.lng, [-180, 180], true)]); renderSiteLayer(); renderDrawBar(); });
    $('#corridor-list').addEventListener('click', ev => {
      const del = ev.target.closest('[data-cdel]');
      if (del) { state.localCorridors.splice(+del.dataset.cdel.slice(1), 1); store.set('vs-corridors', state.localCorridors); computeProximity(); renderAll(); return; }
      const row = ev.target.closest('[data-cor]'); const c = row && allCorridors().find(x => x.key === row.dataset.cor);
      if (c) { map.flyToBounds(L.latLngBounds(c.points), { padding: [60, 60], duration: 0.8 }); closePanelMobile(); }
    });
  }

  /* Quatre espaces (barre de gauche), chacun avec ses sous-onglets */
  /* ------------------------------------------------------------------ Mon briefing (v0.74)
     « Ce qui a changé depuis votre dernière visite » : nouveaux événements près des sites, trajets et points d'intérêt,
     niveaux de risque et avis officiels qui bougent dans les pays suivis, événements graves dans ces pays. La dernière
     visite (date + niveaux et avis de chaque pays) est gardée sur l'appareil (localStorage « vs-brief ») quand on quitte
     la page ; pendant la visite, la référence ne bouge pas (sessionStorage), même après un rechargement. */
  const BRIEF_KEY = 'vs-brief';
  function briefSnapshot() {
    const levels = {}, adv = {};
    Object.entries(RISK).forEach(([iso, r]) => {
      levels[iso] = r.level;
      const a = {}; Object.entries(r.advisories || {}).forEach(([src, x]) => { a[src] = x.base != null ? x.base : x.level; });
      if (Object.keys(a).length) adv[iso] = a;
    });
    return { at: Date.now(), levels, adv };
  }
  const BRIEF = (() => {
    let ref = null;
    try { ref = JSON.parse(sessionStorage.getItem(BRIEF_KEY) || 'null'); } catch (e) { ref = null; }
    if (!ref) { ref = store.get(BRIEF_KEY, null); try { if (ref) sessionStorage.setItem(BRIEF_KEY, JSON.stringify(ref)); } catch (e) { /* navigation privée */ } }
    return { ref: ref && ref.at ? ref : null, mode: 'visit' };
  })();
  /* Profils d'affichage (v0.87, plan P0 n° 15, idée reprise des « variantes » de World Monitor) : un même outil, trois
     métiers. Chaque profil choisit les espaces de la barre (les autres passent derrière « Plus »), l'onglet d'ouverture,
     l'ordre des rubriques du briefing et, au moment du choix seulement, la couche des pays. Rien n'est caché pour de bon. */
  const PROFILES_UI = {
    complet: { spaces: ['veille', 'pays', 'sites', 'anticipation', 'prestataires'], start: null, brief: ['hot', 'sites', 'countries', 'serious'] },
    plateau: { spaces: ['veille', 'anticipation', 'pays'], start: 'brief', brief: ['hot', 'countries', 'serious', 'sites'], layer: 'risk' },
    sites: { spaces: ['sites', 'veille', 'pays'], start: 'sites', brief: ['sites', 'serious', 'hot', 'countries'], layer: 'risk' },
    voyageurs: { spaces: ['pays', 'veille', 'prestataires'], start: 'countries', brief: ['countries', 'serious', 'hot', 'sites'], layer: 'meae' },
  };
  state.profile = (v => PROFILES_UI[v] ? v : 'complet')(new URLSearchParams(location.search).get('profil') || store.get('vs-profile', 'complet'));
  const PROF = () => PROFILES_UI[state.profile] || PROFILES_UI.complet;
  if (!new URLSearchParams(location.search).get('tab') && PROF().start) state.tab = PROF().start;
  // visiteur qui revient : la carte s'ouvre sur son briefing (sauf lien vers un onglet précis)
  if (BRIEF.ref && !new URLSearchParams(location.search).get('tab') && state.tab === 'alerts') state.tab = 'brief';
  function saveBriefVisit() { if (D && Object.keys(RISK).length) store.set(BRIEF_KEY, briefSnapshot()); }
  window.addEventListener('pagehide', saveBriefVisit);
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') saveBriefVisit(); });
  function briefSince() {
    if (BRIEF.mode === '7d') return Date.now() - 7 * 864e5;
    if (BRIEF.mode === '24h' || !BRIEF.ref) return Date.now() - 864e5;
    return BRIEF.ref.at;
  }
  const isNewSince = (e, since) => Date.parse(e.first_seen || e.date) > since;
  function briefCountries() {
    const set = new Set(state.watch);
    allSites().forEach(s => { const iso = s.country || (s.lat != null ? countryAtPoint(s.lat, s.lon) : null); if (iso) set.add(iso); });
    return set;
  }
  function briefData() {
    const since = briefSince(), visit = BRIEF.mode === 'visit' && BRIEF.ref, follow = briefCountries();
    const ok = e => !e._false && !hiddenByReliable(e) && isNewSince(e, since);
    const near = EVENTS.filter(e => ok(e) && e._near && e._near.length)
      .sort((a, b) => b.severity - a.severity || a._near[0].d - b._near[0].d).slice(0, 25);
    const nearIds = new Set(near.map(e => e.id));
    const serious = EVENTS.filter(e => ok(e) && !nearIds.has(e.id) && e.severity >= 3 && follow.has(e.country))
      .sort((a, b) => b.severity - a.severity || Date.parse(b.date) - Date.parse(a.date)).slice(0, 20);
    const changes = [];
    if (visit) {
      const scope = follow.size ? [...follow] : Object.keys(RISK);
      scope.forEach(iso => {
        const r = RISK[iso]; if (!r) return;
        const was = BRIEF.ref.levels[iso], items = [];
        // sans pays suivi : seuls les mouvements qui touchent « Modéré » ou plus
        if (was != null && was !== r.level && (follow.size || Math.max(was, r.level) >= 3)) items.push({ kind: r.level > was ? 'up' : 'down', text: t('br_level', riskLabel(was), riskLabel(r.level)) });
        if (follow.size) {
          const before = BRIEF.ref.adv[iso] || {}, now = {};
          Object.entries(r.advisories || {}).forEach(([src, x]) => { now[src] = x.base != null ? x.base : x.level; });
          Object.entries(now).forEach(([src, l]) => {
            const b = before[src], name = src.split(' ')[0];
            if (b == null && Object.keys(before).length) items.push({ kind: 'up', text: t('br_adv_new', name, l) });
            else if (b != null && l !== b) items.push({ kind: l > b ? 'up' : 'down', text: t('br_adv_move', name, b, l) });
          });
          Object.keys(before).forEach(src => { if (now[src] == null) items.push({ kind: 'down', text: t('br_adv_gone', src.split(' ')[0]) }); });
        }
        if (items.length) changes.push({ iso, level: r.level, items });
      });
      changes.sort((a, b) => b.level - a.level);
    }
    return { since, visit, follow, near, serious, changes };
  }
  function briefCount() {
    if (!BRIEF.ref) return 0;
    const b = briefData();
    return b.near.length + b.changes.length + b.serious.length + HOT.filter(h => b.follow.has(h.iso)).length;
  }
  function briefItem(e) {
    const place = e.place || countryName(e.country) || t('at_sea'), n = e._near && e._near[0];
    return `<li class="alert${e._false ? ' is-false' : ''}" data-id="${esc(e.id)}"><span class="stripe" style="background:${sevColor(e.severity)}"></span>
      <span class="ico" style="background:${sevColor(e.severity)}">${icon(cat(e.category).icon)}</span>
      <div><div class="t">${ttl(e)}</div>${n ? `<div class="why near">${icon('map-pin', 13)}<span>${esc(t('br_near', Math.round(n.d), n.site.name || ''))}</span></div>` : ''}
        <div class="m"><span>${esc(catLabel(e.category))}</span><span>${esc(place)}</span><span>${esc(when(e))}</span><span class="rel">${e.verified && e.verified.status !== 'false' ? verBadge(e) : admBadge(e)}</span></div></div></li>`;
  }
  function renderBrief() {
    const el = $('#brief'); if (!el) return;
    const b = briefData(), hasSites = allSites().length + allCorridors().length > 0;
    const when = BRIEF.ref ? new Date(BRIEF.ref.at).toLocaleString(state.lang === 'en' ? 'en-GB' : 'fr-FR', { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : '';
    const head = BRIEF.mode === 'visit' && BRIEF.ref ? t('br_since_visit', when) : BRIEF.mode === '7d' ? t('br_since_7d') : t('br_since_24h');
    const total = b.near.length + b.changes.length + b.serious.length;
    HOT.forEach(h => { h.follow = b.follow.has(h.iso) ? 1 : 0; });   // pays suivis et pays des sites d'abord
    const hotFollow = HOT.filter(h => h.follow).length;
    const sec = (title, body) => `<div class="brief-sec"><h3>${esc(title)}</h3>${body}</div>`;
    const parts = {   // v0.87 : rubriques dans l'ordre du profil d'affichage
      hot: HOT.length ? sec(t('hot_title'), `<ul class="brief-changes">${HOT.slice().sort((a, b) => b.follow - a.follow || b.score - a.score).slice(0, 6)
        .map(h => `<li data-iso="${esc(h.iso)}"><span class="lvl hot">${icon('flame', 14)}</span><div><div class="n">${flagImg(h.iso)}${esc(countryName(h.iso) || h.iso)}</div><div class="s">${esc(h.families.map(f => (t('hot_fam') || {})[f.kind] || f.kind).join(' · '))}</div></div></li>`).join('')}</ul>`) : '',
      sites: sec(t('br_sites'), !hasSites ? `<p class="empty">${esc(t('br_no_sites'))}</p>` : b.near.length ? `<ol class="alert-list">${b.near.map(briefItem).join('')}</ol>` : `<p class="empty">${esc(t('br_sites_none'))}</p>`),
      countries: sec(t('br_countries'), !b.visit ? `<p class="empty">${esc(t('br_visit_only'))}</p>` : b.changes.length ? `<ul class="brief-changes">${b.changes.map(c => `<li data-iso="${esc(c.iso)}"><span class="lvl" style="background:${riskColor(c.level)}">${c.level}</span><div><div class="n">${flagImg(c.iso)}${esc(countryName(c.iso) || c.iso)}</div>${c.items.map(x => `<div class="s ${x.kind}">${x.kind === 'up' ? '▲' : '▼'} ${esc(x.text)}</div>`).join('')}</div></li>`).join('')}</ul>` : `<p class="empty">${esc(t('br_countries_none'))}</p>`),
      serious: sec(t('br_serious'), !b.follow.size ? `<p class="empty">${esc(t('br_watch_hint'))}</p>` : b.serious.length ? `<ol class="alert-list">${b.serious.map(briefItem).join('')}</ol>` : `<p class="empty">${esc(t('br_serious_none'))}</p>`) };
    el.innerHTML = `<div class="brief-head"><div><div class="brief-title">${esc(head)}</div><div class="hint">${esc(total ? t('br_total', b.near.length, b.changes.length, b.serious.length) : hotFollow ? t('br_hot_only', hotFollow) : t('br_nothing'))}</div></div>
        <div class="seg small" id="brief-mode">${[['visit', 'br_mode_visit'], ['24h', 'br_mode_24'], ['7d', 'br_mode_7']].map(([k, l]) => `<button data-mode="${k}" aria-pressed="${BRIEF.mode === k}"${k === 'visit' && !BRIEF.ref ? ' disabled' : ''}>${esc(t(l))}</button>`).join('')}</div></div>
      ${!BRIEF.ref ? `<p class="hint">${esc(t('br_first'))}</p>` : ''}
      ${PROF().brief.map(k => parts[k]).join('')}
      <div class="brief-foot"><button class="btn small" id="brief-read">${icon('check', 13)}${esc(t('br_mark'))}</button><span class="hint">${esc(t('br_device'))}</span></div>`;
  }
  function bindBrief() {
    const el = $('#brief'); if (!el) return;
    el.addEventListener('click', ev => {
      const m = ev.target.closest('[data-mode]'); if (m && !m.disabled) { BRIEF.mode = m.dataset.mode; renderBrief(); return; }
      if (ev.target.closest('#brief-read')) {
        BRIEF.ref = briefSnapshot(); BRIEF.mode = 'visit';
        try { sessionStorage.setItem(BRIEF_KEY, JSON.stringify(BRIEF.ref)); } catch (e) { /* navigation privée */ }
        store.set(BRIEF_KEY, BRIEF.ref); renderBrief(); renderTabs(); return;
      }
      const li = ev.target.closest('.alert'); if (li) { openEvent(li.dataset.id); closePanelMobile(); return; }
      const c = ev.target.closest('[data-iso]'); if (c) { openCountry(c.dataset.iso); closePanelMobile(); }
    });
  }

  const SPACES = { veille: ['brief', 'alerts', 'ongoing', 'news'], pays: ['countries', 'agenda', 'reports'], sites: ['sites'], anticipation: ['trends', 'analytics'], prestataires: ['providers'] };
  const SPACE_ICON = { veille: 'siren', pays: 'globe', sites: 'building-2', anticipation: 'radar', prestataires: 'handshake' };
  const TAB_ICON = { brief: 'sun', alerts: 'siren', ongoing: 'radio-tower', countries: 'globe', news: 'newspaper', sites: 'building-2', buddy: 'message-circle', agenda: 'calendar', reports: 'book-open-text', trends: 'trending-up', ew: 'radar', analytics: 'chart-column', air: 'plane', sea: 'ship', providers: 'handshake' };
  const spaceOf = tab => Object.keys(SPACES).find(k => SPACES[k].includes(tab)) || 'veille';
  const lastTab = store.get('vs-lasttab', {});
  /* v0.154 : « Effacer les notifications » de l'espace Veille. On garde les clés des éléments déjà comptés (navigateur
     seulement) ; la pastille ne compte plus que ce qui est apparu depuis. */
  let notifSeen = new Set(store.get('vs-notif-seen', []));
  function veilleKeys(tab) {
    if (tab === 'brief') {
      if (!BRIEF.ref) return [];
      const b = briefData();
      return [...b.near.map(e => 'n:' + e.id), ...b.changes.map(c => 'c:' + c.iso + ':' + c.items.map(x => x.text).join('|')),
        ...b.serious.map(e => 's:' + e.id), ...HOT.filter(h => b.follow.has(h.iso)).map(h => 'h:' + h.iso + ':' + (h.value != null ? h.value : ''))];
    }
    if (tab === 'ongoing') return EVENTS.filter(e => isOngoing(e) && !hiddenByReliable(e)).map(e => 'o:' + e.id);
    // v0.164 : la pastille « Mes analyses » (événements près des sites) se remet aussi à zéro
    if (tab === 'sites') return EVENTS.filter(e => inWindow(e) && e._near.length && e.severity >= 2 && !hiddenByReliable(e)).map(e => 'p:' + e.id);
    return [];
  }
  function clearNotifs() {
    const keys = [...veilleKeys('brief'), ...veilleKeys('ongoing'), ...veilleKeys('sites')];
    notifSeen = new Set(keys.slice(-3000)); store.set('vs-notif-seen', [...notifSeen]);
    renderTabs(); toast(t('notif_cleared'));
  }
  function tabBadge(tab) {
    if (tab === 'brief' || tab === 'ongoing' || tab === 'sites') return veilleKeys(tab).filter(k => !notifSeen.has(k)).length;
    return 0;
  }
  function setCollapsed(on) {
    const app = $('#app'); if (app.classList.contains('panel-collapsed') === on) return;
    app.classList.toggle('panel-collapsed', on);
    $$('.tabs button[data-space]').forEach(b => b.setAttribute('aria-expanded', String(!on)));
    setTimeout(() => map.invalidateSize(), 220);
  }
  function gotoSpace(sp) { state.tab = lastTab[sp] && SPACES[sp].includes(lastTab[sp]) ? lastTab[sp] : SPACES[sp][0]; renderTabs(); }
  function renderMorePop() {
    const pop = $('#more-pop'); if (!pop) return;
    const extra = Object.keys(SPACES).filter(k => !PROF().spaces.includes(k));
    pop.innerHTML = (extra.length ? `<div class="mp-h">${esc(t('mp_spaces'))}</div>${extra.map(k => `<button class="mp-sp" data-more-space="${k}">${icon(SPACE_ICON[k], 16)}<span>${esc(t('sp_' + k))}</span></button>`).join('')}` : '')
      + `<div class="mp-h">${esc(t('mp_profile'))}</div>${Object.keys(PROFILES_UI).map(k => `<button class="mp-prof" data-profile="${k}" aria-pressed="${k === state.profile}"><strong>${esc(t('prof')[k])}</strong><span>${esc(t('prof_d')[k])}</span></button>`).join('')}`;
  }
  function toggleMorePop(on) {
    const pop = $('#more-pop'), btn = $('#rail-more'); if (!pop || !btn) return;
    on = on == null ? pop.hidden : on;
    if (on) { renderMorePop(); pop.hidden = false; const r = btn.getBoundingClientRect();
      pop.style.left = (r.right + 8) + 'px'; pop.style.top = Math.max(8, Math.min(r.top, innerHeight - pop.offsetHeight - 8)) + 'px'; }
    else pop.hidden = true;
    btn.setAttribute('aria-expanded', String(on));
  }
  function setProfile(k) {
    if (!PROFILES_UI[k]) return;
    state.profile = k; store.set('vs-profile', k);
    const P = PROF();
    if (P.layer && P.layer !== state.countryLayer) { state.countryLayer = P.layer; const sel = $('#country-layer'); if (sel) sel.value = P.layer; persist(); refreshRiskStyle(); renderLegend(); }
    if (P.start) state.tab = P.start;
    renderTabs(); renderBrief(); toast(t('prof_set', t('prof')[k]));
  }
  function renderTabs() {
    if (!Object.values(SPACES).flat().includes(state.tab)) state.tab = 'alerts';
    if (renderTabs.ready) setCollapsed(false); renderTabs.ready = true;   // ouverture d'un onglet par le code : panneau visible
    const sp = spaceOf(state.tab);
    lastTab[sp] = state.tab; store.set('vs-lasttab', lastTab);
    const vis = PROF().spaces;
    $$('.tabs button[data-space]').forEach(b => {
      const k = b.dataset.space, n = SPACES[k].reduce((a, x) => a + tabBadge(x), 0), i = vis.indexOf(k);
      b.hidden = i < 0 && k !== sp; b.style.order = i < 0 ? 50 : i;   // v0.87 : espace hors profil, visible tant qu'il est ouvert
      b.setAttribute('aria-selected', String(k === sp));
      b.innerHTML = icon(SPACE_ICON[k], 20) + `<span>${esc(t('sp_' + k))}</span>` + (n ? `<span class="badge">${n}</span>` : '');
    });
    const rm = $('#rail-more');
    if (rm) { rm.style.order = 60; rm.innerHTML = icon('list', 20) + `<span>${esc(t('m_more'))}</span>`; }
    $('#subtabs').innerHTML = SPACES[sp].map(k => { const n = tabBadge(k);
      return `<button role="tab" data-tab="${k}" aria-selected="${k === state.tab}">${icon(TAB_ICON[k], 15)}${esc(k === 'analytics' ? t('analytics') : t('tab_' + k))}${n ? `<span class="badge">${n}</span>` : ''}</button>`; }).join('');
    // v0.165 : « Effacer les notifications » flotte en bas à gauche de la carte, au-dessus de la légende (demande de
    // Stef du 21/12 : dans les onglets, il chevauchait « En cours » et « Fil ») ; visible dès qu'une pastille compte
    { const total = Object.values(SPACES).flat().reduce((a, k) => a + tabBadge(k), 0), b = $('#notif-clear');
      if (b) { b.hidden = !total; b.innerHTML = `${icon('check-check', 15)}<span>${esc(t('notif_clear'))}</span><span class="badge">${total}</span>`;
        b.title = t('notif_clear_t'); b.setAttribute('aria-label', t('notif_clear') + ' (' + total + ')'); } }
    $$('.tab-body').forEach(s => { s.hidden = s.dataset.body !== state.tab; });
    if (state.tab === 'brief') renderBrief();
    if (state.tab === 'agenda') renderAgenda();
    if (state.tab === 'reports') renderReports();
    if (state.tab === 'providers') renderProvidersTab();
    if (state.tab === 'analytics') renderAnalyticsIntro();
    if (window.AngorFS) { if (state.tab === 'trends' && !window.AngorFS.active) { window.AngorFS.open(state.fsView); state.fsView = null; } else if (state.tab !== 'trends' && window.AngorFS.active) window.AngorFS.close(); }
    renderMobileNav();
  }
  /* v0.77 : l'onglet « Trafic » (aérien et maritime) est retiré : fenêtres vers des services tiers sans licence de
     données, peu utiles aux plateaux et aux PME. Les avis officiels aériens et maritimes (EASA, MARAD, ReCAAP) restent
     dans la fiche pays et le Travel buddy. */

  function renderAnalyticsIntro() {
    $('#analytics-intro').innerHTML = `<div class="analytics-intro"><p class="hint">${esc(t('an_intro'))}</p>
      <button class="btn primary" id="open-analytics">${icon('chart-column', 15)}${esc(t('an_open'))}</button></div>`;
    $('#open-analytics').onclick = () => { if (!state.analytics) $('#btn-analytics').click(); closePanelMobile(); };
    if (!state.analytics && window.innerWidth > 860) $('#btn-analytics').click();
  }

  function renderSevSummary() {
    const base = EVENTS.filter(baseFilter);
    $('#sev-summary').innerHTML = [4, 3, 2, 1].map(s => {
      const n = base.filter(e => e.severity === s).length;
      return `<button class="sev-tile" data-sev="${s}" aria-pressed="${!!state.sev[s]}"><div class="n">${n}</div><div class="l"><i style="background:${sevColor(s)}"></i>${esc(sevLabel(s))}</div></button>`;
    }).join('');
  }

  function renderFilters() {
    const counts = {};
    EVENTS.filter(inWindow).forEach(e => { counts[e.category] = (counts[e.category] || 0) + 1; });
    const groups = {};
    Object.entries(TAX.categories).forEach(([k, c]) => { (groups[c.group] = groups[c.group] || []).push(k); });
    $('#filter-groups').innerHTML = Object.entries(TAX.groups).map(([g, gl]) => {
      const cats = (groups[g] || []).filter(k => counts[k]);
      if (!cats.length) return '';
      const chips = cats.map(k => `<button class="chip" data-cat="${k}" aria-pressed="${state.cats.has(k)}">${icon(cat(k).icon)}${esc(catLabel(k))} <span class="c">${counts[k]}</span></button>`).join('');
      return `<div><div class="fgroup-title"><span>${esc(gl[state.lang])}</span><span><button data-gall="${g}">${t('all')}</button> · <button data-gnone="${g}">${t('none')}</button></span></div><div class="chips">${chips}</div></div>`;
    }).join('');
    const total = Object.keys(TAX.categories).length;
    $('#filter-count').textContent = state.cats.size < total ? `${state.cats.size}/${total}` : '';
    $('#only-sites').checked = state.onlySites; $('#hide-auto').checked = state.hideAuto;
    $('#only-verified').checked = state.onlyVerified; $('#only-watch').checked = state.onlyWatch;
    const nf = [state.onlyVerified, state.onlyWatch, state.onlySites, state.hideAuto].filter(Boolean).length;
    if (nf) $('#filter-count').textContent = ($('#filter-count').textContent ? $('#filter-count').textContent + ' · ' : '') + '+' + nf;
  }

  function nearLabel(e) {
    if (!e._near.length) return '';
    const n = e._near[0];
    return `<span class="near">${n.site.kind === 'corridor' ? '⟿ ' + esc(t('on_route')) + ' ' : '◉ '}${esc(n.site.name)} · ${Math.round(n.d)} ${t('km')}</span>`;
  }

  /** « Pourquoi c'est important » : la raison la plus utile, en une ligne. */
  function whyLine(e) {
    if (e._near && e._near.length) {
      const n = e._near[0], km = Math.round(n.d);
      return n.site.kind === 'corridor' ? { cls: 'site', icon: 'route', text: t('why_corr', n.site.name, km) } : { cls: 'site', icon: 'building-2', text: t('why_site', n.site.name, km) };
    }
    if (e.verified && e.verified.status !== 'false') return { cls: '', icon: 'badge-check', text: t('why_verified') };
    const ri = e.relu_ia;   // v0.101 : seconde lecture par l'IA des fiches graves non recoupées
    if (ri && ri.doute) return { cls: '', icon: 'circle-help', text: t('why_doubt_ia', ri.motif || '') };
    if (ri && ri.gravite_avant && ri.gravite !== ri.gravite_avant) return { cls: '', icon: 'circle-help', text: t('why_relu', ri.gravite_avant, ri.gravite) };
    const cr = CRISIS_OF[e.id];
    if (cr && (cr.events || []).length >= 3) return { cls: '', icon: 'activity', text: cr.status === 'ended' ? t('why_crisis_end', cr.events.length) : cr.updated ? t('why_crisis_upd', cr.events.length, t('cr_st')[cr.status] || '', ago(cr.updated)) : t('why_crisis', cr.events.length) };
    if (state.watch.has(e.country)) return { cls: 'watch', icon: 'star', text: t('why_watch') + (countryName(e.country) ? ' · ' + countryName(e.country) : '') };
    const outlets = new Set((e.sources || []).map(x => x.site || x.name)).size;
    if (outlets >= 2) return { cls: '', icon: 'layers', text: t('why_multi', outlets) };
    if (!isAuto(e) && e.severity >= 2) return { cls: '', icon: 'shield', text: t('why_official') + ' · ' + e.source };
    const r = RISK[e.country];
    if (r && r.level >= 4) return { cls: '', icon: 'triangle-alert', text: t('why_risk', riskLabel(r.level).toLowerCase()) };
    return null;
  }
  function renderReliableChip(list) {
    const el = $('#reliable-chip'); if (!el) return;
    const hidden = state.reliable ? EVENTS.filter(e => inWindow(e) && state.cats.has(e.category) && hiddenByReliable(e)).length : 0;
    el.className = 'reliable-chip' + (state.reliable ? ' on' : '');
    el.innerHTML = icon(state.reliable ? 'shield-check' : 'shield', 14) + `<span>${esc(state.reliable ? t('rel_on', hidden) : t('rel_off'))}</span>`;
    el.title = t('rel_title'); el.setAttribute('aria-pressed', String(state.reliable));
  }
  function alertItem(e, child) {
    const place = e.place || countryName(e.country) || t('at_sea');
    const why = whyLine(e);
    return `<li class="alert${child ? ' sit-child' : ''}${state.selected === e.id ? ' active' : ''}${e._false ? ' is-false' : ''}" data-id="${esc(e.id)}" title="${esc(sourceLabel(e))}">
        <span class="stripe" style="background:${sevColor(e.severity)}"></span>
        <span class="ico" style="background:${sevColor(e.severity)}">${icon(cat(e.category).icon)}</span>
        <div><div class="t">${ttl(e)}</div>
          ${why ? `<div class="why ${why.cls}">${icon(why.icon, 13)}<span>${esc(why.text)}</span></div>` : ''}
          <div class="m"><span>${esc(catLabel(e.category))}</span><span>${esc(place)}</span><span>${esc(when(e))}</span><span class="rel">${e.verified && e.verified.status !== 'false' ? verBadge(e) : admBadge(e)}</span></div></div></li>`;
  }
  function sitLine(g) {
    const places = [...new Set(g.items.map(e => e.place || countryName(e.country)).filter(Boolean))];
    const span = Math.max(1, Math.round((Math.max(...g.items.map(e => e._t)) - Math.min(...g.items.map(e => e._t))) / 3600e3));
    const open = state.openSits.has(g.id);
    return `<li class="sit-bar"><button type="button" class="sit-toggle" data-sit="${esc(g.id)}" aria-expanded="${open}">${icon('layers', 13)}<span>${esc(t('sit_line', g.items.length - 1, places.slice(0, 3).join(', ') + (places.length > 3 ? '…' : ''), span))}</span><span class="chev">${open ? '▴' : '▾'}</span></button></li>`;
  }
  function renderAlerts(list) {
    renderReliableChip(list);
    const all = sorted(list);
    const groups = state.groupSits && !state.crisisFocus ? situations(list) : all.map(e => ({ id: 'sit-' + e.id, lead: e, items: [e] }));
    const multi = groups.filter(g => g.items.length > 1).length;
    $('#alerts-count').textContent = multi ? t('n_alerts_sit', all.length, groups.length) : t('n_alerts', all.length);
    const fc = state.crisisFocus && CRISES.find(c => c.id === state.crisisFocus);
    $('#focus-bar').hidden = !fc;
    if (fc) $('#focus-bar').innerHTML = `${icon('activity', 14)}<span>${esc(t('chrono_focus', crisisTitle(fc)))}</span><button class="btn small" id="focus-exit">${esc(t('chrono_exit'))}</button>`;
    if (!all.length) { $('#alert-list').innerHTML = `<li class="empty">${t('no_alerts')}</li>`; return; }
    const shown = groups.slice(0, state.limit);
    $('#alert-list').innerHTML = shown.map(g => alertItem(g.lead) + (g.items.length > 1 ? sitLine(g) + (state.openSits.has(g.id) ? g.items.slice(1).map(e => alertItem(e, true)).join('') : '') : '')).join('')
      + (groups.length > shown.length ? `<li><button class="more" id="more">${t('show_more', Math.min(60, groups.length - shown.length))}</button></li>` : '');
  }

  function renderMap(list) {
    cluster.clearLayers();
    Object.keys(markers).forEach(k => delete markers[k]);
    const ms = list.map(e => {
      const m = L.marker([e.lat, e.lon], { icon: markerIcon(e, e.id === state.selected), sev: e.severity, cat: e.category, eid: e.id, riseOnHover: true, zIndexOffset: e.severity * 100 });
      m.bindTooltip(`<strong>${esc(e.title)}</strong><br>${esc(sevLabel(e.severity))} · ${esc(when(e))} · ${esc(sourceLabel(e))}`, { className: 'vs-tip', direction: 'top', offset: [0, -14] });
      m.on('click', () => { if (GUEST.on) { m.closeTooltip(); guestPopup(e); } else openEvent(e.id, false); });
      markers[e.id] = m;
      return m;
    });
    cluster.addLayers(ms);
    renderSiteLayer();
  }

  /** Bande de vigilance d'un trajet : rectangles par segment + disques aux étapes (approximation à l'écran). */
  function corridorShapes(c) {
    const b = c.radius_km || 25, pts = c.points, out = [];
    const style = { stroke: false, fillColor: cssVar('--accent'), fillOpacity: 0.07, interactive: false };
    pts.forEach(p => out.push(L.circle(p, { ...style, radius: b * 1000 })));
    for (let i = 0; i < pts.length - 1; i++) {
      const [a, z] = [pts[i], pts[i + 1]];
      const k = Math.cos((a[0] + z[0]) / 2 * Math.PI / 180);
      const dx = (z[1] - a[1]) * 111.32 * k, dy = (z[0] - a[0]) * 110.57, len = Math.hypot(dx, dy) || 1;
      const ox = -dy / len * b / (111.32 * k), oy = dx / len * b / 110.57;
      out.push(L.polygon([[a[0] + oy, a[1] + ox], [z[0] + oy, z[1] + ox], [z[0] - oy, z[1] - ox], [a[0] - oy, a[1] - ox]], style));
    }
    out.push(L.polyline(pts, { color: cssVar('--accent'), weight: 2.5, dashArray: '6 5' })
      .bindTooltip(`<strong>${esc(c.name)}</strong><br>${esc(t('cor_km', routeLength(pts)))} · ± ${b} ${t('km')}`, { className: 'vs-tip', sticky: true }));
    return out;
  }
  function renderSiteLayer() {
    sitesLayer.clearLayers();
    allCorridors().forEach(c => corridorShapes(c).forEach(l => l.addTo(sitesLayer)));
    if (state.drawing && state.drawing.length) L.polyline(state.drawing, { color: cssVar('--accent'), weight: 3 }).addTo(sitesLayer);
    allSites().forEach(s => {
      const poi = s.kind === 'poi';
      L.circle([s.lat, s.lon], { radius: (s.radius_km || 50) * 1000, color: poi ? cssVar('--sev2') : cssVar('--accent'), weight: 1.2, dashArray: poi ? '2 5' : '4 4', fillOpacity: 0.05, interactive: false }).addTo(sitesLayer);
      L.marker([s.lat, s.lon], { icon: L.divIcon({ className: '', iconSize: [22, 22], html: `<div class="site-mk${poi ? ' poi' : ''}">${icon(poi ? 'crosshair' : 'building-2')}</div>` }), zIndexOffset: 1000 })
        .bindTooltip(`<strong>${esc(s.name)}</strong><br>${poi ? esc(t('poi_badge')) + ' · ' : ''}${t('radius')} ${s.radius_km || 50} ${t('km')}${poi ? '<br>' + esc(poiTypes(s)) : ''}`, { className: 'vs-tip', direction: 'top', offset: [0, -12] })
        .addTo(sitesLayer);
    });
  }

  function renderCountries() {
    const q = state.countryFilter.toLowerCase();
    const pv = iso => (PULSE[iso] || {}).value ?? 101, pd = iso => (PULSE[iso] || {}).d7 ?? 0;
    const rows = Object.entries(RISK)
      .map(([iso, r]) => ({ iso, r, name: countryName(iso) || iso }))
      .filter(x => (!q || x.name.toLowerCase().includes(q)) && (!state.countryWatch || state.watch.has(x.iso)))
      .sort(state.countrySort === 'trend' ? (a, b) => pd(a.iso) - pd(b.iso) || b.r.level - a.r.level || pv(a.iso) - pv(b.iso)
        : (a, b) => b.r.level - a.r.level || b.r.score - a.r.score || a.name.localeCompare(b.name));
    $('#country-watch').setAttribute('aria-pressed', String(!!state.countryWatch));
    $('#country-watch').innerHTML = icon('star', 13) + `${esc(t('watch_filter'))} <span class="c">${state.watch.size}</span>`;
    $('#watch-copy').hidden = !state.watch.size; $('#watch-copy').innerHTML = icon('clipboard-check', 13) + esc(t('watch_copy'));
    const cov = coverageMap();
    $('#country-list').innerHTML = rows.length ? rows.map(x => {
      const c = x.r.counts || {};
      // niveau du pays entier, puis celui des zones les plus sensibles s'il est plus élevé (« FR 2/4 (4*) ») (v0.31)
      const adv = Object.entries(x.r.advisories || {}).map(([src, a]) => { const b = a.base != null ? a.base : a.level;
        return `${esc(src.split(' ')[0])} ${b}/${a.scale || 4}${a.max > b ? ` (${a.max}*)` : ''}`; }).join(' · ');
      const n = (c.security || 0) + (c.hazards || 0);
      return `<li class="country-row" data-iso="${x.iso}"><span class="lvl" style="background:${riskColor(x.r.level)}">${x.r.level}</span>
        <div><div class="n">${flagImg(x.iso)}${esc(x.name)}${state.watch.has(x.iso) ? `<span class="star-mini">${icon('star', 11)}</span>` : ''}${cov[x.iso] && cov[x.iso].level === 'low' ? ` <span class="cov-low" title="${esc(t('cov_low_tip'))}">${esc(t('cov_low'))}</span>` : ''}</div><div class="s">${esc(riskLabel(x.r.level))}${adv ? ` · ${adv}` : ''}</div></div>
        <div class="s">${hotChip(x.iso)}${riskTrendChip(x.iso)}${n ? `<div>${esc(t('n_alerts', n))}</div>` : ''}</div></li>`;
    }).join('') : `<li class="empty">${state.countryWatch && !state.watch.size ? t('watch_empty') : t('no_data')}</li>`;
  }

  function renderNews() {
    const q = state.newsFilter.toLowerCase();
    const items = NEWS.filter(n => !q || (n.title + ' ' + n.source + ' ' + countryName(n.country)).toLowerCase().includes(q)).slice(0, 200);
    $('#news-list').innerHTML = items.length ? items.map(n =>
      `<li class="news-item"><a href="${esc(n.url)}" target="_blank" rel="noopener"><div class="t">${ttl(n)}</div>
        <div class="m">${n.severity ? `<i class="dot" style="background:${sevColor(n.severity)}"></i>` : ''}${esc(n.source)} · ${esc(ago(n.date))}${n.event_date ? ' · ' + esc(t('incident_of', dayShort(n.event_date + 'T12:00:00Z'))) : ''}${n.country ? ' · ' + esc(countryName(n.country)) : ''}${n.category ? ' · ' + esc(catLabel(n.category)) : ''}${n.lang ? ' · ' + esc(n.lang.toUpperCase()) : ''}${n.context ? ` <span class="ctx" title="${esc(t('news_ctx_tip'))}">${esc(t('news_ctx'))}</span>` : ''}</div></a></li>`
    ).join('') : `<li class="empty">${t('no_news')}</li>`;
  }

  const poiTypes = s => (s.categories && s.categories.length) ? s.categories.map(catLabel).join(', ') : t('poi_all_types');
  /** Formulaire d'un point d'intérêt : types de risques par groupe (rien coché = tous) et gravité minimale. */
  function poiForm(on) {
    $('#poi-fields').hidden = !on;
    const lab = $('#site-name').previousElementSibling; if (lab) lab.textContent = t(on ? 'poi_name' : 'site_name');
    if (!on) return;
    const groups = {};
    Object.entries(TAX.categories).forEach(([k, c]) => { (groups[c.group] = groups[c.group] || []).push(k); });
    $('#poi-cats').innerHTML = Object.entries(groups).map(([g, ks]) => `<div class="poi-group"><button type="button" class="poi-g" data-poi-group="${esc(g)}">${esc(((TAX.groups || {})[g] || {})[state.lang] || g)}</button>`
      + ks.map(k => `<label class="poi-cat"><input type="checkbox" value="${esc(k)}">${icon(cat(k).icon, 13)}${esc(catLabel(k))}</label>`).join('') + '</div>').join('');
    $('#poi-minsev').innerHTML = [1, 2, 3, 4].map(n => `<option value="${n}"${n === 2 ? ' selected' : ''}>${esc(sevLabel(n))}${n < 4 ? ' +' : ''}</option>`).join('');
    $('#poi-all').textContent = t('poi_all');
  }
  function renderSites() {
    $('#btn-add-site').innerHTML = icon('plus') + esc(t('add_site'));
    $('#btn-export-sites').innerHTML = icon('download') + esc(t('export_sites'));
    $('#btn-import-sites').innerHTML = icon('layers') + esc(t('import_sites'));
    const win = EVENTS.filter(inWindow);
    $('#btn-add-poi').innerHTML = icon('crosshair') + esc(t('add_poi'));
    $('#site-list').innerHTML = allSites().map(s => {
      const hits = win.filter(e => e._near.some(n => n.site.key === s.key));
      const max = hits.length ? Math.max(...hits.map(e => e.severity)) : 0, poi = s.kind === 'poi';
      return `<li class="site-row${poi ? ' poi-row' : ''}" data-lat="${s.lat}" data-lon="${s.lon}">
        <div class="h"><span class="n">${poi ? icon('crosshair', 14) + ' ' : ''}${esc(s.name)}</span>${s.origin === 'local' ? `<button class="del" data-del="${s.key}" title="${t('delete')}">${icon('trash-2')}</button>` : ''}</div>
        <div class="s">${poi ? esc(t('poi_badge')) + ' · ' : ''}${t('radius')} ${s.radius_km || 50} ${t('km')} · ${s.origin === 'config' ? t('site_config') : t('site_local')}</div>
        ${poi ? `<div class="s">${esc(poiTypes(s))}${(s.min_severity || 1) > 1 ? ' · ≥ ' + esc(sevLabel(s.min_severity)) : ''}</div>` : ''}
        <div class="hits" style="color:${max ? sevColor(max) : 'var(--muted)'}">${t('hits', hits.length)}</div></li>`;
    }).join('');
    $('#btn-add-corridor').innerHTML = icon('plus') + esc(t('add_corridor'));
    const cors = allCorridors();
    $('#corridor-list').innerHTML = cors.map(c => {
      const hits = win.filter(e => e._near.some(n => n.site.key === c.key));
      const max = hits.length ? Math.max(...hits.map(e => e.severity)) : 0;
      return `<li class="site-row corridor-row" data-cor="${c.key}">
        <div class="h"><span class="n">⟿ ${esc(c.name)}</span>${c.origin === 'local' ? `<button class="del" data-cdel="${c.key}" title="${t('delete')}">${icon('trash-2')}</button>` : ''}</div>
        <div class="s">${esc(t('cor_km', routeLength(c.points)))} · ± ${c.radius_km} ${t('km')} · ${c.origin === 'config' ? t('site_config') : t('site_local')}</div>
        <div class="hits" style="color:${max ? sevColor(max) : 'var(--muted)'}">${t('cor_hits', hits.length)}</div></li>`;
    }).join('') || `<li class="hint">${esc(t('cor_hint'))}</li>`;
  }

  function renderLegend() {
    const open = state.legendOpen;
    $('#legend').classList.toggle('collapsed', !open);
    $('#legend').innerHTML = `<button class="legend-toggle" id="legend-toggle" type="button" aria-expanded="${open}">${esc(t('legend'))}<span class="chev">${icon('chevron-down', 14)}</span></button>` + (open ? `
      <div><div class="card-title">${t('legend_sev')}</div><div class="row">${[1, 2, 3, 4].map(s => `<span class="k"><i class="sw" style="background:${sevColor(s)}"></i>${esc(sevLabel(s))}</span>`).join('')}</div></div>
      ${MIN_SOURCES[state.countryLayer] ? `<div><div class="card-title">${esc(t('cl_' + state.countryLayer))}</div><div class="row">${[1, 2, 3, 4].map(l => `<span class="k"><i class="sq" style="background:${MIN_COLORS[l]}"></i>${esc((state.countryLayer === 'us' ? t('us_levels') : t('min_levels'))[l])}</span>`).join('')}</div>${state.countryLayer === 'us' ? '' : `<div class="legend-note">${t('zones_note')}</div>`}</div>`
        : state.countryLayer === 'pulse' ? `<div><div class="card-title">${t('legend_pulse')}</div><div class="row">${[10, 35, 55, 72, 90].map(v => `<span class="k"><i class="sq" style="background:${pulseColor(v)}"></i>${esc(pulseLabel(v))}</span>`).join('')}</div></div>`
        : state.countryLayer === 'risk' ? `<div><div class="card-title">${t('legend_risk')}</div><div class="row">${[1, 2, 3, 4, 5].map(l => `<span class="k"><i class="sq" style="background:${riskColor(l)}"></i>${esc(riskLabel(l))}</span>`).join('')}</div></div>` : ''}
      <div class="legend-note">${t('legend_auto')}</div>` : '');
  }

  function renderHealth() {
    const el = $('#health');
    if (!D) { el.hidden = true; return; }
    const active = STATUS.filter(s => !s.paused);
    const ok = active.filter(s => s.ok).length;
    const ageH = (Date.now() - Date.parse(D.generated)) / 3600e3;
    el.className = 'health' + (ok < active.length ? ' warn' : '') + (ageH > 3 || ok === 0 ? ' bad' : '');
    const cov = D.coverage;
    el.title = cov ? `${ok}/${active.length} flux OK` : '';
    el.innerHTML = `<span class="dot"></span><span>${cov ? t('sources_total', cov.total) : t('sources_ok', ok, STATUS.length)}</span><span class="lbl">· ${ageH > 3 ? t('stale') : t('updated')} ${esc(ago(D.generated))}</span>`;
  }

  /* ------------------------------------------------------------------ fiches */
  function openDrawer(html, kind, id) { state.drawer = { kind, id }; $('#drawer-body').innerHTML = html; $('#drawer').hidden = false; $('#drawer').scrollTop = 0; }
  function closeDrawer() {
    $('#drawer').hidden = true; state.drawer = null;
    if (state.selected && markers[state.selected]) {
      const e = EVENTS.find(x => x.id === state.selected);
      if (e) markers[state.selected].setIcon(markerIcon(e, false));
    }
    state.selected = null;
    $$('.alert.active').forEach(el => el.classList.remove('active'));
  }

  /* Contexte du lieu (v0.48) : antécédents à moins de 25 km dans les 30 jours précédents, calculés par le robot
     (veille/place_context.py) ; rien pour un incident placé au centre d'une région ou d'un pays. */
  function placeContext(e) {
    if (!['exact', 'city'].includes(e.precision || 'city')) return '';
    const x = e.ctx;
    if (!x || !x.n) return `<div class="d-sec place-ctx"><h3>${esc(t('pc_title'))}</h3><p class="hint">${esc(t('pc_none'))}</p></div>`;
    const cats = Object.entries(x.c || {}).slice(0, 4).map(([c, n]) => `<span class="chip">${icon(cat(c).icon, 12)}${esc(catLabel(c))} · ${n}</span>`).join('');
    const prev = (x.ids || []).map(id => EVENTS.find(o => o.id === id)).filter(Boolean);
    const rows = prev.map(o => `<li data-event="${esc(o.id)}"><span class="dot" style="background:${sevColor(o.severity)}"></span>`
      + `<span class="t">${esc((state.lang === 'fr' ? o.title_fr : o.title_en) || o.title)}</span><span class="w">${esc(fmtDay(o.date.slice(0, 10)))}</span></li>`).join('');
    const more = prev.length < (x.ids || []).length && olderPending()
      ? `<button class="btn small ghost" data-ctxload="${esc(e.id)}">${icon('clock', 13)}${esc(t('pc_load'))}</button>` : '';
    return `<div class="d-sec place-ctx"><h3>${esc(t('pc_title'))}</h3><p>${esc(t('pc_count', x.n))}</p>
      <div class="pc-cats">${cats}</div>${rows ? `<ul class="mini-list">${rows}</ul>` : ''}${more}</div>`;
  }
  function openEvent(id, fly = true) {
    const e = EVENTS.find(x => x.id === id);
    if (!e) { if (olderPending()) ensureOlder(() => { if (EVENTS.some(x => x.id === id)) openEvent(id, fly); }); return; }
    closeAnalytics();
    if (state.selected && markers[state.selected]) {
      const prev = EVENTS.find(x => x.id === state.selected);
      if (prev) markers[state.selected].setIcon(markerIcon(prev, false));
    }
    state.selected = id;
    $$('.alert').forEach(el => el.classList.toggle('active', el.dataset.id === id));
    const m = markers[id];
    if (fly) map.flyTo([e.lat, e.lon], Math.max(map.getZoom(), e.precision === 'country' ? 5 : 7), { duration: 0.8 });
    if (m) {
      const show = () => { if (markers[id]) markers[id].setIcon(markerIcon(e, true)); };
      if (fly) cluster.zoomToShowLayer(m, show); else show();
    }
    const r = RISK[e.country];
    const sum = summaryOf(e);
    const srcs = (e.sources || []).map(s => {
      const outlet = s.name === 'Press (via GDELT)' ? hostOf(s.url) : s.name;
      return `<li><strong>${esc(outlet)}</strong>${s.title ? ` — ${esc(s.title)}` : ''}<br><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(shortUrl(s.url))} ${icon('external-link', 11)}</a></li>`;
    }).join('');
    const near = e._near.length ? `<div class="d-sec"><h3>${t('near_sites')}</h3><ul class="mini-list">${e._near.map(n => `<li><span class="dot" style="background:var(--accent)"></span><span class="t">${esc(n.site.name)}</span><span class="w">${Math.round(n.d)} ${t('km')}</span></li>`).join('')}</ul></div>` : '';
    openDrawer(`
      <div class="d-head">
        <div class="d-kicker"><span class="pill" style="background:${sevColor(e.severity)}">${esc(sevLabel(e.severity))}</span>
          <span style="display:inline-flex;gap:5px;align-items:center">${icon(cat(e.category).icon, 14)}${esc(catLabel(e.category))}</span></div>
        <h2 class="d-title">${ttl(e)}</h2>
        ${(state.analyst || (ACC.profile && ACC.profile.role === 'admin')) && !(e.verified && e.verified.status) ? `<div class="an-quick">
          <button class="btn small primary" data-an="verified" data-id="${esc(e.id)}">${icon('check', 13)}${esc(t('an_quick_ok'))}</button>
          <button class="btn small danger" data-an="false" data-id="${esc(e.id)}">${icon('circle-x', 13)}${esc(t('an_quick_false'))}</button></div>` : ''}
        ${(src => TR.enabled && !trSupported() && !(state.lang === 'fr' ? e.title_fr : e.title_en) && (src ? src !== state.lang : (e.tags || []).includes('press'))
          ? `<a class="tr-link" href="${esc(googleTr(e.title))}" target="_blank" rel="noopener">${icon('languages', 13)} ${esc(t('tr_google'))} ↗</a>` : '')(srcLangOf(e))}
        <div class="d-sum"><p class="d-desc">${sum.kind === 'source' ? trHtml(sum.text, srcLangOf(e)) : esc(sum.text)}</p><span class="d-sum-kind">${esc(t('sum_' + sum.kind))}</span></div>
        <div class="d-source">${icon('newspaper', 14)}<span><strong>${t('source_lbl')} :</strong> ${esc(sourceLabel(e))}</span></div>
        ${isAuto(e) ? `<div class="notice">${t('auto_notice')}</div>` : ''}
        ${(e.tags || []).includes('multi-source') ? `<div class="notice" style="border-style:solid">✓ ${t('multi_source')}</div>` : ''}
        ${e.disputed ? `<div class="notice disputed-notice">${icon('triangle-alert', 14)} <strong>${esc(t('cr_disputed'))}</strong> : <a href="${esc(e.disputed.url || '#')}" target="_blank" rel="noopener">${esc(e.disputed.title || '')}</a>${e.disputed.source ? ` <span class="muted">(${esc(e.disputed.source)})</span>` : ''}</div>` : ''}
        ${e.unconfirmed ? `<div class="notice disputed-notice">${icon('triangle-alert', 14)} ${esc(t('cr_unconf'))}</div>` : ''}
        ${e.verified && e.verified.status !== 'false' ? `<div class="notice verified-notice">${icon('badge-check', 15)} ${esc(t('verified_notice', e.verified.date ? fmtDay(e.verified.date) : ''))}${e.verified.status === 'corrected' ? ' ' + esc(t('corrected_notice')) : ''}${e.verified.note ? `<br><span class="muted">${esc(e.verified.note)}</span>` : ''}</div>` : ''}
      </div>
      ${CRISIS_OF[e.id] ? `<div class="d-sec"><a href="#" class="crisis-link" data-crisis="${CRISIS_OF[e.id].id}">${icon('activity', 14)} ${esc(t('chrono_part'))} : <strong>${esc(crisisTitle(CRISIS_OF[e.id]))}</strong> (${esc(t('chrono_inc', CRISIS_OF[e.id].n))} · ${esc(t('cr_st')[CRISIS_OF[e.id].status] || '')}) →</a>${crLastUpd(CRISIS_OF[e.id]) ? `<div class="hint">${esc(t('cr_upd_last', ago(crLastUpd(CRISIS_OF[e.id]).at)))} : ${esc(crUpd(crLastUpd(CRISIS_OF[e.id])))}</div>` : ''}</div>` : ''}
      ${ACC.profile && ACC.profile.role === 'admin' && ACC.profile.status === 'approved' ? `<div class="d-sec"><a class="btn" href="admin.html?tab=checks&check_title=${encodeURIComponent(e.title.slice(0, 110))}&lat=${e.lat}&lon=${e.lon}&place=${encodeURIComponent((e.place || '').split(',')[0])}&iso=${e.country || ''}&event=${encodeURIComponent(e.id)}">${icon('shield', 15)}${esc(t('sc_launch'))}</a></div>` : ''}
      ${state.analyst ? analystPanel(e) : ''}
      <div class="d-sec"><dl class="kv">
        <dt>${t('date')}</dt><dd>${lateRep(e) ? esc(dayShort(e.date)) : `${esc(fmtDate(e.date))} <span style="color:var(--muted)">(${esc(ago(e.date))})</span><br><span class="mono">${esc(fmtUTC(e.date))}</span>`}</dd>
        ${lateRep(e) ? `<dt>${t('reported_l')}</dt><dd>${esc(fmtDate(e.reported))} <span style="color:var(--muted)">(${esc(ago(e.reported))})</span></dd>` : ''}
        ${e.dating && (e.dating.basis !== 'article' || e.dating.check || e.dating.late) ? `<dt>${t('dating')}</dt><dd>${esc((t('dating_b') || {})[e.dating.basis] || e.dating.basis)}${e.dating.evidence ? ` <span class="mono">« ${esc(e.dating.evidence)} »</span>` : ''}${e.dating.check ? `<br><span class="muted">${icon('triangle-alert', 12)} ${esc(t('dating_check'))}</span>` : ''}${e.dating.late ? `<br><span class="muted">${esc(t('dating_late'))}</span>` : ''}</dd>` : ''}
        ${e.start && e.start.slice(0, 10) !== e.date.slice(0, 10) ? `<dt>${t('start')}</dt><dd>${esc(lateRep(e) ? dayShort(e.start) : fmtDate(e.start))}</dd>` : ''}
        <dt>${t('place')}</dt><dd>${esc(e.place || '—')}</dd>
        <dt>${t('country')}</dt><dd>${e.country ? `<a href="#" data-country="${e.country}">${esc(countryName(e.country))}</a>${r ? ` <span class="pill" style="background:${riskColor(r.level)}">${r.level} · ${esc(riskLabel(r.level))}</span>` : ''}` : esc(t('at_sea'))}</dd>
        <dt>${t('precision')}</dt><dd>${esc(t('prec')[e.precision] || e.precision)}</dd>
        <dt>${t('coords')}</dt><dd class="mono">${e.lat.toFixed(3)}, ${e.lon.toFixed(3)}</dd>
        <dt>${t('confidence')}</dt><dd>${esc(t('conf')[e.confidence] || e.confidence)}</dd>
        ${e.admiralty ? `<dt>${t('adm')}</dt><dd>${admBadge(e, true)} ${esc(admText(e.admiralty))}<br><span class="muted small">${esc(t('adm_note'))}</span></dd>` : ''}
        ${corroLine(e)}
      </dl></div>
      ${near}
      ${placeContext(e)}
      <div class="d-sec"><h3>${t('sources')} (${(e.sources || []).length})</h3><ul class="src-list">${srcs}</ul>
        <div class="site-actions"><button class="btn" data-zoom="${esc(e.id)}">${icon('locate-fixed')}${t('zoom')}</button>
        ${e.country ? `<a class="btn" href="report.html#${e.country}" target="_blank" rel="noopener">${icon('file-text')}${t('country_report')}</a>` : ''}
        ${e.severity >= 3 ? `<button class="btn primary" data-wtd="${esc(e.id)}">${icon('message-circle')}${esc(t('wtd_btn'))}</button>` : ''}</div></div>`, 'event', id);
  }

  function reopenDrawer() {
    const d = state.drawer; if (!d || $('#drawer').hidden) return;
    if (d.kind === 'event') openEvent(d.id, false);
    else if (d.kind === 'country') openCountry(d.id, false);
    else if (d.kind === 'health') openHealth();
    else if (d.kind === 'queue') openQueue();
    else if (d.kind === 'ew' && window.AngorEW) window.AngorEW.reopen(d.id);
    else if (d.kind === 'fs' && window.AngorFS) window.AngorFS.reopen(d.id);
    else if (d.kind === 'crisis') openCrisis(d.id, false);
  }
  function shortUrl(u) { try { const x = new URL(u); return x.hostname.replace(/^www\./, '') + (x.pathname.length > 1 ? x.pathname.slice(0, 32) + (x.pathname.length > 32 ? '…' : '') : ''); } catch (e) { return u; } }

  function openCountry(iso, fly = true) {
    if (olderPending()) return ensureOlder(() => openCountry(iso, fly));   // statistiques sur 30 jours
    closeAnalytics();
    const r = RISK[iso];
    const name = countryName(iso) || iso;
    const lvl = r ? r.level : 0;
    const desc = r ? (TAX.risk_levels[lvl] || {})['desc_' + state.lang] || '' : t('no_data');
    const recent = EVENTS.filter(e => e.country === iso && e._t >= Date.now() - 30 * 86400e3)
      .sort((a, b) => b.severity - a.severity || b._t - a._t).slice(0, 10);
    const stats = ((D && D.country_stats) || {})[iso] || {};
    const counts = ['24h', '72h', '7d', '90d'].map(w => `<div class="stat"><div class="n">${(stats[w] || {}).total || 0}</div><div class="l">${w.replace('d', state.lang === 'fr' ? ' j' : ' d').replace('h', ' h')}</div></div>`).join('');
    const bars = r ? [['comp_adv', r.components.advisories], ['comp_sec', r.components.security], ['comp_haz', r.components.hazards]]
      .map(([k, v]) => `<div class="bar"><span>${t(k)}</span><span class="track"><span class="fill" style="width:${v == null ? 0 : Math.round(v * 100)}%"></span></span><span class="v">${v == null ? '—' : Math.round(v * 100)}</span></div>`).join('') : '';
    const modeOf = { 'MEAE (France)': 'meae', 'FCDO (UK)': 'fcdo', 'US State Dept': 'us', 'Auswärtiges Amt (DE)': 'de' };
    const advs = r && Object.keys(r.advisories || {}).length ? Object.entries(r.advisories)
      .sort(([a], [b]) => (modeOf[b] === state.countryLayer) - (modeOf[a] === state.countryLayer)).map(([src, a]) => {
        const mode = modeOf[src];
        const lvl = mode ? minLevel(a, mode) : a.level;
        const color = mode ? MIN_COLORS[lvl] : riskColor(Math.min(5, a.level + 1));
        const label = mode ? minLabel(a, mode) : a.label || '';
        return `<li class="adv"><span class="dot" style="background:${color}"></span><span><strong>${esc(src)}</strong> · ${t('level')} ${lvl} ${t('of')} ${a.scale || 4}<br><span style="color:var(--muted)">${esc(label)}${a.updated ? ` · ${t('updated_on')} ${esc(String(a.updated).slice(0, 10))}` : ''}</span>
          ${a.map ? `<a class="adv-map" href="${esc(a.map)}" target="_blank" rel="noopener" title="${esc(t('official_map'))}"><img src="${esc(a.map)}" alt="${esc(t('official_map'))} – ${esc(src)}" loading="lazy" referrerpolicy="no-referrer"></a>` : ''}</span><a class="w" href="${esc(a.url)}" target="_blank" rel="noopener">↗</a></li>`;
      }).join('') : '';
    const f = COUNTRIES.features.find(x => x.properties.iso2 === iso);
    if (f && fly) map.flyToBounds(L.geoJSON(f).getBounds(), { padding: [40, 40], maxZoom: 6, duration: 0.8 });
    openDrawer(`
      <div class="d-head">
        <div class="d-kicker">${esc((countryProps[iso] || {}).region || '')}</div>
        <h2 class="d-title">${flagImg(iso, 26)}${esc(name)}<button class="star-btn${state.watch.has(iso) ? ' on' : ''}" data-watch="${iso}" title="${esc(t(state.watch.has(iso) ? 'watch_remove' : 'watch_add'))}" aria-pressed="${state.watch.has(iso)}">${icon('star', 18)}</button></h2>
        ${(c => c && c.level !== 'good' ? `<div class="notice">${esc(t('cov_notice', c.live, c.base))}</div>` : '')(coverageMap()[iso])}
        <div class="risk-big"><span class="lvl" style="background:${riskColor(lvl)}">${lvl || '–'}</span>
          <div><div class="name">${r ? esc(riskLabel(lvl)) : t('no_data')}</div><div class="desc">${esc(desc)}</div></div></div>
        <div class="site-actions"><a class="btn primary" href="report.html#${iso}" target="_blank" rel="noopener">${icon('file-text')}${t('country_report')}</a>
        <a class="btn" href="brief.html#${iso}" target="_blank" rel="noopener">${icon('plane')}${t('brief')}</a></div>
        <div class="exp-row" title="${esc(t('exp_title'))}"><span class="hint">${icon('download', 13)} ${esc(t('exp_country'))}</span>${['csv', 'json', 'rss'].map(f => `<button class="btn small ghost" data-exp-country="${iso}" data-fmt="${f}">${f.toUpperCase()}</button>`).join('')}</div>
        ${r && r.basis === 'analyst' ? `<div class="notice" style="border-style:solid">${t('analyst')}</div>` : ''}
        ${r && r.data_quality === 'events-only' ? `<div class="notice">${t('events_only')}</div>` : ''}
      </div>
      ${hotSection(iso)}
      ${trendSection(iso)}
      ${weekSection(iso)}
      ${(cs => cs.length ? `<div class="d-sec"><h3>${icon('activity', 14)} ${t('chrono_title')}</h3><ul class="mini-list">${cs.map(c => `<li data-crisis="${c.id}"><span class="dot" style="background:${sevColor(c.max_severity)}"></span><span class="t">${esc(crisisTitle(c))}</span><span class="w">${trendChip(c)}</span></li>`).join('')}</ul></div>` : '')(CRISES.filter(c => c.country === iso).slice(0, 5))}
      ${providersSection(iso)}
      ${upcomingSection(iso)}
      ${citiesSection(iso)}
      ${reportsSection(iso)}
      <div class="d-sec"><h3>${t('incidents')}</h3><div class="stats">${counts}</div></div>
      ${r ? `<div class="d-sec"><h3>${t('components')}</h3>${bars}</div>` : ''}
      ${advs ? `<div class="d-sec"><h3>${t('advisories')}</h3><ul class="mini-list">${advs}</ul></div>` : ''}
      ${transportSection(r)}
      <div class="d-sec"><h3>${t('recent')}</h3>${recent.length ? `<ul class="mini-list">${recent.map(e => `<li data-event="${esc(e.id)}"><span class="dot" style="background:${sevColor(e.severity)}"></span><span class="t">${ttl(e)}</span><span class="w">${esc(when(e))}</span></li>`).join('')}</ul>` : `<div class="hint">${t('no_recent')}</div>`}</div>
      <div class="d-sec"><div class="hint">${t('risk_notice')}</div></div>`, 'country', iso);
    if (!window.VS_CALENDAR && !ensureCalendar.failed) ensureCalendar(() => { if (state.drawer && state.drawer.kind === 'country' && state.drawer.id === iso) openCountry(iso, false); });
    if (!window.VS_PROVIDERS && !ensureProviders.failed) ensureProviders(() => { if (window.VS_PROVIDERS && state.drawer && state.drawer.kind === 'country' && state.drawer.id === iso) openCountry(iso, false); });
    if (!window.VS_REPORTS && !ensureReports.failed) ensureReports(() => { if (window.VS_REPORTS && state.drawer && state.drawer.kind === 'country' && state.drawer.id === iso) openCountry(iso, false); });
    if (!(window.VS_CDETAIL || {})[iso]) ensureDetail(iso, () => { if ((window.VS_CDETAIL || {})[iso] && state.drawer && state.drawer.kind === 'country' && state.drawer.id === iso) openCountry(iso, false); });
  }

  /** Recoupement d'un événement (v0.25) : sources indépendantes, types de sources, articles rattachés, écarts. */
  function corroLine(e) {
    const c = e.corroboration; if (!c) return '';
    const kinds = (c.kinds || []).map(k => (t('cr_kinds')[k]) || k).join(' + ');
    return `<dt>${t('cr_title')}</dt><dd>${esc(t('cr_ind', c.independent, c.outlets))}${kinds ? `<br><span class="muted small">${esc(kinds)}</span>` : ''}${e.press_reports ? `<br><span class="muted small">${esc(t('cr_press', e.press_reports))}</span>` : ''}${e.mag_spread ? `<br><span class="muted small">${esc(t('cr_magspread', e.mag_spread[0], e.mag_spread[1]))}</span>` : ''}</dd>`;
  }
  /** Santé du catalogue des médias de référence (v0.25) : médias suivis, médias muets. */
  function outletsSection() {
    const H = D && D.outlets_health; if (!H) return '';
    const m = H.muted || [];
    const X = H.direct;
    return `<div class="d-sec triage"><h3>${icon('newspaper', 14)} ${esc(t('oh_title'))}</h3><div class="hint">${esc(t('oh_line', H.tracked, H.live))}</div>
      ${X && X.checked ? `<div class="hint">${esc(t('oh_direct', X.feeds, X.checked, X.outlets, X.covered, X.countries))}</div>` : ''}
      ${X && (X.missing || []).length ? `<details class="tg-recent"><summary>${esc(t('oh_missing', X.missing.length))}</summary><div class="hint">${esc(t('oh_missing_hint'))}</div><div class="hint">${X.missing.map(c => `${flagImg(c)}${esc(countryName(c) || c)}`).join(' · ')}</div></details>` : ''}
      ${m.length ? `<details class="tg-recent"><summary>${esc(t('oh_muted', m.length))}</summary><div class="hint">${esc(t('oh_hint'))}</div><ul class="mini-list">${m.map(r =>
        `<li><span class="t">${flagImg(r.country)}${esc(r.name)} <span class="tg-why">${esc(r.domain)}</span></span><span class="w">${r.queries}</span></li>`).join('')}</ul></details>` : ''}</div>`;
  }

  /** Contrôle d'entrée des événements (v0.24) : chiffres et derniers refus, rétablissement en mode analyste. */
  function triageSection() {
    const T = D && D.triage; if (!T || !T.last) return '';
    const fmt = c => Object.entries(c || {}).sort((a, b) => b[1] - a[1]).map(([k, n]) => `${n.toLocaleString(state.lang)} ${esc((t('tg_st')[k]) || k)}`).join(' · ');
    const nNew = Object.values(T.last.new || {}).reduce((a, b) => a + b, 0);
    const rec = (T.recent || []).slice(0, 40);
    return `<div class="d-sec triage"><h3>${icon('shield-check', 14)} ${esc(t('tg_title'))}</h3><div class="hint">${esc(t('tg_hint'))}</div>
      <ul class="mini-list tg-counts">
        <li><span class="t">${esc(t('tg_last'))} · ${esc(t('tg_new', nNew))}</span><span class="w">${fmt(T.last.new) || '—'}</span></li>
        <li><span class="t">${esc(t('tg_today'))}</span><span class="w">${fmt(T.today) || '—'}</span></li>
        <li><span class="t">${esc(t('tg_mem'))}</span><span class="w">${fmt(T.last.all) || '—'}</span></li></ul>
      ${(T.alarms || []).length ? `<ul class="mini-list tg-alarms">${[...new Set(T.alarms)].map(a => `<li>${icon('triangle-alert', 13)} ${esc(a)}</li>`).join('')}</ul>` : ''}
      ${rec.length ? `<details class="tg-recent"><summary>${esc(t('tg_recent', rec.length))}</summary>${state.analyst ? `<div class="hint">${esc(t('tg_an_hint'))}</div>` : ''}<ul class="mini-list">${rec.map(r =>
        `<li><span class="t"><a href="${esc(r.url || '#')}" target="_blank" rel="noopener">${esc(r.title || r.id)}</a><br><span class="tg-why">${esc(r.source || '')}${r.country ? ' · ' + esc(countryName(r.country) || r.country) : ''} · ${esc((t('tg_st')[r.status]) || r.status)}${r.reason ? ' : ' + esc(r.reason) : ''} · ${esc(ago(r.date))}</span></span>${state.analyst ? (LOCAL_V[r.id]
          ? `<span class="w tg-ok">${icon('check', 12)} ${esc(t('tg_restored'))}</span>` : `<button class="btn small" data-tg-restore="${esc(r.id)}">${esc(t('tg_restore'))}</button>`) : ''}</li>`).join('')}</ul></details>` : ''}</div>`;
  }

  function openHealth() {
    const swLabel = w => `${esc((t('sw_st') || {})[w.state] || w.state)}${w.days && w.state !== 'never' ? ' ' + esc(t('sw_days', w.days)) : ''}`;
    const SW = (D && D.sources_watch) || [];
    const swSec = SW.length ? `<div class="d-sec" id="sources-watch"><h3>${icon('triangle-alert', 14)} ${esc(t('sw_title'))} (${SW.length})</h3><div class="hint">${esc(t('sw_hint'))}</div>
      <ul class="mini-list">${SW.slice(0, 40).map(w => `<li><span class="t"><strong>${esc(w.name || w.id)}</strong> · ${swLabel(w)}<br><span class="tg-why">${esc(w.reason || '')}</span></span></li>`).join('')}</ul></div>` : '';
    const rows = STATUS.map(s => `<li><span class="dot" style="background:${s.paused ? 'var(--muted)' : s.watch && s.ok ? 'var(--sev3)' : s.ok ? 'var(--risk1)' : 'var(--sev4)'}"></span>
      <span><strong>${esc(s.name)}</strong> <span style="color:var(--muted)">· ${esc(s.license || '')}</span>${(s.robots_exempt || []).length ? ` <span class="tg-why" title="${esc(t('robots_exempt_hint'))}">${esc(t('robots_exempt'))}</span>` : ''}<br>
      <span style="color:var(--muted)">${s.paused ? t('paused') : s.ok ? `${s.count} ${t('items')}` : esc(s.error || t('error'))}${s.last_success ? ` · ${t('last_success')} ${esc(ago(s.last_success))}` : ''}${s.watch ? ` · <strong>${swLabel(s.watch)}</strong>` : ''}</span></span></li>`).join('');
    openDrawer(`<div class="d-head"><h2 class="d-title">${t('source_status')}</h2>
      <div class="hint">${t('updated')} ${esc(fmtDate(D.generated))} · v${esc(D.version)}</div>
      ${D.coverage ? `<p class="hint" style="margin-top:8px">${t('cov_breakdown', D.coverage)}</p>` : ''}
      <button class="btn small" id="toggle-analyst">${icon('clipboard-check', 13)}${esc(t('an_menu'))}${state.analyst ? ' ✓' : ''}</button></div>
      ${swSec}
      ${(D.source_quality || []).length ? `<div class="d-sec"><h3>${esc(t('sq_title'))}</h3><div class="hint">${esc(t('sq_hint'))}</div><ul class="mini-list">${D.source_quality.slice(0, 15).map(r =>
        { const adj = r.adjust || (r.weight != null && r.weight <= 0.5 ? 1 : r.weight > 1 ? -1 : 0);
          const parts = [r.n ? t('sq_row', r.n, Math.round(r.corr_rate * 100), Math.round(r.contra_rate * 100)) : '', r.decisions ? t('sq_dec', r.decisions, Math.round(r.false_rate * 100)) : '',
            r.weight != null && r.weight !== 1 ? `${t('sq_w')} ${String(r.weight).replace('.', state.lang === 'en' ? '.' : ',')}` : ''].filter(Boolean);
          return `<li><span class="t">${esc(r.source)}</span><span class="w">${esc(parts.join(' · '))}${adj ? (adj > 0 ? ' ↓' : ' ↑') : ''}</span></li>`; }).join('')}</ul></div>` : ''}
      ${triageSection()}
      ${outletsSection()}
      <div class="d-sec"><ul class="mini-list" style="gap:10px">${rows}</ul></div>
      ${(list => list.length ? `<div class="d-sec"><h3>${t('cov_title')}</h3><div class="hint">${t('cov_hint')}</div><ul class="mini-list">${list.map(([iso, c]) => `<li data-country="${iso}"><span class="t">${flagImg(iso)}${esc(countryName(iso) || iso)}</span><span class="w">${c.live} / ${Math.round(c.base)} ${t('per_month')}</span></li>`).join('')}</ul></div>` : '')(
        Object.entries(coverageMap()).filter(([, c]) => c.level !== 'good').sort((a, b) => a[1].ratio - b[1].ratio).slice(0, 25))}`, 'health');
  }

  /* ------------------------------------------------------------------ analyses */
  const charts = [];
  function closeAnalytics() {
    if (!state.analytics) return;
    state.analytics = false; $('#analytics').hidden = true; $('#btn-analytics').classList.remove('on');
    charts.splice(0).forEach(c => c.destroy());
  }
  // sélection multiple de catégories : « g:security » (tout un groupe) ou « c:terrorism » (une catégorie)
  const matchSel = (sel, e) => { const [k, v] = sel.split(':'); return k === 'g' ? cat(e.category).group === v : e.category === v; };
  const selLabel = sel => { const [k, v] = sel.split(':'); return k === 'g' ? ((TAX.groups[v] || {})[state.lang] || v) : catLabel(v); };
  function analyticsFilter(e) {
    if (!inWindow(e)) return false;
    if (!state.aAuto && isAuto(e)) return false;
    if (state.aCountry && e.country !== state.aCountry) return false;
    if (state.aGroups.length && !state.aGroups.some(sel => matchSel(sel, e))) return false;
    if (e.severity < state.aSev) return false;
    if (state.aSource && e.source !== state.aSource) return false;
    return true;
  }
  function renderAnalytics() {
    const el = $('#analytics');
    const [h0] = windowBounds();
    if (HIDX && h0 <= HIST_UNTIL && Object.keys(HIDX.years || {}).some(y => !histYears.has(y) && +y >= (isFinite(h0) ? new Date(h0).getUTCFullYear() : 0))) {
      ensureHistory(() => { if (state.analytics) renderAnalytics(); });
      return;
    }
    charts.splice(0).forEach(c => c.destroy());
    const pool = analyticsPool();
    const win = pool.filter(analyticsFilter);
    const inPeriod = pool.filter(inWindow);
    const countries = [...new Set(inPeriod.map(e => e.country).filter(Boolean))].sort((a, b) => countryName(a).localeCompare(countryName(b)));
    const sources = [...new Set(inPeriod.map(e => e.source))].sort();
    const selOn = v => state.aGroups.includes(v) ? ' checked' : '';
    const grpOpts = Object.entries(TAX.groups).map(([g, gl]) => `<div class="ms-grp"><label class="ms-g"><input type="checkbox" value="g:${g}"${selOn('g:' + g)}><i style="background:${GROUP_COLORS[g] || '#888'}"></i>${esc(gl[state.lang])} — ${t('all')}</label>${
      Object.entries(TAX.categories).filter(([, c]) => c.group === g).map(([k]) => `<label><input type="checkbox" value="c:${k}"${selOn('c:' + k)}>${esc(catLabel(k))}</label>`).join('')}</div>`).join('');
    const grpLbl = !state.aGroups.length ? t('all') : state.aGroups.slice(0, 2).map(selLabel).join(', ') + (state.aGroups.length > 2 ? ` +${state.aGroups.length - 2}` : '');
    const rC = state.aCountry ? RISK[state.aCountry] : null;
    const kpis = [
      [t('k_events'), win.length], [t('k_critical'), win.filter(e => e.severity >= 3).length],
      state.aCountry ? [t('risk_level'), rC ? `${rC.level} · ${riskLabel(rC.level)}` : '—'] : [t('k_countries'), Object.values(RISK).filter(r => r.level >= 4).length],
      [t('k_multi'), win.filter(e => (e.tags || []).includes('multi-source')).length], [t('k_auto'), win.length ? Math.round(100 * win.filter(isAuto).length / win.length) + ' %' : '—']
    ];
    el.innerHTML = `<div class="a-head"><div><h2>${t('a_title')}${state.aCountry ? ' — ' + esc(countryName(state.aCountry)) : ''}</h2><div class="hint">${esc(t('a_period', periodLabel()))}${HIDX && h0 <= HIST_UNTIL ? ' · ' + esc(t('hist_note', HIDX.from, HIDX.until)) : ''}</div></div>
      <button class="icon-btn" id="a-close" aria-label="${t('close')}">${icon('x')}</button></div>
      <div class="a-filters">
        <label>${t('country')}<select id="af-country"><option value="">${t('all_countries')}</option>${countries.map(c => `<option value="${c}">${esc(countryName(c))}</option>`).join('')}</select></label>
        <div class="ms-wrap"><span class="ms-lab">${t('risk_cat')}</span><button type="button" class="ms-btn" id="af-group-btn" aria-expanded="${!!state.aGroupOpen}">${esc(grpLbl)}${icon('chevron-down', 14)}</button>
          <div class="ms-pop" id="af-group-pop"${state.aGroupOpen ? '' : ' hidden'}><div class="ms-head"><span>${esc(t('ms_hint'))}</span><button type="button" class="btn small" id="af-group-clear">${esc(t('ms_clear'))}</button></div>${grpOpts}</div></div>
        <label>${t('min_sev')}<select id="af-sev">${[1, 2, 3, 4].map(v => `<option value="${v}">${v === 1 ? t('all') : '≥ ' + esc(sevLabel(v))}</option>`).join('')}</select></label>
        <label>${t('source_lbl')}<select id="af-source"><option value="">${t('all')}</option>${sources.map(x => `<option>${esc(x)}</option>`).join('')}</select></label>
        <label class="switch"><input type="checkbox" id="af-auto"${state.aAuto ? ' checked' : ''}><span>${t('incl_auto')}</span></label>
        ${state.aCountry ? `<a class="btn small" href="report.html#${state.aCountry}" target="_blank" rel="noopener">${icon('file-text')}${t('country_report')}</a>` : ''}
      </div>
      <div class="kpis">${kpis.map(([l, v]) => `<div class="kpi"><div class="n">${esc(v)}</div><div class="l">${esc(l)}</div></div>`).join('')}</div>
      <div class="a-grid">
        <div class="a-card wide"><h3>${t('c_daily')}</h3><div class="cv"><canvas id="ch-daily"></canvas></div></div>
        <div class="a-card"><h3>${t('c_cats')}</h3><div class="cv"><canvas id="ch-cats"></canvas></div></div>
        <div class="a-card"><h3>${state.aCountry ? t('c_places') : t('c_top')}</h3><div class="cv"><canvas id="ch-top"></canvas></div></div>
        <div class="a-card"><h3>${t('c_sev')}</h3><div class="cv"><canvas id="ch-sev"></canvas></div></div>
        <div class="a-card"><h3>${t('c_src')}</h3><div class="cv"><canvas id="ch-src"></canvas></div></div>
        ${state.aCountry ? '' : `<div class="a-card"><h3>${t('c_risk')}</h3><div class="cv"><canvas id="ch-risk"></canvas></div></div>`}
      </div>`;
    $('#af-country').value = state.aCountry; $('#af-sev').value = String(state.aSev); $('#af-source').value = state.aSource;
    el.hidden = false;
    if (!window.Chart) return;
    const ink = cssVar('--ink-2'), grid = cssVar('--line');
    Chart.defaults.font.family = cssVar('--font') || 'system-ui';
    Chart.defaults.color = ink;
    const base = { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { boxWidth: 10, boxHeight: 10 } } } };
    const axes = { x: { grid: { color: grid } }, y: { grid: { color: grid }, beginAtZero: true, ticks: { precision: 0 } } };
    // série temporelle calculée sur la période choisie (par jour, ou par semaine au-delà de 120 jours)
    let [a0, a1] = windowBounds();
    a1 = Math.min(a1, Date.now());
    if (!isFinite(a0)) a0 = win.length ? win.reduce((m, e) => Math.min(m, e._t), Infinity) : a1 - 30 * 864e5;
    const span = a1 - a0;
    const step = span > 730 * 864e5 ? 30.44 * 864e5 : span > 120 * 864e5 ? 7 * 864e5 : 864e5;
    const nb = Math.max(1, Math.ceil(span / step));
    const lfmt = step > 20 * 864e5 ? { month: 'short', year: '2-digit' } : span > 365 * 864e5 ? { day: 'numeric', month: 'short', year: '2-digit' } : { day: 'numeric', month: 'short' };
    const labels = Array.from({ length: nb }, (_, i) => new Date(a0 + i * step).toLocaleDateString(state.lang, lfmt));
    const series = {};
    Object.keys(GROUP_COLORS).forEach(g => { series[g] = new Array(nb).fill(0); });
    win.forEach(e => { const i = Math.min(nb - 1, Math.floor((e._t - a0) / step)); if (i >= 0) series[cat(e.category).group][i]++; });
    // plusieurs catégories choisies : une courbe par sélection, superposées (non empilées) pour comparer
    const overlay = state.aGroups.length > 0;
    const OVL = ['#2F5D62', '#C8452C', '#B8862F', '#6F9F98', '#7A4E6E', '#C66A28', '#4E5D7A', '#6E7F3A', '#5E5A52', '#A8556A'];   // v0.151 : charte
    const datasets = overlay ? state.aGroups.map((sel, i) => {
      const v = new Array(nb).fill(0);
      win.forEach(e => { if (!matchSel(sel, e)) return; const k = Math.min(nb - 1, Math.floor((e._t - a0) / step)); if (k >= 0) v[k]++; });
      const col = sel.startsWith('g:') ? (GROUP_COLORS[sel.slice(2)] || OVL[i % OVL.length]) : OVL[i % OVL.length];
      return { label: selLabel(sel), data: v, borderColor: col, backgroundColor: col + '22', fill: state.aGroups.length === 1, tension: 0.3, pointRadius: 0, borderWidth: 2 };
    }) : Object.entries(series).filter(([, v]) => v.some(Boolean)).map(([g, v]) => ({
      label: (TAX.groups[g] || {})[state.lang] || g, data: v, borderColor: GROUP_COLORS[g], backgroundColor: GROUP_COLORS[g] + '55', fill: true, tension: 0.3, pointRadius: 0, borderWidth: 1.5 }));
    charts.push(new Chart($('#ch-daily'), { type: 'line', data: { labels, datasets },
      options: { ...base, interaction: { mode: 'index', intersect: false }, scales: { x: { ...axes.x, ticks: { maxTicksLimit: 12 } }, y: { ...axes.y, stacked: !overlay } } } }));
    const count = f => { const o = {}; win.forEach(e => { const k = f(e); if (k) o[k] = (o[k] || 0) + 1; }); return Object.entries(o).sort((a, b) => b[1] - a[1]); };
    const cats = count(e => e.category);
    charts.push(new Chart($('#ch-cats'), { type: 'doughnut', data: { labels: cats.map(([c]) => catLabel(c)), datasets: [{
      data: cats.map(([, n]) => n), backgroundColor: cats.map(([c], i) => shade(GROUP_COLORS[cat(c).group] || '#888', i)), borderColor: cssVar('--surface'), borderWidth: 2 }] },
      options: { ...base, cutout: '62%', plugins: { legend: { position: 'right', labels: { boxWidth: 10, boxHeight: 10 } } } } }));
    const top = (state.aCountry ? count(e => e.place) : count(e => e.country)).slice(0, 10);
    charts.push(new Chart($('#ch-top'), { type: 'bar', data: { labels: top.map(([i]) => state.aCountry ? i : (countryName(i) || i)), datasets: [{ label: t('incidents'), data: top.map(([, n]) => n),
      backgroundColor: top.map(([i]) => state.aCountry ? cssVar('--accent') : riskColor((RISK[i] || {}).level || 0)), borderRadius: 4 }] },
      options: { ...base, indexAxis: 'y', plugins: { legend: { display: false } }, scales: { x: axes.y, y: { grid: { display: false } } } } }));
    charts.push(new Chart($('#ch-sev'), { type: 'bar', data: { labels: [1, 2, 3, 4].map(sevLabel), datasets: [{ data: [1, 2, 3, 4].map(v => win.filter(e => e.severity === v).length),
      backgroundColor: [1, 2, 3, 4].map(sevColor), borderRadius: 4 }] }, options: { ...base, plugins: { legend: { display: false } }, scales: axes } }));
    const srcs = count(e => e.source);
    charts.push(new Chart($('#ch-src'), { type: 'bar', data: { labels: srcs.map(([x]) => x), datasets: [{ data: srcs.map(([, n]) => n), backgroundColor: cssVar('--accent'), borderRadius: 4 }] },
      options: { ...base, indexAxis: 'y', plugins: { legend: { display: false } }, scales: { x: axes.y, y: { grid: { display: false } } } } }));
    if (!state.aCountry) charts.push(new Chart($('#ch-risk'), { type: 'bar', data: { labels: [1, 2, 3, 4, 5].map(riskLabel), datasets: [{ data: [1, 2, 3, 4, 5].map(l => Object.values(RISK).filter(r => r.level === l).length),
      backgroundColor: [1, 2, 3, 4, 5].map(riskColor), borderRadius: 4 }] }, options: { ...base, plugins: { legend: { display: false } }, scales: axes } }));
  }
  function shade(hex, i) {
    const n = parseInt(hex.slice(1), 16); const f = 1 - (i % 4) * 0.16;
    const r = Math.round(((n >> 16) & 255) * f), g = Math.round(((n >> 8) & 255) * f), b = Math.round((n & 255) * f);
    return `rgb(${r},${g},${b})`;
  }

  /* v0.98 (plan P0 n° 20, flux ouverts adaptés à un outil interne) : la liste filtrée ou la semaine d'un pays en CSV
     (tableur), JSON (outils, IA) ou RSS (lecteur de flux). Construit dans le navigateur à partir des fiches déjà
     chargées : rien de plus n'est publié, les données restent derrière le compte. */
  const EXP_COLS = ['date_utc', 'titre', 'categorie', 'gravite', 'pays', 'lieu', 'lat', 'lon', 'cote', 'verification', 'detection_auto', 'sources', 'lien'];
  function expRow(e) {
    return { date_utc: new Date(e.date).toISOString(), titre: (state.lang === 'fr' ? e.title_fr : e.title_en) || e.title, categorie: catLabel(e.category),
      gravite: e.severity, pays: e.country || '', lieu: e.place || '', lat: e.lat, lon: e.lon, cote: e.admiralty || '',
      verification: (e.verified && e.verified.status) || '', detection_auto: isAuto(e) ? 'oui' : 'non', sources: sourceLabel(e), lien: e.url || '' };
  }
  function exportEvents(list, fmt, name) {
    if (!list.length) { toast(t('exp_none')); return; }
    const rows = list.map(expRow);
    let body, type;
    if (fmt === 'csv') {
      const q = String.fromCharCode(34), cell = v => { const x = v == null ? '' : String(v); return [q, ';', '\n'].some(c => x.includes(c)) ? q + x.split(q).join(q + q) + q : x; };
      body = '\uFEFF' + [EXP_COLS.join(';'), ...rows.map(r => EXP_COLS.map(k => cell(r[k])).join(';'))].join('\r\n'); type = 'text/csv;charset=utf-8';
    } else if (fmt === 'json') {
      body = JSON.stringify({ source: 'Angor Intelligence', generated: new Date().toISOString(), filter: name, items: rows }, null, 1); type = 'application/json';
    } else {
      const x = v => String(v == null ? '' : v).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' }[c]));
      body = `<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>${x('Angor Intelligence – ' + name)}</title><link>${x(location.origin + location.pathname)}</link>` +
        `<description>${x(t('exp_title'))}</description><lastBuildDate>${new Date().toUTCString()}</lastBuildDate>` +
        rows.map(r => `<item><title>${x(`[${r.gravite}/4] ${r.titre}`)}</title><link>${x(r.lien)}</link><guid isPermaLink="false">${x(r.lien || r.titre)}</guid>` +
          `<pubDate>${new Date(r.date_utc).toUTCString()}</pubDate><category>${x(r.categorie)}</category>` +
          `<description>${x([r.lieu, r.pays, r.cote && 'cote ' + r.cote, r.sources].filter(Boolean).join(' · '))}</description></item>`).join('') + '</channel></rss>';
      type = 'application/rss+xml';
    }
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([body], { type }));
    a.download = `angor-${String(name).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}-${new Date().toISOString().slice(0, 10)}.${fmt === 'rss' ? 'xml' : fmt}`;
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    toast(t('exp_done', rows.length));
  }
  const expButtons = attr => ['csv', 'json', 'rss'].map(f => `<button class="btn small ghost" ${attr}="${f}">${f.toUpperCase()}</button>`).join('');

  /* ------------------------------------------------------------------ export PDF de la liste */
  function exportList() {
    const list = sorted(visible());
    const cats = state.cats.size < Object.keys(TAX.categories).length ? [...state.cats].map(catLabel).join(', ') : t('all');
    const sevs = [1, 2, 3, 4].filter(s => state.sev[s]).map(sevLabel).join(', ');
    $('#print-area').innerHTML = `<header class="p-head"><div class="p-brand">${esc((D && D.settings && D.settings.product_name) || 'Angor Intelligence')}</div>
      <h1>${t('print_title')} — ${esc(periodLabel())}</h1>
      <div class="p-meta">${t('print_generated')} ${esc(fmtDate(new Date().toISOString()))} · ${t('n_alerts', list.length)} · ${t('print_filters')} : ${esc(cats)} / ${esc(sevs)}${state.hideAuto ? ' / ' + esc(t('hide_auto')) : ''}</div></header>
      <table class="p-table"><thead><tr><th>${t('legend_sev')}</th><th>${t('date')}</th><th>${t('description')}</th><th>${t('place')}</th><th>${t('sources')}</th></tr></thead><tbody>
      ${list.map(e => `<tr><td><span class="p-sev" style="background:${sevColor(e.severity)}"></span>${esc(sevLabel(e.severity))}</td><td>${esc(fmtUTC(e.date))}</td>
        <td><strong>${esc(e.title)}</strong>${describe(e) ? `<br>${esc(describe(e))}` : ''}<br><em>${esc(catLabel(e.category))}${isAuto(e) ? ' · auto' : ''}</em></td>
        <td>${esc(e.place || '')}${e.country ? `<br>${esc(countryName(e.country))}` : ''}</td><td>${esc(sourceLabel(e))}<br><span class="p-url">${esc(shortUrl(e.url || ''))}</span></td></tr>`).join('')}
      </tbody></table>`;
    document.body.classList.add('printing');
    setTimeout(() => { window.print(); setTimeout(() => document.body.classList.remove('printing'), 500); }, 50);
  }

  /* ------------------------------------------------------------------ recherche */
  /* Recherche unique : pays, villes, incidents, rapports, vos sites. */
  /* Palette Ctrl+K (v0.81, P0 n° 8 ; idée reprise de World Monitor, aucun code repris) : la recherche trouve aussi les
     onglets, les actions, les crises en cours et les points chauds ; flèches haut et bas, Entrée ; Ctrl+K, Cmd+K ou « / »
     l'ouvrent de partout, vide = accès rapide. */
  const paletteTabs = () => Object.values(SPACES).flat().map(k => ({ k, label: k === 'analytics' ? t('analytics') : t('tab_' + k) }));
  const PALETTE_ACTS = [['buddy', 'message-circle'], ['reliable', 'shield-check'], ['theme', 'moon'], ['lang', 'globe'], ['refresh', 'refresh-cw'], ['help', 'circle-help']];
  function runSearch(q) {
    const box = $('#search-results');
    const n = norm(q || '').trim();
    const head = k => `<div class="sr-h">${esc(t(k))}</div>`;
    const tabBtn = x => `<button data-tab-go="${x.k}">${icon(TAB_ICON[x.k] || 'layout-list', 14)}${esc(x.label)}<span class="kind">${esc(t('sr_tabs'))}</span></button>`;
    const actBtn = ([k, ic]) => `<button data-act="${k}">${icon(ic, 14)}${esc(t('act_' + k))}<span class="kind">${esc(t('sr_actions'))}</span></button>`;
    if (n.length < 2) {
      if (!box.dataset.palette) { box.hidden = true; return; }
      const hot = HOT.slice(0, 3).map(h => `<button data-country="${h.iso}">${icon('flame', 14)}${flagImg(h.iso)}${esc(countryName(h.iso) || h.iso)}<span class="kind">${esc(t('sr_hot'))}</span></button>`);
      box.innerHTML = head('sr_quick') + paletteTabs().slice(0, 6).map(tabBtn).join('') + PALETTE_ACTS.slice(0, 3).map(actBtn).join('') + (hot.length ? head('sr_hot') + hot.join('') : '');
      box.hidden = false; markSearch(0); return;
    }
    const has = txt => norm(txt || '').includes(n);
    const cs = COUNTRIES.features.map(f => f.properties).filter(p => has(p.name_fr) || has(p.name_en) || (p.iso2 || '').toLowerCase() === n).slice(0, 4)
      .map(p => `<button data-country="${p.iso2}">${RISK[p.iso2] ? `<span class="pill" style="background:${riskColor(RISK[p.iso2].level)}">${RISK[p.iso2].level}</span>` : ''}${flagImg(p.iso2)}${esc(p['name_' + state.lang])}<span class="kind">${t('country')}</span></button>`);
    const sites = allSites().concat(allCorridors()).filter(x => has(x.name)).slice(0, 3)
      .map(x => `<button data-site-key="${esc(x.key)}">${icon(x.kind === 'corridor' ? 'route' : 'building-2', 14)}${esc(x.name)}<span class="kind">${esc(t('sr_sites'))}</span></button>`);
    const cities = (n.length >= 3 ? CITY_INDEX.filter(c => c.key.startsWith(n)).slice(0, 4) : [])
      .map(c => `<button data-city="${c.lat},${c.lon}">${flagImg(c.iso)}${esc(c.name)}<span class="kind">${esc(countryName(c.iso) || c.iso)}</span></button>`);
    const es = EVENTS.filter(e => !e._false && (has(e.title) || has(e.place) || has(e.headline) || has(e.title_fr) || has(e.title_en)))
      .sort((a, b) => b._t - a._t).slice(0, 6)
      .map(e => `<button data-event="${esc(e.id)}"><span class="pill" style="background:${sevColor(e.severity)}">${e.severity}</span>${ttl(e)}<span class="kind">${esc(when(e))}</span></button>`);
    const rs = ((window.VS_REPORTS || {}).items || []).filter(r => has(r.t) || has((repOrg(r) || {}).n) || (r.c || []).some(c => has(countryName(c)))).slice(0, 4)
      .map(r => `<button data-report-url="${esc(r.u)}">${icon('book-open-text', 14)}${trHtml(r.t, r.l)}<span class="kind">${esc(repOrg(r).n)}</span></button>`);
    const tabs = paletteTabs().filter(x => has(x.label)).slice(0, 4).map(tabBtn);
    const acts = PALETTE_ACTS.filter(([k]) => has(t('act_' + k))).slice(0, 3).map(actBtn);
    const crs = CRISES.filter(c => has(crisisTitle(c)) || has(countryName(c.country))).slice(0, 3)
      .map(c => `<button data-crisis-go="${esc(c.id)}">${icon('activity', 14)}${flagImg(c.country)}${esc(crisisTitle(c))}<span class="kind">${esc(t('sr_crises'))}</span></button>`);
    const blocks = [[cs, 'sr_countries'], [tabs, 'sr_tabs'], [acts, 'sr_actions'], [crs, 'sr_crises'], [sites, 'sr_sites'], [cities, 'sr_cities'], [es, 'sr_events'], [rs, 'sr_reports']].filter(([l]) => l.length);
    box.innerHTML = blocks.map(([l, k]) => head(k) + l.join('')).join('') || `<div class="empty">—</div>`;
    box.hidden = false; markSearch(0);
  }
  function markSearch(i) {
    const bs = $$('#search-results button'); if (!bs.length) return;
    const k = (i + bs.length) % bs.length;
    bs.forEach((b, j) => b.classList.toggle('kb', j === k));
    $('#search-results').dataset.sel = k;
    if (i !== 0) bs.at(k).scrollIntoView({ block: 'nearest' });
  }
  function openPalette() {
    const input = $('#search-input'); if (!input) return;
    prepareSearch(); $('#search-results').dataset.palette = '1'; input.focus(); input.select(); runSearch(input.value);
  }
  function prepareSearch() {  // villes et rapports chargés au premier usage de la recherche
    if (!CITY_INDEX.length) ensureBuddyData().then(() => { const i = $('#search-input'); if (i.value) runSearch(i.value); });
    if (!window.VS_REPORTS && !ensureReports.failed) ensureReports(() => { const i = $('#search-input'); if (i.value) runSearch(i.value); });
  }

  /* ------------------------------------------------------------------ interactions */
  let markPeriod = null;
  function applyI18n() {
    document.documentElement.lang = state.lang;
    $$('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
    $$('[data-i18n-placeholder]').forEach(el => { el.placeholder = t(el.dataset.i18nPlaceholder); });
    $('#btn-lang').textContent = state.lang === 'fr' ? 'EN' : 'FR';
    $$('#period-menu button[data-h]').forEach(b => { b.innerHTML = `<span>${esc(t('period_long')[b.dataset.h])}</span><span class="pm-short">${esc(t('period_lbl')[b.dataset.h])}</span>`; });
    if (typeof markPeriod === 'function') markPeriod();
    $$('#ag-range option').forEach(o => { o.textContent = t('ag_range')[o.value]; });
    if ($('#btn-help')) { $('#btn-help').setAttribute('title', t('help')); $('#btn-help').setAttribute('aria-label', t('help')); $('#btn-help').setAttribute('href', helpPage()); }
  }
  function applyTheme(animate) {
    if (animate) { document.documentElement.classList.add('theme-anim'); setTimeout(() => document.documentElement.classList.remove('theme-anim'), 450); }   // v0.152 : fondu
    document.documentElement.dataset.theme = state.theme;
    Object.keys(SEVC).forEach(k => delete SEVC[k]);
    $('#btn-theme').innerHTML = icon(state.theme === 'dark' ? 'sun-medium' : 'moon');
    setBasemap();
    riskLayer.setStyle(f => countryStyle(f.properties.iso2));
  }
  function persist() {
    if (GUEST.on) { store.set('vs-lang', state.lang); store.set('vs-theme', state.theme); return; }
    store.set('vs-hours', state.hours); store.set('vs-sev', state.sev); store.set('vs-cats', [...state.cats]);
    store.set('vs-hideauto', state.hideAuto); store.set('vs-reliable', state.reliable); store.set('vs-lang', state.lang); store.set('vs-theme', state.theme); store.set('vs-basemap', state.basemap); store.set('vs-clayer', state.countryLayer);
    store.set('vs-watch', [...state.watch]);
  }
  /* Analyses sur plusieurs années : lignes compactes de la base historique (jusqu'à la veille de sa création) */
  function ensureHistory(done) {
    const [a0] = windowBounds();
    if (!HIDX || a0 > HIST_UNTIL) return done();
    const y0 = isFinite(a0) ? new Date(a0).getUTCFullYear() : 0;
    const need = Object.keys(HIDX.years || {}).filter(y => +y >= y0 && !histYears.has(y));
    if (!need.length) return done();
    toast(t('loading_hist'), 0);
    let left = need.length;
    need.forEach(y => {
      const sc = document.createElement('script');
      sc.src = `data/history/stats-${y}.js`;
      sc.onload = sc.onerror = () => {
        histYears.add(y);
        const d = (window.VS_HIST || {})[y];
        if (d) {
          d.rows.forEach(r => HIST.push({ _t: r[0] * 864e5 + 432e5, country: r[1] || null, category: HIDX.cats[r[2]], severity: r[3],
            source: HIDX.srcs[r[4]], tags: HTAGS[r[5] & 3], confidence: r[5] & 2 ? 'high' : r[5] & 4 ? 'low' : 'medium', place: d.places[r[6]] || '', hist: true }));
          delete window.VS_HIST[y];
        }
        if (--left === 0) { $('#toast').hidden = true; done(); }
      };
      document.head.appendChild(sc);
    });
  }
  /** Données des analyses : base historique jusqu'à sa date de fin, puis la veille en direct. */
  function analyticsPool() {
    const live = EVENTS.filter(e => !e.hist && e._t > HIST_UNTIL);
    return HIST.length ? HIST.concat(live) : live;
  }
  function ensureOlder(done) {
    if (!olderPending()) return done();
    olderWait.push(done);
    if (olderStep === 'loading') return;
    olderStep = 'loading'; toast(t('loading_archive'), 0);
    loadScript('data/data_older.js').then(() => {
      const list = window.VS_DATA_OLDER;
      if (Array.isArray(list)) {
        const known = new Set(EVENTS.map(e => e.id));
        list.forEach(e => { if (!known.has(e.id)) EVENTS.push(e); });
        window.VS_DATA_OLDER = null; olderStep = 'done'; computeProximity();
      } else olderStep = 'todo';   // fichier absent ou hors ligne : on réessaiera au prochain besoin
      $('#toast').hidden = true;
      olderWait.splice(0).forEach(f => f());
    });
  }
  const ensureOlderP = () => new Promise(r => ensureOlder(r));
  /* Historique au-delà de 30 jours : archives mensuelles chargées seulement si la période l'exige */
  const loadedMonths = new Set();
  function ensureArchives(done) {
    const [a] = windowBounds();
    if (olderPending() && a < OLDER_UNTIL) return ensureOlder(() => ensureArchives(done));
    const inWin = m => Date.parse(m + '-01T00:00:00Z') + 31 * 864e5 >= a;
    const need = Object.keys((D && D.archives) || {}).filter(m => !loadedMonths.has(m) && inWin(m)).map(m => ['a', m])
      .concat(Object.keys((HIDX && HIDX.map_months) || {}).filter(m => !loadedMonths.has('h' + m) && inWin(m)).map(m => ['h', m]));
    if (!need.length) return done();
    toast(t('loading_archive'), 0);
    let left = need.length;
    need.forEach(([kind, m]) => {
      loadScript(kind === 'a' ? `data/archive/${m}.js` : `data/history/map/${m}.js`).then(() => {
        loadedMonths.add(kind === 'a' ? m : 'h' + m);
        const known = new Set(EVENTS.map(e => e.id));
        const list = kind === 'a' ? (window.VS_ARCHIVE || {})[m] : (window.VS_HMAP || {})[m];
        (list || []).forEach(e => { if (!known.has(e.id)) { if (kind === 'h') e.hist = true; EVENTS.push(e); } });
        if (kind === 'h' && window.VS_HMAP) delete window.VS_HMAP[m];
        if (--left === 0) { computeProximity(); $('#toast').hidden = true; done(); }
      });
    });
  }
  function refresh() { persist(); state.limit = 60; ensureArchives(renderAll); }

  function bind() {
    bindBrief();
    $('#search .search-ico').innerHTML = icon('search');
    $('#drawer-close').innerHTML = icon('x');
    $('#btn-panel').innerHTML = icon('list');
    $('#basemap').value = state.basemap;
    markPeriod = () => {
      $$('#period-menu button[data-h]').forEach(x => x.setAttribute('aria-selected', String(!state.range && String(state.hours) === x.dataset.h)));
      $('#btn-range').setAttribute('aria-selected', String(!!state.range));
      $('#btn-range').innerHTML = icon('calendar', 15) + `<span>${esc(state.range ? periodLabel() : t('range_custom'))}</span>`;
      $('#period-btn').innerHTML = icon('clock', 15) + `<span class="pb-l">${esc(state.range ? periodLabel() : t('period_long')[state.hours] || periodLabel())}</span><span class="pb-s">${esc(state.range ? periodLabel() : periodLabel())}</span>` + icon('chevron-down', 14);
    };
    const periodMenu = open => {
      const m = $('#period-menu'); m.hidden = !open; $('#period-btn').setAttribute('aria-expanded', String(open));
      if (!open) return;
      $('#range-pop').hidden = true;
      const cur = m.querySelector('[aria-selected="true"]'); if (cur) cur.focus();
    };
    $('#period-btn').addEventListener('click', ev => { ev.stopPropagation(); periodMenu($('#period-menu').hidden); });
    $$('#period-menu button[data-h]').forEach(b => b.addEventListener('click', () => {
      state.hours = b.dataset.h === 'all' ? 'all' : +b.dataset.h; state.range = null; $('#range-pop').hidden = true; periodMenu(false); markPeriod(); refresh();
    }));
    $('#btn-range').addEventListener('click', ev => { ev.stopPropagation(); periodMenu(false); $('#range-pop').hidden = false; const f = $('#range-from'); if (f) f.focus(); });
    $('#period-menu').addEventListener('keydown', ev => {
      const items = $$('#period-menu button'); const i = items.indexOf(document.activeElement);
      if (ev.key === 'ArrowDown') { ev.preventDefault(); items[(i + 1) % items.length].focus(); }
      else if (ev.key === 'ArrowUp') { ev.preventDefault(); items[(i - 1 + items.length) % items.length].focus(); }
      else if (ev.key === 'Escape') { periodMenu(false); $('#period-btn').focus(); }
    });
    document.addEventListener('click', ev => {
      if (!ev.target.closest('#period-menu') && !ev.target.closest('#period-btn')) periodMenu(false);
      if (!ev.target.closest('#range-pop') && !ev.target.closest('#btn-range') && !ev.target.closest('#period-btn')) $('#range-pop').hidden = true;
    });
    $('#range-pop').addEventListener('submit', ev => {
      ev.preventDefault();
      const parse = v => { v = v.trim(); const m = v.match(/^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})$/); return m ? `${m[3]}-${m[2].padStart(2, '0')}-${m[1].padStart(2, '0')}` : (/^\d{4}-\d{2}-\d{2}$/.test(v) ? v : null); };
      const from = parse($('#range-from').value), to = parse($('#range-to').value);
      if (!from || !to || from > to) { toast(t('range_err')); return; }
      state.range = { from, to }; $('#range-pop').hidden = true; markPeriod(); refresh();
    });
    $('#range-pick-from').addEventListener('change', ev => { const [y, m, d] = ev.target.value.split('-'); $('#range-from').value = `${d}/${m}/${y}`; });
    $('#range-pick-to').addEventListener('change', ev => { const [y, m, d] = ev.target.value.split('-'); $('#range-to').value = `${d}/${m}/${y}`; });
    markPeriod();
    // v0.67 : un second clic sur l'espace actif replie le panneau (la carte prend la place) ; un clic le rouvre
    $('.tabs').addEventListener('click', ev => {
      if (ev.target.closest('#rail-more')) { ev.stopPropagation(); toggleMorePop(); return; }
      const b = ev.target.closest('button[data-space]'); if (!b) return;
      const app = $('#app'), same = b.dataset.space === spaceOf(state.tab);
      if (same && !app.classList.contains('panel-collapsed')) setCollapsed(true);
      else { setCollapsed(false); if (!same) gotoSpace(b.dataset.space); }
    });
    $('#notif-clear').addEventListener('click', clearNotifs);
    $('#subtabs').addEventListener('click', ev => { const b = ev.target.closest('button[data-tab]'); if (b) { state.tab = b.dataset.tab; renderTabs(); } });
    const mpop = $('#more-pop');
    if (mpop) {
      mpop.addEventListener('click', ev => {
        ev.stopPropagation();
        const sp = ev.target.closest('[data-more-space]'), pr = ev.target.closest('[data-profile]');
        if (sp) { toggleMorePop(false); setCollapsed(false); gotoSpace(sp.dataset.moreSpace); }
        else if (pr) { toggleMorePop(false); setProfile(pr.dataset.profile); }
      });
      document.addEventListener('click', ev => { if (!mpop.hidden && !ev.target.closest('#more-pop')) toggleMorePop(false); });
      document.addEventListener('keydown', ev => { if (ev.key === 'Escape' && !mpop.hidden) toggleMorePop(false); });
    }
    $('#sev-summary').addEventListener('click', ev => {
      const b = ev.target.closest('[data-sev]'); if (!b) return;
      const s = +b.dataset.sev; state.sev[s] = !state.sev[s];
      if (![1, 2, 3, 4].some(x => state.sev[x])) state.sev = { 1: true, 2: true, 3: true, 4: true };
      refresh();
    });
    $('#filter-groups').addEventListener('click', ev => {
      const chip = ev.target.closest('[data-cat]');
      const all = ev.target.closest('[data-gall]'); const none = ev.target.closest('[data-gnone]');
      const keysOf = g => Object.entries(TAX.categories).filter(([, c]) => c.group === g).map(([k]) => k);
      if (chip) { const k = chip.dataset.cat; state.cats.has(k) ? state.cats.delete(k) : state.cats.add(k); }
      else if (all) keysOf(all.dataset.gall).forEach(k => state.cats.add(k));
      else if (none) keysOf(none.dataset.gnone).forEach(k => state.cats.delete(k));
      else return;
      ev.preventDefault(); refresh();
    });
    $('#only-ongoing').addEventListener('change', ev => { state.onlyOngoing = ev.target.checked; refresh(); });
    $('#ongoing-list').addEventListener('click', ev => {
      const e = ev.target.closest('[data-event]'); const c = ev.target.closest('[data-country]');
      if (e) { openEvent(e.dataset.event); closePanelMobile(); } else if (c && c.dataset.country) { openCountry(c.dataset.country); closePanelMobile(); }
    });
    $('#only-sites').addEventListener('change', ev => { state.onlySites = ev.target.checked; refresh(); });
    $('#hide-auto').addEventListener('change', ev => { state.hideAuto = ev.target.checked; refresh(); });
    $('#reliable-chip').addEventListener('click', () => { state.reliable = !state.reliable; refresh(); });
    $('#only-verified').addEventListener('change', ev => { state.onlyVerified = ev.target.checked; refresh(); });
    $('#only-watch').addEventListener('change', ev => { state.onlyWatch = ev.target.checked; if (state.onlyWatch && !state.watch.size) toast(t('watch_empty')); refresh(); });
    $('#country-sort').value = state.countrySort;
    $('#country-sort').addEventListener('change', ev => { state.countrySort = ev.target.value; renderCountries(); });
    $('#country-watch').addEventListener('click', () => { state.countryWatch = !state.countryWatch; renderCountries(); });
    $('#watch-copy').addEventListener('click', () => copyText(JSON.stringify([...state.watch]), t('watch_copied'), 9000));
    bindShare();
    bindCorridors();
    bindGng();
    $('#btn-help').innerHTML = icon('circle-help', 17);
    $('#chrono-all').addEventListener('click', () => { state.chronoAll = !state.chronoAll; renderChrono(); });
    $('#chrono-list').addEventListener('click', ev => { const c = ev.target.closest('[data-crisis]'); if (c) { openCrisis(c.dataset.crisis); closePanelMobile(); } });
    $('#focus-bar').addEventListener('click', ev => { if (ev.target.closest('#focus-exit')) { state.crisisFocus = null; renderAll(); } });
    $('#ag-range').addEventListener('change', ev => { state.agRange = +ev.target.value; renderAgenda(); });
    $('#ag-scope').addEventListener('change', ev => { state.agScope = ev.target.value; if (state.agScope === 'watch' && !state.watch.size) toast(t('watch_empty')); renderAgenda(); });
    $('#ag-types').addEventListener('click', ev => { const b = ev.target.closest('[data-agt]'); if (!b) return; const k = b.dataset.agt; state.agTypes.has(k) ? state.agTypes.delete(k) : state.agTypes.add(k); renderAgenda(); });
    $('#agenda-list').addEventListener('click', ev => { const c = ev.target.closest('[data-country]'); if (c) { openCountry(c.dataset.country); closePanelMobile(); } });
    $('#sort').value = state.sort;
    $('#sort').addEventListener('change', ev => { state.sort = ev.target.value; store.set('vs-sort', state.sort); renderAlerts(visible()); });
    $('#group-sit').checked = state.groupSits;
    $('#group-sit').addEventListener('change', ev => { state.groupSits = ev.target.checked; store.set('vs-group-sit', state.groupSits); renderAlerts(visible()); });
    $('#btn-export').addEventListener('click', exportList);
    const exf = $('#btn-export-fmt');
    if (exf) exf.addEventListener('click', ev => { const b = ev.target.closest('[data-exp-list]'); if (b) exportEvents(sorted(visible()), b.dataset.expList, t('tab_alerts')); });
    $('#alert-list').addEventListener('click', ev => {
      if (ev.target.id === 'more') { state.limit += 60; renderAlerts(visible()); return; }
      const sb = ev.target.closest('[data-sit]');
      if (sb) { const id = sb.dataset.sit; if (state.openSits.has(id)) state.openSits.delete(id); else state.openSits.add(id); renderAlerts(visible()); return; }
      const li = ev.target.closest('.alert'); if (li) { openEvent(li.dataset.id); closePanelMobile(); }
    });
    $('#country-list').addEventListener('click', ev => { const li = ev.target.closest('[data-iso]'); if (li) { openCountry(li.dataset.iso); closePanelMobile(); } });
    $('#country-filter').addEventListener('input', ev => { state.countryFilter = ev.target.value; renderCountries(); });
    $('#news-filter').addEventListener('input', ev => { state.newsFilter = ev.target.value; renderNews(); });
    $('#rep-q').addEventListener('input', ev => { state.rep.q = ev.target.value; state.rep.shown = 60; renderReports(); });
    ['geo', 'type', 'theme', 'period'].forEach(k => $('#rep-' + k).addEventListener('change', ev => { state.rep[k] = ev.target.value; state.rep.shown = 60; renderReports(); }));
    $('#rep-list').addEventListener('click', ev => {
      const m = ev.target.closest('[data-rep-more]'); if (m) { state.rep.shown += 60; renderReports(); return; }
      const c = ev.target.closest('[data-rep-geo]'); if (c) { ev.preventDefault(); state.rep.geo = c.dataset.repGeo; state.rep.shown = 60; renderReports(); }
    });
    $('#drawer').addEventListener('click', ev => {
      if (ev.target.closest('#toggle-analyst')) { state.analyst = !state.analyst; store.set('vs-analyst', state.analyst); renderAnalystBar(); renderAll(); openHealth(); return; }
      const tr = ev.target.closest('[data-tg-restore]');
      if (tr) {   // faux refus du contrôle d'entrée : décision « validé » exportée dans verified.json, appliquée à la collecte suivante
        LOCAL_V[tr.dataset.tgRestore] = { status: 'verified', note: t('tg_restore_note'), date: new Date().toISOString().slice(0, 10) };
        store.set('vs-verified-local', LOCAL_V); renderAnalystBar(); openHealth();
        const d = $('#drawer .tg-recent'); if (d) d.open = true; return;
      }
      const wtd = ev.target.closest('[data-wtd]');
      if (wtd) { const e = EVENTS.find(x => x.id === wtd.dataset.wtd); if (e) { toggleBuddy(true); buddy.focus = e; sendBuddy(t('wtd_q', e.title, e.place || countryName(e.country) || '')); } return; }
      const exc = ev.target.closest('[data-exp-country]');
      if (exc) { const iso = exc.dataset.expCountry, since = Date.now() - 7 * 864e5;
        exportEvents(EVENTS.filter(e => e.country === iso && e._t >= since && !hiddenByReliable(e)).sort((a, b) => b._t - a._t), exc.dataset.fmt, countryName(iso) || iso); return; }
      const wkd = ev.target.closest('[data-wk-day]');
      if (wkd) { const { days, by } = weekData(wkd.dataset.wkIso), i = +wkd.dataset.wkDay, sec = wkd.closest('.wk-sec'), on = wkd.classList.contains('on');
        sec.querySelectorAll('.wk-day.on').forEach(b => b.classList.remove('on'));
        if (!on) wkd.classList.add('on');
        sec.querySelector('.wk-list').innerHTML = on ? weekList(weekData(wkd.dataset.wkIso).evs, t('wk_top')) : weekList(by[i], t('wk_of', wkDay(days[i], true)));
        return; }
      const wka = ev.target.closest('[data-wk-ai]');
      if (wka) { weekAi(wka.dataset.wkAi, wka); return; }
      const hev = ev.target.closest('[data-hot-ev]');
      if (hev) { ev.preventDefault(); openEvent(hev.dataset.hotEv); return; }
      const pcl = ev.target.closest('[data-ctxload]');
      if (pcl) { ensureOlder(() => openEvent(pcl.dataset.ctxload, false)); return; }
      const c = ev.target.closest('[data-country]'); const e = ev.target.closest('[data-event]'); const z = ev.target.closest('[data-zoom]');
      const aq = ev.target.closest('[data-aq]');
      if (aq) { aq.disabled = true; analystAction(aq.dataset.aq, aq.dataset.id, true); return; }
      const w = ev.target.closest('[data-watch]'); const an = ev.target.closest('[data-an]');
      const cr = ev.target.closest('[data-crisis]'); const fo = ev.target.closest('[data-focus]');
      if (fo) { focusCrisis(fo.dataset.focus); return; }
      const pv = ev.target.closest('[data-pvcat]'); if (pv) { showProviderList(pv.dataset.iso, pv.dataset.pvcat); return; }
      const pa = ev.target.closest('[data-pb-iso]'); if (pa) { Object.assign(state.pb, { iso: pa.dataset.pbIso, cat: '', q: '', scope: 'all' }); state.tab = 'providers'; renderTabs(); $('#app').classList.add('panel-open'); if (window.innerWidth <= 860) closeDrawer(); return; }
      if (cr) { ev.preventDefault(); openCrisis(cr.dataset.crisis); return; }
      const rg = ev.target.closest('[data-rep-country],[data-rep-geo]');
      if (rg) { ev.preventDefault(); Object.assign(state.rep, { geo: rg.dataset.repCountry || rg.dataset.repGeo, q: '', shown: 60, period: '365' });
        state.tab = 'reports'; renderTabs(); $('#app').classList.add('panel-open'); return; }
      if (w) { toggleWatch(w.dataset.watch); return; }
      if (an) { analystAction(an.dataset.an, an.dataset.id); return; }
      if (c) { ev.preventDefault(); openCountry(c.dataset.country); }
      else if (e) openEvent(e.dataset.event);
      else if (z) { const x = EVENTS.find(y => y.id === z.dataset.zoom); if (x) map.flyTo([x.lat, x.lon], 9, { duration: 0.8 }); }
    });
    $('#drawer-close').addEventListener('click', closeDrawer);
    $('#health').addEventListener('click', openHealth);
    $('#btn-analytics').addEventListener('click', () => {
      if (state.analytics) { closeAnalytics(); return; }
      state.analytics = true; $('#btn-analytics').classList.add('on'); closeDrawer(); renderAnalytics();
    });
    $('#analytics').addEventListener('click', ev => {
      if (ev.target.closest('#a-close')) closeAnalytics();
      else if (ev.target.closest('#af-group-btn')) { state.aGroupOpen = !state.aGroupOpen; $('#af-group-pop').hidden = !state.aGroupOpen; $('#af-group-btn').setAttribute('aria-expanded', String(state.aGroupOpen)); }
      else if (ev.target.closest('#af-group-clear')) { state.aGroups = []; state.aGroupOpen = true; renderAnalytics(); }
      else if (state.aGroupOpen && !ev.target.closest('#af-group-pop')) { state.aGroupOpen = false; const p = $('#af-group-pop'); if (p) p.hidden = true; }
    });
    $('#legend').addEventListener('click', ev => { if (ev.target.closest('#legend-toggle')) { state.legendOpen = !state.legendOpen; store.set('vs-legend', state.legendOpen); renderLegend(); } });
    $('#analytics').addEventListener('change', ev => {
      const id = ev.target.id;
      if (id === 'af-country') state.aCountry = ev.target.value;
      else if (ev.target.closest('#af-group-pop')) {
        const v = ev.target.value;
        state.aGroups = ev.target.checked ? [...new Set(state.aGroups.concat(v))] : state.aGroups.filter(x => x !== v);
        state.aGroupOpen = true;
      }
      else if (id === 'af-sev') state.aSev = +ev.target.value;
      else if (id === 'af-source') state.aSource = ev.target.value;
      else if (id === 'af-auto') state.aAuto = ev.target.checked;
      else return;
      renderAnalytics();
    });
    $('#btn-lang').addEventListener('click', () => { state.lang = state.lang === 'fr' ? 'en' : 'fr'; persist(); applyI18n(); renderAll(); reopenDrawer(); if (window.AngorEW) window.AngorEW.refresh(); if (window.AngorFS) window.AngorFS.refresh();
      const gl = baseLayer && baseLayer.getMaplibreMap && baseLayer.getMaplibreMap(); if (gl) tuneLabels(gl); });
    $('#btn-theme').addEventListener('click', () => { state.theme = state.theme === 'dark' ? 'light' : 'dark'; persist(); applyTheme(true); renderAll(); reopenDrawer(); if (window.AngorEW) window.AngorEW.refresh(); if (window.AngorFS) window.AngorFS.refresh(); });
    $('#btn-panel').addEventListener('click', () => $('#app').classList.toggle('panel-open'));
    $('#lyr-events').addEventListener('change', ev => ev.target.checked ? map.addLayer(cluster) : map.removeLayer(cluster));
    $('#country-layer').value = state.countryLayer;
    $('#country-layer').addEventListener('change', ev => { state.countryLayer = ev.target.value; persist(); refreshRiskStyle(); renderLegend(); });
    $('#lyr-sites').addEventListener('change', ev => ev.target.checked ? map.addLayer(sitesLayer) : map.removeLayer(sitesLayer));
    $('#basemap').addEventListener('change', ev => { state.basemap = ev.target.value; fallbackBasemap.done = false; persist(); setBasemap(); });

    const input = $('#search-input');
    input.addEventListener('focus', prepareSearch, { once: true });
    input.addEventListener('input', () => runSearch(input.value));
    input.addEventListener('keydown', ev => {
      const sel = +($('#search-results').dataset.sel || 0);
      if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); markSearch(sel + (ev.key === 'ArrowDown' ? 1 : -1)); return; }
      if (ev.key === 'Enter') { const b = $$('#search-results button').at(sel) || $('#search-results button'); if (b) b.click(); }
    });
    input.addEventListener('blur', () => setTimeout(() => { delete $('#search-results').dataset.palette; }, 200));
    document.addEventListener('keydown', ev => {
      const typing = /^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName || '') || (document.activeElement || {}).isContentEditable;
      if ((ev.key === 'k' || ev.key === 'K') && (ev.ctrlKey || ev.metaKey)) { ev.preventDefault(); openPalette(); }
      else if (ev.key === '/' && !typing) { ev.preventDefault(); openPalette(); }
    });
    $('#search-results').addEventListener('click', ev => {
      const c = ev.target.closest('[data-country]'); const e = ev.target.closest('[data-event]');
      const ci = ev.target.closest('[data-city]'), rp = ev.target.closest('[data-report-url]'), si = ev.target.closest('[data-site-key]');
      if (c) openCountry(c.dataset.country); if (e) openEvent(e.dataset.event);
      const tg = ev.target.closest('[data-tab-go]'), ac = ev.target.closest('[data-act]'), cr = ev.target.closest('[data-crisis-go]');
      if (tg) { state.tab = tg.dataset.tabGo; renderTabs(); $('#app').classList.add('panel-open'); closeDrawer(); }
      if (cr) openCrisis(cr.dataset.crisisGo);
      if (ac) {
        const k = ac.dataset.act;
        if (k === 'buddy') toggleBuddy(true);
        else if (k === 'reliable') { state.reliable = !state.reliable; refresh(); toast(state.reliable ? t('rel_on', 0) : t('rel_off')); }
        else if (k === 'theme') $('#btn-theme').click();
        else if (k === 'lang') $('#btn-lang').click();
        else if (k === 'refresh') forceRefresh();
        else if (k === 'help') location.href = helpPage();
      }
      if (ci) { const [la, lo] = ci.dataset.city.split(',').map(Number); map.flyTo([la, lo], 10, { duration: 0.8 }); closePanelMobile(); }
      if (rp) window.open(rp.dataset.reportUrl, '_blank', 'noopener');
      if (si) { const x = allSites().concat(allCorridors()).find(y => y.key === si.dataset.siteKey);
        if (x) { state.tab = 'sites'; renderTabs(); if (x.points) map.flyToBounds(L.latLngBounds(x.points), { padding: [60, 60], duration: 0.8 }); else map.flyTo([x.lat, x.lon], 10, { duration: 0.8 }); } }
      $('#search-results').hidden = true; input.value = '';
    });
    document.addEventListener('click', ev => { if (!ev.target.closest('#search')) $('#search-results').hidden = true; });
    document.addEventListener('keydown', ev => { if (ev.key === 'Escape') { closeDrawer(); closeAnalytics(); $('#search-results').hidden = true; stopPicking(); } });

    // sites
    $('#btn-add-site').addEventListener('click', () => { state.picking = true; state.pickKind = 'site'; $('#app').classList.add('picking'); closePanelMobile(); toast(t('pick_site'), 0); });
    $('#btn-add-poi').addEventListener('click', () => { state.picking = true; state.pickKind = 'poi'; $('#app').classList.add('picking'); closePanelMobile(); toast(t('pick_poi'), 0); });
    $('#poi-cats').addEventListener('click', ev => {
      const g = ev.target.closest('[data-poi-group]'); if (!g) return;
      const boxes = [...g.parentElement.querySelectorAll('input')], all = boxes.every(b => b.checked);
      boxes.forEach(b => { b.checked = !all; });
    });
    $('#poi-all').addEventListener('click', () => {
      const boxes = [...$$('#poi-cats input')], all = boxes.every(b => b.checked);
      boxes.forEach(b => { b.checked = !all; }); $('#poi-all').textContent = all ? t('poi_all') : t('poi_none');
    });
    map.on('click', ev => {
      if (!state.picking) return;
      state.pick = ev.latlng; stopPicking();
      $('#site-form').hidden = false; $('#site-name').value = ''; poiForm(state.pickKind === 'poi'); $('#site-name').focus();
      $('#site-coords').textContent = `${ev.latlng.lat.toFixed(4)}, ${ev.latlng.lng.toFixed(4)}`;
      state.tab = 'sites'; renderTabs(); $('#app').classList.add('panel-open');
    });
    $('#site-form').addEventListener('submit', ev => {
      ev.preventDefault();
      if (!state.pick) return;
      const poi = state.pickKind === 'poi';
      const item = { name: $('#site-name').value.trim() || (poi ? t('poi_badge') : 'Site'), lat: +state.pick.lat.toFixed(4), lon: +L.Util.wrapNum(state.pick.lng, [-180, 180], true).toFixed(4),
        radius_km: +$('#site-radius').value || 25, min_severity: poi ? +$('#poi-minsev').value || 1 : 1 };
      if (poi) { item.kind = 'poi'; item.categories = [...$$('#poi-cats input:checked')].map(b => b.value); }
      state.localSites.push(item);
      store.set('vs-sites', state.localSites); state.pick = null; state.pickKind = null; $('#site-form').hidden = true;
      computeProximity(); renderAll(); toast(t(poi ? 'poi_saved' : 'site_saved'));
    });
    $('#site-cancel').addEventListener('click', () => { $('#site-form').hidden = true; state.pick = null; });
    $('#site-list').addEventListener('click', ev => {
      const del = ev.target.closest('[data-del]');
      if (del) { state.localSites.splice(+del.dataset.del.slice(1), 1); store.set('vs-sites', state.localSites); computeProximity(); renderAll(); return; }
      const row = ev.target.closest('.site-row'); if (row) { map.flyTo([+row.dataset.lat, +row.dataset.lon], 9, { duration: 0.8 }); closePanelMobile(); }
    });
    $('#btn-import-sites').addEventListener('click', openImport);
    $('#btn-export-sites').addEventListener('click', () => {
      const sites = allSites().map(({ origin, key, ...s }) => s);
      const corridors = allCorridors().map(({ origin, key, kind, radius_km, ...c }) => ({ ...c, buffer_km: c.buffer_km || radius_km }));
      const blob = new Blob([JSON.stringify({ sites, corridors }, null, 2)], { type: 'application/json' });
      const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'sites.local.json';
      document.body.appendChild(a); a.click(); a.remove(); toast(t('export_done'), 6000);
    });
  }
  /** Import des sites en CSV (v0.104) : lecture, contrôle et aperçu dans import-sites.js ; ici, l'ajout au navigateur et au compte. */
  function openImport() {
    const A = window.AngorAccount, p = ACC.profile;
    window.AngorImport.open({
      lang: state.lang, countries: Object.values(countryProps), aliases: ALIASES, countryAt: countryAtPoint, existing: allSites, load: loadScript, toast,
      add(sites) {
        state.localSites.push(...sites); store.set('vs-sites', state.localSites); computeProximity(); renderAll();
        map.flyToBounds(L.latLngBounds(sites.map(s => [s.lat, s.lon])), { padding: [60, 60], maxZoom: 9, duration: 0.8 });
      },
      account: A && p && p.status === 'approved' ? async sites => {   // profil relu : on complète, sans écraser un ajout fait ailleurs
        const cur = (await A.profile()).sites || [], key = s => `${s.name}|${s.lat}|${s.lon}`, seen = new Set(cur.map(key));
        ACC.profile = await A.updateProfile({ sites: cur.concat(sites.filter(s => !seen.has(key(s)))) }) || ACC.profile;
      } : null,
    });
  }
  function stopPicking() { state.picking = false; $('#app').classList.remove('picking'); $('#toast').hidden = true; }
  function closePanelMobile() { if (window.innerWidth <= 860) { $('#app').classList.remove('panel-open'); renderMobileNav(); } }



  /* ------------------------------------------------------------------ mobile : barre de navigation basse */
  const MOBILE = () => window.innerWidth <= 860;
  function buildMobileNav() {
    const nav = document.createElement('nav');
    nav.className = 'mnav'; nav.id = 'mnav'; nav.setAttribute('aria-label', 'Navigation');
    document.body.appendChild(nav);
    const menu = document.createElement('div');
    menu.className = 'mmenu'; menu.id = 'mmenu'; menu.hidden = true;
    document.body.appendChild(menu);
    nav.addEventListener('click', ev => {
      ev.stopPropagation();  // le menu est reconstruit : la cible serait détachée pour l'écouteur du document
      const b = ev.target.closest('[data-m]'); if (!b) return;
      const m = b.dataset.m;
      if (m === 'more') { menu.hidden = !menu.hidden; renderMobileNav(); return; }
      menu.hidden = true;
      if (m === 'map') { $('#app').classList.remove('panel-open'); closeAnalytics(); }
      else if (m === spaceOf(state.tab) && $('#app').classList.contains('panel-open')) $('#app').classList.remove('panel-open');   // v0.67
      else { gotoSpace(m); $('#app').classList.add('panel-open'); closeDrawer(); }
      renderMobileNav();
    });
    menu.addEventListener('click', ev => {
      ev.stopPropagation();
      const b = ev.target.closest('[data-mm]'); if (!b) return;
      const k = b.dataset.mm; menu.hidden = true;
      if (k.startsWith('sp:')) { gotoSpace(k.slice(3)); $('#app').classList.add('panel-open'); closeDrawer(); }
      else if (k.startsWith('prof:')) setProfile(k.slice(5));
      else if (['countries', 'news', 'agenda', 'sites', 'reports', 'trends', 'providers'].includes(k)) { state.tab = k; renderTabs(); $('#app').classList.add('panel-open'); closeDrawer(); }
      else if (k === 'analytics') { $('#app').classList.remove('panel-open'); $('#btn-analytics').click(); }
      else if (k === 'refresh') forceRefresh();
      else if (k === 'reliable') { state.reliable = !state.reliable; refresh(); toast(state.reliable ? t('rel_on', 0) : t('rel_off')); }
      else if (k === 'analyst') { state.analyst = !state.analyst; store.set('vs-analyst', state.analyst); renderAnalystBar(); renderAll(); reopenDrawer(); }
      else if (k === 'lang') $('#btn-lang').click();
      else if (k === 'theme') $('#btn-theme').click();
      else if (k === 'share') $('#btn-share').click();
      else if (k === 'install' && installEvt) { installEvt.prompt(); installEvt = null; }
      renderMobileNav();
    });
    document.addEventListener('click', ev => { if (!ev.target.closest('#mmenu') && !ev.target.closest('#mnav')) { if (!menu.hidden) { menu.hidden = true; renderMobileNav(); } } });
    renderMobileNav();
  }
  function renderMobileNav() {
    renderAcctMenu();
    const nav = $('#mnav'), menu = $('#mmenu'); if (!nav) return;
    const open = $('#app').classList.contains('panel-open');
    const cur = !menu.hidden ? 'more' : !open ? 'map' : spaceOf(state.tab);
    nav.innerHTML = [['map', 'map', 'm_map'], ...PROF().spaces.slice(0, 4).map(k => [k, SPACE_ICON[k], 'sp_' + k])]
      .map(([k, ic, lb]) => { const n = SPACES[k] ? SPACES[k].reduce((a, x) => a + tabBadge(x), 0) : 0;
        return `<button data-m="${k}" class="${cur === k ? 'on' : ''}" aria-label="${esc(t(lb))}">${icon(ic, 22)}<span>${esc(t(lb))}</span>${n ? `<b class="nb">${n}</b>` : ''}</button>`; }).join('')
      + `<button data-m="more" class="${cur === 'more' ? 'on' : ''}" aria-label="${esc(t('m_more'))}">${icon('list', 22)}<span>${esc(t('m_more'))}</span></button>`;
    const acc = window.AngorAccount && window.AngorAccount.enabled;
    const extra = Object.keys(SPACES).filter(k => !PROF().spaces.slice(0, 4).includes(k));
    menu.innerHTML = [...extra.map(k => ['sp:' + k, SPACE_ICON[k], t('sp_' + k)]), ['refresh', 'refresh-cw', t('rf_title').split(' :')[0].split(':')[0]], ['reliable', state.reliable ? 'shield-check' : 'shield', state.reliable ? t('rel_off').split(' (')[0] : t('rel_on', 0)],
      ['analyst', 'clipboard-check', t('an_menu')], ['share', 'share-2', t('share')], ...(acc ? [['account', 'users', t('m_account')]] : []),
      ...(ACC.ops ? [['ops', 'radar', t('m_ops')]] : []), ...(ACC.profile && ACC.profile.role === 'admin' ? [['admin', 'shield', t('m_admin')]] : []), ['help', 'circle-help', t('help')], ['legal', 'scale', t('m_legal')],
      ['lang', 'globe', state.lang === 'fr' ? 'English' : 'Français'], ['theme', state.theme === 'dark' ? 'sun-medium' : 'moon', state.theme === 'dark' ? 'Clair' : 'Sombre'],
      ...(installEvt ? [['install', 'download', t('m_install')]] : []),
      ...Object.keys(PROFILES_UI).map(k => ['prof:' + k, k === state.profile ? 'check' : 'layout-dashboard', `${t('mp_profile')} : ${t('prof')[k]}`])]
      .map(([k, ic, lb]) => k === 'account' ? `<a class="mm" href="compte.html">${icon(ic, 20)}<span>${esc(lb)}</span></a>` : k === 'admin' ? `<a class="mm" href="admin.html">${icon(ic, 20)}<span>${esc(lb)}</span></a>`
        : k === 'ops' ? `<a class="mm" href="coordination.html">${icon(ic, 20)}<span>${esc(lb)}</span></a>`
        : k === 'help' ? `<a class="mm" href="${helpPage()}">${icon(ic, 20)}<span>${esc(lb)}</span></a>`
        : k === 'legal' ? `<a class="mm" href="legal.html">${icon(ic, 20)}<span>${esc(lb)}</span></a>` : `<button class="mm" data-mm="${k}">${icon(ic, 20)}<span>${esc(lb)}</span></button>`).join('');
  }
  /* Couches repliables sur mobile */
  function bindLayersToggle() {
    const card = $('#layers');
    const btn = document.createElement('button');
    btn.className = 'layers-toggle'; btn.type = 'button'; btn.innerHTML = icon('layers', 18) + `<span>${esc(t('layers_btn'))}</span>`;
    card.prepend(btn);
    btn.addEventListener('click', () => card.classList.toggle('open'));
  }

  /* ------------------------------------------------------------------ application installable (PWA) */
  let installEvt = null;
  window.addEventListener('beforeinstallprompt', ev => { ev.preventDefault(); installEvt = ev; renderMobileNav(); });
  if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').catch(() => {});
  /* v0.105 : hors ligne, un bandeau reste affiché (pas un simple message) avec l'âge de la situation enregistrée ; au
     retour du réseau, il disparaît et, si une collecte plus récente a été publiée entre-temps, on propose de l'afficher. */
  function offlineBar() {
    let bar = $('#offline-bar');
    const off = !navigator.onLine && !!D;
    document.body.classList.toggle('is-offline', off);
    if (!off) { if (bar) bar.hidden = true; return; }
    if (!bar) { bar = document.createElement('div'); bar.id = 'offline-bar'; bar.setAttribute('role', 'status'); document.body.appendChild(bar); }
    bar.hidden = false;
    bar.innerHTML = `${icon('wifi-off')}<span>${esc(t('offline', fmtDate(D.generated)))} ${esc(t('off_age', ago(D.generated)))}</span>`;
  }
  async function backOnline() {
    offlineBar();
    if (!D) return;
    const g = await latestGenerated();
    if (g && g > (D.generated || '')) toast(t('rf_ready'), 0, { label: t('rf_show'), fn: reloadView });
  }
  window.addEventListener('offline', offlineBar);
  window.addEventListener('online', backOnline);
  setInterval(() => { if (!navigator.onLine) offlineBar(); }, 60000);   // l'âge affiché avance

  /* ------------------------------------------------------------------ compte, préférences, safety check */
  const ACC = { profile: null, ops: null, pendingUsers: 0 };   // ops : {rank, role} si l'utilisateur a accès à Angor Coordination
  const initials = p => esc((p.full_name || p.email || '?').trim().split(/\s+/).map(x => x[0]).slice(0, 2).join('').toUpperCase());
  /* Menu du compte (v0.38) : un clic sur l'avatar ouvre Mon compte, Angor Coordination (centre de pilotage, back-office)
     et l'administration selon les droits ; sans session, l'avatar mène toujours à la page de connexion. */
  function renderAcctMenu() {
    const pop = $('#acct-pop'), btn = $('#btn-account'), p = ACC.profile;
    if (!pop || !btn) return;
    const ok = p && p.status === 'approved', R = t('am_roles');
    const item = (href, ic, label, sub, extra = '', cls = '') => `<a role="menuitem" class="${cls}" href="${href}">${icon(ic, 18)}<span>${esc(label)}</span>${extra || '<span></span>'}${sub ? `<span class="ap-sub">${esc(sub)}</span>` : ''}</a>`;
    if (!p) { pop.innerHTML = ''; pop.hidden = true; return; }
    const role = p.role === 'admin' ? R.admin : ACC.ops && R[ACC.ops.role];
    let h = `<div class="ap-head"><span class="avatar${ok ? '' : ' pending'}">${initials(p)}</span><span class="ap-who"><b>${esc(p.full_name || p.email || '')}</b>
      <span>${esc(ok ? (p.organization || p.email || '') : t('acc_pending'))}</span></span>${role ? `<span class="ap-role">${esc(role)}</span>` : ''}</div>`;
    h += item('compte.html', 'user', t('m_account'), ok ? t('am_account_sub') : t('am_pending_sub'));
    if (ok && ACC.ops) {
      h += `<div class="ap-sec">${esc(t('am_ops'))}</div>`;
      h += item('coordination.html', 'radar', t('am_center'), t('am_center_sub'), '', 'ops');
      if (ACC.ops.rank >= 5) h += item('coordination-admin.html', 'settings-2', t('am_bo'), t('am_bo_sub'), '', 'ops');
    }
    if (ok && p.role === 'admin') {
      h += `<div class="ap-sec">${esc(t('am_platform'))}</div>`;
      h += item('admin.html', 'shield', t('m_admin'), t('am_admin_sub'), ACC.pendingUsers ? `<span class="ap-badge">${esc(t('am_to_validate', ACC.pendingUsers))}</span>` : '');
    }
    h += `<div class="ap-sep"></div><button type="button" role="menuitem" data-acct="logout">${icon('log-out', 18)}<span>${esc(t('am_logout'))}</span><span></span></button>`;
    pop.innerHTML = h;
  }
  function bindAcctMenu() {
    const btn = $('#btn-account'), pop = $('#acct-pop');
    if (!btn || !pop || btn.dataset.menu) return;
    btn.dataset.menu = '1';
    const close = () => { pop.hidden = true; btn.setAttribute('aria-expanded', 'false'); };
    btn.addEventListener('click', ev => {
      if (!ACC.profile) return;                     // pas de session : lien direct vers la connexion
      ev.preventDefault(); ev.stopPropagation();
      renderAcctMenu();
      pop.hidden = !pop.hidden; btn.setAttribute('aria-expanded', String(!pop.hidden));
      if (!pop.hidden) { const f = pop.querySelector('a,button'); if (f) f.focus(); }
    });
    pop.addEventListener('click', async ev => {
      const b = ev.target.closest('[data-acct="logout"]'); if (!b) return;
      b.disabled = true;
      try { await window.AngorAccount.signOut(); } catch (e) { /* session déjà close */ }
      store.set('vs-member', false); location.reload();
    });
    pop.addEventListener('keydown', ev => {
      const items = [...pop.querySelectorAll('a,button')], i = items.indexOf(document.activeElement);
      if (ev.key === 'Escape') { close(); btn.focus(); }
      else if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); const n = items[(i + (ev.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length]; if (n) n.focus(); }
    });
    document.addEventListener('click', ev => { if (!pop.hidden && !ev.target.closest('.acct-wrap')) close(); });
  }
  /* droits Angor Coordination (rôle le plus élevé parmi les organisations) et comptes en attente pour l'administrateur */
  async function loadAcctRights(A, p) {
    const RANK = { ops_admin: 5, coordinator: 4, supervisor: 3, agent: 2, viewer: 1 };
    try {
      const mine = await A.rest(`ops_members?select=ops_role&user_id=eq.${encodeURIComponent(p.id)}`) || [];
      const best = mine.map(m => m.ops_role).sort((a, b) => (RANK[b] || 0) - (RANK[a] || 0))[0];
      ACC.ops = p.role === 'admin' ? { rank: 5, role: best || 'ops_admin' } : best ? { rank: RANK[best] || 0, role: best } : null;
    } catch (e) { ACC.ops = p.role === 'admin' ? { rank: 5, role: 'ops_admin' } : null; }
    if (p.role === 'admin') {
      try { ACC.pendingUsers = ((await A.rest('profiles?status=eq.pending&select=id')) || []).length; } catch (e) { ACC.pendingUsers = 0; }
    }
  }
  async function initAccount() {
    const A = window.AngorAccount;
    const btn = $('#btn-account');
    if (!A || !A.enabled) { if (btn) btn.hidden = true; return; }
    btn.hidden = false;
    const paint = () => {
      const p = ACC.profile;
      const dot = ACC.pendingUsers ? `<b class="nb">${ACC.pendingUsers}</b>` : '';
      btn.innerHTML = p ? `<span class="avatar${p.status === 'approved' ? '' : ' pending'}${ACC.ops ? ' ops' : ''}">${initials(p)}</span>${dot}` : icon('users', 17);
      btn.title = p ? (p.status === 'approved' ? (p.full_name || p.email) : t('acc_pending')) : t('acc_login');
    };
    paint(); bindAcctMenu();
    if (!A.session) { setMember(false); return; }
    try { ACC.profile = await A.profile(); } catch (e) { ACC.profile = null; }
    if (ACC.profile && ACC.profile.status === 'approved') await loadAcctRights(A, ACC.profile);
    paint(); renderMobileNav();
    const p = ACC.profile;
    if (p && p.status === 'approved') { if (setMember(true)) return; }
    else if (p || !A.session) { if (setMember(false)) return; GUEST.pending = !!p; applyGuest(); }   // hors ligne : on garde l'affichage
    if (!p || p.status !== 'approved') return;
    // préférences du compte → cette session (pays suivis fusionnés, sites et trajets complétés)
    const pr = p.prefs || {};
    let changed = false;
    (pr.watch || []).forEach(iso => { if (!state.watch.has(iso)) { state.watch.add(iso); changed = true; } });
    const key = x => (x.name || '') + '|' + (x.lat || ((x.points || [[0]])[0] || [0])[0]);
    const addAll = (arr, from, k) => { const seen = new Set(arr.map(key)); from.forEach(x => { if (!seen.has(key(x))) { arr.push(x); changed = true; } }); store.set(k, arr); };
    addAll(state.localSites, p.sites || [], 'vs-sites'); addAll(state.localCorridors, p.corridors || [], 'vs-corridors');
    if (changed) { persist(); computeProximity(); renderAll(); }
    // v0.87 : profil d'affichage du compte, sur un appareil qui n'en a pas encore choisi
    if (PROFILES_UI[pr.view_profile] && store.get('vs-profile', null) == null && pr.view_profile !== state.profile) {
      state.profile = pr.view_profile; store.set('vs-profile', pr.view_profile); renderTabs(); renderBrief(); renderMobileNav(); }
    // position (volontaire), au plus toutes les 30 minutes
    if (p.consent_location && navigator.geolocation && (!p.location || Date.now() - Date.parse(p.location.at) > 30 * 60e3)) {
      navigator.geolocation.getCurrentPosition(pos => {
        const lat = +pos.coords.latitude.toFixed(3), lon = +pos.coords.longitude.toFixed(3);
        const f = COUNTRIES.features.find(ft => L.geoJSON(ft).getBounds().contains([lat, lon]) && pointIn(ft.geometry, lon, lat));
        A.updateProfile({ location: { lat, lon, iso: f ? f.properties.iso2 : null, at: new Date().toISOString() } }).then(np => { ACC.profile = np || ACC.profile; }).catch(() => {});
      }, () => {}, { timeout: 15000, maximumAge: 600000 });
    }
    // réponse directe depuis une notification (?safety=ID&answer=safe|help)
    const sid = PARAMS.get('safety'), ans = PARAMS.get('answer');
    if (sid && ['safe', 'help'].includes(ans)) { try { await A.respond(sid, ans); toast(t('sc_done')); } catch (e) { toast(t('sc_err')); } }
    pollChecks();
    setInterval(pollChecks, 120000);
  }
  /** Pays (ISO2) sous un point de la carte, ou null (v0.67 : clic sur un pays dans le Foresight). */
  const bboxCache = new Map();
  function countryAtPoint(lat, lng) {
    lng = L.Util.wrapNum(lng, [-180, 180], true);
    const f = COUNTRIES.features.find(ft => {
      let b = bboxCache.get(ft); if (!b) { b = L.geoJSON(ft).getBounds(); bboxCache.set(ft, b); }
      return b.contains([lat, lng]) && pointIn(ft.geometry, lng, lat);
    });
    return f ? f.properties.iso2 : null;
  }
  function pointIn(g, x, y) {
    const inRing = r => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { if (((r[i][1] > y) !== (r[j][1] > y)) && (x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0])) c = !c; } return c; };
    return (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).some(p => inRing(p[0]));
  }
  async function pollChecks() {
    const A = window.AngorAccount, p = ACC.profile;
    if (!A || !p || p.status !== 'approved' || document.hidden) return;
    try {
      const [checks, resp] = await Promise.all([A.openChecks(), A.myResponses()]);
      const answered = new Set((resp || []).map(r => r.check_id));
      const later = store.get('vs-sc-later', {});
      const c = (checks || []).find(x => !answered.has(x.id) && A.concerned(x, p) && !(later[x.id] > Date.now()));
      showCheck(c || null);
    } catch (e) { /* hors ligne */ }
  }
  function showCheck(c) {
    let el = $('#safety');
    if (!c) { if (el) el.remove(); return; }
    if (!el) { el = document.createElement('div'); el.id = 'safety'; el.className = 'safety'; el.setAttribute('role', 'alertdialog'); document.body.appendChild(el); }
    el.innerHTML = `<div class="sc-k">${icon('shield', 16)} ${esc(t('sc_title'))}</div><div class="sc-t">${esc(c.title)}</div>${c.message ? `<div class="sc-m">${esc(c.message)}</div>` : ''}
      <div class="sc-b"><button class="btn sc-safe" data-sc="safe">${esc(t('sc_safe'))}</button><button class="btn sc-help" data-sc="help">${esc(t('sc_help'))}</button></div>
      <div class="sc-b2"><button class="btn small ghost" data-sc="not_concerned">${esc(t('sc_nc'))}</button><button class="btn small ghost" data-sc="later">${esc(t('sc_later'))}</button></div>`;
    el.onclick = async ev => {
      const b = ev.target.closest('[data-sc]'); if (!b) return;
      if (b.dataset.sc === 'later') { const l = store.get('vs-sc-later', {}); l[c.id] = Date.now() + 30 * 60e3; store.set('vs-sc-later', l); el.remove(); return; }
      b.disabled = true;
      let pos = null;
      if (ACC.profile.consent_location && navigator.geolocation) pos = await new Promise(r => navigator.geolocation.getCurrentPosition(x => r({ lat: +x.coords.latitude.toFixed(3), lon: +x.coords.longitude.toFixed(3) }), () => r(null), { timeout: 8000, maximumAge: 300000 }));
      try { await window.AngorAccount.respond(c.id, b.dataset.sc, null, pos); el.remove(); toast(t('sc_done')); pollChecks(); }
      catch (e) { b.disabled = false; toast(t('sc_err')); }
    };
  }

  /* ------------------------------------------------------------------ Pulse, cotation, vérification, suivis, partage */
  /* v0.77 – une seule note pays (niveau 1 à 5) et sa tendance. La tendance vient de l'indice de stabilité calculé par le
     robot (data.pulse : 0 = très instable, 100 = stable) : une baisse de 3 points ou plus en 7 jours = risque « en hausse ». */
  function trendOf(iso) {
    const p = PULSE[iso]; if (!p || p.d7 == null) return null;
    return { kind: p.d7 <= -3 ? 'up' : p.d7 >= 3 ? 'down' : 'flat', d7: p.d7, d30: p.d30, p };
  }
  const TREND_ICON = { up: '↗', down: '↘', flat: '→' };
  function riskTrendChip(iso) {
    const tr = trendOf(iso); if (!tr) return '';
    return `<span class="trend-chip ${tr.kind}" title="${esc(t('trend_title'))}">${TREND_ICON[tr.kind]} ${esc(t('trend_' + tr.kind))}</span>`;
  }
  function spark(vals, w = 220, h = 44) {
    if (!vals || vals.length < 2) return '';
    const mn = Math.max(0, Math.min(...vals) - 5), mx = Math.min(100, Math.max(...vals) + 5), span = Math.max(1, mx - mn);
    const pts = vals.map((v, i) => `${(i / (vals.length - 1) * (w - 4) + 2).toFixed(1)},${(h - 2 - (v - mn) / span * (h - 4)).toFixed(1)}`).join(' ');
    const last = vals[vals.length - 1];
    return `<svg class="spark" viewBox="0 0 ${w} ${h}" width="100%" height="${h}" preserveAspectRatio="none"><polyline points="${pts}" fill="none" stroke="${pulseColor(100 - last)}" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>`;
  }
  function driverText(d) {
    if (d.type === 'category') return t('drv_cat', catLabel(d.category).toLowerCase(), d.delta);
    if (d.type === 'advisory') return t('drv_adv', d.source, d.from, d.to, fmtDay(d.date));
    return '';
  }
  function hotFamLine(f) {
    const label = (t('hot_fam') || {})[f.kind] || f.kind, top = f.top || {};
    const detail = f.kind === 'avis' ? t('hot_adv', String(top.source || '').split(' ')[0], top.from, top.to)
      : f.kind === 'chaine' ? t('hot_chain', top.code || '', top.place || '') : (top.title || '');
    const link = top.id && EVENTS.some(e => e.id === top.id);
    return `<li><strong>${esc(label)}</strong>${f.n > 1 ? ` <span class="muted">×${f.n}</span>` : ''} — ${link ? `<a href="#" data-hot-ev="${esc(top.id)}">${esc(detail)}</a>` : esc(detail)}</li>`;
  }
  function hotSection(iso) {
    const h = HOT_OF[iso]; if (!h) return '';
    return `<div class="d-sec hot-sec"><h3>${icon('flame', 14)} ${esc(t('hot_title'))} · ${esc(t('hot_n', h.n))}</h3><ul class="plain">${h.families.map(hotFamLine).join('')}</ul><div class="hint">${esc(t('hot_hint'))}</div></div>`;
  }
  const hotChip = iso => HOT_OF[iso] ? `<span class="hot-chip" title="${esc(t('hot_n', HOT_OF[iso].n))}">${icon('flame', 11)}${esc(t('hot_chip'))}</span>` : '';
  /* Brief pays en un clic (v0.86, plan P0 n° 14, idée reprise de World Monitor) : frise des 7 derniers jours dans la fiche
     pays, résumé automatique, faits marquants, et synthèse rédigée par le relais IA (tâche « brief ») en citant les sources.
     Rien de l'utilisateur n'est envoyé à l'IA : le pays, ses avis officiels et les faits publics de la semaine. */
  const WEEK_AI = {};
  const srcNames = e => [...new Set((e.sources || []).map(x => x.name === 'Press (via GDELT)' ? hostOf(x.url) : x.name).filter(Boolean))];
  function weekData(iso) {
    const d0 = new Date(); d0.setHours(0, 0, 0, 0);
    const days = Array.from({ length: 7 }, (_, i) => { const d = new Date(d0); d.setDate(d0.getDate() - 6 + i); return d; });
    const evs = EVENTS.filter(e => e.country === iso && e._t >= days[0].getTime() && !hiddenByReliable(e));
    const by = days.map((d, i) => evs.filter(e => e._t >= d.getTime() && (i === 6 || e._t < days[i + 1].getTime())));
    return { days, evs, by };
  }
  const wkLoc = () => (state.lang === 'fr' ? 'fr-FR' : 'en-GB');
  const wkDay = (d, long) => d.toLocaleDateString(wkLoc(), long ? { weekday: 'long', day: 'numeric', month: 'long' } : { weekday: 'short', day: 'numeric' });
  function weekList(list, head) {
    const top = list.slice().sort((a, b) => b.severity - a.severity || b._t - a._t).slice(0, 6);
    return `<div class="small wk-head"><strong>${esc(head)}</strong></div><ul class="mini-list">${top.map(e => `<li data-event="${esc(e.id)}"><span class="dot" style="background:${sevColor(e.severity)}"></span><span class="t">${ttl(e)}</span><span class="w">${esc(new Date(e._t).toLocaleDateString(wkLoc(), { day: 'numeric', month: 'short' }))}</span></li>`).join('')}</ul>`;
  }
  function weekAiHtml(text) {
    return esc(text).split(/\n{2,}/).map(p => `<p>${p.replace(/\n/g, '<br>').replace(/\[([^\]\n]{1,60})\]/g, '<span class="wk-cite">[$1]</span>')}</p>`).join('');
  }
  function weekSection(iso) {
    const { days, evs, by } = weekData(iso);
    const max = Math.max(1, ...by.map(x => x.length));
    const cells = by.map((list, i) => {
      const top = list.reduce((m, e) => Math.max(m, e.severity), 0);
      return `<button type="button" class="wk-day${i === 6 ? ' today' : ''}" data-wk-day="${i}" data-wk-iso="${iso}" ${list.length ? '' : 'disabled'} aria-label="${esc(wkDay(days[i], true) + ' · ' + t('wk_day', list.length))}">
        <span class="wk-bar"><i style="height:${list.length ? Math.max(8, Math.round(list.length / max * 100)) : 0}%;background:${top ? sevColor(top) : 'transparent'}"></i></span>
        <span class="wk-n">${list.length}</span><span class="wk-d">${esc(wkDay(days[i]))}</span></button>`;
    }).join('');
    const peakI = by.reduce((b, x, i) => (x.length > by[b].length ? i : b), 0);
    const peak = by[peakI].length > 1 && by.filter(x => x.length === by[peakI].length).length === 1;   // pic net seulement
    const cats = Object.entries(evs.reduce((m, e) => (m[e.category] = (m[e.category] || 0) + 1, m), {})).sort((a, b) => b[1] - a[1]).slice(0, 3)
      .map(([c]) => catLabel(c)).join(', ');
    const auto = evs.length ? t('wk_auto', evs.length, evs.filter(e => e.severity >= 3).length, peak ? wkDay(days[peakI], true) : '', cats) : t('wk_none');
    const cached = WEEK_AI[iso];
    return `<div class="d-sec wk-sec" id="wk-${iso}"><h3>${icon('calendar', 14)} ${t('wk_title')}</h3>
      <div class="wk-strip">${cells}</div><p class="small wk-auto">${esc(auto)}</p>
      <div class="wk-list">${evs.length ? weekList(evs, t('wk_top')) : ''}</div>
      ${AI_URL && evs.length ? `<div class="wk-ai-box">${cached ? `<div class="wk-ai">${weekAiHtml(cached)}</div><div class="hint">${esc(t('wk_ai_note'))}</div>`
        : `<button type="button" class="btn small" data-wk-ai="${iso}">${icon('message-circle', 13)}${esc(t('wk_ai'))}</button>`}</div>` : ''}</div>`;
  }
  function weekContext(iso) {
    const { days, evs } = weekData(iso), r = RISK[iso], tr = trendOf(iso), fr = state.lang === 'fr';
    const d = x => x.toLocaleDateString(wkLoc(), { day: '2-digit', month: '2-digit' });
    const lines = [`${fr ? 'PAYS' : 'COUNTRY'} : ${countryName(iso) || iso}.` + (r ? ` ${fr ? 'Niveau de risque Angor' : 'Angor risk level'} : ${r.level}/5 (${riskLabel(r.level)}).` : '')
      + (tr ? ` ${fr ? 'Tendance' : 'Trend'} : ${t('trend_' + tr.kind)} (${fr ? 'variation du risque' : 'risk change'} ${tr.d7 > 0 ? '-' : '+'}${Math.abs(tr.d7)} ${fr ? 'points sur 7 jours' : 'points over 7 days'}).` : '')];
    const adv = Object.entries((r && r.advisories) || {}).map(([src, a]) => `[${src}] ${fr ? 'niveau' : 'level'} ${a.level}/${a.scale || 4}${a.label ? ' – ' + a.label : ''}`);
    if (adv.length) lines.push((fr ? 'AVIS OFFICIELS : ' : 'OFFICIAL ADVISORIES: ') + adv.join(' ; '));
    lines.push(`${fr ? 'FAITS DES 7 DERNIERS JOURS' : 'EVENTS OF THE LAST 7 DAYS'} (${d(days[0])} – ${d(days[6])}), ${fr ? 'du plus grave au moins grave' : 'most serious first'} :`);
    evs.slice().sort((a, b) => b.severity - a.severity || b._t - a._t).slice(0, 40).forEach(e => {
      const title = (fr ? e.title_fr : e.title_en) || e.title;
      lines.push(`- ${d(new Date(e._t))} · ${sevLabel(e.severity)} · ${catLabel(e.category)}${e.place ? ' · ' + e.place : ''} · « ${String(title).slice(0, 200)} » [${srcNames(e).slice(0, 3).join(', ') || e.source || 'Angor'}]`);
    });
    return lines.join('\n');
  }
  async function weekAi(iso, btn) {
    btn.disabled = true; btn.textContent = t('wk_ai_busy');
    try {
      WEEK_AI[iso] = await aiCall('brief', t('wk_q', countryName(iso) || iso), weekContext(iso));
      const box = btn.closest('.wk-ai-box');
      if (box) box.innerHTML = `<div class="wk-ai">${weekAiHtml(WEEK_AI[iso])}</div><div class="hint">${esc(t('wk_ai_note'))}</div>`;
    } catch (e) { btn.textContent = t('wk_ai_fail'); }
  }
  function trendSection(iso) {
    const p = PULSE[iso], tr = trendOf(iso), r = RISK[iso]; if (!p && !r) return '';
    const fmt = v => v == null ? '—' : (v > 0 ? '+' : '') + v;
    return `<div class="d-sec"><h3>${icon('activity', 14)} ${t('trend_title')}</h3>
      <div class="pulse-big">${r ? `<span class="pv" style="background:${riskColor(r.level)}">${r.level}</span>` : ''}
        <div><div class="name">${esc(r ? riskLabel(r.level) : '—')}${tr ? ` · <span class="trend-chip ${tr.kind}">${TREND_ICON[tr.kind]} ${esc(t('trend_' + tr.kind))}</span>` : ''}</div>
        ${p && p.d7 != null ? `<div class="desc">${esc(t('trend_line', fmt(p.d7 == null ? null : -p.d7), fmt(p.d30 == null ? null : -p.d30)))}</div>` : ''}</div></div>
      ${p && p.spark ? spark(p.spark.map(v => 100 - v)) : ''}
      ${!tr ? `<div class="hint">${t('trend_na')}</div>` : ''}
      ${p && (p.drivers || []).length ? `<div class="small"><strong>${t('trend_drivers')}</strong></div><ul class="plain">${p.drivers.map(d => `<li>${esc(driverText(d))}</li>`).join('')}</ul>` : ''}
      <div class="hint">${t('trend_hint')}</div></div>`;
  }

  function admText(code) {
    if (!code) return '';
    return `${t('adm_rel')[code[0]] || ''}, ${t('adm_cred')[code[1]] || ''}`;
  }
  function admBadge(e, big) {
    if (!e.admiralty) return '';
    const c = e.admiralty, cls = 'adm adm-' + c[0].toLowerCase() + (big ? ' big' : '');
    return `<span class="${cls}" title="${esc(t('adm_title') + ' : ' + c + ' – ' + admText(c))}">${esc(c)}</span>`;
  }
  const verBadge = e => e.verified && e.verified.status !== 'false' ? `<span class="tag verified" title="${esc(t('verified'))}">${icon('badge-check', 11)} ${esc(t('verified'))}</span>` : '';
  function toggleWatch(iso) {
    if (state.watch.has(iso)) { state.watch.delete(iso); toast(t('watch_removed')); } else { state.watch.add(iso); toast(t('watch_added')); }
    persist(); renderCountries(); reopenDrawer(); if (state.onlyWatch) refresh();
  }
  function copyText(text, msg, ms) {
    const done = () => toast(msg, ms || 4000);
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(done, () => fallbackCopy(text, done));
    else fallbackCopy(text, done);
  }
  function fallbackCopy(text, done) {
    const ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); } catch (e) { /* copie impossible */ }
    ta.remove(); done();
  }
  /** Paramètres d'URL décrivant la vue courante (période, filtres, calques, carte, fiche ouverte). */
  function viewParams() {
    const P = new URLSearchParams();
    if (state.range) { P.set('from', state.range.from); P.set('to', state.range.to); } else P.set('h', String(state.hours));
    const sev = [1, 2, 3, 4].filter(x => state.sev[x]).join(''); if (sev !== '1234') P.set('sev', sev);
    if (state.cats.size < Object.keys(TAX.categories).length) P.set('cats', [...state.cats].join(','));
    if (state.hideAuto) P.set('auto', '0');
    if (!state.reliable) P.set('fiable', '0');
    if (state.onlyVerified) P.set('verified', '1');
    if (state.onlyWatch) { P.set('watch', '1'); if (state.watch.size) P.set('watchlist', [...state.watch].join(',')); }
    if (state.countryLayer !== 'risk') P.set('layer', state.countryLayer);
    if (state.basemap !== 'detail') P.set('base', state.basemap);
    if (state.tab !== 'alerts') P.set('tab', state.tab);
    const c = map.getCenter(); P.set('m', `${c.lat.toFixed(3)},${L.Util.wrapNum(c.lng, [-180, 180], true).toFixed(3)},${map.getZoom()}`);
    if (state.crisisFocus) P.set('focus', state.crisisFocus);
    if (state.drawer && !$('#drawer').hidden) P.set({ event: 'e', country: 'c', crisis: 'k' }[state.drawer.kind] || 'x', state.drawer.id || '');
    P.delete('x');
    return P.toString();
  }
  const viewUrl = () => location.origin + location.pathname + '?' + viewParams();
  function renderViews() {
    const views = store.get('vs-views', []);
    $('#views-pop').innerHTML = `<div class="card-title">${t('views_title')}</div>
      <form id="view-form" class="view-form"><input class="field" id="view-name" maxlength="60" placeholder="${esc(t('view_ph'))}"><button class="btn primary small" type="submit">${icon('bookmark', 13)}${esc(t('view_save'))}</button></form>
      ${views.length ? `<ul class="views-list">${views.map((v, i) => `<li><a href="?${esc(v.q)}" data-view="${i}">${esc(v.name)}</a>
        <button class="icon-btn small" data-vlink="${i}" title="${esc(t('view_link'))}">${icon('link', 13)}</button><button class="icon-btn small" data-vdel="${i}" title="${esc(t('delete'))}">${icon('trash-2', 13)}</button></li>`).join('')}</ul>` : `<p class="hint">${t('views_empty')}</p>`}`;
  }
  function bindShare() {
    $('#btn-share').innerHTML = icon('share-2', 15) + `<span>${esc(t('share'))}</span>`;
    $('#btn-views').innerHTML = icon('bookmark', 15) + `<span>${esc(t('views'))}</span>`;
    $('#btn-share').addEventListener('click', () => { const u = viewUrl(); history.replaceState(null, '', '?' + viewParams()); copyText(u, t('share_done')); });
    $('#btn-views').addEventListener('click', ev => { ev.stopPropagation(); const pop = $('#views-pop'); pop.hidden = !pop.hidden; if (!pop.hidden) { renderViews(); $('#view-name').focus(); } });
    $('#views-pop').addEventListener('submit', ev => {
      ev.preventDefault();
      const name = $('#view-name').value.trim() || `${periodLabel()} – ${new Date().toLocaleDateString()}`;
      const views = store.get('vs-views', []); views.unshift({ name, q: viewParams() }); store.set('vs-views', views.slice(0, 30));
      renderViews(); toast(t('view_saved'));
    });
    $('#views-pop').addEventListener('click', ev => {
      ev.stopPropagation();
      const views = store.get('vs-views', []);
      const del = ev.target.closest('[data-vdel]'), lk = ev.target.closest('[data-vlink]');
      if (del) { views.splice(+del.dataset.vdel, 1); store.set('vs-views', views); renderViews(); }
      else if (lk) copyText(location.origin + location.pathname + '?' + views[+lk.dataset.vlink].q, t('share_done'));
    });
    document.addEventListener('click', ev => { if (!ev.target.closest('#views-pop') && !ev.target.closest('#btn-views')) $('#views-pop').hidden = true; });
  }
  /* Mode analyste (?analyste=1) : valider, infirmer ou corriger un incident ; décisions gardées dans ce navigateur
     puis exportées en config/verified.json (publiées par le robot à la collecte suivante). */
  const LOCAL_V = store.get('vs-verified-local', {});
  /* v0.92 : un administrateur connecté enregistre ses décisions en ligne (table analyst_verdicts) : le robot les applique
     et les publie à la collecte suivante, sans export ni publier.bat. Sinon, ou en cas d'échec : ce navigateur + export. */
  const REMOTE_V = store.get('vs-verified-remote', {});
  const canSaveOnline = () => !!(window.AngorAccount && window.AngorAccount.session && ACC.profile && ACC.profile.role === 'admin' && ACC.profile.status === 'approved');
  async function saveOnline(id, v) {
    const A = window.AngorAccount;
    if (!v) { await A.rest(`analyst_verdicts?event_id=eq.${encodeURIComponent(id)}`, { method: 'DELETE' }); return; }
    await A.rest('analyst_verdicts?on_conflict=event_id', { method: 'POST', headers: { Prefer: 'resolution=merge-duplicates,return=minimal' },
      body: { event_id: id, status: v.status, severity: v.severity || null, category: v.category || null, note: v.note || null, decided_at: new Date().toISOString() } });
  }
  const decisionOf = id => LOCAL_V[id] || REMOTE_V[id] || ((D && D.verified) || {})[id] || null;
  /** File de validation (v0.92, plan P0 n° 17) : fiches graves récentes sans décision, pré-triées. */
  const AQ_TARGET_H = { 4: 2, 3: 6 };
  function queueItems() {
    const since = Date.now() - 72 * 3600e3;
    return EVENTS.filter(e => (e.severity >= 3 || (e.relu_ia && e.relu_ia.doute)) && e._t >= since && !e.hist && !decisionOf(e.id) && !(e.verified && e.verified.status)).map(e => {
      const letter = (e.admiralty || 'F')[0], indep = (e.corroboration || {}).independent || 0;
      const corro = (e.tags || []).includes('multi-source') || indep >= 2;
      const sugg = e.relu_ia && e.relu_ia.doute ? 'doubt' : corro || 'AB'.includes(letter) ? 'ok' : isAuto(e) && 'DEF'.includes(letter) && e.confidence !== 'high' ? 'doubt' : 'check';
      const ageH = (Date.now() - Date.parse(e.first_seen || e.date)) / 3600e3;
      return { e, corro, sugg, ageH, late: ageH > (AQ_TARGET_H[e.severity] || 6) };
    }).sort((a, b) => a.corro - b.corro || b.e.severity - a.e.severity || b.ageH - a.ageH);
  }
  function decidedToday() {
    const d = new Date().toISOString().slice(0, 10);
    return [...Object.values(LOCAL_V), ...Object.values(REMOTE_V)].filter(v => v && v.date === d).length;
  }
  function openQueue() {
    const items = queueItems(), late = items.filter(x => x.late).length;
    openDrawer(`<div class="d-head"><h2 class="d-title">${icon('clipboard-check', 20)} ${esc(t('aq_title'))}</h2>
        <div class="hint">${esc(t('aq_stats', items.length, late, decidedToday()))}</div><p class="hint">${esc(t('aq_hint'))}</p></div>
      <div class="d-sec">${items.length ? `<ul class="aq-list">${items.slice(0, 80).map(({ e, sugg, ageH, late }) => `<li class="aq-item${late ? ' late' : ''}">
        <button class="aq-t" data-event="${esc(e.id)}"><span class="dot" style="background:${sevColor(e.severity)}"></span>${ttl(e)}</button>
        <div class="aq-m">${esc([sourceLabel(e), e.admiralty, e.place || countryName(e.country), ago(e.first_seen || e.date)].filter(Boolean).join(' · '))}${late ? ` · <strong class="aq-late">${esc(t('aq_late'))}</strong>` : ''}</div>
        <div class="aq-s ${sugg}">${esc(t('aq_sugg')[sugg])}${e.relu_ia && e.relu_ia.motif ? ` · ${esc(t('aq_ia'))} <span class="aq-ia" translate="no">${esc(e.relu_ia.motif)}</span>` : ''}</div>
        <div class="aq-b"><button class="btn small primary" data-aq="verified" data-id="${esc(e.id)}">${icon('check', 13)}${esc(t('an_valid'))}</button>
          <button class="btn small danger" data-aq="false" data-id="${esc(e.id)}">${icon('circle-x', 13)}${esc(t('an_false'))}</button>
          <button class="btn small ghost" data-event="${esc(e.id)}">${icon('pencil', 13)}${esc(t('an_fix'))}</button></div></li>`).join('')}</ul>`
        : `<p class="empty">${esc(t('aq_empty'))}</p>`}</div>`, 'queue');
  }
  function applyDecision(e, v) {
    if (!e._orig) e._orig = { severity: e.severity, category: e.category, title: e.title, verified: e.verified, admiralty: e.admiralty, confidence: e.confidence };
    const o = e._orig;
    Object.assign(e, { severity: o.severity, category: o.category, title: o.title, verified: o.verified, admiralty: o.admiralty, confidence: o.confidence });
    e._false = false;
    if (!v) return;
    if (v.status === 'false') { e._false = true; e.verified = null; if (e.admiralty) e.admiralty = e.admiralty[0] + '5'; return; }
    if (v.severity) e.severity = +v.severity;
    if (v.category && TAX.categories[v.category]) e.category = v.category;
    e.verified = { status: v.status, note: v.note || '', date: v.date || '' };
    e.confidence = 'high';
    if (e.admiralty) e.admiralty = e.admiralty[0] + '1';
  }
  function applyLocalDecisions() {
    // décisions en ligne déjà publiées par le robot : plus besoin de les rejouer ici
    Object.keys(REMOTE_V).forEach(id => { if (((D && D.verified) || {})[id] || Date.now() - Date.parse(REMOTE_V[id].date || 0) > 3 * 864e5) delete REMOTE_V[id]; });
    store.set('vs-verified-remote', REMOTE_V);
    EVENTS.forEach(e => { const v = LOCAL_V[e.id] || REMOTE_V[e.id]; if (v || e._orig) applyDecision(e, v); });
  }
  function analystPanel(e) {
    const v = decisionOf(e.id);
    const sevOpts = [1, 2, 3, 4].map(s => `<option value="${s}"${s === e.severity ? ' selected' : ''}>${esc(sevLabel(s))}</option>`).join('');
    const catOpts = Object.keys(TAX.categories).map(k => `<option value="${k}"${k === e.category ? ' selected' : ''}>${esc(catLabel(k))}</option>`).join('');
    return `<div class="d-sec analyst-panel"><h3>${icon('clipboard-check', 14)} ${t('an_mode')}${v ? ` · <span class="an-st an-${v.status}">${esc(t('an_status')[v.status])}</span>` : ''}</h3>
      ${LOCAL_V[e.id] ? `<div class="hint">${t('an_local')}</div>` : ''}
      <div class="an-grid"><label>${t('an_sev')}<select class="field" id="an-sev">${sevOpts}</select></label><label>${t('an_cat')}<select class="field" id="an-cat">${catOpts}</select></label></div>
      <input class="field" id="an-note" maxlength="300" placeholder="${esc(t('an_note'))}" value="${esc((v && v.note) || '')}">
      <div class="site-actions"><button class="btn primary small" data-an="verified" data-id="${esc(e.id)}">${icon('check', 13)}${t('an_valid')}</button>
        <button class="btn small" data-an="corrected" data-id="${esc(e.id)}">${icon('pencil', 13)}${t('an_fix')}</button>
        <button class="btn small danger" data-an="false" data-id="${esc(e.id)}">${icon('circle-x', 13)}${t('an_false')}</button>
        ${LOCAL_V[e.id] ? `<button class="btn small ghost" data-an="reset" data-id="${esc(e.id)}">${t('an_reset')}</button>` : ''}</div></div>`;
  }
  async function analystAction(kind, id, fromQueue) {
    const e = EVENTS.find(x => x.id === id); if (!e) return;
    let v = null;
    if (kind !== 'reset') {
      v = { status: kind, note: (!fromQueue && $('#an-note') || {}).value || '', date: new Date().toISOString().slice(0, 10) };
      if (kind === 'corrected') { v.severity = +$('#an-sev').value; v.category = $('#an-cat').value; }
    }
    let online = false;
    if (canSaveOnline()) {
      try { await saveOnline(id, v); online = true; } catch (err) { toast(t('aq_remote_fail'), 6000); }
    }
    if (online) { if (v) REMOTE_V[id] = v; else delete REMOTE_V[id]; delete LOCAL_V[id]; store.set('vs-verified-remote', REMOTE_V); if (v) toast(t('aq_remote'), 4000); }
    else if (v) LOCAL_V[id] = v; else delete LOCAL_V[id];
    store.set('vs-verified-local', LOCAL_V);
    applyDecision(e, v);
    renderAll(); renderAnalystBar();
    if (fromQueue) openQueue(); else openEvent(id, false);
  }
  function renderAnalystBar() {
    let bar = $('#analyst-bar');
    if (!state.analyst) { if (bar) bar.remove(); return; }
    if (!bar) { bar = document.createElement('div'); bar.id = 'analyst-bar'; bar.className = 'analyst-bar'; $('.map-wrap').appendChild(bar);
      bar.addEventListener('click', ev => {
        if (ev.target.closest('#an-export')) exportVerified();
        if (ev.target.closest('#an-queue')) openQueue();
        if (ev.target.closest('#an-exit')) { state.analyst = false; store.set('vs-analyst', false); renderAnalystBar(); renderAll(); reopenDrawer(); }
      }); }
    const n = Object.keys(LOCAL_V).length;
    bar.title = t('an_hint');
    bar.innerHTML = `${icon('clipboard-check', 15)}<strong>${t('an_mode')}</strong>
      <button class="btn small" id="an-queue">${esc(t('aq_btn', queueItems().length))}</button>
      <button class="btn small primary" id="an-export">${icon(window.showSaveFilePicker ? 'save' : 'download', 13)}${esc(window.showSaveFilePicker ? t('an_save', n) : t('an_export', n))}</button><button class="btn small ghost" id="an-exit">${esc(t('an_exit'))}</button>`;
  }
  function idb() {
    return new Promise((res, rej) => { const r = indexedDB.open('angor', 1); r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
  }
  async function idbGet(k) { const db = await idb(); return new Promise(res => { const q = db.transaction('kv').objectStore('kv').get(k); q.onsuccess = () => res(q.result); q.onerror = () => res(null); }); }
  async function idbSet(k, v) { const db = await idb(); return new Promise(res => { const tx = db.transaction('kv', 'readwrite'); tx.objectStore('kv').put(v, k); tx.oncomplete = () => res(); tx.onerror = () => res(); }); }
  async function exportVerified() {
    const events = Object.assign({}, (D && D.verified) || {}, LOCAL_V);
    const out = { _comment: 'Décisions de l’analyste Angor (mode analyste de la carte). status : verified | corrected | false.', events };
    const text = JSON.stringify(out, null, 2);
    // Chrome / Edge : écrit directement dans config/verified.json (fichier choisi la première fois)
    if (window.showSaveFilePicker) {
      try {
        let h = await idbGet('verified-handle').catch(() => null);
        if (h && (await h.queryPermission({ mode: 'readwrite' })) !== 'granted' && (await h.requestPermission({ mode: 'readwrite' })) !== 'granted') h = null;
        if (!h) { h = await window.showSaveFilePicker({ suggestedName: 'verified.json', types: [{ description: 'JSON', accept: { 'application/json': ['.json'] } }] }); await idbSet('verified-handle', h); }
        const w = await h.createWritable(); await w.write(text); await w.close();
        toast(t('an_saved'), 8000); return;
      } catch (e) { if (e && e.name === 'AbortError') return; /* sinon : téléchargement classique */ }
    }
    const blob = new Blob([text], { type: 'application/json' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'verified.json';
    document.body.appendChild(a); a.click(); a.remove(); toast(t('an_done'), 8000);
  }


  /* ------------------------------------------------------------------ go / no-go guidé */
  const GNG = window.AngorGNG || null;
  /** Boutons d'action ajoutés sous une réponse du Travel buddy : surveiller le trajet, go/no-go guidé. */
  function buddyExtras(det, intents) {
    const btns = [];
    const cs = det.cities || [];
    if (intents.includes('route') && cs.length >= 2 && cs[0].iso === cs[1].iso) {
      const data = esc(JSON.stringify({ name: cs[0].name + ' – ' + cs[1].name, points: [[cs[0].lat, cs[0].lon], [cs[1].lat, cs[1].lon]] }));
      btns.push(`<button class="btn small" data-buddy-corridor="${data}">⟿ ${esc(t('cor_watch'))}</button>`);
    }
    if (GNG && det.isos.length) btns.push(`<button class="btn small" data-gng-start="${det.isos[0]}"${cs[0] ? ` data-gng-city="${esc(cs[0].name)}"` : ''}>${icon('clipboard-check', 13)}${esc(t('gng_open'))}</button>`);
    return btns.length ? `<div class="site-actions buddy-actions">${btns.join('')}</div>` : '';
  }
  function gngForm(iso, city) {
    const lang = state.lang, d0 = new Date(Date.now() + 7 * 864e5).toISOString().slice(0, 10), d1 = new Date(Date.now() + 11 * 864e5).toISOString().slice(0, 10);
    const opts = Object.values(countryProps).sort((a, b) => a['name_' + lang].localeCompare(b['name_' + lang]))
      .map(p => `<option value="${p.iso2}"${p.iso2 === iso ? ' selected' : ''}>${esc(p['name_' + lang])}</option>`).join('');
    const saved = store.get('vs-gng', {});
    $('#gng-panel').innerHTML = `<div class="buddy-head"><h3>${esc(t('gng_title'))}</h3></div><p class="hint">${esc(t('gng_intro'))}</p>
      <form id="gng-form" class="gng-form">
        <label>${esc(t('gng_country'))}<select class="field" name="iso">${opts}</select></label>
        <label>${esc(t('gng_city'))}<input class="field" name="city" value="${esc(city || '')}" list="gng-cities"></label>
        <label>${esc(t('gng_from'))}<input class="field" type="date" name="from" value="${d0}"></label>
        <label>${esc(t('gng_to'))}<input class="field" type="date" name="to" value="${d1}"></label>
        ${GNG.QUESTIONS.map(q => `<label class="wide">${esc(lang === 'fr' ? q.fr : q.en)}<select class="field" name="${q.id}">${q.opts.map(o => `<option value="${o[0]}"${(saved[q.id] || GNG.DEFAULTS[q.id]) === o[0] ? ' selected' : ''}>${esc(lang === 'fr' ? o[1] : o[2])}</option>`).join('')}</select></label>`).join('')}
        <div class="site-actions wide"><button class="btn primary" type="submit">${esc(t('gng_eval'))}</button><button class="btn" type="button" id="gng-cancel">${esc(t('gng_cancel'))}</button></div>
      </form><datalist id="gng-cities"></datalist>`;
    $('#gng-cities').innerHTML = CITY_INDEX.filter(c => c.iso === iso).slice(0, 50).map(c => `<option value="${esc(c.name)}">`).join('');
  }
  async function openGng(iso, city) {
    if (!GNG) return;
    await ensureBuddyData();
    await new Promise(r => ensureCalendar(r));
    iso = iso || (state.drawer && state.drawer.kind === 'country' ? state.drawer.id : '') || buddy.lastIso || 'FR';
    gngForm(iso, city);
    $('#gng-panel').hidden = false; $('#buddy-log').hidden = true; $('#buddy-suggest').hidden = true; $('#buddy-form').hidden = true;
    $('#gng-panel').scrollIntoView({ block: 'start' });
  }
  function closeGng() { $('#gng-panel').hidden = true; $('#buddy-log').hidden = false; $('#buddy-suggest').hidden = false; $('#buddy-form').hidden = false; }
  function gngResultHtml(f, th, res) {
    const lang = state.lang, fr = lang === 'fr';
    const q = new URLSearchParams({ c: f.iso, from: f.from, to: f.to, p: res.answers.profile, g: GNG.encode(res.answers) });
    if (f.city) q.set('city', f.city);
    return `<h4>${flagImg(f.iso)}${esc(countryName(f.iso))}${f.city ? ' · ' + esc(f.city) : ''} — ${esc(t('gng_title'))}</h4>
      <div class="gng-res"><div class="gng-dec" style="border-color:${res.color}"><span class="dl" style="background:${res.color}"></span><strong>${esc(res.label)}</strong></div>
        <div class="gng-grid">${GNG.matrix(res.T, res.V, lang, 170)}<div class="gng-nums"><div><span>${esc(t('gng_threat'))}</span><strong>${res.T}/5</strong></div>
          <div><span>${esc(t('gng_vuln'))}</span><strong>${res.V}/5</strong></div><div><span>${esc(t('gng_resid'))}</span><strong>${res.R}/25</strong></div></div></div></div>
      ${res.note ? `<p><strong>${esc(res.note)}</strong></p>` : ''}
      <p><strong>${esc(t('gng_factors'))}</strong></p>${li(th.factors.map(esc))}
      <p><strong>${esc(t('gng_conditions'))}</strong></p>${res.conditions.length ? li(res.conditions.map(esc)) : `<p>${esc(t('gng_noconds'))}</p>`}
      <div class="site-actions buddy-actions"><a class="btn small primary" href="brief.html?${q.toString()}" target="_blank" rel="noopener">${icon('file-text', 13)}${esc(t('gng_brief'))}</a>
        ${AI_URL ? `<button class="btn small" data-gng-ai="${esc(JSON.stringify({ iso: f.iso, city: f.city, from: f.from, to: f.to, T: res.T, V: res.V, R: res.R, label: res.label, cond: res.conditions, factors: th.factors }))}">${esc(t('gng_ai'))}</button>` : ''}</div>
      <p class="muted">${esc(t('gng_disclaimer'))}</p>`;
  }
  function evalGng(form) {
    const fd = Object.fromEntries(new FormData(form).entries());
    const f = { iso: fd.iso, city: (fd.city || '').trim(), from: fd.from, to: fd.to };
    const answers = {}; GNG.QUESTIONS.forEach(q => { answers[q.id] = fd[q.id]; });
    store.set('vs-gng', answers);
    const cp = f.city ? cityPoint(f.city) : null;
    const th = GNG.threat({ iso: f.iso, point: cp && cp[3] === f.iso ? { lat: cp[0], lon: cp[1] } : null, from: f.from, to: f.to, lang: state.lang });
    const res = GNG.evaluate(answers, th, state.lang);
    buddy.log.push({ role: 'user', text: `${t('gng_title')} : ${countryName(f.iso)}${f.city ? ' (' + f.city + ')' : ''}, ${f.from} → ${f.to}` });
    buddy.log.push({ role: 'assistant', html: gngResultHtml(f, th, res), text: `${res.label} (M${res.T} × V${res.V})`, mode: 'local' });
    closeGng(); renderBuddy();
  }
  async function gngAi(data) {
    buddy.busy = true; renderBuddy();
    const c = collect(data.iso, { cities: [], isos: [data.iso] }, ['security', 'route']);
    const cal = ((window.VS_CALENDAR || {}).events || []).filter(e => e.iso === data.iso && e.d >= data.from && e.d <= data.to).map(e => `AGENDA: ${e.d} ${e.t_fr}`).join('\n');
    const q = `Évaluation go/no-go : ${countryName(data.iso)}${data.city ? ' (' + data.city + ')' : ''}, du ${data.from} au ${data.to}. Menace ${data.T}/5, vulnérabilité ${data.V}/5, risque résiduel ${data.R}/25. Décision calculée : ${data.label}. Facteurs : ${data.factors.join(' ; ')}. Conditions : ${data.cond.join(' ; ') || 'aucune'}.`;
    try {
      const answer = await aiCall('gonogo', q, contextText(c) + (cal ? '\n' + cal : ''));
      buddy.log.push({ role: 'assistant', html: mdToHtml(answer), text: answer, mode: 'ai' });
    } catch (e) { buddy.log.push({ role: 'assistant', html: `<p class="muted">${esc(t('buddy_ai_down'))}</p>`, mode: 'local' }); }
    buddy.busy = false; renderBuddy();
  }
  function bindGng() {
    $('#gng-open').innerHTML = icon('clipboard-check', 13) + esc(t('gng_open'));
    $('#gng-open').hidden = !GNG;
    $('#gng-open').addEventListener('click', () => openGng());
    $('#gng-panel').addEventListener('submit', ev => { ev.preventDefault(); evalGng(ev.target); });
    $('#gng-panel').addEventListener('click', ev => { if (ev.target.closest('#gng-cancel')) closeGng(); });
    $('#gng-panel').addEventListener('change', ev => { if (ev.target.name === 'iso') $('#gng-cities').innerHTML = CITY_INDEX.filter(c => c.iso === ev.target.value).slice(0, 50).map(c => `<option value="${esc(c.name)}">`).join(''); });
  }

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
        parts.push(li(Object.entries(c.adv).map(([s, a]) => `<strong>${esc(s)}</strong> : ${esc(a.label || '')}`)));
        if (meae && (meae.excerpt || []).length) parts.push(`<blockquote>${meae.excerpt.slice(0, 3).map(x => `« ${esc(x)} »`).join('<br>')}</blockquote>`);
      }
      if (all.includes('route')) {
        if (c.corridor) parts.push(`<p><strong>${esc(c.corridor.from)} → ${esc(c.corridor.to)}</strong> (~${c.corridor.km} km ${fr ? 'à vol d\'oiseau' : 'as the crow flies'})</p>`);
        parts.push(`<p><strong>${fr ? 'Recommandations' : 'Recommendations'}</strong></p>` + li(routeAdvice(c.level || 2).map(esc)));
      }
      if (all.includes('security') || all.includes('route')) {
        parts.push(`<p><strong>${fr ? 'Incidents récents' : 'Recent incidents'} (30 ${fr ? 'j' : 'd'}${c.corridor ? (fr ? ', le long de l\'axe' : ', along the route') : ''}) : ${c.nEvents}</strong></p>`
          + li(c.events.slice(0, 5).map(e => `<a href="#" data-buddy-event="${esc(e.id)}">${esc(e.title)}</a> <span class="muted">— ${esc(e.place || '')}, ${esc(when(e))}</span>`)));
      }
      if (all.includes('dress') || all.includes('women')) parts.push(`<p><strong>${fr ? 'Tenue' : 'Dress'}</strong></p>` + li((g.tenue || []).map(esc)));
      if (all.includes('women')) parts.push(`<p><strong>${fr ? 'Voyageuses' : 'Women travellers'}</strong></p>` + li((g.voyageuses || []).map(esc)));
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
        + li(c.upcoming.map(e => `${esc(fmtDay(e.date.slice(0, 10)))} — <a href="#" data-buddy-event="${esc(e.id)}">${esc(e.title)}</a>`)));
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
    return `<h4>${esc(fr ? 'Que faire ?' : 'What to do?')} — ${esc(e.title)}</h4>${near ? `<p>${esc(fr ? 'Vos sites concernés : ' : 'Your sites affected: ')}${near}</p>` : ''}${li(w.map(esc))}`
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

  /* ------------------------------------------------------------------ mode visiteur (v0.21)
     Sans compte validé, seule la carte des évènements s'affiche : pas de panneau, de filtres, de couches, de fiches pays ni
     de détail (une bulle résume l'évènement et invite à se connecter). Les comptes ne sont actifs que si Supabase est
     configuré (sinon, usage local : outil complet). « vs-member » mémorise sur l'appareil qu'un compte validé s'y est
     connecté, pour éviter un affichage visiteur à chaque ouverture ; il est effacé à la déconnexion (account.js). */
  const GUEST = { on: false, pending: false };
  (function guestInitial() {
    const A = window.AngorAccount, V = window.AngorVault;
    if (!A || !A.enabled) return;
    if (V && V.active) { GUEST.on = V.mode !== 'member'; GUEST.pending = V.mode === 'pending'; }   // décision du coffre (accès réel aux données)
    else GUEST.on = !A.session || !store.get('vs-member', false);
    if (!GUEST.on) return;
    Object.assign(state, { hours: 168, range: null, sev: { 1: true, 2: true, 3: true, 4: true }, cats: new Set(Object.keys(TAX.categories)),
      onlySites: false, onlyOngoing: false, onlyVerified: false, onlyWatch: false, hideAuto: false, reliable: true, crisisFocus: null,
      analyst: false, tab: 'alerts', localSites: [], localCorridors: [] });
  })();
  function applyGuest() {
    document.body.classList.toggle('guest', GUEST.on);
    let cta = $('#guest-cta');
    if (!GUEST.on) { if (cta) cta.remove(); return; }
    map.removeLayer(riskLayer); map.removeLayer(sitesLayer);
    if (!cta) { cta = document.createElement('div'); cta.id = 'guest-cta'; cta.className = 'guest-cta'; $('.top-right').prepend(cta); }
    cta.innerHTML = GUEST.pending
      ? `<a class="btn ghost" href="compte.html">${icon('clock', 15)}<span>${esc(t('g_pending'))}</span></a>`
      : `<a class="btn ghost g-signup" href="compte.html?mode=signup">${esc(t('g_signup'))}</a><a class="btn primary" href="compte.html">${icon('log-in', 15)}<span>${esc(t('g_login'))}</span></a>`;
    let tag = $('#guest-tag');
    if (!tag) { tag = document.createElement('span'); tag.id = 'guest-tag'; tag.className = 'guest-tag'; $('.brand').appendChild(tag); }
    const gm = D && D.guest_mode, gs = (D && D.guest_scope) || {};
    tag.textContent = gm === 'teaser' ? t('g_teaser').replace('{d}', gs.days || 3) : gm === 'off' ? t('g_off') : t('g_tag');
    if (gm === 'off' && !GUEST.pending && !$('#guest-off')) {   // carte réservée : invitation au centre de la carte
      const box = document.createElement('div');
      box.id = 'guest-off';
      box.setAttribute('style', 'position:absolute;inset:0;z-index:500;display:grid;place-items:center;pointer-events:none;padding:16px');
      box.innerHTML = `<div style="pointer-events:auto;max-width:420px;background:var(--surface,#fff);color:var(--ink,#13263D);border-radius:16px;padding:22px;box-shadow:0 12px 40px rgba(0,0,0,.25)">
        <h2 style="margin:0 0 8px;font-size:19px">${esc(t('g_off'))}</h2><p style="margin:0 0 14px">${esc(t('g_off_text'))}</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap"><a class="btn primary" href="compte.html">${esc(t('g_login'))}</a><a class="btn ghost" href="compte.html?mode=signup">${esc(t('g_signup'))}</a></div></div>`;
      (document.getElementById('map') || document.body).appendChild(box);
    }
  }
  /** Changement de statut (connexion validée, déconnexion, compte non validé) : on recharge la carte dans le bon mode. */
  function setMember(ok) {
    store.set('vs-member', ok);
    if (ok === GUEST.on) { location.reload(); return true; }   // membre affiché en visiteur, ou l'inverse
    return false;
  }
  function guestPopup(e) {
    const place = e.place || countryName(e.country) || t('at_sea');
    L.popup({ className: 'vs-gpop', maxWidth: 300, minWidth: 240, offset: [0, -10], autoPanPadding: [20, 70] }).setLatLng([e.lat, e.lon]).setContent(`
      <div class="gp"><div class="gp-k"><span class="gp-ico" style="--c:${sevColor(e.severity)}">${icon(cat(e.category).icon, 14)}</span><span>${esc(catLabel(e.category))}</span>
        <span class="gp-sev" style="--c:${sevColor(e.severity)}">${esc(sevLabel(e.severity))}</span></div>
        <div class="gp-t">${ttl(e)}</div><div class="gp-m">${icon('map-pin', 12)} ${esc(place)} · ${esc(when(e))}</div>
        <div class="gp-lock">${icon('lock', 13)}<span>${esc(t('g_more'))}</span></div>
        <div class="gp-b"><a class="btn small ghost" href="compte.html?mode=signup">${esc(t('g_signup'))}</a><a class="btn small primary" href="compte.html">${esc(t('g_login'))}</a></div></div>`).openOn(map);
  }

  /* ------------------------------------------------------------------ démarrage */
  if (D && D.settings && D.settings.product_name) { $('#brand-name').textContent = D.settings.product_name; document.title = D.settings.product_name; }
  applyLocalDecisions();
  computeProximity();
  applyI18n();
  applyTheme();
  setTimeout(() => { const b = $('#boot'); if (b) b.classList.add('gone'); }, 1200);   // v0.152 : écran d'ouverture (repli CSS à 1,6 s)
  riskLayer.addTo(map); cluster.addTo(map); sitesLayer.addTo(map);
  applyGuest();
  bind();
  bindBuddy();
  buildMobileNav();
  bindLayersToggle();
  bindAutoTr();
  $('#btn-refresh').innerHTML = icon('refresh-cw', 17); $('#btn-refresh').title = t('rf_title');
  $('#btn-refresh').addEventListener('click', forceRefresh);
  const mapBridge = { map, esc, icon, flagImg, countryName, openDrawer, loadScript, countryAt: countryAtPoint,
    lang: () => state.lang, theme: () => state.theme, closeDrawer, closePanelMobile,
    enter: () => { map.removeLayer(riskLayer); $('#legend').hidden = true; },
    leave: () => { if (!map.hasLayer(riskLayer)) riskLayer.addTo(map); $('#legend').hidden = false; },
    showIncidents: b => { state.tab = 'alerts'; renderTabs(); closeDrawer(); map.flyToBounds(b, { padding: [40, 40], maxZoom: 8, duration: 0.8 }); } };
  if (window.AngorEW) window.AngorEW.init(mapBridge);
  if (window.AngorFS) window.AngorFS.init(mapBridge);
  if (state.tab === 'trends' || state.tab === 'reports') renderTabs();
  initAccount();
  offlineBar();
  renderAnalystBar();
  const mv = (PARAMS.get('m') || '').split(',').map(Number);
  if (mv.length === 3 && mv.every(isFinite)) map.setView([mv[0], mv[1]], mv[2]);
  ensureArchives(() => {
    renderAll();
    const ce = PARAMS.get('e'), cc = (PARAMS.get('c') || PARAMS.get('country') || '').toUpperCase(), ck = PARAMS.get('k');
    if (GUEST.on) { const ge = ce && EVENTS.find(x => x.id === ce); if (ge) { map.setView([ge.lat, ge.lon], Math.max(map.getZoom(), 6)); setTimeout(() => guestPopup(ge), 400); } return; }
    if (ck && CRISES.some(x => x.id === ck)) openCrisis(ck, mv.length !== 3);
    else if (ce && (EVENTS.some(x => x.id === ce) || olderPending())) openEvent(ce, !mv.length || mv.length !== 3);
    else if (cc && countryProps[cc]) openCountry(cc, mv.length !== 3);
  });
  const hash = decodeURIComponent(location.hash.slice(1));
  if (hash && countryProps[hash] && !GUEST.on) openCountry(hash);
  if (!D) {
    const el = $('#empty');
    el.innerHTML = `<div class="box"><h2>${t('empty_title')}</h2><p>${t('empty_body')}</p><p><code>python collecte.py</code></p><p>${t('empty_after')}</p></div>`;
    el.hidden = false;
  }
  window.addEventListener('resize', () => map.invalidateSize());
});
