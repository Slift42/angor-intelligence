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
    for k in ("emails: list", "regions: zonesChecked(dlg, 'dk-zones').regions", "countries: zonesChecked(dlg, 'dk-zones').countries", "patterns: [], sets: []"):
        assert k in ADMIN, k
    assert "st.desk_emails[id] = list" in ADMIN            # miroir pour le robot
    assert "data-desk-mails" not in ADMIN                 # plus de listes par plateau dans l'onglet Organisation
    assert "est déjà pris par un autre plateau" in ADMIN  # code unique


# ------------------------------------------------------------------ v0.127 : le robot suit le profil de chaque plateau
from veille import coordination  # noqa: E402

DESKS = [{"id": "d1", "code": "HAB", "name": "Habitation"}, {"id": "d2", "code": "TRAV", "name": "Travel"},
         {"id": "d3", "code": "SUR", "name": "Sûreté"}]
R = {"code": "TEMPETE", "countries": ["FR"], "unlocated": False,
     "impacts": [{"desk_id": "d1", "peak": 90, "uplift": 60}, {"desk_id": "d2", "peak": None, "uplift": 0}]}


def _st(**alerts):
    return {"alert_emails": ["cellule@exemple.fr"], "desk_alerts": alerts}


def test_profil_par_defaut_et_ancien_reglage():
    st = {"desk_emails": {"d1": ["hab@exemple.fr", "pasbon"]}}
    assert coordination.desk_profile(st, "d1") == {"emails": ["hab@exemple.fr"], "mode": "auto", "risks": [], "impact": False, "trade": "",
                                                    "patterns": [], "countries": [], "events": {"on": False, "min_sev": 3}}
    p = coordination.desk_profile(_st(d1={"emails": ["a@x.fr"], "regions": ["bal"], "countries": ["ma", "XXX"]}), "d1")
    assert "MA" in p["countries"] and "RS" in p["countries"] and "XXX" not in p["countries"]


def test_sans_types_choisis_seuls_les_plateaux_touches():
    st = _st(d1={"emails": ["hab@exemple.fr"]}, d2={"emails": ["trav@exemple.fr"]})
    assert [x[0] for x in coordination.mailing_lists(st, R, DESKS)] == [None, "d1"]


def test_types_choisis_meme_sans_impact():
    st = _st(d3={"emails": ["surete@exemple.fr"], "patterns": ["TEMPETE", "GREVE"]},
             d1={"emails": ["hab@exemple.fr"], "patterns": ["CRUE"]})
    assert [x[0] for x in coordination.mailing_lists(st, R, DESKS)] == [None, "d3"]   # HAB n'a pas retenu TEMPETE


def test_zones():
    st = _st(d1={"emails": ["hab@exemple.fr"], "countries": ["BE"]}, d3={"emails": ["s@exemple.fr"], "patterns": ["TEMPETE"],
                                                                         "regions": ["weu"]})
    assert [x[0] for x in coordination.mailing_lists(st, R, DESKS)] == [None, "d3"]   # FR hors zone de HAB, dans weu
    sans_lieu = dict(R, unlocated=True)
    assert [x[0] for x in coordination.mailing_lists(st, sans_lieu, DESKS)] == [None, "d1", "d3"]
    ancien = {k: v for k, v in R.items() if k not in ("countries", "unlocated")}   # résultat d'avant la v0.127
    assert "d1" in [x[0] for x in coordination.mailing_lists(st, ancien, DESKS)]


def test_adresse_deja_dans_la_liste_generale():
    st = _st(d1={"emails": ["cellule@exemple.fr", "hab@exemple.fr"]})
    assert coordination.mailing_lists(st, R, DESKS)[1][2] == ["hab@exemple.fr"]


def test_pays_suivis_elargis_aux_zones():
    st = {"watch_countries": ["FR"], "desk_alerts": {"d1": {"countries": ["MA"]}, "d2": {"regions": ["bal"]}}}
    w = coordination.effective_watch(st, DESKS)
    assert w[0] == "FR" and "MA" in w and "RS" in w and len(w) == len(set(w))


