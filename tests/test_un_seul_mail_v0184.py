"""v0.184 : l'accident de la RN 59 à Saint-Dié (22/12/2026) a donné 18 e-mails. Il doit en donner un, avec un objet clair."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from test_alertes_evenements import NOW as ENOW, ev
from veille import coordination as C, coordination_events as CE, mail_style as M
from veille.connectors import bison_fute as B

NOW = datetime(2026, 12, 22, 19, 50, tzinfo=timezone.utc)
SIT = "261222-002230"
REAL = [("1", "Accident", False, "highest", "situé 717 m à l'est de Saint-Dié", "De Sélestat vers Lunéville", 3.0),
        ("102", "RoadOrCarriagewayOrLaneManagement", False, "highest", "situé 4478 m à l'ouest de Saint-Dié",
         "Coupure RN59 au PK 17+700 dans le sens Nancy => St Dié- dés -Vosges.\nSortie obligatoire => St Dié centre.\nLa mesure est obligatoire", 2.2),
        ("104", "AbnormalTraffic", False, "high", "Point particulier : début : situé 2663 m à l'ouest de Saint-Dié, fin : situé 717 m à l'est de Saint-Dié",
         "GE_DIRE/Service régional d’exploitation Grand Est (SREX)/District Nancy/CEI Saint-Dié", 1.9),
        ("107", "RoadOrCarriagewayOrLaneManagement", True, "highest", "situé 168 m à l'ouest de Saint-Dié",
         "Coupure RN 59 (88) sens Nancy => St dié.\nSortie obligatoire => Saint-Dié Centre vers RD420.\nLa mesure est obligatoire", 0.6),
        ("108", "RoadOrCarriagewayOrLaneManagement", True, "highest", "situé 5124 m à l'est de Saint-Dié",
         "Coupure RN 59 (88) sens ST Dié =>nancy\nSortie obligatoire => Sainte Marguerite vers RD415.\nLa mesure est obligatoire", 0.5)]


def records():
    return [{"id": f"{SIT}-{n}", "sit": B.situation_id(f"{SIT}-{n}"), "type": t, "severity": s, "start": NOW - timedelta(hours=h), "lat": 48.2859, "lon": 6.9327,
             "road": "N0059", "closed": c, "desc": d, "loc": loc} for n, t, c, s, loc, d, h in REAL]


def merged(monkeypatch):
    monkeypatch.setattr(B.http, "get", lambda *a, **k: SimpleNamespace(content=b""))
    monkeypatch.setattr(B, "parse", lambda *a, **k: records())
    return B.fetch({}, SimpleNamespace(now=NOW, log=lambda m: None))


def test_une_situation_une_fiche(monkeypatch):
    e, = merged(monkeypatch)
    assert e["title"] == "RN 59 près de Saint-Dié : route fermée (accident)" and e["title_en"] == "RN 59 near Saint-Dié: road closed (accident)"
    assert (e["id"], e["place"], e["severity"]) == (f"bisonfute-{SIT}", "Saint-Dié", 3) and f"bisonfute-{SIT}-107" in e["merged"]
    assert "Sortie obligatoire => St Dié centre" in e["summary"] and "GE_DIRE" not in e["summary"] and "mesure est obligatoire" not in e["summary"]


def test_memoire_repliee():
    old = {f"bisonfute-{SIT}-{n}": {"source": "Bison Futé", "severity": s, "date": f"2026-12-22T1{n}:00"} for n, s in ((1, 3), (2, 3), (3, 2))}
    other = {"p1": {"source": "Press", "severity": 1, "date": "x"}, "bisonfute-R1": {"source": "Bison Futé", "severity": 2, "date": "x"}}
    assert list(B.fold({**old, **other})) == [f"bisonfute-{SIT}-1", "p1", "bisonfute-R1"]
    assert list(B.fold({**old, f"bisonfute-{SIT}": {"source": "Bison Futé", "severity": 3, "date": "x"}})) == [f"bisonfute-{SIT}"]


class DB:
    def __init__(self, signals=()):
        self.signals, self.posts = list(signals), []

    def get(self, path):
        return [{"id": f"d{i}", "code": c, "name": c, "active": True} for i, c in enumerate(("HAB", "AUTO", "TRAV"))] if path.startswith("ops_desks") else self.signals

    def post(self, table, body):
        self.posts.append((table, body))
        return [{"id": f"s{len(self.posts)}"}]


def alerts(events, now, emails=(["a@x.fr"], ["A@x.fr"], ["a@x.fr", "b@x.fr"]), signals=()):
    st = {"desk_alerts": {f"d{i}": {"emails": m, "mode": "pick", "risks": ["infrastructure", "attack"], "countries": ["FR"], "events": {"on": True, "min_sev": 3}} for i, m in enumerate(emails)}}
    db, mails = DB(signals), []
    CE.run_org(db, {"id": "o", "name": "Centre", "settings": st}, events, now, lambda m: None, profile=C.desk_profile, lang_of=C.list_lang, new_token=C.new_token, site=C.SITE,
               verdicts={k: C.TXT[k]["verdicts"] for k in C.TXT}, send=lambda to, s, t, h, log, smtp=None, images=None: mails.append((to, s, t)) or True)
    return mails, db


def test_saint_die_rejoue_un_seul_email(monkeypatch):
    e, = merged(monkeypatch)
    mails, db = alerts([{**e, "first_seen": C._iso(NOW), "admiralty": "A1"}], NOW, emails=(["a@x.fr"],) * 3)
    assert [(m[0], m[1]) for m in mails] == [(["a@x.fr"], "Alerte - Infrastructure - Niveau élevé - RN 59 près de Saint-Dié : route fermée (accident)")]
    assert "Ces plateaux (HAB, AUTO, TRAV) suivent ce risque" in mails[0][2] and mails[0][2].count("retour.html?t=") >= 1
    assert [t for t, _ in db.posts].count("ops_signal_feedback") == 3                      # les bilans gardent les trois plateaux
    old = [{"id": "s", "status": "new", "created_at": C._iso(NOW), "evidence": {"event_id": f"bisonfute-{SIT}-107"}}]
    assert alerts([{**e, "first_seen": C._iso(NOW)}], NOW, signals=old)[0] == []           # morceau déjà alerté avant la mise à jour


def test_chaque_adresse_un_email():
    mails, _ = alerts([ev(1)], ENOW)
    assert sorted((tuple(m[0]), "HAB, AUTO, TRAV" in m[2]) for m in mails) == [(("a@x.fr",), True), (("b@x.fr",), False)]


def test_incident_voisin_sans_nouvel_email():
    lyon = {"lat": 45.76, "lon": 4.84}
    far = ev(3, lat=43.3, lon=5.4)
    assert len(alerts([ev(1, **lyon), ev(2, **lyon)], ENOW, emails=(["a@x.fr"],))[0]) == 1                  # même risque, même endroit, même heure
    assert len(alerts([ev(1, **lyon), far], ENOW, emails=(["a@x.fr"],))[0]) == 2
    first = alerts([ev(1, **lyon)], ENOW, emails=(["a@x.fr"],))[1].posts[0][1]
    sig = [{"id": "s", "status": "new", "created_at": C._iso(ENOW), "evidence": first["evidence"]}]
    assert len(alerts([ev(2, sev=4, **lyon)], ENOW, emails=(["a@x.fr"],), signals=sig)[0]) == 1     # plus grave : on prévient


def test_objet_unique_et_sur():
    assert M.subject("alert", "Tempête", "élevé", "Vent\r\nBcc: x@y.fr") == "Alerte - Tempête - Niveau élevé - Vent Bcc: x@y.fr"
    long = M.subject("pre", "Crue", "fort", "mot " * 80)
    assert long.startswith("Pré-alerte - Crue - Niveau fort - ") and long.endswith("mot…") and len(long) <= 171


def test_prealerte_une_adresse_un_email(monkeypatch):
    mails = []
    monkeypatch.setattr(C, "send_email", lambda to, s, t, h, log, smtp=None, images=None: mails.append((to, s)) or True)
    z = {"code": "T", "name": "Crue et inondations", "effect": "demande", "threshold": 4, "score": 5, "level": "alert", "from": C._iso(NOW), "until": C._iso(NOW), "risks": ["flood"], "impacts": [], "area": "FR",
         "countries": ["FR"], "signal_id": "s1", "hits": [{"label": "Inondation", "points": 3, "items": [{"origin": "event", "label": "Le Gapeau déborde", "label_en": "The Gapeau overflows", "at": C._iso(NOW)}]}]}
    st = {"desk_alerts": {d: {"emails": ["a@x.fr"], "mode": "pick", "risks": ["flood"]} for d in ("d0", "d1", "d2")}}
    desks = [{"id": d, "code": d, "name": d} for d in ("d0", "d1", "d2")]
    assert C.notify_zones(DB(), {"id": "o", "name": "O"}, st, [z], desks, print) == 1
    assert mails == [(["a@x.fr"], "Pré-alerte - Crue et inondations - Niveau marqué - France : Le Gapeau déborde")]
    mails.clear()
    C.notify_zones(DB(), {"id": "o", "name": "O"}, {**st, "alert_lang": "en"}, [z], desks, print)
    assert mails[0][1].endswith("Marked level - France: The Gapeau overflows")
