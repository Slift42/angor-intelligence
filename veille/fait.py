"""Le fait, pas celui qui en parle (v0.210, retours de Stef du 27/12).

Un titre de presse mêle souvent une déclaration et un incident :
    « Cairo condemns Lake Chad attack that killed 56 Chadian soldiers »   déclaration au Caire, attaque au lac Tchad
    « Iraq sends a senior delegation to Tehran after 13 drones hit oil tankers off Basra »   le fait : les drones
    « Sudan army says RSF drones hit Khartoum »                            simple attribution : le fait est rapporté tel quel
Ce module sépare les deux. Il travaille sur le titre d'origine (anglais, français, espagnol, portugais, italien, allemand) ou sur sa
traduction anglaise ; il ne dépend pas de l'IA, qui peut être arrêtée.

frame(titre) → (genre, texte du fait, reste de la phrase)
    « fait »         : l'incident est l'objet du titre (attribution retirée s'il y en a une) ;
    « rapporte »     : réaction à un incident ; le texte rendu est celui de l'incident ;
    « declaration »  : prise de position, sans incident identifiable → Fil, pas de carte.
clean(texte) : publicité, émojis, liens, renvois et formules de canal retirés.
"""
import re

from . import acte, lieu, sens
from .geo import haversine_km
from .model import parse_iso

# ---------------------------------------------------------------- nettoyage
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\U0001F1E6-\U0001F1FF\u2600-\u27BF\u2B00-\u2BFF\u2190-\u21FF\u203C\u2049\u200B-\u200F\u202A-\u202E\u2060-\u2069\uFE0F\u20E3]+")
_URL = re.compile(r"\b(?:https?://|www\.|t\.me/)\S+", re.I)
_LEAD = re.compile(r"^\W*(?:(?:breaking(?: news)?|just in|urgent|alerte info|flash|últim[ao] (?:hora|minuto)|ultima ora|eilmeldung|update|watch|video|vidéo|photos?|live|en direct|"
                   r"срочно|молния|терміново|عاجل|מבזק)\s*[:|!\-–—]+\s*|[|•·:>\-–—]+\s*)+", re.I)
# publicité d'un canal ou d'un éditeur : la phrase qui la contient est retirée, avec ce qui suit
_AD = re.compile(r"\b(?:(?:crypto|online|bitcoin|live) casinos?|casinos? (?:en ligne|online|& |and sportsbook|bonus)|sportsbooks?|non-?kyc|rainbet|stake\.com|1xbet|betway|melbet|"
                 r"bet (?:now|with us)|betting (?:odds|bonus|app)|promo code|code promo|código promocional|welcome bonus|free spins?|sponsored(?: by|:)|sponsorisé par|patrocinado por|"
                 r"our sponsors?|(?:buy|order) (?:now|yours)|\d+ ?% off|discount code|affiliate link|"
                 r"subscribe (?:to (?:our|us|the channel)|now|for|here)|(?:join|follow) (?:us\b|our (?:channel|group|page|telegram|whatsapp|live)|@)|abonnez-vous|rejoignez(?:-nous| notre)|suscríbete|síguenos|"
                 r"únete a|подпис(?:ывайтесь|аться)|підпис(?:уйтесь|атися)|اشترك|support (?:us\b|our (?:work|channel|journalism|team))|donate (?:now|here|via|to us)|patreon|buy me a coffee|"
                 r"download (?:the|our) app|sign up (?:now|here|for))|\b[a-z0-9-]+\.(?:bet|casino|game|win|vip)\b", re.I)
_TAIL = re.compile(r"\s*(?:(?:למבזק המלא|לכתבה המלאה).*|\((?:video|vidéo|photos?|vídeo|fotos?|images?)[^)]*\)|\b(?:read more|lire la suite|leer más|leia mais|see more|en savoir plus|more details?|details? (?:here|below))\b.*|"
                   r"(?:via|source\s*:)\s*@\w+.*|(?:#\w+\s*){2,}|@\w+)\s*$", re.I)
_SENT = re.compile(r"(?<=[.!?。…])\s+(?=\S)")


