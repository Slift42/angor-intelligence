"""Résumé en clair d'une alerte : ce qui se passe, où, et pourquoi. Construit à partir des faits retenus, sans IA : rien n'y est ajouté.

Pré-alerte ou situation en cours (v0.233, demande de Stef du 02/01) : UNE phrase type, comprise en cinq secondes.
    « Une pré-alerte « Inondation » est en cours pour la zone Corse (France). Cela est dû à la convergence de deux
      indices : vigilance orange pluie-inondation et 3 articles de presse (inondation). »
Dates, distances et sources viennent après, dans les blocs numérotés de l'e-mail.
Événement seul (v0.209) : « On signale une attaque à Dhanbad (Inde) le 26/12 à 14:10. »
"""
import re

from .geo import haversine_km
from .model import parse_iso

NOUN = {   # catégorie : (français, anglais, pluriel en anglais)
    "armed_conflict": ("des combats ou une frappe", "fighting or a strike", False), "attack": ("une attaque", "an attack", False),
    "terrorism": ("une attaque terroriste", "a terrorist attack", False), "crime": ("un acte criminel grave", "a serious crime", False),
    "unrest": ("des troubles ou une manifestation", "unrest or a protest", False), "political": ("une crise politique", "a political crisis", False),
    "earthquake": ("un séisme", "an earthquake", False), "cyclone": ("un cyclone", "a cyclone", False), "storm": ("une tempête", "a storm", False),
    "flood": ("une inondation", "flooding", False), "wildfire": ("un feu de forêt", "a wildfire", False), "volcano": ("une activité volcanique", "volcanic activity", False),
    "drought": ("une sécheresse", "a drought", False), "landslide": ("un glissement de terrain", "a landslide", False),
    "extreme_temp": ("des températures extrêmes", "extreme temperatures", True), "health": ("une alerte sanitaire", "a health alert", False),
    "cyber": ("un incident informatique", "a cyber incident", False), "infrastructure": ("une perturbation des réseaux ou des transports", "a network or transport disruption", False),
    "diplomatic": ("une tension diplomatique", "a diplomatic tension", False), "other": ("un incident", "an incident", False)}
# plus précis que la catégorie : ce que dit le titre (français ou anglais)
SAID = [(re.compile(rx, re.I), *n) for rx, *n in [
    (r"(?:airports?|a[ée]roports?)\b.{0,30}\b(?:clos|ferm|shut)|\b(?:clos|ferm|shut)\w*.{0,25}\b(?:airports?|a[ée]roports?)|airspace.{0,20}clos|espace a[ée]rien.{0,20}ferm", "une fermeture d'aéroport", "an airport closure", False),
    (r"\b(?:vols?|flights?)\b.{0,25}\b(?:annul|cancel)|\b(?:annul|cancel)\w*.{0,25}\b(?:vols?|flights?)\b", "des annulations de vols", "flight cancellations", True),
    (r"couvre-feu|curfew", "un couvre-feu", "a curfew", False), (r"[ée]tat d'urgence|state of emergency", "un état d'urgence", "a state of emergency", False),
    (r"coup d.[ée]tat|\bcoup (?:attempt|bid)", "une tentative de coup d'État", "a coup attempt", False),
    (r"blackout|power (?:outage|cut|failure)s?|without power|coupures? (?:de courant|d'[ée]lectricit[ée])|panne (?:de courant|d'[ée]lectricit[ée]|g[ée]ante)|priv[ée]s? d'[ée]lectricit[ée]", "une coupure de courant", "a power outage", False),
    (r"(?:road|highway|motorway|carretera)s?\b.{0,40}\b(?:block|clos|cut)|\b(?:block|clos)\w*.{0,25}\b(?:road|highway|motorway)|(?:route|autoroute|axe)s?\b.{0,40}\b(?:bloqu|coup|ferm)|bloqueos?", "des routes coupées", "road closures", True),
    (r"landslides?|glissements? de terrain|mudslides?|huaico", "un glissement de terrain", "a landslide", False),
    (r"[ée]vacuat|[ée]vacu[ée]", "une évacuation", "an evacuation", False), (r"rapatri|repatriat", "un rapatriement", "a repatriation", False),
    (r"\b(?:on strike|gr[èe]ves?|walkout|general strike|strike action)\b", "une grève", "a strike", False)]]
