"""Fusion des doublons entre sources.

Un même séisme peut être signalé par l'USGS, GDACS et EONET. On fusionne deux événements
s'ils sont de la même famille, proches dans l'espace ET dans le temps, et issus de sources
différentes. On garde la fiche de la source la plus précise, la gravité la plus haute,
et la liste de toutes les sources (recoupement = confiance accrue).

v0.23 : avant ce passage, un regroupement « par histoire » (story_merge) rassemble les titres de presse et de GDELT
qui racontent la même chose malgré des lieux, des jours ou des catégories différents : même dépêche reprise plusieurs
jours de suite, même article placé dans deux villes, bilan mis à jour (« 9 morts » puis « 10 morts »), titre Google
News suivi d'un texte parasite, même crash classé « attaque » ici et « infrastructure » là.
"""
import math
import re
import unicodedata

from .geo import haversine_km
from .model import parse_iso

# famille : (distance max en km, écart max en heures)
FAMILIES = {
    "earthquake": ("earthquake", 100, 3),
    "cyclone": ("storm", 400, 72), "storm": ("storm", 400, 72),
    "flood": ("flood", 150, 96), "wildfire": ("wildfire", 30, 72),
    "volcano": ("volcano", 50, 240), "drought": ("drought", 500, 720),
    "health": ("health", 300, 240),
    # incidents de sécurité : GDELT et presse locale se confirment mutuellement
    "attack": ("violence", 20, 24), "terrorism": ("violence", 20, 24), "armed_conflict": ("violence", 20, 24),
    "crime": ("violence", 20, 24),   # v0.28 : « gunmen open fire inside a church » (crime) = la même attaque (conflit)
    "unrest": ("unrest", 15, 24),
    "landslide": ("landslide", 50, 72),
}
HAZARD_FAMILIES = {"flood", "storm", "wildfire", "landslide"}
HAZARD_SAME_KM, HAZARD_SAME_HOURS = 30, 48   # deux articles sur la crue d'une même ville en deux jours : un épisode
# plus le chiffre est petit, plus la source fait référence pour la fiche fusionnée
# Sources dont deux fiches peuvent décrire le même événement : presse (plusieurs médias, plusieurs jours),
# GDELT, et alertes météo découpées par zone (un même épisode d'inondation couvre des dizaines de comtés).
SAME_SOURCE_OK = {"Environment Agency", "Press", "GDELT", "NWS", "Meteoalarm", "INMET", "Vigilances CAP (OMM)"}
STOP = set("the and for with from after amid over into near dans pour avec apres contre des les une sur par".split())


def _words(e):
    t = unicodedata.normalize("NFKD", e.get("headline") or e.get("title") or "").encode("ascii", "ignore").decode().lower()
    return {w for w in re.findall(r"[a-z]{4,}", t) if w not in STOP}


