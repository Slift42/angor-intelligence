"""La preuve de l'acte (v0.212, retours de Stef du 27/12) : un mot ne fait pas un incident.

    « 16 years in prison for returnee … criminal association with terrorist intent »   mot « terroriste », mais une condamnation
    « Sustain pressure on terrorist hideouts – COAS to troops in Maiduguri »            mot « terroriste », mais une consigne
    « SSPDF confirms helicopter crash … »                                               acteur armé, mais un accident
    « إحباط خطر إرهابي في الموصل.. ضبط 18 دائرة تفجير »                                 mot « terroriste », mais une saisie

Une fiche de presse rangée en attaque, terrorisme ou conflit armé doit donc répondre à deux questions, dans cet ordre :
1. nature(e) : la phrase raconte-t-elle AUTRE CHOSE qu'un acte ? (justice, saisie ou projet déjoué, consigne, crainte, démenti,
   récit d'un fait passé, animal, sport, accident, catastrophe naturelle, piratage) ;
2. prouve(e) : la phrase dit-elle que quelqu'un a FAIT quelque chose de violent ? Un verbe ou un nom d'acte (tirer, frapper, enlever,
   embuscade, bombardement…), jamais un simple thème : « terroriste », « terreur », « militant », « guerre », « armée » ne prouvent rien.
Une fiche lue par l'IA, qui y a vu un fait physique, est dispensée de la seconde question, pas de la première.
Sans preuve : la fiche reste dans le Fil, hors carte et hors alertes ; elle revient d'elle-même si l'IA ou un autre titre l'établit.
"""
import re
import unicodedata

VIOLENT = ("attack", "terrorism", "armed_conflict")
I = re.I


def _rx(*parts):
    return re.compile("|".join(parts), I)


def fold(text):
    """Texte lisible par les règles : lettres « décoratives » (𝗤𝘂𝗻𝗲𝗶𝘁𝗿𝗮) ramenées à l'alphabet courant, apostrophes unifiées."""
    return " ".join(unicodedata.normalize("NFKC", str(text or "")).replace("’", "'").replace("‘", "'").replace("ـ", "").split())


