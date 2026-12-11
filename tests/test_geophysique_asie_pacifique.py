"""Séance autonome du 9 décembre 2026 (v0.58) : réseaux géophysiques nationaux d'Asie-Pacifique.

- GeoNet (Nouvelle-Zélande) : niveaux d'alerte volcanique officiels et séismes d'intensité ressentie MMI ≥ 5 ;
- BMKG (Indonésie) : séismes ressentis, intensité MMI par localité, potentiel de tsunami.
Réponses simulées (le cloud n'accède pas aux sites) ; fusion avec l'USGS et recoupement avec la presse."""
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from veille import corroborate, dedupe, quality
from veille.connectors import REGISTRY, bmkg, geonet, usgs

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)


def _ctx(countries, state=None, now=NOW):
    logs = []
    return SimpleNamespace(now=now, countries=countries, log=logs.append, state={} if state is None else state,
                           purge=[], prefetch={}, advisories={}, logs=logs)


def _sources():
    return {s["id"]: s for s in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]}


VAL = {"type": "FeatureCollection", "features": [
    {"type": "Feature", "geometry": {"type": "Point", "coordinates": [177.183, -37.521]},
     "properties": {"acc": "Orange", "activity": "Minor volcanic eruption.", "hazards": "Eruption hazards near vent.",
                    "level": 3, "volcanoID": "whiteisland", "volcanoTitle": "Whakaari/White Island"}},
    {"type": "Feature", "geometry": {"type": "Point", "coordinates": [175.563, -39.281]},
     "properties": {"acc": "Yellow", "activity": "Moderate to heightened volcanic unrest.",
                    "hazards": "Volcanic unrest hazards, potential for eruption hazards.", "level": 2,
                    "volcanoID": "ruapehu", "volcanoTitle": "Ruapehu"}},
    {"type": "Feature", "geometry": {"type": "Point", "coordinates": [175.896, -38.784]},
     "properties": {"acc": "Green", "activity": "Minor volcanic unrest.", "hazards": "Volcanic unrest hazards.",
                    "level": 1, "volcanoID": "taupo", "volcanoTitle": "Taupō"}},
    {"type": "Feature", "geometry": {"type": "Point", "coordinates": [174.77, -36.9]},
     "properties": {"acc": "Green", "level": 0, "volcanoID": "aucklandvolcanicfield", "volcanoTitle": "Auckland"}},
]}

QUAKES = {"type": "FeatureCollection", "features": [
    {"type": "Feature", "geometry": {"type": "Point", "coordinates": [172.69, -43.53]},
     "properties": {"publicID": "2026p912345", "time": "2026-12-09T03:14:15.000Z", "depth": 8.2, "magnitude": 5.4,
                    "mmi": 6, "locality": "10 km south-east of Christchurch", "quality": "best"}},
    {"type": "Feature", "geometry": {"type": "Point", "coordinates": [176.1, -38.6]},
     "properties": {"publicID": "2026p900001", "time": "2026-12-08T20:00:00Z", "depth": 5, "magnitude": 4.1,
                    "mmi": 5, "locality": "15 km north of Taupō", "quality": "preliminary"}},
    {"type": "Feature", "geometry": {"type": "Point", "coordinates": [176.1, -38.6]},
     "properties": {"publicID": "2026p900002", "time": "2026-12-08T21:00:00Z", "magnitude": 4.0, "mmi": 5,
                    "locality": "Supprimé", "quality": "deleted"}},
    {"type": "Feature", "geometry": {"type": "Point", "coordinates": [174.8, -41.3]},
     "properties": {"publicID": "2026p800000", "time": "2026-12-01T10:00:00Z", "magnitude": 5.0, "mmi": 6,
                    "locality": "Trop ancien", "quality": "best"}},
]}


def _fake_geonet(calls, val=VAL, quakes=QUAKES):
    def fake(url, params=None, headers=None, **_):
        calls.append((url, dict(params or {}), dict(headers or {})))
        if url.endswith("/volcano/val"):
            if isinstance(val, Exception):
                raise val
            return val
        if isinstance(quakes, Exception):
            raise quakes
        return quakes
    return fake


# ------------------------------------------------------------------ déclaration des sources
def test_sources_declarees():
    src = _sources()
    assert REGISTRY["geonet"] is geonet and REGISTRY["bmkg"] is bmkg
    for k, lic in (("geonet", "CC BY 3.0 NZ"), ("bmkg", "BMKG")):
        s = src[k]
        assert s["enabled"] and s["type"] == k and s["reliability"] == "A" and lic in s["license"]
    for name in ("GeoNet", "BMKG"):
        assert name in quality.OFFICIAL and name in quality.SENSORS and name in corroborate.SENSORS


