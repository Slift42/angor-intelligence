"""Bilan humain chiffré de chaque incident : combien de morts et de blessés, selon qui, et si les sources sont d'accord (v0.203).

Jusqu'ici le bilan était noyé dans les titres : impossible de trier, de comparer ou de voir qu'un article dit 13 morts et un autre 27.
Règles, du plus sûr au moins sûr :
1. un bilan OFFICIEL joint à la fiche (`impact` : Croix-Rouge via IFRC GO, dégâts mesurés par Copernicus) passe devant ;
2. sinon, chaque source est lue séparément (son titre, ou sa traduction) et donne au plus un nombre de morts et un de blessés ;
3. valeur retenue : la plus haute parmi les sources qui la disent, car un bilan monte pendant les recherches ; la fourchette
   (`lo`, `hi`) est gardée dès que deux sources divergent, et `n` dit combien de sources donnent un chiffre ;
4. un chiffre CUMULÉ (« 22 000 morts depuis le début de la guerre », « 45 homicides cette année ») n'est pas le bilan de l'incident.
Rien n'est estimé : sans chiffre écrit, pas de bilan (« plusieurs morts » reste dans le titre). Aucune personne n'est nommée.

Sortie : ev["toll"] = {dead, injured, lo, hi, n, official, by, url, …}. Champs absents = non renseignés, jamais zéro par défaut.
"""
import re

from .press import _NUM_NORM, norm

MAX_PRESS = 3000      # au-delà, un titre de presse parle presque toujours d'un cumul
VAGUE = {"dozen", "dozens", "dizaine", "dizaines", "decena", "decenas", "puluhan"}   # « des dizaines » n'est pas un chiffre
_WORDS = "|".join(sorted((re.escape(k) for k in _NUM_NORM if k not in VAGUE), key=len, reverse=True))
_NUM = r"(?P<n>\d{1,3}(?:[ .,]\d{3}(?!\d))+|\d{1,6}|" + _WORDS + r")"
_DEAD = (r"(?:killed|dead|deaths?|die[ds]?|dying|fatalities|bodies|lives|morts?|tue[es]*|deces|cadavres|muert[oa]s?|muertes|mueren|murieron|fallecid[oa]s|"
         r"fallecen|asesinad[oa]s|mort[oa]s?|mortes|morrem|morreram|mortos|morti|vittime|uccis[ei]|tote[nr]?|getotet\w*|olu|halott|tewas|meninggal|"
         r"погибли|погибших|погиб|убиты|убитых|загинули|загиблих)")
_HURT = (r"(?:injured|wounded|hurt|injuries|blesses?|herid[oa]s?|lesionad[oa]s|ferid[oa]s?|feriti|verletzte?|verletzten|yarali|luka-luka|terluka|"
         r"ранен|ранены|раненых|поранені|поранених|пострадавших)")
_GAP = r"(?:\s+(?!and\b|et\b|y\b|e\b|und\b|no\b|without\b|sans\b|sin\b|after\b|apres\b|tras\b|\d|(?:" + _WORDS + r")\b)[^\W\d_][\w'-]*){0,3}?\s+"     # trois mots au plus, sans « et » ni autre nombre
_NOT_AGE = r"(?!\s*-?\s*(?:years?|yr|ans?|anos?|jahr\w*|yas\w*|month|mois|meses|day|jours?|dias|hours?|heures?|horas|km|kilomet\w*|met(?:er|re)s?|miles?|%|percent|million|billion|milliards?)(?!\w))"
_DEAD_AFTER = re.compile(r"(?<![\w.,])" + _NUM + r"(?!\w)" + _NOT_AGE + _GAP + _DEAD + r"\b", re.I)
_HURT_AFTER = re.compile(r"(?<![\w.,])" + _NUM + r"(?!\w)" + _NOT_AGE + _GAP + _HURT + r"\b", re.I)
_UPTO = r"\s+(?:(?:at least|au moins|al menos|a lo menos|pelo menos|almeno|mindestens|more than|plus de|over|nearly|around|about|some|up to|a|to|rises to|climbs to|s'eleve a|sube a|sobe para|monte a|de)\s+){0,2}"
_DEAD_BEFORE = re.compile(r"\b(?:kill(?:s|ing|ed)?|claims?|leaves?|death toll\w*|toll(?: rises| climbs)?|fait|tue|mata|matan|matou|bilan|deja|dejan|deixa)" + _UPTO
                          + _NUM + r"(?!\w)" + _NOT_AGE + r"(?!" + _GAP + _HURT + r"\b)(?!\s+" + _HURT + r"\b)(?P<tail>(?:\s+[^\W\d_][\w'-]*){0,3})", re.I)
