"""Titres analytiques (v0.210, retours de Stef du 27/12) : un incident porte un titre de fiche, pas un titre de journal.

    « Three killed in Gedaref drone strike as Sudan army accuses RSF of crossing from Ethiopia Three people were… »
 →  EN  Drone attack on a house – Gedaref, Sudan – 3 killed
    FR  Attaque de drones contre une habitation – Gedaref, Soudan – 3 morts

Toujours la même forme : TYPE [cible ou acteurs] – LIEU, PAYS – BILAN. Rien n'est inventé : le type et la cible viennent des mots du titre
(ou de la catégorie), le lieu et le bilan de la fiche. Construit sans IA, en français et en anglais, donc jamais dans une autre langue,
même quand la traduction est arrêtée. Le titre du journal reste dans la fiche (`src_fr`, `src_en`, `title`, et dans chaque source).
"""
import re

from . import fait, sens

I = re.I
# (clé, français, anglais, mots) : le premier qui convient gagne, du plus précis au plus général
VIOLENCE = [
    ("cyber", "Cyberattaque", "Cyberattack", r"cyber ?-?attack\w*|ransomware|cyberattaques?|ciberataques?"),
    ("rescue", "Libération d'otages", "Hostage release", r"rescu\w+ (?:\S+ ){0,4}(?:abduct\w*|kidnap\w*|hostages?|captives?|victims?)|(?:hostages?|captives?|abducted \w+) (?:\S+ ){0,3}(?:freed|released|rescued)|freed (?:\S+ ){0,2}hostages|otages? libérés?|liberad[oa]s"),
    ("intercept", "Interception de missile ou de drone", "Missile or drone interception", r"intercept\w*|shot down|shoots down|downed|abattus?|derrib\w+|اعتراض"),
    ("foiled", "Attaque déjouée", "Foiled attack", r"foil\w*|thwart\w*|averted|déjoué\w*|frustr(?:an|ó|ad[oa]) (?:\S+ ){0,3}(?:atentado|ataque)"),
    ("suicide", "Attentat-suicide", "Suicide bombing", r"suicide (?:bomb\w*|attack\w*|blast\w*|car)|attentat-suicide|kamikaze|atentado suicida"),
    ("carbomb", "Attentat à la voiture piégée", "Car bombing", r"car ?bomb\w*|vbied|voiture piégée|coche bomba|carro bomba"),
    ("drone", "Attaque de drones", "Drone attack", r"drones?|uavs?|dron(?:es)?|дрон\w*|бпла|беспилот\w*|безпілот\w*|шахед\w*|مسي[ّ]?ر\w*|无人机|無人機"),
    ("airstrike", "Frappe aérienne", "Air strike", r"air ?-?strikes?|air ?raids?|air attacks?|warplanes?|frappes? aériennes?|raids? aériens?|bombardeos?|авиауд\w*|авіауд\w*|غار(?:ة|ات)|空袭|空爆"),
    ("missile", "Frappe de missiles ou de roquettes", "Missile or rocket strike", r"(?:ballistic |cruise )?missiles?|rockets?|roquettes?|misiles?|cohetes?|ракет\w*|صاروخ\w*|导弹|ミサイル"),
    ("shelling", "Tirs d'artillerie", "Shelling", r"shell(?:ing|ed|s)|artillery|mortars?|artillerie|artillería|обстр[іе]л\w*|قصف مدفعي|炮击"),
    ("ied", "Attaque à l'explosif", "Bomb attack", r"\bieds?\b|roadside bomb\w*|landmines?|bomb(?:s|ing|ings|ed)?\b|explosive device|engin explosif|mine attack|grenades?|artefacto explosivo|bomba|вибух\w*|взрыв\w*|انفجار|爆炸"),
    ("arson", "Attaque incendiaire", "Arson attack", r"petrol bombs?|molotov\w*|firebomb\w*|arson|torched|set ablaze|cocktails? molotov|incendie criminel"),
    ("ambush", "Embuscade", "Ambush", r"ambush\w*|embuscade\w*|emboscada\w*|засад\w*|كمين"),
    ("kidnap", "Enlèvement", "Kidnapping", r"kidnap\w*|abduct\w*|hostages?|enlèvements?|enlevé\w*|otages?|secuestr\w*|sequestr\w*|похи(?:ти|щ)\w*|викра\w*|خطف|اختطاف|绑架"),
    ("stab", "Attaque à l'arme blanche", "Stabbing", r"stabb\w*|knife|knifed|machetes?|couteau|poignard\w*|arme blanche|apuñal\w*|arma blanca|esfaque\w*|messer\w*|accoltell\w*|ножев\w*|طعن"),
    ("ram", "Véhicule lancé dans la foule", "Vehicle ramming", r"ramm(?:ing|ed)|rams? (?:into )?(?:crowd|pedestrians)|voiture-bélier|atropello masivo"),
    ("assassin", "Assassinat ciblé", "Targeted killing", r"assassinat\w+|targeted killing|liquidat\w+"),
    ("clash", "Affrontements armés", "Armed clashes", r"clash\w*|fighting|firefights?|gun ?battles?|battles?|combats|affrontements?|enfrentamientos?|confrontos?|scontri|gefechte?|бо[іе]\w*|столкновени\w*|اشتباك\w*|交火"),
    ("shoot", "Fusillade", "Shooting", r"shooting\w*|shot|shoot(?:s|out)?|gunmen|gunman|gunfire|gunshots?|open(?:s|ed)? fire|fusillades?|tirs?|coups de feu|tué par balles?|tiroteos?|balacera\w*|balead[oa]s?|a balazos|tiroteio|sparatoria|schüsse|schießerei|стрель\w*|стріл\w*|إطلاق نار|枪击"),
    ("operation", "Opération des forces de sécurité", "Security-force operation", r"(?:troops?|army|soldiers?|police|security forces?|military) (?:\S+ ){0,3}(?:kill|neutrali[sz]e|raid|eliminat|arrest)\w*|neutrali[sz]\w+|militants? killed|terrorists? killed|raids?|crackdown|operativo|opération (?:antiterroriste|militaire)|abatid[oa]s"),
    ("strike", "Frappe militaire", "Military strike", r"strikes?|struck|pounds?|pounded|bombard\w*|frappes?|frappé\w*|bombarde\w*|удар\w*|атак\w*|قصف|غارات"),
    ("explosion", "Explosion", "Explosion", r"explo\w+|blasts?|detonat\w+|esplosion\w+"),
    ("accident", "Accident de transport", "Transport accident", r"(?:train|bus|vehicle|car|truck|plane)\S* (?:\S+ ){0,2}(?:collision|crash\w*)"),
    ("armed", "Attaque armée", "Armed attack", r"attack\w*|assault\w*|raid(?:ed|ers)|attaqu\w+|ataques?|atac\w+|angriff\w*|attacc\w+|напад\w*|هجوم|袭击|襲撃"),
]
CRIME = [("robbery", "Vol à main armée", "Armed robbery", r"robber\w*|robbed|heist|hold-?up|braquage\w*|asalto\w*|robo a mano armada|assalto\w*|rapina"),
         ("extortion", "Extorsion", "Extortion", r"extort\w*|extors\w*|racket\w*"),
         ("homicide", "Homicide", "Homicide", r"murder\w*|homicid\w*|killed|found dead|slain|meurtre\w*|assassiné\w*|asesin\w*|omicidio|mord\b|вбив\w*|убий\w*|قتل")]
