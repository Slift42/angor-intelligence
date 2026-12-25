/* Angor Coordination – infobulles « ⓘ » à côté de chaque champ à remplir (v0.132), pour le back-office et la Coordination.
   Le texte de chaque bulle est rangé ici, sous le libellé français exact du champ (étiquette, titre de menu, titre de
   section, en-tête d'une colonne qui contient des cases à remplir). Les étiquettes sont repérées après chaque affichage
   (MutationObserver) : rien à changer dans les gabarits. En anglais, le libellé peut déjà être traduit : on retrouve la
   clé par la traduction (window.AngorTr), et la bulle est traduite de la même façon. Une seule bulle flottante, placée
   dans la fenêtre ouverte s'il y en a une (couche supérieure), sinon dans la page ; survol, focus clavier ou appui. */
(function () {
  'use strict';
  const TIPS = {
    // ---------------------------------------------------------------- back-office : organisation
    'Nom': "Le nom de l'organisation (ou de l'élément) tel qu'il apparaît dans les écrans, les e-mails et les rapports.",
    'Préfixe des dossiers': "Début du numéro de chaque dossier ouvert dans la Coordination (ex. PERT → PERT-2026-001). 2 à 8 lettres, sans espace.",
    'Préfixe des dossiers (2 à 8 lettres)': "Début du numéro de chaque dossier ouvert dans la Coordination (ex. PERT → PERT-2026-001). 2 à 8 lettres, sans espace.",
    'Familles de perturbations (une par ligne)': "Les grandes catégories de perturbations de votre activité (ex. « Demande · météo », « Capacité · panne téléphonie »). Chaque dossier en porte une : c'est ce qui permet à Angor d'apprendre, famille par famille, la hausse réelle d'activité.",
    'Pays suivis dans la veille Angor': "Les régions et pays dont les événements de la carte Angor vous sont proposés comme signaux et comptent comme indices pour l'anticipation. Cocher une région couvre tous ses pays. Les pays des zones de vos plateaux s'y ajoutent automatiquement.",
    'Régions puis pays': "Cochez des régions Angor entières et/ou des pays un par un ; la recherche trouve les deux. Aucune case cochée : partout pour un plateau, la France seule pour l'organisation.",
    'Gravité minimale des événements proposés': "Seuls les événements de la carte au moins aussi graves sont proposés comme signaux (1 faible à 4 critique). Plus le seuil est haut, moins il y a de bruit.",
    'Rappel affiché en tête du fil de discussion': "Un court message permanent en haut du fil de chaque dossier : règle de conduite, numéro d'astreinte, consigne de confidentialité…",
    'Anticipation automatique': "Coché, le robot d'Angor évalue vos scénarios toutes les 30 minutes et, en cas de pré-alerte, crée un signal et prévient les listes de diffusion. Décoché, rien n'est créé ni envoyé : vous consultez l'onglet Anticipation vous-même.",
    'Liste de diffusion générale (une adresse par ligne)': "Ces adresses reçoivent toutes les pré-alertes, quel que soit le plateau (cellule de crise, direction des opérations…). Adresses professionnelles uniquement.",
    'Langue des e-mails': "Langue des e-mails de pré-alerte envoyés à cette liste. Les noms de risques et d'indicateurs sont traduits ; les titres d'articles restent dans leur langue.",
    'Paramétrage type': "Crée en un clic des plateaux, leviers, rôles RACI et scénarios d'exemple, à adapter ensuite. Rien d'existant n'est remplacé.",
    'Partager les rapports hors Angor': "Crée un lien de lecture seule vers les Rapports & Analytics pour quelqu'un sans compte (direction, client). Il ne montre que des compteurs, jamais de commentaire ni de nom, et se révoque à tout moment.",
    'Nom du lien (pour vous y retrouver)': "Un nom pour reconnaître ce lien dans la liste (ex. « Direction régionale ») ; la personne qui l'ouvre ne le voit pas.",
    // ---------------------------------------------------------------- membres
    'Ajouter un membre': "Donne accès à la Coordination à une personne qui a déjà un compte Angor validé. Elle ne voit que les dossiers et réglages de cette organisation.",
    'Adresse e-mail du compte': "L'adresse avec laquelle la personne se connecte à Angor. Si elle n'a pas encore de compte, elle doit d'abord en créer un et le faire valider.",
    'Rôle': "Ce que la personne peut faire : Lecteur (consulter), Agent (écrire dans le fil), Superviseur (qualifier les signaux, changer l'état de son plateau), Coordinateur (tous les plateaux), Administrateur des opérations (back-office).",
    'Fonction': "Son poste réel (ex. « Superviseur Habitation »). C'est cette fonction que la matrice RACI désigne, pas la personne : la RACI reste juste quand quelqu'un change de poste.",
    'Fonction affichée (utilisée par la RACI)': "Son poste réel (ex. « Superviseur Habitation »). C'est cette fonction que la matrice RACI désigne, pas la personne : la RACI reste juste quand quelqu'un change de poste.",
    'Adresse qui recevra les alertes des 4 plateaux': "Une seule adresse pour les quatre plateaux de démonstration (pré-alertes et alertes événements). Vous pourrez ensuite donner à chaque plateau ses propres adresses dans sa fenêtre « Paramétrer ».",
    'Plateaux suivis': "Les plateaux dont la personne s'occupe : un superviseur ne peut agir que sur ceux-là. Aucun coché : tous les plateaux.",
    // ---------------------------------------------------------------- plateaux
    "Plateaux et ce qu'ils reçoivent": "Vos équipes (plateaux d'appels, cellules). Chacune a ses adresses, ses risques suivis, ses zones et ses seuils, réglés dans sa fenêtre « Paramétrer ».",
    'Nom du plateau': "Le nom lisible de l'équipe, utilisé dans les e-mails et les rapports (ex. « Habitation Sud-Ouest »).",
    'Code (2 à 12 caractères)': "Identifiant court et unique du plateau (ex. HAB). Il sert dans l'import des KPI (colonne « plateau ») et dans les rapports ; évitez de le changer ensuite.",
    'Code': "Identifiant court et unique (lettres, chiffres). Il sert dans les imports et les rapports ; évitez de le changer ensuite.",
    'Plateau actif': "Décoché, le plateau ne reçoit plus rien et disparaît des choix, mais son historique est gardé.",
    'Qui reçoit les pré-alertes': "Les adresses du plateau ne reçoivent que les pré-alertes qui correspondent à ses risques suivis et à ses zones. La liste générale, elle, reçoit tout.",
    'Adresses e-mail (une par ligne)': "Adresses professionnelles qui recevront les pré-alertes de ce plateau, avec des boutons de retour (utile, déjà su, pas pertinent) qui alimentent les rapports.",
    'Risques suivis par ce plateau': "Automatique : le plateau reçoit les pré-alertes de pics d'appels qui annoncent un impact sur lui. Choisis : il suit des bundles, des familles et/ou des risques Angor (attaque, feu de forêt, inondation…) et reçoit les pré-alertes et, si vous l'activez, les alertes événements qui s'y rapportent.",
    'Ensembles de risques': "Des groupes de risques nommés et réutilisables (ex. « Météo et climat »), créés dans l'onglet Risques & bundles. Modifier un bundle met à jour tous les plateaux qui l'utilisent.",
    'Hausse de la demande': "Risques qui font monter le nombre d'appels : tempête, crue, neige, canicule, grands départs, grèves, crise à l'étranger…",
    'Baisse de nos moyens': "Risques qui réduisent notre capacité à répondre : prestataires défaillants, panne téléphonie ou informatique, épidémie chez les agents.",
    'Chaînes de risque (conditions réunies au même lieu)': "Scénarios composés : la pré-alerte ne part que si plusieurs conditions sont prévues au même endroit (ex. vent fort + zone habitée dense → habitation).",
    'Zones couvertes': "Les régions et pays dont le plateau s'occupe. Aucune zone : partout. Les pays choisis s'ajoutent aux pays suivis par l'organisation.",
    'Régions': "Les 17 grandes régions du monde d'Angor (ex. Europe de l'Ouest). Choisir une région revient à choisir tous ses pays.",
    'Pays': "Pays couverts, en plus des régions. Tapez le début du nom pour filtrer la liste.",
    'Capacité et seuils KPI du plateau': "Les chiffres qui permettent de chiffrer un pic annoncé et de déclencher l'alerte KPI du plateau quand ses indicateurs se dégradent.",
    'Capacité normale (appels traités / 30 min)': "Le nombre d'appels que le plateau traite en une demi-heure quand tout va bien. Sert à estimer le manque d'agents face au pic annoncé (« manque ≈ 36 appels / 30 min »).",
    'Métier du plateau': "L'activité du centre (ex. HAB pour l'habitation). Plusieurs plateaux peuvent partager un métier : chacun reçoit alors les hausses prévues pour ce métier, dans ses propres zones.",
    'Taux de réponse minimal (%)': "En dessous de ce pourcentage d'appels décrochés sur une demi-heure, le plateau passe en alerte KPI.",
    'Attente moyenne maximale (s)': "Au-delà de ce temps d'attente moyen avant décroché (en secondes), le plateau passe en alerte KPI.",
    'Abandon maximal (%)': "Au-delà de ce pourcentage d'appelants qui raccrochent avant d'être servis, le plateau passe en alerte KPI.",
    'Ensembles de risques réutilisables': "Créez une fois un groupe de risques (ex. « Mobilité et voyage ») et attribuez-le à plusieurs plateaux, quelle que soit leur zone.",
    "Nom de l'ensemble": "Un nom court et parlant, visible dans la fenêtre des plateaux et dans la liste (ex. « Météo et climat »).",
    'Description (facultative)': "Ce que couvre l'ensemble et pour qui, pour que vos collègues choisissent le bon.",
    "Risques de l'ensemble": "Cochez les risques du catalogue de l'organisation qui font partie de cet ensemble.",
    'Plateaux': "Les plateaux concernés : cochez-en autant que nécessaire.",
    "Bundles de risques": "Des groupes réutilisables de familles et de risques (ex. « Voyageurs à l'étranger »), créés dans l'onglet Risques & bundles. Modifier un bundle met à jour tous les plateaux qui l'utilisent.",
    "Familles de risques": "Des risques de même nature regroupés : les 6 familles Angor (Sécurité & conflits, Catastrophes naturelles…) et celles que votre organisation a créées.",
    "Risques un par un": "Les risques de la matrice Angor, à cocher individuellement. Passez la souris sur le « i » d'un risque pour voir ce qu'il couvre ; la recherche trouve aussi les mots de la description (ex. « incendie »).",
    "Nom du bundle": "Un nom court et parlant, visible dans la fenêtre des plateaux (ex. « Continuité d'activité »).",
    "Nom de la famille": "Un nom qui dit ce que la famille regroupe (ex. « Risques industriels »).",
    "Risques de la famille": "Cochez les risques Angor qui forment cette famille. Un risque peut appartenir à plusieurs familles.",
    "Contenu du bundle": "Des familles entières et/ou des risques choisis un par un : le bundle couvre leur union, sans doublon.",
    "Qui reçoit les alertes": "Les adresses du plateau ne reçoivent que les alertes qui correspondent à ses risques suivis et à ses zones. La liste générale, elle, reçoit toutes les pré-alertes.",
    'Gravité minimale des alertes événements': "Seuls les événements au moins aussi graves déclenchent un e-mail au plateau. « Élevée et plus » évite le bruit ; « Modérée et plus » convient à un plateau qui couvre une petite zone.",
    'Alertes événements': "Coché, le plateau reçoit un e-mail à chaque nouvel événement de la carte Angor d'un risque qu'il suit, dans ses zones, au-dessus du seuil de gravité. Il apparaît aussi dans les signaux à trier.",
    "Plateaux qui l'utilisent": "Les plateaux cochés suivent cet ensemble (en plus de leurs autres choix). Décocher un plateau le lui retire.",
    // ---------------------------------------------------------------- leviers, RACI, scénarios
    "Leviers d'action": "Les actions possibles face à un pic : renfort d'agents, débordement vers un autre plateau, message d'attente, report des rappels… Elles sont proposées dans les dossiers selon l'état.",
    'Levier': "Le nom de l'action, tel qu'il apparaît dans les dossiers (ex. « Renfort d'agents de l'équipe du soir »).",
    'Gain / 30 min': "Combien d'appels en plus ce levier permet de traiter par demi-heure. Sert à proposer les leviers qui couvrent le manque estimé.",
    'À partir de': "L'état minimal du dossier à partir duquel le levier est proposé (B surveillance, C perturbation, D incident, E crise).",
    'Qui fait quoi (matrice RACI)': "Pour chaque état (B à E) et chaque étape, quelle fonction exécute (R), valide (A), est consultée (C) ou informée (I). Elle s'affiche dans chaque dossier.",
    'R · exécute': "La fonction qui fait l'étape.",
    'A · valide': "La fonction qui décide et assume l'étape (une seule de préférence).",
    'C · consulté': "Les fonctions dont l'avis est demandé avant d'agir.",
    'I · informé': "Les fonctions prévenues une fois l'étape faite.",
    "Scénarios d'anticipation (pics d'appels)": "Les scénarios d'anticipation : chacun additionne des indices faibles (vigilances, annonces, agenda, hausse d'appels). Quand le total atteint le seuil, c'est la pré-alerte.",
    "Famille des dossiers (sert à l'apprentissage)": "La famille de perturbation de ce scénario. Angor compare ensuite la hausse annoncée à la hausse réellement mesurée dans les dossiers de cette famille.",
    'Horizon (heures)': "Jusqu'à combien d'heures à l'avance le scénario regarde les indices (48 h = ce qui est prévu dans les deux jours).",
    'Seuil de pré-alerte': "Total des poids des indices présents à partir duquel la pré-alerte part. Un seul indice met « à surveiller » ; plusieurs indices convergents déclenchent la pré-alerte.",
    'Effet du scénario': "Hausse de la demande (plus d'appels) ou baisse de nos moyens (moins de capacité) : change le calcul de l'impact sur les plateaux.",
    'Indicateur': "Le nom de l'indice tel qu'il apparaîtra dans la pré-alerte (ex. « Vigilance orange vent »).",
    'Source': "D'où vient l'information : événements de la carte, actualités, agenda (grèves, vacances), signaux internes, KPI d'un plateau, chaîne de risque…",
    'Nature': "Prévision (annoncée pour plus tard) ou constat (déjà en cours). Une prévision donne de l'avance.",
    'Catégories': "Les catégories d'événements Angor qui comptent pour cet indice (ex. storm, flood, strike).",
    'Mots': "Mots-clés cherchés dans les titres, séparés par des virgules ; un seul suffit.",
    'Zone': "Où l'indice doit se produire : dans les pays suivis, à l'étranger ou partout.",
    'Grav. min.': "Gravité minimale de l'événement pour compter (1 à 4).",
    'Poids': "Ce que vaut l'indice dans le total : 1 pour un indice faible, 2 ou plus pour un indice fort.",
    'Calibrer sur votre historique': "Importez des épisodes passés connus pour qu'Angor apprenne tout de suite la hausse réelle d'appels par famille et par plateau.",
    'Une ligne par épisode : debut;fin;famille;plateaux;titre': "Ex. 2026-02-10 06:00;2026-02-11 20:00;Demande · tempête;HAB AUTO;Tempête Ciarán. Dates en heure de votre ordinateur.",
    // ---------------------------------------------------------------- KPI
    'Importer les indicateurs des plateaux (CSV)': "Les chiffres d'activité de vos plateaux par demi-heure, exportés de votre outil de téléphonie. Ils mesurent l'impact réel des pré-alertes et apprennent les hausses.",
    'Colonnes (plateau et debut obligatoires)': "plateau = code du plateau (ex. HAB) ; debut = début de la demi-heure ; puis reçus, traités, capacité, taux de réponse, attente moyenne, taux d'abandon, file. Téléchargez le modèle CSV.",
    // ---------------------------------------------------------------- Coordination : signaux et dossiers
    'Nouveau signal': "Notez ce que vous observez ou ce qu'on vous annonce, même faible : il sera qualifié ensuite (ignoré, surveillé, ou transformé en dossier).",
    'Ce qui se passe': "Le fait, en une phrase précise : quoi, où, depuis quand (ex. « Hausse des appels dégât des eaux sur la Gironde depuis 7 h »).",
    'Lieu ou zone': "Ville, département ou zone concernée ; jamais d'adresse ni de nom de personne.",
    'Dimension': "Demande : plus d'appels que d'habitude. Capacité : moins de moyens pour répondre. Combinée : les deux à la fois.",
    'Début attendu': "Pour une prévision : quand l'effet doit commencer. Sert à mesurer ensuite l'avance prise.",
    'Famille': "La famille de perturbation (réglée dans les Réglages). C'est elle qui permet d'apprendre la hausse réelle, famille par famille.",
    'Plateau impacté': "Le plateau qui risque de subir le pic ou la baisse de moyens.",
    'Plateau': "Le plateau concerné par cette ligne ou ce dossier.",
    'Ouvrir un dossier': "Transforme le signal en dossier suivi : état, responsable, leviers, fil de discussion et bilan à la clôture.",
    'Responsable (fonction)': "La fonction qui pilote le dossier (ex. « Superviseur du plateau »), plutôt qu'un nom.",
    'Périmètre': "Ce qui est concerné : zone, clients, prestations.",
    "Changer l'état": "B surveillance, C perturbation, D incident, E crise. Chaque changement est tracé avec son motif et l'heure.",
    'Motif (obligatoire, tracé)': "Pourquoi l'état change, en une phrase : il reste dans l'historique du dossier et dans le bilan.",
    'Résumé de clôture (au moins 10 caractères : situation finale, leviers levés, enseignements)': "Ce qu'il faut retenir : situation finale, leviers utilisés et levés, ce qui a marché ou pas. Il nourrit le bilan et l'apprentissage.",
    'Qualification': "Décidez du sort du signal : ignorer, garder en surveillance (état B) ou ouvrir un dossier.",
    'Recalage des seuils': "Propositions de seuils de pré-alerte plus justes, calculées sur vos bilans. Rien ne change tant que vous ne les appliquez pas.",
    'Point de situation': "Un résumé daté de la situation du dossier, à diffuser (copie ou e-mail).",
  };
  const norm = s => String(s || '').replace(/\s+/g, ' ').trim();
  const tr = s => (window.AngorTr && window.AngorLang === 'en') ? window.AngorTr(s) : s;
  let REV = null, revLang = null;
  function keyFor(text) {
    const t = norm(text);
    if (TIPS[t]) return t;
    if (!window.AngorTr) return null;
    if (!REV || revLang !== window.AngorLang) { REV = {}; revLang = window.AngorLang; Object.keys(TIPS).forEach(k => { REV[norm(window.AngorTr(k))] = k; }); }
    return REV[t] || null;
  }
  const ownText = el => { for (const n of el.childNodes) if (n.nodeType === 3 && n.textContent.trim()) return n; return null; };
  const SEL = 'label.f, .ms-l, h2, h3, label.desks, summary > strong, th, [data-tip-key]';   // [data-tip-key] : bulle désignée (ex. risk:storm)
  let seq = 0;
  function decorate(root) {
    (root.querySelectorAll ? root : document).querySelectorAll(SEL).forEach(el => {
      if (el.dataset.tipDone) return;
      if (el.tagName === 'TH') { const tb = el.closest('table'); if (!tb || !tb.querySelector('tbody input, tbody select, tbody textarea')) return; }
      const n = ownText(el); if (!n) return;
      const k = el.dataset.tipKey || keyFor(n.textContent); if (!k) return;
      el.dataset.tipDone = '1';
      // v0.149 : une seule bulle par intitulé dans l'onglet (ou la fenêtre) : les 17 scénarios répétaient les mêmes 15 bulles
      const scope = el.closest('dialog') || el.closest('#body') || document;
      if (scope.querySelector(`.tip[data-tip="${CSS.escape(k)}"]`)) return;
      const b = document.createElement('span');
      b.className = 'tip'; b.tabIndex = 0; b.setAttribute('role', 'button'); b.dataset.tip = k; b.id = 'tip' + (++seq);
      b.setAttribute('aria-label', tr('Aide') + ' : ' + norm(n.textContent)); b.textContent = 'i';
      if (el.matches('label.f')) {   // étiquette en grille : le texte et la bulle restent sur la même ligne
        const w = document.createElement('span'); w.className = 'tip-l'; n.replaceWith(w); w.append(n, b);
      } else n.after(b);
    });
  }
  // une seule bulle, dans la fenêtre ouverte (couche supérieure) ou la page
  let bubble = null, owner = null;
  function show(b) {
    hide();
    const host = b.closest('dialog') || document.body;
    bubble = document.createElement('div'); bubble.className = 'tip-b'; bubble.setAttribute('role', 'tooltip'); bubble.id = b.id + '-b';
    const key = b.dataset.tip;   // v0.134 : « risk:<id> » = description du risque Angor, déjà dans la langue choisie
    bubble.textContent = key.startsWith('risk:') && window.AngorRisks ? window.AngorRisks.desc(key.slice(5)) : tr(TIPS[key] || ''); host.appendChild(bubble);
    b.setAttribute('aria-describedby', bubble.id); owner = b;
    const r = b.getBoundingClientRect(), w = Math.min(320, window.innerWidth - 24);
    bubble.style.width = w + 'px';
    const left = Math.max(12, Math.min(r.left + r.width / 2 - w / 2, window.innerWidth - w - 12));
    const h = bubble.offsetHeight, top = r.bottom + 8 + h > window.innerHeight - 8 ? r.top - h - 8 : r.bottom + 8;
    bubble.style.left = left + 'px'; bubble.style.top = Math.max(8, top) + 'px';
  }
  function hide() { if (bubble) bubble.remove(); if (owner) owner.removeAttribute('aria-describedby'); bubble = owner = null; }
  const tipOf = ev => ev.target && ev.target.closest && ev.target.closest('.tip');
  document.addEventListener('mouseover', ev => { const b = tipOf(ev); if (b && b !== owner) show(b); });
  document.addEventListener('mouseout', ev => { const b = tipOf(ev); if (b && b === owner && !b.contains(ev.relatedTarget)) hide(); });
  document.addEventListener('focusin', ev => { const b = tipOf(ev); if (b) show(b); });
  document.addEventListener('focusout', ev => { if (tipOf(ev)) hide(); });
  // un appui (téléphone) ouvre ou ferme la bulle sans cocher la case, ouvrir le menu ou donner le focus au champ
  document.addEventListener('click', ev => { const b = tipOf(ev); if (b) { ev.preventDefault(); ev.stopPropagation(); if (owner === b) hide(); else show(b); } else if (bubble) hide(); }, true);
  document.addEventListener('keydown', ev => { const b = tipOf(ev); if (ev.key === 'Escape' && bubble) { hide(); if (b) ev.stopPropagation(); } else if (b && (ev.key === 'Enter' || ev.key === ' ')) { ev.preventDefault(); owner === b ? hide() : show(b); } }, true);
  window.addEventListener('scroll', hide, true);
  let pending = false;
  new MutationObserver(() => { if (pending) return; pending = true; requestAnimationFrame(() => { pending = false; decorate(document); }); })
    .observe(document.documentElement, { childList: true, subtree: true });
  document.addEventListener('DOMContentLoaded', () => decorate(document));
  window.AngorTips = { TIPS, decorate, keyFor };
})();
