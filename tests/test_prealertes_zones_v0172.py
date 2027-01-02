"""v0.172 : pré-alertes par zone et force des indices. Données passées par _data() puis par le vrai moteur (node), comme le robot."""
import shutil
from datetime import datetime, timedelta, timezone

import pytest

from veille import coordination as C, minimap
from veille.connectors import meteoalarm

NOW = datetime(2026, 12, 21, 8, 0, tzinfo=timezone.utc)
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node absent")


def ev(i, cat, country, lat=None, lon=None, sev=2, adm="A1", title="x", precision="city", source="Press", **k):
    return {"id": i, "source": source, "title": title, "category": cat, "severity": sev, "country": country, "lat": lat, "lon": lon,
            "precision": precision, "admiralty": adm, "sources": [{"name": f"média {i}"}], "date": C._iso(NOW - timedelta(hours=2)), **k}


def ind(cat, weight, **k):
    return {"label": f"I-{cat}", "source": "event", "kind": "any", "scope": "all", "categories": [cat], "weight": weight, **k}


def run(events, indicators, thr=4, agenda=None, news=None):
    p = {"code": "T", "name": "T", "family": "f", "threshold": thr, "window_h": 48, "indicators": indicators}
    return C.evaluate({"now": C._iso(NOW), "data": C._data({"events": events, "news": news or []}), "calendar": C._calendar(agenda), "patterns": [p]})[0]


FLOOD, STORM = ind("flood", 3), ind("storm", 2)
VAR, NICE, LILLE, TURIN = (43.3, 6.1), (43.7, 7.3), (50.6, 3.1), (45.1, 7.7)


def test_meme_zone_seulement():
    a = ev("a", "flood", "FR", *VAR)
    assert run([a, ev("b", "storm", "FR", *NICE)], [FLOOD, STORM])["level"] == "alert"
    assert run([a, ev("b", "storm", "FR", *LILLE)], [FLOOD, STORM])["level"] == "watch"      # même pays, 800 km
    assert run([a, ev("b", "storm", "IT", 44.39, 7.55)], [FLOOD, STORM])["level"] == "alert"   # frontière, Coni, 135 km
    assert run([a, ev("b", "storm", "IT", *TURIN)], [FLOOD, STORM])["level"] == "watch"      # Turin, 240 km (v0.209 : 200 km au plus)
    assert run([ev("a", "flood", "TO", -21.1, -175.2), ev("b", "storm", "SK", 48.7, 19.7)], [FLOOD, STORM])["level"] == "watch"


def test_ferie_d_aland_et_route_de_dordogne():
    """Pré-alerte réellement reçue par Stef le 21/12 : elle ne doit plus se produire."""
    holiday = {"label": "Férié", "source": "calendar", "kind": "any", "scope": "all", "calendar_type": None, "weight": 2}
    route = ev("r", "infrastructure", "FR", 45.1, 0.7, title="Route fermée")
    day = NOW.date().isoformat()
    cal = lambda iso: [{"d": day, "iso": iso, "type": "holiday", "t_fr": "Férié"}]
    assert run([route], [ind("infrastructure", 2), holiday], agenda=cal("AX"))["level"] != "alert"
    r = run([route], [ind("infrastructure", 2), holiday], agenda=cal("FR"))
    assert r["level"] == "alert" and r["countries"] == ["FR"]


def test_vigilance_au_pays_pres_ne_vaut_que_dans_un_petit_pays():
    """v0.209 : la règle d'avant (« au pays près » = partout) associait des faits à plus de 1 000 km."""
    w = ev("w", "storm", "FR", 46.7, 2.5, sev=3, precision="country", source="Meteoalarm", tags=["warning"])
    assert run([ev("a", "flood", "FR", *VAR), w], [FLOOD, STORM])["level"] == "watch"
    w = ev("w", "storm", "BE", 50.6, 4.6, sev=3, precision="country", source="Meteoalarm", tags=["warning"])
    assert run([ev("a", "flood", "BE", 50.63, 5.57), w], [FLOOD, STORM])["level"] == "alert"


