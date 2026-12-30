// Gouache background painter. Everything is laid down as opaque, slightly ragged
// brush dabs, back to front, the way a background artist blocks in a forest:
// dark masses first, then mid tones, then light, then a few bright accents.
import { makeRng, clamp, lerp, vnoise, fbm, hex, rgb, mix, jitter, scaleC, smooth } from './util.js';

export function makeCanvas(w, h) { const c = document.createElement('canvas'); c.width = Math.round(w); c.height = Math.round(h); return c; }

// ---- brush primitives -------------------------------------------------------
export function blob(ctx, x, y, rx, ry, ang, rng, n = 7, rough = 0.28) {
  const ca = Math.cos(ang), sa = Math.sin(ang);
  const pts = [];
  const ph = rng() * 6.283;
  for (let i = 0; i < n; i++) {
    const a = ph + (i / n) * 6.283, k = 1 + (rng() - 0.5) * 2 * rough;
    const px = Math.cos(a) * rx * k, py = Math.sin(a) * ry * k;
    pts.push([x + px * ca - py * sa, y + px * sa + py * ca]);
  }
  ctx.beginPath();
  const m0 = [(pts[0][0] + pts[n - 1][0]) / 2, (pts[0][1] + pts[n - 1][1]) / 2];
  ctx.moveTo(m0[0], m0[1]);
  for (let i = 0; i < n; i++) { const p = pts[i], q = pts[(i + 1) % n]; ctx.quadraticCurveTo(p[0], p[1], (p[0] + q[0]) / 2, (p[1] + q[1]) / 2); }
  ctx.fill();
}
// a single pointed brush touch (a leaf, a blade, a bark streak)
export function touch(ctx, x, y, len, wid, ang) {
  const ca = Math.cos(ang), sa = Math.sin(ang);
  const ax = x - ca * len / 2, ay = y - sa * len / 2, bx = x + ca * len / 2, by = y + sa * len / 2;
  const nx = -sa * wid / 2, ny = ca * wid / 2;
  ctx.beginPath(); ctx.moveTo(ax, ay);
  ctx.quadraticCurveTo(x + nx * 1.6, y + ny * 1.6, bx, by);
  ctx.quadraticCurveTo(x - nx * 1.2, y - ny * 1.2, ax, ay);
  ctx.fill();
}
export function setFill(ctx, c, a = 1) { ctx.fillStyle = rgb(c, a); }

// broad painterly wash: colourAt(u,v) sampled per dab, dabs overlap heavily
export function wash(ctx, x0, y0, w, h, colorAt, rng, { size = 90, alpha = 0.9, horiz = 2.2, jit = 5, density = 1 } = {}) {
  const n = Math.ceil((w * h) / (size * size) * 5 * density);
  for (let i = 0; i < n; i++) {
    const u = rng(), v = rng();
    const c = jitter(colorAt(u, v), rng, jit, 0.4);
    setFill(ctx, c, alpha);
    blob(ctx, x0 + u * w, y0 + v * h, size * horiz * rng.range(0.6, 1.3), size * rng.range(0.4, 0.9), rng.gauss() * 0.15, rng, 7, 0.3);
  }
}
// soft radial glow / mist puff (the only soft-edged tool; used for air, never for objects)
export function puff(ctx, x, y, rx, ry, c, a) {
  const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
  g.addColorStop(0, rgb(c, a)); g.addColorStop(0.5, rgb(c, a * 0.55)); g.addColorStop(1, rgb(c, 0));
  ctx.save(); ctx.translate(x, y); ctx.scale(rx, ry); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, 1, 0, 6.283); ctx.fill(); ctx.restore();
}
// paper tooth + pigment variation over a finished layer (keeps alpha)
let _grain = null;
export function grainCanvas() {
  if (_grain) return _grain;
  const s = 512, c = makeCanvas(s, s), x = c.getContext('2d'), d = x.createImageData(s, s);
  for (let j = 0; j < s; j++) for (let i = 0; i < s; i++) {
    const n = fbm(i / 3.1, j / 3.1, 5, 3) * 0.6 + vnoise(i / 37, j / 23, 9) * 0.4;
    const streak = vnoise(i / 40, j / 9, 13);
    const v = clamp(128 + (n - 0.5) * 120 + (streak - 0.5) * 30, 0, 255);
    const k = (j * s + i) * 4; d.data[k] = v; d.data[k + 1] = v; d.data[k + 2] = v * 0.98 + 3; d.data[k + 3] = 255;
  }
  x.putImageData(d, 0, 0); _grain = c; return c;
}
export function gouacheTexture(ctx, w, h, amount = 0.22) {
  ctx.save(); ctx.globalCompositeOperation = 'source-atop';
  const g = grainCanvas();
  // soft-light style: overlay blend keeps mid values, modulates light/dark
  ctx.globalAlpha = amount; ctx.globalCompositeOperation = 'overlay';
  const pat = ctx.createPattern(g, 'repeat'); ctx.fillStyle = pat; ctx.scale(1.7, 1.7); ctx.fillRect(0, 0, w, h);
  ctx.restore();
}