UNREST = [
    ("stampede", "Mouvement de foule", "Crowd crush", r"stamped\w*|crowd crush|bousculade\w*|mouvement de foule|estampida\w*|avalancha humana"),
    ("strike", "Grève", "Strike", r"strike\w*|walk-?out|industrial action|grèves?|grévistes?|huelgas?|paro (?:nacional|general|indefinido|de)|paros|greves?|scioper\w*|streiks?|забастовк\w*|страйк\w*|إضراب|罢工|ストライキ"),
    ("blockade", "Blocage de routes", "Road blockade", r"blockades?|road ?blocks?|(?:partially |partly )?block(?:s|ed|ing)?\b|barricad\w*|blocages?|bloqu\w+|bloqueos?|cortes? de ruta|перекрыт\w*|يغلقون|קטע"),
    ("riot", "Émeute ou heurts", "Riot or clashes", r"riots?|rioting|clash\w*|loot\w*|vandal\w*|tear gas|émeutes?|heurts|affrontements?|pillages?|disturbios|enfrentamientos?|saqueos?|tumult\w*|scontri|krawalle?|ausschreitungen|беспоряд\w*|заворуш\w*|شغب|暴动"),
    ("protest", "Manifestation", "Protest", r"."),
]
PROTEST = re.compile(r"protest\w*|manifest\w*|demonstrat\w*|\brall(?:y|ies)\b|\bmarch(?:es|ed)?\b|\bmarche\b|\bmarcha|sit-?in|احتجاج|مظاهر|تظاهر|抗議|デモ|הפג|протест|мітинг|митинг", I)
WHO = [(re.compile(r"\b(?:" + rx + r")", I), fr, en) for fr, en, rx in [
    ("médecins", "doctors", r"doctors?|médecins?|médicos?|medics"), ("infirmiers", "nurses", r"nurses?|infirmi\w+|enfermer\w+"),
    ("personnels de santé", "health workers", r"health ?(?:care)? workers?|hospital (?:staff|workers)|soignants?|trabajadores (?:de la )?salud|trabajadores del hospital"),
    ("enseignants", "teachers", r"teachers?|enseignants?|professeurs?|docentes?|maestros|profesor(?:es|ado)"), ("étudiants", "students", r"students?|étudiants?|lycéens?|estudiantes?|universitarios"),
    ("agriculteurs", "farmers", r"farmers?|agriculteurs?|paysans?|agricultores?|campesinos|bauern"), ("mineurs de fond", "miners", r"miners?\b|mineros"),
    ("transporteurs", "transport workers", r"truckers?|lorry drivers?|bus drivers?|taxi drivers?|hauliers|routiers|chauffeurs|transportistas|camioneros|choferes|rail workers|cheminots"),
    ("fonctionnaires", "public-sector workers", r"civil servants?|municipal workers|government staff|fonctionnaires|empleados (?:públicos|municipales)"),
    ("travailleurs", "workers", r"workers?|employees|staff|travailleurs?|salariés?|trabajadores|trabalhadores|arbeiter"),
    ("habitants", "residents", r"residents?|villagers?|habitants?|riverains?|vecinos|moradores|pobladores"), ("partisans politiques", "political supporters", r"supporters|partisans?|simpatizantes")]]