# ---------------------------------------------------------------- 2. l'acte : verbes et noms d'action violente, par langue
_ACT = _rx(
    # anglais ; v0.216 : Irak (« Mortar shells hit village », « Tribal dispute erupts in Maysan, two killed »)
    r"\b(?:mortar (?:shells?|rounds?|bombs?) (?:hit|struck|land\w*|fell|fall\w*|target\w*|kill\w*|wound\w*)|"
    # v0.223 : Papouasie-Nouvelle-Guinée (« Tribal fight in Enga leaves 12 dead », « Tribal warfare claims 20 lives »)
    r"(?:tribal|clan) (?:disputes?|feuds?|conflicts?) (?:erupt\w*|turn\w* deadly|leaves? \w+ (?:dead|killed|injured))|"
    r"tribal (?:fights?|fighting|warfare|wars?|violence) (?:\w+ ){0,3}?"
    r"(?:erupt\w*|turn\w* deadly|leaves? \w+ (?:dead|killed|injured)|claims? \w+ lives)|"
    # v0.217 : Syrie, Somalie (« Roadside bomb kills three soldiers », « Landmine explosion kills shepherd », « Remnants of
    # war explode, killing two children », « Clan militias clash in Galmudug »)
    r"(?:roadside|car|truck|vehicle-borne) bombs?|"
    # v0.219 : Ghana (« Armed robbers kill bus driver on Kintampo highway »)
    r"armed robbers (?:\w+ ){0,2}(?:kill\w*|attack\w*|shoot\w*|shot|rob\w*|storm\w*|abduct\w*)|"
    r"(?:land ?)?mines? (?:explo\w+|blast\w*|kill\w*|wound\w*|injur\w*)|"
    r"(?:landmine|ordnance|uxo|remnants? of war|war remnants?)s? (?:\w+ ){0,2}(?:explo\w+|blasts?|kill\w*|wound\w*|injur\w*)|"
    r"explod\w+,? (?:killing|wounding|injuring)|sectarian (?:killings?|attacks?|clashes)|"
    r"attack(?:s|ed|ing|ers?)?|ambush\w*|assassinat\w*|assault(?:s|ed)?|storm(?:s|ed) (?:a|the)|raid(?:s|ed|ing)?|shoot(?:s|ing|ings|out)?|shot(?: dead| and (?:killed|wounded|injured))?|gunfire|gunfight|"
    r"open(?:s|ed)? fire|fires? on|stab(?:s|bed|bing|bings)|behead\w*|air ?-?strikes?|air ?raids?|(?:drone|missile|rocket|artillery|mortar|glide bomb|military|air|naval)\S* (?:strikes?|attacks?|fire|hits?)|"
    r"strikes? (?:on|against|hits?|kills?|kill\w*|near|target\w*|in|at|damag\w*|destroy\w*|spark\w*|cut|leave\w*)|(?:israeli|russian|ukrainian|saudi|us|u\.s\.|american|iranian|pakistani|houthi|turkish|syrian|army|coalition) (?:\w+ )?strikes?|"
    r"(?:forces?|army|troops|military|coalition|jets|warplanes|drones?|missiles?|houthis?|militants?|russia|ukraine|israel|iran|pakistan|afghanistan|rsf) (?:\w+ ){0,3}(?:strikes?|struck|hits?|bomb(?:s|ed)|pounds?|target(?:s|ed)|intercept\w*|down(?:s|ed)|launch(?:es|ed)|kill(?:s|ed)?)|"
    r"struck|bomb(?:s|ed|ing|ings|ardment\w*)|shell(?:ing|ed)|suicide bomb\w*|car bomb\w*|grenade\w*|petrol bombs?|cocktail (?:blast|explosion|bomb)\w*|ieds?\b.{0,30}(?:kill|blast|explo)\w*|"
    r"clash(?:es|ed)?|firefights?|gun ?battles?|fighting|battles? (?:in|between|near)|massacre\w*|abduct(?:s|ed|ion|ions)?|kidnap(?:s|ped|ping|pings)?|hostages?|held captive|remain captive|hijack\w*|"
    r"arson(?:ists?)?|set (?:on fire|ablaze)|torched|firebomb\w*|incursions?|invad(?:es|ed)|overr[au]n|captur(?:es|ed) (?:the )?(?:town|village|base|strategic)|repel(?:s|led)?|intercept(?:s|ed|ion)?|shoot(?:s)? down|shot down|"
    r"gunned down|gunm[ae]n|(?:launch\w*|fir(?:es|ed|ing)|test-?fir\w+) .{0,40}(?:missiles?|rockets?|drones?|projectiles?)|(?:explosions?|blasts?|gunshots?|shots) (?:\w+ )?(?:heard|reported|shown|fired|after)|(?:deadly|car|two|several|fresh) (?:explosion|blast)s?|"
    r"(?:re)?(?:takes?|took|captures?|captured|seizes?) (?:\w+ ){0,3}(?:capital|town|city|village|base|airport|checkpoint|russians|soldiers|troops)|destroy(?:s|ed) .{0,40}(?:missiles?|drones?|artillery|system|vehicles?|base|depot)|(?:tanker|ship|vessel|convoy)s? targeted|targeted (?:by|in|with)|drone (?:falls?|fell|crash\w*)|neutrali[sz]e[sd]?|beat back|kidnappers?|cross-border firing|hostile strikes|plant(?:s|ed)? (?:a )?(?:device|bomb)|missile (?:narrowly|test|launch)\w*|"
    r"downed (?:\w+ ){0,2}(?:object|drone|missile|aircraft)|beaten (?:by|as|in)|(?:troops|forces|tanks) (?:enter|storm|push into|advance)\w*|(?:kills?|killed|killing|dead|slain|injur\w+|wound\w+) .{0,60}\b(?:attack|bandits?|terrorists?|militants?|rebels?|insurgents?|troops|missiles?|drones?|blast|explosion|gun\w*|strikes?)|"
    r"(?:bandits?|terrorists?|militants?|rebels?|insurgents?|troops|blast|explosion|bomber|bombs?|vehicles?) .{0,40}\b(?:kills?|killed|killing|abduct\w*|neutrali[sz]\w*)|(?:blast|explosion)s? (?:kills?|leaves?|in|at|near|hits?|rocks?|outside|damag\w*|injur\w*|hurts?))\b",
    # français
    r"\b(?:attaqu(?:e|es|é|ée|és|ent|ant)|attentats?|embuscades?|heurts|frapp(?:e|es|é|ée|ent) |frappes?\b|bombard\w+|fusillades?|tirs? (?:de|d'|sur|à|nourris)|coups de feu|a(?:vait)? ouvert le feu|affrontements?|combats (?:à|entre|autour|dans|pr[èe]s|se)|"
    r"offensive|poignard\w+|attaque au couteau|enlèvements? (?:à|de|d')|enlevé(?:e|s|es)?\b|otages?|massacres?|abattus? par|tués? (?:par balles?|dans)|explosion (?:à|de|d'|dans)|raids? (?:aérien|de|sur)\w*|explosion\b|destruction de .{0,30}(?:drones?|missiles?|équipages)|incendie (?:criminel|qui a visé)|assassin(?:at|é)\w*|"
    r"projectiles? (?:tirés?|tombé\w*|tombent|sont tombés|ont (?:touché|visé))|"
    r"(?:mine|engin non explosé|restes explosifs)\w* (?:a |ont )?(?:explos\w+|tu\w+|bless\w+|fait)|"
    # v0.217 : Mauritanie, Sahel (« des orpailleurs tués par des hommes armés »)
    r"tué(?:e|s|es)? par des (?:hommes|individus) armés|"
    r"hommes armés (?:ont )?(?:tu|attaqu|enlev|tir)\w*|"   # v0.215 : Smara, Mahbès (Sahara occidental)
    # v0.218 : Bénin, Togo, Côte d'Ivoire (« Un engin explosif tue deux militaires à Matéri », « Deux soldats tués par un
    # engin explosif », « Des soldats sautent sur une mine artisanale », « des individus armés non identifiés tuent… »,
    # « Des coupeurs de route tuent deux commerçants ») ; « des coupeurs de route sèment la terreur » reste à prouver
    r"engins? explosifs? (?:improvisés? )?(?:a |ont )?(?:explos\w+|tu\w*|bless\w+|fait|frapp\w+|touch\w+)|"
    r"(?:tués?|blessés?|tuées?|blessées?) (?:par|dans l'explosion d') (?:un |une |des )?(?:engins?|mines?|bombes?)|"
    r"saut(?:e|ent|é|és|er) sur (?:une |un |des )?(?:mines?|engins?)|"
    r"(?:individus|hommes) armés (?:non identifiés |inconnus )?(?:ont )?(?:tu|attaqu|enlev|tir|abatt)\w*|"
    r"coupeurs de route (?:ont )?(?:tu|attaqu|abatt|dépouill|enlev|bless)\w*|"
    # v0.219 : Guinée, Sénégal (« Conflit domanial à Kouroussa : deux morts », « Accrochage entre l'armée et le MFDC ») ;
    # un conflit domanial sans victime (« le conflit domanial devant le tribunal ») reste à prouver
    r"conflits? (?:domani\w+|fonciers?) .{0,40}(?:morts?|tué\w*|bless\w+)|accrochages? (?:entre|avec))",
    # espagnol, portugais, italien
    r"\b(?:nuevos ataques|combates? (?:contra|entre|en)|ataques? (?:armados?|israel\w+|rus[oa]s?|a\b|d[aeo]s?|con|contra|en|deja\w*|nocturno|de|mat\w*|desata)|(?:deja|tras un|en un|em um|num|ao|do) ataque|atac(?:an|aron|ó|a|ada|ado|aram|ou)|atentados?|emboscadas?|tirote(?:o|os|io|ios|an|ado|ados)|balaceras?|bale(?:an|ado|ada|ados|ó)|balead[oa]s?|"
    r"a balazos|asesin(?:an|ado|ada|ados|aron|ó|ato|atos)|matan a|masacres?|secuestr(?:o|os|an|ado|ada|ados|aron|ó)|sequestr(?:o|os|ado|ada|am|aram)|enfrentamientos? (?:entre|en|con|armad)|bombarde(?:o|os|an|aron|ó|io|ios)|"
    r"explosi(?:vos?|ones?|ón) .{0,30}(?:contra|deja|hiere|mata)|con (?:drones|explosivos|granadas?)|granada (?:contra|estaci)|insurgentes (?:matam|raptam|atacam)|ataques? (?:terroristas?)|facadas|esfaque\w+|decapitad\w+|"
    r"attacc(?:o|hi|ato|ano) (?:a|al|in|nel|contro|di|dell|israel|armat)\w*|sparatoria|sparato|colpit[oi]|accoltell\w+|bombardament[oi]|"
    # v0.221 : Brésil, Angola (« seis pessoas são mortas a tiros », « Marginais assassinam três pessoas », « ataque que
    # matou militares », « Comando Vermelho e milícia entram em confronto », « Facção ataca ônibus e incendeia veículos »)
    r"mort[oa]s? a tiros|assassin(?:am|aram|ou|ad[oa]s?)|mat(?:ou|aram|am)|entram em confronto|confrontos? (?:entre|com)|"
    r"incendei(?:a|am|aram|ou)|opera(?:ção|cao) policia(?:l|is) .{0,50}(?:deixa|termina com) .{0,25}mort\w+|"
    # v0.221 : Afrique du Sud (« Cash-in-transit robbery leaves three dead in Boksburg »)
    r"cash-in-transit (?:heist|robbery|attack)s? .{0,30}(?:leaves?|kill\w*|dead|shot)|"
    r"explos(?:ão|ões|ao|oes) .{0,30}(?:mata|matou|deixa|fere|feriu))\b",
    # allemand, néerlandais, scandinave, roumain, serbo-croate, albanais, turc, grec
    r"\b(?:angriff\w*|anschlag\w*|angegriffen|schüsse|schießerei|erschossen|messerangriff\w*|geiselnahme\w*|entführ\w+|beschuss|luftangriff\w*|aanval\w*|aanslag\w*|neergeschoten|skottlossning\w*|skjuten|attentat\w*|angrepp\w*|"
    r"bombardament\w*|atac(?:ul|uri|urile|at) |împușcat\w*|răpit\w*|napad(?:a|i|ima|nut\w*)? |pucnjav\w*|përplasje|sulm\w*|silahlı (?:saldırı\w*|kavga\w*|çatışma\w*)|saldırı(?:da|sında|ya|s[ıi])?\b|çatışma\w*|bıçakl\w+)",
    r"επίθεση\w*|πυροβολ\w+|βομβ\w+ επίθεση|Έκρηξη .{0,90}τραυματ\w+|γάζωσ\w+|μαχαίρω\w+|επιθέσ\w+",
    # russe, ukrainien
    r"\b(?:атак\w+|обстр[іеё]л\w*|удар(?:ил\w*|или|ов|ы)?\b(?! (?:по эконом))|взорвал\w*|подрыв\w*|вибух\w*|застрел\w+|расстрел\w*|перестрел\w*|стрельб\w*|стр[іи]лян\w*|похи(?:тил|щен)\w*|викра(?:л|ден)\w*|уразил\w*|поразил\w*|боестолкновен\w*|столкновени[яй]\w* (?:между|с|в)|напа(?:ли|л|дени)\w*|сбил\w*|збил\w*)\b",
    # somali (v0.217) : explosion, attaque, tirs, enlèvement, combats, bombardement, tué, mine
    r"\b(?:qarax\w*|weerar\w*|toogasho|la toogtay|afduub\w*|dagaal (?:culus|ka dhacay|ku dhexmaray|ka socda)|dagaallo culus|"
    r"duqeyn\w*|lagu dilay|la dilay|miino)\b",
    # hébreu
    r"ירי|נורה|נורו|פיגוע|דקיר\w*|הותקף|תקיפ\w+|תקפ\w*|חטיפ\w*",
    # arabe, persan, ourdou
    r"قصف|غار(?:ة|ات)|هجوم|هجمات|استهدف\w*|يستهدف|تستهدف|استهداف (?:تعزيزات|مواقع|ناقلة)|تفجير انتحاري|انفجار|اشتباك\w*|مقتل|شهيد\w*|شهداء|إطلاق نار|اختطا\w*|خطف|كمين|اغتيال|اعتداء|طعن|مسيّ?ر(?:ة|ات) .{0,30}(?:على|تستهدف)",
    r"سقوط قذا[ئي]ف|قذا[ئي]ف على",   # v0.215 : tirs de projectiles (Smara, Sahara occidental)
    r"اعتراض (?:وتدمير )?(?:صاروخ|صواريخ|مسي?ر|طائر|طاير)\w*",   # v0.223 : Arabie saoudite (missiles et drones interceptés)
    r"انفجار لغم|مخلفات (?:ال)?حرب .{0,20}(?:مقتل|قتل|إصابة|جرح)|"   # v0.217 : Syrie (mines et restes explosifs)
    r"قذائف هاون|قذيفة هاون|(?:نزاع|نزاعات) عشائري\w* .{0,30}(?:قتيل\w*|مقتل|جرحى|جريح\w*|مصرع)",   # v0.216 : Irak
    r"حمله (?:مسلحانه|هوایی|پهپادی|موشکی|انتحاری|به|بر)|حمله ی مسلحانه|حمله‌ی|حملات|تیراندازی|درگیری|ترور\b|بمباران|کشته شد\w*|گروگان|انفجار",
    r"حملے|حملہ|فائرنگ|دھماک\w*|مقابلے|ہلاک|اغوا|شہید",
    # hindi, bengali, amharique, thaï
    r"हमल\w*|गोली\w*|फायरिंग|विस्फोट|धमाक\w*|मुठभेड़|अपहरण|হামল\w*|গুলি\w*|বিস্ফোরণ|অপহরণ|সংঘর্ষ|ጥቃት|ውጊያ|ግጭት|ยิง|ระเบิด|โจมตี",
    # chinois, japonais, coréen
    r"袭击|襲擊|空袭|空襲|炮击|砲擊|枪击|槍擊|爆炸|绑架|綁架|交火|导弹|遇袭|遭.{0,6}(?:袭|攻击)|銃撃|攻撃|襲撃|爆発(?!物)|誘拐|공격|총격|폭발|납치|공습")
