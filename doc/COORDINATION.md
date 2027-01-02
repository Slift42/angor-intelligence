# Angor Coordination (lot 1 : base de données)

Outil de coordination des perturbations d'un centre d'assistance (habitation, dépannage automobile, travel, santé…) :
signaux → qualification → dossier → escalade (états A à E) → workflow en 5 étapes, leviers, RACI → fil de discussion,
KPI du plateau → SitRep. Cadrage et lots : note de projet `claude/coordination_projet.md` ; maquette interactive :
artefact « Angor Coordination ».

## Installer
Dans Supabase → SQL Editor, après `supabase/schema.sql` : exécuter `supabase/coordination.sql` (relançable).
Puis, connecté en administrateur Angor, ouvrir `coordination-admin.html` (lien « Opérations » de la page
Administration) : « Nouvelle organisation », « Charger le paramétrage type », puis onglet Membres pour nommer
l'administrateur des opérations (la personne doit avoir un compte Angor validé).

## Page de coordination (`docs/coordination.html`), lot 2
| Onglet | Contenu |
|---|---|
| Signaux | registre (à traiter, dossiers, écartés, tous sur 14 jours) ; qualification : surveiller (B), écarter, ouvrir un dossier (C, D, ou E pour un coordinateur) avec dimension, famille, plateau, responsable et périmètre |
| Veille Angor | événements Angor des pays suivis (`settings.watch_countries`, FR par défaut), gravité ≥ `settings.watch_min_severity` (2 par défaut), 72 dernières heures ; « Créer un signal » (un événement ne devient qu'une fois un signal : index `ops_signals_angor`) |
| Saisie manuelle | un fait opérationnel (jamais une personne) : source, lieu, plateau, dimension, famille |
| Dossiers ouverts | état, référence, plateau, responsable ; un clic ouvre le dossier |

## Suivi d'un dossier (`coordination.html#case-<id>`), lot 3
- En-tête : état, référence, plateau, responsable, gain attendu des leviers activés ; changement d'état motivé
  (`ops_set_state`) ; clôture avec résumé, en deux clics (`ops_close_case`, coordinateurs).
- Cycle de traitement : 5 étapes × 3 actions (`ops_set_step`) ; leviers du catalogue : proposer, activer, lever
  (`ops_set_lever`) ; « qui fait quoi » : RACI de l'état courant.
- Fil (messages des membres, rôle agent et plus, et annonces système de chaque décision) et journal.
- Temps réel : client minimal du protocole Supabase Realtime dans `coordination.js` (canal par dossier, changements de
  `ops_messages`, `ops_case_events`, `ops_case_levers`, `ops_cases`, soumis aux mêmes règles d'accès que les lectures,
  jeton renouvelé transmis au canal). Indicateur « en direct » ; sinon relecture toutes les 15 secondes.
- Un bloc n'est jamais redessiné pendant qu'on y écrit (motif, message, résumé).
- SitRep (lot 5) : bouton en haut du dossier. Texte composé à l'instant (situation, impact par plateau, décisions,
  leviers, avancement, prochaines actions ou clôture, indices d'anticipation), retouchable avant diffusion : copier,
  imprimer / PDF (seul le SitRep est imprimé), télécharger (.txt), publier dans le fil (2 000 caractères au plus).
  Signé par la fonction du membre, jamais par son e-mail.
- KPI (lot 4) : plateaux du dossier (tous les plateaux actifs si aucun), points `ops_kpi_points` depuis 6 h avant
  l'ouverture. Tuiles de la dernière tranche face aux seuils du plateau ; alerte et suggestion « passer en D » après deux
  tranches en dépassement ; capacité manquante = reçus − (capacité normale + gains des leviers activés) ; courbe
  (Chart.js, déjà dans `docs/vendor`) et tableau. Rafraîchi en direct à chaque nouveau point de l'organisation.

Les événements viennent des données détaillées de la carte (coffre des comptes validés, `vault.js`) ; à défaut, de la
version publique `guest.js`. La liste se rafraîchit toutes les 30 secondes (temps réel au lot 3).

## Anticipation (lot 6) : des alertes aux faisceaux d'indicateurs faibles
**Fait ou prévision.** `ops_signals.nature` vaut `fait` (incident, accident, perturbation déjà survenus) ou `prevision`
(pourrait arriver), avec `expected_at`. Les vigilances (Meteoalarm, Vigicrues, NWS, étiquette `warning`) importées
d'Angor sont des prévisions ; la saisie manuelle demande la nature.

**Indices** (`docs/coordination-anticipation.js`, fonctions pures) : événements Angor (prévisions jusqu'à l'horizon,
faits des 24 dernières heures), actualités du fil qui annoncent quelque chose (mots « vigilance, prévu, attendu, préavis,
grève, expected, forecast… »), agenda Angor (`calendar.js` : jours fériés, grèves annoncées), signaux de l'organisation,
hausse naissante d'un plateau (dernière demi-heure ≥ 120 % de sa référence).

**Faisceau** (`ops_patterns`) : code, nom, famille de dossier, horizon (h), seuil, hausse attendue par plateau (%),
indicateurs `{label, source: event|news|calendar|signal|kpi|any, kind: prevision|fait|any, categories, words,
min_severity, max_severity, scope: watch|abroad|all, desk, weight}`. Un indicateur compte une fois. Score ≥ seuil :
pré-alerte ; ≥ seuil / 2 : à surveiller. Faisceaux types : bouton du back-office (tempête, crue, neige et verglas,
canicule, grands départs, grèves, crise à l'étranger), une famille de dossier par scénario.

**Pré-alerte ou situation en cours (v0.194)** : `stageOf` compare les points des indices annoncés (prévisions) et des faits constatés ;
si les faits pèsent plus, `stage = now` : objet « Situation en cours - … », titre du signal, page de preuves et onglet Anticipation.

**Périmètres (v0.194, back-office, sans SQL)** : un impact vise un métier (`HAB`, `AUTO`…). Il s'applique au plateau qui porte ce code et
à ceux dont c'est le métier (`settings.desk_alerts[id].trade`), si la zone touche leurs pays (`regions`, `countries` ; vide = partout).
Un centre d'appels par pays = un plateau par pays (bouton « Dupliquer »). `settings.pattern_zones[code]` limite un scénario à des zones.

**Point du matin (v0.200)** : `veille/coordination_matin.py`, un e-mail par jour au plus et par liste qui l'a coché
(`desk_alerts[id].digest`, `daily_digest`) : pré-alertes de 6 à 72 h sans retour, scénarios entre 60 et 100 % de leur seuil.

**Régions françaises (v0.199)** : `desk_alerts[id].countries` accepte « FR-BRE »… (13 régions de métropole). Une position appartient à la
région du point de veille le plus proche (`frRegion` / `fr_region`, docs/coordination-zones.js) ; un fait national (« FR-* ») vaut pour
toutes. « Essayer ce périmètre » (`replay`) rejoue 30 jours de pré-alertes et les événements en mémoire, sans rien enregistrer.

**Fiabilité (v0.198)** : une chaîne que les faits ne confirment jamais (`unproven`) est plafonnée à « à surveiller ». Le bilan des faits est
écrit 6 h après la période, même sans KPI (`kpi_pending`, complété pendant 7 jours).

**Seuils par type de risque (v0.192)**, planchers appliqués quel que soit le réglage (un réglage plus haut reste maître) : évacuation 5,
grands départs 5, panne téléphonique 5 ; tempête et crue 4 dans les pays des équipes (`base_countries`), 4,5 ailleurs ; autres : 4.
Origine, revue des 54 premières pré-alertes (21 au 25/12/2026) : 15 « panne téléphonique » sans objet (corrigées en v0.179), 11 de
l'ancienne formule mondiale, non évaluables ; sur les 28 autres, 8 suivies du même risque dans la zone, 7 ailleurs dans le même
pays, 13 sans suite constatée (10 fenêtres encore ouvertes ce jour-là). Rejouées avec ces règles : 14 envois, dont 7 des 8 confirmées.
Mots des indicateurs : début de mot obligatoire, mot entier jusqu'à 4 lettres. Chaque indice doit reposer sur un fait qui lui est propre.
**Bilan** : l'événement doit arriver après l'envoi, dans la zone annoncée (300 km ou le pays), hors indices déclencheurs ;
« ailleurs » = même pays, compté comme non confirmé ; « déjà en cours » = la situation avait commencé à l'envoi.

**Projection** : référence d'un plateau = 3e quartile des appels reçus sur 7 jours ; pic = référence × (1 + hausse) ;
manque = pic − capacité normale ; leviers proposés par gain décroissant jusqu'à couvrir le manque.

**Apprentissage** : `ops_learned_impacts(org)` mesure, pour chaque dossier ayant une famille et un plateau, le pic
(6 h avant l'ouverture → clôture, 48 h au plus) face à la référence des 7 jours précédents ; médiane par famille et par
plateau, utilisée dès 3 dossiers. D'où l'importance de renseigner la famille à l'ouverture des dossiers.

**Faisceaux « capacité »** (`effect = 'capacite'`) : les impacts sont des baisses de capacité en % ; pic = référence
(demande habituelle), capacité restante = capacité normale × (1 − baisse). Types : prestataires (grève, défaillance),
panne téléphonie ou informatique, épidémie chez les agents. Pas d'apprentissage automatique pour ces faisceaux (la baisse
de capacité ne se lit pas dans les appels reçus).

**Faisceaux « composés »** (chaînes de risque, étape 2, suivi n° 80 ; v0.33) : un faisceau par chaîne de risque
(`docs/foresight-chains.js`, [`FORESIGHT_CHAINES.md`](FORESIGHT_CHAINES.md)). Les résultats des chaînes (`docs/data/chains.js`
pour la page, `data/chains.json` pour le robot, ignorés au-delà de 12 h) deviennent des indices « prévision » d'origine
`chain` : catégorie = code de la chaîne, gravité 1 à surveiller, 3 pré-alerte, 4 alerte ; date = début de la pré-alerte ;
« pourquoi » = pour les 3 points les plus touchés, les deux critères les plus forts au pic (valeur, degré). Le faisceau
composé (`chainPattern`) a un indicateur de source `chain` (pré-alerte, poids 3 = seuil ; à surveiller, poids 1,5) et la
hausse naissante du plateau principal ; aucune colonne nouvelle dans `ops_patterns`. Hausse par plateau : apprise sur les
dossiers (même famille) sinon celle de la chaîne × son intensité (`hausse_estimee`), sinon la hausse paramétrée ; fin de la
période d'impact = fin des impacts de la chaîne. Familles partagées avec les faisceaux types (tempête, crue, neige et
verglas, canicule) ; nouvelles : « Demande · feux de végétation », « Demande · aérien ». **Un seul signal par scénario** :
un signal d'anticipation ouvert du même code **ou de la même famille** dans l'horizon bloque les autres (page et robot ;
le robot traite les faisceaux composés en premier, pour que le signal porte le « pourquoi »). Les 6 faisceaux composés
sont ajoutés par « Charger les faisceaux types » (les faisceaux existants ne changent pas). `tests/test_coordination.py`
vérifie qu'ils suivent `config/foresight/chains/*.json` (codes, plateaux, hausses).

**Actualités** : une actualité qui annonce quelque chose est une prévision ; une actualité d'une catégorie
opérationnelle (météo, panne, cyber, santé, mouvement social, attaque) qui n'annonce rien est un fait ; le reste est écarté.

**Anticipation automatique (robot)** : `veille/coordination.py`, appelé en fin de collecte (toutes les 30 minutes).
Pour chaque organisation dont `settings.auto_anticipation` est vrai (case du back-office) : lecture des faisceaux actifs,
plateaux, signaux récents, KPI 7 jours, leviers et hausses apprises (clé `SUPABASE_SERVICE_KEY`) ; évaluation par
`node tools/anticipation_eval.js` (même moteur que la page) sur les événements, actualités et agenda de la collecte et
sur `data/chains.json`, écrit juste avant par `veille/chains.py` ;
pour chaque pré-alerte sans signal d'anticipation du même code ou de la même famille dans l'horizon : création du signal
(`evidence.auto`, `evidence.chain` pour un faisceau composé) et message Telegram (rubrique « Pourquoi : » pour une chaîne) au groupe `settings.telegram_chat_id` (bot `TELEGRAM_BOT_TOKEN`). Journal de collecte :
« Coordination : N organisation(s) … pré-alerte(s) … signal(aux) créé(s) … message(s) Telegram ». Désactivé par défaut,
sans effet sans clé de service, sans node ou sans organisation volontaire ; une erreur ne bloque jamais la collecte.
Tests : `tests/test_coordination_robot.py` (vrai moteur, base et Telegram simulés).

**Listes de diffusion e-mail et retours des plateaux (v0.66).** À la place du groupe Telegram (toujours possible), chaque
signal créé part par e-mail, en copie cachée, à la liste générale (`settings.alert_emails`) et aux listes des plateaux
touchés par le faisceau (`settings.desk_emails`, `{id du plateau: [adresses]}`), réglées dans le back-office (onglet
Organisation). Envoi par le serveur du robot : Secrets `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` et
l'expéditeur `SMTP_FROM` (adresse validée chez le fournisseur d'envoi). Chaque e-mail porte trois boutons de retour vers
`retour.html?t=<jeton>&v=acted|known|irrelevant` : la page n'enregistre rien à l'ouverture (les antivirus de messagerie
ouvrent les liens), la personne confirme son choix et l'impact constaté (aucun, faible, moyen, fort), avec un commentaire
facultatif. Le jeton (aléatoire, valable 30 jours) n'est jamais stocké : seulement son empreinte SHA-256, dans
`ops_signal_feedback` (une ligne par signal et par liste : le retour vaut pour le plateau, jamais pour une personne ;
aucune adresse e-mail en base hors des réglages). Fonctions publiques `ops_feedback_view` et `ops_feedback_answer`
(clé publique, jeton exigé). Ces retours alimentent le bilan des anticipations (chantier « ce qui a été anticipé, ce qui
est arrivé, avec quel impact »). Journal : « … signal(aux) créé(s) · N e-mail(s) · M message(s) Telegram ». Tests :
`tests/test_coordination_emails.py`.

