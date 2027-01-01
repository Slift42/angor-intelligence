"""Séance autonome du 28 décembre 2026, 2 h 36 (v0.214) : couverture pilotée Égypte, Cambodge et Nicaragua (aucun flux
direct le 28/12). 14 flux RSS directs ; le tri de la presse ne prend plus un véhicule renversé (« انقلاب ميكروباص ») pour
un coup d'État, lit les engins explosifs, hommes armés et tirs en arabe, ne classe plus en attaque tout ce qui « éclate »
en khmer (« ផ្ទុះ » : rire, colère, incendie, pneu, épidémie), lit les heurts frontaliers en khmer, les tueries chiffrées
en espagnol (« Matan a dos campesinos ») et les massacres avec bilan. Aucun accès réseau : réponses simulées (titres de
forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 28, 2, 36, tzinfo=timezone.utc)
NOUVEAUX = {"egyptindependent_eg": "EG", "dailynewsegypt_eg": "EG", "madamasr_eg": "EG", "wataninet_eg": "EG",
            "dostor_eg": "EG", "cairo24_eg": "EG", "kohsantepheap_kh": "KH", "kampucheathmey_kh": "KH",
            "khmertimes_kh": "KH", "camboja_kh": "KH", "articulo66_ni": "NI", "nicaraguainvestiga_ni": "NI",
            "confidencial_ni": "NI", "canal2_ni": "NI"}

DOSTOR = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>الدستور</title>
<item><title>مصرع 5 أشخاص في انقلاب ميكروباص بأسيوط</title>
<link>https://www.dostor.org/a1</link><pubDate>Mon, 28 Dec 2026 01:00:00 +0200</pubDate></item>
<item><title>مسلحون يقتلون 4 في شمال سيناء</title>
<link>https://www.dostor.org/a2</link><pubDate>Mon, 28 Dec 2026 00:30:00 +0200</pubDate></item>
<item><title>مقتل 3 في تفجير عبوة ناسفة بالعريش</title>
<link>https://www.dostor.org/a3</link><pubDate>Sun, 27 Dec 2026 23:00:00 +0200</pubDate></item>
<item><title>الأهلي يفوز على الزمالك في الدوري</title>
<link>https://www.dostor.org/a4</link><pubDate>Sun, 27 Dec 2026 22:00:00 +0200</pubDate></item>
</channel></rss>""".encode()

