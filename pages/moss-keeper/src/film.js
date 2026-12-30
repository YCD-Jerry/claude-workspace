// The camera stand: paints each shot's background, films the cel giant against it,
// lays the effects animation over the top, and grades the result.
import * as THREE from 'three';
import { W, H, FPS, CUES } from './timeline.js';
import { CelRenderer, celGlobals } from './cel.js';
import { buildRobot, POSES } from './robot.js';
import { robotState, FLY } from './anim.js';
import { paintForestGen, makeCamera, projector, SUN_DIR } from './world.js';
import { paintSkySeaGen } from './sky.js';
import { makeCanvas, puff, rock, blob, setFill } from './paint.js';
import * as FX from './fx.js';
import { clamp, lerp, smooth, sstep, easeInOut, easeOut, easeIn, hash1, makeRng, rgb, mix } from './util.js';

const PAD = 110;
const RISE_U = (u) => CUES.riseStart + u * (CUES.riseEnd - CUES.riseStart);
const T_KNEE = RISE_U(0.2), T_FOOT1 = RISE_U(0.45), T_FOOT2 = RISE_U(0.85);

// ---- painted sets ---------------------------------------------------------------
// Several cuts share one painting (as a studio reuses a background), which also keeps
// memory and painting time down.
const WIDE = { pos: [-6, 2.4, 58], look: [1, 8.6, 0], fov: 27 };
export const BGS = {
  wide: { cam: WIDE, paint: {} },
  soft: { cam: { pos: [2, 6, 46], look: [-6, 13, -40], fov: 20 }, paint: { detail: 0.7, shadow: 0, splitDepth: 0 }, blur: 4 },
  tremble: { cam: { pos: [-13, 1.0, 22], look: [-3.2, 2.2, 2.5], fov: 25 }, paint: {} },
  birds: { sky: { seed: 5, horizon: 0.6, sun: [0.3, 0.55] } },
  foot: { cam: { pos: [-9.5, 0.9, 12], look: [-2.2, 2.0, 1.8], fov: 32 }, paint: { shadow: 0.4, flatten: 1 } },
  hero: { cam: { pos: [6, 1.1, 31], look: [0.2, 9.8, 1.2], fov: 40 }, paint: { flatten: 1 } },
  up: { cam: { pos: [5.5, 2.5, -17], look: [0.6, 15.5, 2.5], fov: 40 }, paint: { sunScreen: [0.46, 0.1], skyGlow: '#fff6cf', skyTop: '#a8d4e2', shadow: 0, openSky: 1, flatten: 1 } },
  zenith: { cam: { pos: [3, 1.2, 9], look: [0.5, 60, -4], fov: 58 }, paint: { sunScreen: [0.5, 0.45], skyGlow: '#fff6cf', skyTop: '#9fd0e4', shadow: 0, openSky: 1, flatten: 1 } },
  sky: { sky: { seed: 9, horizon: 0.74, sun: [0.24, 0.66], tall: 1.7 } },
  after: { cam: WIDE, paint: { shadow: 0, imprint: 1, flatten: 1, hero: 1 } },
};
// ---- the cut list ------------------------------------------------------------
const RAYS = { sx: -500, sy: -900, angle: 0.92, spread: 0.2 };
export const SEQ = [
  { id: 'wide_dawn', t0: 0, t1: 8, bg: 'wide', move: (u) => ({ z: lerp(1.0, 1.07, smooth(u)), y: lerp(70, 0, easeInOut(u, 2)), x: 0 }), rays: RAYS, mist: 1 },
  { id: 'shoulder_bird', t0: 8, t1: 15, bg: 'soft', off: [60, 0, 1], cam: { pos: [10.5, 10.2, 17], look: [3.75, 10.95, 2.0], fov: 11.5 }, move: (u) => ({ z: lerp(1.0, 1.04, u), x: lerp(-14, 0, u), y: 0 }), mist: 0.3 },
  { id: 'face_sun', t0: 15, t1: 21.5, bg: 'soft', off: [-70, 60, -1], cam: { pos: [-3.2, 2.0, 14.5], look: [0.1, 10.0, 3.3], fov: 17 }, move: (u) => ({ z: lerp(1.0, 1.05, u), x: 0, y: lerp(10, -6, u) }), rays: { sx: -700, sy: -500, angle: 0.5, spread: 0.16, n: 6 }, motes: 1 },
  { id: 'chest_light', t0: 21.5, t1: 26.5, bg: 'soft', off: [90, -70, 1], cam: { pos: [4.6, 3.6, 15.5], look: [1.0, 7.8, 3.0], fov: 15 }, move: (u) => ({ z: lerp(1.0, 1.06, smooth(u)), x: 0, y: 0 }), motes: 0.7 },
  { id: 'eyes_open', t0: 26.5, t1: 30, bg: 'soft', off: [-20, 90, -1], cam: { pos: [1.6, 1.4, 13], look: [0.15, 9.9, 3.5], fov: 12.5 }, move: (u) => ({ z: lerp(1.03, 1.0, u), x: 0, y: 0 }), motes: 0.7 },
  { id: 'tremble', t0: 30, t1: 34, bg: 'tremble', move: () => ({ z: 1.02, x: 0, y: 0 }), rays: { sx: -600, sy: -700, angle: 0.75, spread: 0.2, n: 6 }, mist: 0.5 },
  { id: 'birds_burst', t0: 34, t1: 38, bg: 'birds', kind: 'sky', move: (u) => ({ z: 1.0, x: 0, y: lerp(-30, 30, smooth(u)) }) },
  { id: 'rise_a', t0: 38, t1: 42.9, bg: 'wide', move: (u) => ({ z: lerp(1.1, 1.14, u), x: 0, y: lerp(40, 70, smooth(u)) }), rays: RAYS, mist: 0.8 },
  { id: 'rise_foot', t0: 42.9, t1: 45.3, bg: 'foot', move: () => ({ z: 1.02, x: 0, y: 0 }), mist: 0.3 },
  { id: 'rise_c', t0: 45.3, t1: 51, bg: 'hero', move: (u) => ({ z: lerp(1.0, 1.05, smooth(u)), x: 0, y: lerp(-30, 30, smooth(u)) }), rays: { sx: -300, sy: -900, angle: 1.0, spread: 0.24 }, mist: 0.5 },
  { id: 'look_up', t0: 51, t1: 57, bg: 'up', move: (u) => ({ z: lerp(1.0, 1.06, smooth(u)), x: 0, y: lerp(24, -10, smooth(u)) }), rays: { sx: 880, sy: -260, angle: 1.45, spread: 1.0, n: 11, behind: 1 }, rim: 1 },
  { id: 'ignite_a', t0: 57, t1: 59.3, bg: 'soft', off: [0, 0, -1], cam: { pos: [-9, 8.5, -14], look: [0.4, 10.8, -1.4], fov: 26 }, move: (u) => ({ z: lerp(1.0, 1.05, u), x: 0, y: 0 }), rim: 1 },
  { id: 'ignite_ring', t0: 59.3, t1: 61, bg: 'wide', move: () => ({ z: 1.0, x: 0, y: 30 }), rays: RAYS, mist: 0.7 },
  { id: 'launch', t0: 61, t1: 63, bg: 'wide', move: (u) => ({ z: 1.0, x: 0, y: lerp(60, 100, easeOut(u)) }), rays: RAYS },
  { id: 'launch_up', t0: 63, t1: 65, bg: 'zenith', move: (u) => ({ z: lerp(1.0, 1.08, u), x: 0, y: 0 }), rays: { sx: 960, sy: 380, angle: 1.57, spread: 5.5, n: 16, alpha: 0.22, len: 1300 } },
  { id: 'sky', t0: 65, t1: 73, bg: 'sky', kind: 'sky', move: (u) => ({ z: 1.0, x: 0, y: 0 }) },
  { id: 'leaves', t0: 73, t1: 82, bg: 'after', move: (u) => ({ z: lerp(1.06, 1.0, smooth(u)), y: lerp(-10, 40, smooth(u)), x: 0 }), rays: { ...RAYS, spread: 0.24, alpha: 0.36 }, mist: 0.5, noRobot: true },
];
for (const c of SEQ) if (!c.cam) c.cam = BGS[c.bg].cam;
export const BG_ORDER = [...new Set(SEQ.map((c) => c.bg))];
export function cutAt(t) { for (const s of SEQ) if (t >= s.t0 && t < s.t1) return s; return SEQ[SEQ.length - 1]; }
const HERO_ROCK = [-4.5, 0, 36];

