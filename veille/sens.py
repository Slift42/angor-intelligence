"""Le sens du mot (v0.224, état des lieux du 01/01/2027) : un mot de sûreté employé pour autre chose.

    « Pour leur dernier soir, il frappe son ex-compagne »            n'est pas une frappe militaire
    « Noche de terror en Celaya: asesinan a un conductor »           est un homicide, pas un attentat
    « A romper una sequía de 19 años ante el Barcelona »             est du football
    « Persecución y secuestro de una tonelada de marihuana »         est une saisie
    « Protests in Kathmandu against US strikes on Cuba »             est une manifestation, pas une grève
    « How terror, economic turmoil… reshaped politics in 2026 »      est une rétrospective
veille/acte.py demande la preuve de l'acte aux seules fiches violentes. Ce module couvre TOUTES les familles, avec trois réponses :
- refus(e)     : (statut, motif) quand le titre ne rapporte pas un incident ; « noise » = hors sujet, « context » = Fil seulement ;
- categorie(e) : la bonne famille quand le fait est réel mais mal rangé (accident de car, bousculade, incendie, frappe, homicide) ;
- titre_nu(t)  : pour press.classify, les mêmes règles sur un titre seul, avant tout regroupement.
Un titre qui dit AUSSI un fait daté (bilan, acte accompli) garde sa place, sauf pour les sens figurés (sport, culture, nom propre).
"""
import re

from . import acte

I = re.I


def _rx(*parts):
    return re.compile("|".join(parts), I)