_HURT_BEFORE = re.compile(r"\b(?:injur(?:es?|ed|ing)|wound(?:s|ed|ing)?|blesse|hiere|hieren|fere)" + _UPTO + _NUM + r"(?!\w)" + _NOT_AGE, re.I)
_FULL_VERB = re.compile(r"\b(?:kill(?:s|ing)?|claims|death toll\w*|toll(?: rises| climbs)?|tue|mata|matan|matou)\b", re.I)
# v0.210 : « attack that killed 56 Chadian soldiers », « Israeli fire has killed at least four people » : voix active
_KILLER = re.compile(r"\b(?:that|which|has|have|had|strikes?|attacks?|bombing|blast|explosion|shelling|shooting|gunmen|drones?|missiles?|fire|crash|floods?|storms?|landslide)\s+$")
# cumul sur une période ou un ensemble : pas le bilan de CET incident
CUMUL = re.compile(r"\b(?:since|in (?:\d{2,}|ten|fifteen|twenty|thirty|forty|sixty) days|en (?:\d{2,}|dix|quinze|vingt|trente|quarante) jours|en (?:\d{2,}|diez|quince|veinte|treinta) dias|so far this|this (?:year|month|week)|in (?:a|one|two|three|\d+) (?:weeks?|months?|years?)|in 20\d\d|per year|annual\w*|depuis|"
                   r"cette annee|ce mois|en (?:un|deux|trois|\d+) (?:semaines?|mois|ans)|en lo que va|este ano|desde (?:el|la|que|enero|octubre)|"
                   r"en 20\d\d|neste ano|seit|dall'inizio|entre janvier|between january|total of|overall|war dead|years? after|ans apres|anniversar\w+)\b", re.I)


# v0.204 : bêtes, pas personnes (« Drought claims eight cattle »)
_ANIMALS = re.compile(r"\b(?:cattle|cows?|calves|sheep|goats?|livestock|animals?|horses?|camels?|buffalo\w*|birds?|chickens?|poultry|dogs?|elephants?|"
                      r"bovins?|vaches?|moutons?|chevres?|betail|animaux|volailles|reses|vacas|ovejas|cabras|ganado|animales|aves|rinder|schafe|tiere)\b", re.I)


def _value(m):
    if _ANIMALS.search(m.group(0) + " " + " ".join(m.string[m.end():].split()[:1])):
        return None
    raw = m.group("n").lower()
    if raw[0].isdigit():
        n = int(re.sub(r"\D", "", raw))
        return None if 1900 <= n <= 2100 and len(raw) == 4 else n
    return _NUM_NORM.get(raw)


def _best(text, *patterns):
    vals = [v for p in patterns for m in p.finditer(text) if (v := _value(m)) is not None and 0 < v <= MAX_PRESS]
    return max(vals, default=None)


