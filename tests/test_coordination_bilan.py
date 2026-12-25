"""Bilan des anticipations, étape 2 (v0.70) : annoncé → arrivé → impact mesuré sur les KPI des plateaux."""
from datetime import datetime, timedelta, timezone

from veille import coordination_bilan as B
from veille import foresight_verif as fv

T0 = datetime(2026, 12, 5, 6, 0, tzinfo=timezone.utc)      # début de la période annoncée
T1 = T0 + timedelta(hours=24)
CREATED = T0 - timedelta(hours=18)
NOW = T1 + timedelta(hours=8)
iso = B._iso


def kpi(desk, base, peak=None, at=None, key="incoming", weeks=(0, 1, 2, 3), start=T0 - timedelta(hours=6), end=T1):
    """Demi-heures à `base` sur la période et les mêmes heures 1 à 3 semaines avant ; `peak` à `at` (période en cours)."""
    rows = []
    for w in weeks:
        t = start - timedelta(weeks=w)
        while t <= end - timedelta(weeks=w):
            v = peak if (w == 0 and at and t == at) else base
            rows.append({"desk_id": desk, "at": iso(t), key: v})
            t += timedelta(minutes=30)
    return rows


def sig(pattern="TEMPETE", impacts=({"desk": "HAB", "uplift": 60},), chain=None, effect="demande", **kw):
    ev = {"pattern": pattern, "until": iso(T1), "effect": effect, "impacts": list(impacts), "chain": chain, "auto": True}
    return {"id": "s1", "source": f"Anticipation · {pattern}", "nature": "prevision", "created_at": iso(CREATED),
            "expected_at": iso(T0), "evidence": {**ev, **kw}}


STORM = {"code": "TEMPETE", "window_h": 48, "indicators": [
    {"label": "Vigilance orange vent", "source": "event", "kind": "prevision", "categories": ["storm"], "min_severity": 3},
    {"label": "Tempête en cours", "source": "event", "kind": "fait", "categories": ["storm"], "min_severity": 2}]}


def test_hausse_mesuree_confirmee_avec_avance():
    peak_at = T0 + timedelta(hours=10)
    out = B.desk_outcome("demande", 60, kpi("d1", 40, 70, peak_at), T0, T1, CREATED)
    assert out["observed"] == 75 and out["ref"] == 40 and out["verdict"] == "confirme"
    assert out["lead_h"] == 28.0 and out["at"] == iso(peak_at)


def test_hausse_faible_ou_nulle_et_reference_absente():
    assert B.desk_outcome("demande", 60, kpi("d1", 40, 44, T0), T0, T1, CREATED)["verdict"] == "faible"    # +10 % < moitié de 60
    assert B.desk_outcome("demande", 10, kpi("d1", 40, 44, T0), T0, T1, CREATED)["verdict"] == "confirme"   # +10 % ≥ 10
    assert B.desk_outcome("demande", 60, kpi("d1", 40, 41, T0), T0, T1, CREATED)["verdict"] == "non"        # +2,5 %
    assert B.desk_outcome("demande", 60, kpi("d1", 40, 70, T0, weeks=(0,)), T0, T1, CREATED) is None       # pas d'historique


def test_faisceau_capacite_mesure_le_creux():
    out = B.desk_outcome("capacite", 30, kpi("d1", 60, 36, T0 + timedelta(hours=2), key="capacity"), T0, T1, CREATED)
    assert out["metric"] == "capacity" and out["observed"] == 40 and out["verdict"] == "confirme"


def test_trop_tot_puis_kpi_attendus_puis_bilan_sans_kpi():
    s = sig()
    assert B.assess(s, STORM, {"HAB": "d1"}, [], {}, [], {"FR"}, T1 + timedelta(hours=2)) is None   # fenêtre à peine close
    first = B.assess(s, STORM, {"HAB": "d1"}, [], {}, [], {"FR"}, NOW)   # v0.198 : faits écrits, KPI encore attendus
    assert first["kpi_pending"] and first["facts"]["status"] == "non"
    out = B.assess(s, STORM, {"HAB": "d1"}, [], {}, [], {"FR"}, T1 + timedelta(days=8))
    assert out["verdict"] == "sans_kpi" and out["desks"] == {"HAB": None} and out["facts"]["status"] == "non"


