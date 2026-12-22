"""Pré-alertes par e-mail et retours des plateaux (v0.66) : listes de diffusion (générale et par plateau), lien de retour
à usage simple dont seule l'empreinte est stockée, envoi en copie cachée, alerte envoyée même sans table de retours."""
import hashlib
import re
import pytest

from veille import coordination
from test_coordination_robot import NODE, NOW, PAYLOAD, FakeBase

R = {"name": "Tempête → habitation", "code": "TEMPETE", "effect": "demande", "from": "2026-12-02T05:00:00Z",
     "score": 5, "threshold": 4, "hits": [{"label": "Vigilance orange vent violent"}],
     "impacts": [{"desk_id": "d1", "desk": "HAB", "desk_name": "Habitation", "uplift": 40, "peak": 84, "capacity": 60, "gap": 24},
                 {"desk_id": "d2", "desk": "AUTO", "desk_name": "Dépannage", "uplift": 0}]}
DESKS = [{"id": "d1", "name": "Habitation"}, {"id": "d2", "name": "Dépannage"}]


def test_nettoyage_des_adresses():
    assert coordination.clean_emails("a@x.fr\nB@X.FR, pas-une-adresse ; c@y.com a@x.fr") == ["a@x.fr", "b@x.fr", "c@y.com"]
    assert coordination.clean_emails(["<a@x.fr>", "a@x"]) == []


def test_listes_generale_puis_plateaux_touches_seulement():
    st = {"alert_emails": ["chef@centre.fr"], "desk_emails": {"d1": ["hab@centre.fr", "chef@centre.fr"], "d2": ["auto@centre.fr"]}}
    lists = coordination.mailing_lists(st, R, DESKS)
    assert lists == [(None, "liste générale", ["chef@centre.fr"]), ("d1", "Habitation", ["hab@centre.fr"])]
    assert coordination.mailing_lists({}, R, DESKS) == []


class FakeSMTP:
    sent = []

    def __init__(self, host, port, timeout=None):
        self.host = host

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        pass

    def login(self, user, pwd):
        pass

    def send_message(self, msg):
        FakeSMTP.sent.append(msg)


class Base(FakeBase):
    def __init__(self, feedback_table=True, **kw):
        super().__init__(**kw)
        self.feedback_table = feedback_table
        self.orgs[0]["settings"].update(telegram_chat_id=None, alert_emails=["chef@centre.fr"],
                                        desk_emails={"d1": ["hab@centre.fr"]})

    def post(self, path, body):
        if path == "ops_signal_feedback" and not self.feedback_table:
            raise RuntimeError("relation does not exist")
        if path == "ops_signals":
            super().post(path, body)
            return [dict(body, id="sig-1")]
        return super().post(path, body)


@pytest.fixture
def smtp(monkeypatch):
    FakeSMTP.sent = []
    monkeypatch.setattr(coordination.smtplib, "SMTP", FakeSMTP)
    for k, v in {"SMTP_HOST": "smtp.exemple.fr", "SMTP_USER": "robot", "SMTP_PASSWORD": "x", "SMTP_FROM": "alertes@angor.fr"}.items():
        monkeypatch.setenv(k, v)
    return FakeSMTP


@pytest.mark.skipif(not NODE, reason="node absent")
def test_pre_alerte_envoyee_aux_listes_avec_lien_de_retour(smtp):
    db = Base()
    out = coordination.run(PAYLOAD, [], {}, lambda *_: None, now=NOW, base=db)
    assert out["created"] == 1 and out["emails"] == 2
    fb = [b for p, b in db.posted if p == "ops_signal_feedback"]
    assert [b["desk_id"] for b in fb] == [None, "d1"] and all(b["signal_id"] == "sig-1" for b in fb)
    msg = smtp.sent[0]
    assert msg["To"] == "alertes@angor.fr" and msg["Bcc"] == "chef@centre.fr"       # destinataires en copie cachée
    text = msg.get_body(("plain",)).get_content()
    token = re.search(r"retour\.html\?t=([\w-]+)&v=acted", text).group(1)
    assert hashlib.sha256(token.encode()).hexdigest() == fb[0]["token_hash"] and token not in str(fb)
    assert "Non pertinent – à prendre en compte" in msg.get_body(("html",)).get_content()
    assert smtp.sent[1]["Bcc"] == "hab@centre.fr"


