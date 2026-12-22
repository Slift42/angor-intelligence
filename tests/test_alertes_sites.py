"""Alertes près des sites par compte (v0.100, plan P0 n° 9) : gravité, familles et réglages du point d'intérêt, un seul envoi par
événement, regroupement, pannes, rien de nominatif en mémoire ni au journal ; mêmes règles pour les webhooks."""
import json
import smtplib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import alertes_sites as al
from veille import webhooks
from veille.model import GROUPS

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 17, 14, tzinfo=timezone.utc)
STEP = timedelta(minutes=30)
SITE = {"name": "Siège <Paris>", "lat": 48.86, "lon": 2.35, "radius_km": 20, "country": "FR"}


def ev(i, at=NOW + STEP, **kw):
    iso = at.isoformat()
    return {"id": f"e{i}", "title": f"Event {i}", "title_fr": f"Fait <{i}>", "category": "unrest", "severity": 3, "date": iso,
            "first_seen": iso, "country": "FR", "place": "Paris", "lat": 48.87, "lon": 2.36, "confidence": "high", "tags": [], **kw}


def profile(pid="u1", sites=(SITE,), corridors=(), **prefs):
    return {"id": pid, "email": f"{pid}@client.fr", "prefs": {"site_alerts": "email", "lang": "fr", **prefs},
            "sites": list(sites), "corridors": list(corridors)}


class Smtp:
    sent, exc, refuse = [], None, None

    def __init__(self, host, port, timeout=None):
        pass

    def starttls(self):
        pass

    def send_message(self, m):
        if Smtp.refuse and m["To"] == Smtp.refuse:
            raise smtplib.SMTPRecipientsRefused({m["To"]: (550, b"no")})
        if Smtp.exc:
            raise Smtp.exc
        Smtp.sent.append(m)

    def quit(self):
        pass


class Db:
    def __init__(self, *rows):
        self.rows, self.paths = list(rows), []

    def get(self, path):
        self.paths.append(path)
        return self.rows


@pytest.fixture(autouse=True)
def mail(monkeypatch):
    Smtp.sent, Smtp.exc, Smtp.refuse = [], None, None
    monkeypatch.setattr(al, "secret", {"SMTP_HOST": "smtp.test", "SMTP_FROM": "veille@angor.fr"}.get)


def go(store, db, events=(), n=1, logs=None):
    return al.run(list(events), store, {}, (logs if logs is not None else []).append, NOW + n * STEP, base=db, smtp=Smtp)


def started(db):
    store = {}
    go(store, db, n=0)
    return store


def ids(prof, *events):
    return [e["id"] for e, _ in al.select(prof, events, NOW, lambda i: False, NOW + STEP)]


def test_reglages_par_defaut_et_valeurs_inattendues():
    assert al.rules(None) == (3, None) and al.rules({"alert_min_severity": 4}) == (4, None)
    assert al.rules({"alert_min_severity": 2}) == (3, None)              # « modérée » seulement sur choix explicite
    assert al.rules({"site_alert_min": 2, "alert_min_severity": 4}) == (2, None)
    assert al.rules({"site_alert_min": "x", "site_alert_groups": "security"}) == (3, None)
    assert al.rules({"site_alert_groups": ["inconnue", {}, None]}) == (3, None)
    assert al.rules({"site_alert_groups": ["security", "natural"]}) == (3, {"security", "natural"})


def test_gravite_et_familles():
    evs = [ev(1, severity=2), ev(2), ev(3, category="flood"), ev(4, severity=4, category="attack")]
    assert ids(profile(), *evs) == ["e4", "e2", "e3"]
    assert ids(profile(site_alert_min=2), *evs) == ["e4", "e2", "e3", "e1"]
    assert ids(profile(site_alert_min=4), *evs) == ["e4"]
    assert ids(profile(site_alert_groups=["natural"]), *evs) == ["e3"]


def test_point_d_interet_la_regle_la_plus_stricte_l_emporte():
    poi = {**SITE, "kind": "poi", "categories": ["flood"], "min_severity": 4}
    evs = [ev(1), ev(2, category="flood"), ev(3, category="flood", severity=4)]
    assert ids(profile(sites=[poi]), *evs) == ["e3"]
    assert ids(profile(sites=[{**poi, "min_severity": 1}]), *evs) == ["e3", "e2"]      # le réglage du compte reste un plancher
    assert ids(profile(sites=[poi], site_alert_groups=["security"]), *evs) == []


def test_trajet_loin_ancien_douteux_ou_dementi():
    road = {"name": "A6", "points": [[48.86, 2.35], [45.76, 4.84]], "buffer_km": 25}
    assert ids(profile(sites=(), corridors=[road]), ev(1), ev(2, lat=43.3, lon=5.4)) == ["e1"]
    auto = {"tags": ["auto-detected"], "admiralty": "E4", "confidence": "medium"}
    assert ids(profile(), ev(1, lat=45.0), ev(2, lat=None), ev(3, verified={"status": "false"}), ev(4, confidence="low"), ev(5, **auto),
               ev(6, date=(NOW - timedelta(days=2)).isoformat()), ev(7, at=NOW - STEP)) == []
    assert ids(profile(sites=()), ev(1)) == []


