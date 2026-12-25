"""v0.108 : vigilances CAP du monde (registre OMM) sur la carte, orange et rouge, hors pays déjà couverts."""
import json
from datetime import datetime, timezone

from veille.connectors import cap_carte

NOW = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
T = NOW.timestamp()


class Countries:
    def label_point(self, iso):
        return {"AR": (-34.0, -64.0), "PE": (-9.2, -75.0)}.get(iso)

    def name(self, iso, lang):
        return {"AR": "Argentine", "PE": "Pérou"}.get(iso, iso)


class Ctx:
    def __init__(self):
        self.countries, self.now, self.logs = Countries(), NOW, []

    def log(self, m):
        self.logs.append(m)


def _a(i, var="vigilance_orages", niveau=2, pays="AR", box=(-35, -60, -33, -58), zones=("Buenos Aires",), src="smn-ar", fin=T + 3600):
    return {"id": i, "var": var, "niveau": niveau, "pays": pays, "bbox": list(box) if box else None,
            "polygones": [[[box[0], box[1]], [box[0], box[3]], [box[2], box[3]], [box[2], box[1]]]] if box else [], "cercles": [], "zones": list(zones),
            "source": src, "debut": T - 3600, "fin": fin, "emetteur": "SMN Argentina", "titre": "Tormentas fuertes"}


def test_regroupement_niveaux_et_exclusions():
    alerts = [_a("1"), _a("2", zones=("La Plata",)), _a("3", niveau=3), _a("4", niveau=1),   # jaune : ignoré
              _a("5", pays="DE"), _a("6", pays="US"), _a("7", var=None),                     # pays couverts, phénomène inconnu
              _a("8", fin=T - 60),                                                            # expirée
              _a("9", pays="PE", var="vigilance_pluie_crue", box=None, zones=(), src="senamhi")]
    out = cap_carte.events_from(alerts, Ctx(), {})
    by = {(e["country"], e["severity"], e["category"]): e for e in out}
    assert len(out) == 3
    ar = by[("AR", 3, "storm")]
    assert ar["title"] == "Vigilance orange orages – Argentine (2 zones)" and ar["precision"] == "region"
    assert -35 < ar["lat"] < -33 and "SMN Argentina" in ar["summary"] and ar["source"] == "Vigilances CAP (OMM)"
    assert by[("AR", 4, "storm")]["title"].startswith("Vigilance rouge")
    pe = by[("PE", 3, "flood")]
    assert pe["precision"] == "country" and (pe["lat"], pe["lon"]) == (-9.2, -75.0)
    assert "vigilance" in pe["tags"]


def test_grande_zone_au_centre_du_pays_et_exclusions_reglables():
    huge = _a("1", box=(-55, -75, -20, -50))
    e = cap_carte.events_from([huge], Ctx(), {})[0]
    assert e["precision"] == "country"
    assert cap_carte.events_from([_a("1")], Ctx(), {"exclude": ["AR"]}) == []
    assert len(cap_carte.events_from([_a("1", pays="DE")], Ctx(), {"exclude": []})) == 1   # liste vidée : Europe incluse


def test_fetch_relit_la_memoire(tmp_path, monkeypatch):
    p = tmp_path / "cap_monde.json"
    monkeypatch.setattr(cap_carte, "_path", lambda: p)
    ctx = Ctx()
    assert cap_carte.fetch({}, ctx) == [] and "pas encore écrite" in ctx.logs[0]
    p.write_text(json.dumps({"alerts": {"1": _a("1")}}), encoding="utf-8")
    out = cap_carte.fetch({}, ctx)
    assert len(out) == 1 and "1 vigilance(s) orange/rouge dans 1 pays (AR)" in ctx.logs[-1]


def test_vigilances_jamais_preuves():
    from veille import foresight_verif as fv
    assert fv.WARNINGS.search(cap_carte.SOURCE)
