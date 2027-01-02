"""Analyse légère des titres de presse, sans IA : thème, catégorie, gravité et lieu.

- Catégorie et gravité : dictionnaires de mots-clés en 21 langues (en, fr, es, pt, de, it, nl, pl, tr, ru, uk, ar,
  he, id, th, zh, fa, ur, bn, am, so).
- Lieu : pays cité (noms anglais/français) puis ville de ce pays (GeoNames, villes > 15 000 hab.,
  noms dans toutes les langues). Le dictionnaire GeoNames (licence CC BY 4.0) est téléchargé
  automatiquement une seule fois dans data/geonames/.

C'est volontairement prudent : en cas de doute, l'article reste dans le « Fil » sans être placé
sur la carte. L'étape IA prendra le relais pour le classement fin et le résumé en anglais.
"""
import io
import json
import re
import unicodedata
import zipfile

from . import http, langs, lieu
from .config import ROOT

GEONAMES_URL = "https://download.geonames.org/export/dump/cities15000.zip"
GEONAMES_DIR = ROOT / "data" / "geonames"
GEONAMES_FINE_URL = "https://download.geonames.org/export/dump/cities500.zip"   # v0.195 : localités de plus de 500 habitants
FINE_HOMONYM_KM = 40    # deux localités du même nom plus éloignées que cela : on ne choisit pas au hasard
FINE_REGION_KM = 350    # une localité trop loin de la province citée n'est pas la bonne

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


