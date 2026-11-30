"""Tests du Health & Security Radar hebdomadaire (veille/radar, radar.py). Sans réseau, sans IA, sans Chrome :
l'API Anthropic, le serveur SMTP et Chrome sont simulés."""
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from xml.dom import minidom

import pytest

import radar
from veille.radar import checks, docx, edition, mailer, pack, regions, render, storage, writer

ROOT = Path(__file__).resolve().parent.parent
MONDAY = datetime(2026, 11, 30, 5, 15, tzinfo=timezone.utc)
FIXTURE = ROOT / "tests" / "fixtures" / "radar_edition.json"
SETTINGS = json.loads((ROOT / "config" / "radar.json").read_text(encoding="utf-8"))


def ev(id, country="SA", date="2026-11-24T10:00:00+00:00", severity=3, category="attack", source="Press", **kw):
    return {"id": id, "country": country, "date": date, "severity": severity, "category": category, "source": source,
            "title": f"Event {id}", "place": "Riyadh", "admiralty": "B2", "url": f"https://example.org/{id}", **kw}


# ------------------------------------------------------------------ régions et paquet
def test_every_angor_country_has_a_region():
    names = json.loads((ROOT / "config" / "country_names.json").read_text(encoding="utf-8"))["names"]
    assert [i for i in set(names.values()) if not regions.region_of(i)] == []
    assert regions.region_of("mx") == "01" and regions.region_of("SD") == "08" and regions.region_of("TR") == "04"
    assert len(regions.REGIONS) == 14


def test_week_bounds_monday_run_and_explicit_end():
    start, end = pack.week_bounds(MONDAY)
    assert (start.isoformat(), end.isoformat()) == ("2026-11-23T00:00:00+00:00", "2026-11-29T23:59:59+00:00")
    assert pack.week_bounds(MONDAY, "2026-11-22")[1].date().isoformat() == "2026-11-22"


def test_pack_filters_week_triage_and_groups_warnings():
    store = {"events": {e["id"]: e for e in [
        ev("in"), ev("old", date="2026-11-20T10:00:00+00:00"), ev("next", date="2026-11-30T01:00:00+00:00"),
        ev("noise", triage={"status": "noise"}), ev("quake", category="earthquake", severity=2, country="JP"),
        ev("w1", country="US", source="NWS", category="flood"), ev("w2", country="US", source="NWS", category="storm"),
    ]}, "advisories": {"us_advisories": {"name": "US State Dept", "data": {"SA": {"level": 3, "label": "Reconsider"}}}}}
    prev = {"advisories": {"SA": {"US": [2, 4, "Increased caution", "", ""]}}, "regions": [], "watch": []}
    p = pack.build(store, SETTINGS, MONDAY, prev=prev, agenda=[{"d": "2026-12-01", "iso": "EE", "type": "other", "t_en": "Border"}])
    me = next(r for r in p["regions"] if r["code"] == "10")
    assert [c["title"] for c in me["candidates"]] == ["Event in"]
    assert me["advisory_changes"] == [{"iso": "SA", "issuer": "US", "before": 2, "after": 3, "label": "Reconsider"}]
    na = next(r for r in p["regions"] if r["code"] == "01")
    assert na["candidates"] == [] and na["warnings"][0]["count"] == 2
    assert next(r for r in p["regions"] if r["code"] == "04")["agenda"][0]["title"] == "Border"
    assert p["events_in_week"] == 1


def test_score_prefers_severe_corroborated_events():
    weak = ev("a", severity=2, admiralty="D4")
    strong = ev("b", severity=4, corroboration={"independent": 5})
    assert pack.score(strong) > pack.score(weak)


# ------------------------------------------------------------------ contrôles
def card(**kw):
    base = {"id": "c1", "d": "S", "place": "Kuwait", "head": "Attack", "pr": "orange", "life": "New", "adv": "None",
            "ev": "Confirmed (Ministry of Defense)", "date": "26 Nov", "changed": "x", "why": "y", "trav": "z",
            "desk": "w", "refs": ["1"], "pin": [29.3, 47.9], "impact": 4}
    base.update(kw)
    return base


def section(code="10", cards=None, refs=None, **kw):
    return {"code": code, "name": regions.NAMES[code], "health": "h", "security": "s", "coverage": "full",
            "cards": cards if cards is not None else [card()],
            "refs": refs if refs is not None else {"1": {"publisher": "Reuters", "date": "2026-11-26", "url": "https://r.example/1"}},
            **kw}