**Calibrage sur l'historique** : back-office → Faisceaux → « Calibrer sur votre historique ». 1) importer l'historique
des KPI (Coordination, onglet Rapports & Analytics, plusieurs mois ; v0.125) ; 2) coller les épisodes passés `debut;fin;famille;plateaux;titre`. Chaque épisode
devient un dossier `HIST-AAAAMMJJ-xxxx` clos (`ops_import_episode`, back-office seulement ; dates passées, 30 jours au plus,
plateaux reconnus ; réimport sans doublon ; deux lignes de journal, rien dans le fil). `ops_learned_impacts` mesure alors
la hausse réelle de chaque épisode (référence : 7 jours avant).

**Signal d'anticipation** : créé depuis un faisceau (`source = 'Anticipation · CODE'`, nature prévision, état B), avec
les indices et les impacts dans `evidence` ; il se qualifie comme les autres (dossier préventif en C).

## Back-office des opérations (`docs/coordination-admin.html`)
| Onglet | Contenu |
|---|---|
| Organisation | nom, préfixe des dossiers, familles de perturbations, rappel affiché en tête du fil ; paramétrage type |
| Membres | ajout par e-mail (`ops_add_member`), rôle, fonction (utilisée par la RACI), plateaux suivis ; retrait |
| Plateaux | liste des plateaux ; fenêtre « Paramétrer » / « + Ajouter un plateau » (v0.126) : nom, code, actif, adresses e-mail, types de risque retenus, zones couvertes (régions et pays), capacité normale par demi-heure, seuils (réponse min. %, attente max. s, abandon max. %) |
| Leviers, RACI et faisceaux (v0.125) | catalogue des leviers (suppression refusée s'il a servi) ; RACI par état (B à E) et par étape ; scénarios d'anticipation et leurs indicateurs faibles, faisceaux types, hausses apprises, épisodes historiques |

L'import CSV des KPI des plateaux (`plateau;debut;recus;traites;capacite;taux_reponse;attente_moy_s;taux_abandon;file`,
une ligne par plateau et par demi-heure, tranche existante remplacée) est dans la Coordination, onglet Rapports & Analytics (v0.128),
pour les administrateurs des opérations (v0.125).

