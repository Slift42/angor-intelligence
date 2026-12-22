"""Charte graphique « Cartographe » (v0.150) : polices auto-hébergées, jetons, logo sur chaque page."""
from pathlib import Path
import re

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_polices_de_la_charte_auto_hebergees():
    css = (DOCS / "vendor" / "fonts" / "fonts.css").read_text(encoding="utf-8")
    for fam in ("Newsreader", "Inter", "JetBrains Mono"):
        assert f"font-family: '{fam}'" in css, fam
    for u in re.findall(r"url\(files/([^)]+)\)", css):
        assert (DOCS / "vendor" / "fonts" / "files" / u).exists(), u
    assert "googleapis" not in css and "Instrument" not in css


def test_chaque_page_charge_la_charte_et_porte_le_logo():
    for p in DOCS.glob("*.html"):
        s = p.read_text(encoding="utf-8")
        assert "brand.css?v=" in s, p.name
        if 'class="brand"' in s or "brand-name" in s:
            assert 'class="logo-mark' in s, p.name


def test_jetons_papier_et_encre():
    acc = (DOCS / "account.css").read_text(encoding="utf-8")
    assert "--bg: #F3EFE6" in acc and "--bg: #14171C" in acc and '"Inter"' in acc
    brand = (DOCS / "brand.css").read_text(encoding="utf-8")
    assert "--brand-red: #C8452C" in brand and "--brand-red: #E0613F" in brand and "--serif:" in brand
    assert (DOCS / "icons" / "logo.svg").exists()


def test_carte_et_graphiques_aux_couleurs_v0151():
    app = (DOCS / "app-textes.js").read_text(encoding="utf-8") + (DOCS / "app.js").read_text(encoding="utf-8")
    assert "function paperStyle(gl)" in app and "else if (!dark && mode !== 'bright') paperStyle(gl)" in app
    assert "#1A2536" not in app and "'#257de0'" not in (DOCS / "coordination.js").read_text(encoding="utf-8")
    assert "--sev4: #F0584A" in (DOCS / "app.css").read_text(encoding="utf-8")


def test_animations_et_ornements_v0152():
    brand = (DOCS / "brand.css").read_text(encoding="utf-8")
    for k in ("@keyframes lm-draw", ".boot {", ".card h2::before", "--contour-img", "footer.foot-legal::before", "html.theme-anim"):
        assert k in brand, k
    assert brand.count("prefers-reduced-motion") >= 1 and ".boot { display: none; }" in brand
    idx = (DOCS / "index.html").read_text(encoding="utf-8")
    assert 'class="boot" id="boot"' in idx and 'pathLength="100"' in idx
    assert "b.classList.add('gone')" in (DOCS / "app-textes.js").read_text(encoding="utf-8") + (DOCS / "app.js").read_text(encoding="utf-8")


def test_emails_et_documents_aux_couleurs_v0153():
    from veille import coordination, mail_style
    s, t, h = coordination.email_content({"name": "Pilot Centre"}, {}, "Plateau <HAB>", "tok", test=True)
    assert h.startswith("<!doctype html>") and mail_style.RED in h and "Angor</span>" in h and "ESSAI" in h
    assert "Plateau &lt;HAB&gt;" in h and "<HAB>" not in h                      # le nom de liste reste échappé
    for v in ("acted", "known", "irrelevant"):
        assert mail_style.VERDICT[v] in h
    for f in ("brief_mail.py", "alertes_sites.py", "seuils.py"):
        src = (DOCS.parent / "veille" / f).read_text(encoding="utf-8")
        assert "M.shell(" in src and "#13263d" not in src, f
    assert 'class="c-brand"><svg class="c-mark"' in (DOCS / "report.js").read_text(encoding="utf-8")


