"""Analyse légère des titres de presse, sans IA : thème, catégorie, gravité et lieu.

- Catégorie et gravité : dictionnaires de mots-clés en 21 langues (en, fr, es, pt, de, it, nl, pl, tr, ru, uk, ar,
  he, id, th, zh, fa, ur, bn, am, so).
- Lieu : pays cité (noms anglais/français) puis ville de ce pays (GeoNames, villes > 15 000 hab.,
  noms dans toutes les langues). Le dictionnaire GeoNames (licence CC BY 4.0) est téléchargé
  automatiquement une seule fois dans data/geonames/.

C'est volontairement prudent : en cas de doute, l'article reste dans le « Fil » sans être placé
sur la carte. L'étape IA prendra le relais pour le classement fin et le résumé en anglais.
"""
import re

from . import http   # noqa: F401
# v0.229 : mots-clés, tri et lieux ont chacun leur module ; leurs noms restent accessibles ici (press.classify, press.norm…).
from .press_mots import (   # noqa: F401
    BASE_SEVERITY, CATEGORY_WORDS, ESCALATE, FAMILY, PRIORITY, norm)
from .press_tri import (   # noqa: F401
    _CONCRETE_ATTACK_RE, _MAG_RE, _NUM_NORM, aftermath, casualty_toll, classify, context, gdelt_noise, is_event, not_incident)
from .press_lieux import (   # noqa: F401
    DEMONYMS, GENERIC_SUMMARY, GEONAMES_DIR, Gazetteer, SCRIPT_COUNTRY_ALIASES, _GAZ, _cldr_country_names, demonym_place,
    gazetteer, refine_location, refine_regional, strip_media)

# ------------------------------------------------------------------ langue
_STOP = {
    "fr": " le la les des du une un et est dans pour sur avec par pas qui que aux au ont sont été après contre selon près "
          "morts mort blessés trois deux plusieurs lors cette ces ",
    "en": " the of and to a for on with is at by from after as are was has have over amid police say says said killed "
          "kill people dead injured near two three after ",
    "es": " el los las del y en un una por con para que se tras según contra muertos heridos dos tres ",
    "pt": " o os do da dos das e em um uma por com para que no na após contra mortos feridos dois três ",
    "de": " der die das und den von zu mit im nach bei auf ist ein eine für gegen tote verletzte zwei drei ",
    "it": " il lo gli di del della e un una per con che dopo contro nel morti feriti due tre ",
    "nl": " het een en van op met voor bij na tegen doden gewonden twee drie ",
    "tr": " ve bir bu ile için olarak sonra karşı ölü yaralı ",
    "id": " dan di yang ke dari untuk dengan pada ini itu tewas ",
    "pl": " i w na z do się nie że po dla przez ",
}
_STOPSETS = {k: set(v.split()) for k, v in _STOP.items()}
_CHAR_HINTS = {"fr": "éèêëçàùâîôœ", "es": "ñ¿¡áíóú", "pt": "ãõçáâêô", "de": "ßäöü", "tr": "ığşçöü", "pl": "ąęłńśźż"}


def guess_lang(text):
    """Langue probable d'un titre (écriture, puis mots-outils et accents) ; "" si incertain."""
    t = text or ""
    if re.search(r"[\u0590-\u05FF]", t):
        return "he"
    if re.search(r"[\u0600-\u06FF]", t):
        return "ur" if re.search(r"[ٹڈڑںےۓ]", t) else "fa" if re.search(r"[پچژگکی]", t) else "ar"
    if re.search(r"[\u0400-\u04FF]", t):
        return "uk" if re.search(r"[іїєґ]", t.lower()) else "ru"
    if re.search(r"[\u0E00-\u0E7F]", t):
        return "th"
    if re.search(r"[\u3040-\u30FF]", t):
        return "ja"
    if re.search(r"[\uAC00-\uD7AF]", t):
        return "ko"
    if re.search(r"[\u4E00-\u9FFF]", t):
        return "zh"
    if re.search(r"[\u1200-\u137F]", t):
        return "am"
    if re.search(r"[\u0980-\u09FF]", t):
        return "bn"
    if re.search(r"[\u0900-\u097F]", t):
        return "hi"
    low = t.lower()
    words = re.findall(r"[a-zà-ÿğışçöüñãõąęłńśźżœ]+", low)
    if len(words) < 3:
        return ""
    scores = {k: sum(2 if len(w) > 3 else 1 for w in words if w in st) for k, st in _STOPSETS.items()}
    for k, chars in _CHAR_HINTS.items():
        scores[k] += 2 * min(2, sum(1 for c in low if c in chars))
    best = max(scores, key=scores.get)
    ranked = sorted(scores.values(), reverse=True)
    return best if ranked[0] >= 2 and ranked[0] > ranked[1] else ""


