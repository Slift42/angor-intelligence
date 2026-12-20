"""Habillage des e-mails Angor aux couleurs de la charte « Cartographe » (v0.153).

Bandeau encre avec l'icône et le nom en serif, filet vermillon, corps papier ; styles en ligne uniquement (les
messageries ignorent les feuilles de style et le SVG), polices de repli sûres (Georgia pour les titres, Arial pour le
texte). Entrée : le HTML intérieur déjà échappé. Sortie : un document HTML complet.
"""
from html import escape

SITE = "https://angor.fr"
INK, MUTED, LINE, PAPER, CARD, RED, TEAL = "#14171c", "#6a655b", "#ddd5c5", "#f3efe6", "#fbf9f4", "#c8452c", "#2f5d62"
SEV = {1: "#6f9f98", 2: "#b8862f", 3: "#c66a28", 4: "#a8322a", 5: "#6d1414"}   # gravités de la charte
WORSE, BETTER = "#a8322a", "#6f9f98"
SERIF = "Georgia,'Times New Roman',serif"
H1 = f"font:600 21px/1.25 {SERIF};color:{INK};margin:0 0 6px"
H2 = f"font:600 17px/1.3 {SERIF};color:{INK};margin:22px 0 8px;border-bottom:1px solid {LINE};padding-bottom:5px"
LINK = f"color:{INK};font-weight:600;text-decoration:none"
NOTE = f"color:{MUTED};font-size:13px"
SMALL = f"color:{MUTED};font-size:12px"
BUTTON = (f"display:inline-block;padding:10px 16px;border-radius:6px;background:{INK};color:{PAPER};"
          "text-decoration:none;font-weight:600")
VERDICT = {"acted": "#3c7a57", "known": TEAL, "irrelevant": "#8e3a2e"}   # boutons de retour d'une pré-alerte


def item(color):
    """Style d'une ligne d'événement : filet de gravité à gauche."""
    return f"margin:0 0 10px;padding-left:10px;border-left:4px solid {color}"


def shell(inner, lang="fr", kicker=""):
    """Document complet : bandeau (icône, « Angor », intitulé de l'envoi), filet vermillon, carte papier, pied."""
    k = (f'<span style="font:600 11px Arial,sans-serif;letter-spacing:2px;color:{RED};vertical-align:middle;'
         f'margin-left:10px">{escape(kicker.upper())}</span>') if kicker else ""
    return (f'<!doctype html><html lang="{escape(lang)}"><body style="margin:0;background:{PAPER}">'
            f'<div style="max-width:640px;margin:0 auto;padding:16px">'
            f'<div style="background:{INK};border-radius:10px 10px 0 0;padding:14px 20px">'
            f'<img src="{SITE}/icons/icon-192.png" width="28" height="28" alt="" style="vertical-align:middle;border-radius:6px">'
            f'<span style="font:600 21px {SERIF};color:{PAPER};vertical-align:middle;margin-left:10px">Angor</span>{k}</div>'
            f'<div style="height:3px;background:{RED}"></div>'
            f'<div style="background:{CARD};border:1px solid {LINE};border-top:0;border-radius:0 0 10px 10px;padding:20px 22px;'
            f'font:15px/1.55 Arial,sans-serif;color:{INK}">{inner}</div>'
            f'<p style="{SMALL};font-family:Arial,sans-serif;text-align:center;margin:12px 0 0">Angor Intelligence · <a href="{SITE}" style="color:{MUTED}">angor.fr</a></p>'
            f'</div></body></html>')