# ------------------------------------------------------------------ 1. hors sujet : sens figuré, nom propre, vie privée
FIGURE = [
    ("sens figuré (sport)", _rx(
        r"\b(?:romper|cortar|acab\w+|termin\w+|pone fin a|ends?|ended|break\w*|snap\w*|met fin à|mettre fin à|beendet\w*) .{0,25}\b(?:sequía|sequia|racha|drought|sécheresse|disette|durststrecke|jejum)\b.{0,40}"
        r"\b(?:ante|contra|frente|años|goals?|wins?|title|trophy|victor\w+|buts?|gegen|título|derbi)\b",
        r"\b(?:goal|title|trophy|scoring|winless|points?) droughts?\b|\bsequía (?:goleadora|de (?:goles|títulos|victorias|triunfos))|\bdisette\b",
        r"\b(?:late|early|stunning|superb|stoppage-time|injury-time|first-half|second-half|last-gasp|winning|dramatic|long-range|opening|brilliant|\w+'s) strikes?\b.{0,40}\b(?:takes?|seals?|sinks?|gives?|earns?|wins?|lifts?|secures?|hands?|sends?|rescues?|glory|united|city fc|top of)\b",
        r"\bblitzboks?\b|\bsevens season\b|\bman city\b|\bman utd\b|\bfan protest\b|\b\d+ minuten blackout\b|الرابطة الثانية|لیگ برتر|الدوري|\b(?:vence|vencem|empata) \w+ no \b",
        r"\bstrike (?:deal|a deal|agreement|balance|gold)\b|\bcoalition deal\b|\bstrike (?:partner|force returns|rate|duo)\b|\b(?:run|ran|runs|running) riot\b|\b(?:united|city|rovers|wanderers|fc|cf|afc)\b.{0,40}\b(?:victory at|ladder|table|relegation|play-?offs?)\b",
        r"\b(?:campanadas taurinas|corrida de toros|matador|torero|alternativa taurina|novillad\w+|plaza de toros|toreo)\b",
        r"\b(?:yacht race|regatta|grand prix|marathon|premier league|la liga|ligue [12]|serie a|bundesliga|champions league|nba|nfl|mlb|ufc|boxing|rugby|cricket|wicket\w*|innings)\b(?!.{0,80}\b(?:killed|dead|morts?|tué\w*|injured|blessé\w*|stampede|bomb\w*|explosi\w+)\b)")),
    ("sens figuré (politique, langue)", _rx(
        r"\bread\w* (?:\w+ ){0,3}?(?:the )?riot act\b|\briot of colou?r", r"\b(?:the )?troubles (?:bereaved|victims|legacy|pensions?|payments?|era|memorial)\b|\blong-awaited payments to troubles",
        r"\b(?:political|diplomatic|media|perfect|twitter|social media|legal) (?:storm|earthquake|tsunami|firestorm)\b|\b(?:tempête|ouragan|séisme|tsunami) (?:politique|médiatique|judiciaire|diplomatique)|\b(?:tormenta|terremoto|huracán|tsunami) (?:polític[oa]|mediátic[oa]|perfecta|judicial)",
        r"\b(?:avalanche|avalancha|flood|floods|tsunami|inondation|lluvia|deluge|déluge|wave|landslide) (?:de|d'|of) (?:\w+ )?(?:criti\w+|críticas|complaints?|quejas|plaintes|messages?|mensajes|requests?|pedidos|votes?|votos|support|memes?|émotions?|fake\w*|inscriptions?|demandes|réactions?|reacciones|tributes?|hommages|denuncias|applications|imports?|produits|trucks|cars|orders)\b",
        r"\b(?:targets?|predict\w*|promis\w*|expects?|secur\w*|won|wins?|by a|in a|deliver\w*|for) (?:\w+ ){0,3}?landslide\b(?! (?:kills?|hits?|buries|blocks?))|\blandslide (?:win|victory|for|re-?election|defeat|majority)\b|\bvictoire écrasante\b",
        r"\bribut-ribut\b|\b(?:residents?|youths?|protesters?|supporters?|traders|students|fans|crowds?|mob|party members|agberos) storm(?:s|ed|ing)?\b|\bstorm(?:s|ed|ing)? (?:the )?(?:inec|stage|pitch|assembly|secretariat|offices?|parliament)\b",
        r"\bstorm(?:s|ed|ing)? (?:out of|off stage|to (?:victory|power|the top))\b|\bstorm over\b|\btake by storm\b|\b(?:calm before|weather) the storm\b",
        r"\bcolapso? (?:judicial|sanitario|del sistema|administrativo|mental|nervioso)\b|\bcolaps\w+ (?:judicial|los juzgados)|\bcollapse of (?:the )?(?:talks|deal|coalition|company|bank|currency|brand|chain|retailer|party|case|trial)\b|\b(?:career|marriage|market|share price|currency) collapse",
        r"\b(?:linnaosavanem|veokite tulva|autovloed)\b|\bdrink-driving\b.{0,30}\bblitz\b|\bblitz\b.{0,30}\b(?:drink-driving|arrest\w*|inspection\w*|tax)\b", r"\bbomb cyclone of\b|\bbombe (?:politique|médiatique)|\bbombazo\b|\bexplosive (?:report|interview|testimony|book)\b")),
    ("culture, loisirs ou nom propre", _rx(
        r"\bcoups? de c[œo]e?ur\b|\blibraires?\b|\b(?:films?|movies?|séries? (?:télé|tv)|netflix|box[- ]office|trailer|novela|telenovela|roman|novel|album|bande dessinée|exposition|festival|concerts?|playlist|videojuego|video game|podcast|opéra|théâtre|comédie)\b(?!.{0,90}\b(?:killed|dead|morts?|tué\w*|muert\w*|injured|blessé\w*|herid\w*|attack\w*|attaque\w*|shooting|fusillade|stampede|collapse\w*|effondr\w*|evacu\w*|évacu\w*)\b)",
        r"\b(?:kladionic\w*|casino|hôtel|hotel|bar|restaurant|café|club|parking|boîte)\b[^.]{0,15}[„“«\"](?:volcan\w*|vulkan|tsunami|tornado|cyclone|storm)[“”»\"]", r"\bexploding (?:kittens|snap)\b",
        r"\b(?:horoscope|horóscopo|recette|receta|lotería|loterie|lottery|euromillions|sudoku)\b")),
    ("violence privée", _rx(
        r"\b(?:frappe|frappait|a frappé|gifle|roue de coups|violente|menace|poignarde)\b (?:\w+ ){0,2}?(?:son|sa|ses|leur) (?:ex|ex-\w+|femme|compagne|compagnon|épouse|époux|mari|petite amie|conjointe?|fils|fille|enfants?|mère|père|frère|sœur)\b",
        r"\b(?:golpe[aó]|agredi[óo]|agrede|amenaz[aó]) a su (?:ex|esposa|pareja|mujer|novia|hij[oa]|madre|padre)\b|\b(?:hit|hits|beat|beats|punched|slapped|assaulted) (?:his|her) (?:ex|wife|girlfriend|husband|boyfriend|partner|son|daughter|mother|father)\b",
        r"\b(?:violences? (?:conjugales?|intrafamiliales?)|domestic (?:violence|abuse) (?:case|charge)s?|violencia (?:de género|intrafamiliar|doméstica))\b")),
    ("saisie ou trafic, pas un enlèvement", _rx(
        r"\bsecuestr\w+ (?:de |más de |de más de |casi |cerca de |unos |unas |\d[\d.,]* )*(?:una |un )?(?:tonelad\w*|kilos?|kg|dosis|plantas?|marihuana|cocaína|droga\w*|estupefaciente\w*|armas?|municion\w*|mercadería\w*|cigarrillo\w*|celular\w*|veh[íi]culos?|motos?|dinero|contrabando)\b",
        r"\bsequestr\w+ (?:\w+ ){0,3}?(?:chili|kg|tonnellat\w+|cocaina|droga|hashish|armi|beni|merce)\b", r"\b(?:quintal|toneladas?|kilos?) de (?:marihuana|cocaína|metanfetamina|hachís|fentanilo)\b.{0,40}\b(?:ocult|escond|hall|incaut|decomis)\w*|\bhallan cerca de \d+ kilos\b")),
]
# ------------------------------------------------------------------ 2. Fil seulement : vrai sujet de sûreté, mais pas un incident du jour
FIL = [
    ("rétrospective ou bilan de l'année", _rx(
        r"\b20\d\d (?:wrapped|in review|in pictures|recap|at a glance)\b|\byear in review\b|\blooks? back (?:on|at)\b|\blooking back\b|\b(?:reshaped|shaped|defined|marked|changed) .{0,50}\bin 20\d\d\b|\b(?:biggest|top|key) (?:\w+ )?(?:stories|events|moments|news) of (?:20\d\d|the year)\b",
        r"\b(?:bilan|rétro(?:spective)?|résumé|revue) (?:de |de l'année |annuel )?(?:20\d\d)\b|\bfaits marquants\b|\b(?:temps forts|moments forts|images) de (?:l'année|20\d\d)\b|\bl'année 20\d\d (?:en|vue)\b|\bce qui a marqué\b",
        r"\b(?:resumen|balance|repaso|recuento|lo más) (?:de |del |anual |del año )*(?:20\d\d|año)\b|\b(?:noticias|hechos|sucesos) (?:más \w+ )?(?:de(?:l)? )?(?:20\d\d|año)\b|\bretrospectiva\b|\baño en (?:imágenes|fotos)\b|\bdespide 20\d\d\b",
        r"\bjahresrückblick\b|\bbilanz (?:für )?20\d\d\b|\brückblick\b|\bretrospettiva\b|\bl'anno in\b|\banul 20\d\d\b|\bitogi 20\d\d|\bитоги 20\d\d|\bhighlights of 20\d\d\b|\byears? of (?:rare|war|terror|violence)\b.{0,30}\bin 20\d\d\b|\bultrapassa \S+ mortos\b.{0,80}\bdeslocados\b")),
    ("suites judiciaires ou enquête", _rx(
        r"\b(?:sues?|sued|suing|lawsuits?|class action|wrongful death|settlement (?:with|over)|files? (?:a )?complaint|inquest|parole|clemency|frees? \w+ \w+ after|walks free|exonerat\w+)\b",
        r"\b(?:querella|demanda(?:n|rá)? (?:a|contra|al)|reconstrucción (?:judicial|del crimen)|según la reconstrucción|imputaron|formaliza\w*|prisión domiciliaria|libertad condicional|audiencia (?:de|judicial))\b",
        r"\b(?:porte plainte|plainte contre|demande de mise en liberté|remise? en liberté|libération conditionnelle|sort(?:i|ie|is)? de l'hôpital|audience|reconstitution|comparution|commission d'enquête|commission de qualification)\b",
        r"\bermittelt zu\b|\bermittl?ung\w* (?:gegen|zu|wegen)\b|\bbundesanwaltschaft\b|\bstaatsanwalt\w*\b.{0,30}\b(?:ermittelt|klage|erhebt)|\bклятв\w*|\bдело о\b|\bуголовное дело\b|\bмассмурд\b")),
    ("projet, pas un acte", _rx(
        r"\banschlagsplän\w*|\banschlagspl[aä]n\w*|\bgeplante\w* anschl[aä]g\w*|\b(?:attack|terror|bomb|assassination|murder) plots?\b|\bplans? (?:to|for an?) (?:attack|offensive|bomb|assassinate)\b|\bplan(?:ned|ning|s) (?:an? |to )?(?:\w+ )?(?:offensive|attacks?|assault|strikes?)\b(?! (?:kill|hit|leaves))",
        r"\bprojets? d'(?:attentat|attaque|assassinat)\b|\bplanifi\w+ (?:un |une |des )?(?:attentat|attaque)\w*|\b(?:planea\w*|planeó|plane(?:aba|aban)|preparaba\w*) (?:un |una |el )?(?:atentado|ataque|asesin\w+)|\bplanejav\w+ (?:um )?(?:ataque|atentado)",
        r"תכנן (?:מגה )?פיגוע|תכננו|خطط\w* (?:ل|لتنفيذ)|يخطط|كان يخطط|هل تستعد لهجوم|готовил\w* (?:теракт|взрыв)|планирова\w+ теракт")),
    ("démenti ou absence de fait", _rx(
        r"\b(?:denies|denied|deny|dismiss(?:es|ed)?|rejects? (?:claims?|reports?)|rules? out|ruled out|debunk\w*|no evidence of|no cases? of|no active (?:cases|outbreak))\b", r"\b(?:dément(?:ent|i)?|réfute|écarte la piste|aucun cas|pas de (?:cas|victime) de|hors de danger)\b",
        r"\b(?:niega\w*|desmient\w*|descarta\w*|no (?:tiene|hay|se registran|registra) (?:focos|casos|brotes|riesgo)|nega (?:que|ter)|desmente)\b", r"هیچ (?:گونه )?(?:حمله|اصابت|انفجار)|تکذیب|(?:ينفي|تنفي|نفى|نفت) |لا صحة|спростов\w+|опроверг\w+|заперечу\w+")),
    ("crainte, prévention ou projet de travaux", _rx(
        r"\bdans la crainte (?:de|d')|\bcraint(?:e|ent|es)? (?:de|des|d'|une|un)\b|\b(?:están|están) expuestos? a\b|\bexposé(?:e|s|es)? (?:au risque|à un risque)|\bat risk of\b|\brisk of (?:flood\w*|landslide\w*|drought)\b|\bsimulacros?\b|\b(?:disaster|earthquake|tsunami|evacuation|fire) drills?\b|\bexercice d'évacuation\b",
        r"\b(?:flood|drought|disaster|fire) (?:control|defen[cs]es?|prevention|insurance|mitigation|preparedness|project|plan|resilience|management|barriers?|funding|relief fund|recovery fund)\b|\banti-?inond\w+|\bprévention des (?:inondations|risques)|\bprevención de (?:inundaciones|incendios|desastres)",
        r"\b(?:kaji|rencana|bangun|pembangunan|kendalikan|antisipasi|cegah|atasi|normalisasi|proyek)\b.{0,50}\b(?:banjir|longsor|kekeringan)\b|\b(?:banjir|longsor)\b.{0,40}\b(?:dikendalikan|dicegah|proyek)\b",
        r"\bdid not (?:have|hold)\b.{0,20}\bdrills?\b|\bamenaza con\b|\bwarns? it will (?:attack|strike|target)\b|警告将袭击|警告將襲擊|\bamid drought asks\b|\basks? (?:collectors|officials|departments)\b")),
    ("secours, aide ou remise en état", _rx(
        r"\b(?:campaña|colecta) (?:para|de) (?:donar|ayuda|donaciones)\b|\b(?:donation|fundrais\w+|relief (?:materials?|supplies|goods|fund|items)|federal intervention|compensation|aid) (?:\w+ ){0,4}?(?:for|to) (?:\w+ ){0,4}?victims\b|\b(?:donat\w+|distribut\w+|facilitat\w+|hands? over|present\w*) .{0,50}\bvictims\b",
        r"\b(?:restores?|restored|restoring|resum\w+|back (?:online|on)|rétabli\w*|restablec\w+|normaliz\w+|reabr\w+|reopen\w*|восстанов\w+|відновл\w+)\b(?!.{0,60}\b(?:killed|dead|morts?|heurts|clash\w*)\b).{0,60}\b(?:supply|power|heat|water|service|road|traffic|électricité|courant|agua|suministro|electricidad|circulation|электро\w*|подач\w+|тепл\w+)\b",
        r"\b(?:état de )?catastrophe naturelle (?:après|reconnu\w*|pour)\b|\bnouvel état de catastrophe\b|\breconnaissance de l'état de catastrophe\b|\b(?:perdió todo|reconstruyó su vida|rebuil(?:t|ding) (?:his|her|their) (?:life|lives|home))\b|\bban khắc phục\b")),
    ("étude, recherche ou avis", _rx(
        r"\b(?:study|studies|researchers?|scientists?|survey|laborator\w+|étude|chercheurs?|estudio|investigadores|científicos|laboratorio|pesquisador\w*|studie|forscher\w*|parásito|root (?:cause )?of|how to|tips (?:to|for)|conseils pour|consejos para)\b(?!.{0,80}\b(?:killed|dead|evacuat\w+|attack\w*|shot|contaminated|infected)\b)",
        r"\((?:i|ii|iii|1|2)\)\s*$|\bopinion\b\s*[:|]|\b(?:editorial|op-ed|tribune|columna|análisis|analysis|explainer|explained|décryptage)\b\s*[:|?]|\bwhat .{3,70} (?:could|would|might) mean\b|\bqu'est-ce que\b|\bentretien\b|\binterview\b")),
    ("destin d'une personne, pas un incident", _rx(
        r"\b(?:hospitalizado|hospitalisé|hospitalised|hospitalized) (?:por|pour|with|for) (?:dengue|covid|malaria|grippe|flu)\b|\bjurará al cargo\b|\bbereaved (?:parents?|family|families)\b|\bparents speak out\b|\bdoctors missed\b|\bdémission d[eu]\b|\bresign(?:s|ed|ation)\b(?!.{0,40}\bprotest)|\b(?:dimite|renuncia) (?:el|la|tras)\b",
        r"\bhermano de pablo escobar\b|\b(?:sole survivor|unique survivant\w*|único sobreviviente)\b.{0,50}\b(?:dies|died|décéd\w+|muri[óo]|meurt)\b|\bfaces .{0,20}\bthreat over\b")),
    ("lutte contre le crime : annonce ou actualité en continu", _rx(
        r"^en vivo\b|\ben direct : (?:sécurité|guerre)\b|\b(?:exige|pide|solicita|demande) (?:al|a la|au|à la) (?:senado|congreso|gobierno|sénat|gouvernement)\b|\bseñaló a su propio hijo\b")),
    ("mobilisation annoncée, levée ou commentée", _rx(
        r"\b(?:calls? off|called off|suspends?|suspended|ends?|postpones?) (?:the |their |its |a )?(?:\S+ ){0,3}?(?:strikes?|protests?|boycott)\b|\b(?:strikes?|protests?|boycott) (?:called off|suspended|averted|postponed)\b|\b(?:bid|deal|talks|promise\w*) to (?:end|avert)\b",
        r"\b(?:to|will|plans? to|set to|vows? to|threaten\w* to) (?:stage (?:a )?|hold (?:a )?|launch (?:a )?|join (?:a )?)?(?:\w+ )?(?:protest|strike|rally|demonstrate|march)\b|\b(?:strike|protest|walkout) (?:notice|threat|ballot|call)\b|\bextend\w* support to\b|\btakes? (?:a )?swipe at\b",
        r"\b(?:lodg|fil)\w+ (?:a )?(?:formal |diplomatic |official )?(?:protest|complaint)\b|\bdéposent? plainte\b|\b(?:ameaça|amenaza|menace|préavis) de (?:greve|huelga|grève)\b|\blèvent? (?:leur |la )?(?:grève|mot d'ordre)\b|\blevantan? (?:la |el )?(?:huelga|paro)\b|\bwill .{0,40} demonstrieren\b",
        r"\b(?:post-election|electoral) violence\b.{0,20}$|\bworry about\b|\b(?:violences basées sur le genre|gender-based violence)\b|\bpotest\w* (?:judge|referee)\b|\bprotest\w* .{0,20}\b(?:referee|red card|tarjeta|torcida)\b|\bsob protesto da torcida\b")),
    ("prévision ou vigilance saisonnière", _rx(
        r"\b(?:senamhi|inmet|imd|pagasa|météo-france|smn|ideam) (?:prevé|prevê|pronostica|forecasts?|predicts?)\b|\brisque (?:marqué|fort|limité)\b.{0,20}\b(?:alpes|pyrénées|massif\w*)\b|산불 조심|\bprière\w* (?:collective|rogatoire)\b|\bley seca\b|\bdry (?:law|january)\b|\b(?:prices?|cultivation|crops?) (?:rise|hit|affected) (?:amid|by) drought\b")),
    ("argent, aide ou politique publique", _rx(
        r"\b(?:\d[\d.,]* ?)?(?:millions?|milliards?|billions?|million|mil(?:lones)?|euros?|usd|dollars?|crore|lakh)\b.{0,60}\b(?:aide|aid|appuyer|support|famil\w+|victims?|sinistré\w*|affected|afectad\w+|relief|recovery)\b|\b(?:mobilise|débloque|unveils?|approves?|announces?|annonce) .{0,40}\b(?:euros?|millions?|fund|plan|restructuring|sanctions)\b",
        r"\b(?:seminar|séminaire|conférence|conference|workshop|forum|sommet|summit|nasional ruang)\b|\bwake-up call\b|\bclimate finance\b|\b(?:estudios|études) sobre (?:los )?riesgos\b|\b(?:anggaran|budget) .{0,30}(?:turun|cut|baisse)\b|\b(?:multas|fines) .{0,20}votar\b|\bpuede llegar a votar\b",
        r"\b(?:water rights|dam (?:project|moves)|river diversion|rail line|pipeline (?:deal|project|conditions)|conditions du pipeline|naval build-up|long-range .{0,20}missile to bolster|formal protest over)\b")),
    ("prise de position", _rx(
        r"\b(?:to|will|vows? to|prêts? à|sanurido|سنرد) (?:respond|retaliate|riposter|attaquer)\b|سنرد |\b(?:réclame|exige|demands?|asks? for) .{0,25}\b(?:explications?|explanations?|esclarecer|answers)\b|\bnie(?:nt)? toute?\b|\b(?:lên án|condamne\w*|rend hommage|au chevet)\b|\bse déclare\w*\b",
        r"\b(?:passent?|passer) à l'offensive\b|\bde nouveau à l'offensive\b|\b(?:endurece|refuerz\w+|renforc\w+|strengthen\w*|overhaul\w*) .{0,40}\b(?:guerra|lucha|coordinación|lutte|cooperation|coopération|prevention)\b|\b(?:ultimatum|ultimátum)\b|\bthreaten\w* to (?:cut|block|attack|strike)\b|\bprêts à attaquer\b|\bplus divisée? que jamais\b|\bwar role\b")),
    ("rétrospective ou témoignage", _rx(
        r"\bon this day\b|\b(?:en|in|de|of) (?:\w+ (?:de )?)?(?:1[6-9]\d\d|200\d|201\d)\b(?! ?(?:people|personnes|personas|homes|habitants|familias|families))|\bdesde la colonia\b|\brepasa los\b|\b(?:patient|survivor) stor(?:y|ies)\b|\b(?:clashes|war|conflict) stories\b|\bstill in shock\b|\bsopravvissuti\b|\bune? semaine après\b|\ba week after\b",
        r"\bdestrucción y pérdidas\b|\b(?:little )?miracle\b|\bcats? rescued\b|\bin pictures\b|\bdeaths? .{0,40}\bsubject to\b|\ba la espera de la próxima\b|\bstories\b\s*$")),
    ("arrestation ou suites judiciaires", _rx(
        r"\b(?:arrest\w*|detain\w*|detenid[oa]s?|detid[oa]s?|capturan|capturad[oa]s?|arrêté\w*|interpell\w+|festgenommen|arrestat[oi]|cae presunto|aprehendid\w+)\b.{0,70}\b(?:suspect\w*|accus\w+|over|sospechos\w+|presunt\w+|por|pour|agent|líder|leader|member|mandant)\b|\bfaces? justice\b|\bcourt orders?\b|\bjustice reached\b",
        r"\btried to kill .{0,60}\bin terror attack\b|محكمة |\b(?:dies|died|décède|fallece) (?:after|of|from|por|d'une?|de) (?:\w+ ){0,3}(?:attack|injuries|wounds|meningitis)\b")),
    ("exercice", _rx(r"\bćwiczy\w*|\b(?:mock|full-scale|emergency|joint|military) (?:drill|exercise)s?\b|\bexercices? (?:de|militaires?)\b|\bejercicios? (?:de simulación|militares?)\b|\bcyber training\b|\bзанятия\b")),
    ("simple mention d'un fait connu", _rx(
        r"\b(?:the day|a day|hours|days|weeks|one day|un jour|un día|le lendemain)(?: after| tras| después)\b.{0,20}\b(?:strikes?|attack|raid)\b|\b(?:before|after|since|over) (?:the )?(?:us|u\.s\.|american) (?:missile |air)?(?:strikes?|attacks?)\b(?!.{0,40}\b(?:protest\w*|rally|march)\b)",
        r"\bfailed to undermine\b|\b(?:could|can) not reach\b|\bundermin\w+ .{0,40}\bjustification\b|\bholds? (?:a )?meeting\b|\b(?:security|power) (?:minister|ministry) says\b|\b(?:tech|interior|finance) minister\b\s*$|لو كانت .{0,60}هجوم",
        r"\bm[áa]s (?:fuerte|grande|mortífero) registrad[oa]\b|\bstrongest (?:ever )?(?:recorded|quake in)\b|\bno cuentan? con (?:equipos|medicamentos|personal)\b|\b(?:leader|minister|president|chief) condemns\b|\bprevisão de (?:chuva|tempo)|\bprevisión del tiempo\b|\bprévisions météo\b"))
]
# même avec un bilan : le bilan est celui du crime jugé
DUR = [("suites judiciaires ou enquête", _rx(
        r"\bejecut(?:ó|aron|ado|ada) a \w+.{0,40}\bautor\b|\b(?:exécut\w+|executes?|executed|hanged|pendu|ahorcad\w+)\b.{0,70}\b(?:auteur|killer|murderer|autor|perpetrator|convicted|death row|massacre)\b|\bdeath row\b"))]
