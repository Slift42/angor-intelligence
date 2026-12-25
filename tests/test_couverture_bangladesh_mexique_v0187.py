"""Séance autonome du 23 décembre 2026, 12 h 36 (v0.187) : couverture pilotée Bangladesh et Mexique (pays à risque
élevé sans aucun flux direct le 23/12). 11 flux RSS directs ; le tri de la presse lit les balaceras, exécutions,
enlèvements et fosses clandestines du Mexique, les incendies volontaires et lynchages du Bangladesh, et en bengali
les tués par balles, les lynchages et les blessés. Aucun accès réseau : réponses simulées."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from veille import press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 23, 12, 36, tzinfo=timezone.utc)
NOUVEAUX = {"prothomalo_en": "BD", "banglatribune_bd": "BD", "jagonews24_bd": "BD", "dhakapost_bd": "BD",
            "reforma_mx": "MX", "elnorte_mx": "MX", "informador_mx": "MX", "sinembargo_mx": "MX", "diario_juarez": "MX",
            "siglo_torreon": "MX", "mexiconewsdaily": "MX"}

# extrait réel du flux de Prothom Alo English lu le 23/12/2026 (titres), plus deux titres hors sujet
PROTHOMALO = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Prothom Alo English</title>
<item><title>2 explosions at labour minister’s Sylhet residence 4 seconds apart; BNP stages protest</title>
<link>https://en.prothomalo.com/bangladesh/a1</link><pubDate>Wed, 23 Dec 2026 04:35:43 +0000</pubDate>
<description>&lt;p&gt;Two crude bombs went off in front of the house on Tuesday night.&lt;/p&gt;</description></item>
<item><title>Bus set on fire during hartal in Dhaka</title>
<link>https://en.prothomalo.com/bangladesh/a2</link><pubDate>Wed, 23 Dec 2026 03:00:00 +0000</pubDate></item>
<item><title>Life in a sea of fog</title>
<link>https://en.prothomalo.com/bangladesh/a3</link><pubDate>Wed, 23 Dec 2026 06:20:13 +0000</pubDate></item>
<item><title>Bank security at risk: Can AI break the digital locks protecting your money?</title>
<link>https://en.prothomalo.com/business/a4</link><pubDate>Wed, 23 Dec 2026 05:09:55 +0000</pubDate></item>
</channel></rss>""".encode()

BANGLA = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>বাংলা ট্রিবিউন</title>
<item><title>গুলিতে যুবক নিহত</title>
<link>https://www.banglatribune.com/country/1</link><pubDate>Wed, 23 Dec 2026 10:00:00 +0600</pubDate></item>
<item><title>গণপিটুনিতে একজন নিহত</title>
<link>https://www.banglatribune.com/country/2</link><pubDate>Wed, 23 Dec 2026 09:00:00 +0600</pubDate></item>
<item><title>শিক্ষাপ্রতিষ্ঠানে ২০২৭ সালের ছুটির তালিকা সংশোধন</title>
<link>https://www.banglatribune.com/national/3</link><pubDate>Wed, 23 Dec 2026 08:00:00 +0600</pubDate></item>
<item><title>ঢাকায় ই-রিকশার ভাড়া ঠিক করল সরকার</title>
<link>https://www.banglatribune.com/national/4</link><pubDate>Wed, 23 Dec 2026 07:00:00 +0600</pubDate></item>
</channel></rss>""".encode()

JUAREZ = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>El Diario de Juárez</title>
<item><title>Balacera en Ciudad Juárez deja tres muertos</title>
<link>https://diario.mx/juarez/2026/dic/22/balacera/</link><pubDate>Tue, 22 Dec 2026 22:00:00 -0700</pubDate>
<description>Los hechos ocurrieron en la colonia Riberas del Bravo.</description></item>
<item><title>Hallan fosa clandestina con 15 cuerpos en Jalisco</title>
<link>https://diario.mx/nacional/2026/dic/22/fosa/</link><pubDate>Tue, 22 Dec 2026 20:00:00 -0700</pubDate></item>
<item><title>Bravos vence a Tigres en la última jornada</title>
<link>https://diario.mx/deportes/2026/dic/22/bravos/</link><pubDate>Tue, 22 Dec 2026 19:00:00 -0700</pubDate></item>
<item><title>Restos humanos de mamut hallados en obra del AIFA</title>
<link>https://diario.mx/nacional/2026/dic/22/mamut/</link><pubDate>Tue, 22 Dec 2026 18:00:00 -0700</pubDate></item>
</channel></rss>""".encode()


