"""Date de l'incident, pas de l'article (v0.123).

Un article publié aujourd'hui peut raconter un incident d'il y a six jours (« Milwaukee Shooting… » du New York Times,
publié le 17 décembre pour une fusillade du 11). Jusqu'ici, la fiche prenait la date de publication : la carte disait
« il y a 12 h ». On croise désormais trois lectures, de la plus sûre à la moins sûre :

1. le texte (titre et chapeau) : une date écrite (« 11 December », « le 11 décembre », « Dec. 11 ») ou un repère relatif
   (« yesterday », « hier », « on Thursday », « jeudi », « last night ») résolu à partir de la date de publication ;
2. l'IA de tri, qui renvoie `event_date` en lisant le même texte (veille/ai.py) ;
3. le recoupement : les autres articles du même incident (même lieu, même famille) gardent leur propre date ; la
   fiche regroupée prend la plus ancienne comme début (veille/press.py, veille/dedupe.py).

Règles : une date d'incident n'est jamais postérieure à la publication (un jour de tolérance pour les fuseaux) ni
antérieure de plus de 60 jours ; texte et IA d'accord (à un jour près) = « recoupée » ; en désaccord, la date écrite
dans le texte l'emporte et la fiche est marquée « à vérifier ». Sans indice, la date de publication reste (« article »).
Un incident daté de plus de 2 jours avant l'article est un « compte rendu tardif » : il n'est pas présenté comme récent.
"""
import re
from datetime import datetime, timedelta, timezone

MAX_AGE_DAYS = 60
LATE_DAYS = 2

MONTHS = {
    # anglais, français, espagnol, portugais, italien, allemand, néerlandais (formes longues et abrégées)
    1: ["january", "jan", "janvier", "janv", "enero", "ene", "janeiro", "gennaio", "januar", "jänner", "januari"],
    2: ["february", "feb", "février", "fevrier", "févr", "fevr", "febrero", "fevereiro", "fev", "febbraio", "februar",
        "februari"],
    3: ["march", "mars", "marzo", "março", "marco", "märz", "maart"],
    4: ["april", "apr", "avril", "avr", "abril", "abr", "aprile"],
    5: ["may", "mai", "mayo", "maio", "maggio", "mei"],
    6: ["june", "jun", "juin", "junio", "junho", "giugno", "juni"],
    7: ["july", "jul", "juillet", "juil", "julio", "julho", "luglio", "juli"],
    8: ["august", "aug", "août", "aout", "agosto", "augustus"],
    9: ["september", "sep", "sept", "septembre", "septiembre", "setembro", "settembre"],
    10: ["october", "oct", "octobre", "octubre", "outubro", "out", "ottobre", "oktober", "okt"],
    11: ["november", "nov", "novembre", "noviembre", "novembro", "noiembrie"],
    12: ["december", "dec", "décembre", "decembre", "déc", "diciembre", "dic", "dezembro", "dez", "dicembre", "dezember",
         "desember"],
}
MONTH_OF = {w: m for m, ws in MONTHS.items() for w in ws}
_MW = "|".join(sorted((re.escape(w) for w in MONTH_OF), key=len, reverse=True))
# « 11 December », « le 11 décembre », « 11 de diciembre », « 11. Dezember » ; « December 11 », « Dec. 11, 2026 »
DAY_MONTH = re.compile(rf"\b(\d{{1,2}})(?:er|st|nd|rd|th|º)?\.?\s+(?:de\s+|di\s+)?({_MW})\.?(?:\s+(?:de\s+)?(\d{{4}}))?\b", re.I)
MONTH_DAY = re.compile(rf"\b({_MW})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s+(\d{{4}}))?", re.I)

WEEKDAYS = {
    0: ["monday", "lundi", "lunes", "segunda-feira", "lunedì", "lunedi", "montag", "maandag"],
    1: ["tuesday", "mardi", "martes", "terça-feira", "terca-feira", "martedì", "martedi", "dienstag", "dinsdag"],
    2: ["wednesday", "mercredi", "miércoles", "miercoles", "quarta-feira", "mercoledì", "mercoledi", "mittwoch", "woensdag"],
    3: ["thursday", "jeudi", "jueves", "quinta-feira", "giovedì", "giovedi", "donnerstag", "donderdag"],
    4: ["friday", "vendredi", "viernes", "sexta-feira", "venerdì", "venerdi", "freitag", "vrijdag"],
    5: ["saturday", "samedi", "sábado", "sabado", "sabato", "samstag", "zaterdag"],
    6: ["sunday", "dimanche", "domingo", "domenica", "sonntag", "zondag"],
}
DAY_OF = {w: d for d, ws in WEEKDAYS.items() for w in ws}
WEEKDAY = re.compile(r"(?<![\w-])(" + "|".join(sorted(map(re.escape, DAY_OF), key=len, reverse=True)) + r")(?![\w-])", re.I)
# repères relatifs : décalage en jours par rapport à la publication
RELATIVE = [
    (re.compile(r"\b(yesterday|hier|ayer|ontem|ieri|gestern|gisteren|dün|вчера|أمس)\b", re.I), 1),
    (re.compile(r"\b(day before yesterday|avant-hier|anteayer|anteontem|l'altro ieri|vorgestern)\b", re.I), 2),
    (re.compile(r"\b(last night|overnight|la nuit dernière|cette nuit|anoche|ontem à noite|stanotte|letzte nacht)\b", re.I), 0),
    (re.compile(r"\b(today|aujourd'hui|hoy|hoje|oggi|heute|vandaag|this morning|ce matin|esta mañana)\b", re.I), 0),
]
# annonce d'un fait à venir (« strike to begin Monday », « grève prévue jeudi ») : un jour de semaine n'y date rien de passé
FUTURE = re.compile(r"\b(will|to (?:begin|start|hold|strike|march|close|resume)|set to|plans?|planned|scheduled|upcoming|"
                    r"next|ahead of|from|starting|va|vont|prévue?s?|prochain|à partir|appel(?:le|lent)? à|convoqu\w*|"
                    r"próximo|convoca\w*|a partir|prossim\w*|nächste\w*|ab)\b", re.I)