def test_force_fiabilite_gravite_nombre():
    pts = lambda evs: run(evs, [ind("flood", 2)], thr=9)["hits"][0]["points"]
    one = ev("a", "flood", "FR", *VAR)
    assert pts([one]) == 2
    assert pts([ev("a", "flood", "FR", *VAR, adm="D4")]) == 1.1          # 2 × 0,6 × 0,9
    assert pts([ev("a", "flood", "FR", *VAR, sev=4)]) == 2.4
    assert pts([one, ev("b", "flood", "FR", *NICE), ev("c", "flood", "FR", *VAR)]) == 2.6
    assert pts([ev("abc"[i], "flood", "FR", *VAR, sev=4) for i in range(3)]) == 2.6   # plafond 1,3


def test_un_seul_indicateur_ne_declenche_jamais():
    many = [ev(str(i), "flood", "FR", *VAR, sev=4) for i in range(9)]
    assert run(many, [ind("flood", 3.5), STORM])["level"] == "watch"                    # 4,6 points, mais un seul indice
    assert run(many, [ind("flood", 4), STORM])["level"] == "alert"                      # sauf si le scénario le veut


def two_zones():
    return run([ev("a", "flood", "FR", *VAR, sev=4), ev("b", "storm", "FR", *NICE), ev("c", "flood", "PH", 14.6, 121.0), ev("d", "storm", "PH", 14.7, 121.1)],
               [FLOOD, STORM])


def test_zones_du_moteur_a_l_e_mail():
    r = two_zones()
    assert [z["country"] for z in r["zones"]] == ["FR", "PH"] and r["countries"] == ["FR", "PH"]
    assert C.focus(r)["countries"] == ["FR"] and C.focus(r)["others"] == ["PH"]
    ph = C.focus(r, ["PH", "TH"])                                                        # plateau qui ne suit que l'Asie
    assert ph["countries"] == ["PH"] and ph["others"] == [] and ph["score"] == 5
    assert all(x["country"] == "PH" for h in ph["hits"] for x in h["items"])
    txt = C.message({"name": "O"}, C.focus(r), "fr")
    assert " : +3,6 points" in txt and "1 incident relevé, le 21/12 à 07:00" in txt and "Zone : Provence-Alpes-Côte d'Azur (France)" in txt and "Autres zones au-dessus du seuil : Philippines" in txt
    en = C.message({"name": "O"}, C.focus(r), "en")
    assert ": +3.6 points" in en and "Other areas above the threshold: Philippines" in en
    assert [z["country"] for z in C.signal_body("o", r)["evidence"]["zones"]] == ["FR", "PH"]


def test_la_carte_recoit_les_positions():
    """Défaut de la v0.169 : _data() retirait lat/lon, la carte n'avait donc ni point ni rayon."""
    pts = minimap.zone_points(C.focus(two_zones()))
    assert {(p[0], p[1]) for p in pts} == {VAR, NICE} and all(p[2] == 15 for p in pts)
    nat = {"hits": [{"items": [{"lat": 46.7, "lon": 2.5, "precision": "country"}]}]}
    assert minimap.zone_points(nat) == []                                               # centre du pays : teinte, pas de point


def test_meteoalarm_place_sur_les_zones():
    lat, lon, _km = meteoalarm.locate(["Var", "Alpes-Maritimes"], "FR", None)
    assert abs(lat - 43.5) < 0.3 and abs(lon - 6.6) < 0.4
    assert meteoalarm.locate(["Calvados", "Landes", "Somme"], "FR", None) is None       # dispersées : pays
    assert meteoalarm.locate(["Zone inconnue"], "FR", None) is None


