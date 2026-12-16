"""Synthèse programmée par e-mail (v0.79) : contenu (mêmes rubriques que « Mon briefing »), fréquence, une seule fois par
jour, volontaires seulement, rien de nominatif dans la mémoire du robot ni dans le journal, pannes d'envoi."""
import json
import re
import smtplib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote

import pytest

from veille import brief_mail as bm

ROOT = Path(__file__).resolve().parents[1]
TUE = datetime(2026, 12, 15, 5, 40, tzinfo=timezone.utc)     # mardi 6 h 40 à Paris
MON = datetime(2026, 12, 14, 5, 40, tzinfo=timezone.utc)
PARIS_SITE = {"name": "Siège <Paris>", "lat": 48.86, "lon": 2.35, "radius_km": 20, "country": "FR"}


def ev(i, hours=5, now=TUE, **kw):
    at = (now - timedelta(hours=hours)).isoformat()
    return {"id": f"e{i}", "title": f"Event {i}", "title_fr": f"Fait {i}", "category": "unrest", "severity": 3, "date": at,
            "first_seen": at, "country": "FR", "place": "Paris", "lat": 48.87, "lon": 2.36, "confidence": "high", "tags": [], **kw}


def profile(pid="u1", freq="daily", **kw):
    prefs = {"brief_email": freq, "lang": "fr", "watch": ["ML"], **kw.pop("prefs", {})}
    return {"id": pid, "email": f"{pid}@client.fr", "prefs": prefs, "sites": [PARIS_SITE], "corridors": [], **kw}


def risk(level=3, meae=2, **more):
    return {"ML": {"level": level, "advisories": {"MEAE (France)": {"level": 4, "base": meae}}}, "FR": {"level": 2}, **more}


class Smtp:
    sent, refuse, down = [], set(), False

    def __init__(self, host, port, timeout=None):
        if Smtp.down:
            raise ConnectionRefusedError("client@secret.fr")

    def starttls(self): pass
    def login(self, u, p): pass
    def quit(self): pass

    def send_message(self, msg):
        if msg["To"] in Smtp.refuse:
            raise smtplib.SMTPRecipientsRefused({msg["To"]: (550, b"no")})
        Smtp.sent.append(msg)


class Db:
    def __init__(self, *rows):
        self.rows, self.paths = list(rows), []

    def get(self, path):
        self.paths.append(path)
        return self.rows


@pytest.fixture(autouse=True)
def smtp_env(monkeypatch):
    Smtp.sent, Smtp.refuse, Smtp.down = [], set(), False
    for k, v in {"SMTP_HOST": "smtp.test", "SMTP_FROM": "alertes@angor.fr"}.items():
        monkeypatch.setenv(k, v)
    for k in ("SMTP_USER", "SUPABASE_SERVICE_KEY", "VS_PUBLIC"):
        monkeypatch.delenv(k, raising=False)


def go(events, store, db, now=TUE, cr=None, logs=None):
    return bm.run(events, cr or risk(), store, {}, (logs if logs is not None else []).append, now, base=db, smtp=Smtp)


def parts(msg):
    return msg.get_body(("plain",)).get_content(), msg.get_body(("html",)).get_content()


# ------------------------------------------------------------------ contenu
def test_trois_rubriques_liens_et_echappement():
    store = {"state": {}}
    bm.run([], risk(3, 2), store, {}, print, TUE - timedelta(days=1), base=Db(), smtp=Smtp)     # instantané de la veille
    events = [ev(1), ev(2, country="ML", place="Bamako", lat=12.6, lon=-8.0, title_fr="Attaque <b>à Bamako</b>"),
              ev(3, hours=60), ev(4, country="DE", lat=52.5, lon=13.4)]
    assert go(events, store, Db(profile()), cr=risk(4, 3))["sent"] == 1
    msg = Smtp.sent[0]
    text, html = parts(msg)
    assert "Fait 1" in text and "à 1 km de Siège <Paris>" in text and "/?e=e1" in text
    assert "Attaque" in text and "Niveau 3 → 4" in text and "Avis MEAE : niveau 2 → 3" in text
    assert "Fait 3" not in text and "Fait 4" not in text            # déjà ancien ; pays non suivi
    assert "<b>à Bamako" not in html and "Siège &lt;Paris&gt;" in html
    assert msg["To"] == "u1@client.fr"
    assert "1 près de vos sites, 1 changement" in msg["Subject"] and "Siège" not in msg["Subject"]
    assert "compte.html" in msg["List-Unsubscribe"] and "compte.html#synthese" in text