# un fait daté dans la même phrase : bilan, acte accompli, évacuation, coupure ; il l'emporte sur les motifs « Fil »
_FAIT = _rx(
    r"\b(?:at least |au moins |al menos |pelo menos |almeno |mindestens )?\d+ (?:\w+ ){0,3}?(?:killed|dead|deaths|injured|wounded|missing|arrested|evacuated|morts?|tués?|blessés?|disparus|muertos?|heridos?|desaparecidos|mortos?|feridos|tote|verletzte|morti|feriti)\b",
    r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|dozens|scores|several|deux|trois|quatre|cinq|plusieurs|dos|tres|cuatro|cinco|varios) (?:\w+ ){0,3}?(?:killed|dead|injured|wounded|missing|morts?|tués?|blessés?|muertos?|heridos?)\b",
    r"\b(?:kills?|killed|killing|tue|tuent|mata|matan|matou) (?:at least |au moins |al menos )?(?:\d+|one|two|three|four|five|un|une|deux|trois|dos|tres)\b",
    r"\b(?:gunm[ae]n|attackers?|bombers?) (?:\w+ ){0,2}(?:kill\w*|open\w* fire|storm\w*|attack\w*)\b|\b(?:bomb|blast|explosion) (?:kills?|hits?|rocks?|injures?)\b|\b(?:hit|struck|hits|strikes) by (?:a )?(?:drone|missile|rocket)s?\b")

