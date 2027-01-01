"""Où le fait s'est-il passé ? Garde-fous de lieu sans IA (v0.224, état des lieux du 01/01/2027).

    « Pelo menos 60 mortos em avalanche na Caxemira indiana »   l'adjectif « indiana » n'est pas l'État américain
    « Banjir Bandang Terjang Parigi Moutong, Sulteng »          Parigi Moutong est un district indonésien, pas Paris
    « בן 25 פונה לרמב"ם » (évacué)                              ce verbe hébreu s'écrit comme Pune
    « … en Pamplona, Norte de Santander »                       la province citée dit que c'est la Pamplona de Colombie
    « ataque nocturno de Rusia contra Ucrania »                 l'attaquant est cité en premier, la victime est le lieu
Trois aides, utilisées par press.Gazetteer : des noms composés reconnus en entier (LIEUX), des mots courants qui ne valent lieu
qu'après une préposition (config/lieux_pieges.json), et la casse du titre (un nom de pays s'écrit avec une majuscule).
"""
import json
import re

from .config import ROOT

# nom composé normalisé → (pays, nom affiché, latitude, longitude). Il l'emporte sur tout mot qu'il contient.
LIEUX = {}


def _add(names, iso, place, lat, lon):
    for n in names:
        LIEUX[n] = (iso, place, lat, lon)


_add(["parigi moutong", "parimo"], "ID", "Parigi Moutong", 0.60, 120.50)
_add(["sulawesi tengah", "sulteng", "central sulawesi"], "ID", "Central Sulawesi", -1.43, 121.45)
_add(["norte de santander"], "CO", "Norte de Santander", 7.95, -72.90)
_add(["caxemira indiana", "cachemira india", "cachemire indien", "indian kashmir", "kashmir indiano", "indian-administered kashmir", "indisches kaschmir",
      "jammu and kashmir", "jammu-et-cachemire", "jammu y cachemira", "jammu e caxemira", "j&k", "caxemira", "cachemira", "cachemire", "kaschmir"], "IN", "Jammu and Kashmir", 34.08, 74.80)
_add(["azad kashmir", "pakistani kashmir", "pakistan-administered kashmir", "cachemire pakistanais", "cachemira pakistani"], "PK", "Azad Kashmir", 34.37, 73.47)
_add(["republica democratica do congo", "republica democratica del congo", "repubblica democratica del congo", "demokratische republik kongo",
      "demokratischen republik kongo", "republique democratique du congo", "democratic republic of the congo", "democratic republic of congo"], "CD", "", None, None)
