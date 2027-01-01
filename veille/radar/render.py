"""Mise en page du Radar (v2) : page HTML imprimable, PDF A4 navigable et image de la carte (pour le document Word).

Ergonomie : pictogrammes par domaine et par type de risque (veille/radar/icons.py), fiches en blocs (bandeau de priorité,
faits clés, niveau des avis officiels en pastilles, jauge de preuve, encadré d'actions voyageur / desk), région ouverte par
une synthèse, une liste « en un coup d'œil » et une carte de situation numérotée ; régions calmes (sans rouge ni orange) en
fiches réduites sur deux colonnes, enchaînées sans saut de page (config/radar.json, layout.compact : calm_regions par défaut,
low_priority, off) ; 60-second read numéroté et repris sur la carte de couverture, agenda en calendrier, annexe des sources
par type d'émetteur. Police Inter intégrée (licence OFL).

Le PDF est produit par Google Chrome (ou Chromium / Edge) sans fenêtre, en ligne de commande : aucune dépendance Python
supplémentaire. Chrome est préinstallé sur les machines GitHub Actions ; sur le PC, celui de Windows suffit (ou variable
RADAR_CHROME). Entrées : l'édition (veille/radar/edition.py), config/radar_world.svg (Natural Earth, domaine public),
veille/radar/print.css, veille/radar/fonts. Sorties : <dossier>/radar.html, radar.pdf, map.png.
"""
import base64
import html
import os
import re
import shutil
import subprocess
import tempfile
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from ..config import ROOT
from . import edition as ed
from . import lang
from .checks import PRIORITIES
from .icons import domain_icon, hazard, svg
from .pack import zones

HERE = Path(__file__).parent
COL = {"red": "#c8102e", "orange": "#e06a00", "yellow": "#f2b600", "green": "#2e8540", "gray": "#7a8194"}
LABEL = {"red": "CRITICAL", "orange": "HEIGHTENED", "yellow": "ON THE RADAR", "green": "EVENT CLOSED", "gray": "BASELINE"}
KEY = {"red": "Dedicated medical or security decision, deferral or evacuation readiness.",
       "orange": "Adjust preparations or routing; reconfirm a protection, hospital or transfer.",
       "yellow": "Traceable signal; the entry names the trigger for reassessment.",
       "green": "A named authority declared this specific event over.",
       "gray": "Standing condition or coverage gap, stated explicitly."}
DOMAIN_NAME = {"H": "Health", "S": "Security", "HS": "Health & security", "G": "Baseline"}
EVIDENCE = [("confirmed", 3, "Confirmed"), ("corroborated", 2, "Corroborated"), ("early", 1, "Early signal"),
            ("disputed", 1, "Disputed"), ("corrected", 2, "Corrected"), ("not assessed", 0, "Not assessed")]
ISSUERS = [("US", "US"), ("UK", "UK"), ("France", "FR"), ("Canada", "CA"), ("Germany", "DE")]
NOTICE_WORDS = re.compile(r"CDC|WHO|EASA|CZIB|PHEIC|Meteoalarm|NWS|UKMTO|Level \d", re.I)
OFFICIAL = re.compile(r"\b(who|cdc|ecdc|paho|fcdo|easa|ukmto|ukhsa|government|ministry|minister|united nations|un sudan|"
                      r"state dept|meae|canada|auswärtiges|africa cdc|nws|meteoalarm|police|civil defense|president|"
                      r"authorities|agency|commission|office)\b", re.I)
N, S, W, H = 84, -58, 1000, 394.4
RPOS = {"01": (40, -110), "02": (12, -62), "03": (-20, -57), "04": (47, 2), "05": (62, 92), "06": (25, 12),
        "07": (10, -4), "08": (2, 44), "09": (-24, 26), "10": (34, 56), "11": (24, 86), "12": (22, 128),
        "13": (-28, 136), "14": (-54, -20)}
BOXES = {"01": (-170, -50, 10, 72), "02": (-95, -58, 5, 28), "03": (-85, -32, -56, 14), "04": (-25, 45, 34, 71),
         "05": (20, 180, 35, 78), "06": (-18, 37, 15, 38), "07": (-26, 32, -18, 28), "08": (21, 52, -12, 23),
         "09": (10, 62, -36, -2), "10": (32, 63, 11, 42), "11": (60, 98, 4, 39), "12": (90, 150, -11, 50),
         "13": (110, 210, -50, 5)}
OFFSETS = [(40, -30), (40, 8), (-30, -48), (-30, 30), (40, -62), (40, 40)]
CHROME_PATHS = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
MARK = ContextVar("radar_mark", default="H&S")
e = lambda s: html.escape(str(s or ""), quote=True)  # noqa: E731