INFRA = [
    ("plane", "Accident d'hélicoptère", "Helicopter crash", r"(?:helicopter|chopper) (?:\S+ ){0,3}crash\w*|crash d'(?:un )?hélicoptère|hélicoptère (?:\S+ ){0,3}(?:s'écrase|écrasé)|helic[óo]ptero (?:\S+ ){0,3}(?:estrell|accident|cay|cai)\w*"),
    ("plane", "Accident d'avion ou d'hélicoptère", "Aircraft accident", r"(?:plane|aircraft|helicopter|jet) (?:\S+ ){0,3}crash\w*|crash (?:d'avion|d'hélicoptère)|avioneta|accidente aéreo"),
    ("rail", "Accident ou arrêt ferroviaire", "Rail accident or disruption", r"derail\w*|train (?:\S+ ){0,3}(?:crash|collision|collid)\w*|rail (?:\S+ ){0,2}(?:halt|suspen|disrupt)\w*|trains? (?:cancelled|suspended|halted)|déraill\w*|descarril\w*|trafic ferroviaire"),
    ("boat", "Accident maritime ou fluvial", "Boat accident", r"capsiz\w*|shipwreck|boat (?:\S+ ){0,3}(?:sank|sinks|accident)|ferry (?:\S+ ){0,3}(?:sank|sinks|accident|fire)|naufrag\w*|chavir\w*"),
    ("power", "Coupure d'électricité", "Power outage", r"blackouts?|power (?:outages?|cuts?|failures?|supply)|outages?|without (?:power|electricity)|electricity|load ?shedding|coupures? (?:de courant|d'électricité|électrique\w*)|électricité|pannes? (?:de courant|électrique\w*|d'électricité)|délestage\w*|"
     r"apag[oó]n\w*|cortes? de (?:luz|energía|electricidad)|sin (?:luz|energía|electricidad)|apag[aã]o|falta de (?:luz|energia)|strømbrudd|strömavbrott|stromausfall|blackout|отключени\w* (?:света|электро\w*)|без света|відключен\w*|انقطاع (?:الكهرباء|التيار)|停电|停電"),
    ("water", "Coupure d'eau", "Water supply cut", r"water (?:supply|cuts?|outages?|shortages?|crisis)|without water|coupures? d'eau|pénurie d'eau|corte de agua|falta de agua|sin agua"),
    ("internet", "Panne d'internet ou de téléphonie", "Internet or phone outage", r"internet|telecom\w*|mobile network|network outage|panne de réseau"),
    ("bridge", "Effondrement d'un pont", "Bridge collapse", r"bridge (?:\S+ ){0,6}collaps\w*|collaps\w+ (?:\S+ ){0,4}bridge|pont (?:\S+ ){0,3}effondr\w*|puente (?:\S+ ){0,3}(?:colaps|derrumb)\w*"),
    ("dam", "Rupture de barrage", "Dam failure", r"dam (?:\S+ ){0,3}(?:collaps|burst|fail|breach)\w*|rupture de barrage"),
    ("collapse", "Effondrement d'un bâtiment", "Building collapse", r"collaps\w*|cav(?:es|ed) in|effondr\w*|derrumbe\w*|colaps\w*|desab\w*|crollo"),
    ("mine", "Accident minier", "Mining accident", r"mine (?:\S+ ){0,3}(?:explosion|accident|collapse|blast)\w*|miners? (?:\S+ ){0,3}(?:trapped|killed)|accident minier"),
    ("explosion", "Explosion", "Explosion", r"explo\w+|blasts?|взрыв\w*|вибух\w*|انفجار|爆炸|爆発"),
    ("fire", "Incendie", "Fire", r"fires?|blaze\w*|incendies?|en feu|incendios?|incêndio\w*|brand\b|großbrand|пожар\w*|пожеж\w*|حريق|火灾|火災"),
    ("roadcrash", "Accident de la route", "Road accident", r"(?:bus|car|truck|lorry|vehicle|highway|road) (?:\S+ ){0,3}(?:crash|collision|accident|pile-?up|overturn)\w*|carambolage|accident de la route|collision|choque|accidente (?:de tránsito|vial)"),
    ("air", "Perturbation du trafic aérien", "Air traffic disruption", r"flights?|airports?|airspace|aéroports?|vols? (?:annulés?|retardés?)|aeropuertos?|vuelos?|aeroportos?|voos?"),
    ("road", "Route coupée", "Road closed", r"(?:road|highway|motorway|bridge|tunnel)s? (?:\S+ ){0,4}(?:clos|block|shut|cut)\w*|(?:clos|shut)\w* (?:\S+ ){0,4}(?:road|highway|motorway|bridge)|route (?:\S+ ){0,3}(?:coupée|fermée|bloquée)|carretera\w*|vías? cerrad\w*"),
    ("fuel", "Pénurie de carburant", "Fuel shortage", r"(?:fuel|petrol|gasoline|diesel) (?:shortage|crisis|queues?)|pénurie de carburant|escasez de (?:combustible|gasolina)"),
]
WEATHER_WARN = re.compile(r"\b(?:warn(?:ing|ings|s|ed)?|alerts?|watch|advisor\w+|forecast\w*|expected|vigilance (?:orange|rouge|jaune|météo)|alerte|avis|prévu\w*|alerta\w*|aviso|advertencia\w*|advierten?|anuncia\w*|pronóstic\w*|previst\w*|warnung)\b", I)
STORM = [
    ("tornado", "Tornade", "Tornado", r"tornado\w*|twister|tornades?|landspout"), ("hail", "Chute de grêle", "Hailstorm", r"hail\w*|grêle|granizo|dolu|град\b"),
    ("snow", "Tempête de neige ou verglas", "Snow or ice storm", r"blizzards?|snow\w*|ice storm|icy|black ice|neige|verglas|nieve|nevada\b|neve|schnee\w*|glatteis|снег\w*|сніг\w*"),
    ("thunder", "Orages violents", "Severe thunderstorms", r"thunder\w*|lightning|orages?|tormentas? eléctricas?|gewitter|temporal"),
    ("wind", "Vents violents", "Severe winds", r"(?:strong |high |gale[- ]?(?:force)? )?winds?|windstorm|gusts?|vents? violents?|rafales|vientos?|ventos?"),
    ("storm", "Tempête", "Storm", r".")]
