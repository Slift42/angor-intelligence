"""Préfectures (France) : décisions locales qui touchent un site ou un déplacement (v0.226).

Les sites des préfectures partagent le même outil et publient des flux RSS (Licence Ouverte 2.0). Leur liste est à l'adresse
`/syndication/listexport` ; « Actualités » porte partout le numéro 69. Chaque passage en lit quelques-unes, à tour de rôle
(`per_run`), dans un temps compté (`time_budget_s`), en respectant robots.txt ; la liste des flux est relue tous les 30 jours.

Ces flux parlent surtout d'aides, de chasse et de cérémonies. N'est gardé qu'un titre qui dit UNE DÉCISION OU UN DANGER (interdiction,
fermeture, évacuation, périmètre, couvre-feu…) SUR UN SUJET de sûreté (manifestation, rassemblement, incendie, route, eau, usine).
Sont écartés : la levée d'une mesure, les exercices, les vigilances météo (déjà reçues de Meteoalarm et de Vigicrues), les appels
à manifestation d'intérêt. Un arrêté annonce souvent un fait à venir : gravité 1, ou 2 pour une manifestation interdite, un couvre-feu,
une évacuation ou un accident industriel. Lieu : la commune nommée si Angor la connaît, sinon le département (précision « region »).
"""
import hashlib
import html
import re
import time
from datetime import timedelta
from urllib.parse import quote, urljoin

from .. import config, http
from ..model import make_event, to_iso
from ..press import norm
from .official_rss import _entries
from .rss import TAG_RE, parse_xml

KIND = "events"
SOURCE = "Préfectures"
ACTUALITES = "/syndication/flux/rss_feed_69"
LIEN_RE = re.compile(r"""href=["']([^"']*syndication/flux/[^"']+)["'][^>]*>(.*?)</a>""", re.I | re.S)
NOM_RE = re.compile(r"actualite|communique|\bpresse\b|arretes? prefectoraux|ordre public|securite (?:publique|civile)|manifestation|alerte")
ANNEE_RE = re.compile(r"\b20\d\d\b")

FIN_RE = re.compile(r"\blevee\b|\bfin (?:de|des|du|d)\b|\babrog|\brevers?ement\b|\breouver|\bretour a la normale|\blever?ait|\bn est plus\b|\ba ete leve|\ballegement")
HORS_RE = re.compile(r"\bexercice\b|\bvigilance\b|manifestations? d ?(?:interet|sportive)|appel a (?:projets?|candidature)|\bconcertation\b|enquete publique"
                     r"|\breunion\b|\bcampagne\b|\bsensibilis|\bceremonie\b|\bbilan\b|\bdeclarer\b|\bcomment\b|\bguide\b|\bformulaire|\bconsultation\b|\bchasse\b|\bpeche\b|\bsubvention|\baide\b")
DECISION = r"(?:interdi\w*|interdit\w*|restrict\w*|restreint\w*|limitation\w*|perimetre\w*|arretes?|reglement\w*|suspen\w*|ferm(?:e|ee|es|ees|eture|etures)\b|couvre ?feu|evacu\w*)"
SUJETS = (   # (catégorie, sujet, gravité de base)
    ("unrest", r"\bmanifestations?\b|\bmanifester\b|\brassemblements?\b|\battroupement|\bcortege|\brave\b|\brave ?part|\bfree ?part|\bteknival|festifs? a caractere musical|\bcouvre ?feu\b|\bartifices?\b|\bmortiers?\b|\bsupporters?\b|\bviolences urbaines\b", 1),
    ("wildfire", r"\bincendies?\b|\bfeux? de (?:foret|vegetation)|\bacces aux? (?:massifs?|forets?)|\bmassifs? forestiers?|\brisque feu", 1),
    ("flood", r"\binondations?\b|\bcrues?\b|\bsubmersion", 2),
    ("landslide", r"\beboulements?\b|\bglissements? de terrain|\bavalanches?\b|\beffondrement", 2),
    ("health", r"\bepidemie|\blegionell|\brougeole\b|\bintoxication|\bchikungunya|\bdengue\b|\bcholera\b", 1),
    ("infrastructure", r"\bexplosion|\bpollution\b|\bfuite\b|\bseveso\b|\busine\b|\baccident\b|\beau potable\b|\bconsommation de l eau|\bcoupure|\btransports? scolaires?|\bcarburants?\b|\bviaduc\b|\bpont\b"
                       r"|\btunnel\b|\bcirculation\b|\bpoids lourds?\b|\baeroport|\bgare\b|\broutes?\b|\bautoroute|\bengin de guerre|\bbombe\b|\bdeminage", 1),
    ("drought", r"\bsecheresse\b|\brestrictions? (?:des? )?(?:usages? )?(?:de l )?eau|\busages? de l eau", 1))
