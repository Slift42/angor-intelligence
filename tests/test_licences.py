"""Registre des licences (v0.94, P0 n° 21) : usage commercial oui / non / à demander pour chaque source et service ;
mode commercial qui coupe les sources non autorisées ; registre lisible régénéré."""
from veille import licences


def test_regles_prudentes():
    c = lambda t: licences.classify(t)[0]   # noqa: E731
    assert c("CC BY-NC 4.0 (données de l'API Cloudflare Radar), usage non commercial") == "non"
    assert c("Licence commerciale requise") == "non"
    assert c("DATA.GOV.HK : réutilisation libre, commerciale ou non, selon ses conditions") == "oui"   # « ou non » ≠ NC
    assert c("Open Government Data License v1.0 (Taïwan, compatible CC BY 4.0, usage commercial permis)") == "oui"
    assert c("Domaine public (NOAA)") == "oui" and c("CC BY 4.0 – citer l'EMSC") == "oui"
    assert c("Licence Ouverte / Open Licence (Etalab)") == "oui"
    assert c("Titre + lien") == "a_demander" and "droit voisin" in licences.classify("Titre + lien")[1]
    assert c("Contrat éditeur") == "a_demander" and c("") == "a_demander"
    assert c("Contenu public du BSI, cité avec attribution") == "a_demander"


def test_decision_ecrite_l_emporte_et_services():
    src = [{"id": "a", "name": "A", "enabled": True, "license": "Titre + lien"},
           {"id": "b", "name": "B", "enabled": True, "license": "Domaine public"}]
    cfg = {"sources": {"a": {"commercial": "oui", "note": "accord écrit de l'éditeur"}},
           "services": [{"id": "s", "name": "S", "commercial": "non", "action": "acheter"}, {"id": "t", "name": "T", "commercial": "??"}]}
    rows = {r["id"]: r for r in licences.registry(src, cfg)}
    assert rows["a"]["commercial"] == "oui" and rows["a"]["why"] == "accord écrit de l'éditeur"
    assert rows["s"]["commercial"] == "non" and rows["t"]["commercial"] == "a_demander"   # valeur inconnue : prudence


def test_mode_commercial():
    src = [{"id": "nc", "name": "NC", "enabled": True, "license": "CC BY-NC 4.0"},
           {"id": "press", "name": "P", "enabled": True, "license": "Titre + lien"},
           {"id": "dp", "name": "D", "enabled": True, "license": "Domaine public"},
           {"id": "off", "name": "O", "enabled": False, "license": "Licence commerciale requise"}]
    cfg = {"services": [{"id": "om", "name": "Open-Meteo", "commercial": "non"}]}
    logs = []
    assert licences.cut(src, {}, logs.append, cfg) == set() and not logs                     # bêta : rien de coupé
    assert licences.cut(src, {"commercial_mode": True}, logs.append, cfg) == {"nc"}
    assert any("Open-Meteo" in m for m in logs)                                              # service bloquant signalé
    assert licences.cut(src, {"commercial_mode": "strict"}, logs.append, cfg) == {"nc", "press"}


def test_registre_reel_complet_et_document():
    rows = licences.registry()
    ids = {r["id"] for r in rows if r["kind"] == "source"}
    from veille.config import load_json
    assert ids == {s["id"] for s in load_json("sources.json")["sources"]}                    # aucune source oubliée
    assert all(r["commercial"] in licences.LABEL for r in rows)
    over = load_json("licences.json")["sources"]
    assert set(over) <= ids                                                                  # pas de décision orpheline
    md = licences.markdown(rows)
    assert md.startswith("# Registre des licences") and "| **non** | Open-Meteo" in md
    assert licences.DOC.read_text(encoding="utf-8") == md                                    # document à jour
