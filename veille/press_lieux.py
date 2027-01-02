"""Lieu d'un titre de presse (v0.229, sorti de veille/press.py) : pays cité, puis ville (GeoNames), et précision complémentaire.

`Gazetteer` charge le dictionnaire une fois (`gazetteer(countries)`) ; `refine_location` et `refine_regional` précisent les fiches."""
import io
import json
import re
import zipfile

from . import http, lieu
from .config import ROOT
from .press_mots import (LOC_PREP, NATURAL, PREP_LANGS, SPEECH_VERBS, STOP_PLACES, _ARABIC, _HEBREW, _NOSPACE, norm)

GEONAMES_URL = "https://download.geonames.org/export/dump/cities15000.zip"
GEONAMES_DIR = ROOT / "data" / "geonames"
GEONAMES_FINE_URL = "https://download.geonames.org/export/dump/cities500.zip"   # v0.195 : localités de plus de 500 habitants
FINE_HOMONYM_KM = 40    # deux localités du même nom plus éloignées que cela : on ne choisit pas au hasard
FINE_REGION_KM = 350    # une localité trop loin de la province citée n'est pas la bonne

# ------------------------------------------------------------------ géographie
class Gazetteer:
    def __init__(self, countries, log=print, min_pop=15000):
        self.countries = countries
        self.log = log
        self.by_country = {}       # iso2 → {nom normalisé: (nom, lat, lon, population, capitale?)}
        self.country_names = []    # (regex, iso2)
        self.ready = False
        self.fine = None           # petites localités, chargées au premier besoin (v0.195)
        self.min_pop = min_pop
        self.big = {}              # grandes villes (> 1 M hab.) : nom → (ville, iso2)
        self.big_ambiguous = set()
        self.nospace = {}          # iso2 → [(nom en thaï/chinois/birman…, entrée)] : recherche en sous-chaîne
        self.nospace_countries = []  # (nom de pays en chinois, japonais, thaï…, iso2) : recherche en sous-chaîne (v0.28)

    def load(self):
        if self.ready:
            return self
        path = GEONAMES_DIR / "cities15000.txt"
        if not path.exists():
            GEONAMES_DIR.mkdir(parents=True, exist_ok=True)
            self.log("  Téléchargement du dictionnaire de villes GeoNames (une seule fois, ~3 Mo)…")
            raw = http.get(GEONAMES_URL, timeout=120).content
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                path.write_bytes(z.read("cities15000.txt"))
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                f = line.rstrip("\n").split("\t")
                if len(f) < 15:
                    continue
                try:
                    pop = int(f[14] or 0)
                except ValueError:
                    pop = 0
                if pop < self.min_pop:
                    continue
                iso, lat, lon, code = f[8], float(f[4]), float(f[5]), f[7]
                entry = (f[1], lat, lon, pop, code == "PPLC")
                names = {f[1], f[2]} | {a for a in f[3].split(",") if a}
                d = self.by_country.setdefault(iso, {})
                for n in names:
                    k = norm(n)
                    if _NOSPACE.search(k):
                        # chinois, thaï… : un nom de 2 caractères est trop ambigu (« 河西 » dans « 约旦河西岸 », la
                        # Cisjordanie, donnait Genhe en Mongolie-Intérieure) sauf pour les très grandes villes (v0.28)
                        if (len(k) >= 3 and pop >= 50000) or (len(k) >= 2 and pop >= 1000000):
                            self.nospace.setdefault(iso, []).append((k, entry))
                        continue
                    if len(k) < 4 or k.isdigit() or k in STOP_PLACES or len(k.split()) > 4:
                        continue
                    if len(k) <= 3 and pop < 50000:
                        continue
                    if k not in d or d[k][3] < pop:
                        d[k] = entry
                    if pop >= 1000000:
                        prev = self.big.get(k)
                        if prev and prev[1] != iso:
                            self.big_ambiguous.add(k)
                        elif not prev or prev[0][3] < pop:
                            self.big[k] = (entry, iso)
        own = {}   # v0.224 : nom propre d'une ville (pas une variante) → pays ; « Puno » (Pérou) n'est pas une variante de Pune
        for iso, d in self.by_country.items():
            for k, e in d.items():
                if e[3] >= 50000 and norm(e[0]) == k:
                    own.setdefault(k, set()).add(iso)
        for iso, d in self.by_country.items():   # une variante qui est le vrai nom d'une ville étrangère ne compte pas
            for k in [k for k, e in d.items() if norm(e[0]) != k and own.get(k, {iso}) - {iso} and iso not in own[k]]:
                del d[k]
        for k, (e, iso) in self.big.items():
            if norm(e[0]) != k and own.get(k, {iso}) - {iso}:
                self.big_ambiguous.add(k)
        self.big_entries = {k: v[0] for k, v in self.big.items() if k not in self.big_ambiguous}
        self.big_iso = {v[0][0]: v[1] for k, v in self.big.items() if k not in self.big_ambiguous}
        names = {}
        for item in self.countries.items:
            for n in {item["name_en"], item["name_fr"]}:
                k = norm(n or "")
                if len(k) > 3 and k not in AMBIGUOUS_COUNTRY_NAMES:
                    names[k] = item["iso2"]
        names.update(_extra_country_aliases())
        for alias, iso in SCRIPT_COUNTRY_ALIASES.items():
            k = norm(alias)
            if _NOSPACE.search(k):
                self.nospace_countries.append((k, iso))
            else:   # arabe, persan, hébreu, cyrillique, devanagari : mot entier (« إسرائيلية » n'est pas « إسرائيل »)
                names[k] = iso
        for k, iso in _cldr_country_names().items():   # 28 langues (v0.28 : « França », « Ucrânia », « Arnavutluk »)
            names.setdefault(k, iso)
        self.country_index = names
        self.country_max_words = max(len(k.split()) for k in names)
        self.ready = True
        return self

    def country_mentions(self, title):
        """Pays cités dans le titre, dans l'ordre : [(position, iso2, acteur ?, entre guillemets ?)] (v0.28)."""
        t = strip_media(norm(title))
        quoted = [m.span() for m in _QUOTED_RE.finditer(t)]
        found = []
        # v0.224 : apostrophes et tirets de bord retirés (« del Libano' »), États américains écrits en minuscules écartés
        toks = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"\w(?:[\w'’-]*\w)?", t)]
        low = lieu.minuscules(re.findall(r"[\w-]+", strip_media(title)), re.findall(r"[\w-]+", t))
        idx = self.country_index
        for i in range(len(toks)):
            for n in range(min(self.country_max_words, len(toks) - i), 0, -1):
                key = " ".join(x[2] for x in toks[i:i + n])
                iso = idx.get(key)
                if not iso and n == 1:
                    for strip in _script_prefix_variants(key):
                        iso = idx.get(strip)
                        if iso:
                            break
                if iso and not (key in low and key in US_STATES):   # « Caxemira indiana », mais « la ciudad argentina »
                    found.append((toks[i][0], toks[i + n - 1][1], iso))
                    break
        for k, iso in self.nospace_countries:
            i = t.find(k)
            while i >= 0:
                found.append((i, i + len(k), iso))
                i = t.find(k, i + len(k))
        found.sort(key=lambda x: (x[0], -x[1]))
        out = []
        for start, end, iso in found:
            if out and start < out[-1][4]:
                continue   # « soudan du sud » contient « soudan »
            after = t[end:end + 40]
            actor = bool(_ACTOR_AFTER_RE.match(after)) or (bool(_NOSPACE.search(t[start:end])) and
                                                           any(after.startswith(x) for x in CJK_ACTOR_SUFFIX))
            inq = any(a <= start < b for a, b in quoted)
            out.append((start, iso, actor, inq, end))
        return [x[:4] for x in out]

    def find_country(self, title, with_actor=False):
        """Pays où se passe le fait : premier pays cité hors guillemets qui n'est pas l'auteur d'une frappe
        (« Russia hits central Kyiv » : la Russie est l'acteur), sinon le premier cité."""
        ms = self.country_mentions(title)
        if not ms:
            return (None, False, -1) if with_actor else None
        outside = [m for m in ms if not m[3]] or ms
        place = [m for m in outside if not m[2]]
        best = place[0] if place else outside[0]
        target = lieu.victime(strip_media(norm(title)), ms)   # v0.224 : « ataque de Rusia contra Ucrania »
        if target:
            best = next(m for m in ms if m[1] == target)
        return (best[1], best[2], best[0]) if with_actor else best[1]

    def find_city(self, title, iso, allow_capital_bare=False, lang=""):
        """Ville du pays citée dans le titre (la plus peuplée si plusieurs)."""
        d = self.by_country.get(iso)
        if not d:
            return None
        title = strip_media(title)
        hit = self._match(title, d, allow_capital_bare, lang in PREP_LANGS)
        if hit or not _NOSPACE.search(title):
            return hit
        t = norm(title)  # titres en thaï, chinois… : nom de ville cherché dans le texte (le plus long, puis le plus peuplé)
        found = [(len(k), e[3], e) for k, e in self.nospace.get(iso, []) if k in t]
        if not found:
            return None
        e = max(found)[2]
        return {"place": e[0], "lat": e[1], "lon": e[2], "capital": e[4], "pop": e[3]}

    def geocode(self, place, iso):
        """Coordonnées d'un lieu nommé (par l'IA) dans un pays donné."""
        d = self.by_country.get(iso) or {}
        hit = d.get(norm(place)) or next((v for k, v in d.items() if k.startswith(norm(place) + " ")), None)
        return {"place": hit[0], "lat": hit[1], "lon": hit[2]} if hit else None

    def _load_fine(self):
        """Petites localités (GeoNames, plus de 500 habitants), seulement pour un lieu nommé par l'IA dans un pays connu
        (v0.195) : dans un titre, ces noms seraient trop souvent des mots courants ou des patronymes."""
        if self.fine is not None:
            return self.fine
        self.fine = {}
        path = GEONAMES_DIR / "localites500.tsv"
        try:
            if not path.exists():
                GEONAMES_DIR.mkdir(parents=True, exist_ok=True)
                self.log("  Téléchargement des petites localités GeoNames (une seule fois, ~12 Mo)…")
                raw = http.get(GEONAMES_FINE_URL, timeout=180).content
                with zipfile.ZipFile(io.BytesIO(raw)) as z, z.open("cities500.txt") as fh:
                    rows = []
                    for line in io.TextIOWrapper(fh, encoding="utf-8"):
                        f = line.rstrip("\n").split("\t")
                        if len(f) < 15:
                            continue
                        alts = {norm(a) for a in [f[1], f[2], *f[3].split(",")] if a and not _NOSPACE.search(a)}
                        alts = sorted(k for k in alts if len(k) >= 4 and not k.isdigit() and k not in STOP_PLACES and len(k.split()) <= 4)
                        if alts:
                            rows.append("\t".join([f[8], f[1], f[4], f[5], "|".join(alts)]))
                tmp = path.with_suffix(".tmp")
                tmp.write_text("\n".join(rows), encoding="utf-8")
                tmp.replace(path)
            with open(path, encoding="utf-8") as fh:   # lignes gardées par pays, index bâti pour les seuls pays demandés
                for line in fh:
                    self.fine.setdefault(line[:2], []).append(line)
        except Exception as exc:   # hors ligne, fichier abîmé : la province ou le pays suffisent, réessayé au passage suivant
            self.log(f"  Petites localités indisponibles ({type(exc).__name__})")
        return self.fine

    def geocode_fine(self, place, iso, near=None):
        """Petite localité nommée par l'IA. Plusieurs homonymes éloignés : on garde celle de la province citée (`near`),
        sinon aucune."""
        from .geo import haversine_km
        rows = self._load_fine().get(iso) or []
        if isinstance(rows, list):   # premier appel pour ce pays : lignes → {nom normalisé: [localités]}
            idx = {}
            for line in rows:
                _, name, lat, lon, alts = line.rstrip("\n").split("\t")
                for k in alts.split("|"):
                    idx.setdefault(k, []).append((name, float(lat), float(lon)))
            self.fine[iso] = rows = idx
        found = rows.get(norm(place or "")) or []
        if near:
            found = sorted((f for f in found if haversine_km(near["lat"], near["lon"], f[1], f[2]) <= FINE_REGION_KM),
                           key=lambda f: haversine_km(near["lat"], near["lon"], f[1], f[2]))
        if not found:
            return None
        e = found[0]
        if any(haversine_km(e[1], e[2], f[1], f[2]) > FINE_HOMONYM_KM for f in found[1:]):
            return None
        return {"place": e[0], "lat": e[1], "lon": e[2]}

    def _match(self, title, d, allow_capital_bare, prep_langs=False):
        t = lieu.masque(norm(title))   # v0.224 : « Norte de Santander », « Parigi Moutong » ne se lisent pas mot à mot
        tokens = re.findall(r"[\w·-]+", t)
        raw_tokens = re.findall(r"[\w-]+", title)
        traps = lieu.pieges()
        hits, keys = [], []
        for size in (3, 2, 1):
            for i in range(len(tokens) - size + 1):
                key = " ".join(tokens[i:i + size])
                if key in d:
                    first = raw_tokens[i] if i < len(raw_tokens) else ""
                    if first[:1].isalpha() and first[:1].islower() and first[:1].upper() != first[:1]:
                        continue  # mot commun en minuscules (« nice day »)
                    nxt = tokens[i + size] if i + size < len(tokens) else ""
                    if nxt in PLACE_SUFFIX:
                        continue  # « Monterey Park » (Californie) n'est pas Monterrey (Mexique) (v0.28)
                    prev = tokens[i - 1] if i > 0 else ""
                    if size == 1 and ((key in traps and prev not in LOC_PREP_STRONG) or key in lieu.GENERIQUES
                                      or lieu.personne(raw_tokens, i, key, prev in LOC_PREP_STRONG)):
                        continue  # v0.224 : mot courant ou prénom (« peste 120 », « Vladimir Poutine »)
                    hits.append((d[key], nxt, prev))
                    keys.append(key)
        if not hits:
            return None
        # Une capitale désigne souvent le gouvernement (« Paris met en garde Moscou ») :
        # on ne la retient que précédée d'une préposition de lieu, ou pour une catastrophe naturelle.
        places = [h for h, nxt, prev in hits
                  if (not h[4] or (nxt not in SPEECH_VERBS and (allow_capital_bare or prev in LOC_PREP)))
                  # petite ville (< 150 000 hab.) : souvent un nom de personne ou un homonyme → préposition exigée
                  and not (prep_langs and not h[4] and h[3] < 150000 and prev not in LOC_PREP)]
        if not places:
            return None
        non_capital = [p for p in places if not p[4]]
        best = max(non_capital or places, key=lambda p: p[3])
        key, nxt, prev = next((k, n, pr) for (h, n, pr), k in zip(hits, keys) if h is best)
        return {"place": best[0], "lat": best[1], "lon": best[2], "capital": best[4], "key": key, "prev": prev,
                "pop": best[3]}

    def locate(self, title, country_hint=None, category=None, lang=""):
        """Renvoie {country, place, lat, lon, precision} ou {country} ou None."""
        natural = category in NATURAL
        title = strip_media(title)
        cited, actor, cited_pos = self.find_country(title, with_actor=True)
        named = lieu.compose(norm(title))   # v0.224 : nom composé sans ambiguïté, plus fort que le pays du média
        if named and (not cited or actor or cited == named[0] or named[0] not in {m[1] for m in self.country_mentions(title)}):
            city = self.find_city(title, named[0], natural, lang)
            if city and named[2] is not None:
                from .geo import haversine_km
                city = city if haversine_km(city["lat"], city["lon"], named[2], named[3]) < 400 else None
            if city:
                return {"country": named[0], "place": city["place"], "lat": city["lat"], "lon": city["lon"], "precision": "city"}
            if named[2] is not None:
                return {"country": named[0], "place": named[1], "lat": named[2], "lon": named[3],
                        "precision": "city" if named[1] in lieu.VILLES else "region"}
            return {"country": named[0]}
        cited = cited or demonym_place(title)
        iso = cited or country_hint
        if iso:
            # pays déduit de l'édition du flux (Google News États-Unis, Chine…) ou seulement auteur d'une frappe : une
            # grande ville étrangère citée l'emporte sur un homonyme local (« near Paris » n'est pas Paris, Texas ni
            # Parys en Afrique du Sud) ou sur une ville d'origine (« Hyderabad man killed in Riyadh airport attack ») (v0.28)
            big = self._match(title, self.big_entries, natural or actor, lang in PREP_LANGS)
            if big and self.big_iso.get(big["place"]) and self.big_iso[big["place"]] != iso:
                local = self.find_city(title, iso, natural, lang)
                strong = big["prev"] in LOC_PREP_STRONG and not (local and local.get("prev") in LOC_PREP_STRONG)
                # même mot : la ville locale ne porte ce nom qu'en variante (« Paris » pour Parys, Afrique du Sud) ou est
                # un petit homonyme (Paris, Texas : 25 000 habitants contre 2 millions)
                same_word = bool(local) and local.get("key") == big["key"] and (
                    norm(local["place"]) != big["key"] or big.get("pop", 0) >= 20 * (local.get("pop") or 1))
                # pays cité (non auteur) : la grande ville l'emporte seulement si elle est citée avant lui, après « in »
                # (« strikes reported in Kyiv… Russia »), pas « attaque contre l'Ukraine… négociations à Saint-Pétersbourg »
                before = 0 <= norm(strip_media(title)).find(big["key"]) < cited_pos if cited_pos >= 0 else True
                if (cited and (actor or (strong and before))) or (not cited and (not local or same_word or strong)):
                    return {"country": self.big_iso[big["place"]], "place": big["place"], "lat": big["lat"],
                            "lon": big["lon"], "precision": "city"}
        if not iso:
            # pas de pays cité : on tente les grandes villes au nom sans ambiguïté
            city = self._match(title, self.big_entries, natural, lang in PREP_LANGS)
            if not city:
                return None
            iso = self.big_iso[city["place"]]
            return {"country": iso, "place": city["place"], "lat": city["lat"], "lon": city["lon"],
                    "precision": "city"}
        city = self.find_city(title, iso, natural, lang)
        if city:
            return {"country": iso, "place": city["place"], "lat": city["lat"], "lon": city["lon"],
                    "precision": "city"}
        return {"country": iso}


