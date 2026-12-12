"""Taïwan CDC (疾病管制署) – informations épidémiques internationales et avis de santé aux voyageurs (v0.51).

Deux jeux de données ouverts du Centre de contrôle des maladies de Taïwan, publiés sur data.gov.tw, mis à jour chaque
jour, au format CAP mis à plat en CSV, avec le code ISO du pays touché :

- `mode: "epidemic"` – « 國際重要疫情資訊 / International Epidemic Information » (https://data.gov.tw/en/datasets/10568,
  fichier https://od.cdc.gov.tw/cdc/TCDCIntlEpidAll.csv) : une ligne par message de veille internationale (« dengue au
  Brésil, 1,2 million de cas », « choléra au Soudan »…), environ 2 à 3 par jour depuis 2024, monde entier. Chaque
  message récent (`max_age_days`, 14 par défaut) devient un incident `health` au centre de chaque pays cité (précision
  « pays ») : il alimente la chaîne santé `EPIDEMIE_DEPLACEMENTS` (`epidemie_pays_7j`) et peut la confirmer, comme
  les alertes de l'OMS, de l'OPS et d'Africa CDC.
- `mode: "travel"` – « 國際旅遊疫情建議等級表 / International Travel Health Advisory Level Table »
  (https://data.gov.tw/en/datasets/10567, fichier https://od.cdc.gov.tw/cdc/TCDCTravelAlert.csv) : niveaux d'avis
  sanitaire par pays et par maladie (1 Watch « précautions habituelles », 2 Alert « précautions renforcées », 3 Warning
  « éviter les voyages non essentiels », « 解除 » levée). Un avis émis ou levé depuis moins de `max_age_days` jours
  va dans le Fil (catégorie `health`, pays du jeu), jamais sur la carte : c'est un avis, pas un incident ; il ne peut
  donc pas confirmer une prévision. Il remplace en partie les avis sanitaires du CDC américain (désactivés le
  02/12/2026, robots.txt).

Licence : « Open Government Data License, version 1.0 » (Taïwan), compatible CC BY 4.0, usage commercial permis avec
attribution : « Taiwan Centers for Disease Control (衛生福利部疾病管制署), Open Government Data License v1.0 ».
Identifiants préfixés par l'`id` de la source (`tw_cdc_epidemic-…`), comme le veut `collecte.id_prefix`.
Fichiers de données ouvertes publiés pour la réutilisation (comme l'API de la NGA) : `robots=True` n'est pas demandé.

Textes en chinois : le titre affiché est recomposé en anglais (maladie traduite par `DISEASES`, pays en anglais), le
titre chinois d'origine est gardé dans le résumé (tronqué). Les caractères « radicaux Kangxi » (⾏ pour 行) sont
ramenés à la forme normale (NFKC). Les lignes de l'ancien nom de la COVID-19 (嚴重特殊傳染性肺炎, jamais levées
une à une) sont ignorées.
"""
import csv
import hashlib
import io
import re
import unicodedata
from datetime import datetime, timedelta, timezone

from .. import http
from ..model import make_event, to_iso

KIND = "events"
SOURCE = "Taiwan CDC"
URLS = {"epidemic": "https://od.cdc.gov.tw/cdc/TCDCIntlEpidAll.csv",
        "travel": "https://od.cdc.gov.tw/cdc/TCDCTravelAlert.csv"}
OLD_COVID = "嚴重特殊傳染性肺炎"

# maladie (chinois traditionnel, forme du CDC de Taïwan) → nom anglais ; la clé la plus longue trouvée l'emporte
DISEASES = {
    "登革熱": "Dengue", "屈公病": "Chikungunya", "茲卡": "Zika", "黃熱病": "Yellow fever", "瘧疾": "Malaria",
    "日本腦炎": "Japanese encephalitis", "西尼羅": "West Nile fever", "奧羅普切": "Oropouche fever",
    "M痘": "Mpox", "猴痘": "Mpox", "霍亂": "Cholera", "傷寒": "Typhoid", "桿菌性痢疾": "Shigellosis",
    "伊波拉": "Ebola", "馬堡": "Marburg", "拉薩熱": "Lassa fever", "克里米亞-剛果出血熱": "Crimean-Congo haemorrhagic fever",
    "裂谷熱": "Rift Valley fever", "漢他": "Hantavirus", "立百": "Nipah", "鼠疫": "Plague", "炭疽": "Anthrax",
    "狂犬病": "Rabies", "中東呼吸症候群": "MERS", "MERS": "MERS", "禽流感": "Avian influenza", "H5N1": "Avian influenza H5N1",
    "流感": "Influenza", "新冠併發重症": "COVID-19 (severe)", "COVID-19": "COVID-19", "麻疹": "Measles",
    "德國麻疹": "Rubella", "百日咳": "Pertussis", "白喉": "Diphtheria", "小兒麻痺": "Polio", "急性無力肢體麻痺": "Polio (AFP)",
    "腦膜炎": "Meningitis", "流行性腦脊髓膜炎": "Meningococcal meningitis", "腸病毒": "Enterovirus",
    "手足口病": "Hand, foot and mouth disease", "流行性腮腺炎": "Mumps", "恙蟲病": "Scrub typhus",
    "類鼻疽": "Melioidosis", "鉤端螺旋體病": "Leptospirosis", "退伍軍人病": "Legionnaires' disease",
    "諾羅": "Norovirus", "腸胃炎": "Gastroenteritis", "食物中毒": "Food poisoning", "肺炎黴漿菌": "Mycoplasma pneumonia",
}
# maladies graves (fièvres hémorragiques, peste, transmission interhumaine à fort enjeu) : gravité 3
SEVERE = {"Ebola", "Marburg", "Lassa fever", "Crimean-Congo haemorrhagic fever", "Rift Valley fever", "Nipah", "Plague",
          "MERS", "Avian influenza", "Avian influenza H5N1", "Cholera", "Polio", "Polio (AFP)", "Anthrax"}