# ------------------------------------------------------------------ géographie
class Gazetteer:
    def __init__(self, countries, log=print, min_pop=15000):
        self.countries = countries
        self.log = log
        self.by_country = {}       # iso2 → {nom normalisé: (nom, lat, lon, population, capitale?)}
        self.country_names = []    # (regex, iso2)
        self.ready = False
        self.fine = None           # petites localités, chargées au premier besoin (v0.195)
        self.min_pop = min_pop
        self.big = {}              # grandes villes (> 1 M hab.) : nom → (ville, iso2)
        self.big_ambiguous = set()
        self.nospace = {}          # iso2 → [(nom en thaï/chinois/birman…, entrée)] : recherche en sous-chaîne
        self.nospace_countries = []  # (nom de pays en chinois, japonais, thaï…, iso2) : recherche en sous-chaîne (v0.28)

    def load(self):
        if self.ready:
            return self
        path = GEONAMES_DIR / "cities15000.txt"
        if not path.exists():
            GEONAMES_DIR.mkdir(parents=True, exist_ok=True)
            self.log("  Téléchargement du dictionnaire de villes GeoNames (une seule fois, ~3 Mo)…")
            raw = http.get(GEONAMES_URL, timeout=120).content
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                path.write_bytes(z.read("cities15000.txt"))
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                f = line.rstrip("\n").split("\t")
                if len(f) < 15:
                    continue
                try:
                    pop = int(f[14] or 0)
                except ValueError:
                    pop = 0
                if pop < self.min_pop:
                    continue
                iso, lat, lon, code = f[8], float(f[4]), float(f[5]), f[7]
                entry = (f[1], lat, lon, pop, code == "PPLC")
                names = {f[1], f[2]} | {a for a in f[3].split(",") if a}
                d = self.by_country.setdefault(iso, {})
                for n in names:
                    k = norm(n)
                    if _NOSPACE.search(k):
                        # chinois, thaï… : un nom de 2 caractères est trop ambigu (« 河西 » dans « 约旦河西岸 », la
                        # Cisjordanie, donnait Genhe en Mongolie-Intérieure) sauf pour les très grandes villes (v0.28)
                        if (len(k) >= 3 and pop >= 50000) or (len(k) >= 2 and pop >= 1000000):
                            self.nospace.setdefault(iso, []).append((k, entry))
                        continue
                    if len(k) < 4 or k.isdigit() or k in STOP_PLACES or len(k.split()) > 4:
                        continue
                    if len(k) <= 3 and pop < 50000:
                        continue
                    if k not in d or d[k][3] < pop:
                        d[k] = entry
                    if pop >= 1000000:
                        prev = self.big.get(k)
                        if prev and prev[1] != iso:
                            self.big_ambiguous.add(k)
                        elif not prev or prev[0][3] < pop:
                            self.big[k] = (entry, iso)
        own = {}   # v0.224 : nom propre d'une ville (pas une variante) → pays ; « Puno » (Pérou) n'est pas une variante de Pune
        for iso, d in self.by_country.items():
            for k, e in d.items():
                if e[3] >= 50000 and norm(e[0]) == k:
                    own.setdefault(k, set()).add(iso)
        for iso, d in self.by_country.items():   # une variante qui est le vrai nom d'une ville étrangère ne compte pas
            for k in [k for k, e in d.items() if norm(e[0]) != k and own.get(k, {iso}) - {iso} and iso not in own[k]]:
                del d[k]
        for k, (e, iso) in self.big.items():
            if norm(e[0]) != k and own.get(k, {iso}) - {iso}:
                self.big_ambiguous.add(k)
        self.big_entries = {k: v[0] for k, v in self.big.items() if k not in self.big_ambiguous}
        self.big_iso = {v[0][0]: v[1] for k, v in self.big.items() if k not in self.big_ambiguous}
        names = {}
        for item in self.countries.items:
            for n in {item["name_en"], item["name_fr"]}:
                k = norm(n or "")
                if len(k) > 3 and k not in AMBIGUOUS_COUNTRY_NAMES:
                    names[k] = item["iso2"]
        names.update(_extra_country_aliases())
        for alias, iso in SCRIPT_COUNTRY_ALIASES.items():
            k = norm(alias)
            if _NOSPACE.search(k):
                self.nospace_countries.append((k, iso))
            else:   # arabe, persan, hébreu, cyrillique, devanagari : mot entier (« إسرائيلية » n'est pas « إسرائيل »)
                names[k] = iso
        for k, iso in _cldr_country_names().items():   # 28 langues (v0.28 : « França », « Ucrânia », « Arnavutluk »)
            names.setdefault(k, iso)
        self.country_index = names
        self.country_max_words = max(len(k.split()) for k in names)
        self.ready = True
        return self

    def country_mentions(self, title):
        """Pays cités dans le titre, dans l'ordre : [(position, iso2, acteur ?, entre guillemets ?)] (v0.28)."""
        t = strip_media(norm(title))
        quoted = [m.span() for m in _QUOTED_RE.finditer(t)]
        found = []
        # v0.224 : apostrophes et tirets de bord retirés (« del Libano' »), États américains écrits en minuscules écartés
        toks = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"\w(?:[\w'’-]*\w)?", t)]
        low = lieu.minuscules(re.findall(r"[\w-]+", strip_media(title)), re.findall(r"[\w-]+", t))
        idx = self.country_index
        for i in range(len(toks)):
            for n in range(min(self.country_max_words, len(toks) - i), 0, -1):
                key = " ".join(x[2] for x in toks[i:i + n])
                iso = idx.get(key)
                if not iso and n == 1:
                    for strip in _script_prefix_variants(key):
                        iso = idx.get(strip)
                        if iso:
                            break
                if iso and not (key in low and key in US_STATES):   # « Caxemira indiana », mais « la ciudad argentina »
                    found.append((toks[i][0], toks[i + n - 1][1], iso))
                    break
        for k, iso in self.nospace_countries:
            i = t.find(k)
            while i >= 0:
                found.append((i, i + len(k), iso))
                i = t.find(k, i + len(k))
        found.sort(key=lambda x: (x[0], -x[1]))
        out = []
        for start, end, iso in found:
            if out and start < out[-1][4]:
                continue   # « soudan du sud » contient « soudan »
            after = t[end:end + 40]
            actor = bool(_ACTOR_AFTER_RE.match(after)) or (bool(_NOSPACE.search(t[start:end])) and
                                                           any(after.startswith(x) for x in CJK_ACTOR_SUFFIX))
            inq = any(a <= start < b for a, b in quoted)
            out.append((start, iso, actor, inq, end))
        return [x[:4] for x in out]

    def find_country(self, title, with_actor=False):
        """Pays où se passe le fait : premier pays cité hors guillemets qui n'est pas l'auteur d'une frappe
        (« Russia hits central Kyiv » : la Russie est l'acteur), sinon le premier cité."""
        ms = self.country_mentions(title)
        if not ms:
            return (None, False, -1) if with_actor else None
        outside = [m for m in ms if not m[3]] or ms
        place = [m for m in outside if not m[2]]
        best = place[0] if place else outside[0]
        target = lieu.victime(strip_media(norm(title)), ms)   # v0.224 : « ataque de Rusia contra Ucrania »
        if target:
            best = next(m for m in ms if m[1] == target)
        return (best[1], best[2], best[0]) if with_actor else best[1]

    def find_city(self, title, iso, allow_capital_bare=False, lang=""):
        """Ville du pays citée dans le titre (la plus peuplée si plusieurs)."""
        d = self.by_country.get(iso)
        if not d:
            return None
        title = strip_media(title)
        hit = self._match(title, d, allow_capital_bare, lang in PREP_LANGS)
        if hit or not _NOSPACE.search(title):
            return hit
        t = norm(title)  # titres en thaï, chinois… : nom de ville cherché dans le texte (le plus long, puis le plus peuplé)
        found = [(len(k), e[3], e) for k, e in self.nospace.get(iso, []) if k in t]
        if not found:
            return None
        e = max(found)[2]
        return {"place": e[0], "lat": e[1], "lon": e[2], "capital": e[4], "pop": e[3]}

    def geocode(self, place, iso):
        """Coordonnées d'un lieu nommé (par l'IA) dans un pays donné."""
        d = self.by_country.get(iso) or {}
        hit = d.get(norm(place)) or next((v for k, v in d.items() if k.startswith(norm(place) + " ")), None)
        return {"place": hit[0], "lat": hit[1], "lon": hit[2]} if hit else None

    def _load_fine(self):
        """Petites localités (GeoNames, plus de 500 habitants), seulement pour un lieu nommé par l'IA dans un pays connu
        (v0.195) : dans un titre, ces noms seraient trop souvent des mots courants ou des patronymes."""
        if self.fine is not None:
            return self.fine
        self.fine = {}
        path = GEONAMES_DIR / "localites500.tsv"
        try:
            if not path.exists():
                GEONAMES_DIR.mkdir(parents=True, exist_ok=True)
                self.log("  Téléchargement des petites localités GeoNames (une seule fois, ~12 Mo)…")
                raw = http.get(GEONAMES_FINE_URL, timeout=180).content
                with zipfile.ZipFile(io.BytesIO(raw)) as z, z.open("cities500.txt") as fh:
                    rows = []
                    for line in io.TextIOWrapper(fh, encoding="utf-8"):
                        f = line.rstrip("\n").split("\t")
                        if len(f) < 15:
                            continue
                        alts = {norm(a) for a in [f[1], f[2], *f[3].split(",")] if a and not _NOSPACE.search(a)}
                        alts = sorted(k for k in alts if len(k) >= 4 and not k.isdigit() and k not in STOP_PLACES and len(k.split()) <= 4)
                        if alts:
                            rows.append("\t".join([f[8], f[1], f[4], f[5], "|".join(alts)]))
                tmp = path.with_suffix(".tmp")
                tmp.write_text("\n".join(rows), encoding="utf-8")
                tmp.replace(path)
            with open(path, encoding="utf-8") as fh:   # lignes gardées par pays, index bâti pour les seuls pays demandés
                for line in fh:
                    self.fine.setdefault(line[:2], []).append(line)
        except Exception as exc:   # hors ligne, fichier abîmé : la province ou le pays suffisent, réessayé au passage suivant
            self.log(f"  Petites localités indisponibles ({type(exc).__name__})")
        return self.fine

    def geocode_fine(self, place, iso, near=None):
        """Petite localité nommée par l'IA. Plusieurs homonymes éloignés : on garde celle de la province citée (`near`),
        sinon aucune."""
        from .geo import haversine_km
        rows = self._load_fine().get(iso) or []
        if isinstance(rows, list):   # premier appel pour ce pays : lignes → {nom normalisé: [localités]}
            idx = {}
            for line in rows:
                _, name, lat, lon, alts = line.rstrip("\n").split("\t")
                for k in alts.split("|"):
                    idx.setdefault(k, []).append((name, float(lat), float(lon)))
            self.fine[iso] = rows = idx
        found = rows.get(norm(place or "")) or []
        if near:
            found = sorted((f for f in found if haversine_km(near["lat"], near["lon"], f[1], f[2]) <= FINE_REGION_KM),
                           key=lambda f: haversine_km(near["lat"], near["lon"], f[1], f[2]))
        if not found:
            return None
        e = found[0]
        if any(haversine_km(e[1], e[2], f[1], f[2]) > FINE_HOMONYM_KM for f in found[1:]):
            return None
        return {"place": e[0], "lat": e[1], "lon": e[2]}

    def _match(self, title, d, allow_capital_bare, prep_langs=False):
        t = lieu.masque(norm(title))   # v0.224 : « Norte de Santander », « Parigi Moutong » ne se lisent pas mot à mot
        tokens = re.findall(r"[\w·-]+", t)
        raw_tokens = re.findall(r"[\w-]+", title)
        traps = lieu.pieges()
        hits, keys = [], []
        for size in (3, 2, 1):
            for i in range(len(tokens) - size + 1):
                key = " ".join(tokens[i:i + size])
                if key in d:
                    first = raw_tokens[i] if i < len(raw_tokens) else ""
                    if first[:1].isalpha() and first[:1].islower() and first[:1].upper() != first[:1]:
                        continue  # mot commun en minuscules (« nice day »)
                    nxt = tokens[i + size] if i + size < len(tokens) else ""
                    if nxt in PLACE_SUFFIX:
                        continue  # « Monterey Park » (Californie) n'est pas Monterrey (Mexique) (v0.28)
                    prev = tokens[i - 1] if i > 0 else ""
                    if size == 1 and ((key in traps and prev not in LOC_PREP_STRONG) or key in lieu.GENERIQUES
                                      or lieu.personne(raw_tokens, i, key, prev in LOC_PREP_STRONG)):
                        continue  # v0.224 : mot courant ou prénom (« peste 120 », « Vladimir Poutine »)
                    hits.append((d[key], nxt, prev))
                    keys.append(key)
        if not hits:
            return None
        # Une capitale désigne souvent le gouvernement (« Paris met en garde Moscou ») :
        # on ne la retient que précédée d'une préposition de lieu, ou pour une catastrophe naturelle.
        places = [h for h, nxt, prev in hits
                  if (not h[4] or (nxt not in SPEECH_VERBS and (allow_capital_bare or prev in LOC_PREP)))
                  # petite ville (< 150 000 hab.) : souvent un nom de personne ou un homonyme → préposition exigée
                  and not (prep_langs and not h[4] and h[3] < 150000 and prev not in LOC_PREP)]
        if not places:
            return None
        non_capital = [p for p in places if not p[4]]
        best = max(non_capital or places, key=lambda p: p[3])
        key, nxt, prev = next((k, n, pr) for (h, n, pr), k in zip(hits, keys) if h is best)
        return {"place": best[0], "lat": best[1], "lon": best[2], "capital": best[4], "key": key, "prev": prev,
                "pop": best[3]}

    def locate(self, title, country_hint=None, category=None, lang=""):
        """Renvoie {country, place, lat, lon, precision} ou {country} ou None."""
        natural = category in NATURAL
        title = strip_media(title)
        cited, actor, cited_pos = self.find_country(title, with_actor=True)
        named = lieu.compose(norm(title))   # v0.224 : nom composé sans ambiguïté, plus fort que le pays du média
        if named and (not cited or actor or cited == named[0] or named[0] not in {m[1] for m in self.country_mentions(title)}):
            city = self.find_city(title, named[0], natural, lang)
            if city and named[2] is not None:
                from .geo import haversine_km
                city = city if haversine_km(city["lat"], city["lon"], named[2], named[3]) < 400 else None
            if city:
                return {"country": named[0], "place": city["place"], "lat": city["lat"], "lon": city["lon"], "precision": "city"}
            if named[2] is not None:
                return {"country": named[0], "place": named[1], "lat": named[2], "lon": named[3],
                        "precision": "city" if named[1] in lieu.VILLES else "region"}
            return {"country": named[0]}
        cited = cited or demonym_place(title)
        iso = cited or country_hint
        if iso:
            # pays déduit de l'édition du flux (Google News États-Unis, Chine…) ou seulement auteur d'une frappe : une
            # grande ville étrangère citée l'emporte sur un homonyme local (« near Paris » n'est pas Paris, Texas ni
            # Parys en Afrique du Sud) ou sur une ville d'origine (« Hyderabad man killed in Riyadh airport attack ») (v0.28)
            big = self._match(title, self.big_entries, natural or actor, lang in PREP_LANGS)
            if big and self.big_iso.get(big["place"]) and self.big_iso[big["place"]] != iso:
                local = self.find_city(title, iso, natural, lang)
                strong = big["prev"] in LOC_PREP_STRONG and not (local and local.get("prev") in LOC_PREP_STRONG)
                # même mot : la ville locale ne porte ce nom qu'en variante (« Paris » pour Parys, Afrique du Sud) ou est
                # un petit homonyme (Paris, Texas : 25 000 habitants contre 2 millions)
                same_word = bool(local) and local.get("key") == big["key"] and (
                    norm(local["place"]) != big["key"] or big.get("pop", 0) >= 20 * (local.get("pop") or 1))
                # pays cité (non auteur) : la grande ville l'emporte seulement si elle est citée avant lui, après « in »
                # (« strikes reported in Kyiv… Russia »), pas « attaque contre l'Ukraine… négociations à Saint-Pétersbourg »
                before = 0 <= norm(strip_media(title)).find(big["key"]) < cited_pos if cited_pos >= 0 else True
                if (cited and (actor or (strong and before))) or (not cited and (not local or same_word or strong)):
                    return {"country": self.big_iso[big["place"]], "place": big["place"], "lat": big["lat"],
                            "lon": big["lon"], "precision": "city"}
        if not iso:
            # pas de pays cité : on tente les grandes villes au nom sans ambiguïté
            city = self._match(title, self.big_entries, natural, lang in PREP_LANGS)
            if not city:
                return None
            iso = self.big_iso[city["place"]]
            return {"country": iso, "place": city["place"], "lat": city["lat"], "lon": city["lon"],
                    "precision": "city"}
        city = self.find_city(title, iso, natural, lang)
        if city:
            return {"country": iso, "place": city["place"], "lat": city["lat"], "lon": city["lon"],
                    "precision": "city"}
        return {"country": iso}


