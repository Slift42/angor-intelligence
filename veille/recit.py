"""Le fait en une phrase (v0.212, demande de Stef du 27/12) : quoi, par qui, où, quand, avec quel bilan, revendiqué ou non.

    « Une attaque de drones contre un poste de police, attribuée à l'ELN par les sources, a fait 3 blessés à Saravena (Colombie)
      le 26 décembre 2026. »

Construit à partir de la fiche (type et cible lus dans les titres, bilan, lieu, date), en français et en anglais, sans IA. L'auteur
n'est cité que si un titre le désigne : un groupe ou une armée, jamais une personne. Ce que les sources ne disent pas est dit
(« aucun bilan », « auteur non précisé »), jamais comblé. Champs : fact_fr, fact_en, affichés au-dessus de l'extrait de la source.
"""
import re

from . import acte, titres
from .model import parse_iso
from .phrases import _country, _fr

I = re.I
# (français avec son article pour « à », anglais, mots) : groupes, armées et acteurs génériques
WHO = [
    ("l'État islamique", "Islamic State", r"isis|isil|islamic state|daesh|iswap|iscap|état islamique|estado islámico|داعش"), ("Boko Haram", "Boko Haram", r"boko haram|بوكو حرام"),
    ("Al-Chabab", "Al-Shabaab", r"al-? ?shabaab|shabaab|chabab"), ("le JNIM", "JNIM", r"jnim|gsim"), ("le TTP", "the TTP", r"ttp|tehreek-e-taliban"), ("l'Armée de libération du Baloutchistan", "the Baloch Liberation Army", r"bla\b|baloch liberation"),
    ("les Houthis", "the Houthis", r"houthis?|حوثي\w*|الحوثيين"), ("le Hezbollah", "Hezbollah", r"hezbollah|حزب الله"), ("le Hamas", "Hamas", r"hamas"), ("les FSR", "the RSF", r"rsf|fsr|rapid support forces|الدعم السريع"),
    ("le M23", "M23", r"m23"), ("les ADF", "the ADF", r"adf"), ("la CODECO", "CODECO", r"codeco"), ("les rebelles FRN", "FRN rebels", r"frn"), ("l'ELN", "the ELN", r"eln"), ("des dissidents des FARC", "FARC dissidents", r"farc|disidencias?|dissidents?"),
    ("la NPA", "the NPA", r"npa"), ("Lakurawa", "Lakurawa", r"lakurawa"), ("les talibans", "the Taliban", r"taliban"), ("les Gardiens de la révolution iraniens", "Iran's Revolutionary Guards", r"irgc|revolutionary guards?"),
    ("la Russie", "Russia", r"russians?|russia|rus[oa]s?|russes?|rusia"), ("l'Ukraine", "Ukraine", r"ukrainians?|ukraine|ucrani\w+"), ("Israël", "Israel", r"israeli|israel|idf|israélien\w*|israel[ií]\w*|إسرائيلي\w*"), ("l'Iran", "Iran", r"iranian|iran"),
    ("la coalition saoudienne", "the Saudi-led coalition", r"saudi(?:-led)?(?: coalition)?|saoudien\w*|saud[ií]\w*|سعودي\w*"), ("les États-Unis", "the United States", r"us forces|u\.s\. forces|us|american"), ("le Pakistan", "Pakistan", r"pakistani|pakistan"),
    ("l'armée birmane", "the Myanmar military", r"myanmar(?: military| army| junta)?|junta"), ("l'armée soudanaise", "the Sudanese army", r"sudan(?:ese)? army|saf"), ("des colons israéliens", "Israeli settlers", r"settlers"),
    ("les forces de sécurité", "security forces", r"troops|soldiers|security forces|army|military|police|fama"), ("des bandits armés", "armed bandits", r"bandits?|bandidos"), ("des insurgés", "insurgents", r"insurgents?|insurgentes?|militants?|rebels?"),
    ("des hommes armés non identifiés", "unidentified gunmen", r"gunm[ae]n|armed men|hommes armés|hombres armados|delincuentes armados")]
