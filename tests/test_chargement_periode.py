"""Chargement par période et contexte du lieu (v0.48)."""
import json
from pathlib import Path

from veille import place_context, publish

GEN = "2026-12-05T12:00:00+00:00"


def ev(i, date, lat=48.85, lon=2.35, cat="crime", precision="city", country="FR"):
    return {"id": f"e{i}", "date": date, "lat": lat, "lon": lon, "category": cat, "precision": precision,
            "country": country, "severity": 2, "title": f"t{i}"}


def test_separation_recents_et_anciens():
    events = [ev(1, "2026-12-04T10:00:00+00:00"), ev(2, "2026-11-28T11:00:00+00:00"),
              ev(3, "2026-11-20T10:00:00+00:00", cat="unrest"), ev(4, "2026-11-15T10:00:00+00:00", cat="weather")]
    recent, older, meta = publish.split_events(events, GEN)
    assert [e["id"] for e in recent] == ["e1", "e2"]   # 8 jours : le 28/11 à 11 h est dedans
    assert [e["id"] for e in older] == ["e3", "e4"]
    assert meta["count"] == 2 and meta["until"].startswith("2026-11-27T12:00")
    assert meta["sec_by_country"] == {"FR": 1}     # seules les catégories sûreté comptent pour la couverture


def test_contexte_du_lieu():
    events = [ev(1, "2026-12-04T10:00:00+00:00"),
              ev(2, "2026-12-01T10:00:00+00:00", lat=48.9, lon=2.4, cat="unrest"),   # ~7 km, avant : compté
              ev(3, "2026-11-25T10:00:00+00:00"),                                    # même lieu, avant : compté
              ev(4, "2026-12-05T10:00:00+00:00"),                                    # après : pas un antécédent
              ev(5, "2026-10-20T10:00:00+00:00"),                                    # plus de 30 jours avant
              ev(6, "2026-12-02T10:00:00+00:00", lat=45.76, lon=4.84),               # Lyon : trop loin
              ev(7, "2026-12-03T10:00:00+00:00", precision="region")]                # centre de région : exclu
    ctx = place_context.compute(events)
    assert ctx["e1"] == {"n": 2, "c": {"unrest": 1, "crime": 1}, "ids": ["e2", "e3"]}
    assert "e7" not in ctx and "e6" not in ctx
    assert ctx["e4"]["n"] == 3 and ctx["e4"]["ids"] == ["e1", "e2", "e3"]


def test_fichiers_publies(tmp_path, monkeypatch):
    monkeypatch.setattr(publish, "OUT_DIR", tmp_path)
    payload = {"generated": GEN, "events": [ev(1, "2026-12-04T10:00:00+00:00"), ev(2, "2026-11-20T10:00:00+00:00")]}
    out = publish.write_outputs(payload)
    assert out == {"recent": 1, "older": 1, "place_context": 1}

    def read(name, var):
        text = (tmp_path / name).read_text(encoding="utf-8")
        return json.loads(text.split(f"window.{var} = ", 1)[1].rstrip().rstrip(";"))
    data = read("data.js", "VS_DATA")
    assert [e["id"] for e in data["events"]] == ["e1"] and data["older"]["count"] == 1
    assert data["events"][0]["ctx"]["ids"] == ["e2"]
    assert [e["id"] for e in read("data_older.js", "VS_DATA_OLDER")] == ["e2"]
    assert "ctx" not in payload["events"][0]      # la mémoire du robot n'est pas modifiée
    geo = json.loads((tmp_path / "events.geojson").read_text(encoding="utf-8"))
    assert len(geo["features"]) == 2


def test_pages_et_carte():
    app = Path("docs/app.js").read_text(encoding="utf-8")
    assert "if (olderPending() && a < OLDER_UNTIL) return ensureOlder(() => ensureArchives(done));" in app
    for fn in ("openCountry", "openCrisis"):
        assert f"if (olderPending()) return ensureOlder(() => {fn}(" in app
    assert "await ensureOlderP();" in app and "placeContext(e)" in app
    assert "OLDER.sec_by_country" in app
    vault = Path("docs/vault.js").read_text(encoding="utf-8")
    assert "function go() { mergeOlder();" in vault
    for page in ("brief", "carte-risques", "coordination", "rapport-sites", "report"):
        assert 'data-need="data.js data_older.js' in Path(f"docs/{page}.html").read_text(encoding="utf-8")
    assert 'data-need="data.js"' in Path("docs/index.html").read_text(encoding="utf-8")
    assert "docs/data/data_older.js" in Path(".gitignore").read_text(encoding="utf-8")
