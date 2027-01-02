"""Séance autonome du 1er janvier 2027, 2 h 36 (v0.222) : couverture pilotée Thaïlande, Malaisie et Viêt Nam (aucun flux
direct le 01/01). 12 flux directs (dont un en malais et un en vietnamien) ; le tri de la presse lit les attaques du Sud de la
Thaïlande contre les rangers et les volontaires de défense (« Bomb attack kills two rangers in Narathiwat » était écarté comme
fait divers), les insurgés du BRN, les enlèvements d'Abu Sayyaf au large de Sabah, et en vietnamien les pluies et crues
meurtrières (« Mưa lũ … làm 12 người chết » passait à travers) et les typhons cités par leur nom (« … chết do bão ») ; un derby
des Rangers, un lâcher de barrage (« xả lũ »), une flambée des prix (« bão giá ») et des pluies annoncées restent hors carte.
Aucun accès réseau : réponses simulées (titres de forme réelle, faits inventés)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import acte, press
from veille.connectors import Context, rss
from veille.geo import Countries

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2027, 1, 1, 1, 36, tzinfo=timezone.utc)
NOUVEAUX = {"bangkokpost_th": "TH", "khaosod_th": "TH", "pattayanews_th": "TH", "bernama_my": "MY", "fmt_my": "MY",
            "malaymail_my": "MY", "borneopost_my": "MY", "utusan_my": "MY", "vnexpress_en_vn": "VN", "vnexpress_vn": "VN",
            "tuoitrenews_vn": "VN", "vietnamnews_vn": "VN"}
LANGUES = {"utusan_my": "ms", "vnexpress_vn": "vi"}

BANGKOKPOST = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Bangkok Post - Thailand</title>
<item><title>Bomb attack kills two rangers in Narathiwat</title>
<link>https://www.bangkokpost.com/thailand/general/3100001/a1</link><pubDate>Fri, 01 Jan 2027 07:00:00 +0700</pubDate></item>
<item><title>BRN insurgents attack checkpoint in Yala, one wounded</title>
<link>https://www.bangkokpost.com/thailand/general/3100002/a2</link><pubDate>Fri, 01 Jan 2027 06:00:00 +0700</pubDate></item>
<item><title>Thai-Cambodian border clashes leave five soldiers dead</title>
<link>https://www.bangkokpost.com/thailand/general/3100003/a3</link><pubDate>Fri, 01 Jan 2027 05:00:00 +0700</pubDate></item>
<item><title>Countdown crowds fill Bangkok as New Year celebrations pass peacefully</title>
<link>https://www.bangkokpost.com/thailand/general/3100004/a4</link><pubDate>Fri, 01 Jan 2027 04:00:00 +0700</pubDate></item>
</channel></rss>""".encode()

