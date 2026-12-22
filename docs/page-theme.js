/* Thème enregistré (clair ou sombre), appliqué aux pages de texte : aide, méthode (v0.174 : sorti des pages, script en ligne interdit). */
try { const th = JSON.parse(localStorage.getItem('vs-theme')); if (th) document.documentElement.dataset.theme = th; } catch (e) { /* thème par défaut */ }
