// Effects animation: everything that is drawn by hand on top of the cel and background —
// the bird, flocks, mist, sunbeams, dust, soil, leaves, flame, wind and the trail.
// Drawn as flat shapes with hard edges, and stepped on twos like the rest of the animation.
import { makeRng, clamp, lerp, smooth, sstep, easeOut, easeIn, easeInOut, hash1, vnoise, fbm, rgb, mix, hex } from './util.js';
import { makeCanvas, blob, touch, setFill, puff } from './paint.js';

const INK = '#3a2a24';
export const on2 = (t) => Math.floor(t * 12 + 1e-4) / 12;
export const on3 = (t) => Math.floor(t * 8 + 1e-4) / 8;

// ---- mist ---------------------------------------------------------------------
let _mist = null;
export function mistTexture() {
  if (_mist) return _mist;
  const w = 1024, h = 320, c = makeCanvas(w, h), x = c.getContext('2d'), d = x.createImageData(w, h);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const u = i / w * 6.283; // tileable in x
    const n = fbm(Math.cos(u) * 1.6 + 5, Math.sin(u) * 1.6 + j / 90, 3, 5) * 0.7 + fbm(Math.cos(u) * 4 + 9, Math.sin(u) * 4 + j / 40, 11, 3) * 0.3;
    const env = Math.sin(clamp(j / h) * Math.PI); const a = clamp((n - 0.36) * 2.6) * env * env;
    const k = (j * w + i) * 4; d.data[k] = 235; d.data[k + 1] = 243; d.data[k + 2] = 232; d.data[k + 3] = a * 255;
  }
  x.putImageData(d, 0, 0); _mist = c; return c;
}
export function drawMist(ctx, W, t, { y, h, alpha = 0.5, speed = 6, scale = 2.2, phase = 0, tint = null } = {}) {
  const tex = mistTexture(); const w = tex.width * scale; let x0 = -(((t * speed + phase * 317) % w) + w) % w;
  ctx.save(); ctx.globalAlpha = alpha;
  for (let x = x0; x < W; x += w) ctx.drawImage(tex, x, y, w + 1, h);
  ctx.restore();
}

// ---- sunbeams -----------------------------------------------------------------
export function drawRays(ctx, W, H, t, { sx, sy, angle = 1.0, spread = 0.75, alpha = 0.3, n = 9, len = 2200, seed = 1, color = '#fff0b8' } = {}) {
  if (alpha <= 0) return;
  ctx.save(); ctx.globalCompositeOperation = 'screen';
  const tt = on3(t);
  for (let i = 0; i < n; i++) {
    const a = angle + (hash1(i, seed) - 0.5) * spread; const wdt = 0.018 + hash1(i, seed + 5) * 0.06;
    const shim = 0.6 + 0.4 * vnoise(tt * 0.35 + i * 3.1, i, seed);
    const L = len * (0.6 + hash1(i, seed + 9) * 0.5);
    const g = ctx.createLinearGradient(sx, sy, sx + Math.cos(a) * L, sy + Math.sin(a) * L);
    g.addColorStop(0, rgb(color, 0)); g.addColorStop(0.12, rgb(color, alpha * shim)); g.addColorStop(0.55, rgb(color, alpha * shim * 0.6)); g.addColorStop(1, rgb(color, 0));
    ctx.fillStyle = g;
    for (const k of [1, 0.55]) {
      ctx.beginPath(); ctx.moveTo(sx + Math.cos(a - wdt * 0.3 * k) * 60, sy + Math.sin(a - wdt * 0.3 * k) * 60);
      ctx.lineTo(sx + Math.cos(a - wdt * k) * L, sy + Math.sin(a - wdt * k) * L); ctx.lineTo(sx + Math.cos(a + wdt * k) * L, sy + Math.sin(a + wdt * k) * L);
      ctx.lineTo(sx + Math.cos(a + wdt * 0.3 * k) * 60, sy + Math.sin(a + wdt * 0.3 * k) * 60); ctx.closePath(); ctx.fill();
    }
  }
  ctx.restore();
}
export function drawMotes(ctx, W, H, t, { n = 46, alpha = 1, seed = 2, region = [0, 0, W, H] } = {}) {
  if (alpha <= 0) return;
  const tt = on2(t); ctx.save(); ctx.globalCompositeOperation = 'screen';
  for (let i = 0; i < n; i++) {
    const sp = 6 + hash1(i, seed) * 14; const x = region[0] + ((hash1(i, seed + 1) * region[2] + tt * sp * (hash1(i, seed + 2) - 0.3)) % region[2] + region[2]) % region[2];
    const y = region[1] + (((hash1(i, seed + 3) * region[3] - tt * sp * 0.6) % region[3]) + region[3]) % region[3];
    const tw = 0.4 + 0.6 * vnoise(tt * 1.3 + i * 7.7, i, seed); const r = 1.2 + hash1(i, seed + 4) * 2.6;
    ctx.fillStyle = rgb('#fff3c6', alpha * tw * 0.8); ctx.beginPath(); ctx.arc(x + Math.sin(tt * 0.8 + i) * 9, y, r, 0, 6.283); ctx.fill();
  }
  ctx.restore();
}
export function glow(ctx, x, y, r, color, a) { if (a <= 0) return; ctx.save(); ctx.globalCompositeOperation = 'screen'; puff(ctx, x, y, r, r, color, clamp(a)); ctx.restore(); }