// ---- palettes ---------------------------------------------------------------
export const PAL = {
  leaf: { dark: '#1f4038', mid: '#3a6b39', light: '#7da23f', hi: '#c0cf62' },
  leafWarm: { dark: '#2a4430', mid: '#4f7836', light: '#93ad45', hi: '#d6d470' },
  leafBlue: { dark: '#1d3d3d', mid: '#2f6247', light: '#5f9550', hi: '#a6c66b' },
  conifer: { dark: '#18363a', mid: '#27564a', light: '#4f8450', hi: '#8fb565' },
  trunk: { dark: '#2f302e', mid: '#514a40', light: '#8d7a59', hi: '#c4a873', moss: '#587a39', mossHi: '#8fae4a' },
  ground: { dark: '#274a33', mid: '#47753a', light: '#86ab48', hi: '#d3da7c', soil: '#5a4a38' },
  haze: '#cfe2cc', hazeWarm: '#f6e9bd', hazeCool: '#b9d3cf',
};
function fogged(c, k, haze) { return mix(c, haze, clamp(k)); }
function palFog(p, k, haze) { const o = {}; for (const key in p) o[key] = fogged(p[key], k, haze); return o; }

// ---- foliage ----------------------------------------------------------------
// One cushion of leaves, lit from (lx,ly) (unit vector pointing toward the light, screen space).
export function clump(ctx, cx, cy, r, pal, rng, { lx = -0.6, ly = -0.8, leaf = 5, detail = 1, flat = 1 } = {}) {
  const lf = clamp(leaf, 1.6, 26);
  const area = (r * r) / (lf * lf);
  // 1. dark mass with ragged, leafy edge
  setFill(ctx, pal.dark);
  blob(ctx, cx, cy, r * 0.92, r * 0.8 * flat, rng.gauss() * 0.3, rng, 9, 0.22);
  const nEdge = Math.ceil(clamp(area * 1.6, 8, 300) * detail);
  for (let i = 0; i < nEdge; i++) {
    const a = rng() * 6.283, rr = r * rng.range(0.72, 1.06);
    setFill(ctx, jitter(pal.dark, rng, 6));
    touch(ctx, cx + Math.cos(a) * rr, cy + Math.sin(a) * rr * 0.86 * flat, lf * rng.range(1.1, 1.9), lf * rng.range(0.7, 1.2), a + 1.57 + rng.gauss() * 0.7);
  }
  // sub-cushions catch the light on their tops
  const nSub = Math.round(clamp(2 + r / (lf * 4.5), 2, 7));
  const subs = [];
  for (let i = 0; i < nSub; i++) {
    const a = rng() * 6.283, d = r * rng.range(0.05, 0.6);
    subs.push([cx + Math.cos(a) * d + lx * r * 0.14, cy + Math.sin(a) * d * 0.8 * flat + ly * r * 0.16, r * rng.range(0.34, 0.58)]);
  }
  subs.sort((a, b) => a[1] - b[1]);
  const tones = [[pal.mid, 0.92, 1.0, 0.0], [pal.light, 0.7, 0.62, 0.26], [pal.hi, 0.36, 0.26, 0.5]];
  for (const [col, spread, dens, shift] of tones) {
    for (const [sx, sy, sr] of subs) {
      const n = Math.ceil(clamp((sr * sr) / (lf * lf) * 2.6 * dens, 2, 240) * detail);
      for (let i = 0; i < n; i++) {
        const a = rng() * 6.283, d = Math.sqrt(rng()) * sr * spread;
        const px = sx + Math.cos(a) * d + lx * sr * shift, py = sy + Math.sin(a) * d * 0.85 * flat + ly * sr * shift;
        setFill(ctx, jitter(col, rng, 8));
        touch(ctx, px, py, lf * rng.range(1.1, 2.3), lf * rng.range(0.55, 1.0), rng() * 3.14);
      }
    }
  }
}