# Pays « auteur » d'un fait (v0.28) : « Russia hits Kyiv », « Israel strikes… », « 法国外长谴责… »
_ACTOR_AFTER_RE = re.compile(r"^(?:'s)?\s*(?:\w+\s+){0,1}(?:hits?|strikes?|struck|bombs?|bombed|attacks?|attacked|shells?|pounds?|"
                             r"launch(?:es|ed)?|fires?|fired|targets?|targeted|frappe\w*|bombarde\w*|attaque\w*|ataca\w*|"
                             r"bombardea\w*|golpea\w*|forces? (?:attack|strike|hit|launch|shell))\b")
CJK_ACTOR_SUFFIX = ("外长", "外交部", "总统", "总理", "政府", "军方", "国防部", "外相", "首相", "大統領", "政府は")
LOC_PREP_STRONG = {"in", "at", "on", "over", "near", "outside", "en", "a", "au", "dans", "pres", "em", "no", "na", "cerca", "im",
                   "bei", "nel", "nella", "в", "في", "قرب"}
_QUOTED_RE = re.compile(r'"[^"]{3,200}"|“[^”]{3,200}”|«[^»]{3,200}»|„[^“”]{3,200}[“”]')
def _script_prefix_variants(tok):
    """Préfixes collés de l'arabe (و، ف، ب، ل + ال) et de l'hébreu (ה، ב، ו، ל، מ، ש، כ) retirés : « والأردن » → « الأردن »."""
    out = []
    if _ARABIC.search(tok):
        for p in ("و", "ف", "ب", "ل"):
            if tok.startswith(p) and len(tok) > 4:
                out.append(tok[1:])
        if tok.startswith("لل"):
            out.append("ال" + tok[2:])
    elif _HEBREW.search(tok):
        for k in (1, 2):
            if len(tok) > k + 2 and all(c in "הבולמשכ" for c in tok[:k]):
                out.append(tok[k:])
    return out