# v0.232 : chiffres qui ne sont pas un bilan (relevés le 02/01/2027 dans les fiches affichées)
_PAS_BILAN = re.compile(
    r"\b(?:man|woman|boy|girl|teenager|homme|femme|garcon|fille|hombre|mujer|nin[oa])\b[^,.;:]{0,18}?\b(?:about|around|aged?|approximately|nearly|in (?:his|her)|de|d'environ|of)\s+\d{1,3}s?\b"   # « a man about 50 was shot dead »
    r"|\b(?:mother|father|mere|pere|madre|padre)\s+(?:of|de|d')\s*\w+(?:\s+(?:children|enfants|hijos|kids))?"                     # « mother of 11 children »
    r"|\b\d+\s+(?:\w+\s+){0,2}?(?:killed|dead|morts|tues|muertos)\s+(?:or|and|and/or|ou|et|o|y)\s+(?:wounded|injured|blesses|heridos)\b(?!\s+\d)"   # « 29 dead or wounded »
    r"|\bnear\b[^.;]{0,60}\bwhere\b[^.;]*")                                                                                     # « near the factory where 20 people were killed »
_RECAP = re.compile(r"\b(?:with|con|avec|com)\s+\d+\s+(?:attacks|ataques|attaques|homicides|homicidios)\b|\b(?:ends|closes|cierra|cloture|fecha)\s+(?:january|february|march|april|may|june|july|august|"
                    r"september|october|november|december|enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b|^(?:january|february|march|april|june|july|august|september|october|november|december) ends\b")


def read(text):
    """(morts, blessés) écrits dans un titre ou une phrase ; None quand ce n'est pas dit ou que c'est un cumul."""
    t = norm(text or "")
    if not t or CUMUL.search(t) or _RECAP.search(t):
        return None, None
    t = re.sub(r"\bkilled no one\b|\bno one (?:was |is )?(?:killed|dead|hurt|injured)\b", " ", t)
    t = _PAS_BILAN.sub(" ", t)
    hurt = _best(t, _HURT_AFTER, _HURT_BEFORE)
    dead = [v for m in _DEAD_AFTER.finditer(t) if (v := _value(m)) is not None]
    for m in _DEAD_BEFORE.finditer(t):   # « leaves 40 homeless », « deja 12 detenidos » : seuls les verbes de mort se passent de complément
        if _FULL_VERB.match(m.group(0)) or (m.group(0).startswith("killed") and _KILLER.search(t[:m.start()])) or re.match(r"\s+(?:\S+\s+){0,2}" + _DEAD, m.group("tail") or ""):
            v = _value(m)
            if v is not None:
                dead.append(v)
    dead = [v for v in dead if 0 < v <= MAX_PRESS]
    return max(dead, default=None), hurt


def read_text(text):
    """Même lecture phrase par phrase (un cumul cité dans une phrase n'annule pas le bilan donné dans une autre)."""
    got = [read(x) for x in re.split(r"(?<=[a-z\)])\.\s+", text or "")[:4]]
    return max((d for d, _ in got if d is not None), default=None), max((h for _, h in got if h is not None), default=None)


