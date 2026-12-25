"""Séance autonome du 10 décembre 2026 (v0.62) : flux thématiques du CIDRAP (épidémies dans le monde : fièvres
hémorragiques, choléra, dengue, mpox), option « drop » du connecteur rss et vérification multilingue de la chaîne
EPIDEMIE_DEPLACEMENTS. Aucun accès réseau : réponses simulées."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest

from veille import chains, foresight_verif as fv, press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
CHAIN = ROOT / "config" / "foresight" / "chains" / "securite" / "epidemie_deplacements.json"
IDS = ("cidrap_vhf", "cidrap_cholera", "cidrap_dengue", "cidrap_mpox")

FEED = b"""<?xml version="1.0" encoding="utf-8"?><rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/">
<channel><title>CIDRAP - Viral Hemorrhagic Fever</title><link>https://www.cidrap.umn.edu/viral-hemorrhagic-fever</link>
<item><title>Ebola outbreak in DR Congo grows to 64 cases</title>
<link>https://www.cidrap.umn.edu/ebola/ebola-outbreak-dr-congo-grows-64-cases</link>
<description>&lt;p&gt;The outbreak in Kasai province has now spread to two more health zones, the WHO said.&lt;/p&gt;</description>
<pubDate>Wed, 09 Dec 2026 17:40:00 -0600</pubDate><dc:creator>Lisa Schnirring</dc:creator></item>
<item><title>Marburg virus outbreak declared in Ethiopia</title>
<link>https://www.cidrap.umn.edu/marburg/marburg-virus-outbreak-declared-ethiopia</link>
<pubDate>Tue, 08 Dec 2026 10:00:00 -0600</pubDate></item>
<item><title>Study finds new antiviral promise for Lassa fever</title>
<link>https://www.cidrap.umn.edu/lassa/study-finds-new-antiviral-promise</link>
<pubDate>Tue, 08 Dec 2026 09:00:00 -0600</pubDate></item>
<item><title>Ebola vaccine trial begins enrolling in Uganda</title>
<link>https://www.cidrap.umn.edu/ebola/ebola-vaccine-trial-begins</link>
<pubDate>Mon, 07 Dec 2026 09:00:00 -0600</pubDate></item>
<item><title>WHO says Rwanda's Marburg outbreak declared over</title>
<link>https://www.cidrap.umn.edu/marburg/rwanda-marburg-over</link>
<pubDate>Mon, 07 Dec 2026 08:00:00 -0600</pubDate></item>
<item><title>CIDRAP podcast: lessons from the Lassa season</title>
<link>https://www.cidrap.umn.edu/podcast/lassa-season</link>
<pubDate>Sun, 06 Dec 2026 08:00:00 -0600</pubDate></item>
</channel></rss>"""


class Resp:
    def __init__(self, content):
        self.content = content


def sources():
    return {s["id"]: s for s in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]}


def run(cfg, content=FEED):
    c = Context(Countries(), {}, lambda *_: None, NOW)
    c.prefetch = {cfg["url"]: Resp(content)}
    assert rss.fetch(cfg, c) == []
    return c


# ------------------------------------------------------------------ sources
def test_cidrap_declare():
    src = sources()
    urls = set()
    for k in IDS:
        s = src[k]
        assert (s["enabled"] or s.get("_disabled")) and s["type"] == "rss" and s["filter"] == "security" and s["lang"] == "en"
        assert s["reliability"] == "B" and "CIDRAP" in s["license"] and s["name"].startswith("CIDRAP – ")
        assert re.fullmatch(r"https://www\.cidrap\.umn\.edu/news/\d+/rss", s["url"])
        assert re.compile(s["drop"], re.I) and 10 <= s["max_items"] <= 60
        urls.add(s["url"])
    assert len(urls) == len(IDS)


def test_cidrap_garde_les_epidemies_et_ecarte_la_recherche():
    c = run(sources()["cidrap_vhf"])
    assert [p["title"] for p in c.press] == ["Ebola outbreak in DR Congo grows to 64 cases",
                                             "Marburg virus outbreak declared in Ethiopia"]
    first = c.press[0]
    assert first["site"] == "cidrap.umn.edu" and first["outlet"] == "CIDRAP – fièvres hémorragiques"
    assert first["snippet"].startswith("The outbreak in Kasai province") and len(first["snippet"]) <= 300
    assert c.news == [] and c.econ == []


def test_cidrap_titres_gardes_classes_sante():
    for p in run(sources()["cidrap_vhf"]).press:
        cat, _ = press.classify(p["title"])
        assert cat == "health" and press.is_event(p["title"], cat)


@pytest.mark.parametrize("title", ["Cholera cases climb in Sudan as rains continue",
                                   "Dengue surges in Bangladesh, deaths top 400",
                                   "Mpox clade 1b spreads to more African countries",
                                   "Cholera Treatment Centres overwhelmed in Haiti"])
def test_drop_cidrap_ne_touche_pas_les_vrais_incidents(title):
    for k in IDS:
        assert not re.search(sources()[k]["drop"], title, re.I)


def test_rss_sans_drop_inchange():
    cfg = {**sources()["cidrap_vhf"]}
    cfg.pop("drop")
    assert len(run(cfg).press) == 6


# ------------------------------------------------------------------ vérification de la chaîne santé
def chain():
    return json.loads(CHAIN.read_text(encoding="utf-8"))


def matches(title, cat="other", source="Presse"):
    return fv._matches({"cat": cat, "txt": fv._norm(title), "source": source}, fv._spec(chain()))


def test_configuration_verification_sante():
    c = chain()
    assert chains.validate([c]) == []
    v = c["verification"]
    assert v["categories"] == ["health"] and v["echelle"] == "pays" and len(v["mots"]) >= 60 and v["mots_exclus"]
    assert len(set(v["mots"])) == len(v["mots"])


@pytest.mark.parametrize("title", ["Cholera outbreak kills 12 in Kasai", "Épidémie de rougeole à Madagascar",
                                   "Brote de dengue en Honduras deja 30 muertos", "Surto de febre amarela em Minas",
                                   "Kolera salgını: 5 ölü", "Wabah demam berdarah di Jawa Barat",
                                   "Mlipuko wa kipindupindu Dodoma", "Вспышка кори в Казахстане", "تفشي الكوليرا في اليمن",
                                   "बिहार में हैजा फैला", "ঢাকায় ডেঙ্গু পরিস্থিতি", "广东登革热疫情", "コレラの集団感染",
                                   "콜레라 집단감염 발생", "Dịch bệnh sốt xuất huyết tại Hà Nội", "โรคระบาดในเชียงใหม่",
                                   "የኮሌራ ወረርሽኝ በአማራ", "شیوع وبا در سیستان", "کراچی میں ڈینگی"])
def test_epidemies_multilingues_confirment(title):
    assert matches(title)


@pytest.mark.parametrize("title", ["Outbreak of violence in Port-au-Prince", "Fighting outbreak near Goma airport",
                                   "Bird flu outbreak hits poultry farm in Brazil", "Marburg outbreak declared over in Rwanda",
                                   "Fin de l'épidémie d'Ebola en RDC", "Flash flood in Kenya", "Power outage in Lagos"])
def test_faux_amis_ne_confirment_pas(title):
    assert not matches(title)


def test_categorie_sante_confirme_toujours():
    assert matches("Health ministry update", cat="health")
