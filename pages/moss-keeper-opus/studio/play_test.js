const { chromium } = require('playwright');
(async () => {
  const f = process.argv[2], b = await chromium.launch({ args: ['--autoplay-policy=user-gesture-required'] }), p = await b.newPage({ viewport: { width: 1280, height: 720 } }), er = [];
  p.on('pageerror', e => er.push('pageerror ' + e.message)); p.on('console', m => m.type() === 'error' && er.push('console ' + m.text()));
  const st = () => p.evaluate(() => { const v = document.querySelector('#v'); return { t: +v.currentTime.toFixed(2), d: +v.duration.toFixed(2), paused: v.paused, muted: v.muted, ended: v.ended, w: v.videoWidth, h: v.videoHeight, hint: document.querySelector('#hint').textContent, show: document.querySelector('#hint').classList.contains('show'), on: document.querySelector('#stage').classList.contains('on'), err: v.error && v.error.message }; });
  const t0 = Date.now(); await p.goto('file://' + f); await p.waitForFunction(() => document.querySelector('#v').readyState >= 2 || document.querySelector('#v').error, null, { timeout: 60000 }); console.log('ready after', Date.now() - t0, 'ms');
  await p.waitForTimeout(1500); console.log('autoplay', JSON.stringify(await st())); await p.screenshot({ path: process.argv[3] + '_a.png' });
  await p.mouse.click(640, 360); await p.waitForTimeout(900); console.log('clicked ', JSON.stringify(await st())); await p.screenshot({ path: process.argv[3] + '_b.png' });
  await p.mouse.click(640, 360); await p.waitForTimeout(300); console.log('paused  ', JSON.stringify(await st())); await p.mouse.click(640, 360);
  await p.evaluate(() => { const v = document.querySelector('#v'); v.currentTime = v.duration - .4; }); await p.waitForTimeout(1800); console.log('ended   ', JSON.stringify(await st())); await p.screenshot({ path: process.argv[3] + '_c.png' });
  await p.mouse.click(640, 360); await p.waitForTimeout(700); console.log('replay  ', JSON.stringify(await st())); console.log('errors', JSON.stringify(er)); await b.close();
})();
