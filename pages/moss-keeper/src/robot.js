// The giant: an original, gentle, heavy-bodied sentinel. Built entirely from code.
// Faces +Z, +X is its left, Y is up. Units are metres; it stands about 16 m tall.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mergeGeometries, mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { celMaterial, nextId } from './cel.js';
import { makeRng, vnoise, clamp, lerp } from './util.js';

export const COL = {
  armor: '#ddd2b0', armor2: '#c6b78d', fade: '#cfc7b2', accent: '#b4583c', accentFade: '#c27a58',
  slate: '#687482', slate2: '#56606c', brass: '#b3924f', dark: '#2b2f36', glass: '#6f918c',
  eye: '#ffd98a', heart: '#ffc86a', moss: '#7f9c3d', mossDark: '#5d7d38', leaf: '#6f9440', leaf2: '#8aa848',
  bark: '#6b5340', flowerW: '#f4f0df', flowerY: '#f0cf5e', flowerP: '#e3a3b4', flame: '#fff1c4',
};
const L1 = 3.0, L2 = 3.2, ANKLE = 1.0;

const V = (x, y, z) => new THREE.Vector3(x, y, z);
function rbox(w, h, d, r = 0.15, seg = 3) { return new RoundedBoxGeometry(w, h, d, seg, Math.min(r, w / 2, h / 2, d / 2)); }
function lathe(pts, seg = 28) { return new THREE.LatheGeometry(pts.map((p) => new THREE.Vector2(p[0], p[1])), seg); }
function sph(r, sx = 1, sy = 1, sz = 1, ws = 28, hs = 18) { const g = new THREE.SphereGeometry(r, ws, hs); g.scale(sx, sy, sz); g.computeVertexNormals(); return fixSphereNormals(g, sx, sy, sz); }
function fixSphereNormals(g, sx, sy, sz) {
  // analytic normals for a scaled sphere (avoids the seam crease)
  const p = g.attributes.position, n = g.attributes.normal; const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) { v.set(p.getX(i) / (sx * sx), p.getY(i) / (sy * sy), p.getZ(i) / (sz * sz)).normalize(); n.setXYZ(i, v.x, v.y, v.z); }
  return g;
}
function cyl(rt, rb, h, seg = 24) { return new THREE.CylinderGeometry(rt, rb, h, seg); }
function torus(R, r, seg = 28) { return new THREE.TorusGeometry(R, r, 8, seg); }
function tf(g, { p, r, s } = {}) {
  if (s) g.scale(s[0], s[1], s[2]);
  if (r) g.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(r[0], r[1], r[2])));
  if (p) g.translate(p[0], p[1], p[2]);
  return g;
}
function lumpy(radius, detail, amp, freq, seed, squash = [1, 1, 1]) {
  let g = new THREE.IcosahedronGeometry(radius, detail);
  g.deleteAttribute('uv'); g.deleteAttribute('normal');
  g = mergeVertices(g, 1e-4);
  const p = g.attributes.position; const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i); const n = v.clone().normalize();
    const d = (vnoise(n.x * freq + 5.1, n.y * freq + n.z * freq * 1.7 + 3.3, seed) - 0.5) * 2 + (vnoise(n.x * freq * 2.3 + n.z, n.y * freq * 2.3 - n.z * 2.0, seed + 9) - 0.5);
    v.addScaledVector(n, d * amp * radius);
    p.setXYZ(i, v.x * squash[0], v.y * squash[1], v.z * squash[2]);
  }
  g.computeVertexNormals();
  return g;
}
function tube(points, r0, r1, seg = 20, rad = 7) {
  const curve = new THREE.CatmullRomCurve3(points);
  const g = new THREE.TubeGeometry(curve, seg, 1, rad, false);
  // taper
  const p = g.attributes.position; const c = new THREE.Vector3(), v = new THREE.Vector3();
  for (let i = 0; i <= seg; i++) {
    curve.getPointAt(i / seg, c); const r = lerp(r0, r1, i / seg);
    for (let j = 0; j <= rad; j++) { const k = i * (rad + 1) + j; v.fromBufferAttribute(p, k).sub(c).multiplyScalar(r).add(c); p.setXYZ(k, v.x, v.y, v.z); }
  }
  g.computeVertexNormals();
  return g;
}

