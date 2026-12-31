/* EXAMPLE, an advertisement: NOCTA, a mechanical wristwatch, 8 s, upright 9:16. One idea: light finds the watch piece by piece, then the light goes out and the watch shines by itself.
   Unit: the case is about 1 across; the dial faces +z. The movement stands on its own at x = 20. */
import { THREE, world, K, M4, mix, smooth, pulse, mulberry, look, Builder, softBox, cyl, turned, drawn, plane, grid, tube, mesh, std, setSky, keyLight, fillLight, useFont, run } from '../../kit/core.js';

/* ---------- times ---------- a beat of the watch is 1/5 s: every cut falls on one */
const LEN = 8, MOVEMENT = 1.8, DIAL = 3.4, WHOLE = 5, DARK = 6, NAME = 6.4, PI = Math.PI;

/* ---------- look ---------- black, steel, night blue, brass; the only strong colour is the glow at the end */
setSky('dark', { reach: 1.2, low: [.005, .006, .008], sun: [-.5, .7, .6], key: [0xfff2e2, 1.5], cards: [[-14, 9, 16, 3, 24, 0xfff0dc, 9], [17, 3, 9, 1.6, 26, 0xcfe0ff, 9], [0, 22, 3, 26, 3, 0xffffff, 7], [4, -16, 12, 16, 1.5, 0xffd0a0, 3], [2, 9, 22, 20, 12, 0x8ea6d4, .45]] });
Object.assign(look, { aoRadius: .06, ao: .8, bloom: .2, vignette: .5, grain: .012, contrast: 1.08, fog: [0, 0, 0, 0] });
const env = world.environmentIntensity, key = keyLight.intensity, fill = fillLight.intensity;

/* ---------- materials ---------- */
const R = mulberry(7), lines = drawn(2048, 4, (g, w, h) => { for (let x = 0; x < w; x++) { g.fillStyle = `hsl(0 0% ${35 + 45 * R()}%)`; g.fillRect(x, 0, 1, h); } }, 2, 1);
const stripes = drawn(256, 256, (g, w, h) => { const l = g.createLinearGradient(0, 0, w, 0); l.addColorStop(0, '#000'); l.addColorStop(.92, '#fff'); l.addColorStop(1, '#000'); g.fillStyle = l; g.fillRect(0, 0, w, h); }, 7, 7);
const grainy = drawn(512, 512, (g, w) => { g.fillStyle = '#888'; g.fillRect(0, 0, w, w); for (let i = 0; i < 9000; i++) { g.fillStyle = `hsl(0 0% ${25 + 50 * R()}% / .5)`; g.beginPath(); g.arc(R() * w, R() * w, 1 + 4 * R(), 0, 7); g.fill(); } }, 3, 9);
const two = { side: THREE.DoubleSide }, steel = std(0xc6c9ce, .13, 1, two), brushed = std(0xaeb2b8, .34, 1, { ...two, anisotropy: .7, roughnessMap: lines }), dialMat = std(0x0a1a33, .36, .9, { ...two, anisotropy: .85, bumpMap: lines, bumpScale: .25 });
const gilt = std(0xffce86, .42, 1), satin = std(0xd4d6da, .3, 1), brass = std(0xd9a860, .24, 1), plate = std(0x3b3d43, .38, 1, { bumpMap: stripes, bumpScale: 1.2 }), blued = std(0x2c56d8, .3, 1), ruby = std(0xb0062a, .06, 0, { clearcoat: 1, emissive: 0x500008, emissiveIntensity: .5 }), leather = std(0x0d0c0d, .55, 0, { bumpMap: grainy, bumpScale: 3 });
const lume = std(0xb9c9c2, .6, 0, { emissive: 0x46ffc8 });