# ------------------------------------------------------------------ 3. bon fait, mauvaise famille
_LABOUR = _rx(r"\b(?:workers?|unions?|syndicat\w*|nurses?|doctors?|teachers?|lecturers?|staff|employees|drivers?|pilots?|cabin crew|rail|train|metro|tube|bus|port|airport|dockers?|miners?|wages?|pay|salar\w+|arrears|indefinite|walk-?out|industrial action|"
              r"grèves?|grévistes?|préavis|huelgas?|paro (?:nacional|general|indefinido|de)|greves?|scioper\w*|streiks?|warnstreik\w*|štrajk\w*|strajk\w*|забастовк\w*|страйк\w*|grev\w*|mogok)\b|إضراب|罢工|ストライキ|파업|हड़ताल|ধর্মঘট|اعتصاب|ہڑتال")
_STRIKE_WORD = _rx(r"\bstrikes?\b")
_ARMED = _rx(r"\b(?:us|u\.s\.|american|trump|israel\w*|idf|russian?|ukrainian?|houthis?|iran\w*|saudi|turkish|pakistan\w*|indian|military|army|navy|air force|drones?|missiles?|air|hezbollah|weapons?|cuba|cuban|iraq\w*|syria\w*|yemen\w*|lebanon|gaza|caracas|venezuela\w*)\b")
_MANIF = _rx(r"\b(?:protest\w*|demonstrat\w*|rall(?:y|ies|ied)|march(?:es|ed)?|vigil|manifest\w*|marcha\w*|rassemblement\w*|soutien|apoyo|solidarity|demo)\b|احتجاج|مظاهر|متظاهر|протест\w*|示威|抗議|抗议")
_CRUSH = _rx(r"\bstamped\w*|\bcrowd (?:crush|surge)|\bbousculades?\b|\bmouvement de foule\b|\bestampida\w*|\bavalancha humana\b|\bcalca\b|\bdebandada\b|\bmassenpanik\b|\bizdiham\w*|تدافع|ভিড়ের চাপ|भगदड़|踩踏|بھگدڑ")
_ROAD = _rx(r"\b(?:otobüs\w*|tur otobüsü|autobús|autobus|autocar|bus|coach|car|camión|camion|truck|lorry|minibus|matatu|ônibus|микроавтобус|автобус\w*)\b.{0,50}\b(?:uçurum\w*|devril\w*|yuvarlan\w*|ravin|barranco|ravine|gorge|cliff|overturn\w*|plung\w*|collision|collid\w*|crash\w*|"
            r"volc\w+|despeñ\w*|abismo|se renverse\w*|renversé\w*|percut\w*|capot\w*|tomb\w+|перевернул\w*|столкн\w*)\b",
            r"\b(?:carambolage|pile-?up|road (?:crash|accident)|traffic accident|accident de la route|accidente (?:de tránsito|vial|de tráfico)|trafik kazası|maut nahas|kemalangan jalan raya|nahas (?:tiga|dua) kenderaan|kecelakaan (?:maut|lalu lintas)|verkehrsunfall|ДТП)\b",
            r"(?:انحراف|انقلاب\w*|انقلابها|اصطدام|تصادم|دهس) .{0,30}(?:حافلة|سيارة|شاحنة|مركبة)|(?:حافلة|سيارة|شاحنة|مركبة) .{0,40}(?:انقلاب\w*|وانقلابها|انحراف|اصطدام)|حادث (?:سير|مرور)")
