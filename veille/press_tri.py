"""Tri des titres de presse, sans IA (v0.229, sorti de veille/press.py) : est-ce un incident, lequel, et de quelle gravité ?

Dans l'ordre du fichier : bilans humains, pertinence des « attaques », refus (`not_incident`), contexte (`context`), audits successifs
(`audit_noise`, `audit_context`…), puis `classify(titre)` → (catégorie, gravité), point d'entrée."""
import re

from . import langs
from .press_mots import (
    AM_DEAD, BASE_SEVERITY, DEATH_RE, ID_DEAD, KILLS_RE, NATURAL, PRIORITY, UR_DEAD, _CAT_RE, _ECO_RE, _ESC_RE, _JUDICIAL_RE,
    _MOBILISATION_RE, _NOISE_RE, _PRIVATE_RE, _PUBLIC_CRIME_RE, _SUICIDE_ATTACK_RE, _word_re, norm)

# ------------------------------------------------------------------ pertinence des « attaques » (v0.11)
# Les mots « attaque / ataque / attack / explosion » sont très ambigus : sport, politique, animaux, accidents
# domestiques, faits divers locaux. Une attaque n'est retenue que si elle est violente ET pertinente pour une
# organisation ou un voyageur : bilan lourd, lieu public ou cible institutionnelle, groupe armé, enlèvement.
GENERIC_ATTACK = ["attack", "attacks", "attacked", "attaque", "attaques", "attaqué", "ataque", "ataques", "atacan",
                  "atacado", "attacco", "angriff", "aanval", "atak", "saldırı", "saldiri", "saldırıya", "напад", "нападение",
                  "هجوم"]
EXPLOSION_WORDS = ["explos", "blast", "explosie", "patlama", "взрыв", "انفجار", "פיצוץ", "爆炸", "ระเบิด", "ledakan",
                   "mlipuko", "milipuko"]   # v0.190 : swahili « mlipuko » = explosion OU flambée (« mlipuko wa kipindupindu »)
INTENT_WORDS = ["bomb", "bombs", "bombe$", "bombes$", "bombing", "attentat", "atentado", "attentato", "anschlag", "terror", "ied",
                "engin explosif", "artefacto explosivo", "explosive device", "car bomb", "voiture piegee", "coche bomba",
                "grenade", "granada", "molotov", "drone", "missile", "rocket", "roquette", "suicide bomber", "kamikaze",
                "sabotage", "sabotaje", "attack", "attaque", "ataque", "angriff", "saldiri", "militant", "jihad",
                "insurg", "rebel", "rebelle", "gunmen", "hommes armes", "hombres armados", "shelling", "strike", "target", "targets",
                "targeted", "targeting", "visant", "vise", "cible", "ciblant", "contra ", "against",
                "بمب", "انتحاری",   # persan (v0.168) : bombe, kamikaze
                "لغم", "الغام", "لغم ارضي",   # v0.215 : arabe, mine (« انفجار لغم بجبل الشعانبي »)
                # v0.216 : arabe d'Irak (« مقتل جنديين بانفجار عبوة ناسفة في ديالى » était lu comme un accident)
                "عبوة ناسفة", "عبوات ناسفة", "عبوة لاصقة", "مفخخة", "قذيفة هاون", "قذائف هاون",
                "ledakan bom", "bom rakitan", "bom bunuh diri", "bomu"]   # v0.190 : indonésien, swahili
ACCIDENT_WORDS = ["gas", "gaz", "fuite", "leak", "combustiv", "combustible", "carburant", "fuel", "station-service",
                  "gas station", "gasolinera", "petrol", "tanker truck", "camion-citerne", "fuga", "vazamento", "pirotecnia", "cohete", "fireworks", "feu d'artifice",
                  "feux d'artifice", "petard", "boller", "transformador", "transformer", "transformateur", "chaudiere",
                  "boiler", "caldera", "cilindro", "bonbonne", "garrafa",
                  "燃气", "燃氣", "煤气", "煤氣", "液化气", "液化氣", "鞭炮", "烟花", "煙花"]   # chinois (v0.170) : gaz, pétards
FIREWORK_WORDS = ["pirotecnia", "cohete", "cohetes", "fireworks", "feu d'artifice", "feux d'artifice", "petard",
                  "petards", "boller", "polvora", "fogos", "鞭炮", "烟花", "煙花"]
ANIMAL_WORDS = ["dog", "dogs", "chien", "chiens", "perro", "perros", "cachorro", "rottweiler", "pitbull", "pit bull",
                "kopek", "собак", "hund", "hunde", "elephant", "requin", "shark", "tiburon", "bear attack", "ours",
                "crocodile", "cocodrilo", "lion", "tigre", "tiger", "serpent", "snake", "loup", "wolf", "jaguar",
                "leopard", "cougar", "puma", "abeilles", "bees", "wasps"]
VIOLENCE_WORDS = ["kill", "killed", "killing", "kills", "dead", "death", "died", "dies", "mort", "morts", "tue", "tues", "tuee", "decede",
                  "muerto", "muertos", "muere", "murio", "fallecido", "morto", "mortos", "morre", "tot", "tote", "getotet",
                  "ermordet", "mata", "matan", "mato", "asesina", "asesinan", "asesinado", "asesinato", "assassin", "murder", "meurtre", "homicid", "muerte", "muertes", "morte", "mortes", "bala", "violent attack", "attaque violente", "olu", "oldu", "hayatini kaybetti", "убит", "погиб", "قتيل", "قتلى", "شهيد", "martyr",
                  "کشته", "زخمی", "مجروح", "جان باخت",   # persan (v0.168) : tués, blessés, morts
                  "dhimasho", "dhintay", "dhaawac", "lagu dilay", "la dilay",   # somali (v0.217) : morts, blessés, tués
                  "死亡", "遇难", "遇難", "身亡", "丧生", "喪生", "罹难", "罹難", "受伤", "受傷", "伤亡", "傷亡",   # chinois (v0.170)
                  "injur", "wound", "hurt", "blesse", "blesses", "herido", "heridos", "lesionad", "ferido", "feridos",
                  "verletzt", "yarali", "ранен", "جرحى", "مصاب", "casualt", "victim", "victime", "victima", "vitima",
                  "gunman", "gunmen", "gunfire", "gunshot", "shot", "shots", "disparo", "disparos", "balazo", "balazos",
                  "balacera", "a tiros", "tiros", "baleado", "arme", "armes", "arma", "armas", "armado", "armados",
                  "armed", "silahli", "knife", "couteau", "cuchillo", "faca", "messer", "machete", "stabb", "poignard",
                  "apunal", "esfaque", "niedergestochen", "erstochen", "bomb", "bombe$", "bomba$", "ied", "grenade", "granada", "explosive", "explosif",
                  "molotov", "drone", "missile", "rocket", "roquette", "mortar", "mortier", "hostage", "otage", "rehen",
                  "refem", "kidnap", "abduct", "enlev", "secuestr", "sequestr", "entfuhr", "rapt", "arson", "incendiaire",
                  "incendiario", "sabotage", "sabotaje", "terror", "jihad", "militant", "insurg", "rebel", "bandit",
                  "gang", "cartel", "sicario", "massacre", "masacre", "tuerie", "chacina", "lynch", "fusillade",
                  "shooting", "tiroteo", "tiroteio", "sparatoria", "schiesserei", "strzelanin", "стрельб",
                  # v0.187 : Mexique (exécutions, tirs), Bangladesh (incendies volontaires, lynchages) ; bengali : tué,
                  # blessé, par balles, lynchage, brûlé
                  "ejecutan", "ejecutado", "ejecutados", "balean", "baleados", "set on fire", "set ablaze",
                  "to death", "নিহত", "আহত", "গুলিতে", "গুলিবিদ্ধ", "গণপিটুনি", "দগ্ধ"]
MASS_WORDS = ["massacre", "masacre", "tuerie", "mass shooting", "chacina", "carnage", "bain de sang", "matanza",
              "strage", "blutbad", "katliam", "бойня", "مجزرة",
              # v0.187 : charniers et crématoires des cartels mexicains (« Hallan fosa clandestina con 15 cuerpos »)
              "fosa clandestina", "fosas clandestinas", "crematorio clandestino", "cuerpos desmembrados"]
PUBLIC_TARGET_WORDS = [
    # lieux publics et transports
    "school", "elementary", "secundaria", "preparatoria", "primaria", "juez", "jueza", "judge", "juge$", "magistrat", "funcionario", "funcionaria", "truck", "trucks", "lorry", "camion", "camiones", "caminhao", "driver", "drivers", "chauffeur", "chofer", "conductor", "transportista", "taxi", "mototaxi", "colectivo", "aid convoy", "aid truck", "aid trucks", "crew", "equipage", "tripulacion", "centro de salud", "health centre", "health center", "centre de sante", "educativa", "students", "estudiantes", "alumnos", "eleves", "etudiants", "estudantes", "ecole", "lycee", "college$", "university", "universite", "universidad", "universidade", "campus",
    "colegio", "escuela", "escola", "schule", "okul", "universitesi", "hospital$", "hospitals$", "hopital$", "hopitaux", "clinic$", "clinique$",
    "market", "marche", "mercado", "markt", "bazaar", "souk", "mall", "centre commercial", "shopping", "supermarket",
    "supermarche", "hotel", "restaurant", "cafe", "kahvehane", "bar", "nightclub", "discotheque", "boite de nuit",
    "discoteca", "festival", "bus", "autobus", "omnibus", "combi", "minibus", "train", "tren", "metro", "subway",
    "tram", "station", "gare", "estacion", "bahnhof", "hauptbahnhof", "airport", "aeroport", "aeropuerto", "aeroporto",
    "flughafen", "port ", "ferry", "highway", "autoroute", "carretera", "rodovia", "axe ",
    "puente", "puentes", "peaje", "torre electrica", "torres electricas",   # v0.189 : sabotages en Équateur
    "prajurit", "tni", "polri", "brimob", "pos polisi", "polsek", "polres", "gereja", "masjid", "pasar",   # v0.190
    "ranger", "rangers", "paramilitary", "defence volunteer", "defence volunteers", "defense volunteer",   # v0.222 : Sud thaï
    "defense volunteers",
    "church", "eglise", "iglesia", "igreja", "kirche", "mosque", "mosquee", "mezquita", "moschee", "synagog", "temple",
    "pagoda", "shrine", "pilgrim", "pelerin", "crowd", "foule", "multitud", "rassemblement", "parade", "defile",
    # cibles institutionnelles, économiques, humanitaires
    "embassy", "ambassade", "embajada", "consulat", "consulate", "police officer", "police officers", "policeman", "policemen", "police station", "police post", "police hq",
    "police headquarters", "police personnel", "police patrol", "cop", "cops", "officers", "law enforcement",
    "policier", "policiers", "commissariat", "gendarm", "policias", "agente", "agentes", "agent", "reten", "carabinero",
    "polizist", "polizisten", "polisi", "полицейск", "tavern", "taverne", "pub", "supplier", "defence", "defense company", "army", "armee", "ejercito", "exercito", "military",
    "militaire", "militar", "soldier", "soldat", "soldado", "troops", "checkpoint", "security post", "security forces",
    "forces de securite", "fuerzas de seguridad", "base ", "barracks", "caserne", "cuartel", "convoy", "convoi",
    "patrol", "patrouille", "government", "gouvernement", "gobierno", "ministry", "ministere", "ministerio",
    "parliament", "parlement", "congres", "town hall", "mairie", "prefecture", "court house", "palais de justice",
    "prison", "carcel", "company", "entreprise", "empresa", "factory", "usine", "fabrica", "plant", "mine ", "minas",
    "pipeline", "oleoduc", "gazoduc", "refinery", "raffinerie", "oil field", "power station", "centrale", "tanker",
    "ship", "navire", "buque", "vessel", "tourist", "touriste", "turista", "tourismus", "foreigner", "etranger",
    "extranjero", "expat", "aid worker", "humanitar", "ngo", "ong", "united nations", "onu", "peacekeep", "casque bleu",
    "journalist", "journaliste", "periodista", "jornalista", "reporter",
    # personnalités politiques
    "mayor", "maire", "alcalde", "exalcalde", "prefeito", "sindaco", "burgermeister", "politician", "politicien",
    "politico", "politiker", "candidate", "candidat", "candidato", "deputy", "depute", "diputado", "deputado", "mp ",
    "senator", "senateur", "senador", "minister", "ministre", "ministro", "governor", "gouverneur", "gobernador",
    "governador", "president", "leader", "chef de parti", "party", "parti$", "partido", "opposition", "activist",
    "militant politique", "elu ", "councillor", "conseiller", "concejal", "vereador", "official", "responsable",
    # lieux de sûreté spécifiques
    "business", "commerce", "commerçant", "comerciante", "negocio", "is yeri", "boutique", "shop ", "store ", "bank",
    "banque", "banco", "atm", "jewel", "bijouterie"]
ARMED_GROUP_WORDS = ["gang", "gangs", "cartel", "narco", "sicario", "sicarios", "bandit", "bandits", "bandidos",
                     "gunmen", "armed men", "hommes armes", "individus armes", "hombres armados", "homens armados",
                     "bewaffnete", "silahli kisi", "militant", "militants", "jihad", "terror", "insurg", "rebel",
                     "rebelle", "rebeldes", "russia", "point de deal", "narcotrafic", "narchomicide", "narcobandit", "trafic de drogue", "drug-related", "russian", "russians", "russe", "russes", "ruso", "rusos", "israeli", "israelien", "idf", "tsahal", "rsf", "wagner", "africa corps", "taliban", "pkk", "m23", "adf", "codeco", "janjaweed", "tatmadaw", "junta", "militia", "milice", "milicia", "isis", "isil", "daech", "daesh", "etat islamique",
                     "islamic state", "al-shabaab", "shabaab", "boko haram", "iswap", "jnim", "aqmi", "al-qaeda",
                     "al qaida", "hamas", "hezbollah", "houthi", "ttp", "bla ", "farc", "eln ", "clan del golfo",
                     "mara ", "maras", "ms-13", "barrio 18", "crime organise", "organized crime", "crimen organizado",
                     "silahli saldiri", "vooraad", "coupeurs de route", "con drones", "drones explosivos", "drone attack",
                     "fuerza publica", "fuerzas armadas", "force publique", "embuscade", "ambush", "emboscada",
                     "kidnap", "enlev", "secuestr", "sequestr", "entfuhr", "rapt", "hostage", "otage", "rehen", "ransom",
                     "rancon", "rescate", "piracy", "pirates", "piraterie", "extorsion", "extortion",
                     # v0.188 : Soudan du Sud et Tchad (razzias de bétail, jeunes armés, armée et opposition armée)
                     "cattle raiders", "cattle rustlers", "armed youth", "armed youths", "spla-io", "splm-io", "sspdf",
                     "white army", "nas fighters", "voleurs de betail",
                     # v0.189 : Équateur (groupes déclarés terroristes en 2024) et Salvador
                     "los lobos", "los choneros", "los tiguerones", "chone killers", "los lagartos",
                     "grupos de delincuencia organizada", "grupo de delincuencia organizada", "banda criminal",
                     "bandas criminales", "mara salvatrucha", "pandilleros", "extorsionadores", "vacunadores"]
AFTERMATH_WORDS = [
    "captura a dos", "captura a tres", "captura al ", "captura a presunt", "capturan a",   # v0.203
    "arrested", "arrests", "arrest ", "charged", "charges", "suspect identified", "identified", "arraign", "indictment",
    "accused", "accuse ", "accusee", "remand", "custody", "detains", "detained", "sentencing", "lawyer", "captured",
    "suspects named", "named as", "witnesses", "buried", "burial", "enterre", "sepultan", "identidad", "identity",
    "crime scene", "old video", "ancienne video", "allanamiento", "retienen", "pedido de secuestro", "la trama",
    "families of", "family of", "familles de", "familias de", "familia de", "justice march",
    "attorney", "interpelle", "interpelles", "interpellation", "arrete", "arretes", "interpellee", "avocat", "la defense",
    "l'enquete", "enqueteur", "enqueteurs", "temoin", "temoins", "appel a temoin", "instruction", "juge d'instruction",
    "capturan", "capturaron", "capturado", "detenido", "detenidos", "demoraron", "se entrega", "carcel para",
    "judicializado", "imputan", "formalizado", "prision preventiva", "preso", "presos", "suspeito foi", "gefasst",
    "festgenommen", "verhaftet", "opgepakt", "aangehouden", "voorgeleid", "tutuklandi", "gozalti", "yakalandi",
    "задержан", "арестован", "mourns", "mourned", "funeral", "obseques", "hommage", "tribute", "honors", "honoured",
    "honored", "medaille", "decore", "heroism", "hero", "heros", "what we know", "ce que l'on sait", "lo que se sabe",
    "o que se sabe", "was wir wissen", "asi fue", "nuevo video", "new video", "details emerge", "new details",
    "nowe informacje", "reacts", "reagit", "first lesson", "ilk ders", "son yolculuguna", "urges probe",
    "independent probe", "rights group", "survivors", "survivants", "sobrevivientes", "one year after", "un an apres",
    "a year after", "years after", "ans apres", "anos despues", "memorial", "gedenk", "vigil", "veillee",
    "trial", "proces$", "juicio", "prozess"]
