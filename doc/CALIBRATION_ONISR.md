# Calibration des chaînes « route » sur les accidents corporels (ONISR)

*Généré le 02/12/2026 par `tools/calibrer_onisr.py` : années 2019 à 2025  255 673 accidents de métropole  épisode = au moins 2 accidents dans la condition  le même jour  dans le même département. Source : ONISR  data.gouv.fr (Licence Ouverte 2.0).*

| Condition | Chaîne concernée | Jours d'épisode | Départements | Accidents ce jour-là / jour normal (médiane) | Quartiles | Hausse mesurée |
|---|---|---|---|---|---|---|
| Chaussée verglacée | VERGLAS_AUTO | 113 | 45 | × 2,95 | × 2,01 à × 4,63 | +195 % |
| Neige ou grêle (chaussée enneigée) | VERGLAS_AUTO | 100 | 42 | × 2,92 | × 1,9 à × 4,36 | +192 % |
| Vent fort, tempête | TEMPETE_HAB (impact AUTO) | 58 | 31 | × 2,44 | × 1,66 à × 3,41 | +144 % |
| Brouillard, fumée | — | 179 | 55 | × 2,8 | × 2,05 à × 3,86 | +180 % |
| Pluie forte | CRUE_HAB (impact AUTO éventuel) | 877 | 77 | × 2,33 | × 1,68 à × 3,27 | +133 % |

**Lecture.** « × 2,1 » : un jour d'épisode compte 2,1 fois plus d'accidents corporels qu'un jour normal du même département et du même mois (moyenne des jours sans épisode, zéros compris).

**Limites.** Accidents corporels seulement : les sinistres matériels, sorties de route sans blessé et pannes, qui font l'essentiel des appels d'assistance, n'y sont pas. Par neige on roule moins : le nombre d'accidents corporels peut baisser alors que les appels de dépannage montent. Ordre de grandeur à confronter aux KPI réels des plateaux (suivi n° 74) avant de modifier une `hausse`.

- Chaussée verglacée, départements les plus fréquents : 93 (× 2,22, 9 j), 95 (× 2,68, 9 j), 92 (× 1,7, 8 j), 91 (× 2,73, 6 j), 94 (× 1,81, 6 j), 49 (× 4,53, 5 j), 59 (× 2,36, 5 j), 14 (× 2,48, 5 j)
- Neige ou grêle (chaussée enneigée), départements les plus fréquents : 93 (× 2,05, 7 j), 92 (× 1,48, 7 j), 75 (× 1,46, 7 j), 94 (× 1,72, 6 j), 01 (× 4,47, 5 j), 69 (× 2,34, 5 j), 42 (× 4,33, 4 j), 91 (× 3,21, 4 j)
- Vent fort, tempête, départements les plus fréquents : 13 (× 1,83, 7 j), 75 (× 1,51, 5 j), 83 (× 2,4, 5 j), 69 (× 1,66, 5 j), 29 (× 2,58, 3 j), 50 (× 3,54, 3 j)
- Brouillard, fumée, départements les plus fréquents : 77 (× 2,83, 13 j), 60 (× 4,04, 10 j), 69 (× 1,49, 10 j), 33 (× 2,09, 9 j), 91 (× 1,99, 6 j), 93 (× 1,8, 6 j), 74 (× 3,23, 5 j), 35 (× 2,44, 5 j)
- Pluie forte, départements les plus fréquents : 75 (× 1,8, 94 j), 93 (× 1,96, 72 j), 33 (× 2,07, 56 j), 94 (× 1,78, 54 j), 92 (× 1,98, 47 j), 69 (× 1,93, 45 j), 91 (× 2,07, 45 j), 13 (× 1,69, 35 j)
