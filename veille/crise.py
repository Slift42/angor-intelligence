"""Une crise, une fiche (v0.224, demande de Stef du 02/01/2027).

Le 01/01/2027, la tempête Éric occupait une quinzaine de fiches (Nantes, Dieppe, Saint-Malo…), l'assassinat de Cannes trois, la vague de
chaleur argentine trois. veille/dedupe.py réunit les récits d'un même fait au même endroit ; ici, quatre règles réunissent ce que le lieu
sépare :
  N  même aléa baptisé (« tempête Éric », « Storm Eric ») dans le même pays, 10 jours ;
  C  même vague de chaleur ou de froid dans le même pays, 4 jours ;
  P  même nom propre rare dans des fiches violentes du même pays, 5 jours (le nom ne sert qu'au calcul : il n'est ni gardé ni affiché) ;
  B  deux bilans lourds (10 morts ou plus) proches, mêmes 48 h et même famille : un bilan qui monte, pas deux drames.
La fiche commune garde la gravité la plus haute et toutes les sources. Les autres lieux restent dans `lieux` et dans la zone de la fiche :
un site proche de l'un d'eux est donc toujours prévenu (veille/portee.py, base « places »).
"""
import math
import re
import unicodedata

from .geo import haversine_km
from .model import parse_iso

RAYON_KM = 25            # autour de chaque lieu cité
NOMME_H, CLIMAT_H, NOM_H, BILAN_H = 240, 96, 120, 36
BILAN_KM, NOM_MAX = 80, 8
ALEAS = {"storm", "flood", "cyclone", "infrastructure", "extreme_temp", "landslide"}
VIOLENTS = {"attack", "terrorism", "armed_conflict", "crime"}
_NOM = re.compile(r"(?i:\b(?:temp[eê]te|storm|borrasca|tormenta|tempestade|tempesta|sturm(?:tief)?|orkan|hurricane|ouragan|hurac[aá]n|furac[aã]o|cyclone|cicl[oó]n|ciclone|typhoon|typhon|tif[oó]n|"
                  r"topan|siklon|taifun|d[eé]pression|depresi[oó]n|шторм|ураган|тайфун))(?i: (?:tropicale?|hivernale|subtropicale?))?[ :«\"“]+([A-ZÀ-ÝА-Я][\w'’-]{2,})")
# mots à majuscule qui suivent « storm » dans un titre anglais, sans être un nom de tempête
_PAS_NOM = set("warning warnings watch watches hits hit damage damages surge season kills kill leaves leave causes cause brings brings batter batters slams slam strikes strike sweeps sweep lashes lash "
               "threatens threat alert alerts forces force cuts cut floods flood and the over out from new near with across moves heads expected forecast chaser chasers drain drains water victims relief "
               "power prompts triggers knocks destroys rips tears hitting damaged tropical winter snow ice sur dans des les une alerte vigilance orange rouge jaune noel aux pour que qui con las los una por "
               "provoca deja afecta golpea azota para sobre perfecta solar geomagnetica electrica eléctrica wind rain january february march april may june july august september october november december "
               "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre pacific atlantic east west north south category man woman police president system systems shelter".split())
_PREP = {"in", "at", "near", "en", "a", "à", "au", "de", "del", "di", "da", "do", "em", "no", "na", "im", "bei", "nel", "nella", "von", "of", "from", "sur", "dans", "pres", "près", "cerca", "to", "vers", "via", "rue", "calle", "avenida", "barrio", "san", "santa", "saint", "sainte"}


def _plat(s):
    return "".join(c for c in unicodedata.normalize("NFKD", str(s or "").lower()) if not unicodedata.combining(c))


def _titres(e):
    return [str(t) for t in [e.get("title"), e.get("title_en"), *[s.get("title") for s in e.get("sources") or []][:6]] if t]


def nom_alea(e):
    """(clé, nom affichable) de la tempête ou du cyclone baptisé que cite la fiche, sinon None."""
    if e.get("category") not in ALEAS:
        return None
    for t in _titres(e):
        for m in _NOM.finditer(t):
            name = re.sub(r"['’]s$", "", m[1]).strip("'’-")
            key = _plat(name)
            if len(key) >= 3 and key not in _PAS_NOM and not t.isupper():
                return key, name
    return None


# groupes, institutions, jours : des noms propres partagés par des faits sans rapport
_COMMUNS = frozenset("oblast region province district state county governorate taliban talibans hezbollah houthi houthis hamas haram shabaab palestinian palestinians israeli israelis russian russians ukrainian ukrainians american americans kurdish european "
                     "police policia policiais gendarmerie national guardia nacional ejercito armee military forces security islamic state monday tuesday wednesday thursday friday saturday sunday christmas "
                     "noel navidad natal ramadan january february august september october november december breaking update minister president government ministry hospital university telegram facebook reuters".split())