EVACUATION_WORDS = ["evacuat", "evacu", "evacua", "shelter in place", "shelter-in-place", "lockdown", "confinement",
                    "bouclage", "perimetre de securite", "эвакуац", "tahliye", "raeumung", "räumung"]
SPECIFIC_ATTACK = ["atentado", "attentat", "attentato", "anschlag", "bombing", "bomb", "car bomb", "voiture piegee",
                   "coche bomba", "ied", "grenade", "suicide bomber", "kamikaze", "sabotage", "sabotaje", "terror",
                   "jihad", "hostage", "otage", "rehen", "refem", "kidnap", "enlev", "secuestr", "sequestr", "entfuhr",
                   "rapt", "ambush", "embuscade", "emboscada", "massacre", "masacre", "fusillade", "shooting",
                   "tiroteo", "tiroteio", "sparatoria", "stabbing", "arson", "incendie criminel"]
SECURITY_TARGET_WORDS = ["security post", "checkpoint", "police", "policier", "gendarm", "army", "armee", "military",
                         "militaire", "soldier", "soldat", "troops", "base$", "barracks", "caserne", "convoy", "convoi",
                         "patrol", "patrouille", "government", "gouvernement", "govt", "ministry", "ministere", "embassy",
                         "ambassade", "consulate", "consulat", "mosque", "mosquee", "church", "eglise", "synagog",
                         "temple", "shrine", "market", "marche", "bazaar", "souk", "bus$", "buses$", "school", "ecole",
                         "university", "universite", "mall", "hotel", "restaurant", "cafe", "stadium", "crowd", "foule",
                         "rally", "meeting", "embassy", "pipeline", "oleoduc", "gazoduc", "rail", "railway", "via ferrea",
                         "voie ferree", "bridge", "pont", "airport", "aeroport", "checkpoint", "office of", "headquarters",
                         "siege",
                         "pos polisi", "polsek", "polres", "markas", "gereja", "masjid", "pasar", "prajurit",   # v0.190
                         # v0.222 : Sud de la Thaïlande, paramilitaires (rangers) et volontaires de défense des villages
                         "ranger", "rangers", "paramilitary", "defence volunteer", "defence volunteers", "defense volunteer",
                         "defense volunteers"]
THREAT_WORDS = ["threat", "threats", "menace", "menaces", "amenaza", "amenazas", "ameaca", "drohung", "tehdit", "угроз",
                "hoax", "canular", "alerte a la bombe", "bomb threat", "alerta de bomba", "fausse alerte"]
_GENERIC_ATTACK_RE = _word_re(GENERIC_ATTACK)
_EXPLOSION_RE = _word_re(EXPLOSION_WORDS)
_INTENT_RE = _word_re(INTENT_WORDS)
_ACCIDENT_RE = _word_re(ACCIDENT_WORDS)
_FIREWORK_RE = _word_re(FIREWORK_WORDS)
_ANIMAL_RE = _word_re(ANIMAL_WORDS)
VIOLENCE_WORDS += langs.words("dead")
VIOLENCE_WORDS += AM_DEAD   # amharique (v0.171)
VIOLENCE_WORDS += UR_DEAD   # ourdou (v0.186)
VIOLENCE_WORDS += ID_DEAD   # indonésien (v0.190)
VIOLENCE_WORDS += ["قتيلين", "قتيلان", "قتيلا", "مصرع", "جريح", "جريحين", "جريحا"]   # v0.216 : arabe, « يخلف قتيلين »
_VIOLENCE_RE = _word_re(VIOLENCE_WORDS)
_MASS_RE = _word_re(MASS_WORDS)
_PUBLIC_TARGET_RE = _word_re(PUBLIC_TARGET_WORDS)
ARMED_GROUP_WORDS += ["gängen", "gängkonflikt", "bandekonflikt", "'yan bindiga", "waasi", "magaidi", "banditi",
                      # v0.170 : groupes séparatistes armés du Cameroun anglophone ; « séparatistes » seul reste
                      # ambigu (manifestations catalanes, partis) et n'est compté comme groupe armé qu'avec « combattants »
                      "amba boys", "amba fighters", "ambazonia", "separatist fighters", "armed separatists",
                      "separatistes armes", "combattants separatistes",
                      # v0.214 : colons armés qui attaquent les communautés indigènes de Bosawás (Nicaragua)
                      "colonos armados",
                      # v0.171 : Éthiopie (Fano, OLA), Afghanistan (Front national de résistance, État islamique-Khorasan)
                      "fano militia", "fano fighters", "fano forces", "fano militants", "ola fighters", "ola militants",
                      "oromo liberation army", "ola-shene", "national resistance front", "afghanistan freedom front",
                      "iskp", "is-k", "isis-k", "islamic state khorasan", "islamic state-khorasan",
                      "ታጣቂዎች", "ታጣቂዎቹ", "የታጠቁ ኃይሎች", "ፋኖ", "የፋኖ",
                      # v0.186 : Nigeria (Lakurawa, Ansaru), Haïti (coalitions de gangs), Pakistan (TTP, groupes interdits)
                      "lakurawa", "ansaru", "viv ansanm", "gran grif", "5 segonn", "village de dieu", "gangs armes",
                      "fitna al-khawarij", "khawarij", "خوارج", "کالعدم",
                      # v0.190 : Indonésie (séparatistes armés de Papouasie, réseaux jihadistes), Ouganda (guerriers
                      # karimojong des razzias de bétail), Tanzanie (insurgés du Mozambique voisin)
                      "kkb", "kelompok kriminal bersenjata", "kelompok separatis teroris", "tpnpb", "tpnpb-opm",
                      "orang tak dikenal", "otk", "jamaah ansharut daulah", "mit poso", "karimojong warriors",
                      "karamojong warriors", "armed karimojong", "ahlu sunna wal jamaa",
                      # v0.215 : Maghreb. Front Polisario (tirs de projectiles sur Smara et Mahbès, Sahara occidental) ;
                      # maquis jihadistes d'Algérie et de Tunisie (Jund al-Khilafa, Okba Ibn Nafaa) ; « éléments de
                      # soutien aux groupes terroristes » reste une arrestation, hors carte
                      "polisario", "front polisario", "البوليساريو", "جبهة البوليساريو", "jund al-khilafa",
                      "jund al khilafa", "okba ibn nafaa", "katibat okba", "عقبة بن نافع", "جند الخلافة",
                      # v0.222 : insurrection du Sud de la Thaïlande (BRN) ; enlèvements contre rançon au large de Sabah
                      # (Abu Sayyaf) ; « BRN » seul reste hors liste (sigle trop court)
                      "barisan revolusi nasional", "brn insurgents", "brn militants", "brn separatists",
                      "southern insurgents", "southern insurgency", "abu sayyaf", "kidnap-for-ransom group"]
_ARMED_GROUP_RE = _word_re(ARMED_GROUP_WORDS)
_AFTERMATH_RE = _word_re(AFTERMATH_WORDS)
_THREAT_RE = _word_re(THREAT_WORDS)
_EVAC_RE = _word_re(EVACUATION_WORDS)
_SECURITY_TARGET_RE = _word_re(SECURITY_TARGET_WORDS)
_SPECIFIC_RE = _word_re(SPECIFIC_ATTACK)
_NONLATIN = re.compile(r"[\u0590-\u06FF\u0750-\u077F\u0E00-\u0E7F\u0980-\u09FF\u1200-\u139F\u3400-\u9FFF"
                       r"\u0370-\u03FF\u0530-\u058F\u0900-\u097F\u0B80-\u0BFF\u10A0-\u10FF\u1000-\u109F\u1780-\u17FF"
                       r"\u3040-\u30FF\uAC00-\uD7AF]")   # + grec, arménien, dévanagari, tamoul, géorgien, birman, khmer, kana, hangul
_TOLL2_RE = re.compile(r"(?:toll|bilan|saldo|balance)\D{0,25}?(\d{1,4})", re.I)
_NUM_WORDS = {"två": 2, "fyra": 4, "fem": 5, "két": 2, "három": 3, "négy": 4, "dva": 2, "dvije": 2,
              "tri": 3, "doi": 2, "două": 2, "trei": 3, "patru": 4, "cinci": 5, "δύο": 2, "τρεις": 3, "τέσσερις": 4,
              "два": 2, "двое": 2, "три": 3, "трое": 3, "четыре": 4, "пять": 5, "пятеро": 5, "десять": 10,
              "one": 1, "un": 1, "una": 1, "uno": 1, "une": 1, "um": 1, "uma": 1, "two": 2, "deux": 2, "dos": 2, "duas": 2, "dois": 2, "due": 2, "zwei": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "dozen": 12,
              "dozens": 24, "trois": 3, "quatre": 4, "cinq": 5, "sept": 7, "huit": 8, "neuf": 9, "dix": 10,
              "dizaine": 10, "dizaines": 20, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8,
              "nueve": 9, "diez": 10, "decena": 10, "decenas": 20, "quatro": 4, "sete": 7, "oito": 8, "dez": 10,
              "tre": 3, "quattro": 4, "cinque": 5, "drei": 3, "vier": 4, "funf": 5, "sechs": 6, "zehn": 10,
              # v0.190 : indonésien (« lima » écarté : Lima, Pérou) et swahili (« watu watano wauawa »)
              "dua": 2, "tiga": 3, "empat": 4, "enam": 6, "tujuh": 7, "delapan": 8, "sepuluh": 10, "puluhan": 20,
              "wawili": 2, "watatu": 3, "wanne": 4, "watano": 5, "kumi": 10}
_NUM_NORM = {norm(k): v for k, v in _NUM_WORDS.items()}
# morts et blessés des langues ajoutées en v0.25 (« 5 dræbte », « 3 morți », « 10 halott »…), écritures alphabétiques
_RU_DEAD = ["погибли", "погибло", "погибших", "погиб", "убиты", "убитых", "ранены", "раненых", "пострадали", "пострадавших",
            "загинули", "загиблих", "поранені", "поранених", "постраждали"]
_LANG_DEAD = "|".join(sorted({re.escape(norm(w)) for w in langs.words("dead") + _RU_DEAD + ID_DEAD if not _NONLATIN.search(w)},
                             key=len, reverse=True))
_TOLL_RE = re.compile(r"(?<!\w)(\d{1,4}|" + "|".join(norm(w) for w in _NUM_WORDS) + r")(?!\w)"
                      r"(?!\s*-?\s*(?:year|yr|ans?\b|anos|ano\b|jahr|yas|month|mois|meses))(?:\W+\w+){0,3}?\W+"
                      r"(?:dead|killed|die|morts?|tues?|blesses?|muertos?|muertas?|muertes|fallecid[oa]s?|heridos?|heridas?|lesionad[oa]s?|mortos?|feridos?|"
                      r"morti|feriti|tote|verletzte|olu|yarali|people|personnes|personas|pessoas|persone|menschen|"
                      r"victims?|victimes?|victimas?|injured|wounded|casualties|کشته|زخمی|مجروح|" + _LANG_DEAD + ")", re.I)   # persan (v0.168)


_DEAD_TOLL_RE = re.compile(r"(?<!\w)(\d{1,4}|" + "|".join(norm(w) for w in _NUM_WORDS) + r")(?!\w)"
                           r"(?!\s*-?\s*(?:year|yr|ans?\b|anos|ano\b|jahr|yas|month|mois|meses))(?:\W+\w+){0,3}?\W+"
                           r"(?:dead|killed|die[ds]?|morts?|tues?|muertos?|muertas?|muertes|mueren|murieron|fallecid[oa]s|asesinad[oa]s|mortos?|morrem|"
                           r"morti|tote|olu|fallecidos|کشته|" + _LANG_DEAD + ")", re.I)


# chinois (v0.170) : « 已造成5人死亡 », « 12名矿工遇难 », « 3人受伤 » (chiffres arabes ; 1 à 4 sinogrammes entre le
# nombre et le verbe : 人, 名, 名矿工…). Les années (« 2026年 ») ne sont pas des bilans.
_ZH_DEAD = "死亡|遇难|遇難|身亡|丧生|喪生|罹难|罹難"
_ZH_TOLL_RE = re.compile(r"(\d{1,5})\s*(?:人|名|位)[\u3400-\u9fff]{0,3}?(?:" + _ZH_DEAD + "|受伤|受傷|伤亡|傷亡)")
_ZH_DEAD_RE = re.compile(r"(\d{1,5})\s*(?:人|名|位)[\u3400-\u9fff]{0,3}?(?:" + _ZH_DEAD + ")")


# amharique (v0.171) : « 15 ሰዎች ተገደሉ » (15 personnes ont été tuées), « 8 ሰዎች ሞቱ » (8 personnes sont mortes) ; un ou deux
# mots au plus entre le nombre et le verbe.
_AM_DEAD = "|".join(AM_DEAD[:6])
_AM_DEAD_RE = re.compile(r"(?<!\d)(\d{1,5})\s+(?:\S+\s+){0,2}?(?:" + _AM_DEAD + r")")
_AM_TOLL_RE = re.compile(r"(?<!\d)(\d{1,5})\s+(?:\S+\s+){0,2}?(?:" + "|".join(AM_DEAD[:8]) + r")")   # + blessés


# ourdou (v0.186) : « 5 افراد جاں بحق » (5 personnes mortes), « 3 پولیس اہلکار شہید » ; chiffres latins ou
# arabo-persans (int() les lit), deux mots au plus entre le nombre et le verbe.
_UR_DEAD_RE = re.compile(r"(?<!\d)(\d{1,5})\s+(?:\S+\s+){0,2}?(?:" + "|".join(UR_DEAD[:4]) + r")")
_UR_TOLL_RE = re.compile(r"(?<!\d)(\d{1,5})\s+(?:\S+\s+){0,2}?(?:" + "|".join(UR_DEAD) + r")")   # + blessés


_BOTH_RE = re.compile(r"(?:muert[oa]s?|killed|dead|mort|tue)\W+(?:\w+\W+){0,2}?(?:herid[oa]s?|lesionad[oa]s?|injured|wounded|blesse)")


# v0.214 : « Matan a dos campesinos en Jinotega », « Asesinan a 3 jóvenes » (le nombre suit « a »)
_ES_KILL_RE = re.compile(r"\b(?:matan|mataron|asesinan|asesinaron|ejecutan|ejecutaron|acribillan|acribillaron) a "
                         r"(?:al menos )?(\d{1,4}|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce)\b")
_ES_NUM = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
           "once": 11, "doce": 12}


def casualty_toll(t, dead_only=False):
    """Plus grand bilan (morts, ou morts et blessés) lisible dans le titre normalisé, 0 sinon."""
    best = 0
    for m in _ES_KILL_RE.finditer(t):
        v = m.group(1)
        n = int(v) if v.isdigit() else _ES_NUM[v]
        best = max(best, 0 if 1900 <= n <= 2100 else n)
    for m in _TOLL2_RE.finditer(t):
        n = int(m.group(1))
        best = max(best, 0 if 1900 <= n <= 2100 else n)
    for m in KILLS_RE.finditer(t):   # « kills 4 colleagues », « tue au moins 3 »
        if m.group(0).split()[0] not in ("fait", "deja", "dejan"):
            n = int(m.group(1))
            best = max(best, 0 if 1900 <= n <= 2100 else n)
    for m in (_DEAD_TOLL_RE if dead_only else _TOLL_RE).finditer(t):
        v = m.group(1)
        n = int(v) if v.isdigit() else _NUM_NORM.get(v, 0)
        if 1900 <= n <= 2100:  # une année, pas un bilan
            continue
        best = max(best, n)
    for m in (_ZH_DEAD_RE if dead_only else _ZH_TOLL_RE).finditer(t):   # chinois (v0.170)
        best = max(best, int(m.group(1)))
    for m in (_AM_DEAD_RE if dead_only else _AM_TOLL_RE).finditer(t):   # amharique (v0.171)
        best = max(best, int(m.group(1)))
    for m in (_UR_DEAD_RE if dead_only else _UR_TOLL_RE).finditer(t):   # ourdou (v0.186)
        best = max(best, int(m.group(1)))
    if not dead_only:   # « un muerto y dos heridos » : morts et blessés s'additionnent
        best = max(best, sum(_NUM_NORM.get(m.group(1), 0) if not m.group(1).isdigit() else
                             (0 if 1900 <= int(m.group(1)) <= 2100 else int(m.group(1))) for m in _TOLL_RE.finditer(t)))
        if _BOTH_RE.search(t):   # « deja muerto y mujer herida »
            best = max(best, 2)
    return best