def test_version_anglaise():
    go([ev(1)], {"state": {}}, Db(profile(prefs={"lang": "en"})))
    text, _ = parts(Smtp.sent[0])
    assert "Event 1" in text and "km from" in text and "NEAR YOUR SITES" in text and "Près" not in text


def test_point_d_interet_ne_suit_que_ses_risques_et_sa_gravite():
    poi = bm.places({"sites": [{**PARIS_SITE, "kind": "poi", "categories": ["flood"], "min_severity": 3}]})
    assert bm.nearest(ev(1), poi) is None
    assert bm.nearest(ev(1, category="flood"), poi)
    assert bm.nearest(ev(1, category="flood", severity=2), poi) is None


def test_trajets_et_donnees_saisies_invalides():
    p = {"sites": [{"name": "sans position"}, None, {"lat": "x", "lon": 1}], "corridors": [
        {"name": "Paris-Lille", "points": [[48.86, 2.35], [50.63, 3.06]], "buffer_km": 10}, {"points": []}, {"points": "abc"}]}
    sites = bm.places(p)
    assert [s["name"] for s in sites] == ["Paris-Lille"]
    assert bm.nearest(ev(1, lat=49.75, lon=2.7), sites)
    assert bm.places({"sites": None, "corridors": {"a": 1}}) == []


def test_source_d_avis_absente_n_est_pas_un_avis_leve():
    ref = {"levels": {"ML": 4}, "adv": {"ML": {"MEAE": 3, "US": 4}, "FR": {"US": 1}}}
    cur = {"levels": {"ML": 4}, "adv": {"ML": {"MEAE": 3, "DE": 2}}}
    assert bm.changes(["ML", "FR"], ref, cur, bm.TXT["fr"]) == []
    cur["adv"]["BF"] = {"US": 4}                                      # la source répond encore : l'avis est bien levé
    assert bm.changes(["ML"], ref, cur, bm.TXT["fr"]) == [("ML", 4, [("down", "Avis US levé")])]


def test_fiche_fausse_douteuse_ou_tres_ancienne_ecartee():
    auto = {"country": "ML", "lat": 12.6, "lon": -8.0, "tags": ["auto-detected"], "admiralty": "E4", "confidence": "medium"}
    events = [ev(1, verified={"status": "false"}), ev(2, **auto), ev(3, date=(TUE - timedelta(days=20)).isoformat())]
    b = bm.build(profile(), events, bm.snapshot(risk()), None, TUE - timedelta(days=1))
    assert not b["near"] and not b["serious"] and b["compared"] is False


# ------------------------------------------------------------------ fréquence
def test_une_seule_fois_par_jour_et_periode_sans_trou():
    store, db = {"state": {}}, Db(profile())
    go([ev(1)], store, db)
    go([ev(1), ev(2, hours=0)], store, db, TUE + timedelta(minutes=30))
    assert len(Smtp.sent) == 1
    later = TUE + timedelta(days=1, minutes=25)                      # passage plus tardif : rien n'est perdu
    missed = ev(5, hours=-0.2)                                       # vu 12 min après la première synthèse
    assert later - timedelta(days=1) > bm.parse_iso(missed["first_seen"])
    go([ev(1), missed], store, db, later)
    text, _ = parts(Smtp.sent[1])
    assert "Fait 5" in text and "Fait 1" not in text


def test_jour_calme_rien_en_quotidien_mais_le_lundi_part_toujours():
    out = go([], {"state": {}}, Db(profile("a"), profile("b", "weekly")), MON)
    assert (out["sent"], out["empty"]) == (1, 1) and Smtp.sent[0]["To"] == "b@client.fr"
    assert go([ev(1)], {"state": {}}, Db(profile("b", "weekly")), TUE)["sent"] == 0      # pas lundi


