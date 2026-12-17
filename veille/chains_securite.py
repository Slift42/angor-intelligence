"""Chaînes de risque sécuritaires et politiques (v0.35) : le même moteur que la météo, appliqué aux troubles, à la
violence, au terrorisme, à la criminalité et à l'instabilité politique, dans le monde entier (France comprise).

Une chaîne relie des **conditions mesurables** à une conséquence. Ici, les variables ne viennent pas de prévisions
météo mais de ce qu'Angor collecte déjà :
- incidents géolocalisés des 30 derniers jours (événements de la carte) autour de chaque point : nombres sur 7 jours
  et **anomalies** (7 derniers jours rapportés au rythme des 23 jours précédents) par famille : troubles civils,
  violences (attaque, terrorisme, conflit armé), terrorisme sur 30 jours, criminalité, crise politique ;
- agenda (veille/agenda.py) : élections (fenêtre J-3 à J+3), grèves annoncées dans le pays, fêtes religieuses et jours
  fériés (rassemblements) ;
- niveau Angor du pays (1 à 5) et Pulse (indice de stabilité, baisse sur 7 jours).
- avis officiels sur le transport (v0.39, veille/transport.py) : bulletin de zone de conflit de l'EASA en vigueur pour
  l'espace aérien du pays (`czib_actif`), avis de sûreté maritime de la MARAD visant ses eaux (`avis_maritime`).
- pannes d'électricité (v0.60) : jours du mois où une panne de courant a été constatée dans le pays (coupure d'internet
  de cause « électricité » mesurée par Cloudflare Radar, ou incident « infrastructure » de la presse dont le titre parle
  de courant, de délestage ou de black-out, en 20 langues), et grande panne nationale récente.
- câbles sous-marins (v0.113, chaîne CABLE_SOUS_MARIN) : jours du mois où un câble sous-marin a été coupé dans le
  pays (cause « câble coupé » de Cloudflare Radar, ou presse qui parle de câble sous-marin, en 15 langues).
- vie chère (v0.63, chaîne VIE_CHERE_TROUBLES) : hausse des prix de détail des céréales et des carburants sur 12 mois
  et sur 3 mois (médiane des marchés du PAM, veille/indicators.py, via HDX HAPI) et troubles civils dans tout le pays
  (toutes précisions, 7 jours et anomalie), parce que la colère contre les prix se répand d'une ville à l'autre.
- menace maritime (v0.64, chaîne MENACE_MARITIME) : incidents de piraterie, d'abordage, de détournement ou d'attaque
  de navires à moins de 300 km (NGA ASAM, étiquette `maritime`, et presse dont le titre parle de navires, en 20
  langues), sur 30 et 7 jours, évalués aux grands ports et détroits (points_maritimes.json, type `port`).
Ces faits sont projetés sur les 7 jours à venir (persistance), sauf l'agenda, daté. Points : capitales et villes du
monde (points_monde.json) et préfectures françaises. Chaînes : config/foresight/chains/securite/*.json.

Aucune donnée personnelle : des comptes d'incidents par zone, jamais des personnes.
"""
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from . import chains, chains_monde, foresight_verif

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "config" / "foresight" / "chains" / "securite"
H = 3600
FAMILIES = {   # variable : (catégories d'incidents, rayon en km)
    "troubles": ({"unrest"}, 100),
    "violences": ({"attack", "terrorism", "armed_conflict"}, 100),
    "crime": ({"crime"}, 50),
    "politique": ({"political", "diplomatic"}, 300),
}
TERROR = ({"terrorism", "attack"}, 200)
VARIABLES = ["troubles_7j", "troubles_anomalie", "violences_7j", "violences_anomalie", "crime_7j", "crime_anomalie",
             "politique_7j", "terrorisme_30j", "election_proche", "greve_annoncee", "rassemblement", "niveau_pays",
             "pulse", "pulse_baisse_7j", "epidemie_pays_7j", "epidemie_pays_30j", "epidemie_anomalie", "coupure_internet_7j",
             "czib_actif", "avis_maritime", "cyber_pays_7j", "cyber_pays_30j", "cyber_anomalie", "alerte_cert_7j",
             "panne_elec_7j", "panne_elec_30j", "panne_elec_nationale_7j", "prix_alim_12m", "prix_alim_3m",
             "prix_carbu_12m", "prix_carbu_3m", "troubles_pays_7j", "troubles_pays_anomalie", "maritime_30j",
             "maritime_7j", "maritime_anomalie", "cable_coupe_7j", "cable_coupe_30j"]
