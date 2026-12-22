"""Alertes de seuil (v0.85, plan P0 n° 13) : détection confirmée, hystérésis de la tendance, envoi par e-mail et webhook
aux seuls volontaires, une fois par changement, rien de nominatif en mémoire."""
import json
import smtplib
from datetime import datetime, timedelta, timezone
from pathlib import Path

from veille import seuils, webhooks

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 16, 14, tzinfo=timezone.utc)
STEP = timedelta(minutes=30)


def risk(**levels):
    return {iso: {"level": lvl} for iso, lvl in levels.items()}


def runs(state, seq, start=NOW):
    """Enchaîne des passages [(niveaux, pulse)] ; renvoie tous les changements trouvés."""
    out = []
    for i, (lv, pu) in enumerate(seq):
        out += seuils.detect(lv, pu, state, start + i * STEP)
    return out


def test_premier_passage_silencieux_puis_niveau_confirme_deux_fois():
    st = {}
    found = runs(st, [(risk(ML=3, FR=2), {}), (risk(ML=4, FR=2), {})])
    assert found == []                                    # 1er passage : mémoire ; 2e : niveau 4 vu une seule fois
    found = seuils.detect(risk(ML=4, FR=2), {}, st, NOW + 2 * STEP)
    assert [(f["iso"], f["kind"], f["from"], f["to"]) for f in found] == [("ML", "level", 3, 4)]
    assert seuils.detect(risk(ML=4, FR=2), {}, st, NOW + 3 * STEP) == []   # une seule fois


def test_aller_retour_ignore():
    st = {}
    assert runs(st, [(risk(ML=3), {}), (risk(ML=4), {}), (risk(ML=3), {}), (risk(ML=4), {}), (risk(ML=3), {})]) == []


def test_tendance_en_hausse_avec_hysteresis():
    st = {}
    lv = risk(KE=3)
    seq = [(lv, {"KE": {"d7": 0}}), (lv, {"KE": {"d7": -4}}), (lv, {"KE": {"d7": -5}}),
           (lv, {"KE": {"d7": -2}}), (lv, {"KE": {"d7": -3}}),   # pas revenu à -1 : pas de nouvelle alerte
           (lv, {"KE": {"d7": 0}}), (lv, {"KE": {"d7": -6}})]     # réarmée, nouvelle alerte
    found = runs(st, seq)
    assert [(f["kind"], f["d7"]) for f in found] == [("trend", -4), ("trend", -6)]


def test_deja_en_hausse_au_premier_passage_pas_d_alerte():
    st = {}
    assert runs(st, [(risk(KE=3), {"KE": {"d7": -8}}), (risk(KE=3), {"KE": {"d7": -9}})]) == []


def test_memoire_purgee_apres_trois_jours():
    st = {}
    runs(st, [(risk(ML=3), {}), (risk(ML=4), {}), (risk(ML=4), {})])
    assert len(seuils.recent(st, NOW + 2 * STEP)) == 1
    seuils.detect(risk(ML=4), {}, st, NOW + timedelta(days=4))
    assert st["seuils"]["events"] == [] and seuils.recent(st, NOW + timedelta(days=4)) == []


def test_message_bilingue_et_lien_pays():
    ev = [{"id": "ML:level:x", "iso": "ML", "kind": "level", "from": 3, "to": 4, "at": "2026-12-16T14:00:00Z"},
          {"id": "KE:trend:x", "iso": "KE", "kind": "trend", "d7": -5, "at": "2026-12-16T14:00:00Z"}]
    m = seuils.message(ev, "fr")
    assert m["type"] == "threshold" and m["title"] == "2 changements dans vos pays suivis"
    items = m["sections"][0]["items"]
    assert items[0]["title"].startswith("ML – risque en hausse : niveau 3 → 4") and items[0]["url"].endswith("/?c=ML")
    assert "stabilité -5 points" in items[1]["title"]
    one = seuils.message(ev[:1], "en")
    assert one["title"] == "ML: risk rising: level 3 → 4 (High)" and one["url"].endswith("/?c=ML")
    subject, text, html = seuils.email(seuils.message(ev, "fr"))
    assert subject.startswith("Alerte - Risque pays - Niveau 4/5 - 2 changements dans vos pays suivis : ML – risque en hausse") and "compte.html#seuils" in text and "<script" not in html


class Smtp:
    sent = []

    def __init__(self, host, port, timeout=None):
        pass

    def starttls(self):
        pass

    def login(self, u, p):
        pass

    def send_message(self, m):
        Smtp.sent.append(m)

    def quit(self):
        pass


