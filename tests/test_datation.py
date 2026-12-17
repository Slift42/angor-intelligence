"""Date de l'incident, pas de l'article (v0.123) : lecture du texte, recoupement avec l'IA, fiches de presse."""
from datetime import date, datetime, timezone

from veille import ai, datation, dedupe, press

PUB = datetime(2026, 12, 17, 6, 0, tzinfo=timezone.utc)   # jeudi 17 décembre 2026


def hint(text, pub=PUB):
    return datation.from_text(text, pub)


def test_date_ecrite_multilingue():
    assert hint("Gunman opened fire on Dec. 11 during evening prayers")[:2] == (date(2026, 12, 11), "ecrite")
    assert hint("Fusillade le 11 décembre à Marseille")[0] == date(2026, 12, 11)
    assert hint("Ataque el 14 de diciembre en Cali")[0] == date(2026, 12, 14)
    assert hint("Explosão em 9 de dezembro no Rio")[0] == date(2026, 12, 9)
    assert hint("Anschlag am 12. Dezember in Berlin")[0] == date(2026, 12, 12)
    assert hint("Attack on November 30, 2026")[0] == date(2026, 11, 30)


def test_annee_deduite_et_bornes():
    jan = datetime(2027, 1, 3, tzinfo=timezone.utc)
    assert hint("Riot on 28 December", jan)[0] == date(2026, 12, 28)      # l'année précédente, pas un 28/12/2027
    d, nature, snip = hint("Trial over the 3 December 2024 attack")       # plus de 60 jours : fait ancien, pas une date
    assert d is None and nature == "vague"
    assert hint("Strike from Dec 20")[0] is None or hint("Strike from Dec 20")[0] <= date(2026, 12, 18)


def test_reperes_relatifs():
    assert hint("Explosion yesterday in Lagos")[0] == date(2026, 12, 16)
    assert hint("Une attaque a eu lieu hier soir")[0] == date(2026, 12, 16)
    assert hint("Police shot a man on Monday")[0] == date(2026, 12, 14)
    assert hint("Ataque el martes en Quito")[0] == date(2026, 12, 15)
    assert hint("Strike to begin Monday")[0] is None                        # annonce : relève de l'agenda
    assert hint("Grève prévue jeudi à la SNCF")[0] is None
    assert hint("Funeral held for victims of last week's attack")[1] == "vague"


def test_pieges():
    assert hint("5 out of 10 passengers injured")[0] is None
    assert hint("Two dead in fire")[0] is None
    assert hint("Toll may be higher, officials say")[0] is None


def test_recoupement_texte_ia():
    d = datation.decide(PUB, hint("Shooting on Dec. 11 at a mosque"), "2026-12-11")
    assert d["day"] == date(2026, 12, 11) and d["basis"] == "recoupee" and d["late"] and not d["check"]
    d = datation.decide(PUB, hint("Shooting on Dec. 11 at a mosque"), "2026-12-15")   # désaccord : le texte écrit l'emporte
    assert d["day"] == date(2026, 12, 11) and d["check"]
    d = datation.decide(PUB, hint("Milwaukee Shooting: One Dead and One Wounded at a Mosque"), "2026-12-11")
    assert d["day"] == date(2026, 12, 11) and d["basis"] == "ia"
    d = datation.decide(PUB, hint("Two dead in fire"), "2027-01-02")                   # IA hors bornes : ignorée
    assert d["day"] == date(2026, 12, 17) and d["basis"] == "article" and not d["late"]


def test_fiche_ia_valide_event_date():
    assert ai.fiche({"category": "attack", "event_date": "2026-12-11"})["event_date"] == "2026-12-11"
    assert ai.fiche({"category": "attack", "event_date": "11/12"})["event_date"] is None
    assert '"event_date"' in ai.SYSTEM


def _item(title, pub, snippet=""):
    return {"title": title, "url": "https://example.org/" + str(abs(hash(title))), "outlet": "The New York Times",
            "date": pub, "country_hint": "US", "snippet": snippet}


