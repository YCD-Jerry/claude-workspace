// Re-render the soundtrack offline in headless Chromium.
//   node tools/audio/render.mjs                    -> out/audio/soundtrack.wav (+ analysis + spectrogram)
//   node tools/audio/render.mjs --offset 40        -> out/audio/soundtrack_offset40.wav
//   node tools/audio/render.mjs --solo music|sfx|amb
//   node tools/audio/render.mjs --stop 20          -> calls handle.stop() at ctx time 20 s (render continues to prove silence)
//   node tools/audio/render.mjs --no-analyze
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';

const require = createRequire(import.meta.url);
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const esbuild = require(path.join(root, 'node_modules/esbuild'));
const { chromium } = require('playwright');

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : def; };
const offset = parseFloat(opt('offset', '0'));
const solo = opt('solo', null);
const stopAt = opt('stop', null);
const DUR = 82, SR = 48000;
const tag = (offset ? `_offset${offset}` : '') + (solo ? `_${solo}` : '') + (stopAt ? `_stop${stopAt}` : '');
const outDir = path.join(root, 'out/audio');
const out = opt('out', path.join(outDir, `soundtrack${tag}.wav`));
fs.mkdirSync(outDir, { recursive: true });

const built = esbuild.buildSync({ entryPoints: [path.join(root, 'src/audio.js')], bundle: true, format: 'iife', globalName: 'MKAudio', write: false });
const code = built.outputFiles[0].text;

const browser = await chromium.launch();
const page = await browser.newPage();
page.on('console', (m) => console.log('[page]', m.text()));
page.on('pageerror', (e) => console.error('[page error]', e));
await page.addScriptTag({ content: code });
const res = await page.evaluate(async ({ offset, solo, stopAt, DUR, SR }) => {
  const len = Math.round(SR * (DUR - offset));
  const ctx = new OfflineAudioContext(2, len, SR);
  const t0 = performance.now();
  const h = MKAudio.scheduleSoundtrack(ctx, { when: 0, offset, _solo: solo });
  const tSched = performance.now() - t0;
  if (stopAt !== null) ctx.suspend(parseFloat(stopAt)).then(() => { h.stop(); ctx.resume(); });
  const t1 = performance.now();
  const buf = await ctx.startRendering();
  const tRender = performance.now() - t1;
  // second schedule on a throwaway context to time a "seek" with warm caches
  const ctx2 = new OfflineAudioContext(2, SR, SR);
  const t2 = performance.now();
  const h2 = MKAudio.scheduleSoundtrack(ctx2, { when: 0, offset: 40 });
  const tSeek = performance.now() - t2;
  const L = buf.getChannelData(0), R = buf.getChannelData(1);
  let peak = 0;
  for (let i = 0; i < len; i++) { const a = Math.abs(L[i]), b = Math.abs(R[i]); if (a > peak) peak = a; if (b > peak) peak = b; }
  const pcm = new Int16Array(len * 2);
  for (let i = 0; i < len; i++) {
    pcm[2 * i] = Math.max(-32768, Math.min(32767, Math.round(L[i] * 32767)));
    pcm[2 * i + 1] = Math.max(-32768, Math.min(32767, Math.round(R[i] * 32767)));
  }
  const bytes = new Uint8Array(pcm.buffer);
  let s = '';
  const parts = [];
  for (let i = 0; i < bytes.length; i += 0x8000) { s = String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000)); parts.push(s); }
  return { b64: btoa(parts.join('')), peak, tSched, tRender, tSeek, steals: JSON.stringify(h.voiceSteals), nodes: h.nodeCount, nodesSeek: h2.nodeCount, len };
}, { offset, solo, stopAt, DUR, SR });
await browser.close();

const pcm = Buffer.from(res.b64, 'base64');
const hdr = Buffer.alloc(44);
hdr.write('RIFF', 0); hdr.writeUInt32LE(36 + pcm.length, 4); hdr.write('WAVEfmt ', 8); hdr.writeUInt32LE(16, 16);
hdr.writeUInt16LE(1, 20); hdr.writeUInt16LE(2, 22); hdr.writeUInt32LE(SR, 24); hdr.writeUInt32LE(SR * 4, 28);
hdr.writeUInt16LE(4, 32); hdr.writeUInt16LE(16, 34); hdr.write('data', 36); hdr.writeUInt32LE(pcm.length, 40);
fs.writeFileSync(out, Buffer.concat([hdr, pcm]));
console.log(`wrote ${path.relative(root, out)}  (${(res.len / SR).toFixed(2)} s)`);
console.log(`nodes: ${res.nodes} (seek to 40 s: ${res.nodesSeek})   schedule: ${res.tSched.toFixed(0)} ms (warm seek: ${res.tSeek.toFixed(0)} ms)   render: ${(res.tRender / 1000).toFixed(1)} s = ${(res.len / SR / (res.tRender / 1000)).toFixed(1)}x realtime`);
console.log(`voice steals: ${res.steals}`);
console.log(`float peak: ${res.peak.toFixed(4)} = ${(20 * Math.log10(res.peak || 1e-9)).toFixed(2)} dBFS`);
if (!args.includes('--no-analyze')) {
  try {
    execFileSync('python3', [path.join(root, 'tools/audio/analyze.py'), out, '--offset', String(offset)], { stdio: 'inherit' });
  } catch (e) { console.error('analysis failed:', e.message); }
}
