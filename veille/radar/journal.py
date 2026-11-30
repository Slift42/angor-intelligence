"""Journal interne d'une édition du Radar (Markdown) : couverture, sources, lacunes, contrôles et points à relire.

Réservé à l'équipe (relecteur) : il part avec le brouillon, jamais avec la diffusion. Entrée : l'édition assemblée.
Sortie : texte Markdown (journal.md).
"""
from . import edition as ed

SECTIONS = [("checks", "Contrôles automatiques (checks.py)"), ("review", "À relire (médical, sûreté, opérationnel)"),
            ("unresolved", "Affirmations non résolues"), ("unavailable", "Sources indisponibles ou incomplètes"),
            ("no_update", "Sources consultées sans nouveauté"), ("checked", "Sources consultées")]


def build(edition):
    n = ed.counts(edition)
    gaps = [f"{r['code']} {r['name']}" for r in edition["regions"] if r.get("coverage") != "full"]
    lines = [f"# Radar {edition['week_start']} → {edition['week_end']} – journal interne (ne pas diffuser)", "",
             f"- Généré le {edition['generated']} (Angor {edition.get('angor_version')}, modèle {edition.get('model')})",
             f"- Candidats Angor de la semaine : {edition.get('candidates', 0)} ; fiches retenues : {n['total']} "
             f"(rouge {n['red']}, orange {n['orange']}, jaune {n['yellow']}, vert {n['green']}, gris {n['gray']})",
             f"- Coût IA estimé : {edition.get('cost_usd', 0)} USD ; recherches web : {edition.get('searches', 0)}",
             f"- Régions incomplètes : {', '.join(gaps) if gaps else 'aucune'}", ""]
    log = edition.get("log") or {}
    for key, title in SECTIONS:
        items = log.get(key) or []
        lines.append(f"## {title} ({len(items)})")
        lines += [f"- {i}" for i in items] or ["- (rien)"]
        lines.append("")
    return "\n".join(lines)