export function buildRobot(seed = 7) {
  const rng = makeRng(seed);
  const R = { meshes: [], mats: {}, glow: {} };
  const J = (R.j = {});
  const group = (parent, name, pos) => { const g = new THREE.Group(); g.name = name; if (pos) g.position.set(...pos); parent.add(g); J[name] = g; return g; };
  const mesh = (parent, geom, color, opts = {}) => {
    const m = new THREE.Mesh(geom, celMaterial(color, opts));
    if (opts.p) m.position.set(...opts.p);
    if (opts.r) m.rotation.set(...opts.r);
    m.userData.moss = opts.moss ?? 0;
    parent.add(m); R.meshes.push(m); return m;
  };
  const W_ARMOR = [0.55, 0.5, 0.62, 0.5], W_PANEL = [0.5, 0.62, 0.5, 0.3], W_METAL = [0.15, 0.75, 0.38, 0], W_ACC = [0.75, 0.45, 0.4, 0.55];

  const root = new THREE.Group(); R.root = root;
  const pelvis = group(root, 'pelvis'); pelvis.rotation.order = 'YXZ';

  // ---------------- pelvis ----------------
  mesh(pelvis, rbox(3.9, 1.7, 2.7, 0.6, 5), COL.armor2, { weather: W_PANEL, color2: COL.fade, moss: 0.6 });
  mesh(pelvis, tf(rbox(1.7, 1.9, 0.7, 0.3, 4), { r: [0.18, 0, 0], p: [0, -0.45, 1.2] }), COL.armor, { weather: W_ARMOR, color2: COL.fade, stripe: [1, 0.35, 0.16, 1], stripeColor: COL.accent, moss: 0.4 });
  mesh(pelvis, tf(rbox(1.5, 1.5, 0.6, 0.3, 4), { r: [-0.2, 0, 0], p: [0, -0.4, -1.25] }), COL.armor2, { weather: W_PANEL, moss: 0.4 });
  for (const s of [-1, 1]) {
    mesh(pelvis, sph(1.0), COL.slate, { p: [s * 1.75, -0.25, 0], weather: W_METAL, moss: 0.3 });
    mesh(pelvis, tf(cyl(0.55, 0.55, 0.3, 20), { r: [0, 0, Math.PI / 2], p: [s * 2.72, -0.25, 0] }), COL.brass, { weather: W_METAL });
  }
  // ---------------- waist ----------------
  const waist = group(pelvis, 'waist', [0, 0.9, 0]);
  for (let i = 0; i < 3; i++) mesh(waist, tf(cyl(1.45 - i * 0.03, 1.5 - i * 0.03, 0.38, 28), { p: [0, 0.15 + i * 0.42, 0] }), i % 2 ? COL.slate2 : COL.slate, { weather: W_METAL, line: 1 });

  // ---------------- chest ----------------
  const chest = group(waist, 'chest', [0, 1.35, 0]);
  const chestBody = mesh(chest, sph(1, 2.75, 2.25, 2.15, 40, 26), COL.armor, {
    p: [0, 2.0, 0.05], weather: W_ARMOR, color2: COL.fade, stripe: [1, -0.72, 0.17, 1], stripeColor: COL.accent, moss: 1,
  });
  mesh(chest, tf(lathe([[1.5, 0], [2.05, 0.35], [2.2, 0.9], [2.0, 1.2]], 32), { s: [1.12, 1, 0.92], p: [0, -0.05, 0] }), COL.armor2, { weather: W_PANEL, moss: 0.4 });
  mesh(chest, tf(torus(1.05, 0.2, 30), { r: [Math.PI / 2, 0, 0], p: [0, 4.05, 0.1] }), COL.slate, { weather: W_METAL, moss: 0.5 });
  // heart lantern (its left breast)
  const heart = group(chest, 'heart', [1.05, 2.45, 1.86]); heart.rotation.set(-0.12, 0.42, 0);
  mesh(heart, tf(torus(0.58, 0.13, 26), {}), COL.brass, { weather: W_METAL });
  R.mats.heartGlass = mesh(heart, tf(sph(0.53, 1, 1, 0.22, 20, 12), { p: [0, 0, -0.1] }), '#34494b', { emissive: '#f0a850', line: 0 }).material;
  R.mats.heart = mesh(heart, tf(lumpy(0.2, 2, 0.12, 2.0, 5, [1, 1.15, 0.5]), { p: [0.02, -0.02, 0.02] }), '#4a5c58', { emissive: COL.heart, line: 0 }).material;
  mesh(heart, tf(rbox(1.08, 0.09, 0.1, 0.03, 1), { p: [0, 0, 0.12] }), COL.brass, { line: 0 });
  mesh(heart, tf(rbox(0.09, 1.08, 0.1, 0.03, 1), { p: [0, 0, 0.12] }), COL.brass, { line: 0 });
  // vent slats (its right breast)
  for (let i = 0; i < 3; i++) mesh(chest, tf(rbox(0.95, 0.13, 0.2, 0.05, 1), { r: [-0.12, -0.44, 0], p: [-1.1, 2.78 - i * 0.3, 1.95 + i * 0.035] }), COL.dark, { line: 0 });
  // back: spine housing and two engines
  mesh(chest, tf(rbox(1.6, 3.0, 1.1, 0.4, 4), { p: [0, 2.0, -1.9] }), COL.armor2, { weather: W_PANEL, moss: 0.8 });
  R.engines = [];
  for (const s of [-1, 1]) {
    const eng = group(chest, 'engine' + (s < 0 ? 'R' : 'L'), [s * 1.55, 1.9, -2.05]); eng.rotation.set(0.5, 0, s * -0.22);
    mesh(eng, lathe([[0.0, 1.5], [0.5, 1.45], [0.78, 1.0], [0.82, -0.4], [0.62, -0.85], [0.95, -1.75], [0.85, -1.75], [0.5, -0.9], [0, -0.9]], 22), COL.slate, { weather: W_METAL, moss: 0.7 });
    mesh(eng, tf(torus(0.83, 0.1, 22), { r: [Math.PI / 2, 0, 0], p: [0, 0.2, 0] }), COL.brass, { weather: W_METAL });
    const fl = mesh(eng, tf(cyl(0.6, 0.6, 0.1, 18), { p: [0, -1.0, 0] }), COL.dark, { emissive: COL.flame, line: 0 });
    R.engines.push({ group: eng, mat: fl.material });
  }
  // shoulder mounts
  for (const s of [-1, 1]) mesh(chest, sph(1.0), COL.slate, { p: [s * 2.75, 3.05, 0], weather: W_METAL, moss: 0.4 });

  // ---------------- head ----------------
  const neck = group(chest, 'neck', [0, 4.1, 0.15]);
  mesh(neck, tf(cyl(0.62, 0.75, 0.7, 20), { p: [0, 0.25, 0] }), COL.slate2, { weather: W_METAL });
  const head = group(neck, 'head', [0, 0.65, 0]); head.scale.setScalar(1.22);
  mesh(head, sph(1, 1.42, 1.02, 1.28, 36, 24), COL.armor, { p: [0, 0.95, 0], weather: W_ARMOR, color2: COL.fade, moss: 1 });
  // face recess
  mesh(head, tf(rbox(2.05, 0.82, 0.5, 0.22, 4), { p: [0, 0.78, 1.0] }), COL.dark, { line: 1 });
  // heavy brow
  mesh(head, tf(rbox(2.5, 0.5, 1.25, 0.22, 4), { r: [0.2, 0, 0], p: [0, 1.32, 0.86] }), COL.accent, { weather: W_ACC, color2: COL.accentFade, moss: 0.9 });
  // jaw guard
  mesh(head, tf(rbox(1.75, 0.55, 0.75, 0.22, 4), { r: [-0.12, 0, 0], p: [0, 0.2, 0.92] }), COL.armor2, { weather: W_PANEL, moss: 0.3 });
  for (let i = -2; i <= 2; i++) mesh(head, tf(rbox(0.1, 0.3, 0.1, 0.03, 1), { p: [i * 0.26, 0.2, 1.31] }), COL.dark, { line: 0 });
  // eyes
  R.mats.eyes = []; R.lids = [];
  for (const s of [-1, 1]) {
    const eye = group(head, 'eye' + (s < 0 ? 'R' : 'L'), [s * 0.56, 0.8, 1.2]);
    mesh(eye, tf(torus(0.3, 0.075, 22), {}), COL.brass, { weather: [0, 0.4, 0, 0] });
    R.mats.eyes.push(mesh(eye, tf(sph(0.27, 1, 1, 0.4, 18, 10), {}), COL.glass, { emissive: COL.eye, line: 0 }).material);
    mesh(eye, tf(torus(0.15, 0.028, 18), { p: [0, 0, 0.1] }), '#c98f3c', { emissive: '#fff7d6', line: 0, glow: 0 }).material.userData.iris = true;
    const lid = group(eye, 'lid' + (s < 0 ? 'R' : 'L'), [0, 0, 0.12]);
    mesh(lid, tf(cyl(0.33, 0.33, 0.1, 22), { r: [Math.PI / 2, 0, 0] }), COL.armor2, { weather: [0.3, 0.5, 0, 0] });
    mesh(lid, tf(rbox(0.6, 0.05, 0.05, 0.02, 1), { p: [0, -0.02, 0.06] }), COL.dark, { line: 0 });
    R.lids.push(lid);
  }
  // ear discs, antenna stub, crest
  for (const s of [-1, 1]) {
    mesh(head, tf(cyl(0.48, 0.48, 0.3, 20), { r: [0, 0, Math.PI / 2], p: [s * 1.42, 0.85, -0.05] }), COL.slate, { weather: W_METAL, moss: 0.3 });
    mesh(head, tf(cyl(0.26, 0.26, 0.12, 16), { r: [0, 0, Math.PI / 2], p: [s * 1.6, 0.85, -0.05] }), COL.brass, {});
  }
  mesh(head, tube([V(1.42, 1.1, -0.1), V(1.62, 1.9, -0.2), V(1.5, 2.55, -0.4), V(1.75, 3.0, -0.75)], 0.07, 0.035, 12, 6), COL.slate2, { line: 1 });
  mesh(head, tf(rbox(0.3, 0.3, 1.9, 0.12, 3), { p: [0, 1.93, -0.1] }), COL.accent, { weather: W_ACC, color2: COL.accentFade, moss: 0.9 });

  // ---------------- arms ----------------
  R.arms = {};
  for (const s of [-1, 1]) {
    const k = s < 0 ? 'R' : 'L';
    const sh = group(chest, 'shoulder' + k, [s * 3.15, 3.05, 0]); sh.rotation.order = 'ZXY';
    mesh(sh, tf(sph(1, 1.75, 1.3, 1.85, 32, 20), { p: [s * 0.45, 0.45, 0] }), COL.armor, {
      weather: W_ARMOR, color2: COL.fade, stripe: [1, -0.12, 0.16, 1], stripeColor: COL.accent, moss: 1.2,
    });
    mesh(sh, tf(cyl(0.6, 0.66, 2.7, 18), { p: [0, -1.5, 0] }), COL.slate, { weather: W_METAL });
    mesh(sh, tf(lathe([[0.72, 0], [0.86, -0.15], [0.9, -1.25], [0.76, -1.45]], 22), { p: [0, -0.85, 0] }), COL.armor2, { weather: W_PANEL, moss: 0.5 });
    const el = group(sh, 'elbow' + k, [0, -2.9, 0]);
    mesh(el, sph(0.82), COL.slate2, { weather: W_METAL, moss: 0.3 });
    for (const q of [-1, 1]) mesh(el, tf(cyl(0.45, 0.45, 0.2, 18), { r: [0, 0, Math.PI / 2], p: [q * 0.84, 0, 0] }), COL.brass, {});
    mesh(el, lathe([[0.0, -0.25], [0.7, -0.3], [0.95, -0.9], [1.28, -2.35], [1.3, -2.95], [1.05, -3.3], [0, -3.3]], 26), COL.armor, {
      weather: W_ARMOR, color2: COL.fade, stripe: [1, -2.75, 0.14, 1], stripeColor: COL.accent, moss: 0.9,
    });
    const wr = group(el, 'wrist' + k, [0, -3.45, 0]);
    mesh(wr, tf(rbox(1.5, 1.1, 1.0, 0.3, 4), { p: [0, -0.5, 0] }), COL.slate, { weather: W_METAL, moss: 0.3 });
    const fingers = [];
    const fx = [-0.5, 0, 0.5];
    for (let i = 0; i < 3; i++) {
      const f1 = group(wr, `f${k}${i}a`, [fx[i], -1.05, 0.12]);
      mesh(f1, tf(rbox(0.42, 0.85, 0.5, 0.16, 3), { p: [0, -0.4, 0] }), COL.armor2, { weather: W_PANEL });
      const f2 = group(f1, `f${k}${i}b`, [0, -0.85, 0]);
      mesh(f2, tf(rbox(0.38, 0.75, 0.44, 0.16, 3), { p: [0, -0.36, 0] }), COL.armor2, { weather: W_PANEL });
      fingers.push(f1, f2);
    }
    const th = group(wr, `t${k}a`, [-s * 0.8, -0.45, 0.25]); th.rotation.z = -s * 0.7;
    mesh(th, tf(rbox(0.4, 0.8, 0.46, 0.16, 3), { p: [0, -0.35, 0] }), COL.armor2, { weather: W_PANEL });
    R.arms[k] = { sh, el, wr, fingers, th, s };
  }

  // ---------------- legs ----------------
  R.legs = {};
  for (const s of [-1, 1]) {
    const k = s < 0 ? 'R' : 'L';
    const hip = group(pelvis, 'hip' + k, [s * 1.75, -0.25, 0]);
    mesh(hip, lathe([[0, 0], [0.95, -0.1], [1.05, -1.2], [0.88, -2.9], [0, -2.9]], 24), COL.slate, { weather: W_METAL, moss: 0.4 });
    mesh(hip, tf(rbox(1.75, 2.3, 0.7, 0.3, 4), { p: [0, -1.5, 0.78] }), COL.armor, { weather: W_ARMOR, color2: COL.fade, moss: 1 });
    mesh(hip, tf(rbox(0.6, 1.9, 1.5, 0.25, 3), { p: [s * 0.95, -1.5, 0] }), COL.armor2, { weather: W_PANEL, moss: 0.8 });
    const knee = group(hip, 'knee' + k, [0, -L1, 0]);
    mesh(knee, sph(0.98), COL.slate2, { weather: W_METAL, moss: 0.3 });
    mesh(knee, tf(sph(1, 0.95, 1.0, 0.6, 22, 14), { p: [0, 0.05, 0.72] }), COL.armor, { weather: W_ARMOR, color2: COL.fade, stripe: [1, 0.05, 0.14, 1], stripeColor: COL.accent, moss: 1 });
    mesh(knee, lathe([[0, -0.3], [0.82, -0.4], [1.0, -1.0], [1.42, -2.55], [1.45, -3.0], [1.15, -3.3], [0, -3.3]], 26), COL.armor, { weather: W_ARMOR, color2: COL.fade, moss: 1 });
    // calf thruster
    mesh(knee, tf(lathe([[0, 0.5], [0.42, 0.4], [0.5, -0.5], [0.66, -1.0], [0.56, -1.0], [0, -0.6]], 16), { r: [0.28, 0, 0], p: [0, -2.0, -1.2] }), COL.slate, { weather: W_METAL, moss: 0.5 });
    const foot = group(knee, 'foot' + k, [0, -L2, 0]);
    mesh(foot, sph(0.8), COL.slate2, { weather: W_METAL });
    mesh(foot, tf(rbox(2.2, 1.0, 3.4, 0.42, 5), { p: [0, -0.5, 0.55] }), COL.armor2, { weather: W_PANEL, color2: COL.fade, moss: 1 });
    mesh(foot, tf(rbox(2.3, 0.72, 1.25, 0.34, 4), { p: [0, -0.6, 1.75] }), COL.accent, { weather: W_ACC, color2: COL.accentFade, moss: 0.8 });
    mesh(foot, tf(rbox(1.7, 0.6, 0.9, 0.25, 3), { p: [0, -0.68, -1.15] }), COL.slate, { weather: W_METAL, moss: 0.4 });
    R.legs[k] = { hip, knee, foot, s };
  }

  // rivets: small brass studs along the rims
  const rivets = (parent, pts, r = 0.07) => { const gs = pts.map((p) => { const g = new THREE.IcosahedronGeometry(r, 1); g.translate(p[0], p[1], p[2]); return strip(g); }); mesh(parent, mergeGeometries(gs), COL.brass, { line: 0 }); };
  rivets(head, Array.from({ length: 7 }, (_, i) => [(i - 3) * 0.36, 1.16 - Math.abs(i - 3) * 0.004, 1.51]), 0.055);
  for (const s of [-1, 1]) {
    const a = R.arms[s < 0 ? 'R' : 'L'];
    rivets(a.sh, Array.from({ length: 12 }, (_, i) => { const an = (i / 12) * 6.283; return [s * 0.45 + Math.cos(an) * 1.72, 0.13, Math.sin(an) * 1.82]; }), 0.075);
    rivets(a.el, Array.from({ length: 10 }, (_, i) => { const an = (i / 10) * 6.283; return [Math.cos(an) * 1.3, -3.02, Math.sin(an) * 1.3]; }), 0.06);
  }
  rivets(chest, Array.from({ length: 9 }, (_, i) => { const an = -0.9 + (i / 8) * 1.8; return [Math.sin(an) * 2.2, 3.35, 0.05 + Math.cos(an) * 1.72]; }), 0.07);
  R.setPose = (P) => applyPose(R, P);
  R.setGlow = ({ eyes = 0, heart = 0, engines = 0, lids = 0 } = {}) => {
    for (const m of R.mats.eyes) m.uniforms.uGlow.value = eyes;
    R.mats.heart.uniforms.uGlow.value = heart * 1.6; R.mats.heartGlass.uniforms.uGlow.value = heart * 0.55;
    for (const e of R.engines) e.mat.uniforms.uGlow.value = engines;
    // lids: 0 closed (covering), 1 open (slid up under the brow)
    for (const l of R.lids) { l.position.y = lids * 0.62; l.position.z = 0.12 - lids * 0.1; l.visible = lids < 0.97; }
  };
  // grow the moss, plants and trees in the kneeling pose
  R.setPose(POSES.kneel); root.updateMatrixWorld(true);
  growPlants(R, rng);
  root.updateMatrixWorld(true);
  root.traverse((o) => { if (o.isMesh && o.material.uniforms?.uKneelM) o.material.uniforms.uKneelM.value.copy(o.matrixWorld); });
  R.setGlow({});
  return R;
}