# v0.51 : maladies reconnues dans le titre et le résumé (anglais, français, espagnol, portugais, chinois du CDC de
# Taïwan). Deux fiches « santé » de sources différentes dans le même pays ne sont fusionnées que si elles parlent de
# la même maladie : 300 km × 3 (précision pays) et 10 jours collaient « choléra au Soudan » (OMS) et « dengue au
# Soudan » (presse) en une seule fiche, ce qui effaçait une épidémie et faussait le recoupement.
# v0.140 : noms en arabe, russe, chinois simplifié, japonais, hindi, allemand, portugais, indonésien et turc, pour que
# deux fiches d'une même épidémie venues de presses différentes se rejoignent (et que deux maladies restent séparées).
# « méning » seul prenait l'indonésien « meningkat » (augmente) : méningite, meningitis, méningocoque seulement.
# Écartés exprès (trop de faux sens) : « pest » (allemand), « raiva » (portugais : colère), « тиф » seul (typhus).
DISEASES = {
    "cholera": r"chol[eé]ra|c[oó]lera|kolera|霍亂|霍乱|コレラ|كوليرا|холер|हैजा",
    "dengue": r"dengue|demam berdarah|登革|デング|الضنك|денге|डेंगू",
    "mpox": r"mpox|monkeypox|variole du singe|viruela (del mono|s[ií]mica)|var[ií]ola dos macacos|affenpocken|cacar monyet|"
            r"maymun [çc]i[çc]e[ğg]i|M痘|猴痘|エムポックス|サル痘|جدري القرود|جدري القردة|إمبوكس|осп\w* обезьян",
    "ebola": r"[eé]bola|伊波拉|埃博拉|エボラ|إيبولا|эбол",
    "marburg": r"marburg|馬堡|马尔堡|マールブルグ|ماربورغ|марбург",
    "measles": r"measles|rougeole|sarampi[oó]n|sarampo|masern|campak|k[ıi]zam[ıi]k|麻疹|はしか|الحصبة|\bкор(ь|и|ью)\b|खसरा",
    "yellow_fever": r"yellow fever|fi[eè]vre jaune|fiebre amarilla|febre amarela|gelbfieber|demam kuning|黃熱|黄热|黄熱|"
                    r"الحمى الصفراء|ж[её]лт\w* лихорадк",
    "avian_flu": r"avian|bird flu|h5n1|h5n\d|h7n9|grippe aviaire|gripe avi[aá]r(ia)?|vogelgrippe|flu burung|ku[şs] gribi|"
                 r"禽流感|鳥インフルエンザ|إنفلونزا الطيور|انفلونزا الطيور|птичь\w* грипп",
    "chikungunya": r"chikungunya|屈公|基孔肯雅|チクングニア|شيكونغونيا|чикунгунь",
    "zika": r"zika|茲卡|寨卡|ジカ熱|ジカウイルス|زيكا|\bзик(а|и)\b",
    "oropouche": r"oropouche|奧羅普切|奥罗普切",
    "malaria": r"malaria|mal[aá]ria|paludisme|paludismo|瘧疾|疟疾|マラリア|الملاريا|маляри|मलेरिया",
    "polio": r"polio|kinderl[äa]hmung|小兒麻痺|脊髓灰质炎|ポリオ|شلل الأطفال|полиомиелит|पोलियो",
    "lassa": r"lassa|拉薩|拉沙|ラッサ|لاسا|\bласса\b",
    "plague": r"\bplague\b|\bpeste\b|鼠疫|ペスト|الطاعون|\bчум(а|ы|у|е|ой)\b",
    "anthrax": r"anthrax|[aá]ntrax|milzbrand|炭疽|الجمرة الخبيثة|сибирск\w* язв",
    "mers": r"(?-i:\bMERS\b)|middle east respiratory|中東呼吸|中东呼吸|متلازمة الشرق الأوسط التنفسية|ближневосточн\w* респиратор",
    "nipah": r"nipah|立百|尼帕|ニパウイルス|نيباه|нипах|निपाह",
    "diphtheria": r"diphth[eé]ri|difteri|白喉|ジフテリア|الدفتيريا|الخناق|дифтери",
    "meningitis": r"m[eé]ning(it|o)|menenjit|脑膜炎|腦膜炎|髄膜炎|التهاب السحايا|менингит",
    "hantavirus": r"hanta|漢他|汉坦|ハンタ|هانتا|хантавирус",
    "rabies": r"rabies|\brabia\b|tollwut|kuduz|狂犬|داء الكلب|бешенств|रेबीज",
    "typhoid": r"typho[iï]d|tifoidea|febre tifoide|typhus abdominalis|傷寒|伤寒|腸チフス|التيفوئيد|التيفود|брюшн\w* тиф",
    "pertussis": r"pertussis|whooping cough|coqueluche|tos ferina|tosse convulsa|keuchhusten|batuk rejan|bo[ğg]maca|百日咳|"
                 r"السعال الديكي|коклюш",
    "covid": r"covid|sars-cov|新冠|新型コロナ|كوفيد|ковид",
    "cchf": r"crimean|congo (haemorrhagic|hemorrhagic) fever|k[ıi]r[ıi]m-kongo|克里米亞|克里米亚|クリミア|حمى القرم|крымск\w* геморраги",
    "rift_valley": r"rift valley|裂谷熱|裂谷热|リフトバレー|الوادي المتصدع|долин\w* рифт",
    "influenza": r"influenza|\bflu\b|grippe|gripe|流感|インフルエンザ|إنفلونزا|انفلونزا|\bгрипп",
}
_DISEASE_RX = {k: re.compile(v, re.I) for k, v in DISEASES.items()}


def diseases(e):
    """Maladies nommées par une fiche (ensemble vide si aucune n'est reconnue)."""
    t = unicodedata.normalize("NFKC", f"{e.get('title') or ''} {e.get('summary') or ''}")
    found = {k for k, rx in _DISEASE_RX.items() if rx.search(t)}
    if "avian_flu" in found:
        found.discard("influenza")   # « avian influenza » n'est pas la grippe saisonnière
    return found


def _same_disease(a, b):
    """Faux seulement si les deux fiches nomment chacune une maladie, et aucune en commun."""
    da, db = diseases(a), diseases(b)
    return not (da and db) or bool(da & db)


