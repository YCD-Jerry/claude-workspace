// Mixing probe: render short windows with element overrides and print levels.
//   node tools/audio/probe.mjs '[{"name":"groans","t0":38.8,"t1":50,"solo":"sfx","lv":{"only":true,"groan":1},"raw":true}, ...]'
// lv keys are the element names in src/audio/sfx.js (LV). raw = bypass master dynamics.
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
const require = createRequire(import.meta.url);
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const esbuild = require(path.join(root, 'node_modules/esbuild'));
const { chromium } = require('playwright');
const code = esbuild.buildSync({ entryPoints: [path.join(root, 'src/audio.js')], bundle: true, format: 'iife', globalName: 'MKAudio', write: false }).outputFiles[0].text;
const cfgs = JSON.parse(process.argv[2]);
const browser = await chromium.launch();
const page = await browser.newPage();
page.on('pageerror', (e) => console.error('[page error]', e));
await page.addScriptTag({ content: code });
const res = await page.evaluate(async (cfgs) => {
  const out = [];
  for (const c of cfgs) {
    const SR = 48000, len = Math.round(SR * (c.t1 - c.t0));
    const ctx = new OfflineAudioContext(2, len, SR);
    MKAudio.scheduleSoundtrack(ctx, { when: 0, offset: c.t0, _solo: c.solo || null, _lv: c.lv || null, _raw: !!c.raw, _skip: c.skip || [] });
    const tt = performance.now();
    const buf = await ctx.startRendering();
    const ms = (performance.now() - tt) / (c.t1 - c.t0);
    const L = buf.getChannelData(0), R = buf.getChannelData(1);
    const hop = Math.round(SR * (c.hop || 1)), rows = [];
    let pk = 0, sum = 0;
    for (let a = 0; a < len; a += hop) {
      let s = 0, n = 0;
      for (let i = a; i < Math.min(len, a + hop); i++) { const l = L[i], r = R[i]; s += l * l + r * r; n += 2; const m = Math.max(Math.abs(l), Math.abs(r)); if (m > pk) pk = m; }
      sum += s; rows.push(Math.round(10 * Math.log10(s / n + 1e-18)));
    }
    out.push({ name: c.name, rms: (10 * Math.log10(sum / (2 * len) + 1e-18)).toFixed(1), peak: (20 * Math.log10(pk + 1e-9)).toFixed(1), per: rows.join(' '), ms: ms.toFixed(0) });
  }
  return out;
}, cfgs);
await browser.close();
for (const r of res) console.log(`${r.name.padEnd(14)} rms ${r.rms.padStart(6)}  peak ${r.peak.padStart(6)}  cpu ${r.ms.padStart(4)} ms/s | ${r.per}`);
