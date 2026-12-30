// The forest as a fixed place: every shot paints the same trees from its own camera,
// so the geography stays consistent from cut to cut.
import * as THREE from 'three';
import { makeRng, clamp, lerp, vnoise, fbm, mix, jitter, scaleC, smooth, sstep } from './util.js';
import { makeCanvas, blob, touch, setFill, wash, puff, gouacheTexture, PAL, tree, grassTuft, fern, flowers, rock, clump } from './paint.js';

export const SUN_DIR = new THREE.Vector3(-0.55, 0.62, 0.56).normalize();

function buildWorld() {
  const rng = makeRng(20261230);
  const trees = [];
  const add = (x, z, o = {}) => trees.push({ x, z, h: 40, d: 2.4, lean: 0, kind: 'broad', pal: 'leaf', seed: rng.int(1, 1e6), ...o });
  // the old ring around the clearing
  const ring = [
    [-19, -9, 46, 3.4, 0.05, 'leafWarm'], [-13, -21, 42, 2.8, -0.03, 'leaf'], [-2, -27, 48, 3.6, 0.02, 'leafBlue'], [11, -23, 40, 2.6, 0.05, 'leaf'],
    [20, -12, 45, 3.2, -0.05, 'leafWarm'], [25, 3, 41, 2.7, -0.07, 'leaf'], [-25, 5, 44, 3.0, 0.07, 'leafBlue'], [-23, 19, 43, 3.1, 0.05, 'leaf'],
    [22, 20, 46, 3.3, -0.04, 'leafWarm'], [-33, -17, 47, 3.0, 0.03, 'leaf'], [32, -24, 44, 2.9, -0.02, 'leafBlue'], [6, -37, 50, 3.4, 0, 'leaf'], [-16, -38, 45, 2.9, 0.02, 'leafWarm'],
  ];
  for (const [x, z, h, d, lean, pal] of ring) add(x, z, { h, d, lean, pal, crownStart: 0.5, spread: 0.26, full: 1.2 });
  // deep forest
  for (let i = 0; i < 260; i++) {
    const a = rng() * 6.283, r = 34 + Math.pow(rng(), 0.7) * 170; const x = Math.cos(a) * r, z = Math.sin(a) * r;
    if (z > 22 && Math.abs(x) < 16 + (z - 22) * 0.18) continue; // keep the view corridor open
    const con = rng() < 0.42;
    add(x, z, con ? { kind: 'conifer', pal: 'conifer', h: rng.range(34, 54), d: rng.range(1.3, 2.4), lean: rng.gauss() * 0.02, crownStart: rng.range(0.25, 0.45) }
      : { h: rng.range(30, 50), d: rng.range(1.5, 3.0), lean: rng.gauss() * 0.05, pal: rng.pick(['leaf', 'leafWarm', 'leafBlue']), crownStart: rng.range(0.42, 0.6), spread: rng.range(0.2, 0.3) });
  }
  // understory: saplings and small trees at every height
  for (let i = 0; i < 170; i++) {
    const a = rng() * 6.283, r = 19 + Math.pow(rng(), 0.8) * 120; const x = Math.cos(a) * r, z = Math.sin(a) * r;
    if (z > 18 && Math.abs(x) < 14 + (z - 18) * 0.2) continue;
    add(x, z, { h: rng.range(6, 20), d: rng.range(0.3, 0.8), lean: rng.gauss() * 0.12, pal: rng.pick(['leaf', 'leafWarm', 'leafWarm', 'leafBlue']), crownStart: rng.range(0.3, 0.55), spread: rng.range(0.3, 0.45), clump: 1.7, full: 0.6 });
  }
  // framing trees near the main camera
  add(-15.5, 37, { h: 46, d: 3.6, lean: 0.03, pal: 'leafBlue', crownStart: 0.42, spread: 0.3, full: 1.3 });
  add(5.5, 33, { h: 44, d: 3.0, lean: -0.04, pal: 'leaf', crownStart: 0.45, spread: 0.28 });
  add(30, 36, { h: 40, d: 2.6, lean: -0.03, pal: 'leafWarm', crownStart: 0.5 });
  add(-30, 33, { h: 42, d: 2.4, lean: 0.04, kind: 'conifer', pal: 'conifer', crownStart: 0.3 });
  const props = [];
  for (let i = 0; i < 2600; i++) {
    const a = rng() * 6.283, r = 5 + Math.pow(rng(), 0.75) * 85; const x = Math.cos(a) * r, z = Math.sin(a) * r;
    const k = rng();
    props.push({ x, z, kind: k < 0.36 ? 'grass' : k < 0.6 ? 'fern' : k < 0.9 ? 'flowers' : k < 0.925 ? 'rock' : 'bush', size: rng.range(0.5, 1.1), seed: rng.int(1, 1e6) });
  }
  return { trees, props };
}
export const WORLD = buildWorld();