def _same_event(a, b, fam):
    """Deux fiches d'une même source : même épisode si les titres se ressemblent, ou même lieu pour des
    manifestations, ou même type d'alerte météo."""
    if a["source"] in ("NWS", "Meteoalarm", "INMET", "Vigilances CAP (OMM)"):
        return (a["title"].split(" – ")[0] == b["title"].split(" – ")[0]) and a.get("category") == b.get("category")
    if fam in HAZARD_FAMILIES and a["source"] == "Press" and \
            haversine_km(a["lat"], a["lon"], b["lat"], b["lon"]) <= HAZARD_SAME_KM and \
            abs((parse_iso(a["date"]) - parse_iso(b["date"])).total_seconds()) <= HAZARD_SAME_HOURS * 3600:
        return True
    wa, wb = _words(a), _words(b)
    jac = len(wa & wb) / max(1, len(wa | wb))
    if jac >= 0.3:
        return True
    if a["source"] == "GDELT" and a.get("headline") and b.get("headline"):
        return False   # v0.28 : deux articles GDELT au centre de Delhi ne sont pas la même manifestation
    return fam == "unrest" and a.get("place") and (a.get("place") or "").lower() == (b.get("place") or "").lower()


PRIORITY = {"USGS": 0, "WHO": 0, "IFRC GO": 1, "Copernicus EMS": 1, "NWS": 1, "Meteoalarm": 1, "INMET": 1, "Vigilances CAP (OMM)": 1, "Vigicrues": 1, "SIGMET (AWC NOAA)": 2, "Environment Agency": 1, "BBK MoWaS": 1, "JMA (Japon)": 1, "NL-Alert": 1, "Alertswiss (OFPP)": 1, "Bison Futé": 1, "Préfectures": 2, "GDACS": 1, "NASA EONET": 2,
            "GDELT": 3, "Press": 4}


# ------------------------------------------------------------------ regroupement par histoire (v0.23)
STORY_SOURCES = {"Press", "GDELT"}
STORY_HOURS = 120          # une même histoire se raconte sur 5 jours au plus
STORY_KM = 100             # règle A : même pays, lieux proches, moins de 48 h d'écart…
STORY_SIMILAR_HOURS = 48   # (au-delà, deux bilans quotidiens semblables sont deux événements)
STORY_SIMILAR = 0.5        # … et titres semblables (indice de Jaccard sur les mots significatifs)
STORY_SAME = 0.8           # règle B : titres quasi identiques, où que ce soit
STORY_PREFIX = 8           # règle C : mêmes 8 premiers mots (titre suivi d'un texte parasite)
STORY_TOKENS = 14
PRECISION_RANK = {"exact": 0, "city": 1, "region": 2, "country": 3}
STORY_STOP = set(("the and for with from after amid over into near this that than are was were has have its their "
                  "dans pour avec apres contre des les une sur par aux est ont qui que del las los por con tras para "
                  "una uno que sus der die das und mit von den dem nach bei des della delle degli per con nel dai "
                  "says said say dit selon segun news live direct video photos").split())


def _story_text(e):
    """Texte qui raconte l'événement : titre réel de l'article pour GDELT (son titre est un code + un lieu)."""
    t = (e.get("headline") if e.get("source") == "GDELT" else e.get("title")) or ""
    t = re.sub(r"https?://\S+", " ", t)
    t = re.split(r"\s[|–—]\s|\s-\s(?=[A-Z][^-]{0,40}$)", t)[0]   # « … - Le Monde », « … | France 24 »
    return t


def story_tokens(e):
    t = unicodedata.normalize("NFKD", _story_text(e)).encode("ascii", "ignore").decode().lower()
    words = [w for w in re.findall(r"[a-z]{3,}", t) if w not in STORY_STOP]
    return words[:STORY_TOKENS]


STORY_RARE_HOURS = 72      # règle D : mots rares en commun (lieu, cible, acteur), même pays
STORY_RARE_KM = 150
STORY_RARE_SIM = 0.3       # indice de Jaccard pondéré par la rareté des mots (idf)
# cibles qui identifient un fait (« church », « school », « airport ») : deux titres du même pays, du même jour, qui
# visent la même cible au même endroit racontent le même fait, même dans des mots différents (règle E)
TARGETS = set("""church mosque synagogue temple school university college hospital clinic airport palace market bazaar mine
mall supermarket hypermarket store shop hotel restaurant bar nightclub club park prison jail embassy consulate stadium
festival concert bank factory plant refinery port bridge wedding funeral checkpoint convoy base barracks station
eglise mosquee ecole lycee universite hopital aeroport palais marche mine hotel restaurant prison ambassade stade usine
iglesia mezquita escuela colegio universidad aeropuerto palacio mercado mina carcel penal hotel discoteca fabrica
igreja escola universidade aeroporto mercado presidio fabrica kirche schule flughafen markt""".split())
STORY_TARGET_HOURS = 36
STORY_TARGET_KM = 60
COMPATIBLE = [{"attack", "terrorism", "armed_conflict", "crime", "unrest"}, {"landslide", "infrastructure", "flood"},
              {"flood", "storm", "cyclone"}, {"health"}, {"earthquake"}, {"wildfire"}, {"volcano"}, {"cyber"}]