def test_contraste_risque_et_effacer_notifications_v0154():
    app = (DOCS / "app-textes.js").read_text(encoding="utf-8") + (DOCS / "app.js").read_text(encoding="utf-8")
    assert "--risk5: #9E2320" in (DOCS / "app.css").read_text(encoding="utf-8")
    assert "Math.min(0.85, lightOp * k * 1.45)" in app and "rgba(59,58,54,.55)" in app
    assert "function clearNotifs()" in app and "store.set('vs-notif-seen'" in app and "$('#notif-clear')" in app
    assert "notif_clear: 'Clear notifications'" in app and "notif_clear: 'Effacer les notifications'" in app


def test_retours_notes_et_commentaires_v0155():
    from veille import coordination, coordination_events, mail_style
    assert "Useful – Actions have been taken accordingly" in coordination.TXT["en"]["verdicts"]["acted"]
    t, h = mail_style.feedback("x" * 30, "fr", coordination.TXT["fr"]["verdicts"], list_name="HAB")
    assert h.count("&amp;r=") == 10 and "#c" in h and "Non pertinent" in h and "r=10" in t
    js = (DOCS / "retour.js").read_text(encoding="utf-8")
    assert "ops_feedback_answer2" in js and "name=\"r\"" in js and "preR" in js
    sql = (DOCS.parent / "supabase" / "coordination.sql").read_text(encoding="utf-8")
    assert "add column if not exists relevance smallint check (relevance between 1 and 10)" in sql and "ops_feedback_answer2" in sql
    assert "M.shell(inner, lang," in (DOCS.parent / "veille" / "coordination_events.py").read_text(encoding="utf-8")
    assert coordination_events  # module importable


def test_demo_et_bouton_notifications_v0164():
    """v0.164 : le jeu de démonstration n'échoue plus (« All object keys must match ») et le bouton est toujours visible."""
    import json
    import subprocess
    out = subprocess.run(["node", "-e", "global.window=global;require('./docs/coordination-anticipation.js');"
                          "const A=window.AngorAnticipation;const r=A.patternRows(A.DEFAULT_PATTERNS.concat([{code:'X',name:'x'}]),'o');"
                          "console.log(JSON.stringify([r.length,new Set(r.map(x=>Object.keys(x).join())).size,r[r.length-1]]))"],
                         cwd=DOCS.parent, capture_output=True, text=True, check=True).stdout
    n, kinds, last = json.loads(out)
    assert kinds == 1 and n >= 17 and last["effect"] == "demande" and last["window_h"] == 48 and last["org_id"] == "o"
    for f in ("coordination-demo.js", "coordination-admin.js"):
        js = (DOCS / f).read_text(encoding="utf-8")
        assert "AngorAnticipation.patternRows(D," in js and "D.map(p => Object.assign(" not in js, f
    app = (DOCS / "app-textes.js").read_text(encoding="utf-8") + (DOCS / "app.js").read_text(encoding="utf-8")
    assert "notif_none:" in app and "'p:' + e.id" in app


def test_kpi_anglais_et_bouton_icone_v0164():
    """v0.164 : libellés KPI traduisibles (nœuds séparés) et bouton « Effacer » en icône seule."""
    import json
    kl = (DOCS / "kpi-lib.js").read_text(encoding="utf-8")
    assert "'pertinence moyenne', ' (' + rs.length" in kl and "<span>${h >= 0 ? 'avant' : 'après'}</span>" in kl
    assert "<span>${h >= 0 ? 'avant' : 'après'}</span>" in (DOCS / "coordination.js").read_text(encoding="utf-8")
    en = json.loads((DOCS.parent / "tools" / "i18n_en.json").read_text(encoding="utf-8"))
    assert en["« utile, on a agi »"] == "“useful, we acted”" and en["pertinence moyenne"] == "average relevance" and en["avant"] == "ahead"
    # v0.165 : le bouton a quitté les onglets pour la carte, au-dessus de la légende
    css, html = (DOCS / "app.css").read_text(encoding="utf-8"), (DOCS / "index.html").read_text(encoding="utf-8")
    assert ".sub-clear" not in css and ".map-stack .legend { position: static; }" in css
    assert html.index('id="notif-clear"') < html.index('id="legend"') and 'class="map-stack"' in html