# Pays « auteur » d'un fait (v0.28) : « Russia hits Kyiv », « Israel strikes… », « 法国外长谴责… »
_ACTOR_AFTER_RE = re.compile(r"^(?:'s)?\s*(?:\w+\s+){0,1}(?:hits?|strikes?|struck|bombs?|bombed|attacks?|attacked|shells?|pounds?|"
                             r"launch(?:es|ed)?|fires?|fired|targets?|targeted|frappe\w*|bombarde\w*|attaque\w*|ataca\w*|"
                             r"bombardea\w*|golpea\w*|forces? (?:attack|strike|hit|launch|shell))\b")
CJK_ACTOR_SUFFIX = ("外长", "外交部", "总统", "总理", "政府", "军方", "国防部", "外相", "首相", "大統領", "政府は")
LOC_PREP_STRONG = {"in", "at", "on", "over", "near", "outside", "en", "a", "au", "dans", "pres", "em", "no", "na", "cerca", "im",
                   "bei", "nel", "nella", "в", "في", "قرب"}
_QUOTED_RE = re.compile(r'"[^"]{3,200}"|“[^”]{3,200}”|«[^»]{3,200}»|„[^“”]{3,200}[“”]')
def _script_prefix_variants(tok):
    """Préfixes collés de l'arabe (و، ف، ب، ل + ال) et de l'hébreu (ה، ב، ו، ל، מ، ש، כ) retirés : « والأردن » → « الأردن »."""
    out = []
    if _ARABIC.search(tok):
        for p in ("و", "ف", "ب", "ل"):
            if tok.startswith(p) and len(tok) > 4:
                out.append(tok[1:])
        if tok.startswith("لل"):
            out.append("ال" + tok[2:])
    elif _HEBREW.search(tok):
        for k in (1, 2):
            if len(tok) > k + 2 and all(c in "הבולמשכ" for c in tok[:k]):
                out.append(tok[k:])
    return out