def test_essai_toutes_les_listes():
    st = _st(d1={"emails": ["hab@exemple.fr"], "patterns": ["CRUE"]}, d2={"emails": []})
    assert [x[0] for x in coordination.all_lists(st, DESKS)] == [None, "d1"]


def test_moteur_donne_les_pays_des_indices():
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        return
    pats = json.loads(subprocess.run([node, "-e", "process.stdout.write(JSON.stringify(require(process.argv[1]).DEFAULT_PATTERNS))",
                                      str(ROOT / "docs" / "coordination-anticipation.js")], capture_output=True, text=True,
                                     check=True).stdout)
    inp = {"now": "2026-12-01T21:00:00Z", "watch": ["FR", "BE"], "patterns": [p for p in pats if p["code"] == "TEMPETE"],
           "data": {"events": [{"id": "m1", "source": "Meteoalarm", "title": "Vigilance orange vent", "category": "storm",
                                "severity": 3, "date": "2026-12-02T05:00:00Z", "country": "BE"}], "news": []}}
    (r,) = coordination.evaluate(inp, node=node)
    assert r["countries"] == ["BE"] and r["unlocated"] is False
    assert r["hits"][0]["items"][0]["country"] == "BE" and r["hits"][0]["items"][0]["origin"] == "event"


def test_page_et_robot_meme_regle_des_pays_suivis():
    js = (ROOT / "docs" / "coordination.js").read_text(encoding="utf-8")
    assert "watch: effectiveWatch(st)" in js and "coordination-zones.js?v=" in (ROOT / "docs" / "coordination.html").read_text(encoding="utf-8")
    assert '"watch": effective_watch(st, desks)' in (ROOT / "veille" / "coordination.py").read_text(encoding="utf-8")


# ------------------------------------------------------------------ v0.129 : langue des e-mails par liste
RES = {"code": "TEMPETE", "name": "Tempête, vent violent, orages", "effect": "demande", "from": "2026-12-02T05:00:00Z",
       "score": 4, "threshold": 4, "hits": [{"label": "Vigilance orange ou rouge vent / orages", "items": []}], "impacts": [
           {"desk_name": "Habitation", "uplift": 60, "peak": 96, "capacity": 60, "gap": 36, "levers": [{"name": "Renfort"}]}]}
ORG = {"id": "o1", "name": "Centre pilote"}


def test_langue_de_chaque_liste():
    st = {"alert_lang": "en", "desk_alerts": {"d1": {"lang": "fr"}, "d2": {}}}
    assert coordination.list_lang(st, None) == "en" and coordination.list_lang(st, "d1") == "fr"
    assert coordination.list_lang(st, "d2") == "en" and coordination.list_lang({}, "d2") == "fr"


def test_email_en_anglais():
    subj, text, html = coordination.email_content(ORG, RES, "general list", "tok" * 10, lang="en")
    assert subj == "Pre-alert - Storm, high winds, thunderstorms - Marked level"
    assert "1. What we observe" in text and "3. Estimated potential impact" in text and "shortfall ≈ 36 calls / 30 min" in text
    assert "retour.html?t=" in text and "&lang=en" in text and "Useful – Actions have been taken accordingly" in html and "&amp;r=10" in html
    assert "Pré-alerte" not in text and "Decision-support tool" in text


def test_email_francais_inchange():
    subj, text, html = coordination.email_content(ORG, RES, "liste générale", "tok" * 10)
    assert subj == "Pré-alerte - Tempête, vent violent, orages - Niveau marqué"
    assert "1. Ce qui est observé" in text and "manque ≈ 36 appels / 30 min" in text and "&lang=en" not in text
    assert "Votre retour (liste générale, 10 secondes, sans connexion) :" in text and "Utile – actions engagées en conséquence" in html and "#c" in html
    s2, t2, _ = coordination.email_content(ORG, None, "HAB", None, test=True, lang="en")
    assert s2.startswith("[Angor] TEST") and "no real pre-alert" in t2


