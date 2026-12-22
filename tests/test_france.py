"""Lot 2 France (v0.31) : Vigicrues et Bison Futé, sans réseau (réponses simulées au format réel des flux)."""
from datetime import datetime, timezone
from types import SimpleNamespace

from veille.connectors import bison_fute, vigicrues

NOW = datetime(2026, 12, 1, 8, 0, tzinfo=timezone.utc)


def ctx():
    return SimpleNamespace(state={}, now=NOW, log=lambda *_: None)


def troncon(code, name, level, coords):
    return {"type": "Feature", "properties": {"CdEntCru": code, "lbentcru": name, "NivInfViCr": level},
            "geometry": {"type": "MultiLineString", "coordinates": [coords]}}


GEOJSON = {"type": "FeatureCollection", "features": [
    troncon("NO50", "Eure moyenne et aval", 1, [[1.1, 49.0], [1.2, 49.1]]),
    troncon("SM1", "Seine moyenne", 2, [[2.3, 48.8], [2.4, 48.9]]),
    troncon("AR3", "Argens aval", 3, [[6.5, 43.4], [6.6, 43.42], [6.7, 43.45]]),
    troncon("VA2", "Var aval", 4, [[7.1, 43.7], [7.2, 43.68]]),
]}


def test_vigicrues_orange_et_rouge_seulement(monkeypatch):
    monkeypatch.setattr(vigicrues.http, "get_json", lambda *a, **k: GEOJSON)
    c = ctx()
    out = vigicrues.fetch({}, c)
    assert [e["title"] for e in out] == ["Vigilance crues orange – Argens aval", "Vigilance crues rouge – Var aval"]
    orange = out[0]
    assert (orange["category"], orange["severity"], orange["country"]) == ("flood", 2, "FR")
    assert (orange["lat"], orange["lon"]) == (43.42, 6.6)   # point médian du tracé
    assert out[1]["severity"] == 3


def test_vigicrues_date_du_premier_bulletin_et_retour_au_vert(monkeypatch):
    monkeypatch.setattr(vigicrues.http, "get_json", lambda *a, **k: GEOJSON)
    c = ctx()
    first = vigicrues.fetch({}, c)[0]
    c.now = datetime(2026, 12, 1, 16, 0, tzinfo=timezone.utc)
    again = vigicrues.fetch({}, c)[0]
    assert again["id"] == first["id"] and again["date"] == first["date"]   # même épisode, même fiche
    calm = {"type": "FeatureCollection", "features": [troncon("AR3", "Argens aval", 1, [[6.5, 43.4]])]}
    monkeypatch.setattr(vigicrues.http, "get_json", lambda *a, **k: calm)
    assert vigicrues.fetch({}, c) == [] and c.state["vigicrues"] == {}