# ------------------------------------------------------------------ cartes
def xy(lat, lon):
    return (lon + 180) / 360 * W, (N - lat) / (N - S) * H


def world_paths():
    """Les tracés (terres, frontières) du fond de carte config/radar_world.svg."""
    text = (ROOT / "config" / "radar_world.svg").read_text(encoding="utf-8")
    return re.findall(r'<path d="([^"]+)"', text)


def short_label(card, limit=34):
    """Étiquette de carte : « Pays: titre court » en 34 caractères au plus."""
    place = card["place"].split("(")[0]
    country = (place.split(":")[0] if ":" in place else place.split(",")[-1]).split(";")[0].strip() or card["place"]
    head = re.split(r"[;:]", card["head"])[0].strip()
    text = f"{country}: {head}"
    if len(text) > limit:
        text = text[:limit - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return text


def _label_w(c):
    return len(short_label(c)) * 4.5 + 24


def callouts(cards):
    """Place les étiquettes sans chevauchement : [(fiche, x, y, lx, ly)] en unités de carte."""
    placed, out = [], []
    for c in cards:
        x, y = xy(*c["pin"])
        w, h = _label_w(c), 16
        for dx, dy in OFFSETS + [(-w - 30, -20), (-w - 30, 12)]:
            lx, ly = x + dx, y + dy
            box = (lx, ly, lx + w, ly + h)
            inside = box[0] >= 2 and box[2] <= W - 2 and box[1] >= 2 and box[3] <= H - 2
            if inside and not any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]) for b in placed):
                placed.append(box)
                out.append((c, x, y, lx, ly))
                break
    return out


def map_html(edition):
    """Carte de couverture : pastilles, numéros de région, étiquettes numérotées du 60-second read."""
    land, borders = world_paths()[:2]
    base = (f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none"><path d="{land}" fill="#dbe2ee"/>'
            f'<path d="{borders}" fill="none" stroke="#fff" stroke-width=".6"/></svg>')
    idx = ed.card_index(edition)
    parts, lines = [], []
    for c in sorted(idx.values(), key=lambda c: -PRIORITIES.index(c["pr"])):
        if c.get("pin"):
            x, y = xy(*c["pin"])
            sz = 3 if c["pr"] == "red" else 2.3
            parts.append(f'<a class="pin p-{c["pr"]}" href="#{e(c["id"])}" style="left:{x / W * 100:.2f}%;top:{y / H * 100:.2f}%;'
                         f'width:{sz}mm;height:{sz}mm"></a>')
    codes = {r["code"] for r in edition["regions"]}
    for code, (lat, lon) in ((k, v) for k, v in RPOS.items() if k in codes):
        x, y = xy(lat, lon)
        parts.append(f'<a class="rnum" href="#r{code}" style="left:{x / W * 100:.2f}%;top:{y / H * 100:.2f}%">{code}</a>')
    numbers = {i: n for n, i in enumerate(edition.get("brief", []), 1)}
    pinned = [idx[i] for i in edition.get("brief", []) if i in idx and idx[i].get("pin")]
    for c, x, y, lx, ly in callouts(pinned[:12]):
        ax = lx if lx > x else lx + _label_w(c)
        lines.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{ax:.1f}" y2="{ly + 8:.1f}" stroke="{COL[c["pr"]]}" '
                     'stroke-width="0.9" stroke-dasharray="2 1.5"/>')
        parts.append(f'<a class="call p-{c["pr"]}" href="#{e(c["id"])}" style="left:{lx / W * 100:.2f}%;top:{ly / H * 100:.2f}%">'
                     f'<span class="num">{numbers[c["id"]]}</span>{e(short_label(c))}</a>')
    lead = f'<svg class="lead" viewBox="0 0 {W} {H}" preserveAspectRatio="none">{"".join(lines)}</svg>'
    return f'<div class="map">{base}{lead}{"".join(parts)}</div>'


