"""Contrôle d'entrée des événements : vérification a priori et permanente (v0.24).

Chaque événement passe ce contrôle **avant** d'entrer sur la carte (a priori), puis **à chaque collecte** tant qu'il
reste en mémoire (permanent : une règle améliorée s'applique aussi aux fiches déjà connues, un titre d'article lu
plus tard peut changer le verdict). Rien n'atteint la carte, les alertes e-mail/Telegram, les notes de risque ou
Pulse sans un verdict « ok ».

Verdicts (champ « triage » de l'événement en mémoire) :
- ok        : fait physique vérifié par les règles → carte ;
- context   : titre de sûreté sans fait physique (arrestation, déclaration, analyse…) → Fil seulement ;
- noise     : hors sujet, fait divers, procédure judiciaire → écarté ;
- invalid   : fiche inutilisable (position impossible, date absente ou dans le futur, titre vide) → écartée ;
- pending   : GDELT dont le titre réel de l'article n'est pas encore lu → en attente, hors carte ;
- unverifiable : GDELT dont l'article est illisible (page bloquée, sans titre) → hors carte.

Décision de l'analyste (config/verified.json, mode analyste de la carte) : « verified » ou « corrected » force
l'entrée, « false » l'interdit. C'est le seul moyen de passer outre les règles.

Le journal (store["state"]["triage"]) garde les chiffres des dernières collectes et les derniers titres écartés,
affichés dans « État des sources » pour la relecture : un faux rejet se rétablit d'un clic en mode analyste.
"""
import hashlib
import json
import re
from datetime import timedelta
from pathlib import Path

from . import acte, fait, press, press_lieux, press_mots, press_tri, avis, sens
from .model import parse_iso

# Empreinte des règles : une fiche déjà contrôlée avec les mêmes règles et le même contenu n'est pas relue (le tri
# par mots-clés coûte ~2 ms par titre : 30 000 fiches en mémoire = 1 minute). Règles modifiées → tout est relu.
RULES = hashlib.sha1(b"".join(Path(m).read_bytes() for m in (press.__file__, press_mots.__file__, press_tri.__file__, press_lieux.__file__, fait.__file__, acte.__file__, sens.__file__, avis.__file__, avis.FILE, __file__))).hexdigest()[:10]

ON_MAP = "ok"
LABELS = {"ok": "retenus", "context": "contexte (Fil)", "noise": "écartés", "invalid": "invalides",
          "pending": "en attente", "unverifiable": "invérifiables"}
# alertes, bulletins et prévisions peuvent porter une date à venir (début de validité) ; jamais un attentat
FUTURE_OK = {"earthquake", "cyclone", "storm", "flood", "wildfire", "volcano", "landslide", "extreme_temp", "drought",
             "health", "infrastructure"}
FUTURE_DAYS = 10
JOURNAL_RECENT = 150
JOURNAL_RUNS = 48
ALARM_MIN = 20          # alarme : au moins 20 nouveautés d'une source…
ALARM_RATE = 0.85       # … dont plus de 85 % refusées (flux devenu hors sujet, ou règle trop stricte)
CONTEXT_REASONS = {"arrestation ou suites", "projet déjoué", "déclaration", "analyse", "rétrospective ou démenti",
                   "prévention, bilan ou suites", "annonce militaire", "annonce de sécurité", "travaux programmés", "signal politique"} | acte.MOTIFS


def sanity(e, now):
    """Fiche inutilisable (motif) ou None."""
    lat, lon = e.get("lat"), e.get("lon")
    if lat is None or lon is None:
        return "position absente"
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return "position illisible"
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return "position impossible"
    if abs(lat) < 0.01 and abs(lon) < 0.01:
        return "position nulle (0, 0)"
    if not (e.get("title") or "").strip():
        return "titre vide"
    try:
        d = parse_iso(e.get("date"))
    except (TypeError, ValueError):
        d = None
    if d is None:
        return "date illisible"
    limit = now + (timedelta(days=FUTURE_DAYS) if e.get("category") in FUTURE_OK else timedelta(hours=2))
    if d > limit:
        return "date dans le futur"
    return None


# v0.203 : motifs qui disent seulement « je n'ai pas trouvé le mot attendu ». Ils ne valent rien dans une langue que les mots-clés
# lisent mal ; les autres motifs (procès, sport, prévision…) reposent sur un mot trouvé et ne sont jamais revus.
ABSENCE = {"analyse (pas d'incident)", "fait divers", "hors sujet", "accident", "fait divers local", "suites judiciaires ou hommage"}


