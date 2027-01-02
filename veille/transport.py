"""Avis officiels sur les espaces aériens et les routes maritimes (v0.39) : état partagé des connecteurs `easa_czib` et
`marad_msci`, publication par pays et variables du Foresight.

Deux sources gouvernementales, mondiales, sans clé :
- EASA (Agence de l'Union européenne pour la sécurité aérienne) : bulletins d'information sur les zones de conflit
  (CZIB), qui recommandent aux compagnies européennes d'éviter tout ou partie de l'espace aérien d'un pays ;
- MARAD (administration maritime des États-Unis) : avis MSCI (Maritime Security Communications with Industry) sur les
  menaces visant la navigation commerciale (attaques, piraterie, enlèvements, opérations militaires) ;
- ReCAAP ISC (centre régional de lutte contre la piraterie en Asie, v0.40) : alertes de vols à main armée et
  d'enlèvements dans les détroits de Malacca et de Singapour, les mers de Sulu et de Célèbes (section « sea_recaap »).

- DGAC (France, v0.231) : ce que la France demande aux compagnies françaises, pays par pays (section « air_dgac »).

v0.231 : chaque avis aérien porte une règle commune (`rule`, voir REGLES), et `synthese()` en fait UNE phrase par pays, toutes
autorités confondues, avec la date de fin : « Espace aérien : France, ne pas y entrer (jusqu'au 13/01/2027) ; EASA, … ».

Chaque connecteur remplace sa propre liste d'avis en vigueur dans `store["state"]["transport"]` (un avis levé disparaît)
et signale dans le Fil un avis nouveau ou révisé. Les pays visés par un avis reçoivent, dans `countries.js`, une entrée
`transport` (affichée dans la fiche pays) ; le Foresight en tire `czib_actif` et `avis_maritime` (0 ou 1) pour la chaîne
« Transport aérien ou maritime menacé ». Ces avis ne changent pas le niveau de risque du pays : ils ne disent rien de la
situation à terre. Des zones et des pays, jamais des personnes.
"""
from datetime import timedelta

from . import config
from .model import parse_iso, to_iso

ZONES_FILE = "transport_zones.json"
KINDS = ("air", "sea")


# règle commune → (sévérité pour le tri, français, anglais) ; le texte officiel n'est jamais recopié
REGLES = {
    "eviter": (5, "ne pas entrer dans l'espace aérien", "do not enter the airspace"),
    "ferme_fr": (4, "fermé aux avions français (réciprocité)", "closed to French aircraft (reciprocity)"),
    "partiel": (4, "ne pas entrer dans l'espace aérien, sauf routes ou dessertes précisées dans l'avis",
                "do not enter the airspace, except the routes or services listed in the notice"),
    "zone": (3, "éviter tout ou partie de l'espace aérien", "avoid all or part of the airspace"),
    "altitude": (3, "voler au-dessus du niveau {fl} (environ {m} m)", "fly above flight level {fl} (about {m} m)"),
    "vigilance": (2, "vigilance accrue, analyse de risque avant le vol", "heightened caution, risk assessment before flight"),
}
AUTORITES = (("DGAC", "France", "France"), ("EASA", "Europe (EASA)", "Europe (EASA)"), ("FAA", "États-Unis", "United States"))


def phrase(rule, fl, lang="fr"):
    """Règle en clair ; un niveau de vol s'ajoute aux exceptions (« au-dessus du niveau 320 »)."""
    r = REGLES[rule][1 if lang == "fr" else 2]
    return r.format(fl=fl, m=int(round(fl * 30.48 / 100) * 100)) if rule == "altitude" else r


def regle_de(r):
    """Règle d'un avis aérien : portée par l'avis, sinon déduite de la source (FAA : interdiction ou avis ; EASA : tout ou partie)."""
    if r.get("rule"):
        return r["rule"]
    if "FAA" in (r.get("source") or ""):
        return "eviter" if r.get("level") == "prohibition" else "vigilance"
    return "zone"


def zones():
    return config.load_json(ZONES_FILE, {}) or {}


def section(state, key):
    """Avis en vigueur d'un connecteur : {id: avis}. key = « air » (EASA), « sea » (MARAD), « sea_recaap »…"""
    return ((state or {}).get("transport") or {}).get(key) or {}


def sections(state):
    """[(type « air » / « sea », {id: avis})] de tous les connecteurs (v0.40 : plusieurs sources maritimes)."""
    tr = (state or {}).get("transport") or {}
    return [(key.split("_")[0], recs) for key, recs in sorted(tr.items()) if key != "updated" and isinstance(recs, dict)]


