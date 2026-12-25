"""INMET (Brésil) – avis météorologiques officiels orange et rouge (séance autonome du 09/12/2026).

https://apiprevmet3.inmet.gov.br/avisos/rss : flux RSS public de l'Instituto Nacional de Meteorologia, service
météorologique national du Brésil (ministère de l'Agriculture), autorité d'alerte enregistrée auprès de l'OMM ; il
alimente aussi le portail https://alertas2.inmet.gov.br. Chaque élément est un avis au format CAP : titre « Aviso de
Chuvas Intensas. Severidade Grau: Perigo », description (statut, phénomène, début, fin, zones), lien vers l'avis CAP
complet (`…/avisos/rss/<numéro>`, polygone de la zone).
Conditions : « Os dados coletados pelo Inmet são públicos e podem ser acessados gratuitamente » (portal.inmet.gov.br,
« Saiba como acessar os dados meteorológicos ») ; aucune licence ni clause de reproduction publiée : attribution
« INMET – Instituto Nacional de Meteorologia (Brasil) », titre, résumé et lien seulement. Flux de données publié pour
la réutilisation (comme Meteoalarm ou NWS) : `robots=True` n'est pas demandé.

Trois niveaux : « Perigo Potencial » (jaune, ignoré, comme les vigilances jaunes de Meteoalarm), « Perigo » (orange,
gravité 3) et « Grande Perigo » (rouge, gravité 4). Une fiche par avis, placée au centre du polygone CAP quand il est
lisible (au plus `cap_max` avis CAP lus par collecte), sinon au centre du premier État nommé dans les zones, sinon au
centre du Brésil (précision « pays »). Gelées (« Geada ») et air sec (« Baixa Umidade ») orange : ignorés (enjeu
agricole ou sanitaire diffus, pas un incident de sûreté) ; gardés au rouge.

Un avis **annonce** un phénomène, il ne le constate pas : comme Meteoalarm et NWS, il est exclu de la vérification des
prévisions (`foresight_verif.WARNINGS`) et un titre de presse ne lui est jamais rattaché (`dedupe.WARNINGS`). Les
dégâts constatés (presse brésilienne du catalogue : g1, Folha, GZH…) restent des fiches à part et confirment les
chaînes « pluie et crue » et « tempête » mondiales.
"""
import hashlib
import html
import re
import time
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

from .. import http, portee
from ..model import make_event, to_iso