SIMPLE = {   # catégorie : (français, anglais)
    "flood": ("Inondations", "Flooding"), "earthquake": ("Séisme", "Earthquake"), "cyclone": ("Cyclone tropical", "Tropical cyclone"), "wildfire": ("Feu de forêt", "Wildfire"),
    "volcano": ("Activité volcanique", "Volcanic activity"), "drought": ("Sécheresse", "Drought"), "political": ("Crise politique", "Political crisis"),
    "diplomatic": ("Tension diplomatique", "Diplomatic tension"), "infrastructure": ("Perturbation des réseaux ou des transports", "Network or transport disruption"),
    "crime": ("Acte criminel grave", "Serious crime"), "attack": ("Attaque armée", "Armed attack"), "terrorism": ("Attaque terroriste", "Terrorist attack"),
    "armed_conflict": ("Affrontements armés", "Armed conflict incident"), "health": ("Alerte sanitaire", "Health alert"), "cyber": ("Incident informatique", "Cyber incident"), "other": ("Incident", "Incident")}
DISEASE = {"cholera": ("choléra", "Cholera"), "dengue": ("dengue", "Dengue"), "mpox": ("mpox", "Mpox"), "ebola": ("Ebola", "Ebola"), "marburg": ("Marburg", "Marburg"), "measles": ("rougeole", "Measles"),
           "yellow_fever": ("fièvre jaune", "Yellow fever"), "avian_flu": ("grippe aviaire", "Avian flu"), "chikungunya": ("chikungunya", "Chikungunya")}
