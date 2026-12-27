"""Tri des grèves et mobilisations (v0.181, demande de Stef du 22/12/2026) : seules comptent celles qui changent l'activité.

kind(texte…) renvoie (« transport+massive » pour une grève générale qui arrête les transports) :
- « transport » : grosse grève qui touche les voyageurs ou la route – aérien (contrôle aérien, pilotes, personnel de cabine ou
  au sol, sûreté d'un aéroport), rail et métro d'un réseau, ferries, routiers au niveau national. Un bus de ville, une seule
  ligne ou un port de marchandises ne comptent pas ;
- « massive » : grève générale ou nationale interprofessionnelle, ou mobilisation de très grande ampleur (50 000 personnes ou
  100 interpellations au moins) : elle peut tourner à l'émeute ;
- None : le reste (supermarché, école, pharmacie, usine, data center…), sans effet sur l'activité ni sur les voyageurs. Écarté de
  l'agenda et des pré-alertes ; l'article reste au Fil.
Les frappes militaires (« drone strike »), la grève de la faim, une grève finie, levée ou jugée ne sont pas des grèves à venir.
Règles par mots, sans IA, dans les langues d'Europe les plus lues ; les titres sont en général déjà traduits en français.
"""
import re
import unicodedata

STRIKE = re.compile(r"\b(?:greves?|grevistes?|debrayages?|preavis|walk-?outs?|strik(?:e|es|ing)|huelgas?|paro nacional|scioperi|sciopero|"
                    r"streiks?|warnstreiks?|staking(?:en)?|strajk\w*|apergia)\b")
MILITARY = re.compile(r"\b(?:air|drone|missile|rocket|military|deadly|israeli|russian|ukrainian|us|american|iranian|saudi|precision)[ -]?strik|"
                      r"\bstrik\w+ (?:kill|hit|target|on|against|near)|\bairstrik|\bhunger strike|\bgreve de la faim|\bhuelga de hambre|\bstrike / boycott")
OVER = re.compile(r"\b(?:fin de (?:la |cette )?greve|greve (?:suspendue|levee|annulee|terminee|reportee|evitee)|(?:leve\w*|suspend\w*|annul\w*|evit\w*) (?:la |leur |son )?"
                  r"(?:preavis|greve)|apres (?:la|une|\w+ (?:jours|semaines|mois) de) greve|reprise (?:du|des|de)|"
                  r"strike (?:ends?|ended|over|called off|suspended|averted|avoided)|(?:call(?:s|ed)? off|ends?|averts?|suspends?) (?:the |a |planned )?strike|"
                  r"after (?:the |a )?\w*[- ]?(?:day|week|month)?s? ?strike ended|droit de greve|right to strike|apres un matin|se resorbent|desconvoca\w*|revocat\w*)\b")
TRAVEL = re.compile(r"\b(?:controle(?:urs?)? (?:du trafic )?aeriens?|aiguilleurs? du ciel|controle aerien|air traffic|atc|controladores aereos|controllori di volo|fluglotsen|"
                    r"aeroports?|airports?|aeropuertos?|aeroporti|aeroporto|flughafen|pilotes?|pilots?|pilotos|piloti|pilotenstreik|cabin crew|personnel navigant|"
                    r"pnc|hotesses|stewards?|bagagistes?|baggage handlers?|compagnies? aeriennes?|airlines?|air france|ryanair|easyjet|lufthansa|iberia|vueling|ita airways|klm|british airways|"
                    r"sncf|ratp|cheminots?|ferroviaires?|trains?|treni|trenes|comboios|zuge|rail(?:way|ways|road)?|rail workers|tgv|rer|eurostar|deutsche bahn|bahnstreik|gdl|evg|trenitalia|renfe|adif|sncb|nmbs|ns-?staking|cff|obb|"
                    r"metro|metros|subway|underground|tube|metropolitana|u-?bahn|ferr(?:y|ies)|traghetti|transports? (?:publics?|en commun|national\w*)|public transport|trasporti|transporte publico|"
                    r"routiers|truckers|truck drivers|camioneros|camionneurs|autotrasportatori|stations?-service|raffineries?|refiner(?:y|ies))\b")
# réseau local, fret, ou métier sans rapport cité avec un lieu de transport : pas une grosse grève de transport
MINOR = re.compile(r"\b(?:lignes? [a-z0-9]{1,3}|line [a-z0-9]{1,3}|bus|autobus|autocars?|cars scolaires|trams?|tramway|navettes?|shuttle|gares? routieres?|dockers?|dockworkers|portuaires?|"
                   r"enseignants?|professeurs?|teachers?|docentes|ecoles?|lycees?|universit\w+|infirmi\w+|nurses?|medecins?|doctors?|internes|pharmac\w+|hopita\w+|hospitals?|supermarches?|supermarkets?|"
                   r"supermercati|carrefour|auchan|creches?|proprete|ordures|garbage|dechets|musees?|data ?cent\w+|dhl|fedex|ups|cargo|fret|freight)\b")
