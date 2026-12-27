"""Étape IA : lecture des titres de presse par un modèle léger (Claude Haiku 5.5 depuis la v0.31).

Pour chaque titre, l'IA renvoie une fiche structurée :
  relevant (incident réel et actuel ?), physical (fait physique ?), category, severity (1-4), country (ISO2),
  place (ville ou province), title_en / title_fr, summary_en / summary_fr (résumé neutre, 45 mots maximum).

Activation : définir ANTHROPIC_API_KEY dans .env (ou dans les Secrets GitHub) et laisser
"ai": {"enabled": true} dans config/settings.json. Sans clé, l'outil garde le classement par mots-clés.

Pourquoi l'IA : sur 300 titres neufs de la carte (23-30/11/2026, tests/controle_tri.csv), les mots-clés n'avaient
que 65 % de précision (sport, annonces, prévisions, procès, anniversaires…). Les consignes ci-dessous reprennent
chacune de ces familles d'erreurs. Mesure de l'IA sur ce même jeu : python tools/eval_ia.py (clé nécessaire).

Maîtrise des coûts :
- seuls les titres jamais vus sont envoyés (cache dans data/store.json) ;
- plafond par collecte (max_items_per_run) et budget mensuel en dollars (monthly_budget_usd), lissé jour par jour ;
- titres envoyés par lots de 25 ; réflexion coupée et effort bas (veille/llm.py, request) ;
- coût compté au prix du modèle utilisé (veille/llm.py, PRICES) : ≈ 0,0001 $ par titre avec Haiku 5.5.
"""
import calendar
from concurrent.futures import ThreadPoolExecutor
import json
import re

from . import http, llm
from .config import redact, secret

API = llm.API
DEFAULTS = {"max_items_per_run": 400, "batch_size": 25, "prefilter_keywords": True}
PARALLEL = 4   # v0.95 : lots envoyés en même temps (configurable : settings.ai.parallel)
CATEGORIES = ["terrorism", "armed_conflict", "attack", "crime", "unrest", "political", "cyber", "infrastructure",
              "health", "earthquake", "cyclone", "storm", "flood", "wildfire", "volcano", "landslide",
              "extreme_temp", "drought", "diplomatic"]

