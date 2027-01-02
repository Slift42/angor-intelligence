"""Mots-clés de la presse (v0.229, sortis de veille/press.py) : catégories, gravité, mobilisations, lieux à ignorer, langues.

Des listes et les expressions régulières qui en découlent ; aucune décision ici. Les règles sont dans veille/press_tri.py."""
import re
import unicodedata

from . import langs

# ------------------------------------------------------------------ mots-clés
# Chaque entrée : racines de mots (début de mot), toutes langues confondues.
CATEGORY_WORDS = {
    "terrorism": ["terror", "jihad", "djihad", "yihad", "isis", "daech", "daesh", "al-qaida", "al qaeda", "al-qaeda",
                  "al-shabaab", "boko haram", "attentat", "suicide bomb", "kamikaze", "terör", "террор", "теракт",
                  "إرهاب", "انتحاري", "zamach terror", "anschlag"],
    "attack": ["attack", "attaque", "ataque", "atentado", "attacco", "angriff", "aanval", "atak", "saldırı", "напад",
               "нападение", "هجوم", "bomb", "bombs", "bombe$", "bombes$", "bombing", "bomba$", "bombas$", "explos", "blast", "gunm", "shooting", "fusillade", "tiroteo",
               "tiroteio", "sparatoria", "schießerei", "schiesserei", "strzelanin", "silahlı", "стрельб", "استهداف",
               "stabbing", "poignard", "kidnap", "enlèvement", "enleve", "secuestro", "sequestro", "rapimento",
               "entführ", "porwan", "kaçırıl", "похищ", "اختطاف", "hostage", "otage", "rehén", "refém", "ostaggi", "geisel",
               "assassin", "ied", "grenade", "arson", "incendie criminel", "взрыв", "вибух", "patlama", "pirates", "hijack", "hijacked", "hijacker"],
    "armed_conflict": ["airstrike", "air strike", "frappe", "bombard", "shelling", "artiller", "missile", "drone strike",
                       "drone strikes", "drone attack", "drone attacks", "attaque de drone", "attaques de drones", "frappe de drone",
                       "drones explosivos", "drones kamikazes", "drones kamikaze", "drones cargados", "drone-strike", "drones target", "drones hit",
                       "forces advance", "advance on", "advance in", "retake", "retakes", "recapture", "takes control",
                       "take control", "prend le controle", "toma el control", "rebels retreat", "clashes", "affrontement", "enfrentamiento", "confronto", "combat", "offensive",
                       "ofensiva", "gefecht", "kämpfe", "walki", "çatışma", "бой", "обстрел", "удар", "اشتباك",
                       "غارة", "قصف", "strikes kill", "strike kills", "strikes hit", "strikes on", "strike on", "strike hits", "strike hit", "deadly strike", "russian strike", "israeli strike", "missile strike", "hit by russian", "hit by israeli", "guided bomb", "frappes", "troops", "militants", "rebels", "rebelles", "rebeldes", "insurg", "ceasefire",
                       "cessez-le-feu", "alto el fuego", "invasion", "incursion", "militia", "milice", "milicia",
                       "war ", "guerre", "guerra", "krieg", "wojna", "savaş", "войн", "حرب",
                       # v0.170 : crise anglophone du Cameroun (« Separatist fighters kill… », « Amba boys »)
                       "separatist", "amba boys", "amba fighters", "ambazonia",
                       # v0.171 : groupes armés d'Éthiopie et d'Afghanistan (« Fano » seul est aussi une ville italienne)
                       "fano militia", "fano fighters", "fano forces", "fano militants", "ola fighters", "ola militants",
                       "oromo liberation army", "ola-shene", "taliban fighters", "national resistance front",
                       "afghanistan freedom front", "iskp", "is-k", "isis-k", "islamic state khorasan",
                       "islamic state-khorasan"],
    "unrest": ["protest", "manifest", "demonstrat", "riot", "émeute", "emeute", "disturbio", "motim", "rivolta",
               "unruhen", "zamieszki", "ayaklanma", "бунт", "протест", "احتجاج", "مظاهر", "strike", "grève",
               "greve", "huelga", "sciopero", "streik", "staking", "strajk", "grev", "забастов", "إضراب",
               "blockade", "blocage", "bloqueo", "blocus", "heurts", "échauffourée", "echauffouree", "clashes with police", "curfew", "couvre-feu", "toque de queda", "coprifuoco",
               "ausgangssperre", "tear gas", "gaz lacrymogène", "lacrimógeno", "unrest", "troubles", "looting", "pillage", "saqueo"],
    "political": ["coup d'etat", "coup d etat", "coups d'etat", "coup attempt", "attempted coup", "failed coup", "military coup",
                  "tentative de coup", "coup militaire", "golpe de estado", "golpe militar", "intento de golpe", "golpe de estado",
                  "golpista", "golpistas", "colpo di stato", "staatsstreich", "militarputsch", "putsch", "darbe", "переворот", "انقلاب", "state of emergency", "état d'urgence",
                  "estado de emergencia", "stato di emergenza", "ausnahmezustand", "stan wyjątkowy", "olağanüstü hal",
                  "чрезвычайн", "حالة الطوارئ", "martial law", "loi martiale", "ley marcial", "impeach", "destitution",
                  ],
    "crime": ["cartel", "gang", "narco", "trafic de drogue", "drug traffick", "narcotráfico", "mafia", "robbery",
              "braquage", "atraco", "assalto", "rapina", "raub", "napad rabunkowy", "soygun", "ограблен", "سطو",
              "homicid", "homicide", "murder", "meurtre", "asesinato", "omicidio", "mord", "zabójstw", "cinayet",
              "убийств", "قتل", "piracy", "piraterie", "piratería", "extortion", "racket"],
    "cyber": ["cyber", "ransomware", "rançongiciel", "hack", "hacker", "hacked", "piratage", "data breach", "fuite de données",
              "ciberataque", "ataque informático", "attacco informatico", "hackerangriff", "atak hakerski",
              "siber saldırı", "кибератак", "хакер", "هجوم إلكتروني", "ddos", "malware", "phishing"],
    "infrastructure": ["blackout", "power outage", "panne d'électricité", "coupure", "apagón", "apagão", "blackout elettrico",
                       "stromausfall", "awaria prądu", "elektrik kesintisi", "отключени", "انقطاع الكهرباء",
                       "derail", "déraill", "descarril", "plane crash", "crash d'avion", "accidente aéreo",
                       "port closed", "airport closed", "aéroport fermé", "dam ", "barrage", "pipeline", "gazoduc",
                       "internet shutdown", "coupure d'internet", "collapse", "effondrement", "derrumbe",
                       # v0.60 : pannes de courant hors d'Europe (délestages d'Afrique, d'Asie du Sud, d'Amérique latine)
                       "power cut", "power failure", "load shedding", "load-shedding", "loadshedding", "brownout",
                       "grid collapse", "délestage électrique", "délestages électriques", "coupure d'électricité",
                       "coupures d'électricité", "corte de luz", "cortes de luz", "racionamiento eléctrico",
                       "falta de energia", "queda de energia", "انقطاع التيار"],
    "health": ["outbreak", "épidémie", "epidemia", "epidemie", "salgın", "эпидеми", "وباء", "cholera", "choléra",
               "cólera", "ebola", "marburg", "mpox", "measles", "rougeole", "sarampión", "dengue", "malaria",
               "paludisme", "avian flu", "grippe aviaire", "gripe aviar", "h5n1", "pandemic", "pandémie",
               "anthrax", "plague", "peste", "polio", "meningitis", "méningite", "lassa", "nipah", "yellow fever"],
    "earthquake": ["earthquake", "temblor", "enjambre sismico", "séisme", "seisme", "tremblement de terre", "sismo", "terremoto", "erdbeben",
                   "aardbeving", "trzęsienie", "deprem", "землетрясени", "زلزال", "tsunami", "magnitude"],
    "flood": ["flood", "inondation", "crue", "inundaci", "inundaç", "alluvion", "hochwasser", "überschwemm",
              "overstroming", "powódź", "sel ", "selde", "наводнени", "فيضان", "flash flood", "torrential"],
    "cyclone": ["cyclone", "hurricane", "ouragan", "huracán", "furacão", "uragano", "hurrikan", "typhoon", "typhon",
                "tifón", "tufão", "tifone", "taifun", "tajfun", "tayfun", "тайфун", "ураган", "إعصار", "tropical storm",
                "tempête tropicale", "tormenta tropical"],
    "storm": ["storm", "tempête", "tormenta", "tempestade", "tempesta", "sturm", "unwetter", "burza", "fırtına",
              "шторм", "буря", "عاصفة", "tornado", "blizzard", "hailstorm", "grêle", "granizo", "snowstorm"],
    "wildfire": ["wildfire", "forest fire", "bushfire", "feu de forêt", "incendie de forêt", "incendios forestales",
                 "incendio forestal", "incêndio florestal", "incendio boschivo", "waldbrand", "bosbrand",
                 "pożar lasu", "orman yangını", "лесной пожар", "حريق غابات"],
    "volcano": ["volcan", "volcano", "vulcão", "vulcano", "vulkan", "wulkan", "yanardağ", "вулкан", "بركان", "eruption", "éruption", "erupción"],
    "landslide": ["landslide", "glissement de terrain", "eboulement sur", "eboulement dans", "eboulement de terrain",
                  "eboulement meurtrier", "eboulements meurtriers", "eboulement fait", "eboulement a ", "deslizamiento", "deslizamento", "frana", "erdrutsch",
                  "osuwisko", "heyelan", "оползень", "انهيار أرضي", "mudslide", "coulée de boue", "avalanche"],
    "extreme_temp": ["heatwave", "heat wave", "canicule", "ola de calor", "onda de calor", "ondata di calore",
                     "hitzewelle", "fala upałów", "sıcak hava dalgası", "жара", "موجة حر", "cold wave", "vague de froid"],
    "drought": ["drought", "sécheresse", "sequía", "seca", "siccità", "dürre", "susza", "kuraklık", "засух", "جفاف", "famine"],
}
# Langues ajoutées en v0.9 (presse des 25 pays) : hébreu, indonésien, thaï, chinois, persan, ourdou,
# bengali, amharique, somali. Listes volontairement courtes : les mots les moins ambigus.
EXTRA_WORDS = {
    "terrorism": ["טרור", "מחבל", "teroris", "terorisme", "bom bunuh diri", "ก่อการร้าย", "恐怖袭击", "恐怖襲擊", "恐袭",
                  "تروریست", "دہشت گرد", "دہشتگرد", "دہشت گردی", "জঙ্গি", "সন্ত্রাস", "አሸባሪ", "argagax"],
    "attack": ["פיגוע", "פיצוץ", "ירי", "חטיפה", "חטוף", "serangan", "ledakan", "penembakan", "penculikan", "sandera",
               "โจมตี", "ระเบิด", "ลอบยิง", "กราดยิง", "ลักพาตัว", "ตัวประกัน", "袭击", "襲擊", "爆炸", "枪击", "槍擊", "持刀",
               "砍人", "绑架", "綁架", "人质", "人質", "纵火", "縱火", "حمله", "تیراندازی", "گروگان", "انفجار", "حملہ", "دھماکہ",
               "دھماکا", "فائرنگ", "اغوا", "یرغمال", "হামলা", "বিস্ফোরণ", "গুলি", "অপহরণ", "ጥቃት", "ፍንዳታ", "እገታ",
               "weerar", "qarax", "toogasho", "afduub",
               # v0.214 : arabe d'Égypte et du Sinaï (« انفجار عبوة ناسفة في العريش », « مسلحون يقتلون 4 »,
               # « إطلاق نار على حافلة ») ; « وقف إطلاق النار » (cessez-le-feu) reste écarté par le tri
               "عبوة ناسفة", "عبوات ناسفة", "سيارة مفخخة", "تفجير انتحاري", "تفجير إرهابي", "مسلحون", "مسلحين",
               "إطلاق نار على", "إطلاق النار على", "بالرصاص",
               # v0.215 : Maghreb (« مقتل جندي في انفجار لغم بجبل الشعانبي » : mines du mont Chaambi et des maquis)
               "انفجار لغم", "انفجار لغم أرضي"],
    "armed_conflict": ["רקטות", "רקטה", "טילים", "יירוט", "אזעקות", "תקיפה", "bentrok", "kontak senjata", "kkb",
                       "ปะทะ", "สู้รบ", "ขีปนาวุธ", "交火", "空袭", "空襲", "导弹", "導彈", "军事冲突", "軍事衝突",
                       "درگیری", "پهپاد", "موشک", "بمباران", "جنگ", "جھڑپ", "ڈرون", "میزائل", "ውጊያ", "ግጭት",
                       "dagaal", "duqeyn",
                       # amharique (v0.171) : militants, forces armées, Fano
                       "ታጣቂዎች", "ታጣቂዎቹ", "የታጠቁ ኃይሎች", "ፋኖ", "የፋኖ"],
    "unrest": ["הפגנה", "הפגנות", "מהומות", "שביתה", "demonstrasi", "unjuk rasa", "kerusuhan", "mogok",
               "gas air mata", "ชุมนุม", "ประท้วง", "จลาจล", "นัดหยุดงาน", "แก๊สน้ำตา", "抗议", "抗議", "示威",
               "骚乱", "騷亂", "罢工", "罷工", "群体性事件", "催泪", "催淚", "اعتراض", "تجمع", "اعتصاب", "تظاهرات",
               "ناآرامی", "احتجاج", "مظاہرہ", "ہڑتال", "دھرنا", "বিক্ষোভ", "সংঘর্ষ", "হরতাল", "অবরোধ", "কারফিউ",
               "ተቃውሞ", "ሰልፍ", "banaanbax", "mudaaharaad"],
    "political": ["מצב חירום", "kudeta", "keadaan darurat", "รัฐประหาร", "ภาวะฉุกเฉิน",
                  "กฎอัยการศึก", "政变", "政變", "紧急状态", "緊急狀態", "戒严", "戒嚴",
                  "کودتا", "مارشل لاء", "ایمرجنسی", "জরুরি অবস্থা",
                  "አስቸኳይ ጊዜ", "xaalad degdeg"],
    "crime": ["רצח", "נרצח", "pembunuhan", "perampokan", "narkoba", "ฆาตกรรม", "ปล้น", "ยาเสพติด", "谋杀", "謀殺",
              "凶杀", "兇殺", "抢劫", "搶劫", "贩毒", "販毒", "黑帮", "黑幫", "سرقت", "قاچاق", "ڈکیتی", "منشیات",
              "হত্যা", "ডাকাতি", "মাদক", "ግድያ"],
    "cyber": ["סייבר", "peretasan", "serangan siber", "แฮก", "网络攻击", "網絡攻擊", "黑客", "勒索软件", "حمله سایبری", "هکر"],
    "infrastructure": ["pemadaman listrik", "ไฟดับ", "ตกราง", "停电", "停電", "脱轨", "出軌", "坍塌", "矿难", "礦難",
                       "قطعی برق", "خاموشی", "قطع اینترنت", "বিদ্যুৎ বিভ্রাট", "লোডশেডিং", "لوڈشیڈنگ", "لوڈ شیڈنگ",
                       "بجلی کا بریک ڈاؤن", "listrik padam",
                       # v0.215 : arabe du Maghreb (« انهيار منزل بفاس يخلف 3 قتلى ») ; « انهيار » seul reste écarté
                       # (effondrement d'une monnaie, d'une équipe, d'un cessez-le-feu)
                       "انهيار مبنى", "انهيار عمارة", "انهيار بناية", "انهيار منزل", "انهيار بيت", "انهيار سقف",
                       "انهيار جسر", "انهيار عمارات", "انهيار منازل"],
    "health": ["מגפה", "wabah", "demam berdarah", "kolera", "โรคระบาด", "ไข้เลือดออก", "อหิวาต์", "疫情", "霍乱", "霍亂",
               "登革热", "登革熱", "禽流感", "شیوع", "وبا", "ڈینگی", "پولیو", "ہیضہ", "ডেঙ্গু", "কলেরা", "ወረርሽኝ",
               "ኮሌራ", "daacuun"],
    "earthquake": ["רעידת אדמה", "gempa", "แผ่นดินไหว", "地震", "زلزله", "زمین لرزه", "زلزلہ", "ভূমিকম্প",
                   "የመሬት መንቀጥቀጥ", "dhulgariir"],
    "flood": ["שיטפון", "שיטפונות", "banjir", "น้ำท่วม", "洪水", "洪灾", "洪災", "内涝", "سیل", "سیلاب", "বন্যা", "ጎርፍ",
              "fatahaad"],
    "cyclone": ["siklon", "ไต้ฝุ่น", "台风", "颱風", "ঘূর্ণিঝড়"],
    "storm": ["puting beliung", "พายุ", "龙卷风", "龍捲風", "冰雹", "暴风", "طوفان", "آندھی", "ঝড়"],
    "wildfire": ["حريق غابة", "حريق الغابة", "حرائق الغابات", "حريق بغابة", "حريق في غابة", "حرائق غابية",
                 "حريق غابي",   # v0.215 : arabe du Maghreb (« حرائق الغابات تأتي على 500 هكتار بتيزي وزو »)
                 "kebakaran hutan", "karhutla", "ไฟป่า", "山火", "森林火灾", "森林火災", "آتش سوزی جنگل"],
    "volcano": ["erupsi", "gunung api", "ภูเขาไฟ", "火山"],
    "landslide": ["longsor", "ดินถล่ม", "山体滑坡", "山泥傾瀉", "泥石流", "رانش زمین", "لینڈ سلائیڈنگ", "ভূমিধস"],
    "extreme_temp": ["gelombang panas", "คลื่นความร้อน", "热浪", "熱浪", "寒潮", "موج گرما", "ہیٹ ویو", "তাপপ্রবাহ"],
    "drought": ["kekeringan", "ภัยแล้ง", "干旱", "乾旱", "خشکسالی", "খরা", "ድርቅ", "abaar"],
}
for _c, _ws in EXTRA_WORDS.items():
    CATEGORY_WORDS[_c] = CATEGORY_WORDS[_c] + _ws