_add(["tel aviv", "tel-aviv", "תל אביב", "тель-авив", "тель-авиве", "تل أبيب", "تل ابيب"], "IL", "Tel Aviv", 32.08, 34.78)
_add(["חיפה", "בחיפה"], "IL", "Haifa", 32.82, 34.99)
_add(["ירושלים", "בירושלים"], "IL", "Jerusalem", 31.77, 35.22)
_add(["puno"], "PE", "Puno", -15.84, -70.02)
_add(["cabo delgado"], "MZ", "Cabo Delgado", -12.35, 39.60)
_add(["south kordofan", "kordofan du sud", "جنوب كردفان"], "SD", "South Kordofan", 11.00, 29.70)
_add(["north kivu", "nord-kivu", "nord kivu"], "CD", "North Kivu", -0.80, 29.00)
_add(["south kivu", "sud-kivu", "sud kivu"], "CD", "South Kivu", -3.00, 28.30)
_add(["west java", "jawa barat", "jabar"], "ID", "West Java", -6.90, 107.60)
_add(["east java", "jawa timur", "jatim"], "ID", "East Java", -7.60, 112.50)
_add(["central java", "jawa tengah", "jateng"], "ID", "Central Java", -7.20, 110.20)
_add(["mato grosso do sul"], "BR", "Mato Grosso do Sul", -20.77, -54.79)
_add(["rio grande do sul"], "BR", "Rio Grande do Sul", -30.03, -51.23)
_add(["rio grande do norte"], "BR", "Rio Grande do Norte", -5.79, -36.50)
_add(["buenos aires lake"], "CL", "General Carrera", -46.50, -72.00)
_add(["santiago del estero"], "AR", "Santiago del Estero", -27.78, -64.26)
_add(["santiago de cuba"], "CU", "Santiago de Cuba", 20.02, -75.82)
_add(["santiago de cali"], "CO", "Cali", 3.45, -76.53)
_add(["valle del cauca"], "CO", "Valle del Cauca", 3.80, -76.60)
_add(["new south wales", "nouvelle-galles du sud"], "AU", "New South Wales", -32.00, 147.00)
_add(["british columbia", "colombie-britannique", "columbia britanica"], "CA", "British Columbia", 53.70, -127.60)
_add(["cote d'azur"], "FR", "Nice", 43.70, 7.27)
_add(["new york times", "washington post", "washington dc's"], "", "", None, None)   # journaux : jamais un lieu
# écritures sans espace : cherchés comme suite de caractères
VILLES = {"Tel Aviv", "Haifa", "Jerusalem", "Santiago de Cuba", "Cali", "Nice"}   # les autres sont des régions
LIEUX_COLLES = {"北海道": ("JP", "Hokkaido", 43.06, 141.35), "福島県": ("JP", "Fukushima", 37.75, 140.47), "沖縄": ("JP", "Okinawa", 26.21, 127.68)}

_RX = re.compile(r"(?<![\w&])(?:" + "|".join(sorted((re.escape(k) for k in LIEUX), key=len, reverse=True)) + r")(?![\w])")
# prénoms et noms portés par des villes : suivis d'un autre nom propre, ils désignent une personne
PRENOMS = {"vladimir", "volodymyr", "volodymyra", "anand", "santiago", "washington", "lourdes", "kent", "chelsea", "carmen", "florencia", "salvador", "francisco", "george",
           "montgomery", "jackson", "houston", "lincoln", "austin", "dallas", "paris", "sydney", "jordan", "israel", "brooklyn", "savannah", "charlotte", "владимир", "володимир"}
# sujet politique d'un mot courant, trop bref pour un lieu : « centro », « república »
GENERIQUES = {"centro", "republica", "republic", "republique", "capital", "provincia", "frontera", "puerto", "nacional", "popular", "federal", "libertad", "esperanza", "progreso",
              "paraguay", "basura", "part", "perto", "hang", "vena", "soul", "sophia", "puni", "puna", "tane", "loma", "maka", "curat", "aman", "raba", "manos", "rima", "pesta", "turan",
              "landen", "saul", "edene", "bech", "dual", "deri", "daban", "kasa", "madura", "palika", "deli", "kali", "кота", "аман"}
_pieges = None


def pieges():
    global _pieges
    if _pieges is None:
        try:
            _pieges = frozenset(json.loads((ROOT / "config" / "lieux_pieges.json").read_text(encoding="utf-8"))["mots"]) | GENERIQUES
        except (OSError, ValueError, KeyError):
            _pieges = frozenset(GENERIQUES)
    return _pieges


def compose(t):
    """(pays, lieu, lat, lon) du premier nom composé cité dans un titre normalisé, sinon None."""
    m = next((m for m in _RX.finditer(t) if LIEUX[m[0]][0]), None)
    if m:
        return LIEUX[m[0]]
    return next((v for k, v in LIEUX_COLLES.items() if k in t), None)


def masque(t):
    """Titre normalisé sans ses noms composés : « Norte de Santander » ne doit plus se lire « Santander »."""
    return _RX.sub(lambda m: " ".join("·" * len(w) for w in m[0].split(" ")), t)


