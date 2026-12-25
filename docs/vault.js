/* Angor Intelligence – chargement des données (v0.22).
   En ligne, les données détaillées (incidents complets, fil, notes de risque, alerte précoce, rapports, fiches pays…) ne
   sont plus publiées sur le site : le robot les dépose dans le compartiment privé « angor-data » de Supabase
   (veille/vault.py), que la base ne laisse lire qu'aux comptes validés. Ce fichier :
   - décide du mode : « member » (compte validé : données du coffre), « pending » (compte en attente), « guest » (visiteur :
     carte allégée data/guest.js, ou page verrouillée), « local » (comptes non configurés ou usage sur le PC : fichiers de
     docs/data comme avant) ;
   - charge les fichiers demandés par la page (attribut data-need), puis lance le code de la page (AngorVault.ready) ;
   - sert les chargements différés (AngorVault.script) : rapports, fiches pays, archives, alerte précoce…
   Une copie des données réservées est gardée sur l'appareil (cache « angor-vault ») pour la consultation hors ligne ;
   elle est effacée à la déconnexion (account.js). */
(function () {
  'use strict';
  const me = document.currentScript;
  const CFG = window.VS_CONFIG || {};
  const A = window.AngorAccount;
  const BUCKET = CFG.vault && CFG.vault.bucket;
  const active = !!(BUCKET && A && A.enabled);
  // même liste que veille/vault.py (PUBLIC, PUBLIC_DIRS)
  const PUBLIC = new Set(['config.js', 'countries.js', 'legal.js', 'providers.js', 'cities.js', 'villes.js', 'factbook.js', 'guides.js', 'guest.js', 'i18n_en.js']);
  // v0.185 : traductions d'un fichier (veille/traduction.py, SPEC), publiques si le fichier l'est
  const TR_FILES = new Set(['data', 'data_older', 'calendar', 'reports', 'practical', 'chains', 'fiabilite', 'foresight', 'guides', 'providers', 'factbook', 'econ', 'profiles']);
  const MISSING = { 'data.js': 'VS_DATA_MISSING', 'profiles.js': 'VS_PROFILES_MISSING', 'econ.js': 'VS_ECON_MISSING' };
  const need = ((me && me.dataset.need) || '').split(/\s+/).filter(Boolean);
  const guestFile = me && me.dataset.guest;
  const done = new Set();
  const queue = [];
  let started = false;

  const relOf = src => { const m = String(src).match(/(?:^|\/)data\/([^?#]+)/); return m ? m[1] : null; };
  const isPrivate = rel => !!rel && !PUBLIC.has(rel.replace(/^tr\/(.+)\.(fr|en)\.js$/, '$1.js')) && !rel.startsWith('history/');
  /* Fichier « window.VS_X = {...}; » (ou « (window.VS_X = window.VS_X || {})['FR'] = {...}; ») : lu comme du JSON, jamais
     exécuté (v0.174 : plus rapide qu'eval, et la politique de sécurité des pages interdit eval). Une forme inattendue passe par
     une balise script sur une copie en mémoire (blob:). */
  function assign(text) {
    let s = text.trim().replace(/^\/\*[\s\S]*?\*\/\s*/, '');
    const init = s.match(/^window\.(VS_\w+)\s*=\s*window\.\1\s*\|\|\s*\{\};?\s*/);
    if (init) s = s.slice(init[0].length);
    const m = s.match(/^(?:window\.(VS_\w+)|\(window\.(VS_\w+)\s*=\s*window\.\2\s*\|\|\s*\{\}\))(?:\[(?:"([^"\\]*)"|'([^'\\]*)')\])?\s*=\s*/);
    if (!m) return false;
    let v;
    try { v = JSON.parse(s.slice(m[0].length).replace(/;\s*$/, '')); } catch (e) { return false; }
    const name = m[1] || m[2], key = m[3] ?? m[4];
    if (key == null) window[name] = v; else (window[name] = window[name] || {})[key] = v;
    return true;
  }
  async function runText(text) {
    if (assign(text)) return;
    const u = URL.createObjectURL(new Blob([text], { type: 'text/javascript' }));
    try { await tag(u); } finally { URL.revokeObjectURL(u); }
  }
  function tag(src) {
    return new Promise((ok, ko) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = ko; document.head.appendChild(s); });
  }
  async function cacheGet(rel) {
    try { const c = await caches.open('angor-vault'); const r = await c.match('/vault/' + rel); return r ? r.text() : null; } catch (e) { return null; }
  }
  function cachePut(rel, text) {
    try { caches.open('angor-vault').then(c => c.put('/vault/' + rel, new Response(text))).catch(() => {}); } catch (e) { /* stockage indisponible */ }
  }
  /** Texte d'un fichier réservé : coffre Supabase, ou copie locale si le réseau manque. */
  async function privText(rel) {
    try {
      const text = await A.storageText(BUCKET, rel);
      cachePut(rel, text);
      return text;
    } catch (e) {
      if (!e.status) { const c = await cacheGet(rel); if (c != null) { api.offline = true; return c; } }
      throw e;
    }
  }
  async function loadPrivate(rel) { await runText(await privText(rel)); done.add(rel); }

  /* Traductions (v0.185) : le robot publie data/tr/<fichier>.<langue>.js ({empreinte du texte d'origine : traduction}) ; elles
     arrivent avec le fichier, dans la langue affichée. AngorMem(texte) rend la traduction, ou '' si le texte est déjà dans
     cette langue ou pas encore traduit ; AngorLoc(texte) rend toujours un texte à afficher. */
  let trLang = 'fr';
  try { trLang = JSON.parse(localStorage.getItem('vs-lang')) || (CFG.default_lang || 'fr'); } catch (e) { /* défaut */ }
  try {   // ?lang= vaut pour toute la page (lien d'un e-mail) : réglage partagé, lu ensuite par le code de la page
    const q = new URLSearchParams(location.search).get('lang');
    if (q === 'en' || q === 'fr') { trLang = q; localStorage.setItem('vs-lang', JSON.stringify(q)); }
  } catch (e) { /* adresse illisible */ }
  trLang = trLang === 'en' ? 'en' : 'fr';
  const trFiles = new Set(), trAsked = {}, trCache = { fr: new Map(), en: new Map() };
  function trKey(text) {   // cyrb53 en base 36, même calcul que veille/traduction.py (key_of)
    let a = 0xDEADBEEF, b = 0x41C6CE57;
    for (let i = 0; i < text.length; i++) { const c = text.charCodeAt(i); a = Math.imul(a ^ c, 2654435761); b = Math.imul(b ^ c, 1597334677); }
    a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
    b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
    return (4294967296 * (2097151 & b) + (a >>> 0)).toString(36);
  }
  window.AngorMem = (text, lang) => {
    if (!text || typeof text !== 'string') return '';
    const l = lang === 'en' || lang === 'fr' ? lang : trLang, c = trCache[l];
    if (c.has(text)) return c.get(text);
    const k = trKey(text.replace(/[ \t\n\r\f\v\u00a0]+/g, ' ').replace(/^ | $/g, ''));
    let out = '';
    for (const name in window.VS_TR || {}) if (name.endsWith('.' + l) && Object.prototype.hasOwnProperty.call(window.VS_TR[name], k)) { out = window.VS_TR[name][k]; break; }
    c.set(text, out);
    return out;
  };
  window.AngorLoc = (text, lang) => window.AngorMem(text, lang) || text || '';
  function loadTr(rel, lang = trLang) {
    const name = String(rel || '').replace(/\.js$/, '');
    if (!CFG.tr || !(TR_FILES.has(name) || name.startsWith('country/'))) return Promise.resolve();
    trFiles.add(rel);
    const f = `tr/${name}.${lang}.js`;
    if (active && isPrivate(f) && !(A && A.session)) return Promise.resolve();
    return trAsked[f] = trAsked[f] || (active && isPrivate(f) ? loadPrivate(f) : tag('data/' + f)).then(() => trCache[lang].clear(), () => {});   // absente : texte d'origine
  }

  const api = {
    active, mode: active ? 'guest' : 'local', offline: false, error: null,
    /** Lance fn quand les données de la page sont prêtes (une seule fois). */
    ready(fn) { if (started) fn(); else queue.push(fn); },
    loaded(src) { return done.has(relOf(src)); },
    /** Chargement différé d'un fichier de données (public : balise script ; réservé : coffre, comptes validés). */
    script(src) {
      const rel = relOf(src);
      if (!active || !isPrivate(rel)) return tag(src).then(() => loadTr(rel));
      if (api.mode !== 'member') return Promise.reject(new Error('reserved'));
      if (done.has(rel)) return Promise.resolve();
      return Promise.all([loadPrivate(rel), loadTr(rel)]).then(() => {});
    },
    /** Changement de langue sans recharger la page : traductions des fichiers déjà lus. */
    setLang(l) { trLang = l === 'en' ? 'en' : 'fr'; return Promise.all([...trFiles].map(rel => loadTr(rel))); },
    /** Texte brut d'un fichier de données (contrôle de fraîcheur du bouton Actualiser). */
    text(src) {
      const rel = relOf(src);
      if (active && isPrivate(rel)) return api.mode === 'member' ? A.storageText(BUCKET, rel) : Promise.reject(new Error('reserved'));
      return fetch(src + (src.includes('?') ? '&' : '?') + 't=' + Date.now(), { cache: 'no-store' }).then(r => r.text());
    },
    /** Page réservée (rapport, brief) ouverte sans compte validé : invitation à se connecter. */
    lock(pending) {
      const box = document.createElement('div');
      box.className = 'vault-lock';
      box.setAttribute('style', 'position:fixed;inset:0;z-index:99999;display:grid;place-items:center;padding:16px;background:rgba(13,24,40,.55);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);font:15px/1.5 Inter,system-ui,sans-serif');
      box.innerHTML = `<div style="max-width:420px;width:100%;background:#fff;color:#13263D;border-radius:16px;padding:24px;box-shadow:0 20px 60px rgba(0,0,0,.35)">
        <div style="font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#5E6B78">Angor Intelligence</div>
        <h2 style="margin:6px 0 8px;font-size:20px">${pending ? 'Compte en attente de validation' : 'Réservé aux comptes validés'}</h2>
        <p style="margin:0 0 16px;color:#3A4A5B">${pending ? 'Votre compte doit être validé par un administrateur avant d\'accéder aux rapports et aux analyses.'
          : 'Les rapports pays, briefs et analyses détaillées sont accessibles aux comptes validés. Connectez-vous ou créez un compte.'}</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap"><a href="compte.html" style="background:#13263D;color:#fff;padding:9px 14px;border-radius:9px;text-decoration:none;font-weight:600">${pending ? 'Mon compte' : 'Se connecter'}</a>
        ${pending ? '' : '<a href="compte.html?mode=signup" style="border:1px solid #CBD5E1;color:#13263D;padding:9px 14px;border-radius:9px;text-decoration:none;font-weight:600">Créer un compte</a>'}
        <a href="index.html" style="color:#13263D;padding:9px 6px;font-weight:600">Carte</a></div></div>`;
      document.body.appendChild(box);
    },
  };
  window.AngorVault = api;

  async function boot() {
    // guides, prestataires, Factbook… chargés par la page elle-même, parfois après ce script : lus une fois la page entière connue
    const late = (document.readyState === 'loading' ? new Promise(ok => document.addEventListener('DOMContentLoaded', ok, { once: true })) : Promise.resolve())
      .then(() => Promise.all([...document.querySelectorAll('script[src*="data/"]')].map(s => loadTr(relOf(s.src)))));
    const extra = need.map(f => () => loadTr(f));
    if (!active) {   // comptes non configurés ou fichiers locaux : comme avant
      await Promise.all(need.map(f => tag('data/' + f).then(() => done.add(f), () => { if (MISSING[f]) window[MISSING[f]] = true; })));
      await Promise.all([...extra.map(f => f()), late]);
      return;
    }
    await Promise.all(need.filter(f => !isPrivate(f)).map(f => tag('data/' + f).then(() => done.add(f), () => {})));
    const priv = need.filter(isPrivate);
    if (A.session && priv.length) {
      const rest = priv.slice(1).map(f => privText(f).then(x => ({ x }), () => ({})));   // demandés en même temps que le premier (v0.195)
      const moreTr = need.map(f => loadTr(f));
      try {
        await loadPrivate(priv[0]);          // le premier fichier tranche : la base ne le donne qu'à un compte validé
        api.mode = 'member';
      } catch (e) {
        // refus (400/403/404) : compte pas encore validé, ou données pas encore publiées par le robot
        let p = null;
        try { p = await A.profile(); } catch (x) { p = null; }
        if (p && (p.status === 'approved' || p.role === 'admin')) { api.mode = 'member'; api.error = 'unpublished'; if (MISSING[priv[0]]) window[MISSING[priv[0]]] = true; }
        else api.mode = p ? 'pending' : 'guest';
      }
      if (api.mode === 'member') {
        await Promise.all([...priv.slice(1).map((f, i) => rest[i].then(async r => { if (r.x == null) throw new Error(f); await runText(r.x); done.add(f); })
          .catch(() => { if (MISSING[f]) window[MISSING[f]] = true; })), ...moreTr, late]);
      }
    } else if (A.session && !priv.length) {
      api.mode = 'member';
    }
    if (api.mode !== 'member') {
      if (guestFile) await tag('data/' + guestFile).catch(() => { window.VS_DATA_MISSING = true; });
      else { started = true; api.lock(api.mode === 'pending'); return; }   // page réservée : le code de la page ne démarre pas
    }
  }
  /** Chargement par période (v0.48) : data.js ne porte que les incidents récents. Une page qui déclare aussi
      data_older.js (rapports, brief, coordination…) reçoit les incidents plus anciens fusionnés dans VS_DATA.events,
      quel que soit l'ordre d'arrivée des deux fichiers. La carte, elle, les charge à la demande (app.js). */
  function mergeOlder() {
    const D = window.VS_DATA, older = window.VS_DATA_OLDER;
    if (!D || !Array.isArray(D.events) || !Array.isArray(older)) return;
    const known = new Set(D.events.map(e => e.id));
    older.forEach(e => { if (!known.has(e.id)) D.events.push(e); });
    window.VS_DATA_OLDER = null;
    if (D.older) D.older.merged = true;
  }
  api.mergeOlder = mergeOlder;
  function go() { mergeOlder(); started = true; queue.splice(0).forEach(fn => { try { fn(); } catch (e) { setTimeout(() => { throw e; }); } }); }
  boot().then(() => { if (!document.querySelector('.vault-lock')) go(); }, () => go());
})();