FAIT_RE = re.compile(r"\bexplosion|\baccident (?:industriel|chimique|nucleaire|mortel)|\bfuite (?:de gaz|chimique|toxique)|\bpollution\b.{0,30}\b(?:eau|riviere|fleuve|air)|\bevacu(?:ation|es|ee)|\bdeminage|\bengin de guerre|\bbombe\b|\bconfine")
GRAVE_RE = re.compile(r"\bcouvre ?feu\b|\bevacu|\baccident (?:industriel|chimique|nucleaire)|\bexplosion|\bfuite (?:de gaz|chimique|toxique)|\bconfine|\bdeminage|\bengin de guerre|\bbombe\b"
                      r"|\binterdi\w*.{0,40}\bmanifest|\bmanifest\w*.{0,40}\binterdi|\binterdi\w*.{0,50}\bconsommation.{0,12}\beau|\beau potable.{0,40}\binterdi|\bperimetre (?:de securite|de protection)")
TRAVAUX_RE = re.compile(r"\btravaux\b|\bchantier\b|\brenovation\b|\bstationnement\b")


def categorie(titre, resume=""):
    """(catégorie, gravité) d'une décision préfectorale utile, ou None. Le titre décide ; le résumé ne fait que préciser."""
    t = re.sub(r"['’]", " ", norm(titre))
    if FIN_RE.search(t) or HORS_RE.search(t):
        return None
    fait = FAIT_RE.search(t)
    if not fait and not re.search(DECISION, t):
        return None
    for cat, rx, sev in SUJETS:
        if re.search(rx, t):
            if cat == "infrastructure" and not fait and TRAVAUX_RE.search(t + " " + norm(resume)[:200]):
                return None
            return cat, 2 if GRAVE_RE.search(t) else sev
    return None


def departements():
    """Liste des préfectures : {dep, dep_nom, nom, lat, lon, hote, pays}."""
    cfg = config.load_json("prefectures.json", {}) or {}
    exclus, hotes = set(cfg.get("exclus") or []), cfg.get("hotes") or {}
    points = (config.load_json("foresight/chains/points_fr.json", {}) or {}).get("points") or []
    out, vus = [], set()
    for p in [p for p in points if p.get("type") == "prefecture"] + (cfg.get("outre_mer") or []):
        d = p["dep"]
        if d in exclus or d in vus:
            continue
        vus.add(d)
        slug = re.sub(r"\s+", "-", norm(re.sub(r"(?i)\b([ld])['’]", r"\1", p["dep_nom"])).strip())
        out.append({**p, "hote": hotes.get(d) or f"www.{slug}.gouv.fr", "pays": p.get("pays") or "FR"})
    return sorted(out, key=lambda p: p["dep"])


def flux(page, base, annee):
    """Flux utiles d'une page /syndication/listexport ; une rubrique d'une année passée est ignorée."""
    out = []
    for url, nom in LIEN_RE.findall(page):
        nom = norm(html.unescape(TAG_RE.sub(" ", nom)))
        ans = [int(a) for a in ANNEE_RE.findall(nom + " " + url)]
        if NOM_RE.search(nom) and not (ans and max(ans) < annee):
            full = urljoin(base, html.unescape(url))
            full = quote(full, safe=":/?&=%#") if full.startswith(base) else ""
            if full and full not in out:
                out.append(full)
    return out[:3]


def _lieu(titre, p, villes):
    t = f" {norm(titre)} "
    for nom, lat, lon in villes.get(p["dep"], ()):
        if f" {nom} " in t:
            return lat, lon, "city", nom
    return p["lat"], p["lon"], "region", ""


