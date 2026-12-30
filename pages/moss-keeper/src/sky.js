// The view above the forest: a golden sunrise sky, cumulus lit from below, hazy ridges,
// and a sea of treetops.
import { makeRng, clamp, lerp, mix, jitter, scaleC, fbm, vnoise, smooth } from './util.js';
import { makeCanvas, blob, touch, setFill, wash, puff, gouacheTexture, PAL, clump } from './paint.js';

function cloud(ctx, x, y, w, h, rng, { sunX = 0, warm = 1 } = {}) {
  const dir = Math.sign(sunX - x) || -1; // lit side
  const shade = mix('#c9a2b8', '#a999c6', rng() * 0.6), body = mix('#f3cdb5', '#eebfb7', rng()), light = '#fff1cf', hi = '#fffbe9';
  const n = Math.round(clamp(w / 34, 5, 16));
  const lobes = [];
  for (let i = 0; i < n; i++) { const u = (i + rng() * 0.6) / n - 0.5; const env = Math.cos(u * Math.PI) * 0.75 + 0.25; lobes.push([x + u * w, y - env * h * rng.range(0.35, 0.8), h * env * rng.range(0.42, 0.75) + 6]); }
  // flat shadowed base
  setFill(ctx, shade); blob(ctx, x, y, w * 0.56, h * 0.26, 0, rng, 9, 0.12);
  for (const [lx, ly, r] of lobes) { setFill(ctx, jitter(shade, rng, 5)); blob(ctx, lx, ly + r * 0.25, r * 1.1, r * 0.95, 0, rng, 8, 0.14); }
  for (const [lx, ly, r] of lobes) { setFill(ctx, jitter(body, rng, 5)); blob(ctx, lx + dir * r * 0.14, ly + r * 0.05, r * 0.92, r * 0.8, 0, rng, 8, 0.16); }
  for (const [lx, ly, r] of lobes) { setFill(ctx, jitter(light, rng, 4)); blob(ctx, lx + dir * r * 0.3, ly - r * 0.12, r * 0.66, r * 0.56, 0, rng, 8, 0.18); }
  for (const [lx, ly, r] of lobes) if (rng() < 0.7) { setFill(ctx, hi); blob(ctx, lx + dir * r * 0.45, ly - r * 0.25, r * 0.34, r * 0.28, 0, rng, 7, 0.2); }
  // warm underglow from the low sun
  for (let i = 0; i < n; i++) { setFill(ctx, jitter('#ffd9a0', rng, 6), 0.85 * warm); blob(ctx, x + (rng() - 0.5) * w * 0.9, y + h * 0.16, w * rng.range(0.06, 0.14), h * 0.07, 0, rng, 6, 0.25); }
}

