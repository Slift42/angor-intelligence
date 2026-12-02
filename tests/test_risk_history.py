"""Instantanés des niveaux pays (veille/risk_history.py, carte des risques n° 90) : un par jour, élagage, sélection
publiée pour la comparaison, jamais bloquant."""
from datetime import datetime, timedelta, timezone

from veille import risk_history, vault

NOW = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)


def _risk(level):
    return {"ML": {"level": level, "components": {"advisories": 0.9, "security": 0.8, "hazards": 0.1}},
            "FR": {"level": 2, "components": {"advisories": None, "security": 0.2, "hazards": 0.05}}}


def test_instantane_et_selection(tmp_path, monkeypatch):
    monkeypatch.setattr(risk_history.publish, "OUT_DIR", tmp_path)
    store = {}
    for days in range(420, -1, -1):
        risk_history.update(store, _risk(4 if days > 30 else 5), NOW - timedelta(days=days), lambda m: None)
    snaps = store["risk_snapshots"]
    assert NOW.date().isoformat() in snaps and snaps[NOW.date().isoformat()]["ML"] == [5, 0.9, 0.8, 0.1]
    assert snaps["2026-12-02"]["FR"][1] is None
    old = [d for d in snaps if (NOW.date() - datetime.fromisoformat(d).date()).days > risk_history.KEEP_DAILY]
    assert old and all(datetime.fromisoformat(d).weekday() == 0 for d in old) and len(snaps) < 110
    page = (tmp_path / "risk_history.js").read_text(encoding="utf-8")
    assert page.startswith("window.VS_RISK_HISTORY = ") and '"fields":["level","advisories","security","hazards"]' in page
    assert 3 <= page.count('"date"') <= 6


def test_jamais_bloquant_et_reserve():
    logs = []
    assert risk_history.update(None, _risk(3), NOW, logs.append) is None and logs
    assert "risk_history.js" not in vault.PUBLIC