def heavy_toll(t):
    """Bilan lourd : au moins 3 morts ou 5 victimes."""
    return casualty_toll(t, dead_only=True) >= 3 or casualty_toll(t) >= 5


def notable_toll(t):
    """Bilan notable pour une attaque armée de droit commun : au moins 2 morts ou 3 victimes (v0.23)."""
    return casualty_toll(t, dead_only=True) >= 2 or casualty_toll(t) >= 3


# v0.217 : un engin piégé qui explose n'est jamais un fait divers (« Car bomb explodes in Manbij », « Roadside bomb hits
# convoy ») ; l'attaque d'un poste de sûreté non plus (« Attaque d'un poste de gendarmerie à Bassikounou », « Attack on
# army base in Lower Shabelle ») ; « le maire attaque la gendarmerie en justice » n'a ni article ni lieu attaqué
_DEVICE_RE = re.compile(r"\b(?:car|truck|roadside|vehicle-borne|motorcycle) bombs?\b|\bvoitures? piegees?\b|\bcoches? bomba\b|"
                        r"\bengins? explosifs? improvises?\b|\bvbied|\bieds?\b|"
                        # somali : explosion, attaque, tirs, enlèvement, mine (« Qarax ka dhacay Muqdisho », « Weerar lagu
                        # qaaday saldhig ciidan ») ; mots propres au somali, sans autre sens dans les langues lues
                        r"\b(?:qarax|qaraxyo|weerar|weerarro|toogasho|afduub|miino)\b", re.I)
_POST_ATTACK_RE = re.compile(r"\b(?:attaque|attaques|attack|attacks|assault) "
                             r"(?:d'un|d'une|du|de la|contre (?:un|une|le|la)|on(?: a| an| the)?) "
                             r"(?:\w+ ){0,2}(?:poste|postes|camp|caserne|commissariat|brigade|convoi|base|check-?point|post|"
                             r"outpost|barracks|police station|convoy)s?\b", re.I)


def attack_relevance(t):
    """Motif d'exclusion d'un titre classé « attaque » (texte normalisé), ou None s'il faut le garder."""
    if _CYBER_ATTACK_RE.search(t):
        return None   # v0.203 : « isolates server after cyberattack » rangé en « attaque » : pas hors sujet pour autant
    if _ANIMAL_RE.search(t):
        return "animal"
    if _FIREWORK_RE.search(t):
        return "accident"
    if _THREAT_RE.search(t) and casualty_toll(t) == 0 and not _MASS_RE.search(t) and not _EVAC_RE.search(t) \
            and not _NONLATIN.search(t):
        return "menace"
    if _EXPLOSION_RE.search(t) and not _INTENT_RE.search(t) and not _GENERIC_ATTACK_RE.search(t):
        # explosion sans intention affichée : retenue comme attaque seulement si elle frappe une cible de sûreté
        # … ou, depuis la v0.203, si elle tue au moins 3 personnes sans cause accidentelle citée (« Explosion à Damas : trois morts »)
        return None if (_SECURITY_TARGET_RE.search(t) or casualty_toll(t, dead_only=True) >= 3) and not _ACCIDENT_RE.search(t) else "accident"
    if _NONLATIN.search(t):
        return None  # mots-clés hébreu, arabe, thaï, chinois… déjà spécifiques (tir, enlèvement)
    if _ARMED_GROUP_RE.search(t) or _MASS_RE.search(t) or _DEVICE_RE.search(t) or _POST_ATTACK_RE.search(t):
        return None
    if not _VIOLENCE_RE.search(t) and not _SPECIFIC_RE.search(t) and casualty_toll(t, dead_only=True) < 3:
        return "hors sujet"  # « Google attaque… », « le maire attaque l'opposition », sport
    # « transporté à l'hôpital » : la victime, pas une attaque contre un hôpital
    tt = _HOSPITAL_RE.sub(" ", t)
    if heavy_toll(t) or notable_toll(t) or _PUBLIC_TARGET_RE.search(tt) or _OPEN_VIOLENCE_RE.search(t):
        return None
    return "fait divers"


RETRO_WORDS = ["obras", "project", "projet", "proyecto", "projeto", "delayed", "recensement", "how to protect",
               "como protegerse", "comment se proteger", "is ready for", "ready for the next", "prepared for", "simulazione",
               "simulacion", "iddia", "one year after", "un an apres", "a un ano", "a un trimestre", "years after",
               "ans apres", "balance con", "parti'de", "lessons from", "lecons", "retour sur", "look back", "recuerdan",
               "remember", "se souvenir", "study", "etude", "investigaciones", "research", "recherche", "report finds",
               "critica", "criticises", "criticizes", "podria", "could", "pourrait", "may face", "risk of", "climate change",
               "changement climatique", "cambio climatico", "work on", "works on", "travaux", "remise de", "donation", "don de",
               "malgre", "despite", "faits et informations", "facts and", "ce qui va changer", "face aux", "tanggul",
               "perbaikan", "salles rafraichies"]
_RETRO_RE = _word_re(RETRO_WORDS)
_MAG_RE = re.compile(r"(\d[.,]\d)\s*(?:m|sr|richter|ριχτερ|рихтер|balla|балла|баллов|bal)(?!\w)|(?:magnitud[eo]?|magnitudo|mag\.?|m|mw|ml|magnitude|sismo|seisme|earthquake|quake|terremoto|temblor|deprem)\s*(?:de\s*|of\s*|:\s*)?(\d(?:[.,]\d)?)(?!\d)"
                     r"|(\d(?:[.,]\d)?)\s*(?:de\s+|-)?(?:magnitud[eo]?|magnitude|buyuklugunde|درجات|richter|sr\b)", re.I)
QUAKE_IMPACT = ["dead", "killed", "died", "mort", "morts", "muerto", "muertos", "mortos", "olu", "injur", "blesse",
                "herido", "ferido", "yarali", "damage", "degats", "danos", "hasar", "collapse", "effondr", "derrumb",
                "desab", "tsunami", "victim", "victime", "evacu", "destroy", "detruit", "destruy", "houses", "maisons",
                "viviendas", "casas", "jolts", "strong", "powerful", "violent", "puissant", "fuerte", "forte", "guclu",
                "siddetli", "injuries"]
QUAKE_IMPACT += langs.words("dead") + ["震度", "津波", "被害", "cunami", "tsunami"]
_QUAKE_IMPACT_RE = _word_re(QUAKE_IMPACT)
_CONFLICT_EVENT_RE = _word_re(["airstrike", "airstrikes", "air strike", "air strikes", "deadly", "retake", "retakes",
                               "recapture", "takes control", "toma el control", "prend le controle", "shell", "shells",
                               "strike", "strikes", "frappe", "clash", "clashes", "affrontement", "enfrentamiento", "attack",
                               "attaque", "ataque", "offensive", "ofensiva", "shelling", "bombard", "drone", "missile",
                               "captur", "seize", "seized", "advance", "avance", "fighting", "combats", "battle", "bataille",
                               "ambush", "embuscade", "raid", "incursion", "invasion", "ceasefire", "cessez-le-feu",
                               "enfrentamientos", "confrontos", "gefecht", "kampfe", "удар", "обстрел", "бой", "غارة", "قصف",
                               "اشتباك", "حملہ", "حملے",
                               # v0.203 : arabe (استهداف : prise pour cible ; توغل : incursion ; مقتل : mort de… ; شهيد), hébreu, italien
                               "استهداف", "توغل", "اختطاف", "مقتل", "شهيد", "معارك", "مسيرات تضرب", "עימות", "ירי ", "sotto attacco",
                               # v0.214 : khmer (heurts frontaliers avec la Thaïlande : « ប៉ះទង្គិច » affrontement,
                               # « បាញ់ផ្លោង » bombardement, « បាញ់ប្រហារ » tirs)
                               "ប៉ះទង្គិច", "បាញ់ផ្លោង", "បាញ់ប្រហារ",
                               # v0.215 : Sahara occidental (tirs de projectiles sur Smara et Mahbès)
                               "projectiles tires sur", "tirs de projectiles", "سقوط قذائف",
                               "قذائف على",
                               # v0.216 : arabe, prise pour cible (« مسيرة إسرائيلية تستهدف دراجة نارية »)
                               "تستهدف", "استهدفت", "يستهدف", "mortar",
                               # v0.217 : mines et restes explosifs de guerre (« انفجار لغم من مخلفات الحرب في ريف إدلب »)
                               "انفجار لغم",
                               # v0.217 : somali (« Dagaal culus oo ka dhacay Galmudug » : de violents combats ;
                               # « dagaal » seul veut aussi dire « guerre » ou « lutte » et reste écarté)
                               "dagaal culus", "dagaal ka dhacay", "dagaal ku dhexmaray", "dagaallo culus",
                               "dagaal ka socda", "duqeyn", "weerar", "qarax",
                               # v0.218 : nord du Bénin et du Togo (« Des soldats sautent sur une mine artisanale »)
                               "saute sur une mine", "saute sur un engin", "sautent sur une mine",
                               "sautent sur un engin",
                               # v0.219 : Casamance (« Accrochage entre l'armée et le MFDC à Sindian »)
                               "accrochage entre", "accrochages entre", "accrochage avec", "accrochages avec",
                               # v0.223 : Papouasie-Nouvelle-Guinée (« Tribal warfare claims 20 lives in Hela »), Arabie
                               # saoudite (« Houthi drone intercepted », « اعتراض صاروخ باليستي »)
                               "tribal warfare claims", "tribal fighting claims", "tribal fight claims",
                               "tribal violence erupts", "tribal fighting erupts", "tribal fight erupts", "tribal war erupts",
                               "intercepted", "intercepts", "اعتراض صاروخ", "اعتراض صواريخ", "اعتراض مسيرة",
                               "اعتراض مسيرات", "اعتراض وتدمير", "اعتراض طائرة", "اعتراض طائرات"])
# (liste _CONFLICT_EVENT_RE ci-dessus) v0.186 : ourdou « ڈرون حملہ » (attaque de drone)
_LOCAL_POLITICS_RE = _word_re(["municipal", "municipales", "maire", "mayor", "alcalde", "conseil municipal", "city council",
                               "mla", "state assembly", "assembly election", "election petition", "la justice annule",
                               "high court", "supreme court", "cour supreme", "cour d'appel"])
_INDUSTRIAL_RE = _word_re(["plant", "planta", "usine", "factory", "fabrica", "refinery", "raffinerie", "refineria", "mine$",
                           "pipeline", "gazoduc", "oleoduc", "depot", "entrepot", "warehouse", "chemical", "chimique",
                           "quimica", "port$", "terminal", "power station", "centrale",
                           "化工", "工厂", "工廠", "煤矿", "煤礦", "矿井", "礦井", "厂房", "廠房", "仓库", "倉庫"])   # chinois (v0.170)
_INFRA_IMPACT_RE = _word_re(["blackout", "power outage", "panne", "coupure", "apagon", "apagao", "stromausfall", "closed",
                             "ferme", "cerrado", "shutdown", "derail", "deraill", "descarril", "plane crash", "crash d'avion",
                             "dam$", "barrage", "pipeline", "gazoduc", "internet", "traffic", "trafic", "disrupt", "perturb"])
_SMALL_ACCIDENT_RE = _word_re(["crane", "grue", "scaffold", "echafaudage", "construction site", "chantier", "balcon",
                               "balcony", "wall collapse", "mur$", "building site"])


# v0.203 : violence ouverte ou enlèvement par des hommes armés, dite sans mot de « crime organisé » (audit des rejets du
# 26/12/2026 : « un pasteur enlevé par des hommes armés », « balacera en la rambla », « 14 killed in clashes between communities »)
_CYBER_ATTACK_RE = re.compile(r"\b(?:cyber-?attacks?|cyberattaques?|ciberataques?|attacco informatico|ransomware|rancongiciel)\b", re.I)
_ARMED_ATTACK_RE = re.compile(r"\b(?:armed attack|ataque armado|attaque armee|balaceras?)\b", re.I)   # seulement avec un bilan notable
_OPEN_VIOLENCE_RE = re.compile(
    r"\b(?:shoot-?out|gunfire|gunmen|gunman|armed (?:men|assailants|group)|deadly shooting|stampede|bousculade mortelle|open(?:s|ed)? fire|shot at|abduct(?:ed|s|ion)|clashes|"
    r"mayor|governor|candidate|activist|journalist|hommes armes|ouvr(?:e|ent|ert) le feu|balean|balearon|"
    r"alcalde|presidente municipal|periodista|activista|ataque a tiros|tiroteio|silahli saldiri|kursun yagdir)", re.I)
_FUNERAL = r"(?:funerals?|funeral prayers|funerailles|obseques|burial|enterrement|entierro|velorio)"
_FUNERAL_TARGET_RE = re.compile(
    r"\b(?:explosion|explosao|blast|bomb\w*|attack|ataque|attaque|attentat|atentado|shooting|strike|frappe)\W+(?:\w+\W+){0,3}?"
    r"(?:at|during|in|on|hits|targets|en|un|una|durante|lors|pendant|contre|contra|des?|d)\W+(?:\w+\W+){0,2}?" + _FUNERAL + r"\b|"
    r"\b" + _FUNERAL + r"\W+(?:blast|bombing|bomb|explosion|attack|shooting|strike)\b(?!\W+(?:victims?|suspects?))", re.I)


_SPORT_WORDS_RE = re.compile(r"\b(?:arbitros?|referees?|arbitres?|suspenso \w+ jogos?|se manifest(?:a|ou) (?:apos|sobre))\b")


def not_incident(title, cat=None):
    """Titre qui ne décrit pas un incident pouvant toucher une organisation ou un voyageur (motif), sinon None."""
    t = norm(title)
    if cat == "unrest" and _SPORT_WORDS_RE.search(t):
        return "hors sujet"
    why = audit_noise(t, cat)
    if why:
        return why
    if cat in ("earthquake", "flood", "cyclone", "storm", "wildfire", "landslide", "volcano", "drought", "extreme_temp") and _RETRO_RE.search(t):
        return "rétrospective ou projet"
    if cat == "armed_conflict" and not _VIOLENCE_RE.search(t) and not _CONFLICT_EVENT_RE.search(t):
        return "analyse (pas d'incident)"  # « Poutine intensifie l'effort de guerre », « la guerre dans les esprits »
    if cat == "diplomatic" and (_LOCAL_POLITICS_RE.search(t) or _JUDICIAL_RE.search(t)):
        return "politique locale ou judiciaire"
    if cat == "infrastructure" and _EXPLOSION_RE.search(t) and not (heavy_toll(t) or _INDUSTRIAL_RE.search(t)
                                                                     or _SECURITY_TARGET_RE.search(t)):
        return "accident domestique"
    if cat == "infrastructure" and not (heavy_toll(t) or _INFRA_IMPACT_RE.search(t)) and _SMALL_ACCIDENT_RE.search(t):
        return "accident de chantier"
    if cat == "earthquake":
        mags = [float(next(g for g in m.groups() if g).replace(",", ".")) for m in _MAG_RE.finditer(t)]
        if mags and max(mags) < 5:
            return "séisme faible (couvert par l'USGS)"
        if not mags and not _QUAKE_IMPACT_RE.search(t):
            return "séisme sans impact"
    if _JUDICIAL_RE.search(t) and not _MOBILISATION_RE.search(t):
        return "judiciaire"
    if cat not in ("armed_conflict", "terrorism") and _PRIVATE_RE.search(_SUICIDE_ATTACK_RE.sub(" ", t)) \
            and not _PUBLIC_CRIME_RE.search(t):
        return "fait divers"
    if cat == "crime" and not (_PUBLIC_CRIME_RE.search(t) or _OPEN_VIOLENCE_RE.search(t) or casualty_toll(t, dead_only=True) >= 3
                                or (_ARMED_ATTACK_RE.search(t) and notable_toll(t))):
        return "fait divers"
    # v0.203 : « explosion pendant des funérailles » : la cérémonie est la cible, pas une suite de l'attentat
    if cat in ("attack", "crime", "terrorism") and _AFTERMATH_RE.search(_FUNERAL_TARGET_RE.sub(" ", t)) \
            and not _MOBILISATION_RE.search(t):
        return "suites judiciaires ou hommage"
    if cat in ("attack", "crime"):
        return attack_relevance(t)
    return None


