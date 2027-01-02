/* Angor Intelligence – salle de crise (v0.231) : un écran à laisser ouvert pendant une crise.
   Pays suivis (choisis, ou « automatique » : alerte officielle en cours, avis durci depuis 72 h), pour chacun : alerte officielle, avis des
   cinq gouvernements et leur mouvement, espace aérien, faits graves de 24 h, recommandation motivée ; puis le fil de ce qui vient de
   changer, la note de relève (gardée sur cet appareil) et l'âge de chaque source. « Copier la situation » produit un texte prêt à
   envoyer. Rien n'est envoyé en ligne. salle.html?pays=QA,BH,KW */
(window.AngorVault ? window.AngorVault.ready : f => f())(function () {
  'use strict';
  const A = window.AngorAvis, $ = s => document.querySelector(s), esc = A.esc, main = $('#main');
  const get = (k, d) => { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } }, put = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* navigation privée */ } };
  const th = get('vs-theme', null); if (th) document.documentElement.dataset.theme = th;
  const lang = (window.AngorLang || get('vs-lang', 'fr')) === 'en' ? 'en' : 'fr', L = (fr, en) => (lang === 'en' ? en : fr), LOC = lang === 'en' ? 'en-GB' : 'fr-FR';
  const C = {}; ((window.VS_COUNTRIES || {}).features || []).forEach(f => { C[f.properties.iso2] = f.properties; });
  const name = iso => (C[iso] || {})['name_' + lang] || iso, flag = iso => (/^[A-Z]{2}$/.test(iso) ? `<img class="flag" src="vendor/flags/${iso.toLowerCase()}.svg" alt="">` : '');
  const RISK_COLORS = { 1: '#5FA37C', 2: '#8E9F3C', 3: '#C08A2A', 4: '#C66A28', 5: '#C73E4D' }, SEV = { 1: '#6F9F98', 2: '#C9A03A', 3: '#C66A28', 4: '#8E1F1F' };
  const TZ = { QA: 'Asia/Qatar', BH: 'Asia/Bahrain', KW: 'Asia/Kuwait', AE: 'Asia/Dubai', SA: 'Asia/Riyadh', OM: 'Asia/Muscat', JO: 'Asia/Amman', IQ: 'Asia/Baghdad', IR: 'Asia/Tehran', IL: 'Asia/Jerusalem', PS: 'Asia/Gaza', LB: 'Asia/Beirut', SY: 'Asia/Damascus',
    YE: 'Asia/Aden', TR: 'Europe/Istanbul', EG: 'Africa/Cairo', UA: 'Europe/Kyiv', RU: 'Europe/Moscow', BY: 'Europe/Minsk', FR: 'Europe/Paris', GB: 'Europe/London', DE: 'Europe/Berlin', CU: 'America/Havana', HT: 'America/Port-au-Prince', VE: 'America/Caracas',
    CO: 'America/Bogota', MX: 'America/Mexico_City', PK: 'Asia/Karachi', IN: 'Asia/Kolkata', AF: 'Asia/Kabul', BD: 'Asia/Dhaka', MM: 'Asia/Yangon', TH: 'Asia/Bangkok', CN: 'Asia/Shanghai', TW: 'Asia/Taipei', JP: 'Asia/Tokyo', KR: 'Asia/Seoul', ML: 'Africa/Bamako',
    NE: 'Africa/Niamey', BF: 'Africa/Ouagadougou', TD: 'Africa/Ndjamena', SD: 'Africa/Khartoum', SS: 'Africa/Juba', ET: 'Africa/Addis_Ababa', SO: 'Africa/Mogadishu', KE: 'Africa/Nairobi', NG: 'Africa/Lagos', CD: 'Africa/Kinshasa', CF: 'Africa/Bangui',
    LY: 'Africa/Tripoli', TN: 'Africa/Tunis', DZ: 'Africa/Algiers', MA: 'Africa/Casablanca', CY: 'Asia/Nicosia', GE: 'Asia/Tbilisi', AM: 'Asia/Yerevan', AZ: 'Asia/Baku', MD: 'Europe/Chisinau', RS: 'Europe/Belgrade', CI: 'Africa/Abidjan', SN: 'Africa/Dakar', MZ: 'Africa/Maputo', ZA: 'Africa/Johannesburg' };
  const clock = tz => { try { return new Date().toLocaleTimeString(LOC, { timeZone: tz, hour: '2-digit', minute: '2-digit' }); } catch (e) { return ''; } };
  const D = () => window.VS_DATA || {}, KEY = 'angor-salle', NOTE = 'angor-salle-note';
  const title = e => (lang === 'fr' ? e.title_fr : e.title_en) || (window.AngorLoc ? window.AngorLoc(e.title, lang) : e.title) || '';
  const q = (new URLSearchParams(location.search).get('pays') || '').toUpperCase().split(',').filter(x => C[x]);
  let picked = q.length ? q : get(KEY, []), auto = !picked.length, follow = [];

  function automatic() {
    const s = {}, add = (iso, n) => { if (C[iso]) s[iso] = (s[iso] || 0) + n; };
    (D().alertes_locales || []).forEach(a => add(a.iso, a.status === 'active' ? 50 : 25));
    A.changes(D(), 72).filter(x => x.dir === 'up').forEach(x => add(x.iso, 4 * (x.to || 1)));
    (D().hotspots || []).forEach(h => add(h.iso, h.score || 10));
    return Object.keys(s).sort((a, b) => s[b] - s[a]).slice(0, 8);
  }
  const grave = (iso, h) => (D().events || []).filter(e => e.country === iso && e.severity >= 3 && A.hours(e.date, Date.now()) <= h && !(e.verified && e.verified.status === 'false')).sort((a, b) => b.severity - a.severity || Date.parse(b.date) - Date.parse(a.date));
  function gov(iso) {
    const adv = ((D().countries || {})[iso] || {}).advisories || {}, mv = {}; A.changes(D(), 72, [iso]).forEach(x => { if (!mv[x.src]) mv[x.src] = x.dir; });
    return Object.entries(adv).sort(([a], [b]) => A.GOV.findIndex(g => g[0] === a) - A.GOV.findIndex(g => g[0] === b))
      .map(([s, a]) => ({ src: s, name: A.govName(s, lang), level: a.base != null ? a.base : a.level, move: mv[s] || '', url: a.url }));
  }
  function tile(iso) {
    const r = (D().countries || {})[iso] || {}, al = A.alert(D(), iso, lang), sky = A.air(D(), iso, lang), ev = grave(iso, 24), adv = A.advise(D(), iso), gp = A.gap(D(), iso, lang);
    return `<article class="sc-tile r${adv.level}"><div class="sc-h"><span class="sc-lv" style="background:${RISK_COLORS[r.level] || '#8A8476'}" title="${esc(L('Niveau de risque Angor', 'Angor risk level'))}">${esc(r.level || '–')}</span>${flag(iso)}<h2>${esc(name(iso))}</h2><span class="tm" data-tz="${TZ[iso] || ''}">${esc(TZ[iso] ? clock(TZ[iso]) : '')}</span></div>
      ${al && al.state ? `<div class="sc-al ${al.state}">${esc(al.text)}</div>` : ''}
      <div class="sc-gov">${gov(iso).map(g => `<span>${esc(g.name)} ${A.pill(g.level, lang)}${g.move ? `<span class="${g.move}" title="${esc(g.move === 'up' ? L('durci depuis 72 h', 'tightened in 72 h') : L('assoupli depuis 72 h', 'eased in 72 h'))}">${g.move === 'up' ? '▲' : '▼'}</span>` : ''}</span>`).join('')}</div>
      ${gp ? `<div class="hint">${esc(gp)}</div>` : ''}
      <div class="sc-x"><b>${esc(L('Espace aérien', 'Airspace'))}</b> ${esc(sky.text || L('aucune restriction relevée', 'no restriction found'))}</div>
      <div class="sc-x"><b>${esc(ev.length ? L(`${ev.length} fait${ev.length > 1 ? 's graves' : ' grave'} en 24 h`, `${ev.length} serious in 24 h`) : L('Aucun fait grave en 24 h', 'Nothing serious in 24 h'))}</b>${ev.slice(0, 2).map(e => `<a class="top" href="incident.html?e=${encodeURIComponent(e.id)}" target="_blank" rel="noopener">${esc(title(e))}</a>`).join('')}</div>
      <div class="sc-adv"><b>${esc(L('Recommandation', 'Recommendation'))}</b> ${esc(L(adv.fr, adv.en))} <a href="comparer.html?pays=${iso}#criteres" target="_blank" rel="noopener">${esc(L('Critères', 'Criteria'))}</a></div></article>`;
  }
  const KINDS = { alerte: ['#B3322A', 'Menace relevée, population appelée à se mettre à l’abri', 'Threat raised, population told to take shelter'], levee: ['#3C7A57', 'Menace écartée, alerte levée', 'Threat over, alert lifted'], defense: ['#C66A28', 'Défense aérienne en action', 'Air defences engaged'], fait: ['#8E1F1F', 'Lieu touché', 'Site hit'], ciel: ['#2F6FB3', 'Espace aérien fermé', 'Airspace closed'], ciel_ok: ['#3C7A57', 'Espace aérien rouvert', 'Airspace reopened'] };
  function timeline() {
    const out = [], set = new Set(follow);
    A.changes(D(), 72, set).forEach(x => { const s = A.sentence(x, lang); out.push({ at: x.at, day: x.day, c: A.COLORS[s.to] || '#8A8476', iso: x.iso, t: `${s.gov} : ${s.from} → ${s.to}, ${s.text}`, m: L('Avis aux voyageurs', 'Travel advisory'), url: x.url }); });
    (D().alertes_locales || []).filter(a => set.has(a.iso)).forEach(a => (a.log || []).forEach(x => { const k = KINDS[x.k] || ['#8A8476', x.k, x.k]; const e = (D().events || []).find(y => y.url === x.url), own = ['alerte', 'levee', 'defense'].includes(x.k); out.push({ at: x.at, c: k[0], iso: a.iso, t: own ? L(k[1], k[2]) : e ? title(e) : x.title, m: own ? `${lang === 'en' && x.title_en || x.title} · ${a.source}` : `${L(k[1], k[2])} · ${a.source}`, url: x.url }); }));
    const seen = new Set(out.map(x => x.url));
    follow.forEach(iso => grave(iso, 48).forEach(e => { if (!seen.has(e.url)) out.push({ at: e.date, c: SEV[e.severity], iso, t: title(e), m: e.source === 'Press' ? L('Presse', 'Press') : e.source, url: `incident.html?e=${encodeURIComponent(e.id)}` }); }));
    return out.sort((a, b) => Date.parse(b.at) - Date.parse(a.at)).slice(0, 60);
  }
  const hm = (t, tz) => new Date(t).toLocaleTimeString(LOC, { hour: '2-digit', minute: '2-digit', timeZone: tz }), dm = t => new Date(t).toLocaleDateString(LOC, { day: '2-digit', month: '2-digit' });
  /** Situation en texte simple : pour un message, un point de situation ou la relève. */
  function sitrep() {
    const now = new Date(), lines = [`${L('POINT DE SITUATION', 'SITUATION REPORT')} – ${now.toLocaleString(LOC, { dateStyle: 'long', timeStyle: 'short' })} (${L('données Angor de', 'Angor data from')} ${hm(D().generated)})`, ''];
    follow.forEach(iso => {
      const al = A.alert(D(), iso, lang), sky = A.air(D(), iso, lang), ev = grave(iso, 24), adv = A.advise(D(), iso);
      lines.push(name(iso).toUpperCase() + ` – ${L('risque', 'risk')} ${((D().countries || {})[iso] || {}).level || '?'}/5`);
      if (al && al.state) lines.push('• ' + al.text);
      lines.push('• ' + L('Avis : ', 'Advisories: ') + gov(iso).map(g => `${g.name} ${g.level}/4${g.move === 'up' ? L(' (durci)', ' (tightened)') : g.move === 'down' ? L(' (assoupli)', ' (eased)') : ''}`).join(', '));
      if (sky.text) lines.push('• ' + L('Espace aérien : ', 'Airspace: ') + sky.text);
      ev.slice(0, 3).forEach(e => lines.push(`• ${hm(e.date)} ${title(e)}`));
      lines.push('• ' + L('Recommandation : ', 'Recommendation: ') + L(adv.fr, adv.en), '');
    });
    const n = get(NOTE, ''); if (n) lines.push(L('NOTE DE RELÈVE', 'HANDOVER NOTE'), n, '');
    lines.push(L('Sources ouvertes, aide à la décision : à recouper avant toute mesure.', 'Open sources, decision support: cross-check before acting.'));
    return lines.join('\n');
  }
  function clocks() { document.querySelectorAll('[data-tz]').forEach(el => { if (el.dataset.tz) el.textContent = clock(el.dataset.tz); }); }
  function draw() {
    if (!D().countries) { main.innerHTML = `<div class="card"><div class="msg warn">${esc(L('Données indisponibles : connectez-vous avec un compte validé.', 'Data unavailable: sign in with an approved account.'))}</div></div>`; return; }
    follow = auto ? automatic() : picked;
    const age = A.hours(D().generated, Date.now()), tl = timeline(), fr = A.freshness(D()), gaps = (D().avis_ecarts || []).slice(0, 12), known = Object.keys(D().countries).filter(i => C[i]).sort((a, b) => name(a).localeCompare(name(b), lang));
    main.className = 'wrap sc';
    main.innerHTML = `<div class="card sc-bar"><h1>${esc(L('Salle de crise', 'Crisis room'))}</h1><span class="sc-clock"><b data-tz="Europe/Paris">${clock('Europe/Paris')}</b><span>Paris</span></span><span class="sc-clock"><b data-tz="UTC">${clock('UTC')}</b><span>UTC</span></span>
        <span class="sc-clock"><b>${esc(hm(D().generated))}</b><span>${esc(L('données', 'data'))}${age > 1.5 ? ` · <strong style="color:#B3322A">${esc(L('âgées de ', 'aged ') + A.ago(D().generated, Date.now(), lang))}</strong>` : ''}</span></span><span class="sc-sp"></span>
        <span class="row no-print"><button class="btn small" id="copy">${esc(L('Copier la situation', 'Copy situation'))}</button><button class="btn small" id="full">${esc(L('Plein écran', 'Full screen'))}</button><button class="btn small" id="reload">${esc(L('Actualiser', 'Refresh'))}</button></span></div>
      <div class="sc-follow no-print"><span class="hint">${esc(auto ? L('Pays choisis automatiquement (alertes en cours, avis durcis) :', 'Countries picked automatically (alerts in progress, tightened advisories):') : L('Pays suivis :', 'Countries followed:'))}</span>
        ${follow.map(i => `<span class="chip">${esc(name(i))}<button type="button" data-rm="${i}" aria-label="${esc(L('Retirer ', 'Remove ') + name(i))}">×</button></span>`).join('')}
        <select class="i" id="add" aria-label="${esc(L('Ajouter un pays', 'Add a country'))}"><option value="">${esc(L('Ajouter un pays…', 'Add a country…'))}</option>${known.filter(i => !follow.includes(i)).map(i => `<option value="${i}">${esc(name(i))}</option>`).join('')}</select>
        ${auto ? '' : `<button class="btn small" id="auto">${esc(L('Choix automatique', 'Automatic choice'))}</button>`}</div>
      ${follow.length ? `<div class="sc-tiles">${follow.map(tile).join('')}</div>` : `<div class="card"><p>${esc(L('Aucune crise détectée : ni alerte officielle, ni avis durci depuis 72 heures. Ajoutez un pays pour le suivre.', 'No crisis detected: no official alert, no advisory tightened in 72 hours. Add a country to follow it.'))}</p></div>`}
      <div class="sc-two"><div class="card"><h2>${esc(L('Ce qui vient de changer', 'What just changed'))}</h2>${tl.length ? `<ol class="tl">${tl.map(x => `<li><time>${x.day ? '' : esc(hm(x.at))}<small>${esc(dm(x.at))}</small></time><i style="background:${x.c}"></i><div><b>${esc(name(x.iso))}</b> ${x.url ? `<a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.t)}</a>` : esc(x.t)}<div class="m">${esc(x.m)}</div></div></li>`).join('')}</ol>` : `<p class="hint">${esc(L('Rien de nouveau pour ces pays.', 'Nothing new for these countries.'))}</p>`}</div>
        <div class="sc-col"><div class="card"><h2>${esc(L('Note de relève', 'Handover note'))}</h2><textarea class="i" id="note" maxlength="4000" aria-label="${esc(L('Note de relève', 'Handover note'))}" placeholder="${esc(L('Décisions prises, personnes contactées (fonctions, pas de noms), points à surveiller…', 'Decisions taken, people contacted (roles, no names), points to watch…'))}">${esc(get(NOTE, ''))}</textarea>
            <p class="hint" id="note-s">${esc(L('Gardée sur cet appareil seulement. Elle est jointe au texte de « Copier la situation ».', 'Kept on this device only. It is added to the “Copy situation” text.'))}</p></div>
          ${gaps.length ? `<div class="card"><h2>${esc(L('Gouvernements en désaccord', 'Governments in disagreement'))}</h2><ul class="aj-list">${gaps.map(g => `<li class="aj"><span></span><div><div class="aj-t">${flag(g.iso)}<b>${esc(name(g.iso))}</b> ${esc(A.govName(g.src, lang))} ${A.pill(1, lang)}</div><div class="aj-m">${esc(g.others.map(([s, l]) => `${A.govName(s, lang)} ${l}`).join(', '))}${g.url ? ` · <a href="${esc(g.url)}" target="_blank" rel="noopener">${esc(L('vérifier', 'check'))}</a>` : ''}</div></div></li>`).join('')}</ul></div>` : ''}
          <div class="card"><h2>${esc(L('Fraîcheur des sources', 'Source freshness'))}</h2><div class="fr">${fr.map(s => `<div title="${esc(s.name)}"><i style="background:${s.ok ? '#3C7A57' : s.h == null ? '#8A8476' : '#B3322A'}"></i><span>${esc(s.name)}</span><b>${esc(s.at ? A.ago(s.at, Date.now(), lang) : '—')}</b></div>`).join('')}</div></div></div></div>`;
    const set = l => { picked = l; auto = !l.length; put(KEY, l); draw(); };
    main.querySelectorAll('[data-rm]').forEach(b => { b.onclick = () => set(follow.filter(i => i !== b.dataset.rm)); });
    $('#add').onchange = ev => { if (ev.target.value) set([...follow, ev.target.value].slice(0, 12)); };
    if ($('#auto')) $('#auto').onclick = () => set([]);
    $('#note').oninput = ev => put(NOTE, ev.target.value);
    $('#reload').onclick = () => location.reload();
    $('#full').onclick = () => { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen().catch(() => {}); };
    $('#copy').onclick = async ev => { const b = ev.currentTarget, txt = sitrep(); let ok = true; try { await navigator.clipboard.writeText(txt); } catch (e) { ok = false; }
      if (!ok) { $('#note-s').innerHTML = `<textarea class="i" rows="8" readonly>${esc(txt)}</textarea>`; $('#note-s textarea').select(); }
      const o = b.textContent; b.textContent = ok ? L('Copié', 'Copied') : L('À copier à la main', 'Copy by hand'); setTimeout(() => { b.textContent = o; }, 2500); };
  }
  document.title = L('Salle de crise', 'Crisis room') + ' – Angor Intelligence';
  draw(); setInterval(clocks, 15000);
  // relit les données toutes les 10 minutes, sauf pendant la saisie de la note
  setInterval(() => { if (document.activeElement !== $('#note') && document.visibilityState === 'visible') location.reload(); }, 600000);
});