TXT = {"fr": {"rep": "on signale {what}{where}{when}", "ann": "on annonce {what}{where}{when}", "warn": "une {what} est en vigueur{where}{when}",
              "city": " à {p}", "region": " dans le secteur de {p}", "when": " le {d}", "fmt": "%d/%m à %H:%M", "many": " ({n} faits)",
              "src": " D'après {s}."},
       "en": {"rep": "{what} {was} reported{where}{when}", "ann": "{what} {was} announced{where}{when}", "warn": "{what} is in force{where}{when}",
              "city": " in {p}", "region": " in the {p} area", "when": " on {d}", "fmt": "%d/%m at %H:%M", "many": " ({n} reports)",
              "src": " According to {s}."}}


def _country(iso, lang):
    from .minimap import _countries
    c = _countries().by_iso2.get(iso or "")
    return c[f"name_{lang}"] if c else ""


def _fr(prefix, p):
    """« à Le Caire » → « au Caire », « de Alep » → « d'Alep »."""
    if prefix.endswith(" à ") and p.startswith(("Le ", "Les ")):
        return prefix[:-2] + ("aux " + p[4:] if p.startswith("Les ") else "au " + p[3:])
    return prefix[:-3] + "d'" + p if prefix.endswith(" de ") and re.match(r"[aeiouyhéèêâîôAEIOUYHÉÈÊÂÎÔ]", p) else prefix + p


def where(x, lang):
    T, c = TXT[lang], _country(x.get("country"), lang)
    p = re.split(r"[,;(]", str(x.get("place") or ""))[0].strip()[:42]
    if p and p.lower() not in (c.lower(), "") and x.get("precision") != "country":
        out = T["city" if x.get("precision") in ("city", "exact", None) else "region"]
        out = _fr(out.replace("{p}", ""), p) if lang == "fr" else out.format(p=p)
        return out + (f" ({c})" if c else "")
    if not c:
        return ""
    return f" ({c}, lieu non précisé)" if lang == "fr" else f" in {c} (exact place not given)"


def _title(x, lang):
    return " ".join(str(x.get("label_en" if lang == "en" else "label_fr") or x.get("label") or x.get(f"title_{lang}") or x.get("title") or "").split())


def noun(x):
    """(français, anglais, pluriel) : ce que rapporte le titre, sinon sa catégorie."""
    titles = " | ".join(str(x.get(k) or "") for k in ("label_en", "label_fr", "label", "title_en", "title_fr", "title"))
    if x.get("category") not in ("terrorism", "armed_conflict", "attack", "earthquake"):
        for rx, fr, en, many in SAID:
            if rx.search(titles):
                return fr, en, many
    return NOUN.get(x.get("category"), NOUN["other"])


def clause(x, lang, n=1, tz=None, dated=True):
    """Une proposition sur un fait : « on signale une attaque à Dhanbad (Inde) le 26/12 à 14:10 »."""
    T, o, t = TXT[lang], x.get("origin") or "event", _title(x, lang)
    d = parse_iso(x.get("at") or x.get("date")).astimezone(tz) if (x.get("at") or x.get("date")) else None
    at = T["when"].format(d=d.strftime(T["fmt"])) if d and dated else ""
    if o == "event" and x.get("kind") == "prevision" and " – " in t:
        w = t.split(" – ")[0]
        w = w[:1].lower() + w[1:]
        if lang == "en":
            w = ("an " if w[:1] in "aeiou" else "a ") + w
        if lang == "en" or w.startswith("vigilance"):
            return T["warn"].format(what=w, where=where(x, lang), when="")
    fr, en, many = noun(x)
    key = "ann" if x.get("kind") == "prevision" else "rep"
    return T[key].format(what=fr if lang == "fr" else en, was="were" if many else "was", where=where(x, lang), when=at) + (T["many"].format(n=n) if n > 1 else "")


