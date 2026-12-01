"""Anticipation automatique par le robot de collecte (veille/coordination.py), v0.33 : vrai moteur (node), base et
Telegram simulés. Vérifie : organisations volontaires seulement, un signal par faisceau et par horizon, message sans
donnée personnelle, collecte jamais bloquée."""
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import coordination

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 1, 21, 0, tzinfo=timezone.utc)
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="node absent")


def _defaults():
    out = subprocess.run([NODE, "-e", "process.stdout.write(JSON.stringify(require(process.argv[1]).DEFAULT_PATTERNS))",
                          str(ROOT / "docs" / "coordination-anticipation.js")], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


class FakeBase:
    def __init__(self, auto=True):
        iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        self.orgs = [{"id": "o1", "name": "Centre pilote", "settings": {"auto_anticipation": auto, "watch_countries": ["FR"],
                                                                        "telegram_chat_id": "-100123"}},
                     {"id": "o2", "name": "Autre centre", "settings": {}}]
        self.patterns = [dict(p, id=p["code"], org_id="o1", active=True) for p in _defaults()]
        self.desks = [{"id": "d1", "code": "HAB", "name": "Habitation", "active": True, "base_capacity": 60, "thresholds": {}}]
        t, self.kpi = NOW - timedelta(days=7), []
        while t <= NOW:
            self.kpi.append({"desk_id": "d1", "at": iso(t), "incoming": 40})
            t += timedelta(minutes=30)
        self.signals, self.posted, self.calls = [], [], []

    def get(self, path):
        self.calls.append(path)
        if path.startswith("ops_orgs"):
            return self.orgs
        if path.startswith("ops_patterns"):
            return self.patterns if "org_id=eq.o1" in path else []
        if path.startswith("ops_desks"):
            return self.desks
        if path.startswith("ops_signals"):
            return self.signals
        if path.startswith("ops_kpi_points"):
            return self.kpi
        return []

    def post(self, path, body):
        if path == "rpc/ops_learned_impacts":
            return []
        self.posted.append((path, body))
        self.signals.append(dict(body, id=f"s{len(self.signals)}", created_at=NOW.isoformat()))
        return [body]


PAYLOAD = {"events": [{"id": "m1", "source": "Meteoalarm", "title": "Vigilance orange vent violent – Gironde", "category": "storm",
                       "severity": 3, "date": (NOW + timedelta(hours=8)).isoformat(), "country": "FR"}],
           "news": [{"id": "n1", "source": "Sud Ouest", "title": "Tempête : des rafales attendues demain", "category": "storm",
                     "severity": 2, "date": (NOW - timedelta(hours=2)).isoformat(), "country": "FR",
                     "summary_en": "x", "url": "https://exemple.fr/article"}]}


class FakeSession:
    def __init__(self):
        self.sent = []

    def post(self, url, json=None, timeout=None):
        self.sent.append((url, json))

        class R:
            def raise_for_status(self):
                return None
        return R()


def test_pre_alerte_cree_un_signal_et_previent_une_fois(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:ABCdefGHIjklMNOpqrSTUvwxYZ")
    db, tg, logs = FakeBase(), FakeSession(), []
    out = coordination.run(PAYLOAD, [], {}, logs.append, now=NOW, base=db, session=tg)
    assert out["orgs"] == 1 and out["created"] == 1 and out["notified"] == 1
    path, body = db.posted[0]
    assert path == "ops_signals" and body["source"] == "Anticipation · TEMPETE" and body["nature"] == "prevision"
    assert body["status"] == "watch" and body["evidence"]["auto"] is True and body["family"] == "Demande · tempête"
    assert not any("o2" in c for c in db.calls if c.startswith("ops_patterns"))      # organisation non volontaire : rien lu
    url, msg = tg.sent[0]
    assert msg["chat_id"] == "-100123" and "Pré-alerte" in msg["text"] and "coordination.html#antic" in msg["text"]
    assert "@" not in msg["text"] and "exemple.fr" not in msg["text"]                 # ni e-mail ni lien d'article
    assert not any("ABCdef" in m for m in logs)
    # collecte suivante : même pré-alerte, signal déjà créé → rien de plus
    out2 = coordination.run(PAYLOAD, [], {}, logs.append, now=NOW + timedelta(minutes=30), base=db, session=tg)
    assert out2["alerts"] == 1 and out2["created"] == 0 and len(tg.sent) == 1


def test_sans_organisation_volontaire_rien_ne_se_passe():
    db = FakeBase(auto=False)
    out = coordination.run(PAYLOAD, [], {}, lambda *_: None, now=NOW, base=db)
    assert out == {"orgs": 0, "alerts": 0, "created": 0, "notified": 0} and not db.posted


def test_base_absente_ne_bloque_pas_la_collecte():
    class Down(FakeBase):
        def get(self, path):
            raise ConnectionError("injoignable")
    logs = []
    assert coordination.run(PAYLOAD, [], {}, logs.append, now=NOW, base=Down()) is None and logs


def test_sans_cle_de_service_inactif(monkeypatch):
    monkeypatch.delenv("SUPABASE_SERVICE_KEY", raising=False)
    assert coordination.run(PAYLOAD, [], {"accounts": {"supabase_url": "https://x.supabase.co"}}, lambda *_: None, now=NOW) is None
