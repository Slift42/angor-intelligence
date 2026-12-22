"""v0.177 : bilan mensuel par plateau, sur option, une fois par mois."""
from datetime import datetime, timezone

from veille import coordination as C, coordination_mensuel as M

NOW = datetime(2027, 1, 2, 9, tzinfo=timezone.utc)
ST = {"monthly_review": True, "alert_emails": ["cellule@x.fr"], "desk_alerts": {"d1": {"emails": ["sur@x.fr"], "lang": "en"}}}


def sig(i, day, src="Alerte Angor", fam="Attaque / attentat", **ev):
    return {"id": f"s{i}", "source": src, "family": fam, "created_at": f"2026-{day}T10:00:00+00:00", "evidence": ev}


SIGS = [sig(i, f"12-{i + 1:02d}") for i in range(8)] + [sig(8, "12-20", "Anticipation · T", "Crue", outcome={"facts": {"status": "confirme"}}),
        sig(9, "11-10"), sig(10, "12-05", "Saisie manuelle")]
FB = [{"signal_id": f"s{i}", "desk_id": "d1", "verdict": v, "relevance": r} for i, (v, r) in enumerate(
    [("irrelevant", 2), ("irrelevant", 3), ("irrelevant", None), ("acted", 9), ("known", None), (None, None), (None, None), (None, None), ("acted", 8), ("acted", 7)])]


class DB:
    def __init__(self, st):
        self.st, self.patched = st, []

    def get(self, path):
        if path.startswith("ops_orgs"):
            return [{"settings": {**self.st, "autre": 1}}]
        return SIGS if path.startswith("ops_signals") else FB if path.startswith("ops_signal_feedback") else [{"id": "d1", "code": "SUR", "name": "Sûreté"}]

    def patch(self, path, body):
        self.patched.append(body)


def run(st, now=NOW):
    db, mails = DB(st), []
    n = M.run_org(db, {"id": "o", "name": "C", "settings": st}, now, lambda m: None, lists=C.all_lists, lang_of=C.list_lang, site=C.SITE, tr_en=C.to_en,
                  send=lambda to, s, t, h, log, smtp=None: mails.append((to, s, t, h)) or True)
    return n, mails, db


def test_une_fois_par_mois_et_sur_option():
    n, mails, db = run(ST)
    assert n == 2 and db.patched[0]["settings"]["monthly_done"] == "2026-12" and db.patched[0]["settings"]["autre"] == 1
    assert run({**ST, "monthly_done": "2026-12"})[0] == 0 and run({**ST, "monthly_review": False})[0] == 0
    assert run(ST, NOW.replace(day=12))[0] == 0 and run(ST, NOW.replace(hour=2))[0] == 0


def test_compteurs_du_plateau():
    start, end, _ = M.period(NOW)
    t = M.tally(SIGS, FB, "d1", start, end)
    assert (t["n"], t["evt"], t["answered"], t["irrelevant"], t["acted"], t["known"]) == (9, 8, 6, 3, 2, 1)     # novembre et saisie manuelle exclus
    assert t["grade"] == 5.5 and (t["facts_ok"], t["facts"]) == (1, 1) and t["weak"] == [("Attaque / attentat", 3, 5)]


def test_textes_et_langue():
    _, mails, _ = run(ST)
    fr, en = mails
    assert fr[1] == "[Angor] Bilan de décembre · liste générale" and "Aucune alerte en un mois" in fr[2]
    assert en[1] == "[Angor] December review · Sûreté" and "judged not relevant 3 times out of 5" in en[2] and "9 alert(s) sent, against 1 the month before" in en[2]
    assert "Attack / bombing" in en[2] and "coordination.html#analytics" in en[3]


def test_reglage_dans_le_back_office():
    js = open("docs/coordination-admin.js", encoding="utf-8").read()
    assert 'id="o-monthly"' in js and "monthly_review: $('#o-monthly').checked" in js
