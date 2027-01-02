# Architecture

## En une phrase

Un **robot Python** (`collecte.py`) lit toutes les 30 minutes des sources ouvertes, les traduit dans un
**format d'événement unique**, calcule notes et indices, puis écrit des **fichiers JavaScript de données**
dans `docs/data/`. Le **site statique** `docs/` (HTML + JavaScript sans framework ni compilation) lit ces
fichiers et affiche carte, onglets et rapports. Il n'y a **pas de serveur applicatif** : GitHub Actions
exécute le robot, GitHub Pages sert le site.

```mermaid
flowchart LR
  subgraph Sources ouvertes
    A[USGS, GDACS, NASA, OMS, NWS…] ;  B[Avis MEAE, FCDO, US, DE, CA] ; C[Presse RSS, Google News, Telegram, GDELT]
    D[Banque mondiale, FMI, Wikidata, Factbook] ; E[adsb.lol, Natural Earth, OurAirports…]
  end
  subgraph Robot["Robot (GitHub Actions, toutes les 30 min)"]
    K[connecteurs<br>veille/connectors] --> N[normalisation<br>model.make_event]
    C --> P[tri de la presse<br>press.py + ai.py]
    N --> M[fusion + historique<br>publish.merge]
    P --> M
    M --> Q[dédoublonnage, cotation<br>dedupe.py, quality.py]
    Q --> R[notes et indices<br>risk, pulse, crises, early_warning…]
    R --> W[écriture docs/data/*.js<br>publish.py]
    R --> T[alertes Telegram / e-mail<br>notify.py]
  end
  A & B & D & E --> K
  W --> S[Site statique docs/<br>GitHub Pages]
  S --> U((Navigateur))
  U -. IA à la demande .-> CF[Relais Cloudflare<br>tools/buddy-worker.js]
  U -. comptes, safety check .-> SB[(Supabase)]
  data[(data/ : mémoire du robot<br>cache GitHub Actions)] <--> M
```

## Chaîne de collecte (`collecte.py`, fonction `main`)

