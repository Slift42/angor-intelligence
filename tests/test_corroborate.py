"""Recoupement (v0.25) : sources indépendantes, confirmation par les capteurs officiels, démentis, cotation."""
from conftest import make

from veille import corroborate, quality


def _src(name, url, title=""):
    return {"name": name, "url": url, "title": title}


def test_reprises_et_groupes_de_presse_ne_sont_pas_independants():
    e = make("p1", tags=["press"], title="Explosion à Lyon : trois blessés")
    t = "Explosion dans un immeuble de Lyon : trois blessés, le quartier évacué"
    e["sources"] = [_src("Le Progrès", "https://www.leprogres.fr/a", t), _src("DNA", "https://www.dna.fr/b", t),
                    _src("Le Dauphiné", "https://www.ledauphine.com/c", "Lyon : une explosion fait trois blessés"),
                    _src("Le Monde", "https://www.lemonde.fr/d", t), _src("BFMTV", "https://www.bfmtv.com/e", "Lyon : explosion")]
    c = corroborate.independence(e)
    # EBRA (Progrès, DNA, Dauphiné) = 1 ; Le Monde reprend mot pour mot le titre EBRA = reprise ; BFMTV = 1
    assert c["outlets"] == 5 and c["independent"] == 2 and c["copies"] == 3 and c["kinds"] == ["presse"]


def test_recit_de_presse_rattache_a_la_mesure_usgs():
    usgs = make("usgs-1", source="USGS", category="earthquake", title="M 6.1 - 20 km S of Ruteng, Indonesia",
                lat=-8.8, lon=120.4, country="ID", date="2026-10-01T02:00:00+00:00")
    usgs["sources"] = [_src("USGS", "https://usgs/1", usgs["title"])]
    press = make("p-1", category="earthquake", tags=["press"], title="Gempa M 6,1 guncang Flores, warga panik",
                 lat=-8.6, lon=120.5, country="ID", date="2026-10-01T05:00:00+00:00", severity=2)
    press["sources"] = [_src("Kompas", "https://kompas.com/x", press["title"])]
    out = corroborate.run([usgs, press], log=lambda m: None)
    assert [e["id"] for e in out] == ["usgs-1"] and out[0]["press_reports"] == 1 and "p-1" in out[0]["merged"]
    assert len(out[0]["sources"]) == 2 and len(usgs["sources"]) == 1          # la mémoire du robot n'est pas modifiée
    assert quality.rate(out[0]) == "A1"


def test_seisme_chiffre_sans_mesure_officielle():
    p = make("p-2", category="earthquake", tags=["press"], title="Sismo de magnitud 6.2 sacude Oaxaca", lat=17, lon=-96.7,
             country="MX")
    p["sources"] = [_src("Diario", "https://diario.mx/a", p["title"])]
    out = corroborate.run([p], log=lambda m: None)
    assert out[0]["unconfirmed"] == "capteurs" and quality.rate(out[0])[1] == "4"
    q = make("p-3", category="earthquake", tags=["press"], title="Familias afectadas por el terremoto protestan", country="MX")
    assert not corroborate.run([q], log=lambda m: None)[0].get("unconfirmed")    # pas un séisme chiffré : pas d'alerte


def test_dementi_signale():
    e = make("p-4", tags=["press"], title="Shooting at Cavite school leaves students injured", country="PH",
             date="2026-10-02T08:00:00+00:00")
    e["sources"] = [_src("Rappler", "https://rappler.com/a", e["title"]), _src("Inquirer", "https://inquirer.net/b", e["title"] + " (2)")]
    ctx = [{"title": "PNP: fake report of shooting at Cavite school, no students injured", "url": "https://abs-cbn.com/x",
            "source": "ABS-CBN", "country": "PH", "date": "2026-10-02T12:00:00+00:00"}]
    out = corroborate.run([e], ctx, log=lambda m: None)
    assert out[0]["disputed"]["source"] == "ABS-CBN" and quality.rate(out[0])[1] == "4"
    other = [{"title": "Fake news about elections in Manila", "country": "PH", "date": "2026-10-02T12:00:00+00:00"}]
    assert not corroborate.run([e], other, log=lambda m: None)[0].get("disputed")