_BEFORE = r"(?:attack\w*|strikes?|struck|raid\w*|shell\w*|bomb\w*|ambush\w*|kill\w*|shoot\w*|open(?:s|ed)? fire|abduct\w*|kidnap\w*|hits?|storm\w*|fires?|launch\w*|target\w*|airstrikes?|air strikes?|drones?|missiles?|rockets?|artillery|neutrali[sz]\w*|gun down|set fire|frapp\w+|attaqu\w+|bombard\w+|atac\w+|matam)"
_NOT_ACTOR = r"(?!(?: \w+){0,2} (?:positions?|targets?|members?|leaders?|commanders?|fighters?|sites?|bases?|house|home|man|woman|women|child\w*|teen|civilians?|soldiers? (?:killed|wounded)|police station|police officer)\b)"
_CLAIM = re.compile(r"\bclaims? (?:responsibility|(?:\w+ ){0,3}attacks?)|\bclaimed (?:by|responsibility)|\brevendiqu\w+|\breivindic\w+|تبنّ?[تى]", I)
_BY = r"(?:by|par|por|attributed to|attribuée? (?:à|au|aux)|blamed on|a manos de)"
_FEM = re.compile(r"^(?:Cyberattaque|Libération|Interception|Attaque|Frappe|Embuscade|Fusillade|Opération|Explosion|Grève|Manifestation|Émeute|Coupure|Panne|Rupture|Perturbation|Route|Pénurie|Tornade|Chute|Tempête|Avalanche|Vague|Fuite|Extorsion|Activité|Sécheresse|Crise|Tension|Alerte)\b")
_PLUR = re.compile(r"^(?:Affrontements|Tirs|Orages|Vents|Inondations|Troubles)\b")
_MONTHS = {"fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(),
           "en": "January February March April May June July August September October November December".split()}


def author(e):
    """(français, anglais, revendiqué) : l'auteur désigné par un titre, sinon None."""
    main, more = acte.texts(e)
    for t in main + more:
        for fr, en, words in WHO:
            w = r"(?<![\w-])(?:" + words + r")(?![\w-])"
            if re.search(_BY + r" (?:(?:the|suspected|des|les|le|la|l'|los|el) ?){0,2}" + w, t, I):
                return fr, en, bool(_CLAIM.search(t))
            m = re.search(w + _NOT_ACTOR + r"(?: [\w'-]+){0,3}? " + _BEFORE + r"\b", t, I)
            if m and not re.search(r"\b(?:on|against|over|near|in|at|contre|sur|contra|foil\w*|repel\w*|intercept\w*|condemn\w*)\b", m[0], I) \
                    and not re.search(r"\b(?:on|against|contre|contra|kill\w*|strikes?|hits?|targets?|attacks?|foil\w*|repels?|interceptions?|intercepts?) (?:the |suspected |a |an )?$", t[:m.start()], I) \
                    and not re.search(r"\b(?:intercept\w*|down(?:s|ed)|foil\w*|repel\w*|destroy\w*) (?:[\w'-]+ ){0,2}$", t[:m.start()], I):
                return fr, en, bool(_CLAIM.search(t))
    return None


def _toll(e, lang):
    t, fr, out = e.get("toll") or {}, lang == "fr", []
    for key, one, many in (("dead", "mort", "morts"), ("injured", "blessé", "blessés")) if fr else (("dead", "dead", "dead"), ("injured", "injured", "injured")):
        n = t.get(key)
        if not n:
            continue
        lo, hi = (t.get("lo"), t.get("hi")) if key == "dead" else (None, None)
        num = (f"{lo} à {hi}" if fr else f"{lo} to {hi}") if lo and hi and lo != hi else str(n)
        out.append(f"{num} {one if n == 1 and num == '1' else many}")
    return (" et " if fr else " and ").join(out)


