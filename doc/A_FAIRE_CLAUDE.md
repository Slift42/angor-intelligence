# Tâches des séances autonomes de Claude

Tenu à jour à chaque séance autonome (le suivi complet est le tableau « Angor – tâches en attente », onglet Inventaire).
Une séance = une branche `claude/auto-AAAAMMJJ-HHMM` et une pull request « Séance autonome … », jamais de push sur `main`.

## Fait

| Date | Suivi | Tâche | PR |
|---|---|---|---|
| 02/12/2026 | n° 79 | Chaînes de risque, étape 1 : format, moteur `docs/foresight-chains.js`, 6 chaînes France, `veille/chains.py` (Open-Meteo, 300 points), tests | « Séance autonome 2026-12-02 » |

## Restant, par priorité

**P1**
- n° 80 – Chaînes, étape 2 : une chaîne devient un faisceau « composé » de Coordination (projection par plateau, signal de
  pré-alerte, robot, Telegram). **Attend la fusion de la PR de l'étape 1.**

**P2**
- n° 81 – Chaînes, étape 3 : calque « Risques à venir » sur la carte (J0 à J+7) ; afficher l'attribution Open-Meteo
  (CC BY 4.0). Attend l'étape 1.
- n° 82 – Chaînes, étape 4 : outil de calibration (`tools/`), lancé par Stef sur le PC. Attend l'étape 1.
- n° 83 – Chaînes, étape 5 : échelle mondiale. Attend les étapes 1 et 2.
- n° 21 – Tendances régionales, une région par séance : suivante `mena`, puis sas, sea, cafr, safr, eas, eeca, cam, sam,
  nam, bal, ceu, neu, oce.
- n° 9 – Bilan des flux RSS directs, pays mal couverts.
- n° 24 – Vérifier la ligne « Indicateurs » du journal de collecte.

**P3**
- n° 84 – Chaînes, étape 6 : notation des pré-alertes. Attend l'étape 2.
- n° 12, 13, 14, 16, 17, 20, 25, 26, 27 et suivants : sources, localisation, doublons, traductions, dette technique.

## Actions en attente de Stef

- Relire et fusionner la PR « Séance autonome 2026-12-02 » (chaînes, étape 1) ; aucune manipulation nécessaire : le
  robot lira Open-Meteo à la prochaine collecte publiée. Pour couper l'étape sans fusionner autre chose :
  `"chains": {"enabled": false}` dans `config/settings.json`.
- Après publication, lire dans le journal de collecte la ligne « Chaînes de risque : … » (une fois par collecte).
- Si la note `claude/foresight_chaines.md` du projet diffère de `doc/FORESIGHT_CHAINES.md` (version courte rédigée sans
  accès au projet), recopier la note complète ou demander à Claude de la fusionner.
- Toujours en attente (suivi) : n° 70 (relancer `schema.sql` puis `coordination.sql` avant le prochain `publier.bat`),
  n° 23 (`tools/check_foresight_sources.py` sur le PC), n° 74 (historique KPI et épisodes).