// Returns {back, front, W, H, pad, horizonY, sun:[x,y]}
export function paintSkySea(W, H, o = {}) { const g = paintSkySeaGen(W, H, o); let r; do { r = g.next(); } while (!r.done); return r.value; }
export function* paintSkySeaGen(W, H, o = {}) {
  const { pad = 0, seed = 5, horizon = 0.66, sun = [0.27, 0.6], treetops = true, cloudAmt = 1, tall = 1 } = o;
  const CW = W + pad * 2, CH = Math.round((H + pad * 2) * tall); const rng = makeRng(seed * 131 + 7);
  const back = makeCanvas(CW, CH), front = makeCanvas(CW, CH); const b = back.getContext('2d'), f = front.getContext('2d');
  const hy = CH - (H + pad * 2) * (1 - horizon); const sx = CW * sun[0], sy = CH - (H + pad * 2) * (1 - sun[1]);
  // sky wash
  const stops = [[0, '#5f9fd0'], [0.3, '#8fc3dc'], [0.55, '#c9e3d6'], [0.75, '#f6e7b4'], [0.9, '#ffd89a'], [1, '#ffc98f']];
  const skyAt = (v) => { for (let i = 1; i < stops.length; i++) if (v <= stops[i][0]) return mix(stops[i - 1][1], stops[i][1], (v - stops[i - 1][0]) / (stops[i][0] - stops[i - 1][0])); return stops[stops.length - 1][1]; };
  wash(b, 0, 0, CW, hy + 40, (u, v) => { const g = clamp(1 - Math.hypot((u * CW - sx) / (CW * 0.45), (v * (hy + 40) - sy) / (CH * 0.45))); return mix(skyAt(clamp(v * 1.02)), '#fff3c4', g * g * 0.9); }, rng, { size: 110, alpha: 0.96, horiz: 3, jit: 3, density: 1.3 });
  // the sun
  for (let i = 0; i < 5; i++) puff(b, sx, sy, 520 - i * 90, 400 - i * 70, '#fff2c0', 0.2);
  setFill(b, '#fffdf0'); blob(b, sx, sy, 46, 46, 0, rng, 12, 0.03);
  // high thin streaks
  for (let i = 0; i < 26 * cloudAmt; i++) {
    const y = rng.range(0.05, 0.8) * hy, x = rng() * CW; const k = y / hy;
    setFill(b, jitter(mix('#f4c7bd', '#ffe6b0', k), rng, 6), 0.85);
    blob(b, x, y, rng.range(120, 420), rng.range(5, 16) * (0.5 + k), rng.gauss() * 0.03, rng, 9, 0.3);
  }
  // cumulus, far (small, low) to near (big)
  const cl = [];
  for (let i = 0; i < 16 * cloudAmt; i++) { const k = rng(); cl.push([rng() * CW, hy - 30 - Math.pow(k, 1.6) * hy * 0.78, lerp(150, 620, k) * rng.range(0.7, 1.3), k]); }
  cl.sort((a, c) => a[3] - c[3]);
  yield;
  for (const [x, y, w, k] of cl) cloud(b, x, y, w, w * rng.range(0.2, 0.3), rng, { sunX: sx, warm: 1 - k * 0.5 });
  // hazy ridges
  for (let r = 0; r < 4; r++) {
    yield;
    const base = hy - 70 + r * 26; const col = mix(mix('#9db6c9', '#6f9a8f', r / 3), '#ffe6b5', 0.5 - r * 0.1);
    b.beginPath(); b.moveTo(0, CH);
    for (let x = 0; x <= CW; x += 12) b.lineTo(x, base - fbm(x / (260 - r * 30) + r * 9, r * 3.1, seed, 4) * (95 - r * 12) - Math.exp(-Math.pow((x - CW * (0.7 - r * 0.2)) / 300, 2)) * 60);
    b.lineTo(CW, CH); b.closePath(); setFill(b, col); b.fill();
    for (let i = 0; i < 260; i++) { const x = rng() * CW; const y = base - fbm(x / (260 - r * 30) + r * 9, r * 3.1, seed, 4) * (95 - r * 12) + rng() * 70; setFill(b, jitter(mix(col, rng() < 0.4 ? '#ffe9b8' : '#5e8a80', 0.25), rng, 5), 0.8); blob(b, x, y, rng.range(10, 30), rng.range(4, 9), 0, rng, 6, 0.3); }
    for (let i = 0; i < 9; i++) puff(b, rng() * CW, base + 30, CW * 0.2, 50, '#ffeecb', 0.22);
  }
  if (treetops) {
    // treetop sea: rows of crowns, far to near
    const rows = 15; const lx = (sx - CW / 2) / CW > 0 ? 0.5 : -0.6, ly = -0.8;
    for (let r = 0; r < rows; r++) {
      yield;
      const k = r / (rows - 1); const y = lerp(hy + 4, CH + 60, Math.pow(k, 1.55)); const rad = lerp(9, 150, Math.pow(k, 1.7));
      const fog = clamp(0.82 - k * 1.05, 0, 0.85); const ctx = k > 0.72 ? f : b;
      const haze = mix('#ffe8b4', '#cfe2cc', k);
      const pal = (name) => { const p = PAL[name]; return { dark: mix(p.dark, haze, fog), mid: mix(p.mid, haze, fog), light: mix(mix(p.light, '#d9c85a', 0.12), haze, fog * 0.9), hi: mix(mix(p.hi, '#ffe58a', 0.3), haze, fog * 0.8) }; };
      const n = Math.ceil(CW / (rad * 1.05)) + 2;
      for (let i = 0; i < n; i++) {
        const x = (i + rng.range(-0.4, 0.4)) * rad * 1.05 - rad; const hill = fbm(x / 420 + r * 0.37, r * 0.9, seed + 3, 3); const tallT = rng() < 0.16;
        const yy = y + rng.gauss() * rad * 0.25 - (tallT ? rad * rng.range(0.5, 1.3) : 0) - (hill - 0.5) * rad * 1.6;
        const pn = hill < 0.42 ? (rng() < 0.6 ? 'leafBlue' : 'conifer') : rng.pick(['leaf', 'leafWarm', 'leafWarm', 'leafBlue', 'conifer']);
        clump(ctx, x, yy, rad * rng.range(0.7, 1.4) * (tallT ? 1.2 : 1), pal(pn), rng, { lx, ly, leaf: clamp(rad * 0.07, 1.5, 12), flat: rng.range(0.6, 0.85), detail: 0.9 });
      }
      if (k < 0.9) for (let i = 0; i < 9; i++) puff(ctx, rng() * CW, y + rad * 0.9, CW * rng.range(0.1, 0.25), rad * rng.range(0.6, 1.2), haze, 0.3 * (1 - k));
    }
  }
  gouacheTexture(b, CW, CH, 0.1); gouacheTexture(f, CW, CH, 0.1);
  return { back, front, W: CW, H: CH, pad, horizonY: hy, sun: [sx, sy] };
}