def region_map(code, cards):
    """Carte de situation d'une région : fond recadré, fiches numérotées (même numéro que la liste et la fiche)."""
    if code not in BOXES:
        return ('<div class="rmap"><svg viewBox="0 0 100 50"><text x="50" y="27" text-anchor="middle" font-size="5" '
                'fill="#5a6278">No map: stations and voyages south of 60°S</text></svg><div class="cap">Antarctica</div></div>')
    lon0, lon1, lat0, lat1 = BOXES[code]
    x0, y1 = xy(lat0, lon0)
    x1, y0 = xy(lat1, lon1)
    vw, vh = x1 - x0, y1 - y0
    land, borders = world_paths()[:2]
    world = f'<path d="{land}" fill="#dbe2ee"/><path d="{borders}" fill="none" stroke="#fff" stroke-width="{vw / 400:.2f}"/>'
    if lon1 > 180:   # la région chevauche l'antiméridien : seconde copie du monde à droite
        world += f'<g transform="translate({W} 0)">{world}</g>'
    r = vw * 0.022
    dots = []
    for n, c in enumerate(cards, 1):
        if not c.get("pin"):
            continue
        lat, lon = c["pin"]
        lon = lon + 360 if lon1 > 180 and lon < 0 else lon
        x, y = xy(lat, lon)
        dots.append(f'<a href="#{e(c["id"])}"><circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{COL[c["pr"]]}" stroke="#fff" '
                    f'stroke-width="{r / 4:.2f}"/><text x="{x:.1f}" y="{y + r * .38:.1f}" text-anchor="middle" font-size="{r * 1.15:.2f}" '
                    f'font-weight="800" font-family="Inter, Arial" fill="{"#2d2300" if c["pr"] == "yellow" else "#fff"}">{n}</text></a>')
    pinned = sum(1 for c in cards if c.get("pin"))
    return (f'<div class="rmap"><svg viewBox="{x0:.1f} {y0:.1f} {vw:.1f} {vh:.1f}" preserveAspectRatio="xMidYMid slice">{world}'
            f'{"".join(dots)}</svg><div class="cap">{pinned} located entr{"y" if pinned == 1 else "ies"} · numbers match the '
            'list and the entries</div></div>')


# ------------------------------------------------------------------ éléments
def chip_prio(c):
    return f'<span class="chip prio p-{c["pr"]}">{LABEL[c["pr"]]}</span>'


def chip_dom(d):
    return f'<span class="chip dom d-{d}">{svg(domain_icon(d))}{DOMAIN_NAME[d]}</span>'


def evidence(text):
    low = (text or "").lower()
    key = next((k for k in EVIDENCE if low.startswith(k[0])), None) or ("", 1, text.split("(")[0].strip())
    bars = "".join(f'<i class="{"on" if i < key[1] else ""}"></i>' for i in range(3))
    detail = text[len(key[2]):].strip() if text.lower().startswith(key[2].lower()) else ""
    cls = "meter disp" if key[0] == "disputed" else "meter"
    return f'<span class="{cls}">{bars}</span><b>{e(key[2])}</b> <small>{e(detail)}</small>'


def advisory_chips(card, advisories):
    """Pastilles des avis officiels (US, UK, FR, CA, DE) des pays de la fiche ; '' si inconnus."""
    out = []
    for iso in card.get("iso") or []:
        by = advisories.get(iso) or {}
        chips = []
        for issuer, short in ISSUERS:
            row = by.get(issuer)
            if row and row[0]:
                base, mx = zones(row)
                part = " part" if len(row) > 5 and row[5] else ""
                zone = f'<b class="z l{mx}" title="parts of the country">{mx}</b>' if mx > base else ""
                chips.append(f'<span class="adv l{base}{part}"><i>{short}</i><b>{base}</b>{zone}</span>')
        if chips:
            label = f'<span class="advc">{e(iso)}:</span>' if len(card.get("iso") or []) > 1 else ""
            out.append(label + "".join(chips))
    return f'<div class="advs">{"".join(out)}</div>' if out else ""


def first_sentence(text, limit=150):
    s = re.split(r"(?<=[.;]) ", text)[0].rstrip(";")
    return s if len(s) <= limit else s[:limit - 5].rsplit(" ", 1)[0] + "…"


def _refs(rs):
    return " ".join(f'<a href="#{e(r)}">{e(r)}</a>' for r in rs)


def card_html(c, n, advisories):
    chips = advisory_chips(c, advisories)
    notice = c["adv"] if (not chips or NOTICE_WORDS.search(c["adv"] or "")) and c["adv"] not in ("None", "") else ""
    adv_cell = chips + (f'<span class="advnote">{e(notice)}</span>' if notice else "") or '<span class="advnote">None</span>'
    x = f'<span class="x">{e(c["x"])}</span>' if c.get("x") else ""
    return f'''<article class="card p-{c["pr"]}" id="{e(c["id"])}">
<div class="rail"><span class="n">{n}</span>{svg(hazard(c))}</div><div class="cm">
<div class="kick">{chip_prio(c)}<span class="chip line">{e(c["life"])}</span>{chip_dom(c["d"])}<span class="id">{e(c["id"])}</span></div>
<div class="place">{svg("pin")}{e(c["place"])}</div><div class="head">{e(c["head"])}</div>
<div class="facts"><div class="fact"><div class="l">{svg("calendar")}When</div>{e(c["date"])}</div>
<div class="fact ev"><div class="l">{svg("check")}Evidence</div>{evidence(c["ev"])}</div>
<div class="fact"><div class="l">{svg("flag")}Official advice</div>{adv_cell}</div></div>
<div class="txt">{svg("bolt")}<div><b>What changed.</b> {e(c["changed"])}</div></div>
<div class="txt">{svg("target")}<div><b>Why it matters.</b> {e(c["why"])}</div></div>
<div class="acts"><div class="act"><div class="h">{svg("traveler")}Traveler</div>{e(c["trav"])}</div>
<div class="act"><div class="h">{svg("desk")}Travel manager &amp; assistance desk</div>{e(c["desk"])}</div></div>
<div class="cf">{svg("link")}Sources {_refs(c["refs"]) or "—"}{x}</div></div></article>'''