# ------------------------------------------------------------------ contexte, pas événement (v0.23)
# Un « événement » de la carte doit pouvoir toucher physiquement un voyageur ou un site. Les titres suivants parlent
# bien de sûreté, mais d'autre chose qu'un fait physique : arrestations et suites d'enquête, complots déjoués,
# déclarations et réactions, analyses, rétrospectives et démentis, travaux de prévention, annonces militaires,
# signaux diplomatiques. Ils restent dans le Fil (contexte) mais ne sont plus placés sur la carte.
VIOLENT_CATS = {"attack", "terrorism", "armed_conflict", "crime"}
ARREST_WORDS = ["arrest", "arrested", "arrests", "jailed", "jail", "detenido", "detenidos", "detenida", "detenidas",
                "detiene", "detienen", "detuvo", "detencion", "aprehend", "captura a", "capturan a", "capturo a",
                "capturados", "capturado", "cae alias", "cae en", "cayo", "caen alias", "desarticul", "interpelle",
                "interpelles", "interpellation", "interpellations", "arrete", "arretes", "arretee", "arrestation",
                "prende", "presos", "preso", "festgenommen", "festnahme", "arrestato", "arrestati", "ditangkap",
                "held for", "cops charge", "police charge", "charges filed", "localiza", "localizan", "localizada",
                "identifies", "ids", "identified as", "identifie", "identifica", "fundraiser", "cagnotte", "cleared in",
                "court told", "acusado", "acusados", "accuses", "relata", "relato", "denuncian falsas", "sigue alojado", "ubicaron",
                "sospechoso de", "ends in", "ended", "resolved", "liberado", "liberada", "liberee", "libere", "freed",
                "held in", "nuevo giro", "proceso contra", "in aula", "collectionn", "transported to", "were transported"]
ARREST_WORDS += langs.words("arrest")
_ARREST_RE = _word_re(ARREST_WORDS)
FRESH_WORDS = ["killed", "kills", "kill", "dead", "dies", "died", "wounded", "injured", "injures", "tue", "tues", "tuee",
               "tuees", "morts", "mort", "blesse", "blesses", "blessee", "muere", "murio", "mueren", "muertos", "muerto",
               "heridos", "herido", "asesinad", "mortos", "morto", "feridos", "ferito", "feriti", "morti", "tote",
               "verletzt", "verletzte", "olu", "yarali", "tewas", "luka",
               "死亡", "遇难", "遇難", "身亡", "丧生", "喪生", "罹难", "罹難", "受伤", "受傷"]   # chinois (v0.170)
FRESH_WORDS += langs.words("dead") + AM_DEAD + UR_DEAD + ID_DEAD
_FRESH_RE = _word_re(FRESH_WORDS)
FOILED_WORDS = ["dejoue", "dejouee", "dejoues", "foil", "foiled", "foils", "thwart", "thwarted", "thwarts", "frustra ",
                "frustran", "frustro", "frustrado", "frustrada", "neutraliza", "neutralizan", "neutralizo", "vereitelt",
                "vereiteln", "sventato", "sventata", "plot", "plots", "plotting", "plotted", "complot", "geplant",
                "planeaban", "planeado", "planned attack", "planning attack", "projetait", "menace d'attentat",
                "entging", "entgehen", "dismantled", "demantele", "desmantel", "متلاشی", "خنثی", "blague", "canular",
                "fausse alerte", "false alarm", "falsa alarma"]
_FOILED_RE = _word_re(FOILED_WORDS)
REACTION_WORDS = ["condemn", "condemns", "condemned", "condamne", "condena", "condenan", "deplore", "deplores", "deplora",
                  "denounce", "denounces", "denonce", "denoncent", "calls for", "call for", "appelle a", "pide", "piden",
                  "pidio", "exige", "exigen", "seeks", "lauds", "salue", "assures", "assure", "promet", "promises", "vows",
                  "says ready", "clarifies", "denies", "deny", "dement", "dementi", "desmiente", "rejects", "responds",
                  "reacts", "tribute", "hommage", "homenaje", "funeral", "funerailles", "obseques", "minute de silence",
                  "visit", "visite", "visita", "se rend", "talks", "summit", "sommet", "cumbre", "convoco", "convoca",
                  "anuncia medidas", "anuncio medidas", "announces", "annonce", "plans to", "to hold", "proposes",
                  "agreement", "accord", "acuerdo", "support for", "supports", "soutien", "appui", "appuyer", "respalda",
                  "blame game", "alleges", "allegue", "accuse", "acusa", "warned israel", "warns that", "official protest",
                  "publient", "publie une liste", "publishes", "anuncia", "anuncio", "comision para", "esclarecer",
                  "laws against", "law against", "loi contre", "ley contra", "legislation", "tackle", "approach is needed",
                  "tells villagers", "resigns", "resign", "demissionne", "dimite", "renuncia", "preoccupe", "preoccupee", "concerned", "preocupa", "preocupado", "ziyaret", "retour au calme", "accalmie", "calm returns", "regresa la calma", "vuelve la calma", "lull"]
_REACTION_RE = _word_re(REACTION_WORDS)
ANALYSIS_WORDS = ["revela", "revelan", "reveal", "reveals", "revealed", "ce que l'on sait",
                  "ce qu'on sait", "lo que se sabe", "explained", "explainer", "takeaways", "analysis", "analyse",
                  "analisis", "las claves", "les cles", "key points", "disminuyen", "en baisse", "drop in",
                  "guerra por el control", "volvio a disparar", "nomina esperto", "indikator", "bisa jadi", "מודיעין", "expert says", "experts say", "plongee", "decryptage", "la historia de", "la historia del",
                  "the story of", "spur fuhrt", "ermittler", "ermittlungen", "report finds", "informe revela",
                  "security vacuum", "sanctuary", "year high", "year low", "highest level", "plus haut niveau", "nivel mas alto", "cabos sueltos", "censors", "criminalis", "of gdp", "du pib", "own estimate", "distraction", "persistira", "never-ending", "politics of", "vive la"]
_ANALYSIS_RE = _word_re(ANALYSIS_WORDS)
_QUESTION_RE = re.compile(r"(?:^|[\s¿:,;—–-])(?:qui|quoi|pourquoi|comment|who|whom|why|how|what|quien|quienes|que hacia|"
                          r"por que|hasta cuando|cuando|wer|warum|wie|perche|apakah|mengapa|kenapa)\b[^?]*\?")
RETRO2_WORDS = ["years ago", "anni fa", "anos atras", "ans apres", "years after", "years since", "ans du", "anniversaire",
                "aniversario", "anniversario", "memorial", "souvenir", "se souvenir", "seconde guerre mondiale",
                "second world war", "world war", "segunda guerra mundial", "weltkrieg", "remains of", "restes de",
                "hoax", "hoaks", "fake", "faux", "fausse", "falso", "falsa", "not a houthi", "n'est pas", "no es un",
                "debunk", "misleading", "no factual basis", "unfounded", "sin fundamento", "infonde", "a year after", "year after the", "siecle", "siglo xx", "century", "il y a un an", "hace un ano", "un an apres",
                "menolak lupa", "dikorupsi", "korupsi", "corruption", "detournement", "quatre ans du", "four years since",
                "3 years of", "three years of", "years of war", "relance la", "ravive", "mur des noms", "not a ", "שנים עברו",
                "الذكرى", "ذكرى"]
_RETRO2_RE = _word_re(RETRO2_WORDS)
_YEARS_AGO_RE = re.compile(r"\bhace (?:mas de )?(?:un|\d+) anos?\b|\b(?:il y a|vor)\s+\d+\s+(?:ans|jahren)\b|\b\d+\s+(?:years|anni|ans)\s+(?:ago|fa|apres|after)\b")
PREVENTION_WORDS = ["prevenir", "prevention", "lutter contre", "protection contre", "proteger", "proteger de", "defensas",
                    "dragas", "obra reclamada", "sumideros", "sensores", "sensors", "alegaciones", "real decreto",
                    "plan especifico", "homologado", "tanque de tormentas", "ampliara", "construye", "construira",
                    "builds", "mitigation", "control works", "inspection", "inspects", "tests flood", "flood response",
                    "simulasi", "gladi", "edukasi", "bangun", "drainase", "perbaiki", "normalisasi", "relokasi",
                    "rekomendasikan", "sinkronkan", "penanganan", "upayakan", "cegah", "tinjau", "bersihkan",
                    "kolam retensi", "gorong", "bantuan", "salurkan", "pasca", "niedrigwasser", "kritisieren",
                    "hochwasserschutz", "testaufbau", "une solution", "s'engage", "assainir", "millions d'euros",
                    "milioni di euro", "interventi$", "completato", "farmers facing", "refinanciar", "deudas",
                    "fotos que muestran", "festival", "cri contre", "vulnerable", "lecons", "expose", "doble castigo",
                    "aprender a vivir", "el nino", "la nina", "command centre", "relief reaches", "repaired",
                    "aplican la fibe", "catastrar", "oficina", "desactiva", "desactivan", "respiran aliviados", "alivio",
                    "descenso de", "llaves", "nuevas casas", "reconstruccion", "reconstruction", "rebuild", "anticipar",
                    "inteligencia artificial", "ia con", "satelites", "y ninguno", "central team", "assesses",
                    "visits drought", "pidieron limpieza", "obligan a reorganizar" , "never again", "babi hutan",
                    "karangan bunga", "solution pour", "visite", "se rend", "en visite", "enquete nationale", "survey", "gueris", "guerie",
                    "gueries", "recovered", "discharged", "sortent", "quittent", "laboratoires mobiles",
                    "laboratorios moviles", "plan de preparation", "plan de reponse", "funding", "financement",
                    "transparency", "transparence", "mobilisent", "entravent", "transfere", "testing stepped up",
                    "concours", "abo)", "tackle", "approach is needed", "tells villagers", "signs of recovery", "relief appeal", "appeal for", "donates", "relief materials", "rolls out", "allocates", "ziyaret"]
_PREVENTION_RE = _word_re(PREVENTION_WORDS)
MILITARY_CONTEXT_WORDS = ["displayed", "acquired", "acquisition", "unveil", "devoile", "live firings", "firings",
                          "deployment", "deploiement", "despliegue", "redeploy", "withdraw", "retrait des troupes",
                          "procure", "purchase", "achat", "needs additional", "air defenses", "defense aerienne",
                          "budget", "drone show", "create giant", "spectacle de drones", "interdiction", "disent adieu",
                          "spy", "espion", "briefings", "shown to", "missile system", "live:", "sichtungssystem", "new system",
                          "nouveau systeme", "nuevo sistema", "live updates",
                          "ligne de front", "trasladan su gobierno", "infiltration", "plan cristo rey", "ofensiva urbana",
                          "invasiones de tierras", "zozobra", "convoca", "consejo de seguridad", "medidas de seguridad",
                          "refuerzan seguridad", "seguridad en barrios", "pide intervencion", "laboratorios"]
_MILITARY_CONTEXT_RE = _word_re(MILITARY_CONTEXT_WORDS)
_HOSPITAL_RE = re.compile(r"(?:taken|rushed|transported|airlifted|brought) to (?:the )?hospital|hospitali[sz]\w*|"
                          r"(?:trasladad|llevad)\w* al hospital|transporte\w* a l'hopital|evacue\w* vers l'hopital")
# réaction ou annonce qui décrit pourtant une attaque précise (« condamne l'attaque de drone contre la centrale de Médine »,
# « le Yémen affirme avoir mené des centaines de frappes ») : l'événement est là, il reste sur la carte… sauf démenti,
# condamnation ou sommet (l'attaque elle-même a son propre titre, que le regroupement par histoire rattache).
_CONCRETE_ATTACK_RE = re.compile(r"\b(?:attacks? (?:on|against|targeting)|strikes? (?:on|against)|frappes? (?:sur|contre)|"
                                 r"(?:centaines|dizaines) de frappes|attaques? contre|attentats? contre|ataques? (?:contra|a)\b|"
                                 r"offensive (?:contre|against|on)|ofensiva contra|repel\w*|repouss\w*|repel(?:en|ieron|io)|"
                                 r"launch\w* (?:an? )?(?:strike|attack|offensive)|terrorist attack targeting|"
                                 r"hit (?:in|by) (?:an? )?\w+ (?:air ?strike|strike|attack|missile|drone)|"
                                 r"retakes?|recaptures?|takes control|seizes?|prend le controle|toma el control)")
_DENIAL_RE = _word_re(["condemn", "condamne", "condena", "deplore", "denounce", "denonce", "denies", "deny", "denied", "rejects", "rejected", "dement", "dementi", "desmiente", "niega",
                       "clarifies", "assures", "no shooting", "aucune attaque", "talks", "summit", "sommet", "cumbre",
                       "to hold", "if attacked", "links to", "liens avec"])
# fait physique constaté (feu, explosion, tirs) : un titre interrogatif qui en parle reste un événement
_PHYSICAL_RE = _word_re(["fire", "fires", "feuer", "brand", "incendi", "explos", "detona", "blast", "explot", "disparos",
                         "shots fired", "tiroteo", "fusillade", "shooting", "gunfire", "coups de feu", "schusse"])
_ELECTION_VIOLENCE_RE = _word_re(["disparos", "shots fired", "gunfire", "coups de feu", "tiroteo", "fusillade", "incendiad",
                                  "incendie", "torched", "set on fire", "quemaron", "queman", "affrontements", "clashes",
                                  "enfrentamientos", "violence", "violencia", "violent", "killed", "muertos", "morts"])
_LIGHTNING_RE = _word_re(["foudre", "foudroye", "lightning", "rayo", "relampago", "fulmine", "blitz", "petir", "sambaran"])
# v0.214 : en arabe, « انقلاب » veut dire « coup d'État » mais aussi « renversement » d'un véhicule : « مصرع 5 أشخاص في
# انقلاب ميكروباص بأسيوط » (accident de la route) était classé « politique ». Forme normalisée (hamza retirée par norm).
_OVERTURN_RE = re.compile(r"(?<!\w)(?:[وفبل])?(?:ال)?انقلاب(?=\s+(?:\S+\s+)?(?:ال)?(?:سيار|ميكروباص|ميني ?باص|ميكرو|حافل|اتوبيس|"
                          r"باص|شاحن|نقل|تريلا|قطار|عرب|توك ?توك|جرار|مركب|قارب|موتوسيكل|دراج|لودر|تروسيكل))")
_SEIZURE_RE = re.compile(r"secuestros? de (?:armas|droga|drogas|elementos|bienes|vehiculos|mercaderia|celulares|cocaina|"
                         r"marihuana|dinero|municiones|motos)|sequestro de (?:armas|drogas|bens)")


# v0.209 : l'après d'un fait déjà connu, pas un fait nouveau (« Après l'attentat de Trappes, le poison du racisme à Lisieux »,
# envoyé à tort comme alerte terrorisme le 26/12). Règles réglées sur 110 titres publiés (tests/apres_2026-12-26.json).
_ACT = (r"(?:attentats?|attaques?|fusillades?|tueries?|explosions?|seismes?|assassinats?|meurtres?|massacres?|attacks?|bombings?|shootings?|blasts?|killings?|"
        r"stabbings?|assassinations?|atentados?|ataques?|tiroteos?|asesinatos?|anschlag\w*|angriff\w*|attentat[oi]|attacc(?:o|hi)|sparatori[ae]|strage|earthquakes?|terremotos?)")
_AFTER_RE = re.compile(r"^\W*(?:\w+ (?:ans?|mois|jours?|semaines?|years?|months?|weeks?|days?|hours?|anos?|mes(?:es)?|dias?|semanas?|jahre?|monate?|tage?|wochen?|ann[oi]|mesi|giorn[oi]) )?(?:apres|depuis|after|since|following|tras|despues de|nach|seit|dopo|apos|depois d[oea]s?) (?:l'|l’|(?:\w{1,4} )?)?(?:[\w'’-]+ ){0,2}?"
                       + _ACT + r"\b([^,:]{0,60})[,:] (.+)$")
_TOPIC_RE = re.compile(r"^\W*" + _ACT + r"\b[^:]{2,60}\s?: (.+)$")
_NEW_FACT_RE = re.compile(r"\b(?:kill|dead|die[ds]?\b|death|mort|tue[es]?\b|bless|injur|wound|hurt|muer|herid|fallec|asesin|bale[ao]|tote\b|toten|verletz|getotet|ferit|uccis|shootout|"
                          r"shot\b|gunfire|tirs?\b|coups de feu|incend|fire\b|protest|manifest|planton|paro\b|strike|clash|heurts|affrontement|emeute|riot|detrui|destroy|evacu|"
                          r"attaqu|attack|attentat|blast|explo|otage|hostage|rehen|fusillade|tiroteo|disturb|couvre-feu|curfew|ferme|closed|closure|alerte|aftershock|replique|"
                          r"arret|arrest|seized|revendiqu|claims? responsib|reivindic|(?:suspect|shooter|gunman|attacker|assaillant|tireur|auteur)\w* (?:\w+ ){0,3}(?:large|fuite|recherche|traque|wanted))")