/* ---------- shapes ---------- */
const ring = (P, e = .004, n = 160) => turned(P, e, n).applyMatrix4(M4(0, 0, 0, PI / 2));             // turned parts, axis along +z
const facet = (l, w, h, tail) => { const g = new THREE.BufferGeometry(), a = [0, l, 0], b = [0, -tail, 0], c = [-w, 0, 0], d = [w, 0, 0], o = [0, 0, h]; g.setAttribute('position', new THREE.Float32BufferAttribute([a, c, o, c, b, o, b, d, o, d, a, o].flat(), 3)); g.computeVertexNormals(); return g; };      // a hand with four facets
const cut = (shape, depth, bevel = .006) => new THREE.ExtrudeGeometry(shape, { depth, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 2, curveSegments: 40 });
const circle = (S, x, y, r) => { const p = new THREE.Path(); p.absarc(x, y, r, 0, 2 * PI, true); S.holes.push(p); return S; };
const gear = (r, n, tooth = .035) => { const S = new THREE.Shape(); for (let i = 0; i < n; i++) [[0, 0], [.2, tooth], [.45, tooth], [.65, 0]].forEach(([k, d], j) => { const a = (i + k) / n * 2 * PI; S[i || j ? 'lineTo' : 'moveTo']((r - tooth + d) * Math.cos(a), (r - tooth + d) * Math.sin(a)); });
  for (let i = 0; i < 5; i++) { const p = new THREE.Path(), a = i / 5 * 2 * PI, q = 2 * PI / 5; p.absarc(0, 0, r * .74, a + .13, a + q - .13, false); p.absarc(0, 0, r * .28, a + q - .3, a + .3, true); S.holes.push(p); } return cut(S, .02, .004); };

/* ---------- the watch ---------- */
const watch = new THREE.Group(); world.add(watch); const put = (g, m, x = 0, y = 0, z = 0, p = watch) => { const o = mesh(g, m, p); o.position.set(x, y, z); return o; };
put(ring([[.40, -.13], [.47, -.12], [.5, -.07], [.5, .035], [.475, .06], [.44, .06]]), brushed);
put(grid(1440, 10, (u, v) => { const a = u * 2 * PI, f = Math.abs((u * 120) % 1 - .5) * .012 * Math.sin(PI * v), r = mix(.485, .415, v); return [(r + f) * Math.cos(a), (r + f) * Math.sin(a), .055 + .05 * Math.sin(PI * .62 * v) + f]; }), steel);      // fluted bezel
put(ring([[.42, .1], [.405, .1], [.385, .012]]), steel); put(ring([[.0005, .01], [.3, .01], [.395, .01]]), dialMat);
const still = new Builder(), glow = new Builder(), CLEAN = std(0xffffff, .1, 1, { vertexColors: true });
for (let i = 0; i < 60; i++) { const a = i / 60 * 2 * PI, at = r => M4(r * Math.sin(a), r * Math.cos(a), .016, 0, 0, -a); if (i % 5) still.add(softBox(.003, .014, .004, .001), at(.372), {}); else { still.add(softBox(i ? .02 : .05, .085, .022, .005), at(.325), {}); for (const dx of i ? [0] : [-.013, .013]) glow.add(softBox(.0085, .07, .008, .003), at(.325).multiply(M4(dx, 0, .01)), {}); } }
for (const [sx, sy] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) still.add(softBox(.066, .18, .12, .016, 2), M4(sx * .268, sy * .465, -.075, sy * -.45), {});
still.add(cyl(.05, .05, .075, 40), M4(.545, 0, -.02, 0, 0, PI / 2), {}); for (let i = 0; i < 36; i++) still.add(softBox(.07, .005, .006, .002), M4(.548, .051 * Math.sin(i / 18 * PI), -.02 + .051 * Math.cos(i / 18 * PI), -i / 18 * PI), {});
still.mesh({ mat: CLEAN, parent: watch }); glow.mesh({ mat: lume, parent: watch });
const hands = [[.21, .021, .016, .05, .034], [.32, .017, .014, .055, .05], [.345, .0045, .006, .11, .066]].map(([l, w, h, tail, z], i) => { const g = new THREE.Group(); g.position.z = z; watch.add(g); put(facet(l, w, h, tail), i === 2 ? gilt : satin, 0, 0, 0, g); if (i < 2) put(softBox(.0065, l * .55, .006, .002), lume, 0, l * .5, h * .5, g); return g; });
put(ring([[.0005, .078], [.017, .078], [.02, .03]], .002, 48), brass);
const strap = s => { const c = K([[0, .5, -.05], [.25, .62, -.07], [.5, .74, -.2], [.75, .8, -.42], [1, .78, -.75]], false), nu = 48, nv = 60, W = v => mix(.235, .2, v), g = grid(nu, nv, (u, v) => { const a = u * 2 * PI, [y, z] = c(v), sq = q => Math.sign(q) * Math.abs(q) ** .45; const [y2, z2] = c(Math.min(1, v + .01)), [y1, z1] = c(Math.max(0, v - .01)), l = Math.hypot(y2 - y1, z2 - z1), h = .034 * sq(Math.sin(a)) * (1 + .25 * Math.cos(PI * Math.cos(a) * .9)); return [W(v) * sq(Math.cos(a)), s * (y - h * (z2 - z1) / l), z + h * (y2 - y1) / l]; }, s > 0 ? 1 : 0);
  g.setAttribute('uv', new THREE.Float32BufferAttribute(Array.from({ length: (nu + 1) * (nv + 1) }, (_, i) => [i % (nu + 1) / nu, Math.floor(i / (nu + 1)) / nv]).flat(), 2)); put(g, leather).material.side = THREE.DoubleSide;
  const B = new Builder(); for (let i = 3; i < 34; i++) { const v = i / 34, [y, z] = c(v), [y2, z2] = c(v + .01), l = Math.hypot(y2 - y, z2 - z); for (const x of [-1, 1]) B.add(softBox(.007, .02, .007, .003), M4(x * (W(v) - .03), s * (y - .04 * (z2 - z) / l), z + .04 * (y2 - y) / l, s * Math.atan2(z2 - z, y2 - y)), {}); } B.mesh({ mat: std(0x6f675c, .8), parent: watch }); };
