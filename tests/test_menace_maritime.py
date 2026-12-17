"""Séance autonome du 14 décembre 2026 (v0.64) : chaîne MENACE_MARITIME (famille « maritime »), évaluée à 29 grands
ports et détroits : incidents visant des navires à moins de 300 km (NGA ASAM, presse en 20 langues) ET avis officiel de
sûreté maritime ou accélération → nouveaux abordages, attaques ; vérification « catégorie ET mot de navire »."""
import json
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import chains, chains_securite, foresight_verif as fv

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)
DIR = ROOT / "config" / "foresight" / "chains" / "securite"
CHAIN = DIR / "menace_maritime.json"
BONNY = {"id": "m-ng-bonny", "nom": "Bonny (delta du Niger)", "type": "port", "pays": "NG", "dep": "NG", "lat": 4.45, "lon": 7.17}


def spec():
    return fv._spec(json.loads(CHAIN.read_text(encoding="utf-8")))


def nga(days_ago, lat=4.0, lon=6.9, eid=None, cat="crime"):
    """Fiche comme la produit veille/connectors/nga_asam.py (étiquette maritime, position exacte)."""
    return {"id": eid or f"nga_asam-{days_ago}-{lat}", "source": "NGA ASAM", "sources": [{"name": "NGA ASAM"}], "category": cat,
            "title": "Maritime incident: Piracy against tanker off Nigeria", "summary": "Pirates boarded an underway tanker.",
            "lat": lat, "lon": lon, "precision": "exact", "country": "NG", "tags": ["maritime", "piracy"],
            "date": (NOW - timedelta(days=days_ago, hours=1)).isoformat()}


def press(days_ago, title, cat="attack", lat=4.8, lon=7.0, precision="city", eid=None):
    return {"id": eid or f"p-{days_ago}-{title[:12]}", "source": "Presse", "sources": [{"name": "Presse"}], "category": cat,
            "title": title, "summary": "", "lat": lat, "lon": lon, "precision": precision, "country": "NG",
            "date": (NOW - timedelta(days=days_ago, hours=1)).isoformat()}


def first(ser, pid):
    return {k: x[0] for k, x in ser[pid]["vars"].items()}


# ------------------------------------------------------------------ configuration
def test_configuration_chaine_et_points():
    c = json.loads(CHAIN.read_text(encoding="utf-8"))
    assert chains.validate([c]) == [] and c["famille"] == "maritime" and c["pays"] == "MONDE"
    assert c["points"]["types"] == ["port"]
    assert chains.needed_vars([c]) <= set(chains.VARIABLES) and set(chains_securite.VARIABLES) == set(chains.SECURITY)
    assert {"maritime_30j", "maritime_7j", "maritime_anomalie", "avis_maritime"} <= chains.needed_vars([c])
    v = c["verification"]
    assert v["mots_requis"] is True and v["rayon_km"] == 300 and set(v["categories"]) == chains_securite.MARITIME_CATS
    assert v["mots"] == chains_securite.MARITIME_WORDS and v["mots_exclus"] == chains_securite.MARITIME_EXCLUDE
    assert len(set(v["mots"])) == len(v["mots"]) >= 90