def _compatible(a, b):
    ca, cb = a.get("category"), b.get("category")
    return ca == cb or any(ca in g and cb in g for g in COMPATIBLE)


def _near(a, b, km):
    if (a.get("place") or "").lower() == (b.get("place") or "").lower() and a.get("place"):
        return True
    if "country" in (a.get("precision"), b.get("precision")) or "region" in (a.get("precision"), b.get("precision")):
        km *= 3
    return a.get("lat") is not None and b.get("lat") is not None and \
        haversine_km(a["lat"], a["lon"], b["lat"], b["lon"]) <= km


GEO_WORDS = set("west east north south northern southern eastern western central bank strip region province city state "
                "oblast district county governorate town village capital border coast valley".split())


def _place_words(e):
    t = unicodedata.normalize("NFKD", " ".join(x for x in (e.get("place"), e.get("country_name")) if x))
    words = set(re.findall(r"[a-z]{3,}", t.encode("ascii", "ignore").decode().lower()))
    return words | GEO_WORDS


def _rare_story(a, b, sa, sb, hours, idf, rare):
    """Règles D et E (v0.28, run 2) : même fait raconté avec d'autres mots (« Seven killed as gunmen open fire at church
    in Jordan » / « Gunmen open fire inside a church in Jordan, causing deaths »)."""
    if not idf or not a.get("country") or a.get("country") != b.get("country") or not _compatible(a, b) \
            or "earthquake" in (a.get("category"), b.get("category")):
        return False
    # les noms de lieux ne prouvent rien (« West Bank », « Kharkiv » : plusieurs faits par jour au même endroit)
    places = _place_words(a) | _place_words(b)
    common = (sa & sb) - places
    if hours <= STORY_TARGET_HOURS and common & TARGETS and len(common) >= 2 and _near(a, b, STORY_TARGET_KM):
        return True
    if hours > STORY_RARE_HOURS or len([w for w in common if idf.get(w, 0) >= rare]) < 2:
        return False
    num = sum(idf.get(w, 0) for w in common)
    den = sum(idf.get(w, 0) for w in sa | sb) or 1
    return num / den >= STORY_RARE_SIM and _near(a, b, STORY_RARE_KM)


def _same_story(a, b, ta, tb, hours, idf=None, rare=0.0):
    if hours > STORY_HOURS or not ta or not tb:
        return False
    if hours >= 12 and a.get("country") == b.get("country"):   # v0.206 : bilan nettement plus bas ensuite = autre fait
        from .bilan_humain import read
        if _regression(a, b, read(english(a))[0], read(english(b))[0], hours):
            return False
    sa, sb = set(ta), set(tb)
    jac = len(sa & sb) / len(sa | sb)
    if jac >= STORY_SAME and min(len(sa), len(sb)) >= 4:
        return True
    n = min(len(ta), len(tb))
    if n >= STORY_PREFIX and ta[:STORY_PREFIX] == tb[:STORY_PREFIX]:
        return True
    if jac >= STORY_SIMILAR and hours <= STORY_SIMILAR_HOURS and min(len(sa), len(sb)) >= 3 \
            and a.get("country") and a.get("country") == b.get("country"):
        same_place = (a.get("place") or "").lower() == (b.get("place") or "").lower() and a.get("place")
        if same_place or (a.get("lat") is not None and b.get("lat") is not None
                          and haversine_km(a["lat"], a["lon"], b["lat"], b["lon"]) <= STORY_KM):
            return True
    return _rare_story(a, b, sa, sb, hours, idf, rare)


