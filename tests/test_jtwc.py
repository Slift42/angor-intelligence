"""JTWC : cyclones du Pacifique Nord-Ouest, de l'océan Indien et de l'hémisphère Sud (v0.58).

Réponses simulées (le cloud de développement n'accède pas à metoc.navy.mil) : flux RSS dont chaque élément liste en
HTML les cyclones actifs d'un groupe de bassins, et texte d'avis « WTPN31 PGTW » au format des avis du JTWC."""
from datetime import datetime, timezone
from types import SimpleNamespace

from veille import corroborate, quality
from veille import foresight_verif as fv
from veille.connectors import REGISTRY, jtwc

NOW = datetime(2026, 11, 18, 9, tzinfo=timezone.utc)
BASE = "https://www.metoc.navy.mil/jtwc/products/"

RSS = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Joint Typhoon Warning Center</title>
<item><title>Current Northwest Pacific/North Indian Ocean* Tropical Systems</title>
<description><![CDATA[<p><b>Northwest Pacific/North Indian Ocean* Tropical Systems</b></p>
<p><font color="red"><b>Super Typhoon 26W (Man-yi) Warning #33 </b></font><br><b>Issued at 18/0300Z</b><br>
<a href='https://www.metoc.navy.mil/jtwc/products/wp2626web.txt' target='newwin'>TC Warning Text </a><br>
<a href='https://www.metoc.navy.mil/jtwc/products/wp2626.gif' target='newwin'>JMV 3.0 Graphic</a></p>
<p><b>Tropical Storm 27W (Usagi) Warning #4 </b><br><b>Issued at 18/0300Z</b><br>
<a href='https://www.metoc.navy.mil/jtwc/products/wp2726web.txt' target='newwin'>TC Warning Text </a></p>
<p><b>Tropical Cyclone Formation Alert Invest 93W</b><br>
<a href='https://www.metoc.navy.mil/jtwc/products/wp9326web.txt'>TCFA Text</a></p>
<p><b>Tropical Cyclone 05B (Five) Warning #2 </b><br><b>Issued at 18/0000Z</b><br>
<a href='https://www.metoc.navy.mil/jtwc/products/io0526web.txt'>TC Warning Text </a></p>
<p>*North Indian Ocean includes the Bay of Bengal and Arabian Sea</p>]]></description>
<pubDate>Wed, 18 Nov 2026 03:30:00 GMT</pubDate></item>
<item><title>Current Central/Eastern Pacific Tropical Systems</title>
<description><![CDATA[<p><b>Hurricane 18E (Raymond) Warning #12</b><br>Issued at 18/0300Z<br>
<a href='https://www.metoc.navy.mil/jtwc/products/ep1826web.txt'>TC Warning Text</a></p>]]></description>
<pubDate>Wed, 18 Nov 2026 03:30:00 GMT</pubDate></item>
<item><title>Current Southern Hemisphere Tropical Systems</title>
<description><![CDATA[<p><b>Tropical Cyclone 03S (Ancha) Warning #7</b><br><b>Issued at 17/2100Z</b><br>
<a href='/jtwc/products/sh0327web.txt'>TC Warning Text</a></p>]]></description>
<pubDate>Tue, 17 Nov 2026 21:30:00 GMT</pubDate></item>
</channel></rss>"""


def _warning(num, when, lat, lon, wind, gust, move=(285, 13)):
    return f"""WTPN31 PGTW {when}
MSGID/GENADMIN/JOINT TYPHOON WRNCEN PEARL HARBOR HI//
SUBJ/TROPICAL CYCLONE WARNING//
RMKS/
1. {num} WARNING NR 033
   02 ACTIVE TROPICAL CYCLONES IN NORTHWESTPAC
   MAX SUSTAINED WINDS BASED ON ONE-MINUTE AVERAGE
    ---
   WARNING POSITION:
   {when[:4]}00Z --- NEAR {lat} {lon}
     MOVEMENT PAST SIX HOURS - {move[0]:03d} DEGREES AT {move[1]:02d} KTS
     POSITION ACCURATE TO WITHIN 020 NM
   PRESENT WIND DISTRIBUTION:
   MAX SUSTAINED WINDS - {wind:03d} KT, GUSTS {gust:03d} KT
    ---
   12 HRS, VALID AT:
   181200Z --- 16.8N 118.9E
   MAX SUSTAINED WINDS - 060 KT, GUSTS 075 KT