def sentence(e, lang):
    """La phrase dans une langue, ou "" si le type d'incident n'a pas de nom assez précis."""
    kind = titres.named(e)
    name = kind[lang]
    if ":" in name or not name:
        return ""
    fr, d = lang == "fr", parse_iso(e["date"])
    day = f"{'1er' if fr and d.day == 1 else d.day} {_MONTHS[lang][d.month - 1]} {d.year}"
    c, p = titres.SHORT[lang].get(e.get("country")) or _country(e.get("country"), lang), titres.locality(e)
    if p:
        where = (_fr(" à ", p) if fr else f" in {p}") + (f" ({c})" if c else "")
    else:
        where = (f" ({c}, lieu non précisé)" if fr else f" in {c} (exact place not given)") if c else ""
    who = author(e) if e.get("category") in acte.VIOLENT else None
    if who and kind["key"] in ("intercept", "foiled", "rescue", "accident", "cyber", "operation"):
        who = None
    toll, low = _toll(e, lang), name[0].lower() + name[1:]
    if fr:
        plural, fem = bool(_PLUR.match(name)), bool(_FEM.match(name))
        end = ("e" if fem else "") + ("s" if plural else "")
        head = f"{'Des' if plural else 'Une' if fem else 'Un'} {low}"
        if who:
            a = who[0]
            if who[2]:
                a = "par " + a
            else:
                a = "aux " + a[4:] if a.startswith("les ") else "au " + a[3:] if a.startswith("le ") else "à " + a
            head += f", {'revendiqué' if who[2] else 'attribué'}{end} {a}{'' if who[2] else ' par les sources'},"
        out = f"{head} {'ont' if plural else 'a'} fait {toll}{where} le {day}." if toll else f"{head} {'sont' if plural else 'est'} signalé{end}{where} le {day}."
    else:
        plural = low.endswith(("clashes", "winds", "thunderstorms"))
        mass = plural or low in ("shelling", "flooding", "unrest")
        head = low if mass else ("an " if low[0] in "aeiou" else "a ") + low
        head = head[0].upper() + head[1:]
        if who:
            head += f", {'claimed by' if who[2] else 'attributed by the sources to'} {who[1]},"
        out = f"{head} left {toll}{where} on {day}." if toll else f"{head} {'were' if plural else 'was'} reported{where} on {day}."
    gaps = []
    if e.get("category") in acte.VIOLENT and kind["key"] not in ("intercept", "cyber"):
        if not toll:
            gaps.append("bilan chiffré" if fr else "casualty figure")
        if not who and kind["key"] not in ("clash", "operation", "accident", "rescue", "foiled"):
            gaps.append("auteur" if fr else "perpetrator")
    if gaps:
        both = len(gaps) == 2
        out += (f" Les sources lues ne donnent {'ni ' + ' ni '.join(gaps) if both else 'pas de ' + gaps[0] if gaps[0] != 'auteur' else 'pas d’auteur'}." if fr
                else f" The sources read give no {' or '.join(gaps)}.")
    return out


def add(e):
    """{fact_fr, fact_en} d'une fiche de presse ; vide si la phrase ne dirait rien de plus."""
    return {f"fact_{k}": s + lieux(e, k) for k in ("fr", "en") if (s := sentence(e, k))}


def lieux(e, lang, limit=12):
    """Autres lieux d'une fiche commune (veille/crise.py)."""
    names = [x["place"] for x in e.get("lieux") or [] if x.get("place") and x["place"] != e.get("place")]
    if not names:
        return ""
    more = len(names) - limit
    tail = (f" et {more} autres" if lang == "fr" else f" and {more} more") if more > 0 else ""
    return (" Également cités : " if lang == "fr" else " Also reported in: ") + ", ".join(names[:limit]) + tail + "."