# ces mots donnent un thème, pas un acte
_TOPIC_ONLY = _rx(r"\bterror\w*\b", r"إرهاب\w*", r"террор\w*", r"دہشت\w*")

_DEAD = _rx(r"\b(?:kill(?:s|ed|ing)?|dead|deaths?|die[ds]?|injur\w+|wound\w+|hurt|tué\w*|morts?|bless\w+|muert[oea]\w*|herid[oa]s?|fallec\w+|mort[oae]s?|ferid[oa]s?|getötet|verletzt\w*|öldü|yaralan\w*|ölü|yaralı|hayatını kaybetti|τραυματ\w+|"
            r"погиб\w*|ранен\w*|загину\w*|поранен\w*|ucis\w*|rănit\w*)\b", r"زخمی|کشته|قتلى|جرحى|شهيد|مقتل|نפצע|נפגע|死|伤|傷")

# ---------------------------------------------------------------- 1. ce que la phrase raconte d'autre qu'un acte
_JUSTICE = _rx(
    r"\b(?:\d+|\w+) years?(?: in (?:prison|jail))|years in prison|\bjailed\b|\bsentenc(?:ed|es|ing)\b|\bconvict(?:ed|ion|s)\b|\bpleads?\b|\bpleaded\b|\bon trial\b|\btrials? (?:of|for|opens?|begins?|over)\b|\bverdict\b|\bin court\b|\bindict\w*|\bacquitt\w*|\bprosecut(?:ors?|ion)\b|"
    r"\bremand(?:ed)?\b|\bextradit\w+|\bcharged (?:with|over|in)\b|\bfaces? (?:\w+ )?charges\b",
    r"\bcondamn(?:é|ée|és|ées|ation) (?:à|de|pour)|\bans? de (?:prison|réclusion)|\bmois de prison|\bprocès\b|\bjugé(?:e|s|es)? (?:pour|à|devant)|\bcour d'assises|\bréclusion\b|\bmis(?:e|es)? en examen|\bparquet (?:a |antiterroriste |requiert)|\bverdict\b",
    r"\bcondenad[oa]s?\b|\baños de (?:cárcel|prisión|prision)|\bjuicio (?:por|a|contra)|\bsentencia\b|\bimputad[oa]s?\b|\bprisión preventiva|\banos de prisão|\bcondenad[oa]\b|\bjulgamento\b|\bcondannat[oi]|\banni di carcere",
    r"\bverurteilt\b|\bjahre haft|\bvor gericht\b|\bprozess (?:gegen|um)|\bhapis cezası|\bmahkum\b",
    r"\bприговор\w*|\bлет (?:колонии|тюрьмы|лишения)|\bосужд\w+|\bосуди\w+|\bвирок\w*|\bроків (?:тюрми|ув.язнення|в.язниці)|\bсуд (?:признал|вынес|визнав)",
    r"بالسجن|حكم\w* (?:على|ب)|محاكمة|إدانة|محکوم|سزا|عدالت|נידון|שנות מאסר|कारावास|সাজা|判处|判處|有期徒刑|懲役")
