"""Séance autonome du 7 décembre 2026 (v0.50) : vérification des 6 chaînes France élargie (français d'abord, puis les
langues de la presse frontalière : allemand, espagnol, italien, néerlandais, basque, anglais), mots exclus contre les
fausses confirmations (« delays » seul, « Rafale », « gale », « Blanche-Neige », « inondé de messages »…), et cyclones
du Pacifique central (NOAA CPHC)."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from veille import foresight_verif as fv
from veille.connectors import official_rss

ROOT = Path(__file__).resolve().parents[1]
CHAINS = ROOT / "config" / "foresight" / "chains"
NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
FRANCE = ["aeroport_voyage.json", "canicule_sante.json", "crue_habitation.json", "feu_habitation.json",
          "tempete_habitation.json", "verglas_auto.json"]


def spec(name):
    return fv._spec(json.loads((CHAINS / name).read_text(encoding="utf-8")))


def hit(name, title, cat="other"):
    return fv._matches({"cat": cat, "txt": fv._norm(title), "source": "Presse"}, spec(name))


VRAIS = [
    ("aeroport_voyage.json", ["Brouillard : 40 vols annulés à Roissy", "Grève des contrôleurs aériens à Orly",
                              "L'aéroport de Nice paralysé par la neige", "Trafic aérien perturbé à Lyon-Saint-Exupéry",
                              "Flights cancelled at Paris CDG", "EuroAirport: Flüge gestrichen wegen Nebel",
                              "Aeropuerto de Biarritz: vuelos cancelados", "Nizza, voli cancellati per sciopero"]),
    ("canicule_sante.json", ["Canicule : 3 morts dans le Var", "Épisode caniculaire en Alsace",
                             "Coups de chaleur : les urgences saturées", "Hitzewelle am Oberrhein", "Ola de calor en Perpiñán",
                             "Ondata di calore in Liguria"]),
    ("crue_habitation.json", ["Inondations dans le Gard : 200 sinistrés", "Le Rhône en crue", "Coulées de boue à Menton",
                              "Rivière en crue : la Vézère sortie de son lit", "Hochwasser in Straßburg",
                              "Inundaciones en Irún", "Alluvione a Ventimiglia", "Wateroverlast in Kortrijk"]),
    ("feu_habitation.json", ["Incendies de forêt dans les Landes", "Feu de garrigue près de Nîmes : 300 hectares brûlés",
                             "Feux de végétation dans l'Aude", "Incendios forestales en Girona", "Incendio boschivo a Ventimiglia",
                             "Waldbrände im Elsass"]),
    ("tempete_habitation.json", ["Tempête Ciarán : 1,2 million de foyers privés d'électricité", "Rafales à 150 km/h en Bretagne",
                                 "Toitures arrachées à Brest", "Mini-tornade dans le Nord", "Sturmböen im Saarland",
                                 "Temporal en el País Vasco", "Windhoos richt schade in Ieper"]),
    ("verglas_auto.json", ["Verglas : carambolage sur l'A7", "Routes verglacées en Haute-Loire", "Chutes de neige : poids lourds bloqués",
                           "Naufragés de la route sur l'A75", "Glatteis: Massenkarambolage auf der A5", "Nevada en Navarra",
                           "Gelicidio in Valle d'Aosta", "Gladheid zorgt voor ongevallen"]),
]
FAUX = [
    ("aeroport_voyage.json", ["Trial delays in Paris court", "Privatisation de l'aéroport de Toulouse",
                              "Classement des aéroports : Nice deuxième", "Best airport in Europe award"]),
    ("tempete_habitation.json", ["Dassault livre 12 Rafale à l'Inde", "Épidémie de gale dans une école",
                                 "Tempête politique à l'Assemblée", "Arrivé en trombe, le maire s'explique",
                                 "Sturm Graz gewinnt", "Rafales de tirs à Marseille"]),
    ("verglas_auto.json", ["Blanche-Neige au cinéma", "Canons à neige dans les stations", "Snowden demande l'asile",
                           "Sierra Nevada : la station ouvre"]),
    ("crue_habitation.json", ["Un standard inondé de messages", "Marché inondé de produits chinois", "La vérité crue",
                              "A landslide victory for the mayor"]),
    ("feu_habitation.json", ["Exercice incendie de forêt à Draguignan"]),
]


@pytest.mark.parametrize("name,titles", VRAIS)
def test_titres_confirment(name, titles):
    assert [t for t in titles if not hit(name, t)] == []


@pytest.mark.parametrize("name,titles", FAUX)
def test_faux_positifs_ecartes(name, titles):
    assert [t for t in titles if hit(name, t)] == []


def test_delays_seul_ne_confirme_plus():
    assert not hit("aeroport_voyage.json", "Delays expected on the A6 after works")
    assert hit("aeroport_voyage.json", "Flight delays at Marseille airport")


def test_categorie_prime_sur_mot_exclu():
    assert hit("tempete_habitation.json", "Tempête politique et tempête réelle", cat="storm")


def test_chaines_france_frontalieres():
    """Les points France proches d'une frontière (Strasbourg, Bâle-Mulhouse, Nice, Biarritz, Lille) sont aussi couverts
    par la presse voisine : chaque chaîne France doit avoir au moins 20 mots et des mots en allemand, espagnol ou
    italien, néerlandais ou basque, en plus du français et de l'anglais."""
    marqueurs = {"de": ("flughafen", "hitze", "hochwasser", "waldbrand", "sturm", "glatteis"),
                 "es_it": ("aeropuerto", "ola de calor", "ondata", "inundac", "incendio", "temporal", "nieve", "voli", "alluvione"),
                 "nl_eu": ("luchthaven", "hittegolf", "overstroming", "bosbrand", "windhoos", "gladheid", "aireportu",
                           "bero", "uholde", "baso", "ekaitz", "elurte")}
    for name in FRANCE:
        v = spec(name)
        mots = [fv._norm(w) for w in v["mots"]]
        assert len(mots) >= 20, name
        for lang, roots in marqueurs.items():
            assert any(w.startswith(roots) for w in mots), (name, lang)
        for w in v.get("mots_exclus") or []:
            assert w.strip() and w == w.strip(), (name, w)