_HIT = (r"(?:\b(?:on|at|hits?|hitting|struck|strikes?|targets?|targeting|targeted|damag(?:es|ed|ing)|against|inside|sur|contre|visant|vise|touche|dans|contra|en|a|al|alcanza)\s+(?:(?!near\b|outside\b|close\b|près\b|cerca\b|after\b|from\b)\S+\s+){0,3}?)")
TARGET = [(re.compile(_HIT + r"(?:" + rx + r")\b", I), fr, en) for fr, en, rx in [
    ("des pétroliers", "oil tankers", r"(?:oil )?tankers?|pétroliers?|petroleros?"), ("un navire", "a ship", r"(?:cargo |commercial )?(?:ship|vessel)s?|navires?|buques?|barcos?"),
    ("un hôpital", "a hospital", r"hospitals?|clinics?|hôpita(?:l|ux)|hospitales?|больниц\w*"), ("une école", "a school", r"schools?|universit\w+|écoles?|escuelas?"),
    ("un lieu de culte", "a place of worship", r"church(?:es)?|mosques?|synagogues?|temples?|églises?|mosquées?|iglesias?|mezquitas?"), ("un marché", "a market", r"markets?|marchés?|mercados?"),
    ("une base militaire", "a military base", r"(?:military|air|army|naval) (?:base|airfield|camp|post)s?|barracks|airbase|bases? (?:militaires?|aériennes?)|bases? militar(?:es)?"),
    ("un convoi", "a convoy", r"convoys?|convois?|convoy"), ("un poste de police", "a police station", r"police (?:station|post|checkpoint)s?|commissariats?|poste de police|comisarías?"),
    ("un aéroport", "an airport", r"airports?|aéroports?|aeropuertos?"), ("un port", "a port", r"(?:sea)?ports?|pier|port"),
    ("une installation électrique", "a power facility", r"(?:power|energy|electrical) (?:plant|station|substation|infrastructure|facilit\w+|grid)s?|substations?|centrales? électriques?|infrastructures? énergétiques?"),
    ("une installation pétrolière", "an oil facility", r"(?:oil|gas|fuel) (?:refiner\w+|depot|facilit\w+|field|terminal|zone)s?|refiner\w+|raffineries?|refinerías?"),
    ("un camp de déplacés", "a displaced persons' camp", r"(?:refugee|displacement|displaced|idp) (?:\S+ )?camps?|camps? de (?:déplacés|réfugiés)"), ("un pont", "a bridge", r"bridges?|ponts?|puentes?"),
    ("une ambassade", "an embassy", r"embass(?:y|ies)|consulates?|ambassades?|consulats?|embajadas?"), ("un bus", "a bus", r"bus(?:es)?|autobus|autobuses|colectivos?"), ("un train", "a train", r"trains?"),
    ("un immeuble d'habitation", "a residential building", r"apartment(?: (?:building|block|complex))?s?|residential (?:building|area)s?|high-rises?|immeubles?|appartements?|багатоповерх\w*|многоэтаж\w*"),
    ("une habitation", "a house", r"houses?|homes?|residences?|maisons?|habitations?|viviendas?|casas?"), ("un village", "a village", r"villages?|aldeas?"),
    ("un véhicule", "a vehicle", r"vehicles?|cars?|voitures?|véhicules?|vehículos?"), ("un commerce", "a business", r"shops?|stores?|restaurants?|bars?|caf[eé]s?|malls?|nightclubs?|magasins?|discotecas?")]]
