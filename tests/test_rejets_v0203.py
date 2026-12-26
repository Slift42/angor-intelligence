"""v0.203 : incidents rejetés à tort. Les 80 derniers rejets de production du 26/12/2026, relus à la main (tests/rejets_2026-12-26.json)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from veille import press, triage

NOW = datetime(2026, 12, 26, tzinfo=timezone.utc)
ROWS = json.loads((Path(__file__).parent / "rejets_2026-12-26.json").read_text(encoding="utf-8"))


def _ev(r, **kw):
    return {"id": "x", "title": r["titre"], "title_en": r["titre_en"], "category": r["categorie"], "tags": ["press"] + ["ai"] * r["ia"],
            "physical": bool(r["ia"]), "lat": 1, "lon": 1, "date": NOW.isoformat(), **kw}


def test_incidents_rejetes_a_tort_retrouves_sans_rouvrir_la_porte_au_bruit():
    utiles = [r for r in ROWS if r["garder"]]
    bruit = [r for r in ROWS if not r["garder"]]
    ok = lambda r: triage.verdict(_ev(r), NOW)[0] == "ok"   # noqa: E731
    assert len(utiles) >= 30 and sum(map(ok, utiles)) == len(utiles)      # 0 sur 33 avant la v0.203
    assert sum(map(ok, bruit)) <= 1


def test_seconde_lecture_exige_deux_accords():
    r = {"titre": "Të shtëna me armë zjarri në Velipojë", "titre_en": "Gunfire in Velipoja, one wounded", "categorie": "crime", "ia": 1}
    assert triage.verdict(_ev(r), NOW) == ("ok", triage.SECOND)
    assert triage.verdict(_ev(r, physical=None), NOW)[0] == "noise"          # l'IA n'a pas confirmé le fait
    assert triage.verdict(_ev(r, title_en="Man insulted in Velipoja"), NOW)[0] == "noise"     # les règles ne confirment pas
    # un motif positif (procès, sport…) n'est jamais revu
    trial = {"titre": "Trial of the Paris gunman opens", "titre_en": "Shooting in Paris kills five", "categorie": "attack", "ia": 1}
    assert triage.verdict(_ev(trial), NOW)[0] != "ok"


def test_funerailles_cible_ou_suite():
    assert press.not_incident("Pakistan Funeral Blast Kills 13, Injures Dozens in Khyber", "terrorism") is None
    assert press.not_incident("Thousands attend funeral of man killed in Dublin attack", "attack")
