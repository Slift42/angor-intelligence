"""Alertes officielles d'un pays à sa population, relayées par une agence de presse d'État (v0.231).

Né des attaques du 02/01/2027 dans le Golfe : le ministère de l'Intérieur du Qatar annonce « niveau de menace relevé » (rester
chez soi, loin des fenêtres) puis « menace écartée », plusieurs fois par jour. L'agence QNA publie ces messages, et ceux des
pays voisins (Arabie saoudite, Koweït, Émirats, Bahreïn, Jordanie, Irak), dans des flux RSS publics, en quelques minutes.

Ce connecteur ne garde que quatre choses, et jette le reste (condamnations, appels téléphoniques, visites, opinions) :
  alerte  : consigne donnée à la population ou niveau de menace relevé ;     levee : menace écartée, retour à la normale ;
  defense : défense aérienne en action ;                                     fait : lieu touché, victimes ;
  ciel    : espace aérien fermé ou rouvert.
Sorties :
- des fiches : une par fait, et UNE par pays et par jour pour les alertes (jamais une fiche par relance) ;
- l'état du moment de chaque pays, `state["alertes_locales"]` : {iso: {status « active » | « levee », at, lifted, title, url, source,
  air {status, at, url}, log}} → vue salle de crise, fiche pays. Une alerte sans levée est gardée 48 h, avec son ancienneté :
  Angor ne décide jamais lui-même qu'un danger est passé.

Une agence d'État est partie prenante : ses ANNONCES de sécurité font foi (fiabilité B), pas ses commentaires, d'où le tri.
Options : "feeds" [adresse], "agence", "villes" {ville de la dépêche: ISO2}. robots.txt respecté ; titre, lien, extrait court.
"""
import hashlib
import html
import re
from datetime import timedelta

from .. import http
from ..model import excerpt, make_event, parse_iso, to_iso
from .official_rss import _entries
from .rss import TAG_RE, parse_xml

KIND = "events"
KEEP_H = 48
JETER = re.compile(r"\b(condemn\w*|denounc\w*|deplor\w*|decr(?:y|ies)|expresses|concern|phone call|telephone|hold(?:s)? call|discuss\w*|meets?|greet\w*|"
                   r"congratulat\w*|receives?|underscore\w*|stress(?:es)?|calls? (?:for|on .*(?:restraint|dialogue))|solidarity|conference|workshop|"
                   r"coalition|weather|drill|exercise|training)\b", re.I)
LEVEE = re.compile(r"threat (?:has been |is |was )?(?:eliminated|over|ended|removed)|danger (?:has )?(?:passed|ended|over)|return(?:s|ed)? to normal|all[- ]clear|"
                   r"(?:lifts?|lifted|ends?) .{0,30}(?:alert|shelter)", re.I)
ALERTE = re.compile(r"threat level (?:is |was )?(?:elevated|raised|high)|warns? of danger|(?:seek|take) shelter|sirens? (?:sound\w*|activat\w*)|"
                    r"(?:remain|stay) (?:indoors|at home|in their homes)|shelter in place", re.I)
CIEL_OK = re.compile(r"(?:reopen\w*|resum\w*) .{0,40}(?:airspace|air traffic|flights)|airspace .{0,20}(?:reopen\w*)", re.I)
CIEL = re.compile(r"(?:clos(?:es?|ed|ing|ure)|shuts?|suspend\w*) .{0,30}airspace|airspace (?:is |was )?(?:closed|closure|shut)", re.I)
DEFENSE = re.compile(r"intercept\w*|counter(?:s|ed|ing)?\b.{0,40}(?:attacks?|missiles?|drones?|aerial)|air defen[cs]es? (?:respond|engag|counter)", re.I)
FAIT = re.compile(r"(?:targeted|hit|struck) by|\b(?:drones?|missiles?|attacks?)\b.{0,20}\b(?:targets?|hits?|strikes?)\b|\b(?:killed|dead|injured|injures|kills|wounded|martyred)\b"
                  r"|shrapnel|falling debris", re.I)
TUES = re.compile(r"\b(killed|dead|kills|martyred)\b", re.I)
AUCUN = re.compile(r"\bno (?:injuries|casualties|one (?:was )?(?:killed|injured)|deaths|damage)\b", re.I)
LIBELLE = {"alerte": ("niveau de menace relevé, population appelée à se mettre à l’abri", "threat level raised, population told to take shelter"),
           "defense": ("défense aérienne en action contre une attaque", "air defences engaged against an attack")}


def nature(title, desc=""):
    """« levee », « alerte », « ciel_ok », « ciel », « fait », « defense » ou None (à jeter)."""
    if JETER.search(title):
        return None
    if LEVEE.search(title):
        return "levee"
    if ALERTE.search(title):
        return "alerte"
    for kind, rx in (("ciel_ok", CIEL_OK), ("ciel", CIEL)):
        if rx.search(title):
            return kind
    sans = AUCUN.sub(" ", title)
    if FAIT.search(sans) and re.search(r"attack|drone|missile|strike|shrapnel|debris|intercept|projectile|rocket", title, re.I):
        return "fait"
    if DEFENSE.search(title):
        return "defense"
    return None


def pays(desc, villes):
    """Pays d'après la ville de la dépêche (« Riyadh, January 02 (QNA) - … »)."""
    m = re.match(r"\s*([A-Z][A-Za-z' -]{2,25}?),\s+\w+ \d{1,2}\b", desc or "")
    return villes.get(m.group(1).strip()) if m else None


