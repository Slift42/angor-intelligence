"""Les 14 régions éditoriales du Health & Security Radar et le rattachement de chaque pays (code ISO 3166-1 alpha-2).

Découpage repris de l'édition de référence (prompt « AXA Health & Security Radar ») : il ne correspond pas aux 17 régions
de la carte Angor (veille/foresight.py). Choix assumés : Mexique en Amérique du Nord, Soudan en Afrique de l'Est,
Égypte en Afrique du Nord, Afghanistan en Asie du Sud, Turquie et Chypre en Europe, Caucase et Asie centrale en
« Russia and Eurasia », territoires d'outre-mer rattachés à leur région géographique.
Sources : aucune (référentiel figé). Sortie : REGIONS, region_of(iso).
"""

REGIONS = [
    ("01", "North America"),
    ("02", "Central America and the Caribbean"),
    ("03", "South America"),
    ("04", "Europe"),
    ("05", "Russia and Eurasia"),
    ("06", "North Africa"),
    ("07", "West and Central Africa"),
    ("08", "East Africa"),
    ("09", "Southern Africa and the Indian Ocean"),
    ("10", "Middle East"),
    ("11", "India and South Asia"),
    ("12", "East and Southeast Asia"),
    ("13", "Pacific and Oceania"),
    ("14", "Antarctica"),
]
NAMES = dict(REGIONS)

_MEMBERS = {
    "01": "US CA MX GL PM BM",
    "02": "GT BZ SV HN NI CR PA CU JM HT DO PR BS TC KY VG VI AI AG KN MS GP MQ DM LC VC BB GD TT AW CW SX BQ MF BL",
    "03": "CO VE GY SR GF EC PE BR BO PY CL AR UY FK GS",
    "04": ("GB IE FR BE NL LU DE CH AT LI IT SM VA MT ES PT AD MC GI IS NO SE FI DK FO AX EE LV LT PL CZ SK HU SI HR BA "
           "RS ME XK MK AL GR BG RO CY TR IM JE GG SJ"),
    "05": "RU UA BY MD GE AM AZ KZ UZ TM KG TJ MN",
    "06": "MA DZ TN LY EG EH",
    "07": "MR SN GM GW GN SL LR CI ML BF NE NG GH TG BJ CV TD CM CF GQ GA CG CD ST AO",
    "08": "SD SS ET ER DJ SO KE UG RW BI TZ",
    "09": "ZA NA BW ZW ZM MW MZ LS SZ MG MU RE YT KM SC SH IO TF",
    "10": "SA AE QA BH KW OM YE IQ IR SY LB JO IL PS",
    "11": "IN PK AF BD LK NP BT MV",
    "12": "CN HK MO TW JP KR KP VN LA KH TH MM MY SG ID BN PH TL",
    "13": ("AU NZ PG FJ SB VU NC PF WS TO KI TV NR MH FM PW CK NU TK WF AS GU MP PN UM NF HM CC CX"),
    "14": "AQ BV",
}
_BY_ISO = {iso: code for code, members in _MEMBERS.items() for iso in members.split()}


def region_of(iso):
    """Code de région (« 01 » à « 14 ») d'un pays, ou None s'il est inconnu (code absent ou erroné)."""
    return _BY_ISO.get((iso or "").upper())


def countries_of(code):
    """Pays d'une région (liste de codes ISO)."""
    return _MEMBERS.get(code, "").split()
