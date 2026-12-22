"""v0.135 : alertes événements des plateaux (un e-mail par nouvel événement Angor d'un risque suivi, dans ses zones)."""
from datetime import datetime, timedelta, timezone

from veille import coordination, coordination_events as ce

NOW = datetime(2026, 12, 18, 12, tzinfo=timezone.utc)


def ev(i, cat="attack", sev=3, country="FR", hours=1, **k):
    t = (NOW - timedelta(hours=hours)).isoformat()
    return dict({"id": f"e{i}", "category": cat, "severity": sev, "country": country, "date": t, "first_seen": t,
                 "title": f"Attaque {i}", "place": "Lyon", "url": f"https://presse.example/{i}"}, **k)


ST = {"watch_countries": ["FR"], "risk_bundles": [{"id": "b1", "families": ["angor:security"], "risks": []}],
      "desk_alerts": {"d1": {"emails": ["sur@x.fr"], "mode": "pick", "bundles": ["b1"], "events": {"on": True, "min_sev": 3}},
                      "d2": {"emails": ["hab@x.fr"], "mode": "pick", "risks": ["storm"], "countries": ["BE"], "events": {"on": True, "min_sev": 2}},
                      "d3": {"emails": ["off@x.fr"], "mode": "pick", "risks": ["attack"], "events": {"on": False}}}}
DESKS = [{"id": "d1", "code": "SUR", "name": "Sûreté"}, {"id": "d2", "code": "HAB", "name": "Habitation"}, {"id": "d3", "code": "X", "name": "X"}]


def test_selection_des_evenements():
    keep = ce.fresh([ev(1), ev(2, hours=30), ev(3, hours=1, first_seen=(NOW - timedelta(hours=8)).isoformat()),
                     ev(4, cat="other"), ev(5, confidence="low"), ev(6, verified={"status": "false"}), ev(7, sev=4)], NOW)
    assert [e["id"] for e in keep] == ["e7", "e1"]                        # le plus grave d'abord ; tardif, ancien, douteux exclus


def test_plateaux_concernes():
    who = lambda e: [d["code"] for d, _ in ce.desks_for(e, ST, DESKS, coordination.desk_profile)]  # noqa: E731
    assert who(ev(1)) == ["SUR"]                                          # attaque, FR (pays suivis faute de zone), gravité 3
    assert who(ev(2, sev=2)) == []                                        # sous le seuil du plateau
    assert who(ev(3, country="DE")) == []                                 # hors zone
    assert who(ev(4, cat="storm", sev=2, country="BE")) == ["HAB"]       # zone propre au plateau
    assert who(ev(5, cat="storm", country="FR")) == []                    # HAB couvre la Belgique seulement


class FakeDB:
    def __init__(self, existing=()):
        self.posts, self.existing = [], list(existing)

    def get(self, path):
        if path.startswith("ops_desks"):
            return DESKS
        if path.startswith("ops_signals"):
            return [{"evidence": {"event_id": x}} for x in self.existing]
        return []

    def post(self, table, body):
        self.posts.append((table, body))
        return [{"id": f"s{len(self.posts)}"}]


def test_signal_retour_et_email_une_seule_fois():
    db, mails = FakeDB(existing=["e9"]), []
    org = {"id": "o1", "name": "Centre pilote", "settings": ST}
    args = dict(profile=coordination.desk_profile, lang_of=coordination.list_lang, new_token=lambda: ("tok" * 12, "h"),
                site="https://angor.fr", verdicts={k: coordination.TXT[k]["verdicts"] for k in coordination.TXT},
                send=lambda to, subj, text, html, log, smtp=None, images=None: mails.append((to, subj, text, images)) or True)
    c, n = ce.run_org(db, org, [ev(1, lat=45.76, lon=4.84, precision='city'), ev(9)], NOW, lambda m: None, **args)
    assert (c, n) == (1, 1)
    (t1, sig), (t2, fb) = db.posts
    assert t1 == "ops_signals" and sig["source"] == "Alerte Angor" and sig["nature"] == "fait" and sig["evidence"]["event_id"] == "e1"
    assert t2 == "ops_signal_feedback" and fb["desk_id"] == "d1"
    to, subj, text, images = mails[0]
    assert images and images[0][0] == "angor-minimap" and images[0][1][:8] == b"\x89PNG\r\n\x1a\n"   # v0.165 : mini-carte jointe
    assert to == ["sur@x.fr"] and subj.startswith("Alerte - Attaque / attentat - Niveau élevé - ") and "retour.html?t=" in text
    assert "Ce plateau (SUR) suit ce risque" in text


def test_plafond_par_passage():
    db = FakeDB()
    org = {"id": "o1", "name": "C", "settings": ST}
    logs = []
    c, _ = ce.run_org(db, org, [ev(i) for i in range(ce.MAX_PER_RUN + 4)], NOW, logs.append, profile=coordination.desk_profile,
                      lang_of=coordination.list_lang, new_token=lambda: ("t" * 40, "h"), site="https://angor.fr",
                      verdicts={k: coordination.TXT[k]["verdicts"] for k in coordination.TXT}, send=lambda *a, **k: True)
    assert c == ce.MAX_PER_RUN and "4 événement(s) de plus non alerté(s)" in logs[-1]


def test_email_en_anglais():
    subj, text, html = ce.content({"name": "Pilot"}, ev(1), {"code": "SUR"}, "t" * 40, "en", "https://angor.fr",
                                  {k: coordination.TXT[k]["verdicts"] for k in coordination.TXT})
    assert subj.startswith("Alert - Attack / bombing - High level - ") and "Severity: high" in text and "&lang=en" in text and "Useful – Actions have been taken accordingly" in html and "&amp;r=10" in html


def test_page_et_rapports():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    admin = (root / "docs" / "coordination-admin.js").read_text(encoding="utf-8")
    assert "events: { on: mode === 'pick' && dlg.querySelector('#dk-ev').checked" in admin
    co = (root / "docs" / "coordination.js").read_text(encoding="utf-8")
    assert "source=eq.${q('Alerte Angor')}" in co and "onKind:" in co
    assert "ctx.kind === 'events'" in (root / "docs" / "kpi-lib.js").read_text(encoding="utf-8")
