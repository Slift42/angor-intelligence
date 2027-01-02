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

v0.233 (décision de Stef du 02/01) : alertes israéliennes du Front intérieur (canal Telegram public, réglage "canal"). C'est une unité de
l'armée, donc un belligérant : ses alertes attendent dans `state["alertes_attente"]` et ne sont publiées que si la presse nationale ou une
autre source rapporte une attaque en Israël dans les deux heures (`corroborer`). Sans témoin, elles ne sortent jamais. Seules les zones et
l'heure sont lues ; aucun texte n'est recopié.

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


# zones d'alerte du Front intérieur : (hébreu, français, anglais)
SECTEURS = [("דן", "Tel-Aviv", "Tel Aviv"), ("ירקון", "Yarkon", "Yarkon"), ("שרון", "Sharon", "Sharon"), ("השפלה", "Shéphélah", "Shephelah"), ("לכיש", "Lakhish", "Lakhish"), ("ירושלים", "Jérusalem", "Jerusalem"),
            ("המפרץ", "baie de Haïfa", "Haifa Bay"), ("הכרמל", "Carmel", "Carmel"), ("גליל עליון", "haute Galilée", "Upper Galilee"), ("גליל תחתון", "basse Galilée", "Lower Galilee"), ("מרכז הגליל", "Galilée centrale", "Central Galilee"),
            ("קו העימות", "frontière du Liban", "Lebanon border"), ("גולן", "Golan", "Golan"), ("עוטף עזה", "abords de Gaza", "Gaza envelope"), ("נגב", "Néguev", "Negev"), ("אילת", "Eilat", "Eilat"), ("ואדי ערה", "Wadi Ara", "Wadi Ara"),
            ("העמקים", "vallées du nord", "northern valleys"), ("בית שאן", "Beït Shéan", "Beit She'an"), ("שומרון", "nord de la Cisjordanie", "northern West Bank"), ("יהודה", "sud de la Cisjordanie", "southern West Bank"), ("ים המלח", "mer Morte", "Dead Sea"),
            ("ערבה", "Arava", "Arava"), ("בקעה", "vallée du Jourdain", "Jordan Valley")]
TIR, INTRUS, FINI = re.compile("ירי רקטות|טילים"), re.compile("כלי טיס עוין"), re.compile("האירוע הסתיים")
TEMOIN_H = 2
TEMOIN = {"armed_conflict", "attack", "terrorism"}
PAS_TEMOIN = re.compile(r"home front command|pikud|פיקוד העורף|front int[ée]rieur", re.I)


def lire_canal(page, now):
    """Alertes et fins d'alerte d'un canal : [(nature, date, [secteurs], adresse)], messages d'un même tir (10 min) réunis."""
    from . import telegram
    out = []
    for post, text, when in telegram.messages(page):
        text = telegram._clean(text)
        kind = "levee" if FINI.search(text) else "alerte" if text.lstrip().startswith("🚨") or TIR.search(text[:60]) or INTRUS.search(text[:60]) else None
        date = parse_iso(when)
        if not kind or not date or date > now + timedelta(hours=1) or date < now - timedelta(hours=KEEP_H):
            continue
        zones = [s for s in SECTEURS if re.search(r"אזור (?:מערב |מרכז |דרום |צפון )?" + s[0], text)]
        if out and out[-1][0] == kind and date - out[-1][1] <= timedelta(minutes=10):
            out[-1][2].extend(z for z in zones if z not in out[-1][2])
        else:
            out.append([kind, date, zones, f"https://t.me/{post}"])
    return out


def _canal(cfg, ctx):
    c, wait = cfg["canal"], ctx.state.setdefault("alertes_attente", {})
    rows = lire_canal(http.get(f"https://t.me/s/{c['nom']}", retries=1, timeout=25, robots=True).text, ctx.now)
    a = wait.setdefault(c["pays"], {"source": cfg["source"], "log": []})
    known = {x["url"] for x in a["log"]}
    for kind, date, zones, url in rows:
        if url not in known:
            a["log"].append({"at": to_iso(date), "k": kind, "url": url, "zones": [[z[1], z[2]] for z in zones]})
    limit = ctx.now - timedelta(hours=KEEP_H)
    a["log"] = sorted((x for x in a["log"] if (parse_iso(x["at"]) or ctx.now) >= limit), key=lambda x: x["at"])[-300:]
    ctx.log(f"  Alertes officielles ({cfg['source']}) : {len(rows)} message(s) utile(s), {len(a['log'])} en mémoire, publiés seulement si une autre source confirme")
    return []


def corroborer(state, events, now, log=print):
    """Publie les alertes en attente qu'une autre source confirme : un fait violent dans le même pays, à moins de TEMOIN_H heures, rapporté par
    la presse, une ambassade ou une agence. Une fin d'alerte suit l'alerte qu'elle clôt. Renvoie le nombre d'alertes confirmées."""
    mem, total = state.setdefault("alertes_locales", {}), 0
    for iso, a in (state.get("alertes_attente") or {}).items():
        seen = []
        for e in events:
            if e.get("country") != iso or e.get("category") not in TEMOIN or (e.get("verified") or {}).get("status") == "false" or "doute_ia" in (e.get("tags") or []):
                continue
            names = [s.get("name") for s in e.get("sources") or [] if s.get("name") and not PAS_TEMOIN.search(s["name"])]
            d = parse_iso(e.get("date"))
            if d and names:
                seen.append((d, names[0]))
        keep, ok, names = [], False, {}
        for x in a["log"]:
            at = parse_iso(x["at"])
            if x["k"] == "alerte":
                near = [n for d, n in seen if abs((d - at).total_seconds()) <= TEMOIN_H * 3600]
                ok = bool(near)
                for n in near:
                    names[n] = names.get(n, 0) + 1
                total += ok
            if ok:
                fr, en = (", ".join(z[i] for z in (x.get("zones") or [])[:6]) for i in (0, 1))
                keep.append({"at": x["at"], "k": x["k"], "url": x["url"],
                             "title": ("Alerte aux tirs" if x["k"] == "alerte" else "Fin d'alerte") + (f" : {fr}" if fr else ""),
                             "title_en": ("Incoming fire alert" if x["k"] == "alerte" else "Alert over") + (f": {en}" if en else "")})
        mem.pop(iso, None)
        if not keep:
            continue
        by = sorted(names, key=lambda n: -names[n])[:3]
        src = f"{a['source']}, confirmé par {', '.join(by)}"
        for x in keep[-40:]:
            _noter(mem, iso, x["k"], parse_iso(x["at"]), x["title"], x["url"], src)
            mem[iso]["log"][-1].setdefault("title_en", x["title_en"])
        mem[iso]["confirme"] = by
        log(f"  Alertes officielles {iso} : {sum(x['k'] == 'alerte' for x in keep)} confirmée(s) par {', '.join(by)}, {sum(x['k'] == 'alerte' for x in a['log']) - sum(x['k'] == 'alerte' for x in keep)} en attente d'une autre source")
    return total


def fetch(cfg, ctx):
    if cfg.get("canal"):
        return _canal(cfg, ctx)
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
