"""Résumé en clair d'une alerte (v0.209, demande de Stef du 26/12) : ce qui s'est passé, où, à quelle distance, et ce que cela
déclenche. Phrases construites à partir des faits retenus, sans IA : rien n'y est ajouté.

    « On signale une attaque à Dhanbad (Inde) le 26/12 à 14:10 (1), tandis qu'on annonce des annulations de vols à Ranchi (Inde),
      à 130 km (2). Ces indices réunis déclenchent une pré-alerte « Crise à l'étranger » : +60 % d'appels possibles pour TRAV. »

Les numéros (1), (2) sont ceux des repères de la carte (veille/carte_mail.py).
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
              "cal": "l'agenda porte « {what} » le {day}", "sig": "vos équipes ont signalé « {what} »", "kpi": "vos appels montent déjà ({what})",
              "chain": "nos modèles voient se former « {what} »{where}", "city": " à {p}", "region": " dans le secteur de {p}", "when": " le {d}", "fmt": "%d/%m à %H:%M", "many": " ({n} faits)",
              "same": ", au même endroit", "inside": ", dans la même zone", "away": ", à {km} km", "while": ", tandis qu", "also": " S'y ajoute un autre indice : {x}.",
              "pre": "Ces indices réunis déclenchent une pré-alerte « {name} »", "now": "Ces faits réunis déclenchent une alerte « {name} »", "one": "Ce signal déclenche à lui seul une pré-alerte « {name} »",
              "up": " : jusqu'à +{u} % d'appels attendus pour {desk}", "down": " : jusqu'à −{u} % de moyens pour {desk}", "src": " D'après {s}."},
       "en": {"rep": "{what} {was} reported{where}{when}", "ann": "{what} {was} announced{where}{when}", "warn": "{what} is in force{where}{when}",
              "cal": "the calendar shows “{what}” on {day}", "sig": "your teams reported “{what}”", "kpi": "your calls are already rising ({what})",
              "chain": "our models see “{what}” building up{where}", "city": " in {p}", "region": " in the {p} area", "when": " on {d}", "fmt": "%d/%m at %H:%M", "many": " ({n} reports)",
              "same": ", in the same place", "inside": ", within the same area", "away": ", {km} km away", "while": ", while ", "also": " Another clue adds to this: {x}.",
              "pre": "Together, these clues trigger a pre-alert “{name}”", "now": "Together, these facts trigger an alert “{name}”", "one": "This signal alone triggers a pre-alert “{name}”",
              "up": ": up to +{u}% calls expected for {desk}", "down": ": up to −{u}% capacity for {desk}", "src": " According to {s}."}}


OFFICIEL = {
    "officiel": {"fr": ("une alerte officielle appelle la population à se protéger{c}{when}",) * 2, "en": ("an official alert tells the population to take shelter{c}{when}",) * 2},
    "ciel": {"fr": ("l'espace aérien est fermé par les autorités{c}{when}",) * 2, "en": ("the airspace was closed by the authorities{c}{when}",) * 2},
    "avis": {"fr": ("un gouvernement ({g}) durcit son avis de voyage{c}{when}", "{n} gouvernements durcissent leur avis de voyage{c}{when}"),
             "en": ("one government ({g}) tightens its travel advisory{c}{when}", "{n} governments tighten their travel advisory{c}{when}")}}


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
    if o == "calendar":
        return T["cal"].format(what=t[:90], day=f"{d:%d/%m}" if d else "?")
    if o in ("signal", "kpi"):
        return T["sig" if o == "signal" else "kpi"].format(what=t[:110])
    if o == "chain":
        return T["chain"].format(what=t.split(" : ")[0].split(": ")[0][:90], where=where(x, lang) if x.get("precision") != "zone" else "")
    at = T["when"].format(d=d.strftime(T["fmt"])) if d and dated else ""
    if o in OFFICIEL:   # v0.232 : indices officiels (alerte à la population, ciel fermé, avis de voyage durci)
        c = _country(x.get("country"), lang)
        one, many_ = OFFICIEL[o][lang]
        return (many_ if n > 1 else one).format(c=f" ({c})" if c and lang == "fr" else f" in {c}" if c else "", when=at, n=n, g=(re.search(r"\(([^)]+)\)", t) or [None, "?"])[1])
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
    return d, max(0.0, d - float(a.get("reach") or 0) - float(b.get("reach") or 0))


def closest(h1, h2):
    """Les deux faits les plus proches de deux indicateurs : (fait, fait, distances ou None)."""
    A, B = (h1.get("items") or [{}])[:5], (h2.get("items") or [{}])[:5]
    best = min(((*apart(a, b), i, j) for i, a in enumerate(A) for j, b in enumerate(B) if apart(a, b)), default=None, key=lambda t: (round(t[1]), t[2] + t[3]))
    return (A[best[2]], B[best[3]], best[:2]) if best else (A[0], B[0], None)


def _cap(s):
    return s[:1].upper() + s[1:]


def prealert(r, lang, name, tz=None):
    """Résumé d'une pré-alerte ou d'une situation en cours, en deux ou trois phrases ; "" si aucun fait."""
    T, hits = TXT[lang], [h for h in r.get("hits") or [] if h.get("items")]
    if not hits:
        return ""
    num = lambda h: f" ({hits.index(h) + 1})" if len(hits) > 1 else ""  # noqa: E731
    if len(hits) == 1:
        out = _cap(clause(hits[0]["items"][0], lang, hits[0].get("n") or 1, tz)) + ". "
    else:
        a, b, km = closest(hits[0], hits[1])
        second = clause(b, lang, hits[1].get("n") or 1, tz)
        glue = T["while"] if lang == "en" else T["while"] + ("'" if second[:1] in "aeiouéèê" else "e ")
        far = "" if not km else T["inside"] if km[1] < 1 and km[0] > 15 else T["same"] if km[0] < 15 else T["away"].format(km=round(km[0]))
        out = _cap(clause(a, lang, hits[0].get("n") or 1, tz)) + num(hits[0]) + glue + second + far + num(hits[1]) + "."
        for h in hits[2:3]:
            out += T["also"].format(x=clause(h["items"][0], lang, h.get("n") or 1, tz) + num(h))
        out += " "
    capa = r.get("effect") == "capacite"
    imp = max((i for i in r.get("impacts") or [] if i.get("uplift")), key=lambda i: abs(i["uplift"]), default=None)
    out += T["one" if len(hits) == 1 else "now" if r.get("stage") == "now" else "pre"].format(name=name)
    if imp:
        out += T["down" if capa else "up"].format(u=round(abs(imp["uplift"])), desk=imp.get("desk") or imp.get("desk_name") or "?")
    return out + "."


GENERIC = "Detected in local and international press"


def event(e, lang, tz=None):
    """Phrase d'un événement dont le résumé ne dit rien (« détecté dans la presse… »)."""
    names = list(dict.fromkeys(s.get("name") for s in e.get("sources") or [] if s.get("name")))[:3]
    return _cap(clause({**e, "origin": "event"}, lang, 1, tz)) + "." + (TXT[lang]["src"].format(s=", ".join(names)) if names else "")
