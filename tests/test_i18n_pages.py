"""Version anglaise des pages hors carte (v0.37) : dictionnaire complet, script présent, traducteur au navigateur."""
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import i18n_build  # noqa: E402


def test_tous_les_textes_des_pages_sont_traduits():
    _, missing = i18n_build.build(write=False)
    assert not missing, ("textes sans traduction : ajoutez-les dans tools/i18n_en.json puis lancez "
                         "python tools/i18n_build.py\n" + "\n".join(missing[:20]))


def test_dictionnaire_publie_a_jour():
    i18n_build.build(write=False)
    before = i18n_build.OUT.read_text(encoding="utf-8")
    i18n_build.build(write=True)
    assert i18n_build.OUT.read_text(encoding="utf-8") == before, "docs/data/i18n_en.js n'est pas à jour : python tools/i18n_build.py"


def test_chaque_page_charge_le_traducteur():
    for p in i18n_build.PAGES:
        src = (ROOT / "docs" / f"{p}.html").read_text(encoding="utf-8")
        head = src.split("</head>")[0]
        assert re.search(r'<script src="i18n-pages\.js(\?v=[\w]+)?"></script>', head), p


def test_traductions_coherentes():
    d = json.loads((ROOT / "tools" / "i18n_en.json").read_text(encoding="utf-8"))
    for fr, en in d.items():
        if fr.startswith("_"):
            continue
        assert isinstance(en, str) and en.strip(), fr
        assert not re.search(r"[éèàùçêâîôû]", en) or fr == en or "Fontenoy" in en or "Météo" in en or "é" in fr, (fr, en)
        # les marques de gabarit et les balises ne doivent pas disparaître ou apparaître à la traduction
        assert fr.count("%") == en.count("%"), fr


def test_extraction_gabarits_et_attributs():
    out = i18n_build.fragments_of('<span class="sev s' + i18n_build.SENT + '">gravité ' + i18n_build.SENT + '</span>')
    assert ("gravité", True) in out
    assert i18n_build.fragments_of('disabled title="Réservé aux administrateurs"') == [("Réservé aux administrateurs", False)]
    assert not i18n_build.displayable("rk-map") and not i18n_build.displayable("https://angor.fr")
    assert i18n_build.displayable("Membres")


def test_libelles_des_chaines_dans_le_dictionnaire():
    pairs = i18n_build.config_pairs()
    assert pairs and all(fr != en for fr, en in pairs.items())
    js = i18n_build.OUT.read_text(encoding="utf-8")
    fr, en = next(iter(pairs.items()))
    assert json.dumps(fr, ensure_ascii=False) in js and json.dumps(en, ensure_ascii=False) in js


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_traducteur_dans_un_dom_minimal(tmp_path):
    """Le dictionnaire publié est du JavaScript valide et le moteur exact + morceaux fonctionne."""
    import subprocess
    script = f"""
      global.window = {{}};
      require({json.dumps(str(i18n_build.OUT))});
      const D = window.VS_I18N_EN;
      if (D.exact['Enregistrer'] !== 'Save') throw new Error('Enregistrer absent');
      if (!Array.isArray(D.parts)) throw new Error('parts');
      console.log(Object.keys(D.exact).length);
    """
    r = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert int(r.stdout.strip()) > 1000
