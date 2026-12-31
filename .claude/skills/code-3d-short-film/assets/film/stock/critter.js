/* CRITTER: an upright cartoon animal in clothes that can play almost anybody. It carries the acting, so it is built for close-ups.
     import { makeCritter, moodAt } from './stock/critter.js';
     const fox = makeCritter({ species: 'fox', outfit: 'sweater', color: 0x2f6f62, scarf: 0xe0b040, holds: 'lantern' });
     const way = fox.walk([[-4, 0, 0], [0, 0, 1], [3, 0, 0]], K([[0, 0], [5, 7]]), { t1: 5 });   // path, metres along it at time t
     in animate(t):  fox.act(t, { ...way(t), mood: moodAt([[0, 'neutral'], [2, 'scared'], [4, 'happy']], t), lookAt: [3, .7, 2] });
   It faces +x, its origin is on the ground between its feet, 1 unit = height of the child. +z is its right hand.
   Every pose is a pure function of the arguments: any t, in any order. Always pass t (breath, blink and ears live on it).

   makeCritter(o), all optional:
     species 'sheep' | 'rabbit' | 'fox' | 'cat' | 'dog' | 'bear' | 'panda' | 'mouse' | 'pig' | 'robot'
     age     'child' | 'adult' | 'elder' | 'toddler'      size: 1 (multiplies the height)      build: 1 (0.85 thin .. 1.25 stout)
     detail  1 close-ups, 0 background (20-45 k triangles instead of 60-440 k)
     coat    'wool' | 'fur'    fur: 1 (length of the fur)    colors: { coat, face, muzzle, ear, inner, nose, brow, eye, hand, foot, arm, leg, belly, tail, tip, horn }
     marks   more patches on the head: [{ c: colour, p: [x, y, z], r: [rx, ry, rz], soft: .2, side: 0 both | 1 right | -1 left }]   skull = radius 1, +x is the face; false: none, not even those of the species
     outfit  'jacket' | 'sweater' | 'overalls' | 'tunic' | 'raincoat' | 'apron' | 'cape' | 'bare', or { type, color, color2, trim, pants, shoes, knots }
     color, color2, trim, pants, shoes (false = bare paws), knots (jacket with silk knots)   the same colours without the object
     scarf, bell, bow, cape, glasses, beard, flower: true or a colour       horns: 0 none .. 1.6 (0 also for sheep)
     hat     'beanie' | 'straw' | 'cap' | 'top' | 'wizard' | 'crown' | 'chef', or { type, color, color2 }
     holds   'lantern' | any Object3D (origin in the palm, +y up, +x forwards) | { object, how: 'up' | 'hang' | 'both', glow: { color, i, range, group, y } }
     lantern { style: 'storm' | 'paper', color, glow: colour of the light, i: 1, range: 3, group: 0 }
     parent  world */
import { THREE, V3, M4, PI, TAU, DEG, clamp, mix, smooth, hash, mulberry, world, patch, mesh, actor, Builder, setMat, setActorMat, col, U, NOISE, T,
  softBox, cyl, ball, tube, lathe, lick, lamp, power, BEFORE_CAMERA } from '../kit/core.js';

const GOLDEN = PI * (3 - Math.sqrt(5)), GOLD = 0xf0b040, NO = {};
const pick = (list, k, what) => { if (!Object.hasOwn(list, k)) throw new Error(`makeCritter: no ${what} '${k}'. There are: ${Object.keys(list).join(', ')}`); return list[k]; };

/* ================= who there is =================
   skull: axes and bumps [x, y, z, width, height] (z counts for both sides); eye: y, z, size; nose: kind, width, height; mouth: height, scale, curl of the lip.
   ear: shape, len, w width, at [x, y, z], out (degrees from straight up to sideways), face (turned outwards), limp (how much it flies) */
export const SPECIES = {
  sheep: { coat: 'wool', fur: 0, colors: { coat: 0xfff1de, face: 0xfdcdc2, muzzle: 0xffe4d7, ear: 0xf7d3b4, inner: 0xea7f76, nose: 0xe5736a, brow: 0x7a4526, hand: 0xf6c4a4, horn: 0xf2cf94 },
    skull: { axes: [.97, .94, 1.07], bumps: [[.90, -.40, 0, .13, .17], [.70, -.42, .62, .15, .075], [.75, -.75, 0, .08, .05]] },
    ear: { shape: 'leaf', len: 1.03, w: .27, at: [-.10, .22, .97], out: 114, face: 0, limp: 1, droop: .26 }, nose: ['heart', .125, .080], horns: 1, tail: 'puff', blush: .6 },
  rabbit: { coat: 'fur', fur: 1, colors: { coat: 0xe9dccb, face: 0xe9dccb, muzzle: 0xfffaf2, ear: 0xe4d4c0, inner: 0xf6bfb6, nose: 0xe8857f, brow: 0xa58a70, hand: 0xf6ede0,
    belly: 0xfffaf2, tip: 0xc9b295 },
    skull: { free: 0.4, axes: [.96, .99, 1.0], bumps: [[.93, -.40, 0, .10, .12], [.90, -.46, .22, .035, .07], [.62, -.52, .66, .15, .11]] },
    ear: { shape: 'long', len: 1.55, w: .27, at: [-.12, .74, .36], out: 13, face: 12, limp: .9 }, nose: ['small', .085, .062], teeth: 1, whiskers: 1, tail: 'puff', blush: .45,
    marks: [['muzzle', [.80, -.62, 0], [.62, .36, .56], .25], ['muzzle', [.95, .05, .44], [.35, .40, .36], .3]] },
  fox: { coat: 'fur', fur: 1.1, colors: { coat: 0xe07a2c, face: 0xe07a2c, muzzle: 0xfff4e6, ear: 0xd96f26, inner: 0xf3d9c0, nose: 0x1a1216, brow: 0x6a2c14, hand: 0x3a2220,
    arm: 0xe07a2c, foot: 0x3a2220, leg: 0x6a3a26, belly: 0xfff4e6, tip: 0x2c1a1a, tail: 0xe07a2c, eye: 0xa85a14 },
    skull: { free: 0.8, axes: [.94, .87, 1.10], bumps: [[.95, -.34, 0, .070, .36], [.88, -.42, 0, .16, .12], [.18, -.42, .92, .10, .24]] },
    ear: { shape: 'point', len: .98, w: .42, at: [-.06, .60, .56], out: 20, face: 24, limp: .35, tip: .56 }, nose: ['ball', .105, .078], mouth: [-.50, .95, 1], tail: 'brush', blush: .25,
    marks: [['muzzle', [.62, -.72, .62], [.86, .50, .58], .10], ['muzzle', [1.2, -.62, 0], [.62, .30, .50], .12], ['muzzle', [.70, -.92, 0], [.80, .36, .62], .12], ['muzzle', [.92, .345, .36], [.3, .10, .15], .35]] },
  cat: { coat: 'fur', fur: .8, colors: { coat: 0x8d8f9c, face: 0x8d8f9c, muzzle: 0xfafafc, ear: 0x7f818f, inner: 0xf6c2bc, nose: 0xe58a88, brow: 0x3c3d48, hand: 0xfafafc,
    foot: 0xfafafc, belly: 0xfafafc, tip: 0x5c5e6b, tail: 0x8d8f9c, eye: 0x5f9a34 },
    skull: { free: 0.5, axes: [.95, .90, 1.10], bumps: [[.93, -.42, .15, .030, .10], [.95, -.30, 0, .06, .07], [.55, -.45, .72, .13, .09]] },
    ear: { shape: 'point', len: .74, w: .42, at: [-.02, .62, .56], out: 22, face: 14, limp: .25 }, nose: ['small', .080, .055], mouth: [-.50, .85, 1.9], whiskers: 1.3, tail: 'long',
      blush: .3, eye: { size: 1.06 },
    marks: [['muzzle', [1.0, -.64, 0], [.52, .36, .46], .12], ['muzzle', [1.02, -.18, 0], [.3, .42, .10], .25],
      ['tip', [.62, .82, 0], [.34, .34, .050], .3], ['tip', [.62, .78, .21], [.32, .26, .042], .3], ['tip', [.28, -.12, 1.02], [.34, .055, .3], .3], ['tip', [.26, -.36, 1.02], [.30, .050, .3], .3]] },
  dog: { coat: 'fur', fur: .9, colors: { coat: 0xd9a566, face: 0xd9a566, muzzle: 0xfff3e0, ear: 0x7a4524, inner: 0xc98a72, nose: 0x1c1214, brow: 0x6b3d1e, hand: 0xfff3e0,
    foot: 0xfff3e0, belly: 0xfff3e0, tail: 0xd9a566, tip: 0xfff3e0, eye: 0x7a3c14 },
    skull: { free: 0.7, axes: [.95, .92, 1.05], bumps: [[.93, -.40, 0, .12, .33], [.90, -.50, .24, .05, .10], [.66, -.55, .55, .12, .06]] },
    ear: { shape: 'flap', len: 1.16, w: .36, at: [-.06, .56, .62], out: 122, face: 52, limp: .8, droop: .42 }, nose: ['ball', .165, .115], mouth: [-.56, 1.08, 1.15], tail: 'curl', blush: .25,
    marks: [['muzzle', [1.08, -.56, 0], [.62, .42, .52], .12], ['muzzle', [.90, .30, 0], [.6, .70, .13], .2], ['ear', [.80, .10, .50], [.55, .46, .34], .14, 1]] },
  bear: { coat: 'fur', fur: 1.15, colors: { coat: 0x8a5632, face: 0x8a5632, muzzle: 0xe6c294, ear: 0x7c4c2c, inner: 0xd9a57c, nose: 0x1e1210, brow: 0x3f2212, hand: 0x7a4a2a,
    belly: 0xd9ae80, tip: 0x8a5632, eye: 0x5e2c10 },
    skull: { free: 0.6, axes: [.96, .95, 1.10], bumps: [[.93, -.42, 0, .10, .24], [.55, -.50, .72, .16, .07]] },
    ear: { shape: 'round', len: .56, w: .31, at: [-.02, .68, .70], out: 40, face: 8, limp: .12 }, nose: ['ball', .150, .100], mouth: [-.56, .92, 1], tail: 'nub', blush: .25, eye: { size: .90 },
    marks: [['muzzle', [1.10, -.52, 0], [.50, .40, .46], .14]] },
  panda: { coat: 'fur', fur: 1.15, colors: { coat: 0xfbf7ee, face: 0xfbf7ee, muzzle: 0xffffff, ear: 0x1d1a20, inner: 0x3c3640, nose: 0x17131a, brow: 0x17131a, hand: 0x1d1a20,
    arm: 0x1d1a20, leg: 0x1d1a20, foot: 0x1d1a20, belly: 0xfbf7ee, tip: 0x1d1a20, tail: 0xfbf7ee, eye: 0x6a3a18 },
    skull: { free: 0.5, axes: [.96, .93, 1.14], bumps: [[.93, -.42, 0, .10, .18], [.55, -.52, .74, .17, .12]] },
    ear: { shape: 'round', len: .56, w: .32, at: [-.04, .66, .74], out: 42, face: 6, limp: .12 }, nose: ['ball', .125, .080], mouth: [-.53, .9, 1], tail: 'nub', blush: .35, eye: { size: .84 },
    marks: [['tip', [.86, .02, .50], [.60, .40, .27], .10], ['tip', [.80, -.20, .64], [.50, .30, .20], .12]] },
  mouse: { coat: 'fur', fur: .6, colors: { coat: 0xa9a3ad, face: 0xa9a3ad, muzzle: 0xf3ecec, ear: 0x9a949f, inner: 0xf6bdb8, nose: 0xea8688, brow: 0x5f5866, hand: 0xf3bdb2,
    foot: 0xf3bdb2, belly: 0xf3ecec, tail: 0xe9a9a2, tip: 0xa9a3ad },
    skull: { free: 0.7, axes: [.95, .92, 1.0], bumps: [[.95, -.36, 0, .055, .34], [.88, -.42, 0, .15, .12], [.62, -.50, .60, .12, .07]] },
    ear: { shape: 'round', len: 1.12, w: .60, at: [-.16, .54, .66], out: 38, face: 4, limp: .25 }, nose: ['ball', .092, .085], mouth: [-.53, .80, 1.1], whiskers: 1, teeth: .8,
      tail: 'string', blush: .5, eye: { size: .96 },
    marks: [['muzzle', [1.0, -.70, 0], [.70, .36, .50], .2]] },
  pig: { coat: 'fur', fur: .22, colors: { coat: 0xfac2ba, face: 0xfac2ba, muzzle: 0xffd6cc, ear: 0xf6b2aa, inner: 0xe88c88, nose: 0xf2a69e, brow: 0x9c5550, hand: 0xf6b2aa,
    foot: 0xc77a78, belly: 0xfcd0ca, tail: 0xf0a29f, tip: 0xf0a29f },
    skull: { free: 0.5, axes: [.96, .93, 1.12], bumps: [[.95, -.30, 0, .06, .12], [.62, -.50, .66, .17, .12], [.72, -.78, 0, .10, .06]] },
    ear: { shape: 'fold', len: .86, w: .36, at: [.05, .64, .62], out: 34, face: 10, limp: .4 }, nose: ['snout', .30, .215], mouth: [-.63, .95, .5], tail: 'corkscrew', blush: .6,
      eye: { y: .03, size: .92 }, marks: [] },
  robot: { coat: 'metal', fur: 0, colors: { coat: 0xdfe6e4, face: 0x0c1a22, ear: 0xe8843a, inner: 0xffb45a, hand: 0x59656c, foot: 0x59656c, eye: 0x6ff0e0, belly: 0xe8843a,
    tip: 0xe8843a, brow: 0x6ff0e0, nose: 0x59656c, muzzle: 0xdfe6e4 }, skull: { axes: [.96, .80, 1.08], bumps: [] }, tail: null, blush: 0 } };
const EAR0 = { leaf: 1, long: 1, point: 1, flap: 1, round: 1, fold: 1 };

/* S height, hip, neck (heights), R radius of the head, W width, eye, lid: how far the eyes hang */
export const AGES = {
  child: { S: 1, hip: .235, neck: .545, R: .205, W: 1, eye: 1, horn: 1, lid: 0 }, adult: { S: 1.32, hip: .295, neck: .72, R: .186, W: 1.05, eye: .91, horn: 1.3, lid: 0 },
  elder: { S: 1.26, hip: .255, neck: .63, R: .190, W: 1.11, eye: .84, horn: 1.6, lid: .10 }, toddler: { S: .67, hip: .185, neck: .46, R: .230, W: 1, eye: 1.06, horn: 0, lid: 0 } };
const OUTFITS = {
  jacket: { color: 0xb8322a, color2: 0xffc850, trim: 0xfff4e4, pants: 0x22315e, shoes: 0x2a1a22, cloth: 'quilt' },
    sweater: { color: 0x2f6f62, color2: 0xf4e4c4, trim: null, pants: 0x4a3a34, shoes: 0x6a3a20, cloth: 'knit' },
  overalls: { color: 0x3d5f94, color2: 0xf2e2c8, trim: 0xc8503c, pants: 0x3d5f94, shoes: 0x7a4a26, cloth: 'denim' },
    tunic: { color: 0x5e7a3e, color2: 0x6a3f1e, trim: 0xe8cf9a, pants: 0x4a3a2c, shoes: 0x5a3418, cloth: 'felt' },
  raincoat: { color: 0xf2b81e, color2: 0xfff0c0, trim: null, pants: 0x2f4666, shoes: 0xd23b2a, cloth: 'rain' },
    apron: { color: 0xdfe8ee, color2: 0x6f96b8, trim: 0xfffaf0, pants: 0x3a4456, shoes: 0x5a3a28, cloth: 'felt' },
  cape: { color: 0x5e7a3e, color2: 0x6a3f1e, trim: 0xe8cf9a, pants: 0x4a3a2c, shoes: 0x5a3418, cloth: 'felt', cape: 0xa82a30 }, bare: { cloth: null, shoes: false } };
const HATS = { beanie: [0xc8503c, 0xf4e4c4], straw: [0xe8c678, 0xb8322a], cap: [0x2f6fb0, 0xf4f0e4], top: [0x1d1a24, 0xb8322a], wizard: [0x3a3478, 0xffc850],
  crown: [0xf0b040, 0xc02a3a], chef: [0xfdfaf4, 0xfdfaf4] };

/* ================= moods =================
   Presets of the pose arguments; act({ mood: 'happy' }) or a blend { scared: .7, brave: .3 }. What is missing to 1 is neutral. */
const MOOD0 = { smile: .55, o: 0, open: 0, wobble: 0, brow: 0, browUp: 0, lid: 0, wide: 0, lookX: 0, lookY: 0, headPitch: 0, headRoll: 0, lean: 0, crouch: 0, shiver: 0, ears: 0,
  liftL: 0, liftR: 0, bounce: 0 };
export const MOODS = {
  neutral: {}, happy: { smile: 1, open: .55, browUp: .5, headPitch: .07, ears: .5, bounce: .5, liftL: .12, liftR: .12 },
  scared: { smile: 0, wobble: 1, brow: -1, crouch: .35, shiver: 1, ears: -1, headPitch: -.10, wide: .8, liftL: .34, liftR: .34, lean: -.06 },
    brave: { smile: .62, brow: .9, headPitch: .08, ears: .4, lean: -.04, liftL: .05 },
  sad: { smile: -.75, brow: -.85, lid: .26, headPitch: -.20, ears: -.75, crouch: .12, lookY: -.45, lean: .05 },
    surprised: { smile: .1, o: .9, browUp: 1, wide: 1, ears: 1, headPitch: .06, lean: -.10, liftL: .32, liftR: .32 },
  sleepy: { smile: .2, lid: .62, brow: -.15, headPitch: -.20, headRoll: .16, ears: -.45, crouch: .06, lookY: -.3 },
    angry: { smile: -.8, brow: 1.3, lid: .24, headPitch: -.10, ears: -.6, lean: .10, liftL: .14, liftR: .14 } };
const moodOf = m => {
  const w = typeof m === 'string' ? { [m]: 1 } : m ?? NO, r = { ...MOOD0 };
  for (const k in w) { const q = pick(MOODS, k, 'mood'); for (const j in q) r[j] += (q[j] - MOOD0[j]) * w[k]; }
  return r;
};
/* The mood at time t from a list of cues: moodAt([[0, 'neutral'], [3, 'scared'], [6, 'brave']], t, fade = .35) -> weights for act({ mood }) */
export function moodAt(cues, t, fade = .35) {
  const r = {}; let i = 0; while (i < cues.length - 1 && t >= cues[i + 1][0]) i++;
  const k = i ? smooth(0, fade, t - cues[i][0]) : 1; for (const [j, w] of [[i - 1, 1 - k], [i, k]]) if (w > 0) { const m = cues[j][1];
    for (const [n, v] of Object.entries(typeof m === 'string' ? { [m]: 1 } : m)) r[n] = (r[n] ?? 0) + v * w; }
  return r;
}

/* ================= walking =================
   Way for one cycle (two steps) of a child: a walk .48, a run 1.4. Feet stay where they stand if the phase comes from the way. */
export const STRIDE = { walk: .48, run: 1.4 };
const curveOf = c => Array.isArray(c) ? new THREE.CatmullRomCurve3(c.map(p => p.isVector3 ? p : V3(...p)), false, 'centripetal') : c;
const angDiff = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b));
/* Where somebody is who has gone s units along a curve (THREE.Curve or list of points), at an even pace.
   o: { stride: 1.4 (take critter.STRIDE, or critter.strideOf(gait)), gait: 1 run .. 0 walk, phase: 0 } -> { at, heading, turn, run, runAmt, gait } for act() or set() */
export function walkAlong(curve, s, o = NO) {
  const c = curveOf(curve), L = c.getLength(), h = Math.min(.25, L * .1), dir = x => { const d = c.getTangentAt(clamp(x / L, 0, 1)); return Math.atan2(-d.z, d.x); },
    p = c.getPointAt(clamp(s / L, 0, 1)), gait = o.gait ?? 1;
  return { at: [p.x, p.y, p.z], heading: dir(s), turn: angDiff(dir(s + h), dir(s - h)) / (2 * h) * .5, run: s / (o.stride ?? mix(STRIDE.walk, STRIDE.run, gait)) + (o.phase ?? 0), runAmt: 1, gait };
}

/* ================= materials =================
   The light of up to three held lanterns shines softly through wool, ears and cheeks: known to all critter materials (HL place, HC colour). */
const HL = { uHL: { value: [V3(0, -50, 0), V3(0, -50, 0), V3(0, -50, 0)] }, uHC: { value: [V3(), V3(), V3()] } };
const GLOW = `uniform vec3 uHL[3],uHC[3]; vec3 heroGlow(vec3 n){ vec3 s=vec3(0.); for(int i=0;i<3;i++){ vec3 L=(viewMatrix*vec4(uHL[i],1.)).xyz+vViewPosition; float q=dot(L,L); L/=sqrt(q); float w=clamp((dot(n,L)+.75)/1.75,0.,1.); s+=uHC[i]*w*w/(.20+q); } return s; }`;
const own = (m, key) => { actor(m); m.customProgramCacheKey = () => 'critter_' + key; return m; };          // all critters share the programs
const cache = new Map(), once = (k, f) => { if (!cache.has(k)) cache.set(k, f()); return cache.get(k); };
const RIM = `float rim=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),2.5);`;