def clean(text):
    """Texte sans publicité, émoji, lien ni formule de canal. Chaîne vide si tout n'était que publicité."""
    raw = str(text or "")
    cut = _EMOJI.sub(" \u0001 ", raw)                       # un émoji sépare souvent l'information de l'annonce qui suit
    keep = []
    for part in re.split(r"\s*\u0001\s*", cut):
        for s in _SENT.split(_URL.sub(" ", part) if not _AD.search(part) else part):
            m = _AD.search(s)
            if m:
                s = s[:m.start()] if m.start() > 40 and re.search(r"[.!?;|–—-]\s*\S{0,25}$", s[:m.start()]) else ""
                s = re.sub(r"[.!?;|–—-]\s*\S{0,25}$", "", s)
            s = s.strip()
            if s:
                keep.append(s)
    out = " ".join(keep)
    for _ in range(3):
        out = _TAIL.sub("", _LEAD.sub("", out)).strip()
    out = re.sub(r"\s+([.,;:!?])(?=\s|$)", r"\1", re.sub(r"\s+", " ", out)).strip(" |•·–—-")
    return out


# ---------------------------------------------------------------- cadre de la phrase
_EV = (r"(?:air ?strikes?|attack(?:s|ed|ing)?|ambush\w*|strikes?|struck|bomb\w*|blasts?|explo\w+|shell(?:ing|ed)|shoot(?:ing|out)\w*|gunfire|gunmen|shot|stabb\w+|kill(?:s|ed|ing|ings)?|dead(?:ly)?|"
       r"deaths?|casualt\w+|clash\w*|fighting|offensive|raids?|drones?|missiles?|rockets?|kidnap\w*|abduct\w*|hostages?|massacre\w*|assassinat\w+|murder\w*|robber\w+|riots?|unrest|violence|"
       r"protest\w*|demonstrat\w*|strikers?|trapped|blockades?|floods?|flooding|landslides?|avalanche\w*|earthquakes?|quake|cyclone\w*|hurricane\w*|typhoon\w*|tornado\w*|storms?|wildfires?|fires?|blackouts?|(?:power )?outages?|power cuts?|"
       r"crash\w*|collaps\w+|derail\w*|capsiz\w*|shipwreck|outbreak|epidemic|cholera|ebola|dengue|cyber ?attacks?|hack(?:ed|ing)?|ransomware|data breach|siege|"
       r"attentats?|attaques?|frappes?|bombardement\w*|fusillades?|tué\w*|morts?|blessés?|affrontements?|combats|enlèvements?|otages?|émeutes?|manifestations?|manifestants?|grèves?|inondations?|crues?|séismes?|incendies?|"
       r"tempêtes?|glissements? de terrain|coupures? (?:de courant|d'électricité)|pannes?|effondrement|naufrage|épidémie|cyberattaque|"
       r"atentados?|ataques?|tiroteos?|muert[oe]s?|herid[oa]s|asesinat\w+|secuestr\w+|enfrentamientos?|bombardeos?|protestas?|manifestantes?|huelgas?|greves?|bloqueos|inundaci\w+|terremotos?|sismos?|incendios?|tormentas?|"
       r"deslizamientos?|apag[oó]n\w*|derrumbe\w*|naufragio|brote|ciberataque|mort[oe]s|feridos|sequestro\w*|enchentes?|deslizamentos?|apag[aã]o|"
       r"attacchi?o?|sparatoria|esplosione|alluvion\w+|terremoto|scontri|anschlag\w*|angriff\w*|tote[nr]?|verletzte|explosion|überschwemmung\w*|erdbeben|unwetter)")
