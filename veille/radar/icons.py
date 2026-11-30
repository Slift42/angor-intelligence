"""Pictogrammes du Radar (SVG en ligne, trait de 2 px sur une grille de 24 × 24) et choix du pictogramme d'une fiche.

Dessins originaux, volontairement simples (lisibles imprimés à 4 mm, en couleur comme en noir et blanc), dans l'esprit
des jeux d'icônes « au trait » courants. Aucune source extérieure. Sorties : svg(nom, classe), hazard(fiche), HAZARDS.
"""
import math
import re

_R = 'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'


def _circle(r, cx=12, cy=12, fill=False):
    paint = ' fill="currentColor"' if fill else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}"{paint}/>'


def _virus():
    parts = [_circle(4.5)]
    for k in range(8):
        a = k * math.pi / 4
        x1, y1, x2, y2 = 12 + 4.5 * math.cos(a), 12 + 4.5 * math.sin(a), 12 + 7.5 * math.cos(a), 12 + 7.5 * math.sin(a)
        parts.append(f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}"/>{_circle(1, round(x2, 1), round(y2, 1), True)}')
    return "".join(parts)


def _burst():
    pts = []
    for k in range(16):
        r = 10 if k % 2 == 0 else 4.5
        a = k * math.pi / 8 - math.pi / 2
        pts.append(f"{12 + r * math.cos(a):.1f} {12 + r * math.sin(a):.1f}")
    return f'<path d="M{"L".join(pts)}z"/>'


ICONS = {
    "health": _circle(9) + '<path d="M12 7.5v9M7.5 12h9"/>',
    "security": '<path d="M12 3l7.5 3v5.5c0 4.6-3.2 8.3-7.5 9.5-4.3-1.2-7.5-4.9-7.5-9.5V6z"/>',
    "hs": '<path d="M12 3l7.5 3v5.5c0 4.6-3.2 8.3-7.5 9.5-4.3-1.2-7.5-4.9-7.5-9.5V6z"/><path d="M12 8.5v7M8.5 12h7"/>',
    "info": _circle(9) + '<path d="M12 11v5M12 8h.01"/>',
    "outbreak": _virus(),
    "vaccine": '<path d="M18 2l4 4M15 5l4 4M10.5 7.5l6 6M9 9l-5.5 5.5 1 4 4 1L14 14M3 21l2-2M11 11l-2 2M13 13l-2 2"/>',
    "vector": ('<path d="M12 7c2 0 3 2 3 5s-1 7-3 7-3-4-3-7 1-5 3-5z"/>'
               '<path d="M9 11H5M9 14l-4 2M15 11h4M15 14l4 2M10.5 7.5L8.5 4M13.5 7.5l2-3.5"/>'),
    "hospital": '<path d="M4 21V8l8-5 8 5v13zM12 10v6M9 13h6M2 21h20"/>',
    "water": '<path d="M12 3c3 4.5 6 7.5 6 11a6 6 0 0 1-12 0c0-3.5 3-6.5 6-11z"/>',
    "conflict": _circle(7) + '<path d="M12 2v4M12 18v4M2 12h4M18 12h4"/>' + _circle(1.5, fill=True),
    "attack": _burst(),
    "unrest": '<path d="M3 10v4l3 .5L15 19V5L6 9.5zM6 9.5v5M18 9a4 4 0 0 1 0 6M20.5 6.5a8 8 0 0 1 0 11"/>',
    "crime": '<path d="M9 7a3 3 0 1 0 6 0 3 3 0 1 0-6 0M4 21c0-3.5 3.5-6 8-6M16 16l5 5M21 16l-5 5"/>',
    "weather": '<path d="M7 17a4 4 0 0 1 .5-8 5.5 5.5 0 0 1 10.6 1.5A3.5 3.5 0 0 1 17.5 17M12.5 12.5l-2 4h3l-2 4"/>',
    "flood": ('<path d="M2 8c2-1.5 4-1.5 6 0s4 1.5 6 0 4-1.5 6 0M2 13c2-1.5 4-1.5 6 0s4 1.5 6 0 4-1.5 6 0'
              'M2 18c2-1.5 4-1.5 6 0s4 1.5 6 0 4-1.5 6 0"/>'),
    "quake": '<path d="M2 12h4l3-8 4 16 3-8h6"/>',
    "aviation": '<path d="M22 2L11 13M22 2l-7 20-4-9-9-4z"/>',
    "border": '<path d="M3 21V4M3 6h18v5H3M8 6l-3 5M13 6l-3 5M18 6l-3 5M21 11v10"/>',
    "maritime": _circle(2, 12, 5) + '<path d="M12 7v14M5 13a7 7 0 0 0 14 0M8 10h8"/>',
    "road": '<path d="M5 16h14v-4l-2-5H7l-2 5zM5 12h14"/>' + _circle(1.6, 8, 17.5) + _circle(1.6, 16, 17.5),
    "outage": '<path d="M2 8.5a15 15 0 0 1 20 0M5 12a10 10 0 0 1 14 0M8.5 15.5a5 5 0 0 1 7 0M12 19h.01M3 3l18 18"/>',
    "calendar": '<path d="M4 5h16v16H4zM4 10h16M8 3v4M16 3v4"/>',
    "bolt": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "target": _circle(9) + _circle(5) + _circle(1, fill=True),
    "traveler": '<path d="M4 8h16v12H4zM9 8V5h6v3M4 13h16M10 13v2h4v-2"/>',
    "desk": '<path d="M4 15v-3a8 8 0 0 1 16 0v3M4 15h3v6H4zM17 15h3v6h-3z"/>',
    "link": ('<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/>'
             '<path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>'),
    "eye": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/>' + _circle(3),
    "check": _circle(9) + '<path d="M8 12.5l3 3 5-6"/>',
    "flag": '<path d="M5 21V4M5 4h12l-2.5 4 2.5 4H5"/>',
    "alert": '<path d="M12 3l10 18H2zM12 10v5M12 18h.01"/>',
    "globe": _circle(9) + '<path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    "doc": '<path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h7"/>',
    "building": '<path d="M3 21h18M5 21V10M19 21V10M9.5 21V10M14.5 21V10M2 10l10-6 10 6z"/>',
    "news": '<path d="M4 5h13v14a2 2 0 0 0 2 2H6a2 2 0 0 1-2-2zM17 9h3v10a2 2 0 0 1-2 2M7 9h7M7 13h7M7 17h4"/>',
    "radar": _circle(9) + _circle(5) + '<path d="M12 12l6-6"/>' + _circle(1.2, fill=True),
    "pin": '<path d="M12 21s-7-6.5-7-12a7 7 0 0 1 14 0c0 5.5-7 12-7 12z"/>' + _circle(2.5, 12, 9),
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "clock": _circle(9) + '<path d="M12 7v5l3 2"/>',
}

