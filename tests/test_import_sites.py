"""Import des sites en CSV (v0.104, P0 n° 10) : lecture du fichier, coordonnées, villes, homonymes, doublons, adresses.
Les fonctions de docs/import-sites.js sont exécutées sous Node."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from veille import publish, vault

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "docs" / "import-sites.js"

ENV = r"""
const countries = [{ iso2: 'FR', iso3: 'FRA', name_fr: 'France', name_en: 'France' }, { iso2: 'NG', name_fr: 'Nigéria', name_en: 'Nigeria' },
  { iso2: 'PT', name_fr: 'Portugal', name_en: 'Portugal' }, { iso2: 'GB', name_fr: 'Royaume-Uni', name_en: 'United Kingdom' },
  { iso2: 'US', name_fr: 'États-Unis', name_en: 'United States' }];
const idx = I.index([['Lagos', 'NG', 6.455, 3.394, 15388000], ['London', 'GB', 51.509, -0.126, 8961989, 'Londres|Paris'], ['Paris', 'FR', 48.853, 2.349, 2138551],
  ['Lagos', 'PT', 37.102, -8.673, 31049], ['Springfield', 'US', 37.215, -93.298, 169176], ['Springfield', 'US', 42.101, -72.59, 155929],
  ['Saint-Étienne', 'FR', 45.434, 4.39, 176280, 'Saint-Etienne'], ['Lyon', 'FR', 45.748, 4.847, 522969], ['Lyon', 'FR', 45.75, 4.85, 500000]]);
