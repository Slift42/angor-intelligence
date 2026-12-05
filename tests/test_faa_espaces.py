"""FAA : espaces aériens interdits ou déconseillés aux exploitants américains (v0.43), recoupés avec l'EASA."""
import json
from datetime import datetime, timezone

from veille import transport
from veille.connectors import REGISTRY, Context, faa_restrictions
from veille.geo import Countries

NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
COUNTRIES = Countries()
D = "/air_traffic/publications/us_restrictions/"

PAGE = f"""<h1>Prohibitions, Restrictions and Notices</h1><h2>Alphabetical List by Country</h2><ul><li>Afghanistan</li></ul>
<h2>United States</h2><ul><li><a href="/media/82381">FAA Routing Authorization Requirement (China)</a></li></ul>
<h2>Afghanistan</h2><ul><li><a href="{D}Afghanistan/doc/KICZ-NOTAM-AFGHANISTAN-FLIGHT-PROHIBITION.pdf">SFAR 119</a></li>
<li><a href="{D}Afghanistan/doc/KICZ-NOTAM-A0007-25-Kabul-Pointer.pdf">KICZ NOTAM A0007/25 Kabul Pointer</a></li></ul>
<a href="#top">Back to top</a>
<h2>Bahamas</h2><ul><li><a href="/air_traffic/publications/internationalnotices/intl_2_20009.html">Communication procedures</a></li></ul>
<h2>Haiti</h2><ul><li><a href="{D}KICZ_NOTAM_A0046-26_Haiti_Prohibition.pdf">KICZ NOTAM A0046/26</a></li></ul>
<h2>Korea, North</h2><ul><li><a href="{D}doc/Special_Federal_Aviation_Regulation_SFAR_79_Pyongyang_Prohibition.pdf">SFAR 79</a></li></ul>
<h2>Mali</h2><ul><li><a href="{D}media/KICZ_NOTAM_A0023-26_Mali_Advisory.pdf">KICZ NOTAM A0023/26</a></li>
<li><a href="{D}media/Mali_Background_Notice_0.pdf">FAA Background Notice</a></li></ul>
<h2>Persian Gulf and Gulf of Oman</h2><ul><li><a href="/air_traffic/publications/media/KICZ_A0016-20_Advisory_NOTAM-Persian_Gulf.pdf">
KICZ NOTAM A0016/20</a></li></ul>
<h2>Central America</h2><ul><li><a href="{D}pacific_ocean/KICZ_ADVISORY_NOTAM_A0054_26_MHCC.pdf">KICZ NOTAM A0054/26</a></li></ul>
<h2>Yemen</h2><ul><li><a href="{D}media/SFAR 115 Sanaa FIR.pdf">SFAR 115</a></li></ul>
<p>Last updated: <time>Tuesday, October 13, 2026</time></p>"""


def ctx(state=None):
    return Context(COUNTRIES, state if state is not None else {}, lambda *_: None, NOW)


def test_source_declaree():
    src = {s["id"]: s for s in json.load(open("config/sources.json", encoding="utf-8"))["sources"]}
    assert REGISTRY["faa_restrictions"] is faa_restrictions and src["faa_restrictions"]["enabled"]
    assert "?" not in faa_restrictions.URL


def test_pays_interdits_et_avis():
    recs = faa_restrictions.parse(PAGE, ctx())
    by = {r["isos"][0] if len(r["isos"]) == 1 else r["id"]: r for r in recs}
    assert {"AF", "HT", "KP", "ML", "YE", "faa-persian-gulf-and-gulf-of-oman", "faa-central-america"} == set(by)
    assert by["AF"]["level"] == "prohibition" and by["AF"]["ref"] == "FAA SFAR 119"
    assert by["HT"]["level"] == "prohibition" and by["KP"]["level"] == "prohibition"
    assert by["ML"]["level"] == "advisory" and by["ML"]["ref"] == "FAA A0023/26" and by["ML"]["url"].endswith("Mali_Advisory.pdf")
    assert by["YE"]["url"].endswith("SFAR%20115%20Sanaa%20FIR.pdf")
    assert {"IR", "OM"} <= set(by["faa-persian-gulf-and-gulf-of-oman"]["isos"])
    assert "CR" in by["faa-central-america"]["isos"] and by["AF"]["updated"].startswith("2026-10-13")


def test_date_stable_et_recoupement_avec_l_easa(monkeypatch):
    state = {}

    class R:
        text = PAGE
    monkeypatch.setattr(faa_restrictions.http, "get", lambda url, **k: R())
    c = ctx(state)
    faa_restrictions.fetch({}, c)
    assert not c.news                                      # page datée du 13 octobre : rien d'annoncé au premier passage
    first = transport.section(state, "air_faa")["faa-mali"]["updated"]
    c2 = ctx(state)
    R.text = PAGE.replace("October 13", "December 1")      # la page change pour un autre pays : Mali garde sa date
    faa_restrictions.fetch({}, c2)
    assert transport.section(state, "air_faa")["faa-mali"]["updated"] == first and not c2.news
    c3 = ctx(state)
    R.text = R.text.replace("Mali_Advisory.pdf", "Mali_Advisory_R1.pdf")   # nouveau document pour le Mali → révisé
    faa_restrictions.fetch({}, c3)
    assert [n["country"] for n in c3.news] == ["ML"] and c3.news[0]["title"].startswith("Revised: FAA A0023/26")
    # recoupement : un pays visé par l'EASA et la FAA a deux entrées « air » dans sa fiche
    easa = {"id": "e1", "ref": "CZIB-2026-04", "title": "Airspace of Mali", "isos": ["ML"], "url": "u",
            "updated": "2026-06-01T12:00:00+00:00", "source": "EASA – CZIB"}
    transport.replace(c3, "air", [easa], "EASA – CZIB", lambda r: "x")
    items = transport.by_country(state)["ML"]
    assert sorted(i["source"] for i in items) == ["EASA – CZIB", "FAA – KICZ / SFAR"]
    assert transport.flags(state)["HT"]["czib_actif"] == 1