def _combine(group):
    """Fiche fusionnée : la première du groupe sert de base ; gravité max, dernière date, toutes les sources."""
    primary = dict(group[0])
    primary["severity"] = max(g.get("severity") or 1 for g in group)
    primary["sources"] = [x for g in group for x in (g.get("sources") or [])][:25]
    outlets = {(x.get("site") or x.get("name") or "").lower() for x in primary["sources"]}
    if any(g.get("physical") is True for g in group):
        primary["read"] = True   # v0.209 : l'IA a lu au moins un des articles et y a vu un fait (veille/triage.py, alertable)
    tags = set(primary.get("tags") or [])
    primary["tags"] = sorted(tags | ({"multi-source"} if len(outlets) >= 2 else set()))
    auto_only = all("auto-detected" in (g.get("tags") or []) for g in group)
    primary["confidence"] = "high" if not auto_only or len(outlets) >= 4 else "medium" if len(outlets) >= 2 \
        else primary.get("confidence", "low")
    primary["date"] = max(g["date"] for g in group)  # dernière information connue
    primary["start"] = min(g.get("start") or g["date"] for g in group)
    rep = [g["reported"] for g in group if g.get("reported")]
    if rep:
        primary["reported"] = max(rep)   # dernier article publié (date d'incident ≠ date de publication, v0.123)
    if any(not (g.get("dating") or {}).get("late") for g in group) and (primary.get("dating") or {}).get("late"):
        primary["dating"] = {k: v for k, v in primary["dating"].items() if k != "late"}   # une source récente : fait récent
    if not primary.get("headline"):
        primary["headline"] = next((g.get("headline") for g in group if g.get("headline")), "")
    zones = [g for g in group if (g.get("zone") or {}).get("p") and g["source"] == primary["source"]]
    if len(zones) > 1:   # v0.201 : vigilances voisines réunies en une fiche : leurs zones aussi, et le point au centre de l'ensemble
        from .portee import zone_of
        z = zone_of([r for g in zones for r in g["zone"]["p"]])
        primary["zone"] = {"km": z["km"], "p": z["p"], "by": zones[0]["zone"].get("by", "")}
        primary["lat"], primary["lon"] = z["centre"]
        if all(g.get("end") for g in zones):
            primary["end"] = max(g["end"] for g in zones)
    if not primary.get("zone"):   # v0.203 : contour mesuré par satellite (Copernicus) rattaché à la fiche qui n'en a pas
        z = next((g for g in group if g.get("source") == "Copernicus EMS" and g.get("zone")), None)
        if z:
            primary["zone"] = z["zone"]
            primary["lat"], primary["lon"] = z["lat"], z["lon"]
            primary["precision"] = z["precision"]
    imps = [g["impact"] for g in group if g.get("impact")]
    if imps:                      # v0.203 : bilans officiels réunis (Croix-Rouge : victimes ; Copernicus : dégâts) ; le plus récent l'emporte
        full = {}
        for i in sorted(imps, key=lambda i: str(i.get("at") or "")):
            full.update(i)
        full["by"] = " + ".join(dict.fromkeys(i["by"] for i in imps if i.get("by")))
        primary["impact"] = full
    primary["merged"] = list(dict.fromkeys(list(primary.get("merged") or []) +
                                           [i for g in group[1:] for i in [g["id"]] + list(g.get("merged") or [])]))
    return primary


# ------------------------------------------------------------------ même fait, langues et mots différents (v0.206)
# Les 3/4 des fiches n'avaient qu'une source : souvent le même fait raconté en arabe, en ourdou et en anglais, que la comparaison des
# titres d'origine ne pouvait pas rapprocher. On compare aussi les TRADUCTIONS anglaises, avec des mots ramenés à un même terme, et
# les bilans. Mesuré sur 81 titres réels : python tools/eval_recoupement.py (réunir à tort est pire que ne pas réunir).
_CONCEPTS = {
    "blast": "blast blasts explosion explosions explode explodes exploded bomb bombs bomber bombing bombings ied detonated detonates",
    "drone": "drone drones uav uavs", "airstrike": "airstrike airstrikes airstrikes",
    "abduct": "abduct abducts abducted abduction kidnap kidnaps kidnapped kidnapping kidnappers kidnappings",
    "slide": "landslide landslides mudslide mudslides mudflow huaico huaicos",
    "militant": "militant militants insurgent insurgents terrorist terrorists jihadist jihadists",
    "gunmen": "gunman gunmen bandit bandits shooting shootout shot shoot shoots gunfire gunshot",
    "injured": "injure injures injured injuring wound wounds wounded wounding", "killed": "kill kills killed killing dead die dies died deaths death fatal",
    "attack": "attack attacks attacked attacking strike strikes struck hit hits", "flood": "flood floods flooded flooding"}
_CONCEPT_OF = {w: k for k, ws in _CONCEPTS.items() for w in ws.split()}
WEAPONS = {"blast", "drone", "airstrike", "gunmen", "slide", "flood"}
GENERIC = set("armed clash clashes civilian civilians military forces army police security people attack killed injured village community near after "
              "leaves least officials reports source sources local group region state city family children woman women".split())