def minuscules(raw_tokens, tokens):
    """Mots écrits en minuscules (et jamais avec une majuscule) dans un titre à casse : ce ne sont pas des noms propres."""
    if len(raw_tokens) != len(tokens):
        return frozenset()
    low = {k for r, k in zip(raw_tokens, tokens) if r[:1].islower()}
    up = {k for r, k in zip(raw_tokens, tokens) if r[:1].isupper()}
    return frozenset(low - up) if up else frozenset()


def personne(raw_tokens, i, key, prev_prep):
    """Le mot n° i est-il un prénom ou un nom de personne ? « Vladimir Poutine », « N. Anand », « Volodymyr Zelensky »."""
    if key not in PRENOMS or prev_prep:
        return False
    before = raw_tokens[i - 1] if i else ""
    after = raw_tokens[i + 1] if i + 1 < len(raw_tokens) else ""
    return len(before) == 1 and before.isupper() or after[:1].isupper() and not after.isupper()


# « attaque de la Russie contre l'Ukraine », « Russian strikes on Ukraine », « Angriff Russlands auf die Ukraine »
_CONTRE = re.compile(r"\b(?:contra|contre|contro|against|gegen|auf|on|sur|sobre|over|di|por|по|против|проти|على|ضد)\b")
_ACTE = re.compile(r"(?:ata[qc]\w*|attaqu\w*|attack\w*|attacc\w*|angriff\w*|strik\w*|struck|frapp\w*|bombard\w*|offensiv\w*|guerr\w*|war|invasi\w*|launch\w*|missile\w*|drone\w*|raid\w*|"
                   r"обстр\w*|удар\w*|атак\w*|هجوم|هجمات|قصف|ضربات)")


def victime(t, mentions):
    """Pays visé quand le titre cite l'attaquant puis la cible (« de Rusia contra Ucrania »), sinon None."""
    for a, b in zip(mentions, mentions[1:]):
        between = t[a[0]:b[0]]
        if a[1] != b[1] and len(between) < 60 and _CONTRE.search(between) and _ACTE.search(t[:b[0]]) and not b[3]:
            return b[1]
    return None


def revoir(e, gaz):
    """Fiche en mémoire, non lue par l'IA, dont le titre cite un nom composé ou un mot piège : replacée si un lieu sûr est cité,
    sinon ramenée au pays. Renvoie True si la fiche a bougé. Une fiche placée par l'IA ou par l'analyste n'est jamais touchée."""
    from .geo import haversine_km
    from .press import guess_lang, norm
    title = e.get("title") or ""
    if not hasattr(gaz, "country_mentions") or "ai" in (e.get("tags") or []) or e.get("geo_from") or e.get("zone") or not title:
        return False
    t = norm(title)
    words = {w for w in re.findall(r"[\w-]+", t)}
    place = norm(e.get("place") or "")
    hit = gaz.by_country.get(e.get("country")) or {}
    trapped = any((hit.get(w) or ("",))[0] == e.get("place") for w in words & (pieges() | PRENOMS))   # la ville vient d'un mot piège
    if not (compose(t) or victime(t, gaz.country_mentions(title)) or trapped):
        return False
    loc = gaz.locate(title, e.get("country"), e.get("category"), guess_lang(title))
    if not loc or not loc.get("country"):
        return False
    if loc.get("lat") is not None:
        if loc["country"] == e.get("country") and (norm(loc["place"]) == place or haversine_km(loc["lat"], loc["lon"], e["lat"], e["lon"]) < 60):
            return False
        e.update(country=loc["country"], place=loc["place"], lat=loc["lat"], lon=loc["lon"], precision=loc.get("precision", "city"))
        return True
    if loc["country"] == e.get("country") and e.get("precision") != "city":
        return False
    if loc["country"] == e.get("country") and not trapped:   # la ville vient du chapeau : on n'y touche pas
        return False
    c = gaz.countries.by_iso2.get(loc["country"]) if hasattr(gaz.countries, "by_iso2") else None
    if not c:
        return False
    e.update(country=loc["country"], place=c["name_en"], lat=c["label"][1], lon=c["label"][0], precision="country")
    return True
