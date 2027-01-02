"""Angor Coordination : anticipation automatique par le robot de collecte (v0.33).

Après chaque collecte (toutes les 30 minutes), pour chaque organisation de coordination qui l'a activée dans son
back-office (onglet Organisation → « Anticipation automatique », réglage settings.auto_anticipation) :
1. lit ses faisceaux actifs, ses plateaux, ses signaux récents, ses KPI des 7 derniers jours, son catalogue de leviers et
   les hausses apprises sur ses dossiers (fonction ops_learned_impacts) ;
2. évalue les faisceaux avec le MÊME moteur que la page (docs/coordination-anticipation.js, exécuté par node via
   tools/anticipation_eval.js), sur les événements, actualités et agenda de la collecte qui vient de se terminer, et sur
   les chaînes de risque composées que veille/chains.py vient d'écrire dans data/chains.json (faisceaux « composés »,
   chaînes de risque étape 2, suivi n° 80 ; ignorées si elles ont plus de 12 h) ;
3. pour chaque faisceau en pré-alerte sans signal d'anticipation récent (même code, ou même famille : une tempête = un
   seul signal, le faisceau composé passant en premier), dans l'horizon du faisceau, crée le signal (nature « prévision »,
   état B, indices, « pourquoi » critère par critère et impacts joints, marqué « automatique ») ;
4. prévient l'équipe par e-mail (v0.66) : liste générale (settings.alert_emails) et listes des plateaux touchés
   (settings.desk_emails, {id du plateau: [adresses]}), en copie cachée, par le serveur d'envoi du robot (Secrets SMTP_*).
   Chaque e-mail porte un lien de retour à usage simple (page retour.html, sans connexion) : « utile, on a agi »,
   « déjà su », « pas pertinent » et l'impact constaté, enregistrés par plateau dans ops_signal_feedback (seule
   l'empreinte du jeton est stockée). Telegram reste possible (settings.telegram_chat_id, bot TELEGRAM_BOT_TOKEN).
   v0.127 : profil d'alerte de chaque plateau (fenêtre « Plateau » du back-office, settings.desk_alerts) : adresses,
   types de risque retenus (codes de faisceaux ; aucun = ceux qui annoncent un impact sur le plateau, comme avant) et
   zones couvertes (régions Angor et pays ; aucune = partout). Une liste de plateau ne reçoit une pré-alerte que si
   elle correspond à son profil ; les pays de ses zones s'ajoutent aux pays suivis pour l'évaluation des faisceaux.
5. v0.70 : écrit le bilan des signaux d'anticipation dont la période est passée (veille/coordination_bilan.py) :
   événement constaté ou non, impact mesuré sur les KPI de chaque plateau, avance ; lu par l'onglet « Bilan ».
6. v0.89 : e-mail d'essai demandé par le bouton du back-office (settings.test_email_at) : envoyé une fois à chaque liste,
   avec de vrais liens de retour (signal « Essai Angor », état ignoré, hors bilan) ; résultat noté dans les réglages.

Clé : SUPABASE_SERVICE_KEY (Secret GitHub, déjà utilisé par le coffre), jamais écrite dans un fichier ni un journal.
Sans clé, sans node, sans tables de coordination ou sans organisation volontaire : ne fait rien. Ne fait jamais échouer
la collecte. Aucune donnée personnelle : faits publics, chiffres agrégés par plateau.
"""
import hashlib
import json
import re
import secrets as pysecrets
import shutil
import smtplib
import subprocess
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from html import escape
from pathlib import Path
from urllib.parse import quote

import requests

from . import coordination_bilan, coordination_events, coordination_matin, coordination_mensuel, coordination_suivi
from . import model
from .accounts import headers
from .config import redact, secret

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "tools" / "anticipation_eval.js"
CHAINS = ROOT / "data" / "chains.json"
SITE = "https://angor.fr"
try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:  # pragma: no cover - zoneinfo absent : heure UTC
    PARIS = timezone.utc


def _iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Base:
    """Accès REST minimal à Supabase avec la clé de service (contourne les règles d'accès : robot uniquement)."""

    def __init__(self, url, key, session=None):
        self.url, self.h = url.rstrip("/"), {**headers(key), "Content-Type": "application/json"}
        self.s = session or requests.Session()

    def get(self, path):
        r = self.s.get(f"{self.url}/rest/v1/{path}", headers=self.h, timeout=30)
        r.raise_for_status()
        return r.json()

    def post(self, path, body):
        r = self.s.post(f"{self.url}/rest/v1/{path}", headers={**self.h, "Prefer": "return=representation"},
                        data=json.dumps(body), timeout=30)
        r.raise_for_status()
        return r.json()

    def patch(self, path, body):
        r = self.s.patch(f"{self.url}/rest/v1/{path}", headers={**self.h, "Prefer": "return=minimal"},
                         data=json.dumps(body), timeout=30)
        r.raise_for_status()


def evaluate(inp, node=None, timeout=60):
    """Appelle le moteur JavaScript ; renvoie la liste des résultats (ou lève l'erreur)."""
    node = node or shutil.which("node")
    if not node:
        raise FileNotFoundError("node")
    p = subprocess.run([node, str(ENGINE)], input=json.dumps(inp, ensure_ascii=False), capture_output=True, text=True,
                       timeout=timeout, check=True, encoding="utf-8")
    return json.loads(p.stdout)["results"]


def _calendar(agenda_events):
    return {"events": [{k: e[k] for k in ("d", "e", "iso", "type", "t_fr", "t_en", "strike", "url", "outlets") if k in e} for e in agenda_events or []]}


def _data(payload):
    keep_e = ("id", "source", "title", "title_fr", "title_en", "category", "severity", "date", "country", "place", "tags", "sources", "url", "summary", "strike", "summary_fr", "summary_en",
              "lat", "lon", "precision", "admiralty", "reach", "confidence", "verified", "read", "unread_ok", "src_fr", "src_en", "std")   # v0.172 : zone et force des indices, carte de l'e-mail (oubliés en v0.169)
    keep_n = ("id", "source", "title", "title_fr", "title_en", "category", "severity", "date", "country", "place", "lat", "lon", "precision", "url", "strike")
    def slim(e):   # v0.209 : étendue de l'incident (sans son contour) et lecture par l'IA, pour juger si deux indices sont proches
        z = (e.get("zone") or {}).get("km")
        return {**{k: e[k] for k in keep_e if k in e}, **({"zone": {"km": z}} if z else {})}
    return {"events": [slim(e) for e in payload.get("events", [])],
            "news": [{k: n[k] for k in keep_n if k in n} for n in payload.get("news", [])],
            # v0.232 : alertes officielles et avis durcis, indices des scénarios de crise
            "alertes_locales": [{k: a[k] for k in ("iso", "status", "at", "lifted", "url", "source", "air", "log") if k in a} for a in payload.get("alertes_locales") or []],
            "avis_journal": payload.get("avis_journal") or []}


OLD_STRIKES = {"Grève inscrite à l'agenda", "Grève ou mobilisation annoncée dans l'actualité", "Manifestations ou blocages en cours",
               "Hausse naissante sur le plateau Travel"}   # scénario type « Grèves » d'avant la v0.181


def upgrade_strikes(db, org, patterns, log, node=None):
    """v0.181 (demande de Stef) : le scénario type « Grèves » devient deux scénarios, transports et mobilisation massive.

    Une seule fois, et seulement si le scénario n'a jamais été modifié à la main (mêmes indicateurs que le type d'origine) :
    seuil, impacts et activation réglés par l'administrateur sont gardés. Renvoie la liste des scénarios à jour."""
    old = next((p for p in patterns if p.get("code") == "GREVE" and {i.get("label") for i in p.get("indicators") or []} == OLD_STRIKES), None)
    if not old:
        return patterns
    try:
        new = {p["code"]: p for p in evaluate({"catalogue": ["GREVE", "GREVE_EMEUTES"], "org": org["id"]}, node=node)}
        if not any(p.get("code") == "GREVE_EMEUTES" for p in patterns):
            rows = db.post("ops_patterns", new["GREVE_EMEUTES"])
            patterns = [*patterns, rows[0] if isinstance(rows, list) and rows else new["GREVE_EMEUTES"]]
        fields = {"name": new["GREVE"]["name"], "indicators": new["GREVE"]["indicators"]}
        db.patch(f"ops_patterns?org_id=eq.{quote(org['id'])}&code=eq.GREVE", fields)
        log(f"  Coordination « {org['name']} » : scénario « Grèves » séparé en deux (transports, mobilisation massive)")
        return [{**p, **fields} if p is old else p for p in patterns]
    except Exception as exc:
        log(f"  Coordination « {org['name']} » : scénario « Grèves » non mis à jour ({type(exc).__name__})")
        return patterns


def _chains(path):
    """Résultats des chaînes de risque écrits par veille/chains.py juste avant ({generated, results}), ou None."""
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        return {"generated": doc["generated"], "chains": doc.get("results") or []}
    except (OSError, ValueError, KeyError, TypeError):
        return None


