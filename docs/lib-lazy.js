/* v0.175 : charge une bibliothèque lourde (graphiques, fond de carte) seulement quand la page en a besoin, une seule fois. */
window.AngorLib = (function () {
  'use strict';
  const seen = {};
  return src => seen[src] || (seen[src] = new Promise((ok, ko) => {
    const s = document.createElement('script');
    s.src = src; s.onload = ok; s.onerror = () => { delete seen[src]; ko(new Error(src)); };
    document.head.appendChild(s);
  }));
})();