// how open the canopy is above a ground point (1 in the clearing): drives ground brightness
export function openness(x, z) { const r = Math.hypot(x * 0.95, z); return 1 - smooth(clamp((r - 9) / 14)); }
// where direct sun lands on the ground once it clears the trees: a slanted shaft from the gap
export function sunPatch(x, z) {
  const u = x * 0.8 + z * 0.6, v = -x * 0.6 + z * 0.8; // rotated frame along the light
  const core = Math.exp(-((u - 3) * (u - 3)) / 160 - ((v - 4) * (v - 4)) / 60);
  const dapple = fbm(x * 0.16 + 30, z * 0.16, 77, 3);
  return clamp(core * 1.5 + (dapple - 0.62) * 2.2 * (0.25 + 0.5 * core), 0, 1);
}

export function makeCamera(spec, W, H) {
  const cam = new THREE.PerspectiveCamera(spec.fov, W / H, 1, 600);
  cam.position.set(...spec.pos); cam.up.set(spec.roll ? Math.sin(spec.roll) : 0, spec.roll ? Math.cos(spec.roll) : 1, 0); cam.lookAt(...spec.look); cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  return cam;
}
export function projector(cam, W, H, ox = 0, oy = 0) {
  const v = new THREE.Vector3(); const f = (H / 2) / Math.tan((cam.fov * Math.PI) / 360);
  return (x, y, z) => {
    v.set(x, y, z).applyMatrix4(cam.matrixWorldInverse); const depth = -v.z;
    if (depth < 0.5) return null;
    return { x: W / 2 + (v.x / depth) * f + ox, y: H / 2 - (v.y / depth) * f + oy, s: f / depth, depth };
  };
}