def test_points_maritimes_mondiaux_et_reserves_a_la_chaine():
    doc = json.loads((DIR / "points_maritimes.json").read_text(encoding="utf-8"))
    pts = doc["points"]
    ids = [p["id"] for p in pts]
    assert len(pts) >= 25 and len(set(ids)) == len(ids) and all(p["type"] == "port" for p in pts)
    assert all(-90 <= p["lat"] <= 90 and -180 <= p["lon"] <= 180 and len(p["pays"]) == 2 for p in pts)
    # toutes les grandes zones de piraterie et d'attaques : mer Rouge, golfe de Guinée, Malacca, Ormuz, Sulu, Amérique latine
    for pid in ("m-ye-bab-el-mandeb", "m-ng-bonny", "m-id-batam", "m-ir-bandar-abbas", "m-ph-jolo", "m-pe-callao", "m-so-hobyo"):
        assert pid in ids
    assert len({p["pays"] for p in pts}) >= 20
    chs, all_pts = chains_securite.load()
    assert "points_maritimes.json" not in {c.get("code") for c in chs} and len(chs) == 13   # v0.113 : + CABLE_SOUS_MARIN
    by = {c["code"]: c for c in chs}
    assert {p["id"] for p in chains.points_for(by["MENACE_MARITIME"], all_pts)} == set(ids)
    # les autres chaînes ne voient pas les ports (aucune n'a « port » dans ses types)
    for code, c in by.items():
        if code != "MENACE_MARITIME":
            assert not any(p["type"] == "port" for p in chains.points_for(c, all_pts)), code


def test_famille_sur_la_page_et_traduite():
    js = (ROOT / "docs" / "risques.js").read_text(encoding="utf-8")
    assert "['maritime', 'Maritime (piraterie, navires)']" in js
    assert json.loads((ROOT / "tools" / "i18n_en.json").read_text(encoding="utf-8"))["Maritime (piraterie, navires)"]


# ------------------------------------------------------------------ variables
def test_variables_maritimes():
    events = [nga(d, eid=f"r{d}") for d in (1, 2, 4)] + [nga(d, eid=f"o{d}") for d in (12, 20)]
    events += [nga(40, eid="vieux")]                                                      # hors des 30 jours
    events += [nga(1, lat=12.6, lon=43.3, eid="loin")]                                    # mer Rouge : trop loin de Bonny
    events += [press(2, "Gunmen attack oil workers in Port Harcourt")]                    # attaque à terre : pas un navire
    events += [press(3, "Fuel tanker explosion kills 12 near Onitsha", cat="crime")]      # camion-citerne : exclu
    events += [press(3, "Pirates kidnap six crew from vessel off Brass", eid="brass")]     # presse : compte
    events += [press(3, "Sea pirates seen near Bonny", precision="country", eid="pays")]  # placé au centre du pays : non
    ser = chains_securite.series([BONNY], events, [], {}, {}, NOW, transport={"NG": {"avis_maritime": 1}})
    v = first(ser, "m-ng-bonny")
    assert v["maritime_7j"] == 4 and v["maritime_30j"] == 6
    assert v["maritime_anomalie"] == round(4 / (2 / 23 * 7 + 1), 2) and v["avis_maritime"] == 1


def test_sans_incident_les_variables_sont_nulles():
    v = first(chains_securite.series([BONNY], [], [], {}, {}, NOW), "m-ng-bonny")
    assert (v["maritime_30j"], v["maritime_7j"], v["maritime_anomalie"], v["avis_maritime"]) == (0, 0, 0.0, 0)


# ------------------------------------------------------------------ vérification
@pytest.mark.parametrize("title", ["Pirates board bulk carrier at Lagos anchorage", "Tanker attacked by drone in the Red Sea",
                                   "Houthis claim missile strike on container ship", "Navire pris d'assaut dans le golfe de Guinée",
                                   "Des pirates enlèvent l'équipage d'un chalutier au large de Douala",
                                   "Piratas asaltan buque en el puerto del Callao", "Asaltan barco pesquero en la Sonda de Campeche",
                                   "Piratas roubam navio no porto de Santos", "Piraten entern Frachter vor Somalia",
                                   "Kızıldeniz'de gemiye füze saldırısı", "Пираты захватили судно у берегов Сомали",
                                   "هجوم على سفينة تجارية قبالة الحديدة", "توقیف نفتکش در تنگه هرمز",
                                   "بحری قزاقوں کا حملہ", "समुद्री डाकू ने जहाज पर हमला किया", "জলদস্যুদের হামলা",
                                   "海盗袭击货船", "ソマリア沖で海賊がタンカーを襲撃", "해적이 유조선 공격",
                                   "Perompak naiki kapal tanker di Selat Singapura", "Cướp biển tấn công tàu chở dầu",
                                   "โจรสลัดปล้นเรือประมง", "Maharamia wateka meli pwani ya Somalia",
                                   "Burcad badeed ayaa qafaashay markab"])
