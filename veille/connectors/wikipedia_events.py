"""Wikipédia – « Current events » (v0.97) : la synthèse quotidienne de l'actualité mondiale tenue par les contributeurs
de Wikipédia en anglais, chaque fait étant sourcé (lien vers l'article de presse cité).

Utile pour recouper : un fait repris là a déjà été vu et sourcé par une communauté. On lit les pages des 2 derniers jours
par l'API REST officielle de MediaWiki (prévue pour l'usage automatisé ; texte sous CC BY-SA 4.0 : on ne garde qu'un
titre et le lien de la source citée, avec la mention « Wikipédia »). Rubriques retenues : conflits et attentats,
catastrophes et accidents, droit et criminalité, politique et élections, santé, relations internationales ; les autres
(sport, arts, économie, sciences) sont ignorées. Chaque fait devient un titre de presse lié à la source citée, trié comme
la presse.
"""
import re
from datetime import timedelta
from urllib.parse import quote

from .. import http
from ..model import excerpt

KIND = "events"
API = "https://en.wikipedia.org/w/rest.php/v1/page/{title}"   # texte source de la page (champ « source »)
KEEP = re.compile(r"armed conflicts|attacks|disasters|accidents|law and crime|politics|elections|health|international relations", re.I)
HEADING = re.compile(r"^\s*'''(.+?)'''\s*$")
SRC = re.compile(r"\(\s*\[(https?://\S+)[^\]]*\](?:\s*\[https?://\S+[^\]]*\])*\s*\)")
LINK = re.compile(r"\[(https?://[^\s\]|]+)")   # v0.105 : tout lien externe (la forme « ([url Source]) » ne suffisait pas)


def _plain(wikitext):
    t = SRC.sub("", wikitext)
    t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", t)        # [[cible|texte]] → texte
    t = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", t)             # [url texte] → texte
    t = re.sub(r"\{\{[^}]*\}\}|<ref[^>]*>.*?</ref>|<[^>]+>|'{2,}", "", t)
    return re.sub(r"\s+([,.;:])", r"\1", re.sub(r"\s+", " ", t)).strip(" *")


def facts(wikitext):
    """[(rubrique, texte, lien de la source)] : seules les lignes qui citent une source de presse sont des faits ;
    les lignes sans source sont des sujets (« Russian invasion of Ukraine ») et sont ignorées."""
    out, heading = [], ""
    for line in (wikitext or "").splitlines():
        h = HEADING.match(line)
        if h:
            heading = _plain(h.group(1))
            continue
        if not line.lstrip().startswith("*") or not KEEP.search(heading):
            continue
        m = SRC.search(line) or LINK.search(line)
        if not m:
            continue
        text = _plain(line if SRC.search(line) else re.sub(r"\(?\s*\[https?://[^\]]*\]\s*\)?", "", line))
        if len(text) >= 30:
            out.append((heading, text, m.group(1)))
    return out


def fetch(cfg, ctx):
    n, pages, missing, kept, sample = 0, 0, [], 0, ""
    for back in range(int(cfg.get("days", 2))):
        d = ctx.now - timedelta(days=back)
        day = f"{d.year}_{d:%B}_{d.day}"
        try:
            doc = http.get(API.format(title=quote(f"Portal:Current_events/{day}", safe=":")), retries=1, timeout=25).json()
        except Exception as exc:
            if getattr(getattr(exc, "response", None), "status_code", None) == 404:   # page du jour pas encore créée
                missing.append(day)
                continue
            raise
        pages += 1
        src = doc.get("source") or ""
        kept += sum(1 for line in src.splitlines() if HEADING.match(line) and KEEP.search(_plain(HEADING.match(line).group(1))))
        sample = sample or next((x for x in src.splitlines() if x.lstrip().startswith("**")), "") or src[:200]
        for _heading, text, link in facts(src):
            title = text if len(text) <= 180 else text[:177].rsplit(" ", 1)[0] + "…"
            ctx.press.append({"title": title, "url": link, "outlet": "Wikipédia · Current events", "site": "en.wikipedia.org",
                              "date": d, "country_hint": None, "lang": "en", "feed": "Wikipédia",
                              "snippet": excerpt(text) if len(text) > 180 else "", "social": False})
            n += 1
    if pages and not n and sample:   # v0.105 : on montre une ligne de la page pour voir comment elle est écrite
        ctx.log(f"  Wikipédia : aucune ligne reconnue ; exemple : {sample[:200]!r}")
    # v0.101 : diagnostic (0 fait le 17/12 : page absente, rubriques non reconnues ou sources écrites autrement ?)
    ctx.log(f"  Wikipédia (Current events) : {n} fait(s) sourcé(s) sur {cfg.get('days', 2)} jour(s) – {pages} page(s) lue(s), "
            f"{kept} rubrique(s) retenue(s)" + (f", page(s) introuvable(s) : {', '.join(missing)}" if missing else ""))
    return []