NATION = re.compile(r"\b(?:national\w*|nationwide|a l'echelle du pays|pays entier|general\w*|toute la france|tout le pays|countrywide)\b")
GENERAL = re.compile(r"\b(?:greve general\w*|general strike|huelga general|paro nacional|paro general|sciopero generale|greve geral|generalstreik|algemene staking|"
                     r"greves? national\w*|nationwide strike|national strike|greve interprofessionnelle|mobilisations? (?:national\w*|interprofessionnelle|massive|historique)|"
                     r"journee (?:nationale )?(?:de mobilisation|d'action) nationale|journee nationale d'action|bloquons tout|mass (?:strike|protests?))\b")
STRONG = re.compile(r"\b(?:greve general\w*|general strike|huelga general|paro general|sciopero generale|greve geral|generalstreik|algemene staking|interprofessionnel\w*|bloquons tout)\b")
SECTORAL = re.compile(r"\b(?:greve|sciopero|strike|huelga)\b[^,;:]{0,20}\b(?:des |of |de los |dei )?(?:internes|infirmi\w+|medecins|enseignants|pharmac\w+|avocats|notaires|taxis|"
                      r"nurses|doctors|teachers|lawyers|supermarches|creches)\b|\b(?:les |des |the )?(?:internes|interns|medical residents|junior doctors|infirmiers?|infirmieres|medecins|enseignants|pharmaciens|avocats|nurses|doctors|teachers|lawyers)\b")
CROWD = re.compile(r"\b(?:manifest\w*|protest\w*|marche|marchers|mobilisation|mobilis\w*|rassembl\w*|demonstrat\w*|rall(?:y|ies)|descen\w+ dans la rue|took to the streets|defil\w*)\b")
ARREST = re.compile(r"(\d[\d .,]*\d|\d) (?:interpellations?|arrestations?|arrests?|arrested|gardes? a vue|detenidos|arresti)\b")
COUNT = re.compile(r"(\d+(?:[.,]\d+)?) ?(million|millions|millones|milioni)\b|(\d{1,3}(?:[ .,]\d{3})+|\d{5,8})(?! ?(?:€|euros?|\$|dollars?|km|t\b))")
MASS, ARRESTS = 50000, 100


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "").replace("’", "'").replace("\u202f", " ").replace("\xa0", " "))
    return re.sub(r"\s+", " ", s.encode("ascii", "ignore").decode()).lower().strip()


def crowd_size(t):
    """Plus grand nombre de personnes ou d'interpellations cité (interpellations ramenées à la même échelle)."""
    best = 0
    for m in COUNT.finditer(t):
        best = max(best, int(float(m[1].replace(",", ".")) * 1_000_000) if m[1] else int(re.sub(r"\D", "", m[3])))
    return best


def arrests(t):
    return max((int(re.sub(r"\D", "", m[1])) for m in ARREST.finditer(t)), default=0)


def one(text):
    t = norm(text)
    strike = bool(STRIKE.search(t)) and not MILITARY.search(t)
    crowd = bool(CROWD.search(t))
    out = []
    if (strike or crowd) and not OVER.search(t):
        if strike and TRAVEL.search(t) and not MINOR.search(t):
            trucks = re.search(r"\b(?:routiers|truckers|truck drivers|camioneros|camionneurs|autotrasportatori|stations?-service|raffineries?|refiner)", t)
            if not trucks or NATION.search(t):
                out.append("transport")
        if (crowd and (crowd_size(t) >= MASS or arrests(t) >= ARRESTS)) or (
                (STRONG if out else GENERAL).search(t) and not SECTORAL.search(t)):   # « grève nationale à la SNCF » : transport seulement
            out.append("massive")
    return "+".join(out) or None


def kind(*texts):
    """Type de grève d'après les versions d'un même titre (origine, français, anglais) : la première qui répond."""
    k = next((k for x in texts if x and (k := one(x))), None)
    if k and "massive" in k and any(SECTORAL.search(norm(x)) for x in texts if x) and not any(crowd_size(norm(x)) >= MASS or arrests(norm(x)) >= ARRESTS for x in texts if x):
        k = k.replace("transport+massive", "transport") if "transport" in k else None   # une profession seule, dite dans une autre langue
    return k


def is_strike(*texts):
    """Le texte parle-t-il d'une grève (et pas d'une frappe) ?"""
    return any(STRIKE.search(norm(x)) and not MILITARY.search(norm(x)) for x in texts if x)


def tag(items):
    """Pose « strike » (transport, massive) sur les événements ou articles de troubles ; l'enlève s'il ne s'applique plus."""
    n = 0
    for e in items or []:
        k = kind(e.get("title"), e.get("src_fr") or (None if e.get("std") else e.get("title_fr")), e.get("src_en") or (None if e.get("std") else e.get("title_en"))) if e.get("category") in ("unrest", "political", "infrastructure") else None
        if k:
            e["strike"] = k
            n += 1
        else:
            e.pop("strike", None)
    return n
