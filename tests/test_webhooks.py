"""Teams, Slack, webhook (v0.83) : adresses contrôlées, formats, alertes une seule fois et sans rattrapage, synthèse, pannes,
rien de secret dans le journal ni dans la mémoire du robot, droits de la table et page « Mon compte »."""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote

import pytest
import requests

from veille import brief_mail as bm
from veille import webhooks as wh

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 15, 14, 0, tzinfo=timezone.utc)       # mardi 15 h à Paris : pas l'heure de la synthèse
MORNING = datetime(2026, 12, 15, 5, 40, tzinfo=timezone.utc)
STEP = timedelta(minutes=30)
SLACK = "https://hooks.slack.com/services/T0/B0/secretslack"
TEAMS = "https://default1.environment.api.powerplatform.com:443/powerautomate/x/triggers/manual/paths/invoke?sig=secretteams"
FREE = "https://exemple.fr/hook?k=secretlibre"
SITE = {"name": "Siège <Paris>", "lat": 48.86, "lon": 2.35, "radius_km": 20, "country": "FR"}


def ev(i, at=NOW, **kw):
    iso = at.isoformat()
    return {"id": f"e{i}", "title": f"Event {i}", "title_fr": f"Fait {i}", "category": "unrest", "severity": 3, "date": iso,
            "first_seen": iso, "country": "FR", "place": "Paris", "lat": 48.87, "lon": 2.36, "confidence": "high", "tags": [], **kw}


def hook(uid="u1", kind="generic", url=FREE, alerts=True, brief="off", sites=(SITE,), **prefs):
    return {"user_id": uid, "kind": kind, "url": url, "alerts": alerts, "brief": brief,
            "profiles": {"id": uid, "prefs": {"watch": ["ML"], **prefs}, "sites": list(sites), "corridors": []}}


def dns(ip="93.184.216.34"):
    return lambda host, port, **kw: [(2, 1, 6, "", (ip, port))]


class Db:
    def __init__(self, *rows):
        self.rows, self.paths, self.patches = list(rows), [], []

    def get(self, path):
        self.paths.append(path)
        return self.rows

    def patch(self, path, body):
        self.patches.append((path, body))


class Net:
    """Faux service : garde les messages, répond `code` ou lève `exc`."""
    def __init__(self):
        self.sent, self.code, self.exc, self.calls, self.opts = [], 200, None, 0, {}

    def __call__(self, url, json=None, **kw):
        self.calls, self.opts = self.calls + 1, kw
        if self.exc:
            raise self.exc
        if 200 <= self.code < 300:
            self.sent.append((url, json))
        r = requests.Response()
        r.status_code, r.raw = self.code, None
        r.close = lambda: None
        return r

    def types(self):
        return [m["type"] for _, m in self.sent]


def go(net, db, events=(), now=NOW, store=None, logs=None):
    log = (logs if logs is not None else []).append
    return wh.run(list(events), {"ML": {"level": 3}}, {"state": {}} if store is None else store, {}, log, now, base=db, post=net,
                  resolve=dns())


def linked(db, now=NOW - STEP):
    """Canal déjà relié : message de confirmation passé."""
    store, net = {"state": {}}, Net()
    go(net, db, now=now, store=store)
    net.sent.clear()
    return store, net


# ------------------------------------------------------------------ adresse
@pytest.mark.parametrize("kind,url,want", [
    ("slack", SLACK, None), ("teams", TEAMS, None), ("teams", "https://prod-1.westeurope.logic.azure.com:443/workflows/a", None),
    ("generic", FREE, None), ("slack", "https://hooks.slack.com.evil.com/a", "host"), ("slack", "https://evil.com/hooks.slack.com", "host"),
    ("teams", "https://client.webhook.office.com/webhookb2/a", "host"), ("teams", "https://evilapi.powerplatform.com/", "host"),
    ("slack", "http://hooks.slack.com/a", "url"), ("slack", "https://evil.com\\@hooks.slack.com/a", "url"),
    ("slack", "https://hooks.slack.com@evil.com/a", "url"), ("generic", "https://exemple.fr:8443/a", "url"),
    ("generic", "https://localhost/a", "url"), ("generic", "https://[::1]/a", "url"), ("autre", FREE, "url"), ("generic", None, "url")])
def test_adresses(kind, url, want):
    assert wh.check_url(kind, url, dns()) == want


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.5", "192.168.1.1", "169.254.169.254", "::1", "fd00::1", "::ffff:10.0.0.1",
                                "100.64.0.1", "224.0.0.1", "0.0.0.0"])
def test_jamais_un_reseau_interne(ip):
    assert wh.check_url("generic", FREE, dns(ip)) == "private"
    net = Net()
    assert wh.send("generic", FREE, wh.hello({}, "fr"), net, dns(ip)) == "private" and net.calls == 0


def test_une_seule_adresse_interne_suffit_a_refuser():
    both = lambda h, p, **kw: dns()(h, p) + dns("10.0.0.1")(h, p)     # noqa: E731
    assert not wh.public_host("exemple.fr", both)

    def unknown(*a, **kw):
        raise OSError("nom inconnu")
    assert not wh.public_host("exemple.fr", unknown)


