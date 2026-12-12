"""Séance autonome du 9 décembre 2026 (v0.53) : avis météo officiels du Brésil (INMET), orange et rouge.

Réponses simulées : le cloud des séances n'accède pas à apiprevmet3.inmet.gov.br. Le format suit le flux public
(titre « Aviso de … Severidade Grau: … », description en tableau HTML, lien vers l'avis CAP numéroté).
"""
from datetime import datetime, timezone
from types import SimpleNamespace

from veille import dedupe, foresight_verif, quality
from veille.connectors import REGISTRY, inmet

NOW = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)


def _item(num, event, grade, area, start="09/12/2026 00:00", end="10/12/2026 10:00", status="Alert"):
    rows = [("Status", status), ("Evento", event), ("Severidade", grade), ("Início", start), ("Fim", end),
            ("Descrição", "Chuva entre 30 e 60 mm/h ou 50 e 100 mm/dia, ventos intensos (60-100 km/h)."),
            ("Área", f"Aviso para as Áreas: {area}"),
            ("Link Gráfico", f'<a href="https://alertas2.inmet.gov.br/{num}">https://alertas2.inmet.gov.br/{num}</a>')]
    table = "".join(f'<tr><th align="left">{k}</th><td>{v}</td></tr>' for k, v in rows)
    desc = f"<![CDATA[<table>{table}</table>]]>"
    return (f"<item><title>Aviso de {event}. Severidade Grau: {grade}</title>"
            f"<link>https://apiprevmet3.inmet.gov.br/avisos/rss/{num}</link><guid>{num}</guid>"
            f"<pubDate>Tue, 08 Dec 2026 15:20:00 -0300</pubDate><description>{desc}</description></item>")


def _rss(*its):
    return f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>INMET</title>{"".join(its)}</channel></rss>'


CAP = """<?xml version="1.0" encoding="UTF-8"?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><identifier>urn:oid:2.49.0.1.76.0.2026.12.9.56640</identifier>
<status>Actual</status><msgType>Alert</msgType><info><event>Tempestade</event><severity>Severe</severity>
<area><areaDesc>Metropolitana de Porto Alegre</areaDesc>
<polygon>-29.9,-51.3 -29.9,-50.9 -30.2,-50.9 -30.2,-51.3 -29.9,-51.3</polygon></area></info></alert>"""

FEED = _rss(
    _item(56638, "Chuvas Intensas", "Perigo Potencial", "Centro Goiano, Leste Goiano"),             # jaune : ignoré
    _item(56639, "Chuvas Intensas", "Perigo", "Sul/Sudoeste de Minas, Zona da Mata, Vale do Paraíba Paulista"),
    _item(56640, "Tempestade", "Grande Perigo", "Metropolitana de Porto Alegre, Nordeste Rio-grandense"),
    _item(56641, "Baixa Umidade", "Perigo", "Norte Mato-grossense"),                                # air sec orange
    _item(56642, "Onda de Calor", "Perigo", "Pantanais Sul Mato-grossense", end="08/12/2026 21:00"),  # expiré
    _item(56643, "Vendaval", "Perigo", "Agreste Potiguar", status="Cancel"),                          # annulé
)


class _Countries:
    def label_point(self, iso):
        return (-14.2, -51.9) if iso == "BR" else None


def _ctx():
    logs = []
    return SimpleNamespace(now=NOW, countries=_Countries(), log=logs.append, state={}, news=[], logs=logs)


def test_niveaux_et_phenomenes():
    assert inmet.level("Aviso de Chuvas Intensas. Severidade Grau: Perigo Potencial") is None
    assert inmet.level("Aviso de Chuvas Intensas. Severidade Grau: Perigo") == 3
    assert inmet.level("Aviso de Tempestade. Severidade Grau: Grande Perigo") == 4
    assert inmet.phenomenon("Aviso de Acumulado de Chuva. Severidade Grau: Perigo")[:2] == ("cumul de pluie", "flood")
    assert inmet.phenomenon("Aviso de Declínio de Temperatura. Severidade Grau: Perigo")[1] == "extreme_temp"
    assert inmet.phenomenon("Aviso de Nevoeiro. Severidade Grau: Perigo") is None


def test_etats_reconnus_dans_les_zones():
    assert inmet.states_in("Pantanais Sul Mato-grossense, Norte Mato-grossense") == ["MS", "MT"]
    assert inmet.states_in("Noroeste Rio-grandense, Agreste Potiguar") == ["RS", "RN"]
    assert inmet.states_in("Norte Pioneiro Paranaense, Nordeste Paraense") == ["PR", "PA"]
    assert inmet.states_in("Sul/Sudoeste de Minas, Vale do Paraíba Paulista") == ["MG", "SP"]
    assert inmet.states_in("Zona da Mata") == ["MG"]
    assert inmet.states_in("Vale do Paraíba Fluminense, Mata Paraibana") == ["RJ", "PB"]