// ---- trees ------------------------------------------------------------------
// Paints one tree through a 3D projector Q(x,y,z) -> {x,y,s} | null, so trunks converge
// correctly when the camera looks up.
export function tree(ctx, T, Q, o) {
  const rng = makeRng(T.seed);
  const { fog = 0, haze = PAL.haze, lx = -0.6, ly = -0.8, detail = 1, shade = 0, right = [1, 0, 0] } = o;
  const sh = (p) => { if (!shade) return p; const q = {}; for (const k in p) q[k] = mix(scaleC(p[k], 1 - 0.5 * shade), '#16303a', 0.3 * shade); return q; };
  const P = sh(palFog(PAL.trunk, fog, haze));
  const leafPal = sh(palFog(PAL[T.pal || 'leaf'], fog * 0.92, haze));
  const base = Q(T.x, 0, T.z) || Q(T.x, T.h * 0.45, T.z) || Q(T.x, T.h * 0.8, T.z); if (!base) return;
  const tTop = T.kind === 'conifer' ? 0.97 : 0.78;
  // trunk centre line in 3D
  const c3 = (t) => { const l = T.lean * T.h * t * t + Math.sin(t * 5 + T.seed) * T.d * 0.18 * t; return [T.x + right[0] * l, T.h * t, T.z + right[2] * l]; };
  const wM = (t) => T.d * (0.5 * (1 - 0.55 * t) + 0.5 * Math.pow(Math.max(0, 1 - t * 14), 2) * 0.9 + 0.02);
  const N = 26; const pts = [];
  for (let i = 0; i <= N; i++) { const t = (i / N) * tTop; const c = c3(t); const q = Q(c[0], c[1], c[2]); if (!q) { if (pts.length) break; else continue; } pts.push({ t, x: q.x, y: q.y, w: Math.max(wM(t) * q.s, 0.6), s: q.s }); }
  if (pts.length < 2) return;
  const Wpx = Math.max(T.d * base.s, 1.2);
  const at = (t) => { const f = clamp((t - pts[0].t) / Math.max(1e-3, pts[pts.length - 1].t - pts[0].t)) * (pts.length - 1); const i = Math.min(pts.length - 2, Math.floor(f)), u = f - i; const a = pts[i], b = pts[i + 1]; return { x: lerp(a.x, b.x, u), y: lerp(a.y, b.y, u), w: lerp(a.w, b.w, u), s: lerp(a.s, b.s, u), dx: b.x - a.x, dy: b.y - a.y }; };
  const tVis = pts[pts.length - 1].t;
  // --- crown clumps, as 3D points ---
  const crown = [];
  const add = (t, off, up, rM, flat) => { const c = c3(Math.min(t, 1)); const an = rng() * 6.283; const q = Q(c[0] + Math.cos(an) * off, T.h * t + up, c[2] + Math.sin(an) * off); if (q) crown.push({ x: q.x, y: q.y, r: rM * q.s, s: q.s, flat, z: rng(), t }); };
  if (T.kind === 'conifer') {
    const n = Math.round(clamp((T.h * base.s) / (22 + 26 * (1 - detail)), 6, 34));
    for (let i = 0; i < n; i++) { const k = i / (n - 1); const t = lerp(T.crownStart ?? 0.3, 0.99, k); const wdt = T.h * 0.17 * (1 - k * 0.82) * rng.range(0.75, 1.2); add(t, wdt * rng.range(0.3, 0.75), wdt * -0.2, wdt * rng.range(0.5, 0.75), 0.6); add(t, wdt * rng.range(0.3, 0.75), wdt * -0.2, wdt * rng.range(0.5, 0.75), 0.6); }
  } else {
    const n = Math.round(clamp(5 + T.h * 0.28 * (T.full ?? 1), 5, 24)); const cs = T.crownStart ?? 0.5; const cw = (T.spread ?? 0.3) * T.h;
    for (let i = 0; i < n; i++) { const t = lerp(cs, 1.02, Math.pow(rng(), 0.8)); const env = Math.sin(clamp((t - cs) / (1.05 - cs)) * Math.PI) * 0.75 + 0.3; add(t, Math.abs(rng.gauss()) * cw * env * 1.3, rng.gauss() * T.h * 0.03, T.h * rng.range(0.07, 0.13) * (T.clump ?? 1), rng.range(0.7, 0.95)); }
  }
  crown.sort((a, b) => a.z - b.z);
  const nBack = Math.floor(crown.length * 0.4);
  const darkPal = { dark: scaleC(leafPal.dark, 0.9), mid: mix(leafPal.dark, leafPal.mid, 0.45), light: mix(leafPal.mid, leafPal.light, 0.25), hi: leafPal.light };
  const lf = (c) => clamp(c.s * 0.42, 1.5, 22);
  for (let i = 0; i < nBack; i++) { const c = crown[i]; clump(ctx, c.x, c.y, c.r, fog > 0.75 ? leafPal : darkPal, rng, { lx, ly, leaf: lf(c), detail, flat: c.flat }); }
  // --- trunk ---
  ctx.beginPath();
  for (let i = 0; i < pts.length; i++) { const p = pts[i], q = pts[Math.min(i + 1, pts.length - 1)], r0 = pts[Math.max(i - 1, 0)]; const dx = q.x - r0.x, dy = q.y - r0.y, l = Math.hypot(dx, dy) || 1; p.nx = -dy / l; p.ny = dx / l; if (p.nx > 0) { p.nx = -p.nx; p.ny = -p.ny; } const x = p.x + p.nx * p.w, y = p.y + p.ny * p.w; i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }
  for (let i = pts.length - 1; i >= 0; i--) { const p = pts[i]; ctx.lineTo(p.x - p.nx * p.w, p.y - p.ny * p.w); }
  ctx.closePath(); setFill(ctx, P.mid); ctx.fill();
  const Hpx = Math.hypot(pts[pts.length - 1].x - pts[0].x, pts[pts.length - 1].y - pts[0].y);
  if (Wpx > 5) {
    const nS = Math.ceil(clamp((Hpx * Wpx) / 520, 6, 900) * detail);
    for (let i = 0; i < nS; i++) {
      const t = rng() * tVis, u = rng() * 2 - 1; const a = at(t); const w = a.w;
      const lit = -u * Math.sign(lx || -1);
      let col = lit > 0.35 ? P.light : lit < -0.15 ? P.dark : P.mid;
      if (lit > 0.78 && rng() < 0.5) col = P.hi;
      const mossy = t < 0.12 * rng() + 0.02 || (rng() < 0.05 && lit < 0.6); if (mossy) col = rng() < 0.3 ? P.mossHi : P.moss;
      setFill(ctx, jitter(col, rng, 7), 0.95);
      const len = clamp(w * 2 * rng.range(0.5, 1.6) * (mossy ? 0.35 : 1), 5, 150);
      touch(ctx, a.x + u * w * 0.88, a.y, len, clamp(w * rng.range(0.12, 0.3), 1.2, 22), Math.atan2(a.dy, a.dx) + rng.gauss() * 0.12);
    }
    const bx = pts[0].x, by = pts[0].y;
    if (pts[0].t < 0.01) for (let i = 0; i < 6; i++) {
      const side = i % 2 ? 1 : -1; const rl = Wpx * rng.range(0.25, 0.7), rh = Wpx * rng.range(0.5, 1.2);
      const lit = side * lx < 0;
      setFill(ctx, jitter(lit ? P.mid : P.dark, rng, 6));
      const x0 = bx + side * Wpx * rng.range(0.25, 0.5);
      ctx.beginPath(); ctx.moveTo(x0, by - rh);
      ctx.quadraticCurveTo(x0 + side * rl * 0.25, by - rh * 0.25, x0 + side * rl, by + Wpx * 0.06);
      ctx.quadraticCurveTo(x0 + side * rl * 0.4, by + Wpx * 0.1, x0 - side * Wpx * 0.1, by + Wpx * 0.05); ctx.closePath(); ctx.fill();
      if (lit) { setFill(ctx, jitter(P.light, rng, 6)); touch(ctx, x0 + side * rl * 0.3, by - rh * 0.45, rh * 0.6, Math.max(1.5, rl * 0.14), -Math.PI / 2 + side * 0.35); }
    }
    if (pts[0].t < 0.01) for (let i = 0; i < 14; i++) { setFill(ctx, jitter(rng() < 0.35 ? P.mossHi : P.moss, rng, 8)); blob(ctx, bx + rng.gauss() * Wpx * 0.6, by - rng() * Wpx * 0.35, Wpx * rng.range(0.08, 0.2), Wpx * rng.range(0.04, 0.09), 0, rng, 6, 0.3); }
  }
  // --- branches (broadleaf) ---
  if (T.kind !== 'conifer' && Wpx > 3) {
    setFill(ctx, P.mid);
    for (let i = nBack; i < crown.length; i += 2) {
      const c = crown[i]; const a = at(clamp(c.t - 0.16, 0.3, tVis)); const w0 = a.w * 0.5;
      ctx.beginPath(); ctx.moveTo(a.x - w0, a.y); ctx.quadraticCurveTo(lerp(a.x, c.x, 0.35), lerp(a.y, c.y, 0.75), c.x, c.y);
      ctx.quadraticCurveTo(lerp(a.x, c.x, 0.4) + w0, lerp(a.y, c.y, 0.6) + w0, a.x + w0, a.y + w0 * 2); ctx.closePath(); ctx.fill();
    }
  }
  for (let i = nBack; i < crown.length; i++) { const c = crown[i]; clump(ctx, c.x, c.y, c.r, leafPal, rng, { lx, ly, leaf: lf(c), detail, flat: c.flat }); }
}