# ------------------------------------------------------------------ formats
def test_slack_echappe_et_ne_mentionne_personne():
    msg = wh.alert([(ev(1, title_fr="<!channel> A & B | <b>x</b>"), (1.2, "Siège <Paris>"))], "fr")
    text = wh.payload("slack", msg)["text"]
    assert "<!channel>" not in text and "&lt;!channel&gt; A &amp; B ¦" in text and "Siège &lt;Paris&gt;" in text
    assert "<https://angor.fr/incident.html?e=e1|" in text and "compte.html#webhook>" in text


def test_teams_carte_adaptative_et_markdown_neutralise():
    msg = wh.alert([(ev(1, title_fr="[clic](https://evil.com) *x*"), (1.2, "Siège"))], "fr")
    body = wh.payload("teams", msg)
    card = body["attachments"][0]["content"]
    assert body["type"] == "message" and body["attachments"][0]["contentType"] == "application/vnd.microsoft.card.adaptive"
    assert card["type"] == "AdaptiveCard" and card["actions"][0]["url"] == "https://angor.fr/incident.html?e=e1"
    texts = [b["text"] for b in card["body"]]
    assert "[\\[clic\\](https://evil.com) \\*x\\*](https://angor.fr/incident.html?e=e1)" in texts


def test_messages_sous_la_limite_de_teams():
    hits = [(ev(i, title_fr="é" * 400, place="p" * 60), (3, "S" * 80)) for i in range(40)]
    b = {"near": hits, "serious": [e for e, _ in hits], "changes": [("ML", 4, [("up", "Niveau 3 → 4")])] * 40, "sites": 1,
         "countries": 1, "compared": True}
    for msg in (wh.alert(hits, "fr"), wh.briefing(b, "daily", "fr", NOW)):
        assert len(json.dumps(wh.payload("teams", msg)).encode()) < 28_000
        assert "+ 35 autre(s)" in msg["sections"][0]["more"]


def test_webhook_libre_documente_et_en_anglais():
    db = Db(hook(lang="en"))
    store, net = linked(db)
    go(net, db, [ev(1)], store=store)
    m = net.sent[0][1]
    item = m["sections"][0]["items"][0]
    assert (m["source"], m["version"], m["type"], m["lang"]) == ("angor-intelligence", 1, "alert", "en")
    assert item["title"] == "Event 1" and item["site"] == "Siège <Paris>" and "km from" in item["detail"]
    doc = (ROOT / "doc" / "DONNEES.md").read_text(encoding="utf-8")
    assert all(f"`{k}`" in doc for k in ("sections[]", "site", "distance_km"))


# ------------------------------------------------------------------ alertes
def test_confirmation_sans_rattrapage_puis_une_seule_alerte():
    db, net, store = Db(hook()), Net(), {"state": {}}
    old = ev(0, NOW - timedelta(hours=2))
    go(net, db, [old], store=store)
    assert net.types() == ["test"] and "alertes près des sites" in net.sent[0][1]["text"]
    for k in (1, 2):
        go(net, db, [old, ev(1, NOW + STEP)], NOW + k * STEP, store)
    assert net.types() == ["test", "alert"]
    assert [i["id"] for i in net.sent[1][1]["sections"][0]["items"]] == ["e1"]
    assert db.patches[-1] == ("webhooks?user_id=eq.u1", {"last_error": None, "last_ok_at": "2026-12-15T14:30:00Z"})


def test_seulement_les_faits_graves_fiables_et_proches():
    db = Db(hook())
    store, net = linked(db)
    auto = {"tags": ["auto-detected"], "admiralty": "E4", "confidence": "medium"}
    go(net, db, [ev(1, severity=2), ev(2, lat=45.0), ev(3, verified={"status": "false"}), ev(4, **auto), ev(5, confidence="low"),
                 ev(6, date=(NOW - timedelta(days=2)).isoformat()), ev(7, lat=None)], store=store)
    assert not net.sent
    go(net, db, [ev(8), ev(9, severity=4)], store=store)
    m = net.sent[0][1]
    assert m["title"] == "2 alertes près de vos sites" and [i["id"] for i in m["sections"][0]["items"]] == ["e9", "e8"]


def test_gravite_critique_seulement_et_alertes_coupees():
    for h in (hook(alert_min_severity=4), hook(alerts=False), hook(sites=())):
        store, net = linked(Db(h))
        go(net, Db(h), [ev(1)], store=store)
        assert not net.sent


def test_nouvelle_adresse_confirmee_et_canal_retire_oublie():
    store, net = linked(Db(hook()))
    go(net, Db(hook(url=FREE + "2")), [ev(1, NOW - timedelta(minutes=5))], store=store)
    assert net.types() == ["test"]
    go(net, Db(), store=store)
    assert store["state"]["webhooks"] == {}