# noms de pays ambigus en anglais ou en français : « Salvador » (Bahia), « Georgia » (État américain), « Jordan » (prénom)
AMBIGUOUS_COUNTRY_NAMES = {"salvador", "georgia", "georgie"}
US_STATES = ["alabama", "alaska", "arizona", "arkansas", "california", "californie", "colorado", "connecticut", "delaware",
             "florida", "floride", "hawaii", "idaho", "illinois", "indiana", "iowa", "kansas", "kentucky", "louisiana",
             "louisiane", "maine", "maryland", "massachusetts", "michigan", "minnesota", "mississippi", "missouri",
             "montana", "nebraska", "nevada", "new hampshire", "new jersey", "new mexico", "nouveau-mexique",
             "north carolina", "caroline du nord", "north dakota", "ohio", "oklahoma", "oregon", "pennsylvania",
             "pennsylvanie", "rhode island", "south carolina", "caroline du sud", "south dakota", "tennessee", "texas",
             "utah", "vermont", "virginia", "virginie", "west virginia", "wisconsin", "wyoming", "carolina del norte",
             "carolina del sur", "luisiana", "pensilvania", "nuevo mexico", "virginia occidental"]
_CLDR = {}


def _cldr_country_names():
    """Noms de pays en 28 langues (config/country_names.json, généré par tools/build_country_names.py)."""
    if "n" not in _CLDR:
        try:
            raw = json.loads((ROOT / "config" / "country_names.json").read_text(encoding="utf-8"))["names"]
        except (OSError, ValueError, KeyError):
            raw = {}
        _CLDR["n"] = {norm(k): v for k, v in raw.items()
                      if norm(k) not in AMBIGUOUS_COUNTRY_NAMES and norm(k) not in DEMONYMS}
    return _CLDR["n"]