// ---- the little bird ------------------------------------------------------------
// pose: 'perch' | 'fly' ; wing 0..3 (flap drawing) ; look -1..1 (head turn) ; s = body length in px
export function drawBird(ctx, x, y, s, { pose = 'perch', wing = 0, look = 0, face = 1, tilt = 0, squash = 1 } = {}) {
  const C = { back: '#55708a', wing: '#3f566f', belly: '#f3ead2', breast: '#e08a4e', cap: '#2f3a4a', cheek: '#fbf6e6', beak: '#3a3230', leg: '#6b4a3a' };
  ctx.save(); ctx.translate(x, y); ctx.scale(face * s / 100, (s / 100) * squash); ctx.rotate(tilt);
  ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.strokeStyle = INK; ctx.lineWidth = 3.4;
  const fs = (c) => { ctx.fillStyle = c; ctx.fill(); ctx.stroke(); };
  if (pose === 'perch') {
    // legs
    ctx.lineWidth = 3; ctx.strokeStyle = C.leg; ctx.beginPath(); ctx.moveTo(-6, -8); ctx.lineTo(-8, 0); ctx.moveTo(8, -8); ctx.lineTo(7, 0); ctx.stroke(); ctx.strokeStyle = INK; ctx.lineWidth = 3.4;
    // tail
    ctx.beginPath(); ctx.moveTo(-30, -30); ctx.lineTo(-74, -16); ctx.lineTo(-70, -6); ctx.lineTo(-26, -18); ctx.closePath(); fs(C.wing);
    // body
    ctx.beginPath(); ctx.moveTo(-36, -34); ctx.bezierCurveTo(-34, -70, 16, -82, 36, -56); ctx.bezierCurveTo(48, -36, 34, -6, 4, -6); ctx.bezierCurveTo(-18, -6, -36, -14, -36, -34); ctx.closePath(); fs(C.belly);
    // breast patch
    ctx.save(); ctx.clip(); ctx.fillStyle = C.breast; ctx.beginPath(); ctx.ellipse(30, -38, 22, 26, 0.3, 0, 6.283); ctx.fill(); ctx.fillStyle = 'rgba(120,110,150,0.25)'; ctx.beginPath(); ctx.ellipse(-2, -2, 46, 16, 0, 0, 6.283); ctx.fill(); ctx.restore();
    // wing
    ctx.beginPath(); ctx.moveTo(-38, -38); ctx.bezierCurveTo(-30, -66, 6, -66, 14, -46); ctx.bezierCurveTo(6, -28, -22, -20, -46, -22); ctx.closePath(); fs(C.back);
    ctx.beginPath(); ctx.moveTo(-34, -30); ctx.quadraticCurveTo(-10, -30, 6, -42); ctx.lineWidth = 2.2; ctx.stroke(); ctx.lineWidth = 3.4;
    // head
    const hx = 30 + look * 5, hy = -74;
    ctx.beginPath(); ctx.arc(hx, hy, 24, 0, 6.283); fs(C.cheek);
    ctx.save(); ctx.clip(); ctx.fillStyle = C.cap; ctx.beginPath(); ctx.ellipse(hx - 4 - look * 6, hy - 16, 30, 16, -0.1, 0, 6.283); ctx.fill(); ctx.restore();
    ctx.beginPath(); ctx.arc(hx, hy, 24, 0, 6.283); ctx.stroke();
    // beak + eye
    const bx = hx + 20 + look * 6;
    ctx.beginPath(); ctx.moveTo(bx, hy - 5); ctx.lineTo(bx + 15 + look * 3, hy + 1); ctx.lineTo(bx, hy + 6); ctx.closePath(); fs(C.beak);
    ctx.fillStyle = '#1c1a1c'; ctx.beginPath(); ctx.arc(hx + 9 + look * 7, hy - 3, 4.6, 0, 6.283); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(hx + 10.5 + look * 7, hy - 4.6, 1.6, 0, 6.283); ctx.fill();
  } else {
    // flying: body stretched, wings in 4 drawings (up, mid-up, down, mid-down)
    const up = [-1, -0.35, 1, 0.3][wing % 4];
    ctx.beginPath(); ctx.moveTo(-34, 0); ctx.lineTo(-78, 8); ctx.lineTo(-72, 18); ctx.lineTo(-30, 10); ctx.closePath(); fs(C.wing);
    // far wing
    ctx.beginPath(); ctx.moveTo(-4, -6); ctx.quadraticCurveTo(-10, -30 * up - 16, -34 - 10 * up, -62 * up); ctx.quadraticCurveTo(0, -30 * up, 16, -4); ctx.closePath(); fs(C.wing);
    ctx.beginPath(); ctx.moveTo(-40, 2); ctx.bezierCurveTo(-30, -22, 30, -26, 44, -6); ctx.bezierCurveTo(40, 16, -10, 22, -40, 2); ctx.closePath(); fs(C.belly);
    ctx.save(); ctx.clip(); ctx.fillStyle = C.breast; ctx.beginPath(); ctx.ellipse(26, 6, 22, 14, 0, 0, 6.283); ctx.fill(); ctx.fillStyle = C.back; ctx.beginPath(); ctx.ellipse(-6, -18, 40, 12, 0, 0, 6.283); ctx.fill(); ctx.restore();
    ctx.beginPath(); ctx.arc(46, -8, 17, 0, 6.283); fs(C.cheek);
    ctx.save(); ctx.clip(); ctx.fillStyle = C.cap; ctx.beginPath(); ctx.ellipse(42, -20, 22, 11, 0, 0, 6.283); ctx.fill(); ctx.restore();
    ctx.beginPath(); ctx.moveTo(60, -10); ctx.lineTo(74, -5); ctx.lineTo(60, -1); ctx.closePath(); fs(C.beak);
    ctx.fillStyle = '#1c1a1c'; ctx.beginPath(); ctx.arc(52, -9, 3.4, 0, 6.283); ctx.fill();
    // near wing
    ctx.beginPath(); ctx.moveTo(-10, -2); ctx.quadraticCurveTo(-22, -36 * up - 10, -52 - 12 * up, -76 * up + 4); ctx.quadraticCurveTo(-34, -30 * up + 6, -24 + 8 * up, -18 * up + 8); ctx.quadraticCurveTo(4, -22 * up, 22, 2); ctx.closePath(); fs(C.back);
  }
  ctx.restore();
}
// distant birds: a flapping V. (x,y) px, s wingspan px
export function drawFarBird(ctx, x, y, s, wing, color = '#3b3a40') {
  const up = [-0.9, -0.2, 0.75, 0.15][wing % 4];
  ctx.fillStyle = color; ctx.beginPath();
  ctx.moveTo(x - s / 2, y - up * s * 0.42); ctx.quadraticCurveTo(x - s * 0.2, y - up * s * 0.12 - s * 0.1, x, y - s * 0.03);
  ctx.quadraticCurveTo(x + s * 0.2, y - up * s * 0.12 - s * 0.1, x + s / 2, y - up * s * 0.42);
  ctx.quadraticCurveTo(x + s * 0.18, y - up * s * 0.02 + s * 0.06, x, y + s * 0.1); ctx.quadraticCurveTo(x - s * 0.18, y - up * s * 0.02 + s * 0.06, x - s / 2, y - up * s * 0.42); ctx.fill();
}
// a flock bursting out of (ox,oy): birds = [{a (angle), v (px/s), s, d (delay), ph}]
export function makeFlock(seed, n, o = {}) {
  const r = makeRng(seed); const b = [];
  for (let i = 0; i < n; i++) b.push({ a: -Math.PI / 2 + r.gauss() * (o.spread ?? 0.9) + (o.lean ?? 0), v: r.range(260, 620) * (o.speed ?? 1), s: r.range(10, 30) * (o.size ?? 1), d: r() * (o.stagger ?? 0.7), ph: r.int(0, 3), ox: r.gauss() * (o.w ?? 120), oy: r.gauss() * 16, wob: r() * 6 });
  return b;
}
export function drawFlock(ctx, flock, ox, oy, t, color) {
  const tt = on2(t);
  for (const b of flock) {
    const e = tt - b.d; if (e < 0) continue;
    const dist = b.v * (e * 0.75 + 0.6 * (1 - Math.exp(-e * 1.6)));
    const x = ox + b.ox + Math.cos(b.a) * dist + Math.sin(e * 2.2 + b.wob) * 22, y = oy + b.oy + Math.sin(b.a) * dist * 0.8 + Math.cos(e * 1.7 + b.wob) * 10;
    drawFarBird(ctx, x, y, b.s * (1 - clamp(e * 0.05)), Math.floor(tt * 12) + b.ph, color);
  }
}