def test_menace_maritime_multilingue_confirme(title):
    assert fv._matches({"cat": "attack", "txt": fv._norm(title), "source": "Presse"}, spec())


@pytest.mark.parametrize("title,cat", [("Gunmen attack police station in Port Harcourt", "attack"),     # à terre
                                       ("Fuel tanker explosion kills 12 near Onitsha", "crime"),       # camion-citerne
                                       ("Pirates informatiques : attaque contre un hôpital", "crime"),  # hackers
                                       ("Robbers boarded a bus and robbed passengers", "crime"),
                                       ("Navy ship visits Lagos for joint exercise", "other"),          # pas un incident
                                       ("Armed robbers attack bank in Detroit", "crime"),               # Detroit ≠ détroit
                                       ("Man arrested for burst blood vessel assault", "crime"),
                                       ("Bombardement d'une prison", "attack"),
                                       ("Policía detiene a ladrones en Valparaíso", "crime")])
def test_faux_positifs_maritimes_ecartes(title, cat):
    assert not fv._matches({"cat": cat, "txt": fv._norm(title), "source": "Presse"}, spec())


# ------------------------------------------------------------------ de bout en bout
def test_chaine_maritime_de_bout_en_bout_et_verification():
    if not shutil.which("node"):
        pytest.skip("node absent")
    events = [nga(d, eid=f"g{d}") for d in (1, 3, 5, 9, 14, 21)]
    res, _ = chains_securite.run(events, [], {}, print, now=NOW, context={"transport": {"NG": {"avis_maritime": 1}}})
    r = next(x for x in res if x["code"] == "MENACE_MARITIME")
    assert r["famille"] == "maritime" and r["level"] == "alerte"
    pt = next(p for p in r["points"] if p["nom"] == "Bonny (delta du Niger)")
    assert all(p["nom"] != "Abuja" for p in r["points"])           # les capitales ne sont pas des points de la chaîne
    # un flux régulier sans avis officiel ni accélération : calme ; un incident isolé avec avis : au plus « à surveiller »
    steady = [nga(d, eid=f"s{d}") for d in (2, 9, 13, 16, 20, 24, 28)]
    res2, _ = chains_securite.run(steady, [], {}, print, now=NOW, context={})
    assert next(x for x in res2 if x["code"] == "MENACE_MARITIME")["level"] == "calme"
    res3, _ = chains_securite.run([nga(20, eid="seul")], [], {}, print, now=NOW, context={"transport": {"NG": {"avis_maritime": 1}}})
    assert next(x for x in res3 if x["code"] == "MENACE_MARITIME")["level"] in ("calme", "surveiller")
    # vérification : une attaque à terre ne confirme pas ; un abordage signalé par la NGA ou la presse confirme
    sp = json.loads(CHAIN.read_text(encoding="utf-8"))
    led = {}
    fv.record(led, [{**r, "points": [{**pt, "pays": "NG"}]}], NOW - timedelta(days=10))
    led["predictions"][0].update(debut=(NOW - timedelta(days=10)).timestamp(), fin=(NOW - timedelta(days=9)).timestamp())
    fv.verify(led, {"MENACE_MARITIME": sp}, fv.observed([press(8, "Gunmen attack oil workers in Port Harcourt", eid="x")]), NOW)
    assert led["predictions"][0]["issue"] != "confirmee"
    led["predictions"][0]["issue"] = None
    fv.verify(led, {"MENACE_MARITIME": sp}, fv.observed([nga(7, eid="y")]), NOW)
    assert led["predictions"][0]["issue"] == "confirmee"
