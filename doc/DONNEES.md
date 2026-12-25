# Contrats de données

Le robot et le site ne communiquent **que** par les fichiers de `docs/data/`. Toute modification d'un champ
listé ici est une modification d'interface : mettre à jour ce document, le producteur, **tous** les
consommateurs (recherche : `grep -rn "NOM_DU_CHAMP" docs/*.js`) et les tests.

Les fichiers publiés sont des scripts (`window.VS_XXX = {…};`) plutôt que du JSON : ils se chargent avec une
simple balise `<script>`, y compris en ouvrant `docs/index.html` depuis le disque, sans serveur.

## 1. Événement (format standard)

Produit par `veille/model.py → make_event`, complété au fil de la chaîne. C'est le seul format que la carte connaît.

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `id` | str | oui | Identifiant stable, préfixé par la source (`usgs:…`, `press:…`) : sert au dédoublonnage et à la purge |
| `source` | str | oui | Nom affiché de la source principale |
| `sources` | list[{name, url}] | oui | Toutes les sources ayant rapporté l'événement (après fusion), 25 au plus |
| `category` | str | oui | Clé de `model.CATEGORIES` (`attack`, `unrest`, `earthquake`…) ; inconnue → `other` |
| `severity` | int 1–4 | oui | Faible, modérée, élevée, critique |
| `title` | str | oui | Titre d'origine (langue de la source) |
| `title_fr`, `title_en` | str | non | Traductions produites par l'IA quand la clé est branchée |
| `lang` | str | non | Langue détectée du titre (`fr`, `en`, `es`…) |
| `summary` | str | non | Résumé court (jamais l'article complet) |
| `headline` | str | non | Titre de l'article lié (GDELT, `enrich.py`) |
| `date` | ISO 8601 UTC | oui | Date de l'événement (dernière mise à jour si fusionné) |
| `start` | ISO 8601 UTC | oui | Début (le plus ancien des événements fusionnés) |
| `first_seen` | ISO 8601 UTC | — | Première détection par le robot |
| `lat`, `lon` | float (4 décimales) | oui | Position |
| `precision` | `exact` \| `city` \| `region` \| `country` | oui | Précision de la position |
| `place` | str | non | Lieu lisible |
| `country` | ISO2 | non | Pays (calculé par point dans polygone si absent) |
| `url` | str | oui | Lien vers la source |
| `confidence` | `high` \| `medium` \| `low` | oui | Confiance (multi-source = `high`) |
| `tags` | list[str] | oui | `press`, `auto-detected`, `ai`, `multi-source`, `verified`… |
| `merged` | list[str] | — | Identifiants absorbés par le dédoublonnage |
| `triage` | dict | — | Verdict du contrôle d'entrée (mémoire du robot, v0.24) : `status` (ok, context, noise, invalid, pending, unverifiable), `reason`, `since` (date du verdict), `sig` (empreinte règles + contenu) |
| `physical` | bool | — | Avis de l'IA : fait physique confirmé (titres analysés par l'IA) |
| `headline_failed` | bool | — | GDELT : aucun article lisible (page bloquée, sans titre) |
| `corroboration` | dict | — | Recoupement (v0.25) : `independent` (sources indépendantes), `outlets` (médias), `copies` (reprises d'une même dépêche ou d'un même groupe), `kinds` (types : capteur, officiel, presse, détection automatique, réseaux sociaux) |
| `press_reports` | int | — | Fiche officielle (USGS, GDACS…) : articles de presse qui lui ont été rattachés |
| `unconfirmed` | str | — | `capteurs` : séisme chiffré rapporté par la presse sans mesure officielle correspondante (crédibilité 4) |
| `disputed` | dict | — | Démenti publié (titre, lien, média, date) : crédibilité 4 jusqu'à la décision de l'analyste |
| `confirmed_by` | [str] | — | Coupure d'internet (v0.41) : autres réseaux de mesure qui l'ont vue (fiche IODA confirmée par « Cloudflare Radar ») |
| `mag_spread` | [float, float] | — | Séisme vu par deux réseaux (USGS, EMSC) avec un écart de magnitude ≥ 0,5 |
| `admiralty` | str `A1`–`F6` | — | Cotation de l'Amirauté (`quality.py`) |
| `verified` | dict | — | Validation de l'analyste (`config/verified.json`) |

## 2. Fichiers publiés (`docs/data/`)

