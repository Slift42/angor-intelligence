# Foresight étendu : chaînes de risque composées, à l'échelle mondiale (cadrage)

*Copie dans le dépôt du document de projet `claude/foresight_chaines.md`. Le mode d'emploi technique de ce qui est livré est dans `doc/FORESIGHT_CHAINES.md`. Décision du 02/12 : aucune vente prévue, Open-Meteo gratuit (usage non commercial) validé par Stef pour les étapes 1 à 4.*

*Note de conception, 2 décembre 2026, 1 h. Demande de Stef : dupliquer l'esprit du Foresight de Crisis Group et l'étendre à tout type de crise. Le principe est qu'une combinaison de signaux annonce une conséquence, qui elle-même annonce un pic d'activité pour un métier.*

> Exemples de Stef :
> - vent chaud + canicule → risque d'incendie → pic d'appels en assurance habitation ;
> - vent violent + verglas → accidents → pic d'appels en assurance automobile ;
> - vent violent + brouillard + grève des contrôleurs aériens → annulations de vols depuis l'aéroport X.

---

## 1. Où on en est, et ce qui manque

Angor dispose aujourd'hui de trois briques. Elles ne travaillent pas à la même échelle de temps, et aucune ne fait encore le lien entre elles.

| Brique | Horizon | Logique | Limite pour l'objectif |
|---|---|---|---|
| **Tendances · alerte précoce** (Foresight, v0.26-0.27) | 3 à 36 mois | Tendances rédigées et sourcées. Indice par subdivision (NASA POWER, sécurité, société…) | Lent et géopolitique, sans projection en jours |
| **Veille** (carte, collecte toutes les 30 min) | Passé et présent | Événements constatés | Constate, n'anticipe pas |
| **Faisceaux de Coordination** (v0.33) | Heures à jours | Somme pondérée d'indices (vigilances, grèves, presse) | Additif : ne sait pas dire « A **et** B **au même endroit en même temps** ». S'appuie sur des alertes déjà émises par d'autres, sans lire les données météo brutes |

**Le chaînon manquant, c'est une « météo d'impact » à 0-10 jours.** Elle doit lire des **variables mesurables** (prévisions, mesures, calendriers), repérer les **coïncidences** qui créent un aléa composé, puis traduire cet aléa en **conséquences**, et les conséquences en **impacts métier**. Le tout doit tourner partout dans le monde, et chaque résultat doit être vérifié a posteriori.

---

## 2. Le modèle : une chaîne en 5 maillons

```
VARIABLES ──► CONDITION ──► CONSÉQUENCE ──► IMPACT MÉTIER ──► EXPOSITION
(mesurées /   (aléa composé  (ce qui risque   (quel plateau,     (où sont les
 prévues)      ET / OU)       d'arriver)       quand, combien)    clients, sites)
```

1. **Variables**, par lieu et par heure :
   - quantitatives : rafale, température, humidité, pluie, pluie verglaçante, neige, visibilité, indice feu (FWI), débit des rivières… ;
   - qualitatives : vigilances, grèves annoncées, manifestations, grands événements, vacances, tension électrique.
2. **Condition** (l'aléa composé) : une règle lisible combinant plusieurs variables, avec un seuil, une fenêtre de temps et une coïncidence dans l'espace.
3. **Conséquence** : départs de feu, accidents de la route, annulations de vols, coupures d'électricité, saturation des urgences… Une conséquence peut **en déclencher une autre** (cascade).
4. **Impact métier** : hausse attendue de la demande (ou baisse de capacité) pour un secteur ou un plateau. Il est défini par un **délai** (dans combien de temps) et une **durée** (combien de temps ça dure), avec une ampleur **apprise sur l'historique**.
5. **Exposition** : est-ce que ça tombe là où sont les clients, les sites, les assurés, les voyageurs ? Sans exposition, pas d'alerte.

### Les trois choix qui rendent ça mondial

**a) Des seuils relatifs au climat local, pas absolus.** 35 °C à Séville n'a pas le même sens qu'à Lille, et 5 cm de neige non plus à Oslo et à Marseille. Chaque variable est donc exprimée **par rapport à la climatologie du lieu** : percentile 95 de la période 1991-2020, issu des réanalyses ERA5. Les seuils absolus restent utilisés quand la physique l'impose (pluie verglaçante, visibilité sous 550 m pour un aéroport).

