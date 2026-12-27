"""Mécanique commune aux comptes publics suivis en nombre (v0.97) : Mastodon, YouTube.

- rotation : `per_run` comptes par collecte, ceux marqués `always` à chaque fois (même règle que Telegram, `pick`) ;
- lectures parallèles (`workers`) dans un budget de temps (`time_budget_s`) ;
- mise en sommeil automatique : un compte introuvable deux fois de suite dort 14 jours, puis est réessayé ; les comptes
  ajoutés sans vérification (`candidate`) sont ainsi confirmés ou écartés par le robot lui-même ;
- chaque message devient un titre de presse (`ctx.press`), trié comme la presse ; « réseaux sociaux – non vérifié » sauf
  pour les comptes cotés A, B ou C. On garde l'événement (texte ramené à un titre, lien, date), jamais le profil.

`read(account)` renvoie une liste de (url, texte, datetime) ou lève `Absent` (compte introuvable).
"""
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from ..model import excerpt
from .telegram import SLEEP_AFTER, SLEEP_DAYS, pick


class Absent(Exception):
    """Compte, chaîne ou flux introuvable (nom erroné, supprimé, privé)."""


def title_of(text):
    text = " ".join(str(text or "").split())
    return text if len(text) <= 180 else text[:177].rsplit(" ", 1)[0] + "…"


def collect(cfg, ctx, kind, label, accounts, read):
    """Lit les comptes, alimente ctx.press ; renvoie le nombre de comptes lus avec succès."""
    max_age = timedelta(hours=int(cfg.get("max_age_hours", 48)))
    per = int(cfg.get("max_items_per_account", 15))
    budget = float(cfg.get("time_budget_s", 60))
    mem = ctx.state.setdefault(kind, {}) if isinstance(getattr(ctx, "state", None), dict) else {}
    mem.setdefault("sleep", {})
    mem.setdefault("empty", {})
    chosen = pick(accounts, mem, ctx.now, int(cfg.get("per_run", 10 ** 6)))
    by = {a["name"]: a for a in chosen}
    ok, fails, t0, nows, done = 0, 0, time.time(), ctx.now.timestamp(), []

    def one(name):
        try:
            return name, read(by[name]), None
        except Exception as exc:
            return name, None, exc

    with ThreadPoolExecutor(max_workers=max(1, int(cfg.get("workers", 4)))) as pool:
        futures = [pool.submit(one, n) for n in by]
        for i, fut in enumerate(futures):
            left = budget - (time.time() - t0)
            if left <= 0:
                ctx.log(f"  {label} : temps écoulé, {len(futures) - i} compte(s) reporté(s)")
                for f in futures[i:]:
                    f.cancel()
                break
            try:
                done.append(fut.result(timeout=left))
            except Exception:
                continue
    asleep = []
    for name, posts, err in done:
        key = name.lower()
        if isinstance(err, Absent):
            mem["empty"][key] = int(mem["empty"].get(key, 0)) + 1
            if mem["empty"][key] >= SLEEP_AFTER:
                mem["sleep"][key], mem["empty"][key] = nows + SLEEP_DAYS * 86400, 0
                asleep.append(name)
            continue
        if err is not None:
            fails += 1
            ctx.log(f"  {label} {name} : {type(err).__name__}")
            continue
        mem["empty"].pop(key, None)
        ok += 1
        a = by[name]
        rel = (a.get("reliability") or "").upper()
        for url, text, date in (posts or [])[:per]:
            if not text or len(text) < 25 or date is None or ctx.now - date > max_age:
                continue
            ctx.press.append({"title": title_of(text), "url": url, "outlet": f"{label} · {a.get('label') or name}",
                              "site": f"{kind}/{key}", "date": date, "country_hint": a.get("country") or None,
                              "lang": a.get("lang", ""), "feed": label, "snippet": excerpt(text) if len(text) > 180 else "",
                              "social": rel not in ("A", "B", "C")})
    if asleep:
        ctx.log(f"  {label} : {len(asleep)} compte(s) introuvable(s) mis en sommeil {SLEEP_DAYS} jours : {', '.join(asleep[:12])}")
    for k in [k for k, t in mem["sleep"].items() if t <= nows - 30 * 86400]:
        del mem["sleep"][k]
    ctx.log(f"  {label} : {ok}/{len(chosen)} compte(s) lus ce passage ({len(accounts)} au catalogue)")
    if not ok and chosen and fails >= min(5, len(chosen)):
        raise RuntimeError(f"{label} injoignable")
    return ok
