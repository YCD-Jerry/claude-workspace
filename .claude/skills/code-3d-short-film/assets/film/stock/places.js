/* PLACES: rooms, houses, streets, furniture and things to fill a world a camera can fly THROUGH.

     import { setSky, Builder, run } from './kit/core.js';
     import { room, street, table, stool, dress, clearWay } from './stock/places.js';
     setSky('night');                                                      // first the sky: windows and lamps ask it for the time of day
     const den = room({ style: 'cottage', use: 'study', x: 6 });           // hollow, furnished, lit; a door in the left and one in the right wall
     const town = street({ style: 'cottage', way: [[-22, 0], [-8, 1], den.doors[0].out], rooms: [den] });
     const B = new Builder();                                              // your own things: draw into a Builder, then mesh() once
     const t = table(B, { x: -6, z: 3.4, r: .8 }); dress(B, t, { theme: 'tea' }); stool(B, { x: -7.2, z: 3.4 }); B.mesh();
     const path = [...town.way, ...den.way];                               // [x, y, z] points on the floor: where hero and camera may go
     console.log(clearWay(path));                                          // { ok: true, n: 0, bad: [] } when nothing stands in the way
     run({ LEN: 10, SHOTS: [{ a: 0, b: 10, f: t => ({ pos: [-14 + t * 2, 1.2, .4], look: [-8 + t * 2, .8, .4], fov: 45 }) }] });

   Three kinds of functions:
     room(o), house(style, o), street(o), ground(o)     whole places; they put themselves into the world
     table(B, o), jar(B, o), tree(B, o) ... (THINGS)    draw into your Builder. All take x, y, z, ry, s (place, turn, size) and seed; free-standing things
                                                        are centred on their place, things for a wall have their back at z = 0 and look along +z
     dress(B, thing, { theme })                         fills tables and shelves. Use it on EVERY surface: a bare table looks unfinished
   style: 'chinese' | 'cottage' | 'modern', or your own colours on top of one: { base: 'cottage', wallOut: 0xd8a0a0, wood: 0x5a3a20 }.
   group: power group 0..15 of all its lamps and windows (power[3] = 0 switches group 3 off).
   Through several places: way = route([[-20, 0], [-6, 1]], roomA, [[30, 2]]); street({ way, rooms: [roomA] }) paves it, clearWay(way) checks it.
   Two real spot lights with shadows are shared by the two rooms nearest to the camera. heavy() lists what costs the most triangles.
   Nothing is random: the same options give the same place; another seed gives another one. */
import { THREE, V3, clamp, mix, smooth, hash, world, power, BEFORE, BEFORE_CAMERA, PI, TAU, DEG, mulberry, noise, M4, T, U, NOISE, mesh, col, Builder,
  softBox, cyl, ball, tube, lathe, plane, FLAME, HORN, lick, grid, lamp, lampAt, text, skyDome, keyLight, fillLight, setMat } from '../kit/core.js';

/* ==================== colours and surfaces ==================== */
const paint = (c, z = .5) => ({ t: T.PAINT, c, z }), metal = (c, z = .32, w = .9) => ({ c, z, w }), bark = c => ({ t: T.BARK, c, z: .7 }), stone = c => ({ t: T.STONE, c });
const plaster = c => ({ t: T.PLASTER, c }), glow = (c, w, id = 0, z = -1) => ({ t: T.LIGHT, c, w, id, z }), cloth = c => ({ t: T.CLOTH, c, z: .9 });
const GOLD = metal(0xe0b04a), BRASS = metal(0xb98a3c, .3), COPPER = metal(0xb87333, .3), IRON = metal(0x2b2a2c, .42, .55), STEEL = metal(0xb9bcc0, .3, .85);
const PORC = paint(0xd6d1c4, .18), BLUE = paint(0x23489a, .2), STRAW = bark(0xd9ac68), CANE = bark(0xb88848), BARK = bark(0x7c5334), SNOW = { t: T.SNOW, c: 0xf0eeea, z: .86 };
/* The three looks. Override any of them with style: { base: 'modern', wood: 0x... }. */
export const LOOKS = {
  chinese: { wood: 0x6b3a1e, dark: 0x40200f, pale: 0xc08a52, coat: 0xa5141a, deep: 0x5c0d10, trim: 0x1d615a, cloth: 0xc02a22, cloth2: 0x2f6f68, cloth3: 0xe0a030, wallIn: 0xd2bd94,
    wallOut: 0xc4a27c, roof: 0x39424c,
    stone: 0x8f8a88, brick: 0x9a5a40, floor: 0x8d8478, metal: 0xe0b04a, lampLight: 0xffc48a, curtain: 0xa82a22 },
  cottage: { wood: 0x8a5a34, dark: 0x4a2c1a, pale: 0xc99a62, coat: 0x3d6f68, deep: 0x254741, trim: 0xe8dcc0, cloth: 0xb04a2c, cloth2: 0x3a5a86, cloth3: 0xd8a23c, wallIn: 0xe2cda4,
    wallOut: 0xe6d8bc, roof: 0x8a4632,
    stone: 0x9a9288, brick: 0x9c5c42, floor: 0x7d5230, metal: 0xb98a3c, lampLight: 0xffc890, curtain: 0xb8573a },
  modern: { wood: 0xb08050, dark: 0x2e2c2d, pale: 0xdcc09a, coat: 0xe9e4da, deep: 0x33393f, trim: 0x23272b, cloth: 0xcf8030, cloth2: 0x2f6a74, cloth3: 0xb9b2a4, wallIn: 0xe6ddcd,
    wallOut: 0xe2dcd0, roof: 0x4a4d52,
    stone: 0x9a9a9c, brick: 0x8a8c90, floor: 0xb58a5c, metal: 0xb9bcc0, lampLight: 0xffd6a6, curtain: 0xd8cfbe } };
const need = (what, name, list) => { const k = Array.isArray(list) ? list : Object.keys(list);
  if (!k.includes(name)) throw new Error(`${what}: there is no "${name}"; there are: ${k.join(', ')}`); return name; };
const lookOf = s => { const base = typeof s === 'string' ? s : s?.base ?? s?.name ?? 'cottage'; need('style', base, LOOKS);
  return { name: base, ...LOOKS[base], ...(typeof s === 'object' ? s : {}) }; };
/* 'night', 'dusk' or 'day', from the light of setSky(). */
const timeOfDay = () => fillLight.intensity < .7 ? 'night' : fillLight.intensity < 1 ? 'dusk' : 'day';
/* dice: R(a, b) a number between, pick(list), n(k) a whole number below k */
const dice = seed => { const r = mulberry(Math.floor((seed + 1) * 7919)); return { r, R: (a, b) => a + (b - a) * r(), pick: a => a[Math.floor(r() * a.length)],
  n: k => Math.floor(r() * k) }; };

/* ==================== short hands: shapes that go straight into a Builder ==================== */
const KEEP = new Map(), kept = (k, f) => { let g = KEEP.get(k); if (!g) KEEP.set(k, g = f()); return g; };
/* a box with bevelled edges for 44 triangles, smooth across the bevel */
const CORNERS = (() => { const V = (a, s, u, v) => a * 8 + (s > 0 ? 4 : 0) + (u > 0 ? 2 : 0) + (v > 0 ? 1 : 0), at = (a, q) => V(a, q[a], q[(a + 1) % 3], q[(a + 2) % 3]), I = [],
  quad = (p, q, r, s) => I.push([p, q, r], [p, r, s]);
  for (let a = 0; a < 3; a++) for (const s of [-1, 1]) quad(V(a, s, -1, -1), V(a, s, 1, -1), V(a, s, 1, 1), V(a, s, -1, 1));
  for (let c = 0; c < 3; c++) { const a = (c + 1) % 3, d = (c + 2) % 3; for (const s of [-1, 1]) for (const t of [-1, 1]) { const q = k => { const v = [0, 0, 0]; v[a] = s; v[d] = t;
    v[c] = k; return v; }; quad(at(a, q(-1)), at(a, q(1)), at(d, q(1)), at(d, q(-1))); } }
  for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) I.push([0, 1, 2].map(a => at(a, [x, y, z]))); return I; })();
function bevelBox(w, h, d, r) {
  const H = [w / 2, h / 2, d / 2], p = [], n = [], ix = []; r = Math.min(r, w * .45, h * .45, d * .45);
  for (let a = 0; a < 3; a++) for (const s of [-1, 1]) for (const u of [-1, 1]) for (const v of [-1, 1]) { const q = [0, 0, 0], m = [0, 0, 0]; q[a] = s * H[a];
    q[(a + 1) % 3] = u * (H[(a + 1) % 3] - r); q[(a + 2) % 3] = v * (H[(a + 2) % 3] - r); m[a] = s; p.push(...q); n.push(...m); }
  const A = V3(), E = V3(), F = V3(), N = V3(); for (const [i, j, k] of CORNERS) { A.fromArray(p, i * 3); E.fromArray(p, j * 3).sub(A); F.fromArray(p, k * 3).sub(A);
    N.crossVectors(E, F); if (N.dot(A) >= 0) ix.push(i, j, k); else ix.push(i, k, j); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3));
    g.setIndex(ix); return g;
}
const f3 = (...a) => a.map(v => v.toFixed(3)).join();
const boxGeo = (w, h, d, r = .02) => kept('b' + f3(w, h, d, r), () => r < .0065 || Math.min(w, h, d) < .013 ? new THREE.BoxGeometry(w, h, d) : bevelBox(w, h, d, r));
const CUBE = new THREE.BoxGeometry(1, 1, 1);
const box = (B, x, y, z, w, h, d, o, r = .02, rx = 0, ry = 0, rz = 0) => B.add(boxGeo(w, h, d, r), M4(x, y, z, rx, ry, rz), o);
const cy = (B, x, y, z, a, b, h, o, s = Math.max(a, b) < .02 ? 5 : 14, rx = 0, ry = 0, rz = 0) => B.add(kept('c' + f3(a, b, h, s), () => cyl(a, b, h, s)), M4(x, y, z, rx, ry, rz), o);
const bl = (B, x, y, z, r, o, sx = 1, sy = 1, sz = 1, rx = 0, ry = 0, rz = 0, a = r < .03 ? 6 : r < .06 ? 9 : r < .2 ? 12 : 20) =>
  B.add(kept('s' + a, () => ball(1, a, Math.round(a * .7))), M4(x, y, z, rx, ry, rz, sx * r, sy * r, sz * r), o);
const lt = (B, x, y, z, s, pts, o, n = 20, sy = s, ry = 0) => B.add(lathe(pts, n), M4(x, y, z, 0, ry, 0, s, sy, s), o);
const tor = (B, x, y, z, r, q, o, rx = PI / 2, ry = 0, rz = 0, n = r < .06 ? 12 : 20, arc = TAU) => B.add(kept('t' + f3(r, q, n, arc), () => new THREE.TorusGeometry(r, q,
  q < .013 ? 4 : 6, n, arc)), M4(x, y, z, rx, ry, rz), o);
const tu = (B, pts, r, o, seg = 8, rad = 6) => B.add(tube(pts, r, seg, rad), null, o);
const lk = (B, pts, r, o, f = HORN, seg = 4, rad = 5) => B.add(lick(pts, r, f, seg, rad), null, o);
const _up = V3(0, 1, 0);
const rod = (B, a, b, r, o, s = 6) => { const p = V3(...a), d = V3(...b).sub(p), L = d.length();
  B.add(kept('c' + f3(r, r, L, s), () => cyl(r, r, L, s)), new THREE.Matrix4().compose(p.addScaledVector(d, .5), new THREE.Quaternion().setFromUnitVectors(_up, d.normalize()), V3(1, 1,
  1)), o); };
const disc = (B, x, y, z, r, o, n = 20, rx = -PI / 2, ry = 0) => B.add(kept('d' + f3(r, n), () => new THREE.CircleGeometry(r, n)), M4(x, y, z, rx, ry, 0), o);
/* a beam or plank whose grain runs along it: axis x or z (y is the default of the wood) */
const beam = (B, x, y, z, len, h, d, axis, o, r = .02) => { B.push(axis === 'x' ? M4(x, y, z, 0, 0, PI / 2) : M4(x, y, z, PI / 2, 0, 0));
  B.add(axis === 'x' ? boxGeo(h, len, d, r) : boxGeo(d, len, h, r), null, o); B.pop(); };
const sag = (a, b, drop, n = 12) => [...Array(n + 1)].map((_, i) => { const t = i / n; return V3(mix(a[0], b[0], t), mix(a[1], b[1], t) - Math.sin(t * PI) * drop, mix(a[2], b[2], t));
  });
/* turn a closed shape inside out if its faces look inwards */
const outward = g => { const P = g.attributes.position, N = g.attributes.normal, c = V3(), v = V3(), n = P.count; for (let i = 0; i < n; i++) c.add(v.fromBufferAttribute(P, i));
  c.multiplyScalar(1 / n); let s = 0;
  for (let i = 0; i < n; i++) { v.fromBufferAttribute(P, i).sub(c); s += v.x * N.getX(i) + v.y * N.getY(i) + v.z * N.getZ(i); } if (s < 0) { const a = g.index.array; for (let i = 0;
    i < a.length; i += 3) { const t = a[i]; a[i] = a[i + 1]; a[i + 1] = t; } for (let i = 0; i < N.array.length; i++) N.array[i] *= -1; } return g; };
/* a pillow of snow that lies on something flat */
const snowOn = (B, x, y, z, w, d, h = .08, seed = x * 7 + z * 3) => { B.push(M4(x, y, z));
  B.sheet(clamp(Math.round(w * 8), 5, 40), clamp(Math.round(d * 8), 4, 24), (u, v) => { const a = 2 * u - 1, b = 2 * v - 1, e = Math.pow(Math.max(0, (1 - a ** 4) * (1 - b ** 4)), .42),
  n = noise(u * w * 3 + seed, 2, v * d * 3);
  return [a * w / 2 * (1 + .05 * e), h * e * (.6 + .8 * n) - .006, b * d / 2 * (1 + .05 * e)]; }, [0, 1, 0], SNOW); B.pop(); };
const snowCap = (B, x, y, z, r, h) => B.add(kept('dome', () => new THREE.SphereGeometry(1, 14, 5, 0, TAU, 0, PI / 2)), M4(x, y - .01, z, 0, 0, 0, r, h, r), SNOW);
const hang = (B, x, y, z, s, str, c = 0xffcf6a, vertical = false) => text(B, str, x, y, z, s, { c, vertical });

/* ==================== thing(): options, place, checking ==================== */
/* Everything drawn is remembered by name and box, so that clearWay() can tell what stands in the way. */
const DRAWN = [];
/* All things that take a Builder, by name: THINGS.table(B, o). */
export const THINGS = {};
const thing = (name, defs, draw) => THINGS[name] = (B, o = {}) => {
  if (!(B instanceof Builder)) throw new Error(`${name}(B, options): the first argument must be a Builder`);
  for (const k in o) if (!(k in defs) && !['x', 'y', 'z', 'ry', 's',
    'seed'].includes(k)) throw new Error(`${name}: there is no option "${k}"; there are: x, y, z, ry, s, seed, ${Object.keys(defs).join(', ')}`);
  const p = { ...defs, ...o }, from = B.p.length, tri = B.i.length; for (const k in p) if (p[k] === undefined) p[k] = defs[k]; if ('style' in defs) p.L = lookOf(p.style);
    B.push(M4(o.x ?? 0, o.y ?? 0, o.z ?? 0, 0, o.ry ?? 0, 0, o.s ?? 1)); const e = B.M.elements;
  const res = draw(B, p, dice(o.seed ?? hash(e[12] * 3.1 + e[13] * 7.7 + e[14] * 5.3 + name.length) * 99)) ?? {}; const M = B.M.clone(); B.pop();
  for (const s of res.on ?? []) s.m = M.clone().multiply(M4(s.x ?? 0, s.y ?? 0, s.z ?? 0, 0, s.ry ?? 0, 0)); if (res.seats) res.seats = res.seats.map(a => { if (a.at) return a;
    const [x, y, z, ry = 0] = a; const v = V3(x, y, z).applyMatrix4(M); return { at: v.toArray(), ry: ry + Math.atan2(-M.elements[2], M.elements[0]) }; });
  const a = [1e9, 1e9, 1e9], b = [-1e9, -1e9, -1e9]; for (let i = from; i < B.p.length; i += 3) for (let k = 0; k < 3; k++) { a[k] = Math.min(a[k], B.p[i + k]);
    b[k] = Math.max(b[k], B.p[i + k]); } DRAWN.push({ name, a, b, n: (B.i.length - tri) / 3 }); return res;
};

/* ==================== crockery, food, small things (they stand on y = 0) ==================== */
const BOWL = [[0, 0], [.42, 0], [.44, .07], [.4, .1], [.72, .3], [.94, .58], [1, .72], [.96, .74], [.88, .58], [.66, .34], [.3, .17], [0, .15]];
const PLATE = [[0, 0], [.55, 0], [.6, .05], [.9, .12], [1, .17], [.99, .2], [.88, .17], [.6, .09], [0, .075]];
const JAR = [[0, 0], [.52, 0], [.6, .06], [.86, .42], [.95, .78], [.88, 1.12], [.62, 1.38], [.5, 1.46], [.5, 1.56], [.6, 1.62], [.56, 1.67], [.44, 1.62], [.42, 1.4], [0, 1.3]];
const VASE = [[0, 0], [.4, 0], [.42, .06], [.36, .2], [.62, .8], [.72, 1.2], [.62, 1.6], [.32, 1.95], [.26, 2.2], [.3, 2.45], [.44, 2.6], [.38, 2.6], [.22, 2.4], [0, 1.9]];
const GLAZE = [0x5b2f18, 0x2f5f56, 0x8a3a1c, 0x3a5a86, 0xcaa25a, 0x6b3218, 0x7d6a3a];
/* bowl: r .1, colour, fill (colour of the soup or rice, 0 = empty), stack 1 */
export const bowl = thing('bowl', { r: .1, colour: 0, fill: 0, stack: 1 }, (B, { r, colour, fill, stack }) => { for (let k = 0; k < stack;
  k++) { lt(B, 0, k * r * .36, 0, r, BOWL, colour ? paint(colour, .18) : PORC, r < .13 ? 14 : 22);
  if (!colour) tor(B, 0, r * (.7 + k * .36), 0, r * .985, r * .022, BLUE, PI / 2, 0, 0, 16); }
  if (fill) cy(B, 0, r * (.55 + (stack - 1) * .36), 0, r * .88, r * .7, r * .1, paint(fill, .2), 16); });
/* plate: r .14, colour, rim (colour of its line), stack 1, stand true = leaning upright as on a dresser */
export const plate = thing('plate', { r: .14, colour: 0, rim: 0x23489a, stack: 1, stand: false }, (B, { r, colour, rim, stack, stand }) => { if (stand) B.push(M4(0, r * .97, .02,
  PI / 2 - .16)); for (let k = 0; k < stack; k++) { lt(B, 0, k * r * .13, 0, r, PLATE, colour ? paint(colour, .18) : PORC, 20);
  if (rim) for (const q of stand ? [.965, .78, .3] : [.965]) tor(B, 0, r * ((q > .9 ? .2 : q > .5 ? .13 : .085) + k * .13), 0, r * q, r * .022, paint(rim, .2), PI / 2, 0, 0, 20);
    } if (stand) B.pop(); });
/* jar: h .2, colour, lid 'cloth' | 'cork' | 'none', label (a letter or two), labelColour */
export const jar = thing('jar', { h: .2, colour: 0, lid: 'cloth', lidColour: 0xc02020, label: '', labelColour: 0xb8241c }, (B, p, q) => { const s = p.h / 1.67, L = need('jar lid',
  p.lid, ['cloth', 'cork', 'none']); lt(B, 0, 0, 0, s, JAR, paint(p.colour || q.pick(GLAZE), .18), p.h > .5 ? 28 : 15);
  if (L === 'cloth') { lt(B, 0, s * 1.42, 0, s, [[.72, -.12], [.66, .1], [.6, .24], [.3, .34], [0, .36]], paint(p.lidColour, .7), 12);
    tor(B, 0, s * 1.5, 0, s * .6, s * .045, STRAW, PI / 2, 0, 0, 14); } else if (L === 'cork') cy(B, 0, s * 1.66, 0, s * .5, s * .46, s * .26, bark(0xb98a5a), 12);
  if (p.label) { B.push(M4(0, s * .82, 0)); box(B, 0, 0, s * .94, s * .72, s * .72, .012, paint(p.labelColour, .65), .003, 0, 0, PI / 4);
    hang(B, 0, 0, s * .94 + .014, s * .74 / Math.max(1, p.label.length * .7), p.label); B.pop(); } });
/* bottle: h .28, colour, label (colour) */
export const bottle = thing('bottle', { h: .28, colour: 0, label: 0xe8dcc0 }, (B, p, q) => { const s = p.h / 3.3;
  lt(B, 0, 0, 0, s, [[0, 0], [.9, 0], [1, .1], [1, 1.6], [.75, 2.1], [.36, 2.5], [.34, 3.0], [.42, 3.05], [.42, 3.25], [0, 3.3]], paint(p.colour || q.pick([0x31552a, 0x6b1b14, 0x7d6a3a,
  0x2f5f66, 0xe8e0d4]), .1), 14);
  if (p.label) cy(B, 0, s * .85, 0, s * 1.02, s * 1.02, s * .8, paint(p.label, .8), 14); cy(B, 0, s * 3.3, 0, s * .36, s * .33, s * .3, bark(0xb98a5a), 8); });
/* cup: r .045, colour, handle true, drink (colour) */
export const cup = thing('cup', { r: .045, colour: 0, handle: true, drink: 0xa8641c }, (B, { r, colour, handle, drink }, q) => { const o = colour ? paint(colour, .18) : PORC;
  lt(B, 0, 0, 0, r, [[0, 0], [.62, 0], [.7, .1], [.95, .7], [1, 1.5], [.92, 1.5], [.86, .75], [.6, .25], [0, .2]], o, 14);
  if (drink) cy(B, 0, r * 1.25, 0, r * .92, r * .9, .004, paint(drink, .06), 12); if (handle) tor(B, r * 1.12, r * .85, 0, r * .42, r * .12, o, 0, 0, -PI / 2, 10, PI); });
/* glass: r .035, h .1, drink colour */
export const glass = thing('glass', { r: .036, h: .1, drink: 0x7a1424 }, (B, { r, h, drink }) => { lt(B, 0, 0, 0, 1, [[0, 0], [r * .8, 0], [r * .8, .004], [r * .14, .01], [r * .12,
  h * .4], [r * .8, h * .55], [r, h * .8], [r * .88, h]], { c: 0xbfd0d4, z: .05, w: .5 }, 14); cy(B, 0, h * .7, 0, r * 1.01, r * .86, h * .26, paint(drink, .05), 12); });
/* teapot: r .11, colour */
export const teapot = thing('teapot', { r: .11, colour: 0x8a3a22 }, (B, { r, colour }) => { const o = paint(colour, .2); B.push(M4(0, 0, 0, 0, 0, 0, r / .13));
  lt(B, 0, 0, 0, .13, [[0, 0], [.5, 0], [.7, .1], [1, .6], [.95, .95], [.6, 1.25], [.45, 1.3]], o, 22);
  lt(B, 0, .165, 0, .062, [[1, 0], [.9, .25], [.4, .45], [.16, .5], [.24, .75], [0, .9]], o, 14); lk(B, [[.1, .07, 0], [.17, .1, 0], [.2, .17, 0]], .03, o, u => 1 - .55 * u, 6, 8);
  tor(B, -.13, .1, 0, .055, .012, o, 0, 0, PI / 2, 14, PI); B.pop(); });
/* jug: h .3, colour */
export const jug = thing('jug', { h: .3, colour: 0 }, (B, { h, colour }, q) => { const o = colour ? paint(colour, .2) : q.pick([PORC, paint(0x3d6f78, .2), paint(0xb8743a, .25)]),
  s = h / 2.4; lt(B, 0, 0, 0, s, [[0, 0], [.6, 0], [.68, .08], [.86, .6], [.8, 1.2], [.52, 1.75], [.5, 2.05], [.66, 2.4], [.58, 2.4], [.42, 2.05], [0, 1.9]], o, 20);
  tu(B, [[s * .5, s * 2, 0], [s * 1.15, s * 1.95, 0], [s * 1.2, s * 1.2, 0], [s * .8, s * .8, 0]], s * .1, o, 10, 6);
  if (!colour) for (const [r, y] of [[.7, .12], [.6, 1.62]]) tor(B, 0, y * s, 0, r * s, s * .03, BLUE, PI / 2, 0, 0, 18); });
/* vase: h .5, colour (0 = blue flowers on white), flowers (colour, 0 = none), kind 'branch' | 'bunch' */
export const vase = thing('vase', { h: .42, colour: 0, flowers: 0xe0304a, kind: 'branch' }, (B, p, q) => { const s = p.h / 2.6;
  lt(B, 0, 0, 0, s, VASE, p.colour ? paint(p.colour, .18) : PORC, 22); if (!p.colour) { for (const [r, h] of [[.385, .12], [.44, .36], [.64, .92], [.715, 1.3], [.42, 2.57]]) tor(B, 0,
  h * s, 0, r * s, .017 * s, BLUE, PI / 2, 0, 0, 20);
  for (let i = 0; i < 7; i++) { const a = i / 7 * TAU; for (let k = 0; k < 5; k++) { const b = k / 5 * TAU;
    bl(B, Math.sin(a + Math.cos(b) * .13) * .7 * s, (1.12 + Math.sin(b) * .09) * s, Math.cos(a + Math.cos(b) * .13) * .7 * s, .055 * s, BLUE, 1, 1, 1, 0, 0, 0, 5); } } }
  if (p.flowers) { need('vase kind', p.kind, ['branch', 'bunch']); B.push(M4(0, p.h * .92, 0)); if (p.kind === 'branch') twig(B, p.h * .9, p.flowers, 2, q);
    else posy(B, p.h * .5, p.flowers, q); B.pop(); } });
function twig(B, L, c, n, q) { const { R } = q, tips = [], grow = (p, d, L, r, n) => { const pts = [p.clone()]; let o = p.clone(); const e = d.clone(); for (let i = 0; i < 3;
  i++) { e.add(V3(R(-.4, .4), R(-.05, .3), R(-.4, .4))).normalize(); o = o.clone().addScaledVector(e, L / 3); pts.push(o); if (n < 2) tips.push(o.clone()); }
    tu(B, pts, r, bark(0x4a2c20), 4, 5); if (n > 0) for (let k = 0; k < 2; k++) grow(o, e.clone().multiplyScalar(.7).add(V3(R(-1, 1), R(0, .7), R(-.8, .8))).normalize(), L * .68,
      r * .62, n - 1); };
  for (let k = 0; k < 3; k++) grow(V3(), V3(Math.cos(k * 2.1) * .35, 1, Math.sin(k * 2.1) * .35).normalize(), L * .5, L * .03, n); for (const t of tips) for (let k = 0; k < 2;
    k++) blossom(B, t.x + R(-.03, .03), t.y + R(-.02, .03), t.z + R(-.03, .03), R(.018, .028), c, q, R(-1, 1), R(-1, 1)); }
/* a flower of five petals, 15 triangles */
const PETALS = (() => { const p = [], n = []; for (let k = 0; k < 5; k++) { const a = k / 5 * TAU, P = (r, t, y) => [Math.cos(a + t) * r, y, Math.sin(a + t) * r], q = [[0, 0, 0], P(.75,
  -.42, .22), P(1.05, -.16, .3), P(1.05, .16, .3), P(.75, .42, .22)];
  for (let j = 1; j < 4; j++) for (const v of [q[0], q[j + 1], q[j]]) { p.push(...v); n.push(-v[0] * .3, 1, -v[2] * .3); } } const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); return g;
    })(), BUD = new THREE.OctahedronGeometry(1, 0);
const tint = (c, q, h = .012, l = .12) => new THREE.Color(c).offsetHSL(q.R(-h, h), 0, q.R(-l * .7, l)); const petal = c => ({ t: T.PETAL, c, z: .7 });
const blossom = (B, x, y, z, r, c, q, rx = 0, rz = 0, eye = 0xffd24a) => { B.add(PETALS, M4(x, y, z, rx, q.R(0, 6), rz, r), petal(tint(c, q)));
  B.add(BUD, M4(x + rz * -.004, y + r * .12, z + rx * .004, 0, 0, 0, r * .24), petal(eye)); };
const LEAF = ball(1, 5, 3), leaf = (B, x, y, z, r, o, rx = 0, ry = 0, rz = 0, w = .5) => B.add(LEAF, M4(x, y, z, rx, ry, rz, r, r * .16, r * w), o);
function posy(B, r, c, q) { const n = 13, list = Array.isArray(c) ? c : [c, c, 0xf6e8d0]; for (let i = 0; i < n;
  i++) { const a = i * 2.4, k = Math.sqrt((i + .5) / n), x = Math.cos(a) * k * r, z = Math.sin(a) * k * r, y = r * (1.1 - .5 * k * k);
  rod(B, [0, 0, 0], [x, y, z], r * .025, paint(0x4a7a34), 4); blossom(B, x, y, z, r * q.R(.26, .36), q.pick(list), q, Math.sin(a) * k * .8, -Math.cos(a) * k * .8); }
  for (let i = 0; i < 9; i++) { const a = i * 2.4 + 1; leaf(B, Math.cos(a) * r * .55, r * q.R(.3, .7), Math.sin(a) * r * .55, r * .32, paint(q.pick([0x2f7a2c, 0x4a8a34, 0x225e22]), .5),
    0, -a, .6); } }
const FRUIT = { orange: [[0xf0780f, 0xf58a18, 0xe96a0c], .86], apple: [[0xb8161a, 0xd02a20, 0xc8401c, 0x9db83a], .92], pear: [[0xc8b83a, 0xa8b03a], 1.15], lemon: [[0xf2d02a, 0xf6da48],
  .8], peach: [[0xf0a070, 0xf4b487], .95], plum: [[0x5a2450, 0x6e2c5e], .92] };
/* one piece of fruit: kind 'orange' 'apple' 'pear' 'lemon' 'peach' 'plum'; r .055 */
export const fruit = thing('fruit', { kind: 'apple', r: .055, leaf: true }, (B, { kind, r, leaf: lf }, q) => { const [cs, k] = FRUIT[need('fruit kind', kind, FRUIT)],
  o = paint(q.pick(cs), kind === 'orange' || kind === 'peach' ? .5 : .24); bl(B, 0, r * k * .97, 0, r, o, 1, k, 1, 0, 0, kind === 'lemon' ? PI / 2 : 0, 11);
  if (kind === 'pear') bl(B, r * .1, r * 1.9, 0, r * .55, o, 1, 1.2, 1, 0, 0, -.1, 9);
  if (kind === 'lemon') return; const y = kind === 'pear' ? r * 2.5 : r * k * 1.86; rod(B, [0, y, 0], [r * .18, y + r * .42, 0], r * .07, bark(0x4a3018), 4);
    if (lf && q.r() < .6) leaf(B, r * .5, y + r * .25, 0, r * .55, paint(0x2f7a2c, .4), 0, q.R(0, 6), .3); });
/* pile: a pyramid of fruit, rows 3, r .055 */
export const pile = thing('pile', { kind: 'orange', rows: 3, r: .055 }, (B, { kind, rows, r }, q) => { let Y = 0; for (let k = rows; k > 0; k--) { for (let i = 0; i < k;
  i++) for (let j = 0; j < k; j++) if (!(k > 2 && (i === 0 || i === k - 1) && (j === 0 || j === k - 1))) fruit(B, { x: (i - (k - 1) / 2) * r * 1.95, y: Y,
  z: (j - (k - 1) / 2) * r * 1.95, r, kind, seed: q.r() }); Y += r * 1.36; } });
/* fruitBowl: r .2, kinds, colour */
export const fruitBowl = thing('fruitBowl', { r: .2, kinds: ['apple', 'orange', 'pear', 'lemon'], colour: 0x3b7fa0 }, (B, { r, kinds, colour }, q) => { bowl(B, { r, colour });
  const f = r * .3; for (let i = 0; i < 13; i++) { const a = i * 2.4, k = i < 7 ? .56 : i < 12 ? .3 : 0;
  fruit(B, { x: Math.cos(a) * r * k, y: r * (i < 7 ? .42 : i < 12 ? .78 : 1.02), z: Math.sin(a) * r * k, r: f * q.R(.88, 1.05), kind: q.pick(kinds), ry: a, seed: q.r() }); }
  for (let i = 0; i < 16; i++) bl(B, r * (.75 + .1 * Math.sin(i * 2)), r * (.86 - .05 * (i % 5)), r * (.1 * Math.cos(i * 2.4)), r * .085, paint(0x4a1c4a, .2)); });
const crust = q => paint(q.pick([0xc07a34, 0xb0682a, 0xcf8c42]), .62);
/* bread: kind 'loaf' 'round' 'long' 'bun' 'croissant' 'ring' */
export const bread = thing('bread', { kind: 'loaf', r: .11 }, (B, { kind, r }, q) => { const o = crust(q), pale = paint(0xe8c48a, .8);
  need('bread kind', kind, ['loaf', 'round', 'long', 'bun', 'croissant', 'ring']);
  if (kind === 'loaf') { box(B, 0, r * .45, 0, r * 2.1, r * .9, r * 1.15, o, r * .2); bl(B, 0, r * .85, 0, r, o, 1.1, .5, .62); for (let i = 0; i < 4;
    i++) bl(B, (i - 1.5) * r * .42, r * 1.3, 0, r * .3, pale, .3, .16, 1.3, 0, .35); }
  if (kind === 'round') { bl(B, 0, r * .42, 0, r, o, 1.1, .62, 1.1); for (let i = -1; i <= 1;
    i++) for (const s of [0, 1]) bl(B, s ? 0 : i * r * .34, r * 1.0 - Math.abs(i) * r * .07, s ? i * r * .34 : 0, r * .5, pale, s ? 1 : .1, .08, s ? .1 : 1); }
  if (kind === 'long') { lk(B, [[-r * 2.6, r * .3, 0], [0, r * .42, r * .1], [r * 2.6, r * .3, 0]], r * .42, o, t => .45 + .55 * Math.pow(Math.sin(PI * t), .4), 12, 9); for (let i = 0;
    i < 6; i++) bl(B, (i - 2.5) * r * .75, r * .8, r * .06, r * .34, pale, 1, .16, .28, 0, .6); }
  if (kind === 'bun') { bl(B, 0, r * .4, 0, r * .75, o, 1, .66, 1); for (let i = 0; i < 9;
    i++) bl(B, Math.cos(i * 2.4) * r * .07 * i ** .7, r * .86 - i * r * .012, Math.sin(i * 2.4) * r * .07 * i ** .7, r * .045, pale, 1.5, .6, 1, 0, i); }
  if (kind === 'croissant') { for (let i = 0; i < 9; i++) { const a = (i - 4) * .3, w = 1 - Math.abs(i - 4) * .17;
    bl(B, Math.sin(a) * r * 1.1, r * .34 * w + r * .06, r * (1 - Math.cos(a)) * 1.2, r * .5 * w, o, .5, .85, 1.05, 0, -a); } }
  if (kind === 'ring') { tor(B, 0, r * .28, 0, r * .62, r * .3, o, PI / 2, 0, 0, 20); for (let i = 0; i < 10;
    i++) bl(B, Math.cos(i * .63) * r * .62, r * .57, Math.sin(i * .63) * r * .62, r * .06, pale, 1.4, .5, 1, 0, i); } });
/* cake: r .16, layers 2, colour, icing, slice true = one slice is cut out; candles 0 */
export const cake = thing('cake', { r: .16, layers: 2, colour: 0xc98a52, icing: 0xf6e8dc, berries: 0xb8161a, candles: 0, group: 0 }, (B, p, q) => { const { r } = p, h = r * .42;
  plate(B, { r: r * 1.3, rim: 0 }); let R0 = r, y = r * .14; for (let k = 0; k < p.layers; k++) { const pts = [[0, 0], [R0, 0], [R0, h * .5], [0, h * .5]];
  lt(B, 0, y, 0, 1, pts, paint(p.colour, .85), 26); lt(B, 0, y + h * .45, 0, 1, [[R0 * 1.02, 0], [R0 * 1.05, h * .25], [R0 * 1.0, h * .5], [R0 * .9, h * .56], [0, h * .56]],
  paint(p.icing, .45), 26);
    for (let i = 0; i < 14; i++) { const a = i / 14 * TAU; bl(B, Math.cos(a) * R0 * 1.02, y + h * .42, Math.sin(a) * R0 * 1.02, R0 * .09, paint(p.icing, .45), 1, 1.4 + .6 * hash(i + k),
      .7, 0, -a); if (p.berries && k === p.layers - 1) bl(B, Math.cos(a) * R0 * .82, y + h * 1.12, Math.sin(a) * R0 * .82, R0 * .085, paint(p.berries, .15)); } y += h * .98; R0 *= .74;
      }
  R0 /= .74; for (let i = 0; i < p.candles; i++) { const a = i / p.candles * TAU, x = Math.cos(a) * R0 * .5, z = Math.sin(a) * R0 * .5;
    cy(B, x, y + r * .22, z, r * .03, r * .03, r * .42, paint([0xe0508a, 0x4a9ac0, 0xf0c030][i % 3], .4), 7);
    lk(B, [[x, y + r * .43, z], [x, y + r * .52, z], [x, y + r * .66, z]], r * .05, glow(0xffb040, 3, p.group, .3)); } });
/* pie: r .15 with a lattice; cheese: a wheel with a wedge cut out; ham */
export const pie = thing('pie', { r: .15, fill: 0x8a1c2c }, (B, { r, fill }) => { const o = paint(0xd09a54, .7);
  lt(B, 0, 0, 0, r, [[0, 0], [.8, 0], [1.02, .32], [1.06, .36], [.98, .37], [0, .33]], paint(0xb8bcc0, .4), 24); cy(B, 0, r * .33, 0, r * .92, r * .92, r * .05, paint(fill, .15), 24);
  for (let i = -2; i <= 2; i++) for (const s of [0, 1]) { const L = 2 * r * Math.sqrt(1 - (i * .32) ** 2) * .93;
  box(B, s ? 0 : i * r * .32, r * (.38 + s * .02), s ? i * r * .32 : 0, s ? L : r * .13, r * .05, s ? r * .13 : L, o, .004); } for (let i = 0; i < 22; i++) { const a = i / 22 * TAU;
  bl(B, Math.cos(a) * r, r * .39, Math.sin(a) * r, r * .13, o, 1, .6, 1, 0, 0, 0, 6); } });
export const cheese = thing('cheese', { r: .13, colour: 0xe8b23a }, (B, { r, colour }, q) => { cy(B, 0, .012, 0, r * 1.5, r * 1.5, .024, paint(0xb57a44, .5), 24); const s = r * .72;
  B.add(new THREE.CylinderGeometry(r, r, s, 26, 1, false, .5, TAU - .9), M4(0, .024 + s / 2, 0), paint(colour, .4));
  for (const a of [.5, -.4]) B.add(plane(r, s), M4(Math.sin(a) * r / 2, .024 + s / 2, Math.cos(a) * r / 2, 0, a - PI / 2, 0), paint(0xf3d880, .6));
  B.push(M4(r * .75, .024, r * .95, 0, .7, 0, .8)); B.add(new THREE.CylinderGeometry(r, r, s, 6, 1, false, -.35, .7), M4(0, s / 2, -r * .6), paint(0xf0cc68, .5)); B.pop(); });
const DUMP = outward(grid(12, 9, (u, v) => { const x = -1 + 2 * u, a = v * TAU, s = Math.sin(a), r = Math.pow(Math.max(0, 1 - x * x), .42), up = Math.max(0, s);
  return [x * (1.2 + .12 * up), r * (s > 0 ? Math.pow(up, .8) * .86 : s * .32) + .3, r * Math.cos(a) * .66 * (1 - .8 * Math.pow(up,
  1.2)) - x * x * .42 + .1 * up * up * Math.sin(x * 15)]; }));
/* dumplings: on a plate, r .2, n 14 */
export const dumplings = thing('dumplings', { r: .2, n: 14, colour: 0xfff0da }, (B, { r, n, colour }, q) => { plate(B, { r }); for (let k = 0; k < n;
  k++) { const out = k < n * .62, m = Math.ceil(n * .62), a = out ? k / m * TAU : (k - m) / (n - m) * TAU, d = out ? r * .66 : r * .28;
  B.add(DUMP, M4(Math.cos(a) * d, r * (out ? .13 : .3), Math.sin(a) * d, 0, -a + PI / 2 + q.R(-.2, .2), 0, r * .2), paint(colour, .4)); } });
/* tray: round and flat, r .34, of: 'dumplings' 'buns' 'cookies' 'berries' 'none' */
export const tray = thing('tray', { r: .34, of: 'dumplings' }, (B, { r, of }, q) => { need('tray of', of, ['dumplings', 'buns', 'cookies', 'berries', 'none']);
  cy(B, 0, .012, 0, r, r, .024, STRAW, 26); tor(B, 0, .035, 0, r, .022, STRAW, PI / 2, 0, 0, 28); tor(B, 0, .058, 0, r * 1.005, .012, BARK, PI / 2, 0, 0, 28); if (of === 'none') return;
  const g = of === 'dumplings' ? [.165, .12] : of === 'berries' ? [.05, .05] : [.13, .13];
  for (let i = -12; i <= 12; i++) for (let j = -12; j <= 12; j++) { const x = (i + (j % 2) * .5) * g[0], z = j * g[1]; if (Math.hypot(x, z) > r - g[0] * .55 || q.r() < .04) continue;
    if (of === 'dumplings') B.add(DUMP, M4(x, .03, z, 0, q.R(-.13, .13), 0, .06 * q.R(.95, 1.07)), paint(q.pick([0xffffff, 0xfff4e2, 0xf6ead8]), .4));
    else if (of === 'buns') bl(B, x, .055, z, .058, paint(q.pick([0xfff2de, 0xf4e2c4]), .7), 1, .75, 1); else if (of === 'cookies') { cy(B, x, .036, z, .05, .054, .02, crust(q), 12);
    for (let k = 0; k < 4; k++) bl(B, x + q.R(-.03, .03), .048, z + q.R(-.03, .03), .008, paint(0x3a1c10, .3));
    } else bl(B, x, .045, z, .024, paint(q.pick([0x8f1420, 0x5a2450, 0xc02430]), .3)); } });
/* steamer: baskets of cane, r .2, n 3 storeys, open true shows the buns */
export const steamer = thing('steamer', { r: .2, n: 3, open: false }, (B, { r, n, open }, q) => { const h = r * .5; for (let k = 0; k < n; k++) { const Y = k * h;
  lt(B, 0, Y, 0, 1, [[r * .93, 0], [r, 0], [r, h * .92], [r * .93, h * .92], [r * .93, 0]], STRAW, 26);
  for (const e of [.12, .8]) tor(B, 0, Y + h * e, 0, r * 1.005, r * .035, paint(0xa06a34, .6), PI / 2, 0, 0, 26); for (let i = 0; i < 4;
  i++) box(B, Math.cos(i * PI / 2 + .3) * r, Y + h * .45, Math.sin(i * PI / 2 + .3) * r, .02, h * .7, .035, paint(0x8a5626), .005, 0, -(i * PI / 2 + .3), 0);
  cy(B, 0, Y + h * .2, 0, r * .94, r * .94, .015, STRAW, 22); }
  const Y = n * h; if (!open) { lt(B, 0, Y, 0, r, [[1, 0], [1, .12], [.85, .24], [.5, .34], [0, .38]], STRAW, 26);
    tor(B, 0, Y + r * .06, 0, r * 1.005, r * .035, paint(0xa06a34, .6), PI / 2, 0, 0, 26); tor(B, 0, Y + r * .4, 0, r * .12, r * .03, BARK, 0, 0, 0, 12, PI); } else for (let k = 0;
    k < 7; k++) { const a = k * 1.05, d = k === 6 ? 0 : r * .6; bl(B, Math.cos(a) * d, Y - h * .1, Math.sin(a) * d, r * .3, paint(0xfff2de, .7), 1, .78, 1, 0, 0, 0, 11); } });
/* fish: a whole one, L .5; on: 'plate' | 'none' ; colour, belly */
export const fish = thing('fish', { L: .42, colour: 0xb8481a, belly: 0xe9a052, on: 'plate' }, (B, { L, colour, belly, on }, q) => { const s = L / 1.95, c = paint(colour, .16),
  be = paint(belly, .3), f = u => Math.pow(Math.sin(PI * Math.pow(clamp(u, 0, 1), .72)), .75) * .27 + .035 * u; need('fish on', on, ['plate', 'none']);
  if (on === 'plate') { B.push(M4(0, 0, 0, 0, 0, 0, 1, 1, .62)); lt(B, 0, 0, 0, L * .62, PLATE, PORC, 30); tor(B, 0, L * .122, 0, L * .6, .006, BLUE, PI / 2, 0, 0, 30);
    cy(B, 0, L * .08, 0, L * .47, L * .4, .01, paint(0x5a1c0a, .08), 26); B.pop(); for (let k = 0; k < 9;
    k++) bl(B, L * (-.42 + k * .1), L * .1, (k % 2 ? 1 : -1) * L * .2, L * .055, paint(k % 2 ? 0x5fae34 : 0xf0dca0, .4), 1.5, .5, 1); for (let k = 0; k < 14;
    k++) cy(B, L * q.R(-.3, .25), L * .37, L * q.R(-.05, .05), .004, .004, .08, paint(k % 3 ? 0x5fae34 : 0xf3e7b4, .5), 4, PI / 2, 0, q.R(-1.4, 1.4)); }
  B.push(M4(L * .05, on === 'plate' ? L * .22 : .27 * s, 0, on === 'plate' ? .28 : 0, 0, on === 'plate' ? .05 : 0, s));
    B.add(outward(grid(20, 12, (u, v) => { const a = v * TAU, r = f(u), y = Math.sin(a); return [-.95 + 1.6 * u, y * r + (y < 0 ? .02 : 0), Math.cos(a) * r * .42]; })), null, c);
    B.add(outward(grid(14, 4, (u, v) => { const r = f(.08 + u * .8), a = -PI / 2 + (v - .5) * 1.7;
    return [-.95 + 1.6 * (.08 + u * .8), Math.sin(a) * r * 1.02 + .02, Math.cos(a) * r * .43]; })), null, be);
  B.add(grid(8, 4, (u, v) => [.6 + .42 * v, (u - .5) * (.12 + .75 * v), .015 * Math.sin(u * 20)]), null, c);
    B.add(grid(10, 3, (u, v) => [-.35 + .65 * u + .1 * v, .235 * (1 - .35 * u) + v * .16 * Math.sin(PI * (.15 + .75 * u)), .01 * Math.sin(u * 26)]), null, c);
    for (const e of [-1, 1]) { bl(B, -.72, .06, e * .085, .035, paint(0xf6efe0, .1), 1, 1, .5); bl(B, -.725, .06, e * .1, .02, { c: 0x0a0807, z: .06 }, 1, 1, .5);
    tor(B, -.56, 0, e * .075, .14, .008, be, 0, 0, -1.2, 12, 2.4); B.add(grid(6, 3, (u, v) => [-.42 + v * .22, -.06 - (u - .5) * .2 * (v + .2) - v * .05, e * (.11 + v * .07)]), null,
    c);
    for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) tor(B, -.3 + i * .18, .1 - j * .09, e * (.105 - .014 * i - Math.abs(j - 1) * .012), .05, .005, be, 0, 0, -1.4, 6, 2.8);
      } B.pop(); });
/* roast: a bird on a plate; noodles: a bowl with chopsticks; soup: a pot of stew with things floating */
export const roast = thing('roast', { r: .28 }, (B, { r }, q) => { B.push(M4(0, 0, 0, 0, 0, 0, r / .3)); plate(B, { r: .3 }); const c = paint(0x9a4a18, .15); for (let k = 0; k < 10;
  k++) bl(B, Math.cos(k * .63) * .23, .06, Math.sin(k * .63) * .23, .05, paint(k % 2 ? 0x6fb83a : 0x4a9a2c, .5), 1.3, .4, 1, 0, k); bl(B, 0, .15, 0, .16, c, 1.28, .8, .98);
  bl(B, -.14, .16, 0, .1, c, 1, .85, 1); for (const s of [-1, 1]) { lk(B, [[.08, .14, s * .1], [.16, .17, s * .15], [.27, .23, s * .11]], .07, c, u => 1 - .75 * u, 8, 9);
  bl(B, .285, .24, s * .105, .025, paint(0xf2e6cc, .4)); bl(B, -.04, .17, s * .15, .06, c, 1.6, .7, .5, 0, s * .3); }
  for (let k = 0; k < 6; k++) fruit(B, { x: Math.cos(k * 1.05 + .4) * .23, y: .05, z: Math.sin(k * 1.05 + .4) * .23, r: .034, kind: 'apple', seed: k }); B.pop(); });
export const noodles = thing('noodles', { r: .16, colour: 0x2f7f8c }, (B, { r, colour }, q) => { const { R } = q; B.push(M4(0, 0, 0, 0, 0, 0, r / .23)); bowl(B, { r: .23, colour });
  cy(B, 0, .13, 0, .19, .17, .02, paint(0xc8842a, .12), 18); for (let k = 0; k < 22; k++) { const a = k * 2.4, d = .16 * Math.sqrt(hash(k)), h = .15 + .05 * (1 - d / .16);
  tu(B, [...Array(5)].map((_, i) => [Math.cos(a + i * 1.1) * d * (1 + .3 * hash(k + i)), h + .02 * Math.sin(i * 2 + k), Math.sin(a + i * 1.1) * d]), .0095,
  paint(k % 3 ? 0xf2cf7a : 0xe6b654, .35), 9, 4); } for (let k = 0; k < 9; k++) bl(B, R(-.1, .1), .215, R(-.1, .1), .018, paint(k % 2 ? 0x4a9a2c : 0xd8301a, .4), 1.6, .5, 1);
  cy(B, .07, .222, -.05, .05, .05, .02, paint(0xfdf6ea, .4), 14); cy(B, .07, .234, -.05, .026, .026, .006, paint(0xf5a52a, .3), 12);
    for (const s of [0, 1]) rod(B, [-.22, .2 + s * .02, .1 + s * .03], [.26, .225, -.02 + s * .05], .007, paint(0x8e1f16, .3)); B.pop(); });
export const soup = thing('soup', { r: .24, colour: 0xc8602a, material: 'copper' }, (B, { r, colour, material }, q) => { const o = { copper: COPPER, iron: IRON, enamel: paint(0x2f6a8a,
  .18) }[need('soup material', material, ['copper', 'iron', 'enamel'])]; lt(B, 0, 0, 0, r, [[0, 0], [.8, 0], [.92, .08], [1, .3], [1, .78], [1.06, .82], [1.0, .85], [.93, .8], [.93,
  .3], [0, .2]], o, 28); for (const s of [-1, 1]) tor(B, s * r * 1.02, r * .6, 0, r * .2, r * .045, o, 0, 0, s > 0 ? -PI / 2 : PI / 2, 12, PI);
  cy(B, 0, r * .66, 0, r * .94, r * .94, .012, paint(colour, .1), 26);
  for (let k = 0; k < 26; k++) { const a = k * 2.4, d = r * .82 * Math.sqrt(k / 26), x = Math.cos(a) * d, z = Math.sin(a) * d, y = r * .69, i = k % 4;
    if (i === 0) bl(B, x, y, z, r * .1, paint(0xf4e8cc, .5), 1, .6, 1); else if (i === 1) bl(B, x, y, z, r * .1, paint(0x3d8a2c, .5), 1.4, .25, .8, .3, a);
    else if (i === 2) cy(B, x, y, z, r * .09, r * .09, r * .05, paint(0xf0761c, .4), 10); else box(B, x, y, z, r * .15, r * .1, r * .13, paint(0xb06a3a, .4), .006, .2, a); }
  rod(B, [r * .3, r * .7, 0], [r * .95, r * 1.7, r * .1], r * .035, paint(0x8a5a34, .5)); });
const veg = { cabbage(B, q, s) { for (let i = 0; i < 14; i++) { const a = i * 2.4, k = i / 14;
  bl(B, Math.cos(a) * .07 * k * s, .17 * s, Math.sin(a) * .07 * k * s, .14 * s, paint(i % 2 ? 0xcfe09a : 0xa9cc6c, .5), .62, 1.25 - .3 * k, .34, Math.sin(a) * .22, PI / 2 - a,
  -Math.cos(a) * .15, 8); } bl(B, 0, .16 * s, 0, .11 * s, paint(0xeef0c4), 1, 1.5, 1); },
  greens(B, q, s) { for (let i = 0; i < 9; i++) { const a = i * 2.4 + q.R(0, 1), r = .04 + .012 * i, l = q.R(.85, 1.15), C = Math.cos(a), S = Math.sin(a);
    lk(B, [[C * r * .5 * s, 0, S * r * .5 * s], [C * r * 1.2 * s, .14 * s * l, S * r * 1.2 * s]], .045 * s, paint(0xe4ecc8, .4), () => 1, 3, 6);
    bl(B, C * r * 1.9 * s, .25 * s * l, S * r * 1.9 * s, .1 * s, paint([0x2c7a26, 0x3d9430, 0x1f6322][i % 3], .5), .85, 1.35, .3, S * .4, PI / 2 - a, 0, 8); } },
  carrot(B, q, s) { const c = q.r() < .7 ? 0xe8701c : 0xe6dfcc; lk(B, [[0, 0, 0], [.03 * s, .14 * s, 0], [.06 * s, .28 * s, .02 * s]], .046 * s, paint(c, .45),
    t => .3 + .7 * Math.sqrt(t), 5, 8); bl(B, .06 * s, .28 * s, .02 * s, .045 * s, paint(c, .45), 1, .5, 1); for (let j = 0; j < 4;
    j++) lk(B, [[.06 * s, .29 * s, .02 * s], [(.07 + Math.cos(j * 1.6) * .03) * s, .38 * s, (.02 + Math.sin(j * 1.6) * .03) * s], [(.08 + Math.cos(j * 1.6) * .08) * s, .46 * s,
    (.02 + Math.sin(j * 1.6) * .08) * s]], .02 * s, paint(0x3d8a2c, .5), FLAME, 4, 5); },
  tomato(B, q, s) { bl(B, 0, .06 * s, 0, .07 * s, paint(q.pick([0xc8201a, 0xd83a1c]), .16), 1, .84, 1); for (let i = 0; i < 5;
    i++) leaf(B, Math.cos(i * 1.26) * .025 * s, .121 * s, Math.sin(i * 1.26) * .025 * s, .03 * s, paint(0x3a7a2c), 0, -i * 1.26, -.2); },
  pumpkin(B, q, s) { for (let i = 0; i < 10; i++) { const a = i / 10 * TAU; bl(B, Math.cos(a) * .09 * s, .12 * s, Math.sin(a) * .09 * s, .1 * s, paint(i % 2 ? 0xd8701c : 0xe07c24, .45),
    1, 1.12, .62, 0, -a, 0, 10); } rod(B, [0, .2 * s, 0], [.03 * s, .3 * s, .01 * s], .018 * s, bark(0x5a6a34)); },
  aubergine(B, q, s) { lk(B, [[-.13 * s, .05 * s, 0], [0, .055 * s, 0], [.12 * s, .07 * s, .02 * s]], .06 * s, paint(0x3a1840, .12), t => .55 + .45 * Math.cos(t * 2.2), 8, 9);
    bl(B, -.13 * s, .05 * s, 0, .032 * s, paint(0x3a1840, .12)); for (let i = 0; i < 4;
    i++) leaf(B, .12 * s, (.07 + .02 * Math.sin(i * 1.6)) * s, (.02 + .02 * Math.cos(i * 1.6)) * s, .035 * s, paint(0x4a7a34), i, 0, 0); } };
/* vegetable: kind 'cabbage' 'greens' 'carrot' 'tomato' 'pumpkin' 'aubergine' */
export const vegetable = thing('vegetable', { kind: 'cabbage' }, (B, { kind }, q) => veg[need('vegetable kind', kind, veg)](B, q, 1));
/* string: things hung up to dry from a hook at y = 0 downwards: of 'garlic' 'chilli' 'corn' 'sausage' 'herbs' 'onion' 'fish' */
export const drying = thing('drying', { of: 'garlic', L: .7 }, (B, { of, L }, q) => { need('drying of', of, ['garlic', 'chilli', 'corn', 'sausage', 'herbs', 'onion', 'fish']);
  const n = Math.round(L / .072); cy(B, 0, -.03, 0, .014, .02, .12, STRAW, 6);
  if (of === 'garlic' || of === 'onion') for (let k = 0; k < n; k++) for (let j = 0; j < 3; j++) { const a = k * 1.1 + j * TAU / 3, r = .055 + .01 * k / n;
    bl(B, Math.cos(a) * r, -.1 - k * .072, Math.sin(a) * r, .048, of === 'onion' ? paint(q.pick([0xb8672a, 0xa8541c, 0x8a2a4a]), .3) : paint(k % 3 ? 0xf3e8dc : 0xe6cfd6, .55), 1, .95,
    1, 0, 0, 0, 7); }
  if (of === 'chilli') { cy(B, 0, -L / 2, 0, .008, .008, L, STRAW, 4); for (let k = 0; k < L * 50;
    k++) { const a = k * 2.4, h = -.03 - k / 50, r = .1 * (1 - .25 * k / 50 / L), C = Math.cos(a), S = Math.sin(a);
    lk(B, [[0, h, 0], [C * r * .8, h - .03, S * r * .8], [C * r * 1.1, h - .13, S * r * 1.1]], .02, paint(k % 4 ? 0xc4160c : 0x8f0f0a, .22)); } }
  if (of === 'corn') { const g = kept('corn', () => outward(grid(14, 7, (u, v) => { const r = .046 * Math.pow(Math.max(0, Math.sin(PI * (.06 + .93 * v))),
    .55) * (1 + .13 * Math.abs(Math.sin(u * PI * 9))), a = u * TAU; return [Math.cos(a) * r, .02 - v * .24, Math.sin(a) * r]; }))); for (let k = 0; k < L * 14; k++) { const a = k * 2.4;
    B.push(M4(Math.cos(a) * .06, -.1 - Math.floor(k / 3) * .16, Math.sin(a) * .06, Math.sin(a) * .3, 0, Math.cos(a) * .3)); B.add(g, null, paint(k % 3 ? 0xf0b01c : 0xe8960e, .4));
    for (let j = 0; j < 3; j++) lk(B, [[0, .02, 0], [Math.cos(j * 2.1) * .04, .08, Math.sin(j * 2.1) * .04], [Math.cos(j * 2.1) * .02, .17, Math.sin(j * 2.1) * .02]], .02,
    paint(0xd8c890), FLAME, 3, 5); B.pop(); } }
  if (of === 'sausage') { const o = paint(0x8e2414, .25); for (const s of [-1, 1]) for (let k = 0; k < L / .27; k++) { const h = -.06 - k * .27, w = s * (.045 + .012 * k);
    tu(B, [[w, h, 0], [w + s * .025, h - .12, .01], [w, h - .245, 0]], .034, o, 7, 7); bl(B, w, h, 0, .034, o); bl(B, w, h - .245, 0, .034, o); } }
  if (of === 'herbs') for (let k = 0; k < 26; k++) { const a = k * 2.4, r = .03 + .07 * hash(k), h = -.15 - .3 * hash(k + 5);
    lk(B, [[0, 0, 0], [Math.cos(a) * r * .4, h * .5, Math.sin(a) * r * .4], [Math.cos(a) * r * 1.3, h, Math.sin(a) * r * 1.3]], .022, paint(q.pick([0x5a7a3a, 0x7a8a4a, 0x46662f,
    0x8a6a8a]), .8), FLAME, 4, 4); }
  if (of === 'fish') { B.push(M4(0, -.33, 0, 0, 0, PI / 2)); B.push(M4(0, -.08, 0)); fish(B, { L: .55, on: 'none', colour: 0xa8865a, belly: 0xd8bc88 }); B.pop(); B.pop(); } });
const COVERS = [0x7a2a22, 0x2f4f6a, 0x3a5a3a, 0x8a6a34, 0x4a2c4a, 0x9a4a2a, 0x24404a, 0xb8923a, 0x5a1c24, 0xc8b898];
const book1 = (B, x, y, z, w, h, d, c, rx = 0, ry = 0, rz = 0) => { B.push(M4(x, y, z, rx, ry, rz)); box(B, 0, 0, 0, w, h, d, paint(c, .55), .006);
  box(B, 0, 0, -.004, w * .7, h * .94, d * .99, paint(0xe8dcc0, .9), .003); if (w > .025) for (const k of [-.32, .3]) box(B, 0, h * k, d / 2, w * 1.02, h * .035, .006, GOLD, .002);
  B.pop(); };
/* books: a row w .5 wide (or stack: true), leaning at the end */
export const books = thing('books', { w: .5, h: .24, stack: false, colours: COVERS }, (B, { w, h, stack, colours }, q) => { const { R, pick } = q; if (stack) { let y = 0;
  for (let k = 0; k < Math.max(2, Math.round(h / .05)); k++) { const t = R(.03, .055), a = R(.2, .27), b = R(.15, .19); B.push(M4(0, y + t / 2, 0, 0, R(-.35, .35), 0));
  book1(B, 0, 0, 0, t, a, b, pick(colours), 0, 0, PI / 2); B.pop(); y += t; } return { on: [{ y, w: .15, d: .12, clear: .3 }] }; }
  let x = -w / 2; while (x < w / 2 - .06) { const t = R(.022, .055), H = h * R(.72, 1), lean = w / 2 - x < .13;
    book1(B, x + t / 2 + (lean ? .03 : 0), H / 2, R(-.01, .01), t, H, h * R(.62, .75), pick(colours), 0, 0, lean ? .2 : 0); x += t + .003; } });
/* openBook: lies open, w .36 */
export const openBook = thing('openBook', { w: .36, cover: 0x7a2a22 }, (B, { w, cover }) => { box(B, 0, .006, 0, w * 1.05, .012, w * .72, paint(cover, .5), .004);
  for (const s of [-1, 1]) { B.sheet(8, 1, (u, v) => [s * u * w / 2, .016 + .028 * Math.sin(Math.pow(u, .55) * PI) * (1 - u * .5), (v - .5) * w * .66], [0, 1, 0], paint(0xf0e6cc, .9));
  for (let i = 0; i < 8; i++) box(B, s * w * .27, .034 - .001 * 8, (i - 3.5) * w * .068, w * (.3 + .06 * hash(i)), .002, .005, paint(0x4a4038), .001); } });
/* boxes: a pile of n parcels with ribbons */
export const parcels = thing('parcels', { n: 3, w: .34, colours: [0xc8201c, 0x1f6f68, 0xe0a030, 0x3a5a96] }, (B, { n, w, colours }, q) => { let y = 0; for (let k = 0; k < n;
  k++) { const a = w * (1 - k * .24), h = a * q.R(.42, .62), d = a * .78, c = colours[(k + q.n(4)) % colours.length], g = k % 2 ? paint(0xf0e6d0, .4) : GOLD;
  B.push(M4(0, y, 0, 0, q.R(-.4, .4), 0)); box(B, 0, h / 2, 0, a, h, d, paint(c, .5), .01); box(B, 0, h / 2, 0, a * .11, h + .006, d + .006, g, .003);
  box(B, 0, h / 2, 0, a + .006, h + .006, a * .11, g, .003);
  if (k === n - 1) for (const s of [-1, 1]) tor(B, s * a * .16, h + a * .05, 0, a * .13, a * .03, g, 0, s * .5, 0, 12); B.pop(); y += h; } });
/* candle: h .2, r .03, colour, stick 'brass' | 'none'; it is lit in its power group and gives no light by itself (add lamp) */
export const candle = thing('candle', { h: .2, r: .028, colour: 0xf2e6cc, stick: true, group: 0 }, (B, { h, r, colour, stick, group }, q) => { if (stick) lt(B, 0, 0, 0, r, [[0, 0],
  [2.4, 0], [2.4, .3], [1, .8], [.7, 1.4], [1.5, 1.9], [1.5, 2.2], [0, 2.2]], BRASS, 14); const y = stick ? r * 2.1 : 0; cy(B, 0, y + h / 2, 0, r, r * 1.05, h, paint(colour, .35), 12);
  bl(B, 0, y + h, 0, r * .98, paint(colour, .3), 1, .3, 1); lk(B, [[0, y + h, 0], [0, y + h + r * 2.3, 0], [0, y + h + r * 5, 0]], r * .75, glow(0xffb040, 3.2, group, q.r()), FLAME, 6,
  7); });
/* pot: a plant in a pot; kind 'fern' 'cactus' 'flowers' 'snake' 'herb' 'rubber'; h .4 */
export const pot = thing('pot', { kind: 'herb', h: .36, colour: 0, flowers: 0xd8405a }, (B, { kind, h, colour, flowers }, q) => { need('pot kind', kind, ['fern', 'cactus', 'flowers',
  'snake', 'herb', 'rubber']); const r = h * .3, { R, pick } = q; lt(B, 0, 0, 0, r, [[0, 0], [.66, 0], [.72, .05], [.95, 1.0], [1.06, 1.02], [1.08, 1.25], [.96, 1.26], [.9, 1.05], [0,
  1.0]], colour ? paint(colour, .4) : pick([paint(0xb8643a, .75), paint(0xd8d2c4, .3), paint(0x2f6f78, .25)]), 20); cy(B, 0, r * 1.05, 0, r * .92, r * .9, .02, bark(0x3a2416), 16);
  const y = r * 1.1, G = [0x2f7a2c, 0x3f8f30, 0x225e22, 0x5a9a40], H = h - y;
  if (kind === 'herb' || kind === 'flowers') { for (let i = 0; i < 46; i++) { const u = (i + .5) / 46, p = Math.acos(1 - 1.5 * u), a = i * 2.4, d = H * .62;
    leaf(B, Math.sin(p) * Math.cos(a) * d, y + H * .32 + Math.cos(p) * H * .62, Math.sin(p) * Math.sin(a) * d, h * .12, paint(pick(G), .45), R(-.6, .6), -a, R(-.8, .3));
    } if (kind === 'flowers') for (let i = 0; i < 15; i++) { const u = (i + .5) / 15, p = Math.acos(1 - 1.2 * u), a = i * 2.4 + 1, d = H * .7;
    blossom(B, Math.sin(p) * Math.cos(a) * d, y + H * .34 + Math.cos(p) * H * .7, Math.sin(p) * Math.sin(a) * d, h * .085, Array.isArray(flowers) ? pick(flowers) : flowers, q,
    Math.sin(a) * .8, -Math.cos(a) * .8); } }
  if (kind === 'fern' || kind === 'snake') for (let i = 0; i < (kind === 'fern' ? 22 : 11);
    i++) { const a = i * 2.4, l = H * R(.75, 1.15), C = Math.cos(a), S = Math.sin(a), k = kind === 'fern' ? .75 : .16;
    lk(B, [[C * .02, y, S * .02], [C * l * k * .5, y + l * (k > .5 ? .7 : .55), S * l * k * .5], [C * l * k, y + l * (k > .5 ? .5 + .4 * hash(i) : 1), S * l * k]],
    h * (k > .5 ? .035 : .05), paint(pick(G), .4), FLAME, 6, 4); }
  if (kind === 'rubber') { rod(B, [0, y, 0], [0, h * .95, 0], h * .02, bark(0x5a3a24)); for (let i = 0; i < 15; i++) { const a = i * 2.4, t = .2 + .8 * i / 15;
    leaf(B, Math.cos(a) * h * .17, y + H * t, Math.sin(a) * h * .17, h * .17, paint(pick([0x1f5a34, 0x2a6e3a, 0x184a2c]), .18), 0, -a, .5 - .6 * (1 - t), .55); } }
  if (kind === 'cactus') { const o = paint(0x4a8a4a, .6); for (const [x, Y, s, t] of [[0, 0, 1, 1.9], [.5, .8, .5, 1.5], [-.45, 1.1, .42, 1.4]]) { bl(B, x * r, y + (Y + t * s * .5) * r,
    0, r * .62 * s, o, 1, t, 1, 0, 0, -x * .5); for (let i = 0; i < 14; i++) { const a = i * 2.4, u = (i / 14 - .3) * 1.4;
    bl(B, x * r + Math.cos(a) * r * .6 * s * Math.cos(u), y + (Y + t * s * .5) * r + Math.sin(u) * r * .6 * s * t, Math.sin(a) * r * .6 * s * Math.cos(u), r * .035, paint(0xf0ecd0));
    } } blossom(B, 0, y + r * 2.1, 0, r * .3, flowers, q); } });
/* clock: a standing or wall clock; h .3; hour, minute */
export const clock = thing('clock', { h: .3, hour: 10, minute: 9, wall: false, colour: 0x6b3a1e }, (B, { h, hour, minute, wall, colour }) => { const r = h * .4, y = wall ? 0 : r * 1.18;
  B.push(M4(0, y, wall ? .03 : 0)); cy(B, 0, 0, 0, r * 1.12, r * 1.12, .06, paint(colour, .35), 30, PI / 2); tor(B, 0, 0, .032, r * 1.02, r * .07, BRASS, 0, 0, 0, 30);
  cy(B, 0, 0, .03, r, r, .01, paint(0xf8ecd0, .4), 30, PI / 2); for (let k = 0; k < 12; k++) { const a = k / 12 * TAU;
  box(B, Math.sin(a) * r * .82, Math.cos(a) * r * .82, .037, k % 3 ? r * .04 : r * .08, r * .15, .005, paint(0x20100c), .001, 0, 0, -a); }
  for (const [a, l, w] of [[(hour + minute / 60) / 12 * TAU, .52, .07], [minute / 60 * TAU, .76, .045]]) box(B, Math.sin(a) * r * l / 2, Math.cos(a) * r * l / 2, .042, r * w, r * l,
    .005, paint(0x20100c), .001, 0, 0, -a); B.pop(); if (!wall) for (const s of [-1, 1]) lk(B, [[s * r * .5, r * .3, 0], [s * r * .9, r * .1, 0], [s * r * 1.1, .01, 0]], r * .14, BRASS,
    () => 1, 5, 6); });
/* globe, hourglass, radio, basket of yarn, tools: things for shelves and desks */
export const globe = thing('globe', { h: .36 }, (B, { h }) => { const r = h * .36, y = h * .58; bl(B, 0, y, 0, r, paint(0x2f6f8a, .25), 1, 1, 1, 0, 0, 0, 22); for (let i = 0; i < 26;
  i++) { const p = Math.acos(1 - 2 * hash(i * 3 + 1)), a = Math.floor(i / 5) * 1.3 + hash(i) * .9, sp = Math.sin(p);
  bl(B, sp * Math.cos(a) * r * .97, y + Math.cos(p) * r * .97, sp * Math.sin(a) * r * .97, r * (.12 + .14 * hash(i + 4)), paint(i % 3 ? 0xb8a052 : 0x6a8a3e, .5), 1, 1, .7, 0, -a, 0, 7);
  } tor(B, 0, y, 0, r * 1.1, r * .04, BRASS, 0, 0, .4, 26, PI * 1.05); lt(B, 0, 0, 0, r, [[0, 0], [.8, 0], [.8, .08], [.3, .2], [.12, .32], [.1, .55]], paint(0x5a3018, .35), 18); });
export const radio = thing('radio', { w: .4, colour: 0x7a4420, group: 0 }, (B, { w, colour, group }) => { const h = w * .62; box(B, 0, h / 2, 0, w, h, w * .42, paint(colour, .3), .04);
  cy(B, -w * .2, h * .52, w * .212, h * .32, h * .32, .02, paint(0xd8b070, .8), 22, PI / 2); for (let i = -3; i <= 3;
  i++) box(B, -w * .2, h * .52 + i * h * .08, w * .225, h * .6 * Math.sqrt(1 - (i / 4) ** 2), .006, .01, paint(0x4a2a14), .001);
  box(B, w * .24, h * .66, w * .212, w * .34, h * .26, .015, glow(0xffa040, .9, group), .004);
  for (const s of [-1, 1]) cy(B, w * (.24 + s * .1), h * .28, w * .22, w * .045, w * .045, .03, BRASS, 14, PI / 2); });
export const yarn = thing('yarn', { r: .2, colours: [0xc8433a, 0xe0a030, 0x3a7a86, 0xe8dcc8, 0x8a4a7a] }, (B, { r, colours }, q) => { basket(B, { r, h: r * .9 }); for (let i = 0; i < 6;
  i++) { const a = i * 1.26, d = i < 5 ? r * .5 : 0, c = colours[i % colours.length], R0 = r * .4, x = Math.cos(a) * d, y = r * (i < 5 ? .85 : 1.2), z = Math.sin(a) * d;
  bl(B, x, y, z, R0, { t: T.WOOL, c }, 1, 1, 1, 0, 0, 0, 12); for (let k = 0; k < 5; k++) tor(B, x, y, z, R0 * .98, R0 * .06, { t: T.WOOL, c }, k * .65, k * 1.1, 0, 16); } });
/* tools: a handful in a pot (kitchen spoons or workshop tools): of 'spoons' 'brushes' 'tools' */
export const potOf = thing('potOf', { of: 'spoons', h: .32, colour: 0 }, (B, { of, h, colour }, q) => { need('potOf of', of, ['spoons', 'brushes', 'tools']); const r = h * .2;
  cy(B, 0, h * .22, 0, r, r * .85, h * .44, colour ? paint(colour, .2) : q.pick([PORC, paint(0x2f6f78, .2), paint(0xb8643a, .7)]), 16);
  disc(B, 0, h * .441, 0, r * .9, paint(0x1a100c, .9), 14); for (let k = 0; k < 7; k++) { const a = k * 2.4, C = Math.cos(a), S = Math.sin(a), e = [C * r * 1.7, h * q.R(.8, 1),
  S * r * 1.7]; rod(B, [C * r * .3, h * .1, S * r * .3], e, h * .018, k % 3 ? paint(0xb98a54, .6) : STEEL);
  if (of === 'spoons') bl(B, ...e, h * .075, k % 3 ? paint(0xb98a54, .6) : STEEL, .8, 1.25, .35, 0, a);
  else if (of === 'brushes') lk(B, [e, [e[0] + C * .01, e[1] + h * .1, e[2] + S * .01], [e[0] + C * .015, e[1] + h * .2, e[2] + S * .015]], h * .045, paint([0xc8433a, 0x3a7aa6,
  0xe0a030, 0x2a1a14][k % 4], .8), FLAME, 4, 6); else box(B, ...e, h * .2, h * .08, h * .08, k % 2 ? IRON : STEEL, .008, 0, a); } });
/* tool: one tool lying down: kind 'hammer' 'saw' 'plane' 'wrench' */
export const tool = thing('tool', { kind: 'hammer', L: .34 }, (B, { kind, L }, q) => { need('tool kind', kind, ['hammer', 'saw', 'plane', 'wrench']); const w = paint(0xa87444, .5);
  if (kind === 'hammer') { cy(B, 0, .03, 0, .013, .017, L, w, 8, 0, 0, PI / 2); box(B, -L / 2, .035, 0, .045, .05, .13, STEEL, .01);
  } if (kind === 'saw') { const g = new THREE.Shape([[-.5, 0], [.32, 0], [.32, .2], [-.5, .09]].map(p => new THREE.Vector2(p[0] * L, p[1] * L)));
  B.add(new THREE.ExtrudeGeometry(g, { depth: .006, bevelEnabled: false }), M4(0, .012, 0, -PI / 2), STEEL); tor(B, L * .4, .02, -L * .1, L * .09, L * .035, w, PI / 2, 0, 0, 12); }
  if (kind === 'plane') { box(B, 0, .035, 0, L, .07, .09, w, .012); tor(B, L * .28, .1, 0, .035, .012, w, 0, 0, 0, 10, PI); bl(B, -L * .3, .09, 0, .028, w);
    box(B, -.02, .1, 0, .02, .12, .06, STEEL, .004, 0, 0, -.5); for (let i = 0; i < 6;
    i++) tor(B, q.R(-.2, .25), .015, q.R(.08, .16), .018, .004, paint(0xe8c890, .8), q.r() * 3, q.r() * 3, 0, 9, 4.6);
    } if (kind === 'wrench') { box(B, 0, .012, 0, L * .8, .016, .03, STEEL, .005); for (const s of [-1, 1]) tor(B, s * L * .44, .012, 0, .028, .012, STEEL, PI / 2, 0, s > 0 ? .8 : 3.9,
    10, 4.6); } });
/* laptop, headphones, camera for modern desks: screen colour */
export const laptop = thing('laptop', { w: .36, screen: 0x8ab8e0, group: 0 }, (B, { w, screen, group }) => { box(B, 0, .009, 0, w, .016, w * .66, STEEL, .005);
  box(B, 0, .018, -w * .06, w * .88, .004, w * .36, paint(0x24262a, .6), .001); box(B, 0, .018, w * .22, w * .3, .003, w * .18, paint(0x9a9ca0, .4), .001);
  B.push(M4(0, .015, -w * .33, -.28)); box(B, 0, w * .33, 0, w, w * .66, .01, STEEL, .004); box(B, 0, w * .33, .006, w * .95, w * .6, .004, glow(screen, .75, group), .001);
  for (let i = 0; i < 6; i++) box(B, -w * .18 + w * .07 * (i % 2), w * (.52 - i * .065), .009, w * (.4 + .2 * hash(i)), w * .022, .002, glow(i ? 0xf6f0e6 : 0xf0a040, .9, group), .0005);
  B.pop(); });
/* frame: a picture for a wall (centre at y = 0, hangs at z = 0): w .5, h .4, kind 'hills' 'sea' 'flower' 'moon' 'abstract' 'portrait' */
export const picture = thing('picture', { w: .5, h: .4, kind: '', colour: 0x5a3018 }, (B, { w, h, kind, colour }, q) => { const K = ['hills', 'sea', 'flower', 'moon', 'abstract',
  'portrait']; kind = kind ? need('picture kind', kind, K) : q.pick(K); box(B, 0, 0, .02, w, h, .04, paint(colour, .35), .012);
  box(B, 0, 0, .034, w - .05, h - .05, .02, paint(0xefe4cc, .8), .004); const W = w - .13, H = h - .13, z = .046, e = .0015, c = (x, y, r, col, sx = 1, sy = 1,
  k = 0) => B.add(kept('disc24', () => new THREE.CircleGeometry(1, 24)), M4(x, y, z + e * (k + 2), 0, 0, 0, r * sx, r * sy, 1), paint(col, .8));
  const bg = (a, b) => { box(B, 0, H * .15, z, W, H * .7, .002, paint(a, .8), .0005); box(B, 0, -H * .35, z, W, H * .3, .0025, paint(b, .8), .0005);
    }, land = (y, a, col, k) => B.sheet(16, 1, (u, v) => [(u - .5) * W, mix(-H / 2, y * H + a * H * (noise(u * 3 + k * 7, k, 1) - .3), v), z + e * (k + 2)], [0, 0, 1], paint(col, .8));
  if (kind === 'hills') { bg(0xe8c89a, 0x9ab07a); c(W * .2, H * .2, H * .13, 0xe88a4a); land(-.05, .5, 0x8a9ab0, 0); land(-.2, .4, 0x5a8068, 1); land(-.35, .3, 0x35603c, 2);
    } if (kind === 'sea') { bg(0xb8d4dc, 0x3a7a96); c(-W * .18, H * .22, H * .1, 0xf6e6b0); land(-.28, .1, 0x2a5f7c, 1);
    B.add(new THREE.CircleGeometry(H * .2, 3), M4(W * .1, -H * .02, z + e * 4, 0, 0, PI / 2 - .25, 1, .7, 1), paint(0xf6efe0));
    box(B, W * .08, -H * .16, z + e * 4, H * .3, H * .05, .002, paint(0x7a3a22), .0005); }
  if (kind === 'flower') { bg(0xd9c7a0, 0xc8b288); for (let i = 0; i < 7; i++) { const a = i * 2.4, x = Math.cos(a) * H * .2 * (i / 7 + .3),
    y = H * .08 + Math.sin(a) * H * .2 * (i / 7 + .3); for (let k = 0; k < 5; k++) c(x + Math.cos(k * 1.26) * H * .045, y + Math.sin(k * 1.26) * H * .045, H * .042, [0xc8433a, 0xe89a4a,
    0xd87a9a][i % 3], 1, 1, i); c(x, y, H * .028, 0xf0c040, 1, 1, i + 1); } B.add(new THREE.CircleGeometry(H * .14, 4), M4(0, -H * .3, z + e * 10, 0, 0, 0, .8, 1.1, 1),
    paint(0x2f6f78)); }
  if (kind === 'moon') { bg(0x1c2c4a, 0x14203a); c(W * .12, H * .14, H * .19, 0xf0e0b0); land(-.22, .4, 0x2c4460, 1); land(-.36, .3, 0x0e1626, 2); for (let i = 0; i < 9;
    i++) c(W * (hash(i) - .5) * .9, H * (hash(i + 9) * .45), H * .01, 0xf0e8d0); } if (kind === 'abstract') { bg(0xe6dcc8, 0xe6dcc8); c(-W * .14, H * .1, H * .22, 0xc8583a);
    c(W * .16, -H * .08, H * .26, 0x2f5f6a, 1, .8, 1); c(W * .02, H * .02, H * .12, 0xe0a83a, 1, 1, 2); box(B, 0, -H * .32, z + .006, W * .7, H * .04, .002, paint(0x2a2624), .0005); }
  if (kind === 'portrait') { bg(0x6a7a6a, 0x5a6a5c); c(0, -H * .32, H * .26, 0x7a3a2a, 1, .8); c(0, H * .06, H * .17, 0xe8c4a0, .9, 1, 1); c(0, H * .17, H * .17, 0x5a3420, 1, .6, 2);
    for (const s of [-1, 1]) c(s * H * .055, H * .05, H * .02, 0x20140f, 1, 1, 3); } });

/* ==================== furniture. on: the places dress() may fill; seats: { at, ry } in the world ==================== */
const woodOf = (L, k = .42) => ({ main: L.name === 'chinese' ? paint(L.coat, .22) : paint(L.wood, k), top: paint(L.name === 'chinese' ? L.coat : L.name === 'modern' ? L.pale : L.wood,
  L.name === 'chinese' ? .2 : .36), dark: paint(L.name === 'chinese' ? L.deep : L.dark, .35), plain: paint(L.wood, k), pale: paint(L.pale, .55),
  trim: L.name === 'modern' ? paint(L.deep, .4) : metal(L.metal) });
/* table: round when r is given, else w x d. h .72, style, cloth (colour of a table cloth, 0 = none), seats: how many stools or chairs round it, seat 'stool' | 'chair' */
export const table = thing('table', { style: 'cottage', r: 0, w: 1.5, d: .8, h: .72, cloth: 0, seats: 0, seat: 'chair', at: [] }, (B, p, q) => {
  const { L, h } = p, W = woodOf(L), round = p.r > 0, r = p.r, modern = L.name === 'modern', leg = modern ? paint(L.deep, .4) : W.main; let { w, d } = p; if (round) w = d = r * 2;
  if (round) { lt(B, 0, h - .085, 0, 1, [[0, 0], [r - .1, 0], [r - .02, .02], [r, .05], [r - .012, .077], [r - .045, .085], [0, .085]], W.top, 56);
    if (L.name === 'chinese') { tor(B, 0, h - .034, 0, r, .012, GOLD, PI / 2, 0, 0, 56); tor(B, 0, h + .001, 0, r - .08, .005, GOLD, PI / 2, 0, 0, 56); }
    if (modern || r < .5) { lt(B, 0, 0, 0, 1, [[0, 0], [r * .62, 0], [r * .62, .02], [r * .2, .06], [.05, .16], [.045, h - .2], [r * .3, h - .085], [0, h - .085]], leg, 26);
      } else { lt(B, 0, h - .2, 0, r * .84, [[.97, 0], [1, .02], [1, .13], [.97, .13]], W.dark, 44, 1); const n = r > 1.2 ? 6 : 4; for (let k = 0; k < n;
      k++) { const a = k / n * TAU + .4, C = Math.cos(a), S = Math.sin(a); tu(B, [[C * r * .74, h - .12, S * r * .74], [C * r * .82, h * .66, S * r * .82], [C * r * .7, h * .32,
      S * r * .7], [C * r * .79, .04, S * r * .79]], .032 + r * .014, W.main, 10, 8); } tor(B, 0, h * .3, 0, r * .7, .024, W.main, PI / 2, 0, 0, 40);
      if (L.name === 'chinese') for (let k = 0; k < 24; k++) bl(B, Math.cos(k / 24 * TAU) * r * .845, h - .14, Math.sin(k / 24 * TAU) * r * .845, .024, GOLD); } }
  else { const n = Math.max(2, Math.round(d / .22)); for (let i = 0; i < n; i++) beam(B, 0, h - .03, ((i + .5) / n - .5) * d, w, .06, d / n - .004, 'x', { ...W.top, c: tint(W.top.c, q,
    .008, .03) }, .012); box(B, 0, h - .12, 0, w - .16, .12, d - .16, W.dark, .012);
    for (const a of [-1, 1]) for (const b of [-1, 1]) { const X = a * (w / 2 - .09), Z = b * (d / 2 - .09);
      if (L.name === 'cottage') lt(B, X, 0, Z, 1, [[0, 0], [.03, 0], [.045, .05], [.028, .1], [.05, h * .3], [.03, h * .5], [.05, h * .62], [.055, h - .07], [0, h - .07]], W.main, 12);
      else box(B, X, h / 2 - .04, Z, .08, h - .08, .08, leg, .014); } if (L.name !== 'modern') for (const b of [-1, 1]) beam(B, 0, .16, b * (d / 2 - .09), w - .2, .05, .04, 'x', W.dark,
      .01); }
  if (p.cloth) { const n = 64, drop = .16, f = (a, k) => { if (round) return [Math.cos(a) * (r + .012 + k * .02), Math.sin(a) * (r + .012 + k * .02)];
    const c = Math.cos(a), s = Math.sin(a), m = 1 / Math.max(Math.abs(c) / (w / 2 + .012), Math.abs(s) / (d / 2 + .012)); return [c * m, s * m]; };
    B.sheet(n, 1, (u, v) => { const [x, z] = f(u * TAU, 0); return [x * v, h + .006, z * v]; }, [0, 1, 0], { ...cloth(p.cloth), uvf: (u, v) => { const [x, z] = f(u * TAU, 0);
      return [x * v, z * v]; } }); for (let e = 0; e < 3; e++) B.sheet(n * 2, 1, (u, v) => { const t = (e + v) / 3, k = t * (1 + Math.sin(u * TAU * 14)), [x, z] = f(u * TAU, k);
      return [x, h + .006 - t * drop, z]; }, [0, 0, 1], { ...cloth(e === 1 ? tint(0xf0e2c8, q, 0, .02) : p.cloth), uvf: (u, v) => [u * 6, v * .1] }); }
  const seats = [], list = p.at.length ? p.at : []; if (!list.length && p.seats) { if (round) for (let i = 0; i < p.seats; i++) list.push((i + .5) / p.seats * TAU);
    else { const side = Math.ceil(p.seats / 2); for (let i = 0; i < p.seats; i++) { const b = i % 2 ? -1 : 1, m = Math.floor(i / 2), k = i % 2 ? p.seats - side : side;
    list.push([((m + .5) / k - .5) * w * .92, b * (d / 2 + .24), b > 0 ? 0 : PI]); } } }
  for (const s of list) { const [x, z, ry] = Array.isArray(s) ? s : [Math.cos(s) * (r + .26), Math.sin(s) * (r + .26), PI / 2 - s]; seats.push([x, .43, z, ry + PI]);
    if (need('table seat', p.seat, ['stool', 'chair']) === 'stool') stool(B, { x, z, style: p.style, seed: x * 3 + z });
    else chair(B, { x, z, ry: ry + PI, style: p.style, seed: x * 3 + z }); }
  return { seats, on: [{ y: h + (p.cloth ? .008 : 0), w: w - .08, d: d - .08, r: round ? r - .05 : 0, clear: .7, places: list.map(s => Array.isArray(s) ? [s[0], s[2]] : s) }] }; });
/* stool: round, r .22, h .42, cushion colour */
export const stool = thing('stool', { style: 'cottage', r: .22, h: .42, cushion: 0 }, (B, { L, r, h, cushion }, q) => { const W = woodOf(L), c = cushion || q.pick([L.cloth, L.cloth2,
  L.cloth3]); cy(B, 0, h - .075, 0, r, r * .96, .05, W.main, 22); tor(B, 0, h - .075, 0, r, .022, W.dark, PI / 2, 0, 0, 22);
  lt(B, 0, h - .05, 0, r * .92, [[.9, 0], [1, .08], [.97, .18], [.8, .26], [0, .28]], { ...paint(c, .8) }, 20);
  if (L.name === 'chinese') tor(B, 0, h - .02, 0, r * .9, .011, GOLD, PI / 2, 0, 0, 22); else bl(B, 0, h + .008, 0, .016, W.dark);
  for (let i = 0; i < 4; i++) { const a = i * PI / 2 + PI / 4, C = Math.cos(a) * r, S = Math.sin(a) * r;
    if (L.name === 'modern') rod(B, [C * .7, h - .08, S * .7], [C * 1.05, 0, S * 1.05], .016, paint(L.deep));
    else tu(B, [[C * .72, h - .1, S * .72], [C * 1.02, h * .5, S * 1.02], [C * .95, 0, S * .95]], .028, W.main, 7, 7);
    } tor(B, 0, h * .32, 0, r * (L.name === 'modern' ? .92 : .98), .015, W.dark, PI / 2, 0, 0, 22); return { seats: [[0, h, 0]] }; });
/* chair: looks along +z; h .43 (seat), cushion colour */
export const chair = thing('chair', { style: 'cottage', h: .43, cushion: 0 }, (B, { L, h, cushion }, q) => { const W = woodOf(L), c = cushion || q.pick([L.cloth, L.cloth2, L.cloth3]),
  w = .42, d = .4, o = W.main; if (L.name === 'modern') { B.sheet(12, 10, (u, v) => { const t = v * 2, a = 2 * u - 1;
  return [a * .21 * (1 - .12 * v), t < 1 ? h + .015 + .03 * a * a - .02 * Math.sin(t * PI) : h + .015 + .03 * a * a + (t - 1) * .4,
  t < 1 ? .2 - .38 * t : -.18 - .09 * (t - 1) + .05 * a * a]; }, [0, 1, .6], paint(c, .5));
  for (const a of [-1, 1]) for (const b of [-1, 1]) rod(B, [a * .12, h, b * .1], [a * .2, 0, b * .19], .013, paint(L.wood)); return { seats: [[0, h, 0]] }; }
  box(B, 0, h - .025, 0, w, .05, d, o, .018); box(B, 0, h + .012, .01, w - .06, .05, d - .06, cloth(c), .024);
    for (const a of [-1, 1]) { rod(B, [a * .17, h, .16], [a * .18, 0, .17], .022, o, 8);
    tu(B, [[a * .17, 0, -.2], [a * .175, h, -.17], [a * .18, h + .28, -.19], [a * .175, h + .5, -.24]], .022, o, 8, 7); bl(B, a * .175, h + .51, -.243, .03, o);
    rod(B, [a * .175, h * .4, -.18], [a * .178, h * .4, .17], .012, W.dark); } rod(B, [-.17, h * .5, .165], [.17, h * .5, .165], .012, W.dark);
  if (L.name === 'chinese') { box(B, 0, h + .27, -.19, .13, .42, .016, o, .008, -.08); box(B, 0, h + .47, -.225, .46, .06, .04, o, .02);
    tor(B, 0, h + .34, -.182, .035, .007, GOLD, 0, 0, 0, 14); } else for (const [y, t] of [[.2, .055], [.33, .055], [.46, .08]]) box(B, 0, h + y, -.185 - .1 * y, .35, t, .022, o, .01,
    -.1); return { seats: [[0, h, 0]] }; });
/* bench: w 1.2, back true; indoors or out (snow 0..1) */
export const bench = thing('bench', { style: 'cottage', w: 1.2, back: true, snow: 0 }, (B, { L, w, back, snow }, q) => { const W = woodOf(L),
  fr = L.name === 'chinese' ? W.main : L.name === 'modern' ? paint(L.deep) : IRON; for (let i = 0; i < 3;
  i++) beam(B, 0, .42, (i - 1) * .13, w, .035, .115, 'x', { ...W.plain, c: tint(L.wood, q, .01, .05) }, .01); if (back) for (let i = 0; i < 2;
  i++) { B.push(M4(0, .62 + i * .16, -.23 - i * .035, -.2)); beam(B, 0, 0, 0, w, .12, .03, 'x', { ...W.plain, c: tint(L.wood, q, .01, .05) }, .01); B.pop(); }
  for (const s of [-1, 1]) { const x = s * (w / 2 - .12); tu(B, [[x, 0, .22], [x, .22, .17], [x, .4, .18]], .02, fr, 6, 6);
    tu(B, [[x, 0, -.26], [x, .3, -.17], [x, .5, -.2], [x, back ? .86 : .42, back ? -.29 : -.17]], .02, fr, 8, 6); rod(B, [x, .39, -.19], [x, .39, .19], .018, fr);
    if (back) tu(B, [[x, .57, -.22], [x, .62, 0], [x, .58, .2], [x, .42, .18]], .017, fr, 10, 6); } if (snow) snowOn(B, 0, .435, .02, w * .97, .36, .09 * snow);
    return { seats: [[-w / 4, .44, 0], [w / 4, .44, 0]], on: snow ? [] : [{ y: .44, w: w - .1, d: .34, clear: back ? .5 : 1 }] }; });
/* counter: cupboards with a worktop, back to the wall: w 1.8, d .56, h .86, doors 0 (= by width), drawers true */
export const counter = thing('counter', { style: 'cottage', w: 1.8, d: .56, h: .86, doors: 0, drawers: true, colour: 0 }, (B, { L, w, d, h, doors, drawers, colour },
  q) => { const n = doors || Math.max(1, Math.round(w / .55)), body = paint(colour || (L.name === 'chinese' ? L.wood : L.coat), L.name === 'modern' ? .55 : .42),
  dark = paint(L.name === 'modern' ? L.cloth3 : L.dark, .4), z = d / 2, hd = L.name === 'modern' ? paint(L.deep) : metal(L.metal);
  box(B, 0, h / 2 + .03, z, w, h - .1, d - .03, body, .012); box(B, 0, .04, z - .02, w - .04, .08, d - .08, dark, .006);
    const top = L.name === 'chinese' ? paint(L.pale, .4) : L.name === 'modern' ? paint(0xd9d4ca, .15) : paint(L.pale, .4);
    box(B, 0, h - .025, z + .012, w + .04, .05, d + .035, top, .012);
  for (let i = 0; i < n; i++) { const ww = (w - .04) / n, x = -w / 2 + .02 + (i + .5) * ww, dr = drawers ? .15 : 0, H = h - .19 - dr, Y = .1 + H / 2, f = d - .008;
    for (const [y, hh] of dr ? [[Y, H], [h - .06 - dr / 2, dr - .02]] : [[Y, H]]) { box(B, x, y, f, ww - .025, hh, .024, body, .008);
    if (L.name !== 'modern' && hh > .2) { box(B, x, y, f + .011, ww - .13, hh - .11, .012, dark, .004); box(B, x, y, f + .015, ww - .16, hh - .14, .014, body, .006);
    } } if (L.name === 'modern') { box(B, x, h - .06 - dr - .02, f + .018, ww * .4, .014, .016, hd, .003); if (dr) box(B, x, h - .075, f + .018, ww * .4, .014, .016, hd, .003);
    } else { bl(B, x + (i % 2 ? -1 : 1) * (ww / 2 - .07), Y + H * .1, f + .036, .02, hd, 1, 1, .8); if (dr) bl(B, x, h - .06 - dr / 2, f + .03, .02, hd, 1, 1, .8); } }
  return { on: [{ y: h, z: z, w: w - .08, d: d - .1, clear: .5, back: true }] }; });
/* stove: a place to cook, back to the wall, with pots, light of fire in `group`. kind '' = by style: 'brick' (two woks over a fire), 'range' (iron, cast), 'hob' (oven and hood) */
export const stove = thing('stove', { style: 'cottage', kind: '', w: 1.9, group: 0 }, (B, { L, kind, w, group }, q) => {
  kind = need('stove kind', kind || { chinese: 'brick', cottage: 'range', modern: 'hob' }[L.name], ['brick', 'range', 'hob']); const { R } = q;
  if (kind === 'brick') { const d = 1.05, h = .84, F = [[-w * .22, .29], [w * .24, .24]], br = stone(0xb2603c), s = new THREE.Shape(); s.moveTo(-w / 2, 0); s.lineTo(w / 2, 0);
    s.lineTo(w / 2, h); s.lineTo(-w / 2, h); s.lineTo(-w / 2, 0); for (const [c, r] of F) { const p = new THREE.Path(); p.moveTo(c - r, .1); p.lineTo(c - r, .34);
    p.absarc(c, .34, r, PI, 0, true); p.lineTo(c + r, .1); p.lineTo(c - r, .1); s.holes.push(p);
    } B.add(new THREE.ExtrudeGeometry(s, { depth: .15, bevelEnabled: false, curveSegments: 12 }), M4(0, 0, d - .15), br);
    const soot = paint(0x120806, .9); box(B, 0, h - .05, d / 2 - .07, w, .1, d - .15, soot, .004); box(B, 0, .05, d / 2 - .07, w, .1, d - .15, soot, .004);
      box(B, 0, h / 2, .1, w, h, .2, soot, .004); for (const x of [-w / 2 + .05, .0, w / 2 - .05]) box(B, x, h / 2, d / 2 - .07, .1, h, d - .15, br, .004);
    for (const [c, r] of F) { for (let i = 0; i <= 10; i++) { const a = i / 10 * PI;
      box(B, c + Math.cos(a) * (r + .06), .34 + Math.sin(a) * (r + .06), d + .008, .13, .075, .06, stone(i % 2 ? 0xc87448 : 0xa04c2c), .01, 0, 0, a);
      } embers(B, c, .1, d - .32, r, group, q); fires(B, c, .34, d - .22, r * 1.9, .5, group);
      const Y = h + .06, W = [[0, -.12], [.4, -.07], [.75, .06], [1, .24], [1.03, .27], [.98, .26], [.72, .1], [.4, -.03], [0, -.07]];
      lt(B, c, Y, d * .46, r * 1.5, W, metal(0x3a3634, .32, .7), 28); for (const k of [-1, 1]) tor(B, c + k * r * 1.53, Y + r * .4, d * .46, .06, .014, IRON, 0, 0,
      k > 0 ? -PI / 2 : PI / 2, 12, PI); }
    box(B, 0, h + .03, d / 2 + .02, w + .1, .07, d + .06, stone(0x8d9896), .02); box(B, 0, h + .2, .09, w, .28, .18, br, .01);
      beam(B, 0, h + .35, .1, w + .04, .035, .22, 'x', paint(L.wood), .01); const [a, b] = F; cy(B, a[0], h + .15, d * .46, a[1] * 1.15, a[1] * 1.1, .02, paint(0xe8c27a, .12), 28);
      for (let k = 0; k < 11; k++) B.add(DUMP, M4(a[0] + Math.cos(k * 2.4) * a[1] * .3 * k ** .45, h + .15, d * .46 + Math.sin(k * 2.4) * a[1] * .3 * k ** .45, R(-.4, .4), k * 2, 0,
      .065), paint(0xfff0d8, .4)); steamer(B, { x: b[0], y: h + .12, z: d * .46, r: b[1] * 1.25, n: 3 });
    steam(B, a[0], h + .3, d * .46, { size: .5, rise: 1.5, group }); return { on: [{ y: h + .367, z: .1, w: w - .1, d: .18, clear: .4, back: true }], fire: [0, .5, d + .5] }; }
  if (kind === 'range') { const d = .62, h = .84, e = paint(0x24403c, .25); box(B, 0, h / 2 + .05, d / 2, w, h - .1, d, e, .03);
    for (const s of [-1, 1]) for (const z of [.08, d - .08]) lt(B, s * (w / 2 - .1), 0, z, 1, [[0, 0], [.03, 0], [.05, .04], [.035, .1], [0, .1]], IRON, 10);
    box(B, 0, h + .01, d / 2 + .01, w + .06, .05, d + .06, IRON, .015); const n = 3; for (let i = 0; i < n; i++) { const x = ((i + .5) / n - .5) * w * .94, ww = w / n - .08;
    box(B, x, h * .5, d + .008, ww, h * .56, .03, i === 1 ? IRON : e, .02); if (i === 1) { box(B, x, h * .5, d + .026, ww * .74, h * .32, .01, glow(0xff6a1c, 1.6, group, .2), .003);
    for (let k = -2; k <= 2; k++) box(B, x + k * ww * .15, h * .5, d + .036, .016, h * .34, .014, IRON, .004); } else { tor(B, x, h * .55, d + .024, ww * .28, .008, BRASS, 0, 0, 0, 24);
    } cy(B, x, h * .84, d + .05, .014, .014, ww * .8, BRASS, 8, 0, 0, PI / 2); }
    box(B, 0, h + .36, .05, w, .66, .06, e, .02); box(B, 0, h + .5, .14, w, .03, .2, IRON, .008); cy(B, w * .3, h + 1.1, .2, .09, .09, 1.6, IRON, 14);
      tor(B, w * .3, h + .55, .2, .1, .018, BRASS); soup(B, { x: -w * .28, y: h + .035, z: d * .56, r: .19 }); kettle(B, { x: w * .03, y: h + .035, z: d * .5 }); const px = w * .3;
      cy(B, px, h + .06, d * .6, .15, .13, .05, IRON, 22); rod(B, [px, h + .07, d * .6 + .14], [px + .06, h + .1, d * .6 + .4], .013, IRON); for (let k = 0; k < 2;
      k++) { bl(B, px + k * .1 - .05, h + .085, d * .6, .05, paint(0xf8f2e4, .4), 1.1, .16, 1); bl(B, px + k * .1 - .05, h + .093, d * .6, .021, paint(0xf0a020, .2), 1, .6, 1);
      } steam(B, -w * .28, h + .3, d * .56, { size: .35, rise: 1.2, group }); return { on: [{ y: h + .515, z: .14, w: w - .3, d: .17, clear: .35, back: true }], fire: [0, .5, d + .4] };
      }
  const d = .58, h = .86; for (const s of [-1, 1]) counter(B, { x: s * (w / 4 + .16), w: w / 2 - .32, style: L, h }); box(B, 0, h / 2, d / 2, .62, h, d, STEEL, .01);
    box(B, 0, h * .46, d + .005, .56, h * .52, .02, paint(0x15171a, .12), .01); box(B, 0, h * .46, d + .017, .4, h * .26, .004, glow(0xffa040, .8, group), .002);
    cy(B, 0, h * .78, d + .04, .012, .012, .48, STEEL, 8, 0, 0, PI / 2); for (let k = 0; k < 5; k++) cy(B, (k - 2) * .1, h * .88, d + .02, .02, .02, .03, paint(0x1c1e20), 12, PI / 2);
    box(B, 0, h + .006, d / 2, .6, .014, .5, paint(0x121316, .08), .004); for (const [x, z] of [[-.15, .16], [.15, .16], [-.15, .4], [.15, .4]]) tor(B, x, h + .014, z, .08, .004,
    x < 0 && z > .3 ? glow(0xff4a1c, 2, group) : paint(0x5a5c60));
  soup(B, { x: -.15, y: h + .015, z: .4, r: .13, material: 'enamel' }); kettle(B, { x: .16, y: h + .015, z: .2 }); box(B, 0, 1.78, .25, .7, .06, .5, STEEL, .01);
    box(B, 0, 1.745, .25, .5, .01, .3, glow(0xfff0d8, 1.6, group), .002); box(B, 0, 2.3, .16, .26, 1, .28, STEEL, .01); box(B, 0, h + .3, .008, w, .56, .016, paint(L.cloth2, .2), .002);
    for (let i = 1; i < w / .16; i++) box(B, -w / 2 + i * .16, h + .3, .017, .006, .56, .003, paint(0xe8e4da), .0005); for (let i = 1; i < 5;
    i++) box(B, 0, h + .03 + i * .11, .017, w, .006, .003, paint(0xe8e4da), .0005); steam(B, -.15, h + .2, .4, { size: .28, rise: .8, group });
  return { on: [-1, 1].map(s => ({ y: h, x: s * (w / 4 + .16), z: d / 2, w: w / 2 - .42, d: d - .1, clear: .5, back: true })) }; });
export const kettle = thing('kettle', { r: .1, material: 'copper' }, (B, { r, material }) => { const o = material === 'copper' ? COPPER : STEEL;
  lt(B, 0, 0, 0, r, [[0, 0], [.95, 0], [1.05, .15], [1.05, .5], [.8, 1.0], [.35, 1.2], [0, 1.22]], o, 22); bl(B, 0, r * 1.3, 0, r * .13, paint(0x1a1412));
  lk(B, [[r * .85, r * .6, 0], [r * 1.4, r * .8, 0], [r * 1.65, r * 1.25, 0]], r * .22, o, u => 1 - .5 * u, 6, 7);
  tor(B, 0, r * 1.0, 0, r * .8, r * .07, paint(0x2a1a14), 0, 0, 0, 16, PI); });
const embers = (B, x, y, z, r, id, q) => { for (let k = 0; k < 4; k++) cy(B, x + (k - 1.5) * r * .4, y + .05 + (k % 2) * .05, z + .05 * k - .05, .035, .045, r * 2, BARK, 7,
  PI / 2 - .06, 0, (k - 1.5) * .12); for (let k = 0; k < 16; k++) bl(B, x + q.R(-.8, .8) * r, y + .02 + q.R(0, .05), z + q.R(-.12, .12), q.R(.02, .045),
  glow(k % 3 ? 0xff5a14 : 0xffa030, 1.5, id, q.r()), 1.3, .8, 1, 0, 0, 0, 5); };
/* fireplace: w 1.5, back to the wall, chimney breast up to `top`; fire in `group`. Returns the shelf and the place for its lamp */
export const fireplace = thing('fireplace', { style: 'cottage', w: 1.6, h: 1.12, top: 3.2, group: 0 }, (B, { L, w, h, top, group }, q) => { const d = .5, modern = L.name === 'modern',
  o = modern ? plaster(L.wallIn) : stone(L.brick), iw = w * .52, ih = h * .62, soot = paint(0x140a08, .9);
  for (const s of [-1, 1]) box(B, s * (iw / 2 + (w - iw) / 4), h / 2, d / 2, (w - iw) / 2, h, d, o, .015); box(B, 0, (h + ih) / 2, d / 2, iw + .01, h - ih, d, o, .008);
  box(B, 0, ih / 2, .06, iw, ih, .1, soot, .004); box(B, 0, .035, d / 2 + .16, w + .16, .07, d + .32, stone(modern ? L.deep : L.stone), .02);
  box(B, 0, (h + top) / 2, d * .36, w * .78, top - h, d * .72, modern ? plaster(L.wallIn) : plaster(L.wallIn), .01);
  if (!modern) for (let i = 0; i <= 8; i++) { const a = (i / 8 - .5) * iw; box(B, a, ih + .07, d + .006, iw / 8.6, .15, .04, stone(i % 2 ? 0xb87050 : 0x8a4a34), .01, 0, 0, -a * .5);
    } beam(B, 0, h + .04, d / 2 + .04, w + .2, .09, d + .14, 'x', paint(modern ? L.wood : L.dark, .4), .02); embers(B, 0, .1, .28, iw * .4, group, q);
    for (const s of [-1, 1]) { rod(B, [s * iw * .36, .06, .4], [s * iw * .36, .34, .42], .014, IRON); bl(B, s * iw * .36, .36, .42, .028, modern ? IRON : BRASS);
    } rod(B, [-iw * .38, .13, .36], [iw * .38, .13, .36], .012, IRON); fires(B, 0, .4, .3, iw * .8, .62, group);
  for (let k = 0; k < 7; k++) cy(B, w / 2 + .16 + (k % 3) * .1, .13 + Math.floor(k / 3) * .1, .28, .05, .055, .42, BARK, 8, PI / 2);
    return { on: [{ y: h + .085, z: d / 2 + .04, w: w + .1, d: d - .02, clear: .6, back: true }], fire: [0, .55, d + .3] }; });
/* shelf: a board on brackets for a wall, w 1.4, d .28; rows 1, gap .42 */
export const shelf = thing('shelf', { style: 'cottage', w: 1.4, d: .28, rows: 1, gap: .42 }, (B, { L, w, d, rows, gap }) => { const on = []; for (let r = 0; r < rows;
  r++) { const y = r * gap; beam(B, 0, y, d / 2, w, .042, d, 'x', paint(L.wood, .42), .01); for (const s of [-1, 1]) { const x = s * (w / 2 - .12);
  if (L.name === 'modern') { rod(B, [x, y - .02, .01], [x, y - .16, .01], .008, IRON); rod(B, [x, y - .16, .01], [x, y - .025, d - .03], .008, IRON);
  } else { box(B, x, y - .1, .025, .045, .18, .05, paint(L.dark), .01); tu(B, [[x, y - .18, .05], [x, y - .11, .09], [x, y - .025, d - .05]], .016, paint(L.dark), 5, 5);
  } } on.push({ y: y + .021, z: d / 2, w: w - .06, d: d - .04, clear: rows > 1 && r < rows - 1 ? gap - .06 : .42, back: true }); } return { on }; });
/* bookcase: tall shelves, w 1.1, h 2, d .32, rows 5 */
export const bookcase = thing('bookcase', { style: 'cottage', w: 1.1, h: 2, d: .32, rows: 5, colour: 0 }, (B, { L, w, h, d, rows,
  colour }) => { const o = paint(colour || (L.name === 'modern' ? L.pale : L.wood), .42), on = []; for (const s of [-1, 1]) box(B, s * (w / 2 - .02), h / 2, d / 2, .04, h, d, o, .008);
  box(B, 0, h / 2, .012, w, h, .02, paint(L.dark, .6), .004); box(B, 0, .05, d / 2, w - .04, .1, d - .02, o, .006); for (let r = 0; r <= rows;
  r++) { const y = .1 + r * (h - .12) / rows; beam(B, 0, y, d / 2, w - .06, .03, d - .01, 'x', o, .006);
  if (r < rows) on.push({ y: y + .015, z: d / 2 + .01, w: w - .12, d: d - .06, clear: (h - .12) / rows - .05, back: true }); }
  if (L.name !== 'modern') { box(B, 0, h + .02, d / 2 + .015, w + .1, .06, d + .07, o, .02); box(B, 0, h + .06, d / 2 + .02, w + .14, .03, d + .1, o, .012);
    } on.push({ y: h + (L.name === 'modern' ? 0 : .075), z: d / 2, w: w - .1, d: d - .04, clear: .5, back: true }); return { on }; });
/* dresser: cupboard below, shelves with standing plates above, w 1.3 */
export const dresser = thing('dresser', { style: 'cottage', w: 1.3, h: 2.05 }, (B, { L, w, h }, q) => { const c = counter(B, { w, d: .46, h: .84, style: L }),
  o = paint(L.name === 'chinese' ? L.wood : L.coat, .42), on = [{ ...c.on[0] }], n = Math.round((w - .1) / .25);
  for (const s of [-1, 1]) box(B, s * (w / 2 - .02), (h + .84) / 2, .13, .04, h - .84, .24, o, .008); box(B, 0, (h + .84) / 2, .01, w, h - .84, .02, paint(L.dark, .6), .004);
  for (let r = 0; r < 3; r++) { const y = 1.2 + r * (h - 1.24) / 2; beam(B, 0, y, .13, w - .04, .03, .24, 'x', o, .006); if (r < 2) for (let k = 0; k < n;
  k++) { plate(B, { x: (k - (n - 1) / 2) * .25, y: y + .015, z: .08, r: .112, stand: true, rim: r % 2 ? 0xb01a18 : 0x23489a });
  if (k % 2 === r % 2) cup(B, { x: (k - (n - 1) / 2) * .25 + .12, y: y + .015, z: .19, ry: 1, drink: 0, r: .036 }); } } box(B, 0, h + .03, .14, w + .08, .06, .3, o, .02);
  for (let k = 0; k < n; k++) { const x = (k - (n - 1) / 2) * .25; tor(B, x, 1.165, .2, .016, .004, BRASS, 0, 0, 0, 8, 4.4);
    cup(B, { x, y: 1.08, z: .2, ry: 1.4, drink: 0, r: .036, colour: q.pick([0, L.cloth, L.cloth2]) }); } on.push({ y: h + .06, z: .14, w: w - .1, d: .24, clear: .4, back: true });
    return { on }; });
/* wardrobe w 1.2; chest (closed or open box with a rounded lid) w .8 */
export const wardrobe = thing('wardrobe', { style: 'cottage', w: 1.2, h: 2, d: .5 }, (B, { L, w, h, d }) => { const o = paint(L.name === 'modern' ? L.pale : L.coat, .4),
  dk = paint(L.name === 'modern' ? L.wood : L.deep, .4); box(B, 0, h / 2 + .04, d / 2, w, h - .06, d, o, .015); box(B, 0, .05, d / 2, w + .03, .1, d + .02, dk, .012);
  if (L.name !== 'modern') { box(B, 0, h + .02, d / 2 + .02, w + .12, .07, d + .1, dk, .025);
  lk(B, [[-w * .4, h + .06, d], [0, h + .2, d], [w * .4, h + .06, d]], .05, o, t => .4 + .6 * Math.sin(t * PI), 14, 7);
  } for (const s of [-1, 1]) { box(B, s * w * .245, h / 2 + .06, d + .006, w * .47, h - .22, .03, o, .012);
  if (L.name !== 'modern') for (const [y, hh] of [[h * .7, h * .42], [h * .26, h * .3]]) { box(B, s * w * .245, y, d + .02, w * .36, hh, .014, dk, .005);
  box(B, s * w * .245, y, d + .026, w * .32, hh - .05, .016, o, .008); tor(B, s * w * .245, y, d + .036, w * .08, .006, metal(L.metal), 0, 0, 0, 20);
  } rod(B, [s * .045, h * .46, d + .045], [s * .045, h * .56, d + .045], .012, metal(L.metal)); } return { on: [{ y: h + .06, z: d / 2, w: w - .2, d: d - .1, clear: .5, back: true }] };
  });
export const chest = thing('chest', { style: 'cottage', w: .85, colour: 0 }, (B, { L, w, colour }) => { const d = w * .56, h = w * .4, o = paint(colour || L.wood, .45),
  m = metal(L.name === 'modern' ? 0x33363a : L.metal, .4, .8); box(B, 0, h / 2, d / 2, w, h, d, o, .015); B.push(M4(0, h, d / 2, 0, 0, PI / 2));
  B.add(new THREE.CylinderGeometry(d / 2, d / 2, w, 18, 1, false, 0, PI), null, o); B.pop();
  for (const s of [-.36, 0, .36]) { box(B, s * w, h / 2, d / 2, .05, h + .01, d + .012, m, .004); B.push(M4(s * w, h, d / 2, 0, PI / 2, 0));
  B.add(new THREE.TorusGeometry(d / 2 + .003, .012, 4, 14, PI), M4(0, 0, 0, 0, 0, 0, 1, 1, 2.2), m); B.pop(); } box(B, 0, h * .92, d + .012, .11, .13, .03, m, .01); return {}; });
/* bed: head to the wall (z = 0), w 1.1, L 1.9, blanket colour */
export const bed = thing('bed', { style: 'cottage', w: 1.15, len: 1.9, blanket: 0 }, (B, p, q) => { const { w, len, L: S } = p, o = paint(S.name === 'chinese' ? S.coat : S.wood, .4),
  c = p.blanket || S.cloth2, pal = [c, S.cloth, S.cloth3, S.trim === 0x23272b ? 0xe9e4da : 0xe8dcc0]; box(B, 0, .24, len / 2, w, .12, len, o, .015);
  for (const [z, h] of [[.04, 1.02], [len - .02, .62]]) { box(B, 0, h * .6, z, w + .04, h * .55, .06, o, .02);
  lk(B, [[-w / 2, h * .88, z], [0, h * 1.02, z], [w / 2, h * .88, z]], .05, o, () => 1, 14, 8); for (const s of [-1, 1]) { cy(B, s * (w / 2), h * .5, z, .04, .045, h, o, 12);
  bl(B, s * (w / 2), h + .03, z, .055, o); } }
  const puff = (x, y, z, W, H, D, oo, s0, n = 20) => { B.push(M4(x, y, z)); for (const f of [1, -1]) B.sheet(n, Math.round(n * D / W) || 6, (u, v) => { const a = 2 * u - 1,
    b = 2 * v - 1, e = Math.pow(Math.max(0, (1 - a ** 6) * (1 - b ** 6)), .45); return [a * W / 2, f * H / 2 * e * (.82 + .3 * noise(u * W * 6 + s0, s0, v * D * 6)), b * D / 2];
    }, [0, f, 0], { ...oo, uvf: (u, v) => [u * W, v * D] }); B.pop(); }; puff(0, .37, len / 2, w - .04, .2, len - .1, cloth(0xefe6d6), 1);
    for (const s of [-1, 1]) { B.push(M4(s * w * .23, .54, .27, .5)); puff(0, 0, 0, w * .43, .2, .32, cloth(s > 0 ? 0xf4ecdc : S.cloth3), 3 + s, 14); B.pop(); }
  B.sheet(26, 30, (u, v) => { const a = 2 * u - 1, z = mix(.62, len - .1, v), over = Math.max(0, Math.abs(a) - .8) / .2;
    return [a * (w / 2 + .045) * (1 - .02 * over), .5 + .05 * noise(u * 7, 2, v * 9) + .035 * Math.sin(v * 40) * 0 - over * over * .3 - .06 * Math.pow(v, 6), z];
    }, [0, 1, 0], { ...cloth(c), uvf: (u, v) => [u * w, v * 1.3] }); for (let i = 0; i < 6; i++) for (let j = 0; j < 6; j++) { const x = (i - 2.5) * w * .145, z = .8 + j * .18;
    box(B, x, .5 + .05 * noise((x / w + .5) * 7, 2, (z - .62) / (len - .72) * 9) + .006, z, w * .115, .012, .135, cloth(pal[(i * 2 + j * 3 + i * j) % 4]), .004);
    } B.push(M4(0, .565, .68, .0)); lk(B, [[-w / 2 - .04, -.03, 0], [0, .01, 0], [w / 2 + .04, -.03, 0]], .06, cloth(0xf4ecdc), () => 1, 12, 8); B.pop();
    return { seats: [[0, .5, 1.1]] }; });
/* sofa w 1.7 and armchair (w .85): back to the wall, colour */
export const sofa = thing('sofa', { style: 'cottage', w: 1.7, colour: 0 }, (B, { L, w, colour }, q) => { const c = cloth(colour || L.cloth2), d = .8, n = Math.max(1,
  Math.round((w - .3) / .62)), iw = w - .32; box(B, 0, .22, d / 2, w - .04, .2, d - .04, c, .05); box(B, 0, .54, .14, w - .08, .56, .24, c, .09);
  for (const s of [-1, 1]) { box(B, s * (w / 2 - .09), .36, d / 2 + .02, .18, .44, d - .02, c, .07); cy(B, s * (w / 2 - .09), .58, d / 2 + .03, .105, .105, d - .02, c, 14, PI / 2);
  disc(B, s * (w / 2 - .09), .58, d + .021, .1, c, 16, 0); for (const z of [.08, d - .08]) cy(B, s * (w / 2 - .1), .06, z, .03, .022, .12, paint(L.dark), 10); }
  for (let i = 0; i < n; i++) { const x = ((i + .5) / n - .5) * iw; box(B, x, .4, d * .58, iw / n - .012, .17, d * .68, c, .06);
    box(B, x, .63, .3, iw / n - .02, .36, .16, c, .07, -.16); } for (const [x, k] of n > 1 ? [[-iw / 2 + .2, L.cloth3], [iw / 2 - .22, L.cloth]] : [[0, L.cloth3]]) { B.push(M4(x, .64,
    .44, -.35, x < 0 ? .3 : -.3, .2)); box(B, 0, 0, 0, .34, .34, .12, cloth(k), .055); B.pop();
    } if (n > 1) { B.sheet(12, 14, (u, v) => { const t = v * 1.35, y = t < .4 ? .845 : .845 - (t - .4);
    return [iw * .28 + (u - .5) * .42, y + .01 * Math.sin(u * 30), t < .4 ? .02 + t * .62 : .3 + .11 * Math.sin((t - .4) * 1.6)];
    }, [0, .5, 1], { ...cloth(L.trim === 0x23272b ? 0xe6d8b8 : L.cloth), uvf: (u, v) => [u * .4, v * .9] }); }
  return { seats: [...Array(n)].map((_, i) => [((i + .5) / n - .5) * iw, .49, .5]) }; });
export const armchair = thing('armchair', { style: 'cottage', colour: 0 }, (B, { L, colour }) => sofa(B, { w: .92, style: L, colour: colour || L.cloth }));
/* desk: w 1.3 with drawers, back to the wall; workbench: heavy, with a vice */
export const desk = thing('desk', { style: 'cottage', w: 1.35 }, (B, { L, w }) => { const W = woodOf(L), h = .74, d = .62, top = L.name === 'chinese' ? paint(L.wood, .3) : W.top;
  box(B, 0, h - .025, d / 2, w, .05, d, top, .014); for (const s of L.name === 'modern' ? [1] : [-1, 1]) { box(B, s * (w / 2 - .19), h / 2 + .02, d / 2, .34, h - .12, d - .06, W.plain,
  .012); for (let k = 0; k < 3; k++) { box(B, s * (w / 2 - .19), .19 + k * .21, d - .022, .3, .185, .02, W.plain, .008); bl(B, s * (w / 2 - .19), .19 + k * .21, d - .002, .017, W.trim);
  } } if (L.name === 'modern') for (const z of [.06, d - .06]) rod(B, [-w / 2 + .06, 0, z], [-w / 2 + .06, h - .05, z], .018, paint(L.deep));
  return { on: [{ y: h, z: d / 2, w: w - .06, d: d - .06, clear: .6, back: true, front: true }] }; });
export const workbench = thing('workbench', { style: 'cottage', w: 1.8 }, (B, { L, w }, q) => { const h = .8, d = .62; for (let i = 0; i < 4;
  i++) beam(B, 0, h - .04, d * (i + .5) / 4, w, .08, d / 4 - .005, 'x', { ...paint(L.pale, .55), c: tint(L.pale, q, .01, .06) }, .012);
  for (const s of [-1, 1]) for (const z of [.08, d - .08]) box(B, s * (w / 2 - .1), h / 2 - .04, z, .1, h - .08, .1, paint(L.wood), .015);
  box(B, 0, .22, d / 2, w - .1, .04, d - .1, paint(L.wood), .008); box(B, w * .3, h - .06, d + .06, .22, .16, .05, paint(L.dark), .012);
  cy(B, w * .3, h - .08, d + .12, .02, .02, .18, STEEL, 10, PI / 2); rod(B, [w * .3 - .12, h - .08, d + .2], [w * .3 + .12, h - .08, d + .2], .01, STEEL);
  return { on: [{ y: h, z: d / 2, w: w - .06, d: d - .06, clear: .6, back: true }, { y: .24, z: d / 2, w: w - .3, d: d - .16, clear: .42 }] }; });
/* rug: round (r) or w x d, colours [ground, border, line] */
export const rug = thing('rug', { r: 0, w: 2.2, d: 1.5, colours: [0x8a2320, 0x1c4a5a, 0xd2a552] }, (B, { r, w, d, colours: [a, b, c] }) => { const y = .012;
  if (r) { [[1, b], [.965, c], [.945, a], [.74, c], [.725, b], [.42, c], [.405, a]].forEach(([k, q], i) => cy(B, 0, y + i * .0018, 0, r * k, r * k, .012, cloth(q), 60));
  const n = Math.round(r * 11); for (let i = 0; i < n; i++) { const t = i / n * TAU, C = Math.cos(t), S = Math.sin(t);
  bl(B, C * r * .845, y + .016, S * r * .845, r * .05, cloth(c), 1.5, .08, .8, 0, -t, 0, 8); bl(B, C * r * .845, y + .019, S * r * .845, r * .025, cloth(b), 1.5, .1, .8, 0, -t, 0, 7);
  bl(B, C * r * .57, y + .018, S * r * .57, r * .045, cloth(i % 2 ? c : 0xe8dcc0), .6, .08, 1.4, 0, -t, 0, 7); }
  for (let i = 0; i < n * 7; i++) { const t = i / n / 7 * TAU; box(B, Math.cos(t) * r * 1.015, .008, Math.sin(t) * r * 1.015, r * .045, .006, .014, cloth(0xb89a68), .001, 0,
    -t + .05 * Math.sin(i * 5)); } return; }
  [[1, 1, b], [.94, .92, c], [.92, .895, a], [.72, .62, c], [.7, .59, b]].forEach(([k, j, q], i) => box(B, 0, y + i * .0018, 0, w * k, .012, d * j, cloth(q), .004));
    for (const s of [-1, 1]) for (let i = 0; i < d * 26; i++) box(B, s * (w / 2 + .025), .008, (i / (d * 26) - .5) * d + .02, .06, .005, .012, cloth(0xb89a68), .001);
    const n = Math.round(w * 4); for (let i = 0; i < n; i++) for (const s of [-1, 1]) bl(B, ((i + .5) / n - .5) * w * .88, y + .014, s * d * .385, .035, cloth(i % 2 ? c : 0xe8dcc0),
    1.3, .1, .8, 0, PI / 4 * (i % 2), 0, 7); for (let i = -1; i <= 1; i++) for (const [k, q] of [[1, c], [.72, a], [.38, 0xe8dcc0]]) box(B, i * w * .2, y + .012 + (1 - k) * .006, 0,
    d * .3 * k, .006, d * .3 * k, cloth(q), .001, 0, PI / 4); });
/* curtain: hangs from y = h to 0 at the sides of an opening w wide; colour, open .3 (part of the width each side covers) */
export const curtain = thing('curtain', { w: 1.3, h: 1.6, colour: 0xb8573a, open: .26, rod: true }, (B, { w, h, colour, open, rod: bar }) => { for (const s of [-1, 1]) B.sheet(34, 9,
  (u, v) => { const pinch = 1 - .42 * Math.exp(-((v - .42) ** 2) * 22), a = (u - .5) * pinch;
  return [s * (w / 2 + .06 - w * open * (.5 - (pinch < 1 ? (1 - pinch) * .45 : 0)) + a * w * open * 1.1 * -1), v * h, .05 + .024 * Math.sin(u * 44) * (1.1 - .5 * v)];
  }, [0, 0, 1], { ...cloth(colour), uvf: (u, v) => [u * w * .5, v * h] }); if (!bar) return; for (const s of [-1, 1]) { bl(B, s * (w / 2 + .22), h + .015, .05, .035, BRASS);
  B.push(M4(s * (w / 2 + .06 - w * open * .24), h * .42, .055)); tor(B, 0, 0, 0, w * open * .32, .016, BRASS, PI / 2 + .25, 0, 0, 14); B.pop();
  } cy(B, 0, h + .015, .05, .014, .014, w + .44, BRASS, 8, 0, 0, PI / 2); });
/* ladder L 2.2 leaning; broom; coats: a row of n coats on pegs; umbrella stand */
export const ladder = thing('ladder', { L: 2.2, colour: 0xa87a44 }, (B, { L, colour }) => { const o = bark(colour); B.push(M4(0, 0, .5, -.24));
  for (const s of [-1, 1]) box(B, s * .2, L / 2, 0, .045, L, .06, o, .01); for (let y = .25; y < L - .1; y += .3) cy(B, 0, y, 0, .018, .018, .4, o, 7, 0, 0, PI / 2); B.pop(); });
export const broom = thing('broom', { lean: .2 }, (B, { lean }, q) => { B.push(M4(0, 0, 0, -lean)); cy(B, 0, .85, 0, .018, .02, 1.05, bark(0xa87a44), 7);
  lt(B, 0, 0, 0, 1, [[0, .02], [.1, 0], [.15, .02], [.06, .3], [.035, .44], [0, .46]], bark(0xc9a052), 12); for (let i = 0; i < 16; i++) { const a = i * 2.4, r = q.R(.12, .18);
  rod(B, [Math.cos(a) * .035, .38, Math.sin(a) * .035], [Math.cos(a) * r, q.R(-.02, .03), Math.sin(a) * r], .006, bark(q.pick([0xb98f46, 0xd9b466, 0x9a7434])), 4);
  } for (const y of [.4, .32]) tor(B, 0, y, 0, .048 + (.4 - y) * .28, .008, paint(0xb8382a)); B.pop(); });
export const coats = thing('coats', { n: 4, colours: [0xc8433a, 0x2f6f68, 0xe0a030, 0x3a5a96, 0x8a3a6a] }, (B, { n, colours }) => { box(B, 0, 1.6, .03, n * .35 + .1, .11, .04,
  paint(0x7a4322, .35), .012); for (let k = 0; k < n; k++) { const x = (k - (n - 1) / 2) * .35, c = cloth(colours[k % colours.length]); bl(B, x, 1.61, .1, .026, BRASS);
  B.push(M4(x, 1.54, .12)); lt(B, 0, -.78, 0, 1, [[0, .02], [.18, 0], [.19, .06], [.155, .3], [.14, .6], [.08, .74], [0, .78]], c, 14);
  for (const s of [-1, 1]) lk(B, [[s * .09, -.14, 0], [s * .17, -.36, .02], [s * .17, -.56, .02]], .055, c, () => 1, 5, 7); for (let j = 0; j < 4;
  j++) bl(B, 0, -.2 - j * .13, .15 + j * .012, .014, BRASS); if (k % 2) tor(B, 0, -.1, .02, .09, .035, { t: T.WOOL, c: colours[(k + 2) % colours.length] }, PI / 2 + .3); B.pop();
  for (const s of [-1, 1]) { bl(B, x + s * .07, .055, .24, .055, paint([0x4a2a1a, 0x24323a, 0x8a5a34][k % 3], .4), .85, .8, 1.6);
  cy(B, x + s * .07, .13, .2, .05, .052, .16, paint([0x4a2a1a, 0x24323a, 0x8a5a34][k % 3], .4), 10); } } });

/* ==================== boxes, baskets, barrels: indoors and out (snow 0..1) ==================== */
const goods = { orange: 'orange', apple: 'apple', lemon: 'lemon', pear: 'pear', peach: 'peach' };
const heap = (B, of, r, y, q, n) => { if (!of || of === 'none') return; if (goods[of]) { const f = Math.min(.075, r * .3); n ??= Math.min(24, Math.round((r / f) ** 2 * 1.1));
  for (let i = 0; i < n; i++) { const a = i * 2.4, d = Math.sqrt((i + .3) / n) * r * .84;
  fruit(B, { x: Math.cos(a) * d, y: y - f * .7 + f * 1.5 * (1 - d / r) + q.R(0, .015), z: Math.sin(a) * d, r: f * q.R(.92, 1.06), kind: of, seed: q.r() * 9 }); } return; }
  if (of === 'bread') { for (let i = 0; i < 7; i++) bread(B, { x: Math.cos(i * 2.4) * r * (i < 5 ? .5 : .1), y: y - .03 + (i > 4 ? .07 : 0),
    z: Math.sin(i * 2.4) * r * (i < 5 ? .5 : .1), ry: i, r: Math.min(.11, r * .4), kind: ['loaf', 'round', 'bun'][i % 3], seed: i }); return; } if (of === 'flowers') { for (let i = 0;
    i < 5; i++) { B.push(M4(Math.cos(i * 1.26) * r * .5, y - .06, Math.sin(i * 1.26) * r * .5)); posy(B, r * .5, [0xe0506a, 0xf0b040, 0xf4ece0, 0x9a6ac0, 0xe8803a][i], q); B.pop();
    } return; } if (of === 'coal') { for (let i = 0; i < 20; i++) B.add(kept('ico', () => new THREE.IcosahedronGeometry(1, 0)), M4(Math.cos(i * 2.4) * r * .8 * Math.sqrt(i / 20),
    y - .03 + .06 * (1 - i / 20), Math.sin(i * 2.4) * r * .8 * Math.sqrt(i / 20), i, i * 2, 0, r * .2), paint(0x1c1a1c, .35)); return; }
  need('fill', of, [...Object.keys(goods), 'bread', 'flowers', 'coal', 'none', ...Object.keys(veg)]);
    const big = of === 'cabbage' ? 1 : of === 'pumpkin' ? 1.1 : of === 'greens' ? 1 : of === 'tomato' ? .9 : 1, sp = { cabbage: .12, pumpkin: .17, greens: .12, carrot: .07,
    tomato: .068, aubergine: .11 }[of], m = Math.max(3, Math.min(16, Math.round((r / sp) ** 2 * .85))); for (let i = 0; i < m;
    i++) { const a = i * 2.4, d = Math.sqrt((i + .3) / m) * r * .72; vegetable(B, { x: Math.cos(a) * d, y: y - (of === 'carrot' ? .16 : of === 'cabbage' ? .1 : .05) + .07 * (1 - d / r),
    z: Math.sin(a) * d, ry: a, s: big * q.R(.9, 1.08), kind: of, seed: q.r() * 9 }); } };
/* basket: r .26, h .28, fill: orange apple lemon pear peach cabbage greens carrot tomato pumpkin aubergine bread flowers coal none */
export const basket = thing('basket', { r: .26, h: .28, fill: 'none', colour: 0xc58f4c, handle: false }, (B, { r, h, fill, colour, handle }, q) => { lt(B, 0, 0, 0, 1, [[0, .02],
  [r * .78, 0], [r * .9, h * .4], [r, h], [r * .93, h], [r * .84, h * .5], [0, h * .5]], bark(colour), 20); const n = Math.max(3, Math.round(h / .055)); for (let k = 0; k <= n;
  k++) tor(B, 0, h * (.05 + .95 * k / n), 0, r * mix(.79, 1.005, Math.pow(k / n, .8)), h * .46 / n, bark(k % 2 ? 0xa06c34 : 0xdaa45c), PI / 2, 0, 0, 20);
  if (handle) tor(B, 0, h * .9, 0, r * .96, r * .055, bark(0xa06c34), 0, 0, 0, 18, PI); heap(B, fill, r * .92, h, q); });
/* crate: w .6, h .34, d .42, fill as basket */
export const crate = thing('crate', { w: .6, h: .34, d: .42, fill: 'none', snow: 0 }, (B, { w, h, d, fill, snow }, q) => { const n = Math.max(2, Math.round(h / .12));
  for (const s of [-1, 1]) for (let i = 0; i < n; i++) { const y = h * (i + .5) / n, t = h / n * .84; beam(B, 0, y, s * d / 2, w, t, .024, 'x', bark(tint(0xa06c3c, q, .01, .06)), .006);
  beam(B, s * w / 2, y, 0, d, t, .024, 'z', bark(tint(0x95622f, q, .01, .06)), .006); } box(B, 0, h * .36, 0, w * .96, h * .7, d * .94, bark(0x3a2417), .004);
  for (const s of [-1, 1]) for (const k of [-1, 1]) box(B, s * w / 2, h / 2, k * d / 2, .05, h * 1.05, .05, bark(0x7a4a28), .008); const r = Math.min(w, d) / 2 * .92;
  if (fill !== 'none') for (const s of w > d * 1.3 ? [-1, 1] : [0]) { B.push(M4(s * (w - d) / 2 * .8, 0, 0)); heap(B, fill, r, h * .86, q); B.pop();
  } else if (snow) snowOn(B, 0, h * .72, 0, w * .92, d * .9, .1); return fill === 'none' && !snow ? { on: [{ y: h * .72, w: w * .8, d: d * .75, clear: .3 }] } : {}; });
/* barrel h .72; snow */
export const barrel = thing('barrel', { h: .72, colour: 0x8a5630, snow: 0 }, (B, { h, colour, snow }) => { const k = h / .72;
  lt(B, 0, 0, 0, k, [[0, 0], [.21, 0], [.235, .03], [.28, .3], [.285, .4], [.24, .69], [.215, .72], [.2, .72], [.2, .66], [0, .66]], bark(colour), 22); for (let i = 0; i < 12;
  i++) { const a = i / 12 * TAU; tu(B, [[Math.cos(a) * .232 * k, .05 * k, Math.sin(a) * .232 * k], [Math.cos(a) * .285 * k, .37 * k, Math.sin(a) * .285 * k], [Math.cos(a) * .238 * k,
  .69 * k, Math.sin(a) * .238 * k]], .004 * k, bark(0x3a2214), 5, 4); } for (const y of [.12, .24, .5, .62]) tor(B, 0, y * k, 0, (.262 + .024 * Math.sin((y - .03) / .66 * PI)) * k,
  .011 * k, metal(0x6a5a48, .4, .6), PI / 2, 0, 0, 22); if (snow) snowCap(B, 0, .665 * k, 0, .215 * k, .13 * snow);
  return { on: snow ? [] : [{ y: .66 * k, r: .19 * k, w: .38 * k, d: .38 * k, clear: .5 }] }; });
/* sack: s h .42; fill colour (flour, grain, beans) */
export const sack = thing('sack', { h: .4, colour: 0xd9c7a0, fill: 0xf6eedc, label: '' }, (B, { h, colour, fill, label }) => { const s = h / 1.4;
  lt(B, 0, 0, 0, s, [[0, 0], [.75, 0], [.98, .14], [1.02, .55], [.88, 1.02], [.74, 1.2], [.86, 1.34], [.94, 1.36], [.95, 1.28], [.72, 1.16], [0, 1.12]], cloth(colour), 18);
  bl(B, 0, 1.14 * s, 0, .72 * s, paint(fill, .9), 1, .32, 1, 0, 0, 0, 14); for (let k = 0; k < 14;
  k++) bl(B, Math.cos(k * 2.4) * .5 * s, 1.33 * s, Math.sin(k * 2.4) * .5 * s, .05 * s, paint(fill, .9), 1, .6, 1, 0, 0, 0, 5);
  if (label) hang(B, 0, .62 * s, 1.03 * s, .55 * s, label, 0x5a2a18); });
/* logs: a stack w 1.1, rows 5; snow */
export const logs = thing('logs', { w: 1.1, rows: 5, L: .5, snow: 0 }, (B, { w, rows, L, snow }, q) => { const r = .075, n = Math.floor(w / (r * 2)), { R, pick } = q; for (let j = 0;
  j < rows; j++) for (let i = 0; i < n - (j % 2); i++) { const e = r * R(.84, 1.02), x = (i - (n - 1 - (j % 2)) / 2) * r * 2, y = r + j * r * 1.72, l = L * R(.9, 1.05);
  B.add(cyl(e, e, l, 9), M4(x, y, 0, PI / 2), bark(pick([0x5b3a24, 0x6c4630, 0x4a2f20])));
  for (const s of [-1, 1]) { disc(B, x, y, s * (l / 2 + .003), .068, paint(pick([0xd9a566, 0xc99150, 0xe2b57a]), .8), 9, 0, s > 0 ? 0 : PI);
  B.add(kept('ring9', () => new THREE.RingGeometry(.03, .037, 9)), M4(x, y, s * (l / 2 + .006), 0, s > 0 ? 0 : PI), paint(0xa8733c, .8));
  } } if (snow) snowOn(B, 0, rows * r * 1.72 + .01, 0, w * .95, L * .95, .13 * snow);
  for (const s of [-1, 1]) cy(B, s * (w / 2 + .03), rows * .065 + .1, 0, .025, .03, rows * .13 + .25, bark(0x7a4a28), 6); });
/* cart: a wooden hand cart with goods, L 1.3 */
export const cart = thing('cart', { fill: 'apple', colour: 0x7a4a28, snow: 0 }, (B, { fill, colour, snow }, q) => { const o = bark(colour), L = 1.25, w = .72, y = .56;
  box(B, 0, y, 0, L, .05, w, o, .01); for (const s of [-1, 1]) { for (let k = 0; k < 2;
  k++) beam(B, 0, y + .09 + k * .12, s * w / 2, L, .1, .025, 'x', bark(tint(colour, q, .01, .06)), .006); beam(B, s * L / 2, y + .13, 0, w, .22, .025, 'z', o, .006);
  const R0 = .4, z = s * (w / 2 + .09); tor(B, -.08, R0, z, R0 - .03, .032, bark(0x5a3520), 0, 0, 0, 28); tor(B, -.08, R0, z, R0 - .002, .012, IRON, 0, 0, 0, 28);
  cy(B, -.08, R0, z, .07, .07, .1, o, 12, PI / 2); for (let k = 0; k < 8; k++) { const a = k / 8 * TAU;
  rod(B, [-.08, R0, z], [-.08 + Math.cos(a) * (R0 - .04), R0 + Math.sin(a) * (R0 - .04), z], .016, bark(0x8a5a34));
  } rod(B, [L / 2 - .1, y - .02, s * w * .4], [L / 2 + .62, y + .14, s * w * .36], .022, o); rod(B, [L / 2 - .12, y, s * w * .4], [L / 2 - .02, 0, s * w * .4], .02, o);
  } rod(B, [L / 2 + .6, y + .135, -w * .36], [L / 2 + .6, y + .135, w * .36], .02, o); cy(B, -.08, .4, 0, .025, .025, w + .2, IRON, 8, PI / 2);
  for (const s of [-1, 1]) { B.push(M4(s * L * .25, 0, 0)); heap(B, fill, w * .43, y + .2, q); B.pop();
    } if (snow) for (const s of [-1, 1]) snowOn(B, 0, y + .26, s * w / 2, L, .06, .04); });
/* stall: a market stand with a striped awning, dressed. w 2, theme as dress(); looks along +z */
export const stall = thing('stall', { w: 2, colour: 0xc4442a, theme: 'market', group: 0, snow: 0, sign: '', light: true }, (B, { w, colour, theme, group, snow, sign: str, light },
  q) => { const d = .8, y = .72; box(B, 0, y, 0, w, .06, d, bark(0x8a5630), .02); B.sheet(30, 4, (u, v) => [(u - .5) * w * .98, y - .02 - v * .6,
  d / 2 - .02 + .025 * Math.sin(u * 60) * v], [0, 0, 1], cloth(colour)); for (const s of [-1, 1]) { B.sheet(8, 5, (u, v) => [s * (w / 2 - .01 + .012 * Math.sin(u * 22) * v),
  y - .02 - v * .62, (u - .5) * d], [s, 0, 0], cloth(colour)); cy(B, s * w / 2, 1.05, d / 2, .032, .036, 2.1, bark(0x5a3520), 9);
  cy(B, s * w / 2, 1.18, -d / 2, .032, .036, 2.36, bark(0x5a3520), 9); }
  awning(B, { w: w + .36, d: d + .5, y0: 2.0, y1: 2.4, colour, snow }); for (let i = 0; i < 9; i++) { const x = ((i + .5) / 9 - .5) * w;
    bl(B, x, 1.93 - .05 * Math.sin(i * PI / 8), d / 2 + .1, .03, glow(0xffc070, 2.6, group)); } rod(B, [-w / 2, 1.96, d / 2 + .1], [w / 2, 1.96, d / 2 + .1], .005, IRON);
    if (str) sign(B, { y: 1.98, z: d / 2 + .3, w: Math.min(w * .7, .3 + str.length * .2), h: .3, text: str }); B.push(M4(0, y + .03, 0));
    const S = { w: w - .1, d: d - .08, clear: .8, m: B.M.clone(), back: false }; B.pop(); dress(B, S, { theme, seed: q.r() * 99 });
    if (light) lampAt(B, 0, 1.5, .75, { color: 0xffb068, i: 1.6, range: 2.6, group }); });
/* awning: a striped roof of cloth, w 2, d 1, from y0 (front) to y1 (back) */
export const awning = thing('awning', { w: 2, d: 1, y0: 2, y1: 2.35, colour: 0xc4442a, colour2: 0xf0dfc0, snow: 0 }, (B, { w, d, y0, y1, colour, colour2, snow },
  q) => { const n = Math.max(3, Math.round(w / .26) | 1); for (let i = 0; i < n; i++) { const o = cloth(i % 2 ? colour2 : colour), X = u => ((i + u) / n - .5) * w;
  B.sheet(3, 6, (u, v) => [X(u), mix(y1, y0, v) + .07 * Math.sin(v * PI) - .03 * Math.sin(u * PI), (v - .5) * d], [0, 1, 0], { ...o, uvf: (u, v) => [u * w / n, v * d] });
  B.sheet(6, 2, (u, v) => [X(u), y0 - v * (.08 + .1 * Math.sin(u * PI)), d / 2 + .01 + .02 * v], [0, 0, 1], { ...o, uvf: (u, v) => [u * w / n, v * .2] }); }
  if (snow) { const s0 = q.r() * 50; B.sheet(Math.round(w * 9), 12, (u, v) => { const e = Math.pow(Math.max(0, 1 - (2 * u - 1) ** 6), .5) * Math.pow(Math.max(0,
    1 - (v / .86) ** 5) * Math.min(1, v * 14), .5), k = noise(u * w * 2.2 + s0, 1, v * d * 2.2);
    return [(u - .5) * w * .97, mix(y1, y0, v) + .07 * Math.sin(v * PI) - .02 + snow * e * (.045 + .085 * k) * smooth(.98, .6, v + (k - .5) * .7), (v - .5) * d]; }, [0, 1, 0], SNOW);
    } });

/* ==================== steam, smoke, fire: they move by themselves ==================== */
const steamMat = new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false,
  vertexShader: `attribute vec4 aP,aQ,aK; uniform float uT; uniform float uPow[16]; varying vec2 q; varying vec4 k; varying float s;
    void main(){ float u=fract(uT*.4/max(.4,aQ.z)+aQ.x+aQ.y*.1); q=position.xy; s=aQ.y*40.; vec3 p=aP.xyz+vec3(sin(u*5.+aQ.y*30.)*.22,1.,cos(u*4.+aQ.y*20.)*.22)*vec3(u*aP.w,aQ.z*u,u*aP.w); float r=aP.w*mix(.28,1.,u); vec4 v=viewMatrix*vec4(p,1.); v.xy+=q*r;
    k=vec4(aK.rgb,aK.a*smoothstep(0.,.18,u)*(1.-u)*(1.-u)*1.6*mix(.35,1.,uPow[int(aQ.w+.5)])*smoothstep(.35,1.6,-v.z)); gl_Position=projectionMatrix*v; }`,
  fragmentShader: NOISE + `varying vec2 q; varying vec4 k; varying float s; uniform float uT; void main(){ float d=1.-dot(q,q); if(d<0.) discard; float n=fb(vec3(q*1.5,s+uT*.25)); gl_FragColor=vec4(k.rgb*.62,k.a*d*smoothstep(.25,.75,n+d*.25)*2.4); }` });
/* steam or smoke rising from a place of the Builder: { size .4 (width at the top), rise 1.2, n 8 puffs, gain .16 (thickness), color, group } */
export function steam(B, x, y, z, o = {}) { const n = o.n ?? 8, p = B.at(x, y, z), k = col(o.color ?? 0xffe6cc), g = new THREE.InstancedBufferGeometry(), P = [], Q = [], C = [];
  g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.instanceCount = n;
  for (let i = 0; i < n; i++) { P.push(p.x, p.y, p.z, o.size ?? .4); Q.push(i / n, hash(i + p.x * 3 + p.z), o.rise ?? 1.2, o.group ?? 0); C.push(k.r, k.g, k.b, o.gain ?? .16);
    } g.setAttribute('aP', new THREE.InstancedBufferAttribute(new Float32Array(P), 4)); g.setAttribute('aQ', new THREE.InstancedBufferAttribute(new Float32Array(Q), 4));
    g.setAttribute('aK', new THREE.InstancedBufferAttribute(new Float32Array(C), 4));
  const m = mesh(g, steamMat, world, false, false); m.frustumCulled = false; m.renderOrder = 5; m.name = 'steam'; m.userData.ghost = 1; return m; }
const fireMat = new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
  vertexShader: `attribute float aG; varying vec2 q; varying float g; void main(){ q=uv; g=aG; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: NOISE + `varying vec2 q; varying float g; uniform float uT; uniform float uPow[16]; void main(){ vec2 p=vec2((q.x-.5)*2.,q.y); float t=uT*1.7; float n=fb(vec3(p.x*2.6,p.y*2.2-t,t*.35)),n2=n3(vec3(p.x*7.,p.y*5.-t*2.4,3.)),w=1.05-p.y*.95,f=clamp((1.-abs(p.x)/max(.05,w))*1.2+n*1.5-.75-p.y*1.05+n2*.22,0.,1.6);
    vec3 c=mix(vec3(.9,.09,.005),vec3(1.5,.55,.08),smoothstep(.1,.7,f)); c=mix(c,vec3(2.1,1.35,.45),smoothstep(.65,1.3,f)); gl_FragColor=vec4(c*smoothstep(0.,.3,f)*1.5*uPow[int(g+.5)],1.); }` });
/* flames in a hearth: centre x, y, z, width, height; a flickering lamp comes with them */
const fires = (B, x, y, z, w, h, group = 0) => { for (let k = 0; k < 2; k++) { const g = plane(w, h);
  g.applyMatrix4(B.M.clone().multiply(M4(k * .03, 0, 0)).multiply(M4(x, y, z - k * .09, 0, 0, 0, k ? -1 : 1, 1, 1)));
  g.setAttribute('aG', new THREE.Float32BufferAttribute([group, group, group, group], 1)); const m = mesh(g, fireMat, world, false, false); m.renderOrder = 3; m.name = 'fire';
  m.userData.ghost = 1; }
  const s = B.M.getMaxScaleOnAxis(), l = lampAt(B, x, y + .05, z + .35, { color: 0xff7a2c, i: 2.6, range: 2.6 * s, group, pri: 1.5 }), i0 = l.i;
    BEFORE.push(t => { l.i = i0 * (.78 + .16 * noise(t * 5.3, x, 1) + .16 * noise(t * 13, z, 5)); }); };

/* ==================== lamps and lanterns (each brings its light; light: 0 switches that off, 1.5 makes it stronger) ==================== */
/* lantern: a paper lantern round its place; r .2, colour, tall 1 (1.3 = long), tassel; hung true has a string of `drop` above */
export const lantern = thing('lantern', { r: .2, colour: 0xff2a16, tall: 1, gain: 1, drop: 0, light: 1, group: 0 }, (B, { r, colour, tall, gain, drop, light,
  group }) => { if (drop) rod(B, [0, r * .7, 0], [0, drop, 0], .006, IRON, 4); B.push(M4(0, 0, 0, 0, 0, 0, r, r * tall, r));
  B.add(kept('lantern', () => lathe([[.42, -.72], [.72, -.55], [.95, -.25], [1, 0], [.95, .25], [.72, .55], [.42, .72]], 18)), null, { t: T.LANTERN, c: colour, id: group,
  w: gain * 1.25 }); for (const k of [-1, 1]) cy(B, 0, k * .78, 0, .44, .44, .16, GOLD, 14); cy(B, 0, 1.0, 0, .03, .03, .4, GOLD, 4);
  for (let k = 0; k < 8; k++) cy(B, Math.cos(k * .785) * .11, -1.3, Math.sin(k * .785) * .11, .02, .035, .85, paint(new THREE.Color(colour).multiplyScalar(.6)), 4); B.pop();
    if (light) lampAt(B, 0, 0, 0, { color: new THREE.Color(colour).lerp(col(0xffa050), .5), i: 1.1 * light, range: 2.2, group }); });
/* pendant: hangs from y = 0; kind 'palace' (six glass panes), 'shade' (enamel), 'paper' (big globe), 'candles' (wheel of candles), 'bulbs' (a row of bulbs on a bar), drop .9 */
export const pendant = thing('pendant', { kind: 'shade', drop: .9, r: .34, colour: 0, light: 1, group: 0 }, (B, { kind, drop, r, colour, light, group }, q) => { need('pendant kind',
  kind, ['palace', 'shade', 'paper', 'candles', 'bulbs']); const y = -drop; if (kind !== 'candles') cy(B, 0, y / 2 + .1, 0, .01, .01, drop - .2, kind === 'palace' ? GOLD : IRON, 5);
  cy(B, 0, -.02, 0, .05, .06, .04, kind === 'palace' ? GOLD : IRON, 14); let out = 0xffc890;
  if (kind === 'shade') { const o = paint(colour || 0x1f6b5e, .2); lt(B, 0, y, 0, r / .36, [[.05, .16], [.09, .12], [.12, .05], [.34, -.1], [.36, -.13]], o, 28);
    lt(B, 0, y, 0, r / .36, [[.355, -.13], [.335, -.105], [.11, .035], [.04, .1]], paint(0xf4ead4, .4), 28); bl(B, 0, y - .07 * r / .36, 0, .07, glow(0xffd9a0, 4.2, group)); }
  if (kind === 'paper') { B.push(M4(0, y, 0, 0, 0, 0, r)); lt(B, 0, 0, 0, 1, [...Array(17)].map((_, i) => { const a = (i / 16 - .5) * PI * .92;
    return [Math.cos(a) * (i % 2 ? 1 : .965), Math.sin(a) * .92]; }), glow(colour || 0xffdcae, 1.0, group), 32); B.pop(); }
  if (kind === 'candles') { const n = 8, R0 = r * 1.5, w = paint(0x4a2c1a, .5); tor(B, 0, y, 0, R0, .035, w, PI / 2, 0, 0, 36); tor(B, 0, y + .035, 0, R0, .012, IRON, PI / 2, 0, 0, 36);
    for (const a of [0, PI / 2]) rod(B, [Math.cos(a) * R0, y, Math.sin(a) * R0], [-Math.cos(a) * R0, y, -Math.sin(a) * R0], .025, w); for (let k = 0; k < 4;
    k++) rod(B, [Math.cos(k * PI / 2) * R0, y, Math.sin(k * PI / 2) * R0], [0, -.03, 0], .007, IRON, 4); for (let k = 0; k < n; k++) { const a = (k + .5) / n * TAU;
    cy(B, Math.cos(a) * R0, y + .05, Math.sin(a) * R0, .055, .035, .03, IRON, 12); candle(B, { x: Math.cos(a) * R0, y: y + .06, z: Math.sin(a) * R0, h: .13, r: .024, stick: false,
    group, seed: k }); } }
  if (kind === 'bulbs') { const w = r * 3.4; for (const s of [-1, 1]) rod(B, [s * w * .3, y, 0], [0, y + .24, 0], .006, IRON, 4);
    box(B, 0, y, 0, w, .04, .05, paint(colour || 0xa87444, .4), .012); for (let i = 0; i < 5; i++) { const x = ((i + .5) / 5 - .5) * w * .94;
    cy(B, x, y - .06, 0, .02, .02, .08, BRASS, 10); bl(B, x, y - .14, 0, .058, glow(0xffce8a, 3.2, group), 1, 1.12, 1); } }
  if (kind === 'palace') { const n = 6, k = r / .42, Y = y - .2, dk = paint(0x40200f, .4), cs = [...Array(n)].map((_, i) => [Math.sin(-i / n * TAU) * .42, Math.cos(i / n * TAU) * .42]);
    B.push(M4(0, Y, 0, 0, 0, 0, k)); for (let i = 0; i < n; i++) { const a = cs[i], b = cs[(i + 1) % n], ry = Math.atan2(-(b[1] - a[1]), b[0] - a[0]), w = Math.hypot(b[0] - a[0],
    b[1] - a[1]); box(B, a[0], .02, a[1], .035, .62, .035, dk, .008); B.push(M4((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2, 0, ry, 0));
    B.add(plane(w - .02, .5), null, glow(0xffb868, .85, group)); for (const [h, t] of [[.27, .05], [-.27, .05], [.2, .018], [-.2, .018]]) box(B, 0, h, 0, w, t, t > .02 ? .045 : .03, dk,
    .004); for (const s of [-1, 1]) box(B, s * w * .28, 0, 0, .018, .5, .03, dk, .004); B.add(new THREE.RingGeometry(.06, .085, 18), M4(0, 0, .014), paint(0xc02a22, .6));
    disc(B, 0, 0, .013, .03, paint(0xc02a22, .6), 10, 0); B.pop();
      lk(B, [[a[0], .33, a[1]], [a[0] * 1.35, .36, a[1] * 1.35], [a[0] * 1.6, .48, a[1] * 1.6]], .028, GOLD, HORN, 7, 7);
        cy(B, a[0] * 1.58, .3, a[1] * 1.58, .005, .005, .36, paint(0xb8241c), 4); bl(B, a[0] * 1.58, .13, a[1] * 1.58, .03, GOLD); for (let j = 0; j < 4;
        j++) cy(B, a[0] * 1.58 + Math.cos(j * 1.6) * .012, -.02, a[1] * 1.58 + Math.sin(j * 1.6) * .012, .004, .006, .26, paint(0xb8241c), 4);
        } B.add(lathe([[.0, .34], [.47, .3], [.5, .31], [.3, .4], [.09, .5], [.05, .6], [0, .62]], 6), null, paint(0xa5141a, .22));
        B.add(lathe([[0, -.36], [.06, -.36], [.4, -.29], [.42, -.27]], 6), null, paint(0xa5141a, .22)); for (let j = 0; j < 10;
        j++) cy(B, Math.cos(j) * .025, -.56, Math.sin(j) * .025, .005, .008, .36, paint(0xb8241c), 4); B.pop(); }
  if (light) lampAt(B, 0, y - r * 1.1 - (kind === 'palace' ? .3 : 0), 0, { color: out, i: 2.4 * light, range: 4, group }); });
/* wallLamp: a sconce, back to the wall; tableLamp: h .42 */
export const wallLamp = thing('wallLamp', { style: 'cottage', light: 1, group: 0 }, (B, { L, light, group }, q) => { if (L.name === 'modern') { box(B, 0, 0, .05, .1, .3, .08,
  paint(L.deep, .4), .012); for (const s of [-1, 1]) box(B, 0, s * .155, .05, .08, .012, .06, glow(0xffd8a0, 3, group), .002);
  } else { bl(B, 0, 0, .015, .06, metal(L.metal), .8, 1.3, .3); tu(B, [[0, -.03, .02], [0, -.09, .1], [0, -.05, .17]], .012, metal(L.metal), 8, 6);
  lt(B, 0, -.05, .17, .05, [[0, 0], [.5, 0], [1.1, .5], [1.2, .6], [0, .55]], metal(L.metal), 14);
  if (L.name === 'chinese') lt(B, 0, 0, .17, 1, [[.05, -.02], [.075, .06], [.075, .16], [.05, .22]], glow(0xffb060, 1.4, group), 14);
  else { lt(B, 0, -.01, .17, 1, [[.035, 0], [.06, .05], [.05, .12], [.028, .22]], glow(0xffc070, 1.0, group), 14); bl(B, 0, .05, .17, .03, glow(0xffd890, 4, group), .8, 1.5, .8);
  } } if (light) lampAt(B, 0, .12, .42, { color: L.lampLight, i: 1.5 * light, range: 2.6, group }); });
export const tableLamp = thing('tableLamp', { h: .42, colour: 0xffb868, base: 0x2f6f78, light: .7, group: 0 }, (B, { h, colour, base, light, group }) => { lt(B, 0, 0, 0, h, [[0, 0],
  [.2, 0], [.21, .03], [.1, .07], [.17, .22], [.15, .36], [.04, .46], [.03, .56], [0, .56]], paint(base, .18), 20);
  lt(B, 0, h * .54, 0, h, [[.34, 0], [.2, .44]], glow(colour, 1.0, group), 26); for (const [r, y] of [[.34, .54], [.2, .98]]) tor(B, 0, h * y, 0, h * r, .005, BRASS, PI / 2, 0, 0, 26);
  if (light) lampAt(B, 0, h * .8, h * .45, { color: 0xffb870, i: 1.4 * light, range: 1.8, group }); });
/* streetLamp: h 2.9; chinese: lantern on a bent post, cottage: iron lamp with glass, modern: globe on a pole. snow */
export const streetLamp = thing('streetLamp', { style: 'cottage', h: 2.9, snow: 0, light: 1, group: 0 }, (B, { L, h, snow, light, group }) => { box(B, 0, .08, 0, .28, .2, .28,
  stone(0xa09c98), .03);
  if (L.name === 'chinese') { const o = paint(L.deep, .35); cy(B, 0, h / 2, 0, .045, .06, h, o, 9); tu(B, [[0, h - .1, 0], [0, h + .1, .1], [0, h + .06, .38]], .025, o, 9, 6);
    bl(B, 0, h + .04, 0, .07, GOLD); lantern(B, { y: h - .36, z: .38, r: .21, light: 0, group }); rod(B, [0, h - .14, .38], [0, h + .06, .38], .006, IRON);
    if (light) lampAt(B, 0, h - .55, .5, { color: 0xff8c4c, i: 1.9 * light, range: 3.4, group }); }
  else if (L.name === 'modern') { cy(B, 0, h / 2, 0, .03, .04, h, paint(L.deep, .35), 12); bl(B, 0, h + .13, 0, .17, glow(0xffe2b8, 1.5, group));
    lt(B, 0, h - .04, 0, .1, [[.3, 0], [.6, .1], [.9, .5], [.95, .6], [0, .6]], paint(L.deep, .35), 16);
    if (light) lampAt(B, 0, h - .1, .25, { color: 0xffd8a8, i: 2 * light, range: 3.6, group }); }
  else { lt(B, 0, .16, 0, 1, [[0, 0], [.11, 0], [.12, .05], [.07, .12], [.055, .45], [.075, .5], [.045, .56], [.036, h - .75], [.06, h - .7], [.03, h - .62], [0, h - .62]], IRON, 14);
    for (const s of [-1, 1]) { rod(B, [0, h - .5, 0], [s * .2, h - .5, 0], .012, IRON); bl(B, s * .2, h - .5, 0, .022, IRON); } B.push(M4(0, h - .4, 0, 0, PI / 4, 0));
    B.add(cyl(.17, .1, .36, 4), M4(0, .16, 0), glow(0xffb85c, .95, group)); bl(B, 0, .14, 0, .05, glow(0xffe0a0, 4, group), .8, 1.5, .8); for (let i = 0; i < 4;
    i++) { const a = i * PI / 2, C = Math.sin(a), S = Math.cos(a); rod(B, [C * .104, -.03, S * .104], [C * .176, .35, S * .176], .011, IRON);
    } B.add(cyl(.03, .22, .15, 4), M4(0, .42, 0), IRON); B.add(cyl(.12, .1, .03, 4), M4(0, -.03, 0), IRON); bl(B, 0, .53, 0, .03, IRON, 1, 1.4, 1);
    if (snow) B.add(cyl(.02, .2, .13, 4), M4(0, .455, 0), SNOW); B.pop(); if (light) lampAt(B, 0, h - .3, .35, { color: 0xffb468, i: 2 * light, range: 3.6, group });
    } if (snow && L.name !== 'cottage') snowCap(B, 0, h + (L.name === 'modern' ? .27 : .09), 0, .1, .06); });
/* strings: a rope from [x, y, z] to [x, y, z] that sways; kind 'bulbs' | 'lanterns' | 'flags'; sag .5, n (0 = by length), colours. A mesh of its own, not in your Builder. */
export function strings(from, to, o = {}) { const D = { kind: 'bulbs', sag: .5, n: 0, colours: null, r: .17, gain: 1, light: 1, group: 0, sway: 1, seed: 1 };
  for (const k in o) need('strings option', k, D); const p = { ...D, ...o }, a = V3(...from), b = V3(...to), L = a.distanceTo(b), d = b.clone().sub(a);
  need('strings kind', p.kind, ['bulbs', 'lanterns', 'flags']);
  const n = p.n || Math.max(3, Math.round(L / { bulbs: .34, lanterns: .85, flags: .26 }[p.kind])), P = sag([0, 0, 0], d.toArray(), p.sag, n + 1), B = new Builder(), mark = DRAWN.length,
    C = p.colours ?? { bulbs: [0xffc070], lanterns: [0xff2a16, 0xffa030], flags: [0xc8433a, 0xe0a030, 0x2a7a70, 0xe8dcc0] }[p.kind], ry = Math.atan2(-d.z, d.x);
    tu(B, P, .008, paint(0x2a1a14), n * 2 + 2, 4);
  for (let i = 1; i <= n; i++) { const { x, y, z } = P[i], c = C[i % C.length]; if (p.kind === 'bulbs') { cy(B, x, y - .03, z, .014, .014, .05, IRON, 6);
    bl(B, x, y - .085, z, .04, glow(c, 3 * p.gain, p.group, C.length > 1 ? hash(i) : -1), 1, 1.15, 1, 0, 0, 0, 8);
    } else if (p.kind === 'lanterns') lantern(B, { x, y: y - p.r * 1.3, z, r: p.r * (i % 2 ? 1 : .82), colour: c, gain: 1.05 * p.gain, light: 0, group: p.group });
    else B.add(kept('flag', () => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-.1, 0, 0, 0, -.22, 0, .1, 0, 0], 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1], 3)); return g; }), M4(x, y, z, .2 * Math.sin(i * 7), ry, 0, 1.2), cloth(c)); }
  DRAWN.length = mark; const m = B.mesh({ cast: p.kind === 'lanterns' }); m.position.copy(a); m.name = 'strings'; const ax = d.clone().normalize(), ph = hash(p.seed + from[0]) * 6;
    if (p.sway) BEFORE.push(t => m.quaternion.setFromAxisAngle(ax, p.sway * (.05 * Math.sin(t * 1.15 + ph) + .02 * Math.sin(t * 2.3 + ph * 2))));
    if (p.light && p.kind !== 'flags') for (const k of L > 7 ? [.28, .72] : [.5]) lamp(mix(from[0], to[0], k), mix(from[1], to[1], k) - p.sag - .5, mix(from[2], to[2], k),
    { color: p.kind === 'bulbs' ? 0xffb468 : 0xff8c4c, i: 1.5 * p.light, range: 3.2, group: p.group }); return m; }
/* sign: a board with words on both sides; hangs from y = 0 (hang true: with an iron arm to the wall behind, it looks along x) */
export const sign = thing('sign', { text: 'TEA', w: .9, h: .4, colour: 0x5a2a18, ink: 0xf0cc78, arm: false, vertical: false }, (B, p) => { const { w, h } = p;
  if (p.arm) { rod(B, [0, .1, -w / 2 - .22], [0, .1, w / 2 + .05], .016, IRON); tu(B, [[0, -.28, -w / 2 - .2], [0, -.05, -w / 2 - .08], [0, .1, -.05]], .01, IRON, 8, 5);
  bl(B, 0, .1, w / 2 + .07, .03, IRON); } B.push(M4(0, -h / 2, 0, 0, p.arm ? PI / 2 : 0, 0));
  if (p.arm) for (const s of [-1, 1]) rod(B, [s * w * .36, h / 2, 0], [s * w * .36, h / 2 + .1, 0], .006, IRON, 4);
  box(B, 0, 0, 0, w, h, .05, paint(new THREE.Color(p.colour).multiplyScalar(.5), .4), .02);
  const n = [...p.text].length, wide = /[⺀-鿿぀-ヿ가-힯]/.test(p.text) ? 1.05 : .62, size = p.vertical ? Math.min(w * .82, (h - .08) / n) : Math.min(h * .74, (w - .12) / (n * wide));
  for (const s of [0, PI]) { B.push(M4(0, 0, 0, 0, s, 0)); box(B, 0, 0, .02, w - .06, h - .06, .02, paint(p.colour, .4), .006);
    for (const k of [-1, 1]) { box(B, 0, k * (h / 2 - .045), .032, w - .09, .008, .004, paint(p.ink, .4), .001);
    box(B, k * (w / 2 - .045), 0, .032, .008, h - .09, .004, paint(p.ink, .4), .001); } hang(B, 0, 0, .034, size, p.text, p.ink, p.vertical); B.pop(); } B.pop(); });

/* ==================== plants, rocks, outdoor things ==================== */
const LEAF2 = (() => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, -1, -.55, .22, -.1, 0, 0, 1, 0, 0, -1, 0, 0, 1, .55, .22,
  -.1], 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute([-.3, 1, 0, -.3, 1, 0, -.3, 1, 0, .3, 1, 0, .3, 1, 0, .3, 1, 0], 3)); return g;
  })(), NX = V3(), NQ = new THREE.Quaternion(), NM = new THREE.Matrix4(), NS = V3(), NE = new THREE.Quaternion();
/* a cloud of leaves round a centre; lit side lighter */
const crown = (B, x, y, z, r, c, q, k = 1, flat = .85) => { const c0 = new THREE.Color(c), n = Math.round(230 * k);
  bl(B, x, y, z, r * .86, paint(c0.clone().multiplyScalar(.45), .9), 1, flat, 1, 0, 0, 0, 12); for (let i = 0; i < n;
  i++) { const u = (i + .5) / n, p = Math.acos(1 - 1.9 * u), a = i * 2.39996 + q.R(-.2, .2), R0 = r * q.R(.84, 1.08);
  NX.set(Math.sin(p) * Math.cos(a), Math.cos(p), Math.sin(p) * Math.sin(a)); NQ.setFromUnitVectors(_up, NS.copy(NX).add(V3(0, .35, 0)).normalize()).multiply(NE.setFromAxisAngle(_up,
  q.R(0, TAU))); const s = r * q.R(.16, .24); NM.compose(V3(x + NX.x * R0, y + NX.y * R0 * flat, z + NX.z * R0), NQ, NS.set(s, s, s));
  B.add(LEAF2, NM, { t: T.PETAL, c: c0.clone().offsetHSL(q.R(-.02, .02), q.R(-.06, .04), (.08 * NX.y + q.R(-.045, .045))), z: .7 }); } };
/* tree: kind 'round' | 'pine' | 'bare' | 'blossom'; h 3.2; colour; snow 0..1; detail 1 (.5 for trees far away); lean [x, z] */
export const tree = thing('tree', { kind: 'round', h: 3.2, colour: 0, snow: 0, detail: 1, lean: [0, 0] }, (B, { kind, h, colour, snow, detail, lean }, q) => { need('tree kind', kind,
  ['round', 'pine', 'bare', 'blossom']); const { R, pick } = q;
  if (kind === 'pine') { const c = new THREE.Color(colour || 0x24503c), n = 7; cy(B, 0, h * .14, 0, h * .022, h * .034, h * .3, bark(0x4a3424), 9); for (let k = 0; k < n;
    k++) { const t = k / (n - 1), r = h * mix(.27, .055, Math.pow(t, .9)), y = h * mix(.2, .86, t), H = h * mix(.23, .15, t), m = Math.round(mix(15, 8, t)), s0 = R(0, 9),
    nu = Math.round(m * 4 * mix(.6, 1, detail)), f = (u, v, up) => { const a = u * TAU + s0, w = Math.cos(a * m), rr = r * v * (1 + .17 * w * v * v + .1 * (noise(Math.cos(a) * 2 + s0,
    k, Math.sin(a) * 2) - .5)); return [Math.cos(a) * rr, y + H * Math.pow(1 - v, .8) - H * .2 * v * v * (1 - .55 * w) + up, Math.sin(a) * rr];
    }, o = paint(c.clone().offsetHSL(R(-.01, .01), 0, R(-.02, .03)), .9);
      B.sheet(nu, 4, (u, v) => f(u, v, 0), [0, 1, 0], { ...o, t: T.GRASS }); B.sheet(nu, 1, (u, v) => { const p = f(u, 1 - v * .9, 0); return [p[0], p[1] - .02 * h * v, p[2]];
        }, [0, -1, 0], paint(c.clone().multiplyScalar(.35), .95)); if (snow) B.sheet(nu, 5, (u, v) => { const e = noise(u * 14 + s0, k, v * 2), V = Math.min(v * (.62 + .5 * e),
        .97) * mix(.75, 1, snow), g = Math.pow(Math.max(0, 1 - v ** 4), .5); return f(u, V, h * .016 * g * (.7 + e) - .004); }, [0, 1, 0], SNOW);
        } lk(B, [[0, h * .95, 0], [0, h * 1.0, 0], [0, h * 1.06, 0]], h * .012, paint(c, .9)); return; }
  B.push(M4(0, -.05, 0, 0, 0, 0, h / 1.75)); const flowers = kind === 'blossom', tips = [], tk = kind === 'round' ? 0x5a4030 : 0x3a241c, levels = kind === 'round' ? 1 : 3;
    const grow = (p, d, L, w, n) => { const pts = [p.clone()], e = d.clone(); let o = p.clone(); for (let i = 0; i < 4;
    i++) { e.add(V3(R(-.42, .42), R(-.12, .26), R(-.42, .42)).multiplyScalar(n === levels ? .5 : 1)).normalize(); o = o.clone().addScaledVector(e, L / 4);
    if (o.y < .78 && n < levels) { o.y = .78; e.y = Math.abs(e.y); } pts.push(o); if (n < 3) tips.push([o.clone(), e.clone(), n]); }
    lk(B, pts, w, bark(tk), t => 1 - .42 * t, n > 1 ? 9 : 6, n > 1 ? 9 : 5); if (snow && n > 0) lk(B, pts.map(p => V3(p.x, p.y + w * .62, p.z)), w * .74, SNOW, t => Math.min(1,
      t * 9) * (1 - .5 * t) * (e.y > .85 ? .4 : 1), 8, 5); if (n > 0) for (let k = 0; k < (n === levels ? 5 : 3);
      k++) grow(k ? pts[2 + (k % 3)].clone() : o, e.clone().multiplyScalar(.55).add(V3(R(-1, 1), R(-.05, .6), R(-1, 1))).normalize(), L * R(.6, .74), w * .56, n - 1); };
  grow(V3(), V3(lean[0], 1, lean[1]).normalize(), kind === 'round' ? .72 : .8, kind === 'round' ? .07 : .085, levels);
  if (kind === 'round') { const c = colour || 0x4f8a34, K = [[0, 1.32, 0, .42]]; for (let i = 0; i < 7;
    i++) { const a = i * TAU / 7 + R(-.2, .2), y = 1.02 + .26 * (i % 3) / 2 + R(-.05, .05); K.push([Math.cos(a) * .4, y, Math.sin(a) * .4, R(.27, .35)]);
    } for (const [x, y, z, r] of K) { crown(B, x + lean[0] * .8, y, z + lean[1] * .8, r, tint(c, q, .012, .03), q, detail * (r > .4 ? 1.3 : 1));
    if (snow) snowCap(B, x + lean[0] * .8, y + r * .62, z + lean[1] * .8, r * .62, r * .34 * snow); } }
  if (flowers) { const c = colour || 0xff8fa6, per = 4.6 * detail; for (const [t, , n] of tips) { const m = (n ? per * .55 : per); for (let k = 0; k < m;
    k++) blossom(B, t.x + R(-.1, .1), t.y + R(-.06, .09), t.z + R(-.1, .1), R(.026, .038), c, q, R(-1.2, 1.2), R(-1.2, 1.2), 0xffd860); } } B.pop(); });
/* bush: r .4, colour, flowers (colour), snow; hedge: w 1.6, h .6 */
export const bush = thing('bush', { r: .4, colour: 0x4a7f34, flowers: 0, snow: 0 }, (B, { r, colour, flowers, snow }, q) => { const K = [[0, .62, 0, .62], [.5, .42, .15, .46], [-.48,
  .45, -.1, .48], [.08, .4, .5, .42], [-.1, .38, -.48, .42]]; for (const [x, y, z, k] of K) { crown(B, x * r, y * r, z * r, k * r, tint(colour, q, .01, .03), q, .55);
  if (snow) snowCap(B, x * r, (y + k * .5) * r, z * r, k * r * .8, k * r * .5 * snow); } if (flowers) for (let i = 0; i < 22;
  i++) { const [x, y, z, k] = K[i % 5], a = i * 2.4, u = q.R(.1, .9); blossom(B, (x + Math.cos(a) * k * 1.05 * Math.sqrt(1 - u * u)) * r, (y + u * k * .95) * r,
  (z + Math.sin(a) * k * 1.05 * Math.sqrt(1 - u * u)) * r, r * .1, flowers, q, Math.sin(a) * .8, -Math.cos(a) * .8); } });
export const hedge = thing('hedge', { w: 1.6, h: .6, d: .36, colour: 0x3f7030, snow: 0 }, (B, { w, h, d, colour, snow }, q) => { const n = Math.max(2, Math.round(w / d / .75));
  for (let i = 0; i < n; i++) for (const y of h > .5 ? [.3, .68] : [.5]) crown(B, ((i + .5) / n - .5) * w, y * h, 0, d * .62, tint(colour, q, .008, .02), q, .45, h > .5 ? .8 : h / d);
  if (snow) snowOn(B, 0, h * .96, 0, w, d * .9, .12 * snow); });
/* rock: r .4, snow, moss */
export const rock = thing('rock', { r: .4, colour: 0x8d8f98, snow: 0, moss: 0 }, (B, { r, colour, snow, moss }, q) => { const s = q.R(0, 50), g = new THREE.IcosahedronGeometry(1, 3),
  P = g.attributes.position, v = V3(), top = g.clone(), f = (v, e) => { const n = noise(v.x * 1.3 + s, v.y * 1.3, v.z * 1.3 + s), m = noise(v.x * 3.4 + s, v.y * 3.4, v.z * 3.4);
  return .72 + .5 * n + .13 * m + e; }; for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).normalize(); const k = f(v, 0);
  P.setXYZ(i, v.x * k * r * 1.15, Math.max(-.1 * r, v.y * k * r * .8 + r * .25), v.z * k * r * .9); } g.computeVertexNormals(); B.add(g, null, plaster(colour));
  if (snow || moss) { const Q = top.attributes.position, keep = []; for (let i = 0; i < Q.count; i++) { v.fromBufferAttribute(Q, i).normalize();
    const e = smooth(.25, .75, v.y + .3 * (noise(v.x * 3 + s, 4, v.z * 3) - .5)), k = f(v, -.03 + (snow ? .13 : .06) * e); keep.push(v.y > -.1);
    Q.setXYZ(i, v.x * k * r * 1.15, Math.max(-.1 * r, v.y * k * r * .8 + r * .25), v.z * k * r * .9); } top.computeVertexNormals();
    B.add(top, null, snow ? SNOW : { t: T.GRASS, c: 0x5a7a34 }); } });
/* grass: a patch of blades r .5; colour; flowers 0..1 */
export const grass = thing('grass', { r: .5, n: 40, h: .14, colour: 0x5a8a34, flowers: 0 }, (B, { r, n, h, colour, flowers }, q) => { for (let i = 0; i < n;
  i++) { const a = i * 2.4, d = r * Math.sqrt((i + .5) / n), x = Math.cos(a) * d, z = Math.sin(a) * d, l = h * q.R(.6, 1.25), b = q.R(0, TAU), w = l * .09, k = l * q.R(.2, .6),
  C = Math.cos(b), S = Math.sin(b); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([x - S * w, 0, z + C * w, x + S * w, 0, z - C * w,
  x + C * k * .4 + S * w * .7, l * .6, z + S * k * .4 - C * w * .7, x + C * k * .4 - S * w * .7, l * .6, z + S * k * .4 + C * w * .7, x + C * k, l, z + S * k], 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute([C * .4, .9, S * .4, C * .4, .9, S * .4, C * .3, .95, S * .3, C * .3, .95, S * .3, 0, 1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3, 3, 2, 4]); B.add(g, null, { t: T.PLAIN, c: tint(colour, q, .02, .07), z: .8 });
  if (q.r() < flowers * .3) blossom(B, x + C * k, l * 1.05, z + S * k, .026, q.pick([0xf4f0e0, 0xf0c040, 0xd86a9a, 0x8a6ac0]), q, .2, .2); } });
/* planter: a long box of plants w 1; of 'flowers' | 'hedge' */
export const planter = thing('planter', { style: 'cottage', w: 1, h: .34, d: .32, of: 'flowers', flowers: [0xe0506a, 0xf0b040, 0xf4ece0, 0xb06ac0], snow: 0 }, (B, { L, w, h, d, of,
  flowers, snow }, q) => { const o = L.name === 'modern' ? plaster(0x8a8c8e) : L.name === 'chinese' ? stone(L.stone) : bark(0x8a5a34); box(B, 0, h / 2, 0, w, h, d, o, .015);
  box(B, 0, h - .01, 0, w - .05, .03, d - .05, bark(0x33221a), .004); if (of === 'hedge') hedge(B, { y: h - .06, w: w - .06, h: .36, d: d - .04, snow });
  else { const n = Math.round(w * 11); for (let i = 0; i < n * 2; i++) leaf(B, q.R(-.47, .47) * w, h + q.R(.01, .13), q.R(-.4, .4) * d, q.R(.06, .1), paint(q.pick([0x2f7a2c, 0x3f8f30,
  0x5a9a40]), .5), q.R(-.7, .7), q.R(0, 6), q.R(-.7, .7)); if (snow) snowOn(B, 0, h + .05, 0, w, d, .12 * snow); else for (let i = 0; i < n;
  i++) blossom(B, ((i + .5) / n - .5) * w * .94, h + q.R(.1, .19), q.R(-.4, .4) * d, q.R(.035, .05), q.pick(flowers), q, q.R(-.5, .5), q.R(-.5, .5)); } });
/* well with a roof; snow */
export const well = thing('well', { style: 'cottage', snow: 0 }, (B, { L, snow }) => { lt(B, 0, 0, 0, 1, [[0, .2], [.5, .2], [.5, .76], [.7, .76], [.7, .66], [.64, .62], [.66, .3],
  [.62, 0]].reverse(), stone(0x9c9a9a), 24); disc(B, 0, .4, 0, .5, paint(0x223a50, .05));
  if (snow) B.add(new THREE.TorusGeometry(.6, .075, 8, 34, PI * 1.5), M4(0, .775, 0, PI / 2, 0, 2.6, 1, 1, .8), SNOW);
  for (const s of [-1, 1]) { cy(B, s * .72, 1, 0, .05, .055, 2, bark(0x5a3520), 9); for (const z of [-1, 1]) rod(B, [s * .72, 1.4, 0], [s * .72, 1.85, z * .4], .03, bark(0x7a4a28));
  } cy(B, 0, 1.32, 0, .07, .07, 1.5, bark(0x7a4a28), 10, 0, 0, PI / 2); for (let k = 0; k < 6; k++) tor(B, -.1 + k * .035, 1.32, 0, .08, .014, STRAW, 0, PI / 2, 0, 12);
  rod(B, [.02, 1.26, .07], [.02, .98, .07], .012, STRAW); lt(B, .02, .74, .07, 1, [[0, 0], [.12, 0], [.15, .22], [.135, .22], [.11, .04], [0, .04]], bark(0x8a5630), 14);
  tor(B, .02, .96, .07, .14, .008, IRON, 0, 0, 0, 14, PI); gable(B, { y: 1.86, w: 1.75, d: 1.15, h: .5, over: .14, L, snow, k: .55 }); });
/* fence from x = -w/2 to w/2: kind 'picket' 'rail' 'iron' 'wall' (plaster with a small tiled roof); h, snow */
export const fence = thing('fence', { style: 'cottage', kind: 'picket', w: 2, h: 0, colour: 0, snow: 0 }, (B, { L, kind, w, h, colour, snow }, q) => { need('fence kind', kind,
  ['picket', 'rail', 'iron', 'wall']);
  if (kind === 'wall') { h = h || 2.1; const s0 = q.R(0, 99), nu = Math.max(4, Math.round(w * 5)); box(B, 0, h / 2 - .1, 0, w, h + .2, .26, plaster(colour || L.wallOut), .01);
    box(B, 0, .12, 0, w + .02, .5, .36, stone(L.stone), .02); box(B, 0, h, 0, w, .08, .42, paint(0x55504a), .015);
    for (const s of [-1, 1]) { B.sheet(nu, 3, (u, v) => [(u - .5) * w, h + .34 - .27 * Math.pow(v, .8), s * v * .38], [0, 1, s * .4], { t: T.TILE, c: L.roof, z: .5, uvf: (u,
    v) => [(u - .5) * w * .42, v * .2, s0] }); B.sheet(nu, 1, (u, v) => [(u - .5) * w, h + .07 - .05 * v, s * .385], [0, 0, s], { c: 0x2c3138 });
    } box(B, 0, h + .36, 0, w + .05, .1, .12, { c: L.roof, z: .5 }, .03);
    if (snow) B.sheet(Math.round(w * 8), 14, (u, v) => { const k = v * 2 - 1, a = Math.abs(k), n = noise(u * w * 1.6 + s0, 3, v * 2 + s0), m = noise(u * w * 5 + s0, 7, v * 5),
      e = Math.pow(Math.max(0, 1 - Math.pow(a / (.72 + .28 * n), 4)), .5); return [(u - .5) * w, h + .34 - .27 * Math.pow(a,
      .8) - .03 + e * (.1 + .1 * n + .03 * m) * snow + (a < .15 ? .06 : 0), k * .37]; }, [0, 1, 0], SNOW); return; }
  h = h || .8; const o = kind === 'iron' ? IRON : kind === 'picket' ? paint(colour || 0xe6dcc6, .6) : bark(colour || 0x8a6238), n = Math.max(1,
    Math.round(w / (kind === 'iron' ? 1.4 : 1.25))); for (let i = 0; i <= n; i++) { const x = (i / n - .5) * w; box(B, x, h * .55, 0, .085, h * 1.1, .085, o, .014);
    if (kind === 'iron') bl(B, x, h * 1.14, 0, .05, o); else if (snow) snowCap(B, x, h * 1.1, 0, .06, .05);
    } for (const y of kind === 'rail' ? [.35, .62, .88] : [.28, .74]) kind === 'iron' ? cy(B, 0, h * y, 0, .013, .013, w, o, 6, 0, 0, PI / 2) : beam(B, 0, h * y, 0, w, .06, .035, 'x',
    o, .008); if (kind === 'rail') { if (snow) snowOn(B, 0, h * .88 + .03, 0, w, .06, .05); return; }
  const m = Math.round(w / (kind === 'iron' ? .13 : .135)); for (let i = 0; i < m; i++) { const x = ((i + .5) / m - .5) * w;
    if (kind === 'iron') { cy(B, x, h * .52, 0, .008, .008, h * .92, o, 5); lk(B, [[x, h * .97, 0], [x, h * 1.02, 0], [x, h * 1.1, 0]], .018, o, FLAME, 3, 5);
    } else { box(B, x, h * .5, .028, .075, h * .84, .022, { ...o, c: tint(o.c, q, .004, .03) }, .004);
    B.add(kept('tip', () => cyl(.0, .053, .06, 4)), M4(x, h * .92 + .03, .028, 0, PI / 4, 0, 1, 1, .3), o); } } if (snow && kind === 'picket') snowOn(B, 0, h * .77, 0, w, .06, .05); });
/* postBox, bin, bollard-less bicycle: things of streets */
export const postBox = thing('postBox', { colour: 0xb8281c, h: 1.1, snow: 0 }, (B, { colour, h, snow }) => { const o = paint(colour, .28), r = h * .19;
  lt(B, 0, 0, 0, 1, [[0, 0], [r * 1.12, 0], [r * 1.12, .1], [r, .13], [r, h * .8], [r * 1.18, h * .82], [r * 1.18, h * .87], [r * .9, h * .95], [r * .3, h], [0, h]], o, 24);
  box(B, 0, h * .7, r * .96, r * 1.1, .035, .04, paint(0x140c0a), .006); box(B, 0, h * .5, r * .97, r * .8, h * .14, .02, paint(0xf0e6d0), .004);
  if (snow) snowCap(B, 0, h * .9, 0, r * 1.1, .12); });
export const bicycle = thing('bicycle', { colour: 0x2f6f78 }, (B, { colour }) => { const o = paint(colour, .25), r = .31, X = [-.48, .5];
  for (const x of X) { tor(B, x, r, 0, r - .015, .018, paint(0x1c1a1a, .7), 0, 0, 0, 30); tor(B, x, r, 0, r - .035, .009, STEEL, 0, 0, 0, 30); for (let k = 0; k < 10;
  k++) { const a = k / 10 * TAU; rod(B, [x, r, 0], [x + Math.cos(a) * (r - .04), r + Math.sin(a) * (r - .04), 0], .003, STEEL, 3);
  } } const S = [-.16, .78, 0], P = [-.06, .28, 0], H = [.36, .8, 0]; for (const [a, b, w] of [[P, S, .017], [P, [.4, .62, 0], .019], [[-.14, .68, 0], [.37, .74, 0], .017], [[-.48, r,
  0], P, .013], [[-.48, r, 0], [-.14, .66, 0], .013], [H, [.5, r, 0], .015]]) rod(B, a, b, w, o); rod(B, [.36, .8, 0], [.33, .93, 0], .014, STEEL);
  tu(B, [[.24, .93, .24], [.36, .95, .12], [.36, .95, -.12], [.24, .93, -.24]], .013, STEEL, 12, 6);
  for (const s of [-1, 1]) cy(B, .22, .925, s * .25, .02, .02, .1, paint(0x5a3018), 8, 0, 0, PI / 2 - .3); bl(B, -.18, .82, 0, .1, paint(0x5a3018, .4), 1.4, .4, .75);
  tor(B, -.06, .28, .03, .07, .009, STEEL, 0, 0, 0, 18); basket(B, { x: .52, y: .68, r: .15, h: .18, fill: 'flowers' }); });
/* board: a standing sign of two leaves with words; cafe: a small table with chairs and cups for outdoors */
export const board = thing('board', { text: 'OPEN', colour: 0x26302c, frame: 0x9a6a3a }, (B, { text: str, colour, frame }) => { for (const s of [1, -1]) { B.push(M4(0, 0, s * .17,
  s * -.2, s > 0 ? 0 : PI, 0)); if (s < 0) { B.pop(); B.push(M4(0, 0, -.17, 0, PI, 0)); B.push(M4(0, 0, 0, -.2)); } box(B, 0, .42, 0, .5, .8, .025, bark(frame), .008);
  box(B, 0, .45, .008, .42, .64, .02, paint(colour, .8), .004); const w = str.split(/\s+/).slice(0, 4);
  w.forEach((l, i) => hang(B, 0, .45 + ((w.length - 1) / 2 - i) * .15, .021, Math.min(.16, .4 / Math.max(2, [...l].length) / .62), l, i % 2 ? 0xe8b04a : 0xf0e8d8)); if (s < 0) B.pop();
  B.pop(); } });

/* ==================== dress(): nothing stays empty ==================== */
/* name: [radius it needs, height, how to draw it at (x, y, z) turned by ry]. at(...) puts a thing down with its options. */
const at = (f, o = {}) => (B, x, y, z, ry, q) => f(B, { x, y, z, ry, seed: q.r() * 99, ...(typeof o === 'function' ? o(q) : o) });
const COL = { glaze: q => q.pick(GLAZE), rim: q => q.pick([0x23489a, 0xb01a18, 0x2f6f68, 0]) };
const ITEMS = {
  jar: [.1, .24, at(jar, q => ({ h: q.R(.15, .23), lid: q.pick(['cloth', 'cork', 'none']), lidColour: q.pick([0xb8382a, 0x3a5a86, 0xe8dcc0, 0x4a7a4a]) }))], bigJar: [.15, .38, at(jar,
    q => ({ h: q.R(.28, .36), lid: q.pick(['cloth', 'cork']) }))], bottle: [.05, .33, at(bottle, q => ({ h: q.R(.22, .31) }))], bottles: [.09, .33, (B, x, y, z, ry,
    q) => { for (const [a, b] of [[-.045, .02], [.045, .03], [0, -.045]]) bottle(B, { x: x + a, y, z: z + b, h: q.R(.2, .31), seed: q.r() * 99 }); }],
  bowls: [.11, .26, at(bowl, q => ({ r: .105, stack: 2 + q.n(4), colour: q.r() < .3 ? COL.glaze(q) : 0 }))], bowl: [.11, .1, at(bowl, q => ({ r: .1, fill: q.pick([0xe8c27a, 0xf4ecd8,
    0xc8502a, 0x8ab04a]), colour: q.r() < .4 ? COL.glaze(q) : 0 }))], plates: [.15, .12, at(plate, q => ({ r: .14, stack: 3 + q.n(4), rim: COL.rim(q) }))], platter: [.13, .3, at(plate,
    q => ({ r: .13, stand: true, rim: q.pick([0x23489a, 0xb01a18, 0x2f6f68]) }))],
  cup: [.055, .08, at(cup, q => ({ colour: q.r() < .5 ? COL.glaze(q) : 0 }))], cups: [.1, .08, (B, x, y, z, ry, q) => { const c = q.r() < .5 ? COL.glaze(q) : 0; for (let i = 0; i < 3;
    i++) cup(B, { x: x + Math.cos(i * 2.1) * .055, y, z: z + Math.sin(i * 2.1) * .055, ry: q.R(0, 6), colour: c, drink: 0 });
    }], saucer: [.08, .09, (B, x, y, z, ry, q) => { plate(B, { x, y, z, r: .075, rim: COL.rim(q) }); cup(B, { x, y: y + .008, z, ry });
    }], glass: [.045, .12, at(glass)], teapot: [.17, .2, at(teapot, q => ({ colour: q.pick([0x8a3a22, 0x2f6f78, 0xd8d2c4, 0x3a5a86]) }))], jug: [.12, .32, at(jug, q => ({ h: q.R(.2,
    .3) }))], kettle: [.16, .24, at(kettle)],
  vase: [.14, .5, at(vase, q => ({ h: q.R(.22, .3), kind: q.pick(['branch', 'bunch']), flowers: q.pick([0xe0506a, 0xf0b040, 0xf4ece0, 0xb06ac0, 0xe8803a]),
    colour: q.r() < .5 ? COL.glaze(q) : 0 }))], bigVase: [.2, .8, at(vase, q => ({ h: q.R(.36, .44), flowers: q.pick([0xe0304a, 0xff8fa6, 0xf0c040]) }))], fruitBowl: [.21, .3,
    at(fruitBowl, q => ({ r: .19, colour: COL.glaze(q) }))], pile: [.19, .28, (B, x, y, z, ry, q) => { const k = q.pick(['orange', 'apple', 'lemon', 'peach']);
    plate(B, { x, y, z, r: .19, colour: COL.glaze(q), rim: 0 }); pile(B, { x, y: y + .02, z, ry, kind: k, r: .052, rows: 3 });
    }], fruit: [.05, .1, at(fruit, q => ({ kind: q.pick(['apple', 'orange', 'pear', 'lemon', 'plum']) }))],
  loaf: [.14, .18, at(bread, { kind: 'loaf' })], round: [.13, .13, at(bread, { kind: 'round', r: .115 })], long: [.2, .08, at(bread, { kind: 'long', r: .075 })], bun: [.09, .1,
    at(bread, { kind: 'bun', r: .1 })], croissant: [.12, .1, at(bread, { kind: 'croissant', r: .08 })], ring: [.1, .08, at(bread, { kind: 'ring', r: .1 })], buns: [.15, .2, (B, x, y, z,
    ry, q) => { plate(B, { x, y, z, r: .15 }); for (let i = 0; i < 6; i++) { const a = i * 1.26, d = i < 5 ? .08 : 0;
    bread(B, { x: x + Math.cos(a) * d, y: y + (i < 5 ? .015 : .06), z: z + Math.sin(a) * d, kind: 'bun', r: .068, seed: i }); } }],
  cake: [.2, .3, at(cake, q => ({ r: .14, layers: 1 + q.n(2), icing: q.pick([0xf6e8dc, 0x5a2a1a, 0xf4b8c0, 0xd8e4c0]) }))], pie: [.17, .09, at(pie, q => ({ fill: q.pick([0x8a1c2c,
    0xd88a24, 0x5a2450]) }))], cheese: [.2, .14, at(cheese)], cookies: [.2, .09, at(tray, { r: .2, of: 'cookies' })], tray: [.32, .1, at(tray, q => ({ r: .31, of: q.pick(['dumplings',
    'buns', 'cookies', 'berries']) }))], board: [.22, .14, (B, x, y, z, ry, q) => { B.push(M4(x, y, z, 0, ry, 0)); box(B, 0, .014, 0, .38, .028, .25, paint(0xd8b078, .6), .008);
    for (let i = 0; i < 5; i++) vegetable(B, { x: -.12 + i * .035, y: .028, z: q.R(-.05, .05), s: .55, kind: 'tomato', seed: i }); for (let i = 0; i < 12;
    i++) bl(B, q.R(.02, .15), .035, q.R(-.08, .08), .013, paint(i % 2 ? 0x57a02e : 0xf0e6c0), 1.4, .6, 1); box(B, .1, .034, .09, .2, .006, .035, STEEL, .002, 0, .3);
    cy(B, -.03, .036, .13, .012, .014, .1, paint(0x3a2014), 8, 0, .3, PI / 2); B.pop(); }],
  roast: [.29, .28, at(roast, { r: .27 })], fish: [.29, .22, at(fish, { L: .44 })], dumplings: [.21, .14, at(dumplings)], noodles: [.17, .2, at(noodles)], soup: [.26, .4, at(soup,
    q => ({ r: .2, colour: q.pick([0xc8602a, 0xd8a040, 0x9a3a1c]) }))], salad: [.18, .2, (B, x, y, z, ry, q) => { bowl(B, { x, y, z, r: .17, colour: 0xb8743a }); for (let i = 0; i < 26;
    i++) bl(B, x + Math.cos(i * 2.4) * .12 * Math.sqrt(i / 26), y + .11 + .05 * (1 - i / 26), z + Math.sin(i * 2.4) * .12 * Math.sqrt(i / 26), .04, paint([0x5fae34, 0x3d8a2c, 0x8fc25a,
    0xd83a2a][i % 4], .45), 1.2, .35, .9, q.R(-.6, .6), q.R(0, 6)); }],
  steamer: [.2, .4, at(steamer, q => ({ r: .175, n: 1 + q.n(3), open: q.r() < .3 }))], cabbage: [.15, .34, at(vegetable, { kind: 'cabbage' })], greens: [.17, .3, at(vegetable,
    { kind: 'greens' })], pumpkin: [.19, .28, at(vegetable, { kind: 'pumpkin', s: .85 })], tomatoes: [.12, .12, (B, x, y, z, ry, q) => { for (let i = 0; i < 4;
    i++) vegetable(B, { x: x + Math.cos(i * 2.1) * (i < 3 ? .06 : 0), y: y + (i < 3 ? 0 : .08), z: z + Math.sin(i * 2.1) * (i < 3 ? .06 : 0), kind: 'tomato', s: .85, seed: q.r() * 9 });
    }], aubergine: [.13, .12, at(vegetable, { kind: 'aubergine' })],
  spoons: [.09, .38, at(potOf, { of: 'spoons' })], brushes: [.08, .3, at(potOf, { of: 'brushes', h: .24 })], toolPot: [.09, .34, at(potOf, { of: 'tools' })], candle: [.07, .34,
    at(candle, q => ({ h: q.R(.1, .2) }))], books: [.2, .27, at(books, q => ({ w: .36, h: q.R(.2, .25) }))], bookRow: [.3, .31, at(books, q => ({ w: .58, h: q.R(.23, .3) }))],
    bookStack: [.16, .22, at(books, q => ({ stack: true, h: q.R(.1, .22) }))], openBook: [.23, .06, at(openBook, q => ({ cover: q.pick(COVERS) }))], papers: [.17, .02, (B, x, y, z, ry,
    q) => { for (let i = 0; i < 5; i++) { B.push(M4(x + q.R(-.03, .03), y + .002 + i * .003, z + q.R(-.03, .03), 0, ry + q.R(-.5, .5)));
    box(B, 0, 0, 0, .19, .002, .26, paint(q.pick([0xf0e8d4, 0xe8dcc0, 0xf6f0e2]), .9), .0005); if (i === 4) for (let k = 0; k < 7;
    k++) box(B, -.015 * (k % 3), .002, -.09 + k * .028, .13 - .02 * (k % 3), .001, .005, paint(0x4a4440), .0003); B.pop(); } }],
  globe: [.16, .38, at(globe)], clock: [.14, .32, at(clock, { h: .28 })], hourglass: [.07, .22, (B, x, y, z) => { for (const h of [.008, .2]) cy(B, x, y + h, z, .055, .055, .016,
    paint(0x6b3a1e), 16); lt(B, x, y + .015, z, .001, [[42, 0], [44, 40], [6, 88], [44, 136], [42, 176]], { c: 0x9ab0b4, z: .05, w: .5 }, 14);
    lt(B, x, y + .016, z, .001, [[0, 0], [43, 0], [36, 30], [0, 52]], paint(0xe0b468, .9), 12); for (let i = 0; i < 3;
    i++) cy(B, x + Math.cos(i * 2.1) * .048, y + .104, z + Math.sin(i * 2.1) * .048, .005, .005, .18, BRASS, 6);
    }], radio: [.21, .27, at(radio)], yarn: [.21, .3, at(yarn, { r: .18 })], lampT: [.15, .44, at(tableLamp, q => ({ h: .4, base: COL.glaze(q), light: .7 }))], laptop: [.24, .28,
    at(laptop)],
  photo: [.12, .28, (B, x, y, z, ry, q) => { B.push(M4(x, y + .125, z, 0, ry * .3, 0)); B.push(M4(0, 0, 0, -.16));
    picture(B, { w: .2, h: .25, kind: q.pick(['portrait', 'flower', 'hills']), colour: q.pick([0x5a3018, 0xb98a3c, 0x2a2624]) }); B.pop(); B.pop();
    }], herb: [.12, .32, at(pot, q => ({ kind: q.pick(['herb', 'cactus', 'snake', 'flowers']), h: q.R(.24, .32), flowers: q.pick([0xe0506a, 0xf0b040, 0xf4ece0]) }))], fern: [.2, .46,
    at(pot, { kind: 'fern', h: .38 })], flowerPot: [.17, .42, at(pot, q => ({ kind: 'flowers', h: .4, flowers: q.pick([0xe0506a, 0xf0b040, 0xf4ece0, 0xb06ac0]) }))],
  parcels: [.2, .42, at(parcels, q => ({ n: 1 + q.n(3), w: q.R(.22, .3) }))], box: [.18, .22, (B, x, y, z, ry, q) => { const h = q.R(.13, .2), w = q.R(.22, .3), c = q.pick([0x7a4a28,
    0x2f5f66, 0x8a3a2a, 0xb8935a]); box(B, x, y + h / 2, z, w, h, w * .7, paint(c, .6), .012, 0, 0, 0);
    box(B, x, y + h - .02, z, w + .012, .045, w * .7 + .012, paint(new THREE.Color(c).multiplyScalar(.8), .6), .008);
    box(B, x, y + h * .45, z + w * .352, w * .4, h * .3, .004, paint(0xeee2c6, .8), .001);
    }], basketS: [.17, .26, at(basket, q => ({ r: .15, h: .15, fill: q.pick(['apple', 'orange', 'lemon', 'bread', 'tomato', 'peach']) }))],
  can: [.08, .16, (B, x, y, z, ry, q) => { const c = q.pick([0xc8433a, 0x2f6f78, 0xe0a030, 0x4a7a4a, 0xe8dcc8]); cy(B, x, y + .07, z, .065, .065, .14, STEEL, 16);
    cy(B, x, y + .066, z, .0665, .0665, .09, paint(c, .4), 16); cy(B, x, y + .142, z, .058, .058, .004, paint(c, .1), 14);
    tor(B, x, y + .12, z + .03, .066, .003, IRON, .7, 0, 0, 14, PI); }], hammer: [.19, .07, at(tool, { kind: 'hammer', L: .32 })], saw: [.24, .07, at(tool, { kind: 'saw', L: .46 })],
    plane: [.18, .16, at(tool, { kind: 'plane', L: .28 })], wrench: [.12, .04, at(tool, { kind: 'wrench', L: .22 })], gear: [.1, .07, (B, x, y, z, ry, q) => { const r = q.R(.05, .085);
    cy(B, x, y + .02, z, r, r, .035, q.pick([BRASS, STEEL, IRON]), 18); for (let i = 0; i < 9;
    i++) box(B, x + Math.cos(i * .698) * r, y + .02, z + Math.sin(i * .698) * r, r * .3, .034, r * .32, STEEL, .004, 0, -i * .698, 0);
    cy(B, x, y + .04, z, r * .35, r * .35, .02, IRON, 12); }],
  crateF: [.27, .32, at(crate, q => ({ w: .44, h: .17, d: .36, fill: q.pick(['apple', 'orange', 'lemon', 'peach', 'pear', 'tomato', 'cabbage', 'carrot', 'aubergine']) }))],
    basketF: [.21, .32, at(basket, q => ({ r: .19, h: .19, fill: q.pick(['apple', 'orange', 'bread', 'greens', 'carrot', 'tomato', 'flowers']) }))], sackS: [.17, .3, at(sack,
    q => ({ h: .28, fill: q.pick([0xf6eedc, 0xc8903a, 0x7a3a1c, 0xd8b04a, 0x8a9a4a]) }))] };
const TIMES = o => Object.entries(o).flatMap(([k, n]) => Array(n).fill(k));
/* What belongs together: name: how often. Add your own: THEMES.potions = { bottle: 4, candle: 1, ... } with names out of ITEM_NAMES (things for tables: 'loaf', 'cup' ..., not the names of the functions). */
export const THEMES = {
  feast: { roast: 1, fish: 1, dumplings: 2, noodles: 1, soup: 1, pile: 1, salad: 2, buns: 1, cake: 1, bowl: 3, saucer: 1, bottle: 2, candle: 2, jug: 1, fruit: 2, teapot: 1 },
    tea: { teapot: 2, saucer: 4, cake: 2, cookies: 2, jug: 1, vase: 2, candle: 1, fruitBowl: 1, bookStack: 1, buns: 1, fruit: 2, pie: 1 },
  kitchen: { tray: 1, board: 2, bowls: 2, plates: 2, jar: 3, bottle: 2, spoons: 2, loaf: 1, round: 1, cabbage: 1, tomatoes: 2, pumpkin: 1, cheese: 1, jug: 1, fruitBowl: 1, bowl: 2,
    steamer: 1, candle: 1, aubergine: 1, herb: 1 }, pantry: { jar: 7, bigJar: 3, bottles: 3, bottle: 1, bowls: 4, plates: 2, platter: 3, steamer: 2, basketS: 2, cups: 2, jug: 1, box: 1,
    sackS: 1, herb: 1 },
  study: { bookStack: 3, openBook: 2, papers: 3, globe: 1, brushes: 2, candle: 2, saucer: 1, lampT: 1, hourglass: 1, clock: 1, jar: 1, books: 1, fruit: 1, photo: 1 },
    library: { bookRow: 9, books: 5, bookStack: 2, jar: 1, globe: 1, vase: 1, box: 1, photo: 1, hourglass: 1, herb: 1 }, office: { laptop: 1, bookStack: 2, papers: 2, cup: 1, herb: 2,
    brushes: 1, lampT: 1, photo: 1 },
  living: { vase: 2, photo: 3, books: 2, bookStack: 2, clock: 1, radio: 1, candle: 2, fern: 1, herb: 2, yarn: 1, box: 1, globe: 1, bigVase: 1, fruitBowl: 1 }, workshop: { can: 4,
    hammer: 2, saw: 1, plane: 2, wrench: 2, gear: 4, toolPot: 2, jar: 3, box: 2, brushes: 1, bottle: 1, papers: 1, bookStack: 1 },
  market: { crateF: 6, basketF: 3, pumpkin: 1, sackS: 1, cabbage: 1, greens: 1, pile: 1 }, bakery: { loaf: 3, round: 3, long: 3, bun: 1, buns: 2, croissant: 3, ring: 2, cake: 2, pie: 2,
    cookies: 1, basketS: 1 }, gifts: { parcels: 5, box: 2, candle: 1, vase: 1, yarn: 1 }, flowers: { flowerPot: 4, herb: 2, vase: 3, bigVase: 1, fern: 2, jug: 1 } };
/* the names a theme may use */
export const ITEM_NAMES = Object.keys(ITEMS);
/* Fill the tops and shelves of a thing. what: the result of table(), shelf(), room.tables[0] ...; or your own surface { x, y, z, ry, w, d, clear } (or r for a round one) in the
  Builder's space.
   o: theme (see THEMES) or an object like { jar: 3, candle: 1 }; seed; fill .8 (0..1 how full); only: index of the surface. Returns how many things were placed. */
export function dress(B, what, o = {}) {
  if (!what) throw new Error('dress(B, what, options): what is missing; give it the result of table(B, ...) or { y, w, d }');
    for (const k in o) need('dress option', k, ['theme', 'seed', 'fill', 'only']); const L = (what.on ?? (Array.isArray(what) ? what : [what])).filter((_,
    i) => o.only === undefined || i === o.only); let N = 0;
  L.forEach((S, si) => { const m = S.m ?? B.M.clone().multiply(M4(S.x ?? 0, S.y ?? 0, S.z ?? 0, 0, S.ry ?? 0, 0)), e = m.elements,
    q = dice(o.seed ?? hash(e[12] * 3 + e[13] * 5 + e[14] * 7) * 99 + si), theme = o.theme ?? 'living', T0 = typeof theme === 'object' ? theme : THEMES[need('theme', theme, THEMES)],
    bag = TIMES(T0), fill = o.fill ?? .85, clear = S.clear ?? .6;
    for (const k of Object.keys(T0)) need('dress item', k, ITEMS); B.stack.push(B.M.clone()); B.M = m.clone(); const put = (k, x, z, ry) => { ITEMS[k][2](B, x, 0, z, ry, q); N++;
      }, fits = k => ITEMS[k][1] <= clear; const w = S.r ? S.r * 2 : S.w, d = S.r ? S.r * 2 : S.d;
    if (!S.r && d < .5) { let x = -w / 2 + .01, last = '', miss = 0; while (x < w / 2 - .06 && miss < 40) { const k = q.pick(bag), [r] = ITEMS[k], R0 = Math.min(r, d * .8);
      if (!fits(k) || x + 2 * R0 > w / 2 + .02 || k === last || q.r() > .55 + fill * .5 && (x += q.R(.04, .16), true) || r > d * .75) { miss++; continue; } miss = 0; last = k;
      const z = Math.max(-d / 2 + Math.min(R0, d / 2), Math.min(d / 2 - Math.min(R0, d / 2), q.R(-.03, .02))); put(k, x + R0, z, q.R(-.25, .25));
      if (R0 < .08 && d > .3 && q.r() < .3) put(q.pick(['cup', 'fruit']), x + R0, d / 2 - .05, q.R(0, 6)); x += R0 * 2 + q.R(.005, .05); } B.pop(); return; }
    const used = [], free = (x, z, r) => used.every(([a, b, c]) => Math.hypot(a - x, b - z) > r + c) && (S.r ? Math.hypot(x,
      z) < S.r - r * .92 : Math.abs(x) < w / 2 - r * .92 && Math.abs(z) < d / 2 - r * .92);
    for (const p of S.places ?? []) { const round = !Array.isArray(p), a = round ? p : 0, x = round ? Math.cos(a) * (S.r - .2) : p[0],
      z = round ? Math.sin(a) * (S.r - .2) : Math.sign(p[1]) * (d / 2 - .17); B.push(M4(x, 0, z, 0, round ? PI / 2 - a : p[1] > 0 ? 0 : PI, 0)); setting(B, q, N++); B.pop();
      used.push([x, z, .2]); }
    let area = 0; const all = (S.r ? PI * S.r * S.r : w * d) * fill * .74 - used.length * .1, tries = [...new Set(bag)], count = {}; let list = []; for (let i = 0;
      i < 90 && area < all * 1.6; i++) { const k = i < tries.length ? tries[Math.floor(q.r() * tries.length)] : q.pick(bag);
      if (!fits(k) || (count[k] ?? 0) >= T0[k] * (w * d > 2 ? 2 : 1.01) && i < 60) continue; count[k] = (count[k] ?? 0) + 1; list.push(k); area += PI * ITEMS[k][0] ** 2; }
    list = list.sort((a, b) => ITEMS[b][0] - ITEMS[a][0]); if (S.r > .55 && list.length) { const c = list.findIndex(k => ITEMS[k][1] > .25);
      if (c > 0) list.unshift(...list.splice(c, 1)); } let got = 0; for (const [i, k] of list.entries()) { const r = ITEMS[k][0]; if (got > all) break; for (let t = 0; t < 60;
      t++) { let x = i === 0 && S.r ? q.R(-.04, .04) : q.R(-w / 2, w / 2), z = i === 0 && S.r ? q.R(-.04, .04) : q.R(-d / 2, d / 2);
      if (S.back && ITEMS[k][1] > .25 && t < 40) z = -d / 2 + r + q.R(0, .05); if (S.front && k !== 'laptop' && k !== 'openBook' && Math.abs(x) < .28 && z > 0) continue;
      if (!free(x, z, r)) continue; used.push([x, z, r]); put(k, x, z, S.r ? q.R(0, 6) : S.back ? q.R(-.35, .35) : q.R(0, 6)); got += PI * r * r; break; } }
    const small = Object.keys(T0).filter(k => ITEMS[k][0] < .08 && fits(k)); for (let i = 0; i < w * d * 9 * fill;
      i++) { const x = q.R(-w / 2, w / 2), z = q.R(-d / 2, d / 2), k = small.length ? q.pick(small) : 0; if (k && free(x, z, ITEMS[k][0])) { used.push([x, z, ITEMS[k][0]]);
      put(k, x, z, q.R(0, 6)); } } if (['feast', 'kitchen', 'tea', 'bakery'].includes(theme)) for (let i = 0; i < w * d * 14;
      i++) { const x = q.R(-w / 2, w / 2) * .95, z = q.R(-d / 2, d / 2) * .95; if (free(x, z, .012)) bl(B, x, .005, z, q.R(.008, .015), paint(q.pick([0x7a3a1a, 0xe8c890, 0x5fae34,
      0xc98a42]), .6), 1.4, .5, .8, 0, x * 40, 0, 5); }
    B.pop(); }); return N;
}
/* one place at the table: plate, bowl, cup, and things to eat with (x to the side, z towards the guest) */
function setting(B, q, i) { plate(B, { r: .135, z: .01 }); bowl(B, { r: .085, y: .02, z: .01, fill: i % 3 ? q.pick([0xf4ecd8, 0xd89a5a, 0xc8602a]) : 0 });
  for (const s of [0, 1]) { box(B, .165 + s * .025, .008, .01, .009, .006, .2, STEEL, .002); if (s) bl(B, .19, .01, -.1, .018, STEEL, 1, .35, 1.5);
  else for (const k of [-1, 0, 1]) box(B, .165 + k * .007, .009, -.105, .003, .004, .05, STEEL, .001);
  } box(B, -.17, .007, .03, .07, .012, .14, cloth(q.pick([0xc8433a, 0x3a5a86, 0xe0a030, 0xe8dcc0])), .004); if (i % 2) glass(B, { x: -.13, z: -.13 });
  else cup(B, { x: -.13, z: -.13, ry: 2.5, seed: i }); }

/* ==================== roofs and windows that every building shares ==================== */
const rect = (w, d) => [[-w / 2, d / 2], [w / 2, d / 2], [w / 2, -d / 2], [-w / 2, -d / 2]];
/* curved tiled roof between an inner ring (ridge) and an outer ring (eaves), corners turned up; k: how big everything is (3.4 for a house) */
function curved(B, inner, outer, y, h, o = {}) { const k = o.k ?? 3.4, D = a => a.map(p => p.map(v => v / k)), I = D(inner), O = D(outer), n = O.length, lift = o.lift ?? .2,
  sides = o.sides ?? [...Array(n).keys()], s0 = o.seed ?? 3, tile = o.tile, H = h / k; B.push(M4(0, y, 0, 0, 0, 0, k));
  for (const s of sides) { const a = I[s], b = I[(s + 1) % n], p = O[s], q = O[(s + 1) % n], len = Math.hypot(q[0] - p[0], q[1] - p[1]), mx = (p[0] + q[0]) / 2, mz = (p[1] + q[1]) / 2,
    slope = Math.hypot(H, Math.hypot(mx - (a[0] + b[0]) / 2, mz - (a[1] + b[1]) / 2)), N = [mx * .3, 1, mz * .3], nu = Math.max(8, Math.round(len * 7));
    const f = (u, t, d = 0) => { const e5 = Math.pow(Math.abs(2 * u - 1), 5), e = t * (1 + .07 * e5 * t);
      return [mix(mix(a[0], b[0], u), mix(p[0], q[0], u), e), H * Math.pow(1 - Math.min(t, 1), 1.5) + lift * e5 * t * t * t + d, mix(mix(a[1], b[1], u), mix(p[1], q[1], u), e)]; };
    B.sheet(nu, 7, (u, t) => f(u, t), N, { t: T.TILE, c: tile, z: .55, uvf: (u, t) => [(u - .5) * len * mix(.6, 1, t), t * slope, s0] });
      B.sheet(nu, 3, (u, t) => f(u, mix(.25, 1, t), -.05), [0, -1, 0], paint(o.under ?? 0x6d1a17));
      B.sheet(nu, 1, (u, t) => f(u, 1, -.055 * t), [mx, 0, mz], { c: o.trim ?? 0xb98a3a, z: .4, w: .5 });
    if (o.snow) B.sheet(Math.round(nu * 1.6), 12, (u, t) => { const w = noise(u * len * 3 + s0, t * slope * 3, s * 9), e = smooth(1.04, .62,
      t + (w - .5) * .55 + (1 - o.snow) * .5) * smooth(0, .03, u) * smooth(1, .97, u); return f(u, t * 1.015, -.03 + (.085 + .05 * w) * e); }, N, SNOW);
    for (const [u, on] of [[0, 1], [1, sides.length < n]]) if (on) lk(B, [0, .25, .5, .75, .95, 1.07].map((t, i) => { const v = f(u, Math.min(t, 1), .03); if (i === 5) { v[0] *= 1.045;
      v[2] *= 1.045; v[1] += lift * .35 + .03; } return v; }), .032, { c: tile, z: .5 }, () => 1, 14, 6);
    if (o.bulbs) { const m = Math.round(len * k / .34); for (let i = 0; i <= m; i++) { const v = f(i / m, 1.01, -.045);
      B.add(kept('ico', () => new THREE.IcosahedronGeometry(1, 0)), M4(...v, 0, 0, 0, .04 / k), glow(0xffc878, 2.6, o.group ?? 0)); } } } B.pop(); }
/* the spine of such a roof with a curled tail at each end */
const spine = (B, len, y, tile, snow, k = 3.4) => { B.push(M4(0, y, 0, 0, 0, 0, k)); len /= k; box(B, 0, .03, 0, len + .14, .1, .075, { c: tile, z: .5 });
  if (snow) box(B, 0, .1, 0, len, .05, .1, SNOW); for (const s of [-1, 1]) tu(B, [[s * len / 2, 0, 0], [s * (len / 2 + .08), .1, 0], [s * (len / 2 + .03), .22, 0], [s * (len / 2 - .05),
  .23, 0]], .034, { c: tile, z: .45 }, 10, 6); B.pop(); };
/* pitched roof, ridge along x, with bargeboards; w x d is the house below, over: how far it reaches out; k: size of the tiles */
function gable(B, { x = 0, y = 0, z = 0, w, d, h, over = .4, L, snow = 0, k = 1, seed = 3, tile = L.roof, walls = 0, timber = true }) { B.push(M4(x, y, z));
  const W = w + over * 2, e = over, D = d / 2 + e, drop = h * e / (d / 2), len = Math.hypot(D, h + drop), sagY = u => -.045 * h * (1 - (2 * u - 1) ** 2), f = s => (u, v,
  up = 0) => [(u - .5) * W, h - (h + drop) * (v - .012 * Math.sin(v * PI)) + sagY(u) * (1 - v * .6) + up, s * v * D], nu = Math.max(8, Math.round(W * 3));
  for (const s of [-1, 1]) { const g = f(s); B.sheet(nu, 6, (u, v) => g(u, v), [0, 1, s * .6], { t: T.TILE, c: tile, z: .6, uvf: (u, v) => [(u - .5) * W * .42 / k, v * len * .36 / k,
    seed] }); B.sheet(nu, 2, (u, v) => g(u, v, -.09), [0, -1, 0], paint(L.dark, .7)); B.sheet(nu, 1, (u, v) => g(u, 1, -.09 * v), [0, 0, s], paint(L.dark));
    for (const q of [0, 1]) B.sheet(8, 1, (u, v) => { const p = g(q, u, .035 - v * .2); return [p[0] + (q ? .02 : -.02), p[1], p[2] * 1.01];
      }, [q ? 1 : -1, 0, 0], paint(L.name === 'cottage' ? L.dark : L.trim, .5)); for (let i = 0; i < W / .42; i++) { const p = g((i + .5) / (W / .42), .97, -.13);
      box(B, p[0], p[1], p[2] - s * .1, .07, .09, .3, paint(L.dark), .008); }
    if (snow) B.sheet(Math.round(nu * 1.5), 11, (u, v) => { const n = noise(u * W * .9 + seed, s, v * 3 + seed), m = noise(u * W * 3 + seed, s, v * 9), K = smooth(1.05, .68,
      v + (n - .5) * .6 + (1 - snow) * .4) * smooth(0, .03, u) * smooth(1, .97, u), p = g(u, v * 1.012); p[1] += -.04 + K * (.13 + .12 * n + .04 * m); return p;
      }, [0, 1, s * .5], SNOW); }
  for (let i = 0; i < W * 3; i++) { const u = (i + .5) / (W * 3); box(B, (u - .5) * W, h + .02 + sagY(u), 0, .34, .1, .2, { c: tile, z: .6 }, .04);
    } if (snow) B.sheet(nu, 4, (u, v) => { const a = v * 2 - 1; return [(u - .5) * W * .98, h + sagY(u) + .06 + .09 * Math.sqrt(1 - a * a) * (.7 + .6 * noise(u * W, 1, seed)), a * .15];
    }, [0, 1, 0], SNOW);
  if (walls) for (const s of [-1, 1]) { const X = s * w / 2, g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([-d / 2, -.05, 0, d / 2, -.05, 0, 0, h - .03, 0], 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1], 3)); B.push(M4(X, 0, 0, 0, s * PI / 2, 0)); B.add(g, null, plaster(walls));
    if (timber) { const o = paint(L.dark, .6); box(B, 0, .06, .02, d, .16, .1, o, .012); box(B, 0, h * .47, .02, .13, h * .86, .08, o, .012);
    for (const q of [-1, 1]) { rod(B, [q * d * .47, .04, .01], [0, h - .1, .01], .055, o, 5); box(B, q * d * .13, h * .33, .015, .1, h * .62, .07, o, .01, 0, 0, q * .5);
    } box(B, 0, h * .42, .02, d * .5, .1, .07, o, .01); } B.pop(); } B.pop(); }
/* what stands behind a lit pane, seen from the street: warm light that is brighter near the lamp, curtains, things on the sill */
function litPane(B, w, h, q, o) { const { L, group = 0, gain = 1, curtains = true } = o, from = B.c.length / 3, lx = q.R(.3, .7), ly = q.R(.55, .8),
  c = new THREE.Color(q.pick([0xffa850, 0xffb464, 0xff9a48])), nx = Math.max(6, Math.round(w * 5)), ny = Math.max(5, Math.round(h * 5));
  B.sheet(nx, ny, (u, v) => [(u - .5) * w, (v - .5) * h, -.1], [0, 0, 1], glow(0xffffff, gain, group));
  for (let j = 0, i = from; j <= ny; j++) for (let k = 0; k <= nx; k++, i++) { const u = k / nx - lx, v = j / ny - ly,
    g = .2 + .95 * Math.exp(-(u * u * w * w * 1.6 + v * v * h * h * 1.6)); B.c[i * 3] = c.r * g; B.c[i * 3 + 1] = c.g * g * mix(.8, 1, g); B.c[i * 3 + 2] = c.b * g * mix(.6, 1, g);
    } if (gain < .4) box(B, 0, 0, -.06, w, h, .002, { c: 0x1a2630, z: .05, w: .5 }, .0005);
  const dark = paint(0x3a1c10, .8), y0 = -h / 2; if (curtains) for (const s of [-1, 1]) B.sheet(12, 4, (u, v) => { const W = w * (.13 + .1 * v * v);
    return [s * (w / 2 - u * W), y0 + v * h, -.05 + .02 * Math.sin(u * 19)]; }, [0, 0, 1], glow(new THREE.Color(L.curtain), gain * .55, group)); const kind = q.n(5); if (h < .6) return;
  if (kind === 0) { bl(B, w * .12, y0 + .1, -.07, .09, dark, 1, 1, .4); for (let i = 0; i < 7;
    i++) leaf(B, w * .12 + Math.cos(i * .9) * .1, y0 + .24 + .1 * hash(i), -.06, .09, paint(0x2a4420), 0, 0, i * .9);
    } else if (kind === 1) { lt(B, -w * .1, y0, -.06, .16, [[0, 0], [.35, 0], [.2, .3], [.12, 1.1], [0, 1.1]], dark, 10);
    lt(B, -w * .1, y0 + .16, -.06, .16, [[1, 0], [.55, .9]], glow(0xffe0a8, gain * 1.5, group), 14); } else if (kind === 2) for (let i = 0; i < 6;
    i++) box(B, w * .02 + i * .045, y0 + .1, -.06, .035, .16 + .06 * hash(i), .02, dark, .004); else if (kind === 3) { bl(B, 0, y0 + .1, -.06, .1, dark, 1, 1, .4);
    bl(B, .1, y0 + .22, -.06, .065, dark, 1, .95, .4); for (const s of [-1, 1]) B.add(kept('ear', () => new THREE.ConeGeometry(.024, .05, 4)), M4(.1 + s * .035, y0 + .29, -.06), dark);
    } }
/* window seen from outside, in a wall whose face is z = 0, centre at (x, y). Night: lit; day: dark glass. */
function paneOut(B, x, y, w, h, q, o) { const { L, group = 0, gain = 1, snow = 0, open = false, flowers = true, hole = false } = o;
  B.push(M4(x, y, hole || L.name === 'chinese' ? 0 : .11)); const lit = { night: 1, dusk: .85, day: .16 }[o.time ?? timeOfDay()] * gain;
  if (L.name === 'chinese') { const fr = paint(L.deep, .4); if (!hole) box(B, 0, 0, -.06, w, h, .1, paint(0x160a06, .9), .002);
    if (!open) B.add(plane(w, h), M4(0, 0, .012), { t: T.WINDOW, id: group, c: 0xffa850, z: q.n(2) + .2, w: lit, uv: w / h });
    for (const s of [-1, 1]) { box(B, s * w / 2, 0, .03, .1, h + .1, .13, fr, .02); box(B, 0, s * h / 2, .03, w + .1, .1, .13, fr, .02);
    } beam(B, 0, -h / 2 - .09, .1, w + .36, .06, .24, 'x', paint(L.wood), .015); }
  else if (L.name === 'cottage') { if (!open) litPane(B, w, h, q, { ...o, gain: lit }); const fr = paint(L.trim, .5);
    if (!hole) { box(B, 0, 0, -.12, w + .02, h + .02, .02, paint(0x120a08), .002); } for (const s of [-1, 1]) { box(B, s * (w / 2 + .03), 0, .015, .09, h + .14, .11, fr, .012);
    box(B, 0, s * (h / 2 + .03), .015, w + .14, .09, .11, fr, .012); } const nx = Math.max(1, Math.round(w / .38)), ny = Math.max(1, Math.round(h / .4)); for (let i = 1; i < nx;
    i++) box(B, (i / nx - .5) * w, 0, -.01, i * 2 === nx ? .05 : .026, h, .04, fr, .004); for (let i = 1; i < ny; i++) box(B, 0, (i / ny - .5) * h, -.012, w, .026, .036, fr, .004);
    const S = paint(L.coat, .5), sw = Math.min(.46, w * .5); for (const s of [-1, 1]) { const X = s * (w / 2 + .1 + sw / 2); if (o.shutters === false) break;
      box(B, X, 0, .03, sw, h + .08, .045, S, .01); for (const k of [-.27, .27]) { box(B, X, k * h, .055, sw - .1, h * .42, .012, paint(L.deep), .003); for (let i = 0; i < 5;
      i++) box(B, X, k * h + (i - 2) * h * .08, .06, sw - .12, h * .055, .014, S, .003, .4); } } box(B, 0, -h / 2 - .08, .07, w + .26, .05, .2, fr, .012);
    if (flowers && !snow) planter(B, { y: -h / 2 - .3, z: .16, w: w * .96, h: .2, d: .22, seed: q.r() * 99 }); }
  else { const fr = paint(L.trim, .35); if (!open) { litPane(B, w, h, q, { ...o, gain: lit * .9, curtains: w < 2.4 });
    if (w > 1.6) { box(B, w * .26, -h * .3, -.07, w * .34, h * .16, .02, paint(0x2a1c18), .01); lt(B, -w * .22, h * .16, -.06, .12, [[1, 0], [.3, .8]], paint(0x2a1c18), 12);
    rod(B, [-w * .22, h * .25, -.06], [-w * .22, h / 2, -.06], .005, IRON, 4); } } if (!hole) box(B, 0, 0, -.12, w, h, .02, paint(0x120a08), .002);
    for (const s of [-1, 1]) { box(B, s * w / 2, 0, 0, .05, h + .05, .12, fr, .006); box(B, 0, s * h / 2, 0, w + .05, .05, .12, fr, .006); } const n = Math.round(w / 1.15);
    for (let i = 1; i < n; i++) box(B, (i / n - .5) * w, 0, 0, .035, h, .08, fr, .005); if (h > 1.5) box(B, 0, h * .24, 0, w, .03, .07, fr, .005); }
  if (snow) for (let k = 0; k < 7; k++) bl(B, (k / 6 - .5) * (w + .2), -h / 2 - .03, .12, .08, SNOW, 1.6, .5 + .35 * hash(k + x), 1.2); B.pop(); }
/* the world behind a window that is not a real opening: it uses the colours of the sky and moves rightly when the camera moves */
const outlook = new THREE.ShaderMaterial({ uniforms: { ...skyDome.material.uniforms, uT: U.uT }, side: THREE.DoubleSide,
  vertexShader: `attribute vec3 aV; varying vec3 w,k; void main(){ k=aV; vec4 p=modelMatrix*vec4(position,1.); w=p.xyz; gl_Position=projectionMatrix*viewMatrix*p; }`,
  fragmentShader: NOISE + `varying vec3 w,k; uniform float uT,u_size; uniform vec3 u_top,u_low,u_glow,u_sun,u_disc; void main(){ vec3 d=normalize(w-cameraPosition),s=normalize(u_sun); float e=d.y+.05,a=atan(d.z,d.x),L=dot(u_top+u_low,vec3(.333)),lit=1.-smoothstep(.12,.5,L); vec3 c=mix(u_low,u_top,smoothstep(-.02,.55,e))+u_glow*exp(-max(0.,e)*7.)*.7; c+=u_disc*.5*smoothstep(u_size*1.5,u_size*1.3,length(d-s)); c+=step(.996,h31(floor(d*130.)))*.35*lit*smoothstep(.1,.3,e);
    vec3 land=mix(vec3(.10,.17,.06),vec3(.62,.68,.8),k.z)*(.12+L*1.5),far=mix(u_low+u_glow*.25,land,.45); float h=.05+.10*fb(vec3(a*3.,k.y,1.)); c=mix(c,far,smoothstep(.004,-.004,e-h));
    for(int q=0;q<2;q++){ float f=float(q),n=mix(10.,6.,f),x=a*n+f*3.7+k.y,i=floor(x),u=fract(x)-.5,r=h31(vec3(i,f,2.)),H=(.055+.06*r)*(1.+f*.5),y=e+.03*f; vec3 dark=mix(land*.38,vec3(.03,.026,.04)*(1.+L*9.),.5)*mix(1.5,1.,f);
      if(k.x<.5||k.x>1.5&&r<.55){ float t=H*1.5*max(0.,1.-abs(u)*2.6)+.012*n3(vec3(a*160.,i,f)); if(r>.2){ c=mix(c,mix(dark*vec3(.7,1.,.8),land*1.1,k.z*.6*smoothstep(-.02,.0,y-t+.012)),smoothstep(.003,-.003,y-t)); } }
      else { float t=H+.045*(1.-abs(u)*2.8)*step(abs(u),.42)*step(k.x,2.5); if(k.x>2.5) t=H*(1.2+1.6*h31(vec3(i,f,5.))); float in_=smoothstep(.003,-.003,y-t)*step(abs(u),k.x>2.5?.44:.42); vec3 b=mix(dark,land*1.25,k.z*step(k.x,2.5)*smoothstep(-.022,-.014,y-t)); vec2 g=vec2(u*7.,y*(k.x>2.5?70.:42.)),j=floor(g); vec2 v=abs(fract(g)-.5); float on=step(.45,h31(vec3(j,i+f*9.)))*step(y,H*.8+(k.x>2.5?t-H*1.05:0.))*step(.004,y); b+=vec3(1.,.5,.16)*(.75*lit+.03)*step(max(v.x-.24,v.y-.3),0.)*on; c=mix(c,b,in_); } }
    c=mix(c,land*(.7+.6*n3(vec3(d.xz/max(.02,-e+.06)*1.4,1.))),smoothstep(.002,-.012,e)); if(k.z>.01){ for(int q=0;q<3;q++){ float f=float(q),z=26.+f*16.; vec2 b=vec2(a,d.y)*z+vec2(sin(uT*.6+f)*.4+f*3.,uT*(1.3+f*.4)),i=floor(b); vec3 r=h33(vec3(i,f+1.)); c+=vec3(.42,.5,.7)*(.3+L)*smoothstep(.12,.04,length(fract(b)-.25-.5*r.xy))*step(.5,r.z)*k.z; } } gl_FragColor=vec4(c,1.); }` });
const glassMat = new THREE.MeshStandardMaterial({ color: 0x9fb4bc, roughness: .04, metalness: .1, transparent: true, opacity: .1, depthWrite: false, envMapIntensity: 1.6 });
/* the frame of a window seen from inside, face of the wall z = 0 */
function paneIn(B, x, y, w, h, q, o) { const { L, snow = 0 } = o; B.push(M4(x, y, 0));
  const fr = paint(L.name === 'cottage' ? L.trim : L.name === 'modern' ? L.trim : L.dark, .4), t = L.name === 'modern' ? .05 : .1;
  for (const s of [-1, 1]) { box(B, s * (w / 2 + t / 2 - .01), 0, .02, t, h + t * 2, .1, fr, .015); box(B, 0, s * (h / 2 + t / 2 - .01), .02, w + t * 2, t, .1, fr, .015);
  } const g = (a, b, c, d, r = .028) => box(B, (a + c) / 2 * w, (b + d) / 2 * h, -.1, Math.max(r, Math.abs(c - a) * w), Math.max(r, Math.abs(d - b) * h), .035, fr, .005);
  if (L.name === 'chinese') { const a = .3; for (const s of [-1, 1]) { g(s * a, -.5, s * a, .5); g(-.5, s * a, .5, s * a);
    for (const k of [-1, 1]) { g(s * a, k * .1, s * .5, k * .1, .02); g(k * .1, s * a, k * .1, s * .5, .02);
    } } } else if (L.name === 'cottage') { const nx = Math.max(2, Math.round(w / .4)), ny = Math.max(2, Math.round(h / .42)); for (let i = 1; i < nx;
    i++) g(i / nx - .5, -.5, i / nx - .5, .5, i * 2 === nx ? .055 : .026); for (let i = 1; i < ny; i++) g(-.5, i / ny - .5, .5, i / ny - .5, .026);
    } else { const n = Math.round(w / 1.15); for (let i = 1; i < n; i++) g(i / n - .5, -.5, i / n - .5, .5, .035); }
  box(B, 0, -h / 2 - .035, .09, w + .3, .05, .3, L.name === 'modern' ? paint(L.pale) : fr, .014); if (snow) for (let k = 0; k < 8;
    k++) bl(B, (k / 7 - .5) * w * .95, -h / 2 + .01, -.12, .055 + .03 * hash(k + x), SNOW, 1.6, .8 + .7 * Math.abs(k / 3.5 - 1), .5); B.pop(); }

/* ==================== room(): a building with an inside ==================== */
/* What a room is for: must (stands first), wall (in this order round the walls), theme of its shelves, table in the middle, floor. Change or add: USES.bakery = {...USES.shop, theme:
  'bakery'} */
export const USES = {
  kitchen: { must: ['stove'], wall: ['counter', 'dresser', 'goods', 'counter', 'logs', 'sacks', 'barrels'], theme: 'pantry', top: 'kitchen', centre: 'worktable', table: 'kitchen',
    floor: 'stone', hang: 'drying' }, dining: { must: ['dresser'], wall: ['sideboard', 'longclock', 'plant', 'chest', 'bookcase', 'sideboard', 'armchair', 'plant'], theme: 'living',
    top: 'living', centre: 'round', table: 'feast', floor: 'boards' },
  living: { must: ['fireplace'], wall: ['bookcase', 'sofa', 'plant', 'sideboard', 'armchair', 'longclock', 'chest', 'plant'], theme: 'living', top: 'living', centre: 'low',
    table: 'tea', floor: 'boards' }, study: { must: ['desk'], wall: ['bookcase', 'bookcase', 'armchair', 'bookcase', 'plant', 'chest', 'bookcase', 'longclock'], theme: 'library',
    top: 'study', centre: 'round', table: 'study', floor: 'boards' },
  bedroom: { must: ['bed'], wall: ['wardrobe', 'desk', 'plant', 'chest', 'bookcase', 'armchair', 'coats'], theme: 'living', top: 'living', centre: 'rug', table: 'tea',
    floor: 'boards' }, shop: { must: ['bookcase', 'counter'], wall: ['bookcase', 'goods', 'counter', 'bookcase', 'sacks', 'barrels', 'plant', 'bookcase'], theme: 'pantry',
    top: 'bakery', centre: 'display', table: 'market', floor: 'stone', hang: 'drying' },
  workshop: { must: ['workbench'], wall: ['bookcase', 'barrels', 'workbench', 'ladder', 'goods', 'chest', 'logs', 'bookcase'], theme: 'workshop', top: 'workshop', centre: 'worktable',
    table: 'workshop', floor: 'boards', hang: 'tools' }, empty: { must: [], wall: [], theme: 'living', top: 'living', centre: '', table: 'tea', floor: 'boards' } };
/* pieces for a wall: [width, depth, height, draw(B, L, q, u, group)], u: the entry of USES */
const PIECES = { stove: [2.1, 1.1, 2.6, (B, L, q, u, g) => dress(B, stove(B, { style: L, group: g, seed: q.r() * 9 }), { theme: 'pantry' })], counter: [1.8, .6, .95, (B, L, q,
  u) => dress(B, counter(B, { style: L, w: 1.76 }), { theme: u.top })], sideboard: [1.5, .56, .95, (B, L, q, u) => dress(B, counter(B, { style: L, w: 1.46, d: .48, h: .82,
  colour: L.wood }), { theme: u.top })], dresser: [1.36, .5, 2.2, (B, L, q) => dress(B, dresser(B, { style: L }), { theme: { jar: 3, bowls: 3, jug: 2, basketS: 1, bottles: 1,
  platter: 2, candle: 1 } })],
  bookcase: [1.16, .36, 2.2, (B, L, q, u) => dress(B, bookcase(B, { style: L }), { theme: u.theme, seed: q.r() * 99 })], workbench: [1.84, .7, .95, (B, L, q) => dress(B, workbench(B,
    { style: L }), { theme: 'workshop' })], desk: [1.42, .66, .9, (B, L, q) => { dress(B, desk(B, { style: L }), { theme: L.name === 'modern' ? 'office' : 'study' });
    chair(B, { style: L, z: .82, ry: PI + q.R(-.3, .3) }); }], bed: [1.35, 1.95, 1.1, (B, L) => bed(B, { style: L })],
  fireplace: [2.1, .85, 3, (B, L, q, u, g, h) => dress(B, fireplace(B, { style: L, group: g, top: h - .05 }), { theme: { candle: 3, clock: 1, photo: 2, vase: 2, bookStack: 1,
    jar: 1 } })], sofa: [1.75, .86, .9, (B, L) => sofa(B, { style: L })], armchair: [1, .86, .9, (B, L, q) => armchair(B, { style: L })], wardrobe: [1.36, .6, 2.1, (B, L) => dress(B,
    wardrobe(B, { style: L }), { theme: { box: 3, basketS: 1, bigJar: 1 } })], chest: [.92, .52, .62, (B, L, q) => { chest(B, { style: L }); }],
  plant: [.56, .56, 1.5, (B, L, q) => pot(B, { z: .28, h: q.R(.95, 1.35), kind: q.pick(['rubber', 'fern', 'rubber', 'flowers']) })], longclock: [.62, .42, 2.15, (B, L) => longClock(B,
    { style: L })], coats: [1.5, .3, 1.75, B => coats(B, { n: 4 })], logs: [1.05, .5, 1.1, (B, L, q) => logs(B, { z: .28, w: 1, rows: 6 + q.n(3) })], ladder: [.5, .56, 2.2,
    B => ladder(B, {})],
  goods: [1.5, .56, .6, (B, L, q) => { const F = ['cabbage', 'orange', 'carrot', 'apple', 'greens', 'pumpkin', 'pear']; const k = q.n(7);
    basket(B, { x: -.46, z: .29, r: .25, h: .3, fill: F[k] }); crate(B, { x: .08, z: .25, w: .5, h: .34, d: .4, fill: F[(k + 1) % 7] });
    basket(B, { x: .55, z: .28, r: .22, h: .34, fill: F[(k + 2) % 7] }); }], sacks: [1.2, .6, .6, (B, L, q) => { sack(B, { x: -.34, z: .3, h: .46, ry: .2 });
    sack(B, { x: .2, z: .27, h: .4, fill: 0xc8903a, colour: 0xcdb48a, ry: -.3 }); jar(B, { x: .5, z: .42, h: .3, colour: 0x6b3218 }); }],
  barrels: [1.15, .62, .8, (B, L, q) => { dress(B, barrel(B, { x: -.28, z: .3 }), { theme: { jar: 1, bottle: 2, bowl: 1, candle: 1, basketS: 1 } });
    jar(B, { x: .28, z: .3, h: .56, colour: 0x4a2a1c }); jar(B, { x: .1, z: .55, h: .26 }); }] };
const FILL = [[.5, B => jar(B, { z: .24, h: .5, colour: 0x5b2f18 })], [.5, (B, q) => basket(B, { z: .24, r: .21, h: .3, fill: q.pick(['apple', 'coal', 'orange', 'greens', 'bread']) })],
  [.46, (B, q) => pot(B, { z: .22, h: .62, kind: q.pick(['fern', 'snake', 'flowers']) })], [.5, (B, q, L) => stool(B, { z: .25, style: L })], [.36, B => broom(B, { z: .3 })], [.5,
  B => crate(B, { z: .24, w: .44, d: .4, fill: 'apple' })]];
/* longClock: tall clock whose pendulum stands still (hour, minute) */
export const longClock = thing('longClock', { style: 'cottage', hour: 8, minute: 50 }, (B, { L, hour, minute }) => { const o = paint(L.name === 'chinese' ? L.coat : L.wood, .32);
  box(B, 0, .2, .2, .54, .4, .38, o, .03); box(B, 0, 1.0, .2, .4, 1.25, .3, o, .02); box(B, 0, 1.02, .345, .28, 1.05, .02, paint(0x180c08, .15), .01);
  for (const s of [-1, 1]) { box(B, s * .15, 1.02, .355, .025, 1.08, .03, BRASS, .006); box(B, 0, 1.02 + s * .53, .355, .32, .025, .03, BRASS, .006);
  cy(B, s * .24, 1.9, .35, .022, .028, .5, BRASS, 10); } box(B, 0, 1.9, .2, .56, .58, .36, o, .03); box(B, 0, 1.62, .2, .6, .05, .42, o, .02); box(B, 0, 2.2, .2, .62, .06, .42, o, .02);
  for (const s of [-1, 1]) tu(B, [[s * .28, 2.22, .33], [s * .2, 2.33, .33], [s * .08, 2.36, .33], [s * .04, 2.3, .33]], .03, o, 9, 7); bl(B, 0, 2.38, .33, .045, BRASS);
  clock(B, { y: 1.9, z: .365, h: .5, wall: true, hour, minute, colour: L.dark }); cy(B, .02, 1.05, .362, .006, .006, .62, BRASS, 5);
  cy(B, .02, .74, .366, .07, .07, .015, BRASS, 22, PI / 2); for (const x of [-.08, .09]) cy(B, x, 1.25 - x, .362, .025, .025, .12, BRASS, 10); });
const TH = .16, SIDES = ['left', 'right', 'back', 'front'], isX = s => s === 'left' || s === 'right';      // walls are two layers of TH
/* The light of a room: one soft shadowed cone from its lamp. Two real spot lights are lent to the rooms nearest to the camera. */
const ZONES = [], spots = []; const zoneDist = (z, x, y, w) => { const p = V3(x, y, w).applyMatrix4(z.inv);
  return Math.hypot(Math.max(0, Math.abs(p.x) - z.w / 2), Math.max(0, Math.abs(p.z) - z.d / 2)); };
function zone(z) { ZONES.push(z); if (spots.length < 2) { const l = new THREE.SpotLight(0xffc080, 0, 16, 1.1, .8, 1.4); l.castShadow = true; l.shadow.mapSize.set(1536, 1536);
  l.shadow.camera.near = .2; l.shadow.normalBias = .03; l.shadow.bias = -.0006; l.shadow.radius = 5; world.add(l, l.target); spots.push(l); }
  if (ZONES.length === 1) BEFORE_CAMERA.push((t, c, s) => { const a = s.care ?? s.look, L = ZONES.map(z => [Math.min(zoneDist(z, c.position.x, c.position.y, c.position.z), zoneDist(z,
    ...a) + .01), z]).sort((a, b) => a[0] - b[0]); spots.forEach((l, i) => { const e = L[i]; if (!e) { l.intensity = 0; return; } const z = e[1]; l.position.set(...z.at);
    l.target.position.set(...z.to); l.color.set(z.color); l.angle = z.angle; l.distance = z.dist;
    l.intensity = z.i * (power[z.group] ?? 1) * smooth(18, 10, e[0]) * (i ? smooth(0, 1.5, (L[2]?.[0] ?? 99) - e[0]) : 1); l.updateMatrixWorld(); l.target.updateMatrixWorld(); }); }); }
const segDist = (x, z, W) => { let d = 1e9; for (let i = 0; i + 1 < W.length; i++) { const [ax, az] = W[i], dx = W[i + 1][0] - ax, dz = W[i + 1][1] - az,
  t = clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz + 1e-9), 0, 1); d = Math.min(d, Math.hypot(x - ax - dx * t, z - az - dz * t)); } return d; };
/* free stretches of a wall from lo to hi between the heights y0 and y1 */
const spans = (lo, hi, y0, y1, ops, pad = 0) => { let S = [[lo, hi]]; for (const p of ops) if (p.y0 < y1 && p.y1 > y0) S = S.flatMap(([a, b]) => p.b + pad <= a || p.a - pad >= b ? [[a,
  b]] : [[a, p.a - pad], [p.b + pad, b]].filter(([a, b]) => b - a > .02)); return S; };
const ROOM = { style: 'cottage', use: 'living', goods: '', x: 0, z: 0, ry: 0, w: 8, d: 7, h: 3.3, doors: null, windows: null, view: 'painted', outside: 'town', group: 0, snow: 0, furnish: true,
  roof: true, floor: '', lamp: '', light: 1, time: '', way: null, seed: 1, text: '' };
/* room({...}): a building with walls .32 thick, doorways, windows, ceiling, floor, roof, lamps and furniture. Everything has a default:
     style 'cottage' | 'chinese' | 'modern' (or your colours, see the top); use: 'living' 'kitchen' 'dining' 'study' 'bedroom' 'shop' 'workshop' 'empty'
     goods: what lies on its tables and shelves, any name out of THEMES: 'bakery' 'flowers' 'gifts' 'market' 'library' 'pantry' ... (a shop without it is a greengrocer)
     x, z, ry: its middle and turn; w (along x) 8, d (along z) 7, h 3.3: size inside
     doors: [{ side: 'left' | 'right' | 'back' | 'front', at: 0 (place along that wall), w: 1.6, h: 2.4, open: 1 }]   default: one left, one right, a little off the middle
     windows: [{ side, at, w, h, y (its sill) }]   default: chosen by size. [] = none
     view: 'painted' (sky and skyline drawn behind the glass; from outside a lit window) | 'open' (real holes: you see the real world, and from outside the real room)
     outside: 'trees' | 'town' | 'city' for painted windows; snow 0..1; text: a sign over the first door; light: strength of all lamps
     furnish: false leaves it bare (you must fill it); way: [[x, z], ...] where the camera will fly inside (in the room's own coordinates); furniture keeps away from it
   Returns { doors: [{ at, in, out (points [x, y, z] on the way), ry, open(k) }], way, inside: { min, max }, has(p, margin), m(x, y, z, ry) (matrix for Builder.push),
     anchors: [{ at, ry, w, side }] (free places on walls, eye height), tables, seats, lamps, group, meshes } */
export function room(o = {}) {
  for (const k in o) need('room option', k, ROOM); const p = { ...ROOM, ...o }, { w, d, h, group, snow } = p, L = lookOf(p.style), q = dice(p.seed), U_ = { ...USES[need('use', p.use, USES)], ...(p.goods ? { theme: need('goods', p.goods, THEMES), top: p.goods, table: p.goods } : {}) },
    time = p.time || timeOfDay(), M0 = M4(p.x, 0, p.z, 0, p.ry, 0), day = time === 'day', lights0 = p.light * (day ? .45 : 1), use = p.use;
  need('view', p.view, ['painted', 'open']); need('outside', p.outside, ['trees', 'town', 'city']);
  const doors = (p.doors ?? [{ side: 'left', at: d * .17 }, { side: 'right', at: d * .17 }]).map(e => { for (const k in e) need('door option', k, ['side', 'at', 'w', 'h', 'open',
    'leaf']); need('door side', e.side, SIDES); return { at: 0, w: 1.6, h: Math.min(2.4, h - .5), open: 1, leaf: true, ...e }; }), len = s => isX(s) ? d : w;
    if (!doors.length) throw new Error('room: a camera needs at least one door');
  for (const e of doors) if (Math.abs(e.at) + e.w / 2 + .2 > len(e.side) / 2) throw new Error(`room: the door at ${e.at} does not fit into the ${e.side} wall (${len(e.side)} long)`);
  const wd = { chinese: [1.4, 1.25, .95], cottage: [1.2, 1.15, .95], modern: [2.4, 1.95, .35] }[L.name], wdOf = s => L.name === 'modern' && (s === 'back' || s === 'right' || ['kitchen',
    'shop', 'workshop', 'study'].includes(use)) ? [1.7, 1.15, 1.12] : wd, first = p.furnish && U_.must[0] && PIECES[U_.must[0]],
    keepFor = first?.[2] > 1.2 && !doors.some(e => e.side === 'back') ? [-first[0] / 2 - .1, first[0] / 2 + .1] : null,
    windows = (p.windows ?? SIDES.flatMap(side => { const wd = wdOf(side), l = len(side) / 2, D = [...doors.filter(e => e.side === side).map(e => [e.at - e.w / 2 - .55,
    e.at + e.w / 2 + .55]), ...(side === 'back' && keepFor ? [keepFor] : [])].sort((a, b) => a[0] - b[0]), out = []; let a = -l + .3;
    for (const [x, y] of [...D, [l - .3, 9]]) { const f = x - a, ww = Math.min(wd[0], f - .5);
    if (ww > .7) { const n = isX(side) ? Math.min(1, Math.floor(f / 1.6)) : Math.max(1, Math.round(f / (wd[0] + 2.1))); for (let i = 0; i < n;
    i++) out.push({ side, at: a + f * (i + .5) / n, w: ww }); } a = y; } return out; })).map(e => { for (const k in e) need('window option', k, ['side', 'at', 'w', 'h', 'y', 'view']);
    need('window side', e.side, SIDES); const wd = wdOf(e.side), y = e.y ?? wd[2]; return { at: 0, w: wd[0], h: Math.min(wd[1], h - y - .55), y, view: p.view, ...e }; });
  const FR = (s, out) => { const e = out ? TH * 2 : 0; return s === 'left' ? M4(-w / 2 - e, 0, 0, 0, out ? -PI / 2 : PI / 2) : s === 'right' ? M4(w / 2 + e, 0, 0, 0,
    out ? PI / 2 : -PI / 2) : s === 'back' ? M4(0, 0, -d / 2 - e, 0, out ? PI : 0) : M4(0, 0, d / 2 + e, 0, out ? 0 : PI);
    }, SG = (s, out) => (s === 'left' || s === 'front' ? -1 : 1) * (out ? -1 : 1);
  const B = new Builder(), E = new Builder(), C = new Builder(), on = (B, s, out, f) => { B.reset(M0.clone().multiply(FR(s, out))); f(SG(s, out)); B.reset();
    }, ops = (s, out) => { const g = SG(s, out); return [...doors.filter(e => e.side === s).map(e => ({ a: g * e.at - e.w / 2 - .1, b: g * e.at + e.w / 2 + .1, y0: -1, y1: e.h + .1,
    door: e })), ...windows.filter(e => e.side === s).map(e => ({ a: g * e.at - e.w / 2, b: g * e.at + e.w / 2, y0: e.y, y1: e.y + e.h, win: e }))]; };
  const lamps = [], meshes = [], done = (B, name, mo = {}) => { const m = B.mesh(mo); m.name = `room ${use}: ${name}`; meshes.push(m); return m;
    }, ledge = [], night = { p: [], n: [], v: [], i: [] }, glass = new Builder();

  /* ---- walls in two layers, cut round doors and windows; skins inside and outside ---- */
  for (const s of SIDES) for (const out of [0, 1]) on(out ? E : B, s, out, g => { const Q = out ? E : B, H = ops(s, out), l = len(s) / 2 + (out ? TH * 2 : 0), xs = [...new Set([-l, l,
    ...H.flatMap(e => [e.a, e.b])])].sort((a, b) => a - b), wall = out ? L.wallOut : L.wallIn, y0 = out ? -.4 : -.1;
    for (let i = 0; i + 1 < xs.length; i++) { const [a, b] = [xs[i], xs[i + 1]], c = (a + b) / 2, cut = H.filter(e => c > e.a && c < e.b).sort((a, b) => a.y0 - b.y0); let y = y0;
      for (const e of [...cut, { y0: h + (out ? .3 : .02), y1: 0 }]) { if (e.y0 > y + .01) box(Q, c, (y + e.y0) / 2, -TH / 2, b - a + .006, e.y0 - y + .006, TH, plaster(wall), .001);
      y = Math.max(y, e.y1); } }
    skin(Q, s, out, H, l); for (const e of H) if (e.win) { const W = e.win, x = (e.a + e.b) / 2, y = W.y + W.h / 2, painted = W.view !== 'open';
      if (out) paneOut(Q, x, y, W.w, W.h, dice(hash(W.at + s.length) * 50), { L, group, snow, open: !painted, hole: !painted, time, shutters: W.w < 1.9 });
      else { paneIn(Q, x, y, W.w, W.h, q, { L, snow: painted ? snow : 0 });
      if (painted) { const n = night.p.length / 3; for (const [u, v] of [[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]]) { const r = Q.at(x + u * W.w, y + v * W.h, -TH + .02);
        night.p.push(r.x, r.y, r.z); night.n.push(0, 0, 1); night.v.push({ trees: 0, town: 2, city: 3 }[p.outside], n * 1.7, snow); } night.i.push(n, n + 1, n + 2, n, n + 2, n + 3);
        } else { glass.reset(Q.M.clone()); glass.add(plane(W.w, W.h), M4(x, y, -TH), {}); }
      if (p.furnish && L.name !== 'chinese' && (L.name === 'cottage' || ['living', 'bedroom', 'dining'].includes(use))) curtain(Q, { x, y: W.y - (L.name === 'modern' ? .3 : .28), z: .1,
        w: W.w + .1, h: W.h + (L.name === 'modern' ? .42 : .46), colour: L.curtain, open: L.name === 'modern' ? .16 : .24 });
        if (p.furnish && W.y > .6) ledge.push([s, x, W.y - .01, W.w]); if (time !== 'night') lamps.push(lampAt(Q, x, y, .5, { color: day ? 0xdfeaff : 0xffb890,
        i: (day ? 1.6 : .7) * Math.sqrt(W.w * W.h), range: 3.6, pri: .8 })); } } });
  function skin(Q, s, out, H, l) { const S = (y0, y1, f, pad = 0) => spans(-l, l, y0, y1, H, pad).forEach(([a, b]) => b - a > .06 && f((a + b) / 2, b - a, a, b)),
    posts = (() => { const n = Math.max(2, Math.round(l * 2 / 2.1)), P = []; for (let i = 0; i <= n; i++) { const x = (i / n - .5) * (l * 2 - .2);
    if (H.every(e => x < e.a - .16 || x > e.b + .16)) P.push(x); } return P; })();
    if (L.name === 'chinese') { const wd = paint(L.wood, .42), rd = paint(L.coat, .22), jd = paint(L.trim, .35);
      if (!out) { if (use === 'kitchen') S(0, 1, (x, W) => { box(Q, x, .46, .02, W, 1, .07, stone(0x86654f), .004); beam(Q, x, .98, .04, W, .07, .12, 'x', paint(L.dark), .015); });
        else S(0, 1.2, (x, W) => { panels(Q, x, W, 1.12, wd, paint(L.dark, .35)); box(Q, x, 1.09, .05, W, .016, .085, GOLD, .004); });
        box(Q, 0, h - .22, .06, l * 2, .24, .14, use === 'kitchen' ? wd : jd, .02); if (use !== 'kitchen') { box(Q, 0, h - .36, .07, l * 2, .035, .17, GOLD, .01); for (let i = 0;
        i * .7 < l * 2 - .3; i++) { box(Q, -l + .4 + i * .7, h - .22, .135, .36, .13, .02, paint(0xb01c1c, .4), .008); bl(Q, -l + .4 + i * .7, h - .22, .15, .045, GOLD, 1.4, .8, .4);
        } } for (const x of posts) column(Q, x, .08, .11, h - .3, rd); }
      else { S(-.2, .62, (x, W) => box(Q, x, .24, .05, W, .8, .14, stone(L.stone), .02)); box(Q, 0, h - .02, .06, l * 2, .3, .2, jd, .03);
        box(Q, 0, h - .2, .08, l * 2, .045, .24, GOLD, .012); S(h - .75, h - .55, (x, W) => box(Q, x, h - .65, .04, W, .15, .12, rd, .02));
        for (const x of posts) column(Q, x, .1, .15, h - .1, rd); for (let i = 0; i * .44 < l * 2 - .1; i++) { const x = -l + .2 + i * .44;
        box(Q, x, h + .15, .24, .13, .1, .5, i % 2 ? jd : rd, .015); box(Q, x, h + .06, .15, .11, .08, .26, GOLD, .01); } } }
    else if (L.name === 'cottage') { const o = paint(L.dark, .55), T_ = paint(L.coat, .5); if (!out) { S(0, 1.05, (x, W) => { box(Q, x, .5, .015, W, 1, .05, T_, .006); for (let i = 0;
      i < W / .13; i++) box(Q, x - W / 2 + (i + .5) * .13, .5, .042, .115, .9, .012, { ...T_, c: tint(L.coat, q, .004, .02) }, .004); box(Q, x, 1.02, .045, W, .05, .1, T_, .012);
      box(Q, x, .07, .05, W, .14, .05, T_, .01); }); box(Q, 0, h - .13, .05, l * 2, .24, .15, o, .02); for (const x of posts) { box(Q, x, h / 2, .04, .17, h, .15, o, .02);
      if (Math.abs(x) > .1) for (const k of [-1, 1]) if (H.every(e => Math.abs(x + k * .3 - (e.a + e.b) / 2) > (e.b - e.a) / 2 + .15 || e.y1 < h - .7)) box(Q, x + k * .2, h - .42, .05,
      .09, .56, .09, o, .012, 0, 0, k * -.75); } }
      else { S(-.3, .55, (x, W) => { box(Q, x, .08, .04, W, .92, .12, stone(L.stone), .02); }); S(.55, .68, (x, W) => box(Q, x, .6, .05, W, .13, .13, o, .015));
        box(Q, 0, h + .1, .05, l * 2, .24, .13, o, .018); for (const x of posts) box(Q, x, h / 2 + .3, .03, .17, h - .45, .11, o, .014);
        S(h - .62, h - .5, (x, W) => box(Q, x, h - .56, .03, W, .11, .1, o, .012)); for (let i = 0; i + 1 < posts.length; i++) { const a = posts[i], b = posts[i + 1];
        if (H.every(e => e.b < a || e.a > b)) { const y0 = .68, y1 = h - .62; for (const k of [0, 1]) rod(Q, [k ? b - .05 : a + .05, y0, .02], [(a + b) / 2, y1, .02], .055, o, 5);
        } } } }
    else { const dk = paint(L.trim, .4); if (!out) { S(0, .1, (x, W) => box(Q, x, .05, .012, W, .1, .025, paint(L.wood, .4), .004));
      if (s === 'back' || s === 'right') S(.1, h - .1, (x, W, a) => { box(Q, x, h / 2, .004, W, h - .2, .012, paint(0x3a2618, .8), .002); for (let i = 0; i < W / .105;
      i++) box(Q, a + (i + .5) * .105, h / 2, .022, .07, h - .16, .036, { ...paint(L.wood, .45), c: tint(L.wood, q, .008, .05) }, .004); });
      box(Q, 0, h - .1, .1, l * 2, .05, .2, plaster(L.wallIn), .006); box(Q, 0, h - .06, .14, l * 2 - .3, .015, .03, glow(0xffd8a4, .9 * lights0, group), .003); }
      else { S(-.3, .16, (x, W) => box(Q, x, -.06, .02, W, .4, .06, paint(L.deep, .7), .008)); box(Q, 0, h + .2, .05, l * 2, .24, .12, dk, .01);
        const at = spans(-l, l, .2, h, H, .12).sort((a, b) => b[1] - b[0] - a[1] + a[0])[0]; if (at && at[1] - at[0] > .7) { const [a, b] = at, n = Math.floor((b - a) / .11);
        for (let i = 0; i < n; i++) box(Q, a + (i + .5) * (b - a) / n, h / 2 + .1, .025, .075, h - .15, .05, { ...paint(L.wood, .5), c: tint(L.wood, q, .008, .06) }, .006); } } } }
  function panels(Q, x, W, H, o, dk) { box(Q, x, H / 2, .02, W, H, .06, o, .01); box(Q, x, .07, .05, W, .14, .1, dk, .02); box(Q, x, H, .05, W, .07, .12, o, .02);
    const n = Math.max(1, Math.round(W / .62)), k = W / n; for (let i = 0; i < n; i++) { box(Q, x - W / 2 + (i + .5) * k, H * .55, .055, k - .13, H * .66, .03, dk, .012);
    box(Q, x - W / 2 + (i + .5) * k, H * .55, .07, k - .24, H * .56, .03, o, .012); } }
  function column(Q, x, z, r, H, o) { cy(Q, x, H / 2, z, r, r * 1.06, H, o, 18); lt(Q, x, 0, z, r * 1.75, [[0, 1], [.66, .98], [.85, .9], [1.05, .5], [1, .15], [.8, 0]].reverse(),
    plaster(0xa9a39c), 16); for (const y of [.42, H - .3]) tor(Q, x, y, z, r * 1.03, .014, GOLD); }

  /* ---- doorways and leaves ---- */
  const D = doors.map((e, i) => { const X = SG(e.side, 1) * e.at, W = e.w, H = e.h, fr = L.name === 'chinese' ? paint(L.coat, .22) : L.name === 'cottage' ? paint(L.dark,
    .5) : paint(L.trim, .35); on(E, e.side, 1, g => { const z = -TH, dp = TH * 2 + (L.name === 'modern' ? .06 : .16), t = L.name === 'modern' ? .1 : .18;
    for (const s of [-1, 1]) box(E, X + s * (W / 2 + t / 2), H / 2, z, t, H, dp, fr, .02); box(E, X, H + t / 2, z, W + t * 2 + .02, t, dp + .02, fr, .025);
    box(E, X, -.1, z, W + .1, .224, dp + .06, stone(L.stone), .008); box(E, X, -.12, .42, W + .7, .2, .7, stone(L.stone), .02);
      if (L.name === 'chinese') { box(E, X, H + .215, z, W + .62, .04, dp + .07, GOLD, .012); for (let i = 0; i < 4;
        i++) { cy(E, X + (i - 1.5) * W * .23, H + .1, z + dp / 2 + .05, .07, .07, .1, paint(L.trim, .3), 6, PI / 2);
        cy(E, X + (i - 1.5) * W * .23, H + .1, z + dp / 2 + .105, .045, .045, .02, GOLD, 6, PI / 2); } for (const s of [-1, 1]) { const x = X + s * (W / 2 + .45);
        lantern(E, { x, y: H + .1, z: .42, r: .2, light: 0, group, colour: 0xff3a1a }); rod(E, [x, H + .24, .42], [x, H + .5, .1], .008, IRON); } }
      else if (L.name === 'cottage') { const y = H + .24; B.reset(); E.push(M4(X, y, .02));
        for (const s of [-1, 1]) { rod(E, [s * (W / 2 + .1), -.5, .03], [s * (W / 2 + .1), 0, .5], .035, fr, 5);
        } for (const k of [0]) { E.sheet(10, 5, (u, v) => [(u - .5) * (W + .7), .42 - v * .4 + .05 * Math.sin(v * PI), .02 + v * .68], [0, 1, .5], { t: T.TILE, c: L.roof, z: .6,
        uvf: (u, v) => [(u - .5) * (W + .7) * .42, v * .28, 3] }); E.sheet(10, 1, (u, v) => [(u - .5) * (W + .7), .02 - v * .09, .7], [0, 0, 1], fr);
        E.sheet(10, 2, (u, v) => [(u - .5) * (W + .7), .38 - v * .42, .02 + v * .67], [0, -1, 0], fr);
        if (snow) E.sheet(24, 8, (u, v) => { const n = noise(u * 7, 1, v * 3), k = smooth(1.05, .7, v + (n - .5) * .5) * smooth(0, .05, u) * smooth(1, .95, u);
        return [(u - .5) * (W + .7), .42 - v * .4 + .05 * Math.sin(v * PI) - .03 + k * (.1 + .08 * n) * snow, .02 + v * .69]; }, [0, 1, 0], SNOW); } E.pop();
        wallLamp(E, { x: X + W / 2 + .42, y: 1.75, style: L, light: 0, group }); }
      else { box(E, X, H + .34, .5, W + 1, .09, 1, paint(L.deep, .5), .01); box(E, X, H + .285, .6, W + .5, .012, .06, glow(0xffdcae, 2.4, group), .003);
        wallLamp(E, { x: X - W / 2 - .45, y: 1.7, style: L, light: 0, group }); }
      lamps.push(lampAt(E, X, H - .2, .95, { color: L.name === 'chinese' ? 0xff7a40 : 0xffb46c, i: 2.2 * lights0, range: 2.8, group }));
        if (i === 0 && p.text) sign(E, { x: X, y: L.name === 'cottage' ? H + 1.1 : H + (L.name === 'modern' ? .86 : .82), z: L.name === 'modern' ? .95 : .12, text: p.text,
        w: Math.max(1, .4 + [...p.text].length * .26), h: .42, colour: L.name === 'chinese' ? 0x174a56 : L.deep });
      for (const s of [-1, 1]) if (snow) snowOn(E, X + s * (W / 2 + .75), -.02, .35, .9, .6, .3);
        else pot(E, { x: X + s * (W / 2 + .62), z: .42, h: .8, kind: L.name === 'modern' ? 'rubber' : 'flowers', flowers: s > 0 ? 0xe0506a : 0xf4ece0, seed: s + 3 + i }); });
    const A = M0.clone().multiply(FR(e.side, 0)), X0 = SG(e.side, 0) * e.at, two = L.name === 'chinese' || W > 1.9, pivots = [];
      if (e.leaf) for (const s of two ? [-1, 1] : [1]) { const g = new THREE.Group(), lw = two ? W / 2 - .01 : W - .02, l = new Builder(), H1 = H - .05;
      A.clone().multiply(M4(X0 + s * (W / 2 + .02), 0, .11)).decompose(g.position, g.quaternion, g.scale); l.reset(M4(-s * lw / 2, H1 / 2 + .025, 0)); leafOf(l, lw, H1, s);
      const m = l.mesh({ parent: g }); m.name = `room ${use}: door ${i}`; m.userData.door = 1; world.add(g); pivots.push([g, g.quaternion.clone(), s]); meshes.push(m); }
    const pt = (z, out) => V3(X0 * 1, 0, z).applyMatrix4(A).toArray(), open = k => { for (const [g, q0,
      s] of pivots) g.quaternion.copy(q0).multiply(new THREE.Quaternion().setFromAxisAngle(_up, s * clamp(k, 0, 1) * 3.05)); }; open(e.open); const a = pt(-TH), b = pt(1);
      return { side: e.side, w: W, h: H, at: a, in: pt(1.1), out: pt(-TH * 2 - 1.3), ry: Math.atan2(-(a[2] - b[2]), a[0] - b[0]), open }; });
  function leafOf(l, W, H, s) { if (L.name === 'chinese') { box(l, 0, 0, 0, W, H, .06, paint(L.coat, .28), .015); for (const f of [-1, 1]) { const dk = paint(L.deep, .3);
    for (const k of [-1, 1]) box(l, k * (W / 2 - .05), 0, f * .034, .07, H - .06, .03, dk, .01);
    for (const y of [-H / 2 + .1, -H * .14, H / 2 - .06]) box(l, 0, y, f * .034, W - .06, .08, .03, dk, .01); for (let i = 0; i < 4; i++) for (let j = 0; j < 3;
    j++) bl(l, (i - 1.5) * W * .2, -H / 2 + .3 + j * .2, f * .04, .024, GOLD, 1, 1, .6); l.push(M4(0, H * .17, f * .035));
    for (const [k, c] of [[.6, L.coat], [.54, 0xe0b04a], [.5, L.deep], [.3, 0xe0b04a], [.25, L.coat]]) box(l, 0, 0, 0, W * k, W * k, .03 - k * .02, paint(c, .4), .004, 0, 0, PI / 4);
    l.pop(); bl(l, -s * (W / 2 - .12), -.1, f * .05, .045, GOLD, 1, 1, .5); tor(l, -s * (W / 2 - .12), -.17, f * .062, .055, .011, GOLD, 0, 0, 0, 18); } }
    else if (L.name === 'cottage') { const n = Math.round(W / .16); for (let i = 0; i < n;
      i++) box(l, ((i + .5) / n - .5) * W, 0, 0, W / n - .006, H, .055, { ...paint(L.coat, .5), c: tint(L.coat, q, .004, .025) }, .008);
      for (const f of [-1, 1]) { for (const y of [-H * .32, H * .32]) { box(l, s * W * .08, y, f * .035, W * .84, .05, .014, IRON, .003); for (let k = 0; k < 4;
      k++) bl(l, s * W * (.42 - k * .2), y, f * .043, .014, IRON); } box(l, 0, H * .17, f * .02, .3, .3, .05, paint(L.trim, .5), .01);
      box(l, 0, H * .17, f * .022, .23, .23, .056, glow(0xffb45c, timeOfDay() === 'day' ? .15 : .8, group), .002);
      for (const r of [0, PI / 2]) box(l, 0, H * .17, f * .03, .02, .24, .05, paint(L.trim, .5), .003, 0, 0, r); bl(l, -s * (W / 2 - .1), -.12, f * .06, .032, BRASS); } }
    else { box(l, 0, 0, 0, W, H, .05, paint(L.wood, .4), .008); for (const f of [-1, 1]) { for (let i = 0; i < 9;
      i++) box(l, 0, (i / 8 - .5) * (H - .2), f * .027, W - .1, .012, .004, paint(0x5a3a20, .6), .001); cy(l, -s * (W / 2 - .12), 0, f * .07, .015, .015, .8, STEEL, 10);
      for (const y of [-.36, .36]) cy(l, -s * (W / 2 - .12), y, f * .045, .009, .009, .05, STEEL, 6, PI / 2); } } }

  /* ---- floor, ceiling ---- */
  const kind = need('floor', p.floor || (L.name === 'modern' && U_.floor === 'stone' ? 'tiles' : U_.floor), ['boards', 'stone', 'tiles']); B.reset(M0.clone());
    if (kind === 'stone') { B.push(M4(0, 0, 0, 0, 0, 0, 2.6)); B.add(new THREE.BoxGeometry(w / 2.6, .1, d / 2.6), M4(0, -.05 + .002, 0),
    stone(L.name === 'chinese' ? L.floor : 0x9a8c78)); B.pop(); }
  else if (kind === 'tiles') { const s = .5, nx = Math.ceil(w / s), nz = Math.ceil(d / s), a = L.name === 'modern' ? [0xbdb6aa, 0xb3ab9e] : [0xd8c8a8, 0x8a4a36];
    box(B, 0, -.06, 0, w, .1, d, paint(0x6a6258, .8), .002); for (let i = 0; i < nx; i++) for (let j = 0; j < nz;
    j++) box(B, (i + .5) * w / nx - w / 2, -.02, (j + .5) * d / nz - d / 2, w / nx - .012, .05, d / nz - .012, paint(tint(a[(i + j) % 2], q, .004, .02), .16), .005); }
  else { box(B, 0, -.09, 0, w, .06, d, paint(0x1c100a, .9), .002); const n = Math.round(d / .37), k = d / n, c0 = L.floor === 0x8d8478 ? 0x7d5230 : L.floor; for (let j = 0; j < n;
    j++) for (let x = -w / 2 - (j % 3) * .9, i = 0; x < w / 2; i++) { const l = 2 + .9 * hash(j * 9 + i + p.seed), a = Math.max(-w / 2, x), b = Math.min(w / 2, x + l); x += l;
    if (b - a > .05) beam(B, (a + b) / 2, -.032, -d / 2 + (j + .5) * k, b - a - .01, .075, k - .01, 'x', paint(new THREE.Color(c0).offsetHSL(q.R(-.012, .012), q.R(-.05, .04), q.R(-.045,
    .035)), .24), .007); } }
  if (L.name === 'modern') { box(B, 0, h + .05, 0, w, .1, d, plaster(0xeae4d8), .002); for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1;
    j += 2) { cy(B, i * w * .3, h - .01, j * d * .32, .06, .06, .03, paint(L.deep), 14);
    disc(B, i * w * .3, h - .027, j * d * .32, .045, glow(0xffe4bc, 3 * lights0, group), 14, PI / 2); } }
  else { box(B, 0, h + .05, 0, w, .1, d, paint(L.name === 'chinese' ? 0x4a2a18 : 0xb99a72, .6), .004);
    const dk = paint(L.dark, .5), wd = paint(L.name === 'chinese' ? L.wood : L.dark, .5), n = Math.max(2, Math.round(w / 1.6)); for (let i = 0; i < n;
    i++) { const x = ((i + .5) / n - .5) * w; if (L.name === 'chinese' && use !== 'kitchen') { beam(B, x, h - .16, 0, d - .1, .3, .24, 'z', paint(L.trim, .35), .04);
    beam(B, x, h - .33, 0, d - .1, .04, .26, 'z', GOLD, .01); for (let k = -Math.floor(d / 2 / .95); k <= d / 2 / .95;
    k++) { box(B, x, h - .16, k * .92, .26, .25, .3, paint(k % 2 ? 0xa3181c : 0x1f4a80, .35), .03);
    for (const s of [-1, 1]) { tor(B, x + s * .134, h - .16, k * .92, .075, .012, GOLD, 0, PI / 2, 0, 14); bl(B, x + s * .134, h - .16, k * .92, .03, GOLD, .5, 1, 1);
    } } } else beam(B, x, h - .12, 0, d - .1, .24, .22, 'z', wd, .03); } for (let z = -d / 2 + .3; z < d / 2 - .1; z += .6) beam(B, 0, h - .02, z, w - .1, .1, .1, 'x', dk, .012); }

  /* ---- furniture ---- */
  const pointIn = v => { const r = V3(...v).applyMatrix4(M0.clone().invert()); return [r.x, r.z]; }, mid = [0, 0]; let way = p.way?.map(v => v.length > 2 ? [v[0], v[2]] : v);
    if (!way) { const P = D.map((e, i) => [pointIn(e.at), pointIn(e.in)]); if (P.length === 1) way = [P[0][0], P[0][1]]; else { way = [P[0][0], P[0][1]]; for (let i = 1; i < P.length;
    i++) { way.push(P[i][1], P[i][0]); if (i < P.length - 1) way.push(P[i][1]); } } }
  const used = [], tops = { left: [], right: [], back: [], front: [] }, tables = [], seats = [], keep = .7, hit = (a, x0, x1, z0,
    z1) => used.some(u => x0 < u[1] - .01 && x1 > u[0] + .01 && z0 < u[3] - .01 && z1 > u[2] + .01);
  const foot = (s, x, W, dep) => { const m = FR(s, 0), a = V3(x - W / 2, 0, 0).applyMatrix4(m), b = V3(x + W / 2, 0, dep).applyMatrix4(m);
    return [Math.min(a.x, b.x), Math.max(a.x, b.x), Math.min(a.z, b.z), Math.max(a.z, b.z)]; }, room_ = (f, gap = keep) => { for (let i = 0; i <= 6; i++) for (let j = 0; j <= 6;
    j++) if (segDist(mix(f[0], f[1], i / 6), mix(f[2], f[3], j / 6), way) < gap) return false;
    return !hit(0, ...f) && f[0] > -w / 2 - .01 && f[1] < w / 2 + .01 && f[2] > -d / 2 - .01 && f[3] < d / 2 + .01; };
  const blocked = s => ops(s, 0).map(e => { if (!e.door) return e; const lw = !e.door.leaf ? 0 : L.name === 'chinese' || e.door.w > 1.9 ? e.door.w / 2 : e.door.w, both = lw < e.door.w;
    return { ...e, a: e.a - .1 - (both ? lw : 0), b: e.b + .1 + lw }; }), fits = (s, x, W, H, dep) => { const l = len(s) / 2;
    return x - W / 2 > -l + .04 && x + W / 2 < l - .04 && blocked(s).every(e => x + W / 2 < e.a || x - W / 2 > e.b || e.y0 > H) && room_(foot(s, x, W, dep)); };
  const putAt = (s, x, name) => { const [W, dep, H, f] = PIECES[name]; on(C, s, 0, () => { C.push(M4(x, 0, L.name === 'chinese' ? .15 : .06)); f(C, L, q, U_, group, h); C.pop(); });
    used.push(foot(s, x, W, dep)); tops[s].push([x - W / 2, x + W / 2, H]); };
  if (p.furnish) { const count = {}; for (const name of U_.must) { const [W, dep, H] = PIECES[name]; let best = null; for (const s of SIDES) for (let x = -len(s) / 2; x <= len(s) / 2;
    x += .1) if (fits(s, x, W, H, dep)) { const f = foot(s, x, W, dep), c = segDist((f[0] + f[1]) / 2, (f[2] + f[3]) / 2, way), v = Math.min(c,
    3.2) - .16 * Math.abs(x) + (isX(s) ? .1 : .4); if (!best || v > best[0]) best = [v, s, x]; } if (best) { putAt(best[1], best[2], name); count[name] = 1; } }
    const Q = [...U_.wall]; for (const s of ['back', 'right', 'front', 'left']) { let x = -len(s) / 2 + .06, guard = 0;
      while (x < len(s) / 2 - .3 && guard++ < 400) { const i = Q.findIndex(n => (count[n] ?? 0) < (/bookcase|counter|goods|plant|armchair/.test(n) ? 3 : 1) && fits(s,
      x + PIECES[n][0] / 2, PIECES[n][0], PIECES[n][2], PIECES[n][1])); if (i >= 0) { const n = Q.splice(i, 1)[0]; Q.push(n); count[n] = (count[n] ?? 0) + 1;
      putAt(s, x + PIECES[n][0] / 2, n); x += PIECES[n][0] + q.R(.03, .12); continue; }
      const k = q.n(FILL.length), f = FILL[k]; if (q.r() < .5 && fits(s, x + f[0] / 2, f[0], .7, .5)) { on(C, s, 0, () => { C.push(M4(x + f[0] / 2, 0, .06)); f[1](C, q, L); C.pop(); });
        used.push(foot(s, x + f[0] / 2, f[0], .5)); tops[s].push([x, x + f[0], .7]); x += f[0] + .05; } else x += .1; } } }
  /* the middle: the widest free place away from the way */
  let C0 = [0, 0], free = 0; if (U_.centre || !p.furnish) for (let x = -w / 2 + .6; x < w / 2 - .5; x += .12) for (let z = -d / 2 + .6; z < d / 2 - .5;
    z += .12) { let r = Math.min(segDist(x, z, way) - .66, w / 2 - Math.abs(x) - .1, d / 2 - Math.abs(z) - .1);
    for (const u of used) r = Math.min(r, Math.hypot(Math.max(u[0] - x, 0, x - u[1]), Math.max(u[2] - z, 0, z - u[3]))); r -= Math.abs(x) * .04; if (r > free) { free = r; C0 = [x, z];
    } }
  const [cx, cz] = C0, base = M0.clone().multiply(M4(cx, 0, cz)); let topY = 0; if (p.furnish && U_.centre && free > .5) { C.reset(base.clone());
    const st = { style: L }, seat = L.name === 'chinese' ? 'stool' : 'chair', turn = q.R(0, 6); let t = null, rr = 0;
    if (['round', 'low'].includes(U_.centre)) { const low = U_.centre === 'low'; rr = clamp(free - (low ? .3 : .52), .42, low ? .6 : 1.5);
      const n = Math.max(3, Math.floor(TAU * (rr + .26) / .68)), at_ = low ? [] : [...Array(n)].map((_, i) => turn + i / n * TAU);
      t = table(C, { r: rr, h: low ? .46 : .74, at: use === 'study' ? at_.slice(0, 2) : at_, seat, ...st }); if (low) for (let i = 0; i < 6;
      i++) { const a = turn + i * TAU / 6, x = Math.cos(a) * (rr + .62), z = Math.sin(a) * (rr + .62);
      if (room_([cx + x - .4, cx + x + .4, cz + z - .4, cz + z + .4], .6)) { if (i % 2) stool(C, { x: x * .82, z: z * .82, ...st }); else { C.push(M4(x, 0, z, 0, -PI / 2 - a, 0));
      armchair(C, { z: -.3, ...st, colour: i ? L.cloth : L.cloth3 }); C.pop(); } } } }
    else if (['worktable', 'display'].includes(U_.centre)) { let W = 1.1, dd = .72;
      const ok = (W, dd) => room_([cx - W / 2 - .06, cx + W / 2 + .06, cz - dd / 2 - .06, cz + dd / 2 + .06], .68); for (let k = 0; k < 14;
      k++) { if (dd < 1.2 && ok(W, dd + .1)) dd += .1; if (W < 2.5 && ok(W + .12, dd)) W += .12; } t = table(C, { w: W, d: dd, h: .8, ...st }); rr = Math.min(W, dd) / 2;
      C.push(M4(-W * .25, .19, 0)); basket(C, { r: .2, h: .22, fill: 'cabbage' }); C.pop(); basket(C, { x: W * .22, y: .19, r: .2, h: .2, fill: 'apple' });
      for (const k of [-1, 1]) { const z = k * (dd / 2 + .24); if (room_([cx - .22, cx + .22, cz + z - .2, cz + z + .2], .62)) stool(C, { z, x: k * W * .2, ...st });
      } used.push([cx - W / 2, cx + W / 2, cz - dd / 2, cz + dd / 2]); }
    if (U_.centre !== 'worktable' && U_.centre !== 'display') { const rg = Math.min(free + .55, rr + 1.05);
      rug(C, U_.centre === 'rug' ? { w: Math.min(2.4, free * 2.4), d: Math.min(1.7, free * 1.6), colours: [L.cloth2, L.deep, L.trim === 0x23272b ? 0xd8c8a4 : L.cloth3] } : { r: rg,
      colours: L.name === 'chinese' ? undefined : [L.cloth2, L.name === 'modern' ? L.cloth3 : L.cloth, L.name === 'modern' ? 0xe6dcc4 : 0xe0c890] }); }
    if (t) { topY = t.on[0].y; tables.push(t); seats.push(...t.seats); dress(C, t, { theme: U_.table, seed: p.seed * 7 });
      if (['feast', 'kitchen', 'tea'].includes(U_.table)) steam(C, 0, topY + .3, 0, { size: .26, rise: .8, group, gain: .1 }); } used.push([cx - rr, cx + rr, cz - rr, cz + rr]); }

  /* ---- lamps: one over the middle, sconces far from each other, small pools of warm light ---- */
  const lk_ = p.lamp || { chinese: use === 'kitchen' ? 'shade' : 'palace', cottage: ['dining', 'living'].includes(use) ? 'candles' : 'shade', modern: ['kitchen', 'workshop',
    'shop'].includes(use) ? 'bulbs' : 'paper' }[L.name], ly = Math.max(lk_ === 'palace' ? 2.5 : 2.36, Math.min(h - .7, 2.55)), P0 = new Builder();
    P0.reset(base.clone().multiply(M4(0, h - .06, 0))); pendant(P0, { kind: lk_, drop: h - .06 - ly, group, light: 0, r: lk_ === 'paper' ? .4 : lk_ === 'palace' ? .36 : .34 });
    done(P0, 'lamp', { cast: false });
  { const a = V3(cx * .85, ly - .2, cz * .85).applyMatrix4(M0), b = V3(cx * .6, 0, cz * .6).applyMatrix4(M0);
    zone({ inv: M0.clone().invert(), w, d, at: a.toArray(), to: b.toArray(), color: L.lampLight, i: 25 * lights0, angle: 1.26, dist: Math.max(w, d) * 1.5, group });
    lamps.push(lamp(a.x, a.y - .5, a.z, { color: L.lampLight, i: 1.4 * lights0, range: 3, group, pri: 1.4 })); }
  const cand = SIDES.flatMap(s => { const out = []; for (let x = -len(s) / 2 + .3; x < len(s) / 2 - .25;
    x += .2) if (blocked(s).every(e => x + .2 < e.a || x - .2 > e.b || e.y0 > 2.2) && tops[s].every(e => x + .15 < e[0] || x - .15 > e[1] || e[2] < 1.4)) { const v = V3(x, 1.85,
    .3).applyMatrix4(FR(s, 0)); out.push({ s, x, v }); } return out; }), sconces = []; const nS = Math.round(clamp(w * d / 10, 3, 7)); for (let i = 0; i < nS && cand.length;
    i++) { let best = null; for (const c of cand) { const m = sconces.length ? Math.min(...sconces.map(e => e.v.distanceTo(c.v))) : 5 - c.v.length() * .1 + c.v.x * .3;
    if (!best || m > best[0]) best = [m, c]; } if (best[0] < 1.3) break; sconces.push(best[1]); }
  for (const c of sconces) on(C, c.s, 0, () => { wallLamp(C, { x: c.x, y: 1.86, z: L.name === 'modern' ? .03 : .02, style: L, group, light: 0 });
    lamps.push(lampAt(C, c.x, 1.98, .5, { color: L.lampLight, i: 1.55 * lights0, range: 2.7, group, pri: 1.2 })); }); lamps.forEach(l => { l.i *= 1; });

  /* ---- what hangs on the walls and stands on the sills ---- */
  const anchors = []; for (const s of SIDES) { const l = len(s) / 2, bad = [...blocked(s).filter(e => e.y1 > 1.35).map(e => [e.a - (e.win ? .22 : 0), e.b + (e.win ? .22 : 0)]),
    ...tops[s].filter(e => e[2] > 1.3).map(e => [e[0], e[1]]), ...sconces.filter(c => c.s === s).map(c => [c.x - .14, c.x + .14])]; let S = [[-l + .12, l - .12]];
    for (const [a, b] of bad) S = S.flatMap(([x, y]) => b <= x || a >= y ? [[x, y]] : [[x, a], [b, y]].filter(e => e[1] - e[0] > .3));
    for (const [a, b] of S) { const W = b - a, x = (a + b) / 2; if (W < .36) continue; const v = V3(x, 1.8, .03).applyMatrix4(M0.clone().multiply(FR(s, 0)));
    anchors.push({ at: v.toArray(), ry: p.ry + { left: PI / 2, right: -PI / 2, back: 0, front: PI }[s], w: W, side: s });
      if (!p.furnish || use === 'empty') continue; const low = tops[s].filter(e => e[0] < b && e[1] > a).some(e => e[2] > 1.05) ? 1.55 : 1.42, k = anchors.length + p.seed,
        homely = !['kitchen', 'shop', 'workshop'].includes(use), z = L.name === 'modern' && (s === 'back' || s === 'right') ? .045 : .01;
        on(C, s, 0, () => { if (W > .75 && (homely ? k % 2 === 0 : k % 4 !== 3)) { const ww = Math.min(W - .1, 1.9), sh = shelf(C, { x, y: low, z, w: ww, d: .26, rows: h > 3 ? 2 : 1,
        gap: .46, style: L }); dress(C, sh, { theme: U_.theme === 'living' && k % 4 === 0 ? 'library' : U_.theme, seed: k * 3 });
        if (W - ww > .7) for (const e of [-1, 1]) picture(C, { x: x + e * (ww / 2 + (W - ww) / 4), y: 2, z, w: Math.min(.5, (W - ww) / 2 - .15), h: .5, seed: k + e }); }
        else if (W > .75 && !homely) { const o_ = use === 'workshop'; cy(C, x, 2.05, .06, .012, .012, Math.min(W - .1, 1.6), IRON, 6, 0, 0, PI / 2);
          const n = Math.floor(Math.min(W - .1, 1.6) / .24); for (let i = 0; i < n; i++) { const X = x + (i - (n - 1) / 2) * .24, r = .07 + .05 * hash(i + k);
          if (o_) { C.push(M4(X, 1.78, .07, PI / 2, 0, PI / 2)); tool(C, { kind: ['hammer', 'saw', 'wrench'][i % 3], L: .3 }); C.pop();
          } else if (i % 3 === 2) drying(C, { x: X, y: 2.03, z: .09, of: ['herbs', 'garlic', 'onion', 'chilli'][(i + k) % 4], L: .4 });
          else { cy(C, X, 1.72, .06, r, r * .9, .05, i % 2 ? IRON : COPPER, 20, PI / 2); box(C, X, 1.72 + r + .1, .06, .022, .22, .015, paint(L.wood), .005); } } }
        else { const n = Math.max(1, Math.floor(W / .72)), big = W > 1.1; for (let i = 0; i < n; i++) { const X = x + (i - (n - 1) / 2) * .7;
          if (i === 1 && k % 3 === 0) clock(C, { x: X, y: 1.95, z, wall: true, h: .4, hour: 8, minute: 50, colour: L.wood });
          else { picture(C, { x: X, y: 1.98 + (big ? .12 * (i % 2 ? -1 : 1) : 0), z, w: Math.min(W - .08, q.R(.42, .6)), h: q.R(.42, .62), seed: k * 5 + i, colour: q.pick([L.wood,
          L.dark, 0xb98a3c]) }); } } } }); } }
  if (p.furnish) for (const [s, x, y, W] of ledge) on(C, s, 0, () => { for (const e of W > 1 ? [-1, 1] : [q.pick([-1, 1])]) if (q.r() < .85) ITEMS[q.pick(['herb', 'herb', 'jar',
    'bottles', 'candle', 'cup', 'vase'])][2](C, x + e * W * q.R(.2, .34), y, .12, q.R(0, 6), q); });
  if (p.furnish && U_.hang && free > .5) { C.reset(base.clone()); const y = h - .5, W = Math.min(free * 2 + .3, 2.6), z = -Math.min(.35, free * .4);
    beam(C, 0, y, z, W, .05, .05, 'x', bark(0x8a6238), .015); for (const e of [-1, 1]) rod(C, [e * W * .45, y, z], [e * W * .45, h, z], .008, STRAW, 4); const n = Math.floor(W / .24);
    for (let i = 0; i < n; i++) { const x = (i - (n - 1) / 2) * .24; if (Math.abs(x) < .3) continue;
    if (U_.hang === 'drying') drying(C, { x, y: y - .02, z, of: ['corn', 'garlic', 'chilli', 'sausage', 'herbs', 'onion'][(i * 5 + p.seed) % 6], L: .36 + .12 * hash(i) });
    else { rod(C, [x, y, z], [x, y - .25, z], .005, IRON, 4); C.push(M4(x, y - .42, z, 0, 0, PI / 2)); tool(C, { kind: ['saw', 'hammer', 'wrench'][i % 3], L: .32 }); C.pop(); } } }
  C.reset(); B.reset(); E.reset();

  /* ---- the roof ---- */
  if (p.roof) { E.reset(M0.clone()); const W = w + TH * 4, Dd = d + TH * 4; if (L.name === 'chinese') { E.push(M4(0, 0, 0)); const over = .72, l = Dd * .33;
    curved(E, [[-.06, l], [.06, l], [.06, -l], [-.06, -l]], rect(W + over * 2, Dd + over * 2), h + .3, 2 + w * .05, { tile: L.roof, snow, bulbs: time === 'day' ? 0 : 1, group, lift: .2,
    k: 3.5 }); E.push(M4(0, 0, 0, 0, PI / 2, 0)); spine(E, l * 2, h + .3 + 2 + w * .05, L.roof, snow, 3.4); E.pop(); E.pop(); } else if (L.name === 'cottage') { const H = Dd * .46;
    gable(E, { y: h + .36, w: W, d: Dd, h: H, over: .5, L, snow, walls: L.wallOut, seed: p.seed }); box(E, w * .24, h + H * .8, -d * .22, .75, H * 1.15, .62, stone(L.brick), .02);
    box(E, w * .24, h + H * 1.38, -d * .22, .9, .12, .78, stone(L.stone), .02); for (const s of [-1, 1]) cy(E, w * .24 + s * .17, h + H * 1.38 + .18, -d * .22, .09, .11, .26,
    paint(0xb8643a, .8), 12); if (snow) snowOn(E, w * .24, h + H * 1.38 + .06, -d * .22, .9, .78, .12);
    steam(E, w * .24, h + H * 1.38 + .35, -d * .22, { size: .6, rise: 2.8, n: 9, gain: .1, color: 0xb8b4c0, group });
    for (const s of [-1, 1]) { E.push(M4(s * (W / 2), 0, 0, 0, s * PI / 2, 0)); paneOut(E, 0, h + .2 + H * .36, .8, .7, q, { L, group, snow, time, flowers: false }); E.pop(); } }
    else { box(E, 0, h + .32, 0, W + .9, .16, Dd + .9, plaster(0xd8d2c6), .02); box(E, 0, h + .235, 0, W + .8, .03, Dd + .8, paint(L.wood, .5), .006);
      box(E, 0, h + .37, 0, W + .96, .12, Dd + .96, paint(L.deep, .5), .015); box(E, w * .2, h + .85, -d * .12, w * .4, .9, d * .5, paint(L.deep, .6), .02); const rq = dice(5);
      E.push(M4(w * .2, 0, -d * .12 + d * .25)); paneOut(E, 0, h + .88, w * .34, .55, rq, { L, group, time, snow }); E.pop(); for (let i = 0; i < 3;
      i++) planter(E, { x: -W * .34 + i * 1.25, y: h + .42, z: Dd * .4, w: 1.1, of: 'hedge', style: L, snow, seed: i });
      if (snow) { snowOn(E, -w * .2, h + .42, 0, W * .55, Dd * .85, .16); snowOn(E, w * .2, h + 1.3, -d * .12, w * .4, d * .5, .16); } } }

  done(B, 'inside'); done(E, 'outside'); if (C.i.length) done(C, 'furniture'); if (night.i.length) { const g = new THREE.BufferGeometry();
    for (const [n, a] of [['position', night.p], ['normal', night.n], ['aV', night.v]]) g.setAttribute(n, new THREE.Float32BufferAttribute(a, 3)); g.setIndex(night.i);
    const m = mesh(g, outlook, world, false, false); m.name = 'window view'; m.userData.ghost = 1; meshes.push(m);
    } if (glass.i.length) { const m = glass.mesh({ mat: glassMat, cast: false, receive: false }); m.name = 'window glass'; m.renderOrder = 4; m.userData.ghost = 1; meshes.push(m); }
  const wp = (x, z) => V3(x, 0, z).applyMatrix4(M0).toArray(), cs = [[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]].map(c => wp(...c)), xs = cs.map(c => c[0]),
    zs = cs.map(c => c[2]), inv = M0.clone().invert();
  return { style: L.name, use, group, w, d, h, x: p.x, z: p.z, ry: p.ry, doors: D, way: way.map(v => wp(...v)), inside: { min: [Math.min(...xs), 0, Math.min(...zs)],
    max: [Math.max(...xs), h, Math.max(...zs)] }, has: (v, m = 0) => { const r = V3(v[0], 0, v[2] ?? v[1]).applyMatrix4(inv);
    return Math.abs(r.x) < w / 2 + m && Math.abs(r.z) < d / 2 + m; }, m: (x = 0, y = 0, z = 0, ry = 0) => M0.clone().multiply(M4(x, y, z, 0, ry, 0)), middle: wp(cx, cz), anchors,
    tables, seats, lamps, meshes };
}

/* ==================== house(): solid buildings for a street or the distance ==================== */
const big = (B, k, f) => { B.push(M4(0, 0, 0, 0, 0, 0, k)); f(1 / k); B.pop(); };
const HOUSE = { style: 'cottage', B: null, x: 0, y: 0, z: 0, ry: 0, w: 0, d: 0, floors: 0, snow: 0, group: 0, seed: 1, light: 1, text: '', shop: null, detail: 1, wall: 0, coat: 0,
  smoke: true };
/* house({...}) or house('cottage', {...}): looks along +z, middle of its ground plan at x, z. style 'cottage' | 'chinese' | 'modern'; w, d, floors (0 = chosen by seed);
   snow 0..1; shop: true = big shop window and awning; text: its sign; detail 1 | 0 (0 = for the distance: 1-2k triangles); wall, coat: colours of wall and doors; smoke;
   B: a Builder to collect many houses in one mesh (else it makes its own); light: lamp at the door. Returns { w, d, h, door: [x, y, z], m } */
export function house(style, o) {
  if (typeof style === 'object' && !o) { o = style; style = o.style; } for (const k in o ?? {}) need('house option', k, HOUSE);
    const p = { ...HOUSE, ...o, style: style ?? 'cottage' }, q = dice(p.seed * 3.7 + 1), L0 = lookOf(p.style), { snow, group } = p, day = timeOfDay() === 'day', own = !p.B,
    B = p.B ?? new Builder(), from = B.p.length, tri = B.i.length;
  const tone = { cottage: [0xe9dcc0, 0xf0e8d8, 0xe0b98a, 0xd8c8b0, 0xc9d0c4, 0xe8c8a8], chinese: [0xcdb79a, 0xe9e4da, 0xb88f68, 0xd8cdb8, 0xc9a679], modern: [0xe8e4dc, 0xd8d2c8,
    0xb8b4ae, 0xf0ece4, 0xa8553a] }[L0.name], coats = { cottage: [0x2f5f66, 0x7a2a22, 0x3a5a86, 0x4a6a3a, 0xb8782a, 0x5a3a5a], chinese: [0xa3161a, 0x8a1c18, 0x6a2418],
    modern: [0xa8703a, 0x6a4a30, 0x3a4a52, 0x8a3a2a] }[L0.name], L = { ...L0, wallOut: p.wall || q.pick(tone), coat: p.coat || (L0.name === 'chinese' ? L0.coat : q.pick(coats)) };
  const shop = p.shop ?? (!!p.text || false), F = p.floors || (L.name === 'chinese' ? 1 + q.n(2) : L.name === 'cottage' ? 2 : 2 + (q.r() < .3 ? 1 : 0)), w = p.w || q.R(4.4, 6),
    d = p.d || q.R(3.8, 4.8); B.stack.push(B.M.clone()); B.M = B.M.clone().multiply(M4(p.x, p.y, p.z, 0, p.ry, 0)); const M = B.M.clone(); let H = 0;
  if (!p.detail) H = farHouse(B, L, w, d, F, q, p); else H = { cottage: cottageHouse, chinese: chineseHouse, modern: modernHouse }[L.name](B, L, w, d, F, q, { ...p, shop, day });
  const door = B.at(0, 0, d / 2 + 1.2), v = B.at(q.R(-.5, .5), 1.9, d / 2 + .9); if (p.detail && p.light) lamp(v.x, v.y, v.z,
    { color: L.name === 'chinese' ? 0xff7a40 : L.name === 'modern' ? 0xffe0b8 : 0xffb060, i: 1.7 * p.light * (day ? .25 : 1), range: 3.4, group, pri: .9 }); B.pop();
  const a = [1e9, 1e9, 1e9], b = [-1e9, -1e9, -1e9]; for (let i = from; i < B.p.length; i += 3) for (let k = 0; k < 3; k++) { a[k] = Math.min(a[k], B.p[i + k]);
    b[k] = Math.max(b[k], B.p[i + k]); } DRAWN.push({ name: `${L.name} house`, a, b, n: (B.i.length - tri) / 3 }); if (own) B.mesh().name = 'house';
    return { w, d, h: H, door: door.toArray(), m: M };
}
/* rows of lit panes for a house far away */
function farHouse(B, L, w, d, F, q, p) { const h = F * 2.5 + .2, lit = { night: 1, dusk: .8, day: .15 }[timeOfDay()];
  B.add(CUBE, M4(0, h / 2 - .3, 0, 0, 0, 0, w, h + .6, d), plaster(L.wallOut)); const g = (x, y, z, ry, W, H) => { if (q.r() < .8) B.add(plane(W, H), M4(x, y, z, 0, ry, 0),
  L.name === 'chinese' ? { t: T.WINDOW, id: p.group, c: 0xffa850, z: .2, w: lit, uv: W / H } : glow(q.pick([0xffa850, 0xffc070, 0xff8a40]), lit * q.R(.5, 1), p.group)); };
  const ww = L.name === 'modern' ? 1.5 : .8, wh = L.name === 'modern' ? 1.5 : 1.1; for (let f = 0; f < F;
    f++) for (const s of [-1, 1]) { const n = Math.max(1, Math.floor(w / (ww + .9))); for (let i = 0; i < n; i++) { const x = ((i + .5) / n - .5) * w;
    g(x, f * 2.5 + 1.5, s * (d / 2 + .02), s > 0 ? 0 : PI, ww, wh); if (L.name === 'cottage') for (const e of [-1, 1]) B.add(CUBE, M4(x + e * (ww / 2 + .16), f * 2.5 + 1.5,
    s * (d / 2 + .02), 0, 0, 0, .28, wh, .05), paint(L.coat)); } g(s * (w / 2 + .02), f * 2.5 + 1.5, 0, s * PI / 2, ww, wh); }
  if (L.name === 'modern') { B.add(CUBE, M4(0, h + .06, 0, 0, 0, 0, w + .5, .24, d + .5), paint(L.deep)); if (p.snow) snowOn(B, 0, h + .18, 0, w + .4, d + .4, .2); return h + .3;
    } const H = d * (L.name === 'chinese' ? .4 : .52), e = .45, rise = v => L.name === 'chinese' ? Math.pow(Math.max(0, 1 - v), 1.45) : 1 - v;
    if (L.name === 'cottage') { B.add(CUBE, M4(0, h - .05, 0, 0, 0, 0, w + .06, .16, d + .06), paint(L.dark)); for (const s of [-1, 1]) for (let i = 0; i < 4;
    i++) B.add(CUBE, M4((i / 3 - .5) * (w - .1), h / 2, s * d / 2, 0, 0, 0, .14, h, .06), paint(L.dark)); }
  for (const s of [-1, 1]) { const f = (u, v, up = 0) => [(u - .5) * (w + .6), h + H * rise(v) - .1 + up + (L.name === 'chinese' ? .3 * Math.pow(Math.abs(2 * u - 1), 6) * v * v : 0),
    s * v * (d / 2 + e)]; B.sheet(10, 4, (u, v) => f(u, v), [0, 1, s * .5], { t: T.TILE, c: L.roof, z: .5, uvf: (u, v) => [(u - .5) * w * .3, v * d * .2, p.seed] });
    B.sheet(10, 1, (u, v) => f(u, 1, -.13 * v), [0, 0, s], paint(L.dark)); if (p.snow) B.sheet(20, 7, (u, v) => { const n = noise(u * w * .9 + p.seed, 1, v * 3 + p.seed),
    k = smooth(1.03, .7, v + (n - .5) * .5 + (1 - p.snow) * .4) * smooth(0, .04, u) * smooth(1, .96, u); return f(u, v * 1.01, -.05 + k * (.16 + .14 * n)); }, [0, 1, s * .5], SNOW);
    const t = new THREE.BufferGeometry(); t.setAttribute('position', new THREE.Float32BufferAttribute([-d / 2, 0, 0, d / 2, 0, 0, 0, H - .12, 0], 3));
      t.setAttribute('normal', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1], 3)); B.add(t, M4(s * w / 2, h - .02, 0, 0, s * PI / 2, 0), plaster(L.wallOut)); }
  B.add(CUBE, M4(w * .28, h + H * .75, -d * .15, 0, 0, 0, .6, H, .5), stone(L.brick)); if (p.snow) snowOn(B, w * .28, h + H * 1.25, -d * .15, .62, .52, .12); return h + H; }
const wall_ = (B, L, w, h, d, y, c = L.wallOut) => B.add(CUBE, M4(0, y + h / 2, 0, 0, 0, 0, w, h, d), plaster(c)), side = (B, w, d, k,
  f) => { B.push(M4(k % 2 ? (k === 1 ? w / 2 : -w / 2) : 0, 0, k === 0 ? d / 2 : k === 2 ? -d / 2 : 0, 0, [0, PI / 2, PI, -PI / 2][k], 0)); f(k % 2 ? d : w); B.pop(); };
/* the door of a house: leaf, frame, step; face of the wall at z = 0 */
function houseDoor(B, L, x, w, h, group, snow) { B.push(M4(x, 0, 0)); const fr = paint(L.name === 'modern' ? L.trim : L.name === 'chinese' ? L.deep : L.dark, .4), c = paint(L.coat, .3);
  for (const s of [-1, 1]) box(B, s * (w / 2 + .07), h / 2, .03, .15, h, .16, fr, .015); box(B, 0, h + .07, .03, w + .3, .16, .18, fr, .02);
  box(B, 0, -.09, .3, w + .7, .2, .7, stone(L.stone), .02); if (snow) for (const s of [-1, 1]) snowOn(B, s * (w / 2 + .12), .01, .32, .5, .6, .16);
  if (L.name === 'chinese') for (const s of [-1, 1]) { box(B, s * w / 4, h / 2, .02, w / 2 - .01, h, .06, c, .012); for (let i = 0; i < 3; i++) for (let j = 0; j < 4;
    j++) bl(B, s * w / 4 + (i - 1) * w * .13, h * .16 + j * h * .11, .055, .028, GOLD, 1, 1, .6, 0, 0, 0, 6); box(B, s * w / 4, h * .74, .05, w * .34, h * .3, .02, paint(L.deep), .008);
    bl(B, s * .1, h * .47, .07, .04, GOLD, 1, 1, .6); tor(B, s * .1, h * .42, .075, .055, .01, GOLD, 0, 0, 0, 14); }
  else if (L.name === 'cottage') { const n = 6; for (let i = 0; i < n; i++) box(B, ((i + .5) / n - .5) * w, h / 2, .02, w / n - .008, h, .06, { ...c,
    c: new THREE.Color(L.coat).offsetHSL(0, 0, .02 * Math.sin(i * 5)) }, .01); box(B, 0, h * .72, .03, w * .4, h * .2, .07, fr, .01);
    litPaneFlat(B, 0, h * .72, .07, w * .33, h * .165, group); for (const y of [.2, .52]) box(B, 0, h * y, .056, w * .9, .05, .012, IRON, .003);
    tor(B, 0, h * .56, .075, .045, .01, BRASS, 0, 0, 0, 14); bl(B, w * .4, h * .46, .08, .03, BRASS);
    if (!snow) B.push(M4(0, 0, .42)), box(B, 0, .02, 0, w * .8, .02, .36, cloth(0x8a6a3a), .004), B.pop(); }
  else { box(B, 0, h / 2, .02, w, h, .05, c, .008); for (let i = 0; i < 6; i++) box(B, 0, h * (i + .5) / 6, .047, w - .16, .012, .004, paint(0x2a1a10), .001);
    cy(B, w * .38, h * .5, .1, .014, .014, h * .5, STEEL, 8); litPaneFlat(B, -w * .5 - .3, h * .5, .02, .3, h * .92, group); } B.pop(); }
const litPaneFlat = (B, x, y, z, w, h, group) => B.add(plane(w, h), M4(x, y, z), glow(0xffb060, { night: .9, dusk: .7, day: .12 }[timeOfDay()], group));
/* a shop window with goods behind the glass, awning and sign */
function shopFront(B, L, x, w, q, p) { const { snow, group, text: str } = p, lit = { night: 1, dusk: .8, day: .3 }[timeOfDay()], h = 1.45, y0 = .62; B.push(M4(x, 0, 0));
  const fr = paint(L.coat, .35); box(B, 0, y0 / 2, .06, w + .2, y0, .16, fr, .015); for (let i = 0; i < 3;
  i++) box(B, (i - 1) * w / 3, y0 / 2, .145, w / 3 - .14, y0 - .2, .02, paint(new THREE.Color(L.coat).multiplyScalar(.7)), .006); box(B, 0, y0 + .01, .14, w + .34, .06, .36, fr, .015);
  const from = B.c.length / 3, nx = 12, ny = 8, c = new THREE.Color(0xffb060); B.sheet(nx, ny, (u, v) => [(u - .5) * w, y0 + v * h, .012], [0, 0, 1], glow(0xffffff, lit, group));
  for (let j = 0, i = from; j <= ny; j++) for (let k = 0; k <= nx; k++, i++) { const g = .22 + .9 * Math.exp(-(((k / nx - .5) * 2) ** 2) * 1.4 - ((j / ny - .7) * 1.7) ** 2);
    B.c.splice(i * 3, 3, c.r * g, c.g * g * mix(.8, 1, g), c.b * g * mix(.6, 1, g)); } for (const s of [-1, 1]) box(B, s * (w / 2 + .05), y0 + h / 2, .08, .11, h + .1, .18, fr, .015);
    box(B, 0, y0 + h + .06, .08, w + .22, .13, .2, fr, .015); for (let i = 1; i < Math.round(w / .75);
    i++) box(B, (i / Math.round(w / .75) - .5) * w, y0 + h / 2, .1, .035, h, .04, fr, .006); box(B, 0, y0 + h * .55, .09, w, .025, .13, paint(L.wood), .005);
  const m = B.M.clone(); dress(B, { x: 0, y: y0 + .04, z: .14, w: w - .1, d: .22, clear: .6 }, { theme: q.pick([{ jar: 3, loaf: 1, bottle: 3, fruit: 1, bowls: 2 }, { loaf: 2, round: 2,
    buns: 1, croissant: 1, jar: 1 }, { clock: 1, bookStack: 2, photo: 1, candle: 1, vase: 1 }]), seed: q.r() * 99 });
    dress(B, { x: 0, y: y0 + h * .55 + .012, z: .1, w: w - .2, d: .16, clear: .5 }, { theme: { cup: 3, bottle: 3, candle: 1, fruit: 1 }, seed: q.r() * 99 });
  awning(B, { z: .52, w: w + .5, d: .95, y0: 2.12, y1: 2.5, colour: q.pick([0xb8382a, 0x2f6f68, 0x3a5a86, 0xd08a2a]), snow });
    if (str) sign(B, { y: y0 + h + 1.12, z: L.name === 'cottage' ? .4 : .24, w: Math.min(w + .3, .4 + [...str].length * .27), h: .4, text: str, colour: L.deep }); B.pop(); }
function cottageHouse(B, L, w, d, F, q, p) { const { snow, group, day } = p, h = 2.55, o = paint(L.dark, .55), jut = .24, turn = w < d * 1.18 || q.r() < .35;
  box(B, 0, .05, 0, w + .12, .9, d + .12, stone(L.stone), .02); wall_(B, L, w, h - .3, d, .3); let W = w, D = d, y = 0;
  const bays = Math.max(3, Math.round(w / 1.6)), doorBay = q.n(bays);
  for (let f = 0; f < F; f++) { y = f * h; if (f) { W = w + jut * 2; D = d + jut * 2; wall_(B, L, W, h, D, y); box(B, 0, y, 0, W + .06, .2, D + .06, o, .02); for (let i = 0; i < 6;
    i++) box(B, (i / 5 - .5) * (w - .1), y - .13, 0, .13, .13, D + .1, o, .012); }
    for (let k = 0; k < 4; k++) side(B, W, D, k, l => { const n = k % 2 ? Math.max(2, Math.round(l / 1.7)) : bays, bw = l / n; for (let i = 0; i <= n;
      i++) box(B, clamp((i / n - .5) * l, -l / 2 + .07, l / 2 - .07), y + h / 2 + (f ? 0 : .2), .01, .15, h - (f ? 0 : .4), .1, o, .012);
      box(B, 0, y + (f ? .72 : .56), .012, l, .11, .09, o, .012); for (let i = 0; i < n; i++) { const x = ((i + .5) / n - .5) * l, wd = f || k || i !== doorBay;
      if (k === 0 && f === 0) { if (!wd) { houseDoor(B, L, x, Math.min(1.05, bw - .3), 2.0, group, snow); B.push(M4(x, 2.22, 0));
      for (const s of [-1, 1]) rod(B, [s * .62, -.3, .03], [s * .62, .02, .42], .035, o, 5); gable(B, { w: .5, d: 1.1, h: .42, over: .12, L, snow, k: 1, z: .3, y: .02 }); B.pop();
      wallLamp(B, { x: x + .72, y: 1.55, style: L, light: 0, group }); } else if (p.shop) { if (i === (doorBay ? 0 : 1)) { const m = doorBay && doorBay < bays - 1 ? 1 : bays - 1;
      if (doorBay === 0) shopFront(B, L, ((1 + (bays - 1) / 2) / bays - .5) * l, (bays - 1) * bw - .5, q, p);
      else shopFront(B, L, (doorBay / 2 / bays - .5) * l, doorBay * bw - .5, q, p); } else if (doorBay && i > doorBay) paneOut(B, x, 1.42, Math.min(.95, bw - .75), 1.05, q, { L, group,
      snow, detail: 1 }); } else paneOut(B, x, 1.42, Math.min(.95, bw - .7), 1.05, q, { L, group, snow }); }
          else if (k === 2 || (k % 2 && i % 2 && n > 2)) { for (const s of [0, 1]) rod(B, [x + (s ? -1 : 1) * (bw / 2 - .08), y + .66, .02], [x + (s ? 1 : -1) * (bw / 2 - .08),
            y + h - .08, .02], .045, o, 4); } else paneOut(B, x, y + (f ? 1.5 : 1.42), Math.min(.95, bw - .75), 1.02, q, { L, group, snow, flowers: k === 0 }); } }); }
  const top = F * h, rh = (turn ? W : D) * .5; box(B, 0, top - .06, 0, W + .06, .18, D + .06, o, .02); B.push(M4(0, top, 0, 0, turn ? PI / 2 : 0, 0));
    const gw = turn ? D : W, gd = turn ? W : D; gable(B, { w: gw, d: gd, h: rh, over: .42, L: { ...L, roof: q.pick([L.roof, 0x6a3a30, 0x4a4448, 0x7a4030]) }, snow, walls: L.wallOut,
    seed: q.r() * 50 });
  if (turn) { B.push(M4(gw / 2 + .02, 0, 0, 0, PI / 2, 0)); paneOut(B, 0, rh * .36, .74, .8, q, { L, group, snow }); B.pop(); B.push(M4(-gw / 2 - .02, 0, 0, 0, -PI / 2, 0)); B.pop();
    } else for (const x of w > 5.2 ? [-w * .24, w * .24] : [w * .05]) { B.push(M4(x, rh * .16, gd / 2 * .72)); wall_(B, L, 1.05, .95, 1.3, 0); B.push(M4(0, 0, .65));
    paneOut(B, 0, .52, .6, .66, q, { L, group, snow, flowers: false, shutters: false }); for (const s of [-1, 1]) box(B, s * .48, .47, .01, .1, .95, .08, o, .01); B.pop();
    B.push(M4(0, .93, 0, 0, PI / 2, 0)); gable(B, { w: 1.3, d: 1.05, h: .52, over: .14, L, snow, walls: L.wallOut, timber: false }); B.pop(); B.pop(); }
  B.pop(); const cx = q.pick([-1, 1]) * w * .3, cz = -d * .14, ch = top + rh + .35; box(B, cx, (top + ch) / 2, cz, .66, ch - top, .56, stone(L.brick), .015);
    box(B, cx, ch, cz, .8, .12, .7, stone(L.stone), .02); for (const s of [-1, 1]) cy(B, cx + s * .15, ch + .17, cz, .08, .1, .24, paint(0xb8643a, .8), 10);
    if (snow) snowOn(B, cx, ch + .05, cz, .8, .7, .13); if (p.smoke) steam(B, cx - .15, ch + .3, cz, { size: .55, rise: 2.8, n: 8, gain: day ? .05 : .09, color: 0xb8b4c0, group });
    return top + rh; }
function chineseHouse(B, L, w, d, F, q, p) { const { snow, group } = p, rd = paint(L.coat, .24), jd = paint(L.trim, .35), pale = q.r() < .3 && F === 1, bulbs = p.day ? 0 : 1;
  const h = pale ? 3.3 : 2.65; big(B, 2, k => box(B, 0, -.05, 0, (w + .7) * k, .55, (d + .7) * k, stone(L.stone), .02)); let y = .0; const y0 = .22;
  const storey = (W, D, y, H, first) => { wall_(B, L, W - .1, H, D - .1, y); for (let k = 0; k < 4;
    k++) side(B, W, D, k, l => { const n = k % 2 ? Math.max(1, Math.round(l / 1.9)) : 3, bw = l / n; for (let i = 0; i <= n;
    i++) { cy(B, (i / n - .5) * l, y + H / 2, 0, .1, .11, H, rd, 12); if (first) tor(B, (i / n - .5) * l, y + .06, 0, .13, .04, stone(0xa09c98), PI / 2, 0, 0, 12);
    } box(B, 0, y + H - .12, .02, l + .2, .22, .15, jd, .02); box(B, 0, y + H - .27, .03, l + .2, .045, .17, GOLD, .01); for (let i = 0; i * .42 < l;
    i++) box(B, -l / 2 + i * .42 + .1, y + H + .04, .14, .12, .12, .36, i % 2 ? rd : GOLD, .012);
      for (let i = 0; i < n; i++) { const x = ((i + .5) / n - .5) * l; if (first && k === 0 && i === 1) { B.push(M4(0, y, 0));
        houseDoor(B, L, x, Math.min(1.25, bw - .4), 1.95, group, 0); B.pop(); } else if (first && k === 0 && p.shop && i === 0) { B.push(M4(0, y, .02));
        shopFront(B, { ...L, coat: 0x7a2418 }, x, bw - .45, q, { ...p, text: '' }); B.pop();
        } else if (k !== 2) { paneOut(B, x, y + H * .54, bw - .42, H * .52, q, { L, group, snow: 0 }); box(B, x, y + H * .14, .0, bw - .3, H * .18, .08, paint(L.wood, .5), .01); } } });
        };
  if (pale) { B.add(CUBE, M4(0, h / 2, 0, 0, 0, 0, w, h, d), plaster(L.pale === undefined ? 0xe9e4da : 0xe9e4da));
    curved(B, [[-w / 2, 0], [w / 2, 0], [w / 2, 0], [-w / 2, 0]], rect(w, d + 1.1), h, 1.45, { tile: L.roof, snow, sides: [0, 2], lift: 0, trim: 0x2f3338, under: 0x55504a, group });
    box(B, 0, h + 1.47, 0, w, .22, .22, { c: L.roof, z: .5 }, .04); if (snow) box(B, 0, h + 1.62, 0, w - .2, .16, .3, SNOW, .06);
    for (const s of [-1, 1]) for (const [dd, top] of [[.36, 2.05], [.74, 1.4], [1.14, .66]]) { const x = s * (w / 2 + .1), dz = d * dd + .3;
      box(B, x, (h + top) / 2, 0, .28, h + top, dz, plaster(0xe9e4da), .02); for (const k of [-1, 1]) { const l = dz * .5, cz = k * dz / 4;
      box(B, x, h + top + .04, cz + k * .08, .52, .11, l + .16, { c: L.roof, z: .5 }, .03); if (snow) box(B, x, h + top + .16, cz, .46, .16, l * .96, SNOW, .06);
      tu(B, [[x, h + top + .06, k * dz / 2], [x, h + top + .12, k * (dz / 2 + .2)], [x, h + top + .34, k * (dz / 2 + .32)]], .065, { c: L.roof, z: .5 }, 6, 6); } }
    side(B, w, d, 0, l => { houseDoor(B, L, 0, 1.25, 2, group, snow); curved(B, rect(2, .06), [[-1.35, .85], [1.35, .85], [1.15, -.06], [-1.15, -.06]], 2.45, .42, { tile: L.roof, snow,
      sides: [0], lift: .08, k: 3 }); for (const s of [-1, 1]) { rod(B, [s * 1.0, 2.05, .02], [s * 1.0, 2.5, .6], .05, rd, 6);
      for (const [y, W] of [[1.45, 1.0], [2.75, .7]]) paneOut(B, s * l * .34, y, W * .9, W * .9, q, { L, group }); } });
      for (const k of [1, 3]) side(B, w + .28, d, k, l => paneOut(B, 0, 1.7, .9, 1.1, q, { L, group })); H_(2.1); return h + 2.3; }
  function H_(y) { for (const s of [-1, 1]) { const x = s * Math.min(w * .36, 1.5), z = d / 2 + .72;
    lantern(B, { x, y, z, r: .26, light: 0, group, colour: q.r() < .7 ? 0xff2a16 : 0xffa030 }); rod(B, [x, y + .2, z], [x, y + .62, z], .008, IRON, 4); } }
  storey(w, d, y0, h, 1); y = y0 + h; if (F > 1) { curved(B, rect(w - .3, d - .3), rect(w + 1.6, d + 1.6), y + .1, .8, { tile: L.roof, snow, lift: .15, bulbs, group });
    const W = w - .7, D = d - .7, y2 = y + .72; storey(W, D, y2, 2.1, 0); for (let k = 0; k < 4; k++) if (k !== 2) side(B, W + .5, D + .5, k, l => { for (let i = 0; i <= l / .26;
    i++) box(B, (i / Math.floor(l / .26) - .5) * l, y2 + .32, 0, .05, .42, .05, rd, .008); for (const e of [.12, .54]) box(B, 0, y2 + e, 0, l, .07, .08, rd, .012); }); y = y2 + 2.1;
    const l = W * .42; curved(B, [[-l / 2, 0], [l / 2, 0], [l / 2, 0], [-l / 2, 0]], rect(W + 1.3, D + 1.4), y + .1, 1.7, { tile: L.roof, snow, bulbs, group }); B.push(M4(0, 0, 0));
    spine(B, l, y + 1.82, L.roof, snow); B.pop(); for (const s of [-1, 1]) lantern(B, { x: s * W * .32, y: y2 + 1.6, z: D / 2 + .5, r: .2, light: 0, group, colour: 0xffa030 });
    y += 1.9; }
  else { const l = w * .5; curved(B, [[-l / 2, 0], [l / 2, 0], [l / 2, 0], [-l / 2, 0]], rect(w + 1.7, d + 1.8), y + .1, 1.95, { tile: L.roof, snow, bulbs, group });
    spine(B, l, y + 2.06, L.roof, snow); y += 2.2; }
  H_(2.02); if (p.text) sign(B, { x: 0, y: 3.0, z: d / 2 + .16, w: Math.min(w * .6, .4 + [...p.text].length * .4), h: .44, text: p.text, colour: 0x174a56 }); return y; }
function modernHouse(B, L, w, d, F, q, p) { const { snow, group } = p, h = 2.75, dk = paint(L.trim, .4), wood = c => ({ ...paint(L.coat, .5), c: tint(c ?? L.coat, q, .008, .05) }),
  slats = (x, y, W, H, z = 0) => { box(B, x, y, z, W, H, .03, paint(0x2a1a12), .003); const n = Math.round(W / .13); for (let i = 0; i < n;
  i++) box(B, x + ((i + .5) / n - .5) * W, y, z + .03, .09, H, .05, wood(), .005); }; let y = 0; box(B, 0, -.2, 0, w + .1, .7, d + .1, paint(L.deep, .6), .02);
  const m = q.pick([-1, 1]);
  for (let f = 0; f < F; f++) { y = f * h; const W = f ? w * (f === 2 ? .62 : 1) : w - .3, D = f ? d + (f === 1 ? .3 : -.7) : d - .1, X = f === 1 ? m * .35 : f === 2 ? -m * w * .15 : 0;
    B.push(M4(X, 0, 0)); wall_(B, L, W, h, D, y, f % 2 ? L.wallOut : new THREE.Color(L.wallOut).multiplyScalar(.82)); box(B, 0, y + h - .04, 0, W + .3, .16, D + .3, dk, .012);
    if (snow) snowOn(B, 0, y + h + .04, 0, W + .25, D + .25, .16);
    for (let k = 0; k < 4; k++) side(B, W, D, k, l => { if (k === 0) { if (!f) { houseDoor(B, L, m * l * .34, 1.0, 2.1, group, snow);
      box(B, m * l * .34, 2.42, .5, 1.9, .08, 1, dk, .01); box(B, m * l * .34, 2.37, .6, 1.2, .012, .06, glow(0xffdcae, 2.4, group), .003);
      if (p.shop) shopFront(B, L, -m * l * .16, l * .56, q, p); else { paneOut(B, -m * l * .16, 1.3, l * .5, 2, q, { L, group }); slats(m * l * .12, h / 2, .5, h - .2);
      } } else { paneOut(B, -m * l * .14, y + 1.35, l * .56, 1.9, q, { L, group }); slats(m * l * .32, y + h / 2, l * .26, h - .16);
      if (f === 1) { box(B, -m * l * .14, y + .12, .55, l * .6, .12, 1.1, dk, .012); for (const s of [-1, 0, 1]) box(B, -m * l * .14 + s * l * .295, y + .62, 1.07, .04, .9, .04, STEEL,
      .005); box(B, -m * l * .14, y + 1.08, 1.07, l * .6, .05, .06, STEEL, .01); box(B, -m * l * .14, y + .6, 1.07, l * .58, .8, .012, { c: 0x8fa8b0, z: .05, w: .5 }, .002);
      pot(B, { x: -m * l * .14 + l * .2, y: y + .18, z: .75, h: .8, kind: 'rubber', seed: f });
      } } } else if (k !== 2) paneOut(B, 0, y + 1.5, Math.min(1.5, l * .4), 1.2, q, { L, group }); });
      if (f === F - 1) { box(B, W * .2, y + h + .3, -D * .15, 1.1, .6, .8, paint(0x9a9a98, .6), .03); cy(B, W * .2, y + h + .3, -D * .15 + .41, .22, .22, .03, IRON, 16, PI / 2);
      if (snow) snowOn(B, W * .2, y + h + .6, -D * .15, 1.1, .8, .12); } B.pop(); }
  planter(B, { x: -m * w * .16, y: 0, z: d / 2 + .3, w: w * .5, h: .4, d: .36, of: 'hedge', style: L, snow }); return F * h; }

/* ==================== ground and street ==================== */
const curveOf = way => { const P = way.map(v => V3(v[0], 0, v.length > 2 ? v[2] : v[1])); if (P.length < 2) throw new Error('way needs at least two points: [[x, z], [x, z], ...]');
  return new THREE.CatmullRomCurve3(P, false, 'centripetal'); };
const GROUND = { way: [[-14, 0], [14, 0]], width: 2.8, paving: 'cobble', snow: 0, land: 0x5f8f3a, rooms: [], hills: 1, size: 95, seed: 1, tufts: 1 };
/* ground({...}): the land with a paved way along a curve. way [[x, z], ...] runs through these points; width 2.8; paving 'cobble' | 'flags' | 'asphalt' | 'dirt' | 'none';
   snow 0..1 (else grass, land = its colour); rooms: [room(...), ...] are left free; hills 0..1 far away; size: how far the land reaches; tufts of grass 0..1.
   Returns { way: [[x, y, z], ...] every .5, at(s) -> { p, dir, side } (s in units along the way), length, height(x, z), away(x, z) distance to the way, meshes } */
export function ground(o = {}) {
  for (const k in o) need('ground option', k, GROUND); const p = { ...GROUND, ...o }, { width, snow, rooms, seed } = p, C = curveOf(p.way), len = C.getLength(), n = Math.ceil(len / .5),
    W = C.getSpacedPoints(n).map(v => [v.x, v.z]), hw = width / 2; need('paving', p.paving, ['cobble', 'flags', 'asphalt', 'dirt', 'none']);
    if (p.way.some(v => !v.every(Number.isFinite))) throw new Error('way: every point must be [x, z] with numbers');
  const away = (x, z) => segDist(x, z, W), roomAt = (x, z) => { let m = 1e9; for (const r of rooms) { const dx = x - r.x, dz = z - r.z, c = Math.cos(r.ry), s = Math.sin(r.ry),
    a = Math.abs(dx * c - dz * s) - r.w / 2 - TH * 2, b = Math.abs(dx * s + dz * c) - r.d / 2 - TH * 2; m = Math.min(m, Math.max(a, b)); } return m;
    }, white = snow > .02, mask = white && p.paving === 'cobble', none = p.paving === 'none';
  const field = (x, z) => { const d = away(x, z), r = roomAt(x, z), n = noise(x * .55 + seed, 1, z * .55), m = noise(x * 1.9, 5, z * 1.9 + seed), f = noise(x * 5.1, 2, z * 5.1);
    if (r < -.1) return [-.06, 0]; const e = d - hw + (m - .5) * .5 + (n - .5) * .35; let h, pave = 0;
    if (white) { h = smooth(.0, 1.1, e) * (.08 + .3 * n) * snow + .05 * smooth(-.1, .4, e) * m; if (mask) pave = 1.25 * (1 - smooth(-.35, .2, e));
    else if (!none) h += .03 * smooth(-.1, .1, e) - .05 * smooth(.05, -.25, e); h += .025 * f * smooth(-.2, .3, e);
    } else h = none ? .05 * m * smooth(0, 2, d) : mix(-.1, .01 + .06 * n * smooth(.2, 2, d - hw) + .012 * f, smooth(.0, .3, d - hw)); h *= smooth(0, .9, r + .1);
    const far = smooth(16, 60, d); h += p.hills * far * (1.2 + 9 * far * noise(x * .035 + seed, 3, z * .035) + 2 * noise(x * .1, 8, z * .1)) - .0; return [h, pave]; };
  const xs = W.map(v => v[0]), zs = W.map(v => v[1]), lo = [Math.min(...xs) - 9, Math.min(...zs) - 9], hi = [Math.max(...xs) + 9, Math.max(...zs) + 9], ax = k => { const a = lo[k],
    b = hi[k], N = Math.min(260, Math.round((b - a) / (white ? .17 : .3))), M = 22, S = []; for (let i = M; i > 0; i--) S.push(a - p.size * (i / M) ** 2.4); for (let i = 0; i <= N;
    i++) S.push(a + (b - a) * i / N); for (let i = 1; i <= M; i++) S.push(b + p.size * (i / M) ** 2.4); return S;
    }, X = ax(0), Z = ax(1), nx = X.length, nz = Z.length, B = new Builder(), H = new Float32Array(nx * nz), K = new Float32Array(nx * nz), meshes = [];
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const [h, k] = field(X[i], Z[j]); H[j * nx + i] = h; K[j * nx + i] = k;
    } const land = col(white ? 0xe6ebf5 : p.land), v = V3(), c = new THREE.Color(); for (let j = 0; j < nz; j++) for (let i = 0; i < nx;
    i++) { const k = j * nx + i, a = Math.max(0, i - 1), b = Math.min(nx - 1, i + 1), e = Math.max(0, j - 1), f = Math.min(nz - 1, j + 1);
    v.set(-(H[j * nx + b] - H[j * nx + a]) / (X[b] - X[a]), 1, -(H[f * nx + i] - H[e * nx + i]) / (Z[f] - Z[e])).normalize(); B.p.push(X[i], H[k], Z[j]); B.n.push(v.x, v.y, v.z);
    c.copy(land); if (!white) c.multiplyScalar(.75 + .5 * noise(X[i] * .3, 4, Z[j] * .3)); B.c.push(c.r, c.g, c.b); B.a.push(white ? T.GROUND : T.GRASS, 0, white ? .85 : .95, 0);
    if (white) B.l.push(X[i] * .62, K[k], Z[j] * .62); else B.l.push(X[i], H[k], Z[j]); }
  for (let j = 0; j + 1 < nz; j++) for (let i = 0; i + 1 < nx; i++) { const a = j * nx + i, b = a + 1, d = a + nx, e = d + 1; B.i.push(a, d, b, b, d, e);
    } const G = B.mesh({ cast: false }); G.name = 'ground'; G.userData.ground = 1; meshes.push(G);
  const at_ = s => { const t = clamp(s / len, 0, 1), a = C.getPointAt(t), g = C.getTangentAt(t); return { p: a, dir: g, side: V3(-g.z, 0, g.x) }; };
  if (!none && !mask) { const P = new Builder(), ns = Math.ceil(len / .28), S = [...Array(ns + 1)].map((_, i) => at_(i / ns * len)), y = (x, z) => roomAt(x, z) < -.02 ? -.09 : .0,
    kind = { cobble: { t: T.GROUND, c: 0x8d8478, z: .8 }, flags: { t: T.STONE, c: 0xb0a698, z: .8 }, asphalt: { t: T.PLASTER, c: 0x3c3e42, z: .85 }, dirt: { t: T.PLASTER, c: 0x9a744c,
    z: .95 } }[p.paving], sc = p.paving === 'flags' ? 2.7 : 1;
    P.sheet(ns, 10, (u, v) => { const i = u * ns, a = S[Math.min(ns, Math.floor(i))], b = S[Math.min(ns, Math.floor(i) + 1)], f = i % 1, w = (v - .5) * width,
      x = mix(a.p.x + a.side.x * w, b.p.x + b.side.x * w, f), z = mix(a.p.z + a.side.z * w, b.p.z + b.side.z * w, f);
      return [x, y(x, z) - (p.paving === 'dirt' ? .02 * Math.abs(Math.sin(v * PI * 2)) : 0) + (p.paving === 'cobble' || p.paving === 'asphalt' ? -.03 * (2 * v - 1) ** 2 : 0), z];
      }, [0, 1, 0], { ...kind, uvf: (u, v) => p.paving === 'cobble' ? [u * len * .62, 1.25, v * width * .62] : [u * len / sc, 0, v * width / sc] });
    const q = dice(seed + 5); if (p.paving !== 'dirt') for (const s of [-1, 1]) for (let i = 0; i < len / .46;
      i++) { const e = at_((i + .5) * .46), w = s * (hw + .04), x = e.p.x + e.side.x * w, z = e.p.z + e.side.z * w;
      if (roomAt(x, z) > .5) box(P, x, p.paving === 'asphalt' ? .02 : -.02, z, p.paving === 'asphalt' ? .455 : q.R(.38, .44), .15, p.paving === 'asphalt' ? .16 : q.R(.16, .22),
      stone(new THREE.Color(0xa8a39a).multiplyScalar(q.R(.8, 1.1))), .03, 0, Math.atan2(-e.dir.z, e.dir.x), 0); } if (p.paving === 'asphalt') for (let i = 1; i < len / 1.6;
      i++) { const e = at_(i * 1.6); if (roomAt(e.p.x, e.p.z) > 1) box(P, e.p.x, .003, e.p.z, .7, .006, .07, paint(0xd8d4c8, .8), .002, 0, Math.atan2(-e.dir.z, e.dir.x), 0);
      } const m = P.mesh({ cast: false }); m.name = 'paving'; m.userData.ground = 1; meshes.push(m); }
  if (!white && p.tufts) { const D = new Builder(), q = dice(seed + 9); for (let i = 0; i < len * 3.2 * p.tufts;
    i++) { const e = at_(q.r() * len), w = q.pick([-1, 1]) * (hw + .22 + q.r() ** 2 * 4), x = e.p.x + e.side.x * w, z = e.p.z + e.side.z * w;
    if (roomAt(x, z) < .5 || away(x, z) < hw + .12) continue; grass(D, { x, y: field(x, z)[0] - .01, z, r: q.R(.12, .34), n: 9 + q.n(10), h: q.R(.08, .2), colour: tint(p.land, q, .02,
    .05), flowers: q.r() < .3 ? q.pick([0xf4ece0, 0xf0c040, 0xe07090]) : 0 }); } const m = D.mesh({ cast: false }); m.name = 'grass'; m.userData.ground = 1; meshes.push(m); }
  return { way: W.map(([x, z]) => [x, 0, z]), at: at_, length: len, height: (x, z) => field(x, z)[0], away, roomAt, width, meshes };
}
const STREET = { style: 'cottage', ...GROUND, paving: '', houses: 1, back: 1, trees: 1, lamps: 1, strings: 1, props: 1, floors: 0, names: null, setback: 1.15, light: 1, group: 0 };
/* street({...}): ground() with houses on both sides, trees, street lamps, things in front of the doors and strings of lights over the way.
   style, all options of ground(), and how much of each: houses, back (second row and trees behind), trees, lamps, strings, props (each 0..1); names: ['TEA', ...] signs of the shops;
   setback 1.15: from the edge of the way to the walls; light: strength of the lamps; group: power group. Always free: the way itself (width 2.8) up to a height of 2.9.
   Returns what ground() returns and { houses: [{ x, z, ry, w, d, door }] } */
export function street(o = {}) {
  for (const k in o) need('street option', k, STREET); const p = { ...STREET, ...o }, L = lookOf(p.style), { snow, rooms, group } = p, q = dice(p.seed * 5 + 3),
    day = timeOfDay() === 'day', g = {}; for (const k in GROUND) g[k] = p[k]; g.paving = p.paving || { cottage: 'cobble', chinese: snow ? 'cobble' : 'flags',
    modern: 'asphalt' }[L.name]; const G = ground(g), hw = p.width / 2, boxes = [], used = [], houses = [], chunks = new Map(), names = [...(p.names ?? { cottage: ['BAKERY', 'BOOKS',
    'TEA', 'FLOWERS', 'CLOCKS', 'TOYS'], chinese: ['茶', '书坊', '面馆', '花店'], modern: ['CAFE', 'BOOKS', 'BIKES', 'RECORDS', 'NOODLES'] }[L.name])], base = names.length;
  const chunk = (x, z) => { const k = `${Math.floor(x / 9)},${Math.floor(z / 9)}`; if (!chunks.has(k)) chunks.set(k, new Builder()); return chunks.get(k);
    }, corners = (x, z, ry, w, d) => { const c = Math.cos(ry), s = Math.sin(ry), P = []; for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2;
    j++) if (Math.abs(i) === 2 || Math.abs(j) === 2) { const a = i * w / 4, b = j * d / 4; P.push([x + a * c + b * s, z - a * s + b * c]); } return P;
    }, inBox = (x, z, b, m = 0) => { const dx = x - b.x, dz = z - b.z, c = Math.cos(b.ry), s = Math.sin(b.ry);
    return Math.abs(dx * c - dz * s) < b.w / 2 + m && Math.abs(dx * s + dz * c) < b.d / 2 + m; };
  const free = (x, z, ry, w, d, gap, m = .25) => corners(x, z, ry, w, d).every(([a, b]) => G.away(a, b) > hw + gap && G.roomAt(a, b) > m + .5 && boxes.every(e => !inBox(a, b, e,
    m))) && boxes.every(e => corners(e.x, e.z, e.ry, e.w, e.d).every(([a, b]) => !inBox(a, b, { x, z, ry, w, d }, m))) && rooms.every(r => !inBox(r.x, r.z, { x, z, ry, w, d }, 2)),
    spot = (x, z, r, gap = .1) => G.away(x, z) > hw + r + gap - .1 && G.roomAt(x, z) > r + .15 && boxes.every(e => !inBox(x, z, e, r + .02)) && used.every(u => Math.hypot(u[0] - x,
    u[1] - z) > u[2] + r), put = (x, z, r) => used.push([x, z, r]);
  /* keep the space before the doors of rooms free */
  for (const r of rooms) for (const e of r.doors) put(e.out[0], e.out[2], .8); const doorsOf = r => r.doors.map(e => e.out);
  if (p.houses) for (const s of [-1, 1]) { let a = -3; while (a < G.length + 3) { const w = q.R(4.3, 6) * (L.name === 'modern' ? 1.12 : 1), d = q.R(3.9, 4.7), t = clamp(a + w / 2, 0,
    G.length), e = G.at(t), over = a + w / 2 - t, off = s * (hw + p.setback + q.R(0, .5) + d / 2), x = e.p.x + e.side.x * off + e.dir.x * over,
    z = e.p.z + e.side.z * off + e.dir.z * over, ry = Math.atan2(-e.side.x * s, -e.side.z * s);
    if (free(x, z, ry, w, d, p.setback - .15) && q.r() < .35 + .65 * p.houses) { const i = houses.length, text = i % 2 === 0 && base ? names.shift() ?? '' : '';
    boxes.push({ x, z, ry, w, d }); const h = house(L, { B: chunk(x, z), x, z, ry, w, d, snow, group, seed: p.seed * 13 + i * 7, text, floors: p.floors,
    light: p.light * (p.lamps ? .8 : 1) }); houses.push({ x, z, ry, ...h }); put(h.door[0] - (h.door[0] - x) * .12, h.door[2] - (h.door[2] - z) * .12, .55); a += w + q.R(.5, 1.3);
    } else a += .5; } }
  /* second row and what closes the view */
  if (p.back) { for (let i = 0; i < G.length * 1.2 * p.back + 10; i++) { const e = G.at(q.R(-.1, 1.1) * G.length), s = q.pick([-1, 1]), off = s * (hw + q.R(9, 24)),
    end = q.r() < .25 ? q.pick([-1, 1]) * q.R(6, 20) : 0, x = e.p.x + e.side.x * off + e.dir.x * end, z = e.p.z + e.side.z * off + e.dir.z * end, w = q.R(5, 7.5), d = q.R(4.4, 5.6),
    ry = Math.atan2(-e.side.x * s, -e.side.z * s) + q.R(-.5, .5); if (free(x, z, ry, w, d, 6, .8)) { boxes.push({ x, z, ry, w, d });
    house(L, { B: chunk(x, z), x, z, y: G.height(x, z) - .1, ry, w, d, snow, group, detail: 0, seed: q.r() * 99, floors: 1 + q.n(L.name === 'modern' ? 4 : 2) }); } }
    for (let i = 0; i < 26 * p.back; i++) { const e = G.at(q.r() * G.length), off = q.pick([-1, 1]) * (hw + q.R(7, 22)), x = e.p.x + e.side.x * off, z = e.p.z + e.side.z * off;
      if (spot(x, z, .9, 5)) { put(x, z, 1.2); tree(chunk(x, z), { x, y: G.height(x, z), z, kind: snow ? q.pick(['pine', 'pine', 'bare']) : q.pick(['round', 'pine', 'round']), h: q.R(4,
      7), snow, detail: .35 }); } }
    /* the ends of the street: a house across the way, far enough not to be reached */
    for (const [t, k] of [[0, -1], [G.length, 1]]) { const e = G.at(t), D = 9, x = e.p.x + e.dir.x * k * D, z = e.p.z + e.dir.z * k * D, ry = Math.atan2(-e.dir.x * k, -e.dir.z * k);
      if (free(x, z, ry, 6.4, 4.6, 4)) { boxes.push({ x, z, ry, w: 6.4, d: 4.6 }); house(L, { B: chunk(x, z), x, z, ry, w: 6.4, d: 4.6, snow, group, seed: p.seed * 3 + k,
      floors: p.floors || 2, light: .8 }); } } }
  const walk = (step, side0, f) => { for (let a = step * .4, i = 0; a < G.length; a += step, i++) { const s = (i + side0) % 2 ? 1 : -1, e = G.at(a);
    f(a, i, s, e, w => [e.p.x + e.side.x * s * (hw + w), e.p.z + e.side.z * s * (hw + w)], Math.atan2(-e.side.x * s, -e.side.z * s)); } };
  if (p.lamps) walk(5.2 / p.lamps, 0, (a, i, s, e, P, ry) => { for (const da of [0, .7, -.7, 1.4]) { const e = G.at(a + da), x = e.p.x + e.side.x * s * (hw + .26),
    z = e.p.z + e.side.z * s * (hw + .26); if (spot(x, z, .17, .0)) { put(x, z, .22);
    streetLamp(chunk(x, z), { x, z, ry: L.name === 'modern' ? ry + 0 : ry, style: L, snow, light: p.light * (day ? .15 : 1), group }); break; } } });
  /* trees and gardens where no house stands */
  if (p.trees) for (let i = 0; i < G.length * 2.4; i++) { const a = q.r() * G.length, e = G.at(a), s = q.pick([-1, 1]), w = q.R(.9, 4.5), x = e.p.x + e.side.x * s * (hw + w),
    z = e.p.z + e.side.z * s * (hw + w); if (spot(x, z, 1.0, .1) && q.r() < p.trees) { put(x, z, .95);
    const kind = snow ? q.pick(['pine', 'bare', 'pine']) : L.name === 'chinese' ? q.pick(['blossom', 'pine', 'round']) : q.pick(['round', 'round', 'blossom', 'pine']);
    tree(chunk(x, z), { x, y: G.height(x, z), z, kind, h: q.R(2.9, 4.4), snow, detail: .6 }); } }
  if (p.trees) for (const s of [-1, 1]) for (let a = .8; a < G.length - .5; a += 1.7) { const e = G.at(a), x = e.p.x + e.side.x * s * (hw + .95), z = e.p.z + e.side.z * s * (hw + .95);
    if (!boxes.some(b => inBox(e.p.x + e.side.x * s * (hw + 2.6), e.p.z + e.side.z * s * (hw + 2.6), b, .1)) && G.roomAt(x, z) > 1.1 && spot(x, z,
    .2) && spot(e.p.x + e.side.x * s * (hw + .95) + e.dir.x * .8, e.p.z + e.side.z * s * (hw + .95) + e.dir.z * .8, .1)) { fence(chunk(x, z), { x, y: G.height(x, z) - .02, z,
    ry: Math.atan2(-e.dir.z, e.dir.x), w: 1.66, style: L, kind: { cottage: 'picket', chinese: 'wall', modern: 'iron' }[L.name], snow });
    for (const k of [-.7, 0, .7]) put(x + e.dir.x * k, z + e.dir.z * k, .16); } }
  /* what stands in front of the houses, against their walls: groups, not single things */
  const at0 = (r, f) => [r, f], K = q.pick([0x2f6f78, 0xb8382a, 0xd08a2a]), SETS = { cottage: [at0(.55, (B, r) => bench(B, { style: L, snow })), at0(.42, B => { barrel(B, { x: -.12,
    h: .62 }); crate(B, { x: .3, z: .1, w: .4, h: .28, d: .34, fill: 'apple', ry: .3 }); basket(B, { x: -.1, y: .62, r: .18, h: .16, fill: 'orange' });
    }), at0(.62, B => bicycle(B, { colour: K })), at0(.3, B => pot(B, { h: .9, kind: 'flowers' })), at0(.5, B => planter(B, { w: .95, h: .36, snow })), at0(.34, B => postBox(B,
    { snow })), at0(.35, B => board(B, { text: names[0] ?? 'OPEN' })), at0(.5, B => logs(B, { w: .95, rows: 5 })), at0(.4, B => { for (const [x, z, h] of [[-.22, 0, .44], [.2, .05,
    .36], [.02, .24, .28]]) sack(B, { x, z, h }); })],
    chinese: [at0(.45, B => { jar(B, { x: -.2, h: .62, colour: 0x4a2a1c }); jar(B, { x: .24, z: .05, h: .46 }); jar(B, { x: .02, z: .3, h: .3, colour: 0x6b3218 });
      }), at0(.45, B => { basket(B, { x: -.22, r: .24, h: .3, fill: 'orange' }); basket(B, { x: .26, z: .08, r: .2, h: .26, fill: 'cabbage' });
      crate(B, { z: -.18, x: .08, w: .5, h: .36, d: .3 }); }), at0(.55, B => bench(B, { style: L, snow })), at0(.4, B => { barrel(B, { h: .66 }); steamer(B, { y: .66, r: .2, n: 3 });
      steam(B, 0, 1.2, 0, { size: .3, rise: 1 }); }), at0(.4, B => pot(B, { h: 1.0, kind: 'rubber' })), at0(.4, B => { for (const [x, z, h] of [[-.22, 0, .44], [.2, .05, .36], [.02,
      .24, .28]]) sack(B, { x, z, h }); }), at0(.5, B => { parcels(B, { n: 3, w: .42, x: -.15 }); lantern(B, { x: .3, y: .24, r: .2, light: 0, group });
      }), at0(.5, B => logs(B, { w: .95, rows: 5 }))],
    modern: [at0(.55, B => bench(B, { style: L, snow })), at0(.62, B => bicycle(B, { colour: K })), at0(.5, B => planter(B, { style: L, of: 'hedge', w: .98, h: .44, snow })), at0(.4,
      B => pot(B, { h: 1.1, kind: 'rubber' })), at0(.35, B => board(B, { text: 'OPEN' })), at0(.45, B => { table(B, { r: .32, h: .7, style: L }); stool(B, { x: .5, style: L });
      cup(B, { y: .7 }); }), at0(.4, B => { crate(B, { w: .5, h: .3, d: .36, fill: 'orange' }); crate(B, { y: .31, w: .5, h: .3, d: .36, fill: 'apple', ry: .1 });
      })] }[L.name], order = SETS.map((_, i) => [q.r(), i]).sort((a, b) => a[0] - b[0]).map(e => e[1]);
  if (p.props) { let i = 0; for (const h of houses) for (let x = -h.w / 2 + .45; x < h.w / 2 - .3;
    x += .22) { const [r, f] = SETS[order[(i + Math.floor(i / SETS.length) * 3) % SETS.length]], v = V3(x, 0, h.d / 2 + .42).applyMatrix4(h.m);
    if (q.r() > .3 + .6 * p.props || !spot(v.x, v.z, r * .62, .02)) continue; put(v.x, v.z, r * .8); const B = chunk(v.x, v.z);
    B.push(M4(v.x, Math.max(-.02, G.height(v.x, v.z) - .04), v.z, 0, h.ry + q.R(-.12, .12), 0)); f(B); B.pop(); i++; }
    const M = snow ? [] : [B => bush(B, { r: .42, flowers: q.r() < .5 ? 0xe07090 : 0 })]; for (let k = 0; k < G.length * 1.3 * p.props;
      k++) { const e = G.at(q.r() * G.length), s = q.pick([-1, 1]), w = q.R(.9, 3.2), x = e.p.x + e.side.x * s * (hw + w), z = e.p.z + e.side.z * s * (hw + w);
      if (!spot(x, z, .4)) continue; put(x, z, .42); const B = chunk(x, z), y = G.height(x, z);
      if (q.r() < .55) bush(B, { x, y: y - .02, z, r: q.R(.3, .5), snow, flowers: !snow && q.r() < .4 ? 0xe07090 : 0 });
      else rock(B, { x, y: y - .03, z, r: q.R(.18, .4), snow, moss: snow ? 0 : .5 }); }
    /* one larger thing on a free place: a well, a stall or a cart */
    let big_ = 0; for (let k = 0; k < 400 && big_ < Math.max(1, G.length / 16); k++) { const e = G.at(q.r() * G.length), s = q.pick([-1, 1]), x = e.p.x + e.side.x * s * (hw + 1.1),
      z = e.p.z + e.side.z * s * (hw + 1.1); if (!spot(x, z, .95, .05)) continue; put(x, z, 1.1);
      const B = chunk(x, z), c = { x, y: 0, z, ry: Math.atan2(-e.side.x * s, -e.side.z * s) }; if (big_ % 2 && L.name !== 'modern') well(B, { ...c, style: L, snow });
      else stall(B, { ...c, snow, group, colour: q.pick([0xc4442a, 0x2f6f68, 0x3a5a86]) }); big_++; } }
  if (p.strings) for (let a = 2.4, i = 0; a < G.length - 1; a += 5.4 / p.strings, i++) { const e = G.at(a), w = hw + p.setback + .15, A = s => [e.p.x + e.side.x * s * w,
    4.35 + .2 * hash(i + p.seed), e.p.z + e.side.z * s * w]; if (G.roomAt(e.p.x, e.p.z) < 2.6) continue;
    strings(A(-1), A(1), { kind: L.name === 'chinese' ? 'lanterns' : L.name === 'cottage' && i % 2 && day ? 'flags' : 'bulbs', sag: .5, seed: i, group, light: p.light * (day ? .2 : 1),
    gain: day ? .4 : 1 }); }
  for (const B of chunks.values()) if (B.i.length) { const m = B.mesh(); m.name = 'street'; G.meshes.push(m); } return { ...G, houses };
}
/* Joins a street with the rooms it leads to: route([[x, z], ...], room1, [[x, z], ...], room2) gives one list of points for the camera and for street({ way }). Rooms are entered by
  doors[0], left by the last. */
export const route = (...parts) => parts.flatMap(e => e.doors ? [e.doors[0].out, ...e.way, e.doors.length > 1 ? e.doors.at(-1).out : null].filter(Boolean).map(v => [v[0], v[2]]) : e);

/* ==================== clearWay(): does anything stand in the way? ==================== */
/* clearWay(points, { side: .6, up: 2.3 }): points [[x, z] or [x, y, z], ...] of the camera or hero (straight lines between them). Looks at every mesh of the scene, .08 to `up` above
  the way, `side` to each side.
   Returns { ok, n (triangles in the way), bad: [{ name, at: [x, y, z], n }], triangles (all of the scene) }. Steam, fire, sky and ground (below .25) do not count. skip: names to
     ignore. Call it when the set stands. */
export function clearWay(points, { side = .6, up = 2.3, skip = [] } = {}) {
  const P = points.map(v => v.length > 2 ? [v[0], v[2], v[1]] : [v[0], v[1], 0]), cell = .3, near = new Set(); for (let i = 0; i + 1 < P.length;
    i++) { const [a, b] = [P[i], P[i + 1]], n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / .15) + 1, r = Math.ceil((side + .1) / cell); for (let k = 0; k <= n;
    k++) { const x = Math.floor(mix(a[0], b[0], k / n) / cell), z = Math.floor(mix(a[1], b[1], k / n) / cell); for (let u = -r; u <= r; u++) for (let w = -r; w <= r;
    w++) near.add((x + u) * 65536 + z + w); } }
  const hitAt = (x, y, z) => { if (!near.has(Math.floor(x / cell) * 65536 + Math.floor(z / cell))) return false; for (let i = 0; i + 1 < P.length;
    i++) { const [ax, az, ay] = P[i], [bx, bz, by] = P[i + 1], dx = bx - ax, dz = bz - az, t = clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz + 1e-9), 0, 1);
    const h = y - mix(ay, by, t); if (Math.hypot(x - ax - dx * t, z - az - dz * t) < side && h > .08 && h < up) return true; } return false; };
  const bad = new Map(), m4 = new THREE.Matrix4(), v = [V3(), V3(), V3()]; let triangles = 0, total = 0; world.updateMatrixWorld(true);
    const x0 = Math.min(...P.map(a => a[0])) - side, x1 = Math.max(...P.map(a => a[0])) + side, z0 = Math.min(...P.map(a => a[1])) - side, z1 = Math.max(...P.map(a => a[1])) + side;
  world.traverseVisible(o => { if (!o.isMesh || o === skyDome || o.material?.isSpriteMaterial) return;
    const g = o.geometry, pos = g.attributes.position, idx = g.index, N = (idx ? idx.count : pos.count) / 3, copies = o.isInstancedMesh ? o.count : 1; triangles += N * copies;
    if (o.userData.ghost || g.isInstancedBufferGeometry || skip.includes(o.name)) return; if (g.boundingSphere?.radius > 400) return;
    for (let c = 0; c < copies; c++) { m4.copy(o.matrixWorld); if (o.isInstancedMesh) { const k = new THREE.Matrix4(); o.getMatrixAt(c, k); m4.multiply(k); } for (let i = 0; i < N;
      i++) { for (let k = 0; k < 3; k++) v[k].fromBufferAttribute(pos, idx ? idx.getX(i * 3 + k) : i * 3 + k).applyMatrix4(m4);
      const [a, b, d] = v, lo = Math.min(a.y, b.y, d.y), hi = Math.max(a.y, b.y, d.y); if (Math.max(a.x, b.x, d.x) < x0 || Math.min(a.x, b.x, d.x) > x1 || Math.max(a.z, b.z,
      d.z) < z0 || Math.min(a.z, b.z, d.z) > z1 || o.userData.ground && hi < .25) continue;
      const s = Math.min(24, Math.ceil(Math.max(a.distanceTo(b), a.distanceTo(d), b.distanceTo(d)) / .2)); let h = null; for (let u = 0; u <= s && !h; u++) for (let w = 0;
      w <= s - u && !h; w++) { const e = u / s, f = w / s, x = a.x + (b.x - a.x) * e + (d.x - a.x) * f, y = a.y + (b.y - a.y) * e + (d.y - a.y) * f,
      z = a.z + (b.z - a.z) * e + (d.z - a.z) * f; if (hitAt(x, y, z)) h = [x, y, z]; }
        if (h) { total++; let name = o.name || 'mesh', V = 1e9; for (const e of DRAWN) if (h.every((c,
          k) => c > e.a[k] - .01 && c < e.b[k] + .01)) { const s = (e.b[0] - e.a[0]) * (e.b[1] - e.a[1]) * (e.b[2] - e.a[2]); if (s < V) { V = s; name = e.name;
          } } if (skip.includes(name)) { total--; continue; } const key = name + ' ' + h.map(c => Math.round(c / 1.5)).join();
          if (!bad.has(key)) bad.set(key, { name, at: h.map(c => +c.toFixed(2)), n: 0 }); bad.get(key).n++; } } } });
  return { ok: !total, n: total, bad: [...bad.values()].sort((a, b) => b.n - a.n).slice(0, 12), triangles };
}
/* What costs how much: [[name, how many, triangles of all], ...], the heaviest first (a stall counts its fruit too). */
export const heavy = () => { const C = {}; for (const e of DRAWN) { const c = C[e.name] ??= [e.name, 0, 0]; c[1]++; c[2] += e.n; } return Object.values(C).sort((a, b) => b[2] - a[2]);
  };