# noms de pays ambigus en anglais ou en français : « Salvador » (Bahia), « Georgia » (État américain), « Jordan » (prénom)
AMBIGUOUS_COUNTRY_NAMES = {"salvador", "georgia", "georgie"}
US_STATES = ["alabama", "alaska", "arizona", "arkansas", "california", "californie", "colorado", "connecticut", "delaware",
             "florida", "floride", "hawaii", "idaho", "illinois", "indiana", "iowa", "kansas", "kentucky", "louisiana",
             "louisiane", "maine", "maryland", "massachusetts", "michigan", "minnesota", "mississippi", "missouri",
             "montana", "nebraska", "nevada", "new hampshire", "new jersey", "new mexico", "nouveau-mexique",
             "north carolina", "caroline du nord", "north dakota", "ohio", "oklahoma", "oregon", "pennsylvania",
             "pennsylvanie", "rhode island", "south carolina", "caroline du sud", "south dakota", "tennessee", "texas",
             "utah", "vermont", "virginia", "virginie", "west virginia", "wisconsin", "wyoming", "carolina del norte",
             "carolina del sur", "luisiana", "pensilvania", "nuevo mexico", "virginia occidental"]
_CLDR = {}


def _cldr_country_names():
    """Noms de pays en 28 langues (config/country_names.json, généré par tools/build_country_names.py)."""
    if "n" not in _CLDR:
        try:
            raw = json.loads((ROOT / "config" / "country_names.json").read_text(encoding="utf-8"))["names"]
        except (OSError, ValueError, KeyError):
            raw = {}
        _CLDR["n"] = {norm(k): v for k, v in raw.items()
                      if norm(k) not in AMBIGUOUS_COUNTRY_NAMES and norm(k) not in DEMONYMS}
    return _CLDR["n"]


# Noms de pays et territoires dans d'autres écritures (v0.28) : un titre chinois sur la Cisjordanie ne doit pas être
# placé en Chine parce que le flux vient de l'édition chinoise de Google News. Pays « acteurs » fréquents (Israël,
# Russie, États-Unis) volontairement absents des écritures sans espaces : le premier pays cité serait souvent l'auteur
# de la frappe, pas le lieu.
SCRIPT_COUNTRY_ALIASES = {
    # chinois
    "约旦河西岸": "PS", "加沙": "PS", "黎巴嫩": "LB", "叙利亚": "SY", "也门": "YE", "苏丹": "SD", "南苏丹": "SS",
    "缅甸": "MM", "乌克兰": "UA", "阿富汗": "AF", "巴基斯坦": "PK", "伊拉克": "IQ", "索马里": "SO", "海地": "HT",
    "刚果": "CD", "马里": "ML", "尼日尔": "NE", "尼日利亚": "NG", "利比亚": "LY", "埃塞俄比亚": "ET", "菲律宾": "PH",
    "印度尼西亚": "ID", "印尼": "ID", "泰国": "TH", "越南": "VN", "日本": "JP", "韩国": "KR", "朝鲜": "KP", "台湾": "TW",
    "香港": "HK", "澳门": "MO", "墨西哥": "MX", "巴西": "BR", "法国": "FR", "德国": "DE", "英国": "GB", "意大利": "IT",
    "西班牙": "ES", "土耳其": "TR", "印度": "IN", "孟加拉": "BD", "尼泊尔": "NP", "斯里兰卡": "LK", "马来西亚": "MY",
    "柬埔寨": "KH", "老挝": "LA", "新加坡": "SG", "澳大利亚": "AU", "新西兰": "NZ", "埃及": "EG", "沙特": "SA",
    "约旦": "JO", "伊朗": "IR",
    # japonais
    "ヨルダン川西岸": "PS", "ガザ": "PS", "レバノン": "LB", "シリア": "SY", "イエメン": "YE", "ウクライナ": "UA",
    "ミャンマー": "MM", "アフガニスタン": "AF", "フィリピン": "PH", "インドネシア": "ID", "韓国": "KR",
    # thaï
    "เมียนมา": "MM", "พม่า": "MM", "กัมพูชา": "KH", "ลาว": "LA", "มาเลเซีย": "MY", "ฟิลิปปินส์": "PH",
    "อินโดนีเซีย": "ID", "เวียดนาม": "VN", "ญี่ปุ่น": "JP", "จีน": "CN", "ยูเครน": "UA", "กาซา": "PS",
    # arabe (mot entier)
    "فلسطين": "PS", "غزة": "PS", "الضفة الغربية": "PS", "لبنان": "LB", "سوريا": "SY", "العراق": "IQ", "اليمن": "YE",
    "السودان": "SD", "مصر": "EG", "ليبيا": "LY", "تونس": "TN", "الجزائر": "DZ", "المغرب": "MA", "الأردن": "JO",
    "السعودية": "SA", "الكويت": "KW", "قطر": "QA", "البحرين": "BH", "الإمارات": "AE", "الصومال": "SO",
    "مالي": "ML", "النيجر": "NE", "تشاد": "TD", "نيجيريا": "NG", "أفغانستان": "AF", "باكستان": "PK", "أوكرانيا": "UA",
    "إيران": "IR", "تركيا": "TR", "أبيي": "SD",
    # gentilés arabes (« وزير الداخلية الأردني ») ; israélien volontairement absent (souvent l'auteur de la frappe)
    "الأردني": "JO", "الأردنية": "JO", "السوري": "SY", "السورية": "SY", "العراقي": "IQ", "العراقية": "IQ",
    "اللبناني": "LB", "اللبنانية": "LB", "اليمني": "YE", "اليمنية": "YE", "السوداني": "SD", "السودانية": "SD",
    "المصري": "EG", "المصرية": "EG", "الليبي": "LY", "الليبية": "LY", "الفلسطيني": "PS", "الفلسطينية": "PS",
    "الصومالي": "SO", "الصومالية": "SO", "التونسي": "TN", "التونسية": "TN", "الجزائري": "DZ", "الجزائرية": "DZ",
    "المغربي": "MA", "المغربية": "MA", "الكويتي": "KW", "القطري": "QA", "الأفغاني": "AF", "الباكستاني": "PK",
    # persan et ourdou (mot entier ; « آذربایجان » volontairement absent : province iranienne)
    "افغانستان": "AF", "پاکستان": "PK", "عراق": "IQ", "سوریه": "SY", "یمن": "YE", "اوکراین": "UA", "ایران": "IR",
    "ترکیه": "TR", "هند": "IN", "بھارت": "IN",
    # hébreu
    "לבנון": "LB", "סוריה": "SY", "עזה": "PS", "תימן": "YE", "איראן": "IR", "עיראק": "IQ",
    # devanagari (hindi, népali)
    "पाकिस्तान": "PK", "नेपाल": "NP", "बांग्लादेश": "BD", "अफगानिस्तान": "AF", "श्रीलंका": "LK", "भारत": "IN",
}
PLACE_SUFFIX = {"park", "beach", "heights", "springs", "hills", "valley", "county", "township", "falls", "creek",
                "harbor", "harbour", "gardens", "grove", "ridge", "bluffs", "shores"}