KOH = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Koh Santepheap</title>
<item><title>ផ្ទុះអគ្គិភ័យឆេះផ្ទះ១០ខ្នងនៅភ្នំពេញ</title>
<link>https://kohsantepheapdaily.com.kh/a1</link><pubDate>Mon, 28 Dec 2026 08:00:00 +0700</pubDate></item>
<item><title>ផ្ទុះគ្រាប់បែកនៅខេត្តបាត់ដំបង ស្លាប់២នាក់</title>
<link>https://kohsantepheapdaily.com.kh/a2</link><pubDate>Mon, 28 Dec 2026 07:00:00 +0700</pubDate></item>
<item><title>ផ្ទុះសំណើចពេញសាលក្នុងកម្មវិធីតន្ត្រី</title>
<link>https://kohsantepheapdaily.com.kh/a3</link><pubDate>Mon, 28 Dec 2026 06:00:00 +0700</pubDate></item>
<item><title>កងទ័ពថៃ និងកម្ពុជា ប៉ះទង្គិចគ្នានៅព្រំដែន</title>
<link>https://kohsantepheapdaily.com.kh/a4</link><pubDate>Mon, 28 Dec 2026 05:00:00 +0700</pubDate></item>
</channel></rss>""".encode()

ARTICULO66 = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Artículo 66</title>
<item><title>Matan a dos campesinos en Jinotega</title>
<link>https://www.articulo66.com/a1</link><pubDate>Sun, 27 Dec 2026 18:00:00 -0600</pubDate></item>
<item><title>Colonos armados atacan comunidad mayangna en Bosawás</title>
<link>https://www.articulo66.com/a2</link><pubDate>Sun, 27 Dec 2026 17:00:00 -0600</pubDate></item>
<item><title>Asesinan a mujer en Matagalpa</title>
<link>https://www.articulo66.com/a3</link><pubDate>Sun, 27 Dec 2026 16:00:00 -0600</pubDate></item>
<item><title>Managua celebra la Purísima con fuegos artificiales</title>
<link>https://www.articulo66.com/a4</link><pubDate>Sun, 27 Dec 2026 15:00:00 -0600</pubDate></item>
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


def event(title):
    cat, _ = press.classify(title)
    return cat if cat and press.is_event(title, cat) else None


def kept(c):
    return [p["title"] for p in c.press if event(p["title"])]


def test_flux_declares():
    s = sources()
    for sid, iso in NOUVEAUX.items():
        cfg = s[sid]
        assert (cfg["enabled"] or cfg.get("_disabled")) and cfg["type"] == "rss" and cfg["url"].startswith("https://"), sid
        assert cfg.get("country") == iso and cfg["filter"] == "security" and cfg["reliability"] in "BC", sid
        assert "robots.txt" in cfg["license"] and "aucun texte d'article" in cfg["license"], sid
        assert "v0.214" in cfg["_comment"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and x.get("enabled"))
              for iso in ("EG", "KH", "NI")}
    assert min(actifs[c] for c in ("EG", "KH", "NI")) >= 3, actifs   # des flux muets sont coupés depuis (v0.224)


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_egypte_arabe_sur_la_carte():
    c = run(sources()["dostor_eg"], DOSTOR)
    assert len(c.press) == 4 and all(p["country_hint"] == "EG" for p in c.press)
    # le microbus renversé n'est plus un coup d'État ; le football reste hors carte
    assert kept(c) == ["مسلحون يقتلون 4 في شمال سيناء", "مقتل 3 في تفجير عبوة ناسفة بالعريش"]


def test_cambodge_khmer_sur_la_carte():
    c = run(sources()["kohsantepheap_kh"], KOH)
    assert all(p["country_hint"] == "KH" for p in c.press)
    assert kept(c) == ["ផ្ទុះគ្រាប់បែកនៅខេត្តបាត់ដំបង ស្លាប់២នាក់", "កងទ័ពថៃ និងកម្ពុជា ប៉ះទង្គិចគ្នានៅព្រំដែន"]


def test_nicaragua_sur_la_carte():
    c = run(sources()["articulo66_ni"], ARTICULO66)
    assert all(p["country_hint"] == "NI" for p in c.press)
    # un seul mort (« Asesinan a mujer ») reste un fait divers ; la fête reste hors carte
    assert kept(c) == ["Matan a dos campesinos en Jinotega", "Colonos armados atacan comunidad mayangna en Bosawás"]


def test_arabe_vehicule_renverse_et_coup_d_etat():
    for t in ["مصرع 5 أشخاص في انقلاب ميكروباص بأسيوط", "مصرع 3 في انقلاب سيارة", "إصابة 7 في انقلاب سيارة ملاكي",
              "غرق 4 في انقلاب مركب بالنيل"]:
        assert press.classify(t)[0] != "political", t
    assert event("انقلاب عسكري في النيجر") == "political"
    assert event("محاولة انقلاب فاشلة في بوركينا فاسو") == "political"


def test_arabe_attaques():
    assert event("إطلاق نار على حافلة في المنيا") == "attack"
    assert event("مقتل شاب بالرصاص في قنا") == "attack"
    assert event("مسلحون يقتلون 4 في سيناء") == "attack"
    # cessez-le-feu : pas une fusillade
    assert event("اتفاق على وقف إطلاق النار في غزة") is None
    assert event("وقف إطلاق نار في السودان") is None


def test_khmer_eclater_n_est_pas_une_attaque():
    for t in ["ផ្ទុះអគ្គិភ័យឆេះផ្ទះ១០ខ្នងនៅភ្នំពេញ", "ផ្ទុះកង់ឡានដឹកទំនិញ", "ផ្ទុះសំណើចពេញសាល", "ផ្ទុះកំហឹង"]:
        assert event(t) is None, t
    assert event("ផ្ទុះជំងឺគ្រុនឈាមនៅខេត្តសៀមរាប") == "health"
    assert event("ផ្ទុះឧស្ម័ននៅភោជនីយដ្ឋាន ស្លាប់២នាក់") == "infrastructure"
    assert event("ផ្ទុះគ្រាប់មីនស្លាប់កសិករ២នាក់") == "attack"
    assert event("ថៃបាញ់ផ្លោងលើទឹកដីកម្ពុជា") == "armed_conflict"
    assert event("បាញ់សម្លាប់បុរសម្នាក់") == "attack"


def test_espagnol_tueries_chiffrees():
    assert event("Asesinan a tres campesinos en Wiwilí") == "attack"
    assert event("Ejecutan a dos hombres en Culiacán") == "attack"
    assert event("Asesinan a 5 en bar de Celaya") == "attack"
    assert press.casualty_toll(press.norm("Matan a dos campesinos en Jinotega")) == 2
    for t in ["Asesinan a mujer en Matagalpa", "Matan a perro en Managua", "Me matan a disgustos"]:
        assert event(t) is None, t


def test_massacres_avec_bilan():
    assert event("Massacre in Plateau village kills 20") == "attack"
    assert event("Masacre en Guanajuato deja 12 muertos") == "attack"
    # sans bilan, ou métaphore sportive ou électorale : hors carte
    for t in ["Masacre de la oposición en las urnas", "Real Madrid massacre Barcelona 5-0",
              "Massacre de Srebrenica : 30 ans après, 8000 morts commémorés"]:
        assert event(t) is None, t
