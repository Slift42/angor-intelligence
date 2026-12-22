"""File de validation de l'analyste (v0.92, P0 n° 17) : décisions enregistrées en ligne par un administrateur,
appliquées et publiées par le robot à la collecte suivante ; file des fiches graves récentes sans décision, pré-triée."""
from pathlib import Path

from veille import analyste

APP = Path("docs/app-textes.js").read_text(encoding="utf-8") + Path("docs/app.js").read_text(encoding="utf-8")
SQL = Path("supabase/coordination.sql").read_text(encoding="utf-8")


class Db:
    def __init__(self, rows=None, fail=None):
        self.rows, self.fail, self.paths = rows or [], fail, []

    def get(self, path):
        self.paths.append(path)
        if self.fail:
            raise self.fail
        return self.rows


def test_decisions_en_ligne_au_format_de_verified_json():
    db = Db([{"event_id": "e1", "status": "verified", "note": "AFP", "decided_at": "2026-12-16T10:00:00Z"},
             {"event_id": "e2", "status": "corrected", "severity": 3, "category": "unrest", "note": None,
              "decided_at": "2026-12-16T11:00:00Z"},
             {"event_id": "e3", "status": "nimporte", "decided_at": "2026-12-16T11:00:00Z"}])
    out = analyste.remote({}, base=db)
    assert out == {"e1": {"status": "verified", "note": "AFP", "date": "2026-12-16"},
                   "e2": {"status": "corrected", "note": "", "date": "2026-12-16", "severity": 3, "category": "unrest"}}
    assert db.paths[0].startswith("analyst_verdicts?select=event_id,status")


def test_en_ligne_prioritaire_et_hors_ligne_rien():
    logs = []
    merged = analyste.merge({"e1": {"status": "false"}, "e9": {"status": "verified"}}, {"e1": {"status": "verified"}}, logs.append)
    assert merged == {"e1": {"status": "verified"}, "e9": {"status": "verified"}} and logs
    assert analyste.merge({"a": 1}, {}) == {"a": 1}
    assert analyste.remote({}) == {}                                   # robot hors ligne : aucune lecture
    assert analyste.remote({}, base=Db(fail=ConnectionError("x")), log=logs.append) == {}


def test_table_reservee_aux_administrateurs():
    assert "create table if not exists public.analyst_verdicts" in SQL
    assert "revoke all on public.analyst_verdicts from anon, authenticated" in SQL
    assert "using (private.is_admin()) with check (private.is_admin())" in SQL


def test_file_dans_la_carte():
    assert "function queueItems()" in APP and "function openQueue()" in APP and "AQ_TARGET_H = { 4: 2, 3: 6 }" in APP
    assert "(e.severity >= 3 || (e.relu_ia && e.relu_ia.doute)) && e._t >= since" in APP and "!decisionOf(e.id)" in APP
    assert ".sort((a, b) => a.corro - b.corro || b.e.severity - a.e.severity || b.ageH - a.ageH)" in APP   # moins recoupées d'abord
    assert "analyst_verdicts?on_conflict=event_id" in APP and "canSaveOnline()" in APP
    for k in ("aq_title", "aq_btn", "aq_empty", "aq_hint", "aq_stats", "aq_late", "aq_sugg", "aq_remote", "aq_remote_fail"):
        assert APP.count(f" {k}: ") == 2, k