# commentaire d'un fait déjà connu : sa traduction contient les mots du fait, mais n'en rapporte pas un nouveau
_COMMENT_RE = re.compile(r"\b(?:statements?|reactions?|reacts|condemn\w*|denounc\w*|denies|residents confirm|security situation|"
                         r"(?:attend|attended|hold|held) (?:the )?funerals?|funerals? (?:of|for|held))\b", re.I)


SECOND = "relu dans sa traduction"


def second_look(e):
    """Rejet « par absence de mot » d'un titre que l'IA a lu et jugé physique : les mêmes règles relisent sa traduction anglaise.
    Deux lectures doivent s'accorder (l'IA ET les règles) ; l'IA seule ne suffit pas à faire entrer une fiche."""
    en = (e.get("title_en") or "").strip()
    if not ("ai" in (e.get("tags") or []) and e.get("physical") is True and en) or press.norm(en) == press.norm(e["title"]):
        return False
    if _COMMENT_RE.search(en):
        return False
    return not press.not_incident(en, e["category"]) and not press.context(en, e["category"])


# v0.206 : titres publiés à tort (relecture de 170 fiches tirées au sort le 26/12/2026) : réactions, travaux programmés, suites et
# statistiques. Lus sur la traduction anglaise, la même pour toutes les langues ; ils restent dans le Fil.
_LATE = [
    ("déclaration", re.compile(r"^(?:[\w'’.-]+ ){1,6}?(?:strongly )?(?:condemns?|denounces?|deplores?|extends? condolences|raises? alarm|expresses?)\b|"
                               r"\b(?:say|says) (?:the )?(?:security )?(?:situation )?(?:is )?stable\b|^new accusations\b", re.I)),
    ("travaux programmés", re.compile(r"\b(?:to lose power|scheduled (?:power|outage|maintenance)|planned (?:power cut|outage|blackout)|announces? (?:a )?power cuts?|"
                                      r"check if your (?:home|area|street)|controlled (?:blast|explosion|demolition|detonation))\b", re.I)),
    ("prévention, bilan ou suites", re.compile(r"\b(?:forms? (?:an? )?(?:\w+ )?task force|follow(?:s|ing) up(?: on)?|no arrests? over|no prima facie|releases? details|"
                                               r"demands? (?:clarity|answers|an explanation)|demands? \w+ (?:clarify|explain|investigate)|attack ruled out|secures? replacement)\b", re.I)),
    ("analyse", re.compile(r"\b\d+ cases? in 20\d\d\b|\bkilled in \w+ (?:\w+ )?(?:states|provinces|countries) in 20\d\d\b|\bin armed attacks, accidents\b", re.I)),
]
_FACT_FIRST = re.compile(r"^[^;:.]*\b(?:kill\w*|dead|injur\w*|wound\w*|destroy\w*|explo\w+)\b[^;:.]*[;:]", re.I)


_FACT_TOO = re.compile(r"\b(?:protests?|protesters|rally|riots?|clashes|shot dead)\b", re.I)   # la réaction EST le fait (manifestation), ou un fait la suit


def late(e):
    """Motif « Fil seulement » d'une fiche dont le titre anglais commente un fait au lieu de le rapporter, sinon None."""
    en = (e.get("title_en") or "").strip()
    if press.aftermath(e.get("title") or "") or press.aftermath(en):   # v0.209 : dans la langue d'origine aussi, avant toute lecture par l'IA
        return "suites d'un fait connu"
    if not en:
        return None
    for why, rx in _LATE:
        m = rx.search(en)
        if m and not (why == "déclaration" and (_FACT_FIRST.search(en[: m.end()]) or _FACT_TOO.search(en))):
            return why
    return None


def _press(e, tags):
    """Verdict des règles de titre pour une fiche de presse."""
    why = press.not_incident(e["title"], e["category"])
    if why and not (why in ABSENCE and second_look(e)):
        return "noise", why
    if why and late(e):
        return "context", late(e)
    if why:
        return "ok", SECOND
    if late(e):
        return "context", late(e)
    if "ai" in tags and e.get("physical") is True:   # l'IA a lu le titre : fait physique confirmé
        return "ok", None
    if "ai" in tags and e.get("physical") is False:
        return "context", "contexte (IA)"
    if "ai" not in tags and not press.classify(e["title"])[0]:
        return "noise", "hors sujet"
    ctx = press.context(e["title"], e["category"])
    return ("context", ctx) if ctx else ("ok", None)


