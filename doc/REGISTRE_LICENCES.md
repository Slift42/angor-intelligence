# Registre des licences (usage commercial)

Fichier régénéré par `python -m veille.licences` ; ne pas le modifier à la main. Décisions et services : `config/licences.json`. Aide à la décision, pas un avis juridique.

- Sources actives : oui : 30 · à demander : 124 · non : 1
- Services : oui : 12 · à demander : 4 · non : 1

Mode commercial (`config/settings.json` → `commercial_mode`) : `false` ne coupe rien ; `true` coupe les sources « non » ; `"strict"` coupe aussi les « à demander ».

## Services (hors sources.json)

| Usage commercial | Nom | Licence | Pourquoi | À faire |
|---|---|---|---|---|
| **non** | Open-Meteo – prévisions des chaînes de risque (France et monde) | Données CC BY 4.0 ; API gratuite réservée à l'usage non commercial | l'API gratuite exclut l'usage commercial | Souscrire l'offre commerciale d'Open-Meteo avant la vente (ou passer à une autre source de prévisions) : décision de Stef |
| **à demander** | Esri (fonds de carte satellite) – fond de carte « satellite » du site | Conditions d'utilisation des fonds de carte Esri (ArcGIS) | usage commercial soumis aux conditions Esri (compte ArcGIS, attribution) | Vérifier les conditions Esri ou garder seulement OpenFreeMap dans l'offre payante |
| **à demander** | FMI (données) – indicateurs économiques des pays | Conditions du FMI | conditions de réutilisation commerciale à relire | Relire les conditions du FMI (imf.org/external/terms.htm) |
| **à demander** | HCR (statistiques des réfugiés) – déplacements de population | Conditions du HCR | licence des jeux de données à confirmer | Vérifier la licence de l'API du HCR |
| **à demander** | OMM – Severe Weather Information Centre – alertes météo mondiales | Conditions de l'OMM (contenus des services météo nationaux) | contenus des services nationaux, conditions variables | Relire les conditions de l'OMM |
| **oui** | API Claude (Anthropic) – classement et synthèses par l'IA | Conditions commerciales d'Anthropic (contrat de service) | service payant à l'usage, sous contrat |  |
| **oui** | Banque centrale européenne (API de données) – taux de change | Réutilisation permise en citant la source | mention « Source : BCE » |  |
| **oui** | Banque mondiale (API) – indicateurs pays | CC BY 4.0 | attribution requise |  |
| **oui** | FAA NAS Status – état des aéroports américains | Domaine public (gouvernement des États-Unis) |  |  |
| **oui** | GeoNames – géocodage des lieux | CC BY 4.0 | attribution requise |  |
| **oui** | HDX HAPI (OCHA) – prix du PAM – chaîne « vie chère » | Licence propre à chaque jeu (PAM : CC BY IGO 3.0) | prix du PAM sous CC BY IGO, attribution requise ; vérifier tout autre jeu ajouté |  |
| **oui** | NASA FIRMS et POWER – feux actifs, climatologie | Données de la NASA, sans restriction d'usage | citer la NASA |  |
| **oui** | NOAA Aviation Weather Center – météo aéronautique | Domaine public (gouvernement des États-Unis) |  |  |
| **oui** | Nager.Date – jours fériés de l'agenda | API publique gratuite, code libre (MIT) | service gratuit sans garantie |  |
| **oui** | OpenFreeMap – fond de carte principal du site | Service gratuit, données OpenStreetMap (ODbL) | usage commercial permis, attribution « © OpenStreetMap » obligatoire |  |
| **oui** | REST Countries – données de référence des pays | Logiciel libre (MPL 2.0), données publiques |  |  |
| **oui** | Wikidata – données de référence des pays | CC0 |  |  |

## Sources actives