def test_credibilite_deux_types_de_sources():
    e = make("p-5", tags=["press"], title="Cholera outbreak in Kasai")
    e["corroboration"] = {"independent": 2, "outlets": 2, "copies": 0, "kinds": ["officiel", "presse"]}
    assert quality.credibility(e, "B") == 2
    e["corroboration"] = {"independent": 2, "outlets": 6, "copies": 4, "kinds": ["presse"]}
    assert quality.credibility(e, "B") == 3


# ------------------------------------------------------------------ coupures d'internet (v0.36)
def _outage(id, source, country, date, tags=("internet", "outage"), severity=2, title="Internet outage detected in Iraq"):
    e = make(id, source=source, category="infrastructure", country=country, date=date, severity=severity, title=title,
             lat=33.0, lon=44.0, tags=list(tags), precision="country")
    e["sources"] = [_src(source, f"https://{'ioda.inetintel.cc.gatech.edu' if source == 'IODA' else 'radar.cloudflare.com'}/{id}",
                         title)]
    return e


def test_coupure_internet_deux_capteurs_et_presse():
    ioda = _outage("ioda-IQ-1", "IODA", "IQ", "2026-10-01T03:00:00+00:00")
    cf = _outage("cfradar-a1-IQ", "Cloudflare Radar", "IQ", "2026-10-01T05:00:00+00:00", severity=3,
                 tags=("internet", "outage", "government-directed", "nationwide"),
                 title="Internet disruption in Iraq: shutdown ordered by the authorities")
    other = _outage("cfradar-a2-IQ", "Cloudflare Radar", "IQ", "2026-10-03T05:00:00+00:00")       # 2 jours plus tard
    press = make("p-ar", tags=["press"], category="infrastructure", country="IQ", date="2026-10-01T09:00:00+00:00",
                 title="قطع الإنترنت في العراق بسبب الامتحانات الوزارية", lat=33.3, lon=44.4)
    press["sources"] = [_src("Shafaq", "https://shafaq.com/x", press["title"])]
    old = make("p-old", tags=["press"], category="infrastructure", country="IQ", date="2026-09-20T09:00:00+00:00",
               title="Iraq internet shutdown during exams criticised", lat=33.3, lon=44.4)       # hors fenêtre
    elsewhere = make("p-jo", tags=["press"], category="infrastructure", country="JO", date="2026-10-01T09:00:00+00:00",
                     title="Internet blackout hits Amman", lat=31.9, lon=35.9)                 # autre pays
    out = corroborate.run([ioda, cf, other, press, old, elsewhere], log=lambda m: None)
    ids = [e["id"] for e in out]
    assert ids == ["ioda-IQ-1", "cfradar-a2-IQ", "p-old", "p-jo"]
    o = out[0]
    assert o["severity"] == 3 and "government-directed" in o["tags"] and "multi-source" in o["tags"]
    assert o["confirmed_by"] == ["Cloudflare Radar"] and "shutdown ordered by the authorities" in o["summary"]
    assert set(o["merged"]) == {"cfradar-a1-IQ", "p-ar"} and o["press_reports"] == 1
    assert o["corroboration"]["independent"] == 3 and "capteur" in o["corroboration"]["kinds"]
    assert quality.rate(o) == "A1" and len(ioda["sources"]) == 1                  # la mémoire du robot n'est pas modifiée


def test_titres_de_coupure_d_internet_multilingues():
    for t in ["Internet shutdown in Ethiopia's Amhara region", "Coupure d'internet au Sénégal après les manifestations",
              "Gobierno ordena corte de internet en Venezuela", "Отключение интернета в Дагестане", "İran'da internet kesintisi",
              "Pemutusan internet di Papua", "कश्मीर में इंटरनेट बंद", "Apagão de internet atinge o Amapá"]:
        assert corroborate.is_outage_story(t), t
    for t in ["Internet banking fraud rises in Kenya", "Power cut hits Lagos hospital", "Cutting-edge internet startups"]:
        assert not corroborate.is_outage_story(t), t
