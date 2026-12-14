# Foresight tous risques, mondial et auto-apprenant : plan d'action (v0.35, 2 décembre 2026)

*Demande de Stef (02/12, 20 h 20) : le foresight doit couvrir tous les risques (politiques, sécuritaires, terrorisme,
criminalité…), dans le monde entier (la France est un pilote, pas la finalité), et apprendre de lui-même en confrontant
ses prévisions aux incidents qui se matérialisent, comme l'outil d'anticipation de l'International Crisis Group. En
attendant des analystes, c'est Claude qui tient ce rôle. Copie dans le projet : `claude/foresight_apprentissage.md`.*

## 1. Principe

Une prévision n'a de valeur que si elle se vérifie. Chaque chaîne de risque dit trois choses vérifiables : **où**
(un point de veille), **quand** (une fenêtre de temps), **quoi** (une famille d'incidents). Après coup, on regarde si un
incident de cette famille a été constaté à cet endroit, à ce moment. Les chaînes qui se trompent souvent sont rendues
plus exigeantes ; celles qui ratent des incidents, plus sensibles. Le tout est borné, daté, motivé et visible.

```
prévision (chaîne × point × fenêtre)  →  fenêtre close  →  incident constaté ?  →  fiabilité  →  seuils ajustés
        ↑                                                      │ non anticipé ?                       │
        └──────────────────────────────────────────────────────┴──────── registre ────────────────────┘
```

## 2. Ce qui est livré (v0.35)

| Brique | Fichier | Contenu |
|---|---|---|
| Chaînes sécurité et politiques | `veille/chains_securite.py`, `config/foresight/chains/securite/` | 6 chaînes sur 807 villes du monde (capitales, villes d'un million d'habitants, préfectures françaises) : élection sous tension, grève et mobilisation, rassemblement sous menace terroriste, escalade de violence, flambée de criminalité, instabilité politique |
| Variables | idem | incidents des 30 derniers jours autour de chaque ville (nombres sur 7 jours et **anomalies** : 7 jours contre le rythme des 23 précédents) par famille ; agenda (élections J-3 à J+3, grèves, fêtes religieuses, jours fériés) ; niveau Angor du pays ; Pulse et sa baisse sur 7 jours |
| Registre des prévisions | `veille/foresight_verif.py` → `data/foresight_ledger.json` | chaque point au moins « à surveiller » de chaque chaîne (France, monde, sécurité), prolongé d'une collecte à l'autre sans doublon |
| Vérification | idem | bloc `verification` de chaque chaîne : catégories Angor, mots du titre, rayon, marge ; seuls les incidents **constatés** comptent (vigilances et prévisions exclues, sources circulaires exclues) |
| Incidents manqués | idem | incident de la famille près d'un point, que la chaîne n'avait pas vu venir |
| Fiabilité (60 jours) | idem | précision, détection, score de Brier ; « validée par les faits » à partir de 8 pré-alertes et 60 % de précision |
| Ajustement | `data/foresight_learning.json` | une fois par semaine au plus et par chaîne, à partir de 8 pré-alertes vérifiées : précision < 30 % → seuils + 0,05 ; précision > 70 % mais détection < 50 % (au moins 3 manqués) → seuils − 0,05 ; pré-alerte bornée entre 0,35 et 0,75 |
| Affichage | `docs/risques.js` | filtre « Famille » (météo et climat / sécurité et politique), ligne « Fiabilité sur 60 jours : 8/11 pré-alertes confirmées… », seuils ajustés et leur raison |
| Journal | collecte | `Apprentissage : n prévision(s) nouvelle(s), n vérifiée(s), n incident(s) manqué(s) ; sur 60 jours x/y pré-alertes confirmées par les faits ; ajustements : …` |

Exemple voulu par Stef : « pluie + froid + vent → verglas → pic d'appels ». La chaîne prévoit (point, fenêtre) ; si, dans
la fenêtre, la veille capte « carambolage sur l'A7 », « routes verglacées » près du point, la prévision est
**confirmée** ; sinon **non confirmée**. Après 8 pré-alertes, la chaîne s'ajuste seule.

## 3. Feuille de route

### Axe A – Couvrir toutes les familles de risque (le moteur est le même pour toutes)

| Priorité | Famille | Chaîne visée | Données (gratuites d'abord) |
|---|---|---|---|
| 1 | Santé | Épidémie + rassemblement (pèlerinage, fête) ou saison des pluies → santé, voyage | OMS DON, ECDC, CDC (déjà) ; ProMED, HealthMap, Africa CDC, PAHO |
| 1 | Transport aérien | Espace aérien de conflit, fermetures | EASA CZIB, FAA NOTAM/KICZ, Safe Airspace ; NOTAM (API FAA, clé gratuite) |
| 1 | Maritime | Piraterie, détournements (**chaîne `MENACE_MARITIME` faite le 14/12/2026**, 29 ports et détroits, vérification en 20 langues) | NGA ASAM (déjà), MARAD MSCI et ReCAAP (déjà, avis) ; IMB PRC, MDAT-GoG, UKMTO (à trouver) |
| 2 | Économie → troubles | Hausse brutale des prix (carburant, pain) + troubles récents → émeutes (**chaîne `VIE_CHERE_TROUBLES` faite le 14/12/2026**) | FAO FPMA / WFP VAM (prix alimentaires ; WFP VAM intégré le 11/12 via HDX HAPI, céréales et carburants, signaux `food_prices` et `fuel_prices`), Banque mondiale, FMI (déjà) |
| 2 | Infrastructures | Pannes électriques, internet coupé (**chaîne `PANNE_ELECTRIQUE` faite le 08/12/2026**) | Cloudflare Radar, IODA (Georgia Tech), NetBlocks (presse), ENTSO-E |
| 2 | Cyber | Campagne active + secteur exposé | CISA KEV (déjà), CERT nationaux (flux RSS), abuse.ch |
| 3 | Criminalité | Enlèvements, vols violents par ville | presse locale (25 pays déjà), InSight Crime, ACLED si licence |
| 3 | Migrations, frontières | Fermetures, afflux | UNHCR (intégré le 11/12 via HDX HAPI : réfugiés et demandeurs d'asile par pays d'accueil et d'origine, signaux `refugee_influx` et `refugee_outflow`, annuel), OIM DTM (déplacés internes, déjà dans l'alerte précoce), Frontex |

### Axe B – Apprendre mieux

Fait en v0.36 : points 2 (compétence face à la prévision naïve), 3 (pays peu couverts : « non vérifiable »),
4 (verdicts de l'analyste, `risques.html?analyste=1` → `config/foresight/verdicts.json`) et 5 (bilan sur la page et
synthèse hebdomadaire le lundi), et 6 sous forme de « pistes d'amélioration » (une chaîne qui manque au moins
3 incidents dans le même pays en 30 jours ; la correction passe toujours par une PR). Axe A : chaîne santé `EPIDEMIE_DEPLACEMENTS` (échelle du pays) ; sources IODA et Cloudflare Radar (coupures d'internet, recoupées entre elles ; cause connue → signal politique ou non) ; source NGA ASAM (incidents maritimes, preuves pour les chaînes criminalité, violence et transport, 4 décembre). Chaîne cyber `CYBER_CAMPAGNE` (7 décembre, famille « cyber », échelle du pays, à la capitale) : cyberattaques constatées en hausse (`cyber_pays_7j`, `cyber_anomalie`), ou alerte d'un CERT national du Fil (`alerte_cert_7j` : NCSC, BSI, JPCERT, Centre canadien, et désormais ACSC australien et HKCERT) dans un pays touché sur 30 jours (au plus pré-alerte) ; vérifiée par une cyberattaque constatée dans le pays (catégorie `cyber` ou mots en 15 langues, `mots_exclus` « cyber monday », « hackathon »…) ; les alertes CERT, restées dans le Fil, ne peuvent pas la confirmer. Limite : seuls les CERT qui nomment leur pays comptent (CERT-FR, CERT-EU et CISA KEV n'ont pas de pays). Chaîne infrastructures `PANNE_ELECTRIQUE` (8 décembre, famille « infrastructures », échelle du pays, à la capitale) : pannes de courant à répétition (`panne_elec_7j` jours sur 7 ET `panne_elec_30j` jours sur 30 : une panne isolée ne suffit pas, un régime de délestages oui) ou grande panne nationale récente (`panne_elec_nationale_7j`, au plus pré-alerte) ; variables tirées des coupures d'internet de cause « électricité » (Cloudflare Radar) et des incidents « infrastructure » de la presse dont le texte parle de courant (`POWER_WORDS`, 20 langues, `veille/chains_securite.py`) ; vérifiée par un incident « infrastructure » du pays qui parle de panne de courant : nouveau réglage `"mots_requis": true` du bloc `verification` (catégorie ET mot), parce que la catégorie « infrastructure » couvre aussi les déraillements et les effondrements. Le tri de la presse reconnaît désormais les délestages hors d'Europe (« load shedding », « brownout », « cortes de luz », « falta de energia », ourdou, bengali, indonésien…). Source JTWC (10 décembre) : cyclones du Pacifique Nord-Ouest, de l'océan Indien et de l'hémisphère Sud, preuves officielles pour `TEMPETE_MONDE` hors des bassins de la NOAA. Santé, monde (8 décembre) : veille épidémique internationale du CDC de Taïwan (`tw_cdc`, données ouvertes, pays codés ISO, 2 à 3 messages par jour, Asie comprise) : preuves et signal pour `EPIDEMIE_DEPLACEMENTS` ; ses avis aux voyageurs restent dans le Fil (pas de preuve) ; fiches santé fusionnées seulement pour une même maladie. Chaîne économie `VIE_CHERE_TROUBLES` (14 décembre, famille « economie », échelle du pays, à la capitale) : flambée des prix de détail du PAM (céréales ou carburants, médiane des marchés : `prix_alim_12m` +25 → +60 %, `prix_alim_3m` +15 → +40 %, `prix_carbu_12m` +25 → +80 %, `prix_carbu_3m` +15 → +50 %) ET colère sociale visible dans le pays (`troubles_pays_anomalie` × 1,5 → × 3, `troubles_pays_7j` 3 → 12, toutes précisions, ou grève annoncée, au plus pré-alerte seule) ; ni les prix seuls ni les troubles seuls ne déclenchent ; vérifiée par un incident « troubles » du pays qui parle de prix, de vie chère, de carburant, de taxes ou de subventions (`mots_requis`, `COST_WORDS` en 20 langues dans `veille/chains_securite.py`) : un heurt électoral ne la confirme pas (il confirme `TROUBLES_ELECTORAUX`). Limite connue : prix en monnaie locale, donc la condition « prix » reste allumée en permanence dans les pays à très forte inflation (Soudan, Venezuela, Liban, Argentine) ; c'est la colère sociale qui fait alors varier le niveau ; à revoir après 2 semaines (fiabilité par pays). Santé, Afrique (14 décembre) : canal Telegram officiel du NCDC (Nigeria), bulletins de situation seulement (options `keep`/`drop` du connecteur `telegram`), cotation A : preuves de `EPIDEMIE_DEPLACEMENTS` au Nigeria. Reste : 1 (hausses apprises sur les KPI des plateaux).


1. **Hausses apprises** : relier les pré-alertes vérifiées aux KPI des plateaux (Angor Coordination) pour apprendre la
   hausse réelle d'appels par chaîne et par secteur (aujourd'hui des hypothèses).
2. **Score de compétence** : comparer chaque chaîne à une prévision naïve (fréquence habituelle des incidents au même
   endroit) ; une chaîne qui ne bat pas la naïve est revue.
3. **Biais de couverture** : pondérer la vérification par la densité de nos sources dans le pays (un pays peu couvert
   ne doit pas faire passer une bonne prévision pour une fausse alerte) ; tableau de couverture par pays.
4. **Validation humaine** : en mode analyste, « confirmer / infirmer » une prévision ; le verdict humain prime sur le
   verdict automatique et pèse double dans la fiabilité.
5. **Synthèse hebdomadaire** (Telegram et rapport) : « ce que nous avions vu venir, ce que nous avons manqué ».
6. **Propositions de chaînes** : quand une famille d'incidents est souvent manquée au même endroit, proposer (dans une
   PR, jamais en direct) une chaîne ou un critère nouveau.

### Axe C – Toujours plus de sources, toujours recoupées (séances autonomes)

- Chaque séance autonome ajoute des sources, **hors d'Europe d'abord** (Afrique, Amérique latine, Asie, Moyen-Orient),
  avec leur licence, `robots=True` pour la presse, et dit à quelle famille de vérification elles servent.
- Toute source nouvelle passe par le recoupement existant (indépendance des éditeurs, cotation de l'Amirauté) et la
  qualité mesurée par source (v0.13).
- Indicateurs suivis à chaque séance : pays avec un flux CAP vivant, part des points mondiaux avec climat local,
  nombre d'incidents constatés par pays et par famille sur 30 jours.

Vérification multilingue (3 décembre) : les blocs `verification` des chaînes mondiales à mots comptent 20 à 50 mots en
15 à 20 langues (espagnol, portugais, arabe, russe, turc, indonésien, swahili, hindi, bengali, ourdou, chinois,
japonais, coréen, vietnamien, thaï, tagalog…). Syntaxe : `racine*` (langues à déclinaisons), mot cherché tel quel dans
les écritures sans espaces, `mots_exclus` pour écarter les faux sens (« air strike » n'est pas une grève, « protesters
storm » n'est pas une tempête). Test : `tests/test_verification_multilingue.py` (vrais et faux positifs par chaîne).
Santé (10 décembre, v0.62) : la chaîne `EPIDEMIE_DEPLACEMENTS` reçoit à son tour 78 mots en 20 langues (dont swahili,
haoussa, amharique, persan, ourdou) et des `mots_exclus` (« outbreak of violence », grippe aviaire des volailles,
« declared over ») ; nouvelle source de confirmation : 4 flux du CIDRAP (fièvres hémorragiques, choléra, dengue, mpox).

Chaînes France (7 décembre, v0.50) : même travail pour les 6 chaînes France (aéroports, canicule, crue, feux,
tempête, verglas) : 23 à 37 mots, en français d'abord puis dans les langues de la presse frontalière (allemand pour
Strasbourg et Bâle-Mulhouse, espagnol et basque pour Biarritz et Perpignan, italien pour Nice, néerlandais pour Lille),
« delays » seul retiré (il confirmait des retards de procès ou de chantier), `mots_exclus` pour « Rafale » (l'avion),
« gale » (la maladie), « en trombe », « Blanche-Neige », « canons à neige », « inondé de messages », « landslide
victory ». Les chaînes sécurité sans mots (`ESCALADE_VIOLENCE`, `FLAMBEE_CRIMINALITE`, `TERRORISME_RASSEMBLEMENT`,
`INSTABILITE_POLITIQUE`, `TROUBLES_ELECTORAUX`, `EPIDEMIE_DEPLACEMENTS`) restent vérifiées par la seule catégorie : le tri
de la presse (`veille/press.py`, multilingue) les classe déjà, et des mots aussi larges que « attaque » ou « vol »
ajouteraient surtout de fausses confirmations. Test : `tests/test_verification_france.py`.

### Axe D – Mondial avant tout

La France reste le banc d'essai (vigilances fines, calibrage ONISR), mais toute brique nouvelle doit d'abord marcher
partout : pas de source mono-pays sans équivalent mondial prévu, pas de seuil absolu sans seuil relatif au lieu.

## 4. Garde-fous

- Seuils ajustés **dans des bornes**, une fois par semaine au plus, avec date et raison ; jamais de modification des
  fichiers de configuration en direct (toute nouvelle chaîne ou nouveau critère passe par une PR relue).
- Une vigilance, une prévision ou une source qui alimente la chaîne ne peut pas la confirmer (pas de raisonnement
  circulaire).
- Événements, jamais personnes ; titres, résumés et liens seulement.
- Usage non commercial des données gratuites (Open-Meteo, CAP) tant que les licences ne sont pas revues.

## 5. Indicateurs de réussite (à 8 semaines)

| Indicateur | Cible |
|---|---|
| Chaînes avec au moins 8 pré-alertes vérifiées | ≥ 12 sur 19 |
| Précision médiane des pré-alertes | ≥ 50 %, puis ≥ 60 % |
| Détection médiane | ≥ 40 % |
| Pays avec vigilances officielles CAP vivantes | ≥ 100 |
| Points mondiaux avec climat local | ≥ 95 % |
