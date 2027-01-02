"""Séance autonome du 31 décembre 2026, 12 h 36 (v0.221) : couverture pilotée Afrique du Sud, Brésil et Angola (aucun flux
direct actif le 31/12). 11 flux directs (dont un flux RDF d'allAfrica et le flux Arc de TimesLIVE) ; le tri de la presse lit en
portugais les pluies meurtrières (« Chuvas deixam 12 mortos » passait à travers), les « mortos a tiros » des chacinas, les
assassinats (« Marginais assassinam três pessoas »), les factions criminelles et les opérations policières meurtrières, et en
anglais les attaques de fourgons blindés (« cash-in-transit ») et les violences xénophobes ; une affluence (« enchente de
turistas »), des pluies annoncées, un plan du gouvernement ou des arrestations restent hors carte. Aucun accès réseau : réponses
simulées (titres de forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import acte, press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 31, 12, 36, tzinfo=timezone.utc)
NOUVEAUX = {"timeslive_za": "ZA", "dailymaverick_za": "ZA", "mailguardian_za": "ZA", "citizen_za": "ZA",
            "agenciabrasil_br": "BR", "poder360_br": "BR", "campograndenews_br": "BR", "opais_ao": "AO",
            "correiokianda_ao": "AO", "folha8_ao": "AO", "allafrica_ao": "AO"}
PORTUGAIS = {"agenciabrasil_br", "poder360_br", "campograndenews_br", "opais_ao", "correiokianda_ao", "folha8_ao"}

AGENCIA = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Agência Brasil</title>
<item><title>Chuvas deixam 12 mortos em Pernambuco</title><link>https://agenciabrasil.ebc.com.br/geral/noticia/2026-12/a1</link>
<pubDate>Thu, 31 Dec 2026 11:00:00 -0300</pubDate><description>Defesa Civil contabiliza desalojados.</description></item>
<item><title>Operação policial deixa oito mortos no Complexo da Maré</title>
<link>https://agenciabrasil.ebc.com.br/geral/noticia/2026-12/a2</link><pubDate>Thu, 31 Dec 2026 10:00:00 -0300</pubDate></item>
<item><title>Chuvas devem continuar no fim de semana, alerta Inmet</title>
<link>https://agenciabrasil.ebc.com.br/geral/noticia/2026-12/a3</link><pubDate>Thu, 31 Dec 2026 09:00:00 -0300</pubDate></item>
<item><title>Governo anuncia plano contra facção criminosa</title>
<link>https://agenciabrasil.ebc.com.br/politica/noticia/2026-12/a4</link><pubDate>Thu, 31 Dec 2026 08:00:00 -0300</pubDate></item>
</channel></rss>""".encode()

TIMESLIVE = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>TimesLIVE - News</title>
<item><title>Cash-in-transit robbery leaves three dead in Boksburg</title>
<link>https://www.timeslive.co.za/news/south-africa/2026-12-31-a1/</link><pubDate>Thu, 31 Dec 2026 10:20:00 +0000</pubDate></item>
<item><title>Xenophobic violence: three foreign nationals killed in Durban</title>
<link>https://www.timeslive.co.za/news/south-africa/2026-12-31-a2/</link><pubDate>Thu, 31 Dec 2026 09:00:00 +0000</pubDate></item>
<item><title>Five killed in mass shooting at tavern in Soweto</title>
<link>https://www.timeslive.co.za/news/south-africa/2026-12-31-a3/</link><pubDate>Thu, 31 Dec 2026 08:00:00 +0000</pubDate></item>
<item><title>Springboks name squad for New Year test</title>
<link>https://www.timeslive.co.za/sport/2026-12-31-a4/</link><pubDate>Thu, 31 Dec 2026 07:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

OPAIS = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>O País</title>
<item><title>Marginais assassinam três pessoas no Cazenga</title><link>https://www.opais.ao/2026/12/a1/</link>
<pubDate>Thu, 31 Dec 2026 10:00:00 +0100</pubDate></item>
<item><title>Chuvas provocam 7 mortos em Benguela</title><link>https://www.opais.ao/2026/12/a2/</link>
<pubDate>Thu, 31 Dec 2026 09:00:00 +0100</pubDate></item>
<item><title>Polícia Nacional detém suspeitos de homicídio em Luanda</title><link>https://www.opais.ao/2026/12/a3/</link>
<pubDate>Thu, 31 Dec 2026 08:00:00 +0100</pubDate></item>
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
    return [" ".join(p["title"].split()) for p in c.press if event(p["title"])]