def sechead(label, brand):
    mark = MARK.get()
    nav = [("map", "globe", "Map"), ("brief", "alert", "Priorities"), ("watch", "eye", "Watchlist"), ("sources", "doc", "Sources")]
    links = "".join(f'<a href="#{a}">{svg(i)}{t.upper()}</a>' for a, i, t in nav)
    return (f'<div class="sechead"><div class="mark">{e(mark)}</div><div class="lbl">{e(label)}</div>'
            f'<nav>{links}</nav></div>')


def nice_date(iso):
    return lang.day(datetime.fromisoformat(iso[:10]))


def days(edition):
    """Nombre de jours couverts par l'édition (7 pour le Radar de la semaine)."""
    return (datetime.fromisoformat(edition["week_end"]) - datetime.fromisoformat(edition["week_start"])).days + 1


def theme(edition):
    return (edition.get("options") or {}).get("theme", "both")


SNAPSHOT = {"both": "WEEKLY GLOBAL HEALTH, HEALTH-SECURITY &amp; TRAVEL SECURITY SNAPSHOT",
            "health": "WEEKLY GLOBAL HEALTH SNAPSHOT FOR TRAVELERS",
            "security": "WEEKLY GLOBAL SECURITY &amp; SAFETY SNAPSHOT FOR TRAVELERS"}
TOP = {"both": "Weekly health & travel security snapshot", "health": "Weekly health snapshot", "security": "Weekly travel security snapshot"}


def mark_size(mark):
    """Taille du monogramme : « H&S » remplit déjà le carré, une lettre seule doit être plus grande."""
    return ' style="font-size:1.5em"' if len(mark) == 1 else ""


def footer(edition):
    word = "week" if days(edition) == 7 else "period"
    return lang.tr(f"Evidence freeze {nice_date(edition['freeze'])}, {edition['freeze'][11:16]} UTC | Reporting {word} "
                   f"{nice_date(edition['week_start'])} – {nice_date(edition['week_end'])} | Drafted with AI, sources in the evidence annex")


def _domain(u):
    return urlparse(u).netloc.replace("www.", "") if u.startswith("http") else u


def _source_kind(ref):
    who = f"{ref.get('publisher', '')} {ref.get('issuer', '')}"
    if "angor" in who.lower():
        return "radar", "angor"
    return ("building", "") if OFFICIAL.search(who) else ("news", "press")


# ------------------------------------------------------------------ pages
def cover(edition, settings, n):
    brand, date = settings.get("brand", "Health & Security Radar"), nice_date(edition["week_end"])
    mark = settings.get("mark", "H&S")
    stats = [("alert", n["red"], "Critical", "red"), ("flag", n["orange"], "Heightened", "orange"),
             ("eye", n["yellow"], "On the radar", "yellow"), ("check", len(edition["closures"]), "Closures", "green"),
             ("globe", len(edition["regions"]), "Regions covered", None), ("doc", len(edition["refs"]), "Dated sources", None)]
    tiles = "".join(f'<div class="stat {f"p-{p}" if p else ""}">{svg(i)}<div><b>{v}</b><span>{t}</span></div></div>'
                    for i, v, t, p in stats)
    legend = "".join(f'<span>{chip_prio({"pr": k})}</span>' for k in PRIORITIES)
    legend += '<span class="sep"></span>' + "".join(f'<span class="d d-{d}">{svg(domain_icon(d))}{DOMAIN_NAME[d]}</span>'
                                                    for d in ("H", "S", "HS"))
    regs = []
    for r in edition["regions"]:
        dots = "".join(f'<i class="p-{c["pr"]}"></i>' for c in sorted(r["cards"], key=lambda c: PRIORITIES.index(c["pr"]))[:8])
        regs.append(f'<a class="tile" href="#r{r["code"]}"><span class="code">{r["code"]}</span>{e(r["name"])}'
                    f'<span class="dots">{dots}</span></a>')
    regs.append(f'<a class="tile" href="#watch"><span class="code">{svg("eye")}</span>Watchlist and agenda<span></span></a>')
    regs.append(f'<a class="tile" href="#sources"><span class="code">{svg("doc")}</span>Evidence annex<span></span></a>')
    return f'''<section class="cover" id="map">
<div class="ctop"><div class="brand"><div class="mark"{mark_size(mark)}>{e(mark)}</div><div><h1>{e(brand.upper())}</h1>
<p>{e(settings.get("tagline", ""))}</p></div></div>
<div class="cdate"><b>{e(date)}</b><span>{SNAPSHOT[theme(edition)]}</span>
<span>{"WEEK" if days(edition) == 7 else "PERIOD"} {e(nice_date(edition["week_start"]))} – {e(date)}</span></div></div>
<div class="stats">{tiles}</div>
{map_html(edition)}
<div class="legend">{legend}<span class="r">NUMBERS = 60-SECOND READ · TAP A PIN OR A REGION</span></div>
<div class="tiles">{"".join(regs)}</div></section>'''