def of(ev):
    """Bilan d'une fiche, ou None."""
    imp = ev.get("impact") or {}
    press_ev = "press" in (ev.get("tags") or [])
    rows = []
    for i, s in enumerate(ev.get("sources") or []):
        texts = [s.get("title") or ""]
        if i == 0:
            texts = [ev.get("title_en") or "", s.get("title") or ev.get("title") or ""]
        d = h = None
        for x in texts:
            a, b = read(x)
            d, h = d if d is not None else a, h if h is not None else b
        if i == 0 and press_ev:   # le résumé de l'article donne souvent le bilan complet que le titre arrondit (« au moins 10 »)
            a, b = read_text(ev.get("summary_en") or ev.get("summary"))
            d, h = max((x for x in (d, a) if x is not None), default=None), max((x for x in (h, b) if x is not None), default=None)
        if d is not None or h is not None:
            rows.append((d, h, s.get("name") or ev.get("source") or "", s.get("url") or ""))
    deads, hurts = [r for r in rows if r[0] is not None], [r for r in rows if r[1] is not None]
    out = {}
    if deads:
        top = max(deads, key=lambda r: r[0])
        out.update(dead=top[0], by=top[2], url=top[3], n=len({r[2].lower() for r in deads}))
        # une source qui parle d'une seule victime, ou du tout premier bilan, ne « diverge » pas : la fourchette part du quart du plus haut
        lo = min(r[0] for r in deads if r[0] * 4 >= top[0])
        if lo != top[0]:
            out.update(lo=lo, hi=top[0])
    if hurts:
        top = max(hurts, key=lambda r: r[1])
        out["injured"] = top[1]
        if "by" not in out:
            out.update(by=top[2], url=top[3], n=len({r[2].lower() for r in hurts}))
    keys = ("dead", "injured", "missing", "affected", "displaced", "buildings", "roads_km", "ha")
    if any(imp.get(k) is not None for k in keys):
        press_dead = out.get("dead")
        out.update({k: imp[k] for k in keys if imp.get(k) is not None})
        if "dead" in imp and press_dead is not None and press_dead != imp["dead"] and min(press_dead, imp["dead"]) * 4 >= max(press_dead, imp["dead"]):
            out["lo"], out["hi"] = min(press_dead, imp["dead"]), max(press_dead, imp["dead"])
        out.update(official=True, by=imp.get("by", ""), url=imp.get("url", ""), at=imp.get("at"))
        if "dead" not in imp and press_dead is not None:   # deux origines : les dégâts sont officiels, les morts viennent de la presse
            out["dead_by"] = "press"
    return out or None


VIOLENCES = {"armed_conflict", "attack", "terrorism", "unrest"}
SUBITS = VIOLENCES | {"earthquake", "flood", "storm", "cyclone", "landslide", "volcano", "wildfire", "infrastructure"}
_CIBLE = re.compile(r"\b(?:embass(?:y|ies)|consulates?|ambassades?|consulats?|embajadas?|airports?|aeroports?|aeropuertos?)\b", re.I)


def plancher(ev):
    """Gravité minimale d'après le bilan écrit (v0.232). Sans lecture par l'IA, une frappe à 58 morts restait « modérée » et les scénarios de
    crise, qui demandent « élevée », ne la voyaient pas. 4 : 50 morts et plus, sources concordantes ; 3 : 10 morts, ou 3 morts selon deux
    sources, ou ambassade ou aéroport visé dans une attaque recoupée. Jamais pour une épidémie (bilans cumulés), ni pour une fiche lue,
    relue ou mise en doute par l'IA, ni pour une fiche infirmée : leur gravité a été pesée."""
    tags = ev.get("tags") or []
    if ev.get("category") not in SUBITS or ev.get("relu_ia") or "ai" in tags or "doute_ia" in tags or (ev.get("verified") or {}).get("status") == "false":
        return 0
    if "press" not in tags and "auto-detected" not in tags:
        return 0        # source officielle : elle donne déjà sa gravité
    t, sure = ev.get("toll") or {}, ev.get("confidence") in ("high", "medium")
    dead, n = int(t.get("dead") or 0), int(t.get("n") or 0)
    if dead >= 50 and sure:
        return 4
    if dead >= 10 or (dead >= 3 and n >= 2 and sure):
        return 3
    if sure and ev.get("category") in VIOLENCES - {"unrest"} and _CIBLE.search(norm(f"{ev.get('title_en') or ''} {ev.get('title') or ''}")):
        return 3
    return 0


def run(events, log=print):
    n = gap = off = up = 0
    for e in events:
        e.pop("toll", None)
        t = of(e)
        if t:
            e["toll"] = t
            n, gap, off = n + 1, gap + ("lo" in t), off + bool(t.get("official"))
        low = plancher(e)
        if low > int(e.get("severity") or 1):
            e["severity_avant"], e["severity"], up = int(e.get("severity") or 1), low, up + 1
    log(f"  Gravité relevée d'après le bilan écrit : {up} fiche(s)")
    log(f"  Bilans humains : {n} incident(s) chiffré(s), dont {off} par une source officielle ; {gap} où les sources divergent")
    return {"n": n, "gap": gap, "official": off}
