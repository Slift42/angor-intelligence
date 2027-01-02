# Historique des versions

Format : une entrée par version, la plus récente en haut. Chaque entrée dit **ce qui change pour l'utilisateur**
puis, si besoin, **ce qui change pour le développeur** (fichiers, données, configuration). Le numéro de version
est dans `veille/__init__.py` (`__version__`) et s'affiche dans « État des sources ».

## v0.233 – Pré-alertes : une phrase, comprise en cinq secondes

**Utilisateur.**
- **Phrase type** en tête des pré-alertes et des situations en cours : « Une pré-alerte « Inondation » est en cours pour la zone Corse (France).
  Cela est dû à la convergence de deux indices : … ». Puis une ligne d'impact : hausse attendue, plateau, période. Les détails suivent.
- **Sources en liens courts** (« Sources : Franceinfo · La Dépêche ») ; le titre de l'article est en info-bulle et sur la page de preuves.
  Score sans parenthèse, lignes répétées retirées.
- **Indices trop éloignés** : la pré-alerte « Algérie, France » du 2 janvier réunissait deux indices à 1 103 km. Le calcul retirait les rayons
  des deux phénomènes (435 et 600 km). Un seul rayon compte désormais, et 100 km au plus d'un pays à l'autre. Les pré-alertes encore ouvertes
  sont relues ; les fautives passent dans « Écartés », sans e-mail.
- **Indices sans rapport** : une évacuation due à une avalanche ou à une crue ne nourrit plus le scénario sécuritaire ; l'état d'urgence d'un
  gouverneur américain ne vaut plus pour tout le pays.
- **Israël** : les alertes du Front intérieur (armée) sont lues, mais publiées seulement si la presse nationale ou une autre source rapporte une
  attaque dans les deux heures. Elles portent alors le nom de la source qui confirme.

**Développeur.** `phrases.prealert`, `TYPES`, `clue` ; `coordination.zone_name`, `impact_line`, `period`, `Line.links`, `RULES` ;
`coordination-anticipation.js` : `apart`, `BORDER_KM`, `NATURE`, `REGIONAL` ; `alertes_officielles.lire_canal`, `corroborer` (état
`alertes_attente`). Tests : `tests/test_prealerte_lisible_v0233.py`.

## v0.232 – Pré-alertes : ne plus rater une crise

**Utilisateur.** Le 2 janvier, pendant les attaques dans le Golfe, le scénario « Crise à l'étranger » restait au calme et « Mise à l'abri ou
évacuation » sous le seuil. Quatre causes, corrigées :
- **Indices officiels** : alerte d'un État à sa population, espace aérien fermé et avis de voyage durci comptent désormais dans les scénarios
  « Mise à l'abri ou évacuation », « Crise à l'étranger » et « Vols perturbés », avec leur preuve dans l'e-mail. Un seul de ces indices ne
  déclenche rien. Aucun réglage à refaire.
- **« À l'étranger »** veut dire hors des pays où travaillent vos équipes. Avant, suivre le Golfe le retirait de ce scénario.
- **Gravité d'après le bilan** : sans lecture par l'IA, une frappe à 58 morts restait « modérée ». Dix morts la portent à « élevée »,
  cinquante (sources concordantes) à « critique ». Jamais pour une épidémie, ni contre l'avis de l'IA.
- **IA arrêtée** : dans un pays en crise confirmée par une source officielle, un titre de presse non lu par l'IA compte à nouveau.

Chiffres qui n'étaient pas des bilans : âge d'une victime, « mère de 11 enfants », « 29 morts ou blessés », récapitulatif du mois. La Sierra
Nevada n'est plus au Nevada, « bombardeo » est une frappe, une vigilance crues sans nom de tronçon affiche son code. **Signaux à trier** :
l'onglet garde 72 heures et les pré-alertes en cours ; le reste va dans « Anciens ».

**Développeur.** `coordination-anticipation.js` : `officialIndices`, `EXTRA`, `indicatorsOf` (origines `officiel`, `ciel`, `avis`) ;
`coordination._data` ; `bilan_humain.plancher` (champ `severity_avant`), `_PAS_BILAN`, `_RECAP` ; `phrases.OFFICIEL`. Tests :
`tests/test_prealertes_crise_v0232.py`.

## v0.231 – Avis qui bougent, alertes officielles du Golfe, salle de crise

**Utilisateur.**
- **Avis officiels qui bougent** : chaque changement de niveau d'un des cinq gouvernements est daté à la minute du relevé. Liste sur 24 h,
  7 jours ou 30 jours dans « Mon briefing », historique dans la fiche pays, bandeau sur la carte quand un avis se durcit.
- **Contrôle croisé** : Angor signale un pays affiché « vigilance normale » par un gouvernement et déconseillé par deux autres au moins.
- **Espace aérien** : ce que la France (DGAC) demande à ses compagnies, pays par pays, avec la date de fin. Une seule phrase réunit la
  France, l'Europe (EASA) et les États-Unis (FAA).
- **Alertes officielles** : menace relevée, menace écartée, espace aérien fermé, lieux touchés, pour le Qatar et ses voisins (agence d'État
  QNA). Les ambassades américaines du Golfe sont ajoutées ; celles des pays en crise sont lues à chaque collecte. Ukraine : service de
  secours d'État.
- **Salle de crise** (`salle.html`) : pays choisis seuls ou par vous, alertes, avis, espace aérien, recommandation, fil des changements, note
  de relève, âge des sources, et un point de situation à copier.
- **Comparer des pays** (`comparer.html`) : deux ou trois pays côte à côte, puis les critères de départ et de retour, avec ce qu'Angor observe
  et ce que vous seul pouvez vérifier. C'est une recommandation motivée, pas un verdict.

Non couverts : avis aériens du Canada (site fermé aux robots), du Royaume-Uni et de l'Allemagne (pas de liste lisible par un robot).

**Développeur.** `veille/avis_journal.py` (états `avis_journal`, `avis_vus`, `avis_ecarts` ; remplace `pulse_adv_changes`), champ `lecture`
des avis FR et DE : une correction de notre lecture n'est jamais annoncée comme un changement. `connectors/dgac_survol.py`,
`connectors/alertes_officielles.py` (état `alertes_locales`), `embassy_alerts.urgents`, `transport.REGLES`, `phrase`, `synthese`
(`countries[iso].air`). `docs/avis-journal.js` (`AngorAvis`, partagé), `salle.*`, `comparer.*`. Tests : `tests/test_avis_journal_v0231.py`,
`tests/test_avis_pages_v0231.py`.

## v0.230 – Avis officiels mal lus : Golfe, Israël, espace aérien

**Utilisateur.** Trois erreurs vues le 2 janvier, pendant les frappes sur l'Iran, en comparant Angor à une carte concurrente :
- **Espace aérien** : le bulletin européen CZIB-2027-01 (12 pays du Moyen-Orient) manquait aux fiches pays. Un bulletin de plusieurs pays
  est maintenant rattaché à chacun d'eux et annoncé dans le Fil.
- **France** : Bahreïn affichait « Vigilance normale » alors que le ministère déconseille d'y aller sauf raison impérative. La phrase qui
  qualifie le pays entier prime désormais. Israël et la Palestine, absents, sont lus.
- **Allemagne** : les « voyages déconseillés » sans avertissement formel (Qatar, Bahreïn, Koweït, Émirats, Jordanie, Israël) étaient
  affichés « Pas d'avertissement ». Ils passent au niveau 3.

Les pages françaises sont relues en quatre ou cinq collectes, les textes allemands en quatre environ.

**Développeur.** `easa_czib.isos_of` (liste de pays), `perdus()` (bulletin sans pays reconnu : avertissement au journal) ;
`fr_advisories.pays_entier` et `LECTURE` ; `de_advisories.deconseille` et `_details` (état `de_adv`) ; `transport.replace(announce=fonction)`.
Tests : `tests/test_avis_officiels_v0230.py`.

## v0.229 – Code découpé et mesure à l'aveugle

**Utilisateur.** Rien ne change à l'écran. Mesure honnête du tri **sans IA**, sur 175 fiches jamais vues, tirées au hasard : 75 % de fiches
justes, contre 68 % avant la v0.224. Les nouvelles règles retirent un tiers du bruit (19 fiches sur 56) et perdent 9 vrais incidents
sur 119. Sans l'IA, une fiche affichée sur quatre reste à écarter.

**Développeur.** `docs/app.js` passe de 3 605 à 1 870 lignes : `app-briefing.js`, `app-fiches.js`, `app-compte.js`, `app-suivis.js`,
`app-buddy.js`, qui reçoivent un objet `HUB` (état et fonctions). `veille/press.py` passe de 2 738 à 310 lignes : `press_mots.py`
(mots-clés), `press_tri.py` (règles), `press_lieux.py` (GeoNames) ; `press.classify`, `press.norm`… restent valables. Contrôle : 9 319
textes, aucun écart entre l'ancien et le nouveau tri. `tests/aveugle_2027-01-02.json` : ne pas s'en servir pour régler. Tests :
`tests/test_app_modules_v0229.py`, `tests/app_js.py` (code de la carte, tous modules).

## v0.228 – Main courante et confirmation de terrain

**Utilisateur.** **Main courante** (page Fiabilité, bouton en haut) : choisissez un fichier CSV de vos propres incidents ; Angor dit
lesquels il avait vus, avant ou après vous, famille par famille, et exporte le résultat. Le fichier reste sur l'ordinateur : rien n'est
envoyé ni enregistré, les colonnes de personnes sont ignorées et les numéros, e-mails, plaques et noms masqués. **Confirmation de
terrain** : sur une fiche d'incident, choisissez un prestataire ; Angor prépare un message avec trois liens (oui, non, je ne sais pas),
que vous envoyez vous-même. La réponse, sans compte, compte dans la cotation : confirmé sur place, la fiche peut alerter ; infirmé, elle
devient douteuse.

**Développeur.** `docs/main-courante.html` et `.js` (calculs dans `AngorMainCourante`), `docs/terrain.html` et `.js`, section
`#terrain` de `docs/incident.js`, `veille/terrain.py`. **À lancer une fois dans Supabase : `supabase/terrain.sql`** ; sans lui, tout le
reste fonctionne et le bouton le dit. Tests : `tests/test_main_courante_v0228.py`.

## v0.227 – Le temps annoncé est-il venu ? Pré-alertes levées et calibrage des crues

**Utilisateur.** **Pré-alertes levées** : dans la Coordination (signaux, anticipation, bilan), sur la page de preuves et dans le point
du matin, chaque pré-alerte dit si elle est active, levée, de courte durée (levée en moins de 6 h), reprise, ou si sa période est
terminée. La levée n'envoie aucun message. **Temps constaté** : les prévisions de verglas, de tempête, de froid, de chaleur et
d'aéroport sont comparées aux relevés de l'aéroport le plus proche. Si le temps annoncé ne vient pas, c'est une fausse alerte, et une
chaîne qui se trompe plus de 6 fois sur 10 cesse d'envoyer des e-mails ; elle les reprend d'elle-même quand elle redevient juste.
**Crues** : seuils de pluie calibrés sur 352 inondations reconnues de 2020 à 2024 ; la pré-alerte part plus tôt et voit environ
quatre fois plus d'inondations.

**Développeur.** `veille/constat_meteo.py` (METAR, Aviation Weather Center, domaine public) : champs `obs` et `meteo` des prévisions du
registre, `meteo_n`/`meteo_ok` dans la fiabilité, `unproven()` élargi. `veille/coordination_suivi.py` : `evidence.suivi` ; `life()` dans
`docs/coordination-anticipation.js`. `tools/calibrer_crues.js`, `doc/CALIBRATION_CRUES.md`. Les décisions des préfectures ne valent pas
preuve pour une prévision. Tests : `tests/test_constat_meteo_v0227.py`, `tests/test_coordination_suivi_v0227.py`.

## v0.226 – Ce que chaque source apporte, et les préfectures

**Utilisateur.** **Préfectures** : Angor lit les actualités de 100 préfectures et garde les décisions de sûreté : manifestation ou
rave-party interdite, couvre-feu, évacuation, massifs fermés, route coupée, eau interdite. Les vigilances, travaux, exercices et levées
de mesure sont écartés. **Page Fiabilité**, nouveau bloc « Apport de chaque source » : qui publie le premier, qui est recoupé, qui ne fait
que du bruit, et dans quels pays Angor ne tient qu'à Google News. Un média qui n'a donné aucune fiche en 30 jours (300 titres lus au
moins) est mis au repos 30 jours puis réessayé, sans jamais laisser un pays sous 3 médias.

**Développeur.** `veille/connectors/prefectures.py` + `config/prefectures.json` ; `veille/apport.py` (état `store["state"]["apport"]`) :
`filtrer` avant la lecture par l'IA, `run` après la cotation ; champ `at` (heure de l'article) dans `sources` des fiches de presse ;
`VS_FIAB.apport`. Tests : `tests/test_apport_prefectures_v0226.py`.

## v0.225 – Informations légales finalisées, transparence sur l'IA

**Utilisateur.** Les pages légales sont en vigueur, en français et en anglais : outil interne à but non commercial, contact unique
contact@angor.fr, aucun nom affiché. Nouvelle page « Transparence sur l'intelligence artificielle » : où l'IA intervient, avec quels
modèles, comment la reconnaître, comment signaler une erreur. Anthropic et Cloudflare sont déclarés comme prestataires. Crédits ajoutés :
allAfrica, polices, fréquences de mots. Le pied de page du rapport hebdomadaire dit qu'il est rédigé avec l'IA. Les conditions de vente et
l'accord de sous-traitance sont masqués tant que rien n'est vendu. À la prochaine connexion, les CGU et la confidentialité (version 2.0)
sont à accepter de nouveau.

**Développeur.** `config/legal.json` : `commercial: false`, `status: "en vigueur"`, documents marqués `commercial`. `veille/legal.py` :
`REQUIRED_FREE` ; les documents de vente sortent de la liste publiée. `docs/legal.js`, `docs/transparence-ia.html`. `tools/i18n_build.py`
lit aussi les valeurs de `config/legal.json` : les tableaux des pages légales ont une version anglaise. Avant toute vente : repasser
`commercial` à true, les champs d'identité redeviennent obligatoires. Tests : `tests/test_legal.py`.

## v0.224 – Le sens des mots, le bon lieu, une crise une fiche

**Utilisateur.** Moins de fausses fiches, surtout quand l'IA est arrêtée. « Il frappe son ex-compagne » n'est plus une frappe
militaire, « noche de terror » n'est plus un attentat, une manifestation contre des frappes n'est plus une grève. Rétrospectives de
l'année, projets d'attentat, procès, démentis et matchs de football restent dans le Fil. Un car tombé dans un ravin et une bousculade
ont leur vraie famille. Les lieux trompeurs sont corrigés : le Cachemire n'est plus dans l'Indiana, Parigi Moutong n'est plus à Paris,
une attaque « de la Russie contre l'Ukraine » est placée en Ukraine. **Une crise, une fiche** : la tempête Éric tient en une fiche par
pays, avec tous ses lieux ; un site proche de l'un d'eux est toujours prévenu. 14 médias qui n'ont jamais répondu, ou qui refusent les
robots, sont coupés ; deux flux abîmés sont de nouveau lisibles.

**Développeur.** `veille/sens.py` : sens figurés, contexte et reclassement, pour toutes les familles (`triage.verdict`, `fait.run`,
`press.build`) ; jamais sur une fiche lue par l'IA. `veille/avis.py` + `tools/build_avis.py` + `config/avis_modele.json` : second avis
statistique (régression logistique sur suites de lettres, inférence en Python pur), seulement pour une fiche non lue et portée par une
seule source ; motif « pas encore lue par l'IA, sujet douteux ». `veille/lieu.py` + `tools/build_lieux_pieges.py` +
`config/lieux_pieges.json` : noms composés, 3 300 mots courants homonymes d'une ville, prénoms, pays visé ; une variante qui est le vrai
nom d'une ville étrangère ne compte plus. `veille/crise.py` : aléa baptisé, vague de chaleur nationale, nom propre rare (jamais gardé),
bilan qui monte ; champs `lieux`, `episode`, base de rayon `places`. `connectors/rss.py` : débris avant le flux, entités HTML.
**Mesures** : sur 300 fiches nouvelles, les règles de mots seules n'attrapaient que 7 erreurs sur 78 ; le second avis, en validation
croisée, en retient 31 % en gardant 94 % des vrais incidents. Une mesure à l'aveugle suivra (`tests/aveugle_*.json`).
Regroupement : `tools/eval_recoupement.py` inchangé (précision 97 %, rappel 82 %). Tests : `tests/test_sens_lieu_crise_v0224.py`.

## v0.223 – Sources : couverture pilotée Arabie saoudite, Papouasie-Nouvelle-Guinée, Sierra Leone ; combats tribaux et interceptions de missiles mieux lus

**Utilisateur.** 11 nouveaux médias lus directement, pour trois pays qui n'en avaient aucun d'actif : l'Arabie saoudite (Saudi
Gazette en anglais ; Okaz, Al Yaum pour la Province orientale et Al Madina pour le Hedjaz, en arabe), la Papouasie-Nouvelle-Guinée
(Post-Courier, EMTV Online, Asia Pacific Report) et la Sierra Leone (The Sierra Leone Telegraph, Concord Times, The Calabash
Newspaper, allAfrica Sierra Leone). Moins d'oublis : les combats tribaux des Hautes-Terres papoues (« Tribal fight in Enga leaves
12 dead » et « Tribal warfare claims 20 lives in Hela » passaient à travers), les missiles et drones interceptés (« Houthi drone
intercepted over Jazan » passait à travers ; en arabe, « اعتراض صاروخ باليستي » était rangé en manifestation, « اعتراض » voulant
aussi dire objection : trois titres du jeu de référence sont désormais bien classés en conflit armé) et le MERS-CoV (« MERS case
reported in Riyadh »). Restent hors carte : un accord de paix tribal, un documentaire sur la guerre tribale, « les mers du Sud »,
une alerte de la défense civile pour des pluies annoncées, un match des Leone Stars.

**Développeur.** `config/sources.json` : 11 entrées `rss` (`filter: security`, robots.txt respecté par le connecteur ; adresse du
Post-Courier relevée par l'observatoire Metawatch de l'IPTC, flux RDF d'allAfrica sur le modèle documenté). `veille/press.py` :
« tribal fight(s) / warfare / war(s) / violence / killings », « drone(s) intercepted », « intercepted drone(s) » et les formes
arabes « اعتراض صاروخ / صواريخ / مسيرة / طائرة / وتدمير » dans `armed_conflict` (et dans les faits de combat qui distinguent un
incident d'une analyse) ; « mers-cov », « mers case(s) », « mers infection(s) », « mers coronavirus » et les noms arabes du
MERS dans `health` (« mers » seul, pluriel français de « mer », reste écarté). `veille/acte.py` : combats tribaux qui éclatent,
font des morts ou « claim N lives », et interceptions de missiles et de drones en arabe comptent comme des actes. Sur les 7 133
titres distincts des jeux de test (chaînes des tests, `gold_tri.csv`, `controle_tri.csv`), 4 changent, tous dans le sens attendu
(MERS, trois interceptions en arabe). Registre des licences régénéré ; `tools/risk_workbook_en.json` : 10 licences traduites. Test :
`tests/test_couverture_arabie_png_sierra_leone_v0223.py`.

## v0.222 – Sources : couverture pilotée Thaïlande, Malaisie, Viêt Nam ; Sud thaïlandais, Abu Sayyaf et crues du Viêt Nam mieux lus

**Utilisateur.** 12 nouveaux médias lus directement, pour trois pays d'Asie du Sud-Est qui n'en avaient aucun : la Thaïlande
(Bangkok Post, Khaosod English, The Pattaya News), la Malaisie (l'agence nationale BERNAMA, Free Malaysia Today, Malay Mail,
The Borneo Post pour Sabah et le Sarawak, Utusan Malaysia en malais) et le Viêt Nam (VnExpress International, VnExpress en
vietnamien, Tuoi Tre News, Việt Nam News). Moins d'oublis : les attaques de l'insurrection du Sud de la Thaïlande contre les
rangers paramilitaires et les volontaires de défense des villages (« Bomb attack kills two rangers in Narathiwat » était écarté
comme fait divers ; « Paramilitary rangers ambushed in Yala, three killed » passait à travers), les insurgés du BRN, les
enlèvements contre rançon d'Abu Sayyaf au large de Sabah, une bombe qui tue (« Bomb kills two soldiers » n'était pas reconnu
comme un acte), et en vietnamien les pluies et crues meurtrières (« Mưa lũ ở miền Trung làm 12 người chết » passait à travers)
et les typhons cités par leur nom (« Ba người chết do bão »). Restent hors carte : un derby des Rangers, des gardes forestiers
(« park rangers ») sans incident, un lâcher de barrage annoncé (« xả lũ »), une flambée des prix (« bão giá »), des pluies
prévues et (comme ailleurs) un seul mort.

**Développeur.** `config/sources.json` : 12 entrées `rss` (`filter: security`, robots.txt respecté par le connecteur).
`veille/press.py` : « ranger(s) », « paramilitary », « defence/defense volunteer(s) » dans les cibles de sûreté et les cibles
publiques ; « rangers/volunteers/patrol ambushed » dans `attack` ; BRN (formes longues seulement : « BRN » seul est trop court),
« southern insurgents », « Abu Sayyaf », « kidnap-for-ransom group » dans les groupes armés. `veille/langs.py` (vietnamien) :
« mưa lũ », « lũ lớn », « lũ dữ », « lũ cuốn », « nước lũ » dans `flood` ; « bão đổ bộ », « do bão », « sau bão », « tâm bão »,
« hoàn lưu bão »… dans `cyclone`. `veille/acte.py` : « bomb(s) … kills » compte comme un acte. Sur les 3 203 chaînes de titres
des jeux de test (champs `title` et `titre` de tests/, `gold_tri.csv`, `controle_tri.csv`, titres cités dans les tests), aucune
ne change. Registre des licences régénéré ; `tools/risk_workbook_en.json` : 12 licences traduites. Test :
`tests/test_couverture_thailande_malaisie_vietnam_v0222.py`.

## v0.221 – Sources : couverture pilotée Afrique du Sud, Brésil, Angola ; pluies meurtrières, chacinas et fourgons blindés mieux lus

**Utilisateur.** 11 nouveaux médias lus directement, pour trois pays qui n'en avaient aucun d'actif : l'Afrique du Sud
(TimesLIVE, Daily Maverick, Mail & Guardian, The Citizen), le Brésil (Agência Brasil, Poder360, Campo Grande News, en portugais)
et l'Angola (O País, Correio da Kianda, Folha 8 en portugais, allAfrica Angola en anglais). Moins d'oublis en portugais : les
pluies meurtrières (« Chuvas deixam 12 mortos em Pernambuco », « Temporal deixa cinco mortos », « Chuvas provocam 7 mortos em
Benguela » passaient à travers), les chacinas (« seis pessoas são mortas a tiros »), les opérations policières meurtrières
(« Operação policial deixa oito mortos »), les assassinats en série (« Marginais assassinam três pessoas no Cazenga »), les
affrontements de factions (« Comando Vermelho e milícia entram em confronto ») et les attaques revendiquées (« ataque que matou
militares », Cabinda) ; en Afrique du Sud, les attaques de fourgons blindés (« Cash-in-transit robbery leaves three dead ») et les
violences xénophobes deviennent des incidents. Restent hors carte : une affluence (« enchente de turistas »), des pluies
annoncées, un plan du gouvernement contre une faction, des arrestations, et (comme ailleurs) un seul mort.

**Développeur.** `config/sources.json` : 11 entrées `rss` (dont le flux Arc de TimesLIVE publié par l'éditeur et un flux RDF
d'allAfrica ; `filter: security`, robots.txt respecté par le connecteur). `veille/press.py` : « faccao criminosa », « chacina »,
« mortos/mortas a tiros », « assassinam », « operacao policial deixa », « cash-in-transit » dans `attack` ; « chuvas deixam »,
« temporal deixa », « enchente atinge/deixa/em… » (jamais « enchente » seule), « heavy rains leave » dans `flood` ;
« xenophobic violence/attacks » dans `unrest`. `veille/acte.py` : verbes d'acte portugais (« mortos a tiros », « assassinam »,
« matou », « entram em confronto », « incendeia », opération de police avec bilan, explosion qui tue) et « cash-in-transit …
leaves/killed/shot ». Sur les 1 864 titres distincts des jeux de test (champs `title` de tests/, `gold_tri.csv`,
`controle_tri.csv`), aucun ne change. Registre des licences régénéré ; `tools/risk_workbook_en.json` : 9 licences traduites.
Test : `tests/test_couverture_afrique_du_sud_bresil_angola_v0221.py`.

## v0.220 – Sources : couverture pilotée Burundi, Rwanda, Madagascar ; dahalo, Imbonerakure et pluies meurtrières mieux lus

**Utilisateur.** 11 nouveaux médias lus directement, pour trois pays d'Afrique de l'Est et de l'océan Indien qui n'en avaient
aucun : le Burundi (IWACU English News, Radio Isanganiro, allAfrica Burundi), le Rwanda (Taarifa Rwanda, Rwanda Today, allAfrica
Rwanda, en anglais) et Madagascar (L'Express de Madagascar, Midi Madagasikara, NewsMada, Madagascar Tribune, allAfrica Madagascar,
en français). Moins d'oublis : les attaques des dahalo, voleurs de zébus de Madagascar (« Deux dahalo tués lors d'un accrochage
avec les gendarmes » passait à travers), les violences des Imbonerakure au Burundi (« Imbonerakure attack villagers in Mugina,
three dead »), les pluies meurtrières en anglais (« Heavy rains kill 14, destroy houses in Western Province » passait à travers)
et les feux de brousse deviennent des incidents. Restent hors carte : un procès de dahalo, un rassemblement des Imbonerakure, de
fortes pluies annoncées, et (comme ailleurs) une attaque qui fait un seul mort.

**Développeur.** `config/sources.json` : 11 entrées `rss` (dont 3 flux RDF d'allAfrica, le flux Atom de Blogger de L'Express de
Madagascar et le flux SPIP de Madagascar Tribune ; `filter: security`, robots.txt respecté par le connecteur). `veille/press.py` :
« dahalo » et « imbonerakure » dans `attack` ; « heavy rains kill(ed) », « torrential rain(s) » dans `flood` ; « feux de brousse »
dans `wildfire`. `veille/acte.py` inchangé (les verbes d'acte existants suffisent). Sur les 2 224 titres distincts des jeux de test
(tests/*.json, fixtures, `gold_tri.csv`, `controle_tri.csv`), aucun ne change. Registre des licences régénéré ;
`tools/risk_workbook_en.json` : 8 licences traduites. Test : `tests/test_couverture_burundi_rwanda_madagascar_v0220.py`.

## v0.219 – Sources : couverture pilotée Ghana, Guinée, Sénégal ; chefferies, Casamance, conflits domaniaux et manifestants tués mieux lus

**Utilisateur.** 11 nouveaux médias lus directement, pour trois pays d'Afrique de l'Ouest qui n'en avaient aucun : le Ghana
(MyJoyOnline, Ghanaian Times, allAfrica Ghana, en anglais), la Guinée (Guinéenews, Guinéematin, Mediaguinée, allAfrica Guinée) et
le Sénégal (Dakaractu, l'agence de presse sénégalaise APS, Le Quotidien, allAfrica Sénégal). Moins d'oublis : les conflits de
chefferie du Ghana (« Chieftaincy clash in Nkwanta leaves four dead », conflit de Bawku), les conflits domaniaux meurtriers de
Guinée (« Conflit domanial à Kouroussa : deux morts »), les accrochages de Casamance (« Accrochage entre l'armée et le MFDC à
Sindian »), les vols à main armée qui tuent (« Armed robbers kill bus driver on Kintampo highway »), la fièvre de la vallée du Rift,
la fièvre jaune et les fièvres hémorragiques deviennent des incidents ; un manifestant tué par balle (« Manifestation des Forces
vives : un jeune tué par balle à Hamdallaye ») n'est plus écarté comme fait divers : la fiche passe en « troubles ». Restent hors
carte : un conflit domanial au tribunal, un « accrochage verbal », le chef du MFDC qui appelle au dialogue, des voleurs condamnés,
la « fièvre acheteuse », une campagne de vaccination, et (sans famille dans le tri) les chavirements de pirogues de migrants.

**Développeur.** `config/sources.json` : 11 entrées `rss` (dont 3 flux RDF d'allAfrica ; `filter: security`, robots.txt
respecté par le connecteur). `veille/press.py` : « armed robbers » dans `attack` ; chefferies, Bawku, conflits domaniaux,
affrontements intercommunautaires, MFDC et « accrochage(s) entre l'armée » dans `armed_conflict` ; « accrochage(s) entre / avec »
dans `_CONFLICT_EVENT_RE` ; fièvres de la vallée du Rift, jaune et hémorragiques dans `health` ; `classify` : un titre « attaque »
ou « crime » écarté comme fait divers mais qui parle d'une manifestation passe en `unrest` s'il y est un incident.
`veille/acte.py` : vols à main armée qui tuent, attaquent ou tirent, conflits domaniaux ou fonciers avec bilan, accrochages
prouvent l'acte. Sur les 1 945 titres distincts des jeux de test (tests/*.json, fixtures, `gold_tri.csv`, `controle_tri.csv`),
aucun ne change. Registre des licences régénéré ; `tools/risk_workbook_en.json` : 9 licences traduites. Test :
`tests/test_couverture_ghana_guinee_senegal_v0219.py`.

## v0.218 – Sources : couverture pilotée Bénin, Togo, Côte d'Ivoire ; engins explosifs, coupeurs de route et pluies diluviennes mieux lus

**Utilisateur.** 8 nouveaux médias lus directement, en français, pour trois pays du golfe de Guinée qui n'en avaient aucun et que
gagnent les groupes jihadistes du Sahel : le Bénin (Visages du Bénin, L'Événement Précis, allAfrica Bénin), le Togo (iciLomé,
Savoir News, allAfrica Togo) et la Côte d'Ivoire (Connectionivoirienne, allAfrica Côte d'Ivoire). Moins d'oublis : un engin explosif
qui tue (« Un engin explosif tue deux militaires à Matéri », « Deux soldats tués par un engin explosif ») n'est plus refusé faute
d'acte ; un véhicule qui saute sur une mine, des coupeurs de route qui tuent des commerçants, des « individus armés non identifiés »
qui tuent un chef de village (« non identifiés » passait pour une arrestation), les pluies diluviennes meurtrières (« Pluies
diluviennes à Abidjan : 5 morts », et un titre réel de Kinshasa, 115 morts, qui passait à travers) et les éboulements sur les sites
d'orpaillage deviennent des incidents. Restent hors carte : une « mine artisanale » (site d'orpaillage), des coupeurs de route qui
« sèment la terreur » sans fait précis, des pluies annoncées, un « éboulement de popularité ».

**Développeur.** `config/sources.json` : 8 entrées `rss` (dont 3 flux RDF de fr.allafrica.com ; `filter: security`, robots.txt
respecté par le connecteur). `veille/press.py` : « coupeurs de route » dans `attack` ; « saute(nt) sur une mine / un engin » dans
`armed_conflict` et `_CONFLICT_EVENT_RE` ; « pluies diluviennes / torrentielles » en `flood` ; « éboulement » ciblé (sur, dans,
de terrain, meurtrier, fait, à) en `landslide` ; `_context` lit « non identifié(s) » comme « inconnus » (plus d'« arrestation ou
suites »). `veille/acte.py` : engins explosifs qui tuent, blessent ou explosent, « tués par un engin », « sauter sur une mine »,
« individus armés non identifiés tuent », « coupeurs de route tuent » prouvent l'acte. Sur les 2 305 titres des jeux de test
(tests/*.json, fixtures, `gold_tri.csv`, `controle_tri.csv`), un seul change : « RD Congo: au moins 115 morts et 12 disparus après
des pluies diluviennes à Kinshasa » passe de hors carte à « inondation ». Registre des licences régénéré ;
`tools/risk_workbook_en.json` : 6 licences traduites. Test : `tests/test_couverture_benin_togo_cote_ivoire_v0218.py`.

## v0.217 – Sources : couverture pilotée Mauritanie, Somalie, Syrie ; engins piégés, mines et somali mieux lus

**Utilisateur.** 10 nouveaux médias lus directement, pour trois pays peu couverts : la Mauritanie, qui n'en avait aucun
(Kassataya et Le Calame en français, Sahara Medias en arabe), la Somalie (Shabelle Media, l'agence officielle SONNA, Horseed
Media, et Puntland Post en somali) et la Syrie (Syria Direct, The Syrian Observer, l'agence officielle SANA). Moins d'oublis : un
engin piégé qui explose (« Car bomb explodes in Manbij ») n'est plus pris pour un fait divers ; les bombes en bord de route
(« Roadside bomb kills three soldiers »), les mines et restes explosifs de guerre (« Explosion of unexploded ordnance kills three in
Idlib », « انفجار لغم من مخلفات الحرب »), les violences intercommunautaires de Syrie (« Sectarian killings in Homs », heurts entre
clans bédouins et factions druzes de Soueïda), les heurts de milices de clans en Somalie, l'attaque d'un poste de sûreté (« Attaque
d'un poste de gendarmerie à Bassikounou », « Attack on convoy kills two ») et les tueries par « des hommes armés » deviennent des
incidents. Le somali est mieux lu (explosion « qarax », attaque « weerar », violents combats « dagaal culus », morts
« dhimasho »). Restent hors carte : le déminage, un traité sur les mines, une bombe non explosée trouvée, un projet d'attentat
déjoué, une « attaque verbale » en somali (« weerar af »), des « factions » qui s'opposent au parlement.

**Développeur.** `config/sources.json` : 10 entrées `rss` (`filter: security`, robots.txt respecté par le connecteur).
`veille/press.py` : mines, restes explosifs, violences confessionnelles, clans et factions armées dans `armed_conflict` ; « hommes
armés » et verbes somalis dans `attack` ; mots somalis de bilan dans `VIOLENCE_WORDS`, de combat dans `_CONFLICT_EVENT_RE` ;
`_DEVICE_RE` et `_POST_ATTACK_RE` (lus par `attack_relevance` : engin piégé ou poste attaqué ne sont jamais des faits divers) ;
`_UXO_DEADLY_RE` (une munition non explosée qui tue n'est pas une annonce militaire) ; « weerar af » dans `NOISE_WORDS`.
`veille/acte.py` : bombes en bord de route, mines et restes explosifs, « tués par des hommes armés », somali et « انفجار لغم »
prouvent l'acte. Sur les 3 457 textes des jeux de test (tests/*.json, fixtures, `gold_tri.csv`, `controle_tri.csv`), un seul
change : « 2 Syrian soldiers injured in landmine explosion in Raqqa countryside » passe d'« attaque » à « conflit armé » (même
famille violence ; étiquette « gold » restée « attaque »). Registre des licences régénéré ; `tools/risk_workbook_en.json` :
10 licences traduites. Test : `tests/test_couverture_mauritanie_somalie_syrie_v0217.py`.

## v0.216 – Sources : couverture pilotée Irak, Jordanie, Liban ; engins explosifs, heurts tribaux et drones mieux lus

**Utilisateur.** 7 nouveaux médias lus directement, pour trois pays du Moyen-Orient peu couverts : l'Irak (Shafaq News en
anglais, l'agence officielle INA en arabe), la Jordanie (Jordan News, Al-Ghad et Jo24 en arabe) et le Liban (Naharnet, Libnanews
en français). Moins d'oublis : en arabe, une explosion d'engin piégé (« مقتل جنديين بانفجار عبوة ناسفة في ديالى ») n'est plus
prise pour un accident ; les heurts tribaux meurtriers d'Irak (« Tribal clash in Basra leaves three dead », « نزاع عشائري في
البصرة يخلف قتيلين »), les obus de mortier, les frappes de drones en arabe (« مسيرة إسرائيلية تستهدف … »), les heurts armés avec
les contrebandiers de la frontière syrienne et les crues soudaines (« سيول جارفة في البتراء ») deviennent des incidents. Un
différend tribal réglé, une marche de protestation (« مسيرة احتجاجية ») ou les liquidités des banques (« سيولة ») restent hors carte.

**Développeur.** `config/sources.json` : 7 entrées `rss` (dont un flux Atom ; `filter: security`, robots.txt respecté par le
connecteur). `veille/press.py` : heurts tribaux, mortier, drones et contrebandiers dans `armed_conflict`, « سيول جارفة » en
`flood`, « عبوة ناسفة », « مفخخة » et « قذائف هاون » dans `INTENT_WORDS`, « تستهدف » dans `_CONFLICT_EVENT_RE`, « قتيلين »,
« مصرع », « جريح » dans `VIOLENCE_WORDS`. `veille/acte.py` : obus de mortier, différend tribal meurtrier et « قذائف هاون »
prouvent l'acte. Sur les 1 325 titres réels des jeux de test (tests/*.json), un seul change : « مقتل (16) مدنياً في هجوم بطائرة
مسيّرة على شمال دارفور » passe d'« attaque » à « conflit armé », comme son étiquette. Registre des licences régénéré ;
`tools/risk_workbook_en.json` : 7 licences traduites. Test : `tests/test_couverture_irak_jordanie_liban_v0216.py`.

## v0.215 – Sources : couverture pilotée Algérie, Tunisie, Maroc ; feux, effondrements et Sahara occidental mieux lus

**Utilisateur.** 12 nouveaux médias lus directement, pour trois pays qui n'en avaient aucun : l'Algérie (TSA, Algérie 360,
Le Matin d'Algérie, Ouest Tribune), la Tunisie (Mosaïque FM, Tunisie Numérique, Kapitalis, Business News) et le Maroc (Hespress
et Akhbarona en arabe, Aujourd'hui le Maroc, La Nouvelle Tribune). Moins d'oublis en arabe : les feux de forêt (« حرائق
الغابات »), les immeubles et maisons qui s'effondrent (« انهيار منزل بفاس ») et les explosions de mines (« انفجار لغم ») sont
reconnus ; la chute d'une monnaie ou d'un cessez-le-feu (« انهيار ») reste écartée. Au Sahara occidental, les tirs de
projectiles sur Smara ou Mahbès (« سقوط قذائف ») deviennent des incidents de conflit armé ; une prise de position du Front
Polisario ou des projectiles lancés par des supporters restent hors carte.

**Développeur.** `config/sources.json` : 12 entrées `rss` (`filter: security`, robots.txt respecté par le connecteur).
`veille/press.py` : feux de forêt, effondrements et « انفجار لغم » en arabe (`CATEGORY_WORDS`, `EXTRA_WORDS`), « لغم » dans
`INTENT_WORDS`, Polisario, Jund al-Khilafa et Okba Ibn Nafaa dans `ARMED_GROUP_WORDS`, tirs de projectiles dans les mots de
conflit et `_CONFLICT_EVENT_RE`. `veille/acte.py` : « projectiles tirés / tombés » et « سقوط قذائف » prouvent l'acte.
Aucun changement sur les 727 titres réels des jeux de test (tests/*.json). Registre des licences régénéré ;
`tools/risk_workbook_en.json` : 12 licences traduites. Test : `tests/test_couverture_algerie_tunisie_maroc_v0215.py`.

## v0.214 – Sources : couverture pilotée Égypte, Cambodge, Nicaragua ; arabe, khmer et tueries mieux lus

**Utilisateur.** 14 nouveaux médias lus directement, pour trois pays qui n'en avaient aucun : l'Égypte (Egypt Independent,
Daily News Egypt, Mada Masr, Watani, et en arabe Al-Dostor et Cairo 24), le Cambodge (Koh Santepheap et Kampuchea Thmey en
khmer, Khmer Times, CamboJA News) et le Nicaragua (Artículo 66, Nicaragua Investiga, Confidencial, Canal 2). Moins de faux
incidents et moins d'oublis : en arabe, un microbus qui se renverse (« انقلاب ميكروباص ») n'est plus classé « coup d'État » ;
les engins explosifs, voitures piégées, hommes armés et tirs sont reconnus (le cessez-le-feu reste écarté). En khmer, le mot
« éclater » seul (rire, colère, incendie, pneu) ne fait plus une attaque ; une épidémie qui « éclate » est rangée en santé et
les heurts à la frontière thaïlandaise sont lus. En espagnol, « Matan a dos campesinos » devient un incident (un seul mort
reste un fait divers), comme les attaques des colons armés de Bosawás. Un massacre avec au moins 3 victimes (« Massacre in
Plateau village kills 20 ») n'échappe plus au tri.

**Développeur.** `config/sources.json` : 14 entrées `rss` (`filter: security`, robots.txt respecté par le connecteur).
`veille/press.py` : `_OVERTURN_RE` (avant le tri), mots arabes d'attaque dans `EXTRA_WORDS`, khmer dans
`_CONFLICT_EVENT_RE`, `_ES_KILL_RE` lu par `casualty_toll`, « colonos armados » groupe armé, massacre + bilan ≥ 3 →
« attack ». `veille/langs.py` (khmer) : « ផ្ទុះ » seul retiré, formes ciblées, `infrastructure` et `health` complétés.
Aucun changement sur les 727 titres réels des jeux de test (tests/*.json). Registre des licences régénéré ;
`tools/risk_workbook_en.json` : 14 licences traduites. Test : `tests/test_couverture_egypte_cambodge_nicaragua_v0214.py`.

## v0.213 – Analyste IA : une vraie analyse de voyage, avec recommandation

**Utilisateur.** L'analyste IA traite les questions de voyage comme une analyse de sûreté : recommandation en une phrase, situation, avis officiels comparés, risques propres au trajet et à l'activité, mesures avant et pendant, solution de repli, signes à surveiller, niveau de confiance. La page lui envoie désormais la fiche du pays (note de risque, avis de cinq États, situations suivies), et plus seulement la presse. Plafond d'une question : 0,30 $. Les erreurs nomment le réglage en cause : secret mal formé, crédit épuisé, limite de dépense.

**Développeur.** `config/angor_analyst_prompt.md` (consigne de l'agent, versionnée) ; `supabase/functions/angor-analyst/index.ts` : mission « question » réécrite, secrets nettoyés et contrôlés (préfixes `sk-ant-`, `agent_`, `env_`), motifs `credit`, `limit`, `malformed`, `reason` (à redéposer dans Supabase) ; `docs/analyste.js` : `fiche(iso)` jointe à la question, incidents limités aux pays nommés ; `account.js` : `err.data`.

## v0.212 – Un mot ne fait pas un incident : la preuve de l'acte, et le fait en une phrase

**Utilisateur.** Un mot ne suffit plus pour faire un incident. 1) Une fiche classée « terrorisme », « attaque » ou « conflit armé » doit désormais raconter un acte accompli : une condamnation, une saisie, une consigne d'état-major, une crainte, un canular, un match ou une attaque d'animal quittent la carte et les alertes. Les trois cas signalés (condamnation à Paris, déclaration à Maiduguri, saisie à Mossoul) partent dans le Fil. 2) Un appareil militaire qui s'écrase sans être abattu devient un accident : « Accident d'hélicoptère – Tonj, Soudan du Sud ». 3) Chaque fiche de presse s'ouvre sur le fait en une phrase : quoi, par qui, où, quand, avec quel bilan, revendiqué ou non. Ce que les sources ne disent pas est indiqué. 4) Un bouton « Lire la suite » ouvre l'extrait complet, lui-même deux fois plus long pour les nouveaux articles.

**Développeur.** `veille/acte.py` : `nature` (cadres justice, saisie, consigne, crainte, canular, passé, animal, sport), `accident` (reclassement avant le tri, `fait.run`), `prouve` (verbes et noms d'acte, une quinzaine de langues ; les thèmes ne comptent pas), `refus` appelé par `triage.verdict`. Une fiche lue par l'IA est dispensée de la preuve, pas du cadre. Mesure : 201 fiches violentes non lues par l'IA en ligne le 27/12, 51 à tort sur la carte avant, 1 après ; jeu d'or : 249 vrais actes gardés sur 252. `veille/recit.py` : `fact_fr` / `fact_en` à la publication, repris dans les alertes. `model.excerpt` : 600 caractères au plus, coupés proprement. Consigne de l'IA : prouver l'acte (qui, quoi, à qui) avant de choisir une catégorie violente.

## v0.211 – Rapport hebdomadaire à la demande dans l'onglet Analyste IA

**Utilisateur.** L'onglet Analyste IA propose « Générer un rapport » (« Generate Weekly Report »). Vous choisissez le thème (santé, sûreté et sécurité, ou les deux), les zones (régions et pays, plusieurs à la fois), la langue (français, anglais, espagnol), les dates et le format court ou long. Le rapport part une fois à la liste indiquée, ou automatiquement chaque semaine, toutes les deux semaines ou chaque mois ; vous pouvez aussi le générer sans l'envoyer pour le relire. Le coût estimé et le reste du mois s'affichent avant de confirmer, et un plafond mensuel (10 $ au départ) bloque toute dépense au-delà. L'envoi automatique est désactivé tant que vous ne l'activez pas.

**Développeur.** `docs/rapport-ia.js` + `docs/radar-zones.js` (généré par `tools/build_radar_zones.py`), `supabase/radar.sql` (tables `radar_settings` et `radar_editions`, administrateurs seulement, lecture du compartiment `angor-radar`), `veille/radar/options.py` (réglages, zones, dates, consigne propre à l'édition), `veille/radar/lang.py` (mise en page en, fr, es), `veille/radar/demandes.py` (file, plafond, envoi retenu), `radar.py guet` et `file`, robot `tools/github-actions-radar.yml` déclenché par la fin de la collecte. Arrêt immédiat si le crédit est épuisé ou la clé refusée ; adresses d'une édition effacées après l'envoi.

## v0.210 – Le fait, pas celui qui en parle ; titres analytiques ; textes sans publicité

**Utilisateur.** Des incidents plus justes et des titres lisibles d'un coup d'œil. 1) Le fait, pas celui qui en parle : « Le Caire condamne l'attaque du lac Tchad » n'est plus un incident au Caire ; la fiche est replacée sur l'attaque, ou rattachée à celle qui existe déjà. Une simple prise de position part dans le Fil. Une réaction ne déclenche jamais d'alerte. 2) Publicités, émojis et formules de canal sont retirés des textes. 3) Chaque incident de presse porte un titre analytique, toujours de la même forme : type, cible, lieu, bilan (« Attaque de drones contre des pétroliers – Basrah, Irak »), en français et en anglais, même quand la traduction par l'IA est arrêtée. Le titre du journal reste affiché dessous.

**Développeur.** `veille/fait.py` : `clean` (avant l'IA et sur la mémoire), `frame` (fait, rapporte, declaration ; attribution retirée), `recast`, `solid`, `attach` ; champ `said`, lu par `triage.verdict` et `alertable`. `veille/titres.py` : `build`, `publish` (copies : `title_fr`, `title_en` analytiques, `src_fr`, `src_en` du journal, `std`), appelé juste avant les archives, les crises, les alertes et `data.js` ; les règles de tri lisent toujours les mots d'origine. Moteur de pré-alerte : `words(x)` cherche aussi dans les titres du journal, `gist` compare les titres d'origine. `press.context` : travaux programmés et spéculation ; consigne de l'IA complétée (l'événement, jamais le commentateur). Tests sur 380 titres publiés le 27/12 (tests/titres_2026-12-27.json).

## v0.209 – Alertes pertinentes : lecture avant envoi, cartes à rues et relief, résumé en clair, indices vraiment proches

**Utilisateur.** Trois corrections sur les alertes reçues le 26/12. 1) Un article qui parle de l'après d'un attentat (« Après l'attentat de Trappes… ») n'est plus une alerte : une dépêche de presse grave attend d'avoir été lue par l'IA avant de partir par e-mail, et une alerte déjà envoyée à tort est retirée par une mise à jour « alerte retirée ». 2) Les cartes des e-mails montrent les rues, le relief et les noms de lieux : vue rapprochée et vue d'ensemble pour un incident, indices numérotés et distance entre eux pour une pré-alerte. 3) Juste sous « Pré-alerte » ou « Situation en cours », un résumé en clair dit ce qui s'est passé, où et à quelle distance. Enfin, deux faits ne sont associés que s'ils sont vraiment proches (100 à 200 km selon le scénario) : la pré-alerte « Inde » reposait sur deux faits distants de 1 560 km. Les pré-alertes ouvertes dans ce cas sont retirées, avec le motif sur leur page de preuves. Si l'IA s'arrête (crédit épuisé le 26/12 à 03 h 37), les alertes de presse continuent seulement pour les faits recoupés et concrets, avec la mention « non relue par l'IA ».

**Développeur.** `press.aftermath` (jeu tests/apres_2026-12-26.json, 110 titres publiés, 11 écartés, aucun fait réel perdu), appelé par `context` et `triage.late` ; `triage.alertable` (presse : `physical`, `read` ou confiance haute ; GDELT : 2 sources) dans `coordination_events.fresh` et `alertes_sites.select` ; `dedupe` pose `read` ; `ai.analyze` lit les titres graves d'abord ; `change` → « withdrawn », `run(everything=…)`. IA arrêtée : `ai.note_state` (`state.ai_down`) et `triage.degraded` (`unread_ok`). Cartes : `veille/fond_carte.py` (tuiles Esri World_Topo_Map, Mercator, plafonds, disjoncteur) et `veille/carte_mail.py`, secours dessiné inchangé ; `attach_images` reconnaît le JPEG ; ANGOR_FOND_CARTE=dessine coupe les appels. `veille/phrases.py` : résumés, sans IA ; `evidence.brief`. Moteur : `NEAR_KM`, distance de bord à bord (`reach`), `national`, `SMALL` ; les articles du fil portent `lat`, `lon`, `precision` ; indices sans lieu à 0,6 et jamais déclencheurs ; `coordination.revise` relit une fois les pré-alertes ouvertes (`evidence.withdrawn`).

## v0.208 – Fiche pays et qualité mesurée

**Utilisateur.** La fiche d'un pays commence par l'essentiel des 7 derniers jours : incidents, bilan humain, tendance, avis officiels, puis les trois faits les plus graves. Les listes de prestataires sont repliées et le bouton de l'assistant ne recouvre plus la fiche. La page « Fiabilité mesurée » suit jour après jour la part des incidents recoupés par plusieurs sources indépendantes.

**Développeur.** docs/app.js : `countryFacts` (AngorFacts.grid), régions traduites, `pv-more`, classe `drawer-open` ; `AngorFacts.told` évite de répéter un chiffre déjà dans le titre. `veille/qualite_fiches.py` : mesure sur 7 jours, un point par jour (state.qualite_hist, 90 jours), publiée dans fiabilite.js (`fiches`) et affichée par `qualityCard`.

## v0.207 – Alertes du Japon, des Pays-Bas et de Suisse

**Utilisateur.** Trois nouvelles sources officielles : l'intensité réellement ressentie des séismes au Japon, les alertes envoyées sur les téléphones aux Pays-Bas (incendies, coupures de courant) et les alertes à la population en Suisse. Les publications Facebook que Google News reprenait comme un média sont écartées, et les noms de médias trop longs sont raccourcis.

**Développeur.** Connecteurs `jma_quake` (shindo, bulletins réunis par `eid`), `nl_alert` (messages d'une même situation réunis, message de fin = `end`) et `alertswiss` (moins de 14 jours). `press.excluded_outlet` / `clean_outlet` à l'assemblage, et rejet par triage.py des fiches déjà en mémoire dont toutes les sources sont exclues. Candidats écartés après essai en direct : DGT (Espagne, erreur 502), Autobahn (Allemagne, surtout des travaux programmés, une requête par autoroute).

## v0.206 – Un fait, une fiche

**Utilisateur.** Un même fait raconté en plusieurs langues donne maintenant une seule fiche, avec toutes ses sources : l'attentat des funérailles au Pakistan en occupait six. Les réactions diplomatiques (« l'Égypte condamne… »), les coupures programmées, les démolitions contrôlées et les suites d'enquête quittent la carte et restent dans le Fil.

**Développeur.** `dedupe.fact_merge`, avant `story_merge` : compare les titres anglais (`title_en`) ramenés à des idées (`concepts`), les bilans (`bilan_humain.read`) et les modes d'action ; `_regression` sépare deux faits dont le bilan baisse. Mesure : `python tools/eval_recoupement.py`, 81 titres réels étiquetés, rappel 23 % → 82 % (autres langues : 5 % → 82 %), précision 97 à 100 %. `triage.late` : 42 fiches sur 45 attrapées à raison parmi 2 244 en ligne, les 3 erreurs corrigées. bilan_humain : « kills three and… » lisait « an » comme un âge.

## v0.205 – Bilans humains relus

**Utilisateur.** Les bilans humains ne comptent plus les bêtes (« la sécheresse tue huit bovins »), ni les cumuls sur plusieurs jours (« 254 morts en vingt jours »). Une source qui ne parle que d'une victime ne crée plus une fourchette trompeuse (« 1–115 morts »).

**Développeur.** bilan_humain.py : `_ANIMALS`, jours dans `CUMUL`, et fourchette limitée aux valeurs d'au moins un quart du bilan le plus haut. Tirés de la relecture des 507 premiers bilans de production (v0.203).

## v0.204 – Zones officielles et pays mal couverts

**Utilisateur.** Trois nouvelles sources officielles avec le contour réel des zones : nuages de cendres volcaniques signalés à l'aviation (monde), avis de crue et de submersion en Angleterre, alertes de la protection civile allemande. Les médias des pays mal couverts ou à risque élevé sont désormais lus à chaque collecte, au lieu de toutes les trois heures environ, ainsi que les flux qui publient trop vite pour un tour de rôle. Les points chauds disent pourquoi un pays est chaud (les deux faits les plus graves, avec leur bilan). Les avis officiels d'un pays tiennent en une ligne, les exports sont réunis dans un menu, la liste des alertes ne défile plus de côté et la légende ne passe plus sous les boutons.

**Développeur.** Connecteurs `sigmet_cendres`, `uk_floods` (contours gardés dans state.uk_flood_areas) et `de_mowas`, tous avec `zone` pour veille/portee.py. outlet_feeds : `choose` (priorité = state.watch_countries, posé par couverture + niveau ≥ 4, et flux marqués « o ») et `overflow` (tous les articles plus récents que la dernière lecture) ; 280 flux par passage au lieu de 150, 150 prioritaires au plus. docs/app.js : `hotWhy`, `adv_line`, menu `#exp-menu`. Écarté après vérification : ODIN (coupures électriques aux États-Unis), données figées depuis le 08/12/2026.

## v0.203 – Incidents retrouvés, bilans chiffrés

**Utilisateur.** Des incidents réels étaient rejetés à tort par le contrôle d'entrée, surtout quand leur titre n'était ni en anglais ni en français : 33 sur les 80 derniers rejets relus à la main. Ils entrent maintenant sur la carte. Chaque incident affiche l'essentiel en quatre cases : bilan, moment, lieu, fiabilité. Le bilan est chiffré source par source, avec la fourchette quand les sources divergent, et la liste peut être triée par bilan humain. Deux nouvelles sources officielles mondiales : les bilans des rapports de terrain de la Croix-Rouge et du Croissant-Rouge, et les contours et dégâts mesurés par satellite (Copernicus).

**Développeur.** `triage.second_look` : un rejet « par absence de mot » (motifs ABSENCE) est relu sur `title_en` ; il ne passe que si l'IA a dit `physical` ET que les mêmes règles acceptent la traduction. press.py : violence ouverte, funérailles visées, explosions à 3 morts ou plus, arabe et hébreu du conflit armé. gold_tri inchangé (95 % / 90 % / 99 %). `veille/bilan_humain.py` → `ev.toll` ; `ev.impact` posé par les connecteurs `ifrc_go` et `cems` (remplace le flux RSS copernicus_ems), réuni par `dedupe._combine`. docs/essentiel.js (`AngorFacts`), tri `toll`, détails techniques repliés.

## v0.202 – Analyste IA branché

**Utilisateur.** L'onglet Administration → Analyste IA est branché sur la fonction déposée dans Supabase. Les anciennes vigilances mal placées (par exemple au milieu du Québec) disparaissent de la carte.

**Développeur.** analyste.js : constante `FN` = « smart-api », nom donné par Supabase au premier dépôt. Le guide (partie L) et un test suivent ce nom. `id_prefix` connaît cap_carte (« capmonde- ») : l'historique est vraiment reconstruit. `portee.rho` : au plus 100 km au-delà du bord d'une zone officielle.

## v0.201 – Rayon d'action des incidents

**Utilisateur.** Chaque aléa naturel a maintenant un rayon d'action, dessiné sur la carte, dans la fiche et dans l'e-mail : la zone officielle quand le service météo la publie, un calcul pour les séismes, une estimation en pointillé pour le reste. Une vigilance qui couvre des régions éloignées donne une fiche par région, au bon endroit. Un site situé dans une zone officielle ou calculée est signalé, même loin du centre. Les dégâts recensés ensuite mesurent et corrigent les rayons (page « Fiabilité mesurée » et page de méthode). Les envois Telegram sont en veille.

**Développeur.** veille/portee.py : `initial` (official, zones, model, estimate), `quake_km` (Allen, Wald et Worden 2012), `covers`, `learn` (dégâts rattachés à l'aléa actif le plus proche, bruit de fond retiré, facteur borné 0,5-2 revu chaque semaine, state.portee). Connecteurs : `ev.zone` pour CAP (portee.clusters, une fiche par groupe), NWS, INMET, Meteoalarm France, JTWC (vents de 34 nœuds). docs/portee.js commun à la carte et à la fiche ; minimap dessine la zone. refine_regional ne déplace plus une fiche qui a une zone. `telegram_sending.enabled` = false. Analyste : « fonction introuvable » distingué des secrets absents. Tests : test_rayon_action_v0201.py.

## v0.200 – Point du matin et ménage des sources

**Utilisateur.** Point du matin, facultatif : un seul e-mail par jour et par plateau, après 7 h, avec les pré-alertes auxquelles personne n'a répondu et les scénarios qui approchent de leur seuil dans ses zones. Rien à signaler : pas d'e-mail. À cocher dans la fenêtre du plateau, ou dans l'onglet Organisation & e-mails pour la liste générale. Vingt sources qui refusent les robots ou n'existent plus sont désactivées, avec leur motif ; un flux camerounais illisible est réparé.

**Développeur.** veille/coordination_matin.py : `wanted`, `due` (7 h à midi, `settings.digest_done`), `unanswered` (6 à 72 h), `rising` (60 à 100 % du seuil, `desk_wants`). Réglages `desk_alerts[id].digest` et `daily_digest`, aucun SQL. Sources : 10 robots.txt, 8 refus 403, 1 flux supprimé, 1 domaine inexistant ; `rss.parse_xml` tolère un attribut en double ; CCCS et HKCERT ajoutés à QUIET_OK. Tests : test_point_du_matin_v0200.py, test_sources_v0200.py.

## v0.199 – Régions françaises et essai d'un périmètre

**Utilisateur.** Un plateau peut se limiter à une ou plusieurs régions de France (Bretagne, Occitanie…), en plus des pays. Dans sa fenêtre de réglage, « Essayer ce périmètre » montre ce qu'il aurait reçu avec ces réglages : pré-alertes des 30 derniers jours et événements récents, sans rien enregistrer ni envoyer.

**Développeur.** coordination-zones.js : `france` (13 régions, 300 points de veille), écrit par tools/coord_zones_build.py. Moteur : `frRegion`, `frRegions`, `covered` à trois paramètres, `replay` ; zones avec `fr`. Robot : `fr_region`, `in_scope`, codes « FR-XXX » acceptés dans le profil, alertes événements filtrées par région. Back-office : vault.js chargé à la demande pour l'essai. Tests : test_regions_v0199.py et parcours « périmètres au back-office ».

## v0.198 – Prévisions jugées sur les faits

**Utilisateur.** Moins de fausses alertes : une prévision que les faits n'ont jamais confirmée (verglas en France : 0 sur 316) reste visible « à surveiller », mais n'envoie plus d'e-mail. Le bilan des pré-alertes s'écrit dès 6 h après la période annoncée, sans attendre vos chiffres d'appels. Dès cinq pré-alertes vérifiées, l'e-mail et la page de preuves indiquent combien de fois le scénario s'est confirmé.

**Développeur.** foresight_verif : `episodes` (une chaîne large mais juste n'est pas pénalisée point par point), `unproven` → `fiabilite.non_confirmee` ; chains.py réécrit data/chains.json avec la fiabilité ; le moteur plafonne la gravité de l'indice à 1. coordination_bilan : `kpi_pending` (faits écrits tout de suite, impact complété pendant 7 jours, une seule lecture quand aucun KPI n'est importé), `record_of` → `evidence.record`. Tests : test_fiabilite_v0198.py.

## v0.197 – Analyste IA : message clair avant branchement

**Utilisateur.** Administration → Analyste IA : tant que l'agent n'est pas branché, l'onglet affiche la marche à suivre au lieu de « serveur injoignable ».

**Développeur.** analyste.js : une fonction Supabase absente répond 404 sans en-tête CORS, lue comme une panne de réseau ; on vérifie que la base répond avant d'afficher la marche à suivre. Parcours « analyste IA » adapté.

## v0.196 – Onglet « Analyste IA »

**Utilisateur.** Nouvel onglet Administration → Analyste IA, réservé aux administrateurs : poser une question, faire lire une pré-alerte d'un œil critique, écrire la note de la semaine. L'agent reçoit les incidents et les pré-alertes d'Angor, cherche sur le web si besoin et répond en quelques minutes ; le coût s'affiche à chaque réponse. Un bouton sur la page de preuves d'une pré-alerte y mène directement. L'onglet reste inactif tant que l'agent n'est pas branché (guide de mise en ligne, partie L).

**Développeur.** `supabase/functions/angor-analyst` (Deno, SDK Anthropic 1.25.0, Managed Agents) : contrôle `is_admin` avant tout appel, trois missions fermées, `budget.max_list_cost` par séance (0,15 $ / 0,15 $ / 0,60 $), 10 demandes par jour, budget du mois (`ANGOR_MONTHLY_CENTS`, 10 $) calculé sur les séances de l'agent ; aucune table ajoutée. Page : docs/analyste.js prépare la matière (30 000 caractères au plus, sans compte ni e-mail), suit la séance toutes les 6 s, échappe la réponse. Secrets : ANGOR_AGENT_KEY, ANGOR_AGENT_ID, ANGOR_ENV_ID. Tests : test_analyste_v0196.py, parcours « analyste IA ».

## v0.195 – Chargement plus rapide, téléphone d'astreinte, petites localités

**Utilisateur.** La carte et la coordination s'ouvrent plus vite : les fichiers de la page arrivent ensemble au lieu d'un par un. Au téléphone, la coordination montre tout de suite les signaux à trier ; toucher un signal ouvre sa fiche, un bouton ramène à la liste, et l'onglet ouvert reste visible. Les incidents survenus dans de petites localités (à partir de 500 habitants) sont placés au bon endroit au lieu du centre de la province. « Bagdad annonce… » ne place plus un incident à Bagdad.

**Développeur.** Vitesse : `publish.preload_scripts` écrit en tête un `<link rel="preload">` par script (la CSP en <meta> désactive l'anticipation du navigateur ; mesure locale avec 250 ms de latence : carte 4,8 s → 1,7 s, coordination 3,9 s → 1,1 s) ; vault.js demande les fichiers réservés en parallèle. Lieux : `Gazetteer.geocode_fine` (GeoNames cities500, seulement pour un lieu nommé par l'IA, homonymes éloignés refusés sauf province citée), `admin1.find` exige une préposition de lieu pour la province de la capitale. Téléphone : règles sous 700 px dans coordination.html et incident.css, `settle` centre l'onglet ouvert. IA : une réponse coupée est comptée et ses fiches entières gardées. Tests : test_localites_v0195.py, test_prechargement_v0195.py, parcours « astreinte au téléphone ».

## v0.194 – Situation en cours, périmètres par plateau et par scénario

**Utilisateur.** Les e-mails distinguent deux cas : « Pré-alerte » quand quelque chose est annoncé, « Situation en cours » quand elle a déjà commencé. Le périmètre se règle au back-office : chaque plateau a un métier et ses propres zones (bouton « Dupliquer » pour créer un centre par pays), et chaque scénario peut être limité à des pays ou régions. Un plateau n'est plus annoncé en hausse pour une zone qu'il ne couvre pas. Le rattrapage des traductions longues démarre maintenant.

**Développeur.** Moteur : `stageOf`, `pattern.zones`, `projection` par zone et par métier (`trade`, `countries`), `z.stage` et `z.impacts` transmis par anticipation_eval.js. Robot : `pattern_zones`, `scoped_desks`, `fresh` reprend l'étape et les impacts de la zone, objet « now » dans mail_style.KINDS. Back-office : champ métier, duplication, zones par scénario ; aucun SQL (settings de l'organisation). Tests : test_perimetres_v0194.py, parcours « périmètres au back-office » dans tests/e2e/usage.mjs. Réglage ai.translation : 0,30 $ par jour, sans date de départ.

## v0.193 – Traductions longues : rattrapage relancé et étalé

**Utilisateur.** Le rattrapage des traductions longues (guides pays, conseils officiels, titres des sources) était presque à l'arrêt : 3 à 6 textes par collecte pour près de 40 000 en attente. Il reprendra le 1er janvier, étalé sur une dizaine de jours, pour ne pas dépasser le budget de décembre. Les incidents, eux, sont déjà traduits à chaque collecte.

**Développeur.** traduction.py : délai par étape (`t0` remis à zéro dans `run`), plafond quotidien `files_per_day_usd` et date de départ `files_from` pour l'étape des fichiers, appels à 150 s sans relance immédiate (une réponse trop longue est facturée quand même). Réglages dans settings.json, ai.translation.

## v0.192 – Pré-alertes : seuils par type de risque et bilan honnête

**Utilisateur.** Pré-alertes plus justes, d'après la revue des 54 premières. Une « coupure » de courant n'est plus prise pour un « coup » d'État (cinq pré-alertes d'évacuation à tort). Un même incident raconté par deux médias ne compte plus deux fois. Le seuil dépend du type de risque : 5 pour l'évacuation et les grands départs ; pour les tempêtes et les crues, 4 en France et dans les pays de vos équipes, 4,5 ailleurs. L'onglet Bilan ne confirme plus une pré-alerte que si l'événement est arrivé après l'envoi et dans la zone annoncée ; il signale aussi les situations déjà en cours à l'envoi.

**Développeur.** coordination-anticipation.js : `wordRx` (début de mot, mot entier jusqu'à 4 lettres, cas « coup »), `sameStory` et un fait propre par indice (couplage) dans `score`, planchers MIN_THRESHOLD / MIN_ABROAD par zone (`threshold` porté par la zone, repris par anticipation_eval.js et coordination.fresh). coordination_bilan.facts_from_events : zone (300 km ou pays), après l'envoi, hors indices déclencheurs, statut « ailleurs », drapeau `deja`. Affichage dans coordination.js, kpi-lib.js et le bilan mensuel. doc/COORDINATION.md mis à jour ; tests/test_revue_prealertes_v0192.py.

## v0.191 – Sources : Zimbabwe, Sri Lanka et Bolivie lus directement

**Utilisateur.** Plus d'incidents remontés au Zimbabwe, au Sri Lanka et en Bolivie, jusqu'ici lus seulement par Google News : 10 sources sont lues directement (Daily News, 263Chat, allAfrica Zimbabwe ; Ada Derana, EconomyNext, Daily News, The Island, Uthayan en tamoul ; Los Tiempos, eju.tv). Des incidents graves passaient à travers le tri et sont désormais sur la carte : les embuscades contre la police et l'armée (« Emboscada a policías en el Chapare deja tres muertos », « Police ambushed… »), les prises de terres armées en Bolivie (« Avasalladores armados toman predio »), les heurts avec la police et les « cachorros de dinamita » des mineurs, et en tamoul les attaques au sabre de Jaffna et les fusillades. Le sport (« Bolívar tiende una emboscada a The Strongest »), la politique et le cinéma restent hors carte.

**Développeur.** config/sources.json : 10 flux `rss` (`dailynews_zw`, `chat263_zw`, `allafrica_zw`, `adaderana_lk`, `economynext_lk`, `dailynews_lk`, `island_lk`, `uthayan_lk`, `lostiempos_bo`, `eju_bo`), répertoriés par Feedspot ou publiés par l'éditeur, non lus depuis la séance (la veille des sources signalera ceux qui ne répondent pas). veille/press.py : embuscades en formes ciblées (« emboscada a policías », « en una emboscada », « ambush on », « police ambushed »…), « avasalladores armados », « shooting incident », tamoul « வாள்வெட்டு » et « துப்பாக்கிச் சூட்டில் » (attaques) ; « se enfrentan con policías », « cachorros de dinamita » (troubles). Registre des licences et traductions du classeur régénérés. Test : tests/test_couverture_zimbabwe_sri_lanka_bolivie_v0191.py.

## v0.190 – Sources : Ouganda, Tanzanie et Indonésie lus directement

**Utilisateur.** Plus d'incidents remontés en Ouganda, en Tanzanie et en Indonésie, jusqu'ici lus seulement par Google News : 12 sources sont lues directement (Nile Post, The Ankole Times, Watchdog Uganda, allAfrica Ouganda ; The Citizen, Mwananchi en swahili, allAfrica Tanzanie ; l'agence ANTARA, detikNews, JPNN national et JPNN Papouasie, Waspada), plus le canal Telegram officiel du Daily Monitor. Des incidents graves passaient à travers le tri et sont désormais sur la carte : en Indonésie les attaques des groupes armés de Papouasie (« KKB tembak mati dua prajurit TNI »), les échanges de tirs, les heurts entre villages et les explosions à la bombe avec leur bilan ; en Ouganda les razzias des guerriers karimojong ; en swahili les attaques meurtrières (« Watu watano wauawa katika shambulio »). Une flambée de choléra en swahili (« mlipuko wa kipindupindu ») reste un fait de santé, pas une explosion. Le sport, les annonces et les visites officielles restent hors carte.

**Développeur.** config/sources.json : 12 flux `rss` (`nilepost_ug`, `ankoletimes_ug`, `watchdog_ug`, `allafrica_ug`, `thecitizen_tz`, `mwananchi_tz`, `allafrica_tz`, `antara_en`, `detiknews_id`, `jpnn_id`, `jpnn_papua`, `waspada_id`) et canal Telegram `DailyMonitor` ; 1 flux lu par un service tiers, les autres répertoriés par Feedspot ou publiés par l'éditeur (la veille des sources signalera ceux qui ne répondent pas). veille/press.py : `ID_DEAD` (morts et blessés en indonésien, dans la violence, les bilans et le « fait récent »), nombres indonésiens et swahilis dans `_NUM_WORDS`, groupes armés (KKB, TPNPB, OTK, JAD, MIT Poso, guerriers karimojong, Ahlu Sunna wal Jamaa), attaques et conflit armé (tembak mati, ledakan bom, kontak tembak, bentrok antarwarga), cibles publiques et de sûreté indonésiennes, « mlipuko » parmi les explosions ambiguës et « bomu », « ledakan bom » parmi les intentions. veille/langs.py : morts swahilis (wauawa, wafariki, yaua…). Registre des licences et traductions du classeur régénérés. Test : tests/test_couverture_ouganda_tanzanie_indonesie_v0190.py.

## v0.189 – Sources : Équateur et Salvador lus directement

**Utilisateur.** Plus d'incidents remontés en Équateur et au Salvador, jusqu'ici lus seulement par Google News : 9 journaux sont lus directement (El Universo, El Comercio, La Hora, El Mercurio de Cuenca, Ecuador Times ; Diario Co Latino, La Página, El Salvador Times, Diario1). Des incidents graves passaient à travers le tri et sont désormais sur la carte : les massacres et mutineries de prison (« Motín carcelario… deja 6 reos muertos », « Amotinamiento en la cárcel de Turi »), les affrontements des groupes criminels équatoriens (Los Lobos, Los Choneros, Los Tiguerones), les attentats à l'explosif contre des ponts, péages et pylônes, les bus incendiés par les extorqueurs, les enlèvements par une « banda criminal » et les blocages de routes des grèves nationales. Le sport (« motín en el vestuario », le club « Los Lobos »), les arrestations et les suites judiciaires restent hors carte.

**Développeur.** config/sources.json : 9 flux `rss` (`eluniverso_ec`, `elcomercio_ec`, `lahora_ec`, `elmercurio_ec`, `ecuadortimes_ec`, `colatino_sv`, `lapagina_sv`, `elsalvadortimes_sv`, `diario1_sv`), adresses répertoriées par Feedspot, non lues depuis la séance (la veille des sources signalera ceux qui ne répondent pas). veille/press.py : attaques (masacre carcelaria, reos asesinados/muertos, atentado con explosivos, queman/incendian bus, secuestra a) ; troubles (motín carcelario et variantes, amotinamiento, bloquean vías) ; groupes armés et criminalité d'ordre public (Los Lobos, Los Choneros, Los Tiguerones, Chone Killers, Los Lagartos, GDO, banda criminal, extorsionadores, vacunadores) ; cibles publiques (puente, peaje, torre eléctrica). Registre des licences et traductions du classeur régénérés. Test : tests/test_couverture_equateur_salvador_v0189.py.

## v0.188 – Sources : Soudan du Sud, Libye et Tchad lus directement

**Utilisateur.** Plus d'incidents remontés au Soudan du Sud, en Libye et au Tchad, jusqu'ici lus seulement par Google News : 8 sources sont lues directement (Eye Radio, Sudans Post, Catholic Radio Network ; Libya Herald, Ean Libya en arabe, l'agence officielle libyenne LANA ; Tchadinfos, Le Pays). Des incidents graves passaient à travers le tri et sont désormais sur la carte : au Soudan du Sud les razzias de bétail meurtrières (« Cattle raiders kill five »), les attaques de « jeunes armés », les affrontements entre l'armée (SSPDF) et l'opposition armée (SPLA-IO, White Army, NAS) ; au Tchad les conflits entre agriculteurs et éleveurs et les vols de bétail meurtriers. Les nominations, les appels au dialogue, le sport et les meurtres isolés restent hors carte.

**Développeur.** config/sources.json : 8 flux `rss` (`eyeradio_ss`, `sudanspost_ss`, `catholicradio_ss`, `libyaherald_ly`, `eanlibya_ly`, `lana_ly`, `tchadinfos_td`, `lepays_td`), tous lus depuis la séance le 24/12. veille/connectors/rss.py : option `utc_offset` (heures) pour les flux qui datent sans fuseau (LANA : « 2026-12-23 08:12:17 », heure de Tripoli), appliquée seulement aux dates sans fuseau. veille/press.py : razzias de bétail, « armed youth », vol de bétail (attaque et groupe armé) ; SSPDF, SPLA-IO, SPLM-IO, White Army, NAS, conflits agriculteurs-éleveurs et violences intercommunautaires (conflit armé). Registre des licences et traductions du classeur régénérés. Test : tests/test_couverture_soudan_sud_libye_tchad_v0188.py.

## v0.187 – Sources : Bangladesh et Mexique lus directement

**Utilisateur.** Plus d'incidents remontés au Bangladesh et au Mexique, jusqu'ici lus seulement par Google News : 11 journaux sont lus directement (Prothom Alo English, Bangla Tribune, Jago News 24, Dhaka Post ; Reforma, El Norte, El Informador, SinEmbargo, El Diario de Juárez, El Siglo de Torreón, Mexico News Daily). Des incidents graves passaient à travers le tri et sont désormais sur la carte : au Mexique les fusillades (« balacera »), exécutions, enlèvements de groupe, assassinats d'élus et fosses clandestines ; au Bangladesh les incendies volontaires pendant les hartals, et en bengali les tués par balles, les lynchages et les attaques à la machette. Le sport, la culture et les faits divers isolés restent hors carte.

**Développeur.** config/sources.json : 11 flux `rss` (`prothomalo_en`, `banglatribune_bd`, `jagonews24_bd`, `dhakapost_bd`, `reforma_mx`, `elnorte_mx`, `informador_mx`, `sinembargo_mx`, `diario_juarez`, `siglo_torreon`, `mexiconewsdaily`) ; 1 flux lu depuis la séance, les autres répertoriés par Feedspot (la veille des sources signalera ceux qui ne répondent pas). veille/press.py : mots d'attaque espagnols (balacera, ejecutan a, asesinan a, secuestran a, privan de la libertad), anglais (set on fire, set ablaze, beaten/hacked to death, mob lynch) et bengalis ; fosses clandestines dans `MASS_WORDS` et `PUBLIC_CRIME_WORDS` ; `VIOLENCE_WORDS` complété (ejecutan, balean, set on fire, to death, নিহত, আহত…). Registre des licences et traductions du classeur régénérés. Test : tests/test_couverture_bangladesh_mexique_v0187.py.

## v0.186 – Sources : Pakistan, Nigeria et Haïti mieux couverts

**Utilisateur.** Plus d'incidents remontés au Pakistan, au Nigeria et en Haïti : 14 journaux de ces pays sont lus directement (The Express Tribune, Dawn Balouchistan, The Frontier Post, Independent Urdu, Arab News Pakistan ; Vanguard, Daily Post, Channels TV, The Guardian Nigeria, Leadership ; Le Nouvelliste, HaïtiLibre, Juno7, The Haitian Times), plus le canal Telegram officiel de Punch. Des incidents graves passaient à travers le tri et sont désormais sur la carte : attaques de « bandits » au Nigeria (« Bandits kill 20 villagers in Zamfara »), ISWAP, gangs armés d'Haïti (Viv Ansanm, Gran Grif), et en ourdou les policiers tués, les attaques de drone et les bilans chiffrés. Les matchs, les films et les faits divers locaux restent hors carte.

**Développeur.** config/sources.json : 14 flux `rss` (`tribune_pk`, `dawn_balochistan`, `frontier_post`, `independent_urdu`, `arabnews_pk`, `vanguard_ng`, `dailypost_ng`, `channelstv_ng`, `guardian_ng`, `leadership_ng`, `lenouvelliste_ht`, `haitilibre_en`, `juno7_ht`, `haitian_times`) et canal Telegram `PunchNewspaper` ; 2 flux lus depuis la séance, les autres répertoriés par Feedspot (la veille des sources signalera ceux qui ne répondent pas). veille/press.py : « bandits » avec verbe d'attaque, « gangs armés », ISWAP et « Fitna al-Khawarij » en terrorisme, Lakurawa, Ansaru, Viv Ansanm, Gran Grif en groupes armés ; ourdou : `UR_DEAD` (morts, tués, « martyrs », blessés), bilans chiffrés (`_UR_DEAD_RE`, `_UR_TOLL_RE`), mots de sûreté (agents, drones, groupes interdits), « حملہ » dans les faits de conflit. Registre des licences et traductions du classeur régénérés. Test : tests/test_couverture_pakistan_nigeria_haiti_v0186.py.

## v0.185 – Tout en français et en anglais, partout

**Utilisateur.** Tout ce qu'affiche Angor existe maintenant en français et en anglais, sans dépendre du navigateur : carte, fiches d'incident, titres des sources, chronologies de crise, rapports pays, briefs, agenda, conseils officiels, guides pays, prestataires, publications, actualité économique, signaux et preuves d'Angor Coordination, page Fiabilité, e-mails. Le texte d'origine reste au survol sur la carte et dans les rapports. La carte des risques suit enfin la langue choisie. Les traductions se remplissent en quelques heures après la mise en ligne, les incidents les plus récents d'abord.

**Développeur.** veille/traduction.py : étape unique du robot. `events` pose title_fr/en et summary_fr/en avant les crises, les alertes et les e-mails ; `files` lit les textes affichés (SPEC) et écrit docs/data/tr/<fichier>.<langue>.js ; mémoire data/traductions.json (un texte n'est payé qu'une fois), contrôle des nombres, 60 appels et 170 s par collecte, 6 $ par mois, réserve gardée pour la lecture de presse. docs/vault.js : chargement des traductions, `AngorMem` / `AngorLoc`, `setLang`, ?lang= retenu. Affichages branchés dessus (app, brief, report, incident, coordination, prealerte, fiabilite, risques, rapport-sites, carte-risques). Preuves de pré-alerte avec label_fr/label_en et summary_en ; signaux d'événement avec title_en. Garde-fou : tests/test_traduction_v0185.py refuse un titre ou un résumé affiché brut.

## v0.184 – Un incident, un e-mail, un objet clair

**Utilisateur.** Un incident ne donne plus qu'un e-mail, avec un objet qui dit de quoi il s'agit : « Alerte (ou Pré-alerte) - type de risque - niveau - descriptif ». L'accident de la RN 59 à Saint-Dié du 22 décembre avait déclenché 18 messages : Bison Futé l'avait découpé en plusieurs fiches, et trois plateaux partageaient la même adresse. Les fiches d'une même situation sont maintenant réunies, chaque adresse reçoit un seul message qui cite tous ses plateaux, et un incident de même type à moins de 10 km et de 6 h du premier ne renvoie pas d'e-mail, sauf s'il est plus grave. Il reste visible dans Angor.

**Développeur.** bison_fute : une fiche par situation (`group`, `describe`, titre route + commune + état, `title_en`, `merged` = anciens identifiants pour ne pas réalerter) et `fold` replie la mémoire existante. mail_style.subject : objet commun aux alertes événements, sites, seuils pays, pré-alertes et mises à jour. coordination_events : `recipients` (un envoi par adresse, un retour enregistré par plateau), `same_incident` (10 km, 6 h, pas plus grave ; jamais pour un fait situé au pays près). coordination.notify_zones : regroupement par adresse. `title_en` transmis au moteur d'anticipation pour les e-mails anglais.

## v0.183 – Relais IA : fin des réponses vides

**Utilisateur.** Synthèse IA du brief, Travel buddy et avis go/no-go : le relais IA dépensait toute sa réponse en réflexion interne et renvoyait un texte vide (« AI unavailable »). Corrigé dans le relais, à recopier une fois dans Cloudflare. Le bouton du brief dit maintenant ce qui ne va pas (quota, réponse vide) et permet de réessayer.

**Développeur.** tools/buddy-worker.js : `thinking: {type: "disabled"}` pour Haiku 5.x (comme veille/llm.py), réponse vide renvoyée en erreur 502 (`empty_max_tokens`) au lieu de 200. docs/brief.js : messages d'erreur. Test : relais exécuté sous Node avec une API simulée. Action : recopier tools/buddy-worker.js dans le Worker « angor-buddy ».

## v0.182 – Grèves : deux réglages après un premier passage réel

**Utilisateur.** Deux erreurs de tri corrigées dans les grèves : une profession seule qui annonce une « grève générale » (internes) et les pilotes de fret ne comptent plus.

**Développeur.** veille/greves.py : `SECTORAL` contrôlé sur toutes les versions du titre, fret ajouté à `MINOR`. Limite connue : une grève générale limitée à une ville reste vue comme massive ; il faut de toute façon deux sources pour déclencher.

## v0.181 – Grèves : transports ou risque d'émeutes, rien d'autre

**Utilisateur.** Les grèves ne déclenchent plus que deux scénarios. « Grosse grève dans les transports » : aérien, rail, métro d'une grande ville, ferries, routiers au niveau national. « Mobilisation massive : risque d'émeutes » : grève générale ou nationale, ou au moins 50 000 manifestants ou 100 interpellations. Tout le reste (supermarchés, écoles, usines, bus d'une ville, une seule ligne de train…) est écarté des pré-alertes et de l'agenda. Un même article lu par l'agenda et par la presse ne compte plus deux fois.

**Développeur.** veille/greves.py : tri par règles de mots (sans IA), marque `strike` (« transport », « massive » ou les deux) posée sur événements, articles et agenda ; testé sur les titres réels du 22/12/2026. Moteur : filtre d'indicateur `strike`, `sameFact()` (même adresse ou même titre). Scénarios types GREVE (revu) et GREVE_EMEUTES (nouveau, SUR +40 %, TRAV +25 %, AUTO +15 %). `upgrade_strikes()` : le robot remplace une seule fois l'ancien scénario s'il n'a jamais été modifié à la main (seuil, impacts et activation gardés) et ajoute le nouveau. Aucun SQL.

## v0.180 – Pré-alertes vérifiables : faits, sources et carte zoomable

**Utilisateur.** Les e-mails de pré-alerte sont factuels et vérifiables. Pour chaque indicateur : combien de faits, quand, où, quelles sources, puis chaque fait avec sa date, sa cotation et le lien vers sa source ; l'extrait et le motif sont en info-bulle. Le score est expliqué (« 1,3 fois le seuil de déclenchement ») et n'apparaît plus comme une note « 5,3 / 4 ». La carte de l'e-mail montre villes, pays et une vignette de situation ; un clic ouvre une page de preuves avec une carte zoomable, le calcul du score et toutes les sources. Plus d'avalanche : au-delà de deux zones pour un scénario, un seul e-mail ; après trois e-mails du même scénario en 24 h, seules les intensités fortes partent.

**Développeur.** docs/prealerte.html et prealerte.js (lecture seule, droits de la base). Moteur : preuves enrichies (url, lieu, cotation, médias, extrait, `matchedWord`). Robot : `evidence_lines()`, `proof_url()`, `mailable()` (MAX_PER_DAY), `notify_zones()` (MAX_SEPARATE) remplace `notify_lists()` ; Telegram reste sans lien d'article. Mini-carte : `_references()`, `_inset()`, vue deux fois plus serrée. Carte cliquable aussi dans les alertes événements et de sites. Une messagerie n'exécutant aucun programme, la carte zoomable ne peut pas être dans l'e-mail lui-même. Tests : tests/test_preuves_v0180.py et parcours d'usage.

## v0.179 – Fausses pré-alertes de télécoms : la cause est supprimée

**Utilisateur.** Fin des fausses pré-alertes « panne de téléphonie ». Les alertes envoyées par Angor étaient recomptées comme des signaux internes et ajoutées à toutes les zones du monde ; ce n'est plus le cas. Une pré-alerte demande désormais au moins deux faits distincts venant de deux sources différentes. Les scénarios « baisse de nos moyens » ne regardent que les pays où travaillent vos équipes (France par défaut, réglable dans Réglages → Organisation & e-mails), et le seuil du scénario téléphonie passe de 4 à 5. Les micro-coupures d'Internet mesurées par IODA sont écartées : neuf sur dix étaient du bruit.

**Développeur.** Moteur : signaux « Alerte Angor » exclus d'`indices()`, `independent()` (deux faits, deux sources), `opts.base` pour `effect: capacite`, `MIN_THRESHOLD`. Robot et page transmettent `settings.base_countries`. IODA : `min_score` 1 000 → 10 000, gravité 3 à partir de 50 000 (la durée seule ne compte plus), pays instable (≥ 4 coupures en 3 jours) plafonné à 2, départ simultané dans 8 pays écarté ; fiches en mémoire sous le seuil retirées (`ioda.noise`). Seuils tirés de 756 fiches réelles. Test : l'e-mail de Saint-Marin du 22/12 rejoué.

## v0.178 – Parcours d'usage testés à chaque envoi, relecture en un double-clic

**Utilisateur.** Pour mesurer la fiabilité du tri, il suffit maintenant de double-cliquer sur relire.bat : le classeur des 100 fiches s'ouvre ; une fois corrigé, glissez-le sur le même fichier pour l'importer. Rien d'autre ne change à l'écran.

**Développeur.** tests/e2e/usage.mjs : 22 contrôles sur données et compte fictifs (pré-alerte par zone, accueil par métier, suivi d'un incident, titre et lien piégés, anglais, aucun débordement sur 10 pages en 390 px), lancés par `npm test` après le test de fumée, donc par GitHub à chaque envoi ; ils échouent bien sur la v0.171. Point 3 de la liste (incidents « au pays près ») clos après mesure : 754 des 825 cas sont des coupures Internet nationales (IODA), bien situées par nature ; il en reste 71 sur 10 128. relire.bat remplace les trois commandes du jeu de test.

## v0.177 – Accueil par métier et bilan mensuel des plateaux

**Utilisateur.** Accueil par métier : dans « Plus » → Profil d'affichage (ou « Mon compte »), quatre nouveaux profils, Habitation, Automobile, Travel et Sûreté. La carte se filtre sur les risques du métier, et « Mon briefing » s'ouvre sur ses incidents des 72 dernières heures, dans les pays suivis ou, à défaut, sa zone habituelle. Bilan mensuel : si vous cochez la case dans Réglages → Organisation & e-mails, chaque liste reçoit au début du mois ce qu'Angor lui a envoyé, ses réponses, la pertinence, et les réglages à revoir.

**Développeur.** docs/app.js : `PROFILES_UI` (cats, geo), `jobEvents()`, rubrique `job` du briefing ; mêmes risques que les 4 plateaux de démonstration (test). veille/coordination_mensuel.py : `due()` (option `settings.monthly_review`, du 1er au 7, après 7 h), `tally()`, `advice()` (règles simples, jamais appliquées seules), envoi noté dans `monthly_done` avant de partir. Aucun SQL.

## v0.176 – Alertes plus claires et suivi des incidents

**Utilisateur.** Les alertes événements sont plus claires : l'objet commence par la gravité, puis cinq lignes (risque, gravité, lieu, heure, fiabilité en clair) et un résumé. Un incident déjà signalé est maintenant suivi pendant 3 jours : s'il s'aggrave, est démenti ou se confirme, les plateaux déjà prévenus reçoivent une « Mise à jour », au plus trois par incident. La fiche de l'incident a une rubrique « Suivi » : première détection, évolution de la situation, incidents voisins depuis.

**Développeur.** veille/coordination_events.py : `reliability()`, `change()`, `follow()` (evidence.sources et evidence.updates, enregistrés avant l'envoi pour ne jamais répéter un e-mail) ; une fiche fusionnée dans une autre n'est plus alertée deux fois ; signaux « écartés » non suivis ; pas de boutons de retour dans une mise à jour (les statistiques ne bougent pas). docs/incident.js : `followUp()`. Tests : tests/test_suivi_incident_v0176.py.

## v0.175 – Plus rapide, plus confortable au téléphone

**Utilisateur.** La carte s'ouvre environ 15 % plus vite sur un téléphone moyen (3,2 s au lieu de 3,9 s, mesuré ici) : le moteur du fond de carte et les graphiques ne se chargent que lorsqu'ils servent. Sur téléphone : boutons plus grands, plus d'agrandissement intempestif à la saisie sur iPhone, le brief de mission ne déborde plus, les boutons + et − (cachés sous le Travel buddy) laissent la place au pincement.

**Développeur.** app.js découpé, première étape : textes FR/EN dans app-textes.js (79 Ko, `window.AngorTextes`), app.js passe de 377 à 298 Ko. `AngorLib(src)` (lib-lazy.js) charge Chart.js (index, coordination, kpi) et MapLibre (index) à la demande, une seule fois. Règles tactiles dans brand.css. Copie hors ligne v17. Légende des catégories limitée à 9 lignes (elle était coupée).

## v0.174 – Revue de sécurité

**Utilisateur.** Revue de sécurité. Les pages n'acceptent plus que les scripts d'Angor : un lien ou un texte piégé, venu d'un flux de presse ou d'une fiche prestataire, ne peut plus rien exécuter. Les liens publiés qui ne sont pas des adresses web normales sont vidés. Les données réservées sont lues comme de simples données, jamais comme du programme. Rien ne change à l'usage.

**Développeur.** Politique de sécurité de contenu (balise meta) sur les 28 pages, sans script en ligne ni eval : scripts des pages d'aide et de méthode sortis dans page-theme.js et methodologie.js, attributs `onerror` retirés, `vault.js` lit les fichiers `window.VS_X = …` par JSON.parse (repli par blob:). `publish.clean_links()` et `AngorProviders.web()` n'acceptent que http(s). Contrôlé aussi : aucun secret dans le dépôt ni son historique, fonctions SQL à privilèges avec search_path fixé, webhooks (adresse publique obligatoire), dépendances (une alerte Pillow sans effet ici : ImageMath n'est pas utilisé). Limite de GitHub Pages : pas d'en-têtes, donc pas de protection contre l'inclusion du site dans un cadre. Le test de fumée échoue désormais à toute violation.

## v0.173 – Pré-alertes : une par zone, blocage dans un rayon de 300 km

**Utilisateur.** Une pré-alerte ouverte ne bloque plus que sa zone, dans un rayon de 300 km : l'Île-de-France couvre la Picardie, mais pas Bordeaux ni Montpellier, et Gaza ne masque plus le Niger. Chaque zone nouvelle a son propre e-mail, dont l'objet nomme le lieu (« Niger, secteur de Niamey »). Un indice national (jour férié, grève nationale) n'est pas répété région par région. Sur les 28 jours rejoués : environ 53 pré-alertes, contre 27 quand une seule bloquait tout le scénario (et 43 avec la règle d'origine, qui mélangeait les pays).

**Développeur.** Moteur : `covers(o, z)` et `openAreas()` (partagés page/robot), zones distinctes à plus de `ZONE_KM` même dans un pays, `local` (zone qui tient par ses indices localisés) ; une chaîne de risque dont les points sont groupés devient une zone localisée. Robot : `fresh()` remplace `_taken()`, un signal par zone (5 au plus par scénario et par passage), `evidence.zones` garde lat/lon ; `minimap.near_city()` nomme le secteur. Un signal d'avant la v0.172, sans zone, couvre ses pays (ou tout s'il n'en indique aucun).

## v0.172 – Pré-alertes : même zone, et des indices pesés

**Utilisateur.** Les pré-alertes n'additionnent plus des indices sans lien : le score se calcule zone par zone (moins de 300 km, ou même pays), et l'e-mail décrit une seule zone, celle qui concerne le plateau, en citant les autres à part. Chaque indice pèse selon la fiabilité de sa source, sa gravité et le nombre d'incidents ; un seul indice ne déclenche jamais. Sur les 28 derniers jours rejoués : 43 pré-alertes avec l'ancienne règle, 27 avec la nouvelle, aucune nouvelle ajoutée. Les e-mails affichent enfin les points et rayons sur la carte (ils manquaient depuis la v0.169). Les vigilances météo européennes sont placées sur les zones touchées, et non plus au centre du pays.

**Développeur.** `evaluate()` (docs/coordination-anticipation.js, partagé page/robot) : ancres par indice localisé et par pays, `ZONE_KM` = 300, force 0,3 à 1,3 (`strength()` : cotation de l'Amirauté, gravité, nombre), au moins deux indicateurs sauf poids seul ≥ seuil ; résultat enrichi de `zones`. tools/anticipation_eval.js transmet `zones`, `points`, `force`, `n`. veille/coordination.py : `_data()` garde lat, lon, precision et admiralty (perdus avant : carte vide), `focus()` choisit la zone du plateau, `evidence.zones`. Meteoalarm : `locate()` (départements français par points_fr.json, régions déjà en mémoire ailleurs), sinon précision « country ». Mini-carte : pas de point pour un indice au pays près. Démo « coupures » : « véhicule en panne » n'est plus pris pour une panne de courant (scénarios déjà chargés : à corriger à la main). Tests : tests/test_prealertes_zones_v0172.py.

## v0.171 – Sources : couverture pilotée de l'Afghanistan, de l'Éthiopie et du Niger ; amharique et oromo lus

**Utilisateur.** L'Afghanistan, l'Éthiopie et le Niger, suivants du tableau de couverture, reçoivent 12 flux d'information directs, plus rapides que la recherche par Google News : Afghanistan (Pajhwok, Amu TV, Rukhshana Media, Zan Times, BBC en pachto), Éthiopie (Ethiopia Insight, Zehabesha, The Reporter, BBC en amharique et en oromo, et le canal Telegram de Borkena), Niger (Aïr Info d'Agadez, BBC en haoussa). Les groupes armés d'Éthiopie et d'Afghanistan sont reconnus (« Fano militia », « OLA fighters », « Taliban fighters », « National Resistance Front », « ISKP ») : leurs attaques et enlèvements entrent sur la carte, une ville italienne nommée Fano ou une réunion politique n'y entrent pas. Les titres en amharique sont mieux compris (tués, morts, blessés, militants, bilans chiffrés : « 15 ሰዎች ተገደሉ » donne la gravité du bilan) et l'oromo, première langue d'Éthiopie, devient une langue lue par le tri.

**Développeur.** config/sources.json : 12 sources `rss` (`pajhwok`, `amu_tv`, `rukhshana`, `zan_times`, `bbc_pashto`, `ethiopia_insight`, `zehabesha`, `reporter_et`, `bbc_amharic`, `bbc_afaanoromoo`, `air_info`, `bbc_hausa` ; `filter: security`, `max_items: 40`, cotations B ou C ; services BBC sans pays par défaut) ; telegram : `borkena` (ET, D, vérifié le 22/12). veille/press.py : groupes armés dans `armed_conflict` et `ARMED_GROUP_WORDS` ; amharique dans `EXTRA_WORDS["armed_conflict"]`, `AM_DEAD` (`VIOLENCE_WORDS`, `FRESH_WORDS`), bilans `_AM_DEAD_RE` / `_AM_TOLL_RE` (classify, casualty_toll). veille/langs.py : langue `om` (oromo). Registre des licences régénéré ; tools/risk_workbook_en.json (12 licences) ; doc/CONNECTEURS.md, doc/A_FAIRE_CLAUDE.md. Test test_couverture_afghanistan_ethiopie_niger_v0171.py.

## v0.170 – Sources : couverture pilotée du Cameroun et de la Chine ; crise anglophone et chinois mieux lus

**Utilisateur.** Le Cameroun et la Chine, 4e et 5e pays suivis les moins couverts, reçoivent 9 flux d'information directs : Cameroun (Mimi Mefo Info, Cameroon News Agency, Journal du Cameroun, Le Bled Parle en anglais), Chine (China Digital Times, Sixth Tone, BBC News 中文, RFI 中文) et Hong Kong (Hong Kong Free Press). Les attaques des séparatistes armés du Nord-Ouest et du Sud-Ouest du Cameroun (« Separatist fighters kill… », « Amba fighters abduct 10 students ») entrent désormais sur la carte ; une manifestation séparatiste en Catalogne reste une manifestation. Les titres en chinois sont mieux compris : morts, blessés et bilans chiffrés (« 12名矿工遇难 ») font entrer les explosions d'usines et de mines, avec la gravité du bilan.

**Développeur.** config/sources.json : 9 sources `rss` (`mimi_mefo`, `cna_cameroon`, `journal_du_cameroun`, `lebledparle_en`, `china_digital_times`, `sixth_tone`, `bbc_zhongwen`, `rfi_cn`, `hkfp` ; `filter: security`, `max_items: 40`, cotations B, C ou D). veille/press.py : « separatist », « amba boys/fighters », « ambazonia » dans `armed_conflict` et `ARMED_GROUP_WORDS` (« séparatistes » seul n'est pas un groupe armé) ; « abduct » dans `VIOLENCE_WORDS` ; chinois dans `VIOLENCE_WORDS`, `FRESH_WORDS`, `ACCIDENT_WORDS`, `FIREWORK_WORDS`, `_INDUSTRIAL_RE` ; bilans chinois `_ZH_TOLL_RE` / `_ZH_DEAD_RE` (casualty_toll, gravité). Registre des licences régénéré ; tools/risk_workbook_en.json (9 licences) ; doc/CONNECTEURS.md, doc/A_FAIRE_CLAUDE.md. Test test_couverture_cameroun_chine_v0170.py.

## v0.169 – Pré-alertes : carte de la zone, des indices et de leur rayon

**Utilisateur.** Les pré-alertes ont aussi leur carte : dans le bloc « Ce qui est anticipé », la zone de la pré-alerte (pays teintés), les indices localisés avec leur rayon (lieu exact ≈ 3 km, ville ≈ 15 km, région ≈ 60 km) et les points des chaînes de risque. Jusqu'ici, seules les alertes événements et les alertes près des sites en avaient une.

**Développeur.** coordination-anticipation.js : lat/lon/précision des indices événements et presse, points (pts) des chaînes ; tools/anticipation_eval.js les transmet ; veille/minimap.render_zone + zone_points ; coordination.email_content_full (images) et prealert_html(with_map) ; envoi avec la carte jointe. Test test_prealerte_carte_de_zone_v0169.

## v0.168 – Sources : couverture pilotée de l'Iran, du Mali et du Burkina Faso ; persan mieux lu

**Utilisateur.** Les trois pays suivis les moins couverts (tableau de couverture du 20/12) reçoivent 11 flux d'information directs, plus rapides que la recherche par Google News : Burkina Faso (Burkina24, Faso7, Studio Yafa de la Fondation Hirondelle, Le Pays, Minute.bf, Libreinfo.net), Mali (Bamada.net, Mali Tribune), Iran (IranWire, Iran International en persan, Amwaj.media). Les titres en persan sont mieux compris : tués, blessés, bombe, attentat-suicide, explosion et bilans écrits en chiffres persans font désormais entrer l'incident sur la carte (ex. « explosion à Bandar Abbas, 12 morts »), sans prendre « navire » pour « tué » ni « explosion démographique » pour un incident.

**Développeur.** config/sources.json : 11 sources `rss` (`burkina24`, `faso7`, `studio_yafa`, `le_pays_bf`, `minute_bf`, `libreinfo_bf`, `bamada`, `mali_tribune`, `iranwire_en`, `iranintl_fa`, `amwaj` ; `filter: security`, `max_items: 40`, cotations B ou C) ; canal Telegram candidat `iranwire` retiré (le nom appartient à un agrégateur sans lien avec IranWire). veille/press.py : persan dans `EXTRA_WORDS["attack"]` (انفجار), `VIOLENCE_WORDS`, `INTENT_WORDS`, `DEATH_RE`, `_TOLL_RE`, `_DEAD_TOLL_RE`. Registre des licences régénéré ; tools/risk_workbook_en.json (11 licences) ; doc/CONNECTEURS.md, doc/A_FAIRE_CLAUDE.md. Test test_couverture_iran_mali_burkina_v0168.py.

## v0.167 – Pré-alertes : observé, anticipé, impacts estimés ; méthode publique ; e-mails anglais sans français

**Utilisateur.** Pré-alertes plus lisibles : chaque e-mail suit désormais trois temps – 1. ce qui est observé (faisceau d'indices, poids, exemples et sources), 2. ce qui est anticipé (risque, effet attendu, intensité, période, zone), 3. les impacts potentiels estimés par plateau (hausse d'appels, pic et capacité, origine de l'estimation) – avec « Ouvrir dans Angor » et « Comprendre la méthode ». Nouvelle page publique « Méthode des pré-alertes » (FR/EN). Les e-mails en anglais n'ont plus de français : noms des scénarios, indicateurs, familles et plateaux de démonstration traduits.

**Développeur.** coordination.sections / message / prealert_html, method_url, TXT (obs_h, ant_h, imp_h…) ; docs/methode-prealertes.html + .js ; 55 entrées ajoutées à tools/i18n_en.json (scénarios types, chaînes, jeu de démonstration) ; lien depuis l'onglet Pics prévus. Test test_prealerte_trois_temps_bilingue_et_methode_v0167 (dont : tout libellé de scénario a sa traduction).

## v0.166 – Sources : presse spécialisée cyber et santé

**Utilisateur.** Trois sources spécialisées de plus : BleepingComputer et SecurityWeek (cyberattaques, fuites de données, failles exploitées : seuls les titres d'incident entrent dans le Fil) et Outbreak News Today (épidémies dans le monde, flambées par pays, classées « santé » sur la carte quand le lieu est reconnu). Canal Telegram officiel du New Straits Times (Malaisie) mis à l'essai.

**Développeur.** config/sources.json : `bleepingcomputer`, `securityweek` (rss, `filter: none`, `category: cyber`, `keywords`), `outbreak_news_today` (rss, `filter: security`, `drop` comme le CIDRAP, cotation C) ; telegram : `nstmalaysia` candidat. Registre des licences régénéré ; doc/CONNECTEURS.md. Test test_sources_specialisees_v0166.py. Crédits à ajouter par Stef dans config/legal.json (texte dans la PR).

## v0.165 – Alertes : mini-carte et fiche incident dans les e-mails ; bouton des notifications au-dessus de la légende

**Utilisateur.** E-mails d'alerte enrichis : les alertes événements des plateaux et les alertes près des sites contiennent une mini-carte (position de l'événement, rayon de l'alerte, cercle du site concerné) et un bouton « Voir le détail de l'incident » qui ouvre la nouvelle fiche incident d'angor.fr (lisible sur téléphone : gravité, catégorie, lieu, cotation, recoupement, sources, carte). « Effacer les notifications » quitte les onglets : bouton flottant en bas à gauche de la carte, au-dessus de la légende, avec le nombre de notifications. Version anglaise des KPI d'alertes corrigée.

**Développeur.** veille/minimap.py (Pillow, frontières Natural Earth de countries.js, villes GeoNames si présentes ; rayon selon la précision : 3/15/60 km) ; mail_style : MAP_CID, incident_url, minimap_html, actions_html, attach_images (multipart/related) ; coordination.send_email(images=) ; coordination_events.content_full ; alertes_sites : liens vers incident.html et carte du site ; docs/incident.html, incident.js, incident.css ; index.html : .map-stack (bouton + légende). requirements.txt : Pillow>=10.1. Tests test_alertes_minicarte.py.

## v0.164 – Correctifs : jeu de démonstration et bouton « Effacer les notifications »

**Utilisateur.** Correctifs : le jeu de démonstration « 4 plateaux » (et le bouton « Charger le catalogue type » des scénarios) n'échoue plus sur « All object keys must match » ; le bouton « Effacer les notifications » est désormais toujours visible dans la Veille (grisé s'il n'y a rien à effacer), reste visible quand la barre d'onglets défile, et remet aussi à zéro la pastille de « Mes analyses ». Le bouton est une icône (✓✓, infobulle « Effacer les notifications ») collée à droite des onglets, pour ne plus cacher « En cours » et « Fil » dans le panneau étroit. Version anglaise des KPI d'alertes : « useful, we acted », « average relevance », « 12 h ahead » ne restent plus en français.

**Développeur.** AngorAnticipation.patternRows : mêmes colonnes pour chaque ligne envoyée à ops_patterns (effect par défaut « demande ») ; coordination-demo.js et seedCatalog l'utilisent. app.js : clés « p: » pour les événements près des sites, bouton toujours rendu dans la Veille, position sticky. Test test_demo_et_bouton_notifications_v0164. kpi-lib.js et coordination.js : libellés dynamiques découpés en nœuds traduisibles (stat(n, libellé, suffixe), leadTxt) ; 5 entrées ajoutées à tools/i18n_en.json.

## v0.163 – Sources : chaînes YouTube et Telegram pour les zones peu couvertes

**Utilisateur.** Réseaux pour les zones peu couvertes : trois chaînes YouTube d'information mises à l'essai (Dawn News au Pakistan, TOLOnews en Afghanistan, Burkina Info) et canal Telegram d'Addis Standard corrigé (le bon nom est AddisstandardEng).

**Développeur.** youtube.channels : 3 chaînes "candidate" ; telegram : addisstandard → AddisstandardEng (vérifié le 20/12) ; A_FAIRE_CLAUDE : bilan de la couverture pilotée et piste UCDP. Test test_reseaux_zones_peu_couvertes_v0163.

## v0.162 – Sources : presse des pays les moins dotés

**Utilisateur.** Presse des pays les moins dotés : 58 médias ajoutés dans 24 pays qui en avaient 5 ou moins, d'abord là où le risque compte (Burundi, Congo, Gabon, Liberia, Sierra Leone, Togo, Mauritanie, Malawi, Zambie, Rwanda, Botswana, Namibie, Sao Tomé, Maurice, Bahreïn, Oman, Maldives, Bhoutan, Fidji, Salomon, Vanuatu), puis Malte, l'Islande et le Luxembourg. 1 887 médias surveillés au total.

**Développeur.** tools/outlets_src.py : AJOUTS_V162 ; press_outlets.json et registre des licences régénérés. Test test_presse_petits_pays_v0162.

## v0.161 – Sources : presse voisine et comptes Bluesky pour les zones peu couvertes

**Utilisateur.** Zones peu couvertes, suite : Google News interroge aussi la presse voisine (Afrique de l'Ouest pour le Mali, le Burkina Faso, le Niger et le Cameroun ; Nigeria pour le Cameroun anglophone ; Kenya pour l'Éthiopie ; Pakistan pour l'Afghanistan ; édition chinoise pour la Chine), et 9 comptes Bluesky d'information (Afghanistan, Pakistan, Hong Kong, Irlande, Australie, Canada) sont mis à l'essai.

**Développeur.** gnews.COUNTRIES : 8 entrées (318 requêtes en rotation) ; bluesky.accounts : 9 comptes "candidate" confirmés ou mis en sommeil par le robot. Test test_zones_peu_couvertes_editions_et_bluesky_v0161.

## v0.160 – Sources : presse locale des 13 pays les moins couverts

**Utilisateur.** Couverture pilotée : les 13 pays suivis les moins couverts (Iran, Mali, Burkina Faso, Cameroun, Chine, Afghanistan, Éthiopie, Australie, Irlande, Niger, Pakistan, Royaume-Uni, Canada) gagnent 100 médias locaux, régionaux et d'enquête, dans leurs langues (persan, pachto, ourdou, chinois, amharique, français, anglais). 1 829 médias surveillés au total.

**Développeur.** tools/outlets_src.py : AJOUTS_V160 (pays tirés de data/couverture.js du 20/12) ; médias d'État cotés D, médias de belligérant exclus (test) ; press_outlets.json, aide, help.html, registre des licences régénérés. Test test_presse_pays_moins_couverts_v0160.

## v0.159 – Sources : alertes des ambassades et médias spécialisés (crime, conflits, maritime, cyber)

**Utilisateur.** Nouvelles sources de sûreté, au-delà de la météo : les alertes de sécurité des ambassades des États-Unis dans 86 pays (manifestations annoncées, menaces, couvre-feux, épidémies), placées sur le pays concerné, et sept médias spécialisés : InSight Crime en anglais et en espagnol (crime organisé, Amériques), The Defense Post et Long War Journal (conflits, groupes armés), gCaptain et The Maritime Executive (sûreté maritime), The Record (cyberattaques). Les alertes cyber nationales (CISA, CERT-FR) restent sans pays, comme décidé.

**Développeur.** Connecteur embassy_alerts (rotation 15 ambassades par collecte, mise de côté 7 jours après 3 échecs) ; official_rss : options country (pays fixe) et category_words ; « US Embassy » coté A (quality.OFFICIAL) et exclu de la vérification du foresight (avis, pas incident) ; 7 flux rss vérifiés le 20/12 (robots.txt) ; aide, help.html, classeur et registre des licences à jour. Tests test_sources_surete_v0159.

## v0.158 – Sources : Google News étendu aux Amériques et à l'Asie

**Utilisateur.** La veille Google News couvre 22 pays de plus dans les Amériques et en Asie (Costa Rica, Porto Rico, Jamaïque, Trinité-et-Tobago, Belize, Guyana, Suriname, Bahamas, Barbade, Mongolie, Cambodge, Laos, Timor oriental, Brunei…), le Québec en français et l'Asie centrale en russe, langue de sa presse locale. Les chiffres de couverture de l'aide sont mis à jour (≈ 140 pays, ≈ 1 700 médias).

**Développeur.** veille/connectors/gnews.py : 22 entrées COUNTRIES (rotation 302 requêtes, 45 par collecte) ; sources.json, aide, help.html, registre des licences régénérés. Test test_gnews_ameriques_asie_v0158.

## v0.157 – Sources : presse locale des Amériques et d'Asie centrale et du Sud-Est

**Utilisateur.** La presse surveillée couvre désormais beaucoup mieux les Amériques et l'Asie : 1 729 médias dans 217 pays (+90). Les États-Unis, le Canada et le Mexique gagnent leurs quotidiens régionaux, l'Amérique centrale, les Caraïbes et l'Amérique du Sud leurs journaux locaux et médias d'enquête, l'Asie centrale et l'Asie du Sud-Est leurs titres nationaux et régionaux. Les nouveaux médias n'apparaissent dans la veille qu'une fois leur flux trouvé et actif.

**Développeur.** tools/outlets_src.py : blocs AJOUTS_V157 et AJOUTS_V157B (dédoublonnés par domaine), config/press_outlets.json régénéré ; découverte des flux par le connecteur outlet_feeds (robots respectés), médias muets signalés comme d'habitude. Test test_presse_ameriques_asie_v0157 (seuils par pays, aucun domaine en double).

## v0.156 – Jeu de démonstration 4 plateaux (Habitation, Automobile, Travel, Sûreté)

**Utilisateur.** Réglages, onglet Organisation & e-mails : nouvelle carte **« Jeu de démonstration : 4 plateaux »**. Vous saisissez l'adresse qui recevra les alertes (et la langue), un clic prépare tout le circuit : plateaux **HAB Habitation**, **AUTO Automobile**, **TRAV Travel**, **SUR Sûreté** (créés s'ils manquent) ; un **bundle de risques** par plateau (habitation : tempêtes, inondations, feux, températures extrêmes, séismes, glissements, coupures ; automobile : intempéries, routes coupées, travaux, blocages ; travel : tempêtes, cyclones, volcans, séismes, épidémies, terrorisme, crises politiques, aéroports ; sûreté : guerre, terrorisme, attaques, crise politique, couvre-feu, criminalité, catastrophes menant à une évacuation) ; les **scénarios d'anticipation** du catalogue type plus 4 scénarios mondiaux (coupures d'électricité, routes coupées, vols perturbés, dégradation sécuritaire avec mise à l'abri ou évacuation) ; pour chaque plateau, les **alertes événements** à partir de la gravité « élevée » (3 sur 4, l'équivalent de 4/5) et les **pré-alertes** (indices combinés) ; l'anticipation automatique activée. Habitation et Automobile suivent l'Europe de l'Ouest, Travel et Sûreté le monde entier. Rien n'est supprimé ; à lancer de préférence dans une organisation de test.

**Développeur.** Nouveau `docs/coordination-demo.js` (`window.AngorDemo.run({A, org, desks, recipient, lang})` : `ops_seed_org`, plateaux manquants, `ops_patterns` en ignorant les codes existants, `settings.risk_bundles` (identifiants `rb_demo_*`), `settings.desk_alerts` des 4 plateaux, `auto_anticipation`, familles). Aucune adresse dans le code : saisie au lancement. Carte `#demo4` dans `docs/coordination-admin.js`. Test : `test_jeu_de_demonstration_4_plateaux_v0156` (les risques des bundles existent bien dans le catalogue du robot).

## v0.155 – Retours d'alerte : nouveaux libellés, note de pertinence 1-10, commentaires

**Utilisateur.** **E-mails d'alerte** (pré-alertes et alertes événements) : nouveaux boutons de retour, empilés : « Useful – Actions have been taken accordingly » / « Utile – actions engagées en conséquence », « Already known – Actions were already taken » / « Déjà connu – actions déjà engagées », « Not relevant – Take into consideration for the next forecast alert » / « Non pertinent – à prendre en compte pour les prochaines pré-alertes ». Nouvelle **échelle de pertinence** : « Grade from 1 (inexistent) to 10 (absolute) the relevance of the alert and its usefulness to your activity », dix chiffres cliquables dans l'e-mail ; et un lien **« Comments »** qui ouvre directement la zone de commentaire. **Page de retour** : la note de 1 à 10 (déjà cochée si elle vient de l'e-mail), l'encart « Commentaires » ; une note seule suffit pour enregistrer. **Rapports & Analytics** : pertinence moyenne et note de chaque retour dans le journal. Les alertes événements prennent aussi l'habillage de la charte (oublié en v0.153).

**Développeur.** `veille/mail_style.py` : `feedback()` (texte et HTML du bloc de retour) utilisé par `coordination.email_content` et `coordination_events.content` (qui passe par `M.shell`). `supabase/coordination.sql` : colonne `relevance` (1-10), `ops_feedback_view` la renvoie, nouvelle fonction `ops_feedback_answer2(token, verdict, impact, comment, relevance)` ; `docs/retour.js` l'appelle et retombe sur l'ancienne si la base n'est pas migrée. `docs/coordination.js` (lecture de `relevance` avec repli) et `docs/kpi-lib.js`. **Action Stef : relancer `supabase/coordination.sql` dans Supabase** (idempotent). Test : `test_retours_notes_et_commentaires_v0155`.

## v0.154 – Contraste des risques en clair, bouton « Effacer les notifications »

**Utilisateur.** **Carte en clair** : les niveaux de risque pays (et l'indice Pulse, les avis officiels) ressortent nettement sur le fond papier : teintes plus soutenues (vert, olive, ocre, orange brûlé, rouge sang), voile renforcé d'environ 45 % et frontières à l'encre au lieu du blanc. **Veille** : un bouton rapide **« Effacer les notifications »** (« Clear notifications » en anglais) au bout des sous-onglets remet à zéro la pastille du nombre d'alertes ; ensuite, seules les nouveautés (nouvel incident près d'un site, nouvelle crise en cours, nouveau changement de niveau…) la font remonter. Le choix est gardé dans le navigateur.

**Développeur.** `docs/app.css` : `--risk0` à `--risk5` (clair). `docs/app.js` : `countryStyle` (opacité ×1,45 plafonnée, frontières `rgba(59,58,54,.55)`), `veilleKeys`, `clearNotifs`, `tabBadge` (brief et en cours : clés non vues, `vs-notif-seen` dans le navigateur, 3 000 au plus), bouton `#notif-clear` ; icône `check-check` ajoutée à `vendor/icons.js` (Lucide, ISC). Test : `test_contraste_risque_et_effacer_notifications_v0154`.

## v0.153 – E-mails, rapport pays et brief aux couleurs de la charte

**Utilisateur.** Les documents et les e-mails passent aux couleurs de la charte. **E-mails** (pré-alertes et essais de la Coordination, synthèse quotidienne ou hebdomadaire, alertes sur vos sites, évolutions de seuils) : bandeau encre avec l'icône Angor et le nom en serif, filet vermillon, intitulé de l'envoi (PRÉ-ALERTE, ESSAI, SYNTHÈSE, ALERTE…), corps papier, gravités et boutons de retour aux teintes de la charte. **Rapport pays** : couverture encre avec le nouveau logo, filet et sur-titre vermillon, courbes de niveau en filigrane, échelle de risque et niveaux du MEAE recolorés. **Brief de mission** : logo dans l'en-tête et couleurs de la charte.

**Développeur.** Nouveau `veille/mail_style.py` (`shell()`, styles en ligne, couleurs, `VERDICT`) utilisé par `brief_mail.py`, `alertes_sites.py`, `seuils.py` et `coordination.email_content` (import local). `docs/report.js`, `docs/brief.js`, `docs/dossier.css`, `docs/report.css` : palettes et logo. Test : `test_emails_et_documents_aux_couleurs_v0153`.

## v0.152 – Logo animé, écran d'ouverture et ornements de la charte

**Utilisateur.** Le site prend vie aux couleurs de la charte. **Logo animé** : à l'ouverture de chaque page, le A se dessine trait par trait, puis la barre vermillon, puis le point géodésique (qui rebondit au survol). **Écran d'ouverture de la carte** : le logo se dessine avec « Angor Intelligence » pendant le chargement, puis s'efface (1,6 s au plus). **Ornements** : un trait vermillon s'allonge devant chaque titre de carte ; des courbes de niveau en filigrane dans le coin des pages ; le petit A au-dessus des liens légaux ; une icône en courbes de niveau dans les listes vides et la boîte « aucune donnée » de la carte ; un point vermillon dans les messages de la carte. **Bascule clair / sombre en fondu** sur la carte. Tout est coupé pour qui a désactivé les animations, et rien ne s'imprime.

**Développeur.** `docs/brand.css` : animations `lm-draw` / `lm-pop` (tracés du logo en `pathLength=100`), écran `.boot` (`docs/index.html`, retiré par `app.js` après 1,2 s, repli CSS à 1,6 s), trait `.card h2::before`, filigrane `--contour-img` (SVG en ligne clair et sombre), pied de page, `html.theme-anim` (posée par `applyTheme(true)`). `docs/account.css` et `docs/app.css` : icônes d'état vide. Test : `test_animations_et_ornements_v0152`.

## v0.151 – Carte, gravités et graphiques aux couleurs de la charte

**Utilisateur.** La carte et les graphiques passent aux couleurs Cartographe. **Fond de carte** : en clair, teintes papier (terres crème, eaux sarcelle pâle, frontières et noms à l'encre) sur les fonds « Détaillé » et « Épuré » ; en sombre, le fond « Angor Night » passe du bleu marine à l'encre (gris chauds, noms couleur papier). **Gravités** : lavis sarcelle, ocre, rouille, rouge sang, éclaircis en mode sombre pour rester lisibles. Indice Pulse, niveaux du MEAE, familles d'événements, types de rapports, séries des graphiques (KPI, Coordination, Fiabilité, Risques à venir), états des dossiers (A à E) et étiquettes de statut : mêmes teintes partout.

**Développeur.** `docs/app.js` : `PAPER` + `paperStyle(gl)` (fond vectoriel clair, sauf « Contrasté »), `NIGHT` / `NIGHT_PLACES` recolorés, palettes `GROUP_COLORS`, `pulseColor`, `MIN_COLORS`, `REP_TYPE_COLORS`, `OVL`. `docs/app.css` : gravités du mode sombre (`--sev1` à `--sev4`) et couleurs en dur remplacées ; idem `account.css`, styles des pages (`coordination.html`, `risques.html`, `rapport-sites.html`, `fiabilite.html`…), `kpi-lib.js`, `fiabilite.js`, `risques.js`, `carte-risques.js`, séries de `coordination.js`.

## v0.150 – Charte Cartographe : couleurs, logo, typographies

**Utilisateur.** Tout le site passe à la charte **Cartographe** retenue : clair = papier (#F3EFE6) et encre (#14171C), sombre = fond encre et texte papier, comme la maquette ; vermillon (#C8452C, #E0613F en sombre) pour le logo, sarcelle (#2F5D62, #8FBFC0 en sombre) pour les liens et actions, ocre pour les avertissements. **Nouveau logo** (le A en courbes de niveau, barre et point géodésique vermillon) dans l'en-tête de chaque page, devant le titre ; nouvelles icônes d'application et favicon. **Typographies** : Newsreader pour les titres et le nom de chaque page, Inter pour le texte, JetBrains Mono pour les données ; toujours hébergées sur angor.fr (aucun appel à Google Fonts). Couleurs de la barre du navigateur et de l'application installée mises à jour.

**Développeur.** Nouveau `docs/brand.css` (jetons de marque, logo `.logo-mark` en SVG en ligne qui suit la couleur du texte, titres h1/h2 en serif), chargé en dernier sur les 26 pages. Jetons de couleur et de police remplacés dans `app.css`, `account.css`, `legal.css`, `report.css`, `dossier.css` et les styles des pages d'aide et de méthode (correspondance ancienne → nouvelle couleur, blocs clair et sombre séparés). `docs/vendor/fonts` : Newsreader, Inter, JetBrains Mono (@fontsource, OFL) à la place d'Instrument Sans/Serif et IBM Plex Mono (supprimées). `docs/icons` : `logo.svg` et PNG régénérés. Service worker `angor-v16`. Export PNG de la carte des risques : polices de la charte. Tests : `tests/test_charte.py`.

## v0.149 – Une infobulle par intitulé : onglet Scénarios allégé

**Utilisateur.** Réglages, onglet Scénarios & plan de réponse : chaque intitulé n'a plus qu'**une seule infobulle par onglet**, sur sa première apparition (le premier scénario). Les 17 scénarios répétaient les mêmes 15 bulles : l'onglet passe de 268 à 27 icônes « i ». Même règle partout (onglet ou fenêtre ouverte) ; chaque risque de la matrice Angor garde sa propre bulle. Vérifié : aucune bulle conservée n'est cachée dans une section repliée.

**Développeur.** `docs/coordination-tips.js` (`decorate`) : portée = fenêtre ouverte, sinon `#body`, sinon la page ; pas de seconde bulle pour la même clé dans la portée. Test : `test_une_bulle_par_intitule_v0149`.

## v0.148 – Tableaux en cartes sur téléphone

**Utilisateur.** Sur téléphone (moins de 700 px), tous les tableaux du Centre de coordination et des Réglages deviennent des **cartes** : une carte par ligne, titrée par sa première colonne (le plateau, la personne, le dossier…), chaque valeur précédée de l'intitulé de sa colonne, boutons sur toute la largeur. Plus de défilement de côté pour les plateaux, les membres, les dossiers, les leviers ou la RACI. Sur les téléphones étroits, le titre de l'en-tête s'efface pour laisser la place aux boutons.

**Développeur.** `docs/coord-ui.js` : `cardify()` pose `data-label` (intitulé traduit, sans l'icône d'infobulle) sur chaque cellule des `table.t` et ajoute la classe `cardy` ; un `MutationObserver` traite les tableaux ajoutés plus tard ; classe `no-cards` pour exclure un tableau. CSS dans `docs/account.css`. Test : `test_tableaux_en_cartes_sur_telephone_v0148`.

## v0.147 – Onglet « Ajouter un signal »

**Utilisateur.** Centre de coordination : « Signaler un fait » et « Événements Angor à importer » deviennent un seul onglet **Ajouter un signal**, avec deux modes en tête : **Depuis la carte Angor** (avec le nombre d'événements à importer) et **Saisir un fait**. S'il y a des événements à importer, l'onglet s'ouvre sur la carte ; sinon sur la saisie. Les anciens liens (#angor, #manual) et les pastilles du logigramme ouvrent le bon mode. La barre d'onglets passe de 7 à 6 onglets.

**Développeur.** `docs/coordination.js` : `TABS.add`, `ADD_MODES`, `renderAdd()`, `renderAngor(box)` et `renderManual(box)` écrivent dans le conteneur reçu ; `goTab` et la lecture du lien convertissent #angor/#manual ; `curTab()` pour le logigramme. Test : `test_ajouter_un_signal_v0147` (et ordre des onglets mis à jour).

## v0.146 – Onglet Organisation en quatre sections, interrupteur d'anticipation

**Utilisateur.** Réglages, onglet Organisation & e-mails : le long formulaire est rangé en **quatre sections** titrées avec une icône : Identité · Veille Angor · Anticipation automatique et e-mails · Dossiers et fil de discussion. L'anticipation automatique devient un **interrupteur** ; liste générale et langue des e-mails sont côte à côte ; les explications détaillées sur les e-mails passent sous « En savoir plus sur les e-mails ». Rien ne change dans ce qui est enregistré.

**Développeur.** `docs/coordination-admin.js` (`renderOrg`) : mêmes identifiants de champs, `<fieldset class="sec">` ; styles `form.secs`, `fieldset.sec`, `label.sw` (interrupteur CSS sur une vraie case à cocher, `role=switch`), `details.more` dans `docs/account.css`. Test : `test_organisation_en_sections_v0146`.

## v0.145 – Finitions : en-tête de l'organisation, barre d'enregistrement, états vides

**Utilisateur.** Finitions graphiques des deux pages d'administration : **en-tête de l'organisation** avec ses initiales et ses chiffres clés en pastilles (dossiers ouverts, signaux nouveaux en rouge, plateaux actifs ; membres et anticipation dans les Réglages). Onglet Organisation & e-mails : dès qu'un champ change, une **barre « Modifications non enregistrées »** glisse en bas de l'écran (Annuler · Enregistrer) et le navigateur prévient avant de quitter la page. Équipe & droits : une ligne modifiée est teintée et son bouton Enregistrer pulse. **États vides** encadrés avec une icône ; en-tête compact sur téléphone (titre abrégé, boutons sur une ligne). Pluriels justes en anglais (« 0 open cases », « 1 country »).

**Développeur.** `docs/coord-ui.js` : `AngorFlow.hero(nom, chiffres, sous-titre)`, `AngorFlow.savebar(form, annuler)`. `PL(n)` (pluriel selon la langue) dans `coordination.js` et `coordination-admin.js`. Styles `.hero`, `.kp`, `.savebar`, `tr.dirty`, `.empty` dans `docs/account.css`. Test : `test_finitions_v0145`.

## v0.144 – Animations légères : onglets, fenêtres, menus et cases

**Utilisateur.** Animations légères, pensées pour ne rien ralentir : au **changement d'onglet**, le trait sous l'onglet actif glisse vers le nouvel onglet et les cartes montent en fondu l'une après l'autre (Coordination et Réglages) ; les panneaux de la carte apparaissent en fondu ; les **fenêtres** s'ouvrent avec un léger zoom, les **menus déroulants** descendent, leur flèche pivote ; les **cases cochées** et boutons radio font un petit rebond, les options cochées sont surlignées ; boutons enfoncés, champs avec halo au focus, messages et infobulles en fondu, pastilles de compteur qui pulsent deux fois. Tout est coupé pour qui a désactivé les animations dans son système.

**Développeur.** `docs/coord-ui.js` : `AngorFlow.mark(root)` avant de redessiner, `AngorFlow.settle(root, prev)` après (trait `.tab-ink`, classe `enter` sur `#body` et `.tab-help`). Animations CSS seulement (transform et opacity) dans `docs/account.css` et `docs/app.css`, bloc `prefers-reduced-motion` dans chacune. Test : `test_animations_legeres_v0144`.

## v0.143 – Réglages en étapes de mise en place, onglets de la Coordination regroupés

**Utilisateur.** Réglages : les cinq onglets deviennent les **étapes de la mise en place** (numérotées, coche verte quand l'étape est faite, état en une ligne : « 3 plateaux · 1 avec e-mails », « 16 scénarios · 1 levier »…) avec une barre de progression ; sur téléphone, les étapes défilent de côté. Centre de coordination : les onglets suivent l'ordre du circuit, en trois groupes séparés (au quotidien : signaux et dossiers · alimenter : événements Angor, pics prévus, faits signalés · apprendre : bilan et rapports). Le rôle affiché est traduit en anglais ; la liste des pays suivis est abrégée au-delà de 10. Anglais : les renvois aux anciens noms d'onglets (« back office », « Organisation tab », « Levers, RACI and scenarios tab »…) sont corrigés.

**Développeur.** `docs/coord-ui.js` : `AngorFlow.stepper(steps, current, heading)` (onglets `role=tab` avec `data-tab`, compatibles avec l'ancien gestionnaire de clics). `docs/coordination-admin.js` : `setupSteps()` (critères : anticipation active avec liste générale, plus d'un membre, chaque plateau actif avec e-mails, au moins un bundle ou un plateau en risques choisis, scénarios et leviers). `docs/coordination.js` : ordre de `TABS`, `TAB_GROUP_START`. Test : `test_reglages_en_etapes_et_onglets_groupes_v0143`.

## v0.142 – Logigramme du circuit en bannière de la Coordination

**Utilisateur.** Centre de coordination : un **logigramme en bannière** montre le circuit en 5 étapes, chacune cliquable vers son onglet : **Alimenter** (événements Angor, pics d'appels prévus, faits signalés), **Trier** (signaux à qualifier, avec leur nombre), **Piloter** (dossiers, échelle d'états B à E), **Tirer le bilan**, **Rendre compte**, et la **boucle d'apprentissage** qui recale les scénarios. L'étape de l'onglet ouvert est mise en avant. Le schéma se replie en une barre d'étapes (replié d'office sur téléphone) ; le choix est gardé dans le navigateur.

**Développeur.** Nouveau `docs/coord-ui.js` (`window.AngorFlow` : `banner(steps, opts)`, `bind(root, opts, onGo)`, icônes au trait), réutilisable par les Réglages ; styles `.flow` dans `docs/account.css` (animations coupées avec prefers-reduced-motion). `docs/coordination.js` : `flowBanner()`. `tools/i18n_build.py` lit aussi `coord-ui.js`. Test : `test_logigramme_coordination_v0142`.

## v0.141 – Pays et plateaux suivis en menus déroulants

**Utilisateur.** Réglages, onglet Organisation & e-mails : « Pays suivis dans la veille Angor » devient un **menu déroulant à choix multiples**, d'abord les **régions** Angor puis **tous les pays** (recherche commune, « Tout décocher », nombre de pays couverts). Cocher une région couvre tous ses pays ; un pays déjà compris dans une région cochée est marqué « inclus ». Le même menu remplace les deux menus Régions et Pays de la fenêtre d'un plateau. Onglet Équipe & droits : les **plateaux suivis** de chaque membre se choisissent dans un menu déroulant (recherche dès 8 plateaux), prévu pour des dizaines de plateaux. Les menus posés sur la page se ferment d'un clic ailleurs ou avec Échap.

**Développeur.** `docs/coordination-admin.js` : `multiZones`, `bindZones`, `zonesChecked`, `zoneCountries`, `watchPick`. Réglages de l'organisation : `watch_regions` et `watch_countries_pick` (choix affichés) ; `watch_countries` reste la liste développée lue par le robot et la page Coordination. `veille/coordination.py` : `org_watch(st)` redéveloppe les régions (utilisé par `effective_watch`, le bilan et les alertes événements). Test : `test_zones_et_plateaux_suivis_en_menus_v0141`.

## v0.140 – 15 médias pour 11 territoires sans presse et 4 petits pays ; maladies reconnues en 8 langues de plus

**Utilisateur.** Onze territoires habités n'avaient **aucun** média suivi ; ils en ont désormais au moins un :
îles Mariannes du Nord (Marianas Variety), Samoa américaines (Samoa News), îles Vierges des États-Unis (St. Thomas
Source et communiqués de la police VIPD), Curaçao (Curaçao Chronicle), Aruba (Aruba Today), Sint Maarten (The Daily
Herald), Saint-Martin (Faxinfo, The Daily Herald, Outremers360), Wallis-et-Futuna (Wallis et Futuna la 1ère,
Outremers360), Saint-Pierre-et-Miquelon (SPM la 1ère, Outremers360), îles Cook (communiqués du Premier ministre, RNZ
Pacific), Niue (RNZ Pacific). Quatre pays qui n'avaient que 3 médias en gagnent un : Grenade et Saint-Vincent
(services d'information du gouvernement), Micronésie et îles Marshall (Pacific Islands Report).
Épidémies mieux regroupées : deux fiches d'une même épidémie lues dans des presses de langues différentes (arabe,
russe, chinois simplifié, japonais, hindi, allemand, indonésien, turc) sont maintenant reconnues comme la même maladie,
et deux maladies différentes restent séparées. Corrigé : un titre indonésien « la dengue augmente » (« Demam berdarah
meningkat ») était aussi lu comme une méningite.

**Développeur.** `tools/outlets_src.py` : `AJOUTS_V140` (21 entrées) → `config/press_outlets.json` (217 pays, 1 585
médias). `veille/dedupe.py` : `DISEASES` en 8 langues de plus, motif méningite resserré. doc/CONNECTEURS.md mis à jour.
Tests : `tests/test_sources.py::test_catalogue_medias_pays_connus_et_territoires_v0140` (chaque code du catalogue est
un pays connu), `tests/test_tw_cdc.py::test_maladies_autres_langues_v0140` (dont 6 faux sens à ne pas reconnaître).

## v0.139 – Tendances régionales : Océanie et Pacifique

**Utilisateur.** Page « Risques » : la région **Océanie et Pacifique** reçoit sa perspective et **4 tendances** sourcées au 18 décembre 2026 : menace terroriste en Australie un an après Bondi, Nouvelle-Calédonie suspendue à 2027, Bougainville et violences en Papouasie-Nouvelle-Guinée, El Niño très fort et saison cyclonique. Pression régionale : 33/100.

**Développeur.** `config/foresight/regions/oce.json` ; 8 sources ajoutées à `config/foresight/sources.json`.

## v0.138 – Tendances régionales : Europe du Nord et Baltes

**Utilisateur.** Page « Risques » : la région **Europe du Nord et Baltes** reçoit sa perspective et **3 tendances** sourcées au 18 décembre 2026 : câbles sous-marins et flotte fantôme en Baltique, aéroports perturbés par les ballons de Biélorussie et les drones, majorités fragiles au Danemark et en Suède. Pression régionale : 36/100.

**Développeur.** `config/foresight/regions/neu.json` ; 8 sources ajoutées à `config/foresight/sources.json`.

## v0.137 – Tendances régionales : Europe centrale et orientale

**Utilisateur.** Page « Risques » : la région **Europe centrale et orientale** reçoit sa perspective et **4 tendances** sourcées au 18 décembre 2026 : guerre hybride russe contre la Pologne, après-Orbán en Hongrie, gouvernements Babiš et Fico contestés, instabilité en Roumanie et en Bulgarie. Pression régionale : 32/100.

**Développeur.** `config/foresight/regions/ceu.json` ; 9 sources ajoutées à `config/foresight/sources.json`.

## v0.136 – Chaînes : une prévision sans preuve possible n'est plus une fausse alerte

**Utilisateur.** Fiabilité des chaînes de risque mieux mesurée. Le journal de production montrait des chaînes à 0 ou 2 % de pré-alertes confirmées (verglas automobile 0/281, verglas et neige dans le monde 3/139, aéroports 6/338). Une partie de ces « fausses alertes » n'en est sans doute pas : la vérification comptait un pays très suivi comme « couvert » même si nos sources n'y avaient jamais publié un seul fait de la famille (la presse suivie parle rarement des accidents dus au verglas). Désormais, une prévision sans preuve est « non vérifiable » (et non plus « non confirmée ») quand aucun fait de cette famille n'a jamais été vu dans ce pays : elle ne compte plus comme fausse alerte et ne fait plus monter automatiquement le seuil de la chaîne. Les prévisions « non confirmées » des 25 derniers jours sont revérifiées une fois avec cette règle. Le journal précise « dont N faute de faits de cette famille dans nos sources », pour distinguer une chaîne qui se trompe d'une chaîne que nos sources ne savent pas vérifier.

**Développeur.** `veille/foresight_verif.py` : dans `verify`, couverture d'un pays = fait de la famille vu dans ce pays en 30 j, ou pays très suivi ET famille déjà vue dans ce pays (période gardée) ; sinon `non_verifiable` avec `motif: famille_absente`. `reliability` compte `sans_preuve` ; `reliability_lines` l'écrit. `LEDGER_VERSION` 136 : `migrate` revérifie seulement les `non_confirmee` automatiques de 25 j (les manques sont gardés). Tests : `tests/test_foresight_verif.py`.

## v0.135 – Alertes événements par plateau

**Utilisateur.** Deuxième type d'alerte pour les plateaux : les alertes événements. Dans la fenêtre d'un plateau en mode « Choisis », la case « Alertes événements » envoie un e-mail à chaque nouvel événement de la carte Angor d'un des risques suivis (ex. attaque / attentat, feu de forêt), situé dans les zones du plateau (sans zone : les pays suivis de l'organisation), au-dessus d'une gravité minimale réglable (modérée, élevée par défaut, critique). L'e-mail donne le titre, le risque, la gravité, le lieu, l'heure, le lien vers la carte et la source, et les mêmes boutons de retour que les pré-alertes ; il existe en français et en anglais. Chaque événement alerté devient un signal à trier (source « Alerte Angor »), une seule fois par organisation. Ne sont pas alertés : les faits anciens découverts tardivement (plus de 24 h), les événements démentis ou peu fiables. Au plus 15 alertes événements par organisation et par passage du robot, au-delà le journal le signale. Rapports & Analytics : nouveau menu « Type d'alerte » (pré-alertes de pics d'appels ou alertes événements Angor), avec retours, délais et journal par plateau. La liste des plateaux affiche « alertes événements ≥ 3 ».

**Développeur.** Nouveau `veille/coordination_events.py` (`fresh`, `desks_for`, `content`, `run_org`), appelé par `coordination.run` pour toutes les organisations (avec ou sans anticipation automatique) ; compteurs `event_alerts` et `event_emails`. Réglage : `desk_alerts[id].events = {on, min_sev}`. Rapports : `KP.kind`, signaux `source=eq.Alerte Angor` regroupés par risque (`evidence.pattern = risk:<catégorie>`), `ctx.kind` dans `docs/kpi-lib.js`. Tests : `tests/test_alertes_evenements.py`.

## v0.134 – Risques de la matrice Angor, familles et bundles pour les plateaux

**Utilisateur.** Les plateaux suivent désormais les risques de la matrice Angor, et plus des scénarios. Nouvel onglet des Réglages « Risques & bundles » : (1) Bundles de risques : créer, modifier, supprimer un bundle (nom, description, familles de risques, risques choisis un par un, plateaux qui l'utilisent) ; « Créer les bundles types » propose Météo et climat, Sûreté des personnes, Voyageurs à l'étranger, Continuité d'activité ; (2) Familles de risques : les 6 familles Angor (Sécurité & conflits, Politique & troubles, Catastrophes naturelles, Santé, Infrastructures & cyber, Diplomatie & politique) sont fournies, et l'organisation crée les siennes (ex. « Risques industriels ») ; (3) les 19 risques de la matrice Angor, chacun avec ce qu'il couvre. Chaque risque a son infobulle partout où on le choisit ; la recherche trouve aussi les mots de la description (« incendie » → attaque / attentat, feu de forêt, infrastructure). Fenêtre d'un plateau : mode « Automatique » (pré-alertes qui annoncent un impact sur lui) ou « Choisis » (bundles, familles et/ou risques un par un, avec le résumé des risques suivis, plus la case « recevoir aussi les pré-alertes qui annoncent un impact sur ce plateau »). Le robot envoie à un plateau les pré-alertes dont les risques en jeu (ex. grève → troubles civils, chaîne feu de végétation → feu de forêt, et les catégories des événements qui l'ont déclenchée) croisent ses risques suivis.

**Développeur.** Nouveau `docs/coordination-risks.js` (`AngorRisks` : RISKS avec descriptions FR/EN, FAMILIES Angor, `families`, `expand`). Réglages : `settings.risk_families`, `settings.risk_bundles = [{id, name, note, families, risks}]`, `desk_alerts[id] = {mode, bundles, families, risks, impact, …}` (les choix par scénario `patterns`/`sets` restent lus tant que le plateau n'est pas réenregistré). `docs/coordination-anticipation.js` : `patternRisks` ; `tools/anticipation_eval.js` : `risks` par résultat. `veille/coordination.py` : `risk_families`, `expand_risks`, `desk_profile` et `desk_wants` par risques. Infobulles : `[data-tip-key="risk:<id>"]`. Tests : `tests/test_catalogue_risques.py`, `tests/test_coordination_plateaux.py`.

## v0.133 – Intitulés explicites dans la Coordination et ses réglages

**Utilisateur.** Intitulés revus pour qu'on ne se perde plus. Centre de coordination (ex-« Angor Coordination ») : Signaux à trier · Dossiers en cours · Pics d'appels prévus · Signaler un fait · Événements Angor à importer · Bilan des prévisions · Rapports & Analytics (anciens noms : Signaux, Dossiers ouverts, Anticipation, Saisie manuelle, Veille Angor, Bilan). Le back-office devient « Réglages de la Coordination » : Organisation & e-mails · Équipe & droits · Plateaux & destinataires · Scénarios & plan de réponse. Sous chaque onglet, une phrase dit ce qu'on y fait. Le jargon « faisceau » disparaît de l'interface : on parle de « scénarios » (d'anticipation des pics d'appels) ; « Catalogue des leviers » devient « Leviers d'action », « Matrice de responsabilités » devient « Qui fait quoi (matrice RACI) ». Le menu de la carte suit (Centre de coordination, Réglages de la Coordination). Les adresses des onglets (#signals, #kpi…) ne changent pas.

**Développeur.** `TABS` et nouveau `TAB_HELP` dans docs/coordination.js et docs/coordination-admin.js ; « faisceau(x) » → « scénario(s) » dans les textes de docs/coordination*.js et docs/kpi-lib.js ; colonne CSV `scenario` (sans accent) ; en-têtes des pages, menu de la carte (`am_center`, `am_bo`, `am_bo_sub`) ; dictionnaire anglais complété. Test : `tests/test_coordination.py::test_intitules_explicites_v0133`.

## v0.132 – Infobulles sur chaque champ du back-office et de la Coordination

**Utilisateur.** Une infobulle « i » à côté de chaque champ à remplir du back-office et de la Coordination (étiquettes, menus à choix multiples, titres de section, colonnes des tableaux à remplir) : à quoi sert le champ, quoi y mettre, avec un exemple. Survol à la souris, focus au clavier ou appui sur téléphone ; Échap ferme. Les bulles sont traduites en anglais. Exemples : capacité normale (« le nombre d'appels que le plateau traite en une demi-heure quand tout va bien… »), seuils KPI, risques suivis, zones, rôles, RACI, poids d'un indice, seuil de pré-alerte, colonnes de l'import CSV.

**Développeur.** Nouveau `docs/coordination-tips.js` (`AngorTips.TIPS` : libellé français exact → texte ; repérage par MutationObserver de `label.f`, `.ms-l`, `h2`, `h3`, `label.desks`, `summary > strong` et des `th` de tableaux qui contiennent des champs ; clé retrouvée par la traduction en anglais ; une bulle `.tip-b` en position fixe, dans la fenêtre ouverte s'il y en a une). Chargé par coordination.html et coordination-admin.html ; ajouté à `EXTRA_JS` de tools/i18n_build.py ; styles dans docs/account.css. Test : `tests/test_infobulles.py` (chaque étiquette de champ a sa bulle, chaque bulle sa traduction).

## v0.131 – Ensembles de risques réutilisables par plateau

**Utilisateur.** Ensembles de risques réutilisables (« risk bundles » en anglais). Back-office, onglet Plateaux, nouvelle carte « Ensembles de risques réutilisables » : « + Créer un ensemble » ouvre une fenêtre (nom, description, risques de l'ensemble en choix multiples, plateaux qui l'utilisent) ; « Créer les ensembles types » propose Météo et climat, Mobilité et voyage, Mouvements sociaux, Continuité de nos moyens. Un ensemble s'attribue à autant de plateaux qu'on veut, quelle que soit leur zone ; le modifier met à jour tous ses plateaux ; le supprimer le retire des plateaux. Dans la fenêtre d'un plateau, « Risques suivis par ce plateau » propose deux modes clairs : « Automatique » (les risques dont la pré-alerte annonce un impact sur le plateau, comme avant) ou « Choisis » (des ensembles et/ou des risques un par un). Si le catalogue des risques de l'organisation est vide, un bouton « Charger le catalogue type » le remplit sans quitter la fenêtre. En anglais, les « faisceaux » s'appellent désormais « scenarios » : le mot « bundle » est réservé aux ensembles de risques.

**Développeur.** `settings.risk_sets = [{id, name, note, patterns}]`, `settings.desk_alerts[id].sets = [ids]` (aucune modification de la base). `veille/coordination.py` : `desk_profile` fait l'union des risques choisis et de ceux des ensembles. `docs/coordination-admin.js` : `riskMenus`, `setDialog`, `seedCatalog` (partagé avec l'onglet des faisceaux), `STARTER_SETS`, choix du mode (`dk-mode`). Dictionnaire anglais : « bundle(s) » → « scenario(s) » pour les faisceaux. Tests : `tests/test_coordination_plateaux.py`.

## v0.130 – Date du fait pour GDELT ; 10 médias pour 11 petits pays

**Utilisateur.** Les incidents détectés par GDELT portent désormais la date du **fait** et non celle où GDELT a lu
l'article, comme les fiches de presse depuis la v0.123. Exemple : une frappe du 21 lue le 23 affiche « 21 oct. · signalé
il y a … » au lieu de « il y a 1 h ». Le panneau de détail indique « Datation : jour du fait codé par GDELT ». Un fait du
jour même ne change pas. Effet de bord voulu : un fait de l'avant-veille découvert aujourd'hui ne déclenche plus d'alerte
de site ni d'entrée « nouveau » dans la synthèse. Les fiches déjà publiées gardent leur date.

**Sources.** 10 médias au catalogue (14 entrées), 11 pays qui n'en avaient que 3 : Bahamas (ZNS, Magnetic Media),
Barbade (CBC), Bhoutan (Business Bhutan), Dominique (DBC Radio, service d'information du gouvernement), Saint-Christophe-
et-Niévès (ZIZ, SKNIS), Seychelles (SBC) ; Asia Pacific Report (média régional du Pacifique) pour Kiribati, Nauru,
Palaos, Tuvalu et Vanuatu.

**Développeur.** `veille/connectors/gdelt_events.py` : `_redate` (SQLDATE → `date`, `start`, `reported`, `dating`
`{basis: "gdelt"}`), `datation.incident_dt` réutilisé ; libellé `dating_b.gdelt` (fr, en) dans `docs/app.js` ;
`tools/outlets_src.py` : `AJOUTS_V130`. doc/CONNECTEURS.md mis à jour. Tests : `tests/test_connectors.py`.

## v0.129 – Langue des e-mails de pré-alerte par liste

**Utilisateur.** Langue des e-mails de pré-alerte, liste par liste : français ou anglais pour la liste générale (onglet Organisation), et pour chaque plateau dans sa fenêtre (« Comme la liste générale » par défaut). En anglais, l'objet, le texte, les boutons de retour et la mention d'aide à la décision sont traduits, ainsi que les noms des faisceaux et des indicateurs (même dictionnaire que le site) ; les titres d'articles et les noms des plateaux restent tels quels. Le lien de retour ouvre la page de retour dans la même langue. L'e-mail d'essai suit la langue de chaque liste. La liste des plateaux signale « EN » à côté des adresses.

**Développeur.** `veille/coordination.py` : textes `TXT` (fr, en), `to_en` (lit tools/i18n_en.json), `list_lang` (desk_alerts[id].lang → settings.alert_lang → fr) ; `message`, `test_message`, `email_content` prennent `lang` (le français est inchangé) ; `&lang=en` sur les liens de retour. Back-office : `#o-lang` (settings.alert_lang), `#dk-lang` (desk_alerts[id].lang). Tests : `tests/test_coordination_plateaux.py`.

## v0.128 – Rapports & Analytics par plateau

**Utilisateur.** Coordination : l'onglet « KPI alertes » devient « Rapports & Analytics ». Un menu « Plateau » en tête (Tous les plateaux, Liste générale, chaque plateau) change toute la page : compteurs, entonnoir, graphiques semaine par semaine, tableaux et journal. Vue d'un plateau : les pré-alertes reçues par sa liste ou qui annonçaient un impact sur lui, et seulement ses retours. Nouveaux compteurs : e-mails envoyés, e-mails sans réponse, part de « déjà su », délai médian de réponse. Nouveau graphique « Retours par liste de diffusion » (utile, on a agi · déjà su · pas pertinent · sans réponse, mêmes couleurs que les boutons de l'e-mail). Nouveau « Journal des pré-alertes » : date, type de risque, pays des indices, listes servies, retour de chaque liste, impact déclaré, délai de réponse, commentaire du plateau et bilan (100 dernières, export CSV pour tout). Le choix du plateau est gardé d'une visite à l'autre ; l'export CSV suit le périmètre choisi. L'import des KPI reste en bas de l'onglet pour les administrateurs. Le lien de partage hors Angor (kpi.html) a le même menu, sans commentaires ni délais. Adresse directe : coordination.html#analytics (l'ancienne #kpi marche toujours).

**Développeur.** `docs/kpi-lib.js` : `scope(ctx)` (exporté), `ctx.desk` / `ctx.onDesk`, graphique empilé horizontal `#kp-ch-l`, journal `.kp-j` (les textes à traduire sont dans des `<span>` séparés pour le traducteur des pages) ; `docs/coordination.js` : lecture du commentaire des retours, `KP.desk` mémorisé (`angor-kpi-desk`), alias `#analytics` ; `docs/kpi.js` : `shared: true`. Styles dans `docs/account.css`. Tests : `tests/test_kpi_alertes.py` (périmètres vérifiés en node).

## v0.127 – Le robot envoie selon le profil de chaque plateau

**Utilisateur.** Le robot d'anticipation suit désormais le profil de chaque plateau réglé dans sa fenêtre (v0.126). Une pré-alerte part vers la liste d'un plateau seulement si (1) son type de risque est coché pour ce plateau, ou, si aucun n'est coché, le faisceau annonce un impact sur lui (comme avant) ; et (2) un de ses indices est situé dans les zones du plateau (pays de ses régions et pays choisis), un indice sans lieu comme une hausse d'appels comptant toujours. La liste générale reçoit toujours tout. Les pays des zones des plateaux s'ajoutent aux pays suivis de l'organisation pour évaluer les faisceaux, sur la page Anticipation comme dans le robot. L'e-mail d'essai part aux adresses des plateaux réglées dans la fenêtre. Chaque signal créé garde les pays de ses indices, pour les rapports.

**Développeur.** `veille/coordination.py` : `region_countries`, `desk_profile`, `effective_watch`, `desk_wants` ; `mailing_lists` et `all_lists` lisent le profil (repli sur `desk_emails`) ; `evidence.countries` dans le signal. `tools/anticipation_eval.js` : chaque indice porte `origin` et `country` (seulement événements, actualités, agenda, chaînes), chaque résultat `countries` et `unlocated`. `docs/coordination.js` : `effectiveWatch` (même règle), `coordination-zones.js` chargé. doc/COORDINATION.md mis à jour. Tests : `tests/test_coordination_plateaux.py` (routage, zones, pays suivis, moteur réel).

## v0.126 – Fenêtre de paramétrage d'un plateau : adresses, types de risque, zones

**Utilisateur.** Back-office, onglet Plateaux : la liste montre pour chaque plateau ses adresses, ses types de risque, ses zones, sa capacité et son état. « + Ajouter un plateau » et « Paramétrer » ouvrent une fenêtre qui règle tout le plateau : nom et code, plateau actif, adresses e-mail qui reçoivent ses pré-alertes, types de risque retenus (menus à choix multiples : hausse de la demande, baisse de nos moyens, chaînes de risque), zones couvertes (17 régions du monde et 237 pays, choix multiples, recherche dans les pays), puis capacité et seuils KPI. Aucun type coché : le plateau reçoit, comme avant, les faisceaux qui annoncent un impact sur lui ; des types cochés : il reçoit ceux-là, même sans impact annoncé sur lui. Aucune zone : partout. Les listes par plateau quittent l'onglet Organisation, qui garde la liste générale. Le robot applique les types et les zones à partir de la v0.127 ; d'ici là, il continue d'envoyer aux adresses du plateau comme avant.

**Développeur.** Profil rangé dans `ops_orgs.settings.desk_alerts[id du plateau] = {emails, patterns, regions, countries}` (aucune modification de la base) ; `settings.desk_emails` reste écrit en miroir. Nouveau `tools/coord_zones_build.py` → `docs/coordination-zones.js` (public, hors coffre : régions de `config/foresight/regions/*.json`, noms de `docs/data/countries.js`). Fenêtre : `<dialog>` natif et menus `<details>` à cases à cocher (`deskDialog`, `multi`, `bindMulti` dans `coordination-admin.js`). Tests : `tests/test_coordination_plateaux.py`.

## v0.125 – Back-office : leviers, RACI et faisceaux réunis ; import des KPI dans la Coordination

**Utilisateur.** Back-office des opérations : les onglets Leviers, RACI et Faisceaux sont réunis dans un seul onglet « Leviers, RACI et faisceaux » (trois sections, avec des raccourcis en tête). Il reste quatre onglets : Organisation, Membres, Plateaux, Leviers, RACI et faisceaux. L'import des KPI des plateaux (CSV) quitte le back-office pour la Coordination, onglet KPI alertes, sous les indicateurs qu'il alimente ; il reste réservé aux administrateurs des opérations. Les anciens liens (#levers, #raci, #patterns) ouvrent le nouvel onglet, et #kpi renvoie vers la Coordination. La position de la page est gardée après un enregistrement.

**Développeur.** Nouveau `docs/coordination-kpi-import.js` (`AngorKpiImport` : render, parseCsv, parseWhen), chargé par coordination.html (onglet KPI alertes, rang 5) et par coordination-admin.html (parseWhen des épisodes historiques) ; ajouté à `EXTRA_JS` de tools/i18n_build.py. `coordination-admin.js` : onglet `dispositif` (renderPatterns, renderLevers, renderRaci rendent dans leur section) ; plus de chargement des KPI. Test mis à jour : `tests/test_coordination.py`.

## v0.124 – Pages en anglais en ligne

**Utilisateur.** Les pages hors carte (Angor Coordination, back-office des opérations, Mon compte, Risques à venir, rapports…) passent bien en anglais avec le bouton EN. Elles restaient en français en ligne : le dictionnaire anglais était rangé avec les données réservées et retiré du site publié, si bien que le traducteur ne trouvait rien. Ce dictionnaire ne contient que les textes de l'interface, aucune donnée : il est désormais public.

**Développeur.** `i18n_en.js` ajouté à `vault.PUBLIC` (veille/vault.py) et à la liste miroir de `docs/vault.js`. Test : `tests/test_pages_en.py`.

## v0.123 – Date de l'incident, pas de l'article

**Utilisateur.** Une fiche de presse porte désormais la date de l'**incident**, plus celle de l'article qui en parle.
Exemple de départ : « Milwaukee Shooting: One Dead and One Wounded at a Mosque » (New York Times) affichait « il y a 12 h »
pour une fusillade du 11 décembre ; la carte affiche maintenant « 11 déc. · signalé il y a 12 h ». La date est lue et
recoupée à trois niveaux : (1) le texte du titre et du chapeau (« Dec. 11 », « le 11 décembre », « 14 de diciembre »,
« 12. Dezember », « yesterday », « hier », « on Monday », « el martes »), (2) l'IA de tri, qui renvoie la date du fait,
(3) les autres articles du même incident, regroupés désormais par jour de l'incident : un compte rendu tardif rejoint la
fiche d'origine au lieu d'en créer une nouvelle. Texte et IA d'accord : date « recoupée » ; en désaccord : la date écrite
l'emporte et la fiche est marquée « à vérifier ». Le panneau de détail montre la date de l'incident, la date du dernier
article (« Signalé ») et la base de la datation avec l'extrait du texte. Le Fil d'actualité garde la date de l'article et
ajoute « fait du 11 déc. » quand elles diffèrent. Effet de bord voulu : un fait ancien découvert aujourd'hui n'est plus
présenté comme récent, donc ne déclenche plus d'alerte de site ni d'entrée « nouveau » dans la synthèse (bornes déjà en
place : `alertes_sites.MAX_AGE`, `brief_mail.LATE_REPORT`).

**Développeur.** Nouveau `veille/datation.py` (`from_text`, `decide`, `incident_dt`) ; `ai.SYSTEM` demande `event_date`,
validé dans `ai.fiche` (les fiches déjà en cache n'en ont pas : le texte seul date) ; `press.build` regroupe par jour de
l'incident, écrit `date`/`start` d'après l'incident, et ajoute `reported` (dernier article) et `dating`
(`basis` recoupee|texte|ia|article, `evidence`, `check`, `late`) ; les articles du Fil gagnent `event_date` et `late` ;
`dedupe._combine` garde le `reported` le plus récent. Bornes : jamais après la publication (+1 jour), jamais plus de
60 jours avant ; un jour de semaine dans une annonce (« strike to begin Monday ») ne date rien. Ligne de journal :
« Datation : N article(s) redaté(s)… (M recoupé(s) texte + IA, K désaccord(s) à vérifier), P compte(s) rendu(s)
tardif(s) ». Tests : `tests/test_datation.py`.

## v0.122 – Tendances régionales : Balkans

**Utilisateur.** Page « Risques » : la région **Balkans** reçoit sa perspective et **3 tendances** sourcées au 17 décembre 2026 : fin du règne d'Aleksandar Vučić en Serbie et présidentielle du 27 décembre ; séparatisme de Milorad Dodik en Bosnie-Herzégovine ; nouveau gouvernement au Kosovo, nord fragile. Pression régionale : 29/100.

**Développeur.** `config/foresight/regions/bal.json` ; 6 sources ajoutées à `config/foresight/sources.json`.

## v0.121 – Tendances régionales : Amérique du Nord

**Utilisateur.** Page « Risques » : la région **Amérique du Nord** reçoit sa perspective et **2 tendances** sourcées au 17 décembre 2026 : pouvoir divisé aux États-Unis à partir de janvier 2027 (Congrès démocrate selon l'AP, guerre avec l'Iran, polarisation) ; guerre commerciale entre les États-Unis et le Canada. Pression régionale : 54/100.

**Développeur.** `config/foresight/regions/nam.json` ; 5 sources ajoutées à `config/foresight/sources.json`.

## v0.120 – Tendances régionales : Amérique du Sud

**Utilisateur.** Page « Risques » : la région **Amérique du Sud** reçoit sa perspective et **4 tendances** sourcées au 17 décembre 2026 : transition sous tutelle américaine au Venezuela après la capture de Maduro ; groupes armés en expansion et président à poigne en Colombie ; gangs et militarisation en Équateur ; Brésil divisé après la réélection de Lula et crime organisé. Pression régionale : 68/100.

**Développeur.** `config/foresight/regions/sam.json` ; 8 sources ajoutées à `config/foresight/sources.json`. Correctif : 14 signaux de toutes les
régions portaient un jour précis alors que leur source n'est datée qu'au mois ou à l'année ; ils prennent la date de
leur source.

## v0.119 – Tendances régionales : Amérique centrale et Caraïbes

**Utilisateur.** Page « Risques » : la région **Amérique centrale et Caraïbes** reçoit sa perspective et **4 tendances** sourcées au 17 décembre 2026 : guerres de cartels au Mexique après la mort d'« El Mencho » ; offensive internationale contre les gangs d'Haïti ; effondrement énergétique de Cuba sous blocus ; gangs et états d'urgence en Amérique centrale. Pression régionale : 72/100.

**Développeur.** `config/foresight/regions/cam.json` ; 8 sources ajoutées à `config/foresight/sources.json`.

## v0.118 – Tendances régionales : Europe de l'Est et Asie centrale

**Utilisateur.** Page « Risques » : la région **Europe de l'Est et Asie centrale** reçoit sa perspective et **4 tendances** sourcées au 17 décembre 2026 : guerre en Ukraine (front quasi figé, frappes en profondeur) ; guerre irrégulière russe en Europe (sabotages, drones, brouillage GPS) ; verrouillage politique en Géorgie ; paix en progrès entre l'Arménie et l'Azerbaïdjan. Pression régionale : 57/100.

**Développeur.** `config/foresight/regions/eeca.json` ; 8 sources ajoutées à `config/foresight/sources.json`.

## v0.117 – Fiabilité de chaque chaîne dans le journal de collecte

**Utilisateur.** Le journal de chaque collecte donne désormais, chaîne par chaîne, la fiabilité sur 60 jours :
pré-alertes confirmées sur vérifiées (avec le pourcentage), incidents manqués et prévisions non vérifiables (lignes
« Fiabilité par chaîne »). Ces chiffres n'étaient lisibles que sur la page Fiabilité, derrière le coffre : ils servent
maintenant à relire en production les chaînes récentes (`PANNE_ELECTRIQUE`, `CYBER_CAMPAGNE`, `CABLE_SOUS_MARIN`…)
sans toucher au registre du robot.

**Développeur.** `veille/foresight_verif.py` : `reliability_lines(stats)`, appelé à la fin de `run`. Tests :
`tests/test_fiabilite_journal.py`.

## v0.116 – Tendances régionales : Asie de l'Est

**Utilisateur.** Page « Risques » : la région **Asie de l'Est** reçoit sa perspective et **4 tendances** sourcées au
17 décembre 2026 : répétitions de blocus chinois autour de Taïwan ; brouille durable entre le Japon et la Chine depuis
novembre 2025 (terres rares, tourisme, incidents militaires) ; reprise des tirs de missiles nord-coréens ; interdictions de
sortie et risque juridique pour les étrangers en Chine (décret n° 841).

**Développeur.** `config/foresight/regions/eas.json` ; 8 sources ajoutées à `config/foresight/sources.json`.

## v0.115 – Tendances régionales : Afrique australe et océan Indien

**Utilisateur.** Page « Risques » : la région **Afrique australe** reçoit sa perspective et **4 tendances** sourcées au
17 décembre 2026 : insurrection liée à l'État islamique dans le nord du Mozambique (près des projets gaziers) ;
criminalité organisée et violence politique en Afrique du Sud ; junte à Madagascar ; insécurité, immigration et
reconstruction à Mayotte. Pression régionale : 61/100.

**Développeur.** `config/foresight/regions/safr.json` ; 8 sources ajoutées à `config/foresight/sources.json`.

## v0.114 – Tendances régionales : Afrique centrale

**Utilisateur.** Page « Risques » : la région **Afrique centrale** reçoit sa perspective et **4 tendances** sourcées au
17 décembre 2026 : nouvelle offensive rebelle dans l'est de la RDC (M23 au sein du FRN de Joseph Kabila, Sud-Kivu,
Burundi en alerte) ; Cameroun (conflit anglophone, Boko Haram à l'Extrême-Nord, succession de Paul Biya) ; Centrafrique
(troisième mandat de Touadéra, forces russes) ; Angola (vie chère avant les élections de 2027). Pression régionale : 66/100.

**Développeur.** `config/foresight/regions/cafr.json` ; 8 sources ajoutées à `config/foresight/sources.json`.

## v0.113 – Chaîne de risque « câble sous-marin coupé »

**Utilisateur.** Page « Risques à venir », famille **Infrastructures (électricité, câbles)** : nouvelle chaîne
**Câble sous-marin coupé → internet dégradé, paiements et services en ligne**. Quand un câble sous-marin est coupé dans
un pays (cause « câble coupé » mesurée par Cloudflare Radar, ou presse qui en parle, en 15 langues), Angor prévoit une
connexion lente ou intermittente pendant des jours à des semaines (réparation par navire câblier) : paiements, centres
d'appels, accès au cloud. Pré-alerte au plus si la coupure date de plus d'une semaine. Vérification : un incident du pays
qui parle de connexion internet, hors Cloudflare Radar (la coupure qui déclenche la prévision ne la confirme pas).

**Développeur.** `config/foresight/chains/securite/cable_sous_marin.json` ; variables `cable_coupe_7j` et
`cable_coupe_30j` (`veille/chains_securite.py`, `_cable_by_country`, `CABLE_WORDS`) ajoutées à `chains.SECURITY`.
Tests : `tests/test_cables_sous_marins.py`.

## v0.112 – Tendances régionales : Asie du Sud-Est

**Utilisateur.** Page « Risques » : la région **Asie du Sud-Est** reçoit sa perspective et **5 tendances** sourcées au
17 décembre 2026 : guerre civile en Birmanie (reconquête partielle de l'armée, frappes aériennes) ; frontière armée entre
la Thaïlande et le Cambodge ; pression chinoise sur les Philippines jusqu'au détroit de Luçon ; contestation de la
jeunesse en Indonésie ; centres d'escroquerie des zones frontalières. Pression régionale : 62/100.

**Développeur.** `config/foresight/regions/sea.json` ; 10 sources ajoutées à `config/foresight/sources.json`.

## v0.111 – Tendances régionales : Asie du Sud

**Utilisateur.** Page « Risques » : la région **Asie du Sud** reçoit sa perspective et **6 tendances** sourcées au
17 décembre 2026 : guerre ouverte entre le Pakistan et le gouvernement taliban ; insurrections du TTP et des séparatistes
baloutches (attaque du camp minier de Reko Diq le 5 décembre) ; crise toujours possible entre l'Inde et le Pakistan ;
violences politiques au Bangladesh autour du retour annoncé de Sheikh Hasina ; conflit du Manipur ; transition au Népal
après la révolte de 2025. Pression régionale : 67/100.

**Développeur.** `config/foresight/regions/sas.json` ; 12 sources ajoutées à `config/foresight/sources.json`.

## v0.110 – Sources en panne : des messages d'erreur qui disent ce qui est arrivé

**Utilisateur.** Plusieurs sources sont en pause depuis des jours avec des erreurs muettes : Vigicrues (« Expecting
value: line 1 column 1 », 4 échecs de suite), EASA CZIB (« syntax error: line 1, column 0 »), CIDRAP. Ces messages ne
disaient pas si le service renvoyait une page de maintenance, une protection anti-robots ou une réponse vide. Désormais
le journal et « État des sources » l'écrivent : « réponse non JSON (200, text/html) : '<!DOCTYPE html>…' »,
« réponse sans XML : réponse vide », « XML illisible (…) : … ». Le prochain échec de ces sources dira quoi corriger.

**Développeur.** `veille/http.py` : `snippet()`, `get_json` lève `ValueError` explicite ; `veille/connectors/rss.py` :
`parse_xml` lève `ValueError` explicite (réparations inchangées). Tests : `tests/test_erreurs_lisibles.py`.

## v0.109 – Tendances régionales : Moyen-Orient et Afrique du Nord

**Utilisateur.** Page « Risques » (et fiches pays de la région) : la région **Moyen-Orient et Afrique du Nord** reçoit sa
perspective et **9 tendances** rédigées et sourcées au 17 décembre 2026 : guerre entre l'Iran, Israël et les États-Unis ;
détroit d'Ormuz (mines, blocus, pétroliers) ; économie de siège en Iran ; reprise de la guerre au Yémen avec l'Arabie
saoudite ; cessez-le-feu de Gaza et nouveau gouvernement israélien ; désarmement du Hezbollah au Liban ; transition
syrienne ; bras de fer avec les milices en Irak ; double pouvoir en Libye. Chacune donne ses signaux datés, ce qu'il faut
surveiller, le scénario de rupture et les conduites à tenir (entreprise, voyageur). La tendance « mer Rouge » reste dans
la région Afrique de l'Est (liée).

**Développeur.** `config/foresight/regions/mena.json` (`outlook`, `reviewed`, `trends`) ; 14 sources ajoutées à
`config/foresight/sources.json` ; date de référence de `tests/test_foresight.py` portée au 17/12/2026. Liens à contrôler
sur le PC : `python tools/check_foresight_sources.py` (réseau bloqué depuis le cloud).

## v0.108 – Vigilances officielles du monde entier sur la carte

**Utilisateur.** Les vigilances **orange et rouge** des services météo et de protection civile nationaux du monde
entier (plus de 100 services, registre de l'OMM au format CAP) apparaissent sur la carte, comme Meteoalarm pour
l'Europe : Argentine, Mexique, Pérou, Chili, Afrique, Asie, Océanie… Une fiche par service, phénomène (orages, vent,
pluie et crues, cyclone, chaleur, froid, neige, feux) et niveau, placée au centre des zones visées (au centre du pays si
la zone est trop vaste), avec les zones, la fin de validité et le service émetteur. Europe, États-Unis et Brésil
restent couverts par Meteoalarm, NWS et INMET. Ce sont des vigilances : elles ne servent jamais de preuve pour vérifier
une prévision.

**Développeur.** Nouveau connecteur `cap_carte` (`veille/connectors/cap_carte.py`) : relit la mémoire
`data/cap_monde.json` tenue par les chaînes mondiales (aucun téléchargement, retard d'un passage au plus) ; pays exclus
réglables (`exclude` dans `config/sources.json`). Source « Vigilances CAP (OMM) » : officielle et capteur
(`quality.py`, `corroborate.py`), traitée comme une vigilance par zone (`dedupe.py`, `coordination-anticipation.js`).
Licence : « à demander » pour un usage commercial (conditions propres à chaque service). Tests : `tests/test_cap_carte.py`.

## v0.107 – Trace des cyclones pour vérifier les prévisions de tempête

**Utilisateur.** Une fiche de cyclone (JTWC, NOAA, GDACS) est une seule fiche dont la position change à chaque avis.
Jusqu'ici, la vérification des prévisions `TEMPETE_MONDE` ne voyait que la dernière position : un typhon passé près
d'une ville puis éloigné ne confirmait plus la prévision faite pour cette ville. Le robot garde désormais chaque
position (14 jours, 80 points au plus par cyclone) et la vérification en tient compte. Les positions passées ne
comptent pas dans les « incidents manqués » (un même cyclone n'y est pas compté dix fois) ; GDACS reste exclu de la
vérification de cette chaîne (il alimente déjà la prévision).

**Développeur.** `veille/foresight_verif.py` : `track(ledger, events, now)` (mémoire `ledger.traces`),
`track_incidents(ledger, current)` ajoutés aux incidents de `verify` seulement ; ligne au journal « N position(s) de
cyclone ajoutée(s) ». Tests : `tests/test_trace_cyclones.py`.

## v0.106 – Langues des preuves : mesurer l'apport de la presse non anglaise et non française

**Utilisateur.** Page « Fiabilité mesurée » : nouvelle carte **Langues des preuves**. Pour les prévisions des chaînes
confirmées sur 14 jours, la langue des articles qui les ont confirmées, et combien l'ont été grâce à un mot de la langue
(la catégorie seule ne suffisait pas). C'est la mesure prévue le 03/12 : une langue durablement absente signale une
presse qui manque. Le journal de collecte donne la même ligne (« Apprentissage, langues des preuves »).
Les preuves écrites avant cette version n'ont pas de langue : la mesure se remplit au fil des vérifications.

**Développeur.** `veille/foresight_verif.py` : `observed` garde `lang` ; preuves `{…, lang, par}` (`_how` : « categorie »
ou « mot ») ; `languages(ledger, now, days=14)` ajouté au bilan (`b["langues"]`), publié dans `docs/data/fiabilite.js`.
Tests : `tests/test_langues_preuves.py`.

## v0.105 – Hors ligne plus fiable ; Wikipédia relu

**Utilisateur.**
- **Hors ligne** (application installée ou onglet ouvert, en déplacement, sans réseau) : un **bandeau reste affiché**
  avec l'heure et l'âge de la dernière situation enregistrée (avant : un message de 6 secondes). Au retour du réseau, il
  disparaît et, si une collecte plus récente a été publiée entre-temps, Angor propose de l'afficher.
- L'application installée garde d'avance les pages ajoutées depuis la v0.32 (Fiabilité, Risques, briefing, rapports) et
  la situation du jour ; le fond de carte bascule déjà seul sur le fond « Neutre » dessiné localement. Les fonds de carte
  Esri et OpenFreeMap ne sont jamais recopiés (conditions des fournisseurs).
- **Wikipédia (Current events)** : 0 fait remonté alors que les pages et 7 rubriques étaient lues ; les faits dont la
  source est un lien sans parenthèses sont désormais retenus, et le journal montre une ligne d'exemple s'il n'en
  reconnaît toujours aucune.

**Développeur.** `docs/sw.js` : cache `angor-v15`, liste `SHELL` étendue. `docs/app.js` : `offlineBar`, `backOnline`
(événements `offline` / `online`), clé `off_age` ; `docs/app.css` : `#offline-bar` ; icône Lucide `wifi-off`.
`veille/connectors/wikipedia_events.py` : `LINK`, échantillon au journal. Tests : `tests/test_sources_ouvertes.py`.

## v0.104 – Import des sites en CSV, avec contrôle et aperçu

**Utilisateur.** Mes analyses → Sites et points d'intérêt → **Importer (CSV)** (P0 n° 10) : une liste de sites tenue dans
Excel est ajoutée en une fois.
- Colonnes en français ou en anglais : nom, puis ville et pays, ou latitude et longitude ; en option adresse, code postal,
  rayon, type (site ou point d'intérêt), gravité minimale. **Modèle CSV** à télécharger ; 1 000 lignes au plus par fichier.
- **Aperçu avant import**, ligne par ligne : lieu retenu, rayon, type, contrôle. Les villes homonymes sont à choisir dans une
  liste ; latitude et longitude inversées, point dans un autre pays que celui annoncé et doublons sont signalés et décochés.
- Sans coordonnées, le site est placé au **centre de la ville** (villes de plus de 15 000 habitants, monde entier) ; le
  fichier est lu dans le navigateur et n'est pas envoyé.
- **Adresses en France** : localisation exacte par le service gratuit de l'IGN (Géoplateforme), à la demande. Le bouton
  n'apparaît qu'une fois ce service déclaré dans `config/legal.json` (à faire par Stef).
- Avec un compte, une case enregistre aussi les sites dans le compte, ce qui est nécessaire aux alertes envoyées par le robot.

**Sources.** 11 médias au catalogue, 10 petits pays : Antigua-et-Barbuda, Cap-Vert (2), Eswatini, Guam, îles Caïmans, îles
Salomon, Maurice, Samoa, São Tomé-et-Príncipe, Timor oriental.

**Développeur.** Nouveau `docs/import-sites.js` (`AngorImport.open`), `openImport()` dans `app.js` ; `publish.write_towns` →
`docs/data/villes.js` (GeoNames, public, chargé à l'ouverture de l'import). Aucun SQL. Tests : `tests/test_import_sites.py`.

## v0.103 – Recalage des seuils des faisceaux, proposé à partir des bilans

**Utilisateur.** Coordination → onglet **Bilan** : nouvelle carte **Recalage des seuils**. Pour chaque faisceau qui a au
moins 6 bilans mesurés sur les KPI, Angor propose :
- **seuil + 1** quand au moins la moitié des pré-alertes n'a eu aucun impact mesuré, ou quand la moitié des retours des
  plateaux dit « pas pertinent » (moins de pré-alertes) ;
- **seuil − 1** (jamais sous 2) quand le faisceau est fiable (70 % d'impacts confirmés) mais prévient trop tard
  (avance médiane sous 12 h) ;
- sinon « seuil adapté », ou « trop tôt pour conclure ».
Rien ne change sans accord : l'administrateur des opérations clique sur **Appliquer** ; le robot utilise le nouveau
seuil dès la collecte suivante. Les chaînes de risque, elles, recalent déjà leurs seuils seules (apprentissage, v0.35).

**Développeur.** `docs/coordination-anticipation.js` : `recalage(sigs, fb, patterns)`, `RECAL_MIN` ; `docs/coordination.js` :
`recalCard`, bouton `data-recal` (PATCH `ops_patterns.threshold`, admin seulement). Tests sous Node :
`tests/test_bilan_csv.py`.

## v0.102 – Export CSV du bilan des anticipations ; noms des faisceaux rétablis

**Utilisateur.** Coordination → onglet **Bilan** : bouton **Exporter le bilan (CSV)**, pour tous les plateaux ou un seul.
Une ligne par pré-alerte et par plateau : faisceau, période, hausse annoncée, hausse mesurée (pic et valeur habituelle),
avance, impact, événement constaté et lieux, retour du plateau et impact qu'il a constaté, bilan. Ouvrable dans Excel
(point-virgule, accents conservés) : de quoi faire le point avec chaque plateau.
Correctif : depuis la v0.89, l'onglet Bilan affichait le code des faisceaux au lieu de leur nom et se rechargeait à
chaque affichage (une ligne de code avait été avalée par un commentaire).

**Développeur.** `docs/coordination.js` : `bilanCsv(desk)`, liaison `#bl-csv` / `#bl-desk`. Tests : `tests/test_bilan_csv.py`
(exécution réelle de la fonction sous Node).

## v0.101 – Seconde lecture par l'IA des fiches graves non recoupées

**Utilisateur.** Une fiche de gravité 3 ou 4 qu'**une seule source** porte (ni recoupement, ni capteur, ni source
officielle) est relue par l'IA avec une consigne plus stricte, avant les alertes :
- **gravité** revue d'après les faits écrits (sans mort ni perturbation majeure écrits, ce n'est pas un 3) ;
- fiche **douteuse** (menace, prévision, fait ancien, texte trop vague) : gravité 2 au plus, plus d'alerte grave ; elle
  reste dans la **file de l'analyste**, marquée « à vérifier », avec le motif de l'IA ;
- **lieu** précisé si la fiche était au pays seul ou à la région et que la ville citée est connue dans ce pays ;
- dans la liste, la ligne « pourquoi » l'indique (« Relu par l'IA : gravité 3 → 2 ») ; page « Fiabilité mesurée » :
  carte **Seconde lecture des fiches graves** (relues, abaissées, relevées, douteuses, lieux précisés, sur 30 jours).
Une décision de l'analyste l'emporte toujours ; pays et catégorie ne sont jamais changés.

**Coût.** Un appel par collecte au plus (15 fiches), chaque fiche relue une seule fois, plafond propre de 2 $ par mois
(`settings.ai.second_reading.monthly_usd`) en plus du budget IA commun ; tâche `second_reading` coupable dans
`settings.ai.tasks`. Sans clé, rien ne change.

**Développeur.** Nouveau `veille/relecture.py` (`eligible`, `review`, `verdict`, `apply`, `run`, `stats`), appelé
après le recoupement dans `collecte.py` ; mémoire `state.relecture` (30 jours) réappliquée à chaque collecte (les fiches
de la collecte sont des copies) ; dépense dans `state.relecture_usd`. Champ `relu_ia` et étiquette `doute_ia` sur la fiche.
Mesure de l'effet sur le jeu de test : `python tools/eval_relecture.py` (clé nécessaire). Wikipédia : le journal dit
désormais combien de pages et de rubriques ont été lues (0 fait le 17/12, à diagnostiquer). Tests : `tests/test_relecture.py`.

## v0.100 – Alertes près de mes sites : par e-mail, selon la gravité et les familles choisies

**Utilisateur.** « Mon compte » → Préférences → **Alertes près de mes sites** :
- **par e-mail**, dès qu'un événement est détecté dans le rayon d'un site, d'un trajet ou d'un point d'intérêt enregistré dans
  le compte, sans attendre la synthèse ni ouvrir la carte. Désactivé par défaut ;
- **gravité minimale** (modérée, élevée, critique) et **familles de risque** (sécurité, politique et troubles, météo et nature,
  santé, infrastructures et cyber, diplomatie), valables aussi pour Teams, Slack et le webhook. Un point d'intérêt garde en plus
  ses propres catégories et sa propre gravité : la règle la plus stricte l'emporte ;
- **peu de bruit** : un e-mail regroupe tout ce qui est nouveau, au plus un par heure sauf événement critique, et un événement
  n'est envoyé qu'une fois. Rien des événements antérieurs à l'activation.
Sans nouveau réglage, les canaux Teams, Slack et webhook reçoivent la même chose qu'avant. Plan qualité P0, ligne 9.

**Presse** : 11 médias ajoutés dans 6 pays d'Afrique peu couverts (Comores, Congo-Brazzaville, Djibouti, Gambie,
Guinée-Bissau, Lesotho).

**Développeur.** `veille/alertes_sites.py` (`rules`, `select`, `message`, `run`) ; `webhooks.py` s'appuie dessus pour le choix et
la mise en forme des alertes. Préférences `site_alerts`, `site_alert_min`, `site_alert_groups` ; mémoire
`state.site_alerts` (empreintes). Aucun SQL, aucun nouveau secret. Médias : `AJOUTS_V100` dans `tools/outlets_src.py`.
Tests : `tests/test_alertes_sites.py`.

## v0.99 – Lieu tiré de l'article ; indicateur « pays seul »

**Utilisateur.** Moins de fiches posées au centre d'un pays :
- quand le titre ne cite aucune ville, le robot cherche aussi dans **le résumé de l'IA** (qui nomme souvent la ville) ;
- une fiche « pays seul » prend la ville citée **où qu'elle soit dans le pays** (avant : seulement à moins de 400 km du
  centre, ce qui excluait presque toute l'Ukraine, la Russie, les États-Unis…) ; la capitale seule n'est jamais retenue
  (« Moscou annonce… » ne place pas l'incident à Moscou) ;
- page « Fiabilité mesurée » : nouvelle carte **Précision des lieux** – part des incidents placés au pays seul sur
  7 jours (phénomènes naturels exclus), courbe jour par jour, sources et pays les plus concernés.

**Développeur.** `veille/press.py` : `refine_regional` lit titre puis résumé (`_texts`, `GENERIC_SUMMARY` ignoré),
champ `geo_from` (« titre » ou « resume ») sur la fiche. Nouveau `veille/geoloc.py` (`measure`, `track`, `run`) ;
historique dans `state.geoloc_hist` (90 jours) ; publié dans `docs/data/fiabilite.js` (champ `geoloc`).
La seconde lecture par l'IA (P0 n° 11) corrigera les lieux restants des fiches graves. Tests : `tests/test_geoloc.py`.

## v0.98 – Exports CSV, JSON et RSS ; llms.txt

**Utilisateur.** Les fiches se sortent en un clic, pour un tableur, un autre outil ou une IA :
- à côté du bouton « PDF » de la liste : **CSV**, **JSON**, **RSS** de la liste telle que filtrée ;
- dans la fiche d'un pays : **les 7 derniers jours** dans les mêmes formats (mode fiable respecté).
Champs : date, titre, catégorie, gravité, pays, lieu, coordonnées, cote, décision de l'analyste, détection automatique,
sources, lien. Les fichiers sont construits dans le navigateur à partir des fiches déjà chargées : rien de plus n'est
publié, les données restent derrière le compte. Nouveau `llms.txt` à la racine du site : il décrit Angor et le format
des données pour un assistant IA, sans en contenir. Le CSV du bilan des anticipations pour les plateaux existe depuis
la v0.90 (onglet « KPI alertes »). Plan qualité P0, ligne 20, adaptée à un outil interne (pas de flux publics).

**Développeur.** `docs/app.js` : `EXP_COLS`, `expRow`, `exportEvents` ; `#btn-export-fmt` dans `docs/index.html` ;
`docs/llms.txt`. Tests : `tests/test_flux_ouverts.py`.

## v0.97 – YouTube, Wikipédia, Mastodon ; sourcer au maximum à chaque séance

**Utilisateur.** Trois nouvelles familles de sources gratuites, pour croiser davantage :
- **Wikipédia « Current events »** : les faits du jour tenus et sourcés par la communauté (conflits et attentats,
  catastrophes, criminalité, politique, santé), chacun lié à l'article de presse cité ;
- **YouTube : 24 chaînes d'information** (Al Jazeera, BBC, DW, Reuters, AP, France 24, franceinfo, BFMTV, CNN, WION,
  NDTV, Africanews, Channels TV, Citizen TV, Milenio, Geo News, Iran International…) : les titres des dernières vidéos,
  souvent les premiers flashs des télévisions locales. Il faut une **clé gratuite** Google (`YOUTUBE_API_KEY`), le flux
  public des vidéos étant interdit aux robots ; sans clé, la source attend proprement ;
- **Mastodon : 14 comptes** (tagesschau, ZDF, BSI et protection civile allemands, Commission européenne, Bellingcat,
  Kyiv Independent, NetBlocks, presse cyber…).
Comme Telegram et Bluesky, les comptes non vérifiés sont confirmés ou mis en sommeil par le robot.
**Consigne permanente** : chaque séance autonome ajoute au moins 10 sources gratuites et vérifiables, en priorité pour
les pays mal couverts (`doc/A_FAIRE_CLAUDE.md`).

**Développeur.** `veille/connectors/social.py` (rotation, parallèle, sommeil, `Absent`), `mastodon.py`, `youtube.py`
(`playlistItems` de la liste « uploads », 1 unité de quota par chaîne), `wikipedia_events.py` (API REST de MediaWiki,
texte source, lignes citant une source seulement). Tests : `tests/test_sources_ouvertes.py`.

## v0.96 – Réseaux sociaux élargis : Telegram ×2, Bluesky

**Utilisateur.** Angor écoute davantage les analystes et médias locaux, gratuitement :
- **Telegram : 113 canaux** (contre 50) : Ukraine (dont les alertes aériennes officielles), Russie et Biélorussie
  indépendantes, Asie centrale, Iran, Afghanistan, Irak, Israël, Liban, Turquie, Soudan, Éthiopie, Somalie, Nigeria,
  Afrique francophone, Inde, Birmanie, comptes OSINT de dernière minute, médias français et européens. Les canaux de
  belligérants et de propagande restent écartés. 80 canaux lus par collecte, à tour de rôle (les canaux d'alerte à chaque
  fois), en parallèle.
- **Bluesky : 41 comptes** (nouveau, API publique gratuite) : agences (Reuters, AP, AFP), grands titres, Kyiv
  Independent, Meduza, Bellingcat, Crisis Group, OCHA, OMS, ACLED, ISW…
- Les canaux et comptes ajoutés sans vérification (« candidate ») sont **confirmés ou mis en sommeil par le robot** : un
  canal sans aperçu public, ou un compte introuvable, deux fois de suite, dort 14 jours puis est réessayé ; le journal
  les liste.
Tout passe par le même tri que la presse, marqué « réseaux sociaux – non vérifié » sauf les comptes de médias de
référence. On garde l'événement (texte ramené à un titre, lien, date), jamais le profil.

**Développeur.** `veille/connectors/telegram.py` : `pick` (rotation, `always`, sommeil), lectures parallèles
(`workers`), mémoire `state.telegram`. Nouveau `veille/connectors/bluesky.py` (`app.bsky.feed.getAuthorFeed`, partages
ignorés, mémoire `state.bluesky`). Catalogue dans `config/sources.json`. Tests : `tests/test_reseaux_sociaux.py`.

## v0.95 – Correctif urgent : la collecte dépassait la limite de 20 minutes

**Utilisateur.** Depuis le 15/12 vers 3 h, presque toutes les collectes étaient arrêtées par GitHub au bout de 20 minutes,
avant la publication : le site n'était plus mis à jour, et aucun e-mail (pré-alertes, essais, synthèses, alertes de
seuil) ne partait. Cause : l'étape « Apprentissage » des chaînes de risque recompilait ses expressions de mots pour chaque
incident (plus de 800 mots au total) et durait plus de 8 minutes. Corrigé, avec deux garde-fous :
- apprentissage environ 50 fois plus rapide (39 s → 0,8 s sur un échantillon), borné à 90 s par étape (le reste au
  passage suivant) ;
- analyse IA des titres en 4 lots parallèles (environ 5 min → 1 min 30) ;
- si la collecte dure déjà plus de 14 minutes, les chaînes de risque sont reportées au passage suivant : la publication et
  les e-mails passent toujours.

**Développeur.** `veille/foresight_verif.py` : `_combined` (une expression compilée par liste de mots, `lru_cache`),
`_norm_words`, famille d'incidents calculée une fois par chaîne, `TIME_BUDGET_S`. `veille/ai.py` : vagues parallèles
(`PARALLEL`, `settings.ai.parallel`). `collecte.py` : `CHAINS_DEADLINE_MIN` (`settings.chains_deadline_min`). Tests :
`tests/test_collecte_rapide.py`.

## v0.94 – Registre des licences et mode commercial

**Utilisateur (Stef).** Nouveau `doc/REGISTRE_LICENCES.md` : pour chaque source et chaque service, l'usage commercial est-il
permis (oui, non, à demander), pourquoi, et quoi faire. État actuel :
- **2 bloquants avant la vente** : Open-Meteo (API gratuite non commerciale : offre commerciale à souscrire ou source à
  remplacer) et Cloudflare Radar (CC BY-NC : licence à demander ou source à retirer) ;
- **à demander** surtout pour la presse (titres et liens : a priori de très courts extraits, hors droit voisin des
  éditeurs, à faire confirmer), plus quelques services (Esri, FMI, HCR, OMM) ;
- **oui** pour les données publiques et ouvertes (domaine public, CC BY, Licence Ouverte, Open Government Licence…).
**Mode commercial** : `"commercial_mode": true` dans `config/settings.json` coupe les sources « non » ; `"strict"` coupe
aussi les « à demander ». Par défaut (absent ou `false`, bêta gratuite) rien ne change. Plan qualité P0, ligne 21 ; les
achats restent la décision de Stef. Aide à la décision, pas un avis juridique.

**Développeur.** `veille/licences.py` (`classify`, `registry`, `cut`, `markdown` ; `python -m veille.licences` régénère le
registre) ; décisions et services dans `config/licences.json` ; `collecte.py` désactive les sources coupées. Un test
vérifie que le registre est à jour et qu'aucune source n'est oubliée. Tests : `tests/test_licences.py`.

## v0.93 – Vie d'une situation : mises à jour, statut, bilan

**Utilisateur.** Une chronologie de crise ne fait plus que vieillir :
- **mises à jour** notées à chaque collecte : nouveaux incidents (avec le dernier titre), gravité qui monte, tendance qui
  change, changement de statut ; la plus récente s'affiche sur la carte de la chronologie (« Mise à jour il y a 4 h : … »),
  toutes dans sa fiche, avec la date depuis laquelle elle est suivie ;
- **statut** : active, apaisée (48 h sans incident), puis **terminée** (7 jours sans incident) ; une reprise après une
  accalmie est signalée comme telle ;
- **bilan** d'une chronologie terminée : durée, incidents, sources, gravité maximale, jour du pic, lieux ; elle reste
  visible 30 jours ;
- sur les fiches d'alerte liées : « Crise en cours · 5 incidents liés · mise à jour il y a 4 h », ou « Crise terminée ·
  bilan disponible ».
Plan qualité P0, ligne 18.

**Développeur.** `veille/crises.py` : statut `ended`, `lifecycle` (identifiant stable par incidents en commun, mémoire
`store["crisis_life"]` sans donnée nominative, purgée après 40 jours), `bilan`. Champs ajoutés aux chronologies :
`updates`, `updated`, `tracked_since`, `bilan_fr`, `bilan_en`. Aucun SQL. Tests : `tests/test_vie_situation.py`.

## v0.92 – File de validation de l'analyste : décider en quelques clics, publié tout seul

**Utilisateur.** En mode analyste (`angor.fr/?analyste=1`), la barre gagne un bouton **File (n)**. Il ouvre les fiches
graves (élevée ou critique) des 72 dernières heures qui n'ont pas encore de décision :
- les moins recoupées d'abord, puis les plus graves et les plus anciennes ;
- un **pré-tri** sur chaque fiche : probable (source cotée A ou B, ou fiche recoupée), douteuse (détection automatique,
  source peu fiable et seule) ou à vérifier ;
- un **délai cible** (2 h pour une fiche critique, 6 h pour une élevée), avec la mention « en retard » au-delà ;
- **Valider** et **Infirmer** en un clic, **Corriger** ouvre la fiche ; en tête, le nombre à traiter, en retard et décidé
  aujourd'hui.
**Administrateur connecté** : chaque décision est enregistrée en ligne et le robot l'applique et la publie à la collecte
suivante (30 min au plus) : plus d'export de `verified.json` ni de `publier.bat`. Sans compte ou en cas de panne, la
décision reste dans le navigateur et s'exporte comme avant. Objectif : moins de 15 min par jour. Plan qualité P0, ligne 17.

**Développeur.** **SQL à relancer** (`supabase/coordination.sql`) : table `analyst_verdicts`, réservée aux administrateurs
Angor. `veille/analyste.py` (`remote`, `merge`) : décisions en ligne ajoutées à `config/verified.json` (prioritaires) dans
`collecte.py`. `docs/app.js` : `queueItems`, `openQueue`, `saveOnline`, `REMOTE_V` (décisions en attente de publication,
oubliées une fois publiées). Essai SQL : `tools/test_analyste.sql`. Tests : `tests/test_file_analyste.py`.

## v0.91 – KPI alertes partageables hors Angor par un lien de lecture seule

**Utilisateur.** Back-office d'Angor Coordination → Organisation → **Partager les KPI alertes hors Angor** : on donne un
nom au lien (« Direction », « Client X »), on clique **Créer un lien**, on copie l'adresse (`angor.fr/kpi.html?t=…`),
affichée une seule fois. La personne voit le même tableau que l'onglet « KPI alertes », à jour en permanence, sans compte
et sans rien pouvoir modifier : indicateurs clés, entonnoir, semaines, faisceaux, plateaux, export CSV. Seulement des
compteurs : ni titre de signal, ni commentaire, ni adresse, ni nom. Le tableau des liens montre le nombre de consultations
et la dernière ; **Révoquer** (deux clics) coupe le lien aussitôt. Réservé à l'administrateur des opérations.

**Développeur.** Rendu commun dans `docs/kpi-lib.js` (`AngorKpi.tally`, `render`, `csv`), utilisé par `coordination.js`
et par la nouvelle page `docs/kpi.html` + `docs/kpi.js` ; styles déplacés dans `docs/account.css`. **SQL à relancer**
(`supabase/coordination.sql`) : table `ops_kpi_shares` (empreinte SHA-256 du jeton seulement), fonctions
`ops_kpi_share_create`, `ops_kpi_share_revoke`, `ops_kpi_public` (anon : compteurs seulement). Essai sur un PostgreSQL
local : `tools/test_kpi_partage.sql`. Tests : `tests/test_kpi_alertes.py`.

## v0.90 – Tableau de bord « KPI alertes » : les pré-alertes, de l'émission à l'impact

**Utilisateur.** Angor Coordination gagne un onglet **KPI alertes** (lien direct `coordination.html#kpi`), à jour en
permanence puisqu'il lit la base en direct. Sur 30, 90 ou 365 jours :
- indicateurs clés : pré-alertes, taux de réponse des plateaux, « utile, on a agi », impact confirmé, part qualifiée en
  dossier ou écartée par l'équipe, événement constaté, avance médiane ;
- **entonnoir de conversion** : émise par le robot → envoyée par e-mail → retour des plateaux → « utile, on a agi » →
  événement constaté → impact confirmé sur les KPI ;
- évolution semaine par semaine (volume, puis taux en %) ;
- mêmes taux **par faisceau** et **par plateau** (retours de la liste du plateau seulement) ;
- **export CSV** (une ligne par pré-alerte, lisible par Excel) pour un dossier partagé ou un tableur.
Tous les membres de l'organisation le voient, lecteurs compris : pour le partager, donner le rôle « Lecteur ». Les
e-mails d'essai (v0.89) n'y entrent jamais.

**Développeur.** `docs/coordination.js` : `KP`, `loadAlertKpi`, `kpiTally`, `renderAlertKpi`, `alertKpiCsv` (attention :
`loadKpi` existe déjà pour les KPI d'un dossier) ; styles `.fn-*` et `.kp-*` dans `docs/coordination.html`. Aucun SQL.
Tests : `tests/test_kpi_alertes.py`.

## v0.89 – E-mail d'essai des pré-alertes aux plateaux

**Utilisateur.** Back-office d'Angor Coordination → Organisation : nouveau bouton **Envoyer un e-mail d'essai**, sous les
listes de diffusion. Au passage suivant du robot (30 minutes au plus), chaque liste (générale et par plateau) reçoit un
e-mail marqué ESSAI, avec de vrais boutons de retour : on vérifie la réception, les indésirables et la page de retour sans
attendre une vraie pré-alerte. Le résultat s'affiche à côté du bouton (« 2 liste(s) sur 2 envoyée(s) », « aucune adresse
dans les listes », « serveur d'envoi non configuré »…). Fonctionne même si l'anticipation automatique n'est pas cochée.
Les retours d'essai ne comptent pas dans le bilan.

**Développeur.** `veille/coordination.py` : `test_due`, `all_lists`, `send_test`, `test_message` ; réglages
`test_email_at` (bouton), `test_email_done_at` et `test_email_result` (robot). Signal d'essai : source « Essai Angor »,
état `ignored`. Onglet Bilan : retours limités aux signaux du bilan. Aucun SQL à relancer. Tests :
`tests/test_coordination_emails.py`.

## v0.88 – Couverture pilotée : les pays mal couverts d'abord

**Utilisateur.** Rien de visible sur la carte. À chaque collecte, le robot classe les pays où Angor voit bien moins
d'incidents de sécurité que d'habitude (30 derniers jours face à la moyenne mensuelle de l'année passée), en donnant plus
de poids aux pays suivis par les comptes, aux pays des sites et aux pays à risque élevé. Chaque séance autonome commence
désormais par les 3 premiers de ce classement et leur cherche des sources officielles ou locales. Plan qualité P0,
ligne 16 (les lignes 9 à 12 du sprint 2 restent aux séances autonomes).

**Développeur.** `veille/couverture.py` (`compute`, `followed_all`, `run`) → `docs/data/couverture.js` (`VS_COUV`),
**fichier public** (ajouté à `PUBLIC` dans `veille/vault.py`) : codes pays, comptes d'incidents et de sources, rang ;
jamais quel compte suit quoi, ni même si un pays est suivi. `tools/couverture.py` pour les séances ; consigne dans
`doc/A_FAIRE_CLAUDE.md`. Tests : `tests/test_couverture.py`.

## v0.87 – Profils d'affichage : Plateau, Sûreté des sites, Voyageurs

**Utilisateur.** Un bouton **Plus**, en bas de la barre des espaces, permet de choisir un **profil d'affichage** (aussi
dans « Mon compte » → Préférences et dans le menu « Plus » sur téléphone) :
- **Plateau** : Veille, Anticipation, Pays ; ouverture sur « Mon briefing », points chauds et niveaux qui bougent d'abord ;
- **Sûreté des sites** : Mes sites, Veille, Pays ; ouverture sur les sites, alertes de proximité d'abord dans le briefing ;
- **Voyageurs** : Pays, Veille, Prestataires ; ouverture sur la liste des pays, couche des avis du MEAE ;
- **Complet** : tous les espaces, comme avant (réglage par défaut).
Les espaces hors profil restent à un clic, sous « Plus » : rien n'est supprimé. Le choix est retenu sur l'appareil ; le
profil enregistré dans le compte s'applique aux appareils qui n'en ont pas encore choisi. Idée reprise des « variantes »
de World Monitor (l'idée seulement). Plan qualité P0, ligne 15.

**Développeur.** `docs/app.js` : `PROFILES_UI`, `PROF`, `setProfile`, `renderMorePop`, `toggleMorePop` ; briefing par
rubriques (`parts`) ; barre mobile construite depuis le profil. `docs/index.html` : `#rail-more`, `#more-pop`.
Préférence `profiles.prefs.view_profile`, localStorage `vs-profile`, lien `?profil=plateau`. Tests : `tests/test_profils.py`.

## v0.86 – Brief pays en un clic : la semaine d'un pays d'un coup d'œil

**Utilisateur.** La fiche pays gagne une rubrique **La semaine en un coup d'œil** : une frise des 7 derniers jours (nombre
d'incidents par jour, couleur de la gravité la plus haute), un résumé automatique (total, faits graves, jour de pic,
catégories dominantes) et les faits marquants. Un clic sur un jour affiche ses incidents. Le bouton **Brief de la
semaine (IA)** fait rédiger par le relais IA une synthèse de 4 à 6 phrases à partir des seuls faits de la semaine et des
avis officiels, sources entre crochets. Rien de l'utilisateur (sites, préférences) n'est envoyé. Le mode fiable est
respecté. Idée reprise de World Monitor (l'idée seulement). Plan qualité P0, ligne 14.

**Développeur.** `docs/app.js` : `weekData`, `weekSection`, `weekList`, `weekContext`, `weekAi` (tâche `brief` du relais :
rien à recopier dans le Worker) ; styles `.wk-*` dans `docs/app.css`. Tests : `tests/test_brief_pays.py`.

## v0.85 – Alertes de seuil : prévenu quand un pays suivi bascule

**Utilisateur.** Dans « Mon compte » → Préférences, nouvelle rubrique **Alertes de seuil sur mes pays** (Jamais, par
e-mail, dans Teams, Slack ou le webhook, ou les deux ; désactivée par défaut). Sans attendre la synthèse du matin, Angor
prévient quand, dans un pays suivi ou un pays de vos sites, **le niveau de risque monte ou baisse** (confirmé sur deux
passages du robot, pour ignorer un aller-retour de quelques minutes) ou quand **la tendance passe « en hausse »**
(stabilité en baisse d'au moins 3 points sur 7 jours, même règle que la carte ; nouvelle alerte seulement après un retour
à la normale). Un seul message par passage, regroupant les pays concernés, avec un lien vers chaque fiche pays. Idée
reprise de World Monitor (l'idée seulement). Plan qualité P0, ligne 13.

**Développeur.** `veille/seuils.py` (`detect` une fois par passage, mémoire `state.seuils` ; envoi par e-mail, mémoire
`state.seuils_sent` en empreintes) appelé par `collecte.py` juste avant `webhooks.run`, qui relaie les mêmes changements
(type `threshold`, documenté dans `doc/DONNEES.md`). Préférence `profiles.prefs.threshold_alerts` : aucune modification
de la base. Tests : `tests/test_seuils.py`.

## v0.84 – Jeu de test : la fiabilité d'Angor mesurée sur des fiches relues à la main (non publiée)

**Utilisateur.** La page **« Fiabilité mesurée »** (comptes validés) reçoit une rubrique **« Fiches relues à la main »** dès que
30 fiches ont été relues : part des fiches publiées à raison, part des fiches écartées à tort, bonne catégorie, bonne gravité
(surestimée, sous-estimée), bon pays, lieu juste, chacune avec sa marge d'erreur à 95 %, et des exemples d'écarts. Sans
relecture, rien ne s'affiche : la page ne change pas.

**Analyste (Stef).** `python tools/jeu_test.py tirer` produit un classeur Excel de 100 fiches variées (pays, langues, familles,
sources, gravités ; trois quarts publiées, un quart écartées), pré-rempli avec la réponse d'Angor et ses points douteux ; on
corrige, on marque « oui » dans « Relu », puis `python tools/jeu_test.py importer <classeur>`. Les titres étrangers ont leur
traduction ou un lien « traduire ». Une ligne non relue n'est jamais comptée.

**Développeur.** `veille/jeu_test.py` (tirage, contrôle, mesure), appelé par `collecte.py` : mesure recalculée à chaque
collecte, une ligne gardée par mois (`state.jeu_test`), recul de 5 points du tri sur les mêmes fiches signalé au journal et
sur la page. Jeu relu : `config/jeu_test.csv` (créé par l'import), compatible avec `tools/eval_ia.py --jeu` ; il ne sert
**jamais** à régler les mots-clés ni les consignes de l'IA. `fiabilite.js` : champ `jeu_test`. Plan qualité P0, ligne 6.
Tests : `tests/test_jeu_test.py`.

## v0.83 – Alertes et synthèse dans Teams, Slack ou un webhook (non publiée)

**Utilisateur.** « Mon compte » → **Teams, Slack, webhook** : coller l'adresse du webhook entrant de son canal.
- **Alertes** : chaque nouvel événement de gravité élevée ou critique près des sites, trajets et points d'intérêt enregistrés
  dans le compte, une seule fois, regroupés en un message court (distance, nom du site, lieu, heure, lien vers la carte).
  Critique seulement si c'est la gravité minimale choisie. Les détections isolées peu fiables ne déclenchent rien.
- **« Mon briefing »** dans le canal, au choix : jamais (par défaut), chaque matin ou chaque lundi.
- Un message de confirmation arrive au premier passage ; la page dit ensuite si le dernier envoi a réussi ou pourquoi il a
  échoué. Messages en français ou en anglais selon la langue du compte.
- L'adresse est un secret : elle ne s'affiche plus après l'enregistrement, et l'administrateur ne la voit pas.

**Développeur.** `veille/webhooks.py`, appelé par `collecte.py` après la synthèse par e-mail ; `brief_mail.rows` et
`brief_mail.heading` partagés par les deux canaux. Table `webhooks` : **exécuter `supabase/webhooks.sql`** (sans elle, la page
affiche « Pas encore activé » et le robot ne fait rien). Mémoire `state.webhooks` (empreintes seulement). Format du webhook
libre : `doc/DONNEES.md`, § 5. Plan qualité P0, ligne 3. Tests : `tests/test_webhooks.py`.

## v0.82 – Page « Fiabilité mesurée » : ce qu'Angor a vu venir, et ce qu'il a raté

**Utilisateur.** Nouvelle page **Fiabilité mesurée** (lien dans le sommaire de la page Méthode) : sur 60 jours, le
nombre de pré-alertes vérifiées, la part confirmée par les faits, les incidents graves non anticipés et les pré-alertes
non vérifiables (zones peu couvertes). Un tableau par chaîne de risque donne la précision, la détection et la compétence
face à une prévision naïve ; une chaîne n'est jugée qu'à partir de 8 pré-alertes vérifiées (« trop tôt pour conclure »
avant). Trois listes d'exemples récents, erreurs comprises : vu venir (avec la preuve), fausses alertes, non anticipés.
Le nombre de sources pénalisées ou renforcées par l'apprentissage est affiché. La page est **réservée aux comptes
validés** tant que Stef ne l'a pas relue ; la rendre publique se fait en ajoutant `fiabilite.js` à `PUBLIC` dans
`veille/vault.py`. Plan qualité P0, ligne 7 (les résultats du jeu de test de 100 fiches s'y ajouteront avec la ligne 6).

**Développeur.** `veille/fiabilite.py` (`payload`, `write` → `docs/data/fiabilite.js`, `VS_FIAB`), appelé par
`veille/chains.py` après la vérification des anticipations ; `collecte.py` passe `source_quality` au contexte des
chaînes. Page `docs/fiabilite.html` + `docs/fiabilite.js`, ajoutée aux pages traduites (`tools/i18n_build.py`).
Tests : `tests/test_fiabilite.py`.

## v0.81 – Palette Ctrl+K : tout retrouver au clavier

**Utilisateur.** **Ctrl+K** (Cmd+K sur Mac) ou **/** ouvre la recherche de partout. Vide, elle propose un accès rapide
(onglets, Travel buddy, mode fiable, thème, points chauds). En tapant, elle trouve désormais aussi les **onglets**, les
**actions**, les **crises en cours** et les **points chauds**, en plus des pays, sites, villes, événements et rapports.
Flèches haut et bas pour choisir, Entrée pour ouvrir, Échap pour fermer. Idée reprise de World Monitor (l'idée
seulement). Plan qualité P0, ligne 8.

**Développeur.** `docs/app.js` : `paletteTabs`, `PALETTE_ACTS`, `markSearch`, `openPalette` ; `runSearch` étendue.
Tests : `tests/test_palette.py`.

## v0.80 – Points chauds : quand plusieurs natures de signaux convergent

**Utilisateur.** Un pays devient un **point chaud** quand au moins 3 familles de signaux indépendantes s'y allument en
48 heures : incidents de sécurité, aléas naturels, santé, infrastructures, cyber, avis officiel aux voyageurs relevé,
chaîne de risque en pré-alerte. Un seul flux qui s'emballe (beaucoup d'articles sur une même manifestation) ne suffit
pas. On les voit :
- en tête de **« Mon briefing »** (vos pays suivis et ceux de vos sites d'abord) ; le résumé et le compteur de l'onglet
  en tiennent compte ;
- dans la **liste des pays** (pastille « point chaud ») ;
- dans la **fiche pays** : les familles allumées, chacune avec sa fiche la plus grave (cliquable), l'avis relevé ou la
  chaîne en cause.

Idée reprise de World Monitor (« convergence ») : l'idée seulement, aucun code (licence AGPL). Plan qualité P0, ligne 5.

**Développeur.** `veille/hotspots.py` (`compute`) appelé par `collecte.py` → `hotspots` dans data.js ; chaînes lues dans
`data/chains*.json` du passage précédent ; avis relevés lus dans `state.pulse_adv_changes`. `docs/app.js` : `HOT`,
`hotSection`, `hotChip`, rubrique du briefing. Tests : `tests/test_hotspots.py`.

## v0.79 – Synthèse programmée : « Mon briefing » par e-mail

**Utilisateur.** « Mon compte » → Préférences → **Synthèse par e-mail** : jamais (réglage par défaut), chaque matin ou
chaque lundi matin, entre 6 h et 8 h, heure de Paris.
- Mêmes rubriques que l'onglet « Mon briefing » : nouveautés près des sites, trajets et points d'intérêt **enregistrés dans
  le compte**, niveaux de risque et avis officiels qui ont bougé, événements graves dans les pays suivis. Chaque ligne
  ouvre la carte. Message en français ou en anglais selon la langue du compte.
- Aucun e-mail quotidien les jours sans nouveauté ; la synthèse du lundi part toujours. Lien d'arrêt dans chaque e-mail.
- La case « Recevoir le point quotidien », qui n'était reliée à aucun envoi, est retirée. Personne n'est inscrit d'office.

**Développeur.** `veille/brief_mail.py`, appelé par `collecte.py` avec les notifications ; préférence
`profiles.prefs.brief_email` (aucun SQL à exécuter) ; mémoire `state.brief_snapshots` (niveaux et avis, 10 jours) et
`state.brief_sent` (empreinte du compte, date). Secrets `SMTP_*` et `SUPABASE_SERVICE_KEY`, robot en ligne seulement.
Tests : `tests/test_brief_mail.py`. (v0.78 : veille des sources, PR n° 57.)

## v0.78 – Veille des sources : les sources muettes ou cassées signalées d'elles-mêmes (non publiée)

**Utilisateur.**
- **« État des sources »** s'ouvre sur une rubrique **« À réparer ou désactiver »** : les sources qui n'ont jamais réussi,
  celles en échec depuis 3 jours, celles qui répondent sans jamais rien produire, et celles devenues **muettes** (elles
  produisaient, et plus rien depuis 3 jours, ou depuis 3 fois leur rythme habituel pour une source qui ne produit que
  certains jours). Les indicateurs structurels jamais chargés (cas d'école : prix du PAM) y figurent aussi. Dans la
  liste complète, ces sources ont un point orange et leur état (« muette depuis 5 j »…).
- **Chaque lundi** (à partir de 7 h UTC), Stef reçoit sur les canaux des alertes la liste des sources à examiner ; rien
  n'est envoyé si tout va bien. La séance autonome suivante répare ou désactive chaque source signalée, avec un motif.

**Développeur.** Nouveau `veille/source_watch.py` (`track`, `assess`, `silent_after`, `indicators_health`, `apply`,
`weekly`, liste `QUIET_OK` des alertes saisonnières) ; `collecte.py` : suivi après chaque tentative, `sources_watch` et
`status[].watch` publiés dans data.js (sans l'historique des jours productifs, gardé dans `data/store.json`) ;
`docs/app.js` : rubrique `#sources-watch` d'`openHealth`, libellés `sw_*` (fr, en). Plan qualité P0, ligne 4.
Tests : `tests/test_source_watch.py`.

## v0.77 – Une note pays et sa tendance ; onglet Trafic retiré

**Utilisateur.**
- **Une seule note pays** : le niveau de 1 à 5 reste la note ; l'indice Pulse n'est plus affiché à part, il devient la
  **tendance** du risque : « ↗ en hausse », « → stable », « ↘ en baisse » (dans la liste des pays, la fiche pays, le brief
  de mission et le go/no-go). La fiche pays dit de combien le risque a bougé en 7 et 30 jours et pourquoi. Tri des
  pays : « Note » ou « Tendance (plus forte hausse) ». Le calque « Pulse » de la carte est retiré.
- **Onglet Trafic retiré** (aérien et maritime) : fenêtres vers des services tiers sans licence de données, peu utiles aux
  plateaux et aux PME. Les avis officiels aériens et maritimes (EASA, MARAD, ReCAAP) restent dans la fiche pays et le
  Travel buddy. Le robot ne télécharge plus l'instantané des avions.

**Développeur.** `docs/app.js` : `trendOf`, `riskTrendChip`, `trendSection` ; `veille/traffic.py` supprimé ; tests
`tests/test_note_tendance.py`.

## v0.76 – Travel buddy personnalisé : vos sites, ce qui arrive, et « Que faire ? »

**Utilisateur.**
- **« Que faire ? »** sur la fiche de tout événement de gravité élevée ou critique : le Travel buddy s'ouvre et répond par
  une conduite à tenir courte (maintenant, dans les 24 h, qui prévenir, quoi surveiller), en tenant compte des sites
  touchés. Sans IA, une conduite générale par type d'incident s'affiche, avec les sites concernés.
- Le Travel buddy connaît désormais **vos sites, trajets et points d'intérêt** dans le pays (incidents des 7 derniers
  jours autour de chacun), **ce qui est annoncé** (grèves, vigilances, prévisions datées) et les **avis aériens et
  maritimes** (EASA, MARAD…). Questions possibles : « Qu'est-ce qui est prévu cette semaine près de mes sites ? ».
- **Aucun nom de site ne part vers l'IA** : les sites sont envoyés sous des repères anonymes (SITE A, SITE B…) ; la
  correspondance avec vos vrais noms s'affiche seulement sous la réponse, sur votre écran.

**Développeur.** `docs/app.js` : `buddyPlaces`, `sitesIn`, `upcomingIn`, `focusText`, `wtdLocal`, `siteLegend`, `WTD` ;
intentions `upcoming` et `mysites`. `tools/buddy-worker.js` : consigne enrichie (recopie dans le Worker conseillée, pas
indispensable). Tests : `tests/test_buddy_contexte.py`.

## v0.75 – Pertinence et situations dans la liste des alertes

**Utilisateur.**
- **Situations** : les fiches d'un même événement en cours (même pays, même famille d'incidents, proches dans l'espace,
  à moins de 48 h l'une de l'autre et sur 72 h au plus) forment une seule ligne. La fiche la plus pertinente la
  représente ; « + N autres fiches de la même situation · lieux · sur X h » les déplie. Le compteur dit « 364 alertes
  · 84 situations ». Case « Situations » au-dessus de la liste pour revenir à la liste complète (choix gardé sur
  l'appareil). Les doublons stricts restent fusionnés par le robot ; les crises de plusieurs jours restent dans
  « En cours ».
- **Tri « Pertinence (mes sites) »** : d'abord ce qui touche vos sites, trajets et points d'intérêt, par tranche de
  distance (10, 25, 50 km, puis dans le rayon), puis la gravité, puis la date. C'est le tri par défaut dès qu'un site
  est enregistré ; le tri choisi est gardé sur l'appareil.

**Développeur.** `docs/app.js` : `SORTS`, `nearBand`, `situations` (union de proche en proche par pays et famille, familles
et distances de `veille/crises.py` plafonnées à 150 km), `alertItem`, `sitLine`. Tests : `tests/test_situations.py`
(le code de tri et de regroupement est exécuté par node).

## v0.74 – Mon briefing : ce qui a changé depuis votre dernière visite

**Utilisateur.** Nouvel onglet **« Mon briefing »**, en tête de l'espace Veille ; la carte s'ouvre dessus quand on
revient (sauf lien vers un autre onglet). Il montre, depuis la dernière visite sur cet appareil :
- les **nouveaux événements près des sites, trajets et points d'intérêt** (distance et site indiqués), les plus graves
  et les plus proches d'abord ;
- les **niveaux de risque et avis officiels qui ont bougé** dans les pays suivis (étoile de l'onglet Pays) et les pays
  des sites : niveau qui monte ou descend, avis nouveau, relevé, abaissé ou levé ;
- les **événements graves** (gravité élevée ou critique) dans ces pays.
On peut aussi regarder les 24 dernières heures ou les 7 derniers jours. « Tout marquer comme lu » repart de maintenant.
La dernière visite (date, niveaux et avis de chaque pays) est gardée sur l'appareil, rien n'est envoyé ; pendant une
visite, la référence ne bouge pas, même après un rechargement. Le compteur de l'onglet donne le nombre de nouveautés.

**Développeur.** `docs/app.js` : `briefSnapshot`, `briefData`, `renderBrief` (clé `vs-brief` en localStorage, copie
de session en sessionStorage, enregistrement sur `pagehide` et `visibilitychange`) ; un événement est « nouveau » d'après
`first_seen` (première collecte), sinon sa date. `?tab=brief` ouvre l'onglet.

## v0.73 – Les hausses attendues apprennent des bilans

**Utilisateur.** La hausse d'appels annoncée par une pré-alerte n'était apprise que sur les dossiers clos. Elle apprend
désormais aussi des **bilans automatiques** (onglet Bilan) : après chaque pré-alerte dont l'événement a bien eu lieu, la
hausse réellement mesurée sur chaque plateau rejoint les dossiers de la même famille. Dès 3 cas (dossiers et bilans
confondus), la médiane remplace la hausse paramétrée. Une fausse alerte n'apprend rien sur la hausse (elle compte dans le
taux de réussite), un scénario « baisse de nos moyens » non plus. Back-office → Faisceaux : « Ce que vos dossiers et vos
bilans ont appris » montre, par famille et par plateau, le nombre de dossiers, le nombre de bilans et la hausse médiane.

**Développeur.** `docs/coordination-anticipation.js` : `mergeLearned`, `measuredSamples` (mesures plafonnées entre
−50 % et +500 %), appelés par la page, le back-office et `tools/anticipation_eval.js` (le robot lui passe `measured`, les
signaux d'anticipation de 90 jours). Aucune table ni fonction SQL nouvelle. Tests : `tests/test_hausses_mesurees.py`.

## v0.72 – Prix du PAM : requêtes pays par pays

**Utilisateur.** Les prix des marchés du PAM ne s'étaient jamais chargés : même par pages de 250 lignes, la requête
mondiale fait tomber le serveur d'HDX (« 500 Internal Server Error »). Le robot interroge désormais les 80 pays suivis
par le PAM un par un (4 à la fois, 5 minutes au plus, une fois par semaine) ; un pays qui ne répond pas n'empêche plus
les autres et le journal le nomme. Outil d'essai immédiat : `python -X utf8 tools/test_pam.py`.

**Développeur.** `veille/indicators.py` : `WFP_COUNTRIES`, `_hapi_pages` (repli sur page plus petite en cas de 5xx),
`_wfp` par pays avec `location_code`, toutes catégories d'un coup puis tri par `commodity_category`.

## v0.71 – Pondération apprise des sources : recoupements et démentis

**Utilisateur.**
- Chaque source de presse a désormais un **historique mesuré automatiquement**, sans attendre les décisions de
  l'analyste : sur ses fiches de 3 à 60 jours, la part recoupée par d'autres sources indépendantes et la part
  contredite (démenti publié, séisme ou cyclone sans mesure officielle, fausse alerte signalée).
- À partir de 15 fiches, cet historique fixe son **poids dans la note de risque des pays** : contredite 30 % du temps ou
  plus → poids 0,5 et lettre de fiabilité abaissée d'un cran ; 15 % ou plus → 0,75 ; recoupée au moins une fois sur deux
  et presque jamais contredite (20 fiches ou plus) → 1,15 et lettre relevée d'un cran (jamais jusqu'à « A »). Être seule à
  rapporter un fait (presse locale) n'est pas pénalisé. Une fiche pèse le poids de sa meilleure source ; les sources
  officielles et les fiches validées par l'analyste gardent un poids de 1. L'avis de l'analyste prime sur la lettre.
- « État des sources » → « Qualité mesurée des sources » montre, source par source : fiches, % recoupées, % contredites,
  décisions de l'analyste et poids.

**Développeur.** `veille/quality.py` : `learn_auto`, `weight_for`, `source_weight`, `merge_tables` ; champ
`source_weight` sur les fiches (absent quand il vaut 1) ; `veille/risk.py` le multiplie dans la note. Tests :
`tests/test_poids_sources.py`.

## v0.70 – Bilan des anticipations, étape 2 : annoncé → arrivé → impact mesuré, onglet « Bilan »

**Utilisateur.**
- **Angor Coordination, nouvel onglet « Bilan »** : pour chaque pré-alerte des 60 derniers jours, ce qui était
  annoncé (période, hausse attendue par plateau), ce qui est arrivé (événement constaté par nos sources, avec les titres
  en preuve ; les vigilances ne comptent pas), l'impact mesuré sur chaque plateau (pic d'appels reçus comparé aux mêmes
  heures des trois semaines précédentes ; creux de capacité pour une baisse de nos moyens), l'avance (heures entre le
  signal et le pic) et le retour des plateaux (boutons de l'e-mail). En tête : part des événements constatés, part des
  impacts confirmés, avance médiane, taux de réponse des plateaux ; puis les mêmes chiffres par faisceau et par plateau.
- Le robot fait ce bilan **seul**, sans attendre qu'un plateau appelle : 6 h après la fin de la période (le temps que
  les KPI soient importés), ou au plus tard 7 jours après si les KPI manquent. L'impact est « confirmé » quand la hausse
  mesurée atteint la moitié de la hausse annoncée et au moins 10 % ; « hausse faible » dès 5 %.
- Conseils aux voyageurs américains : « Saba and Sint Eustatius » n'apparaît plus comme pays non reconnu.
- **Bulletins de l'OMS** : un bulletin qui cite plusieurs pays (« Ebola disease - Democratic Republic of the Congo,
  Kenya and Nigeria ») était ignoré en entier ; il donne maintenant un événement par pays (tolère aussi « the »,
  l'apostrophe typographique, « (update) »). Seuls les bulletins « Multi-country » restent sans pays.

**Développeur.** `veille/coordination_bilan.py` (appelé par `veille/coordination.py` pour chaque organisation en
anticipation automatique) écrit `evidence.outcome` dans `ops_signals` (`verdict`, `facts`, `desks`, `lead_h`), au plus
10 signaux par collecte ; KPI lus en 4 tranches courtes (limite de 1 000 lignes de Supabase). Les signaux gardent
désormais `evidence.until` et `evidence.window_h`. Aucune table nouvelle : pas de SQL à relancer.
`veille/connectors/who_don.py` : `countries_in` (tests `tests/test_oms_pays.py`). `Base.patch` ; onglet `bilan` dans `docs/coordination.js` ; tests `tests/test_coordination_bilan.py`.

## v0.69 – Prix du PAM : téléchargement plus robuste

**Utilisateur.** Depuis le 11/12, les prix des marchés du PAM (alimentation, carburant) ne se mettaient plus à jour :
le serveur d'HDX répondait « 500 Internal Server Error » à nos requêtes de 10 000 lignes. Les indicateurs « flambée
des prix » restaient figés sur les dernières valeurs connues. Ils se remettent à jour.

**Développeur.** `veille/indicators.py` : pages de 2 000 lignes (`HAPI_PAGE`) ; sur une erreur 5xx, même position
avec une page deux fois plus petite, jusqu'à `HAPI_MIN_PAGE` (250) ; budget 240 s. Après un échec, la source n'est
plus réinterrogée avant `RETRY_HOURS` (6 h) — clé `failed` du cache — et le journal précise que les valeurs
précédentes sont conservées. Test : `tests/test_prix_pam.py`.

## v0.68 – Bilan des anticipations, étape 1 : une vérification automatique digne de confiance

**Utilisateur.** Le robot confronte déjà chaque prévision de risque aux incidents réellement constatés (page « Risques à
venir », bilan et synthèse du lundi). Sur 60 jours au 14/12 : 120 pré-alertes confirmées sur 941, et 5 000 « incidents
manqués ». L'examen montre deux biais, corrigés :
- 218 fermetures de route de Bison Futé (catégorie « infrastructure ») confirmaient à tort les pré-alertes de grève et
  comptaient comme incidents manqués des chaînes grève et transport : un événement de trafic routier ne compte plus que
  si son titre parle bien du risque (grève, blocage…) ;
- un incident « manqué » doit désormais être de gravité élevée ou critique : un fait divers modéré n'est pas une crise
  que la chaîne aurait dû voir. Sans ce filtre, la détection paraissait nulle et les seuils baissaient à tort.
Les chiffres du bilan vont donc changer à la prochaine collecte (prévisions des 25 derniers jours revérifiées, manques
recalculés) : ils seront plus bas pour certaines chaînes, mais justes.

**Développeur.** `veille/foresight_verif.py` : `ROUTINE`, `MISS_MIN_SEV` (réglable par chaîne : `manques_gravite`),
`migrate` (version du registre) ; tests dans `tests/test_foresight_verif.py`.

## v0.67 – Navigation plus directe : panneau repliable, clic pays dans le Foresight, Travel buddy en bulle, « Mes analyses » et points d'intérêt

**Utilisateur.**
- **Barre de gauche** : un second clic sur l'espace ouvert (Veille, Pays, Mes analyses, Anticipation, Trafic,
  Prestataires) replie le panneau et rend toute la largeur à la carte ; un clic le rouvre. Sur téléphone, toucher à
  nouveau l'espace ouvert ramène à la carte.
- **Foresight** : un clic sur n'importe quel pays de la carte ouvre le Foresight de ce pays, même hors de la région
  affichée (en vue « subdivisions », la vue est gardée).
- **Travel buddy** : il quitte l'onglet « Mes sites » et devient une bulle de discussion en bas à droite de la carte,
  disponible depuis tous les espaces (fenêtre plein écran sur téléphone, touche Échap pour fermer).
- **« Mes sites » devient « Mes analyses »** (« My Analytics ») avec les **points d'intérêt** : un marqueur avec un rayon,
  les types de risques suivis (cases à cocher par groupe ; rien coché = tout) et une gravité minimale. Seules les alertes
  correspondantes sont signalées autour d'un point d'intérêt ; un site continue de suivre tous les risques. Même règle
  dans les alertes du robot (Telegram, e-mail).

**Développeur.** `docs/app.js` (`setCollapsed`, `countryAtPoint` passé au Foresight par le pont `countryAt`,
`toggleBuddy`, `siteFollows`, `poiForm`), `docs/foresight.js` (`onMapClick`, `selectCountry`), `docs/index.html`,
`docs/app.css` ; `collecte.site_alerts` et `notify._nearest_site` (filtre des points d'intérêt) ; tests
`tests/test_ux_navigation.py`.

## v0.66 – Pré-alertes par e-mail aux plateaux, avec retour en un clic

**Utilisateur.**
- Angor Coordination, back-office → Organisation → « Anticipation automatique » : le groupe Telegram est remplacé par
  des **listes de diffusion e-mail**, une générale (toutes les pré-alertes) et une par plateau (seulement les pré-alertes
  qui le touchent). Les destinataires sont en copie cachée.
- Chaque e-mail porte trois boutons : « Utile, on a agi », « Déjà su », « Pas pertinent ». Ils ouvrent la page
  `retour.html`, sans connexion, où la personne confirme et indique l'impact constaté (aucun, faible, moyen, fort), avec
  un commentaire facultatif. Le retour est enregistré par plateau, jamais par personne, et peut être corrigé 30 jours.
  Ces retours sont la matière du futur bilan des anticipations (ce qui a été anticipé, ce qui est arrivé, avec quel
  impact).
- Les alertes de sites par e-mail utilisent aussi l'expéditeur `SMTP_FROM` quand il est renseigné.

**Développeur.** `supabase/coordination.sql` : table `ops_signal_feedback` (empreinte du jeton seulement, sécurité par
ligne) et fonctions `ops_feedback_view`, `ops_feedback_answer` (à relancer dans Supabase) ; `veille/coordination.py`
(`mailing_lists`, `email_content`, `send_email`, `notify_lists`) ; `docs/retour.html`, `docs/retour.js` ;
`docs/coordination-admin.js` ; `tools/workflows/collecte.yml` transmet `SMTP_FROM` ; tests
`tests/test_coordination_emails.py`.

## v0.65 – Correctifs du 14/12 : déploiement, sources bloquées, crédits

**Utilisateur.**
- Le site se met à jour à chaque collecte, même quand GitHub tarde à rendre visible l'archive du site : second essai
  automatique du déploiement (modèle `tools/workflows/collecte.yml`, à recopier par Stef). 29 collectes sur 7 jours
  avaient échoué pour cette seule raison.
- Six sources qui ne répondaient jamais aux machines de GitHub sont désactivées, avec leur motif : Smartraveller,
  NGA ASAM, ACSC (Australie), CDC de Taïwan (2 flux), JTWC (robots.txt). Les autres sources de ces familles
  continuent (FCDO, Département d'État, ReCAAP, autres CERT, GDACS, NHC…).
- Mentions légales : 10 crédits de sources ajoutés (GeoNet, BMKG, INMET, HKCERT, CIDRAP, PAM, HCR, NCSC, Centre canadien
  pour la cybersécurité, EASA).

**Développeur.** Le journal donne le message d'erreur complet des indicateurs PAM et HCR ; `tests/test_workflow_deploiement.py`
vérifie que le modèle du robot reste identique au robot en place hors déploiement.

## v0.64 – Piraterie et attaques de navires : nouvelle chaîne de risque mondiale, 29 ports et détroits (séance autonome du 14/12/2026, 12 h)

**Utilisateur.**
- **Risques à venir, zone Monde : nouvelle famille « Maritime (piraterie, navires) »** (filtre Famille) et nouvelle
  chaîne **« Piraterie, attaques de navires → escales, routes maritimes »**, évaluée à 29 grands ports et détroits
  (Bab-el-Mandeb, Hodeïda, Aden, Djibouti, côte somalienne, Mombasa, Suez, Ormuz, Fujaïrah, Lagos, delta du Niger,
  Cotonou, Abidjan, Douala, São Tomé, Singapour, Malacca, Belawan, mer de Sulu, Chittagong, Vũng Tàu, Callao,
  Guayaquil, Santos, Port-au-Prince, baie de Campeche, Odessa, Novorossiisk). Elle s'allume quand des navires ont déjà
  été visés à moins de 300 km dans les 30 derniers jours (abordages, vols à bord, enlèvements d'équipages, attaques de
  drones ou de missiles : bulletins de la NGA et presse) **et** qu'un avis officiel de sûreté maritime vise les eaux
  du pays (MARAD, ReCAAP) ou que les incidents s'accélèrent. Un incident isolé, ou un flux régulier sans avis ni
  accélération, ne la déclenche pas. Elle est vérifiée après coup : un nouvel incident contre un navire à moins de
  300 km (en 20 langues, de l'arabe au somali) la confirme ; une attaque à terre, un camion-citerne qui explose ou des
  « pirates informatiques » ne la confirment pas.

**Développeur.** `config/foresight/chains/securite/menace_maritime.json` (famille `maritime`, points `port`) ;
`config/foresight/chains/securite/points_maritimes.json` (29 points ; les fichiers `points_*` ne sont plus lus comme
des chaînes) ; `veille/chains_securite.py` (`MARITIME_WORDS`, `MARITIME_EXCLUDE`, `_maritime_grid`, variables
`maritime_30j`, `maritime_7j`, `maritime_anomalie`) ; `veille/chains.py` (`SECURITY`) ; `docs/risques.js` (famille),
`tools/i18n_en.json`, `docs/data/i18n_en.js` ; tests `tests/test_menace_maritime.py`, `tests/test_foresight_verif.py`
(12 chaînes sécurité).

## v0.63 – Vie chère → manifestations, émeutes : nouvelle chaîne de risque mondiale ; bulletins épidémiques du NCDC (Nigeria) (séance autonome du 14/12/2026)

**Utilisateur.**
- **Risques à venir, zone Monde : nouvelle famille « Économie (vie chère) »** (filtre Famille) et nouvelle chaîne
  **« Vie chère → manifestations, émeutes »**, à l'échelle du pays (point à la capitale) : elle s'allume quand les prix
  des céréales ou des carburants flambent (relevés du Programme alimentaire mondial sur les marchés, sur 12 mois ou
  sur 3 mois, par exemple après la fin d'une subvention) **et** que la colère sociale est déjà visible dans le pays
  (troubles civils en hausse ou nombreux, grève annoncée). Ni les prix seuls ni les troubles seuls ne la déclenchent.
  Comme les autres chaînes, elle est vérifiée après coup : une manifestation ou une émeute du pays qui parle de prix,
  de vie chère, de carburant, de taxes ou de subventions (en 20 langues, de l'arabe au swahili) la confirme ; un heurt
  électoral ne la confirme pas. Source des prix citée sous la carte (PAM, via HDX HAPI, CC BY-IGO).
- **Carte et Fil : bulletins épidémiques officiels du Nigeria** (NCDC, Nigeria Centre for Disease Control : fièvre de
  Lassa, choléra, mpox, diphtérie…), lus sur son canal Telegram public, cotés A (autorité sanitaire). Les messages de
  prévention (« symptômes du choléra », « Ebola : les faits »), le formulaire de santé des voyageurs et les
  recrutements sont écartés : ils ne deviennent pas de faux incidents.

**Développeur.** `config/foresight/chains/securite/vie_chere_troubles.json` (famille `economie`) ;
`veille/chains_securite.py` (`COST_WORDS`, `COST_EXCLUDE`, `_prices`, variables `prix_alim_12m`, `prix_alim_3m`,
`prix_carbu_12m`, `prix_carbu_3m`, `troubles_pays_7j`, `troubles_pays_anomalie` ; `series(..., indicators=)`) ;
`veille/chains.py` (`SECURITY`) ; `collecte.py` (contexte `indicators` des chaînes) ; `veille/chains_monde.py`
(attribution `prix`) ; `docs/risques.js` (famille, crédit), `tools/i18n_en.json`, `docs/data/i18n_en.js` ;
`veille/connectors/telegram.py` (options `keep` et `drop` par canal) ; `config/sources.json` (canal `ncdcgov`) ;
tests `tests/test_vie_chere.py`, `tests/test_ncdc_telegram.py`, `tests/test_foresight_verif.py` (11 chaînes sécurité).

## v0.62 – Épidémies dans le monde : presse spécialisée CIDRAP et vérification santé en 20 langues (séance autonome du 10/12/2026)

**Utilisateur.**
- **Carte et Fil : nouvelles fiches santé** tirées de 4 flux du CIDRAP (centre de recherche sur les maladies
  infectieuses de l'université du Minnesota) : fièvres hémorragiques (Ebola, Marburg, Lassa…), choléra, dengue et
  mpox, partout dans le monde (surtout Afrique, Asie, Amérique latine). Les articles de recherche, de vaccin, de
  politique de santé et les annonces de fin d'épidémie sont écartés : seuls les foyers et les hausses de cas restent.
  Cotation B (presse spécialisée de référence).
- **Risques à venir, chaîne « Épidémie → santé, voyageurs »** : la vérification après coup reconnaît désormais une
  épidémie signalée par la presse locale en 20 langues (swahili, haoussa, amharique, arabe, persan, ourdou, hindi,
  bengali, chinois, japonais, coréen, vietnamien, thaï, indonésien, turc, russe, espagnol, portugais, français,
  anglais), même quand le tri ne l'a pas classée « santé » ; « outbreak of violence », la grippe aviaire des volailles
  ou une épidémie « déclarée terminée » ne la confirment pas.

**Développeur.** `config/sources.json` (`cidrap_vhf`, `cidrap_cholera`, `cidrap_dengue`, `cidrap_mpox`, connecteur
`rss`), option `drop` du connecteur `rss` (`veille/connectors/rss.py`), bloc `verification` de
`config/foresight/chains/securite/epidemie_deplacements.json` (`mots`, `mots_exclus`), traductions
(`tools/risk_workbook_en.json`) ; tests `tests/test_cidrap_sante.py`. Numéro de version : 0.62, après la v0.61 de
main (GeoNet et BMKG).

## v0.61 – Séismes et volcans d'Asie-Pacifique : GeoNet (Nouvelle-Zélande) et BMKG (Indonésie) (séance autonome du 09/12/2026)

D'abord numérotée v0.54 ; renumérotée v0.61 le 12/12 après les fusions dans `main` (v0.57 à v0.60 : PAM, JTWC, HCR, pannes d'électricité).

**Utilisateur.**
- **Carte : niveaux d'alerte volcanique officiels de la Nouvelle-Zélande** (GeoNet) : un volcan au niveau 2 ou plus
  (agitation modérée à forte, éruption) apparaît avec son niveau, l'activité, les dangers et le code couleur aviation.
  La fiche est datée du jour où le volcan est passé à ce niveau.
- **Carte : séismes ressentis en Nouvelle-Zélande (intensité 5 ou plus) et en Indonésie (BMKG)**, avec l'intensité
  ressentie par localité (« III - IV Garut, II Tasikmalaya ») et, pour l'Indonésie, le potentiel de tsunami annoncé
  par BMKG. Un séisme déjà signalé par l'USGS ou l'EMSC n'apparaît qu'une fois, avec une source officielle de plus.
- Les séismes modérés (magnitude 3 à 4) ressentis en Indonésie, que l'USGS et l'EMSC ne publient pas, ne sont plus
  marqués « non confirmé par les capteurs » quand la presse en parle : l'article est rattaché à la fiche BMKG.

**Développeur.** `veille/connectors/geonet.py`, `veille/connectors/bmkg.py` (registre), `config/sources.json`
(`geonet`, `bmkg`, cotation A), `veille/quality.py` et `veille/corroborate.py` (capteurs officiels),
`tools/risk_workbook_en.json` (licences) ; tests `tests/test_geophysique_asie_pacifique.py` ; `doc/CONNECTEURS.md`.
Crédits à ajouter dans `config/legal.json` (texte dans la pull request).

## v0.60 – Pannes d'électricité : chaîne de risque mondiale et délestages reconnus dans la presse (séance autonome du 08/12/2026)

Numérotée après la v0.59 (PR n° 39, HCR, fusionnée le 12/12).

**Utilisateur.**
- **Risques à venir, zone Monde : nouvelle famille « Infrastructures (électricité) »** (filtre Famille) et nouvelle
  chaîne **« Pannes d'électricité → entreprises, transports, santé »**, à l'échelle du pays (point à la capitale) :
  à surveiller dès 2 jours de panne de courant dans le mois, pré-alerte puis alerte quand les pannes se répètent
  (délestages : Afrique du Sud, Nigeria, Pakistan, Cuba, Équateur, Liban…) ; une panne isolée ne déclenche rien.
  Une grande panne nationale récente donne au plus une pré-alerte (rétablissement par étapes, rechutes).
  Comme les autres chaînes, elle est vérifiée après coup : une nouvelle panne de courant constatée dans le pays la
  confirme ; un déraillement, un effondrement ou un « black-out médiatique » ne le peuvent pas.
- **Fil et carte** : les articles sur les délestages et coupures de courant hors d'Europe sont mieux reconnus et
  classés « Infrastructure » (« load shedding », « brownout », « power cut », « grid collapse », « cortes de luz »,
  « falta de energia », « délestage électrique », ourdou, bengali, indonésien, arabe « انقطاع التيار »).
  « Itinéraire de délestage » (circulation) n'est pas une panne.

**Développeur.** `config/foresight/chains/securite/panne_electrique.json` ; `veille/chains_securite.py`
(`POWER_WORDS`, `POWER_EXCLUDE`, `NATIONWIDE_WORDS`, `_power_by_country`, variables `panne_elec_7j`,
`panne_elec_30j`, `panne_elec_nationale_7j`) ; `veille/chains.py` (`SECURITY`) ; `veille/foresight_verif.py`
(réglage `"mots_requis": true` : catégorie ET mot) ; `veille/press.py` (mots `infrastructure`) ; `docs/risques.js`
(famille), `tools/i18n_en.json` et `docs/data/i18n_en.js` ; tests `tests/test_pannes_electricite.py` (42 tests),
`tests/test_foresight_verif.py` (10 chaînes sécurité).

## v0.59 – Réfugiés et demandeurs d'asile par pays : statistiques du HCR (séance autonome du 11/12/2026, 12 h)

Numéro choisi après les PR de séance encore ouvertes (v0.51 à v0.56) et les versions fusionnées v0.57 et v0.58 ; à
renuméroter si l'ordre de fusion change.

**Utilisateur.**
- **Tendances de risques, fiche d'un pays → Indicateurs structurels** : deux lignes nouvelles, **Réfugiés accueillis**
  et **Réfugiés partis du pays** (réfugiés, demandeurs d'asile et autres personnes ayant besoin d'une protection
  internationale), avec l'évolution sur un an et l'année (ou le semestre) de référence. Source : HCR, via HDX HAPI
  (OCHA), licence CC BY 4.0. Tous les pays du monde.
- Deux **signaux structurels** nouveaux, aussi listés dans « Signaux structurels dans la région » : **Afflux de
  réfugiés** (pays d'accueil) et **Départs de réfugiés en hausse** (pays d'origine), dès 50 000 personnes et +25 % en
  un an (par exemple le Tchad et les pays voisins du Soudan).

**Développeur.** `veille/indicators.py` (`parse_unhcr`, `_unhcr`, clé `unhcr` du cache, relue tous les 30 jours, signaux
`refugee_influx` et `refugee_outflow`) ; `docs/foresight.js` (lignes, signaux et mention de source, français et anglais) ;
`config/foresight/sources.json` (fiche `unhcr` complétée, licence) et `config/foresight/method.json` (indicateur
« Réfugiés et demandeurs d'asile » passé en `auto: ind`) ; tests `tests/test_refugies_hcr.py`, ajustement de
`tests/test_indicators.py` et `tests/test_prix_pam.py` (le volet HCR s'ajoute au journal hors ligne).

## v0.58 – Cyclones d'Asie, de l'océan Indien et du Pacifique Sud : avis du JTWC (séance autonome du 10/12/2026)

**Utilisateur.**
- **Nouvelle source mondiale : les avis de cyclones du Joint Typhoon Warning Center** (JTWC, domaine public) pour les
  bassins que la NOAA ne couvre pas : typhons du Pacifique Nord-Ouest (Philippines, Taïwan, Chine, Japon, Vietnam,
  Micronésie), cyclones du golfe du Bengale et de la mer d'Arabie (Inde, Bangladesh, Birmanie, Oman, Pakistan) et de
  l'hémisphère Sud (Madagascar, Mozambique, Maurice, La Réunion, Australie, Fidji, Vanuatu, Nouvelle-Calédonie).
  Une fiche par cyclone, à la position de son centre, mise à jour toutes les 6 heures, avec le vent maximal et le
  déplacement ; gravité « élevée » dès le stade de typhon (64 kt), « critique » à partir de 96 kt. Cotation A.
  Jusqu'ici, ces cyclones n'apparaissaient que par les alertes GDACS.
- **Risques à venir, zone Monde** : ces fiches confirment ou infirment la chaîne « Tempête » en Asie, dans l'océan Indien
  et dans le Pacifique Sud ; un article de presse sur un typhon est désormais recoupé par une source officielle.

**Développeur.** `veille/connectors/jtwc.py` (flux RSS puis texte de chaque avis, `robots=True`), source `jtwc` dans
`config/sources.json`, « JTWC » dans `quality.OFFICIAL`, `quality.SENSORS`, `corroborate.SENSORS` et dans la liste des
sources en anglais de `docs/app.js` (traduction automatique des titres) ; traductions `tools/risk_workbook_en.json` ;
tests `tests/test_jtwc.py`.

## v0.57 – Prix alimentaires et carburants dans le monde : marchés du PAM (séance autonome du 11/12/2026)

Numéro choisi après les PR de séance encore ouvertes (v0.51 à v0.56 ; v0.50 est fusionnée) ; à renuméroter si l'ordre de fusion change.

**Utilisateur.**
- **Tendances de risques, fiche d'un pays → Indicateurs structurels** : deux lignes nouvelles, **Prix céréales, 12 / 3
  mois** et **Prix carburants, 12 / 3 mois** : évolution médiane des prix de détail sur les marchés suivis par le
  Programme alimentaire mondial (PAM), sur 12 mois et sur 3 mois, avec le mois des derniers relevés. Environ 90 pays,
  surtout en Afrique, au Moyen-Orient, en Asie et en Amérique latine, là où les indicateurs du FMI sont les moins
  parlants pour le quotidien.
- Deux **signaux structurels** nouveaux : « Flambée des prix alimentaires » et « Flambée des prix des carburants »
  (médiane en hausse d'au moins 30 % sur 12 mois ou 20 % sur 3 mois). Ils apparaissent aussi dans la liste « Signaux
  structurels dans la région ». Source citée sous le tableau ; la méthode publique les range dans « Vie chère et
  pouvoir d'achat » et « Insécurité alimentaire ».

**Développeur.** `veille/indicators.py` (`parse_wfp`, `_wfp`, `hapi_app_id`, volets `food` et `fuel`, rafraîchissement
hebdomadaire, signaux `food_prices` et `fuel_prices`, `app_identifier` repris de `config/early_warning.json` ou de la
variable `HDX_HAPI_APP_IDENTIFIER`), `config/foresight/sources.json` (`wfp_food_prices`, cotation A),
`config/foresight/method.json` (indicateur automatique dans `cost_of_living` et `food_insecurity`), `docs/foresight.js`
(lignes, signaux et source, français et anglais) ; tests `tests/test_prix_pam.py`, `tests/test_indicators.py` (un
message de journal de plus hors ligne).

## v0.53 – Brésil : avis météo officiels orange et rouge de l'INMET (séance autonome du 09/12/2026)

**Utilisateur.**
- **Carte, Brésil : vigilances météo officielles** de l'INMET (Instituto Nacional de Meteorologia), service
  météorologique national, comme Meteoalarm pour l'Europe et NWS pour les États-Unis : avis **orange** (« Perigo ») et
  **rouge** (« Grande Perigo ») de pluies intenses, cumul de pluie, orages violents, vent violent, vague de chaleur,
  chute des températures ; houle, vents côtiers, gelées et air très sec seulement au rouge. Les avis jaunes (« Perigo
  Potencial ») restent hors carte. Une fiche par avis, en français (« Vigilance rouge orages violents – Brésil (Rio
  Grande do Sul) »), placée au centre de la zone d'alerte, avec la fin de validité en heure de Brasília ; cotée A.
- Premier service météo officiel d'Amérique latine sur la carte. Comme les autres vigilances, un avis INMET **annonce**
  un phénomène : il ne sert jamais de preuve pour confirmer une prévision de « Risques à venir », et un article de presse
  n'y est jamais fusionné (les dégâts constatés restent une fiche à part).

**Développeur.** `veille/connectors/inmet.py` (flux RSS `apiprevmet3.inmet.gov.br/avisos/rss`, avis CAP lu pour le
polygone, au plus 20 par collecte, repli sur l'État reconnu dans les noms de zones puis sur le centre du pays),
`config/sources.json` (`inmet`), `dedupe.WARNINGS`, `SAME_SOURCE_OK`, `PRIORITY`, `quality.OFFICIAL` et `SENSORS`,
`foresight_verif.WARNINGS`, `docs/coordination-anticipation.js` (`WARNING_SOURCES`), `tools/risk_workbook_en.json` ;
tests `tests/test_inmet.py`.

## v0.51 – Santé, monde : veille épidémique et avis aux voyageurs du CDC de Taïwan (séance autonome du 08/12/2026)

Numérotée après la v0.50 (PR n° 31). Fusionnée après les v0.57 et v0.58 : `__version__` reste celle de `main`.

**Utilisateur.**
- **Carte, catégorie Santé : nouvelle source mondiale, le CDC de Taïwan.** Ses messages de veille internationale
  (environ 2 à 3 par jour, par exemple dengue au Brésil, choléra en Afrique de l'Ouest, grippe aviaire au Cambodge…) apparaissent
  au centre de chaque pays cité, en anglais (« Cholera – Ethiopia (Taiwan CDC epidemic information) »), cotés A.
- **Fil : avis sanitaires aux voyageurs** émis ou levés depuis 14 jours (niveau 1 « Watch », 2 « Alert »,
  3 « Warning – éviter les voyages non essentiels »), par pays et par maladie. Ils remplacent en partie les avis du CDC
  américain, désactivés le 02/12.
- **Moins d'épidémies fusionnées à tort** : deux fiches santé d'un même pays ne sont plus regroupées si elles parlent
  de maladies différentes (« choléra au Soudan » et « dengue au Soudan » restent deux fiches).
- Les alertes de l'OPS / PAHO et d'Africa CDC sont désormais cotées A (autorités sanitaires), comme celles de l'OMS.
- **Risques à venir, chaîne « Épidémie → santé, voyageurs »** : davantage de pays couverts, en particulier en Asie ;
  ces incidents peuvent aussi confirmer ou infirmer la chaîne après coup.

**Développeur.** `veille/connectors/tw_cdc.py` (modes `epidemic` et `travel`), `config/sources.json`
(`tw_cdc_epidemic`, `tw_cdc_travel`), `veille/dedupe.py` (`DISEASES`, `diseases`, `_same_disease`),
`veille/quality.py` (`OFFICIAL`), `tools/risk_workbook_en.json` ; tests `tests/test_tw_cdc.py` ;
`doc/CONNECTEURS.md`, `doc/TESTS.md`, `doc/FORESIGHT_APPRENTISSAGE.md`, `doc/A_FAIRE_CLAUDE.md`.

## v0.50 – Vérification des chaînes France et cyclones du Pacifique central (séance autonome du 07/12/2026)

**Utilisateur.**
- **Risques à venir, zone France** : la ligne « Fiabilité sur 60 jours » des 6 chaînes France (aéroports, canicule,
  crue, feux, tempête, verglas) devient plus juste. Une prévision n'est plus confirmée par un titre sans rapport
  (« delays » d'un procès, l'avion Rafale, une épidémie de gale, « arrivé en trombe », « Blanche-Neige », « standard
  inondé de messages »). Elle peut l'être par la presse des pays voisins quand l'incident touche Strasbourg, Bâle-Mulhouse,
  Nice, Biarritz ou Lille (allemand, espagnol, basque, italien, néerlandais). Les seuils appris évolueront en conséquence.
- **Carte** : les cyclones du **Pacifique central** (Hawaï, Kiribati, atolls ; bulletins du Central Pacific Hurricane
  Center de la NOAA) arrivent sur la carte comme ceux de l'Atlantique et du Pacifique Est, un cyclone = une fiche,
  cotée A, sous le nom « NOAA NHC ».

**Développeur.** Blocs `verification` de `config/foresight/chains/{aeroport_voyage,canicule_sante,crue_habitation,
feu_habitation,tempete_habitation,verglas_auto}.json` (23 à 37 mots, `mots_exclus`) ; source `nhc_cpac`
(`official_rss`) dans `config/sources.json` ; `tests/test_verification_france.py` ; `doc/CONNECTEURS.md`,
`doc/FORESIGHT_APPRENTISSAGE.md`, `doc/TESTS.md`.

## v0.49 – Cyber hors d'Europe : CERT australien et hongkongais, chaîne de risque cyber (séance autonome du 07/12/2026)

**Utilisateur.**
- **Fil cyber : deux CERT d'Asie-Pacifique** : les alertes du centre australien de cybersécurité (ASD's ACSC) et, parmi
  les bulletins du HKCERT (Hong Kong), ceux qui signalent une faille exploitée, un « zero-day » ou un rançongiciel.
  Le Fil cyber couvre désormais 8 CERT, dont 4 hors d'Europe (Japon, Canada, Australie, Hong Kong).
- **Risques à venir, zone Monde : nouvelle famille « Cyber »** (filtre Famille) et nouvelle chaîne **« Campagne cyber →
  entreprises, services publics »**, à l'échelle du pays : alerte quand les cyberattaques signalées dans un pays
  augmentent nettement (au moins 1 à 3 sur 7 jours et un rythme 1,5 à 3 fois l'habituel) ; pré-alerte au plus quand un
  CERT national lance une alerte dans un pays déjà touché le mois précédent. Comme les autres chaînes, elle est
  vérifiée après coup : une cyberattaque constatée dans le pays (presse en 15 langues) la confirme ; une alerte de CERT
  ne le peut pas (pas de raisonnement circulaire).

**Développeur.** `config/sources.json` (`acsc_alerts`, `hkcert_bulletins`, connecteur `rss` en mode Fil),
`config/foresight/chains/securite/cyber_campagne.json`, `veille/chains_securite.py` (variables `cyber_pays_7j`,
`cyber_pays_30j`, `cyber_anomalie`, `alerte_cert_7j` ; `series(…, news=)`), `veille/chains.py` (`SECURITY`),
`collecte.py` (le Fil passe dans le contexte des chaînes), `docs/risques.js` (famille « Cyber »), traductions
(`tools/i18n_en.json`, `tools/risk_workbook_en.json`) ; tests `tests/test_cyber_hors_europe.py`. Correctif de l'intégration continue :
`pyyaml` ajouté à `requirements-dev.txt` (le test de la v0.47 `tests/test_sauvegarde_memoire.py` l'importe ; les
tests GitHub échouaient sans lui).

## v0.48 – Chargement par période et contexte du lieu (chantiers UX 1 et 2 du benchmark)

**Utilisateur.**
- La carte s'ouvre plus vite : elle ne charge d'abord que les incidents des 8 derniers jours (fichier de données de
  16,4 Mo ramené à environ 6,1 Mo sur les données du 05/12, soit 2 688 incidents au lieu de 9 351). Les incidents plus
  anciens arrivent automatiquement quand on élargit la période (30 jours, 3 mois…), qu'on ouvre une fiche pays, une
  crise, le Travel buddy ou un lien vers un incident ancien.
- Fiche d'un incident : nouvelle section **Contexte du lieu** : nombre d'autres incidents à moins de 25 km dans les
  30 jours précédents, répartition par catégorie et les 3 plus récents (cliquables). Pour un incident placé au centre
  d'une région ou d'un pays, la section n'apparaît pas. Les sites concernés restent affichés juste au-dessus.
- Rapports pays, brief de mission, carte des risques, rapport « Mes sites » et Coordination : inchangés, ils reçoivent
  toujours les 30 jours complets.

**Développeur.** `veille/place_context.py` (antécédents par mailles de 0,25°, incidents ville ou plus précis
seulement), `publish.split_events` et `write_outputs` (`data.js` + `data_older.js`, résumé `older` avec les comptes
sûreté par pays pour l'indicateur de couverture), ligne « Chargement par période » dans le journal de collecte ;
`docs/app.js` (`ensureOlder`, `placeContext`), `docs/vault.js` (`mergeOlder`), `data-need` des 5 pages de rapport ;
tests `tests/test_chargement_periode.py`.

## v0.47 – Sauvegarde hebdomadaire chiffrée de la mémoire du robot

**Utilisateur.** Nouveau robot « Sauvegarde » (modèle à installer, `doc/EXPLOITATION.md`) : chaque dimanche, une copie
chiffrée de la mémoire du robot de collecte (historique, tendances, doublons, apprentissage du Foresight) est gardée
90 jours dans GitHub. Elle protège contre l'effacement du cache GitHub après 7 jours sans usage.

**Développeur.** `tools/github-actions-sauvegarde.yml` (lecture seule du cache `robot-*`, 7-Zip AES-256 avec noms
chiffrés, secret `SAUVEGARDE_MOT_DE_PASSE` obligatoire), test `tests/test_sauvegarde_memoire.py`.

## v0.46 – Fiche d'un événement : boutons de validation masqués une fois la décision prise

**Utilisateur.** Quand un analyste ou un administrateur clique sur « Valider » (ou « Fausse alerte »), les deux boutons
disparaissent de la fiche : il ne reste que l'encart « Incident vérifié par un analyste Angor ». Pour revenir sur une
décision : mode analyste → « Annuler ma décision ». Smartraveller : délai d'attente porté à 120 s (export lent).

**Développeur.** `docs/app.js` (`openEvent`, condition de `.an-quick`), test `tests/test_confirm_masque.py`.

## v0.45 – Avis aux voyageurs de l'Australie : Smartraveller (séance autonome du 04/12/2026)

- **Avis aux voyageurs de l'Australie** (Smartraveller, DFAT, licence CC BY) : un 6e gouvernement dans la note pays,
  le premier d'Océanie, qui suit de près le Pacifique Sud, la Papouasie-Nouvelle-Guinée et l'Asie du Sud-Est. Même
  échelle 1-4 que les États-Unis et le Canada ; les zones plus sévères (« Do not travel to … ») sont signalées comme
  avis partiel. La composante « avis officiels » de la note pays et du Pulse devient la moyenne de six gouvernements
  au lieu de cinq.
- Développeur (Smartraveller) : `veille/connectors/au_advisories.py` (source `au_advisories`, export
  `destinations-export`, lecture tolérante JSON ou XML), `tests/test_au_advisories.py`, `radar/pack.ADVISORY_SOURCES`.

## v0.44 – Sûreté maritime mondiale : NGA ASAM (séance autonome du 04/12/2026)

- **Nouvelle source mondiale : sûreté maritime** (NGA, bulletins ASAM, domaine public) : piraterie, vols à main armée,
  abordages, détournements, enlèvements d'équipage et attaques de navires (missile, drone) partout dans le monde – golfe
  de Guinée, mer Rouge, golfe d'Aden, détroit de Singapour, Caraïbes. Une fiche par incident, à sa position en mer,
  rattachée au pays des eaux concernées ; catégorie « Criminalité » ou « Attaque », cotée A. Ces incidents servent aussi
  de preuves pour la vérification des chaînes « flambée de criminalité » (ports), « escalade de violence » et « espace
  aérien ou routes maritimes menacés » (que les avis MARAD annoncent, et que les incidents ASAM confirment ou non).
- Développeur : `veille/connectors/nga_asam.py` (source `nga_asam`, 30 jours glissants),
  `quality.OFFICIAL` (« NGA ASAM »), `nga_asam` dans `config/foresight/sources.json` et les indicateurs maritimes de
  `config/foresight/method.json`, `tests/test_nga_asam.py`.

## v0.43 – Espaces aériens : la FAA recoupe l'EASA (5 décembre 2026)

- **FAA** (aviation civile américaine) : interdictions de vol (Afghanistan, Biélorussie, Haïti, Iran, Irak, Corée du
  Nord, Libye, Russie, Somalie, Syrie, Ukraine, Yémen) et avis aux exploitants (Mali, Arabie saoudite, golfe Persique,
  Mexique, Colombie, Équateur, Panama, Amérique centrale). Le pendant américain des bulletins de l'EASA : un espace visé
  par les deux autorités a deux lignes dans la section « Transport » de la fiche pays ; Haïti, la Corée du Nord et
  l'Amérique latine sont couvertes par la FAA seule.
- La chaîne « Espace aérien ou routes maritimes menacés » tient compte des deux autorités.
- **Une seule source EASA dans le Fil** : la séance autonome du 03/12 (PR n° 15) avait ajouté les bulletins de l'EASA
  par leur flux RSS sous le même identifiant `easa_czib` que le connecteur de la v0.39. L'entrée RSS devient
  `easa_czib_rss` (bulletins récents sur la carte et dans le Fil) ; le connecteur `easa_czib` tient la liste des
  bulletins en vigueur (fiche pays, Foresight) sans rien annoncer, pour ne pas doubler les lignes.

## v0.42 – Cyber : cinq CERT de plus dans le Fil (5 décembre 2026)

- Le Fil cyber recoupe désormais six CERT gouvernementaux au lieu d'un seul : CERT-FR (déjà là), **NCSC** britannique,
  **CERT-EU**, **BSI CERT-Bund** allemand (vulnérabilités critiques seulement), **JPCERT/CC** japonais et **Centre
  canadien pour la cybersécurité** (alertes seulement). Chaque ligne porte le pays de l'émetteur ; les flux très
  fournis sont filtrés pour ne garder que les alertes.

## v0.41 – Coupures d'internet : Cloudflare Radar et recoupement (non publiée)

- **Nouvelle source mondiale : Cloudflare Radar** (coupures d'internet et leur **cause** : coupure ordonnée par les
  autorités, panne électrique, câble sectionné, intempéries, action militaire, cyberattaque). Une coupure mesurée à la
  fois par IODA et par Cloudflare n'a plus qu'**une fiche, confirmée par les deux réseaux**, avec sa cause ; les
  articles de presse qui en parlent (15 langues) y sont rattachés. Une coupure due à une panne électrique ou à une
  intempérie ne compte plus comme signal d'instabilité politique. Source activée dès que le jeton gratuit
  `CLOUDFLARE_API_TOKEN` est en place (données CC BY-NC 4.0, usage non commercial).
- Développeur : `veille/connectors/cloudflare_radar.py`, `corroborate.outage_check` (champ `confirmed_by`),
  `chains_securite._outages_by_country` (jours de coupure, causes non politiques écartées) ; secret facultatif
  `CLOUDFLARE_API_TOKEN` (`.env.example`, `tools/github-actions-collecte.yml`).

## v0.40 – Piraterie en Asie, épidémies dans les Amériques et en Afrique (5 décembre 2026)

- **ReCAAP ISC** (centre régional contre la piraterie en Asie, Singapour) : alertes de vols à main armée dans les
  détroits de Malacca et de Singapour et d'enlèvements d'équipages en mers de Sulu et de Célèbes. Elles rejoignent les
  avis maritimes de la fiche pays (Singapour, Malaisie, Indonésie, Philippines) pendant 90 jours, et la chaîne
  « Espace aérien ou routes maritimes menacés ».
- **OPS / PAHO** : alertes et mises à jour épidémiologiques pour les Amériques (Oropouche, dengue, rougeole, grippe
  aviaire, mpox…). Une alerte qui nomme un pays devient un incident « épidémie » sur ce pays ; une alerte régionale
  rejoint le Fil.
- **Africa CDC** : épidémies annoncées par l'agence de santé de l'Union africaine (Marburg, Ebola, choléra, mpox…),
  placées sur le pays nommé ; levées de restrictions et conférences écartées.
- Ces sources alimentent la chaîne santé « Épidémie → santé, voyageurs » (Axe A du Foresight, hors d'Europe d'abord).
- **Correctifs de la première collecte en ligne (v0.39)** : l'export JSON de l'EASA n'a pas répondu en JSON au robot ;
  le tableau des bulletins en vigueur de la page est désormais lu en repli. Le site de la MARAD refuse son robots.txt au
  robot (403) : la source est désactivée (motif dans config/sources.json), le ReCAAP prend le relais en Asie.

## v0.39 – Espaces aériens et routes maritimes menacés (5 décembre 2026)

- **Deux sources officielles mondiales** : bulletins de zone de conflit de l'**EASA** (espaces aériens que les
  compagnies européennes doivent éviter : Russie, Ukraine, Iran, Irak, golfe Persique, Liban, Soudan, Sahel…) et avis
  de sûreté maritime **MSCI** de la MARAD américaine (mer Rouge, détroit d'Ormuz, mer Noire, golfe d'Aden, golfe de
  Guinée…). Gratuites, sans clé, robots.txt respectés.
- **Fiche pays** : nouvelle section « Transport : espace aérien et routes maritimes », avec le numéro de l'avis, le lien
  officiel, les zones maritimes et la date de fin. Ces avis ne changent pas le niveau de risque du pays.
- **Fil** : un avis nouveau ou révisé y apparaît (« Revised: » pour une révision).
- **Foresight** : nouvelle chaîne « Espace aérien ou routes maritimes menacés → voyage, logistique » (avis en vigueur et
  violences récentes autour de la ville), vérifiée par les incidents touchant aéroports, vols, navires et ports ;
  variables `czib_actif` et `avis_maritime`.

## v0.38 – Menu du compte : Angor Coordination et administration à un clic (5 décembre 2026)

- Un clic sur l'avatar (en haut à droite de la carte) ouvre un **menu** : Mon compte ; **Angor Coordination**
  (centre de pilotage : signaux, anticipation, dossiers, chat, SitRep ; back-office : organisation, membres, plateaux,
  leviers, RACI, faisceaux, KPI) ; **Administration** de la plateforme ; Se déconnecter.
- Chaque entrée n'apparaît qu'avec les droits correspondants : centre de pilotage pour tout membre d'une organisation
  (et l'administrateur de la plateforme), back-office pour l'administrateur des opérations, administration pour
  l'administrateur de la plateforme. Le rôle s'affiche dans l'en-tête du menu.
- L'avatar porte un anneau bleu quand Angor Coordination est accessible, et une pastille rouge avec le nombre de
  **comptes en attente de validation** pour l'administrateur.
- Sur mobile, l'entrée « Coordination » est aussi dans le menu « Plus ». Menu au clavier (flèches, Échap), en
  français et en anglais.

## v0.37 – Toute la plateforme en anglais (5 décembre 2026)

- **Bouton EN / FR** en haut de chaque page : « Mon compte », administration, Angor Coordination (centre des
  opérations et back-office), « Risques à venir », rapport « Mes sites », fiche prestataire et toutes les pages
  juridiques passent en anglais. Le choix est partagé avec la carte (même réglage) et peut être forcé par l'adresse
  (`?lang=en` ou `?lang=fr`), pratique pour envoyer un lien à un interlocuteur anglophone.
- En anglais : libellés, boutons, messages d'erreur, boîtes de dialogue, dates au format britannique ; titres
  d'événements en anglais quand la traduction existe ; noms de pays, catégories, chaînes de risque et explications
  « Risques à venir » tirés des libellés anglais déjà présents dans les données.
- **SitRep** composé directement en anglais (sections, KPI, leviers, étapes du cycle).
- **Pages juridiques** : bandeau « Courtesy translation » ; la version française reste la seule qui fasse foi.
- Ce que vous saisissez (titres de dossiers, messages du fil, noms de plateaux, avis) n'est jamais traduit.
- Suppression du compte : « DELETE » est accepté comme « SUPPRIMER ».

Pour le développeur :
- `docs/i18n-pages.js` : traducteur au navigateur (dictionnaire exact, morceaux de gabarits, compteurs « (3) » et
  numéros « 1. », observateur des contenus ajoutés) ; `window.AngorLang`, `AngorTr`, `AngorPick`, `AngorTitle`.
  Un élément marqué `translate="no"` n'est pas traduit.
- `tools/i18n_en.json` (dictionnaire français → anglais, ≈ 1 760 textes) ; `python tools/i18n_build.py` le confronte
  aux textes des pages et écrit `docs/data/i18n_en.js` (chargé seulement en anglais). **Toute nouvelle phrase d'une de
  ces pages doit y être ajoutée** : `tests/test_i18n_pages.py` échoue sinon (`--missing` liste les textes manquants).

## v0.36.1 – Comptes : inscription et connexion plus fiables (5 décembre 2026)

- **Lien de confirmation expiré ou déjà utilisé** : la page « Mon compte » l'explique au lieu de l'ignorer, et propose
  « Renvoyer l'e-mail de confirmation ».
- **« Adresse e-mail non confirmée »** à la connexion, ou **« Un compte existe déjà »** à l'inscription : même bouton
  de renvoi.
- **Coupure réseau** (« Load failed », « Failed to fetch ») : message clair en français (réseau, VPN, bloqueur).
- `doc/SUPABASE_CHECKLIST.md` : mise en ordre de Supabase (SMTP Brevo, adresses de redirection, durée des liens portée à
  24 h, modèles d'e-mails, nettoyage) et requête SQL pour confirmer un compte bloqué.

## v0.36 – Bilan du foresight, verdicts de l'analyste, chaîne santé (2 décembre 2026)

- **Bilan des prévisions** sur « Risques à venir » : pour chaque chaîne, pré-alertes confirmées par des incidents
  réels, précision, **compétence** (gain par rapport à une prévision naïve fondée sur le rythme habituel des incidents au
  même endroit) et incidents manqués ; les dernières prévisions vues venir (avec l'incident qui les confirme), non
  confirmées et les incidents non anticipés.
- **Pays peu couverts** : une prévision sans incident dans un pays dont nos sources ne disent presque rien est « non
  vérifiable » et ne compte plus comme une fausse alerte.
- **Mode analyste** (`risques.html?analyste=1`) : « Confirmer » ou « Infirmer » chaque prévision, puis « Exporter
  verdicts.json » (à copier dans `config/foresight/verdicts.json`, puis publier.bat). Le verdict humain prime sur le
  verdict automatique et compte double.
- **Synthèse hebdomadaire** (Telegram ou e-mail, le lundi matin) : ce que le foresight avait vu venir, ce qu'il a
  manqué, les seuils ajustés.
- **Nouvelle chaîne santé**, mondiale, à l'échelle du pays : épidémie qui s'étend (alertes en hausse sur 7 jours) ou
  épidémie active pendant un rassemblement → santé et voyageurs. Filtre « Famille » : météo, sécurité, santé.
- **Nouvelle source : espaces aériens des zones de conflit** (EASA, bulletins CZIB : Moyen-Orient, Afrique, Amérique
  latine…) : une fiche « infrastructure » par pays concerné, gravité élevée quand l'EASA recommande de ne pas voler.
  C'est un avis : il ne « confirme » aucune prévision du foresight.
- **Le foresight vérifie ses prévisions dans 15 à 20 langues** : une inondation à Jakarta (« banjir »), un typhon au
  Japon (« 台風 »), une grève à Buenos Aires (« huelga ») confirment désormais les chaînes mondiales ; et moins de
  fausses confirmations : « frappes aériennes » (*air strike*) ne valent plus « grève », « des manifestants prennent
  d'assaut » (*storm*) ne valent plus « tempête », l'État du Nevada n'est plus de la neige, un incendie d'immeuble
  n'est plus un feu de forêt.
- Développeur (3 décembre) : `foresight_verif.word_match` (racines `*`, écritures sans espaces, `ı` turc),
  `mots_exclus` dans les blocs `verification`, source `easa_czib` (`config/sources.json`),
  `tests/test_verification_multilingue.py`.
- **Nouvelle source mondiale : coupures d'internet** mesurées par IODA (Georgia Tech) : une fiche « infrastructure »
  par coupure nationale, et un signal de plus pour les chaînes « instabilité politique » et « élection sous tension »
  (une coupure ordonnée accompagne souvent une crise).
- Développeur : `veille/connectors/ioda.py` ; `veille/foresight_verif.py` (`apply_verdicts`, `bilan`, `weekly`, échelle « pays », probabilité naïve),
  `config/foresight/chains/securite/epidemie_deplacements.json`, `config/foresight/verdicts.json`, tests.

## v0.35 – Foresight sécurité et politique, et apprentissage par les faits (2 décembre 2026)

- **Six chaînes sécurité et politiques, dans le monde entier** (807 villes, France comprise), visibles dans « Risques
  à venir », zone Monde, famille « Sécurité et politique » : élection sous tension, grève et mobilisation,
  rassemblement sous menace terroriste, escalade de violence, flambée de criminalité, instabilité politique. Elles
  combinent les incidents récents autour de chaque ville (et leur hausse par rapport au rythme habituel), l'agenda
  (élections, grèves, fêtes, jours fériés), le niveau du pays et le Pulse.
- **Le foresight apprend de ses erreurs** : chaque prévision est enregistrée, puis confrontée aux incidents
  réellement constatés par la veille une fois sa fenêtre passée (« confirmée » ou « non confirmée », avec la preuve) ;
  les incidents que rien n'annonçait sont relevés. Chaque chaîne affiche sa fiabilité sur 60 jours, et ses seuils
  s'ajustent d'eux-mêmes, dans des bornes, au plus une fois par semaine. Plan d'action : `doc/FORESIGHT_APPRENTISSAGE.md`.
- Développeur : `veille/chains_securite.py`, `veille/foresight_verif.py`, `config/foresight/chains/securite/`, bloc
  `verification` dans chaque chaîne, `tests/test_foresight_verif.py` ; `chains.run(…, context=…)` reçoit niveaux et
  Pulse depuis `collecte.py` ; mémoires `data/foresight_ledger.json` et `data/foresight_learning.json`.

## v0.34 – Chaînes de risque à l'échelle mondiale (2 décembre 2026)

- **« Risques à venir » passe au monde entier** : un sélecteur **France / Monde** (ou `risques.html#monde`). 930 points
  de veille hors de France (240 capitales, 470 villes d'au moins un million d'habitants, 220 grands aéroports) et 7
  chaînes : tempête et cyclone, pluies extrêmes et crue, vague de chaleur, vague de froid, verglas et neige, feux de
  végétation, aéroport dégradé.
- **Seuils relatifs au climat du lieu** : 35 °C n'a pas le même sens à Riyad et à Oslo. Les seuils de chaleur, de
  froid, de vent et de pluie sont comparés à ce qui est rare au lieu même (centiles 2014-2023, NASA POWER), en plus des
  seuils absolus. Le climat local se construit en 2 à 3 jours de collecte (ou d'un coup sur le PC).
- **Vigilances officielles de plus de 100 pays** (format CAP, registre de l'Organisation météorologique mondiale) et,
  aux aéroports, les **TAF** (prévisions officielles d'aérodrome, aussi pour les 24 aéroports France), l'état du trafic
  aux États-Unis (FAA), les grèves du contrôle aérien de l'agenda, les cyclones GDACS proches et, avec une clé gratuite,
  les feux actifs vus par satellite (NASA FIRMS).
- Développeur : `veille/chains_monde.py`, `veille/cap_monde.py`, `veille/aviation.py`, `config/foresight/chains/monde/`,
  `tools/build_points_monde.py`, `tools/build_climat_monde.py`, `tests/test_chains_monde.py` ; `chains.run(…,
  world_step=True)` depuis `collecte.py` ; nouveau secret facultatif `FIRMS_MAP_KEY` (modèle
  `tools/github-actions-collecte.yml`). Crédits ajoutés dans `config/legal.json`.

## v0.33 – Angor Coordination : base de données et back-office des opérations (1er décembre 2026)

- **Nouvelle page « Carte des risques »** (`carte-risques.html`, comptes validés ; liens depuis Tendances et Mon compte) :
  affiche mondiale « à l'instant T », imprimable en PDF (A3 ou A2 paysage) ou téléchargeable en PNG, en français ou en
  anglais : niveaux Angor par pays, foyers de conflit actifs (30 jours), zones de vigilance maritime, pays dégradés et
  améliorés depuis 30 jours, 90 jours ou un an (avec la composante en cause), élections à surveiller par trimestre.
  Deux versions au choix : **Clients** (avec les sites du compte et leur niveau) et **Marketing** (vitrine à diffuser,
  sans site ni chiffre interne). Le robot garde pour cela un instantané quotidien des niveaux par pays
  (`veille/risk_history.py`, `docs/data/risk_history.js` réservé). Les évolutions apparaîtront au fil des semaines.
- **Chaîne « aéroport dégradé », 2e réglage (2 décembre, 15 h 30)** : encore 11 aéroports sur 24 en alerte, par un
  brouillard prévu à 60 m de visibilité. Le brouillard seul ne dépasse plus la pré-alerte (nouvelle option `plafond`
  du moteur) et doit durer 6 h ; l'alerte reste possible par le vent ou une grève du contrôle aérien.
- **Correctif urgent (2 décembre, 12 h 30)** : la collecte s'arrêtait à l'envoi des alertes depuis la PR n° 4 (deux
  fonctions `_chunks` de même nom dans `veille/notify.py`) ; renommée, et une erreur d'envoi (Telegram, e-mail) ne peut
  plus bloquer la publication.
- **Calibration des chaînes « route »** (`tools/calibrer_onisr.py`, à lancer sur le PC) : à partir des accidents
  corporels ONISR 2019-2024 (data.gouv.fr), mesure combien d'accidents en plus un département connaît les jours de
  verglas, neige, vent fort, brouillard ou pluie forte, par rapport à un jour normal du même mois. Rapport dans
  `doc/CALIBRATION_ONISR.md`. Chaînes de risque, étape 4 (début).
- **Première collecte en ligne des chaînes de risque (2 décembre)** : la chaîne « aéroport dégradé » mettait 15
  aéroports sur 24 en alerte ; seuils resserrés (brouillard 400 → 100 m pendant 4 h, rafales 70 → 110 km/h), car un
  grand aéroport atterrit par brouillard. Le journal de collecte indique désormais le critère qui déclenche chaque
  chaîne. **Telegram** : la raison d'un refus est écrite au journal (« chat not found » → identifiant du groupe à
  corriger…), sans jamais le jeton ; les messages trop longs sont découpés.
- **Coordination : faisceaux « composés » (chaînes de risque, étape 2)** : chaque chaîne de risque (tempête, verglas, feu
  de végétation, crue, canicule, aéroport dégradé) devient un faisceau de l'onglet Anticipation. Il passe en pré-alerte
  quand les conditions prévues sont réunies au même lieu (et plus seulement quand des alertes s'additionnent), montre le
  « pourquoi » critère par critère pour les communes les plus touchées (« Brest (29) : rafales maximales sur 3 h = 97 km/h »),
  projette la hausse par plateau (apprise sur les dossiers, sinon celle de la chaîne selon son intensité) et sa période.
  Le robot crée le signal de pré-alerte et prévient Telegram avec ce « pourquoi ». **Une tempête = un seul signal** : un
  faisceau type et un faisceau composé de la même famille ne s'additionnent plus. Les 6 faisceaux s'ajoutent par
  back-office → Faisceaux → « Charger les faisceaux types » (les faisceaux existants ne changent pas). Développeur :
  `chainPattern`, indices d'origine `chain` dans `docs/coordination-anticipation.js` ; `veille/coordination.py` lit
  `data/chains.json` (ignoré au-delà de 12 h) ; aucune modification de base de données.
- **Nouvelle page « Risques à venir »** (`risques.html`, comptes validés ; lien depuis Anticipation → Tendances et Mon
  compte) : jour par jour sur 7 jours, la carte des points de veille où une combinaison de conditions prévues (vent,
  pluie puis gel, chaleur, brouillard, vigilances, grève du contrôle aérien) annonce un pic d'activité ; pour chaque
  point, le « pourquoi » critère par critère ; pour chaque chaîne, la conséquence, l'exposition et la hausse attendue
  par secteur (habitation, automobile, assistance voyage, santé) avec sa période. Chaînes de risque, étape 3.
- **Fiabilité des sources (2 décembre, d'après les journaux de collecte)** :
  - une source en échec n'est plus mise en pause 24 h d'emblée : 1 h après 3 échecs, puis 3 h, 6 h et enfin 24 h
    (24 h d'emblée si son robots.txt l'interdit). Vigicrues et GDACS étaient restés muets une journée entière après
    quelques délais dépassés le 1er décembre au soir ;
  - indicateurs structurels : le FMI refuse les serveurs de GitHub (erreur 403 depuis au moins le 15 novembre) ; repli
    automatique sur la Banque mondiale (mêmes indicateurs, données observées sans projection), signalé sous le
    tableau de la fiche pays. Le FMI est retenté chaque semaine ;
  - 12 flux que leur site interdit désormais aux robots (Guardian ×2, El País, Ouest-France, Crisis Group, ONU Info ×4,
    TOLOnews, Efecto Cocuyo, CDC) sont désactivés au lieu d'échouer en boucle (`config/sources.json`, champ `_disabled`) ;
  - État des sources : liste des pays dont tous les médias ont été examinés sans trouver de flux RSS direct, à compléter
    à la main dans `config/press_outlets.json`.
- **Nouvelle base « Coordination »** pour les centres d'assistance (`supabase/coordination.sql`, à exécuter après
  `schema.sql`) : organisations et membres, rôles viewer / agent / supervisor / coordinator / ops_admin (back-office des
  opérations), plateaux et seuils, catalogue de leviers, RACI, signaux, dossiers (états A à E), journal des décisions en
  ajout seul, leviers par dossier, fil de discussion en temps réel, KPI par plateau et par demi-heure.
- Chaque décision passe par une fonction qui la trace : ouverture, changement d'état (motif obligatoire, crise réservée
  au coordinateur), levier, étape, clôture (résumé obligatoire). Droits vérifiés sur un PostgreSQL local.

- **Back-office des opérations** (`docs/coordination-admin.html`, lien « Opérations » depuis l'administration) :
  organisation et préfixe des dossiers, familles de perturbations ; membres ajoutés par leur e-mail de compte Angor, avec
  rôle, fonction et plateaux suivis ; plateaux et seuils d'alerte ; catalogue de leviers (un levier déjà utilisé ne se
  supprime pas) ; RACI par état et par étape ; import CSV des KPI par plateau et par demi-heure, vérifié ligne par ligne
  avant envoi. Bouton « Charger le paramétrage type » (plateaux, leviers et RACI de la maquette validée). Côté base :
  `ops_member_list`, `ops_add_member`, `ops_seed_org`, et une organisation garde toujours un administrateur.
- **Page de coordination, lot 2** (`docs/coordination.html`) : registre des signaux (à traiter, dossiers, écartés),
  veille Angor (événements des pays suivis, au-dessus d'une gravité choisie, des 72 dernières heures, transformés en signal
  en un clic, jamais deux fois), saisie manuelle d'un signal, qualification (surveiller, écarter) et ouverture d'un
  dossier en état C, D ou E (E réservé aux coordinateurs), liste des dossiers ouverts. Pays suivis et gravité minimale
  se règlent dans le back-office. Le suivi du dossier (leviers, étapes, fil en temps réel, KPI, SitRep) suit au lot 3.
- **Suivi du dossier, lot 3** (`docs/coordination.html#case-…`) : changement d'état avec motif obligatoire (escalade
  ou désescalade, E réservé aux coordinateurs), cycle de traitement en 5 étapes, leviers (proposer, activer, lever ;
  gain de capacité attendu affiché), « qui fait quoi » de l'état courant (RACI), fil de coordination en temps réel
  (Supabase Realtime, sans bibliothèque ; à défaut relecture toutes les 15 s), journal des décisions, clôture avec
  résumé (coordinateurs). Chaque décision passe par les fonctions de la base, qui la tracent dans le journal et le fil.
- **KPI du plateau dans le dossier, lot 4** : dernière demi-heure face aux seuils du plateau (taux de réponse,
  attente, abandon ; tuile en rouge et alerte si dépassement, suggestion de passer en D après deux demi-heures),
  capacité manquante chiffrée leviers compris, courbe reçus / traités face à la capacité normale et à la capacité avec
  leviers (depuis 6 h avant l'ouverture), tableau des chiffres. Mise à jour en direct à chaque import de KPI.
- **Rapport de mes sites** (`docs/rapport-sites.html`, bouton « Rapport de mes sites (PDF) » de Mon compte, comptes
  validés) : pour la période choisie (7, 30 ou 90 jours) et une gravité minimale, synthèse de tous les sites
  (événements, graves, gravité maximale, évolution face à la période précédente), puis une page par site : niveau de
  risque du pays, historique des 13 dernières semaines, catégories, point d'attention (le plus grave, puis le plus
  proche), liste des événements avec distance et source. Imprimable en PDF (A4, une page par site). Sites du compte,
  du navigateur et de la configuration, sans doublon.
- **Tendances : Afrique de l'Est et Corne** (`config/foresight/regions/eafr.json`, 2e région) : perspective et
  7 tendances sourcées (12 nouvelles sources) — guerre au Soudan, retour de la guerre au Tigré et risque de conflit
  Éthiopie-Érythrée, mer Rouge (Houthis) et retour de la piraterie somalienne, Shebab et crise politique en Somalie,
  Soudan du Sud avant les élections de décembre 2026, contestation réprimée au Kenya et en Tanzanie, flambée des prix
  du carburant et de l'alimentation. Pression régionale 89/100.
- **Tendances : Afrique de l'Ouest et Sahel** (`config/foresight/regions/wafr.json`, 1re des 16 régions restantes) :
  perspective et 8 tendances sourcées (19 nouvelles sources) — blocus de Bamako et offensive du JNIM, extension
  djihadiste vers le Bénin, le Togo et le Nigeria, Nigeria avant les élections du 16 janvier 2027, coups d'État,
  corridors routiers et énergétiques, insécurité alimentaire, inondations, piraterie en recul dans le golfe de Guinée.
  Pression régionale 78/100. Toutes les familles de risques ont désormais au moins une tendance.
- **Carte réservée aux comptes validés** : les visiteurs sans compte ne voient plus qu'un aperçu (événements de
  gravité 2 et plus des 3 derniers jours, 300 au plus, positions arrondies à ≈ 10 km, sans résumé ni source), annoncé
  dans le bandeau. Réglage `"guest_map": {"mode": "teaser" | "off" | "full"}` dans `config/settings.json` : `off` vide la
  carte et affiche une invitation à se connecter ; `full` rétablit l'ancien comportement (7 jours).
- **Qualité du tri mesurée chaque semaine** (Administration → « Qualité du tri ») : 40 événements classés par l'IA
  sur les 7 derniers jours, tirés au hasard (même tirage toute la semaine) ; l'administrateur juge « vrai incident »,
  « mauvaise catégorie », « pas un incident » ou « je ne sais pas » (10 à 15 minutes) ; précision et bonne catégorie de
  la semaine, historique semaine par semaine, objectif 85 %. Table `triage_labels` (schema.sql, administrateurs seulement).
- **Grèves annoncées dans l'agenda** (lot 2 France) : l'IA extrait la date d'un événement annoncé (« préavis de grève
  pour jeudi », date de l'article fournie pour résoudre « jeudi », « demain ») ; l'agenda regroupe les articles par
  jour, pays et secteur (SNCF, RATP, aérien, éducation…) et affiche « Annoncé par la presse (N articles) ». Le faisceau
  « Grèves » de l'anticipation les lit directement.
- **Anticipation automatique par le robot** (`veille/coordination.py`, `tools/anticipation_eval.js`) : après chaque
  collecte, pour les organisations qui l'activent (back-office → Organisation → « Anticipation automatique »), le robot
  évalue les faisceaux avec le même moteur que la page, crée le signal d'anticipation en cas de pré-alerte (une fois par
  faisceau et par horizon, marqué « robot ») et prévient le groupe Telegram de l'organisation (identifiant facultatif ;
  bot du robot). Désactivé par défaut ; sans clé de service, sans node ou sans organisation volontaire : ne fait rien ;
  ne bloque jamais la collecte. `ops_learned_impacts` est lisible par le robot (clé de service).
- **Calibrer l'anticipation sur l'historique** (back-office → Faisceaux) : liste des épisodes passés
  (`debut;fin;famille;plateaux;titre`), vérifiée ligne par ligne, importée en dossiers historiques clos
  (`ops_import_episode`, sans message dans le fil, sans doublon). Avec l'historique des KPI importé pour les mêmes
  périodes, les hausses réelles sont apprises dès le premier jour.
- **SitRep, lot 5** : bouton « SitRep » du dossier ; point de situation composé à l'instant (situation, impact par
  plateau face aux seuils, décisions, leviers, avancement, prochaines actions ou clôture, indices d'anticipation),
  retouchable, à copier (e-mail, Teams), imprimer en PDF, télécharger ou publier dans le fil. Signé par la fonction,
  jamais par l'e-mail.
- **Faisceaux « capacité »** : un scénario peut annoncer une baisse de nos moyens (grève ou défaillance des prestataires,
  panne téléphonie ou informatique, épidémie chez les agents) ; la projection compare alors la demande habituelle à la
  capacité restante. Une actualité qui décrit une perturbation opérationnelle en cours compte comme un fait.
- **Anticipation des pics d'activité, lot 6** (onglet « Anticipation » de la coordination, onglet « Faisceaux » du
  back-office, moteur `docs/coordination-anticipation.js`) :
  - chaque signal est un **fait** (déjà survenu) ou une **prévision** (pourrait arriver), avec sa date attendue ; les
    vigilances Meteoalarm, Vigicrues et NWS importées d'Angor sont des prévisions ;
  - des **faisceaux d'indicateurs faibles** (tempête, crue, neige et verglas, canicule, grands départs, grèves, crise à
    l'étranger ; paramétrables) lisent les vigilances, les actualités qui annoncent quelque chose, l'agenda (jours fériés,
    grèves annoncées), les signaux internes et la hausse naissante d'un plateau. Un indice seul : « à surveiller » ;
    plusieurs qui convergent : « pré-alerte ». Les indices retenus sont affichés ;
  - pour chaque faisceau en alerte : hausse attendue par plateau, pic estimé face à la capacité, manque et leviers qui
    le couvrent ; un clic crée un **signal d'anticipation** (état B) avec ses indices, transformable en dossier préventif ;
  - **apprentissage** : la base mesure la hausse réellement observée sur chaque dossier passé (`ops_learned_impacts`) ;
    dès 3 dossiers d'une famille, la médiane remplace la hausse paramétrée.
  Base : colonnes `nature`, `expected_at`, `evidence` des signaux, table `ops_patterns` ; **relancer
  `supabase/coordination.sql` avant de publier**.
- **Métronome de collecte** (`supabase/metronome.sql`) : la base Supabase relance le robot toutes les 30 minutes, car la
  planification de GitHub a sauté plus de 7 heures dans la nuit du 1er décembre (carte figée de 1 h 37 à 8 h).
- **Tri par IA** : en ligne depuis la nuit, environ 88 % de précision sur les 51 premières fiches (65 % avec les
  mots-clés seuls) ; consigne renforcée contre les articles sur un risque, une menace ou une réaction.

- **Chaînes de risque composées, étape 1** (séance autonome du 2 décembre, `doc/FORESIGHT_CHAINES.md`) : des prévisions
  physiques en un lieu aux impacts métier. Format `config/foresight/chains/*.json` (condition, conséquence, impacts par
  secteur ou plateau avec délai, durée et hausse, exposition, cascade) ; moteur commun `docs/foresight-chains.js`
  (rampes de 0 à 1 par critère, ET = minimum, OU = maximum, k parmi n, séquence A puis B, durée minimale, explication
  critère par critère, niveaux à surveiller / pré-alerte / alerte) ; 6 chaînes France : tempête → habitation,
  verglas → auto, feu → habitation, crue → habitation, canicule → santé, aéroport dégradé → assistance voyage. Le robot
  lit les prévisions horaires Open-Meteo (gratuit, usage non commercial) sur 300 points (préfectures, sous-préfectures,
  grands aéroports), toutes les 3 heures au plus, y ajoute les vigilances et les grèves du contrôle aérien de l'agenda,
  et écrit le résultat dans sa mémoire (`data/chains.json`) avec une ligne au journal de collecte. **Rien de visible pour
  les clients à cette étape** (Coordination à l'étape 2, carte à l'étape 3). Ne bloque jamais la collecte.
  Relecture du 2 décembre : une vigilance Meteoalarm touche un point seulement si son département figure exactement
  parmi les zones (« Haute-Loire » ne touchait plus la Loire), avec la liste complète des zones et la vraie fin de
  validité (deux champs ajoutés aux fiches Meteoalarm : `areas`, `end`) ; cadrage complet versé dans
  `doc/FORESIGHT_CHAINES_CADRAGE.md`.

Pour le développeur : `doc/COORDINATION.md`, `tests/test_coordination.py`. Chaînes : `veille/chains.py`,
`tools/chains_eval.js`, `tools/build_points_fr.py` (GeoNames → `points_fr.json`), `tests/test_chains.py`.

## v0.32 – Méthode en anglais, tendances France revues (1er décembre 2026)

- **Page Méthode en anglais** (`methodology.html`), générée depuis la page française comme l'aide ; les tableaux
  (facteurs, échelles, couverture, bibliographie) s'affichent dans la langue de la page. Lien « English / Français »
  en haut de page ; l'onglet Tendances ouvre la méthode dans la langue de l'interface.
- **Tendances France revues au 1er décembre** : décisions des agences (Moody's Aa3 et Fitch A+ maintenues avec
  perspective négative, S&P A+ perspective négative), taux à 10 ans retombé vers 4,65 %, rejet de la partie recettes
  du budget 2027 le 4 novembre et calendrier de décembre (Sénat, 49.3, ordonnance), attentat raciste de Trappes et
  La Verrière (23 octobre), **nouveau plan Vigipirate** (trois niveaux, tout le territoire en « vigilance renforcée »
  depuis le 22 juin 2026 : la fiche indiquait encore « urgence attentat »). 9 sources ajoutées.
- **Sécurité** : les secrets sont débarrassés des espaces et sauts de ligne, et aucune clé ne peut plus apparaître
  dans le journal du robot ni dans « État des sources » (`config.redact`, incident du 1er décembre).

Pour le développeur : `tools/build_help_en.py` gère plusieurs pages (`PAGES`) et traduit la description de page ;
nouveau `tools/methodo_en.json`. `tests/test_foresight.py` daté du 1er décembre. Cache du site `angor-v14`.

## v0.31 – Tri par IA mesuré, avis par zone, premières sources France (1er décembre 2026)

- **Mesure honnête du tri** : 300 titres de la carte (23-30 novembre) tirés au hasard et étiquetés à la main
  (`tests/controle_tri.csv`, jeu de contrôle jamais utilisé pour régler). Les mots-clés seuls : **65 % de précision**
  (sport, annonces, prévisions, procès, anniversaires…), catégorie juste à 93 %, pays juste à 96 %.
- **Tri par IA activé** (clé Anthropic posée le 1er décembre, budget 20 $/mois) et passé à **Claude Haiku 5.5** :
  dix fois moins cher que Haiku 4.5 (≈ 0,0001 $ par titre), réflexion coupée, effort bas. Consignes réécrites à partir
  des erreurs du jeu de contrôle (équipes de sport « Huracán », « ley seca », prévisions sans dégâts, aides et
  financements, homonymes Albanie/Albany…). Lieu de l'IA mieux exploité : ville, sinon province, sinon ville du titre
  dans le pays désigné par l'IA. Coût compté au prix réel du modèle de chaque appel.
- **Avis aux voyageurs par zone** : chaque avis porte désormais le niveau du pays entier (`base`) et celui des zones les
  plus sensibles (`max`). L'Inde n'apparaît plus « niveau 4 » quand seules certaines zones le sont. FCDO : un pays
  « all but essential » avec des zones « all travel » est enfin signalé comme partiel. États-Unis : zones « Do not
  travel to » lues dans le résumé. Canada : avertissements régionaux signalés. Radar : pastilles « 2 | 4 », consigne
  de rédaction explicite. Liste des pays : « MEAE 2/4 (4*) ». Brief go/no-go : niveau du pays entier.
- **Catégories** : un séisme ou une crue qui « frappe » n'est plus un conflit armé ; un titre de presse n'est plus
  absorbé par une vigilance Meteoalarm ou NWS voisine (défaut relevé par le Radar) ; les récits « cyclone » ne sont
  plus rattachés aux vigilances « vent ».
- **Lot 2 France, premières sources** : Vigicrues (vigilance crues orange et rouge par tronçon) et Bison Futé
  (accidents et fermetures graves sur autoroutes et nationales, moins de 48 h).

Pour le développeur : `veille/ai.py` réécrit (`ask`, `fiche`, `prompt`), `veille/llm.py` (`PRICES`, `request`,
`cost`, `headers`, `text_of`), `veille/http.py` (motif des erreurs 4xx), `press.ai_location`, connecteurs
`vigicrues.py` et `bison_fute.py`, `radar.pack.zones`. Nouveaux : `tools/eval_ia.py`, `tests/controle_tri.csv`,
`tests/test_ai.py`, `tests/test_advisories.py`, `tests/test_france.py`. `config/settings.json` : `ai.model`
`claude-haiku-5-5`, `thinking`, `effort`, `max_items_per_run` 400. Cache du site `angor-v13`.

## v0.30 – Health & Security Radar hebdomadaire (novembre 2026)

- **Nouveau bulletin hebdomadaire** santé et sûreté des voyageurs d'affaires, en anglais américain, au format du
  « Health & Security Radar » : couverture paysage avec carte cliquable, « 60-second read », 14 régions (une phrase santé,
  une phrase sûreté, fiches avec priorité, cycle de vie, niveau d'avis officiel, preuve, action voyageur, vérification du
  desk), suivi, clôtures, agenda et annexe des sources. Livré en **PDF** et en **Word** éditable.
- **Chaque lundi à 05:15 UTC**, un nouveau robot gèle la semaine close dans la mémoire d'Angor (candidats, avis officiels et
  leurs changements, agenda, édition précédente), fait rédiger chaque région par l'IA avec recherche et lecture des sources
  primaires, puis fait contrôler chaque fiche par un second passage qui n'a pas rédigé. Contrôles automatiques : 14 régions,
  aucune source après la clôture, pas de « clos » sans autorité nommée, anglais américain, numérotation unique.
- **Relecture avant diffusion** : le brouillon et un journal interne (couverture, lacunes, points à relire) partent au
  relecteur ; la diffusion à la liste se lance d'un clic (Actions → Radar → diffuser), une seule fois par édition.
- **Lecture facilitée (mise en page v2)** : pictogrammes par domaine (santé, sûreté, mixte) et par type de risque (épidémie,
  conflit, attentat, troubles, météo, frontières, aviation…), fiches en blocs avec bandeau de priorité numéroté, faits clés
  (date, jauge de preuve, niveaux des avis US / UK / FR / CA / DE en pastilles colorées), encadré d'actions voyageur / desk
  teinté ; chaque région s'ouvre sur sa synthèse, une liste « en un coup d'œil » et une carte de situation numérotée ;
  60-second read numéroté et repris sur la carte de couverture ; agenda en calendrier ; sources classées par type d'émetteur.
  Même logique dans le Word (étiquettes colorées, tableaux de faits, encadrés teintés).
- **Régions calmes en format court** : une région sans fiche rouge ni orange s'affiche en fiches réduites sur deux colonnes
  (mêmes informations, en lignes courtes) et s'enchaîne à la suite sans changer de page, dans le PDF comme dans le Word.
  Réglage `layout.compact` de `config/radar.json` : `calm_regions` (défaut), `low_priority` (réduit aussi le jaune, le vert
  et le gris de toutes les régions) ou `off`.
- Les éditions sont archivées dans un compartiment Supabase privé (`angor-radar`) : rien ne passe par le dépôt public.
- Mise en service : `GUIDE_MISE_EN_LIGNE.md`, partie K (schéma Supabase à relancer, secrets `RADAR_*`, copie du robot).

Pour le développeur : `radar.py`, paquet `veille/radar/` (regions, pack, writer, edition, checks, render + print.css, docx,
journal, storage, mailer, icons + police Inter intégrée `veille/radar/fonts`, licence OFL), consignes `config/radar_prompt.md` et `config/radar_verify.md`, réglages `config/radar.json`,
fond de carte `config/radar_world.svg` (`tools/build_radar_world.mjs`), robot `tools/github-actions-radar.yml`, compartiment
`angor-radar` dans `supabase/schema.sql`, `tests/test_radar.py` et `tests/fixtures/radar_edition.json`. Aucune nouvelle
dépendance Python (PDF par Chrome en ligne de commande, Word par la bibliothèque standard).

## v0.29 – Affinage, lot 4 : contrôle hors échantillon du tri, aide en anglais (octobre 2026)

Quatrième lot de l'affinage de tout le site (plan et avancement : `claude/finetune_angor.md` dans le projet).

- **Mesure honnête du tri** : 559 titres de presse placés sur la carte le 24 octobre, jamais vus pendant les réglages,
  ont été relus un à un. Seuls 300 étaient de vrais incidents : **précision réelle 54 %**, loin des 95 % mesurés sur
  les titres qui avaient servi aux réglages. Après correction, il reste 45 faux positifs et 1 incident perdu.
- **Ne vont plus sur la carte** (ils restent dans le Fil, étiquette « Contexte ») : annonces et interdictions de
  manifester, prévisions et alertes météo sans dégâts (« braces for Hurricane », « à quoi s'attendre »), présentations
  de suspects et procès, analyses, déploiements et exercices militaires sans attaque. **Écartés** : sport (clubs, scores),
  culture, économie, brèves locales en hindi.
- **Gardés à coup sûr** : une alerte qui décrit des dégâts (« alerte rouge … pour inondations »), une manifestation qui a
  eu lieu même si le titre en annonce une autre, « Russia launches mass missile attack ». En roumain, « peste 200 » veut
  dire « plus de 200 » et n'est plus pris pour l'épidémie de peste.
- **Aide en anglais** : nouvelle page `help.html`, ouverte par le bouton « ? » et le menu Plus quand la plateforme est en
  anglais ; lien « English / Français » en haut des deux pages. Le texte « Contexte » de l'aide liste les nouveaux cas.
- **Recommandation** : la précision ne progressera plus beaucoup par mots-clés. Le tri par IA (déjà codé) s'active en
  ajoutant le secret GitHub `ANTHROPIC_API_KEY` (budget plafonné dans `config/settings.json`).

Pour le développeur : `audit3_noise` et `audit3_context` (`veille/press.py`), 395 titres ajoutés à `tests/gold_tri.csv`
(1 472), seuil de précision de `test_press.py` ramené à 88 % (voir `doc/TESTS.md`), `tools/build_help_en.py` +
`tools/aide_en.json` (aide anglaise générée, `tests/test_help_en.py` échoue si un texte n'est pas traduit ou si
`help.html` n'est pas à jour), cache hors ligne `angor-v12`.

## v0.28 – Affinage : ce qui n'est pas un incident quitte la carte, doublons, localisation, sources (octobre 2026)

Trois premiers lots de l'affinage de tout le site (plan et avancement : `claude/finetune_angor.md` dans le projet),
publiés ensemble.

### Lot 3 : sources, respect des robots.txt

- **Conformité** : le robot respecte désormais le fichier robots.txt de chaque site qu'il lit (flux RSS, médias,
  Telegram, pages d'articles lues pour GDELT). Une adresse interdite n'est plus demandée. Les API publiques documentées
  (USGS, NWS, FMI, Banque mondiale…) ne sont pas concernées.
- **Google News** : son robots.txt interdit aux robots les recherches utilisées par les connecteurs « Google News » et
  « Médias de référence » (environ 70 % des titres de presse). Décision : les remplacer, puis les couper. En attendant,
  ils bénéficient d'une **exemption temporaire**, signalée dans « État des sources ».
- **Nouveau : flux propres des médias** : le robot cherche le flux RSS de chacun des ≈ 1 400 médias nationaux et
  régionaux du catalogue (40 par collecte), puis les lit par roulement (150 par collecte). Le bilan (flux trouvés, pays
  couverts) s'affiche dans « État des sources » ; il dira quand Google News peut être coupé. À titre égal, le lien
  direct du média est préféré au lien Google News.

### Lot 2 : second audit, doublons, localisation

- **Second audit de la carte** (931 titres de presse du 23 octobre) : **277 n'étaient pas des incidents (30 %)** ;
  il en reste 7. Ne vont plus sur la carte :
  - suites d'un fait : hommages, funérailles, témoignages, enquête, procès, arrestations (« victims remembered »,
    « suspect ID'd », « dictan presidio perpetuo ») ;
  - menaces et projets (« les États-Unis pourraient frapper l'Iran »), réactions, appels au calme ;
  - analyses (« Comment la manifestation a dégénéré », résumés quotidiens du front) ;
  - sujets militaires sans incident (achats d'armes, nouveau ministre, exercices) ;
  - prévention et préparation : travaux contre les crues, alertes sans dégâts, vaccinations, exercices de séisme ;
  - bruit : « protesters flood Belgrade » (troubles, pas une crue), « landslide victory », football, films, saisies
    de drogue, querelles familiales, interventions de police au Brésil, petits séismes japonais, faits divers locaux
    en hindi et en ourdou.
- **Catégories** : « Russian forces strike energy facility » est une frappe, pas une grève ; les heurts avec la police
  lors des manifestations (France, Belgique, Espagne, Italie) sont des troubles civils ; la grève des mineurs de Vulcan
  (Roumanie) n'est plus une éruption.
- **Doublons** :
  - même fait raconté avec d'autres mots, grâce aux mots rares communs (palais présidentiel d'Aden) ou à la même cible
    le même jour (attaque de l'église de Karak, de l'aéroport de Dammam) ;
  - une fusillade classée « crime » ici et « conflit » là ;
  - deux articles sur la crue d'une même ville ;
  - GDELT et la presse ne fusionnent plus deux faits sans rapport dans une même ville (Gaza, Delhi), mais
    reconnaissent un même fait placé dans la commune voisine (Trappes pour « near Paris »).
- **Localisation** :
  - noms de pays reconnus en 28 langues de plus (« França », « Ucrânia ») ;
  - États américains (« in Virginia » n'est plus en Afrique du Sud) ;
  - le pays auteur d'une frappe n'est plus pris pour le lieu (« Russia hits central Kyiv » → Ukraine) ;
  - une ville précédée de « in », « at » ou « on » l'emporte sur la ville d'origine d'une victime ou d'un vol
    (« Hyderabad man killed in Riyadh airport attack » → Riyad) ;
  - Paris n'est plus Parys (Afrique du Sud) ni Paris (Texas), ni Salvador (Brésil) le Salvador ;
  - noms de journaux et mots arabes courants (« la ville », « les martyrs ») ne sont plus des lieux.
  Les fusillades près de Paris et de l'église de Karak, vues trois fois chacune, n'ont plus qu'une fiche.

### Lot 1 : premier audit

- **Audit de la carte publique** (7 jours, 178 événements) : 34 faux positifs sur 95 titres de presse relus. Chacun
  a donné une règle ; l'échantillon passe à **0 erreur**. Ne vont plus sur la carte :
  - prévisions sans impact constaté (« alerte aux crues », « pourrait devenir un cyclone ») et travaux de prévention ;
  - suites d'une catastrophe ou d'émeutes, contrôles sanitaires, témoignages, convocations ;
  - annonces de cessez-le-feu, mises en garde (« warns against »), démentis, tirs d'essai de missiles ;
  - hors sujet : « enlèvement » de marchandises, égouts qui débordent, intervention de police, avis de recherche,
    brèves de faits divers locaux.

  Ces titres restent dans le Fil, marqués « Contexte ».
- **Catégories** : un piratage décrit avec des mots d'attaque est classé cyber ; des affrontements lors d'une
  manifestation ou d'un blocage (sans militaires) sont classés troubles civils, et non conflit armé.
- **Localisation** :
  - les noms de médias ne sont plus des lieux (« The New York Times » n'est plus New York) ;
  - un gentilé situe le pays (« Ukrainian city of… ») ;
  - le pays cité dans le titre l'emporte sur celui du flux (fusillade près de Paris relayée par un flux américain) ;
  - noms de pays reconnus en chinois, japonais, thaï, arabe, persan, hébreu et hindi ;
  - plus de village homonyme pris au hasard dans un titre chinois ;
  - Monterey Park n'est plus Monterrey (Mexique).
- **Flux officiels** :
  - NWS (États-Unis) : plus d'alertes gel, givre, risque d'incendie, brouillard, qualité de l'air ni de simples
    veilles, sauf cycloniques, de submersion et de tsunami ;
  - les ordres d'évacuation prennent la catégorie de l'aléa (feu, crue) ;
  - Meteoalarm : plus de vigilances en mer seule ni de brouillard orange ;
  - NHC : un cyclone = une seule fiche, mise à jour à chaque bulletin, au lieu d'une fiche par bulletin.
- **GDELT** :
  - « occupation de territoire » est écartée : c'est une situation, pas un fait daté ;
  - un fait violent placé au centre d'une capitale alors qu'un autre pays est en cause est écarté (capitale citée
    en tête de dépêche).

Pour le développeur :
- `press.py` : `audit_noise`, `audit_context`, `strip_media`, `demonym_place`, `SCRIPT_COUNTRY_ALIASES`,
  `PLACE_SUFFIX` ; corrections de catégorie dans `classify` ; seuils des villes en écriture sans espaces.
- `nws.worth_keeping`, `meteoalarm.marine_only`, option `group` d'`official_rss` (NHC Atlantique et Pacifique Est),
  `gdelt_events.DROP_CODES` et `CAPITAL_RADIUS_KM`, `geo.capitals()` (GeoNames `PPLC`). `FILTER_VERSION` de GDELT
  inchangé (pas de reconstruction de l'historique).
- `triage` : GDELT « Occupation of territory » → bruit.
- `tests/gold_tri.csv` : 641 titres (+95 de production) ; seuil de précision relevé à 94 % (mesuré : 95 %, rappel
  99 %). Nouveau `tests/test_connectors.py` (25 cas) ; `test_press.py` : audit et localisation.
- Cache du service worker : `angor-v11`.
- Lot 3 : `veille/robots.py` (RFC 9309, mémoire d'une semaine dans `store["state"]["robots"]`, exemptions
  `robots_exempt`), `http.get(..., robots=True)` et `RobotsDisallowed` ; connecteur `outlet_feeds` (découverte et lecture
  des flux, `summary` pour `outlets_health.direct`) ; état des sources : mention de l'exemption ; tests `test_robots.py`
  (6) et 3 cas dans `test_connectors.py`.
- Lot 2 :
  - `press.py` : `audit_context2` et nouvelles listes (suites, menaces, analyses, prévention, bruit) ;
  - `Gazetteer` : `country_mentions` (guillemets, acteurs), recherche par mots, `_cldr_country_names`, `US_STATES`,
    `LOC_PREP_STRONG` ;
  - `config/country_names.json` et `tools/build_country_names.py` (CLDR via Babel, à relancer seulement pour
    ajouter une langue) ;
  - `dedupe.py` : règles D (mots rares, idf) et E (`TARGETS`), `COMPATIBLE`, `_cross_source_ok`, famille
    `landslide`, `crime` dans « violence », crues d'une même ville ;
  - `tests/gold_tri.csv` : 1 077 titres (+436), précision 95 %, rappel 100 % ; tests ajoutés dans
    `test_press.py` (audit 2, localisation, noms de pays) et `test_pipeline.py` (7 cas de doublons).

## v0.27 – Tendances et alerte précoce fusionnées, monde entier, sources étoffées (octobre 2026)

- **Un seul onglet, trois niveaux de détail** : « Tendances · alerte précoce » (espace Anticipation) remplace les
  onglets Tendances et Alerte précoce. Le sélecteur « Niveau de détail » passe de **Région et pays** (tendances,
  indicateurs) à **Subdivisions** (alerte précoce par région, État ou province). L'ancien lien `?tab=ew` ouvre
  directement le niveau Subdivisions.
- **Monde entier, 17 régions** communes aux deux niveaux. Chaque pays appartient à une seule région, et les
  outre-mer sont rattachés à leur région géographique pour l'alerte précoce. Les anciennes zones Corne de l'Afrique
  et Sahel sont reprises dans « Afrique de l'Est et Corne » et « Afrique de l'Ouest et Sahel » (le Cameroun est en
  Afrique centrale).
- **Alerte précoce généralisée** : l'indice de convergence (0-100) compte désormais cinq composantes calquées sur les
  familles de facteurs des tendances :
  - climat et environnement (30 points) ;
  - terrorisme, conflits et criminalité (30) ;
  - société et politique (15, nouveau) ;
  - aléas, infrastructures et santé (10, nouveau) ;
  - crises humanitaires (15).

  Là où il n'y a pas de donnée humanitaire, l'indice est ramené sur 100. Les nouvelles séries mensuelles par
  subdivision (troubles civils et politiques ; aléas, pannes, cyber et épidémies) ont leurs graphiques dans la fiche.
- **Liens croisés** : chaque tendance liste les subdivisions les plus exposées selon la composante qui lui correspond,
  et un clic y descend. Chaque subdivision liste, elle, les tendances de son pays et de sa région.
- **Indicateurs structurels par pays** (nouveau), mis à jour automatiquement et sans clé :
  - FMI : croissance, inflation, dette publique, chômage ;
  - Banque mondiale : stabilité politique, efficacité des pouvoirs publics, État de droit, corruption ;
  - BCE : taux souverain à 10 ans et écart avec l'Allemagne.

  Des signaux apparaissent au-delà d'un seuil (récession, inflation forte, dette lourde, chômage élevé, forte
  instabilité, tension sur les taux). Pour une région, la liste des pays concernés est affichée.
- **Sources étoffées** :
  - bibliographie portée de 72 à 162 sources cotées ;
  - 14 familles de facteurs, dont la nouvelle famille « Crises humanitaires », et 34 facteurs (7 nouveaux :
    séismes, volcans et cyclones ; conflits armés ; sûreté maritime ; coupures d'Internet ; gouvernance ;
    insécurité alimentaire ; déplacements).

  Chaque facteur a au moins deux sources de suivi. Les indicateurs alimentés automatiquement sont marqués
  « intégré », et les licences sont signalées (ACLED, GTD : non intégrés sans licence ; services payants cités
  seulement).
- **Page de méthode** : nouvelles sections « Alerte précoce par subdivision » et « Indicateurs structurels »,
  couverture des 17 régions, badges « intégré ».

Pour le développeur :
- `config/foresight/regions/` : 17 régions (16 nouvelles, tendances vides). `foresight.regions()` les fournit à
  l'alerte précoce. `validate` contrôle qu'un pays n'appartient qu'à une région.
- `veille/early_warning.py` réécrit :
  - limites par pays dans `data/ew_units/<ISO2>.json`, avec un plafond de nouveaux pays par collecte et une
    priorité configurable ;
  - climat compact (`y0` + tableaux) ;
  - comptages mensuels par famille `[sec, res, unrest, pol, haz, infra, health]` sur tous les incidents vérifiés
    en mémoire ;
  - HDX HAPI plafonné par collecte ;
  - mémoire v3, migrée automatiquement depuis la v2 ;
  - sorties `early_warning.js` (index) et `early_warning/<région>.js` ;
  - `update(..., fetch)` renvoie un résumé par subdivision.
- `config/early_warning.json` : plus de `regions`, nouveaux paramètres `priority`, `boundaries_per_run`,
  `hapi_per_run`, `hapi_empty_refresh_days` ; `power_per_run` passe à 40.
- `veille/indicators.py` (nouveau) : mémoire `data/indicators.json`, API `update`, `assemble`.
- `foresight.build(..., ew, ind)` : `trend.units`, `scope.ew`, `scope.ind`.
- `method.json` 1.1 : famille `humanitarian`, champ `auto` sur les indicateurs, `roadmap` sans statut (couverture
  calculée).
- Front : `ew.js` réécrit et piloté par `foresight.js` (`mount`, `unmount`, `openUnit`) ; `AngorFS.openTrend`.
  Onglet `ew` retiré de `SPACES`. Cache du service worker : `angor-v10`.
- `collecte.py` : alerte précoce sur tous les incidents en mémoire (`all_events`), puis indicateurs, puis tendances.
- Tests : `test_early_warning.py` (8), `test_indicators.py` (5), `test_foresight.py` mis à jour ; test de fumée :
  niveau Subdivisions.

## v0.26 – Tendances de risques : méthode d'anticipation, Europe de l'Ouest et France (octobre 2026)

- **Nouvel onglet « Tendances »** (espace Anticipation, en premier) : les tendances de risques qui peuvent toucher
  l'entreprise et le voyageur, **région par région et pays par pays**. Premier périmètre : **Europe de l'Ouest**
  (12 tendances régionales) et **France** (11 tendances nationales). Les autres pays de la région héritent des
  tendances régionales (pointillés sur la carte) ; les 16 autres régions du monde sont planifiées.
- **13 familles de facteurs** : climat, géopolitique, politique, société, terrorisme et criminalité, cyber,
  économie, finances publiques, énergie, infrastructures, santé, démographie, technologies. 27 facteurs, chacun
  avec ses indicateurs et ses sources de suivi.
- **Chaque tendance** : vraisemblance (1 à 5, fourchettes de probabilité ICD 203 / PHIA), impact entreprise et
  impact voyageur (1 à 5), horizon (0–3 mois, 3–12 mois, 1–3 ans), dynamique, confiance ; signaux **datés et
  sourcés** ; indicateurs d'alerte ; scénario de rupture ; implications et recommandations ; secteurs exposés ;
  tendances liées (risques en cascade) ; évolution mensuelle du score.
- **Score** = vraisemblance × impact (1 à 25, cinq niveaux) ; **matrice** interactive ; **pression de risque**
  (0–100) par périmètre ; vue Global / Entreprise / Voyageur ; filtres par horizon et par famille.
- **Contrôle qualité automatique** : au moins 2 sources et 2 éditeurs indépendants par tendance, au plus 50 % de
  sources de cotation D–F, dates jamais dans le futur, échelles respectées, textes bilingues ; fiche signalée
  **« révision due »** après 30, 60 ou 120 jours selon l'horizon.
- **Signal en temps réel** : les incidents vérifiés d'Angor du périmètre (30 derniers jours contre les 90
  précédents) ; une hausse nette sur une tendance non jugée en hausse est signalée comme **surprise** à réexaminer.
- **Page publique « Méthode des tendances de risques »** (`methodologie.html`) : principes, cycle d'anticipation,
  facteurs et indicateurs, échelles, score, contrôle qualité et biais, repères tirés de l'AXA Future Risks Report
  2026, du WEF Global Risks Report 2026 et de l'Allianz Risk Barometer 2026, couverture, limites et bibliographie
  complète (72 sources cotées).

Pour le développeur :
- `veille/foresight.py` (chargement, `validate`, `score`, `live_signal`, `build`, `snapshot`, `public_method`,
  `update`), appelé par `collecte.py` après l'alerte précoce.
- Configuration : `config/foresight/method.json`, `sources.json`, `regions/weu.json`, `countries/FR.json`.
  Ajouter un pays = créer `countries/<ISO2>.json` (voir `doc/FORESIGHT.md`).
- Sorties : `docs/data/foresight.js` (`window.VS_FS`, réservé aux comptes validés) et `docs/data/foresight_method.js`
  (`window.VS_FS_METHOD`, public, ajouté à `vault.PUBLIC`). Historique mensuel des scores dans
  `store["state"]["foresight"]["history"]` (36 mois).
- Front : `docs/foresight.js` (`window.AngorFS`), onglet `trends`, styles `.fs-*` ; pont carte commun avec l'alerte
  précoce (`mapBridge`). Cache du service worker : `angor-v9`.
- `tools/check_foresight_sources.py` : vérifie les liens de la bibliographie (à lancer sur le PC).
- Tests : `tests/test_foresight.py` (13 tests).

## v0.25 – Sources étoffées, 56 langues, recoupement des sources et des contenus (octobre 2026)

- **Médias de référence : 797 → 1 528** dans 206 pays. Presse nationale et **régionale** en langue locale (ex.
  Mexique : Sinaloa, Guerrero, Michoacán, Tamaulipas… ; Nigeria : nord-est et nord-ouest ; Inde : Cachemire,
  Manipur ; Philippines : Mindanao ; Indonésie : Papouasie, Aceh ; Thaïlande : provinces du Sud ; Birmanie : Rakhine,
  Kachin ; France : grande presse régionale), agences, chaînes d'info, médias en exil (Russie, Biélorussie, Iran,
  Érythrée, Nicaragua…). Médias d’État cotés « D ». 63 langues de recherche corrigées (médias nordiques, baltes,
  d'Europe centrale, du Japon ou de Corée interrogés en anglais alors qu'ils publient dans leur langue).
- **56 langues** de mots-clés (21 → 56) pour chercher et trier les titres : japonais, coréen, vietnamien, hindi,
  népalais, tamoul, pachto, langues nordiques et baltes, tchèque, slovaque, hongrois, roumain, bulgare, macédonien,
  serbo-croate, slovène, albanais, grec, géorgien, arménien, azéri, ouzbek, mongol, malais, filipino, birman, khmer,
  swahili, haoussa. Google News : éditions locales pour 16 pays de plus (Japon, Corée, Viêt Nam, Thaïlande, Grèce,
  Roumanie, Hongrie, Tchéquie, Slovaquie, Bulgarie, Suède, Norvège, Lituanie, Lettonie, Slovénie, Inde en hindi).
  Apostrophes typographiques reconnues (« coup d’État »). Bilans lus dans ces langues (« två döda », « 3 morți »,
  « три человека погибли »).
- **Nouvelles sources officielles** : **EMSC** (deuxième réseau sismologique mondial, recoupe l'USGS) et **CDC**
  (avis sanitaires aux voyageurs par pays, niveaux 1 à 4).
- **Recoupement des sources** : une fiche compte désormais ses **sources indépendantes** – un même groupe de presse
  (EBRA, Schibsted, Gannett, ARD, RFE/RL…) ou un titre repris mot pour mot ne comptent qu'une fois. La cote de
  l'Amirauté s'appuie dessus (2 = au moins 3 sources indépendantes, ou une source officielle et une presse).
  Ligne « Recoupement » dans la fiche : nombre de sources indépendantes, types (capteur, officiel, presse…), reprises.
- **Recoupement des contenus** :
  - un séisme, un cyclone ou une éruption rapportés par la presse ou GDELT sont **rattachés à la mesure
    officielle** (USGS, EMSC, GDACS, NOAA, GVP) : une seule fiche, les articles en sources ;
  - un séisme chiffré qu'aucun réseau n'a mesuré est marqué **« Non confirmé par les capteurs officiels »**
    (crédibilité 4) ;
  - un **démenti** publié qui raconte la même histoire (« fake », « hoax », « démenti », « desmiente »…) marque
    l'événement **« Démenti signalé »** avec le lien (crédibilité 4) ;
  - USGS et EMSC en désaccord sur la magnitude (écart ≥ 0,5) : écart signalé.
- **Médias muets** : le robot compte, pour chaque média, les requêtes et les titres obtenus ; un média sans aucun titre
  après 30 requêtes (domaine erroné, site fermé) est listé dans « État des sources » → « Médias de référence ».
- **Annuaire des prestataires : 316 → 383 locaux, 107 → 153 pays**, 51 régionaux (États-Unis, Australie, Russie,
  Pologne, Irlande, pays nordiques et baltes, Europe centrale, Caraïbes, Mongolie, Laos, Botswana, Namibie,
  Palestine, Syrie, Maldives, Timor oriental…). Toujours « non vérifié – à contacter séparément » (niveau E).
- **Robot** : machine du robot de tests et du robot historique aussi figées sur Ubuntu 24.04 (modèles
  `tools/github-actions-*.yml`).
- Développeur : `veille/langs.py` ; `veille/corroborate.py` (`independence`, `sensor_check`, `denials`, `run`,
  `MEDIA_GROUPS`) ; `veille/connectors/emsc.py` ; `outlets.record`, `outlets.muted`, `collecte.outlets_health` ;
  `quality.credibility` (sources indépendantes, démentis, capteurs) ; `tools/outlets_src.py` (`AJOUTS_V25`,
  `LANGUE_V25`) ; `config/sources.json` (emsc, cdc_thn ; rotation outlets 90 requêtes, gnews 45) ; champs
  `corroboration`, `press_reports`, `unconfirmed`, `disputed`, `mag_spread`, `outlets_health` ; tests
  `tests/test_corroborate.py`, cas multilingues (`tests/test_press.py`), EMSC, médias muets et catalogue
  (`tests/test_sources.py`) ; doc `doc/DONNEES.md`, `doc/CONNECTEURS.md`, `doc/ARCHITECTURE.md`, `doc/TESTS.md`,
  README, aide ; cache hors ligne `angor-v8`.

## v0.24 – Contrôle d'entrée des événements : vérification a priori et permanente (octobre 2026)

- **Chaque nouveauté est vérifiée avant d'entrer sur la carte**, plus seulement au moment de l'affichage : fait
  physique (presse, GDELT), fiche plausible (position, date, titre), article réellement lu pour GDELT. Rien n'atteint
  la carte, les alertes e-mail et Telegram, les notes de risque ni Pulse sans ce feu vert.
- **GDELT** : une détection reste **en attente, hors carte**, tant que le titre de son article n'a pas été lu ; si
  l'article est illisible, elle n'apparaît pas (« invérifiable »). Les détections les plus récentes sont lues en
  premier.
- **Fiches invalides** (position impossible ou (0, 0), titre vide, date illisible, attentat daté dans le futur) :
  refusées à l'entrée, jamais gardées en mémoire. Une alerte météo ou une crue peut, elle, commencer dans les 10 jours.
- **Contrôle permanent** : toute la mémoire (95 jours) repasse le contrôle à chaque collecte. Une règle améliorée
  s'applique aussitôt aux fiches déjà connues. Seules les fiches modifiées sont relues (moins d'une seconde par
  collecte ; la première collecte après une modification des règles relit tout, environ 2 ms par fiche).
- **Avec l'IA** (si une clé est configurée) : l'IA dit aussi si le titre décrit un fait physique ; sinon il va au Fil.
- **« État des sources » → « Contrôle des événements »** : nouveautés de la dernière collecte et de la journée, état
  de la mémoire (retenus, contexte, écartés, en attente), alarmes, et les 40 derniers titres refusés avec leur motif.
  En mode analyste, **« Rétablir »** corrige un faux refus (décision exportée dans `verified.json`, appliquée à la
  collecte suivante). La décision de l'analyste passe toujours avant les règles.
- **Alarme** dans le journal du robot (`✘ Contrôle d'entrée`) quand une source voit plus de 85 % de ses nouveautés
  refusées (au moins 20) : flux devenu hors sujet, ou règle trop stricte.
- Développeur : `veille/triage.py` (`verdict`, `sanity`, `check`, `on_map`, `alarms`, `journal`, `payload`) ; champs
  `triage`, `physical`, `headline_failed` ; `enrich.add_headlines` renvoie le nombre d'articles lus (budget partagé
  entre nouveautés et attente) ; prompt IA (`physical`) ; `collecte.triage_reason` remplacé par le contrôle ; tests
  `tests/test_triage.py` ; doc `doc/DONNEES.md` (contrôle d'entrée), `doc/ARCHITECTURE.md`, `doc/TESTS.md` ; cache
  hors ligne `angor-v7`.

## v0.23 – Moins de doublons, seulement de vrais événements sur la carte (octobre 2026)

- **Un événement = un fait physique** qui peut toucher un voyageur ou un site. Les titres de sûreté qui n'en sont pas
  (arrestation et suites d'enquête, attentat déjoué ou fausse alerte, déclaration, condamnation, visite, démission,
  analyse ou statistique, rétrospective ou démenti, travaux de prévention et aides après une catastrophe, annonce
  militaire, signal diplomatique) restent dans le **Fil** avec l'étiquette « Contexte », mais **ne sont plus sur la
  carte**, y compris ceux déjà en mémoire. Sans clé d'IA, par mots-clés dans toutes les langues suivies.
- **Mesure** sur 546 titres réels classés à la main (dont 426 tirés des données en ligne) : précision du tri **94 %**
  (51 % en v0.22 sur le même jeu), rappel 100 %. Corrigé au passage : « transporté à l'hôpital » pris pour une
  arrestation, « Rapid Support Forces » pris pour un « soutien », violence électorale classée en signal diplomatique,
  bilans « un mort et deux blessés » et « kills 4 » non comptés, séisme « temblor » non reconnu, frappes aériennes
  écartées faute de mot de violence.
- **GDELT** : le vrai titre de l'article est relu ; les articles manifestement hors sujet (people, procès, tribunes) ne
  sont plus placés sur la carte.
- **Doublons** : regroupement « par histoire » avant la fusion habituelle. Même dépêche reprise plusieurs jours, même
  article placé dans deux villes, bilan mis à jour, titre Google News suivi d'un texte parasite, même crash classé dans
  deux catégories : une seule fiche, avec toutes les sources, la gravité la plus haute et le lieu le plus précis
  (sur les 1 500 événements en ligne du 5 octobre : 79 fiches rattachées, contre 50 avec la seule fusion par lieu).
- **Robot** : machine figée sur Ubuntu 24.04 (`ubuntu-latest` passe à Ubuntu 26 le 19 octobre 2026) dans les fichiers
  modèles `tools/github-actions-*.yml` ; recopier `tools/github-actions-collecte.yml` dans `.github/workflows/collecte.yml`.
- Développeur : `press.context`, `press.is_event`, `press.gdelt_noise` ; `dedupe.story_merge` et `dedupe._combine` ;
  `collecte.triage_reason` (tri **avant** le regroupement) ; champ `context` des articles du Fil ; `tools/eval_tri.py`
  mesure `is_event` ; seuils de `tests/test_press.py` relevés (précision ≥ 92 %, rappel ≥ 98 %) ; tests de contexte, de
  GDELT et de regroupement (`tests/test_press.py`, `tests/test_pipeline.py`) ; doc `doc/DONNEES.md` (tri et
  regroupement), `doc/TESTS.md`, `doc/ARCHITECTURE.md`, aide (Fil de presse) ; cache hors ligne `angor-v6`.

## v0.22 – Données réservées aux comptes validés, onglet Prestataires (octobre 2026)

- **Vraie protection des données** : en ligne, la carte complète (incidents détaillés, sources, fil, chronologies, notes de
  risque, Pulse, alerte précoce, rapports, fiches pays, calendrier…) n'est plus publiée sur le site. Le robot la dépose dans
  un compartiment **privé** de Supabase ; la base ne la donne qu'aux comptes validés (contrôle côté serveur, pas seulement
  à l'écran). `angor.fr/data/data.js` n'existe plus en ligne.
- **Visiteurs** : carte allégée (7 jours ; titre, catégorie, gravité, lieu, date). **Rapport pays et brief** : verrouillés
  sans compte validé (invitation à se connecter ou à créer un compte).
- **Hors ligne** : la dernière situation consultée par un compte validé reste disponible sur l'appareil, effacée à la
  déconnexion.
- **Onglet Prestataires** (barre de gauche ; menu « Plus » sur mobile) : tout l'annuaire avec recherche, pays, catégorie,
  portée **locaux / régionaux / mondiaux** (avec le nombre de chaque) et « vérifiés seulement » ; drapeaux cliquables (fiche
  pays) ; lien « Voir tous les prestataires du pays » depuis chaque fiche pays.
- Développeur : `veille/vault.py` (coffre, `guest.js`), `docs/vault.js` (chargeur, `AngorVault.ready / script / text`),
  `AngorAccount.storageText`, `AngorProviders.scopeOf / catalogue` ; compartiment `angor-data` et politique `angor_data_read`
  dans `supabase/schema.sql` ; Secret GitHub `SUPABASE_SERVICE_KEY` et ligne correspondante dans
  `tools/github-actions-collecte.yml` (à recopier dans `.github/workflows/collecte.yml`) – guide H10 ; tests
  `tests/test_vault.py` et e2e (coffre, onglet Prestataires).
- Restent publics : code et configuration (dépôt public), base historique, guides pays, Factbook, annuaire public.
- **Annuaire étoffé** : 316 prestataires locaux dans 107 pays et 47 régionaux (en plus des 23 internationaux), repérés et
  vérifiés sur leur site officiel (lien de vérification et date conservés dans `config/providers_directory.json`) :
  cliniques et hôpitaux privés, médecins et assistance sur place, ambulances aériennes, sécurité privée, chauffeurs,
  véhicules blindés, hélicoptères. Toujours « non vérifié – à contacter séparément » (niveau E) tant que le prestataire ne
  s'inscrit pas.
- **Nouvelles catégories** : « Cliniques et hôpitaux privés » et « Medical Care & Assistance » (médecin 24/7, visites,
  téléconsultation) ; le groupe santé devient « Soins médicaux et assistance ». Les régionaux déclarent leurs pays couverts
  (`countries`) : ils n'apparaissent plus que sur les fiches de ces pays. Onglet Prestataires : liste par pages de 60.

## v0.21 – Carte réservée aux comptes, nouveaux marqueurs, fond réaliste, justificatifs prestataires (octobre 2026)

- **Mode visiteur** : sans compte validé, seule la carte des évènements s'affiche (ni panneau, ni filtres, ni couches, ni fiches
  pays, ni détail). Un clic sur un marqueur ouvre une bulle résumée (catégorie, gravité, lieu, date) avec « Créer un compte » et
  « Se connecter » ; un compte en attente voit « Compte en attente de validation ». Les comptes validés retrouvent l'outil complet.
  Limite : masquage d'interface – les fichiers de données restent publics tant qu'ils ne sont pas servis depuis Supabase.
- **Marqueurs redessinés** : pastilles en relief (dégradé, anneau translucide, ombre), apparition animée, ondes concentriques pour
  les gravités élevées et critiques, point blanc pour les incidents de moins de 6 h, contour pointillé pour la détection automatique,
  effet au survol ; animations coupées si le système demande moins de mouvement.
- **Groupes** : nombre sur disque sombre et anneau découpé par gravité ; **au survol**, les catégories du groupe se déploient en
  étoile autour du nombre (icône, nombre, nom au survol), reliées par des traits ; clic = zoom sur ces seuls incidents (ou ouverture
  s'il n'y en a qu'un).
- **Fond « Réaliste (relief) »** : carte physique (relief ombré, teintes d'altitude, fonds marins) avec étiquettes d'atlas jusqu'au
  zoom 8, puis imagerie satellite ; calque pays plus transparent sur ce fond.
- **Justificatifs des prestataires** : nouveaux types (registre du commerce, licence ou autorisation professionnelle, assurance RC
  pro avec date de fin obligatoire, certification ISO…, CV des équipes clés, attestation fiscale ou sociale) et liste de contrôle
  avec points et état de chaque pièce. **Nouvelle grille** : les justificatifs pèsent 55 points sur 100 (sans eux, plafond à 45 et
  niveau D) ; l'extrait d'immatriculation est **obligatoire pour soumettre** la fiche, et sa validation pour la vérifier (règles
  appliquées par la base). Administration : bouton « Vérifier » bloqué tant que l'immatriculation n'est pas validée.
- Conditions de l'annuaire 1.1 (critères publiés) et politique de confidentialité 1.2 (CV des équipes des prestataires) : à accepter
  de nouveau à la connexion suivante.
- Développeur : **relancer `supabase/schema.sql`** (contrainte `provider_documents_kind_check`, `private.doc_active`, nouvelle
  `private.provider_score`, garde de soumission / vérification, recalcul des scores) ; `docs/providers-lib.js` (`DOC_KINDS`,
  `docActive`, `canSubmit`, `canVerify`) ; `app.js` (`GUEST`, `applyGuest`, `guestPopup`, `clusterIcon`, `showBurst`, `zoomToCat`) ;
  `compte.html?mode=signup` ; tests `test_providers.py` (types et obligations) et e2e (mode visiteur).

## v0.20 – Annuaire des prestataires de services aux voyageurs (octobre 2026)

- **Comptes « prestataire »** : à l'inscription, choix Client / Prestataire de services (jets privés, sécurité, sûreté,
  assistance médicale, chauffeurs, taxis, meet & greet… 25 catégories en 4 groupes, cumulables). Inscription et référencement
  gratuits, sans option payante.
- **Espace prestataire** (`prestataire.html`) : fiche d'identification et de services (identité légale, catégories, pays et villes,
  présentation FR/EN, contacts 24/7, tarifs fixes, assurance, agréments et certifications, justificatifs privés, photos, liens vidéo,
  site web, LinkedIn et autres liens), **score de qualité en direct** (0 à 100) avec la liste de ce qui manque, soumission à
  l'annuaire, demandes de devis et avis reçus avec droit de réponse.
- **Fiche publique** pour les clients validés : contacts, tarifs, garanties, photos, avis (un par client, sans contrepartie,
  contrôlés a posteriori) et formulaire de demande de devis.
- **Niveaux de fiabilité** A à E (vert → rouge) : A/B vérifié par Angor, C/D inscrit (selon la complétude), E repéré par Angor
  « non vérifié – à contacter séparément ». Classement = niveau puis score ; les avis n'y entrent pas.
- **Fiche pays (carte)** : « N prestataires de services disponibles » avant « À venir », catégories avec leur nombre, couleur du
  meilleur niveau disponible, liste au clic ; lien « Référencez-vous gratuitement ». Rapport pays : même annuaire, avec niveaux.
- **Administration → Prestataires** : vérification des fiches et des justificatifs (ouverture par lien temporaire), suspension,
  modération des avis ; badge « prestataire » dans la liste des utilisateurs.
- **Conditions de l'annuaire** (`annuaire.html`, acceptées par les prestataires) : critères de classement publiés (L111-7 Code de la
  consommation, règlement P2B), règles des avis, visibilité des informations ; CGU et politique de confidentialité en version 1.1.
- Développeur : **relancer `supabase/schema.sql`** (tables providers, provider_documents, provider_reviews, provider_requests,
  compartiments de fichiers, colonne profiles.account_type) ; `config/providers.json` (catégories, niveaux),
  `config/providers_directory.json` (prestataires repérés, remplace `tools/providers_src.py`), `veille/providers.py`,
  `docs/providers-lib.js` (grille de qualité identique à la base, vérifiée par `tests/test_providers.py`).

## v0.19.1 – Base des comptes durcie (conseiller de sécurité Supabase)

- Plus aucune fonction à privilèges exécutable sans connexion ; toutes fixent leur `search_path`.
- Fonctions des règles d'accès déplacées dans un schéma `private` non exposé par l'API (`public.is_admin()` /
  `is_approved()` restent, sans privilège, pour les fonctions Edge).
- `accept_legal` sans privilège : insertion autorisée par une règle d'accès, uniquement pour soi, sans pouvoir fixer la date.
- Effacement des données expirées planifié **dans la base** chaque nuit (pg_cron) au lieu d'être déclenché par le robot ;
  le robot n'envoie plus qu'un signe de vie (`ping()`) pour éviter la mise en pause du projet gratuit.
- Deux avertissements restent attendus (`admin_set_status`, `delete_my_account`), documentés dans le guide (H2).
- Développeur : **relancer `supabase/schema.sql`** ; test `test_schema_supabase_durci` ; `tools/supabase_stub.sql` imite les
  droits par défaut de Supabase.

## v0.19 – Informations légales, RGPD et préparation des comptes clients (octobre 2026)

- **Pages légales** (projet à compléter et relire) : mentions légales, CGU, CGV (professionnels et consommateurs : rétractation
  avec « Renoncer au contrat ici », résiliation en ligne, médiation, garantie légale), politique de confidentialité et cookies,
  accord de sous-traitance (art. 28 RGPD) pour les clients professionnels, sources et licences ; page d'accueil
  « Informations légales ». Identité de l'éditeur, prestataires, offres et versions dans **un seul fichier** :
  `config/legal.json` (champs vides signalés « [à compléter] », bandeau « Projet » tant que le statut n'est pas « en vigueur »).
- **Comptes** : case « J'accepte les CGU et j'ai pris connaissance de la politique de confidentialité » à l'inscription,
  preuve horodatée et versionnée (table `legal_acceptances`), nouvelle acceptation demandée quand une version change,
  colonne « Conditions » dans Administration, liens légaux sur toutes les pages.
- **Durées de conservation appliquées automatiquement** (`housekeeping()` appelée par le robot) : réponses aux safety checks
  12 mois, position 30 jours, demandes jamais validées 6 mois. Le même appel évite la mise en pause du projet Supabase gratuit.
- **Plus aucun appel à Google** : polices et drapeaux hébergés sur le site (`docs/vendor/fonts`, `docs/vendor/flags`).
- **Guide de mise en ligne, partie H** réécrite : projet Supabase pas à pas, réglages de connexion, e-mails en français
  (`supabase/templates/`) et serveur d'envoi européen, test du parcours client, sécurité et exploitation.
- Développeur : `veille/legal.py`, `veille/accounts.py`, `docs/legal.js`, `docs/legal.css`, `doc/RGPD.md` (registre des
  traitements, check-list avant commercialisation) ; **relancer `supabase/schema.sql`** ; `tools/supabase_stub.sql` pour tester
  le schéma sur un PostgreSQL local ; liens d'e-mail redirigés vers `compte.html` ; cache du service worker v3 ; tests
  `tests/test_legal.py` et pages légales dans le test de fumée.

## v0.18.1 – Classeur de revue en anglais (octobre 2026)

- **Version anglaise** du classeur : `python tools/build_risk_workbook.py --lang en` →
  `revue/Angor_risk_analysis_review.xlsx`. Mêmes onglets, réglages, simulateurs et résultats ; onglets, en-têtes,
  explications, listes déroulantes, textes des formules, notes de villes et noms de pays traduits. Les noms de médias,
  mots-clés, titres du jeu de test et identifiants restent dans leur langue d'origine.
- Développeur : traduction après construction (`tools/workbook_i18n.py`) à partir de la table
  `tools/risk_workbook_en.json` (≈ 1 000 textes ; nombres variables en `{0}`) ; `--missing` liste les textes à ajouter.
  Liens du sommaire désormais internes (ils pointaient vers le nom du fichier, cassés si on le renommait).
  Test : la version anglaise ne laisse aucun texte non traduit hors notes de villes.

## v0.18 – Classeur de revue de l'analyse des risques (octobre 2026)

- **Classeur Excel** `revue/Analyse_des_risques_Angor.xlsx`, produit par `python tools/build_risk_workbook.py` :
  19 onglets (échelles, catégories, règles de gravité, note pays, matrice des menaces, Pulse, cotation, médias,
  sources, mots-clés, jeu de test, fiabilité et alertes, alerte précoce, go / no-go, recommandations, villes,
  santé, journal des décisions). Chaque onglet montre la **valeur actuelle** lue dans le code et une colonne
  jaune pour la proposition de l'analyste ; cinq **simulateurs** en formules Excel reproduisent les calculs
  (note pays, matrice des menaces, Pulse, alerte précoce, go / no-go) pour tester un réglage avant de le retenir.
- Développeur : `revue/` est ignoré par Git (choix de méthode non publiés) ; un classeur existant n'est jamais
  écrasé (le nouveau prend la date, sauf `--force`) ; `openpyxl` ajouté à `requirements-dev.txt` ;
  test `tests/test_risk_workbook.py` (les réglages affichés sont bien ceux du code).

## v0.17 – Audit du code et documentation technique (octobre 2026)

- **Documentation technique** complète dans `doc/` : architecture, contrats de données, connecteurs, site,
  exploitation, tests, dette technique. Règles de contribution dans `CONTRIBUTING.md`, historique déplacé ici.
- **Tests automatiques** : 32 tests unitaires sans réseau (`pytest -q`), test de fumée du site sur ordinateur et
  mobile (`tests/e2e/`), analyse statique (`ruff`), lancés à chaque envoi (`.github/workflows/tests.yml`).
- **Corrections trouvées par l'audit** :
  - « Suicide bombing kills 12… » était écarté comme un drame privé (mot « suicide ») : les attentats-suicides sont de nouveau retenus ;
  - la carte du rapport pays plantait pour les pays ayant des incidents récents (ordre d'initialisation Leaflet) ;
  - sans données publiées, la fiche pays et l'espace Trafic provoquaient une erreur ;
  - imports inutiles et clés en double supprimés.

## v0.16 – Trafic sur la carte

- **Avions** : `veille/traffic.py` lit adsb.lol (ODbL, sans inscription) à chaque collecte → `docs/data/traffic.js` : militaires du monde entier, codes de détresse 7500/7600/7700, tous les vols de 7 zones d'intérêt. Instantané (30 min), car l'API refuse les appels directs depuis un navigateur.
- **Navires** : Baltique en direct depuis le navigateur (Digitraffic, AIS ouvert, CC BY 4.0), actualisé chaque minute.

## v0.15 – Analyses multi-catégories et espace Trafic

- **Analyses** : plusieurs catégories cochables à la fois ; l'évolution affiche une courbe par sélection, superposées pour comparer.
- **Espace Trafic** (préparé) : onglets Aérien et Maritime, liens vers Flightradar24, ADS-B Exchange, adsb.lol, airplanes.live, MarineTraffic, VesselFinder et MyShipTracking calés sur la vue de la carte, aperçu intégré quand le service l'autorise, zones d'intérêt (Bab el-Mandeb, Ormuz, Suez, mer Noire…). Flux sur la carte à brancher via `config/settings.json` → `traffic` (clés dans les secrets).

## v0.14 – Dossier pays et carte

- **Période** : menu déroulant (24 h → tout l'historique, période personnalisée).
- **Carte** : plus de zones noires au déplacement (rendu étendu autour de l'écran) ; thème sombre « Angor Night » (mers bleu nuit, terres ardoise, relief Natural Earth) et couleurs de risque lumineuses.
- **Rapport pays refondu** (`docs/report.html`, `report.js`, `dossier.css`) : couverture, synthèse, sûreté détaillée par menace avec le texte FCDO, villes, voyage, santé et secours, calendrier… PDF A4 avec pied de page numéroté.
- **Données** : `veille/fcdo.py` (texte FCDO découpé en rubriques, OGL v3), `veille/country_detail.py` → `docs/data/country/<ISO>.js` (villes Natural Earth, aéroports OurAirports, numéros d'urgence worldhotlines.org, santé `config/health.json`, notes `config/city_notes.json`), motifs des avis américains (`reasons`).

## v0.13 – Lot 1 : crédibilité et ergonomie

- **Quatre espaces** (Veille, Pays, Mes sites, Anticipation) avec sous-onglets, sur ordinateur et sur mobile.
- **Mode fiable** par défaut : détections automatiques cotées D/E/F masquées tant qu'elles ne sont pas recoupées.
- **Recherche unique** : pays, villes, vos sites, incidents, rapports.
- **Fiches d'alerte** : une ligne « pourquoi c'est important » (distance au site, crise, pays suivi, recoupement…), un seul badge.
- **Dédoublonnage** : fusion des fiches d'une même source (presse sur plusieurs jours, alertes NWS/Meteoalarm par zone).
- **Géolocalisation** : ville cherchée dans le chapeau, puis province (`veille/admin1.py`, geoBoundaries) ; incidents GDELT régionaux précisés par le titre de l'article.
- **Langue** devinée pour chaque titre (écriture, mots-outils) : la traduction automatique en profite.
- **Fiabilité mesurée** : `tests/gold_tri.csv` (120 titres étiquetés) et `python tools/eval_tri.py --erreurs` ; qualité des sources apprise des décisions de l'analyste (`quality.learn`).
- **Boucle analyste** : boutons Valider / Fausse alerte dans chaque fiche, enregistrement direct dans `config/verified.json`.
- **Alerte précoce** : validation a posteriori sur 40 mois (dont Soudan 2023), affichée dans « Méthode ».

## v0.12 – Actualiser et traduire

- **Bouton ⟳** : recharge les dernières données ; pour un utilisateur validé, lance une collecte immédiate via la fonction Supabase `supabase/functions/trigger-collect` (jeton GitHub côté serveur, garde-fous anti-abus). Guide, partie J.
- **Traduction automatique** des titres (alertes, fil, rapports) : robot (IA, champs `title_fr` / `title_en`) quand la clé Anthropic est branchée, sinon traduction sur l'appareil (API Translator de Chrome / Edge), sinon lien Google Traduction.
- Correctif : le service worker gardait d'anciennes versions des bibliothèques (icônes manquantes) ; icône Rapports en forme de livre.

## v0.11 – Rapports, alerte précoce et sources

- **Tri du contenu renforcé** (`veille/press.py`) : une « attaque » n'est retenue que si elle est violente et pertinente (bilan lourd, lieu public ou cible institutionnelle, groupe armé, enlèvement) ; écartés : sport, métaphores (« Google attaque… »), animaux, accidents domestiques, feux d'artifice, suites judiciaires et hommages, menaces sans suite, séismes faibles déjà couverts par l'USGS.
- **Sources** : ≈ 45 nouveaux flux (presse Afrique, Amérique latine, Asie, Moyen-Orient, Ukraine, presse régionale française, ONU), avertissements de l'Auswärtiges Amt (calque « Allemagne »), bulletins officiels NOAA NHC, tsunamis PTWC/NTWC, Smithsonian GVP, Copernicus EMS, ECDC (`veille/connectors/official_rss.py`, `de_advisories.py`). Flux RSS téléchargés en parallèle. Le compteur affiche le volume réel surveillé (flux + médias du catalogue + canaux Telegram + producteurs de rapports).
- **Onglet Rapports** (`veille/reports.py`, `config/reports.json`) : dernières publications d'une trentaine de think tanks, ONG et organisations internationales, avec pays, régions et thèmes détectés ; rapports récents dans la fiche pays. Ajout manuel possible (`"manual"`).
- **Onglet Alerte précoce** (`veille/early_warning.py`, `docs/ew.js`, `config/early_warning.json`) : par unité administrative (Corne de l'Afrique, Sahel – lac Tchad), précipitations, température et humidité du sol (NASA POWER), incidents et conflits liés aux ressources, insécurité alimentaire IPC et déplacés (HDX HAPI), indice expérimental de convergence des risques.

## v0.10 – Comptes, safety check et application mobile

- **Mobile** : barre de navigation en bas, fiches en bas d'écran, couches repliables ; installable comme application (PWA : `docs/manifest.webmanifest`, `docs/sw.js`), consultable hors connexion.
- **Comptes** (`docs/compte.html`) : inscription par e-mail et mot de passe, **validation par un administrateur**, profil, préférences synchronisées entre appareils, sites et trajets, notifications, suppression du compte.
- **Administration** (`docs/admin.html`) : validation, refus, suspension et rôles ; création et suivi des **safety checks** (tous, un pays, un rayon autour d'un lieu ; option organisation), avec notifications Web Push et tableau des réponses.
- **Catégorie Diplomatie / politique** : élections, démissions, sanctions, expulsions de diplomates ; hors note de risque et hors Pulse.
- Serveur : Supabase (offre gratuite) – `supabase/schema.sql` (tables et règles d'accès RLS) et `supabase/functions/safety-push`. Mise en place : `GUIDE_MISE_EN_LIGNE.md`, partie H. Sans configuration, l'outil fonctionne sans compte.

## Versions antérieures

- **v0.9.1** : presse de 25 pays à risque (216 médias, 21 langues), cotation par média, tri des faits divers et du judiciaire.
- **v0.9** : trajets surveillés, chronologies de crise, agenda, go / no-go guidé, aide intégrée, socle IA.
- **v0.8** : Pulse, brief de mission, « Vérifié Angor » et cotation de l'Amirauté, point quotidien Telegram, liens partageables, alertes NWS / Meteoalarm / CISA.
- **v0.1 – v0.7** : carte, connecteurs de base (USGS, GDACS, NASA, OMS, GDELT, avis officiels), note de risque pays, rapport pays, fil de presse, base historique.
