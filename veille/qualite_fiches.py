"""Qualité des fiches publiées, mesurée à chaque collecte (v0.208) : recoupement, bilans chiffrés, précision du lieu.

Une règle qui améliore le tri ne vaut que si l'effet se voit dans la durée. On suit donc, sur les incidents de presse et GDELT des
7 derniers jours (les capteurs et bulletins officiels n'ont pas besoin d'être recoupés) :
- la part recoupée par au moins deux sources INDÉPENDANTES (veille/corroborate.py : les reprises d'un même titre ne comptent pas) ;
- la part de fiches graves (3 et 4) recoupées, celle qui compte le plus ;
- la part avec un bilan chiffré, et celles où les sources divergent (veille/bilan_humain.py) ;
- la part placée à la ville ou plus précisément.
Un point par jour, 90 jours, dans la mémoire du robot (state.qualite_hist). Rien de personnel : des comptes de fiches.
"""
from datetime import timedelta

from .model import parse_iso

DAYS, KEEP = 7, 90


def _share(n, d):
    return round(n / d, 3) if d else None


def measure(events, now):
    since = now - timedelta(days=DAYS)
    rows = [e for e in events if e.get("source") in ("Press", "GDELT") and e.get("date") and since <= parse_iso(e["date"]) <= now + timedelta(hours=2)]
    multi = [e for e in rows if ((e.get("corroboration") or {}).get("independent") or 1) >= 2]
    grave = [e for e in rows if (e.get("severity") or 0) >= 3]
    toll = [e for e in rows if e.get("toll")]
    return {"n": len(rows), "recoupees": _share(len(multi), len(rows)), "graves": len(grave),
            "graves_recoupees": _share(sum(1 for e in grave if ((e.get("corroboration") or {}).get("independent") or 1) >= 2), len(grave)),
            "chiffrees": _share(len(toll), len(rows)), "divergentes": sum(1 for e in toll if "lo" in e["toll"]),
            "ville": _share(sum(1 for e in rows if e.get("precision") in ("exact", "city")), len(rows)),
            "reunies": sum(len(e.get("merged") or []) for e in rows)}


def run(events, state, now, log=print):
    """Mesure, historise, journalise ; renvoie le bloc de la page « Fiabilité » (jamais bloquant)."""
    try:
        m = measure(events, now)
        hist = state.setdefault("qualite_hist", {})
        if m["n"]:
            hist[now.date().isoformat()] = [m["n"], m["recoupees"], m["graves_recoupees"], m["chiffrees"], m["ville"]]
            log(f"  Qualité des fiches (presse, 7 jours) : {m['n']} incident(s), {round(100 * m['recoupees'])} % recoupés par 2 sources "
                f"indépendantes ou plus ({round(100 * (m['graves_recoupees'] or 0))} % des graves), {round(100 * m['chiffrees'])} % avec un bilan chiffré")
        cut = (now.date() - timedelta(days=KEEP)).isoformat()
        for d in [d for d in hist if d < cut]:
            del hist[d]
        return {**m, "historique": [{"jour": d, "n": v[0], "recoupees": v[1], "graves": v[2], "chiffrees": v[3], "ville": v[4]} for d, v in sorted(hist.items())]}
    except Exception as exc:
        log(f"  Qualité des fiches : sautée ({type(exc).__name__}: {exc})")
        return None
