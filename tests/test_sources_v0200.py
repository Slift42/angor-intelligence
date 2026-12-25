"""v0.200 : attribut écrit deux fois dans un flux ; les sources désactivées ont toutes un motif."""
import json
from pathlib import Path

from veille.connectors import rss


def test_attribut_en_double():
    xml = b'<?xml version="1.0"?><rss version="2.0" xmlns:a="http://x/a" xmlns:a="http://x/a"><channel><item><title>A &amp; B</title><link>http://x/1</link></item></channel></rss>'
    assert [i["title"] for i in rss._items(rss.parse_xml(xml))] == ["A & B"]


def test_motif_de_desactivation():
    doc = json.loads((Path(__file__).resolve().parents[1] / "config/sources.json").read_text(encoding="utf-8"))
    rows = doc if isinstance(doc, list) else doc["sources"]
    off = [s for s in rows if s.get("enabled") is False and "v0.200" in str(s.get("_disabled"))]
    assert len(off) == 20 and all(len(s["_disabled"]) > 60 for s in off)