_SEIZED = _rx(
    r"\b(?:foil(?:s|ed)?|thwart(?:s|ed)?|plot(?:s|ted|ting)?|defus(?:es|ed)|seiz(?:es|ed|ure)|recover(?:s|ed)?|bust(?:s|ed)?|dismantl\w+|disarm\w*|cache|hideouts?)\b",
    r"\b(?:déjou\w+|démantel\w+|démantèl\w+|saisi(?:e|es|s)?\b|désamorc\w+|neutralisation d)", r"\b(?:frustr(?:an|ó|ado)|incaut\w+|decomis\w+|desactiv\w+|desarticul\w+|apreend\w+|sequestrat[eio] armi)",
    r"إحباط|ضبط|تفكيك|العثور على|ابطال|خنثی|کشف و ضبط|обезвред\w+|знешкод\w+|изъя\w+|предотвра\w+|回収|查获|缴获")
_ORDER = _rx(
    r"\b(?:sustain|intensify|maintain|increase|step up|keep up) (?:the )?(?:pressure|offensive|operations?|tempo|momentum)\b", r"^(?:[\w.'-]+ ){1,8}?(?:urg(?:es|ed)|charg(?:es|ed) (?:troops|officers|soldiers|personnel)|task(?:s|ed) (?:troops|officers|soldiers)|direct(?:s|ed) (?:officials|troops|police)|"
    r"vow(?:s|ed)?|pledg(?:es|ed)|prais(?:es|ed)|commend(?:s|ed)?|hail(?:s|ed)?|assur(?:es|ed)|reassur(?:es|ed)|brief(?:s|ed)?|names?|lists?|meets?|visit(?:s|ed)?|plead(?:s|ed) for|calls? (?:for|on)|appeals? (?:for|to))\b",
    r"\b(?:to|tells?|told|orders?|ordered) (?:the )?(?:troops|soldiers|commanders|officers)\b.{0,40}$", r"\b(?:brief(?:s|ing)?) on\b|\blawyers? urge|\b(?:will )?stay united\b|\bfull list\b|\bterror(?:ist)? groups? .{0,30}\bis fighting\b",
    r"\bse pronuncia\b|\bpide(?:n)? (?:justicia|seguridad|refuerz)|\bqueremos decir\b|\bno puede normalizar\b|\bdemande(?:nt)? (?:justice|des comptes)|\balerte sur\b|\bappelle(?:nt)? (?:à|au)\b|تدعو|يدعو|بيان بشأن|للبحث في|قلق ")