# ------------------------------------------------------------------ GeoNet
def test_geonet_alertes_volcaniques_et_seismes(monkeypatch, countries):
    calls = []
    monkeypatch.setattr(geonet.http, "get_json", _fake_geonet(calls))
    ctx = _ctx(countries)
    ev = {e["id"]: e for e in geonet.fetch(_sources()["geonet"], ctx)}
    assert all(h["Accept"] == "application/vnd.geo+json;version=2" for _, _, h in calls)
    assert any(p.get("MMI") == 5 for _, p, _ in calls)
    assert set(ev) == {"geonet-val-whiteisland-3", "geonet-val-ruapehu-2", "geonet-2026p912345", "geonet-2026p900001"}
    wi, ru = ev["geonet-val-whiteisland-3"], ev["geonet-val-ruapehu-2"]
    assert (wi["category"], wi["severity"], wi["source"]) == ("volcano", 3, "GeoNet")
    assert "Aviation colour code: Orange" in wi["summary"] and wi["url"] == "https://www.geonet.org.nz/volcano/whiteisland"
    assert wi["country"] == "NZ" and wi["date"] == "2026-12-09T12:00:00+00:00" and "official_alert" in wi["tags"]
    assert (ru["severity"], ru["title"]) == (2, "Ruapehu – Volcanic Alert Level 2")
    chc = ev["geonet-2026p912345"]
    assert (chc["category"], chc["severity"], chc["country"]) == ("earthquake", 3, "NZ")   # MMI 6 : forte
    assert chc["title"] == "M 5.4 – 10 km south-east of Christchurch" and "MMI 6" in chc["summary"]
    assert ev["geonet-2026p900001"]["severity"] == 2                                        # MMI 5, M 4,1
    # mémoire des niveaux : le taupō (niveau 1) est mémorisé, pas publié
    assert ctx.state["geonet_val"]["taupo"]["level"] == 1


def test_geonet_date_du_niveau_conservee_puis_changee(monkeypatch, countries):
    state = {}
    monkeypatch.setattr(geonet.http, "get_json", _fake_geonet([], quakes={"features": []}))
    geonet.fetch({"quakes": False}, _ctx(countries, state, NOW.replace(hour=1)))
    again = {e["id"]: e for e in geonet.fetch({"quakes": False}, _ctx(countries, state))}
    assert again["geonet-val-ruapehu-2"]["date"] == "2026-12-09T01:00:00+00:00"      # niveau inchangé : date d'origine
    up = json.loads(json.dumps(VAL))
    up["features"][1]["properties"]["level"] = 3
    monkeypatch.setattr(geonet.http, "get_json", _fake_geonet([], val=up))
    ev = {e["id"]: e for e in geonet.fetch({"quakes": False}, _ctx(countries, state))}
    assert ev["geonet-val-ruapehu-3"]["date"] == "2026-12-09T12:00:00+00:00"         # nouveau niveau = fait nouveau


def test_geonet_un_service_en_panne_n_empeche_pas_l_autre(monkeypatch, countries):
    monkeypatch.setattr(geonet.http, "get_json", _fake_geonet([], val=RuntimeError("503")))
    ctx = _ctx(countries)
    ev = geonet.fetch({}, ctx)
    assert {e["category"] for e in ev} == {"earthquake"} and any("503" in m for m in ctx.logs)
    monkeypatch.setattr(geonet.http, "get_json", _fake_geonet([], val=RuntimeError("a"), quakes=RuntimeError("b")))
    try:
        geonet.fetch({}, _ctx(countries))
    except RuntimeError as exc:
        assert str(exc) == "a"
    else:
        raise AssertionError("les deux services en panne : l'erreur doit remonter à l'état des sources")


# ------------------------------------------------------------------ BMKG
BMKG = {"Infogempa": {"gempa": [
    {"Tanggal": "09 Des 2026", "Jam": "10:02:11 WIB", "DateTime": "2026-12-09T03:02:11+00:00",
     "Coordinates": "-7.42,107.81", "Lintang": "7.42 LS", "Bujur": "107.81 BT", "Magnitude": "3.6",
     "Kedalaman": "8 km", "Wilayah": "Pusat gempa berada di darat 12 km BaratLaut Kab. Garut",
     "Dirasakan": "III - IV Garut, II Tasikmalaya"},
    {"DateTime": "2026-12-08T18:40:00+00:00", "Coordinates": "-0.92,119.87", "Magnitude": "5.9",
     "Kedalaman": "10 km", "Wilayah": "26 km Tenggara DONGGALA-SULTENG", "Dirasakan": "VI Palu, V Donggala",
     "Potensi": "Berpotensi tsunami"},
    {"DateTime": "2026-12-08T10:00:00+00:00", "Coordinates": "-8.5,115.2", "Magnitude": "2.8",
     "Kedalaman": "5 km", "Wilayah": "Trop faible", "Dirasakan": "II Denpasar"},
    {"DateTime": "2026-12-01T10:00:00+00:00", "Coordinates": "-8.5,115.2", "Magnitude": "4.8",
     "Kedalaman": "5 km", "Wilayah": "Trop ancien", "Dirasakan": "IV Denpasar"},
    {"DateTime": "2026-12-09T05:00:00+00:00", "Coordinates": "", "Magnitude": "4.0", "Wilayah": "Sans position"},
]}}