// ---- cel smoke / dust -----------------------------------------------------------
// One billow: a cluster of lobes with a hard shadow, drawn like effects animation.
export function billow(ctx, x, y, r, seed, { age = 0, light = '#e6d6b4', shade = '#b09c8c', line = '#84705f', lit = [-0.5, -0.6], erode = 0, lw = 2.2 } = {}) {
  if (erode >= 0.98) return;
  const rng = makeRng(seed + Math.floor(age * 6) * 131); // shape changes every other drawing
  // an irregular mass: one body, a few big shoulders, small knuckles along the top edge
  const k = 1 - 0.3 * erode; const lobes = [[x, y, r * 0.58 * k]];
  for (let i = 0; i < 4; i++) { const a = -0.3 - (i / 3) * 2.6 + rng.range(-0.3, 0.3); const d = r * rng.range(0.38, 0.62); lobes.push([x + Math.cos(a) * d * 1.25, y + Math.sin(a) * d * 0.7, r * rng.range(0.3, 0.5) * k]); }
  for (let i = 0; i < 6; i++) { const a = -0.1 - rng() * 2.95; const d = r * rng.range(0.7, 0.98); lobes.push([x + Math.cos(a) * d * 1.2, y + Math.sin(a) * d * 0.72, r * rng.range(0.1, 0.24) * k]); }
  const path = (ox, oy, q) => { ctx.beginPath(); for (const [lx, ly, lr] of lobes) { const R = lr * q; ctx.moveTo(lx + ox * lr + R, ly + oy * lr); ctx.arc(lx + ox * lr, ly + oy * lr, R, 0, 6.283); } };
  ctx.save(); ctx.globalAlpha *= (1 - erode) * (1 - erode * 0.4);
  ctx.lineWidth = lw * 0.9; ctx.strokeStyle = line; ctx.lineJoin = 'round'; ctx.globalAlpha *= 0.55; path(0, 0, 1); ctx.stroke(); ctx.globalAlpha /= 0.55;
  ctx.fillStyle = shade; path(0, 0, 1); ctx.fill();
  ctx.fillStyle = light; path(lit[0] * 0.3, lit[1] * 0.3, 0.74); ctx.fill();
  ctx.globalAlpha *= 0.55; ctx.fillStyle = '#fffaf0'; path(lit[0] * 0.5, lit[1] * 0.5, 0.36); ctx.fill();
  ctx.restore();
}
// A dust burst at ground point (x,y): puffs rolling outward. scale px. u = seconds since start
export function dustBurst(ctx, x, y, scale, u, seed, { n = 7, dur = 2.4, spread = 1, rise = 1, pal = {} } = {}) {
  if (u < 0 || u > dur) return;
  const tt = on2(u); const k = tt / dur;
  for (let i = 0; i < n; i++) {
    const side = (i / (n - 1)) * 2 - 1 + (hash1(i, seed) - 0.5) * 0.3; const dly = hash1(i, seed + 3) * 0.18; const e = tt - dly; if (e <= 0) continue;
    const out = scale * spread * side * (1 - Math.exp(-e * 2.6)) * 1.5; const up = scale * rise * (0.2 + hash1(i, seed + 7) * 0.5) * (1 - Math.exp(-e * 1.8));
    const r = scale * (0.22 + 0.5 * (1 - Math.exp(-e * 3))) * (0.6 + hash1(i, seed + 11) * 0.6);
    billow(ctx, x + out, y - up, r, seed * 13 + i, { age: e, erode: clamp((k - 0.45) / 0.55), ...pal });
  }
}

