# Tests

| Niveau | Commande | Durée | Réseau |
|---|---|---|---|
| Analyse statique | `ruff check veille collecte.py historique.py tools tests` | 1 s | non |
| Tests unitaires | `pytest -q` | < 1 s | non (bloqué par `tests/conftest.py`) |
| Qualité du tri de presse | `python tools/eval_tri.py [--erreurs]` | 1 s | non |
| Qualité du tri par IA (jeu de contrôle) | `python tools/eval_ia.py [--erreurs]` | 1 min | oui (≈ 0,05 $) |
| Test de fumée du site | `cd tests/e2e && npm install && npx playwright install chromium && npm test` | 1 min | non (Internet coupé dans le test) |
| Parcours d'usage (v0.178) | même commande (`usage.mjs`, après `smoke.mjs`) : données et compte fictifs, date fixe ; pré-alerte par zone, accueil par métier, suivi d'un incident, contenu piégé, anglais, 10 pages en 390 px | 1 min | non |
| Collecte réelle | `python collecte.py --only <source>` | variable | oui |

Les trois premiers et le test de fumée tournent automatiquement à chaque `push` (`.github/workflows/tests.yml`).

## Tests unitaires (`tests/`)

| Fichier | Couvre |
|---|---|
| `conftest.py` | Blocage du réseau, fabrique d'événements `make()`, pays (`countries`) |
| `test_model_geo.py` | Format d'événement, dates, taxonomie, localisation des pays, distances |
| `test_press.py` | Tri de la presse : titres à garder / à écarter (cas réels), gravité, langue, seuils sur le jeu étiqueté, cas des audits de production v0.28 et v0.29 (hors échantillon), localisation (ignorée sans le dictionnaire GeoNames) |
| `test_early_warning.py` | Alerte précoce mondiale : régions communes (couverture, pas de doublon, anciennes zones reprises), outre-mer, climat compact et migration, indice à cinq composantes, comptage par famille, sorties par région, priorité de chargement, liens avec les tendances |
| `test_indicators.py` | Indicateurs structurels : lecture FMI, Banque mondiale, BCE, signaux de seuil, fonctionnement hors ligne |
| `test_prix_pam.py` | Prix des marchés du PAM via HDX HAPI (v0.57) : séries par marché, unité et monnaie, médiane par pays, séries trop anciennes ou trop peu nombreuses, filtre carburants, signaux de flambée, pagination, identifiant d'application (configuration ou variable d'environnement), réponse invalide, libellés de la page |
| `test_import_sites.py` | Import des sites en CSV (v0.104), sous Node : séparateurs, guillemets, encodage, coordonnées impossibles ou inversées, homonymes, doublons, adresses françaises seulement sur demande ; dictionnaire `villes.js` |
| `test_alertes_sites.py` | Alertes près des sites par compte (v0.100) : réglages par défaut et inattendus, gravité, familles, point d'intérêt, trajet, une seule fois et sans rattrapage, un e-mail par heure sauf critique, regroupement, pannes et plafond, rien de nominatif en mémoire ni au journal, mêmes règles pour les webhooks, page « Mon compte » |
| `test_webhooks.py` | Teams, Slack, webhook (v0.83) : adresses acceptées et refusées (autre domaine, réseau interne), formats et échappement, alertes une seule fois et sans rattrapage, gravité minimale, synthèse, pannes et reprise, pause après 5 échecs, rien de secret au journal ni en mémoire, droits de la table, page « Mon compte » |
| `test_jeu_test.py` | Jeu de test relu à la main (v0.84) : tirage varié, reproductible, sans doublon ni titre déjà étiqueté, motifs de doute, mesures et intervalles de confiance, une mesure par mois et recul signalé, aller-retour du classeur Excel (lignes en erreur refusées, jamais d'écrasement, titre jamais lu comme une formule), affichage et traductions |
| `test_refugies_hcr.py` | Réfugiés et demandeurs d'asile du HCR via HDX HAPI (v0.59) : totaux par pays d'accueil et d'origine, groupes retenus (réfugiés, situation assimilée, demandeurs d'asile, autres besoins de protection ; pas les déplacés internes), ventilations par sexe ou par âge sans double compte, chiffres de mi-année, données trop anciennes, origine inconnue, signaux d'afflux et de départs, pagination par groupe, relecture mensuelle, réponse invalide ou vide, volet sauté sans identifiant, libellés de la page |
| `test_foresight.py` | Tendances de risques : configuration publiable, scores et niveaux, pression, contrôle des sources (nombre, éditeurs, cotation), dates et échelles, signal en temps réel, vues pays et région, révision due, historique mensuel, méthode publique |
| `test_corroborate.py` | Recoupement : reprises et groupes de presse, rattachement d'un récit de presse à la mesure USGS, séisme non confirmé, démenti, crédibilité |
| `test_connectors.py` | Flux propres des médias (découverte, lecture, robots.txt) ; filtres des flux (v0.28) : NWS (produits sans valeur, évacuations), Meteoalarm (mer, brouillard), NHC (un bulletin par cyclone, identifiant stable), GDELT (occupation de territoire, capitale en tête de dépêche), tri GDELT |
| `test_verification_france.py` | Séance autonome du 07/12 (v0.50) : vérification des 6 chaînes France (vrais titres en français, allemand, espagnol, italien, néerlandais ; faux positifs « delays », « Rafale », « gale », « Blanche-Neige », « inondé de messages », « landslide victory »), au moins 20 mots et les langues frontalières par chaîne ; NOAA CPHC (un bulletin par cyclone, position, confirmation de `TEMPETE_MONDE`) |
| `test_robots.py` | robots.txt : règles (groupe du robot, règle la plus longue, jokers), statuts 4xx / 5xx, mémoire d'une semaine, exemption, aucune requête vers une adresse interdite |
| `test_triage.py` | Contrôle d'entrée a priori et permanent : verdicts, fiches invalides, GDELT en attente, avis de l'IA, décision de l'analyste, journal, alarme, priorité des titres GDELT récents |
| `test_pipeline.py` | Dédoublonnage (dont regroupement par histoire, mots rares, même cible, GDELT et presse), tri avant regroupement, cotation de l'Amirauté, note de risque |
| `test_sources.py` | XML abîmé, découpage FCDO, numéros d'urgence, motifs des avis américains (réponse simulée), trafic |
| `test_country_detail.py` | Choix des villes, santé, activité, validité de `config/city_notes.json` |
| `test_providers.py` | Catégories et annuaire, fusion inscrits / repérés (même site = une seule ligne), lecture Supabase simulée, grille de qualité identique (SQL, JS, page publiée) |
| `test_legal.py` | Pages légales (références valides vers `config/legal.json`), champs manquants, absence d'appel à Google Fonts / flagcdn, liens légaux, entretien Supabase |
| `test_help_en.py` | Aide en anglais : chaque texte de `aide.html` a sa traduction dans `tools/aide_en.json`, `help.html` est à jour (`python tools/build_help_en.py`), mêmes ancres, lien d'aide selon la langue |
| `test_radar.py` | Radar hebdomadaire : rattachement des 250 pays, semaine gelée, paquet (tri, avertissements, changements d'avis), contrôles (vert injustifié, source après clôture, anglais américain, numérotation), API simulée (pause, repli des outils, plafond, réponse illisible), contrôle indépendant, HTML, étiquettes de carte, Word valide, fiches réduites (trois modes, aucune fiche perdue), e-mail, chaîne complète brouillon → diffusion unique |
| `test_chains.py` | Chaînes de risque (v0.33) : configuration contrôlée en Python et en JS, rampes, ET / OU / k parmi n / séquence / durée minimale (node), explication et frise par jour, exposition (minimum de points) et impacts projetés, chaîne réservée aux aéroports, lecture Open-Meteo par lots simulée (lot en échec sauté), vigilances par département et Vigicrues par distance, grève du contrôle aérien, étape complète avec mémoire de 3 h, jamais bloquante |
| `test_coordination.py` / `test_coordination_robot.py` (faisceaux composés) | Chaînes de risque, étape 2 : chaîne en pré-alerte → faisceau composé en pré-alerte, pourquoi critère par critère, hausse de la chaîne × intensité ou hausse apprise, « à surveiller », résultat périmé ignoré, faisceaux composés conformes à `config/foresight/chains/` ; robot : un seul signal par scénario (même famille), `evidence.chain`, message Telegram « Pourquoi », `data/chains.json` absent ou abîmé sans effet |
| `test_cidrap_sante.py` | Flux CIDRAP (v0.62) : déclaration, option `drop` du connecteur `rss` (recherche, vaccins, fins d'épidémie écartés ; vrais incidents gardés), classement santé ; vérification multilingue de `EPIDEMIE_DEPLACEMENTS` (20 langues) et faux amis (« outbreak of violence », grippe aviaire des volailles, « declared over ») |
| `test_tw_cdc.py` (v0.51) | CDC de Taïwan : un incident `health` par pays (codes ISO à 2 ou 3 lettres, subdivisions), gravité par maladie, heure de Taipei, NFKC, ancien nom de la COVID ignoré, message sans pays dans le Fil, avis aux voyageurs (dernier avis par maladie et pays, levées), cotation A, preuve pour la chaîne santé ; fusion des fiches santé limitée à une même maladie (lexique multilingue, « mers » ≠ MERS) |
| `test_jtwc.py` | Cyclones du JTWC (v0.58) sur réponses simulées : un cyclone = une fiche à identifiant stable, position, vent et déplacement lus dans le texte de l'avis, gravité selon le vent (≥ 64 kt, ≥ 96 kt), zones « Invest » et alertes de formation écartées, bassins E et C laissés à la NOAA, lien relatif complété, avis illisible sans bloquer les autres, jour « 31/2100Z » lu le 1er du mois, cotation A et capteur, preuves pour la vérification de `TEMPETE_MONDE` |
| `test_inmet.py` | INMET, Brésil (v0.53) : niveaux (jaune ignoré, orange 3, rouge 4), phénomènes, États reconnus dans les noms de mésorégions (« Mato Grosso do Sul » avant « Mato Grosso », « Vale do Paraíba » n'est pas la Paraíba), heure de Brasília, centre du polygone CAP, avis expiré ou annulé écarté, repli sur l'État puis sur le pays, flux illisible, avis exclu de la vérification des prévisions et du rattachement de la presse |
| `test_geophysique_asie_pacifique.py` | Réseaux géophysiques nationaux (v0.61) : GeoNet (niveaux d'alerte volcanique ≥ 2, date du premier passage au niveau gardée en mémoire, code couleur aviation, séismes MMI ≥ 5, service en panne sans bloquer l'autre) et BMKG (intensité MMI par localité, tsunami, objet seul au lieu d'une liste) sur réponses simulées ; fusion avec l'USGS ; article de presse d'un séisme modéré rattaché à BMKG au lieu d'être marqué « non confirmé » |
| `test_risk_workbook.py` | Classeur de revue des risques : onglets, réglages identiques au code, simulateurs en formules, pas d'écrasement, version anglaise complète |
| `test_rapport_v0211.py` | Rapport demandé dans l'onglet : réglages refusés, zones, mêmes dates page et robot, envoi automatique, thème, mise en page en trois langues, plafond, crédit épuisé, envoi retenu, adresses effacées |
| `test_pannes_electricite.py` | Chaîne `PANNE_ELECTRIQUE` (v0.60) : configuration, mots de vérification identiques aux mots des variables, jours de panne par pays (Cloudflare Radar `power`, presse « infrastructure »), panne nationale, vérification « catégorie ET mot » (`mots_requis`) en 19 langues et faux positifs (déraillement, « itinéraire de délestage », « media blackout »), tri de la presse des délestages, de bout en bout (node) |
| `test_vie_chere.py` | Chaîne `VIE_CHERE_TROUBLES` (v0.63) : configuration, famille « économie » sur la page et traduite, variables de prix du PAM et de troubles par pays, collecte qui transmet les indicateurs, vérification « troubles ET mot de vie chère » en 20 langues et faux positifs (heurt électoral, prix sans trouble, « stock price »), de bout en bout (node : ni les prix seuls ni les troubles seuls ne déclenchent) |
| `test_menace_maritime.py` | Chaîne `MENACE_MARITIME` (v0.64) : configuration, mots de vérification identiques aux mots des variables, 29 points `port` réservés à cette chaîne, famille « maritime » sur la page et traduite, variables à 300 km (NGA, presse, exclusions : camion-citerne, attaque à terre, incident placé au centre du pays), vérification en 20 langues et faux positifs (Detroit, pirates informatiques, prison), de bout en bout (node) |
| `test_ncdc_telegram.py` | Canal Telegram du NCDC (v0.63) : déclaration, options `keep` et `drop` du connecteur `telegram` (bulletins gardés, prévention écartée, témoin sans filtre), robots.txt, cotation A |

Règles :
- Un bug corrigé = un test qui l'aurait détecté (voir les cas commentés dans `test_press.py`).
- Pas d'appel réseau : simuler la réponse avec `monkeypatch.setattr(module.http, "get_json", ...)`.
- Tests rapides et déterministes (date fixe `NOW` dans `conftest.py`).

## Jeu étiqueté du tri (`tests/gold_tri.csv`)

1 472 titres réels classés à la main (garder 1/0, catégorie attendue), dont 426 tirés des données en ligne en v0.23, 95
en v0.28 (audit de 7 jours d'angor.fr, commentaire « prod 2026-10 »), 436 au second audit (931 titres du 23 octobre
2026, commentaire « prod 2026-10-23 ») et 395 au contrôle hors échantillon de la v0.29 (titres du 24 octobre,
commentaire « prod 2026-10-24, hors échantillon »).
« Garder » = un fait physique qui peut toucher un voyageur ou un site ; arrestations, procès, hommages, déclarations,
analyses, rétrospectives, annonces, prévisions, alertes sans dégâts et travaux de prévention valent 0 (ils restent dans
le Fil). `tools/eval_tri.py` mesure précision, rappel et justesse de la catégorie avec `press.is_event` ;
`test_press.py` impose des seuils minimaux (précision ≥ 88 %, rappel ≥ 98 %). Mesures v0.29 sur 1 472 titres :
précision 89 %, rappel 99 %, catégorie 98 %.

**Pourquoi le seuil de précision est passé de 94 % à 88 % (v0.29)** : les 395 titres ajoutés sont plus difficiles
(prévisions, annonces, faits mêlés de suites), et surtout ils ont montré que la mesure précédente était flatteuse. Les
règles v0.28, mesurées à 95 % sur ce jeu, n'atteignaient que **54 %** sur 559 titres neufs de la carte. Un chiffre mesuré
sur le jeu qui a servi aux réglages ne dit pas la précision réelle : à chaque audit, étiqueter d'abord un lot de titres
**neufs**, mesurer, puis seulement corriger (`tools/eval_tri.py --erreurs` liste les écarts).

## Jeu de contrôle (`tests/controle_tri.csv`, v0.31)

300 titres tirés au hasard (graine fixe) parmi les 1 027 titres de presse de la carte publique du 23 au 30 novembre
2026 (v0.29 en ligne), étiquetés à la main avec la même définition que le jeu de réglage. **Ce jeu ne sert jamais à
régler les mots-clés ni les consignes de l'IA** : il mesure seulement (`test_ai.py` vérifie qu'aucun titre n'est commun
avec `gold_tri.csv`). Il ne contient que des titres que les mots-clés avaient mis sur la carte : il mesure la
précision, pas les incidents manqués.

Mesures (mots-clés v0.29) : **précision 65 %** (196 vrais incidents sur 300), catégorie juste 93 %, pays juste 96 %.
Après la règle « l'aléa naturel l'emporte sur le verbe frapper » (v0.31) : catégorie 94 %. Précision de l'IA sur ce même
jeu : `python tools/eval_ia.py` (réponses gardées dans `data/eval_ia_cache.json`, rien n'est refacturé au second passage).

## Jeu de test relu à la main (`config/jeu_test.csv`, v0.84)

Complète le jeu de contrôle : il mesure aussi la **gravité**, le **pays** et le **lieu**, les fiches GDELT et officielles, et ce
qu'Angor **écarte à tort**. Étapes : `python tools/jeu_test.py tirer` (après une collecte complète) → corriger le classeur →
`python tools/jeu_test.py importer revue/Jeu_de_test_AAAA-MM.xlsx` → publier `config/jeu_test.csv`. Le robot mesure ensuite
tout seul ; `python tools/jeu_test.py mesurer` donne les chiffres et tous les écarts à l'écran.

Deux règles : **ce jeu ne sert jamais à régler les mots-clés ni les consignes de l'IA** ; les fiches étant choisies pour leur
variété et non au hasard, ses taux ne décrivent pas l'ensemble des fiches (le jeu de contrôle, lui, est tiré au hasard).
Les titres ignorés par les mots-clés dès la lecture des flux n'entrent pas en mémoire : ils échappent aux deux jeux.

## Test de fumée du site (`tests/e2e/smoke.mjs`)

Ouvre chaque page (carte, rapport pays, brief, aide, compte, pages légales) sur ordinateur et sur mobile, parcourt les
espaces, la période, les analyses et le trafic, et échoue à la moindre erreur JavaScript ou si une page déborde
horizontalement. Il fonctionne sans données (`docs/data/` vide) comme avec une collecte locale.
Il a révélé à sa création une erreur réelle (carte du rapport pays initialisée dans le mauvais ordre).

## Schéma Supabase sur un PostgreSQL local

Pour vérifier `supabase/schema.sql` sans compte Supabase (PostgreSQL 15 ou plus) :

```bash
createdb angor_test
psql -d angor_test -v ON_ERROR_STOP=1 -f tools/supabase_stub.sql -f supabase/schema.sql   # deux fois : le script doit être relançable
```

`tools/supabase_stub.sql` imite le schéma `auth`, les rôles `anon` / `authenticated` et `auth.uid()` (utilisateur simulé par
`select set_config('request.jwt.claim.sub', '<uuid>', false); set role authenticated;`). Vérifier au minimum : un utilisateur ne
lit que ses lignes, une acceptation pour autrui ou antidatée est refusée, `anon` ne peut exécuter que `ping()`,
`private.housekeeping()` efface les données expirées (pg_cron n'existe pas en local : le lancer à la main).
