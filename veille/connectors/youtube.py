"""Chaînes YouTube d'information (v0.97) : titres des dernières vidéos, par l'API YouTube Data v3.

Les télévisions locales (Afrique, Amérique latine, Asie du Sud, Moyen-Orient) publient leurs flashs sur YouTube, souvent
avant leur site. Le flux public des vidéos (/feeds/videos.xml) est interdit aux robots par le robots.txt de YouTube :
on passe donc par l'API officielle, gratuite avec une clé Google (quota de 10 000 unités par jour ; une chaîne lue
coûte 1 unité, soit environ 1 500 unités par jour pour 30 chaînes toutes les 30 minutes).

Clé : variable d'environnement YOUTUBE_API_KEY (secret GitHub). Sans elle, la source est ignorée proprement
(« identifiants manquants »). Mécanique commune : veille/connectors/social.py.
Options : "channels": [{"id": "UC…", "label": "Al Jazeera English", "lang": "en", "reliability": "C", "country": ""}, …]
"""
from datetime import datetime

from .. import http
from ..config import secret
from ..http import AuthMissing
from .social import Absent, collect

KIND = "events"
API = "https://www.googleapis.com/youtube/v3/playlistItems"


def read_with(key):
    def read(c):
        try:
            doc = http.get(API, params={"part": "snippet", "playlistId": "UU" + c["id"][2:], "maxResults": 15, "key": key},
                           retries=1, timeout=20).json()
        except Exception as exc:
            if getattr(getattr(exc, "response", None), "status_code", None) == 404:   # chaîne inconnue
                raise Absent(c["id"]) from exc
            raise
        out = []
        for it in doc.get("items") or []:
            sn = it.get("snippet") or {}
            vid = (sn.get("resourceId") or {}).get("videoId")
            title, desc = (sn.get("title") or "").strip(), " ".join((sn.get("description") or "").split())[:200]
            try:
                date = datetime.fromisoformat(str(sn.get("publishedAt")).replace("Z", "+00:00"))
            except ValueError:
                continue
            if vid and title and title not in ("Private video", "Deleted video"):
                out.append((f"https://www.youtube.com/watch?v={vid}", f"{title}. {desc}" if len(title) < 60 and desc else title, date))
        return out
    return read


def fetch(cfg, ctx):
    key = secret(cfg.get("key_env", "YOUTUBE_API_KEY"))
    if not key:
        raise AuthMissing(cfg.get("key_env", "YOUTUBE_API_KEY"))
    channels = [{**c, "name": c["id"]} for c in cfg.get("channels", []) if str(c.get("id", "")).startswith("UC")]
    collect(cfg, ctx, "youtube", "YouTube", channels, read_with(key))
    return []