@pytest.mark.parametrize("hour,ok", [(4, False), (5, True), (10, True), (11, False), (20, False)])
def test_seulement_le_matin_heure_de_paris(hour, ok):
    out = go([ev(1)], {"state": {}}, Db(profile()), TUE.replace(hour=hour))
    assert bool(out and out["sent"]) is ok


def test_hebdomadaire_sept_jours_puis_changement_de_frequence():
    last = {"at": "2026-12-13T05:40:00Z", "freq": "daily"}
    assert bm.since_for("weekly", last, MON) == MON - timedelta(days=7)
    assert bm.since_for("daily", {"at": "2026-12-01T05:40:00Z", "freq": "daily"}, MON) == MON - timedelta(days=1)


def test_instantanes_limites_a_dix_jours():
    state = {}
    for d in range(30):
        bm.keep_snapshot(state, risk(), (TUE + timedelta(days=d)).astimezone(bm.PARIS))
    assert len(state["brief_snapshots"]) == bm.SNAP_DAYS + 1
    assert bm.reference(state["brief_snapshots"], TUE - timedelta(days=60)) is None


# ------------------------------------------------------------------ volontaires, vie privée, pannes
def test_seuls_les_comptes_valides_et_volontaires_sont_lus():
    db = Db()
    go([], {"state": {}}, db)
    path = unquote(db.paths[0])
    assert "status=eq.approved" in path and "prefs->>brief_email=in.(daily,weekly)" in path
    assert "full_name" not in path and "phone" not in path and "location" not in path and "*" not in path
    assert go([ev(1)], {"state": {}}, Db(profile(freq="off")))["sent"] == 0


def test_rien_de_nominatif_en_memoire_ni_au_journal():
    store, logs = {"state": {}}, []
    Smtp.refuse = {"u2@client.fr"}
    go([ev(1)], store, Db(profile(), profile("u2")), logs=logs)
    Smtp.down = True
    go([ev(2, hours=-20)], store, Db(profile()), TUE + timedelta(days=1), logs=logs)
    blob = json.dumps(store, ensure_ascii=False) + " ".join(logs)
    assert "@" not in blob and "Siège" not in blob and '"u1"' not in blob
    assert len(store["state"]["brief_sent"]) == 1                    # u2 n'est plus volontaire : trace effacée


def test_adresse_refusee_ne_bloque_pas_les_autres_et_panne_reessayee():
    store, db = {"state": {}}, Db(profile("a"), profile("b"))
    Smtp.refuse = {"a@client.fr"}
    out = go([ev(1)], store, db)
    assert (out["sent"], out["failed"]) == (1, 1)
    store, Smtp.down = {"state": {}}, True
    assert go([ev(1)], store, db)["sent"] == 0 and not store["state"]["brief_sent"]
    Smtp.down, Smtp.refuse = False, set()
    assert go([ev(1)], store, db, TUE + timedelta(minutes=30))["sent"] == 2


def test_plafond_par_passage(monkeypatch):
    monkeypatch.setattr(bm, "MAX_PER_RUN", 1)
    store, db = {"state": {}}, Db(profile("a"), profile("b"))
    go([ev(1)], store, db)
    go([ev(1)], store, db, TUE + timedelta(minutes=30))
    assert sorted(m["To"] for m in Smtp.sent) == ["a@client.fr", "b@client.fr"]


def test_inactif_sans_cle_ou_hors_ligne(monkeypatch):
    cfg = {"accounts": {"supabase_url": "https://x.supabase.co"}}
    monkeypatch.setattr(bm, "Base", lambda *a: pytest.fail("aucun appel attendu"))
    assert bm.run([ev(1)], risk(), {"state": {}}, cfg, print, TUE) is None
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "cle")               # PC de Stef : pas de double envoi
    assert bm.run([ev(1)], risk(), {"state": {}}, cfg, print, TUE) is None


# ------------------------------------------------------------------ page « Mon compte » et branchement
def test_reglage_dans_mon_compte_desactive_par_defaut():
    js = (ROOT / "docs" / "compte.js").read_text(encoding="utf-8")
    assert re.search(r'name="brief_email"><option value="off">', js)
    assert "? prefs.brief_email : 'off'" in js and "brief_email: d.brief_email" in js
    assert "Recevoir le point quotidien" not in js
    assert "brief_mail.run(events" in (ROOT / "collecte.py").read_text(encoding="utf-8")