_FEAR = _rx(
    r"\bspeculation\b|\bmay be planning\b|\bcould (?:attack|strike|invade|target)\b|\bfears? of\b|\bsuspects? .{0,40}\bplane entered\b|\bpreparing (?:a|new|for)\b|\bexpected\b.{0,20}$|\bhighly likely\b.{0,3}$|\bthreat(?:s|ens|ened)? (?:to|of)\b|\bbomb threats?\b|\bwarn(?:s|ed|ing) (?:of|about)\b",
    r"\bla crainte\b|\bcraintes? d\w+|\bmenace(?:nt)? (?:de|d')|\bversiones de un ataque|\bamenaz\w+ (?:de|con)\b|\btemor(?:es)? (?:a|de)\b|\bгот(?:овят|овит|овять|овить|овлят|ують|ує)\b|揚言|佯稱|تصاعد (?:المواجهة|التوتر)|\bam crezut\b")
_HOAX = _rx(r"\bfalse (?:alarm|flag|report)|\bhoax\b|\bprank\b|\bfake (?:kidnap|attack|bomb)|\bno (?:attack|shooting) (?:took place|happened)|\bfausse alerte\b|\bfaux (?:attentat|enlèvement)|\bfingi\w*|\bautosecuestro|\bfals[oa] (?:secuestro|alarma|amenaza)|\bfalso sequestro|\bpå skoj\b|\buydurma\b|"
            r"危険性なし|\bрозыгрыш|לעשות צחוק")