_FIRE = _rx(r"(?:\b(?:fires?|blaze|incendies?|incendios?|incêndio\w*|brand|feuer|yangın\w*|kebakaran|пожар\w*|пожеж\w*|zjarr\w*|požar\w*|incendiu\w*)\b|πυρκαγι\w+|φωτιά|火事|火災|火灾|حريق|آتش ?سوزی|आग)")
_BUILDING = _rx(r"(?:\b(?:building|apartment\w*|house|home|factory|warehouse|hotel|nightclub|bar|shop|mall|market|hospital|school|church|immeuble|maison|usine|entrepôt|discothèque|boîte de nuit|marché|edificio|vivienda|casa|fábrica|bodega|mercado|hotel|prédio|gebäude|wohnhaus|haus|lagerhalle|"
                r"rumah|ruko|pasar|gudang|pabrik|bina\w*|fabrika\w*|ev|lokali?t?|κτ[ιί]ρι\w*|διαμέρισμα|σπίτι|зда́?ни\w*|дом\w*|квартир\w*|склад\w*)\b|建て|建物|ビル|住宅|مبنى|منزل|سوق|مصنع|ساختمان)")
_ARSON = _rx(r"\b(?:arson\w*|molotov\w*|koktej\w*|incendi\w+ (?:criminel|provocado|intencional)|set (?:fire to|on fire|ablaze)|torched|revendiqu\w+|petrol bomb\w*|поджог\w*|підпал\w*|kundak\w*|brandstiftung|brandanschlag)\b|放火")
_WILD = _rx(r"\b(?:forest|wild|bush|brush|veld|grass|forêt|brousse|maquis|garrigue|végétation|forestal\w*|mato|florest\w*|bosque\w*|waldbrand\w*|orman|hutan|лес\w*|ліс\w*|hectares?|hectáreas|acres)\b|δασικ\w+|森林|山火事|الغابات")
# la peur, pas le terrorisme : « noche de terror », « me da terror », « farm terror », « a semé la terreur »
_TERROR_ACT = _rx(r"\bterroris\w*|\bterroriz\w*|\battentat\w*|\banschlag\w*|\battentato\b|\bterror (?:attack|cell|group|plot|suspect|threat|act|motive|probe)s?\b|\bacts? of terror\b|إرهاب\w*|تروریست\w*|террор\w*|دہشت ?گرد\w*|טרור|恐怖|テロ")
_TERROR_FEAR = _rx(r"\b(?:noche|horas|minutos|momentos|ola|sembr\w+|viv\w+|da|escenas|farm|night|reign|moments?|minutes?|sem\w+|nuit|scènes?|climat|notte|noite|momenti) (?:de |di |of |el |la |le |o )*terr[oe]u?r\w?\b|^terror (?:para|en|in|at|for)\b|\bterror:")


