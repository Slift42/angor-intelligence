"""Bilan mensuel par plateau (v0.177) : un e-mail au début de chaque mois, si l'organisation l'a coché (settings.monthly_review).

Chaque liste reçoit ce qu'Angor lui a envoyé le mois précédent et ce qu'elle en a dit : pré-alertes et alertes événements,
taux de réponse, « utile / déjà su / pas pertinent », note moyenne, événements constatés après coup, risques les plus
fréquents, comparaison avec le mois d'avant, et des réglages à revoir, tirés de règles simples (jamais appliqués seuls).
Aucune donnée personnelle : des comptes de signaux et de retours. Un seul envoi par mois (settings.monthly_done).
"""
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
from urllib.parse import quote

try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:  # pragma: no cover - base des fuseaux absente
    PARIS = timezone.utc

EVENTS = "Alerte Angor"
MONTHS = {"fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(),
          "en": "January February March April May June July August September October November December".split()}
TXT = {
    "fr": {"subject": "[Angor] Bilan {m} · {desk}", "title": "Bilan {m} {y}", "lead": "Ce qu'Angor a envoyé à « {desk} », et ce que vous en avez dit.",
           "pre": "pré-alertes", "evt": "alertes événements", "rate": "taux de réponse", "useful": "utiles, on a agi", "known": "déjà connues", "irr": "non pertinentes",
           "grade": "note moyenne sur 10", "facts": "pré-alertes suivies d'un événement constaté", "was": "{t} alerte(s) envoyée(s), contre {n} le mois d'avant.", "top": "Risques les plus fréquents",
           "adv": "À revoir", "none": "Aucune alerte envoyée ce mois-ci.", "ok": "Rien à signaler : gardez ces réglages.",
           "a_silent": "Aucune alerte en un mois : vérifiez les risques suivis, les zones et la gravité minimale.",
           "a_rate": "Moins d'un e-mail sur trois a reçu une réponse : dix secondes sur un bouton suffisent à améliorer les suivants.",
           "a_irr": "« {k} » est jugé non pertinent {a} fois sur {b} : relevez son seuil ou resserrez ses zones.",
           "a_known": "Plus de la moitié des alertes étaient déjà connues : baissez un seuil pour être prévenu plus tôt.",
           "a_flood": "Plus de {n} alertes par jour en moyenne : relevez la gravité minimale.",
           "open": "Voir les détails dans Rapports & Analytics", "kicker": "Bilan mensuel", "general": "liste générale"},
    "en": {"subject": "[Angor] {m} review · {desk}", "title": "{m} {y} review", "lead": "What Angor sent to “{desk}”, and what you said about it.",
           "pre": "pre-alerts", "evt": "event alerts", "rate": "response rate", "useful": "useful, we acted", "known": "already known", "irr": "not relevant",
           "grade": "average score out of 10", "facts": "pre-alerts followed by an observed event", "was": "{t} alert(s) sent, against {n} the month before.", "top": "Most frequent risks",
           "adv": "To review", "none": "No alert sent this month.", "ok": "Nothing to report: keep these settings.",
           "a_silent": "No alert in a month: check the risks followed, the areas and the minimum severity.",
           "a_rate": "Fewer than one email in three got an answer: ten seconds on a button is enough to improve the next ones.",
           "a_irr": "“{k}” was judged not relevant {a} times out of {b}: raise its threshold or narrow its areas.",
           "a_known": "More than half of the alerts were already known: lower a threshold to be warned earlier.",
           "a_flood": "More than {n} alerts a day on average: raise the minimum severity.",
           "open": "See the details in Reports & Analytics", "kicker": "Monthly review", "general": "general list"}}


def _dt(v):
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def period(now):
    """(début, fin, « AAAA-MM ») du mois précédent, à l'heure de Paris."""
    end = now.astimezone(PARIS).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    start = (end - timedelta(days=1)).replace(day=1)
    return start, end, f"{start:%Y-%m}"