def test_chaines_france_mots_uniques():
    for name in FRANCE:
        mots = [fv._norm(w) for w in spec(name)["mots"]]
        assert len(mots) == len(set(mots)), name


# ------------------------------------------------------------------ NOAA CPHC : Pacifique central
RSS = """<?xml version="1.0"?><rss version="2.0"><channel>{}</channel></rss>"""
ITEM = ("<item><title>{t}</title><description>{d}</description><pubDate>{p}</pubDate>"
        "<link>https://www.nhc.noaa.gov/text/refresh/MIATCPCP{n}.shtml</link><guid>cp-{n}</guid></item>")


def _cfg():
    src = json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]
    return next(s for s in src if s.get("id") == "nhc_cpac")


def test_cphc_declaration():
    cfg = _cfg()
    ep = next(s for s in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]
              if s.get("id") == "nhc_epac")
    assert cfg["enabled"] and cfg["type"] == "official_rss" and cfg["url"].endswith("/index-cp.xml")
    assert cfg["source"] == "NOAA NHC" and cfg["category"] == "cyclone" and "Domaine public" in cfg["license"]
    assert {k: cfg[k] for k in ("keep", "group", "severity_words", "max_age_days")} == \
        {k: ep[k] for k in ("keep", "group", "severity_words", "max_age_days")}


def test_cphc_un_bulletin_par_cyclone_et_verification(countries):
    cfg = _cfg()
    rows = [("Hurricane Kilo Public Advisory Number 12", "...KILO A MAJOR HURRICANE... LOCATION...16.1N 160.4W", 2),
            ("Hurricane Kilo Public Advisory Number 13", "...KILO STRENGTHENS... LOCATION...16.4N 161.0W", 1),
            ("Tropical Storm Lana Public Advisory Number 3", "LOCATION...12.0N 150.2W", 1),
            ("Tropical Weather Outlook", "No tropical cyclones are expected", 1),          # pas un bulletin : écarté
            ("Hurricane Iona Public Advisory Number 30", "LOCATION...15.0N 170.0W", 120)]  # trop ancien : écarté
    xml = RSS.format("".join(ITEM.format(t=t, d=d, n=i, p=(NOW - timedelta(hours=h)).strftime("%a, %d %b %Y %H:%M:%S GMT"))
                             for i, (t, d, h) in enumerate(rows)))
    ctx = SimpleNamespace(now=NOW, countries=countries, log=print, state={}, purge=[], advisories={},
                          prefetch={cfg["url"]: SimpleNamespace(content=xml.encode())})
    out = official_rss.fetch(cfg, ctx)
    assert sorted(e["title"] for e in out) == ["Hurricane Kilo Public Advisory Number 13",
                                                "Tropical Storm Lana Public Advisory Number 3"]
    kilo = next(e for e in out if "Kilo" in e["title"])
    assert kilo["category"] == "cyclone" and kilo["source"] == "NOAA NHC" and kilo["severity"] >= 3
    assert abs(kilo["lat"] - 16.4) < 0.01 and abs(kilo["lon"] + 161.0) < 0.01
    # la fiche est un incident constaté (pas une vigilance) et confirme la chaîne mondiale « tempête »
    inc = fv.observed([{**kilo, "date": NOW.isoformat()}])
    assert len(inc) == 1
    assert fv._matches(inc[0], fv._spec(json.loads((CHAINS / "monde" / "tempete_monde.json").read_text(encoding="utf-8"))))
