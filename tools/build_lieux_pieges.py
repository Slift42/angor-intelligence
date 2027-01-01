"""Mots courants qui sont aussi un nom de ville (v0.224) : config/lieux_pieges.json, lu par veille/lieu.py.

    « פונה » (évacué, hébreu) est aussi Pune ; « peste » (plus de, roumain) est aussi Pest ; « dabei » (allemand) est aussi Dubaï.
GeoNames donne à chaque ville ses variantes dans toutes les langues. Une variante fréquente dans une langue quelconque n'est retenue
comme lieu que si la phrase le confirme (préposition de lieu). Outil de développement, à relancer seulement si la règle change :
    pip install wordfreq geonamescache ; python tools/build_lieux_pieges.py
Fréquences : wordfreq (licence Apache 2.0, données CC BY-SA 4.0) ; villes : GeoNames (CC BY 4.0), dans data/geonames/cities15000.txt.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "config" / "lieux_pieges.json"
LATIN = "en fr es pt it de nl ro pl cs id ms tr sv nb da fi hu sh lt lv ca sk sl is vi fil".split()
SCRIPTS = [(r"[a-z]", LATIN, None), (r"[а-яёіїєґ]", ["ru", "uk", "bg", "mk"], None), (r"[α-ωά-ώ]", ["el"], None),
           (r"[א-ת]", ["he"], {"IL", "PS"}),
           (r"[ء-ي]", ["ar", "fa", "ur"], set("DZ BH EG IQ JO KW LB LY MA MR OM PS QA SA SD SY TN AE YE IR AF PK TD DJ SO IL IN".split())),
           (r"[ऀ-ॿ]", ["hi"], {"IN", "NP"}), (r"[ঀ-৿]", ["bn"], {"BD", "IN"}), (r"[஀-௿]", ["ta"], {"IN", "LK"})]
ZIPF, HOME_ZIPF, BIG, LOCAL = 4.0, 4.6, 1_000_000, 200_000
# grandes villes dont la variante est quand même un mot courant (relu à la main)
ALWAYS = {"peste", "פונה", "vine", "dabei", "siano", "varsa", "sino", "lima", "pune"}
NEVER = {"lima", "pune"}


def main():
    from wordfreq import zipf_frequency
    from veille import geo, press
    gaz = press.gazetteer(geo.Countries(), print)
    seen = {}
    for iso, d in gaz.by_country.items():
        for k, e in d.items():
            if " " in k or k.isdigit():
                continue
            s = seen.setdefault(k, {"pop": 0, "own": False, "iso": iso, "name": e[0]})
            s["own"] = s["own"] or press.norm(e[0]) == k
            if e[3] > s["pop"]:
                s.update(pop=e[3], iso=iso, name=e[0])
    traps, big = [], []
    for k, s in seen.items():
        langs, home = next(((ls, h) for rx, ls, h in SCRIPTS if re.search(rx, k)), ([], None))
        if not langs or max(zipf_frequency(k, x) for x in langs) < ZIPF:
            continue
        f = max(zipf_frequency(k, x) for x in langs)
        if k in ALWAYS - NEVER:
            traps.append(k)
        elif home is not None:   # écriture sans majuscules : un nom de ville du pays même est fréquent parce que c'est une ville
            if not (s["pop"] >= BIG or (s["iso"] in home and (s["pop"] >= LOCAL or f < HOME_ZIPF))):
                traps.append(k)
        elif press.norm(s["name"]).split(" ")[0] == k:   # « Johor » pour Johor Bahru
            continue
        elif not s["own"]:
            (big if s["pop"] >= BIG else traps).append(k if s["pop"] < BIG else f"{k}={s['name']}")
    OUT.write_text(json.dumps({"_comment": "Produit par tools/build_lieux_pieges.py ; ne pas modifier à la main. Mots courants qui sont aussi "
                                           "une variante de nom de ville.", "mots": sorted(traps)}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"{len(traps)} mots pièges ; grandes villes laissées : {', '.join(sorted(big))}")


if __name__ == "__main__":
    main()