| Usage commercial | Nom | Licence | Pourquoi | À faire |
|---|---|---|---|---|
| **non** | Cloudflare Radar – coupures d'internet et leur cause | CC BY-NC 4.0 (données de l'API Cloudflare Radar), attribution « Cloudflare Radar », usage non commercial | CC BY-NC 4.0 : usage non commercial seulement | Demander une licence commerciale à Cloudflare, ou retirer la source avant la vente |
| **à demander** | 20 Minutes | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Actualite.cd (RDC) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Africa CDC – épidémies en Afrique | Contenu public d'Africa CDC (Union africaine), cité avec attribution ; titre et lien seulement | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | Africanews (EN) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Africanews (FR) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Al Jazeera | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Al-Monitor (Moyen-Orient) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Amwaj.media (Iran, Irak, Golfe) | Titre + lien + chapeau du flux public (Amwaj.media, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Asharq Al-Awsat (EN) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | BBC News Русская служба | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | BBC News – UK | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | BBC World | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | BBC – Business | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | BSI CERT-Bund (Allemagne) – vulnérabilités critiques | Contenu public du BSI, cité avec attribution | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | Bamada.net (Mali) | Titre + lien + chapeau du flux public (Bamada.net, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | BleepingComputer – cyberattaques et fuites de données | Titre + lien (BleepingComputer, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Bluesky – comptes publics | Titre + lien (réseaux sociaux, non vérifié) | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Burkina24 (Burkina Faso) | Titre + lien + chapeau du flux public (Burkina24, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | CERT-EU – avis de sécurité (institutions de l'UE) | Contenu public de CERT-EU, cité avec attribution | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | CIDRAP – choléra | © Regents of the University of Minnesota (CIDRAP) : titre, lien et chapeau du flux RSS public cités avec attribution (usage loyal, aucune reproduction du texte) ; robots.txt respecté | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | CIDRAP – dengue | © Regents of the University of Minnesota (CIDRAP) : titre, lien et chapeau du flux RSS public cités avec attribution (usage loyal, aucune reproduction du texte) ; robots.txt respecté | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | CIDRAP – fièvres hémorragiques | © Regents of the University of Minnesota (CIDRAP) : titre, lien et chapeau du flux RSS public cités avec attribution (usage loyal, aucune reproduction du texte) ; robots.txt respecté | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | CIDRAP – mpox | © Regents of the University of Minnesota (CIDRAP) : titre, lien et chapeau du flux RSS public cités avec attribution (usage loyal, aucune reproduction du texte) ; robots.txt respecté | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | Caasimada (Somalie, somali) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | DNA – Dernières Nouvelles d'Alsace | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | DVB – Democratic Voice of Burma (EN) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Daily Express (Pakistan, ourdou) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Daily Nation (Kenya) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Dawn (Pakistan) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Deutsche Welle | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | EASA – bulletins de zone de conflit (CZIB) | EASA – reproduction autorisée avec mention de la source (easa.europa.eu/en/copyright-disclaimer) | licence non renseignée ou non reconnue |  |
| **à demander** | EASA – bulletins de zone de conflit (espaces aériens à éviter) | Contenu public de l'EASA, réutilisation avec attribution (© EASA) | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | ECDC – Epidemiological updates | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | El Comercio (Pérou) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | El Nacional (Venezuela) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | El Tiempo (Colombie) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Enab Baladi (Syrie, EN) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Etilaatroz (Afghanistan, persan) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Euronews | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | FDD's Long War Journal – djihadisme et insurrections | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Faso7 (Burkina Faso) | Titre + lien + chapeau du flux public (Faso7, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Flux des médias de référence (RSS propres, robots.txt respecté) | Titre + lien + chapeau publié par le média | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | France 24 (EN) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | France 24 (FR) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Franceinfo | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | GDACS | Attribution | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | Google News – presse locale (~140 pays) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Hürriyet Daily News (Turquie) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | INMET – avis météo orange et rouge (Brésil) | Données publiques et gratuites de l'INMET (Instituto Nacional de Meteorologia, Brésil), citées avec attribution ; titre, résumé et lien seulement | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | IODA – coupures d'internet (Georgia Tech) | Données publiques de recherche, attribution (IODA, Georgia Tech Internet Intelligence Lab) | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | InSight Crime – crime organisé (Amérique latine, EN) | Titre + lien (InSight Crime, cité avec attribution) | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | InSight Crime – crimen organizado (ES) | Titre + lien (InSight Crime, cité avec attribution) | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Infobae | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Inquirer (Philippines) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Interfax (Russie) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Iran International (EN) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Iran International (persan) | Titre + lien + chapeau du flux public (Iran International, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | IranWire (EN) | Titre + lien + chapeau du flux public (IranWire, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | JPCERT/CC (Japon) – alertes | Contenu public de JPCERT/CC, cité avec attribution | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | Japan Times | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Jeune Afrique | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Journal du Mali | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | KabulNow (Afghanistan) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Kathmandu Post (Népal) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Khaama Press (Afghanistan) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Kurdistan24 (Irak) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Kyiv Post | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | L'Est Républicain | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | La Nación (Argentine) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Le Dauphiné Libéré (Isère) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Le Monde – International | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Le Parisien | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Le Pays (Burkina Faso) | Titre + lien + chapeau du flux public (Éditions Le Pays, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Le Progrès (Rhône) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Lefaso.net (Burkina Faso) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Libreinfo.net (Burkina Faso, enquête) | Titre + lien + chapeau du flux public (Libreinfo.net, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Mali Tribune | Titre + lien + chapeau du flux public (Mali Tribune, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Mastodon – comptes publics | Titre + lien (réseaux sociaux, non vérifié) | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Mediazona | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Meduza (EN, indépendant) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Meduza (RU, indépendant) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | MercoPress (Amérique du Sud) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Meteoalarm – vigilances Europe | EUMETNET Meteoalarm – attribution requise | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | Middle East Eye | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Minute.bf (Burkina Faso) | Titre + lien + chapeau du flux public (Minute.bf, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Myanmar Now | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Médias de référence (217 pays, ≈ 1 800 titres, mots-clés dans 56 langues) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | New York Times – World | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Novaya Gazeta Europe (EN) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | OC Media (Caucase) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | OPS / PAHO – alertes épidémiologiques (Amériques) | Contenu public de l'OPS (PAHO/WHO), cité avec attribution ; titre et lien seulement | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | Outbreak News Today – épidémies dans le monde | Titre + lien + chapeau du flux public (Outbreak News Today, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Premium Times (Nigeria) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Prensa Libre (Guatemala) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | RFI – Afrique | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Radio Okapi (RDC, ONU) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | ReCAAP ISC – alertes de piraterie en Asie | Contenu public du ReCAAP ISC, cité avec attribution | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | Sahelien.com (Mali, Niger, Burkina Faso) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | SecurityWeek – incidents de cybersécurité | Titre + lien (SecurityWeek, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Sky News – UK | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Smithsonian GVP – activité volcanique hebdomadaire | Smithsonian Institution – citer la source | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | Studio Kalangou (Niger, Fondation Hirondelle) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Studio Tamani (Mali) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Studio Yafa – Fondation Hirondelle (Burkina Faso) | Titre + lien + chapeau du flux public (Studio Yafa, Fondation Hirondelle, cité avec attribution ; aucun texte d'article repris) ; robots.txt respecté | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Sudan War Monitor | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Telegram – canaux publics | Titre + lien (réseaux sociaux, non vérifié) | réseaux sociaux, non vérifiés : titres repris de chaînes publiques | Garder hors des offres payantes tant que ce n'est pas clarifié |
| **à demander** | The Defense Post – conflits et terrorisme | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | The Economist – International | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | The Hindu (Inde) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | The Maritime Executive – actualité maritime | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | The Moscow Times | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | The National (Émirats) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | The New Humanitarian | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | The Record (Recorded Future News) – cyberattaques | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Ukrainska Pravda (EN) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Ukrinform (EN) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Vigilances CAP du monde (registre OMM) – orange et rouge | Vigilances officielles publiées pour diffusion par chaque service national (registre OMM SWIC 3.0) ; attribution au service émetteur | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | WHO | Attribution | conditions muettes ou floues pour un usage payant : demander à l'éditeur ou à un juriste |  |
| **à demander** | Wakat Séra (Burkina Faso) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Wazema (Éthiopie, amharique) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | YouTube – chaînes d'information | Titre + lien (vidéos publiques, API YouTube Data) | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | Zitamar News (Mozambique) | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | allAfrica – dernières dépêches | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **à demander** | gCaptain – sûreté et accidents maritimes | Titre + lien | titres et liens de presse : très courts extraits, a priori hors droit voisin des éditeurs (art. L218-2 CPI), mais à faire confirmer avant la vente |  |
| **oui** | Ambassades des États-Unis – alertes de sécurité (manifestations, menaces, couvre-feux) | Domaine public (gouvernement des États-Unis) ; titre, lien et résumé court | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | Auswärtiges Amt (DE) | Données ouvertes du gouvernement fédéral allemand | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | BMKG (Indonésie) – séismes ressentis | Données ouvertes BMKG : citer « BMKG » comme source et afficher ce crédit (data.bmkg.go.id) | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | Bison Futé – événements graves sur le réseau routier national | Licence Ouverte / Open Licence (Etalab) – attribuer « Bison Futé » | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | CERT-FR (alertes) | Licence Ouverte | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | CISA – vulnérabilités exploitées (KEV) | Domaine public (CISA) | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | Canada | Licence du gouvernement ouvert | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | Centre canadien pour la cybersécurité – alertes | Licence du gouvernement ouvert – Canada | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | Copernicus EMS – cartographie d'urgence | Copernicus – citer la source | politique de données Copernicus : accès libre, complet et gratuit, y compris commercial, avec attribution |  |
| **oui** | Département d'État US – communiqués | Domaine public | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | EMSC – séismes (Centre sismologique euro-méditerranéen) | CC BY 4.0 – citer l'EMSC | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | FAA – interdictions et avis de vol (zones de conflit, États-Unis) | Domaine public (gouvernement des États-Unis, Federal Aviation Administration) | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | FCDO (UK) | Open Government Licence v3.0 | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | GDELT | Libre (citer GDELT) | GDELT annonce un usage libre et sans restriction, y compris commercial, en citant le projet |  |
| **oui** | GeoNet (Nouvelle-Zélande) – alertes volcaniques et séismes ressentis | CC BY 3.0 NZ – citer « GeoNet programme and its sponsors EQC/NHC, Earth Sciences New Zealand, LINZ, NEMA and MBIE » | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | HKCERT (Hong Kong) – bulletins de sécurité | DATA.GOV.HK : réutilisation libre, commerciale ou non, selon ses conditions d'utilisation ; propriété du HKCERT, cité avec attribution | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | MEAE (France) | diplomatie.gouv.fr – citer la source | informations publiques de l'État, réutilisables en citant la source (CRPA, art. L321-1 et suivants) |  |
| **oui** | NASA EONET | Domaine public | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | NCSC (Royaume-Uni) – actualités et alertes | Open Government Licence v3.0 (NCSC, Royaume-Uni) | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | NOAA CPHC – Pacifique central | Domaine public (NOAA) | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | NOAA NHC – Atlantique | Domaine public (NOAA) | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | NOAA NHC – Pacifique Est | Domaine public (NOAA) | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | NTWC – alertes tsunami (Amérique du Nord) | Domaine public (NOAA) | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | NWS – alertes météo (États-Unis) | Domaine public (NOAA/NWS) | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | PTWC – alertes tsunami (Pacifique, Caraïbes) | Domaine public (NOAA) | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | UK FCDO – communiqués | Open Government Licence | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | US State Dept | Domaine public | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | USGS | Domaine public | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | Vigicrues – vigilance crues France (orange et rouge) | Licence Ouverte / Open Licence (Etalab) – attribuer « Vigicrues » | licence ouverte ou domaine public (attribution à respecter) |  |
| **oui** | Wikipédia – Current events | CC BY-SA 4.0 – titre et lien de la source citée, attribution Wikipédia | licence ouverte ou domaine public (attribution à respecter) |  |