MAX_ZONES = 5   # pré-alertes par scénario et par passage ; les suivantes partent au passage suivant si elles tiennent encore


def fresh(r):
    """v0.173 : une pré-alerte par zone pas encore annoncée (« open » : le moteur la sait couverte par une pré-alerte ouverte
    du même scénario ou de la même famille, à moins de 300 km ou dans le même pays, voir covers() du moteur)."""
    zones = r.get("zones")
    if not zones:
        return []
    out = [z for z in zones if not z.get("open")]
    return [{**r, **{k: z.get(k) for k in ("score", "level", "from", "until", "chain", "hits")}, "threshold": z.get("threshold") or r.get("threshold"),
              "stage": z.get("stage") or r.get("stage") or "pre", "impacts": r["impacts"] if z.get("impacts") is None else z["impacts"], "zones": [z],
             "countries": z.get("countries") or [], "fr": z.get("fr") or [], "unlocated": not z.get("countries")}
            for z in out[:MAX_ZONES]]


def _named(x):
    """Preuve gardée dans le signal : catégorie en clair, pour la page de preuves (docs/prealerte.js)."""
    c = model.CATEGORIES.get(x.get("category"))
    return {**x, "category_fr": c["fr"], "category_en": c["en"]} if c else x


def signal_body(org_id, r):
    capa = r["effect"] == "capacite"
    top = sorted([i for i in r["impacts"] if i.get("peak") is not None], key=lambda i: -(i.get("gap") or -10**9)) or r["impacts"]
    top = top[0] if top else None
    sign = "−" if capa else "+"
    now_ = r.get("stage") == "now"   # v0.194 : la situation a déjà commencé
    head = ("Situation en cours" if now_ else "Baisse de capacité attendue" if capa else "Pic attendu")
    r = focus(r)
    area = _area(r, "fr")
    title = f"{head} : {r['name']}" + (f" · {area}" if area else "") + (f" · {top['desk']} {sign}{round(top['uplift'])} %" if top else "")
    return {"org_id": org_id, "source": f"Anticipation · {r['code']}", "nature": "prevision", "status": "watch",
            "expected_at": r["from"], "family": r.get("family"), "dimension": "capacite" if capa else "demande",
            "desk_id": top["desk_id"] if top else None, "title": title[:300],
            "evidence": {"pattern": r["code"], "until": r.get("until"), "window_h": r.get("window_h"), "score": r["score"], "threshold": r["threshold"], "level": r["level"], "stage": r.get("stage") or "pre", "auto": True,
                         **({"record": r["record"]} if r.get("record") else {}),
                         "countries": r.get("countries") or [],
                         "zones": [{k: z.get(k) for k in ("country", "countries", "fr", "lat", "lon", "score")} for z in r.get("zones") or []],
                         "brief": {k: brief(r, k) for k in ("fr", "en")},
                         "effect": r["effect"], "indicators": [{**h, "items": [_named(x) for x in h.get("items") or []]} for h in r["hits"]], "chain": r.get("chain"),
                         "impacts": [{k: i.get(k) for k in ("desk", "uplift", "learned", "from_chain", "peak", "capacity", "gap")}
                                     for i in r["impacts"]]}}


# v0.129 : langue des e-mails par liste (settings.alert_lang pour la liste générale, desk_alerts[id].lang par plateau).
# Les textes fixes sont traduits ici ; noms de faisceaux et libellés d'indicateurs par le dictionnaire des pages
# (tools/i18n_en.json, le même que le site) ; titres d'articles, noms de plateaux et de leviers : tels quels (données).
TXT = {
    "fr": {"pre": "⚠️ Pré-alerte · {org}", "now": "🔴 Situation en cours · {org}", "capa": " (baisse de nos moyens)",
           "from": "À partir du {d:%d/%m à %H:%M} (heure de Paris) · indices {s:g} / {t:g}", "clues": "Indices :",
           "why": "Pourquoi :", "impact": "Impact estimé :", "gap": ", manque ≈ {g} appels / 30 min", "covered": ", couvert",
           "imp": "• {desk} {sign}{up} % : {what} ≈ {peak} pour {cap}{gap}{lev}", "demand": "demande", "peak": "pic",
           "t_subject": "[Angor] ESSAI · e-mail de test des pré-alertes",
           "test": ["🧪 ESSAI · {org}", "Ceci est un e-mail d'essai demandé depuis les Réglages d'Angor Coordination : aucune pré-alerte réelle.",
                    "Liste : {lst}.", "", "À vérifier :", "• cet e-mail est bien arrivé, et pas dans les indésirables ;",
                    "• les boutons de retour ci-dessous ouvrent la page de retour et enregistrent votre réponse.",
                    "Les retours d'essai ne comptent pas dans le bilan des anticipations."],
           "fb_text": "Votre retour ({lst}, 10 secondes, sans connexion) :", "fb_html": "<b>Votre retour</b> ({lst}, 10 secondes, sans connexion) :",
           "fb_note": "Le lien ouvre une page où vous confirmez et indiquez l'impact constaté. Il reste valable 30 jours.",
           "legal": "Outil d'aide à la décision – informations non exhaustives, à vérifier.",
           "verdicts": {"acted": "Utile – actions engagées en conséquence", "known": "Déjà connu – actions déjà engagées",   # v0.155
                        "irrelevant": "Non pertinent – à prendre en compte pour les prochaines pré-alertes"}, "general": "liste générale",
           # v0.167 : pré-alerte en trois temps (demande de Stef du 21/12) – observé → anticipé → impacts estimés
           "obs_h": "1. Ce qui est observé", "obs_lead": "Score : {s} points. La pré-alerte se déclenche à partir de {t} points.",
           "hit": "• {label} : +{w} points", "facts": "   {n} {what}, {when}{where}{sev}.", "src": "   Sources : ",
           "hit_s": "Impact attendu : {x}, du {a:%d/%m %H:%M} au {b:%d/%m %H:%M}.", "one_d": "{s}{u} % d'appels pour {d}", "one_c": "{s}{u} % de moyens pour {d}",
           "what": {"event": ("incident relevé", "incidents relevés"), "news": ("article", "articles"), "calendar": ("échéance", "échéances"),
                    "signal": ("signal saisi par vos équipes", "signaux saisis par vos équipes"), "kpi": ("hausse mesurée sur vos appels", "hausses mesurées sur vos appels"), "chain": ("chaîne de risque", "chaînes de risque"), "officiel": ("annonce officielle", "annonces officielles"), "ciel": ("fermeture d’espace aérien", "fermetures d’espace aérien"), "avis": ("avis durci", "avis durcis")},
           "w1": "le {a}", "w2": "du {a} au {b}", "at": " ({p})", "sevmax": " · gravité {v}",
           "sevs": ("faible", "modérée", "élevée", "critique"), "fmt": "%d/%m à %H:%M", "why_c": "catégorie « {c} »", "why_w": "mot « {w} »", "kept": "Retenu pour : {x}.", "rating": "cotation {a}",
           "proof": "Voir les preuves et la carte interactive", "proof_t": "Preuves, sources et carte interactive : {url}",
           "pts": "Points les plus touchés :",
           "ant_h": "2. Ce qui est anticipé",
           "eff_c": "Effet attendu : baisse de nos moyens (la demande reste habituelle)",
           "intens": "Intensité : {lvl} ({x} fois le seuil de déclenchement)", "lvl": {"strong": "forte", "marked": "marquée", "watch": "à surveiller"}, "lvl_s": {"strong": "fort", "marked": "marqué", "watch": "à surveiller"},
           "period": "Période : du {a:%d/%m %H:%M} au {b:%d/%m %H:%M} (heure de Paris)", "zone": "Zone : {z}", "nozone": "Zone : non localisée (indices nationaux ou d'agenda)",
           "record": "Bilan de ce scénario sur 90 jours : événement constaté dans la zone pour {ok} pré-alerte(s) sur {n} vérifiées.",
           "others": "Autres zones au-dessus du seuil : {z}",
           "imp_h": "3. Les impacts potentiels estimés",
           "imp_noref": "• {desk} : {sign}{up} % {what} attendus (volume de référence non renseigné)", "calls": "d'appels", "means": "de moyens",
           "basis": {"param": "hypothèse du scénario, pas une mesure", "learned": "appris de vos retours", "chain": "chaîne de risque"},
           "noimp": "Aucun plateau rattaché à ce scénario : à paramétrer dans les Réglages.",
           "open": "Ouvrir dans Angor", "method": "Comprendre la méthode", "open_t": "Dans Angor : {url}", "method_t": "Méthode : {url}"},
    "en": {"pre": "⚠️ Pre-alert · {org}", "now": "🔴 Ongoing situation · {org}", "capa": " (drop in our capacity)",
           "from": "From {d:%d/%m at %H:%M} (Paris time) · clues {s:g} / {t:g}", "clues": "Clues:",
           "why": "Why:", "impact": "Estimated impact:", "gap": ", shortfall ≈ {g} calls / 30 min", "covered": ", covered",
           "imp": "• {desk} {sign}{up} %: {what} ≈ {peak} for {cap}{gap}{lev}", "demand": "demand", "peak": "peak",
           "t_subject": "[Angor] TEST · pre-alert test email",
           "test": ["🧪 TEST · {org}", "This is a test email requested from the Angor Coordination settings: no real pre-alert.",
                    "List: {lst}.", "", "To check:", "• this email arrived, and not in the spam folder;",
                    "• the feedback buttons below open the feedback page and record your answer.",
                    "Test feedback does not count in the anticipation review."],
           "fb_text": "Your feedback ({lst}, 10 seconds, no login):", "fb_html": "<b>Your feedback</b> ({lst}, 10 seconds, no login):",
           "fb_note": "The link opens a page where you confirm and give the impact observed. It stays valid for 30 days.",
           "legal": "Decision-support tool – information not exhaustive, to be checked.",
           "verdicts": {"acted": "Useful – Actions have been taken accordingly", "known": "Already known – Actions were already taken",
                        "irrelevant": "Not relevant – Take into consideration for the next forecast alert"}, "general": "general list",
           "obs_h": "1. What we observe", "obs_lead": "Score: {s} points. The pre-alert triggers from {t} points.",
           "hit": "• {label}: +{w} points", "facts": "   {n} {what}, {when}{where}{sev}.", "src": "   Sources: ",
           "hit_s": "Expected impact: {x}, from {a:%d/%m %H:%M} to {b:%d/%m %H:%M}.", "one_d": "{s}{u}% calls for {d}", "one_c": "{s}{u}% capacity for {d}",
           "what": {"event": ("recorded incident", "recorded incidents"), "news": ("article", "articles"), "calendar": ("calendar date", "calendar dates"),
                    "signal": ("signal entered by your teams", "signals entered by your teams"), "kpi": ("measured rise in your calls", "measured rises in your calls"), "chain": ("risk chain", "risk chains"), "officiel": ("official announcement", "official announcements"), "ciel": ("airspace closure", "airspace closures"), "avis": ("advisory tightened", "advisories tightened")},
           "w1": "on {a}", "w2": "from {a} to {b}", "at": " ({p})", "sevmax": " · {v} severity",
           "sevs": ("low", "moderate", "high", "critical"), "fmt": "%d/%m at %H:%M", "why_c": "category “{c}”", "why_w": "word “{w}”", "kept": "Selected for: {x}.", "rating": "rating {a}",
           "proof": "See the evidence and the interactive map", "proof_t": "Evidence, sources and interactive map: {url}",
           "pts": "Most affected points:",
           "ant_h": "2. What we anticipate",
           "eff_c": "Expected effect: drop in our capacity (demand stays normal)",
           "intens": "Intensity: {lvl} ({x} times the trigger threshold)", "lvl": {"strong": "strong", "marked": "marked", "watch": "to watch"}, "lvl_s": {"strong": "strong", "marked": "marked", "watch": "watch"},
           "period": "Period: {a:%d/%m %H:%M} to {b:%d/%m %H:%M} (Paris time)", "zone": "Area: {z}", "nozone": "Area: not located (national or calendar clues)",
           "record": "Track record of this scenario over 90 days: event observed in the area for {ok} of {n} verified pre-alerts.",
           "others": "Other areas above the threshold: {z}",
           "imp_h": "3. Estimated potential impact",
           "imp_noref": "• {desk}: {sign}{up} % {what} expected (reference volume not set)", "calls": "calls", "means": "capacity",
           "basis": {"param": "scenario assumption, not a measurement", "learned": "learned from your feedback", "chain": "risk chain"},
           "noimp": "No desk linked to this scenario: set it up in Settings.",
           "open": "Open in Angor", "method": "Understand the method", "open_t": "In Angor: {url}", "method_t": "Method: {url}"},
}
_EN = None