# Noms de pays et territoires dans d'autres écritures (v0.28) : un titre chinois sur la Cisjordanie ne doit pas être
# placé en Chine parce que le flux vient de l'édition chinoise de Google News. Pays « acteurs » fréquents (Israël,
# Russie, États-Unis) volontairement absents des écritures sans espaces : le premier pays cité serait souvent l'auteur
# de la frappe, pas le lieu.
SCRIPT_COUNTRY_ALIASES = {
    # chinois
    "约旦河西岸": "PS", "加沙": "PS", "黎巴嫩": "LB", "叙利亚": "SY", "也门": "YE", "苏丹": "SD", "南苏丹": "SS",
    "缅甸": "MM", "乌克兰": "UA", "阿富汗": "AF", "巴基斯坦": "PK", "伊拉克": "IQ", "索马里": "SO", "海地": "HT",
    "刚果": "CD", "马里": "ML", "尼日尔": "NE", "尼日利亚": "NG", "利比亚": "LY", "埃塞俄比亚": "ET", "菲律宾": "PH",
    "印度尼西亚": "ID", "印尼": "ID", "泰国": "TH", "越南": "VN", "日本": "JP", "韩国": "KR", "朝鲜": "KP", "台湾": "TW",
    "香港": "HK", "澳门": "MO", "墨西哥": "MX", "巴西": "BR", "法国": "FR", "德国": "DE", "英国": "GB", "意大利": "IT",
    "西班牙": "ES", "土耳其": "TR", "印度": "IN", "孟加拉": "BD", "尼泊尔": "NP", "斯里兰卡": "LK", "马来西亚": "MY",
    "柬埔寨": "KH", "老挝": "LA", "新加坡": "SG", "澳大利亚": "AU", "新西兰": "NZ", "埃及": "EG", "沙特": "SA",
    "约旦": "JO", "伊朗": "IR",
    # japonais
    "ヨルダン川西岸": "PS", "ガザ": "PS", "レバノン": "LB", "シリア": "SY", "イエメン": "YE", "ウクライナ": "UA",
    "ミャンマー": "MM", "アフガニスタン": "AF", "フィリピン": "PH", "インドネシア": "ID", "韓国": "KR",
    # thaï
    "เมียนมา": "MM", "พม่า": "MM", "กัมพูชา": "KH", "ลาว": "LA", "มาเลเซีย": "MY", "ฟิลิปปินส์": "PH",
    "อินโดนีเซีย": "ID", "เวียดนาม": "VN", "ญี่ปุ่น": "JP", "จีน": "CN", "ยูเครน": "UA", "กาซา": "PS",
    # arabe (mot entier)
    "فلسطين": "PS", "غزة": "PS", "الضفة الغربية": "PS", "لبنان": "LB", "سوريا": "SY", "العراق": "IQ", "اليمن": "YE",
    "السودان": "SD", "مصر": "EG", "ليبيا": "LY", "تونس": "TN", "الجزائر": "DZ", "المغرب": "MA", "الأردن": "JO",
    "السعودية": "SA", "الكويت": "KW", "قطر": "QA", "البحرين": "BH", "الإمارات": "AE", "الصومال": "SO",
    "مالي": "ML", "النيجر": "NE", "تشاد": "TD", "نيجيريا": "NG", "أفغانستان": "AF", "باكستان": "PK", "أوكرانيا": "UA",
    "إيران": "IR", "تركيا": "TR", "أبيي": "SD",
    # gentilés arabes (« وزير الداخلية الأردني ») ; israélien volontairement absent (souvent l'auteur de la frappe)
    "الأردني": "JO", "الأردنية": "JO", "السوري": "SY", "السورية": "SY", "العراقي": "IQ", "العراقية": "IQ",
    "اللبناني": "LB", "اللبنانية": "LB", "اليمني": "YE", "اليمنية": "YE", "السوداني": "SD", "السودانية": "SD",
    "المصري": "EG", "المصرية": "EG", "الليبي": "LY", "الليبية": "LY", "الفلسطيني": "PS", "الفلسطينية": "PS",
    "الصومالي": "SO", "الصومالية": "SO", "التونسي": "TN", "التونسية": "TN", "الجزائري": "DZ", "الجزائرية": "DZ",
    "المغربي": "MA", "المغربية": "MA", "الكويتي": "KW", "القطري": "QA", "الأفغاني": "AF", "الباكستاني": "PK",
    # persan et ourdou (mot entier ; « آذربایجان » volontairement absent : province iranienne)
    "افغانستان": "AF", "پاکستان": "PK", "عراق": "IQ", "سوریه": "SY", "یمن": "YE", "اوکراین": "UA", "ایران": "IR",
    "ترکیه": "TR", "هند": "IN", "بھارت": "IN",
    # hébreu
    "לבנון": "LB", "סוריה": "SY", "עזה": "PS", "תימן": "YE", "איראן": "IR", "עיראק": "IQ",
    # devanagari (hindi, népali)
    "पाकिस्तान": "PK", "नेपाल": "NP", "बांग्लादेश": "BD", "अफगानिस्तान": "AF", "श्रीलंका": "LK", "भारत": "IN",
}
PLACE_SUFFIX = {"park", "beach", "heights", "springs", "hills", "valley", "county", "township", "falls", "creek",
                "harbor", "harbour", "gardens", "grove", "ridge", "bluffs", "shores"}