def etat(state, isos, now):
    """État publié : pays suivis, alertes de moins de 48 h."""
    out, limit = [], now - timedelta(hours=KEEP_H)
    for iso, a in (state.get("alertes_locales") or {}).items():
        if isos is not None and iso not in isos:
            continue
        log = [x for x in a.get("log") or [] if (parse_iso(x["at"]) or now) >= limit]
        if log:
            out.append({"iso": iso, **a, "log": log[-12:][::-1]})
    return sorted(out, key=lambda a: (a.get("status") != "active", -(parse_iso(a["log"][0]["at"]).timestamp())))


def _noter(mem, iso, kind, date, title, url, source):
    a = mem.setdefault(iso, {"log": []})
    if any(x["url"] == url for x in a["log"]):
        return
    at = to_iso(date)
    a["log"] = sorted(a["log"] + [{"at": at, "k": kind, "title": title, "url": url}], key=lambda x: x["at"])[-40:]
    a["source"] = source
    vigil = [x for x in a["log"] if x["k"] in ("alerte", "defense", "levee")]
    if vigil:
        last = vigil[-1]
        started = [x for x in vigil if x["k"] != "levee"]
        a["status"] = "levee" if last["k"] == "levee" else "active"
        a["lifted"] = last["at"] if last["k"] == "levee" else None
        if started:
            a.update(at=started[-1]["at"], title=started[-1]["title"], url=started[-1]["url"])
    ciel = [x for x in a["log"] if x["k"] in ("ciel", "ciel_ok")]
    if ciel:
        a["air"] = {"status": "ferme" if ciel[-1]["k"] == "ciel" else "rouvert", "at": ciel[-1]["at"], "title": ciel[-1]["title"], "url": ciel[-1]["url"]}


def lire(content, cfg, ctx, seen):
    """Dépêches utiles d'un flux : [(nature, iso, date, titre, extrait, lien)], sans doublon entre les flux."""
    out, villes = [], cfg.get("villes") or {}
    limit = ctx.now - timedelta(hours=float(cfg.get("max_age_hours", KEEP_H)))
    for it in _entries(parse_xml(content)):
        title = re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", it["title"]))).strip()
        desc = re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", html.unescape(it["desc"] or "")))).strip()
        iso, kind, date = pays(desc, villes), nature(title, desc), it["date"]
        if not iso or not kind or not date or date < limit or date > ctx.now + timedelta(hours=1) or it["link"] in seen:
            continue
        seen.add(it["link"])
        out.append((kind, iso, date, title, excerpt(re.sub(r"^[^(]{3,60}\([A-Z]{2,6}\)\s*-\s*", "", desc), 260), it["link"]))
    return out


def fetch(cfg, ctx):
    source, mem = cfg.get("source") or cfg["name"], ctx.state.setdefault("alertes_locales", {})
    rows, seen, errors = [], set(), []
    for url in cfg.get("feeds") or []:
        try:
            rows += lire(http.get(url, retries=1, timeout=30, robots=True).content, cfg, ctx, seen)
        except Exception as exc:
            errors.append(f"{url.rsplit('/', 1)[-1]} ({type(exc).__name__}: {exc})")
    if errors and len(errors) == len(cfg.get("feeds") or []):
        raise RuntimeError("aucun flux lisible : " + " ; ".join(errors))
    rows.sort(key=lambda r: r[2])
    jours, out = {}, []
    for kind, iso, date, title, desc, url in rows:
        _noter(mem, iso, kind, date, title, url, source)
        item = ctx.countries.get(iso)
        base = dict(source=source, lat=item["label"][1], lon=item["label"][0], precision="country", country=iso, place=item["name_en"])
        if kind in ("alerte", "defense"):
            jours[(iso, date.strftime("%Y%m%d"))] = (kind if jours.get((iso, date.strftime("%Y%m%d")), ("",))[0] != "alerte" else "alerte", date, desc, url, base)
        elif kind in ("fait", "ciel"):
            out.append(make_event(id=f"{cfg['id']}-{hashlib.sha1(url.encode()).hexdigest()[:12]}", title=title, summary=desc, date=to_iso(date), url=url,
                                  category="infrastructure" if kind == "ciel" else "armed_conflict",
                                  severity=4 if kind == "fait" and TUES.search(AUCUN.sub(" ", title)) else 3, tags=["officiel"], **base))
    for (iso, day), (kind, date, desc, url, base) in jours.items():
        c, (fr, en) = ctx.countries.get(iso), LIBELLE[kind]
        out.append({**make_event(id=f"{cfg['id']}-{iso.lower()}-{day}", title=f"{c['name_en']}: {en}", summary=desc,
                              date=to_iso(date), url=url, category="armed_conflict", severity=3, tags=["officiel"], **base),
                    "title_fr": f"{c['name_fr']} : {fr}", "title_en": f"{c['name_en']}: {en}"})
    limit = ctx.now - timedelta(hours=KEEP_H)
    for iso in list(mem):
        mem[iso]["log"] = [x for x in mem[iso]["log"] if (parse_iso(x["at"]) or ctx.now) >= limit]
        if not mem[iso]["log"]:
            del mem[iso]
    act = [i for i, a in mem.items() if a.get("status") == "active"]
    ctx.log(f"  Alertes officielles ({source}) : {len(rows)} annonce(s), {len(out)} fiche(s) ; en cours : {', '.join(sorted(act)) or 'aucune'}"
            + (f" ; flux en échec : {' ; '.join(errors)}" if errors else ""))
    return out
