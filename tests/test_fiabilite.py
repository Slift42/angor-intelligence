"""Page « Fiabilité mesurée » (v0.82, plan qualité P0 n° 7) : veille/fiabilite.py."""
from datetime import datetime, timezone
from pathlib import Path

from veille import fiabilite

NOW = datetime(2026, 12, 16, 10, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[1]


def _bilan():
    return {
        "total": {"pre": 12, "pre_ok": 9, "manques": 3, "non_verifiables": 2},
        "chaines": {
            "emeutes": {"pre": 10, "pre_ok": 8, "precision": 0.8, "detection": 0.6, "competence": 0.2, "manques": 2,
                        "validee": True, "non_verifiables": 1},
            "crues": {"pre": 2, "pre_ok": 1, "precision": 0.5, "detection": None, "competence": None, "manques": 1,
                      "validee": False, "non_verifiables": 1},
        },
        "confirmees": [{"nom_chaine": "Émeutes", "point": "Lyon", "pays": "FR", "debut": "2026-12-10T00:00:00+00:00",
                        "niveau": "prealerte", "preuves": [{"titre": "Heurts à Lyon"}], "id": "x", "humain": False}] * 12,
        "non_confirmees": [],
        "manques": [{"nom_chaine": "Crues", "point": "Nîmes", "titre": "Inondation à Nîmes", "date": "2026-12-12T00:00:00+00:00"}],
    }


def test_payload_totaux_et_chaines():
    p = fiabilite.payload(_bilan(), {"emeutes": "Émeutes"}, [], NOW)
    assert p["total"] == {"pre": 12, "pre_ok": 9, "non_verifiables": 2, "precision": 0.75, "manques": 3}
    assert [r["code"] for r in p["chaines"]] == ["emeutes", "crues"]   # chaînes mesurables d'abord
    em, cr = p["chaines"]
    assert em["nom"] == "Émeutes" and em["mesure"] and em["validee"]
    assert cr["nom"] == "crues" and not cr["mesure"]                    # 2 < 8 : trop tôt pour conclure
    assert len(p["confirmees"]) == fiabilite.EXAMPLES                   # exemples plafonnés
    assert "id" not in p["confirmees"][0] and p["confirmees"][0]["preuves"][0]["titre"] == "Heurts à Lyon"


def test_payload_vide_sans_erreur():
    p = fiabilite.payload(None, {}, None, NOW)
    assert p["total"]["pre"] == 0 and p["total"]["precision"] is None and p["chaines"] == []
    assert p["sources"] == {"suivies": 0, "penalisees": 0, "renforcees": 0}


def test_sources_penalisees_et_renforcees():
    sq = [{"key": "a", "n": 10, "weight": 0.6}, {"key": "b", "n": 10, "weight": 1.2},
          {"key": "c", "decisions": 6, "adjust": 1},                    # lettre abaissée par l'analyste
          {"key": "d", "decisions": 9, "adjust": -1, "n": 4, "weight": 1},
          {"key": "e", "n": 0, "decisions": 0}]                          # jamais évaluée : non comptée
    s = fiabilite.payload({}, {}, sq, NOW)["sources"]
    assert s == {"suivies": 4, "penalisees": 2, "renforcees": 2}


def test_write_publie_vs_fiab(monkeypatch):
    seen = {}
    monkeypatch.setattr(fiabilite.publish, "write_js", lambda name, var, data: seen.update(name=name, var=var, data=data))
    fiabilite.write(_bilan(), {}, [], NOW)
    assert seen["name"] == "fiabilite.js" and seen["var"] == "VS_FIAB" and seen["data"]["total"]["pre"] == 12


def test_write_jamais_bloquant(monkeypatch):
    def boom(*a):
        raise OSError("disque plein")
    monkeypatch.setattr(fiabilite.publish, "write_js", boom)
    logs = []
    fiabilite.write(_bilan(), {}, [], NOW, logs.append)
    assert logs and "sautée" in logs[0]


def test_page_privee_et_chargee_par_le_coffre():
    html = (ROOT / "docs" / "fiabilite.html").read_text(encoding="utf-8")
    assert 'data-need="fiabilite.js"' in html and "fiabilite.js?v=" in html
    from veille import vault
    assert "fiabilite.js" not in vault.PUBLIC    # réservé aux comptes validés tant que Stef ne l'a pas relu
