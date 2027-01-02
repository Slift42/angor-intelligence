# Connecteurs (sources de données)

Un connecteur = un module de `veille/connectors/`, déclaré dans `REGISTRY` (`veille/connectors/__init__.py`)
et activé par une entrée de `config/sources.json`. Exemple de référence, court et complet : `usgs.py`.

## Interface

```python
KIND = "events"            # ou "advisories"

def fetch(cfg, ctx):
    """cfg : l'entrée de la source dans config/sources.json (dict).
       ctx : veille.connectors.Context.
       KIND "events"     → renvoie une liste d'événements construits avec model.make_event(...)
       KIND "advisories" → renvoie {ISO2: {"level": 1..4, "scale": 4, "label": str, "url": str, "updated": str, ...}}"""
```

`ctx` (classe `Context`) fournit :

| Attribut | Usage |
|---|---|
| `ctx.countries` | `geo.Countries` : `locate(lat, lon)`, `by_country_name(nom)`, `get(iso2)`, `name(iso2, lang)` |
| `ctx.state` | Dictionnaire **persistant** entre deux collectes (curseurs, cache léger). Utiliser une clé propre à la source |
| `ctx.log(msg)` | Journal de la collecte (visible dans GitHub Actions) |
| `ctx.now` | Heure UTC de la collecte |
| `ctx.news` | Ajouter ici les articles **sans position** (fil d'actualité) |
| `ctx.press`, `ctx.econ` | Titres de presse à trier par `press.py` (le connecteur ne classe pas lui-même) |
| `ctx.prefetch` | Flux RSS déjà téléchargés en parallèle : `{url: réponse ou exception}` |
| `ctx.advisories` | Avis aux voyageurs déjà connus (lecture) |
| `ctx.purge` | Préfixes d'identifiants à effacer de l'historique |

## Règles

- **Réseau** : uniquement via `veille.http` (`get`, `get_json`) : délais, relances et authentification y sont gérés.
  Toujours passer un `timeout` raisonnable ; respecter `robots.txt` et les conditions d'utilisation.
- **Identifiants** : stables d'une collecte à l'autre et préfixés (`usgs-…`). Le préfixe sert à reconstruire
  l'historique quand la configuration d'une source change (`id_prefix` dans `collecte.py`).
- **Erreurs** : lever une exception si la source est indisponible ; `collecte.py` l'isole, compte les échecs
  et met la source en pause 24 h après 3 échecs. Pour une source à authentification, lever `http.AuthMissing`
  quand le secret manque : la source est alors ignorée proprement.
- **Budget** : le robot dispose de 20 minutes au total. Une source lente doit se limiter (`time_budget_s`, `pages_per_run`)
  et reprendre au tour suivant grâce à `ctx.state` (voir `uk_advisories.py`, `practical.py`).
- **robots.txt** (v0.28) : tout connecteur qui lit un site de presse, un flux ou une page passe `robots=True` à
  `http.get` (`rss`, `official_rss`, `outlet_feeds`, `telegram`, `gnews`, `outlets`, titres d'articles GDELT dans
  `enrich.py`). Le robots.txt du site est lu une fois par semaine (`veille/robots.py`, mémoire dans
  `store["state"]["robots"]`) ; une adresse interdite lève `RobotsDisallowed` sans qu'aucune requête parte. Les API
  documentées (USGS, NWS, FMI…) n'y sont pas soumises. Exemption : `"robots_exempt": ["hôte"]` dans la source, affichée
  dans l'état des sources ; à réserver à une transition décidée (aujourd'hui : `news.google.com` pour `gnews` et
  `outlets`, dont le robots.txt interdit `/rss/search`, en attendant que `outlet_feeds` prenne le relais).
- **Données** : événements, jamais personnes. Titre + résumé court + lien, jamais l'article complet.
- **Licence** : renseigner `license` dans `sources.json` et vérifier l'usage commercial avant la vente
  (ex. ACLED, OpenSky, Global Fishing Watch, airplanes.live : non commercial sans licence).

## Ajouter une source : marche à suivre

1. Créer `veille/connectors/ma_source.py` (en-tête : nom, URL, licence, ce que la source apporte).
2. L'ajouter à l'import et à `REGISTRY` dans `veille/connectors/__init__.py`.
3. La déclarer dans `config/sources.json` :
   ```json
   {"id": "ma_source", "type": "ma_source", "enabled": true, "name": "Nom affiché", "license": "CC BY 4.0"}
   ```
   Paramètres libres possibles (lus via `cfg.get(...)`).
4. Écrire un test sans réseau dans `tests/test_sources.py` (réponse simulée par `monkeypatch`, voir `test_avis_americain_motifs`).
5. Tester en réel : `python collecte.py --only ma_source`, puis vérifier « État des sources » sur la carte.
6. Si la source a besoin d'un secret : l'ajouter à `.env.example` (vide), à `collecte.yml` (`env:`) et au guide.
7. Mettre à jour [DONNEES.md](DONNEES.md) si un champ nouveau apparaît, `CHANGELOG.md` et l'aide utilisateur.
8. (v0.94) Régénérer le registre des licences : `python -m veille.licences` (met à jour `doc/REGISTRE_LICENCES.md` ; un
   test échoue sinon). Si l'usage commercial est clair mais mal déduit du champ `license`, l'écrire dans
   `config/licences.json` → `sources` avec sa raison.

## Connecteurs génériques (sans code)