_AFTER_WORDS_RE = re.compile(r"\b(?:declare|assure|estime|denonce|reagit|reactions?|reacts?|says?|said|what did|what we know|ce que (?:l'|l’)?on sait|que se sabe|que paso|was \w+ .*bekannt|"
                          r"cosa sappiamo|o que se sabe|hommage|tribute|cagnotte|mentor|portrait|profil|proche de|qui (?:est|etait)|who (?:is|was)|temoign|recit|enquete|minute de silence|"
                          r"recueill|vigil)\b|^[\"«“]")
_MENTION_RE = re.compile(r"\b(?:faisant|en|in) reference (?:a|aux|to)\b.{0,20}" + _ACT)


_PLANNED_CUT_RE = re.compile(r"\bcortes? (?:programados? )?de (?:luz|energia|electricidad|agua)\b.*\b(?:mantenimiento|programad\w+|horarios?)\b|\bcoupures? .{0,40}\b(?:programmees?|maintenance|horaires)\b")
_SPECULATION_RE = re.compile(r"\bspeculat\w+ (?:over|about|on)\b|\bcrece\w* (?:la )?tension ante\b|\bante eventual\b")


def aftermath(title):
    """Titre qui parle de l'après d'une attaque ou d'une catastrophe sans rapporter de fait nouveau ?"""
    t = norm(title)
    m = _AFTER_RE.search(t)
    if m and not _NEW_FACT_RE.search(m[2]):
        return True
    m = _TOPIC_RE.search(t)
    if m and _AFTER_WORDS_RE.search(m[1]) and not _NEW_FACT_RE.search(_FOLLOWUP_QUOTE.sub(" ", m[1])):
        return True
    return bool(_MENTION_RE.search(t))


_FOLLOWUP_QUOTE = re.compile(r"[\"«“][^\"»”]*[\"»”]")   # les mots cités ne sont pas des faits


def context(title, cat):
    """Motif de contexte (Fil, pas carte), sinon None. v0.210 : une prise de position sans incident identifiable en est un."""
    why = _context(title, cat)
    if why:
        return why
    from . import fait
    return "déclaration" if fait.frame(fait.clean(title))[0] == "declaration" else None


def _context(title, cat):
    """Titre de sûreté qui n'est pas un fait physique (motif) : gardé dans le Fil, pas placé sur la carte. Sinon None."""
    if cat == "diplomatic":
        return "signal politique"
    if aftermath(title):
        return "suites d'un fait connu"
    # v0.218 : « des individus armés non identifiés tuent… » : les auteurs sont inconnus, ce n'est pas une identification
    t = re.sub(r"\bnon[ -]identifie(?:e|s|es)?\b", "inconnus", norm(title))
    if _PLANNED_CUT_RE.search(t):
        return "travaux programmés"
    if _SPECULATION_RE.search(t):
        return "spéculation"
    why = audit_context(t, cat)
    if why:
        return why
    if _RETRO2_RE.search(t) or _YEARS_AGO_RE.search(t):
        return "rétrospective ou démenti"
    if (_QUESTION_RE.search(t) and cat != "unrest") or _ANALYSIS_RE.search(t) \
            or ("?" in t and cat in VIOLENT_CATS and not _FRESH_RE.search(t) and not _PHYSICAL_RE.search(t)):
        return "analyse"  # « à quoi s'attendre pour la manifestation ? » reste une information pratique
    mobil = _MOBILISATION_RE.search(t)
    if cat in NATURAL or cat == "health":
        if _PREVENTION_RE.search(t):
            return "prévention, bilan ou suites"
        return None
    if cat in VIOLENT_CATS or cat in ("political", "cyber"):
        if _FOILED_RE.search(t) and not _FRESH_RE.search(t) and not re.search(r"detona|explosion|explot|blast", t):
            return "projet déjoué"
        if _FOILED_RE.search(t) and cat == "terrorism":
            return "projet déjoué"
        if not mobil:
            th = _HOSPITAL_RE.sub(" ", t)   # « transported to hospital » : la victime, pas une arrestation
            first = " ".join(th.split()[:6])
            if _ARREST_RE.search(first) or (_ARREST_RE.search(th) and not _FRESH_RE.search(th)):
                return "arrestation ou suites"
        tr = t.replace("support forces", " ")   # Rapid Support Forces (Soudan), pas un « soutien »
        if _REACTION_RE.search(tr) and not casualty_toll(t) and not _FRESH_RE.search(t) \
                and (_DENIAL_RE.search(t) or not _CONCRETE_ATTACK_RE.search(t)):
            return "déclaration"
        if cat in ("armed_conflict", "terrorism") and _MILITARY_CONTEXT_RE.search(t) and not _FRESH_RE.search(t) \
                and not _CONCRETE_ATTACK_RE.search(t):
            return "annonce militaire"
        if cat == "attack" and _MILITARY_CONTEXT_RE.search(t) and not _FRESH_RE.search(t):
            return "annonce de sécurité"
    return None


# ------------------------------------------------------------------ v0.28 : audit de la production (octobre 2026)
# 178 événements réels de la carte relus un par un : 34 n'étaient pas des incidents. Chaque motif ci-dessous vient d'un
# cas réel (tests/gold_tri.csv, commentaire « prod 2026-10 »).
FORECAST_WORDS = ["may intensify", "likely to intensify", "could intensify", "expected to intensify", "set to intensify",
                  "may hit", "could hit", "likely to hit", "set to hit", "expected to hit", "to make landfall", "forecast",
                  "prevision", "previsions", "pronostico", "pronostica", "rains expected", "rain expected",
                  "heavy rain expected", "se esperan lluvias", "lluvias esperadas", "pluies attendues", "warns of possible",
                  "met warns", "met office warns", "met department warns", "weather office warns", "warns of flash",
                  "warns of heavy", "potensi", "berpotensi", "prakiraan", "waspada banjir", "imbau warga", "disiagakan",
                  "antisipasi", "risiko", "petakan", "pemetaan", "mitigasi", "kategori menengah", "pourrait toucher",
                  "risque de crues", "alerta por posibles", "posibles inundaciones", "podria afectar", "risk map",
                  "เตือนภัย", "เฝ้าระวัง", "预警", "预报", "पूर्वानुमान", "चेतावनी", "پیش‌بینی", "توقعات"]
_FORECAST_RE = _word_re(FORECAST_WORDS)
_IMPACT_RE = _word_re(["shuts", "shut down", "closed", "closes", "closure", "cancel", "cancels", "cancelled", "canceled",
                       "suspend", "suspended", "suspends", "stranded", "ferme", "fermees", "annule", "annules", "cerrad",
                       "suspendid", "evacu", "evakuasi", "damage", "damaged", "destroy", "missing", "swept", "rendam",
                       "terendam", "tewas", "hilang", "inundated", "inondee", "inondees", "submerg", "cut off", "isoles"])
AFTERCARE_WORDS = ["teste son dispositif", "dispositif contre", "avant les pluies", "avant l'hiver", "renforce les controles",
                   "controles sanitaires", "controle sanitaire", "screening", "depistage", "tangani dampak", "kembali terlayani",
                   "kembali normal", "green policing", "lingkungan bersih", "wujudkan", "indemnisation", "indemnisations",
                   "compensation claims", "เยียวยา", "carencias", "dejan al descubierto", "saneamiento", "leave quarantine",
                   "leaves quarantine", "quitte la quarantaine", "sale de cuarentena", "released from quarantine",
                   "controverse", "controversy", "polemique", "polemica", "memories", "souvenirs", "recuerdos",
                   "brings memories", "survivors recall", "lives they lost"]
_AFTERCARE_RE = _word_re(AFTERCARE_WORDS)
_CEASEFIRE_RE = _word_re(["ceasefire", "cease-fire", "cessez-le-feu", "cese al fuego", "alto el fuego", "tregua", "truce",
                          "treve", "waffenruhe", "waffenstillstand", "перемир", "припинення вогню", "هدنة", "وقف إطلاق النار",
                          "آتش‌بس", "停火", "休战"])
_VIOLATION_RE = _word_re(["violat", "breach", "violation", "viole", "violent", "rompe", "rupture", "despite ceasefire",
                          "malgre le cessez-le-feu", "pese a la tregua", "collapse", "collapses", "s'effondre"])
_WARNS_AGAINST_RE = re.compile(r"\bwarns?\b(?:\s+\S+){0,3}\s+against\b|\bwarns? of\b|\bmet(?:tent)? en garde\b|"
                               r"\bmise en garde\b|\badviert\w*\b|\bwarnt\b|\bpreviene contra\b")
SUMMON_WORDS = ["summon", "summons", "summoned", "convoque", "convoquee", "convoques", "citado a declarar", "citada a declarar",
                "interroge", "interrogee", "questioned", "questioning", "detenu", "detenue", "detenus", "detenues",
                "incarcere", "incarceree", "emprisonne", "emprisonnee", "encarcelad", "envian a la carcel", "a la carcel",
                "procesados", "procesado", "declarados culpables", "declarado culpable", "declarada culpable",
                "declaradas culpables", "found guilty", "reconnu coupable", "reconnus coupables", "dihukum",
                "रिपोर्ट दर्ज", "मुकदमा दर्ज", "केस दर्ज", "गिरफ्तार", "گرفتار"]
_SUMMON_RE = _word_re(SUMMON_WORDS)
_TESTIMONY_RE = _word_re(["temoignage", "testimony", "testimonio", "portrait", "reportage", "report on", "reports on",
                          "on the daily", "op-ed", "column", "chronique"])
_STATEMENT_RE = _word_re(["basta ya", "se repite", "tras el ultimo", "after the latest", "apres la derniere",
                          "apres le dernier", "secured ceasefire",
                          "تنفي", "ينفي", "نفى", "نفت", "تدين", "يدين", "می‌گوید", "میگوید", "اعلام کرد"])
_MISSILE_TEST_RE = _word_re(["likely a test", "missile test", "test launch", "test-fire", "test fire", "test-fired",
                             "test fired", "essai de missile", "tir d'essai", "prueba de misil", "ensayo de misil"])
_AFTER_RIOTS_RE = re.compile(r"^(?:\w+\W+){0,2}(?:apres|after|tras|despues de|nach)\s+(?:les |the |los |las |la |den |der )?"
                             r"(?:emeutes|riots|disturbios|violences|unruhen|manifestations|protests|affrontements)")
_LOGISTICS_RE = re.compile(r"operations? d'enlevement|enlevement (?:des |de )?(?:conteneurs|marchandises|colis|ordures|"
                           r"dechets|vehicules|epaves|bagages|encombrants|cargaisons)")
_SEWAGE_RE = _word_re(["raw sewage", "eaux usees", "aguas residuales", "aguas negras", "sewage spill", "egouts debordent"])
_POLICE_INVOLVED_RE = re.compile(r"officer-involved|police-involved|involucrad\w* (?:\w+ )?polic|"
                                 r"policiers? implique|policias? involucrad")
_MANHUNT_RE = re.compile(r"\bmanhunt (?:launched |under way |underway )?for\b|\bwanted for\b|\bavis de recherche\b|"
                         r"\bse busca a\b|\bchasse a l'homme (?:pour|contre)\b")
_ALLEGED_RE = _word_re(["alleged", "allegedly", "accused", "presume", "presumed", "presunto", "presunta", "suspected of"])
_LOCAL_DESK_RE = re.compile(r"^[\w .'-]{2,30}\s(?:news|samachar|समाचार)\s*[:|]", re.I)
_DEVANAGARI = re.compile(r"[\u0900-\u097F]")
_SOUTH_ASIA_CRIME_RE = _word_re(["मुठभेड़", "बदमाश", "आरोपी", "चोर", "लूट", "ڈاکو", "ملزم", "مقابلے", "پولیس مقابلہ"])
CYBER_HINTS = ["mot de passe", "mots de passe", "password", "passwords", "piratage", "pirates informatiques", "rancongiciel",
               "ransomware", "data breach", "fuite de donnees", "ddos", "phishing", "hameconnage", "malware",
               "cyberattaque", "cyberattack", "hackers", "hacked"]
_CYBER_HINT_RE = _word_re(CYBER_HINTS)
_PROTEST_RE = _word_re(["protest", "protests", "protesters", "manifest", "manifestation", "manifestants", "protesta",
                        "manifestantes", "demonstration", "demonstrators", "प्रदर्शन", "आंसू गैस", "tear gas", "teargas",
                        "gaz lacrymogene", "gases lacrimogenos", "احتجاج", "تظاهرات"])
_CIVIL_UNREST_RE = _word_re(["blocus", "blocage", "blocages", "lycees", "lyceens", "etudiants", "students", "estudiantes",
                             "mobilisation", "manifest", "protest", "protesta", "gaz lacrymogene", "tear gas", "teargas",
                             "huelga", "greve", "strike action", "saqueos", "pillages", "looting"])
_MILITARY_RE = _word_re(["army", "troops", "soldiers", "military", "militants", "rebels", "insurgents", "jihadist",
                         "airstrike", "air strike", "drone", "missile", "artillery", "shelling", "armee", "soldats",
                         "rebelles", "ejercito", "militares", "guerrilla", "disidencias", "सेना", "उग्रवादी", "आतंकी"])


# ------------------------------------------------------------------ v0.28, run 2 : second audit (931 titres du 23 octobre)
# 277 faux positifs sur 931 titres de presse de la carte : suites d'un fait (hommages, témoignages, procès, enquête),
# prévention et préparation (crues, épidémies), menaces et projets de frappe, sujets militaires sans incident,
# métaphores (« protesters flood Belgrade »), faits divers locaux, interventions de police, sport. Cas réels :
# tests/gold_tri.csv, commentaire « prod 2026-10-23 ».
THREAT_WORDS = ["pourraient frapper", "pourrait frapper", "prevoient de nouvelles frappes", "prevoit de frapper",
                "planning new strikes", "plan new strikes", "plans new strikes", "planning strikes", "could strike",
                "may strike", "might strike", "threatens", "threatened", "threat to", "menace de", "menacent de",
                "amenaza con", "amenazan con", "droht", "drohen", "vows to", "vow to", "will treat", "legitimate targets",
                "won't be the last", "will not be the last", "nicht der letzte", "ne sera pas la derniere",
                "fears offensive", "fears an offensive", "fears israeli", "fears attack", "craint une offensive",
                "teme una ofensiva", "warned germany", "warned that", "يتوعد", "يتوعّد", "توعد", "هشدار داد", "هشدار",
                "تهدد", "يهدد", "loi anti-emeutes", "anti-riot laws", "approves tougher", "toughens security laws"]
_THREAT_RE = _word_re(THREAT_WORDS)
STATEMENT2_WORDS = ["blames", "blamed", "'no change'", "no change in", "zelensky says", "putin says", "defends", "defend",
                    "appeal for calm", "appeals for calm", "appelle la population", "appelle au calme", "ecrit au",
                    "writes to", "urges", "insta a", "presses", "heads to", "ready to help", "pret a aider",
                    "expresses sympathy", "تعرب عن", "يعرب عن", "يطمئن", "يوجه نداء", "نداء", "has no link", "no link with",
                    "explains why", "explique pourquoi", "summarizes", "summarises", "resume l'operation",
                    "safe and stable", "آمنة ومستقرة", "s'insurgent", "favorable a", "je suis favorable", "favorable al",
                    "deplore", "denuncia el trabajo", "asks minister", "pide al ministro",
                    "commemor", "conmemor", "rinde homenaje", "recompensa", "ofrece recompensa", "reward",
                    "sympathy", "solidarity", "solidarite", "solidaridad", "satisfait", "satisfecho", "pedem que", "pede que",
                    "piden que", "pide que", "falam em", "hablan de", "parlent de", "البيت الأبيض", "البيت الابيض", "وزير الخارجية", "وزیر خارجه", "foreign minister",
                    "ministre des affaires etrangeres", "canciller", "谴责", "批评", "declares", "declare le", "declara la"]
