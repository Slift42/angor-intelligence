"""OPS / PAHO – alertes et mises à jour épidémiologiques pour les Amériques (v0.40).

https://www.paho.org/en/epidemiological-alerts-and-updates
L'Organisation panaméricaine de la santé (bureau régional de l'OMS pour les Amériques) publie des « Epidemiological
Alert » (menace nouvelle ou en hausse) et des « Epidemiological Update » (point de situation) : rougeole, dengue,
chikungunya, Oropouche, fièvre jaune, grippe aviaire, mpox, fièvres hémorragiques… Une à quatre par mois.

Lecture : liste de la page (HTML, robots.txt respecté ; la page n'a pas de flux RSS propre), liens
`/en/documents/epidemiological-alert-…` ou `…-update-…` ; date lue en fin de titre (« … - 4 December 2026 »).
Une alerte qui nomme un ou plusieurs pays (« Oropouche in Cuba and Peru ») devient un incident « épidémie » au centre de
chaque pays (précision « pays ») : il alimente la chaîne de risque santé (`epidemie_pays_7j`). Une alerte pour toute la
région (« in the Americas Region ») rejoint le Fil sans position. Gravité 3 pour une alerte, 2 pour une mise à jour.
Contenu public de l'OPS, cité avec attribution ; titre et lien seulement.
"""
import hashlib
import html
import re
from datetime import datetime, timedelta, timezone

from .. import http
from ..model import make_event, to_iso

KIND = "events"
URL = "https://www.paho.org/en/epidemiological-alerts-and-updates"
SITE = "https://www.paho.org"
SOURCE = "PAHO"
LINK = re.compile(r'<a[^>]+href="((?:https://www\.paho\.org)?/en/documents/epi\w*logical-[^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
          "december"]
DATE = re.compile(r"(\d{1,2})\s+(" + "|".join(MONTHS) + r")\s+(20\d\d)", re.I)
NOT_COUNTRY = {"america", "united states minor outlying islands"}   # « Americas » ne désigne aucun pays


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def date_of(title):
    m = list(DATE.finditer(title))
    if not m:
        return None
    d, mon, y = m[-1].groups()
    try:
        return datetime(int(y), MONTHS.index(mon.lower()) + 1, int(d), 12, tzinfo=timezone.utc)
    except ValueError:
        return None


def countries_in(title, countries):
    """Pays nommés dans le titre (noms anglais, les plus longs d'abord : « Papua New Guinea » avant « Guinea »)."""
    text, found = " " + re.sub(r"[^\w\s'’-]", " ", title) + " ", []
    names = sorted(((it["name_en"], it) for it in countries.items if it.get("name_en")), key=lambda x: -len(x[0]))
    for name, it in names:
        if name.lower() in NOT_COUNTRY:
            continue
        rx = re.compile(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", re.I)
        if rx.search(text):
            found.append(it)
            text = rx.sub(" ", text)
    return found


def parse(page, ctx, max_age_days=30):
    """(incidents par pays, lignes du Fil) pour les alertes récentes de la page."""
    events, news, seen = [], [], set()
    for href, label in LINK.findall(page or ""):
        title = _text(label)
        url = href if href.startswith("http") else SITE + href
        if not title or url in seen:
            continue
        seen.add(url)
        when = date_of(title)
        if when is None or ctx.now - when > timedelta(days=max_age_days) or when > ctx.now + timedelta(days=1):
            continue
        alert = bool(re.search(r"\balert\b", title, re.I))
        sev = 3 if alert else 2
        uid = hashlib.sha1(url.encode()).hexdigest()[:12]
        found = countries_in(title, ctx.countries)
        for it in found:
            events.append(make_event(
                id=f"paho-{uid}-{it['iso2']}", source=SOURCE, category="health", severity=sev, title=title,
                summary="PAHO epidemiological " + ("alert" if alert else "update") + " for the Americas.",
                date=to_iso(when), lat=it["label"][1], lon=it["label"][0], url=url, place=it["name_en"],
                precision="country", country=it["iso2"], tags=["health", "paho"]))
        if not found:
            news.append({"id": f"paho-{uid}", "source": SOURCE, "title": title, "url": url, "date": to_iso(when),
                         "lang": "en", "country": None, "category": "health", "severity": sev,
                         "summary_en": "PAHO epidemiological " + ("alert" if alert else "update") + " (Americas Region)."})
    return events, news


def fetch(cfg, ctx):
    events, news = parse(http.get(URL, retries=1, timeout=40, robots=True).text, ctx, int(cfg.get("max_age_days", 30)))
    ctx.news.extend(news)
    ctx.log(f"  PAHO : {len(events)} alerte(s) par pays, {len(news)} alerte(s) régionale(s) dans le Fil")
    return events