def brief_page(edition, settings, idx):
    items = []
    for n, i in enumerate(edition["brief"], 1):
        c = idx.get(i)
        if not c:
            continue
        reg = next((r["name"] for r in edition["regions"] if r["code"] == c["r"]), "")
        items.append(f'''<a class="bi p-{c["pr"]}" href="#{e(c["id"])}"><div class="big"><span class="num">{n}</span>{svg(hazard(c))}</div>
<div class="k">{chip_prio(c)}{chip_dom(c["d"])}<span class="chip line">{e(reg)}</span></div>
<div class="t"><span>{e(c["place"].split("(")[0].strip())}</span> · {e(c["head"])}</div>
<div class="do">{svg("traveler")}<div>{e(first_sentence(c["trav"]))}</div></div>
<div class="do">{svg("desk")}<div>{e(first_sentence(c["desk"]))}</div><div></div>
<div class="go">OPEN ENTRY {e(c["id"])} →</div></div></a>''')
    prio_rows = "".join(f'<div class="row">{chip_prio({"pr": k})}<span>{KEY[k]}</span></div>' for k in PRIORITIES)
    dom_rows = "".join(f'<div class="row i d-{d}">{svg(domain_icon(d))}<span><b>{DOMAIN_NAME[d]}.</b> {t}</span></div>'
                       for d, t in (("H", "Disease, environment, care and medicines."),
                                    ("S", "Conflict, attacks, unrest, crime, borders, airspace, outages."),
                                    ("HS", "A security event that degrades medical care or evacuation.")))
    ev_rows = "".join(f'<div class="row e">{evidence(t)}</div>' for t in ("Confirmed — the official issuer itself",
                                                                         "Corroborated — two independent sources",
                                                                         "Early signal — one report", "Disputed — contested or denied"))
    adv = ('<div class="row"><span class="ex"><span class="adv l1"><i>US</i><b>1</b></span><span class="adv l2"><i>UK</i><b>2</b>'
           '</span><span class="adv l2 part"><i>FR</i><b>2</b><b class="z l4">4</b></span><span class="adv l4"><i>DE</i><b>4</b>'
           '</span></span><span>Official travel advice, 1 (normal precautions) to 4 (do not travel), for the whole country; '
           'a second figure is the level of the most sensitive areas; * = parts of the country.</span></div>')
    return f'''<section class="pg" id="brief">{sechead("THE 60-SECOND READ", settings.get("brand", ""))}
<h1>Before you land.</h1>
<p class="lede">The developments most likely to change a travel approval, an itinerary or an assistance decision this week,
with the first thing to do. Numbers match the cover map. Colors are editorial priorities, not countrywide risk grades;
no entry is not an all-clear. Candidates come from Angor Intelligence; every entry is checked against named, dated sources.</p>
<div class="brief">{"".join(items) or '<p class="note">No critical or heightened entry in this edition.</p>'}</div>
<div class="key"><div><h4>Priority</h4>{prio_rows}</div><div><h4>Domain</h4>{dom_rows}<h4 style="margin-top:2mm">In each entry</h4>
<div class="row i">{svg("traveler")}<span>What the traveler does.</span></div>
<div class="row i">{svg("desk")}<span>What the travel manager or
assistance desk verifies.</span></div></div><div><h4>Evidence</h4>{ev_rows}<h4 style="margin-top:2mm">Official advice</h4>{adv}</div></div>
</section>'''