MEDIA_NAMES = ["new york times", "new york post", "new york daily news", "washington post", "los angeles times",
               "la times", "chicago tribune", "boston globe", "times of israel", "jerusalem post", "times of india",
               "hindustan times", "economic times", "khaleej times", "gulf times", "tehran times", "moscow times",
               "kyiv independent", "kyiv post", "the guardian", "al jazeera", "bbc", "cnn", "france 24", "le parisien",
               "ouest-france", "la depeche", "le dauphine", "le progres", "dallas morning news", "houston chronicle",
               "miami herald", "seattle times", "irish times", "straits times", "bangkok post", "jakarta post",
               "manila times", "japan times", "korea times", "china daily", "global times", "south china morning post",
               "arab news", "jordan times", "egypt independent", "daily nation", "sydney morning herald", "the hindu",
               "dawn", "the nation", "punch", "vanguard", "premium times"]
_MEDIA_RE = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in sorted(MEDIA_NAMES, key=len, reverse=True)) + r")(?!\w)", re.I)


DEMONYMS = {"ukrainian": "UA", "russian": "RU", "israeli": "IL", "palestinian": "PS", "lebanese": "LB", "syrian": "SY",
            "iraqi": "IQ", "iranian": "IR", "yemeni": "YE", "sudanese": "SD", "nigerian": "NG", "malian": "ML",
            "burkinabe": "BF", "somali": "SO", "kenyan": "KE", "ethiopian": "ET", "congolese": "CD", "pakistani": "PK",
            "afghan": "AF", "indian": "IN", "french": "FR", "german": "DE", "british": "GB", "spanish": "ES",
            "italian": "IT", "mexican": "MX", "colombian": "CO", "brazilian": "BR", "haitian": "HT", "venezuelan": "VE",
            "turkish": "TR", "saudi": "SA", "egyptian": "EG", "libyan": "LY", "burmese": "MM", "filipino": "PH",
            "thai": "TH", "chinese": "CN", "japanese": "JP", "ecuadorian": "EC", "peruvian": "PE", "chilean": "CL",
            "argentine": "AR", "cameroonian": "CM", "chadian": "TD", "nigerien": "NE", "mozambican": "MZ",
            "ukrainienne": "UA", "russe": "RU", "israelienne": "IL", "libanaise": "LB", "syrienne": "SY",
            "irakienne": "IQ", "malienne": "ML", "nigeriane": "NG", "congolaise": "CD", "mexicaine": "MX"}
_DEMONYM_PLACE_RE = re.compile(r"\b(" + "|".join(DEMONYMS) + r")\s+(?:city|town|village|region|province|oblast|state|capital|port|"
                               r"border town|district)\b|\b(?:ville|region|province|localite|capitale) (" + "|".join(DEMONYMS) + r")\b")


def demonym_place(title):
    """« Ukrainian city of Oleshky », « la ville ukrainienne de… » : pays du lieu (v0.28)."""
    m = _DEMONYM_PLACE_RE.search(norm(title))
    return DEMONYMS.get(m.group(1) or m.group(2)) if m else None


def strip_media(text):
    """Retire les noms de médias (« New York Times », « Times of Israel », « 京都新聞 », « جريدة المدينة ») avant la
    géolocalisation (v0.28)."""
    return _MEDIA_SCRIPT_RE.sub(" ", _MEDIA_RE.sub(" ", text or ""))


_MEDIA_SCRIPT_RE = re.compile(r"[\u4e00-\u9fff]{1,4}(?:新聞|新闻|日報|日报|時報|时报)|（[^）]{0,30}(?:NEWS|新聞|ニュース)[^）]{0,30}）|"
                              r"(?:جريدة|صحيفة|موقع|قناة)\s+\S+")


def _extra_country_aliases():
    return {"usa": "US", "etats-unis": "US", "uk": "GB", "royaume-uni": "GB",
            "britain": "GB", "rdc": "CD", "drc": "CD", "dr congo": "CD", "congo-kinshasa": "CD",
            "cote d'ivoire": "CI", "ivory coast": "CI", "burma": "MM", "birmanie": "MM", "gaza": "PS",
            "cisjordanie": "PS", "west bank": "PS", "turkiye": "TR", "russie": "RU", "ukraine": "UA",
            "centrafrique": "CF", "soudan du sud": "SS", "coree du nord": "KP", "north korea": "KP",
            "south korea": "KR", "coree du sud": "KR", "taiwan": "TW", "kosovo": "XK",
            **{s: "US" for s in US_STATES}}