MEDIA_NAMES = ["new york times", "new york post", "new york daily news", "washington post", "los angeles times",
               "la times", "chicago tribune", "boston globe", "times of israel", "jerusalem post", "times of india",
               "hindustan times", "economic times", "khaleej times", "gulf times", "tehran times", "moscow times",
               "kyiv independent", "kyiv post", "the guardian", "al jazeera", "bbc", "cnn", "france 24", "le parisien",
               "ouest-france", "la depeche", "le dauphine", "le progres", "dallas morning news", "houston chronicle",
               "miami herald", "seattle times", "irish times", "straits times", "bangkok post", "jakarta post",
               "manila times", "japan times", "korea times", "china daily", "global times", "south china morning post",
               "arab news", "jordan times", "egypt independent", "daily nation", "sydney morning herald", "the hindu",
               "dawn", "the nation", "punch", "vanguard", "premium times"]
_MEDIA_RE = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in sorted(MEDIA_NAMES, key=len, reverse=True)) + r")(?!\w)", re.I)


DEMONYMS = {"ukrainian": "UA", "russian": "RU", "israeli": "IL", "palestinian": "PS", "lebanese": "LB", "syrian": "SY",
            "iraqi": "IQ", "iranian": "IR", "yemeni": "YE", "sudanese": "SD", "nigerian": "NG", "malian": "ML",
            "burkinabe": "BF", "somali": "SO", "kenyan": "KE", "ethiopian": "ET", "congolese": "CD", "pakistani": "PK",
            "afghan": "AF", "indian": "IN", "french": "FR", "german": "DE", "british": "GB", "spanish": "ES",
            "italian": "IT", "mexican": "MX", "colombian": "CO", "brazilian": "BR", "haitian": "HT", "venezuelan": "VE",
            "turkish": "TR", "saudi": "SA", "egyptian": "EG", "libyan": "LY", "burmese": "MM", "filipino": "PH",
            "thai": "TH", "chinese": "CN", "japanese": "JP", "ecuadorian": "EC", "peruvian": "PE", "chilean": "CL",
            "argentine": "AR", "cameroonian": "CM", "chadian": "TD", "nigerien": "NE", "mozambican": "MZ",
            "ukrainienne": "UA", "russe": "RU", "israelienne": "IL", "libanaise": "LB", "syrienne": "SY",
            "irakienne": "IQ", "malienne": "ML", "nigeriane": "NG", "congolaise": "CD", "mexicaine": "MX"}
