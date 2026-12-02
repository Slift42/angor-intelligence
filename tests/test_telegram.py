"""Envoi Telegram (veille/notify.py) : raison du refus expliquée sans jeton, messages trop longs découpés (02/12/2026)."""
from types import SimpleNamespace

from veille import notify


class Resp(SimpleNamespace):
    def json(self):
        return self.body


def _setup(monkeypatch, status=200, desc=""):
    sent = []
    monkeypatch.setattr(notify, "secret", lambda k: {"TELEGRAM_BOT_TOKEN": "123:SECRETTOKEN", "TELEGRAM_CHAT_ID": "-1001"}.get(k))

    def post(url, json=None, timeout=None):
        sent.append(json["text"])
        return Resp(status_code=status, body={"ok": status < 400, "description": desc})
    monkeypatch.setattr(notify.http._session, "post", post)
    return sent


def test_refus_explique_sans_jeton(monkeypatch):
    _setup(monkeypatch, 400, "Bad Request: chat not found")
    logs = []
    assert notify._telegram(["Bonjour"], logs.append) is False
    assert "chat not found" in logs[0] and "TELEGRAM_CHAT_ID" in logs[0] and "SECRETTOKEN" not in logs[0]


def test_message_long_decoupe(monkeypatch):
    sent = _setup(monkeypatch)
    text = "\n".join(f"Ligne {i} " + "x" * 90 for i in range(100))     # ≈ 10 000 caractères
    assert notify._telegram([text], lambda m: None) is True
    assert len(sent) == 3 and all(len(s) <= notify.TELEGRAM_MAX for s in sent)
    assert "".join(sent).replace("\n", "") == text.replace("\n", "")