DATEX = """<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body>
<ns2:d2LogicalModel xmlns:ns2="http://datex2.eu/schema/2/2_0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<ns2:payloadPublication><ns2:publicationTime>2026-12-01T08:55:00+01:00</ns2:publicationTime>
 <ns2:situation id="S1"><ns2:overallSeverity>high</ns2:overallSeverity>
  <ns2:situationRecord id="R1" xsi:type="ns2:Accident">
   <ns2:validity><ns2:validityTimeSpecification><ns2:overallStartTime>2026-12-01T07:10:00+01:00</ns2:overallStartTime>
   </ns2:validityTimeSpecification></ns2:validity>
   <ns2:generalPublicComment><ns2:comment><ns2:values><ns2:value>Accident impliquant un poids lourd, deux voies fermées.</ns2:value>
   </ns2:values></ns2:comment><ns2:commentType>description</ns2:commentType></ns2:generalPublicComment>
   <ns2:generalPublicComment><ns2:comment><ns2:values><ns2:value>situé 2 km au sud de Montélimar</ns2:value></ns2:values>
   </ns2:comment><ns2:commentType>locationDescriptor</ns2:commentType></ns2:generalPublicComment>
   <ns2:groupOfLocations><ns2:linearElement><ns2:roadNumber>A7</ns2:roadNumber></ns2:linearElement>
   <ns2:pointByCoordinates><ns2:pointCoordinates><ns2:latitude>44.53</ns2:latitude><ns2:longitude>4.74</ns2:longitude>
   </ns2:pointCoordinates></ns2:pointByCoordinates></ns2:groupOfLocations>
  </ns2:situationRecord></ns2:situation>
 <ns2:situation id="S2"><ns2:overallSeverity>medium</ns2:overallSeverity>
  <ns2:situationRecord id="R2" xsi:type="ns2:RoadOrCarriagewayOrLaneManagement">
   <ns2:validity><ns2:validityTimeSpecification><ns2:overallStartTime>2023-08-14T16:55:00+02:00</ns2:overallStartTime>
   </ns2:validityTimeSpecification></ns2:validity>
   <ns2:roadOrCarriagewayOrLaneManagementType>roadClosed</ns2:roadOrCarriagewayOrLaneManagementType>
   <ns2:groupOfLocations><ns2:linearElement><ns2:roadNumber>N0020</ns2:roadNumber></ns2:linearElement>
   <ns2:pointCoordinates><ns2:latitude>42.84</ns2:latitude><ns2:longitude>1.60</ns2:longitude></ns2:pointCoordinates>
   </ns2:groupOfLocations></ns2:situationRecord></ns2:situation>
 <ns2:situation id="S3"><ns2:overallSeverity>medium</ns2:overallSeverity>
  <ns2:situationRecord id="R3" xsi:type="ns2:RoadOrCarriagewayOrLaneManagement">
   <ns2:validity><ns2:validityTimeSpecification><ns2:overallStartTime>2026-12-01T06:00:00+01:00</ns2:overallStartTime>
   </ns2:validityTimeSpecification></ns2:validity>
   <ns2:roadOrCarriagewayOrLaneManagementType>roadClosed</ns2:roadOrCarriagewayOrLaneManagementType>
   <ns2:groupOfLocations><ns2:linearElement><ns2:roadNumber>N0007</ns2:roadNumber></ns2:linearElement>
   <ns2:pointCoordinates><ns2:latitude>43.30</ns2:latitude><ns2:longitude>5.40</ns2:longitude></ns2:pointCoordinates>
   </ns2:groupOfLocations></ns2:situationRecord></ns2:situation>
 <ns2:situation id="S4"><ns2:overallSeverity>highest</ns2:overallSeverity>
  <ns2:situationRecord id="R4" xsi:type="ns2:MaintenanceWorks">
   <ns2:validity><ns2:validityTimeSpecification><ns2:overallStartTime>2026-12-01T06:00:00+01:00</ns2:overallStartTime>
   </ns2:validityTimeSpecification></ns2:validity>
   <ns2:groupOfLocations><ns2:pointCoordinates><ns2:latitude>45.0</ns2:latitude><ns2:longitude>5.0</ns2:longitude>
   </ns2:pointCoordinates></ns2:groupOfLocations></ns2:situationRecord></ns2:situation>
</ns2:payloadPublication></ns2:d2LogicalModel></soap:Body></soap:Envelope>"""


def test_bison_fute_faits_recents_et_graves_seulement():
    items = bison_fute.parse(DATEX.encode(), NOW)
    assert [i["id"] for i in items] == ["R1", "R3"]   # pas la restriction de 2023, pas les travaux
    assert items[0]["road"] == "A7" and items[0]["loc"] == "situé 2 km au sud de Montélimar"
    assert items[1]["closed"] is True


def test_bison_fute_fiches(monkeypatch):
    monkeypatch.setattr(bison_fute.http, "get", lambda *a, **k: SimpleNamespace(content=DATEX.encode()))
    out = bison_fute.fetch({}, ctx())
    assert out[0]["title"] == "A7 près de Montélimar : accident" and out[0]["title_en"] == "A7 near Montélimar: accident" and out[0]["place"] == "Montélimar"
    assert out[0]["summary"].startswith("Accident impliquant un poids lourd")
    assert out[1]["title"] == "RN 7 : route fermée" and out[1]["category"] == "infrastructure"