_GAZ = {}


def gazetteer(countries, log=print):
    """Dictionnaire de villes partagé par la collecte (chargé une fois), ou None s'il est indisponible."""
    if "g" not in _GAZ:
        try:
            _GAZ["g"] = Gazetteer(countries, log).load()
        except Exception as exc:
            log(f"  Presse : dictionnaire de villes indisponible ({exc}) – pas de géolocalisation")
            _GAZ["g"] = None
    return _GAZ["g"]


GENERIC_SUMMARY = "Detected in local and international press"


def _texts(ev):
    """Textes où chercher la ville, du plus sûr au moins sûr : titre de l'article lu, titre de presse, puis le résumé de
    l'IA (v0.99 : il nomme souvent la ville que le titre tait ; jamais le résumé générique d'un regroupement)."""
    out = []
    if ev.get("headline"):
        out.append(("titre", ev["headline"]))
    if ev.get("source") == "Press" and ev.get("title"):
        out.append(("titre", ev["title"]))
    for key in ("summary", "summary_fr"):
        s = ev.get(key) or ""
        if s and not s.startswith(GENERIC_SUMMARY):
            out.append(("resume", s))
    return out


def refine_regional(events, countries, log):
    """Incidents placés au niveau d'une région (GDELT, provinces) ou au centre du pays : si l'article cite une ville du
    pays, on la retient (précision « ville »). Pour une région, la ville doit être proche du point actuel (< 400 km) ;
    pour le pays seul, le point actuel (centre du pays) ne dit rien : seule compte l'appartenance au pays (v0.99, P0
    n° 12). La capitale seule n'est jamais retenue (« Moscou annonce… » ne place pas l'incident à Moscou)."""
    from .geo import haversine_km
    gaz = None
    moved = {"titre": 0, "resume": 0}
    for ev in events:
        if ev.get("precision") not in ("region", "country") or not ev.get("country") or ev.get("zone"):   # v0.201 : zone officielle
            continue
        texts = _texts(ev)
        if not texts:
            continue
        gaz = gaz or gazetteer(countries, log)
        if not gaz:
            return 0
        for origin, text in texts:
            city = gaz.find_city(text, ev["country"], False, ev.get("lang", "") if origin == "titre" else "")
            if not city:
                continue
            near = (ev.get("precision") == "country" or ev.get("lat") is None
                    or haversine_km(ev["lat"], ev["lon"], city["lat"], city["lon"]) < 400)
            if near:
                ev.update(lat=city["lat"], lon=city["lon"], place=city["place"], precision="city", geo_from=origin)
                moved[origin] += 1
                break
    n = moved["titre"] + moved["resume"]
    if n:
        log(f"  Géolocalisation : {n} incident(s) précisé(s) au niveau de la ville grâce à l'article "
            f"({moved['titre']} par le titre, {moved['resume']} par le résumé)")
    return n


# ------------------------------------------------------------------ géolocalisation complémentaire
def refine_location(loc, it, gaz, countries, log=None):
    """Titre sans ville reconnue : on cherche une ville dans le chapeau, puis une province (titre + chapeau)."""
    if loc and "lat" in loc:
        return loc
    iso = (loc or {}).get("country") or it.get("country_hint")
    if not iso:
        return loc
    snippet = (it.get("snippet") or "")[:300]     # le lieu se lit au début du chapeau
    if gaz and snippet:
        city = gaz.find_city(snippet, iso, False, it.get("lang", ""))
        if city:
            return {"country": iso, "place": city["place"], "lat": city["lat"], "lon": city["lon"], "precision": "city"}
    from . import admin1
    reg = admin1.find(f"{it.get('title', '')} {snippet}", iso, countries, log)
    if reg:
        return dict(reg, country=iso)
    return loc


# ------------------------------------------------------------------ langue
_STOP = {
    "fr": " le la les des du une un et est dans pour sur avec par pas qui que aux au ont sont été après contre selon près "
          "morts mort blessés trois deux plusieurs lors cette ces ",
    "en": " the of and to a for on with is at by from after as are was has have over amid police say says said killed "
          "kill people dead injured near two three after ",
    "es": " el los las del y en un una por con para que se tras según contra muertos heridos dos tres ",
    "pt": " o os do da dos das e em um uma por com para que no na após contra mortos feridos dois três ",
    "de": " der die das und den von zu mit im nach bei auf ist ein eine für gegen tote verletzte zwei drei ",
    "it": " il lo gli di del della e un una per con che dopo contro nel morti feriti due tre ",
    "nl": " het een en van op met voor bij na tegen doden gewonden twee drie ",
    "tr": " ve bir bu ile için olarak sonra karşı ölü yaralı ",
    "id": " dan di yang ke dari untuk dengan pada ini itu tewas ",
    "pl": " i w na z do się nie że po dla przez ",
}
_STOPSETS = {k: set(v.split()) for k, v in _STOP.items()}
_CHAR_HINTS = {"fr": "éèêëçàùâîôœ", "es": "ñ¿¡áíóú", "pt": "ãõçáâêô", "de": "ßäöü", "tr": "ığşçöü", "pl": "ąęłńśźż"}


def guess_lang(text):
    """Langue probable d'un titre (écriture, puis mots-outils et accents) ; "" si incertain."""
    t = text or ""
    if re.search(r"[\u0590-\u05FF]", t):
        return "he"
    if re.search(r"[\u0600-\u06FF]", t):
        return "ur" if re.search(r"[ٹڈڑںےۓ]", t) else "fa" if re.search(r"[پچژگکی]", t) else "ar"
    if re.search(r"[\u0400-\u04FF]", t):
        return "uk" if re.search(r"[іїєґ]", t.lower()) else "ru"
    if re.search(r"[\u0E00-\u0E7F]", t):
        return "th"
    if re.search(r"[\u3040-\u30FF]", t):
        return "ja"
    if re.search(r"[\uAC00-\uD7AF]", t):
        return "ko"
    if re.search(r"[\u4E00-\u9FFF]", t):
        return "zh"
    if re.search(r"[\u1200-\u137F]", t):
        return "am"
    if re.search(r"[\u0980-\u09FF]", t):
        return "bn"
    if re.search(r"[\u0900-\u097F]", t):
        return "hi"
    low = t.lower()
    words = re.findall(r"[a-zà-ÿğışçöüñãõąęłńśźżœ]+", low)
    if len(words) < 3:
        return ""
    scores = {k: sum(2 if len(w) > 3 else 1 for w in words if w in st) for k, st in _STOPSETS.items()}
    for k, chars in _CHAR_HINTS.items():
        scores[k] += 2 * min(2, sum(1 for c in low if c in chars))
    best = max(scores, key=scores.get)
    ranked = sorted(scores.values(), reverse=True)
    return best if ranked[0] >= 2 and ranked[0] > ranked[1] else ""