def to_en(text):
    """Traduction anglaise d'un texte de l'interface (nom de faisceau, libellé d'indicateur), sinon le texte tel quel."""
    global _EN
    if _EN is None:
        try:
            _EN = {k: v for k, v in json.loads((ROOT / "tools" / "i18n_en.json").read_text(encoding="utf-8")).items()
                   if isinstance(v, str) and not k.startswith("_")}
        except (OSError, ValueError):
            _EN = {}
    t = " ".join(str(text or "").split())
    return _EN.get(t) or text


def list_lang(st, desk_id):
    """Langue des e-mails d'une liste : celle du plateau, sinon celle de la liste générale, sinon le français."""
    lang = ((st.get("desk_alerts") or {}).get(desk_id) or {}).get("lang") if desk_id else None
    lang = lang or st.get("alert_lang")
    return "en" if lang == "en" else "fr"


METHOD_PAGE = "methode-prealertes.html"   # v0.167 : méthode des pré-alertes, publique, lisible sans compte


def method_url(lang="fr"):
    return f"{SITE}/{METHOD_PAGE}" + ("?lang=en" if lang == "en" else "")


def _intensity(r):
    ratio = (r["score"] or 0) / (r["threshold"] or 1)
    return "strong" if ratio >= 1.5 else "marked" if ratio >= 1 else "watch"


def focus(r, countries=None):
    """v0.172 : la pré-alerte vue d'une seule zone, la plus forte parmi les pays suivis (toutes si aucun pays n'est choisi).
    L'e-mail décrit ainsi des indices qui vont ensemble ; les autres zones au-dessus du seuil sont citées à part."""
    zones = r.get("zones") or []
    if not zones:
        return r
    want = set(countries or [])
    z = next((x for x in zones if want & set(x.get("countries") or [])), zones[0]) if want else zones[0]
    mine = set(z.get("countries") or [])
    others = []
    for x in zones:
        for c in [x["country"]] if x.get("country") else []:
            if x is not z and c not in mine and c not in others and (not want or c in want):
                others.append(c)
    return {**r, **{k: z.get(k) for k in ("score", "level", "from", "until", "chain", "hits")}, "countries": sorted(mine), "fr": z.get("fr") or [], "others": others,
            "sector": _sector(z), "area": z.get("country")}


def _sector(z):
    """Ville qui situe la zone, seulement si elle tient par des indices localisés (sinon c'est tout le pays)."""
    if not z.get("local") or z.get("lat") is None:
        return None
    from . import minimap
    return minimap.near_city(z["lat"], z["lon"])


def _area(r, lang):
    """Nom court de la zone pour l'objet et le titre : « Niger, secteur de Niamey »."""
    name = _zone({"countries": [r["area"]] if r.get("area") else r.get("countries") or []}, lang)
    return name + ((", secteur de " if lang == "fr" else ", around ") + r["sector"] if name and r.get("sector") else "")


def _zone(r, lang):
    try:
        from .geo import Countries
        by = Countries().by_iso2
        names = [by[c][f"name_{lang}"] if c in by else c for c in (r.get("countries") or [])]
    except Exception:
        names = list(r.get("countries") or [])
    return ", ".join(names[:6]) + (" …" if len(names) > 6 else "")


class Line(str):
    """Ligne d'e-mail avec un lien vers la source et une info-bulle (HTML) ; le texte seul suffit partout ailleurs."""
    url = tip = None
    links = ()    # v0.233 : [(nom du média, adresse, info-bulle)] : liens courts « Sources : Franceinfo · La Dépêche »

    @classmethod
    def of(cls, text, url=None, tip=None):
        out = cls(text)
        out.url, out.tip = url, tip
        return out


MAX_PROOFS = 5


def evidence_lines(h, T, lang):
    """Ce que l'indicateur a réellement trouvé : une ligne de synthèse (combien, quand, où, gravité), puis « Sources : », un lien court
    par média (v0.233, demande de Stef du 02/01) ; date, titre, extrait et motif sont en info-bulle et sur la page de preuves."""
    items = h.get("items") or []
    if not items:
        return []
    total = h.get("n") or len(items) + (h.get("more") or 0)
    day = lambda x: _when(x.get("at")).astimezone(PARIS).strftime(T["fmt"]) if _when(x.get("at")) else "?"  # noqa: E731
    dated = sorted((x for x in items if _when(x.get("at"))), key=lambda x: _when(x["at"]))
    a, b = (day(dated[0]), day(dated[-1])) if dated else ("?", "?")
    kind = T["what"].get(items[0].get("origin") or "event", T["what"]["event"])
    names = lambda x: x.get("outlets") or [x.get("source") or "Angor"]  # noqa: E731
    places = list(dict.fromkeys(str(x.get("place") or "").split(",")[0].strip() for x in items if x.get("place")))
    sev = max((x.get("severity") or 0 for x in items if x.get("origin") == "event"), default=0)
    out = [T["facts"].format(n=total, what=kind[total > 1], when=T["w1"].format(a=a) if a == b else T["w2"].format(a=a, b=b),
                             where=T["at"].format(p=", ".join(places[:3]) + (" …" if len(places) > 3 else "")) if places else "",
                             sev=T["sevmax"].format(v=T["sevs"][min(sev, 4) - 1]) if sev else "")]
    links, seen = [], {}
    for x in items[:MAX_PROOFS]:
        cat = (model.CATEGORIES.get(x.get("category")) or {}).get(lang)
        why = ", ".join(([T["why_c"].format(c=cat)] if cat else []) + ([T["why_w"].format(w=x["word"])] if x.get("word") else []))
        title = " ".join(str((x.get("label_en") if lang == "en" else None) or x.get("label") or "").split())[:130]
        tip = " ".join(p for p in (f"{day(x)} · {title}.", str((x.get("summary_en") if lang == "en" else None) or x.get("summary") or "").strip(), T["kept"].format(x=why) if why else "") if p)
        name = names(x)[0]
        seen[name] = seen.get(name, 0) + 1
        links.append((name if seen[name] == 1 else f"{name} ({seen[name]})", x.get("url"), tip))
    line = Line.of(T["src"] + " · ".join(n for n, _u, _t in links) + (f" · +{total - len(links)}" if total > len(links) else ""))
    line.links, line.more, line.head = links, total - len(links), T["src"]
    return out + [line]