_DEMONYM_PLACE_RE = re.compile(r"\b(" + "|".join(DEMONYMS) + r")\s+(?:city|town|village|region|province|oblast|state|capital|port|"
                               r"border town|district)\b|\b(?:ville|region|province|localite|capitale) (" + "|".join(DEMONYMS) + r")\b")


def demonym_place(title):
    """« Ukrainian city of Oleshky », « la ville ukrainienne de… » : pays du lieu (v0.28)."""
    m = _DEMONYM_PLACE_RE.search(norm(title))
    return DEMONYMS.get(m.group(1) or m.group(2)) if m else None


def strip_media(text):
    """Retire les noms de médias (« New York Times », « Times of Israel », « 京都新聞 », « جريدة المدينة ») avant la
    géolocalisation (v0.28)."""
    return _MEDIA_SCRIPT_RE.sub(" ", _MEDIA_RE.sub(" ", _PAS_ETAT_RE.sub(" ", text or "")))


_PAS_ETAT_RE = re.compile(r"\bsierra\s+nevada\b", re.I)   # v0.232 : massif de Colombie, d'Espagne ou de Californie, jamais l'État du Nevada


_MEDIA_SCRIPT_RE = re.compile(r"[\u4e00-\u9fff]{1,4}(?:新聞|新闻|日報|日报|時報|时报)|（[^）]{0,30}(?:NEWS|新聞|ニュース)[^）]{0,30}）|"
                              r"(?:جريدة|صحيفة|موقع|قناة)\s+\S+")


