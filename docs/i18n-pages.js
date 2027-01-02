/* Angor Intelligence – version anglaise des pages hors carte (v0.37).
   Langue partagée avec la carte : localStorage « vs-lang » (« fr » par défaut), ou ?lang=en / ?lang=fr dans l'adresse.
   En anglais, chaque texte français de la page (texte, placeholder, title, aria-label, alt, boîtes de dialogue) est
   remplacé par sa traduction (docs/data/i18n_en.js, construit par tools/i18n_build.py depuis tools/i18n_en.json),
   y compris les contenus ajoutés ensuite par les scripts (MutationObserver). Les dates s'affichent au format anglais.
   Les données (titres d'articles, messages, noms saisis) ne sont pas traduites : un élément marqué translate="no" ou
   .notranslate est laissé tel quel. Un bouton EN / FR est ajouté dans l'en-tête de chaque page. */
(function () {
  'use strict';
  let lang = 'fr';
  try { lang = JSON.parse(localStorage.getItem('vs-lang')) || 'fr'; } catch (e) { /* défaut */ }
  try {
    const q = new URLSearchParams(location.search).get('lang');
    if (q === 'en' || q === 'fr') { lang = q; localStorage.setItem('vs-lang', JSON.stringify(q)); }
  } catch (e) { /* */ }
  lang = lang === 'en' ? 'en' : 'fr';
  window.AngorLang = lang;
  const EN = lang === 'en';
  // données bilingues : {fr, en} → texte de la langue choisie ; pick(o, 'name') lit name_en / name_fr
  window.AngorPick = (o, key) => {
    if (!o) return '';
    if (key) return (EN ? o[key + '_en'] || o[key + '_fr'] : o[key + '_fr'] || o[key + '_en']) || '';
    return (EN ? o.en || o.fr : o.fr || o.en) || '';
  };
  // titre d'un événement : en anglais, la traduction anglaise si elle existe, sinon le titre d'origine
  window.AngorTitle = e => (e && ((EN ? e.title_en : e.title_fr) || (window.AngorMem && window.AngorMem(e.title, lang)) || e.title)) || '';

  function toggle() {
    if (document.getElementById('vs-lang-toggle')) return;
    const b = document.createElement('button');
    b.type = 'button'; b.id = 'vs-lang-toggle'; b.className = 'btn small'; b.setAttribute('translate', 'no');
    b.textContent = lang === 'en' ? 'FR' : 'EN';
    b.title = lang === 'en' ? 'Version française' : 'English version';
    b.onclick = () => { try { localStorage.setItem('vs-lang', JSON.stringify(lang === 'en' ? 'fr' : 'en')); } catch (e) { /* */ }
      const u = new URL(location.href); u.searchParams.delete('lang'); location.href = u.toString(); };
    const h = document.querySelector('header.top') || document.querySelector('header');
    if (h) h.appendChild(b);
    else { b.style.cssText = 'position:fixed;top:10px;right:10px;z-index:9999'; document.body.appendChild(b); }
  }
  const ready = f => document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', f) : f();
  ready(toggle);
  if (lang !== 'en') return;

  document.documentElement.lang = 'en';
  // dates et nombres : les scripts demandent « fr-FR » ; en anglais, on sert le format britannique
  const swap = l => (l === 'fr-FR' || l === 'fr') ? 'en-GB' : (Array.isArray(l) ? l.map(swap) : l);
  for (const [proto, names] of [[Date.prototype, ['toLocaleDateString', 'toLocaleString', 'toLocaleTimeString']],
    [Number.prototype, ['toLocaleString']]]) {
    for (const n of names) {
      const f = proto[n];
      proto[n] = function (l, o) { return f.call(this, swap(l), o); };
    }
  }
  const IDF = Intl.DateTimeFormat, INF = Intl.NumberFormat;
  Intl.DateTimeFormat = function (l, o) { return new IDF(swap(l), o); };
  Intl.DateTimeFormat.prototype = IDF.prototype; Intl.DateTimeFormat.supportedLocalesOf = IDF.supportedLocalesOf;
  Intl.NumberFormat = function (l, o) { return new INF(swap(l), o); };
  Intl.NumberFormat.prototype = INF.prototype; Intl.NumberFormat.supportedLocalesOf = INF.supportedLocalesOf;

  let D = { exact: {}, parts: [] }, PARTS = [];
  const escRe = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  let loaded = false;
  function load() {
    if (loaded || !window.VS_I18N_EN) return;
    loaded = true;
    D = window.VS_I18N_EN;
    // limite de mot seulement du côté où le morceau commence ou finit par une lettre (« À traiter ( » suivi d'un nombre)
    const W = /[\p{L}\p{N}]/u;
    PARTS = (D.parts || []).map(([fr, en]) => [fr, new RegExp((W.test(fr[0]) ? '(^|[^\\p{L}\\p{N}])' : '()') + escRe(fr) +
      (W.test(fr[fr.length - 1]) ? '(?=$|[^\\p{L}\\p{N}])' : ''), 'gu'), en]);
  }
  const norm = s => s.replace(/\s+/g, ' ').trim();
  function tr(s) {
    if (!s || !/[A-Za-zÀ-ÿ]/.test(s)) return null;
    load();   // AngorTr peut être appelé par un script de la page avant DOMContentLoaded
    const n = norm(s);
    const e = D.exact[n];
    if (e != null) return s.match(/^\s*/)[0] + e + s.match(/\s*$/)[0];
    const m = window.AngorMem ? window.AngorMem(n, 'en') : '';   // v0.185 : texte de données traduit par le robot
    if (m) return s.match(/^\s*/)[0] + m + s.match(/\s*$/)[0];
    let out = s, hit = false;
    for (const [fr, re, en] of PARTS) {
      if (out.indexOf(fr) < 0) continue;
      re.lastIndex = 0;
      const next = out.replace(re, (m, pre) => pre + en);
      if (next !== out) { out = next; hit = true; }
    }
    // libellés composés au vol (« À traiter (3) », « 1. Répondre ») : le libellé autour du compteur ou après le numéro
    // est cherché tel quel dans le dictionnaire (pas de découpage sur « · » ou « : », qui séparent souvent des données)
    const segs = out.split(SEG);
    if (segs.length > 1) {
      const next = segs.map(x => { const k = norm(x); const e = k && D.exact[k]; return e != null ? x.replace(k, e) : x; }).join('');
      if (next !== out) { out = next; hit = true; }
    }
    return hit ? out : null;
  }
  const SEG = /(\s*\(\s*\d[^()]*\)\s*|^\s*\d+\.\s+)/;
  window.AngorTr = s => tr(String(s)) || s;
  const SKIP = 'script,style,noscript,textarea,[translate="no"],.notranslate,code,pre';
  const ATTRS = ['placeholder', 'title', 'aria-label', 'alt'];
  function attrs(el) {
    for (const a of ATTRS) {
      const v = el.getAttribute && el.getAttribute(a);
      if (v) { const t = tr(v); if (t != null && t !== v) el.setAttribute(a, t); }
    }
    if (el.tagName === 'INPUT' && /^(button|submit|reset)$/i.test(el.type) && el.value) {
      const t = tr(el.value); if (t != null) el.value = t;
    }
  }
  function walk(root) {
    if (!root) return;
    if (root.nodeType === 3) {
      const p = root.parentElement;
      if (p && !p.closest(SKIP)) { const t = tr(root.nodeValue); if (t != null && t !== root.nodeValue) root.nodeValue = t; }
      return;
    }
    if (root.nodeType !== 1 || root.closest(SKIP)) return;
    attrs(root);
    root.querySelectorAll('[placeholder],[title],[aria-label],[alt],input').forEach(el => { if (!el.closest(SKIP)) attrs(el); });
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (w.nextNode()) nodes.push(w.currentNode);
    for (const n of nodes) {
      const p = n.parentElement;
      if (!p || p.closest(SKIP)) continue;
      const t = tr(n.nodeValue);
      if (t != null && t !== n.nodeValue) n.nodeValue = t;
    }
  }
  // boîtes de dialogue natives
  for (const n of ['alert', 'confirm', 'prompt']) {
    const f = window[n];
    if (f) window[n] = function (m, ...rest) { return f.call(window, window.AngorTr(m), ...rest); };
  }
  // pages juridiques : la traduction est fournie à titre informatif, la version française fait foi
  function legalNotice() {
    if (!/(^|\/)(cgu|cgv|confidentialite|mentions-legales|transparence-ia|sous-traitance|licences|legal)\.html$/.test(location.pathname)) return;
    const h = document.querySelector('main h1, article h1, .doc h1, h1'), n = document.createElement('p');
    n.className = 'msg'; n.setAttribute('translate', 'no'); n.id = 'vs-legal-en';
    n.style.cssText = 'margin:0 0 14px;padding:8px 12px;border-left:3px solid #1F4E79;background:rgba(31,78,121,.08);font-size:13px';
    n.textContent = 'Courtesy translation. The French version of this document is the only legally binding one.';
    if (h) h.insertAdjacentElement('afterend', n); else document.body.insertBefore(n, document.body.firstChild);
  }
  function start() {
    load();
    legalNotice();
    walk(document.body);
    const t = tr(document.title); if (t) document.title = t;
    new MutationObserver(ms => {
      for (const m of ms) {
        if (m.type === 'characterData') walk(m.target);
        else if (m.type === 'attributes') attrs(m.target);
        else m.addedNodes.forEach(walk);
      }
    }).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  }
  // le dictionnaire n'est chargé qu'en anglais (≈ 150 ko), avant le rendu des pages
  if (!window.VS_I18N_EN) {
    const src = (document.currentScript && document.currentScript.src || '').replace(/i18n-pages\.js.*$/, 'data/i18n_en.js');
    if (document.readyState === 'loading') document.write('<script src="' + (src || 'data/i18n_en.js') + '"><\/script>');
    else { const s = document.createElement('script'); s.src = src || 'data/i18n_en.js'; s.onload = start; document.head.appendChild(s); return; }
  }
  ready(start);
})();
