"""Croix-Rouge et Croissant-Rouge – rapports de terrain publics de la plateforme IFRC GO (v0.203).

https://go.ifrc.org – API publique, sans clé : https://goadmin.ifrc.org/api/v2/field-report/ (lue le 26/12/2026).
Quand une catastrophe, une épidémie ou des troubles dépassent les moyens locaux, la société nationale (191 pays) dépose un
rapport de terrain CHIFFRÉ : morts, blessés, disparus, personnes touchées et déplacées, avec trois colonnes : ses propres
chiffres, ceux du gouvernement et ceux d'autres organismes. C'est la source de bilans la plus rigoureuse pour les pays que la
presse internationale couvre mal (République du Congo, Paraguay, Rwanda, Géorgie…).

Ce qui est gardé : les FAITS (type, date, pays, province, chiffres) et le lien. Le texte des rapports est protégé (IFRC, tous
droits réservés) : il n'est ni affiché ni stocké, le résumé est rédigé par Angor à partir des chiffres. Les rapports portent aussi
des noms, courriels et téléphones de contacts : JAMAIS lus. Seuls les rapports « Public » (visibility = 3) et validés sont pris.
"""
import re
from datetime import timedelta

from .. import http
from ..model import make_event, parse_iso, to_iso

KIND = "events"
URL = "https://goadmin.ifrc.org/api/v2/field-report/"
PAGE = "https://go.ifrc.org/field-reports/{}"
SOURCE = "IFRC GO"
PUBLIC = 3
# types de GO (numéros stables, noms anglais) → catégorie Angor, libellé français
TYPES = {"flood": ("flood", "Inondation"), "pluvial/flash flood": ("flood", "Crue éclair"), "cyclone": ("cyclone", "Cyclone"),
         "storm surge": ("storm", "Submersion"), "earthquake": ("earthquake", "Séisme"), "tsunami": ("earthquake", "Tsunami"),
         "volcanic eruption": ("volcano", "Éruption volcanique"), "landslide": ("landslide", "Glissement de terrain"),
         "land slide": ("landslide", "Glissement de terrain"), "fire": ("wildfire", "Incendie"), "drought": ("drought", "Sécheresse"),
         "epidemic": ("health", "Épidémie"), "biological emergency": ("health", "Urgence sanitaire"),
         "civil unrest": ("unrest", "Troubles"), "cold wave": ("extreme_temp", "Vague de froid"), "heat wave": ("extreme_temp", "Vague de chaleur"),
         "transport accident": ("infrastructure", "Accident de transport"), "transport emergency": ("infrastructure", "Accident de transport"),
         "chemical emergency": ("infrastructure", "Accident chimique")}
FIGURES = ("dead", "injured", "missing", "affected", "displaced")
LABELS = {"dead": ("mort", "morts"), "injured": ("blessé", "blessés"), "missing": ("disparu", "disparus"),
          "affected": ("personne touchée", "personnes touchées"), "displaced": ("personne déplacée", "personnes déplacées")}
WHO = (("", "Croix-Rouge / Croissant-Rouge"), ("gov_", "gouvernement"), ("other_", "autres organismes"))


def _int(v):
    try:
        n = int(v)
    except (TypeError, ValueError):
        return None
    return n if n >= 0 else None


def figures(r):
    """Bilan : pour chaque chiffre, la plus haute des trois colonnes, et qui la donne. Absent = non renseigné (≠ zéro)."""
    out, by = {}, {}
    for k in FIGURES:
        vals = [(n, who) for pre, who in WHO if (n := _int(r.get(f"{pre}num_{k}"))) is not None]
        if vals:
            out[k], by[k] = max(vals, key=lambda x: x[0])
    return out, by


def severity(f):
    d, a, h = f.get("dead", 0), f.get("affected", 0), f.get("displaced", 0)
    return 4 if d >= 50 or a >= 500000 else 3 if d >= 5 or a >= 50000 or h >= 10000 else 2 if d or a >= 1000 or h >= 100 else 1


def sentence(f):
    parts = [f"{format(n, ',').replace(',', ' ')} {LABELS[k][n > 1]}" for k in FIGURES if (n := f.get(k))]
    return ", ".join(parts)


def _name(d):
    return re.sub(r"\s+", " ", str((d or {}).get("name") or "")).strip()


def parse(data, ctx, days=30, gaz=None):
    out, seen = [], set()
    since = ctx.now - timedelta(days=days)
    for r in (data or {}).get("results") or []:
        if r.get("visibility") != PUBLIC or r.get("is_covid_report"):
            continue
        cat, label = TYPES.get(_name(r.get("dtype_details") or r.get("dtype")).lower(), (None, None))
        countries = [c.get("iso") for c in r.get("countries_details") or [] if isinstance(c, dict) and c.get("iso")]
        start, rep = parse_iso(r.get("start_date") or ""), parse_iso(r.get("report_date") or r.get("created_at") or "")
        ev_id = r.get("event")
        ev_id = ev_id.get("id") if isinstance(ev_id, dict) else ev_id
        key = ev_id or f"r{r.get('id')}"
        # un seul pays (un rapport régional n'a pas de lieu), daté ; plusieurs rapports d'une même urgence : le plus récent (ordre de l'API)
        if not cat or len(countries) != 1 or start is None or start < since or start > ctx.now + timedelta(days=1) or key in seen:
            continue
        f, by = figures(r)
        if not any(f.values()):
            continue          # rapport d'alerte sans aucun chiffre : rien de factuel à ajouter
        seen.add(key)
        iso = countries[0].upper()
        districts = [n for n in (_name(d) for d in r.get("districts_details") or []) if n]
        loc = None
        if gaz and districts and len(districts) <= 3:
            hit = gaz.geocode(districts[0], iso) or gaz.geocode_fine(districts[0], iso)
            loc = hit and (hit["lat"], hit["lon"], "region")
        if not loc:
            pt = ctx.countries.label_point(iso)
            if not pt:
                continue
            loc = (pt[0], pt[1], "country")
        name = ctx.countries.name(iso, "fr")
        where = ", ".join(districts[:4]) if districts else name
        text = sentence(f)
        url = PAGE.format(r.get("id"))
        ev = make_event(
            id=f"ifrc_go-{key}", source=SOURCE, category=cat, severity=severity(f),
            title=f"{label} – {where}{'' if where == name else f' ({name})'} : {text}"[:220],
            summary=f"Bilan du rapport de terrain de la Croix-Rouge ou du Croissant-Rouge{f' du {rep:%d/%m/%Y}' if rep else ''} : {text}.",
            date=to_iso(start), start=to_iso(start), lat=loc[0], lon=loc[1], url=url, place=where[:160], precision=loc[2], country=iso)
        ev["impact"] = {**f, "by": SOURCE, "who": by, "at": to_iso(rep) if rep else to_iso(start), "url": url}
        if rep:
            ev["reported"] = to_iso(rep)
        out.append(ev)
    return out


def fetch(cfg, ctx):
    from .. import press
    data = http.get_json(cfg.get("url") or URL, params={"format": "json", "limit": int(cfg.get("limit", 60)), "ordering": "-created_at"},
                         headers={"Accept-Language": "en"}, retries=1, timeout=60)
    out = parse(data, ctx, int(cfg.get("days", 30)), press.gazetteer(ctx.countries, ctx.log))
    ctx.log(f"  IFRC GO : {len((data or {}).get('results') or [])} rapport(s) de terrain lus, {len(out)} urgence(s) chiffrée(s) sur "
            f"{int(cfg.get('days', 30))} jours, {sum(e['impact'].get('dead', 0) for e in out)} mort(s) recensé(s)")
    return out