_PAST = _rx(
    r"\b(?:the day after|years? (?:after|ago|since|on)|anniversary|commemorat\w+|remember\w*|survivors?|memorial|aftermath|recall(?:s|ed)?|in the wake|who was|what we know|footage from 20\d\d|under scrutiny|weeks? after|days? after|months? after|restored .{0,60}after|still shut down)\b",
    r"\b(?:lendemain de|ans après|commémor\w+|rescapé\w*|anniversaire|recuerd\w+|aniversario|conmemor\w+|sobreviviente\w*|años (?:de|del|después)|tiñó|ferozes? combates? naval|combate naval|othersinvasi)\b|\bRecuerdos de\b|بعد از حمله|روایت|на следующий день после|後遺症")
_AFTER = _rx(r"\b(?:transfers? (?:the )?(?:injured|wounded)|police (?:sergeant|officer) on leave|on leave after|identif(?:y|ies|ied) (?:the )?(?:suspect|those|victims?)|police form sit|(?:attends?|attended|held|hold) (?:the )?funerals?|autopsy|refut\w+|lift(?:s|ed) .{0,30}curfew|clos(?:es|ed) case)\b|دستگیری عاملان|\bprobe incident\b")
_ANIMAL = _rx(
    r"\b(?:hippo\w*|leopards?|snow leopards?|lions?\b(?! (?:gate|group))|tigers?|elephants?|crocodiles?|alligators?|sharks?|bears?\b(?! (?:the|arms|down))|wol(?:f|ves)|hyenas?|(?:stray |pack of .{0,12})?dogs?|bees?|wasps?|snakes?|monkeys?|bulls?|boars?) (?:\w+ ){0,2}(?:attack\w*|maul\w*|bit(?:e|es|ten)|kill\w*|charg\w+|gor\w+)",
    r"\b(?:attack(?:ed)?|maul(?:ed|ing)|bitten|killed|gored) by (?:a |an |the )?(?:\w+ ){0,2}(?:hippo\w*|leopard|lion|tiger|elephant|crocodile|alligator|shark|bear|wolf|hyena|dogs?|bees?|snake|bull|boar)\b",
    r"\bhipop[óo]tam\w+|\babeilles\b|\babejas\b|\bfrelons?\b|\b(?:atacad[oa]s?|mordid[oa]s?|ataques?) (?:por|de) (?:un |una |uns? )?(?:perr\w+|oso|tibur[óo]n|cocodrilo|caimán|jaguar|puma|c[ãa]o|c[ãa]es|cachorro|onça|tubar[ãa]o|toro)|\b(?:attaque|attaqué\w*) (?:de|d'|par) (?:un |une |des )?(?:chiens?|loups?|requins?|ours|crocodiles?|hippopotame|lion)",
    r"\begërsira\w*|حمله (?:سگ|پلنگ|گرگ|خرس|کوسه)|هجوم (?:كلاب|كلب|ذئب|أسد)|укус\w* собак|напа\w+ (?:собак|медвед|волк)\w*|熊に襲|कुत्त\w+ (?:का|के) हमल\w*|तेंदु\w+")