_STATEMENT2_RE = _word_re(STATEMENT2_WORDS)
FOLLOWUP_WORDS = ["remembered", "remember", "victims include", "laid to rest", "awaits answers", "await answers",
                  "recounts", "recount", "survivor battles", "birthday gift", "suspect id'd", "id'd", "ids suspect",
                  "checking in on", "security after the", "dan de alta", "dado de alta", "rescued alive", "resume search",
                  "resumes search", "resumes operation", "resume operation", "agradece", "thanks officer", "sobreseyeron",
                  "sobresee", "dictan presidio", "presidio perpetuo", "life term", "double life", "iddianame",
                  "adliyeye sevk", "осудили", "осужден", "завели дело", "возбудили дело", "geklart", "aufgeklart",
                  "procesan", "procesa a", "case registered", "report au", "renvoye au", "relieved amid",
                  "flood control probe", "arastirma onergesi", "mystery", "معمہ", "still unsolved", "victim battles",
                  "battles impaired", "laid to", "un mes despues", "one month after",
                  "dit avoir ete frappe", "resigns after", "cleared by", "tested negative", "teste negatif",
                  "testado negativo", "negativo para", "dio negativo", "secuestro virtual", "virtual kidnapping",
                  "most wanted", "playing dead", "pretending to be dead", "juzgar a", "propone juzgar", "capturamos", "on ramasse",
                  "police reagit", "promisiuni", "dupa protest", "死因", "身元", "rassurer", "reassure", "tranquilizar",
                  "descarta", "rules out", "ruled out", "ecarte la piste", "exclut la piste", "s'est senti",
                  "se sont sentis", "announce safety", "safety changes", "safety measures", "to prevent attacks",
                  "prevent attacks", "seek residents"]
_FOLLOWUP_RE = _word_re(FOLLOWUP_WORDS)
# suites probables, sauf si le titre décrit aussi le fait lui-même (morts, feu, heurts)
FOLLOWUP_SOFT_WORDS = ["survivor", "survivors", "survived", "reabre", "reopens", "on ramasse", "au lendemain",
                       "suite a l'emeute", "apres les emeutes", "apres l'emeute", "apres les affrontements",
                       "apres les violences", "ne veulent pas revivre", "ne veulent pas que les affrontements",
                       "ne veulent pas que", "troops rescue", "rescue kidnapped", "rescued kidnapped", "rescue victim",
                       "rescues victim", "funeral", "mourn", "mourns",
                       "funerailles", "velorio", "sepelio", "entierro", "despiden", "pleure", "lloran", "says he was",
                       "dit avoir ete", "blanchi"]
_FOLLOWUP_SOFT_RE = _word_re(FOLLOWUP_SOFT_WORDS)
# arrestations : en tête de titre seulement (« Capturamos a un sujeto… », pas « …, la police a interpellé 3 personnes »)
_ARREST_LEAD_RE = _word_re(["capturamos", "capturadas", "capturados", "capturan", "hideout busted", "police dock", "docked",
                            "detain", "detains", "detained", "يعتقل", "اعتقال", "συλληψεις", "ταυτοποιηθηκαν"])
_PHYSICAL2_RE = _word_re(["affrontements", "clashes", "enfrentamientos", "emeutes", "riots", "pillages", "incendi", "ravage",
                          "fire", "fires", "explos", "blast", "shooting", "fusillade", "tiroteo", "disparos", "barricades",
                          "feu", "brule", "brulent", "combats", "fighting", "combates", "kampfe"])
ANALYSIS2_WORDS = ["what sparked", "what that means", "what it means", "how they could", "struggles to contain",
                   "fallout from", "likened to", "quelles differences", "interactive map", "carte interactive",
                   "volunteer summary", "war update", "что происходит", "comment la manifestation", "a degenere",
                   "a bascule", "swept across", "increasingly targeting",
                   "acled", "cocktail", "analysts say", "unlikely to have", "reabren la herida", "reopens the wound",
                   "ravive", "la ruta oscura", "ruta oscura", "inside chicago's battle", "battle against",
                   "lutte contre", "bras de fer", "interminable", "the story", "l'histoire", "la historia", "uzman",
                   "olacak mi", "expert", "experts", "archives du", "archives", "il y a", "years on", "ans apres",
                   "anos despues", "rebellion rocks", "rocks france", "refuses to yield", "refuse de ceder",
                   "explainer", "faq", "everything we know", "font craindre", "fait craindre", "hinungdan", "tout savoir", "lo que sabemos", "testimonio",
                   "racontent", "raconte", "relatan", "relata", "residents recount",
                   "leur ville cramer", "ciudad del miedo", "pourquoi", "why ", "warum", "por que", "por qué"]
_ANALYSIS2_RE = _word_re(ANALYSIS2_WORDS)
MILITARY_NEWS_WORDS = ["kjoper", "kjop", "kauft", "acquires", "buys", "to buy", "achete", "compra de", "adquiere",
                       "over-the-horizon radar", "building a radar", "radar", "unexploded", "non explose", "sin explotar",
                       "defense minister", "defence minister", "ministre de la defense", "ministro de defensa",
                       "new defense", "nuevo ministro", "armored vehicles", "vehicules blindes", "بکتر بند", "scrambles",
                       "scrambled", "decolle", "fait decoller", "exercise", "exercice militaire", "drill", "תרגיל",
                       "military parade", "compensation", "indemnisation", "war crimes victims",
                       "1,100 militants killed in past year", "rs14bn", "spent to counter", "counterterrorism record",
                       "record antiterroriste", "named vivaldi", "offensive was named", "ballistic missile movement",
                       "movement recorded", "tunnel", "postpones", "aplaza", "davos", "commander explains"]
MILITARY_NEWS_WORDS += ["kjøper", "kjøp"]
_MILITARY_NEWS_RE = _word_re(MILITARY_NEWS_WORDS)
# v0.217 : une munition non explosée qui explose et tue n'est pas une annonce militaire (« Explosion of unexploded ordnance
# kills three in Idlib ») ; « Unexploded bomb found near school » le reste
_UXO_DEADLY_RE = re.compile(r"\bunexploded\b.{0,40}\b(?:explod\w*|blasts?|kill\w*|wound\w*|injur\w*)|"
                            r"\b(?:explosion|blast)s? of (?:an? )?unexploded", re.I)
# résumés et bulletins : jamais un fait daté et localisé
_ANALYSIS_STRICT_RE = _word_re(["comment la manifestation", "a degenere", "a bascule", "swept across", "quelles differences",
                                "pourquoi", "what sparked", "what that means", "what it means", "je suis favorable",
                                "favorable a l'etat", "ready to help", "pret a aider", "how they could"])
_DIGEST_RE = _word_re(["volunteer summary", "war update", "interactive map", "carte interactive", "daily brief", "что происходит",
                       "lo que sabemos", "ce que l'on sait"])
_GENRE_RE = re.compile(r"^\W*(?:temoignage|portrait|entretien|interview|opinion|opinie|opinion|op-ed|tribune|edito|"
                       r"editorial|chronique|columna|analisis|analyse|decryptage|explainer)\b")
_QUOTE_SAYS_RE = re.compile(r"""^\W*(?:[\w .-]{2,20}:\s*)?['"‘“«].{3,80}['"’”»]\s*,?\s*(?:says|said|dit|affirme|dice|afirma)\b|,\s*(?:[\w'’.-]+\s){0,4}says$""")
_CULTURE_RE = _word_re(["lleva a la pantalla", "pelicula", "documental", "documentary", "film sur", "movie", "libro sobre",
                        "book on", "novela", "exposicion", "exhibition", "narcocorrid", "artistas senalados", "concierto"])
_SEIZURE2_RE = re.compile(r"seiz\w* \d[\d,.]* ?(?:kilograms|kilos|kg|tonnes|tons)|saisie de \d|decomis\w* \d|incaut\w* \d")
_FAMILY_RE = re.compile(r"\b(?:dispute|querelle|rina|pelea|disputa) (?:entre|familiale|conjugale|de pareja)|entre (?:deux )?freres|"
                        r"\bson (?:frere|cadet|aine|epouse)\b|\bsa (?:femme|compagne|mere|fille)\b")
_BR_CONFRONTO_RE = re.compile(r"\bconfronto\b")
_BR_POLICE_RE = re.compile(r"\b(?:pm|policia\w*|policiais|suspeito|investigado|bandido)s?\b")
_TERROR_METAPHOR_RE = _word_re(["terrorises", "terrorisees", "terrorise", "terrorised", "terrorized", "terror psicologico",
                                "terreur psychologique", "psychological terror"])
_PLAN_PROTEST_RE = re.compile(r"\bplans? (?:\w+ ){0,3}protest|\bappellent a manifester|\bconvocan (?:una )?marcha")
PREPARE_WORDS = ["recomendaciones", "prevencion de", "fondos", "invertira", "invierte", "inversion", "se prepara",
                 "se preparan", "preparativos", "preparacion", "advierte", "advierten", "riesgo de", "eleva riesgo",
                 "zonas expuestas", "zonas mas expuestas", "protocolo", "instala barreras", "laboratorio de innovacion",
                 "necesita", "millones para", "red de pluviales", "refuerza la proteccion", "despliegue de motobombas",
                 "motobombas", "activan plan", "apoyar a habitantes", "exhortan", "piden declarar", "declarar en emergencia",
                 "mision a europa", "no se reportan", "fallos judiciales", "vigilancia por", "sel riskine",
                 "kalici cozum", "toplanti", "sel destegi", "milyon lira", "altyapi", "cozum", "rustet", "rustet sich",
                 "erwartet", "lutte contre les inondations", "dispositif de recasement", "booste sa capacite",
                 "annonce le renforcement", "renforcement du", "gare aux", "prepa", "braces for heavy", "braces for rain",
                 "braces for flood", "prepares for", "se prepare", "resilience", "inaugur", "resmikan", "perkuat",
                 "koordinasi", "survei", "upaya atasi", "bahas banjir", "imbau masyarakat", "terjun ke titik", "risks along",
                 "loss raises", "threatens to shut", "asks minister", "to face floods", "se gesta", "storm will",
                 "flood guard", "flood rakshak", "फ्लड रक्षक", "राशन किट", "राहत सामग्री", "बजट", "सीएम", "निपटने", "तैयारी", "मुआवजा", "डूबी फसलों", "करोड़ों",
                 "vaccin", "vaccine", "vaccination", "vacunacion", "vacuna", "essai clinique", "clinical trial",
                 "preventive measures", "mesures preventives", "medidas preventivas", "surveillance", "deploys nurses",
                 "hotlines", "hotline", "preparedness", "supplies", "training", "health promot", "refuerza controles",
                 "controles contra", "urge virtual", "campaign", "campagne", "campana de", "fermeture", "prevoit de fermer",
                 "fermer le", "simulado", "simulacro", "sekolah lapang", "protesis", "tras el terremoto", "家屋被害",
                 "intensifican la entrega", "emergency operations centre", "operations center", "activates emergency",
                 "intervenidas", "plan marina", "donne", "tang ", "xuong cuu ho", "relieved", "probe", "inquiry",
                 "meclis", "budget", "งบ", "ฟื้นฟู", "เยียวยา", "ลงทะเบียน", "รับเงิน", "ปิดศูนย์", "เตรียมแผน",
                 "estas son las alertas", "solution", "soluciones", "permanent", "kalici", "mangrove", "dumping waste", "shut sites", "nuevo sistema",
                 "novy system", "pripravu", "secondary disaster", "二次災害", "reopen", "community support",
                 "farms destroy", "insurance", "seguro", "aid falls short", "winter aid", "without safe shelter",
                 "aprovecha", "cash in", "windfall"]
_PREPARE_RE = _word_re(PREPARE_WORDS)
_NAT_IMPACT2_RE = _word_re(["holiday", "conge", "feriado", "evacuated", "evacues", "evacuados", "tombee", "collapsed",
                            "effondre", "derrumbe", "missing", "disparus", "desaparecidos"])
# exercices et prévention : même avec « blessés » dans le texte (« séisme simulé : blessés, routes coupées »)
_PREPARE_STRICT_RE = _word_re(["simulado", "simulacro", "sismo simulado", "drill", "sekolah lapang", "vaccin", "vacuna",
                               "essai clinique", "clinical trial", "recomendaciones", "invertira", "fondos", "kalici cozum",
                               "toplanti", "resmikan", "inaugur", "preparedness", "protesis"])
_FLOOD_METAPHOR_RE = re.compile(r"\b(?:posters|banners|visitors|tourists|fans|crowds|thousands|hundreds|students|protesters|"
                                r"demonstrators|migrants|drugs|orders|calls|messages|tributes|complaints|wave|applications|"
                                r"people|supporters|shoppers)\b(?:\W+(?!amid|after|from|by|in|as|due)[\w']+)?\W+flood(?:s|ed|ing)?\b"
                                r"(?! victims| waters| warning| alert)|"
                                r"\bflooding (?:the )?(?:us|u\.s\.|market|streets|country|internet)\b|"
                                r"\bflood (?:\w+ )?(?:streets|music|award)")
_PROTESTERS_RE = _word_re(["protesters", "demonstrators", "students", "protest", "rally", "march", "manifestants"])
_WEAK_QUAKE_JA_RE = re.compile(r"最大震度[：:]?\s*[1-3](?![0-9])|震度[1-3]の地震")
_JA_NOISE_RE = re.compile(r"破産|負債|使用しないで|販売の恐れ|混入")
_SPORT2_RE = _word_re(["الزمالك", "الأهلي", "بيراميدز", "سيراميكا", "بتروجت", "الدوري", "مباراة", "المنتخب", "يقودان هجوم",
                       "homenaje a messi", "golazo", "goleador", "delantero", "el 10 de", "judo", "जूडो", "खिलाड़ी"])
_ANIMAL_RE = _word_re(["stray dogs", "dog attack", "dog bites", "mordeduras", "perros", "chiens", "कुत्तों", "कुत्ते",
                       "मधुमक्खि", "bees", "abejas", "elephant", "elefante", "poultry", "volailles", "newcastle disease",
                       "fusarium", "meteorit", "meteorite", "caruta", "carut"])
_POLICE_CLASH_RE = re.compile(r"(?:morre|morreu|morrem|mortos?|baleado|ferido)\w* (?:\w+ ){0,3}(?:apos |em )?confronto com "
                              r"(?:a |os |as )?(?:pm|policia|policiais|guardas|brigada)|confronto com (?:a |os )?(?:pm\b|policia)|"
                              r"(?:murio|muere|mueren|murieron|abatido|abatidos) en (?:un )?enfrentamiento con (?:la )?(?:policia|"
                              r"guardia|agentes)|fatal shooting of (?:\w+ )?(?:alleged|suspected)|"
                              r"shooting involving (?:at least )?(?:\w+ ){0,3}(?:deputy|deputies|officer|officers|trooper)|"
                              r"\bindecom\b|enfrentamiento entre policias e|tiroteo con (?:la )?policia")
_VERBAL_CLASH_RE = re.compile(r"\bclash(?:es|ed)? with (?:the )?(?:lawyer|secretary|minister|governor|president|chief|party|"
                              r"leader|judge|journalist|pti|apc|pdp|opposition)|clashes with \w+ (?:over|on) |"
                              r"\bs'en prend (?:a|au)\b")
_FACTCHECK_RE = re.compile(r"\bson de (?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|"
                           r"diciembre)\b|\bno de (?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|"
                           r"noviembre|diciembre)\b|fact[- ]check|verificacion|desinformacion|imagenes antiguas|old video")
_URDU_RE = re.compile(r"[ٹڈڑںھہے]")
_URDU_SECURITY_RE = _word_re(["دہشت", "دھماک", "بم", "خودکش", "مسلح افراد", "عسکریت", "حملہ آور", "پولیس پارٹی",
                              "ایف سی", "سیکیورٹی فورسز", "فتنۃ", "فتنہ", "اغوا",
                              # v0.186 : agents des forces de l'ordre (« 3 پولیس اہلکار شہید »), « martyrs », drones,
                              # groupes interdits et « khawarij » (TTP), Levies, orthographes de « security forces »
                              "اہلکار", "شہید", "ڈرون", "خوارج", "کالعدم", "لیویز", "سیکورٹی فورسز", "سکیورٹی فورسز"])
_HINDI_SECURITY_RE = _word_re(["आतंक", "उग्रवाद", "नक्सल", "बम", "विस्फोट", "ब्लास्ट", "दंगा", "दंगे", "सांप्रदायिक",
                               "आंसू गैस", "प्रदर्शन", "ड्रोन", "मिसाइल", "सेना"])
_PROTEST_MINE_RE = _word_re(["minerii", "minerilor", "mineri", "mina", "minei", "exploatarea", "subteran", "protest",
                             "refuza", "salarii"])
_LANDSLIDE_VICTORY_RE = _word_re(["landslide victory", "landslide win", "landslide majority", "predicts landslide",
                                  "victoire ecrasante", "victoria aplastante"])