# ------------------------------------------------------------------ v0.173 : une pré-alerte ouverte ne bloque que sa zone
PARIS, AMIENS, BORDEAUX, MONTPELLIER = (48.85, 2.35), (49.9, 2.3), (44.84, -0.58), (43.61, 3.88)


def both(tag, country, pt):
    return [ev(f"{tag}f", "flood", country, *pt), ev(f"{tag}s", "storm", country, *pt)]


def signal(country, pt=None, hours=5, **evidence):
    z = {"country": country, "countries": [country], **({"lat": pt[0], "lon": pt[1]} if pt else {})}
    return {"source": "Anticipation · AUTRE", "family": "f", "status": "watch", "created_at": C._iso(NOW - timedelta(hours=hours)),
            "evidence": evidence or {"zones": [z]}}


def announced(events, signals, **kw):
    p = {"code": "T", "name": "T", "family": "f", "threshold": 4, "window_h": 48, "indicators": kw.get("ind") or [FLOOD, STORM]}
    r = C.evaluate({"now": C._iso(NOW), "data": C._data({"events": events}), "calendar": C._calendar(kw.get("agenda")), "patterns": [p], "signals": signals})[0]
    return [(z["countries"], round(z["hits"][0]["items"][0]["lat"], 1)) for z in C.fresh(r)]


def test_rayon_ile_de_france():
    idf = [signal("FR", PARIS)]
    assert announced(both("a", "FR", AMIENS), idf) == []                                 # Picardie : couverte
    assert announced(both("b", "FR", BORDEAUX), idf) == [(["FR"], 44.8)]
    assert announced(both("m", "FR", MONTPELLIER), idf) == [(["FR"], 43.6)]
    assert len(announced(both("p", "FR", PARIS), [signal("FR", PARIS, hours=60)])) == 1  # fenêtre de 48 h passée


def test_gaza_ne_masque_pas_le_niger():
    evs = both("g", "PS", (31.4, 34.4)) + both("n", "NE", (13.5, 2.1))
    assert [c for c, _ in announced(evs, [signal("PS", (31.5, 34.5))])] == [["NE"]]
    assert sorted(c[0] for c, _ in announced(evs, [])) == ["NE", "PS"]                   # deux zones neuves : deux pré-alertes


def test_indice_national_pas_repete_par_region():
    hol = {"label": "Férié", "source": "calendar", "kind": "any", "scope": "all", "weight": 2}
    evs = [ev("p", "flood", "FR", *PARIS), ev("b", "flood", "FR", *BORDEAUX)]
    cal = [{"d": NOW.date().isoformat(), "iso": "FR", "type": "holiday", "t_fr": "Férié"}]
    assert len(announced(evs, [], ind=[FLOOD, hol], agenda=cal)) == 1


def test_anciens_signaux_sans_zone():
    bdx = both("b", "FR", BORDEAUX)
    assert announced(both("i", "IN", (19.0, 72.8)), [signal("FR", countries=["FR"])]) != []
    assert announced(bdx, [signal("FR", pattern="X")]) == []                             # aucun pays noté : prudence, tout est couvert


def test_objet_et_titre_nomment_la_zone(monkeypatch):
    monkeypatch.setattr(minimap, "_cities", lambda: [("Niamey", 13.51, 2.11, 800000), ("Dosso", 13.05, 3.19, 60000)])
    p = {"code": "T", "name": "T", "family": "f", "threshold": 4, "window_h": 48, "indicators": [FLOOD, STORM]}
    r = C.evaluate({"now": C._iso(NOW), "data": C._data({"events": both("n", "NE", (13.5, 2.1))}), "patterns": [p]})[0]
    z = C.fresh(r)[0]
    assert "Niger, secteur de Niamey" in C.signal_body("o", z)["title"]
    subject = C.email_content({"name": "O"}, C.focus(z), "l", None, lang="en")[0]
    assert subject == "Ongoing situation - T - Marked level - Niamey (Niger)"   # v0.194 : deux faits, aucune prévision
