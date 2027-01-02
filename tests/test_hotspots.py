"""Points chauds (v0.80, P0 n° 5) : au moins 3 familles de signaux indépendantes dans un pays en 48 h."""
import json
from datetime import datetime, timedelta, timezone

from veille import hotspots

NOW = datetime(2026, 12, 16, 12, tzinfo=timezone.utc)


def ev(i, cat, sev, iso="NG", h=5, **kw):
    return {"id": f"e{i}", "category": cat, "severity": sev, "country": iso, "date": (NOW - timedelta(hours=h)).isoformat(),
            "title": f"Titre {i}", **kw}


def test_trois_familles_font_un_point_chaud():
    evs = [ev(1, "attack", 3), ev(2, "infrastructure", 2), ev(3, "health", 3), ev(4, "attack", 2)]
    out = hotspots.compute(evs, {}, NOW)
    assert [h["iso"] for h in out] == ["NG"] and out[0]["n"] == 3
    assert [f["kind"] for f in out[0]["families"]] == ["securite", "sante", "infrastructures"]
    assert out[0]["families"][0]["top"]["id"] == "e1"


def test_un_seul_flux_qui_s_emballe_ne_suffit_pas():
    evs = [ev(i, "unrest", 3) for i in range(20)] + [ev(99, "cyber", 2)]
    assert hotspots.compute(evs, {}, NOW) == []


def test_fiches_ecartees_anciennes_ou_trop_faibles():
    evs = [ev(1, "attack", 3), ev(2, "storm", 2),                          # aléa de gravité 2 : ne compte pas
           ev(3, "health", 3, disputed={"title": "Démenti"}),              # démentie
           ev(4, "cyber", 2, h=60),                                       # hors des 48 h
           ev(5, "infrastructure", 2, verified={"status": "false"})]      # infirmée
    assert hotspots.compute(evs, {}, NOW) == []
    # trois fiches de sécurité de gravité 2 comptent comme une famille
    evs = [ev(i, "unrest", 2) for i in range(3)] + [ev(7, "cyber", 2), ev(8, "earthquake", 4)]
    assert hotspots.compute(evs, {}, NOW)[0]["n"] == 3


def test_avis_releve_et_chaine_de_risque(tmp_path):
    state = {"avis_journal": [{"iso": "PK", "src": "US State Dept", "from": 3, "to": 4, "dir": "up", "at": "2026-12-15T10:00:00+00:00"},
                              {"iso": "PK", "src": "FCDO", "from": 4, "to": 3, "dir": "down", "at": "2026-12-15T10:00:00+00:00"}]}
    (tmp_path / "chains_securite.json").write_text(json.dumps({"results": [
        {"code": "ESCALADE_VIOLENCE", "level": "prealerte", "points": [{"nom": "Karachi", "pays": "PK", "level": "prealerte"}]},
        {"code": "AUTRE", "level": "surveiller", "points": [{"nom": "Lahore", "pays": "PK"}]}]}), encoding="utf-8")
    out = hotspots.compute([ev(1, "terrorism", 4, iso="PK")], state, NOW, tmp_path)
    assert out[0]["iso"] == "PK" and [f["kind"] for f in out[0]["families"]] == ["securite", "avis", "chaine"]
    avis = out[0]["families"][1]
    assert avis["top"] == {"source": "US State Dept", "from": 3, "to": 4} and avis["n"] == 1
    assert out[0]["families"][2]["top"] == {"code": "ESCALADE_VIOLENCE", "place": "Karachi"}
    # avis abaissé seulement, ou trop ancien : rien
    old = {"avis_journal": [{"iso": "PK", "src": "US", "from": 3, "to": 4, "dir": "up", "at": "2026-12-01T10:00:00+00:00"}]}
    assert hotspots.compute([ev(1, "terrorism", 4, iso="PK")], old, NOW, tmp_path) == []


def test_classement_et_plafond():
    evs = []
    for k, iso in enumerate(["AA", "BB"]):
        evs += [ev(f"{iso}1", "attack", 4, iso=iso), ev(f"{iso}2", "cyber", 2, iso=iso), ev(f"{iso}3", "flood", 3, iso=iso)]
    evs += [ev("BB4", "health", 3, iso="BB")]
    out = hotspots.compute(evs, {}, NOW)
    assert [h["iso"] for h in out] == ["BB", "AA"]   # 4 familles avant 3
