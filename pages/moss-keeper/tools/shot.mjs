// node tools/shot.mjs <html> <outPrefix> '<json array of args for window.__shot>' [scale]
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import path from 'path';
const [html, prefix, argsJson, scale = '1'] = process.argv.slice(2);
const args = JSON.parse(argsJson);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1040 }, deviceScaleFactor: 1 });
page.on('console', (m) => { const t = m.text(); if (!/GPU stall|Automatic fallback/.test(t)) console.log('[page]', t.slice(0, 600)); });
page.on('pageerror', (e) => console.log('[pageerror]', e.message.slice(0, 1200)));
await page.goto('file://' + path.resolve(html) + (process.env.Q || ''));
await page.waitForFunction('window.__ready === true', null, { timeout: 180000 });
for (let i = 0; i < args.length; i++) {
  const t0 = Date.now();
  await page.evaluate((a) => window.__shot(a), args[i]);
  const name = `${prefix}_${String(args[i].name ?? i).padStart(2, '0')}.${scale === '1' ? 'png' : 'jpg'}`;
  const url = await page.evaluate((s) => {
    const c = window.__canvas || document.querySelector('canvas');
    if (s === 1) return c.toDataURL('image/png');
    const d = document.createElement('canvas'); d.width = c.width * s; d.height = c.height * s;
    const x = d.getContext('2d'); x.imageSmoothingQuality = 'high'; x.fillStyle = getComputedStyle(document.body).backgroundColor; x.fillRect(0, 0, d.width, d.height); x.drawImage(c, 0, 0, d.width, d.height);
    return d.toDataURL('image/jpeg', 0.9);
  }, Number(scale));
  const fs = await import('fs'); fs.writeFileSync(name, Buffer.from(url.split(',')[1], 'base64'));
  console.log(name, Date.now() - t0, 'ms');
}
await browser.close();
