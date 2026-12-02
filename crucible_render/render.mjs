// Render a scene folder (scene.json + STL, as written by vanguard_v2/cad/scene.py) with the Crucible engine.
//   node render.mjs <scene_dir> <out_dir> [--views front,side,back,three_quarter] [--size 1200x900] [--palette ref|user]
//                   [--only REGEX] [--skip REGEX] [--ground] [--fov 28] [--prefix NAME] [--env JSON]
// A view is a preset name or  name:azimuth:elevation  (azimuth 0 = from the front, 90 = from the robot's right/+X).
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const HERE = dirname(fileURLToPath(import.meta.url));
const PRESETS = {
  front: [0, 6], side: [90, 6], back: [180, 6], left: [-90, 6], top: [0, 89],
  three_quarter: [38, 16], rear34: [142, 16], front34_left: [-38, 16], hero: [32, 10],
};

function args(argv) {
  const o = { views: ['front', 'side', 'back', 'three_quarter'], size: '1200x900', palette: 'ref', ground: false, fov: 28, prefix: '' };
  const pos = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--ground') o.ground = true;
    else if (a.startsWith('--')) o[a.slice(2)] = argv[++i];
    else pos.push(a);
  }
  if (typeof o.views === 'string') o.views = o.views.split(',');
  [o.scene, o.out] = pos;
  if (!o.scene || !o.out) throw new Error('usage: node render.mjs <scene_dir> <out_dir> [options]');
  o.fov = Number(o.fov);
  return o;
}

const o = args(process.argv.slice(2));
const sceneDir = resolve(o.scene);
const [width, height] = o.size.split('x').map(Number);
const views = o.views.map((v) => {
  const [name, az, el] = v.split(':');
  if (az !== undefined) return { name, az: Number(az), el: Number(el) };
  if (!PRESETS[name]) throw new Error(`unknown view ${name}`);
  return { name, az: PRESETS[name][0], el: PRESETS[name][1] };
});

const page = `<!doctype html><meta charset="utf-8">
<script type="importmap">{ "imports": { "crucible": "/node_modules/crucible/build/crucible.module.js" } }</script>
<canvas width="${width}" height="${height}"></canvas>
<script type="module">
  import { run } from '/page.js';
  window.__done = run(${JSON.stringify({ width, height, views, palette: o.palette, only: o.only, skip: o.skip, ground: o.ground, fov: o.fov, hdr: o.hdr !== 'off', environment: o.env ? JSON.parse(o.env) : undefined, background: [0.075, 0.082, 0.095] })})
    .then((s) => { window.__shots = s; }).catch((e) => { window.__error = String(e && e.stack || e); });
</script>`;

const server = createServer(async (req, res) => {
  const url = decodeURIComponent(req.url.split('?')[0]);
  if (url === '/') return res.writeHead(200, { 'Content-Type': 'text/html' }).end(page);
  let file = null, type = 'application/octet-stream';
  if (url === '/page.js') { file = join(HERE, 'page.js'); type = 'text/javascript'; }
  else if (url.startsWith('/node_modules/')) { file = join(HERE, url); type = 'text/javascript'; }
  else if (url.startsWith('/scene/')) {
    file = join(sceneDir, url.slice(7));
    if (!resolve(file).startsWith(sceneDir)) file = null;
    if (file && file.endsWith('.json')) type = 'application/json';
  }
  if (!file || !existsSync(file)) return res.writeHead(404).end();
  res.writeHead(200, { 'Content-Type': type }).end(await readFile(file));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));

const chrome = process.env.CHROME_PATH || '/opt/pw-browsers/chromium';
const browser = await chromium.launch({
  executablePath: chrome,
  args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
try {
  const tab = await browser.newPage();
  tab.on('pageerror', (e) => console.log('pageerror:', e.message));
  await tab.goto(`http://127.0.0.1:${server.address().port}/`);
  await tab.waitForFunction(() => window.__shots || window.__error, null, { timeout: 15 * 60 * 1000 });
  const err = await tab.evaluate(() => window.__error);
  if (err) throw new Error(err);
  const shots = await tab.evaluate(() => window.__shots);
  const info = await tab.evaluate(() => window.__bounds);
  await mkdir(o.out, { recursive: true });
  for (const [name, url] of Object.entries(shots)) {
    const f = join(o.out, `${o.prefix ? o.prefix + '_' : ''}${name}.png`);
    await writeFile(f, Buffer.from(url.split(',')[1], 'base64'));
    console.log(f);
  }
  console.log(`parts ${info.parts}, triangles ${info.triangles}, size mm ${info.hi.map((h, i) => Math.round(h - info.lo[i])).join(' x ')}`);
} finally {
  await browser.close();
  server.close();
}
