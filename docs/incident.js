/* Angor Intelligence – fiche incident (v0.165, demande de Stef du 21/12).
   Page ouverte depuis le lien « Voir le détail de l'incident » des e-mails d'alerte : incident.html?e=<id>[&lang=en].
   Données réservées aux comptes validés (vault.js) ; rien n'est envoyé ni stocké. Si l'incident n'est plus dans les
   30 derniers jours, la page le dit et propose la carte. */
(window.AngorVault ? window.AngorVault.ready : f => f())(function () {
  'use strict';
  const q = new URLSearchParams(location.search);
  let lang = 'fr';
  try { lang = JSON.parse(localStorage.getItem('vs-lang')) || 'fr'; } catch (e) { /* défaut */ }
  if (q.get('lang') === 'en' || q.get('lang') === 'fr') lang = q.get('lang');
  const EN = lang === 'en', L = (fr, en) => EN ? en : fr;
  const D = window.VS_DATA || {}, TAX = D.taxonomy || { categories: {}, severity: {}, risk_levels: {} };
  const events = (D.events || []).concat(Array.isArray(window.VS_DATA_OLDER) ? window.VS_DATA_OLDER : []);
  const COUNTRIES = ((window.VS_COUNTRIES || {}).features || []).map(f => f.properties);
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const SEV = { 1: '#6F9F98', 2: '#B8862F', 3: '#C66A28', 4: '#A8322A' };
  const RISK = { 1: '#4E9A77', 2: '#A9A63A', 3: '#DB9A28', 4: '#CC5A1C', 5: '#9E2320' };
  const PREC_KM = { exact: 3, city: 15, region: 60 };   // même règle que la mini-carte des e-mails (veille/minimap.py)
  const PREC = { exact: L('Lieu exact', 'Exact location'), city: L('Ville', 'City'), region: L('Région', 'Region'), country: L('Pays', 'Country') };
  const ADM_REL = { A: L('Source totalement fiable', 'Completely reliable source'), B: L('Source habituellement fiable', 'Usually reliable source'),
    C: L('Source assez fiable', 'Fairly reliable source'), D: L('Source pas toujours fiable', 'Not usually reliable source'), E: L('Source peu fiable', 'Unreliable source'), F: L('Fiabilité inconnue', 'Reliability unknown') };
  const ADM_CRED = { 1: L('information confirmée', 'confirmed'), 2: L('probablement vraie', 'probably true'), 3: L('possiblement vraie', 'possibly true'),
    4: L('douteuse', 'doubtful'), 5: L('improbable', 'improbable'), 6: L('invérifiable', 'cannot be judged') };
  const id = q.get('e') || '';
  const e = events.find(x => x.id === id);
  const mapUrl = 'index.html?e=' + encodeURIComponent(id);
  document.documentElement.lang = lang;
  document.title = L('Fiche incident', 'Incident details') + ' – Angor Intelligence';
  $('#tb-back').textContent = '← ' + L('Carte', 'Map'); $('#tb-back').href = id ? mapUrl : 'index.html';
  $('#tb-title').textContent = L('Fiche incident', 'Incident details');
  $('#tb-lang').textContent = EN ? 'FR' : 'EN';
  $('#tb-lang').onclick = () => { try { localStorage.setItem('vs-lang', JSON.stringify(EN ? 'fr' : 'en')); } catch (x) { /* */ }
    const u = new URL(location.href); u.searchParams.set('lang', EN ? 'fr' : 'en'); location.href = u.toString(); };
  const main = $('#incident');
  if (!e) {
    main.innerHTML = `<div class="inc-card inc-empty"><h1>${esc(L('Incident introuvable', 'Incident not found'))}</h1>
      <p class="inc-summary">${esc(L('Cet incident n\'est plus dans les 30 derniers jours, ou ce compte n\'a pas encore accès aux données. La carte garde l\'historique.',
        'This incident is no longer in the last 30 days, or this account cannot read the data yet. The map keeps the history.'))}</p>
      <p><a class="tb-btn primary" href="${esc(mapUrl)}">${esc(L('Ouvrir sur la carte', 'Open on the map'))}</a></p></div>`;
    return;
  }
  const cat = (TAX.categories[e.category] || {})[lang] || e.category;
  const sev = (TAX.severity[e.severity] || {})[lang] || e.severity;
  const title = (EN ? e.title_en || e.title : e.title_fr || e.title) || '';
  const read = (EN ? e.summary_en || e.summary : e.summary_fr || e.summary) || '';
  const summary = /^(Auto-detected|Detected in|Détecté dans)/.test(read) ? (EN ? e.fact_en : e.fact_fr) || read : read;   // v0.212
  const c = COUNTRIES.find(x => x.iso2 === e.country);
  const risk = (D.countries || {})[e.country];
  const lvl = risk && (risk.level || risk.score);
  const fmt = d => new Date(d).toLocaleString(EN ? 'en-GB' : 'fr-FR', { dateStyle: 'long', timeStyle: 'short', timeZone: 'Europe/Paris' });
  const ago = d => { const h = Math.round((Date.now() - Date.parse(d)) / 36e5); return h < 1 ? L('il y a moins d\'une heure', 'less than an hour ago') : h < 48 ? L(`il y a ${h} h`, `${h} h ago`) : L(`il y a ${Math.round(h / 24)} j`, `${Math.round(h / 24)} days ago`); };
  const auto = (e.tags || []).includes('auto-detected') || e.confidence === 'low';
  const adm = String(e.admiralty || '');
  const corr = e.corroboration || {};
  const srcs = []; const seen = new Set();
  (e.sources && e.sources.length ? e.sources : [{ name: e.source, url: e.url }]).forEach(s => { const k = (s.url || '') + (s.name || ''); if (!seen.has(k)) { seen.add(k); srcs.push(s); } });
  const r = PREC_KM[e.precision];
  /* v0.176 : suivi de l'incident – signalement, mises à jour de la situation dont il fait partie (veille/crises.py), autres
     incidents de la même famille à moins de 50 km depuis. */
  function followUp() {
    const ids = new Set([e.id, ...(e.merged || [])]), rows = [];
    const crisis = (D.crises || []).find(x => Array.isArray(x.events) && x.events.some(i => ids.has(i)));
    if (e.first_seen) rows.push([e.first_seen, L('Première détection par Angor', 'First detected by Angor'), '']);
    if (crisis) (crisis.updates || []).slice(0, 6).forEach(u => rows.push([u.at, (EN ? u.en : u.fr) || '', '']));
    const grp = x => (TAX.categories[x.category] || {}).group, rad = Math.PI / 180;
    const km = x => 12742 * Math.asin(Math.min(1, Math.sqrt(Math.sin((x.lat - e.lat) * rad / 2) ** 2 + Math.cos(e.lat * rad) * Math.cos(x.lat * rad) * Math.sin((x.lon - e.lon) * rad / 2) ** 2)));
    if (e.lat != null && e.precision !== 'country') events.filter(x => x.id !== e.id && x.lat != null && x.precision !== 'country' && grp(x) === grp(e) && Date.parse(x.date) > Date.parse(e.date) && km(x) <= 50)
      .sort((a, b) => Date.parse(b.date) - Date.parse(a.date)).slice(0, 5)
      .forEach(x => rows.push([x.date, (EN ? x.title_en || x.title : x.title_fr || x.title) || '', 'incident.html?e=' + encodeURIComponent(x.id)]));
    if (!rows.length) return '';
    rows.sort((a, b) => Date.parse(b[0]) - Date.parse(a[0]));
    return `<section class="inc-card"><p class="inc-h">${esc(L('Suivi', 'Follow-up'))}</p>
      ${crisis ? `<p class="inc-summary">${esc(L('Cet incident fait partie d\'une situation suivie : ', 'This incident is part of a tracked situation: '))}<b translate="no">${esc((EN ? crisis.title_en : crisis.title) || '')}</b></p>` : ''}
      <ul class="inc-src">${rows.map(([at, txt, url]) => `<li><span class="hint">${esc(fmt(at))}</span><br>${url ? `<a href="${esc(url)}" translate="no">${esc(txt)}</a>` : esc(txt)}</li>`).join('')}</ul></section>`;
  }
  /* v0.228 : confirmation de terrain. Angor n'envoie rien : il prépare un message avec un lien de réponse (72 h), que la
     personne envoie elle-même. Réponses lues par le robot (veille/terrain.py), jamais le nom du prestataire. */
  function field() {
    const t = e.terrain, has = window.AngorAccount && window.AngorAccount.enabled && window.AngorAccount.session;
    if (!t && !has) return '';
    const res = t ? `<p class="inc-summary">${esc(t.oui && !t.non ? L(`Confirmé sur place par ${t.oui} prestataire(s).`, `Confirmed on site by ${t.oui} provider(s).`)
      : t.non && !t.oui ? L(`Non confirmé sur place : ${t.non} prestataire(s) n'ont rien constaté.`, `Not confirmed on site: ${t.non} provider(s) saw nothing.`)
        : L(`Réponses contraires : ${t.oui} oui, ${t.non} non.`, `Conflicting answers: ${t.oui} yes, ${t.non} no.`))}${t.fort ? ' ' + esc(L('Impact jugé fort.', 'Impact rated high.')) : ''}</p>` : '';
    const list = has && window.AngorProviders && e.country ? window.AngorProviders.forCountry(e.country, c).slice(0, 40) : [];
    return `<section class="inc-card" id="terrain"><p class="inc-h">${esc(L('Confirmation de terrain', 'Field confirmation'))}</p>${res}
      ${has ? `<p class="hint">${esc(L('Demandez à un prestataire sur place s\'il confirme. Angor prépare le message et un lien de réponse valable 72 heures ; vous l\'envoyez vous-même.', 'Ask a provider on site whether they confirm. Angor prepares the message and a reply link valid for 72 hours; you send it yourself.'))}</p>
        <div class="inc-actions"><input class="tb-btn" id="tr-p" list="tr-l" maxlength="120" placeholder="${esc(L('Nom du prestataire', 'Provider name'))}" aria-label="${esc(L('Nom du prestataire', 'Provider name'))}" style="min-width:240px;text-align:left">
        <datalist id="tr-l">${list.map(p => `<option value="${esc(p.name)}">`).join('')}</datalist><button class="tb-btn primary" id="tr-go" type="button">${esc(L('Préparer le message', 'Prepare the message'))}</button></div><div id="tr-out" role="status"></div>` : ''}</section>`;
  }
  function bindField() {
    const go = $('#tr-go'); if (!go) return;
    go.onclick = async () => {
      const name = $('#tr-p').value.trim(), out = $('#tr-out');
      if (name.length < 2) { out.textContent = L('Indiquez le prestataire.', 'Enter the provider.'); return; }
      go.disabled = true;
      try {
        const tok = await window.AngorAccount.rpc('terrain_demande', { p_event: e.id, p_title: title.slice(0, 300), p_place: e.place || null, p_date: e.date, p_provider: name });
        const u = v => new URL('terrain.html?t=' + tok + (v ? '&v=' + v : ''), location.href).toString(), t2 = { fr: e.title_fr || e.title, en: e.title_en || e.title };
        const subject = EN ? 'Can you confirm this event on site?' : 'Pouvez-vous confirmer cet événement sur place ?';
        const body = `Bonjour,\n\nNous suivons cet événement : ${t2.fr}${e.place ? ' (' + e.place + ')' : ''}.\nLe confirmez-vous ? Un clic suffit, sans compte :\nOui : ${u('oui')}\nNon : ${u('non')}\nJe ne sais pas : ${u('nsp')}\nLien valable 72 heures.\n\n---\n\nHello,\n\nWe are tracking this event: ${t2.en}${e.place ? ' (' + e.place + ')' : ''}.\nCan you confirm it? One click, no account needed:\nYes: ${u('oui')}&lang=en\nNo: ${u('non')}&lang=en\nI cannot tell: ${u('nsp')}&lang=en\nLink valid for 72 hours.`;
        out.innerHTML = `<textarea id="tr-t" rows="12" readonly style="width:100%;margin-top:10px;font:inherit;font-size:13px">${esc(body)}</textarea>
          <div class="inc-actions"><a class="tb-btn primary" href="mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}">${esc(L('Ouvrir dans ma messagerie', 'Open in my email'))}</a><button class="tb-btn" id="tr-c" type="button">${esc(L('Copier', 'Copy'))}</button></div>`;
        $('#tr-c').onclick = () => { const ta = $('#tr-t'); (navigator.clipboard ? navigator.clipboard.writeText(ta.value) : Promise.reject()).catch(() => { ta.select(); document.execCommand('copy'); }).then(() => { $('#tr-c').textContent = L('Copié', 'Copied'); }); };
      } catch (x) { out.textContent = /404|terrain_demande|PGRST202/.test((x.raw || '') + x.message) ? L('Service pas encore installé : lancez supabase/terrain.sql.', 'Service not installed yet: run supabase/terrain.sql.') : x.message; }
      go.disabled = false;
    };
  }
  main.innerHTML = `
    <article class="inc-card">
      <div class="inc-tags"><span class="inc-sev" style="background:${SEV[e.severity] || SEV[2]}">${esc(sev)}</span><span>${esc(cat)}</span>${e.place ? `<span>· ${esc(window.AngorLoc ? AngorLoc(e.place, lang) : e.place)}</span>` : ''}</div>
      <h1 translate="no">${esc(title)}</h1>${e.std ? `<p class="hint">${esc(L("Titre du journal : ", "Newspaper headline: "))}<span translate="no">${esc((EN ? e.src_en : e.src_fr) || e.title)}</span></p>` : ""}
      ${summary ? `<p class="inc-summary">${esc(summary)}</p>` : ''}
      ${AngorFacts.html(e, { ago: ago(e.date), when: fmt(e.date), place: ((window.AngorLoc ? AngorLoc(e.place, lang) : e.place) || (c ? c['name_' + lang] : '') || '—').split(' (')[0].slice(0, 70), prec: PREC[e.precision] || '',
        adm, admText: adm ? `${ADM_REL[adm[0]] || ''}, ${ADM_CRED[adm[1]] || ''}` : '', indep: corr.independent || 0 }, EN)}
      ${auto ? `<p class="inc-auto">${esc(L('Détection automatique à partir de la presse, non vérifiée : lieu et nature de l\'événement à confirmer avant toute décision.',
        'Automatic detection from the press, not verified: confirm the place and nature of the event before any decision.'))}</p>` : ''}
    </article>
    ${e.lat != null && e.lon != null ? `<section class="inc-card"><p class="inc-h">${esc(L('Localisation', 'Location'))}</p><div class="inc-map" id="inc-map"></div>
      <div class="inc-legend">${e.reach ? `<b>${esc(L('Rayon d\'action', 'Action radius'))}</b> : ${esc(AngorReach.text(e, EN))}. <a href="methode-rayon.html${EN ? '?lang=en' : ''}">${esc(L('Méthode', 'Method'))}</a>${e.reach_check ? `<br>${esc(AngorReach.check(e, EN))}.` : ''}` : r ? esc(L(`Cercle : rayon de l'alerte ≈ ${r} km (précision du lieu : ${PREC[e.precision].toLowerCase()})`, `Circle: alert radius ≈ ${r} km (location precision: ${PREC[e.precision].toLowerCase()})`))
        : esc(L('Lieu connu au pays près.', 'Location known to country level.'))}</div></section>` : ''}
    <section class="inc-card"><p class="inc-h">${esc(L('Fiche', 'Details'))}</p><dl class="inc-kv">
      <dt>${esc(L('Date de l\'incident', 'Incident date'))}</dt><dd>${esc(fmt(e.date))} <span class="hint">(${esc(ago(e.date))})</span></dd>
      <dt>${esc(L('Lieu', 'Place'))}</dt><dd>${esc((window.AngorLoc ? AngorLoc(e.place, lang) : e.place) || '—')}</dd>
      <dt>${esc(L('Pays', 'Country'))}</dt><dd>${esc(c ? c['name_' + lang] : e.country || '—')}${lvl ? ` <span class="lvl" style="background:${RISK[lvl] || '#999'}">${esc(lvl)}</span> <span class="hint">${esc(((TAX.risk_levels || {})[lvl] || {})[lang] || '')}</span>` : ''}</dd>
      <dt>${esc(L('Précision', 'Precision'))}</dt><dd>${esc(PREC[e.precision] || '—')}</dd>
      ${adm ? `<dt>${esc(L('Cotation', 'Rating'))}</dt><dd><span class="adm">${esc(adm)}</span>${esc(ADM_REL[adm[0]] || '')}, ${esc(ADM_CRED[adm[1]] || '')}</dd>` : ''}
      ${corr.independent ? `<dt>${esc(L('Recoupement', 'Cross-check'))}</dt><dd>${esc(L(`${corr.independent} source(s) indépendante(s)`, `${corr.independent} independent source(s)`))}${(corr.kinds || []).length ? ' · ' + esc(corr.kinds.map(k => EN ? ({ presse: 'press', capteur: 'sensor', officiel: 'official', 'réseau social': 'social media' }[k] || k) : k).join(', ')) : ''}</dd>` : ''}
    </dl></section>
    ${followUp()}
    ${field()}
    <section class="inc-card"><p class="inc-h">${esc(L('Sources', 'Sources'))}</p><ul class="inc-src">${srcs.map(s => `<li>${s.url ? `<a href="${esc(s.url)}" rel="noopener noreferrer" target="_blank">${esc(s.name || s.site || s.url)}</a>` : esc(s.name || '—')}${s.title && s.title !== title ? ` <span class="hint" title="${esc(s.title)}">· ${esc(window.AngorLoc ? AngorLoc(s.title, lang) : s.title)}</span>` : ''}</li>`).join('')}</ul></section>
    <div class="inc-actions"><a class="tb-btn primary" href="${esc(mapUrl)}">${esc(L('Ouvrir sur la carte', 'Open on the map'))}</a>
      ${e.country ? `<a class="tb-btn" href="report.html#${encodeURIComponent(e.country)}">${esc(L('Rapport pays (PDF)', 'Country report (PDF)'))}</a>` : ''}</div>
    <p class="inc-foot">${esc(L('Angor Intelligence · outil d\'aide à la décision : informations non exhaustives, à vérifier.', 'Angor Intelligence · decision-support tool: information not exhaustive, to be checked.'))}</p>`;
  bindField();
  const box = $('#inc-map');
  if (box && window.L) {
    const m = window.L.map(box, { scrollWheelZoom: false, attributionControl: true }).setView([e.lat, e.lon], r ? (r <= 5 ? 14 : r <= 20 ? 11 : 8) : 5);
    window.L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}',   // v0.209 : rues et relief
      { maxZoom: 17, attribution: 'Tiles &copy; Esri — Esri, HERE, Garmin, &copy; OpenStreetMap' }).addTo(m);
    const zone = e.reach && AngorReach.draw(window.L, e, '#C8452C');   // v0.201
    if (zone) { zone.addTo(m); m.fitBounds(zone.getBounds(), { padding: [20, 20], maxZoom: 12 }); }
    else if (r) window.L.circle([e.lat, e.lon], { radius: r * 1000, color: '#C8452C', weight: 2, fillOpacity: 0.12 }).addTo(m);
    window.L.circleMarker([e.lat, e.lon], { radius: 8, color: '#fff', weight: 3, fillColor: SEV[e.severity] || SEV[2], fillOpacity: 1 }).addTo(m);
  }
});
