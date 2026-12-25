"""v0.179 : l'e-mail « panne téléphonie · San Marino » du 22/12/2026 ne doit plus partir, ni ses 10 voisins."""
import shutil
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from veille import coordination as C
from veille.connectors import ioda

NOW = datetime(2026, 12, 22, 14, 34, tzinfo=timezone.utc)
node = pytest.mark.skipif(not shutil.which("node"), reason="node absent")
W = ["panne", "outage", "réseau"]
TEL = {"code": "CAPA_TEL", "name": "Panne", "family": "Capacité · panne téléphonie", "effect": "capacite", "threshold": 4, "window_h": 24, "indicators": [
    {"label": "interne", "source": "signal", "kind": "any", "scope": "all", "words": W, "weight": 3},
    {"label": "opérateur", "source": "event", "kind": "any", "categories": ["cyber", "infrastructure"], "words": W, "weight": 2}]}


def out(iso, h=3, i=0, source="IODA", title="Internet outage detected", **k):
    return {"id": f"{source}-{iso}-{h}-{i}", "source": source, "title": f"{title} in {iso}", "category": "infrastructure", "severity": 3, "country": iso,
            "lat": 43.9, "lon": 12.4, "precision": "country", "admiralty": "A1", "date": C._iso(NOW - timedelta(hours=h)), **k}


def own(title, source="Alerte Angor", **ev):
    return {"id": title, "source": source, "status": "new", "nature": "fait", "title": title, "created_at": C._iso(NOW - timedelta(hours=1)), "evidence": ev}


def run(events, signals=(), base=(), pattern=TEL):
    return C.evaluate({"now": C._iso(NOW), "data": C._data({"events": events}), "watch": ["FR", "SM", "TM", "VA"], "signals": list(signals), "base": list(base), "patterns": [pattern]})[0]


@node
def test_e_mail_de_saint_marin_rejoue():
    alerts = [own(f"Internet outage detected in {c}", event_id=c) for c in ("Holy See", "Turkmenistan", "Monaco", "Andorra", "San Marino", "Liechtenstein")]
    evs = [out("SM"), out("SM", 9), out("TM"), out("VA")]
    r = run(evs, alerts)
    assert r["level"] == "calm" and r["hits"] == [] and r["threshold"] == 5
    assert run(evs, alerts, base=["SM"])["level"] == "calm"                       # même avec des équipes sur place : une seule source


@node
def test_vraie_panne_chez_nous():
    r = run([out("FR", source="Press", title="Panne géante chez un opérateur")], [own("Panne du SVI depuis 14 h", "Saisie manuelle")])
    assert r["level"] == "alert" and [len(h["items"]) for h in r["hits"]] == [1, 1]
    assert run([out("BE", source="Press")], [own("Panne du SVI", "Saisie manuelle")])["level"] != "alert"      # hors des pays des équipes
    assert run([out("BE", source="Press")], [own("Panne du SVI", "Saisie manuelle")], base=["BE"])["level"] == "alert"


@node
def test_deux_faits_et_deux_sources():
    P = {"code": "X", "name": "X", "threshold": 4, "window_h": 24, "indicators": [
        {"label": "a", "source": "event", "kind": "any", "scope": "all", "categories": ["infrastructure"], "weight": 3},
        {"label": "b", "source": "event", "kind": "any", "scope": "all", "categories": ["infrastructure"], "words": ["outage"], "weight": 3}]}
    assert run([out("SM")], pattern=P)["level"] == "watch"                        # un seul fait
    assert run([out("SM"), out("SM", 5)], pattern=P)["level"] == "watch"          # deux faits, une seule source
    a, b = (out("SM", h, source="Press", sources=[{"name": n}]) for h, n in ((3, "Rai"), (5, "Ansa")))
    assert run([a, b], pattern=P)["level"] == "watch"                             # v0.192 : même incident vu par deux médias
    a["title"] = "Panne d'électricité dans le centre de Saint-Marin"
    assert run([a, b], pattern=P)["level"] == "alert"


def test_ioda_bruit_vague_et_pays_instables(countries):
    ctx, t = SimpleNamespace(now=NOW, countries=countries), int(NOW.timestamp())
    row = lambda c, s, score, h=12: {"location": f"country/{c}", "start": t - int(s * 3600), "duration": h * 3600, "score": score}  # noqa: E731
    ev = lambda rows: [(e["country"], e["severity"]) for e in ioda.parse(rows, ctx, {})]  # noqa: E731
    assert ev([row("SM", 12, 2997), row("TN", 5, 185937, 95), row("FI", 6, 15152, 5)]) == [("TN", 3), ("FI", 2)]
    assert ev([row(c, 30, 60000, 81.8) for c in ("KP", "ER", "PW", "GW", "KM", "KI", "NR", "TO")]) == []          # même minute partout
    assert ev([row("IL", h, 70000) for h in (5, 15, 25, 40)]) == [("IL", 2)] * 4                                  # instable : jamais « élevée »


def test_memoire_nettoyee():
    e = {"source": "IODA", "summary": "… lasting about 11.9 h (score 2997). Possible causes"}
    assert ioda.noise(e) and not ioda.noise({**e, "summary": "(score 50000)"}) and not ioda.noise({**e, "source": "Press"})