def item_lang(it):
    """Langue d'un titre : celle du flux, corrigée quand l'écriture ou les mots-outils la contredisent."""
    declared = (it.get("lang") or "")[:2].lower()
    g = guess_lang(it.get("title", ""))
    if g and (not declared or (g != declared and (g in ("he", "ar", "fa", "ur", "ru", "uk", "th", "zh", "ja", "ko", "am", "bn", "hi")
                                                  or declared == "en"))):
        return g
    return declared or g


# ------------------------------------------------------------------ assemblage
# v0.207 : réseaux écartés par décision de Stef (conditions d'utilisation, comptes anonymes). Google News reprend des publications
# Facebook comme s'il s'agissait d'un média : 24 citations sur la carte le 26/12/2026.
_EXCLUDED_RE = re.compile(r"^(?:www\.|m\.)?(?:(?:facebook|instagram|tiktok|threads|twitter)(?:\.com|\.net)?|x\.com)$", re.I)


def excluded_outlet(it):
    return any(_EXCLUDED_RE.match(str(it.get(k) or "").strip()) for k in ("outlet", "site", "name"))


def clean_outlet(name):
    """« ABC News - Breaking News, Latest News and Videos » → « ABC News » : le slogan du site n'est pas son nom."""
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    head = re.split(r"\s[-–|:]\s", name)[0]
    return head if len(name) > 35 and len(head) >= 3 and "·" not in name else name


def ai_location(ai, it, iso, cat, gaz, countries, log=None):
    """Position d'un titre lu par l'IA, dans le pays qu'elle a désigné (v0.31).

    1. le lieu nommé par l'IA, s'il est une ville connue de ce pays ;
    2. sinon une province du même nom (l'IA donne souvent « Balochistan », « North Kivu ») ;
    2 bis. sinon une petite localité de ce nom, près de la province citée par le titre ou le résumé (v0.195) ;
    3. sinon une ville citée dans le titre, à condition qu'elle soit dans ce pays (jamais Albany pour l'Albanie) ;
    4. sinon le pays seul : refine_location cherche ensuite dans le chapeau puis les provinces.
    """
    loc = {"country": iso}
    place = ai.get("place")
    if gaz and place:
        g = gaz.geocode(place, iso)
        if g:
            return dict(loc, **g, precision="city")
    if place:
        from . import admin1
        reg = admin1.find(place, iso, countries, log)
        if reg:
            return dict(reg, country=iso)
        if gaz:
            near = admin1.find(f"{it.get('title', '')} {(it.get('snippet') or '')[:300]} {ai.get('summary_en') or ''}", iso, countries, log)
            for name in dict.fromkeys([place, place.split(",")[0].strip()]):
                small = gaz.geocode_fine(name, iso, near)
                if small:
                    return dict(loc, **small, precision="city", geo_from="localite")
    if gaz:
        k = gaz.locate(it["title"], iso, cat, it.get("lang", ""))
        if k and k.get("country") == iso and "lat" in k:
            return k
    return loc


def incident_span(items):
    """Début et fin de l'incident : une heure de publication le jour même vaut mieux que le midi conventionnel d'un
    article redaté (on n'en connaît que le jour)."""
    days = [x["event_dt"] for x in items]
    exact = [x["event_dt"] for x in items if x["event_dt"] == x["date"]]
    lo, hi = min(days), max(days)
    lo_x = [d for d in exact if d.date() == lo.date()]
    hi_x = [d for d in exact if d.date() == hi.date()]
    return (min(lo_x) if lo_x else lo), (max(hi_x) if hi_x else hi)


def dating_summary(ds):
    """Base de la date d'une fiche à partir des datations de ses articles : la plus sûre l'emporte."""
    order = ["recoupee", "texte", "ia", "article"]
    best = min(ds, key=lambda d: order.index(d["basis"]))
    out = {"basis": best["basis"]}
    if best.get("evidence"):
        out["evidence"] = best["evidence"][:40]
    if any(d["check"] for d in ds):
        out["check"] = True
    if all(d["late"] for d in ds):
        out["late"] = True   # tous les articles racontent un fait antérieur de plus de 2 jours
    return out