// ---- falling soil, leaves, vines -------------------------------------------------
// particles: [{t0, p:[x,y,z] world, v:[x,y,z], kind, size, seed}] ; P = projector
export function drawDebris(ctx, parts, P, t, { g = 9.8, groundY = 0 } = {}) {
  const tt = on2(t);
  for (const q of parts) {
    const e = tt - q.t0; if (e < 0) continue;
    const drag = q.kind === 'leaf' ? 0.35 : 1;
    let y = q.p[1] + q.v[1] * e - 0.5 * g * drag * e * e; if (y < groundY) continue;
    const x = q.p[0] + q.v[0] * e + (q.kind === 'leaf' ? Math.sin(e * 3 + q.seed) * 0.5 : 0), z = q.p[2] + q.v[2] * e;
    const s = P(x, y, z); if (!s) continue; const px = s.x, py = s.y, k = Math.min(s.s * q.size, q.kind === 'vine' ? 70 : 24);
    const rot = q.seed + e * (q.kind === 'leaf' ? 5 : 2.2);
    if (q.kind === 'soil') {
      ctx.fillStyle = '#4a3a30'; ctx.strokeStyle = INK; ctx.lineWidth = Math.max(1, k * 0.14);
      ctx.beginPath(); for (let i = 0; i < 5; i++) { const a = rot + (i / 5) * 6.283; const rr = k * (0.38 + 0.3 * hash1(i, q.seed | 0)); const X = px + Math.cos(a) * rr, Y = py + Math.sin(a) * rr; i ? ctx.lineTo(X, Y) : ctx.moveTo(X, Y); } ctx.closePath(); ctx.fill(); if (k > 5) ctx.stroke();
      if (k > 6) { ctx.fillStyle = '#7b6348'; ctx.beginPath(); ctx.arc(px - k * 0.1, py - k * 0.12, k * 0.2, 0, 6.283); ctx.fill(); }
    } else if (q.kind === 'grit') {
      ctx.fillStyle = '#5b4a3a'; const len = clamp((q.v[1] - g * e) * -0.05, 0.2, 1.4) * s.s; ctx.fillRect(px, py, Math.max(1.3, k * 0.4), Math.max(2, len));
    } else if (q.kind === 'leaf') {
      const fl = Math.cos(rot * 1.3); ctx.fillStyle = fl > 0 ? (q.seed % 3 < 1 ? '#8fae45' : '#6d9440') : '#4d7438';
      ctx.save(); ctx.translate(px, py); ctx.rotate(rot); ctx.scale(1, 0.35 + 0.65 * Math.abs(fl)); ctx.beginPath(); ctx.moveTo(-k * 0.6, 0); ctx.quadraticCurveTo(0, -k * 0.5, k * 0.6, 0); ctx.quadraticCurveTo(0, k * 0.5, -k * 0.6, 0); ctx.fill(); ctx.restore();
    } else { // vine: a curling strand with leaves
      ctx.save(); ctx.translate(px, py); ctx.rotate(Math.sin(rot) * 0.9); ctx.strokeStyle = '#3f5d33'; ctx.lineWidth = Math.max(1.5, k * 0.1); ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(0, -k); ctx.bezierCurveTo(k * 0.5 * Math.sin(rot * 1.7), -k * 0.4, -k * 0.5 * Math.cos(rot), k * 0.3, k * 0.2 * Math.sin(rot), k); ctx.stroke();
      ctx.fillStyle = '#7a9e42'; for (let i = 0; i < 4; i++) { const yy = -k + (i + 0.5) * k * 0.5; ctx.beginPath(); ctx.ellipse((i % 2 ? 1 : -1) * k * 0.22, yy, k * 0.2, k * 0.1, (i % 2 ? 0.6 : -0.6), 0, 6.283); ctx.fill(); }
      ctx.restore();
    }
  }
}

