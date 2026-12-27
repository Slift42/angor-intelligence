// Parcours d'usage (v0.178) : ce qu'un plateau fait vraiment, avec des données et un compte fictifs, à une date fixe.
// Le test de fumée (smoke.mjs) ne voit que des pages vides ; celui-ci vérifie que les écrans disent la bonne chose.
//   cd tests/e2e && npm test          (smoke.mjs puis usage.mjs ; aucun accès à Internet)
import { chromium } from 'playwright';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';

const DOCS = normalize(process.env.DOCS_DIR || join(fileURLToPath(import.meta.url), '../../../docs'));
const NOW = Date.parse('2026-12-21T08:00:00Z'), H = 36e5, iso = h => new Date(NOW + h * H).toISOString();
const TYPES = { '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };

// ---------------------------------------------------------------- données fictives
const ev = (id, category, severity, country, place, lat, lon, h, title, more) => ({ id, category, severity, country, place, lat, lon, precision: 'city', date: iso(h), start: iso(h),
  first_seen: iso(h), title, title_fr: title, title_en: title, summary: title, source: 'Press', sources: [{ name: 'Exemple', url: 'https://exemple.org/' + id }], url: 'https://exemple.org/' + id,
  admiralty: 'B2', confidence: 'high', tags: [], ...more });
const EVENTS = [
  ev('route-paris', 'infrastructure', 3, 'FR', 'Paris', 48.85, 2.35, -2, 'Autoroute fermée au nord de Paris'),
  ev('blocage-paris', 'unrest', 3, 'FR', 'Amiens', 49.9, 2.3, -3, 'Blocage de la rocade'),
  ev('route-bordeaux', 'infrastructure', 3, 'FR', 'Bordeaux', 44.84, -0.58, -2, 'Route fermée près de Bordeaux'),
  ev('blocage-bordeaux', 'unrest', 3, 'FR', 'Bordeaux', 44.9, -0.5, -4, 'Blocage du dépôt'),
  ev('tempete-lyon', 'storm', 3, 'FR', 'Lyon', 45.76, 4.84, -5, 'Tempête sur Lyon', { reach: { km: 90, basis: 'official' }, reach_check: { n: 5, inside: 4, far: 112, announced: 90 },
    zone: { km: 90, by: 'Météo-France', p: [[[45.1, 4.2], [45.3, 5.6], [46.4, 5.5], [46.5, 4.3]]] } }),   // v0.201
  ev('attaque-niamey', 'attack', 4, 'NE', 'Niamey', 13.51, 2.11, -20, 'Attaque près de Niamey', { toll: { dead: 27, injured: 50, lo: 13, hi: 27, n: 3, by: 'Exemple', url: 'https://exemple.org/bilan' } }),   // v0.203
  ev('attaque-niamey-2', 'attack', 3, 'NE', 'Niamey', 13.55, 2.2, -6, 'Deuxième attaque près de Niamey'),
  ev('piege', 'crime', 2, 'FR', '<img src=x onerror=alert(1)>', 43.3, 5.4, -1, '<script>window.PIEGE=1</script>Titre piégé', { url: 'javascript:window.PIEGE=1', sources: [{ name: 'x', url: 'javascript:window.PIEGE=1' }] })];
Object.assign(EVENTS.find(e => e.id === 'attaque-niamey'), { fact_fr: 'Une attaque armée a fait 27 morts à Niamey.', fact_en: 'An armed attack left 27 dead in Niamey.', tags: ['press'], summary: '', lang: 'fr', snippet: 'Le porte-parole confirme le bilan de la nuit. '.repeat(12) });   // v0.212
const CATS = { infrastructure: ['Infrastructure', 'Infrastructure', 'infrastructure'], unrest: ['Troubles civils', 'Civil unrest', 'political'], storm: ['Tempête', 'Severe storm', 'natural'],
  attack: ['Attaque / attentat', 'Attack / bombing', 'security'], crime: ['Criminalité', 'Crime', 'security'] };
const DATA = { generated: iso(0), events: EVENTS, news: [], countries: { FR: { level: 2, score: 2 }, NE: { level: 4, score: 4, advisories: { 'FCDO (UK)': { level: 4, base: 4, max: 4, scale: 4, label: 'Against all travel', updated: '2026-12-01', url: 'https://exemple.org/avis' } }, components: { advisories: 0.8, security: 0.6, hazards: null }, counts: { security: 2 }, advisories: { 'MEAE (France)': { level: 4, scale: 4 }, 'FCDO (UK)': { level: 1, max: 3, scale: 4 }, 'US State Dept': { level: 4, scale: 4 } } } },
  hotspots: [{ iso: 'NE', n: 3, score: 34, families: [{ kind: 'securite', n: 2, sev: 4, top: { id: 'attaque-niamey', title: 'Attaque près de Niamey', title_fr: 'Attaque près de Niamey' } }, { kind: 'sante', n: 1, sev: 3, top: { id: 'x', title: 'Cholera in Niamey', title_fr: 'Choléra à Niamey' } }, { kind: 'chaine', n: 1, sev: 3, top: { code: 'X', place: 'Niamey' } }] }], status: [], settings: {},
  crises: [{ id: 'c1', country: 'NE', family: 'security', category: 'attack', title: 'Attaques – Niger', title_en: 'Attacks – Niger', start: iso(-20), last: iso(-6), n: 2, n_sources: 2, max_severity: 4, places: ['Niamey'],
    daily: {}, status: 'active', trend: 'escalating', bbox: [13, 2, 14, 3], events: ['attaque-niamey', 'attaque-niamey-2'], updates: [{ at: iso(-6), kind: 'incidents', fr: 'Un nouvel incident', en: 'One new incident' }] }],
  taxonomy: { categories: Object.fromEntries(Object.entries(CATS).map(([k, [fr, en, group]]) => [k, { fr, en, group, icon: 'zap' }])),
    groups: Object.fromEntries(['infrastructure', 'political', 'natural', 'security'].map(g => [g, { fr: g, en: g }])),
    severity: { 1: { fr: 'Faible', en: 'Low' }, 2: { fr: 'Modérée', en: 'Moderate' }, 3: { fr: 'Élevée', en: 'High' }, 4: { fr: 'Critique', en: 'Critical' } },
    risk_levels: Object.fromEntries([1, 2, 3, 4, 5].map(n => [n, { fr: 'N' + n, en: 'L' + n }])) } };
const I = (label, categories, words, weight) => ({ label, source: 'event', kind: 'any', scope: 'all', categories, words, weight });
const DB = { radar_settings: [{ id: 1, auto: false, recipients: 'a@exemple.org', options: {}, monthly_usd: 10 }],   // v0.211
  radar_editions: [{ id: 'r1', created_at: iso(-60), origin: 'manual', status: 'ready', options: { theme: 'health', zones: ['04', 'SA'], lang: 'es', period: 'week', format: 'short' }, period_from: '2026-12-14', period_to: '2026-12-20', cost_usd: 1.2,
    counts: { total: 9, regions: 2, sources: 21, gaps: 0 }, files: { pdf: 'r1/a.pdf', docx: 'r1/a.docx' }, note: 'mail' }, { id: 'r2', created_at: iso(-90), origin: 'auto', status: 'failed', options: {}, cost_usd: 0, note: 'credit' }],
  ops_orgs: [{ id: 'o', name: 'Centre fictif', case_prefix: 'TEST', settings: { families: [], watch_countries: ['FR'], auto_anticipation: true, alert_emails: ['a@exemple.org'] } }],
  ops_members: [{ org_id: 'o', user_id: 'u', ops_role: 'ops_admin' }], ops_desks: [{ id: 'd', org_id: 'o', code: 'AUTO', name: 'Automobile', active: true, base_capacity: 80, thresholds: {} }],
  ops_patterns: [{ id: 'p', org_id: 'o', code: 'ROUTES', name: 'Routes coupées', family: 'Demande · routes', window_h: 48, threshold: 4, impacts: { AUTO: 35 }, active: true, effect: 'demande',
    indicators: [I('Route coupée', ['infrastructure'], ['route', 'autoroute'], 3), I('Blocage', ['unrest'], ['blocage'], 2)] }],
  ops_signals: [{ id: 's1', org_id: 'o', source: 'Anticipation · ROUTES', nature: 'prevision', status: 'watch', family: 'Demande · routes', title: 'Pic attendu : Routes coupées · France, secteur de Paris', created_at: iso(-5), expected_at: iso(-4),
    evidence: { pattern: 'ROUTES', auto: true, score: 5, threshold: 4, level: 'alert', countries: ['FR'], zones: [{ country: 'FR', countries: ['FR'], lat: 48.85, lon: 2.35, score: 5 }], indicators: [], impacts: [{ desk: 'AUTO', uplift: 35 }] } },
    { id: 's2', org_id: 'o', source: 'Anticipation · CRUE', nature: 'prevision', status: 'ignored', family: 'x', title: 'Pic attendu : Crue', created_at: iso(-90), evidence: { pattern: 'CRUE', score: 5.3, threshold: 4, countries: ['FR'],
      zones: [{ country: 'FR', lat: 43.1, lon: 6.1 }], indicators: [{ label: 'Inondation', weight: 3, force: 1.1, points: 3.3, n: 1, items: [{ kind: 'fait', origin: 'event', ref: 'x1', source: 'Press', outlets: ['média a'], label: 'Le Gapeau déborde', at: iso(-92),
        url: 'https://exemple.org/g', place: 'Hyères', country: 'FR', severity: 3, admiralty: 'B2', category: 'flood', category_fr: 'Inondation', category_en: 'Flood', word: 'déborde', lat: 43.12, lon: 6.13, precision: 'city' }] },
        { label: 'Vent', weight: 2, force: 1, points: 2, n: 1, items: [{ kind: 'fait', origin: 'event', ref: 'x2', source: 'Press', outlets: ['média b'], label: 'Vent', at: iso(-93), url: 'javascript:window.PIEGE=1', country: 'FR', severity: 2, lat: 43.2, lon: 6.4, precision: 'city' }] }] } }] };
// compte fictif servi à la place d'account.js : lecture, écriture et filtres « colonne=eq.valeur » suffisent aux pages
const ACCOUNT = `(function(){const DB=window.__DB=${JSON.stringify(DB)};const f=(r,q)=>{for(const p of q.split('&')){const m=p.match(/^([a-z_]+)=eq\\.(.*)$/);if(m)r=r.filter(x=>String(x[m[1]])===decodeURIComponent(m[2]));}return r;};
const c=x=>JSON.parse(JSON.stringify(x));window.AngorAccount={enabled:true,session:{user:{id:'u',email:'a@exemple.org'}},profile:async()=>({id:'u',role:'admin',status:'approved',full_name:'Compte fictif'}),updateProfile:async()=>null,consumeHash:()=>null,
legalRequired:()=>[],rpc:async()=>[],fn:async(n,b)=>{const L=window.__FN=window.__FN||[];L.push(b);if(window.__NOFN){const e=new Error('x');e.status=0;e.network=true;throw e;}if(b.action==='ask')return {id:'sesn_essai0001',state:'running'};if(b.action==='get')return {state:'done',stop:'end_turn',mission:'question',created_at:new Date().toISOString(),cents:7,text:'## Constat\\n- **Fait** : [source](https://exemple.org/a) <img src=x onerror=window.PIEGE=1>\\n- [piège](javascript:window.PIEGE=1)'};return {configured:true,spent:120,monthly:1000,today:2,per_day:10,missions:{hebdo:60,question:15,prealerte:15},sessions:[]};},rest:async(path,o)=>{o=o||{};const [t,q='']=path.split('?'),T=DB[t]=DB[t]||[];if(o.method==='POST'){const r=[].concat(o.body).map((b,i)=>Object.assign({id:t+T.length+i,created_at:new Date().toISOString()},b));T.push(...r);return c(r);}
if(o.method==='PATCH'){f(T,q).forEach(r=>Object.assign(r,o.body));return [];}return c(f(T,q));}};})();`;

const server = createServer(async (req, res) => {
  const path = decodeURIComponent(new URL(req.url, 'http://x').pathname), file = normalize(join(DOCS, path));
  const js = body => { res.writeHead(200, { 'content-type': 'text/javascript' }); res.end(body); };
  if (path === '/account.js') return js(ACCOUNT);
  if (path === '/data/config.js') return js('window.VS_CONFIG = {};');
  if (path === '/data/data.js') return js('window.VS_DATA = ' + JSON.stringify(DATA) + ';');
  if (path === '/data/calendar.js') return js('window.VS_CALENDAR = {"events": []};');
  if (!file.startsWith(DOCS)) { res.writeHead(403); return res.end(); }
  try { const body = await readFile(file); res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream' }); res.end(body); } catch { res.writeHead(404); res.end(); }
}).listen(0);
const BASE = `http://localhost:${server.address().port}`, failures = [];
const check = (ok, msg) => { if (!ok) failures.push(msg); console.log(`${ok ? '✓' : '✗'} ${msg}`); };
const browser = await chromium.launch();

async function open(url, { width = 1400, height = 900, lang = 'fr' } = {}) {
  const ctx = await browser.newContext({ viewport: { width, height }, locale: 'fr-FR', timezoneId: 'Europe/Paris', serviceWorkers: 'block' });
  const p = await ctx.newPage(); p.errors = [];
  await p.clock.install({ time: new Date(NOW) });
  p.on('pageerror', e => p.errors.push(e.message));
  p.on('console', m => { if (/Content.Security.Policy/i.test(m.text()) && !/javascript:/.test(m.text())) p.errors.push(m.text().slice(0, 200)); });
  await p.route(/^https?:\/\/(?!localhost)/, r => r.abort());
  await p.addInitScript(l => { try { localStorage.setItem('vs-lang', JSON.stringify(l)); } catch (e) { /* */ } }, lang);
  await p.goto(BASE + url, { waitUntil: 'load' });
  await p.waitForTimeout(1500);
  return p;
}
const text = (p, sel) => p.evaluate(s => (document.querySelector(s) || { innerText: '' }).innerText, sel);
async function run(name, fn) { try { await fn(); } catch (e) { check(false, `${name} : ${e.message.split('\n')[0]}`); } }

await run('pré-alerte par zone', async () => {
  const p = await open('/coordination.html#antic');
  const body = await text(p, '#body');
  check(/Pré-alerte/i.test(body) && /Zone : France/.test(body), 'pré-alerte : la zone est nommée');
  check(await p.locator('[data-anticipate]').count() === 1, 'Paris déjà annoncé, Bordeaux non : le bouton reste proposé');
  await p.locator('[data-anticipate]').click(); await p.waitForTimeout(800);
  const made = await p.evaluate(() => window.__DB.ops_signals.slice(2).map(s => s.evidence.zones[0]));
  check(made.length === 1 && Math.abs(made[0].lat - 44.8) < 0.5, 'le signal créé porte sur Bordeaux, pas sur Paris');
  await p.waitForTimeout(500);
  check(await p.locator('[data-anticipate]').count() === 0, 'les deux zones annoncées : plus rien à créer');
  check(!p.errors.length, `coordination sans erreur ${p.errors.join(' | ')}`); await p.context().close();
});
await run('périmètres au back-office', async () => {   // v0.194 : un centre par pays, scénario limité à des zones
  const p = await open('/coordination-admin.html#desks');
  await p.locator('[data-dup]').first().click(); await p.waitForTimeout(300);
  check(await p.locator('#dk-trade').inputValue() === 'AUTO', 'dupliquer : le nouveau centre garde le métier AUTO');
  await p.fill('#dk-name', 'Automobile Espagne'); await p.fill('#dk-code', 'AUTO-ES');
  await p.locator('#dk-zones summary').click(); await p.locator('#dk-zones input[data-kind=c][value=ES]').check();
  await p.locator('#dk-digest').check();   // v0.200
  await p.locator('[data-save]').click(); await p.waitForTimeout(1200);
  const d = await p.evaluate(() => { const o = window.__DB, n = o.ops_desks.find(x => x.code === 'AUTO-ES'); return n && o.ops_orgs[0].settings.desk_alerts[n.id]; });
  check(d && d.trade === 'AUTO' && d.digest === true && d.countries.join() === 'ES', 'métier, point du matin et zones du nouveau centre enregistrés');
  await p.locator('[data-edit]').first().click(); await p.waitForTimeout(300);   // v0.199 : régions françaises et essai
  await p.locator('#dk-try').click(); await p.waitForTimeout(1500);
  const all = +(await p.locator('#dk-try-out strong').first().innerText());
  await p.locator('#dk-zones summary').click(); await p.locator('#dk-zones [data-clear]').click(); await p.locator('#dk-zones input[value=FR-COR]').check(); await p.locator('#dk-zones summary').click();
  check(/Corse/.test(await text(p, '#dk-zones summary')), 'région française choisie dans les zones');
  await p.locator('#dk-try').click(); await p.waitForTimeout(800);
  const cor = +(await p.locator('#dk-try-out strong').first().innerText());
  check(all >= 1 && cor < all, `essai du périmètre : ${all} pré-alerte(s) partout, ${cor} en Corse`);
  await p.locator('[data-close]').first().click();
  await p.locator('[data-tab=dispositif]').click(); await p.waitForTimeout(800);
  await p.locator('#pz-p summary').click(); await p.locator('#pz-p input[data-kind=c][value=FR]').check(); await p.locator('[data-p=p] [data-save-p]').click(); await p.waitForTimeout(1000);
  check(await p.evaluate(() => (window.__DB.ops_orgs[0].settings.pattern_zones || {}).ROUTES.countries.join()) === 'FR', 'zones du scénario enregistrées');
  check(!p.errors.length, `back-office sans erreur ${p.errors.join(' | ')}`); await p.context().close();
});
await run('astreinte au téléphone', async () => {   // v0.195
  const p = await open('/coordination.html#signals', { width: 390, height: 844 });
  check((await p.locator('.sig').first().boundingBox()).y < 420, 'téléphone : le premier signal est visible sans défiler');
  await p.locator('.sig').first().click(); await p.waitForTimeout(300);
  const y = await p.evaluate(() => document.querySelector('#detail').getBoundingClientRect().top);
  check(y >= 0 && y < 300, 'téléphone : toucher un signal amène à sa fiche');
  await p.locator('[data-to-list]').click(); await p.waitForTimeout(200);
  check(await p.locator('.sig').first().evaluate(e => { const r = e.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }), 'téléphone : retour à la liste');
  await p.locator('[data-tab=kpi]').click(); await p.waitForTimeout(800);
  check(await p.locator('[data-tab=kpi]').evaluate(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1; }), 'téléphone : l’onglet ouvert reste visible');
  check(await p.evaluate(() => document.documentElement.scrollWidth) <= 390, 'téléphone : pas de défilement latéral');
  check(!p.errors.length, `téléphone sans erreur ${p.errors.join(' | ')}`); await p.context().close();
});
await run('résumé à déplier', async () => {   // v0.212
  const p = await open('/index.html?profil=surete&event=attaque-niamey'); await p.waitForTimeout(1200);
  if (!(await p.locator('#d-expand').count())) { await p.evaluate(() => { const x = document.querySelector('[data-id="attaque-niamey"]'); if (x) x.click(); }); await p.waitForTimeout(800); }
  check(/27 morts à Niamey/.test(await text(p, '.d-fact')) && await p.locator('#d-expand').isVisible(), 'fiche : le fait en une phrase, extrait à déplier');
  const h = () => p.evaluate(() => document.querySelector('#d-desc').clientHeight), a = await h(); await p.locator('#d-expand').click();
  check(await h() > a && /Réduire/.test(await text(p, '#d-expand')), 'fiche : « Lire la suite » montre tout l\'extrait');
  check(!p.errors.length, `fiche sans erreur ${p.errors.join(' | ')}`); await p.context().close();
});
await run('rapport hebdomadaire', async () => {   // v0.211
  const p = await open('/admin.html?tab=analyst'), rows = () => p.evaluate(() => window.__DB.radar_editions.slice(2));
  await p.locator('#ra-open').click();
  check(/14 déc\. 2026 au 20 déc\. 2026/.test(await text(p, '#ra-dates')) && /Monde entier/.test(await text(p, '#ra-zones')), 'rapport : la semaine close et le monde entier par défaut');
  await p.locator('#ra-zones > summary').click(); await p.fill('#ra-zq', 'arabie'); await p.locator('[data-z=SA]').check(); await p.fill('#ra-zq', ''); await p.locator('[data-z="04"]').check();
  check(await p.locator('[data-z=FR]').isChecked() && /Europe, Arabie saoudite/.test(await text(p, '#ra-sum')), 'rapport : une région et un pays d\'une autre région');
  await p.selectOption('#ra-theme', 'security'); await p.selectOption('#ra-lang', 'es'); await p.locator('[name=ra-format][value=long]').check();
  check(/1,80/.test(await text(p, '#ra-cost')) && /8,80/.test(await text(p, '#ra-cost')), 'rapport : coût estimé et reste du mois');
  await p.locator('[data-go=send]').click(); check((await rows()).length === 0, 'rapport : rien ne part sans confirmation');
  await p.locator('#ra-yes').click(); await p.waitForTimeout(500);
  const [r] = await rows();
  check(r && r.recipients === 'a@exemple.org' && r.options.theme === 'security' && r.options.zones.join() === 'SA,04' && r.options.lang === 'es' && r.options.format === 'long', 'rapport : la demande porte les cinq réglages et la liste');
  await p.locator('#ra-all').click(); await p.locator('[data-go=draft]').click(); check(/plafond du mois/.test(await text(p, '#ra-msg')) && !(await p.locator('#ra-yes').count()), 'rapport : un coût au-dessus du plafond est refusé');
  await p.locator('[name=ra-auto][value="1"]').check(); await p.selectOption('#ra-period', 'custom'); await p.locator('#ra-save').click();
  check(/une semaine, deux semaines ou un mois/.test(await text(p, '#ra-msg')), 'rapport : pas d\'envoi automatique sur des dates au choix');
  check(/crédit Anthropic est épuisé/.test(await text(p, '#ra-hist')) && await p.locator('[data-send=r1]').count() === 1, 'rapport : motif d\'échec dit clairement, rapport prêt à envoyer');
  check(!p.errors.length, `rapport sans erreur ${p.errors.join(' | ')}`); await p.context().close();
});
await run('analyste IA', async () => {   // v0.196
  const p = await open('/admin.html?tab=analyst&s=s2');
  check(/1,20/.test(await text(p, '#body')) && await p.locator('#an-s').inputValue() === 's2', 'analyste : dépense du mois et pré-alerte demandée déjà choisie');
  await p.fill('#an-q', 'Que se passe-t-il au Niger ?'); await p.locator('[data-ask=question]').click(); await p.waitForTimeout(1200);
  const sent = await p.evaluate(() => window.__FN.find(b => b.action === 'ask'));
  check(sent && /Niamey/.test(sent.context) && !/@/.test(sent.context), 'analyste : les incidents du pays partent avec la question, sans adresse e-mail');
  check(sent && /COUNTRY FILE: Niger \(NE\) \| Angor risk level 4\/5/.test(sent.context) && /Official advice, FCDO/.test(sent.context) && !/Bordeaux/.test(sent.context), 'analyste : la fiche du pays et ses avis officiels partent aussi, sans incident d\'un autre pays');
  check(await p.locator('.an-text li').count() === 2 && await p.locator('.an-text a').count() === 1 && await p.locator('.an-text img').count() === 0 && !(await p.evaluate(() => window.PIEGE)), 'analyste : réponse mise en forme, contenu piégé neutralisé');
  await p.locator('[data-ask=prealerte]').click(); await p.waitForTimeout(1000);
  check(await p.evaluate(() => /Le Gapeau déborde/.test(window.__FN.filter(b => b.mission === 'prealerte')[0].context)), 'analyste : la pré-alerte part avec ses preuves');
  await p.locator('[data-ask=hebdo]').click(); await p.waitForTimeout(1000);
  check(await p.evaluate(() => /PRE-ALERTS SENT/.test(window.__FN.filter(b => b.mission === 'hebdo')[0].context)), 'analyste : la note reçoit incidents et pré-alertes');
  await p.evaluate(() => { window.__NOFN = 1; }); await p.locator('[data-tab=users]').click(); await p.locator('[data-tab=analyst]').click(); await p.waitForTimeout(500);
  check(/introuvable dans Supabase/.test(await text(p, '#body')), 'analyste : fonction absente, dite comme telle');
  check(!p.errors.length, `analyste sans erreur ${p.errors.join(' | ')}`); await p.context().close();
});
await run('rayon d’action', async () => {   // v0.201
  const p = await open('/index.html?e=tempete-lyon'); await p.waitForTimeout(2500);
  check(/Zone publiée par le service officiel \(Météo-France\)/.test(await text(p, '#drawer')) && /5 dégât\(s\).*4 dans le rayon/.test(await text(p, '#drawer')), 'carte : rayon d’action et contrôle dans la fiche');
  check(await p.evaluate(() => [...document.querySelectorAll('#map path.leaflet-interactive, #map svg path')].some(x => x.getAttribute('fill-opacity') === '0.13')), 'carte : zone officielle dessinée');
  await p.locator('#drawer-close').click(); await p.waitForTimeout(300);
  check(!(await p.evaluate(() => [...document.querySelectorAll('#map svg path')].some(x => x.getAttribute('fill-opacity') === '0.13'))), 'carte : zone effacée à la fermeture');
  check(!p.errors.length, `carte (rayon) sans erreur ${p.errors.join(' | ')}`); await p.context().close();
  const q = await open('/incident.html?e=tempete-lyon');
  check(/Rayon d'action/.test(await text(q, 'main')) && !q.errors.length, 'fiche : rayon d’action'); await q.context().close();
  const m = await open('/methode-rayon.html?lang=en');
  check(/How far can an incident reach/.test(await text(m, 'main')) && !/Jusqu'où/.test(await text(m, 'main')) && !m.errors.length, 'méthode du rayon en anglais'); await m.context().close();
});
await run('preuves', async () => {
  const p = await open('/prealerte.html?s=s2');
  const s = await text(p, '#incident');
  check(/Le Gapeau déborde/.test(s) && /média a/.test(s) && /1,3 fois le seuil/.test(s) && /Total/.test(s), 'page de preuves : fait, source, calcul du score');
  check(await p.locator('#inc-map .leaflet-control-zoom-in').count() === 1 && await p.locator('#incident a[href^="javascript"]').count() === 0, 'page de preuves : carte zoomable, lien piégé écarté');
  check(!p.errors.length, `page de preuves sans erreur ${p.errors.join(' | ')}`); await p.context().close();
  const e = await open('/prealerte.html?s=s2', { lang: 'en' }); check(/Road closed|How the score/i.test(await text(e, '#incident')) && !/Retenu pour/.test(await text(e, '#incident')), 'page de preuves en anglais'); await e.context().close();
});
await run('accueil par métier', async () => {
  const p = await open('/index.html?profil=surete');
  const brief = await text(p, '#brief');
  check(/Attaque près de Niamey/.test(brief) && !/Tempête sur Lyon/.test(brief.split(/POINTS CHAUDS/i)[0]), 'profil Sûreté : l’attaque, pas la tempête');
  check(!p.errors.length, `carte sans erreur ${p.errors.join(' | ')}`); await p.context().close();
  const q = await open('/index.html?profil=habitation');
  check(/Tempête sur Lyon/.test(await text(q, '#brief')) && !/Niamey/.test((await text(q, '#brief')).slice(0, 400)), 'profil Habitation : la tempête en Europe de l’Ouest'); await q.context().close();
});
await run('fiche incident', async () => {
  const p = await open('/incident.html?e=attaque-niamey');
  const s = await text(p, '#incident');
  check(/SUIVI/i.test(s) && /Un nouvel incident/.test(s) && /Deuxième attaque/.test(s), 'fiche incident : suivi de la situation et incidents voisins');
  check(!p.errors.length, `fiche sans erreur ${p.errors.join(' | ')}`); await p.context().close();
});
await run('essentiel et bilan', async () => {   // v0.203
  const p = await open('/index.html?e=attaque-niamey'); await p.waitForTimeout(2000);
  const s = await text(p, '#drawer');
  check(/13–27 morts/.test(s) && /50 blessés/.test(s) && /les sources divergent/.test(s), 'fiche de la carte : fourchette du bilan');
  check(await p.locator('#drawer .facts .fx').count() === 4 && !(await p.locator('#drawer .d-more').evaluate(d => d.open)), 'fiche de la carte : quatre cases, détails techniques repliés');
  check(!p.errors.length, `carte (essentiel) sans erreur ${p.errors.join(' | ')}`); await p.context().close();
  const q = await open('/incident.html?e=attaque-niamey', { lang: 'en' });
  check(/13–27 dead/.test(await text(q, '#incident')) && !q.errors.length, 'fiche en anglais : bilan'); await q.context().close();
  const r = await open('/incident.html?e=route-paris');
  check(/Non chiffré/.test(await text(r, '#incident')), 'fiche sans chiffre : dit, pas inventé'); await r.context().close();
});
await run('listes lisibles', async () => {   // v0.204
  const p = await open('/index.html?profil=surete'); await p.waitForTimeout(1500);
  const s = await text(p, '#brief');
  check(/13–27 morts/.test(s) && /Choléra à Niamey/.test(s) && /aussi : Chaîne de risque/.test(s), 'point chaud : les faits, pas seulement les familles');
  await p.evaluate(() => { document.querySelector('[data-space="veille"]')?.click(); [...document.querySelectorAll('#subtabs button')].find(b => /Alertes/.test(b.textContent))?.click(); }); await p.waitForTimeout(500);
  const box = await p.evaluate(() => { const b = document.querySelector('[data-body="alerts"]'), par = b.closest('.panel') || b.parentElement; return { w: par.scrollWidth, c: par.clientWidth }; });
  check(box.w <= box.c + 1, `liste des alertes : pas de défilement horizontal (${box.w}/${box.c})`);
  await p.locator('#exp-menu summary').click(); check(await p.locator('#btn-export').isVisible() && await p.locator('[data-exp-list]').first().isVisible(), 'exports réunis dans un menu');
  await p.evaluate(() => document.querySelector('[data-space="pays"]').click()); await p.waitForTimeout(500);
  await p.locator('.country-row[data-iso="NE"]').click(); await p.waitForTimeout(700);
  const d = await text(p, '#drawer');
  check(/LES 7 DERNIERS JOURS/i.test(d) && /27 morts/.test(d) && /3 pays émetteurs, de 3 à 4/.test(d) && /Attaque près de Niamey/.test(d), 'fiche pays : quatre cases et faits marquants');
  await p.locator('#drawer-close').click();
  check(/3 avis officiels, de 3 à 4\/4/.test(await text(p, '#country-list')), 'pays : avis officiels résumés en une ligne');
  check(!p.errors.length, `listes sans erreur ${p.errors.join(' | ')}`); await p.context().close();
});
await run('contenu piégé', async () => {
  const p = await open('/incident.html?e=piege');
  await p.locator('.inc-src a').first().click({ timeout: 3000 }).catch(() => {}); await p.waitForTimeout(400);
  check(await p.evaluate(() => !window.PIEGE && !document.querySelector('#incident img[src="x"]')), 'titre et lien piégés : rien ne s’exécute'); await p.context().close();
});
await run('anglais', async () => {
  const p = await open('/coordination.html#antic', { lang: 'en' });
  const s = await text(p, '#body');
  check(/Other areas at the same level|Area/.test(s) && !/Aucun indicateur|Autres zones/.test(s), 'anticipation en anglais, sans reste de français'); await p.context().close();
});
for (const url of ['/index.html', '/coordination.html', '/coordination.html#antic', '/coordination-admin.html', '/admin.html?tab=analyst', '/brief.html#FR', '/report.html#FR', '/incident.html?e=attaque-niamey', '/prealerte.html?s=s2', '/risques.html', '/methode-prealertes.html', '/retour.html?t=x'])
  await run(url, async () => { const p = await open(url, { width: 390, height: 844 });
    const w = await p.evaluate(() => document.documentElement.scrollWidth); check(w <= 390, `téléphone ${url} : pas de débordement (${w}px)`); await p.context().close(); });

await browser.close(); server.close();
if (failures.length) { console.error(`\n${failures.length} échec(s)`); process.exit(1); }
console.log('\nTout est vert.');