# maladies saisonnières courantes : gravité 1 (elles restent dans le décompte de la chaîne santé)
ROUTINE = {"Influenza", "COVID-19", "COVID-19 (severe)", "Enterovirus", "Norovirus", "Gastroenteritis"}
LEVELS = (("第三級", 3, "Level 3 Warning – avoid nonessential travel"),
          ("第二級", 2, "Level 2 Alert – enhanced precautions"),
          ("第一級", 1, "Level 1 Watch – usual precautions"))
LIFTED = "解除"


def _clean(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s or "")).strip()


def disease_en(name):
    """Nom anglais de la maladie (« M痘 » → « Mpox ») ; à défaut, le nom d'origine."""
    name = _clean(name)
    hits = [k for k in DISEASES if k in name]
    return DISEASES[max(hits, key=len)] if hits else (name or "Epidemic")


def parse_date(s):
    """« 2026-12-03T08:37:00+08:00 », « 2026/12/3 » ou « 2026-12-03 » → datetime UTC, sinon None."""
    s = _clean(s)
    if not s:
        return None
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        m = re.match(r"(\d{4})[/-](\d{1,2})[/-](\d{1,2})", s)
        if not m:
            return None
        try:
            d = datetime(int(m[1]), int(m[2]), int(m[3]), tzinfo=timezone(timedelta(hours=8)))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone(timedelta(hours=8)))   # heure de Taipei
    return d.astimezone(timezone.utc)


def countries_of(row, countries):
    """Pays de la ligne : codes ISO à 2 lettres (« ET,NE,SN »), à 3 lettres (« COL ») ou de subdivision (« US-WA »),
    lus dans `ISO3166` et `ISO3166_2` (leur ordre varie selon les fichiers) ; à défaut, nom anglais `areaDesc_EN`."""
    found = []
    for field in ("ISO3166", "ISO3166_2"):
        for tok in re.split(r"[,;、\s]+", _clean(row.get(field)).upper()):
            item = None
            if re.fullmatch(r"[A-Z]{2}", tok) or re.fullmatch(r"[A-Z]{2}-[A-Z0-9]{1,3}", tok):
                item = countries.get(tok[:2])
            elif re.fullmatch(r"[A-Z]{3}", tok):
                item = countries.by_iso3.get(tok)
            if item and item not in found:
                found.append(item)
        if found:   # `ISO3166` d'abord : d'anciennes lignes portent dans `ISO3166_2` des subdivisions d'un autre pays
            break
    if not found:
        for name in re.split(r"[,;、]", _clean(row.get("areaDesc_EN"))):
            item = countries.by_country_name(name.strip()) if name.strip() else None
            if item and item not in found:
                found.append(item)
    return found


def read_csv(content):
    """Lignes du CSV (dictionnaires), BOM et encodage tolérés."""
    if isinstance(content, bytes):
        content = content.decode("utf-8-sig", errors="replace")
    return list(csv.DictReader(io.StringIO(content.lstrip("﻿"))))


def _level(sev_text):
    for key, n, label in LEVELS:
        if key in sev_text:
            return n, label
    return None, None


