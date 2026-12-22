"""Points chauds (v0.80, plan qualité P0 n° 5 ; idée reprise de World Monitor, « convergence » : idée seulement, aucun
code repris, licence AGPL).

Un pays est un « point chaud » quand au moins 3 familles de signaux indépendantes s'y allument dans les 48 dernières
heures. Un seul flux qui s'emballe (beaucoup d'articles sur une manifestation) ne suffit pas : il faut que des natures
de signaux différentes convergent, ce qui est bien plus rarement un bruit.

Familles (une seule voix chacune, quel que soit le nombre de fiches) :
- securite : attaque, terrorisme, conflit, troubles ou crise politique de gravité ≥ 3, ou au moins 3 fiches de gravité 2 ;
- cyber : cyberattaque de gravité ≥ 2 ;
- infrastructures : coupure d'électricité ou d'internet, panne de transport, gravité ≥ 2 ;
- aleas : catastrophe naturelle de gravité ≥ 3 ;
- sante : épidémie ou alerte sanitaire de gravité ≥ 3 ;
- avis : un avis officiel aux voyageurs relevé dans les 48 h (mémoire du calcul de tendance, state.pulse_adv_changes) ;
- chaine : une chaîne de risque en pré-alerte ou en alerte sur un point du pays (résultats du passage précédent,
  data/chains*.json, 30 minutes au plus).

Seules les fiches retenues par le contrôle permanent comptent (celles du site), sans les fiches infirmées, démenties ou
non confirmées par les capteurs. Sortie publiée dans data.js (« hotspots ») ; lue par « Mon briefing », la liste des pays
et la fiche pays.
"""
import json
from datetime import timedelta
from pathlib import Path

from .model import parse_iso

WINDOW_H = 48
MIN_FAMILIES = 3
MAX_HOTSPOTS = 15
FAMILY_CATS = {
    "securite": {"armed_conflict", "attack", "terrorism", "unrest", "political"},
    "cyber": {"cyber"},
    "infrastructures": {"infrastructure"},
    "aleas": {"storm", "cyclone", "flood", "landslide", "extreme_temp", "earthquake", "wildfire", "volcano", "drought"},
    "sante": {"health"},
}
MIN_SEV = {"securite": 3, "cyber": 2, "infrastructures": 2, "aleas": 3, "sante": 3}
ORDER = ["securite", "avis", "chaine", "aleas", "sante", "infrastructures", "cyber"]
CHAIN_FILES = ("chains.json", "chains_monde.json", "chains_securite.json")


def _usable(ev):
    v = (ev.get("verified") or {}).get("status")
    return v != "false" and not ev.get("disputed") and not ev.get("unconfirmed") and ev.get("country")


def _chain_points(data_dir):
    """{iso: [(code chaîne, nom du point, niveau)]} pour les chaînes en pré-alerte ou en alerte du dernier passage."""
    out = {}
    for name in CHAIN_FILES:
        try:
            doc = json.loads((Path(data_dir) / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for r in doc.get("results") or []:
            if r.get("level") not in ("prealerte", "alerte"):
                continue
            for p in r.get("points") or []:
                if p.get("level") and p.get("level") not in ("prealerte", "alerte"):
                    continue
                iso = str(p.get("pays") or p.get("iso") or ("FR" if name == "chains.json" else "")).upper()
                if iso:
                    out.setdefault(iso, []).append((r.get("code"), p.get("nom"), r.get("level")))
    return out


def compute(events, state, now, data_dir=None):
    """Liste des points chauds, les plus convergents d'abord : [{iso, n, families: [{kind, n, top}], score}]."""
    since = now - timedelta(hours=WINDOW_H)
    fam = {}
    for ev in events:
        d = parse_iso(ev.get("date"))
        if not d or d < since or d > now + timedelta(hours=1) or not _usable(ev):
            continue
        for kind, cats in FAMILY_CATS.items():
            if ev.get("category") in cats:
                fam.setdefault(ev["country"], {}).setdefault(kind, []).append(ev)
    countries = {}
    for iso, kinds in fam.items():
        for kind, evs in kinds.items():
            strong = [e for e in evs if int(e.get("severity") or 0) >= MIN_SEV[kind]]
            if kind == "securite" and not strong and len([e for e in evs if int(e.get("severity") or 0) >= 2]) >= 3:
                strong = [e for e in evs if int(e.get("severity") or 0) >= 2]
            if strong:
                top = max(strong, key=lambda e: (int(e.get("severity") or 0), e.get("date") or ""))
                countries.setdefault(iso, {})[kind] = {"kind": kind, "n": len(strong), "sev": int(top.get("severity") or 0),
                                                       "top": {"id": top.get("id"), "title": top.get("title"),
                                                               **{k: top[k] for k in ("title_fr", "title_en") if top.get(k)}}}
    day = (now - timedelta(hours=WINDOW_H)).strftime("%Y-%m-%d")
    for iso, changes in ((state or {}).get("pulse_adv_changes") or {}).items():
        raised = [c for c in changes if c.get("date", "") >= day and (c.get("to") or 0) > (c.get("from") or 0)]
        if raised:
            c = raised[-1]
            countries.setdefault(iso, {})["avis"] = {"kind": "avis", "n": len(raised), "sev": 3,
                                                     "top": {"source": c.get("source"), "from": c.get("from"), "to": c.get("to")}}
    if data_dir:
        for iso, pts in _chain_points(data_dir).items():
            alert = any(lvl == "alerte" for _, _, lvl in pts)
            countries.setdefault(iso, {})["chaine"] = {"kind": "chaine", "n": len(pts), "sev": 4 if alert else 3,
                                                       "top": {"code": pts[0][0], "place": pts[0][1]}}
    out = []
    for iso, kinds in countries.items():
        if len(kinds) < MIN_FAMILIES:
            continue
        fams = sorted(kinds.values(), key=lambda f: ORDER.index(f["kind"]))
        out.append({"iso": iso, "n": len(fams), "families": fams, "score": len(fams) * 10 + sum(f["sev"] for f in fams)})
    out.sort(key=lambda h: (-h["score"], h["iso"]))
    return out[:MAX_HOTSPOTS]