def _extra_country_aliases():
    return {"usa": "US", "etats-unis": "US", "uk": "GB", "royaume-uni": "GB",
            "britain": "GB", "rdc": "CD", "drc": "CD", "dr congo": "CD", "congo-kinshasa": "CD",
            "cote d'ivoire": "CI", "ivory coast": "CI", "burma": "MM", "birmanie": "MM", "gaza": "PS",
            "cisjordanie": "PS", "west bank": "PS", "turkiye": "TR", "russie": "RU", "ukraine": "UA",
            "centrafrique": "CF", "soudan du sud": "SS", "coree du nord": "KP", "north korea": "KP",
            "south korea": "KR", "coree du sud": "KR", "taiwan": "TW", "kosovo": "XK",
            **{s: "US" for s in US_STATES}}


_GAZ = {}


def gazetteer(countries, log=print):
    """Dictionnaire de villes partagé par la collecte (chargé une fois), ou None s'il est indisponible."""
    if "g" not in _GAZ:
        try:
            _GAZ["g"] = Gazetteer(countries, log).load()
        except Exception as exc:
            log(f"  Presse : dictionnaire de villes indisponible ({exc}) – pas de géolocalisation")
            _GAZ["g"] = None
    return _GAZ["g"]


GENERIC_SUMMARY = "Detected in local and international press"