KIND = "events"
URL = "https://apiprevmet3.inmet.gov.br/avisos/rss"
SITE = "https://alertas2.inmet.gov.br"
SOURCE = "INMET"
BRT = timezone(timedelta(hours=-3))     # heure de Brasília (pas d'heure d'été depuis 2019)
LEVELS = {"grande perigo": 4, "perigo": 3}   # « perigo potencial » (jaune) : ignoré
LEVEL_FR = {3: "orange", 4: "rouge"}
# phénomène (portugais, sans accents) → (libellé français, catégorie Angor, gravité minimale retenue)
EVENTS = [
    (r"acumulado de chuva", "cumul de pluie", "flood", 3),
    (r"chuva", "pluies intenses", "flood", 3),
    (r"granizo", "grêle", "storm", 3),
    (r"tempestade", "orages violents", "storm", 3),
    (r"vendaval|ventos? fortes?", "vent violent", "storm", 3),
    (r"ventos? costeiros?", "vents côtiers", "storm", 4),
    (r"ressaca|mar agitado", "houle et submersion", "flood", 4),
    (r"onda de calor|calor", "vague de chaleur", "extreme_temp", 3),
    (r"declinio de temperatura|frio|onda de frio", "chute des températures", "extreme_temp", 3),
    (r"geada", "gelées", "extreme_temp", 4),
    (r"neve", "neige", "storm", 3),
    (r"baixa umidade", "air très sec", "extreme_temp", 4),
    (r"incendio|fogo", "risque de feux", "wildfire", 3),
]
# États (UF) : centre approximatif, puis noms et gentilés employés dans les noms des zones (mésorégions de l'IBGE :
# « Centro Goiano », « Sul/Sudoeste de Minas », « Noroeste Rio-grandense »…). Les motifs longs passent d'abord.
STATES = {
    "AC": (-9.0, -70.5, "Acre", r"acre(ano)?|vale do jurua"), "AL": (-9.6, -36.6, "Alagoas", r"alagoa(s|no)"),
    "AP": (1.4, -51.8, "Amapá", r"amapa(ense)?"), "AM": (-4.0, -63.0, "Amazonas", r"amazona(s|ense)"),
    "BA": (-12.5, -41.7, "Bahia", r"bahia|baiano|salvador"), "CE": (-5.2, -39.5, "Ceará", r"ceara|cearense|fortaleza"),
    "DF": (-15.8, -47.9, "Distrito Federal", r"distrito federal|brasilia"),
    "ES": (-19.6, -40.6, "Espírito Santo", r"espirito[ -]sant(o|ense)|capixaba"),
    "GO": (-15.9, -49.6, "Goiás", r"goias|goiano|goiania"), "MA": (-5.0, -45.3, "Maranhão", r"maranh(ao|ense)"),
    "MS": (-20.5, -54.8, "Mato Grosso do Sul", r"mato grosso do sul|sul[ -]mato[ -]grossense"),
    "MT": (-12.6, -55.9, "Mato Grosso", r"mato grosso|mato[ -]grossense"),
    "MG": (-18.5, -44.6, "Minas Gerais", r"minas gerais|de minas|mineir[oa]|belo horizonte|zona da mata|jequitinhonha"),
    "PA": (-4.0, -52.5, "Pará", r"\bpara\b|paraense|marajo|baixo amazonas|belem"),
    "PB": (-7.1, -36.8, "Paraíba", r"(?<!vale do )paraiba|paraiban[oa]|borborema"),
    "PR": (-24.6, -51.6, "Paraná", r"\bparana\b|paranaense|curitiba"),
    # « Vale do Paraíba Paulista / Fluminense » : vallée du fleuve Paraíba do Sul (SP, RJ), pas l'État de Paraíba
    "PE": (-8.4, -37.9, "Pernambuco", r"pernambuc(o|ano|ana)|recife"),
    "PI": (-7.4, -42.7, "Piauí", r"piaui(ense)?|teresina"),
    "RN": (-5.8, -36.6, "Rio Grande do Norte", r"rio grande do norte|norte[ -]rio[ -]grandense|potiguar|natal\b"),
    "RS": (-29.7, -53.2, "Rio Grande do Sul", r"rio grande do sul|rio[ -]grandense|gaucho|porto alegre"),
    "RJ": (-22.3, -42.6, "Rio de Janeiro", r"rio de janeiro|fluminense|baixadas"),
    "RO": (-10.9, -62.8, "Rondônia", r"rondonia|rondoniense|madeira[ -]guapore"),
    "RR": (2.0, -61.4, "Roraima", r"roraima(ense)?"),
    "SC": (-27.2, -50.5, "Santa Catarina", r"santa catarina|catarinense|florianopolis|vale do itajai"),
    "SP": (-22.2, -48.7, "São Paulo", r"sao paulo|paulista"),
    "SE": (-10.6, -37.4, "Sergipe", r"sergip(e|ano)|aracaju"),
    "TO": (-10.2, -48.3, "Tocantins", r"tocantin(s|ense)"),
}
ORDER = sorted(STATES, key=lambda k: -len(STATES[k][2]))   # « Mato Grosso do Sul » avant « Mato Grosso »
FIELDS = ["Status", "Evento", "Severidade", "Início", "Inicio", "Fim", "Descrição", "Descricao", "Área", "Area",
          "Áreas", "Link Gráfico", "Link Grafico", "Municípios"]
CAP_NS = "{urn:oasis:names:tc:emergency:cap:1.2}"