def replace(ctx, kind, records, source, category_of, max_age_days=7, key=None, announce=True):
    """Remplace la liste des avis en vigueur d'un connecteur et annonce dans le Fil les avis nouveaux ou révisés
    depuis la collecte précédente (datés de moins de `max_age_days` : rien ne déferle à la première collecte).
    records : [{id, ref, title, isos, url, effective, updated, until, regions?}] ; renvoie le nombre d'annonces.
    key : section propre au connecteur quand plusieurs sources partagent un type (« sea_recaap »).
    announce=False : la liste est tenue sans ligne dans le Fil (une autre source annonce déjà ces avis) ; une fonction choisit avis par avis."""
    key = key or kind
    assert key.split("_")[0] == kind and kind in KINDS
    tr = ctx.state.setdefault("transport", {})
    before = tr.get(key) or {}
    since = ctx.now - timedelta(days=max_age_days)
    news = 0
    for r in records:
        old = before.get(r["id"])
        if not (announce(r) if callable(announce) else announce) or (old and old.get("updated") == r.get("updated")):
            continue
        when = parse_iso(r.get("updated") or r.get("effective"))   # dates ISO normalisées par les connecteurs
        if when is None or when < since:
            continue
        label = f"{r['ref']} – {r['title']}" if r.get("ref") else r["title"]
        ctx.news.append({
            "id": f"{kind}-{r['id']}-{(r.get('updated') or '')[:10]}", "source": source,
            "title": ("Revised: " if old else "") + label,
            "url": r["url"], "date": to_iso(when), "lang": "en", "country": (r.get("isos") or [None])[0],
            "category": category_of(r), "severity": 2,
            "summary_en": r.get("summary") or "",
        })
        news += 1
    tr[key] = {r["id"]: r for r in records}
    tr.setdefault("updated", {})[key] = to_iso(ctx.now)
    return news


def by_country(state):
    """{iso2: [{kind, ref, title, url, until, source}]} pour la fiche pays (avis aériens d'abord)."""
    out = {}
    for kind, recs in sorted(sections(state), key=lambda x: KINDS.index(x[0])):
        for r in sorted(recs.values(), key=lambda x: x.get("ref") or x.get("title") or ""):
            item = {k: r.get(k) for k in ("ref", "title", "url", "until", "source")}
            item["kind"] = kind
            if kind == "air":
                rule = regle_de(r)
                item.update(rule=rule, note_fr=phrase(rule, r.get("fl")), note_en=phrase(rule, r.get("fl"), "en"))
                if r.get("not_served"):
                    item["not_served"] = r["not_served"]
            if r.get("regions"):
                item["regions"] = r["regions"]
            for iso in r.get("isos") or []:
                out.setdefault(iso, []).append(item)
    return out


def synthese(items):
    """Une phrase par pays pour l'espace aérien : la règle la plus stricte de chaque autorité, et sa date de fin.
    Renvoie {level 2-5, rule, fr, en, n (autorités), until (la plus proche)} ou None."""
    best = {}
    for i in items or []:
        if i.get("kind") != "air":
            continue
        who = next((k for k, _, _ in AUTORITES if k in (i.get("source") or "")), None)
        if who and (who not in best or REGLES[i["rule"]][0] > REGLES[best[who]["rule"]][0]):
            best[who] = i
    if not best:
        return None
    fr, en = [], []
    for k, nfr, nen in AUTORITES:
        i = best.get(k)
        if not i:
            continue
        d = (i.get("until") or "")[:10]
        fr.append(f"{nfr}, {i['note_fr']}" + (f" (jusqu'au {d[8:10]}/{d[5:7]}/{d[:4]})" if d else "")
                  + (f", aérodrome non desservi : {i['not_served']}" if i.get("not_served") else ""))
        en.append(f"{nen}: {i['note_en']}" + (f" (until {d})" if d else "")
                  + (f", airport not served: {i['not_served']}" if i.get("not_served") else ""))
    top = max(best.values(), key=lambda i: REGLES[i["rule"]][0])
    ends = sorted(i["until"][:10] for i in best.values() if i.get("until"))
    return {"level": REGLES[top["rule"]][0], "rule": top["rule"], "fr": " ; ".join(fr) + ".", "en": "; ".join(en) + ".",
            "n": len(best), "until": ends[0] if ends else None}


def flags(state):
    """{iso2: {"czib_actif": 0|1, "avis_maritime": 0|1}} pour les chaînes de risque."""
    out = {}
    for iso, items in by_country(state).items():
        kinds = {i["kind"] for i in items}
        out[iso] = {"czib_actif": int("air" in kinds), "avis_maritime": int("sea" in kinds)}
    return out


def attach(country_risk, state):
    """Ajoute `transport` aux pays notés (fiche pays) sans toucher au niveau de risque."""
    for iso, items in by_country(state).items():
        if iso in country_risk:
            country_risk[iso]["transport"] = items
            air = synthese(items)
            if air:
                country_risk[iso]["air"] = air
    return country_risk
