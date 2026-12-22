"""v0.176 : fiche claire dans l'alerte événement, et mises à jour d'un incident déjà signalé."""
from datetime import timedelta

from test_alertes_evenements import DESKS, NOW, ST, ev
from veille import coordination, coordination_events as ce

ORG = {"id": "o1", "name": "Centre", "settings": ST}


class DB:
    def __init__(self, *signals):
        self.signals, self.patches, self.posts = list(signals), [], []

    def get(self, path):
        return DESKS if path.startswith("ops_desks") else self.signals

    def post(self, table, body):
        self.posts.append((table, body))
        return [{"id": "s9"}]

    def patch(self, path, body):
        self.patches.append((path, body))
        self.signals[0]["evidence"] = body["evidence"]


def signal(sev=3, status="new", **k):
    return {"id": "s1", "status": status, "created_at": (NOW - timedelta(hours=5)).isoformat(),
            "evidence": {"event_id": "e1", "severity": sev, "sources": 1, "desks": ["SUR"], **k}}


def run(db, *events):
    mails = []
    ce.run_org(db, ORG, events, NOW, lambda m: None, profile=coordination.desk_profile, lang_of=coordination.list_lang,
               new_token=lambda: ("t" * 40, "h"), site="https://angor.fr", verdicts={k: coordination.TXT[k]["verdicts"] for k in coordination.TXT},
               send=lambda to, subj, text, html, log, smtp=None, images=None: mails.append((to, subj, text)) or True)
    return mails


def test_aggravation_une_seule_fois():
    db, worse = DB(signal()), ev(1, sev=4, hours=5)
    (to, subj, text), = run(db, worse)
    assert to == ["sur@x.fr"] and subj == "Mise à jour d'alerte - Attaque / attentat - Niveau critique - aggravation : Attaque 1 (Lyon)"
    assert "Premier signalement : 18/12 08:00" in text and "retour.html" not in text
    assert run(db, worse) == [] and len(db.patches) == 1 and db.posts == []


def test_dementi_puis_plus_rien():
    db = DB(signal())
    assert "démenti : " in run(db, ev(1, hours=5, verified={"status": "false"}))[0][1]
    assert run(db, ev(1, sev=4, hours=5)) == []


def test_confirmation_et_silence():
    few, many = ({"independent": n, "kinds": ["presse"]} for n in (2, 3))
    assert run(DB(signal()), ev(1, hours=5, corroboration=few)) == []
    assert "confirmée (3 sources" in run(DB(signal()), ev(1, hours=5, corroboration=many))[0][2]
    assert run(DB(signal(sources=None)), ev(1, hours=5, corroboration=many)) == []        # alerte d'avant la v0.176
    assert run(DB(signal(status="ignored")), ev(1, sev=4, hours=5)) == []


def test_fiche_fusionnee_ni_repetee_ni_perdue():
    db = DB(signal())
    mails = run(db, ev(7, sev=4, merged=["e1"]))
    assert len(mails) == 1 and "Mise à jour" in mails[0][1] and db.posts == []


def test_fiche_claire():
    e = ev(1, sev=4, admiralty="D4", summary="Une explosion a touché la gare centrale.")
    subj, text, html = ce.content({"name": "C"}, e, DESKS[0], None, "fr", "https://angor.fr", {"fr": {}})
    assert subj == "Alerte - Attaque / attentat - Niveau critique - Attaque 1 (Lyon)"
    assert "Une explosion a touché" in text and "Fiabilité : source peu sûre · une seule source · à confirmer avant de décider" in text
    assert "#a8322a" in html and "18/12 12:00 (heure de Paris)" in text
    en = ce.content({"name": "C"}, ev(1, admiralty="A1", corroboration={"independent": 4}), DESKS[0], None, "en", "https://angor.fr", {"en": {}})[1]
    assert "Reliability: official or very reliable source · 4 independent sources" in en