// ---- drifting leaves (2D, for the quiet shots) -----------------------------------
export function makeLeaves(seed, n, W, H, o = {}) {
  const r = makeRng(seed); const L = [];
  for (let i = 0; i < n; i++) { const near = Math.pow(r(), 2.2); L.push({ x: r() * W * 1.2 - W * 0.1, y0: -r() * H * (o.spanY ?? 1.3) - 30, vy: lerp(46, 120, near) * r.range(0.8, 1.2), A: r.range(30, 110), w: r.range(0.7, 1.6), ph: r() * 6.283, s: lerp(7, 30, near) * r.range(0.8, 1.2), near, hue: r(), d: r() * (o.stagger ?? 0) }); }
  return L;
}
export function drawLeaves(ctx, leaves, t, { litX = null, wind = 0 } = {}) {
  const tt = on2(t);
  for (const l of leaves) {
    const e = tt - l.d; if (e < 0) continue;
    const y = l.y0 + l.vy * e + Math.sin(e * l.w * 2 + l.ph) * 14; const x = l.x + Math.sin(e * l.w + l.ph) * l.A + wind * e * (0.5 + l.near);
    if (y < -60 || y > 1140) continue;
    const rot = Math.sin(e * l.w + l.ph) * 1.1 + l.ph; const fl = Math.cos(e * l.w * 2.3 + l.ph);
    let c = l.hue < 0.5 ? '#7fa23f' : l.hue < 0.8 ? '#a5b84a' : '#c9b04a'; if (fl < 0) c = mix(c, '#3f6238', 0.6);
    if (l.near > 0.75) c = mix(c, '#1f3a30', 0.55);
    if (litX && litX(x, y)) c = mix(c, '#fff3b0', 0.5);
    ctx.fillStyle = rgb(c);
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(1, 0.25 + 0.75 * Math.abs(fl));
    ctx.beginPath(); ctx.moveTo(-l.s, 0); ctx.quadraticCurveTo(-l.s * 0.2, -l.s * 0.62, l.s, 0); ctx.quadraticCurveTo(-l.s * 0.2, l.s * 0.62, -l.s, 0); ctx.fill(); ctx.restore();
  }
}

