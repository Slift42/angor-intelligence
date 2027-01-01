"""Séance autonome du 30 décembre 2026, 2 h 36 (v0.218) : couverture pilotée Bénin, Togo et Côte d'Ivoire (aucun flux direct
le 30/12 ; golfe de Guinée exposé aux attaques jihadistes venues du Sahel). 8 flux RSS directs (dont 3 flux RDF d'allAfrica en
français) ; le tri de la presse lit les engins explosifs qui tuent (« Un engin explosif tue deux militaires à Matéri » était
refusé faute d'acte), les véhicules qui sautent sur une mine, les coupeurs de route qui tuent, les « individus armés non
identifiés » (pris pour une identification de suspects), les pluies diluviennes et les éboulements meurtriers ; une mine
artisanale (site d'orpaillage), un « éboulement de popularité » ou des pluies diluviennes annoncées restent hors carte.
Aucun accès réseau : réponses simulées (titres de forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import acte, press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 30, 2, 36, tzinfo=timezone.utc)
NOUVEAUX = {"visagesdubenin_bj": "BJ", "levenementprecis_bj": "BJ", "allafrica_bj": "BJ", "icilome_tg": "TG",
            "savoirnews_tg": "TG", "allafrica_tg": "TG", "connectionivoirienne_ci": "CI", "allafrica_ci": "CI"}

VISAGES = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Visages du Bénin</title>
<item><title>Un engin explosif tue deux militaires à Matéri</title><link>https://visages-du-benin.com/a1/</link>
<description><![CDATA[<p>Une patrouille a été touchée lundi sur la piste de Porga.</p>]]></description>
<pubDate>Tue, 29 Dec 2026 17:40:12 +0000</pubDate></item>
<item><title>Des coupeurs de route tuent deux commerçants sur l'axe Kandi-Banikoara</title>
<link>https://visages-du-benin.com/a2/</link><pubDate>Tue, 29 Dec 2026 14:05:00 +0000</pubDate></item>
<item><title>Le président reçoit les vœux du corps diplomatique</title><link>https://visages-du-benin.com/a3/</link>
<pubDate>Tue, 29 Dec 2026 10:00:00 +0000</pubDate></item>
<item><title>Ligue 1 : les Dragons de l'Ouémé attaquent la deuxième place</title><link>https://visages-du-benin.com/a4/</link>
<pubDate>Tue, 29 Dec 2026 09:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

ICILOME = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>iciLomé</title>
<item><title>Kpendjal : des individus armés non identifiés tuent un chef de village</title><link>https://icilome.com/a1/</link>
<pubDate>Tue, 29 Dec 2026 19:00:00 +0000</pubDate></item>
<item><title>Des soldats sautent sur une mine artisanale à Tône</title><link>https://icilome.com/a2/</link>
<pubDate>Tue, 29 Dec 2026 16:00:00 +0000</pubDate></item>
<item><title>Le corps non identifié d'un homme retrouvé au bord de la lagune</title><link>https://icilome.com/a3/</link>
<pubDate>Tue, 29 Dec 2026 12:00:00 +0000</pubDate></item>
<item><title>Le gouvernement prépare la campagne agricole 2027</title><link>https://icilome.com/a4/</link>
<pubDate>Tue, 29 Dec 2026 09:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

ALLAFRICA_CI = """<?xml version="1.0" encoding="utf-8"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns="http://purl.org/rss/1.0/"
 xmlns:dc="http://purl.org/dc/elements/1.1/">