def test_dates_heure_de_brasilia():
    assert inmet.parse_date("09/12/2026 00:00") == datetime(2026, 12, 9, 3, tzinfo=timezone.utc)
    assert inmet.parse_date("2026-12-09T09:00:00-03:00") == datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
    assert inmet.parse_date("sem data") is None


def test_champs_de_la_description():
    f = inmet.fields("<table><tr><th>Status</th><td>Alert</td></tr><tr><th>Área</th>"
                     "<td>Aviso para as Áreas: Centro Goiano, Leste Goiano</td></tr></table>")
    assert f["status"] == "Alert" and f["area"] == "Centro Goiano, Leste Goiano"


def test_centre_du_polygone_cap():
    lat, lon = inmet.cap_centroid(CAP)
    assert -30.2 < lat < -29.9 and -51.3 < lon < -50.9
    assert inmet.cap_centroid("<html>erro</html>") is None
    assert inmet.cap_centroid("pas du xml") is None


def test_fiches_orange_et_rouge_seulement(monkeypatch):
    calls = []

    def fake_get(url, **kw):
        calls.append(url)
        if url.endswith("/56640"):
            return SimpleNamespace(text=CAP)
        if url.endswith("/56639"):
            raise OSError("503")
        return SimpleNamespace(text=FEED)

    monkeypatch.setattr(inmet.http, "get", fake_get)
    ctx = _ctx()
    out = inmet.fetch({}, ctx)
    by_id = {e["id"]: e for e in out}
    assert set(by_id) == {"inmet-56639", "inmet-56640"}
    rouge, orange = by_id["inmet-56640"], by_id["inmet-56639"]
    assert rouge["severity"] == 4 and rouge["category"] == "storm" and rouge["country"] == "BR"
    assert rouge["title"] == "Vigilance rouge orages violents – Brésil (Rio Grande do Sul)"
    assert -30.2 < rouge["lat"] < -29.9 and rouge["precision"] == "region"          # polygone CAP
    assert orange["severity"] == 3 and orange["category"] == "flood"
    assert (orange["lat"], orange["lon"]) == (-18.5, -44.6)                         # CAP en échec : centre de l'État
    assert orange["areas"] == ["Minas Gerais", "São Paulo"] and orange["end"].startswith("2026-12-10T13:00")
    assert orange["date"].startswith("2026-12-09T03:00") and "Zona da Mata" in orange["summary"]
    assert not any(c.endswith(("/56638", "/56641", "/56642", "/56643")) for c in calls)   # CAP lu pour les avis gardés
    assert "2 avis orange/rouge" in ctx.logs[-1]


def test_sans_lecture_cap_et_zone_inconnue(monkeypatch):
    feed = _rss(_item(57000, "Chuvas Intensas", "Grande Perigo", "Região desconhecida"))
    monkeypatch.setattr(inmet.http, "get", lambda url, **kw: SimpleNamespace(text=feed))
    out = inmet.fetch({"cap": False}, _ctx())
    assert len(out) == 1 and out[0]["precision"] == "country" and (out[0]["lat"], out[0]["lon"]) == (-14.2, -51.9)


def test_flux_illisible_leve_une_erreur(monkeypatch):
    monkeypatch.setattr(inmet.http, "get", lambda url, **kw: SimpleNamespace(text="<html>"))
    try:
        inmet.fetch({}, _ctx())
    except RuntimeError as exc:
        assert "INMET" in str(exc)
    else:
        raise AssertionError("une erreur était attendue")


def test_avis_et_non_constat_partout():
    """Enregistré, coté A, traité comme une vigilance : jamais une preuve pour la vérification des prévisions,
    jamais fusionné avec un titre de presse."""
    assert REGISTRY["inmet"] is inmet
    assert quality.reliability({"source": "INMET"}) == "A"
    assert foresight_verif.WARNINGS.search("INMET")
    assert "INMET" in dedupe.WARNINGS and "INMET" in dedupe.SAME_SOURCE_OK
    ev = {"id": "inmet-1", "source": "INMET", "sources": [{"name": "INMET"}], "category": "flood",
          "date": "2026-12-09T03:00:00+00:00", "lat": -18.5, "lon": -44.6, "country": "BR", "title": "Vigilance orange pluies intenses – Brésil"}
    assert foresight_verif.observed([ev]) == []
    assert len(foresight_verif.observed([dict(ev, id="p1", source="Press", sources=[{"name": "g1"}])])) == 1
