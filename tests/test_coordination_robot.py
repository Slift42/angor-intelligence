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


@pytest.fixture(autouse=True)
def _sans_chaines_locales(monkeypatch, tmp_path):
    """Ne jamais lire le data/chains.json d'une collecte locale : chaque test fournit le sien."""
    monkeypatch.setattr(coordination, "CHAINS", tmp_path / "absent.json")
    monkeypatch.setattr("veille.notify.TELEGRAM_ON", True)   # v0.201 : envois en veille par défaut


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
    assert out == {"orgs": 0, "alerts": 0, "created": 0, "notified": 0, "emails": 0, "bilans": 0, "event_alerts": 0, "event_emails": 0} and not db.posted


def test_base_absente_ne_bloque_pas_la_collecte():
    class Down(FakeBase):
        def get(self, path):
            raise ConnectionError("injoignable")
    logs = []
    assert coordination.run(PAYLOAD, [], {}, logs.append, now=NOW, base=Down()) is None and logs


def test_sans_cle_de_service_inactif(monkeypatch):
    monkeypatch.delenv("SUPABASE_SERVICE_KEY", raising=False)
    assert coordination.run(PAYLOAD, [], {"accounts": {"supabase_url": "https://x.supabase.co"}}, lambda *_: None, now=NOW) is None


def _chains_file(tmp_path, generated):
    exp = {"op": "OU", "label": "x", "degre": 0.9, "criteres": [
        {"var": "rafales", "label": "Rafales maximales sur 3 h (70 → 100 km/h)", "valeur": 97, "degre": 0.9}]}
    iso = lambda d: d.isoformat()  # noqa: E731
    res = {"code": "TEMPETE_HAB", "nom": {"fr": "Tempête, vent violent → habitation"}, "pays": "FR", "level": "prealerte",
           "score": 0.9, "exposition": {"points": 300, "surveiller": 3, "prealerte": 2, "alerte": 0, "departements": ["33"],
                                        "population": 300000},
           "impacts": [{"secteur": "habitation", "plateau": "HAB", "hausse": 60, "hausse_estimee": 54,
                        "debut": iso(NOW + timedelta(hours=8)), "fin": iso(NOW + timedelta(hours=80))}],
           "points": [{"nom": nom, "dep": "33", "level": "prealerte", "score": 0.9, "pic": iso(NOW + timedelta(hours=10)),
                       "debut": iso(NOW + timedelta(hours=6)), "fin": iso(NOW + timedelta(hours=14)), "explication": exp}
                      for nom in ("Bordeaux", "Arcachon")]}
    path = tmp_path / "chains.json"
    path.write_text(json.dumps({"generated": generated.isoformat(), "points": 300, "results": [res]}), encoding="utf-8")
    return path


def test_chaine_composee_un_seul_signal_par_scenario(monkeypatch, tmp_path):
    """Chaînes de risque, étape 2 : la chaîne TEMPETE_HAB en pré-alerte et le faisceau type TEMPETE (vigilance + presse)
    décrivent la même tempête : un seul signal, celui du faisceau composé, avec le pourquoi critère par critère et la
    hausse de la chaîne ; le message Telegram dit pourquoi et où (communes, jamais de personne)."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:ABCdefGHIjklMNOpqrSTUvwxYZ")
    db, tg, logs = FakeBase(), FakeSession(), []
    out = coordination.run(PAYLOAD, [], {}, logs.append, now=NOW, base=db, session=tg,
                           chains_path=_chains_file(tmp_path, NOW - timedelta(hours=1)))
    assert out["alerts"] == 2 and out["created"] == 1 and out["notified"] == 1
    path, body = db.posted[0]
    assert body["source"] == "Anticipation · TEMPETE_HAB" and body["family"] == "Demande · tempête"
    ev = body["evidence"]
    assert ev["chain"]["code"] == "TEMPETE_HAB" and ev["chain"]["level"] == "prealerte"
    assert ev["chain"]["why"][0].startswith("Bordeaux (33) : Rafales maximales sur 3 h")
    assert ev["impacts"][0]["desk"] == "HAB" and ev["impacts"][0]["uplift"] == 54 and ev["impacts"][0]["from_chain"] is True
    text = tg.sent[0][1]["text"]
    assert "Points les plus touchés :" in text and "Bordeaux (33)" in text and "Une pré-alerte « Tempête » est en cours" in text
    # collecte suivante : rien de plus (ni la chaîne ni le faisceau type de la même famille)
    out2 = coordination.run(PAYLOAD, [], {}, logs.append, now=NOW + timedelta(minutes=30), base=db, session=tg,
                            chains_path=_chains_file(tmp_path, NOW))
    assert out2["created"] == 0 and len(tg.sent) == 1


def test_chaines_perimees_ou_absentes_ignorees(tmp_path):
    db = FakeBase()
    out = coordination.run(PAYLOAD, [], {}, lambda *_: None, now=NOW, base=db,
                           chains_path=_chains_file(tmp_path, NOW - timedelta(hours=13)))
    assert out["created"] == 1 and db.posted[0][1]["source"] == "Anticipation · TEMPETE"   # faisceau type seul
    (tmp_path / "chains.json").write_text("pas du json", encoding="utf-8")
    db2 = FakeBase()
    assert coordination.run(PAYLOAD, [], {}, lambda *_: None, now=NOW, base=db2,
                            chains_path=tmp_path / "chains.json")["created"] == 1
