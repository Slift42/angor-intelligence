"""Tri par IA (veille/ai.py) et socle commun (veille/llm.py), sans réseau : l'API est simulée (v0.31)."""
import json
from datetime import datetime, timezone

import pytest

from veille import ai, llm, press

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
SETTINGS = {"ai": {"enabled": True, "model": "claude-haiku-5-5", "thinking": "disabled", "effort": "low",
                   "monthly_budget_usd": 20, "max_items_per_run": 400}}


def test_requete_generation_5_sans_reflexion_effort_bas():
    body = llm.request(llm.config(SETTINGS), "sys", "hello", 100)
    assert body["model"] == "claude-haiku-5-5"
    assert body["thinking"] == {"type": "disabled"}
    assert body["output_config"] == {"effort": "low"}
    assert "temperature" not in body   # refusé par les modèles de génération 5


def test_requete_ancien_modele_reste_simple():
    cfg = llm.config({"ai": {"model": "claude-haiku-4-5"}})
    body = llm.request(cfg, "sys", "hello", 100)
    assert "thinking" not in body and "output_config" not in body


def test_cout_au_prix_du_modele():
    usage = {"input_tokens": 1_000_000, "output_tokens": 1_000_000}
    assert llm.cost(llm.config(SETTINGS), usage) == pytest.approx(0.60)
    assert llm.cost(llm.config({"ai": {"model": "claude-haiku-4-5"}}), usage) == pytest.approx(6.0)
    assert llm.cost(llm.config({"ai": {"model": "modele-inconnu"}}), usage) == pytest.approx(6.0)   # prudent
    assert llm.cost(llm.config({"ai": {"price_in_per_mtok": 2, "price_out_per_mtok": 0}}), usage) == 2


def test_compteur_mensuel_additionne_chaque_appel_a_son_prix():
    store = {}
    llm.account(store, {"ai": {"model": "claude-haiku-4-5"}}, NOW, {"input_tokens": 1_000_000, "output_tokens": 0})
    llm.account(store, SETTINGS, NOW, {"input_tokens": 1_000_000, "output_tokens": 0})
    assert llm.month_usage(store, NOW)["usd"] == pytest.approx(1.10)   # 1 $ (Haiku 4.5) + 0,10 $ (Haiku 5.5)


def test_fiche_nettoyee():
    f = ai.fiche({"relevant": True, "category": "riot", "severity": "9", "country": "fr", "physical": "?"})
    assert f["relevant"] is False and f["severity"] == 4 and f["country"] == "FR" and f["physical"] is None


def _fake_api(rows, calls):
    def post(url, body, headers=None, **kw):
        calls.append(body)
        return {"content": [{"type": "text", "text": json.dumps(rows)}],
                "usage": {"input_tokens": 2000, "output_tokens": 3000}}
    return post