**Risques suivis et alertes événements (v0.134–v0.135).** Les plateaux suivent les risques de la matrice Angor (catégories
de la carte, `docs/coordination-risks.js`), regroupés en familles (6 familles Angor + `settings.risk_families`) et en
bundles (`settings.risk_bundles` = familles + risques), dans l'onglet des Réglages « Risques & bundles ». En mode
« Choisis », un plateau reçoit (1) les pré-alertes dont les risques en jeu (`patternRisks`) croisent ses risques, plus
celles qui annoncent un impact sur lui si la case est cochée ; (2) s'il active « Alertes événements », un e-mail par
nouvel événement Angor d'un de ses risques, dans ses zones (à défaut : pays suivis de l'organisation), au-dessus de sa
gravité minimale (`veille/coordination_events.py`, signal « Alerte Angor », mêmes boutons de retour, 15 au plus par
organisation et par passage). Rapports & Analytics : menu « Type d'alerte ».

**Profil d'alerte d'un plateau (v0.126–v0.127).** Rangé dans `ops_orgs.settings.desk_alerts[id du plateau] =
{emails, patterns, regions, countries}` (`desk_emails` reste écrit en miroir). Le robot (`veille/coordination.py`) envoie
une pré-alerte à la liste d'un plateau si : (1) risques suivis : le code du faisceau est choisi, un par un ou dans un
ensemble de risques réutilisable (`settings.risk_sets`, `desk_alerts[id].sets`, v0.131), ou, en mode automatique,
le faisceau annonce un impact sur ce plateau ; (2) zones : aucune zone, ou un indice situé dans ses pays (pays de ses
régions + pays choisis), ou un indice sans lieu (signal interne, KPI). Les pays des zones s'ajoutent aux pays suivis de
l'organisation pour évaluer les faisceaux (même règle sur la page : `effectiveWatch`). Le signal garde les pays de ses
indices (`evidence.countries`). Régions et noms de pays : `docs/coordination-zones.js` (`tools/coord_zones_build.py`).