class Resp:
    def __init__(self, content):
        self.content = content


def sources():
    return {s["id"]: s for s in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]}


def run(cfg, content):
    c = Context(Countries(), {}, lambda *_: None, NOW)
    c.prefetch = {cfg["url"]: Resp(content)}
    assert rss.fetch(cfg, c) == []
    return c


def kept(c):
    out = []
    for p in c.press:
        cat, _ = press.classify(p["title"])
        if cat and press.is_event(p["title"], cat):
            out.append(p["title"])
    return out


def test_flux_declares():
    s = sources()
    for sid, iso in NOUVEAUX.items():
        cfg = s[sid]
        assert (cfg["enabled"] or cfg.get("_disabled")) and cfg["type"] == "rss" and cfg["url"].startswith("https://"), sid
        assert cfg.get("country") == iso and cfg["filter"] == "security" and cfg["reliability"] in "BC", sid
        assert "robots.txt" in cfg["license"] and "aucun texte d'article" in cfg["license"], sid
        assert "v0.187" in cfg["_comment"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and (x.get("enabled") or x.get("_disabled")))
              for iso in ("BD", "MX")}
    assert actifs["BD"] >= 4 and actifs["MX"] >= 7, actifs


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_bangladesh_explosions_et_hartal_sur_la_carte():
    c = run(sources()["prothomalo_en"], PROTHOMALO)
    assert len(c.press) == 4 and all(p["country_hint"] == "BD" for p in c.press)
    assert kept(c) == ["2 explosions at labour minister’s Sylhet residence 4 seconds apart; BNP stages protest",
                       "Bus set on fire during hartal in Dhaka"]
    assert c.press[0]["snippet"].startswith("Two crude bombs")


def test_bengali_tues_par_balles_et_lynchages():
    c = run(sources()["banglatribune_bd"], BANGLA)
    assert all(p["country_hint"] == "BD" for p in c.press)
    assert kept(c) == ["গুলিতে যুবক নিহত", "গণপিটুনিতে একজন নিহত"]


def test_mexique_balacera_et_fosse():
    c = run(sources()["diario_juarez"], JUAREZ)
    assert all(p["country_hint"] == "MX" for p in c.press)
    # le football et le mammouth restent hors carte
    assert kept(c) == ["Balacera en Ciudad Juárez deja tres muertos", "Hallan fosa clandestina con 15 cuerpos en Jalisco"]


@pytest.mark.parametrize("title,cat", [
    ("Secuestran a 10 personas en Taxco", "attack"),
    ("Asesinan a alcalde de Uruapan", "attack"),
    ("Ejecutan a 5 en bar de Celaya", "attack"),
    ("Seis muertos en balacera en Culiacán", "attack"),
    ("Houses of AL leaders set on fire in Narail", "attack"),
    ("কুপিয়ে হত্যা করা হলো ব্যবসায়ীকে", "attack"),
    ("ককটেল বিস্ফোরণে আহত ৫", "attack"),
])
def test_incidents_lus(title, cat):
    got, _ = press.classify(title)
    assert got == cat and press.is_event(title, got), title


@pytest.mark.parametrize("title", [
    "La balacera de la final: Tigres gana en penales",          # sport
    "Película sobre fosas clandestinas gana premio",            # culture
    "Exhuman restos de fosas clandestinas: juicio contra exfuncionarios",   # suites judiciaires
    "Police set fire safety rules for winter",                  # règlement
    "Band sets the stage on fire at Dhaka concert",             # concert
    "Mob beats man to death in Gazipur",                        # un mort, sans cible publique : fait divers
    "শিক্ষাপ্রতিষ্ঠানে ২০২৭ সালের ছুটির তালিকা সংশোধন",          # calendrier scolaire
])
def test_hors_carte(title):
    cat, _ = press.classify(title)
    assert not (cat and press.is_event(title, cat)), title
