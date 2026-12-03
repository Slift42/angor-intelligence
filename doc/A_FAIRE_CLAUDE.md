# Tâches des séances autonomes de Claude

Tenu à jour à chaque séance autonome (le suivi complet est le tableau « Angor – tâches en attente », onglet Inventaire).
Une séance = une branche `claude/auto-AAAAMMJJ-HHMM` et une pull request « Séance autonome … », jamais de push sur `main`.

## Fait

| Date | Suivi | Tâche | PR |
|---|---|---|---|
| 02/12/2026 | n° 79 | Chaînes de risque, étape 1 : format, moteur `docs/foresight-chains.js`, 6 chaînes France, `veille/chains.py` (Open-Meteo, 300 points), tests | n° 1 (fusionnée) |
| 02/12/2026 | n° 81 | Chaînes de risque, étape 3 : page « Risques à venir » (séance interactive) | n° 3 (fusionnée) |
| 02/12/2026 | n° 80 | Chaînes de risque, étape 2 : faisceaux « composés » dans Coordination (onglet Anticipation, robot, Telegram, pourquoi critère par critère, un seul signal par scénario) | « Séance autonome 2026-12-02 : chaînes de risque, étape 2 » |
| 03/12/2026 | axe A/C | Source mondiale Cloudflare Radar (coupures d'internet et cause) ; recoupement IODA ↔ Cloudflare ↔ presse (15 langues) ; signal politique sans les pannes électriques ou météo | « Séance autonome 2026-12-03 : Cloudflare Radar et recoupement des coupures d'internet » |

## Restant, par priorité

**P2**
- n° 82 – Chaînes, étape 4 : outil de calibration ONISR en PR n° 5 (séance interactive) ; ensuite proposer les nouvelles
  hausses d'après le rapport, puis CatNat (habitation) et BDIFF (feux).
- n° 83 – Chaînes, étape 5 : échelle mondiale. **Attend la fusion de la PR de l'étape 2.**
- n° 21 – Tendances régionales, une région par séance : suivante `mena`, puis sas, sea, cafr, safr, eas, eeca, cam, sam,
  nam, bal, ceu, neu, oce.
- n° 9 – Pays sans flux RSS direct : compléter `config/press_outlets.json` d’après la liste d’État des sources (après publication).

**P1 – sources (axe C, hors d'Europe d'abord)**, d'après `doc/FORESIGHT_APPRENTISSAGE.md` :
- Santé : Africa CDC (bulletin hebdomadaire, PDF : chercher un flux), PAHO « alertes épidémiologiques » (page sans flux
  RSS trouvé le 03/12 : vérifier un flux Drupal `/rss` avant toute lecture de page), ProMED (abonnement payant depuis
  2023 : exclu sauf licence).
- Maritime : UKMTO (« Recent Incidents » : page HTML avec carte, ni RSS ni API trouvés le 03/12, conditions
  d'utilisation non publiées → demander l'accord ou passer par le JMIC), MDAT-GoG, ReCAAP, IMB.
- Aviation : EASA CZIB, NOTAM FAA (clé gratuite).
- Prix alimentaires et carburant : FAO FPMA, WFP VAM ; migrations : UNHCR, OIM DTM.
- Chaîne « infrastructures » (panne électrique, câble) : les fiches Cloudflare Radar portent la cause ; reste à écrire
  la chaîne et son bloc `verification`.

**P3**
- n° 84 – Chaînes, étape 6 : notation des pré-alertes. Attend la fusion de l'étape 2.
- n° 12, 13, 14, 16, 17, 20, 25, 26, 27 et suivants : sources, localisation, doublons, traductions, dette technique.

## Actions en attente de Stef

- **Cloudflare Radar** (PR du 03/12) : créer le jeton gratuit (compte Cloudflare → https://dash.cloudflare.com/profile/api-tokens
  → Create Token → Create Custom Token → permission Account · Radar · Read), l'ajouter dans `.env` et dans les secrets
  GitHub (`CLOUDFLARE_API_TOKEN`), recopier la ligne `CLOUDFLARE_API_TOKEN` de `tools/github-actions-collecte.yml`
  dans `.github/workflows/collecte.yml`, ajouter le crédit dans `config/legal.json` (entrée dans la PR).

- Fusionner d'abord la PR n° 6 (correctif urgent), puis relire et fusionner la PR « chaînes de risque, étape 2 » (aucune
  modification de base de données) ; après `publier.bat`, back-office → Faisceaux → « Charger les faisceaux types » pour
  ajouter les 6 faisceaux composés à l'organisation pilote, puis regarder l'onglet Anticipation.
- Après publication, lire dans le journal de collecte la ligne « Chaînes de risque : … » (une fois par collecte).
- Si la note `claude/foresight_chaines.md` du projet diffère de `doc/FORESIGHT_CHAINES.md` (version courte rédigée sans
  accès au projet), recopier la note complète ou demander à Claude de la fusionner.
- Toujours en attente (suivi) : n° 70 (relancer `schema.sql` puis `coordination.sql` avant le prochain `publier.bat`),
  n° 23 (`tools/check_foresight_sources.py` sur le PC), n° 74 (historique KPI et épisodes).

## Sources ajoutées par les séances autonomes, par région

| Région | Sources | Détail |
|---|---|---|
| Monde | 1 | Cloudflare Radar (03/12/2026) |
| Afrique | 0 | |
| Amérique latine | 0 | |
| Asie | 0 | |
| Moyen-Orient | 0 | |
| Océanie | 0 | |