def _placed(x):
    return x.get("lat") is not None and x.get("lon") is not None and x.get("precision") != "country"


def apart(a, b):
    """(km de centre à centre, km de bord à bord) entre deux indices situés, sinon None ; une chaîne vaut par son point le plus proche."""
    pa, pb = [[p for p in (x.get("pts") or [x]) if p.get("lat") is not None] if x.get("pts") or _placed(x) else [] for x in (a, b)]
    if not pa or not pb:
        return None
    d = min(haversine_km(p["lat"], p["lon"], q["lat"], q["lon"]) for p in pa for q in pb)
    r = max(float(a.get("reach") or 0), float(b.get("reach") or 0))   # v0.233 : un seul rayon, 100 km au plus d'un pays à l'autre (même règle que le moteur)
    return d, max(0.0, d - (min(r, 100.0) if a.get("country") and b.get("country") and a["country"] != b["country"] else r))


def closest(h1, h2):
    """Les deux faits les plus proches de deux indicateurs : (fait, fait, distances ou None)."""
    A, B = (h1.get("items") or [{}])[:5], (h2.get("items") or [{}])[:5]
    best = min(((*apart(a, b), i, j) for i, a in enumerate(A) for j, b in enumerate(B) if apart(a, b)), default=None, key=lambda t: (round(t[1]), t[2] + t[3]))
    return (A[best[2]], B[best[3]], best[:2]) if best else (A[0], B[0], None)


def _cap(s):
    return s[:1].upper() + s[1:]


# v0.233 (demande de Stef du 02/01) : type de risque en deux ou trois mots, par scénario
TYPES = {"TEMPETE": ("Tempête", "Storm"), "CRUE": ("Inondation", "Flooding"), "FROID": ("Neige et verglas", "Snow and ice"), "CHALEUR": ("Canicule", "Heatwave"),
         "DEPARTS": ("Trafic routier chargé", "Heavy road traffic"), "GREVE": ("Grève des transports", "Transport strike"), "GREVE_EMEUTES": ("Émeutes", "Riots"),
         "ETRANGER": ("Crise à l'étranger", "Crisis abroad"), "DEMO_COUPURE": ("Coupure d'électricité ou de réseau", "Power or network outage"), "DEMO_ROUTES": ("Routes coupées", "Road closures"),
         "DEMO_AERIEN": ("Vols perturbés", "Flight disruption"), "DEMO_EVAC": ("Sécurité dégradée", "Deteriorating security"), "CAPA_PRESTA": ("Prestataires indisponibles", "Providers unavailable"),
         "CAPA_TEL": ("Panne téléphonique ou informatique", "Phone or IT outage"), "CAPA_SANTE": ("Absences dans les équipes", "Staff absences"), "TEMPETE_HAB": ("Tempête", "Storm"),
         "VERGLAS_AUTO": ("Neige et verglas", "Snow and ice"), "FEU_HAB": ("Feu de végétation", "Wildfire"), "CRUE_HAB": ("Inondation", "Flooding"), "CANICULE_SANTE": ("Canicule", "Heatwave"),
         "AEROPORT_TRAV": ("Vols perturbés", "Flight disruption")}
