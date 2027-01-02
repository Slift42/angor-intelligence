# Calibration de la chaîne « crue » sur les arrêtés de catastrophe naturelle

*Calculé le 02/01/2027 (`tools/calibrer_crues.js`) : 36 départements, 2020 à 2024, 352 événements « Inondations » (au moins 3 communes
reconnues pour un même jour de début). Sources : arrêtés de catastrophe naturelle par commune (data.gouv.fr, Licence Ouverte 2.0) ;
pluie horaire Open-Meteo (archive ERA5) à la préfecture.*

La chaîne CRUE_HAB demande deux critères sur trois : pluie sur 24 h, pluie sur 72 h, intensité horaire maximale. Le tableau multiplie
ces trois seuils (40 mm, 60 mm et 15 mm/h) par un même facteur.

| Facteur | Seuils 24 h / 72 h / 1 h | Épisodes par an et par département | Épisodes suivis d'une inondation reconnue | Inondations vues |
|---|---|---|---|---|
| × 0,6 | 24 / 36 mm / 9 mm/h | 3,8 | 11 % | 26 % |
| × 0,8 | 32 / 48 mm / 12 mm/h | 1,5 | 19 % | 19 % |
| × 1 | 40 / 60 mm / 15 mm/h | 0,7 | 29 % | 12 % |
| × 1,25 | 50 / 75 mm / 19 mm/h | 0,3 | 35 % | 6 % |
| × 1,5 (ancienne pré-alerte) | 60 / 90 mm / 22 mm/h | 0,1 | 36 % | 3 % |

**Décision (v0.227).** La pré-alerte se déclenchait vers × 1,5 : elle ne voyait que 3 inondations reconnues sur 100. À × 1, elle est
un peu moins souvent juste (29 % contre 36 %) et en voit quatre fois plus. Les seuils passent donc à 24 → 56 mm (24 h), 36 → 84 mm
(72 h) et 9 → 21 mm/h : « à surveiller » vers × 0,8, « pré-alerte » vers × 1. Les critères de vigilance ne changent pas.

**Par climat, à × 1.** Méditerranée et vallée du Rhône : 29 % d'épisodes justes, 35 % des inondations vues. Ailleurs : 29 % et 6 %.

**Limites.** La pluie en un seul point du département ne suffit pas : même au meilleur réglage, la plupart des inondations n'y
laissent pas de trace nette (orage local, crue venue de l'amont, sols saturés). Vigicrues et la vigilance restent le signal principal.
Un arrêté peut manquer pour une inondation réelle : les taux d'épisodes justes sont des minimums. ERA5 lisse les orages courts.

**Feux.** La base publique BDIFF interdit aux robots l'adresse de son export (robots.txt) : il faut le télécharger à la main
(bdiff.agriculture.gouv.fr, dates, puis « Télécharger : CSV ») et le déposer dans la conversation. Le calcul n'est donc pas fait.
