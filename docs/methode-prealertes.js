/* Méthode des pré-alertes (v0.167) : page publique bilingue ; langue : ?lang=, sinon réglage partagé « vs-lang ». */
(function () {
  'use strict';
  let lang = 'fr';
  try { lang = JSON.parse(localStorage.getItem('vs-lang')) || 'fr'; } catch (e) { /* défaut */ }
  const q = new URLSearchParams(location.search).get('lang');
  if (q === 'en' || q === 'fr') lang = q;
  const apply = l => { document.documentElement.lang = l; document.title = l === 'en' ? 'Pre-alert method – Angor Intelligence' : 'Méthode des pré-alertes – Angor Intelligence';
    document.getElementById('tb-lang').textContent = l === 'en' ? 'FR' : 'EN'; };
  apply(lang === 'en' ? 'en' : 'fr');
  document.getElementById('tb-lang').addEventListener('click', () => {
    lang = lang === 'en' ? 'fr' : 'en'; apply(lang);
    try { localStorage.setItem('vs-lang', JSON.stringify(lang)); } catch (e) { /* */ }
  });
})();
