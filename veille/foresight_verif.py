"""Apprentissage des chaînes de risque (v0.35) : chaque prévision est confrontée aux incidents réellement constatés, et
les seuils de chaque chaîne s'ajustent d'eux-mêmes, dans des bornes, au vu des résultats. Même principe que l'outil
d'anticipation de l'International Crisis Group : on ne croit une prévision que si elle se vérifie.

1. **Registre** (data/foresight_ledger.json) : à chaque collecte, chaque point d'une chaîne au moins « à surveiller »
   devient une prévision {chaîne, point, fenêtre, niveau, score}. Les collectes successives prolongent la même
   prévision tant que les fenêtres se touchent (pas de doublons toutes les 30 minutes).
2. **Vérification**, une fois la fenêtre close (+ `marge_h`) : un incident **constaté** (pas une vigilance ni une
   prévision : Meteoalarm, Vigicrues, NWS, INMET, vigilances CAP sont exclus) de la bonne famille, à moins de `rayon_km` du
   point, entre le début de la fenêtre moins 6 h et sa fin plus `marge_h`, confirme la prévision (« confirmée ») ; sinon
   elle est « non confirmée ». La famille est donnée par le bloc `verification` de la chaîne : `categories` (catégories
   Angor) et/ou `mots` (dans le titre). v0.36 (3 décembre) : mots multilingues ; « stem* » = racine (russe, turc : « шторм* »,
   « fırtına* ») ; dans les écritures sans espaces ou à préfixes collés (chinois, japonais, thaï, arabe, devanagari…),
   le mot est cherché tel quel dans le texte ; `mots_exclus` : un titre qui en contient un ne compte pas par ses mots
   (« protesters storm parliament », « air strike » ne confirment ni une tempête ni une grève).
3. **Incidents manqués** : un incident de la famille d'une chaîne, près d'un de ses points, que la chaîne n'avait pas
   vu venir (aucune prévision « à surveiller » ou plus ne couvrait ce lieu et ce moment).
4. **Fiabilité** sur 60 jours, par chaîne : précision (part des pré-alertes confirmées), détection (part des incidents
   vus venir), score de Brier (le score de la chaîne lu comme une probabilité).
5. **Ajustement** (data/foresight_learning.json), au plus une fois par semaine et par chaîne, à partir de 8 pré-alertes
   vérifiées : précision < 30 % → seuils relevés de 0,05 (moins de fausses alertes) ; précision > 70 % mais détection
   < 50 % avec au moins 3 incidents manqués → seuils abaissés de 0,05. Bornes : pré-alerte entre 0,35 et 0,75. Chaque
   ajustement est daté et motivé ; une chaîne à précision ≥ 60 % est marquée « validée par les faits ».
   v0.60 : `"mots_requis": true` dans le bloc `verification` : un incident doit être d'une des `categories` ET contenir
   un des `mots` (catégorie trop large : « infrastructure » couvre pannes de courant, déraillements, effondrements).

v0.36 :
- **Couverture** : une prévision sans incident, dans un pays où nos sources n'ont relevé ni incident de la famille ni
  30 incidents tout court en 30 jours, est « non vérifiable » (pas une fausse alerte) : un pays muet ne doit pas faire
  passer une bonne prévision pour une erreur. Elle sort du calcul de la précision.
- **Compétence** : chaque prévision vérifiée reçoit sa probabilité « naïve » (au moins un incident de la famille, au
  même endroit, sur une fenêtre de même durée, au rythme des 30 derniers jours) ; la compétence d'une chaîne
  = (précision − précision naïve) / (1 − précision naïve). Une chaîne qui ne bat pas la naïve n'apporte rien.
- **Verdict de l'analyste** (config/foresight/verdicts.json, exporté depuis la page en mode analyste :
  risques.html?analyste=1) : « confirmée » ou « non confirmée » remplace le verdict automatique et compte double.
- **Bilan** publié sur la page (dernières prévisions confirmées avec leur preuve, non confirmées, incidents manqués) et
  **synthèse hebdomadaire** (Telegram ou e-mail, le lundi) : « ce que nous avions vu venir, ce que nous avons manqué ».

v0.68 (14 décembre, bilan des anticipations, chantier 1) : vérification assainie.
- **Flux routiers** (Bison Futé, DIR : « A0086 : route fermée… ») : un événement de ce type ne confirme une prévision
  et ne compte comme incident manqué que si son titre contient un des `mots` de la chaîne ; sa seule catégorie
  (« infrastructure ») ne suffit plus. 218 fermetures de route en 8 jours confirmaient à tort les grèves et gonflaient
  les « manques » des chaînes grève et transport.
- **Incidents manqués** : seulement les incidents de gravité « élevée » ou plus (`MISS_MIN_SEV`, réglable par chaîne avec
  `manques_gravite` dans le bloc `verification`) : un fait divers modéré n'est pas une crise que la chaîne aurait dû voir.
  Sans ce filtre, les « manques » (5 000 sur 60 jours) écrasaient la détection et faisaient baisser les seuils à tort.
- **Reprise** : à la première collecte de cette version, les manques enregistrés sont effacés (recalculés sur 10 jours)
  et les prévisions automatiques des 25 derniers jours sont revérifiées avec les nouvelles règles (`ledger["version"]`).

Limites assumées : la couverture de la presse varie selon les pays ; les ajustements restent donc prudents, bornés et
lisibles (page « Risques à venir », journal).
"""
import functools
import json
import math
import re
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import cap_monde, constat_meteo