"""


TEXTS = {
    BASE + "wp2626web.txt": _warning("SUPER TYPHOON 26W (MAN-YI)", "180300", "15.9N", "121.6E", 140, 170),
    BASE + "wp2726web.txt": _warning("TROPICAL STORM 27W (USAGI)", "180300", "17.2N", "131.4E", 45, 55),
    BASE + "io0526web.txt": _warning("TROPICAL CYCLONE 05B (FIVE)", "180000", "14.1N", "86.3E", 70, 85),
    BASE + "sh0327web.txt": _warning("TROPICAL CYCLONE 03S (ANCHA)", "172100", "18.5S", "48.0E", 105, 130,
                                     move=(250, 8)),
}


def _ctx(countries, logs):
    return SimpleNamespace(now=NOW, countries=countries, log=logs.append, state={}, purge=[],
                           prefetch={jtwc.URL: SimpleNamespace(content=RSS.encode())}, advisories={})


def _fetch(monkeypatch, countries, texts=None):
    calls, logs = [], []

    def fake(url, **kw):
        calls.append((url, kw.get("robots")))
        body = (texts or TEXTS).get(url)
        if body is None:
            raise OSError("404")
        return SimpleNamespace(text=body, content=body.encode())
    monkeypatch.setattr(jtwc.http, "get", fake)
    out = jtwc.fetch({"id": "jtwc", "url": jtwc.URL, "max_age_days": 2}, _ctx(countries, logs))
    return {e["id"]: e for e in out}, calls, logs


def test_jtwc_un_cyclone_une_fiche_avec_position_et_gravite(monkeypatch, countries):
    ev, calls, _ = _fetch(monkeypatch, countries)
    assert set(ev) == {"jtwc-2026-26W", "jtwc-2026-27W", "jtwc-2026-05B", "jtwc-2026-03S"}
    manyi, usagi, five, ancha = (ev[f"jtwc-2026-{k}"] for k in ("26W", "27W", "05B", "03S"))
    assert manyi["category"] == "cyclone" and manyi["source"] == "JTWC" and manyi["severity"] == 4
    assert manyi["title"] == "Super Typhoon 26W (Man-Yi) – JTWC warning 33"
    assert (manyi["lat"], manyi["lon"]) == (15.9, 121.6) and manyi["country"] == "PH"   # Luçon, sur terre
    assert manyi["date"].startswith("2026-11-18T03:00")
    assert "Max sustained winds 140 kt, gusts 170 kt" in manyi["summary"] and "moving 285° at 13 kt" in manyi["summary"]
    assert usagi["severity"] == 2 and usagi["country"] is None and usagi["place"] == "Northwest Pacific"
    assert five["severity"] == 3 and five["place"] == "Bay of Bengal"
    assert (ancha["lat"], ancha["lon"]) == (-18.5, 48.0) and ancha["country"] == "MG" and ancha["severity"] == 4
    assert ancha["url"] == BASE + "sh0327web.txt"                       # lien relatif complété
    assert all(robots for _, robots in calls)                          # robots.txt respecté pour chaque avis


def test_jtwc_ecarte_invest_tcfa_et_bassins_noaa(monkeypatch, countries):
    ev, calls, _ = _fetch(monkeypatch, countries)
    assert not any("93W" in k or "18E" in k for k in ev)               # zone perturbée et Pacifique Est (NOAA)
    assert all("wp93" not in u and "ep18" not in u for u, _ in calls)   # sans même lire leur texte


def test_jtwc_avis_illisible_sans_bloquer_les_autres(monkeypatch, countries):
    texts = {k: v for k, v in TEXTS.items() if "wp27" not in k}
    ev, _, logs = _fetch(monkeypatch, countries, texts)
    assert "jtwc-2026-27W" not in ev and "jtwc-2026-26W" in ev
    assert any("27W" in m for m in logs) and any("sans position" in m for m in logs)


def test_jtwc_identifiant_stable_d_un_avis_a_l_autre(monkeypatch, countries):
    first, _, _ = _fetch(monkeypatch, countries)
    texts = dict(TEXTS)
    texts[BASE + "wp2626web.txt"] = _warning("TYPHOON 26W (MAN-YI)", "180900", "16.4N", "119.8E", 95, 115)
    again, _, _ = _fetch(monkeypatch, countries, texts)
    assert set(first) == set(again)
    assert again["jtwc-2026-26W"]["severity"] == 3 and again["jtwc-2026-26W"]["lon"] == 119.8


def test_jtwc_lecture_des_elements():
    s = jtwc.storms(RSS.split("<description>")[1])
    assert [(x["num"], x["basin"], x["warning"]) for x in s] == [("26", "W", 33), ("27", "W", 4), ("05", "B", 2)]
    assert s[0]["issued"] == ("18", "03", "00") and s[1]["text_url"] == BASE + "wp2726web.txt"
    info = jtwc.warning_text(TEXTS[BASE + "wp2626web.txt"])
    assert info["wind"] == 140 and info["gust"] == 170 and info["dhm"] == ("18", "03", "00")
    assert jtwc.severity("tropical storm", 63) == 2 and jtwc.severity("typhoon", 64) == 3
    assert jtwc.severity("typhoon", 96) == 4 and jtwc.severity("typhoon") == 3 and jtwc.severity("tropical depression") == 2


def test_jtwc_mois_precedent():
    """« Issued at 31/2100Z » lu le 1er du mois : c'est le mois précédent."""
    d = jtwc._when("31", "21", "00", datetime(2026, 1, 1, 3, tzinfo=timezone.utc))
    assert d == datetime(2025, 12, 31, 21, tzinfo=timezone.utc)


def test_jtwc_cotation_capteur_et_verification_tempete(monkeypatch, countries):
    assert REGISTRY["jtwc"] is jtwc
    assert "JTWC" in quality.OFFICIAL and "JTWC" in quality.SENSORS and "JTWC" in corroborate.SENSORS
    ev, _, _ = _fetch(monkeypatch, countries)
    inc = fv.observed(list(ev.values()))
    assert len(inc) == 4                                     # incidents constatés, pas des vigilances
    spec = fv._spec({"verification": {"categories": ["storm", "cyclone"], "rayon_km": 100,
                                      "exclure_sources": ["GDACS"]}})
    assert all(fv._matches(i, spec) for i in inc)            # confirment TEMPETE_MONDE (GDACS seul est exclu)