def fiches(content, p, villes, now, max_age):
    out = []
    for it in _entries(parse_xml(content)):
        titre = re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", it["title"]))).strip()
        resume = re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", html.unescape(it["desc"] or "")))).strip()
        date = it["date"]
        if not titre or not date or not timedelta(0) <= now - date + timedelta(hours=2) <= max_age:
            continue
        c = categorie(titre, resume)
        if not c:
            continue
        lat, lon, precision, ville = _lieu(titre, p, villes)
        place = next((v["nom"] for v in villes.get("_noms", ()) if v["cle"] == ville), "") or p["dep_nom"]
        url = (it["link"] or "").replace("http://", "https://", 1)
        uid = hashlib.sha1((url or f"{p['dep']}{titre}").encode()).hexdigest()[:12]
        out.append(make_event(id=f"prefecture-{uid}", source=SOURCE, category=c[0], severity=c[1], title=titre,
                              summary=resume[:280] or f"Publication de la préfecture ({p['dep_nom']}).", date=to_iso(date), lat=lat, lon=lon,
                              url=url or f"https://{p['hote']}/", place=place, precision=precision, country=p["pays"], tags=["prefecture"]))
        out[-1]["lang"] = "fr"
    return out


def _villes():
    """Communes connues par département, les noms longs d'abord (« Saint-Denis » avant « Denis »)."""
    villes, noms = {}, []
    for p in (config.load_json("foresight/chains/points_fr.json", {}) or {}).get("points") or []:
        if p.get("type") != "aeroport":
            cle = norm(p["nom"]).strip()
            villes.setdefault(p["dep"], []).append((cle, p["lat"], p["lon"]))
            noms.append({"cle": cle, "nom": p["nom"]})
    for v in villes.values():
        v.sort(key=lambda x: -len(x[0]))
    return {**villes, "_noms": noms}


def fetch(cfg, ctx):
    deps = departements()
    mem = ctx.state.setdefault("prefectures", {})
    start = int(mem.get("curseur", 0)) % len(deps)
    fin = time.time() + float(cfg.get("time_budget_s", 45))
    max_age = timedelta(days=int(cfg.get("max_age_days", 5)))
    villes, out, lus, ko = _villes(), [], 0, 0
    suivi = mem.setdefault("sites", {})
    jour = ctx.now.strftime("%Y-%m-%d")
    for i in range(min(int(cfg.get("per_run", 14)), len(deps))):
        if time.time() > fin:
            break
        p = deps[(start + i) % len(deps)]
        mem["curseur"] = (start + i + 1) % len(deps)
        m = suivi.setdefault(p["dep"], {})
        if m.get("pause", "") > jour:
            continue
        base = f"https://{p['hote']}"
        if m.get("liste", "") <= jour:      # flux à (re)découvrir
            try:
                m["flux"] = flux(http.get(base + "/syndication/listexport", retries=0, timeout=12, robots=True).text, base, ctx.now.year)
            except Exception:
                m.setdefault("flux", [])
            m["liste"] = (ctx.now + timedelta(days=30)).strftime("%Y-%m-%d")
        ok = False
        for url in m.get("flux") or [base + ACTUALITES]:
            try:
                out += fiches(http.get(url, retries=0, timeout=12, robots=True).content, p, villes, ctx.now, max_age)
                ok = True
            except Exception:
                continue
        lus += ok
        ko += not ok
        m["echecs"] = 0 if ok else m.get("echecs", 0) + 1
        if ok:
            m["ok"] = jour
        elif m["echecs"] >= 3:              # site injoignable ou sans flux : nouvel essai dans 7 jours
            m.update(pause=(ctx.now + timedelta(days=7)).strftime("%Y-%m-%d"), echecs=0, liste="")
    ctx.log(f"  Préfectures : {lus} lue(s), {ko} sans réponse, {len(out)} décision(s) utile(s)")
    if ko and not lus:
        raise ValueError(f"aucune des {ko} préfectures interrogées n'a répondu")
    return list({e["id"]: e for e in out}.values())
