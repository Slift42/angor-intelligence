"""v0.110 : une source qui renvoie autre chose que du JSON ou du XML dit ce qu'elle a renvoyé (journal, Veille des sources)."""
import pytest

from veille import http
from veille.connectors import rss

REAL_GET_JSON = http.get_json   # lu à l'import, avant que la garde réseau (conftest) ne le remplace


class Resp:
    def __init__(self, content, ctype="text/html; charset=utf-8", status=200):
        self.content, self.status_code, self.headers = content, status, {"content-type": ctype}

    def json(self):
        import json
        return json.loads(self.content)


def test_json_illisible_explique(monkeypatch):
    monkeypatch.setattr(http, "get", lambda url, **k: Resp(b"<html><title>Maintenance</title></html>"))
    with pytest.raises(ValueError) as e:
        REAL_GET_JSON("https://example.org/x")
    assert "réponse non JSON (200, text/html)" in str(e.value) and "Maintenance" in str(e.value)
    monkeypatch.setattr(http, "get", lambda url, **k: Resp(b"", "application/json"))
    with pytest.raises(ValueError, match="réponse vide"):
        REAL_GET_JSON("https://example.org/x")
    monkeypatch.setattr(http, "get", lambda url, **k: Resp(b'{"a": 1}', "application/json"))
    assert REAL_GET_JSON("https://example.org/x") == {"a": 1}


def test_xml_illisible_explique():
    with pytest.raises(ValueError, match="réponse sans XML : réponse vide"):
        rss.parse_xml(b"")
    with pytest.raises(ValueError, match="réponse sans XML"):
        rss.parse_xml(b'{"error": "rate limited"}')
    with pytest.raises(ValueError, match="XML illisible"):
        rss.parse_xml(b"<rss><channel><item></channel>")
    assert rss.parse_xml(b"<rss><channel><title>A & B</title></channel></rss>") is not None   # réparé comme avant


def test_extrait_court():
    assert http.snippet("x" * 200).endswith("…'") and len(http.snippet("x" * 200)) < 80