COMPACT_MODES = ("calm_regions", "low_priority", "off")
MAJOR = ("red", "orange")


def compact_mode(settings):
    """Mode des fiches réduites (config/radar.json, layout.compact) : calm_regions (défaut), low_priority ou off."""
    mode = ((settings or {}).get("layout") or {}).get("compact", "calm_regions")
    return mode if mode in COMPACT_MODES else "calm_regions"


def is_calm(r):
    """Région calme : aucune fiche rouge ni orange cette semaine."""
    return not any(c["pr"] in MAJOR for c in r.get("cards", []))


def region_layout(r, mode):
    """(fiches dans l'ordre d'affichage, nombre de fiches complètes en tête ; les suivantes sont réduites).
    calm_regions : toutes les fiches d'une région calme sont réduites. low_priority : en plus, dans les autres régions, les
    fiches jaunes, vertes et grises passent après les rouges et oranges, en format réduit (tri stable : l'ordre de la
    rédaction est conservé à priorité égale). La numérotation suit l'ordre d'affichage (liste, carte et fiches)."""
    cards = list(r.get("cards", []))
    if mode == "off":
        return cards, len(cards)
    if is_calm(r):
        return cards, 0
    if mode == "low_priority":
        cards.sort(key=lambda c: c["pr"] not in MAJOR)
        return cards, sum(1 for c in cards if c["pr"] in MAJOR)
    return cards, len(cards)


def card_compact(c, n, advisories):
    """Fiche réduite (deux par ligne) : mêmes informations, en lignes courtes ; consignes voyageur et desk sans encadré."""
    chips = advisory_chips(c, advisories)
    note = c["adv"] if not chips and c["adv"] not in ("None", "") else ""
    adv = chips + (f'<span class="advnote">{e(first_sentence(note, 70))}</span>' if note else "")
    x = f'<span class="x">{e(c["x"])}</span>' if c.get("x") else ""
    return f'''<article class="card cc p-{c["pr"]}" id="{e(c["id"])}">
<div class="rail"><span class="n">{n}</span>{svg(hazard(c))}</div><div class="cm">
<div class="kick">{chip_prio(c)}<span class="chip line">{e(c["life"])}</span>{chip_dom(c["d"])}<span class="id">{e(c["id"])}</span></div>
<div class="place">{svg("pin")}{e(c["place"])}</div><div class="head">{e(c["head"])}</div>
<div class="mini"><span>{svg("calendar")}{e(c["date"])}</span><span class="ev">{evidence(c["ev"])}</span>{adv}</div>
<div class="txt">{svg("bolt")}<div><b>Changed.</b> {e(c["changed"])}</div></div>
<div class="txt">{svg("target")}<div><b>Why.</b> {e(c["why"])}</div></div>
<div class="txt do">{svg("traveler")}<div><b>Traveler.</b> {e(c["trav"])}</div></div>
<div class="txt do">{svg("desk")}<div><b>Desk.</b> {e(c["desk"])}</div></div>
<div class="cf">{svg("link")}Sources {_refs(c["refs"]) or "—"}{x}</div></div></article>'''


def region_page(r, edition, brand, nxt, mode="calm_regions"):
    cards, full = region_layout(r, mode)
    calm = mode != "off" and is_calm(r)
    counts = "".join(f'<span class="chip prio p-{p}">{sum(1 for c in cards if c["pr"] == p)} {LABEL[p]}</span>'
                     for p in PRIORITIES if any(c["pr"] == p for c in cards))
    gap = (f'<div class="gapnote">{svg("info")}Coverage was incomplete for this region this week: absence of entries is not an '
           'all-clear.</div>') if r.get("coverage") != "full" else ""
    adv = edition.get("advisories") or {}
    big = "".join(card_html(c, n, adv) for n, c in enumerate(cards[:full], 1))
    small = "".join(card_compact(c, n, adv) for n, c in enumerate(cards[full:], full + 1))
    grid = f'<div class="cgrid">{small}</div>' if small else ""
    what = theme(edition)
    assess = "".join([f'<div class="ra d-H">{svg("health")}<div><b>Health</b><span>{e(r["health"])}</span></div></div>' if what != "security" else "",
                      f'<div class="ra d-S">{svg("security")}<div><b>Security and mobility</b><span>{e(r["security"])}</span></div></div>'
                      if what != "health" else ""])
    nav = f'<div class="nav2"><a href="#map">{svg("globe")}BACK TO MAP</a><a href="{nxt}">NEXT SECTION{svg("arrow")}</a></div>'
    title = f'<span class="code">{r["code"]}</span><h1>{e(r["name"])}</h1>'
    if calm:
        quiet = f'<span class="quiet">{svg("check")}No critical or heightened entry this week</span>'
        return (f'<section class="reg calm" id="r{r["code"]}"><div class="chead"><div class="rtitle">{title}{quiet}'
                f'<div class="counts">{counts}</div></div><div class="rtop"><div class="assess">{assess}</div>'
                f'{region_map(r["code"], cards)}</div>{gap}</div>{grid}{nav}</section>')
    glance = "".join(f'<a href="#{e(c["id"])}" class="p-{c["pr"]}"><span class="num">{n}</span>{svg(hazard(c))}'
                     f'<span><b>{e(c["place"].split("(")[0].strip())}</b> · {e(first_sentence(c["head"], 90))}</span></a>'
                     for n, c in enumerate(cards, 1))
    more = (f'<div class="also">{svg("eye")}Also on the radar · short format</div>') if small and big else ""
    return f'''<section class="reg" id="r{r["code"]}">{sechead(f"REGION {r['code']} · {len(cards)} ENTRIES", brand)}
<div class="rtitle">{title}<div class="counts">{counts}</div></div>
<div class="rtop"><div class="assess">{assess}
<div class="glance">{glance}</div></div>{region_map(r["code"], cards)}</div>{gap}{big}{more}{grid}
{nav}</section>'''


