"""Registre des licences (v0.94, plan P0 du 15/12/2026, ligne 21) : pour chaque source et chaque service, l'usage
commercial est-il permis ? « oui », « non » ou « à demander ».

- Sources de config/sources.json : statut déduit de leur champ « license » par des règles prudentes (RULES), sauf
  décision écrite dans config/licences.json → « sources » (elle l'emporte toujours).
- Services utilisés hors de sources.json (prévisions, fonds de carte, statistiques…) : config/licences.json →
  « services », renseignés à la main.
- Mode commercial (config/settings.json → « commercial_mode ») : false (défaut, bêta gratuite) ne coupe rien ; true coupe
  les sources « non » ; "strict" coupe aussi les « à demander ». Les services ne se coupent pas ainsi (des chaînes en
  dépendent) : le registre les signale comme bloquants, et Stef décide d'un achat ou d'un remplacement.

Ce registre aide à décider ; il ne remplace pas la lecture des conditions de chaque éditeur ni l'avis d'un juriste.

    python -m veille.licences          # résumé, et doc/REGISTRE_LICENCES.md régénéré
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from .config import load_json

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "doc" / "REGISTRE_LICENCES.md"
LABEL = {"oui": "oui", "non": "non", "a_demander": "à demander"}
# Ordre important : la première règle qui correspond l'emporte.
RULES = [
    ("non", r"\bNC\b|non[- ]commercial|usage non commercial|licence commerciale requise|commercial license required"),
    ("oui", r"usage commercial permis|commerciale ou non|commercial or not|réutilisation libre, y compris commerciale"),
    ("a_demander", r"\bcontrat\b|réseaux sociaux"),
    ("oui", r"domaine public|public domain|\bCC0\b|\bCC BY\b(?![- ]NC)|licence ouverte|open licen[cs]e|"
            r"open government (licen[cs]e|data licen[cs]e)|licence du gouvernement ouvert|données ouvertes"),
    ("a_demander", r"titre \+ lien|titre, lien|titre et lien|cité avec attribution|citer|attribution|libre|usage loyal"),
]
REASON = {
    "non": "la licence exclut l'usage commercial",
    "oui": "licence ouverte ou domaine public (attribution à respecter)",
    "a_demander": "conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste",
}
PRESS_NOTE = ("titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), "
              "mais à faire confirmer avant la vente")


def classify(text):
    """(statut, raison) déduits du texte de licence d'une source."""
    t = str(text or "")
    for status, pattern in RULES:
        if re.search(pattern, t, re.I):
            if status == "a_demander" and re.search(r"titre \+ lien", t, re.I):
                return status, PRESS_NOTE
            return status, REASON[status]
    return "a_demander", "licence non renseignée ou non reconnue"


def registry(sources=None, cfg=None):
    """Lignes du registre : sources (enabled ou non) puis services."""
    sources = sources if sources is not None else load_json("sources.json")["sources"]
    cfg = cfg if cfg is not None else (load_json("licences.json", {}) or {})
    over = cfg.get("sources") or {}
    rows = []
    for s in sources:
        st, why = classify(s.get("license"))
        o = over.get(s["id"]) or {}
        if o.get("commercial") in LABEL:
            st, why = o["commercial"], o.get("note") or "décision écrite dans config/licences.json"
        rows.append({"kind": "source", "id": s["id"], "name": s.get("name", s["id"]), "enabled": bool(s.get("enabled")),
                     "license": s.get("license", ""), "commercial": st, "why": why, "action": o.get("action", "")})
    for v in cfg.get("services") or []:
        rows.append({"kind": "service", "id": v["id"], "name": v.get("name", v["id"]), "enabled": v.get("enabled", True),
                     "license": v.get("license", ""), "commercial": v.get("commercial") if v.get("commercial") in LABEL else "a_demander",
                     "why": v.get("note", ""), "action": v.get("action", ""), "used_for": v.get("used_for", "")})
    return rows


def mode(settings):
    m = (settings or {}).get("commercial_mode", False)
    return "strict" if m == "strict" else bool(m)


def cut(sources, settings, log=print, cfg=None):
    """Sources que le mode commercial interdit de collecter : ensemble d'identifiants (vide hors mode commercial)."""
    m = mode(settings)
    if not m:
        return set()
    bad = {"non"} | ({"a_demander"} if m == "strict" else set())
    rows = [r for r in registry(sources, cfg) if r["kind"] == "source" and r["enabled"]]
    out = {r["id"] for r in rows if r["commercial"] in bad}
    blockers = [r["name"] for r in registry([], cfg) if r["enabled"] and r["commercial"] == "non"]
    if out:
        log(f"  Mode commercial{' strict' if m == 'strict' else ''} : {len(out)} source(s) coupée(s) faute de licence "
            f"commerciale (voir doc/REGISTRE_LICENCES.md)")
    if blockers:
        log(f"  Mode commercial : service(s) sans licence commerciale encore utilisé(s) : {', '.join(blockers)}")
    return out


def summary(rows):
    act = [r for r in rows if r["enabled"]]
    return {k: Counter(r["commercial"] for r in act if r["kind"] == k) for k in ("source", "service")}


def markdown(rows):
    s = summary(rows)
    fmt = lambda c: " · ".join(f"{LABEL[k]} : {c.get(k, 0)}" for k in ("oui", "a_demander", "non"))   # noqa: E731
    out = ["# Registre des licences (usage commercial)", "",
           "Fichier régénéré par `python -m veille.licences` ; ne pas le modifier à la main. Décisions et services : "
           "`config/licences.json`. Aide à la décision, pas un avis juridique.", "",
           f"- Sources actives : {fmt(s['source'])}", f"- Services : {fmt(s['service'])}", "",
           "Mode commercial (`config/settings.json` → `commercial_mode`) : `false` ne coupe rien ; `true` coupe les "
           "sources « non » ; `\"strict\"` coupe aussi les « à demander ».", ""]
    for kind, title in (("service", "Services (hors sources.json)"), ("source", "Sources actives")):
        out += [f"## {title}", "", "| Usage commercial | Nom | Licence | Pourquoi | À faire |", "|---|---|---|---|---|"]
        order = {"non": 0, "a_demander": 1, "oui": 2}
        for r in sorted((r for r in rows if r["kind"] == kind and r["enabled"]), key=lambda r: (order[r["commercial"]], r["name"])):
            cell = lambda x: str(x).replace("|", "/").replace("\n", " ")   # noqa: E731
            out.append(f"| **{LABEL[r['commercial']]}** | {cell(r['name'])}{' – ' + cell(r['used_for']) if r.get('used_for') else ''} "
                       f"| {cell(r['license'])} | {cell(r['why'])} | {cell(r['action'])} |")
        out.append("")
    return "\n".join(out)


def main(argv=None):
    rows = registry()
    s = summary(rows)
    DOC.write_text(markdown(rows), encoding="utf-8")
    print(json.dumps({k: dict(v) for k, v in s.items()}, ensure_ascii=False))
    for r in rows:
        if r["enabled"] and r["commercial"] == "non":
            print(f"NON : {r['name']} ({r['kind']}) – {r['action'] or r['why']}")
    print(f"Registre écrit : {DOC.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
