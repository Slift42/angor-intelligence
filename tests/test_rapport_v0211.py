"""v0.211 : rapport hebdomadaire demandé depuis l'onglet Analyste IA : réglages, langues, file, plafond, envoi retenu."""
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import radar
from tests.test_radar import FakeAPI, FakeSMTP, SerialPool, card, ev, reply, section
from tools import build_radar_zones
from veille.radar import demandes, edition, lang, mailer, pack, render, storage, writer
from veille.radar import options as opt

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = json.loads((ROOT / "config" / "radar.json").read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 28, 6, 0, tzinfo=timezone.utc)      # lundi


@pytest.fixture(autouse=True)
def english_after():
    yield
    lang.use("en", 7)
    render.MARK.set("H&S")


@pytest.mark.parametrize("bad", [{"theme": "x"}, {"lang": "de"}, {"zones": ["ZZ"]}, {"zones": "FR"}, {"period": "custom", "from": "2026-12-20", "to": "2026-12-01"},
                                 {"period": "custom", "from": "2026-10-01", "to": "2026-12-01"}, {"format": "xl"}])
def test_reglages_inconnus_refuses(bad):
    with pytest.raises((ValueError, TypeError)):
        opt.clean(bad)


def test_zones_regions_et_pays():
    s = opt.scope(opt.clean({"zones": ["04", "FR", "SA"]}))
    assert s == {"04": None, "10": ["SA"]}
    assert len(opt.scope(opt.clean({}))) == 14
    assert opt.region_name("10", ["SA"], "fr") == "Moyen-Orient : Arabie saoudite"


@pytest.mark.parametrize("period,a,b", [("week", "2026-12-21", "2026-12-27"), ("two_weeks", "2026-12-14", "2026-12-27"), ("month", "2026-11-01", "2026-11-30"), ("last7", "2026-12-21", "2026-12-27")])
def test_memes_dates_dans_la_page_et_le_robot(period, a, b):
    got = [d.date().isoformat() for d in opt.bounds(opt.clean({"period": period}), NOW)]
    assert got == [a, b]
    if shutil.which("node"):
        js = ("globalThis.window={AngorAccount:{},AngorRadarZones:{regions:[]}};" + (ROOT / "docs" / "rapport-ia.js").read_text(encoding="utf-8")
              + f"\nconsole.log(JSON.stringify(window.AngorRapport.dates({{period:'{period}'}}, {int(NOW.timestamp() * 1000)})))")
        assert json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout) == got


def test_envoi_automatique_au_bon_moment():
    week = opt.clean({})
    assert opt.due(week, NOW) and not opt.due(week, NOW.replace(hour=3)) and not opt.due(week, NOW.replace(day=31))
    two = opt.clean({"period": "two_weeks"})
    assert opt.due(two, NOW) != opt.due(two, datetime(2027, 1, 4, 6, tzinfo=timezone.utc)) != opt.due(two, datetime(2027, 1, 11, 6, tzinfo=timezone.utc))
    assert opt.due(opt.clean({"period": "month"}), datetime(2027, 1, 1, 6, tzinfo=timezone.utc))
    assert not opt.due(opt.clean({"period": "last7"}), NOW)


def test_paquet_limite_aux_zones_et_au_theme():
    d = "2026-12-23T10:00:00+00:00"
    store = {"events": {i: ev(i, country=c, category=k, date=d) for i, c, k in (("a", "SA", "attack"), ("b", "SA", "health"), ("c", "AE", "attack"), ("d", "FR", "attack"))}, "advisories": {}}
    p = pack.build(store, SETTINGS, NOW, agenda=[], options=opt.clean({"theme": "security", "zones": ["SA"]}))
    assert [r["code"] for r in p["regions"]] == ["10"] and [c["title"] for c in p["regions"][0]["candidates"]] == ["Event a"]
    text = writer.edition_prompt(p, p["regions"][0], "t")
    assert "SECURITY AND SAFETY ONLY" in text and "ONLY Saudi Arabia (SA)" in text and "SHORT" in text