def proof_url(r, lang="fr"):
    """Page de preuves de la pré-alerte (docs/prealerte.html), ou l'onglet Anticipation si le signal n'a pas d'identifiant."""
    if not r.get("signal_id"):
        return f"{SITE}/coordination.html#antic"
    return f"{SITE}/prealerte.html?s={quote(str(r['signal_id']))}" + ("&lang=en" if lang == "en" else "")


def period(r):
    a = datetime.fromisoformat(r["from"].replace("Z", "+00:00")).astimezone(PARIS)
    b = datetime.fromisoformat(str(r.get("until") or r["from"]).replace("Z", "+00:00")).astimezone(PARIS)
    return a, b if b > a else a + timedelta(hours=r.get("window_h") or 48)


def impact_line(r, lang):
    """v0.233 : deuxième ligne de l'alerte, « Impact attendu : +80 % d'appels pour Habitation, du 03/01 04:00 au 06/01 04:00. »"""
    T, tr, capa = TXT[lang], (to_en if lang == "en" else (lambda x: x)), r["effect"] == "capacite"
    top = sorted((i for i in r.get("impacts") or [] if i.get("uplift")), key=lambda i: -abs(i["uplift"]))[:3]
    if not top:
        return ""
    a, b = period(r)
    return T["hit_s"].format(x=", ".join(T["one_c" if capa else "one_d"].format(s="−" if capa else "+", u=round(abs(i["uplift"])), d=tr(i.get("desk_name") or i.get("desk") or "?")) for i in top), a=a, b=b)


def zone_name(r, lang):
    """v0.233 : la zone en deux mots. Régions françaises touchées, sinon ville la plus proche, sinon pays : « Corse (France) », « Srinagar (Inde) »."""
    country = _zone({"countries": [r["area"]] if r.get("area") else (r.get("countries") or [])[:3]}, lang)
    if r.get("area") in (None, "FR") and "FR" in (r.get("countries") or []):
        fr_region(48.85, 2.35)   # charge la table des régions
        names = {x["id"]: x["name"] for x in (_FRANCE or {}).get("regions") or []}
        regs = [names[x] for x in r.get("fr") or [] if x in names]
        if 0 < len(regs) <= 3:
            return ", ".join(regs) + f" ({_zone({'countries': ['FR']}, lang)})"
    return f"{r['sector']} ({country})" if r.get("sector") and country and r["sector"] != country else country


def sections(org, r, lang="fr"):
    """Pré-alerte en trois temps (v0.167) : [(titre, [lignes])] – observé, anticipé, impacts estimés ; textes traduits."""
    T, tr = TXT[lang], (to_en if lang == "en" else (lambda x: x))
    capa = r["effect"] == "capacite"

    def num(v):   # 5.6 → « 5,6 » en français
        return f"{v or 0:g}".replace(".", "," if lang == "fr" else ".")
    obs = [T["obs_lead"].format(s=num(r["score"]), t=num(r["threshold"]))]
    for h in r["hits"][:5]:
        obs.append(T["hit"].format(label=tr(h["label"]), w=num(h.get("points") or h.get("weight") or 1)))
        obs += evidence_lines(h, T, lang)
    why = (r.get("chain") or {}).get("why") or []
    if why:   # faisceau composé : critère par critère, aux points les plus touchés (lieux publics, jamais de personne)
        obs += [T["pts"]] + [f"• {w}" for w in why[:3]]
    a, b = period(r)
    z = _zone(r, lang)
    ant = [*([T["eff_c"]] if capa else []),
           T["intens"].format(lvl=T["lvl"][_intensity(r)], x=num(round((r["score"] or 0) / (r["threshold"] or 1), 1))),
           T["period"].format(a=a, b=b), T["zone"].format(z=zone_name(r, lang)) if z else T["nozone"]]
    if r.get("record"):   # v0.198 : ce que valent les pré-alertes passées de ce scénario
        ant.append(T["record"].format(**r["record"]))
    if r.get("others"):
        ant.append(T["others"].format(z=_zone({"countries": r["others"]}, lang)))
    imp = []
    for i in r.get("impacts") or []:
        basis = T["basis"]["learned" if i.get("learned") else "chain" if i.get("from_chain") else "param"]
        if i.get("peak") is not None:
            gap = T["gap"].format(g=i["gap"]) if (i.get("gap") or 0) > 0 else T["covered"]
            lev = f" → {', '.join(l['name'] for l in i['levers'])}" if i.get("levers") else ""
            line = T["imp"].format(desk=tr(i["desk_name"]), sign="−" if capa else "+", up=round(i["uplift"]),
                                   what=T["demand"] if capa else T["peak"], peak=i["peak"], cap=i["capacity"], gap=gap, lev=lev)
        else:
            line = T["imp_noref"].format(desk=tr(i["desk_name"]), sign="−" if capa else "+", up=round(i["uplift"] or 0),
                                         what=T["means"] if capa else T["calls"])
        imp.append(f"{line} [{basis}]")
    return [(T["obs_h"], obs), (T["ant_h"], ant), (T["imp_h"], imp or [T["noimp"]])]


def message(org, r, lang="fr", links=True):
    """Texte de la pré-alerte (e-mail, Telegram) : court, sans donnée personnelle ; v0.167 : observé → anticipé →
    impacts estimés, puis les liens vers Angor et vers la méthode."""
    T, tr = TXT[lang], (to_en if lang == "en" else (lambda x: x))
    lines = [x for x in (_lead(T, r, org), brief(r, lang) or tr(r["name"]), impact_line(r, lang)) if x]
    for title, body in sections(org, r, lang):
        lines += ["", title] + [x if not (links and getattr(x, "links", ())) else "\n".join([x.head] + [f"     {n}{' :' if lang == 'fr' else ':'} {u}" if u else f"     {n}" for n, u, _ in x.links]) for x in body]
    lines += ["", T["proof_t"].format(url=proof_url(r, lang)), T["open_t"].format(url=f"{SITE}/coordination.html#antic"), T["method_t"].format(url=method_url(lang))]
    return "\n".join(lines)


EMAIL_RE = re.compile(r"^[^@\s<>\"',;]+@[^@\s<>\"',;]+\.[A-Za-z]{2,}$")
MAX_PER_LIST = 50
VERDICTS = tuple(TXT["fr"]["verdicts"].items())


def clean_emails(values):
    """Adresses valides, sans doublon, dans l'ordre (au plus MAX_PER_LIST) ; accepte une liste ou un texte multiligne."""
    if isinstance(values, str):
        values = re.split(r"[\s,;]+", values)
    out = []
    for v in values or []:
        v = str(v).strip().lower()
        if EMAIL_RE.match(v) and v not in out:
            out.append(v)
    return out[:MAX_PER_LIST]


REGIONS_DIR = ROOT / "config" / "foresight" / "regions"
_REGIONS = None


def region_countries():
    """{id de région: [codes pays]} des 17 régions Angor (mêmes régions que la fenêtre « Plateau »)."""
    global _REGIONS
    if _REGIONS is None:
        _REGIONS = {}
        for p in sorted(REGIONS_DIR.glob("*.json")):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                _REGIONS[d["id"]] = [c for c in d.get("countries") or [] if re.fullmatch(r"[A-Z]{2}", str(c))]
            except (OSError, ValueError, KeyError):
                continue
    return _REGIONS


ANGOR_RISKS = [c for c in model.CATEGORIES if c != "other"]


def risk_families(st):
    """Familles de risques : les 6 familles Angor (« angor:<groupe> ») et celles de l'organisation (settings.risk_families)."""
    out = {f"angor:{g}": [c for c in ANGOR_RISKS if model.CATEGORIES[c]["group"] == g] for g in model.GROUPS}
    for f in st.get("risk_families") or []:
        if isinstance(f, dict) and f.get("id"):
            out[f["id"]] = [c for c in f.get("risks") or [] if c in ANGOR_RISKS]
    return out


