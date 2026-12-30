import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import path from 'path';
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
page.on('console', (m) => console.log('[page]', m.type(), m.text().slice(0, 300)));
page.on('pageerror', (e) => console.log('[pageerror]', e.message.slice(0, 800)));
await page.goto('file://' + path.resolve('index.html') + '?cel=1');
const t0 = Date.now();
await page.waitForFunction(() => !document.getElementById('play').disabled, null, { timeout: 300000 });
console.log('play enabled after', Date.now() - t0, 'ms; progress', await page.evaluate(() => window.__film.paintProgress()));
await page.screenshot({ path: 'out/ui_start.png' });
await page.click('#play');
for (let i = 0; i < 5; i++) { await page.waitForTimeout(2000); console.log(await page.evaluate(() => ({ time: document.getElementById('time').textContent, prog: window.__film.paintProgress(), wait: document.getElementById('wait').className }))); }
await page.screenshot({ path: 'out/ui_play.png' });
await browser.close();