class Db:
    def __init__(self, *rows):
        self.rows, self.paths = list(rows), []

    def get(self, path):
        self.paths.append(path)
        return self.rows

    def patch(self, path, body):
        pass


def profile(pid="u1", mode="email", watch=("ML",), **kw):
    return {"id": pid, "email": f"{pid}@client.fr", "prefs": {"threshold_alerts": mode, "lang": "fr", "watch": list(watch)},
            "sites": [], "corridors": [], **kw}


def secrets(monkeypatch):
    vals = {"SMTP_HOST": "smtp.test", "SMTP_FROM": "veille@angor.fr"}
    monkeypatch.setattr(seuils, "secret", lambda k: vals.get(k))


def go(store, db, lv, now):
    return seuils.run(lv, {}, store, {}, lambda m: None, now, base=db, smtp=Smtp)


def test_email_une_fois_aux_seuls_pays_suivis(monkeypatch):
    secrets(monkeypatch)
    Smtp.sent = []
    store, db = {}, Db(profile("u1"), profile("u2", watch=("FR",)))
    for i, lv in enumerate([risk(ML=3, FR=2), risk(ML=4, FR=2), risk(ML=4, FR=2), risk(ML=4, FR=2)]):
        go(store, db, lv, NOW + i * STEP)
    assert len(Smtp.sent) == 1 and Smtp.sent[0]["To"] == "u1@client.fr"
    assert "Mali" in Smtp.sent[0]["Subject"] or "ML" in Smtp.sent[0]["Subject"]
    assert Smtp.sent[0]["List-Unsubscribe"].endswith("#seuils>")
    mem = json.dumps(store, ensure_ascii=False)
    assert "u1" not in mem and "client.fr" not in mem               # empreintes seulement
    assert "threshold_alerts=in.(email,both)" in db.paths[0] and "status=eq.approved" in db.paths[0]


def test_rien_sans_changement_ni_lecture_des_comptes(monkeypatch):
    secrets(monkeypatch)
    db = Db(profile())
    assert go({}, db, risk(ML=3), NOW) is None and db.paths == []


def test_panne_du_serveur_reessayee(monkeypatch):
    secrets(monkeypatch)

    class Down(Smtp):
        def send_message(self, m):
            raise smtplib.SMTPServerDisconnected("u1@client.fr")
    store, db = {}, Db(profile())
    seuils.detect(risk(ML=3), {}, store.setdefault("state", {}), NOW)
    seuils.detect(risk(ML=4), {}, store["state"], NOW + STEP)
    logs = []
    seuils.run(risk(ML=4), {}, store, {}, logs.append, NOW + 2 * STEP, base=db, smtp=Down)
    assert not any("client.fr" in m for m in logs)
    Smtp.sent = []
    go(store, db, risk(ML=4), NOW + 3 * STEP)
    assert len(Smtp.sent) == 1


def test_webhook_relaie_les_seuils_une_fois():
    store = {"state": {}}
    for i, lv in enumerate([risk(ML=3), risk(ML=4), risk(ML=4)]):
        seuils.detect(lv, {}, store["state"], NOW + i * STEP)
    now = NOW + 3 * STEP
    p = profile(mode="webhook")
    mem = {"sig": "x", "since": "2026-12-16T00:00:00Z", "hello": "2026-12-16T00:00:00Z", "ids": {}, "brief": None, "fails": 0}
    hook = {"alerts": False, "brief": "off"}
    th = seuils.recent(store["state"], now)
    msgs = webhooks.messages(hook, p, mem, "uid", [], {}, {}, now, None, 2, th)
    assert [m["type"] for m, _ in msgs] == ["threshold"]
    msgs[0][1]()
    assert webhooks.messages(hook, p, mem, "uid", [], {}, {}, now, None, 2, th) == []
    p["prefs"]["threshold_alerts"] = "email"                       # e-mail seulement : rien dans le canal
    mem["ids"] = {}
    assert webhooks.messages(hook, p, mem, "uid", [], {}, {}, now, None, 2, th) == []


def test_reglage_dans_mon_compte_jamais_actif_par_defaut():
    js = (ROOT / "docs" / "compte.js").read_text(encoding="utf-8")
    assert 'name="threshold_alerts"' in js and "threshold_alerts: d.threshold_alerts" in js
    assert "['email', 'webhook', 'both'].includes(prefs.threshold_alerts) ? prefs.threshold_alerts : 'off'" in js