def test_fiche_presse_datee_a_l_incident(monkeypatch):
    """Le cas de la capture : article du NYT publié le 17 pour une fusillade du 11 → la fiche est du 11."""
    loc = {"country": "US", "place": "Milwaukee", "lat": 43.04, "lon": -87.91, "precision": "city"}
    monkeypatch.setattr(press, "gazetteer", lambda *a, **k: None)
    monkeypatch.setattr(press, "refine_location", lambda *a, **k: loc)
    monkeypatch.setattr(press, "ai_location", lambda *a, **k: loc)
    title = "Milwaukee Shooting: One Dead and One Wounded at a Mosque"
    fiche = {"relevant": True, "physical": True, "category": "attack", "severity": 3, "country": "US", "place": "Milwaukee",
             "summary_en": "A gunman opened fire at a mosque.", "event_date": "2026-12-11"}
    logs = []
    events, news, _ = press.build([_item(title, PUB, "The gunman opened fire on Dec. 11")], [], {}, logs.append, PUB,
                                  ai_results={title: fiche})
    (ev,) = events
    assert ev["date"].startswith("2026-12-11") and ev["start"].startswith("2026-12-11")
    assert ev["reported"].startswith("2026-12-17")
    assert ev["dating"]["basis"] == "recoupee" and ev["dating"]["late"]
    assert news[0]["event_date"] == "2026-12-11" and news[0]["late"]
    assert news[0]["date"].startswith("2026-12-17")       # le Fil garde la date de l'article
    assert any("Datation : 1 article(s) redaté(s)" in m for m in logs)


def test_meme_incident_regroupe_malgre_publication_tardive(monkeypatch):
    loc = {"country": "US", "place": "Milwaukee", "lat": 43.04, "lon": -87.91, "precision": "city"}
    monkeypatch.setattr(press, "gazetteer", lambda *a, **k: None)
    monkeypatch.setattr(press, "refine_location", lambda *a, **k: loc)
    monkeypatch.setattr(press, "ai_location", lambda *a, **k: loc)
    early = datetime(2026, 12, 11, 22, tzinfo=timezone.utc)
    t1, t2 = "Shooting at Milwaukee mosque leaves one dead", "Milwaukee mosque shooting: what we know"
    base = {"relevant": True, "physical": True, "category": "attack", "severity": 3, "country": "US", "place": "Milwaukee"}
    events, _, _ = press.build([_item(t1, early), _item(t2, PUB, "The attack on Dec. 11 killed one")], [], {},
                               lambda m: None, PUB, ai_results={t1: dict(base), t2: dict(base, event_date="2026-12-11")})
    (ev,) = events                                        # un seul incident, deux sources
    assert len(ev["sources"]) == 2
    assert ev["start"].startswith("2026-12-11T22") and ev["reported"].startswith("2026-12-17")
    assert not ev["dating"].get("late")                   # une source est contemporaine du fait


def test_fusion_garde_la_derniere_publication():
    a = {"id": "a", "date": "2026-12-11T22:00:00Z", "reported": "2026-12-11T22:00:00Z", "sources": [], "severity": 3,
         "dating": {"basis": "article"}}
    b = {"id": "b", "date": "2026-12-11T12:00:00Z", "reported": "2026-12-17T06:00:00Z", "sources": [], "severity": 3,
         "dating": {"basis": "texte", "late": True}}
    m = dedupe._combine([b, a])
    assert m["reported"] == "2026-12-17T06:00:00Z" and m["date"] == "2026-12-11T22:00:00Z"
    assert not m["dating"].get("late")


def test_date_affichee_dans_la_carte():
    js = open("docs/app.js", encoding="utf-8").read()
    assert "const when = e => lateRep(e)" in js and "reported_ago" in js
    assert "esc(ago(e.date))" not in js.replace("(${esc(ago(e.date))})", "")


def test_fuseaux_horaires():
    from datetime import timedelta
    pub = datetime(2026, 12, 17, 0, 30, tzinfo=timezone(timedelta(hours=1)))   # 16/12 23:30 UTC
    d = datation.decide(pub, hint("Two dead in fire", pub), None)
    assert d["day"] == date(2026, 12, 16)
    assert datation.incident_dt(pub, d["day"]) == pub
