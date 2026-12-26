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
    return (f'<!doctype html><html lang="{escape(lang)}"><head><meta charset="utf-8"></head><body style="margin:0;background:{PAPER}">'
            f'<div style="max-width:640px;margin:0 auto;padding:16px">'
            f'<div style="background:{INK};border-radius:10px 10px 0 0;padding:14px 20px">'
            f'<img src="{SITE}/icons/icon-192.png" width="28" height="28" alt="" style="vertical-align:middle;border-radius:6px">'
            f'<span style="font:600 21px {SERIF};color:{PAPER};vertical-align:middle;margin-left:10px">Angor</span>{k}</div>'
            f'<div style="height:3px;background:{RED}"></div>'
            f'<div style="background:{CARD};border:1px solid {LINE};border-top:0;border-radius:0 0 10px 10px;padding:20px 22px;'
            f'font:15px/1.55 Arial,sans-serif;color:{INK}">{inner}</div>'
            f'<p style="{SMALL};font-family:Arial,sans-serif;text-align:center;margin:12px 0 0">Angor Intelligence · <a href="{SITE}" style="color:{MUTED}">angor.fr</a></p>'
            f'</div></body></html>')


# v0.155 : bloc de retour commun aux pré-alertes et aux alertes événements – trois réponses (boutons empilés), note de
# pertinence de 1 à 10 (chaque chiffre est un lien qui ouvre la page de retour avec la note choisie), lien « Commentaires ».
FB = {
    "fr": {"head": "<b>Votre retour</b> ({lst}10 secondes, sans connexion) :", "head_t": "Votre retour ({lst}10 secondes, sans connexion) :",
           "rel": "Notez de 1 (inexistante) à 10 (absolue) la pertinence de l'alerte et son utilité pour votre activité :",
           "comment": "Commentaires : laisser un commentaire, une réflexion ou un retour",
           "note": "Chaque lien ouvre une page où vous confirmez votre réponse. Il reste valable 30 jours."},
    "en": {"head": "<b>Your feedback</b> ({lst}10 seconds, no login):", "head_t": "Your feedback ({lst}10 seconds, no login):",
           "rel": "Grade from 1 (inexistent) to 10 (absolute) the relevance of the alert and its usefulness to your activity:",
           "comment": "Comments: leave a comment, a thought or feedback",
           "note": "Each link opens a page where you confirm your answer. It stays valid for 30 days."},
}


def feedback(token, lang, verdicts, site=SITE, list_name=None):
    """(texte, html) du bloc de retour ; liens vers retour.html?t=…&v=… (réponse), &r=… (note 1-10), #c (commentaire)."""
    lang = "en" if lang == "en" else "fr"
    T, sfx = FB[lang], "&lang=en" if lang == "en" else ""
    base = f"{site}/retour.html?t={token}"
    lst = f"{list_name}, " if list_name else ""
    links = [(v, label, f"{base}&v={v}{sfx}") for v, label in verdicts.items()]
    text = [T["head_t"].format(lst=lst)] + [f"• {label} : {url}" for _, label, url in links]
    text += ["", T["rel"]] + [" ".join(f"{n}: {base}&r={n}{sfx}" for n in range(1, 11))] + ["", f"{T['comment']} : {base}{sfx}#c", "", T["note"]]
    btn = "".join(f'<a href="{escape(url)}" style="display:block;margin:0 0 8px;padding:11px 14px;border-radius:6px;'
                  f'background:{VERDICT.get(v, INK)};color:#fff;text-decoration:none;font-weight:600">{escape(label)}</a>'
                  for v, label, url in links)
    scale = "".join(f'<a href="{escape(base)}&amp;r={n}{sfx}" style="display:inline-block;width:34px;margin:0 4px 6px 0;padding:8px 0;'
                    f'border:1px solid {LINE};border-radius:6px;background:#fff;color:{INK};text-align:center;text-decoration:none;'
                    f'font-weight:600">{n}</a>' for n in range(1, 11))
    html = (f'<div style="margin-top:20px;padding-top:16px;border-top:1px solid {LINE}">'
            f'<p style="margin:0 0 10px">{T["head"].format(lst=escape(lst))}</p>{btn}'
            f'<p style="margin:16px 0 8px">{escape(T["rel"])}</p><div>{scale}</div>'
            f'<p style="margin:12px 0 0"><a href="{escape(base)}{sfx}#c" style="color:{TEAL};font-weight:600">{escape(T["comment"])}</a></p>'
            f'<p style="{NOTE};margin:12px 0 0">{escape(T["note"])}</p></div>')
    return "\n".join(text), html