_AIMED = {"drone", "airstrike", "missile", "shelling", "ied", "arson", "ambush", "shoot", "strike", "explosion", "armed", "suicide", "carbomb", "stab", "fire", "foiled"}
_RX = {}


def _rx(words):
    if words not in _RX:
        _RX[words] = re.compile(words if words == "." else r"(?<!\w)(?:" + words + r")(?!\w)", I)
    return _RX[words]


def _first(table, text):
    return next(((k, fr, en) for k, fr, en, rx in table if _rx(rx).search(text)), None)


def _best(table, texts):
    """Le titre du fait d'abord (langue la plus sûre en tête) ; un texte sans mot connu passe la main au suivant."""
    return next((got for t in texts if t and (got := _first(table, t))), None)


def kind(e, texts):
    """(clé, français, anglais) du type d'incident."""
    c, both = e.get("category") or "other", " | ".join(t for t in texts if t)
    if c in ("attack", "terrorism", "armed_conflict"):
        got = _best(VIOLENCE, texts)
    elif c == "crime":
        got = _best([v for v in VIOLENCE if v[0] in ("rescue", "kidnap", "stab", "shoot", "arson", "ied", "armed", "explosion")], texts) or _best(CRIME, texts)
    elif c == "unrest":
        got = _best(UNREST[:-1], texts)
        if got and got[0] == "strike" and not sens.social(texts):   # v0.224 : « Protests against US strikes on Cuba » n'est pas une grève
            got = next((g for t in texts if t and (g := _first([u for u in UNREST[:-1] if u[0] != "strike"], t))), None)
        war = re.search(r"\b(?:air ?strikes?|drones?|missiles?|suicide bomb\w*)\b|صاروخ|مسيّ?رة|ракет", both, I)
        if war and (not got or got[0] == "strike") and not PROTEST.search(both):   # fiche rangée en « troubles » à tort
            got = _best(VIOLENCE, texts)
        got = got or (("protest", "Manifestation", "Protest") if PROTEST.search(both) or not re.search(r"[A-Za-z]{4}", both) else ("unrest", "Troubles", "Unrest"))
    elif c == "infrastructure":
        got = _best(INFRA, texts)
    elif c == "storm":
        got = _best(STORM[:-1], texts) or ("storm", "Tempête", "Storm")
    elif c == "landslide":
        got = ("avalanche", "Avalanche", "Avalanche") if re.search(r"\bavalanches?\b(?! humana)", both, I) else ("landslide", "Glissement de terrain", "Landslide")
    elif c == "extreme_temp":
        got = ("cold", "Vague de froid", "Cold wave") if re.search(r"\b(?:cold|freez\w*|frost|froid|gel|fr[ií]o|helada\w*|kälte|мороз\w*)\b", both, I) else ("heat", "Vague de chaleur", "Heatwave")
    elif c == "health":
        from .dedupe import _DISEASE_RX
        d = next((k for k, rx in _DISEASE_RX.items() if k in DISEASE and rx.search(both)), None)
        got = (d, f"Épidémie : {DISEASE[d][0]}", f"{DISEASE[d][1]} outbreak") if d else None
    elif c == "cyber":
        got = _first([("leak", "Fuite de données", "Data breach", r"data breach\w*|data (?:\S+ ){0,3}(?:exposed|leaked|stolen|accessed)|leak\w*|fuite de données|filtraci\w+"),
                      ("cyber", "Cyberattaque", "Cyberattack", r"cyber ?-?attack\w*|ransomware|hack\w*|cyberattaques?|ciberataques?|кибератак\w*|кібератак\w*|هجوم (?:سيبراني|إلكتروني)")], both)
    else:
        got = None
    got = got or (c, *SIMPLE.get(c, SIMPLE["other"]))
    if c in ("storm", "flood", "extreme_temp") and e.get("severity", 1) <= 3 and WEATHER_WARN.search(both) and not e.get("toll"):
        fr = got[1][0].lower() + got[1][1:]
        return got[0] + "_warn", f"Alerte météo : {fr}", f"Weather warning: {got[2][0].lower() + got[2][1:]}"
    return got