_SPORT = _rx(r"\b(?:half-time|full-time|stoppage time|kick-?off|goalkeeper|striker|premier league|la liga|champions league|\w+ v \w+ live|scores?\b.{0,20}\bgoals?|yacht\w*|sydney to hobart|regatta|lutteurs?|wrestl\w+|boxing|knockout|ufc|mma|match(?:es)?\b.{0,30}\b(?:win|draw|beat)|"
             r"journée .{0,30}(?:lutte|championnat|ligue)|se qualifient|delantero|lautaro|fichaje|transfer window|derby|mercato)\b")
_CRASH = _rx(
    r"\b(?:helicopters?|planes?|aircraft|jets?|airplanes?|airliners?|gyrocopters?)\b(?:\W+\S+){0,4}?\W+(?:crash(?:es|ed)?|went down|goes down|crash-?land\w*)|\bcrash (?:of|landing)|\b(?:helicopter|plane|air|aircraft|jet) crash\b|\bcrash d[eu'](?:\s?un)? ?(?:avion|hélicoptère)\w*|\b(?:hélicoptère|avion)\b.{0,30}\b(?:s'écrase|s'est écrasé|crash)|"
    r"\b(?:helicóptero|avión|avioneta|helicoptero|avião)\b.{0,30}\b(?:se estrell\w+|cae|cayó|cai|caiu|accident\w+)|\baccidente aéreo|\b(?:hubschrauber|flugzeug)\w*.{0,20}\b(?:abgestürzt|absturz)|\bкрушени\w+|\b(?:вертол[её]т|самол[её]т|гелікоптер|літак)\w* .{0,20}(?:разбил|упал|розбив|впав)\w*|تحطم (?:مروحية|طائرة)|سقوط (?:مروحية|بالگرد|هواپیما|طائرة عسكرية)|坠毁|墜落",
    r"\b(?:bus|truck|car|vehicles?|train|lorry|rickshaw|motorcycle)\b.{0,40}\b(?:overturn\w*|collision|collid\w+|head-on|ploughs?|plows?)|\bhead-on collision|\btrain-vehicle collision|\bkaza(?:sı|da)?\b.{0,20}(?:otobüs|kamyon)")
_SHOT_DOWN = _rx(r"\b(?:shot|shoot|brought) down|\bdowned\b|\babatt\w+|\bderrib\w+|\bhit by\b|\bmissile\b|\bram(?:s|med|ming)?\b.{0,20}(?:crowd|pedestrian)|\battack\w*|\bfusill\w+|إسقاط|سбит|збит\w*|击落")
_NATURE = _rx(r"\bpluies? (?:diluviennes?|torrentielles?)|\btorrential rains?|\bflash floods?|\blluvias torrenciales|\bstruck by lightning|\bearthquake (?:hits|strikes|kills)")
_FIREWORK = _rx(r"\bfireworks?\b|\bfeux? d'artifice|\bpirotecni\w+|\bfuegos artificiales|\bfogos de artif|πυροτεχν\w+|\bfeuerwerk\w*|фейерверк\w*|مفرقعات")
_CYBER = _rx(r"\bcyber ?-?\w*|\bransomware|\bdata breach\w*|\bmalicious script|\bhack(?:ed|ers?|ing)\b|\bpirat(?:age|és?) informatiq\w*|\bciberataqu\w*")
_WORK = _rx(r"\bişten at\w+|\bfronde de militants|\bnomination de\b|\bescapes? .{0,30}custody\b|\bcustody, recaptured\b")

# (nature, motif affiché, règle, un acte daté dans la même phrase l'emporte-t-il ?)
FRAMES = [("animal", "attaque d'animal", _ANIMAL, False), ("sport", "sport", _SPORT, False), ("hoax", "fausse alerte ou mise en scène", _HOAX, False),
          ("justice", "procès ou condamnation, pas un nouvel acte", _JUSTICE, True), ("seized", "saisie ou projet déjoué, sans attaque", _SEIZED, True),
          ("order", "consigne, réaction ou prise de parole", _ORDER, True), ("fear", "crainte, menace ou hypothèse", _FEAR, True),
          ("after", "suites d'un fait connu", _AFTER, True), ("past", "retour sur un fait passé", _PAST, True), ("other", "sans rapport avec un acte violent", _WORK, False)]
