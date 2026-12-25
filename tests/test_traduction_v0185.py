"""v0.185 : tout ce que le site affiche existe en français et en anglais (veille/traduction.py, AngorMem dans docs/vault.js)."""
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone

import pytest

from veille import traduction as T, vault
from veille.config import ROOT

NOW = datetime(2026, 12, 22, 21, 0, tzinfo=timezone.utc)
BOOK = {"Navidad": ("Noël", "Christmas"), "M 4.3 – Off Coast Of Antofagasta, Chile": ("M 4,3 – au large d'Antofagasta, Chili", "="),
        "RN 59 : route fermée (accident)": ("=", "RN 59: road closed (accident)"), "Chuva forte em Recife hoje": ("Fortes pluies à Recife aujourd'hui", "Heavy rain in Recife today"),
        "Éviter les rassemblements.": (None, "Avoid gatherings.")}


@pytest.fixture
def ia(monkeypatch):
    calls = []
    monkeypatch.setattr(T.llm, "available", lambda s, t: True)
    monkeypatch.setattr(T, "secret", lambda n: "cle")

    def post(url, body, headers=None, **k):
        text = body["messages"][0]["content"]
        langs = re.search(r": (.*)\n", text)[1].split(", ")
        rows = [json.loads(m) for m in re.findall(r'^\d+\. (?:\(place\) )?(".*")$', text, re.M)]
        calls.append((langs, rows))
        out = [{"i": i + 1, **{x: v for x, v in zip(T.LANGS, BOOK[t]) if x in langs}} for i, t in enumerate(rows) if t in BOOK]
        return {"content": [{"type": "text", "text": json.dumps(out)}], "usage": {"input_tokens": 100, "output_tokens": 100}}
    monkeypatch.setattr(T.http, "post_json", post)
    return calls


def translator(tmp_path, store=None):
    return T.Translator(store if store is not None else {}, {}, NOW, log=lambda m: None, path=tmp_path / "mem.json")


def ev(title, **k):
    return {"id": title[:4], "title": title, "date": "2026-12-22T20:00:00+00:00", "source": "X", **k}


def test_chaque_incident_dans_les_deux_langues(ia, tmp_path):
    evs = [ev("M 4.3 – Off Coast Of Antofagasta, Chile"), ev("RN 59 : route fermée (accident)"), ev("Chuva forte em Recife hoje", summary="Éviter les rassemblements."),
           ev("Lu par l'IA", title_fr="A", title_en="B", summary="In English already.", summary_fr="C", tags=["press"])]
    tr = translator(tmp_path)
    assert T.events(tr, evs) == {"total": 4, "missing": 0}
    assert evs[0]["title_fr"].startswith("M 4,3 – au large") and evs[0]["title_en"] == evs[0]["title"]
    assert evs[1]["title_en"] == "RN 59: road closed (accident)" and evs[2]["title_en"] == "Heavy rain in Recife today"
    assert evs[2]["summary_en"] == "Avoid gatherings." and (evs[3]["title_fr"], evs[3]["title_en"]) == ("A", "B")
    tr.save()
    n = len(ia)
    again = [ev("RN 59 : route fermée (accident)")]
    T.events(translator(tmp_path), again)
    assert len(ia) == n and again[0]["title_en"] == "RN 59: road closed (accident)"        # jamais payé deux fois


def test_titre_change_retraduit(ia, tmp_path):
    e = ev("RN 59 : route fermée (accident)")
    T.events(translator(tmp_path), [e])
    e["title"] = "Chuva forte em Recife hoje"
    T.events(translator(tmp_path), [e])
    assert e["title_en"] == "Heavy rain in Recife today"


def test_reponse_douteuse_refusee():
    rows = [("k", "14 morts à Lyon le 22 décembre", False)]
    say = lambda v: T.parse(json.dumps([{"i": 1, "en": v}]), rows, ("en",))  # noqa: E731
    assert say("14 dead in Lyon on 22 December") == {"k": {"en": "14 dead in Lyon on 22 December"}}
    assert say("41 dead in Lyon on 22 December") == say("") == say("x" * 400) == T.parse("désolé", rows, ("en",)) == {}
    assert T.same_numbers("Rs1,025 per quintal", "1 025 roupies le quintal") and T.same_numbers("at 3:30 pm", "à 15 h 30")


def test_plafonds(ia, tmp_path):
    tr = translator(tmp_path, {"state": {"translation_usage": {"2026-12": {"usd": 99, "n": 0}}}})
    assert T.events(tr, [ev("Chuva forte em Recife hoje")])["missing"] == 1 and not ia      # plafond du mois
    tr = translator(tmp_path)
    tr.cfg.update(max_calls=1, batch=1)
    T.events(tr, [ev("Chuva forte em Recife hoje"), ev("RN 59 : route fermée (accident)")], share=1)
    assert len(ia) == 1


