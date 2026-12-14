"""Séance autonome du 14 décembre 2026 (v0.63) : chaîne VIE_CHERE_TROUBLES (famille « économie », échelle du pays) :
flambée des prix du PAM (céréales, carburants) ET colère sociale dans le pays → manifestations, émeutes ; vérification
« catégorie troubles ET mot de vie chère » en 20 langues."""
import json
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from veille import chains, chains_securite, foresight_verif as fv, indicators

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)
CHAIN = ROOT / "config" / "foresight" / "chains" / "securite" / "vie_chere_troubles.json"
PRICES = ("prix_alim_12m", "prix_alim_3m", "prix_carbu_12m", "prix_carbu_3m")


def spec():
    return fv._spec(json.loads(CHAIN.read_text(encoding="utf-8")))


def ev(days_ago, country="KE", title="Protesters clash with police in Nairobi", cat="unrest", precision="city", eid=None):
    return {"id": eid or f"u-{country}-{days_ago}-{title[:10]}", "category": cat, "lat": -1.29, "lon": 36.82, "country": country,
            "date": (NOW - timedelta(days=days_ago, hours=1)).isoformat(), "source": "Presse", "sources": [{"name": "Presse"}],
            "title": title, "summary": "", "precision": precision}


def ind(food=None, fuel=None):
    """Indicateurs assemblés comme veille/indicators.assemble les rend (cache du PAM)."""
    cache = {"wfp": {"food": {}, "fuel": {}}}
    if food:
        cache["wfp"]["food"]["KE"] = {"yoy": food[0], "m3": food[1], "n": 12, "month": "2026-10"}
    if fuel:
        cache["wfp"]["fuel"]["KE"] = {"yoy": fuel[0], "m3": fuel[1], "n": 4, "month": "2026-10"}
    return indicators.assemble(cache)


# ------------------------------------------------------------------ configuration
def test_configuration_chaine_vie_chere():
    c = json.loads(CHAIN.read_text(encoding="utf-8"))
    assert chains.validate([c]) == [] and c["famille"] == "economie" and c["pays"] == "MONDE"
    assert c["points"]["types"] == ["capitale"]
    assert chains.needed_vars([c]) <= set(chains.VARIABLES) and set(chains_securite.VARIABLES) == set(chains.SECURITY)
    assert set(PRICES) | {"troubles_pays_7j", "troubles_pays_anomalie"} <= chains.needed_vars([c])
    v = c["verification"]
    assert v["categories"] == ["unrest"] and v["mots_requis"] is True and v["echelle"] == "pays"
    # une même définition de la vie chère pour le code et pour la chaîne
    assert v["mots"] == chains_securite.COST_WORDS and v["mots_exclus"] == chains_securite.COST_EXCLUDE
    assert len(v["mots"]) >= 80 and len(set(v["mots"])) == len(v["mots"])


def test_famille_sur_la_page_et_traduite():
    js = (ROOT / "docs" / "risques.js").read_text(encoding="utf-8")
    assert "['economie', 'Économie (vie chère)']" in js
    assert json.loads((ROOT / "tools" / "i18n_en.json").read_text(encoding="utf-8"))["Économie (vie chère)"]


# ------------------------------------------------------------------ variables
def test_variables_prix_et_troubles_par_pays():
    pts = [{"id": "ke", "pays": "KE", "lat": -1.29, "lon": 36.82}, {"id": "fr", "pays": "FR", "lat": 48.85, "lon": 2.35}]
    events = [ev(1), ev(2, title="Mombasa protest", precision="country"), ev(3), ev(15), ev(40)]   # 3 sur 7 j, 1 avant, 1 trop vieux
    events += [ev(1, "KE", "Riot", cat="crime")]                                                  # pas un trouble civil
    ser = chains_securite.series(pts, events, [], {}, {}, NOW, indicators=ind(food=(42.5, 12.0), fuel=(18.0, 31.0)))
    v = {k: {n: x[0] for n, x in s["vars"].items()} for k, s in ser.items()}
    assert tuple(v["ke"][k] for k in PRICES) == (42.5, 12.0, 18.0, 31.0)
    assert v["ke"]["troubles_pays_7j"] == 3 and v["ke"]["troubles_pays_anomalie"] == round(3 / (1 / 23 * 7 + 1), 2)
    # un pays sans données du PAM : valeurs absentes (degré 0 pour le moteur), pas zéro inventé
    assert all(v["fr"][k] is None for k in PRICES) and v["fr"]["troubles_pays_7j"] == 0


def test_sans_indicateurs_les_variables_sont_vides():
    ser = chains_securite.series([{"id": "ke", "pays": "KE", "lat": -1.29, "lon": 36.82}], [], [], {}, {}, NOW)
    assert all(ser["ke"]["vars"][k][0] is None for k in PRICES)