<channel rdf:about="https://fr.allafrica.com/cotedivoire/"><title>AllAfrica - Côte d'Ivoire</title>
<link>https://fr.allafrica.com/cotedivoire/</link><description>Côte d'Ivoire</description></channel>
<item rdf:about="https://fr.allafrica.com/stories/202612290101.html"><title>Côte d'Ivoire: Pluies diluviennes à Abidjan - 5 morts
à Cocody et Yopougon</title><link>https://fr.allafrica.com/stories/202612290101.html</link>
<dc:date>2026-12-29T18:00:00+00:00</dc:date></item>
<item rdf:about="https://fr.allafrica.com/stories/202612290102.html"><title>Côte d'Ivoire: Éboulement sur un site d'orpaillage à
Kong - 7 morts</title><link>https://fr.allafrica.com/stories/202612290102.html</link><dc:date>2026-12-29T15:00:00+00:00</dc:date></item>
<item rdf:about="https://fr.allafrica.com/stories/202612290103.html"><title>Côte d'Ivoire: Mines artisanales - le gouvernement
régule l'orpaillage</title><link>https://fr.allafrica.com/stories/202612290103.html</link>
<dc:date>2026-12-29T12:00:00+00:00</dc:date></item>
<item rdf:about="https://fr.allafrica.com/stories/202612290104.html"><title>Côte d'Ivoire: Des pluies diluviennes attendues sur
le littoral ce week-end</title><link>https://fr.allafrica.com/stories/202612290104.html</link>
<dc:date>2026-12-29T10:00:00+00:00</dc:date></item>
</rdf:RDF>""".encode()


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
        assert "v0.218" in cfg["_comment"] and cfg["lang"] == "fr", sid
    for sid in ("allafrica_bj", "allafrica_tg", "allafrica_ci"):
        assert "crédit" in s[sid]["license"] and "fr.allafrica.com/tools/headlines/rdf/" in s[sid]["url"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and x.get("enabled"))
              for iso in ("BJ", "TG", "CI")}
    assert min(actifs.values()) >= 1, actifs   # des flux muets sont coupés depuis (v0.224)


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_benin_sur_la_carte():
    c = run(sources()["visagesdubenin_bj"], VISAGES)
    assert len(c.press) == 4 and all(p["country_hint"] == "BJ" for p in c.press)
    # les vœux du président et le football restent hors carte
    assert kept(c) == ["Un engin explosif tue deux militaires à Matéri",
                       "Des coupeurs de route tuent deux commerçants sur l'axe Kandi-Banikoara"]
    assert all(prouve(t) for t in kept(c))


def test_togo_sur_la_carte():
    c = run(sources()["icilome_tg"], ICILOME)
    assert all(p["country_hint"] == "TG" for p in c.press)
    # un corps « non identifié » sans violence et la campagne agricole restent hors carte
    assert kept(c) == ["Kpendjal : des individus armés non identifiés tuent un chef de village",
                       "Des soldats sautent sur une mine artisanale à Tône"]
    assert all(prouve(t) for t in kept(c))


def test_cote_ivoire_rdf_sur_la_carte():
    c = run(sources()["allafrica_ci"], ALLAFRICA_CI)
    assert len(c.press) == 4 and all(p["country_hint"] == "CI" for p in c.press)
    assert all(p["url"].startswith("https://fr.allafrica.com/stories/") for p in c.press)
    # l'orpaillage réglementé et des pluies annoncées ne sont pas des incidents
    assert kept(c) == ["Côte d'Ivoire: Pluies diluviennes à Abidjan - 5 morts à Cocody et Yopougon",
                       "Côte d'Ivoire: Éboulement sur un site d'orpaillage à Kong - 7 morts"]
    assert [event(t) for t in kept(c)] == ["flood", "landslide"]


def test_engins_explosifs_et_mines_en_francais():
    for t in ["Un engin explosif tue deux militaires à Matéri", "Deux soldats tués par un engin explosif dans le parc W",
              "Un engin explosif improvisé tue quatre soldats dans les Savanes"]:
        assert event(t) == "attack" and prouve(t), t
    for t in ["Un véhicule saute sur une mine dans le parc de la Pendjari", "Des soldats sautent sur une mine artisanale à Tône"]:
        assert event(t) == "armed_conflict" and prouve(t), t
    # une mine artisanale est aussi un site d'orpaillage : son effondrement n'est pas un fait de guerre
    assert event("Une mine artisanale s'effondre à Kong : 10 morts") != "armed_conflict"


def test_coupeurs_de_route():
    assert prouve("Des coupeurs de route tuent deux commerçants sur l'axe Kandi-Banikoara")
    assert prouve("Attaque de coupeurs de route à Tanguiéta : un mort")
    # « sèment la terreur » ne raconte pas un acte précis : Fil seulement
    assert not prouve("Des coupeurs de route sèment la terreur sur l'axe Parakou-Malanville")


def test_non_identifie_n_est_pas_une_arrestation():
    t = "Kpendjal : des individus armés non identifiés tuent un chef de village"
    assert press.context(t, "attack") is None
    # une vraie identification de suspects reste une suite d'enquête
    assert event("Attaque de Karimama : les assaillants identifiés et arrêtés") is None


def test_pluies_diluviennes_et_eboulements():
    assert event("Pluies diluviennes à Lomé : trois morts et des centaines de sinistrés") == "flood"
    assert event("Éboulement sur un site d'orpaillage à Kong : 7 morts") == "landslide"
    for t in ["Un éboulement de popularité pour le gouvernement", "Des pluies diluviennes attendues sur le littoral ce week-end"]:
        assert event(t) is None, t