# 35 langues supplémentaires (v0.25) : japonais, coréen, vietnamien, hindi, langues nordiques, d'Europe centrale,
# des Balkans, du Caucase, swahili, haoussa… (veille/langs.py)
for _c, _ws in langs.category_words().items():
    CATEGORY_WORDS[_c] = CATEGORY_WORDS[_c] + _ws
# Diplomatie & politique (v0.9.2) : signaux sans menace physique directe, conservés dans une catégorie à part
# (hors note de risque) – élections, démissions, sanctions, expulsions de diplomates, rupture de relations.
CATEGORY_WORDS["diplomatic"] = [
    "election", "élection", "elección", "eleição", "elezion", "wahl", "wybor", "seçim", "выбор", "انتخاب", "בחירות",
    "pemilu", "เลือกตั้ง", "选举", "選舉", "انتخابات", "নির্বাচন", "ምርጫ", "doorasho", "referendum", "référendum",
    "resign", "démission", "demission", "dimisión", "renúncia", "dimissioni", "rücktritt", "dymisj", "istifa",
    "отставк", "استقال", "sanction", "sanciones", "sanções", "sanktion", "санкц", "عقوبات", "تحریم",
    "expel", "expulse", "expulsion", "persona non grata", "ambassador", "ambassadeur", "embajador", "embaixador",
    "ambasciatore", "botschafter", "посол", "سفير", "diplomat", "diplomatic ties", "relations diplomatiques",
    "relaciones diplomáticas", "rompt ses relations", "severs ties", "cuts ties", "motion de censure", "no-confidence",
    "no confidence", "remaniement", "reshuffle", "dissolution de l'assemblée", "government collapse", "chute du gouvernement"]
