// Opens a film page for frame-by-frame work. Used by render.cjs and probe.cjs.
const path = require('path'), fs = require('fs');
module.exports = async (html, w, h) => {
  const { chromium } = require('playwright');
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: w, height: h } }), seen = new Set();
  const say = m => { m = m.slice(0, 900); if (!/GPU stall/.test(m) && !seen.has(m)) { seen.add(m); console.log(m); } };
  p.on('pageerror', e => say('ERR ' + e.message)); p.on('console', m => { if (m.type() === 'error' || /THREE\./.test(m.text())) say(m.text()); });
  await p.goto('file://' + path.resolve(html) + '?capture=1'); await p.waitForFunction(() => window.ready, { timeout: 110000 }); return [b, p];
};