NOTHING = '<tr><td></td><td colspan="{}">Nothing to report.</td></tr>'


def watch_page(edition, idx, brand):
    def link(i, text):
        return f'<a href="#{e(i)}">{e(text)}</a>' if i in idx else e(text)
    watch = "".join(f'<tr><td class="ico">{svg("eye")}</td><td>{link(w["id"], w["event"])}</td><td>{e(w["last_verified"])}</td>'
                    f'<td>{e(w["uncertainty"])}</td><td><div class="trig">{svg("alert")}<span>{e(w["trigger"])}</span></div></td></tr>'
                    for w in edition["watch"]) or NOTHING.format(5)
    rows = []
    for a in edition["ahead"]:
        m = re.match(r"(\d{1,2}) (\w{3})", a["date"])
        dt = f"<b>{m[1]}</b>{m[2].upper()}" if m else e(a["date"])
        rows.append(f'<div class="day"><div class="dt">{dt}</div><div class="tx"><b>{e(a["place"])}</b>'
                    f'{link(a["id"], a["text"])}</div></div>')
    clos = "".join(f'<tr><td class="ico">{svg("check")}</td><td>{link(c["id"], c["event"])}</td><td>{e(c["declared"])}</td>'
                   f'<td>{e(c["shown_as"])}</td><td>{_refs([c["ref"]] if c.get("ref") else [])}</td></tr>' for c in edition["closures"]) or NOTHING.format(5)
    return f'''<section class="pg" id="watch">{sechead("WATCHLIST · AGENDA · CLOSURES", brand)}
<h1>The story does not end on Sunday.</h1>
<p class="lede">Older events stay visible until the evidence supports a change. Each row names what would make us reassess.</p>
<h2>{svg("eye")}Events we keep watching</h2>
<table><thead><tr><th></th><th>Event</th><th>Last verified</th><th>Remaining uncertainty</th><th>Reassess if</th></tr></thead>
<tbody>{watch}</tbody></table>
<h2>{svg("calendar")}Next seven days and beyond</h2><div class="ahead">{"".join(rows) or "<p>Nothing to report.</p>"}</div>
<h2>{svg("check")}Closures</h2><table class="closed"><thead><tr><th></th><th>Event</th><th>Declared by and when</th><th>Shown as</th>
<th>Source</th></tr></thead><tbody>{clos}</tbody></table>
<p class="note" style="margin-top:2mm">A closure applies only to the named event. Falling counts, a quiet week or an expired page are
not treated as closures.</p></section>'''


def sources_page(edition, brand):
    items = []
    for k, v in edition["refs"].items():
        icon, cls = _source_kind(v)
        issuer = f" / {e(v['issuer'])}" if v.get("issuer") and v["issuer"] != v["publisher"] else ""
        items.append(f'<div class="src" id="{e(k)}">{svg(icon, "ic " + cls)}<div><span class="rid">{e(k)}</span>'
                     f'<a class="ti" href="{e(v["url"])}">{e(v["title"] or v["url"])}</a><span class="mt">{e(v["publisher"])}{issuer}'
                     f' · {e(v["date"])} · {e(_domain(v["url"]))}</span><span class="mt">Supports: {e(v["supports"] or "—")}</span></div></div>')
    return f'''<section class="pg" id="sources">{sechead("EVIDENCE ANNEX", brand)}
<h1>Evidence you can open.</h1>
<p class="lede">Every entry links here. Dates distinguish publication from the period described; where only a headline was
reviewed, the note says so.</p>
<div class="srckey"><span>{svg("building")}Official issuer</span><span>{svg("news")}Press or analysis</span>
<span>{svg("radar")}Angor collection item</span></div>
<div class="cols">{"".join(items)}</div></section>'''