def parse_epidemic(rows, ctx, max_age_days=14, prefix="tw_cdc_epidemic"):
    """Incidents `health` par pays pour les messages récents ; les messages sans pays reconnu vont dans le Fil."""
    events, news, seen = [], [], set()
    for row in rows:
        disease = _clean(row.get("alert_disease"))
        if OLD_COVID in disease:
            continue
        when = parse_date(row.get("sent")) or parse_date(row.get("effective"))
        if when is None or ctx.now - when > timedelta(days=max_age_days) or when > ctx.now + timedelta(days=1):
            continue
        headline = _clean(row.get("headline"))
        if not headline or (when, headline) in seen:
            continue
        seen.add((when, headline))
        name = disease_en(disease or headline)
        level, _ = _level(_clean(row.get("severity_level")))
        sev = 3 if (name in SEVERE or (level or 0) >= 3) else 1 if name in ROUTINE else 2
        url = _clean(row.get("web")) or "https://www.cdc.gov.tw/En"
        uid = hashlib.sha1(f"{to_iso(when)}|{headline}".encode()).hexdigest()[:12]
        found = countries_of(row, ctx.countries)
        summary = f"Taiwan CDC international epidemic information: {name}. Original (zh): {headline[:160]}"
        for it in found:
            events.append(make_event(
                id=f"{prefix}-{uid}-{it['iso2']}", source=SOURCE, category="health", severity=sev,
                title=f"{name} – {it['name_en']} (Taiwan CDC epidemic information)", summary=summary,
                date=to_iso(when), lat=it["label"][1], lon=it["label"][0], url=url, place=it["name_en"],
                precision="country", country=it["iso2"], tags=["health", "tw_cdc"]))
        if not found:
            news.append({"id": f"{prefix}-{uid}", "source": SOURCE, "title": f"{name} – {_clean(row.get('areaDesc_EN')) or 'international'}"
                         " (Taiwan CDC)", "url": url, "date": to_iso(when), "lang": "en", "country": None,
                         "category": "health", "severity": sev, "summary_en": summary})
    return events, news


def parse_travel(rows, ctx, max_age_days=14, prefix="tw_cdc_travel"):
    """Lignes du Fil pour les avis sanitaires aux voyageurs émis ou levés récemment (un par maladie, pays et zone)."""
    latest = {}
    for row in rows:
        disease = _clean(row.get("alert_disease"))
        when = parse_date(row.get("effective")) or parse_date(row.get("sent"))
        if OLD_COVID in disease or when is None:
            continue
        key = (disease, _clean(row.get("ISO3166")) + _clean(row.get("ISO3166_2")) + _clean(row.get("areaDesc_EN")),
               _clean(row.get("areaDetail")))
        if key not in latest or when >= latest[key][0]:
            latest[key] = (when, row)
    news = []
    for (disease, _, detail), (when, row) in sorted(latest.items(), key=lambda kv: kv[1][0], reverse=True):
        if ctx.now - when > timedelta(days=max_age_days) or when > ctx.now + timedelta(days=1):
            continue
        sev_text = _clean(row.get("severity_level"))
        level, label = _level(sev_text)
        if level is None and LIFTED not in sev_text:
            continue
        found = countries_of(row, ctx.countries)
        country = found[0] if found else None
        where = country["name_en"] if country else (_clean(row.get("areaDesc_EN")) or "international")
        name = disease_en(disease)
        status = label if level else "notice lifted"
        uid = hashlib.sha1(f"{disease}|{where}|{detail}|{to_iso(when)}".encode()).hexdigest()[:12]
        news.append({"id": f"{prefix}-{uid}", "source": SOURCE,
                     "title": f"Travel health notice – {name}, {where}: {status} (Taiwan CDC)",
                     "url": _clean(row.get("web")) or "https://www.cdc.gov.tw/En", "date": to_iso(when), "lang": "en",
                     "country": country["iso2"] if country else None, "category": "health",
                     "severity": {3: 3, 2: 2}.get(level, 1),
                     "summary_en": f"Taiwan CDC travel health advisory for {where}"
                                   + (f" ({_clean(row.get('areaDetail'))})" if _clean(row.get("areaDetail")) else "")
                                   + f": {name}, {status}."})
    return news


def fetch(cfg, ctx):
    mode = cfg.get("mode", "epidemic")
    if mode not in URLS:
        raise ValueError(f"mode inconnu : {mode}")
    r = http.get(cfg.get("url") or URLS[mode], retries=1, timeout=int(cfg.get("timeout", 60)))
    rows = read_csv(r.content)
    age = int(cfg.get("max_age_days", 14))
    if mode == "travel":
        news = parse_travel(rows, ctx, age, cfg.get("id", "tw_cdc_travel"))
        ctx.news.extend(news)
        ctx.log(f"  Taiwan CDC (avis aux voyageurs) : {len(rows)} ligne(s), {len(news)} avis récent(s) dans le Fil")
        return []
    events, news = parse_epidemic(rows, ctx, age, cfg.get("id", "tw_cdc_epidemic"))
    ctx.news.extend(news)
    ctx.log(f"  Taiwan CDC (veille internationale) : {len(rows)} ligne(s), {len(events)} incident(s) par pays, "
            f"{len(news)} message(s) sans pays dans le Fil")
    return events