// ---------------------------------------------------------------------------
// Poses. Angles in radians. Feet are world targets (ankle position) solved by IK.
export const POSES = {
  kneel: {
    px: 0.25, py: 4.05, pz: 0, pPitch: 0.14, pYaw: 0, pRoll: 0.02,
    wPitch: 0.32, wYaw: 0.06, wRoll: 0.03, hPitch: 0.42, hYaw: -0.1, hRoll: 0.05,
    aLx: -0.52, aLz: 0.16, aLy: 0, eL: -0.86, wrL: 0.35, cL: 0.55,
    aRx: -0.16, aRz: 0.2, aRy: 0, eR: -0.2, wrR: 0.2, cR: 0.9,
    fLx: 1.95, fLy: ANKLE, fLz: 2.85, fLp: 0, fLyaw: 0.12, kLout: 0.25,
    fRx: -1.75, fRy: 0.85, fRz: -3.1, fRp: 1.0, fRyaw: -0.05, kRout: 0.1, kRdown: 1,
  },
  stand: {
    px: 0, py: 6.95, pz: 0, pPitch: 0, pYaw: 0, pRoll: 0,
    wPitch: 0.02, wYaw: 0, wRoll: 0, hPitch: 0.06, hYaw: 0, hRoll: 0,
    aLx: 0.02, aLz: 0.2, aLy: 0, eL: -0.2, wrL: 0.05, cL: 0.4,
    aRx: 0.02, aRz: 0.2, aRy: 0, eR: -0.2, wrR: 0.05, cR: 0.4,
    fLx: 1.9, fLy: ANKLE, fLz: 0.15, fLp: 0, fLyaw: 0.16, kLout: 0.2,
    fRx: -1.9, fRy: ANKLE, fRz: -0.15, fRp: 0, fRyaw: -0.16, kRout: 0.2, kRdown: 0,
  },
};
export function mixPose(a, b, t) { const o = {}; for (const k in a) o[k] = lerp(a[k], b[k] ?? a[k], t); return o; }
export function pose(base, over) { return { ...base, ...over }; }