BORNEOPOST = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>The Borneo Post</title>
<item><title>Abu Sayyaf gunmen abduct fishermen off Lahad Datu</title><link>https://www.theborneopost.com/2027/01/01/a1/</link>
<pubDate>Fri, 01 Jan 2027 08:00:00 +0800</pubDate></item>
<item><title>Sabah landslide kills four in Ranau</title><link>https://www.theborneopost.com/2027/01/01/a2/</link>
<pubDate>Fri, 01 Jan 2027 07:00:00 +0800</pubDate></item>
<item><title>Sarawak Rangers beat Sabah in Borneo Cup final</title><link>https://www.theborneopost.com/2027/01/01/a3/</link>
<pubDate>Fri, 01 Jan 2027 06:00:00 +0800</pubDate></item>
</channel></rss>""".encode()

VNEXPRESS = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Thời sự - VnExpress RSS</title>
<item><title>Mưa lũ ở miền Trung làm 12 người chết và mất tích</title><link>https://vnexpress.net/mua-lu-mien-trung-4900001.html</link>
<pubDate>Fri, 01 Jan 2027 08:00:00 +0700</pubDate></item>
<item><title>Ba người chết do bão ở Quảng Bình</title><link>https://vnexpress.net/ba-nguoi-chet-do-bao-4900002.html</link>
<pubDate>Fri, 01 Jan 2027 07:00:00 +0700</pubDate></item>
<item><title>Thủy điện xả lũ, dân hạ du được cảnh báo</title><link>https://vnexpress.net/thuy-dien-xa-lu-4900003.html</link>
<pubDate>Fri, 01 Jan 2027 06:00:00 +0700</pubDate></item>
<item><title>Dự báo mưa lớn ở Hà Nội cuối tuần</title><link>https://vnexpress.net/du-bao-mua-lon-4900004.html</link>
<pubDate>Fri, 01 Jan 2027 05:00:00 +0700</pubDate></item>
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
        assert "v0.222" in cfg["_comment"] and cfg["lang"] == LANGUES.get(sid, "en"), sid
    assert "accord exprès" in s["bernama_my"]["_comment"]
    urls = [x["url"] for x in s.values() if x.get("url")]
    assert len(urls) == len(set(urls))
    ids = [x["id"] for x in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]]
    assert len(ids) == len(set(ids))
    actifs = {iso: sum(1 for x in s.values() if x.get("type") == "rss" and x.get("country") == iso and x.get("enabled"))
              for iso in ("TH", "MY", "VN")}
    assert min(actifs.values()) >= 1, actifs   # des flux muets sont coupés depuis (v0.224)


def test_licences_traduites_et_registre():
    flat = (ROOT / "tools" / "risk_workbook_en.json").read_text(encoding="utf-8")
    reg = (ROOT / "doc" / "REGISTRE_LICENCES.md").read_text(encoding="utf-8")
    for sid in NOUVEAUX:
        cfg = sources()[sid]
        assert json.dumps(cfg["license"], ensure_ascii=False) in flat, sid
        assert not cfg["enabled"] or cfg["name"] in reg, sid   # une source désactivée sort du registre


def test_thailande_sur_la_carte():
    c = run(sources()["bangkokpost_th"], BANGKOKPOST)
    assert len(c.press) == 4 and all(p["country_hint"] == "TH" for p in c.press)
    # une foule du Nouvel An qui fête sans incident reste au Fil
    assert kept(c) == ["Bomb attack kills two rangers in Narathiwat", "BRN insurgents attack checkpoint in Yala, one wounded",
                       "Thai-Cambodian border clashes leave five soldiers dead"]
    assert [event(t) for t in kept(c)] == ["attack", "armed_conflict", "armed_conflict"]
    assert all(prouve(t) for t in kept(c))


def test_malaisie_sur_la_carte():
    c = run(sources()["borneopost_my"], BORNEOPOST)
    assert len(c.press) == 3 and all(p["country_hint"] == "MY" for p in c.press)
    # une équipe de football nommée « Rangers » n'est pas une cible de sûreté
    assert kept(c) == ["Abu Sayyaf gunmen abduct fishermen off Lahad Datu", "Sabah landslide kills four in Ranau"]
    assert [event(t) for t in kept(c)] == ["attack", "landslide"]
    assert prouve(kept(c)[0])


def test_vietnam_sur_la_carte():
    c = run(sources()["vnexpress_vn"], VNEXPRESS)
    assert len(c.press) == 4 and all(p["country_hint"] == "VN" for p in c.press)
    # un lâcher de barrage annoncé et des pluies prévues restent hors carte
    assert kept(c) == ["Mưa lũ ở miền Trung làm 12 người chết và mất tích", "Ba người chết do bão ở Quảng Bình"]
    assert [event(t) for t in kept(c)] == ["flood", "cyclone"]


def test_sud_thai_et_sabah_mieux_lus():
    for t, cat in [("Bomb kills two defence volunteers in Pattani", "attack"),
                   ("Paramilitary rangers ambushed in Yala, three killed", "attack"),
                   ("Southern insurgents set off bombs at 10 sites in Narathiwat", "armed_conflict"),
                   ("Kidnap-for-ransom group abducts three crew off Semporna", "attack")]:
        assert event(t) == cat, t
        assert prouve(t), t
    for t in ["Rangers beat Celtic in Old Firm derby", "Bão giá vàng đầu năm", "Park rangers welcome New Year visitors"]:
        assert event(t) is None, t
