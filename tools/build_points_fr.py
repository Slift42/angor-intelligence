"""Construit config/foresight/chains/points_fr.json : points de veille France des chaînes de risque (v0.33).

Source : GeoNames (CC BY 4.0, https://www.geonames.org), fichier `FR.txt` (https://download.geonames.org/export/dump/FR.zip)
ou `cities1000.txt`. On garde :
- les 96 préfectures de métropole (codes GeoNames PPLC, PPLA, PPLA2) ;
- les sous-préfectures (PPLA3) les plus peuplées, jusqu'à `--max` points au total ;
- les grands aéroports (liste figée ci-dessous, coordonnées de la piste principale arrondies à 0,01°).
Le département vient du code INSEE de la commune (colonne admin4 de GeoNames : « 29232 » → 29, « 2A004 » → 2A).

Usage : python tools/build_points_fr.py chemin/vers/FR.txt [--max 300]
Le fichier produit est un référentiel figé, versionné ; relancer l'outil seulement pour le mettre à jour.
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "config" / "foresight" / "chains" / "points_fr.json"

DEPARTEMENTS = {
    "01": "Ain", "02": "Aisne", "03": "Allier", "04": "Alpes-de-Haute-Provence", "05": "Hautes-Alpes",
    "06": "Alpes-Maritimes", "07": "Ardèche", "08": "Ardennes", "09": "Ariège", "10": "Aube", "11": "Aude",
    "12": "Aveyron", "13": "Bouches-du-Rhône", "14": "Calvados", "15": "Cantal", "16": "Charente",
    "17": "Charente-Maritime", "18": "Cher", "19": "Corrèze", "2A": "Corse-du-Sud", "2B": "Haute-Corse",
    "21": "Côte-d'Or", "22": "Côtes-d'Armor", "23": "Creuse", "24": "Dordogne", "25": "Doubs", "26": "Drôme",
    "27": "Eure", "28": "Eure-et-Loir", "29": "Finistère", "30": "Gard", "31": "Haute-Garonne", "32": "Gers",
    "33": "Gironde", "34": "Hérault", "35": "Ille-et-Vilaine", "36": "Indre", "37": "Indre-et-Loire", "38": "Isère",
    "39": "Jura", "40": "Landes", "41": "Loir-et-Cher", "42": "Loire", "43": "Haute-Loire", "44": "Loire-Atlantique",
    "45": "Loiret", "46": "Lot", "47": "Lot-et-Garonne", "48": "Lozère", "49": "Maine-et-Loire", "50": "Manche",
    "51": "Marne", "52": "Haute-Marne", "53": "Mayenne", "54": "Meurthe-et-Moselle", "55": "Meuse", "56": "Morbihan",
    "57": "Moselle", "58": "Nièvre", "59": "Nord", "60": "Oise", "61": "Orne", "62": "Pas-de-Calais",
    "63": "Puy-de-Dôme", "64": "Pyrénées-Atlantiques", "65": "Hautes-Pyrénées", "66": "Pyrénées-Orientales",
    "67": "Bas-Rhin", "68": "Haut-Rhin", "69": "Rhône", "70": "Haute-Saône", "71": "Saône-et-Loire", "72": "Sarthe",
    "73": "Savoie", "74": "Haute-Savoie", "75": "Paris", "76": "Seine-Maritime", "77": "Seine-et-Marne",
    "78": "Yvelines", "79": "Deux-Sèvres", "80": "Somme", "81": "Tarn", "82": "Tarn-et-Garonne", "83": "Var",
    "84": "Vaucluse", "85": "Vendée", "86": "Vienne", "87": "Haute-Vienne", "88": "Vosges", "89": "Yonne",
    "90": "Territoire de Belfort", "91": "Essonne", "92": "Hauts-de-Seine", "93": "Seine-Saint-Denis",
    "94": "Val-de-Marne", "95": "Val-d'Oise",
}

# Grands aéroports (trafic commercial) : code IATA, nom, département, latitude, longitude
AEROPORTS = [
    ("CDG", "Paris-Charles-de-Gaulle", "95", 49.01, 2.55), ("ORY", "Paris-Orly", "94", 48.73, 2.37),
    ("BVA", "Beauvais-Tillé", "60", 49.45, 2.11), ("NCE", "Nice-Côte d'Azur", "06", 43.66, 7.22),
    ("LYS", "Lyon-Saint-Exupéry", "69", 45.73, 5.08), ("MRS", "Marseille-Provence", "13", 43.44, 5.22),
    ("TLS", "Toulouse-Blagnac", "31", 43.63, 1.36), ("BOD", "Bordeaux-Mérignac", "33", 44.83, -0.72),
    ("NTE", "Nantes-Atlantique", "44", 47.15, -1.61), ("BSL", "Bâle-Mulhouse", "68", 47.59, 7.53),
    ("LIL", "Lille-Lesquin", "59", 50.56, 3.09), ("MPL", "Montpellier-Méditerranée", "34", 43.58, 3.96),
    ("BIQ", "Biarritz-Pays basque", "64", 43.47, -1.53), ("BES", "Brest-Bretagne", "29", 48.45, -4.42),
    ("RNS", "Rennes-Saint-Jacques", "35", 48.07, -1.73), ("SXB", "Strasbourg-Entzheim", "67", 48.54, 7.63),
    ("AJA", "Ajaccio-Napoléon-Bonaparte", "2A", 41.92, 8.80), ("BIA", "Bastia-Poretta", "2B", 42.55, 9.48),
    ("TLN", "Toulon-Hyères", "83", 43.10, 6.15), ("PUF", "Pau-Pyrénées", "64", 43.38, -0.42),
    ("CFE", "Clermont-Ferrand-Auvergne", "63", 45.79, 3.17), ("FSC", "Figari-Sud-Corse", "2A", 41.50, 9.10),
    ("GNB", "Grenoble-Alpes-Isère", "38", 45.36, 5.33), ("CMF", "Chambéry-Savoie", "73", 45.64, 5.88),
]

# communes sans code INSEE dans GeoNames (Paris est une capitale, PPLC, sans admin4)
INSEE_MANQUANTS = {"Paris": "75056"}

KIND = {"PPLC": "prefecture", "PPLA": "prefecture", "PPLA2": "prefecture", "PPLA3": "sous-prefecture"}


def slug(s):
    s = s.lower()
    for a, b in (("àâä", "a"), ("éèêë", "e"), ("îï", "i"), ("ôö", "o"), ("ùûü", "u"), ("ç", "c")):
        s = re.sub(f"[{a}]", b, s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def read_geonames(path):
    """Lignes GeoNames (format « dump ») → {name, fc, insee, lat, lon, pop}."""
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            f = line.rstrip("\n").split("\t")
            if len(f) < 15 or f[8] != "FR" or f[6] != "P":
                continue
            rows.append({"name": f[1], "fc": f[7], "insee": f[13], "lat": float(f[4]), "lon": float(f[5]),
                         "pop": int(f[14] or 0)})
    return rows


def build(cities, max_points=300):
    """Villes GeoNames → liste de points (préfectures, puis sous-préfectures par population, puis aéroports)."""
    def dep(c):
        d = (c.get("insee") or INSEE_MANQUANTS.get(c["name"], ""))[:2]
        return d if d in DEPARTEMENTS else None
    keep = [c for c in cities if c.get("fc") in KIND and dep(c) and "diocese" not in c["name"].lower()]
    pref = sorted((c for c in keep if KIND[c["fc"]] == "prefecture"), key=lambda c: -c["pop"])
    sous = sorted((c for c in keep if KIND[c["fc"]] == "sous-prefecture"), key=lambda c: -c["pop"])
    room = max(0, max_points - len(AEROPORTS))
    points, seen = [], set()
    for c in pref + sous:
        if len(points) >= room:
            break
        pid = f"fr-{dep(c).lower()}-{slug(c['name'])}"
        if pid in seen:
            continue
        seen.add(pid)
        points.append({"id": pid, "nom": c["name"], "type": KIND[c["fc"]], "dep": dep(c), "dep_nom": DEPARTEMENTS[dep(c)],
                       "lat": round(c["lat"], 3), "lon": round(c["lon"], 3), "pop": c["pop"]})
    for iata, nom, d, lat, lon in AEROPORTS:
        points.append({"id": f"fr-apt-{iata.lower()}", "nom": f"Aéroport {nom}", "type": "aeroport", "iata": iata, "dep": d,
                       "dep_nom": DEPARTEMENTS[d], "lat": lat, "lon": lon, "pop": 0})
    return points


def write(points, out=OUT):
    out.parent.mkdir(parents=True, exist_ok=True)
    doc = {"_comment": "Points de veille France des chaînes de risque (doc/FORESIGHT_CHAINES.md). Généré par "
                       "tools/build_points_fr.py depuis GeoNames (CC BY 4.0) : préfectures, sous-préfectures les plus "
                       "peuplées, grands aéroports. pop = population de la commune (GeoNames), 0 pour un aéroport.",
           "source": "GeoNames (CC BY 4.0)", "points": points}
    body = ",\n".join("    " + json.dumps(p, ensure_ascii=False) for p in points)
    head = json.dumps({k: v for k, v in doc.items() if k != "points"}, ensure_ascii=False, indent=2)[:-2]
    out.write_text(head + ',\n  "points": [\n' + body + "\n  ]\n}\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("geonames", help="FR.txt ou cities1000.txt de GeoNames")
    ap.add_argument("--max", type=int, default=300)
    args = ap.parse_args()
    pts = build(read_geonames(args.geonames), args.max)
    write(pts)
    print(f"{len(pts)} points écrits dans {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