| Type | Usage |
|---|---|
| `rss` | Flux RSS/Atom : presse, bulletins. Tolère les flux mal formés (`parse_xml`) |
| `official_rss` | Bulletins officiels (catégorie et gravité fixées ou déduites de mots-clés, géolocalisation GeoRSS / texte). Option `group` (v0.28) : expression à un groupe (nom de la tempête) ; seul le dernier bulletin de chaque groupe est gardé, sous un identifiant stable (NHC : un cyclone = une fiche) |
| `jsonapi` | API JSON authentifiée (fournisseur payant) : correspondance des champs dans la configuration |
| `mastodon`, `youtube`, `wikipedia_events` | v0.97 : comptes Mastodon (flux RSS public), chaînes YouTube (API officielle, clé gratuite `YOUTUBE_API_KEY`), Wikipédia « Current events » (faits sourcés du jour). Mécanique commune : `veille/connectors/social.py` |
| `cap_carte` | v0.108 : vigilances CAP du monde (registre OMM, mémoire `data/cap_monde.json` des chaînes mondiales) orange et rouge sur la carte, une fiche par service, phénomène et niveau ; hors Europe (Meteoalarm), États-Unis (NWS) et Brésil (INMET) ; aucun téléchargement |
| `telegram`, `bluesky` | Réseaux sociaux publics sans compte (v0.96) : canaux Telegram (aperçu t.me/s/) et comptes Bluesky (API publique) ; rotation (`per_run`, `always`), lectures parallèles, mise en sommeil automatique des canaux ou comptes introuvables (`candidate`) |
| `gnews`, `outlets` | Presse locale via Google News, en rotation par pays (exemption robots.txt **temporaire**, voir ci-dessous) |
| `outlet_feeds` | Flux RSS propres des médias de `press_outlets.json` : découverte (page d'accueil, puis `/feed/`, `/rss`…), puis lecture par roulement (v0.28) |
| `telegram` | Canaux publics (aperçu `t.me/s/…`), budget de temps |

Liste complète et état : `python collecte.py --list`.

## Langues de la presse (v0.25)

Les mots-clés de recherche (connecteurs `gnews` et `outlets`) et de tri (`press.py`) existent en 56 langues :
21 historiques dans `press.py` et `gnews.py`, 35 dans `veille/langs.py` (langues nordiques et baltes, Europe
centrale, Balkans – `sh` pour le serbe, le croate, le bosnien et le monténégrin en alphabet latin –, grec,
géorgien, arménien, azéri, ouzbek, mongol, hindi, népalais, pachto, tamoul, japonais, coréen, vietnamien, malais, filipino,
birman, khmer, swahili, haoussa). Ajouter une langue : une entrée dans `LANGS` (requête, mots par catégorie, morts et
blessés, arrestations, procédures, sport), son édition Google News dans `EDITIONS` si elle existe, puis des cas
de test dans `tests/test_press.py` (`MULTI_GARDER`, `MULTI_ECARTER`). Les mots de 4 lettres ou moins sont cherchés
en mot entier : vérifier qu'ils n'ont pas un autre sens dans une autre langue (« hari », « sud », « vita »…).

## Santé des médias de référence (v0.25)

`outlets.py` tient, pour chaque média du catalogue, le nombre de requêtes où il figurait et de titres obtenus
(`store["state"]["outlet_stats"]`). Un média sans aucun titre après 30 requêtes est un « média muet » : domaine
erroné, site fermé ou média sans actualité de sûreté. La liste est publiée dans « État des sources » (`outlets_health`)
pour correction dans `tools/outlets_src.py`.

## Veille des sources (v0.78)

`veille/source_watch.py` suit chaque source activée de `config/sources.json` (jours où elle a produit au moins un
élément, sur 60 jours) et la signale, en tête de « État des sources » et dans un message du lundi à Stef (canaux des
alertes), quand elle :
- **n'a jamais réussi** depuis le début du suivi (plus de 24 h) ;
- est **en échec** depuis 3 jours ou plus (dernier succès trop ancien, pause comprise) ;
- **répond sans jamais rien produire** depuis 3 jours (flux vide, lecture cassée) ;
- est **muette** : elle produisait, et plus rien depuis 3 jours, ou depuis 3 fois son intervalle habituel entre deux
  jours productifs si elle ne produit que certains jours ;
- attend des **identifiants** (clé gratuite à créer).
Les indicateurs structurels (FMI, Banque mondiale, BCE, PAM, HCR) sont signalés s'ils n'ont jamais été chargés ou pas
mis à jour depuis 3 fois leur période. Les alertes qui peuvent rester vides des semaines (cyclones hors saison,
tsunamis, vigilances rouges) sont dans `QUIET_OK` (dans le module, pas dans `config/sources.json` : y ajouter une clé
changerait la signature de la source et reconstruirait son historique) ; elles ne sont signalées qu'en échec.
**Conduite à tenir** (séance autonome suivante) : réparer la source (adresse, format, robots.txt) avec un test sur une
réponse simulée, ou la désactiver (`"enabled": false`) avec un motif daté dans `"_disabled"`.

## Filtres des flux officiels et de GDELT (v0.28)

Un flux officiel publie aussi ce qui n'est pas un incident. Filtres en place :

| Connecteur | Écarté | Gardé |
|---|---|---|
| `nws` (`worth_keeping`) | gel, givre, risque d'incendie (« Red Flag », « Fire Weather »), brouillard, fumée, qualité de l'air, avis de vent ou de chaleur, simples veilles (« Watch ») | avertissements (« Warning »), veilles cycloniques, de submersion, de tsunami et de vent extrême ; évacuations, dont la catégorie est lue dans le texte (feu, crue…) |
| `meteoalarm` | zones uniquement maritimes (`marine_only`), brouillard orange | vigilances orange et rouge à terre, brouillard rouge |
| `official_rss` NHC | bulletins précédents d'un même cyclone | le dernier bulletin |
| `gdelt_events` | code CAMEO 192 « occupation de territoire » (une situation, pas un fait daté : `DROP_CODES`) ; fait violent placé à moins de 30 km du centre d'une capitale alors qu'un autre pays figure parmi les acteurs (capitale citée en tête de dépêche : « RIYADH – … frappes au Yémen ») | le reste, sous les seuils habituels |

Les capitales viennent du dictionnaire GeoNames (`geo.capitals()`, code `PPLC`) ; sans ce fichier, la règle ne
s'applique pas. `FILTER_VERSION` de GDELT n'a pas été incrémenté : l'historique n'est pas reconstruit, les anciens
événements « occupation » sont écartés par le tri (`triage`, motif « situation, pas un fait daté »).

**Date d'un fait GDELT (v0.130).** Comme la presse depuis la v0.123, une fiche GDELT porte la date du **fait** et non
celle de la lecture de l'article. La colonne `SQLDATE` donne le jour du fait codé, `DATEADDED` le moment où GDELT a lu
l'article. Si le jour du fait est antérieur au premier ajout, `date` et `start` passent à midi UTC de ce jour,
`reported` garde le dernier ajout et `dating.basis` vaut `gdelt` (libellé « jour du fait codé par GDELT » dans le panneau
de détail). Un fait du jour même ne change pas. Les faits de plus de `max_event_age_days` (3 jours) restent écartés.
Effet voulu : une frappe de l'avant-veille lue aujourd'hui ne déclenche plus d'alerte de site ni d'entrée « nouveau »
dans la synthèse. `FILTER_VERSION` inchangé : les fiches déjà publiées gardent leur ancienne date.

## Flux propres des médias et sortie de Google News (v0.28)

Le connecteur `outlet_feeds` examine 40 médias du catalogue par collecte (environ 1 400 hors médias internationaux
« + », soit une journée et demie pour tout le catalogue à raison d'une collecte toutes les 30 minutes) et lit 150 flux
trouvés par collecte, en parallèle. Mémoire : `store["state"]["outlet_feeds"]` (`{domaine: {f: flux, t: date, w: motif,
k: échecs}}`) ; un média sans flux est réexaminé au bout de 30 jours (3 jours si aucun serveur n'a répondu), un flux en échec
5 fois de suite ou devenu interdit par le robots.txt est redécouvert.
Bilan dans « État des sources » (médias examinés, flux trouvés, pays couverts).

**Couper Google News** quand le bilan le permet (par exemple 80 % des pays couverts et des titres comparables sur une
semaine) : `"enabled": false` sur `gnews` et `outlets` dans `config/sources.json` (et retirer `robots_exempt`). Un média
sans flux et important pour un pays peut être remplacé ou complété par une source `rss` déclarée à la main.

## Lot 2 France (v0.31)

| Source | Connecteur | Ce qui est gardé | Licence |
|---|---|---|---|
| Vigicrues | `vigicrues` (`InfoVigiCru.geojson`, API sans clé) | tronçons en vigilance orange ou rouge (`min_level`), une fiche `flood` par tronçon au point médian du tracé, datée du premier bulletin à ce niveau | Licence Ouverte (Etalab) |
| Préfectures (v0.226) | `prefectures` (flux RSS de 100 préfectures, 14 par passage ; Paris n'a pas ce type de site) | décisions de sûreté seulement : manifestation ou rassemblement interdit, couvre-feu, évacuation, accès aux massifs fermé, route coupée, eau interdite ; levées, exercices, vigilances et travaux écartés | Licence Ouverte 2.0 (Etalab) |
| Bison Futé | `bison_fute` (flux DATEX II des DIR, réseau routier national) | situations de gravité `high`/`highest`, ou fermetures d'autoroute ou de nationale, commencées depuis moins de 48 h, hors travaux programmés ; fiche `infrastructure` | Licence Ouverte (Etalab) |

Ce sont des flux de données publiés pour la réutilisation : `robots=True` n'est pas demandé. Les vigilances Vigicrues
sont des alertes de zone, comme Meteoalarm : un titre de presse ne leur est jamais rattaché (`dedupe.WARNINGS`).
Non faits : Vigipirate (la page du SGDSN est protégée contre les robots : posture à saisir à la main), SNCF/RATP
(API à clé), calendrier des grèves (pas de source ouverte structurée ; la presse le couvre), vigilances Météo-France
(déjà présentes via Meteoalarm, qui reprend le service national).

## Espace aérien des zones de conflit : EASA (v0.36, 3 décembre)

| Source | Connecteur | Ce qui est retenu | Licence |
|---|---|---|---|
| EASA, bulletins d'information sur les zones de conflit (CZIB) | `official_rss` (`easa_czib`, `czibs/feed.xml`) | bulletins de moins de 14 jours, hors retraits ; une fiche `infrastructure` au centre du pays cité dans le titre (« Airspace of Iran ») ; gravité 3 si le bulletin dit « should not operate » ou « all altitudes », 2 sinon ; lettre « A » | « Reproduction is authorised, provided the source is acknowledged » ([conditions](https://www.easa.europa.eu/en/copyright-disclaimer)) |

Famille : transport aérien (axe A, priorité 1 du plan). Un CZIB est un **avis**, pas un incident : il est exclu de la
vérification des prévisions (`foresight_verif.WARNINGS`), comme les vigilances. Il servira de signal à une future
chaîne « espace aérien de conflit » et de contexte aux chaînes `ESCALADE_VIOLENCE` et `AEROPORT_MONDE`. Flux lu avec
`robots=True`. Titres sans pays reconnu (« Airspace of the Middle East and Persian Gulf ») : ignorés.

## Coupures d'internet : IODA (v0.36)

| Source | Connecteur | Ce qui est retenu | Licence |
|---|---|---|---|
| IODA (Internet Intelligence Lab, Georgia Tech) | `ioda` (`/v2/outages/events`, pays, 3 derniers jours) | coupures nationales d'au moins 30 min et de score ≥ 1 000 ; une fiche `infrastructure` au centre du pays (gravité 3 si ≥ 6 h ou score ≥ 100 000) ; lettre « A » (mesure) | données publiques de recherche, attribution |

Les coupures alimentent aussi le Foresight : variable `coupure_internet_7j` des chaînes `INSTABILITE_POLITIQUE` (5e
signal) et `TROUBLES_ELECTORAUX` (contexte tendu).

## Coupures d'internet et leur cause : Cloudflare Radar (v0.41, séance autonome du 3 décembre)

| Source | Connecteur | Ce qui est retenu | Licence |
|---|---|---|---|
| Cloudflare Radar, « Outage Center » | `cloudflare_radar` (`/client/v4/radar/annotations/outages?dateRange=7d`, jeton gratuit `CLOUDFLARE_API_TOKEN`) | coupures nationales et régionales, et pannes d'un seul opérateur quand la cause relève de la sûreté (coupure ordonnée, action militaire, panne électrique, câble, cyberattaque) ; une fiche par pays touché, au centre du pays ; gravité 3 si nationale, ordonnée ou militaire ; catégorie `cyber` pour une cyberattaque ; étiquette de cause (`government-directed`, `power`, `cable-cut`, `weather`, `military`…) ; écartés : maintenance, pannes de plateforme, anomalies non confirmées ; lettre « A » (mesure) | CC BY-NC 4.0 (données de l'API), attribution « Cloudflare Radar », **usage non commercial** |

Jeton : compte Cloudflare gratuit → https://dash.cloudflare.com/profile/api-tokens → « Create Token » → « Create
Custom Token » → permission « Account · Radar · Read » ; secret GitHub `CLOUDFLARE_API_TOKEN` (déjà prévu dans
`tools/github-actions-collecte.yml`). Sans jeton, la source est ignorée proprement (`AuthMissing`).

**Recoupement** (`corroborate.outage_check`) : IODA et Cloudflare mesurent la connectivité par des moyens indépendants
(BGP, sondage et télescope pour IODA ; trafic reçu par Cloudflare). Deux mesures d'un même pays à moins de 12 h d'écart
sont une seule coupure (fiche IODA, cause Cloudflare en étiquette et dans le résumé, `confirmed_by`) ; les titres de
presse qui parlent d'une coupure d'internet (`OUTAGE_WORDS`, 15 langues dont arabe, persan, russe, hindi, ourdou,
bengali, swahili, turc, indonésien) dans le même pays, de 6 h avant à 72 h après, y sont rattachés.

**Foresight** : la variable `coupure_internet_7j` des chaînes `INSTABILITE_POLITIQUE` et `TROUBLES_ELECTORAUX` compte
désormais les jours avec coupure (IODA ou Cloudflare), sans les coupures dont la cause connue n'est pas politique
(panne électrique, intempérie, séisme, incendie, câble, problème technique). Vérification : les fiches de coupure
sont placées au centre du pays et ne confirment aucune chaîne à rayon (pas de raisonnement circulaire avec le signal) ;
elles comptent dans la couverture d'un pays (une prévision n'y est plus « non vérifiable » faute de sources) et
serviront de bloc `verification` à la future chaîne « infrastructures » (axe A, priorité 2 : panne électrique,
câble sectionné).

## Espaces aériens et routes maritimes : EASA et MARAD (v0.39)

| Source | Connecteur | Ce qui est retenu | Licence |
|---|---|---|---|
| EASA – bulletins d'information sur les zones de conflit (CZIB) | `easa_czib` (`/czibs/export-json` + `/czibs/feed.xml`, sans « ? » : robots.txt de l'EASA) | bulletins au statut « Active » ; pays d'après `country` (alias dans `config/transport_zones.json` pour le golfe Persique, la Russie, les provinces) ; numéro et lien d'après le flux RSS ; repli sur le tableau « Active » de la page si l'export ne répond pas en JSON | contenu public, attribution (© EASA) |
| FAA – interdictions (SFAR, NOTAM KICZ) et avis de vol (v0.43) | `faa_restrictions` (page `/air_traffic/publications/us_restrictions`, une section `<h2>` par pays) | pays ayant un document « SFAR » / « Prohibit… » (interdiction) ou « Advisory » (avis) ; entrées domestiques et procédurales écartées ; date de la page à la première lecture, puis nouvelle date seulement si la liste de documents du pays change ; section `air_faa` | domaine public |
| DGAC – restrictions de survol pour les avions français (v0.231) | `dgac_survol` (SVG de la « carte interactive » liée depuis la page `restrictions-survol` du ministère) | une fiche par pays (NOTAM ou AIC) ; Angor en tire une règle (`eviter`, `partiel`, `zone`, `altitude`, `vigilance`, `ferme_fr`) et sa propre phrase ; NOTAM échus écartés ; SVG relu si son nom change ou après 12 h ; section `air_dgac` | contenu public de l'État |
| QNA – alertes officielles du Golfe (v0.231) | `alertes_officielles` (RSS `/en/Pages/RSS-Feeds/Qatar` et `/General`) | menace relevée ou levée, défense aérienne, lieu touché, espace aérien fermé ou rouvert ; condamnations, appels, visites jetés ; pays d'après la ville de la dépêche ; état du moment dans `state.alertes_locales` | titre + lien, extrait court |
| Israël – Front intérieur (v0.233) | `alertes_officielles` (réglage `canal`, aperçu public `t.me/s/PikudHaOref_all`) | tirs, intrusions et fins d'alerte, secteurs et heure ; gardés en attente, publiés seulement si une autre source rapporte une attaque en Israël à moins de deux heures | canal public, lien seulement |
| MARAD – avis MSCI (U.S. Maritime Administration) – **désactivée le 05/12/2026** (robots.txt refusé au robot, 403) | `marad_msci` (tableau « Active Advisories » de `/msci-advisories`, robots.txt respecté) | avis en vigueur dont le titre nomme une zone de `maritime_regions` → pays riverains ; avis « Global » / « Worldwide » écartés | domaine public |
| ReCAAP ISC (piraterie en Asie, v0.40) | `recaap_alerts` (liens PDF de la page `/alerts`) | alertes datées de moins de `active_days` (90) jours dont le titre nomme une zone (détroits de Malacca et de Singapour, mers de Sulu et de Célèbes) ; section `sea_recaap` | contenu public, attribution |

Ces connecteurs ne créent pas d'incident sur la carte : ils tiennent la liste des avis en vigueur
(`store["state"]["transport"]`, `veille/transport.py`), signalent dans le Fil un avis nouveau ou révisé (gravité 2) et
ajoutent `transport` aux pays concernés dans `countries` (section « Transport » de la fiche pays). Le niveau de risque
du pays n'est pas modifié : un avis aérien ou maritime ne dit rien de la situation à terre. Le Foresight en tire
`czib_actif` et `avis_maritime` (0 / 1) pour la chaîne `TRANSPORT_MENACE` (avis en vigueur et violences à moins de
100 km sur 7 jours), vérifiée par les incidents qui touchent le transport (aéroport, vols, navire, port, détroit…)
à moins de 300 km.

## Santé hors d'Europe : OPS / PAHO et Africa CDC (v0.40)

| Source | Connecteur | Ce qui est retenu | Licence |
|---|---|---|---|
| OPS / PAHO – alertes et mises à jour épidémiologiques | `paho_alerts` (liste de `/en/epidemiological-alerts-and-updates`, robots.txt respecté) | documents de moins de 30 jours ; un incident `health` par pays nommé dans le titre (gravité 3 pour « Alert », 2 pour « Update ») ; une alerte pour toute la région va dans le Fil | contenu public, attribution |
| Africa CDC – actualités | `official_rss` (`/feed/`) avec `keep` (maladies), `drop` (levées de restrictions, conférences) et `country_anywhere` | titres d'épidémie qui nomment un pays, placés au centre du pays | contenu public, attribution |

Ces incidents alimentent la chaîne santé `EPIDEMIE_DEPLACEMENTS` (`epidemie_pays_7j`, `epidemie_anomalie`), à côté de
l'OMS, de l'ECDC et de la presse. `country_anywhere` (nouvelle option d'`official_rss`) retient le nom complet le plus
long cité dans le titre (« Democratic Republic of the Congo » avant « Congo »).

## Santé, monde : CDC de Taïwan (v0.51, séance autonome du 08/12)

| Source | Connecteur | Ce qui est retenu | Licence |
|---|---|---|---|
| CDC de Taïwan – « International Epidemic Information » (jeu data.gov.tw n° 10568) | `tw_cdc`, `mode: "epidemic"` (`https://od.cdc.gov.tw/cdc/TCDCIntlEpidAll.csv`, CSV mis à jour chaque jour, sans clé) | messages de veille internationale de moins de 14 jours ; un incident `health` au centre de chaque pays cité (codes ISO à 2 ou 3 lettres, sinon nom anglais), titre recomposé en anglais (« Cholera – Ethiopia (Taiwan CDC epidemic information) »), titre chinois d'origine dans le résumé ; gravité 3 pour les fièvres hémorragiques, la peste, le MERS, la grippe aviaire, le choléra, la polio et l'anthrax, 1 pour la grippe saisonnière, la COVID-19 et les gastro-entérites, 2 sinon ; message sans pays → Fil | Open Government Data License v1.0 (Taïwan), compatible CC BY 4.0, usage commercial permis ; attribution « Taiwan Centers for Disease Control » |
| CDC de Taïwan – « International Travel Health Advisory Level Table » (jeu n° 10567) | `tw_cdc`, `mode: "travel"` (`https://od.cdc.gov.tw/cdc/TCDCTravelAlert.csv`) | dernier avis par maladie, pays et zone, émis ou levé depuis moins de 14 jours : niveau 1 Watch, 2 Alert, 3 Warning (« éviter les voyages non essentiels »), « 解除 » (levée) ; **Fil seulement**, pays du jeu, gravité 1 à 3 | idem |

Pourquoi cette source : c'est la seule veille épidémique **mondiale** d'une autorité sanitaire publiée en données
ouvertes structurées (pays codés ISO, dates, maladie), environ 2 à 3 messages par jour depuis 2024 (2 450 lignes de janvier 2024 à août 2026), y compris pour
l'Asie (Chine, Asie du Sud-Est, Japon, Corée), que l'OMS ne couvre que par ses DON (quelques-uns par mois), l'OPS et
Africa CDC laissant l'Asie de côté. Le jeu « avis aux voyageurs » remplace en partie les avis du CDC américain
(désactivés le 02/12/2026, robots.txt). Fichiers publiés pour la réutilisation : `robots=True` n'est pas demandé.
Lecture tolérante : BOM, ordre des colonnes `ISO3166` / `ISO3166_2` variable selon le fichier (l'un porte le code à
2 lettres, l'autre à 3), subdivisions (`CD-KS`) ramenées au pays, caractères « radicaux Kangxi » normalisés (NFKC),
lignes de l'ancien nom de la COVID-19 (`嚴重特殊傳染性肺炎`) ignorées. Heure de Taipei (UTC+8) convertie en UTC.

Familles servies : **santé**. Les incidents alimentent `epidemie_pays_7j` / `epidemie_anomalie` de la chaîne
`EPIDEMIE_DEPLACEMENTS` et peuvent la confirmer (bloc `verification` : catégorie `health`, échelle du pays), comme
l'OMS, l'OPS et Africa CDC ; les avis aux voyageurs, restés dans le Fil, ne le peuvent pas. Cotation : « Taiwan CDC »,
« PAHO » et « Africa CDC » rejoignent `quality.OFFICIAL` (lettre A, autorités sanitaires, comme l'OMS et l'ECDC ;
l'OPS et Africa CDC ne figuraient pas dans cette liste).

**Recoupement des fiches santé** (`dedupe.diseases`, v0.51) : deux fiches `health` de sources différentes ne sont
plus fusionnées que si elles nomment la même maladie (lexique de 30 maladies en anglais, français, espagnol,
portugais et chinois). Avant, 300 km × 3 (précision pays) et 10 jours suffisaient : « choléra au Soudan » (OMS) et
« dengue au Soudan » (presse) devenaient une seule fiche, ce qui effaçait une épidémie et faisait passer deux sources
pour une confirmation. Une fiche sans maladie reconnue garde l'ancien comportement.
v0.140 : 28 maladies, noms ajoutés en arabe, russe, chinois simplifié, japonais, hindi, allemand, indonésien et turc
(« Вспышка холеры », « الكوليرا », « 霍乱 », « Masern », « demam berdarah »…). Correction : « méning » seul reconnaissait
l'indonésien « meningkat » (« augmente »), si bien que « Demam berdarah meningkat » (la dengue augmente) était lu comme
dengue ET méningite ; seuls méningite, meningitis, méningocoque et « menenjit » comptent désormais. Mots écartés exprès
(faux sens) : « Pest » (allemand), « raiva » (portugais), « тиф » seul (typhus), « рифт » ou « крымск » seuls.
**À vérifier sur le PC** : `python collecte.py --only tw_cdc_epidemic` puis `--only tw_cdc_travel`.

## Santé, presse spécialisée : CIDRAP (v0.62)

Le CIDRAP (Center for Infectious Disease Research and Policy, université du Minnesota) publie une actualité épidémique
mondiale rédigée par des journalistes spécialisés à partir des ministères de la santé, de l'OMS et d'Africa CDC
(page des flux : https://www.cidrap.umn.edu/rss-feeds, 106 flux thématiques publics et gratuits, vérifiés le 10/12/2026).
Quatre flux sont repris par le connecteur générique `rss` (`"filter": "security"` : tri de la presse, catégorie santé,
lieu reconnu dans le titre), robots.txt respecté :

| Identifiant | Flux | Familles | Licence |
|---|---|---|---|
| `cidrap_vhf` | `cidrap.umn.edu/news/102/rss` (fièvres hémorragiques : Ebola, Marburg, Lassa, Crimée-Congo) | santé | © Regents of the University of Minnesota : titre, lien et chapeau cités avec attribution (usage loyal), cotation B |
| `cidrap_cholera` | `/news/58/rss` (choléra) | santé | idem |
| `cidrap_dengue` | `/news/61/rss` (dengue) | santé | idem |
| `cidrap_mpox` | `/news/230556/rss` (mpox) | santé | idem |

Nouvelle option du connecteur `rss` : `"drop"` (expression régulière) écarte un titre avant tout tri ; pour le CIDRAP,
les articles de recherche, d'essai, de vaccin, de politique, les podcasts et les fins d'épidémie (« declared over »),
qui ne sont pas des incidents. Ces incidents alimentent la chaîne `EPIDEMIE_DEPLACEMENTS` et servent à la confirmer ou à
l'infirmer (bloc `verification` : catégorie `health` ou mots en 20 langues). Cotation B comme la presse de référence :
le CIDRAP relaie des autorités sanitaires mais reste un média. Les autres flux (grippe aviaire : surtout des
épizooties ; rougeole : surtout les États-Unis) ne sont pas repris. **À vérifier sur le PC** :
`python collecte.py --only cidrap_vhf` (de même pour les trois autres).

## Santé, Afrique : canal Telegram officiel du NCDC (Nigeria) (v0.63, séance autonome du 14/12)

Le Nigeria Centre for Disease Control (agence fédérale de santé publique) publie sur son canal Telegram public
`t.me/ncdcgov` (≈ 54 000 abonnés, vérifié le 14/12/2026 : bulletins des semaines épidémiologiques 2026) ses points de
situation hebdomadaires (fièvre de Lassa, choléra, mpox, diphtérie, méningite) avec le lien du rapport PDF. Son site ne
publie ni flux RSS ni API ; le canal est la seule source lisible par machine.

| Élément | Valeur |
|---|---|
| Connecteur | `telegram` (aperçu public `t.me/s/ncdcgov`, sans compte ni clé, robots.txt respecté) |
| Pays, langue | NG, anglais |
| Conditions | page publique de Telegram ; contenu © NCDC : on garde le début du message (180 caractères) et le lien, jamais le message entier ni les pièces jointes |
| Cotation | A (autorité sanitaire nationale, comme OMS et OPS) : le canal n'est pas traité comme « réseaux sociaux » |
| Familles | santé (épidémies) |
| Vérification des chaînes | preuves de `EPIDEMIE_DEPLACEMENTS` au Nigeria (catégorie `health`, échelle du pays) ; signal `epidemie_pays_7j` |

Nouvelles options **par canal** du connecteur `telegram` : `keep` (expression régulière : seul un message qui la
contient est gardé) et `drop` (un message qui la contient est écarté avant tout tri). Le NCDC mêle bulletins et
prévention (« Symptoms of cholera include… », « Ebola: know the facts », formulaire de santé des voyageurs,
antibiotiques) : sans filtre, la prévention serait classée « santé » et deviendrait un faux incident au Nigeria.
`keep` exige un bulletin (« recorded / confirmed / suspected … cases / deaths », « situation update », « sitrep »,
« outbreak », « epidemiological week »). **À vérifier sur le PC** : `python collecte.py --only telegram`, puis dans le
Fil, filtre Nigeria : 0 à 3 messages « Telegram · NCDC Nigeria » par semaine, uniquement des bulletins.

## Couverture pilotée : Thaïlande, Malaisie, Viêt Nam (v0.222, séance autonome du 01/01/2027, 2 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance. Honduras, Territoires palestiniens,
Centrafrique, Yémen et Érythrée restent reportés (aucune adresse de flux vérifiable) ; pays suivants de la liste notée le 31/12
(12 h 36), vérifiés par le décompte des flux directs de `config/sources.json` (aucun flux direct pour les trois). Trois pays
d'Asie du Sud-Est où travaillent beaucoup de clients : **Thaïlande** (insurrection du Sud, Pattani, Yala et Narathiwat ; heurts
à la frontière cambodgienne ; manifestations de Bangkok ; crues de la mousson), **Malaisie** (inondations de la mousson du
Nord-Est, glissements de terrain de Bornéo, enlèvements contre rançon au large de l'est de Sabah, brume des feux de forêt) et
**Viêt Nam** (typhons, crues soudaines et glissements de terrain du Nord et du Centre, coupures d'électricité, grippe aviaire).
12 flux ajoutés au connecteur générique `rss` (robots.txt toujours respecté, `filter: security`, `max_items: 40`, le pays cité
dans le titre l'emporte). Aucun n'a pu être ouvert depuis la séance (accès web restreint) ; Khaosod English et BERNAMA ont été
vus en service chez Feeder le 01/01/2027.

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `bangkokpost_th` | TH | `www.bangkokpost.com/rss/data/thailand.xml` | B | adresse répertoriée par Feedspot (famille « rss/data » de l'éditeur) |
| `khaosod_th` | TH | `www.khaosodenglish.com/feed/` | B | vu en service chez Feeder (01/01/2027) |
| `pattayanews_th` | TH | `thepattayanews.com/feed/` | C | adresse WordPress (flux de rubrique répertorié par Feedspot) |
| `bernama_my` | MY | `www.bernama.com/en/rssfeed.php` | B | vu en service chez Feeder (01/01/2027) |
| `fmt_my` | MY | `www.freemalaysiatoday.com/feed` | B | adresse répertoriée par Feedspot |
| `malaymail_my` | MY | `www.malaymail.com/feed/rss/malaysia` | B | adresse répertoriée par Feedspot, vue par la recherche web |
| `borneopost_my` | MY | `www.theborneopost.com/feed/` | C | adresse répertoriée par Feedspot |
| `utusan_my` | MY | `www.utusan.com.my/feed/` (malais) | C | adresse répertoriée par Feedspot |
| `vnexpress_en_vn` | VN | `e.vnexpress.net/rss/news.rss` | B | page « RSS » de l'éditeur, vue sur un miroir du site |
| `vnexpress_vn` | VN | `vnexpress.net/rss/thoi-su.rss` (vietnamien) | B | adresse répertoriée par Feedspot |
| `tuoitrenews_vn` | VN | `news.tuoitre.vn/home.rss` | C | adresse répertoriée par Feedspot (domaine changé : à vérifier) |
| `vietnamnews_vn` | VN | `vietnamnews.vn/rss/society.rss` | C | adresse répertoriée par Feedspot |

Cotations : B pour les grands titres nationaux (Bangkok Post, Khaosod, Free Malaysia Today, Malay Mail), pour l'agence BERNAMA
(communication gouvernementale à recouper) et pour VnExpress (premier site du Viêt Nam ; presse sous contrôle de l'État : rien
sur la politique intérieure sensible, mais catastrophes et accidents bien suivis) ; C pour les autres (sites régionaux, presse
d'État, Utusan proche du pouvoir). **Conditions de BERNAMA** (bernama.com, page « Hakcipta ») : toute reproduction demande
l'accord exprès de l'agence ; on ne reprend que titre, chapeau et lien, comme pour toute la presse (« à demander » au registre).
Écartés ou reportés : The Star, New Straits Times (déjà candidat Telegram), The Sun, The Malaysian Reserve (« Generate RSS » chez
Feedspot : pas de flux public), Malaysiakini (articles payants), Harian Metro (tabloïd), Thairath, Khaosod et Sanook en thaï
(pas de flux public trouvé), Tuổi Trẻ et Thanh Niên en vietnamien (reportés : un seul flux vietnamien pour commencer, VnExpress).
Licence : titre, lien et chapeau du flux public, cités avec attribution, jamais le texte des articles.
Familles : conflit armé et attaques (insurrection du Sud thaïlandais, frontière cambodgienne, enlèvements de Sabah), troubles
(manifestations), inondations, typhons, glissements de terrain, épidémies (dengue, grippe aviaire), infrastructures (coupures) ;
preuves pour les blocs `verification` des chaînes mondiales à mots (violence armée, troubles, inondations, cyclones, épidémies,
coupures d'électricité) dans ces trois pays.
**Tri de la presse** : voir CHANGELOG v0.222. Restent hors carte, à décider : les incendies meurtriers d'immeubles et de bars
(« Pub fire kills 13 in Chonburi », « Cháy nhà trọ … 4 người tử vong » : aucune famille « incendie urbain ») et les naufrages
(« bot karam », « boat capsizes » : aucune famille « accident maritime »). Sur les 3 203 chaînes de titres des jeux de test,
aucune ne change. Test : `tests/test_couverture_thailande_malaisie_vietnam_v0222.py`. **À vérifier sur le PC** :
`python collecte.py --only rss`, puis « État des sources » (les 12 identifiants ci-dessus, surtout `tuoitrenews_vn`,
`vnexpress_en_vn` et `pattayanews_th`) et le Fil filtré sur la Thaïlande, la Malaisie et le Viêt Nam.

## Couverture pilotée : Arabie saoudite, Papouasie-Nouvelle-Guinée, Sierra Leone (v0.223, séance autonome du 01/01/2027, 12 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance. Honduras, Territoires palestiniens,
Centrafrique, Yémen et Érythrée restent reportés (aucune adresse de flux vérifiable) ; pays suivants de la liste notée le 01/01
(2 h 36), vérifiés par le décompte des flux directs de `config/sources.json` : **Arabie saoudite** (aucun flux actif : Arab News
désactivé depuis le 30/09, 403 aux serveurs GitHub ; missiles et drones houthis sur Jazan, Najran et Khamis Mushait, crues
soudaines de Djeddah et de La Mecque, MERS-CoV, hajj), **Papouasie-Nouvelle-Guinée** (aucun flux ; combats tribaux des
Hautes-Terres, glissements de terrain, séismes et volcans, émeutes de Port Moresby) et **Sierra Leone** (aucun flux ; coulées de
boue de Freetown, fièvre de Lassa, mpox, troubles politiques). 11 flux ajoutés au connecteur générique `rss` (robots.txt toujours
respecté, `filter: security`, `max_items: 40`, le pays cité dans le titre l'emporte).

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `saudigazette_sa` | SA | `saudigazette.com.sa/rssFeed/74` | B | adresse répertoriée par Feedspot |
| `okaz_sa` | SA | `www.okaz.com.sa/rssFeed/190` (arabe) | B | adresse répertoriée par Feedspot ; flux général `rssFeed/0` vu en service chez Feeder (01/01/2027) |
| `alyaum_sa` | SA | `www.alyaum.com/rssFeed/1` (arabe) | B | adresse répertoriée par Feedspot |
| `almadina_sa` | SA | `www.al-madina.com/rssFeed/193` (arabe) | B | adresse répertoriée par Feedspot |
| `postcourier_pg` | PG | `www.postcourier.com.pg/feed/` | B | flux déclaré par le site, relevé par Metawatch (IPTC) |
| `emtv_pg` | PG | `emtv.com.pg/feed/` | B | adresse WordPress (lien d'abonnement chez Feedspot) |
| `apr_pg` | PG | `asiapacificreport.nz/category/pacific-report/papua-new-guinea/feed/` | C | lu (copie du 31/12/2026, dernier article du 22/12) |
| `sltelegraph_sl` | SL | `www.thesierraleonetelegraph.com/feed/` | C | adresse répertoriée par Feedspot |
| `concordtimes_sl` | SL | `slconcordtimes.com/feed/` | B | adresse WordPress (lien d'abonnement chez Feedspot) |
| `calabash_sl` | SL | `thecalabashnewspaper.com/feed/` | C | adresse répertoriée par Feedspot |
| `allafrica_sl` | SL | `allafrica.com/tools/headlines/rdf/sierraleone/headlines.rdf` (RDF) | C | modèle d'adresse documenté par allAfrica |

Cotations : B pour les grands quotidiens (Saudi Gazette, Okaz, Al Yaum, Al Madina, Post-Courier, Concord Times) et la rédaction
de la télévision nationale EMTV ; la presse saoudienne est sous contrôle de l'État (les faits de sûreté y sont rapportés d'après
les communiqués officiels, à recouper pour les attaques houthies) ; C pour les relais (Asia Pacific Report, allAfrica) et les
titres d'opinion ou partisans (The Sierra Leone Telegraph, The Calabash Newspaper). Écartés ou reportés : The National (PNG),
Al-Riyadh, Umm Al-Qura (« Generate RSS » chez Feedspot : pas de flux public), PNG Today (blog agrégateur), Business Advantage PNG
(économie), Swit Salone (divertissement), Awoko et Sierra Leone News Agency (pas de flux trouvé). Licence : titre, lien et chapeau
du flux public, cités avec attribution, jamais le texte des articles ; allAfrica exige crédit et lien (entrée de
`config/legal.json` déjà demandée à Stef pour les autres pays).
Familles : conflit armé (combats tribaux, missiles et drones interceptés), troubles, inondations et crues soudaines, glissements
de terrain, séismes, épidémies (fièvre de Lassa, mpox, choléra, MERS-CoV), infrastructures (coupures) ; preuves pour les blocs
`verification` des chaînes mondiales à mots (violence armée, troubles, inondations, épidémies, coupures d'électricité) dans ces
trois pays.
**Tri de la presse** : voir CHANGELOG v0.223. Sur les 7 133 titres distincts des jeux de test (chaînes des tests, `gold_tri.csv`,
`controle_tri.csv`), 4 changent, tous dans le bon sens : « MERS case in Saudi Arabia » devient une fiche santé et trois
interceptions de missiles en arabe passent de « troubles » à « conflit armé » (catégorie attendue par le jeu de référence).
Test : `tests/test_couverture_arabie_png_sierra_leone_v0223.py`. **À vérifier sur le PC** : `python collecte.py --only rss`,
puis « État des sources » (les 11 identifiants ci-dessus, surtout les 4 flux saoudiens, exposés au même refus qu'Arab News ;
repli pour Okaz : `https://www.okaz.com.sa/rssFeed/0`) et le Fil filtré sur l'Arabie saoudite, la Papouasie-Nouvelle-Guinée et
la Sierra Leone.

## Couverture pilotée : Afrique du Sud, Brésil, Angola (v0.221, séance autonome du 31/12, 12 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance. Pays pris dans la liste notée par la
séance du 31/12 (2 h 36) (Angola, Brésil), complétée par l'**Afrique du Sud**, vérifiés par le décompte des flux directs de
`config/sources.json` (aucun flux direct actif : News24 est désactivé depuis le 27/09). Trois pays à forte criminalité violente
où travaillent beaucoup de clients : **Afrique du Sud** (fusillades de tavernes, violences des taxis et des gangs du Cap,
attaques de fourgons blindés, violences xénophobes, délestages d'Eskom), **Brésil** (opérations policières meurtrières,
chacinas, factions PCC et Comando Vermelho, frontière du Paraguay, pluies et glissements de terrain, feux du Pantanal) et
**Angola** (manifestations contre la vie chère, séparatistes du FLEC à Cabinda, criminalité de Luanda, choléra). 11 flux
ajoutés au connecteur générique `rss` (robots.txt toujours respecté, `filter: security`, `max_items: 40`, le pays cité dans le
titre l'emporte). Aucun n'a pu être ouvert depuis la séance (accès web restreint) ; Agência Brasil a été vu en service chez
Feeder le 27/12.

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `timeslive_za` | ZA | `www.timeslive.co.za/arc/outboundfeeds/rss/category/news/` | B | adresse publiée par l'éditeur (page « RSS feeds ») |
| `dailymaverick_za` | ZA | `www.dailymaverick.co.za/dmrss/` | B | adresse répertoriée par Feedspot |
| `mailguardian_za` | ZA | `mg.co.za/feed/` | B | adresse répertoriée par Feedspot |
| `citizen_za` | ZA | `www.citizen.co.za/feed/` | C | adresse répertoriée par Feedspot |
| `agenciabrasil_br` | BR | `agenciabrasil.ebc.com.br/feed/ultimasnoticias/feed.xml` (portugais) | B | vu en service chez Feeder (27/12) |
| `poder360_br` | BR | `www.poder360.com.br/feed/` (portugais) | C | adresse répertoriée par Feedspot |
| `campograndenews_br` | BR | `www.campograndenews.com.br/rss/rss.xml` (portugais) | C | adresse répertoriée par Feedspot |
| `opais_ao` | AO | `www.opais.ao/feed/` (portugais) | C | adresse répertoriée par Feedspot (site aussi sous `opais.co.ao`) |
| `correiokianda_ao` | AO | `correiokianda.info/feed/` (portugais) | C | adresse répertoriée par Feedspot |
| `folha8_ao` | AO | `jornalf8.net/feed/` (portugais) | C | adresse répertoriée par Feedspot |
| `allafrica_ao` | AO | `allafrica.com/tools/headlines/rdf/angola/headlines.rdf` (RDF, anglais) | C | modèle d'adresse documenté par allAfrica |

Cotations : B pour TimesLIVE, Daily Maverick et Mail & Guardian (grands titres sud-africains, rédactions d'enquête) et pour
Agência Brasil (agence publique de l'EBC) ; C pour les autres (sites généralistes ou régionaux ; Folha 8 a un ton engagé contre
le pouvoir, la presse angolaise proche du gouvernement doit aussi être recoupée ; allAfrica est un relais : le recoupement doit
compter l'éditeur d'origine). **Conditions d'Agência Brasil** (gov.br, « Acessar notícias em tempo real gratuitamente ») :
reprise gratuite avec crédit « Agência Brasil », sauf les textes d'agences partenaires marqués « proibida a reprodução » ; on
ne reprend que titre, chapeau et lien. **Conditions d'allAfrica** : flux gratuits, crédit et lien exigés (voir la section v0.218).
Écartés ou reportés : News24 (déjà présent, désactivé : 403), MercoPress Brésil (doublon du flux MercoPress général), g1, Folha
de S.Paulo, Estadão, Novo Jornal, Expansão, eNCA (pas de flux public : Feeder ou Feedspot les fabriquent à partir de la page),
SowetanLIVE (adresse ancienne, hors du système Arc de l'éditeur), Club-K (adresse de composant Joomla incertaine).
Licence : titre, lien et chapeau du flux public, cités avec attribution, jamais le texte des articles.
Familles : attaques et criminalité violente (fusillades, chacinas, fourgons blindés, factions), conflit armé (FLEC à Cabinda),
troubles (manifestations, violences xénophobes), inondations, glissements de terrain, feux de forêt, épidémies (dengue,
choléra), infrastructures (délestages) ; preuves pour les blocs `verification` des chaînes mondiales à mots (violence armée,
troubles, inondations, épidémies, coupures d'électricité) dans ces trois pays.
**Tri de la presse** : voir CHANGELOG v0.221. Reste à décider : les vagues d'incendies de bus sans victime par les factions
(« Facção criminosa incendeia ônibus em Natal », comme « Extorsionadores queman bus » en espagnol, reste hors carte) et les
explosions d'un dépôt d'armes en portugais (« Explosão em paiol mata três » reste hors carte alors que l'anglais passe).
Sur les 1 864 titres distincts des jeux de test, aucun ne change. Test :
`tests/test_couverture_afrique_du_sud_bresil_angola_v0221.py`. **À vérifier sur le PC** : `python collecte.py --only rss`, puis
« État des sources » (les 11 identifiants ci-dessus, surtout `opais_ao`, `campograndenews_br` et `allafrica_ao`) et le Fil filtré
sur l'Afrique du Sud, le Brésil et l'Angola.

## Couverture pilotée : Burundi, Rwanda, Madagascar (v0.220, séance autonome du 31/12, 2 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance (adresse angor.fr non ouverte). Pays pris
en tête de la liste notée par la séance du 30/12 (12 h 36), vérifiés par le décompte des flux directs de `config/sources.json`
(aucun flux direct pour les trois) : le **Burundi** (violences politiques des Imbonerakure, rebelles de RED-Tabara depuis le
Sud-Kivu, attaques à la grenade, choléra), le **Rwanda** (frontière de la RDC, pluies meurtrières et glissements de terrain,
Marburg) et **Madagascar** (attaques des dahalo, voleurs de zébus, cyclones, peste, feux de brousse). 11 flux ajoutés au
connecteur générique `rss` (robots.txt toujours respecté, `filter: security`, `max_items: 40`, le pays cité dans le titre
l'emporte). Aucun n'a pu être ouvert depuis la séance (accès web restreint).

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `iwacu_bi` | BI | `www.iwacu-burundi.org/englishnews/feed/` (anglais) | B | adresse répertoriée par Feedspot |
| `isanganiro_bi` | BI | `isanganiro.org/feed/` (français) | C | adresse répertoriée par Feedspot |
| `allafrica_bi` | BI | `fr.allafrica.com/tools/headlines/rdf/burundi/headlines.rdf` (RDF) | C | modèle d'adresse documenté par allAfrica |
| `taarifa_rw` | RW | `taarifa.rw/feed/` (anglais) | C | adresse répertoriée par Feedspot |
| `rwandatoday_rw` | RW | `rwandatoday.africa/service/rss/rwanda/2464348/feed.rss` (anglais) | C | adresse répertoriée par Feedspot |
| `allafrica_rw` | RW | `allafrica.com/tools/headlines/rdf/rwanda/headlines.rdf` (RDF) | C | modèle d'adresse documenté par allAfrica |
| `lexpress_mg` | MG | `www.lexpress.mg/feeds/posts/default` (Atom, Blogger) | B | adresse répertoriée par Feedspot |
| `midimadagasikara_mg` | MG | `midi-madagasikara.mg/feed/` (français) | C | adresse répertoriée par Feedspot |
| `newsmada_mg` | MG | `newsmada.com/feed/` (français) | C | adresse répertoriée par Feedspot |
| `madagascartribune_mg` | MG | `www.madagascar-tribune.com/spip.php?page=backend` (SPIP) | C | adresse répertoriée par Feedspot |
| `allafrica_mg` | MG | `fr.allafrica.com/tools/headlines/rdf/madagascar/headlines.rdf` (RDF) | C | modèle d'adresse documenté par allAfrica |

Cotations : B pour Iwacu (groupe de presse indépendant de Bujumbura, bloqué au Burundi et rendu accessible par RSF) et pour
L'Express de Madagascar (grand quotidien d'Antananarivo) ; C pour les autres (sites généralistes ; la presse rwandaise est proche
des autorités et doit être recoupée ; allAfrica est un relais : le recoupement doit compter l'éditeur d'origine). **Conditions
d'allAfrica** : flux gratuits, crédit à allAfrica et lien exigés (voir la section v0.218). Écartés ou reportés : Burundi Forum
(agrégateur), Yaga Burundi (blog collectif), Arib.info, RPA, The New Times, Kigali Today et Umuryango (« Generate RSS » chez
Feedspot : pas de flux public), The Rwandan (site d'opinion), Imvaho Nshya (kinyarwanda, langue non lue par le tri), Madagate
(analyse politique), no comment (magazine culturel).
Licence : titre, lien et chapeau du flux public, cités avec attribution, jamais le texte des articles.
Familles : attaques (dahalo, Imbonerakure, grenades), conflit armé (RED-Tabara, M23, FDLR), épidémies (choléra, mpox, peste,
Marburg), inondations, glissements de terrain, cyclones, feux de brousse ; preuves pour les blocs `verification` des chaînes
mondiales à mots (violence armée, épidémies, inondations, cyclones) dans ces trois pays.
**Tri de la presse** : « dahalo » et « Imbonerakure » en attaque (l'acte, tuer ou attaquer, est vérifié par `acte.py` ; un procès
ou un rassemblement reste hors carte, un seul mort reste un fait divers) ; « heavy rains kill(ed) », « torrential rain(s) » en
inondation (« Heavy rains kill 14 » passait à travers ; « heavy rain expected » reste une prévision) ; « feux de brousse » en feu
de forêt. Sur les 2 224 titres distincts des jeux de test, aucun ne change. Test :
`tests/test_couverture_burundi_rwanda_madagascar_v0220.py`.
**À vérifier sur le PC** : `python collecte.py --only rss`, puis « État des sources » : les 11 identifiants ci-dessus répondent
(un flux en erreur trois jours de suite est signalé par la veille des sources) ; dans le Fil, filtres Burundi, Rwanda, Madagascar.

## Couverture pilotée : Ghana, Guinée, Sénégal (v0.219, séance autonome du 30/12, 12 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance (adresse angor.fr non ouverte). Pays pris
en tête de la liste notée par la séance de 2 h 36, vérifiés par le décompte des flux directs de `config/sources.json` (aucun flux
direct pour les trois) : le **Ghana** (conflit de chefferie de Bawku, attaques à main armée sur les grands axes, mines d'or
illégales), la **Guinée** (manifestations meurtrières de Conakry, conflits domaniaux, mines de Siguiri, épidémies) et le
**Sénégal** (conflit de Casamance, manifestations, fièvre de la vallée du Rift, inondations). 11 flux ajoutés au connecteur
générique `rss` (robots.txt toujours respecté, `filter: security`, `max_items: 40`, le pays cité dans le titre l'emporte).
Aucun n'a pu être ouvert depuis la séance (accès web restreint) ; le flux de Dakaractu a été vu en service (titres du jour
chez Feeder).

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `myjoyonline_gh` | GH | `www.myjoyonline.com/feed/` (anglais) | B | adresse répertoriée par Feedspot |
| `ghanaiantimes_gh` | GH | `ghanaiantimes.com.gh/feed/` (anglais) | C | adresse répertoriée par Feedspot |
| `allafrica_gh` | GH | `allafrica.com/tools/headlines/rdf/ghana/headlines.rdf` (RDF) | C | modèle d'adresse documenté par allAfrica |
| `guineenews_gn` | GN | `guineenews.org/feed/` (français) | C | adresse répertoriée par Feedspot et Feeder |
| `guineematin_gn` | GN | `guineematin.com/feed/` (français) | C | adresse répertoriée par Feedspot |
| `mediaguinee_gn` | GN | `mediaguinee.com/feed/` (français) | C | adresse répertoriée par Feedspot |
| `allafrica_gn` | GN | `fr.allafrica.com/tools/headlines/rdf/guinea/headlines.rdf` (RDF) | C | modèle d'adresse documenté par allAfrica |
| `dakaractu_sn` | SN | `www.dakaractu.com/xml/syndication.rss` (français) | C | flux vu en service chez Feeder (titres du 30/12) |
| `aps_sn` | SN | `aps.sn/feed/` (français) | C | adresse WordPress standard (site WordPress), déduite |
| `lequotidien_sn` | SN | `lequotidien.sn/feed/` (français) | C | adresse WordPress standard (WordPress 7.2), déduite |
| `allafrica_sn` | SN | `fr.allafrica.com/tools/headlines/rdf/senegal/headlines.rdf` (RDF) | C | modèle d'adresse documenté par allAfrica |

Cotations : B pour MyJoyOnline (premier groupe privé de radio et de télévision du Ghana, comme The Citizen ou Ada Derana) ; C pour
les autres (sites généralistes ; Ghanaian Times et APS sont des médias d'État, cotés comme INA, SONNA ou LANA ; allAfrica est un
relais : le recoupement doit compter l'éditeur d'origine). **Conditions d'allAfrica** : flux gratuits, crédit à allAfrica et lien
exigés (voir la section v0.218). Écartés ou reportés : GhanaWeb, Graphic Online, Modern Ghana et Peace FM (« Generate RSS » chez
Feedspot : pas de flux public), Citi Newsroom (aucune adresse affichée), Pulse Ghana (divertissement), Senego (presse people),
Le Lynx (satirique), Guineefoot (sport), Seneweb et PressAfrik (aucune adresse de flux trouvée).
Licence : titre, lien et chapeau du flux public, cités avec attribution, jamais le texte des articles.
Familles : conflit armé (chefferies, Casamance, conflits domaniaux), attaques (vols à main armée, hommes armés), troubles
(manifestations), glissements de terrain (mines d'or), épidémies, inondations ; preuves pour les blocs `verification` des chaînes
mondiales à mots (violence armée, troubles, épidémies, inondations) dans ces trois pays.
**Tri de la presse** : « chieftaincy clash / conflict / violence » et « Bawku conflict » en conflit armé ; « conflit domanial » en
conflit armé, gardé seulement avec un bilan (« Conflit domanial à Kouroussa : deux morts » ; le tribunal qui tranche reste hors
carte) ; « accrochage(s) entre / avec » (« Accrochage entre l'armée et le MFDC à Sindian ») et « rebelles / combattants / éléments
du MFDC » en conflit armé (« accrochage verbal » et le chef du MFDC qui appelle au dialogue restent hors carte) ; « armed robbers »
en attaque, gardé quand ils tuent, attaquent ou tirent (condamnés : hors carte) ; fièvre de la vallée du Rift, fièvre jaune,
fièvres hémorragiques en santé (« fièvre acheteuse », une campagne de vaccination restent hors carte) ; un manifestant tué par balle
(« Manifestation des Forces vives : un jeune tué par balle à Hamdallaye ») n'est plus écarté comme fait divers : il devient une
fiche « troubles ». Restent hors carte, sans famille dans le tri : chavirements de pirogues de migrants, accidents de la route,
incendies de marché (décision à prendre avec la famille migrations du plan).
**À vérifier sur le PC** : `python collecte.py --only dakaractu_sn` (de même pour les 10 autres flux), puis dans « État des
sources » que chaque flux répond ; un flux en échec part dans « À réparer ou désactiver ».

## Couverture pilotée : Bénin, Togo, Côte d'Ivoire (v0.218, séance autonome du 30/12, 2 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance (adresse angor.fr non ouverte). Pays choisis
d'après le décompte des flux directs de `config/sources.json` : trois pays du golfe de Guinée sans aucun flux direct, exposés à
l'extension des groupes jihadistes du Sahel (JNIM, État islamique au Sahel) : le **Bénin** (parcs W et Pendjari, Alibori, Atacora),
le **Togo** (région des Savanes, Kpendjal, Tône) et la **Côte d'Ivoire** (frontière nord, Kong, Bouna ; inondations d'Abidjan).
Honduras, Territoires palestiniens, Centrafrique et Yémen restent reportés (aucune adresse de flux vérifiable). 8 flux ajoutés au
connecteur générique `rss` (robots.txt toujours respecté, `filter: security`, `max_items: 40`, le pays cité dans le titre l'emporte).
Aucun n'a pu être ouvert depuis la séance (accès web restreint).

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `visagesdubenin_bj` | BJ | `visages-du-benin.com/feed/` (français) | C | adresse répertoriée par Feedspot |
| `levenementprecis_bj` | BJ | `levenementprecis.com/feed/` (français) | C | adresse répertoriée par Feedspot |
| `allafrica_bj` | BJ | `fr.allafrica.com/tools/headlines/rdf/benin/headlines.rdf` (RDF) | C | modèle d'adresse documenté par allAfrica |
| `icilome_tg` | TG | `icilome.com/feed/` (français) | C | adresse répertoriée par Feedspot |
| `savoirnews_tg` | TG | `www.savoirnews.net/feed/` (français) | C | adresse citée par Feedspot |
| `allafrica_tg` | TG | `fr.allafrica.com/tools/headlines/rdf/togo/headlines.rdf` (RDF) | C | modèle d'adresse documenté par allAfrica |
| `connectionivoirienne_ci` | CI | `connectionivoirienne.net/feed/` (français) | C | adresse WordPress standard (site WordPress) |
| `allafrica_ci` | CI | `fr.allafrica.com/tools/headlines/rdf/cotedivoire/headlines.rdf` (RDF) | C | modèle d'adresse documenté par allAfrica |

Cotations : C partout (sites d'information généralistes ; allAfrica est un relais : le recoupement doit compter l'éditeur d'origine).
**Conditions d'allAfrica** (page « RSS » de fr.allafrica.com) : flux gratuits, sans garantie, crédit à allAfrica et lien vers la page
d'accueil ou la rubrique exigés, présentation de la source intacte ; le lien de chaque fiche pointe vers l'article d'allAfrica.
Écartés ou reportés : Benin Web TV et 24 Heures au Bénin (adresses de flux déduites seulement), Beninsite et Benin Info (éditeurs mal
identifiés), Togo First (économie seulement), 27avril.com (commentaire politique), Togo Presse (adresse « /feed/rss/ » incertaine),
Abidjan.net, Koaci, Linfodrome, Fraternité Matin et l'AIP (aucun flux public trouvé ; déjà au catalogue `press_outlets.json`).
Licence : titre, lien et chapeau du flux public, cités avec attribution, jamais le texte des articles.
Familles : terrorisme et attaques (JNIM, engins explosifs, coupeurs de route), conflit armé (mines), troubles, inondations,
éboulements, épidémies ; preuves pour les blocs `verification` des chaînes mondiales à mots (violence armée, troubles, inondations,
épidémies) dans ces trois pays.
**Tri de la presse** : « Un engin explosif tue deux militaires » et « Deux soldats tués par un engin explosif » prouvent l'acte
(`veille/acte.py`) ; « saute(nt) sur une mine / un engin » rangé en conflit armé (« mine artisanale » seule, site d'orpaillage, reste
écartée) ; « coupeurs de route » en attaque, gardé quand ils tuent, attaquent ou enlèvent (« sèment la terreur » reste au Fil) ;
« non identifiés » n'est plus pris pour une identification de suspects (`press._context`) ; « pluies diluviennes / torrentielles » en
inondation ; « éboulement » sur un site, dans une mine ou meurtrier en glissement de terrain (« éboulement de popularité » écarté).
**À vérifier sur le PC** : `python collecte.py --only allafrica_ci` (de même pour les 7 autres flux), puis dans « État des sources »
que chaque flux répond ; un flux en échec part dans « À réparer ou désactiver ».

## Couverture pilotée : Mauritanie, Somalie, Syrie (v0.217, séance autonome du 29/12, 12 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance. Pays choisis dans la liste notée le
29/12 (2 h 36) : la **Mauritanie** (aucun flux direct ; frontière malienne, orpaillage du Nord, inondations du fleuve, migrations
vers les Canaries), la **Somalie** (un seul, Caasimada ; al-Shabaab, État islamique au Puntland, heurts de clans, sécheresse) et la
**Syrie** (un seul, Enab Baladi ; mines et restes explosifs, violences intercommunautaires du littoral, de Homs et de Soueïda, nord-est).
Honduras, Territoires palestiniens, Centrafrique et Yémen restent reportés : aucune adresse de flux vérifiable trouvée. 10 flux ajoutés
au connecteur générique `rss` (robots.txt toujours respecté, `filter: security`, `max_items: 40`, le pays cité dans le titre l'emporte).
Aucun n'a pu être ouvert depuis la séance (accès web restreint) : adresses relevées dans les répertoires de flux de Feedspot.

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `kassataya_mr` | MR | `kassataya.com/feed/` (français) | C | adresse répertoriée par Feedspot |
| `lecalame_mr` | MR | `lecalame.info/?q=rss.xml` (français, Drupal) | B | adresse répertoriée par Feedspot |
| `saharamedias_mr` | MR | `saharamedias.net/feed/` (arabe) | C | adresse répertoriée par Feedspot |
| `shabelle_so` | SO | `shabellemedia.com/feed/` (anglais) | C | adresse répertoriée par Feedspot |
| `sonna_so` | SO | `sonna.so/en/feed/` (agence officielle, anglais) | C | adresse répertoriée par Feedspot |
| `puntlandpost_so` | SO | `puntlandpost.net/feed/` (somali) | C | adresse répertoriée par Feedspot |
| `horseed_so` | SO | `horseedmedia.net/category/somali-news/feed/` (anglais) | C | adresse répertoriée par Feedspot |
| `syriadirect_sy` | SY | `syriadirect.org/feed/` (anglais) | B | adresse répertoriée par Feedspot |
| `syrianobserver_sy` | SY | `syrianobserver.com/feed` (anglais) | C | adresse répertoriée par Feedspot |
| `sana_sy` | SY | `sana.sy/en/?feed=rss2` (agence officielle, anglais) | C | adresse déduite du lien d'abonnement de Feedspot |

Cotations : B pour Le Calame (hebdomadaire indépendant de référence depuis 1993) et Syria Direct (rédaction indépendante, enquêtes),
C pour les agences d'État (SONNA, SANA : communication officielle), The Syrian Observer (traductions de la presse syrienne : le
recoupement doit compter l'éditeur d'origine) et les autres sites. Écartés ou reportés : MauriWeb (flux sur un autre domaine,
`mauriactu.info`), Alakhbar, Al-Tawary, Cridem (aucun flux public trouvé), Hiiraan Online, Garowe Online (pas de flux public ; déjà
candidats Telegram), Somali Guardian (`somaliguardian.com/feed/` seulement dans le lien de Feedspot), Enab Baladi en arabe, Orient Net,
SNS (« Generate RSS » chez Feedspot : pas de flux public). Licence : titre, lien et chapeau du flux public, cités avec attribution,
jamais le texte des articles.
Familles : terrorisme (al-Shabaab, État islamique), attaques (engins piégés, bombes en bord de route), conflit armé (heurts de clans,
mines et restes explosifs, violences intercommunautaires), troubles, sécheresse, inondations, épidémies, vie chère, coupures
d'électricité, migrations ; preuves pour les blocs `verification` des chaînes mondiales à mots (violence armée, troubles, inondations,
sécheresse, vie chère, migrations) dans ces trois pays.
**Tri de la presse** : un engin piégé (« car bomb », « roadside bomb », « voiture piégée », « IED ») ou l'attaque d'un poste de
sûreté (« attaque d'un poste de gendarmerie », « attack on convoy ») ne sont plus des faits divers (`_DEVICE_RE`, `_POST_ATTACK_RE`) ;
mines et restes explosifs (« landmine », « unexploded ordnance », « remnants of war », « مخلفات الحرب ») rangés en conflit armé, gardés
avec un mort ou une explosion (déminage et traité restent hors carte, une bombe non explosée trouvée aussi) ; « sectarian killings »,
« bedouin clans », « druze fighters », « clan militias », « armed factions » (pas « factions » seul) ; « hommes armés » ; somali :
« qarax », « weerar », « toogasho », « afduub », « miino », « lagu dilay », « dagaal culus », « dagaal ka dhacay », « duqeyn »,
« dhimasho », « dhaawac » (« dagaal » seul, qui veut aussi dire lutte, et « weerar af », attaque verbale, restent écartés).
`veille/acte.py` : bombes en bord de route, mines qui explosent, « tués par des hommes armés », verbes somalis et « انفجار لغم »
prouvent l'acte. Reste hors carte : « مقتل منقبين عن الذهب » (« مقتل » seul n'est pas un mot de catégorie).
**À vérifier sur le PC** : `python collecte.py --only lecalame_mr` (de même pour les 9 autres flux), puis dans « État des sources »
que chaque flux répond ; un flux en échec part dans « À réparer ou désactiver ».

## Couverture pilotée : Irak, Jordanie, Liban (v0.216, séance autonome du 29/12, 2 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance. Pays choisis dans la liste notée le
28/12 (12 h 36) : le **Liban** (aucun flux direct ; frappes au Liban-Sud, camps palestiniens, coupures d'électricité), la
**Jordanie** (aucun ; heurts avec les contrebandiers armés de la frontière syrienne, crues soudaines de Pétra et du Wadi Musa,
vie chère) et l'**Irak** (un seul, Kurdistan24 ; engins explosifs et restes de l'État islamique, frappes de drones, heurts
tribaux du Sud, canicules et coupures d'électricité). Honduras, Territoires palestiniens, Centrafrique et Yémen restent reportés :
aucune adresse de flux vérifiable trouvée. 7 flux ajoutés au connecteur générique `rss` (RSS 2.0 ou Atom, robots.txt toujours
respecté, `filter: security`, `max_items: 40`, le pays cité dans le titre l'emporte).

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `shafaq_iq` | IQ | `api.shafaq.com/rss/en/Iraq` (anglais) | B | **lu depuis la séance** (articles du 28/12, fuseau +0000) |
| `ina_iq` | IQ | `ina.iq/rss.xml` (agence officielle, arabe) | C | lien d'abonnement chez Feedspot |
| `jordannews_jo` | JO | `www.jordannews.jo/rss` (anglais) | B | **lu depuis la séance** (articles du 28/12, GMT) |
| `alghad_jo` | JO | `alghad.com/feed` (arabe) | B | lien d'abonnement chez Feedspot |
| `jo24_jo` | JO | `jo24.net/feed/` (arabe) | C | adresse répertoriée par Feedspot |
| `naharnet_lb` | LB | `www.naharnet.com/tags/lebanon/en/feed.atom` (Atom, anglais) | B | adresse en service dans un projet ouvert (décembre 2026) |
| `libnanews_lb` | LB | `libnanews.com/feed/` (français) | C | adresse répertoriée par Feedspot |

Cotations : B pour Shafaq News, Jordan News, Al-Ghad et Naharnet (rédactions nationales établies), C pour INA (communication d'État),
Jo24 et Libnanews (sites plus petits, média citoyen). Les descriptions de Shafaq News contiennent l'article entier : seul le
chapeau est gardé (extrait coupé à 600 caractères, `model.excerpt`). Écartés ou reportés : LBCI (403 Cloudflare aux robots),
L'Orient-Le Jour / L'Orient Today et l'agence NNA (aucun flux public trouvé), Ammon News (`rss.php?type=news&id=78` : rubrique
incertaine), Alsumaria (adresse tronquée chez Feedspot), Kitabat (tribunes). Licence : titre, lien et chapeau du flux public,
cités avec attribution, jamais le texte des articles.
Familles : conflit armé (Liban-Sud, Irak), attaques (engins explosifs), terrorisme (État islamique), troubles, inondations, vie
chère, coupures d'électricité, migrations ; preuves pour les blocs `verification` des chaînes mondiales à mots (violence armée,
troubles, inondations, vie chère) dans ces trois pays.
**Tri de la presse** : « عبوة ناسفة », « عبوات ناسفة », « عبوة لاصقة », « مفخخة », « قذائف هاون » donnent l'intention d'une
explosion (« انفجار عبوة ناسفة » passait pour un accident) ; heurts tribaux (« tribal clash », « tribal dispute », « نزاع
عشائري », « اشتباكات عشائرية ») rangés en conflit armé, gardés seulement avec un mort ou un fait de combat (un différend réglé
reste hors carte) ; « mortar shells », « قذائف هاون », « طائرة مسيرة », « مسيرة إسرائيلية » (une « مسيرة احتجاجية » reste une
marche) ; « تستهدف », « استهدفت » comme faits de conflit ; « clash with smugglers », « armed smugglers », « smugglers killed » ;
« سيول جارفة » en inondation (« سيولة » reste écarté) ; « قتيلين », « مصرع », « جريح » comme bilans. `veille/acte.py` : obus de
mortier qui frappent, différend tribal meurtrier, « قذائف هاون » prouvent l'acte. Restent hors carte, faute de famille dans le
tri : les incendies meurtriers de bâtiments (« Hospital fire kills 12 in Dhi Qar »), à décider avec les naufrages et les
accidents de la route.
**À vérifier sur le PC** : `python collecte.py --only shafaq_iq` (de même pour les 6 autres flux), puis dans « État des
sources » que chaque flux répond ; un flux en échec part dans « À réparer ou désactiver ».

## Couverture pilotée : Algérie, Tunisie, Maroc (v0.215, séance autonome du 28/12, 12 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance. Pays choisis dans la liste notée le
28/12 (2 h 36), parmi les pays sans aucun flux direct dans `config/sources.json` : l'**Algérie** (maquis jihadistes et
communiqués du ministère de la Défense, feux de forêt de Kabylie, départs de migrants, frontière sahélienne), la **Tunisie**
(mont Chaambi et Kasserine, naufrages au large de Sfax, grèves de l'UGTT, inondations de Nabeul) et le **Maroc** (séismes du
Haouz et du Rif, inondations, effondrements d'immeubles anciens, tirs de projectiles du Polisario sur Smara et Mahbès), lus
jusqu'ici seulement par Google News. 12 flux RSS ajoutés au connecteur générique `rss` (robots.txt toujours respecté,
`filter: security`, `max_items: 40`, le pays cité dans le titre l'emporte). Presse surtout francophone, plus deux titres en arabe.

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `tsa_dz` | DZ | `www.tsa-algerie.com/feed/` | C | Atlas des flux ; flux vu actif le 03/12 par Feeder |
| `algerie360_dz` | DZ | `www.algerie360.com/feed/` | C | adresse répertoriée par l'Atlas des flux |
| `lematindalgerie_dz` | DZ | `lematindalgerie.com/feed/` (opposition) | C | adresse répertoriée par l'Atlas des flux |
| `ouesttribune_dz` | DZ | `ouest-tribune.dz/feed/` (Oran) | C | adresse répertoriée par l'Atlas des flux |
| `mosaiquefm_tn` | TN | `www.mosaiquefm.net/fr/rss` | B | **lu depuis la séance** (articles du 28/12, fuseau +0100) |
| `tunisienumerique_tn` | TN | `www.tunisienumerique.com/feed-actualites-tunisie.xml` | C | adresse répertoriée par l'Atlas des flux |
| `kapitalis_tn` | TN | `kapitalis.com/tunisie/feed/` | C | adresse répertoriée par l'Atlas des flux |
| `businessnews_tn` | TN | `businessnews.com.tn/feed/` | C | adresse répertoriée par l'Atlas des flux |
| `hespress_ma` | MA | `www.hespress.com/feed` (arabe) | C | adresse répertoriée par Feedspot |
| `akhbarona_ma` | MA | `www.akhbarona.com/feed/index.rss` (arabe) | C | adresse répertoriée par Feedspot |
| `aujourdhui_ma` | MA | `aujourdhui.ma/feed` (Casablanca) | C | adresse répertoriée par Feedspot |
| `lnt_ma` | MA | `lnt.ma/feed/` (La Nouvelle Tribune) | C | adresse répertoriée par Feedspot |

Cotations : B pour Mosaïque FM (première radio privée de Tunisie, dépêches en continu), C pour les autres ; Le Matin d'Algérie
(opposition, édité depuis l'étranger) et la presse proche du pouvoir servent aux faits physiques, pas aux déclarations.
Écartés ou reportés : Webdo (son `llms.txt` demande de ne pas lire ses flux RSS), Morocco World News, Assabah en ligne,
Ahdath.info, Telexpresse, El Khabar, Echorouk, Ennahar, El Moudjahid, El Massa (« Generate RSS » chez Feedspot : pas de flux
public), El Watan (seul un flux Feedburner ancien est répertorié), CAERT (centre de l'Union africaine sur le terrorisme,
Alger : adresse déduite d'une requête Feedspot, à vérifier sur le PC). Licence : titre, lien et chapeau du flux public, cités
avec attribution, jamais le texte des articles.
Familles : terrorisme (maquis d'Algérie et de Tunisie), conflit armé (Sahara occidental), troubles et grèves, feux de forêt,
séismes, inondations, effondrements, santé (rougeole, choléra), vie chère, migrations ; preuves pour les blocs `verification`
des chaînes mondiales à mots (violence armée, troubles, inondations, feux de forêt, épidémies, vie chère) dans ces trois pays.
**Tri de la presse** : arabe, « حرائق الغابات », « حريق غابة », « حريق في غابة » (feu de forêt) ; « انهيار مبنى / عمارة /
منزل / جسر » (effondrement ; « انهيار » seul reste écarté : monnaie, cessez-le-feu) ; « انفجار لغم » et « لغم » comme intention
d'une explosion (mine) ; Sahara occidental : « Front Polisario » et « البوليساريو » comptés comme groupe armé (une prise de
position reste hors carte), « projectiles tirés sur », « tirs de projectiles », « سقوط قذائف », « قذائف على » comme faits de
conflit, aussi reconnus comme actes par `veille/acte.py` (des projectiles lancés par des supporters restent écartés) ; maquis :
Jund al-Khilafa, Okba Ibn Nafaa (groupes armés). Restent hors carte, par choix antérieur : les accidents de la route et les
naufrages de migrants (« Naufrage au large de Sfax : 27 migrants morts ») ; à décider avec la famille migrations.
**À vérifier sur le PC** : `python collecte.py --only tsa_dz` (de même pour les 11 autres flux), puis dans « État des
sources » que chaque flux répond ; un flux en échec part dans « À réparer ou désactiver ».

## Couverture pilotée : Égypte, Cambodge, Nicaragua (v0.214, séance autonome du 28/12, 2 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance. Pays choisis dans la liste
notée le 25/12, parmi les pays sans aucun flux direct dans `config/sources.json` : l'**Égypte** (Sinaï, violences
confessionnelles de Haute-Égypte, accidents ferroviaires, vie chère, réfugiés soudanais), le **Cambodge** (heurts et mines à la
frontière thaïlandaise, inondations, dengue, centres d'escroquerie) et le **Nicaragua** (attaques des colons armés contre les
communautés indigènes de Bosawás, répression, ouragans, volcans), lus jusqu'ici seulement par Google News. 14 flux RSS ajoutés
au connecteur générique `rss` (robots.txt toujours respecté, `filter: security`, `max_items: 40`, le pays cité dans le titre
l'emporte).

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `egyptindependent_eg` | EG | `egyptindependent.com/feed/` (Al-Masry Al-Youm, anglais) | C | adresse répertoriée par Feedspot |
| `dailynewsegypt_eg` | EG | `dailynewsegypt.com/feed/` | C | adresse répertoriée par Feedspot |
| `madamasr_eg` | EG | `www.madamasr.com/en/feed/` | B | adresse répertoriée par Feedspot |
| `wataninet_eg` | EG | `en.wataninet.com/feed/` (hebdomadaire copte) | C | adresse répertoriée par Feedspot |
| `dostor_eg` | EG | `www.dostor.org/rss.aspx` (arabe) | C | adresse répertoriée par Feedspot |
| `cairo24_eg` | EG | `www.cairo24.com/rss.aspx` (arabe) | C | adresse répertoriée par Feedspot |
| `kohsantepheap_kh` | KH | `kohsantepheapdaily.com.kh/feed` (khmer) | C | adresse répertoriée par Feedspot |
| `kampucheathmey_kh` | KH | `www.kampucheathmey.com/feed` (khmer) | C | adresse répertoriée par Feedspot |
| `khmertimes_kh` | KH | `www.khmertimeskh.com/feed/` | C | lien « suivre » de Feedspot, adresse WordPress |
| `camboja_kh` | KH | `cambojanews.com/feed/` | B | adresse WordPress standard, non répertoriée |
| `articulo66_ni` | NI | `www.articulo66.com/feed/` (en exil) | C | adresse répertoriée par Feedspot |
| `nicaraguainvestiga_ni` | NI | `nicaraguainvestiga.com/feed/` (en exil) | C | adresse répertoriée par Feedspot |
| `confidencial_ni` | NI | `confidencial.digital/feed/` (en exil) | B | adresse WordPress standard, non répertoriée |
| `canal2_ni` | NI | `canal2tv.com/feed/` (Managua) | C | adresse répertoriée par Feedspot |

Cotations : B pour les rédactions d'investigation reconnues (Mada Masr, CamboJA, Confidencial), C pour les autres ; Khmer
Times (proche du gouvernement) et Canal 2 (presse sous contrôle au Nicaragua) servent aux faits physiques, pas aux
déclarations. Écartés ou reportés : Youm7, Al-Masry Al-Youm (arabe), Shorouk, Masrawy, Egypt Today, Phnom Penh Post, AKP
(« Generate RSS » chez Feedspot : pas de flux public), VOA khmer (service arrêté), The Cambodia Daily (fermé en 2017), La
Verdad Nica (éditeur non identifié), La Prensa et 100 % Noticias (flux non trouvés). Aucun flux n'a pu être ouvert depuis la
séance : la veille des sources les contrôlera. Licence : titre, lien et chapeau du flux public, cités avec attribution, jamais
le texte des articles.
Familles : sécurité, terrorisme (Sinaï), conflit armé (frontière thaïlando-cambodgienne), troubles, santé (dengue,
choléra), inondations, cyclones et ouragans, séismes et volcans (Nicaragua), explosions de gaz ; preuves pour les blocs
`verification` des chaînes mondiales à mots (violence armée, troubles, inondations, épidémies, vie chère) dans ces trois pays.
**Tri de la presse** : arabe, « انقلاب » suivi d'un véhicule (سيارة, ميكروباص, حافلة, قطار, مركب…) n'est plus un coup
d'État ; « عبوة ناسفة », « سيارة مفخخة », « تفجير انتحاري », « مسلحون », « إطلاق نار على », « بالرصاص » (attaque ; « وقف
إطلاق النار » reste écarté) ; khmer : « ផ្ទុះ » seul retiré (« ផ្ទុះសំណើច » rire, « ផ្ទុះអគ្គិភ័យ » incendie), « ផ្ទុះគ្រាប់ »
(explosion d'engin), « បាញ់ប្រហារ » (tirs), « ផ្ទុះជំងឺ » (épidémie), « ផ្ទុះឧស្ម័ន » (explosion de gaz), « ប៉ះទង្គិច » et
« បាញ់ផ្លោង » comptés comme faits de conflit ; espagnol : « matan / asesinan / ejecutan a dos… » (bilan lu, un seul mort reste
un fait divers), « colonos armados » (groupe armé) ; toutes langues : massacre + au moins 3 victimes → attaque.
**À vérifier sur le PC** : `python collecte.py --only dostor_eg` (de même pour les 13 autres flux), puis dans « État
des sources » que chaque flux répond ; un flux en échec part dans « À réparer ou désactiver ».

## Couverture pilotée : Zimbabwe, Sri Lanka, Bolivie (v0.191, séance autonome du 25/12, 12 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance. Pays choisis dans la liste
notée par la séance précédente, parmi les pays sans aucun flux direct dans `config/sources.json` : le **Zimbabwe**
(violences politiques, gangs de mineurs, choléra, coupures d'électricité), le **Sri Lanka** (fusillades de la pègre,
inondations et glissements de terrain de la mousson, Nord tamoul) et la **Bolivie** (blocages de routes, heurts du
Chapare, prises de terres armées, incendies de forêt, pénuries de carburant), lus jusqu'ici seulement par Google News.
10 flux RSS ajoutés au connecteur générique `rss` (robots.txt toujours respecté, `filter: security`, `max_items: 40`,
le pays cité dans le titre l'emporte).

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `dailynews_zw` | ZW | `dailynews.co.zw/feed/` (Harare) | C | adresse répertoriée par Feedspot |
| `chat263_zw` | ZW | `www.263chat.com/feed/` | C | adresse répertoriée par Feedspot |
| `allafrica_zw` | ZW | `allafrica.com/tools/headlines/rdf/zimbabwe/headlines.rdf` | C | modèle des flux allAfrica |
| `adaderana_lk` | LK | `www.adaderana.lk/rss.php` (Derana TV) | B | adresse répertoriée par Feedspot |
| `economynext_lk` | LK | `economynext.com/feed/` | B | adresse répertoriée par Feedspot |
| `dailynews_lk` | LK | `www.dailynews.lk/feed/` (Lake House, presse d'État) | C | adresse répertoriée par Feedspot |
| `island_lk` | LK | `island.lk/feed/` | C | adresse répertoriée par Feedspot |
| `uthayan_lk` | LK | `newuthayan.com/feed/` (Jaffna, tamoul) | C | adresse répertoriée par Feedspot |
| `lostiempos_bo` | BO | `www.lostiempos.com/rss/ultimas` (Cochabamba) | B | page des flux de l'éditeur lue le 25/12 |
| `eju_bo` | BO | `eju.tv/feed/` (Santa Cruz) | C | site WordPress, adresse standard |

Écartés ou reportés : NewsDay (Zimbabwe) et Daily Mirror (Sri Lanka) (« Generate RSS » chez Feedspot : pas de flux
public), ZimEye et iHarare (sensationnalistes), El Deber (pas de flux propre), Opinión (seul un flux de sport figé
depuis novembre 2025 est connu), IPS Bolivie (figé depuis août 2025) ; le cinghalais n'est pas encore lu par le tri.
Aucun flux n'a pu être ouvert depuis la séance : la veille des sources les contrôlera. Licence : titre, lien et chapeau
du flux public, cités avec attribution, jamais le texte des articles ; allAfrica : titre et lien.
Familles : sécurité, conflit armé, troubles, santé (choléra, dengue), inondations, glissements de terrain, cyclones,
incendies de forêt, coupures d'électricité ; preuves pour les blocs `verification` des chaînes mondiales à mots
(violence armée, troubles, inondations, épidémies) dans ces trois pays.
**Tri de la presse** : embuscades contre la police et l'armée en formes ciblées (« emboscada a policías / militares /
efectivos », « emboscada contra », « en una emboscada », « emboscan a », « ambush on », « ambushed by », « police
ambushed », « killed in an ambush ») ; « emboscada » et « ambush » seuls restent hors carte (sport : « Bolívar tiende una
emboscada a The Strongest », politique, marketing, cinéma) ; prises de terres armées (« avasalladores armados »,
« avasallamiento armado / violento ») ; heurts avec la police (« se enfrentan con policías ») et « cachorros de
dinamita » (troubles) ; « shooting incident » ; tamoul : « வாள்வெட்டு » (attaque au sabre), « துப்பாக்கிச் சூட்டில் »
(fusillade, forme fléchie). Un seul blessé reste un fait divers (« Avasallamiento armado deja un herido »).
**À vérifier sur le PC** : `python collecte.py --only adaderana_lk` (de même pour les 9 autres flux), puis dans « État
des sources » que chaque flux répond ; un flux en échec part dans « À réparer ou désactiver ».

## Couverture pilotée : Ouganda, Tanzanie, Indonésie (v0.190, séance autonome du 25/12, 2 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance. Pays choisis dans la liste
notée par la séance précédente, parmi les pays à risque élevé sans aucun flux direct dans `config/sources.json`
(Honduras et Liban restent reportés faute d'adresse de flux vérifiable) : l'**Ouganda** (ADF, razzias du Karamoja,
manifestations, glissements de terrain), la **Tanzanie** (attaques de la région de Kibiti, frontière du Cabo Delgado,
choléra, inondations) et l'**Indonésie** (séismes, volcans, inondations, groupes armés de Papouasie, terrorisme), lus
jusqu'ici seulement par Google News. 12 flux RSS ajoutés au connecteur générique `rss` (robots.txt toujours respecté,
`filter: security`, `max_items: 40`, le pays cité dans le titre l'emporte) et 1 canal Telegram officiel.

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `nilepost_ug` | UG | `nilepost.co.ug/feed/` (Kampala) | C | site WordPress (plan Yoast du 25/12), adresse standard |
| `ankoletimes_ug` | UG | `ankoletimes.co.ug/feed` (Mbarara) | C | lu le 25/12 par rss-parrot (articles du 24/12) |
| `watchdog_ug` | UG | `www.watchdoguganda.com/feed` | C | adresse répertoriée par Feedspot |
| `allafrica_ug` | UG | `allafrica.com/tools/headlines/rdf/uganda/headlines.rdf` | C | modèle des flux allAfrica |
| Telegram `DailyMonitor` | UG | `t.me/s/DailyMonitor` (Daily Monitor) | B | aperçu public lu le 25/12 (4 700 abonnés) |
| `thecitizen_tz` | TZ | `www.thecitizen.co.tz/service/rss/tanzania/2486554/feed.rss` | B | adresse répertoriée par Feedspot |
| `mwananchi_tz` | TZ | `www.mwananchi.co.tz/service/rss/mw/2733734/feed.rss` (swahili) | B | adresse répertoriée par Feedspot |
| `allafrica_tz` | TZ | `allafrica.com/tools/headlines/rdf/tanzania/headlines.rdf` | C | adresse répertoriée par Feedspot |
| `antara_en` | ID | `en.antaranews.com/rss/news.xml` (agence nationale) | B | adresse répertoriée par Feedspot |
| `detiknews_id` | ID | `news.detik.com/rss` | B | adresse répertoriée par Feedspot |
| `jpnn_id` | ID | `www.jpnn.com/index.php?mib=rss&id=215` (rubrique nationale) | C | page des flux de JPNN lue le 25/12 |
| `jpnn_papua` | ID | `papua.jpnn.com/feed/rss` (Papouasie) | C | page des flux de JPNN lue le 25/12 |
| `waspada_id` | ID | `waspada.co.id/feed/` (Medan, Aceh) | C | adresse répertoriée par Feedspot |

Écartés ou reportés : Daily Monitor et New Vision en RSS (aucune adresse de flux publique trouvée ; le Daily Monitor est
lu par son canal Telegram), Kompas (pas de flux propre), The Independent Uganda et ChimpReports (adresse de flux non
vérifiable), « Ugandan News » sur Telegram (agrégateur de 5 abonnés). Seul le flux de The Ankole Times a pu être lu
(par un service tiers) : la veille des sources contrôlera les autres. Licence : titre, lien et chapeau du flux public,
cités avec attribution, jamais le texte des articles ; allAfrica : titre et lien (comme le flux « latest » existant).
Familles : sécurité, conflit armé, terrorisme, troubles, santé (choléra), séismes, volcans, inondations, glissements
de terrain ; preuves pour les blocs `verification` des chaînes mondiales à mots (violence armée, troubles,
inondations, épidémies) dans ces trois pays.
**Tri de la presse** : indonésien (groupes armés de Papouasie « KKB », « TPNPB », « kelompok kriminal bersenjata »,
« orang tak dikenal » ; « tembak mati », « kontak tembak », « baku tembak », « bentrok antarwarga », « ledakan bom » ;
morts et blessés « tewas », « gugur », « meninggal dunia », « terluka » ; nombres « dua » à « sepuluh », « lima » écarté
car c'est aussi Lima ; cibles « prajurit », « TNI », « Polri », « pos polisi », « gereja », « masjid », « pasar ») ;
Ouganda (« Karimojong warriors ») ; swahili (« wauawa », « wafariki », « yaua », nombres « wawili » à « kumi » ;
« mlipuko » = explosion ou flambée : « mlipuko wa kipindupindu » reste un fait de santé). Les accidents de la route
(« ajali ya basi ») restent hors carte, comme dans les autres langues.
**À vérifier sur le PC** : `python collecte.py --only nilepost_ug` (de même pour les 11 autres flux), puis dans « État
des sources » que chaque flux répond ; un flux en échec part dans « À réparer ou désactiver ». Canal Telegram :
`python collecte.py --only telegram`, puis dans le Fil, filtre Ouganda : messages « Telegram · Daily Monitor ».

## Couverture pilotée : Équateur et Salvador (v0.189, séance autonome du 24/12, 12 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance. Pays choisis parmi les pays à
risque élevé sans aucun flux direct dans `config/sources.json` (liste notée par la séance de 2 h 36) : l'**Équateur**
(crime organisé, massacres en prison, état d'urgence répété) et le **Salvador** (régime d'exception, séismes, tempêtes),
lus jusqu'ici seulement par Google News (`site:` du catalogue). 9 flux RSS ajoutés au connecteur générique `rss`
(robots.txt toujours respecté, `filter: security`, `max_items: 40`, le pays cité dans le titre l'emporte).

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `eluniverso_ec` | EC | `www.eluniverso.com/arc/outboundfeeds/rss/?outputType=xml` (Guayaquil) | B | adresse répertoriée par Feedspot |
| `elcomercio_ec` | EC | `www.elcomercio.com/feed/` (Quito) | B | adresse répertoriée par Feedspot |
| `lahora_ec` | EC | `www.lahora.com.ec/feed/` (éditions régionales) | B | adresse répertoriée par Feedspot |
| `elmercurio_ec` | EC | `elmercurio.com.ec/feed/` (Cuenca, Azuay) | C | adresse répertoriée par Feedspot |
| `ecuadortimes_ec` | EC | `www.ecuadortimes.net/feed/` (anglais) | C | adresse répertoriée par Feedspot |
| `colatino_sv` | SV | `www.diariocolatino.com/feed/` (San Salvador) | C | adresse répertoriée par Feedspot |
| `lapagina_sv` | SV | `lapagina.com.sv/feed/` | C | adresse répertoriée par Feedspot |
| `elsalvadortimes_sv` | SV | `www.elsalvadortimes.com/rss/` | C | adresse répertoriée par Feedspot |
| `diario1_sv` | SV | `diario1.com/feed/` | C | adresse répertoriée par Feedspot |

Écartés ou reportés : Primicias, Expreso, La Prensa Gráfica, El Faro et elsalvador.com (aucun flux public répertorié ;
lus par Google News), Honduras (aucune adresse de flux vérifiable trouvée par la recherche web), Liban (flux trouvés :
blogs d'opinion seulement ; Naharnet ne publie qu'un flux « Moyen-Orient » sans pays). Aucun flux n'a pu être ouvert
depuis la séance (l'outil de lecture du web refuse les adresses non trouvées par la recherche). Licence : titre, lien et
chapeau du flux public, cités avec attribution, jamais le texte des articles. Familles : sécurité, criminalité
organisée, troubles, séismes, volcans, inondations, coupures d'électricité ; preuves pour les blocs `verification` des
chaînes mondiales à mots (violence armée, troubles, inondations, épidémies, pannes électriques) dans ces deux pays.
**Tri de la presse** : massacres et mutineries de prison (« masacre carcelaria », « reos asesinados », « motín
carcelario », « amotinamiento » ; « motín » seul reste ambigu), groupes criminels équatoriens déclarés terroristes en
2024 (Los Lobos, Los Choneros, Los Tiguerones, Chone Killers, Los Lagartos), « atentado con explosivos » contre un pont,
un péage ou un pylône (nouvelles cibles publiques), bus incendiés par les extorqueurs (« vacunadores queman bus »),
« banda criminal secuestra a… », blocages de routes (« bloquean vías »). Les arrestations (« Capturan a 20
pandilleros ») restent des suites, hors carte.
**À vérifier sur le PC** : `python collecte.py --only eluniverso_ec` (de même pour les 8 autres), puis dans « État des
sources » que chaque flux répond ; un flux en échec part dans « À réparer ou désactiver » et sera traité par la séance
suivante.

## Couverture pilotée : Soudan du Sud, Libye, Tchad (v0.188, séance autonome du 24/12, 2 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance. Le **Soudan du Sud**, la
**Libye** et le **Tchad**, pays à risque élevé lus jusqu'ici seulement par Google News (`site:` du catalogue), sans aucun
flux direct, ont été choisis d'après le décompte des flux directs de `config/sources.json` (le Yémen reste reporté :
aucun flux de média fiable et indépendant). 8 flux RSS ajoutés au connecteur générique `rss` (robots.txt toujours
respecté, `filter: security`, `max_items: 40`, le pays cité dans le titre l'emporte). Les 8 flux ont été **lus depuis la
séance** le 24/12 (RSS 2.0, articles des 22 et 23/12).

| Identifiant | Pays | Flux | Cotation |
|---|---|---|---|
| `eyeradio_ss` | SS | `www.eyeradio.org/feed/` (Eye Radio, Juba) | B |
| `sudanspost_ss` | SS | `www.sudanspost.com/feed/` | C |
| `catholicradio_ss` | SS | `catholicradionetwork.org/feed/` (radios des États reculés) | C |
| `libyaherald_ly` | LY | `www.libyaherald.com/rss.xml` (Libya Herald) | B |
| `eanlibya_ly` | LY | `www.eanlibya.com/feed/` (arabe) | C |
| `lana_ly` | LY | `lana.gov.ly/rss/ar/` (agence officielle du gouvernement de Tripoli, arabe ; `utc_offset: 2`) | C |
| `tchadinfos_td` | TD | `tchadinfos.com/feed` | C |
| `lepays_td` | TD | `lepaystchad.com/feed` | C |

Écartés : 218 News et Journal du Tchad (robots.txt refuse les robots), Zoom Tchad (robots.txt illisible), Radio
Tamazuj (pas de flux trouvé), Al-Marsad (média aligné sur un camp armé, règle « jamais de propagande »). Licence :
titre, lien et chapeau du flux public, cités avec attribution, jamais le texte des articles ; LANA est une source d'État
d'un seul des deux gouvernements libyens, d'où la cotation C. **Option nouvelle `utc_offset`** du connecteur `rss` :
LANA date ses articles sans fuseau (« 2026-12-23 08:12:17 », heure de Tripoli) ; sans correction, un fait paraissait
venir du futur de deux heures. Le décalage ne touche jamais une date qui porte son fuseau. Familles : sécurité,
conflit armé, criminalité, troubles, épidémies, inondations, famine ; preuves pour les blocs `verification` des
chaînes mondiales à mots (violence armée, troubles, inondations, épidémies) dans ces trois pays. **Tri de la presse** :
au Soudan du Sud, razzias de bétail (« cattle raid », « cattle raiders », « cattle rustlers »), « armed youth »,
l'armée et l'opposition armée (SSPDF, SPLA-IO, SPLM-IO, White Army, NAS) ; au Tchad, conflits agriculteurs-éleveurs,
violences intercommunautaires, vols de bétail. « Clash » seul reste trop ambigu (sport, diplomatie) : il ne compte
qu'avec le nom d'une force armée. **À vérifier sur le PC** : `python collecte.py --only eyeradio_ss` (de même pour
les 7 autres), puis dans « État des sources » que chaque flux répond, et dans le Fil, filtre Libye, que les fiches de
LANA ne sont pas datées dans le futur.

## Couverture pilotée : Bangladesh et Mexique (v0.187, séance autonome du 23/12, 12 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu depuis la séance. Le **Bangladesh** et le
**Mexique**, pays à risque élevé lus jusqu'ici seulement par Google News (`site:` du catalogue), sans aucun flux direct,
sont les pays signalés par la séance précédente ; le **Yémen** est reporté (aucun flux de média fiable et indépendant
trouvé : les flux répertoriés sont des sites partisans). 11 flux RSS ajoutés au connecteur générique `rss` (robots.txt
toujours respecté, `filter: security`, `max_items: 40`, le pays cité dans le titre l'emporte).

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `prothomalo_en` | BD | `en.prothomalo.com/feed/` (Prothom Alo English) | B | **flux lu** le 23/12 (articles du jour) |
| `banglatribune_bd` | BD | `www.banglatribune.com/feed/` (bengali) | C | adresse répertoriée par Feedspot |
| `jagonews24_bd` | BD | `www.jagonews24.com/rss/rss.xml` (bengali) | C | adresse répertoriée par Feedspot |
| `dhakapost_bd` | BD | `thedhakapost.com/rss.xml` (bengali) | C | adresse répertoriée par Feedspot |
| `reforma_mx` | MX | `www.reforma.com/rss/portada.xml` (une ; articles réservés aux abonnés, seul le flux est lu) | B | adresse répertoriée par Feedspot |
| `elnorte_mx` | MX | `www.elnorte.com/rss/portada.xml` (Monterrey, Nord-Est) | B | adresse répertoriée par Feedspot |
| `informador_mx` | MX | `www.informador.mx/rss/mexico.xml` (Guadalajara, rubrique nationale) | C | adresse répertoriée par Feedspot |
| `sinembargo_mx` | MX | `www.sinembargo.mx/feed/` | C | adresse répertoriée par Feedspot |
| `diario_juarez` | MX | `diario.mx/jrz/media/sitemaps/rss.xml` (Ciudad Juárez, frontière) | B | adresse répertoriée par Feedspot |
| `siglo_torreon` | MX | `www.elsiglodetorreon.com.mx/index.xml` (Coahuila, Durango) | B | adresse répertoriée par Feedspot |
| `mexiconewsdaily` | MX | `mexiconewsdaily.com/feed/` (anglais) | C | adresse répertoriée par Feedspot |

Écartés : The Daily Star (pas de flux public), Dhaka Tribune (le flux renvoie une erreur aux robots), Saba et les sites
houthis ou partisans du Yémen (règle « jamais de propagande »). Licence : titre, lien et chapeau du flux public, cités
avec attribution, jamais le texte des articles (Reforma et El Norte sont payants : on ne lit que le flux public, jamais
l'article). Familles : sécurité, criminalité organisée, troubles, terrorisme, inondations et cyclones ; preuves pour les
blocs `verification` des chaînes mondiales à mots (violence armée, troubles, inondations, épidémies) dans ces deux pays.
**Tri de la presse** : au Mexique, « balacera », « ejecutan a », « asesinan a », « secuestran a », « privan de la
libertad » et les **fosses clandestines** (charniers des cartels, comptés comme un fait de masse) ; au Bangladesh,
« set on fire » et « set ablaze » (incendies des hartals), « beaten » ou « hacked to death », lynchages ; en **bengali**,
« গুলিতে » (par balles), « গুলিবিদ্ধ » (blessé par balle), « গণপিটুনি » (lynchage), « কুপিয়ে হত্যা » (tué à la
machette), « অগ্নিসংযোগ » (incendie volontaire), « নিহত » et « আহত » (tués, blessés). Les règles du fait divers
restent : un seul mort sans cible publique reste hors carte (« Mob beats man to death in Gazipur »).
**À vérifier sur le PC** : `python collecte.py --only prothomalo_en` (de même pour les 10 autres), puis dans « État des
sources » que chaque flux répond ; un flux en échec part dans « À réparer ou désactiver » et sera traité par la séance
suivante.

## Couverture pilotée : Pakistan, Nigeria, Haïti (v0.186, séance autonome du 23/12, 2 h 36)

Suite de la couverture pilotée : le tableau du jour n'a pas pu être lu (adresse angor.fr refusée à la séance). Le
**Pakistan** est le pays suivant du tableau du 20/12 hors d'Europe (Australie, Irlande, Royaume-Uni et Canada laissés :
presse anglophone déjà dense) ; le **Nigeria** et **Haïti**, pays à risque élevé, n'étaient lus que par 1 et 0 flux
directs (Premium Times ; aucun pour Haïti) en plus de Google News. 14 flux RSS ajoutés au connecteur générique `rss`
(robots.txt toujours respecté, `filter: security`, `max_items: 40`, le pays cité dans le titre l'emporte) et 1 canal
Telegram.

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `tribune_pk` | PK | `tribune.com.pk/feed/pakistan/` (The Express Tribune) | B | **flux lu** le 23/12 (articles du 22/12) |
| `dawn_balochistan` | PK | `www.dawn.com/feeds/pakistan/balochistan` (rubrique Balouchistan) | B | **flux lu** (copie du 11/12) |
| `frontier_post` | PK | `thefrontierpost.com/feed/` (Peshawar, Khyber Pakhtunkhwa) | C | adresse répertoriée par Feedspot |
| `independent_urdu` | PK | `www.independenturdu.com/rss.xml` (ourdou) | C | adresse répertoriée par Feedspot |
| `arabnews_pk` | PK | `www.arabnews.pk/rss.xml` | C | adresse répertoriée par Feedspot |
| `vanguard_ng` | NG | `www.vanguardngr.com/feed/` | C | adresse répertoriée par Feedspot |
| `dailypost_ng` | NG | `dailypost.ng/feed/` | C | adresse répertoriée par Feedspot |
| `channelstv_ng` | NG | `www.channelstv.com/feed/` | B | adresse répertoriée par Feedspot |
| `guardian_ng` | NG | `guardian.ng/feed/` | C | adresse répertoriée par Feedspot |
| `leadership_ng` | NG | `leadership.ng/feed/` (Abuja, Nord du pays) | C | adresse répertoriée par Feedspot |
| `lenouvelliste_ht` | HT | `lenouvelliste.com/rss.xml` (quotidien de référence) | B | adresse répertoriée par Feedspot |
| `haitilibre_en` | HT | `haitilibre.com/rss-flash-en.php` (brèves en anglais) | C | adresse répertoriée par Feedspot |
| `juno7_ht` | HT | `juno7.ht/feed/` | C | adresse répertoriée par Feedspot |
| `haitian_times` | HT | `haitiantimes.com/feed/` | B | adresse répertoriée par Feedspot |
| Telegram `PunchNewspaper` | NG | `t.me/s/PunchNewspaper` (canal officiel de Punch) | C | aperçu public lu (coche de vérification, 27 500 abonnés) |

Écartés : canal Telegram de The Balochistan Post (relaie les communiqués des séparatistes armés : règle « jamais de canal de
belligérant ni de propagande » ; le média reste lu par Google News, cotation D), Punch et Daily Trust en RSS (pas d'adresse de flux publiée trouvée), Rezo Nòdwès
(créole haïtien, pas de flux trouvé). Licence : titre, lien et chapeau du flux public, cités avec attribution, jamais
le texte des articles. Familles : sécurité, terrorisme, conflits armés, criminalité organisée, troubles,
inondations ; preuves pour les blocs `verification` des chaînes mondiales à mots (violence armée, troubles,
inondations, épidémies) dans ces trois pays.
**Tri de la presse** : les **bandits** du Nigeria comptent avec un verbe d'attaque ou « armed » (« Bandits kill 20
villagers in Zamfara » ; « Bandits » seul reste une équipe de sport ou un film), l'**ISWAP** et « Fitna al-Khawarij »
(nom officiel du TTP au Pakistan) sont du terrorisme, Lakurawa et Ansaru des groupes armés ; en Haïti, « gangs armés »,
les coalitions **Viv Ansanm** et **Gran Grif** ; en **ourdou**, les agents des forces de l'ordre tués (« 3 پولیس اہلکار
شہید »), les attaques de drone (« ڈرون حملہ »), les groupes interdits (« کالعدم », « خوارج ») et les bilans chiffrés
(« 5 افراد جاں بحق », chiffres latins ou arabo-persans) ; les querelles et braquages locaux en ourdou restent hors carte.
**À vérifier sur le PC** : `python collecte.py --only tribune_pk` (de même pour les 13 autres, et `--only telegram`),
puis dans « État des sources » que chaque flux répond ; un flux en échec part dans « À réparer ou désactiver » et sera
traité par la séance suivante.

## Couverture pilotée : Afghanistan, Éthiopie, Niger (v0.171, séance autonome du 22/12, 12 h 36)

Suite de la couverture pilotée : 6e, 7e et 10e pays du tableau de couverture du 20/12 (le tableau du jour n'a pas pu
être lu : adresse angor.fr refusée à la séance ; l'Australie et l'Irlande, 8e et 9e, sont laissées : la presse
anglophone y est déjà dense). Ces trois pays n'étaient lus que par Google News (catalogue des médias) et par 3, 1
et 1 flux directs (KabulNow, Khaama, Etilaatroz ; Wazema ; Studio Kalangou). 12 flux RSS ajoutés au connecteur
générique `rss` (robots.txt toujours respecté, `filter: security`, `max_items: 40`) et 1 canal Telegram.

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `pajhwok` | AF | `pajhwok.com/feed/` (agence indépendante, Kaboul) | C | adresse répertoriée par Feedspot |
| `amu_tv` | AF | `amu.tv/feed/` (chaîne indépendante, correspondants en province) | B | site WordPress, adresse standard |
| `rukhshana` | AF | `rukhshana.com/en/feed/` (journalistes femmes, provinces) | B | site WordPress, adresse standard |
| `zan_times` | AF | `zantimes.com/feed/` (enquête, droits humains) | C | adresse standard supposée |
| `bbc_pashto` | — | `feeds.bbci.co.uk/pashto/rss.xml` | B | même forme que les flux BBC déjà lus |
| `ethiopia_insight` | ET | `ethiopia-insight.com/feed/` | B | adresse répertoriée par Feedspot |
| `zehabesha` | ET | `zehabesha.com/feed/` (diaspora, anglais et amharique) | C | adresse répertoriée par Feedspot |
| `reporter_et` | ET | `www.thereporterethiopia.com/feed/` | C | adresse standard supposée |
| `bbc_amharic` | — | `feeds.bbci.co.uk/amharic/rss.xml` | B | même forme que les flux BBC déjà lus |
| `bbc_afaanoromoo` | — | `feeds.bbci.co.uk/afaanoromoo/rss.xml` (oromo) | B | même forme que les flux BBC déjà lus |
| `air_info` | NE | `airinfoagadez.com/feed/` (Agadez, nord du Niger) | B | adresse répertoriée par Feedspot |
| `bbc_hausa` | — | `feeds.bbci.co.uk/hausa/rss.xml` (Niger, Nigeria, Sahel) | B | même forme que les flux BBC déjà lus |
| Telegram `borkena` | ET | `t.me/s/borkena` (site Borkena, anglais et amharique) | D | canal public actif le 22/12 (7 500 abonnés) |

Les services de la BBC n'ont pas de pays par défaut : ils couvrent aussi les pays voisins (Pakistan, Nigeria,
Érythrée, Somalie) ; seul le pays cité dans le titre compte. Écartés : VOA en amharique (flux figé depuis mars 2025),
canal Telegram d'Ethiopia Insight (figé depuis 2021), Ariana News (le site a changé de domaine, flux non confirmé),
radio Gandhara de RFE/RL (l'adresse renvoie désormais vers la page générale de RFE/RL). Licence : titre, lien et
chapeau du flux public, cités avec attribution, jamais le texte des articles. Familles : sécurité, terrorisme,
conflits armés, troubles, inondations, épidémies ; preuves pour les blocs `verification` des chaînes mondiales à mots
(violence armée, troubles, inondations, épidémies) dans ces pays.
**Tri de la presse** : les groupes armés d'Éthiopie et d'Afghanistan sont reconnus en anglais (« Fano militia »,
« OLA fighters », « Oromo Liberation Army », « Taliban fighters », « National Resistance Front », « ISKP » ; « Fano »
seul reste une ville italienne) ; l'amharique lit les tués, morts et blessés (ተገደሉ, ገደሉ, ሞቱ, ቆሰሉ), les militants et
forces armées (ታጣቂዎች, የታጠቁ ኃይሎች, ፋኖ) et les bilans chiffrés (« 15 ሰዎች ተገደሉ » → gravité 3) ; l'**oromo** devient une
langue du tri (attaques, tirs, enlèvements, manifestations, inondations, sécheresse, morts et blessés). Les accidents
de la route restent hors carte comme dans les autres langues. **À vérifier sur le PC** : `python collecte.py --only
pajhwok` (de même pour les 11 autres, et `--only telegram`), puis dans « État des sources » que chaque flux répond ; un
flux en échec part dans « À réparer ou désactiver » et sera traité par la séance suivante.

## Couverture pilotée : Cameroun et Chine (v0.170, séance autonome du 22/12, 2 h 36)

Suite de la couverture pilotée du 21/12 : 4e et 5e pays du tableau de couverture du 20/12 (le tableau du jour n'a
pas pu être lu : adresse angor.fr refusée à la séance). Le **Cameroun** n'avait aucune source propre (seulement 17
médias via Google News) ; la **Chine** n'avait que des requêtes Google News. 9 flux RSS ajoutés au connecteur
générique `rss` (robots.txt toujours respecté, `filter: security`, `max_items: 40`, le pays cité dans le titre
l'emporte sur le pays par défaut).

| Identifiant | Pays | Flux | Cotation | Vérification depuis la séance |
|---|---|---|---|---|
| `mimi_mefo` | CM | `mimimefoinfos.com/feed/` (Buea, crise anglophone) | C | adresse WordPress, articles récents trouvés |
| `cna_cameroon` | CM | `cameroonnewsagency.com/feed/` (agence privée anglophone) | C | adresse répertoriée par Feedspot |
| `journal_du_cameroun` | CM | `fr.journalducameroun.com/feed/` | C | adresse répertoriée par Feedspot |
| `lebledparle_en` | CM | `lebledparle.com/en/feed/` (édition anglaise) | C | adresse répertoriée par Feedspot |
| `china_digital_times` | CN | `chinadigitaltimes.net/feed/` (UC Berkeley, incidents censurés) | B | adresse répertoriée par Feedspot |
| `sixth_tone` | CN | `www.sixthtone.com/rss/index.xml` (groupe public de Shanghai) | D | adresse répertoriée par Feedspot |
| `bbc_zhongwen` | — | `feeds.bbci.co.uk/zhongwen/trad/rss.xml` (chinois traditionnel) | B | flux actif le 22/12 |
| `rfi_cn` | — | `www.rfi.fr/cn/rss` | B | flux actif le 22/12 |
| `hkfp` | HK | `hongkongfp.com/feed/` (Hong Kong et Chine continentale) | B | flux actif en 11/2026 |

`bbc_zhongwen` et `rfi_cn` n'ont pas de pays par défaut : ces services couvrent aussi le reste du monde, seul le pays
cité dans le titre compte. Licence : titre, lien et chapeau du flux public, cités avec attribution, jamais le texte des
articles. Familles : sécurité, terrorisme, troubles, criminalité, santé, accidents industriels (selon le tri) ; preuves
pour les blocs `verification` des chaînes mondiales à mots (violence armée, troubles, épidémies) dans ces pays.
**Tri de la presse** : la crise du Nord-Ouest et du Sud-Ouest se lit désormais (« Separatist fighters », « Amba
boys », « Ambazonia », « abduct ») sans prendre « Catalan separatists rally » pour un conflit armé ; en chinois, les
morts et blessés (死亡, 遇难, 身亡, 受伤…) et les bilans en chiffres (« 5人死亡 », « 12名矿工遇难 ») font entrer les
explosions d'usines et de mines sur la carte, avec la gravité du bilan ; une explosion de gaz domestique sans victime
ou des pétards restent dehors. **À vérifier sur le PC** : `python collecte.py --only mimi_mefo` (de même pour les 8
autres), puis dans « État des sources » que chaque flux répond ; un flux en échec part dans « À réparer ou désactiver »
(veille des sources) et sera traité par la séance suivante.

## Couverture pilotée : Iran, Mali, Burkina Faso (v0.168, séance autonome du 21/12, 12 h 36)

Tableau de couverture du 20/12 (`data/couverture.js`, lu pour la première fois par une séance) : les 3 pays suivis
les moins couverts sont l'Iran (91 incidents en 30 jours pour une moyenne de 208, 1 source propre), le Mali (31 pour
68, 3 sources) et le Burkina Faso (2 pour 53, 2 sources). Ces pays avaient déjà 11 à 20 médias dans le catalogue
Google News (`press_outlets.json`) ; il leur manquait des **flux directs**, plus rapides et indépendants de Google
News. 11 flux RSS ajoutés au connecteur générique `rss` (robots.txt toujours respecté), tous vérifiés actifs le
21/12/2026 par une lecture du flux (robots.txt lu au passage), `filter: security` : seuls les titres de sûreté
passent le tri de la presse, le pays cité dans le titre l'emporte sur le pays par défaut.

| Identifiant | Pays | Flux | Cotation |
|---|---|---|---|
| `burkina24` | BF | `burkina24.com/feed/` | C |
| `faso7` | BF | `www.faso7.com/feed/` | C |
| `studio_yafa` | BF | `www.studioyafa.bf/feed` (Fondation Hirondelle) | B |
| `le_pays_bf` | BF | `www.lepays.bf/feed/` | C |
| `minute_bf` | BF | `www.minute.bf/feed/` | C |
| `libreinfo_bf` | BF | `libreinfo.net/feed/` | C |
| `bamada` | ML | `bamada.net/feed` (agrégateur de la presse malienne) | C |
| `mali_tribune` | ML | `malitribune.com/feed/` (hebdomadaire) | C |
| `iranwire_en` | IR | `iranwire.com/en/feed/` (journalistes en exil) | B |
| `iranintl_fa` | IR | `www.iranintl.com/fa/feed` (persan, complète `iranintl_en`) | C |
| `amwaj` | IR | `amwaj.media/rss` (Iran, Irak, Golfe) | B |

Licence : titre, lien et chapeau du flux public, cités avec attribution, jamais le texte des articles. Familles :
sécurité, terrorisme, troubles politiques, criminalité, santé (selon le tri) ; preuves pour les blocs `verification`
des chaînes mondiales à mots (violence armée, troubles, épidémies, vie chère) dans ces trois pays.
**Écartés le 21/12** : Maliweb, Malijet, Mali Actu, NetAfrique, BBC persan, Radio Farda (flux refusés aux robots ou
erreur), aBamako, AIB, Sahel Tribune, Rokna (robots.txt illisible), Info-Matin (dernier article du 30/11), L'Essor
et L'Observateur Paalga (pas de flux), HRANA (fiches centrées sur des personnes condamnées : contraire à la règle
« des événements, jamais des personnes »), Hengaw (pas de flux), allAfrica par pays (flux figé en octobre).
**Corrigé** : le canal Telegram candidat `iranwire` n'était pas celui d'IranWire (agrégateur « Khabarkhan » de
178 abonnés) ; retiré, IranWire est désormais lu par son flux RSS. **À vérifier sur le PC** :
`python collecte.py --only burkina24` (de même pour les 10 autres), puis dans « État des sources » que chaque flux
répond ; une semaine plus tard, relancer `python tools/couverture.py` : le rapport « 30 jours / moyenne » du Burkina
Faso doit remonter.

## Presse spécialisée cyber et santé : BleepingComputer, SecurityWeek, Outbreak News Today (v0.166, séance autonome du 21/12)

Trois flux restés « à faire » depuis le balayage du 20/12 (v0.159), repris par le connecteur générique `rss`
(robots.txt toujours respecté : une adresse interdite met la source de côté et la veille des sources la signale).
Flux vérifiés actifs le 21/12/2026 (derniers titres du 18 au 20/12) :

| Identifiant | Flux | Famille, bloc `verification` | Licence, cotation |
|---|---|---|---|
| `bleepingcomputer` | `www.bleepingcomputer.com/feed/` | cyber (Fil, `category: cyber`) ; recoupe The Record | titre + lien cités avec attribution, B |
| `securityweek` | `feeds.feedburner.com/securityweek` (flux officiel du site) | cyber (Fil) | titre + lien cités avec attribution, B |
| `outbreak_news_today` | `feeds.feedburner.com/OutbreakNewsToday` | santé : tri de la presse, preuves de `EPIDEMIE_DEPLACEMENTS` | titre, lien et chapeau cités avec attribution, C (petite rédaction, à recouper) |

Les deux flux cyber ne gardent que les titres d'incident (`keywords`, mêmes mots que The Record, plus « exploited » et
« extortion ») : les tutoriels et les correctifs mensuels n'entrent pas. Comme les autres sources cyber, ils vont au Fil
et ne confirment pas la chaîne `CYBER_CAMPAGNE` (seule la catégorie `cyber` de la presse la confirme). Outbreak News
Today passe par le tri de la presse avec `drop` (recherche, vaccins, autorisations, podcasts), comme le CIDRAP.
Écartés le 21/12 : Safety4Sea (pas de flux RSS propre), Splash247 (adresse du flux non vérifiable depuis le cloud),
CERT.br (flux d'actualités institutionnelles, sans alertes), Aviation Safety Network (abonnement). **À vérifier sur le
PC** : `python collecte.py --only bleepingcomputer` (de même pour `securityweek` et `outbreak_news_today`).

Réseaux : canal Telegram officiel du New Straits Times (`nstmalaysia`, Malaisie, cotation B, `candidate` : confirmé ou
mis en sommeil par le robot).

## Cyber : CERT nationaux et européen (v0.42)

Flux RSS / Atom lus par le connecteur générique `rss` en mode `"filter": "none"` (tout va dans le Fil, catégorie
`cyber`, sans position sur la carte), avec le pays de l'émetteur (`country`) et, pour les flux très fournis, un filtre
`keywords` sur le titre.

| Source | Flux | Ce qui est retenu | Licence |
|---|---|---|---|
| CERT-FR (ANSSI) | `/alerte/feed/` | toutes les alertes | Licence Ouverte |
| NCSC (Royaume-Uni) | `/api/1/services/v1/all-rss-feed.xml` | titres d'alerte, de menace, d'attaque ou de vulnérabilité (le flux mêle blog et guides) | Open Government Licence v3.0 |
| CERT-EU | `/publications/security-advisories-rss` | avis critiques ou élevés | contenu public, attribution |
| BSI CERT-Bund (Allemagne) | `wid.cert-bund.de/…/securityAdvisory/rss` | avis de niveau `[kritisch]` seulement (plusieurs dizaines d'avis par jour) | contenu public, attribution |
| JPCERT/CC (Japon) | `/english/rss/jpcert-en.rdf` | toutes les alertes | contenu public, attribution |
| Centre canadien pour la cybersécurité | `/webservice/en/rss/alerts` (Atom) | alertes `(ALaa-nnn)` seulement, pas les avis éditeurs `(AV…)` | Licence du gouvernement ouvert – Canada |

| ASD's ACSC (Australie), v0.49 | `cyber.gov.au/rss/alerts` | toutes les alertes (moins d'une par semaine : vulnérabilités critiques exploitées, campagnes visant l'Australie) ; le flux « advisories » (avis longs, quotidiens) n'est pas repris | © Commonwealth of Australia (ASD) : titre, lien et chapeau cités avec attribution (usage loyal), cotation A |
| HKCERT (Hong Kong), v0.49 | `hkcert.org/getrss/en/securitybulletin` (jeu de données DATA.GOV.HK) | bulletins dont le titre signale une exploitation active (`exploit`, `zero-day`, `in the wild`), un rançongiciel ou un risque « extremely high » ; le flux n'a pas de champ de gravité (champs `title`, `link`, `guid`, `pubDate`, `category`, `description`) | DATA.GOV.HK : réutilisation libre, commerciale ou non, selon ses conditions ; propriété du HKCERT, attribution ; cotation A |

Non retenus : CISA (le flux des avis refuse le robot), CSA de Singapour (pas de flux RSS public trouvé le 07/12),
NCSC de Nouvelle-Zélande (pages HTML seulement), CERT-In (Inde, pas de flux). ACSC et HKCERT, écartés en v0.42
(flux injoignables depuis le cloud, bulletins sans gravité), sont repris en v0.49 : le flux de l'ACSC publie toujours
(dernier article mi-novembre 2026 selon un agrégateur public) et le filtre de titres du HKCERT ne garde que
l'exploitation active. **À vérifier sur le PC** : `python collecte.py --only acsc_alerts` puis `--only hkcert_bulletins`.

Familles servies : **cyber**. Les alertes des CERT qui nomment un pays (`country` du flux) alimentent la variable
`alerte_cert_7j` de la chaîne `CYBER_CAMPAGNE` (v0.49) ; restées dans le Fil, elles ne peuvent pas confirmer la
prévision (seules les cyberattaques constatées sur la carte le peuvent : bloc `verification`, catégorie `cyber` et mots
en 15 langues).

## Réseaux géophysiques nationaux d'Asie-Pacifique : GeoNet et BMKG (v0.61, séance autonome du 09/12)

| Source | Connecteur | Ce qui est retenu | Licence |
|---|---|---|---|
| GeoNet (Nouvelle-Zélande : Earth Sciences New Zealand, NHC, LINZ, NEMA, MBIE) | `geonet` (`https://api.geonet.org.nz/volcano/val` et `/quake?MMI=5`, en-tête `Accept: application/vnd.geo+json;version=2`, sans clé) | niveau d'alerte volcanique officiel ≥ 2 (`min_level`) des 12 volcans surveillés : gravité 2 (agitation modérée à forte), 3 (éruption mineure), 4 (éruption modérée ou majeure), au moins 3 si le code couleur aviation est orange, 4 s'il est rouge ; date = première collecte où le volcan est à ce niveau (mémoire `geonet_val`, un niveau inchangé n'est pas un fait nouveau) ; séismes d'intensité ressentie MMI ≥ 5 (`min_mmi`) des 48 dernières heures, gravité selon l'intensité (5 → 2, 6 → 3, 7 et plus → 4) ou la magnitude si plus grave, solutions « deleted » écartées | CC BY 3.0 NZ (https://www.geonet.org.nz/policy) ; crédit : « GeoNet programme and its sponsors EQC/NHC, Earth Sciences New Zealand, LINZ, NEMA and MBIE » |
| BMKG (Indonésie : Badan Meteorologi, Klimatologi, dan Geofisika) | `bmkg` (`https://data.bmkg.go.id/DataMKG/TEWS/gempadirasakan.json`, sans clé) | 15 derniers séismes ressentis, M ≥ 3 (`min_magnitude`), 72 dernières heures ; intensités MMI par localité (« III - IV Garut, II Tasikmalaya ») dans le résumé ; gravité selon la plus forte intensité (V → 2, VI → 3, VII et plus → 4) ou la magnitude, + 1 si BMKG signale un potentiel de tsunami (étiquette `tsunami`) | données ouvertes BMKG (https://data.bmkg.go.id, https://www.bmkg.go.id/ketentuan-penggunaan) : citer « BMKG » comme source et afficher ce crédit |

API publiques de services de l'État, documentées pour la réutilisation : `robots=True` n'est pas demandé. Fiabilité « A »
et mesure directe (`quality.OFFICIAL` et `quality.SENSORS`, `corroborate.SENSORS`), comme l'USGS et l'EMSC.
Recoupement : un séisme vu aussi par l'USGS ou l'EMSC est fusionné en une fiche (`dedupe.py`, 100 km et 3 h, l'USGS
en tête) ; un article de presse sur un séisme ou une éruption est rattaché à la fiche GeoNet ou BMKG la plus proche
(`corroborate.sensor_check`). Gain mesuré par le test : un séisme modéré (M 3 à 4) ressenti en ville en Indonésie,
absent de l'USGS et de l'EMSC (seuil M 4), n'est plus marqué « non confirmé par les capteurs » quand la presse en parle.
Familles servies : **séismes, volcans** (aléas naturels). Vérification du Foresight : aucune chaîne ne prévoit encore
les séismes ou les éruptions. Ces fiches entrent dans le total d'incidents qui rend un pays « couvert »
(`foresight_verif`, 30 incidents en 30 jours) : sans effet pour l'Indonésie, déjà bien couverte par la presse, mais à
surveiller pour la Nouvelle-Zélande (des séismes ne prouvent pas que la presse locale couvre les autres risques).
Elles serviront la future chaîne « cendres volcaniques → aéroports » (code couleur aviation, aéroports à moins de
300 km) : un niveau d'alerte relevé ou un séisme ressenti y vaudra constat.
Limites connues : BMKG ne publie que les 15 derniers séismes ressentis (une collecte toutes les 30 minutes suffit) ;
l'heure du séisme sert d'identifiant (`bmkg-AAAAMMJJhhmmss`, UTC) ; GeoNet ne date pas les niveaux d'alerte, d'où la
mémoire du robot (une mémoire effacée redate les niveaux en cours au jour de la collecte).

## Sûreté maritime : NGA ASAM (v0.44, séance autonome du 04/12)

| Source | Connecteur | Ce qui est retenu | Licence |
|---|---|---|---|
| NGA Maritime Safety Information, « Anti-Shipping Activity Messages » | `nga_asam` (`/api/publications/asam?output=json`, 30 derniers jours, sans clé) | tous les incidents datés et positionnés ; une fiche par référence ASAM, à la position du navire ; catégorie `attack` (missile, drone, embarcation-suicide, explosion) ou `crime` (piraterie, vol, abordage, détournement, enlèvement) ; gravité 3 (détournement, enlèvement, victimes, navire touché), 1 (approche suspecte, tentative repoussée), 2 sinon ; « no injuries », « crew safe » ne comptent pas comme victimes | domaine public (œuvre du gouvernement fédéral américain, 17 U.S.C. § 105), source citée |

API documentée et publiée pour la réutilisation : `robots=True` n'est pas demandé. Pays : celui des eaux (frontières
terrestres élargies jusqu'à 1,5°, le pays cité par le bulletin l'emportant dans un détroit : mer Rouge, Malacca), sinon
le pays cité, sinon aucun (haute mer ; le lieu affiché est alors la zone NAVAREA). Les noms de mers (« Gulf of Guinea »)
ne valent pas un pays. Fiabilité « A » (`quality.OFFICIAL`, pas un capteur). Un jour sans heure est placé à midi UTC.
Vérification du Foresight : les fiches `crime` confirment `FLAMBEE_CRIMINALITE` (50 km : ports et mouillages des villes
côtières, Lagos, Douala, Port Harcourt…), les fiches `attack` `ESCALADE_VIOLENCE` (100 km : Hodeïda, Aden…), et toutes, par les mots du titre et du résumé
(« tanker », « vessel », « ship »…), `TRANSPORT_MENACE` (300 km), à côté des avis MARAD MSCI et ReCAAP ci-dessus : l'avis
alimente la prévision, l'incident ASAM la confirme ou l'infirme.
Limites connues : bulletins publiés avec quelques jours de retard ; l'API a répondu 503 aux machines de GitHub en
novembre 2026 selon un autre projet public : la source est alors mise en pause par `collecte.py` (3 échecs) et
reprend seule.
## Cyclones d'Asie, de l'océan Indien et de l'hémisphère Sud : JTWC (v0.58, séance autonome du 10/12)

| Source | Connecteur | Ce qui est retenu | Licence |
|---|---|---|---|
| Joint Typhoon Warning Center (Pearl Harbor, US Navy et US Air Force) | `jtwc` (`https://www.metoc.navy.mil/jtwc/rss/jtwc.rss`, sans clé, puis le texte de chaque avis `wpNNAAweb.txt`, `ioNNAAweb.txt`, `shNNAAweb.txt`) | cyclones des bassins W (Pacifique Nord-Ouest), A et B (mer d'Arabie, golfe du Bengale), S et P (océan Indien Sud, Pacifique Sud) ; une fiche par cyclone (`jtwc-<année>-<numéro>`, mise à jour à chaque avis, toutes les 6 h) ; position du centre, vent maximal soutenu sur une minute et déplacement lus dans l'avis ; gravité 2 (< 64 kt), 3 (≥ 64 kt : typhon, cyclone), 4 (≥ 96 kt, équivalent d'un ouragan majeur, ou « super typhon » sans vent lisible) ; 2 jours au plus ; zones « Invest » (numéros 90 à 99) et alertes de formation écartées ; bassins E et C laissés à la NOAA (`nhc_epac`, `nhc_cpac`) | domaine public (œuvre du gouvernement fédéral américain, 17 U.S.C. § 105) ; le JTWC précise que ses produits ne remplacent pas les avis officiels des services météo nationaux et qu'aucune caution n'est sous-entendue ; source citée « JTWC » |

Pays : celui du point (côte comprise, environ 25 km), sinon aucun ; le lieu affiché est alors le bassin (« Northwest
Pacific », « South Indian Ocean »). Fiabilité « A » et capteur officiel (`quality.OFFICIAL`, `quality.SENSORS`,
`corroborate.SENSORS`) : une fiche JTWC confirme un article de presse sur le même cyclone à moins de 900 km, comme la
NOAA. Recoupement : GDACS publie les mêmes cyclones à partir des mêmes avis ; les deux fiches sont rapprochées par
`dedupe.py` (famille `storm`, 400 km, 72 h). Vérification du Foresight : les fiches (catégorie `cyclone`, incidents
constatés) confirment ou infirment `TEMPETE_MONDE` (100 km) aux Philippines, à Taïwan, au Japon, au Vietnam, au
Bangladesh, en Birmanie, à Madagascar, au Mozambique, à La Réunion, en Nouvelle-Calédonie et à Fidji ; GDACS reste
exclu de cette vérification (il alimente la prévision), pas le JTWC.
Limites : une seule position par cyclone (la plus récente), si bien qu'un typhon passé près d'une ville puis éloigné
peut ne plus être à moins de 100 km d'elle au moment de la vérification (même limite que la NOAA ; piste : garder la
trace des positions) ; le texte des avis est lu à chaque collecte (1 requête par cyclone actif, 12 au plus). Adresse du
flux relevée le 10/12 dans des inventaires publics de sources (réponse 200 le 04/10/2026), non lue depuis le cloud de
développement ; format des avis (« WARNING POSITION », « MAX SUSTAINED WINDS ») conforme aux messages WTPN publiés.

## Avis aux voyageurs de l'Australie : Smartraveller (v0.41)

| Source | Connecteur | Ce qui est retenu | Licence |
|---|---|---|---|
| DFAT Smartraveller (gouvernement australien) | `au_advisories` (`https://www.smartraveller.gov.au/destinations-export`, export public annoncé sur la page « Resources », sans clé) | niveau général du pays (1 Exercise normal safety precautions, 2 Exercise a high degree of caution, 3 Reconsider your need to travel, 4 Do not travel), niveau le plus sévère des avis régionaux (`max`, `parts`), date et lien ; jamais le texte des avis | « latest Creative Commons Attribution licence » (CC BY 4.0) sauf armoiries, logos DFAT et Smartraveller ; crédit : « Department of Foreign Affairs and Trade's Smartraveller website, www.smartraveller.gov.au » |

Avis officiel : fiabilité A comme les cinq autres gouvernements (pas de cotation par fiche : `KIND = "advisories"`).
Le format de l'export n'est pas documenté et n'a pas pu être lu depuis le cloud de développement : la lecture est
tolérante (JSON en liste, enveloppe ou objets imbriqués, ou XML de vues Drupal ; pays par code ISO à 2 lettres ou par
nom ; niveau par phrase officielle de préférence, sinon nombre 1-4 d'un champ « level »). Dans le champ du niveau
général, la **première** phrase citée fait foi (« Exercise a high degree of caution in Thailand overall. Do not travel
to … » = 2, zones à 4) ; les textes libres (« latest update », résumé) sont ignorés, car ils citent souvent un autre
pays. Si rien n'est reconnu, la source lève « aucun avis reconnu » dans « État des sources ». Le serveur retient les
requêtes dont l'User-Agent contient une adresse web ou e-mail (constat d'un autre projet public, octobre 2026) : ne pas
en ajouter à `http.USER_AGENT` (un test le vérifie).
Usage dans le Foresight : la note pays (`niveaux`) et le Pulse reçus par les chaînes sécurité et politiques ; pas une
preuve de vérification (un avis n'est pas un incident), mais une hausse de niveau est un signal précurseur pour
`INSTABILITE_POLITIQUE` et `ESCALADE_VIOLENCE` dans le Pacifique (Nouvelle-Calédonie, Papouasie-Nouvelle-Guinée,
Salomon, Vanuatu), zone que les avis européens et nord-américains suivent peu.

## Cyclones du Pacifique central : NOAA CPHC (v0.50, séance autonome du 07/12)

| Source | Connecteur | Ce qui est retenu | Licence |
|---|---|---|---|
| NOAA Central Pacific Hurricane Center (Honolulu), bassin 140° O – 180° | `official_rss` (`nhc_cpac`, `https://www.nhc.noaa.gov/index-cp.xml`, sans clé) | « Public Advisory » et « Summary for » seulement (pas les « Outlook ») ; un cyclone = une fiche (option `group`, comme `nhc_epac`) ; position lue dans le texte (« LOCATION...16.4N 161.0W ») ; gravité 2, 3 (ouragan), 4 (ouragan majeur) ; 3 jours au plus | domaine public (NOAA, œuvre du gouvernement fédéral américain), source citée |

Nom court affiché « NOAA NHC » : le CPHC appartient au même réseau du National Weather Service ; ce nom garde la
cotation A (`quality.OFFICIAL`), le statut de capteur officiel (`quality.SENSORS`, `corroborate.SENSORS`) et la
traduction de la carte. Complète NHC Atlantique et Pacifique Est : Hawaï, Kiribati (îles de la Ligne), atolls du
Pacifique central, que GDACS couvre aussi mais avec un décalage. Vérification du Foresight : les fiches (catégorie
`cyclone`, incidents constatés, pas des vigilances) confirment ou infirment `TEMPETE_MONDE` (100 km) ; GDACS reste exclu
de cette vérification (il alimente la prévision), pas la NOAA. Adresse relevée le 07/12 dans l'index des flux de la
NOAA (`aboutrss.shtml`), non lue depuis le cloud de développement.

## Brésil : avis météo officiels de l'INMET (v0.53, séance autonome du 9 décembre 2026)

| Source | Connecteur | Ce qui est retenu | Licence |
|---|---|---|---|
| INMET – Instituto Nacional de Meteorologia (Brésil), autorité d'alerte enregistrée auprès de l'OMM | `inmet` (flux RSS public `https://apiprevmet3.inmet.gov.br/avisos/rss`, sans clé ; avis CAP complet au lien de chaque élément) | avis « Perigo » (orange, gravité 3) et « Grande Perigo » (rouge, gravité 4) en cours, hors annulations ; houle, vents côtiers, gelées et air sec au rouge seulement ; une fiche par avis | « Os dados coletados pelo Inmet são públicos e podem ser acessados gratuitamente » ([portail INMET](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet)) ; aucune licence écrite : attribution, titre, résumé et lien seulement |

Position : centre du polygone de l'avis CAP (au plus `cap_max` = 20 avis lus par collecte, 15 s chacun, dans un budget
de 40 s) ; à défaut, centre de l'État reconnu dans les noms de zones (mésorégions de l'IBGE : « Centro Goiano »,
« Sul/Sudoeste de Minas », « Noroeste Rio-grandense », gentilés compris) ; à défaut, centre du Brésil (précision
« pays »). Heures du flux : heure de Brasília (UTC−3). Flux de données publié pour la réutilisation : `robots=True`
n'est pas demandé (comme Meteoalarm, NWS, Vigicrues). Fiabilité A (`quality.OFFICIAL`, `SENSORS`).

Famille et vérification : météo (pluie et crue, tempête, chaleur, froid). C'est un **avis**, pas un constat : exclu des
preuves de vérification (`foresight_verif.WARNINGS`) et du rattachement de la presse (`dedupe.WARNINGS`). Il sert de
contexte aux chaînes mondiales « pluie et crue » et « tempête » au Brésil ; les dégâts constatés, eux, viennent de la
presse brésilienne du catalogue (17 médias, dont g1, Folha, GZH). Les chaînes reçoivent déjà les vigilances CAP du
monde entier par `cap_monde.py` (registre OMM) : `inmet` ajoute les fiches sur la carte (depuis la v0.108, `cap_carte` le fait pour tous les autres pays hors Europe et États-Unis).
Format non lu depuis le cloud de développement (accès refusé) : lecture tolérante (tableau HTML ou texte « Libellé :
valeur », dates « jj/mm/aaaa hh:mm » ou ISO, CAP 1.1 ou 1.2). Vérification en production : voir la PR.

## Sources hors connecteurs

Certaines données ne sont pas des événements et ont leur propre module, appelé par `collecte.py` :
`profiles.py`, `practical.py`, `agenda.py`, `reports.py`, `early_warning.py`, `country_detail.py`, `fcdo.py`,
`traffic.py`, `chains.py` (prévisions horaires Open-Meteo, API gratuite pour un usage non commercial, données CC BY 4.0,
300 points France par lots de 100, relues toutes les 3 h ; voir [FORESIGHT_CHAINES.md](FORESIGHT_CHAINES.md)),
`chains_monde.py` (v0.34 : 930 points hors de France, prévisions Open-Meteo par rotation, climat local NASA POWER),
`cap_monde.py` (vigilances officielles CAP de plus de 100 services nationaux, registre OMM SWIC, alertes publiques),
`aviation.py` (TAF mondiaux NOAA Aviation Weather Center et état des aéroports FAA, domaine public). Même règles : réseau via `http`, échec isolé, budget de temps, licence documentée en en-tête.

### Réfugiés et demandeurs d'asile du HCR, via HDX HAPI (v0.59, séance autonome du 11/12, 12 h)

Module `indicators.py` (indicateurs structurels par pays), pas un connecteur d'événements.
- **Source** : base de statistiques sur les populations réfugiées du HCR (« UNHCR Refugee Population Statistics
  Database », jeu HDX « Data on forcibly displaced populations and stateless persons (Global) »), servie par l'API HDX
  HAPI (`/api/v2/affected-people/refugees-persons-of-concern`). Tous les pays du monde, par couple pays d'origine →
  pays d'accueil ; chiffres de fin d'année (publiés vers juin de l'année suivante) et, quand le HCR les publie, de
  mi-année.
- **Licence** : Creative Commons Attribution 4.0 (conditions : https://www.unhcr.org/terms-use-datasets). Crédit
  exigé : « UNHCR Refugee Population Statistics Database », avec un lien vers la page des conditions ; interdiction de
  laisser croire que le HCR approuve l'usage ; nom et emblème du HCR exclus de la licence (le site ne les affiche pas).
  Même `app_identifier` HAPI que le PAM et l'alerte précoce (gratuit, pas un secret).
- **Lecture** : une fois par mois (les chiffres sont annuels ou semestriels), groupes `REF` (réfugiés), `ROC`
  (situation assimilée), `ASY` (demandeurs d'asile) et `OIP` (autres personnes ayant besoin d'une protection
  internationale), depuis le 1er janvier d'il y a trois ans ; au plus 40 pages de 10 000 lignes par groupe et 180 s au
  total. Les déplacés internes (`IDP`, déjà lus par subdivision dans l'alerte précoce) et les apatrides sont exclus.
  Seule la synthèse par pays est gardée (`data/indicators.json`, clé `unhcr`).
- **Calcul** : pour chaque case (origine, accueil, groupe, période), la ligne totale (sexe et âge « all ») ; à défaut
  la somme par sexe, à défaut la somme par tranche d'âge, jamais les deux (pas de double compte). Par pays : effectif
  de la période la plus récente (au plus 30 mois avant la collecte) comparé à la même date un an plus tôt, côté
  accueil (`hosted`) et côté origine (`origin`). Origine inconnue ou apatride : comptée à l'accueil seulement.
- **Signaux** : `refugee_influx` (« Afflux de réfugiés ») et `refugee_outflow` (« Départs de réfugiés en hausse »)
  dès 50 000 personnes et +25 % en un an. Famille « migrations, frontières » (axe A, rang 3) et précurseur des
  tendances humanitaires et politiques ; donnée annuelle, elle ne vérifie pas une prévision à 7 jours, mais elle
  confirme ou infirme a posteriori les tendances « déplacements de population » (`config/foresight/method.json`,
  indicateur désormais `auto: ind`).
- **Cotation** : A (agence des Nations unies, enregistrements et estimations des gouvernements et du HCR),
  information 2 (chiffres consolidés, révisés d'une année sur l'autre).

### Prix des marchés du PAM, via HDX HAPI (v0.57, séance autonome du 11/12)

Module `indicators.py` (indicateurs structurels par pays), pas un connecteur d'événements.
- **Source** : suivi des marchés du Programme alimentaire mondial (WFP VAM), diffusé par l'OCHA sur HDX et servi par
  l'API HDX HAPI (`/api/v2/food-security-nutrition-poverty/food-prices-market-monitor`). Environ 90 pays, surtout
  Afrique, Moyen-Orient, Asie du Sud et du Sud-Est, Amérique latine et Caraïbes ; prix mensuels par marché.
- **Licence** : Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO), jeu « Global WFP Food
  Prices » (https://data.humdata.org/dataset/global-wfp-food-prices). Crédit : « WFP – World Food Programme, via HDX
  HAPI (OCHA) ». API gratuite, sans compte ; elle demande un `app_identifier` (nom d'application et e-mail encodés, pas un
  secret) : celui de l'alerte précoce (`config/early_warning.json`, `hapi_app_identifier`) est réutilisé, la variable
  d'environnement `HDX_HAPI_APP_IDENTIFIER` le remplace si elle est définie.
- **Lecture** : une fois par semaine, prix de détail (`price_type=Retail`) des 16 derniers mois, deux paniers :
  céréales et tubercules (`cereals and tubers`) et carburants (catégorie `non-food`, produits dont le nom contient
  fuel, diesel, petrol, gasoline ou kerosene). Au plus 40 pages de 10 000 lignes et 180 s ; au-delà, la lecture est
  tronquée et le journal le dit. Seule la synthèse par pays est gardée (`data/indicators.json`, clé `wfp`).
- **Calcul** : une série = un marché, un produit, une unité, une monnaie ; dernier mois connu (au plus 4 mois avant la
  collecte) comparé au même mois un an plus tôt et trois mois plus tôt, en monnaie locale ; le pays reçoit la médiane
  des séries (au moins 3 pour les céréales, 2 pour les carburants), ce qui écarte les marchés isolés et les erreurs de
  saisie.
- **Signaux** : `food_prices` (« Flambée des prix alimentaires ») et `fuel_prices` (« Flambée des prix des
  carburants ») quand la médiane monte d'au moins 30 % sur 12 mois ou 20 % sur 3 mois. Dans les pays à très forte
  inflation (Soudan, Venezuela, Liban…), le signal double souvent « Inflation forte » : c'est attendu, les prix sont
  en monnaie locale.
- **Cotation** : A (organisation intergouvernementale, relevés de terrain), information 2 (médiane de nombreux marchés).
- **Famille de risque** : économie → troubles sociaux et politiques (vie chère, émeutes de la faim), insécurité
  alimentaire. **Vérification des chaînes** : aucune. C'est un précurseur (axe A du plan, « hausse brutale des prix +
  troubles récents → émeutes ») ; s'en servir pour confirmer une prévision de troubles serait circulaire. La future
  chaîne « Économie → troubles » utilisera ces signaux en entrée et la presse (catégorie `unrest`) pour se vérifier.
  **Fait le 14/12/2026 (v0.63)** : chaîne `VIE_CHERE_TROUBLES` (variables `prix_alim_12m`, `prix_alim_3m`,
  `prix_carbu_12m`, `prix_carbu_3m` = médianes `yoy` et `m3` ; voir `doc/FORESIGHT_APPRENTISSAGE.md`).