def _plain(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def fields(desc):
    """Champs de la description (tableau HTML ou texte « Libellé: valeur ») → {libellé sans accents: valeur}."""
    text = re.sub(r"(?i)aviso para as [áa]reas\s*:", " ", _text(desc))
    labels = "|".join(re.escape(f) for f in sorted(FIELDS, key=len, reverse=True))
    out = {}
    parts = re.split(rf"\b({labels})\s*:?\s", text)
    for i in range(1, len(parts) - 1, 2):
        key = "area" if _plain(parts[i]) == "areas" else _plain(parts[i])
        val = parts[i + 1].strip(" :;")
        if val and key not in out:
            out[key] = val
    return out


def parse_date(s):
    """« 09/12/2026 00:00 » (heure de Brasília) ou ISO 8601 ; None si illisible."""
    s = (s or "").strip()
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\D+(\d{1,2}):(\d{2}))?", s)
    if m:
        d, mo, y, h, mi = m.groups()
        try:
            return datetime(int(y), int(mo), int(d), int(h or 0), int(mi or 0), tzinfo=BRT).astimezone(timezone.utc)
        except ValueError:
            return None
    m = re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?([+-]\d{2}:?\d{2}|Z)?", s)
    if m:
        try:
            d = datetime.fromisoformat(m.group(0).replace("Z", "+00:00"))
            return (d if d.tzinfo else d.replace(tzinfo=BRT)).astimezone(timezone.utc)
        except ValueError:
            return None
    return None


def level(title, sev_field=""):
    """Gravité Angor (3 orange, 4 rouge) lue dans « Severidade Grau: … », ou None (jaune, inconnu)."""
    t = _plain(sev_field or title)
    m = re.search(r"grau\s*:\s*([a-z ]+)", t)
    grade = (m.group(1) if m else t).strip()
    if "potencial" in grade:
        return None
    for name, lvl in LEVELS.items():
        if grade.startswith(name) or re.search(rf"\b{name}\b", grade):
            return lvl
    return None


def phenomenon(title, ev_field=""):
    """(libellé français, catégorie, gravité minimale) du phénomène, ou None s'il n'est pas reconnu."""
    t = _plain(ev_field or re.sub(r"(?i)^aviso de\s+|\.?\s*severidade.*$", "", title))
    for rx, label, cat, min_sev in EVENTS:
        if re.search(rx, t):
            return label, cat, min_sev
    return None


def states_in(text):
    """États nommés dans les zones (codes UF, dans l'ordre d'apparition)."""
    t, found = " " + _plain(text) + " ", []
    for uf in ORDER:
        m = re.search(rf"(?<![\w-])(?:{STATES[uf][3]})(?![\w-])", t)
        if m:
            found.append((m.start(), uf))
            t = t[:m.start()] + " " * (m.end() - m.start()) + t[m.end():]
    return [uf for _, uf in sorted(found)]


def cap_rings(xml_text):
    """Polygones [[lat, lon], …] d'un avis CAP, au Brésil et dans ses eaux seulement (v0.201)."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []
    out = []
    for el in root.iter():
        if el.tag.split("}")[-1] != "polygon" or not el.text:
            continue
        ring = []
        for pair in el.text.split():
            try:
                lat, lon = (float(x) for x in pair.split(",")[:2])
            except ValueError:
                continue
            if -35 <= lat <= 6 and -75 <= lon <= -28:
                ring.append([lat, lon])
        out.append(ring)
    return out


def cap_centroid(xml_text):
    """Centre (lat, lon) des polygones d'un avis CAP (moyenne des sommets), ou None ; accepte CAP 1.1 et 1.2."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return None
    pts = []
    for el in root.iter():
        if el.tag.split("}")[-1] != "polygon" or not el.text:
            continue
        for pair in el.text.split():
            try:
                lat, lon = (float(x) for x in pair.split(",")[:2])
            except ValueError:
                continue
            if -35 <= lat <= 6 and -75 <= lon <= -28:   # Brésil et ses eaux : rejette un ordre lon,lat inversé
                pts.append((lat, lon))
    if not pts:
        return None
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def items(rss_text):
    """Éléments du flux : [{title, link, guid, date, desc}]."""
    try:
        root = ET.fromstring(rss_text)
    except ET.ParseError as exc:
        raise RuntimeError(f"flux INMET illisible : {exc}") from exc
    out = []
    for it in root.iter("item"):
        def g(tag):
            el = it.find(tag)
            return (el.text or "").strip() if el is not None and el.text else ""
        out.append({"title": _text(g("title")), "link": g("link"), "guid": g("guid"), "date": g("pubDate"),
                    "desc": g("description")})
    return out