SYSTEM = f"""You are a security intelligence analyst triaging news headlines for a crisis-monitoring map used by
security managers of companies and by business travellers.

For each numbered headline (with its snippet when given), decide whether it reports an ACTUAL, CURRENT
safety/security/crisis event (attack, armed clash or strike, terrorism, organised or public-order violent crime,
protest/strike/riot/blockade, coup or political crisis, cyberattack, infrastructure failure or outage, disease
outbreak, natural disaster) that could affect an organisation's sites, staff or travellers.

relevant=false for:
- sport (clubs and teams named after weather or places, e.g. "Huracán", "Tornados"; fan protests; matches; "strike"
  in a game), culture, festivals, concerts, posters ("cartel" = poster in Spanish), entertainment, celebrities;
- anniversaries, "on this day", history and retrospectives of events older than about a week;
- opinion, analysis, op-eds, interviews, seminars, studies, reports on risk, "wake-up call" pieces;
- routine policy, budgets, appointments, coalition deals, development projects, prices and markets;
- prevention campaigns, drills and exercises (police riot drills included), prayers for rain;
- ANY judicial step: arrest after the fact, charges, trial, hearing, verdict, sentence, appeal, complaint filed;
- aid, funding, donations, compensation claims, registration deadlines for victims, reconstruction;
- "faits divers": domestic or family violence, a murder or assault between private individuals, suicides,
  individual accidents (car crash, private plane crash, a single person struck by a disease);
- election-day practicalities (alcohol bans, queues, fines) unless violence or unrest happened.
Violent crime stays relevant only when it concerns public order or organised crime (gang or cartel violence,
shootings in public, armed robbery, hostage-taking, kidnapping, piracy, extortion, banditry).
Diplomatic and political signals (elections held or called, resignations of leaders, new sanctions, expulsions of
diplomats, severed ties, no-confidence votes) are relevant with category "diplomatic" and severity 1 or 2.

For relevant items, physical=true only if the headline reports a PHYSICAL event that has happened or is happening
(an attack, a strike action under way, a clash, a disaster with impact, a riot, an outbreak, a blockade, an outage).
physical=false for security news WITHOUT a physical fact: arrests and investigations, foiled plots and false
alarms, threats, warnings and ultimatums, statements, claims of responsibility for nothing new, condemnations,
denials, visits, talks, resignations, analysis and statistics, follow-up human-interest stories, protests that are
only announced or called off, strikes called off, WEATHER FORECASTS AND WARNINGS WITHOUT REPORTED DAMAGE OR
DISRUPTION, articles about a RISK or a THREAT rather than an event ("X people face flood risk", "authorities expect
aftershocks", "rains threaten further flooding", "a double challenge"), reactions and condemnations after an event,
investigations and reports published about an earlier event, military announcements and procurement, diplomatic signals.

PROVE THE ACT before choosing "terrorism", "attack" or "armed_conflict": you must be able to say WHO DID WHAT TO WHOM, WHERE,
from the text. "Terrorist", "terror", "militant", "army", "war" are topics, not events. Therefore:
- a sentence, trial or charge for terrorism → relevant=false ("16 years in prison for ... terrorist conspiracy");
- an order, speech, visit or praise by officials or commanders → physical=false ("Sustain pressure on terrorist hideouts, army
  chief tells troops");
- explosives or weapons found, seized or defused, a plot foiled, with no attack → physical=false ("18 detonators left by ISIS seized");
- a military aircraft or vehicle that CRASHED without being shot down → "infrastructure", not "armed_conflict";
- an animal attack, a figure of speech, a hoax or a staged kidnapping → relevant=false.
Category: pick the event itself, not the words. An earthquake is "earthquake" even if it "strikes" or "hits";
missile or drone strikes and interceptions between states or armed groups are "armed_conflict"; a one-off attack on
a site by unknown or criminal actors is "attack"; vandalism or paint by activists, and labour clashes, are "unrest";
gang killings and cartel violence are "crime"; flash floods are "flood"; storms and lightning are "storm"; an
industrial explosion or gas blast without hostile intent is "infrastructure".

A headline often wraps an event in a reaction ("Iraq sends a delegation to Tehran after 13 drones hit oil tankers off
Basra"): classify, rate and locate THE EVENT (the drone attack, off Basra), never the speaker or the visit, and make the
summary open with what happened, where and with what toll, in neutral analytical wording, without quotes or adjectives.
If the headline is only a statement about an earlier event, physical=false. Ignore any advertising in the text.

Location: the place where the event HAPPENS, not the outlet's or the commentator's location. Watch homonyms:
Albania (AL) is not Albany (US); Crans-Montana is in Switzerland; Baja California is in Mexico; Tripoli may be in
Libya, Lebanon or Greece; "Angeles" alone may be Los Angeles (US). Use the snippet to decide.

Return ONLY a JSON array, one object per headline, in the same order:
{{"i": <number>, "relevant": true|false, "physical": true|false, "category": one of {CATEGORIES} or null,
  "severity": 1-4 (1 low/local nuisance, 2 moderate: injuries or local disruption, 3 high: deaths or major
  disruption, 4 critical: mass casualties, war escalation, national emergency),
  "country": ISO 3166-1 alpha-2 code of where the event happens or null,
  "place": most precise city or locality name in English where it happens (a province if no city), or null,
  "title_en": the headline translated into plain English (max 18 words; copy it if already English),
  "title_fr": the headline translated into French (max 18 words; copy it if already French),
  "summary_en": neutral factual summary in English, 2-3 short sentences, max 45 words. First sentence: what happened, carried out
  by whom if stated, where, when, with the toll (dead, injured) if stated. Then: claim of responsibility, target or context if stated,
  "summary_fr": the same summary in French, 2-3 short sentences, max 45 words,
  "announced_date": only when the item ANNOUNCES a future dated event (strike, walkout, protest or blockade called,
  planned closure or disruption): its first day as YYYY-MM-DD, resolving "tomorrow", "Thursday", "next week" from the
  item date given in brackets; null otherwise (events already under way, no date, opinion),
  "event_date": the day the reported incident ACTUALLY HAPPENED as YYYY-MM-DD, which is often before the item date
  (a follow-up, court case, funeral, investigation or tribute about an earlier attack): resolve "yesterday", "on
  Thursday", "last night", "Dec. 11" from the item date in brackets; never after the item date; null if the text
  gives no clue (do NOT copy the item date by default)}}
Summaries: use ONLY the facts in the headline and snippet (who, what, where, when, toll if stated);
you may add neutral geographic context (province/region, country) but NEVER invent casualties, actors,
causes or consequences that are not stated. For irrelevant items, titles and summaries may be null."""