def read_by_ai(e):
    """L'IA a lu la fiche et dit si le fait est physique : ses mots ne sont plus à interpréter."""
    return "ai" in (e.get("tags") or []) and e.get("physical") is not None


def verdict(e, now, verified=None):
    """(statut, motif) d'un événement, selon les règles du moment et les décisions de l'analyste."""
    v = (verified or {}).get(e["id"])
    if v and v.get("status") in ("verified", "corrected"):
        return "ok", "validé par l'analyste"
    if v and v.get("status") == "false":
        return "noise", "infirmé par l'analyste"
    bad = sanity(e, now)
    if bad:
        return "invalid", bad
    tags = e.get("tags") or []
    if "press" in tags:
        if e.get("sources") and all(press.excluded_outlet(s) for s in e["sources"]):
            return "noise", "réseau social exclu"
        if e.get("said") == "publicite":
            return "noise", "publicité"
        if e.get("said") == "declaration":   # v0.210 : celui qui parle n'est pas l'incident (veille/fait.py)
            return "context", "déclaration"
        no_act = acte.refus(e)      # v0.212 : le mot « terroriste » ne fait pas un attentat (veille/acte.py)
        if no_act and no_act != acte.UNPROVEN:
            return ("noise" if no_act in acte.HORS_SUJET else "context"), no_act
        why_not = None if read_by_ai(e) else sens.refus(e)   # v0.224 : sens figuré, rétrospective, projet, démenti (veille/sens.py)
        if why_not:
            return why_not
        status, why = _press(e, tags)
        if status == "ok" and not no_act and avis.doute(e):   # v0.224 : second avis statistique, tant que l'IA n'a pas lu la fiche
            return "context", avis.DOUTE
        return ("context", no_act) if status == "ok" and no_act and why != SECOND else (status, why)
    if e.get("source") == "GDELT":
        if (e.get("title") or "").startswith("Occupation of territory"):
            return "noise", "situation, pas un fait daté"   # code CAMEO 192, retiré de la collecte (v0.28)
        if not e.get("headline"):
            return ("unverifiable", "article illisible") if e.get("headline_failed") else ("pending", "titre de l'article à lire")
        why = press.gdelt_noise(e["headline"])
        if why:
            return ("context", why) if why in CONTEXT_REASONS else ("noise", why)
        return "ok", None
    return "ok", None   # sources officielles (USGS, GDACS, NWS, OMS…) : déjà des événements vérifiés



def _signature(e):
    keys = ("title", "category", "headline", "headline_failed", "physical", "tags", "source", "title_en", "said", "snippet")
    return RULES + hashlib.sha1(json.dumps([e.get(k) for k in keys], ensure_ascii=False, default=str).encode()).hexdigest()[:12]


def check(events, now, verified=None):
    """Pose le verdict sur chaque événement (champ « triage ») ; renvoie {statut: nombre}.
    Le verdict garde sa date d'origine tant qu'il ne change pas (« since »)."""
    counts = {}
    stamp = now.replace(microsecond=0).isoformat()
    for e in events:
        old = e.get("triage") or {}
        sig = _signature(e)
        if old.get("sig") == sig and e["id"] not in (verified or {}) and not old.get("analyst") \
                and not sanity(e, now) and old.get("status") != "invalid":
            status, reason = old["status"], old.get("reason")      # même contenu, mêmes règles : verdict inchangé
        else:
            status, reason = verdict(e, now, verified)
        since = old.get("since") if old.get("status") == status else stamp
        e["triage"] = {"status": status, **({"reason": reason} if reason else {}), "since": since, "sig": sig,
                       **({"analyst": True} if e["id"] in (verified or {}) else {})}
        counts[status] = counts.get(status, 0) + 1
    return counts


def degraded(events, state):
    """IA arrêtée (crédit épuisé, panne : du 26/12 à 03 h 37, sans que personne ne le voie) : une fiche de presse non lue peut
    encore alerter si deux sources indépendantes la rapportent et que son titre dit un fait concret (bilan ou attaque). L'e-mail
    précise qu'elle n'a pas été relue. Renvoie le nombre de fiches ainsi admises ; le champ est refait à chaque passage."""
    n = 0
    for e in events:
        e.pop("unread_ok", None)
        if not (state or {}).get("ai_down") or "press" not in (e.get("tags") or []) or e.get("physical") is not None or e.get("read"):
            continue
        t = press.norm(f"{e.get('title') or ''} {e.get('title_en') or ''}")
        if int((e.get("corroboration") or {}).get("independent") or 1) > 1 and (press.casualty_toll(t) or press._CONCRETE_ATTACK_RE.search(t)):
            e["unread_ok"] = True
            n += 1
    return n