def prouve(title):
    """Une fiche violente doit raconter un acte (v0.212) : refus vide = elle reste sur la carte."""
    return acte.refus({"title": title, "category": event(title)}) is None


def test_flux_declares():
    s = sources()
    for sid, iso in NOUVEAUX.items():
        cfg = s[sid]
        assert (cfg["enabled"] or cfg.get("_disabled")) and cfg["type"] == "rss" and cfg["url"].startswith("https://"), sid
        assert cfg.get("country") == iso and cfg["filter"] == "security" and cfg["reliability"] in "BC", sid
        assert "robots.txt" in cfg["license"] and "aucun texte d'article" in cfg["license"], sid
        assert "v0.221" in cfg["_comment"] and cfg["lang"] == ("pt" if sid in PORTUGAIS else "en"), sid
    assert "crédit" in s["allafrica_ao"]["license"] and "allafrica.com/tools/headlines/rdf/" in s["allafrica_ao"]["url"]
    assert "crédit" in s["agenciabrasil_br"]["license"]
    assert not s["news24"]["enabled"]   # toujours désactivé : on ne double pas l'adresse
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and x.get("enabled"))
              for iso in ("ZA", "BR", "AO")}
    assert min(actifs.values()) >= 1, actifs   # des flux muets sont coupés depuis (v0.224)


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_bresil_sur_la_carte():
    c = run(sources()["agenciabrasil_br"], AGENCIA)
    assert len(c.press) == 4 and all(p["country_hint"] == "BR" for p in c.press)
    # des pluies annoncées et un plan du gouvernement restent hors carte
    assert kept(c) == ["Chuvas deixam 12 mortos em Pernambuco", "Operação policial deixa oito mortos no Complexo da Maré"]
    assert [event(t) for t in kept(c)] == ["flood", "attack"]
    assert prouve(kept(c)[1])


def test_afrique_du_sud_sur_la_carte():
    c = run(sources()["timeslive_za"], TIMESLIVE)
    assert len(c.press) == 4 and all(p["country_hint"] == "ZA" for p in c.press)
    assert kept(c) == ["Cash-in-transit robbery leaves three dead in Boksburg",
                       "Xenophobic violence: three foreign nationals killed in Durban",
                       "Five killed in mass shooting at tavern in Soweto"]
    assert [event(t) for t in kept(c)] == ["attack", "unrest", "attack"]
    assert prouve(kept(c)[0]) and prouve(kept(c)[2])


def test_angola_sur_la_carte():
    c = run(sources()["opais_ao"], OPAIS)
    assert len(c.press) == 3 and all(p["country_hint"] == "AO" for p in c.press)
    # une arrestation reste au Fil
    assert kept(c) == ["Marginais assassinam três pessoas no Cazenga", "Chuvas provocam 7 mortos em Benguela"]
    assert [event(t) for t in kept(c)] == ["attack", "flood"]
    assert prouve(kept(c)[0])


def test_portugais_mieux_lu():
    for t, cat in [("Chacina em Fortaleza: seis pessoas são mortas a tiros", "attack"),
                   ("Comando Vermelho e milícia entram em confronto; três mortos", "armed_conflict"),
                   ("Confrontos em Cabinda: FLEC reivindica ataque que matou militares", "armed_conflict"),
                   ("Temporal deixa cinco mortos e desalojados em Minas Gerais", "flood"),
                   ("Enchente atinge 20 municípios do Rio Grande do Sul; 3 mortos", "flood"),
                   ("Heavy rains leave 12 dead in KwaZulu-Natal", "flood")]:
        assert event(t) == cat, t
        assert cat == "flood" or prouve(t), t
    for t in ["Enchente de turistas lota praias do Nordeste", "Chuvas devem continuar no fim de semana, alerta Inmet",
              "Governo anuncia plano contra facção criminosa", "Comando Vermelho: polícia prende 12 suspeitos"]:
        assert event(t) is None, t


def test_un_seul_mort_reste_un_fait_divers():
    # comme ailleurs, un seul mort sans autre fait reste hors carte
    assert event("Policial militar é morto a tiros em São Paulo") is None
