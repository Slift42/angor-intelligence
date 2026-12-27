"""Version Word (.docx, format ouvert Office Open XML / ISO 29500) du Radar, éditable dans Word, LibreOffice ou Google Docs.

Écrite avec la seule bibliothèque standard (zipfile + XML) pour ne pas ajouter de dépendance au robot. Même contenu et même
logique de lecture que le PDF (v2) : couverture avec la carte (map.png de render.py), 60-second read numéroté, régions
ouvertes par la synthèse santé / sûreté et la liste « en un coup d'œil », fiches réduites sur deux colonnes pour les
régions calmes (config/radar.json, layout.compact), fiches avec étiquette de priorité, faits clés en
tableau (date, preuve, avis officiels par pays émetteur), encadré d'actions voyageur / desk teinté, suivi, agenda, clôtures,
annexe des sources par type d'émetteur. Liens internes (signets) et externes cliquables.
Entrée : l'édition (veille/radar/edition.py). Sortie : un fichier .docx.
"""
import re
import zipfile
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from . import edition as ed
from . import lang
from .pack import zones
from .checks import PRIORITIES
from .render import (COL, DOMAIN_NAME, EVIDENCE, ISSUERS, LABEL, NOTICE_WORDS, _source_kind, compact_mode, days,
                     first_sentence, footer, is_calm, nice_date, region_layout, start, theme)

NAVY, GREY, PANEL, LINE = "0B1C56", "5A6278", "F4F6FB", "DDE3EE"
TINT = {"red": "FDECEF", "orange": "FFF2E5", "yellow": "FFF8DC", "green": "E8F5EC", "gray": "EEF0F5"}
ON = {"yellow": "2D2300"}
LEVEL = {1: "4F9A63", 2: "B08400", 3: "E06A00", 4: "C8102E"}
DOMAIN_MARK = {"H": "✚", "S": "◆", "HS": "✚◆", "G": "ⓘ"}
KIND = {"building": "Official", "news": "Press", "radar": "Angor"}
LOCALE = {"en": "en-US", "fr": "fr-FR", "es": "es-ES"}
FULL = 10430   # largeur utile d'une page A4 portrait, en vingtièmes de point
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')


def x(s):
    return escape(str(s or ""), {'"': "&quot;"})


def hexcol(pr):
    return COL[pr][1:].upper()