LEAD = {"fr": {"pre": "Une pré-alerte « {t} » est en cours pour la zone {z}.", "now": "Une situation « {t} » est en cours pour la zone {z}.", "pre0": "Une pré-alerte « {t} » est en cours.", "now0": "Une situation « {t} » est en cours.",
               "why": " Cela est dû à la convergence de {n} : {x}.", "one": " Cela est dû à un seul indice, très fort : {x}.", "n": ("plusieurs faits", "deux indices", "trois indices"), "and": " et ",
               "news": ("un article de presse ({w})", "{n} articles de presse ({w})"), "kpi": "hausse de vos appels", "signal": "signalement de vos équipes", "calendar": "échéance de l'agenda ({x})", "chain": "conditions prévues « {x} »",
               "officiel": "alerte officielle à la population", "ciel": "espace aérien fermé", "avis": "avis de voyage durci ({g})"},
        "en": {"pre": "A “{t}” pre-alert is in progress for the {z} area.", "now": "A “{t}” situation is ongoing in the {z} area.", "pre0": "A “{t}” pre-alert is in progress.", "now0": "A “{t}” situation is ongoing.",
               "why": " It is due to the convergence of {n}: {x}.", "one": " It is due to a single, very strong clue: {x}.", "n": ("several facts", "two clues", "three clues"), "and": " and ",
               "news": ("one news article ({w})", "{n} news articles ({w})"), "kpi": "rise in your calls", "signal": "report from your teams", "calendar": "calendar date ({x})", "chain": "forecast conditions “{x}”",
               "officiel": "official alert to the population", "ciel": "closed airspace", "avis": "tightened travel advisory ({g})"}}


def type_of(r, lang, name=""):
    t = TYPES.get(str(r.get("code") or ""))
    return t[lang == "en"] if t else re.sub(r"^Cha[iî]ne · ", "", name)


def clue(h, lang):
    """Un indice en quelques mots : « vigilance orange pluie-inondation », « 3 articles de presse (inondation) »."""
    T, items = LEAD[lang], h["items"]
    x = items[0]
    o, t = x.get("origin") or "event", _title(x, lang)
    if o in ("kpi", "signal", "officiel", "ciel"):
        return T[o]
    if o == "avis":
        g = list(dict.fromkeys(m[1] for y in items if (m := re.search(r"\(([^)]+)\)", _title(y, lang)))))
        return T["avis"].format(g=", ".join(g[:3]) or "?")
    if o == "calendar":
        return T["calendar"].format(x=t[:60])
    if o == "chain":
        return T["chain"].format(x=t.split(" : ")[0].split(": ")[0][:60])
    head = t.split(" – ")[0].strip()
    if o == "event" and " – " in t and len(head) <= 70 and not re.match(r"(?:RN|[ADN]\d|N\d)", head):
        return head[:1].lower() + head[1:] if not head[1:2].isupper() else head
    fr, en, _many = noun(x)
    word = re.sub(r"(^| ou )(?:une?|des|l')\s*", r"\1", fr) if lang == "fr" else re.sub(r"(^| or )an? ", r"\1", en)
    n = h.get("n") or len(items)
    return T["news"][n > 1].format(n=n, w=word) if o == "news" else word


def prealert(r, lang, name, tz=None, zone=""):
    """La phrase type, comprise en cinq secondes : type de risque, zone, indices qui convergent ; "" si aucun fait. Le reste vient après."""
    hits = [h for h in r.get("hits") or [] if h.get("items")]
    if not hits:
        return ""
    T, key = LEAD[lang], "now" if r.get("stage") == "now" else "pre"
    clues = list(dict.fromkeys(clue(h, lang) for h in hits[:3]))
    out = T[key if zone else key + "0"].format(t=type_of(r, lang, name), z=zone)
    return out + T["one" if len(hits) == 1 else "why"].format(n=T["n"][len(clues) - 1], x=clues[0] if len(clues) == 1 else ", ".join(clues[:-1]) + T["and"] + clues[-1])


GENERIC = "Detected in local and international press"


def event(e, lang, tz=None):
    """Phrase d'un événement dont le résumé ne dit rien (« détecté dans la presse… »)."""
    names = list(dict.fromkeys(s.get("name") for s in e.get("sources") or [] if s.get("name")))[:3]
    return _cap(clause({**e, "origin": "event"}, lang, 1, tz)) + "." + (TXT[lang]["src"].format(s=", ".join(names)) if names else "")