// Paints the forest for one camera. Returns {back, front, sun, W, H}: `back` is everything
// behind the giant, `front` everything nearer, `sun` the direct sunlight to fade in on top of back.
export function paintForest(spec, W, H, o = {}) { const g = paintForestGen(spec, W, H, o); let r; do { r = g.next(); } while (!r.done); return r.value; }
export function* paintForestGen(spec, W, H, o = {}) {
  const { pad = 0, splitDepth = null, robot = true, shadow = 1, imprint = 0, fogLen = 130, openSky = 0, seed = 1, detail = 1, skyTop = '#a9c9cf', skyGlow = '#fff0b8', sunScreen = [0.2, 0.12] } = o;
  const CW = W + pad * 2, CH = H + pad * 2;
  const cam = makeCamera(spec, W, H); const P = projector(cam, W, H, pad, pad);
  const rng = makeRng(seed * 7919 + 13);
  const back = makeCanvas(CW, CH), front = makeCanvas(CW, CH), sun = makeCanvas(CW, CH);
  const b = back.getContext('2d'), f = front.getContext('2d'), sx = sun.getContext('2d');
  const origin = P(0, 0, 0); const split = splitDepth ?? (origin ? origin.depth - 2.5 : 1e9);
  const horizon = P(cam.position.x + (spec.look[0] - spec.pos[0]) * 1e4, 0, cam.position.z + (spec.look[2] - spec.pos[2]) * 1e4);
  const hy = horizon ? horizon.y : CH * 0.6;
  // light direction on screen (toward the light)
  const lv = SUN_DIR.clone().transformDirection(cam.matrixWorldInverse); const ll = Math.hypot(lv.x, lv.y) || 1; const lx = lv.x / ll, ly = -lv.y / ll;
  const sunPx = [CW * sunScreen[0], CH * sunScreen[1]];
  const hazeAt = (x, y) => { const k = clamp(1 - Math.hypot((x - sunPx[0]) / CW, (y - sunPx[1]) / CH) * 1.5); return mix(PAL.haze, PAL.hazeWarm, k * k); };
  const fogOf = (depth) => clamp(1 - Math.exp(-Math.max(0, depth - 58) / fogLen), 0, 0.9);

  const Q3 = (x, y, z) => { const q = P(x, y, z); return q && q.x > -CW * 2 && q.x < CW * 3 && q.y > -CH * 3 && q.y < CH * 4 ? q : null; };
  const cr = new THREE.Vector3(1, 0, 0).transformDirection(cam.matrixWorld); const camRight = [cr.x, 0, cr.z];
  // 1. the glowing air between the far trunks
  wash(b, 0, 0, CW, CH, (u, v) => {
    const x = u * CW, y = v * CH; const g = clamp(1 - Math.hypot((x - sunPx[0]) / CW * 1.1, (y - sunPx[1]) / CH * 1.4));
    return mix(mix(skyTop, openSky ? '#dff0e2' : PAL.haze, clamp(v * 1.4)), skyGlow, g * g * 1.1);
  }, rng, { size: 120, alpha: 0.95, jit: 4 });
  if (openSky) for (let i = 0; i < 9; i++) { const x = rng() * CW, y = rng() * CH * 0.7, w = rng.range(120, 380); for (const [c, k] of [['#e9c9c4', 1], ['#fff3d6', 0.8], ['#fffcee', 0.5]]) for (let q = 0; q < 6; q++) { setFill(b, c); blob(b, x + (rng() - 0.5) * w * k, y + (rng() - 0.5) * w * 0.16 - (1 - k) * 12, w * 0.24 * k, w * 0.1 * k, 0, rng, 8, 0.2); } }

  yield;
  // 2. ground, far to near
  const G = PAL.ground;
  const rows = 70;
  for (let i = 0; i < rows; i++) {
    yield;
    const t = i / (rows - 1); const dist = lerp(210, 2.5, Math.pow(t, 0.42));
    // sample across the view at this distance
    const fwd = new THREE.Vector3(spec.look[0] - spec.pos[0], 0, spec.look[2] - spec.pos[2]).normalize(); const right = new THREE.Vector3(-fwd.z, 0, fwd.x);
    const halfW = dist * Math.tan((cam.fov * Math.PI) / 360) * (CW / CH) * 1.25 + 4;
    const cx = cam.position.x + fwd.x * dist, cz = cam.position.z + fwd.z * dist;
    const p0 = P(cx, 0, cz); if (!p0 || p0.y > CH + 60) continue;
    const n = Math.ceil(clamp(26 + 60 * t, 20, 90) * detail);
    for (let k = 0; k < n; k++) {
      const u = (k + rng()) / n * 2 - 1; const wx = cx + right.x * halfW * u, wz = cz + right.z * halfW * u + rng.gauss() * dist * 0.03;
      const p = P(wx, 0, wz); if (!p) continue;
      const op = openness(wx, wz); const nz = fbm(wx * 0.11, wz * 0.11, 5, 3);
      let c = mix(G.dark, G.mid, clamp(op * 0.9 + nz * 0.7 - 0.2));
      if (nz > 0.6) c = mix(c, G.light, (nz - 0.6) * 1.6 * (0.4 + op * 0.6));
      if (vnoise(wx * 0.5, wz * 0.5, 3) > 0.8) c = mix(c, G.soil, 0.5);
      const mot = vnoise(wx * 0.9, wz * 0.9, 41); c = mot > 0.62 ? mix(c, G.light, 0.22) : mot < 0.3 ? mix(c, G.dark, 0.3) : c;
      const shd = shadow * clamp(1.25 - Math.hypot((wx - 1.6) / 7.5, (wz + 1.8) / 6.5) * 1.1);
      if (shd > 0.2) c = mix(c, '#1d3a34', clamp(shd) * 0.62);
      if (imprint) { const im = clamp(1.3 - Math.hypot((wx - 0.3) / 4.6, (wz + 0.2) / 5.0) * 1.15) * (0.6 + 0.6 * vnoise(wx * 0.9, wz * 0.9, 8)); if (im > 0.35) c = mix(c, im > 0.7 ? '#4b3d2f' : '#6a5740', clamp(im * 1.2)); }
      c = mix(c, hazeAt(p.x, p.y), fogOf(p.depth));
      setFill(b, jitter(c, rng, 6), 0.96);
      const sz = clamp(p.s * 2.6, 6, 150);
      blob(b, p.x, p.y, sz * rng.range(1.2, 2.4), sz * rng.range(0.22, 0.42), rng.gauss() * 0.06, rng, 7, 0.3);
      if (p.s > 5 && rng() < 0.9) {
        const gh = clamp(p.s * rng.range(0.25, 0.6), 3, 60);
        for (let q = 0; q < 3; q++) {
          setFill(b, jitter(mix(mix(c, q === 0 ? G.dark : G.light, 0.35), hazeAt(p.x, p.y), fogOf(p.depth) * 0.5), rng, 8), 0.95);
          touch(b, p.x + rng.gauss() * sz, p.y + rng.gauss() * sz * 0.2, gh, Math.max(1.2, gh * 0.16), -Math.PI / 2 + rng.gauss() * 0.3);
        }
      }
      // the sun layer: warm light on the same spot
      const sp = sunPatch(wx, wz) * (1 - clamp(shd * 1.4));
      if (sp > 0.25) {
        setFill(sx, jitter(mix(mix(G.light, G.hi, clamp(sp * 1.2 - 0.3)), hazeAt(p.x, p.y), fogOf(p.depth) * 0.7), rng, 7), clamp(sp * 1.3));
        blob(sx, p.x, p.y, sz * rng.range(1.0, 2.0), sz * rng.range(0.18, 0.34), rng.gauss() * 0.06, rng, 7, 0.34);
      }
    }
  }

  // 3. everything standing on the ground, far to near
  const items = [];
  for (const T of WORLD.trees) { let p = P(T.x, 0, T.z); if (!p || p.depth <= 3) { const q = P(T.x, T.h * 0.6, T.z); p = q && q.depth > 2 ? { ...q, s: q.s, depth: Math.hypot(T.x - cam.position.x, T.z - cam.position.z) + 3 } : null; } if (p) items.push({ p, T, tree: true }); }
  for (const O of WORLD.props) { const p = P(O.x, 0, O.z); if (p && p.depth > 2 && p.s > 2.2 && !(p.s > 55 && (O.kind === 'bush' || O.kind === 'rock'))) items.push({ p, O }); }
  items.sort((a, c) => c.p.depth - a.p.depth);
  const mistDepths = [150, 110, 80, 58, 42, 30];
  let mi = 0;
  let cnt = 0;
  for (const it of items) {
    if (it.tree || (cnt++ & 7) === 0) yield;
    const p = it.p; const ctx = p.depth > split ? b : f;
    while (mi < mistDepths.length && p.depth < mistDepths[mi]) {
      // a band of ground mist at this depth
      const md = mistDepths[mi++]; const fwd = new THREE.Vector3(spec.look[0] - spec.pos[0], 0, spec.look[2] - spec.pos[2]).normalize();
      const mp = P(cam.position.x + fwd.x * md, 0, cam.position.z + fwd.z * md); if (!mp) continue;
      const tgt = md > split ? b : f; const hh = clamp(mp.s * 9, 20, 260);
      for (let k = 0; k < 16; k++) { const x = rng() * CW; puff(tgt, x, mp.y - hh * rng.range(0.1, 0.5), CW * rng.range(0.12, 0.3), hh * rng.range(0.5, 1.1), hazeAt(x, mp.y), 0.05 + 0.09 * (md / 150)); }
    }
    if (p.x < -CW * 0.6 || p.x > CW * 1.6) continue;
    const fog = fogOf(p.depth); const haze = hazeAt(p.x, p.y - 200);
    if (it.tree) {
      const T = it.T; const wpx = T.d * p.s;
      // very near trees: cooler, darker (they frame the shot in shade)
      const near = p.depth < split - 6;
      tree(ctx, T, Q3, { fog: near ? 0 : fog, haze, lx, ly, detail: detail * clamp(wpx / 26, 0.35, 1), shade: near ? clamp((split - p.depth) / 25, 0.35, 1) : 0, right: camRight });
    } else {
      const O = it.O; const r2 = makeRng(O.seed); const s = p.s * O.size;
      const pal = { dark: mix(G.dark, haze, fog), mid: mix(G.mid, haze, fog), light: mix(G.light, haze, fog), hi: mix(G.hi, haze, fog) };
      const op = openness(O.x, O.z);
      if (O.kind === 'grass') grassTuft(ctx, p.x, p.y, s * 1.1, pal, r2, { n: s > 14 ? 13 : 7, lx });
      else if (O.kind === 'fern') { if (s > 7) fern(ctx, p.x, p.y, s * 1.3, pal, r2, lx); else grassTuft(ctx, p.x, p.y, s, pal, r2, { n: 6, lx }); }
      else if (O.kind === 'flowers') { grassTuft(ctx, p.x, p.y, s * 0.6, pal, r2, { n: 6, lx }); if (s > 5 && s < 34 && op > 0.15) flowers(ctx, p.x, p.y - s * 0.3, s * 0.9, clamp(s * 0.13, 1.5, 9), r2); }
      else if (O.kind === 'rock') rock(ctx, p.x, p.y, s * 2.0, s * 1.2, r2, { lx, fog, haze });
      else clump(ctx, p.x, p.y - s * 0.7, s * 1.1, { dark: mix(PAL.leaf.dark, haze, fog), mid: mix(PAL.leaf.mid, haze, fog), light: mix(PAL.leaf.light, haze, fog), hi: mix(PAL.leaf.hi, haze, fog) }, r2, { lx, ly, leaf: clamp(s * 0.16, 1.6, 12), flat: 0.8 });
    }
  }
  if (o.extra) o.extra({ b, f, sx, P, rng });
  if (o.flatten) { b.drawImage(sun, 0, 0); }
  yield;
  gouacheTexture(b, CW, CH, 0.1); gouacheTexture(f, CW, CH, 0.1); gouacheTexture(sx, CW, CH, 0.08);
  return { back, front, sun: o.flatten ? null : sun, W: CW, H: CH, pad, cam, P, lx, ly, hy, sunPx };
}