class Doc:
    """Accumulateur de paragraphes et de tableaux WordprocessingML, avec liens externes numérotés et signets."""

    def __init__(self):
        self.body, self.links, self.bm = [], [], 0

    def run(self, text, bold=False, color=None, size=None, italic=False, shade=None, caps=False):
        props = ("<w:b/>" if bold else "") + ("<w:i/>" if italic else "") + ("<w:caps/>" if caps else "") \
            + (f'<w:color w:val="{color}"/>' if color else "") + (f'<w:sz w:val="{int(size * 2)}"/>' if size else "") \
            + (f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>' if shade else "")
        return f'<w:r><w:rPr>{props}</w:rPr><w:t xml:space="preserve">{x(lang.tr(str(text or "")))}</w:t></w:r>'

    def link(self, text, url=None, anchor=None, color="1D3FB8", bold=False, size=None):
        r = self.run(text, bold=bold, color=color, size=size)
        if anchor:
            return f'<w:hyperlink w:anchor="{x(anchor)}">{r}</w:hyperlink>'
        self.links.append(url)
        return f'<w:hyperlink r:id="rLink{len(self.links)}">{r}</w:hyperlink>'

    def ppr(self, border=None, before=0, after=60, page_break=False, keep=False, indent=0, align=None):
        return ("<w:keepNext/>" if keep else "") + ("<w:pageBreakBefore/>" if page_break else "") \
            + (f'<w:pBdr><w:left w:val="single" w:sz="24" w:space="6" w:color="{border}"/></w:pBdr>' if border else "") \
            + f'<w:spacing w:before="{before}" w:after="{after}"/>' + (f'<w:ind w:left="{indent}"/>' if indent else "") \
            + (f'<w:jc w:val="{align}"/>' if align else "")

    def p(self, runs, bookmark=None, **kw):
        """Paragraphe XML (non ajouté) : sert dans les cellules de tableau."""
        inner = "".join(runs) if isinstance(runs, list) else runs
        if bookmark:
            self.bm += 1
            inner = f'<w:bookmarkStart w:id="{self.bm}" w:name="{x(bookmark)}"/>{inner}<w:bookmarkEnd w:id="{self.bm}"/>'
        return f"<w:p><w:pPr>{self.ppr(**kw)}</w:pPr>{inner}</w:p>"

    def para(self, runs, bookmark=None, **kw):
        self.body.append(self.p(runs, bookmark, **kw))

    def table(self, rows, widths, head=None, borders=True, indent=0, keep=False):
        """rows : listes de cellules ; une cellule = texte, liste de paragraphes XML, ou dict {p: [...], fill: "RRGGBB",
        left: "RRGGBB" (bordure gauche épaisse, pour les fiches réduites)}."""
        def cell(c, w, header=False):
            fill = c.get("fill") if isinstance(c, dict) else (PANEL if header else None)
            body = c.get("p") if isinstance(c, dict) else c
            if isinstance(body, str):
                body = [self.p(self.run(body, bold=header, size=6.8 if header else 8, color=GREY if header else None,
                                        caps=header), after=0, keep=keep)]
            left = c.get("left") if isinstance(c, dict) else None
            tcpr = f'<w:tcW w:w="{w}" w:type="dxa"/>' \
                + (f'<w:tcBorders><w:left w:val="single" w:sz="36" w:color="{left}"/></w:tcBorders>' if left else "") \
                + (f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if fill else "")
            return f'<w:tc><w:tcPr>{tcpr}</w:tcPr>{"".join(body)}</w:tc>'
        trs = [f'<w:tr><w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>{"".join(cell(h, w, True) for h, w in zip(head, widths))}</w:tr>'] \
            if head else []
        trs += [f'<w:tr><w:trPr><w:cantSplit/></w:trPr>{"".join(cell(c, w) for c, w in zip(r, widths))}</w:tr>' for r in rows]
        if not trs:
            return      # un tableau sans ligne rend le fichier illisible dans Word
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
        lines = "".join(f'<w:{s} w:val="single" w:sz="4" w:color="{LINE}"/>' for s in ("top", "bottom", "insideH")) if borders \
            else "".join(f'<w:{s} w:val="nil"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
        self.body.append(f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:tblInd w:w="{indent}" w:type="dxa"/>'
                         f'<w:tblBorders>{lines}</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="50" '
                         f'w:type="dxa"/><w:left w:w="90" w:type="dxa"/><w:bottom w:w="50" w:type="dxa"/><w:right w:w="90" '
                         f'w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>{grid}'
                         f'</w:tblGrid>{"".join(trs)}</w:tbl>')

    def image(self, rid, cx, cy):
        return (f'<w:r><w:drawing><wp:inline><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="1" name="map"/>'
                f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
                f'<pic:nvPicPr><pic:cNvPr id="1" name="map.png"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill>'
                f'<a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm>'
                f'<a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
                f'</pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')

    def section(self, landscape):
        w, h = (16838, 11906) if landscape else (11906, 16838)
        orient = ' w:orient="landscape"' if landscape else ""
        return (f'<w:sectPr><w:footerReference w:type="default" r:id="rFoot"/><w:pgSz w:w="{w}" w:h="{h}"{orient}/>'
                f'<w:pgMar w:top="680" w:right="737" w:bottom="794" w:left="737" w:header="0" w:footer="400" w:gutter="0"/>'
                f'</w:sectPr>')


# ------------------------------------------------------------------ éléments
def tag(doc, pr, text=None, size=7):
    """Étiquette de priorité : texte blanc (ou foncé sur jaune) sur fond de la couleur de priorité."""
    return doc.run(f" {text or LABEL[pr]} ", bold=True, color=ON.get(pr, "FFFFFF"), size=size, shade=hexcol(pr))


def label(doc, text):
    return doc.run(text, bold=True, color=GREY, size=6.5, caps=True)


def advisory_runs(doc, card, advisories):
    runs = []
    for iso in card.get("iso") or []:
        by = advisories.get(iso) or {}
        chips = [(short, by[issuer]) for issuer, short in ISSUERS if by.get(issuer) and by[issuer][0]]
        if not chips:
            continue
        if len(card.get("iso") or []) > 1:
            runs.append(doc.run(f"{iso}: ", bold=True, color=NAVY, size=7.5))
        for short, row in chips:
            lvl, mx = zones(row)
            star = "*" if len(row) > 5 and row[5] else ""
            runs.append(doc.run(f"{short}\u00a0", bold=True, color=GREY, size=7.5))     # espaces insécables : pas de coupure
            runs.append(doc.run(f"\u00a0{lvl}{'' if mx > lvl else star}\u00a0", bold=True, color="FFFFFF", size=7.5,
                                shade=LEVEL.get(lvl, GREY)))
            if mx > lvl:   # niveau des zones les plus sensibles, à part (jamais présenté comme celui du pays)
                runs.append(doc.run(f"\u00a0{mx}*\u00a0", bold=True, color="FFFFFF", size=7.5, shade=LEVEL.get(mx, GREY)))
            runs.append(doc.run("  ", size=7.5))
    return runs


def _card(doc, c, n, advisories):
    col = hexcol(c["pr"])
    doc.para([tag(doc, c["pr"]), doc.run(f"  {lang.tr(c['life']).upper()}", bold=True, color=GREY, size=7),
              doc.run(f"   {DOMAIN_MARK[c['d']]} {DOMAIN_NAME[c['d']].upper()}", bold=True, color=NAVY, size=7),
              doc.run(f"   #{n} · {c['id']}", color=GREY, size=7)],
             bookmark=c["id"], border=col, before=200, after=20, keep=True)
    doc.para(doc.run(c["place"], bold=True, color=GREY, size=7.5, caps=True), border=col, after=0, keep=True)
    doc.para(doc.run(c["head"], bold=True, color=NAVY, size=11.5), border=col, after=60, keep=True)
    adv = advisory_runs(doc, c, advisories)
    notice = c["adv"] if (not adv or NOTICE_WORDS.search(c["adv"] or "")) and c["adv"] not in ("None", "") else ""
    adv_ps = ([doc.p(adv, after=0, keep=True)] if adv else []) + \
        ([doc.p(doc.run(notice, color=GREY, size=7), after=0, keep=True)] if notice else []) or [doc.p(doc.run("None", size=8), after=0)]
    doc.table([[[doc.p(doc.run(c["date"], size=8), after=0, keep=True)], [doc.p(doc.run(evidence_text(c["ev"]), size=8), after=0, keep=True)], adv_ps]],
              [2600, 3300, 4290], head=["When", "Evidence", "Official advice"], indent=200, keep=True)
    doc.para([doc.run("▸ What changed. ", bold=True, color=NAVY), doc.run(c["changed"])], before=80, after=40, indent=200)
    doc.para([doc.run("▸ Why it matters. ", bold=True, color=NAVY), doc.run(c["why"])], after=60, indent=200)
    def box(title, text):
        return {"fill": TINT[c["pr"]], "p": [doc.p(label(doc, title), after=20, keep=True), doc.p(doc.run(text, size=8.5), after=0)]}
    doc.table([[box("Traveler", c["trav"]), box("Travel manager & assistance desk", c["desk"])]], [5095, 5095], borders=False,
              indent=200)
    refs = [doc.run("Sources: ", color=GREY, size=7)]
    for r in c["refs"]:
        refs += [doc.link(r, anchor=r, size=7, bold=True), doc.run(" ", size=7)]
    if c.get("x"):
        refs.append(doc.run(f"   {c['x']}", italic=True, color=GREY, size=7))
    doc.para(refs, before=40, after=60, indent=200)


def evidence_text(text):
    """« Confirmed (WHO) » avec le premier mot dans la langue de l'édition ; le détail est déjà écrit dans cette langue."""
    key = next((k[2] for k in EVIDENCE if (text or "").lower().startswith(k[0])), "")
    return lang.tr(key) + text[len(key):] if key else text


def evidence_label(text):
    """Libellé court de preuve (Confirmed, Corroborated…) pour les fiches réduites ; le détail reste dans la fiche complète."""
    low = (text or "").lower()
    key = next((k for k in EVIDENCE if low.startswith(k[0])), None)
    return key[2] if key else first_sentence(text.split("(")[0].strip(), 40)


def _compact(doc, c, n, advisories):
    """Fiche réduite : paragraphes d'une cellule (deux fiches par ligne de tableau)."""
    adv = advisory_runs(doc, c, advisories)
    if not adv and c["adv"] not in ("None", ""):
        adv = [doc.run(first_sentence(c["adv"], 70), color=GREY, size=6.5)]
    sep = doc.run("  ·  ", color=GREY, size=6.5)
    out = [doc.p([tag(doc, c["pr"], size=6), doc.run(f"  {lang.tr(c['life']).upper()}", bold=True, color=GREY, size=6),
                  doc.run(f"  {DOMAIN_MARK[c['d']]} {DOMAIN_NAME[c['d']].upper()}", bold=True, color=NAVY, size=6),
                  doc.run(f"  #{n} · {c['id']}", color=GREY, size=6)], bookmark=c["id"], after=20),
           doc.p(doc.run(c["place"], bold=True, color=GREY, size=6.5, caps=True), after=0),
           doc.p(doc.run(c["head"], bold=True, color=NAVY, size=9), after=40),
           doc.p([doc.run(c["date"], size=6.5), sep, doc.run(evidence_label(c["ev"]), bold=True, size=6.5)]
                 + ([sep] + adv if adv else []), after=40)]
    for title, k in (("▸ Changed. ", "changed"), ("▸ Why. ", "why"), ("Traveler. ", "trav"), ("Desk. ", "desk")):
        out.append(doc.p([doc.run(title, bold=True, color=NAVY, size=7.5), doc.run(c[k], size=7.5)], after=30))
    refs = [doc.run("Sources: ", color=GREY, size=6.5)]
    for r in c["refs"]:
        refs += [doc.link(r, anchor=r, size=6.5, bold=True), doc.run(" ", size=6.5)]
    if c.get("x"):
        refs.append(doc.run(f"   {c['x']}", italic=True, color=GREY, size=6.5))
    out.append(doc.p(refs, after=0))
    return {"p": out, "left": hexcol(c["pr"])}


def _compact_grid(doc, cards, first, advisories):
    """Fiches réduites sur deux colonnes (numérotées à partir de `first`)."""
    cells = [_compact(doc, c, n, advisories) for n, c in enumerate(cards, first)]
    rows = [[cells[i], "", cells[i + 1] if i + 1 < len(cells) else ""] for i in range(0, len(cells), 2)]
    for row in rows:
        doc.table([row], [5100, 230, 5100], borders=False)
        doc.para(doc.run("", size=4), after=0)


def _cover(doc, edition, settings, n, map_png):
    brand, date = settings.get("brand", "Health & Security Radar"), nice_date(edition["week_end"])
    doc.para([doc.run(f" {settings.get('mark', 'H&S')} ", bold=True, color="FFFFFF", size=14, shade=NAVY), doc.run(f"  {brand.upper()}", bold=True,
                                                                                         color=NAVY, size=22)],
             bookmark="map", after=0)
    doc.para([doc.run(settings.get("tagline", ""), size=11), doc.run(f"     {date}", bold=True, color=NAVY, size=12),
              doc.run(f"   ·   {'week' if days(edition) == 7 else 'period'} {nice_date(edition['week_start'])} – {date}", color=GREY, size=8)], after=80)
    stats = [(n["red"], "Critical", "red"), (n["orange"], "Heightened", "orange"), (n["yellow"], "On the radar", "yellow"),
             (len(edition["closures"]), "Closures", "green"), (len(edition["regions"]), "Regions", None), (len(edition["refs"]), "Sources", None)]
    doc.table([[{"fill": PANEL, "p": [doc.p([doc.run(str(v), bold=True, color=hexcol(p) if p else NAVY, size=16)], after=0, align="center"),
                                      doc.p(label(doc, t), after=0, align="center")]} for v, t, p in stats]],
              [2560] * 6, borders=False)
    if map_png:
        doc.para(doc.image("rMap", 9_700_000, int(9_700_000 * 407 / 1032)), before=80, after=40)
    doc.para([tag(doc, k) for k in PRIORITIES] + [doc.run("   Numbers on the map = 60-second read", color=GREY, size=7)], after=60)
    cells = []
    for r in edition["regions"]:
        cells.append({"fill": PANEL, "p": [doc.p([doc.run(f" {r['code']} ", bold=True, color="FFFFFF", size=7.5, shade=NAVY),
                                                  doc.run("  "), doc.link(r["name"], anchor=f"r{r['code']}", color=NAVY, size=8, bold=True),
                                                  doc.run(f"  ({len(r['cards'])})", color=GREY, size=7)], after=0)]})
    rows = [cells[i:i + 4] + [""] * (4 - len(cells[i:i + 4])) for i in range(0, len(cells), 4)]
    doc.table(rows, [3840] * 4, borders=False)
    doc.body.append(f"<w:p><w:pPr>{doc.section(True)}</w:pPr></w:p>")


def _brief(doc, edition, idx):
    doc.para(doc.run("Before you land.", bold=True, color=NAVY, size=22), bookmark="brief", after=40)
    doc.para(doc.run("The developments most likely to change a travel approval, an itinerary or an assistance decision this "
                     "week, with the first thing to do. Numbers match the cover map.", size=9.5, color=GREY), after=120)
    if not edition["brief"]:
        doc.para(doc.run("No critical or heightened entry in this edition.", size=9.5))
    for num, i in enumerate(edition["brief"], 1):
        c = idx.get(i)
        if not c:
            continue
        reg = next((r["name"] for r in edition["regions"] if r["code"] == c["r"]), "")
        left = {"fill": hexcol(c["pr"]), "p": [doc.p(doc.run(str(num), bold=True, color=ON.get(c["pr"], "FFFFFF"), size=18),
                                                       after=0, align="center")]}
        right = [doc.p([tag(doc, c["pr"], size=6.5), doc.run(f"  {DOMAIN_MARK[c['d']]} {DOMAIN_NAME[c['d']]} · {reg}", color=GREY,
                                                             size=7, bold=True)], after=20, keep=True),
                 doc.p([doc.run(f"{c['place'].split('(')[0].strip()} · ", bold=True, color=GREY, size=9),
                        doc.link(c["head"], anchor=c["id"], color=NAVY, bold=True, size=9.5)], after=30, keep=True),
                 doc.p([doc.run("Traveler: ", bold=True, color=NAVY, size=8), doc.run(first_sentence(c["trav"]), size=8)], after=0,
                       keep=True),
                 doc.p([doc.run("Desk: ", bold=True, color=NAVY, size=8), doc.run(first_sentence(c["desk"]), size=8)], after=0)]
        doc.table([[left, {"p": right}]], [700, 9730], indent=0)
        doc.para("", after=60)


def _region(doc, r, advisories, mode="calm_regions", what="both"):
    cards, full = region_layout(r, mode)
    calm = mode != "off" and is_calm(r)
    title = [doc.run(f" {r['code']} ", bold=True, color="FFFFFF", size=13 if calm else 16, shade=NAVY),
             doc.run(f"  {r['name']}", bold=True, color=NAVY, size=16 if calm else 20)]
    if calm:
        title.append(doc.run("    ✓ No critical or heightened entry this week", bold=True, color=hexcol("green"), size=7))
    doc.para(title, page_break=not calm, before=360 if calm else 0, bookmark=f"r{r['code']}", after=40, keep=True)
    doc.para([tag(doc, p, f"{sum(1 for c in cards if c['pr'] == p)} {LABEL[p]}", 6.5) for p in PRIORITIES
              if any(c["pr"] == p for c in cards)], after=80, keep=True)
    cols = [{"fill": PANEL, "p": [doc.p(label(doc, head), after=20), doc.p(doc.run(r[key], size=8.5), after=0)]}
            for head, key, other in (("✚ Health", "health", "security"), ("◆ Security and mobility", "security", "health")) if what != other]
    doc.table([cols], [10430 // len(cols)] * len(cols), borders=False)
    if r.get("coverage") != "full":
        doc.para(doc.run("Coverage was incomplete for this region this week: absence of entries is not an all-clear.",
                         italic=True, color=GREY, size=8), before=60)
    if not calm:
        rows = [[{"p": [doc.p(tag(doc, c["pr"], str(k), 7), after=0, align="center")]},
                 [doc.p([doc.run(c["place"].split("(")[0].strip(), bold=True, color=NAVY, size=8)], after=0)],
                 [doc.p(doc.link(first_sentence(c["head"], 110), anchor=c["id"], color="1D3FB8", size=8), after=0)]]
                for k, c in enumerate(cards, 1)]
        doc.para(label(doc, "At a glance"), before=100, after=20)
        doc.table(rows, [600, 3600, 6230])
    for k, c in enumerate(cards[:full], 1):
        _card(doc, c, k, advisories)
    if cards[full:]:
        doc.para(label(doc, "Also on the radar · short format" if full else "Entries · short format"), before=160, after=60, keep=True)
        _compact_grid(doc, cards[full:], full + 1, advisories)
    doc.para(doc.link("↑ Back to map", anchor="map", size=7.5), before=120)


def build(edition, settings, path, map_png=None):
    """Écrit le document Word de l'édition à `path`."""
    start(edition, settings)
    doc, n, idx = Doc(), ed.counts(edition), ed.card_index(edition)
    _cover(doc, edition, settings, n, map_png)
    _brief(doc, edition, idx)
    mode = compact_mode(settings)
    for r in edition["regions"]:
        _region(doc, r, edition.get("advisories") or {}, mode, theme(edition))

    def ev(i, text):
        return [doc.p(doc.link(text, anchor=i, color=NAVY, size=8, bold=True) if i in idx else doc.run(text, size=8), after=0)]
    doc.para(doc.run("The story does not end on Sunday.", bold=True, color=NAVY, size=20), page_break=True, bookmark="watch")
    doc.para(doc.run("Events we keep watching", bold=True, color=NAVY, size=13), before=120)
    doc.table([[ev(w["id"], w["event"]), w["last_verified"], w["uncertainty"], "⚑ " + w["trigger"]] for w in edition["watch"]],
              [2900, 1700, 2600, 3230], head=["Event", "Last verified", "Remaining uncertainty", "Reassess if"])
    doc.para(doc.run("Next seven days and beyond", bold=True, color=NAVY, size=13), before=160)
    days = []
    for a in edition["ahead"]:
        m = re.match(r"(\d{1,2}) (\w{3})", a["date"])
        dt = f"{m[1]} {m[2].upper()}" if m else a["date"]
        days.append([{"fill": NAVY, "p": [doc.p(doc.run(dt, bold=True, color="FFFFFF", size=8.5), after=0, align="center")]},
                     [doc.p([doc.run(a["place"] + " · ", bold=True, color=NAVY, size=8),
                             doc.link(a["text"], anchor=a["id"], color=NAVY, size=8) if a["id"] in idx else doc.run(a["text"], size=8)],
                            after=0)]])
    doc.table(days, [1500, 8930])
    doc.para(doc.run("Closures", bold=True, color=NAVY, size=13), before=160)
    doc.table([["✓ ", ev(c["id"], c["event"]), c["declared"], c["shown_as"], c.get("ref") or "—"] for c in edition["closures"]],
              [400, 3300, 3200, 2330, 1200], head=["", "Event", "Declared by and when", "Shown as", "Source"])
    doc.para(doc.run("Evidence you can open", bold=True, color=NAVY, size=20), page_break=True, bookmark="sources")
    for k, v in edition["refs"].items():
        issuer = f" / {v['issuer']}" if v.get("issuer") and v["issuer"] != v["publisher"] else ""
        kind = KIND[_source_kind(v)[0]]
        doc.para([doc.run(f" {kind} ", bold=True, color="FFFFFF", size=6.5, shade=NAVY if kind == "Official" else GREY),
                  doc.run(f"  {k}  ", bold=True, size=8), doc.link(v["title"] or v["url"], url=v["url"], size=8),
                  doc.run(f"\u2002{v['publisher']}{issuer} · {v['date']} · ", color=GREY, size=7.5),
                  doc.run(f"Supports: {v['supports'] or '—'}", color=GREY, size=7.5)],
                 bookmark=k, after=60)
    return _write(doc, edition, settings, path, map_png)


def _write(doc, edition, settings, path, map_png):
    body = "".join(doc.body) + doc.section(False)
    document = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {NS}><w:body>{body}</w:body></w:document>'
    rels = [f'<Relationship Id="rLink{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" '
            f'Target="{x(u)}" TargetMode="External"/>' for i, u in enumerate(doc.links, 1)]
    rels.append('<Relationship Id="rStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
                'Target="styles.xml"/>')
    rels.append('<Relationship Id="rFoot" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" '
                'Target="footer1.xml"/>')
    if map_png:
        rels.append('<Relationship Id="rMap" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                    'Target="media/map.png"/>')
    foot = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {NS}><w:p><w:pPr><w:tabs><w:tab w:val="right" '
            f'w:pos="10400"/></w:tabs></w:pPr><w:r><w:rPr><w:color w:val="{GREY}"/><w:sz w:val="13"/></w:rPr><w:t xml:space='
            f'"preserve">{x(footer(edition))}</w:t></w:r><w:r><w:tab/></w:r><w:r><w:rPr><w:sz w:val="13"/></w:rPr>'
            f'<w:fldSimple w:instr="PAGE"/></w:r></w:p></w:ftr>')
    foot = foot.replace('<w:r><w:rPr><w:sz w:val="13"/></w:rPr><w:fldSimple w:instr="PAGE"/></w:r>',
                        '<w:fldSimple w:instr="PAGE"><w:r><w:t>1</w:t></w:r></w:fldSimple>')
    styles = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr>'
              '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:sz w:val="18"/><w:color w:val="141A2E"/>'
              '<w:lang w:val="' + LOCALE[lang.current()] + '"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:line="252" w:lineRule="auto"/>'
              '</w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
              '<w:name w:val="Normal"/></w:style></w:styles>')
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats'
            '.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms='
            '"http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f'<dc:title>{x(settings.get("brand", "Health & Security Radar"))} – {x(nice_date(edition["week_end"]))}</dc:title>'
            '<dc:creator>Angor Intelligence</dc:creator><dc:language>' + LOCALE[lang.current()] + '</dc:language>'
            f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created></cp:coreProperties>')
    types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/'
             '2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships'
             '+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
             '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.'
             'wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.'
             'openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/footer1.xml" ContentType='
             '"application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/><Override PartName="/docProps/'
             'core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
    root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/'
                 'package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/'
                 '2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.'
                 'openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
                 '</Relationships>')
    doc_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.'
                f'org/package/2006/relationships">{"".join(rels)}</Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("docProps/core.xml", core)
        z.writestr("word/document.xml", document)
        z.writestr("word/styles.xml", styles)
        z.writestr("word/footer1.xml", foot)
        z.writestr("word/_rels/document.xml.rels", doc_rels)
        if map_png:
            z.write(map_png, "word/media/map.png")
    return path
