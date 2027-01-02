"""v0.231 : docs/avis-journal.js (bandeau, phrases, critères de départ et de retour) sous Node ; pages Salle de crise et Comparer."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

DATA = """
const NOW = Date.parse('2027-01-02T17:00:00Z'), t = h => new Date(NOW - h * 36e5).toISOString(), adv = (b, m) => ({ level: b, base: b, max: m || b });
const D = {
  avis_journal: [
    { at: t(1), iso: 'QA', src: 'MEAE (France)', from: 1, to: 3, from_max: 1, to_max: 3, dir: 'up' },
    { at: t(5), iso: 'BH', src: 'US State Dept', from: 3, to: 4, from_max: 3, to_max: 4, dir: 'up' },
    { at: t(6), iso: 'QA', src: 'US State Dept', from: 3, to: 4, from_max: 3, to_max: 4, dir: 'up' },
    { at: t(8), iso: 'FR', src: 'Canada', from: 1, to: 2, from_max: 1, to_max: 2, dir: 'up' },
    { at: t(100), iso: 'TT', src: 'US State Dept', from: 3, to: 2, from_max: 3, to_max: 2, dir: 'down' },
    { at: t(200), iso: 'PK', src: 'FCDO (UK)', from: 3, to: 3, from_max: 3, to_max: 4, dir: 'up' }],
  avis_ecarts: [{ iso: 'BH', src: 'MEAE (France)', others: [['US State Dept', 4], ['FCDO (UK)', 3]] }],
  alertes_locales: [
    { iso: 'QA', status: 'levee', at: t(5), lifted: t(4.8), source: 'QNA', url: 'u', log: [{ at: t(4.8), k: 'levee' }, { at: t(5), k: 'alerte' }, { at: t(9), k: 'alerte' }, { at: t(10), k: 'alerte' }] },
    { iso: 'KW', status: 'active', at: t(2), source: 'QNA', url: 'u', log: [{ at: t(2), k: 'defense' }] },
    { iso: 'JO', status: 'active', at: t(20), source: 'QNA', url: 'u', log: [{ at: t(20), k: 'defense' }] },
    { iso: 'IQ', source: 'QNA', air: { status: 'ferme', at: t(2) }, log: [{ at: t(2), k: 'ciel', url: 'u' }] }],
  countries: {
    QA: { level: 3, advisories: { 'US State Dept': adv(4), 'FCDO (UK)': adv(3) }, air: { level: 2, fr: 'France, vigilance accrue.', en: 'France: caution.', until: '2027-01-13' } },
    IQ: { level: 5, advisories: { 'US State Dept': adv(4), 'MEAE (France)': adv(4) }, air: { level: 5, fr: 'France, ne pas entrer.', en: 'x', until: null } },
    KW: { level: 3, advisories: { 'US State Dept': adv(4), 'MEAE (France)': adv(4) } },
    EE: { level: 1, advisories: { 'US State Dept': adv(3), 'MEAE (France)': adv(1) } },
    PT: { level: 1, advisories: { 'US State Dept': adv(1), 'MEAE (France)': adv(1) } } },
  events: [1, 2, 3].map(i => ({ id: 'e' + i, country: 'IQ', severity: 4, category: 'armed_conflict', date: t(i * 5) })),
  status: [{ id: 'dgac_survol', name: 'DGAC', ok: true, last_success: t(1) }, { id: 'easa_czib', name: 'EASA', ok: false, last_success: t(30) }] };
const A = window.AngorAvis;
"""


def node(expr):
    src = "globalThis.window = globalThis;\n" + (DOCS / "avis-journal.js").read_text(encoding="utf-8") + DATA + f"\nconsole.log(JSON.stringify({expr}));"
    r = subprocess.run(["node", "-e", src], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def test_periodes_bandeau_et_phrases():
    assert node("[24, 168, 720].map(h => A.changes(D, h, null, NOW).length)") == [4, 5, 6]
    assert node("A.changes(D, 720, ['QA'], NOW).length") == 2
    b = node("A.banner(D, NOW)")
    assert [x["iso"] for x in b["up"]] == ["QA", "BH"] and b["up"][0]["n"] == 2          # France 1 → 2 au Canada : pas un pays déconseillé
    s = node("A.sentence(D.avis_journal[5], 'fr')")
    assert s["zone"] and (s["from"], s["to"]) == (3, 4) and s["gov"] == "Royaume-Uni"     # une région seulement
    g = node("[A.gap(D, 'BH', 'fr'), A.gap(D, 'QA', 'fr')]")
    assert "France" in g[0] and "États-Unis (4)" in g[0] and g[1] == ""


def test_alerte_en_cours_levee_ou_sans_nouvelle():
    st = node("['QA', 'KW', 'JO', 'PT'].map(i => (A.alert(D, i, 'fr', NOW) || {}).state || null)")
    assert st == ["lifted", "active", "silent", None]
    assert "3 alertes en 24 h" in node("A.alert(D, 'QA', 'fr', NOW).text") and "levée non vue" in node("A.alert(D, 'JO', 'fr', NOW).text")
    sky = node("A.air(D, 'IQ', 'fr', NOW)")
    assert sky["closed"] and sky["level"] == 5 and sky["text"].startswith("Fermé par les autorités (2 h). France")
    f = node("A.freshness(D, NOW)")
    assert [x["ok"] for x in f] == [True, False]


def test_criteres_depart_et_retour():
    c = {x["id"]: x for x in node("A.criteria(D, 'IQ', NOW)")}
    assert c["avis"]["out"] and c["ciel"]["out"] and c["faits"]["out"] and not c["alerte"]["out"] and c["faits"]["back"] is False
    iq = node("A.advise(D, 'IQ', [], NOW)")
    assert iq["level"] == 4 and "voie aérienne" in iq["fr"]
    assert "aucune sortie sûre connue" in node("A.advise(D, 'IQ', ['route'], NOW)")["fr"]
    assert node("A.advise(D, 'KW', [], NOW)")["fr"].startswith("Mise à l’abri sur place")         # alerte en cours : l'abri d'abord
    assert node("A.advise(D, 'QA', [], NOW)")["level"] == 2        # un seul critère, mais les États-Unis déconseillent formellement : plancher
    ee = node("A.advise(D, 'EE', [], NOW)")
    assert ee["level"] == 1 and ee["hits"] == 0 and "ordinaire" not in ee["fr"]       # jamais « suivi ordinaire » sous un avis défavorable
    pt = node("[A.advise(D, 'PT', [], NOW), A.comeback(D, 'PT', NOW)]")
    assert pt[0]["level"] == 0 and pt[1]["ready"] and [x["id"] for x in pt[1]["unk"]] == ["alerte"]   # source non suivie : à vérifier, jamais « rempli »
    txt = (DOCS / "avis-journal.js").read_text(encoding="utf-8") + (DOCS / "comparer.js").read_text(encoding="utf-8")
    assert "no-go" not in txt.lower() and "feu vert" not in txt.lower()                           # une recommandation, pas un verdict


def test_pages_presentes_et_reservees():
    for p in ("salle", "comparer"):
        h = (DOCS / f"{p}.html").read_text(encoding="utf-8")
        assert "avis-journal.js" in h and f"{p}.js" in h and 'data-need="data.js data_older.js"' in h and 'content="noindex"' in h
        assert f"'{p}.html'" in (DOCS / "sw.js").read_text(encoding="utf-8")
    assert "avis-banner" in (DOCS / "index.html").read_text(encoding="utf-8")
