/* Angor Intelligence – « Fiabilité mesurée » (v0.82, plan qualité P0 n° 7).
   Lit docs/data/fiabilite.js (window.VS_FIAB, écrit par veille/fiabilite.py à chaque relecture des chaînes de risque) :
   sur 60 jours, ce que les chaînes ont vu venir, leurs fausses alertes et les incidents graves non anticipés, chaîne par
   chaîne, erreurs comprises ; puis le jeu de test relu à la main (v0.84, champ jeu_test). Réservé aux comptes validés (coffre) tant que Stef ne l'a pas rendu public. */
(function () {
  'use strict';
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  try { const th = JSON.parse(localStorage.getItem('vs-theme')); if (th) document.documentElement.dataset.theme = th; } catch (e) { /* */ }
  const T = s => (window.AngorTr ? window.AngorTr(s) : s);
  const main = $('#main');
  const pct = v => v == null ? '—' : Math.round(v * 100) + ' %';
  const day = d => d ? new Date(d).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' }) : '';
  const color = v => v == null ? 'var(--line)' : v >= 0.6 ? '#3C7A57' : v >= 0.4 ? '#B8862F' : '#A8322A';
  const bar = v => `<span class="bar"><i style="width:${v == null ? 0 : Math.round(Math.max(0, Math.min(1, v)) * 100)}%;background:${color(v)}"></i></span>${esc(pct(v))}`;
  const kpi = (n, l) => `<div class="kpi"><div class="n">${esc(n)}</div><div class="l">${esc(T(l))}</div></div>`;

  // jeu de test relu à la main (veille/jeu_test.py) : taux avec leur marge, règles du jour, derniers écarts
  const GAP = { tri: 'tri', categorie: 'catégorie', gravite: 'gravité', pays: 'pays', lieu: 'lieu' };
  const shade = v => v >= 0.85 ? '#3C7A57' : v >= 0.7 ? '#B8862F' : '#A8322A';   // plus exigeant que pour une prévision
  const SORT = { true: 'à publier', false: 'à écarter' };
  function rate(label, m, inverse) {
    if (!m || m.taux == null) return `<tr><td>${esc(T(label))}</td><td>—</td><td></td><td></td></tr>`;
    const tint = inverse ? 1 - m.taux : m.taux;
    return `<tr><td>${esc(T(label))}</td><td><span class="bar"><i style="width:${Math.round(m.taux * 100)}%;background:${shade(tint)}"></i></span>${esc(pct(m.taux))}</td>
      <td class="num">${m.ok} / ${m.n}</td><td class="num">${esc(pct(m.bas))} – ${esc(pct(m.haut))}</td></tr>`;
  }
  const gapValue = (g, v) => g.type === 'tri' ? T(SORT[v]) : g.type === 'categorie' ? T(CAT[v] || v) : g.type === 'lieu' ? T(v || '—') : String(v || '—');
  const CAT = { armed_conflict: 'Conflit armé', attack: 'Attaque', terrorism: 'Terrorisme', crime: 'Criminalité', unrest: 'Troubles civils',
    political: 'Crise politique', earthquake: 'Séisme', cyclone: 'Cyclone', storm: 'Tempête', flood: 'Inondation', wildfire: 'Feu de forêt',
    volcano: 'Volcan', drought: 'Sécheresse', landslide: 'Glissement de terrain', extreme_temp: 'Température extrême', health: 'Épidémie',
    cyber: 'Cyber', infrastructure: 'Infrastructure', diplomatic: 'Diplomatie', other: 'Autre' };
  function testSet(J) {
    if (!J) return '';
    const head = `<h2>${esc(T('Fiches relues à la main'))}</h2>`;
    if (!J.mesure) {
      return `<div class="card" id="jeu-test">${head}<p class="empty">${esc(T('Relecture en cours, trop tôt pour conclure. Fiches relues :'))} ${J.n} / ${J.min}</p></div>`;
    }
    const p = J.publie || {}, r = J.regles || {};
    const table = rows => `<div class="scroll"><table class="fb"><thead><tr><th>${esc(T('Mesure'))}</th><th>${esc(T('Taux'))}</th><th class="num">${esc(T('Fiches'))}</th><th class="num">${esc(T('Marge à 95 %'))}</th></tr></thead><tbody>${rows}</tbody></table></div>`;
    const months = (J.historique || []).slice(-12);
    const trend = months.length > 1 ? `<p class="hint">${esc(T('Tri juste, mois par mois :'))} ${months.map(h => `${esc(h.mois)} : <b>${esc(pct(h.tri))}</b>`).join(' · ')}</p>` : '';
    const gaps = (J.erreurs || []).map(e => `<li><div class="t" translate="no">${esc(AngorLoc(e.titre).slice(0, 140))}</div>
      <div class="s">${(e.ecarts || []).map(g => `${esc(T(GAP[g.type] || g.type))} : <span>${esc(gapValue(g, g.angor))}</span> → <b>${esc(gapValue(g, g.relu))}</b>`).join(' · ')}</div></li>`).join('');
    return `<div class="card" id="jeu-test">${head}
      <p class="hint">${esc(T('Fiches variées (pays, langues, familles, sources) jugées une à une par un analyste. Elles sont choisies pour leur variété, pas au hasard : ces taux ne sont pas ceux de l’ensemble des fiches. Nombre de fiches relues :'))} ${J.n}</p>
      ${J.recul ? `<div class="msg warn">${esc(T('Le tri recule par rapport au mois précédent, sur les mêmes fiches.'))}</div>` : ''}
      <h3>${esc(T('Telles qu’Angor les a publiées'))}</h3>
      ${table(rate('Publiées à raison', p.tri) + rate('Écartées à tort', p.ecartees_a_tort, true) + rate('Bonne catégorie', p.categorie) + rate('Bonne gravité', p.gravite) + rate('Bon pays', p.pays) + rate('Lieu juste', p.lieu))}
      <p class="hint">${esc(T('Gravité surestimée :'))} ${p.gravite_haute || 0} · ${esc(T('sous-estimée :'))} ${p.gravite_basse || 0}</p>
      <h3>${esc(T('Avec les règles de tri du jour (sans IA)'))}</h3>
      ${table(rate('Tri juste', r.tri) + rate('Bonne catégorie', r.categorie) + rate('Bonne gravité', r.gravite))}${trend}
      ${gaps ? `<h3>${esc(T('Exemples d’écarts (Angor → analyste)'))}</h3><ul class="ex">${gaps}</ul>` : ''}</div>`;
  }

  // v0.208 : qualité des fiches publiées, jour par jour (veille/qualite_fiches.py)
  function qualityCard(Q) {
    if (!Q || !Q.n) return '';
    const H = (Q.historique || []).slice(-30), w = 300, h = 60;
    const curve = (k, label) => { const v = H.filter(x => x[k] != null); if (v.length < 2) return '';
      return `<figure class="q-fig"><figcaption>${esc(T(label))} <b>${esc(pct(v[v.length - 1][k]))}</b></figcaption><svg class="spark" viewBox="-2 -2 ${w + 4} ${h + 4}" preserveAspectRatio="none" role="img" aria-label="${esc(T(label))}"><polyline points="${v.map((x, i) => Math.round(i * w / (v.length - 1)) + ',' + Math.round(h - x[k] * h)).join(' ')}" fill="none" stroke="currentColor" stroke-width="2" vector-effect="non-scaling-stroke"/><line x1="0" x2="${w}" y1="${h}" y2="${h}" stroke="var(--line, #ccc)" vector-effect="non-scaling-stroke"/></svg><span class="hint">${esc(day(v[0].jour))} → ${esc(day(v[v.length - 1].jour))} · 0 – 100 %</span></figure>`; };
    const figs = curve('recoupees', 'Recoupées') + curve('graves', 'Graves recoupées') + curve('chiffrees', 'Avec un bilan');
    return `<div class="card" id="qualite"><h2>${esc(T('Qualité des fiches'))}</h2>
      <p class="hint">${esc(T('Incidents tirés de la presse sur 7 jours. Une fiche est recoupée quand deux sources indépendantes au moins racontent le même fait ; la reprise d’un même titre ne compte pas.'))}</p>
      <div class="kpis">${kpi(pct(Q.recoupees), 'recoupées par 2 sources ou plus')}${kpi(pct(Q.graves_recoupees), 'des fiches graves recoupées')}${kpi(pct(Q.chiffrees), 'avec un bilan chiffré')}${kpi(Q.divergentes ?? 0, 'bilans où les sources divergent')}${kpi(pct(Q.ville), 'placées à la ville')}${kpi(Q.reunies ?? 0, 'doublons réunis')}</div>
      ${figs ? `<div class="q-figs">${figs}</div>` : `<p class="hint">${esc(T('La courbe jour par jour apparaîtra à partir du deuxième jour de mesure.'))}</p>`}</div>`;
  }

  // v0.99 (P0 n° 12) : part des incidents placés au centre du pays, faute de ville reconnue (veille/geoloc.py)
  function geoCard(G) {
    if (!G || !G.total) return '';
    const hist = (G.historique || []).filter(h => h.part != null).slice(-30);
    const max = Math.max(0.1, ...hist.map(x => x.part)) * 1.15, w = 300, h = 60;
    const pts = hist.map((x, i) => `${hist.length > 1 ? Math.round(i * w / (hist.length - 1)) : 0},${Math.round(h - x.part / max * h)}`).join(' ');
    const spark = hist.length > 1 ? `<svg class="spark" viewBox="-2 -2 ${w + 4} ${h + 4}" preserveAspectRatio="none" role="img" aria-label="${esc(T('Part des incidents placés au pays seul, jour par jour'))}"><polyline points="${pts}" fill="none" stroke="currentColor" stroke-width="2" vector-effect="non-scaling-stroke"/><line x1="0" x2="${w}" y1="${h}" y2="${h}" stroke="var(--line, #ccc)" vector-effect="non-scaling-stroke"/></svg>
      <p class="hint">${esc(day(hist[0].jour))} → ${esc(day(hist[hist.length - 1].jour))} · 0 – ${esc(pct(max))} · ${esc(T('plus bas, c’est mieux'))}</p>` : '';
    const top = (items, label) => items && items.length ? `<p class="hint">${esc(T(label))} ${items.map(([k, n]) => `<span translate="no">${esc(k)}</span> (${n})`).join(' · ')}</p>` : '';
    return `<div class="card" id="geoloc"><h2>${esc(T('Précision des lieux'))}</h2>
      <p class="hint">${esc(T('Un incident placé au centre du pays, faute de ville reconnue dans l’article, ne peut déclencher aucune alerte de site. Part de ces fiches parmi les incidents affichés sur 7 jours (phénomènes naturels exclus : ils arrivent avec leurs coordonnées).'))}</p>
      <div class="kpis">${kpi(pct(G.part), 'placés au pays seul')}${kpi(`${G.pays_seul} / ${G.total}`, 'incidents concernés')}${kpi(G.par_article ?? 0, 'précisés grâce à l’article')}</div>
      ${spark}${top(G.sources, 'Sources les plus concernées :')}${top(G.pays, 'Pays les plus concernés :')}</div>`;
  }

  // v0.201 : rayons d'action comparés aux dégâts recensés ensuite (veille/portee.py)
  const HAZARD = { storm: 'Tempête, neige', flood: 'Inondation', wildfire: 'Feu de forêt', landslide: 'Glissement de terrain', volcano: 'Volcan', extreme_temp: 'Température extrême', cyclone: 'Cyclone', earthquake: 'Séisme' };
  const BASIS = { official: 'zone officielle', zones: 'zones officielles (cercle)', model: 'calcul', estimate: 'estimation' };
  function reachCard(P) {
    if (!P) return '';
    const rows = (P.rows || []).map(r => { const fixed = r.basis === 'official' || r.basis === 'zones';
      return `<tr><td>${esc(T(HAZARD[r.category] || r.category))}</td><td>${esc(T(BASIS[r.basis] || r.basis))}</td><td class="num">${r.events}</td><td class="num">${r.n}</td><td>${esc(pct(r.n ? r.inside / r.n : null))}</td>
        <td>${fixed ? esc(T('jamais corrigée')) : r.used !== 1 ? `×${esc(String(r.used).replace('.', ','))}` : r.n < P.min || r.events < P.min_events ? `<span class="tag">${esc(T('trop tôt pour conclure'))}</span>` : '×1'}</td></tr>`; }).join('');
    return `<div class="card" id="portee"><h2>${esc(T('Rayon d’action des incidents'))}</h2>
      <p class="hint">${esc(T('Les dégâts recensés après un aléa naturel étaient-ils dans le rayon annoncé ? La cible est de 80 %. Les estimations sont corrigées à partir de 10 dégâts et de 5 aléas.'))} <a href="methode-rayon.html">${esc(T('Méthode du rayon d’action'))}</a></p>
      ${rows ? `<div class="scroll"><table class="fb"><thead><tr><th>${esc(T('Aléa'))}</th><th>${esc(T('Origine du rayon'))}</th><th>${esc(T('Aléas suivis de dégâts'))}</th><th>${esc(T('Dégâts recensés'))}</th><th>${esc(T('Dans le rayon'))}</th><th>${esc(T('Correction'))}</th></tr></thead><tbody>${rows}</tbody></table></div>`
        : `<p class="empty">${esc(T('Pas encore de dégât rattaché à un aléa.'))}</p>`}</div>`;
  }

  // v0.226 : ce que chaque média apporte (veille/apport.py)
  function valueCard(A) {
    if (!A || !A.medias) return '';
    const G = A.google || {};
    let names = null;
    try { names = new Intl.DisplayNames([document.documentElement.lang || 'fr'], { type: 'region' }); } catch (e) { /* ancien navigateur */ }
    const nm = k => { try { return (names && names.of(k)) || k; } catch (e) { return k; } };
    const table = (rows, heads, cells) => `<div class="scroll"><table class="fb"><thead><tr>${heads.map((h, i) => `<th${i ? ' class="num"' : ''}>${esc(T(h))}</th>`).join('')}</tr></thead><tbody>
      ${rows.map(r => `<tr>${cells(r).map((c, i) => `<td${i ? ' class="num"' : ' translate="no"'}>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
    const repos = (A.repos || []).map(([d, fin]) => `<span translate="no">${esc(d)}</span> (${esc(day(fin))})`).join(' · ');
    return `<div class="card" id="apport"><h2>${esc(T('Apport de chaque source'))}</h2>
      <p class="hint">${esc(T('Médias lus sur 30 jours. « Premier » : le média a publié le fait avant les autres sources qui le confirment.'))} ${esc(T('Jours de suivi :'))} ${A.suivi || 0} / ${A.jours}</p>
      <div class="kpis">${kpi(A.medias, 'médias lus')}${kpi(A.utiles, 'dont une fiche au moins est recoupée')}${kpi(A.sans_fiche, 'sans aucune fiche')}${kpi((A.repos || []).length, 'mis au repos')}${kpi(pct(G.part), 'des fiches ne tiennent qu’à Google News')}</div>
      ${(A.premiers || []).length ? `<h3>${esc(T('Ceux qui apportent le plus'))}</h3>${table(A.premiers, ['Média', 'Premier', 'Recoupées', 'Fiches affichées', 'Graves'], r => [r.media, r.premier, r.recoupees, r.carte, r.graves])}` : ''}
      ${(A.bruit || []).length ? `<h3>${esc(T('Ceux dont la moitié des fiches au moins est écartée'))}</h3>${table(A.bruit, ['Média', 'Écartées', 'Fiches', 'Recoupées'], r => [r.media, r.ecartees, r.fiches, r.recoupees])}` : ''}
      ${repos ? `<p class="hint"><b>${esc(T('Au repos, jusqu’au :'))}</b> ${repos}</p>` : ''}
      ${(G.pays || []).length ? `<p class="hint"><b>${esc(T('Fiches qui ne tiennent qu’à Google News, par pays :'))}</b> ${G.pays.map(([k, g, n]) => `${esc(nm(k))} (${g} / ${n})`).join(' · ')}</p>` : ''}</div>`;
  }

  // v0.101 (P0 n° 11) : seconde lecture par l'IA des fiches graves qu'une seule source porte (veille/relecture.py)
  function relCard(R) {
    if (!R || !R.relues) return '';
    return `<div class="card" id="relecture"><h2>${esc(T('Seconde lecture des fiches graves'))}</h2>
      <p class="hint">${esc(T('Une fiche de gravité 3 ou 4 qu’une seule source porte est relue par l’IA avec une consigne plus stricte : fait réel et actuel, gravité justifiée par les faits écrits, lieu le plus précis. Une fiche douteuse descend à la gravité 2 et attend la décision de l’analyste. Chiffres des 30 derniers jours.'))}</p>
      <div class="kpis">${kpi(R.relues, 'fiches relues')}${kpi(R.baissees ?? 0, 'gravités abaissées')}${kpi(R.montees ?? 0, 'gravités relevées')}${kpi(R.douteuses ?? 0, 'jugées douteuses')}${kpi(R.lieux ?? 0, 'lieux précisés')}</div></div>`;
  }

  // v0.106 : langues des articles qui ont confirmé les prévisions (preuves du registre, 14 jours)
  function langCard(G) {
    if (!G || !G.preuves) return '';
    let names = null;
    try { names = new Intl.DisplayNames([document.documentElement.lang || 'fr'], { type: 'language' }); } catch (e) { /* ancien navigateur */ }
    const nm = k => k === '?' ? T('inconnue') : (names && names.of(k)) || k;
    return `<div class="card" id="langues"><h2>${esc(T('Langues des preuves'))}</h2>
      <p class="hint">${esc(T('Langue des articles qui ont confirmé les prévisions des chaînes sur 14 jours, et combien ont été trouvés grâce à un mot de la langue (la catégorie seule ne suffisait pas). Une langue toujours absente signale une presse qui manque.'))}</p>
      <div class="scroll"><table class="fb"><thead><tr><th>${esc(T('Langue'))}</th><th class="num">${esc(T('Preuves'))}</th><th class="num">${esc(T('dont par un mot'))}</th></tr></thead><tbody>
      ${G.langues.map(x => `<tr><td>${esc(nm(x.lang))}</td><td class="num">${x.preuves}</td><td class="num">${x.par_mot}</td></tr>`).join('')}</tbody></table></div>
      <p class="hint">${esc(T('Prévisions confirmées :'))} ${G.confirmees} · ${esc(T('preuves datées d’après la v0.106 :'))} ${G.preuves}</p></div>`;
  }

  function render(D) {
    const t = D.total || {}, src = D.sources || {};
    const rows = (D.chaines || []).map(c => `<tr><td>${esc(c.nom)}</td><td class="num">${c.pre}</td><td class="num">${c.pre_ok}</td>
      <td>${c.mesure ? bar(c.precision) : `<span class="tag">${esc(T('trop tôt pour conclure'))}</span>`}</td>
      <td>${c.mesure ? esc(pct(c.detection)) : '—'}</td><td>${c.mesure && c.competence != null ? esc((c.competence > 0 ? '+' : '') + Math.round(c.competence * 100) + ' pts') : '—'}</td>
      <td>${c.meteo_n ? `${c.meteo_ok} / ${c.meteo_n}` : '—'}</td><td>${c.validee ? `<span class="tag ok">${esc(T('fiable'))}</span>` : ''}</td></tr>`).join('');
    const list = (items, fn) => items && items.length ? `<ul class="ex">${items.map(fn).join('')}</ul>` : `<p class="empty">${esc(T('Rien sur la période.'))}</p>`;
    const conf = list(D.confirmees, x => `<li><div class="t">${esc(T(x.nom_chaine || ''))} · ${esc(x.point || '')}</div>
      <div class="s">${esc(day(x.debut))}${(x.preuves || [])[0] ? ` · « ${esc(AngorLoc(x.preuves[0].titre).slice(0, 110))} »` : ''}</div></li>`);
    const fausses = list(D.non_confirmees, x => `<li><div class="t">${esc(T(x.nom_chaine || ''))} · ${esc(x.point || '')}</div><div class="s">${esc(day(x.debut))} · ${esc(T('aucun incident constaté'))}</div></li>`);
    const manques = list(D.manques, x => `<li><div class="t">${esc(AngorLoc(x.titre).slice(0, 120))}</div><div class="s">${esc(day(x.date))} · ${esc(T(x.nom_chaine || ''))}${x.point ? ' · ' + esc(x.point) : ''}</div></li>`);
    main.innerHTML = `<div class="card fb-head"><h1>${esc(T('Fiabilité mesurée'))}</h1>
        <p class="lede">${esc(T('Chaque pré-alerte d’Angor est vérifiée après coup contre les incidents réellement constatés par nos sources (les vigilances ne comptent pas comme preuve). Voici les chiffres des 60 derniers jours, erreurs comprises.'))}</p>
        <div class="meta">${esc(T('Mis à jour le'))} ${esc(new Date(D.generated).toLocaleString('fr-FR', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' }))}</div>
        <div class="kpis">${kpi(t.pre ?? 0, 'pré-alertes vérifiées')}${kpi(t.pre_ok ?? 0, 'confirmées par les faits')}${kpi(pct(t.precision), 'précision')}${kpi(t.manques ?? 0, 'incidents graves non anticipés')}${kpi(t.non_verifiables ?? 0, 'non vérifiables (zone peu couverte)')}${kpi(`${src.penalisees ?? 0} / ${src.renforcees ?? 0}`, 'sources pénalisées / renforcées')}</div></div>
      <div class="card"><h2>${esc(T('Par chaîne de risque'))}</h2>
        <p class="hint">${esc(T('Précision : part des pré-alertes confirmées. Détection : part des incidents graves vus venir. Compétence : ce que la chaîne apporte de plus qu’une prévision naïve fondée sur le rythme habituel des incidents au même endroit. Une chaîne n’est jugée qu’à partir de'))} ${D.min_verified || 8} ${esc(T('pré-alertes vérifiées.'))} ${esc(T('Temps constaté : pré-alertes dont le temps annoncé (gel, vent, brouillard, chaleur) a bien été relevé à l’aéroport le plus proche, avec ou sans dégât.'))}</p>
        ${rows ? `<div class="scroll"><table class="fb"><thead><tr><th>${esc(T('Chaîne'))}</th><th>${esc(T('Pré-alertes'))}</th><th>${esc(T('Confirmées'))}</th><th>${esc(T('Précision'))}</th><th>${esc(T('Détection'))}</th><th>${esc(T('Compétence'))}</th><th>${esc(T('Temps constaté'))}</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>` : `<p class="empty">${esc(T('Aucune pré-alerte vérifiée pour le moment.'))}</p>`}</div>
      <p class="hint ex-note">${esc(T('Derniers exemples, sur les'))} ${D.examples_days || 14} ${esc(T('derniers jours.'))}</p>
      <div class="cols"><div class="card"><h2>${esc(T('Vu venir'))}</h2>${conf}</div><div class="card"><h2>${esc(T('Fausses alertes'))}</h2>${fausses}</div><div class="card"><h2>${esc(T('Non anticipés'))}</h2>${manques}</div></div>
      ${testSet(D.jeu_test)}
      ${qualityCard(D.fiches)}
      ${valueCard(D.apport)}
      ${geoCard(D.geoloc)}
      ${reachCard(D.portee)}
      ${relCard(D.relecture)}
      ${langCard(D.langues)}
      <div class="card"><p class="hint">${esc(T('Méthode complète, sources et limites :'))} <a href="methodologie.html">${esc(T('page Méthode'))}</a>. ${esc(T('Angor est un outil d’aide à la décision : il ne garantit pas l’exhaustivité.'))}</p></div>`;
  }

  function start() {
    const D = window.VS_FIAB;
    if (!D || !D.total) {
      main.innerHTML = `<div class="card"><div class="msg warn">${esc(T('Données indisponibles pour le moment : premier calcul en cours, ou compte non validé.'))}</div></div>`;
      return;
    }
    render(D);
  }
  if (window.AngorVault) window.AngorVault.ready(start); else start();
})();