def make(o, cards):
    o = opt.clean(o)
    p = pack.build({"events": {}, "advisories": {}}, SETTINGS, NOW, agenda=[], options=o)
    return edition.assemble(p, [section(r["code"], cards=[dict(c) for c in cards]) for r in p["regions"]], now=NOW), opt.engine(o, SETTINGS)


def test_theme_ecarte_les_autres_fiches_et_pas_de_region_ajoutee():
    e, _ = make({"theme": "health", "zones": ["10", "04"]}, [card(), card(id="c2", d="H")])
    assert [r["code"] for r in e["regions"]] == ["04", "10"] and all([c["d"] for c in r["cards"]] == ["H"] for r in e["regions"])
    assert e["regions"][0]["security"] == ""


@pytest.mark.parametrize("lg,words", [("fr", ("Ce qui a changé.", "Voyageur", "RENFORCÉ", "Semaine du", "Confirmé")), ("es", ("Qué cambió.", "Viajero", "REFORZADO", "Semana del", "Confirmado"))])
def test_mise_en_page_traduite(lg, words):
    e, eng = make({"lang": lg, "zones": ["10"], "format": "long"}, [card(changed="ZZ")])
    page = render.build_html(e, eng)
    assert f'<html lang="{lg}">' in page and all(w in page for w in words)
    for english in ("What changed", "Why it matters", "HEIGHTENED", "Before you land", "Evidence annex", "Reporting week", "__TOP__"):
        assert english not in page


def test_periode_plus_longue_ne_dit_pas_cette_semaine():
    e, eng = make({"lang": "fr", "period": "month"}, [card(pr="yellow")])
    page = render.build_html(e, eng)
    assert "cette semaine" not in page and "sur la période" in page


class FakeDB:
    """Base simulée : une ligne de réglages, des éditions en mémoire."""

    def __init__(self, conf, rows):
        self.conf, self.rows = conf, rows

    def get(self, path):
        if path.startswith("radar_settings"):
            return [self.conf]
        if "select=cost_usd" in path:
            return [{"cost_usd": r.get("cost_usd", 0)} for r in self.rows]
        if "auto_key=eq." in path:
            return [r for r in self.rows if r.get("auto_key")]
        if "status=in.(queued,to_send)" in path:
            return [dict(r) for r in self.rows if r["status"] in ("queued", "to_send")]
        return []

    def call(self, method, path, body=None, prefer=None):
        if method == "POST":
            self.rows.append({"id": f"n{len(self.rows)}", "status": "queued", **body})

    def patch(self, row_id, body, only=None):
        hit = [r for r in self.rows if r["id"] == row_id and (not only or r["status"] == only)]
        for r in hit:
            r.update(body)
        return hit