# ------------------------------------------------------------------ v0.131 : ensembles de risques réutilisables
def test_ensembles_de_risques_dans_le_profil():
    st = {"risk_sets": [{"id": "rs1", "name": "Météo", "patterns": ["TEMPETE", "CRUE"]}, {"id": "rs2", "name": "Social", "patterns": ["GREVE"]}],
          "desk_alerts": {"d1": {"emails": ["hab@exemple.fr"], "sets": ["rs1", "rs2", "inconnu"], "patterns": ["CRUE", "FROID"]},
                          "d2": {"emails": ["trav@exemple.fr"], "sets": ["rs2"]}}}
    assert coordination.desk_profile(st, "d1")["patterns"] == ["CRUE", "FROID", "TEMPETE", "GREVE"]
    assert coordination.desk_profile(st, "d2")["patterns"] == ["GREVE"]
    st["alert_emails"] = []
    assert [x[0] for x in coordination.mailing_lists(st, R, DESKS)] == ["d1"]           # TEMPETE via l'ensemble Météo
    greve = dict(R, code="GREVE", impacts=[])
    assert [x[0] for x in coordination.mailing_lists(st, greve, DESKS)] == ["d1", "d2"]


def test_ensembles_dans_le_back_office():
    # v0.134 : les ensembles de scénarios (v0.131) laissent la place aux bundles de risques Angor
    for k in ("function bundleDialog(", "function familyDialog(", "st.risk_bundles =", "st.risk_families =", "STARTER_BUNDLES",
              "name=\"dk-mode\" value=\"auto\"", "Bundles de risques", "renderRisks", "'Risques & bundles'"):
        assert k in ADMIN, k
    en = json.loads((ROOT / "tools" / "i18n_en.json").read_text(encoding="utf-8"))
    assert en["Faisceaux"] == "Scenarios"


def test_zones_et_plateaux_suivis_en_menus_v0141():
    from veille import coordination
    reg = coordination.region_countries()
    rid = next(iter(reg))
    got = coordination.org_watch({"watch_countries": ["fr"], "watch_regions": [rid]})
    assert got[0] == "FR" and set(reg[rid]) <= set(got) and len(got) == len(set(got))
    assert coordination.org_watch({}) == ["FR"] and coordination.org_watch({"watch_countries": ["X1"]}) == ["FR"]
    assert set(reg[rid]) <= set(coordination.effective_watch({"watch_regions": [rid]}, []))
    # un seul menu « régions puis pays » (Organisation et fenêtre Plateau), plateaux suivis en menu déroulant
    assert "multiZones('o-zones', 'Pays suivis dans la veille Angor'" in ADMIN and "multiZones('dk-zones'" in ADMIN
    assert "watch_regions: zr.regions, watch_countries_pick: zr.countries" in ADMIN and 'id="o-countries"' not in ADMIN
    assert "multi('m-dk-' + i, 'Plateaux suivis'" in ADMIN and "data-desk=" not in ADMIN


def test_jeu_de_demonstration_4_plateaux_v0156():
    import re as _re
    js = (ROOT / "docs" / "coordination-demo.js").read_text(encoding="utf-8")
    from veille import coordination
    risks = set(coordination.ANGOR_RISKS)
    for code in ("HAB", "AUTO", "TRAV", "SUR"):
        block = _re.search(code + r": \{ name: 'Démo[^}]*risks: \[([^\]]*)\]", js)
        assert block, code
        used = set(_re.findall(r"'(\w+)'", block.group(1)))
        assert used and used <= risks, (code, used - risks)
    assert "events: { on: true, min_sev: 3 }" in js and "auto_anticipation: true" in js and "@" not in js.split("*/", 1)[1]
    assert "window.AngorDemo.run(" in ADMIN and "coordination-demo.js?v=" in (ROOT / "docs" / "coordination-admin.html").read_text(encoding="utf-8")