VERDICTS = Path(__file__).resolve().parents[1] / "config" / "foresight" / "verdicts.json"
DEFAULT_THR = {"surveiller": 0.25, "prealerte": 0.5, "alerte": 0.8}
# vigilances, prévisions et avis (EASA : bulletins de zone de conflit) : ils annoncent, ils ne constatent pas
WARNINGS = re.compile(r"meteoalarm|pr[ée]fectures|vigicrues|\bnws\b|national weather service|vigilance|cap\b|swic|\beasa\b|\binmet\b|us embassy", re.I)
KEEP_DAYS = 60
MIN_N = 8
STEP = 0.05
BOUNDS = {"surveiller": (0.2, 0.45), "prealerte": (0.35, 0.75), "alerte": (0.65, 0.95)}
MISS_LOOKBACK_D = 10
MISS_MIN_SEV = 3          # v0.68 : un incident « manqué » est au moins de gravité élevée
# v0.68 : flux de trafic routier (fermetures, véhicules en panne) : jamais preuve par leur seule catégorie
ROUTINE = re.compile(r"bison\s*fut|\bdir\s+(?:nord|est|ouest|sud|centre|med|atl|massif)|traffic england|511\b", re.I)
LEDGER_VERSION = 136      # v0.136 : prévisions « non confirmées » faute de preuves dans nos sources revérifiées
REVERIFY_DAYS = 25
COVER_DAYS = 30
TIME_BUDGET_S = 90      # v0.95 : par étape (vérification, manques) ; le reste attend le passage suivant
COVER_TOTAL = 30          # au-delà de 30 incidents en 30 jours, un pays est « couvert » même sans incident de la famille


def _country(row):
    """Pays d'un point : champ `pays`, sinon `dep` s'il ressemble à un code pays (deux lettres), sinon la France."""
    if row.get("pays"):
        return str(row["pays"]).upper()
    dep = str(row.get("dep") or "")
    return dep.upper() if len(dep) == 2 and dep.isalpha() else "FR"


