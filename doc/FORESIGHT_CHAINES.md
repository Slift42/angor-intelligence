# Chaînes de risque composées (Foresight, étape 1, v0.33)

Note de conception et mode d'emploi, rédigés en séance autonome le 02/12/2026 à partir du cadrage validé par Stef
(suivi n° 79 à 84). Le cadrage complet (modèle à 5 maillons, seuils relatifs au climat local, catalogue de 16 chaînes,
données à brancher, calibration, boucle de vérification, garde-fous) est dans
[`FORESIGHT_CHAINES_CADRAGE.md`](FORESIGHT_CHAINES_CADRAGE.md).

## 1. Idée

Les faisceaux d'Angor Coordination (`docs/coordination-anticipation.js`) additionnent des **indices** déjà publiés
(vigilances, actualités, agenda). Les chaînes vont un cran plus loin et partent des **variables physiques** mesurées ou
prévues, en un lieu précis, pour tout type de crise :

```
variables mesurées ou prévues (rafales, pluie, température, visibilité…, vigilances, grèves annoncées)
   └─► condition composée (ET / OU / k parmi n / séquence, au même lieu, dans la même fenêtre, durée minimale)
          └─► conséquence (dégâts aux toitures, routes glissantes, vols annulés…)
                 └─► impact métier par secteur ou plateau (délai, durée, hausse en %)
                        └─► exposition (points touchés, départements, population, seuil de points)
                               └─► cascade (autres chaînes ou effets qu'elle peut déclencher)
```

Le moteur dit **pourquoi** : pour chaque point, l'heure la plus grave et la valeur de chaque critère face à ses seuils.

## 2. Feuille de route (suivi n° 79 à 84)

| Étape | Contenu | État |
|---|---|---|
| 1 (n° 79) | Format des chaînes, moteur JS commun, 6 chaînes France, lecture Open-Meteo sur 300 points, tests | **cette version** |
| 2 (n° 80) | Une chaîne devient un faisceau « composé » de Coordination : projection par plateau, signal de pré-alerte, robot, Telegram | **fait (02/12, séance autonome)** |
| 3 (n° 81) | Page « Risques à venir » (`docs/risques.html`) : carte des points en vigilance jour par jour (J0 à J+7), fiche « pourquoi » critère par critère, filtre par secteur, impacts projetés | **fait (02/12)** |
| 4 (n° 82) | Calibration France : accidents ONISR (`tools/calibrer_onisr.py`, prêt, à lancer sur le PC), puis CatNat et BDIFF ; hausses apprises sur les KPI | **en cours** : outil ONISR livré le 02/12 |
| 5 (n° 83) | Échelle mondiale (aéroports, villes, subdivisions ; ECMWF Open Data ; seuils relatifs au climat local ; CAP, METAR/TAF, FIRMS, FAA) | à faire (étapes 1 et 2 fusionnées) |
| 6 (n° 84) | Notation automatique des pré-alertes (détection, fausses alertes, avance, score de Brier), prévisions saisonnières reliées aux Tendances | à faire (étape 2 fusionnée) |

## 3. Fichiers

| Fichier | Rôle |
|---|---|
| `config/foresight/chains/<nom>.json` | Une chaîne par fichier (format au § 4) |
| `config/foresight/chains/points_fr.json` | 300 points de veille France : 96 préfectures, 180 sous-préfectures les plus peuplées, 24 grands aéroports. Généré par `tools/build_points_fr.py` depuis GeoNames (CC BY 4.0) ; ne pas modifier à la main |
| `docs/foresight-chains.js` | Moteur (`window.AngorChains` ou `require`) : fonctions pures, sans réseau ; servira à la page (étape 3) |
| `tools/chains_eval.js` | Même moteur appelé par le robot (entrée standard → sortie standard) |
| `veille/chains.py` | Étape de la collecte : prévisions, variables qualitatives, évaluation, `data/chains.json` |
| `tests/test_chains.py` | Configuration, moteur (node), Open-Meteo simulé, vigilances, étape complète réseau coupé |

## 4. Format d'une chaîne