# repères vagues : seulement pour signaler un compte rendu tardif, jamais pour dater
VAGUE_OLD = re.compile(r"\b(last week|la semaine dernière|la semana pasada|semana passada|la settimana scorsa|letzte woche|"
                       r"earlier this month|plus tôt ce mois-ci|last month|le mois dernier|el mes pasado|weeks? ago|"
                       r"il y a (?:deux|trois|plusieurs) semaines|hace (?:dos|tres|varias) semanas)\b", re.I)


def _utc(dt):
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def _day(dt):
    """Jour UTC d'une date-heure (les flux donnent +01:00, -05:00… : on compare tout en UTC)."""
    return _utc(dt).date() if isinstance(dt, datetime) else dt


def _bounded(d, pub):
    p = _day(pub)
    return p - timedelta(days=MAX_AGE_DAYS) <= d <= p + timedelta(days=1)


def _with_year(day, month, year, pub):
    """Jour et mois sans année : l'année qui place la date au plus tard à la publication (+1 j)."""
    p = _day(pub)
    for y in ([int(year)] if year else [p.year, p.year - 1]):
        try:
            d = datetime(y, month, day).date()
        except ValueError:
            continue
        if d <= p + timedelta(days=1):
            return d
    return None


def from_text(text, pub):
    """Indice de date de l'incident tiré du texte → (date, nature, extrait) ; nature « ecrite », « relative », « vague »
    (fait ancien sans jour exploitable : « last week », date de plus de 60 jours) ;
    (None, None, None) sans indice. La date écrite l'emporte sur le repère relatif."""
    t = str(text or "")
    if not t or pub is None:
        return None, None, None
    found, old = [], None
    for m in DAY_MONTH.finditer(t):
        if m.group(2).lower() == "may" and re.match(r"\s*(be|have|not|also|face|see|get)\b", t[m.end():], re.I):
            continue
        d = _with_year(int(m.group(1)), MONTH_OF[m.group(2).lower().rstrip(".")], m.group(3), pub)
        if d and _bounded(d, pub):
            found.append((d, m.group(0)))
        elif d and d < _day(pub):
            old = m.group(0)
    for m in MONTH_DAY.finditer(t):
        word = m.group(1).lower().rstrip(".")
        if word == "may" and re.match(r"\s*(be|have|not|also|face|see|get)\b", t[m.end():], re.I):
            continue   # « may be », pas le mois de mai
        d = _with_year(int(m.group(2)), MONTH_OF[word], m.group(3), pub)
        if d and _bounded(d, pub):
            found.append((d, m.group(0)))
        elif d and d < _day(pub):
            old = m.group(0)
    if found:
        d, snip = min(found)   # la plus ancienne date citée : le fait, pas une audience ou un bilan ultérieur
        return d, "ecrite", snip
    if old:
        return None, "vague", old   # date écrite de plus de 60 jours : procès, anniversaire… un fait ancien
    p = _day(pub)
    if FUTURE.search(t):
        return None, None, None   # annonce : la date à venir relève de l'agenda (announced_date), pas de l'incident
    for rx, back in RELATIVE:
        m = rx.search(t)
        if m:
            return p - timedelta(days=back), "relative", m.group(0)
    m = WEEKDAY.search(t)
    if m:
        wd = DAY_OF[m.group(1).lower()]
        back = (p.weekday() - wd) % 7   # le dernier jour de ce nom, au plus tard le jour même
        return p - timedelta(days=back), "relative", m.group(0)
    m = VAGUE_OLD.search(t)
    if m:
        return None, "vague", m.group(0)
    return None, None, None


def decide(pub, text_hint, ai_date):
    """Date retenue pour l'incident d'un article. text_hint : (date, nature, extrait) de from_text ; ai_date : chaîne
    YYYY-MM-DD de l'IA ou None. → dict : day (date), basis, check (bool, désaccord), late (bool), evidence."""
    p = _day(pub)
    td, nature, snip = text_hint if text_hint else (None, None, None)
    ad = None
    if ai_date:
        try:
            ad = datetime.strptime(str(ai_date)[:10], "%Y-%m-%d").date()
        except ValueError:
            ad = None
        if ad and not _bounded(ad, pub):
            ad = None
    out = {"day": p, "basis": "article", "check": False, "late": False, "evidence": ""}
    if td and ad:
        if abs((td - ad).days) <= 1:
            out.update(day=min(td, ad) if nature == "relative" else td, basis="recoupee", evidence=snip)
        else:
            out.update(day=td if nature == "ecrite" else ad, basis="texte" if nature == "ecrite" else "ia", check=True,
                       evidence=snip)
    elif td:
        out.update(day=td, basis="texte", evidence=snip)
    elif ad:
        out.update(day=ad, basis="ia")
    elif nature == "vague":
        out.update(check=True, late=True, evidence=snip, basis="article")
    out["day"] = min(out["day"], p)
    if (p - out["day"]).days > LATE_DAYS:
        out["late"] = True
    return out


def incident_dt(pub, day):
    """Date-heure de l'incident : l'heure de publication si c'est le même jour, sinon midi UTC du jour retenu (on ne
    connaît pas l'heure ; la précision est le jour)."""
    pub = _utc(pub)
    if day == pub.date():
        return pub
    return datetime(day.year, day.month, day.day, 12, tzinfo=timezone.utc)
