"""Couverture pilotée (v0.88, P0 n° 16) : pays mal couverts classés par manque × enjeu, publiés sans rien de nominatif,
lus par les séances autonomes."""
from datetime import datetime, timedelta, timezone

from veille import couverture as cv
from veille import vault

NOW = datetime(2026, 12, 16, 12, tzinfo=timezone.utc)


def ev(iso, n, cat="unrest", days=3, **kw):
    return [{"country": iso, "category": cat, "date": (NOW - timedelta(days=days)).isoformat(), "tags": [], **kw} for _ in range(n)]


def test_classement_manque_fois_enjeu():
    base = {"ML": 40, "BF": 40, "FR": 100, "XX": 10}
    events = ev("ML", 4) + ev("BF", 4) + ev("FR", 90) + ev("ML", 50, cat="flood") + ev("BF", 30, days=40) + ev("BF", 20, tags=["history"])
    rows = cv.compute(events, base, {"ML": {"level": 4}, "BF": {"level": 4}}, {"BF"}, NOW, {"ML": 3}, {"BF": 1})
    assert [r["iso"] for r in rows] == ["BF", "ML"]          # FR bien couvert ; XX sous le seuil ; BF suivi : d'abord
    bf, ml = rows
    assert bf["live"] == 4 and bf["ratio"] == 0.1 and bf["rank"] == 1 and ml["outlets"] == 3 and bf["sources"] == 1
    assert "followed" not in bf and "suivi" not in bf           # jamais publié


def test_baseline_et_fichiers_de_configuration(tmp_path):
    p = tmp_path / "index.js"
    p.write_text('window.VS_HIST_INDEX = {"baseline_month": {"ML": 41.5}};', encoding="utf-8")
    assert cv.baseline(p) == {"ML": 41.5} and cv.baseline(tmp_path / "absent.js") == {}
    med, src = cv.outlets_by_country()
    assert med.get("FR", 0) > 0 and isinstance(src, dict)


def test_pays_suivis_par_les_comptes_sans_cle_rien():
    class Db:
        def get(self, path):
            assert "status=eq.approved" in path and "email" not in path
            return [{"prefs": {"watch": ["ml"]}, "sites": [{"name": "x", "lat": 12.6, "lon": -8.0, "country": "ML"}]},
                    {"prefs": {"watch": ["KE"]}, "sites": []}]
    assert cv.followed_all({}, base=Db()) == {"ML", "KE"}
    assert cv.followed_all({}) == set()                          # robot hors ligne : aucun compte lu


def test_publication_publique_et_jamais_bloquante(monkeypatch):
    assert "couverture.js" in vault.PUBLIC
    seen = {}
    monkeypatch.setattr(cv.publish, "write_js", lambda n, v, d: seen.update(n=n, v=v, d=d))
    monkeypatch.setattr(cv, "baseline", lambda: {"ML": 40})
    rows = cv.run(ev("ML", 2), {}, {}, NOW, lambda m: None)
    assert seen["n"] == "couverture.js" and seen["v"] == "VS_COUV" and rows[0]["iso"] == "ML"
    monkeypatch.setattr(cv, "baseline", lambda: 1 / 0)
    logs = []
    assert cv.run([], {}, {}, NOW, logs.append) == [] and "sautée" in logs[0]


def test_outil_de_seance(tmp_path, capsys):
    from tools import couverture as tool
    f = tmp_path / "couverture.js"
    f.write_text('window.VS_COUV = {"generated": "2026-12-16T12:00", "rows": [{"rank": 1, "iso": "ML", "live": 4, "base": 40, '
                 '"ratio": 0.1, "level": 4, "outlets": 3, "sources": 0, "priority": 1.0}]};', encoding="utf-8")
    assert tool.main([str(f), "--top", "3"]) == 0
    out = capsys.readouterr().out
    assert "ML" in out and "10 %" in out and "robots=True" in out
    assert tool.main([str(tmp_path / "absent.js")]) == 1
