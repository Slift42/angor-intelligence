"""Collecte sous la limite de 20 minutes de GitHub (v0.95) : depuis le 15/12, l'apprentissage des chaînes durait plus de
8 minutes (recompilation des expressions de mots à chaque incident) et la collecte était arrêtée avant de publier ou
d'envoyer les e-mails. Ces tests verrouillent les correctifs."""
import time
from datetime import datetime, timezone
from pathlib import Path

from veille import ai, foresight_verif as fv

NOW = datetime(2026, 12, 16, tzinfo=timezone.utc)


def test_mots_compiles_une_fois_et_meme_resultat():
    words = tuple(f"mot{k}" for k in range(900)) + ("incendie", "explos*")
    assert fv.word_match("un incendie en ville", words) and fv.word_match("une explosion", words)
    assert fv.word_match("des incendies", ("incendie",))                    # pluriels comme avant
    assert not fv.word_match("un incendie maitrise", ("incendie",), ("maitrise",))
    assert not fv.word_match("rien", ()) and fv._combined(()) is None
    fv._combined.cache_clear()
    for _ in range(2000):
        fv.word_match("texte sans rapport", words)
    assert fv._combined.cache_info().misses == 2                            # mots + exclusions : compilés une fois


def test_verification_rapide_et_bornee(monkeypatch):
    T = NOW.timestamp()
    ch = {"code": "C", "verification": {"categories": ["unrest"], "mots": [f"mot{k}" for k in range(300)] + ["emeute"], "rayon_km": 75}}
    inc = [{"id": f"i{k}", "cat": "crime", "t": T - 86400 * (k % 20), "lat": 48.8, "lon": 2.3, "pays_seul": False, "pays": "FR",
            "txt": "une emeute en ville" if k % 7 == 0 else "autre chose", "title": "t", "source": "s", "sev": 3, "routine": False}
           for k in range(4000)]
    preds = [{"id": f"p{k}", "chain": "C", "point": "x", "lat": 48.8, "lon": 2.3, "debut": T - 5 * 86400, "fin": T - 4 * 86400}
             for k in range(300)]
    t = time.time()
    assert fv.verify({"predictions": preds}, {"C": ch}, inc, NOW) == 300
    assert time.time() - t < 10 and all(p["issue"] == "confirmee" for p in preds)
    monkeypatch.setattr(fv, "TIME_BUDGET_S", -1)                              # budget épuisé : le reste attend
    later = [dict(p, issue=None, id=p["id"] + "b") for p in preds]
    assert fv.verify({"predictions": later}, {"C": ch}, inc, NOW) == 0


def test_ia_en_vagues_paralleles(monkeypatch):
    calls = []
    monkeypatch.setattr(ai, "secret", lambda k: "cle")
    monkeypatch.setattr(ai.llm, "available", lambda *a: True)
    monkeypatch.setattr(ai, "_allowed", lambda cfg, now: 100)

    def ask(batch, cfg, key):
        calls.append(len(batch))
        time.sleep(0.2)
        return [{"cat": "x"} for _ in batch], {"input_tokens": 10, "output_tokens": 10}
    monkeypatch.setattr(ai, "ask", ask)
    items = [{"title": f"Attentat n° {k} à Lagos", "outlet": "o", "lang": "fr"} for k in range(200)]
    t = time.time()
    out = ai.analyze(items, {}, {"ai": {"enabled": True, "prefilter_keywords": False, "batch_size": 25}}, lambda m: None, NOW)
    assert len(out) == 200 and calls == [25] * 8 and time.time() - t < 1.0     # 8 lots en 2 vagues, pas 1,6 s


def test_chaines_reportees_si_collecte_trop_longue():
    src = Path("collecte.py").read_text(encoding="utf-8")
    assert "CHAINS_DEADLINE_MIN = 14" in src and "Chaînes de risque : reportées au passage suivant" in src
    assert src.index("Chaînes de risque : reportées") < src.index("coordination.run(payload, agenda_events, settings, log, everything=stored)")