# ordre de priorité quand plusieurs catégories correspondent
PRIORITY = ["terrorism", "armed_conflict", "attack", "earthquake", "cyclone", "flood", "volcano", "wildfire",
            "landslide", "health", "political", "unrest", "cyber", "infrastructure", "crime", "storm",
            "extreme_temp", "drought", "diplomatic"]
# titres regroupés en un seul incident s'ils relèvent de la même famille, au même endroit, le même jour
FAMILY = {"terrorism": "violence", "attack": "violence", "armed_conflict": "violence", "crime": "violence",
          "unrest": "unrest", "political": "political", "diplomatic": "diplomatic"}
BASE_SEVERITY = {"terrorism": 3, "armed_conflict": 2, "attack": 2, "political": 1, "unrest": 1, "crime": 1,
                 "cyber": 1, "infrastructure": 1, "health": 2, "earthquake": 2, "cyclone": 2, "flood": 2,
                 "volcano": 2, "wildfire": 1, "landslide": 2, "storm": 1, "extreme_temp": 1, "drought": 1,
                 "diplomatic": 1}
ESCALATE = ["coup", "golpe", "putsch", "massacre", "masacre", "carnage", "mass shooting", "suicide bomb",
            "kamikaze", "state of emergency", "état d'urgence", "martial law", "loi martiale", "riot", "émeute"]
