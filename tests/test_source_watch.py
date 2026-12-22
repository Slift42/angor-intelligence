"""Veille des sources (v0.78, plan qualité P0 n° 4) : sources jamais réussies, en échec, vides ou muettes."""
from datetime import datetime, timedelta, timezone

from veille import source_watch as sw

NOW = datetime(2026, 12, 21, 8, tzinfo=timezone.utc)   # un lundi, 8 h UTC


def iso(days=0, hours=0):
    return (NOW - timedelta(days=days, hours=hours)).isoformat()


def st(**kw):
    return {"id": "src", "name": "Source", "ok": True, "count": 5, "error": None, **kw}


def test_track_jours_productifs_et_fenetre():
    s = {}
    sw.track(s, 0, NOW - timedelta(days=70))
    assert s["first_attempt"] and "last_nonempty" not in s       # rien produit : pas de jour productif
    sw.track(s, 4, NOW - timedelta(days=65))
    sw.track(s, 2, NOW - timedelta(days=1))
    sw.track(s, 3, NOW - timedelta(days=1, hours=-1))            # même jour : compté une fois
    sw.track(s, 7, NOW)
    assert s["produced_days"] == ["2026-12-20", "2026-12-21"]    # plus de 60 jours : oublié
    assert s["last_nonempty"] == NOW.isoformat()
    sw.track(s, 9, NOW, ok=False)                                # un échec ne compte jamais comme production
    assert s["produced_days"] == ["2026-12-20", "2026-12-21"]


def test_trop_tot_pour_juger_et_source_saine():
    assert sw.assess(st(), NOW) is None                                          # suivi pas encore commencé
    assert sw.assess(st(first_attempt=iso(hours=5), last_success=None, ok=False, error="Timeout"), NOW) is None
    assert sw.assess(st(first_attempt=iso(1), last_success=iso(), last_nonempty=iso()), NOW) is None
    assert sw.assess(st(first_attempt=iso(2), last_success=iso(), count=0), NOW) is None   # vide depuis 2 j : on attend


def test_jamais_reussie_et_identifiants_manquants():
    w = sw.assess(st(first_attempt=iso(4), ok=False, error="HTTPError: 404 Not Found"), NOW)
    assert w["state"] == "never" and w["days"] == 4 and "404" in w["reason"]
    w = sw.assess(st(first_attempt=iso(9), ok=False, error="Identifiants manquants : ACLED_KEY"), NOW)
    assert w["state"] == "config" and "ACLED_KEY" in w["reason"]


def test_en_echec_depuis_trois_jours():
    w = sw.assess(st(first_attempt=iso(30), last_success=iso(3, 2), last_nonempty=iso(3, 2), ok=False,
                     error="ReadTimeout", paused=True), NOW)
    assert w["state"] == "failing" and w["days"] == 3 and "ReadTimeout" in w["reason"]
    assert sw.assess(st(first_attempt=iso(30), last_success=iso(2), last_nonempty=iso(2), ok=False), NOW) is None


def test_repond_mais_ne_produit_jamais_rien():
    w = sw.assess(st(first_attempt=iso(5), last_success=iso(), count=0), NOW)
    assert w["state"] == "empty" and w["days"] == 5


def test_muette_alors_qu_elle_produisait_chaque_jour():
    days = [(NOW - timedelta(days=d)).strftime("%Y-%m-%d") for d in range(4, 40)]
    s = st(first_attempt=iso(40), last_success=iso(), last_nonempty=iso(4), produced_days=days, count=0)
    assert sw.silent_after(s, NOW) == 3
    w = sw.assess(s, NOW)
    assert w["state"] == "silent" and w["days"] == 4 and "36 jour(s)" in w["reason"]


