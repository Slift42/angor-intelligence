"""v0.224 (02/01/2027) : mots pièges, lieux mal lus sans IA, une crise une fiche, flux abîmés."""
import json

import pytest
from conftest import ROOT
from veille import avis, crise, lieu, portee, sens, titres, triage
from veille.connectors import rss

CARDS = json.loads((ROOT / "tests" / "fiches_2027-01-02.json").read_text(encoding="utf-8"))["fiches"]


def _e(title, cat, **kw):
    return {"id": kw.pop("id", "p"), "title": title, "category": cat, "tags": ["press"], "source": "Press", "severity": 2, **kw}


@pytest.mark.parametrize("title,cat,status", [
    ("Vienne. Pour leur dernier soir, il frappe son ex-compagne: « J’ai perdu le contrôle »", "armed_conflict", "noise"),
    ("El Espanyol, a romper una sequía de 19 años ante el Barcelona", "drought", "noise"),
    ("How Leeds United ran riot to land statement victory at Hull City", "unrest", "noise"),
    ("Persecución y secuestro de más de una tonelada de marihuana: duro golpe al narcotráfico en Corrientes", "crime", "noise"),
    ("Baden-Württemberg: Bundesanwaltschaft ermittelt zu Anschlagsplänen auf Drohnenfirma", "terrorism", "context"),
    ("How terror, economic turmoil and Coalition chaos reshaped Australian politics in 2026", "terrorism", "context"),
    ("Japón ejecutó a Satoshi Uematsu, el autor de la masacre que dejó 19 muertos en un centro", "attack", "context"),
    ("From Karak to Amman, Jordan looks back on year of rare terrorist attacks in 2026", "terrorism", "context"),
])
def test_mots_pieges(title, cat, status):
    assert sens.refus(_e(title, cat))[0] == status


@pytest.mark.parametrize("title,cat", [
    ("Two Canadian accountants among 21 killed in Kabul suicide bombing (with video)", "terrorism"),
    ("Two Italians killed in alleged Iranian drone attack on Kuwait; Tehran denies involvement", "armed_conflict"),
    ("UNILAG Medical Lecturers Begin Indefinite Strike Over Unpaid CONMESS Arrears", "unrest"),
    ("Protests in Kathmandu against US strikes on Cuba", "unrest"),
    ("Inundaciones y crecida de ríos y quebradas se reportan en varios sectores de Atlántida", "flood"),
])
def test_vrais_faits_gardes(title, cat):
    assert sens.refus(_e(title, cat)) is None


@pytest.mark.parametrize("title,cat,want", [
    ("Noche de terror en Celaya: Asesinan al volante a un conductor", "terrorism", "crime"),
    ("Protest in Cross River as 19 die in APC rice sharing stampede", "crime", "infrastructure"),
    ("The Israeli army publishes footage of its strike in Tripoli, targeting a Hezbollah weapons shipment", "unrest", "armed_conflict"),
    ("لقي 23 شخصا مصرعهم إثر انحراف حافلة سياحية عن الطريق وانقلابها", "political", "infrastructure"),
    ("UNILAG Medical Lecturers Begin Indefinite Strike", "unrest", None),
    ("Security forces kill six terrorists in separate operations", "terrorism", None),
])
def test_bonne_famille(title, cat, want):
    assert sens.categorie(_e(title, cat)) == want


def test_greve_et_manifestation():
    assert titres.named(_e("Dozens protest outside US Embassy in Prague over strikes on Cuba", "unrest"))["key"] != "strike"
    assert titres.named(_e("TCL à Lyon: les métros encore touchés par la grève ce lundi", "unrest"))["key"] == "strike"


def test_echantillon_du_2_janvier():
    """Non-régression sur les 570 fiches relues : presque aucun vrai incident perdu, l'essentiel du bruit du lot A retenu."""
    lost = [f["titre"] for f in CARDS if f["garder"] and sens.refus(_e(f["titre"], f["cat"]))]
    assert len(lost) <= 5, lost
    lot = [f for f in CARDS if f["lot"] == "A" and not f["garder"]]
    assert sum(bool(sens.refus(_e(f["titre"], f["cat"]))) for f in lot) >= 0.8 * len(lot)


def test_second_avis():
    assert avis.note("Four killed in Russian drone attack on Ukraine's Kharkiv", "armed_conflict") > 0.8
    low = min(CARDS, key=lambda f: avis.note(f["titre"], f["cat"]))
    e = _e(low["titre"], low["cat"], sources=[{"name": "A"}])
    assert avis.doute(e)
    assert not avis.doute({**e, "tags": ["press", "ai"]}) and not avis.doute({**e, "physical": True})          # lue par l'IA
    assert not avis.doute({**e, "sources": [{"name": "A"}, {"name": "B"}]})                                    # deux sources
    assert avis.note("x", "flood") is not None


def test_ia_prioritaire_sur_les_mots():
    from datetime import datetime, timezone
    e = _e("How terror reshaped Australian politics in 2026", "terrorism", date="2026-12-30T10:00:00+00:00", lat=1.0, lon=1.0)
    now = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
    assert triage.verdict(e, now)[0] == "context"
    assert triage.verdict({**e, "tags": ["press", "ai"], "physical": False}, now)[0] == "context"


# ------------------------------------------------------------------ lieux
def test_noms_composes_et_casse():
    from veille.press import norm
    assert lieu.compose(norm("Banjir Bandang Terjang Parigi Moutong, Sulteng"))[0] == "ID"
    assert lieu.compose(norm("avalanche na Caxemira indiana"))[0] == "IN"
    assert lieu.compose("北海道大雪")[1] == "Hokkaido"
    assert "santander" not in lieu.masque("pamplona, norte de santander").split()
    assert "indiana" in lieu.minuscules(["Caxemira", "indiana"], ["caxemira", "indiana"])
    assert {"peste", "פונה", "centro"} <= lieu.pieges()


