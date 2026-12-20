"""Veille Sûreté – moteur de collecte, de normalisation et de scoring.

Organisation :
- config.py      : lecture de config/*.json et du fichier .env (clés d'API)
- http.py        : accès réseau commun (délais, relances, authentification)
- model.py       : format d'événement standard et taxonomie (catégories, gravités)
- geo.py         : pays, point-dans-polygone, distances
- connectors/    : un fichier par source (gratuites aujourd'hui, payantes demain)
- dedupe.py      : fusion des doublons entre sources
- risk.py        : note de risque pays (1 Minimal → 5 Extrême)
- pulse.py       : indice de stabilité « Pulse » (0-100), tendance et causes
- quality.py     : validations de l'analyste (config/verified.json) et cotation de l'Amirauté (A1-F6)
- source_watch.py : veille des sources (jamais réussies, en échec, vides, muettes) → « État des sources », message du lundi
- notify.py      : alertes Telegram / e-mail, point quotidien, alertes Pulse
- brief_mail.py  : « Mon briefing » par e-mail, chaque matin ou chaque lundi, aux comptes volontaires
- crises.py      : chronologies de crise (incidents liés sur plusieurs jours)
- agenda.py      : jours fériés, élections, fêtes religieuses, échéances de l'analyste
- llm.py         : socle IA commun (budget, cache, tâches activables)
- reports.py     : agrégateur de rapports (think tanks, OI, ONG) → onglet Rapports
- early_warning.py : alerte précoce mondiale par subdivision (niveau le plus fin des tendances) → docs/data/early_warning*
- indicators.py  : indicateurs structurels par pays (FMI, Banque mondiale, BCE, prix des marchés du PAM) → fiches pays des tendances
- foresight.py   : tendances de risques par région et par pays → onglet Tendances · alerte précoce
- fcdo.py        : texte détaillé des conseils FCDO par rubrique (rapport pays)
- country_detail.py : villes, aéroports, secours, santé par pays → docs/data/country/<ISO>.js
- legal.py       : informations légales (config/legal.json → docs/data/legal.js)
- providers.py   : annuaire des prestataires (inscrits + repérés par Angor) → docs/data/providers.js
- accounts.py    : signe de vie envoyé à la base des comptes Supabase (évite sa mise en pause)
- jeu_test.py    : fiches relues à la main (config/jeu_test.csv) : tirage, mesure mensuelle → page Fiabilité mesurée
- publish.py     : historique local et fichiers lus par la carte
- radar/         : Health & Security Radar hebdomadaire (radar.py, robot du lundi) : paquet de la semaine, rédaction et
                   contrôle par IA, PDF, Word, envoi par e-mail
"""

__version__ = "0.164"