def test_collecte_transmet_les_indicateurs():
    src = (ROOT / "collecte.py").read_text(encoding="utf-8")
    assert '"indicators": ind})' in src and "ew_out = ind = None" in src


# ------------------------------------------------------------------ vérification
@pytest.mark.parametrize("title", ["Kenya: protesters storm parliament over finance bill tax hikes",
                                   "Nigeria fuel subsidy removal sparks protests in Lagos", "Cost-of-living protests turn violent",
                                   "Manifestation contre la vie chère à Dakar", "Émeutes de la faim à Port-au-Prince",
                                   "Protestas por el gasolinazo en Bolivia", "Marcha contra la carestía en Caracas",
                                   "Protestos contra a alta dos preços em Luanda", "Proteste gegen die Teuerung",
                                   "Akaryakıt zammı protesto edildi", "Протесты против подорожания топлива в Алматы",
                                   "احتجاجات على غلاء المعيشة في عمان", "تجمع اعتراضی به گرانی در تهران",
                                   "مہنگائی کے خلاف ہڑتال کراچی", "महंगाई के खिलाफ प्रदर्शन", "দ্রব্যমূল্য বৃদ্ধির প্রতিবাদে বিক্ষোভ",
                                   "物价上涨引发抗议", "物価高に抗議するデモ", "물가 폭등 규탄 집회", "Demo tolak kenaikan harga BBM di Jakarta",
                                   "Biểu tình phản đối giá xăng tăng", "ประท้วงค่าครองชีพแพง",
                                   "Maandamano dhidi ya gharama ya maisha Nairobi",
                                   "Zanga-zanga kan tsadar rayuwa a Kano", "Protesta laban sa mataas na presyo ng bigas"])
def test_vie_chere_multilingue_confirme(title):
    assert fv._matches({"cat": "unrest", "txt": fv._norm(title), "source": "Presse"}, spec())


@pytest.mark.parametrize("title,cat", [("Protesters clash with police after disputed vote", "unrest"),   # trouble sans vie chère
                                       ("Fuel prices rise 20% in Nairobi", "other"),                     # prix sans trouble
                                       ("Inflation hits 30% in Ankara", "political"),
                                       ("Protest after stock price crash", "unrest"),
                                       ("Activists demand repeal of Inflation Reduction Act", "unrest"),
                                       ("Fans protest ticket prices at stadium", "unrest")])
def test_faux_positifs_vie_chere_ecartes(title, cat):
    assert not fv._matches({"cat": cat, "txt": fv._norm(title), "source": "Presse"}, spec())


# ------------------------------------------------------------------ de bout en bout
def test_chaine_vie_chere_de_bout_en_bout_et_verification():
    if not shutil.which("node"):
        pytest.skip("node absent")
    events = [ev(d, eid=f"k{d}") for d in (1, 2, 3, 4, 5, 6)] + [ev(d, eid=f"kb{d}") for d in (15, 25)]
    res, _ = chains_securite.run(events, [], {}, print, now=NOW, context={"indicators": ind(food=(70.0, 45.0))})
    r = next(x for x in res if x["code"] == "VIE_CHERE_TROUBLES")
    assert r["famille"] == "economie" and r["level"] in ("prealerte", "alerte")
    pt = next(p for p in r["points"] if p["nom"] == "Nairobi")
    # les prix seuls ne déclenchent rien (pas de colère visible)
    res2, _ = chains_securite.run([], [], {}, print, now=NOW, context={"indicators": ind(food=(70.0, 45.0))})
    assert next(x for x in res2 if x["code"] == "VIE_CHERE_TROUBLES")["level"] == "calme"
    # les troubles seuls non plus (pas de flambée des prix)
    res3, _ = chains_securite.run(events, [], {}, print, now=NOW, context={"indicators": ind(food=(5.0, 1.0))})
    assert next(x for x in res3 if x["code"] == "VIE_CHERE_TROUBLES")["level"] == "calme"
    # vérification à l'échelle du pays : un heurt électoral ne confirme pas, une manifestation contre les prix oui
    sp = json.loads(CHAIN.read_text(encoding="utf-8"))
    led = {}
    fv.record(led, [{**r, "points": [{**pt, "pays": "KE"}]}], NOW - timedelta(days=10))
    led["predictions"][0].update(debut=(NOW - timedelta(days=10)).timestamp(), fin=(NOW - timedelta(days=9)).timestamp())
    fv.verify(led, {"VIE_CHERE_TROUBLES": sp}, fv.observed([ev(8, title="Clashes after disputed vote", eid="x")]), NOW)
    assert led["predictions"][0]["issue"] != "confirmee"
    led["predictions"][0]["issue"] = None
    fv.verify(led, {"VIE_CHERE_TROUBLES": sp}, fv.observed([ev(8, title="Protests over fuel prices in Kisumu", eid="y")]), NOW)
    assert led["predictions"][0]["issue"] == "confirmee"