def due(st, now):
    """Coché, du 1er au 7 du mois, à partir de 7 h, et pas encore envoyé pour le mois écoulé."""
    loc = now.astimezone(PARIS)
    return bool(st.get("monthly_review")) and loc.day <= 7 and loc.hour >= 7 and st.get("monthly_done") != period(now)[2]


def tally(signals, feedback, desk_id, start, end):
    """Compteurs d'une liste (desk_id None = liste générale) pour les signaux créés entre start et end."""
    fb = {f["signal_id"]: f for f in feedback if f.get("desk_id") == desk_id}
    mine = [s for s in signals if s["id"] in fb and (_dt(s.get("created_at")) or start) >= start and (_dt(s.get("created_at")) or end) < end]
    ans = [(s, fb[s["id"]]) for s in mine if fb[s["id"]].get("verdict")]
    v = Counter(f["verdict"] for _, f in ans)
    grades = [f["relevance"] for s in mine if (f := fb[s["id"]]).get("relevance")]
    facts = [x for s in mine if (x := (((s.get("evidence") or {}).get("outcome") or {}).get("facts") or {}).get("status")) in ("confirme", "ailleurs", "non")]
    kind = Counter(s.get("family") or "?" for s in mine)
    irr = Counter(s.get("family") or "?" for s, f in ans if f["verdict"] == "irrelevant")
    seen = Counter(s.get("family") or "?" for s, _ in ans)
    return {"n": len(mine), "evt": sum(1 for s in mine if s.get("source") == EVENTS), "answered": len(ans), "acted": v["acted"], "known": v["known"],
            "irrelevant": v["irrelevant"], "grade": round(sum(grades) / len(grades), 1) if grades else None, "facts": len(facts),
            "facts_ok": facts.count("confirme"), "top": kind.most_common(5), "weak": [(k, a, seen[k]) for k, a in irr.most_common(3) if seen[k] >= 4 and a * 2 >= seen[k]]}