def test_email_une_seule_fois_sans_rattrapage():
    db = Db(profile("u1"), profile("u2", sites=()))
    store = {}
    go(store, db, [ev(0, at=NOW - STEP)], n=0)                            # activation : rien des événements passés
    for n in (1, 2, 5):
        go(store, db, [ev(0, at=NOW - STEP), ev(1)], n=n)
    assert len(Smtp.sent) == 1 and Smtp.sent[0]["To"] == "u1@client.fr"
    m = Smtp.sent[0]
    assert m["Subject"] == "Alerte - Troubles civils - Niveau élevé - Fait <1> (1 km de Siège <Paris>)"
    assert m["List-Unsubscribe"].endswith("compte.html#alertes-sites>")
    text, html = m.get_body(("plain",)).get_content(), m.get_body(("html",)).get_content()
    assert "incident.html?e=e1" in text and "Troubles civils" in text and "Fait &lt;1&gt;" in html and "Fait <1>" not in html
    assert "site_alerts=eq.email" in db.paths[0] and "status=eq.approved" in db.paths[0] and "full_name" not in db.paths[0]


def test_au_plus_un_email_par_heure_sauf_critique():
    db = Db(profile())
    store = started(db)
    a, b, c = ev(1), ev(2, at=NOW + 2 * STEP), ev(3, at=NOW + 4 * STEP, severity=4)
    go(store, db, [a])
    go(store, db, [a, b], n=2)                                            # 30 min après : attend
    assert len(Smtp.sent) == 1
    go(store, db, [a, b], n=3)                                            # une heure après : part
    assert len(Smtp.sent) == 2 and "Fait <2>" in Smtp.sent[1]["Subject"]
    go(store, db, [a, b, c], n=4)                                         # critique : tout de suite
    assert len(Smtp.sent) == 3 and "Fait <3>" in Smtp.sent[2]["Subject"]


def test_regroupement_et_anglais():
    db = Db(profile(lang="en"))
    store = started(db)
    go(store, db, [ev(i) for i in range(13)])
    assert len(Smtp.sent) == 1 and Smtp.sent[0]["Subject"] == "Alert - Near your sites - High level - 13 alerts: Event 0"
    assert "+ 3 more on the map" in Smtp.sent[0].get_body(("plain",)).get_content()
    go(store, db, [ev(i) for i in range(13)], n=4)                        # les 3 non détaillés ne repartent pas
    assert len(Smtp.sent) == 1


def test_panne_reessayee_et_adresse_refusee_non():
    db, logs = Db(profile()), []
    store = started(db)
    Smtp.exc = smtplib.SMTPServerDisconnected("u1@client.fr")
    assert go(store, db, [ev(1)], logs=logs)["failed"] == 1
    Smtp.exc = None
    go(store, db, [ev(1)], n=2, logs=logs)
    assert len(Smtp.sent) == 1 and "client.fr" not in " ".join(logs)
    db = Db(profile("u1"), profile("u2"))
    store = started(db)
    Smtp.sent, Smtp.refuse = [], "u1@client.fr"
    go(store, db, [ev(1)])
    Smtp.refuse = None
    go(store, db, [ev(1)], n=4)
    assert [m["To"] for m in Smtp.sent] == ["u2@client.fr"]


def test_compte_en_erreur_et_nom_de_site_sur_plusieurs_lignes():
    bad = {**profile("u1"), "prefs": ["inattendu"]}
    db = Db(bad, profile("u2", sites=[{**SITE, "name": "Usine\nBcc: x@y.fr"}]))
    store = started(db)
    out = go(store, db, [ev(1)])
    assert out["failed"] == 1 and out["sent"] == 1
    assert "\n" not in Smtp.sent[0]["Subject"] and Smtp.sent[0]["Bcc"] is None


def test_plafond_les_comptes_non_servis_passent_d_abord(monkeypatch):
    monkeypatch.setattr(al, "MAX_PER_RUN", 1)
    db = Db(profile("u1"), profile("u2"))
    store = started(db)
    go(store, db, [ev(1)])
    go(store, db, [ev(1)], n=2)
    assert [m["To"] for m in Smtp.sent] == ["u1@client.fr", "u2@client.fr"]


def test_memoire_sans_donnee_nominative_effacee_a_l_arret():
    db = Db(profile())
    store = started(db)
    go(store, db, [ev(1)])
    mem = json.dumps(store, ensure_ascii=False)
    assert not any(x in mem for x in ("u1", "client.fr", "Siège", "e1\""))
    go(store, Db(), n=2)
    assert store["state"]["site_alerts"] == {}


def test_rien_sans_serveur_ni_robot_en_ligne(monkeypatch):
    monkeypatch.delenv("VS_PUBLIC", raising=False)
    assert al.run([], {}, {"accounts": {"supabase_url": "https://x.supabase.co"}}, lambda m: None, NOW) is None
    monkeypatch.setattr(al, "secret", lambda k: None)
    db = Db(profile())
    assert go({}, db) is None and db.paths == []


def test_memes_reglages_pour_les_webhooks():
    mem = {"since": NOW.isoformat(), "ids": {}}
    evs = [ev(1, severity=2), ev(2, category="flood")]
    got = webhooks.select(profile(site_alert_min=2, site_alert_groups=["political"]), evs, mem, "uid", NOW + STEP)
    assert [e["id"] for e, _ in got] == ["e1"]


def test_page_mon_compte_et_branchement():
    js = (ROOT / "docs" / "compte.js").read_text(encoding="utf-8")
    assert "prefs.site_alerts === 'email' ? 'email' : 'off'" in js and 'id="alertes-sites"' in js      # jamais actif d'office
    table = js[js.index("const SITE_GROUPS"):js.index("function msg(")]
    assert all(f"['{g}'," in table for g in GROUPS)
    assert "alertes_sites.run(events" in (ROOT / "collecte.py").read_text(encoding="utf-8")