def test_source_rare_pas_signalee_a_tort():
    # 4 jours productifs en 60 jours : intervalle habituel ≈ 13 j → muette seulement après 39 j
    days = ["2026-10-25", "2026-11-10", "2026-11-26", "2026-12-12"]
    s = st(first_attempt=iso(90), last_success=iso(), last_nonempty=iso(9), produced_days=days, count=0)
    assert sw.silent_after(s, NOW) == 39
    assert sw.assess(s, NOW) is None
    # alertes saisonnières (cyclones, tsunamis) : jamais vides ou muettes, mais toujours signalées en échec
    assert sw.assess(st(id="tsunami_ptwc", first_attempt=iso(30), last_success=iso(), count=0), NOW) is None
    w = sw.assess(st(id="tsunami_ptwc", first_attempt=iso(30), last_success=iso(5), ok=False), NOW)
    assert w["state"] == "failing"


def test_indicateurs_jamais_charges_ou_perimes():
    cache = {"fetched": {"imf": iso(2), "wgi": iso(100), "ecb": iso(1), "unhcr": iso(10)},
             "failed": {"wfp": iso(hours=3)}}
    out = {p["id"]: p for p in sw.indicators_health(cache, NOW)}
    assert set(out) == {"indicateurs:wfp", "indicateurs:wgi"}
    assert out["indicateurs:wfp"]["state"] == "never" and "PAM" in out["indicateurs:wfp"]["name"]
    assert out["indicateurs:wgi"]["state"] == "failing" and out["indicateurs:wgi"]["days"] == 100


def test_apply_marque_les_lignes_et_trie():
    statuses = {
        "ok": st(id="ok", first_attempt=iso(10), last_success=iso(), last_nonempty=iso()),
        "mort": st(id="mort", name="Mort", first_attempt=iso(6), ok=False, error="404"),
        "vide": st(id="vide", name="Vide", first_attempt=iso(8), last_success=iso(), count=0),
        "gueri": st(id="gueri", first_attempt=iso(10), last_success=iso(), last_nonempty=iso(), watch={"state": "silent"}),
    }
    out = sw.apply(statuses, NOW, {"fetched": {k: iso() for k in sw.INDICATORS}})
    assert [p["id"] for p in out] == ["mort", "vide"]
    assert statuses["mort"]["watch"]["state"] == "never" and "watch" not in statuses["gueri"]
    assert "2 source(s) à examiner" in sw.summary(out) and "1 n'a jamais réussi" in sw.summary(out)
    assert sw.summary([]) == "toutes les sources répondent et produisent"


def test_message_du_lundi_une_fois_par_semaine():
    sent, state = [], {}
    probs = [{"id": "mort", "name": "Mort", "state": "never", "days": 6, "reason": "aucun succès (6 j) : 404"}]

    def deliver(header, blocks, cfg, log):
        sent.append((header, blocks))
        return True

    assert sw.weekly(state, probs, NOW - timedelta(days=1), print, deliver) is False     # dimanche
    assert sw.weekly(state, [], NOW, print, deliver) is False                            # rien à signaler : silence
    assert sw.weekly(state, probs, NOW, print, deliver) is True
    assert "veille des sources" in sent[0][0] and "Mort – n'a jamais réussi" in sent[0][1][1]
    assert sw.weekly(state, probs, NOW + timedelta(hours=3), print, deliver) is False   # déjà envoyé cette semaine
    assert len(sent) == 1


def test_brancher_dans_la_collecte_et_l_etat_des_sources():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    col = (root / "collecte.py").read_text(encoding="utf-8")
    assert "source_watch.track(status, count, now)" in col and '"sources_watch": sources_watch' in col
    assert 'k != "produced_days"' in col      # l'historique des jours n'alourdit pas data.js
    app = (root / "docs" / "app-textes.js").read_text(encoding="utf-8") + (root / "docs" / "app.js").read_text(encoding="utf-8")
    assert "D.sources_watch" in app and "sw_title: 'À réparer ou désactiver'" in app and "sw_title: 'To fix or disable'" in app