| Fichier | Variable | Producteur | Rythme | Consommateurs |
|---|---|---|---|---|
| `data.js` | `VS_DATA` | `collecte.py` → `publish.write_outputs` | 30 min | toutes les pages |
| `events.geojson` | — | `publish.write_outputs` | 30 min | réutilisation externe (« API » statique) |
| `archive/AAAA-MM.js` | `VS_ARCHIVE[mois]` | `publish.write_archives` | 30 min | `app.js` (périodes > 30 j) |
| `history/index.js`, `stats-AAAA.js`, `map/AAAA-MM.js` | `VS_HIST_INDEX`, `VS_HIST`, `VS_HMAP` | `historique.py` (manuel) | mensuel | `app.js` (Analyses) |
| `profiles.js` | `VS_PROFILES` | `profiles.py` | hebdo | `report.js`, `brief.js`, `app.js` |
| `practical.js` | `VS_PRACTICAL` | `practical.py` (Wikidata, progressif) | 30 min | `report.js`, Travel buddy |
| `calendar.js` | `VS_CALENDAR` | `agenda.py` | 30 min | Agenda, fiche pays, rapport |
| `reports.js` | `VS_REPORTS` | `reports.py` (flux toutes les 3 h) | 30 min | onglet Rapports, fiche pays |
| `early_warning.js` | `VS_EW` | `early_warning.py` | 30 min | `ew.js` (index : régions, mois, composantes, validation) |
| `early_warning/<région>.js` | `VS_EW_R[région]` | `early_warning.py` | 30 min | `ew.js` (subdivisions d'une région, à la demande) |
| `foresight.js` | `VS_FS` | `foresight.py` | 30 min | `foresight.js` (onglet Tendances) |
| `foresight_method.js` | `VS_FS_METHOD` | `foresight.py` | 30 min | `methodologie.html` (public) |
| `country/<ISO2>.js` | `VS_CDETAIL[iso]` | `country_detail.py` | 30 min | `report.js`, fiche pays (villes) |
| `health.js` | `VS_HEALTH` | `country_detail.py` (copie de `config/health.json`) | 30 min | `report.js` |
| `traffic.js` | `VS_TRAFFIC` | `traffic.py` | 30 min | espace Trafic |
| `econ.js` | `VS_ECON` | `collecte.py` | 30 min | rapport pays |
| `cities.js` | `VS_CITIES` | `publish.write_cities` (GeoNames) | 30 min | recherche, Travel buddy |
| `villes.js` | `VS_VILLES` | `publish.write_towns` (GeoNames, CC BY 4.0) | 30 min | import des sites en CSV : `[nom, ISO2, lat, lon, population, "autre nom\|autre nom"]`, villes de plus de 15 000 habitants, chargé à l'ouverture de l'import (v0.104) |
| `config.js` | `VS_CONFIG` | `collecte.py` | 30 min | comptes, trafic (aucun secret : URL et clé **publique** Supabase seulement) |
| `providers.js` | `VS_PROVIDERS` | `veille/providers.py` | 30 min | `categories`, `groups`, `tiers` (config/providers.json), `registered` (fiches inscrites : id, name, web, hq, countries, categories, tier, score), `providers` (repérés par Angor, niveau E : name, web, hq, regions, categories, note) et `local` (par pays) ; `services` = ancien nom des catégories |
| `fiabilite.js` | `VS_FIAB` | `veille/fiabilite.py` (étape des chaînes) | 30 min | page « Fiabilité mesurée » : `total`, `chaines`, `confirmees`, `non_confirmees`, `manques`, `sources`, et `jeu_test` (v0.84 ; `null` sans fiche relue) : `n`, `mesure` (faux sous 30 fiches), `publie` et `regles` (taux `{ok, n, taux, bas, haut}`), `historique` par mois, `recul`, `erreurs` ; réservé aux comptes validés |
| `legal.js` | `VS_LEGAL` | `veille/legal.py` | 30 min | informations légales de `config/legal.json` (sans les clés `_…`), `sources` (nom, licence des sources actives), `missing` (champs obligatoires vides) ; lu par les pages légales et `account.js` (versions à accepter) |
| `countries.js` | `VS_COUNTRIES` | `tools/build_countries.py` | figé (versionné) | toutes les pages |
| `factbook.js`, `guides.js`, `providers.js` | `VS_FACTBOOK`, `VS_GUIDES`, `VS_PROVIDERS` | outils ponctuels | figés (versionnés) | rapport, Travel buddy |

Les fichiers générés sont listés dans `.gitignore` : ils sont produits par le robot en ligne et déployés avec
le site, jamais versionnés (sauf les fichiers « figés »).

### `data.js` (`VS_DATA`)

| Clé | Contenu |
|---|---|
| `generated`, `version` | Date de génération (ISO), version du robot |
| `taxonomy` | `{severity, risk_levels, groups, categories}` exportés de `model.py` |
| `events` | Événements des 30 derniers jours (`settings.map_days`) |
| `countries` | `{ISO2: {level 1–5, score, basis "computed"/"analyst", components{advisories, security, hazards}, counts, advisories{nom: avis}, data_quality}}` |
| `countries[iso].advisories[nom]` | `{level, scale, label, url, updated, base, max, parts}` (v0.31 : `base` = niveau du pays entier, `max` = zone la plus sensible, `parts` = max > base ; `level` = note de risque, inchangée) + selon la source : `map` (carte officielle), `excerpt` (MEAE), `reasons` (motifs US : `terrorism`, `crime`, `unrest`, `kidnapping`, `detention`, `conflict`, `health`, `natural`, `landmines`) |
| `news` | Fil d'actualité (titres sans position, et titres de contexte : champ `context` = motif, v0.23) |
| `status` | État de chaque source : `ok`, `count`, `error`, `last_success`, `fail_streak`, `paused`, `duration_s`, `license` ; v0.78 : `first_attempt`, `last_nonempty` et `watch` (`{state, days, reason}` si la source est à réparer ; les jours productifs `produced_days` restent dans `data/store.json`) |
| `sources_watch` | v0.78 – veille des sources : `[{id, name, state, days, reason}]`, états `never`, `failing`, `empty`, `silent`, `config`, sources de `config/sources.json` et indicateurs structurels (`indicateurs:wfp`…), les plus graves d'abord |
| `coverage`, `source_quality` | Couverture par pays, qualité mesurée par source |
| `sites`, `corridors`, `site_alerts` | Vides en ligne (`VS_PUBLIC=1`) |
| `settings` | Réglages publics (nom du produit, langue, URL du relais IA, configuration publique des comptes) |
| `crises` | Chronologies de crise |
| `country_stats` | `{ISO2: {"24h"/"72h"/"7d"/"30d"/"90d": {total, by_cat}}}` |
| `archives` | `{"AAAA-MM": nombre}` des archives disponibles |
| `analytics` | Séries quotidiennes par groupe (onglet Analyses) |
| `pulse` | `{ISO2: {value 0–100, d7, d30, anomaly, spark, drivers}}` |
| `verified` | Validations de l'analyste (statut, gravité, catégorie, note) |

### `country/<ISO2>.js` (`VS_CDETAIL[iso]`)

`{iso, generated, cities[], country_activity, airports[], emergency, driving, health, fcdo}`

- `cities[]` : `{name, name_fr, lat, lon, pop, capital, adm1, tz, radius_km, airport{name, iata, icao, km}, stats{n90, n30, severe90, score, level 0–4, by_cat, share}, top[événements compacts], fcdo[phrases], note}`
  - `note` : copie de l'entrée de `config/city_notes.json` (niveau, résumé, zones, conseils, usages)
  - événement compact : `{id, t, tf, te, d, s, c, src, u}` = titre, titre FR, titre EN, date, gravité, catégorie, source, lien
- `emergency` : `{general[], notes, lines[], fcdo[{service, number}]}`
- `health` : `{risks[], vaccines[], malaria: "high" | "limited" | null}` — clés de `config/health.json`
- `fcdo` : `{updated, reviewed, url, parts{warnings, entry, safety, health, help}}`, chaque partie étant une liste de rubriques `{h: titre, l: niveau 2–4, b: [["p", texte] | ["ul", [éléments]]]}`

### `traffic.js` (`VS_TRAFFIC`)

`{generated, source, license, mil[], emergency[], zones{id: {n, mil, ac[]}}}`.
Aéronef compact (liste, pour réduire la taille) :
`[hex, indicatif, immatriculation, type, lat, lon, altitude_ft | 0 au sol | null, vitesse_kt, cap, squawk, militaire 0/1]`,
plus pour `emergency` un 12e élément : `hijack` | `radio` | `emergency`.

## 3. Configuration (`config/`)

| Fichier | Rôle | Modifié par |
|---|---|---|
| `settings.json` | Réglages généraux : nom, langue, rétention, IA, alertes, point quotidien, Pulse, comptes, trafic | analyste / développeur |
| `sources.json` | Liste des sources : `{id, type, enabled, name, license, …paramètres du connecteur}` | développeur |
| `risk.json` | Pondérations et seuils de la note de risque, niveaux imposés par l'analyste (`overrides`) | analyste |
| `verified.json` | Validations « Vérifié Angor » et fausses alertes | analyste (mode analyste du site) |
| `jeu_test.csv` | Jeu de test relu à la main (v0.84), créé par `tools/jeu_test.py importer` : une fiche par ligne, réponse d'Angor (`publie`, `categorie_angor`, `gravite_angor`, `pays_angor`, `lieu_angor`, `precision_angor`) et réponse du relecteur (`garder` 1/0, `categorie`, `gravite`, `pays`, `lieu` : juste, approximatif, faux, `commentaire`). Fichier public : aucun nom de personne, de client ou de site | analyste |
| `sites.json` | Sites et trajets **d'exemple** ; les vrais vont dans `sites.local.json` (ignoré par git) ou le secret `SITES_JSON` | analyste |
| `calendar.json` | Échéances ajoutées à la main | analyste |
| `reports.json` | Flux de rapports et ajouts manuels | analyste |
| `early_warning.json` | Paramètres de l'alerte précoce (rythme de remplissage, priorité des régions) ; les régions sont celles de `foresight/regions/` | développeur |
| `foresight/` | Tendances de risques : `method.json` (échelles, facteurs), `sources.json` (bibliographie), `regions/*.json`, `countries/*.json` | analyste |
| `foresight/chains/` | Chaînes de risque composées (v0.33) : une chaîne par fichier, `points_fr.json` (300 points de veille, généré par `tools/build_points_fr.py`) ; format dans [FORESIGHT_CHAINES.md](FORESIGHT_CHAINES.md) | analyste / développeur |
| `press_outlets.json` | Médias de référence par pays et cotation | développeur |
| `country_names.json` | Noms de pays en 28 langues (CLDR), pour situer les titres de presse ; généré par `tools/build_country_names.py`, ne pas modifier à la main | développeur |
| `city_notes.json` | Notes d'analyste par ville (à valider) | analyste |
| `health.json` | Listes de pays par risque sanitaire, textes maladies et vaccins | analyste / développeur |
| `providers.json` | Catégories de services des prestataires (code, groupe, libellés), niveaux de fiabilité A–E et couleurs | développeur |
| `providers_directory.json` | Prestataires repérés par Angor dans des sources publiques (non vérifiés), par grande région ou par pays (`local`) | analyste |
| `legal.json` | Identité de l'éditeur, médiateur, hébergeurs, sous-traitants, services tiers, offres, crédits, statut et versions des documents légaux (voir [RGPD.md](RGPD.md)) | éditeur |

## 4. Mémoire du robot (`data/`, jamais versionnée)

Conservée entre deux collectes par le cache GitHub Actions. Si elle est perdue, le robot repart de zéro sans
planter (l'historique se reconstitue en quelques collectes, les référentiels se retéléchargent).

| Élément | Contenu |
|---|---|
| `store.json` | `events` (95 jours), `news`, `econ`, `headlines`, `advisories` (dernier état par source), `status`, `state` (curseurs, signatures de configuration, alertes déjà envoyées, historique Pulse, robots.txt lus `robots`, flux des médias `outlet_feeds`, synthèse par e-mail : `brief_snapshots` (niveaux et avis par jour, 10 jours) et `brief_sent` (empreinte du compte → date et fréquence, jamais l'adresse), canaux Teams, Slack et webhook : `webhooks` (empreinte du compte → empreinte de l'adresse et des alertes envoyées depuis 3 jours, dates, échecs de suite)…), caches IA |
| `fcdo/<ISO2>.json` | Texte FCDO découpé (voir `fcdo.py`) |
| `admin1/<ISO2>.json` | Centres des régions administratives (geoBoundaries) |
| `ne_places.json`, `airports.json`, `hotlines.json` | Référentiels hebdomadaires (Natural Earth, OurAirports, worldhotlines.org) |
| `store.json` → `state.portee` | Rayon d'action (v0.201) : facteurs `k` par aléa, historique, premier rayon annoncé (veille/portee.py) |
| `geonames/` | Dictionnaire de villes GeoNames (plus de 15 000 habitants) ; `localites500.tsv` : localités de plus de 500 habitants, seulement pour un lieu nommé par l'IA (v0.195) |
| `early_warning.json` | Mémoire de l'alerte précoce (v3) : climat compact par subdivision (`y0`, séries `P`, `T`, `W`), comptages mensuels par famille (`[sec, res, unrest, pol, haz, infra, health]`), humanitaire par pays, validation |
| `ew_units/<ISO2>.json` | Limites simplifiées des subdivisions d'un pays (geoBoundaries), chargées une fois |
| `indicators.json` | Indicateurs structurels (FMI, Banque mondiale, BCE) et dates de mise à jour |
| `foresight_ledger.json`, `foresight_learning.json` | Apprentissage des chaînes (v0.35) : registre des prévisions (chaîne, point, fenêtre, niveau, score, verdict « confirmée » / « non confirmée » et preuves), incidents non anticipés ; seuils appris par chaîne avec l'historique daté et motivé des ajustements |
| `chains_monde.json`, `chains_forecast_monde.json`, `chains_climat.json`, `chains_taf.json`, `cap_monde.json` | Chaînes de risque mondiales (v0.34) : résultat, prévisions Open-Meteo lues par rotation (chaque point au plus toutes les 6 h), climat local NASA POWER par maille de 0,5° (construit au fil des collectes), derniers TAF (relus toutes les heures), vigilances CAP actives du monde entier avec l'état de lecture des flux |
| `chains.json`, `chains_forecast.json` | Chaînes de risque (v0.33) : résultat de la dernière évaluation (niveau, exposition, impacts, points non calmes avec explication) et dernière lecture Open-Meteo (relue toutes les 3 h) |
| `radar/<AAAA-MM-JJ>/` | Radar hebdomadaire (v0.30), par dimanche de fin de semaine : `edition.json`, `Health_Security_Radar_<date>.pdf` / `.docx`, `journal_interne_<date>.md`, `radar.html`, `sent.json` (trace de diffusion). Copie dans le compartiment privé `angor-radar`. Non conservé par le cache GitHub (le robot Radar ne l'écrit pas) |

## 5. Base des comptes (Supabase, `supabase/schema.sql`)

| Table / fonction | Contenu | Accès |
|---|---|---|
| `profiles` | Profil, rôle (`user`/`admin`), statut (`pending`/`approved`/`rejected`/`suspended`), préférences, sites, trajets, position facultative | soi-même ; administrateurs |
| `webhooks` (`supabase/webhooks.sql`, v0.83) | Canal Teams, Slack ou webhook d'un compte : service, adresse (secrète), domaine, alertes, fréquence du briefing, état du dernier envoi | soi-même, **sauf l'adresse**, que seul le robot lit ; pas les administrateurs |
| `safety_checks`, `safety_responses` | Safety checks et réponses | comptes validés ; administrateurs |
| `push_subscriptions` | Abonnements Web Push par appareil | soi-même |
| `legal_acceptances` | `(user_id, doc, version, accepted_at)` – `doc` ∈ `cgu`, `confidentialite`, `cgv`, `dpa` ; version suffixée `-projet` tant que les textes sont au statut « projet » | lecture : soi-même, administrateurs ; écriture : `accept_legal()` et le déclencheur d'inscription (`raw_user_meta_data.accepted`) |
| `private.housekeeping()` | Effacement selon les durées de conservation ; renvoie le nombre de lignes traitées | hors API ; planifiée chaque nuit par pg_cron (`angor-housekeeping`) |
| `private.is_admin()`, `private.is_approved()` | Fonctions des règles d'accès (security definer, hors API) ; `public.is_admin()` / `is_approved()` en sont des copies sans privilège pour les fonctions Edge | utilisateurs connectés |
| `ping()` | Signe de vie (renvoie l'heure), sans privilège | clé publique (robot, toutes les 30 min) |
| `profiles.account_type` | `client` ou `provider`, fixé à l'inscription (non modifiable par l'utilisateur) | – |
| `providers` | Fiche prestataire (identité, catégories, pays, contacts, tarifs, garanties, médias, `status` draft/submitted/verified/suspended, `score`, `tier` calculés par la base) | public : nom, catégories, pays, site, niveau ; comptes validés : tout ; propriétaire et admin : écriture |
| `provider_documents` | Justificatifs (fichier privé `provider-docs/<id>/docs/…`, statut pending/validated/rejected) | propriétaire et admin ; validation : admin |
| `provider_reviews` | Avis (note 1-5, commentaire, réponse du prestataire, statut published/hidden) ; un par client et par prestataire | comptes validés ; écriture : clients validés, réponse : prestataire, masquage : admin |
| `provider_requests` | Demandes de devis (message, catégorie, pays, période, statut) | demandeur, prestataire concerné, admin |
| Stockage | `provider-media` (public, photos 5 Mo), `provider-docs` (privé, 10 Mo) ; dossier = identifiant de la fiche | règles sur `storage.objects` |

### Préférences d'alerte d'un compte (`profiles.prefs`, v0.100)

| Clé | Valeurs | Défaut |
|---|---|---|
| `site_alerts` | `email` ou `off` : e-mail dès qu'un événement est détecté près d'un site, trajet ou point d'intérêt du compte | `off` |
| `site_alert_min` | 2, 3 ou 4 : gravité minimale de ces alertes, e-mail et webhook | 3 (4 si `alert_min_severity` vaut 4) |
| `site_alert_groups` | liste de clés de `model.GROUPS` (`security`, `political`, `natural`, `health`, `infrastructure`, `diplomatic`) | vide = toutes |

### Message envoyé à un webhook libre (v0.83, `version: 1`)

`POST` JSON, réponse 2xx attendue en 10 secondes, aucune redirection suivie ; en cas d'échec, nouvel essai au passage suivant
(une alerte est retentée pendant 6 h). Slack et Teams reçoivent le même contenu, mis en forme pour eux.

| Champ | Contenu |
|---|---|
| `source`, `version` | `"angor-intelligence"`, `1` |
| `type` | `test` (confirmation), `alert` (événements graves près des sites), `brief` (« Mon briefing ») ou `threshold` (v0.85 : niveau ou tendance d'un pays suivi qui change) |
| `lang`, `title`, `text`, `url` | Langue du compte, titre, résumé en une ligne, lien vers la carte |
| `sections[]` | `{title, items[], more}` ; `more` : « + n autre(s) » au-delà de 5 éléments |
| `sections[].items[]` | `{title, detail, url, severity}` ; pour `alert` aussi `id`, `category`, `country`, `date`, `lat`, `lon`, `site`, `distance_km`. Dans la rubrique des niveaux du `brief`, `severity` est le niveau du pays (1 à 5). Pour `threshold` : `iso`, `kind` (`level` ou `trend`), `from` et `to` (niveaux 1 à 5), `d7` (variation de la stabilité sur 7 jours), `at` |

## Données publiques et données réservées (v0.22)

En ligne (robot GitHub Actions, `VS_PUBLIC=1`) et comptes configurés, `veille/vault.py` sépare les sorties de `docs/data` :

| Publics (GitHub Pages) | Réservés (Supabase Storage, compartiment privé `angor-data`) |
|---|---|
| `config.js`, `countries.js`, `legal.js`, `providers.js`, `cities.js`, `villes.js`, `factbook.js`, `guides.js`, `history/`, `guest.js`, `foresight_method.js`, `couverture.js` (v0.88 : pays mal couverts, codes et comptes seulement) | tout le reste : `data.js`, `events.geojson`, `reports.js`, `early_warning.js`, `early_warning/`, `foresight.js`, `calendar.js`, `econ.js`, `profiles.js`, `practical.js`, `health.js`, `traffic.js`, `country/`, `archive/` |

`guest.js` = carte des visiteurs (7 jours, champs : id, catégorie, gravité, titre, date, position, lieu, pays, précision,
fiabilité). Les fichiers réservés sont envoyés s'ils ont changé (`data/vault_manifest.json`), puis retirés de `docs/data`
(copie dans `data/private/`) avant la publication, même si l'envoi échoue. Clé : Secret GitHub `SUPABASE_SERVICE_KEY`.

## Tri des titres et regroupement des doublons (v0.23, sans IA)

**Qu'est-ce qu'un événement ?** Un fait physique qui peut toucher un voyageur ou un site : attaque, combat, manifestation,
catastrophe, épidémie, panne. Le tri (`veille/press.py`) se fait en trois temps :

1. `classify` : catégorie et gravité par mots-clés (toutes langues) ; `None` = hors sûreté (sport, culture, people…).
2. `not_incident` : bruit écarté partout (faits divers privés, procès, séisme faible, accident de chantier…).
3. `context` : titre de sûreté qui n'est pas un fait physique. Motifs : « arrestation ou suites », « projet déjoué »,
   « déclaration » (condamnation, visite, sommet, démission…), « analyse » (décryptage, statistique, question),
   « rétrospective ou démenti », « prévention, bilan ou suites » (catastrophes, santé), « annonce militaire »,
   « annonce de sécurité », « signal politique » (diplomatie). Ces titres restent dans le **Fil** (étiquette « Contexte »,
   champ `context`) mais ne sont plus placés sur la carte. Exceptions : une déclaration qui décrit une attaque précise
   (« frappes contre », « repoussé une attaque ») reste un événement, sauf démenti ou condamnation ; un bilan ou un mot de
   fait récent (tué, blessé) garde l'événement.

**Audit de la production (v0.28)** : 34 faux positifs relevés sur 7 jours d'angor.fr ont donné des règles dédiées
(`audit_noise` au début de `not_incident`, `audit_context` au début de `context`) :

| Motif | Exemples réels |
|---|---|
| bruit : « hors sujet (enlèvement de marchandises) », « pollution locale », « intervention policière », « personne recherchée », « fait divers local » | « opérations d'enlèvement » au port de Cotonou ; égouts qui débordent à Durban ; « tiroteo en el que estuvieron involucrados policías » ; avis de recherche ; brèves de faits divers régionales en hindi ou en ourdou |
| contexte « prévision » (aléas naturels sans impact constaté) | « Met warns of flash floods », « Waspada Banjir », « may intensify into cyclone » |
| contexte « prévention, bilan ou suites » | exercice avant les pluies, survivants d'une crue, contrôles Ebola à l'aéroport, « après les émeutes » |
| contexte « analyse », « arrestation ou suites », « cessez-le-feu (annonce) », « déclaration », « annonce militaire » | témoignage ; convocation par la police antiterroriste ; cessez-le-feu annoncé ; « warns against », « basta ya », démenti en arabe ; tir d'essai de missile |

Deux corrections de catégorie : un piratage décrit avec des mots d'attaque (« lycées piratés », « mot de passe ») passe
en `cyber` ; des « affrontements » sans militaires ni groupe armé, lors d'une manifestation ou d'un blocage, passent en
`unrest`. Localisation (`Gazetteer.locate`) : un nom de média n'est plus un lieu (« The New York Times » ≠ New York ;
`strip_media`), un gentilé situe le pays (« Ukrainian city of Oleshky » → UA ; `demonym_place`), un pays cité dans le
titre l'emporte sur le pays du flux, les noms de pays en chinois, japonais, thaï, arabe, persan, hébreu et hindi sont
reconnus, une grande ville étrangère sans ambiguïté l'emporte sur un homonyme local, et une ville suivie d'un mot comme
« Park » ou « County » n'est plus prise pour la ville homonyme (Monterey Park ≠ Monterrey).

**Second audit (v0.28, run 2)**, sur les 931 titres de presse de la carte du 23 octobre 2026 : 277 faux positifs (30 %),
ramenés à 7. Règles ajoutées (`audit_context2`, compléments d'`audit_noise` et de `classify`) :

| Motif | Exemples réels |
|---|---|
| suites (enquête, hommage, témoignage) | « victims remembered », « awaits answers », « laid to rest », « dictan presidio perpetuo », « capturamos a sujeto », « adliyeye sevk edildi » ; avec une variante « souple » (« après les émeutes », « funérailles ») qui ne s'applique pas si le titre décrit aussi le fait (morts, feu, heurts) |
| déclaration (menaces, projets de frappe, réactions) | « pourraient frapper l'Iran », « will treat … as legitimate targets », « Zelensky says », « ready to help », « تعرب عن تعاطفها », « 谴责 » |
| analyse | « Comment la manifestation a dégénéré », « What sparked », « Volunteer Summary », « War update », genres en tête de titre (TÉMOIGNAGE, PORTRAIT, TRIBUNE) |
| annonce militaire | achats d'armes (« kjøper … missiler »), radar, nouveau ministre de la Défense, exercices, avions de chasse décollant |
| prévention, bilan ou suites (aléas, santé) | investissements et travaux contre les crues (espagnol, turc, allemand, indonésien, thaï, hindi), alertes sans impact, vaccination, mesures préventives, exercices (« sismo simulado ») |
| bruit | métaphores (« protesters flood Belgrade » → troubles ; « drugs flooding the US » → écarté), « landslide victory », football (arabe, espagnol), culture (film, narcocorridos), saisies de drogue, querelles familiales, interventions de police au Brésil (« morre em confronto com a PM »), faits divers en hindi et en ourdou sans mot de sûreté, séismes japonais d'intensité 1 à 3, démentis d'images anciennes |
| catégorie | grève ≠ frappe (« Russian forces strike energy facility » : conflit), heurts avec la police (Espagne, Belgique, France) : troubles, mine Vulcan (Roumanie) : troubles et non volcan, « système d'artillerie qui terrorisait Kherson » : conflit et non terrorisme |

**Contrôle hors échantillon (v0.29, run 4)**, sur 559 titres de presse placés sur la carte le 24 octobre 2026 par les
règles v0.28, **non vus pendant les réglages** : seuls 300 étaient de vrais incidents, soit une **précision réelle de
54 %** (contre 95 % mesurés sur le jeu étiqueté, sur lequel les règles avaient été réglées). Les règles par mots-clés
s'ajustent bien à ce qu'elles ont vu et beaucoup moins au reste. Après correction : 45 faux positifs, 1 incident perdu
(précision 87 %, rappel 99,7 %), chiffre à nouveau optimiste puisque mesuré sur les titres qui ont servi à corriger.
Règles ajoutées (`audit3_noise` en tête d'`audit_noise`, `audit3_context` dans `audit_context2`) :

| Motif | Exemples réels |
|---|---|
| annonce (troubles) | « manifestations … attendues à Rome », interdictions, appels à manifester, complots déjoués ; sauf si le titre dit que c'est arrivé (heurts, blessés, « ahead of Sunday's protest » après un rassemblement tenu) |
| prévision, alerte sans dégâts (aléas) | « Cyclonic storm likely by October 26 », « braces for Hurricane », « à quoi s'attendre », « dónde se esperan inundaciones », « weather LIVE as more flood alerts issued » ; une alerte qui décrit des dégâts reste (« alerta roja … por inundaciones », « cars plough through water ») |
| arrestation ou suites | « présentés au ministre », « dictan prisión », procès, hommages, y compris pour les aléas (bilans d'indemnisation, reconstruction) |
| analyse, déclaration | genres en tête (« Las rutas del narcotráfico que reveló… »), citation à la première personne en tête de titre, réactions sans fait |
| militaire sans attaque | exercices, déploiements, achats, sauf frappe ou attaque concrète |
| bruit | sport (clubs, scores « 4-0 », « to victory »), culture, économie (exportations de gaz, marchés), brèves locales en hindi |
| langue | roumain « peste 200 de gospodării » = « plus de 200 », pas l'épidémie de peste |

Garde-fous vérifiés : « Russia launches mass missile attack » reste une attaque (« launches » n'est une annonce que pour
le cyber et les infrastructures), « Beni lance la vaccination » reste du contexte santé. **Leçon** : chaque audit doit
être mesuré sur des titres neufs ; l'étape suivante pour la précision est le tri par IA (déjà codé, champ `physical`),
qui ne demande que la clé d'API dans les secrets GitHub.

**Localisation (run 2)** : noms de pays en 28 langues (`config/country_names.json` : « França », « Ucrânia »,
« Arnavutluk »), États américains (« in Virginia » n'est plus la ville sud-africaine), gentilés arabes (« الأردني »),
recherche par mots plutôt que par 4 000 expressions (3 fois plus rapide). Choix du pays : un pays cité entre guillemets
compte moins qu'un pays cité hors guillemets (« like in France. In Albania, clashes… ») ; un pays suivi d'un verbe de
frappe est l'auteur, pas le lieu (« Russia hits central Kyiv » → Ukraine). Choix de la ville : une grande ville étrangère
précédée de « in / at / on / near » l'emporte sur une ville locale qui ne l'est pas (« Hyderabad man killed in Riyadh
airport attack », « attack on Riyadh airport disrupts flights from Dhaka ») ; un homonyme local beaucoup plus petit
(Paris, Texas) ou qui ne porte ce nom qu'en variante (Parys, Afrique du Sud) s'efface devant la grande ville. Noms de
journaux ignorés (« جريدة المدينة », « 京都新聞 »), mots arabes « la ville » et « les martyrs » et prénom « Vladimir » non
pris pour des lieux.

`is_event(titre, catégorie)` résume les trois. Pour **GDELT**, dont le titre est un code (« Military force – Kyiv »),
`gdelt_noise` lit le vrai titre de l'article (`headline`) et n'écarte que ce qui n'a manifestement rien de physique.
Dans `collecte.py`, `triage_reason` applique ces règles à tous les événements en mémoire **avant** le regroupement (un
titre écarté ne peut pas servir de base à une fiche fusionnée). Les titres retenus par l'IA (étiquette `ai`) ne sont
pas re-triés par les mots-clés de contexte.

**Regroupement par histoire** (`dedupe.story_merge`, presse et GDELT) avant la fusion par lieu et famille :

| Règle | Condition | Exemple réel |
|---|---|---|
| A | même pays, ≤ 100 km ou même lieu, ≤ 48 h, mots significatifs communs ≥ 50 % | « kill 9 civilians » puis « kill 10 civilians » |
| B | mots communs ≥ 80 %, ≤ 5 jours, où que ce soit, toutes catégories | même dépêche sur 3 jours ; même article placé à Metz et à Nancy ; crash classé « attaque » et « infrastructure » |
| C | 8 premiers mots identiques, ≤ 5 jours | titre Google News suivi d'un texte parasite |
| D (v0.28) | même pays, catégories compatibles, ≤ 72 h, ≤ 150 km, au moins 2 mots rares en commun hors noms de lieux, Jaccard pondéré par la rareté ≥ 0,3 (hors séismes) | « Houthis attack presidential palace complex in Aden » / « 5 killed, 16 injured in Houthi attack on Aden presidential palace » |
| E (v0.28) | même pays, ≤ 36 h, ≤ 60 km, même cible (église, école, aéroport, marché, mine…) et 2 mots en commun | attaque de l'aéroport King Fahd / « attack on Dammam airport » |

Fusion par lieu et famille (v0.28) : `crime` rejoint la famille « violence » (une fusillade classée crime ici et conflit
là), nouvelle famille « glissement de terrain » ; deux articles de presse sur une crue, une tempête ou un feu à moins de
30 km et 48 h sont un même épisode ; GDELT et la presse ne se confirment que si l'article lu par GDELT partage au moins
deux mots avec le titre de presse (hors lieux et gentilés), et la distance admise est alors doublée (GDELT place
« near Paris » à Trappes) ; deux fiches GDELT d'une même ville ne fusionnent plus sur le seul lieu quand leurs articles
diffèrent.

La fiche de base est celle dont le lieu est le plus précis (puis la presse, puis la plus ancienne) ; elle prend la
gravité maximale, la dernière date, la première date (`start`), toutes les sources (25 au plus) et la liste `merged`.
Deux bilans quotidiens semblables à plus de 48 h d'écart restent deux événements. Sur les données en ligne du 5 octobre
2026 (1 500 événements), le regroupement par histoire en rattache 31, la fusion complète 79 (50 avec la seule fusion par lieu).

## Contrôle d'entrée : vérification a priori et permanente (v0.24)

`veille/triage.py` est la porte unique entre les sources et la carte. Rien n'atteint la carte, les alertes e-mail et
Telegram, les notes de risque, Pulse ni les chronologies sans un verdict `ok`.

1. **A priori** (à l'arrivée, avant la mémoire) : `collecte.py` lit d'abord le titre réel des nouvelles détections GDELT
   (`enrich.add_headlines`, les plus récentes en premier), puis `triage.check` pose un verdict sur chaque nouveauté.
   Les fiches `invalid` (position absente, impossible ou (0, 0) ; titre vide ; date illisible ; date à venir pour un
   fait de violence – une alerte météo ou une crue peut, elle, commencer dans les 10 jours) ne sont jamais stockées.
2. **Permanent** (à chaque collecte) : toute la mémoire repasse le contrôle. Une règle améliorée s'applique aussitôt
   aux fiches déjà connues ; une détection GDELT `pending` devient `ok`, `context` ou `noise` dès que son article est
   lu, `unverifiable` s'il est illisible. Pour rester rapide, une fiche dont le contenu et les règles n'ont pas changé
   garde son verdict (`sig` = empreinte de `press.py` et `triage.py` + du contenu) : le premier passage après une
   modification des règles relit tout (≈ 2 ms par fiche), les suivants prennent moins d'une seconde.
3. **Décision de l'analyste** : `config/verified.json` passe avant les règles (`verified`/`corrected` : retenu ;
   `false` : écarté). Dans « État des sources », en mode analyste, « Rétablir » sur un titre refusé crée cette
   décision (exportée avec `verified.json`, appliquée à la collecte suivante).
4. **Journal et alarme** : `store["state"]["triage"]` garde les chiffres des 48 dernières collectes et les 150 derniers
   refus (publiés dans `data.js` → `triage`, section « Contrôle des événements » d'« État des sources »). Une source dont
   plus de 85 % d'au moins 20 nouveautés sont refusées déclenche une ligne `✘ Contrôle d'entrée` dans le journal du
   robot : flux devenu hors sujet, ou règle trop stricte.
5. **IA** (si clé) : en plus de la pertinence, l'IA dit si le titre décrit un fait physique (`physical`) ; sinon le
   titre va au Fil (« contexte (IA) »). Ancienne fiche IA sans cet avis : règles par mots-clés.

Le verdict des sources officielles (USGS, GDACS, NWS, Météo-France, OMS…) est `ok` dès que la fiche est plausible :
ce sont des événements déjà vérifiés par leur producteur.

## Recoupement des sources et des contenus (v0.25)

`veille/corroborate.py`, après le regroupement des doublons et avant la cotation de l'Amirauté :

| Contrôle | Règle | Effet |
|---|---|---|
| Sources indépendantes | un témoin par domaine, par groupe de presse (`MEDIA_GROUPS` : EBRA, Schibsted, Gannett, ARD, RFE/RL…) et par titre identique repris mot pour mot | `corroboration` ; crédibilité 2 dès 3 sources indépendantes, ou 2 de types différents (officiel + presse) |
| Confirmation par les capteurs | séisme (300 km, article publié dans les 72 h), cyclone (900 km, 5 jours), éruption (150 km, 14 jours) rapportés par la presse ou GDELT, rattachés à la fiche officielle (USGS, EMSC, GDACS, NOAA, GVP…) | une seule fiche, articles en sources (`press_reports`) ; séisme chiffré sans mesure : `unconfirmed`, crédibilité 4 |
| Coupures d'internet (v0.41) | IODA et Cloudflare Radar, même pays, moins de 12 h d'écart ; titres de presse « coupure d'internet » (une cinquantaine de formulations, 15 langues, `OUTAGE_WORDS`) du même pays, de 6 h avant à 72 h après | une seule fiche IODA, cause Cloudflare en étiquette et dans le résumé (`confirmed_by`), articles en sources (`press_reports`) |
| Deux réseaux sismiques | USGS et EMSC fusionnés par lieu et heure | confiance haute ; écart de magnitude ≥ 0,5 : `mag_spread` |
| Démentis | titre de contexte contenant un démenti (« fake », « hoax », « démenti », « desmiente », « no factual basis »…) qui partage au moins 3 mots significatifs (25 %) avec l'événement, même pays, ± 3 jours | `disputed`, crédibilité 4, lien vers le démenti sur la fiche |

L'analyste garde le dernier mot (`config/verified.json`). Le recoupement travaille sur des copies : la mémoire du robot
n'est jamais modifiée.


## Radar hebdomadaire : `edition.json` (v0.30, `format: 1`)

Produit par `veille/radar/edition.py`, relu par `radar.py diffuser` et par l'édition suivante (continuité).

| Champ | Contenu |
|---|---|
| `week_start`, `week_end`, `freeze` | Semaine couverte (lundi, dimanche) et clôture des preuves (dimanche 23:59:59 UTC) |
| `generated`, `model`, `cost_usd`, `searches`, `angor_version`, `candidates` | Production : date, modèle de rédaction, coût estimé, recherches web facturées, version, candidats Angor de la semaine |
| `regions[]` | 14 entrées `{code "01"…"14", name, coverage full/partial/gap, health, security, cards[]}` |
| `cards[]` | `{id "RR-D00", d H/S/HS/G, r, place, head, pr red/orange/yellow/green/gray, life, adv, ev, date, changed, why, trav, desk, refs[R..], pin [lat, lon] ou null, impact 1-5, iso[] (pays concernés, pour les pastilles d'avis), icon? (pictogramme : outbreak, vaccine, vector, hospital, water, conflict, attack, unrest, crime, weather, flood, quake, aviation, border, maritime, road, outage, info ; déduit du texte s'il manque), x?}` |
| `refs` | Annexe `{R01: {publisher, issuer, title, date, url, supports}}` (une URL = une référence) |
| `brief[]` | Identifiants du 60-second read (rouges puis oranges, par impact) |
| `watch[]`, `closures[]`, `ahead[]` | Suivi `{event, id, last_verified, uncertainty, trigger}` ; clôtures `{event, id, declared, shown_as, ref}` ; agenda `{date, place, text, id}` |
| `advisories` | Niveaux d'avis officiels au moment du gel `{ISO: {émetteur US/UK/France/Canada/Germany: [niveau, échelle, libellé, mise à jour, url, partiel, niveau du pays entier, niveau maximal]}}` (deux dernières colonnes depuis la v0.31 ; `pack.zones` lit aussi les anciennes lignes) (pastilles des fiches ; calcul des changements de la semaine suivante) |
| `log` | Interne, jamais diffusé : `checks` (contrôles automatiques), `review`, `unresolved`, `unavailable`, `no_update`, `checked` |