def advice(t, days, lang, tr):
    """Réglages à revoir, tirés des compteurs (jamais appliqués seuls)."""
    T, out = TXT[lang], []
    if not t["n"]:
        return [T["a_silent"]]
    if t["n"] > 3 * days:
        out.append(T["a_flood"].format(n=t["n"] // days))
    out += [T["a_irr"].format(k=tr(k), a=a, b=b) for k, a, b in t["weak"]]
    if t["n"] >= 6 and t["answered"] * 3 < t["n"]:
        out.append(T["a_rate"])
    if t["answered"] >= 6 and t["known"] * 2 > t["answered"]:
        out.append(T["a_known"])
    return out or [T["ok"]]


def content(desk, t, prev, start, days, lang, site, tr=lambda x: x):
    """(objet, texte, html) du bilan d'une liste."""
    from . import mail_style as M
    T, pct = TXT[lang], (lambda a, b: f"{round(100 * a / b)} %" if b else "—")
    m = MONTHS[lang][start.month - 1]
    if lang == "fr":
        m = ("d'" if m[0] in "ao" else "de ") + m
    grade = "—" if t["grade"] is None else str(t["grade"]).replace(".", "," if lang == "fr" else ".")
    tiles = [(str(t["n"] - t["evt"]), T["pre"]), (str(t["evt"]), T["evt"]), (pct(t["answered"], t["n"]), T["rate"]),
             (pct(t["acted"], t["answered"]), T["useful"]), (pct(t["known"], t["answered"]), T["known"]), (pct(t["irrelevant"], t["answered"]), T["irr"]),
             (grade, T["grade"]), (f"{t['facts_ok']} / {t['facts']}", T["facts"])]
    adv, head = advice(t, days, lang, tr), T["title"].format(m=m, y=start.year)
    was, url = T["was"].format(t=t["n"], n=prev["n"]), f"{site}/coordination.html#analytics"
    lines = [head, T["lead"].format(desk=desk), "", was]
    if t["n"]:
        lines += [f"• {b} : {a}" if lang == "fr" else f"• {b}: {a}" for a, b in tiles] + ["", T["top"]] + [f"• {tr(k)} : {n}" if lang == "fr" else f"• {tr(k)}: {n}" for k, n in t["top"]]
    lines += ["", T["adv"]] + [f"• {x}" for x in adv] + ["", f"{T['open']} : {url}" if lang == "fr" else f"{T['open']}: {url}"]
    cell = lambda a, b: (f'<td width="50%" style="padding:10px 12px;border:1px solid {M.LINE};background:#fff"><div style="font:600 22px {M.SERIF};color:{M.INK}">{escape(a)}</div>'  # noqa: E731
                         f'<div style="{M.SMALL}">{escape(b)}</div></td>')
    grid = "".join(f"<tr>{cell(*tiles[i])}{cell(*tiles[i + 1])}</tr>" for i in range(0, len(tiles), 2))
    li = lambda xs: "<ul style='margin:0;padding-left:20px'>" + "".join(f"<li style='margin:4px 0'>{escape(x)}</li>" for x in xs) + "</ul>"  # noqa: E731
    body = (f'<h1 style="{M.H1}">{escape(head)}</h1><p style="margin:0 0 4px">{escape(T["lead"].format(desk=desk))}</p>'
            f'<p style="{M.NOTE};margin:0 0 12px">{escape(was)}</p>'
            + (f'<table role="presentation" width="100%" style="border-collapse:collapse">{grid}</table><h2 style="{M.H2}">{escape(T["top"])}</h2>'
               + li([f"{tr(k)} · {n}" for k, n in t["top"]]) if t["n"] else f"<p>{escape(T['none'])}</p>")
            + f'<h2 style="{M.H2}">{escape(T["adv"])}</h2>{li(adv)}'
            + f'<p style="margin:18px 0 0"><a href="{escape(url)}" style="{M.BUTTON}">{escape(T["open"])}</a></p>')
    return T["subject"].format(m=m, desk=desk), "\n".join(lines), M.shell(body, lang, T["kicker"])


def run_org(db, org, now, log, *, lists, lang_of, send, site, tr_en, smtp=None):
    """Bilan du mois écoulé à chaque liste de l'organisation. Renvoie le nombre d'e-mails envoyés."""
    st, o = org.get("settings") or {}, quote(org["id"])
    if not due(st, now):
        return 0
    start, end, key = period(now)
    before = (start - timedelta(days=1)).replace(day=1)
    since = quote(before.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    signals = [s for s in db.get(f"ops_signals?select=id,source,family,created_at,evidence&org_id=eq.{o}&created_at=gte.{since}&limit=5000") or []
               if s.get("source") == EVENTS or str(s.get("source") or "").startswith("Anticipation")]
    feedback = db.get(f"ops_signal_feedback?select=signal_id,desk_id,verdict,relevance&org_id=eq.{o}&sent_at=gte.{since}&limit=10000") or []
    desks = db.get(f"ops_desks?select=id,code,name&org_id=eq.{o}&active=is.true")
    # noté avant l'envoi, sur des réglages relus à l'instant : ni doublon, ni réglage d'un administrateur écrasé
    cur = (db.get(f"ops_orgs?select=settings&id=eq.{o}") or [{}])[0].get("settings") or st
    db.patch(f"ops_orgs?id=eq.{o}", {"settings": {**cur, "monthly_done": key}})
    from .model import CATEGORIES
    cats = {c["fr"]: c["en"] for c in CATEGORIES.values()}
    english = lambda k: cats.get(k) or tr_en(k)  # noqa: E731 - famille d'un événement (catégorie Angor) ou d'un scénario
    sent, days = 0, (end - start).days
    for desk_id, name, emails in lists(st, desks):
        lang = lang_of(st, desk_id)
        t, prev = tally(signals, feedback, desk_id, start, end), tally(signals, feedback, desk_id, before, start)
        subject, text, html_doc = content(TXT[lang]["general"] if desk_id is None else name, t, prev, start, days, lang, site, english if lang == "en" else (lambda x: x))
        if send(emails, subject, text, html_doc, log, smtp=smtp):
            sent += 1
    log(f"  Coordination « {org['name']} » : bilan de {key} envoyé à {sent} liste(s)")
    return sent