/* Curls: rosettes of rounded strands. The relief is measured on the curl itself, so it stays smooth in a close-up. */
const woolMat = c => once('wool' + c, () => own(patch(new THREE.MeshStandardMaterial({ color: c, roughness: .92, envMapIntensity: .6 }), { key: 'wool', uniforms: HL,
  vp: `varying vec3 vO; flat varying float vSeed; flat varying mat3 vM;`,
  v: `vO=position; vSeed=fract(sin(dot(instanceMatrix[3].xyz,vec3(412.9,278.2,137.7)))*437.5); vM=normalMatrix*mat3(instanceMatrix); vM[0]=normalize(vM[0]); vM[1]=normalize(vM[1]); vM[2]=normalize(vM[2]);
    { float th=acos(clamp(position.y,-1.,1.)),ph=atan(position.z,position.x)/6.28318; float s=abs(fract(th*1.35-ph+vSeed)-.5)*2.; transformed*=1.+.075*(1.-s*s*s)-.05+.06*sin(position.x*5.+vSeed*40.)*sin(position.z*6.); }`,
  fp: `varying vec3 vO; flat varying float vSeed; flat varying mat3 vM; ${GLOW}
    float curl(vec3 o,float det,out float sh,out float fib){ o=normalize(o); float th=acos(clamp(o.y,-1.,1.)),ph=atan(o.z,o.x)/6.28318,q=th*1.35-ph+vSeed+.05*sin(o.x*4.+vSeed*20.),f=fract(q),s=abs(f-.5)*2.,al=ph*6.28318*sin(th)*3.+floor(q)*7.;
      fib=n3(vec3(f*7.+al*.5,al*1.5,vSeed*50.)); float fi=n3(vec3(f*30.+al*1.3,al*2.6,vSeed*90.))+.6*n3(vec3(f*57.+al*2.,al*5.,vSeed*70.)); sh=smoothstep(1.,.55,s)*mix(.72,1.,smoothstep(2.0,1.0,th)); return .105*sqrt(max(0.,1.-s*s*.93))+det*(.034*fib+.019*fi); }`,
  f: { color_fragment: `{ float sh,fib; curl(vO,1.,sh,fib); vec3 c=diffuseColor.rgb*(.86+.16*fib)*mix(vec3(.80,.63,.52),vec3(1.),sh); c*=.95+.08*vSeed; c*=.93+.13*n3(vO*34.+vSeed*9.); diffuseColor.rgb=c; }`,
    normal_fragment_maps: `{ vec3 o=normalize(vO),t=normalize(cross(o,abs(o.y)<.8?vec3(0.,1.,0.):vec3(1.,0.,0.))),b=cross(o,t); float px=length(fwidth(vO)),e=max(.012,px*.7),det=clamp(1.3-px*9.,0.,1.),x,y,h0=curl(o,det,x,y),h1=curl(o+t*e,det,x,y),h2=curl(o+b*e,det,x,y);
      normal=normalize(normal-(vM*t*clamp((h1-h0)/e,-1.2,1.2)+vM*b*clamp((h2-h0)/e,-1.2,1.2))*.85); }`,
    emissivemap_fragment: `{ ${RIM} totalEmissiveRadiance+=diffuseColor.rgb*(rim*vec3(.17,.13,.115)+vec3(.050,.034,.029)+heroGlow(normal)*vec3(1.,.70,.50)*.5); }` } }), 'wool'));
/* single hairs, coloured per hair */
const hairMat = () => once('hair', () => own(patch(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, side: THREE.DoubleSide, envMapIntensity: .6 }),
  { key: 'hair', uniforms: { ...HL }, fp: GLOW,
  f: { normal_fragment_begin: `normal=normalize(vNormal);`, emissivemap_fragment: `totalEmissiveRadiance+=diffuseColor.rgb*(vec3(.05,.04,.035)+heroGlow(normal)*vec3(1.,.62,.42)*.6);` } }), 'hair'));
const matte = () => once('matte', () => own(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .72, side: THREE.DoubleSide, envMapIntensity: .8 }), 'matte'));
const gloss = () => once('gloss', () => own(new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: .34, clearcoat: .6, clearcoatRoughness: .2, side: THREE.DoubleSide,
  envMapIntensity: 1.2 }), 'gloss'));
const gold = () => once('gold', () => own(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .43, metalness: .72, emissive: 0x4a2404, side: THREE.DoubleSide,
  envMapIntensity: 2.6 }), 'gold'));
const lights = () => once('lights', () => own(new THREE.MeshBasicMaterial({ vertexColors: true }), 'lights'));

/* The coat: face skin, fur, ears, paws, tail. Patches (marks) are painted per pixel. The fur is a stack of shells; each pixel of a shell is either a hair or a hole.
   Geometry attributes: color, aF (length of the fur 0..1.5, way along the part 0..1 for bending). */
const MK = 16;
const coatU = o => { const m = o.marks ?? [], pad = f => [...Array(MK)].map((_, i) => f(m[i])), v = x => { const c = col(x); return V3(c.r, c.g, c.b); };
  return { uMkN: { value: Math.min(MK, m.length) }, uMkP: { value: pad(q => new THREE.Vector4(...(q ? q.p : [0, 0, 0]), q?.soft ?? .2)) },
    uMkR: { value: pad(q => new THREE.Vector4(...(q ? q.r : [1, 1, 1]), q?.side ?? 0)) }, uMkC: { value: pad(q => v(q ? q.c : 0)) },
    uLen: { value: o.len ?? .05 }, uShells: { value: o.shells ?? 14 }, uDens: { value: o.dens ?? 34 }, uScl: { value: V3(...(o.scl ?? [1, 1, 1])) },
      uComb: { value: new THREE.Vector4(...(o.comb ?? [0, -1, 0]), o.combFrom ? 1 : 0) }, uLay: { value: o.lay ?? .9 }, uBend: o.bend ?? { value: V3() },
    uMo: o.mo ?? { value: new THREE.Vector4() }, uFa: { value: new THREE.Vector4(...(o.mouth ?? [-.5, 1, 1]), o.teeth ?? 0) }, uFur: { value: o.furry ? 1 : 0 },
      uBl: { value: o.blush ?? 0 }, uMz: { value: v(o.mz ?? 0xffffff) }, uMzA: { value: o.mz === undefined ? 0 : .65 } }; };
const FACE_V = `{ float my=uFa.x+.5,jaw=smoothstep(-.42,-.72,position.y-my)*smoothstep(-.1,.6,position.x)*(1.-smoothstep(.35,.75,abs(position.z))); transformed.y-=jaw*(.13*uMo.z+.05*uMo.y); float sm=max(0.,uMo.x),ck=exp(-(pow(position.y+.33,2.)+pow(abs(position.z)-.55,2.))/.05)*step(0.,position.x); transformed+=normal*ck*.05*sm; transformed.y+=ck*.03*sm; }`;
const COAT_V = `vL=position*uScl; vF=aF.x; vH=0.;
#ifdef SHELL
 vH=(float(gl_InstanceID)+1.)/uShells;
 { vec3 cd=uComb.w>.5?position-uComb.xyz:uComb.xyz; cd-=normal*dot(cd,normal); cd/=length(cd)+1e-3; transformed+=(normal*vH*(1.-.25*uLay*vH)+cd*vH*vH*uLay)*uLen*aF.x/uScl; }
#endif
transformed+=uBend*aF.y*aF.y;`;
const COAT_F = `uniform int uMkN; uniform vec4 uMkP[${MK}],uMkR[${MK}]; uniform vec3 uMkC[${MK}];
  vec3 coat(vec3 p,vec3 c,float j){ for(int i=0;i<${MK};i++){ if(i>=uMkN) break; vec3 q=p; float sd=uMkR[i].w,s=uMkP[i].w; if(sd==0.) q.z=abs(q.z); else q.z*=sd; float d=length((q-uMkP[i].xyz)/uMkR[i].xyz)+j; c=mix(c,uMkC[i],smoothstep(1.+s,1.-s,d)); } return c; }`;
/* the mouth is drawn on the face: smile (mC curve), o (mO), open (mH), wobble */
const MOUTH = `float mW,mH,mO,mC,mL; float line(float t){ float a=abs(t); return mC*(a*a-.45)-mL*sin(3.14159*min(a,1.))*(1.-.35*a)+uMo.w*.020*sin(t*7.3+.5); }
  void mouthSet(vec4 m,float lip){ float sm=max(0.,m.x); mW=.145+.075*sm+.045*max(0.,-m.x)+.065*m.z-.075*m.y+.015*m.w; mH=.25*m.z; mO=.075*m.y; mC=(m.x<0.?.13:.085)*m.x-.055*m.w; mL=.034*lip*(1.-m.y)*(1.-m.z)*(1.-.8*m.w)*(m.x<0.?1.+m.x*.6:1.); }
  float mouthD(vec2 q,out float dep){ float t=q.x/mW,k=clamp(t,-1.,1.),r=sqrt(max(0.,1.-k*k)),b=line(k); float yu=b+mO*r,yl=b-mH*pow(r,1.15)-mO*r; float dv=max(max(q.y-yu,yl-q.y),0.),dz=q.x-k*mW; dep=abs(t)<1.?max(0.,min(yu-q.y,q.y-yl)):0.; float l0=line(k),sl=max(abs(line(k+.03)-l0),abs(l0-line(k-.03)))/(.03*mW)*(1.-smoothstep(.8,1.,abs(t))); return length(vec2(dz,dv/sqrt(1.+sl*sl))); }`;