def expand_risks(st, pick):
    """Risques Angor d'un choix {bundles, families, risks} (v0.134), même règle que AngorRisks.expand sur la page."""
    fams, out = risk_families(st), set(c for c in pick.get("risks") or [] if c in ANGOR_RISKS)
    bundles = {b.get("id"): b for b in st.get("risk_bundles") or [] if isinstance(b, dict)}
    for fid in pick.get("families") or []:
        out |= set(fams.get(fid, []))
    for bid in pick.get("bundles") or []:
        b = bundles.get(bid) or {}
        out |= {c for c in b.get("risks") or [] if c in ANGOR_RISKS}
        for fid in b.get("families") or []:
            out |= set(fams.get(fid, []))
    return [c for c in ANGOR_RISKS if c in out]


ZONE_CODE = re.compile(r"[A-Z]{2}(-[A-Z]{3})?")   # pays, ou région française « FR-BRE » (v0.199)
_FRANCE = None


def fr_region(lat, lon):
    """Région française d'une position : celle du point de veille le plus proche, à moins de 150 km (docs/coordination-zones.js,
    même règle que frRegion du moteur). None hors de France ou sans position."""
    global _FRANCE
    from .geo import haversine_km
    if _FRANCE is None:
        try:
            raw = (ROOT / "docs" / "coordination-zones.js").read_text(encoding="utf-8")
            _FRANCE = json.loads(raw.split("window.AngorZones = ", 1)[1].rstrip().rstrip(";"))["france"]
        except (OSError, ValueError, KeyError, IndexError):
            _FRANCE = {"regions": [], "points": []}
    near = min(((haversine_km(lat, lon, p[0], p[1]), p[2]) for p in _FRANCE["points"] if abs(p[0] - lat) <= 1.5), default=None)
    return _FRANCE["regions"][near[1]]["id"] if near and near[0] < 150 else None


def in_scope(zones, countries, fr=()):
    """Le périmètre d'un plateau (pays, régions françaises ; vide = partout) touche-t-il ces pays ? `fr` = régions des faits
    localisés en France, « FR-* » pour un fait national."""
    mine, seen = set(zones or []), set(countries or [])
    if not mine or mine & seen:
        return True
    local = {z for z in mine if z.startswith("FR-")}
    return bool(local) and "FR" in seen and (not fr or "FR-*" in fr or bool(local & set(fr)))


def desk_profile(st, desk_id):
    """Profil d'alerte d'un plateau : {emails, mode, risks, impact, patterns, countries, events}.
    v0.134 : mode « auto » (pré-alertes qui annoncent un impact sur lui) ou « pick » : risques Angor de ses bundles, familles
    et risques choisis, plus (impact, par défaut) les pré-alertes qui l'impactent. patterns = choix par scénario d'avant
    (v0.126 à v0.133 : codes et ensembles settings.risk_sets), encore lus tant que le plateau n'est pas réenregistré.
    countries = pays de ses régions et pays choisis (vide = partout). Sans profil (avant la v0.126) : desk_emails."""
    p = (st.get("desk_alerts") or {}).get(desk_id) or {}
    emails = clean_emails(p.get("emails") if p.get("emails") is not None else (st.get("desk_emails") or {}).get(desk_id))
    sets = {x.get("id"): x for x in st.get("risk_sets") or [] if isinstance(x, dict)}
    patterns = [str(x) for x in p.get("patterns") or []]
    for sid in p.get("sets") or []:
        patterns += [str(c) for c in (sets.get(sid) or {}).get("patterns") or [] if str(c) not in patterns]
    risks = expand_risks(st, p)
    mode = p.get("mode") or ("pick" if risks or patterns else "auto")
    zones = {c for r in p.get("regions") or [] for c in region_countries().get(r, [])}
    zones |= {str(c).upper() for c in p.get("countries") or [] if ZONE_CODE.fullmatch(str(c).upper())}
    ev = p.get("events") or {}
    impact = bool(p["impact"]) if "impact" in p else "mode" in p   # choix d'avant la v0.134 : seulement les scénarios choisis
    return {"emails": emails, "mode": mode, "risks": risks, "impact": impact, "patterns": patterns, "trade": str(p.get("trade") or "").strip().upper()[:12],   # v0.194 : métier
            "countries": sorted(zones), "events": {"on": bool(ev.get("on")), "min_sev": int(ev.get("min_sev") or 3)}}


def org_watch(st):
    """Pays suivis par l'organisation (v0.141) : pays cochés et pays des régions cochées. La page écrit déjà la liste
    développée dans watch_countries ; les régions sont redéveloppées ici, pour suivre un changement de leur liste."""
    out = [str(c).upper() for c in st.get("watch_countries") or [] if re.fullmatch(r"[A-Za-z]{2}", str(c))]
    for r in st.get("watch_regions") or []:
        out += [c for c in region_countries().get(r, []) if c not in out]
    return out or ["FR"]


def effective_watch(st, desks):
    """Pays suivis pour l'évaluation : ceux de l'organisation et ceux des zones de ses plateaux actifs (v0.127)."""
    out = org_watch(st)
    for d in desks or []:
        for c in (z[:2] for z in desk_profile(st, d["id"])["countries"]):   # « FR-BRE » → la France est suivie
            if c not in out:
                out.append(c)
    for code in st.get("pattern_zones") or {}:   # v0.194 : pays des scénarios limités à des zones
        out += [c for c in pattern_zones(st, code) if c not in out]
    return out


def pattern_zones(st, code):
    """v0.194 : pays où un scénario s'applique (settings.pattern_zones[code] = {regions, countries}) ; vide = partout."""
    z = (st.get("pattern_zones") or {}).get(code) or {}
    out = {c for r in z.get("regions") or [] for c in region_countries().get(r, [])}
    return sorted(out | {str(c).upper() for c in z.get("countries") or [] if re.fullmatch(r"[A-Za-z]{2}", str(c))})


def scoped_desks(st, desks):
    """Plateaux tels que le moteur les lit : avec leur métier et leurs pays (v0.194)."""
    return [{**d, **{k: desk_profile(st, d["id"])[k] for k in ("trade", "countries")}} for d in desks or []]


def desk_wants(prof, r, desk_id):
    """Le plateau veut-il cette pré-alerte ? Risques suivis (ou impact annoncé sur lui), puis zones."""
    impacted = any(i.get("desk_id") == desk_id and (i.get("peak") is not None or (i.get("uplift") or 0) > 0)
                   for i in r.get("impacts") or [])
    if prof.get("mode", "pick" if prof["patterns"] else "auto") == "auto":
        ok = impacted   # automatique : seulement les scénarios qui annoncent un impact sur lui (comme avant)
    else:
        ok = (prof.get("impact", False) and impacted) or r.get("code") in prof["patterns"] \
            or bool(set(prof.get("risks") or []) & set(r.get("risks") or []))
    if not ok:
        return False
    zones = set(prof["countries"])
    if not zones or r.get("unlocated") or "countries" not in r:
        return True    # partout, indice sans lieu (signal interne, KPI) ou résultat d'avant la v0.127
    return in_scope(zones, r.get("countries") or [], r.get("fr"))


def mailing_lists(st, r, desks):
    """[(id du plateau ou None, nom de la liste, adresses)] : la liste générale, puis celle de chaque plateau dont le
    profil (types de risque, zones) retient la pré-alerte."""
    out, general = [], clean_emails(st.get("alert_emails"))
    if general:
        out.append((None, "liste générale", general))
    for d in desks or []:
        prof = desk_profile(st, d["id"])
        emails = [e for e in prof["emails"] if e not in general]   # déjà prévenu par la liste générale
        if emails and desk_wants(prof, r, d["id"]):
            out.append((d["id"], d.get("name") or d.get("code") or "plateau", emails))
    return out


def new_token():
    """Jeton du lien de retour (dans l'e-mail) et son empreinte (seule stockée en base)."""
    token = pysecrets.token_urlsafe(24)
    return token, hashlib.sha256(token.encode("utf-8")).hexdigest()


def test_message(org, list_name, lang="fr"):
    """Texte de l'e-mail d'essai (v0.89) : aucune pré-alerte réelle, ce qu'il faut vérifier."""
    return "\n".join([x.format(org=org["name"], lst=list_name) for x in TXT[lang]["test"]] + ["", f"{SITE}/coordination.html#antic"])


def _headline(r, lang):
    """Description de l'objet d'une pré-alerte : la zone, puis le fait principal (dans la langue de l'e-mail, sinon omis)."""
    area = zone_name(r, lang)   # v0.233 : même zone que dans la phrase type
    fact = next((x.get("label_en") if lang == "en" else x.get("label") for h in r["hits"] for x in h.get("items") or [] if x.get("origin") in ("event", "news")), None)
    fact = " ".join(str(fact or "").split()).split(" – ")[0]
    return (" : " if lang == "fr" else ": ").join(x for x in (area, fact) if x)


def email_content(org, r, list_name, token, test=False, lang="fr"):
    """(objet, texte, html) d'une pré-alerte (ou de l'e-mail d'essai) ; liens de retour si un jeton est fourni.
    v0.129 : lang = langue de la liste (fr par défaut) ; la page de retour s'ouvre dans la même langue."""
    return email_content_full(org, r, list_name, token, test, lang, with_map=False)[:3]