// ---- small things -----------------------------------------------------------
export function grassTuft(ctx, x, y, h, pal, rng, { n = 9, lx = -0.6, wind = 0 } = {}) {
  for (let i = 0; i < n; i++) {
    const a = -Math.PI / 2 + rng.gauss() * 0.55 + wind, hh = h * rng.range(0.45, 1.1);
    const c = rng() < 0.3 ? pal.light : rng() < 0.55 ? pal.mid : pal.dark;
    setFill(ctx, jitter(c, rng, 8));
    const bx = x + rng.gauss() * h * 0.22; const tx = bx + Math.cos(a) * hh, ty = y + Math.sin(a) * hh; const w = Math.max(1, h * 0.07);
    ctx.beginPath(); ctx.moveTo(bx - w, y); ctx.quadraticCurveTo(bx - w * 0.3 + (tx - bx) * 0.2, y - hh * 0.6, tx, ty); ctx.quadraticCurveTo(bx + w * 1.2 + (tx - bx) * 0.3, y - hh * 0.5, bx + w, y); ctx.closePath(); ctx.fill();
  }
}
export function fern(ctx, x, y, size, pal, rng, lx = -0.6) {
  const nf = rng.int(5, 8);
  for (let f = 0; f < nf; f++) {
    const a = -Math.PI / 2 + (f / (nf - 1) - 0.5) * 2.5 + rng.gauss() * 0.12; const len = size * rng.range(0.7, 1.15);
    const lit = Math.cos(a) * lx > 0.1; const col = lit ? pal.light : rng() < 0.5 ? pal.mid : pal.dark;
    const steps = 9; let px = x, py = y; let dir = a;
    for (let i = 0; i < steps; i++) {
      const t = i / steps; dir += (Math.cos(a) > 0 ? 1 : -1) * 0.09 + 0.02; const st = len / steps;
      const nx = px + Math.cos(dir) * st, ny = py + Math.sin(dir) * st + t * st * 0.5;
      const lw = size * 0.2 * (1 - t) + 1.2;
      setFill(ctx, jitter(col, rng, 7));
      for (const sd of [-1, 1]) touch(ctx, (px + nx) / 2 + Math.cos(dir + sd * 1.35) * lw * 0.5, (py + ny) / 2 + Math.sin(dir + sd * 1.35) * lw * 0.5, lw, Math.max(1.2, st * 0.7), dir + sd * 1.15);
      px = nx; py = ny;
    }
  }
}
export function flowers(ctx, x, y, spread, size, rng, cols = ['#f6f1df', '#f3d766', '#e9a9ba', '#c9b6ea']) {
  const n = rng.int(3, 9); const col = rng.pick(cols);
  for (let i = 0; i < n; i++) {
    const fx = x + rng.gauss() * spread, fy = y + rng.gauss() * spread * 0.4;
    setFill(ctx, jitter(col, rng, 6));
    for (let p = 0; p < 5; p++) { const a = (p / 5) * 6.283 + i; blob(ctx, fx + Math.cos(a) * size * 0.55, fy + Math.sin(a) * size * 0.45, size * 0.48, size * 0.4, a, rng, 5, 0.2); }
    setFill(ctx, '#e8b84a'); blob(ctx, fx, fy, size * 0.28, size * 0.25, 0, rng, 5, 0.15);
  }
}
export function rock(ctx, x, y, w, h, rng, { lx = -0.6, fog = 0, haze = PAL.haze } = {}) {
  const base = fogged('#6b716a', fog, haze), dark = fogged('#3f4a4a', fog, haze), light = fogged('#b3b49b', fog, haze), moss = fogged(PAL.ground.mid, fog, haze), mossL = fogged(PAL.ground.light, fog, haze);
  setFill(ctx, base); blob(ctx, x, y - h * 0.45, w * 0.55, h * 0.55, 0, rng, 7, 0.18);
  for (let i = 0; i < 26; i++) {
    const u = rng.gauss() * 0.5, v = rng();
    setFill(ctx, jitter(u * Math.sign(lx) < -0.12 ? light : u * Math.sign(lx) > 0.2 || v < 0.3 ? dark : base, rng, 6));
    blob(ctx, x + u * w * 0.5, y - v * h * 0.85, w * rng.range(0.07, 0.17), h * rng.range(0.06, 0.14), rng.gauss() * 0.4, rng, 6, 0.25);
  }
  for (let i = 0; i < 20; i++) { setFill(ctx, jitter(rng() < 0.4 ? mossL : moss, rng, 8)); blob(ctx, x + rng.gauss() * w * 0.3, y - h * rng.range(0.7, 1.0), w * rng.range(0.06, 0.16), h * 0.07, 0, rng, 6, 0.3); }
}