// ---- flame ------------------------------------------------------------------------
// cel flame from (x,y) along direction (dx,dy), length L px, width w px
export function flame(ctx, x, y, dx, dy, L, w, frame, seed = 0) {
  const n = Math.hypot(dx, dy) || 1; dx /= n; dy /= n; const nx = -dy, ny = dx;
  const layers = [['#ff9d4a', 1, 1], ['#ffd45e', 0.72, 0.68], ['#fffbe0', 0.45, 0.36]];
  for (const [col, lk, wk] of layers) {
    ctx.fillStyle = col; ctx.beginPath();
    const steps = 7; const pts = [];
    for (let i = 0; i <= steps; i++) { const u = i / steps; const ww = w * wk * (1 - u * u) * (0.8 + 0.4 * hash1(frame * 7 + i, seed)); pts.push([x + dx * L * lk * u + nx * ww, y + dy * L * lk * u + ny * ww]); }
    const tip = [x + dx * L * lk * (1.05 + 0.25 * hash1(frame, seed + 3)), y + dy * L * lk * (1.05 + 0.25 * hash1(frame, seed + 3))];
    ctx.moveTo(pts[0][0], pts[0][1]); for (const p of pts) ctx.lineTo(p[0], p[1]); ctx.lineTo(tip[0], tip[1]);
    for (let i = steps; i >= 0; i--) { const u = i / steps; const ww = w * wk * (1 - u * u) * (0.8 + 0.4 * hash1(frame * 11 + i, seed + 1)); ctx.lineTo(x + dx * L * lk * u - nx * ww, y + dy * L * lk * u - ny * ww); }
    ctx.closePath(); ctx.fill();
  }
}

// camera shake, stepped on twos: returns [dx,dy]
export function shake(t, amp, seed = 0) { const i = Math.floor(t * 12 + 1e-4); return [(hash1(i, seed) - 0.5) * 2 * amp, (hash1(i, seed + 1) - 0.5) * 2 * amp]; }
