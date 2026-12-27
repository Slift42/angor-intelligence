"""Comptes Bluesky publics (v0.96), lus sans compte ni clé par l'API publique (public.api.bsky.app).

Bluesky est ouvert : la liste des messages d'un compte public se lit librement, gratuitement, sans inscription. On y
suit des médias, des agences et des analystes identifiés. Leurs messages passent ensuite par le même tri que la presse
et Telegram (mots-clés ou IA), avec la mention « réseaux sociaux – non vérifié » sauf pour les comptes de médias de
référence (fiabilité B ou C). On ne garde que l'événement : le texte du message ramené à un titre, le lien et la date ;
jamais le profil ni les abonnés (règle « des événements, pas des personnes »).

Options (config/sources.json) :
  "accounts": [{"handle": "reuters.com", "lang": "en", "label": "Reuters", "reliability": "B", "country": ""}, …]
  "per_run" : comptes lus par collecte (rotation, les "always": true à chaque fois) ; "workers" : lectures parallèles ;
  "max_age_hours", "max_items_per_account", "time_budget_s".
  Un compte introuvable deux fois de suite est mis en sommeil 14 jours (comme Telegram) : les comptes ajoutés sans
  vérification ("candidate": true) sont ainsi confirmés ou écartés par le robot.
"""
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from .. import http
from ..model import excerpt
from .telegram import SLEEP_AFTER, SLEEP_DAYS, pick

KIND = "events"
API = "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed"


def _read(handle, n):
    try:
        r = http.get(API, params={"actor": handle, "limit": n, "filter": "posts_no_replies"}, retries=1, timeout=20,
                     robots=True)
        return handle, r.json(), None
    except Exception as exc:
        if getattr(getattr(exc, "response", None), "status_code", None) == 400:   # « Profile not found »
            return handle, None, "absent"
        return handle, None, exc


def posts(doc, handle):
    """[(url, texte, date iso)] des messages propres au compte (les partages d'autrui sont ignorés)."""
    out = []
    for item in (doc or {}).get("feed") or []:
        if item.get("reason"):          # repost : le message n'est pas de ce compte
            continue
        p = item.get("post") or {}
        rec, uri = p.get("record") or {}, p.get("uri") or ""
        text, when = (rec.get("text") or "").strip(), rec.get("createdAt") or p.get("indexedAt")
        if not text or not when or "/app.bsky.feed.post/" not in uri:
            continue
        out.append((f"https://bsky.app/profile/{handle}/post/{uri.rsplit('/', 1)[-1]}", " ".join(text.split()), when))
    return out


def fetch(cfg, ctx):
    max_age = timedelta(hours=int(cfg.get("max_age_hours", 48)))
    per = int(cfg.get("max_items_per_account", 20))
    budget = float(cfg.get("time_budget_s", 60))
    mem = ctx.state.setdefault("bluesky", {}) if isinstance(getattr(ctx, "state", None), dict) else {}
    mem.setdefault("sleep", {})
    mem.setdefault("empty", {})
    accounts = [{**a, "name": a["handle"].lstrip("@")} for a in cfg.get("accounts", [])]
    chosen = pick(accounts, mem, ctx.now, int(cfg.get("per_run", 10 ** 6)))
    by = {a["name"]: a for a in chosen}
    ok, fails, t0, nows, results = 0, 0, time.time(), ctx.now.timestamp(), []
    with ThreadPoolExecutor(max_workers=max(1, int(cfg.get("workers", 4)))) as pool:
        futures = [pool.submit(_read, h, per) for h in by]
        for i, fut in enumerate(futures):
            left = budget - (time.time() - t0)
            if left <= 0:
                ctx.log(f"  Bluesky : temps écoulé, {len(futures) - i} compte(s) reporté(s)")
                for f in futures[i:]:
                    f.cancel()
                break
            try:
                results.append(fut.result(timeout=left))
            except Exception:
                continue
    asleep = []
    for handle, doc, err in results:
        key = handle.lower()
        if err == "absent":
            mem["empty"][key] = int(mem["empty"].get(key, 0)) + 1
            if mem["empty"][key] >= SLEEP_AFTER:
                mem["sleep"][key], mem["empty"][key] = nows + SLEEP_DAYS * 86400, 0
                asleep.append(handle)
            continue
        if err is not None:
            fails += 1
            ctx.log(f"  Bluesky {handle} : {type(err).__name__}")
            continue
        mem["empty"].pop(key, None)
        ok += 1
        a = by[handle]
        rel = (a.get("reliability") or "").upper()
        for url, text, when in posts(doc, handle)[:per]:
            try:
                date = datetime.fromisoformat(when.replace("Z", "+00:00"))
            except ValueError:
                continue
            if len(text) < 25 or ctx.now - date > max_age:
                continue
            title = text if len(text) <= 180 else text[:177].rsplit(" ", 1)[0] + "…"
            ctx.press.append({"title": title, "url": url, "outlet": f"Bluesky · {a.get('label') or handle}",
                              "site": "bsky.app/" + key, "date": date, "country_hint": a.get("country") or None,
                              "lang": a.get("lang", ""), "feed": "Bluesky", "snippet": excerpt(text) if len(text) > 180 else "",
                              "social": rel not in ("A", "B", "C")})
    if asleep:
        ctx.log(f"  Bluesky : {len(asleep)} compte(s) introuvable(s) mis en sommeil {SLEEP_DAYS} jours : {', '.join(asleep[:12])}")
    ctx.log(f"  Bluesky : {ok}/{len(chosen)} compte(s) lus ce passage ({len(accounts)} au catalogue)")
    if not ok and chosen and fails >= min(5, len(chosen)):
        raise RuntimeError("API publique de Bluesky injoignable")
    return []
