"""Couverture pilotée (v0.88, plan P0 n° 15/12, ligne 16) : les pays à traiter en premier par une séance autonome.

    python tools/couverture.py chemin/vers/couverture.js [--top 3]

Le fichier est publié par le robot à chaque collecte (https://angor.fr/data/couverture.js, public) : la séance autonome
le récupère (WebFetch), l'enregistre, puis lance ce script. Pour chaque pays : incidents de sécurité vus en 30 jours face
à l'habitude, médias déjà suivis (config/press_outlets.json) et sources propres (config/sources.json), pour chercher ce
qui manque : flux officiels (police, protection civile, ministères), presse régionale, agences locales ; robots=True
pour tout nouveau connecteur de presse ; jamais de source payante ni de licence interdisant l'usage commercial sans
l'accord de Stef (config/legal.json).
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from veille.couverture import outlets_by_country   # noqa: E402


def load(path):
    txt = Path(path).read_text(encoding="utf-8")
    return json.loads(txt[txt.index("{"):].rstrip().rstrip(";"))


def report(data, top=3, root=ROOT):
    try:
        from veille.geo import Countries
        by = Countries().by_iso2
    except Exception:     # noms facultatifs
        by = {}
    outlets = (json.loads((root / "config" / "press_outlets.json").read_text(encoding="utf-8")).get("countries") or {})
    med, src = outlets_by_country(root)
    n = len(data.get("rows") or [])
    lines = [f"Couverture du {str(data.get('generated', ''))[:16]} – {n} pays mal couverts ; {top} à traiter :"]
    for r in (data.get("rows") or [])[:top]:
        iso = r["iso"]
        nm = (by.get(iso) or {}).get("name_fr") or iso
        lines.append(f"\n{r['rank']}. {nm} ({iso}) – {r['live']} incidents de sécurité en 30 jours pour {r['base']} par mois "
                     f"d'habitude ({round(r['ratio'] * 100)} %), niveau {r.get('level') or '?'}")
        lines.append(f"   médias suivis : {med.get(iso, 0)} ; sources propres au pays : {src.get(iso, 0)}")
        if outlets.get(iso):
            lines.append("   déjà dans press_outlets.json : " + ", ".join(o[1] for o in outlets[iso][:12]))
    lines.append("\nÀ chercher : flux officiels (police, protection civile, ministères de l'Intérieur et de la Santé), presse "
                 "régionale et agences locales, dans la langue du pays ; robots=True ; licence vérifiée (config/legal.json).")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("fichier", nargs="?", default=str(ROOT / "docs" / "data" / "couverture.js"))
    ap.add_argument("--top", type=int, default=3)
    a = ap.parse_args(argv)
    try:
        data = load(a.fichier)
    except (OSError, ValueError) as exc:
        print(f"Fichier de couverture illisible ({exc}). Le récupérer d'abord : https://angor.fr/data/couverture.js")
        return 1
    print(report(data, a.top))
    return 0


if __name__ == "__main__":
    sys.exit(main())