def test_bmkg_intensite_et_tsunami():
    assert bmkg.max_mmi("III - IV Garut, II Tasikmalaya") == 4 and bmkg.max_mmi("VII Palu") == 7
    assert bmkg.max_mmi("Dirasakan di Garut") is None and bmkg.max_mmi("") is None
    assert bmkg._tsunami("Berpotensi tsunami") and not bmkg._tsunami("Tidak berpotensi tsunami")
    assert bmkg.severity(3.6, 4) == 1 and bmkg.severity(5.9, 6) == 3 and bmkg.severity(5.9, 6, True) == 4
    assert bmkg.severity(7.1, None) == 4


def test_bmkg_seismes_ressentis(monkeypatch, countries):
    seen = []
    monkeypatch.setattr(bmkg.http, "get_json", lambda url, **_: seen.append(url) or BMKG)
    ev = {e["id"]: e for e in bmkg.fetch(_sources()["bmkg"], _ctx(countries))}
    assert seen == [bmkg.URL]
    assert set(ev) == {"bmkg-20261209030211", "bmkg-20261208184000"}
    garut, palu = ev["bmkg-20261209030211"], ev["bmkg-20261208184000"]
    assert (garut["source"], garut["category"], garut["severity"], garut["country"]) == ("BMKG", "earthquake", 1, "ID")
    assert garut["date"] == "2026-12-09T03:02:11+00:00" and "Felt (MMI): III - IV Garut" in garut["summary"]
    assert (garut["lat"], garut["lon"]) == (-7.42, 107.81)
    assert (palu["severity"], palu["tags"]) == (4, ["tsunami"]) and "potential tsunami" in palu["summary"]


def test_bmkg_un_seul_seisme_objet(monkeypatch, countries):
    one = {"Infogempa": {"gempa": BMKG["Infogempa"]["gempa"][0]}}
    monkeypatch.setattr(bmkg.http, "get_json", lambda url, **_: one)
    assert [e["id"] for e in bmkg.fetch({}, _ctx(countries))] == ["bmkg-20261209030211"]


# ------------------------------------------------------------------ recoupement
def test_fusion_avec_l_usgs(monkeypatch, countries):
    """Même séisme vu par l'USGS et GeoNet : une seule fiche, l'USGS en tête, deux sources officielles."""
    monkeypatch.setattr(geonet.http, "get_json", _fake_geonet([], val={"features": []}))
    gn = [e for e in geonet.fetch({}, _ctx(countries)) if e["id"] == "geonet-2026p912345"]
    usgs_ev = usgs.make_event(id="usgs-us7000abcd", source="USGS", category="earthquake", severity=3,
                              title="M 5.5 - 12 km SE of Christchurch, New Zealand", date="2026-12-09T03:14:18Z",
                              lat=-43.55, lon=172.72, url="https://earthquake.usgs.gov/x", country="NZ")
    out = dedupe.dedupe([usgs_ev] + gn)
    assert len(out) == 1
    names = {s["name"] for s in out[0]["sources"]}
    assert names == {"USGS", "GeoNet"} and out[0]["source"] == "USGS"


def _press(id_, title, lat, lon, date, cat="earthquake"):
    return usgs.make_event(id=id_, source="Press", category=cat, severity=2, title=title, date=date, lat=lat, lon=lon,
                           url=f"https://example.id/{id_}", precision="city", country=None)


def test_presse_rattachee_aux_reseaux_nationaux(monkeypatch, countries):
    """Un séisme modéré (M 3,6) que ni l'USGS ni l'EMSC ne publient : sans BMKG, l'article chiffré était marqué
    « non confirmé par les capteurs » ; avec BMKG, il est rattaché à la fiche officielle. Idem pour un volcan de GeoNet."""
    monkeypatch.setattr(bmkg.http, "get_json", lambda url, **_: BMKG)      # bmkg.http et geonet.http : même module
    official = bmkg.fetch({}, _ctx(countries))
    monkeypatch.setattr(geonet.http, "get_json", _fake_geonet([], quakes={"features": []}))
    official += geonet.fetch({}, _ctx(countries))
    art = _press("p1", "Gempa magnitudo 3,6 guncang Garut, warga panik", -7.22, 107.9, "2026-12-09T04:00:00+00:00")
    seul = corroborate.sensor_check([dict(art)])
    assert seul[0].get("unconfirmed") == "capteurs"                    # sans le réseau indonésien
    volc = _press("p2", "Whakaari eruption: ash plume reported", -37.6, 177.0, "2026-12-09T13:00:00+00:00", "volcano")
    out = corroborate.sensor_check(official + [art, volc])
    assert {e["id"] for e in out} == {e["id"] for e in official}       # les deux articles sont absorbés
    garut = next(e for e in out if e["id"] == "bmkg-20261209030211")
    wi = next(e for e in out if e["id"] == "geonet-val-whiteisland-3")
    assert garut["press_reports"] == 1 and "multi-source" in garut["tags"] and "p1" in garut["merged"]
    assert wi["press_reports"] == 1 and "p2" in wi["merged"]
