"""Département d'État américain – Travel Advisories (niveaux 1 à 4, domaine public).
https://cadataapi.state.gov"""
import re

from .. import http

KIND = "advisories"
URL = "https://cadataapi.state.gov/api/TravelAdvisories"
# Territoires sans polygone propre dans Natural Earth : leur avis ne doit pas écraser celui du pays
IGNORE = {"guadeloupe", "martinique", "french guiana", "french west indies", "bonaire", "saba",
          "sint eustatius", "saba and sint eustatius", "reunion", "mayotte", "saint martin", "saint barthelemy"}
# Motifs cités dans la phrase d'ouverture (« … due to crime, terrorism, kidnapping and wrongful detention »)
REASONS = [("terrorism", r"terroris"), ("crime", r"\bcrime"), ("unrest", r"civil unrest|demonstrations|protests"),
           ("kidnapping", r"kidnap|hostage"), ("detention", r"wrongful detention|arbitrary detention|detained"),
           ("conflict", r"armed conflict|war\b|military conflict|hostilities"), ("health", r"health|disease|medical"),
           ("natural", r"natural disaster|hurricane|earthquake|flooding|volcan"), ("landmines", r"landmine|unexploded")]
# Zones plus sensibles que le niveau du pays, citées dans le résumé (« Do Not Travel to: … », « Reconsider Travel to »)
ZONE_RE = {4: re.compile(r"do not travel to", re.I), 3: re.compile(r"reconsider travel to", re.I)}
TITLE_RE = re.compile(r"^(.*?)\s*(?:Travel Advisory)?\s*[-–]\s*Level\s*(\d)\s*:?\s*(.*)$", re.I)


def fetch(cfg, ctx):
    data = http.get_json(cfg.get("url", URL))
    out, unmatched = {}, []
    for it in data if isinstance(data, list) else data.get("value", []):
        m = TITLE_RE.match((it.get("Title") or "").strip())
        if not m:
            continue
        name, level, label = m.group(1).strip(), int(m.group(2)), m.group(3).strip()
        if name.lower() in IGNORE:
            continue
        item = ctx.countries.by_country_name(name)
        if not item:
            for code in it.get("Category") or []:
                item = ctx.countries.by_fips.get(code) or ctx.countries.by_iso2.get(code)
                if item:
                    break
        if not item:
            unmatched.append(name)
            continue
        head = re.sub(r"<[^>]+>", " ", (it.get("Summary") or "")[:600])
        head = re.split(r"\.\s", head, maxsplit=1)[0].lower()
        reasons = [k for k, rx in REASONS if re.search(rx, head)]
        full = re.sub(r"<[^>]+>", " ", it.get("Summary") or "")
        mx = next((z for z, rx in ZONE_RE.items() if z > level and rx.search(full)), level)
        out[item["iso2"]] = {"level": level, "base": level, "max": mx, "parts": mx > level, "scale": 4,
                             "label": label + (f" (level {mx} in some areas)" if mx > level else ""), "reasons": reasons,
                             "url": it.get("Link") or "https://travel.state.gov",
                             "updated": it.get("Updated") or it.get("Published")}
    if unmatched:
        ctx.log(f"  US : {len(unmatched)} pays non rapprochés : {', '.join(unmatched[:10])}")
    return out