| Étape | Code | Rôle |
|---|---|---|
| 1. Chargement | `config.load_json`, `publish.load_store` | Configuration (`config/*.json`), secrets (`.env` ou variables d'environnement), mémoire du robot (`data/store.json`) |
| 2. Préchargement | `prefetch_feeds` | Téléchargement parallèle de tous les flux RSS déclarés |
| 3. Connecteurs | `REGISTRY[src["type"]].fetch(src, ctx)` | Une source par module. Une panne ne bloque jamais les autres ; 3 échecs de suite = pause de 24 h. État dans `store["status"]` |
| 4. Presse | `ai.analyze`, `press.build` | Tri des titres par mots-clés (+ IA si clé : pertinence et « fait physique »), géolocalisation, langue |
| 4 bis. Contrôle d'entrée | `enrich.add_headlines`, `triage.check`, `triage.alarms` | **A priori** : verdict de chaque nouveauté avant la mémoire et la carte (fait physique, fiche plausible, article GDELT lu) ; fiches invalides jamais stockées ; alarme si une source est presque entièrement refusée |
| 5. Fusion | `publish.merge` | Ajout à l'historique (rétention 95 jours), fil d'actualité, veille économique |
| 6. Qualité | `triage.check` (contrôle **permanent** de toute la mémoire), `triage.on_map`, `triage.journal`, `dedupe.dedupe`, `corroborate.run` (sources indépendantes, capteurs, démentis), `quality.learn`, `quality.filter_and_rate` | Tri (bruit, contexte, GDELT hors sujet), regroupement par histoire puis fusion des doublons, validations de l'analyste (`config/verified.json`), cotation de l'Amirauté A1–F6, apprentissage de la fiabilité par source |
| 7. Indices | `risk.compute`, `pulse.compute`, `crises.build`, `agenda.update`, `reports.update`, `early_warning.update`, `indicators.update`, `foresight.update`, `chains.run` (après l'agenda), `traffic.update`, `country_detail.build`, `profiles.build`, `practical.update` | Note de risque pays, indice Pulse, chronologies de crise, agenda, rapports, alerte précoce, tendances de risques, trafic, fiches pays |
| 8. Alertes | `notify.send`, `notify.send_digest`, `brief_mail.run`, `alertes_sites.run`, `webhooks.run` | Telegram et e-mail (incidents graves, point quotidien), synthèse par compte, canaux Teams, Slack et webhook des comptes |
| 9. Publication | `publish.write_outputs`, `write_js`, `legal.write`, `accounts.ping`, `bust_cache`, `save_store` | Fichiers `docs/data/*.js`, empreinte de version dans les pages HTML, sauvegarde de la mémoire |

Chaque étape « annexe » (7) est encadrée par un `try/except` qui journalise l'erreur sans arrêter la collecte.

## Modules Python (`veille/`)

| Module | Responsabilité |
|---|---|
| `config.py` | Lecture de `config/*.json`, de `.env` et des secrets |
| `http.py` | Seul point d'accès réseau : délais, relances, authentification des sources payantes |
| `model.py` | Format d'événement standard, taxonomie (catégories, gravité, niveaux de risque) — **source de vérité unique** des libellés |
| `geo.py` | Pays (Natural Earth), point dans polygone, distances, alias de noms |
| `connectors/` | Un module par source (voir [CONNECTEURS.md](CONNECTEURS.md)) |
| `press.py` | Presse : langue, assemblage des fiches ; reprend les noms de `press_mots.py` (mots-clés), `press_tri.py` (règles de tri) et `press_lieux.py` (GeoNames) |
| `ai.py`, `llm.py` | Socle IA (Anthropic) : budget, cache, tâches activables ; tout est facultatif |
| `corroborate.py` | Recoupement (v0.25) : sources indépendantes (groupes de presse, reprises d'agence), récits de presse rattachés aux mesures officielles, démentis |
| `triage.py` | Contrôle d'entrée a priori et permanent des événements (v0.24) |
| `langs.py` | Vocabulaire de sûreté de 35 langues supplémentaires (v0.25) |
| `sens.py` | Le sens du mot (v0.224) : sens figurés, rétrospectives, projets, démentis ; bonne famille |
| `avis.py` | Second avis statistique sur une fiche que l'IA n'a pas lue (v0.224) ; poids : `config/avis_modele.json` |
| `lieu.py` | Garde-fous de lieu sans IA (v0.224) : noms composés, mots courants homonymes d'une ville, pays visé |
| `crise.py` | Une crise, une fiche (v0.224) : tempête baptisée, vague de chaleur, affaire, bilan qui monte |
| `dedupe.py` | Regroupement par histoire (presse, GDELT : mêmes mots, jours, lieux ou catégories différents) puis fusion des doublons (même lieu, même famille, mots communs) |
| `acte.py` | La preuve de l'acte (v0.212) : une fiche « attaque », « terrorisme » ou « conflit » doit raconter un acte accompli ; justice, saisies, consignes, craintes, animaux, sport → Fil ; accident ou crue → reclassé |
| `recit.py` | Le fait en une phrase (type, auteur désigné, bilan, lieu, date), français et anglais, sans IA |
| `quality.py` | Cotation de l'Amirauté, validations de l'analyste, qualité mesurée par source |
| `source_watch.py` | Veille des sources (v0.78) : jamais réussies, en échec, vides ou muettes depuis 3 jours (ou 3 fois leur rythme) → « État des sources » et message du lundi |
| `risk.py` | Note de risque pays 1–5 (avis officiels + activité sécuritaire + catastrophes) |
| `pulse.py` | Indice de stabilité 0–100 et ses causes |
| `fiabilite.py`, `jeu_test.py` | Page « Fiabilité mesurée » : bilan des chaînes (v0.82) et jeu de fiches relues à la main (v0.84 : tirage varié, contrôle de la relecture, mesure mensuelle du tri, de la catégorie, de la gravité et du lieu) |
| `crises.py` | Chronologies de crise (incidents liés sur plusieurs jours) |
| `agenda.py` | Jours fériés, élections, fêtes religieuses |
| `reports.py` | Agrégateur de rapports (think tanks, OI, ONG) |
| `early_warning.py`, `admin1.py` | Alerte précoce mondiale par subdivision (niveau le plus fin des tendances) |
| `indicators.py` | Indicateurs structurels par pays (FMI, Banque mondiale, BCE) |
| `foresight.py` | Tendances de risques par région et par pays (méthode d'anticipation, voir `doc/FORESIGHT.md`) |
| `chains.py` | Chaînes de risque composées (v0.33, étape 1) : prévisions Open-Meteo sur 300 points France + vigilances + agenda → conditions ET / OU / k parmi n / séquence → impacts par plateau ; moteur commun `docs/foresight-chains.js` exécuté par node (`tools/chains_eval.js`) ; voir `doc/FORESIGHT_CHAINES.md` |
| `country_detail.py`, `fcdo.py` | Fiches pays détaillées (villes, aéroports, secours, santé, texte FCDO) |
| `traffic.py` | Instantané du trafic aérien (adsb.lol) |
| `profiles.py`, `practical.py` | Profils économiques et informations pratiques (Banque mondiale, FMI, Wikidata) |
| `enrich.py` | Titres d'articles pour les événements GDELT |
| `analytics.py` | Statistiques par pays et séries temporelles pour l'onglet Analyses |
| `notify.py` | Alertes Telegram / e-mail, point quotidien |
| `brief_mail.py` | Synthèse programmée (v0.79) : « Mon briefing » par e-mail, chaque matin ou chaque lundi, aux comptes qui l'ont demandé |
| `alertes_sites.py` | Alertes près des sites par compte (v0.100) : gravité et familles choisies, envoi par e-mail ; choix et mise en forme partagés avec `webhooks.py` |
| `webhooks.py` | Teams, Slack, webhook (v0.83) : alertes graves près des sites du compte et « Mon briefing » dans le canal relié ; contrôle de l'adresse, formats, reprise après panne |
| `providers.py` | Annuaire des prestataires : fiches inscrites (Supabase, clé publique) + repérés par Angor → `docs/data/providers.js` |
| `legal.py` | Informations légales : `config/legal.json` → `docs/data/legal.js` (+ licences des sources, champs manquants) |
| `accounts.py` | Signe de vie à la base Supabase à chaque collecte (projet gratuit maintenu actif) |
| `publish.py` | Mémoire du robot, fusion, écriture des fichiers publiés, archives, empreintes de cache |

| `radar/` | Health & Security Radar hebdomadaire (v0.30) : voir la partie « Radar hebdomadaire » ci-dessous |

Scripts hors robot : `historique.py` (base historique sur 5 ans, lancé à la main), `radar.py` (Radar hebdomadaire, robot
`radar.yml` du lundi), `tools/` (outils ponctuels :
reconstruction des pays, sources presse, évaluation du tri, relais IA Cloudflare, modèles de workflow).

## Radar hebdomadaire (`radar.py`, `veille/radar/`, v0.30)

Bulletin hebdomadaire santé et sûreté des voyageurs d'affaires (14 régions, en anglais américain), au format de l'édition de
référence « Health & Security Radar ». Il réutilise la mémoire d'Angor comme **filet à candidats** (le tri automatique garde
presque tous les vrais incidents mais seulement la moitié de ses titres de presse en sont : tout candidat est vérifié).
Robot à part (`.github/workflows/radar.yml`, modèle `tools/github-actions-radar.yml`), le lundi à 05:15 UTC, qui **lit**
le cache de la collecte sans jamais l'écrire.

```mermaid
flowchart LR
  S[(data/store.json<br>événements, avis)] --> P[pack.py<br>gel de la semaine<br>14 régions]
  A[agenda, édition précédente] --> P
  P --> W[writer.py<br>1 appel IA par région<br>recherche + lecture web]
  W --> V[writer.verify_region<br>contrôle par un 2e appel]
  V --> E[edition.py + checks.py<br>assemblage, contrôles]
  E --> R[render.py<br>HTML → PDF Chrome]
  E --> D[docx.py<br>Word .docx]
  E --> J[journal.py<br>journal interne]
  R & D & J --> B[(Supabase « angor-radar »<br>compartiment privé)]
  B --> M[mailer.py<br>brouillon → relecteur<br>diffusion → liste]
```

| Module | Rôle |
|---|---|
| `regions.py` | Les 14 régions éditoriales et le rattachement des 250 codes pays d'Angor |
| `pack.py` | Gel de la semaine (lundi 00:00 → dimanche 23:59:59 UTC) : candidats classés par région (gravité × catégorie × cotation × recoupement), avertissements météo regroupés, avis officiels et changements depuis l'édition précédente, agenda, fiches de la semaine passée |
| `writer.py` | Rédaction d'une région par appel à l'API Anthropic avec les outils serveur `web_search` et `web_fetch` (consigne `config/radar_prompt.md`), puis contrôle indépendant (`config/radar_verify.md`) ; budget plafonné, reprise des pauses, repli sur les anciennes versions d'outils, région en échec = lacune déclarée |
| `edition.py`, `checks.py` | Assemblage (identifiants `RR-D00`, annexe `R01…`, liens suivi / clôtures / agenda) et contrôles automatiques (14 régions, dates ≤ clôture, vert justifié, anglais américain, consignes creuses), choix du 60-second read |
| `render.py`, `print.css`, `icons.py`, `fonts/` | Page HTML imprimable et PDF A4 par Chrome sans fenêtre (couverture paysage avec carte cliquable numérotée, cartes de situation par région, fiches réduites sur deux colonnes pour les régions calmes, pages numérotées), image de la carte ; pictogrammes SVG (domaine, type de risque) ; police Inter intégrée (OFL) |
| `docx.py` | Version Word éditable (Office Open XML), bibliothèque standard uniquement |
| `journal.py` | Journal interne (couverture, sources, contrôles, points à relire), jamais diffusé |
| `storage.py` | Archive `data/radar/<dimanche>/` et compartiment privé Supabase `angor-radar` (le dépôt public ne reçoit rien) |
| `mailer.py` | Envoi SMTP, un message par destinataire, PDF + Word en pièces jointes |

Demandes depuis le site (v0.211) : `docs/rapport-ia.js` écrit dans `radar_editions`, `demandes.py` tient la file, `options.py` valide les
réglages (thème, zones, langue, dates, format) et complète la consigne, `lang.py` traduit la mise en page (en, fr, es).

Circuit de validation (réglage `validation` de `config/radar.json`) : le lundi, brouillon + journal au relecteur
(`RADAR_REVIEWER`) ; la diffusion à la liste (`RADAR_RECIPIENTS`) se lance à la main (`etape = diffuser`), une seule fois par
édition (trace `sent.json`). Sans validation : envoi direct à la liste.

## Site (`docs/`)

Pages statiques, JavaScript « vanilla » en modules auto-exécutés (IIFE), aucune étape de compilation.
Bibliothèques recopiées dans `docs/vendor/` (Leaflet, MarkerCluster, MapLibre, Chart.js, icônes Lucide).
Détails : [FRONTEND.md](FRONTEND.md).

| Page | Scripts | Rôle |
|---|---|---|
| `index.html` | `app.js` (+ `ew.js`, `gonogo.js`, `import-sites.js`, `account.js`) | Carte et tous les onglets |
| `report.html` | `report.js`, `dossier.css` | Rapport pays (écran + PDF A4) |
| `brief.html` | `brief.js`, `report.css` | Brief de mission |
| `aide.html` | — | Aide utilisateur |
| `help.html` | — | Aide en anglais, générée depuis `aide.html` (`tools/build_help_en.py`, ne pas modifier à la main) |
| `compte.html`, `admin.html` | `compte.js`, `admin.js`, `account.js` | Comptes, administration (Supabase) |
| `prestataire.html` | `prestataire.js`, `providers-lib.js`, `account.js` | Espace prestataire (fiche, justificatifs, photos, demandes, avis) et fiche publique |
| `legal.html`, `mentions-legales.html`, `cgu.html`, `cgv.html`, `confidentialite.html`, `sous-traitance.html`, `licences.html` | `legal.js`, `legal.css` | Informations légales (contenu variable : `config/legal.json`) |
| `sw.js`, `manifest.webmanifest` | — | Application installable, cache hors ligne |

## Services externes

| Service | Usage | Où |
|---|---|---|
| GitHub Actions | Robot de collecte (`.github/workflows/collecte.yml`), historique, tests | Dépôt |
| GitHub Pages | Hébergement du site (`docs/`), domaine angor.fr | Dépôt |
| Cache GitHub Actions | Mémoire du robot (`data/`) entre deux collectes, sans commit | `collecte.yml` |
| Cloudflare Worker | Relais IA (la clé Anthropic ne peut pas être dans un site public) | `tools/buddy-worker.js` |
| Supabase | Comptes, validation admin, safety check, notifications, déclenchement d'une collecte | `supabase/` |
| Anthropic API | Tri et résumés (robot), Travel buddy (relais), rédaction du Radar hebdomadaire — facultatif | `veille/llm.py`, `veille/radar/writer.py` |
| Brevo (SMTP) | Envoi du Radar hebdomadaire (et des e-mails de connexion via Supabase) | `veille/radar/mailer.py` |

## Principes de conception (à préserver)

1. **Gratuit par défaut** : toute fonction doit marcher sans clé payante ; une clé ajoute de la qualité, jamais une dépendance.
2. **Une source en panne ne casse rien** : chaque connecteur et chaque étape annexe est isolée.
3. **Aucun secret dans le dépôt ni dans le site** : `.env` et GitHub Secrets uniquement ; le site ne reçoit que des données publiques.
4. **Les sites clients ne sont jamais publiés** (`VS_PUBLIC=1` en ligne, `SITES_JSON` en secret).
5. **Événements, jamais personnes** (RGPD) ; **titre + résumé + lien**, jamais l'article complet (droit d'auteur) ; licence de chaque source respectée.
6. **Une seule source de vérité** pour la taxonomie (`model.py`, exportée dans `data.js`).
