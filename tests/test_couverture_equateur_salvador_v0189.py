"""Séance autonome du 24 décembre 2026, 12 h 36 (v0.189) : couverture pilotée Équateur et Salvador (pays à risque
élevé sans aucun flux direct le 24/12). 9 flux RSS directs ; le tri de la presse lit les massacres et mutineries de
prison, les groupes criminels déclarés terroristes en Équateur (Los Lobos, Los Choneros…), les attentats à l'explosif
contre les ponts et les pylônes, l'extorsion (bus incendiés) et les blocages de routes des grèves nationales.
Aucun accès réseau : réponses simulées (titres de forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 24, 12, 36, tzinfo=timezone.utc)
NOUVEAUX = {"eluniverso_ec": "EC", "elcomercio_ec": "EC", "lahora_ec": "EC", "elmercurio_ec": "EC",
            "ecuadortimes_ec": "EC", "colatino_sv": "SV", "lapagina_sv": "SV", "elsalvadortimes_sv": "SV",
            "diario1_sv": "SV"}

UNIVERSO = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>El Universo</title>
<item><title>Motín carcelario en la Penitenciaría del Litoral deja 6 reos muertos</title>
<link>https://www.eluniverso.com/a1</link><pubDate>Thu, 24 Dec 2026 09:00:00 +0000</pubDate>
<description>Los enfrentamientos entre bandas comenzaron en la madrugada.</description></item>
<item><title>Atentado con explosivos contra un puente en Los Ríos</title>
<link>https://www.eluniverso.com/a2</link><pubDate>Thu, 24 Dec 2026 08:30:00 +0000</pubDate></item>
<item><title>Extorsión: vacunadores queman bus en el norte de Guayaquil</title>
<link>https://www.eluniverso.com/a3</link><pubDate>Thu, 24 Dec 2026 08:00:00 +0000</pubDate></item>
<item><title>Barcelona SC gana la final ante Liga de Quito</title>
<link>https://www.eluniverso.com/a4</link><pubDate>Thu, 24 Dec 2026 07:00:00 +0000</pubDate></item>
<item><title>Juez dicta prisión preventiva para miembros de banda criminal</title>
<link>https://www.eluniverso.com/a5</link><pubDate>Thu, 24 Dec 2026 06:00:00 +0000</pubDate></item>
</channel></rss>""".encode()

LAPAGINA = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>La Página</title>
<item><title>Sismo de magnitud 5,8 sacude El Salvador</title>
<link>https://lapagina.com.sv/a1</link><pubDate>Thu, 24 Dec 2026 10:00:00 +0000</pubDate></item>
<item><title>Capturan a 20 pandilleros de la MS-13 en San Miguel</title>
<link>https://lapagina.com.sv/a2</link><pubDate>Thu, 24 Dec 2026 09:00:00 +0000</pubDate></item>
<item><title>Festival navideño reúne a miles en el Centro Histórico</title>
<link>https://lapagina.com.sv/a3</link><pubDate>Thu, 24 Dec 2026 08:00:00 +0000</pubDate></item>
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
        assert "v0.189" in cfg["_comment"] and "Feedspot" in cfg["_comment"], sid
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and (x.get("enabled") or x.get("_disabled")))
              for iso in ("EC", "SV")}
    assert actifs["EC"] >= 5 and actifs["SV"] >= 4, actifs


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_equateur_prisons_sabotages_extorsion_sur_la_carte():
    c = run(sources()["eluniverso_ec"], UNIVERSO)
    assert len(c.press) == 5 and all(p["country_hint"] == "EC" for p in c.press)
    # le sport et la suite judiciaire restent hors carte
    assert kept(c) == ["Motín carcelario en la Penitenciaría del Litoral deja 6 reos muertos",
                       "Atentado con explosivos contra un puente en Los Ríos",
                       "Extorsión: vacunadores queman bus en el norte de Guayaquil"]


def test_salvador_seisme_oui_arrestations_non():
    c = run(sources()["lapagina_sv"], LAPAGINA)
    assert all(p["country_hint"] == "SV" for p in c.press)
    assert kept(c) == ["Sismo de magnitud 5,8 sacude El Salvador"]


def test_tri_groupes_criminels_et_mutineries():
    assert event("Los Lobos y Los Choneros se enfrentan en la cárcel de Machala: 15 reos muertos") == "attack"
    assert event("Masacre carcelaria en la Penitenciaría: 31 reos asesinados") == "attack"
    assert event("Banda criminal secuestra a comerciante en Durán") == "attack"
    assert event("Amotinamiento en la cárcel de Turi deja 3 presos fallecidos") == "unrest"
    assert event("Paro nacional: manifestantes bloquean vías en la Sierra") == "unrest"


def test_tri_faux_sens_ecartes():
    # « motín » seul (vestiaire), le club de football « Los Lobos », un pont inauguré, une annonce politique
    for t in ["Motín en el vestuario del Emelec tras la derrota", "Los Lobos de la UPN ganan el clásico",
              "Inauguran nuevo puente sobre el río Guayas", "Presidente Noboa presenta plan de seguridad",
              "Capturan a 20 pandilleros de la MS-13 en San Miguel"]:
        assert event(t) is None, t
