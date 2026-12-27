"""Canaux Telegram publics (aperçu web t.me/s/<canal>, sans compte ni clé).

Dans beaucoup de zones de conflit (Russie, Ukraine, Soudan, Sahel, Moyen-Orient), l'information circule
d'abord sur Telegram. Seuls les canaux PUBLICS sont lus, via la page d'aperçu que Telegram publie pour
tout le monde. Les messages passent ensuite par le même tri que la presse (mots-clés 12 langues ou IA)
et sont marqués « réseaux sociaux – non vérifié », confiance faible.

Options (config/sources.json) :
  "channels": [{"name": "meduzalive", "country": "RU", "lang": "ru", "label": "Meduza", "reliability": "B"}, …]
  "max_age_hours": 48, "max_items_per_channel": 20, "time_budget_s": 90
  - country : pays par défaut du canal (vide pour un canal international : le lieu vient du texte) ;
  - reliability : lettre de l'Amirauté du canal (A-F). Canal officiel d'un média de référence : B (il n'est alors
    plus traité comme « réseaux sociaux ») ; relais non officiel d'un média : C ; agrégateur ou compte OSINT : laisser
    vide (E par défaut) ou D. Canal officiel d'une autorité publique (agence de santé, protection civile) : A ;
  - keep / drop (v0.63) : expressions régulières par canal. Avec `keep`, seul un message qui la contient est gardé ;
    un message qui contient `drop` est écarté avant tout tri. Pour les canaux d'autorités qui mêlent bulletins de
    situation et messages de prévention (« Symptoms of cholera include… ») : sans ce filtre, la prévention deviendrait
    un faux incident « santé ».
⚠ Choisir des canaux de médias ou d'ONG identifiés. Un canal de belligérant = propagande : à ne suivre
   qu'en connaissance de cause (et à signaler comme tel dans "label").

v0.96 – catalogue élargi (plus de 150 canaux) :
  - rotation : "per_run" canaux lus par collecte (les canaux "always": true à chaque fois, les autres à tour de rôle,
    mémoire ctx.state["telegram"]) ; lecture en parallèle ("workers", 4 par défaut) ;
  - mise en sommeil automatique : un canal sans aperçu public (nom erroné, canal fermé ou privé) deux fois de suite
    est mis en sommeil 14 jours, puis réessayé ; les canaux ajoutés sans vérification portent "candidate": true et
    sont ainsi confirmés ou écartés par le robot lui-même ; la liste des canaux en sommeil est écrite dans le journal.
"""
import html
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from .. import http
from ..model import excerpt

