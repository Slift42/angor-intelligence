"""Séance autonome du 29 décembre 2026, 12 h 36 (v0.217) : couverture pilotée Mauritanie (aucun flux direct le 29/12),
Somalie et Syrie (un seul chacune). 10 flux RSS directs ; le tri de la presse lit les engins piégés qui explosent (« Car bomb
explodes in Manbij » passait pour un fait divers), les bombes en bord de route, les mines et restes explosifs de guerre, les
violences intercommunautaires de Syrie, l'attaque d'un poste de sûreté (« Attaque d'un poste de gendarmerie ») et le somali
(explosion, attaque, combats, morts) ; une attaque verbale en somali, un traité sur les mines ou le déminage restent hors carte.
Aucun accès réseau : réponses simulées (titres de forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import acte, press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 29, 12, 36, tzinfo=timezone.utc)
NOUVEAUX = {"kassataya_mr": "MR", "lecalame_mr": "MR", "saharamedias_mr": "MR", "shabelle_so": "SO", "sonna_so": "SO",
            "puntlandpost_so": "SO", "horseed_so": "SO", "syriadirect_sy": "SY", "syrianobserver_sy": "SY", "sana_sy": "SY"}

SHABELLE = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Shabelle Media Network</title>
<item><title>Roadside bomb kills three soldiers in Middle Shabelle</title><link>https://shabellemedia.com/a1/</link>
<description><![CDATA[<p>A roadside bomb struck a military vehicle near Balcad on Monday.</p>]]></description>
<pubDate>Mon, 28 Dec 2026 17:40:12 +0000</pubDate></item>
<item><title>Clan militias clash in Galmudug, 6 dead</title><link>https://shabellemedia.com/a2/</link>
<pubDate>Mon, 28 Dec 2026 14:05:00 +0000</pubDate></item>
<item><title>Parliament approves 2027 budget</title><link>https://shabellemedia.com/a3/</link>
<pubDate>Mon, 28 Dec 2026 10:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

PUNTLANDPOST = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Puntland Post</title>
<item><title>Qarax ka dhacay Muqdisho oo dhimasho sababay</title><link>https://puntlandpost.net/a1/</link>
<pubDate>Mon, 28 Dec 2026 19:00:00 +0000</pubDate></item>
<item><title>Dagaal culus oo ka dhacay Galmudug</title><link>https://puntlandpost.net/a2/</link>
<pubDate>Mon, 28 Dec 2026 16:00:00 +0000</pubDate></item>
<item><title>Madaxweyne Deni oo kulan la qaatay wasiirada</title><link>https://puntlandpost.net/a3/</link>
<pubDate>Mon, 28 Dec 2026 12:00:00 +0000</pubDate></item>
<item><title>Weerar af ah oo uu ku qaaday madaxweynaha</title><link>https://puntlandpost.net/a4/</link>
<pubDate>Mon, 28 Dec 2026 09:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

SYRIADIRECT = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Syria Direct</title>
<item><title>Explosion of unexploded ordnance kills three in Idlib</title><link>https://syriadirect.org/a1/</link>
<pubDate>Mon, 28 Dec 2026 15:30:00 +0000</pubDate></item>
<item><title>Bedouin clans and Druze factions clash in Suwayda</title><link>https://syriadirect.org/a2/</link>
<pubDate>Mon, 28 Dec 2026 13:00:00 +0000</pubDate></item>
<item><title>Returnees struggle with rent prices in Homs</title><link>https://syriadirect.org/a3/</link>
<pubDate>Mon, 28 Dec 2026 11:00:00 +0000</pubDate></item>
<item><title>Demining teams clear landmines in Deir ez-Zor</title><link>https://syriadirect.org/a4/</link>
<pubDate>Mon, 28 Dec 2026 08:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

LECALAME = """<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel><title>Le Calame</title>
<item><title>Attaque d'un poste de gendarmerie à Bassikounou</title><link>https://lecalame.info/?q=node/1</link>
<pubDate>Mon, 28 Dec 2026 18:00:00 +0000</pubDate></item>
<item><title>Des orpailleurs tués par des hommes armés près de la frontière malienne</title>
<link>https://lecalame.info/?q=node/2</link><pubDate>Mon, 28 Dec 2026 15:00:00 +0000</pubDate></item>
<item><title>Le maire attaque la gendarmerie en justice</title><link>https://lecalame.info/?q=node/3</link>
<pubDate>Mon, 28 Dec 2026 12:00:00 +0000</pubDate></item>
<item><title>Inondations à Kaédi : des centaines de familles sinistrées</title><link>https://lecalame.info/?q=node/4</link>
<pubDate>Mon, 28 Dec 2026 10:00:00 +0000</pubDate></item>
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
        assert "v0.217" in cfg["_comment"] and cfg["lang"] in ("fr", "ar", "en", "so"), sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and x.get("enabled"))
              for iso in ("MR", "SO", "SY")}
    assert min(actifs.values()) >= 1, actifs   # des flux muets sont coupés depuis (v0.224)


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_somalie_anglais_sur_la_carte():
    c = run(sources()["shabelle_so"], SHABELLE)
    assert len(c.press) == 3 and all(p["country_hint"] == "SO" for p in c.press)
    assert kept(c) == ["Roadside bomb kills three soldiers in Middle Shabelle", "Clan militias clash in Galmudug, 6 dead"]
    assert all(prouve(t) for t in kept(c))