# ------------------------------------------------------------------ synthèse
def test_synthese_une_fois_le_matin_rien_les_jours_calmes():
    db = Db(hook(alerts=False, brief="daily"))
    store, net = linked(db, MORNING - timedelta(hours=8))
    go(net, db, [ev(1, MORNING - timedelta(hours=5))], MORNING, store)
    go(net, db, [ev(1, MORNING - timedelta(hours=5))], MORNING + STEP, store)
    assert net.types() == ["brief"]
    m = net.sent[0][1]
    assert m["text"].startswith("1 près de vos sites") and m["sections"][0]["items"][0]["title"] == "Fait 1" and len(m["sections"]) == 1
    go(net, db, [], MORNING + timedelta(days=1), store)
    assert len(net.sent) == 1


def test_synthese_du_lundi_part_toujours():
    monday = MORNING - timedelta(days=1)
    db = Db(hook(alerts=False, brief="weekly"))
    store, net = linked(db, monday - timedelta(hours=8))
    go(net, db, [], monday, store)
    assert net.types() == ["brief"] and net.sent[0][1]["text"] == bm.TXT["fr"]["calm"]


# ------------------------------------------------------------------ pannes, vie privée
def test_panne_reessayee_sans_perte_ni_redirection():
    db = Db(hook())
    store, net = linked(db)
    for net.code, net.exc, want in ((500, None, "500"), (302, None, "302"), (200, requests.ReadTimeout(FREE), "timeout"),
                                    (200, requests.ConnectionError(FREE), "network")):
        assert go(net, db, [ev(1)], store=store)["failed"] == 1
        assert db.patches[-1][1] == {"last_error": want}
    assert net.opts["allow_redirects"] is False
    net.exc = None
    go(net, db, [ev(1)], NOW + STEP, store)
    assert net.types() == ["alert"] and next(iter(store["state"]["webhooks"].values()))["fails"] == 0


def test_pause_apres_cinq_echecs_un_essai_par_jour():
    db, net, store = Db(hook()), Net(), {"state": {}}
    net.code = 404
    for k in range(10):
        out = go(net, db, now=NOW + k * STEP, store=store)
    assert net.calls == wh.MAX_FAILS and out["paused"] == 1
    net.code = 200
    go(net, db, now=NOW + timedelta(days=2), store=store)
    assert net.types() == ["test"]


def test_un_compte_en_erreur_ne_bloque_pas_les_autres():
    broken = hook("u0")
    broken["profiles"]["prefs"] = "abc"
    net = Net()
    out = go(net, Db(broken, hook("u1")))
    assert (out["sent"], out["failed"]) == (1, 1)


def test_rien_de_secret_au_journal_ni_en_memoire():
    db, logs = Db(hook(), hook("u2", "slack", SLACK)), []
    store, net = linked(db)
    go(net, db, [ev(1)], store=store, logs=logs)
    net.exc = requests.ConnectionError(f"échec vers {FREE}")
    go(net, db, [ev(2)], store=store, logs=logs)
    blob = json.dumps(store, ensure_ascii=False) + " ".join(logs) + json.dumps([b for _, b in db.patches])
    assert logs and not re.search(r"secret|https?:|Siège|\"u1\"|\"e1\"", blob)


def test_lecture_des_seuls_comptes_valides_sans_donnee_inutile():
    db = Db()
    go(Net(), db)
    path = unquote(db.paths[0])
    assert "profiles.status=eq.approved" in path and not re.search(r"email|full_name|phone|location|\*", path)


def test_table_absente_ou_robot_hors_ligne(monkeypatch):
    class Missing(Db):
        def __init__(self, code):
            self.code = code

        def get(self, path):
            r = requests.Response()
            r.status_code = self.code
            raise requests.HTTPError(response=r)
    logs = []
    assert go(Net(), Missing(404), logs=logs) is None and not logs
    assert go(Net(), Missing(500), logs=logs) is None and len(logs) == 1
    monkeypatch.setattr(wh, "Base", lambda *a: pytest.fail("aucun appel attendu"))
    monkeypatch.delenv("VS_PUBLIC", raising=False)
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "cle")
    assert wh.run([], {}, {"state": {}}, {"accounts": {"supabase_url": "https://x.supabase.co"}}, print, NOW) is None


# ------------------------------------------------------------------ table et page
def test_droits_de_la_table_adresse_jamais_relue():
    sql = (ROOT / "supabase" / "webhooks.sql").read_text(encoding="utf-8")
    grant = re.search(r"grant select \(([^)]*)\) on public\.webhooks to authenticated", sql)[1]
    assert "url" not in [c.strip() for c in grant.split(",")]
    assert "enable row level security" in sql and "revoke all on public.webhooks from anon, authenticated" in sql
    assert "is_admin" not in sql and sql.count("private.is_approved()") == 2


def test_page_mon_compte_et_branchement():
    js = (ROOT / "docs" / "compte.js").read_text(encoding="utf-8")
    assert 'id="webhook"' in js and "select=kind,host,alerts,brief,last_ok_at,last_error" in js
    src = (ROOT / "collecte.py").read_text(encoding="utf-8")
    assert src.index("brief_mail.run(events") < src.index("webhooks.run(events")     # instantané des niveaux gardé avant