def email_content_full(org, r, list_name, token, test=False, lang="fr", with_map=True):
    """(objet, texte, html, images) : v0.169 – carte de la zone (pays teintés, indices localisés et leur rayon, points
    de chaîne de risque) jointe à la pré-alerte ; images vide pour l'essai ou si rien n'est localisable."""
    T = TXT["en" if lang == "en" else "fr"]
    lang = "en" if lang == "en" else "fr"
    main = test_message(org, list_name, lang) if test else message(org, r, lang)
    from . import mail_style as M, phrases
    subject = T["t_subject"] if test else M.subject("now" if r.get("stage") == "now" else "pre", phrases.type_of(r, lang, to_en(r["name"]) if lang == "en" else r["name"]), T["lvl_s"][_intensity(r)], _headline(r, lang), lang)
    # v0.153 : charte ; v0.155 : bloc de retour commun (réponses, note 1-10, commentaire)
    fb_text, fb_html = M.feedback(token, lang, T["verdicts"], SITE, list_name) if token else ("", "")
    text = main + ("\n\n" + fb_text if fb_text else "") + "\n\n" + T["legal"]
    png = None
    if test:
        body = f'<div>{"<br>".join(escape(line) for line in main.split(chr(10)))}</div>'
    else:
        if with_map:
            from . import minimap
            png = minimap.render_zone(r, lang)
        body = prealert_html(org, r, lang, with_map=bool(png))
    inner = f'{body}{fb_html}<p style="{M.SMALL};margin-top:14px">{escape(T["legal"])}</p>'
    kicker = ("Essai" if lang == "fr" else "Test") if test else M.KINDS[lang]["now" if r.get("stage") == "now" else "pre"]
    html_doc = M.shell(inner, lang, kicker)
    return subject, text, html_doc, ([(M.MAP_CID, png)] if png else [])


ZONE_ALT = {"fr": "Carte : zone de la pré-alerte, indices localisés et leur rayon",
            "en": "Map: pre-alert area, located clues and their radius"}


def brief(r, lang):
    """v0.209 : résumé en clair, juste sous « Pré-alerte » ou « Situation en cours » (veille/phrases.py)."""
    from . import phrases
    try:
        return phrases.prealert(r, lang, to_en(r["name"]) if lang == "en" else r["name"], PARIS, zone=zone_name(r, lang))
    except Exception:   # un résumé raté ne retient jamais une alerte
        return ""


def _lead(T, r, org):
    """Première ligne : pré-alerte, ou situation déjà commencée (v0.194)."""
    return T["now" if r.get("stage") == "now" else "pre"].format(org=org["name"])


def prealert_html(org, r, lang="fr", with_map=False):
    """Corps HTML de la pré-alerte (v0.167) : trois blocs numérotés, puis « Ouvrir dans Angor » et « Comprendre la méthode »."""
    from . import mail_style as M
    T, tr = TXT[lang], (to_en if lang == "en" else (lambda x: x))
    cols = ("#2F5D62", "#C8452C", "#14171C")   # observé (sarcelle), anticipé (vermillon), impacts (encre)
    told = brief(r, lang)
    first, _, rest = (told or tr(r["name"])).partition(" Cela est dû " if lang == "fr" else " It is due ")
    impact = impact_line(r, lang)
    out = [f'<p style="{M.SMALL};margin:0 0 6px">{escape(_lead(T, r, org))}</p>',
           f'<h1 style="{M.H1};font-size:21px;line-height:1.35;margin:0 0 8px">{escape(first)}</h1>',
           f'<p style="font-size:16px;line-height:1.5;color:{M.INK};margin:0 0 8px">{escape(("Cela est dû " if lang == "fr" else "It is due ") + rest)}</p>' if rest else "",
           f'<p style="font-size:16px;line-height:1.5;color:{M.INK};margin:0 0 16px"><b>{escape(impact)}</b></p>' if impact else ""]
    for k, (title, body) in enumerate(sections(org, r, lang)):
        def cell(ln):
            txt = escape(ln.strip())
            if getattr(ln, "links", ()):
                txt = escape(ln.head.strip()) + " " + " · ".join(f'<a href="{escape(u)}" title="{escape(tip)}" style="color:{M.INK};text-decoration:underline">{escape(n)}</a>' if u else f'<span title="{escape(tip)}">{escape(n)}</span>'
                                                                 for n, u, tip in ln.links) + (f' · <a href="{escape(proof_url(r, lang))}" style="color:{M.INK}">+{ln.more}</a>' if ln.more > 0 else "")
            style = "color:#6B6558;font-size:13px;padding-left:14px" if ln.startswith("   ") else ""
            return f'<div style="margin:3px 0;{style}">{txt}</div>'
        rows = "".join(cell(ln) for ln in body)
        figure = M.minimap_html(lang, proof_url(r, lang)).replace(escape(M.DETAIL[lang][2]), escape(ZONE_ALT[lang])) if with_map and k == 1 else ""
        out.append(f'<div style="border:1px solid {M.LINE};border-left:4px solid {cols[k]};border-radius:8px;padding:12px 14px;margin:0 0 10px;background:#fff">'
                   f'<div style="font-weight:700;color:{cols[k]};margin-bottom:6px">{escape(title)}</div>{rows}{figure}</div>')
        if k < 2:
            out.append('<div style="text-align:center;color:#B0A898;font-size:16px;line-height:1;margin:-4px 0 6px">↓</div>')
    out.append(M.actions_html(proof_url(r, lang), method_url(lang), lang).replace(
        escape(M.DETAIL[lang][0]), escape(T["proof"])).replace(escape(M.DETAIL[lang][1]), escape(T["method"])))
    return "".join(out)


def send_email(recipients, subject, text, html_doc, log, smtp=None, images=None):
    """Envoi en copie cachée par le serveur du robot (Secrets SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD,
    expéditeur SMTP_FROM, à défaut RADAR_FROM ou SMTP_USER). Renvoie True si le serveur a accepté le message."""
    host = secret("SMTP_HOST")
    sender = secret("SMTP_FROM") or secret("RADAR_FROM") or secret("SMTP_USER")
    if not (host and sender and recipients):
        return False
    try:
        msg = EmailMessage()
        msg["Subject"], msg["From"], msg["To"] = subject, sender, sender
        msg["Bcc"] = ", ".join(recipients)
        msg.set_content(text)
        msg.add_alternative(html_doc, subtype="html")
        if images:   # v0.165 : mini-carte des alertes événements (pièce « inline »)
            from . import mail_style as M
            M.attach_images(msg, images)
        with (smtp or smtplib.SMTP)(host, int(secret("SMTP_PORT") or 587), timeout=30) as s:
            s.starttls()
            if secret("SMTP_USER"):
                s.login(secret("SMTP_USER"), secret("SMTP_PASSWORD") or "")
            s.send_message(msg)
        return True
    except Exception as exc:
        log(f"  Coordination : e-mail impossible ({type(exc).__name__}: {redact(str(exc))[:160]})")
        return False


MAX_SEPARATE = 2   # au-delà, les zones d'un même scénario partent dans un seul e-mail
MAX_PER_DAY = 3    # pré-alertes envoyées par scénario et par 24 h ; ensuite, seules les intensités « fortes » partent


def mailable(signals, zones, now):
    """v0.180 : zones à envoyer par e-mail. Au-delà de MAX_PER_DAY pré-alertes du même scénario en 24 h, seules les plus fortes
    (1,5 fois le seuil) partent ; les autres restent visibles dans Angor."""
    done = 0
    for s in signals:
        at = _when(s.get("created_at"))
        if str(s.get("source") or "") == f"Anticipation · {zones[0]['code']}" and at and at >= now - timedelta(hours=24):
            done += 1
    room = max(0, MAX_PER_DAY - done)
    return [z for i, z in enumerate(zones) if i < room or _intensity(z) == "strong"]


def notify_zones(db, org, st, zones, desks, log, smtp=None):
    """Envoie les pré-alertes d'un scénario à chaque liste : un e-mail par zone, ou un seul qui cite les autres au-delà de deux."""
    # v0.184 : une adresse inscrite sur plusieurs plateaux reçoit un seul e-mail par pré-alerte ; il cite ces plateaux
    lists, by_addr = {}, {}
    for z in zones:
        for desk_id, name, emails in mailing_lists(st, z, desks):
            lists.setdefault(desk_id, (name, []))[1].append(z)
            for a in emails:
                ids = by_addr.setdefault(a.strip().lower(), (a, []))[1]
                if desk_id not in ids:
                    ids.append(desk_id)
    groups = {}
    for a, ids in by_addr.values():
        groups.setdefault(tuple(ids), []).append(a)
    tokens, sent = {}, 0
    for desk_id, (_name, mine) in lists.items():   # une ligne de retour par liste et par zone (bilans)
        for z in mine if len(mine) <= MAX_SEPARATE else mine[:1]:
            if z.get("signal_id"):
                tok, digest = new_token()
                try:   # sans cette ligne de retour, l'e-mail part sans lien
                    db.post("ops_signal_feedback", {"org_id": org["id"], "signal_id": z["signal_id"], "desk_id": desk_id, "token_hash": digest})
                    tokens[(desk_id, z["signal_id"])] = tok
                except Exception as exc:   # table absente (coordination.sql pas relancé) : l'alerte part quand même
                    log(f"  Coordination : lien de retour non créé ({type(exc).__name__})")
    for ids, emails in groups.items():
        lang = list_lang(st, ids[0])
        mine = [z for z in zones if any(z is x for i in ids for x in lists[i][1])]
        batch = [(z, []) for z in mine] if len(mine) <= MAX_SEPARATE else [(mine[0], [z["area"] or c for z in mine[1:] for c in (z["countries"] or [None])[:1] if z.get("area") or c])]
        for z, others in batch:
            token = next((tokens[(i, z.get("signal_id"))] for i in ids if (i, z.get("signal_id")) in tokens), None)
            label = ", ".join(TXT[lang]["general"] if i is None else lists[i][0] for i in ids)
            subject, text, html_doc, images = email_content_full(org, {**z, "others": list(dict.fromkeys(others))}, label, token, lang=lang)
            if send_email(emails, subject, text, html_doc, log, smtp=smtp, images=images):
                sent += 1
    return sent


