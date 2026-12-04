# Tâches des séances autonomes de Claude

Tenu à jour à chaque séance autonome (le suivi complet est le tableau « Angor – tâches en attente », onglet Inventaire).
Une séance = une branche `claude/auto-AAAAMMJJ-HHMM` et une pull request « Séance autonome … », jamais de push sur `main`.

## Fait

| Date | Suivi | Tâche | PR |
|---|---|---|---|
| 04/12/2026 | axe C | Source Océanie : avis aux voyageurs de l'Australie (Smartraveller, DFAT, CC BY), 6e gouvernement de la note pays, lecture tolérante de l'export ; tests | « Séance autonome 2026-12-04 : Smartraveller, avis aux voyageurs de l'Australie » |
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

**P1 – sources (séance du 04/12 après-midi)**, en plus des PR ouvertes (Cloudflare Radar, EASA CZIB, NGA ASAM) :
- Santé : remplacer CDC (désactivé, robots.txt) par les avis de santé aux voyageurs du Canada (travel.gc.ca, Licence du
  gouvernement ouvert) : flux ou JSON non trouvé le 04/12 (`data.international.gc.ca` ne contient que les avis de
  sécurité) ; PAHO toujours sans flux ; Africa CDC : rapports hebdomadaires repris par ReliefWeb (API à appname).
- ReliefWeb sans appname : flux RSS par recherche (page « help ») ; adresse exacte de `disasters/rss.xml` non vérifiée
  depuis le cloud : à essayer sur le PC (`python -c "import requests;print(requests.get('https://reliefweb.int/disasters/rss.xml').text[:500])"`).
- Océanie : SPC/PPHSN (alertes santé du Pacifique), Fiji Meteorological Service (CAP ?), GeoNet (Nouvelle-Zélande, API
  publique séismes et volcans).
- Compteur des sources ajoutées par les séances autonomes, par région : Océanie/avis officiels : **+1, Smartraveller
  (04/12)** ; Monde/maritime : +1 NGA ASAM (PR ouverte) ; Monde/internet : +1 Cloudflare Radar (PR ouverte) ;
  Monde/aviation : +1 EASA CZIB (PR ouverte).

**P3**
- n° 84 – Chaînes, étape 6 : notation des pré-alertes. Attend la fusion de l'étape 2.
- n° 12, 13, 14, 16, 17, 20, 25, 26, 27 et suivants : sources, localisation, doublons, traductions, dette technique.

## Actions en attente de Stef

- PR « Séance autonome 2026-12-04 : Smartraveller » : après fusion, `python collecte.py --only au_advisories` sur le PC,
  puis « État des sources » (attendu : ≈ 175 pays) ; ajouter le crédit dans `config/legal.json` (texte exact dans la PR).

- Fusionner d'abord la PR n° 6 (correctif urgent), puis relire et fusionner la PR « chaînes de risque, étape 2 » (aucune
  modification de base de données) ; après `publier.bat`, back-office → Faisceaux → « Charger les faisceaux types » pour
  ajouter les 6 faisceaux composés à l'organisation pilote, puis regarder l'onglet Anticipation.
- Après publication, lire dans le journal de collecte la ligne « Chaînes de risque : … » (une fois par collecte).
- Si la note `claude/foresight_chaines.md` du projet diffère de `doc/FORESIGHT_CHAINES.md` (version courte rédigée sans
  accès au projet), recopier la note complète ou demander à Claude de la fusionner.
- Toujours en attente (suivi) : n° 70 (relancer `schema.sql` puis `coordination.sql` avant le prochain `publier.bat`),
  n° 23 (`tools/check_foresight_sources.py` sur le PC), n° 74 (historique KPI et épisodes).