const coatMat = (o, face, shell) => {
  const m = new THREE.MeshPhysicalMaterial({ color: 0xffffff, vertexColors: true, roughness: o.furry ? .82 : .58, sheen: o.furry ? 0 : .7, sheenRoughness: .45,
    sheenColor: new THREE.Color(0xffc4a4), envMapIntensity: .7 });
  if (shell) m.defines = { ...m.defines, SHELL: 1 };
  return own(patch(m, { key: 'coat', uniforms: { ...HL, ...o.u }, vp: `attribute vec2 aF; uniform vec4 uMo,uFa,uComb; uniform vec3 uScl,uBend; uniform float uLen,uShells,uLay; varying vec3 vL; varying float vF,vH;`, v: COAT_V + (face ? FACE_V : ''),
    fp: `varying vec3 vL; varying float vF,vH; uniform float uDens,uFur,uBl,uMzA; uniform vec4 uMo,uFa; uniform vec3 uMz; float gB; vec3 gT; ${GLOW}${COAT_F}${face ? MOUTH : ''}`,
    f: { color_fragment: `{ vec3 px_=dFdx(vL),py_=dFdy(vL); float fw=length(cross(px_,py_))/max(length(px_),max(length(py_),1e-6))*1.6; gB=0.; gT=vec3(0.); vec3 c=diffuseColor.rgb; float j=(n3(vL*17.)-.5)*.16*uFur;
#ifdef SHELL
      if(vF<.04) discard; vec3 q=mat3(.36,.48,-.8,-.8,.6,0.,.48,.64,.6)*vL*uDens+sin(vL.yzx*vec3(19.,23.,17.)+vL.zxy*31.)*vH*.55,id=floor(q),r=h33(id); float fade=clamp(1.75-fw*uDens*1.35,0.,1.),L=.55+.45*r.x,d=length(fract(q)-(.22+.56*r.yzx)),R=.60*pow(max(0.,1.-vH/L),.55);
      if(d>mix(vH<.62?9.:-1.,R,fade)) discard; float ct=smoothstep(.12,.75,vF),lum=mix(mix(.84,1.03,vH),mix(mix(.86,.50,ct),1.08,smoothstep(0.,.9,vH))*mix(1.,.84+.30*r.z,.35+.65*ct),fade); c=coat(vL,c,j+(r.y-.5)*.10)*lum; gT=(r-.5)*.9*fade*(.2+.8*ct);
#else
      float k=clamp(1.4-fw*18.,0.,1.),n=mix(.5,n3(vL*22.)*.55+n3(vL*48.)*.45,k); c=coat(vL,c,j); float hr=n3(vL*vec3(70.,34.,70.)); c*=mix(.94+.10*n,mix(.90,.80+.24*hr,k)*mix(1.,.62,smoothstep(.1,.7,vF)),uFur); gB=mix(.00035*n,.0016*hr*k,uFur);
#endif
      ${face ? `float ck=0.; for(int i=0;i<2;i++){ vec3 d=normalize(vL)-normalize(vec3(.72,-.30,i==0?.66:-.66)); ck+=exp(-dot(d,d)/.052); } c=mix(c,vec3(.95,.23,.24)*mix(1.,dot(c,vec3(.4)),.35*uFur),mix(1.,smoothstep(.02,.35,dot(c,vec3(.333))),uFur)*clamp(ck,0.,1.)*(uBl+.14*max(0.,uMo.x)*uBl*1.6)); float mz=exp(-(pow(vL.y+.40,2.)/.055+vL.z*vL.z/.10))*step(0.,vL.x); c=mix(c,uMz,mz*uMzA);
#ifndef SHELL
      if(vL.x>0.){ mouthSet(uMo,uFa.z); vec2 q=vec2(vL.z,vL.y-uFa.x)/uFa.y; float dep,d=mouthD(q,dep),aa=fwidth(vL.y)*1.1+.001,lw=.0135; vec3 ink=mix(vec3(.20,.045,.035),vec3(.050,.016,.016),uFur);
        c*=1.-.16*exp(-max(d-lw,0.)/.035); float ph=smoothstep(.010+aa,.010-aa,abs(q.x))*smoothstep(-.02,.0,q.y-line(0.))*smoothstep(.19,.17,q.y)*(1.-uMo.y); c=mix(c,ink,ph*.75);
          float m=smoothstep(lw+aa,lw-aa,d); vec3 in_=ink;
        if(dep>0.){ vec3 dk=mix(vec3(.24,.035,.035),vec3(.07,.008,.012),smoothstep(0.,.10,dep)); float bot=line(0.)-mH-mO;
          vec2 tq=(q-vec2(0.,bot+.035*uMo.z))/vec2(mW*.62,.13*uMo.z+.02); float tg=smoothstep(1.02,.94,length(tq));
          vec3 tc=mix(vec3(.80,.17,.17),vec3(.95,.36,.32),smoothstep(-.6,.9,tq.y))*(1.-.25*exp(-tq.x*tq.x*60.)*step(tq.y,.7)); in_=mix(ink,mix(dk,tc,tg),smoothstep(.004,.014,dep)); }
        c=mix(c,in_,m); if(uFa.w>0.){ float ty=line(0.)-.004-q.y+mO; vec2 tq=vec2(abs(q.x)-.031,ty-.036*uFa.w); vec2 e=abs(tq)-vec2(.027,.036*uFa.w)+.012;
          float td=length(max(e,0.))+min(max(e.x,e.y),0.)-.012; c=mix(c,ink*1.6,smoothstep(.007+aa,.007-aa,td)*.8); c=mix(c,vec3(.93,.90,.84),smoothstep(aa,-aa,td)); d=min(d,abs(td)); }
        gB*=smoothstep(.01,.05,d); }
#endif` : ''}
      diffuseColor.rgb=c; }`,
      normal_fragment_maps: `normal=bumpN(-vViewPosition,normal,gB); normal=normalize(normal+gT);`,
      emissivemap_fragment: `{ ${RIM} totalEmissiveRadiance+=diffuseColor.rgb*mix(vec3(.05,.022,.016)+rim*vec3(.16,.07,.05)+heroGlow(normal)*vec3(1.,.42,.26)*.42,vec3(.045,.036,.032)+rim*vec3(.20,.17,.16)*(.4+vH)+heroGlow(normal)*vec3(1.,.66,.44)*.46,uFur); }` } }), `coat${face}${shell}`);
};
/* eyelid: a second eyeball of skin with the opening cut out; blink, brow and smile move its edges */
const lidMat = u => own(patch(new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: .62, sheen: .5, sheenRoughness: .45, sheenColor: new THREE.Color(0xffc4a4), envMapIntensity: .7 }), { key: 'lid', uniforms: { ...HL, ...u }, vp: `varying vec3 vL;`, v: `vL=position;`,
  fp: `varying vec3 vL; uniform vec4 uLid; uniform vec2 uLid2; uniform vec3 uSk; float gB; ${GLOW}`,
  f: { color_fragment: `{ float n=n3(vL*22.)*.55+n3(vL*48.)*.45; gB=.00035*n; diffuseColor.rgb=uSk*(.94+.10*n); float s=vL.x*uLid2.y,a=sqrt(max(0.,1.-pow(vL.x/.985,2.))); float U=.90*a-.02+uLid2.x*.07*a,D=-.92*a; U-=.34*max(0.,uLid.y*s)*(1.-uLid.x)*a+.34*max(0.,-uLid.y*s)*a*(1.-uLid.x); D+=uLid.z*.30*a; float M=mix(-.40+.36*vL.x*vL.x,.22-.50*vL.x*vL.x,uLid.w); U=mix(U,M,uLid.x); D=mix(D,M,uLid.x*uLid.x); if(vL.y<U&&vL.y>D&&abs(vL.x)<.985) discard;
      float lash=vL.y>=U?vL.y-U:9.; float th=.085+.07*smoothstep(.2,.95,s)+.03*uLid.x; diffuseColor.rgb*=vec3(1.,.93,.90); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.055,.018,.014),smoothstep(th,th-.03,lash)*smoothstep(1.0,.9,abs(vL.x))); diffuseColor.rgb*=1.-.22*exp(-max(0.,lash-th)*9.)-.15*smoothstep(.12,0.,vL.y>=U?9.:D-vL.y); }`,
    normal_fragment_maps: `normal=bumpN(-vViewPosition,normal,gB);`, emissivemap_fragment: `{ ${RIM} totalEmissiveRadiance+=diffuseColor.rgb*(vec3(.05,.03,.025)+rim*vec3(.12,.07,.05)+heroGlow(normal)*vec3(1.,.5,.33)*.42); }` } }), 'lid');
const eyeMat = u => own(patch(new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: .12, clearcoat: 1, clearcoatRoughness: .04, envMapIntensity: 1.6 }), { key: 'eye', uniforms: { ...HL, ...u }, vp: `varying vec3 vL;`, v: `vL=position;`, fp: `varying vec3 vL; uniform vec4 uEye; uniform vec3 uIris; vec3 gE2; ${GLOW}`,
  f: { color_fragment: `{ vec2 e=vL.xy; float aa=fwidth(e.x)*1.5; vec2 c=e-uEye.xy*vec2(.36,.26); float r=length(c/(vec2(.88,.90)*(1.-.14*uEye.w))); vec3 wh=vec3(.86,.80,.78)*(1.-.45*smoothstep(.1,.95,e.y)); vec2 cn=c/max(length(c),1e-3); float fi=n3(vec3(cn*5.,r*1.5)); vec3 ir=mix(uIris*.14,uIris,smoothstep(.25,-.85,c.y)*smoothstep(.95,.6,r))*(.85+.3*fi); ir=mix(ir,vec3(.012,.005,.005),smoothstep(.52+aa,.46-aa,r)); ir=mix(ir,vec3(.018,.007,.006),smoothstep(.80,.97,r)); vec3 k=mix(ir,wh,smoothstep(1.-aa,1.+aa,r)); k*=1.-.55*smoothstep(.45,1.,e.y);
      vec2 h=e-uEye.xy*vec2(.16,.13); float g1=smoothstep(.235+aa,.215-aa,length((h-vec2(-.27,.38))*vec2(1.,.92))),g2=smoothstep(.115+aa,.10-aa,length(h-vec2(.32,-.36))); gE2=vec3(1.,.95,.88)*(g1*1.05+g2*.75)*uEye.z+ir*smoothstep(.2,-.7,c.y)*.25; k=mix(k,vec3(.0),max(g1,g2)*.8); diffuseColor.rgb=k; }`,
    emissivemap_fragment: `totalEmissiveRadiance+=gE2+diffuseColor.rgb*heroGlow(normal)*.5;` } }), 'eye');

/* Cloth: quilt (padded silk), knit, denim, felt, rain. uv counts diamonds, stitches or cm of the pattern. pat 1: stripes in the second colour, 2: a knitted band */
const QUILT = `float quilt(vec2 q){ vec2 a=vec2(q.x+q.y,q.x-q.y); vec2 s=abs(sin(3.14159*a)); return pow(s.x*s.y,.42); }`;
const quiltJS = (x, y) => Math.pow(Math.abs(Math.sin(PI * (x + y)) * Math.sin(PI * (x - y))), .42);
const CLOTH = {
  quilt: [.56, `float k=clamp(1.3-fw*5.,0.,1.),q=mix(.8,quilt(vQ),k); vec2 a=vec2(vQ.x+vQ.y,vQ.x-vQ.y),f=fract(a)-.5; float st=min(abs(fract(a.x+.5)-.5),abs(fract(a.y+.5)-.5)); float l=length(f),an=atan(f.y,f.x),fl=smoothstep(.03,.0,abs(l-.17-.05*cos(an*4.))-.012)+smoothstep(.055,.03,l); c*=mix(1.,.42+.62*smoothstep(0.,.8,q),k)*(.93+.12*n3(vec3(vQ*9.,1.)));
    float weave=sin(vQ.x*190.)*sin(vQ.y*190.),kw=clamp(1.2-fw*60.,0.,1.); gB=.0022*q+.00012*weave*kw; c=mix(c,c*1.45+vec3(.05,.018,.0),clamp(fl,0.,1.)*.55*k*uPat.y); float dash=step(.5,fract((a.x+a.y)*5.))*smoothstep(.030,.012,st)*k; c=mix(c,c*1.9+vec3(.09,.035,.01),dash*.55);`],
  knit: [.95, `float k=clamp(1.5-fw*1.6,0.,1.),f=fract(vQ.x)-.5,a=abs(f),yy=vQ.y+a*1.15,id=floor(yy),e=fract(yy)-.5; float d=length(vec2((a-.25)/.27,e/.66)),hh=sqrt(max(0.,1.-d*d)); float ply=.5+.5*sin((e*sign(f)+a)*26.); vec2 cell=vec2(floor(vQ.x),id-uPat.z);
    float m=0.; if(uPat.x>.5&&uPat.x<1.5) m=step(mod(id,8.),2.5); if(uPat.x>1.5){ float x=mod(cell.x,8.)-3.5,y=cell.y; m=step(abs(abs(x)-(3.5-abs(y-4.))),1.05)*step(abs(y-4.),4.)+step(abs(y+2.),.3)+step(abs(y-10.),.3); } c=mix(c,uC2,clamp(m,0.,1.)); c*=mix(.86,(.42+.66*hh)*(.92+.12*ply*k),k)*(.92+.14*n3(vec3(cell*1.7,3.))); gB=(.0042*hh+.0005*ply)*k;`],
  denim: [.86, `float k=clamp(1.3-fw*26.,0.,1.),tw=.5+.5*sin((vQ.x*.8+vQ.y)*95.),n=n3(vec3(vQ*vec2(34.,9.),2.)); if(uPat.x>.5) c=mix(c,uC2,step(.5,fract(vQ.y*4.6+.2))); c*=mix(.95,.80+.32*tw,k)*(.84+.26*n); c+=vec3(.05,.06,.07)*smoothstep(.62,.9,fb(vec3(vQ*1.9,4.)))*(1.-uPat.x); gB=.0007*tw*k;`],
  felt: [.92, `float k=clamp(1.4-fw*22.,0.,1.),w=.5+.5*sin(vQ.x*150.)*sin(vQ.y*150.); if(uPat.x>.5) c=mix(c,uC2,step(.5,fract(vQ.y*4.6+.2))); float n=fb(vec3(vQ*4.,1.)),hr=n3(vec3(vQ*vec2(60.,60.),7.)); c*=mix(.97,.86+.22*w,k)*(.84+.24*n+.08*hr*k); gB=(.0006*w+.0005*hr)*k;`],
  rain: [.26, `float n=fb(vec3(vQ*2.2,1.)); c*=.90+.16*n; gB=.0022*n;`] };
const clothMat = (kind, c, o = {}) => (o.bend ? (k, f) => f() : once)(`cloth${kind}${c}|${o.pat ?? 0}|${o.c2 ?? 0}|${o.from ?? 0}|${o.plain ?? 0}`,
  () => own(patch(new THREE.MeshPhysicalMaterial({ color: c, vertexColors: true, roughness: CLOTH[kind][0], sheen: kind === 'rain' ? .2 : 1, sheenRoughness: kind === 'quilt' ? .4 : .6,
  clearcoat: kind === 'rain' ? .7 : 0, clearcoatRoughness: .25,
  sheenColor: new THREE.Color(c).lerp(new THREE.Color(kind === 'quilt' ? 0xff9a70 : 0xffffff), kind === 'quilt' ? .45 : .2), side: THREE.DoubleSide, envMapIntensity: .8 }),
    { key: 'cloth', uniforms: { ...HL, uC2: { value: V3(...col(o.c2 ?? 0xffffff).toArray()) }, uPat: { value: V3(o.pat ?? 0, o.plain ? 0 : 1, o.from ?? 0) }, uBend: o.bend ?? { value: V3() } },
  vp: `varying vec2 vQ; attribute vec2 aF; uniform vec3 uBend;`, v: `vQ=uv; transformed+=uBend*aF.y*aF.y*(1.+.35*sin(aF.x*9.+uBend.z*14.));`, fp: `varying vec2 vQ; uniform vec3 uC2,uPat; float gB; ${QUILT}${GLOW}`,
  f: { color_fragment: `{ float fw=length(fwidth(vQ)); vec3 c=diffuseColor.rgb; ${CLOTH[kind][1]} diffuseColor.rgb=c; }`, normal_fragment_maps: `normal=bumpN(-vViewPosition,normal,gB);`,
    emissivemap_fragment: `{ float rim=pow(1.-abs(dot(normal,normalize(vViewPosition))),2.2); totalEmissiveRadiance+=diffuseColor.rgb*(vec3(.05)+rim*vec3(.16,.12,.11)+heroGlow(normal)*vec3(1.,.6,.5)*.25); }` } }), 'cloth' + kind));

/* Robot: painted metal and the screen that is its face */
const metalMat = () => once('metal', () => own(patch(new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: .38, metalness: .25, clearcoat: .5, clearcoatRoughness: .25, side: THREE.DoubleSide, envMapIntensity: 1.5 }), { key: 'metal', uniforms: { ...HL }, vp: `varying vec3 vL;`, v: `vL=position;`, fp: `varying vec3 vL; float gR; ${GLOW}`,
  f: { color_fragment: `{ float n=fb(vL*7.+3.),s=smoothstep(.60,.66,fb(vL*vec3(9.,21.,9.)+9.)); gR=.30+.35*n; diffuseColor.rgb*=.86+.2*n; diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.20,.19,.18),s*.35); }`, roughnessmap_fragment: `roughnessFactor=gR;`,
    emissivemap_fragment: `{ ${RIM} totalEmissiveRadiance+=diffuseColor.rgb*(vec3(.04)+rim*vec3(.10,.11,.13)+heroGlow(normal)*vec3(1.,.7,.5)*.35); }` } }), 'metal'));
const screenMat = u => own(patch(new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: .10, clearcoat: 1, clearcoatRoughness: .05, side: THREE.DoubleSide, envMapIntensity: 1.3 }), { key: 'screen', uniforms: u, vp: `varying vec3 vL;`, v: `vL=position;`,
  fp: `varying vec3 vL; uniform vec4 uMo,uEye,uLid; uniform vec3 uIris,uSk; vec3 gE2; ${MOUTH}
    float rb(vec2 p,vec2 b,float r){ vec2 q=abs(p)-b+r; return length(max(q,0.))+min(max(q.x,q.y),0.)-r; }`,
  f: { color_fragment: `{ vec2 p=vec2(vL.z,vL.y); float aa=fwidth(p.x)*1.2+.002,e=9.; vec2 g=p-vec2(0.,.10)-vec2(-uEye.x*.16,uEye.y*.12);
      for(int i=0;i<2;i++){ float s=i==0?1.:-1.; vec2 q=(g-vec2(s*.36,0.)); float br=uLid.y,op=1.-uLid.x; vec2 b=vec2(.125,.185)*(1.+.12*uEye.w); float d=rb(q,vec2(b.x*(1.+.25*uLid.x),max(.018,b.y*op)),min(.115,max(.016,b.y*op))); d=max(d,(q.y-b.y*op*(.95-.55*abs(br)))+q.x*s*br*-.55*op); float arc=max(abs(length(q+vec2(0.,.10))-.16)-.036,-(q.y+.02)); d=mix(d,arc,smoothstep(.45,.55,uLid.w*(1.-uLid.x))); e=min(e,d); }
      mouthSet(uMo,0.); float dep,d=mouthD(vec2(g.x,g.y+.36)/1.25,dep)*1.25; d-=.022; float a=smoothstep(aa,-aa,e),m=smoothstep(aa,-aa,d); float scan=.80+.20*sin(vL.y*170.); float hl=smoothstep(.0,-.08,e)*.35; vec3 on=uIris*(a*(1.05+hl)+m*(dep>0.?.95:.9))*scan+uIris*.16*(exp(-max(e,0.)*9.)+exp(-max(d,0.)*11.)*.7); gE2=on*1.55*uEye.z+uSk*.25; diffuseColor.rgb=uSk; }`, emissivemap_fragment: `totalEmissiveRadiance+=gE2;` } }), 'screen');

/* ================= shapes ================= */
const paint = (g, c) => { const n = g.attributes.position.count, a = new Float32Array(n * 3), k = col(c); for (let i = 0; i < n; i++) a.set([k.r, k.g, k.b], i * 3);
  g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g; };
const add = (parent, g, m, cast = true) => mesh(g, m, parent, cast, true), grp = (p, x = 0, y = 0, z = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); p.add(g); return g; };
/* Sheet of nu x nv from f(u, v) -> [x, y, z]; q(u, v) -> uv; shade(u, v) -> number or colour; fur(u, v) -> [length, way along]. A sheet that closes on itself (u) gets no seam. */
const sheet = (nu, nv, f, q = (u, v) => [u, v], shade, fur) => {
  const g = new THREE.PlaneGeometry(1, 1, nu, nv), P = g.attributes.position, W = g.attributes.uv, C = [], A = [], w = nu + 1;
  for (let i = 0; i < P.count; i++) { const u = W.getX(i), v = W.getY(i), p = f(u, v), t = q(u, v), s = shade ? shade(u, v) : 1; P.setXYZ(i, p[0], p[1], p[2]); W.setXY(i, t[0], t[1]);
    if (s.isColor) C.push(s.r, s.g, s.b); else C.push(s, s, s); A.push(...(fur ? fur(u, v) : [0, 0])); }
  g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setAttribute('aF', new THREE.Float32BufferAttribute(A, 2)); g.computeVertexNormals(); const N = g.attributes.normal,
    a = V3(), b = V3();
  for (let j = 0; j <= nv; j++) { const i = j * w, k = i + nu; if (a.fromBufferAttribute(P, i).distanceToSquared(b.fromBufferAttribute(P, k)) > 1e-8) continue;
    a.fromBufferAttribute(N, i).add(b.fromBufferAttribute(N, k)).normalize(); N.setXYZ(i, a.x, a.y, a.z); N.setXYZ(k, a.x, a.y, a.z); }
  for (const j of [0, nv]) { a.fromBufferAttribute(P, j * w); if (a.distanceToSquared(b.fromBufferAttribute(P, j * w + (nu >> 1))) > 1e-8) continue; a.set(0, 0, 0);
    const o = Math.abs(j - 1) * w; for (let i = 0; i <= nu; i++) a.add(b.fromBufferAttribute(N, (j ? j - 1 : 1) * w + i)); a.normalize();
    for (let i = 0; i <= nu; i++) N.setXYZ(j * w + i, a.x, a.y, a.z); }
  return g;
};
/* A tube along points with its own radius, colour and fur for each place t */
const along = (pts, rad, seg, sides, color, fur) => { const c = new THREE.CatmullRomCurve3(pts.map(p => V3(...p))), F = c.computeFrenetFrames(seg), a = V3();
  return sheet(sides, seg, (u, v) => { const i = Math.round(v * seg), t = i / seg, r = rad(t), h = -u * TAU;
    a.copy(c.getPointAt(t)).addScaledVector(F.normals[i], Math.cos(h) * r).addScaledVector(F.binormals[i], Math.sin(h) * r); return [a.x, a.y, a.z]; }, undefined, (u, v) => color(v),
    (u, v) => [fur ? fur(v) : 0, v]); };
/* outward normals: a closed sheet may come out inside out, the shells need them right */
const outward = g => { const N = g.attributes.normal, P = g.attributes.position, c = V3(), n = V3(), p = V3(); g.computeBoundingBox(); g.boundingBox.getCenter(c); let s = 0;
  for (let i = 0; i < P.count; i++) s += p.fromBufferAttribute(P, i).sub(c).dot(n.fromBufferAttribute(N, i));
  if (s < 0) { for (let i = 0; i < N.count; i++) N.setXYZ(i, -N.getX(i), -N.getY(i), -N.getZ(i)); const I = g.index;
  for (let i = 0; i < I.count; i += 3) { const a = I.getX(i); I.setX(i, I.getX(i + 1)); I.setX(i + 1, a); } } return g; };

const curlGeo = lod => once('curl' + lod, () => new THREE.SphereGeometry(1, [18, 12, 8][lod], [10, 7, 5][lod], 0, TAU, 0, PI * .8));
const lr = mulberry(414), lrr = (a, b) => a + (b - a) * lr();
/* curls: list of { p, n, s }; fuzz: loose hairs for each curl */
function wool(parent, list, lod, c, fuzz = 0) {
  const m = new THREE.InstancedMesh(curlGeo(lod), woolMat(c), list.length), q = new THREE.Quaternion(), t = new THREE.Quaternion(), up = V3(0, 1, 0);
  list.forEach((k, i) => { q.setFromUnitVectors(up, k.n).multiply(t.setFromAxisAngle(up, hash(i * 1.7 + list.length) * TAU));
    m.setMatrixAt(i, new THREE.Matrix4().compose(k.p, q, V3(k.s, k.s * .9, k.s))); }); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; parent.add(m);
  if (fuzz) { const H = hairs(), a = V3(), b = V3(), k0 = col(c);
    for (const k of list) for (let j = 0; j < fuzz; j++) { a.set(lrr(-1, 1), lrr(-1, 1), lrr(-1, 1)).normalize().addScaledVector(k.n, .7).normalize();
    b.copy(a).multiplyScalar(j % 3 ? .35 : 1).add(V3(lrr(-.9, .9), lrr(-.9, .9), lrr(-.9, .9))).normalize();
    H.add(k.p.clone().addScaledVector(a, k.s * .93), b, a, lrr(.16, .40) * k.s, .0125 * k.s, k0); } H.mesh(parent); }
  return m;
}
/* loose hairs: three triangles each */
const hairs = () => { const P = [], N = [], C = [], I = [], s = V3(), v = V3(); return {
  add(p, d, n, L, w, c) { s.crossVectors(d, n).normalize().multiplyScalar(w); const i = P.length / 3, m = p.clone().addScaledVector(d, L * .55).addScaledVector(n, L * .16),
    tip = m.clone().addScaledVector(d, L * .45); for (const [q, k] of [[p, -1], [p, 1], [m, -.8], [m, .8], [tip, 0]]) { v.copy(q).addScaledVector(s, k); P.push(v.x, v.y, v.z);
    N.push(n.x, n.y, n.z); C.push(c.r, c.g, c.b); } I.push(i, i + 1, i + 2, i + 1, i + 3, i + 2, i + 2, i + 3, i + 4); },
  mesh(parent) { const g = new THREE.BufferGeometry(); for (const [k, a] of [['position', P], ['normal', N], ['color', C]]) g.setAttribute(k, new THREE.Float32BufferAttribute(a, 3));
    g.setIndex(I); return add(parent, g, hairMat(), false); } }; };
/* a skin with its fur: the base and, over it, the shells. o: see coatU; hair: loose hairs along the outline */
function pelt(parent, g, o) {
  const u = coatU(o), base = add(parent, g, coatMat({ furry: o.furry, u }, o.face ? 1 : 0, 0));
  if (o.furry && o.len > 0 && o.shells) { const S = new THREE.InstancedMesh(sparse(g), coatMat({ furry: 1, u }, o.face ? 1 : 0, 1), o.shells);
    for (let i = 0; i < o.shells; i++) S.setMatrixAt(i, _I); S.castShadow = false; S.receiveShadow = true; S.frustumCulled = false; parent.add(S); }
  if (o.hair) { const P = g.attributes.position, N = g.attributes.normal, F = g.attributes.aF, C = g.attributes.color, H = hairs(), p = V3(), n = V3(), d = V3(),
    cb = V3(...(o.comb ?? [0, -1, 0])), sc = o.scl?.[0] ?? 1; let area = 0; const I = g.index, A = [], e1 = V3(), e2 = V3(), q = V3();
    for (let i = 0; i < I.count; i += 3) { p.fromBufferAttribute(P, I.getX(i)); e1.fromBufferAttribute(P, I.getX(i + 1)).sub(p); e2.fromBufferAttribute(P, I.getX(i + 2)).sub(p);
      area += e1.cross(e2).length(); A.push(area); }
    for (let k = 0, i = 0; k < o.hair; k++) { const x = (k + .5) / o.hair * area; while (A[i] < x) i++; const a = I.getX(i * 3), b = I.getX(i * 3 + 1), c = I.getX(i * 3 + 2), r = lr(),
      s = lr() * (1 - r), f = F.getX(a); if (f < .35 || F.getY(a) > .001) continue;
      p.fromBufferAttribute(P, a).multiplyScalar(1 - r - s).addScaledVector(q.fromBufferAttribute(P, b), r).addScaledVector(q.fromBufferAttribute(P, c), s);
      n.fromBufferAttribute(N, a); d.copy(o.combFrom ? q.copy(p).sub(cb) : cb);
      d.addScaledVector(n, -d.dot(n)).normalize().multiplyScalar(.8).addScaledVector(n, .75).add(q.set(lrr(-.5, .5), lrr(-.5, .5), lrr(-.5, .5))).normalize();
      const c0 = markAt(o.marks, p.clone().multiply(q.set(...(o.scl ?? [1, 1, 1]))), new THREE.Color().fromBufferAttribute(C, a)).multiplyScalar(lrr(.85, 1.1));
        H.add(p.clone().addScaledVector(n, o.len * f * .35 / sc), d, n, o.len * f * lrr(.9, 1.7) / sc, .0042 * (o.hairW ?? 1), c0); } H.mesh(parent); }
  return base;
}
/* the shells use every second line of a sheet: a quarter of the triangles, nobody sees it under the hair */
const sparse = g => { const q = g.parameters; if (!q?.widthSegments || q.widthSegments < 44) return g; const w = q.widthSegments, h = q.heightSegments, flip = g.index.getX(0) !== 0,
  I = [], G = new THREE.BufferGeometry(); for (const k in g.attributes) G.setAttribute(k, g.attributes[k]);
  for (let j = 0; j < h; j += 2) for (let i = 0; i < w; i += 2) { const i2 = Math.min(w, i + 2), j2 = Math.min(h, j + 2), a = j * (w + 1) + i, b = j2 * (w + 1) + i,
    c = j2 * (w + 1) + i2, d = j * (w + 1) + i2; if (flip) I.push(b, a, d, c, b, d); else I.push(a, b, d, b, c, d); } G.setIndex(I); return G; };
const _I = new THREE.Matrix4();
const markAt = (marks, p, c) => { for (const m of marks ?? []) { const z = m.side ? p.z * m.side : Math.abs(p.z),
  d = Math.hypot((p.x - m.p[0]) / m.r[0], (p.y - m.p[1]) / m.r[1], (z - m.p[2]) / m.r[2]), s = m.soft ?? .2; c.lerp(col(m.c), smooth(1 + s, 1 - s, d)); } return c; };

/* the head in its own unit: the skull has radius 1 */
const skullOf = K => d => { d = d.clone().normalize(); let r = 1; const g = (x, y, z, w) => { const a = Math.acos(clamp((d.x * x + d.y * y + d.z * z) / Math.hypot(x, y, z), -1, 1));
  return Math.exp(-a * a / w); };
  const free = K.free ? 1 - K.free * Math.exp(-((Math.acos(clamp((d.x * .88 + d.y * -.09 + Math.abs(d.z) * .47) / 1.0017, -1, 1)) / .30) ** 4)) : 1;
    for (const [x, y, z, w, h] of K.bumps) r += h * free * (z ? g(x, y, z, w) + g(x, y, -z, w) : g(x, y, 0, w)); r -= .035 * (g(.86, .02, .47, .05) + g(.86, .02, -.47, .05));
    return V3(d.x * r * K.axes[0], d.y * r * K.axes[1], d.z * r * K.axes[2]); };
/* wool on the head: everywhere but the face, longer locks on the forehead */
const dirOfDeg = (az, el) => V3(Math.cos(az * DEG) * Math.cos(el * DEG), Math.sin(el * DEG), Math.sin(az * DEG) * Math.cos(el * DEG));
const LOCKS = [[2, 54, .24, .10], [17, 52, .21, .08], [-15, 52, .215, .07], [31, 50, .20, .06], [-30, 51, .20, .06], [45, 41, .19, .04], [-45, 41, .19, .04], [9, 45, .17, .10],
  [-7, 46, .155, .10], [21, 47, .14, .07], [-20, 48, .15, .07], [2, 39, .115, .09], [0, 68, .27, .14], [22, 66, .25, .11], [-22, 66, .25, .11], [54, 24, .18, .03], [-54, 24, .18, .03],
  [57, 12, .16, .02], [-57, 12, .16, .02], [57, 2, .18, .02], [-57, 2, .18, .02], [58, -14, .18, .01], [-58, -14, .18, .01], [55, -30, .17, 0], [-55, -30, .17, 0]];
const headWool = (at, n) => { const L = [];
  for (let i = 0; i < n; i++) { const y = 1 - 2 * (i + .5) / n, r = Math.sqrt(1 - y * y), a = i * GOLDEN, d = V3(Math.cos(a) * r, y, Math.sin(a) * r), az = Math.atan2(d.z, d.x),
    el = Math.asin(d.y), f = Math.hypot(az / (56 * DEG), (el + 12 * DEG) / ((el > -12 * DEG ? 57 : 66) * DEG)); if (d.x > 0 && f < 1 || d.y < -.86) continue;
    const top = smooth(-.2, .9, d.y); L.push({ p: at(d).multiplyScalar(1 + lrr(-.02, .05) + .05 * top), n: d.clone().add(V3(.95 * smooth(-.15, .45, d.x), 0, 0)).normalize(),
    s: lrr(.19, .255) * (1 + .12 * top) * Math.sqrt(280 / n) ** .75 }); }
  for (const [az, el, s, o] of LOCKS) { const d = dirOfDeg(az, el); L.push({ p: at(d).multiplyScalar(1 + o), n: d.clone().add(V3(.95, 0, 0)).normalize(), s }); }
  for (const [x, y, z, s] of [[.42, 1.12, .02, .24], [.58, 1.10, -.17, .18], [.50, 1.13, .19, .18], [.24, 1.17, -.10, .22], [.20, 1.16, .16, .2]]) L.push({ p: V3(x, y, z),
    n: V3(x + .5, y, z).normalize(), s }); return L; };
/* curled horn with growth rings; size k */
const hornGeo = (k, hi, color) => once('horn' + k + hi + color, () => { const pts = [], N = 30, tw = k > 1.2 ? 1.55 : 1;
  for (let i = 0; i <= N; i++) { const t = i / N, a = mix(-75, -75 - 290 * tw, t) * DEG, r = .30 * k * mix(1, .36, Math.pow(t, .8));
  pts.push(V3(Math.cos(a) * r - .02, Math.sin(a) * r, .30 * k * Math.pow(t, .7))); }
  const cu = new THREE.CatmullRomCurve3(pts), seg = hi ? 90 : 36, rad = hi ? 13 : 7, g = new THREE.TubeGeometry(cu, seg, 1, rad), P = g.attributes.position, M = g.attributes.normal,
    K = [], c1 = new THREE.Color(color), c2 = new THREE.Color(0x9a5e2e).lerp(c1, .1), c = new THREE.Color();
  for (let i = 0; i <= seg; i++) { const t = i / seg, rg = Math.pow(.5 + .5 * Math.cos(t * TAU * 9 * Math.sqrt(k) * tw), 2),
    R = ((k > 1.2 ? .165 : .135) * k * Math.pow(1 - t, .65) + .012) * (1 - .11 * rg), q = cu.getPointAt(t);
    for (let j = 0; j <= rad; j++) { const n = i * (rad + 1) + j; P.setXYZ(n, q.x + M.getX(n) * R, q.y + M.getY(n) * R, q.z + M.getZ(n) * R);
    c.copy(c1).lerp(c2, clamp(rg * .6 + t * .35, 0, 1)); K.push(c.r, c.g, c.b); } }
  g.setAttribute('color', new THREE.Float32BufferAttribute(K, 3)); g.computeVertexNormals(); return g; });
/* ear: grows along +y, hollow side to +x. half width at t */
const EARW = { leaf: t => Math.pow(Math.sin(PI * Math.pow(clamp(t, .02, 1), .8)), .75) + .18 * (1 - t), long: t => mix(.52, 1, smooth(0, .55, t)) * Math.pow(1 - Math.pow(t, 3.2), .55),
  point: t => Math.pow(1 - Math.pow(t, 1.25), .92) * (1 + .12 * Math.sin(PI * t)),
  flap: t => mix(.40, 1, smooth(0, .62, t)) * Math.pow(1 - Math.pow(t, 4), .5), round: t => Math.sqrt(Math.max(0, 1 - Math.pow((t - .46) / .54, 2))), fold: t => Math.pow(1 - Math.pow(t, 2), .72) };
const earGeo = (E, C, hi, fur) => { const nu = hi ? 48 : 18, nv = hi ? 30 : 12, w = EARW[E.shape], a = col(C.ear), b = col(C.inner), tip = col(C.tip ?? C.ear),
  th = E.shape === 'round' ? .10 : .075, cupK = { round: .10, flap: .05, long: .13, point: .15 }[E.shape] ?? .16;
  const FO = [[0, 0]], th_ = v => 2.15 * smooth(.28, 1, v); if (E.shape === 'fold') for (let i = 1; i <= 60; i++) { const a = th_((i - .5) / 60), q = FO[i - 1];
    FO.push([q[0] + Math.sin(a) * E.len / 60, q[1] + Math.cos(a) * E.len / 60]); }      // a pig's ear folds over
  const f = (u, v) => { const h = -u * TAU, X = Math.cos(h), Y = Math.sin(h), W = w(v) * E.w, cup = cupK * Math.min(1, E.w * 3) * (1 - Y * Y) * Math.sin(PI * clamp(v, 0, 1)),
    tk = th * Math.sqrt(Math.max(0, 1 - v ** 6)) * (.55 + .45 * Math.min(1, W * 4)), y = v * E.len;
    const x = X * tk - (X > 0 ? cup : cup * .55) + .04 * Y * Y * (E.shape === 'round' ? 1 : 0);
    if (E.shape === 'fold') { const q = v * 60, i = Math.min(59, Math.floor(q)), k = q - i, a = th_(v);
    return [mix(FO[i][0], FO[i + 1][0], k) + Math.cos(a) * x, mix(FO[i][1], FO[i + 1][1], k) - Math.sin(a) * x, Y * W]; } return [x, y, Y * W]; };
  const inn = (u, v) => { const X = Math.cos(u * TAU), Y = Math.sin(u * TAU);
    return X > 0 ? Math.exp(-Math.pow(Math.abs(Y), 3) * 3.4) * smooth(.0, .16, X) * smooth(.02, .2, v) * smooth(1.02, .74, v) : 0; };
  return outward(sheet(nu, nv, f, undefined, (u, v) => { const c = a.clone(); if (E.tip) c.lerp(tip, smooth(E.tip - .07, E.tip + .09, v + .05 * Math.sin(u * 37)));
    return c.lerp(b, inn(u, v) * (fur ? .95 : .8)); }, (u, v) => [fur ? mix(1, .04, smooth(.15, .7, inn(u, v))) * smooth(1, .93, v) + .001 : 0, v])); };

/* ================= the animal ================= */
const lanternsLit = [];
export function makeCritter(o = {}) {
  const known = 'species age size build detail coat fur colors marks outfit color color2 trim pants shoes knots scarf bell bow cape glasses beard flower horns hat holds lantern parent'.split(' ');
  for (const k in o) if (!known.includes(k)) throw new Error(`makeCritter: no option '${k}'. There are: ${known.join(', ')}`);
  const species = o.species ?? 'sheep', SP = pick(SPECIES, species, 'species'), age = o.age ?? 'child', D = pick(AGES, age, 'age'), hi = (o.detail ?? 1) >= 1 ? 1 : 0,
    bot = species === 'robot', S = D.S * (o.size ?? 1), R = D.R, W = D.W * (o.build ?? 1);
  const colors = { eye: 0xad6c3f, ...SP.colors, ...(o.colors ?? NO) };
    for (const k in o.colors ?? NO) if (!/^(coat|face|muzzle|ear|inner|nose|brow|eye|hand|foot|arm|leg|belly|tail|tip|horn)$/.test(k)) throw new Error(`makeCritter: no colour '${k}'. There are: coat, face, muzzle, ear, inner, nose, brow, eye, hand, foot, arm, leg, belly, tail, tip, horn`);
  if (o.colors?.coat !== undefined && SP.coat === 'fur') for (const k of ['face', 'tail', 'ear', 'arm',
    'leg']) if (o.colors[k] === undefined && (SP.colors[k] === SP.colors.coat || k === 'ear')) colors[k] = o.colors.coat;
  const C = {}; for (const k in colors) C[k] = new THREE.Color(colors[k]);
    if (age === 'elder' && !bot) for (const k of ['coat', 'face', 'ear', 'tail', 'brow',
    'arm']) if (C[k] && k !== (SP.coat === 'wool' ? 'face' : '')) C[k].lerp(new THREE.Color(0xe4e0dc), k === 'brow' ? .75 : .30);
    for (const [k, d] of [['arm', 'coat'], ['leg', 'coat'], ['foot', 'coat'], ['tail', 'coat'], ['tip', 'coat'], ['belly', 'coat']]) C[k] ??= C[d];
  const coat = o.coat ?? SP.coat; if (!['wool', 'fur', 'metal'].includes(coat)) throw new Error(`makeCritter: no coat '${coat}'. There are: wool, fur`); const woolly = coat === 'wool',
    FL = (coat === 'fur' ? 1 : 0) * (o.fur ?? 1) * (SP.fur || .9), furry = FL >= .3 ? 1 : 0, shells = hi ? 15 : 5, dens = 40, dB = dens * 1.35 / R;
  /* the outfit */
  const of = typeof o.outfit === 'object' ? o.outfit : { type: o.outfit }, type = of.type ?? (bot ? 'bare' : 'jacket'), OF = { ...pick(OUTFITS, type, 'outfit') };
    for (const k of ['color', 'color2', 'trim', 'pants', 'shoes', 'knots', 'cape']) if ((of[k] ?? o[k]) !== undefined) OF[k] = of[k] ?? o[k]; if (OF.cape === true) OF.cape = 0xa82a30;
  if (type === 'overalls' && (of.color ?? o.color) !== undefined && (of.pants ?? o.pants) === undefined) OF.pants = OF.color; const bare = type === 'bare',
    wears = k => { const v = o[k]; return v === undefined || v === false || v === null ? null : v; };

  const group = new THREE.Group(); group.scale.setScalar(S); (o.parent ?? world).add(group); group.name = species;
  const root = grp(group), torso = grp(root, 0, D.hip, 0), hem = D.hip - .034 - (type === 'tunic' || type === 'cape' || type === 'raincoat' ? .022 : 0), top = D.neck, H = top - hem;

  /* ----- body: a profile turned around the y axis ----- */
  const PROF = { cloth: [[0, .150], [.015, .172], [.06, .186], [.2, .189], [.42, .180], [.62, .162], [.78, .140], [.9, .108], [1, .070]],
    bare: [[-.06, 0], [-.055, .07], [-.02, .122], [.05, .156], [.2, .172], [.42, .166], [.62, .148], [.78, .124], [.9, .096], [1, .070]],
    flare: [[0, .196], [.02, .202], [.10, .198], [.28, .180], [.42, .172], [.62, .160], [.78, .140], [.9, .108], [1, .070]],
      bot: [[-.05, 0], [-.05, .10], [-.03, .145], [.06, .168], [.3, .174], [.6, .170], [.78, .156], [.9, .122], [.97, .07], [1, .055]] };
  const prof = (k, off = 0) => { const pc = new THREE.CatmullRomCurve3(PROF[k].map(p => V3(Math.max(0, p[1] * W + (p[1] ? off : 0)), hem + p[0] * H, 0)), false, 'centripetal'), pt = [];
    for (let i = 0; i <= 200; i++) pt.push(pc.getPoint(i / 200)); return pt; };
  const shape = bare ? (bot ? 'bot' : 'bare') : /tunic|cape|raincoat/.test(type) ? 'flare' : 'cloth', PT = prof(shape), EX = bot ? 1 : .93;
  const rAt = y => { let i = 0; while (i < 199 && PT[i + 1].y < y) i++; const a = PT[i], b = PT[i + 1]; return mix(a.x, b.x, clamp((y - a.y) / Math.max(1e-6, b.y - a.y), 0, 1)); };
  const surf = (th, y, off = 0) => { const r = rAt(y) + off; return V3(Math.cos(th) * r * EX, y - D.hip, Math.sin(th) * r); }, hy = k => hem + H * k;
  const turn = (nu, nv, uv, mod = () => 0) => sheet(nu, nv, (u, v) => { const p = PT[Math.round(v * 200)], th = u * TAU, r = p.x + mod(u, v, p.x);
    return [Math.cos(th) * r * EX, p.y - D.hip, Math.sin(th) * r]; }, uv, (u, v) => mix(.55, 1, smooth(1, .72, v)) * mix(.7, 1, smooth(0, .12, v)));
  /* a band of cloth over the body: angles a0..a1, heights y0..y1 (0 hem .. 1 neck), off: how far out */
  const band = (a0, a1, y0, y1, off, m, uv, nu = 28, nv = 10, wave = 0) => add(torso,
    sheet(nu, nv, (u, v) => surf(mix(a0, a1, u), hy(mix(y0, y1, v)), off - .004 * Math.pow(Math.abs(2 * u - 1), 12) + wave * Math.sin(u * 23) * (1 - v)).toArray(),
    uv ?? ((u, v) => [u * (a1 - a0) * 1.6, v * (y1 - y0) * 3])), m);
  /* a soft roll around the body or a limb */
  const roll = (r, y, m, k = 1, mat, uv, wob = 0) => sheet(hi ? 72 : 24, hi ? 16 : 8,
    (u, v) => { const a = u * TAU, b = v * TAU, mm = m * (1 + wob * Math.sin(a * 5 + 1) + wob * .7 * Math.sin(a * 11)), q = r + Math.cos(b) * mm;
    return [Math.cos(a) * q * EX, y + Math.sin(b) * mm * k, Math.sin(a) * q]; }, uv ?? ((u, v) => [u * 48, v * 7]));
  const up = V3(0, 1, 0), cw = .75 + .25 * W;
  if (bare && !bot) {
    const g = outward(sheet(hi ? 72 : 28, hi ? 50 : 20, (u, v) => { const p = PT[Math.round(v * 200)], a = u * TAU; return [Math.cos(a) * p.x * EX, p.y - D.hip, Math.sin(a) * p.x]; },
      undefined, () => C.coat, () => [1, 0]));
    if (woolly) { pelt(torso, g, { furry: 1, len: 0 }); const L = [], n = hi ? 190 : 90;
      for (let i = 0; i < n; i++) { const v = (i + .5) / n, y = mix(hy(-.02), hy(.97), v), a = i * GOLDEN, p = surf(a, y, .002);
      L.push({ p, n: V3(Math.cos(a), .15 - .5 * smooth(.2, 0, v), Math.sin(a)).normalize(), s: lrr(.026, .034) * (hi ? 1 : 1.4) }); } wool(torso, L, hi ? 1 : 2, C.coat.getHex(), hi ? 10 : 0); }
    else { const marks = [{ c: C.belly, p: [.16, hy(.28) - D.hip, 0], r: [.14, H * .42, .105 * W], soft: .22 }];
      if (species === 'panda') marks.push({ c: C.arm, p: [0, hy(.80) - D.hip, 0], r: [.3, H * .17, .3], soft: .3 });
      if (species === 'fox') marks.push({ c: C.belly, p: [.13, hy(.85) - D.hip, 0], r: [.13, H * .3, .09], soft: .3 });
      pelt(torso, g, { furry, len: .013 * FL, shells, dens: dB, marks, hair: hi ? 2600 : 0, hairW: .24 }); }
  }
  const CK = OF.cloth, ck = { quilt: [9 * W, Math.max(3, H / .075)], knit: [70 * W, H / .0125], denim: [7.4 * W, H / .15], felt: [7.4 * W, H / .15], rain: [7.4 * W, H / .15] };
  const NQ = CK === 'quilt' ? Math.round(ck.quilt[0]) : CK && Math.round(ck[CK][0]), VQ = CK === 'quilt' ? Math.round(ck.quilt[1]) : CK && ck[CK][1];
  const shirtM = !CK ? null : type === 'overalls' ? clothMat('felt', OF.color2, { pat: 1, c2: OF.trim }) : type === 'apron' ? clothMat('felt', OF.color,
    { pat: 1, c2: OF.color2 }) : type === 'sweater' ? clothMat('knit', OF.color, { pat: of.plain ? 0 : 2, c2: OF.color2, from: Math.round(H / .0125 * .50) }) : clothMat(CK, OF.color,
    { plain: !OF.knots }), sleeveM = type === 'sweater' ? clothMat('knit', OF.color) : shirtM;
  const uvT = type === 'overalls' || type === 'apron' ? (u, v) => [u * 7.4, v * 2.4] : (u, v) => [u * NQ, v * VQ];
  if (!bare) { const Q = CK === 'quilt' && type === 'jacket';
    add(torso, turn(hi ? 144 : 56, hi ? 60 : 24, uvT, !Q ? (u, v) => .0022 * Math.sin(u * TAU * 3 + v * 9) * (1 - v) + (type === 'sweater' ? .004 : 0) : (u, v, r) => {
    const th = u * TAU, front = smooth(.030, .018, Math.abs(Math.atan2(Math.sin(th), Math.cos(th))) * r), q = quiltJS(u * NQ, v * VQ) * smooth(0, .05, v) * smooth(1, .93, v);
    return .0135 * mix(q, .8, front) - .005; }), shirtM);
    add(torso, sheet(24, 4, (u, v) => { const a = u * TAU, r = .138 * W * Math.sqrt(v); return [Math.cos(a) * r * EX, hem - D.hip - .012 + .035 * v * v, Math.sin(a) * r]; },
      (u, v) => [u * 4, v]), clothMat('felt', OF.pants)); }
  if (!bare && !woolly) pelt(torso, outward(sheet(hi ? 32 : 14, 5, (u, v) => { const a = u * TAU, q = mix(.078, .070, v) * cw;
    return [Math.cos(a) * q, mix(top - .05, top + .035, v) - D.hip, Math.sin(a) * q]; }, undefined, () => bot ? C.hand : C.coat, () => [1, 0])),
    { furry, len: .010 * FL, shells: hi && furry ? 8 : 0, dens: dB });
  const curlRing = (list, y, r, n, s, f = 1) => { for (let i = 0; i < n; i++) { const a = (i + .5 * (list.length % 2)) / n * TAU, d = V3(Math.cos(a), 0, Math.sin(a));
    list.push({ p: V3(d.x * r * EX, y + s * .22 * Math.sin(i * 2.7), d.z * r), n: d.clone().setY(f * .25 * (i % 2 ? 1 : -1)).normalize(), s: s * (1 + .14 * Math.sin(i * 4.1)) }); } };
  const G = { c: GOLD }, goldB = new Builder(), matB = new Builder(), button = (th, k, r = .0125, c = null, off = .016) => { const p = surf(th, hy(k), off);
    (c === null ? goldB : matB).add(ball(1, 16, 10), M4(p.x, p.y, p.z, 0, -th, 0, r * .55, r, r), { c: c ?? GOLD }); };
  if (type === 'jacket') {
    const trims = [], nr = hi ? 30 : 18, ns = hi ? .0265 : .036; curlRing(trims, hem - D.hip + .006, .172 * W, nr, ns * 1.05);
      curlRing(trims, hem - D.hip + .026, .176 * W, nr, ns * .9); curlRing(trims, top - D.hip - .032, .104 * W + .004, Math.round(nr * .72), ns * 1.2);
      curlRing(trims, top - D.hip - .008, .092 * W, Math.round(nr * .6), ns * 1.2); wool(torso, trims, hi ? 1 : 2, OF.trim, hi ? 14 : 0);
    if (hi) for (const s of [-1, 1]) goldB.add(tube([...Array(9)].map((_, i) => { const y = mix(hem + .045, top - .06, i / 8); return surf(s * .024 / rAt(y), y, .0095); }), .0022, 24,
      5), null, { c: OF.color2 });
    for (let i = 0; i < 3; i++) { const k = mix(.24, .63, i / 2), y = hy(k);
      if (!OF.knots) { button(0, k, .0165, OF.trim, .013); if (hi) for (const s of [-1, 1]) for (const e of [-1, 1]) button(s * .0055 / rAt(y), k + e * .0045 / H, .0026, 0x6a4a30,
      .0215); continue; } const c = surf(0, y, .019); goldB.add(ball(.0125, 14, 10), M4(c.x, c.y, 0), G);
      for (const s of [-1, 1]) { const at = (z, dy) => surf(s * z / rAt(y + dy), y + dy, .0135);
      goldB.add(tube([at(.008, 0), at(.03, .009), at(.05, .008), at(.056, 0), at(.05, -.008), at(.03, -.009), at(.008, 0)], .0036, 30, 6), null, G);
      goldB.add(ball(.0075, 10, 8), M4(...at(.040, 0).toArray()), G); } }
  }
  if (type === 'sweater') { const m = clothMat('knit', OF.color); add(torso, roll(.093 * cw, top - D.hip - .020, .0285, 1.05), m);
    add(torso, roll(.183 * W, hem - D.hip + .012, .013, 1.7, 0, (u, v) => [u * 76, v * 5]), clothMat('knit', OF.color2)); }
  if (type === 'overalls') { const m = clothMat('denim', OF.color), st = new Builder();
    add(torso, sheet(hi ? 72 : 28, 16, (u, v) => { const y = mix(-.05, .50, Math.pow(v, .8)), a = u * TAU, p = surf(a, hy(Math.max(y, .0)), .0085), k = smooth(-.06, .03, y);
    return [p.x * mix(.72, 1, k), hy(y) - D.hip, p.z * mix(.72, 1, k)]; }, (u, v) => [u * 7.4, v * 1.3]), m); band(-.74, .74, .47, .82, .0115, m); band(-.34, .34, .56, .70, .0150, m);
    band(-PI, PI, .465, .515, .0125, m, null, 64, 4); add(torso, roll(.082 * cw, top - D.hip - .012, .016), clothMat('knit', OF.trim));
    for (const s of [-1, 1]) { const P = new THREE.CatmullRomCurve3([[.56, .74], [.60, .86], [.95, .965], [1.9, .965], [2.55, .84], [2.85, .5]].map(p => V3(...p)));
      add(torso, sheet(4, hi ? 36 : 14, (u, v) => { const q = P.getPoint(v), y = hy(q.y); return surf(s * q.x + (u - .5) * .036 / Math.max(.06, rAt(y)), y, .0155).toArray(); },
      (u, v) => [u * .3, v * 3]), m); button(s * .56, .765, .0135, null, .019); }
    if (hi) for (const [a0, y0, a1, y1] of [[-.70, .80, .70, .80], [-.30, .685, .30, .685]]) for (let i = 0; i < 34;
      i++) { const p = surf(mix(a0, a1, (i + .5) / 34), hy(y0), y0 > .75 ? .0125 : .0160);
      st.add(softBox(.0012, .0016, .0046, .0006), M4(p.x, p.y, p.z, 0, -mix(a0, a1, (i + .5) / 34), 0), { c: 0xe0a24a }); } if (st.p.length) add(torso, st.geometry(), matte(), false); }
  if (type === 'tunic' || type === 'cape') { const lea = { c: OF.color2 }, y = .40;
    matB.add(lathe([[.0, -.017], [.008, -.015], [.010, 0], [.008, .015], [0, .017]].map(p => [p[0] + rAt(hy(y)) + .001, p[1]]), hi ? 64 : 24),
    M4(0, hy(y) - D.hip, 0, 0, 0, 0, EX, 1, 1), lea); const p = surf(0, hy(y), .013);
    for (const q of [[0, .0205, .046, .0065], [0, -.0205, .046, .0065], [.0205, 0, .0065, .046], [-.0205, 0, .0065, .046], [.004, 0, .034, .0045]]) goldB.add(softBox(.007, q[3], q[2],
    .0025), M4(p.x, p.y + q[1], q[0]), G); band(-PI, PI, .012, .075, .0045, clothMat('felt', OF.trim), null, 72, 4);
    band(-.10, .10, .60, .965, .0045, clothMat('felt', OF.trim), null, 8, 10); add(torso, roll(.086 * cw, top - D.hip - .016, .017, 1.25), clothMat('felt', OF.trim));
    if (hi) for (let i = 0; i < 3; i++) for (const s of [-1, 1]) { const a = surf(-s * .16, hy(.66 + i * .085), .008), b = surf(s * .16, hy(.70 + i * .085), .008),
    c = surf(0, hy(.68 + i * .085), .013); matB.add(tube([a, c, b], .0032, 10, 5), null, lea); } }
  if (type === 'raincoat') { const m = clothMat('rain', OF.color); band(-PI, PI, .0, .055, .0045, m, null, 72, 4); band(-.17, .17, .02, .93, .006, m, null, 10, 24);
    for (const k of [.22, .44, .66]) button(.07, k, .0155, OF.color2, .012);
    add(torso, sheet(hi ? 72 : 24, hi ? 20 : 10, (u, v) => { const a = u * TAU, back = .5 - .5 * Math.cos(a), mm = mix(.018, .046, back ** 1.5), b = v * TAU,
    q = .098 * cw + .016 * back + Math.cos(b) * mm * 1.05; return [Math.cos(a) * q * EX - .012 * back, top - D.hip - .020 + Math.sin(b) * mm - .010 * back, Math.sin(a) * q]; }), m);
    for (const s of [-1, 1]) band(s * .95 - .28, s * .95 + .28, .20, .265, .008, m, null, 12, 4); }
  if (type === 'apron') { const m = clothMat('felt', OF.trim); band(-1.05, 1.05, -.07, .47, .013, m, null, 34, 14, .004); band(-.46, .46, .46, .82, .012, m, null, 20, 8);
    band(-.42, .42, .17, .33, .0165, m, null, 14, 5); const tie = { c: OF.color2 };
    matB.add(tube([...Array(33)].map((_, i) => surf(i / 32 * TAU, hy(.46), .015)), .0075, hi ? 64 : 28, 6), null, tie);
    for (const s of [-1, 1]) { matB.add(tube([surf(s * .42, hy(.80), .014), surf(s * .55, hy(.92), .013), surf(s * 1.3, top - .014, .016)], .0055, 14, 6), null, tie);
    matB.add(lick([surf(PI, hy(.46), .02), surf(PI + s * .22, hy(.52), .045), surf(PI + s * .38, hy(.42), .035), surf(PI + s * .1, hy(.45), .02)], .010,
    t => .6 + .6 * Math.sin(PI * t), 14, 6), null, tie); } add(torso, roll(.086 * cw, top - D.hip - .014, .018, 1.2), clothMat('felt', OF.color)); }
  const soft = { cape: { value: V3() }, scarf: { value: V3() } };
  if (OF.cape || wears('cape')) { const c = OF.cape ?? (o.cape === true ? 0xa82a30 : o.cape), m = clothMat('felt', c, { bend: soft.cape }), a0 = 62 * DEG, a1 = 298 * DEG;
    add(torso, sheet(hi ? 84 : 32, hi ? 30 : 12, (u, v) => { const a = mix(a0, a1, u), w = 1 - v, y = mix(top - .030, hem + .012, w),
    r = Math.max(rAt(y), .10 * W) + .014 + .050 * w + smooth(0, .4, w) * .007 * (1.4 * Math.sin(u * 34) + Math.sin(u * 19 + 2)) + smooth(.2, .7, w) * .030 * Math.sin(a) ** 2;
    return [Math.cos(a) * r * EX, y - D.hip, Math.sin(a) * r]; }, (u, v) => [u * 6, v * 2.4], (u, v) => mix(1, .72, smooth(.75, 1, v)), (u, v) => [u, 1 - v]), m);
    add(torso, sheet(hi ? 60 : 24, 10, (u, v) => { const a = mix(48 * DEG, 312 * DEG, u), b = v * TAU, q = .100 * cw + Math.cos(b) * .016,
      e = Math.sqrt(Math.sin(PI * clamp(u, .001, .999))); return [Math.cos(a) * (.100 * cw + (q - .100 * cw) * Math.min(1, e * 2)) * EX,
      top - D.hip - .024 + Math.sin(b) * .021 * Math.min(1, e * 2), Math.sin(a) * (.100 * cw + (q - .100 * cw) * Math.min(1, e * 2))]; }), clothMat('felt', c));
      for (const s of [-1, 1]) { const p = V3(Math.cos(50 * DEG) * .112 * cw * EX, top - D.hip - .030, s * Math.sin(50 * DEG) * .112 * cw);
      goldB.add(ball(1, 14, 10), M4(p.x, p.y, p.z, 0, -s * 50 * DEG, 0, .007, .0135, .0135), G);
      } goldB.add(tube([...Array(9)].map((_, i) => { const a = mix(-50, 50, i / 8) * DEG, dip = 1 - ((i - 4) / 4) ** 2, r = Math.max(.114 * cw, rAt(top - .03 - .020 * dip) + .012);
      return V3(Math.cos(a) * r * EX, top - D.hip - .032 - .020 * dip, Math.sin(a) * r); }), .0034, 20, 5), null, G); }
  if (wears('scarf')) { const c = o.scarf === true ? 0xc8503c : Array.isArray(o.scarf) ? o.scarf[0] : o.scarf,
    c2 = Array.isArray(o.scarf) ? o.scarf[1] : new THREE.Color(c).lerp(new THREE.Color(0xfff4e0), .75).getHex(), m = clothMat('knit', c), r = (type === 'jacket' ? .112 : .102) * cw;
    add(torso, roll(r, top - D.hip - .022, .030, .95, 0, undefined, .07), m); add(torso, roll(r - .006, top - D.hip + .004, .021, .8, 0, undefined, .10), m);
    const sm = clothMat('knit', c, { pat: 1, c2, bend: soft.scarf });
      for (const [th, L, y0, off] of [[.42, .19, .024, .030], [.60, .13, .020, .036]]) add(torso,
      sheet(10, hi ? 24 : 10, (u, v) => { const w = 1 - v, y = top - y0 - w * L, a = th + (u - .5) * .062 / Math.max(.09, rAt(y)),
      p = surf(a, Math.max(y, hem), off + .008 * Math.cos((u - .5) * PI) + .004 * Math.sin(w * 7)); return [p.x, y - D.hip, p.z]; }, (u, v) => [u * 8, v * L / .0125], undefined,
      (u, v) => [0, 1 - v]), sm); }
  if (wears('bow')) { const c = o.bow === true ? 0xc02a3a : o.bow, x = (type === 'jacket' ? .125 : .112) * cw, y = top - D.hip - .040;
    for (const s of [-1, 1]) { matB.add(ball(1, 18, 12), M4(x, y, s * .034, s * .25, s * .25, 0, .013, .022, .034), { c });
    matB.add(lick([[x + .002, y - .004, s * .006], [x + .008, y - .030, s * .020], [x + .010, y - .055, s * .030]], .013, t => .7 + .4 * t, 8, 8), null, { c });
    } matB.add(ball(1, 14, 10), M4(x + .008, y, 0, 0, 0, 0, .010, .011, .011), { c }); }
  const bell = grp(torso, .118 * cw + .012, top - D.hip - .038, 0); if (wears('bell')) { const B = new Builder(), b = .036, c = { c: o.bell === true ? GOLD : o.bell };
    B.add(lathe([[0, 1], [.3, .97], [.65, .76], [.93, .38], [1, .08], [1.09, .06], [1.09, -.06], [1, -.08], [.93, -.38], [.65, -.76], [.3, -.97], [0, -1]].reverse(), hi ? 32 : 16),
    M4(0, -b * 1.12, 0, 0, 0, 0, b), c); B.add(new THREE.TorusGeometry(.0095, .0032, 8, 16), M4(0, .003, 0), c); add(bell, B.geometry(), gold()); const K = new Builder();
    K.add(softBox(.02, .05, .0075, .003), M4(.022, -b * 1.75, 0), { c: 0x180b06 }); for (const s of [-1, 1]) K.add(ball(.0085, 8, 6), M4(.026, -b * 1.3, s * .014), { c: 0x180b06 });
    add(bell, K.geometry(), matte(), false); }
  if (bot && bare) { const B = new Builder(); add(torso, outward(sheet(hi ? 64 : 28, hi ? 40 : 18, (u, v) => { const p = PT[Math.round(v * 200)], a = u * TAU, c = Math.cos(a),
    s = Math.sin(a), q = Math.pow(Math.abs(c) ** 3 + Math.abs(s) ** 3, -1 / 3); return [c * p.x * q * .94, p.y - D.hip, s * p.x * q * .94]; }, undefined, () => C.coat)), metalMat());
    const x = .163 * W;
    B.add(softBox(.02, H * .34, .17 * W, .009, 2), M4(x, hy(.55) - D.hip, 0), { c: C.belly });
      B.add(softBox(.02, H * .24, .115 * W, .006, 2), M4(x + .006, hy(.55) - D.hip, 0), { c: 0x26333a });
      for (const [y, r] of [[.02, .174], [.86, .138]]) B.add(new THREE.TorusGeometry(r * W, .0055, 8, hi ? 48 : 20), M4(0, hy(y) - D.hip, 0, PI / 2, 0, 0), { c: C.hand });
      for (const s of [-1, 1]) for (const y of [.42, .68]) B.add(ball(1, 10, 8), M4(x + .009, hy(y) - D.hip, s * .076 * W, 0, 0, 0, .004, .006, .006), { c: C.hand });
      add(torso, B.geometry(), metalMat());
    const Lt = new Builder(); [[-.034, .6, 0xff6a50], [0, .6, 0xffc850],
      [.034, .6, 0x7af0a0]].forEach(([z, y, c]) => Lt.add(ball(1, 14, 10), M4(x + .016, hy(y) - D.hip, z, 0, 0, 0, .006, .0105, .0105), { c }));
      for (let i = 0; i < 7; i++) Lt.add(softBox(.003, .008 + .014 * hash(i + 3), .007, .001), M4(x + .0165, hy(.49) - D.hip + .006, (i - 3) * .0125), { c: C.eye });
      add(torso, Lt.geometry(), lights(), false); }
  if (goldB.p.length) add(torso, goldB.geometry(), gold()); if (matB.p.length) add(torso, matB.geometry(), matte());

  /* ----- tail ----- */
  const tail = grp(torso, -.160 * W, hem - D.hip + (OF.cape || wears('cape') ? -.012 : type === 'tunic' || type === 'cape' || type === 'raincoat' ? .075 : .050), 0),
    tailBend = { value: V3() }, tk = SP.tail; let tailAmp = .3;
  { const F = (g, len, more) => pelt(tail, outward(g), { furry: 1, len, shells, dens: dB, bend: tailBend, comb: [-.3, .2, 0], ...more }), n = hi ? 30 : 12, m = hi ? 30 : 12;
    if (tk === 'puff' && woolly) { const L = []; for (let i = 0; i < 13; i++) { const y = 1 - 2 * (i + .5) / 13, r = Math.sqrt(1 - y * y), a = i * GOLDEN,
      d = V3(Math.cos(a) * r, y, Math.sin(a) * r); L.push({ p: V3(-.030, .008, 0).addScaledVector(d, .026), n: d, s: .026 }); } wool(tail, L, hi ? 1 : 2, C.coat.getHex(), hi ? 12 : 0); }
    else if (tk === 'puff' || tk === 'nub') { const r = tk === 'puff' ? .046 : .036;
      F(sheet(n, m, (u, v) => { const a = u * TAU, e = (v - .5) * PI; return [-.024 + Math.cos(a) * Math.cos(e) * r, .006 + Math.sin(e) * r, Math.sin(a) * Math.cos(e) * r]; },
      undefined, () => tk === 'puff' ? C.belly : C.tail, () => [1, 0]), .020); tailAmp = .25; }
    else if (tk === 'brush') { F(along([[.02, 0, 0], [-.07, -.030, 0], [-.17, -.005, 0], [-.235, .085, 0], [-.235, .190, 0], [-.200, .255, 0]],
      t => .016 + .058 * Math.pow(Math.sin(PI * Math.pow(clamp(t, 0, 1), 1.25)), .8) * (t < .999 ? 1 : 0) - .016 * smooth(.9, 1, t), hi ? 50 : 20, hi ? 32 : 14,
      t => C.tail.clone().lerp(C.belly, smooth(.66, .74, t)), t => 1.2 * smooth(1.0, .97, t) + .01), .021, { lay: 1.1 }); tailAmp = .55; }
    else if (tk === 'long') { F(along([[.02, 0, 0], [-.07, -.045, 0], [-.16, -.040, .01], [-.215, .05, .02], [-.215, .16, .01], [-.255, .235, -.01], [-.30, .245, -.02]],
      t => .0195 * (t > .985 ? .55 : 1) * (t > .999 ? .05 : 1), hi ? 60 : 22, hi ? 18 : 9, t => C.tail.clone().lerp(C.tip, t > .86 ? 1 : .85 * smooth(.25, .5, Math.sin(t * 44)))),
      .010, {}); tailAmp = .8; }
    else if (tk === 'curl') { F(along([[.02, 0, 0], [-.06, .025, 0], [-.115, .095, 0], [-.105, .175, 0], [-.055, .195, 0]],
      t => .017 + .017 * Math.sin(PI * Math.pow(t, .9)) - .032 * smooth(.92, 1, t), hi ? 40 : 16, hi ? 22 : 10, t => C.tail.clone().lerp(C.tip, smooth(.62, .74, t)),
      t => .9 * smooth(1, .96, t) + .05), .016, {}); tailAmp = .9; }
    else if (tk === 'string') { pelt(tail, outward(along([[.02, 0, 0], [-.07, -.055, 0], [-.18, -.060, .02], [-.28, .0, .03], [-.31, .10, .0], [-.27, .18, -.03], [-.30, .245, -.03]],
      t => mix(.0115, .0038, t), hi ? 60 : 24, hi ? 12 : 7, () => C.tail)), { furry: 0, bend: tailBend }); tailAmp = .7; }
    else if (tk === 'corkscrew') { pelt(tail, outward(along([...Array(15)].map((_, i) => { const t = i / 14, a = t * TAU * 1.6, r = .026 * smooth(0, .2, t);
      return [-.004 - .060 * t, .004 + Math.sin(a) * r, (1 - Math.cos(a)) * r - .02 * smooth(0, .2, t)]; }), t => .0095 * (1 - .55 * t), hi ? 60 : 24, hi ? 12 : 7, () => C.tail)),
      { furry: 0, bend: tailBend }); } }

  /* ----- legs: thigh and shin of length 1, scaled by the IK ----- */
  const TH = (D.hip - .045) * .545, SH = TH, legs = [], LW = bare ? .102 : .114, lq = CK === 'denim' ? 'denim' : 'felt', pantsM = bare ? null : clothMat(lq, OF.pants);
  const limb = (r0, r1, n, c, rib = 0) => outward(sheet(hi ? 32 : 14, hi ? 28 : 15,
    (u, v) => { const a = u * TAU, e = v < .35 ? -r0 * Math.cos(v / .35 * PI / 2) : v > .65 ? 1 + r1 * Math.sin((v - .65) / .35 * PI / 2) : (v - .35) / .3,
    r = e < 0 ? Math.sqrt(Math.max(0, 1 - (e / r0) ** 2)) : e > 1 ? Math.sqrt(Math.max(0, 1 - ((e - 1) / r1) ** 2)) : 1,
    rad = mix(r0, r1, clamp(e, 0, 1)) * r * (1 + rib * Math.sin(v * TAU * 5)); return [Math.cos(a) * rad, -e, Math.sin(a) * rad]; }, (u, v) => [u * n, v * 1.2], () => c ?? 1, () => [1, 0]));
  const shoeC = OF.shoes, boots = type === 'raincoat' && shoeC;
  const shoeG = (y, k, upper) => sheet(hi ? 32 : 18, upper ? (hi ? 12 : 6) : 4, (u, v) => { const a = u * TAU, c = Math.cos(a), t = Math.sin(a), wd = .040 + .007 * c,
    L = c > 0 ? .078 : .048; let r, h; if (upper) { h = y + .046 * Math.sin(v * PI / 2) * (1 + .28 * smooth(.3, -.8, c)); r = Math.pow(Math.cos(v * PI / 2 * .93), .55);
    } else { h = y + v * .015; r = 1 + .05 * Math.sin(v * PI); } return [.004 + Math.sign(c) * Math.pow(Math.abs(c), .85) * L * r * k, h,
    Math.sign(t) * Math.pow(Math.abs(t), .85) * wd * r * k * W]; });
  const ones = g => { const n = g.attributes.position.count, a = new Float32Array(n * 2); for (let i = 0; i < n; i++) a[i * 2] = 1; g.setAttribute('aF', new THREE.BufferAttribute(a, 2)); return g; };
  for (const s of [-1, 1]) {
    const th = grp(root), sh = grp(root), ft = grp(root); ft.name = s > 0 ? 'footR' : 'footL';
    if (bot && bare) { add(th, limb(.30 * W, .28 * W, 4, C.hand, .16), metalMat()); add(sh, limb(.28 * W, .30 * W, 4, C.hand, .16), metalMat()); }
    else if (bare) { const f = { furry: 1, len: .010 * Math.max(.4, FL || .7), shells: hi ? 10 : 0, dens: dB, scl: [LW, TH, LW] }; pelt(th, limb(.42 * W, .37 * W, 4, C.leg), f);
      pelt(sh, limb(.37 * W, .35 * W, 4, C.leg.clone().lerp(C.foot, .5)), f); }
    else { add(th, limb(.42 * W, .36 * W, 4), pantsM); add(sh, limb(.36 * W, .34 * W, 4), pantsM); }
    if (shoeC !== false && shoeC !== undefined) { const B = new Builder(), b0 = -.045, k1 = new THREE.Color(shoeC);
      B.add(shoeG(b0, 1.05, 0), null, { c: boots ? k1.clone().multiplyScalar(.55) : 0xf2e6d2 });
      B.add(sheet(26, 1, (u, v) => { const a = u * TAU, c = Math.cos(a); return [.004 + Math.sign(c) * Math.pow(Math.abs(c), .85) * (c > 0 ? .078 : .048) * 1.05 * v, b0 + .0005,
      Math.sign(Math.sin(a)) * Math.pow(Math.abs(Math.sin(a)), .85) * (.040 + .007 * c) * 1.05 * v * W]; }), null, { c: 0xdac8ac }); B.add(shoeG(b0 + .014, 1, 1), null, { c: k1 });
      if (boots) { B.add(lathe([[.044, -.018], [.047, .020], [.050, .046], [.054, .048], [.054, .058], [.046, .058]], hi ? 28 : 12), M4(.006, 0, 0, 0, 0, -.12, 1, 1, W), { c: k1 });
        } else if (hi) { for (let i = 0; i < 3; i++) B.add(tube([[.030 - i * .013, .006 + i * .0055, -.018], [.034 - i * .013, .013 + i * .0045, 0],
        [.030 - i * .013, .006 + i * .0055, .018]], .0026, 8, 5), null, { c: 0xf2e6d2 }); }
      add(ft, B.geometry(), boots ? gloss() : matte());
      if (!boots) { if (type === 'jacket') { const cuff = []; for (let i = 0; i < 11; i++) { const a = i / 11 * TAU, d = V3(Math.cos(a), 0, Math.sin(a));
        cuff.push({ p: V3(d.x * .036 * W, .022 + .004 * (i % 2), d.z * .036 * W), n: d, s: .0205 }); } wool(ft, cuff, 2, OF.trim);
        } else { const g = roll(.030 * W, .026, .0125, 1.1, 0, (u, v) => [u * 2, v]);
        add(ft, g, type === 'overalls' ? clothMat('denim', new THREE.Color(OF.pants).lerp(new THREE.Color(0xffffff), .35).getHex()) : pantsM); } } }
    else { const B = new Builder(), c = C.foot; if (bot) { B.add(shoeG(-.045, 1.06, 0), null, { c: 0x2c3438 }); B.add(shoeG(-.031, 1, 1), null, { c });
      add(ft, B.geometry(), metalMat()); } else { const b = ball(1, hi ? 26 : 12, hi ? 18 : 8); B.add(b, M4(.010, -.018, 0, 0, 0, 0, .058, .034, .043 * W), { c });
      for (const z of [-1, 0, 1]) B.add(b, M4(.052 - .008 * Math.abs(z), -.024, z * .025 * W, 0, 0, 0, .023, .021, .0165 * W), { c });
      pelt(ft, ones(B.geometry()), { furry: woolly ? 0 : 1, len: woolly ? 0 : .0055, shells: hi ? 8 : 0, dens: dB }); } }
    legs.push({ s, th, sh, ft });
  }

  /* ----- arms ----- */
  const arms = [], UA = .118 * (H / .36), FA = .105 * (H / .36), short = type === 'overalls' && of.sleeves !== 'long', aw = CK === 'quilt' ? 1 : .90;
  const sleeve = (r0, r1, L, n, q, c, rib = 0) => outward(sheet(hi ? 48 : 18, hi ? 30 : 12, (u, v) => { const a = u * TAU, tot = L + r0 + r1 * .4, e = v * tot - r0,
    r = e < 0 ? Math.sqrt(Math.max(0, 1 - (e / r0) ** 2)) : e > L ? Math.sqrt(Math.max(0, 1 - ((e - L) / (r1 * .4)) ** 2)) : 1,
    rad = mix(r0, r1, clamp(e / L, 0, 1)) * r * (1 + (CK === 'quilt' ? .13 * (quiltJS(u * n, v * q) - .7) : 0) + rib * Math.sin(v * TAU * 6));
    return [Math.cos(a) * rad, -e, Math.sin(a) * rad]; }, (u, v) => [u * n, v * q], () => c ?? 1, () => [1, 0]));
  const [qn, qv] = { quilt: [5, 3], knit: [24, 13], denim: [2.2, 1], felt: [2.2, .9], rain: [2.2, 1] }[CK] ?? [1, 1], shoulderZ = (bare ? .112 : .118) * W;
  for (const s of [-1, 1]) {
    const ua = grp(torso, 0, top - D.hip - .068, s * shoulderZ), fo = grp(ua, 0, -UA, 0), hand = grp(fo, 0, -FA, 0),
      fA = { furry: 1, len: .011 * Math.max(.4, FL || .7), shells: hi ? 10 : 0, dens: dB };
    if (bot && bare) { add(ua, sleeve(.040, .032, UA, 1, 1, C.hand, .09), metalMat()); add(fo, sleeve(.033, .036, FA, 1, 1, C.hand, .09), metalMat()); const B = new Builder();
      B.add(ball(1, 22, 16), M4(0, .004, 0, 0, 0, 0, .052, .046, .052), { c: C.belly }); add(ua, B.geometry(), metalMat()); }
    else if (bare) { pelt(ua, sleeve(.050 * Math.sqrt(W), .041, UA, 1, 1, C.arm), fA); pelt(fo, sleeve(.041, .040, FA, 1, 1, C.arm), fA);
      if (woolly) { const L = []; for (let i = 0; i < 16; i++) { const a = i * GOLDEN;
      L.push({ p: V3(Math.cos(a) * .040, -UA * (i + .5) / 16, Math.sin(a) * .040), n: V3(Math.cos(a), .2, Math.sin(a)).normalize(), s: .025 });
      } wool(ua, L, hi ? 1 : 2, C.coat.getHex(), hi ? 8 : 0); wool(fo, L.map(k => ({ ...k, p: V3(k.p.x * .9, k.p.y * FA / UA, k.p.z * .9) })), hi ? 1 : 2, C.coat.getHex(), hi ? 8 : 0); } }
    else { add(ua, sleeve(.060 * Math.sqrt(W) * aw, .052 * aw, UA, qn, qv), sleeveM);
      if (short) { pelt(fo, sleeve(.040, .038, FA, 1, 1, C.arm), fA);
      if (woolly) { const L = []; for (let i = 0; i < 16; i++) { const a = i * GOLDEN;
      L.push({ p: V3(Math.cos(a) * .036, -.02 - (FA - .02) * (i + .5) / 16, Math.sin(a) * .036), n: V3(Math.cos(a), .2, Math.sin(a)).normalize(), s: .024 });
      } wool(fo, L, hi ? 1 : 2, C.coat.getHex(), hi ? 8 : 0); } add(ua, roll(.040, -UA + .004, .012, .9, 0, (u, v) => [u * 20, v * 4]), clothMat('knit', OF.trim));
      } else add(fo, sleeve(.053 * aw, .057 * aw, FA, qn, qv * .85), sleeveM); }
    const cy = -.004; if (type === 'jacket') { const cu = [];
      for (let k = 0; k < 2; k++) for (let i = 0; i < 12; i++) { const a = (i + k * .5) / 12 * TAU, d = V3(Math.cos(a), 0, Math.sin(a));
      cu.push({ p: V3(d.x * .047, .004 - k * .019, d.z * .047), n: d.clone().setY(k ? -.4 : .3).normalize(), s: .0215 }); } wool(hand, cu, hi ? 1 : 2, OF.trim, hi ? 12 : 0); }
    else if (!bare && !short) add(hand, roll(.034, cy, .0165, 1.1, 0, (u, v) => [u * 24, v * 5]),
      type === 'sweater' ? clothMat('knit', OF.color2) : type === 'raincoat' ? shirtM : clothMat('felt', type === 'apron' ? OF.color : OF.trim));
    const b = new THREE.SphereGeometry(1, hi ? 24 : 12, hi ? 16 : 8), c = C.hand, c2 = c.clone().multiplyScalar(.86), B = new Builder();
    if (bot) { B.add(cyl(.026, .034, .03, 18), M4(0, -.016, 0), { c: C.belly }); B.add(b, M4(0, -.040, 0, 0, 0, 0, .030, .026, .030), { c });
      for (const [x, z, r] of [[.024, 0, .5], [-.012, .021, -.25], [-.012, -.021, -.25]]) { B.add(b, M4(x, -.062, z, z * -9, 0, r * .5, .0125, .022, .0125), { c });
      B.add(b, M4(x * .8, -.080, z * .8, 0, 0, 0, .0105, .0125, .0105), { c: C.belly }); } add(hand, B.geometry(), metalMat()); }
    else { B.add(b, M4(.002, -.044, 0, 0, 0, 0, .036, .036, .035), { c }); B.add(b, M4(.026, -.044, -s * .014, 0, 0, .75, .0145, .027, .015), { c });
      for (const k of [-1, 1]) B.add(b, M4(.004, -.066, k * .0165, k * -.10, 0, .1, .027, .031, .0185), { c: c2 });
      pelt(hand, ones(B.geometry()), { furry: furry && species !== 'pig' && species !== 'mouse' ? 1 : 0, len: .0045 * Math.min(1, FL), shells: hi && furry ? 8 : 0, dens: dB }); }
    arms.push({ s, ua, fo, hand });
  }

  /* ----- head ----- */
  const headG = grp(torso, 0, top - D.hip - .012, 0), head = grp(headG, .012, R * (bot ? .90 : woolly ? 1.04 : .99), 0); head.scale.setScalar(R);
  const uMo = { value: new THREE.Vector4() }, uEye = { value: new THREE.Vector4(0, 0, 1, 0) }, uIris = { value: V3(C.eye.r, C.eye.g, C.eye.b) }, eyes = [], brows = [], ears = [],
    EY = { y: -.055, z: .43, size: 1, ...SP.eye }, EH = .325 * D.eye * EY.size, EW = .262 * D.eye * EY.size, BOX = 4.2;
  const at = bot ? d => { const [a, b, c] = SP.skull.axes, k = Math.pow(Math.pow(Math.abs(d.x / a), BOX) + Math.pow(Math.abs(d.y / b), BOX) + Math.pow(Math.abs(d.z / c), BOX),
    -1 / BOX); return d.clone().multiplyScalar(k); } : skullOf(SP.skull);
  const hatO = wears('hat') && (typeof o.hat === 'object' ? o.hat : { type: o.hat }), hatC = hatO && pick(HATS, hatO.type, 'hat'),
    cover = (d, line = 30) => d.y > Math.sin(mix(-14, line, smooth(.15, .95, .5 + .5 * d.x / Math.max(1e-4, Math.hypot(d.x, d.z)))) * DEG);
  const flat = V3(), eyeAt = s => { const n = V3(.88, EY.y, s * EY.z).normalize(), p = at(n), fr = V3(.95, .02, s * .25).normalize();
    return { p, fr, right: V3(0, 1, 0).cross(fr).normalize() }; }, E1 = eyeAt(1);
  const marks = [...(o.marks === false ? [] : SP.marks ?? []).map(m => ({ c: C[m[0]], p: m[1], r: m[2], soft: m[3], side: m[4] })), ...(o.marks || [])], my = SP.mouth ?? [-.50, 1, 1],
    noseP = at(V3(.95, SP.nose?.[0] === 'snout' ? -.27 : -.30, 0));
  /* how long the fur is on the head: short on the muzzle, none at the eyes, the mouth and the nose */
  const furAt = p => { const z = Math.abs(p.z), q = V3(p.x, p.y, z).sub(E1.p), e = Math.hypot(q.dot(E1.right) / (EW * 1.12), q.y / (EH * 1.10)),
    m = Math.hypot(z / (.34 * my[1]), (p.y - my[0] + .06) / (.25 * my[1])), n = q.copy(p).sub(noseP).length();
    return p.x < .1 ? 1 : smooth(.98, 1.30, e) * mix(.0, 1, smooth(.75, 1.7, m)) * smooth(.12, .34, n) * mix(.55, 1, smooth(.5, 1.1, Math.hypot(z, p.y + .4))); };
  if (bot) robotHead(); else {
    const g = outward(sheet(hi ? 112 : 40, hi ? 80 : 28, (u, v) => { const a = u * TAU, e = (v - .5) * PI;
      return at(V3(Math.cos(a + PI) * Math.cos(e), Math.sin(e), Math.sin(a + PI) * Math.cos(e))).toArray(); }, undefined, () => C.face,
      (u, v) => { const a = u * TAU + PI, e = (v - .5) * PI, p = at(V3(Math.cos(a) * Math.cos(e), Math.sin(e), Math.sin(a) * Math.cos(e)));
      return [FL ? furAt(p) * (hatO?.type === 'beanie' && cover(p.clone().normalize()) ? .2 : 1) : 0, 0]; }));
    pelt(head, g, { furry, face: 1, len: .072 * FL, shells: FL ? shells : 0, dens, marks, comb: [noseP.x, noseP.y + .1, 0], combFrom: 1, mo: uMo, mouth: my, teeth: SP.teeth ?? 0,
      blush: SP.blush, mz: furry ? undefined : C.muzzle, hair: hi && FL ? (furry ? 6500 : 1500) : 0, hairW: .72 });
    if (woolly) { let L = headWool(at, hi ? 280 : 132); if (hatO?.type === 'beanie') L = L.filter(k => !cover(k.p.clone().normalize(), 34)); wool(head, L, hi ? 0 : 1, C.coat.getHex(), hi ? 38 : 0); }
    nose(); face(); if (D.horn && (o.horns ?? SP.horns ?? 0) || o.horns) { const k = (o.horns ?? SP.horns) * (o.horns ? 1 : D.horn);
      for (const s of [-1, 1]) { const h = add(head, hornGeo(k, hi, colors.horn ?? 0xf2cf94), gloss()); h.position.set(.06, .92 + .17 * k, s * (.66 + .16 * k));
      if (!woolly) h.position.multiplyScalar(.88); h.scale.z = s; h.rotation.set(s * .28, s * 1.12, 0, 'YXZ'); } }
  }
  function nose() {
    const [kind, w, h] = SP.nose, B = new Builder(), c = C.nose, p = noseP;
    if (kind === 'snout') { const g = sheet(hi ? 48 : 20, hi ? 16 : 8, (u, v) => { const a = u * TAU, e = v; const r = e < .4 ? 1 : 1 - smooth(.4, 1, e) ** 2.2,
      x = e < .4 ? mix(-.16, .085, e / .4) : .085 + .050 * Math.sin(PI / 2 * smooth(.4, .75, e)) - .012 * smooth(.75, 1, e);
      return [x, Math.sin(a) * h * (r * 1) * (1 + .06 * Math.cos(2 * a)), Math.cos(a) * w * r]; }); B.add(outward(g), M4(p.x + .02, p.y + .02, 0, 0, 0, .12), { c });
      for (const s of [-1, 1]) B.add(ball(1, 18, 12), M4(p.x + .150, p.y + .035, s * .098, 0, 0, .12, .016, .066, .038), { c: c.clone().multiplyScalar(.30) });
      const m = add(head, B.geometry(), matte()); return m; }
    const g = new THREE.SphereGeometry(1, hi ? 36 : 14, hi ? 24 : 10), P = g.attributes.position;
      for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), z = P.getZ(i), k = kind === 'small' ? .42 : kind === 'ball' ? .16 : .24;
      P.setXYZ(i, x * h * (kind === 'ball' ? 1.05 : 1), y * h + (y > 0 ? .012 * z * z : 0), z * w * (1 + k * y)); } g.computeVertexNormals();
      B.add(g, M4(p.x + .028 + (kind === 'ball' ? .02 : 0), p.y - .005 + (furry ? .02 : 0), 0, 0, 0, .10), { c });
      if (kind === 'ball' && hi) for (const s of [-1, 1]) B.add(ball(1, 12, 8), M4(p.x + .048 + h * .80, p.y - h * .34, s * w * .42, 0, s * -.5, 0, .012, h * .20, w * .15),
      { c: c.clone().multiplyScalar(.35) }); add(head, B.geometry(), gloss());
    if (SP.whiskers) { const K = new Builder(); for (const s of [-1, 1]) for (let i = 0; i < 3; i++) { const q = at(V3(.80, -.42 - .055 * i, s * .36)),
      L = (.62 - .05 * i) * SP.whiskers; K.add(lick([q, [q.x - .02, q.y + .05 - .07 * i, q.z + s * L * .5], [q.x - .16, q.y + .03 - .13 * i, q.z + s * L]], .0085, t => 1 - .85 * t, 12,
      5), null, { c: 0xf4efe8 }); } add(head, K.geometry(), matte(), false); }
  }
  function face() {
    const eyeM = eyeMat({ uEye, uIris }), skin = markAt(marks, E1.p, C.face.clone()), bc = C.brow, thick = age === 'elder' ? .060 : age === 'adult' ? .048 : .042;
    for (const s of [-1, 1]) {
      const { p, fr } = eyeAt(s), e = grp(head); e.position.copy(p).addScaledVector(fr, -.095); e.quaternion.setFromRotationMatrix(new THREE.Matrix4().lookAt(fr, V3(), up));
        const eb = add(e, once('eyeb' + hi, () => new THREE.SphereGeometry(1, hi ? 40 : 20, hi ? 28 : 14)), eyeM, false); eb.scale.set(EW, EH, .155);
      const uLid = { value: new THREE.Vector4() }, uLid2 = { value: new THREE.Vector2(0, -s) },
        lid = add(e, eb.geometry, lidMat({ uLid, uLid2, uSk: { value: V3(skin.r, skin.g, skin.b) } }), false); lid.scale.set(EW * 1.09, EH * 1.075, .172); eyes.push({ s, e, uLid, uLid2 });
      const bn = V3(.84, .385 + (EY.y + .055) + .30 * (EH / .325 - 1) * .8, s * .385).normalize(), bp = at(bn), b = grp(head); b.position.copy(bp).addScaledVector(bn, .034 + .022 * FL);
        b.quaternion.setFromRotationMatrix(new THREE.Matrix4().lookAt(bn, V3(), up));
        const bm = add(b, paint(lick([[s * .13, -.022, -.018], [s * .05, .012, .004], [-s * .05, .012, .004], [-s * .13, -.028, -.022]], thick,
        t => .45 + .6 * Math.sin(PI * Math.pow(t, .8)), hi ? 18 : 8, hi ? 10 : 6), bc), matte(), false); brows.push({ s, b, bm, y: b.position.y });
      const E = SP.ear, ear = grp(head, E.at[0], E.at[1], s * E.at[2]), turnE = grp(ear), uBend = { value: V3() }; turnE.rotation.y = -s * E.face * DEG;
      pelt(turnE, earGeo(E, C, hi, furry), { furry, len: .050 * FL, shells: furry ? (hi ? 9 : 3) : 0, dens: dens * 1.5, comb: [0, 1, 0], bend: uBend });
        ears.push({ s, ear, uBend, E, face: E.face * DEG });
    }
  }
  function robotHead() {
    const g = outward(sheet(hi ? 96 : 40, hi ? 72 : 30, (u, v) => { const a = u * TAU, e = (v - .5) * PI;
      return at(V3(Math.cos(a) * Math.cos(e), Math.sin(e), Math.sin(a) * Math.cos(e))).toArray(); }, undefined, () => C.coat)); add(head, g, metalMat());
    const rr = a => { const c = Math.cos(a), s = Math.sin(a), k = Math.pow(Math.pow(Math.abs(c), 4) + Math.pow(Math.abs(s), 4), -.25); return [s * k * .53, c * k * .79]; },
      uLid = { value: new THREE.Vector4() }, uLid2 = { value: new THREE.Vector2() }; eyes.push({ s: 1, e: null, uLid, uLid2 });
    add(head, outward(sheet(hi ? 64 : 32, 10, (u, v) => { const [y, z] = rr(u * TAU); return [.955 + .050 * (1 - v * v), y * v, z * v]; })),
      screenMat({ ...HL, uMo, uEye, uIris, uLid, uSk: { value: V3(C.face.r, C.face.g, C.face.b) } }), false);
    const B = new Builder(); B.add(tube([...Array(65)].map((_, i) => { const [y, z] = rr(i / 64 * TAU); return [.945, y * 1.02, z * 1.02]; }), .045, hi ? 128 : 48, hi ? 10 : 6), null,
      { c: C.belly }); for (const s of [-1, 1]) { B.add(cyl(.30, .33, .10, hi ? 36 : 16), M4(-.05, 0, s * 1.09, s * PI / 2, 0, 0), { c: C.hand });
      B.add(cyl(.19, .24, .09, hi ? 36 : 16), M4(-.05, 0, s * 1.17, s * PI / 2, 0, 0), { c: C.ear }); } B.add(cyl(.13, .20, .10, 20), M4(-.05, .82, 0), { c: C.hand });
      for (const s of [-1, 1]) for (const y of [-1, 1]) B.add(ball(.032, 10, 8), M4(-.60, y * .45, s * 1.045), { c: C.hand }); add(head, B.geometry(), metalMat());
    { const N = new Builder(); N.add(lathe([...Array(25)].map((_, i) => [.30 + .035 * Math.sin(i / 24 * TAU * 4), -1.12 + .40 * i / 24]), 28), null, { c: C.hand });
      add(head, N.geometry(), metalMat()); } const ant = grp(head, -.05, .84, 0), A = new Builder();
      A.add(tube([...Array(49)].map((_, i) => { const t = i / 48, a = t * TAU * 5; return [Math.cos(a) * .045, t * .26, Math.sin(a) * .045]; }), .014, hi ? 120 : 50, 6), null,
      { c: C.hand }); A.add(cyl(.02, .02, .2, 8), M4(0, .33, 0), { c: C.hand }); add(ant, A.geometry(), metalMat()); const L = new Builder();
      L.add(ball(.105, 22, 16), M4(0, .48, 0), { c: C.inner }); add(ant, L.geometry(), lights(), false); ears.push({ s: 0, ear: ant });
  }
  if (hatO) hat(); if (wears('glasses') ?? (age === 'elder' && !bot && o.glasses !== false)) { const B = new Builder(), c = o.glasses && o.glasses !== true ? o.glasses : GOLD,
    k = EY.size * D.eye / .84; for (const s of [-1, 1]) { const p = eyeAt(s).p;
    B.add(new THREE.TorusGeometry(.30 * k, .022, 8, hi ? 40 : 20), M4(p.x + .13, p.y, p.z, 0, PI / 2 - s * .30, 0), { c });
    B.add(tube([[p.x + .06, p.y + .03, s * (Math.abs(p.z) + .28 * k)], [.35, .10, s * (at(V3(.35, .10, 1)).z + .05)], [-.1, .16, s * (at(V3(-.1, .16, 1)).z + (woolly ? .12 : .02))]],
    .018, 12, 6), null, { c }); } const p = eyeAt(1).p; B.add(tube([[p.x + .20, p.y + .02, -.13], [p.x + .235, p.y + .06, 0], [p.x + .20, p.y + .02, .13]], .02, 10, 6), null, { c });
    add(head, B.geometry(), gold()); }
  if (wears('beard')) { const L = [], c = o.beard === true ? 0xffffff : o.beard, x = noseP.x - .12, y0 = my[0] - .30;
    for (let j = 0; j < 5; j++) for (let i = 0; i < 9 - j; i++) { const w = (i - (8 - j) / 2) / 4.5;
    L.push({ p: V3(x - .30 * w * w + .02 * j, y0 - j * .19 + .34 * w * w, w * .82 * (1 - j * .12)), n: V3(1, -.3, w).normalize(), s: .165 }); } for (const s of [-1, 1]) for (let i = 0;
    i < 4; i++) L.push({ p: V3(noseP.x + .02 - .07 * i, my[0] + .115 - .050 * i * i, s * (.115 + .110 * i)), n: V3(1, .2, s * .4).normalize(), s: .092 - .008 * i });
    wool(head, L, hi ? 0 : 2, c, hi ? 30 : 0); }
  if (wears('flower')) { const F = new Builder(), c = o.flower === true ? 0xff5a78 : o.flower, q = at(V3(.42, .80, -.52)).multiplyScalar(woolly ? 1.22 : 1.08);
    F.push(M4(q.x, q.y, q.z, 0, .95, 0).multiply(M4(0, 0, 0, -.5, 0, 0)));
    for (let i = 0; i < 5; i++) { const a = i / 5 * TAU + .3; F.add(ball(1, 16, 12), M4(Math.cos(a) * .155, Math.sin(a) * .155, .0, 0, 0, a, .15, .125, .05), { c });
    } F.add(ball(.075, 12, 10), M4(0, 0, .045), { c: 0xffd45a });
    for (let i = 0; i < 2; i++) F.add(ball(1, 10, 8), M4(.26 * (i ? 1 : -.6), -.24, -.06, 0, 0, i ? -.7 : -2.2, .16, .06, .025), { c: 0x3f8a4a }); add(head, F.geometry(), matte()); }
  function hat() {
    const c = hatO.color ?? hatC[0], c2 = hatO.color2 ?? hatC[1], t = hatO.type, lift = woolly ? .16 : bot ? 0 : .02, topEars = !bot && SP.ear.at[1] > .5 && SP.ear.shape !== 'flap',
      k = topEars && t !== 'beanie' ? .76 : 1, y0 = at(V3(0, 1, 0)).y + lift, g = grp(head, topEars ? .06 : 0, y0 - (topEars ? .05 : bot ? .03 : .16), 0), B = new Builder(),
      Z = new Builder(), n = hi ? 56 : 24; g.rotation.z = -.05; g.scale.setScalar(k);
    const L = (pts, c, m = matte()) => add(g, sheet(n, pts.length - 1, (u, v) => { const p = pts[Math.round(v * (pts.length - 1))], a = u * TAU;
      return [Math.cos(a) * p[0], p[1], Math.sin(a) * p[0]]; }, (u, v) => [u * 5, v * 2], () => m === matte() || m === gold() ? col(c) : 1), m),
      curve = pts => new THREE.CatmullRomCurve3(pts.map(p => V3(p[0], p[1], 0)), false, 'centripetal').getPoints(hi ? 36 : 14).map(p => [p.x, p.y]);
    if (t === 'beanie') { const kk = woolly ? 1.20 : 1.05 + .05 * FL, brim = u => { const fr = .5 + .5 * Math.cos(u * TAU); return mix(-14, 34, smooth(.15, .95, fr)) * DEG; },
      on = (u, el, r) => at(V3(Math.cos(u * TAU) * Math.cos(el), Math.sin(el), Math.sin(u * TAU) * Math.cos(el))).multiplyScalar(r);
      add(head, sheet(n, hi ? 26 : 12, (u, v) => { const el = mix(brim(u), PI / 2, v); return on(u, el, kk + .07 * Math.sin(PI * v) + .10 * v).toArray(); },
      (u, v) => [u * 60, v * 22]), clothMat('knit', c, { pat: 1, c2 }));
      add(head, sheet(n, 12, (u, v) => { const b = v * TAU, p = on(u, brim(u) + .02 + .10 * Math.sin(b), kk + .035 + .055 * Math.cos(b)); return p.toArray(); },
      (u, v) => [u * 60, v * 9]), clothMat('knit', c2)); const P = []; for (let i = 0; i < 24; i++) { const y = 1 - 2 * (i + .5) / 24, r = Math.sqrt(1 - y * y), a = i * GOLDEN,
      d = V3(Math.cos(a) * r, y, Math.sin(a) * r); P.push({ p: V3(0, y0 - lift + (woolly ? .40 : .33), 0).addScaledVector(d, .17), n: d, s: .11 }); } wool(head, P, hi ? 1 : 2, c2,
      hi ? 24 : 0); return; }
    if (t === 'straw') { const wv = a => .05 * Math.sin(a * 2) + .02 * Math.sin(a * 5);
      B.add(sheet(n, 14, (u, v) => { const a = u * TAU, r = mix(.62, 1.42, v), rg = .010 * Math.sin(v * 60);
      return [Math.cos(a) * r, wv(a) * v * 1.6 - .10 * v * v + rg, Math.sin(a) * r]; }), null, { c });
      B.add(sheet(n, 24, (u, v) => { const a = u * TAU, e = v * PI / 2, r = .68 * Math.pow(Math.cos(e), .55), rg = .010 * Math.sin(v * 70);
      return [Math.cos(a) * (r + rg), .46 * Math.pow(Math.sin(e), .8) + .0, Math.sin(a) * (r + rg)]; }), null, { c });
      B.add(lathe([[.690, .02], [.715, .05], [.705, .13], [.670, .16]], n), null, { c: c2 }); }
    if (t === 'cap') { const m = clothMat('felt', c); add(g, sheet(n, 16, (u, v) => { const a = u * TAU, e = v * PI / 2, r = .86 * Math.pow(Math.cos(e), .72);
      return [Math.cos(a) * r * 1.02 - .05, -.12 + .64 * Math.pow(Math.sin(e), .9), Math.sin(a) * r]; }, (u, v) => [u * 5, v * 2]), m);
      add(g, sheet(28, 8, (u, v) => { const a = mix(-1.05, 1.05, u), r = .82 + .62 * v * Math.pow(Math.cos(a * .9), .6);
      return [Math.cos(a) * r - .05, -.10 - .10 * v * v - .14 * Math.sin(a) ** 2 * v, Math.sin(a) * mix(.86, .80, v)]; }, (u, v) => [u * 2, v]), clothMat('felt', c2));
      B.add(ball(.06, 14, 10), M4(-.05, .53, 0), { c: c2 }); }
    if (t === 'top') { L(curve([[1.0, .06], [1.04, .03], [.98, -.01], [.62, .0], [.60, .06], [.58, .5], [.64, .95], [.60, .98], [0, .985]]), c);
      B.add(lathe([[.600, .05], [.625, .06], [.605, .24], [.585, .25]], n), null, { c: c2 }); }
    if (t === 'wizard') { const m = clothMat('felt', c), bendx = y => -.34 * Math.max(0, y - .35) ** 1.5;
      add(g, sheet(n, 30, (u, v) => { const a = u * TAU, y = -.02 + 1.55 * v, r = .72 * Math.pow(1 - v, .92) * (1 + .05 * Math.sin(v * 22) * (1 - v)) + .012 * (1 - v);
      return [Math.cos(a) * r + bendx(y), y, Math.sin(a) * r]; }, (u, v) => [u * 5, v * 3]), m);
      add(g, sheet(n, 8, (u, v) => { const a = u * TAU, r = mix(.68, 1.34, v); return [Math.cos(a) * r, -.02 - .05 * v + .06 * Math.sin(a * 3 + 1) * v, Math.sin(a) * r]; },
      (u, v) => [u * 7, v]), m); B.add(lathe([[.715, -.01], [.735, .04], [.700, .13], [.665, .135]], n), null, { c: c2 });
      for (let i = 0; i < 12; i++) { const a = i * GOLDEN + .5, v = .18 + .6 * i / 12, r = .72 * Math.pow(1 - v, .92) + .012, y = -.02 + 1.55 * v;
      for (let q = 0; q < 5; q++) { const b = q / 5 * TAU; Z.add(ball(1, 6, 5),
      M4(0, 0, 0).multiply(M4(Math.cos(a) * r + bendx(y), y, Math.sin(a) * r, 0, -a, .45).multiply(M4(0, Math.cos(b) * .035, Math.sin(b) * .035, b, 0, 0, .012, .042, .014))), { c: c2 }); } } }
    if (t === 'crown') { Z.add(sheet(n * 2, 8, (u, v) => { const a = u * TAU, w = Math.abs((u * 7) % 1 - .5) * 2, h = mix(.16, .52, Math.pow(1 - w, 1.0)), r = .60 + .10 * v;
      return [Math.cos(a) * r, -.06 + h * v, Math.sin(a) * r]; }), null, { c }); Z.add(new THREE.TorusGeometry(.605, .045, 10, n), M4(0, -.05, 0, PI / 2, 0, 0), { c });
      for (let i = 0; i < 7; i++) { const a = (i + .5) / 7 * TAU; Z.add(ball(.05, 12, 10), M4(Math.cos(a) * .705, .48, Math.sin(a) * .705), { c });
      B.add(ball(1, 12, 10), M4(Math.cos(a) * .635, .07, Math.sin(a) * .635, 0, -a, 0, .03, .06, .05), { c: c2 }); } }
    if (t === 'chef') { const m = clothMat('felt', c); add(g, sheet(n, 6, (u, v) => { const a = u * TAU, r = .66 + .02 * v; return [Math.cos(a) * r, -.10 + .42 * v, Math.sin(a) * r]; },
      (u, v) => [u * 5, v]), m); add(g, sheet(hi ? 96 : 32, 18, (u, v) => { const a = u * TAU, e = mix(-1.0, PI / 2, v), pf = 1 + .055 * Math.cos(a * 9) * Math.cos(e),
      r = (.60 + .30 * Math.max(0, Math.cos(e))) * (e > .3 ? Math.pow(Math.cos((e - .3) / (PI / 2 - .3) * PI / 2), .6) : 1) * pf;
      return [Math.cos(a) * r, .55 + .30 * Math.sin(e), Math.sin(a) * r]; }, (u, v) => [u * 5, v * 2]), m); }
    if (B.p.length) add(g, B.geometry(), matte()); if (Z.p.length) add(g, Z.geometry(), gold());
  }

  /* ----- what is in the hand ----- */
  let H0 = o.holds ?? null, carry = null, how = 'up', lan = null, stick = null, tip = null, cap = null, light = null, glowY = 0; const uL = { value: new THREE.Vector2(1, 0) };
  if (H0 === 'lantern') held(); else if (typeof H0 === 'string') throw new Error(`makeCritter: holds is 'lantern' or an Object3D, not '${H0}'`);
    else if (H0) { const q = H0.isObject3D ? { object: H0 } : H0; if (!q.object?.isObject3D) throw new Error('makeCritter: holds needs an Object3D or { object: Object3D, how, glow }');
    how = q.how ?? 'up'; if (!['up', 'hang', 'both'].includes(how)) throw new Error(`makeCritter: no way to hold '${how}'. There are: up, hang, both`);
    carry = grp(how === 'hang' ? root : torso); carry.add(q.object);
    q.object.traverse(x => { if (!x.isMesh) return; x.material = [].concat(x.material).map(m => m === setMat ? setActorMat : m.isShaderMaterial ? m : actor(m));
    if (x.material.length === 1) x.material = x.material[0]; }); if (how === 'hang') lan = carry; if (q.glow) { glowY = q.glow.y ?? 0; shine(q.glow, carry); } }
  function shine(g, at_) { const c = new THREE.Color(g.color ?? 0xffa24a), l = lamp(0, -50, 0, { color: g.color ?? 0xffa24a, i: 0, range: g.range ?? 3, group: g.group ?? 0, pri: 6 }),
    slot = lanternsLit.length; light = { l, c, i: g.i ?? 1, at: at_ }; lanternsLit.push(light);
    const q = V3(), d = V3(); BEFORE_CAMERA.push(() => { at_.updateWorldMatrix(true, false); q.set(0, glowY, 0).applyMatrix4(at_.matrixWorld);
      d.set(.10, .03, .12).transformDirection(root.matrixWorld).multiplyScalar((.15 + .13 * runNow) * S); q.add(d);
      const f = uL.value.x * light.i * (.94 + .06 * Math.sin(U.uT.value * 17 + slot) * Math.sin(U.uT.value * 6.1 + 1)) * (group.visible ? 1 : 0); l.p.set(q.x, q.y + .06, q.z);
      l.i = .42 * f; if (slot < 3) { HL.uHL.value[slot].copy(q); HL.uHC.value[slot].set(c.r, c.g, c.b).multiplyScalar(.30 * f * (power[l.group] ?? 1)); } }); }
  function held() {
    const LO = { style: 'storm', color: null, glow: 0xffa24a, i: 1, range: 3, group: 0, ...(o.lantern ?? NO) }, paper = LO.style === 'paper';
      if (!paper && LO.style !== 'storm') throw new Error(`makeCritter: no lantern style '${LO.style}'. There are: storm, paper`); how = 'lantern';
      const Z = new Builder(), LC = new THREE.Color(LO.color ?? (paper ? 0xf5521f : 0x2f4a4a)); let LY, LR, body;
    lan = grp(root); lan.name = 'lantern';
    if (paper) {
      LR = .142; stick = grp(torso); const B = new Builder(), L0 = -.075, L1 = .30;
        B.add(lick([[L0, 0, 0], [0, 0, 0], [.16, .006, 0], [L1, -.006, 0]], .0092, t => 1 - .32 * t, 26, 9), null, { c: 0x9a6a2c });
        for (const x of [-.055, -.01, .05, .105, .165, .215, .26]) B.add(new THREE.TorusGeometry(.0088 * (1 - .28 * (x + .07) / .37), .0021, 6, 12), M4(x, .002, 0, 0, PI / 2, 0),
        { c: 0x5e3b16 }); B.add(new THREE.TorusGeometry(.0085, .0024, 6, 14), M4(L1 + .004, -.012, 0), { c: GOLD }); add(stick, B.geometry(), gloss()); tip = grp(stick, L1 + .004, -.020, 0);
      const drop = .045; LY = -drop - LR * 1.02; Z.add(cyl(.0024, .0024, drop, 5), M4(0, -drop / 2, 0), { c: 0xd8402a });
        for (const k of [-1, 1]) { const y = LY + k * LR * .90; Z.add(lathe([[0, 0], [.050, 0], [.056, .004], [.056, .013], [.048, .019], [.034, .025], [0, .026]], 28),
        M4(0, y - (k > 0 ? .004 : -.004), 0, k > 0 ? 0 : PI, 0, 0), G); Z.add(new THREE.TorusGeometry(.055, .0036, 8, 32), M4(0, y + k * .004, 0, PI / 2, 0, 0), { c: 0xffc958 });
        } Z.add(new THREE.TorusGeometry(.0085, .0024, 6, 16), M4(0, LY + LR * .90 + .030, 0), G); Z.add(ball(.0115, 14, 10), M4(0, LY - LR * .90 - .040, 0), G); add(lan, Z.geometry(), gold());
      cap = grp(lan, 0, LY - LR * .9 - .050, 0); const TS = new Builder(), tc = LC.clone().lerp(new THREE.Color(0xc01008), .4);
        for (let i = 0; i < 46; i++) { const r = .0125 * Math.sqrt(i / 46), a = i * GOLDEN;
        TS.add(lick([[Math.cos(a) * r * .5, 0, Math.sin(a) * r * .5], [Math.cos(a) * r, -.03, Math.sin(a) * r],
        [Math.cos(a) * r * 1.35, -.092 - .008 * hash(i), Math.sin(a) * r * 1.35]], .0024, t => 1 - .3 * t, 4, 4), null, { c: tc }); } add(cap, TS.geometry(), matte());
      body = sheet(hi ? 96 : 48, hi ? 32 : 14, (u, v) => { const a = u * TAU, t = mix(-1, 1, v), rib = 1 - Math.abs(2 * ((u * 16) % 1) - 1), sc = 1 - .035 * Math.pow(1 - rib, 3),
        r = LR * Math.pow(Math.max(0, 1 - Math.pow(Math.abs(t) * .965, 2.5)), .5) * sc; return [Math.cos(a) * Math.max(r, .046), LY + t * LR * .90, Math.sin(a) * Math.max(r, .046)]; });
    } else {
      LR = .056; LY = -.150; const m = { c: LC }, B = new Builder(), y0 = LY - .064, y1 = LY + .062;
        B.add(lathe([[0, 0], [.058, 0], [.064, .006], [.064, .026], [.056, .034], [.040, .038], [0, .038]], 32), M4(0, y0 - .034, 0), m);
        B.add(lathe([[.050, 0], [.056, .004], [.052, .016], [.036, .030], [.030, .034], [.030, .050], [.036, .054], [.034, .062], [.014, .070], [0, .071]], 32), M4(0, y1, 0), m);
        for (let i = 0; i < 4; i++) { const a = (i + .5) / 4 * TAU; B.add(tube([[Math.cos(a) * .056, y0 - .002, Math.sin(a) * .056], [Math.cos(a) * .067, LY, Math.sin(a) * .067],
        [Math.cos(a) * .054, y1 + .006, Math.sin(a) * .054]], .0030, 14, 6), null, m); } B.add(new THREE.TorusGeometry(.0665, .0026, 6, 40), M4(0, LY + .012, 0, PI / 2, 0, 0), m);
        add(lan, B.geometry(), gloss());
      Z.add(tube([[0, y1 + .030, -.036], [0, y1 + .070, -.040], [0, -.012, -.022], [0, 0, 0], [0, -.012, .022], [0, y1 + .070, .040], [0, y1 + .030, .036]], .0030, 40, 6), null, G);
        Z.add(new THREE.TorusGeometry(.0585, .0028, 6, 36), M4(0, y0 + .002, 0, PI / 2, 0, 0), G); Z.add(cyl(.007, .007, .012, 10), M4(.066, y0 - .018, 0, 0, 0, PI / 2), G);
        add(lan, Z.geometry(), gold());
      body = sheet(hi ? 48 : 24, hi ? 24 : 12, (u, v) => { const a = u * TAU, t = mix(-1, 1, v), r = LR * (.80 + .20 * Math.pow(Math.max(0, 1 - t * t), .6));
        return [Math.cos(a) * r, LY + t * .062, Math.sin(a) * r]; });
    }
    add(lan, body, lanternMat({ uL, uC: { value: V3(0, LY, 0) }, uR0: { value: paper ? LR : .062 }, uGrp: { value: LO.group }, uPaper: { value: paper ? 1 : 0 },
      uCol: { value: V3(LC.r, LC.g, LC.b) }, uGl: { value: V3(...new THREE.Color(LO.glow).toArray()) } }), false); glowY = LY;
      shine({ color: LO.glow, i: LO.i, range: LO.range, group: LO.group }, lan); if (paper) light.i *= 1;
  }
  /* world position of the light in the hand (or of the critter) */
  const lanternWorld = (out = V3()) => { const q = lan ?? carry; if (!q) return out.copy(group.position); q.updateWorldMatrix(true, false); return out.set(0, glowY, 0).applyMatrix4(q.matrixWorld); };

  /* ================= posing =================
     set(p): everything optional. t; run (phase, 1 = two steps), runAmt 0..1, gait 1 run .. 0 walk; lean, crouch, squash, hop, shiver; sit 0..1 with seat (height of the seat);
     headYaw (+ its left), headPitch (+ up), headRoll (+ to its right shoulder), lookX, lookY (-1..1, eyes); blink 0..1, lid (half closed), wide; brow (-1 worried .. 1 determined), browUp;
     mouth { smile -1..1, o, open, wobble }; ears (-1 flat .. 1 up); armL, armR { lift 0..1 (1 = up in the air), fwd 0..1 (stretched forwards), swing }; tail 0..1 (wagging);
       lanternSwing, lanternPower */
  const dn = V3(0, -1, 0), v1 = V3(), v2 = V3(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), sn = x => Math.sin(TAU * x), fr = x => x - Math.floor(x), leg = TH + SH,
    KS = D.hip / .235; let runNow = 0;
  const dirOf = (out, th, az, s) => out.set(Math.sin(th) * Math.cos(az), -Math.cos(th), s * Math.sin(th) * Math.sin(az)), strideOf = (gait = 1) => mix(STRIDE.walk, STRIDE.run, gait) * KS * S;
  /* one foot over the cycle: on the ground it moves back exactly as fast as the body moves on */
  const foot = (ph, g, out) => { const DUTY = mix(.60, .25, g), a = mix(STRIDE.walk, STRIDE.run, g) * KS * DUTY / 2; let x, y, r;
    if (ph < DUTY) { const k = ph / DUTY; x = a * (1 - 2 * k); y = 0; r = mix(.22, 0, smooth(0, .22, k)) - mix(.55, .75, g) * smooth(mix(.72, .62, g), 1, k);
    y = mix(.012, 0, g) * smooth(.75, 1, k); }
    else { const u = (ph - DUTY) / (1 - DUTY), m = -2 * a * (1 - DUTY) / DUTY * .55, u2 = u * u, u3 = u2 * u;
      x = -a * (2 * u3 - 3 * u2 + 1) + m * (u3 - 2 * u2 + u) + a * (3 * u2 - 2 * u3) + m * (u3 - u2);
      y = D.hip * mix(.26, .78, g) * Math.pow(Math.sin(PI * Math.pow(u, .72)), 1.25) + mix(.012, 0, g) * (1 - u);
      r = mix(-mix(.55, .75, g), .22, smooth(.45, .95, u)) - .85 * g * Math.sin(PI * clamp(u / .75, 0, 1)); } return out.set(x, y, r); };
  const F = V3();
  function set(p = NO) {
    const t = p.t ?? 0, ph = p.run ?? 0, amt = clamp(p.runAmt ?? 0, 0, 1), gait = clamp(p.gait ?? 1, 0, 1), r = amt * mix(.30, 1, gait), id = 1 - amt, sit = clamp(p.sit ?? 0, 0, 1),
      cr = clamp(p.crouch ?? 0, 0, 1), sh = p.shiver ?? 0, mo = p.mouth ?? NO, smile = mo.smile ?? .55, br = p.brow ?? 0;
    const br1 = Math.sin(t * TAU * .38), shk = sh * (Math.sin(t * 71) * .6 + Math.sin(t * 97 + 1) * .4), low = mix(.02, .125, gait), b2 = Math.cos(2 * TAU * (ph - low)),
      lag = d => Math.cos(2 * TAU * (ph - low) - d);      // b2: 1 at the lowest point of each step
    const sq = (p.squash ?? 0) + r * (.075 * b2 - .01) + cr * .10 + id * .010 * br1, bob = amt * D.hip * mix(-.035 - .030 * b2, .13 - .19 * b2, gait), hop = (p.hop ?? 0) + bob;
      root.position.set(0, hop, shk * .006); const sy = 1 - sq, sx = 1 + sq * .55;
    const seat = (p.seat ?? .30 * S) / S, hipY = mix(D.hip - cr * D.hip * .36, seat + .035, sit), W1 = amt * (1 - gait); torso.position.y = hipY; torso.scale.set(sx, sy, sx);
      const lean = (p.lean ?? 0) + r * (.20 + .035 * lag(.9)) - W1 * .03 + cr * .30 * (1 - sit);
    torso.rotation.set(r * .055 * sn(ph + .06) + W1 * .06 * sn(ph + .02) + id * (1 - sit) * .012 * Math.sin(t * TAU * .19), amt * mix(.13, .17, gait) * sn(ph - .03), -lean + id * .008 * br1, 'YXZ');
    /* legs */
    runNow = r; legs.forEach((L, i) => { foot(fr(ph + (i ? .5 : 0)), gait, F); let x = F.x * amt, y = F.y * amt, a = F.z * amt; const st = L.s * mix(.074, .052, r) * W;
      x += id * .012 * (1 - sit); x = mix(x, .085 * W + TH * 1.02 + .012 * Math.sin(t * 2.1 + i * 2.4), sit); y = mix(y, Math.max(0, hipY - .049 - SH * .96), sit);
      a = mix(a, .12, sit); const hx = mix(0, .085 * W, sit), hy_ = hipY - .004, tx = x, ty = y - bob + .045; let dx = tx - hx, dy = ty - hy_, d = Math.hypot(dx, dy);
      const k = Math.max(1, d / (leg * .995)), l1 = TH * k, l2 = SH * k; d = Math.max(d, .03);
      const c1 = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1), base = Math.atan2(dx, -dy), a1 = base + Math.acos(c1), kx = hx + Math.sin(a1) * l1,
        ky = hy_ - Math.cos(a1) * l1, a2 = Math.atan2(tx - kx, -(ty - ky)), z = st; L.th.position.set(hx, hy_, z); L.th.rotation.z = a1; L.th.scale.set(LW, l1, LW);
        L.sh.position.set(kx, ky, z); L.sh.rotation.z = a2; L.sh.scale.set(LW * .96, l2, LW * .96); L.ft.position.set(tx, ty, z); L.ft.rotation.set(0, -L.s * .16 * id, a); });
    /* arms */
    arms.forEach((A, i) => { const right = A.s > 0, q = (right ? p.armR : p.armL) ?? NO, two = how === 'both' && carry, hold = right && (lan || carry) && !two ? 1 : 0,
      sw = q.swing ?? 0, L0 = q.lift ?? 0, L = clamp(L0 + hold * (.30 + .16 * cr) * (1 - L0) + sit * .20 * (1 - L0) * (1 - hold), 0, 1.1), up_ = smooth(.45, 1, L),
      pump = (r + W1 * .42) * sn(ph + (right ? -.25 : .25)) * (hold ? .12 : two ? .08 : 1), fw = Math.max(clamp(q.fwd ?? 0, 0, 1), two ? .55 * (1 - up_) : 0);
      let th = mix(.16, 2.45, L) + (1 - up_) * (sw * .9 + pump * .95) + r * hold * .05 * lag(1.2), az = mix(mix(.75, .55, hold), 1.25, up_) * (th < 0 ? -1 : 1),
        out = A.s * (.30 + .10 * r) * (1 - up_); th = mix(th, two ? .95 : 1.42, fw); az = mix(az, two ? .12 : .10, fw); out *= 1 - fw * .8; dirOf(v1, th, az, A.s); v1.z += out;
        v1.x += up_ * .22; v1.normalize();
      const eb = mix(mix(.35, 1.45, r), .35, up_) + hold * .55 * (1 - up_) + sit * .55 * (1 - L0) * (1 - hold) + r * .25 * Math.max(0, pump),
        th2 = mix(th + eb * (1 - up_) + up_ * .12, two ? 1.50 : 1.55, fw), az2 = mix(mix(hold ? .25 : .05, 1.25, up_) + up_ * sw * .55, two ? -.50 : .04, fw); dirOf(v2, th2, az2, A.s);
        v2.x += up_ * .18; v2.z += A.s * up_ * (sw * .5); v2.normalize();
      A.ua.position.set(0, top - D.hip - .068 + up_ * .022 + r * .004 * lag(.6), A.s * (shoulderZ + up_ * .012)); q1.setFromUnitVectors(dn, v1); A.ua.quaternion.copy(q1);
        const st = 1 + .22 * Math.max(up_, fw * .6); A.ua.scale.set(1, st, 1); q2.setFromUnitVectors(dn, v2); A.fo.quaternion.copy(q1).invert().multiply(q2);
      v1.multiplyScalar(UA * st).add(A.ua.position); v2.multiplyScalar(FA + .056).add(v1); A.at = (A.at ?? V3()).copy(v2);
      if (hold && stick) { const ts = mix(2.22, 2.62, up_) + .10 * pump + sw * .4 + r * .06 * lag(1.8), as = mix(.70, .9, up_) + .16 * r + torso.rotation.y * 1.5;
        stick.position.copy(v2); dirOf(v1, ts, as, 1); stick.quaternion.setFromUnitVectors(v2.set(1, 0, 0), v1); }
      else if (hold && how === 'up') { carry.position.copy(v2); carry.rotation.set(0, 0, lean * .8 + .10 * pump + r * .06 * lag(1.8) - sw * .5); } });
    if (carry && how === 'both') { carry.position.copy(arms[0].at).add(arms[1].at).multiplyScalar(.5); carry.rotation.set(0, 0, lean * .9 + r * .04 * lag(1.8)); }
    if (lan) { if (stick) { stick.updateWorldMatrix(true, true); tip.getWorldPosition(v1); } else { torso.updateWorldMatrix(true, false); v1.copy(arms[1].at); v1.y -= .012;
      v1.applyMatrix4(torso.matrixWorld); } root.worldToLocal(v1); lan.position.copy(v1); const s0 = p.lanternSwing ?? 0;
      lan.rotation.set(r * .20 * sn(ph - .20) + id * .035 * Math.sin(t * TAU * .31) + s0 * .35, 0,
      r * (.10 + .24 * lag(2.3)) + W1 * .10 * lag(2.0) + id * .045 * Math.sin(t * TAU * .43 + 1) + s0);
      if (cap) cap.rotation.set(-lan.rotation.x * .55 + r * .2 * sn(ph - .33), 0, -lan.rotation.z * .5 + r * .22 * lag(3.4));
      uL.value.set(p.lanternPower ?? 1, clamp(-lan.rotation.z * 1.2, -1, 1)); } else uL.value.x = p.lanternPower ?? 1;
    /* head */
    const hy0 = p.headYaw ?? 0, hp = p.headPitch ?? 0, hr = p.headRoll ?? 0; headG.rotation.set(hr + (r + W1 * .5) * -.045 * sn(ph + .02) + shk * .012, hy0 - amt * .13 * sn(ph - .03),
      hp + lean * .80 + r * .055 * lag(2.0) + id * .010 * Math.sin(t * TAU * .38 - .8), 'YZX'); headG.position.set(0, top - D.hip - .012 + r * .010 * lag(2.6), 0);
      head.scale.set(R * (1 + sq * .15), R * (1 - sq * .25), R * (1 + sq * .15));
    /* ears trail behind the head: they fly up while it falls */
    const tw = Math.pow(Math.max(0, Math.sin(t * TAU / 3.7 + 1)), 40) * Math.sin(t * 38), ea = clamp((p.ears ?? 0), -1.2, 1.2), perk = Math.max(0, ea),
      fear = clamp(Math.max(-ea, clamp(-br, 0, 1) * .6 + sh * .3), 0, 1);
    ears.forEach(e => { if (!e.s) { e.ear.rotation.set(shk * .1 + W1 * .06 * sn(ph), 0, r * (.16 + .30 * lag(1.7)) + id * .03 * Math.sin(t * 2.3) - perk * .05 + fear * .5); return;
      } const E = e.E, l = E.limp, hang = E.out > 90;
      if (hang) { const a = r * l * (.46 + .52 * lag(1.7)) + id * (.03 * br1 + .16 * tw * (e.s > 0 ? 1 : .15)) + perk * .32 - fear * .30;
        e.ear.rotation.set(e.s * (E.out * DEG - a), -e.s * (-.22 - .30 * r + fear * .5) * (E.shape === 'flap' ? .4 : 1), 0, 'YZX');
        const dr = (E.droop ?? .2) - r * l * (.20 + .34 * lag(2.7)) + fear * .10; e.uBend.value.set(-.05 - .12 * r, 0, e.s * dr * E.len); }
      else { const back = r * l * (.42 + .30 * lag(1.7)) + fear * (E.shape === 'round' ? .18 : .85) - perk * .10 + id * .02 * br1,
        out = E.out * DEG + fear * (E.shape === 'round' ? .12 : .42) - perk * .08 + id * .16 * tw * (e.s > 0 ? 1 : .15); e.ear.rotation.set(e.s * out, 0, back, 'YZX');
        e.uBend.value.set(-(r * l * (.22 + .34 * lag(2.7)) + fear * .16 * l + (E.shape === 'long' ? .06 : 0)) * E.len, 0, e.s * (E.shape === 'long' ? .16 : 0) * E.len); } });
    const wag = p.tail ?? .3; tail.rotation.set(0, id * wag * Math.sin(t * TAU * mix(1.1, 2.6, wag)) * .8 + amt * .25 * sn(ph),
      -.25 * (tk === 'puff' ? 1 : .3) + r * .30 * lag(1.9) - lean * .5 + fear * .35);
      tailBend.value.set(r * -.02, r * .035 * lag(2.6) * tailAmp + id * .012 * br1 * tailAmp,
      (id * wag * Math.sin(t * TAU * mix(1.1, 2.6, wag) - .9) * .13 + amt * .05 * sn(ph - .15)) * tailAmp);
      bell.rotation.set(r * .30 * sn(ph - .15), 0, r * .32 * lag(2.2) + id * .03 * br1 + lean * .7);
    soft.cape.value.set(-(r * (.26 + .06 * lag(2.2)) + W1 * (.05 + .02 * lag(2)) + lean * .10), r * (.10 + .03 * lag(2.8)), r * .02 * sn(ph) + id * .004 * br1);
      soft.scarf.value.set(r * -.02 + lean * .12, r * (.07 + .05 * lag(2.4)), r * .05 * sn(ph - .1) + W1 * .02 * sn(ph - .1));
    /* face */
    const ab = (() => { const c = t % 3.9; return Math.max(0, 1 - Math.abs(c - 2.6) / .09); })(), bl = clamp(Math.max(p.blink ?? ab, p.lid ?? D.lid), 0, 1), open = mo.open ?? 0,
      bu = p.browUp ?? 0, wide = p.wide ?? 0; uMo.value.set(smile, mo.o ?? 0, open, mo.wobble ?? 0); uEye.value.set(p.lookX ?? 0, p.lookY ?? 0, 1, wide);
    const hap = clamp(Math.max(0, smile) * .45 + open * .6, 0, 1);
      eyes.forEach(e => { e.uLid.value.set(bl, br > 0 ? -br * .9 : -br * .55, (hap * .55 + Math.max(0, br) * .25) * (1 - wide), smooth(.62, .95, Math.max(0, smile) * .6 + open * .55));
      e.uLid2.value.x = wide; e.e?.scale.setScalar(1 + .07 * wide); });
    brows.forEach(b => { const w = clamp(-br, 0, 1), d = clamp(br, 0, 1.3); b.b.position.y = b.y + w * .045 - d * .055 + .03 * open - bl * .035 + bu * .10;
      b.bm.rotation.z = b.s * (w * .46 - d * .42); });
    return api;
  }

  /* ================= acting =================
     act(t, o): set() with a mood and a few habits; still pure. Everything of set() may be given too and wins over the mood.
     at [x, y, z], heading (radians, 0 = +x, + turns left) place it; mood 'happy' | { scared: .6, sad: .4 } (see MOODS); moodAmt 1; lookAt: a point of the world it looks at with head and eyes;
     talk 0..1 moves the mouth; wave 0..1 the free arm; cheer 0..1 both arms and hops; nod, shake 0..1; turn: from walk(), leans into the bend;
       seed: shifts breath and blinks so that a crowd is not in step */
  function act(t, a = NO) {
    if (a.at) group.position.set(...a.at); if (a.heading !== undefined) group.rotation.set(0, a.heading, 0);
    const m = moodOf(a.mood), k = a.moodAmt ?? 1, T_ = t + (a.seed ?? 0) * 1.7, talk = a.talk ?? 0, wave = a.wave ?? 0, cheer = a.cheer ?? 0, mo = a.mouth ?? NO,
      walking = clamp(a.runAmt ?? 0, 0, 1), P = {}; for (const j in m) P[j] = mix(MOOD0[j], m[j], k);
    const flap = talk * clamp(.18 + .55 * Math.abs(Math.sin(T_ * 9.1) * Math.sin(T_ * 5.3 + 1)) + .25 * Math.sin(T_ * 14.7), 0, 1), hopT = Math.abs(Math.sin(T_ * TAU * 1.05)),
      bnc = Math.max(cheer, .0);
    let yaw = a.headYaw ?? 0, pitch = (a.headPitch ?? 0) + P.headPitch, lx = a.lookX ?? P.lookX, ly = a.lookY ?? P.lookY;
    if (a.lookAt) { const q = a.lookAt.isVector3 ? a.lookAt : V3(...a.lookAt), dx = q.x - group.position.x, dz = q.z - group.position.z, d = Math.hypot(dx, dz),
      y = clamp(angDiff(Math.atan2(-dz, dx), group.rotation.y), -2.2, 2.2), e = clamp(Math.atan2(q.y - group.position.y - (top + R) * S, Math.max(d, .2)), -.9, .9), w = a.lookAmt ?? 1;
      yaw += w * clamp(y * .78, -1.25, 1.25); pitch += w * clamp(e * .7, -.5, .5); if (a.lookX === undefined) lx = mix(lx, clamp(y * .75, -1, 1), w);
      if (a.lookY === undefined) ly = mix(ly, clamp(e * 1.6, -1, 1), w); }
    const nod = (a.nod ?? 0) * .22 * Math.sin(T_ * TAU * 1.5), no = (a.shake ?? 0) * .38 * Math.sin(T_ * TAU * 1.3), lL = P.liftL * (1 - walking * .8),
      lR = P.liftR * (1 - walking * .8), blinkT = (() => { const n = Math.floor(T_ / 3.1), c = T_ - (n + .25 + .6 * hash(n + (a.seed ?? 0) * 13)) * 3.1;
      return Math.max(0, 1 - Math.abs(c) / .085); })();
    return set({ ears: P.ears, browUp: P.browUp, wide: P.wide, shiver: P.shiver, crouch: P.crouch, lid: Math.max(P.lid, D.lid), blink: blinkT, ...a, t: T_, headYaw: yaw + no,
      headPitch: pitch + nod, headRoll: (a.headRoll ?? 0) + P.headRoll + clamp((a.turn ?? 0) * .22, -.25, .25) + talk * .05 * Math.sin(T_ * 2.7), lookX: lx, lookY: ly,
      brow: a.brow ?? P.brow, lean: (a.lean ?? 0) + P.lean, tail: a.tail ?? clamp(.3 + .6 * Math.max(0, m.bounce) + .4 * cheer, 0, 1),
      hop: (a.hop ?? 0) + bnc * .16 * hopT ** .8 + P.bounce * .010 * Math.abs(Math.sin(T_ * TAU * .9)) * (1 - walking), squash: (a.squash ?? 0) + bnc * .10 * (1 - smooth(0, .35, hopT)),
        mouth: { smile: mo.smile ?? mix(P.smile, 1, cheer * .7), o: mo.o ?? P.o * (1 - talk * .6), open: mo.open ?? clamp(Math.max(P.open * (1 - talk * .5) + flap * .75, cheer * .9),
        0, 1), wobble: mo.wobble ?? P.wobble },
      armL: { lift: Math.max(lL, wave * .98, cheer * .96), swing: wave * Math.sin(T_ * 13) * .35 + cheer * Math.sin(T_ * 12) * .15 + talk * .10 * Math.sin(T_ * 3.1), ...a.armL },
        armR: { lift: Math.max(lR, cheer * .96), swing: cheer * Math.sin(T_ * 12 + 1) * .15, ...a.armR } });
  }

  /* walk(curve, sOfT, o) -> f(t) -> { at, heading, turn, run, runAmt, gait, lean, speed }: who goes the way sOfT(t) (units) along the curve, walking when slow and running when fast, with feet that do not slide.
     o: { t0: 0, t1: 60 (the time that matters), run: 2.0, walk: 1.0 (speeds for a child, units per second, scaled with the size) }. Give the result to act(): act(t, { ...way(t), mood }) */
  function walk(curve, sOfT, o = NO) {
    const c = curveOf(curve), L = c.getLength(), t0 = o.t0 ?? 0, t1 = o.t1 ?? 60, n = Math.max(2, Math.ceil((t1 - t0) * 120)), dt = (t1 - t0) / n, A = new Float64Array(n + 1),
      size = KS * S, vw = (o.walk ?? 1.0) * size, vr = (o.run ?? 2.0) * size, V = t => (sOfT(t + .02) - sOfT(t - .02)) / .04;
    const gaitOf = v => smooth(vw, vr, v), amtOf = v => clamp(v / (.42 * size), 0, 1); let p = 0;
      for (let i = 1; i <= n; i++) { const t = t0 + i * dt, ds = sOfT(t) - sOfT(t - dt), v = Math.abs(ds) / dt; p += ds / (strideOf(gaitOf(v)) * Math.max(.12, amtOf(v))); A[i] = p; }
    const dir = x => { const d = c.getTangentAt(clamp(x / L, 0, 1)); return Math.atan2(-d.z, d.x); }, h = Math.min(.25 * S, L * .1);
    return t => { const s = sOfT(t), x = clamp((t - t0) / (t1 - t0), 0, 1) * n, i = Math.min(n - 1, Math.floor(x)), v = Math.abs(V(t)), q = c.getPointAt(clamp(s / L, 0, 1)),
      turn = angDiff(dir(s + h), dir(s - h)) / (2 * h) * .5, a = amtOf(v), g = gaitOf(v);
      return { at: [q.x, q.y, q.z], heading: dir(s), turn: turn * a, run: mix(A[i], A[i + 1], x - i), runAmt: a, gait: g, lean: g * a * .10, speed: v }; };
  }
  const api = { group, set, act, walk, lanternWorld, head, torso, hand: arms[1].hand, handL: arms[0].hand, STRIDE: strideOf(1), strideOf, species, age, height: S,
    headY: (top + R) * S }; set({}); return api;
}

/* the glass or the paper of a held lantern, with the flame inside */
const lanternMat = u => new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { ...U, ...u }, vertexShader: `varying vec3 vP,vV,vN,vW; varying vec2 vU; void main(){ vP=position; vU=uv; vec4 w=modelMatrix*vec4(position,1.); vN=normal; vW=normalize(mat3(modelMatrix)*normal); vV=(inverse(modelMatrix)*vec4(cameraPosition,1.)).xyz; gl_Position=projectionMatrix*viewMatrix*w; }`,
  fragmentShader: NOISE + `varying vec3 vP,vV,vN,vW; varying vec2 vU; uniform float uT,uGrp,uPaper; uniform float uPow[16]; uniform vec2 uL; uniform vec3 uC,uCol,uGl; uniform float uR0;
    void main(){ float pw=uL.x*uPow[int(uGrp+.5)]; vec3 v=normalize(vP-vV),p=(vP-uC)/uR0,n=normalize(vN); float fc=abs(dot(n,v)); vec2 hv=normalize(v.xz+1e-5); float lat=dot(p.xz,vec2(-hv.y,hv.x)); float t=-dot(p.xz,hv)/max(.2,dot(normalize(v.xz+1e-5),v.xz)); float y=p.y+v.y*t; vec2 f=vec2(lat,y+mix(.72,.30,uPaper)); f*=mix(vec2(1.25,.86),vec2(1.),uPaper);
      float tm=uT*2.6; f.x+=(n3(vec3(f.y*2.2-tm*1.5,tm*.6,1.))-.5)*.34*smoothstep(0.,.9,f.y)+uL.y*f.y*.5; float hgt=.78+.16*sin(tm*2.3)+.18*(n3(vec3(tm*1.7,2.,3.))-.5); float w=.20*pow(max(0.,sin(3.14159*pow(clamp(f.y/hgt,0.,1.),.62))),.9); float fl=smoothstep(.10,-.10,abs(f.x)-w)*smoothstep(-.06,.05,f.y)*smoothstep(hgt+.1,hgt-.15,f.y);
      float g=exp(-dot(f-vec2(0.,.25),f-vec2(0.,.25))*1.9),rib=1.-abs(2.*fract(vU.x*16.)-1.); vec3 hot=mix(uGl,vec3(1.,.40,.10),.35),core=mix(uGl,vec3(1.,.86,.52),.7),c,off; float rim=pow(1.-fc,3.);
      if(uPaper>.5){ float ribL=smoothstep(.0,.16,rib),pap=.66+.42*fb(vec3(vP.x*60.,vP.y*150.,vP.z*60.))+.24*n3(vP*vec3(260.,40.,260.)); c=uCol*(.46+.55*g)*(.55+.55*fc)+hot*pow(g,2.6)*.42*fc+core*fl*smoothstep(.15,.7,fc); c*=pap*mix(.50,1.,ribL)*(1.-.27*smoothstep(.55,1.,abs(p.y)/.9)); float gd=smoothstep(.035,.02,abs(abs(p.y)-.68)); c=mix(c,vec3(1.,.55,.13)*(.35+.5*g),gd*.6); off=uCol*.32*(.10+.10*max(0.,vW.y)+.22*max(0.,dot(vW,normalize(vec3(-.38,.70,-.6)))))*mix(.6,1.,ribL); }
      else { c=hot*(.16+.62*g)+core*fl*2.6+uGl*rim*.30; c*=.86+.2*n3(vP*vec3(90.,30.,90.)); off=vec3(.05,.06,.07)*(.4+rim*1.6)+vec3(.35)*pow(max(0.,dot(reflect(v,n),normalize(vec3(-.5,.6,.6)))),40.); }
      gl_FragColor=vec4(c*pw*1.12*(.95+.05*sin(uT*19.)*sin(uT*7.3))+off+rim*vec3(.05,.015,.02),0.); }` });