# ------------------------------------------------------------------ v0.89 : e-mail d'essai demandé par le back-office
TEST_SOURCE = "Essai Angor"      # signal d'essai : état « ignoré », jamais dans le bilan (source hors « Anticipation… »)
TEST_TTL = timedelta(hours=24)   # demande plus ancienne (robot arrêté) : abandonnée, à redemander


def _when(v):
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def test_due(st, now):
    """Un essai a-t-il été demandé (settings.test_email_at) depuis le dernier envoi d'essai, il y a moins de 24 h ?"""
    req, done = _when(st.get("test_email_at")), _when(st.get("test_email_done_at"))
    return bool(req and now - req <= TEST_TTL and (done is None or done < req))


def all_lists(st, desks):
    """Toutes les listes de l'organisation (générale + chaque plateau), pour l'essai : [(id du plateau, nom, adresses)]."""
    out, general = [], clean_emails(st.get("alert_emails"))
    if general:
        out.append((None, "liste générale", general))
    for d in desks or []:
        emails = [e for e in desk_profile(st, d["id"])["emails"] if e not in general]
        if emails:
            out.append((d["id"], d.get("name") or d.get("code") or "plateau", emails))
    return out


def send_test(db, org, now, log, smtp=None):
    """Envoie l'e-mail d'essai à chaque liste, avec de vrais liens de retour, et note le résultat dans les réglages
    (affiché par le back-office). Renvoie le nombre de listes servies."""
    st, o = dict(org.get("settings") or {}), quote(org["id"])
    sent, lists = 0, []
    try:
        lists = all_lists(st, db.get(f"ops_desks?select=id,code,name&org_id=eq.{o}&active=is.true"))
        if not lists:
            result = "aucune adresse dans les listes de diffusion"
        elif not (secret("SMTP_HOST") and (secret("SMTP_FROM") or secret("RADAR_FROM") or secret("SMTP_USER"))):
            result = "serveur d'envoi non configuré (secrets SMTP_* du robot)"
        else:
            signal_id = None
            try:
                rows = db.post("ops_signals", {"org_id": org["id"], "source": TEST_SOURCE, "status": "ignored",
                                               "title": "ESSAI – e-mail de test des pré-alertes"})
                signal_id = (rows[0] if isinstance(rows, list) and rows else rows if isinstance(rows, dict) else {}).get("id")
            except Exception as exc:
                log(f"  Coordination « {org['name']} » : signal d'essai non créé ({type(exc).__name__})")
            for desk_id, name, emails in lists:
                token = None
                if signal_id:
                    tok, digest = new_token()
                    try:
                        db.post("ops_signal_feedback", {"org_id": org["id"], "signal_id": signal_id, "desk_id": desk_id,
                                                        "token_hash": digest})
                        token = tok
                    except Exception as exc:   # coordination.sql pas relancé : l'essai part sans boutons
                        log(f"  Coordination : lien de retour d'essai non créé ({type(exc).__name__})")
                lang = list_lang(st, desk_id)
                if send_email(emails, *email_content(org, None, TXT[lang]["general"] if desk_id is None else name, token, test=True,
                                                     lang=lang), log, smtp=smtp):
                    sent += 1
            result = f"{sent} liste(s) sur {len(lists)} envoyée(s)" + ("" if signal_id else ", sans boutons de retour")
    except Exception as exc:
        result = f"échec ({type(exc).__name__})"
    req = _when(st.get("test_email_at"))   # horloge du navigateur en avance : l'essai ne repart pas au passage suivant
    st.update(test_email_done_at=_iso(max(now, req) if req else now), test_email_result=result)
    try:
        db.patch(f"ops_orgs?id=eq.{o}", {"settings": st})
    except Exception as exc:
        log(f"  Coordination « {org['name']} » : résultat de l'essai non enregistré ({type(exc).__name__})")
    log(f"  Coordination « {org['name']} » : e-mail d'essai, {result}")
    return sent


def _telegram(chat, text, log, session=None):
    from .notify import TELEGRAM_ON   # v0.201 : envois Telegram en veille
    token = secret("TELEGRAM_BOT_TOKEN")
    if not (TELEGRAM_ON and token and chat):
        return False
    try:
        (session or requests).post(f"https://api.telegram.org/bot{token}/sendMessage", timeout=20,
                                   json={"chat_id": chat, "text": text, "disable_web_page_preview": True}).raise_for_status()
        return True
    except Exception as exc:
        log(f"  Coordination : Telegram impossible ({type(exc).__name__}: {redact(str(exc).replace(token, '***'))[:160]})")
        return False


def _small():
    """Pays assez petits pour qu'un fait « quelque part dans le pays » reste proche (même liste que le moteur)."""
    m = re.search(r"const SMALL = new Set\('([A-Z ]+)'", ENGINE_JS.read_text(encoding="utf-8")) if ENGINE_JS.exists() else None
    return set(m[1].split()) if m else set()


ENGINE_JS = ROOT / "docs" / "coordination-anticipation.js"
FAR_KM = 200
REVISE_MAX = 60
RULES = "0.233"   # règles de distance et phrase type : une pré-alerte ouverte écrite avant est relue une fois


def too_far(ev, gaz=None, small=()):
    """v0.209 : indices d'une pré-alerte déjà envoyée trop éloignés pour aller ensemble ? {km} (None : un lieu inconnu), sinon None.
    Même règle que le moteur ; un article sans position est situé d'après le lieu qu'il cite."""
    from . import phrases
    hits = [h for h in ev.get("indicators") or [] if h.get("items")]
    if len(hits) < 2 or ev.get("effect") == "capacite" or ev.get("chain"):
        return None
    lands = {x.get("country") for h in hits for x in h["items"] if x.get("country")}
    if ev.get("pattern") in ("TEMPETE", "CRUE", "FROID", "CHALEUR", "GREVE") and len(lands) < 2:   # v0.233 : une même intempérie dans un seul pays
        return None
    for h in hits:
        for x in h["items"]:
            if x.get("origin") not in ("event", "news") or x.get("country") in small:   # agenda, chaîne, signal interne : portée nationale ou sans lieu
                return None
            if x.get("lat") is None and x.get("place") and gaz:
                spot = gaz.geocode(re.split(r"[,;(]", str(x["place"]))[0].strip(), x.get("country"))
                if spot:
                    x.update(lat=round(spot["lat"], 3), lon=round(spot["lon"], 3), precision="city")
    pairs = [phrases.closest(a, b)[2] for i, a in enumerate(hits) for b in hits[i + 1:]]
    known = [p[1] for p in pairs if p]
    if known and min(known) <= FAR_KM:
        return None
    return {"km": round(min(p[0] for p in pairs if p)) if known else None}


def revise(db, org, signals, now, log):
    """v0.209 : pré-alertes ouvertes déjà envoyées, relues avec les règles du jour. Chacune reçoit son résumé en clair ; celle dont
    les indices sont trop éloignés passe à « ignoré » avec le motif (evidence.withdrawn), visible sur sa page de preuves : elle ne
    bloque plus une vraie pré-alerte dans le même pays. Aucun e-mail : le nombre de corrections noierait les vraies alertes."""
    todo = [s for s in signals if str(s.get("source") or "").startswith("Anticipation") and s.get("status") in ("new", "watch") and s.get("id")
            and (s.get("evidence") or {}).get("indicators") and (s.get("evidence") or {}).get("revised") != RULES][:REVISE_MAX]
    if not todo:
        return 0
    from .press import gazetteer
    from .geo import Countries
    try:
        gaz = gazetteer(Countries(), log)
    except Exception:
        gaz = None
    small, out = _small(), 0
    names = {p["code"]: p["name"] for p in org.get("_patterns") or []}
    for s in todo:
        ev = json.loads(json.dumps(s["evidence"]))
        far = too_far(ev, gaz, small)
        r = {"hits": ev["indicators"], "name": names.get(ev.get("pattern")) or s.get("title") or "", "effect": ev.get("effect"), "stage": ev.get("stage"), "impacts": ev.get("impacts") or [], "code": ev.get("pattern"),
             "countries": ev.get("countries") or []}
        z = (ev.get("zones") or [None])[0]
        if z:
            r.update(area=z.get("country"), fr=z.get("fr") or [], sector=_sector({**z, "local": True}))
        ev.update(revised=RULES, brief={k: brief(r, k) for k in ("fr", "en")})
        body = {"evidence": ev}
        if far:
            ev["withdrawn"] = {**far, "at": _iso(now)}
            body["status"] = "ignored"
        try:
            db.patch(f"ops_signals?id=eq.{quote(str(s['id']))}", body)
        except Exception as exc:
            log(f"  Coordination « {org['name']} » : relecture des pré-alertes arrêtée ({type(exc).__name__})")
            break
        s.update(body)
        out += bool(far)
    log(f"  Coordination « {org['name']} » : {len(todo)} pré-alerte(s) relue(s) avec les règles du jour, {out} retirée(s) (indices trop éloignés)")
    return out