MODES = {"blast", "drone", "airstrike", "abduct", "slide", "militant", "gunmen", "flood"}
_NUMBER = {w: str(n) for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
                                           "seventeen eighteen nineteen twenty".split())}
_NUM_SKIP = {24, 48, 72, 100, 200, 500, 1000}      # durées et chiffres ronds : ne désignent pas un fait
NUM_HOURS, NUM_KM = 72, 1000                       # règle F : même grand nombre (« 27 », « 60 missing »), même mode d'action
TOLL_HOURS, TOLL_KM = 72, 60                       # règle G : même bilan au même endroit


def english(e):
    """Titre lisible par les règles : la traduction anglaise quand elle existe, sinon le titre d'origine."""
    t = (e.get("title_en") or "").strip() or _story_text(e)
    return re.split(r"\s[|–—]\s|\s-\s(?=[A-Z][^-]{0,40}$)", t)[0]


def concepts(text):
    """Mots d'un titre anglais ramenés à leur idée (« mudslide » et « landslide » → slide), nombres en chiffres."""
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    out = []
    for w in re.findall(r"[a-z]{3,}|\d+(?:,\d{3})*", t):
        w = _NUMBER.get(w, _CONCEPT_OF.get(w, w)).replace(",", "")
        if w not in STORY_STOP and w not in out:
            out.append(w)
    return out[:STORY_TOKENS + 4]


_HAS_TOLL = re.compile(r"kill|dead|die|death|toll|bod(?:y|ies)|lives", re.I)


def _digest(e):
    """(idées, nombres distinctifs, morts, modes d'action) d'une fiche."""
    from .bilan_humain import read
    text = english(e)
    toks = concepts(text)
    nums = {int(w) for w in toks if w.isdigit() and 10 <= int(w) < 100000 and int(w) not in _NUM_SKIP and not 1900 <= int(w) <= 2100}
    dead = read(text)[0] if _HAS_TOLL.search(text) else None
    return set(toks), nums, dead, set(toks) & MODES


def _regression(a, b, da, db, hours):
    """Bilans qui se contredisent : le plus récent est nettement plus bas (« 16 morts » mardi, « 12 morts » mercredi) → deux faits."""
    if not da or not db or max(da, db) < 3 or hours < 12:
        return False
    late, early = (db, da) if b["date"] > a["date"] else (da, db)
    return late < 0.8 * early


def _same_fact(a, b, xa, xb, hours):
    """Règles F et G : le bilan et le mode d'action désignent le même fait, dans d'autres mots."""
    if a.get("country") != b.get("country") or not a.get("country") or not _compatible(a, b) or "earthquake" in (a.get("category"), b.get("category")):
        return False
    (ta, na, da, ma), (tb, nb, db, mb) = xa, xb
    if hours <= NUM_HOURS and (na & nb) and max(na & nb) >= 20 and (ma & mb) and _near(a, b, NUM_KM / 3) and not _regression(a, b, da, db, hours):
        return True
    shared = na & nb
    if shared and hours <= STORY_SIMILAR_HOURS + 12 and not _regression(a, b, da, db, hours):
        if (ma & mb) and _near(a, b, TOLL_KM):                 # « 14 insurgents » deux fois au même endroit
            return True
        core = {w for w in ta & tb if not w.isdigit()} - _place_words(a) - _place_words(b)
        if len(core) >= 3 and (ma & mb) and _near(a, b, NUM_KM / 3):      # même nombre et mêmes mots, lieu mal lu d'un côté
            return True
    if not da or not db or hours > TOLL_HOURS or not _near(a, b, TOLL_KM):
        return False
    wa, wb = ma & WEAPONS, mb & WEAPONS
    clash = bool(wa) and bool(wb) and not (wa & wb)            # « drone » d'un côté, « gunmen » de l'autre
    if min(da, db) >= 10:
        close = da == db or (min(da, db) >= 20 and abs(da - db) <= 0.12 * max(da, db))
        return close and not clash
    same_place = bool(a.get("place")) and (a.get("place") or "").lower() == (b.get("place") or "").lower()
    return da == db >= 3 and hours <= 24 and same_place and bool(ma & mb) and "region" not in (a.get("precision"), b.get("precision"))