def test_la_victime_est_le_lieu():
    t = "ataque nocturno de rusia contra ucrania"
    assert lieu.victime(t, [(t.index("rusia"), "RU", False, False), (t.index("ucrania"), "UA", False, False)]) == "UA"
    assert lieu.victime("rusia y ucrania negocian", [(0, "RU", False, False), (8, "UA", False, False)]) is None


def test_personne_ou_ville():
    assert lieu.personne(["Vladimir", "Putin"], 0, "vladimir", False)
    assert lieu.personne(["N", "Anand", "asks"], 1, "anand", False)
    assert not lieu.personne(["in", "Vladimir"], 1, "vladimir", True)


# ------------------------------------------------------------------ une crise, une fiche
def _c(i, title, cat, place, lat, lon, date, country="FR", sev=1, **kw):
    return _e(title, cat, id=i, place=place, lat=lat, lon=lon, date=f"{date}+00:00", country=country, severity=sev, precision="city",
              sources=[{"name": i, "url": f"https://{i}.fr", "title": title}], summary="", **kw)


def test_tempete_nommee_une_seule_fiche():
    rows = [_c("a", "Tempête Éric: le pont de Cheviré est fermé", "storm", "Nantes", 47.2, -1.55, "2027-01-01T05:00:00"),
            _c("b", "Tempête Eric: interdiction de circuler sur la digue", "storm", "Saint-Malo", 48.6, -2.0, "2027-01-01T04:00:00"),
            _c("c", "La Tempête Éric fait des ravages", "storm", "Fécamp", 49.76, 0.37, "2027-01-01T06:00:00", sev=2),
            _c("d", "Met Office names 10 areas to be hit by Storm Eric", "storm", "Scotland", 56.0, -4.0, "2027-01-01T06:00:00", country="GB"),
            _c("e", "Storm Hits Coast", "storm", "Boston", 42.3, -71.0, "2027-01-01T06:00:00", country="US"),
            _c("f", "Storm Hits Texas", "storm", "Dallas", 32.8, -96.8, "2027-01-01T06:00:00", country="US")]
    out = {e["id"]: e for e in crise.grouper(rows)}
    assert set(out) == {"c", "d", "e", "f"}
    one = out["c"]
    assert one["episode"] == "Éric" and {x["place"] for x in one["lieux"]} == {"Nantes", "Saint-Malo", "Fécamp"}
    assert titres.build(one)["fr"].startswith("Tempête Éric – France (3 lieux)")
    one["reach"] = portee.initial(one)
    assert one["reach"]["basis"] == "places"
    assert portee.covers(one, 48.65, -2.02) and not portee.covers(one, 45.75, 4.85)      # un site à Saint-Malo reste prévenu, pas un site à Lyon


def test_vague_de_chaleur_nationale():
    rows = [_c("g", "Una histórica ola de calor dejó al menos 50 muertos", "extreme_temp", "Tucumán", -26.8, -65.2, "2026-12-30T00:00:00", "AR", 4),
            _c("h", "Ola de calor deja al menos 37 muertos", "extreme_temp", "Jujuy", -24.2, -65.3, "2026-12-30T18:00:00", "AR", 3)]
    assert [e["id"] for e in crise.grouper(rows)] == ["g"]


def test_bilans_lourds_distincts_restent_separes():
    rows = [_c("i", "Security forces kill 11 terrorists in Khuzdar", "armed_conflict", "Khuzdar", 27.8, 66.6, "2026-12-31T00:00:00", "PK", 3),
            _c("j", "Gunmen kill 23 bus passengers", "attack", "Kalat", 29.0, 66.6, "2027-01-01T00:00:00", "PK", 3)]
    assert len(crise.grouper(rows)) == 2


def test_noms_propres_seulement_avec_le_dictionnaire(monkeypatch):
    from veille import press
    rows = [_c("k", "Assassinat de « José » Menconi à Cannes: le mystère demeure", "attack", "Cannes", 43.55, 7.0, "2026-12-31T16:00:00"),
            _c("l", "Figure du grand banditisme, Joseph Menconi a été assassiné en plein Cannes", "attack", "Angers", 47.47, -0.55, "2026-12-31T10:00:00")]
    monkeypatch.setattr(crise, "_toponymes", {})
    monkeypatch.setitem(press._GAZ, "g", None)
    assert len(crise.grouper(rows)) == 2

    class Gaz:
        by_country = {"FR": {"cannes": (), "angers": ()}}
    monkeypatch.setitem(press._GAZ, "g", Gaz)
    out = crise.grouper(rows)
    assert len(out) == 1 and out[0]["place"] == "Cannes"
    assert "menconi" not in json.dumps({k: v for k, v in out[0].items() if k not in ("title", "sources")}).lower()   # le nom n'est pas gardé


# ------------------------------------------------------------------ flux abîmés
def test_flux_abimes_repares():
    sana = '</head>ersion="1.0" encoding="UTF-8"?><rss version="2.0"><channel><item><title>A</title></item></channel></rss>'
    assert rss.parse_xml(sana).find(".//title").text == "A"
    guinee = '<?xml version="1.0"?><rss version="2.0"><channel><item><title>&Eacute;t&eacute;&nbsp;&amp; pluie</title></item></channel></rss>'
    assert rss.parse_xml(guinee).find(".//title").text == "Été\xa0& pluie"