def parse(rss_text, now, cap_text=None, cap_max=20, max_age_h=72):
    """Avis orange et rouge en cours : liste de dicts prêts à devenir des fiches.
    `cap_text(url)` renvoie le texte de l'avis CAP complet (ou lève une exception) ; None = pas de lecture CAP."""
    out, cap_read = [], 0
    for it in items(rss_text):
        f = fields(it["desc"])
        if _plain(f.get("status", "")).startswith(("cancel", "cancelado", "test", "exercise")):
            continue
        lvl = level(it["title"], f.get("severidade", ""))
        ph = phenomenon(it["title"], f.get("evento", ""))
        if not lvl or not ph or lvl < ph[2]:
            continue
        start = parse_date(f.get("inicio")) or parse_date(it["desc"])
        end = parse_date(f.get("fim"))
        if end and end < now:
            continue
        sent = start or now
        if not end and now - sent > timedelta(hours=max_age_h):
            continue
        area = f.get("area", "")
        num = re.search(r"(\d+)\s*$", it["link"] or it["guid"])
        uid = num.group(1) if num else hashlib.sha1((it["title"] + area + str(start)).encode()).hexdigest()[:10]
        point, rings = None, []
        if cap_text and it["link"] and cap_read < cap_max:
            cap_read += 1
            try:
                cap = cap_text(it["link"])
                point, rings = cap_centroid(cap), cap_rings(cap)
            except Exception:
                point = None
        out.append({"uid": uid, "level": lvl, "label": ph[0], "category": ph[1], "start": start, "end": end,
                    "area": area, "states": states_in(area), "point": point, "rings": rings, "link": it["link"],
                    "desc": f.get("descricao", "")})
    return out


def fetch(cfg, ctx):
    budget = time.time() + float(cfg.get("time_budget_s", 40))

    def cap_text(url):
        if time.time() > budget:
            raise TimeoutError("budget")
        return http.get(url, retries=0, timeout=15).text

    rss = http.get(cfg.get("url") or URL, retries=1, timeout=40).text
    alerts = parse(rss, ctx.now, cap_text if cfg.get("cap", True) else None, int(cfg.get("cap_max", 20)),
                   int(cfg.get("max_age_h", 72)))
    country = ctx.countries.label_point("BR") or (-14.2, -51.9)
    events = []
    for a in alerts:
        names = [STATES[uf][2] for uf in a["states"]]
        where = ", ".join(names[:4]) + (f" (+{len(names) - 4})" if len(names) > 4 else "")
        if a["point"]:
            (lat, lon), precision = a["point"], "region"
        elif a["states"]:
            (lat, lon), precision = STATES[a["states"][0]][:2], "region"
        else:
            (lat, lon), precision = country, "country"
        until = f" jusqu'au {a['end'].astimezone(BRT):%d/%m %H:%M} (heure de Brasília)" if a["end"] else ""
        zones = a["area"][:400] + ("…" if len(a["area"]) > 400 else "")
        ev = make_event(
            id=f"inmet-{a['uid']}", source=SOURCE, category=a["category"], severity=a["level"],
            title=f"Vigilance {LEVEL_FR[a['level']]} {a['label']} – Brésil" + (f" ({where})" if where else ""),
            summary=(f"INMET{until}. " + (f"{a['desc'][:300]} " if a["desc"] else "") +
                     (f"Zones : {zones}." if zones else "")).strip(),
            date=to_iso(a["start"] or ctx.now), start=to_iso(a["start"] or ctx.now), lat=lat, lon=lon,
            url=a["link"] or SITE, source_url=SITE, place=(where or "Brésil")[:160], precision=precision, country="BR",
            tags=["weather_warning", "inmet"],
        )
        ev["areas"] = names           # comme Meteoalarm : zones et fin de validité, lues par les chaînes
        ev["end"] = to_iso(a["end"]) if a["end"] else None
        zone = portee.zone_of(a["rings"], (lat, lon)) if a["point"] else None
        if zone:
            ev["zone"] = {"km": zone["km"], "p": zone["p"], "by": "INMET"}
        events.append(ev)
    ctx.log(f"  INMET : {len(events)} avis orange/rouge en cours au Brésil"
            f" ({sum(1 for a in alerts if a['point'])} placé(s) par le polygone CAP)")
    return events
