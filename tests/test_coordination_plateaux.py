"""v0.126 : profil d'alerte de chaque plateau (fenêtre « Plateau » du back-office) et zones publiques."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADMIN = (ROOT / "docs" / "coordination-admin.js").read_text(encoding="utf-8")


def _builder():
    spec = importlib.util.spec_from_file_location("coord_zones_build", ROOT / "tools" / "coord_zones_build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_fichier_des_zones_a_jour():
    b = _builder()
    assert (ROOT / "docs" / "coordination-zones.js").read_text(encoding="utf-8") == b.content(), \
        "relancer python tools/coord_zones_build.py"
    d = json.loads(b.content().split("= ", 1)[1].rstrip().rstrip(";"))
    assert len(d["regions"]) == 17 and {"weu", "mena", "sam"} <= {r["id"] for r in d["regions"]}
    assert all(c in d["countries"] for r in d["regions"] for c in r["countries"])
    assert d["countries"]["FR"] == ["France", "France"] and "FR" in next(r for r in d["regions"] if r["id"] == "weu")["countries"]


def test_zones_publiques_et_chargees():
    html = (ROOT / "docs" / "coordination-admin.html").read_text(encoding="utf-8")
    assert "coordination-zones.js?v=" in html and "dialog.dlg" in html


def test_fenetre_plateau():
    assert "function deskDialog(" in ADMIN and "dlg.showModal()" in ADMIN
    assert "st.desk_alerts = Object.assign({}, st.desk_alerts || {}, { [id]: prof })" in ADMIN
    for k in ("emails: list", "patterns: groups.flatMap", "regions: checked(dlg, 'dk-reg')", "countries: checked(dlg, 'dk-cty')"):
        assert k in ADMIN, k
    assert "st.desk_emails[id] = list" in ADMIN            # miroir pour le robot
    assert "data-desk-mails" not in ADMIN                 # plus de listes par plateau dans l'onglet Organisation
    assert "est déjà pris par un autre plateau" in ADMIN  # code unique
