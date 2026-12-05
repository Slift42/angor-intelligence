"""Cloudflare Radar – coupures d'internet et pannes constatées, avec leur cause (v0.41). https://radar.cloudflare.com/outage-center

Le « Outage Center » de Cloudflare Radar recense les coupures d'internet observées sur le trafic de Cloudflare (environ
20 % du web) et vérifiées par son équipe, avec leur **cause** : coupure ordonnée par les autorités, panne
électrique, câble sectionné, intempéries, séisme, action militaire, cyberattaque, problème technique. C'est le
deuxième réseau de mesure indépendant après IODA (Georgia Tech) : deux mesures concordantes dans un même pays se
confirment (`veille/corroborate.py`, `outage_check`), et la cause distingue une crise politique (coupure ordonnée)
d'une panne d'électricité ou d'une catastrophe.

API : `GET https://api.cloudflare.com/client/v4/radar/annotations/outages?dateRange=7d&format=json&limit=…`
(documentation : https://developers.cloudflare.com/radar/investigate/outages/). Réponse :
`result.annotations[]` avec `id`, `startDate`, `endDate` (vide si la coupure dure encore), `locations` (codes
ISO alpha-2), `locationsDetails`, `asns`, `scope`, `description`, `linkedUrl`, `eventType`,
`outage: {outageCause, outageType}` (types : NATIONWIDE, REGIONAL, NETWORK, PLATFORM).

**Clé gratuite** : un jeton d'API Cloudflare (compte gratuit, permission « Account → Radar → Read »), lu dans la
variable d'environnement `CLOUDFLARE_API_TOKEN` ; sans elle, la source est ignorée proprement (`AuthMissing`).
**Licence** : données de l'API Radar sous CC BY-NC 4.0 (https://radar.cloudflare.com/about) : attribution
« Cloudflare Radar », usage **non commercial** (à revoir avant la vente, comme Open-Meteo et ACLED).
Aucune donnée personnelle : des pays et des réseaux (numéros d'AS).

Une fiche `infrastructure` (ou `cyber` pour une cyberattaque) par pays touché, au centre du pays (précision
« pays »). Gravité 3 pour une coupure nationale, ordonnée par les autorités ou liée à une action militaire, 2 sinon.
Écartés : maintenance programmée, pannes de plateforme (un service en ligne, pas un pays), pannes d'un seul réseau
sans cause de sûreté. Cotation : lettre A (mesure), comme IODA.
"""
from datetime import timedelta

from .. import http
from ..config import secret
from ..http import AuthMissing
from ..model import make_event, parse_iso, to_iso

KIND = "events"
URL = "https://api.cloudflare.com/client/v4/radar/annotations/outages"
SITE = "https://radar.cloudflare.com/outage-center"
DEFAULTS = {"days": 7, "limit": 200, "token_env": "CLOUDFLARE_API_TOKEN"}

# cause Cloudflare → (étiquette, libellé anglais)
CAUSES = {
    "GOVERNMENT_DIRECTED": ("government-directed", "shutdown ordered by the authorities"),
    "POWER_OUTAGE": ("power", "power outage"),
    "CABLE_CUT": ("cable-cut", "cable cut"),
    "WEATHER": ("weather", "severe weather"),
    "EARTHQUAKE": ("earthquake", "earthquake"),
    "FIRE": ("fire", "fire"),
    "MILITARY_ACTION": ("military", "military action"),
    "CYBERATTACK": ("cyberattack", "cyberattack"),
    "TECHNICAL_PROBLEM": ("technical", "technical problem"),
    "UNKNOWN": ("unknown-cause", "unknown cause"),
}
SKIP_CAUSES = {"MAINTENANCE"}
SKIP_TYPES = {"PLATFORM"}
# une panne d'un seul réseau (opérateur) n'est gardée que pour ces causes
NETWORK_CAUSES = {"GOVERNMENT_DIRECTED", "MILITARY_ACTION", "POWER_OUTAGE", "CABLE_CUT", "CYBERATTACK"}
SEVERE_CAUSES = {"GOVERNMENT_DIRECTED", "MILITARY_ACTION"}


def _rows(data):
    res = (data or {}).get("result") if isinstance(data, dict) else None
    rows = (res or {}).get("annotations") if isinstance(res, dict) else None
    return rows if isinstance(rows, list) else []


def _cause(row):
    o = row.get("outage") or {}
    return str(o.get("outageCause") or "UNKNOWN").upper(), str(o.get("outageType") or "").upper()


def parse(data, ctx, cfg):
    cfg = {**DEFAULTS, **(cfg or {})}
    out, seen = [], set()
    for row in _rows(data):
        if str(row.get("eventType") or "OUTAGE").upper() != "OUTAGE":
            continue
        cause, otype = _cause(row)
        if cause in SKIP_CAUSES or otype in SKIP_TYPES or (otype == "NETWORK" and cause not in NETWORK_CAUSES):
            continue
        try:
            when = parse_iso(row.get("startDate"))
        except (TypeError, ValueError, AttributeError):
            continue
        if when is None or ctx.now - when > timedelta(days=cfg["days"] + 1):
            continue
        end = None
        if row.get("endDate"):
            try:
                end = parse_iso(row["endDate"])
            except (TypeError, ValueError, AttributeError):
                end = None
        tag, label = CAUSES.get(cause, CAUSES["UNKNOWN"])
        hours = ((end or ctx.now) - when).total_seconds() / 3600
        severe = otype == "NATIONWIDE" or cause in SEVERE_CAUSES
        locs = [str(x).upper()[:2] for x in (row.get("locations") or []) if x]
        for iso in dict.fromkeys(locs):
            item = ctx.countries.get(iso)
            key = (str(row.get("id")), iso)
            if not item or key in seen:
                continue
            seen.add(key)
            scope = (row.get("scope") or "").strip()
            where = f"{item['name_en']} ({scope})" if scope and scope.lower() != item["name_en"].lower() else item["name_en"]
            kind = "nationwide " if otype == "NATIONWIDE" else ("regional " if otype == "REGIONAL" else "")
            desc = " ".join(str(row.get("description") or "").split())[:300]
            status = "ongoing" if end is None else f"about {hours:.1f} h"
            out.append(make_event(
                id=f"cfradar-{row.get('id')}-{iso}", source="Cloudflare Radar",
                category="cyber" if cause == "CYBERATTACK" else "infrastructure", severity=3 if severe else 2,
                title=f"Internet disruption in {where}: {label}",
                summary=(f"Cloudflare Radar observed a {kind}Internet disruption ({status}). Cause: {label}."
                         + (f" {desc}" if desc else "")),
                date=to_iso(when), start=to_iso(when), lat=item["label"][1], lon=item["label"][0],
                url=row.get("linkedUrl") or SITE, source_url=SITE, place=item["name_en"], precision="country",
                country=iso, tags=["internet", "outage", tag] + (["nationwide"] if otype == "NATIONWIDE" else []),
            ))
    return out


def fetch(cfg, ctx):
    cfg = {**DEFAULTS, **(cfg or {})}
    token = secret(cfg["token_env"])
    if not token:
        raise AuthMissing(cfg["token_env"])
    params = {"dateRange": f"{int(cfg['days'])}d", "format": "json", "limit": cfg["limit"]}
    data = http.get_json(cfg.get("url", URL), params=params, headers={"Authorization": f"Bearer {token}"}, timeout=40)
    if isinstance(data, dict) and data.get("success") is False:
        raise RuntimeError(f"Cloudflare Radar : {(data.get('errors') or [{}])[0].get('message', 'erreur')}")
    return parse(data, ctx, cfg)