def pack_stub():
    return {"week_start": "2026-11-23", "week_end": "2026-11-29", "freeze": "2026-11-29T23:59:59+00:00",
            "advisories": {}, "events_in_week": 3, "regions": []}


def test_americanize_keeps_case():
    assert checks.americanize("Travellers should practise; Colour") == "Travelers should practice; Color"


def test_assemble_fixes_ids_refs_and_unjustified_green():
    secs = [section(cards=[card(), card(id="c2", pr="green", ev="Press reports", refs=[])],
                    watch=[{"id": "c1", "event": "Gulf", "last_verified": "26 Nov", "uncertainty": "u", "trigger": "t"}],
                    closures=[{"id": "c2", "event": "e", "declared": "d", "shown_as": "Closed this week", "ref": "1"}]),
            section("08", refs={"1": {"publisher": "UN", "date": "2026-12-02", "url": "https://r.example/1"}})]
    e = edition.assemble(pack_stub(), secs)
    me = next(r for r in e["regions"] if r["code"] == "10")
    assert [c["id"] for c in me["cards"]] == ["10-S01", "10-S02"]
    assert me["cards"][1]["pr"] == "yellow"                         # vert sans autorité → jaune
    assert e["watch"][0]["id"] == "10-S01" and e["closures"][0]["id"] == "10-S02"
    assert list(e["refs"]) == ["R01"]                                 # même URL → une seule référence
    assert len(e["regions"]) == 14                                    # régions manquantes ajoutées
    assert any("absente" in i for i in e["log"]["checks"])
    assert e["brief"] == ["08-S01", "10-S01"]                  # même priorité et impact : ordre des identifiants


def test_reference_after_freeze_is_flagged():
    e = edition.assemble(pack_stub(), [section(refs={"1": {"publisher": "X", "date": "2 Dec 2026", "url": "https://x.example"}})])
    assert any("après la clôture" in i for i in e["log"]["checks"])


# ------------------------------------------------------------------ rédaction (API simulée)
class FakeAPI:
    """Réponses successives de l'API Anthropic ; garde les corps envoyés."""

    def __init__(self, replies):
        self.replies, self.bodies = list(replies), []

    def __call__(self, url, body, headers=None, timeout=None, retries=None):
        self.bodies.append(json.loads(json.dumps(body)))
        r = self.replies.pop(0) if self.replies else {"content": [{"type": "text", "text": "<check>{}</check>"}]}
        if isinstance(r, Exception):
            raise r
        return r


def reply(text, stop="end_turn", searches=0):
    return {"content": [{"type": "text", "text": text}], "stop_reason": stop,
            "usage": {"input_tokens": 1000, "output_tokens": 100, "server_tool_use": {"web_search_requests": searches}}}


def test_extract_reads_tagged_or_bare_json():
    assert writer.extract('blah <edition>{"a": 1}</edition>', "edition") == {"a": 1}
    assert writer.extract('Here: ```json\n{"a": 2}\n```', "edition") == {"a": 2}
    assert writer.extract("no json", "edition") is None


def test_call_continues_paused_turn_and_falls_back_on_old_tools():
    api = FakeAPI([RuntimeError("400 Client Error"), reply("<edition>{", stop="pause_turn", searches=2), reply('"x": 1}</edition>')])
    budget = writer.Budget(SETTINGS["ai"])
    text = writer.call("sys", "prompt", SETTINGS["ai"], budget, "m", writer._tools(SETTINGS["ai"], 3, 3), post=api)
    assert writer.extract(text, "edition") == {"x": 1}
    assert {t["type"] for t in api.bodies[1]["tools"]} == {"web_search_20250305", "web_fetch_20250910"}
    assert api.bodies[2]["messages"][-1]["role"] == "assistant"
    assert budget.searches == 2 and budget.usd > 0


def test_unreadable_answer_becomes_declared_coverage_gap():
    reg = {"code": "13", "name": "Pacific and Oceania"}
    out = writer.write_region(reg, {**pack_stub(), "regions": []}, SETTINGS["ai"], writer.Budget(SETTINGS["ai"]), "today",
                              post=FakeAPI([reply("sorry")]))
    assert out["coverage"] == "gap" and out["cards"][0]["pr"] == "gray"


