"""Rédaction et contrôle indépendant du Radar par l'IA (API Anthropic, outils serveur de recherche et de lecture web).

Une région = un appel de rédaction (consigne config/radar_prompt.md + paquet de la région, veille/radar/pack.py), puis un
appel de contrôle par un second modèle qui n'a pas rédigé (config/radar_verify.md) : il ouvre les sources citées et
corrige ce qu'elles ne disent pas. Les régions sont traitées en parallèle (config/radar.json → ai.parallel).

Garde-fous : clé ANTHROPIC_API_KEY obligatoire (sinon rien n'est rédigé), plafond de dépense par édition
(ai.max_usd_per_edition, suivi des jetons et des recherches facturées), relances de l'API sur 429/5xx (veille/http.py),
reprise des tours mis en pause (stop_reason « pause_turn »), repli sur les anciennes versions des outils si l'API refuse
les nouvelles. Une région en échec devient une lacune de couverture déclarée ; l'édition n'échoue jamais pour une région.
Sources consultées par le modèle : web ouvert ; chaque fait retenu cite son URL datée (annexe de l'édition).
"""
import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor

from .. import http
from ..config import ROOT, redact, secret
from . import checks
from . import options as opt

API = "https://api.anthropic.com/v1/messages"
FALLBACK_TOOLS = {"web_search": "web_search_20250305", "web_fetch": "web_fetch_20250910"}
EXAMPLE = {
    "id": "c1", "d": "S", "place": "Riyadh (King Abdullah Financial District), Saudi Arabia",
    "head": "PIF Tower hit twice in six days; 11 injured on 24 November", "pr": "red", "life": "Updated",
    "adv": "FCDO: against all but essential travel (updated 18 Nov); US Level 3 Reconsider Travel",
    "ev": "Confirmed (Saudi Civil Defense via Reuters)", "date": "Strikes 19 and 24 Nov",
    "changed": "A strike hit the Public Investment Fund tower on 24 November, injuring 11 according to Saudi Civil Defense; "
               "the same tower was hit on 19 November without injuries.",
    "why": "Staff working in or visiting the financial district; anyone relying on King Khalid International Airport.",
    "trav": "Follow Saudi Civil Defense alerts; know the nearest interior shelter at the office and hotel.",
    "desk": "Defer non-essential travel in line with FCDO; confirm each flight the day before departure.",
    "refs": ["1", "2"], "pin": [24.76, 46.64], "impact": 5}


class Budget:
    """Dépense de l'édition (USD), partagée entre les appels parallèles."""

    def __init__(self, cfg):
        self.cfg, self.usd, self.searches, self.lock = cfg, 0.0, 0, threading.Lock()
        self.tokens = {"in": 0, "out": 0}
        self.stop = None          # panne qui touche toutes les régions (crédit épuisé, clé refusée) : inutile d'insister

    def add(self, usage):
        c = self.cfg
        pin, pout = c.get("price_in_per_mtok", 2.0) / 1e6, c.get("price_out_per_mtok", 10.0) / 1e6
        searches = int(((usage.get("server_tool_use") or {}).get("web_search_requests")) or 0)
        cost = (usage.get("input_tokens", 0) * pin + usage.get("cache_creation_input_tokens", 0) * pin * 1.25
                + usage.get("cache_read_input_tokens", 0) * pin * 0.1 + usage.get("output_tokens", 0) * pout
                + searches * c.get("price_per_search_usd", 0.01))
        with self.lock:
            self.usd += cost
            self.searches += searches
            self.tokens["in"] += usage.get("input_tokens", 0) + usage.get("cache_read_input_tokens", 0)
            self.tokens["out"] += usage.get("output_tokens", 0)

    def left(self):
        return self.cfg.get("max_usd_per_edition", 25) - self.usd


def _tools(cfg, searches, fetches):
    tools = []
    if searches:
        tools.append({"type": cfg.get("web_search_tool", FALLBACK_TOOLS["web_search"]), "name": "web_search",
                      "max_uses": searches})
    if fetches:
        tools.append({"type": cfg.get("web_fetch_tool", FALLBACK_TOOLS["web_fetch"]), "name": "web_fetch",
                      "max_uses": fetches, "max_content_tokens": 12000})
    return tools


