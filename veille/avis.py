"""Second avis statistique sur un titre que l'IA n'a pas lu (v0.224).

Mesure du 02/01/2027 : des règles de mots écrites sur 270 fiches n'attrapaient que 7 erreurs sur 78 dans 300 fiches nouvelles. Un
petit modèle appris sur les titres étiquetés du projet généralise mieux, sans appel payant : il compare les suites de lettres et de
mots d'un titre à celles des incidents et des non-incidents déjà relus. Il ne remplace pas l'IA : il ne sert que tant qu'elle n'a pas
lu la fiche (crédit épuisé, file d'attente), et seulement à retenir dans le Fil, jamais à faire entrer une fiche sur la carte.
Poids : config/avis_modele.json, produits par tools/build_avis.py (scikit-learn, sur le poste de développement). Ici, du Python pur.
"""
import json
import math
import re

from .config import ROOT

FILE = ROOT / "config" / "avis_modele.json"
DOUTE = "pas encore lue par l'IA, sujet douteux"
_m = None


def modele():
    global _m
    if _m is None:
        try:
            _m = json.loads(FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _m = {}
    return _m


def traits(text):
    """Compte des suites de 3 à 5 lettres (dans les mots, bornés d'espaces) et des mots seuls ou par deux."""
    chars, words = {}, {}
    for w in text.split():
        w = f" {w} "
        for n in (3, 4, 5):
            for i in range(max(1, len(w) - n + 1)):
                g = w[i:i + n]
                chars[g] = chars.get(g, 0) + 1
                if len(w) <= n:
                    break
    toks = re.findall(r"§?\w+", text)
    for n in (1, 2):
        for i in range(len(toks) - n + 1):
            g = " ".join(toks[i:i + n])
            words[g] = words.get(g, 0) + 1
    return chars, words


def texte(title, cat):
    from .press import norm
    return f"§{cat} {norm(title)}"


def note(title, cat):
    """Probabilité (0 à 1) que le titre rapporte un incident, ou None si le modèle manque."""
    m = modele()
    if not m:
        return None
    total = m["biais"]
    for counts, table in zip(traits(texte(title, cat)), (m["lettres"], m["mots"])):
        hits = [((1 + math.log(c)) * table[g][0], table[g][1]) for g, c in counts.items() if g in table]
        size = math.sqrt(sum(v * v for v, _ in hits))
        if size:
            total += sum(v * w for v, w in hits) / size
    return 1 / (1 + math.exp(-total))


def doute(e):
    """La fiche, non lue par l'IA et portée par une seule source, ressemble-t-elle aux titres écartés ?"""
    if "ai" in (e.get("tags") or []) or e.get("physical") is not None or e.get("read"):
        return False
    if len({s.get("name") for s in e.get("sources") or []}) > 1:
        return False
    p = note(e.get("title") or "", e.get("category"))
    return p is not None and p < modele()["seuil"]