def test_faits_par_les_evenements_constates_pas_les_vigilances():
    events = [{"id": "v1", "source": "Meteoalarm", "title": "Vigilance orange vent", "category": "storm", "severity": 3,
               "date": iso(T0), "country": "FR", "lat": 45, "lon": 0},
              {"id": "e1", "source": "Sud Ouest", "title": "Tempête : toitures arrachées en Gironde", "category": "storm",
               "severity": 3, "date": iso(T0 + timedelta(hours=5)), "country": "FR", "lat": 44.8, "lon": -0.6},
              {"id": "e2", "source": "BBC", "title": "Storm in Spain", "category": "storm", "severity": 3,
               "date": iso(T0 + timedelta(hours=5)), "country": "ES", "lat": 40, "lon": -3}]
    out = B.facts_from_events(STORM, fv.observed(events), {"FR"}, T0, T1)
    assert out["status"] == "confirme" and [p["id"] for p in out["proofs"]] == ["e1"]
    assert out["first_at"] == iso(T0 + timedelta(hours=5))
    assert B.facts_from_events(STORM, fv.observed(events[:1]), {"FR"}, T0, T1)["status"] == "non"


def test_faits_par_le_registre_des_chaines():
    p = {"chain": "TEMPETE_HAB", "debut": T0.timestamp(), "fin": T1.timestamp(), "nom": "Bordeaux"}
    led = {"predictions": [dict(p, issue="confirmee", preuves=[{"titre": "Rafales à 140 km/h", "source": "AFP", "id": "x"}]),
                           dict(p, issue="non_confirmee", nom="Brest")]}
    out = B.facts_from_ledger("TEMPETE_HAB", led, T0, T1)
    assert out["status"] == "confirme" and out["proofs"][0]["title"] == "Rafales à 140 km/h" and out["places"] == ["Bordeaux"]
    assert B.facts_from_ledger("TEMPETE_HAB", {"predictions": [dict(p, issue=None)]}, T0, T1) is None   # pas encore vérifiée
    assert B.facts_from_ledger("AUTRE", led, T0, T1)["status"] == "inconnu"


def test_bilan_complet():
    rows = kpi("d1", 40, 80, T0 + timedelta(hours=3)) + kpi("d2", 20)
    s = sig(impacts=({"desk": "HAB", "uplift": 60}, {"desk": "AUTO", "uplift": 30}))
    out = B.assess(s, STORM, {"HAB": "d1", "AUTO": "d2"}, rows, {}, [], {"FR"}, NOW)
    assert out["verdict"] == "confirme" and out["desks"]["HAB"]["observed"] == 100 and out["desks"]["AUTO"]["verdict"] == "non"
    assert out["lead_h"] == 21.0 and out["from"] == iso(T0) and out["until"] == iso(T1)


def test_periode_par_defaut_sans_until():
    s = sig()
    del s["evidence"]["until"]
    assert B.window(s, {"window_h": 72}) == (T0, T0 + timedelta(hours=72))
    assert B.window(s, None) == (T0, T0 + timedelta(hours=48))


class FakeDb:
    def __init__(self, signals, kpi_rows):
        self.signals, self.kpi, self.patched, self.calls = signals, kpi_rows, [], []

    def get(self, path):
        self.calls.append(path)
        if path.startswith("ops_signals"):
            return self.signals
        if path.startswith("ops_patterns"):
            return [STORM]
        if path.startswith("ops_desks"):
            return [{"id": "d1", "code": "HAB"}]
        if path.startswith("ops_kpi_points"):
            return self.kpi
        return []

    def patch(self, path, body):
        self.patched.append((path, body))


def test_robot_ecrit_le_bilan_une_seule_fois():
    done = sig()
    done["id"], done["evidence"] = "s0", {**done["evidence"], "outcome": {"verdict": "non"}}
    manual = sig(pattern="TEMPETE")
    manual["id"] = "s2"
    other = {"id": "s3", "source": "Vigicrues", "nature": "prevision", "created_at": iso(CREATED), "evidence": None}
    db = FakeDb([done, sig(), manual, other], kpi("d1", 40, 70, T0))
    org = {"id": "o1", "name": "Centre", "settings": {"watch_countries": ["FR"]}}
    n = B.run_org(db, org, [], NOW, lambda *_: None, ledger={})
    assert n == 2 and [p for p, _ in db.patched] == ["ops_signals?id=eq.s1", "ops_signals?id=eq.s2"]
    body = db.patched[0][1]["evidence"]
    assert body["pattern"] == "TEMPETE" and body["outcome"]["desks"]["HAB"]["observed"] == 75
    assert sum(1 for c in db.calls if c.startswith("ops_kpi_points")) == 9   # 4 lectures par signal, et une pour savoir si des KPI existent
    assert sum("limit=1000" in c for c in db.calls if c.startswith("ops_kpi_points")) == 8