def build(press_items, econ_items, countries, log, now, ai_results=None):
    """Transforme les titres collectés en : événements cartographiés, articles du Fil, veille économique."""
    import hashlib
    from . import datation, sens
    from .model import make_event, to_iso

    gaz = gazetteer(countries, log) if press_items else None

    seen, news, groups = set(), [], {}
    dstat = {"redated": 0, "crossed": 0, "conflict": 0, "late": 0}
    for it in press_items:
        if excluded_outlet(it):
            continue
        it["outlet"] = clean_outlet(it["outlet"])
        key = norm(it["title"])[:120]
        if key in seen:
            continue
        seen.add(key)
        ai = (ai_results or {}).get(it["title"])
        loc, ctx = None, None
        if ai is not None:
            # l'IA a lu le titre : on suit son avis (pertinence, catégorie, lieu)
            if not ai.get("relevant"):
                continue
            cat, sev = ai.get("category"), int(ai.get("severity") or 1)
            # fait physique ? avis de l'IA ; à défaut (ancienne fiche en cache), règles par mots-clés
            if ai.get("physical") is False:
                ctx = "contexte (IA)"
            elif ai.get("physical") is None and cat:
                ctx = context(it["title"], cat)
            iso = ai.get("country") or it.get("country_hint")
            if iso:
                loc = ai_location(ai, it, iso, cat, gaz, countries, log)
        else:
            cat, sev = classify(it["title"])
            if not cat:
                continue
            probe = {"title": it["title"], "category": cat}   # v0.224 : sens figuré, rétrospective, mauvaise famille (veille/sens.py)
            odd = sens.refus(probe)
            if odd and odd[0] == "noise":
                continue
            cat = sens.categorie(probe) or cat
            ctx = (odd and odd[1]) or context(it["title"], cat)   # arrestation, déclaration, analyse… : dans le Fil, pas sur la carte
            if gaz:
                loc = gaz.locate(it["title"], it.get("country_hint"), cat, it.get("lang", ""))
            elif it.get("country_hint"):
                loc = {"country": it["country_hint"]}
        it["lang"] = item_lang(it)
        # date de l'incident, pas de l'article : texte et IA recoupés (veille/datation.py, v0.123)
        it["date"] = datation._utc(it["date"])
        dd = datation.decide(it["date"], datation.from_text(f"{it['title']} {it.get('snippet') or ''}", it["date"]),
                             (ai or {}).get("event_date"))
        it["event_dt"], it["_dating"] = datation.incident_dt(it["date"], dd["day"]), dd
        redated = it["event_dt"].date() != it["date"].date()
        dstat["redated"] += redated
        dstat["crossed"] += dd["basis"] == "recoupee"
        dstat["conflict"] += dd["check"] and dd["basis"] != "article"
        dstat["late"] += dd["late"]
        loc = refine_location(loc, it, gaz, countries, log)
        uid = hashlib.sha1(key.encode()).hexdigest()[:12]
        if ai:  # titres traduits par l'IA (affichés dans la langue de la plateforme)
            it["_tfr"], it["_ten"] = ai.get("title_fr") or "", ai.get("title_en") or ""
        news.append({"id": f"press-{uid}", "source": it["outlet"], "title": it["title"], "url": it["url"],
                     **({"title_fr": it["_tfr"]} if it.get("_tfr") else {}), **({"title_en": it["_ten"]} if it.get("_ten") else {}),
                     "summary_en": (ai or {}).get("summary_en", ""),
                     "date": to_iso(it["date"]), "lang": it.get("lang", ""), "category": cat, "severity": sev,
                     **({"announced": ai["announced_date"]} if ai and ai.get("announced_date") else {}),
                     **({"event_date": dd["day"].isoformat()} if redated else {}), **({"late": True} if dd["late"] else {}),
                     "country": (loc or {}).get("country"), "place": (loc or {}).get("place", ""),
                     # v0.209 : position du lieu cité ; sans elle, un article valait pour tout le pays dans les pré-alertes
                     **({"lat": round(loc["lat"], 3), "lon": round(loc["lon"], 3), "precision": loc.get("precision", "city")} if loc and loc.get("lat") is not None else {}),
                     **({"context": ctx} if ctx else {})})
        if loc and "lat" in loc and not ctx:
            family = FAMILY.get(cat, cat)
            gkey = f"{loc['country']}-{norm(loc['place'])}-{family}-{it['event_dt']:%Y%m%d}"   # jour de l'incident
            g = groups.setdefault(gkey, {"loc": loc, "cat": cat, "sev": sev, "items": [], "outlets": set()})
            if PRIORITY.index(cat) < PRIORITY.index(g["cat"]):
                g["cat"] = cat
            g["sev"] = max(g["sev"], sev)
            g["items"].append(it)
            g["outlets"].add(it["outlet"])
            g["social"] = g.get("social") or bool(it.get("social"))
            if ai and ai.get("summary_en") and not g.get("summary"):
                g["summary"] = ai["summary_en"]
                g["summary_fr"] = ai.get("summary_fr") or ""
            if it.get("snippet") and not g.get("snippet"):
                g["snippet"] = it["snippet"]
            g["ai"] = g.get("ai") or ai is not None
            if ai and ai.get("physical") is True:
                g["physical"] = True   # l'IA a confirmé un fait physique (contrôle d'entrée, veille/triage.py)

    events = []
    for gkey, g in groups.items():
        items = sorted(g["items"], key=lambda x: (x["event_dt"], x["date"]))
        n = len(g["outlets"])
        conf = "high" if n >= 4 else "medium" if n >= 2 else "low"
        first = items[0]
        uid = hashlib.sha1(gkey.encode()).hexdigest()[:14]
        span = incident_span(items)
        ev = make_event(
            id=f"press-{uid}", source="Press", category=g["cat"], severity=g["sev"],
            title=first["title"], summary=g.get("summary") or f"Detected in local and international press ({n} outlet(s)). "
                                         f"Location and category inferred automatically from headlines.",
            date=to_iso(span[1]), start=to_iso(span[0]), lat=g["loc"]["lat"], lon=g["loc"]["lon"],
            url=first["url"], place=g["loc"]["place"], precision=g["loc"].get("precision", "city"), country=g["loc"]["country"],
            confidence="low" if g.get("social") and n < 2 else conf,
            tags=["auto-detected", "unverified", "press"] + (["ai"] if g.get("ai") else []) + (["social"] if g.get("social") else []))
        ev["sources"] = [{"name": x["outlet"], "url": x["url"], "title": x["title"], "at": f'{x["date"]:%Y-%m-%dT%H:%MZ}', **({"site": x["site"]} if x.get("site") else {})}
                         for x in items[:8]]
        ev["headline"] = first["title"]
        reported = max(x["date"] for x in items)
        ev["reported"] = to_iso(reported)   # dernier article publié ; « date » reste celle de l'incident
        ev["dating"] = dating_summary([x["_dating"] for x in items])
        if first.get("lang"):
            ev["lang"] = first["lang"][:2]
        for k, f in (("title_fr", "_tfr"), ("title_en", "_ten")):
            if first.get(f):
                ev[k] = first[f]
        if g.get("summary_fr"):
            ev["summary_fr"] = g["summary_fr"]
        if g.get("snippet"):
            ev["snippet"] = g["snippet"]
        if g.get("physical"):
            ev["physical"] = True
        events.append(ev)

    econ, eseen = [], set()
    for it in econ_items:
        key = norm(it["title"])[:120]
        if key in eseen:
            continue
        eseen.add(key)
        iso = it.get("country_hint")
        if gaz and not iso:
            iso = gaz.find_country(it["title"])
        if not iso:
            continue
        econ.append({"id": it["id"], "country": iso, "title": it["title"], "url": it["url"],
                     "source": it["outlet"], "date": to_iso(it["date"]), "lang": it.get("lang", "")})
    log(f"  Datation : {dstat['redated']} article(s) redaté(s) à la date de l'incident ({dstat['crossed']} recoupé(s) texte + IA, "
        f"{dstat['conflict']} désaccord(s) à vérifier), {dstat['late']} compte(s) rendu(s) tardif(s)")
    nctx = sum(1 for n in news if n.get("context"))
    log(f"  Presse : {len(news)} titres de sûreté ({nctx} de contexte, Fil seulement), {len(events)} placés sur la carte, "
        f"{len(econ)} titres économiques")
    return events, news, econ
