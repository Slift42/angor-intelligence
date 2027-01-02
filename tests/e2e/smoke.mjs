// Test de fumée du site : chaque page se charge sans erreur JavaScript, sur ordinateur et sur mobile,
// et les parcours principaux répondent (espaces, période, fiche pays, analyses, trafic, rapport pays).
// Usage (depuis la racine du dépôt) :
//   cd tests/e2e && npm install && npx playwright install chromium && npm test
// Le site est servi depuis docs/ par un petit serveur local lancé ici ; aucune donnée n'est requise
// (sans docs/data/data.js, les pages doivent afficher leur état « vide » sans planter).
import { chromium } from 'playwright';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';

const DOCS = normalize(process.env.DOCS_DIR || join(fileURLToPath(import.meta.url), '../../../docs'));
const TYPES = { '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webmanifest': 'application/manifest+json', '.geojson': 'application/json' };
const server = createServer(async (req, res) => {
  const path = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  const file = normalize(join(DOCS, path === '/' ? 'index.html' : path));
  if (!file.startsWith(DOCS)) { res.writeHead(403); return res.end(); }
  try { const body = await readFile(file); res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream' }); res.end(body); }
  catch { res.writeHead(404); res.end(); }
}).listen(0);
const BASE = `http://localhost:${server.address().port}`;

const failures = [];
const check = (ok, msg) => { if (!ok) failures.push(msg); console.log(`${ok ? '✓' : '✗'} ${msg}`); };
const browser = await chromium.launch();

async function page(url, viewport, steps = async () => {}, setup = async () => {}) {
  const p = await browser.newPage({ viewport });
  const errors = [];
  p.on('pageerror', e => errors.push(e.message));
  p.on('console', m => { if (/Content.Security.Policy/i.test(m.text())) errors.push(m.text().slice(0, 200)); });   // v0.174 : politique de sécurité respectée
  await p.route(/^https?:\/\/(?!localhost)/, r => r.abort());   // pas d'Internet : tuiles, polices, API
  await setup(p);
  await p.goto(BASE + url, { waitUntil: 'load' });
  await p.waitForTimeout(800);
  try { await steps(p); } catch (e) { errors.push('parcours : ' + e.message); }
  const width = await p.evaluate(() => document.documentElement.scrollWidth);
  await p.close();
  return { errors, width };
}

for (const [name, viewport] of [['ordinateur', { width: 1400, height: 900 }], ['mobile', { width: 390, height: 800 }]]) {
  const desktop = viewport.width > 860;
  let r = await page('/index.html', viewport, async p => {
    // sans collecte (docs/data/data.js absent), la carte affiche un état vide : seul le chargement est testé
    if (!desktop || !(await p.evaluate(() => !!window.VS_DATA))) return;
    for (const sp of await p.$$eval('.tabs button[data-space]', bs => bs.filter(b => b.offsetParent).map(b => b.dataset.space))) await p.click(`.tabs button[data-space="${sp}"]`);
    // tendances de risques (v0.26) : périmètre pays, fiche d'une tendance
    await p.click('.tabs button[data-space="anticipation"]'); await p.click('#subtabs button[data-tab="trends"]');
    await p.waitForFunction(() => !!window.VS_FS || !!document.querySelector('#fs-body .hint'));
    if (await p.evaluate(() => !!window.VS_FS)) { await p.selectOption('#fs-scope', 'FR'); await p.click('.fs-list li[data-fs]'); }
    // v0.27 : niveau « subdivisions » (alerte précoce) dans le même onglet
    await p.click('[data-view="ew"]'); await p.waitForTimeout(800);
    if (await p.evaluate(() => !!(window.VS_EW_R && Object.keys(window.VS_EW_R).length))) { const li = await p.$('.ew-rank li[data-ew]'); if (li) await li.click(); }
    await p.click('[data-view="trends"]');
    await p.click('#period-btn'); await p.click('#period-menu button[data-h="168"]');
    await p.click('.tabs button[data-space="veille"]');
    await p.click('#btn-analytics'); await p.click('#af-group-btn');
  });
  check(!r.errors.length, `carte (${name}) sans erreur ${r.errors.join(' | ')}`);
  check(r.width <= viewport.width, `carte (${name}) sans défilement horizontal (${r.width}px)`);
  // mode visiteur (v0.21) : comptes configurés, personne de connecté → carte seule, sans panneau ni couches
  let guest = false;
  r = await page('/index.html', viewport, async p => {
    guest = await p.evaluate(() => document.body.classList.contains('guest') && getComputedStyle(document.querySelector('#panel')).display === 'none'
      && getComputedStyle(document.querySelector('#layers')).display === 'none' && !!document.querySelector('#guest-cta a[href^="compte.html"]'));
  }, p => p.route(/\/data\/config\.js/, rt => rt.fulfill({ contentType: 'text/javascript',
    body: 'window.VS_CONFIG={"accounts":{"supabase_url":"https://mock.supabase.co","supabase_anon_key":"sb_publishable_x"}};' })));
  check(!r.errors.length && guest && r.width <= viewport.width, `carte en mode visiteur (${name}) : carte seule ${r.errors.join(' | ')}`);
  // onglet Prestataires (v0.22) : annuaire, filtres pays / portée, sans erreur
  let pb = null;
  r = await page('/index.html?tab=providers', viewport, async p => {
    await p.waitForSelector('#pb-list', { timeout: 4000 });
    pb = await p.evaluate(() => { const n = [...document.querySelectorAll('#pb-scope b')].map(b => +b.textContent);
      return { cards: document.querySelectorAll('.pb-card').length, sum: n[1] + n[2] + n[3] === n[0] }; });
  });
  check(!r.errors.length && pb && pb.cards > 0 && pb.sum && r.width <= viewport.width, `onglet Prestataires (${name}) ${JSON.stringify(pb)} ${r.errors.join(' | ')}`);
  // coffre (v0.22) : avec données réservées, un visiteur ne télécharge jamais data/data.js et le rapport pays est verrouillé
  const VCFG = 'window.VS_CONFIG={"accounts":{"supabase_url":"https://mock.supabase.co","supabase_anon_key":"sb_publishable_x"},"vault":{"bucket":"angor-data"}};';
  for (const url of ['/index.html', '/report.html#FR']) {
    let asked = false, locked = false;
    r = await page(url, viewport, async p => { locked = await p.evaluate(() => !!document.querySelector('.vault-lock')); },
      p => Promise.all([p.route(/\/data\/config\.js/, rt => rt.fulfill({ contentType: 'text/javascript', body: VCFG })),
        p.on('request', q => { if (/\/data\/(data|profiles|econ)\.js/.test(q.url())) asked = true; })]));
    check(!r.errors.length && !asked && (url === '/index.html' || locked), `coffre ${url} (${name}) : aucune donnée réservée téléchargée${url === '/index.html' ? '' : ', page verrouillée'} ${r.errors.join(' | ')}`);
  }
  for (const url of ['/report.html#FR', '/report.html#ML/villes', '/brief.html#FR', '/aide.html', '/help.html', '/methodologie.html', '/compte.html', '/compte.html?type=provider', '/prestataire.html', '/prestataire.html?id=x', '/admin.html', '/coordination-admin.html', '/coordination.html', '/rapport-sites.html', '/risques.html', '/carte-risques.html']) {
    r = await page(url, viewport);
    check(!r.errors.length, `${url} (${name}) sans erreur ${r.errors.join(' | ')}`);
  }
  // pages légales : sans erreur, sans défilement horizontal, champs à compléter signalés plutôt que vides
  for (const url of ['/legal.html', '/mentions-legales.html', '/transparence-ia.html', '/cgu.html', '/cgv.html', '/confidentialite.html', '/sous-traitance.html', '/licences.html', '/annuaire.html']) {
    let empty = 0;
    r = await page(url, viewport, async p => { empty = await p.evaluate(() => [...document.querySelectorAll('[data-v]')].filter(e => !e.textContent.trim()).length); });
    check(!r.errors.length && !empty && r.width <= viewport.width, `${url} (${name}) ${r.errors.join(' | ')}${empty ? ` ${empty} champ(s) vide(s)` : ''}${r.width > viewport.width ? ` largeur ${r.width}px` : ''}`);
  }
}
await browser.close();
server.close();
if (failures.length) { console.error(`\n${failures.length} échec(s)`); process.exit(1); }
console.log('\nTout est vert.');