def item_lang(it):
    """Langue d'un titre : celle du flux, corrigée quand l'écriture ou les mots-outils la contredisent."""
    declared = (it.get("lang") or "")[:2].lower()
    g = guess_lang(it.get("title", ""))
    if g and (not declared or (g != declared and (g in ("he", "ar", "fa", "ur", "ru", "uk", "th", "zh", "ja", "ko", "am", "bn", "hi")
                                                  or declared == "en"))):
        return g
    return declared or g


# ------------------------------------------------------------------ assemblage
# v0.207 : réseaux écartés par décision de Stef (conditions d'utilisation, comptes anonymes). Google News reprend des publications
# Facebook comme s'il s'agissait d'un média : 24 citations sur la carte le 26/12/2026.
_EXCLUDED_RE = re.compile(r"^(?:www\.|m\.)?(?:(?:facebook|instagram|tiktok|threads|twitter)(?:\.com|\.net)?|x\.com)$", re.I)


def excluded_outlet(it):
    return any(_EXCLUDED_RE.match(str(it.get(k) or "").strip()) for k in ("outlet", "site", "name"))


def clean_outlet(name):
    """« ABC News - Breaking News, Latest News and Videos » → « ABC News » : le slogan du site n'est pas son nom."""
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    head = re.split(r"\s[-–|:]\s", name)[0]
    return head if len(name) > 35 and len(head) >= 3 and "·" not in name else name


def ai_location(ai, it, iso, cat, gaz, countries, log=None):
    """Position d'un titre lu par l'IA, dans le pays qu'elle a désigné (v0.31).

    1. le lieu nommé par l'IA, s'il est une ville connue de ce pays ;
    2. sinon une province du même nom (l'IA donne souvent « Balochistan », « North Kivu ») ;
    2 bis. sinon une petite localité de ce nom, près de la province citée par le titre ou le résumé (v0.195) ;
    3. sinon une ville citée dans le titre, à condition qu'elle soit dans ce pays (jamais Albany pour l'Albanie) ;
    4. sinon le pays seul : refine_location cherche ensuite dans le chapeau puis les provinces.
    """
    loc = {"country": iso}
    place = ai.get("place")
    if gaz and place:
        g = gaz.geocode(place, iso)
        if g:
            return dict(loc, **g, precision="city")
    if place:
        from . import admin1
        reg = admin1.find(place, iso, countries, log)
        if reg:
            return dict(reg, country=iso)
        if gaz:
            near = admin1.find(f"{it.get('title', '')} {(it.get('snippet') or '')[:300]} {ai.get('summary_en') or ''}", iso, countries, log)
            for name in dict.fromkeys([place, place.split(",")[0].strip()]):
                small = gaz.geocode_fine(name, iso, near)
                if small:
                    return dict(loc, **small, precision="city", geo_from="localite")
    if gaz:
        k = gaz.locate(it["title"], iso, cat, it.get("lang", ""))
        if k and k.get("country") == iso and "lat" in k:
            return k
    return loc


def incident_span(items):
    """Début et fin de l'incident : une heure de publication le jour même vaut mieux que le midi conventionnel d'un
    article redaté (on n'en connaît que le jour)."""
    days = [x["event_dt"] for x in items]
    exact = [x["event_dt"] for x in items if x["event_dt"] == x["date"]]
    lo, hi = min(days), max(days)
    lo_x = [d for d in exact if d.date() == lo.date()]
    hi_x = [d for d in exact if d.date() == hi.date()]
    return (min(lo_x) if lo_x else lo), (max(hi_x) if hi_x else hi)


def dating_summary(ds):
    """Base de la date d'une fiche à partir des datations de ses articles : la plus sûre l'emporte."""
    order = ["recoupee", "texte", "ia", "article"]
    best = min(ds, key=lambda d: order.index(d["basis"]))
    out = {"basis": best["basis"]}
    if best.get("evidence"):
        out["evidence"] = best["evidence"][:40]
    if any(d["check"] for d in ds):
        out["check"] = True
    if all(d["late"] for d in ds):
        out["late"] = True   # tous les articles racontent un fait antérieur de plus de 2 jours
    return out