def _texts(e):
    main, _ = acte.texts(e)
    return main


def _hit(table, texts):
    for why, rx in table:
        for t in texts:
            if rx.search(t):
                return why, t
    return None


def titre_nu(title, cat):
    """(statut, motif) d'un titre seul, sinon None."""
    return refus({"title": title, "category": cat})


_SOCIAL = {"unrest", "political", "crime"}


def refus(e):
    """(« noise » ou « context », motif) quand le titre ne rapporte pas un incident du jour, sinon None."""
    texts = _texts(e)
    got = _hit(FIGURE, texts)
    if got:
        return "noise", got[0]
    got = _hit(DUR, texts)
    if got:
        return "context", got[0]
    got = _hit(FIL, texts)
    if got and not any(_FAIT.search(t) for t in texts):
        # une manifestation au sujet d'un procès, d'une démission ou d'un démenti reste une manifestation
        if e.get("category") in _SOCIAL and any(_MANIF.search(t) for t in texts) and "rétrospective" not in got[0]:
            return None
        return "context", got[0]
    return None


def categorie(e):
    """Famille réelle du fait quand les mots l'ont mal rangé, sinon None."""
    c, texts = e.get("category"), _texts(e)
    both = " | ".join(texts)
    if _CRUSH.search(both) and c in ("crime", "attack", "unrest", "terrorism", "armed_conflict", "political"):
        return "infrastructure"
    if c in ("political", "crime", "attack", "unrest") and _ROAD.search(both) and not re.search(r"\b(?:attack\w*|attaqu\w*|ataque|ramm\w*|gunm\w*|tirs|bomb\w*|protest\w*|hijack\w*)\b|هجوم", both, I):
        return "infrastructure"
    if c == "unrest" and _STRIKE_WORD.search(both) and not _LABOUR.search(both) and not _MANIF.search(both) and _ARMED.search(both):
        return "armed_conflict"
    if c in ("attack", "wildfire") and _FIRE.search(both) and not _WILD.search(both) and _BUILDING.search(both):
        if _ARSON.search(both):
            return None if c == "attack" else "crime"
        if c == "wildfire" or not acte._ACT.search(re.sub(r"爆発音|爆発", " ", both)):
            return "infrastructure"
    if c == "terrorism" and _TERROR_FEAR.search(both) and not _TERROR_ACT.search(both):
        return "crime"
    return None


def social(texts):
    """Le mot « strike » désigne-t-il ici une grève ? Oui s'il y a un mot du travail ou aucun mot militaire."""
    both = " | ".join(t for t in texts if t)
    return bool(_LABOUR.search(both)) or not _ARMED.search(both)