SHORT = {"fr": {"CN": "Chine", "CD": "RD Congo", "CG": "Congo", "US": "États-Unis", "GB": "Royaume-Uni", "KR": "Corée du Sud", "KP": "Corée du Nord", "CF": "Centrafrique", "AE": "Émirats arabes unis", "PS": "Territoires palestiniens"},
         "en": {"CN": "China", "CD": "DR Congo", "CG": "Congo", "US": "United States", "GB": "United Kingdom", "KR": "South Korea", "KP": "North Korea", "CF": "Central African Rep.", "AE": "UAE", "PS": "Palestinian Territories"}}
_ART = re.compile(r"\s*\((?:general|général)[^)]*\)", I)


def _place(e, lang):
    from .phrases import _country
    c = SHORT[lang].get(e.get("country")) or _country(e.get("country"), lang)
    if len(e.get("lieux") or []) >= 3 and c:   # v0.224 : une crise, une fiche ; les lieux sont listés dans la fiche
        return f"{c} ({len(e['lieux'])} {'lieux' if lang == 'fr' else 'places'})"
    p = _ART.sub("", re.split(r"[,;]| \(", str(e.get("place") or ""))[0]).strip()
    names = {c.lower(), _country(e.get("country"), "en").lower(), _country(e.get("country"), "fr").lower()}
    if not p or e.get("precision") == "country" or p.lower() in names or not re.search(r"[A-Za-zÀ-ž]", p):
        return c or p
    return f"{p}, {c}" if c else p


def toll(e, lang):
    t, fr, out = e.get("toll") or {}, lang == "fr", []
    def num(n):
        return f"{n:,}".replace(",", "\u202f" if fr else ",")
    if t.get("dead"):
        lo, hi = t.get("lo"), t.get("hi")
        n = (f"{num(lo)} à {num(hi)}" if fr else f"{num(lo)}–{num(hi)}") if lo and hi and lo != hi else num(t["dead"])
        out.append(f"{n} mort{'s' if n != '1' else ''}" if fr else f"{n} killed")
    if t.get("injured"):
        n = num(t["injured"])
        out.append(f"{n} blessé{'s' if n != '1' else ''}" if fr else f"{n} injured")
    return ", ".join(out)


