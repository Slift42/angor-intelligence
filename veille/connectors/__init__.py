"""Registre des connecteurs.

Chaque connecteur est un module qui expose :
    KIND  = "events"      → fetch() renvoie une liste d'événements au format standard
          | "advisories"  → fetch() renvoie {iso2: {"level": 1..4, "label": ..., "url": ...}}
    fetch(cfg, ctx)       → cfg = bloc de la source dans config/sources.json
                            ctx = Context (pays, état persistant, journal)

Pour ajouter une source : créer un module ici, l'ajouter à REGISTRY,
puis déclarer la source dans config/sources.json (avec "enabled": true).
"""
from . import (acled, alertes_officielles, alertswiss, au_advisories, bison_fute, bmkg, ca_advisories, cap_carte, cems, cisa_kev, cloudflare_radar, de_advisories, de_mowas, dgac_survol, easa_czib, embassy_alerts,
               emsc, eonet, faa_restrictions, fr_advisories, gdacs, gdelt_events, geonet, gnews, ifrc_go, inmet, ioda, jma_quake, jsonapi, jtwc, marad_msci,
               meteoalarm, nga_asam, nl_alert, nws, official_rss, outlet_feeds, outlets, paho_alerts, prefectures, recaap_alerts, reliefweb,
               bluesky, mastodon, rss, sigmet_cendres, telegram, tw_cdc, wikipedia_events, youtube, uk_advisories, uk_floods, us_advisories, usgs, vigicrues, who_don)