def test_budget_cap_stops_new_regions():
    b = writer.Budget({**SETTINGS["ai"], "max_usd_per_edition": 0})
    out = writer.write_region({"code": "01", "name": "North America"}, pack_stub(), SETTINGS["ai"], b, "t", post=FakeAPI([]))
    assert out["coverage"] == "gap" and "plafond" in out["log"]["unavailable"][0]


def test_verifier_corrects_fields_without_dropping_cards():
    sec = section(cards=[card(changed="11 injured"), card(id="c2")])
    fixed = {"cards": [card(changed="eleven injured, per Saudi Civil Defense")],
             "issues": [{"id": "c1", "problem": "wording", "action": "corrected"}]}
    out = writer.verify_region(sec, pack_stub(), SETTINGS["ai"], writer.Budget(SETTINGS["ai"]),
                               post=FakeAPI([reply(f"<check>{json.dumps(fixed)}</check>")]))
    assert len(out["cards"]) == 2 and out["cards"][0]["changed"].startswith("eleven")
    assert "[contrôle] c1" in out["log"]["review"][0]


# ------------------------------------------------------------------ rendu
def test_html_has_every_region_and_card_anchor():
    e = json.loads(FIXTURE.read_text(encoding="utf-8"))
    page = render.build_html(e, SETTINGS)
    for r in e["regions"]:
        assert f'id="r{r["code"]}"' in page
        for c in r["cards"]:
            assert f'id="{c["id"]}"' in page
    assert "__FOOT__" not in page and "Evidence freeze 29 NOV 2026" in page


def test_map_callouts_do_not_overlap():
    e = json.loads(FIXTURE.read_text(encoding="utf-8"))
    idx = edition.card_index(e)
    placed = render.callouts([idx[i] for i in e["brief"] if idx[i].get("pin")])
    boxes = [(lx, ly, lx + render._label_w(c), ly + 16) for c, _, _, lx, ly in placed]
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            assert a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3]
    assert all(len(render.short_label(c)) <= 34 for c in idx.values())


def test_docx_is_valid_with_bookmarks_and_links(tmp_path):
    e = json.loads(FIXTURE.read_text(encoding="utf-8"))
    path = docx.build(e, SETTINGS, tmp_path / "r.docx")
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if name.endswith((".xml", ".rels")):
                minidom.parseString(z.read(name))
        doc = z.read("word/document.xml").decode()
        rels = z.read("word/_rels/document.xml.rels").decode()
    assert 'w:name="10-S01"' in doc and 'w:anchor="10-S01"' in doc and 'w:name="r14"' in doc
    assert rels.count("TargetMode=\"External\"") >= len(e["refs"])


# ------------------------------------------------------------------ e-mail
def test_recipients_parsing():
    assert mailer.recipients("A@x.com; b@y.fr,\nA@x.com, bad, Name <c@z.org>") == ["a@x.com", "b@y.fr", "c@z.org"]


class FakeSMTP:
    sent = []

    def __init__(self, host, port, timeout=None):
        self.host = host

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        pass

    def login(self, u, p):
        pass

    def send_message(self, msg):
        FakeSMTP.sent.append(msg)


def test_send_one_message_per_recipient_with_attachments(tmp_path, monkeypatch):
    monkeypatch.setenv("RADAR_SMTP_HOST", "smtp.example")
    monkeypatch.setenv("RADAR_FROM", "Radar <radar@example.org>")
    (tmp_path / "a.pdf").write_bytes(b"%PDF")
    (tmp_path / "a.docx").write_bytes(b"PK")
    FakeSMTP.sent = []
    n = mailer.send(["x@a.com", "y@b.com"], "S", "t", "<p>t</p>", [tmp_path / "a.pdf", tmp_path / "a.docx"], smtp=FakeSMTP)
    assert n == 2 and FakeSMTP.sent[0]["To"] == "x@a.com"
    types = [p.get_content_type() for p in FakeSMTP.sent[0].iter_attachments()]
    assert types == ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]


