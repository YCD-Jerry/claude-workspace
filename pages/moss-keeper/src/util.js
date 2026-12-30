// Small deterministic helpers shared by every module.
export function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export function makeRng(seed) {
  const r = mulberry32(seed);
  const f = () => r();
  f.range = (a, b) => a + (b - a) * r();
  f.int = (a, b) => Math.floor(a + (b - a + 1) * r());
  f.pick = (arr) => arr[Math.floor(r() * arr.length)];
  f.sign = () => (r() < 0.5 ? -1 : 1);
  f.gauss = () => (r() + r() + r() + r() - 2) / 2; // ~[-1,1], peaked
  return f;
}
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
export const smoother = (t) => { t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10); };
export const sstep = (a, b, x) => smooth((x - a) / (b - a));
export const remap = (x, a, b, c, d) => c + (d - c) * clamp((x - a) / (b - a));
export const easeIn = (t, p = 2) => Math.pow(clamp(t), p);
export const easeOut = (t, p = 2) => 1 - Math.pow(1 - clamp(t), p);
export const easeInOut = (t, p = 2) => { t = clamp(t); return t < 0.5 ? 0.5 * Math.pow(2 * t, p) : 1 - 0.5 * Math.pow(2 - 2 * t, p); };

function h2(ix, iy, s) {
  let h = Math.imul(ix, 374761393) ^ Math.imul(iy, 668265263) ^ Math.imul(s, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
export function hash1(i, s = 0) { return h2(i, 7919, s); }
export function vnoise(x, y, s = 0) {
  const ix = Math.floor(x), iy = Math.floor(y);
  const fx = x - ix, fy = y - iy;
  const u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  const a = h2(ix, iy, s), b = h2(ix + 1, iy, s), c = h2(ix, iy + 1, s), d = h2(ix + 1, iy + 1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
export function fbm(x, y, s = 0, oct = 4) {
  let a = 0, w = 0.5, f = 1, n = 0;
  for (let i = 0; i < oct; i++) { a += w * vnoise(x * f, y * f, s + i * 17); n += w; w *= 0.5; f *= 2.03; }
  return a / n;
}
export function noise1(x, s = 0) { return vnoise(x, 0.5, s); }

// colour helpers ------------------------------------------------------------
export function hex(h) {
  if (Array.isArray(h)) return h;
  const n = parseInt(h.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
export function rgb(c, a = 1) {
  c = hex(c);
  return a >= 1 ? `rgb(${c[0] | 0},${c[1] | 0},${c[2] | 0})` : `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
}
export function mix(c1, c2, t) { c1 = hex(c1); c2 = hex(c2); return [lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t)]; }
export function jitter(c, rng, amt = 10, hueAmt = 0.6) {
  c = hex(c);
  const v = rng.gauss() * amt;
  return [clamp(c[0] + v + rng.gauss() * amt * hueAmt, 0, 255), clamp(c[1] + v + rng.gauss() * amt * hueAmt, 0, 255), clamp(c[2] + v + rng.gauss() * amt * hueAmt, 0, 255)];
}
export function scaleC(c, k) { c = hex(c); return [clamp(c[0] * k, 0, 255), clamp(c[1] * k, 0, 255), clamp(c[2] * k, 0, 255)]; }