_toponymes = {}


def toponymes(iso):
    """Mots des noms de villes du pays ; None si le dictionnaire de la collecte n'est pas chargé (la règle P ne joue alors pas :
    sans lui, « Nablus » passerait pour un patronyme)."""
    from . import press
    if iso not in _toponymes:
        gaz = press._GAZ.get("g")
        if not gaz:
            return None
        _toponymes[iso] = frozenset(w for k in gaz.by_country.get(iso) or {} for w in k.split() if len(w) >= 6)
    return _toponymes[iso]


def noms_rares(e):
    """Noms propres d'une fiche violente, hors lieux : ils servent à reconnaître la même affaire, et ne quittent pas le calcul."""
    lieux = set(re.findall(r"\w{3,}", _plat(f"{e.get('place') or ''} {e.get('country_name') or ''}")))
    from .press import DEMONYMS
    villes = toponymes(e.get("country"))
    if villes is None:
        return set()
    lieux |= villes | _COMMUNS | {f"{d}{s}" for d in DEMONYMS for s in ("", "s", "e", "es")}
    out = set()
    for t in _titres(e)[:3]:
        if t.isupper() or sum(w[:1].isupper() for w in t.split()) > 0.6 * len(t.split()):
            continue      # titre à majuscules partout : elles ne désignent plus un nom propre
        toks = re.findall(r"[\w'’-]+|[.:!?«»\"“”]", t)
        for i, w in enumerate(toks):
            prev = toks[i - 1] if i else "."
            j = i - 1      # « in Khan Younis » : la préposition vaut pour toute la suite de majuscules
            while j > 0 and toks[j][:1].isupper():
                j -= 1
            if j >= 0 and _plat(toks[j]) in _PREP:
                continue
            if len(w) >= 6 and w[0].isupper() and w[1:].islower() and w.isalpha() and prev not in ".:!?«\"“" and _plat(prev) not in _PREP and _plat(w) not in lieux:
                out.add(_plat(w))
    return out


def _mots(e):
    """Mots d'au moins cinq lettres du titre, hors vocabulaire courant de la violence."""
    from .dedupe import GENERIC
    return {w for w in re.findall(r"\w{5,}", _plat((_titres(e) or [""])[0])) if w not in GENERIC and w not in _COMMUNS and w not in _BANALS}


_BANALS = frozenset("attack attaque ataque killed injured wounded muerto muertos heridos mort morts blesse blesses strike drone drones police people dead shooting fusillade tiroteo balacera contra entre apres "
                    "after against three civilians soldiers soldats homme hombre hombres hommes femme mujer personas personnes".split())


def _heures(a, b):
    return abs((parse_iso(a["date"]) - parse_iso(b["date"])).total_seconds()) / 3600


def _morts(e):
    from .bilan_humain import read
    return max([read(t)[0] or 0 for t in _titres(e)[:4]] or [0])


def _monte(a, ma, b, mb):
    """Le second bilan prolonge-t-il le premier ? Il ne baisse pas, le mode d'action est le même, et un mot rare (hors lieu) ou la ville
    est partagé. Réunir à tort deux drames est pire que les laisser séparés (tools/eval_recoupement.py)."""
    from .dedupe import GENERIC, WEAPONS, _digest, _place_words, _regression
    (ta, _, _, wa), (tb, _, _, wb) = _digest(a), _digest(b)
    if _regression(a, b, ma, mb, _heures(a, b)) or _heures(a, b) >= 6 and (ma > mb) == (a["date"] < b["date"]) and ma != mb:
        return False
    if (wa & WEAPONS) and (wb & WEAPONS) and not (wa & wb & WEAPONS):
        return False
    core = {w for w in ta & tb if not w.isdigit()} - _place_words(a) - _place_words(b) - GENERIC - {"killed", "injured"}
    return len(core) >= 2


def _cercle(lat, lon, km=RAYON_KM, n=10):
    return [[round(lat + km / 110.57 * math.sin(2 * math.pi * i / n), 3),
             round(lon + km / (111.32 * max(0.1, math.cos(math.radians(lat)))) * math.cos(2 * math.pi * i / n), 3)] for i in range(n)]