def build(press_items, econ_items, countries, log, now, ai_results=None):
    """Transforme les titres collectés en : événements cartographiés, articles du Fil, veille économique."""
    import hashlib
    from . import datation, sens
    from .model import make_event, to_iso

    gaz = gazetteer(countries, log) if press_items else None

    seen, news, groups = set(), [], {}
    dstat = {"redated": 0, "crossed": 0, "conflict": 0, "late": 0}
    for it in press_items:
        if excluded_outlet(it):
            continue
        it["outlet"] = clean_outlet(it["outlet"])
        key = norm(it["title"])[:120]
        if key in seen:
            continue
        seen.add(key)
        ai = (ai_results or {}).get(it["title"])
        loc, ctx = None, None
        if ai is not None:
            # l'IA a lu le titre : on suit son avis (pertinence, catégorie, lieu)
            if not ai.get("relevant"):
                continue
            cat, sev = ai.get("category"), int(ai.get("severity") or 1)
            # fait physique ? avis de l'IA ; à défaut (ancienne fiche en cache), règles par mots-clés
            if ai.get("physical") is False:
                ctx = "contexte (IA)"
            elif ai.get("physical") is None and cat:
                ctx = context(it["title"], cat)
            iso = ai.get("country") or it.get("country_hint")
            if iso:
                loc = ai_location(ai, it, iso, cat, gaz, countries, log)
        else:
            cat, sev = classify(it["title"])
            if not cat:
                continue
            probe = {"title": it["title"], "category": cat}   # v0.224 : sens figuré, rétrospective, mauvaise famille (veille/sens.py)
            odd = sens.refus(probe)
            if odd and odd[0] == "noise":
                continue
            cat = sens.categorie(probe) or cat
            ctx = (odd and odd[1]) or context(it["title"], cat)   # arrestation, déclaration, analyse… : dans le Fil, pas sur la carte
            if gaz:
                loc = gaz.locate(it["title"], it.get("country_hint"), cat, it.get("lang", ""))
            elif it.get("country_hint"):
                loc = {"country": it["country_hint"]}
        it["lang"] = item_lang(it)
        # date de l'incident, pas de l'article : texte et IA recoupés (veille/datation.py, v0.123)
        it["date"] = datation._utc(it["date"])
        dd = datation.decide(it["date"], datation.from_text(f"{it['title']} {it.get('snippet') or ''}", it["date"]),
                             (ai or {}).get("event_date"))
        it["event_dt"], it["_dating"] = datation.incident_dt(it["date"], dd["day"]), dd
        redated = it["event_dt"].date() != it["date"].date()
        dstat["redated"] += redated
        dstat["crossed"] += dd["basis"] == "recoupee"
        dstat["conflict"] += dd["check"] and dd["basis"] != "article"
        dstat["late"] += dd["late"]
        loc = refine_location(loc, it, gaz, countries, log)
        uid = hashlib.sha1(key.encode()).hexdigest()[:12]
        if ai:  # titres traduits par l'IA (affichés dans la langue de la plateforme)
            it["_tfr"], it["_ten"] = ai.get("title_fr") or "", ai.get("title_en") or ""
        news.append({"id": f"press-{uid}", "source": it["outlet"], "title": it["title"], "url": it["url"],
                     **({"title_fr": it["_tfr"]} if it.get("_tfr") else {}), **({"title_en": it["_ten"]} if it.get("_ten") else {}),
                     "summary_en": (ai or {}).get("summary_en", ""),
                     "date": to_iso(it["date"]), "lang": it.get("lang", ""), "category": cat, "severity": sev,
                     **({"announced": ai["announced_date"]} if ai and ai.get("announced_date") else {}),
                     **({"event_date": dd["day"].isoformat()} if redated else {}), **({"late": True} if dd["late"] else {}),
                     "country": (loc or {}).get("country"), "place": (loc or {}).get("place", ""),
                     # v0.209 : position du lieu cité ; sans elle, un article valait pour tout le pays dans les pré-alertes
                     **({"lat": round(loc["lat"], 3), "lon": round(loc["lon"], 3), "precision": loc.get("precision", "city")} if loc and loc.get("lat") is not None else {}),
                     **({"context": ctx} if ctx else {})})
        if loc and "lat" in loc and not ctx:
            family = FAMILY.get(cat, cat)
            gkey = f"{loc['country']}-{norm(loc['place'])}-{family}-{it['event_dt']:%Y%m%d}"   # jour de l'incident
            g = groups.setdefault(gkey, {"loc": loc, "cat": cat, "sev": sev, "items": [], "outlets": set()})
            if PRIORITY.index(cat) < PRIORITY.index(g["cat"]):
                g["cat"] = cat
            g["sev"] = max(g["sev"], sev)
            g["items"].append(it)
            g["outlets"].add(it["outlet"])
            g["social"] = g.get("social") or bool(it.get("social"))
            if ai and ai.get("summary_en") and not g.get("summary"):
                g["summary"] = ai["summary_en"]
                g["summary_fr"] = ai.get("summary_fr") or ""
            if it.get("snippet") and not g.get("snippet"):
                g["snippet"] = it["snippet"]
            g["ai"] = g.get("ai") or ai is not None
            if ai and ai.get("physical") is True:
                g["physical"] = True   # l'IA a confirmé un fait physique (contrôle d'entrée, veille/triage.py)

    events = []
    for gkey, g in groups.items():
        items = sorted(g["items"], key=lambda x: (x["event_dt"], x["date"]))
        n = len(g["outlets"])
        conf = "high" if n >= 4 else "medium" if n >= 2 else "low"
        first = items[0]
        uid = hashlib.sha1(gkey.encode()).hexdigest()[:14]
        span = incident_span(items)
        ev = make_event(
            id=f"press-{uid}", source="Press", category=g["cat"], severity=g["sev"],
            title=first["title"], summary=g.get("summary") or f"Detected in local and international press ({n} outlet(s)). "
                                         f"Location and category inferred automatically from headlines.",
            date=to_iso(span[1]), start=to_iso(span[0]), lat=g["loc"]["lat"], lon=g["loc"]["lon"],
            url=first["url"], place=g["loc"]["place"], precision=g["loc"].get("precision", "city"), country=g["loc"]["country"],
            confidence="low" if g.get("social") and n < 2 else conf,
            tags=["auto-detected", "unverified", "press"] + (["ai"] if g.get("ai") else []) + (["social"] if g.get("social") else []))
        ev["sources"] = [{"name": x["outlet"], "url": x["url"], "title": x["title"], "at": f'{x["date"]:%Y-%m-%dT%H:%MZ}', **({"site": x["site"]} if x.get("site") else {})}
                         for x in items[:8]]
        ev["headline"] = first["title"]
        reported = max(x["date"] for x in items)
        ev["reported"] = to_iso(reported)   # dernier article publié ; « date » reste celle de l'incident
        ev["dating"] = dating_summary([x["_dating"] for x in items])
        if first.get("lang"):
            ev["lang"] = first["lang"][:2]
        for k, f in (("title_fr", "_tfr"), ("title_en", "_ten")):
            if first.get(f):
                ev[k] = first[f]
        if g.get("summary_fr"):
            ev["summary_fr"] = g["summary_fr"]
        if g.get("snippet"):
            ev["snippet"] = g["snippet"]
        if g.get("physical"):
            ev["physical"] = True
        events.append(ev)

    econ, eseen = [], set()
    for it in econ_items:
        key = norm(it["title"])[:120]
        if key in eseen:
            continue
        eseen.add(key)
        iso = it.get("country_hint")
        if gaz and not iso:
            iso = gaz.find_country(it["title"])
        if not iso:
            continue
        econ.append({"id": it["id"], "country": iso, "title": it["title"], "url": it["url"],
                     "source": it["outlet"], "date": to_iso(it["date"]), "lang": it.get("lang", "")})
    log(f"  Datation : {dstat['redated']} article(s) redaté(s) à la date de l'incident ({dstat['crossed']} recoupé(s) texte + IA, "
        f"{dstat['conflict']} désaccord(s) à vérifier), {dstat['late']} compte(s) rendu(s) tardif(s)")
    nctx = sum(1 for n in news if n.get("context"))
    log(f"  Presse : {len(news)} titres de sûreté ({nctx} de contexte, Fil seulement), {len(events)} placés sur la carte, "
        f"{len(econ)} titres économiques")
    return events, news, econ
