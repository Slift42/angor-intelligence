"""v0.226 : apport de chaque source (veille/apport.py) et décisions des préfectures (veille/connectors/prefectures.py)."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from veille import apport
from veille.connectors import prefectures as P

NOW = datetime(2027, 1, 2, 12, tzinfo=timezone.utc)


@pytest.mark.parametrize("titre,cat,sev", [
    ("Arrêté préfectoral portant interdiction de manifester à Nantes samedi 9 janvier", "unrest", 2),
    ("Interdiction des rassemblements festifs à caractère musical (rave-party, teknival) dans la Mayenne", "unrest", 1),
    ("Match OM-PSG : périmètre de sécurité et interdiction de déplacement des supporters", "unrest", 2),
    ("Sécheresse : le département placé en alerte, restrictions des usages de l'eau", "drought", 1),
    ("Fermeture de l'accès aux massifs forestiers ce lundi", "wildfire", 1),
    ("Évacuation de 300 habitants à Sète pour le déminage d'une bombe de la seconde guerre mondiale", "infrastructure", 2),
    ("RN 90 : fermeture de la route après un éboulement à Aigueblanche", "landslide", 2),
    ("Interdiction de consommation de l'eau du robinet dans 12 communes", "infrastructure", 2)])
def test_decisions_gardees(titre, cat, sev):
    assert P.categorie(titre) == (cat, sev)


@pytest.mark.parametrize("titre", [   # dont de vrais titres des Bouches-du-Rhône et des Pyrénées-Atlantiques, lus le 02/01/2027
    "Vigilance jaune vagues-submersion à partir de 20h ce vendredi soir",
    "A557 viaduc Pyat-Casanova-Lesseps : démarrage des travaux de rénovation, lundi 4 janvier à partir de 19h",
    "Etat de catastrophe naturelle reconnu suite aux intempéries du 19 et 20 octobre 2026",
    "Pêche aux coquillages : levée de l’interdiction dans l’anse de Carteau Sud",
    "Appel à manifestation d'intérêt 2027 : équipes mobiles auprès des ménages en situation de vulnérabilité",
    "Violences urbaines d’octobre et novembre 2026 : une aide financière de l’État pour soutenir les entreprises",
    "Sécheresse dans les Bouches-du-Rhône - Point de situation", "Canicule : vigilance orange mardi 11 août",
    "ARKEMA à Lacq", "Fermeture exceptionnelle de la préfecture le 2 janvier", "Exercice de sécurité civile : évacuation simulée d'une usine",
    "Levée de l'interdiction de manifester à Rennes"])
def test_le_reste_est_ignore(titre):
    assert P.categorie(titre) is None


def test_cent_prefectures():
    deps = P.departements()
    hotes = {p["dep"]: p["hote"] for p in deps}
    assert len(deps) == 100 and "75" not in hotes
    assert hotes["21"] == "www.cote-dor.gouv.fr" and hotes["95"] == "www.val-doise.gouv.fr" and hotes["22"] == "www.cotes-darmor.gouv.fr"
    assert hotes["974"] == "www.reunion.gouv.fr" and hotes["2A"] == "www.corse-du-sud.gouv.fr"


LISTE = """<ul><li><a href="/syndication/flux/rss_feed_69">Actualités</a></li><li><a href="/syndication/flux/rss_feed_4191"> Arrêtés préfectoraux </a></li>
<li><a href="/syndication/flux/rss_feed_77">Agriculture</a></li><li><a href="/syndication/flux/AccueilPublicationsEspace pressePresse 2017">presse</a></li></ul>"""
FLUX = """<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>
<item><title>Interdiction de manifester à Nantes samedi</title><link>http://www.loire-atlantique.gouv.fr/Actualites/a</link><pubDate>Fri, 01 Jan 2027 10:00:00 +0000</pubDate></item>
<item><title>Interdiction des rave-parties dans le département</title><link>http://www.loire-atlantique.gouv.fr/Actualites/b</link><pubDate>Fri, 01 Jan 2027 10:00:00 +0000</pubDate></item>
<item><title>Interdiction de manifester à Nantes</title><link>http://www.loire-atlantique.gouv.fr/Actualites/vieux</link><pubDate>Fri, 01 Dec 2026 10:00:00 +0000</pubDate></item></channel></rss>"""


def test_flux_reperes():
    assert P.flux(LISTE, "https://www.x.gouv.fr", 2027) == ["https://www.x.gouv.fr/syndication/flux/rss_feed_69", "https://www.x.gouv.fr/syndication/flux/rss_feed_4191"]


def _ctx():
    return SimpleNamespace(state={}, now=NOW, log=lambda *_: None)