L'administrateur des opérations ne lit pas la table des comptes : `ops_member_list` ne lui donne que le nom, l'e-mail
et le statut des membres de son organisation. Le dernier `ops_admin` ne peut être ni retiré ni rétrogradé (sauf par un
administrateur Angor ou par la suppression du compte).

## Rôles (par organisation, table `ops_members`)
| Rôle | Peut |
|---|---|
| viewer | tout lire dans son organisation |
| agent | + écrire dans le fil de discussion |
| supervisor | + créer et qualifier des signaux, ouvrir un dossier jusqu'à D, cocher les étapes, proposer et activer des leviers |
| coordinator | + passer en crise (E) ou en sortir, clore un dossier |
| ops_admin | + back-office : membres et fonctions, plateaux et seuils, catalogue de leviers, RACI, KPI importés |

## Tables
`ops_orgs`, `ops_members`, `ops_desks` (plateaux et seuils), `ops_lever_catalog`, `ops_raci`, `ops_signals`, `ops_cases`,
`ops_case_events` (journal, ajout seul), `ops_case_levers`, `ops_messages` (fil, temps réel), `ops_kpi_points` (par plateau
et par demi-heure, jamais par agent), `ops_signal_feedback` (retours des plateaux sur les pré-alertes, v0.66).

## Règles
- Dossiers, journal et leviers ne s'écrivent que par les fonctions `ops_open_case`, `ops_set_state` (motif obligatoire),
  `ops_set_lever`, `ops_set_step`, `ops_close_case` (résumé obligatoire) : chaque décision est tracée dans le journal et
  annoncée dans le fil, dans la même transaction.