REGISTRY = {
    "usgs": usgs,
    "emsc": emsc,      # 2e réseau sismologique mondial (recoupement USGS, v0.25)
    "geonet": geonet,  # Nouvelle-Zélande : niveaux d'alerte volcanique et séismes ressentis (GeoNet, v0.61)
    "bmkg": bmkg,      # Indonésie : séismes ressentis et intensité par localité (BMKG, v0.61)
    "gdacs": gdacs,
    "eonet": eonet,
    "gdelt_events": gdelt_events,
    "who_don": who_don,
    "ioda": ioda,              # coupures d'internet par pays, mesurées (Georgia Tech, v0.36)
    "cloudflare_radar": cloudflare_radar,  # coupures d'internet et leur cause (Cloudflare Radar, clé gratuite, v0.41)
    "easa_czib": easa_czib,    # espaces aériens à éviter : bulletins de zone de conflit de l'EASA (v0.39)
    "faa_restrictions": faa_restrictions,  # espaces aériens interdits ou déconseillés par la FAA (v0.43)
    "dgac_survol": dgac_survol,  # France : restrictions de survol des zones de conflit, pays par pays (v0.231)
    "alertes_officielles": alertes_officielles,  # alertes d'un État à sa population, relayées par son agence (v0.231)
    "marad_msci": marad_msci,  # routes maritimes menacées : avis MSCI de la MARAD (v0.39)
    "recaap_alerts": recaap_alerts,  # piraterie en Asie : alertes du ReCAAP ISC (v0.40)
    "paho_alerts": paho_alerts,      # santé, Amériques : alertes épidémiologiques de l'OPS / PAHO (v0.40)
    "tw_cdc": tw_cdc,                # santé, monde : veille internationale et avis aux voyageurs du CDC de Taïwan (v0.51)
    "nws": nws,                # alertes météo officielles États-Unis (Severe/Extreme)
    "meteoalarm": meteoalarm,  # vigilances orange/rouge des services météo européens
    "sigmet_cendres": sigmet_cendres,  # monde : nuages de cendres volcaniques signalés à l'aviation (v0.204)
    "uk_floods": uk_floods,    # Angleterre : avis de crue et de submersion avec contour (v0.204)
    "de_mowas": de_mowas,      # Allemagne : alertes de la protection civile, NINA (v0.204)
    "jma_quake": jma_quake,    # Japon : intensité ressentie des séismes, par commune (v0.207)
    "nl_alert": nl_alert,      # Pays-Bas : alertes envoyées sur les téléphones (v0.207)
    "alertswiss": alertswiss,  # Suisse : alertes de la protection de la population (v0.207)
    "ifrc_go": ifrc_go,        # monde : bilans chiffrés des rapports de terrain Croix-Rouge / Croissant-Rouge (v0.203)
    "cems": cems,              # monde : contours et dégâts mesurés par satellite (Copernicus EMS, v0.203)
    "inmet": inmet,            # Brésil : avis météo orange/rouge de l'INMET (séance autonome du 09/12/2026)
    "vigicrues": vigicrues,    # France : vigilance crues orange/rouge par tronçon (Lot 2, v0.31)
    "bison_fute": bison_fute,  # France : accidents et fermetures graves sur le réseau routier national (Lot 2, v0.31)
    "prefectures": prefectures,  # France : interdictions, évacuations, fermetures décidées par les préfectures (v0.226)
    "cisa_kev": cisa_kev,      # vulnérabilités activement exploitées (CISA) → fil cyber
    "us_advisories": us_advisories,
    "ca_advisories": ca_advisories,
    "fr_advisories": fr_advisories,  # MEAE – Conseils aux voyageurs (France)
    "uk_advisories": uk_advisories,  # FCDO – Foreign travel advice (Royaume-Uni)
    "de_advisories": de_advisories,  # Auswärtiges Amt – Reise- und Sicherheitshinweise (Allemagne)
    "au_advisories": au_advisories,  # DFAT Smartraveller (Australie), v0.41
    "embassy_alerts": embassy_alerts,  # v0.159 : alertes de sécurité des ambassades des États-Unis, pays par pays
    "official_rss": official_rss,    # bulletins officiels RSS/Atom (NOAA NHC, GVP, Copernicus EMS, tsunamis…)
    "gnews": gnews,      # presse locale de ~110 pays via Google News (rotation)
    "outlets": outlets,  # médias de référence par pays (≈ 200 pays), via Google News
    "outlet_feeds": outlet_feeds,  # flux RSS propres des médias du catalogue (v0.28 : remplace Google News)
    "rss": rss,          # générique : flux RSS/Atom gratuits ou sous abonnement
    "telegram": telegram,  # canaux Telegram publics (aperçu t.me/s/…)
    "bluesky": bluesky,    # v0.96 : comptes Bluesky publics (API publique, sans compte)
    "mastodon": mastodon,  # v0.97 : comptes Mastodon publics (flux RSS de chaque compte)
    "youtube": youtube,    # v0.97 : chaînes d'information YouTube (API officielle, clé gratuite YOUTUBE_API_KEY)
    "wikipedia_events": wikipedia_events,   # v0.97 : Wikipédia « Current events » (faits sourcés du jour)
    "cap_carte": cap_carte,                 # v0.108 : vigilances CAP du monde (OMM) orange et rouge sur la carte
    "reliefweb": reliefweb,  # ONU OCHA – rapports humanitaires par pays (nom d'application requis)
    "jsonapi": jsonapi,  # générique : API JSON authentifiée (sources payantes)
    "acled": acled,      # exemple de source sous licence (désactivée par défaut)
    "nga_asam": nga_asam,  # sûreté maritime mondiale : piraterie, abordages, attaques de navires (NGA)
    "jtwc": jtwc,          # cyclones du Pacifique Nord-Ouest, de l'océan Indien et de l'hémisphère Sud (JTWC, v0.58)
}


class Context:
    def __init__(self, countries, state, log, now):
        self.countries = countries
        self.state = state      # dictionnaire persistant entre deux exécutions
        self.log = log
        self.now = now          # datetime UTC de l'exécution
        self.news = []          # articles sans coordonnées → « Fil d'actualité »
        self.advisories = {}    # avis aux voyageurs connus {source: {iso2: {...}}}
        self.purge = []         # préfixes d'identifiants à effacer de l'historique
        self.press = []         # titres de presse à analyser (sûreté)
        self.econ = []          # titres de presse économique
        self.prefetch = {}      # flux RSS déjà téléchargés (en parallèle) : url → réponse ou exception