def call(system, prompt, cfg, budget, model, tools, log=print, post=None, max_turns=6):
    """Un échange complet avec l'API (reprise des pauses comprise). Renvoie le texte de la réponse."""
    post = post or http.post_json
    headers = {"x-api-key": secret("ANTHROPIC_API_KEY") or "", "anthropic-version": "2023-06-01"}
    messages = [{"role": "user", "content": prompt}]
    body = {"model": model, "max_tokens": int(cfg.get("max_tokens", 16000)), "tools": tools, "messages": messages,
            "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]}
    texts = []
    for _ in range(max_turns):
        try:
            r = post(API, body, headers=headers, timeout=900, retries=2)
        except Exception as exc:
            if "400" in str(exc) and not fatal(exc) and any(t["type"] != FALLBACK_TOOLS[t["name"]] for t in body["tools"]):
                log("  Radar : versions récentes des outils refusées, repli sur les versions de base")
                body["tools"] = [{**t, "type": FALLBACK_TOOLS[t["name"]]} for t in body["tools"]]
                continue
            raise
        budget.add(r.get("usage") or {})
        content = r.get("content") or []
        texts += [b.get("text", "") for b in content if b.get("type") == "text"]
        if r.get("stop_reason") != "pause_turn":
            break
        messages.append({"role": "assistant", "content": content})
    return "".join(texts)


def extract(text, tag):
    """Objet JSON entre <tag> et </tag> (ou, à défaut, le dernier objet JSON du texte). None si illisible."""
    m = re.search(rf"<{tag}>(.*?)</{tag}>", text, re.S)
    raw = m.group(1) if m else text[text.find("{"):text.rfind("}") + 1]
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip()).strip()
    try:
        return json.loads(raw)
    except ValueError:
        return None


def system_prompt(pack, today):
    text = (ROOT / "config" / "radar_prompt.md").read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return (text.replace("{{WEEK_START}}", pack["week_start"]).replace("{{WEEK_END}}", pack["week_end"])
            .replace("{{FREEZE}}", pack["freeze"]).replace("{{TODAY}}", today)
            .replace("{{EXAMPLE}}", json.dumps(EXAMPLE, ensure_ascii=False)))


def edition_prompt(pack, reg, today):
    """Consigne de la région, complétée des réglages demandés (thème, zones, langue, format : options.brief)."""
    text = system_prompt(pack, today)
    return text + "\n\n" + opt.brief(pack["options"], reg, pack["days"]) if pack.get("options") else text


def fatal(exc):
    """Panne qui vaut pour toute l'édition : « credit » (crédit épuisé), « key » (clé refusée), sinon None."""
    s = str(exc).lower()
    if "credit balance" in s:
        return "credit"
    return "key" if any(w in s for w in ("401", "authentication_error", "invalid x-api-key")) else None


def compact_advisories(adv):
    """Avis officiels en texte court pour la consigne :
    {ISO: "US whole country 3/4 Reconsider Travel (2026-10-22); France whole country 2/4, up to 4/4 in some areas …"}.
    Le niveau du pays entier et celui des zones sont écrits séparément : la rédaction ne peut plus présenter le niveau
    d'une zone comme celui du pays (défaut relevé sur l'Inde, v0.31)."""
    from .pack import zones

    def one(who, row):
        base, mx = zones(row)
        extra = f", up to {mx}/{row[1]} in some areas" if mx > base else ""
        return f"{who} whole country {base}/{row[1]}{extra}: {row[2]} ({row[3]})"
    return {iso: "; ".join(one(who, row) for who, row in by.items()) for iso, by in (adv or {}).items()}


def region_prompt(reg):
    data = {k: reg[k] for k in ("candidates", "warnings", "advisory_changes", "agenda", "previous", "sources")}
    data["advisories"] = compact_advisories(reg.get("advisories"))
    return (f"Region {reg['code']} – {reg.get('name_en') or reg['name']}.\n\nAngor collection for this region (JSON):\n"
            + json.dumps(data, ensure_ascii=False)
            + "\n\nResearch, verify and write this region's section now. Output the JSON between <edition> tags.")