def test_lecture_lieu_et_rotation(monkeypatch):
    appels = []

    def get(url, **k):
        assert k["robots"] is True
        appels.append(url)
        return SimpleNamespace(text=LISTE, content=FLUX.encode())
    monkeypatch.setattr(P.http, "get", get)
    monkeypatch.setattr(P, "departements", lambda: [{"dep": "44", "dep_nom": "Loire-Atlantique", "nom": "Nantes", "lat": 47.2, "lon": -1.55, "hote": "www.loire-atlantique.gouv.fr", "pays": "FR"}])
    c = _ctx()
    out = P.fetch({"per_run": 14}, c)
    assert len(out) == 2
    nantes = next(e for e in out if "Nantes" in e["title"])
    rave = next(e for e in out if "rave" in e["title"])
    assert nantes["precision"] == "city" and nantes["place"] == "Nantes" and nantes["url"].startswith("https://")
    assert rave["precision"] == "region" and rave["place"] == "Loire-Atlantique" and rave["country"] == "FR"
    P.fetch({}, c)
    assert sum(u.endswith("listexport") for u in appels) == 1      # liste des flux relue tous les 30 jours seulement


def test_site_muet_mis_en_pause_puis_erreur(monkeypatch):
    def get(url, **k):
        raise OSError("coupé")
    monkeypatch.setattr(P.http, "get", get)
    monkeypatch.setattr(P, "departements", lambda: [{"dep": "44", "dep_nom": "x", "nom": "x", "lat": 0, "lon": 0, "hote": "h", "pays": "FR"}])
    c = _ctx()
    for _ in range(3):
        with pytest.raises(ValueError):
            P.fetch({}, c)
    assert c.state["prefectures"]["sites"]["44"]["pause"] == "2027-01-09"
    assert P.fetch({}, c) == []


# ---------------------------------------------------------------- apport
def _s(site, at, google=False):
    return {"name": site, "site": site, "url": "https://news.google.com/x" if google else f"https://{site}/a", "at": at}


def _e(srcs, status="ok", country="FR", sev=2):
    return {"id": str(id(srcs)), "tags": ["press"], "date": NOW.isoformat(), "sources": srcs, "country": country, "severity": sev,
            "triage": {"status": status}, "corroboration": {"independent": len(srcs)}}


def test_premier_recoupe_bruit_et_google():
    a = _e([_s("lent.fr", "2027-01-02T10:00Z"), _s("rapide.fr", "2027-01-02T09:00Z")], sev=3)
    b = _e([_s("rapide.fr", "2027-01-02T09:00Z", google=True)])
    c = _e([_s("bruit.fr", "2027-01-02T09:00Z")], status="noise")
    rows, g = apport.mesurer([a, b, c], [a, b], {}, NOW)
    assert rows["rapide.fr"]["premier"] == 1 and rows["lent.fr"]["premier"] == 0
    assert rows["rapide.fr"]["recoupees"] == 1 and rows["rapide.fr"]["seul"] == 1 and rows["rapide.fr"]["google"] == 1
    assert rows["bruit.fr"]["ecartees"] == 1 and rows["bruit.fr"]["carte"] == 0
    assert g["part"] == 0.5 and g["pays"] == [["FR", 1, 2]]


def test_sans_heure_pas_de_premier():
    a = _e([_s("x.fr", None), _s("y.fr", "2027-01-02T09:00Z")])
    assert apport.mesurer([a], [a], {}, NOW)[0]["y.fr"]["premier"] == 0


def _items(site, n, pays="FR"):
    return [{"site": site, "url": f"https://{site}/{i}", "outlet": site, "country_hint": pays} for i in range(n)]


def test_mise_au_repos_reversible_et_sans_vider_un_pays():
    st = {}
    lus = _items("vide.fr", 400) + _items("a.fr", 5) + _items("b.fr", 5) + _items("c.fr", 5) + _items("seul.to", 400, "TO")
    assert apport.filtrer(lus, st, NOW) == lus
    apport.run([], [], st, NOW, lambda *_: None)
    assert list(st["apport"]["repos"]) == ["vide.fr"]                    # « seul.to » reste : c'est toute la presse du pays
    assert not [i for i in apport.filtrer(lus, st, NOW, lambda *_: None) if i["site"] == "vide.fr"]
    plus_tard = NOW + timedelta(days=31)
    assert apport.filtrer(_items("vide.fr", 2), st, plus_tard) != []     # réessayé après 30 jours


def test_une_fiche_suffit_a_rester_lu():
    st = {}
    apport.compter(_items("utile.fr", 400) + _items("a.fr", 1) + _items("b.fr", 1) + _items("c.fr", 1), st, NOW)
    e = _e([_s("utile.fr", "2027-01-02T09:00Z")], status="context")
    d = apport.run([e], [], st, NOW, lambda *_: None)
    assert d["repos"] == [] and d["medias"] == 4