export class Film {
  constructor({ celScale = 1, samples = 4 } = {}) {
    this.canvas = makeCanvas(W, H); this.ctx = this.canvas.getContext('2d');
    this.cel = new CelRenderer(W, H, { scale: celScale, samples });
    this.scene = new THREE.Scene();
    this.robot = buildRobot(7); this.scene.add(this.robot.root);
    this.bg = {}; this.cams = {}; this.painting = null; this.lastCelKey = '';
    this.flyCam = new THREE.PerspectiveCamera(20, W / H, 1, 5000); this.flyCam.position.set(0, 0, 0); this.flyCam.lookAt(0, 0, -1); this.flyCam.updateMatrixWorld(true);
    this.tracks = this.buildTracks();
    this.debris = this.buildDebris();
    this.flocks = [FX.makeFlock(1, 46, { w: 150, spread: 0.8 }), FX.makeFlock(2, 38, { w: 120, lean: 0.35, stagger: 1.0 }), FX.makeFlock(3, 30, { w: 90, lean: -0.4, stagger: 1.2, size: 0.7 }), FX.makeFlock(4, 26, { w: 200, lean: 0.1, stagger: 1.6, size: 0.5, speed: 0.7 })];
    this.leavesA = FX.makeLeaves(11, 70, W, H, { stagger: 3 });
    this.leavesB = FX.makeLeaves(12, 46, W, H, { spanY: 0.9 });
    this.leavesWind = FX.makeLeaves(13, 60, W, H, { spanY: 1.0 });
  }
  // world positions of the places soil falls from, sampled through the performance
  buildTracks() {
    const R = this.robot; const names = ['shoulderL', 'shoulderR', 'head', 'chest', 'elbowL', 'elbowR', 'wristL', 'wristR', 'kneeL', 'kneeR', 'pelvis', 'footR'];
    const t0 = CUES.trembleStart, t1 = CUES.riseEnd + 1, dt = 1 / 8; const n = Math.ceil((t1 - t0) / dt) + 1; const tr = { t0, dt, n, names, data: {} };
    for (const nm of names) tr.data[nm] = new Float32Array(n * 3);
    const v = new THREE.Vector3();
    for (let i = 0; i < n; i++) { R.setPose(robotState(t0 + i * dt).P); R.root.updateMatrixWorld(true); for (const nm of names) { R.j[nm].getWorldPosition(v); tr.data[nm].set([v.x, v.y, v.z], i * 3); } }
    tr.at = (nm, t) => { const f = clamp((t - t0) / dt, 0, n - 1.001); const i = Math.floor(f), u = f - i; const d = tr.data[nm]; return [lerp(d[i * 3], d[i * 3 + 3], u), lerp(d[i * 3 + 1], d[i * 3 + 4], u), lerp(d[i * 3 + 2], d[i * 3 + 5], u)]; };
    return tr;
  }
  buildDebris() {
    const r = makeRng(99); const tr = this.tracks; const parts = [];
    const weights = { shoulderL: 1.6, shoulderR: 1.5, head: 0.8, chest: 1.2, elbowL: 0.9, elbowR: 0.9, wristL: 0.7, wristR: 0.9, kneeL: 0.6, kneeR: 1.3, pelvis: 1.0, footR: 1.0 };
    const emit = (t, nm, k = 1) => {
      const p = tr.at(nm, t), p2 = tr.at(nm, t + 0.125); const vel = [(p2[0] - p[0]) * 8, (p2[1] - p[1]) * 8, (p2[2] - p[2]) * 8];
      const q = r(); const kind = q < 0.34 ? 'soil' : q < 0.68 ? 'grit' : q < 0.92 ? 'leaf' : 'vine';
      const spread = nm.startsWith('shoulder') ? 1.9 : nm === 'chest' ? 2.2 : 1.1;
      parts.push({ t0: t, p: [p[0] + r.gauss() * spread, p[1] + r.range(-0.6, 1.0), p[2] + r.gauss() * spread], v: [vel[0] * 0.4 + r.gauss() * 1.2, vel[1] * 0.3 + r.range(-0.5, 1.5) * k, vel[2] * 0.4 + r.gauss() * 1.2], kind, size: kind === 'soil' ? r.range(0.18, 0.55) : kind === 'grit' ? r.range(0.06, 0.14) : kind === 'leaf' ? r.range(0.22, 0.42) : r.range(0.8, 1.7), seed: r() * 100 });
    };
    // a trickle during the tremble, a cascade through the rise
    for (let t = CUES.trembleStart; t < CUES.riseEnd + 0.8; t += 1 / 24) {
      const rise = clamp((t - CUES.riseStart) / (CUES.riseEnd - CUES.riseStart));
      const inRise = t >= CUES.riseStart; const rate = inRise ? lerp(5.5, 0.6, Math.pow(rise, 1.4)) * (rise > 0.12 ? 1 : 0.5) : 0.5 * sstep(CUES.trembleStart, CUES.trembleStart + 2, t);
      const n = Math.floor(rate + r());
      for (let i = 0; i < n; i++) { let nm; let tries = 0; do { nm = tr.names[r.int(0, tr.names.length - 1)]; } while (r() * 1.6 > weights[nm] && tries++ < 6); emit(t, nm, inRise ? 1 : 0.2); }
    }
    for (const [tt, nm, n] of [[T_KNEE, 'kneeR', 40], [T_KNEE + 0.5, 'footR', 30], [RISE_U(0.38), 'footR', 26], [RISE_U(0.3), 'wristR', 24]]) for (let i = 0; i < n; i++) emit(tt + r() * 0.5, nm, 1.6);
    return parts;
  }
  // Painting is a generator so it can be done in slices between frames.
  *paintGen(key) {
    const B = BGS[key]; let L;
    if (B.sky) L = yield* paintSkySeaGen(W, H, { pad: PAD, ...B.sky });
    else {
      const extra = B.paint.hero ? ({ f, P }) => { const p = P(...HERO_ROCK); rock(f, p.x, p.y + 6, p.s * 2.6, p.s * 1.5, makeRng(77), { lx: -0.6 }); } : null;
      L = yield* paintForestGen(B.cam, W, H, { pad: PAD, seed: 3, extra, ...B.paint });
      if (B.blur) { softBlur(L.back, B.blur); softBlur(L.sun, B.blur); }
    }
    this.bg[key] = L; return L;
  }
  ready(t) { return !!this.bg[cutAt(t).bg]; }
  // Advance background painting by about `ms` milliseconds; `first` = the set needed soonest.
  paintSome(ms, first) {
    const t0 = performance.now();
    while (performance.now() - t0 < ms) {
      if (!this.painting) {
        const order = first ? [first, ...BG_ORDER] : BG_ORDER; const key = order.find((k) => !this.bg[k]);
        if (!key) return true;
        this.painting = { key, gen: this.paintGen(key) };
      }
      if (this.painting.gen.next().done) this.painting = null;
    }
    return BG_ORDER.every((k) => this.bg[k]);
  }
  paintProgress() { return BG_ORDER.filter((k) => this.bg[k]).length / BG_ORDER.length; }
  background(cut) {
    while (!this.bg[cut.bg]) this.paintSome(50, cut.bg);
    if (!this.cams[cut.id]) { if (!cut.cam) { this.cams[cut.id] = { cam: this.flyCam, P0: null }; return this.bg[cut.bg]; } const cam = makeCamera(cut.cam, W, H); this.cams[cut.id] = { cam, P0: projector(cam, W, H, 0, 0) }; }
    return this.bg[cut.bg];
  }
  jointScreen(name, P, off) { const v = new THREE.Vector3(); this.robot.j[name].getWorldPosition(v); if (off) v.add(off); return P(v.x, v.y, v.z); }