strap(1); strap(-1);

/* ---------- the movement ---------- */
const works = new THREE.Group(); works.position.x = 20; world.add(works); const part = (g, m, x, y, z) => put(g, m, x, y, z, works);
part(plane(4, 4), plate, 0, 0, -.12); const bridge = new THREE.Shape().moveTo(-1.6, -.1).bezierCurveTo(-.6, -.05, -.55, .42, .1, .5).bezierCurveTo(.5, .55, .7, .9, .7, 1.8).lineTo(-1.6, 1.8); circle(circle(bridge, -.28, .62, .1), .3, 1, .06);
const face = part(cut(bridge, .09, .014), plate, 0, 0, .06), wheels = [[-.62, -.3, .4, 60, 0, .5], [-.02, -.62, .27, 42, .05, -.9], [.52, -.86, .2, 30, .0, 1.6]].map(([x, y, r, n, z, w]) => { part(cyl(.03, .022, .1, 24).applyMatrix4(M4(0, 0, 0, PI / 2)), steel, x, y, z + .01); return [part(gear(r, n), brass, x, y, z), w]; });
const jewel = (x, y, z, r) => { part(ring([[r * 1.7, 0], [r * 1.7, .02], [r * 1.05, .02], [r, .005]], .003, 64), brass, x, y, z); part(new THREE.SphereGeometry(r, 32, 16).scale(1, 1, .4), ruby, x, y, z + .008); }; jewel(-.28, .62, .15, .055); jewel(.3, 1, .16, .035); jewel(-.02, -.62, .12, .03); jewel(-.62, -.3, .13, .035); jewel(.52, -.86, .07, .025);
const balance = new THREE.Group(); balance.position.set(.35, -.12, .2); works.add(balance); put(ring([[.3, -.02], [.355, -.02], [.355, .025], [.3, .025], [.3, -.02]], .003, 120), brass, 0, 0, 0, balance); for (const a of [0, PI / 2]) put(softBox(.62, .028, .016, .005), brass, 0, 0, 0, balance).rotation.z = a;
for (let i = 0; i < 8; i++) put(cyl(.018, .018, .03, 16), steel, .368 * Math.cos((i + .5) * PI / 4), .368 * Math.sin((i + .5) * PI / 4), 0, balance).rotation.z = (i + .5) * PI / 4 + PI / 2;
const spring = put(tube(Array.from({ length: 130 }, (_, i) => { const a = i / 130 * 11 * PI, r = .03 + .17 * i / 130; return [r * Math.cos(a), r * Math.sin(a), .045]; }), .0036, 700, 5), blued, 0, 0, 0, balance); part(softBox(.1, .5, .04, .015, 2), steel, .35, -.34, .3); jewel(.35, -.12, .32, .042);
for (const [x, y] of [[-.75, .4], [.42, 1.35], [.35, -.52]]) { part(ring([[.038, -.015], [.038, .015], [.0005, .015]], .004, 48), blued, x, y, y < 0 ? .325 : .175); part(softBox(.062, .009, .004, .001), std(0x05070c, .8), x, y, y < 0 ? .3405 : .1905).rotation.z = x * 9; }