_UNREST_HINT_RE = _word_re(["disturbios", "cargas policiales", "carga policial", "contra la policia", "contre la police",
                            "forces de l'ordre", "antifascist", "jeunes", "migrants",
                            "migrantes", "altercados", "bengalas", "mitin", "carabineros", "riot", "riots", "emeute",
                            "emeutes", "lacrymo", "indigenas", "violences urbaines", "17 octobre", "ultra-droite",
                            "ultradroite", "manifestation", "manifestations", "mobilisation", "marcha", "protesters",
                            "street medic", "pillages", "barricades"])
_STRIKE_MILITARY_RE = re.compile(r"\b(?:forces|drone|drones|missile|missiles|shahed|russian|ukrainian|israeli|air)\s+"
                                 r"(?:\w+\s+)?strikes?\b|\bstrikes? (?:hit|on|against|kill)")

# ------------------------------------------------------------------ v0.29 (run 4) : contrôle hors échantillon
# Mesure sur 559 titres jamais vus (carte du 24 octobre, règles v0.28 en ligne) : 257 faux positifs (46 %). Les règles
# ajoutées sont volontairement générales (familles de motifs plutôt que phrases) : sport, annonces et interdictions de
# manifester, alertes météo sans dégâts, brèves locales, procédures judiciaires, déclarations, nouvelles militaires.
SPORT3_WORDS = ["penalty", "penalties", "penaltis", "penales", "goal", "goals", "goles", "gol$", "golazo", "goalie",
                "goalkeeper", "portero", "gardien de but", "squad", "la liga", "premier league", "serie a", "bundesliga",
                "ligue 1", "champions league", "europa league", "cup final", "final place", "semi-final", "semifinal",
                "quarter-final", "matchday", "fixture", "fixtures", "clasico", "partido", "jornada", "por la fecha",
                "camogie", "hurling", "gaelic", "wnbl", "nfl", "mlb", "nhl", "punters", "jockey", "racecourse",
                "sha tin", "yesil sahalar", "stormsteg", "stormers", "lightning stakes", "adelaide lightning", "knockout",
                "head coach", "entrenador", "hat-trick", "hat trick", "red card", "carton rouge",
                "tarjeta roja", "ibrox", "vallecas", "stade de france", "camp nou", "bernabeu",
                "transfer window", "verpflichtet", "secures point", "secure point", "earns point", "victory over",
                "win over", "beats", "sink", "sinks", "draw with", "bulls against", "rayo vs", "vs.", "frente a frente", "historial de",
                "to victory", "real madrid", "atletico madrid", "psg", "juventus", "bayern munich", "manchester united",
                "manchester city", "ac milan", "inter milan", "olympique de marseille", "olympique lyonnais"]
_SPORT3_RE = _word_re(SPORT3_WORDS)
_SCORE_RE = re.compile(r"\b\d{1,2}\s*[-–:]\s*\d{1,2}\b(?!\s*(?:h|heures|ans|km|octobre|october|oct))")
ANNOUNCE_WORDS = ["interdit", "interdite", "interdits", "interdites", "interdiction", "interdictions", "aucune manifestation",
                  "n'est autorisee", "ne sera autorisee", "prefecture", "parcours", "trace de la manifestation", "attendue",
                  "attendues", "attendus", "prevue", "prevues", "a quoi s'attendre", "ce qu'il faut savoir",
                  "quelles mesures", "y aura-t-il", "perturbations attendues", "appelle a manifester", "appellent a",
                  "convoca", "convocan", "scheduled", "to take place", "will take place", "planned protest",
                  "plan to protest", "se organizan", "preparan", "aprovam novos", "redoutent", "redoute", "crainte",
                  "inquiet", "inquietude", "couvre-feu sera", "sera instaure", "dispositif", "securite renforcee",
                  "haute securite", "ultra-securise", "barricaded for possible", "for possible unrest", "renfort",
                  "renforts", "recours", "mesures exceptionnelles", "nouveau parcours", "suivez", "en prevision",
                  "a la veille", "ahead of", "avant la manifestation", "demain", "tomorrow", "samedi prochain",
                  "ce samedi", "ce week-end", "this weekend", "este sabado", "am sonntag", "le prefet", "faut-il"]
_ANNOUNCE_RE = _word_re(ANNOUNCE_WORDS)
_DESPITE_RE = _word_re(["malgre", "despite", "pese a", "a pesar", "brave", "bravent", "ont brave", "defy", "defient"])
# signes qu'une manifestation a bien eu lieu (ou se déroule) : l'annonce n'est alors qu'un détail du récit
_CALL_RE = _word_re(["appelle a", "appellent a", "calls for", "convoca", "convocan", "llama a"])
_PLOT_RE = _word_re(["se organizan para", "para provocar", "plan to provoke", "prevoient de", "planean"])
# citation en tête à la première personne (« J'avais la boule au ventre… ») : témoignage
_LEADING_QUOTE_RE = re.compile(r'^\W{0,3}[«"“„][^»"”“]*\b(?:je|j\'|on|nous|i|we|my|mon|ma|yo|nos)\b[^»"”“]*[»"”“]')
_ANALYSIS3_RE = _word_re(["qui sont", "immersion au", "en immersion", "doivent-elles", "doit-on", "faut-il", "outlets framed", "profiles",
                          "como se ha", "vers un bain", "revele", "revelo", "detalla", "ofensiva mediatica",
                          "offensive mediatique", "media offensive", "awareness", "world polio day", "end polio",
                          "journee de l", "participe a la manifestation", "certificacion", "celebran", "se plantea",
                          "declarar emergencia", "siapkan", "strategi$", "shirya", "incorpora", "para enfrentar",
                          "en campana", "asks officials", "resilient", "plan de riesgos", "estudo clinico",
                          "vacina", "dispositif de detection", "prolonge", "prolongation", "extended until",
                          "compensate"])
_LAUNCH_RE = _word_re(["launches", "launch", "lance", "a lance", "lancement", "sensibilisation", "awareness", "inaugur",
                       "caravane", "campagne", "campaign"])
_HEALTH_NOISE_RE = _word_re(["no confirmed case", "aucun cas confirme", "ningun caso", "negative", "negatif", "negativo",
                             "no outbreak", "clarifies", "en greve", "grevistes", "strike for", "primes", "menacent de suspendre"])
_HAPPENED_RE = _word_re(["blocking", "bloquean", "bloqueando", "occupent", "occupy", "occupying", "ont ", "se sont", "a eu lieu", "ont eu lieu", "took place", "marched", "rallied", "gathered",
                         "protested", "blocked", "bloque", "bloquent", "defilent", "ont defile", "manifestent",
                         "protestan", "protestam", "protestano", "protestieren", "rassemblement a", "rassemblent",
                         "cortege", "en cours", "sous tension", "tensions", "flood", "throng", "fill the streets",
                         "descend on", "took to the streets", "descendent dans la rue", "investissent", "disturbios",
                         "saqueos", "quema", "scontri", "heurts", "echauffourees", "lacrymo", "projectiles", "casse",
                         "degradations", "brises", "affrontements", "clashes", "enfrentamientos", "pillages", "interpell",
                         "detenidos", "arrested", "arrestations", "blesses", "injured", "heridos"])
_TURNOUT_RE = re.compile(r"\d[\d\s .]*\s*(?:manifestants|personnes|people|protesters|manifestantes|demonstrators|"
                         r"persone|menschen|pessoas)\b|\b(?:thousands|hundreds|milliers|centaines|miles|cientos|milhares|"
                         r"tausende|hunderte)\b")
WARNING2_WORDS = ["expected", "predicted", "forecast", "likely by", "likely to", "brewing", "brace for", "braces for",
                  "threatens", "ameaca", "amenaza", "se espera", "se esperan", "a que hora llegan", "registraran",
                  "sigue alerta", "alerta amarilla", "alerta naranja", "alerta verde", "yellow warning", "amber warning",
                  "orange warning", "red warning", "warning in effect", "warning issued", "warnings issued",
                  "alerts issued", "warning for", "flood warning", "flood alert", "uyarisi", "uyari", "upozorava",
                  "предупреждение", "livsfara", "varning", "warnung", "se forma", "low pressure", "depression",
                  "basse pression", "내일", "approaching", "s'approche", "se acerca", "se aproxima", "en camino",
                  "risco de", "riesgo de", "dikkat", "attendues", "attendus", "prevues", "iniciara", "week-end noir",
                  "que pasara", "pourrait", "podria", "could bring"]
_WARNING2_RE = _word_re(WARNING2_WORDS)
_IMPACT2_RE = _word_re(["hits", "hit by", "batters", "battered", "lash", "lashes", "slams", "slam", "sweep", "sweeps",
                        "closes", "closed", "close roads", "cancel", "cancels", "cancelled", "disruption", "disrupts",
                        "prives d'electricite", "coupures", "power cut", "without power", "blackout", "stranded",
                        "flooded", "inundad", "anegad", "plough", "injured", "blesses", "degats", "damage", "destroyed", "derrumb",
                        "collapsed", "arrastrad", "evacu", "kills", "killed", "dead", "muertos", "morts", "rescued",
                        "submerg", "affected", "afectad", "touched down", "made landfall", "toque tierra", "landfall",
                        "brings heavy", "apporte", "trae fuertes", "scrapped", "annule", "annulee", "suspendu", "provoc"])
DIGEST2_RE = re.compile(r"\b(?:en vivo|en direct|live|minute par minute|minuto a minuto|recap|morning recap|итоги дня)\b"
                        r".{0,80}\b(?:hoy|today|aujourd'hui|cette semaine|this week|\d{1,2} de (?:octubre|noviembre)|"
                        r"seguridad|clima|bloqueos|top stories|other top)", re.I)
JUDICIAL2_WORDS = ["judge rules", "judge says", "juge", "jugee", "juge a", "juzgar", "juicio", "court orders", "court rules",
                   "court order", "panel to hear", "to hear evidence", "suit over", "lawsuit", "sues", "demanda a",
                   "apologie", "apologia", "inculpe", "mis en examen", "procesan", "denuncian en", "privados de libertad",
                   "nab", "nabs", "nabbed", "presentes au", "presentados", "aprehenden", "perquisizioni", "perquisitions",
                   "allanamientos", "fauteurs de troubles presentes", "case after", "changes stance", "igpn",
                   "enquete de l'igpn", "enquete ouverte", "probe launched", "launch probe", "launches probe", "توقيف",
                   "القبض على", "judge says", "judge orders", "must have new manager"]
_JUDICIAL2_RE = _word_re(JUDICIAL2_WORDS)
# verbes de réaction souvent attachés au récit d'un vrai fait (« denuncian secuestro », « exigen paz ») volontairement
# absents : ils ne suffisent pas à faire d'un titre une simple déclaration
STATEMENT3_WORDS = ["calls on", "llama a", "reaffirme", "reaffirms", "insiste", "distances itself", "se desmarca",
                    "issues warning", "harsh warning", "sounds alarm", "alerte lancee", "lance l'alerte", "alleges",
                    "says ex", "former u.s. envoy", "ex-us envoy", "envoy says", "minister says", "commissioner says",
                    "president issues", "offers to", "has offered", "affirme que", "furieux", "furious", "criticise",
                    "criticize", "seeks to portray", "عون:", "گفت", "کارشناس", "تشديد الإجراءات", "إجراءات أمنية",
                    "tightens security", "tightening security", "heightened security", "renforce la securite",
                    "threatening", "fears that", "fear that", "may attack", "procureur", "prosecutor", "fiscal general", "falam em"]
_STATEMENT3_RE = _word_re(STATEMENT3_WORDS)
# suites certaines, même si le titre rappelle le bilan (« body of Bangladeshi killed in Riyadh attack arrives in Dhaka »)
_AFTERMATH_STRICT_RE = _word_re(["vigil$", "vigils", "candlelight", "vigile$", "veillee", "condolence", "condoleances", "عزاء",
                                 "blood donation", "التبرع بالدم", "discharged", "dado de alta", "body of", "repatri",
                                 "played dead", "playing dead", "hablo el hombre", "le recit", "recit glacant", "retour sur",
                                 "bilan mitige", "studi kasus", "perdieron todo", "que cultivos", "habilitada", "reopened",
                                 "fin de la greve", "end hunger strike", "agrees to end", "au obtinut", "promisiuni",
                                 "orders checks", "after years", "years after", "historia de", "la dramatica historia",
                                 "perdidas aseguradas", "insured losses", "ayuda federal", "federal aid", "provides",
                                 "donates", "sediakan", "relawan", "يتفقد", "inspects", "inspect", "readiness",
                                 "rescue kidnap", "rescues kidnap", "rescued kidnap", "kidnap victim", "evitaron",
                                 "evitan", "frustraron", "plans for", "discussed plans"])
AFTERMATH3_WORDS = ["arrives in", "historial", "recit", "tras los disturbios", "apres la liberation", "after the release",
                    "un an apres", "a year after", "year after", "penyebab", "drama de los", "se han perdido", "reabierta",
                    "back to normal", "retour a la normale", "ends hunger strike", "ont obtenu"]
_AFTERMATH3_RE = _word_re(AFTERMATH3_WORDS)
MILITARY3_WORDS = ["improves", "mass-produces", "mass produces", "veut produire", "produire", "to produce", "production",
                   "recruiting", "recruit", "recrute", "arming", "delays approval", "approval of", "patriot missiles",
                   "missile defense", "missile defence", "spent", "deploys", "deploy", "sends troops", "unit base",
                   "sets up", "lessons", "trains its", "training", "drills", "exercise", "manoeuvres", "maniobras"]
_MILITARY3_RE = _word_re(MILITARY3_WORDS)
_ECONOMY2_RE = _word_re(["oil price", "prix du petrole", "barrel", "baril", "precio del petroleo", "stocks", "markets",
                         "marches financiers", "exports", "export", "eksport", "trade deal", "inflation", "tariff"])
CULTURE2_WORDS = ["cartelera", "cine", "cinema", "festival", "fest$", "cortometrajes", "horror", "terror se toma",
                  "game", "jeu video", "satire", "satira", "mural", "lan-party", "lan party",
                  "vulkanlan", "celebs", "celebrity", "selebriti", "seleb$", "speak up", "ex-miss", "miss universe", "concierto",
                  "concert",
                  "tiger shroff", "bollywood", "series", "netflix", "museum", "exhibition", "mostra", "zoo"]
_CULTURE2_RE = _word_re(CULTURE2_WORDS)
_MISC_NOISE_RE = re.compile(r"\bbird strike\b|\bhacked to death\b|\bkalp krizi\b|\bcrime epidemic\b|\bepidemic of\b|"
                            r"\bcrocodile\b|\bcrocodil|\bjadwal\b|\bpemadaman\b|"
                            r"\bcoupures? d'electricite annoncees\b|\bmanifesto\b|\bmanifeste electoral|"
                            r"\bscam\b|\bonline fraud\b|\bescroquerie\b|\bfraude en ligne\b|\bcyberlibel\b|\bcaravane\b|"
                            r"\bprejudices de la cybercriminalite\b|\bmiddelalder|\bmedieval\b|\bmoyen age\b|"
                            r"\bstate of emergency\b.{0,40}\b(?:youth|services|children)|\btrau\b|\bbuffalo\b|"
                            r"\bworld \w+ day\b|\b(?:janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|"
                            r"novembre|decembre) dernier\b|\beksport\b")
_HINDI_PROTEST_RE = _word_re(["धरना", "विरोध प्रदर्शन", "आंदोलन", "लाठीचार्ज", "आंसू गैस", "बंद", "हड़ताल", "पथराव"])
_HINDI_DESK_RE = re.compile(r"^[\w .'-]{2,30}\s(?:news|samachar|समाचार)\s*[:|]", re.I)


def audit3_noise(t, cat):
    """Bruit (v0.29) : sport, culture, faux sens, brèves locales en hindi."""
    if _SPORT3_RE.search(t) and not _VIOLENCE_RE.search(t.replace("strike", "")) and cat not in NATURAL - {"storm"}:
        return "sport"
    if _SCORE_RE.search(t) and re.search(r"\bvs?\.?\b|\bcontre\b|\bcontra\b|\bagainst\b|\bfecha\b|\bliga\b", t) \
            and not _FRESH_RE.search(t):
        return "sport"
    if _CULTURE2_RE.search(t) and not heavy_toll(t) and not _PHYSICAL2_RE.search(t):
        return "hors sujet (culture)"
    if _MISC_NOISE_RE.search(t):
        return "hors sujet"
    if cat in ("cyber", "infrastructure") and _LAUNCH_RE.search(t) and not _FRESH_RE.search(t) \
            and not _PHYSICAL2_RE.search(t):
        return "annonce"
    if _DEVANAGARI.search(t) and not heavy_toll(t) and (
            _HINDI_DESK_RE.search(t) or (cat == "unrest" and not _HINDI_PROTEST_RE.search(t))):
        return "fait divers local"
    if cat in ("armed_conflict", "attack", "unrest") and _ECONOMY2_RE.search(t) and not _FRESH_RE.search(t):
        return "économie"
    return None