const _q = new THREE.Quaternion(), _m = new THREE.Matrix4();
function aimQuat(yAxis, zHint) {
  const y = yAxis.clone().normalize();
  const z = zHint.clone().addScaledVector(y, -zHint.dot(y)); if (z.lengthSq() < 1e-6) z.set(1, 0, 0).addScaledVector(y, -y.x); z.normalize();
  const x = new THREE.Vector3().crossVectors(y, z);
  return new THREE.Quaternion().setFromRotationMatrix(_m.makeBasis(x, y, z));
}
function applyPose(R, P) {
  const j = R.j;
  j.pelvis.position.set(P.px, P.py, P.pz); j.pelvis.rotation.set(P.pPitch, P.pYaw, P.pRoll);
  j.chest.rotation.set(P.wPitch, P.wYaw, P.wRoll);
  j.neck.rotation.set(P.hPitch * 0.35, P.hYaw * 0.4, 0);
  j.head.rotation.set(P.hPitch * 0.65, P.hYaw * 0.6, P.hRoll);
  for (const k of ['L', 'R']) {
    const a = R.arms[k], s = a.s;
    a.sh.rotation.set(P['a' + k + 'x'], P['a' + k + 'y'] * s, P['a' + k + 'z'] * s);
    a.el.rotation.set(P['e' + k], 0, 0);
    a.wr.rotation.set(P['wr' + k], 0, 0);
    const c = P['c' + k];
    a.fingers.forEach((f, i) => { f.rotation.x = -(i % 2 ? 1.2 : 0.9) * c; });
    a.th.rotation.x = -0.5 * c;
  }
  // legs: two-bone IK in root space
  const pq = j.pelvis.quaternion.clone().setFromEuler(j.pelvis.rotation);
  for (const k of ['L', 'R']) {
    const leg = R.legs[k], s = leg.s;
    const H = leg.hip.position.clone().applyQuaternion(pq).add(j.pelvis.position);
    const A = new THREE.Vector3(P['f' + k + 'x'], P['f' + k + 'y'], P['f' + k + 'z']);
    const dir = A.clone().sub(H); let d = dir.length(); dir.normalize();
    d = Math.min(d, L1 + L2 - 0.02);
    const fwd = new THREE.Vector3(s * P['k' + k + 'out'], k === 'R' ? -(P.kRdown || 0) * 0.9 : 0, 1).applyQuaternion(new THREE.Quaternion().setFromEuler(new THREE.Euler(0, P.pYaw, 0)));
    const perp = fwd.clone().addScaledVector(dir, -fwd.dot(dir)).normalize();
    const ca = clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1), sa = Math.sqrt(1 - ca * ca);
    const K = H.clone().addScaledVector(dir, ca * L1).addScaledVector(perp, sa * L1);
    const A2 = H.clone().addScaledVector(dir, d);
    const qT = aimQuat(H.clone().sub(K), perp);
    leg.hip.quaternion.copy(pq.clone().invert().multiply(qT));
    const qS = aimQuat(K.clone().sub(A2), perp);
    leg.knee.quaternion.copy(qT.clone().invert().multiply(qS));
    const qF = new THREE.Quaternion().setFromEuler(new THREE.Euler(P['f' + k + 'p'], P['f' + k + 'yaw'], 0, 'YXZ'));
    leg.foot.quaternion.copy(qS.clone().invert().multiply(qF));
  }
}