**b) Une logique « floue », simple et explicable.** Chaque critère reçoit un score de 0 à 1 sur une rampe (exemple : 0 à 28 °C, 1 à 35 °C), au lieu d'un oui/non qui crée des effets de seuil.
- **ET** = le plus petit des scores ;
- **OU** = le plus grand ;
- **k parmi n** = le k-ième meilleur ;
- **séquence** = A puis B dans les 48 h.

Le client voit **pourquoi** l'alerte sort, critère par critère. C'est indispensable pour un public sûreté qui doit justifier ses décisions.

**c) Des « points de veille » plutôt qu'une grille du globe entier.** Calculer partout coûterait trop cher. On calcule là où ça compte, soit environ 5 000 à 8 000 points :
- les sites des clients ;
- environ 1 000 aéroports avec vols commerciaux (OurAirports, domaine public) ;
- les villes de plus de 300 000 habitants ;
- les quelque 3 500 subdivisions de l'alerte précoce, qui existent déjà.

On pourra passer plus tard à une grille hexagonale (H3) sur les zones à forte exposition.

### Le score d'une chaîne

`score = vraisemblance de la condition × gravité de la conséquence × exposition × confiance des sources`

Il se décline en trois niveaux, alignés sur les faisceaux actuels : **à surveiller**, **pré-alerte**, **alerte**. La vraisemblance est formulée avec le vocabulaire probabiliste déjà utilisé dans la méthode (ICD 203 : « probable », « très probable »…). Quand les prévisions d'ensemble sont disponibles, c'est une **vraie probabilité**, par exemple « 70 % des 51 scénarios ECMWF donnent des rafales ≥ 80 km/h ».

### Quatre horizons, un seul moteur

| Horizon | Données | Usage |
|---|---|---|
| **Maintenant à 6 h** | Mesures (METAR), vigilances, état du trafic aérien et routier, presse | Confirmer, déclencher |
| **J+1 à J+3** | Prévisions déterministes (IFS / AROME) | Pré-alerte des plateaux : renforts, rappels |
| **J+4 à J+10** | Prévisions d'ensemble (probabilités) | Planification des équipes |
| **Saison** (1 à 6 mois) | Prévisions saisonnières Copernicus C3S, sécheresse | Lien avec les **Tendances** Foresight (« été extrême probable ») |

---

## 3. Format d'une chaîne (proposition)

Une chaîne est un fichier JSON lisible, comme les tendances Foresight (`config/foresight/chains/*.json`). Les organisations peuvent les reprendre et les ajuster dans le back-office Coordination.

```json
{
  "code": "FEU_HAB",
  "nom": "Feux de végétation → sinistres habitation",
  "condition": {
    "et": [
      {"var": "t2m_max",   "rampe": ["p90", "p99"]},
      {"var": "hr_min",    "rampe": [35, 20]},
      {"var": "rafale",    "rampe": [30, 60]},
      {"var": "fwi",       "rampe": [30, 50]}
    ],
    "duree_min_h": 6
  },
  "consequence": {"type": "feu_vegetation", "gravite": 3,
                  "confirmation": {"categorie": "wildfire", "rayon_km": 30, "sources": ["FIRMS", "presse"]}},
  "impacts": [
    {"secteur": "habitation", "delai_h": [0, 72], "hausse": 0.30, "apprise": true},
    {"secteur": "sante",      "delai_h": [0, 48], "hausse": 0.10}
  ],
  "exposition": "interface_habitat_foret",
  "cascade": ["COUPURE_ELEC"]
}
```