```json
{
  "code": "TEMPETE_HAB",                       // A-Z, 0-9, _ ; unique
  "nom": {"fr": "…", "en": "…"},
  "pays": "FR",
  "points": {"types": ["aeroport"], "deps": ["29"]},   // facultatif : points concernés (tous par défaut)
  "horizon_h": 168,                            // facultatif : de maintenant à + 7 jours par défaut
  "niveaux": {"surveiller": 0.25, "prealerte": 0.5, "alerte": 0.8},   // facultatif
  "condition": { … arbre ci-dessous … },
  "consequence": {"fr": "…", "en": "…"},
  "impacts": [{"secteur": "habitation", "plateau": "HAB", "delai_h": 2, "duree_h": 72, "hausse": 60}],
  "exposition": {"min_points": 2, "fr": "…", "en": "…"},
  "cascade": [{"code": "CRUE_HAB", "fr": "…", "en": "…"}, {"fr": "effet sans chaîne", "en": "…"}]
}
```

**Critère** : `{"var", "de", "a", "agg", "sur_h", "duree_h", "label": {fr, en}}`.
- `agg` (`max`, `min`, `somme`, `moyenne`) sur les `sur_h` dernières heures (fenêtre glissante, heure courante comprise) ;
- rampe : degré 0 jusqu'à `de`, 1 à partir de `a`, linéaire entre les deux ; si `de` > `a`, plus la valeur est basse,
  plus c'est grave (visibilité, humidité, pluie absente) ; si `de` = `a`, simple seuil ;
- `duree_h` : le degré retenu est le plus faible des `duree_h` dernières heures (la condition doit tenir).

**Nœuds** : `{"op": "ET" | "OU" | "K" | "SEQ", "items": [...], "k", "ecart_h", "duree_h", "label"}`.
- `ET` = minimum des degrés, `OU` = maximum, `K` = k-ième plus grand (« au moins k parmi n »), heure par heure, au même
  point. « Dans la même fenêtre » s'écrit avec l'agrégat glissant des critères (pluie cumulée sur 24 h ET rafales maximales
  sur 24 h) ;
- `SEQ` [A, B] : degré de B à l'heure t, plafonné par le meilleur degré de A dans les `ecart_h` heures précédentes
  (pluie, puis gel) ;
- `duree_h` s'applique aussi à un nœud (canicule : jours ET nuits chauds pendant 48 h).
- `plafond` (0 à 1, critère ou nœud) : degré maximal. Un indice peu fiable à lui seul (visibilité des modèles) ne dépasse
  pas la pré-alerte : `"plafond": 0.65`.

**Variables** (`veille/chains.VARIABLES`) :

| Variable | Origine | Unité |
|---|---|---|
| `rafales`, `vent` | Open-Meteo `wind_gusts_10m`, `wind_speed_10m` | km/h |
| `pluie`, `neige` | `precipitation`, `snowfall` (par heure) | mm, cm |
| `temperature`, `humidite`, `visibilite` | `temperature_2m`, `relative_humidity_2m`, `visibility` | °C, %, m |
| `pluie_verglacante` | `weather_code` 56, 57, 66, 67 | 0 / 1 |
| `vigilance_vent`, `vigilance_orages`, `vigilance_pluie_crue`, `vigilance_neige_verglas`, `vigilance_canicule`, `vigilance_feux` | vigilances Meteoalarm (département cité dans les zones) et Vigicrues (tronçon à moins de 40 km) déjà collectées | niveau 0 à 4 (3 = orange) |
| `greve_controle_aerien` | agenda Angor : grève annoncée en France dont le libellé cite le contrôle aérien (aéroports seulement) | 0 / 1 |

Une variable absente d'un point donne un degré 0, signalé `absente` dans l'explication.

## 5. Résultat

