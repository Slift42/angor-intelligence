# Tâches des séances autonomes de Claude

Tenu à jour à chaque séance autonome (le suivi complet est le tableau « Angor – tâches en attente », onglet Inventaire).
Une séance = une branche `claude/auto-AAAAMMJJ-HHMM` et une pull request « Séance autonome … », jamais de push sur `main`.

## À regarder en premier, à chaque séance (v0.209)

Dans le journal de la dernière collecte : la ligne « ✘ IA ARRÊTÉE » (crédit Anthropic épuisé ou panne). Le 26/12, l'IA est restée
coupée une journée sans que personne ne le voie. Si elle est là, le dire à Stef en première ligne du compte rendu, avec la date de début.
Depuis la v0.226 : ligne « Préfectures : N lue(s) » (les adresses des 100 sites n'ont été vérifiées que sur 4) ; depuis la v0.227 : ligne
« Météo constatée » (relevés ajoutés, requêtes sans réponse). Corriger si l'une des deux reste à zéro.
Vérifier aussi « Cartes des e-mails » (0 échec attendu) et « pré-alerte(s) relue(s) avec les règles du jour ».

## Fait

| Date | Suivi | Tâche | PR |
|---|---|---|---|
| 02/01/2027 | séance avec Stef | Sens des mots, lieux, crises regroupées (v0.224) ; pages légales et transparence IA (v0.225) ; apport de chaque source et préfectures (v0.226) ; temps constaté, pré-alertes levées, crues calibrées (v0.227) ; main courante et confirmation de terrain (v0.228) ; `app.js` et `press.py` découpés (v0.229) | #204 à #209 |
| 01/01/2027 (12 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : Honduras, Territoires palestiniens, Centrafrique, Yémen et Érythrée toujours reportés, donc suite de la liste du 01/01 (2 h 36), **Arabie saoudite** (aucun flux direct actif : Arab News désactivé, 403), **Papouasie-Nouvelle-Guinée** et **Sierra Leone** (aucun flux direct). **11 flux directs**, dont Asia Pacific Report lu depuis la séance (copie du 31/12) et le flux général d'Okaz vu en service chez Feeder : SA 4 (Saudi Gazette ; Okaz, Al Yaum et Al Madina en arabe), PG 3 (Post-Courier, adresse relevée par Metawatch de l'IPTC ; EMTV Online ; Asia Pacific Report), SL 4 (The Sierra Leone Telegraph, Concord Times, The Calabash Newspaper, allAfrica Sierra Leone) ; **tri de la presse** : combats tribaux des Hautes-Terres (« Tribal fight in Enga leaves 12 dead » et « Tribal warfare claims 20 lives » passaient à travers ; un accord de paix et un documentaire restent hors carte), missiles et drones interceptés (« Houthi drone intercepted » passait à travers, « اعتراض صاروخ باليستي » était rangé en manifestation ; 2 titres du jeu de référence `gold_tri.csv` et 1 de `controle_tri.csv` désormais bien classés), MERS-CoV (« mers » seul reste écarté). Écartés : The National (PNG), Al-Riyadh, Umm Al-Qura (« Generate RSS » chez Feedspot : pas de flux public ; le Post-Courier, dans le même cas chez Feedspot, a été repris par l'adresse de Metawatch), PNG Today (blog agrégateur), Swit Salone (divertissement), Awoko (pas de flux trouvé) (v0.223). 11 sources : presse Moyen-Orient 4, presse Océanie 3, presse Afrique 4 | « Séance autonome 2027-01-01 : couverture pilotée Arabie saoudite, Papouasie-Nouvelle-Guinée, Sierra Leone » |
| 01/01/2027 (2 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : Honduras, Territoires palestiniens, Centrafrique, Yémen et Érythrée toujours reportés (aucune adresse de flux vérifiable), donc suite de la liste du 31/12 (12 h 36), **Thaïlande**, **Malaisie** et **Viêt Nam** (aucun flux direct ; le décompte de `config/sources.json` le confirme). **12 flux directs**, aucun lu depuis la séance (Khaosod English et BERNAMA vus en service chez Feeder le 01/01) : TH 3 (Bangkok Post, Khaosod English, The Pattaya News), MY 5 (BERNAMA, Free Malaysia Today, Malay Mail, The Borneo Post, Utusan Malaysia en malais), VN 4 (VnExpress International, VnExpress en vietnamien, Tuoi Tre News, Việt Nam News) ; **tri de la presse** : rangers et volontaires de défense du Sud thaïlandais (« Bomb attack kills two rangers in Narathiwat » était écarté comme fait divers ; un derby des Rangers reste hors carte), embuscades contre eux, insurgés du BRN, Abu Sayyaf et enlèvements contre rançon au large de Sabah, « bomb kills » reconnu comme un acte, pluies et crues meurtrières et typhons en vietnamien (« xả lũ » et « bão giá » restent dehors). Écartés : The Star, New Straits Times, The Sun, Malaysiakini (« Generate RSS » chez Feedspot ou articles payants), Thairath, Khaosod et Sanook en thaï, Tuổi Trẻ et Thanh Niên en vietnamien (reportés : un seul flux vietnamien pour commencer), Harian Metro (tabloïd) (v0.222). 12 sources : presse Asie 12 | « Séance autonome 2027-01-01 : couverture pilotée Thaïlande, Malaisie, Viêt Nam » |
| 31/12/2026 (12 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : suite de la liste du 31/12 (2 h 36), **Angola** et **Brésil**, plus l'**Afrique du Sud** (aucun flux direct actif : News24 désactivé depuis le 27/09). **11 flux directs**, aucun lu depuis la séance (Agência Brasil vu en service chez Feeder le 27/12) : ZA 4 (TimesLIVE, adresse publiée par l'éditeur ; Daily Maverick, Mail & Guardian, The Citizen), BR 3 (Agência Brasil, Poder360, Campo Grande News), AO 4 (O País, Correio da Kianda, Folha 8, allAfrica Angola) ; **tri de la presse en portugais** : pluies meurtrières (« Chuvas deixam 12 mortos » passait à travers ; « enchente de turistas » et pluies annoncées restent hors carte), chacinas « mortas a tiros », opérations policières meurtrières, « assassinam », « matou », « entram em confronto », factions criminelles (un plan du gouvernement reste hors carte) ; en anglais, fourgons blindés (« cash-in-transit ») et violences xénophobes. Écartés : MercoPress Brésil (doublon), g1, Folha, Estadão, Novo Jornal, Expansão, eNCA (pas de flux public), SowetanLIVE (adresse ancienne), Club-K (adresse incertaine) (v0.221). 11 sources : presse Afrique 8, presse Amérique latine 3 | « Séance autonome 2026-12-31 : couverture pilotée Afrique du Sud, Brésil, Angola » |
| 31/12/2026 (2 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : tête de la liste du 30/12 (12 h 36), **Burundi**, **Rwanda** et **Madagascar** (aucun flux direct). **11 flux directs**, aucun lu depuis la séance (adresses de Feedspot ou modèle documenté d'allAfrica) : BI 3 (IWACU English News, Radio Isanganiro, allAfrica Burundi), RW 3 (Taarifa Rwanda, Rwanda Today, allAfrica Rwanda), MG 5 (L'Express de Madagascar en Atom, Midi Madagasikara, NewsMada, Madagascar Tribune en SPIP, allAfrica Madagascar) ; **tri de la presse** : attaques des dahalo (« Deux dahalo tués lors d'un accrochage avec les gendarmes » passait à travers ; un procès reste hors carte), violences des Imbonerakure (un rassemblement reste hors carte), pluies meurtrières en anglais (« Heavy rains kill 14 » passait à travers ; « heavy rain expected » reste une prévision), feux de brousse. Écartés : Burundi Forum (agrégateur), Yaga (blog collectif), Arib.info et RPA (« Generate RSS » chez Feedspot), The New Times, Kigali Today, Umuryango (pas de flux public), The Rwandan (site d'opinion), Imvaho Nshya (kinyarwanda, non lu par le tri), Madagate (analyse politique), no comment (culture) (v0.220). 11 sources : presse Afrique 11 | « Séance autonome 2026-12-31 : couverture pilotée Burundi, Rwanda, Madagascar » |
| 30/12/2026 (12 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : tête de la liste du 30/12 (2 h 36), **Ghana**, **Guinée** et **Sénégal** (aucun flux direct). **11 flux RSS directs**, aucun lu depuis la séance (Dakaractu vu en service chez Feeder) : GH 3 (MyJoyOnline, Ghanaian Times, allAfrica Ghana), GN 4 (Guinéenews, Guinéematin, Mediaguinée, allAfrica Guinée), SN 4 (Dakaractu, APS, Le Quotidien, allAfrica Sénégal) ; **tri de la presse** : conflits de chefferie (« Chieftaincy clash … leaves four dead », Bawku), conflits domaniaux avec bilan (au tribunal : hors carte), accrochages et rebelles du MFDC (« accrochage verbal » reste hors carte), « armed robbers » qui tuent ou attaquent, fièvres de la vallée du Rift, jaune et hémorragiques, manifestant tué par balle rangé en « troubles » au lieu d'être écarté comme fait divers. Écartés : GhanaWeb, Graphic Online, Modern Ghana, Peace FM (« Generate RSS » chez Feedspot), Citi Newsroom (aucune adresse), Pulse Ghana (divertissement), Senego (people), Le Lynx (satirique), Seneweb et PressAfrik (aucune adresse trouvée) (v0.219). 11 sources : presse Afrique 11 | « Séance autonome 2026-12-30 : couverture pilotée Ghana, Guinée, Sénégal » |
| 30/12/2026 (2 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : pays choisis d'après le décompte des flux directs de `config/sources.json`, trois pays du golfe de Guinée sans aucun flux direct et gagnés par les groupes jihadistes du Sahel, **Bénin**, **Togo** et **Côte d'Ivoire** ; Honduras, Territoires palestiniens, Centrafrique et Yémen toujours reportés. **8 flux RSS directs** en français, aucun lu depuis la séance : BJ 3 (Visages du Bénin, L'Événement Précis, allAfrica Bénin), TG 3 (iciLomé, Savoir News, allAfrica Togo), CI 2 (Connectionivoirienne, allAfrica Côte d'Ivoire) ; flux RDF de fr.allafrica.com (modèle d'adresse documenté, crédit et lien exigés) ; **tri de la presse** : engins explosifs qui tuent (« Un engin explosif tue deux militaires à Matéri » était refusé faute d'acte), véhicules qui sautent sur une mine (« mine artisanale » seule, site d'orpaillage, reste écartée), coupeurs de route qui tuent (« sèment la terreur » reste au Fil), « individus armés non identifiés » (pris pour une arrestation), pluies diluviennes (un titre réel de Kinshasa, 115 morts, passait à travers) et éboulements meurtriers. Écartés : Benin Web TV et 24 Heures au Bénin (adresses déduites seulement), Beninsite et Benin Info (éditeurs mal identifiés), Togo First (économie), 27avril.com (commentaire), Togo Presse (adresse incertaine), Abidjan.net, Koaci, Linfodrome, Fraternité Matin, AIP (aucun flux public trouvé) (v0.218). 8 sources : presse Afrique 8 | « Séance autonome 2026-12-30 : couverture pilotée Bénin, Togo, Côte d'Ivoire » |
| 29/12/2026 (12 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : suite de la liste du 29/12 (2 h 36), **Mauritanie** (aucun flux direct), puis **Somalie** et **Syrie** (1 seul chacune) ; Honduras, Territoires palestiniens, Centrafrique et Yémen toujours reportés (aucune adresse de flux vérifiable). **10 flux RSS directs**, aucun lu depuis la séance (adresses de Feedspot) : MR 3 (Kassataya, Le Calame, Sahara Medias en arabe), SO 4 (Shabelle Media, SONNA, Puntland Post en somali, Horseed Media), SY 3 (Syria Direct, The Syrian Observer, SANA) ; **tri de la presse** : un engin piégé qui explose n'est plus un fait divers (« Car bomb explodes in Manbij »), bombes en bord de route (« Roadside bomb kills three soldiers » était refusé faute d'acte), mines et restes explosifs de guerre (« Explosion of unexploded ordnance kills three » passait pour une annonce militaire ; traité sur les mines et déminage restent hors carte), violences intercommunautaires de Syrie (« Sectarian killings », clans bédouins et factions druzes), attaque d'un poste de sûreté (« Attaque d'un poste de gendarmerie », « Attack on convoy »), « tués par des hommes armés », somali (qarax, weerar, dagaal culus, dhimasho ; « weerar af », attaque verbale, reste écarté). Écartés : MauriWeb (flux sur un autre domaine), Hiiraan Online et Garowe Online (pas de flux RSS public ; déjà candidats Telegram), Somali Guardian, Enab Baladi arabe, Orient Net (« Generate RSS » chez Feedspot : pas de flux public), Alakhbar et Al-Tawary (pas de flux trouvé) (v0.217). 10 sources : presse Afrique 7, presse Moyen-Orient 3 | « Séance autonome 2026-12-29 : couverture pilotée Mauritanie, Somalie, Syrie » |
| 29/12/2026 (2 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : suite de la liste du 28/12 (12 h 36), **Liban** (aucun flux direct), puis **Jordanie** (aucun) et **Irak** (1 seul, Kurdistan24) ; Honduras, Territoires palestiniens, Centrafrique et Yémen toujours reportés (aucune adresse de flux vérifiable). **7 flux directs**, dont Shafaq News et Jordan News lus depuis la séance : IQ 2 (Shafaq News en anglais, INA en arabe), JO 3 (Jordan News, Al-Ghad et Jo24 en arabe), LB 2 (Naharnet en Atom, Libnanews en français) ; **tri de la presse** : « انفجار عبوة ناسفة » (engin explosif) n'est plus un accident, heurts tribaux d'Irak (« Tribal clash in Basra leaves three dead », « نزاع عشائري … يخلف قتيلين » ; un différend réglé reste hors carte), obus de mortier (« Mortar shells hit village », « قذائف هاون »), drones en arabe (« مسيرة إسرائيلية تستهدف » ; une marche, « مسيرة احتجاجية », reste une manifestation), heurts armés avec les contrebandiers de la frontière syrienne, crues soudaines (« سيول جارفة » ; « سيولة », les liquidités, reste écarté). Écartés : LBCI (403 Cloudflare aux robots), L'Orient-Le Jour et NNA (pas de flux public trouvé), Ammon News (adresse de flux incertaine), Alsumaria (adresse tronquée chez Feedspot) (v0.216). 7 sources : presse Moyen-Orient 7 | « Séance autonome 2026-12-29 : couverture pilotée Irak, Jordanie, Liban » |
| 28/12/2026 (12 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : suite de la liste du 28/12 (2 h 36), **Algérie**, **Tunisie** et **Maroc** (aucun flux direct). **12 flux RSS directs**, dont Mosaïque FM lu depuis la séance : DZ 4 (TSA, Algérie 360, Le Matin d'Algérie, Ouest Tribune), TN 4 (Mosaïque FM, Tunisie Numérique, Kapitalis, Business News), MA 4 (Hespress et Akhbarona en arabe, Aujourd'hui le Maroc, La Nouvelle Tribune) ; **tri de la presse** : feux de forêt, effondrements d'immeubles et mines en arabe (« انهيار » seul reste écarté : monnaie, cessez-le-feu), tirs de projectiles du Sahara occidental (« projectiles tirés sur Smara », « سقوط قذائف »), Front Polisario, Jund al-Khilafa et Okba Ibn Nafaa comme groupes armés (prise de position et supporters restent hors carte). Écartés : Webdo (son llms.txt refuse la lecture des flux), Morocco World News, Assabah, El Khabar, Echorouk, Ennahar (« Generate RSS » chez Feedspot : pas de flux public), El Watan (flux Feedburner ancien) (v0.215). 12 sources : presse Afrique 12 | « Séance autonome 2026-12-28 : couverture pilotée Algérie, Tunisie, Maroc » |
| 28/12/2026 (2 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : suite de la liste du 25/12, **Égypte**, **Cambodge** et **Nicaragua** (aucun flux direct ; Territoires palestiniens, Centrafrique et Yémen toujours reportés). **14 flux RSS directs**, aucun lu depuis la séance : EG 6 (Egypt Independent, Daily News Egypt, Mada Masr, Watani, Al-Dostor et Cairo 24 en arabe), KH 4 (Koh Santepheap et Kampuchea Thmey en khmer, Khmer Times, CamboJA News), NI 4 (Artículo 66, Nicaragua Investiga, Confidencial, Canal 2) ; **tri de la presse** : en arabe, un véhicule renversé (« انقلاب ميكروباص ») n'est plus un coup d'État, engins explosifs, voitures piégées, hommes armés et tirs lus (le cessez-le-feu reste écarté) ; en khmer, « ផ្ទុះ » (éclater) seul ne fait plus une attaque (rire, colère, incendie, pneu), épidémies et explosions de gaz rangées, heurts frontaliers lus ; en espagnol, tueries chiffrées (« Matan a dos campesinos », un seul mort reste un fait divers) et « colonos armados » de Bosawás ; massacres avec au moins 3 victimes (« Massacre in Plateau village kills 20 » passait à travers). Écartés : Youm7, Al-Masry Al-Youm, Shorouk, Masrawy, Phnom Penh Post, AKP (« Generate RSS » chez Feedspot : pas de flux public), VOA khmer (service arrêté), La Verdad Nica (éditeur non identifié) (v0.214). 14 sources : presse Afrique 6, presse Asie 4, presse Amérique latine 4 | « Séance autonome 2026-12-28 : couverture pilotée Égypte, Cambodge, Nicaragua » |
| 25/12/2026 (12 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : suite de la liste du 25/12 (2 h 36), **Zimbabwe**, **Sri Lanka** et **Bolivie** (aucun flux direct). **10 flux RSS directs**, aucun lu depuis la séance : ZW 3 (Daily News, 263Chat, allAfrica Zimbabwe), LK 5 (Ada Derana, EconomyNext, Daily News, The Island, Uthayan en tamoul), BO 2 (Los Tiempos, flux publié par l'éditeur ; eju.tv, adresse WordPress standard) ; **tri de la presse** : embuscades contre police et armée (« Emboscada a policías », « Police ambushed », « killed in an ambush » ; « emboscada » et « ambush » seuls restent hors carte : sport, politique, marketing), prises de terres armées de Bolivie (« avasalladores armados »), heurts avec la police (« se enfrentan con policías ») et « cachorros de dinamita », « shooting incident », tamoul : attaques au sabre (« வாள்வெட்டு ») et fusillades (« துப்பாக்கிச் சூட்டில் »). Écartés : NewsDay et Daily Mirror (pas de flux public, « Generate RSS » chez Feedspot), El Deber et Opinión (flux introuvables ou figés), ZimEye et iHarare (sensationnalistes) (v0.191). 10 sources : presse Afrique 3, presse Asie 5, presse Amérique latine 2 | « Séance autonome 2026-12-25 : couverture pilotée Zimbabwe, Sri Lanka, Bolivie » |
| 25/12/2026 (2 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : suite de la liste du 24/12, **Ouganda**, **Tanzanie** et **Indonésie** (aucun flux direct ; Honduras et Liban toujours sans adresse de flux vérifiable). **12 flux RSS directs** : UG 4 (Nile Post, The Ankole Times lu par rss-parrot, Watchdog Uganda, allAfrica Ouganda), TZ 3 (The Citizen, Mwananchi en swahili, allAfrica Tanzanie), ID 5 (ANTARA, detikNews, JPNN national, JPNN Papouasie, Waspada) ; **canal Telegram officiel du Daily Monitor** (UG) ; **tri de la presse** : groupes armés de Papouasie (KKB, TPNPB), « tembak mati », « kontak tembak », « ledakan bom », bilans en indonésien (tewas, gugur ; nombres dua à sepuluh), guerriers karimojong, bilans en swahili (wauawa, wafariki, yaua ; nombres wawili à kumi), « mlipuko wa kipindupindu » gardé en santé. Écartés : Daily Monitor et New Vision en RSS (pas de flux public), Kompas (pas de flux), « Ugandan News » sur Telegram (agrégateur) (v0.190). 13 sources : presse Afrique 7 (+ Telegram 1), presse Asie 5 | « Séance autonome 2026-12-25 : couverture pilotée Ouganda, Tanzanie, Indonésie » |
| 24/12/2026 (12 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : suite de la liste du 24/12 (2 h 36), **Équateur** et **Salvador** (aucun flux direct). **9 flux RSS directs** répertoriés par Feedspot, non lus depuis la séance : EC 5 (El Universo, El Comercio, La Hora, El Mercurio, Ecuador Times), SV 4 (Diario Co Latino, La Página, El Salvador Times, Diario1) ; **tri de la presse** : massacres et mutineries de prison, Los Lobos, Los Choneros et autres groupes déclarés terroristes, attentats à l'explosif contre ponts, péages et pylônes, bus incendiés par les extorqueurs, « banda criminal secuestra », blocages de routes. Reportés : Honduras (aucune adresse de flux vérifiable), Liban (blogs d'opinion seulement), République centrafricaine (flux introuvables) (v0.189). 9 sources : presse Amérique latine 9 | « Séance autonome 2026-12-24 : couverture pilotée Équateur et Salvador » |
| 24/12/2026 (2 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : pays choisis d'après le décompte des flux directs de `config/sources.json`, **Soudan du Sud**, **Libye** et **Tchad** (aucun flux direct ; Yémen toujours reporté). **8 flux RSS directs, tous lus depuis la séance** : SS 3 (Eye Radio, Sudans Post, Catholic Radio Network), LY 3 (Libya Herald, Ean Libya, agence LANA), TD 2 (Tchadinfos, Le Pays) ; **option `utc_offset`** du connecteur `rss` (dates sans fuseau de LANA) ; **tri de la presse** : razzias de bétail, « armed youth », SSPDF, SPLA-IO, White Army, NAS, conflits agriculteurs-éleveurs, vols de bétail. Écartés : 218 News et Journal du Tchad (robots.txt), Zoom Tchad (robots.txt illisible), Radio Tamazuj (pas de flux), Al-Marsad (aligné sur un camp armé) (v0.188). 8 sources : presse Afrique 8 (dont Libye 3) | « Séance autonome 2026-12-24 : couverture pilotée Soudan du Sud, Libye, Tchad » |
| 23/12/2026 (12 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr non ouverte par la séance) : **Bangladesh** et **Mexique**, pays sans aucun flux direct signalés par la séance précédente (le **Yémen** est reporté : aucun flux de média fiable et indépendant trouvé). **11 flux RSS directs** : BD 4 (Prothom Alo English lu depuis la séance ; Bangla Tribune, Jago News 24, Dhaka Post en bengali), MX 7 (Reforma, El Norte, El Informador, SinEmbargo, El Diario de Juárez, El Siglo de Torreón, Mexico News Daily) ; **tri de la presse** : balaceras, exécutions, enlèvements (« Secuestran a 10 personas »), assassinats d'élus et fosses clandestines du Mexique ; incendies volontaires des hartals et lynchages du Bangladesh ; bengali : tués par balles « গুলিতে », lynchage « গণপিটুনি », tués à la machette, blessés (v0.187). 11 sources : presse Asie 4, presse Amérique latine 7 | « Séance autonome 2026-12-23 : couverture pilotée Bangladesh et Mexique » |
| 23/12/2026 (2 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr refusée à la séance) : **Pakistan** (suite du tableau du 20/12, hors d'Europe), **Nigeria** (1 flux direct) et **Haïti** (aucun), pays à risque élevé. **14 flux RSS directs** : PK 5 (Express Tribune et Dawn Balouchistan lus depuis la séance ; Frontier Post, Independent Urdu, Arab News Pakistan), NG 5 (Vanguard, Daily Post, Channels TV, Guardian Nigeria, Leadership), HT 4 (Le Nouvelliste, HaïtiLibre, Juno7, Haitian Times) ; **canal Telegram Punch** (NG, officiel) ; **tri de la presse** : 13 titres graves qui passaient à travers (bandits, ISWAP, Fitna al-Khawarij, gangs armés d'Haïti, Viv Ansanm ; ourdou : agents tués « شہید », attaques de drone, groupes interdits, bilans chiffrés). Écartés : Telegram de The Balochistan Post (relais de séparatistes armés), Punch et Daily Trust en RSS (pas de flux publié), Rezo Nòdwès (pas de flux) (v0.186). 15 sources : presse Asie 5, presse Afrique 5 (+ Telegram 1), presse Amérique latine et Caraïbes 4 | « Séance autonome 2026-12-23 : couverture pilotée Pakistan, Nigeria, Haïti » |
| 22/12/2026 (12 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr refusée à la séance) : suite d'après le tableau du 20/12, **Afghanistan** (6e), **Éthiopie** (7e) et **Niger** (10e ; Australie et Irlande laissées, presse anglophone déjà dense). **12 flux RSS directs** : AF 4 (Pajhwok, Amu TV, Rukhshana, Zan Times), ET 3 (Ethiopia Insight, Zehabesha, The Reporter), NE 1 (Aïr Info), services BBC sans pays par défaut 4 (pachto, amharique, oromo, haoussa) ; **canal Telegram Borkena** (ET, vérifié) ; **tri de la presse** : groupes armés d'Éthiopie et d'Afghanistan (Fano, OLA, Taliban fighters, NRF, ISKP), amharique (tués, morts, militants, bilans chiffrés), oromo nouvelle langue. Écartés : VOA amharique (figé en 2025), Telegram d'Ethiopia Insight (figé en 2021), Ariana News (domaine changé), Gandhara/RFE-RL (redirigé). Aucun flux n'a pu être ouvert depuis la séance : la veille des sources les contrôlera (v0.171). 13 sources : presse Afrique 7 (+ Telegram 1), presse Asie 5 | « Séance autonome 2026-12-22 : couverture pilotée Afghanistan, Éthiopie, Niger » |
| 22/12/2026 (2 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr refusée à la séance) : suite notée le 21/12, **Cameroun** (aucune source propre) et **Chine**. **9 flux RSS directs** : CM 4 (Mimi Mefo Info, Cameroon News Agency, Journal du Cameroun, Le Bled Parle EN), CN 2 (China Digital Times, Sixth Tone), chinois sans pays par défaut 2 (BBC 中文, RFI 中文), HK 1 (HKFP) ; **tri de la presse** : crise anglophone du Cameroun (« Separatist fighters », « Amba boys », « abduct ») et bilans en chinois (死亡, 遇难, « 5人死亡 »). Seuls BBC 中文, RFI 中文 et HKFP ont pu être lus depuis la séance : les 6 autres seront contrôlés par la veille des sources (v0.170). 9 sources : presse Afrique 4, presse Asie 5 | « Séance autonome 2026-12-22 : couverture pilotée Cameroun et Chine » |
| 21/12/2026 (12 h 36) | couverture pilotée, axe B | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). **Tableau de couverture lu pour la première fois** (`couverture.js` du 20/12) : Iran (91 incidents en 30 j pour 208 en moyenne), Mali (31 pour 68), Burkina Faso (2 pour 53). **11 flux RSS directs** : BF 6 (Burkina24, Faso7, Studio Yafa, Le Pays, Minute.bf, Libreinfo), ML 2 (Bamada.net, Mali Tribune), IR 3 (IranWire, Iran International en persan, Amwaj) ; **tri de la presse en persan** : tués, blessés, bombe, kamikaze, explosion, bilans en chiffres persans (« ۱۲ نفر کشته ») ; canal Telegram `iranwire` retiré (ce n'était pas IranWire). Écartés : 14 sites (flux refusés, robots.txt illisible, pas de flux, flux figés ; HRANA : fiches centrées sur des personnes) (v0.168). 11 sources : presse Afrique 8, presse Moyen-Orient 3 | « Séance autonome 2026-12-21 : couverture pilotée Iran, Mali, Burkina Faso » |
| 21/12/2026 (2 h 36) | axe A/C | P0 du 15/12 : aucune ligne 🤖 ouverte (n° 19 attend Stef). Tableau de couverture non lu (adresse angor.fr refusée à la séance). Sources « à faire » du 20/12 traitées : **BleepingComputer et SecurityWeek** (cyber, Fil, titres d'incident seulement), **Outbreak News Today** (santé, preuves de `EPIDEMIE_DEPLACEMENTS`), canal Telegram du New Straits Times (Malaisie, candidat) ; écartés : Safety4Sea (pas de flux), Splash247 (flux non vérifiable), CERT.br (pas d'alertes), ASN (abonnement) (v0.166). 4 sources : cyber 2, santé 1, presse Asie 1 | « Séance autonome 2026-12-21 : presse spécialisée cyber et santé » |
| 18/12/2026 (12 h 36) | axe B/C | P0 du 15/12 : toujours aucune ligne 🤖 ouverte. 15 médias ajoutés (21 entrées) : **11 territoires habités qui n'en avaient aucun** (MP, AS, VI 2, CW, AW, SX, MF 3, WF 2, PM 2, CK 2, NU) et GD, VC, FM, MH (3 médias chacun) ; test « chaque code du catalogue est un pays connu ». **Maladies reconnues en 8 langues de plus** (`dedupe.DISEASES` : arabe, russe, chinois simplifié, japonais, hindi, allemand, indonésien, turc) et faux sens corrigé (« meningkat » lu comme méningite) (v0.140). Tableau de couverture non lu (adresse angor.fr refusée à la séance) : pays choisis d'après le nombre de médias du catalogue | « Séance autonome 2026-12-18 : 15 médias pour 15 territoires et petits pays, maladies en 8 langues » |
| 18/12/2026 | n° 86 (suite) | P0 du 15/12 : plus aucune ligne 🤖 ouverte (n° 19 « plateau pilote » attend Stef). **Date du fait pour GDELT** (`SQLDATE` → `date`, `reported`, `dating` « gdelt ») (v0.130). 10 médias ajoutés (14 entrées : BB, BS 2, BT, DM 2, KN 2, SC ; Asia Pacific Report pour KI, NR, PW, TV, VU) ; tableau de couverture non lu (adresse angor.fr refusée à la séance) : pays choisis parmi ceux qui n'avaient que 3 médias | « Séance autonome 2026-12-18 : date du fait pour GDELT et 10 médias pour 11 petits pays » |
| 17/12/2026 (12 h) | P0 n° 10 | **Import des sites en CSV** : contrôle, aperçu, homonymes, doublons, centre-ville hors ligne (monde), adresses françaises par l'IGN une fois déclaré (v0.104). 11 médias ajoutés (AG, CV, GU, KY, MU, SB, ST, SZ, TL, WS) ; tableau de couverture non lu (adresse angor.fr refusée à la séance) | « Séance autonome 2026-12-17 : import des sites en CSV (P0 n° 10) » |
| 17/12/2026 | P0 n° 9 | **Alertes près des sites, par compte** : e-mail, gravité minimale et familles de risque, communes à Teams, Slack et au webhook (v0.100). 11 médias africains ajoutés (CG, DJ, GM, GW, KM, LS) ; tableau de couverture non lu (adresse angor.fr refusée à la séance) | « Séance autonome 2026-12-17 : alertes près des sites par e-mail (P0 n° 9) » |
| 16/12/2026 (12 h) | P0 n° 6 | **Jeu de test de 100 fiches**, partie Claude : tirage varié, classeur Excel à corriger, import contrôlé, mesure par le robot (une ligne par mois), rubrique de la page « Fiabilité mesurée » (v0.84). Reste la relecture par Stef (≈ 1 h). Aucune source ajoutée | « Séance autonome 2026-12-16 : jeu de test de 100 fiches relues à la main (P0 n° 6) » |
| 16/12/2026 | P0 n° 3 | **Teams, Slack, webhook** : un canal par compte (« Mon compte »), alertes graves près des sites et « Mon briefing », message de confirmation, état du dernier envoi, adresse gardée secrète (v0.83). Aucune source ajoutée | « Séance autonome 2026-12-16 : alertes et synthèse dans Teams, Slack ou un webhook (P0 n° 3) » |
| 15/12/2026 (12 h) | P0 n° 2 | Synthèse programmée : « Mon briefing » par e-mail, chaque matin ou chaque lundi, réglage par compte, désactivé par défaut (v0.79). Ligne 4 (veille des sources) : PR n° 57, fusionnée (v0.78). Aucune source ajoutée | « Séance autonome 2026-12-15 : synthèse programmée par e-mail » |
| 15/12/2026 | P0 n° 4 | **Veille des sources** (plan qualité du 15/12, ligne 4) : sources jamais réussies, en échec, vides ou muettes depuis 3 jours (ou 3 fois leur rythme habituel), indicateurs jamais chargés (PAM) → rubrique « À réparer ou désactiver » d'« État des sources » et message du lundi à Stef ; alertes saisonnières exclues du « muette » (`QUIET_OK`) (v0.78). Lignes 2 et 3 (synthèse par e-mail, webhooks) laissées : elles touchent « Mon compte » et Supabase, refondus par la PR n° 56 encore ouverte | « Séance autonome 2026-12-15 : veille des sources (P0 n° 4) » |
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

**À contrôler après la fusion des v0.206 à v0.208 (26/12/2026)** : dans le journal de collecte, les lignes « Doublons », « Qualité des
fiches », « JMA », « NL-Alert » et « Alertswiss ». Avant : 952 fiches de presse sur 1 171 n'avaient qu'une source (4 jours). Regarder
20 fiches d'au moins 4 sources : si deux faits distincts sont réunis, ajouter la paire à `tests/recoupement_2026-12-26.json` puis régler
`veille/dedupe.py` (`python tools/eval_recoupement.py --erreurs` ; la précision passe avant le rappel). Ne pas remettre : ODIN (figé),
DGT Espagne (erreur 502 le 26/12), Autobahn (surtout des travaux programmés).

**Sources refusées (v0.200, 25/12/2026)** : ne pas remettre un flux dont `_disabled` dit « robots.txt » ou « refuse le robot (403) » sans
nouvelle preuve ; avant d'ajouter un flux, vérifier le robots.txt du site (10 des 33 flux ajoutés du 22 au 25/12 étaient interdits).

**Veille des sources (v0.78) – à faire au début de chaque séance autonome** : lire la rubrique « À réparer ou
désactiver » d'« État des sources » (ou le message du lundi transmis par Stef). Pour chaque source signalée : la réparer
(adresse, format, robots.txt) avec un test sur une réponse simulée, ou la désactiver (`"enabled": false`) avec un motif
daté dans `"_disabled"`. Une alerte saisonnière signalée à tort comme muette va dans `QUIET_OK`
(`veille/source_watch.py`).

**Couverture pilotée (v0.88) – juste après, à chaque séance autonome** : récupérer https://angor.fr/data/couverture.js
(WebFetch, fichier public publié par le robot), l'enregistrer, puis `python tools/couverture.py <fichier> --top 3`. Pour
ces 3 pays, chercher des sources officielles (police, protection civile, ministères) ou locales (presse régionale,
agences) dans la langue du pays ; ajouter les médias à `config/press_outlets.json` ou un connecteur (robots=True,
licence vérifiée dans `config/legal.json`, test sur une réponse simulée). Une ligne par pays traité dans le tableau des
séances. Si le fichier est inaccessible (avant la première collecte en v0.88), passer à la suite.
Bilan du 21/12 (12 h 36, v0.168) : fichier lu (WebFetch) ; Iran, Mali, Burkina Faso traités (11 flux RSS, persan dans le
tri). Suite pour la prochaine séance : 4e et 5e du tableau, **Cameroun** (aucune source propre) et **Chine** ; pour le
Burkina Faso (2 incidents pour 53 en moyenne), vérifier aussi dans « État des sources » que les requêtes Google News
`site:` du catalogue répondent (la chute est trop forte pour un simple manque de médias).
Bilan du 22/12 (2 h 36, v0.170) : fichier non lu ; Cameroun et Chine traités (9 flux RSS, crise anglophone et chinois
dans le tri). Suite : relire le tableau (6e pays et suivants) ; vérifier dans « État des sources » que les 6 flux non
lus depuis la séance (`mimi_mefo`, `cna_cameroon`, `journal_du_cameroun`, `lebledparle_en`, `china_digital_times`,
`sixth_tone`) répondent, sinon les réparer ou les désactiver ; pistes Chine non faites : presse de Chine continentale
en chinois (澎湃新闻, 新京报 : flux à trouver), Caixin Global.
Bilan du 22/12 (12 h 36, v0.171) : fichier non lu ; Afghanistan, Éthiopie, Niger traités (12 flux RSS + Telegram
Borkena ; amharique, oromo et groupes armés dans le tri). Suite : relire le tableau (Australie, Irlande, Pakistan,
Royaume-Uni, Canada restent du tableau du 20/12) ; vérifier dans « État des sources » les 12 flux v0.171, tous écrits
sans avoir pu être ouverts (adresses WordPress ou BBC standard) : réparer ou désactiver ceux en échec ; pistes non
faites : ActuNiger et Tamtaminfo (Niger, CMS et flux à trouver), Addis Standard (403 aux machines de GitHub : essayer
son canal Telegram s'il est officiel), Hasht-e Subh (8am.media, flux persan à trouver), Ariana News (nouveau domaine
ariananews.co à confirmer).
Bilan du 23/12 (2 h 36, v0.186) : fichier non lu ; Pakistan, Nigeria, Haïti traités (14 flux RSS + Telegram Punch ;
bandits, ISWAP, gangs d'Haïti et ourdou dans le tri). Suite : relire le tableau ; vérifier dans « État des sources » les
12 flux v0.186 non lus depuis la séance (tous sauf `tribune_pk` et `dawn_balochistan`) ; pistes non faites : créole
haïtien comme langue du tri (Rezo Nòdwès, AyiboPost en kreyòl : « touye », « atake », « kidnape » ; attention aux mots
courts ambigus comme « bandi », qui veut dire « appels d'offres » en italien), flux RSS de Punch et de Daily Trust
(adresse à trouver sur le PC), rubriques régionales de Dawn (Khyber Pakhtunkhwa) si elles existent, autres pays du
tableau à faible couverture directe : Bangladesh, Mexique, Yémen (aucun flux direct le 23/12).
Bilan du 23/12 (12 h 36, v0.187) : fichier non lu ; Bangladesh et Mexique traités (11 flux RSS ; balaceras, fosses
clandestines, lynchages et bengali dans le tri). Suite : relire le tableau ; vérifier dans « État des sources » les 10
flux v0.187 non lus depuis la séance (tous sauf `prothomalo_en`) ; pistes non faites : **Yémen** (Al-Masdar Online,
Aden al-Ghad, South24, Yemen Monitor : adresses de flux à trouver sur le PC ; écarter Saba et les sites houthis ou
partisans), The Daily Star et Dhaka Tribune (pas de flux public trouvé, Dhaka Tribune refuse les robots), Animal
Político, Zeta Tijuana, Ríodoce et Noroeste (flux à trouver) ; affrontements politiques au Bangladesh (« clash … leaves 1
dead » reste hors carte : « clash » seul est trop ambigu, sport et diplomatie).

Bilan du 24/12 (2 h 36, v0.188) : fichier non lu ; pays choisis par le décompte des flux directs de
`config/sources.json` (pays à risque élevé sans aucun flux : YE, SS, LY, LB, PS, CF, TD, EC, HN, SV, UG, TZ, ID…).
Soudan du Sud, Libye, Tchad traités (8 flux RSS lus depuis la séance ; razzias de bétail et forces armées du Soudan du
Sud, conflits agriculteurs-éleveurs du Tchad dans le tri ; dates sans fuseau de LANA corrigées). Suite : relire le
tableau ; prochains pays sans flux direct : **République centrafricaine** (Radio Ndeke Luka, Corbeau News : flux à
trouver), **Liban**, **Territoires palestiniens**, **Équateur**, **Honduras**, **Salvador** ; pistes non faites : Radio
Tamazuj (flux à trouver sur le PC), Libya Observer et Al Wasat (« Generate RSS » chez Feedspot : pas de flux public
trouvé), noyades de migrants au large de la Libye (« Migrant boat capsizes off Libya, 40 missing » reste hors carte :
aucune famille « accident maritime » dans le tri ; à décider avec la famille migrations du plan).

Bilan du 01/01/2027 (12 h 36, v0.223) : fichier non lu ; Arabie saoudite, Papouasie-Nouvelle-Guinée et Sierra Leone traitées (11 flux, Asia Pacific Report seul lu depuis la séance ; combats tribaux, interceptions de missiles et de drones, MERS-CoV dans le tri). Suite : vérifier dans « État des sources » les 11 flux v0.223 (surtout les 4 flux saoudiens : Arab News répondait 403 aux serveurs GitHub, le même refus est possible ; repli prévu pour Okaz : `rssFeed/0`) ; pistes non faites : violences liées aux accusations de sorcellerie en PNG (souvent un seul mort : hors carte comme ailleurs), « raskols » (gangs de Port Moresby), incendies de marchés de Freetown (aucune famille « incendie urbain », à décider avec Stef), Sierra Leone News Agency (flux à trouver sur le PC), The National (PNG) ; **action de Stef** (toujours en attente) : crédit allAfrica dans `config/legal.json` (déjà demandé pour les autres pays, s'applique aussi à la Sierra Leone) ; prochains pays sans flux direct : Honduras, Territoires palestiniens, Centrafrique, Yémen, Érythrée (reportés), puis Liberia, Zambie, Malawi, Laos, Philippines (1 seul, Inquirer), Népal (1 seul).

Bilan du 01/01/2027 (2 h 36, v0.222) : fichier non lu ; Thaïlande, Malaisie et Viêt Nam traités (12 flux, aucun lu depuis la séance ; rangers et volontaires de défense du Sud thaïlandais, BRN, Abu Sayyaf, « bomb kills », crues et typhons en vietnamien dans le tri). Suite : vérifier dans « État des sources » les 12 flux v0.222 (surtout `tuoitrenews_vn`, le site a changé de domaine, `vnexpress_en_vn`, adresse vue sur un miroir, et `pattayanews_th`, adresse WordPress déduite) ; pistes non faites : incendies meurtriers d'immeubles et de bars (« Pub fire kills 13 in Chonburi », « Cháy nhà trọ … 4 người tử vong » restent hors carte : aucune famille « incendie urbain » dans le tri, à décider avec Stef), naufrages (« bot karam », « boat capsizes » : aucune famille « accident maritime »), enlèvement en mer écrit « seizes three crew » (lu comme une saisie), presse en thaï (Thairath, Matichon : flux à trouver sur le PC), Tuổi Trẻ et Thanh Niên en vietnamien ; **action de Stef** (toujours en attente) : crédits allAfrica et Agência Brasil dans `config/legal.json` ; BERNAMA demande un accord exprès pour toute reproduction (titre, chapeau et lien seulement : « à demander » au registre, comme toute la presse) ; prochains pays sans flux direct : Honduras, Territoires palestiniens, Centrafrique, Yémen, Érythrée (reportés), puis Arabie saoudite (Arab News seul, sans pays), Papouasie-Nouvelle-Guinée, Sierra Leone, Liberia, Zambie, Malawi, Laos, Philippines (1 seul, Inquirer), Népal (1 seul).

Bilan du 31/12 (12 h 36, v0.221) : fichier non lu ; Afrique du Sud, Brésil et Angola traités (11 flux, aucun lu depuis la séance ; pluies meurtrières, chacinas, opérations policières, assassinats et affrontements en portugais, fourgons blindés et violences xénophobes en anglais dans le tri). Suite : vérifier dans « État des sources » les 11 flux v0.221 (surtout `opais_ao`, deux domaines possibles, `campograndenews_br` et `allafrica_ao`, adresse construite sur le modèle documenté) ; **à décider avec Stef** : les incendies de bus sans victime par les factions (« Facção criminosa incendeia ônibus », comme « queman bus » en espagnol, restent hors carte) ; pistes non faites : explosions de dépôt d'armes en portugais (« Explosão em paiol mata três » reste hors carte, l'anglais passe), accidents de car (« Ônibus tomba e deixa 10 mortos », aucune famille « accident de la route » dans le tri), g1 et Estadão (flux de rubrique à trouver sur le PC), ANGOP (agence angolaise, flux à trouver) ; **action de Stef** (toujours en attente) : le crédit allAfrica dans `config/legal.json` (14 flux allAfrica actifs désormais) et le crédit « Agência Brasil » ; prochains pays sans flux direct : Honduras, Territoires palestiniens, Centrafrique, Yémen, Érythrée, puis Thaïlande, Malaisie, Viêt Nam, Arabie saoudite, Papouasie-Nouvelle-Guinée, Sierra Leone, Liberia, Zambie, Malawi.

Bilan du 31/12 (2 h 36, v0.220) : fichier non lu ; Burundi, Rwanda et Madagascar traités (11 flux, aucun lu depuis la séance ; dahalo, Imbonerakure, pluies meurtrières en anglais et feux de brousse dans le tri). Suite : vérifier dans « État des sources » les 11 flux v0.220 (surtout `lexpress_mg`, flux Atom de Blogger, `madagascartribune_mg`, flux SPIP, et `allafrica_bi`, `allafrica_rw`, `allafrica_mg`, adresses construites sur le modèle documenté) ; pistes non faites : Iwacu en français (`iwacu-burundi.org/feed/`, à ouvrir sur le PC), The New Times et Kigali Today (flux à trouver sur le PC), Orange actu et Malagasy News (Madagascar), lynchages de la « vindicte populaire » (un seul mort : reste un fait divers, à décider avec Stef) ; **action de Stef** (toujours en attente) : le crédit allAfrica dans `config/legal.json` (13 flux allAfrica actifs désormais) ; prochains pays sans flux direct : Angola, Brésil, puis Honduras, Territoires palestiniens, Centrafrique, Yémen, Érythrée.

Bilan du 30/12 (12 h 36, v0.219) : fichier non lu ; Ghana, Guinée et Sénégal traités (11 flux RSS, aucun lu depuis la séance ; chefferies, conflits domaniaux, Casamance, vols à main armée, fièvres et manifestants tués dans le tri). Suite : vérifier dans « État des sources » les 11 flux v0.219 (surtout `aps_sn` et `lequotidien_sn`, adresses WordPress déduites, et `allafrica_gh`, `allafrica_gn`, `allafrica_sn`, adresses construites sur le modèle documenté) ; pistes non faites : Citi Newsroom et Graphic Online (Ghana, flux à trouver sur le PC), Africaguinee et Le Djely (Guinée), Seneweb, PressAfrik et Sud Quotidien (Sénégal) ; **à décider avec Stef** : une famille « accident maritime / migrations » pour les chavirements de pirogues (« Une pirogue de migrants chavire au large de Saint-Louis, 40 disparus » reste hors carte ; `veille/titres.py` a déjà le libellé « Accident maritime ou fluvial ») ; **action de Stef** : ajouter le crédit allAfrica dans `config/legal.json` (entrée exacte dans la PR n° 199 ; 10 flux allAfrica actifs, aucun crédit) ; prochains pays sans flux direct : Burundi, Rwanda, Madagascar, Angola, Brésil, puis Honduras, Territoires palestiniens, Centrafrique, Yémen.

Bilan du 30/12 (2 h 36, v0.218) : fichier non lu ; Bénin, Togo et Côte d'Ivoire traités (8 flux RSS, aucun lu depuis la séance ; engins explosifs, mines, coupeurs de route, « non identifiés », pluies diluviennes et éboulements dans le tri). Suite : vérifier dans « État des sources » les 8 flux v0.218 (surtout les 3 flux `allafrica_bj`, `allafrica_tg`, `allafrica_ci`, adresses fr.allafrica.com construites sur le modèle documenté, et `connectionivoirienne_ci`, adresse WordPress standard) ; pistes non faites : AIP et Fraternité Matin (Côte d'Ivoire, flux à trouver sur le PC), Banouto et La Nouvelle Tribune (Bénin, au catalogue seulement), Togo Presse (`togopresse.tg/feed/rss/` à ouvrir sur le PC) ; prochains pays sans flux direct : Ghana, Guinée, Sénégal, Burundi, Rwanda, Madagascar, Angola, Brésil (aucun flux direct le 30/12), puis Honduras, Territoires palestiniens, Centrafrique, Yémen.

Bilan du 29/12 (12 h 36, v0.217) : fichier non lu ; Mauritanie, Somalie et Syrie traitées (10 flux RSS, aucun lu depuis la séance ; engins piégés, bombes en bord de route, mines et restes explosifs, violences intercommunautaires, postes de sûreté attaqués et somali dans le tri). Suite : vérifier dans « État des sources » les 10 flux v0.217 (surtout `lecalame_mr`, flux Drupal « ?q=rss.xml », et `sana_sy`, adresse déduite « ?feed=rss2 ») ; pistes non faites : Alakhbar et Cridem (Mauritanie : flux à trouver sur le PC), Hiiraan Online, Garowe Online et Somali Guardian (`somaliguardian.com/feed/` dans le lien de Feedspot, à ouvrir sur le PC), Enab Baladi en arabe, North Press Agency (canal Telegram `npasyria` : à examiner) ; « مقتل منقبين عن الذهب » (orpailleurs tués, arabe) reste hors carte : « مقتل » seul n'est pas un mot de catégorie ; l'étiquette du jeu « gold » de « 2 Syrian soldiers injured in landmine explosion » (attaque) diffère désormais du tri (conflit armé), même famille violence ; prochains pays sans flux direct : **Honduras**, **Territoires palestiniens**, **République centrafricaine**, **Yémen**, puis **Érythrée**, **Guinée**, **Sénégal** (aucun flux RSS direct dans `config/sources.json` le 29/12, à confirmer dans le tableau).

Bilan du 29/12 (2 h 36, v0.216) : fichier non lu ; Liban, Jordanie et Irak traités (7 flux, Shafaq News et Jordan News lus depuis
la séance ; engins explosifs, drones et crues en arabe, heurts tribaux, obus de mortier et contrebandiers armés dans le tri).
Suite : vérifier dans « État des sources » les 5 flux v0.216 non lus (`ina_iq`, `alghad_jo`, `jo24_jo`, `naharnet_lb`,
`libnanews_lb`) ; pistes non faites : L'Orient-Le Jour / L'Orient Today et l'agence NNA (Liban : flux à trouver sur le PC),
Alsumaria (`www.alsumaria.tv/Rss/News/ar/48/`, adresse tronquée chez Feedspot, à ouvrir sur le PC), Ammon News
(`rss.php?type=news&id=78` : rubrique à confirmer), Roya News et Petra (Jordanie) ; « Army kills five drug smugglers » (chiffre
entre le verbe et le nom) reste hors carte ; **à décider par Stef** : les incendies meurtriers de bâtiments (« Hospital fire kills
12 in Dhi Qar ») restent hors carte, faute de famille « incendie » ou « accident » dans le tri (même question que les naufrages et
les accidents de la route) ; prochains pays sans flux direct : **Honduras**, **Territoires palestiniens**, **République
centrafricaine**, **Yémen**, **Mauritanie**, puis **Syrie** et **Somalie** (1 flux chacun).

Bilan du 28/12 (12 h 36, v0.215) : fichier non lu ; Algérie, Tunisie et Maroc traités (12 flux RSS, seul Mosaïque FM lu depuis la
séance ; feux de forêt, effondrements et mines en arabe, projectiles du Sahara occidental, Polisario et maquis jihadistes dans le tri).
Suite : vérifier dans « État des sources » les 12 flux v0.215 (surtout `tunisienumerique_tn`, adresse en « .xml », et `akhbarona_ma`,
« index.rss ») ; Algérie à compléter en arabe (El Khabar, Echorouk, Ennahar : flux à trouver sur le PC) et CAERT (Union africaine,
Alger : `www.caert.org.dz/feed/`, adresse déduite, à ouvrir sur le PC avant de l'ajouter) ; **à décider par Stef** : naufrages de
migrants (Sfax, Libye, Oran) et accidents de la route graves restent hors carte, faute de famille « accident maritime » ou
« transports » dans le tri ; prochains pays sans flux direct : **Liban** (adresse à trouver), **Honduras**, **Territoires
palestiniens**, **République centrafricaine**, **Yémen**, puis **Mauritanie**, **Jordanie**, **Irak**.

Bilan du 28/12 (2 h 36, v0.214) : fichier non lu ; Égypte, Cambodge et Nicaragua traités (14 flux RSS, aucun lu depuis la
séance ; véhicules renversés, engins explosifs et tirs en arabe, « ផ្ទុះ » khmer, tueries chiffrées en espagnol et massacres
avec bilan dans le tri). Suite : vérifier dans « État des sources » les 14 flux v0.214 (surtout `khmertimes_kh`, `camboja_kh`
et `confidencial_ni`, adresses WordPress déduites, et `dostor_eg`, `cairo24_eg`, adresses « rss.aspx ») ; khmer encore
mince (mines et engins non explosés : « គ្រាប់មីន » est lu par « ផ្ទុះគ្រាប់ », pas seul ; réunions sur les heurts encore
prises pour des heurts) ; prochains pays sans flux direct : **Algérie**, **Tunisie**, **Maroc**, **Liban** (adresse à trouver),
**Honduras**, **Territoires palestiniens**, **République centrafricaine**, **Yémen** ; Égypte à compléter (Youm7, Al-Masry
Al-Youm, Shorouk : flux à trouver sur le PC).

Bilan du 25/12 (12 h 36, v0.191) : fichier non lu ; Zimbabwe, Sri Lanka et Bolivie traités (10 flux RSS, aucun lu
depuis la séance ; embuscades, prises de terres armées, heurts avec la police, sabre et fusillades en tamoul dans le
tri). Suite : vérifier dans « État des sources » les 10 flux v0.191 (surtout `allafrica_zw` et `eju_bo`, adresses
déduites) ; le cinghalais n'est pas encore lu (Lankadeepa, Divaina : flux à trouver) ; Bolivie à compléter (Correo del
Sur, Opinión, El Deber, ABI : flux à trouver sur le PC) ; prochains pays sans flux direct : **Territoires
palestiniens**, **République centrafricaine**, **Yémen**, **Nicaragua**, **Cambodge**, **Égypte**, **Algérie**,
**Tunisie**, **Maroc** ; Honduras et Liban attendent une adresse de flux trouvée sur le PC.

Bilan du 25/12 (2 h 36, v0.190) : fichier non lu ; Ouganda, Tanzanie et Indonésie traités (12 flux RSS, dont 11
non lus depuis la séance, et le canal Telegram du Daily Monitor ; Papouasie, bombes et bilans en indonésien, razzias
karimojong, bilans en swahili dans le tri). Suite : vérifier dans « État des sources » les 12 flux v0.190 (surtout
`nilepost_ug` et `allafrica_ug`, adresses déduites) ; prochains pays sans flux direct : **Territoires palestiniens**,
**République centrafricaine**, **Yémen**, **Bolivie**, **Nicaragua**, **Zimbabwe**, **Sri Lanka**, **Cambodge**,
**Égypte**, **Algérie**, **Tunisie**, **Maroc** ; Honduras et Liban attendent une adresse de flux trouvée sur le PC.

Bilan du 24/12 (12 h 36, v0.189) : fichier non lu ; Équateur et Salvador traités (9 flux RSS répertoriés par Feedspot,
non lus depuis la séance ; prisons, groupes criminels équatoriens, sabotages à l'explosif, extorsion et blocages de routes
dans le tri). Suite : vérifier dans « État des sources » les 9 flux v0.189 ; prochains pays sans flux direct :
**Honduras** (La Prensa, El Heraldo, Proceso Digital, Criterio.hn : adresses de flux à trouver sur le PC), **Liban**
(L'Orient-Le Jour, NNA : flux à trouver), **Territoires palestiniens**, **République centrafricaine**, **Ouganda**,
**Tanzanie**, **Indonésie** ; pistes non faites : Primicias et Expreso (Équateur), La Prensa Gráfica et El Faro
(Salvador) n'ont pas de flux public répertorié.

**Sourcer au maximum (v0.97, consigne permanente de Stef du 16/12) – à chaque séance autonome** : plus on croise de
sources, plus l'information est rapide, juste et factuelle. Chaque séance, après la couverture pilotée, ajoute au moins
10 sources gratuites et vérifiables, en priorité pour les pays mal couverts et les régions où Angor manque de relais
locaux :
- canaux Telegram publics (`telegram` → `channels`), comptes Bluesky (`bluesky` → `accounts`), comptes Mastodon
  (`mastodon` → `accounts`, flux RSS du compte), chaînes YouTube d'information (`youtube` → `channels`, identifiant
  `UC…`), flux RSS de médias locaux (`rss` ou `config/press_outlets.json`), bulletins officiels (police, protection
  civile, santé, météo, cyber) ;
- marquer `"candidate": true` ce qui n'a pas pu être vérifié : le robot confirme ou met en sommeil tout seul ; relire
  dans le journal les canaux et comptes « mis en sommeil » et retirer ceux qui le sont deux fois de suite ;
- jamais de canal de belligérant ni de propagande (liste d'exclusion testée dans `tests/test_reseaux_sociaux.py`), jamais
  de source payante, jamais de contournement d'un robots.txt ou des conditions d'un service (pas de X, pas de Facebook) ;
- régénérer le registre des licences (`python -m veille.licences`) et noter dans le tableau des séances le nombre de
  sources ajoutées par famille.

**P0 – plan qualité et produit du 15/12/2026 (doc « Angor – analyse globale : clients, concurrence, donnée et
priorités »)**. Priorité absolue des séances autonomes ET interactives, dans cet ordre. Chaque ligne = une PR. Les lignes
marquées 🤖 peuvent être faites par une séance autonome seule ; 👤 demande une décision ou une action de Stef.
Idées reprises de World Monitor (code sous AGPL-3.0 : on reprend des IDÉES, jamais de code).

Sprint 1 (16 → 31 décembre)
1. ✅ v0.77 – Une note pays + tendance (Pulse fusionné) ; onglet Trafic retiré.
2. ✅ v0.79 (15/12, séance de 12 h) – **Synthèse programmée** (`veille/brief_mail.py`). Suite possible : heure et fuseau au
   choix, regroupement par situation (v0.75) dans l'e-mail, synthèse hebdomadaire de Stef (ligne 4). Demande d'origine : le briefing (v0.74) envoyé par e-mail (Brevo, secrets SMTP_*) chaque jour ou chaque
   semaine, par compte (préférence dans « Mon compte ») ; mêmes rubriques, liens vers la carte. Rien de nominatif.
3. ✅ v0.83 (16/12) – 🤖 **Teams, Slack, webhook** (`veille/webhooks.py`, `supabase/webhooks.sql`), un canal **par compte**. Suite
   possible : canal partagé par organisation, plusieurs canaux par compte, signature des messages du webhook libre. Demande
   d'origine : URL de webhook entrant par compte ou par organisation (Supabase, jamais dans le dépôt) ;
   alertes graves près des sites et synthèse ; message court + lien.
4. ✅ v0.78 – 🤖 **Veille des sources** : une source qui n'a jamais réussi, ou muette depuis 3 jours alors qu'elle produisait, est
   signalée dans « État des sources » et dans la synthèse hebdomadaire de Stef ; la séance autonome suivante la répare
   ou la désactive avec motif (cas d'école : prix du PAM jamais chargés).
5. ✅ v0.80 – 🤖 **Points chauds** (convergence, idée World Monitor) : pays où au moins 3 familles de signaux s'allument en 48 h
   (incidents de sécurité, cyber, infrastructures, avis officiel qui monte, chaîne de risque en pré-alerte) → rubrique
   du briefing et badge sur la carte, avec la liste des signaux.
6. 🤖 ✅ v0.84 (16/12) · 👤 **relecture à faire par Stef** – **Jeu de test de 100 événements** (`veille/jeu_test.py`,
   `tools/jeu_test.py`). Suite possible : refaire un tirage de 30 fiches par mois ; mesurer aussi l'IA sur ce jeu
   (`tools/eval_ia.py --jeu config/jeu_test.csv`, payant) ; ne jamais régler les mots-clés dessus. Demande d'origine :
   Claude tire 100 fiches variées (pays, langues, familles, sources) avec une
   pré-étiquette ; Stef corrige (≈ 1 h) dans un tableau ; mesure mensuelle automatique (tri, catégorie, gravité, lieu).
7. ✅ v0.82 – 🤖 **Page « fiabilité »** publique, générée par le robot : précision, détection, avance par chaîne (bilan des chaînes
   et onglet Bilan), résultats du jeu de test, erreurs comprises.
8. ✅ v0.81 – 🤖 **Palette Ctrl+K** (idée World Monitor) : une recherche unique pays, villes, événements, sites, chaînes, onglets.

Sprint 2 (janvier)
9. ✅ v0.100 (17/12) – 🤖 **Alertes par point d'intérêt côté serveur** (`veille/alertes_sites.py`), par compte (catégories, gravité
   minimale) ; e-mail et webhook. Suite possible : heures calmes, gravité et familles par site ordinaire (un point d'intérêt les a déjà).
10. ✅ v0.104 (17/12) – 🤖 **Import des sites en CSV** (`docs/import-sites.js`), avec contrôle et aperçu avant import. Suite possible :
    adresses hors de France (aucun service gratuit retenu : le service public Nominatim limite les envois en nombre), familles de risque par point d'intérêt, export CSV.
11. ✅ v0.101 – 🤖 **Seconde lecture par l'IA** des fiches graves (gravité ≥ 3) non recoupées : relecture du résumé de l'article,
    gravité et lieu corrigés ; plafond de dépense ; mesure de l'effet sur le jeu de test.
12. ✅ v0.99 – 🤖 **Lieu tiré de l'article** : pour les fiches placées au centre du pays, extraire la ville citée (IA légère ou
    dictionnaire des villes) ; part des fiches « pays seul » suivie comme indicateur.
13. ✅ v0.85 – 🤖 **Alertes de seuil** (idée World Monitor) : un pays suivi dont la note change ou dont la tendance passe « en hausse »
    → e-mail ou webhook.
14. ✅ v0.86 – 🤖 **Brief pays en un clic** (idée World Monitor) : frise des 7 derniers jours dans la fiche pays + synthèse rédigée
    par le relais IA (tâche « brief » existante), en citant les sources.
15. ✅ v0.87 – 🤖 **Profils d'affichage** (idée World Monitor « variantes ») : « Plateau », « Sûreté des sites », « Voyageurs » :
    onglets, calques et rubriques du briefing adaptés ; les autres onglets derrière « Plus ».
16. ✅ v0.88 – 🤖 **Couverture pilotée** : chaque séance autonome commence par les 3 pays suivis les moins couverts (tableau de
    couverture) et leur cherche des sources officielles ou locales.

Sprint 3 (février)
17. ✅ v0.92 – 🤖👤 **File de validation de l'analyste** : fiches graves non recoupées d'abord, pré-triées par l'IA, délai cible ;
    objectif : moins de 15 min par jour pour Stef.
18. ✅ v0.93 – 🤖 **Vie d'une situation** : mises à jour, statut « en cours / terminée », bilan ; une fiche ne fait plus que vieillir.
19. 👤🤖 **Plateau pilote** : import de l'historique KPI, onglet Bilan, recalage des seuils des faisceaux ; point juridique
    (contrat de travail, conflit d'intérêts) AVANT tout contact.
20. ✅ v0.98 (adaptée à un outil interne : exports CSV, JSON, RSS dans le navigateur, llms.txt) – 🤖 **Flux ouverts** (idée World Monitor) : JSON et RSS par pays (titres, liens, cotes ; licences respectées) et un
    `llms.txt` décrivant les données ; export CSV du bilan des anticipations pour les plateaux.
21. ✅ v0.94 (👤 décisions d'achat à prendre : Open-Meteo, Cloudflare Radar) – 🤖👤 **Registre des licences** : pour chaque source, usage commercial oui / non / à demander (`config/legal.json`) ;
    mode « commercial » qui coupe les sources non autorisées ; Stef décide des achats (météo, ACLED).

Mars : vente (👤 CGV, grille de prix, 3 à 5 bêta-testeurs, micro-entreprise) – phase 3 du plan d'affaires.

Gardé pour la suite (après le P0) : PWA hors ligne (✅ v0.105 : bandeau, pages installées d'avance), IA locale dans le navigateur, interface en plus de langues, NOTAM FAA
(demande d'accès par e-mail à la FAA), et tout ce qui suit ci-dessous (P0 précédents terminés, P1 benchmark UX
terminé, sources P1, chaînes P2).

**P0 – chantiers de Stef (14/12/2026), dans cet ordre**
3. ✅ **Fait en v0.66** – Liste de diffusion e-mail à la place du groupe Telegram (générale + une par plateau), avec retour
   en un clic par plateau (« utile, on a agi » / « déjà su » / « pas pertinent » + impact constaté), table
   `ops_signal_feedback`. Reste côté Stef : relancer `coordination.sql`, configurer l'envoi (Brevo), remplir les listes.
1. ✅ **Fait en v0.68 et v0.70** – Bilan des anticipations. v0.68 : vérification automatique assainie (flux routiers,
   manques de gravité élevée). v0.70 : chaque signal d'anticipation reçoit, après sa période, son bilan écrit par le
   robot (`veille/coordination_bilan.py`) : événement constaté ou non (registre des chaînes, ou incidents constatés),
   impact mesuré sur les KPI de chaque plateau (pic comparé aux 3 semaines précédentes), avance ; onglet « Bilan » de
   Coordination avec les retours des plateaux, taux par faisceau et par plateau. v0.73 : les hausses mesurées
   nourrissent l'apprentissage des hausses attendues. ✅ v0.102 : export CSV pour les plateaux (onglet Bilan).
2. **Sources, recoupement et méthode** : ✅ v0.71 pondération apprise de chaque source (recoupements, démentis ;
   poids dans la note pays, lettre ajustée). ✅ v0.103 : recalage des seuils des faisceaux proposé dans l'onglet Bilan
   (appliqué par l'administrateur ; les chaînes se recalent seules depuis la v0.35) ; ✅ document de méthode « Angor – méthode d'évaluation du risque et de l'impact »
   (Claude Doc du 15/12, copie Word dans « Documentation Projet Stefan\En cours »). ✅ v0.70 : alertes de l'OMS à plusieurs pays (« Democratic Republic of the Congo, Kenya
   and Nigeria ») désormais lues, un événement par pays.


**P1 – chantiers UX et analyse (benchmark du 05/12/2026, doc « Angor – benchmark UX, analyse et performance »)**.
Principe : chaque chantier doit alléger la lecture de l'outil (trier, regrouper, accélérer), pas ajouter des écrans.
Ordre conseillé : 1 et 2 d'abord (quelques jours chacun), puis 3, 4 et 5, qui forment ensemble le « briefing du matin ».
1. ✅ **Fait en v0.48 (PR « Chargement par période et contexte du lieu »)** – **Chargement par période** (effort faible) : publier les 24 dernières heures dans un petit fichier chargé d'abord,
   le reste (7 jours, 30 jours, archives) à la demande quand l'utilisateur élargit la période ; mesurer le poids et le
   temps d'affichage avant et après (ordinateur et mobile).
2. ✅ **Fait en v0.48** – **Contexte du lieu** (effort faible) : dans la bulle d'un événement, les sites et trajets du client à moins de X km
   (distance affichée) et ce qui s'est passé au même endroit sur 30 jours (nombre et catégories, lien vers la liste).
3. ✅ **Fait en v0.74** – **Mon briefing** (effort moyen) : une page « ce qui a changé depuis votre dernière visite » pour les sites, trajets et
   pays suivis (nouveaux événements, niveaux de risque qui bougent, avis officiels nouveaux ou levés), à la place du
   Fil complet ; date de dernière visite gardée sur l'appareil.
4. ✅ **Fait en v0.75** – **Pertinence et situations** (effort moyen) : regrouper les articles d'un même événement en une seule « situation »
   (s'appuyer sur le rattachement des doublons existant) et trier par distance aux sites du client puis par gravité.
5. ✅ **Fait en v0.76** – **À venir et « Que faire », fusionné avec le Travel buddy** (décision de Stef, 05/12) : les événements annoncés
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
- ✅ v0.106 (mesure en place, carte « Langues des preuves » de la page Fiabilité ; lire les chiffres fin décembre) –
  mesurer en production, après 2 semaines, la part des confirmations obtenues par un mot non anglais ou non français
  (preuves du registre) ; si elle reste nulle pour une langue, c'est que la presse de cette langue manque (axe C) ;
- sources encore à trouver : MARAD/MSCI (avis maritimes américains : abonnement GovDelivery, pas de flux RSS public
  trouvé le 03/12 ; fait depuis en v0.39), NGA ASAM (fait le 04/12, PR n° 16 ; l'API `msi.nga.mil` répond 503 aux machines de GitHub depuis
  novembre selon un autre projet public), CERT hors d'Europe (CCCS Canada et JPCERT en v0.42 ; ACSC Australie et HKCERT
  faits le 07/12 ; restent CSA Singapour, CERT-In, NCSC Nouvelle-Zélande : pas de flux RSS public trouvé le 07/12).
- Compteur des sources ajoutées par les séances : **Monde (zones de conflit hors d'Europe : Moyen-Orient, Afrique,
  Amérique latine) : +1, EASA CZIB (03/12)** ; à reporter dans le tableau par région de la PR Cloudflare Radar.

- n° 86 – Datation des incidents : ✅ v0.123 (17/12, demande de Stef). Suite : après une semaine de production, lire
  la ligne « Datation » du journal ; si les désaccords texte/IA dépassent 10 % des articles redatés, relire 20 cas et
  corriger le lexique de `veille/datation.py`. ✅ v0.130 : les fiches GDELT avaient le même défaut (date de lecture de
  l'article) ; elles prennent désormais le jour `SQLDATE`. Suite : après une semaine, compter les fiches GDELT
  redatées (`dating.basis == "gdelt"`) ; si la part dépasse 30 %, vérifier sur 10 cas que `SQLDATE` n'est pas
  lui-même la date d'un article ancien repris.

- n° 87 – Anticipation par plateau (demande de Stef, 18/12) : ✅ v0.124 pages en anglais en ligne, ✅ v0.125 onglets du
  back-office regroupés et import des KPI dans la Coordination, ✅ v0.126 fenêtre « Plateau » (adresses, types de risque,
  zones), ✅ v0.127 envoi du robot selon le profil, ✅ v0.128 Rapports & Analytics par plateau, ✅ v0.129 langue des
  e-mails par liste. Suite proposée à Stef (attend son avis) : niveau « à surveiller » envoyé en option à un plateau ;
  récapitulatif hebdomadaire par plateau ; rappel automatique d'une pré-alerte restée sans retour ; régions françaises
  dans les zones.

**P2**
- n° 82 – Chaînes, étape 4 : outil de calibration ONISR en PR n° 5 (séance interactive) ; ensuite proposer les nouvelles
  hausses d'après le rapport, puis CatNat (habitation) et BDIFF (feux).
- n° 83 – Chaînes, étape 5 : échelle mondiale. **Attend la fusion de la PR de l'étape 2.**
- n° 21 – Tendances régionales, une région par séance : ✅ `mena` (v0.109, 17/12), ✅ `sas` (v0.111), ✅ `sea` (v0.112), ✅ `cafr` (v0.114), ✅ `safr` (v0.115), ✅ `eas` (v0.116), ✅ `eeca` (v0.118), ✅ `cam` (v0.119), ✅ `sam` (v0.120), ✅ `nam` (v0.121), ✅ `bal` (v0.122), ✅ `ceu` (v0.137), ✅ `neu` (v0.138), ✅ `oce` (v0.139) ; toutes les régions sont faites.
- Catalogue des médias, suite (v0.140) : territoires encore sans média : Saint-Barthélemy, Anguilla, Montserrat,
  îles Vierges britanniques, îles Turques-et-Caïques, îles Malouines, Sainte-Hélène, Norfolk, Jersey, Guernesey, île de
  Man, îles Féroé, Åland, Sahara occidental, Somaliland (médias indépendants à vérifier), Chypre du Nord. Pays à
  3 médias restants : Sainte-Lucie, Brunei, Bermudes, Groenland (hors Europe d'abord).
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
- Sources hors météo (balayage du 20/12, v0.159, demande de Stef « il nous manque le reste ») : ✅ ambassades des
  États-Unis (86 pays), InSight Crime EN/ES, The Defense Post, Long War Journal, gCaptain, Maritime Executive, The Record.
  Suite : (1) après une semaine, lire le journal « Ambassades des États-Unis » : retirer de `posts` les hôtes mis de côté
  en permanence (403 ou adresse absente) ; (2) pistes écartées le 20/12 : ransomware.live (CGU : usage commercial interdit
  sans accord écrit, redistribution interdite), DataBreaches.net et Aviation Herald (robots.txt), OSAC et OFAC (ni RSS
  ni API ; OFAC : abonnement e-mail seulement), Eurasianet, The Diplomat, Critical Threats, Hazardex (refus des robots
  de vérification : à retester depuis GitHub), OMS AFRO (flux d'urgences arrêté en 2025), SATP (pas de flux, page
  « latest » figée en 2018), MOFA Japon (flux de 5 éléments en japonais, noms de pays japonais absents de
  `country_names.json`) ; (3) à faire : ReliefWeb (nom d'application gratuit à demander par Stef, voir sources.json).
  ✅ v0.166 (21/12) : BleepingComputer, SecurityWeek, Outbreak News Today ; Safety4Sea écarté (pas de flux RSS propre) ;
  Splash247 : adresse du flux à vérifier sur le PC (`https://splash247.com/feed/`, puis robots.txt) avant de l'ajouter.
  Suite : après une semaine, lire dans « État des sources » si `securityweek` et `outbreak_news_today` (FeedBurner) sont
  refusés par le robots.txt de feeds.feedburner.com ; si oui, essayer `securityweek.com/feed/` et
  `outbreaknewstoday.com/feed/` (flux WordPress du site).
  Couverture pilotée du 20/12 au soir (v0.160 à v0.163) : 13 pays de `couverture.js` (+100 médias),
  24 pays à 5 médias ou moins (+58), éditions Google News voisines (Sahel, Éthiopie, Cameroun, Afghanistan, Chine),
  9 comptes Bluesky et 3 chaînes YouTube candidats. Piste à proposer à Stef : jeton gratuit de l'API UCDP (en-tête
  `x-ucdp-access-token`, à demander aux mainteneurs) pour les événements « candidats » mensuels géolocalisés (Sahel,
  Éthiopie, Afghanistan, Pakistan) ; vérifier d'abord que l'API sert bien ces versions et la licence de UCDP.
- Cyber, suite (séance du 07/12) : la chaîne `CYBER_CAMPAGNE` ne voit que les CERT qui nomment leur pays ; donner un
  pays aux lignes CISA KEV (US) et CERT-FR (FR) : **décision de Stef le 20/12 : pas de rattachement pays** (une faille
  ou une alerte CERT vaut pour tous les pays ; la rattacher au pays de l'émetteur serait contre-intuitif) – ne pas y revenir ;
  ajouter des CERT d'Afrique et d'Amérique latine (CERT.br, CSIRT Chili, ngCERT…) si des flux publics existent ;
  après 2 semaines, lire la fiabilité de la chaîne (la catégorie `cyber` de la presse est-elle assez fournie ?).
- Chaîne « infrastructures » : `PANNE_ELECTRIQUE` faite le 08/12 (v0.60). Suite : (1) après 2 semaines de production,
  lire sa fiabilité et ses incidents manqués (les pannes de la presse sont-elles bien classées « infrastructure » ?
  sinon ajouter des mots au tri) ; (2) une source officielle de délestage (Eskom, NEPRA, ENEE…) si un flux public
  existe — non cherché le 08/12 ; (3) ✅ v0.113 câbles sous-marins coupés (étiquette `cable-cut` de Cloudflare Radar) :
  chaîne `CABLE_SOUS_MARIN` ; (4) lier canicule (chaînes mondiales) et pannes : les chaînes sécurité n'ont pas encore les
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
  la carte » (✅ v0.108 : `cap_carte`) qui réutilise le registre de `cap_monde.py` (orange et rouge seulement, hors Europe et États-Unis déjà
  couverts), pour respecter l'axe D (pas de source mono-pays sans équivalent mondial).
- Cyclones (séance du 10/12, JTWC fait en v0.58) : ✅ v0.107 trace des positions d'un cyclone (une preuve par point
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

**Confirmation de terrain (v0.228), 2 min** : Supabase → SQL Editor → coller `supabase/terrain.sql` → Run.

**Calibrage des feux (v0.227), 3 min** : bdiff.agriculture.gouv.fr, dates du 01/01/2020 au 31/12/2024, « Télécharger : CSV », puis
déposer le fichier dans la conversation. Son robots.txt interdit l'export aux robots : ne jamais l'appeler depuis un script.

**Plafond d'IA (décision)** : `monthly_budget_usd` vaut 20 ; il en faudrait environ 30 pour lire toute la presse, avec 35 côté Anthropic.

**Naufrages de migrants et accidents de la route graves (décision, v0.215)** : aujourd'hui hors carte (« Naufrage au large de
Sfax : 27 migrants morts », « Collision entre un bus et un camion : 11 morts »), faute de famille « accident maritime » ou
« transports » dans le tri. Dire si on les veut sur la carte (catégorie « infrastructure » ou nouvelle catégorie) : une séance
autonome fera ensuite les mots, les seuils de bilan et les tests.

**Import des sites, adresses françaises (v0.104)** : ajouter la Géoplateforme (IGN) à `tiers_techniques` dans
`config/legal.json` (texte exact dans la PR), puis publier. Sans cela, l'import marche mais place les sites au centre-ville.

**Jeu de test (v0.84), ≈ 1 h** : double-cliquer sur `relire.bat` (collecte, tirage, ouverture du classeur) ; corriger les cellules
jaunes, « oui » dans « Relu », enregistrer ; glisser le classeur sur `relire.bat` (import et mesure) ; puis `publier.bat`.

**Teams, Slack, webhook (v0.83)** : Supabase → SQL Editor → coller tout `supabase/webhooks.sql` → Run (relançable), puis relier
un canal dans « Mon compte » et vérifier l'arrivée du message de confirmation. Politique de confidentialité : ajouter le
canal relié (texte proposé dans la PR).

**Alertes près des sites par e-mail (v0.100)** : mêmes secrets que la synthèse, aucun SQL. « Mon compte » → Préférences → Alertes
près de mes sites → « Dès qu'un événement est détecté », avec au moins un site enregistré dans le compte.

**Synthèse par e-mail (v0.79)** : secrets `SMTP_*` et `SMTP_FROM` (étape 2 ci-dessous) et `SUPABASE_SERVICE_KEY` présents,
puis choisir « Chaque matin » dans « Mon compte » et vérifier la réception le lendemain. Aucun SQL à exécuter.

**Pré-alertes par e-mail (v0.66), dans l'ordre**
1. Supabase → SQL Editor → coller tout `supabase/coordination.sql` → Run (relançable, rien n'est perdu).
2. Envoi des e-mails par Brevo (le domaine angor.fr y est déjà authentifié) : Brevo → SMTP & API → onglet SMTP →
   « Générer une clé SMTP ». Secrets GitHub : `SMTP_HOST` = `smtp-relay.brevo.com`, `SMTP_PORT` = `587`, `SMTP_USER` =
   l'identifiant affiché par Brevo, `SMTP_PASSWORD` = la clé SMTP, `SMTP_FROM` = `alertes@angor.fr` (expéditeur à
   déclarer dans Brevo → Expéditeurs si besoin).
3. `git pull`, `copy tools\workflows\collecte.yml .github\workflows\collecte.yml`, `.\publier.bat`.
4. Back-office Coordination → Organisation : cocher « Anticipation automatique », remplir la liste générale et celles des
   plateaux, Enregistrer.


Liste remise à plat le 14/12/2026 (PR « Correctifs du 14/12 », v0.65). Les crédits des PR n° 30 à 41 sont ajoutés
dans `config/legal.json` par cette PR ; les sources bloquées depuis GitHub sont désactivées (motif dans `_disabled`).

**Urgent (le site et les notifications)**
1. Fusionner la PR des correctifs, puis `copy tools\workflows\collecte.yml .github\workflows\collecte.yml` et
   `publier.bat` : second essai du déploiement GitHub Pages (29 exécutions sur 7 jours ont échoué sur « No artifacts
   named github-pages were found », un retard de GitHub ; le site n'était pas en panne, seulement mis à jour 30 min plus
   tard). Plus de notifications d'échec pour cette cause.
2. OVH : le domaine angor.fr pointe (correctement) vers GitHub Pages, qui fournit son propre certificat HTTPS. Le
   courriel d'OVH concerne l'hébergement web OVH `angorfg` (inutilisé) qui croit encore servir angor.fr. Espace client
   OVH → Web Cloud → Hébergements → angorfg → onglet Multisite : supprimer les entrées angor.fr et www.angor.fr en
   répondant **non** à « modifier la zone DNS » (sinon le site tomberait). Si l'hébergement ne sert à rien d'autre, ne
   pas le renouveler. Ne jamais toucher aux enregistrements A/AAAA (185.199.108-111.153) ni au CNAME www → slift42.github.io.

**Sécurité et sauvegarde**
3. Robot « Sauvegarde » (PR n° 28) pas encore installé : secret `SAUVEGARDE_MOT_DE_PASSE`, puis
   `copy tools\github-actions-sauvegarde.yml .github\workflows\sauvegarde.yml` et `publier.bat`.
4. Cloudflare Radar : jeton gratuit (permission Account · Radar · Read) dans `.env` et dans les secrets GitHub
   (`CLOUDFLARE_API_TOKEN`), puis recopier la ligne `CLOUDFLARE_API_TOKEN` de `tools/github-actions-collecte.yml` dans
   `.github/workflows/collecte.yml` (ou dans `tools/workflows/collecte.yml` avant l'étape 1).
5. Travel buddy avec IA : relais Cloudflare `angor-buddy` (partie E du guide), clé Anthropic en secret du Worker,
   plafond de dépenses, puis `ai_url` dans `config/settings.json`.

**Vérifications sur le PC (une collecte complète suffit : `python collecte.py`)**
6. Lire le journal et signaler à Claude : « Indicateurs : prix du PAM … » (en erreur sur GitHub depuis le 11/12, le
   journal donne maintenant le code HTTP) et « réfugiés du HCR … » ; GeoNet, BMKG, INMET, CIDRAP, HKCERT, NCDC dans
   « État des sources ».
7. `python collecte.py --only easa_czib` : depuis le 12/12, le site de l'EASA renvoie une page de contrôle aux machines
   de GitHub. Si la commande marche sur le PC, c'est un blocage des serveurs de GitHub (les bulletins restent annoncés
   par le flux RSS et la FAA couvre les mêmes zones) ; sinon, le dire à Claude.

**Sources désactivées le 14/12 (à retester de temps en temps depuis le PC, commande dans `_disabled`)** :
Smartraveller (au_advisories), NGA ASAM, ACSC (Australie), CDC de Taïwan (2 flux), JTWC (robots.txt l'interdit
désormais : ne pas réactiver).

**Leçon pour les séances autonomes** : 6 sources ajoutées depuis le 04/12 n'ont jamais répondu aux machines de GitHub
(sites gouvernementaux protégés contre les robots). Avant d'ajouter une source gouvernementale d'Australie, de Taïwan
ou des États-Unis (.mil), prévoir dans la PR le test sur le PC **avant** fusion, et privilégier les flux déjà lus avec
succès par d'autres outils ouverts.

## Sources ajoutées par les séances autonomes, par région

| Région | Sources | Détail |
|---|---|---|
| Monde | 9 | Cloudflare Radar (03/12/2026), EASA CZIB (03/12), NGA ASAM (04/12), CIDRAP santé (10/12, 4 flux), JTWC cyclones Asie, océan Indien, hémisphère Sud (10/12), PAM prix des marchés via HDX HAPI (11/12 ; ≈ 90 pays, surtout Afrique, Moyen-Orient, Asie, Amérique latine) ; BleepingComputer, SecurityWeek (cyber), Outbreak News Today (santé) (21/12) |
| Afrique | 116 | NCDC, Nigeria, bulletins épidémiques (canal Telegram officiel, 14/12) ; 11 médias au catalogue (17/12) : Comores 2, Congo-Brazzaville 1, Djibouti 1, Gambie 3, Guinée-Bissau 2, Lesotho 2 ; 5 médias (17/12, 12 h) : Cap-Vert 2, Eswatini, Maurice, São Tomé-et-Príncipe ; SBC, Seychelles (18/12) ; 8 flux RSS directs (21/12, couverture pilotée) : Burkina Faso 6 (Burkina24, Faso7, Studio Yafa, Le Pays, Minute.bf, Libreinfo), Mali 2 (Bamada.net, Mali Tribune) ; 4 flux RSS directs (22/12, couverture pilotée) : Cameroun 4 (Mimi Mefo Info, Cameroon News Agency, Journal du Cameroun, Le Bled Parle EN) ; 7 flux RSS directs (22/12, 12 h 36, couverture pilotée) : Éthiopie 5 (Ethiopia Insight, Zehabesha, The Reporter, BBC amharique, BBC oromo), Niger 2 (Aïr Info, BBC haoussa) ; canal Telegram Borkena, Éthiopie (22/12) ; 7 flux RSS directs (25/12, couverture pilotée) : Ouganda 4 (Nile Post, The Ankole Times, Watchdog Uganda, allAfrica), Tanzanie 3 (The Citizen, Mwananchi, allAfrica) ; canal Telegram Daily Monitor, Ouganda (25/12) ; 3 flux RSS directs pour le Zimbabwe (25/12, 12 h 36, couverture pilotée) : Daily News, 263Chat, allAfrica ; 6 flux RSS directs pour l'Égypte (28/12, 2 h 36, couverture pilotée) : Egypt Independent, Daily News Egypt, Mada Masr, Watani, Al-Dostor et Cairo 24 (arabe) ; 12 flux RSS directs (28/12, 12 h 36, couverture pilotée) : Algérie 4 (TSA, Algérie 360, Le Matin d'Algérie, Ouest Tribune), Tunisie 4 (Mosaïque FM, Tunisie Numérique, Kapitalis, Business News), Maroc 4 (Hespress, Akhbarona, Aujourd'hui le Maroc, La Nouvelle Tribune) ; 7 flux RSS directs (29/12, 12 h 36, couverture pilotée) : Mauritanie 3 (Kassataya, Le Calame, Sahara Medias), Somalie 4 (Shabelle Media, SONNA, Puntland Post, Horseed Media) ; 8 flux RSS directs (30/12, 2 h 36, couverture pilotée) : Bénin 3 (Visages du Bénin, L'Événement Précis, allAfrica Bénin), Togo 3 (iciLomé, Savoir News, allAfrica Togo), Côte d'Ivoire 2 (Connectionivoirienne, allAfrica Côte d'Ivoire) ; 11 flux RSS directs (30/12, 12 h 36, couverture pilotée) : Ghana 3 (MyJoyOnline, Ghanaian Times, allAfrica Ghana), Guinée 4 (Guinéenews, Guinéematin, Mediaguinée, allAfrica Guinée), Sénégal 4 (Dakaractu, APS, Le Quotidien, allAfrica Sénégal) ; 11 flux directs (31/12, 2 h 36, couverture pilotée) : Burundi 3 (IWACU English News, Radio Isanganiro, allAfrica Burundi), Rwanda 3 (Taarifa Rwanda, Rwanda Today, allAfrica Rwanda), Madagascar 5 (L'Express de Madagascar, Midi Madagasikara, NewsMada, Madagascar Tribune, allAfrica Madagascar) ; 8 flux directs (31/12, 12 h 36, couverture pilotée) : Afrique du Sud 4 (TimesLIVE, Daily Maverick, Mail & Guardian, The Citizen), Angola 4 (O País, Correio da Kianda, Folha 8, allAfrica Angola) ; 4 flux directs pour la Sierra Leone (01/01/2027, 12 h 36, couverture pilotée) : The Sierra Leone Telegraph, Concord Times, The Calabash Newspaper, allAfrica Sierra Leone |
| Amérique latine et Caraïbes | 26 | INMET, Brésil (09/12) ; 2 médias (17/12) : Antigua-et-Barbuda, îles Caïmans ; 7 médias (18/12) : Bahamas 2, Barbade, Dominique 2, Saint-Christophe-et-Niévès 2 ; 7 flux RSS directs pour le Mexique (23/12, 12 h 36, couverture pilotée) : Reforma, El Norte, El Informador, SinEmbargo, El Diario de Juárez, El Siglo de Torreón, Mexico News Daily ; 2 flux RSS directs pour la Bolivie (25/12, 12 h 36, couverture pilotée) : Los Tiempos, eju.tv (décompte des séances du 21 au 23/12 à 2 h 36 non reporté ici : voir le tableau des séances) ; 4 flux RSS directs pour le Nicaragua (28/12, 2 h 36, couverture pilotée) : Artículo 66, Nicaragua Investiga, Confidencial, Canal 2 ; 3 flux RSS directs pour le Brésil (31/12, 12 h 36, couverture pilotée) : Agência Brasil, Poder360, Campo Grande News |
| Asie | 47 | HKCERT, Hong Kong (07/12) ; CDC de Taïwan, veille épidémique mondiale et avis aux voyageurs (08/12) ; BMKG, Indonésie (09/12) ; Diligente, Timor oriental (17/12) ; Business Bhutan, Bhoutan (18/12) ; New Straits Times, Malaisie (canal Telegram candidat, 21/12) ; 5 flux RSS directs (22/12, couverture pilotée) : Chine 2 (China Digital Times, Sixth Tone), BBC 中文 et RFI 中文, Hong Kong Free Press ; 5 flux RSS directs (22/12, 12 h 36, couverture pilotée) : Afghanistan 5 (Pajhwok, Amu TV, Rukhshana Media, Zan Times, BBC pachto) ; 4 flux RSS directs pour le Bangladesh (23/12, 12 h 36, couverture pilotée) : Prothom Alo English, Bangla Tribune, Jago News 24, Dhaka Post ; 5 flux RSS directs pour l'Indonésie (25/12, couverture pilotée) : ANTARA (EN), detikNews, JPNN national, JPNN Papouasie, Waspada ; 5 flux RSS directs pour le Sri Lanka (25/12, 12 h 36, couverture pilotée) : Ada Derana, EconomyNext, Daily News, The Island, Uthayan (tamoul) ; 4 flux RSS directs pour le Cambodge (28/12, 2 h 36, couverture pilotée) : Koh Santepheap et Kampuchea Thmey (khmer), Khmer Times, CamboJA News ; 12 flux directs (01/01/2027, 2 h 36, couverture pilotée) : Thaïlande 3 (Bangkok Post, Khaosod English, The Pattaya News), Malaisie 5 (BERNAMA, Free Malaysia Today, Malay Mail, The Borneo Post, Utusan Malaysia en malais), Viêt Nam 4 (VnExpress International, VnExpress en vietnamien, Tuoi Tre News, Việt Nam News) |
| Moyen-Orient | 17 | 3 flux RSS directs pour l'Iran (21/12, couverture pilotée) : IranWire (EN), Iran International (persan), Amwaj.media ; 7 flux directs (29/12, couverture pilotée) : Irak 2 (Shafaq News, INA), Jordanie 3 (Jordan News, Al-Ghad, Jo24), Liban 2 (Naharnet, Libnanews) ; 3 flux RSS directs pour la Syrie (29/12, 12 h 36, couverture pilotée) : Syria Direct, The Syrian Observer, SANA ; 4 flux directs pour l'Arabie saoudite (01/01/2027, 12 h 36, couverture pilotée) : Saudi Gazette, Okaz, Al Yaum, Al Madina (arabe) |
| Océanie | 11 | Smartraveller (04/12), ACSC, Australie (07/12), NOAA CPHC, cyclones du Pacifique central (07/12), GeoNet, Nouvelle-Zélande (09/12) ; 3 médias (17/12) : Guam, îles Salomon, Samoa ; Asia Pacific Report (18/12, 5 pays : Kiribati, Nauru, Palaos, Tuvalu, Vanuatu) ; 3 flux directs pour la Papouasie-Nouvelle-Guinée (01/01/2027, 12 h 36, couverture pilotée) : Post-Courier, EMTV Online, Asia Pacific Report |
