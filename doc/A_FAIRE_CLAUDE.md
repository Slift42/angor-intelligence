# Tâches des séances autonomes de Claude

Tenu à jour à chaque séance autonome (le suivi complet est le tableau « Angor – tâches en attente », onglet Inventaire).
Une séance = une branche `claude/auto-AAAAMMJJ-HHMM` et une pull request « Séance autonome … », jamais de push sur `main`.

## Fait

| Date | Suivi | Tâche | PR |
|---|---|---|---|
| 04/12/2026 | axe A/C | Source mondiale NGA ASAM (sûreté maritime : piraterie, abordages, détournements, attaques de navires) ; preuves pour la vérification des chaînes criminalité et violence ; pays des eaux et noms de mers ; cotation A | « Séance autonome 2026-12-04 : NGA ASAM, sûreté maritime mondiale » |
| 02/12/2026 | n° 79 | Chaînes de risque, étape 1 : format, moteur `docs/foresight-chains.js`, 6 chaînes France, `veille/chains.py` (Open-Meteo, 300 points), tests | n° 1 (fusionnée) |
| 02/12/2026 | n° 81 | Chaînes de risque, étape 3 : page « Risques à venir » (séance interactive) | n° 3 (fusionnée) |
| 02/12/2026 | n° 80 | Chaînes de risque, étape 2 : faisceaux « composés » dans Coordination (onglet Anticipation, robot, Telegram, pourquoi critère par critère, un seul signal par scénario) | « Séance autonome 2026-12-02 : chaînes de risque, étape 2 » |

## Restant, par priorité

**P2**
- n° 82 – Chaînes, étape 4 : outil de calibration ONISR en PR n° 5 (séance interactive) ; ensuite proposer les nouvelles
  hausses d'après le rapport, puis CatNat (habitation) et BDIFF (feux).
- n° 83 – Chaînes, étape 5 : échelle mondiale. **Attend la fusion de la PR de l'étape 2.**
- n° 21 – Tendances régionales, une région par séance : suivante `mena`, puis sas, sea, cafr, safr, eas, eeca, cam, sam,
  nam, bal, ceu, neu, oce.
- n° 9 – Pays sans flux RSS direct : compléter `config/press_outlets.json` d’après la liste d’État des sources (après publication).

**P1 – sources (séance du 04/12)** :
- Maritime, suite : chaîne « menace maritime » (axe A : incidents ASAM des 30 derniers jours par zone maritime + avis
  UKMTO/JMIC + agenda) avec son bloc `verification` (catégories `crime`, `attack`, tag `maritime`) ; points de veille
  = grands ports et détroits (Bab-el-Mandeb, Ormuz, Malacca, golfe de Guinée).
- ReCAAP ISC (Asie) et MDAT-GoG (golfe de Guinée) : pas d'API connue ; vérifier un flux ou un export public avant tout.
- Santé : Africa CDC, PAHO (voir PR Cloudflare Radar) ; aviation : NOTAM FAA (clé gratuite).
- Compteur des sources ajoutées par les séances autonomes, par région : Monde/maritime (toutes mers, d'abord
  Afrique de l'Ouest, mer Rouge, océan Indien, Asie du Sud-Est) : **+1, NGA ASAM (04/12)** ; Monde/internet : +1
  Cloudflare Radar (03/12, PR ouverte) ; Monde/aviation : +1 EASA CZIB (03/12, PR ouverte).

**P3**
- n° 84 – Chaînes, étape 6 : notation des pré-alertes. Attend la fusion de l'étape 2.
- n° 12, 13, 14, 16, 17, 20, 25, 26, 27 et suivants : sources, localisation, doublons, traductions, dette technique.

## Actions en attente de Stef

- PR « Séance autonome 2026-12-04 : NGA ASAM » : après fusion et publication, `python collecte.py --only nga_asam` sur
  le PC (l'API peut refuser les machines de GitHub), puis « État des sources » ; crédit à ajouter dans
  `config/legal.json` (texte exact dans la PR).
- Fusionner d'abord la PR n° 6 (correctif urgent), puis relire et fusionner la PR « chaînes de risque, étape 2 » (aucune
  modification de base de données) ; après `publier.bat`, back-office → Faisceaux → « Charger les faisceaux types » pour
  ajouter les 6 faisceaux composés à l'organisation pilote, puis regarder l'onglet Anticipation.
- Après publication, lire dans le journal de collecte la ligne « Chaînes de risque : … » (une fois par collecte).
- Si la note `claude/foresight_chaines.md` du projet diffère de `doc/FORESIGHT_CHAINES.md` (version courte rédigée sans
  accès au projet), recopier la note complète ou demander à Claude de la fusionner.
- Toujours en attente (suivi) : n° 70 (relancer `schema.sql` puis `coordination.sql` avant le prochain `publier.bat`),
  n° 23 (`tools/check_foresight_sources.py` sur le PC), n° 74 (historique KPI et épisodes).