def test_somali_sur_la_carte():
    c = run(sources()["puntlandpost_so"], PUNTLANDPOST)
    assert all(p["country_hint"] == "SO" for p in c.press)
    # une réunion du président et une « attaque verbale » (weerar af) restent hors carte
    assert kept(c) == ["Qarax ka dhacay Muqdisho oo dhimasho sababay", "Dagaal culus oo ka dhacay Galmudug"]
    assert all(prouve(t) for t in kept(c))


def test_syrie_sur_la_carte():
    c = run(sources()["syriadirect_sy"], SYRIADIRECT)
    assert all(p["country_hint"] == "SY" for p in c.press)
    # les loyers et le déminage ne sont pas des incidents
    assert kept(c) == ["Explosion of unexploded ordnance kills three in Idlib", "Bedouin clans and Druze factions clash in Suwayda"]
    assert all(prouve(t) for t in kept(c))


def test_mauritanie_francais_sur_la_carte():
    c = run(sources()["lecalame_mr"], LECALAME)
    assert all(p["country_hint"] == "MR" for p in c.press)
    assert kept(c) == ["Attaque d'un poste de gendarmerie à Bassikounou",
                       "Des orpailleurs tués par des hommes armés près de la frontière malienne",
                       "Inondations à Kaédi : des centaines de familles sinistrées"]
    assert all(prouve(t) for t in kept(c)[:2])


def test_engin_piege_n_est_jamais_un_fait_divers():
    for t in ["Car bomb explodes in Manbij", "Roadside bomb kills soldier", "Attack on army base in Lower Shabelle",
              "Al-Shabaab fighters attack police station in Beledweyne", "Attack on convoy kills two in Gedo"]:
        assert event(t) in ("attack", "terrorism") and prouve(t), t
    # un projet déjoué reste dans le Fil
    assert event("Car bomb plot foiled in Mogadishu") is None


def test_mines_et_restes_explosifs():
    for t in ["Landmine explosion kills shepherd in Hama countryside", "Landmine kills two children",
              "Remnants of war explode, killing two children in Idlib", "انفجار لغم من مخلفات الحرب في ريف إدلب",
              "2 Syrian soldiers injured in landmine explosion in Raqqa countryside"]:
        assert event(t) == "armed_conflict" and prouve(t), t
    for t in ["Syria joins Ottawa landmine treaty", "Demining teams clear landmines in Deir ez-Zor",
              "Unexploded bomb found near school in Aleppo"]:
        assert event(t) is None, t


def test_violences_intercommunautaires_de_syrie():
    assert event("Sectarian killings in Homs countryside") == "armed_conflict"
    assert prouve("Sectarian killings in Homs countryside")
    # « factions » au parlement : pas des combats
    assert event("Factions clash over cabinet seats in parliament") is None


def test_somali_sans_faux_sens():
    for t in ["Dagaal ka dhan ah musuqmaasuqa", "Dagaalka siyaasadeed ee Muqdisho", "Weerar af ah oo uu ku qaaday madaxweynaha"]:
        assert event(t) is None, t
    assert event("Weerar lagu qaaday saldhig ciidan oo ku yaal Shabeellaha Hoose") == "attack"
    assert event("Des hommes armés arrêtés à Nouadhibou") is None
