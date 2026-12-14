# Tâches des séances autonomes de Claude

Tenu à jour à chaque séance autonome (le suivi complet est le tableau « Angor – tâches en attente », onglet Inventaire).
Une séance = une branche `claude/auto-AAAAMMJJ-HHMM` et une pull request « Séance autonome … », jamais de push sur `main`.

## Fait

| Date | Suivi | Tâche | PR |
|---|---|---|---|
| 14/12/2026 (12 h) | axe A/B | Chaîne `MENACE_MARITIME` (famille « maritime ») sur 29 ports et détroits du monde (`points_maritimes.json`, type `port`) : incidents visant des navires à moins de 300 km (NGA ASAM + presse, 20 langues) ET avis MARAD/ReCAAP ou accélération ; vérification « catégorie ET mot de navire » avec exclusions (camion-citerne, pirates informatiques, Detroit) (v0.64). Recherche de sources sans suite : canaux Telegram des ministères de la santé d'Ouganda et d'Éthiopie (aucun canal officiel confirmé), flux de l'OMS EMRO (page « news » figée depuis 2024, adresses des flux RSS non publiées) | « Séance autonome 2026-12-14 : chaîne de risque « piraterie, attaques de navires » » |
| 14/12/2026 | axe A/C | Chaîne `VIE_CHERE_TROUBLES` (famille « économie », échelle du pays) : flambée des prix du PAM (céréales, carburants, 12 et 3 mois) ET troubles dans le pays → manifestations, émeutes ; vérification « troubles ET mot de vie chère » en 20 langues ; source Afrique : canal Telegram officiel du NCDC (Nigeria, bulletins épidémiques, cotation A) avec options `keep`/`drop` du connecteur `telegram` (v0.63) | « Séance autonome 2026-12-14 : chaîne « vie chère → émeutes » et bulletins du NCDC » |
| 10/12/2026 | axe A/B/C | Source santé mondiale CIDRAP (4 flux : fièvres hémorragiques, choléra, dengue, mpox ; cotation B, robots.txt) ; option `drop` du connecteur `rss` contre les faux incidents (recherche, vaccins, fins d'épidémie) ; vérification de `EPIDEMIE_DEPLACEMENTS` en 20 langues avec `mots_exclus` (v0.62) | n° 36 « Séance autonome 2026-12-10 : CIDRAP et vérification santé en 20 langues » |
| 08/12/2026 | axe A/B | Chaîne `PANNE_ELECTRIQUE` (famille « infrastructures », échelle du pays) : pannes de courant à répétition ou panne nationale ; variables Cloudflare Radar (cause électricité) + presse (20 langues) ; vérification « catégorie ET mot » (`mots_requis`) ; délestages hors d'Europe reconnus par le tri de la presse (v0.59) | n° 33 « Séance autonome 2026-12-08 : chaîne de risque « pannes d'électricité » » |
| 11/12/2026 (12 h) | axe A/C | Source mondiale HCR (réfugiés et demandeurs d'asile par pays d'accueil et d'origine, via HDX HAPI, CC BY 4.0) dans les indicateurs structurels ; signaux « Afflux de réfugiés » et « Départs de réfugiés en hausse » ; famille « migrations, frontières » (v0.59) | « Séance autonome 2026-12-11 : réfugiés et demandeurs d'asile du HCR » |
| 10/12/2026 (12 h) | axe A/C | Source mondiale JTWC (cyclones du Pacifique Nord-Ouest, de l'océan Indien et de l'hémisphère Sud : une fiche par cyclone, position et vent lus dans l'avis) ; cotation A, capteur ; preuves pour `TEMPETE_MONDE` en Asie, océan Indien et Pacifique Sud (v0.58) | n° 37 « Séance autonome 2026-12-10 : JTWC, cyclones d'Asie, de l'océan Indien et du Pacifique Sud » |
| 11/12/2026 | axe A/C | Source mondiale PAM (prix de détail des céréales et des carburants par marché, via HDX HAPI, CC BY-IGO) dans les indicateurs structurels par pays ; signaux « Flambée des prix alimentaires » et « des carburants » (v0.57) ; précurseur de la future chaîne « Économie → troubles » | n° 38 « Séance autonome 2026-12-11 : prix alimentaires et carburants du PAM » |
| 09/12/2026 | axe C | Réseaux géophysiques d'Asie-Pacifique : GeoNet (Nouvelle-Zélande : niveaux d'alerte volcanique ≥ 2, séismes MMI ≥ 5, CC BY 3.0 NZ) et BMKG (Indonésie : séismes ressentis, intensité par localité, tsunami) ; capteurs officiels (fusion USGS/EMSC, rattachement de la presse) ; tests (v0.61) | n° 35 « Séance autonome 2026-12-09 : GeoNet et BMKG, séismes et volcans d'Asie-Pacifique » |
| 09/12/2026 | axe C | Source Amérique latine : avis météo officiels orange et rouge de l'INMET (Brésil, CAP, polygone de zone), cotés A, exclus de la vérification et du rattachement de la presse (v0.53). PR n° 31 à 33 encore ouvertes : non reprises | n° 34 « Séance autonome 2026-12-09 : INMET, avis météo officiels du Brésil » |
| 08/12/2026 | axe A/B/C | Source santé mondiale : CDC de Taïwan (veille épidémique internationale → incidents par pays ; avis aux voyageurs → Fil), données ouvertes, licence OGDL v1.0 ; fiches santé fusionnées seulement pour une même maladie (`dedupe.diseases`) ; OPS et Africa CDC cotés A (v0.51) | n° 32 « Séance autonome 2026-12-08 : CDC de Taïwan (santé, monde) et recoupement des épidémies par maladie » |
| 07/12/2026 | axe B/C | Vérification des 6 chaînes France (23 à 37 mots, langues frontalières, `mots_exclus` : « delays » seul retiré, Rafale, gale, Blanche-Neige…) ; source NOAA CPHC (cyclones du Pacifique central, domaine public) ; tests | « Séance autonome 2026-12-07 : vérification des chaînes France et cyclones du Pacifique central » (n° 31) |
| 07/12/2026 | axe A/C | Sources cyber hors d'Europe : ACSC (Australie, alertes) et HKCERT (Hong Kong, bulletins d'exploitation active) ; chaîne `CYBER_CAMPAGNE` (famille cyber, échelle du pays, vérification multilingue, alertes CERT exclues de la confirmation) ; famille « Cyber » sur « Risques à venir » (v0.49) | n° 30 « Séance autonome 2026-12-07 : CERT d'Asie-Pacifique et chaîne de risque cyber » |
| 04/12/2026 | axe A/C | Source mondiale NGA ASAM (sûreté maritime : piraterie, abordages, détournements, attaques de navires) ; preuves pour la vérification des chaînes criminalité et violence ; pays des eaux et noms de mers ; cotation A | « Séance autonome 2026-12-04 : NGA ASAM, sûreté maritime mondiale » |
| 04/12/2026 | axe C | Source Océanie : avis aux voyageurs de l'Australie (Smartraveller, DFAT, CC BY), 6e gouvernement de la note pays, lecture tolérante de l'export ; tests | « Séance autonome 2026-12-04 : Smartraveller, avis aux voyageurs de l'Australie » |
| 03/12/2026 | axe A/B/C | Source EASA CZIB (espaces aériens de zone de conflit, monde) ; vérification multilingue des 8 chaînes mondiales à mots (20 à 50 mots, 15 à 20 langues, racines `*`, écritures sans espaces) ; `mots_exclus` contre les fausses confirmations (« air strike », « protesters storm », « Nevada », « incendie » d'immeuble) | « Séance autonome 2026-12-03 : EASA CZIB et vérification multilingue » |
| 02/12/2026 | n° 79 | Chaînes de risque, étape 1 : format, moteur `docs/foresight-chains.js`, 6 chaînes France, `veille/chains.py` (Open-Meteo, 300 points), tests | n° 1 (fusionnée) |
| 02/12/2026 | n° 81 | Chaînes de risque, étape 3 : page « Risques à venir » (séance interactive) | n° 3 (fusionnée) |
| 02/12/2026 | n° 80 | Chaînes de risque, étape 2 : faisceaux « composés » dans Coordination (onglet Anticipation, robot, Telegram, pourquoi critère par critère, un seul signal par scénario) | « Séance autonome 2026-12-02 : chaînes de risque, étape 2 » |
| 03/12/2026 | axe A/C | Source mondiale Cloudflare Radar (coupures d'internet et cause) ; recoupement IODA ↔ Cloudflare ↔ presse (15 langues) ; signal politique sans les pannes électriques ou météo | « Séance autonome 2026-12-03 : Cloudflare Radar et recoupement des coupures d'internet » |

## Restant, par priorité

**P1 – chantiers UX et analyse (benchmark du 05/12/2026, doc « Angor – benchmark UX, analyse et performance »)**.
Principe : chaque chantier doit alléger la lecture de l'outil (trier, regrouper, accélérer), pas ajouter des écrans.
Ordre conseillé : 1 et 2 d'abord (quelques jours chacun), puis 3, 4 et 5, qui forment ensemble le « briefing du matin ».
1. ✅ **Fait en v0.48 (PR « Chargement par période et contexte du lieu »)** – **Chargement par période** (effort faible) : publier les 24 dernières heures dans un petit fichier chargé d'abord,
   le reste (7 jours, 30 jours, archives) à la demande quand l'utilisateur élargit la période ; mesurer le poids et le
   temps d'affichage avant et après (ordinateur et mobile).
2. ✅ **Fait en v0.48** – **Contexte du lieu** (effort faible) : dans la bulle d'un événement, les sites et trajets du client à moins de X km
   (distance affichée) et ce qui s'est passé au même endroit sur 30 jours (nombre et catégories, lien vers la liste).
3. **Mon briefing** (effort moyen) : une page « ce qui a changé depuis votre dernière visite » pour les sites, trajets et
   pays suivis (nouveaux événements, niveaux de risque qui bougent, avis officiels nouveaux ou levés), à la place du
   Fil complet ; date de dernière visite gardée sur l'appareil.
4. **Pertinence et situations** (effort moyen) : regrouper les articles d'un même événement en une seule « situation »
   (s'appuyer sur le rattachement des doublons existant) et trier par distance aux sites du client puis par gravité.
5. **À venir et « Que faire », fusionné avec le Travel buddy** (décision de Stef, 05/12) : les événements annoncés
   (grèves, manifestations, sommets, élections de l'agenda) et, pour une situation grave, une conduite à tenir courte.
   Pas de nouvel écran : c'est le Travel buddy qui répond, branché sur la clé Anthropic par le relais Cloudflare
   (`tools/buddy-worker.js`, partie E du guide de mise en ligne), avec des réponses contextualisées et personnalisées :
   le relais reçoit le pays ou la ville, les sites et trajets de l'utilisateur, les événements proches, les avis
   officiels (voyage, espaces aériens, maritime), l'agenda à venir et le niveau de risque ; il répond en citant ses
   sources Angor et sans rien inventer au-delà. Une réponse de repli sans IA reste disponible (comme aujourd'hui).
   Garde-fous : plafond de dépenses Anthropic, limite de requêtes par compte dans le relais, aucune donnée nominative
   envoyée (des lieux et des événements, jamais des personnes), mention « aide à la décision » sous chaque réponse.

**P1 – séance du 03/12 (12 h)** : après la vérification multilingue, à faire ensuite :
- ✅ chaînes France faites le 07/12 (v0.50) ; chaînes sécurité sans mots : laissées à la catégorie seule (décision
  motivée dans `doc/FORESIGHT_APPRENTISSAGE.md`), à revoir si la production montre des incidents manqués faute de
  catégorie ;
- mesurer en production, après 2 semaines, la part des confirmations obtenues par un mot non anglais ou non français
  (preuves du registre) ; si elle reste nulle pour une langue, c'est que la presse de cette langue manque (axe C) ;
- sources encore à trouver : MARAD/MSCI (avis maritimes américains : abonnement GovDelivery, pas de flux RSS public
  trouvé le 03/12 ; fait depuis en v0.39), NGA ASAM (fait le 04/12, PR n° 16 ; l'API `msi.nga.mil` répond 503 aux machines de GitHub depuis
  novembre selon un autre projet public), CERT hors d'Europe (CCCS Canada et JPCERT en v0.42 ; ACSC Australie et HKCERT
  faits le 07/12 ; restent CSA Singapour, CERT-In, NCSC Nouvelle-Zélande : pas de flux RSS public trouvé le 07/12).
- Compteur des sources ajoutées par les séances : **Monde (zones de conflit hors d'Europe : Moyen-Orient, Afrique,
  Amérique latine) : +1, EASA CZIB (03/12)** ; à reporter dans le tableau par région de la PR Cloudflare Radar.

**P2**
- n° 82 – Chaînes, étape 4 : outil de calibration ONISR en PR n° 5 (séance interactive) ; ensuite proposer les nouvelles
  hausses d'après le rapport, puis CatNat (habitation) et BDIFF (feux).
- n° 83 – Chaînes, étape 5 : échelle mondiale. **Attend la fusion de la PR de l'étape 2.**
- n° 21 – Tendances régionales, une région par séance : suivante `mena`, puis sas, sea, cafr, safr, eas, eeca, cam, sam,
  nam, bal, ceu, neu, oce.
- n° 9 – Pays sans flux RSS direct : compléter `config/press_outlets.json` d’après la liste d’État des sources (après publication).

**P1 – sources (axe C, hors d'Europe d'abord)**, d'après `doc/FORESIGHT_APPRENTISSAGE.md` :
- Santé : PAHO et Africa CDC faits en v0.40 (PR n° 22) ; ProMED (abonnement payant depuis 2023 : exclu sauf licence).
  CDC de Taïwan (veille internationale et avis aux voyageurs) fait le 08/12 (v0.51). Suite santé : mesurer après
  2 semaines la part des pays où seule la source taïwanaise signale une épidémie (risque de biais : c'est une veille
  de presse et de bulletins, pas une notification officielle du pays) ; étendre le lexique `dedupe.DISEASES` si des
  fiches de même maladie restent séparées (noms locaux, arabe, russe) ; SPC/PPHSN (Pacifique) et NCDC Nigeria (rapports
  PDF seulement le 08/12) restent à trouver.
  CIDRAP fait le 10/12 (v0.62). Pistes vérifiées le 10/12 sans suite : FEWS NET (page `fews.net/feeds` non
  lisible depuis le cloud, conditions : attribution, pas d'aval implicite) ; FAO GIEWS / FPMA (ni RSS ni API
  documentée trouvés) ; NCDC Nigeria : canal Telegram public `t.me/s/ncdcgov` ✅ ajouté le 14/12 (v0.63, bulletins seulement, `keep`/`drop`).
  Même recette possible pour d'autres autorités sanitaires africaines qui n'ont qu'un canal public (à chercher :
  ministères de la santé du Ghana, de l'Ouganda, de la RDC, de l'Éthiopie).
- Maritime : ReCAAP fait en v0.40, MARAD MSCI en v0.39 ; reste UKMTO (« Recent Incidents » : page HTML avec carte, ni
  RSS ni API trouvés le 03/12, conditions d'utilisation non publiées → demander l'accord ou passer par le JMIC),
  MDAT-GoG, IMB.
- Aviation : EASA CZIB fait en v0.39 ; reste NOTAM FAA (clé gratuite).
- Prix alimentaires et carburant : WFP VAM fait le 11/12 (v0.57, via HDX HAPI) ; **chaîne « Économie → troubles »**
  ✅ faite le 14/12 (v0.63, `VIE_CHERE_TROUBLES`). Suite : après 2 semaines, lire sa fiabilité par pays ; si les pays
  à très forte inflation (Soudan, Venezuela, Liban, Argentine) restent allumés en permanence, comparer les prix à
  l'inflation du FMI (hausse réelle) plutôt qu'en monnaie locale ; si « non vérifiable » domine dans une langue,
  compléter `COST_WORDS` (`veille/chains_securite.py`).
  Migrations : réfugiés par pays d'accueil et d'origine faits le 11/12 (v0.59, HCR via HDX HAPI) ; restent les
  fermetures de frontières (Frontex : pas d'API ouverte vérifiée ; piste : avis aux voyageurs déjà collectés, mots
  « border closed » / « frontière fermée ») et une chaîne « migrations, frontières » si la presse suffit à la vérifier.
- Compteur des sources ajoutées par les séances autonomes, par région : Monde/migrations (tous pays, d'abord Afrique,
  Moyen-Orient, Amérique latine, Asie du Sud) : **+1, HCR (11/12, v0.59)** ; Monde/prix : +1 PAM (11/12, v0.57).
- Cyber, suite (séance du 07/12) : la chaîne `CYBER_CAMPAGNE` ne voit que les CERT qui nomment leur pays ; donner un
  pays aux lignes CISA KEV (US) et CERT-FR (FR) demanderait de vérifier l'effet sur le filtre pays du Fil (pas fait) ;
  ajouter des CERT d'Afrique et d'Amérique latine (CERT.br, CSIRT Chili, ngCERT…) si des flux publics existent ;
  après 2 semaines, lire la fiabilité de la chaîne (la catégorie `cyber` de la presse est-elle assez fournie ?).
- Chaîne « infrastructures » : `PANNE_ELECTRIQUE` faite le 08/12 (v0.60). Suite : (1) après 2 semaines de production,
  lire sa fiabilité et ses incidents manqués (les pannes de la presse sont-elles bien classées « infrastructure » ?
  sinon ajouter des mots au tri) ; (2) une source officielle de délestage (Eskom, NEPRA, ENEE…) si un flux public
  existe — non cherché le 08/12 ; (3) câbles sous-marins coupés (étiquette `cable-cut` de Cloudflare Radar) : chaîne
  ou variable à part ; (4) lier canicule (chaînes mondiales) et pannes : les chaînes sécurité n'ont pas encore les
  variables météo.
- Maritime, suite : ✅ chaîne `MENACE_MARITIME` faite le 14/12 (v0.64, 29 ports et détroits). Suite : (1) après
  2 semaines, lire sa fiabilité par port ; si Singapour/Batam reste allumé en permanence (nombreux petits vols à bord
  signalés par ReCAAP), relever le seuil de `maritime_30j` pour ce type de zone ou pondérer par la gravité ; (2) les
  alertes ReCAAP et MARAD n'entrent que comme avis (`avis_maritime`), pas comme incidents : donner une position aux
  incidents ReCAAP (coordonnées dans le texte) les ferait compter dans `maritime_7j` ; (3) ajouter des ports si la
  vérification manque des incidents ailleurs (« pistes d'amélioration » du bilan) ; (4) sources encore à trouver :
  MDAT-GoG, IMB PRC, UKMTO (pas de flux public trouvé le 03/12).
- Santé, pistes vérifiées le 14/12 (12 h) sans suite : canal Telegram `ethphi` (EPHI, Éthiopie) repéré par un annuaire
  mais non lié depuis le site officiel `ephi.gov.et` (seuls X et Facebook y figurent) : ne pas l'ajouter sans preuve
  qu'il est officiel ; OMS EMRO : page des flux RSS sans adresses, actualités épidémiques non mises à jour depuis 2024.
- Compteur des sources ajoutées par les séances autonomes, par région : Monde/maritime (toutes mers, d'abord Afrique de
  l'Ouest, mer Rouge, océan Indien, Asie du Sud-Est) : **+1, NGA ASAM (04/12, PR n° 16)** ; Monde/internet : +1
  Cloudflare Radar (03/12) ; Monde/aviation : +1 EASA CZIB (03/12).
- Santé (séance du 04/12) : remplacer CDC (désactivé, robots.txt) par les avis de santé aux voyageurs du Canada
  (travel.gc.ca, Licence du gouvernement ouvert) : flux ou JSON non trouvé le 04/12.
- ReliefWeb sans appname : flux RSS par recherche (page « help ») ; adresse exacte de `disasters/rss.xml` non vérifiée
  depuis le cloud : à essayer sur le PC (`python -c "import requests;print(requests.get('https://reliefweb.int/disasters/rss.xml').text[:500])"`).
- Amérique latine, météo (suite de l'INMET, 09/12) : même traitement pour le SMN argentin, le SMN mexicain (CONAGUA),
  le SENAMHI péruvien et la DMC chilienne s'ils publient un flux CAP public ; mieux, un connecteur générique « CAP vers
  la carte » qui réutilise le registre de `cap_monde.py` (orange et rouge seulement, hors Europe et États-Unis déjà
  couverts), pour respecter l'axe D (pas de source mono-pays sans équivalent mondial).
- Cyclones (séance du 10/12, JTWC fait en v0.58) : garder la trace des positions d'un cyclone (une preuve par point
  de passage) pour que la vérification de `TEMPETE_MONDE` voie un typhon passé près d'une ville puis éloigné ;
  services nationaux à évaluer ensuite : PAGASA (Philippines), Météo-France La Réunion (CMRS), IMD (Inde), BoM.
  Piste écartée le 10/12 : flux CAP « Sachet » de la NDMA (Inde) : textes libres de faible gravité, conditions
  d'utilisation non trouvées, flux signalé muet depuis le 03/12 par un agrégateur.
- Cyclones hors bassins NOAA : JTWC fait le 10/12 (PR n° 37, v0.58) ; restent CMRS La Réunion (Météo-France, océan Indien Sud-Ouest), BoM (Australie). NOAA CPHC (Pacifique central) fait le 07/12.
- Presse Amérique latine : déjà couverte par le catalogue `config/press_outlets.json` et la découverte des flux
  (`outlet_feeds`) ; ne pas ajouter de flux `rss` en double (constat du 07/12 : Reforma, El Universo, Le Nouvelliste,
  g1 y sont déjà).
- Océanie : SPC/PPHSN (alertes santé du Pacifique), Fiji Meteorological Service (CAP ?) ; GeoNet fait le 09/12.
- Aléas naturels, suite (séance du 09/12) : PHIVOLCS (Philippines, séismes et volcans : flux public à trouver),
  JMA (Japon, flux XML « 地震火山 » sous licence d'utilisation publique), CENAPRED (Mexique, semáforo du Popocatépetl) ;
  chaîne « cendres volcaniques → aéroports » (axe A) : variables = niveaux d'alerte GeoNet, code couleur aviation,
  GVP hebdomadaire, VAAC ; verification = fiches `volcano` constatées et mots « ash », « cendres », « abu vulkanik ».
- Compteur des sources ajoutées par les séances autonomes, par région : Océanie/avis officiels : **+1, Smartraveller
  (04/12, PR n° 17)**.

**P3**
- n° 84 – Chaînes, étape 6 : notation des pré-alertes. Attend la fusion de l'étape 2.
- n° 12, 13, 14, 16, 17, 20, 25, 26, 27 et suivants : sources, localisation, doublons, traductions, dette technique.

## Actions en attente de Stef

- PR « Séance autonome 2026-12-14 : chaîne de risque « piraterie, attaques de navires » » (v0.64) : aucune source ni
  clé nouvelle, aucun crédit à ajouter (NGA, MARAD et ReCAAP sont déjà cités). Après fusion, collecte et `publier.bat` : « Risques à venir » → zone Monde →
  Famille « Maritime (piraterie, navires) ». Dans le journal de collecte, la ligne « Chaînes sécurité : … » cite
  `MENACE_MARITIME` quand elle s'allume (attendu les premières semaines : mer Rouge ou golfe de Guinée si la NGA répond ;
  calme partout si l'API de la NGA reste en erreur 503, la presse seule étant plus rare).
- PR « Séance autonome 2026-12-14 : chaîne « vie chère → émeutes » et bulletins du NCDC » : après fusion, sur le PC,
  `python collecte.py --only telegram` ; attendu : 0 à 3 messages « Telegram · NCDC Nigeria » par semaine dans le Fil
  (filtre Nigeria), uniquement des bulletins de situation (pas de « symptoms of… ») ; si un message de prévention
  passe, le dire à Claude (ajout au filtre `drop`). Après la collecte suivante et `publier.bat` : « Risques à venir »
  → zone Monde → Famille « Économie (vie chère) » (la chaîne lit le cache des prix du PAM `data/indicators.json`). Aucun
  crédit nouveau dans `config/legal.json` si celui du PAM (PR n° 38) est déjà ajouté.
- PR n° 36 « Séance autonome 2026-12-10 : CIDRAP » : après fusion, sur le PC, `python collecte.py --only cidrap_vhf` (puis
  `cidrap_cholera`, `cidrap_dengue`, `cidrap_mpox`) ; attendu : quelques titres santé gardés par flux, 0 si aucun
  foyer récent ; si « RobotsDisallowed » apparaît, le site interdit la lecture : désactiver les 4 entrées. Ajouter le
  crédit dans `config/legal.json` (texte exact dans la PR). Version 0.62 (fusion de main v0.61 faite le 12/12).
- PR n° 35 « Séance autonome 2026-12-09 : GeoNet et BMKG » : après fusion, sur le PC, `python collecte.py --only geonet` puis
  `python collecte.py --only bmkg` (attendu : 0 à quelques volcans néo-zélandais au niveau 2 ou plus, 0 à 15 séismes
  indonésiens des 3 derniers jours ; 0 séisme néo-zélandais est fréquent, l'intensité 5 étant rare) ; ajouter les deux
  crédits dans `config/legal.json` (texte exact dans la PR).
- PR n° 33 « Séance autonome 2026-12-08 : chaîne de risque « pannes d'électricité » » : à jour avec `main` (v0.59) le 12/12, indépendante
  des PR n° 34 à 36 (conflits simples : `CHANGELOG.md`, `doc/A_FAIRE_CLAUDE.md`, `veille/__init__.py` → garder le
  numéro le plus haut) ; après publication, « Risques à venir » → zone Monde → Famille « Infrastructures (électricité) ».
  La chaîne ne s'allume que si des pannes sont constatées ; sans jeton Cloudflare Radar, elle ne lit que la presse.
- PR n° 37 « Séance autonome 2026-12-10 : JTWC » : après fusion, sur le PC, `python collecte.py --only jtwc` ; attendu : une
  ligne par cyclone actif hors Atlantique et Pacifique Est (0 ligne hors saison ou sans cyclone actif, ce qui est
  normal) ; si « RobotsDisallowed » ou une erreur 403 apparaît, désactiver la source (`"enabled": false`) et le dire à
  Claude. Ajouter le crédit dans `config/legal.json` (texte exact dans la PR). Conflits avec main résolus le 11/12 (v0.58 après la v0.57) ; autres PR encore ouvertes :
  (`CHANGELOG.md`, `config/sources.json`, `veille/__init__.py`, `veille/quality.py`, `veille/corroborate.py`,
  `tools/risk_workbook_en.json`, `doc/*.md`) : garder toutes les entrées et le numéro de version le plus haut.

- PR « Séance autonome 2026-12-11 : réfugiés et demandeurs d'asile du HCR » : après fusion, sur le PC, `python
  collecte.py` (collecte complète) ; attendu dans le journal : « Indicateurs : réfugiés du HCR mis à jour (≈ 170 à 190
  pays d'accueil, ≈ 150 à 180 pays d'origine) » ; puis Anticipation → Tendances → Tchad (ou Soudan, Colombie) →
  Indicateurs structurels. Si « HCR tronqué » apparaît, le dire à Claude (plafond à relever). Ajouter le crédit dans
  `config/legal.json` (texte exact dans la PR).
- PR n° 38 « Séance autonome 2026-12-11 : prix alimentaires et carburants du PAM » : après fusion, sur le PC,
  `python collecte.py` (collecte complète, pas `--no-profiles`) ; attendu dans le journal : « Indicateurs : prix du PAM
  mis à jour (≈ 80 à 90 pays alimentation, ≈ 30 à 60 pays carburant) » ; puis Anticipation → Tendances → un pays
  d'Afrique (Soudan, Nigeria, Mali) → Indicateurs structurels. Ajouter le crédit dans `config/legal.json` (texte
  exact dans la PR).
- PR n° 32 « Séance autonome 2026-12-08 : CDC de Taïwan » (la n° 31 est fusionnée) : après fusion, sur le PC, `python collecte.py --only tw_cdc_epidemic`
  (attendu : quelques dizaines d'incidents « santé » par pays) puis `python collecte.py --only tw_cdc_travel` (attendu :
  quelques lignes dans le Fil, 0 est possible si aucun avis n'a changé depuis 14 jours) ; ajouter le crédit dans
  `config/legal.json` (texte exact dans la PR).

- PR n° 31 « Séance autonome 2026-12-07 : vérification des chaînes France et cyclones du Pacifique central » : après
  fusion, `python collecte.py --only nhc_cpac` (zéro fiche est normal hors saison : la saison du Pacifique central va
  du 1er juin au 30 novembre) ; « État des sources » doit montrer la source sans erreur. Aucun crédit nouveau (NOAA
  déjà citée).
- PR n° 34 « Séance autonome 2026-12-09 : INMET » : après fusion, sur le PC, `python collecte.py --only inmet` (attendu : une
  ligne « INMET : N avis orange/rouge en cours au Brésil (M placé(s) par le polygone CAP) » ; N = 0 est normal un jour
  calme, M = 0 signifie que les avis CAP ne donnent pas de polygone : le signaler à Claude) ; ajouter le crédit dans
  `config/legal.json` (texte exact dans la PR).
- PR n° 30 « Séance autonome 2026-12-07 : CERT d'Asie-Pacifique et chaîne de risque cyber » : après fusion, sur le PC,
  `python collecte.py --only acsc_alerts` puis `python collecte.py --only hkcert_bulletins` (attendu : quelques lignes
  « cyber » dans le Fil, pays AU et HK ; 0 ligne HKCERT est normal si aucune faille exploitée n'est signalée) ; ajouter
  les deux crédits dans `config/legal.json` (texte exact dans la PR) ; après publication, filtre Famille → Cyber sur
  « Risques à venir », zone Monde.

- **Travel buddy avec IA** (chantier 5 ci-dessus) : créer le relais Cloudflare `angor-buddy` (partie E du guide de mise
  en ligne), y mettre la clé Anthropic comme secret du Worker (jamais dans le dépôt, le site ni le chat), activer le
  plafond de dépenses sur la console Anthropic, puis renseigner `ai_url` dans `config/settings.json`.
- Essai sur le PC du 05/12 : Smartraveller a dépassé 45 s (export lent, le délai passe à 120 s avec 2 relances : à
  relancer avec `python collecte.py --only au_advisories`) ; NGA ASAM a répondu 503 (site `msi.nga.mil` injoignable le
  même jour depuis le cloud aussi, robots.txt compris) : relancer dans quelques jours, et si l'erreur dure plus d'une
  semaine, Claude désactive la source. « Chaînes de risque : sautées (FileNotFoundError) » sur le PC = Node.js absent ;
  sans conséquence, la collecte en ligne (GitHub) a Node.js.

- PR « Séance autonome 2026-12-04 : NGA ASAM » : après fusion et publication, `python collecte.py --only nga_asam` sur
  le PC (l'API peut refuser les machines de GitHub), puis « État des sources » ; crédit à ajouter dans
  `config/legal.json` (texte exact dans la PR).
- PR « Séance autonome 2026-12-04 : Smartraveller » : après fusion, `python collecte.py --only au_advisories` sur le PC,
  puis « État des sources » (attendu : ≈ 175 pays) ; ajouter le crédit dans `config/legal.json` (texte exact dans la PR).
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
| Monde | 6 | Cloudflare Radar (03/12/2026), EASA CZIB (03/12), NGA ASAM (04/12), CIDRAP santé (10/12, 4 flux), JTWC cyclones Asie, océan Indien, hémisphère Sud (10/12), PAM prix des marchés via HDX HAPI (11/12 ; ≈ 90 pays, surtout Afrique, Moyen-Orient, Asie, Amérique latine) |
| Afrique | 1 | NCDC, Nigeria, bulletins épidémiques (canal Telegram officiel, 14/12) |
| Amérique latine | 1 | INMET, Brésil (09/12) |
| Asie | 4 | HKCERT, Hong Kong (07/12) ; CDC de Taïwan, veille épidémique mondiale et avis aux voyageurs (08/12) ; BMKG, Indonésie (09/12) |
| Moyen-Orient | 0 | |
| Océanie | 4 | Smartraveller (04/12), ACSC, Australie (07/12), NOAA CPHC, cyclones du Pacifique central (07/12), GeoNet, Nouvelle-Zélande (09/12) |