- L'auteur et la fonction d'un message sont posés par le serveur (pas d'usurpation) ; seuls les messages système
  viennent des fonctions de décision.
- Temps réel : `ops_messages`, `ops_case_events`, `ops_case_levers`, `ops_kpi_points`, `ops_cases`, `ops_signals` sont ajoutées à la
  publication `supabase_realtime`.

## Tester
Sur un PostgreSQL local : `tools/supabase_stub.sql`, `supabase/schema.sql`, puis `supabase/coordination.sql` (deux fois).
Vérifié le 01/12/2026 : superviseur qui ouvre un dossier, active un levier et coche une étape ; refus du passage en crise
par un superviseur, d'un changement d'état sans motif, de toute écriture directe dans le journal ou les dossiers, d'un
signal créé par un agent et d'un faux message système ; auteur usurpé remplacé par l'auteur réel ; utilisateur extérieur
qui ne voit rien ; anonymes sans accès.

## Suite
Lot 4 bis : connecteur téléphonie (ACD) pour remplacer l'import CSV ; SitRep rédigé par l'IA (synthèse) et export Word ; notifications de pré-alerte ; lot 4 : KPI réels ; lot 5 : SitRep.

## Alertes pertinentes (v0.209, 26/12/2026)

Trois e-mails signalés par Stef, trois causes, trois règles :

| Cas | Cause | Règle |
|---|---|---|
| « Après l'attentat de Trappes, le poison du racisme à Lisieux » envoyé comme alerte terrorisme | fiche jamais lue par l'IA au moment de l'envoi, jugée sur le seul mot « attentat » | `press.aftermath` (toutes langues latines) et `triage.alertable` : pas d'e-mail avant lecture |
| Carte réduite à des frontières | fond Natural Earth, sans rues | `veille/carte_mail.py`, fond topographique Esri (usage interne, mention obligatoire ; accord nécessaire avant une vente) |
| Pré-alerte Inde : attaque à Dhanbad et évacuation à Kulgam | un article sans position valait pour tout le pays ; « évacuation » d'un village comptée comme un rapatriement | `NEAR_KM` et `national` dans le moteur, position des articles du fil |

Mesure sur les 63 pré-alertes du 21 au 26/12 : environ la moitié n'avait qu'un seul indice réellement situé.
À surveiller dans le journal : « Cartes des e-mails : … », « pré-alerte(s) relue(s) avec les règles du jour ».

## Indices officiels dans les scénarios de crise (v0.232)

Trois indices s'ajoutent d'office (`EXTRA` dans `docs/coordination-anticipation.js`), sans modifier `ops_patterns` :

| Indice | Origine | Durée | Évacuation | Crise à l'étranger | Vols perturbés |
|---|---|---|---|---|---|
| Alerte officielle à la population (en cours, ou 2 en 12 h) | `officiel` | 24 h | 3 | 2 | 2 |
| Espace aérien fermé par l'État | `ciel` | 24 h | 2 | 2 | 3 |
| Avis de voyage durci à 3 ou 4 | `avis` | 48 h | 2 | 2 | – |

Règles inchangées : au moins deux indices, de sources différentes, dans la même zone ; seuil plancher de 5 pour l'évacuation. Ces indices
valent pour tout le pays. Limite : les alertes officielles ne couvrent que les pays relayés par QNA.
