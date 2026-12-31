// Opens a film page for frame-by-frame work. Used by render.cjs and probe.cjs.
const path = require('path'), fs = require('fs');
module.exports = async (html, w, h) => {
  const { chromium } = require('playwright');
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: w, height: h } }), seen = new Set();
  const say = m => { m = m.slice(0, 900); if (!/GPU stall/.test(m) && !seen.has(m)) { seen.add(m); console.log(m); } };
  let broken; const stop = new Promise((_, no) => broken = no); stop.catch(() => {}); p.on('pageerror', e => { say('ERR ' + e.message + ' ' + ((e.stack || '').match(/[\w-]+\.js[^\s)]*:\d+:\d+/) || [''])[0]); broken(new Error('the page has an error, see above')); }); p.on('console', m => { if (m.type() === 'error' || /THREE\./.test(m.text())) say(m.text()); });
  await p.goto('file://' + path.resolve(html) + (html.includes('?') ? '&' : '?') + 'capture=1'); 
  try { await Promise.race([stop, p.waitForFunction(() => window.ready, null, { timeout: 300000 })]); } catch (e) { await b.close(); throw e; }      // a broken page fails at once, a heavy one gets five minutes
  return [b, p];
};