  renderAt(t) {
    const ctx = this.ctx; const cut = cutAt(t); const tl = t - cut.t0; const u = clamp(tl / (cut.t1 - cut.t0)); const frame = Math.floor(t * FPS + 1e-4);
    const L = this.background(cut);
    const st = robotState(t); const R = this.robot;
    const mv = { ...cut.move(u) };
    // --- shake ---
    let shk = 0;
    if (t >= CUES.trembleStart && t < CUES.riseStart) shk = 3 + 5 * sstep(CUES.trembleStart, CUES.trembleStart + 2.5, t);
    if (cut.id === 'birds_burst') shk = 4 * (1 - u);
    if (cut.id.startsWith('rise')) shk = 2 + 16 * Math.exp(-Math.max(0, t - T_FOOT1) * 3) * (t >= T_FOOT1 ? 1 : 0) + 12 * Math.exp(-Math.max(0, t - T_FOOT2) * 3) * (t >= T_FOOT2 ? 1 : 0) + 5 * Math.exp(-Math.abs(t - T_KNEE) * 2);
    if (cut.id === 'rise_foot') shk *= 1.6;
    if (cut.id === 'ignite_a') shk = 2 + 6 * u;
    if (cut.id === 'ignite_ring') shk = 5 + 14 * Math.exp(-Math.max(0, t - CUES.windRing) * 2.5);
    if (cut.id === 'launch') shk = t < CUES.launch ? 7 : 30 * Math.exp(-(t - CUES.launch) * 1.6) + 4;
    if (cut.id === 'launch_up') shk = 9 * (1 - u);
    if (shk) { const s = FX.shake(t, shk, 5); mv.x += s[0]; mv.y += s[1]; }

    // --- cel pass (only redrawn when the drawing changes) ---
    let robotVisible = !cut.noRobot && cut.id !== 'birds_burst';
    const CC = this.cams[cut.id]; let celCam = CC.cam; let rootY = 0; let flyInfo = null; let lineScale = 1;
    const tau = t - CUES.launch;
    if (cut.id === 'launch' && tau > 0) { rootY = 7 * tau + 0.5 * 190 * tau * tau; if (rootY > 80) robotVisible = false; }
    if (cut.id === 'launch_up') { rootY = 46 + 150 * Math.pow(u, 0.7) + 30 * u; }
    if (cut.id === 'sky') { flyInfo = skyPath(tl); celCam = this.flyCam; robotVisible = flyInfo.h > 7; lineScale = clamp(flyInfo.h / 240, 0.45, 1); }
    const sunAmt = clamp((t - (CUES.sunHitsFace - 1.4)) / 0.5);
    const celKey = [cut.id, st.index, Math.round(st.sunY * 30), st.heart.toFixed(2), st.eyes.toFixed(2), st.lids.toFixed(2), st.engines.toFixed(2), rootY.toFixed(1), flyInfo ? frame : 0].join(':');
    if (robotVisible && celKey !== this.lastCelKey) {
      this.lastCelKey = celKey;
      R.setPose(flyInfo || cut.id === 'launch_up' ? FLY : st.P); R.setGlow(st);
      R.root.position.set(0, rootY, 0); R.root.rotation.set(0, 0, 0); R.root.scale.setScalar(1);
      if (cut.id === 'launch' && tau > 0 && tau < 0.2) R.root.scale.set(0.9, 1.22, 0.9); // launch smear
      let focus = new THREE.Vector3(0, 7 + rootY, 0);
      if (flyInfo) {
        const f = (H / 2) / Math.tan((20 * Math.PI) / 360); const D = (f * 16) / flyInfo.h;
        R.root.position.set(((flyInfo.x - W / 2) * D) / f, (-(flyInfo.y - H / 2) * D) / f, -D);
        R.root.rotation.set(0.25, -0.5, flyInfo.ang - 0.12, 'ZYX'); R.root.position.addScaledVector(new THREE.Vector3(-Math.sin(flyInfo.ang), Math.cos(flyInfo.ang), 0), -8);
        focus = R.root.position.clone();
      }
      celGlobals.uSunDir.value.copy(flyInfo ? new THREE.Vector3(-0.6, 0.25, 0.75).normalize() : SUN_DIR);
      celGlobals.uSunAmount.value = sunAmt;
      celGlobals.uSunPlane.value.set(0.16, 1, 0.12, flyInfo ? 1e5 : -st.sunY);
      celGlobals.uRim.value = cut.rim || 0;
      celGlobals.uGrowth.value = 1;
      this.cel.render(this.scene, celCam, { seed: st.index % 997, focus, lineScale });
    }
    const P = CC.P0;

    // --- composite ---
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
    ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
    const setK = (k, pad, oy = 0) => { const z = 1 + (mv.z - 1) * k; ctx.setTransform(z, 0, 0, z, W / 2 + mv.x * k - (W / 2 + pad) * z, H / 2 + mv.y * k - (H / 2 + pad) * z + oy); };
    const dawn = 1 - smooth(clamp((t - CUES.sunHitsFace) / 18));
    const sunBG = smooth(clamp((t - (CUES.sunHitsFace + 1)) / 14));

    if (cut.kind === 'sky') this.drawSkyShot(ctx, cut, L, t, tl, u, mv, setK, flyInfo, robotVisible);
    else {
      setK(0.94, PAD);
      if (cut.off) { if (cut.off[2] < 0) { ctx.translate(L.W, 0); ctx.scale(-1, 1); } ctx.translate(L.W / 2 + cut.off[0], L.H / 2 + cut.off[1]); ctx.scale(1.2, 1.2); ctx.translate(-L.W / 2, -L.H / 2); }
      ctx.drawImage(L.back, 0, 0);
      if (sunBG > 0 && L.sun) { ctx.globalAlpha = sunBG; ctx.drawImage(L.sun, 0, 0); ctx.globalAlpha = 1; }
      setK(0.97, 0);
      if (cut.mist) FX.drawMist(ctx, W, t, { y: H * 0.5, h: H * 0.42, alpha: 0.4 * cut.mist * this.mistAmt(t), speed: 5, scale: 2.6, phase: 1 });
      setK(1, 0);
      this.under(ctx, cut, L, P, t, tl, u, st);
      if (cut.rays && cut.rays.behind && sunBG > 0) FX.drawRays(ctx, W, H, t, { seed: 3, ...cut.rays, alpha: 0.36 * sunBG });
      if (robotVisible) ctx.drawImage(this.cel.canvas, 0, 0);
      this.mid(ctx, cut, L, P, t, tl, u, st, sunBG);
      // sunbeams fall across the giant, behind the foreground
      if (cut.rays && !cut.rays.behind && sunBG > 0) FX.drawRays(ctx, W, H, t, { seed: 3, ...cut.rays, alpha: (cut.rays.alpha ?? 0.26) * sunBG });
      if (cut.mist) FX.drawMist(ctx, W, t, { y: H * 0.62, h: H * 0.36, alpha: 0.3 * cut.mist * this.mistAmt(t), speed: 9, scale: 3.4, phase: 2 });
      const sway = cut.id === 'ignite_ring' ? 26 * Math.exp(-Math.max(0, t - CUES.windRing - 0.25) * 2.2) * (t > CUES.windRing + 0.2 ? Math.sin((t - CUES.windRing) * 22) : 0) : 0;
      if (!cut.off) { setK(1.12, PAD); ctx.translate(sway, 0); ctx.drawImage(L.front, 0, 0); }
      setK(1, 0);
      this.over(ctx, cut, L, P, t, tl, u, st, sunBG);
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    // --- grade: cool before dawn, warming as the sun arrives ---
    if (dawn > 0.01) {
      ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = rgb(mix('#ffffff', '#8ea7c6', 0.8 * dawn)); ctx.fillRect(0, 0, W, H);
      ctx.globalCompositeOperation = 'screen'; ctx.fillStyle = rgb(mix('#000000', '#1c2c3c', 0.7 * dawn)); ctx.fillRect(0, 0, W, H);
      ctx.globalCompositeOperation = 'source-over';
    }
    const warm = smooth(clamp((t - 30) / 12)) * (cut.kind === 'sky' ? 0.5 : 1);
    if (warm > 0) { ctx.globalCompositeOperation = 'soft-light'; ctx.fillStyle = rgb('#ffcf7a', 0.2 * warm); ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'source-over'; }
    // launch flash
    if (cut.id === 'launch' && tau >= 0 && tau < 0.3) { ctx.fillStyle = rgb('#fff6d8', tau < 0.05 ? 0.9 : 0.55 * (1 - tau / 0.3)); ctx.fillRect(0, 0, W, H); }
    if (cut.id === 'ignite_ring' && t >= CUES.windRing && t < CUES.windRing + 0.2) { ctx.fillStyle = rgb('#fff6d8', 0.4 * (1 - (t - CUES.windRing) / 0.2)); ctx.fillRect(0, 0, W, H); }
    // fades
    const fin = clamp(t / 1.6), fout = clamp((CUES.end - t) / 2.2);
    const fade = Math.min(fin, fout); if (fade < 1) { ctx.fillStyle = rgb('#05070a', 1 - smooth(fade)); ctx.fillRect(0, 0, W, H); }
    return this.canvas;
  }
  mistAmt(t) { return 1 - 0.85 * sstep(CUES.windRing, CUES.windRing + 0.9, t) + 0.5 * sstep(CUES.quiet, CUES.quiet + 4, t); }

  // ---- behind the giant ----
  under(ctx, cut, L, P, t, tl, u, st) {
    if (cut.id === 'launch' || cut.id === 'ignite_ring') {
      // engine light on the ground and the first roll of dust behind the legs
      const g = P(0, 0, -2); const e = t - CUES.ignite; if (g && e > 0) FX.glow(ctx, g.x, g.y, g.s * 16, '#ffd9a0', 0.4 * clamp(e));
    }
  }
  // ---- between the giant and the foreground ----
  mid(ctx, cut, L, P, t, tl, u, st, sunBG) {
    const R = this.robot; const id = cut.id; const frame = Math.floor(t * FPS + 1e-4);
    // glows
    if (st.heart > 0 && ['chest_light', 'wide_dawn', 'tremble', 'rise_a', 'rise_c', 'ignite_ring', 'launch'].includes(id)) { const h = this.jointScreen('heart', P); if (h) FX.glow(ctx, h.x, h.y, h.s * (id === 'chest_light' ? 2.6 : 1.8), '#ffcf7a', 0.55 * st.heart); }
    if (st.eyes > 0 && ['eyes_open', 'rise_a', 'rise_c', 'ignite_ring', 'launch'].includes(id)) for (const e of ['eyeL', 'eyeR']) { const h = this.jointScreen(e, P); if (h) FX.glow(ctx, h.x, h.y, h.s * (id === 'eyes_open' ? 1.5 : 1.1), '#ffe6a0', 0.5 * st.eyes); }
    if (id === 'shoulder_bird') this.heroBird(ctx, P, t);
    if (id === 'tremble' || id.startsWith('rise')) FX.drawDebris(ctx, this.debris, P, t);
    if (id === 'tremble') {
      // pebbles hop
      const amp = sstep(CUES.trembleStart, CUES.trembleStart + 2, t);
      for (let i = 0; i < 26; i++) {
        const wx = -9 + hash1(i, 41) * 12, wz = 3 + hash1(i, 42) * 12; const p = P(wx, 0, wz); if (!p) continue;
        const hop = Math.abs(Math.sin(FX.on2(t) * (9 + hash1(i, 43) * 6) + i)) * amp * p.s * (0.12 + 0.3 * hash1(i, 44));
        const r = p.s * (0.07 + 0.1 * hash1(i, 45)); ctx.fillStyle = hash1(i, 46) < 0.5 ? '#6b6a5e' : '#4c4338'; ctx.strokeStyle = '#3a2a24'; ctx.lineWidth = 1.4;
        ctx.beginPath(); ctx.ellipse(p.x, p.y - hop - r * 0.6, r, r * 0.75, hash1(i, 47), 0, 6.283); ctx.fill(); if (r > 3) ctx.stroke();
      }
    }
    if (id.startsWith('rise')) {
      const bursts = [[T_KNEE, [-1.8, 0, 0.6], 2.6, 11, 1.2], [T_KNEE + 0.25, [-3.9, 0, 0.8], 1.8, 12, 0.8], [T_FOOT1, [-1.95, 0, 2.2], 2.1, 13, 1.7], [T_FOOT1 + 0.1, [-1.0, 0, -1], 1.7, 14, 1.3], [T_FOOT2, [1.9, 0, 2.4], 3.0, 15, 1.5]];
      for (const [bt, w, sc, sd, sp] of bursts) { const p = P(w[0], w[1], w[2]); if (p) FX.dustBurst(ctx, p.x, p.y, Math.min(p.s * sc * 0.8, 150), t - bt, sd, { spread: sp, dur: 2.8, n: 9 }); }
    }
    if (id === 'ignite_a' || id === 'ignite_ring' || id === 'launch') this.engineFlames(ctx, P, t, st, id);
    if (id === 'ignite_ring' || id === 'launch') this.windRing(ctx, P, t);
    if (id === 'launch') this.launchColumn(ctx, P, t);
    if (id === 'launch_up') {
      // the giant is already a spark in the gap; a column of light and mist hangs under it
      const top = P(0, 60 + 190 * u, 0), bot = P(0, 14, 0);
      if (top && bot) { ctx.save(); ctx.globalCompositeOperation = 'screen'; const g = ctx.createLinearGradient(bot.x, bot.y, top.x, top.y); g.addColorStop(0, rgb('#fff1c9', 0)); g.addColorStop(0.5, rgb('#fff1c9', 0.5 * (1 - u * 0.6))); g.addColorStop(1, rgb('#ffffff', 0.9)); ctx.strokeStyle = g; ctx.lineCap = 'round'; ctx.lineWidth = 60 * (1 - u * 0.5); ctx.beginPath(); ctx.moveTo(bot.x, bot.y); ctx.quadraticCurveTo(lerp(bot.x, top.x, 0.5) + 30, lerp(bot.y, top.y, 0.5), top.x, top.y); ctx.stroke(); ctx.restore(); FX.glow(ctx, top.x, top.y, 90, '#fff6d0', 0.9); }
    }
  }
  // ---- in front of everything ----
  over(ctx, cut, L, P, t, tl, u, st, sunBG) {
    const id = cut.id;
    if (cut.motes) FX.drawMotes(ctx, W, H, t, { alpha: cut.motes * clamp((t - CUES.sunHitsFace) / 2), seed: cut.t0 | 0 });
    if (id === 'tremble' && t > CUES.trembleStart + 0.6) FX.drawLeaves(ctx, this.leavesB, t - CUES.trembleStart - 0.6, {});
    if (id.startsWith('rise')) FX.drawLeaves(ctx, this.leavesB, t - 38 + 2, {});
    if (id === 'ignite_ring' && t > CUES.windRing) FX.drawLeaves(ctx, this.leavesWind, (t - CUES.windRing) * 2.4 + 1.5, { wind: 900 * (P(30, 0, 0).x > W / 2 ? 1 : 1) });
    if (id === 'launch' && t > CUES.launch) FX.drawLeaves(ctx, this.leavesWind, (t - CUES.launch) * 2 + 2, { wind: -260 });
    if (id === 'launch_up') FX.drawLeaves(ctx, this.leavesA, tl * 1.5 + 4, {});
    if (id === 'leaves') {
      const litX = (x, y) => ((x * 0.6 - y * 0.8 + 3000) % 520) < 190;
      FX.drawLeaves(ctx, this.leavesA, tl + 3.5, { litX });
      this.finalBird(ctx, P, t, tl);
    }
  }

  heroBird(ctx, P, t) {
    const perch = this.jointScreen('shoulderL', P, new THREE.Vector3(0.75, 1.72, 0.85)); if (!perch) return;
    const tt = FX.on2(t); const land = CUES.birdLand; const size = 150;
    if (tt < land) {
      const u = clamp((tt - (land - 2.3)) / 2.3); if (u <= 0) return;
      const e = easeOut(u, 1.7); const x = lerp(W + 140, perch.x, e) + Math.sin(u * 7) * 26 * (1 - u), y = lerp(perch.y - 420, perch.y - 30, e) - Math.sin(u * Math.PI) * 120 + Math.sin(u * 11) * 16 * (1 - u);
      const braking = u > 0.86;
      FX.drawBird(ctx, x, y - 30, size * lerp(0.8, 1, u), { pose: 'fly', wing: Math.floor(tt * 12) % 4, face: -1, tilt: braking ? 0.5 : -0.12 + Math.sin(u * 9) * 0.1 });
    } else {
      const e = tt - land; const hop = e < 0.17 ? -12 : e > 1.5 && e < 1.67 ? -14 : e > 1.67 && e < 1.84 ? -5 : 0;
      const hx = e > 1.5 ? -26 * clamp((e - 1.5) / 0.34) : 0;
      const look = e < 0.6 ? -0.2 : e < 1.3 ? 1 : e < 2.3 ? -0.6 : e < 3.0 ? 0.8 : 0.1; const squash = e < 0.09 ? 0.86 : 1;
      const tilt = e > 2.3 && e < 3.0 ? -0.16 : 0;
      FX.drawBird(ctx, perch.x + hx, perch.y + hop, size, { pose: 'perch', look, face: -1, squash, tilt });
    }
  }
  finalBird(ctx, P, t, tl) {
    const p = P(...HERO_ROCK); if (!p) return; const perch = { x: p.x + 4, y: p.y - p.s * 1.42 + 6 };
    const tt = FX.on2(tl); const land = 3.6; const size = 46;
    if (tt < land) { const u = clamp((tt - 1.2) / (land - 1.2)); if (u <= 0) return; const e = easeOut(u, 1.6); FX.drawBird(ctx, lerp(-80, perch.x, e), lerp(perch.y - 300, perch.y - 14, e) - Math.sin(u * Math.PI) * 60, size, { pose: 'fly', wing: Math.floor(tt * 12) % 4, face: 1, tilt: u > 0.88 ? -0.5 : 0.1 }); }
    else { const e = tt - land; const look = e < 0.7 ? 0.2 : e < 1.6 ? -0.8 : 1; FX.drawBird(ctx, perch.x, perch.y + (e < 0.17 ? -6 : 0), size, { pose: 'perch', look, face: 1, tilt: e > 1.6 ? -0.28 : 0 }); }
  }
  engineFlames(ctx, P, t, st, id) {
    const e = t - CUES.ignite; if (e <= 0) return; const frame = Math.floor(t * FPS);
    const R = this.robot; const pow = clamp(e / 0.9) * (t > CUES.windRing - 0.15 ? 1.9 : 1) * (t > CUES.launch ? 2.4 : 1);
    const v = new THREE.Vector3(), d = new THREE.Vector3();
    const nozzles = R.engines.map((en) => [en.group, new THREE.Vector3(0, -1.7, 0), new THREE.Vector3(0, -1, 0)]);
    for (const k of ['L', 'R']) nozzles.push([R.legs[k].knee, new THREE.Vector3(0, -3.0, -1.5), new THREE.Vector3(0, -1, -0.3)]);
    for (let i = 0; i < nozzles.length; i++) {
      const [g, off, dir] = nozzles[i]; v.copy(off).applyMatrix4(g.matrixWorld); d.copy(dir).transformDirection(g.matrixWorld);
      const a = P(v.x, v.y, v.z), b = P(v.x + d.x, v.y + d.y, v.z + d.z); if (!a || !b) continue;
      const len = a.s * (i < 2 ? 3.2 : 2.4) * pow * (0.85 + 0.3 * hash1(frame, i)); const wd = a.s * (i < 2 ? 0.62 : 0.5) * Math.min(pow, 1.5);
      FX.glow(ctx, a.x, a.y, a.s * 3.2 * pow, '#ffc98a', 0.5 * Math.min(1, pow));
      FX.flame(ctx, a.x, a.y, b.x - a.x, b.y - a.y, len, wd, frame, i);
    }
  }
  windRing(ctx, P, t) {
    const e = t - CUES.windRing; if (e < 0 || e > 2.6) return; const tt = FX.on2(e);
    const rad = 78 * (1 - Math.exp(-tt * 2.1)); const n = 46; const fadeK = clamp((tt - 0.5) / 1.3);
    const pts = [];
    for (let i = 0; i < n; i++) { const a = (i / n) * 6.283; const rr = rad * (0.94 + 0.12 * hash1(i, 71)); const p = P(Math.cos(a) * rr, 0, Math.sin(a) * rr); if (p) pts.push([p, a, i]); }
    pts.sort((a, b) => b[0].depth - a[0].depth);
    for (const [p, a, i] of pts) FX.billow(ctx, p.x, p.y - Math.min(p.s, 30) * 1.2, Math.min(p.s, 22) * (2.2 + 2.6 * Math.min(1, tt * 1.4)) * (0.7 + 0.6 * hash1(i, 72)), 500 + i, { age: tt, erode: fadeK, light: '#f4ead0', shade: '#c0b4b4', line: '#8a7a74' });
    // a bright pressure line just ahead of the dust
    if (tt < 0.9) { ctx.save(); ctx.strokeStyle = rgb('#fffbe8', 0.8 * (1 - tt / 0.9)); ctx.lineWidth = 5; ctx.beginPath(); let first = true; for (let i = 0; i <= 80; i++) { const a = (i / 80) * 6.283; const p = P(Math.cos(a) * rad * 1.08, 0.3, Math.sin(a) * rad * 1.08); if (!p) { first = true; continue; } first ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y); first = false; } ctx.stroke(); ctx.restore(); }
  }
  launchColumn(ctx, P, t) {
    const e = t - CUES.launch; if (e < 0) return; const tt = FX.on2(e);
    const y = 7 * e + 0.5 * 190 * e * e; const top = P(0, Math.min(y + 2, 400), 0), base = P(0, 0, 0); if (!top || !base) return;
    // pillar of fire, thinning
    const wdt = base.s * lerp(5.5, 1.2, clamp(e / 1.6)); const frame = Math.floor(t * FPS);
    for (const [col, k] of [['#ffb163', 1], ['#ffe08a', 0.66], ['#fffdf0', 0.34]]) {
      ctx.fillStyle = col; ctx.beginPath(); const steps = 12;
      for (let i = 0; i <= steps; i++) { const v = i / steps; const yy = lerp(base.y, Math.max(top.y, -200), v); const w = wdt * k * (1 - v * 0.55) * (0.85 + 0.3 * hash1(frame * 3 + i, 9)); i ? ctx.lineTo(base.x - w, yy) : ctx.moveTo(base.x - w, yy); }
      for (let i = steps; i >= 0; i--) { const v = i / steps; const yy = lerp(base.y, Math.max(top.y, -200), v); const w = wdt * k * (1 - v * 0.55) * (0.85 + 0.3 * hash1(frame * 5 + i, 10)); ctx.lineTo(base.x + w, yy); }
      ctx.closePath(); ctx.globalAlpha = clamp(1.5 - e * 0.9); ctx.fill(); ctx.globalAlpha = 1;
    }
    FX.glow(ctx, base.x, base.y, base.s * 30, '#ffe2a8', 0.7 * clamp(1.6 - e));
    // the ground wave
    for (let i = 0; i < 22; i++) {
      const side = (i / 21) * 2 - 1; const out = base.s * 34 * side * (1 - Math.exp(-tt * 1.8)); const up = base.s * (2 + 9 * hash1(i, 81)) * (1 - Math.exp(-tt * 1.3)) * (1 - Math.abs(side) * 0.5);
      FX.billow(ctx, base.x + out, base.y - up, base.s * (2.4 + 3.4 * (1 - Math.exp(-tt * 2))) * (0.7 + 0.6 * hash1(i, 82)), 900 + i, { age: tt, erode: clamp((tt - 1.3) / 1.2), light: '#f6ead0', shade: '#c4b5ad', line: '#8a7a74', lw: 2.6 });
    }
  }
  drawSkyShot(ctx, cut, L, t, tl, u, mv, setK, fly, robotVisible) {
    const tallH = L.H; const span = tallH - (H + PAD * 2);
    if (cut.id === 'birds_burst') {
      setK(0.9, PAD); ctx.drawImage(L.back, 0, 0);
      setK(1, 0);
      const hy = L.horizonY - PAD;
      FX.drawFlock(ctx, this.flocks[3], W * 0.2, hy + 30, t - CUES.birdsBurst - 0.5, '#5d6470');
      FX.drawFlock(ctx, this.flocks[2], W * 0.78, hy + 70, t - CUES.birdsBurst - 0.3, '#4a4d58');
      setK(1.15, PAD); ctx.drawImage(L.front, 0, 0);
      setK(1.1, 0);
      FX.drawFlock(ctx, this.flocks[0], W * 0.5, H * 0.86, t - CUES.birdsBurst, '#2f3138');
      FX.drawFlock(ctx, this.flocks[1], W * 0.3, H * 0.92, t - CUES.birdsBurst - 0.15, '#34353d');
      // leaves shaken loose
      FX.drawLeaves(ctx, this.leavesB, tl * 0.8 + 1, {});
      return;
    }
    // sky: the camera tilts up after the giant
    const pan = span * smooth(clamp((tl - 0.6) / 4.4)); // px the background slides down
    const oyB = -span + pan;
    setK(0.9, PAD, oyB); ctx.drawImage(L.back, 0, 0);
    setK(1, 0, 0);
    // trail (screen space, moves with the pan)
    this.trail(ctx, tl, pan);
    if (robotVisible) ctx.drawImage(this.cel.canvas, 0, 0);
    if (fly) {
      const p = skyPath(tl); FX.glow(ctx, p.x - Math.cos(p.ang - Math.PI / 2) * 0, p.y, clamp(p.h * 0.9, 26, 240), '#fff3c8', 0.7);
      if (p.h < 26) { // a star in the morning sky
        const tw = 1 + 0.25 * Math.sin(FX.on2(tl) * 9); ctx.save(); ctx.globalCompositeOperation = 'screen'; ctx.strokeStyle = '#fffbe8'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(p.x - 26 * tw, p.y); ctx.lineTo(p.x + 26 * tw, p.y); ctx.moveTo(p.x, p.y - 26 * tw); ctx.lineTo(p.x, p.y + 26 * tw); ctx.stroke(); ctx.fillStyle = '#ffffff'; ctx.beginPath(); ctx.arc(p.x, p.y, 4.5, 0, 6.283); ctx.fill(); ctx.restore();
      }
    }
    setK(1.2, PAD, oyB * 1.25 + span * 0.25); ctx.drawImage(L.front, 0, 0);
    setK(1.15, 0, pan * 1.25);
    if (tl < 3) { // burst of leaves and birds where it broke through the canopy
      FX.drawFlock(ctx, this.flocks[2], W * 0.62, H * 0.84, tl - 0.1, '#3a3b44');
      FX.drawLeaves(ctx, this.leavesWind, tl * 1.6 + 2.2, { wind: 120 });
    }
  }
  trail(ctx, tl, pan) {
    const tt = FX.on2(tl); const n = 90; const t0 = 0.25;
    if (tt <= t0) return;
    const pts = [];
    for (let i = 0; i <= n; i++) { const te = lerp(t0, tt, i / n); const p = skyPath(te, false); const age = tt - te; pts.push({ x: p.x, y: p.y + (pan - p.pan), age, h: p.h }); }
    // mist: lobes swelling with age
    for (const pass of [0, 1]) for (let i = 0; i < pts.length; i += 1) {
      const p = pts[i]; const wdt = clamp(p.h * 0.16, 3, 46) * (0.5 + 1.6 * (1 - Math.exp(-p.age * 0.9))) * (0.75 + 0.5 * hash1(i, 91));
      if (pass === 0) { ctx.fillStyle = '#d9b9c4'; ctx.beginPath(); ctx.arc(p.x + wdt * 0.2, p.y + wdt * 0.28, wdt, 0, 6.283); ctx.fill(); }
      else { ctx.fillStyle = p.age < 0.5 ? '#fffbe6' : '#fff3da'; ctx.beginPath(); ctx.arc(p.x, p.y, wdt * 0.92, 0, 6.283); ctx.fill(); }
    }
    // hot core near the giant
    ctx.save(); ctx.globalCompositeOperation = 'screen'; ctx.lineCap = 'round';
    for (let i = pts.length - 1; i > pts.length - 26 && i > 0; i--) { const p = pts[i], q = pts[i - 1]; ctx.strokeStyle = rgb('#fff6c8', clamp(1 - p.age * 0.9)); ctx.lineWidth = clamp(p.h * 0.12, 2, 26); ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y); ctx.stroke(); }
    ctx.restore();
  }
}