EVENT = re.compile(r"\b" + _EV + r"\b", re.I)
_REACT = (r"(?:(?:strongly |firmly |swiftly )?(?:condemn|denounc|deplor|decri|slam|criticis|criticiz|reject|repudiat|welcom|prais|hail|mourn|applaud|lament)(?:e?s|ed|e)?|"
          r"urg(?:es|ed)|calls? (?:for|on)|called (?:for|on)|appeal(?:s|ed) (?:for|to)|demand(?:s|ed)?|warn(?:s|ed)?|vow(?:s|ed)?|pledg(?:es|ed)|promis(?:es|ed)|threaten(?:s|ed)|"
          r"(?:to )?summons?|summoned|expel(?:s|led)|express(?:es|ed)|offer(?:s|ed) condolences|pa(?:ys|id) tribute|discuss(?:es|ed)?|(?:to )?meets?(?: with)?|met with|hold(?:s)? (?:talks|emergency|urgent|a meeting|meeting)|held talks|"
          r"visit(?:s|ed)|blam(?:es|ed)|accus(?:es|ed)|react(?:s|ed) to|respond(?:s|ed) to|conven(?:es|ed)|examin(?:es|ed)|review(?:s|ed)|seek(?:s)?|sought|ask(?:s|ed) for|commemorat(?:es|ed)|"
          r"(?:is |are |')?(?:\"|'|‘|“)?(?:disturbed|concerned|alarmed|outraged|saddened|shocked|appalled)(?:\"|'|’|”)? (?:by|over|at|about)|(?:is |are )?ready to|gets? ready|prepar(?:es|ed) (?:for|to)|"
          r"(?:sends?|sent|dispatch(?:es|ed)|names?|appoints?) (?:\S+ ){0,6}?(?:delegation|envoy|team|aid|help|pumps?|assistance|supplies|professionals|experts|condolences|message|letter|minister|officials?)|"
          r"orders? (?:\S+ ){0,3}?(?:probe|investigation|inquiry|review|troops)|launch(?:es|ed) (?:\S+ ){0,2}?(?:probe|investigation|inquiry)|"
          # français
          r"condamn(?:e|ent|é)|dénonc(?:e|ent|é)|déplor(?:e|ent)|fustig(?:e|ent)|rejett(?:e|ent)|salu(?:e|ent)|appell(?:e|ent)(?: à| au)?|exhort(?:e|ent)|exig(?:e|ent)|réclam(?:e|ent)|demand(?:e|ent)|met(?:tent)? en garde|"
          r"promet(?:tent)?|menac(?:e|ent)|convoqu(?:e|ent)|exprim(?:e|ent)|présent(?:e|ent) ses condoléances|rend(?:ent)? hommage|réagi(?:t|ssent)|accus(?:e|ent)|rencontr(?:e|ent)|envoi(?:e|ent) (?:\S+ ){0,5}?(?:délégation|émissaire|équipe|aide|renforts?)|"
          # espagnol, portugais, italien, allemand
          r"conden(?:a|an|ó|aron)|denunci(?:a|an|ó|aron)|repudi(?:a|an|ó)|rechaz(?:a|an|ó)|lament(?:a|an|ó|am)|exig(?:e|en|ió|em)|pid(?:e|en|ió)|advi(?:erte|erten|rtió)|llam(?:a|an|ó) a|promet(?:e|en|ió|em)|convoc(?:a|an|ó)|expres(?:a|an|ó)|"
          r"acus(?:a|an|ó|am)|(?:envía|envían|envió) (?:\S+ ){0,5}?(?:delegación|equipo|ayuda|buques?|misión|personal)|cobr(?:a|am) (?=explica|resposta|a[çc][ãa]o)|"
          r"condann(?:a|ano)|chied(?:e|ono)|esprim(?:e|ono)|verurteil(?:t|en)|forder(?:t|n)|warn(?:t|en)|kritisier(?:t|en))")
_CONN = r"(?:after|following|over|amid|as|since|in the wake of|in response to|response to|because of|après|suite à|à la suite d(?:e|u|es)|face à|au lendemain d(?:e|u|es)|tras|ante|luego de|después de|após|depois d[aeo]s?|dopo|nach|wegen)"
_SUBJ = r"^((?:[^\s:;,.!?]+,? ){1,7}?)"
FRAME = re.compile(_SUBJ + _REACT + r"\b(.*)$", re.I)
_CONN_RX = re.compile(r"\b" + _CONN + r"\s+(?=\S)", re.I)
_SAY = r"(?:says?|said|reports?|reported|claims?|claimed|confirms?|confirmed|announces?|announced|alleges?|reveals?|admits?|affirme(?:nt)?|annonce(?:nt)?|dit|confirme(?:nt)?|dice[n]?|afirma[n]?|informa[n]?|confirma[n]?|asegura[n]?|diz|dizem)"
ATTRIB = re.compile(_SUBJ + _SAY + r"\s+(?:that |que |qu')?(.{12,})$", re.I)
TRAIL = re.compile(r",\s+(?:[^\s,;]+ ){1,6}?(?:says?|said|reports?|claims?|confirms?|according to .{2,40}|selon .{2,40}|según .{2,40})\s*$", re.I)
MAYBE = re.compile(r"\b(?:if|could|may|might|would|possible|potential|eventual|risk of|threat of|fears? of|in case of|preparedness|speculat\w+|en cas de|pourrait|risque de|éventuel\w*|podría[n]?|posible|ante eventual|em caso de|poderia)\b", re.I)
# demander, ordonner, réclamer : l'objet est ce qu'on veut, pas ce qui est arrivé
ASKS = re.compile(r"\b(?:urg|call|appeal|demand|order|launch|seek|sought|ask|vow|pledg|promis|threaten|ready|prepar|exhort|exig|réclam|appell|promet|menac|pid|llam|chied|forder)", re.I)
WARN_ABOUT = re.compile(r"\b(?:warn|met(?:tent)? en garde|advi)", re.I)
_PRONOUN = re.compile(r"^(?:it|they|he|she|its forces|their forces)\b", re.I)