@pytest.fixture
def robot(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "LOCAL", tmp_path)
    monkeypatch.setattr(storage, "upload", lambda key, files, *a, **k: len(files))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("SMTP_HOST", "smtp.example")
    monkeypatch.setenv("SMTP_FROM", "alertes@example.org")
    monkeypatch.setattr(radar.pack, "load_store", lambda: {"events": {"1": ev("1")}, "advisories": {}})
    monkeypatch.setattr(radar.pack, "load_agenda", lambda: [])

    def chrome(args, log):
        out = next(a.split("=", 1)[1] for a in args if a.startswith(("--print-to-pdf=", "--screenshot=")))
        Path(out).write_bytes(b"%PDF-1.4")
        return True
    monkeypatch.setattr(render, "_run_chrome", chrome)
    answer = {"health": "h", "security": "s", "coverage": "full", "cards": [card()], "refs": section()["refs"]}
    monkeypatch.setattr(writer.http, "post_json", FakeAPI([reply(f"<edition>{json.dumps(answer)}</edition>"), reply("<check>{}</check>")] * 14))
    monkeypatch.setattr(radar.mailer.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(writer, "ThreadPoolExecutor", SerialPool)
    FakeSMTP.sent = []
    return lambda db: radar.file(SimpleNamespace(), SETTINGS, log=lambda *a: None, now=NOW, db=db)


def row(**kw):
    return {"id": "r1", "status": "queued", "options": {"zones": ["10"], "lang": "fr"}, "recipients": "a@example.com b@example.com", "cost_usd": 0, **kw}


def test_envoi_unique_en_francais_puis_adresses_effacees(robot):
    db = FakeDB({"monthly_usd": 10}, [row()])
    assert robot(db) == 0
    r = db.rows[0]
    assert (r["status"], r["sent_count"], r["recipients"]) == ("sent", 2, None)
    assert "Radar Santé et Sûreté – 27 DÉC. 2026" == FakeSMTP.sent[0]["Subject"]
    assert [p.get_filename() for p in FakeSMTP.sent[0].iter_attachments()] == ["Radar_Sante_et_Surete_2026-12-27.pdf", "Radar_Sante_et_Surete_2026-12-27.docx"]


def test_sans_destinataire_le_rapport_attend(robot):
    db = FakeDB({}, [row(recipients=None)])
    robot(db)
    assert db.rows[0]["status"] == "ready" and not FakeSMTP.sent


def test_plafond_du_mois_refuse_avant_toute_depense(robot):
    db = FakeDB({"monthly_usd": 10}, [row(), {"id": "old", "status": "sent", "cost_usd": 9.8}])
    robot(db)
    assert db.rows[0]["status"] == "failed" and db.rows[0]["note"] == "budget" and not writer.http.post_json.bodies


def test_credit_epuise_dit_et_rien_n_est_envoye(robot, monkeypatch):
    calls = []

    def dead(*a, **k):
        calls.append(1)
        raise RuntimeError("400 Your credit balance is too low")
    monkeypatch.setattr(writer.http, "post_json", dead)
    db = FakeDB({}, [row(options={"zones": ["10", "04", "07"]})])
    robot(db)
    assert db.rows[0]["note"] == "credit" and not FakeSMTP.sent and len(calls) == 1


def test_trop_de_lacunes_envoi_retenu():
    assert demandes.held({"regions": [{"coverage": "gap"}, {"coverage": "full"}]}) == "gaps:1"
    assert demandes.held({"regions": [{"coverage": "gap"}] + [{"coverage": "full"}] * 5}) is None


def test_edition_automatique_ajoutee_une_seule_fois():
    db, conf = FakeDB({}, []), {"auto": True, "recipients": "a@example.com", "options": {}}
    assert demandes.plan_auto(db, conf, NOW, lambda *a: None) and demandes.plan_auto(db, conf, NOW, lambda *a: None) is None
    assert len(db.rows) == 1 and demandes.plan_auto(FakeDB({}, []), {**conf, "auto": False}, NOW) is None


def test_adresses_separees_par_des_espaces():
    assert mailer.recipients("a@x.com b@y.fr\nc@z.org") == ["a@x.com", "b@y.fr", "c@z.org"]


def test_fichier_des_zones_a_jour():
    assert (ROOT / "docs" / "radar-zones.js").read_text(encoding="utf-8") == build_radar_zones.build()


def test_droits_et_robot():
    sql = (ROOT / "supabase" / "radar.sql").read_text(encoding="utf-8")
    assert sql.count("enable row level security") == 2 and sql.count("using (private.is_admin()) with check (private.is_admin())") == 2
    assert "auto        boolean not null default false" in sql
    wf = yaml.safe_load((ROOT / "tools" / "github-actions-radar.yml").read_text(encoding="utf-8"))
    steps = wf["jobs"]["radar"]["steps"]
    paid = [s for s in steps if "ANTHROPIC_API_KEY" in (s.get("env") or {})]
    assert len(paid) == 1 and "travail == 'oui'" in paid[0]["if"] and wf["jobs"]["radar"]["timeout-minutes"] < demandes.STALE_MIN
    page = (ROOT / "docs" / "rapport-ia.js").read_text(encoding="utf-8")
    assert not re.search(r"[\w.]+@(?!exemple)[\w-]+\.(fr|com)", page)


def test_ancien_robot_ne_depense_rien_sans_relecteur(robot, monkeypatch):
    monkeypatch.delenv("RADAR_REVIEWER", raising=False)
    monkeypatch.setattr(radar.config, "secret", lambda name: None)
    assert radar.preparer(SimpleNamespace(fin=None, sans_envoi=False), SETTINGS, log=lambda *a: None, now=NOW) == 1
    assert not writer.http.post_json.bodies