def fact_merge(events):
    """Réunit les fiches de presse et GDELT qui racontent le même fait avec d'autres mots ou dans une autre langue."""
    items = [e for e in events if e.get("source") in STORY_SOURCES and e.get("date") and e.get("country")]
    by = {}
    for e in items:
        by.setdefault(e["country"], []).append(e)
    replace, gone = {}, set()
    for rows in by.values():
        if len(rows) < 2:
            continue
        rows.sort(key=lambda e: e["date"])
        times, dig, toks = [parse_iso(e["date"]) for e in rows], [_digest(e) for e in rows], None
        toks = [d[0] for d in dig]
        count = {}
        for t in toks:
            for w in t:
                count[w] = count.get(w, 0) + 1
        n = len(rows)
        idf = {w: math.log((n + 1) / (c + 0.5)) for w, c in count.items()}
        parent = list(range(n))

        def find(i, parent=parent):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for i in range(n):
            for j in range(i + 1, n):
                hours = (times[j] - times[i]).total_seconds() / 3600
                if hours > NUM_HOURS:
                    break
                common = toks[i] & toks[j]
                if len(common) < 2 or find(i) == find(j):
                    continue
                a, b = rows[i], rows[j]
                if _same_fact(a, b, dig[i], dig[j], hours) or _same_words(a, b, dig[i], dig[j], common, hours, idf, n):
                    parent[find(j)] = find(i)
        groups = {}
        for i in range(n):
            groups.setdefault(find(i), []).append(rows[i])
        for group in groups.values():
            if len(group) < 2:
                continue
            group.sort(key=lambda e: (PRECISION_RANK.get(e.get("precision"), 4), e.get("source") != "Press", e.get("start") or e["date"]))
            merged = _combine(group)
            replace[merged["id"]] = merged
            gone |= {g["id"] for g in group[1:]}
    return [replace.get(e["id"], e) for e in events if e["id"] not in gone] if replace else events


def _same_words(a, b, xa, xb, common, hours, idf, n):
    """Mêmes idées en traduction : même cible au même endroit, ou titres très proches."""
    if not _compatible(a, b) or "earthquake" in (a.get("category"), b.get("category")):
        return False
    wa, wb = xa[3] & WEAPONS, xb[3] & WEAPONS
    if wa and wb and not wa & wb:
        return False
    core = common - _place_words(a) - _place_words(b)
    if hours <= STORY_TARGET_HOURS and core & TARGETS and len(core - {"killed", "injured", "attack"}) >= 2 and _near(a, b, STORY_TARGET_KM):
        return True
    if _regression(a, b, xa[2], xb[2], hours):
        return False
    union = xa[0] | xb[0]
    if hours <= STORY_SIMILAR_HOURS and len(core) >= 3 and len(common) / len(union) >= STORY_SIMILAR and _near(a, b, STORY_KM / 3):
        return True
    # mots rares dans le pays (nom de quartier, de victime, de lieu précis) : deux au moins
    rare = [w for w in core - GENERIC if len(w) >= 5 and not w.isdigit() and idf.get(w, 0) >= math.log((n + 1) / 3.5)]
    return hours <= STORY_SIMILAR_HOURS and n >= 8 and len(rare) >= 2 and len(core) >= 3 and _near(a, b, STORY_RARE_KM if hours > 24 else NUM_KM)