const countryAt = (la, lo) => (la > 42 && la < 51 && lo > -5 && lo < 8 ? 'FR' : la > 4 && la < 14 && lo > 3 && lo < 14 ? 'NG' : null);
const env = { countries, idx, countryAt, aliases: { 'grande bretagne': 'GB' } };
const read = txt => I.parse(txt).rows.map(r => I.locate(r, env));
const short = o => [o.status, o.lat ?? null, o.lon ?? null, o.notes.map(n => n[0])];
"""


def js(code):
    node = shutil.which("node")
    if not node:
        pytest.skip("node absent")
    script = f"global.window = {{}};\n{JS.read_text(encoding='utf-8')}\nconst I = window.AngorImport;\n{ENV}\nconst out = (() => {{ {code} }})();\nconsole.log(JSON.stringify(out));"
    res = subprocess.run([node, "-"], input=script, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout)


def test_lecture_separateurs_guillemets_encodage():
    out = js(r"""
      const a = I.parse('\uFEFFNom;Ville;Pays\r\n"Dépôt ""Nord""; quai 2";Lyon;France\r\n\r\nB;Lagos;Nigeria\r\n').rows;
      const b = I.parse('name,latitude,longitude\n"A, B",48.85,2.35').rows;
      const c = I.parse('Nom\tVille\nX\tLyon').rows;
      const cp = I.decode(Uint8Array.from([0x53, 0x69, 0xe8, 0x67, 0x65]).buffer), u8 = I.decode(new TextEncoder().encode('Siège').buffer);
      return [a, b, c, cp, u8];""")
    assert out[0] == [{"line": 2, "name": 'Dépôt "Nord"; quai 2', "city": "Lyon", "country": "France"},
                      {"line": 4, "name": "B", "city": "Lagos", "country": "Nigeria"}]
    assert out[1] == [{"line": 2, "name": "A, B", "lat": "48.85", "lon": "2.35"}] and out[2][0]["city"] == "Lyon"
    assert out[3] == out[4] == "Siège"


def test_fichiers_refuses_et_limite():
    out = js(r"""return [I.parse('').error, I.parse('ville\nLyon').error, I.parse('nom\nA').error, I.parse('nom;ville\n').error,
      (p => [p.rows.length, p.left])(I.parse('nom;ville\n' + 'A;Lyon\n'.repeat(1003)))];""")
    assert out == ["empty", "noname", "noplace", "norows", [1000, 3]]


def test_coordonnees_controlees():
    rows = ["A;48,8566;2,3522;France", "A;2,3522;48,8566;France", "A;6,45;3,39;France", "A;488566;2,35;France", "A;0;0;", "A;48,85;;France",
            "A;abc;2;France", "A;48.85;2.35;Atlantide"]
    out = js("return read(" + json.dumps("nom;latitude;longitude;pays\n" + "\n".join(rows)) + ").map(short);")
    assert out[0] == ["ok", 48.8566, 2.3522, []]
    assert out[1][0] == "check" and out[1][3] == ["swapped"]
    assert out[2][0] == "check" and out[2][3] == ["elsewhere"]
    assert [x[0] for x in out[3:7]] == ["error"] * 4 and all(x[3] == ["coords"] for x in out[3:7])   # jamais de repli silencieux
    assert out[7][0] == "ok" and out[7][3] == ["country"]
    one = js(r"""return read('nom;coordonnees\nA;48.85, 2.35\nB;"48,85 ; 2,35"').map(short);""")
    assert one == [["ok", 48.85, 2.35, []]] * 2


def test_villes_homonymes_et_autres_noms():
    out = js(r"""return read('nom;ville;pays\nA;Lagos;Nigeria\nB;Lagos;\nC;Springfield;US\nD;Londres;Grande-Bretagne\nE;saint etienne;FRA\nF;Trifouilly;France\n'
      + 'G;Paris;\nH;Lyon;France\nI;Paris;Atlantide').map(o => [o.status, o.iso || null, o.options ? o.options.map(c => c.iso) : 0]);""")
    assert out[0] == ["city", "NG", 0]
    assert out[1] == ["choose", None, ["NG", "PT"]]            # sans pays : on demande, la plus peuplée d'abord
    assert out[2] == ["choose", "US", ["US", "US"]]
    assert out[3] == ["city", "GB", 0] and out[4] == ["city", "FR", 0]
    assert out[5][0] == "error"
    assert out[6] == ["city", "FR", 0]                         # nom principal avant les autres noms
    assert out[7] == ["city", "FR", 0]                         # deux fiches à moins de 10 km = une ville
    assert out[8][0] == "error"                                # pays inconnu : pas de recherche mondiale


def test_rayon_type_gravite_et_format_du_site():
    out = js(r"""const r = read('nom;ville;pays;rayon (km);type;gravite\nA;Lyon;France;9999;site;3\nB;Lyon;France;x;Point d’intérêt;3\nC;Lyon;France;;poi;\nD;Lyon;France;12,4;usine;9');
      return r.map(o => [I.toSite(o), o.notes.map(n => n[0])]);""")
    base = {"lat": 45.748, "lon": 4.847}
    assert out[0] == [{"name": "A", **base, "radius_km": 500, "min_severity": 1}, ["radius", "sitesev"]]
    assert out[1] == [{"name": "B", **base, "radius_km": 25, "min_severity": 3, "kind": "poi", "categories": []}, ["radius"]]
    assert out[2][0]["min_severity"] == 2
    assert out[3] == [{"name": "D", **base, "radius_km": 12, "min_severity": 1}, ["type", "severity"]]


def test_doublons_avec_les_sites_et_dans_le_fichier():
    out = js(r"""const r = read('nom;ville;pays\nSiège;Lyon;France\nB;Paris;France\nb;Paris;France\nB;Lagos;Nigeria');
      I.markDuplicates(r, [{ name: 'SIEGE', lat: 45.7481, lon: 4.8471 }]); return r.map(o => [o.dup, I.ready(o)]);""")
    assert out == [[True, False], [False, True], [True, False], [False, True]]


def test_adresses_francaises():
    out = js(r"""const csv = 'nom;adresse;ville;pays;latitude;longitude\nA;1 rue X;Lyon;France;;\nB;1 rue X;Lagos;Nigeria;;\nC;1 rue X;Lyon;France;45,7;4,8\nD;1 rue X;Petitbourg;France;;';
      const f = (score, type) => ({ features: [{ geometry: { coordinates: [4.83, 45.76] }, properties: { score, type, label: '1 Rue X 69001 Lyon' } }] });
      const todo = read(csv).map(I.addressable), one = (i, j) => { const o = read(csv)[i]; I.applyAddress(o, j); return short(o).concat(I.addressable(o)); };
      return [todo, one(0, f(0.95, 'housenumber')), one(0, f(0.5, 'street')), one(0, f(0.9, 'municipality')), one(3, f(0.9, 'street')), one(3, { features: [] })];""")
    assert out[0] == [True, False, False, True]                 # ni hors de France, ni quand les coordonnées sont données
    assert out[1] == ["ok", 45.76, 4.83, [], False]
    assert out[2] == ["check", 45.76, 4.83, ["addrweak"], False]
    assert out[3] == ["city", 45.748, 4.847, ["addr", "addrnone"], False]   # on garde le centre-ville
    assert out[4][0] == "ok" and out[5][0] == "error"


def test_service_d_adresses_seulement_s_il_est_declare_et_demande():
    src = JS.read_text(encoding="utf-8")
    assert "tiers_techniques" in src and "geoOk ?" in src and src.count("runGeo()") == 2   # définition et bouton, aucun appel automatique
    assert set(re.findall(r"https?://[\w.]+", src)) == {"https://data.geopf.fr"}


def test_branchement_dans_la_carte():
    app, page = (ROOT / "docs" / "app-textes.js").read_text(encoding="utf-8") + (ROOT / "docs" / "app.js").read_text(encoding="utf-8"), (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert app.count("import_sites:") == 2 and "addEventListener('click', openImport)" in app
    assert page.index("import-sites.js?v=") < page.index('src="app.js') and 'id="btn-import-sites"' in page


def test_dictionnaire_des_villes(tmp_path, monkeypatch):
    def line(name, ascii_, alts, code, iso, pop):
        f = [""] * 19
        f[1], f[2], f[3], f[4], f[5], f[7], f[8], f[14] = name, ascii_, alts, "51.50853", "-0.12574", code, iso, str(pop)
        return "\t".join(f)
    (tmp_path / "data" / "geonames").mkdir(parents=True)
    (tmp_path / "data" / "geonames" / "cities15000.txt").write_text("\n".join([
        line("Gap", "Gap", "Gapp", "PPL", "FR", 40000), line("London", "London", "LON,Londres,Лондон,Londyn,London", "PPLC", "GB", 8961989),
        line("Orléans", "Orleans", "", "PPLA", "FR", 116000), line("Vaugirard", "Vaugirard", "", "PPLX", "FR", 230000)]), encoding="utf-8")
    monkeypatch.setattr(publish, "ROOT", tmp_path)
    monkeypatch.setattr(publish, "OUT_DIR", tmp_path / "out")
    assert publish.write_towns() == 3
    text = (tmp_path / "out" / "villes.js").read_text(encoding="utf-8")
    rows = json.loads(text[len("window.VS_VILLES = "):].rstrip().rstrip(";"))["cities"]
    assert rows == [["London", "GB", 51.509, -0.126, 8961989, "Londres|Londyn"], ["Orléans", "FR", 51.509, -0.126, 116000, "Orleans"],
                    ["Gap", "FR", 51.509, -0.126, 40000]]


def test_dictionnaire_public_des_deux_cotes():
    assert "villes.js" in vault.PUBLIC and "'villes.js'" in (ROOT / "docs" / "vault.js").read_text(encoding="utf-8")
