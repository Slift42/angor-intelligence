"""Construit config/foresight/chains/monde/points_monde.json : points de veille hors de France des chaînes de risque (v0.34).

Sources (référentiels figés, versionnés ; relancer l'outil seulement pour les mettre à jour) :
- villes : GeoNames (CC BY 4.0, https://www.geonames.org) via le paquet Python `geonamescache` (villes de plus de
  15 000 habitants) ; on garde la capitale de chaque pays et toutes les villes d'au moins 1 million d'habitants ;
- aéroports : paquet Python `airportsdata` (licence MIT, codes OACI/IATA et coordonnées) ; on garde la liste figée
  AEROPORTS ci-dessous (plus grands hubs et aéroports utiles aux voyageurs d'affaires, outre-mer français compris).
La France métropolitaine est exclue : elle a ses propres points (points_fr.json, préfectures et sous-préfectures).

Usage : pip install geonamescache airportsdata ; python tools/build_points_monde.py [--min-pop 1000000]
Chaque point : id, nom, type (capitale | ville | aeroport), pays (ISO 3166-1 alpha-2), dep (= pays, pour l'exposition),
lat, lon (arrondis à 0,001°), pop (0 pour un aéroport), icao et iata (aéroports).
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "config" / "foresight" / "chains" / "monde" / "points_monde.json"
FR_METRO = (41.0, 51.5, -5.5, 10.0)

AEROPORTS = """
ATL DFW DEN ORD LAX JFK LAS MCO MIA CLT SEA PHX EWR SFO IAH BOS FLL MSP LGA DTW PHL SLC IAD DCA SAN BWI TPA AUS HNL ANC
YYZ YVR YUL YYC MEX CUN GDL
GRU GIG BSB VCP BOG MDE LIM SCL EZE PTY SJO UIO CCS MVD SDQ HAV
LHR LGW MAN STN EDI DUB AMS FRA MUC BER DUS HAM MAD BCN PMI AGP LIS OPO FCO MXP VCE NAP ZRH GVA VIE BRU CPH ARN OSL HEL
WAW PRG BUD OTP ATH IST SAW AYT KEF BEG SOF LED SVO DME RIX VNO TLL ZAG LCA MLA
DXB DOH AUH RUH JED KWI BAH MCT AMM TLV BEY IKA BGW EBL
JNB CPT CAI ADD NBO LOS ABV ACC CMN RAK ALG TUN DSS ABJ DAR EBB KGL LAD MRU HRE LUN DLA NSI BKO OUA NIM NDJ KRT MPM TNR
FIH JIB LFW COO CKY FNA ROB BJL NKC LBV BZV
HND NRT KIX ICN PEK PKX PVG SHA CAN SZX CTU CKG KMG XIY HGH HKG TPE MNL CEB SGN HAN BKK DMK HKT KUL SIN CGK DPS SUB
DEL BOM BLR MAA HYD CCU CMB DAC KTM KHI LHE ISB TAS ALA NQZ ULN RGN KTI
SYD MEL BNE PER AKL CHC NAN POM NOU PPT
RUN PTP FDF CAY DZA
""".split()


def slug(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40]


def in_fr_metro(lat, lon):
    return FR_METRO[0] <= lat <= FR_METRO[1] and FR_METRO[2] <= lon <= FR_METRO[3]


def cities(min_pop):
    import geonamescache
    gc = geonamescache.GeonamesCache(min_city_population=15000)
    countries = gc.get_countries()
    by_country = {}
    for c in gc.get_cities().values():
        by_country.setdefault(c["countrycode"], []).append(c)
    out = []
    for iso, rows in sorted(by_country.items()):
        cap = (countries.get(iso) or {}).get("capital") or ""
        rows.sort(key=lambda c: -int(c["population"] or 0))
        capital = next((c for c in rows if c["name"] == cap or cap in (c.get("alternatenames") or [])), None)
        keep = {c["geonameid"]: c for c in rows if int(c["population"] or 0) >= min_pop}
        if capital:
            keep[capital["geonameid"]] = capital
        elif rows:   # capitale introuvable (nom différent) : la plus grande ville du pays
            keep[rows[0]["geonameid"]] = rows[0]
        for c in keep.values():
            lat, lon = round(float(c["latitude"]), 3), round(float(c["longitude"]), 3)
            if iso == "FR" and in_fr_metro(lat, lon):
                continue
            out.append({"id": f"w-{iso.lower()}-{slug(c['name'])}", "nom": c["name"],
                        "type": "capitale" if capital and c is capital else "ville", "pays": iso, "dep": iso,
                        "lat": lat, "lon": lon, "pop": int(c["population"] or 0)})
    return out


def airports():
    import airportsdata
    db = airportsdata.load("IATA")
    out, missing = [], []
    for code in AEROPORTS:
        a = db.get(code)
        if not a:
            missing.append(code)
            continue
        lat, lon = round(float(a["lat"]), 3), round(float(a["lon"]), 3)
        if a["country"] == "FR" and in_fr_metro(lat, lon):
            continue
        out.append({"id": f"w-apt-{code.lower()}", "nom": f"{a['city'] or a['name']} ({code})", "type": "aeroport",
                    "pays": a["country"], "dep": a["country"], "lat": lat, "lon": lon, "pop": 0,
                    "icao": a["icao"], "iata": code})
    if missing:
        print("Aéroports introuvables :", " ".join(missing))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-pop", type=int, default=1_000_000)
    args = ap.parse_args()
    pts = cities(args.min_pop) + airports()
    seen, uniq = set(), []
    for p in pts:
        if p["id"] in seen:
            p["id"] = f"{p['id']}-{len(seen)}"
        seen.add(p["id"])
        uniq.append(p)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = {"_comment": "Points de veille hors de France métropolitaine des chaînes de risque mondiales (doc/FORESIGHT_CHAINES.md). "
                       "Généré par tools/build_points_monde.py : capitales et villes d'au moins 1 million d'habitants "
                       "(GeoNames, CC BY 4.0), grands aéroports (airportsdata, MIT). dep = code pays.",
           "source": "GeoNames (CC BY 4.0), airportsdata (MIT)", "points": uniq}
    head = json.dumps({k: v for k, v in doc.items() if k != "points"}, ensure_ascii=False)[:-1]
    rows = ",\n".join(json.dumps(p, ensure_ascii=False) for p in uniq)
    OUT.write_text(f'{head}, "points": [\n{rows}\n]}}\n', encoding="utf-8")   # un point par ligne (diffs lisibles)
    n = {t: sum(1 for p in uniq if p["type"] == t) for t in ("capitale", "ville", "aeroport")}
    print(f"{len(uniq)} points ({n}) → {OUT.relative_to(ROOT)} ; pays : {len({p['pays'] for p in uniq})}")


if __name__ == "__main__":
    main()