HAZARDS = ["outbreak", "vaccine", "vector", "hospital", "water", "conflict", "attack", "unrest", "crime", "weather",
           "flood", "quake", "aviation", "border", "maritime", "road", "outage", "info"]
HAZARD_LABEL = {"outbreak": "Outbreak", "vaccine": "Vaccine-preventable", "vector": "Mosquito-borne",
                "hospital": "Health-care access", "water": "Food and water", "conflict": "Armed conflict",
                "attack": "Attack", "unrest": "Unrest and strikes", "crime": "Crime", "weather": "Severe weather",
                "flood": "Flooding", "quake": "Earthquake", "aviation": "Aviation", "border": "Borders and entry",
                "maritime": "Maritime", "road": "Road safety", "outage": "Infrastructure", "info": "Baseline and other"}
_RULES = [
    ("quake", r"\bearthquake|\bquake\b|tsunami"),
    ("hospital", r"\bicu\b|intensive care|hospitals? (?:saturat|full|overwhelm)|saturates hospitals|health facilit"),
    ("vector", r"malaria|dengue|zika|chikungunya|yellow fever"),
    ("vaccine", r"measles|polio|diphtheria"),
    ("water", r"typhoid|cholera|food-?borne|drinking water|food[- ]insecurity"),
    ("outbreak", r"ebola|outbreak|influenza|h5n1|meningitis|mpox|virus|mers\b|marburg"),
    ("flood", r"flood|high tides?|surf\b|rain warning|\brain\b"),
    ("weather", r"storm|snow|wind|cyclone|hurricane|typhoon|heat ?wave|weather"),
    ("road", r"crash|collision|road accident"),
    ("attack", r"bomb|explosion|blast|gunmen|shooting|hit twice"),
    ("conflict", r"airstrike|air strike|missile|drone|shelling|fighting|clashes|war\b|strikes? (?:hit|kill)|warship"),
    ("maritime", r"tanker|vessel|\bport\b|maritime|strait|ship"),
    ("border", r"border|crossings?|entry rule|visa"),
    ("unrest", r"protest|national strike|general strike|strike (?:from|announced)|blockade|riot|demonstrat|towage strike"),
    ("outage", r"blackout|outage|internet|power grid|starlink"),
    ("aviation", r"flights?\b|airport|airspace|air traffic"),
    ("crime", r"kidnap|cartel|curfew|crime|gang"),
    ("attack", r"attack|killed|terror"),
]


def svg(name, cls="ic"):
    """Pictogramme en SVG (couleur = currentColor ; taille fixée par la classe CSS)."""
    return f'<svg class="{cls}" viewBox="0 0 24 24" {_R} aria-hidden="true">{ICONS.get(name, ICONS["info"])}</svg>'


def domain_icon(d):
    return {"H": "health", "S": "security", "HS": "hs"}.get(d, "info")


def hazard(card):
    """Pictogramme d'une fiche : celui donné par la rédaction (champ « icon »), sinon déduit du titre et du texte."""
    if card.get("icon") in HAZARDS:
        return card["icon"]
    if card.get("d") == "G" or card.get("pr") == "gray":
        return "info"
    text = f"{card.get('head', '')} {card.get('place', '')}".lower()
    for name, pattern in _RULES:
        if re.search(pattern, text):
            return name
    body = (card.get("changed") or "").lower()
    for name, pattern in _RULES:
        if re.search(pattern, body):
            return name
    return "outbreak" if card.get("d") == "H" else "info"
