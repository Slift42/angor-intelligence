"""NL-Alert : messages d'alerte de l'État néerlandais envoyés sur les téléphones (v0.207), avec le contour de la zone.

https://api.public-warning.app/api/v1/providers/nl-alert/alerts – interface publique qui alimente les panneaux d'affichage, sans clé ;
robots.txt sans restriction (lu le 26/12/2026). Incendies avec fumée, coupures de courant, fuites de gaz, pannes du 112. Conditions de
réutilisation non trouvées : titre rédigé par Angor (type et commune), dates, zone et lien ; le message n'est pas recopié ; à
demander au ministère de la Justice et de la Sécurité avant toute vente.

Une situation donne plusieurs messages (alerte, point, fin) : réunis en une fiche ; un message de fin la clôt.
"""
import re
from datetime import timedelta

from .. import http, portee
from ..model import make_event, parse_iso, to_iso

KIND = "events"
URL = "https://api.public-warning.app/api/v1/providers/nl-alert/alerts"
SOURCE = "NL-Alert"
TEST = re.compile(r"bericht is een test|testbericht|this is a test|controlebericht", re.I)
DONE = re.compile(r"weer veilig|eindbericht|is voorbij|final message|safe again", re.I)
KINDS = [("infrastructure", 2, "Coupure de courant", r"stroom|power (?:outage|cut|failure)|geen elektriciteit"),
         ("infrastructure", 3, "Explosion", r"explosie|ontploffing|explosion"), ("infrastructure", 2, "Fuite de gaz ou produit dangereux", r"gaslek|gaslucht|gevaarlijke stof|chemisch|asbest"),
         ("attack", 3, "Menace en cours", r"schietpartij|schutter|gewapend|aanslag|dreiging"), ("flood", 3, "Inondation", r"overstrom|hoogwater|dijk"),
         ("storm", 3, "Tempête", r"storm|code rood|windhoos"), ("infrastructure", 3, "Panne du 112 ou du réseau téléphonique", r"112 (?:is )?(?:niet|slecht)|telefoonstoring"),
         ("infrastructure", 2, "Eau potable impropre", r"drinkwater|kraanwater"), ("infrastructure", 2, "Incendie avec fumée", r"brand|rook|fire")]
_PLACE = re.compile(r"\b(?:in|te|omgeving|bij)\s+(?!de\b|het\b|een\b|delen\b|omgeving\b|jouw\b)([A-Z][\w'’-]+(?:[ -][A-Z][\w'’-]+){0,2})")


def kind(text):
    first = text.split("***")[0][:260]
    return next(((c, s, label) for c, s, label, pat in KINDS if re.search(pat, first, re.I)), None)


def ring(s):
    pts = [p.split(",") for p in str(s or "").split()]
    return [[float(a), float(b)] for a, b in (p for p in pts if len(p) == 2)]


def parse(data, ctx, days=10):
    rows = sorted((r for r in (data or {}).get("data") or [] if r.get("start_at")), key=lambda r: r["start_at"])
    cases = []
    for r in rows:
        text, when = str(r.get("message") or ""), parse_iso(r["start_at"])
        k = kind(text)
        rings = [x for x in (ring(a) for a in r.get("area") or []) if len(x) >= 3]
        if not k or not rings or TEST.search(text) or when < ctx.now - timedelta(days=days):
            continue
        z = portee.zone_of(rings)
        near = next((c for c in reversed(cases) if c["kind"][2] == k[2] and when - c["last"] < timedelta(hours=24)
                     and portee.haversine_km(*c["zone"]["centre"], *z["centre"]) <= c["zone"]["km"] + z["km"]), None)
        m = _PLACE.search(text.split("***")[0])
        if near:
            near.update(last=when, done=bool(DONE.search(text)), n=near["n"] + 1)
            if z["km"] > near["zone"]["km"]:
                near["zone"] = z
        elif not DONE.search(text):       # une fin d'alerte sans alerte connue : trop ancienne, rien à montrer
            cases.append({"id": r.get("id"), "kind": k, "zone": z, "start": when, "last": when, "done": False, "n": 1, "place": m[1] if m else ""})
    out = []
    for c in cases:
        cat, sev, label = c["kind"]
        ev = make_event(
            id=f"nl_alert-{c['id']}", source=SOURCE, category=cat, severity=sev, title=f"{label} – {c['place'] or 'Pays-Bas'} (NL-Alert)",
            summary=f"Alerte officielle envoyée sur les téléphones de la zone ({c['n']} message{'s' if c['n'] > 1 else ''}). "
                    + (f"Fin d'alerte le {c['last']:%d/%m à %H:%M} UTC." if c["done"] else "Pas de fin d'alerte publiée."),
            date=to_iso(c["start"]), start=to_iso(c["start"]), lat=c["zone"]["centre"][0], lon=c["zone"]["centre"][1], url="https://www.crisis.nl/",
            place=c["place"] or "Pays-Bas", precision="city" if c["zone"]["km"] <= 15 else "region", country="NL")
        ev["zone"] = {"km": c["zone"]["km"], "p": c["zone"]["p"], "by": "NL-Alert"}
        if c["done"]:
            ev["end"] = to_iso(c["last"])
        out.append(ev)
    return out


def fetch(cfg, ctx):
    data = http.get_json(cfg.get("url") or URL, retries=1, timeout=40, robots=True)
    out = parse(data, ctx, int(cfg.get("days", 10)))
    ctx.log(f"  NL-Alert : {len((data or {}).get('data') or [])} messages lus, {len(out)} alerte(s) sur {int(cfg.get('days', 10))} jours")
    return out