def locality(e):
    """Ville ou secteur lisible en alphabet latin, sinon "" (pays seul, nom non latin)."""
    p = _place({**e, "country": None}, "en")
    return "" if e.get("precision") == "country" or not re.search(r"[A-Za-zÀ-ž]", p or "") or _place(e, "en") == SHORT["en"].get(e.get("country")) else p


def named(e):
    """{key, fr, en} : type d'incident et cible (« Attaque de drones contre un poste de police »), sans lieu ni bilan."""
    kind_, text, rest = fait.of(e)
    texts = [text if kind_ == "rapporte" else fait.frame(e.get("title_en") or "")[1], fait.frame(e.get("title") or "")[1] or "", e.get("title_fr") or ""]
    # v0.232 : « bombardeo », « bombardement » désignent une frappe ; traduits « bombing », ils passaient pour un attentat à l'explosif
    if e.get("category") == "armed_conflict" and re.search(r"\bbombarde(?:o|os|ment|ments)\b", e.get("title") or "", re.I):
        texts = [re.sub(r"\bbombings?\b", "air strike", x, flags=re.I) for x in texts]
    k, fr, en = kind(e, texts)
    both = " | ".join(t for t in texts if t)
    if e.get("category") == "unrest" and k in ("strike", "protest", "blockade"):
        who = next(((f, n) for rx, f, n in WHO if rx.search(both)), None)
        if who:
            of = "d'" if who[0][0] in "aeiouhéê" else "de "
            fr, en = f"{fr} par des {who[0]}" if k == "blockade" else f"{fr} {of}{who[0]}", f"{en} by {who[1]}"
    elif k in _AIMED:
        t = next(((f, n) for rx, f, n in TARGET if rx.search(both)), None)
        if t:
            link = " dans " if k in ("explosion", "fire", "shoot", "stab") else " contre "
            fr, en = fr + link + t[0], en + (" at " if link == " dans " else " on ") + t[1]
            fr = fr.replace(" dans un navire", " sur un navire").replace(" dans des pétroliers", " sur des pétroliers").replace(" dans un pont", " sur un pont").replace(" dans une base", " sur une base")
    if e.get("episode"):   # « Tempête Éric », « Storm Éric »
        cyclone = e.get("category") == "cyclone"
        fr, en = f"{'Cyclone' if cyclone else 'Tempête'} {e['episode']}", f"{'Cyclone' if cyclone else 'Storm'} {e['episode']}"
    return {"key": k, "fr": fr, "en": en}


def build(e):
    """{fr, en} : titre analytique d'une fiche."""
    n, out = named(e), {}
    for lang, name in (("fr", n["fr"]), ("en", n["en"])):
        out[lang] = " – ".join(x for x in (name, _place(e, lang), toll(e, lang)) if x)
    return out


def publish(events, log=print):
    """Copies prêtes à afficher : titre analytique dans title_fr / title_en, titres du journal dans src_fr / src_en. Les fiches en
    mémoire ne changent pas : les règles de tri continuent de lire les mots d'origine."""
    from . import recit
    out, n = [], 0
    for e in events:
        tags = e.get("tags") or []
        if "press" not in tags and e.get("source") != "GDELT":
            out.append(e)
            continue
        try:
            t = build(e)
        except Exception:   # un titre raté ne retient jamais une fiche
            out.append(e)
            continue
        try:
            fact = recit.add(e)     # v0.212 : le fait en une phrase
        except Exception:
            fact = {}
        out.append({**e, **({"src_fr": e["title_fr"]} if e.get("title_fr") else {}), **({"src_en": e["title_en"]} if e.get("title_en") else {}), "title_fr": t["fr"], "title_en": t["en"], "std": True, **fact})
        n += 1
    log(f"  Titres analytiques : {n} fiche(s) de presse titrées type – lieu – bilan, en français et en anglais")
    return out
