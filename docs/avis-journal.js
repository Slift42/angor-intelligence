/* Angor Intelligence – avis officiels qui bougent, alertes officielles, espace aérien et critères de départ / retour (v0.231).
   Lecture seule des données déjà publiées (window.VS_DATA : avis_journal, avis_ecarts, alertes_locales, countries[iso].air).
   Partagé par la carte (briefing, fiche pays), la vue « Salle de crise » et le comparateur de pays. Calculs testés sous Node
   (tests/test_avis_pages_v0231.py). Angor décrit et recommande ; la décision reste à la personne qui lit. */
(function () {
  'use strict';
  const H = 36e5, esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const COLORS = { 1: '#3C7A57', 2: '#C9A03A', 3: '#C66A28', 4: '#A8322A' };
  const GOV = [['MEAE (France)', 'FR', 'France', 'France'], ['FCDO (UK)', 'GB', 'Royaume-Uni', 'United Kingdom'], ['US State Dept', 'US', 'États-Unis', 'United States'],
    ['Auswärtiges Amt (DE)', 'DE', 'Allemagne', 'Germany'], ['Canada', 'CA', 'Canada', 'Canada'], ['DFAT (Australia)', 'AU', 'Australie', 'Australia']];
  const LEVELS = { fr: { 1: 'vigilance normale', 2: 'vigilance renforcée', 3: 'déconseillé sauf raison impérative', 4: 'formellement déconseillé' },
    en: { 1: 'normal precautions', 2: 'increased caution', 3: 'against all but essential travel', 4: 'against all travel' } };
  const gov = src => GOV.find(g => g[0] === src) || [src, '', src.replace(/\s*\(.*\)$/, ''), src.replace(/\s*\(.*\)$/, '')];
  const govName = (src, lang) => gov(src)[lang === 'en' ? 3 : 2];
  const when = (x, lang) => { const d = new Date(x.at), o = x.day ? { day: 'numeric', month: 'short' } : { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }; return d.toLocaleString(lang === 'en' ? 'en-GB' : 'fr-FR', o); };
  const hours = (at, now) => Math.max(0, (now - Date.parse(at)) / H);
  const ago = (at, now, lang) => { const h = hours(at, now); return h < 1 ? Math.round(h * 60) + ' min' : h < 48 ? Math.round(h) + ' h' : Math.round(h / 24) + (lang === 'en' ? ' d' : ' j'); };

  /** Changements de niveau des `h` dernières heures, pays choisis ou tous, le plus récent d'abord. */
  function changes(D, h, isos, now = Date.now()) {
    const want = isos && isos.size != null ? isos : isos ? new Set(isos) : null;
    return ((D || {}).avis_journal || []).filter(x => hours(x.at, now) <= h + (x.day ? 12 : 0) && (!want || want.has(x.iso)));
  }
  /** « France : 1 → 3, déconseillé sauf raison impérative » */
  function sentence(x, lang) {
    const L = LEVELS[lang === 'en' ? 'en' : 'fr'], zone = x.from === x.to, a = zone ? x.from_max : x.from, b = zone ? x.to_max : x.to;
    return { gov: govName(x.src, lang), from: a, to: b, text: L[b] || '', zone };
  }
  /** Synthèse pour le bandeau : pays durcis, du plus touché au moins touché. */
  function banner(D, now = Date.now(), h = 24) {
    const by = new Map(), all = changes(D, h, null, now);
    all.filter(x => x.dir === 'up').forEach(x => { const o = by.get(x.iso) || { iso: x.iso, n: 0, to: 0 }; o.n++; o.to = Math.max(o.to, x.from === x.to ? x.to_max : x.to); by.set(x.iso, o); });
    const up = [...by.values()].filter(o => o.to >= 3).sort((a, b) => b.to - a.to || b.n - a.n);
    return { up, down: new Set(all.filter(x => x.dir === 'down').map(x => x.iso)).size, last: all.length ? all[0].at : null };
  }
  function pill(l, lang) { return `<span class="aj-lv" style="background:${COLORS[l] || '#8A8476'}" title="${esc((LEVELS[lang === 'en' ? 'en' : 'fr'])[l] || '')}">${esc(l)}</span>`; }
  function row(x, env) {
    const s = sentence(x, env.lang), en = env.lang === 'en';
    return `<li class="aj ${x.dir}" data-iso="${esc(x.iso)}"><span class="aj-ar" aria-hidden="true">${x.dir === 'up' ? '▲' : '▼'}</span><div><div class="aj-t">${env.flag ? env.flag(x.iso) : ''}<b>${esc(env.name(x.iso))}</b> <span>${esc(s.gov)}</span> ${pill(s.from, env.lang)}<span aria-hidden="true">→</span>${pill(s.to, env.lang)}</div>
      <div class="aj-m">${esc(s.text)}${s.zone ? esc(en ? ' (part of the country)' : ' (une partie du pays)') : ''} · ${esc(x.day ? when(x, env.lang) : (en ? 'seen ' : 'relevé le ') + when(x, env.lang))}${x.url ? ` · <a href="${esc(x.url)}" target="_blank" rel="noopener">${en ? 'official page' : 'page officielle'}</a>` : ''}</div></div></li>`;
  }
  const list = (rows, env, max = 12) => `<ul class="aj-list">${rows.slice(0, max).map(x => row(x, env)).join('')}</ul>${rows.length > max ? `<p class="hint">${esc(env.lang === 'en' ? `+ ${rows.length - max} more` : `+ ${rows.length - max} autres`)}</p>` : ''}`;

  /** Désaccord entre gouvernements : phrase pour la fiche pays, ou ''. */
  function gap(D, iso, lang) {
    const g = ((D || {}).avis_ecarts || []).filter(e => e.iso === iso); if (!g.length) return '';
    const who = g.map(e => govName(e.src, lang)).join(', '), o = g[0].others.map(([s, l]) => `${govName(s, lang)} (${l})`).join(', ');
    return lang === 'en' ? `Governments disagree. Normal precautions: ${who}. Against travel: ${o}. Check the official page before relying on the lower level.`
      : `Les gouvernements ne disent pas la même chose. Vigilance normale : ${who}. Déconseillé : ${o}. Vérifiez la page officielle avant de vous fier au niveau le plus bas.`;
  }
  /** Alerte officielle d'un pays : {state: active | silent | lifted, text, url, log} ou null. « silent » : aucune levée vue depuis 12 h. */
  function alert(D, iso, lang, now = Date.now()) {
    const a = ((D || {}).alertes_locales || []).find(x => x.iso === iso); if (!a) return null;
    const en = lang === 'en', hm = t => new Date(t).toLocaleTimeString(en ? 'en-GB' : 'fr-FR', { hour: '2-digit', minute: '2-digit' }) + (hours(t, now) > 12 ? (en ? ' on ' : ' le ') + new Date(t).toLocaleDateString(en ? 'en-GB' : 'fr-FR', { day: 'numeric', month: 'short' }) : '');
    const n = (a.log || []).filter(x => x.k === 'alerte' && hours(x.at, now) <= 24).length;
    let state = null, text = '';
    if (a.status === 'active') {
      state = hours(a.at, now) > 12 ? 'silent' : 'active';
      text = state === 'active' ? (en ? `Official alert in progress since ${hm(a.at)}` : `Alerte officielle en cours depuis ${hm(a.at)}`)
        : (en ? `Official alert ${ago(a.at, now, lang)} ago, no lifting seen` : `Alerte officielle il y a ${ago(a.at, now, lang)}, levée non vue`);
    } else if (a.status === 'levee') { state = 'lifted'; text = en ? `Official alert lifted at ${hm(a.lifted)}` : `Alerte officielle levée à ${hm(a.lifted)}`; }
    if (n > 1) text += en ? ` (${n} alerts in 24 h)` : ` (${n} alertes en 24 h)`;
    return { state, text, n, url: a.url || (a.log[0] || {}).url, source: a.source, log: a.log || [], air: a.air || null };
  }
  /** Espace aérien en une phrase : annonce du pays lui-même (fermé, rouvert), puis avis des autorités. */
  function air(D, iso, lang, now = Date.now()) {
    const r = ((D || {}).countries || {})[iso] || {}, a = alert(D, iso, lang, now), en = lang === 'en', out = { level: 0, closed: false, text: '', until: null };
    if (a && a.air) {
      out.closed = a.air.status === 'ferme' && hours(a.air.at, now) <= 24;
      out.text = `${out.closed ? (en ? 'Closed by the authorities' : 'Fermé par les autorités') : a.air.status === 'ferme' ? (en ? 'Closure announced' : 'Fermeture annoncée') : (en ? 'Reopened' : 'Rouvert')} (${ago(a.air.at, now, lang)}). `;
    }
    if (r.air) { out.level = r.air.level; out.text += (en ? r.air.en : r.air.fr) || ''; out.until = r.air.until; }
    if (out.closed) out.level = 5;
    out.text = out.text.trim(); out.text = out.text.charAt(0).toUpperCase() + out.text.slice(1);
    return out;
  }

  /* ---------- critères de départ et de retour ---------- */
  const lv = a => Number(a && (a.base != null ? a.base : a.level)) || 0;
  /** Critères observés pour un pays. Chaque ligne : {id, fr, en, now (constat fr / en), out (seuil de départ atteint), back (condition de retour remplie)}.
      out et back peuvent être null : Angor ne peut pas le savoir, c'est à vérifier par vous. */
  function criteria(D, iso, now = Date.now()) {
    const r = ((D || {}).countries || {})[iso] || {}, adv = Object.entries(r.advisories || {}), L4 = adv.filter(([, a]) => lv(a) >= 4), L3 = adv.filter(([, a]) => lv(a) >= 3);
    const a = alert(D, iso, 'fr', now), s = air(D, iso, 'fr', now), names = (l, g) => l.map(([x]) => govName(x, g)).join(', ');
    const ev = ((D || {}).events || []).filter(e => e.country === iso && e.severity >= 3 && ['armed_conflict', 'attack', 'terrorism', 'unrest', 'political', 'crime'].includes(e.category) && !(e.verified && e.verified.status === 'false'));
    const age = e => hours(e.date, now), w1 = ev.filter(e => age(e) <= 72).length, last = ev.reduce((m, e) => Math.min(m, age(e)), Infinity);
    const ups = changes(D, 168, [iso], now).filter(x => x.dir === 'up').length, log = a ? a.log.filter(x => x.k === 'alerte') : [];
    const net = ((D || {}).events || []).filter(e => e.country === iso && /^(IODA|Cloudflare Radar)$/.test(e.source) && age(e) <= 48).length;
    const plural = (n, w) => `${n} ${w}${n > 1 ? 's' : ''}`;
    return [
      { id: 'avis', fr: 'Avis des gouvernements', en: 'Government advisories', out: L4.length >= 2 || L3.length >= 3, back: L4.length === 0 && L3.length <= 1 && !ups,
        seuil: ['2 gouvernements déconseillent formellement tout le pays, ou 3 le déconseillent', '2 governments advise against all travel, or 3 against all but essential travel'], retour: ['Plus aucun « formellement déconseillé », un seul « déconseillé » au plus, aucun durcissement en 7 jours', 'No “against all travel” left, one “against all but essential” at most, nothing tightened in 7 days'],
        now: [L4.length ? 'Formellement déconseillé : ' + names(L4, 'fr') + (L3.length > L4.length ? '. Déconseillé : ' + names(L3.filter(x => !L4.includes(x)), 'fr') : '') : L3.length ? 'Déconseillé : ' + names(L3, 'fr') : 'Aucun gouvernement ne déconseille tout le pays', L4.length ? 'Against all travel: ' + names(L4, 'en') + (L3.length > L4.length ? '. Against all but essential: ' + names(L3.filter(x => !L4.includes(x)), 'en') : '') : L3.length ? 'Against all but essential: ' + names(L3, 'en') : 'No government advises against the whole country'] },
      { id: 'alerte', fr: 'Alertes officielles à la population', en: 'Official alerts to the population', out: !!(a && (a.state === 'active' || a.n >= 3)), back: !a ? null : log.length === 0 && a.state !== 'active',
        seuil: ['Alerte en cours, ou 3 alertes en 24 heures', 'Alert in progress, or 3 alerts in 24 hours'], retour: ['Aucune alerte depuis 48 heures au moins', 'No alert for at least 48 hours'],
        now: [a && a.text ? a.text : 'Aucune relevée par Angor (source officielle suivie dans quelques pays seulement)', a && a.text ? alert(D, iso, 'en', now).text : 'None seen by Angor (official source followed in a few countries only)'] },
      { id: 'ciel', fr: 'Voies de sortie : espace aérien', en: 'Ways out: airspace', out: s.level >= 4, back: s.level <= 2 && !s.closed,
        seuil: ['Espace aérien fermé, ou interdit par une autorité', 'Airspace closed, or banned by an authority'], retour: ['Espace aérien ouvert, aucune interdiction en vigueur', 'Airspace open, no ban in force'],
        now: [s.text || 'Aucune restriction relevée', air(D, iso, 'en', now).text || 'No restriction found'] },
      { id: 'faits', fr: 'Violences graves', en: 'Serious violence', out: w1 >= 3, back: last > 14 * 24,
        seuil: ['3 faits graves ou plus en 72 heures', '3 or more serious incidents in 72 hours'], retour: ['Aucun fait grave depuis 14 jours', 'No serious incident for 14 days'],
        now: [w1 ? plural(w1, 'fait') + (w1 > 1 ? ' graves' : ' grave') + ' en 72 h' : last < Infinity ? `Dernier fait grave il y a ${Math.round(last / 24)} j` : 'Aucun fait grave dans la période chargée', w1 ? `${w1} serious in 72 h` : last < Infinity ? `Last serious incident ${Math.round(last / 24)} d ago` : 'No serious incident in the loaded period'] },
      { id: 'reseau', fr: 'Communications', en: 'Communications', out: net >= 1, back: net === 0,
        seuil: ['Coupure d’internet mesurée en 48 heures', 'Internet outage measured in 48 hours'], retour: ['Aucune coupure mesurée en 48 heures', 'No outage measured in 48 hours'],
        now: [net ? 'Coupure mesurée' : 'Aucune coupure mesurée', net ? 'Outage measured' : 'No outage measured'] }];
  }
  /* Ce qu'Angor ne peut pas voir : à cocher par vous (gardé sur l'appareil). [départ, retour] */
  const MANUAL = [
    { id: 'route', fr: ['Une sortie par la route ou par la mer n’est plus sûre', 'Une sortie de secours par la route ou par la mer est praticable'], en: ['A way out by road or sea is no longer safe', 'A backup way out by road or sea is usable'] },
    { id: 'vols', fr: ['Votre compagnie a suspendu ses vols', 'Les vols commerciaux ont repris depuis 7 jours'], en: ['Your airline has suspended flights', 'Commercial flights have run again for 7 days'] },
    { id: 'sante', fr: ['L’hôpital de référence n’est plus accessible', 'L’hôpital de référence est accessible et approvisionné'], en: ['The reference hospital is out of reach', 'The reference hospital is reachable and supplied'] },
    { id: 'assureur', fr: ['L’assureur ou l’assisteur limite sa couverture', 'L’assureur et l’assisteur confirment leur couverture par écrit'], en: ['The insurer or assistance company limits cover', 'The insurer and assistance company confirm cover in writing'] },
    { id: 'vie', fr: ['Eau, carburant, argent liquide ou électricité manquent', 'Eau, carburant, argent et électricité sont disponibles'], en: ['Water, fuel, cash or power is short', 'Water, fuel, cash and power are available'] },
    { id: 'site', fr: ['Une menace vise le site, l’entreprise ou votre secteur', 'Aucune menace connue ne vise le site ni votre secteur'], en: ['A threat targets the site, the company or your sector', 'No known threat targets the site or your sector'] }];
  /** Recommandation motivée : {level 0-4, fr, en, hits}. `manual` : ids cochés « départ ». */
  function advise(D, iso, manual = [], now = Date.now()) {
    const c = criteria(D, iso, now), hits = c.filter(x => x.out).length + manual.length, sky = c.find(x => x.id === 'ciel').out, al = alert(D, iso, 'fr', now), active = al && al.state === 'active';
    const road = manual.includes('route');
    // plancher : un avis défavorable, un durcissement récent ou un fait grave interdisent de conclure « suivi ordinaire »
    const A4 = Object.values((((D || {}).countries || {})[iso] || {}).advisories || {}), bad = A4.filter(x => lv(x) >= 3).length, worst = A4.some(x => lv(x) >= 4);
    const grave = c.find(x => x.id === 'faits').back === false, moved = changes(D, 72, [iso], now).some(x => x.dir === 'up');
    const floor = worst || bad >= 2 || (c.find(x => x.id === 'avis').out) ? 2 : bad || moved || grave || (al && al.n) ? 1 : 0;
    let level, fr, en;
    if (active || (sky && hits >= 3)) {
      level = 4;
      fr = (active ? 'Mise à l’abri sur place d’abord, en suivant les consignes officielles. ' : '') + (sky ? 'La voie aérienne n’est pas fiable : ' + (road ? 'aucune sortie sûre connue, rester à l’abri avec des réserves et préparer plusieurs itinéraires.' : 'étudier une sortie par la route ou par la mer, ne partir qu’avec un itinéraire confirmé.') : 'Départ du personnel non indispensable à la première accalmie, par vol commercial tant qu’il y en a.');
      en = (active ? 'Shelter in place first, following official instructions. ' : '') + (sky ? 'Air travel is not reliable: ' + (road ? 'no known safe way out, stay sheltered with supplies and prepare several routes.' : 'study a way out by road or sea and leave only with a confirmed route.') : 'Move out non-essential staff at the first lull, by commercial flight while they still run.');
    } else if (hits >= 3) { level = 3; fr = 'Réduire la présence au strict indispensable, tant que les vols commerciaux existent. Aucun nouveau départ vers le pays.'; en = 'Cut presence to the strict minimum while commercial flights still run. No new travel to the country.'; }
    else if (hits === 2 || floor === 2) { level = 2; fr = 'Préparer la relocalisation : listes à jour, documents, réservations modifiables. Reporter les missions non indispensables.'; en = 'Prepare relocation: up-to-date lists, documents, flexible bookings. Postpone non-essential missions.'; }
    else if (hits === 1 || floor === 1) { level = 1; fr = 'Renforcer le suivi : un point par jour, missions validées au cas par cas, itinéraire de repli connu.'; en = 'Step up monitoring: one check-in a day, missions approved case by case, fallback route known.'; }
    else { level = 0; fr = 'Aucun critère de départ atteint : suivi ordinaire.'; en = 'No departure trigger met: ordinary monitoring.'; }
    return { level, fr, en, hits, total: c.length + MANUAL.length };
  }
  /** Retour : nombre de conditions observables remplies, et ce qui manque. */
  function comeback(D, iso, now = Date.now()) {
    const c = criteria(D, iso, now), ok = c.filter(x => x.back === true), no = c.filter(x => x.back === false), unk = c.filter(x => x.back == null);
    return { ok: ok.length, no, unk, n: c.length, ready: !no.length };
  }
  const SRC_IDS = ['fr_advisories', 'uk_advisories', 'us_advisories', 'de_advisories', 'ca_advisories', 'dgac_survol', 'easa_czib', 'faa_restrictions', 'alertes_golfe', 'alertes_israel', 'us_embassy_alerts', 'telegram', 'gdelt_events'];
  /** Fraîcheur des sources clés : {id, name, h (heures depuis le dernier succès), ok} */
  function freshness(D, now = Date.now()) {
    return SRC_IDS.map(id => ((D || {}).status || []).find(s => s.id === id)).filter(Boolean)
      .map(s => ({ id: s.id, name: s.name, at: s.last_success || null, h: s.last_success ? hours(s.last_success, now) : null, ok: !!s.ok && s.last_success && hours(s.last_success, now) < 6 }));
  }
  window.AngorAvis = { COLORS, GOV, LEVELS, MANUAL, changes, sentence, banner, row, list, pill, gap, alert, air, criteria, advise, comeback, freshness, govName, when, ago, hours, esc };
})();