HORS_SUJET = {"attaque d'animal", "sport", "sans rapport avec un acte violent"}
UNPROVEN = "acte non établi (un mot ne suffit pas)"
MOTIFS = ({why for _, why, _, _ in FRAMES} | {UNPROVEN}) - HORS_SUJET
# acte daté : un verbe d'action accompli AVEC son effet, ou un bilan ; « killed », « hits », « deja 3 heridos »
_DONE = _rx(r"\b(?:intercept(?:s|ed)|detonaron|gunm[ae]n|kill(?:s|ed)?|remain captive|beaten|shot dead|gunned down|injur(?:es|ed|ing)|wound(?:s|ed|ing)|abduct(?:s|ed)|kidnapped|attack(?:s|ed)\b(?! on)|open(?:s|ed) fire|struck|hits?|storm(?:s|ed)|ambushed|repel(?:s|led)|clash(?:es|ed)?|damag(?:es|ed|ing)|destroy(?:s|ed)|stabbed|"
            r"tue(?:nt)?|tués?|blessés?|fait \d+ morts?|visé|visent|frappe(?:nt)?|dej(?:a|an|ó)|mat(?:a|an|ó|am|aram|ou)|hier(?:e|en|ió)|atac(?:an|ó|aron|a)|muert[oe]s?|deix(?:a|am|ou)|raptam|uccis\w*|öldü|yaralandı)\b", r"استهدف|مقتل|زخمی شد|کشته شد|ہلاک|погиб|уразил|поразил")
_ORDER_HARD = _rx(r"\b(?:sustain|intensify|maintain) (?:the )?pressure\b|\bfull list\b|\bbrief on\b|\bplead(?:s|ed) for\b")


def texts(e):
    """Ce que l'on sait de la fiche : titre d'origine et traduction (le fait annoncé), puis chapeau et autres titres (en appui)."""
    main = [fold(x) for x in (e.get("title_en"), e.get("title")) if x]
    more = [fold(e.get("snippet"))] + [fold(s.get("title")) for s in e.get("sources") or []]
    return main, [x for x in more if x and x not in main]


def _done(t):
    return bool(_DONE.search(t))


def nature(e):
    """(clé, motif) de ce que la phrase raconte quand ce n'est pas un acte violent, sinon None."""
    main, _ = texts(e)
    for key, why, rx, fresh in FRAMES:
        for t in main:
            m = rx.search(t)
            if not m:
                continue
            if fresh and not _ORDER_HARD.search(t):
                rest = t[:m.start()] + " " + t[m.end():]
                # justice : le verbe d'acte décrit le crime jugé, pas un fait nouveau ; il faut un second fait séparé (« ; », « : »)
                if key == "justice":
                    if any(_done(p) and _ACT.search(p) and not rx.search(p) for p in re.split(r"[;:]", t)):
                        continue
                elif _done(rest) and _ACT.search(rest):
                    continue
            return key, why
    return None


def accident(e):
    """Catégorie réelle d'une fiche « violente » qui raconte un accident, une catastrophe ou un piratage ; None sinon."""
    main, more = texts(e)
    both = " | ".join(main)
    if _CRASH.search(both) and not _SHOT_DOWN.search(both) and not any(re.search(r"\bshot down|\bdowned by|abattu", t, I) for t in more):
        return "infrastructure"
    if _FIREWORK.search(both) and not re.search(r"\battack|\bthrown at|\bagainst\b", both, I):
        return "infrastructure"
    if _NATURE.search(both):
        return "flood"
    if _CYBER.search(both) and not _DEAD.search(both):
        return "cyber"
    return None


def prouve(e):
    """La fiche dit-elle qu'un acte violent a eu lieu ? Titre d'abord ; le chapeau ne compte que s'il décrit un acte accompli."""
    main, more = texts(e)
    if any(_ACT.search(t) for t in main):
        return True
    return any(_ACT.search(t) and _done(t) for t in more)


def refus(e):
    """Motif « Fil seulement » d'une fiche de presse violente dont l'acte n'est pas établi, sinon None (veille/triage.py)."""
    if e.get("category") not in VIOLENT or accident(e):      # accident, crue, piratage : reclassé par fait.run, pas refusé
        return None
    n = nature(e)
    if n:
        return n[1]
    if "ai" in (e.get("tags") or []) and e.get("physical") is True:
        return None
    return None if prouve(e) else UNPROVEN