def _texts(ev):
    """Textes où chercher la ville, du plus sûr au moins sûr : titre de l'article lu, titre de presse, puis le résumé de
    l'IA (v0.99 : il nomme souvent la ville que le titre tait ; jamais le résumé générique d'un regroupement)."""
    out = []
    if ev.get("headline"):
        out.append(("titre", ev["headline"]))
    if ev.get("source") == "Press" and ev.get("title"):
        out.append(("titre", ev["title"]))
    for key in ("summary", "summary_fr"):
        s = ev.get(key) or ""
        if s and not s.startswith(GENERIC_SUMMARY):
            out.append(("resume", s))
    return out


def refine_regional(events, countries, log):
    """Incidents placés au niveau d'une région (GDELT, provinces) ou au centre du pays : si l'article cite une ville du
    pays, on la retient (précision « ville »). Pour une région, la ville doit être proche du point actuel (< 400 km) ;
    pour le pays seul, le point actuel (centre du pays) ne dit rien : seule compte l'appartenance au pays (v0.99, P0
    n° 12). La capitale seule n'est jamais retenue (« Moscou annonce… » ne place pas l'incident à Moscou)."""
    from .geo import haversine_km
    gaz = None
    moved = {"titre": 0, "resume": 0}
    for ev in events:
        if ev.get("precision") not in ("region", "country") or not ev.get("country") or ev.get("zone"):   # v0.201 : zone officielle
            continue
        texts = _texts(ev)
        if not texts:
            continue
        gaz = gaz or gazetteer(countries, log)
        if not gaz:
            return 0
        for origin, text in texts:
            city = gaz.find_city(text, ev["country"], False, ev.get("lang", "") if origin == "titre" else "")
            if not city:
                continue
            near = (ev.get("precision") == "country" or ev.get("lat") is None
                    or haversine_km(ev["lat"], ev["lon"], city["lat"], city["lon"]) < 400)
            if near:
                ev.update(lat=city["lat"], lon=city["lon"], place=city["place"], precision="city", geo_from=origin)
                moved[origin] += 1
                break
    n = moved["titre"] + moved["resume"]
    if n:
        log(f"  Géolocalisation : {n} incident(s) précisé(s) au niveau de la ville grâce à l'article "
            f"({moved['titre']} par le titre, {moved['resume']} par le résumé)")
    return n


# ------------------------------------------------------------------ géolocalisation complémentaire
def refine_location(loc, it, gaz, countries, log=None):
    """Titre sans ville reconnue : on cherche une ville dans le chapeau, puis une province (titre + chapeau)."""
    if loc and "lat" in loc:
        return loc
    iso = (loc or {}).get("country") or it.get("country_hint")
    if not iso:
        return loc
    snippet = (it.get("snippet") or "")[:300]     # le lieu se lit au début du chapeau
    if gaz and snippet:
        city = gaz.find_city(snippet, iso, False, it.get("lang", ""))
        if city:
            return {"country": iso, "place": city["place"], "lat": city["lat"], "lon": city["lon"], "precision": "city"}
    from . import admin1
    reg = admin1.find(f"{it.get('title', '')} {snippet}", iso, countries, log)
    if reg:
        return dict(reg, country=iso)
    return loc