# ------------------------------------------------------------------ chaîne complète
@pytest.fixture
def pipeline(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "LOCAL", tmp_path / "radar")
    monkeypatch.delenv("SUPABASE_SERVICE_KEY", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("RADAR_SMTP_HOST", "smtp.example")
    monkeypatch.setenv("RADAR_FROM", "Radar <radar@example.org>")
    monkeypatch.setenv("RADAR_REVIEWER", "stef@example.org")
    monkeypatch.setenv("RADAR_RECIPIENTS", "a@example.com, b@example.com")
    monkeypatch.setattr(radar.pack, "load_store", lambda: {"events": {"1": ev("1")}, "advisories": {}})
    monkeypatch.setattr(radar.pack, "load_agenda", lambda: [])

    def fake_chrome(args, log):
        out = next(a.split("=", 1)[1] for a in args if a.startswith(("--print-to-pdf=", "--screenshot=")))
        open(out, "wb").write(b"%PDF-1.4" if out.endswith(".pdf") else b"\x89PNG")
        return True
    monkeypatch.setattr(render, "_run_chrome", fake_chrome)
    answer = {"health": "h", "security": "s", "coverage": "full", "cards": [card()], "refs": section()["refs"],
              "watch": [], "closures": [], "ahead": [], "log": {"checked": ["Saudi Civil Defense"]}}
    monkeypatch.setattr(writer.http, "post_json", FakeAPI([reply(f"<edition>{json.dumps(answer)}</edition>"),
                                                           reply("<check>{}</check>")] * 14))
    monkeypatch.setattr(radar.mailer.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(writer, "ThreadPoolExecutor", SerialPool)
    FakeSMTP.sent = []
    return tmp_path


class SerialPool:
    """Exécution en série (ordre des réponses simulées garanti)."""

    def __init__(self, max_workers=1):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def map(self, fn, items):
        return [fn(i) for i in items]


def test_preparer_sends_draft_to_reviewer_then_diffuser_sends_once(pipeline):
    args = SimpleNamespace(fin=None, sans_envoi=False, forcer=False)
    assert radar.preparer(args, SETTINGS, log=lambda *a: None, now=MONDAY) == 0
    assert [m["To"] for m in FakeSMTP.sent] == ["stef@example.org"]
    names = [p.get_filename() for p in FakeSMTP.sent[0].iter_attachments()]
    assert names == ["Health_Security_Radar_2026-11-29.pdf", "Health_Security_Radar_2026-11-29.docx",
                     "journal_interne_2026-11-29.md"]
    saved = json.loads((pipeline / "radar" / "2026-11-29" / "edition.json").read_text(encoding="utf-8"))
    assert len(saved["regions"]) == 14 and saved["regions"][9]["cards"][0]["id"] == "10-S01"
    FakeSMTP.sent = []
    monkey_now = SimpleNamespace(fin="2026-11-29", forcer=False)
    assert radar.diffuser(monkey_now, SETTINGS, log=lambda *a: None) == 0
    assert sorted(m["To"] for m in FakeSMTP.sent) == ["a@example.com", "b@example.com"]
    assert all("journal" not in (p.get_filename() or "") for m in FakeSMTP.sent for p in m.iter_attachments())
    assert radar.diffuser(monkey_now, SETTINGS, log=lambda *a: None) == 1   # pas de second envoi sans --forcer


def test_messy_ai_values_are_tolerated():
    c, _ = checks.normalize_card(card(impact="high", pin=["x", 2], pr="purple", d="Q"), "10")
    assert (c["impact"], c["pin"], c["pr"], c["d"]) == (3, None, "yellow", "S")
    prompt = writer.region_prompt({"code": "10", "name": "Middle East", "candidates": [], "warnings": [], "agenda": [],
                                   "advisory_changes": [], "previous": {}, "sources": [],
                                   "advisories": {"SA": {"US": [3, 4, "Reconsider Travel", "2026-10-22", "https://x"]}}})
    assert "US whole country 3/4: Reconsider Travel (2026-10-22)" in prompt and "https://x" not in prompt


# ------------------------------------------------------------------ v2 : pictogrammes, pastilles d'avis, cartes de région
def test_issuer_names_are_normalized():
    assert pack.issuer_name("us_advisories") == "US"
    assert pack.issuer_name("x", "MEAE (France)") == "France" and pack.issuer_name("y", "Auswärtiges Amt (DE)") == "Germany"


def test_icons_are_valid_svg_and_hazards_are_sensible():
    from veille.radar import icons
    for name in icons.ICONS:
        minidom.parseString(icons.svg(name).replace('aria-hidden="true"', ""))
    assert icons.hazard(card(head="Ebola: 12,021 confirmed cases", d="H")) == "outbreak"
    assert icons.hazard(card(head="Car bomb at the governor's office")) == "attack"
    assert icons.hazard(card(head="Estonia will close its land border")) == "border"
    assert icons.hazard(card(head="Anything", icon="maritime")) == "maritime"


def test_advisory_chips_and_region_maps():
    c = card(iso=["SA"])
    html = render.advisory_chips(c, {"SA": {"US": [3, 4, "", "", None, False], "France": [3, 4, "", "", None, True]}})
    assert 'class="adv l3"' in html and 'class="adv l3 part"' in html and ">FR<" in html
    assert render.advisory_chips(card(iso=[]), {}) == ""
    pacific = render.region_map("13", [card(pin=[-10.4, -161.0])])
    assert "translate(1000 0)" in pacific and "<circle" in pacific        # antiméridien : copie du monde, pastille visible
    assert "No map" in render.region_map("14", [])


@pytest.mark.parametrize("mode", ["calm_regions", "low_priority", "off"])
def test_compact_layout_keeps_every_card_in_html_and_docx(mode, tmp_path):
    e = json.loads(FIXTURE.read_text(encoding="utf-8"))
    st = dict(SETTINGS, layout={"compact": mode})
    page = render.build_html(json.loads(json.dumps(e)), st)
    path = docx.build(json.loads(json.dumps(e)), st, tmp_path / "r.docx")
    with zipfile.ZipFile(path) as z:
        doc = z.read("word/document.xml").decode()
        minidom.parseString(doc)
    for r in e["regions"]:
        for c in r["cards"]:
            assert page.count(f'id="{c["id"]}"') == 1 and f'w:name="{c["id"]}"' in doc
    calm = [r["code"] for r in e["regions"] if render.is_calm(r)]
    assert calm == ["09", "13", "14"]
    assert page.count('class="reg calm"') == (0 if mode == "off" else 3)
    assert ('class="card cc' in page) == (mode != "off")


def test_region_layout_modes():
    r = {"cards": [{"id": "a", "pr": "yellow"}, {"id": "b", "pr": "red"}, {"id": "c", "pr": "gray"}, {"id": "d", "pr": "orange"}]}
    quiet = {"cards": [{"id": "a", "pr": "yellow"}, {"id": "b", "pr": "green"}]}
    ids = lambda cards: [c["id"] for c in cards]   # noqa: E731
    cards, full = render.region_layout(r, "calm_regions")
    assert (ids(cards), full) == (["a", "b", "c", "d"], 4)
    cards, full = render.region_layout(r, "low_priority")
    assert (ids(cards), full) == (["b", "d", "a", "c"], 2)
    assert render.region_layout(quiet, "calm_regions")[1] == 0 and render.region_layout(quiet, "off")[1] == 2
    assert render.compact_mode({}) == "calm_regions" and render.compact_mode({"layout": {"compact": "nope"}}) == "calm_regions"
    assert docx.evidence_label("Corroborated for the cyclone; lifting from one source") == "Corroborated"


def test_avis_par_zone_jamais_presente_comme_niveau_du_pays():
    """Défaut relevé sur l'Inde (v0.31) : MEAE niveau 4 dans certaines zones seulement, vigilance renforcée ailleurs."""
    store = {"advisories": {"fr_advisories": {"name": "MEAE", "data": {"IN": {
        "level": 3, "base": 2, "max": 4, "parts": True, "scale": 4,
        "label": "Vigilance renforcée ; formellement déconseillé dans certaines zones", "updated": "2026-11-20"}}}}}
    adv = pack.advisories(store)
    assert pack.zones(adv["IN"]["France"]) == (2, 4)
    text = writer.compact_advisories(adv)["IN"]
    assert "whole country 2/4, up to 4/4 in some areas" in text
    html = render.advisory_chips(card(iso=["IN"]), adv)
    assert '<b>2</b><b class="z l4"' in html and 'adv l2' in html


def test_anciennes_lignes_d_avis_toujours_lisibles():
    assert pack.zones([3, 4, "Reconsider", "", None, False]) == (3, 3)
    old = {"IN": {"France": [3, 4, "x", "", None, True]}}
    new = {"IN": {"France": [3, 4, "x", "", None, True, 2, 4]}}
    ch = pack.advisory_changes(new, old)
    assert ch and ch[0]["before"] == 3 and ch[0]["after"] == 2 and ch[0]["zones_after"] == 4
