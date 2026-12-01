"""Chargement de la configuration.

- config/*.json : réglages versionnés (sources activées, poids du score, sites).
- .env          : secrets (clés d'API, identifiants). JAMAIS versionné (voir .gitignore).
  Sur GitHub Actions, ces mêmes variables viennent des « Secrets » du dépôt.
"""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"


def load_json(name, default=None):
    path = CONFIG_DIR / name
    if not path.exists():
        return default
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def read_lines(path):
    # utf-8-sig : accepte les fichiers enregistrés par le Bloc-notes (BOM)
    return [l.strip() for l in Path(path).read_text(encoding="utf-8-sig").splitlines()]


def load_dotenv(path=ROOT / ".env"):
    """Lit un fichier .env très simple (CLE=valeur) sans dépendance externe.
    Les variables déjà définies dans l'environnement ne sont pas écrasées."""
    if not Path(path).exists():
        example = ROOT / ".env.example"
        if example.exists() and any(l.split("=", 1)[1].strip() for l in read_lines(example)
                                    if "=" in l and not l.startswith("#") and not l.startswith("SMTP_PORT")):
            print("⚠ Vos clés sont dans .env.example, qui est publié sur GitHub : elles ne sont pas lues.\n"
                  "  Lancez : python tools/telegram_setup.py  (il crée .env et vide .env.example)")
        return
    for line in read_lines(path):
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def secret(name):
    """Renvoie la valeur d'un secret, ou None s'il n'est pas défini.
    Espaces et retours à la ligne autour de la valeur retirés (v0.31) : un secret GitHub collé avec un saut de ligne
    final rendait l'en-tête HTTP invalide, et le message d'erreur de requests recopiait alors la clé dans le journal."""
    value = (os.environ.get(name) or "").strip()
    return value or None


SECRET_RE = re.compile(r"(sk-ant-[A-Za-z0-9_-]{2})[A-Za-z0-9_-]*|(header value:\s*)\S+", re.I)


def redact(text):
    """Texte sûr pour le journal : aucune valeur de secret, aucune valeur d'en-tête recopiée par une exception."""
    text = str(text)
    for k, v in os.environ.items():
        v = (v or "").strip()
        if len(v) >= 12 and any(w in k.upper() for w in ("KEY", "TOKEN", "PASSWORD", "SECRET", "COOKIE")):
            text = text.replace(v, "***")
    return SECRET_RE.sub(lambda m: (m.group(1) + "***") if m.group(1) else (m.group(2) + "***"), text)