def frame(title):
    t = " ".join(str(title or "").split()).strip(" .")
    t = TRAIL.sub("", t)
    if ";" in t:   # « Nepal condemns the killing…; protests erupt in Kathmandu » : la moitié qui rapporte un fait
        parts = [frame(p) for p in t.split(";") if len(p.strip()) > 8]
        own = [p for p in parts if p[0] == "fait" and EVENT.search(p[1])]
        if own:
            return own[0] if len(own) < len(parts) else ("fait", t, t)
    a = ATTRIB.match(t)
    m = FRAME.match(t)
    if m and a and len(a[1]) < len(m[1]) and EVENT.search(a[2]):   # « Witness says driver threatened… » : l'attribution vient d'abord
        m = None
    if m and not EVENT.search(m[1]):
        rest = m[2].strip(" ,:'\"’”")
        says = re.search(r",\s+" + _SAY + r"\s+(.{12,})$", rest, re.I)
        if says and EVENT.search(says[1]):   # « Army rejects the claim, says two soldiers killed… »
            return "fait", says[1], says[1]
        cut = _CONN_RX.search(rest)
        if cut and EVENT.search(rest[cut.end():]) and not MAYBE.search(rest[cut.end():]):
            return "rapporte", rest[cut.end():].strip(), rest
        verb = t[len(m[1]):len(t) - len(m[2])]
        if EVENT.search(rest) and not ASKS.search(verb) and not MAYBE.search(rest) and not re.match(r"(?:for|on) .{0,40}\b(?:end|release|probe|justice|action)\b", rest, re.I):
            return "rapporte", re.sub(r"^(?:that|against|of|to|on|for|the|de|la|le|el|los|las|à|a|contre|contra)\s+", "", rest, flags=re.I), rest
        if WARN_ABOUT.search(verb) and re.search(r"\b(?:flood|storm|rain|wind|snow|heat|cyclone|inondation|tempête|lluvia|tormenta)", rest, re.I):
            return "fait", t, t                              # avis météo ou de crue : une alerte, pas une opinion
        return "declaration", "", rest
    m = a
    if m and not EVENT.search(m[1]) and EVENT.search(m[2]):
        who = m[1].strip()
        said = _PRONOUN.sub(re.sub(r"['’]s?$", "", who), m[2]) if _PRONOUN.match(m[2]) else m[2]
        return "fait", said, m[2]
    return "fait", t, t


def of(e):
    """Cadre d'une fiche : la traduction anglaise d'abord (règles les plus complètes), le titre d'origine sinon."""
    got = [frame(x) for x in (e.get("title_en"), e.get("title")) if x]
    for kind in ("declaration", "rapporte"):
        for g in got:
            if g[0] == kind:
                return g
    return got[0] if got else ("fait", "", "")


# ---------------------------------------------------------------- fiches en mémoire
def _press(e):
    return "press" in (e.get("tags") or [])


_HARD = re.compile(r"\b(?:hits?|struck|killed|kills?|explod\w*|collaps\w*|crash\w*|damag\w*|exposed|abducted|kidnapp\w*|shot|tué\w*|frapp\w*|muert\w*|mortos?)\b", re.I)


def solid(e):
    """Une réaction non relue par l'IA ne garde sa place que si elle dit un fait précis (bilan, impact) : « Red Cross examines gaps
    after August floods » commente une crue de l'été, sans rien apprendre de neuf."""
    from . import bilan_humain
    text = of(e)[1]
    return "ai" in (e.get("tags") or []) or bool(_HARD.search(text)) or any(bilan_humain.read(text))


def recast(e, gaz):
    """Replace une fiche « réaction » sur l'incident qu'elle commente : catégorie, gravité et lieu lus dans le texte du fait.
    Rend False si le lieu du fait reste inconnu (la fiche ne dit alors que l'endroit où l'on a parlé)."""
    from . import press
    kind, text, rest = of(e)
    if kind != "rapporte":
        return True
    cat, sev = press.classify(text)
    loc = None
    if "ai" not in (e.get("tags") or []):   # l'IA place déjà la fiche sur l'incident ; les mots-clés prennent le premier lieu cité
        for t in (text, rest):
            loc = gaz.locate(t, None, cat or e.get("category"), "en") if gaz else None
            if loc and loc.get("country"):
                break
        if not loc or not loc.get("country"):
            return False
        if loc.get("lat") is None:
            c = gaz.countries.by_iso2.get(loc["country"]) if hasattr(gaz, "countries") else None
            if not c:
                return False
            loc = {"country": loc["country"], "place": c["name_en"], "lat": c["label"][1], "lon": c["label"][0], "precision": "country"}
        e.update(country=loc["country"], place=loc.get("place") or "", lat=loc["lat"], lon=loc["lon"], precision=loc.get("precision", "city"))
    if cat:
        e["category"], e["severity"] = cat, max(int(sev or 1), min(int(e.get("severity") or 1), 3))
    return True