def reunir(group, nom=None):
    """Fiche commune d'un groupe : la plus grave, puis la plus récente, sert de base."""
    from .dedupe import PRECISION_RANK, _combine
    from .portee import zone_of
    texts = " | ".join(_plat(t) for e in group for t in _titres(e))
    cite = {e["id"]: texts.count(_plat(e.get("place"))) if len(_plat(e.get("place"))) > 3 else 0 for e in group}   # « à Cannes », pas « à Angers »
    violent = group[0].get("category") in VIOLENTS
    group = sorted(group, key=lambda e: (e.get("precision") == "country", -cite[e["id"]] if violent else 0, -(e.get("severity") or 1), -_morts(e), PRECISION_RANK.get(e.get("precision"), 4), e["id"]))
    lieux, seen = [], set()
    for e in group:
        for x in e.get("lieux") or [{"place": e.get("place"), "lat": e.get("lat"), "lon": e.get("lon"), "precision": e.get("precision")}]:
            key = _plat(x.get("place"))
            if x.get("lat") is not None and x.get("precision") != "country" and key and key not in seen:
                seen.add(key)
                lieux.append({"place": x["place"], "lat": x["lat"], "lon": x["lon"]})
    out = _combine(group)
    if len(lieux) > 1:
        out["lieux"] = lieux[:25]
        if not violent and (not (out.get("zone") or {}).get("p") or out["zone"].get("places")):   # un aléa a une étendue, un meurtre non
            z = zone_of([_cercle(x["lat"], x["lon"]) for x in out["lieux"]], (group[0]["lat"], group[0]["lon"]))
            if z:
                out["zone"] = {"km": z["km"], "p": z["p"], "by": "", "places": True}
    if nom:
        out["episode"] = nom
    return out


def grouper(events, log=None):
    """Applique les quatre règles aux fiches de presse et GDELT. Une fiche officielle (vigilance, séisme mesuré) n'est jamais absorbée."""
    items = [e for e in events if e.get("source") in ("Press", "GDELT") and e.get("date") and e.get("country") and e.get("lat") is not None]
    parent = {e["id"]: e["id"] for e in items}
    noms = {}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def unir(rows, hours, near=None):
        rows = sorted(rows, key=lambda e: e["date"])
        for a, b in zip(rows, rows[1:]):
            if _heures(a, b) <= hours and (near is None or near(a, b)):
                parent[find(b["id"])] = find(a["id"])

    par_nom, par_climat, par_propre = {}, {}, {}
    for e in items:
        n = nom_alea(e)
        if n:
            par_nom.setdefault((e["country"], n[0]), []).append(e)
            noms.setdefault((e["country"], n[0]), {}).setdefault(n[1], 0)
            noms[(e["country"], n[0])][n[1]] += 1
        if e.get("category") == "extreme_temp":
            from .titres import kind
            par_climat.setdefault((e["country"], kind(e, _titres(e)[:2])[0].split("_")[0]), []).append(e)
        if e.get("category") in VIOLENTS:
            for w in noms_rares(e):
                par_propre.setdefault(w, []).append(e)
    for k, rows in par_nom.items():
        if len(rows) > 1:
            unir(rows, NOMME_H)
    for rows in par_climat.values():
        unir(rows, CLIMAT_H, lambda a, b: haversine_km(a["lat"], a["lon"], b["lat"], b["lon"]) <= 900)
    for w, rows in par_propre.items():
        if 2 <= len(rows) <= NOM_MAX and len({e["country"] for e in rows}) == 1:
            unir(rows, NOM_H, lambda a, b, w=w: bool((_mots(a) & _mots(b)) - {w}))   # le nom, et au moins un autre mot rare
    graves = {}
    for e in items:
        if e.get("severity", 1) >= 2 and (m := _morts(e)) >= 10:
            fam = "violence" if e["category"] in VIOLENTS else e["category"]
            graves.setdefault((e["country"], fam), []).append((e, m))
    for rows in graves.values():
        for i, (a, ma) in enumerate(rows):
            for b, mb in rows[i + 1:]:
                if _heures(a, b) <= BILAN_H and max(ma, mb) <= 2.5 * min(ma, mb) and haversine_km(a["lat"], a["lon"], b["lat"], b["lon"]) <= BILAN_KM and _monte(a, ma, b, mb):
                    parent[find(b["id"])] = find(a["id"])

    groups = {}
    for e in items:
        groups.setdefault(find(e["id"]), []).append(e)
    replace, gone = {}, set()
    for rows in groups.values():
        if len(rows) < 2:
            continue
        key = next((n for e in rows if (n := nom_alea(e)) and len(par_nom[(e["country"], n[0])]) > 1), None)
        nom = max((c := noms[(rows[0]["country"], key[0])]), key=c.get) if key else None
        one = reunir(rows, nom)
        replace[one["id"]] = one
        gone |= {e["id"] for e in rows if e["id"] != one["id"]}
    if log and replace:
        log(f"  Une crise, une fiche : {len(gone)} fiche(s) réunie(s) dans {len(replace)} fiche(s) commune(s)")
    return [replace.get(e["id"], e) for e in events if e["id"] not in gone] if replace else events