# ourdou (v0.186) : morts (« جاں بحق »), tués, « martyrs » (forces de sécurité et victimes d'attentats), puis blessés
UR_DEAD = ["جاں بحق", "جان بحق", "ہلاک", "شہید", "زخمی"]   # 4 premiers : morts
# indonésien (v0.190) : tués, morts, soldat tombé, blessés ; « luka » seul est écarté (prénom, ville de Bosnie)
ID_DEAD = ["tewas", "meninggal dunia", "gugur", "tembak mati", "ditembak mati", "korban jiwa", "terluka", "luka-luka", "luka berat"]
# amharique (v0.171) : tués, morts (les 6 premiers : bilans chiffrés), puis blessés
AM_DEAD = ["ተገደሉ", "ተገድለዋል", "ገደሉ", "ገድለዋል", "ሞቱ", "ሞተዋል", "ቆሰሉ", "ቆስለዋል", "ህይወታቸው አለፈ"]
DEATH_RE = re.compile(r"(\d{1,5})\s*(?:people\s+|personnes\s+|personas\s+|pessoas\s+|persone\s+|menschen\s+)?"
                      r"(?:نفر\s+)?(?:dead|killed|die[ds]?|morts?|tués?|muertos|fallecidos|mortos|morti|tote|todesopfer|"
                      r"zabitych|ofiar|ölü|hayatını|погиб|убит|قتيل|قتلى|کشته)", re.I)

KILLS_RE = re.compile(r"(?:kill(?:s|ed|ing)?|tue(?:nt)?|fait|deja|dejan|mata(?:m|n)?|uccide|t[öo]tet)\s+"
                      r"(?:at least\s+|au moins\s+|al menos\s+|pelo menos\s+|almeno\s+|mindestens\s+)?(\d{1,5})", re.I)

ECONOMY_WORDS = ["invest", "contrat", "contract", "contrato", "contratto", "vertrag", "umowa", "sözleşme", "контракт",
                 "عقد", "tender", "appel d'offres", "licitación", "licitação", "gara d'appalto", "ausschreibung",
                 "przetarg", "ihale", "тендер", "مناقصة", "privati", "acquisition", "acquiert", "adquisición",
                 "aquisição", "acquisizione", "übernahme", "przejęci", "satın al", "приобрет", "استحواذ", "factory",
                 "usine", "fábrica", "fabbrica", "fabrik", "fabryk", "fabrika", "завод", "مصنع", "export", "import",
                 "tariff", "droits de douane", "arancel", "tarifa", "dazi", "zölle", "cła", "gümrük", "пошлин",
                 "رسوم جمركية", "free trade", "libre-échange", "accord commercial", "trade deal", "gdp", "pib",
                 "inflation", "inflación", "inflação", "growth", "croissance", "crecimiento", "crescimento",
                 "concession", "mining", "minier", "minería", "mineração", "oil", "pétrole", "petróleo", "gas ",
                 "gaz ", "startup", "joint venture", "partenariat", "partnership", "sanction", "embargo", "ipo",
                 "bourse", "stock exchange", "central bank", "banque centrale", "banco central", "fdi", "ide "]

SPEECH_VERBS = ("says", "said", "warns", "warned", "accuses", "accused", "announces", "denies", "urges", "calls",
                "rejects", "dit", "affirme", "accuse", "annonce", "dénonce", "appelle", "rejette", "dice",
                "afirma", "acusa", "anuncia", "denuncia", "diz", "sagt", "warnt", "wirft", "говорит", "заявил")

LOC_PREP = {"in", "at", "on", "over", "near", "outside", "around", "a", "au", "aux", "en", "pres", "dans", "vers", "cerca", "de", "del", "em", "no", "na", "nel", "nella", "bei", "nahe", "im", "w", "we", "pod", "yakinlarinda",
            "в", "под", "у", "في", "قرب"}
PREP_LANGS = {"en", "fr", "es", "pt", "it", "de", "nl", ""}
NATURAL = {"earthquake", "flood", "cyclone", "storm", "wildfire", "volcano", "landslide", "extreme_temp", "drought"}

STOP_PLACES = {"nice", "mobile", "split", "bath", "reading", "van", "bar", "mary", "victoria", "florence",
               "police", "union", "independence", "liberty", "hope", "mercedes", "concord", "george", "orange",
               "marina", "patience", "trinidad", "valencia", "cordoba", "santiago", "san jose", "la paz", "grand",
               "de", "la", "le", "el", "san", "santa", "centre", "center", "city", "nord", "sud", "north", "south",
               "east", "west", "new", "port", "ville", "gaza city",
               # v0.28 : « White House » est un nom alternatif de Casablanca dans GeoNames
               "white house", "maison blanche", "casa blanca", "casa bianca", "weisses haus",
               # v0.28 (run 2) : « la ville », « les martyrs », « colons » (persan), prénom Vladimir
               "المدينة", "مدينة", "مدن", "الشهداء", "شهداء", "شهرک", "владимир", "владимира"}