def alertable(e):
    """v0.209 : cette fiche peut-elle déclencher un message (e-mail, webhook) ? Une fiche de presse attend que l'IA l'ait lue et y
    ait vu un fait physique, ou au moins 4 médias, ou la validation de l'analyste. Mesure du 26/12 sur 46 fiches graves : les 27 lues
    étaient de vrais faits, les 19 non lues contenaient l'essentiel du bruit (dont « Après l'attentat de Trappes… »). Elle reste
    visible sur la carte en attendant ; lue au passage suivant, elle part alors (fenêtre de 6 h)."""
    tags = e.get("tags") or []
    if (e.get("verified") or {}).get("status") in ("verified", "corrected"):
        return True
    terrain = e.get("terrain") or {}   # v0.228 : réponse d'un prestataire sur place (veille/terrain.py)
    if bool(terrain.get("oui")) != bool(terrain.get("non")):
        return bool(terrain.get("oui"))
    if e.get("said") == "rapporte":   # réaction : le fait commenté peut dater de plusieurs jours, jamais une alerte à lui seul
        return False
    if "press" in tags:
        return e.get("physical") is True or e.get("read") is True or e.get("unread_ok") is True or e.get("confidence") == "high"
    if e.get("source") == "GDELT":   # codage automatique : jamais seul
        return int((e.get("corroboration") or {}).get("independent") or 1) > 1
    return True


def on_map(events):
    return [e for e in events if (e.get("triage") or {}).get("status") == ON_MAP]


def summary(counts):
    return ", ".join(f"{n} {LABELS.get(k, k)}" for k, n in sorted(counts.items(), key=lambda kv: -kv[1]))


def alarms(new_events):
    """Sources dont presque toutes les nouveautés sont refusées : flux à revoir ou règle trop stricte."""
    per = {}
    for e in new_events:
        src = e.get("source") or "?"
        st = (e.get("triage") or {}).get("status")
        tot, ko = per.get(src, (0, 0))
        per[src] = (tot + 1, ko + (st in ("noise", "invalid", "unverifiable")))
    return [f"{src} : {ko}/{tot} nouveautés refusées" for src, (tot, ko) in sorted(per.items())
            if tot >= ALARM_MIN and ko / tot > ALARM_RATE]


def journal(store, now, new_counts, all_counts, all_events, alarm_list):
    """Mémoire du contrôle : chiffres des dernières collectes et derniers titres refusés (relecture de l'analyste)."""
    j = store.setdefault("state", {}).setdefault("triage", {})
    runs = j.setdefault("runs", [])
    runs.append({"date": now.replace(microsecond=0).isoformat(), "new": new_counts, "all": all_counts,
                 **({"alarms": alarm_list} if alarm_list else {})})
    del runs[:-JOURNAL_RUNS]
    j["second"] = sum(1 for e in all_events if (e.get("triage") or {}).get("reason") == SECOND)
    refused = [e for e in all_events if (e.get("triage") or {}).get("status") not in (ON_MAP, "pending")]
    refused.sort(key=lambda e: (e["triage"].get("since", ""), e.get("date", "")), reverse=True)
    j["recent"] = [{"id": e["id"], "source": e.get("source"), "category": e.get("category"), "country": e.get("country"),
                    "title": (e.get("headline") if e.get("source") == "GDELT" and e.get("headline") else e.get("title")),
                    "url": e.get("url"), "date": e.get("date"),
                    **{k: v for k, v in e["triage"].items() if k not in ("sig", "analyst")}} for e in refused[:JOURNAL_RECENT]]
    return j


def payload(store):
    """Résumé publié pour « État des sources » (données réservées aux comptes validés)."""
    j = (store.get("state") or {}).get("triage") or {}
    runs = j.get("runs") or []
    if not runs:
        return None
    last = runs[-1]
    day = [r for r in runs if r["date"] >= runs[-1]["date"][:10]]
    new_day = {}
    for r in day:
        for k, n in (r.get("new") or {}).items():
            new_day[k] = new_day.get(k, 0) + n
    return {"last": last, "today": new_day, "recent": j.get("recent", [])[:80], "second": j.get("second", 0),
            "alarms": [a for r in runs[-6:] for a in r.get("alarms", [])]}