def _norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower().replace("ı", "i"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _unspaced(w):
    """Écritures où `\\b` ne sépare pas les mots (pas d'espaces, préfixes collés, voyelles combinantes) : de l'hébreu
    (U+0590) à la fin du plan multilingue, hors latin étendu (vietnamien) et ponctuation générale."""
    return any(ord(c) >= 0x0590 and not 0x1E00 <= ord(c) <= 0x206F for c in w)


def _word_re(w):
    """Expression d'un mot de vérification (déjà normalisé)."""
    if _unspaced(w):
        return re.escape(w.rstrip("*"))
    if w.endswith("*"):
        return rf"\b{re.escape(w[:-1])}\w*"
    return rf"\b{re.escape(w)}(s|e|es|ee|ees|x|d|ed|ing)?\b"


@functools.lru_cache(maxsize=1024)
def _combined(words):
    """Une seule expression compilée pour une liste de mots (v0.95 : plus de 800 mots au total dépassaient le cache
    d'expressions de `re` ; chaque recherche recompilait, et l'apprentissage durait plus de 8 minutes)."""
    pats = [_word_re(w) for w in words if w]
    return re.compile("|".join(f"(?:{p})" for p in pats)) if pats else None


@functools.lru_cache(maxsize=4096)
def _norm_words(words):
    return tuple(_norm(w) for w in words)


def word_match(text, words, exclude=()):
    """Un des `words` dans `text` (normalisé), sauf si `text` contient un des `exclude`."""
    ex = _combined(tuple(exclude))
    if ex is not None and ex.search(text):
        return False
    rx = _combined(tuple(words))
    return bool(rx is not None and rx.search(text))


def _ts(s):
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()
    except ValueError:
        return None


def _load(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _save(path, doc):
    Path(path).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


# ------------------------------------------------------------------ 1. registre
def record(ledger, results, now):
    """Ajoute ou prolonge les prévisions des résultats (points au moins « à surveiller »)."""
    preds = ledger.setdefault("predictions", [])
    open_by = {}
    for p in preds:
        if p.get("issue") is None:
            open_by.setdefault((p["chain"], p["point"]), []).append(p)
    nows, added = now.timestamp(), 0
    for r in results or []:
        for pt in r.get("points") or []:
            if pt.get("level") in (None, "calme"):
                continue
            pic = _ts(pt.get("pic")) or nows
            t0 = _ts(pt.get("debut")) or pic - 12 * 3600
            t1 = _ts(pt.get("fin")) or pic + 12 * 3600
            same = next((p for p in open_by.get((r["code"], pt["id"]), [])
                         if t0 <= p["fin"] + 12 * 3600 and t1 >= p["debut"] - 12 * 3600), None)
            if same:
                same["debut"], same["fin"] = min(same["debut"], t0), max(same["fin"], t1)
                if (pt.get("score") or 0) > same["score"]:
                    same["score"], same["level"] = pt.get("score") or 0, pt.get("level")
                continue
            p = {"id": f"{r['code']}|{pt['id']}|{int(t0) // 3600}",
                 "chain": r["code"], "zone": r.get("zone") or "FR", "point": pt["id"], "nom": pt.get("nom"),
                 "lat": pt.get("lat"), "lon": pt.get("lon"), "debut": t0, "fin": t1, "score": pt.get("score") or 0,
                 "level": pt.get("level"), "created": nows, "issue": None, "pays": _country(pt)}
            preds.append(p)
            open_by.setdefault((r["code"], pt["id"]), []).append(p)
            added += 1
    return added


# ------------------------------------------------------------------ 2. incidents
def observed(events):
    """Incidents constatés (les vigilances et prévisions ne valent pas preuve), avec position et date."""
    out = []
    for e in events or []:
        names = " ".join([str(e.get("source") or "")] + [str(s.get("name") or "") for s in e.get("sources") or []])
        if WARNINGS.search(names):
            continue
        t = _ts(e.get("date"))
        try:
            la, lo = float(e["lat"]), float(e["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if t is None:
            continue
        out.append({"id": e.get("id"), "cat": e.get("category"), "t": t, "lat": la, "lon": lo,
                    "pays_seul": e.get("precision") == "country", "lang": str(e.get("lang") or "")[:5],
                    "pays": str(e.get("country") or "").upper(),
                    "txt": _norm(f"{e.get('title') or ''} {e.get('summary') or ''}"), "title": (e.get("title") or "")[:140],
                    "source": e.get("source"), "sev": int(e.get("severity") or 0), "routine": bool(ROUTINE.search(names))})
    return out


def _matches(inc, spec):
    """L'incident est-il de la famille de la chaîne ? `exclure_sources` : sources qui alimentent déjà la prévision
    (GDACS pour les cyclones), dont les fiches ne peuvent pas la confirmer (raisonnement circulaire)."""
    if inc.get("source") in set(spec.get("exclure_sources") or []):
        return False
    cats, words = set(spec.get("categories") or []), _norm_words(tuple(spec.get("mots") or []))
    exclude = _norm_words(tuple(spec.get("mots_exclus") or []))
    if spec.get("mots_requis"):
        # v0.60 : catégorie trop large (« infrastructure » = pannes, déraillements, effondrements…) → il faut aussi un mot
        return inc["cat"] in cats and word_match(inc["txt"], words, exclude)
    if inc.get("routine"):   # v0.68 : flux routier → seulement par les mots
        return bool(words) and word_match(inc["txt"], words, exclude)
    return (inc["cat"] in cats) or word_match(inc["txt"], words, exclude)


def _how(inc, spec):
    """« categorie » si la catégorie seule suffisait à rattacher l'incident à la chaîne, sinon « mot »."""
    if spec.get("mots_requis") or inc.get("routine"):
        return "mot"
    return "categorie" if inc["cat"] in set(spec.get("categories") or []) else "mot"


def languages(ledger, now, days=14):
    """Preuves des prévisions confirmées (automatiquement) sur `days` jours : par langue d'article, et parmi elles celles
    trouvées par un mot (la catégorie ne suffisait pas). Une langue à zéro durablement = presse de cette langue absente."""
    since = now.timestamp() - days * 86400
    by_lang, by_word, n, known = {}, {}, 0, 0
    for p in ledger.get("predictions") or []:
        if p.get("issue") != "confirmee" or p.get("humain") or (p.get("verifie") or 0) < since:
            continue
        n += 1
        for pr in p.get("preuves") or []:
            if "par" not in pr:          # preuve écrite avant la v0.106
                continue
            known += 1
            lang = pr.get("lang") or "?"
            by_lang[lang] = by_lang.get(lang, 0) + 1
            if pr["par"] == "mot":
                by_word[lang] = by_word.get(lang, 0) + 1
    order = sorted(by_lang, key=lambda k: -by_lang[k])
    return {"jours": days, "confirmees": n, "preuves": known,
            "langues": [{"lang": k, "preuves": by_lang[k], "par_mot": by_word.get(k, 0)} for k in order]}


def _spec(chain):
    return {**{"rayon_km": 75, "marge_h": 24}, **(chain.get("verification") or {})}


# v0.107 : trace des cyclones. Une fiche de cyclone (JTWC, NOAA NHC/CPHC, GDACS) est UNE fiche dont la position change
# à chaque avis : sans mémoire, la vérification ne voit que la dernière position, et un typhon passé près d'une ville
# puis éloigné ne confirme plus la prévision faite pour cette ville. On garde chaque position (14 jours, 80 points au
# plus par cyclone) ; elles servent à la vérification (pas aux « manques », pour ne pas compter dix fois un même cyclone).
TRACK_CATS = {"cyclone"}
TRACK_DAYS = 14
TRACK_MAX = 80


def track(ledger, events, now):
    """Ajoute la position du moment de chaque fiche de cyclone ; oublie les traces de plus de 14 jours. → points ajoutés."""
    traces, added = ledger.setdefault("traces", {}), 0
    for e in events or []:
        if e.get("category") not in TRACK_CATS or e.get("precision") not in (None, "exact"):
            continue
        t = _ts(e.get("date"))
        try:
            la, lo = round(float(e["lat"]), 2), round(float(e["lon"]), 2)
        except (KeyError, TypeError, ValueError):
            continue
        if t is None or not e.get("id"):
            continue
        tr = traces.setdefault(e["id"], {"source": e.get("source"), "title": (e.get("title") or "")[:140], "pts": []})
        tr["title"] = (e.get("title") or tr["title"])[:140]
        if tr["pts"] and (tr["pts"][-1][0] >= t or tr["pts"][-1][1:3] == [la, lo]):
            continue
        tr["pts"] = (tr["pts"] + [[t, la, lo, str(e.get("country") or "").upper()]])[-TRACK_MAX:]
        added += 1
    cut = now.timestamp() - TRACK_DAYS * 86400
    for k in [k for k, v in traces.items() if not v.get("pts") or v["pts"][-1][0] < cut]:
        del traces[k]
    return added


def track_incidents(ledger, current):
    """Positions passées des cyclones, en incidents (la dernière, déjà dans `current`, n'est pas répétée)."""
    have = {(i["id"], i["t"]) for i in current}
    out = []
    for cid, tr in (ledger.get("traces") or {}).items():
        for k, (t, la, lo, pays) in enumerate(tr.get("pts") or []):
            if (cid, t) in have:
                continue
            out.append({"id": f"{cid}@{k}", "cat": "cyclone", "t": t, "lat": la, "lon": lo, "pays_seul": False, "lang": "",
                        "pays": pays, "txt": _norm(tr.get("title") or ""), "title": tr.get("title") or "",
                        "source": tr.get("source"), "sev": 0, "routine": False})
    return out


# ------------------------------------------------------------------ 3. vérification
def verify(ledger, chains_by_code, incidents, now):
    """Clôt les prévisions dont la fenêtre est passée ; renvoie le nombre de prévisions vérifiées."""
    nows, n = now.timestamp(), 0
    fams, t_start = {}, time.monotonic()
    for p in ledger.get("predictions") or []:
        ch = chains_by_code.get(p["chain"])
        if p.get("issue") is not None or not ch or not ch.get("verification"):
            continue
        sp = _spec(ch)
        if nows < p["fin"] + sp["marge_h"] * 3600:
            continue
        if time.monotonic() - t_start > TIME_BUDGET_S:   # le reste au passage suivant : la collecte ne doit jamais caler
            break
        t0, t1 = p["debut"] - 6 * 3600, p["fin"] + sp["marge_h"] * 3600
        if p["chain"] not in fams:   # v0.95 : la famille d'incidents d'une chaîne, calculée une fois par passage
            fams[p["chain"]] = [i for i in incidents if _matches(i, sp)]
        fam = fams[p["chain"]]
        near = _near(p, fam, sp)
        hits = [i for i in near if t0 <= i["t"] <= t1]
        # probabilité naïve : au moins un incident ici sur une fenêtre de même durée, au rythme des 30 derniers jours
        rate = sum(1 for i in near if nows - COVER_DAYS * 86400 <= i["t"] and not t0 <= i["t"] <= t1) / COVER_DAYS
        p["base"] = round(1 - math.exp(-rate * max(1 / 24, (t1 - t0) / 86400)), 3)
        pays = p.get("pays") or "FR"
        # v0.136 : un pays très suivi (≥ 30 incidents en 30 j) n'est « couvert » que si nos sources y ont déjà publié au
        # moins un fait de la famille de la chaîne (toute la période gardée). Sinon (ex. verglas en France : la presse
        # suivie ne publie presque jamais ces faits), l'absence de preuve ne dit rien : la prévision est « non vérifiable »
        # (motif famille_absente), pas une fausse alerte, et elle ne fait pas monter le seuil de la chaîne.
        seen_here = fams.setdefault(p["chain"] + "#pays", {})
        if not seen_here and fam:
            for i in fam:
                seen_here[i["pays"]] = seen_here.get(i["pays"], 0) + 1
        covered = any(i["pays"] == pays and nows - COVER_DAYS * 86400 <= i["t"] for i in fam) or (seen_here.get(pays, 0) > 0 and sum(
            1 for i in incidents if i["pays"] == pays and nows - COVER_DAYS * 86400 <= i["t"]) >= COVER_TOTAL)
        p["issue"] = "confirmee" if hits else "non_confirmee" if covered else "non_verifiable"
        if not hits and not seen_here.get(pays):
            p["motif"] = "famille_absente"
        else:
            p.pop("motif", None)
        # v0.106 : langue de l'article et ce qui l'a rattaché à la chaîne (catégorie ou mot), pour mesurer l'apport des
        # mots non anglais et non français (P1 du 03/12)
        p["preuves"] = [{"titre": i["title"], "source": i["source"], "id": i["id"], "lang": i.get("lang") or "",
                         "par": _how(i, sp)} for i in hits[:3]]
        p["verifie"] = nows
        n += 1
    return n


def _near(p, incidents, sp):
    """Incidents qui concernent le lieu d'une prévision : même pays si la chaîne est à l'échelle du pays
    (`"echelle": "pays"`, santé), sinon à moins de `rayon_km` (les incidents placés au centre d'un pays sont exclus)."""
    if sp.get("echelle") == "pays":
        return [i for i in incidents if i["pays"] and i["pays"] == (p.get("pays") or "")]
    if p.get("lat") is None:
        return []
    return [i for i in incidents if not i.get("pays_seul") and abs(i["lat"] - p["lat"]) <= sp["rayon_km"] / 111
            and cap_monde._km(p["lat"], p["lon"], i["lat"], i["lon"]) <= sp["rayon_km"]]


def apply_verdicts(ledger, verdicts, now):
    """Verdicts de l'analyste ({id: {verdict, note, date}}) : ils priment sur le verdict automatique."""
    n = 0
    for p in ledger.get("predictions") or []:
        v = (verdicts or {}).get(p.get("id") or "")
        if isinstance(v, dict) and v.get("verdict") in ("confirmee", "non_confirmee"):
            if p.get("issue") != v["verdict"] or not p.get("humain"):
                n += 1
            p["issue"], p["humain"], p["note"] = v["verdict"], True, (v.get("note") or "")[:200]
            p.setdefault("verifie", now.timestamp())
    return n


def misses(ledger, chains_by_code, points_by_chain, incidents, now):
    """Incidents des 10 derniers jours (hors dernières 24 h) qu'aucune prévision de la chaîne ne couvrait."""
    nows = now.timestamp()
    seen = ledger.setdefault("manques", [])
    known = {(m["chain"], m["incident"]) for m in seen}
    preds = ledger.get("predictions") or []
    n, t_start = 0, time.monotonic()
    for code, ch in chains_by_code.items():
        if not ch.get("verification"):
            continue
        if time.monotonic() - t_start > TIME_BUDGET_S:
            break
        sp = _spec(ch)
        pts = points_by_chain.get(code) or []
        cover = [p for p in preds if p["chain"] == code]
        min_sev = int(sp.get("manques_gravite") or MISS_MIN_SEV)
        for i in incidents:
            if not (nows - MISS_LOOKBACK_D * 86400 <= i["t"] <= nows - 86400) or (code, i["id"]) in known or not _matches(i, sp):
                continue
            if i.get("sev", MISS_MIN_SEV) < min_sev:
                continue
            if sp.get("echelle") == "pays":
                near = [q for q in pts if (q.get("pays") or "FR") == i["pays"]]
            elif i.get("pays_seul"):
                continue
            else:
                dlat = sp["rayon_km"] / 111
                near = [q for q in pts if abs(q["lat"] - i["lat"]) <= dlat
                        and cap_monde._km(q["lat"], q["lon"], i["lat"], i["lon"]) <= sp["rayon_km"]]
            if not near:
                continue
            ids = {q["id"] for q in near}
            if any(p["point"] in ids and p["debut"] - 6 * 3600 <= i["t"] <= p["fin"] + sp["marge_h"] * 3600 for p in cover):
                continue
            seen.append({"chain": code, "incident": i["id"], "titre": i["title"], "t": i["t"], "point": near[0]["id"],
                         "pays": i.get("pays") or _country(near[0]),
                         "nom": near[0].get("nom")})
            known.add((code, i["id"]))
            n += 1
    return n


def reliability_lines(stats, per_line=10):
    """Fiabilité de chaque chaîne sur 60 jours, pour le journal de collecte (v0.117) : pré-alertes confirmées / vérifiées,
    incidents manqués, prévisions non vérifiables. Les chaînes sans aucune donnée sont omises ; les plus actives d'abord.
    Sert à lire la fiabilité des chaînes en production (le registre lui-même reste dans la mémoire du robot)."""
    rows = [(c, s) for c, s in stats.items() if s.get("pre") or s.get("manques") or s.get("non_verifiables")]
    rows.sort(key=lambda x: (-(x[1].get("pre") or 0), -(x[1].get("manques") or 0), x[0]))
    out = []
    for i in range(0, len(rows), per_line):
        part = []
        for c, s in rows[i:i + per_line]:
            prec = f" ({round(100 * s['precision'])} %)" if s.get("precision") is not None else ""
            extra = (f", {s['manques']} manqué(s)" if s.get("manques") else "") + \
                    (f", {s['non_verifiables']} non vérifiable(s)" if s.get("non_verifiables") else "") + \
                    (f" dont {s['sans_preuve']} faute de faits de cette famille dans nos sources" if s.get("sans_preuve") else "")
            extra += f", temps constaté {s['meteo_ok']}/{s['meteo_n']}" if s.get("meteo_n") else ""
            part.append(f"{c} {s.get('pre_ok', 0)}/{s.get('pre', 0)}{prec}{extra}")
        out.append(f"  Fiabilité par chaîne (60 j, pré-alertes confirmées/vérifiées) [{i // per_line + 1}] : " + " ; ".join(part))
    return out


# ------------------------------------------------------------------ 4. fiabilité et 5. ajustement
def episodes(preds, gap_h=24):
    """v0.198 : prévisions d'une chaîne regroupées en épisodes (même pays, fenêtres à moins de `gap_h`). Une tempête annoncée sur
    quarante points et constatée sur six est UN épisode confirmé, pas 34 fausses alertes. → (épisodes, confirmés)"""
    n = ok = 0
    by_country = {}
    for p in preds:
        by_country.setdefault(p.get("pays") or "FR", []).append(p)
    for ps in by_country.values():
        end, hit = None, False
        for p in sorted(ps, key=lambda x: x["debut"]):
            if end is None or p["debut"] > end + gap_h * 3600:
                n, ok, end, hit = n + (end is not None), ok + hit, p["fin"], False
            end, hit = max(end, p["fin"]), hit or p["issue"] == "confirmee"
        n, ok = n + 1, ok + hit
    return n, ok


UNPROVEN_PRE, UNPROVEN_EP = 30, 8
METEO_MIN = 0.4


def unproven(s):
    """v0.198 : chaîne que les faits ne confirment jamais (aucune pré-alerte sur 30, ou moins d'un épisode sur dix sur 8) : elle
    reste affichée, plafonnée à « à surveiller », et ne déclenche plus d'e-mail (docs/coordination-anticipation.js). v0.227 : de même si le temps annoncé ne vient pas,
    d'après les relevés des aéroports (moins de 4 épisodes sur 10), et que les faits ne confirment pas la moitié des épisodes."""
    if s.get("meteo_ep", 0) >= UNPROVEN_EP and s["episodes_ok"] * 2 <= s["episodes"] and s["meteo_ep_ok"] / s["meteo_ep"] < METEO_MIN:
        return True
    return bool((s["pre"] >= UNPROVEN_PRE and not s["pre_ok"]) or (s["episodes"] >= UNPROVEN_EP and s["episodes_ok"] / s["episodes"] < 0.1))


def reliability(ledger, now):
    """{code: {verifiees, confirmees, precision, manques, detection, brier, validee}} sur 60 jours."""
    since = now.timestamp() - KEEP_DAYS * 86400
    out, sent, meteo = {}, {}, {}
    for p in ledger.get("predictions") or []:
        if p.get("issue") is None or p["fin"] < since:
            continue
        if p.get("meteo") and p["level"] in ("prealerte", "alerte"):
            meteo.setdefault(p["chain"], []).append(p)
        if p["issue"] != "non_verifiable" and p["level"] in ("prealerte", "alerte"):
            sent.setdefault(p["chain"], []).append(p)
        s = out.setdefault(p["chain"], {"verifiees": 0, "confirmees": 0, "pre": 0, "pre_ok": 0, "brier_sum": 0.0,
                                         "manques": 0, "non_verifiables": 0, "base_sum": 0.0, "base_n": 0})
        if p["issue"] == "non_verifiable":
            s["non_verifiables"] += 1
            s["sans_preuve"] = s.get("sans_preuve", 0) + (p.get("motif") == "famille_absente")
            continue
        ok = p["issue"] == "confirmee"
        w = 2 if p.get("humain") else 1          # un verdict d'analyste compte double
        s["verifiees"] += w
        s["confirmees"] += ok * w
        s["brier_sum"] += (min(1.0, p["score"]) - (1.0 if ok else 0.0)) ** 2
        if p["level"] in ("prealerte", "alerte"):
            s["pre"] += w
            s["pre_ok"] += ok * w
            if p.get("base") is not None:
                s["base_sum"] += p["base"]
                s["base_n"] += 1
    for m in ledger.get("manques") or []:
        if m["t"] >= since:
            out.setdefault(m["chain"], {"verifiees": 0, "confirmees": 0, "pre": 0, "pre_ok": 0, "brier_sum": 0.0,
                                        "manques": 0, "non_verifiables": 0, "base_sum": 0.0, "base_n": 0})["manques"] += 1
    for code, s in out.items():
        s["episodes"], s["episodes_ok"] = episodes(sent.get(code) or [])
        jugees = meteo.get(code) or []   # v0.227 : le temps annoncé est-il venu ? (veille/constat_meteo.py)
        s["meteo_n"], s["meteo_ok"] = len(jugees), sum(1 for p in jugees if p["meteo"] == "constatee")
        s["meteo_ep"], s["meteo_ep_ok"] = episodes([{**p, "issue": "confirmee" if p["meteo"] == "constatee" else "non_confirmee"} for p in jugees])
        s["non_confirmee"] = unproven(s)
        s["precision"] = round(s["pre_ok"] / s["pre"], 2) if s["pre"] else None
        s["detection"] = round(s["pre_ok"] / (s["pre_ok"] + s["manques"]), 2) if (s["pre_ok"] + s["manques"]) else None
        s["brier"] = round(s.pop("brier_sum") / s["verifiees"], 3) if s["verifiees"] else None
        bsum, bn = s.pop("base_sum"), s.pop("base_n")
        base = bsum / bn if bn else None
        s["naive"] = round(base, 2) if base is not None else None
        s["competence"] = (round((s["precision"] - base) / (1 - base), 2)
                           if s["precision"] is not None and base is not None and base < 0.99 else None)
        s["validee"] = bool(s["pre"] >= MIN_N and (s["precision"] or 0) >= 0.6 and (s["competence"] is None or s["competence"] > 0))
    return out


def adjust(learning, stats, now):
    """Ajuste les seuils des chaînes ; renvoie la liste des ajustements faits (texte)."""
    done = []
    for code, s in stats.items():
        L = learning.setdefault(code, {"niveaux": dict(DEFAULT_THR), "historique": []})
        last = _ts(L.get("ajuste_le"))
        if last and now.timestamp() - last < 7 * 86400:
            continue
        if s["pre"] < MIN_N or s["precision"] is None:
            continue
        sign, why = 0, ""
        if s["precision"] < 0.3:
            sign, why = 1, f"précision {round(s['precision'] * 100)} % sur {s['pre']} pré-alertes : trop de fausses alertes"
        elif s["precision"] > 0.7 and (s["detection"] or 1) < 0.5 and s["manques"] >= 3:
            sign, why = -1, f"précision {round(s['precision'] * 100)} % mais {s['manques']} incidents manqués : trop prudente"
        if not sign:
            continue
        old = dict(L["niveaux"])
        new = {k: round(min(BOUNDS[k][1], max(BOUNDS[k][0], v + sign * STEP)), 2) for k, v in old.items()}
        if new == old:
            continue
        L["niveaux"], L["ajuste_le"] = new, now.isoformat()
        L["historique"] = (L.get("historique") or [])[-19:] + [{"date": now.date().isoformat(), "de": old, "a": new, "raison": why}]
        done.append(f"{code} : pré-alerte {old['prealerte']} → {new['prealerte']} ({why})")
    return done


def apply(learning):
    """Fonction à passer aux étapes d'évaluation : injecte les seuils appris dans les chaînes (copie)."""
    def inject(chs):
        out = []
        for c in chs:
            L = (learning or {}).get(c.get("code"))
            out.append({**c, "niveaux": {**DEFAULT_THR, **(c.get("niveaux") or {}), **L["niveaux"]}} if L and L.get("niveaux") else c)
        return out
    return inject


def annotate(results, stats, learning):
    """Ajoute à chaque résultat sa fiabilité mesurée et ses seuils appris (affichés par la page)."""
    for r in results or []:
        s = stats.get(r["code"])
        if s:
            r["fiabilite"] = {k: s[k] for k in ("verifiees", "confirmees", "pre", "pre_ok", "precision", "manques",
                                                 "detection", "brier", "validee", "non_verifiables", "naive", "competence",
                                                 "episodes", "episodes_ok", "non_confirmee", "meteo_n", "meteo_ok")}
        L = (learning or {}).get(r["code"]) or {}
        if L.get("historique"):
            r["apprentissage"] = {"niveaux": L["niveaux"], "dernier": L["historique"][-1]}


def bilan(ledger, stats, names, now, n=12, verdicts=None):
    """Données du bilan de la page : dernières prévisions vérifiées (avec preuve), derniers incidents manqués."""
    since = now.timestamp() - 14 * 86400
    ver = sorted((p for p in ledger.get("predictions") or [] if p.get("issue") in ("confirmee", "non_confirmee")
                  and p.get("verifie", 0) >= since and p["level"] in ("prealerte", "alerte")), key=lambda p: -p["fin"])
    row = lambda p: {"id": p.get("id"), "humain": bool(p.get("humain")), "chaine": p["chain"],
                     "nom_chaine": names.get(p["chain"]), "point": p.get("nom"), "pays": p.get("pays"),
                     "debut": datetime.fromtimestamp(p["debut"], timezone.utc).isoformat(), "niveau": p["level"],
                     "issue": p["issue"], "preuves": p.get("preuves") or []}
    ok = [row(p) for p in ver if p["issue"] == "confirmee"][:n]
    ko = [row(p) for p in ver if p["issue"] == "non_confirmee"][:n]
    ms = sorted((m for m in ledger.get("manques") or [] if m["t"] >= since), key=lambda m: -m["t"])[:n]
    miss = [{"chaine": m["chain"], "nom_chaine": names.get(m["chain"]), "point": m.get("nom"), "titre": m.get("titre"),
             "date": datetime.fromtimestamp(m["t"], timezone.utc).isoformat()} for m in ms]
    tot = {"pre": sum(s["pre"] for s in stats.values()), "pre_ok": sum(s["pre_ok"] for s in stats.values()),
           "manques": sum(s["manques"] for s in stats.values()),
           "non_verifiables": sum(s.get("non_verifiables", 0) for s in stats.values())}
    return {"total": tot, "verdicts": verdicts or {}, "confirmees": ok, "non_confirmees": ko, "manques": miss,
            "chaines": {k: {x: v.get(x) for x in ("pre", "pre_ok", "precision", "manques", "detection", "competence",
                                                   "naive", "validee", "non_verifiables", "meteo_n", "meteo_ok")} for k, v in stats.items()}}


def leads(ledger, names, now, min_n=3):
    """Pistes d'amélioration : une chaîne qui manque au moins `min_n` incidents dans le même pays en 30 jours ne voit
    pas venir ce qui s'y passe (seuil, critère ou variable manquants) ; à examiner, et à corriger par une PR relue."""
    since, grp = now.timestamp() - 30 * 86400, {}
    for m in ledger.get("manques") or []:
        if m["t"] >= since:
            grp.setdefault((m["chain"], m.get("pays") or "?"), []).append(m)
    out = []
    for (code, pays), ms in sorted(grp.items(), key=lambda kv: -len(kv[1])):
        if len(ms) >= min_n:
            out.append({"chaine": code, "nom_chaine": names.get(code), "pays": pays, "manques": len(ms),
                        "exemples": [m.get("titre") for m in ms[:3]],
                        "piste": f"{len(ms)} incidents non anticipés en 30 jours ({pays}) : revoir les seuils ou ajouter "
                                 f"un critère pour ce pays (variable absente, source muette, climat local)."})
    return out[:10]


def weekly(state, b, changes_7d, now, log, deliver=None):
    """Synthèse hebdomadaire (le lundi à partir de 7 h UTC, une fois par semaine ISO). Renvoie True si envoyée."""
    week = now.strftime("%G-W%V")
    if now.weekday() != 0 or now.hour < 7 or state.get("bilan_semaine") == week:
        return False
    t = b["total"]
    blocks = [f"Pré-alertes vérifiées sur 60 jours : {t['pre_ok']}/{t['pre']} confirmées par des incidents réels ; "
              f"{t['manques']} incident(s) non anticipé(s) ; {t['non_verifiables']} prévision(s) non vérifiable(s) "
              f"(pays peu couverts)."]
    best = sorted(((k, v) for k, v in b["chaines"].items() if v.get("pre")), key=lambda kv: -(kv[1].get("precision") or 0))
    if best:
        blocks.append("Par chaîne : " + " ; ".join(
            f"{k} {v['pre_ok']}/{v['pre']}" + (f" (compétence {v['competence']:+.2f})" if v.get("competence") is not None else "")
            for k, v in best[:8]))
    if b["confirmees"]:
        blocks.append("Vu venir : " + " ; ".join(f"{x['point']} ({x['chaine']}) : {x['preuves'][0]['titre']}"
                                                 for x in b["confirmees"][:4] if x["preuves"]))
    if b["manques"]:
        blocks.append("Manqué : " + " ; ".join(f"{x['point']} ({x['chaine']}) : {x['titre']}" for x in b["manques"][:4]))
    if changes_7d:
        blocks.append("Seuils ajustés : " + " ; ".join(changes_7d))
    if b.get("pistes"):
        blocks.append("Pistes : " + " ; ".join(f"{x['chaine']} en {x['pays']} ({x['manques']} manqués)" for x in b["pistes"][:5]))
    if deliver is None:
        from . import notify
        deliver = notify.deliver
    try:
        ok = deliver(f"Angor Intelligence – bilan du foresight, semaine {week}", blocks, {"telegram": True, "email": True}, log)
    except Exception as exc:
        log(f"  Apprentissage : bilan hebdomadaire non envoyé ({type(exc).__name__})")
        ok = False
    state["bilan_semaine"] = week   # une seule tentative par semaine, même sans canal configuré
    return bool(ok)


def migrate(ledger, now):
    """v0.68 : règles de vérification assainies → manques effacés et prévisions automatiques récentes revérifiées.
    Renvoie une phrase pour le journal, ou "" si le registre est déjà à jour."""
    version = int(ledger.get("version") or 0)
    if version >= LEDGER_VERSION:
        return ""
    since, n = now.timestamp() - REVERIFY_DAYS * 86400, 0
    if version >= 68:   # v0.136 : seules les « non confirmées » automatiques récentes sont revérifiées ; manques gardés
        for p in ledger.get("predictions") or []:
            if p.get("issue") == "non_confirmee" and not p.get("humain") and p["fin"] >= since:
                for k in ("issue", "preuves", "verifie", "base", "motif"):
                    p.pop(k, None)
                n += 1
        ledger["version"] = LEDGER_VERSION
        return f"registre mis à jour (v0.136) : {n} prévision(s) non confirmée(s) revérifiée(s) (famille absente de nos sources ?)"
    for p in ledger.get("predictions") or []:
        if p.get("issue") is not None and not p.get("humain") and p["fin"] >= since:
            for k in ("issue", "preuves", "verifie", "base"):
                p.pop(k, None)
            n += 1
    gone = len(ledger.get("manques") or [])
    ledger["manques"], ledger["version"] = [], LEDGER_VERSION
    return f"registre mis à jour (v0.68) : {n} prévision(s) revérifiée(s), {gone} manque(s) recalculé(s)"


def run(results, chains_list, points_by_chain, events, now, log, data_dir, deliver=None, releves=None):
    """Étape complète (jamais d'exception) : registre, vérification, manques, fiabilité, ajustement."""
    try:
        data_dir = Path(data_dir)
        lp, gp = data_dir / "foresight_ledger.json", data_dir / "foresight_learning.json"
        ledger, learning = _load(lp, {}), _load(gp, {})
        by_code = {c["code"]: c for c in chains_list}
        migrated = migrate(ledger, now)
        added = record(ledger, results, now)
        if releves:   # v0.227 : relevés des aéroports près des points annoncés (constat_meteo.update)
            releves(ledger, now, log)
        inc = observed(events)
        n_track = track(ledger, events, now)   # v0.107 : positions successives des cyclones
        n_ver = verify(ledger, by_code, inc + track_incidents(ledger, inc), now)
        constat_meteo.juger(ledger, now)
        verdicts = {k: v for k, v in (_load(VERDICTS, {}) or {}).items() if not k.startswith("_")}
        n_hum = apply_verdicts(ledger, verdicts, now)
        n_miss = misses(ledger, by_code, points_by_chain, inc, now)
        keep = now.timestamp() - (KEEP_DAYS + 10) * 86400
        ledger["predictions"] = [p for p in ledger.get("predictions") or [] if p["fin"] >= keep][-20000:]
        ledger["manques"] = [m for m in ledger.get("manques") or [] if m["t"] >= keep][-5000:]
        stats = reliability(ledger, now)
        changes = adjust(learning, stats, now)
        _save(lp, ledger)
        _save(gp, learning)
        annotate(results, stats, learning)
        names = {c["code"]: (c.get("nom") or {}).get("fr") for c in chains_list}
        b = bilan(ledger, stats, names, now, verdicts=verdicts)
        b["pistes"] = leads(ledger, names, now)
        b["langues"] = languages(ledger, now)
        lg = b["langues"]
        if lg["preuves"]:
            log("  Apprentissage, langues des preuves (14 j) : " + ", ".join(
                f"{x['lang']} {x['preuves']} (dont {x['par_mot']} par un mot)" for x in lg["langues"][:8]))
        week_ago = (now - timedelta(days=7)).date().isoformat()
        last7 = [f"{code} : {h['raison']}" for code, L in learning.items() if isinstance(L, dict)
                 for h in L.get("historique") or [] if h.get("date", "") >= week_ago]
        state = learning.setdefault("_etat", {})
        weekly(state, b, last7, now, log, deliver)
        _save(gp, learning)
        ok = sum(s["pre_ok"] for s in stats.values())
        pre = sum(s["pre"] for s in stats.values())
        log(f"  Apprentissage : {added} prévision(s) nouvelle(s), {n_ver} vérifiée(s), {n_miss} incident(s) manqué(s), "
            + (f"{n_track} position(s) de cyclone ajoutée(s) ({len(ledger.get('traces') or {})} trace(s)), " if n_track else "")
            + f"{n_hum} verdict(s) d'analyste ; " + (f"{migrated} ; " if migrated else "") +
            f"sur 60 jours {ok}/{pre} pré-alertes confirmées par les faits"
            + (" ; ajustements : " + " ; ".join(changes) if changes else ""))
        for line in reliability_lines(stats):   # v0.117 : lisible dans le journal, sans passer par le coffre
            log(line)
        return stats, changes, b
    except Exception as exc:  # ne fait jamais échouer la collecte
        log(f"  Apprentissage : sauté ({type(exc).__name__}: {exc})")
        return {}, [], None


def learned(data_dir):
    return _load(Path(data_dir) / "foresight_learning.json", {})