_APOS = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bb": "'", "\u02bc": "'", "`": "'", "\u00b4": "'"})


def norm(text):
    """Minuscules, sans accents ni signes diacritiques, apostrophes typographiques ramenées à « ' » (v0.25 : « coup d’État »
    comme « coup d'État », ouzbek « o‘g‘irlash »)."""
    text = unicodedata.normalize("NFKD", (text or "").translate(_APOS))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text.lower()).strip()


# Écritures sans espace entre les mots (thaï, chinois, birman) ou à préfixes collés (éthiopien) :
# recherche en sous-chaîne. Hébreu et écriture arabe : préfixes courants autorisés (ה/ב/ו/ל…, و/ب/ال…).
_NOSPACE = re.compile(r"[\u0E00-\u0E7F\u3400-\u9FFF\uF900-\uFAFF\u1000-\u109F\u1200-\u139F\u3040-\u30FF\uAC00-\uD7AF\u1780-\u17FF]")
_HEBREW = re.compile(r"[\u0590-\u05FF]")
_ARABIC = re.compile(r"[\u0600-\u06FF]")


def _alt(p):
    if _NOSPACE.search(p):
        return re.escape(p)
    pre = r"(?<!\w)"
    if _HEBREW.search(p):
        pre += "(?:[הבולמשכ]{1,2})?"
    elif _ARABIC.search(p):
        pre += "(?:[وفبل])?(?:ال|لل)?"
    exact = p.endswith("$")  # « proces$ » : mot entier (sinon racine : « proces » trouverait « processus »)
    p = p.rstrip("$")
    return pre + re.escape(p) + (r"(?!\w)" if exact or len(p) <= 4 else "")


def _word_re(words):
    """Racines longues : début de mot (« manifest » → manifestation). Mots courts : mot entier
    (« coup » ne doit pas trouver « coupure »). Voir _alt pour les écritures non latines."""
    parts = sorted({norm(w).strip() for w in words if norm(w).strip()}, key=len, reverse=True)
    return re.compile("|".join(_alt(p) for p in parts), re.I)


# Variantes des racines courtes (≤ 4 lettres = mot entier) : « gunm » ne trouvait pas « gunmen ».
for _c, _ws in {"attack": ["gunmen", "gunman", "gunned down", "shot dead", "abduct", "tue par balle", "tues par balle",
                           "tuee par balle", "abattu", "abattus", "narchomicide", "ataku", "ataki", "enlevent", "enleves",
                           "enlevees", "rapt",
                           # v0.186 : groupes armés du Nigeria et d'Haïti ; « bandits » seul reste ambigu (équipes de
                           # sport, films) et ne compte qu'avec un verbe d'attaque ou « armed »
                           "bandits kill", "bandits killed", "bandits attack", "bandits attacked", "bandits abduct",
                           "bandits abducted", "bandits kidnap", "bandits kidnapped", "bandits raid", "bandits invade",
                           "bandits storm", "armed bandits", "suspected bandits", "gangs armes", "gang armes",
                           "gangs lourdement armes", "bandits armes",
                           # v0.187 : Mexique (« Balacera en Juárez deja tres muertos », « Secuestran a 10 personas ») ;
                           # Bangladesh (lynchages, incendies volontaires des hartals) ; bengali : par balles, blessé par
                           # balle, lynchage, battu ou tailladé à mort, coups de couteau, incendie volontaire
                           "balacera", "balaceras", "balean a", "ejecutan a", "asesinan a", "secuestran a",
                           "privan de la libertad",
                           "beaten to death", "beat to death", "hacked to death", "mob beats", "mob beat", "mob lynch",
                           "set on fire", "set ablaze", "set fire to",
                           "গুলিতে", "গুলিবিদ্ধ", "গণপিটুনি", "পিটিয়ে হত্যা", "কুপিয়ে হত্যা", "ছুরিকাঘাত", "অগ্নিসংযোগ",
                           # v0.188 : Soudan du Sud (razzias de bétail, « Armed youth attack Tonj ») et Tchad
                           "cattle raid", "cattle raids", "cattle raiders", "cattle raiding", "cattle rustlers",
                           "cattle rustling", "armed youth", "armed youths", "vol de betail", "voleurs de betail",
                           # v0.189 : Équateur et Salvador (massacres en prison, « Atentado con explosivos contra un
                           # puente », extorsion : « Extorsionadores queman bus », « Banda criminal secuestra a… »)
                           "masacre carcelaria", "masacres carcelarias", "reos asesinados", "reos muertos",
                           "atentado con explosivos", "atentado explosivo", "explosivos detonados",
                           "queman bus", "queman un bus", "incendian bus", "incendian un bus", "secuestra a",
                           "secuestraron a",
                           # v0.190 : Ouganda (razzias des guerriers karimojong) ; Indonésie (« KKB tembak mati dua
                           # prajurit », « Ledakan bom di Makassar ») ; swahili (« wauawa katika shambulio »)
                           "karimojong warriors", "karamojong warriors", "armed karimojong", "tembak mati",
                           "ditembak mati", "penyerangan", "pembacokan", "dibacok", "ledakan bom", "bom rakitan",
                           # v0.191 : Bolivie (« Emboscada a policías en el Chapare », prises de terres armées :
                           # « Avasalladores armados toman predio ») ; Sri Lanka (« Shooting incident in Ambalangoda »,
                           # tamoul : attaques au sabre de Jaffna « வாள்வெட்டு », « துப்பாக்கிச் சூட்டில் »)
                           # « emboscada » / « ambush » seuls sont trop ambigus (sport, politique, cinéma) : formes ciblées
                           "emboscada a policias", "emboscada a militares", "emboscada a soldados", "emboscada a efectivos",
                           "emboscada contra", "emboscan a", "emboscaron a", "en una emboscada", "ambush on",
                           "ambushed by", "ambush kills", "ambush kill", "killed in ambush", "killed in an ambush",
                           "police ambushed", "soldiers ambushed", "officers ambushed", "avasallamiento armado",
                           # v0.222 : Sud de la Thaïlande (paramilitaires et volontaires de défense pris en embuscade)
                           "rangers ambushed", "ranger ambushed", "volunteers ambushed", "patrol ambushed",
                           "avasallamiento violento", "avasalladores armados", "shooting incident", "shooting incidents",
                           "வாள்வெட்டு", "வாள் வெட்டு", "துப்பாக்கிச் சூட்டில்", "துப்பாக்கிச்சூட்டில்", "துப்பாக்கிச்சூடு",
                           # v0.214 : Nicaragua (attaques des « colonos armados » contre les communautés miskitos et
                           # mayangnas de Bosawás) ; tueries multiples en espagnol (« Matan a dos campesinos en Jinotega ») :
                           # un seul mort (« Asesinan a mujer ») reste un fait divers : le bilan est lu par _ES_KILL_RE
                           "colonos armados", "colonos invasores atacan", "matan a", "mataron a", "asesinan a",
                           "asesinaron a", "ejecutan a", "ejecutaron a", "acribillan a", "acribillaron a",
                           # v0.217 : Mauritanie et Sahel (« des orpailleurs tués par des hommes armés ») ; somali
                           # (« lagu dilay » : tué, « la toogtay » : abattu, « miino » : mine)
                           "hommes armes", "individus armes", "lagu dilay", "la dilay", "la toogtay", "miino",
                           # v0.218 : Bénin, Togo, Côte d'Ivoire (« Des coupeurs de route tuent deux commerçants sur l'axe
                           # Kandi-Banikoara ») : brigands des grands axes du nord, l'acte est vérifié par acte.py
                           "coupeurs de route",
                           # v0.219 : Ghana (« Armed robbers kill bus driver on Kintampo highway ») ; « robbers » seul
                           # reste au crime, et l'acte (tuer, attaquer, tirer) est vérifié par acte.py
                           "armed robbers",
                           # v0.220 : Madagascar (bandits voleurs de zébus : « Un mort et cinq blessés dans une attaque des
                           # dahalo », « Deux dahalo tués lors d'un accrochage avec les gendarmes ») ; Burundi (ligue des
                           # jeunes du parti au pouvoir : « Des Imbonerakure attaquent des habitants ») ; un procès ou un
                           # rassemblement reste hors carte, et l'acte est vérifié par acte.py
                           "dahalo", "imbonerakure",
                           # v0.221 : Brésil (« Facção criminosa ataca ônibus em Natal », « Chacina em Fortaleza : seis
                           # pessoas são mortas a tiros », « Operação policial no Complexo da Maré deixa oito mortos ») ;
                           # Angola (« Marginais assassinam três pessoas no Cazenga ») ; Afrique du Sud (attaques de
                           # fourgons blindés : « Cash-in-transit heist: guards shot dead ») ; un seul mort reste un fait
                           # divers, et l'acte est vérifié par acte.py
                           "faccao criminosa", "faccoes criminosas", "chacina", "chacinas", "mortos a tiros",
                           "mortas a tiros", "assassinam", "assassinaram", "operacao policial deixa",
                           "operacao policial termina com", "megaoperacao", "cash-in-transit", "cit heist", "cit robbery"],
                # v0.188 : Soudan du Sud (« SSPDF, SPLA-IO clash in Upper Nile » : « clash » seul reste trop ambigu),
                # Tchad (« Conflit agriculteurs-éleveurs : 12 morts »)
                "armed_conflict": ["spla-io", "splm-io", "sspdf", "white army", "nas fighters", "nas forces",
                                   "national salvation front", "conflit agriculteurs-eleveurs",
                                   "affrontements agriculteurs-eleveurs", "conflit intercommunautaire",
                                   "conflits intercommunautaires", "intercommunal violence", "communal violence",
                                   # v0.190 : Indonésie (échanges de tirs en Papouasie, heurts entre villages)
                                   "kontak tembak", "baku tembak", "bentrok antarwarga", "perang suku",
                                   # v0.215 : Sahara occidental (« Des projectiles tirés sur Smara », « سقوط قذائف على
                                   # السمارة ») ; « projectiles » seul reste écarté (supporters, manifestations)
                                   "projectiles tires sur", "tirs de projectiles", "projectiles tombent",
                                   "projectiles sont tombes", "projectiles ont touche", "سقوط قذائف", "قذائف على",
                                   # v0.216 : Irak, Jordanie, Liban (« Tribal clash in Basra leaves three dead », « نزاع
                                   # عشائري في البصرة يخلف قتيلين », « Mortar shells hit village in Saladin », « مسيرة
                                   # إسرائيلية تستهدف دراجة نارية », heurts armés avec les contrebandiers à la frontière
                                   # syrienne) ; sans mort ni fait de combat, un « نزاع عشائري » réglé reste hors carte
                                   "tribal clash", "tribal clashes", "tribal fighting", "tribal conflict", "tribal feud",
                                   "tribal dispute", "clan clashes", "نزاع عشائري", "نزاعات عشائرية", "اشتباك عشائري",
                                   "اشتباكات عشائرية", "mortar shell", "mortar shells", "mortar rounds",
                                   "قذائف هاون", "قذيفة هاون", "طائرة مسيرة", "مسيرة اسرائيلية", "غارة بمسيرة",
                                   "clash with smugglers", "clashes with smugglers", "armed smugglers",
                                   "smugglers killed", "smugglers were killed",
                                   # v0.217 : Syrie, Somalie, Mauritanie (« Landmine explosion kills shepherd in Hama »,
                                   # « Explosion of unexploded ordnance kills three in Idlib », « انفجار لغم من مخلفات
                                   # الحرب », « Bedouin clans and Druze factions clash in Suwayda », « Sectarian killings
                                   # in Homs », « Clan militias clash in Galmudug ») ; le déminage reste du bruit
                                   # (NOISE_WORDS) et un traité sur les mines, sans mort ni fait de combat, reste hors carte
                                   "landmine", "landmines", "land mine", "unexploded ordnance", "unexploded bomb",
                                   "remnants of war", "war remnants", "explosive remnants", "mine antipersonnel",
                                   "engin non explose", "engins non exploses", "restes explosifs", "مخلفات الحرب",
                                   "مخلفات حرب", "sectarian killing", "sectarian killings", "sectarian violence",
                                   "sectarian clashes", "sectarian attack", "clans clash", "bedouin clans",
                                   "bedouin tribes", "bedouin fighters", "druze fighters", "druze gunmen",
                                   "clan militia", "clan militias", "clan fighting", "armed factions",
                                   # v0.218 : nord du Bénin et du Togo, parcs W et Pendjari (« Des soldats sautent sur une
                                   # mine artisanale à Tanguiéta », « Un véhicule saute sur une mine ») ; « mine
                                   # artisanale » seule est aussi un site d'orpaillage : non retenue
                                   "saute sur une mine", "saute sur un engin", "sautent sur une mine",
                                   "sautent sur un engin", "sauter sur une mine",
                                   # v0.219 : Ghana (conflits de chefferie : « Chieftaincy clash in Nkwanta leaves four
                                   # dead », conflit de Bawku), Guinée (« Conflit domanial à Kouroussa : deux morts »),
                                   # Casamance (« Accrochage entre l'armée et le MFDC », rebelles du MFDC) ; « accrochage »
                                   # seul est aussi un accident de voiture ou une passe d'armes verbale : non retenu
                                   "chieftaincy clash", "chieftaincy clashes", "chieftaincy conflict",
                                   "chieftaincy violence", "bawku conflict", "bawku violence", "conflit domanial",
                                   "conflits domaniaux", "affrontements intercommunautaires", "rebelles du mfdc",
                                   "combattants du mfdc", "elements du mfdc", "accrochage entre l'armee",
                                   "accrochages entre l'armee", "accrochage avec le mfdc", "accrochage avec des rebelles",
                                   # v0.223 : Papouasie-Nouvelle-Guinée (« Tribal fight in Enga leaves 12 dead », « Tribal
                                   # warfare claims 20 lives in Hela ») ; Arabie saoudite (« Houthi drone intercepted over
                                   # Jazan », « اعتراض صاروخ باليستي أطلق باتجاه جازان » était rangé en manifestation :
                                   # « اعتراض » seul veut aussi dire objection ou protestation)
                                   "tribal fight", "tribal fights", "tribal warfare", "tribal war", "tribal wars",
                                   "tribal violence", "tribal killings", "drone intercepted", "drones intercepted",
                                   "intercepted drone", "intercepted drones", "intercepted a drone", "اعتراض صاروخ",
                                   "اعتراض صواريخ", "اعتراض مسيرة", "اعتراض مسيرات", "اعتراض طائرة مسيرة",
                                   "اعتراض طائرات مسيرة", "اعتراض وتدمير"],
                # v0.189 : mutineries de prison en espagnol (« Amotinamiento en la cárcel de Turi » ; « motín » seul reste
                # ambigu : « motín en el vestuario ») ; blocages de routes des grèves nationales
                "unrest": ["riots", "rioting", "rioters", "motin carcelario", "motines carcelarios", "motin en la carcel",
                           "motin en carcel", "motin en la penitenciaria", "motin en el centro penitenciario",
                           "amotinamiento", "reos amotinados", "presos amotinados",
                           "bloquean vias", "bloquea vias", "bloqueos de vias",
                           # v0.191 : Bolivie (heurts avec la police, « cachorros de dinamita » des mineurs en marche)
                           "se enfrentan con policias", "se enfrentan a policias", "se enfrentan con la policia",
                           "se enfrentan a la policia", "cachorros de dinamita",
                           # v0.221 : Afrique du Sud (« Xenophobic violence: foreign-owned shops looted in Durban »)
                           "xenophobic violence", "xenophobic attacks", "xenophobic attack"], "cyber": ["hacked", "hackers", "hacking"],
                "crime": ["gangs", "mordes", "raububerfall",
                          # v0.187 : Mexique, découvertes de corps (« Hallan fosa clandestina con 15 cuerpos »)
                          "fosa clandestina", "fosas clandestinas", "crematorio clandestino", "cuerpos desmembrados"],
                # v0.216 : Jordanie (« سيول جارفة في البتراء ») ; « سيول » seul trouverait « سيولة » (liquidités)
                "flood": ["crues", "سيول جارفة", "السيول الجارفة", "سيول جارفه",
                          # v0.218 : Abidjan, Cotonou, Lomé (« Pluies diluviennes à Abidjan : 5 morts »)
                          "pluies diluviennes", "pluie diluvienne", "pluies torrentielles", "pluie torrentielle",
                          # v0.220 : Rwanda, Burundi (« Heavy rains kill 14 in Western Province » passait à travers) ;
                          # « heavy rain » seule reste une prévision ou une gêne
                          "heavy rains kill", "heavy rain kills", "heavy rains killed", "heavy rain killed",
                          "torrential rains", "torrential rain",
                          # v0.221 : Brésil et Angola (« Chuvas deixam 12 mortos em Pernambuco », « Temporal deixa cinco
                          # mortos », « Enchente atinge 20 municípios ; 3 mortos ») ; « heavy rains leave 12 dead » ;
                          # « chuvas » seules restent hors carte (prévisions), le bilan est exigé par is_event
                          "chuvas deixam", "chuva deixa", "chuvas provocam", "chuva provoca", "chuvas matam",
                          "chuva mata", "temporal deixa", "temporais deixam", "alagamentos deixam",
                          # « enchente » seule trouverait « enchente de turistas » (affluence) : formes avec verbe ou lieu
                          "enchente atinge", "enchentes atingem", "enchente deixa", "enchentes deixam", "enchente mata",
                          "enchentes matam", "enchente no", "enchente na", "enchente em", "enchentes no", "enchentes na",
                          "enchentes em",
                          "heavy rains leave", "heavy rain leaves"], "diplomatic": ["wahlen"],
                # v0.186 : Nigeria (« ISWAP fighters overrun military base ») ; Pakistan (« Fitna al-Khawarij »,
                # nom officiel du TTP depuis 2024)
                "terrorism": ["iswap", "islamic state west africa", "fitna al-khawarij", "khawarij"],
                # v0.219 : Sénégal, Guinée (« Fièvre de la vallée du Rift : 5 décès à Saint-Louis », fièvre jaune,
                # fièvres hémorragiques) ; « fièvre » seule reste hors carte (fièvre acheteuse, fièvre électorale)
                "health": ["rift valley fever", "fievre de la vallee du rift", "fievre jaune", "fievre hemorragique",
                           "fievres hemorragiques", "hemorrhagic fever", "haemorrhagic fever",
                           # v0.223 : Arabie saoudite (« MERS case reported in Riyadh ») ; « mers » seul est le pluriel
                           # français de « mer » : formes longues seulement
                           "mers-cov", "mers case", "mers cases", "mers infection", "mers infections",
                           "mers coronavirus", "متلازمة الشرق الأوسط التنفسية", "كورونا ميرس", "فيروس ميرس"],
                "wildfire": ["feux de foret", "incendie de vegetation", "incendies de foret", "feu de broussailles",
                             "brush fire",
                             # v0.220 : Madagascar (« Feux de brousse : 500 hectares ravagés à Ihorombe »)
                             "feux de brousse", "feu de brousse"]}.items():
    CATEGORY_WORDS[_c] = CATEGORY_WORDS[_c] + _ws
_CAT_RE = {c: _word_re(ws) for c, ws in CATEGORY_WORDS.items()}
_ESC_RE = _word_re(ESCALATE)
_ECO_RE = _word_re(ECONOMY_WORDS)


# Titres qui contiennent un mot-clé mais ne décrivent pas un incident réel (exercices, sport, culture…)
NOISE_WORDS = ["drill", "exercise", "exercice", "simulacro", "simulation", "tatbikat", "учени", "учебн", "übung",
               "esercitazione", "song", "chanson", "cancion", "album", "concert", "film", "movie", "series",
               "football", "soccer", "match ", "stadium", "stade", "estadio", "maracana", "league", "ligue",
               "anniversary", "anniversaire", "aniversario", "commemorat", "commémor", "hornet", "frelon", "wasp",
               "help desk", "helpdesk", "recipe", "horoscope", "museum", "musée", "exhibition", "exposition",
               "video game", "jeu vidéo", "acquit", "acquitte", "absuelto", "years ago", "il y a 10 ans",
               "biopic", "novel", "roman$", "podcast", "quiz", "bombay", "shooting stars", "npfl", "striker", "buteur",
               "goleador", "delantero", "attaquant", "offensive line", "theatre", "theater", "photo shoot", "shooting photo",
               "videoclip", "trailer", "bande-annonce", "attack on titan", "panic attack", "crise de panique",
               "heart attack", "crise cardiaque", "infarto", "herzinfarkt",
               "rinde protesta", "toma protesta", "tomo protesta", "manifestation culturelle", "manifestation sportive",
               "cinema", "journee mondiale", "memorializ", "fact check", "fact-check", "no muestra", "ne montre pas",
               "fausse video", "fake video", "punk", "runs riot", "octobre rose", "cf$", "fc$", "futbol", "partido de futbol",
               "debate", "pape", "pope", "papa leon", "offensive diplomatique", "diplomatic offensive", "charm offensive",
               "offensive de charme", "long combat", "combat pour", "combat contre", "fight against", "lucha contra",
               "analyst reveals", "opinion", "[opinia]", "editorial", "tribune libre", "interview", "entretien avec",
               "player ratings", "ratings", "debut", "debutto", "derby", "tournoi", "torneo", "tournament", "championship",
               "championnat", "asian games", "olympi", "medal", "medaille d'or", "documentary", "documentaire",
               "audience award", "explosive ordnance", "munitions cleared", "deminage", "demining",
               "weerar af", "weerar siyaasadeed", "weeraro afka",   # v0.217 : somali, attaque verbale ou politique
               # v0.23 : sport, spectacle, faux sens (« enlèvent les vélos », « coup d'envoi »)
               "rugby", "basket", "nba", "tennis", "cricket", "golf", "handball", "volley", "cyclisme", "boxe", "boxing",
               "mma", "ufc", "lutte traditionnelle", "wrestling", "gala", "reality", "supervivientes", "festejos",
               "moros y cristianos", "carnaval", "desfile", "defile de mode", "fashion", "semi-marathon", "marathon",
               "course a pied", "aventurier", "stock exchange", "bourse", "verpflichtung", "fichaje", "mercato",
               "enlevent les", "enlever les", "enleve les", "crematorium", "crematorio", "coup d'envoi", "pelea",
               "rina", "rixe", "bagarre", "brawl", "scuffle", "alumnas", "hostel", "stages own", "own kidnapping",
               "simular", "left willingly", "playero", "motochorro", "habitante de calle", "centro de estetica",
               "siniestro", "picadas", "fiestas patronales", "training flight",
               "vol d'entrainement", "vuelo de entrenamiento", "risco de protesto", "protesto de", "zebrastreifen",
               "candidates", "candidats", "candidatos", "رزمایش", "مانور"]
NOISE_WORDS += langs.words("noise")
_NOISE_RE = _word_re(NOISE_WORDS)

# Pas un incident pour une organisation ou un voyageur : procédure judiciaire (mise en examen, procès,
# condamnation…), sauf si le titre signale une mobilisation en cours (manifestation, émeute, blocage).
JUDICIAL_WORDS = ["mis en examen", "mise en examen", "mis en cause", "proces$", "condamne", "condamnation", "jugement", "juge ",
                  "juges", "tribunal", "cour d'assises", "assises", "garde a vue", "verdict", "requisitoire", "requis",
                  "peine de", "prison ferme", "detention provisoire", "inculpe", "comparution", "comparait", "audience",
                  "relaxe", "plainte", "enquete ouverte", "ouvre une enquete", "parquet", "sentenced", "sentence",
                  "trial", "convicted", "conviction", "charged with", "indicted", "pleads guilty", "pleaded", "jury",
                  "court hears", "in court", "appeal court", "juicio", "condenado", "condena", "sentencia", "imputado",
                  "processo", "condannato", "condenado", "julgamento", "prozess", "verurteilt", "angeklagt", "vonnis",
                  "wyrok", "sad skazal", "mahkum", "hapis cezasi", "приговор", "осужден", "суд ", "حكم", "محاكمة",
                  "משפט", "נגזר", "vonis", "sidang", "divonis", "判决", "判處", "審判", "دادگاه", "حکم", "سپریم کورٹ", "سزا یافتہ", "suma otro proceso", "proceso por"]
JUDICIAL_WORDS += langs.words("judicial")
_JUDICIAL_RE = _word_re(JUDICIAL_WORDS)
_MOBILISATION_RE = _word_re(CATEGORY_WORDS["unrest"] + ["marcha", "marchas", "marche blanche", "affrontements avec",
                                                          "enfrentamientos con", "clashes with"])
# Fait divers : violence privée ou familiale, drame individuel. Aucun impact pour une organisation.
PRIVATE_WORDS = ["sa compagne", "son compagnon", "son epouse", "sa femme", "son mari", "son ex", "sa fille", "son fils",
                 "sa mere", "son pere", "ses enfants", "son bebe", "son voisin", "sa voisine", "conjugal", "conjugale",
                 "feminicide", "infanticide", "parricide", "violences intrafamiliales", "drame familial", "familial",
                 "septuagenaire", "octogenaire", "nonagenaire", "sexagenaire", "quinquagenaire", "quadragenaire",
                 "retraite ", "adolescent", "collegien", "lyceenne", "lyceen", "ecolier", "enfant de", "bebe", "a coups de",
                 "his wife", "her husband", "his girlfriend", "her boyfriend", "ex-wife", "ex-husband", "girlfriend",
                 "boyfriend", "domestic", "his mother", "his father", "her mother", "neighbour", "neighbor", "toddler",
                 "teenager", "teen ", "pensioner", "su esposa", "su pareja", "su marido", "feminicidio", "violencia de genero",
                 "sua mulher", "companheira", "moglie", "compagna", "ehefrau", "freundin", "partnerin", "femizid",
                 "suicide", "suicid", "se suicide", "overdose", "noyade", "drowned", "noye", "family members",
                 "membres d'une meme famille", "miembros de una familia", "familiares"]
_PRIVATE_RE = _word_re(PRIVATE_WORDS)
# « suicide » désigne ici un mode opératoire terroriste, pas un drame privé (corrigé lors de l'audit v0.17)
_SUICIDE_ATTACK_RE = re.compile(r"suicide[ -]?(bomb\w*|attack\w*|car|truck|vest|drone|blast|explosion)|(attentat|attaque)s?[ -]suicide|kamikaze|bombe humaine")
# Criminalité retenue seulement si elle relève de l'ordre public ou menace des entreprises et des voyageurs.
PUBLIC_CRIME_WORDS = ["cartel", "gang", "narco", "trafic", "traffick", "mafia", "reglement de comptes", "reglements de comptes",
                      "fusillade", "shooting", "tiroteo", "sparatoria", "braquage", "attaque a main armee", "armed robbery",
                      "robo a mano armada", "car-jacking", "carjacking", "home-jacking", "extorsion", "extortion", "racket",
                      "piraterie", "piracy", "pirates", "enlevement", "kidnap", "secuestro", "rapt", "rancon", "ransom",
                      "pillage", "looting", "saqueo", "bandit", "banditisme", "hold-up", "narcotrafico", "sicario",
                      "coupeurs de route", "embuscade", "ambush", "crime organise", "organized crime", "criminal group",
                      "gangs", "viv ansanm", "gran grif",   # v0.186 : « gang » est un mot court (mot entier seulement)
                      # v0.189 : Équateur et Salvador
                      "los lobos", "los choneros", "banda criminal", "bandas criminales", "extorsionadores", "vacunadores",
                      # v0.187 : charniers et crématoires des cartels mexicains
                      "fosa clandestina", "fosas clandestinas", "crematorio clandestino", "cuerpos desmembrados"]
_PUBLIC_CRIME_RE = _word_re(PUBLIC_CRIME_WORDS)