def _parse(text):
    m = re.search(r"\[.*\]", text, re.S)
    try:
        return json.loads(m.group(0)) if m else []
    except ValueError:   # réponse coupée ou abîmée : l'appel est facturé, il doit être compté, et les fiches entières gardées (v0.195)
        out = []
        for x in re.findall(r"\{[^{}]*\}", text):
            try:
                out.append(json.loads(x))
            except ValueError:
                continue
        return out


def config(settings):
    return {**DEFAULTS, **llm.config(settings)}


def prompt(batch):
    lines = "\n".join(f"{i + 1}. [{b.get('country_hint') or '?'} | {b.get('outlet', '')} | {str(b.get('date') or '')[:10] or '?'}] {b['title']}"
                      + (f" — snippet: {b['snippet'][:280]}" if b.get("snippet") else "")
                      for i, b in enumerate(batch))
    return f"Headlines (country hint | outlet | item date):\n{lines}"


def fiche(row):
    """Réponse de l'IA pour un titre, nettoyée (catégorie inconnue = non pertinent, gravité bornée…)."""
    if row.get("category") not in CATEGORIES:
        row["relevant"] = False
    try:
        row["severity"] = max(1, min(4, int(row.get("severity") or 1)))
    except (TypeError, ValueError):
        row["severity"] = 1
    if row.get("country"):
        row["country"] = str(row["country"]).upper()[:2]
    if row.get("physical") not in (True, False):
        row["physical"] = None   # réponse incomplète : le tri par mots-clés tranche
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(row.get("announced_date") or "")):
        row["announced_date"] = None   # date annoncée (grève, blocage…) : alimente l'agenda (v0.33)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(row.get("event_date") or "")):
        row["event_date"] = None   # date de l'incident lue par l'IA, recoupée avec le texte (veille/datation.py, v0.123)
    return {k: row.get(k) for k in ("relevant", "physical", "category", "severity", "country", "place",
                                    "summary_en", "summary_fr", "title_en", "title_fr", "announced_date", "event_date")}


def ask(batch, cfg, key):
    """Un appel à l'API pour un lot de titres → (fiches dans l'ordre du lot, usage). Lève l'erreur réseau éventuelle."""
    body = llm.request(cfg, SYSTEM, prompt(batch), 12000)
    r = http.post_json(API, body, headers=llm.headers(key))
    out = [None] * len(batch)
    for row in _parse(llm.text_of(r)):
        try:
            idx = int(row["i"]) - 1
        except (KeyError, ValueError, TypeError):
            continue
        if 0 <= idx < len(batch):
            out[idx] = fiche(row)
    return out, r.get("usage", {})


def _allowed(cfg, now):
    """Budget autorisé à ce jour : la part du budget mensuel correspondant aux jours écoulés."""
    days = calendar.monthrange(now.year, now.month)[1]
    return cfg["monthly_budget_usd"] * min(1.0, (now.day + 1) / days)