def fonts_css():
    """Police Inter intégrée en data URI (le PDF ne dépend d'aucune police installée)."""
    out = []
    for weight, name in ((400, "Regular"), (600, "SemiBold"), (700, "Bold"), (800, "ExtraBold")):
        p = HERE / "fonts" / f"Inter-{name}.woff2"
        if p.exists():
            data = base64.b64encode(p.read_bytes()).decode()
            out.append(f"@font-face{{font-family:Inter;font-weight:{weight};src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return "\n".join(out)


def start(edition, settings):
    """Langue, durée et monogramme de l'édition à mettre en page (v0.211) ; anglais et « H&S » par défaut."""
    lang.use((edition.get("options") or {}).get("lang", "en"), days(edition))
    MARK.set(settings.get("mark", "H&S"))


def styles(edition, settings):
    head = f"{settings.get('brand', 'Health & Security Radar').upper()} · {nice_date(edition['week_end'])}"
    css = (HERE / "print.css").read_text(encoding="utf-8")
    return fonts_css() + "\n" + css.replace("__TOP__", lang.tr(TOP[theme(edition)])).replace("__FOOT__", footer(edition).replace('"', "'")) \
        .replace("__HEAD__", head.replace('"', "'"))


def build_html(edition, settings):
    start(edition, settings)
    brand = settings.get("brand", "Health & Security Radar")
    n, idx = ed.counts(edition), ed.card_index(edition)
    regs = edition["regions"]
    mode = compact_mode(settings)
    pages = [region_page(r, edition, brand, f"#r{regs[i + 1]['code']}" if i + 1 < len(regs) else "#watch", mode)
             for i, r in enumerate(regs)]
    body = lang.page(f'''{cover(edition, settings, n)}
{brief_page(edition, settings, idx)}
{"".join(pages)}
{watch_page(edition, idx, brand)}
{sources_page(edition, brand)}''')
    return f'''<!doctype html><html lang="{lang.current()}"><head><meta charset="utf-8"><title>{e(brand)} – {e(nice_date(edition["week_end"]))}</title>
<style>{styles(edition, settings)}</style></head><body>
{body}
</body></html>'''


# ------------------------------------------------------------------ production
def chrome():
    """Chemin de Chrome / Chromium / Edge, ou None."""
    custom = os.environ.get("RADAR_CHROME")
    if custom and Path(custom).exists():
        return custom
    for p in CHROME_PATHS:
        found = shutil.which(p) or (p if Path(p).exists() else None)
        if found:
            return found
    return None


def _run_chrome(args, log):
    exe = chrome()
    if not exe:
        log("✘ Radar : Chrome introuvable (variable RADAR_CHROME) – PDF et carte non produits")
        return False
    with tempfile.TemporaryDirectory() as profile:
        cmd = [exe, "--headless=new", "--disable-gpu", "--no-sandbox", f"--user-data-dir={profile}", *args]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if r.returncode:
        log(f"✘ Radar : Chrome a échoué ({r.returncode}) {r.stderr[-300:]}")
    return r.returncode == 0


def write_all(edition, settings, folder, log=print):
    """Écrit radar.html, radar.pdf et map.png dans `folder`. Renvoie {nom: chemin} des fichiers produits."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out = {"html": folder / "radar.html"}
    out["html"].write_text(build_html(edition, settings), encoding="utf-8")
    pdf = folder / "radar.pdf"
    if _run_chrome(["--no-pdf-header-footer", "--virtual-time-budget=5000", f"--print-to-pdf={pdf}",
                    out["html"].resolve().as_uri()], log) and pdf.exists():
        out["pdf"] = pdf
    mpage = folder / "map.html"
    mpage.write_text(f'<!doctype html><meta charset="utf-8"><style>{styles(edition, settings)} body{{margin:0;width:1032px}} '
                     f'.map{{margin:0;border-radius:0}}</style>{map_html(edition)}', encoding="utf-8")
    png = folder / "map.png"
    if _run_chrome(["--hide-scrollbars", "--window-size=1032,407", "--force-device-scale-factor=2", "--virtual-time-budget=3000",
                    f"--screenshot={png}", mpage.resolve().as_uri()], log) and png.exists():
        out["png"] = png
    mpage.unlink(missing_ok=True)
    return out