def test_chemins():
    d = {"countries": {"FR": {"a": ["x y", "z"], "id": "n"}}, "items": [{"t": "Titre", "l": "fr"}]}
    assert [t for t, _ in T.walk(d, "countries.**")] == ["x y", "z"]
    assert [(t, p["l"]) for t, p in T.walk(d, "items[].t")] == [("Titre", "fr")]
    assert T.worth("Navidad") and not T.worth("RN59") and not T.worth("https://a.b/c") and not T.worth("Lyon", "place") and T.worth("situé 717 m à l'est de Saint-Dié", "place")


def test_fichiers_et_page(ia, tmp_path):
    out = tmp_path / "data"
    (out / "country").mkdir(parents=True)
    (out / "calendar.js").write_text('window.VS_CALENDAR = {"events":[{"t_fr":"Navidad","t_en":"Navidad"}]};\n', encoding="utf-8")
    (out / "country" / "FR.js").write_text('(window.VS_CDETAIL = window.VS_CDETAIL || {})["FR"] = {"cities":[{"note":{"advice":["Éviter les rassemblements."]}}]};\n', encoding="utf-8")
    T.files(translator(tmp_path), out)
    assert "Noël" in (out / "tr" / "calendar.fr.js").read_text(encoding="utf-8")
    assert "Avoid gatherings." in (out / "tr" / "country" / "FR.en.js").read_text(encoding="utf-8")
    rows = T.calendar(translator(tmp_path), [{"t_fr": "Navidad", "t_en": "Navidad"}])
    assert rows == [{"t_fr": "Navidad", "t_en": "Navidad"}]                                # mémoire pas encore enregistrée


def test_coffre_meme_regle():
    assert vault.is_public("tr/guides.en.js") and not vault.is_public("tr/data.en.js") and not vault.is_public("tr/country/FR.en.js")
    js = (ROOT / "docs" / "vault.js").read_text(encoding="utf-8")
    names = set(re.findall(r"'(\w+)'", re.search(r"TR_FILES = new Set\(\[(.*?)\]", js)[1]))
    assert names == set(T.SPEC)                                                             # le site charge tout ce que le robot traduit


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_empreinte_identique_sur_la_page():
    js = (ROOT / "docs" / "vault.js").read_text(encoding="utf-8")
    fn = re.search(r"function trKey\(text\) \{.*?\n  \}", js, re.S)[0]
    texts = ["Navidad", "Éviter les rassemblements.", "عاجل | الحرس الثوري", "🔴 12 קטינים", "a" * 500, ""]
    out = subprocess.run(["node", "-e", fn + f";console.log(JSON.stringify({json.dumps(texts)}.map(trKey)))"], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == [T.key_of(t) for t in texts]


def test_aucun_titre_brut_dans_les_pages():
    """Garde-fou : un titre, un lieu ou un conseil venu des données passe toujours par la traduction avant l'affichage."""
    bad = []
    for name in ("app", "brief", "report", "incident", "rapport-sites", "coordination", "prealerte", "fiabilite", "risques"):
        for n, line in enumerate((ROOT / "docs" / f"{name}.js").read_text(encoding="utf-8").splitlines(), 1):
            for m in re.findall(r"esc\((?:e|n|x\.e|r\.attn\.e|ev)\.(?:title|headline|snippet|summary)(?: \|\| '')?\)", line):
                bad.append(f"{name}.js:{n} {m}")
    assert not bad, bad


def test_ia_repond_dans_la_langue_de_la_page():
    """22/12/2026 : la synthèse IA d'un brief anglais arrivait en français (le relais ne lit pas « lang »)."""
    for name in ("app", "brief"):
        assert "Answer entirely in English" in (ROOT / "docs" / f"{name}.js").read_text(encoding="utf-8")


def test_seconde_etape_a_son_propre_delai(ia, tmp_path):
    """25/12/2026 : 39 841 textes en attente, 3 à 6 traduits par collecte. Le délai courait depuis la première étape."""
    tr = translator(tmp_path)
    T.events(tr, [ev("Chuva forte em Recife hoje")])
    tr.t0 -= 1000                                       # crises, alertes, e-mails : plusieurs minutes entre les deux étapes
    tr.need("Navidad")
    assert tr.run() == 1


def test_fichiers_etales_et_dates(ia, tmp_path):
    out = tmp_path / "data"
    out.mkdir()
    (out / "calendar.js").write_text('window.VS_CALENDAR = {"events":[{"t_fr":"Navidad","t_en":"Navidad"}]};\n', encoding="utf-8")
    tr = translator(tmp_path)
    tr.cfg["files_from"] = "2027-01-01"
    T.files(tr, out)
    assert not ia
    tr.cfg.update(files_from="", files_per_day_usd=0)
    T.files(tr, out)
    assert not ia                                       # plafond du jour atteint
    tr.cfg["files_per_day_usd"] = 0.25
    T.files(tr, out)
    assert len(ia) == 1