# v0.165 : mini-carte jointe (Content-ID) et liens rapides des e-mails d'alerte
MAP_CID = "angor-minimap"
DETAIL = {"fr": ("Voir le détail de l'incident", "Ouvrir sur la carte", "Carte : position de l'événement et rayon de l'alerte"),
          "en": ("View incident details", "Open on the map", "Map: event location and alert radius")}


def incident_url(event_id, lang="fr", site=SITE):
    """Fiche de l'incident sur angor.fr (docs/incident.html), lisible sur téléphone ; comptes validés."""
    from urllib.parse import quote
    return f"{site}/incident.html?e={quote(str(event_id), safe='')}" + ("&lang=en" if lang == "en" else "")


KINDS = {"fr": {"alert": "Alerte", "pre": "Pré-alerte", "now": "Situation en cours", "update": "Mise à jour d'alerte"}, "en": {"alert": "Alert", "pre": "Pre-alert", "now": "Ongoing situation", "update": "Alert update"}}


def subject(kind, risk, level, what, lang="fr", size=170):
    """v0.184 (demande de Stef du 22/12) : objet unique de toutes les alertes, « Alerte - type de risque - niveau - description ».
    Une ligne, coupée au mot ; aucun texte venu des données ne peut ajouter d'en-tête."""
    lvl = f"Niveau {level}" if lang == "fr" else f"{level[:1].upper()}{level[1:]} level"
    out = " ".join(" - ".join(x for x in (KINDS[lang][kind], risk, lvl if level else "", what) if x).split())
    return out if len(out) <= size else out[:size].rsplit(" ", 1)[0].rstrip(" ,;:-–") + "…"


def minimap_html(lang="fr", href=None):
    """Balise de la mini-carte jointe à l'e-mail (pièce « inline » MAP_CID)."""
    # une messagerie n'exécute aucun programme : la carte zoomable s'ouvre d'un clic sur l'image (v0.180)
    note = {"fr": "Cliquez sur la carte pour l'ouvrir et zoomer", "en": "Click the map to open it and zoom"}[lang]
    img = (f'<img src="cid:{MAP_CID}" width="560" alt="{escape(DETAIL[lang][2])}" '
            f'style="display:block;width:100%;max-width:560px;height:auto;border:1px solid {LINE};border-radius:8px;margin:14px 0 6px">')
    return f'<a href="{escape(href)}">{img}</a><p style="{SMALL};margin:0 0 6px">{note}</p>' if href else img


def actions_html(detail_url, map_url, lang="fr"):
    """Bouton « Voir le détail de l'incident » et lien « Ouvrir sur la carte »."""
    a, b, _ = DETAIL[lang]
    return (f'<p style="margin:14px 0 6px"><a href="{escape(detail_url)}" style="{BUTTON}">{escape(a)}</a>'
            f'<a href="{escape(map_url)}" style="margin-left:14px;{LINK};font-size:14px">{escape(b)} →</a></p>')


def attach_images(msg, images):
    """Joint les images (cid, octets PNG) à la partie HTML d'un EmailMessage déjà construit (multipart/related)."""
    if not images:
        return msg
    html = next((p for p in msg.walk() if p.get_content_type() == "text/html"), None)
    if html is None:
        return msg
    for cid, data in images:
        kind = "jpeg" if data[:2] == b"\xff\xd8" else "png"   # carte détaillée (JPEG) ou dessinée (PNG)
        html.add_related(data, "image", kind, cid=f"<{cid}>", filename=f"{cid}.{'jpg' if kind == 'jpeg' else 'png'}")
    return msg

