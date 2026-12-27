"""Envoi du Radar par e-mail (SMTP, bibliothèque standard), PDF et Word en pièces jointes.

Secrets (jamais dans le dépôt) : RADAR_SMTP_HOST, RADAR_SMTP_PORT, RADAR_SMTP_USER, RADAR_SMTP_PASSWORD (à défaut, les
SMTP_* des alertes), RADAR_FROM (à défaut SMTP_FROM ; adresse d'expédition d'un domaine authentifié, ex. « Angor Radar <radar@angor.fr> »),
RADAR_REVIEWER (relecteur, reçoit le brouillon et le journal interne), RADAR_RECIPIENTS (destinataires, séparés par des
virgules ou des points-virgules). Prestataire conseillé : Brevo (relais SMTP, déjà déclaré dans config/legal.json).
Chaque destinataire reçoit son propre message (les adresses ne sont pas visibles des autres destinataires).
"""
import mimetypes
import re
import smtplib
from email.message import EmailMessage
from email.utils import formataddr, make_msgid, parseaddr
from pathlib import Path

from ..config import secret

ADDRESS = re.compile(r"^[^@\s<>]+@[^@\s<>]+\.[a-z]{2,}$", re.I)


def recipients(raw):
    """Liste d'adresses valides à partir d'un texte « a@b.fr, c@d.com ; … » (doublons et adresses invalides écartés)."""
    out = []
    raw = re.sub(r"(?<=\S)\s+(?=[^\s<>]+@)", ",", raw or "") if "<" not in (raw or "") else raw     # « a@b.fr c@d.fr »
    for part in re.split(r"[,;\n]", raw or ""):
        addr = parseaddr(part.strip())[1].lower()
        if ADDRESS.match(addr) and addr not in out:
            out.append(addr)
    return out


def smtp_settings():
    def pick(name):
        return secret(f"RADAR_{name}") or secret(name)
    return {"host": pick("SMTP_HOST"), "port": int(pick("SMTP_PORT") or 587), "user": pick("SMTP_USER"),
            "password": pick("SMTP_PASSWORD"), "from": secret("RADAR_FROM") or secret("SMTP_FROM") or pick("SMTP_USER")}


def build_message(sender, to, subject, text, html, attachments):
    msg = EmailMessage()
    name, addr = parseaddr(sender)
    msg["From"], msg["To"], msg["Subject"] = formataddr((name, addr)), to, subject
    msg["Message-ID"] = make_msgid(domain=addr.split("@")[-1] if "@" in addr else None)
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    for path in attachments:
        path = Path(path)
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if path.suffix == ".docx":
            ctype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        main, sub = ctype.split("/", 1)
        msg.add_attachment(path.read_bytes(), maintype=main, subtype=sub, filename=path.name)
    return msg


def send(to_list, subject, text, html, attachments, log=print, smtp=None):
    """Envoie un message par destinataire. Renvoie le nombre de messages acceptés par le serveur."""
    cfg = smtp_settings()
    if not (cfg["host"] and cfg["from"]):
        log("✘ Radar : serveur d'envoi non configuré (secrets RADAR_SMTP_HOST et RADAR_FROM)")
        return 0
    ok = 0
    factory = smtp or smtplib.SMTP
    with factory(cfg["host"], cfg["port"], timeout=60) as s:
        s.starttls()
        if cfg["user"]:
            s.login(cfg["user"], cfg["password"] or "")
        for to in to_list:
            try:
                s.send_message(build_message(cfg["from"], to, subject, text, html, attachments))
                ok += 1
            except smtplib.SMTPException as exc:
                log(f"✘ Radar : envoi refusé pour un destinataire ({type(exc).__name__})")
    log(f"  Radar : {ok}/{len(to_list)} message(s) envoyé(s)")
    return ok
