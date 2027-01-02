/* Angor Coordination – preuves d'une pré-alerte (v0.180, demande de Stef du 22/12).
   Page ouverte depuis l'e-mail : prealerte.html?s=<id du signal>[&lang=en]. Elle montre, pour un compte membre de
   l'organisation : le calcul du score indicateur par indicateur, chaque fait retenu avec sa source, sa cotation et le motif,
   et une carte zoomable. Lecture seule ; les droits sont ceux de la base (ops_signals). */
(window.AngorVault ? window.AngorVault.ready : f => f())(async function () {
  'use strict';
  const q = new URLSearchParams(location.search), A = window.AngorAccount;
  let lang = 'fr';
  try { lang = JSON.parse(localStorage.getItem('vs-lang')) || 'fr'; } catch (e) { /* défaut */ }
  if (q.get('lang') === 'en' || q.get('lang') === 'fr') lang = q.get('lang');
  const EN = lang === 'en', L = (fr, en) => EN ? en : fr, $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const web = u => (/^https?:\/\/[^\s]+$/i.test(String(u || '')) ? String(u) : '');
  const num = n => n == null ? '—' : Number(n).toLocaleString(EN ? 'en-GB' : 'fr-FR', { maximumFractionDigits: 2 });
  const fmt = d => new Date(d).toLocaleString(EN ? 'en-GB' : 'fr-FR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Paris' });
  const SEV = [L('faible', 'low'), L('modérée', 'moderate'), L('élevée', 'high'), L('critique', 'critical')], COL = ['#6F9F98', '#B8862F', '#C66A28', '#A8322A'];
  const REL = { A: L('totalement fiable', 'completely reliable'), B: L('habituellement fiable', 'usually reliable'), C: L('assez fiable', 'fairly reliable'), D: L('pas toujours fiable', 'not usually reliable'), E: L('peu fiable', 'unreliable'), F: L('fiabilité inconnue', 'reliability unknown') };
  const CRED = { 1: L('confirmé', 'confirmed'), 2: L('probable', 'probably true'), 3: L('possible', 'possibly true'), 4: L('douteux', 'doubtful'), 5: L('improbable', 'improbable'), 6: L('invérifiable', 'cannot be judged') };
  const dict = (window.VS_I18N_EN || {}).exact || {}, tr = x => (EN && dict[x]) || x;   // noms des scénarios et des indicateurs
  const names = {}; ((window.VS_COUNTRIES || {}).features || []).forEach(f => { names[f.properties.iso2] = f.properties; });
  const cname = c => (names[c] || {})['name_' + lang] || c;
  document.documentElement.lang = lang;
  document.title = L('Preuves de la pré-alerte', 'Pre-alert evidence') + ' – Angor Intelligence';
  $('#tb-back').textContent = '← ' + L('Coordination', 'Coordination'); $('#tb-back').href = 'coordination.html#antic';
  $('#tb-title').textContent = L('Preuves de la pré-alerte', 'Pre-alert evidence');
  $('#tb-lang').textContent = EN ? 'FR' : 'EN';
  $('#tb-lang').onclick = () => { try { localStorage.setItem('vs-lang', JSON.stringify(EN ? 'fr' : 'en')); } catch (x) { /* */ } const u = new URL(location.href); u.searchParams.set('lang', EN ? 'fr' : 'en'); location.href = u.toString(); };
  const main = $('#incident');
  const empty = (h, p, link, label) => { main.innerHTML = `<div class="inc-card inc-empty"><h1>${esc(h)}</h1><p class="inc-summary">${esc(p)}</p><p><a class="tb-btn primary" href="${esc(link)}">${esc(label)}</a></p></div>`; };
  const id = q.get('s') || '';
  let s = null, p = null;
  try {
    if (!A || !A.enabled || !A.session) throw new Error('login');
    [s] = await A.rest(`ops_signals?select=id,title,created_at,expected_at,evidence,status,org_id&id=eq.${encodeURIComponent(id)}`);
    if (s && s.evidence && s.evidence.pattern) [p] = await A.rest(`ops_patterns?select=name,effect&org_id=eq.${encodeURIComponent(s.org_id)}&code=eq.${encodeURIComponent(s.evidence.pattern)}`).catch(() => []);
  } catch (e) {
    if (e.message === 'login') return empty(L('Connectez-vous pour voir les preuves', 'Sign in to see the evidence'), L('Les pré-alertes sont réservées aux membres de l\'organisation. Une fois connecté, rouvrez le lien de l\'e-mail.', 'Pre-alerts are reserved for members of the organisation. Once signed in, open the link in the email again.'), 'compte.html', L('Se connecter', 'Sign in'));
  }
  if (!s || !s.evidence || !s.evidence.indicators) return empty(L('Pré-alerte introuvable', 'Pre-alert not found'), L('Ce lien ne correspond à aucune pré-alerte visible avec ce compte.', 'This link matches no pre-alert visible with this account.'), 'coordination.html#antic', L('Ouvrir la Coordination', 'Open Coordination'));
  const ev = s.evidence, hits = ev.indicators, ratio = ev.threshold ? ev.score / ev.threshold : 0, facts = hits.flatMap(h => (h.items || []).map(x => ({ x, h })));
  const lines = new Set(facts.map(f => f.x.ref || f.x.label)).size, srcs = new Set(facts.flatMap(f => (f.x.outlets && f.x.outlets.length ? f.x.outlets : [f.x.source]))).size;
  const told = (ev.brief || {})[lang] || '', w = ev.withdrawn;   // v0.209 : résumé en clair, et retrait d'une pré-alerte aux indices trop éloignés
  const off = w ? (w.km ? L(`Pré-alerte retirée : ses indices sont à ${num(w.km)} km l'un de l'autre, trop loin pour aller ensemble. Avec les règles actuelles, elle ne serait plus envoyée.`, `Pre-alert withdrawn: its clues are ${num(w.km)} km apart, too far to belong together. Under the current rules it would no longer be sent.`)
    : L('Pré-alerte retirée : le lieu d\'un de ses indices est inconnu, rien ne prouve qu\'ils vont ensemble. Avec les règles actuelles, elle ne serait plus envoyée.', 'Pre-alert withdrawn: the location of one of its clues is unknown, nothing shows they belong together. Under the current rules it would no longer be sent.')) : '';
  const sv = ev.suivi || {}, lv = sv.levee, hh = lv && (lv.heures < 1 ? L('moins d\'une heure', 'less than an hour') : Math.round(lv.heures) + ' h');   // v0.227 : levée ou reprise
  const life = lv ? L(`${lv.heures < 6 ? 'Pré-alerte de courte durée, levée' : 'Pré-alerte levée'} le ${fmt(lv.at)}, après ${hh} : ses indices ne dépassent plus le seuil dans la zone annoncée.`, `${lv.heures < 6 ? 'Short-lived pre-alert, lifted' : 'Pre-alert lifted'} on ${fmt(lv.at)}, after ${hh}: its clues no longer exceed the threshold in the area announced.`)
    : sv.reprise ? L(`Pré-alerte levée puis reprise le ${fmt(sv.reprise)} : ses indices sont revenus.`, `Pre-alert lifted, then active again on ${fmt(sv.reprise)}: its clues came back.`) : '';
  const why = x => [x.category && L('catégorie « ', 'category “') + (x['category_' + lang] || x.category) + L(' »', '”'), x.word && L('mot « ', 'word “') + x.word + L(' »', '”')].filter(Boolean).join(', ');
  const lab = x => (EN ? x.label_en : x.label_fr) || x.label;   // v0.185 : le fait dans la langue de la page
  const fact = x => { const u = web(x.url), adm = String(x.admiralty || '');
    return `<li><div><strong>${u ? `<a href="${esc(u)}" rel="noopener noreferrer" target="_blank" translate="no">${esc(lab(x))} ↗</a>` : `<span translate="no">${esc(lab(x))}</span>`}</strong></div>
      <div class="hint">${esc(fmt(x.at))}${x.place ? ' · ' + esc(window.AngorLoc ? AngorLoc(x.place) : x.place) : ''}${x.country ? ' · ' + esc(cname(x.country)) : ''} · ${esc((x.outlets && x.outlets.length ? x.outlets : [x.source]).join(', '))}${x.severity && x.origin === 'event' ? ' · ' + esc(L('gravité ', 'severity ') + SEV[Math.min(x.severity, 4) - 1]) : ''}</div>
      ${adm ? `<div class="hint"><span class="adm">${esc(adm)}</span> ${esc(L('source ', '') + (REL[adm[0]] || '') + L('', ' source') + ', ' + L('fait ', 'fact ') + (CRED[adm[1]] || ''))}</div>` : ''}
      ${x.summary ? `<div>${esc((EN && x.summary_en) || x.summary)}</div>` : ''}${why(x) ? `<div class="hint">${esc(L('Retenu pour : ', 'Selected for: ') + why(x))}</div>` : ''}
      ${x.origin === 'event' && x.ref ? `<div><a href="incident.html?e=${encodeURIComponent(x.ref)}${EN ? '&lang=en' : ''}">${esc(L('Fiche de l\'incident dans Angor', 'Incident record in Angor'))}</a></div>` : ''}</li>`; };
  main.innerHTML = `
    <article class="inc-card"><div class="inc-tags"><span class="inc-sev" style="background:${ratio >= 1.5 ? COL[3] : COL[2]}">${esc(ev.stage === 'now' ? L('Situation en cours', 'Ongoing situation') : L('Pré-alerte', 'Pre-alert'))}</span><span>${esc(fmt(s.created_at))}</span>${(ev.countries || []).length ? `<span>· ${esc(ev.countries.slice(0, 6).map(cname).join(', '))}</span>` : ''}</div>
      ${told ? `<p class="inc-summary pr-brief"><strong>${esc(told)}</strong></p>` : ''}
      ${off ? `<p class="inc-auto">${esc(off)}</p>` : ''}
      ${life && !off ? `<p class="inc-auto pr-life">${esc(life)}</p>` : ''}
      <h1>${esc(p && p.name ? tr(p.name) : tr(s.title))}</h1>
      <p class="inc-summary">${esc(L(`Score : ${num(ev.score)} points, soit ${num(Math.round(ratio * 10) / 10)} fois le seuil de déclenchement (${num(ev.threshold)}). Ce seuil n'est pas une note maximale.`, `Score: ${num(ev.score)} points, ${num(Math.round(ratio * 10) / 10)} times the trigger threshold (${num(ev.threshold)}). The threshold is not a maximum mark.`))}</p>
      ${ev.record && ev.record.n ? `<p class="hint">${esc(L(`Bilan de ce scénario sur 90 jours : événement constaté dans la zone pour ${ev.record.ok} pré-alerte(s) sur ${ev.record.n} vérifiées.`, `Track record of this scenario over 90 days: event observed in the area for ${ev.record.ok} of ${ev.record.n} verified pre-alerts.`))}</p>` : ''}
      <p class="hint">${esc(L(`${lines} fait(s) distinct(s), ${srcs} source(s).`, `${lines} distinct fact(s), ${srcs} source(s).`))}</p></article>
    <section class="inc-card"><p class="inc-h">${esc(L('Carte', 'Map'))}</p><div class="inc-map" id="inc-map" style="height:420px"></div>
      <div class="inc-legend">${esc(L('Zoomez avec + et −, la molette ou deux doigts. Points numérotés : les indices, comme dans le résumé. Cercle : étendue publiée ou estimée de l\'incident. Pays teinté : fait connu au pays près.', 'Zoom with + and −, the wheel or two fingers. Numbered dots: the clues, as in the summary. Circle: published or estimated extent of the incident. Tinted country: fact known to country level.'))}</div></section>
    <section class="inc-card"><p class="inc-h">${esc(L('Comment on arrive au score', 'How the score is reached'))}</p><div style="overflow-x:auto"><table class="list" style="width:100%"><thead><tr><th>${esc(L('Indicateur', 'Indicator'))}</th><th>${esc(L('Faits', 'Facts'))}</th><th>${esc(L('Poids', 'Weight'))}</th><th>${esc(L('Force', 'Strength'))}</th><th>${esc(L('Points', 'Points'))}</th></tr></thead><tbody>
      ${hits.map(h => `<tr><td>${esc(tr(h.label))}</td><td>${num(h.n || (h.items || []).length)}</td><td>${num(h.weight)}</td><td>× ${num(h.force ?? 1)}</td><td><strong>${num(h.points ?? h.weight)}</strong></td></tr>`).join('')}
      <tr><td colspan="4"><strong>${esc(L('Total', 'Total'))}</strong></td><td><strong>${num(ev.score)}</strong></td></tr></tbody></table></div>
      <p class="hint">${esc(L('La force (0,3 à 1,3) dépend de la fiabilité de la source, de la gravité et du nombre de faits. Il faut au moins deux faits distincts, de deux sources différentes.', 'Strength (0.3 to 1.3) depends on the reliability of the source, severity and number of facts. At least two distinct facts from two different sources are required.'))} <a href="methode-prealertes.html${EN ? '?lang=en' : ''}">${esc(L('Méthode', 'Method'))}</a></p></section>
    ${hits.map(h => `<section class="inc-card"><p class="inc-h">${esc(tr(h.label))}</p><ul class="inc-src pr-facts">${(h.items || []).map(fact).join('')}</ul>${(h.n || 0) > (h.items || []).length ? `<p class="hint">${esc(L(`Et ${h.n - h.items.length} autre(s) fait(s) du même type, visibles sur la carte Angor.`, `And ${h.n - h.items.length} more fact(s) of the same kind, visible on the Angor map.`))}</p>` : ''}</section>`).join('')}
    <p class="inc-foot">${esc(L('Angor Intelligence · outil d\'aide à la décision : informations non exhaustives, à vérifier.', 'Angor Intelligence · decision-support tool: information not exhaustive, to be checked.'))}</p>`;
  A.profile().then(u => {   // v0.196 : lecture critique par l'agent, réservée aux administrateurs
    if (!u || u.role !== 'admin' || u.status !== 'approved') return;
    const foot = main.querySelector('.inc-foot'), a = document.createElement('p');
    a.innerHTML = `<a class="tb-btn" href="admin.html?tab=analyst&s=${encodeURIComponent(s.id)}">${esc(L('Faire lire cette pré-alerte à l\'analyste IA', 'Ask the AI analyst to read this pre-alert'))}</a>`;
    if (foot) foot.before(a);
  }).catch(() => {});
  if (!window.L) return;
  const m = window.L.map('inc-map', { scrollWheelZoom: true, zoomControl: true, worldCopyJump: true }).setView([30, 10], 2), group = [], svc = 'https://server.arcgisonline.com/ArcGIS/rest/services/';
  window.L.tileLayer(svc + 'World_Topo_Map/MapServer/tile/{z}/{y}/{x}', { maxZoom: 18, attribution: 'Tiles &copy; Esri — Esri, HERE, Garmin, &copy; OpenStreetMap' }).addTo(m);
  const tint = new Set(facts.filter(f => f.x.country && (f.x.lat == null || f.x.precision === 'country')).map(f => f.x.country));
  ((window.VS_COUNTRIES || {}).features || []).filter(f => tint.has(f.properties.iso2)).forEach(f => group.push(window.L.geoJSON(f, { interactive: false, style: { color: '#B8862F', weight: 1.5, fillColor: '#B8862F', fillOpacity: 0.18 } }).addTo(m)));
  facts.filter(f => f.x.reach && typeof f.x.lat === 'number').forEach(f => group.push(window.L.circle([f.x.lat, f.x.lon], { radius: f.x.reach * 1000, color: '#C8452C', weight: 1.5, fillOpacity: 0.08, interactive: false }).addTo(m)));
  facts.filter(f => typeof f.x.lat === 'number' && f.x.precision !== 'country').forEach(({ x, h }) => { const u = web(x.url);
    group.push(window.L.circleMarker([x.lat, x.lon], { radius: 8, color: '#fff', weight: 2.5, fillColor: COL[Math.min(x.severity || 2, 4) - 1], fillOpacity: 1 }).addTo(m).bindTooltip(String(hits.indexOf(h) + 1), { permanent: true, direction: 'top', offset: [0, -8] })
      .bindPopup(`<b translate="no">${esc(lab(x))}</b><br>${esc(fmt(x.at))} · ${esc(x.source)}${u ? `<br><a href="${esc(u)}" rel="noopener noreferrer" target="_blank">${esc(L('Ouvrir la source', 'Open the source'))} ↗</a>` : ''}`)); });
  facts.flatMap(f => f.x.pts || []).forEach(t => group.push(window.L.circleMarker([t.lat, t.lon], { radius: 6, color: '#fff', weight: 2, fillColor: '#B8862F', fillOpacity: 1 }).addTo(m).bindPopup(esc(t.nom))));
  if (group.length) m.fitBounds(window.L.featureGroup(group).getBounds().pad(0.25), { maxZoom: 12 });
});