DEFAULTS = {"enabled": True, "node_timeout_s": 90, "max_points_out": 60}


def load(directory=DIR):
    chs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(directory).glob("*.json"))
           if not p.name.startswith("points_")]
    _, world = chains_monde.load()
    _, fr = chains.load()
    pts = [{**p, "dep": p["pays"]} for p in world if p.get("type") in ("capitale", "ville")]
    pts += [{**p, "pays": "FR", "dep": "FR", "type": "ville" if p["type"] != "prefecture" or p["dep"] != "75" else "capitale"}
            for p in fr if p.get("type") == "prefecture"]
    ports = Path(directory) / "points_maritimes.json"   # v0.64 : ports et détroits (chaîne MENACE_MARITIME seulement)
    if ports.exists():
        pts += json.loads(ports.read_text(encoding="utf-8"))["points"]
    return chs, pts


def _ts(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()
    except (TypeError, ValueError):
        return None


def _grid(events, cats):
    """Incidents des catégories `cats`, rangés par case de 1° : {(lat, lon): [(lat, lon, t)]}."""
    g = {}
    for e in events or []:
        if e.get("category") not in cats:
            continue
        t = _ts(e.get("date"))
        try:
            la, lo = float(e["lat"]), float(e["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if t is None or e.get("precision") == "country":   # un incident placé au centre du pays ne dit rien d'une ville
            continue
        g.setdefault((math.floor(la), math.floor(lo)), []).append((la, lo, t))
    return g


def _near(grid, p, km, t0, t1):
    reach = int(km // 100) + 1
    gy, gx = math.floor(p["lat"]), math.floor(p["lon"])
    n = 0
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            for la, lo, t in grid.get((gy + dy, gx + dx), ()):
                if t0 <= t <= t1 and chains_monde._km(p["lat"], p["lon"], la, lo) <= km:
                    n += 1
    return n


def _anomaly(recent, prior):
    """7 derniers jours rapportés au rythme des 23 jours précédents (+1 pour ne pas diviser par zéro)."""
    return round(recent / (prior / 23 * 7 + 1), 2)


def _days(agenda, types, iso, before=0, after=0):
    """Intervalles [début, fin] (secondes) des entrées d'agenda d'un type, pour un pays (ou mondiales, iso absent)."""
    out = []
    for a in agenda or []:
        if a.get("type") not in types or (a.get("iso") and a["iso"].upper() != iso):
            continue
        d0, d1 = _ts(f"{a['d']}T00:00:00+00:00"), _ts(f"{a.get('e') or a['d']}T23:59:59+00:00")
        if d0 and d1:
            out.append((d0 - before * 86400, d1 + after * 86400))
    return out


def _health_by_country(events, now_s, category="health"):
    """Épidémies (catégorie health) par pays, toutes précisions (une alerte OMS vise souvent un pays entier) :
    {pays: (7 derniers jours, 23 jours précédents)}. Même calcul pour les cyberattaques (`category="cyber"`, v0.49)."""
    out = {}
    for e in events or []:
        if e.get("category") != category or not e.get("country"):
            continue
        t = _ts(e.get("date"))
        if t is None or t < now_s - 30 * 86400:
            continue
        a, b = out.get(e["country"].upper(), (0, 0))
        out[e["country"].upper()] = (a + 1, b) if t >= now_s - 7 * 86400 else (a, b + 1)
    return out


def _cert_by_country(news, now_s):
    """Alertes cyber des CERT nationaux (Fil, catégorie cyber, pays du flux) des 7 derniers jours : {pays: nombre}.
    Les lignes sans pays (CISA KEV, CERT-EU, CERT-FR) ne visent pas un pays en particulier et ne comptent pas."""
    out = {}
    for n in news or []:
        t = _ts(n.get("date"))
        if n.get("category") != "cyber" or not n.get("country") or t is None or not now_s - 7 * 86400 <= t <= now_s + H:
            continue
        out[n["country"].upper()] = out.get(n["country"].upper(), 0) + 1
    return out


# causes de coupure sans lien avec une crise politique (étiquettes posées par Cloudflare Radar, v0.41)
OUTAGE_NON_POLITICAL = {"power", "weather", "earthquake", "fire", "cable-cut", "technical"}


def _outages_by_country(events, now_s):
    """Coupures d'internet nationales mesurées sur 7 jours, par pays : IODA (v0.36) et Cloudflare Radar (v0.41).
    Une coupure dont la cause connue est une panne électrique, une intempérie, un câble… ne compte pas comme signal
    politique ; une même coupure vue par les deux réseaux le même jour compte une fois."""
    days = {}
    for e in events or []:
        t = _ts(e.get("date"))
        if e.get("source") not in ("IODA", "Cloudflare Radar") or not e.get("country") or t is None or t < now_s - 7 * 86400:
            continue
        if OUTAGE_NON_POLITICAL & set(e.get("tags") or []):
            continue
        days.setdefault(e["country"].upper(), set()).add(t // 86400)
    return {iso: len(d) for iso, d in days.items()}


# Pannes d'électricité (v0.60, chaîne PANNE_ELECTRIQUE). Mots cherchés dans le titre et le résumé (normalisés, sans
# accents) des incidents « infrastructure » : un déraillement ou un effondrement n'est pas une panne de courant. Ils
# reprennent les mots du bloc `verification` de la chaîne (tests/test_pannes_electricite.py le contrôle).
POWER_WORDS = ["power outage", "power cut", "power failure", "power blackout", "blackout", "load shedding", "load-shedding",
               "loadshedding", "brownout", "grid collapse", "grid failure", "without electricity", "without power",
               "coupure de courant", "coupures de courant", "panne d'électricité", "panne d’électricité", "panne de courant",
               "délestage",
               "sans électricité", "apagón", "corte de luz", "cortes de luz", "corte de energía", "cortes de energía",
               "racionamiento eléctrico", "racionamiento de energía", "sin luz", "apagão", "falta de energia",
               "queda de energia", "stromausfall", "black-out", "elektrik kesintisi", "отключение электроэнергии",
               "отключения электроэнергии", "отключение света", "блэкаут", "انقطاع الكهرباء", "انقطاع التيار",
               "قطعی برق", "خاموشی", "لوڈشیڈنگ", "لوڈ شیڈنگ", "بجلی کا بریک ڈاؤن", "बिजली गुल", "बिजली कटौती",
               "लोडशेडिंग", "বিদ্যুৎ বিভ্রাট", "লোডশেডিং", "停电", "停電", "大停電", "정전", "mất điện", "pemadaman listrik",
               "listrik padam", "gangguan bekalan elektrik", "walang kuryente", "kukatika kwa umeme", "mgao wa umeme",
               "ไฟดับ"]
POWER_EXCLUDE = ["itinéraire de délestage", "itinéraires de délestage", "route de délestage", "media blackout", "news blackout",
                 "information blackout", "communications blackout", "blackout period",
                 "blackout friday", "blackout tuesday", "blackout dates", "electoral blackout", "silencio electoral",
                 "apagón informativo", "apagón de internet", "internet blackout", "blackout di internet", "blackout total de internet"]
NATIONWIDE_WORDS = ["nationwide blackout", "nationwide power outage", "national blackout", "national grid collapse",
                    "total blackout", "countrywide blackout", "apagón nacional", "apagón general", "apagón total",
                    "apagão nacional", "apagão geral", "black-out général", "panne générale d'électricité",
                    "panne générale d’électricité"]


# v0.113 : câbles sous-marins coupés (chaîne CABLE_SOUS_MARIN). Cloudflare Radar donne la cause « cable cut » (étiquette
# `cable-cut`) ; la presse en parle dans sa langue. Une coupure de câble se répare en semaines (navire câblier) : la
# connexion du pays reste dégradée, ce que la chaîne prévoit.
CABLE_WORDS = ["submarine cable", "undersea cable", "subsea cable", "sea cable", "cable cut", "cable cuts", "damaged cable",
               "cable damage", "câble sous-marin", "câbles sous-marins", "câble sectionné", "cable submarino",
               "cables submarinos", "cabo submarino", "cabos submarinos", "cavo sottomarino", "cavi sottomarini",
               "unterseekabel", "seekabel", "onderzeese kabel", "kabel bawah laut", "denizaltı kablosu",
               "подводный кабель", "подводного кабеля", "كابل بحري", "الكابلات البحرية", "كابلات بحرية", "海底电缆",
               "海底光缆", "海底ケーブル", "해저 케이블", "cáp quang biển", "สายเคเบิลใต้น้ำ"]


def _cable_by_country(events, now_s):
    """Câbles sous-marins coupés par pays : {pays: (jours sur 7 j, jours sur 30 j)}. Fiches Cloudflare Radar de cause
    « câble coupé » et incidents « infrastructure » ou « cyber » de la presse qui parlent de câble sous-marin ; un jour
    compte une fois."""
    norm = foresight_verif._norm
    words = [norm(w) for w in CABLE_WORDS]
    days = {}
    for e in events or []:
        t = _ts(e.get("date"))
        iso = str(e.get("country") or "").upper()
        if not iso or t is None or not now_s - 30 * 86400 <= t <= now_s + H:
            continue
        radar = e.get("source") == "Cloudflare Radar" and "cable-cut" in (e.get("tags") or [])
        press = e.get("category") in ("infrastructure", "cyber") and e.get("source") not in ("Cloudflare Radar", "IODA") \
            and foresight_verif.word_match(norm(f"{e.get('title') or ''} {e.get('summary') or ''}"), words)
        if radar or press:
            days.setdefault(iso, set()).add(int(t // 86400))
    d7 = (now_s - 7 * 86400) // 86400
    return {iso: (sum(1 for x in d if x >= d7), len(d)) for iso, d in days.items()}


def _power_by_country(events, now_s):
    """Pannes de courant constatées par pays sur 30 jours : {pays: (jours sur 7 j, jours sur 30 j, panne nationale sur 7 j)}.
    Fiches Cloudflare Radar de cause « électricité » (étiquette `power`) et incidents « infrastructure » dont le texte
    parle de courant ; un jour compte une fois quel que soit le nombre de fiches (une même panne vue par plusieurs
    journaux, ou par la presse et par Cloudflare)."""
    norm = foresight_verif._norm
    words, excl, nat = [norm(w) for w in POWER_WORDS], [norm(w) for w in POWER_EXCLUDE], [norm(w) for w in NATIONWIDE_WORDS]
    days, national = {}, set()
    for e in events or []:
        t = _ts(e.get("date"))
        iso = str(e.get("country") or "").upper()
        if not iso or t is None or not now_s - 30 * 86400 <= t <= now_s + H:
            continue
        tags = set(e.get("tags") or [])
        txt = norm(f"{e.get('title') or ''} {e.get('summary') or ''}")
        radar = e.get("source") == "Cloudflare Radar" and "power" in tags
        press = e.get("category") == "infrastructure" and e.get("source") not in ("Cloudflare Radar", "IODA") \
            and foresight_verif.word_match(txt, words, excl)
        if not (radar or press):
            continue
        days.setdefault(iso, set()).add(int(t // 86400))
        if t >= now_s - 7 * 86400 and ((radar and "nationwide" in tags) or (press and foresight_verif.word_match(txt, nat))):
            national.add(iso)
    out = {}
    for iso, d in days.items():
        out[iso] = (sum(1 for x in d if x >= (now_s - 7 * 86400) // 86400), len(d), int(iso in national))
    return out


# Vie chère (v0.63) : mots d'une manifestation ou d'une émeute contre les prix, les taxes ou la fin des subventions
# (normalisés, sans accents ; racines `*`). Utilisés par la vérification de VIE_CHERE_TROUBLES (catégorie `unrest` ET
# un de ces mots, `mots_requis`) : tests/test_vie_chere.py contrôle que la chaîne reprend exactement ces listes.
COST_WORDS = ["cost of living", "cost-of-living", "price hike", "price rise", "price increase", "rising prices",
              "high prices", "food prices", "food price", "fuel price", "fuel prices", "petrol price", "fuel subsidy",
              "fuel subsidies", "subsidy removal", "subsidy cut", "bread price", "bread prices", "food riot", "bread riot",
              "fuel protest", "hunger protest", "tax hike", "finance bill", "inflation", "vie chère", "cherté de la vie",
              "hausse des prix", "flambée des prix", "prix du carburant", "prix des carburants", "prix du pain",
              "émeute de la faim", "émeutes de la faim", "subventions", "carestía", "costo de vida", "alza de precios",
              "aumento de precios", "gasolinazo", "precio de la gasolina", "precio del combustible", "subsidio",
              "subsidios", "custo de vida", "carestia", "alta dos preços", "aumento dos preços", "preço dos combustíveis",
              "preço da gasolina", "teuerung", "preiserhöhung*", "hayat pahalılığı", "zam protestosu", "akaryakıt zammı",
              "подорожани*", "рост цен", "цены на бензин", "цен на топливо", "غلاء", "ارتفاع الأسعار",
              "ارتفاع اسعار", "أسعار الوقود", "أسعار الخبز", "رفع الدعم", "گرانی", "افزایش قیمت", "قیمت بنزین",
              "مہنگائی", "महंगाई", "महँगाई", "मूल्य वृद्धि", "দ্রব্যমূল্য", "মূল্যবৃদ্ধি", "物价", "涨价", "物価高",
              "値上げ", "물가", "kenaikan harga", "harga bbm", "kenaikan bbm", "kos sara hidup", "mataas na presyo",
              "taas-presyo", "giá xăng", "giá cả", "ค่าครองชีพ", "gharama ya maisha", "bei ya mafuta", "kupanda kwa bei",
              "tsadar rayuwa", "ኑሮ ውድነት", "የዋጋ ንረት"]
COST_EXCLUDE = ["stock price", "share price", "price of freedom", "inflation reduction act", "ticket prices"]


def _prices(indicators):
    """Hausse médiane des prix du PAM par pays (veille/indicators.assemble) : {pays: {variable: % ou None}}."""
    out = {}
    for iso, rec in (indicators or {}).items():
        wfp = (rec or {}).get("wfp") or {}
        food, fuel = wfp.get("food") or {}, wfp.get("fuel") or {}
        out[str(iso).upper()] = {"prix_alim_12m": food.get("yoy"), "prix_alim_3m": food.get("m3"),
                                 "prix_carbu_12m": fuel.get("yoy"), "prix_carbu_3m": fuel.get("m3")}
    return out


# Menace maritime (v0.64) : mots d'un incident visant un navire (normalisés, sans accents ; racines `*`). Les écritures
# sans espaces sont cherchées telles quelles : on évite les mots qui y sont ambigus (« जहाज » et « جہاز » désignent aussi
# un avion, « เรือ » entre dans « prison », « کشتی » veut aussi dire « lutte »). Repris par le bloc `verification` de
# MENACE_MARITIME (tests/test_menace_maritime.py le contrôle).
MARITIME_WORDS = ["maritime", "vessel", "ship", "tanker", "cargo ship", "container ship", "bulk carrier", "merchant ship",
                  "fishing boat", "fishing vessel", "dhow", "skiff", "piracy", "pirate", "sea robbery", "armed robbery at sea",
                  "boarded", "hijacked ship", "crew kidnapped", "kidnapped crew", "seafarer", "at anchor", "seaport",
                  "strait of", "red sea", "gulf of aden", "gulf of guinea", "navire", "navires", "bateau", "chalutier",
                  "piraterie", "pirates", "marins", "équipage", "détroit de", "détroit d'ormuz", "golfe de guinée", "mer rouge",
                  "buque", "barco", "embarcación", "piratería", "piratas", "tripulación", "tripulantes", "navio", "embarcação",
                  "pirataria", "tripulação", "schiff*", "frachter", "piraten", "gemi", "gemiye", "gemide", "gemisi", "gemiler*",
                  "deniz haydut*", "судн*", "танкер*", "пират*", "сухогруз*", "سفينة", "سفن", "ناقلة نفط", "قرصنة", "قراصنة",
                  "البحر الأحمر", "نفتکش", "دزدان دریایی", "بحری جہاز", "بحری قزاق", "समुद्री डाकू", "समुद्री लुटेरे",
                  "मालवाहक जहाज", "জলদস্যু", "পণ্যবাহী জাহাজ", "海盗", "货船", "油轮", "船只", "海賊", "船舶", "タンカー", "해적",
                  "선박", "유조선", "kapal", "perompak*", "bajak laut", "barko", "cướp biển", "tàu chở dầu", "tàu cá", "โจรสลัด",
                  "เรือประมง", "เรือบรรทุกน้ำมัน", "meli", "maharamia", "burcad badeed", "jirgin ruwa", "መርከብ"]
MARITIME_EXCLUDE = ["blood vessel", "blood vessels", "tanker truck", "fuel tanker", "tanker explosion", "petrol tanker",
                    "camion-citerne", "software piracy", "digital piracy", "pirate party", "pirate radio", "pirated",
                    "pirates informatiques", "pirate informatique", "boarded a flight", "boarded the plane", "boarded a bus",
                    "marins-pompiers", "kapal terbang"]
MARITIME_CATS = {"crime", "attack", "terrorism", "armed_conflict"}
MARITIME_KM = 300


def _maritime_grid(events):
    """Incidents visant des navires (piraterie, abordages, attaques) rangés par case de 1° : fiches de la NGA (étiquette
    `maritime`) et de la presse dont le texte parle de navires. Comme `_grid`, sans les incidents placés au centre d'un
    pays."""
    norm = foresight_verif._norm
    words, excl = [norm(w) for w in MARITIME_WORDS], [norm(w) for w in MARITIME_EXCLUDE]
    keep = [e for e in events or [] if e.get("category") in MARITIME_CATS and (
        "maritime" in (e.get("tags") or []) or foresight_verif.word_match(norm(f"{e.get('title') or ''} {e.get('summary') or ''}"),
                                                                         words, excl))]
    return _grid(keep, MARITIME_CATS)


def series(points, events, agenda, countries, pulse, now, transport=None, news=None, indicators=None):
    """{id: {time, vars}} sur une grille horaire de J-1 à J+7."""
    now_s = int(now.timestamp()) // H * H
    health = _health_by_country(events, now_s)
    cyber, cert = _health_by_country(events, now_s, "cyber"), _cert_by_country(news, now_s)
    outages = _outages_by_country(events, now_s)
    power = _power_by_country(events, now_s)
    cables = _cable_by_country(events, now_s)
    unrest = _health_by_country(events, now_s, "unrest")
    prices = _prices(indicators)
    mgrid = _maritime_grid(events)
    times = [now_s - 24 * H + k * H for k in range(24 * 8)]
    grids = {name: _grid(events, cats) for name, (cats, _) in FAMILIES.items()}
    tgrid = _grid(events, TERROR[0])
    out = {}
    for p in points:
        iso = p.get("pays") or ""
        v = {}
        for name, (_, km) in FAMILIES.items():
            rec = _near(grids[name], p, km, now_s - 7 * 86400, now_s + H)
            if name == "politique":
                v["politique_7j"] = rec
                continue
            prior = _near(grids[name], p, km, now_s - 30 * 86400, now_s - 7 * 86400)
            v[f"{name}_7j"], v[f"{name}_anomalie"] = rec, _anomaly(rec, prior)
        v["terrorisme_30j"] = _near(tgrid, p, TERROR[1], now_s - 30 * 86400, now_s + H)
        m7 = _near(mgrid, p, MARITIME_KM, now_s - 7 * 86400, now_s + H)
        m23 = _near(mgrid, p, MARITIME_KM, now_s - 30 * 86400, now_s - 7 * 86400)
        v["maritime_30j"], v["maritime_7j"], v["maritime_anomalie"] = m7 + m23, m7, _anomaly(m7, m23)
        h7, h23 = health.get(iso, (0, 0))
        v["epidemie_pays_7j"], v["epidemie_pays_30j"], v["epidemie_anomalie"] = h7, h7 + h23, _anomaly(h7, h23)
        c7, c23 = cyber.get(iso, (0, 0))
        v["cyber_pays_7j"], v["cyber_pays_30j"], v["cyber_anomalie"] = c7, c7 + c23, _anomaly(c7, c23)
        v["alerte_cert_7j"] = cert.get(iso, 0)
        v["coupure_internet_7j"] = outages.get(iso, 0)
        v["panne_elec_7j"], v["panne_elec_30j"], v["panne_elec_nationale_7j"] = power.get(iso, (0, 0, 0))
        v["cable_coupe_7j"], v["cable_coupe_30j"] = cables.get(iso, (0, 0))
        u7, u23 = unrest.get(iso, (0, 0))
        v["troubles_pays_7j"], v["troubles_pays_anomalie"] = u7, _anomaly(u7, u23)
        v.update(prices.get(iso) or dict.fromkeys(("prix_alim_12m", "prix_alim_3m", "prix_carbu_12m", "prix_carbu_3m")))
        tr = (transport or {}).get(iso) or {}
        v["czib_actif"], v["avis_maritime"] = tr.get("czib_actif", 0), tr.get("avis_maritime", 0)
        cr, pu = (countries or {}).get(iso) or {}, (pulse or {}).get(iso) or {}
        v["niveau_pays"] = cr.get("level")
        v["pulse"] = pu.get("value")
        v["pulse_baisse_7j"] = -pu["d7"] if isinstance(pu.get("d7"), (int, float)) else None
        spans = {"election_proche": _days(agenda, {"election"}, iso, 3, 3),
                 "greve_annoncee": _days(agenda, {"strike"}, iso),
                 "rassemblement": _days(agenda, {"religious", "holiday"}, iso)}
        vars_ = {k: [x] * len(times) for k, x in v.items()}
        for k, sp in spans.items():
            vars_[k] = [int(any(a <= t <= b for a, b in sp)) for t in times]
        out[p["id"]] = {"time": times, "vars": vars_}
    return out


def run(events, agenda_events, settings, log, now=None, context=None, learned=None):
    """Étape de la collecte ; ne lève jamais d'exception ; renvoie (résultats, nombre de points)."""
    try:
        cfg = {**DEFAULTS, **((settings or {}).get("chains_securite") or {})}
        if not cfg.get("enabled", True):
            return [], 0
        now = now or datetime.now(timezone.utc)
        chs, pts = load()
        bad = chains.validate(chs)
        if bad:
            log(f"  Chaînes sécurité : configuration à corriger ({bad[0]})")
            chs = [c for c in chs if not any(m.startswith(f"{c.get('code')} :") for m in bad)]
        if learned:
            chs = learned(chs)
        ctx = context or {}
        ser = series(pts, events, agenda_events, ctx.get("countries"), ctx.get("pulse"), now, ctx.get("transport"),
                     ctx.get("news"), ctx.get("indicators"))
        res = chains.evaluate(chs, pts, ser, now, timeout=int(cfg["node_timeout_s"]), max_points_out=int(cfg["max_points_out"]))
        fam = {c["code"]: c.get("famille") or "securite" for c in chs}
        for r in res:
            r["zone"] = "MONDE"
            r["famille"] = fam.get(r["code"], "securite")
        log(f"  Chaînes sécurité : {len(pts)} villes ; {chains.summary(res)}")
        return res, len(pts)
    except Exception as exc:  # ne fait jamais échouer la collecte
        log(f"  Chaînes sécurité : sautées ({type(exc).__name__}: {exc})")
        return [], 0