def run(payload, agenda_events, settings, log=print, now=None, base=None, node=None, session=None, chains_path=None, everything=None):
    """Point d'entrée appelé par collecte.py. Renvoie un résumé {orgs, alerts, created, notified} ou None si inactif."""
    acc = settings.get("accounts") or {}
    url, key = (acc.get("supabase_url") or "").rstrip("/"), secret("SUPABASE_SERVICE_KEY")
    if not (url and key) and base is None:
        return None
    now = now or datetime.now(timezone.utc)
    try:
        db = base or Base(url, key)
        every = db.get("ops_orgs?select=id,name,settings")
    except Exception as exc:  # tables de coordination absentes (coordination.sql pas encore exécuté), réseau…
        log(f"  Coordination : base injoignable ou pas encore installée ({type(exc).__name__})")
        return None
    for org in every:   # v0.89 : e-mail d'essai demandé depuis le back-office (avec ou sans anticipation automatique)
        if test_due(org.get("settings") or {}, now):
            send_test(db, org, now, log)
    for org in every:   # v0.177 : bilan mensuel par plateau (si coché dans les réglages)
        try:
            coordination_mensuel.run_org(db, org, now, log, lists=all_lists, lang_of=list_lang, send=send_email, site=SITE, tr_en=to_en)
        except Exception as exc:
            log(f"  Coordination « {org.get('name')} » : bilan mensuel impossible ({type(exc).__name__})")
    ev_created = ev_sent = 0
    for org in every:   # v0.135 : alertes événements des plateaux (avec ou sans anticipation automatique)
        try:
            c, n = coordination_events.run_org(db, org, payload.get("events"), now, log, everything=everything, profile=desk_profile, lang_of=list_lang,
                                               send=send_email, new_token=new_token, site=SITE,
                                               verdicts={k: TXT[k]["verdicts"] for k in TXT})
            ev_created, ev_sent = ev_created + c, ev_sent + n
        except Exception as exc:
            log(f"  Coordination « {org.get('name')} » : alertes événements impossibles ({type(exc).__name__}: {redact(str(exc))[:120]})")
    orgs = [o for o in every if (o.get("settings") or {}).get("auto_anticipation")]
    if not orgs:
        return {"orgs": 0, "alerts": 0, "created": 0, "notified": 0, "emails": 0, "bilans": 0, "event_alerts": ev_created, "event_emails": ev_sent}
    if not ENGINE.exists() or not (node or shutil.which("node")):
        log("  Coordination : node absent, anticipation automatique sautée")
        return None
    data, cal = _data(payload), _calendar(agenda_events)
    out = {"orgs": len(orgs), "alerts": 0, "created": 0, "notified": 0, "emails": 0, "bilans": 0, "event_alerts": ev_created, "event_emails": ev_sent}
    chains = _chains(chains_path or CHAINS)
    incidents = None
    for org in orgs:
        o, st = quote(org["id"]), org.get("settings") or {}
        try:   # v0.70 : bilan des signaux d'anticipation échus (annoncé → arrivé → impact mesuré)
            incidents = incidents if incidents is not None else coordination_bilan.fv.observed(payload.get("events"))
            out["bilans"] += coordination_bilan.run_org(db, org, payload.get("events"), now, log, incidents=incidents)
        except Exception as exc:
            log(f"  Coordination « {org['name']} » : bilan impossible ({type(exc).__name__})")
        try:
            patterns = db.get(f"ops_patterns?select=*&org_id=eq.{o}&active=is.true")
            if not patterns:
                continue
            patterns = upgrade_strikes(db, org, patterns, log, node=node)
            since7 = quote(_iso(now - timedelta(days=7, hours=1)))
            since14 = quote(_iso(now - timedelta(days=14)))
            desks = db.get(f"ops_desks?select=id,code,name,active,base_capacity,thresholds&org_id=eq.{o}&active=is.true")
            signals = db.get(f"ops_signals?select=id,source,status,nature,expected_at,created_at,title,family,place,desk_id,evidence"
                             f"&org_id=eq.{o}&or=(created_at.gte.{since14},status.in.(new,watch))&order=created_at.desc&limit=500")
            revise(db, {**org, "_patterns": patterns}, signals, now, log)
            kpi = db.get(f"ops_kpi_points?select=desk_id,at,incoming&org_id=eq.{o}&at=gte.{since7}&order=at.asc&limit=5000")
            levers = db.get(f"ops_lever_catalog?select=name,capacity_gain&org_id=eq.{o}")
            try:
                learned = db.post("rpc/ops_learned_impacts", {"p_org": org["id"]})
            except Exception:
                learned = []
            since90 = quote(_iso(now - timedelta(days=90)))
            try:   # v0.73 : hausses mesurées par le bilan des anticipations (même calcul que la page : mergeLearned)
                measured = db.get(f"ops_signals?select=family,evidence&org_id=eq.{o}&nature=eq.prevision"
                                  f"&source=like.Anticipation*&created_at=gte.{since90}&limit=500")
            except Exception:
                measured = []
            results = evaluate({"now": _iso(now), "data": data, "calendar": cal, "watch": effective_watch(st, desks),
                                "signals": signals, "desks": scoped_desks(st, desks), "kpi": kpi,
                                "patterns": [{**p, "zones": pattern_zones(st, p["code"])} for p in patterns], "learned": learned, "measured": measured,
                                "levers": levers, "chains": chains, "base": st.get("base_countries") or []}, node=node)
        except Exception as exc:
            log(f"  Coordination « {org['name']} » : évaluation impossible ({type(exc).__name__}: {redact(str(exc))[:160]})")
            continue
        try:   # v0.227 : pré-alertes levées, de courte durée ou reprises
            coordination_suivi.run_org(db, org, signals, results, now, log)
        except Exception as exc:
            log(f"  Coordination « {org['name']} » : suivi impossible ({type(exc).__name__})")
        try:   # v0.200 : point du matin des listes qui l'ont demandé
            coordination_matin.run_org(db, org, st, results, signals, desks, now, log, send=send_email, lang_of=list_lang, site=SITE)
        except Exception as exc:
            log(f"  Coordination « {org['name']} » : point du matin impossible ({type(exc).__name__})")
        # faisceaux composés d'abord : à scénario égal (même famille), le signal porte le « pourquoi » de la chaîne
        for r in sorted(results, key=lambda x: not x.get("composed")):
            if r["level"] != "alert":
                continue
            r["record"] = coordination_bilan.record_of(measured, r["code"])
            out["alerts"] += 1
            zones = []
            for z in fresh(r):   # v0.173 : une pré-alerte par zone pas encore annoncée
                try:
                    rows = db.post("ops_signals", signal_body(org["id"], z))
                except Exception as exc:
                    log(f"  Coordination « {org['name']} » : signal non créé ({type(exc).__name__})")
                    continue
                signal_id = (rows[0] if isinstance(rows, list) and rows else rows if isinstance(rows, dict) else {}).get("id")
                out["created"] += 1
                zones.append({**focus(z), "signal_id": signal_id})
            send = mailable(signals, zones, now) if zones else []
            if len(send) < len(zones):
                log(f"  Coordination « {org['name']} » : {len(zones) - len(send)} pré-alerte(s) de plus visible(s) dans Angor seulement (plafond de {MAX_PER_DAY} e-mails par scénario et par jour)")
            out["emails"] += notify_zones(db, org, st, send, desks, log)
            for z in send[:MAX_SEPARATE]:
                if _telegram(st.get("telegram_chat_id"), message(org, z, links=False), log, session):
                    out["notified"] += 1
    from . import fond_carte
    log(f"  Cartes des e-mails : {fond_carte.summary()}")
    log(f"  Coordination : {out['orgs']} organisation(s) en anticipation automatique · {out['alerts']} pré-alerte(s) · "
        f"{out['created']} signal(aux) créé(s) · {out['emails']} e-mail(s) · {out['notified']} message(s) Telegram · "
        f"{out['bilans']} bilan(s) d'anticipation")
    return out
