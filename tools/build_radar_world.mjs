// Génère config/radar_world.svg : fond de carte du monde (projection équirectangulaire, 84° N à 58° S) de la couverture du
// Health & Security Radar (veille/radar/render.py). Référentiel figé : à relancer seulement pour changer le dessin.
// Données : Natural Earth 110 m (domaine public) via le paquet npm world-atlas (licence ISC).
// Usage (dans un dossier temporaire) : npm install world-atlas@2 topojson-client@3 d3-geo@3
//                                      node build_radar_world.mjs  > écrit radar_world.svg à côté du script
// Les coordonnées doivent rester cohérentes avec render.py (N = 84, S = -58, largeur 1000).
import fs from 'fs';
import {feature, mesh} from 'topojson-client';
import {geoPath, geoTransform} from 'd3-geo';

const topo = JSON.parse(fs.readFileSync('node_modules/world-atlas/countries-110m.json', 'utf8'));
const W = 1000, N = 84, S = -58, H = Math.round(W * (N - S) / 360 * 10) / 10;
const proj = geoTransform({point(x, y) { this.stream.point((x + 180) / 360 * W, (N - y) / (N - S) * H); }});
const path = geoPath(proj).digits(1);
const land = feature(topo, topo.objects.land);
const borders = mesh(topo, topo.objects.countries, (a, b) => a !== b);
const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">`
  + `<path d="${path(land)}" fill="#c9d3e6" stroke="none"/>`
  + `<path d="${path(borders)}" fill="none" stroke="#ffffff" stroke-width="0.5"/></svg>`;
fs.writeFileSync(new URL('radar_world.svg', import.meta.url), svg);
console.log(W, H, svg.length);