def story_merge(events):
    """Rassemble les titres de presse et de GDELT qui racontent la même histoire (voir l'en-tête du module)."""
    items = [e for e in events if e.get("source") in STORY_SOURCES and e.get("date")]
    if len(items) < 2:
        return events
    toks = [story_tokens(e) for e in items]
    times = [parse_iso(e["date"]) for e in items]
    index = {}
    for i, ws in enumerate(toks):
        for w in set(ws):
            index.setdefault(w, []).append(i)
    n = len(items)
    idf = {w: math.log((n + 1) / (len(p) + 0.5)) for w, p in index.items()}
    rare = math.log((n + 1) / 5.5)     # mot présent dans 5 titres au plus
    parent = list(range(len(items)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, ws in enumerate(toks):
        shared = {}
        for w in set(ws):
            posting = index[w]
            if len(posting) > 300:        # mot trop courant (« attack », « police ») : pas un indice d'histoire
                continue
            for j in posting:
                if j > i:
                    shared[j] = shared.get(j, 0) + 1
        for j, n in shared.items():
            if n < 2 or find(i) == find(j):
                continue
            hours = abs((times[j] - times[i]).total_seconds()) / 3600
            if _same_story(items[i], items[j], ws, toks[j], hours, idf, rare):
                parent[find(j)] = find(i)
    groups = {}
    for i in range(len(items)):
        groups.setdefault(find(i), []).append(items[i])
    replace, gone = {}, set()
    for group in groups.values():
        if len(group) < 2:
            continue
        # base : le lieu le plus précis, puis la presse (titre lisible), puis le plus ancien signalement
        group.sort(key=lambda e: (PRECISION_RANK.get(e.get("precision"), 4), e.get("source") != "Press",
                                  e.get("start") or e["date"]))
        merged = _combine(group)
        replace[merged["id"]] = merged
        gone |= {g["id"] for g in group[1:]}
    if not replace:
        return events
    return [replace.get(e["id"], e) for e in events if e["id"] not in gone]


WARNINGS = {"NWS", "Meteoalarm", "Vigicrues", "INMET", "Vigilances CAP (OMM)", "Environment Agency"}   # alertes météo par zone : des avis de vigilance, pas des récits d'événement


def _cross_source_ok(a, b, fam, strict=False):
    """GDELT et presse se confirment… si l'article lu par GDELT parle du même fait (v0.28) : dans une grande ville, une
    fusillade et un rassemblement du même jour ne sont pas le même événement.
    v0.31 : un titre de presse n'est jamais absorbé par une alerte NWS ou Meteoalarm (400 km autour d'une vigilance
    « vent » suffisaient à y coller n'importe quel article « tempête », match de football compris). Le récit de dégâts
    reste une fiche à part, plus informative que la vigilance."""
    if {a["source"], b["source"]} & WARNINGS and {a["source"], b["source"]} & {"Press", "GDELT"}:
        return False
    if {a["source"], b["source"]} != {"GDELT", "Press"} or fam not in ("violence", "unrest"):
        return not strict
    g = a if a["source"] == "GDELT" else b
    if not g.get("headline"):
        return not strict
    from .press import DEMONYMS
    skip = _place_words(a) | _place_words(b) | set(DEMONYMS) | {w + "s" for w in DEMONYMS}
    wa, wb = _words(a) - skip, _words(b) - skip
    if strict:
        return len(wa & wb) >= 2
    return len(wa & wb) >= 2 or len(wa & wb) / max(1, len(wa | wb)) >= 0.2


def dedupe(events):
    from . import crise
    events = crise.grouper(story_merge(fact_merge(events)))   # d'abord les faits : une fiche fusionnée ne garde qu'un titre ; v0.224 : puis les crises
    buckets = {}
    for ev in events:
        fam = FAMILIES.get(ev["category"])
        if fam and ev["lat"] is not None:
            buckets.setdefault(fam[0], []).append(ev)
    merged_ids = set()
    replacements = {}
    for fam_name, items in buckets.items():
        _, max_km, max_h = next(v for v in FAMILIES.values() if v[0] == fam_name)
        items.sort(key=lambda e: PRIORITY.get(e["source"], 9))
        # index spatial en grille : on ne compare que les voisins proches (rapide même avec 10 000 événements)
        cell = max(max_km / 111.0, 0.05)
        grid = {}
        for idx, ev in enumerate(items):
            grid.setdefault((int(ev["lat"] // cell), int(ev["lon"] // cell)), []).append(idx)
        times = [parse_iso(e["date"]) for e in items]
        used = set()
        for i, a in enumerate(items):
            if a["id"] in used:
                continue
            group, srcs = [a], {a["source"]}
            same_ok = a["source"] in SAME_SOURCE_OK
            ci, cj = int(a["lat"] // cell), int(a["lon"] // cell)
            rng = (-2, -1, 0, 1, 2)   # deux cellules : la distance peut être doublée (GDELT / presse)
            cand = sorted(j for di in rng for dj in rng for j in grid.get((ci + di, cj + dj), ()) if j > i)
            for j in cand:
                b = items[j]
                if b["id"] in used:
                    continue
                same = b["source"] in srcs
                if same and not (same_ok and b["source"] == a["source"]):
                    continue
                if abs((times[j] - times[i]).total_seconds()) > max_h * 3600:
                    continue
                dist = haversine_km(a["lat"], a["lon"], b["lat"], b["lon"])
                # GDELT place souvent le fait dans la commune voisine (Trappes pour « near Paris ») : distance doublée
                # quand l'article lu par GDELT et le titre de presse racontent clairement le même fait (v0.28)
                if dist > max_km and not (not same and dist <= 2 * max_km and _cross_source_ok(a, b, fam_name, strict=True)):
                    continue
                if same and not _same_event(a, b, fam_name):
                    continue
                if not same and not _cross_source_ok(a, b, fam_name):
                    continue
                if fam_name == "health" and not _same_disease(a, b):
                    continue
                group.append(b)
                srcs.add(b["source"])
            if len(group) > 1:
                primary = _combine(group)
                replacements[primary["id"]] = primary
                for g in group:
                    used.add(g["id"])
                    merged_ids.add(g["id"])
    out = []
    for ev in events:
        if ev["id"] in replacements:
            out.append(replacements[ev["id"]])
        elif ev["id"] not in merged_ids:
            out.append(ev)
    return out