def test_analyse_suit_l_ia_et_compte_le_cout(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    calls = []
    rows = [{"i": 1, "relevant": True, "physical": True, "category": "armed_conflict", "severity": 2, "country": "UA",
             "place": "Odesa", "title_fr": "t", "title_en": "t", "summary_en": "s", "summary_fr": "s"},
            {"i": 2, "relevant": False, "category": None}]
    monkeypatch.setattr(ai.http, "post_json", _fake_api(rows, calls))
    items = [{"title": "Russian forces strike apartment building in Odesa, fire breaks out", "outlet": "x"},
             {"title": "Sportivo Huracán de Arequipa cayó 3-2 ante Atlético Huracán", "outlet": "y"}]
    store = {}
    out = ai.analyze(items, store, SETTINGS, lambda *_: None, NOW)
    assert calls and calls[0]["thinking"] == {"type": "disabled"}
    assert out[items[0]["title"]]["category"] == "armed_conflict"
    assert out[items[1]["title"]]["relevant"] is False
    assert llm.month_usage(store, NOW)["usd"] == pytest.approx(2000 / 1e6 * 0.10 + 3000 / 1e6 * 0.50)
    # second passage : tout vient du cache, aucun nouvel appel
    ai.analyze(items, store, SETTINGS, lambda *_: None, NOW)
    assert len(calls) == 1


def test_erreur_api_ne_casse_pas_la_collecte(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")

    def boom(*a, **k):
        raise RuntimeError("400 invalid model")
    monkeypatch.setattr(ai.http, "post_json", boom)
    logs = []
    out = ai.analyze([{"title": "Gunmen kill 11 coal miners in southwestern Pakistan", "outlet": "x"}], {}, SETTINGS,
                     logs.append, NOW)
    assert out == {} and any("lot ignoré" in m for m in logs)


def test_consignes_couvrent_les_erreurs_du_jeu_de_controle():
    s = ai.SYSTEM.lower()
    for motif in ("huracán", "on this day", "forecasts and warnings", "judicial", "aid, funding", "albany",
                  "earthquake", "poster", "risk or a threat"):
        assert motif in s, motif


# ------------------------------------------------------------------ position d'un titre lu par l'IA
@pytest.fixture(scope="module")
def gaz():
    if not (press.GEONAMES_DIR / "cities15000.txt").exists():
        pytest.skip("dictionnaire GeoNames absent (téléchargé à la première collecte)")
    from veille import geo
    return press.Gazetteer(geo.Countries(), lambda *_: None).load()


def test_lieu_de_l_ia_dans_son_pays(gaz):
    it = {"title": "Clashes erupt in Albania’s capital as protesters call for Prime Minister Edi Rama to resign"}
    loc = press.ai_location({"place": "Tirana"}, it, "AL", "unrest", gaz, None)
    assert loc["country"] == "AL" and loc["place"] == "Tirana"


def test_ville_du_titre_seulement_dans_le_pays_de_l_ia(gaz):
    it = {"title": "Gaza protest on New York’s famous shopping street"}
    loc = press.ai_location({"place": None}, it, "PS", "unrest", gaz, None)
    assert loc.get("place") != "New York City"


# ------------------------------------------------------------------ jeu de contrôle et mesure (tools/eval_ia.py)
def test_jeu_de_controle_distinct_du_jeu_de_reglage():
    import csv
    from pathlib import Path
    here = Path(__file__).parent
    gold = {r["titre"] for r in csv.DictReader(open(here / "gold_tri.csv", encoding="utf-8"))}
    ctrl = list(csv.DictReader(open(here / "controle_tri.csv", encoding="utf-8")))
    assert len(ctrl) == 300 and not gold & {r["titre"] for r in ctrl}


def test_score_eval_ia():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import eval_ia
    rows = [{"titre": "a", "garder": "1", "categorie": "attack", "pays": "FR"},
            {"titre": "b", "garder": "0", "categorie": "", "pays": "FR"},
            {"titre": "c", "garder": "1", "categorie": "flood", "pays": "FR"}]
    fiches = [{"relevant": True, "physical": True, "category": "terrorism", "country": "FR"},
              {"relevant": True, "physical": False, "category": "unrest"},   # au Fil, pas sur la carte
              {"relevant": False}]
    res, errors = eval_ia.score(rows, fiches)
    assert res["precision"] == 1 and res["rappel"] == 0.5 and res["categorie"] == 1 and res["pays"] == 1


# ------------------------------------------------------------------ secrets (v0.31) : incident du 1er décembre 2026
def test_secret_colle_avec_un_saut_de_ligne(monkeypatch):
    from veille.config import secret
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-api03-abcdefghijklmnop\n")
    assert secret("ANTHROPIC_API_KEY") == "sk-ant-api03-abcdefghijklmnop"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "  \n")
    assert secret("ANTHROPIC_API_KEY") is None


def test_aucune_cle_dans_le_journal(monkeypatch):
    from veille.config import redact
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-api03-SECRETSECRETSECRET")
    msg = ("InvalidHeader: Invalid leading whitespace, reserved character(s), or return character(s) in header value: "
           "'sk-ant-api03-SECRETSECRETSECRET\\n'")
    out = redact(msg)
    assert "SECRET" not in out and "header value: ***" in out
    assert "SECRET" not in redact("clé sk-ant-xyz-AUTRECLEINCONNUE123 refusée")


def test_erreur_d_en_tete_journalisee_sans_la_cle(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-api03-SECRETSECRETSECRET")

    def boom(*a, **k):
        raise ValueError("Invalid return character in header value: 'sk-ant-api03-SECRETSECRETSECRET\\n'")
    monkeypatch.setattr(ai.http, "post_json", boom)
    logs = []
    ai.analyze([{"title": "Gunmen kill 11 coal miners in southwestern Pakistan", "outlet": "x"}], {}, SETTINGS,
               logs.append, NOW)
    assert logs and not any("SECRET" in m for m in logs)


# ------------------------------------------------------------------ grèves annoncées (v0.33) : IA → actualité → agenda
def test_date_annoncee_gardee_si_valide():
    f = ai.fiche({"relevant": True, "category": "unrest", "announced_date": "2026-12-03"})
    assert f["announced_date"] == "2026-12-03"
    assert ai.fiche({"category": "unrest", "announced_date": "jeudi"})["announced_date"] is None
    assert "announced_date" in ai.SYSTEM and "item date" in ai.prompt([{"title": "t", "date": "2026-12-01T08:00"}])
    assert "2026-12-01" in ai.prompt([{"title": "t", "date": "2026-12-01T08:00"}])


def test_agenda_greves_annoncees_regroupees():
    from datetime import date
    from veille import agenda
    news = [{"title": "Grève SNCF : préavis pour jeudi", "category": "unrest", "country": "FR", "announced": "2026-12-03", "date": "2026-12-01T08"},
            {"title": "SNCF strike called for Thursday", "category": "unrest", "country": "FR", "announced": "2026-12-03", "date": "2026-12-01T09"},
            {"title": "Tempête attendue jeudi", "category": "storm", "country": "FR", "announced": "2026-12-03"},
            {"title": "Grève passée", "category": "unrest", "country": "FR", "announced": "2026-11-20"}]
    out = agenda.announced(news, date(2026, 12, 1), date(2027, 1, 30))
    assert len(out) == 1 and out[0]["type"] == "strike" and out[0]["iso"] == "FR" and "2 articles" in out[0]["note_fr"]
    assert "SNCF" in out[0]["note_fr"] and out[0]["src"] == "Presse (Angor)"


def test_qualite_du_tri_hebdomadaire():
    """v0.33 : étiquetage hebdomadaire de 40 événements IA dans Administration → Qualité du tri (admins seulement)."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    sql = (root / "supabase" / "schema.sql").read_text(encoding="utf-8")
    t = sql.split("create table if not exists public.triage_labels")[1].split("-- ----")[0]
    assert "enable row level security" in t and "using (private.is_admin()) with check (private.is_admin())" in t
    assert "revoke all on public.triage_labels from anon" in t and "'ok', 'categorie', 'faux', 'incertain'" in t
    js = (root / "docs" / "admin.js").read_text(encoding="utf-8")
    assert "renderQuality" in js and "(e.tags || []).includes('ai')" in js and "on_conflict=week,item_id" in js