// ---------------------------------------------------------------------------
// Overgrowth: moss cushions, grass, wildflowers and two trees, placed on whatever
// faced the sky while the giant knelt.
function growPlants(R, rng) {
  const up = new THREE.Vector3(0, 1, 0);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3(), pnt = new THREE.Vector3();
  const targets = R.meshes.filter((m) => m.userData.moss > 0);
  const mossId = nextId(), grassId = mossId; R.plants = [];
  for (const m of targets) {
    const g = m.geometry; const pos = g.attributes.position; const idx = g.index;
    const tri = idx ? idx.count / 3 : pos.count / 3;
    const nm = new THREE.Matrix3().getNormalMatrix(m.matrixWorld);
    const invRot = new THREE.Quaternion().setFromRotationMatrix(m.matrixWorld).invert();
    const localUp = up.clone().applyQuaternion(invRot);
    // collect sky-facing triangles with area
    const cand = []; let total = 0;
    for (let t = 0; t < tri; t++) {
      const i0 = idx ? idx.getX(t * 3) : t * 3, i1 = idx ? idx.getX(t * 3 + 1) : t * 3 + 1, i2 = idx ? idx.getX(t * 3 + 2) : t * 3 + 2;
      a.fromBufferAttribute(pos, i0); b.fromBufferAttribute(pos, i1); c.fromBufferAttribute(pos, i2);
      n.crossVectors(b.clone().sub(a), c.clone().sub(a)); const area = n.length() * 0.5; if (area < 1e-5) continue;
      n.normalize(); const wy = n.clone().applyMatrix3(nm).normalize().y;
      if (wy > 0.5) { total += area * (wy - 0.3); cand.push([i0, i1, i2, total, n.clone()]); }
    }
    if (!cand.length) continue;
    const count = Math.round(clamp(total * 1.7 * m.userData.moss, 0, 46));
    const mossG = [], grassG = [], flowers = [];
    for (let q = 0; q < count; q++) {
      const r = rng() * total; let lo = 0, hi = cand.length - 1;
      while (lo < hi) { const mid = (lo + hi) >> 1; if (cand[mid][3] < r) lo = mid + 1; else hi = mid; }
      const T = cand[lo]; let u = rng(), v = rng(); if (u + v > 1) { u = 1 - u; v = 1 - v; }
      a.fromBufferAttribute(pos, T[0]); b.fromBufferAttribute(pos, T[1]); c.fromBufferAttribute(pos, T[2]);
      pnt.copy(a).addScaledVector(b.clone().sub(a), u).addScaledVector(c.clone().sub(a), v);
      const rad = rng.range(0.22, 0.6) * (rng() < 0.15 ? 1.5 : 1);
      const cl = lumpy(rad, 3, 0.13, 2.2, rng.int(0, 999), [1.25, 0.6, 1.25]);
      const qUp = new THREE.Quaternion().setFromUnitVectors(up, localUp.clone().lerp(T[4], 0.45).normalize());
      cl.applyQuaternion(qUp); cl.translate(pnt.x, pnt.y, pnt.z); mossG.push(cl);
      // grass tuft
      if (rng() < 0.55) {
        const nb = rng.int(3, 6);
        for (let i = 0; i < nb; i++) {
          const h = rng.range(0.35, 0.9), lean = rng.range(0.1, 0.5), an = rng() * 6.283;
          const bl = new THREE.ConeGeometry(0.05, h, 3, 2); bl.translate(0, h / 2, 0);
          const bp = bl.attributes.position; for (let z = 0; z < bp.count; z++) { const yy = bp.getY(z) / h; bp.setX(z, bp.getX(z) + yy * yy * lean * h); }
          bl.rotateY(an); bl.translate(rng.gauss() * rad * 0.5, rad * 0.3, rng.gauss() * rad * 0.5);
          bl.applyQuaternion(qUp); bl.translate(pnt.x, pnt.y, pnt.z); bl.computeVertexNormals(); grassG.push(bl);
        }
      }
      if (rng() < 0.5) {
        const nf = rng.int(1, 4);
        for (let i = 0; i < nf; i++) {
          const fp = new THREE.Vector3(rng.gauss() * rad, rad * 0.55 + rng.range(0.05, 0.3), rng.gauss() * rad).applyQuaternion(qUp).add(pnt);
          flowers.push([fp, rng.pick([COL.flowerW, COL.flowerW, COL.flowerY, COL.flowerP])]);
        }
      }
    }
    if (mossG.length) {
      const mm = new THREE.Mesh(mergeGeometries(mossG.map(strip)), celMaterial(COL.moss, { foliage: true, id: mossId, line: 0 }));
      m.add(mm); R.plants.push(mm);
    }
    if (grassG.length) {
      const gm = new THREE.Mesh(mergeGeometries(grassG.map(strip)), celMaterial(COL.leaf2, { foliage: true, id: grassId, line: 0, double: true }));
      m.add(gm); R.plants.push(gm);
    }
    const byCol = {};
    for (const [fp, col] of flowers) { const fg = new THREE.IcosahedronGeometry(0.085, 0); fg.translate(fp.x, fp.y, fp.z); (byCol[col] ||= []).push(fg); }
    for (const col in byCol) { const fm = new THREE.Mesh(mergeGeometries(byCol[col].map(strip)), celMaterial(col, { foliage: true, line: 0 })); m.add(fm); R.plants.push(fm); }
  }
  // --- trees --------------------------------------------------------------
  const treeAt = (parent, localPos, h, lean, seedT, big) => {
    const tr = makeRng(seedT);
    const invRot = new THREE.Quaternion().setFromRotationMatrix(parent.matrixWorld).invert();
    const g = new THREE.Group(); g.position.copy(localPos); g.quaternion.copy(invRot); parent.add(g);
    const pts = [V(0, -0.3, 0), V(lean * 0.25, h * 0.3, 0.1), V(lean * 0.8, h * 0.62, -0.1), V(lean * 1.2, h, 0.05)];
    const trunk = new THREE.Mesh(tube(pts, big ? 0.34 : 0.2, big ? 0.1 : 0.06, 14, 7), celMaterial(COL.bark, { foliage: true, line: 1 }));
    g.add(trunk);
    const brG = [];
    const nb = big ? 4 : 2; const clumps = [];
    for (let i = 0; i < nb; i++) {
      const t0 = 0.45 + 0.5 * (i / nb); const base = new THREE.CatmullRomCurve3(pts).getPointAt(t0);
      const an = tr() * 6.283; const len = h * tr.range(0.28, 0.5);
      const end = base.clone().add(V(Math.cos(an) * len, len * tr.range(0.25, 0.6), Math.sin(an) * len * 0.8));
      brG.push(tube([base, base.clone().lerp(end, 0.5).add(V(0, len * 0.12, 0)), end], big ? 0.12 : 0.07, 0.03, 8, 5));
      clumps.push(end);
    }
    clumps.push(new THREE.CatmullRomCurve3(pts).getPointAt(1));
    if (brG.length) g.add(new THREE.Mesh(mergeGeometries(brG.map(strip)), celMaterial(COL.bark, { foliage: true, id: trunk.material.uniforms.uId.value, line: 0 })));
    const fol = []; const fol2 = [];
    for (const cpos of clumps) {
      const nL = big ? 4 : 3;
      for (let i = 0; i < nL; i++) {
        const rr = h * tr.range(0.16, 0.27);
        const lg = lumpy(rr, 4, 0.17, 2.6, tr.int(0, 999), [1.2, 0.8, 1.1]);
        lg.translate(cpos.x + tr.gauss() * rr * 0.9, cpos.y + tr.gauss() * rr * 0.4 + rr * 0.2, cpos.z + tr.gauss() * rr * 0.8);
        (i % 3 === 2 ? fol2 : fol).push(lg);
      }
    }
    const fid = nextId();
    g.add(new THREE.Mesh(mergeGeometries(fol.map(strip)), celMaterial(COL.leaf, { foliage: true, id: fid, line: 0 })));
    if (fol2.length) g.add(new THREE.Mesh(mergeGeometries(fol2.map(strip)), celMaterial(COL.leaf2, { foliage: true, id: fid, line: 0 })));
    R.plants.push(g);
    return g;
  };
  R.trees = [
    treeAt(R.arms.L.sh, V(0.9, 1.55, -0.3), 4.6, 0.7, 11, true),
    treeAt(R.j.chest, V(-0.9, 3.6, -2.0), 3.0, -0.6, 23, false),
    treeAt(R.arms.R.sh, V(-1.2, 1.3, 0.5), 1.7, -0.3, 37, false),
  ];
}
function strip(g) { const o = g.index ? g.toNonIndexed() : g; o.deleteAttribute('uv'); if (!o.attributes.normal) o.computeVertexNormals(); return o; }
