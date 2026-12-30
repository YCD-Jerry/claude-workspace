// node tools/render.mjs <f0> <f1> [cel=1.5]  -> out/frames/f_%05d.jpg  (frames f0..f1-1 at 24 fps)
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import path from 'path'; import fs from 'fs';
const [f0, f1, cel = '1.5'] = process.argv.slice(2);
fs.mkdirSync('out/frames', { recursive: true });
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1040 } });
page.on('pageerror', (e) => console.log('[pageerror]', e.message.slice(0, 500)));
await page.goto('file://' + path.resolve('index.html') + `?cel=${cel}&test=1`);
await page.waitForFunction('window.__ready === true', null, { timeout: 180000 });
const t0 = Date.now();
for (let f = Number(f0); f < Number(f1); f++) {
  const url = await page.evaluate((f) => { window.__shot({ t: f / 24 + 1e-4 }); return window.__canvas.toDataURL('image/jpeg', 0.95); }, f);
  fs.writeFileSync(`out/frames/f_${String(f).padStart(5, '0')}.jpg`, Buffer.from(url.split(',')[1], 'base64'));
  if ((f - f0) % 100 === 0) console.log(f0, 'at', f, ((Date.now() - t0) / 1000).toFixed(0) + 's');
}
await browser.close(); console.log('done', f0, f1, ((Date.now() - t0) / 1000).toFixed(0) + 's');