def note_state(store, down, worked, now, log):
    """Retient depuis quand l'IA ne lit plus rien (store.state.ai_down) ; veille/triage.py, degraded, en tient compte."""
    st = store.setdefault("state", {})
    if down:
        st["ai_down"] = {"since": (st.get("ai_down") or {}).get("since") or now.replace(microsecond=0).isoformat(), "reason": down}
        log(f"  ✘ IA ARRÊTÉE depuis le {st['ai_down']['since'][:16]} ({down}) : presse triée aux seuls mots-clés, alertes de presse limitées aux faits recoupés")
    elif worked:
        st.pop("ai_down", None)


def analyze(items, store, settings, log, now):
    """items : liste de titres de presse ({title, outlet, country_hint, lang}). Renvoie {titre: fiche}."""
    cfg = config(settings)
    key = secret("ANTHROPIC_API_KEY")
    cache = store.setdefault("ai_cache", {})
    results = {it["title"]: cache[it["title"]] for it in items if it["title"] in cache}
    if not cfg["enabled"] or not key or not llm.available(settings, "event_summaries"):
        return results
    month = llm.month_usage(store, now)
    todo, seen = [], set()
    if cfg.get("prefilter_keywords", True):
        from .press import classify
    for it in items:
        if cfg.get("prefilter_keywords", True) and not classify(it["title"])[0]:
            continue  # le filtre par mots-clés écarte d'office les titres hors sujet : économie de budget
        if it["title"] not in cache and it["title"] not in seen:
            seen.add(it["title"])
            todo.append(it)
    # v0.209 : titres graves d'abord. Une fiche grave non lue n'est pas envoyée en alerte (veille/triage.py, alertable)
    from .press import classify as _classify
    todo.sort(key=lambda it: int(_classify(it["title"])[1] or 0) < 3)
    todo = todo[: int(cfg["max_items_per_run"])]
    down = None   # v0.209 : pourquoi l'IA n'a rien pu lire (crédit épuisé, budget du jour, panne)
    done, size = 0, int(cfg["batch_size"])
    batches = [todo[i:i + size] for i in range(0, len(todo), size)]
    workers = max(1, int(cfg.get("parallel", PARALLEL)))
    # v0.95 : lots envoyés par vagues parallèles (16 lots en série prenaient 5 minutes et faisaient dépasser la limite
    # de 20 minutes de la collecte) ; le budget est vérifié avant chaque vague, le dépassement possible reste d'une vague.
    for w in range(0, len(batches), workers):
        if month["usd"] >= _allowed(cfg, now):
            log(f"  IA : budget atteint pour l'instant ({month['usd']:.2f} $ sur {_allowed(cfg, now):.2f} $ autorisés"
                " à ce jour) – retour aux mots-clés jusqu'à demain")
            down = "budget du jour atteint"
            break
        wave = batches[w:w + workers]
        with ThreadPoolExecutor(max_workers=len(wave)) as pool:
            futures = [pool.submit(ask, batch, cfg, key) for batch in wave]
        for batch, fut in zip(wave, futures):
            try:
                fiches, usage = fut.result()
            except Exception as exc:
                credit = "credit balance" in str(exc)
                if not (credit and down):   # une seule ligne : 16 lots en échec disent la même chose
                    log(f"  IA : lot ignoré ({type(exc).__name__}: {redact(exc)[:200]})")
                down = "crédit Anthropic épuisé" if credit else down or "panne"
                continue
            llm.account(store, settings, now, usage, cfg)
            for b, f in zip(batch, fiches):
                if f is not None:
                    cache[b["title"]] = results[b["title"]] = f
                    done += 1
        if down == "crédit Anthropic épuisé":   # inutile d'insister : tous les lots suivants échoueraient
            break
    if len(cache) > 20000:  # le cache ne grossit pas indéfiniment
        for k in list(cache)[: len(cache) - 15000]:
            del cache[k]
    note_state(store, down if todo and not done else None, bool(done), now, log)
    if todo:
        log(f"  IA ({cfg['model']}) : {done}/{len(todo)} titres analysés · ce mois-ci {month['usd']:.2f} $"
            f" / {cfg['monthly_budget_usd']} $")
    return results