def gap(reg, why):
    """Section de repli quand la rédaction d'une région a échoué (déclarée comme lacune, jamais masquée)."""
    return {"code": reg["code"], "name": reg["name"], "coverage": "gap",
            "health": "Coverage gap: this region could not be researched for this edition.",
            "security": "Coverage gap: no assessment is offered; check official advisories directly.",
            "cards": [{"id": "c1", "d": "G", "place": reg["name"], "head": "Coverage gap this week", "pr": "gray",
                       "life": "Baseline", "adv": "None", "ev": "Not assessed", "date": "This edition",
                       "changed": "The automated research for this region did not complete, so no development is reported.",
                       "why": "Absence of entries here is not an all-clear.",
                       "trav": "Check the official travel advice of your government before departure.",
                       "desk": "Ask the assistance provider for a manual regional update before approving trips.",
                       "refs": [], "pin": None, "impact": 1}],
            "refs": {}, "watch": [], "closures": [], "ahead": [],
            "log": {"unavailable": [f"Rédaction automatique en échec : {why}"], "review": ["Région entière à relire"]}}


def write_region(reg, pack, cfg, budget, today, log=print, post=None):
    if budget.stop:
        return gap(reg, budget.stop)
    if budget.left() <= 0:
        return gap(reg, "plafond de dépense de l'édition atteint")
    try:
        text = call(edition_prompt(pack, reg, today), region_prompt(reg), cfg, budget, cfg.get("model", "claude-sonnet-5-5"),
                    _tools(cfg, cfg.get("searches_per_region", 12), cfg.get("fetches_per_region", 15)), log, post)
    except Exception as exc:
        budget.stop = budget.stop or fatal(exc)
        return gap(reg, redact(f"{type(exc).__name__}: {exc}")[:160])
    out = extract(text, "edition")
    if not isinstance(out, dict) or not isinstance(out.get("cards"), list):
        return gap(reg, "réponse illisible (JSON attendu entre <edition>)")
    out.update({"code": reg["code"], "name": reg["name"]})
    return out


def verify_region(section, pack, cfg, budget, log=print, post=None):
    """Contrôle indépendant : remplace les champs corrigés, range les remarques dans le journal. Ne supprime aucune fiche."""
    if not cfg.get("verify", True) or section.get("coverage") == "gap" or not section.get("cards") or budget.left() <= 0:
        return section
    system = re.sub(r"<!--.*?-->", "", (ROOT / "config" / "radar_verify.md").read_text(encoding="utf-8"), flags=re.S)
    system = system.replace("{{FREEZE}}", pack["freeze"])
    lang = (pack.get("options") or {}).get("lang", "en")
    if lang != "en":
        system = system.replace("Keep American English", f"The entries are written in {opt.LANG_NAME[lang]}: keep that language, keep the "
                                "first word of \"ev\" and \"life\" in English")
    prompt = json.dumps({"cards": section["cards"], "refs": section.get("refs", {})}, ensure_ascii=False)
    try:
        text = call(system, prompt, cfg, budget, cfg.get("verifier_model", cfg.get("model")),
                    _tools(cfg, 4, cfg.get("fetches_per_check", 20)), log, post)
    except Exception as exc:
        section.setdefault("log", {}).setdefault("unavailable", []).append(redact(f"Contrôle indépendant en échec : {exc}")[:200])
        return section
    out = extract(text, "check") or {}
    fixed = {c.get("id"): c for c in out.get("cards", []) if isinstance(c, dict)}
    for c in section["cards"]:
        new = fixed.get(c.get("id"))
        if new:
            for k in checks.TEXT_FIELDS + ("pr", "ev"):
                if new.get(k):
                    c[k] = new[k]
    review = section.setdefault("log", {}).setdefault("review", [])
    review += [f"[contrôle] {i.get('id')} : {i.get('problem')} → {i.get('action')}" for i in out.get("issues", [])
               if isinstance(i, dict)]
    return section


def write_all(pack, cfg, today, log=print, post=None):
    """Toutes les régions, en parallèle. Renvoie (sections dans l'ordre des régions, budget)."""
    budget = Budget(cfg)
    if not secret("ANTHROPIC_API_KEY") and post is None:
        return [gap(r, "secret ANTHROPIC_API_KEY absent") for r in pack["regions"]], budget

    def one(reg):
        log(f"  Radar : région {reg['code']} {reg['name']}…")
        sec = write_region(reg, pack, cfg, budget, today, log, post)
        return verify_region(sec, pack, cfg, budget, log, post)

    with ThreadPoolExecutor(max_workers=max(1, int(cfg.get("parallel", 4)))) as pool:
        sections = list(pool.map(one, pack["regions"]))
    return sections, budget