def audit3_context(t, cat, fresh, physical):
    """Contexte (v0.29) : annonces, alertes sans dégâts, résumés, procédures, déclarations, suites, militaire."""
    if DIGEST2_RE.search(t):
        return "analyse"
    if _AFTERMATH_STRICT_RE.search(t):
        return "prévention, bilan ou suites" if cat in NATURAL or cat == "health" else "suites (enquête, hommage, témoignage)"
    if _ANALYSIS3_RE.search(t) or (_LEADING_QUOTE_RE.search(t) and not physical and cat in VIOLENT_CATS | {"unrest"}):
        return "analyse"
    if _JUDICIAL2_RE.search(t) and cat in NATURAL:
        return "arrestation ou suites"
    if cat in NATURAL or cat == "health":
        if _WARNING2_RE.search(t) and not _IMPACT2_RE.search(t) and not fresh:
            return "prévision"
        if cat == "health" and _HEALTH_NOISE_RE.search(t):
            return "prévention, bilan ou suites"
        if _AFTERMATH3_RE.search(t) or (_STATEMENT3_RE.search(t) and not fresh):
            return "prévention, bilan ou suites"
        return None
    if cat == "unrest" and ((_ANNOUNCE_RE.search(t) and not physical and not _TURNOUT_RE.search(t)
                             and not _HAPPENED_RE.search(t) and (not _DESPITE_RE.search(t) or _CALL_RE.search(t)))
                            or _PLOT_RE.search(t)):
        return "annonce"
    if _JUDICIAL2_RE.search(t) and not (physical and cat == "unrest"):
        return "arrestation ou suites"
    if _AFTERMATH3_RE.search(t) and not fresh:
        return "suites (enquête, hommage, témoignage)"
    if _STATEMENT3_RE.search(t) and not physical:
        return "déclaration"
    if cat in VIOLENT_CATS and _MILITARY3_RE.search(t) and not fresh and not _CONCRETE_ATTACK_RE.search(t):
        return "annonce militaire"
    return None

def audit_noise(t, cat):
    """Non-incidents relevés en production (v0.28), texte normalisé : motif d'exclusion, ou None."""
    why = audit3_noise(t, cat)
    if why:
        return why
    if cat in ("attack", "crime") and _LOGISTICS_RE.search(t):
        return "hors sujet (enlèvement de marchandises)"
    if cat == "flood" and _SEWAGE_RE.search(t) and not heavy_toll(t):
        return "pollution locale"
    if cat in ("attack", "crime") and _POLICE_INVOLVED_RE.search(t) and not heavy_toll(t):
        return "intervention policière"
    if cat in ("attack", "crime", "terrorism") and _MANHUNT_RE.search(t) and _ALLEGED_RE.search(t):
        return "personne recherchée"
    if cat in ("attack", "crime") and not heavy_toll(t) and (
            (_DEVANAGARI.search(t) and _LOCAL_DESK_RE.search(t)) or _SOUTH_ASIA_CRIME_RE.search(t)):
        return "fait divers local"
    # v0.28, run 2
    if cat in ("attack", "crime") and not heavy_toll(t) and (
            (_DEVANAGARI.search(t) and not _HINDI_SECURITY_RE.search(t)) or
            (_URDU_RE.search(t) and not _URDU_SECURITY_RE.search(t))):
        return "fait divers local"   # brèves régionales en hindi et en ourdou : querelles, vols, règlements de comptes
    if cat in VIOLENT_CATS and _POLICE_CLASH_RE.search(t) and not heavy_toll(t):
        return "intervention policière"
    if cat in VIOLENT_CATS and _VERBAL_CLASH_RE.search(t) and not _FRESH_RE.search(t):
        return "politique (joute verbale)"
    if _SPORT2_RE.search(t):
        return "sport"
    if _ANIMAL_RE.search(t) and not heavy_toll(t):
        return "hors sujet (animaux)"
    if _FACTCHECK_RE.search(t):
        return "rétrospective ou démenti"
    if cat == "earthquake" and _WEAK_QUAKE_JA_RE.search(t):
        return "séisme faible (couvert par l'USGS)"
    if _JA_NOISE_RE.search(t):
        return "hors sujet"
    if _CULTURE_RE.search(t):
        return "hors sujet (culture)"
    if cat in VIOLENT_CATS and _SEIZURE2_RE.search(t) and not _FRESH_RE.search(t):
        return "saisie"
    if cat in ("attack", "crime") and _FAMILY_RE.search(t):
        return "fait divers"
    if cat in VIOLENT_CATS and _BR_CONFRONTO_RE.search(t) and _BR_POLICE_RE.search(t) and not heavy_toll(t):
        return "intervention policière"
    return None


def audit_context(t, cat):
    """Titres de sûreté qui ne décrivent pas un fait physique (v0.28) : motif, ou None. Texte normalisé."""
    fresh = bool(_FRESH_RE.search(t))   # casualty_toll lirait « 53 personel » (indonésien) comme un bilan
    if cat in NATURAL or cat == "health":
        if _FORECAST_RE.search(t) and not _IMPACT_RE.search(t) and not fresh:
            return "prévision"
        if _AFTERCARE_RE.search(t):
            return "prévention, bilan ou suites"
        return audit_context2(t, cat, fresh)
    if _TESTIMONY_RE.search(t) and not fresh and not _PHYSICAL2_RE.search(t):
        return "analyse"
    if _SUMMON_RE.search(t) and not (fresh and not _SUMMON_RE.search(" ".join(t.split()[:8]))):
        return "arrestation ou suites"
    if cat in ("armed_conflict", "terrorism", "attack") and _CEASEFIRE_RE.search(t) and not _VIOLATION_RE.search(t) \
            and not fresh and not _CONCRETE_ATTACK_RE.search(t):
        return "cessez-le-feu (annonce)"
    if cat in VIOLENT_CATS and _WARNS_AGAINST_RE.search(t) and not fresh:
        return "déclaration"
    if cat in VIOLENT_CATS and _STATEMENT_RE.search(t) and not fresh and not _CONCRETE_ATTACK_RE.search(t):
        return "déclaration"
    if cat in ("armed_conflict", "terrorism") and _MISSILE_TEST_RE.search(t) and not fresh:
        return "annonce militaire"
    if cat == "unrest" and _AFTER_RIOTS_RE.search(t) and not fresh:
        return "prévention, bilan ou suites"
    if cat in ("health",) and _AFTERCARE_RE.search(t):
        return "prévention, bilan ou suites"
    return audit_context2(t, cat, fresh)


def audit_context2(t, cat, fresh):
    """Second audit de la production (v0.28, run 2) : suites, menaces, analyses, sujets militaires, prévention."""
    soft = _FOLLOWUP_SOFT_RE.search(t)
    # « après les émeutes » : le mot « émeutes » de la formule ne compte pas comme un fait décrit
    rest = (t[:soft.start()] + " " + t[soft.end():]) if soft else t
    rest = rest.replace("couvre-feu", " ").replace("toque de queda", " ")
    physical = bool(_FRESH_RE.search(rest)) or bool(_PHYSICAL2_RE.search(rest))
    if _DIGEST_RE.search(t) or _GENRE_RE.search(t) or _ANALYSIS_STRICT_RE.search(t):
        return "analyse"
    why = audit3_context(t, cat, fresh, physical)   # v0.29 (run 4)
    if why:
        return why
    if cat in NATURAL or cat == "health":
        if _PREPARE_RE.search(t) and not (fresh and not _FOLLOWUP_RE.search(t)):
            return "prévention, bilan ou suites"
        if _PREPARE_STRICT_RE.search(t):
            return "prévention, bilan ou suites"
        if _PLAN_PROTEST_RE.search(t) or (_QUOTE_SAYS_RE.search(t) and not fresh):
            return "déclaration"
        if _FOLLOWUP_RE.search(t) or _ANALYSIS_STRICT_RE.search(t) or (
                (_ANALYSIS2_RE.search(t) or _STATEMENT2_RE.search(t) or _FOLLOWUP_SOFT_RE.search(t))
                and not fresh and not _IMPACT_RE.search(t) and not _NAT_IMPACT2_RE.search(t)):
            return "prévention, bilan ou suites"
        return None
    if _FOLLOWUP_RE.search(t) or (soft and not physical) or \
            _ARREST_LEAD_RE.search(" ".join(t.split()[:8])):
        return "suites (enquête, hommage, témoignage)"
    if _ANALYSIS2_RE.search(t) and not physical:
        return "analyse"
    if cat in VIOLENT_CATS | {"unrest", "political"} and _THREAT_RE.search(t) and not fresh:
        return "déclaration"
    if _STATEMENT2_RE.search(t) and not physical:
        return "déclaration"
    if cat in VIOLENT_CATS and not _UXO_DEADLY_RE.search(t) and (_MILITARY_NEWS_RE.search(" ".join(t.split()[:8])) or
                                                                 (_MILITARY_NEWS_RE.search(t) and not fresh)):
        return "annonce militaire"
    if _QUOTE_SAYS_RE.search(t) and not physical:
        return "déclaration"
    if cat in ("unrest", "health", "political") and _PLAN_PROTEST_RE.search(t):
        return "annonce"
    return None


def is_event(title, cat):
    """Titre classé (catégorie connue) qui décrit un fait physique à placer sur la carte."""
    return bool(cat) and not not_incident(title, cat) and not context(title, cat)


_GDELT_PHYSICAL_RE = _word_re(["teargas", "flames", "smoke", "shot at", "shoot down", "shot down", "hits", "hit by", "raid",
                               "raids", "crash", "crashes", "collapse", "stampede", "looted", "obstruct", "blocked", "fire"])
_GDELT_SOFT = {"judiciaire", "suites judiciaires ou hommage", "rétrospective ou projet", "analyse (pas d'incident)",
               "politique locale ou judiciaire", "séisme faible (couvert par l'USGS)"}


def gdelt_noise(headline):
    """GDELT code ses événements à partir d'articles : la catégorie vient de GDELT, mais le titre réel de l'article
    (headline) dit souvent autre chose (portrait, procès, tribune, people). Motif d'exclusion, ou None (v0.23).
    Plus indulgent que le tri de la presse : on n'écarte que ce qui n'a manifestement rien de physique."""
    h = (headline or "").strip()
    if not h:
        return None
    t = _SEIZURE_RE.sub("saisie", norm(h))
    found = [c for c in PRIORITY if _CAT_RE[c].search(t)]
    if not found:
        if _VIOLENCE_RE.search(t) or _CONFLICT_EVENT_RE.search(t) or _PHYSICAL_RE.search(t) or _GDELT_PHYSICAL_RE.search(t):
            return None
        return "hors sujet"
    if _NOISE_RE.search(t):
        return "hors sujet"
    cat = found[0]
    why = not_incident(h, cat)
    if why in _GDELT_SOFT:
        return why
    return context(h, cat)


def classify(title):
    """Renvoie (catégorie, gravité) ou (None, None) si le titre ne relève pas de la sûreté."""
    t = _SEIZURE_RE.sub("saisie", norm(title))
    t = _OVERTURN_RE.sub("تدهور", t)   # v0.214 : « انقلاب سيارة » (véhicule renversé) n'est pas un coup d'État
    t = re.sub(r"\bpeste (?=(?:o |un |una |\d))", "plus de ", t)   # roumain « peste 90 » = plus de 90 (pas la peste)
    if _NOISE_RE.search(t):
        return None, None
    found = [c for c in PRIORITY if _CAT_RE[c].search(t)]
    if _LIGHTNING_RE.search(t):
        found = ["storm"] + [c for c in found if c not in ("armed_conflict", "attack", "storm")]
    if not found and _MASS_RE.search(t) and casualty_toll(t) >= 3:
        found = ["attack"]   # v0.214 : « Massacre in Plateau village kills 20 », « Masacre en Guanajuato deja 12 muertos »
    if not found:
        return None, None
    cat = found[0]
    if cat == "diplomatic" and _ELECTION_VIOLENCE_RE.search(t):
        cat = "unrest"   # « élections sous tension : tirs et urnes incendiées » : un fait physique
    if cat == "attack" and _EXPLOSION_RE.search(t) and not _INTENT_RE.search(t) and not _GENERIC_ATTACK_RE.search(t):
        # explosion sans intention affichée : volcan, accident industriel ou domestique, ou attaque contre une cible
        others = [c for c in found[1:] if c not in ("attack", "crime")]
        if _FIREWORK_RE.search(t):
            return None, None
        if others:
            cat = others[0]
        elif _SECURITY_TARGET_RE.search(t) and not _ACCIDENT_RE.search(t):
            pass  # attaque probable (poste de sécurité, marché, bus…)
        elif _VIOLENCE_RE.search(t) or casualty_toll(t) or _ACCIDENT_RE.search(t) or _INDUSTRIAL_RE.search(t):
            cat = "infrastructure"
        else:
            return None, None
    if cat in ("armed_conflict", "attack", "political") and not _MILITARY_RE.search(t) and not _ARMED_GROUP_RE.search(t):
        natural = [c for c in found if c in NATURAL and not (c == "storm" and cat == "attack")]   # « stürmt Schule »
        if natural:   # « un séisme frappe », « Hyères frappée par une crue », « state of emergency after a storm » (v0.31)
            cat = natural[0]
    if cat in ("attack", "crime") and _CYBER_HINT_RE.search(t) and not _VIOLENCE_RE.search(t):
        cat = "cyber"   # « lycées piratés : les élèves doivent changer leur mot de passe » (v0.28)
    if cat == "armed_conflict" and (("unrest" in found and _PROTEST_RE.search(t)) or _CIVIL_UNREST_RE.search(t)) \
            and not _MILITARY_RE.search(t) and not _ARMED_GROUP_RE.search(t):
        cat = "unrest"  # manifestation dispersée au gaz lacrymogène, heurts avec la police (v0.28)
    # v0.28, run 2
    if cat == "flood" and _FLOOD_METAPHOR_RE.search(t):
        if not (_PROTESTERS_RE.search(t) and "unrest" in _CAT_RE):
            return None, None   # « posters flood Kaduna », « synthetic drugs flooding the US »
        cat = "unrest"          # « Thousands flood Athens streets in education protest »
    if cat == "volcano" and _PROTEST_MINE_RE.search(t):
        return ("unrest", BASE_SEVERITY["unrest"]) if _word_re(["protest", "refuza"]).search(t) else (None, None)
    if cat == "landslide" and _LANDSLIDE_VICTORY_RE.search(t):
        return None, None
    if cat == "terrorism" and _TERROR_METAPHOR_RE.search(t):
        rest = [c for c in found if c != "terrorism" and _CAT_RE[c].search(_TERROR_METAPHOR_RE.sub(" ", t))]
        if not rest:
            return None, None
        cat = rest[0]           # « système d'artillerie qui terrorisait Kherson » : conflit armé, pas terrorisme
    if cat == "unrest" and _STRIKE_MILITARY_RE.search(t) and not _PROTEST_RE.search(t):
        cat = "armed_conflict"  # « Russian forces strike energy facility » n'est pas une grève
    if cat == "armed_conflict" and _UNREST_HINT_RE.search(t) and not _MILITARY_RE.search(t) \
            and not _ARMED_GROUP_RE.search(t) and not _STRIKE_MILITARY_RE.search(t):
        cat = "unrest"          # heurts avec la police, émeutes urbaines du 17 octobre
    if cat in ("attack", "crime") and "unrest" in found and _PROTEST_RE.search(t) \
            and not_incident(title, cat) == "fait divers" and not not_incident(title, "unrest"):
        cat = "unrest"   # v0.219 : « Manifestation des Forces vives : un jeune tué par balle » n'est pas un fait divers
    if not_incident(title, cat):
        return None, None
    sev = BASE_SEVERITY[cat]
    if _ESC_RE.search(t):
        sev += 1
    deaths = [int(m.group(1)) for m in DEATH_RE.finditer(title)] + \
             [int(m.group(1)) for m in KILLS_RE.finditer(title)] + \
             [int(m.group(1)) for m in _ZH_DEAD_RE.finditer(title)] + \
             [int(m.group(1)) for m in _AM_DEAD_RE.finditer(title)] + \
             [int(m.group(1)) for m in _UR_DEAD_RE.finditer(title)]   # chinois (v0.170), amharique (v0.171), ourdou (v0.186)
    if deaths:
        d = max(deaths)
        sev = max(sev, 4 if d >= 50 else 3 if d >= 10 else 2)
    return cat, min(sev, 4)


def is_economic(title):
    return bool(_ECO_RE.search(norm(title)))