def run(events, gaz, now, log=print, memo=True):
    """Prépare les fiches de presse AVANT le contrôle d'entrée : titre nettoyé, genre du titre (`said`), fiche replacée sur le fait."""
    n = {"clean": 0, "declaration": 0, "rapporte": 0, "lost": 0, "accident": 0, "lieu": 0, "famille": 0}
    for e in events:
        if not _press(e):
            continue
        t = clean(e.get("title"))
        if t and t != e.get("title"):
            if e.get("headline") == e["title"]:
                e["headline"] = t
            e["title"] = t
            n["clean"] += 1
        elif not t:
            e["said"] = "publicite"
            continue
        if e.get("snippet"):
            e["snippet"] = clean(e["snippet"])
        real = acte.accident(e) if e.get("category") in acte.VIOLENT else None
        if real:      # v0.212 : hélicoptère écrasé, crue, piratage : un acteur armé dans le titre n'en fait pas un conflit
            e["category"] = real
            n["accident"] += 1
        better = sens.categorie(e) if e.get("physical") is None else None
        if better and better != e.get("category"):   # v0.224 : bousculade, accident de car, incendie, frappe prise pour une grève
            e["category"] = better
            n["famille"] += 1
        sig = f"{VERSION}|{e.get('title')}|{e.get('title_en') or ''}"
        if e.get("said_sig") == sig:
            continue
        if lieu.revoir(e, gaz):   # v0.224 : mot courant ou nom composé pris pour une autre ville
            n["lieu"] += 1
        kind = of(e)[0]
        if kind == "rapporte" and (not solid(e) or not recast(e, gaz)):
            kind = "declaration"
            n["lost"] += 1
        e["said"], e["said_sig"] = kind, sig
        if kind in n:
            n[kind] += 1
    log(f"  Fait ou déclaration : {n['clean']} titre(s) nettoyé(s), {n['declaration']} déclaration(s) renvoyée(s) au Fil, "
        f"{n['rapporte']} réaction(s) replacée(s) sur l'incident commenté, {n['accident']} accident(s) ou catastrophe(s) sortis des actes violents, {n['lieu']} lieu(x) et {n['famille']} famille(s) corrigé(s)")
    return n


VERSION = 2
DAYS, NEAR_KM = 6, 120


def attach(events, log=print):
    """Une réaction à un incident déjà sur la carte n'en fait pas un second : elle retourne au Fil (même pays, même famille,
    six jours, et même lieu ou même bilan)."""
    from . import bilan_humain
    from .press import FAMILY
    fam = lambda e: "violence" if e.get("category") in ("attack", "terrorism", "armed_conflict", "crime") else FAMILY.get(e.get("category"), e.get("category"))  # noqa: E731
    base, n = {}, 0
    for e in events:
        if e.get("said") != "rapporte" and (e.get("triage") or {}).get("status") == "ok":
            base.setdefault((e.get("country"), fam(e)), []).append(e)
    for e in events:
        if e.get("said") != "rapporte" or (e.get("triage") or {}).get("status") != "ok":
            continue
        d, dead = parse_iso(e["date"]), bilan_humain.read(of(e)[1])[0]
        for b in base.get((e.get("country"), fam(e)), []):
            if not -2 * 86400 <= (d - parse_iso(b["date"])).total_seconds() <= DAYS * 86400:
                continue
            other = bilan_humain.read(b.get("title_en") or b.get("title"))[0]
            same_toll = dead and other and dead >= 3 and max(dead, other) <= 1.25 * min(dead, other)
            close = "country" not in (e.get("precision"), b.get("precision")) and haversine_km(e["lat"], e["lon"], b["lat"], b["lon"]) <= NEAR_KM
            if same_toll or (close and not (dead and other and not same_toll)):
                e["triage"] = {**(e.get("triage") or {}), "status": "context", "reason": "réaction à un fait déjà sur la carte"}
                n += 1
                break
    log(f"  Réactions rattachées à un incident déjà sur la carte : {n}")
    return n