@pytest.mark.skipif(not NODE, reason="node absent")
def test_sans_table_de_retours_l_alerte_part_quand_meme(smtp):
    logs = []
    out = coordination.run(PAYLOAD, [], {}, logs.append, now=NOW, base=Base(feedback_table=False))
    assert out["emails"] == 2 and "retour.html" not in smtp.sent[0].get_body(("plain",)).get_content()
    assert any("lien de retour non créé" in m for m in logs)


def test_sans_serveur_d_envoi_rien_ne_part(monkeypatch):
    for k in ("SMTP_HOST", "SMTP_FROM", "RADAR_FROM", "SMTP_USER"):
        monkeypatch.delenv(k, raising=False)
    assert coordination.send_email(["a@x.fr"], "s", "t", "<p>t</p>", lambda *_: None) is False


def test_lien_valable_trente_jours_dans_le_schema():
    sql = (coordination.ROOT / "supabase" / "coordination.sql").read_text(encoding="utf-8")
    assert "interval '30 days'" in sql and "sha256(convert_to(p_token" in sql
    assert "grant execute on function public.ops_feedback_view(text), public.ops_feedback_answer" in sql
    assert re.search(r"revoke all on public\.ops_signal_feedback from anon", sql)


# ------------------------------------------------------------------ v0.89 : e-mail d'essai demandé par le back-office
class EssaiBase(Base):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.patched = []

    def patch(self, path, body):
        self.patched.append((path, body))
        org = next(o for o in self.orgs if f"id=eq.{o['id']}" in path)
        org["settings"] = body["settings"]


def test_essai_demande_envoye_une_fois_a_chaque_liste(smtp):
    db = EssaiBase()
    db.orgs[0]["settings"].update(auto_anticipation=False, test_email_at="2026-12-02T09:00:00.000Z")   # horloge du navigateur en avance
    logs = []
    coordination.run({"events": []}, [], {}, logs.append, now=NOW, base=db)
    assert [m["Bcc"] for m in smtp.sent] == ["chef@centre.fr", "hab@centre.fr"]           # générale puis plateau
    msg = smtp.sent[0]
    assert "ESSAI" in msg["Subject"] and "retour.html?t=" in msg.get_body(("plain",)).get_content()
    sig = next(b for p, b in db.posted if p == "ops_signals")
    assert sig["source"] == coordination.TEST_SOURCE and sig["status"] == "ignored"          # hors bilan, hors file
    st = db.orgs[0]["settings"]
    assert st["test_email_result"] == "2 liste(s) sur 2 envoyée(s)" and st["alert_emails"] == ["chef@centre.fr"]
    assert not any("@" in m for m in logs)
    coordination.run({"events": []}, [], {}, logs.append, now=NOW + coordination.timedelta(minutes=30), base=db)
    assert len(smtp.sent) == 2                                                               # une seule fois


def test_essai_sans_liste_ou_sans_serveur_ou_trop_ancien(monkeypatch, smtp):
    db = EssaiBase()
    db.orgs[0]["settings"].update(auto_anticipation=False, alert_emails=[], desk_emails={}, test_email_at=NOW.isoformat())
    coordination.run({"events": []}, [], {}, lambda *_: None, now=NOW, base=db)
    assert db.orgs[0]["settings"]["test_email_result"] == "aucune adresse dans les listes de diffusion" and not smtp.sent
    db = EssaiBase()
    db.orgs[0]["settings"].update(auto_anticipation=False, test_email_at=NOW.isoformat())
    monkeypatch.delenv("SMTP_HOST")
    coordination.run({"events": []}, [], {}, lambda *_: None, now=NOW, base=db)
    assert "non configuré" in db.orgs[0]["settings"]["test_email_result"]
    st = {"test_email_at": (NOW - coordination.timedelta(hours=30)).isoformat()}
    assert not coordination.test_due(st, NOW)
    assert not coordination.test_due({"test_email_at": NOW.isoformat(), "test_email_done_at": NOW.isoformat()}, NOW)


