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

Les événements viennent des données détaillées de la carte (coffre des comptes validés, `vault.js`) ; à défaut, de la
version publique `guest.js`. La liste se rafraîchit toutes les 30 secondes (temps réel au lot 3).

## Back-office des opérations (`docs/coordination-admin.html`)
| Onglet | Contenu |
|---|---|
| Organisation | nom, préfixe des dossiers, familles de perturbations, rappel affiché en tête du fil ; paramétrage type |
| Membres | ajout par e-mail (`ops_add_member`), rôle, fonction (utilisée par la RACI), plateaux suivis ; retrait |
| Plateaux | code, nom, capacité normale par demi-heure, seuils (réponse min. %, attente max. s, abandon max. %), actif |
| Leviers | code, libellé, gain de capacité, fonction qui l'active, état minimal ; suppression refusée s'il a servi |
| RACI | R, A, C, I par état (B à E) et par étape du workflow |
| KPI | derniers points reçus (48 h) ; import CSV `plateau;debut;recus;traites;capacite;taux_reponse;attente_moy_s;taux_abandon;file`, une ligne par plateau et par demi-heure, vérifié avant envoi, tranche existante remplacée |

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
et par demi-heure, jamais par agent).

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
Lot 4 : KPI réels du plateau dans le dossier (courbe, seuils, projection avec les leviers) ; lot 5 : SitRep ; lot 4 : KPI réels ; lot 5 : SitRep.