Par point : `score` (degré maximal de maintenant à l'horizon), `level` (`calme`, `surveiller`, `prealerte`, `alerte`),
`pic`, `debut` et `fin` de la pré-alerte, `jours` (maximum par jour, J0 = les 24 prochaines heures) et `explication`
(arbre des critères à l'heure du pic : valeur, seuils, degré).

Par chaîne : niveau = le plus haut atteint par au moins `exposition.min_points` points (à défaut « à surveiller » dès
qu'un point bouge) ; exposition (points évalués, à surveiller, en pré-alerte, en alerte, départements, population des
communes en pré-alerte) ; impacts projetés : `hausse_estimee` = hausse × score maximal, de la première pré-alerte + délai
à la dernière + délai + durée (rien tant que la chaîne n'est pas en pré-alerte) ; conséquence et cascade recopiées.

`data/chains.json` (mémoire du robot, non publiée) : `{generated, points, results}` ; seuls les points non calmes sont
gardés (30 au plus par chaîne). `data/chains_forecast.json` : dernière lecture Open-Meteo, réutilisée pendant
`refresh_h` heures.

## 5 bis. Page « Risques à venir » (étape 3)

`veille/chains.py` publie à chaque relecture des prévisions `docs/data/chains.js` (`window.VS_CHAINS` :
`generated`, `points`, `sectors`, `chains` = résultats du moteur, `attribution`). Le fichier n'est pas dans la liste
publique du coffre : en ligne, il est réservé aux comptes validés. `docs/risques.html` + `docs/risques.js` :
- un sélecteur de jour (J0 à J+7) dont chaque bouton porte la couleur du niveau le plus haut du jour ;
- une carte (Leaflet, fond OpenFreeMap) des points en vigilance ce jour-là, colorés par niveau ; un clic ouvre le
  « pourquoi » au pic (arbre des critères, valeur et degré) ;
- les chaînes non calmes (conséquence, exposition, impacts projetés par secteur et plateau avec leur période, cascade),
  un clic filtre la carte ; les chaînes calmes en une ligne ;
- un filtre par secteur, la lecture de la méthode et les attributions (Open-Meteo, Meteoalarm, Vigicrues, GeoNames).

Accès : Anticipation → Tendances (lien en tête), Mon compte. Crédits Open-Meteo et GeoNames ajoutés à
`config/legal.json` (page Licences).

## 5 ter. Lien avec Angor Coordination (étape 2)

Chaque chaîne devient un **faisceau « composé »** de Coordination (détail dans [`COORDINATION.md`](COORDINATION.md)) :
- l'onglet Anticipation lit `docs/data/chains.js` (comptes validés) ; le robot lit `data/chains.json`, écrit par la même
  collecte juste avant ; un résultat de plus de 12 h est ignoré ;
- pré-alerte de la chaîne → pré-alerte du faisceau ; « à surveiller » → à surveiller ; le pic attendu court du début de
  la pré-alerte à la fin des impacts de la chaîne ;
- projection par plateau : hausse apprise sur les dossiers de la même famille, sinon hausse de la chaîne × intensité
  (`hausse_estimee`), face à la référence et à la capacité du plateau, avec les leviers qui couvrent le manque ;
- le signal d'anticipation (`evidence.chain`) et le message Telegram donnent le « pourquoi » : pour les 3 points les plus
  touchés, les deux critères les plus forts au pic (« Brest (29) : Rafales maximales sur 3 h (70 → 100 km/h) = 97 (90 %) ») ;
- une tempête = un seul signal : le faisceau composé et le faisceau type de la même famille ne s'additionnent pas.

Mise en route pour une organisation : back-office → Faisceaux → « Charger les faisceaux types » (ajoute les 6 faisceaux
composés sans toucher aux autres). Le plateau SANTE de la chaîne canicule n'est projeté que si l'organisation a un plateau
de ce code.

## 5 quater. Calibration sur les accidents (étape 4, `tools/calibrer_onisr.py`)

À lancer sur le PC (le cloud n'accède pas à data.gouv.fr) : `python tools/calibrer_onisr.py` (2019 à l'année dernière ;
`--annees 2021-2024`, `--seuil 3` pour changer). L'outil télécharge les fichiers ONISR `caract-AAAA.csv` et
`lieux-AAAA.csv` dans `data/onisr/` (cache), repère les jours d'épisode par département (au moins 2 accidents sur
chaussée verglacée, par neige, vent fort, brouillard ou pluie forte) et compare leur nombre d'accidents corporels à
celui d'un jour normal du même département et du même mois. Sorties versionnables : `doc/CALIBRATION_ONISR.md` (rapport)
et `config/foresight/calibration_onisr.json` (chiffres). Ordre de grandeur seulement : accidents corporels, pas les
sinistres matériels ni les pannes ; la `hausse` d'une chaîne ne change qu'après comparaison avec les KPI des plateaux.

## 6. Les 6 chaînes France

| Code | Condition (résumé) | Impacts | Points min. |
|---|---|---|---|
| `TEMPETE_HAB` | rafales max. 3 h 70 → 100 km/h OU vigilance vent / orages orange | HAB +60 % (2 h, 72 h), AUTO +20 % | 2 |
| `VERGLAS_AUTO` | pluie verglaçante OU (pluie puis gel ≤ 12 h) OU neige 6 h 1 → 5 cm OU vigilance neige-verglas | AUTO +70 % (0 h, 24 h) | 2 |
| `FEU_HAB` | (T max. 24 h 28 → 35 °C ET humidité min. 40 → 20 % ET rafales 30 → 60 km/h ET pluie 72 h 5 → 0,5 mm) OU vigilance feux | HAB +30 % (6 h, 72 h), TRAV +10 % | 1 |
| `CRUE_HAB` | vigilance pluie-inondation / crue OU 2 parmi (pluie 24 h 40 → 80 mm, pluie 72 h 60 → 120 mm, intensité 15 → 30 mm/h) | HAB +80 % (12 h, 120 h), AUTO +20 % | 1 |
| `CANICULE_SANTE` | (T max. 24 h 31 → 35 °C ET T min. 24 h 18 → 21 °C) pendant 48 h OU vigilance canicule | SANTE +30 % (24 h, 96 h), AUTO +15 % | 3 |
| `AEROPORT_TRAV` | aux aéroports : brouillard 6 h (visibilité 400 → 100 m, seul plafonné à la pré-alerte) OU rafales 70 → 110 km/h (réglé deux fois le 02/12 sur les collectes en ligne) OU grève du contrôle aérien | TRAV +40 % (0 h, 24 h) | 1 |

Les seuils sont des valeurs de départ prudentes, à calibrer à l'étape 4. Les hausses reprennent l'ordre de grandeur des
faisceaux types de Coordination ; depuis l'étape 2, dans Coordination, les hausses apprises sur les dossiers (`ops_learned_impacts`, même famille) les remplacent.
Pour l'aéroport, la grève du contrôle aérien est une cause de plus (OU), pas une condition supplémentaire.

## 7. Robot (`veille/chains.py`)

Appelé par `collecte.py` après l'agenda, avant Coordination. Réglages (clé `chains` de `config/settings.json`, facultative ;
valeurs par défaut dans `chains.DEFAULTS`) : `enabled` (vrai), `refresh_h` (3), `max_points` (300), `batch` (100 points
par requête), `time_budget_s` (60), `past_days` (2), `forecast_days` (7), `node_timeout_s` (90).

Consommation Open-Meteo : 300 points × 8 relectures par jour = 2 400 appels comptés par jour (au plus 10 variables et
moins de 2 semaines par point : un point = un appel), pour une limite gratuite de 10 000 par jour. Trois requêtes HTTP par
relecture. Licence : données CC BY 4.0, attribution « Weather data by Open-Meteo.com » à afficher dès que les résultats
seront visibles (étape 3) ; usage non commercial validé par Stef le 02/12/2026 (à revoir avant toute vente : offre
payante d'Open-Meteo).

Journal de collecte : « Chaînes de risque : 6 chaîne(s), 1 en pré-alerte ou alerte, 2 à surveiller : TEMPETE_HAB alerte
(3 point(s), Brest, Quimper, Lorient) ». Sans réseau, sans node ou avec une configuration fautive (chaîne écartée), l'étape
écrit une ligne et la collecte continue.

## 8. Ajouter une chaîne

1. Copier une chaîne proche dans `config/foresight/chains/` et changer `code`, textes, condition, impacts.
2. Variables : celles du § 4 ; une nouvelle variable Open-Meteo s'ajoute dans `OPEN_METEO` (`veille/chains.py`).
3. `python -m pytest tests/test_chains.py` : la configuration est contrôlée côté Python et côté JS.

## 9. Limites connues (étape 1)

- Seuils nationaux uniques, alors que Météo-France fixe des seuils de canicule par département et que la sensibilité au
  vent ou au verglas dépend du relief : calibration à l'étape 4.
- Vigilances Meteoalarm : depuis la relecture du 02/12, l'événement garde la liste complète des zones (`areas`) et sa
  fin de validité (`end`) ; le point est touché si son département figure **exactement** parmi les zones (« Haute-Loire »
  ne touche pas la Loire). Une fiche plus ancienne, sans ces champs, retombe sur la liste du résumé (12 zones au plus)
  et sur une validité supposée de 36 h.
- Pas d'indice forêt-météo (IFM) pour le feu, ni de débit des cours d'eau pour la crue (Vigicrues par tronçon seulement).
- Outre-mer non couvert (points de métropole uniquement) ; les vigilances outre-mer ne passent pas par Meteoalarm.
- Population exposée = population de la commune du point (GeoNames), pas celle de la zone touchée.