/* ---------- the name ---------- */
await useFont('examples/watch/assets/jost.ttf'); const ink = std(0xe4e6ea, .5, 0, { transparent: true, alphaTest: .4 });
const word = (str, w, m, x, y, z, p = watch, gap = .32) => { const c = drawn(2048, 400, (g, W, H) => { g.font = '300 230px Film'; g.letterSpacing = 230 * gap + 'px'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff'; g.fillText(str, W / 2 + 115 * gap, H / 2); }); m.map = c; const o = put(plane(w, w * 400 / 2048), m, x, y, z, p); o.castShadow = false; return o; };
word('NOCTA', .26, ink, 0, .17, .0125); const title = new THREE.MeshBasicMaterial({ transparent: true, color: 0xe6ebee }); const name = word('NOCTA', 1.3, title, 0, -1.1, .1, world, .45);

/* ---------- movement and light ---------- the lights turn around the things: that is what makes metal alive */
const SWEEP = [[0, MOVEMENT, -.5, 1.6], [MOVEMENT, DIAL, -.5, .5], [DIAL, WHOLE, -1.8, -.4], [WHOLE, NAME, -1.6, -.4], [NAME, LEN, .35, 1]];      // from, to, first and last angle: chosen by looking at a full turn of each shot
const turn = t => { const [a, b, p, q] = SWEEP.find(s => t < s[1]) ?? SWEEP.at(-1); return mix(p, q, (t - a) / (b - a)); }, light = t => 1 - .985 * smooth(DARK - .03, DARK + .12, t) + .45 * smooth(NAME + .1, NAME + 1, t);
function animate(t) {
  const beat = Math.floor(t * 5 + 1e-6) + smooth(0, .3, (t * 5 + 1e-6) % 1), s = 54 + beat / 5;      // five small steps a second; it reaches 12 when the light goes out
  hands[0].rotation.z = -(10 + 9 / 60) / 12 * 2 * PI; hands[1].rotation.z = -(8 + s / 60) / 60 * 2 * PI; hands[2].rotation.z = -s / 60 * 2 * PI;
  balance.rotation.z = 2.1 * Math.sin(t * 5 * PI); spring.scale.setScalar(1 + .05 * Math.sin(t * 5 * PI)); wheels.forEach(([o, w]) => o.rotation.z = beat * w * .06);
  world.environmentRotation.y = turn(t); world.environmentIntensity = env * light(t); keyLight.intensity = key * light(t); fillLight.intensity = fill * light(t);
  lume.emissiveIntensity = 2.2 * smooth(DARK + .05, DARK + .5, t); title.opacity = smooth(NAME, NAME + .5, t); name.visible = t >= NAME; works.visible = t >= MOVEMENT && t < DIAL; watch.visible = !works.visible;
}

/* ---------- camera ---------- */
const go = (a, b, p, q) => K([[a - .4, ...p], [b + .4, ...q]], false);
const edge = go(0, MOVEMENT, [.95, .1, .75], [.8, .55, .85]), inside = go(MOVEMENT, DIAL, [20.75, -1.5, 1.9], [20.45, -1.15, 2.1]), low = go(DIAL, WHOLE, [-.3, -.5, .62], [.1, -.56, .7]);
const SHOTS = [
  { a: 0, b: MOVEMENT, f: t => ({ pos: edge(t), look: [.36, .27, .04], fov: 24, focus: [.42, .2, .08], aperture: .5 }) },
  { a: MOVEMENT, b: DIAL, f: t => ({ pos: inside(t), look: [20.27, -.2, .1], fov: 38, focus: [20.35, -.2, .22], aperture: .4 }) },
  { a: DIAL, b: WHOLE, f: t => ({ pos: low(t), look: [0, .11, .02], fov: 34, focus: [0, .03, .05], aperture: .4 }) },
  { a: WHOLE, b: LEN, f: t => { const u = smooth(WHOLE - .3, NAME + .8, t); return { pos: [mix(-1.5, -.25, u), mix(.5, -.1, u), mix(4.6, 6.1, u)], look: [0, mix(0, -.4, u), 0], fov: 26, focus: [0, 0, .06], aperture: .2 }; } }];
run({ LEN, SHOTS, animate, hero: t => t < MOVEMENT ? [.42, .2, .08] : t >= MOVEMENT && t < DIAL ? [20.35, -.12, .2] : [0, 0, .1], fade: t => smooth(0, .4, t) * (1 - smooth(LEN - .3, LEN - .03, t)) });
