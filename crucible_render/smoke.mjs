import { createServer } from 'node:http';
import { readFile, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright-core';
const page = `<!doctype html>
<script type="importmap">{ "imports": { "crucible": "/node_modules/crucible/build/crucible.module.js" } }</script>
<canvas width="512" height="512"></canvas>
<script type="module">
  import { CrucibleRenderer, box } from 'crucible';
  const parts = [{ name: 'Box', geometry: box(),
    matrix: new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]),
    material: { color: [0.8,0.3,0.2], metallic: 0, roughness: 0.35, emission: 0 } }];
  const canvas = document.querySelector('canvas');
  new CrucibleRenderer(canvas, parts, { samples: 4, memoryBudgetMiB: 256 }).render({ eye: [3,2.5,4], target: [0,0,0] });
  window.pngDataUrl = canvas.toDataURL('image/png');
</script>`;
const server = createServer(async (req, res) => {
  if (req.url === '/') return res.writeHead(200, {'Content-Type':'text/html'}).end(page);
  let f; try { f = await readFile(`.${req.url}`); } catch { return res.writeHead(404).end(); } res.writeHead(200, {'Content-Type':'text/javascript'}).end(f);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const browser = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium', args: ['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'] });
const tab = await browser.newPage();
tab.on('console', m => console.log('page:', m.text()));
tab.on('pageerror', e => console.log('pageerror:', e.message));
await tab.goto(`http://127.0.0.1:${server.address().port}/`);
await tab.waitForFunction(() => window.pngDataUrl, null, {timeout: 30000});
await writeFile('smoke.png', Buffer.from((await tab.evaluate(() => window.pngDataUrl)).split(',')[1], 'base64'));
await browser.close(); server.close(); console.log('ok');
