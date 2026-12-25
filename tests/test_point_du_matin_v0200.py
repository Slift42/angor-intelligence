"""v0.200 : point du matin d'un plateau (pré-alertes sans retour, scénarios à surveiller), un e-mail par jour au plus."""
from datetime import datetime, timedelta, timezone

from veille import coordination as C
from veille import coordination_matin as M

NOW = datetime(2026, 12, 28, 6, 30, tzinfo=timezone.utc)   # 7 h 30 à Paris
DESKS = [{"id": "d1", "code": "HAB", "name": "Habitation Bretagne"}, {"id": "d2", "code": "AUTO", "name": "Auto"}]
ST = {"desk_alerts": {"d1": {"emails": ["hab@exemple.org"], "mode": "auto", "impact": True, "countries": ["FR-BRE"], "digest": True}, "d2": {"emails": ["auto@exemple.org"]}}}


def _sig(i, h, **k):
    return {"id": i, "title": f"Pic attendu : Crue {i} · France", "source": "Anticipation · CRUE", "status": "watch", "created_at": C._iso(NOW - timedelta(hours=h)), **k}


def _zone(score, fr, country="FR"):
    return {"country": country, "countries": [country], "fr": fr, "lat": 48, "lon": -4, "score": score, "threshold": 4, "level": "watch", "from": C._iso(NOW), "until": C._iso(NOW),
            "impacts": [{"desk_id": "d1", "uplift": 60}], "hits": [{"label": "Vigilance", "items": [{"origin": "event", "label": "Vigilance orange dans le Finistère", "label_en": "Orange warning in Finistère"}]}]}


def _res(code, zones, level="watch"):
    return {"code": code, "name": "Tempête, vent violent, orages", "level": level, "score": zones[0]["score"], "threshold": 4, "effect": "demande", "risks": ["storm"], "impacts": [], "hits": [], "zones": zones}


class Db:
    def __init__(self, fb):
        self.fb, self.patched = fb, []

    def get(self, path):
        return self.fb if path.startswith("ops_signal_feedback") else [{"settings": {**ST, "autre": 1}}]

    def patch(self, path, body):
        self.patched.append(body["settings"])


def _run(st, results, signals, fb, now=NOW):
    db, sent = Db(fb), []
    n = M.run_org(db, {"id": "o", "name": "Centre"}, st, results, signals, DESKS, now, lambda *_: None,
                  send=lambda to, s, t, h, log: sent.append((to, s, t, h)) or True, lang_of=C.list_lang, site=C.SITE)
    return n, sent, db


def test_un_seul_email_avec_les_deux_rubriques():
    signals = [_sig("a", 20), _sig("b", 30), _sig("c", 100), _sig("d", 2), _sig("e", 20, status="ignored")]
    fb = [{"signal_id": i, "desk_id": "d1", "verdict": None} for i in "acde"] + [{"signal_id": "b", "desk_id": "d1", "verdict": "known"}]
    res = [_res("TEMPETE", [_zone(3.2, ["FR-HDF"]), _zone(2.8, ["FR-BRE"])]), _res("CRUE", [_zone(2, ["FR-BRE"])]), _res("FROID", [_zone(5, ["FR-BRE"])], "alert")]
    n, sent, db = _run(ST, res, signals, fb)
    assert n == 1 and sent[0][0] == ["hab@exemple.org"]
    _to, subject, text, html = sent[0]
    assert "1 sans retour · 1 à surveiller" in subject and "Crue a" in text
    assert all(x not in text for x in ("Crue b", "Crue c", "Crue d", "Crue e"))   # répondue, trop ancienne, trop récente, écartée
    assert "70 % du seuil" in text and "80 %" not in text                         # la zone de Lille n'est pas dans son périmètre
    assert "prealerte.html?s=a" in html and "Finistère" in html
    assert db.patched == [{**ST, "autre": 1, "digest_done": "2026-12-28"}]        # réglages relus, rien d'écrasé


def test_silence_et_horaires():
    assert _run(ST, [], [], [])[0] == 0 and not _run(ST, [], [], [])[1]           # rien à dire : pas d'e-mail
    res = [_res("TEMPETE", [_zone(3, ["FR-BRE"])])]
    assert _run({**ST, "digest_done": "2026-12-28"}, res, [], [])[0] == 0
    for h in (5, 13):
        assert _run(ST, res, [], [], NOW.replace(hour=h - 1, minute=0))[2].patched == []
    off = {"desk_alerts": {"d1": {"emails": ["hab@exemple.org"]}}}
    assert _run(off, res, [], [])[2].patched == []                                # désactivé par défaut


def test_liste_generale_en_anglais():
    st = {"daily_digest": True, "alert_emails": ["ops@exemple.org"], "alert_lang": "en"}
    _n, sent, _db = _run(st, [_res("TEMPETE", [_zone(3, ["FR-HDF"])])], [_sig("a", 20)], [{"signal_id": "a", "desk_id": None, "verdict": None}])
    _to, subject, text, _h = sent[0]
    assert "Morning update · general list" in subject and "Orange warning" in text and "Tempête" not in text and "Pic attendu" not in text
    print(text)