def test_back_office_et_bilan():
    root = coordination.ROOT
    adm = (root / "docs" / "coordination-admin.js").read_text(encoding="utf-8")
    assert 'id="o-test"' in adm and "test_email_at: new Date().toISOString()" in adm and "function testStatus(st)" in adm
    page = (root / "docs" / "coordination.js").read_text(encoding="utf-8")
    assert "BL.fb = fb.filter(f => BL.sigs.some(s => s.id === f.signal_id))" in page


def test_prealerte_trois_temps_bilingue_et_methode_v0167():
    """v0.167 : observé → anticipé → impacts estimés, tout en anglais pour une liste anglaise, lien vers la méthode."""
    import json
    import subprocess
    from pathlib import Path
    from veille import coordination as C
    r = {"code": "DEMO_AERIEN", "name": "Vols perturbés : tempêtes, volcans, espace aérien", "effect": "demande",
         "from": "2026-12-21T02:22:00Z", "until": "2026-12-23T02:22:00Z", "window_h": 48, "score": 5, "threshold": 4,
         "level": "alert", "countries": ["AE"], "hits": [
             {"label": "Tempête, cyclone ou éruption volcanique", "weight": 2, "items": [{"label": "Cyclone warning", "source": "GDACS"}]},
             {"label": "Vols annulés ou aéroport fermé dans l'actualité", "weight": 3, "items": []}],
         "impacts": [{"desk": "TRAV", "desk_name": "Travel", "uplift": 50, "peak": None},
                     {"desk": "SUR", "desk_name": "Sûreté", "uplift": 25, "peak": 18, "capacity": 20, "gap": 0, "levers": [], "learned": 4}]}
    s, t, h = C.email_content({"name": "Centre"}, r, C.TXT["en"]["general"], "t" * 40, lang="en")
    for frag in ("1. What we observe", "2. What we anticipate", "3. Estimated potential impact", "Flight disruption: storms, volcanoes, airspace",
                 "Storm, cyclone or volcanic eruption: +2 points", "Source: GDACS", "Intensity: marked (score 5, 1.2 times the trigger threshold)", "Area: United Arab Emirates",
                 "Travel: +50 % calls expected", "Security +25 %", "[learned from your feedback]", "methode-prealertes.html?lang=en"):
        assert frag in t, frag
    assert "Understand the method" in h and "See the evidence and the interactive map" in h and s == "Pre-alert - Flight disruption: storms, volcanoes, airspace - Marked level - United Arab Emirates"
    for fr in ("Tempête", "Vols perturbés", "Sûreté", "Indices", "Risque :"):
        assert fr not in t, fr
    s2, t2, _ = C.email_content({"name": "Centre"}, r, "liste générale", None, lang="fr")
    assert "1. Ce qui est observé" in t2 and "Intensité : marquée (score 5, soit 1,2 fois le seuil de déclenchement)" in t2 and "https://angor.fr/methode-prealertes.html" in t2
    # tous les libellés des scénarios types et du jeu de démonstration ont leur traduction anglaise
    root = Path(__file__).resolve().parents[1]
    js = ("global.window=global;require('./docs/coordination-anticipation.js');require('./docs/coordination-demo.js');"
          "const D=window.AngorDemo,s=new Set();for(const p of D.PATTERNS.concat(window.AngorAnticipation.DEFAULT_PATTERNS)){"
          "s.add(p.name);if(p.family)s.add(p.family);(p.indicators||[]).forEach(i=>s.add(i.label));}"
          "console.log(JSON.stringify([...s].filter(Boolean).map(x=>x.replace(/\\s+/g,' ').trim())))")
    names = json.loads(subprocess.run(["node", "-e", js], cwd=root, capture_output=True, text=True, check=True).stdout)
    en = json.loads((root / "tools" / "i18n_en.json").read_text(encoding="utf-8"))
    assert [n for n in names if n not in en] == []
    page = (root / "docs" / "methode-prealertes.html").read_text(encoding="utf-8")
    assert "75<sup>e</sup> centile" in page and 'data-l="en"' in page and "methode-prealertes.js?v=" in page