Ce que ça apporte par rapport aux faisceaux actuels :
- la **conjonction** (ET) dans le même lieu et la même fenêtre ;
- les **données brutes** (et plus seulement les alertes émises par d'autres) ;
- les **cascades** ;
- la **confirmation automatique**, qui sert à mesurer la fiabilité.

Une chaîne active devient un **faisceau de type « composé »** dans Coordination. La projection par plateau, le signal de pré-alerte, le robot et Telegram continuent de fonctionner sans changement.

---

## 4. Catalogue de départ (16 chaînes)

| Chaîne | Condition (résumé) | Conséquence | Impact métier |
|---|---|---|---|
| **Feu → habitation** | chaleur ≥ p95 + humidité < 25 % + vent ≥ 40 km/h + sécheresse | Feux de végétation | Habitation, santé (fumées) |
| **Verglas → auto** | T° au sol −3 à +1 °C + pluie/bruine ou neige fondue, heures de pointe | Accidents, routes bloquées | Assistance auto, dépannage |
| **Tempête → habitation** | rafales ≥ p99 local ou ≥ 100 km/h | Toitures, chutes d'arbres, coupures | Habitation, assistance, électricité |
| **Aéroport dégradé** | brouillard (visibilité < 550 m) ou vent traversier fort ou neige, **+** grève du contrôle aérien ou régulation ATFM | Retards, annulations | Assistance voyage, travel management |
| **Orages convectifs** | énergie convective élevée + grêle prévue | Grêle, inondations soudaines | Auto (grêle), habitation |
| **Crue lente** | cumul 72 h ≥ p99 + sols saturés + débit prévu (GloFAS) | Inondations | Habitation, relogement |
| **Canicule → santé** | 3 nuits ≥ p95 + jours ≥ p95 | Malaises, surmortalité | Santé, téléassistance |
| **Grand froid + tension électrique** | froid ≥ p5 + signal Ecowatt orange/rouge | Délestages | Habitation (chauffage), dépannage |
| **Sécheresse → fissures** (cascade lente) | déficit de pluie sur 6 mois + sols argileux | Retrait-gonflement des argiles | Habitation, **3 à 18 mois plus tard** (arrêtés CatNat) |
| **Grève transports + départs en vacances** | grève SNCF/aérien annoncée + vacances scolaires ou week-end chargé | Voyageurs bloqués | Assistance voyage |
| **Grand événement + chaleur** | événement de masse (stade, festival) + chaleur ≥ p95 | Urgences | Santé, sûreté sur site |
| **Cyclone** | trajectoire NHC/JTWC/GDACS à moins de 300 km + J−3 | Dégâts majeurs | Rapatriements, habitation outre-mer |
| **Épidémie saisonnière** | grippe/bronchiolite en phase épidémique | Absentéisme | **Capacité** des plateaux en baisse |
| **Panne d'opérateur / cyber** | incident opérateur ou cyberattaque majeure | Lignes saturées | **Capacité** téléphonique en baisse |
| **Escalade géopolitique** | tendance Foresight en hausse + fermeture d'espace aérien | Vols annulés, rapatriements | Assistance voyage, sûreté des voyageurs |
| **Émeutes / manifestations** | appel national + tension (GDELT, presse) | Dégradations, routes coupées | Habitation, auto, voyageurs |

Les familles de Crisis Group (conflits, politique) restent dans les **Tendances**. Les chaînes ajoutent les **aléas rapides** et les relient aux métiers.

---

## 5. Les données à aller chercher

Légende : ✅ déjà intégré · 🆕 à intégrer · licence entre parenthèses.

### 5.1 Prévisions météo (le cœur)

| Source | Ce qu'elle donne | Accès et licence | Remarque |
|---|---|---|---|
| 🆕 **ECMWF Open Data** (IFS, AIFS, ensemble) | Monde entier, 0,25° (0,1° pour l'IFS depuis le 20/10/2026), 10-15 jours, **ensemble à 51 membres** | Gratuit, **CC BY 4.0, usage commercial autorisé** avec attribution | **Recommandé**. Fichiers GRIB volumineux : il faut un traitement dédié 2×/jour |
| 🆕 **Open-Meteo** | La même chose, en API JSON très simple, par point | Gratuit **seulement en usage non commercial** (10 000 appels/jour) ; offres payantes pour un usage commercial | Idéal pour le **prototype**. À remplacer (ECMWF) ou à payer dès qu'il y a des clients payants |
| 🆕 Météo-France (AROME, API portail) | France, 1,3 km, 48 h, très précis | Gratuit avec clé | Pour la France |
| 🆕 NOAA GFS / NWS | Monde et États-Unis | Domaine public | Second avis |
| ✅ NASA POWER | Climat passé par subdivision | Libre | Déjà dans l'alerte précoce |

### 5.2 Vigilances et aléas spécialisés

| Source | Usage | Licence |
|---|---|---|
| ✅ Meteoalarm, NWS, Vigicrues, GDACS, USGS, EMSC, EONET | Vigilances et aléas en cours | Libre |
| 🆕 **OMM – SWIC 3.0 / flux CAP** | Vigilances officielles de **tous les services météo nationaux** au format CAP. C'est la clé de l'échelle mondiale | Libre, à vérifier par pays |
| 🆕 **EFFIS / GWIS** (Copernicus) | Indice de danger d'incendie (FWI) prévu sur 10 jours, Europe et monde | Copernicus, conditions à vérifier |
| 🆕 **NASA FIRMS** | Feux actifs vus par satellite, sous 3 h | Libre (clé gratuite) |
| 🆕 **GloFAS / EFAS** (Copernicus) | Prévisions de crues mondiales | Copernicus, à vérifier |
| 🆕 NHC / JTWC | Trajectoires de cyclones | Domaine public |
| 🆕 Copernicus C3S | Prévisions saisonnières | Libre (Copernicus) |

### 5.3 Transports

| Source | Usage | Licence |
|---|---|---|
| 🆕 **METAR / TAF** (aviationweather.gov) | Météo **observée et prévue sur chaque aéroport** (visibilité, vent, brouillard) | Domaine public |
| 🆕 **FAA NAS Status / ASWS** | Retards, ground stops et programmes de régulation aux États-Unis | Domaine public |
| 🆕 EUROCONTROL (portail public NOP) | Régulations ATFM en Europe | Consultable ; l'accès machine (B2B) est réservé aux acteurs opérationnels, **à vérifier** |
| 🆕 OurAirports | Référentiel des aéroports | Domaine public |
| ✅ Bison Futé · 🆕 DATEX II (points d'accès nationaux européens) | État des routes | Libre |
| ⏳ SNCF (#75) · 🆕 GTFS-RT | Perturbations ferroviaires | Clé gratuite |
| ✅ Agenda des grèves (v0.33) | Grèves annoncées | — |

### 5.4 Société, énergie, santé, calendrier

| Source | Usage | Licence |
|---|---|---|
| 🆕 **RTE Ecowatt** (data.rte-france.com) | Tension sur le réseau électrique à J+3 | Gratuit avec clé |
| 🆕 ENTSO-E Transparency | Même chose à l'échelle européenne | Gratuit avec clé |
| 🆕 Nager.Date + calendrier scolaire (data.gouv) | Jours fériés dans le monde, vacances scolaires FR | Libre |
| 🆕 Santé publique France, ECDC, OMS | Phases épidémiques | Libre |
| ✅ GDELT, presse, agenda | Mobilisations, tensions | — |

### 5.5 Exposition (où sont les enjeux)

| Source | Usage | Licence |
|---|---|---|
| 🆕 **GHSL / WorldPop** | Population au km² dans le monde | Libre |
| 🆕 OpenStreetMap | Routes, bâti, interface habitat-forêt | ODbL |
| 🆕 BD Forêt / Corine Land Cover | Zones boisées (exposition au feu) | Libre |
| 🆕 Carte des argiles (Géorisques) | Exposition au retrait-gonflement | Libre |
| **Clients** | Sites, portefeuilles par département, plateaux | Données client (jamais publiées) |

### 5.6 Calibration : apprendre, au lieu de supposer

C'est ce qui fera la différence avec un simple tableau de règles.

| Source | Ce qu'on apprend |
|---|---|
| 🆕 **ONISR, base des accidents corporels 2005-2024** (data.gouv) | Chaque accident avec date, heure, commune, **conditions météo et état de la chaussée (verglas)**. Croisée avec la météo passée, elle **mesure** la hausse réelle d'accidents par département sous verglas plus vent |
| 🆕 **ERA5 / historique Open-Meteo** | Météo passée heure par heure, partout depuis 1940 : on « rejoue » chaque chaîne sur 10 ans |
| 🆕 **Arrêtés CatNat** (Géorisques, base GASPAR) | Événements qui ont coûté cher en habitation, par commune |
| 🆕 BDIFF (incendies de forêt en France) + surfaces brûlées EFFIS | Fréquence réelle des feux selon les conditions |
| 🆕 BTS On-Time (États-Unis), statistiques EUROCONTROL | Lien entre météo et annulations de vols |
| **Historique KPI des plateaux clients (#74)** | **La donnée la plus précieuse** : la vraie hausse d'appels, par plateau, pour chaque épisode |

---

## 6. La boucle de vérification (indispensable)

Chaque pré-alerte émise est **notée automatiquement** une fois son horizon passé : la conséquence a-t-elle été observée dans le rayon prévu ? Le constat s'appuie sur les feux FIRMS, la presse classée par l'IA, les statuts aéroport et les KPI des plateaux.

On publie ensuite, par chaîne et par région :
- le **taux de détection** (pics anticipés / pics réels) ;
- le **taux de fausses alertes** ;
- le **délai d'anticipation** moyen ;
- un **score de Brier** pour les probabilités.

C'est le prolongement de l'onglet « Qualité du tri ». C'est aussi l'argument commercial le plus fort : *« nos pré-alertes tempête en Nouvelle-Aquitaine ont anticipé 8 pics sur 9, avec 30 h d'avance en moyenne »*.

---

## 7. Feuille de route proposée

| Étape | Contenu | Qui | Charge |
|---|---|---|---|
| **1. Moteur** | Format de chaîne + moteur flou (JS partagé page/robot, comme le moteur d'anticipation) + 6 chaînes FR (tempête, verglas, feu, crue, canicule, aéroport). Variables issues d'**Open-Meteo** sur environ 300 points FR (prototype non commercial) + vigilances et agenda existants. Tests | Claude (séances autonomes possibles) | 2-3 séances |
| **2. Lien avec Coordination** | Faisceau « composé » ; projection par plateau ; explication critère par critère dans le signal | Claude | 1 séance |
| **3. Carte « Risques à venir »** | Calque mondial J0 à J+7 avec curseur de temps ; fiche « pourquoi » ; filtre par secteur | Claude | 2 séances |
| **4. Calibration FR** | ONISR × ERA5 (verglas, pluie), CatNat × météo (tempête, grêle), BDIFF × FWI ; hausses apprises ; KPI clients (#74) | Claude + Stef (KPI) | 2-3 séances |
| **5. Échelle mondiale** | Points de veille mondiaux (aéroports, villes, subdivisions) ; **ECMWF Open Data** (traitement 2×/jour) ; seuils relatifs au climat local ; CAP/SWIC ; METAR/TAF ; FIRMS ; FAA | Claude + Stef (workflow GitHub) | 3-4 séances |
| **6. Vérification et saisonnier** | Notation automatique des pré-alertes, tableau de fiabilité ; prévisions saisonnières C3S reliées aux Tendances | Claude | 2 séances |

---

## 8. Ce dont j'ai besoin de toi (décisions)

1. **Les secteurs prioritaires** : habitation, auto, assistance voyage, santé ? L'ordre décide des 6 premières chaînes.
2. **L'historique des plateaux (#74)**, même partiel : exports KPI et dates d'épisodes marquants. Sans lui, les hausses restent des hypothèses d'expert.
3. **Le cadre de licence météo** : Open-Meteo gratuit convient tant qu'Angor n'est pas vendu. Dès le premier client payant, il faut soit l'offre commerciale Open-Meteo (prix à vérifier sur leur site), soit passer à ECMWF Open Data (gratuit, commercial autorisé, mais plus lourd à traiter).
4. **Un workflow GitHub dédié** au traitement ECMWF (étape 5). Je ne peux pas écrire dans `.github/` : je te préparerai le fichier à copier.
5. **Une relecture métier des seuils** par quelqu'un de ton réseau (un assureur, un météorologue), avant de vendre quoi que ce soit.

## 9. Garde-fous

- **Corrélation ≠ causalité** : chaque chaîne cite sa justification (étude, retour d'expérience, calibration) et affiche sa fiabilité mesurée.
- **Fausses alertes** : une pré-alerte coûte des renforts. Les niveaux et les seuils se règlent par organisation, et l'historique de fiabilité est visible.
- **Événements, jamais personnes** : aucune donnée nominative. L'exposition est agrégée (population, sites, portefeuilles par zone).
- **Licences** : vérifier chaque source avant la commercialisation (EFFIS, GloFAS, EUROCONTROL notamment). L'attribution ECMWF et Copernicus est affichée sur la carte et dans la page méthode.
- **Aide à la décision** : les CGU le disent déjà ; la page méthode expliquera la logique des chaînes.