KIND = "events"
URL = "https://t.me/s/{name}"
POST_RE = re.compile(r'data-post="([^"]+)"')
TEXT_RE = re.compile(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', re.S)
TIME_RE = re.compile(r'<time[^>]*datetime="([^"]+)"')


def messages(page):
    """[(post, texte html, date iso)] – un bloc par message."""
    out = []
    for block in page.split('class="tgme_widget_message_wrap')[1:]:
        p, b, w = POST_RE.search(block), TEXT_RE.search(block), TIME_RE.search(block)
        if p and w:
            out.append((p.group(1), b.group(1) if b else "", w.group(1)))
    return out
TAG_RE = re.compile(r"<[^>]+>")


def _clean(fragment):
    text = re.sub(r"<br\s*/?>", " ", fragment or "")
    return re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", text))).strip()


SLEEP_DAYS, SLEEP_AFTER = 14, 2


def pick(channels, mem, now, per_run):
    """Canaux à lire ce passage : ceux marqués "always", puis les autres à tour de rôle ; jamais ceux en sommeil."""
    nows = now.timestamp()
    awake = [c for c in channels if (mem.get("sleep", {}).get(c["name"].lstrip("@").lower()) or 0) <= nows]
    first = [c for c in awake if c.get("always")]
    rest = [c for c in awake if not c.get("always")]
    room = max(0, per_run - len(first))
    if not rest or room >= len(rest):
        return first + rest
    start = int(mem.get("cursor", 0)) % len(rest)
    chosen = (rest[start:] + rest[:start])[:room]
    mem["cursor"] = (start + room) % len(rest)
    return first + chosen


def _read(name):
    try:
        return name, http.get(URL.format(name=name), retries=1, timeout=20, robots=True).text, None
    except Exception as exc:
        return name, None, exc


def fetch(cfg, ctx):
    max_age = timedelta(hours=int(cfg.get("max_age_hours", 48)))
    per = int(cfg.get("max_items_per_channel", 20))
    budget = float(cfg.get("time_budget_s", 90))
    mem = ctx.state.setdefault("telegram", {}) if isinstance(getattr(ctx, "state", None), dict) else {}
    mem.setdefault("sleep", {})
    mem.setdefault("empty", {})
    chans = pick(cfg.get("channels", []), mem, ctx.now, int(cfg.get("per_run", 10 ** 6)))
    workers = max(1, int(cfg.get("workers", 4)))
    ok, fails, t0, nows = 0, 0, time.time(), ctx.now.timestamp()
    by_name = {ch["name"].lstrip("@"): ch for ch in chans}
    pages = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = []
        for i, name in enumerate(by_name):
            futures.append(pool.submit(_read, name))
            if i % workers == workers - 1:
                time.sleep(0.3)   # lecture espacée : quelques pages publiques par seconde, pas davantage
        for i, fut in enumerate(futures):
            left = budget - (time.time() - t0)
            if left <= 0:
                ctx.log(f"  Telegram : temps écoulé, {len(futures) - i} canal(aux) reporté(s) à la prochaine collecte")
                for f in futures[i:]:
                    f.cancel()
                break
            try:
                pages.append(fut.result(timeout=left))
            except Exception:   # délai dépassé : le canal attendra
                continue
    asleep = []
    for name, page, exc in pages:
        key = name.lower()
        if exc is not None:
            ctx.log(f"  Telegram @{name} : {type(exc).__name__}")
            fails += 1
            continue
        if "tgme_widget_message" not in page:   # pas d'aperçu public : nom erroné, canal fermé ou privé
            mem["empty"][key] = int(mem["empty"].get(key, 0)) + 1
            if mem["empty"][key] >= SLEEP_AFTER:
                mem["sleep"][key] = nows + SLEEP_DAYS * 86400
                mem["empty"][key] = 0
                asleep.append("@" + name)
            continue
        mem["empty"].pop(key, None)
        ok += 1
        ch = by_name[name]
        rel = (ch.get("reliability") or "").upper()
        social = rel not in ("A", "B", "C")
        keep = re.compile(ch["keep"], re.I) if ch.get("keep") else None
        drop = re.compile(ch["drop"], re.I) if ch.get("drop") else None
        for post, body, when in messages(page)[-per:]:
            text = _clean(body)
            if len(text) < 25 or (keep and not keep.search(text)) or (drop and drop.search(text)):
                continue
            try:
                date = datetime.fromisoformat(when.replace("Z", "+00:00"))
            except ValueError:
                continue
            if ctx.now - date > max_age:
                continue
            title = text if len(text) <= 180 else text[:177].rsplit(" ", 1)[0] + "…"
            ctx.press.append({"title": title, "url": f"https://t.me/{post}", "outlet": f"Telegram · {ch.get('label') or '@' + name}",
                              "site": "t.me/" + name.lower(), "date": date, "country_hint": ch.get("country") or None,
                              "lang": ch.get("lang", ""), "feed": "Telegram", "snippet": excerpt(text) if len(text) > 180 else "",
                              "social": social})
    if asleep:
        ctx.log(f"  Telegram : {len(asleep)} canal(aux) sans aperçu public mis en sommeil {SLEEP_DAYS} jours : {', '.join(asleep[:12])}")
    for k in [k for k, t in mem["sleep"].items() if t <= nows - 30 * 86400]:
        del mem["sleep"][k]
    sleeping = sum(1 for t in mem["sleep"].values() if t > nows)
    ctx.log(f"  Telegram : {ok}/{len(chans)} canal(aux) lus ce passage ({len(cfg.get('channels', []))} au catalogue, "
            f"{sleeping} en sommeil)")
    if not ok and chans and fails >= min(5, len(chans)):
        raise RuntimeError("aucun canal Telegram joignable")
    return []
