"""Page « Fiabilité » (v0.82, plan qualité P0 n° 7) : ce qu'Angor a vu venir, ce qu'il a raté, chiffres à l'appui.

Écrit docs/data/fiabilite.js (window.VS_FIAB) à partir :
- du bilan des chaînes de risque (veille/foresight_verif.py : 60 jours glissants), par chaîne : pré-alertes, confirmées,
  précision, détection, compétence face à la prévision naïve, nombre de pré-alertes non vérifiables ;
- des derniers exemples, erreurs comprises : pré-alertes confirmées (avec leur preuve), pré-alertes non confirmées,
  incidents graves non anticipés ;
- du jeu de test relu à la main (veille/jeu_test.py, v0.84), absent tant que Stef n'a rien relu ;
- du poids appris des sources (veille/quality.py, v0.71) : combien de sources pénalisées ou renforcées ;
- de la part des incidents placés au pays seul (veille/geoloc.py, v0.99) et de son historique quotidien ;
- du bilan de la seconde lecture par l'IA (veille/relecture.py, v0.101).

Comme tous les fichiers de docs/data, il est réservé aux comptes validés (coffre) tant qu'il n'est pas ajouté à la liste
publique de veille/vault.py : Stef relit avant de le rendre public. Rien de personnel : des prévisions en des points
fixes, des titres d'articles et des chiffres.
"""
from datetime import timezone

from . import publish

MIN_VERIFIED = 8   # pré-alertes vérifiées par les faits ; en dessous, « trop tôt pour conclure » (comme l'apprentissage)
EXAMPLES = 8


def _chain_rows(bilan, names):
    rows = []
    for code, s in (bilan.get("chaines") or {}).items():
        pre, ok = int(s.get("pre") or 0), int(s.get("pre_ok") or 0)
        rows.append({"code": code, "nom": names.get(code) or code, "pre": pre, "pre_ok": ok,
                     "non_verifiables": int(s.get("non_verifiables") or 0),
                     "precision": s.get("precision"), "detection": s.get("detection"), "competence": s.get("competence"),
                     "manques": int(s.get("manques") or 0), "mesure": pre >= MIN_VERIFIED, "validee": bool(s.get("validee")),
                     "meteo_n": int(s.get("meteo_n") or 0), "meteo_ok": int(s.get("meteo_ok") or 0)})
    rows.sort(key=lambda r: (not r["mesure"], -(r["pre"]), r["nom"]))
    return rows


def _ex(rows, keys):
    return [{k: r.get(k) for k in keys} for r in (rows or [])[:EXAMPLES]]


def payload(bilan, names, source_quality, now, jeu=None, geoloc=None, relecture=None, portee=None, fiches=None, apport=None):
    bilan = bilan or {}
    tot = bilan.get("total") or {}
    pre, ok = int(tot.get("pre") or 0), int(tot.get("pre_ok") or 0)
    nv = int(tot.get("non_verifiables") or 0)
    sq = [r for r in (source_quality or []) if r.get("n") or r.get("decisions")]
    # pénalisée : poids appris < 1, ou lettre abaissée par les décisions de l'analyste (adjust > 0) ; renforcée : l'inverse
    down = sum(1 for r in sq if (r.get("weight") or 1) < 1 or (r.get("adjust") or 0) > 0)
    up = sum(1 for r in sq if ((r.get("weight") or 1) > 1 or (r.get("adjust") or 0) < 0)
             and not ((r.get("weight") or 1) < 1 or (r.get("adjust") or 0) > 0))
    return {
        "generated": now.astimezone(timezone.utc).isoformat(),
        "window_days": 60,
        "examples_days": 14,   # les exemples viennent du bilan de la page (14 derniers jours)
        "total": {"pre": pre, "pre_ok": ok, "non_verifiables": nv, "precision": round(ok / pre, 3) if pre else None,
                  "manques": int(tot.get("manques") or 0)},
        "chaines": _chain_rows(bilan, names),
        "confirmees": _ex(bilan.get("confirmees"), ("nom_chaine", "point", "pays", "debut", "niveau", "preuves")),
        "non_confirmees": _ex(bilan.get("non_confirmees"), ("nom_chaine", "point", "pays", "debut", "niveau")),
        "manques": _ex(bilan.get("manques"), ("nom_chaine", "point", "titre", "date")),
        "sources": {"suivies": len(sq), "penalisees": down, "renforcees": up},
        "min_verified": MIN_VERIFIED,
        "jeu_test": jeu,
        "langues": bilan.get("langues"),   # v0.106 : langues des preuves des prévisions confirmées (foresight_verif)
        "geoloc": geoloc,   # v0.99 : part des incidents placés au pays seul (veille/geoloc.py)
        "fiches": fiches,   # v0.208 : recoupement, bilans chiffrés, jour par jour (veille/qualite_fiches.py)
        "apport": apport,   # v0.226 : ce que chaque média apporte, médias au repos, dépendance à Google News (veille/apport.py)
        "portee": portee,   # v0.201 : rayons d'action comparés aux dégâts recensés (veille/portee.py)
        "relecture": relecture,   # v0.101 : seconde lecture des fiches graves non recoupées (veille/relecture.py)
    }


def write(bilan, names, source_quality, now, log=print, jeu=None, geoloc=None, relecture=None, portee=None, fiches=None, apport=None):
    try:
        publish.write_js("fiabilite.js", "VS_FIAB", payload(bilan, names, source_quality, now, jeu, geoloc, relecture, portee, fiches, apport))
    except Exception as exc:   # jamais bloquant
        log(f"  Page fiabilité : sautée ({type(exc).__name__}: {exc})")
