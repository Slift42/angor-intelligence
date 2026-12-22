"""Vie d'une situation (v0.93, plan P0 n° 18) : une chronologie de crise garde son identifiant d'une collecte à l'autre,
note ses mises à jour (incidents, gravité, tendance, statut), passe d'active à apaisée puis terminée, et reçoit un bilan."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

from veille import crises

T0 = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)


def ev(i, hours, sev=2, lat=6.5):
    d = (T0 + timedelta(hours=hours)).isoformat()
    return {"id": f"e{i}", "title": f"Heurts n° {i} à Lagos", "category": "unrest", "severity": sev, "date": d, "country": "NG",
            "lat": lat, "lon": 3.4, "place": "Lagos", "confidence": "high", "tags": [], "sources": [{"name": f"S{i}"}]}


def run(events, now, store):
    return crises.build(events, now, store=store)


def test_premier_passage_sans_mise_a_jour_puis_identifiant_stable_et_nouveaux_incidents():
    store = {}
    evs = [ev(1, 0), ev(2, 20), ev(3, 30)]
    c1 = run(evs, T0 + timedelta(hours=31), store)[0]
    assert c1["updates"] == [] and c1["status"] == "active" and c1["updated"] == c1["last"]
    evs = [ev(0, -10)] + evs + [ev(4, 40, sev=3)]          # un incident plus ancien rejoint : l'empreinte change
    c2 = run(evs, T0 + timedelta(hours=41), store)[0]
    assert c2["id"] == c1["id"]                              # reconnue par ses incidents en commun
    kinds = [u["kind"] for u in c2["updates"]]
    assert kinds == ["severity", "incidents"]                # la plus récente d'abord, groupées par passage
    inc = c2["updates"][1]
    assert inc["fr"].startswith("+2 incident(s), 5 au total.") and "Heurts n° 4" in inc["fr"] and inc["en"].startswith("+2")
    assert c2["updates"][0]["fr"] == "Gravité en hausse : 2/4 → 3/4."
    assert run(evs, T0 + timedelta(hours=42), store)[0]["updates"] == c2["updates"]    # rien de neuf : rien d'ajouté


def test_apaisee_puis_reprise_puis_terminee_avec_bilan():
    store = {}
    evs = [ev(1, 0), ev(2, 20), ev(3, 30)]
    run(evs, T0 + timedelta(hours=31), store)
    calm = run(evs, T0 + timedelta(hours=30 + 50), store)[0]
    assert calm["status"] == "calmed" and calm["updates"][0]["fr"] == "Statut : apaisée."
    evs.append(ev(4, 90))                                    # 60 h après le dernier : même chronologie, qui repart
    back = run(evs, T0 + timedelta(hours=91), store)[0]
    assert back["status"] == "active" and back["id"] == calm["id"]
    assert back["updates"][0]["kind"] == "status" and "incidents" in [u["kind"] for u in back["updates"][:4]]
    assert back["updates"][0]["fr"] == "Reprise : nouveaux incidents après une accalmie."
    end = run(evs, T0 + timedelta(hours=90) + timedelta(days=8), store)[0]
    assert end["status"] == "ended" and end["updates"][0]["fr"] == "Statut : terminée."
    assert end["bilan_fr"].startswith("Terminée : aucun nouvel incident depuis le 05/12. Bilan : 4 incidents sur 5 jour(s) (du 01/12 au 05/12)")
    assert "Lagos" in end["bilan_fr"] and end["bilan_en"].startswith("Ended:")
    assert "bilan_fr" not in back                            # bilan seulement une fois terminée


def test_memoire_sans_donnee_personnelle_et_purgee():
    store = {}
    run([ev(1, 0), ev(2, 20), ev(3, 30)], T0 + timedelta(hours=31), store)
    mem = store["crisis_life"]
    assert set(next(iter(mem.values()))) == {"events", "n", "max", "status", "trend", "updates", "seen", "since"}
    run([], T0 + timedelta(days=60), store)
    assert store["crisis_life"] == {}


def test_carte_affiche_statut_mises_a_jour_et_bilan():
    app = Path("docs/app-textes.js").read_text(encoding="utf-8") + Path("docs/app.js").read_text(encoding="utf-8")
    for k in ("why_crisis_upd", "why_crisis_end", "cr_upd_title", "cr_bilan", "cr_tracked", "cr_upd_last", "cr_st", "status_ended"):
        assert app.count(f" {k}: ") == 2, k
    assert "c.status === 'ended' && (c.bilan_fr || c.bilan_en)" in app and 'class="cr-updates"' in app
    assert ".trend.t-ended" in Path("docs/app.css").read_text(encoding="utf-8")
