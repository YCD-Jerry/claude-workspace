// Procedural buffers: looping noise beds, the reverb impulse response, periodic waves. Cached per sample rate / context.
import { Rng } from './core.js';

const bufCache = new Map(); // sampleRate -> {noise, ir}
const waveCache = new WeakMap(); // ctx -> waves

function makeBuffer(ctx, ch, len, sr) {
  return typeof AudioBuffer === 'function'
    ? new AudioBuffer({ numberOfChannels: ch, length: len, sampleRate: sr })
    : ctx.createBuffer(ch, len, sr);
}

function loopable(raw, n, x) {
  // raw has n + x samples; crossfade the tail into the head so the loop point is seamless
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) out[i] = raw[i];
  for (let i = 0; i < x; i++) {
    const a = i / x;
    out[i] = raw[i] * Math.sqrt(a) + raw[n + i] * Math.sqrt(1 - a);
  }
  return out;
}

function noiseChannel(kind, n, x, rng) {
  const m = n + x;
  const raw = new Float32Array(m);
  if (kind === 'white') {
    for (let i = 0; i < m; i++) raw[i] = rng.bi();
  } else if (kind === 'pink') {
    let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
    for (let i = 0; i < m; i++) {
      const w = rng.bi();
      b0 = 0.99886 * b0 + w * 0.0555179; b1 = 0.99332 * b1 + w * 0.0750759; b2 = 0.969 * b2 + w * 0.153852;
      b3 = 0.8665 * b3 + w * 0.3104856; b4 = 0.55 * b4 + w * 0.5329522; b5 = -0.7616 * b5 - w * 0.016898;
      raw[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362) * 0.11;
      b6 = w * 0.115926;
    }
  } else { // brown, leaky
    let y = 0;
    for (let i = 0; i < m; i++) { y = 0.995 * y + rng.bi() * 0.06; raw[i] = y; }
  }
  let mean = 0;
  for (let i = 0; i < m; i++) mean += raw[i];
  mean /= m;
  let rms = 0;
  for (let i = 0; i < m; i++) { raw[i] -= mean; rms += raw[i] * raw[i]; }
  rms = Math.sqrt(rms / m);
  const k = 0.25 / rms; // every bed has RMS 0.25
  for (let i = 0; i < m; i++) raw[i] *= k;
  return loopable(raw, n, x);
}

function makeNoise(ctx, sr, kind, seconds, seed) {
  const n = Math.floor(seconds * sr), x = Math.floor(0.06 * sr);
  const buf = makeBuffer(ctx, 2, n, sr);
  for (let c = 0; c < 2; c++) buf.copyToChannel(noiseChannel(kind, n, x, new Rng(seed + c * 7919)), c);
  return buf;
}

/** Hall-ish impulse response: sparse early reflections + exponentially decaying noise that gets darker with time. */
function makeIR(ctx, sr, seconds, t60, seed) {
  const n = Math.floor(seconds * sr);
  const buf = makeBuffer(ctx, 2, n, sr);
  const pre = Math.floor(0.014 * sr);
  for (let c = 0; c < 2; c++) {
    const rng = new Rng(seed + c * 104729);
    const d = new Float32Array(n);
    let lp = 0, hp = 0, prevIn = 0;
    const hpA = Math.exp(-2 * Math.PI * 90 / sr);
    for (let i = pre; i < n; i++) {
      const t = (i - pre) / sr;
      const fc = 1100 + 9000 * Math.exp(-t * 2.2);
      const a = 1 - Math.exp(-2 * Math.PI * fc / sr);
      const build = Math.min(1, t / 0.035);
      const env = Math.exp(-6.908 * t / t60) * (0.25 + 0.75 * build);
      lp += a * (rng.bi() - lp);
      hp = hpA * (hp + lp - prevIn); prevIn = lp;
      d[i] = hp * env;
    }
    // early reflections
    for (let k = 0; k < 9; k++) {
      const t = 0.006 + rng.range(0.004, 0.011) * (k + 1) * (0.9 + 0.2 * c);
      const i = Math.floor(t * sr);
      const amp = 0.5 * Math.exp(-t * 14) * (k % 2 ? -1 : 1);
      if (i + 2 < n) { d[i] += amp; d[i + 1] += amp * 0.5; d[i + 2] -= amp * 0.3; }
    }
    const fade = Math.floor(0.15 * sr);
    for (let i = 0; i < fade; i++) d[n - 1 - i] *= i / fade;
    buf.copyToChannel(d, c);
  }
  return buf;
}

const WAVES = {
  piano: Array.from({ length: 24 }, (_, i) => Math.pow(i + 1, -1.15) * (1 + 0.3 * Math.sin((i + 1) * 1.7))),
  harp: Array.from({ length: 16 }, (_, i) => Math.pow(i + 1, -1.35)),
  celesta: [1, 0.04, 0.22, 0.02, 0.1, 0, 0.05, 0, 0.02],
  horn: [1, 0.72, 0.46, 0.3, 0.2, 0.12, 0.08, 0.05, 0.03, 0.02],
  bird: [1, 0.16, 0.05],
  moan: [1, 0.62, 0.4, 0.26, 0.13, 0.07, 0.03],
  hum: [1, 0.75, 0.5, 0.2, 0.26, 0.1, 0.12, 0.04, 0.05],
  strings: Array.from({ length: 40 }, (_, i) => (1 / (i + 1)) * (1 + 0.35 * Math.cos((i + 1) * 0.9))),
};

export function getLib(ctx) {
  const sr = ctx.sampleRate;
  let b = bufCache.get(sr);
  if (!b) {
    b = {
      noise: {
        white: makeNoise(ctx, sr, 'white', 2.9, 101),
        pink: makeNoise(ctx, sr, 'pink', 4.7, 202),
        brown: makeNoise(ctx, sr, 'brown', 5.3, 303),
      },
      ir: makeIR(ctx, sr, 2.7, 2.3, 404),
    };
    bufCache.set(sr, b);
  }
  let waves = waveCache.get(ctx);
  if (!waves) {
    waves = {};
    for (const k in WAVES) {
      const h = WAVES[k];
      const re = new Float32Array(h.length + 1), im = new Float32Array(h.length + 1);
      for (let i = 0; i < h.length; i++) im[i + 1] = h[i];
      waves[k] = ctx.createPeriodicWave(re, im);
    }
    waveCache.set(ctx, waves);
  }
  return { noise: b.noise, ir: b.ir, waves };
}
