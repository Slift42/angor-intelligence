"""v0.132 : une infobulle « i » à côté de chaque champ à remplir du back-office et de la Coordination."""
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def _tips():
    node = shutil.which("node")
    code = ("global.window={addEventListener(){}};global.document={addEventListener(){},documentElement:{}};"
            "global.MutationObserver=class{observe(){}};require(process.argv[1]);process.stdout.write(JSON.stringify(window.AngorTips.TIPS))")
    return json.loads(subprocess.run([node, "-e", code, str(DOCS / "coordination-tips.js")], capture_output=True, text=True, check=True).stdout)


def test_chaque_champ_a_son_infobulle():
    if not shutil.which("node"):
        return
    tips = _tips()
    labels = set()
    for f in ("coordination-admin.js", "coordination.js", "coordination-kpi-import.js"):
        s = (DOCS / f).read_text(encoding="utf-8")
        labels |= {x.strip() for x in re.findall(r'<label class="f"[^>]*>([^<$]+)', s)}
        labels |= {x for x in re.findall(r"multi\('[^']+', '([^']+)'", s)}
    assert not sorted(labels - set(tips)), "champ sans infobulle"
    assert all(len(v) > 20 for v in tips.values())


def test_infobulles_chargees_et_traduites():
    for page in ("coordination-admin.html", "coordination.html"):
        assert "coordination-tips.js?v=" in (DOCS / page).read_text(encoding="utf-8"), page
    assert ".tip-b" in (DOCS / "account.css").read_text(encoding="utf-8")
    assert '"coordination-tips.js"' in (ROOT / "tools" / "i18n_build.py").read_text(encoding="utf-8")
    if shutil.which("node"):
        en = json.loads((ROOT / "tools" / "i18n_en.json").read_text(encoding="utf-8"))
        assert all(en.get(" ".join(v.split())) for v in _tips().values())


def test_une_bulle_par_intitule_v0149():
    from pathlib import Path
    js = (Path(__file__).resolve().parents[1] / "docs" / "coordination-tips.js").read_text(encoding="utf-8")
    assert "el.closest('dialog') || el.closest('#body') || document" in js
    assert 'scope.querySelector(`.tip[data-tip="${CSS.escape(k)}"]`)' in js