// The flight across the morning sky. Returns screen x,y, apparent height in px, heading (rad, 0 = up).
function skyPath(tl, withPan = true) {
  const s = 1.7 - 1; // tall factor - 1
  const span = (H + PAD * 2) * s; const pan = span * smooth(clamp((tl - 0.6) / 4.4));
  const u = clamp(tl / 8); const e = 1 - Math.pow(1 - u, 2.2);
  // path in "tall sky" coordinates (y measured up from the treetops), then panned
  const X = lerp(1240, 520, Math.pow(e, 1.25)) + Math.sin(e * 2.6) * 150;
  const Yup = e * (span + 520) + Math.sin(e * Math.PI) * 60;
  const y = 900 - Yup + pan;
  const h = lerp(330, 5, Math.pow(e, 0.55));
  const e2 = 1 - Math.pow(1 - clamp((tl + 0.05) / 8), 2.2);
  const X2 = lerp(1240, 520, Math.pow(e2, 1.25)) + Math.sin(e2 * 2.6) * 150, Y2 = e2 * (span + 520) + Math.sin(e2 * Math.PI) * 60;
  const ang = Math.atan2(-(X2 - X), (Y2 - Yup)) ; // rotation about z so +Y points along travel
  return { x: X, y, h, ang, pan };
}

// cheap, dependency-free blur: shrink and enlarge
export function softBlur(c, amount) {
  const k = Math.pow(2, amount * 0.5); const w = Math.max(8, Math.round(c.width / k)), h = Math.max(8, Math.round(c.height / k));
  const t = makeCanvas(w, h), x = t.getContext('2d'); x.imageSmoothingQuality = 'high';
  let src = c, sw = c.width, sh = c.height;
  while (sw / 2 > w) { const m = makeCanvas(sw / 2, sh / 2); m.getContext('2d').drawImage(src, 0, 0, sw, sh, 0, 0, m.width, m.height); src = m; sw = m.width; sh = m.height; }
  x.drawImage(src, 0, 0, sw, sh, 0, 0, w, h);
  const cx = c.getContext('2d'); cx.save(); cx.globalCompositeOperation = 'copy'; cx.imageSmoothingQuality = 'high'; cx.drawImage(t, 0, 0, w, h, 0, 0, c.width, c.height); cx.restore();
}
