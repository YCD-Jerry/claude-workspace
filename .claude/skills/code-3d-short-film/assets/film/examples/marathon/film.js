/* EXAMPLE, a title sequence, 8 s, flat colours with drawn outlines: a city marathon at 150 beats a minute. Every footfall and every cut is on a beat;
   the blue line on the road runs through all the shots and becomes the line under the title. Sound: score.py beside this file, same times. */
import { THREE, M4, TAU, mix, clamp, smooth, pop, beat, hash, mulberry, look, world, Builder, softBox, ball, plane, useFont, letters, run } from '../../kit/core.js';
import { burst } from '../../kit/fx.js';

/* ---------- times ---------- 20 beats of .4 s */
const LEN = 8, BEAT = .4, [ROAD, SIDE, CITY, TAPE, TOUCH, TITLE, HIT] = [2, 4, 8, 10, 11, 12, 16].map(n => n * 2 / 5);      // n * .4 is not exact: 12 * .4 > 4.8
const kick = t => beat(t, 60 / BEAT);

/* ---------- look ---------- */
const INK = 0x1a2150, BLUE = 0x1f6bff, SUN = 0xffc62e, CORAL = 0xff6550, CREAM = 0xfff1d6, MINT = 0x3cc9a3, WHITE = 0xffffff, SKIN = [0xf2b48c, 0x8d5638, 0xd98e62, 0xffcfa8];
Object.assign(look, { ink: 1, inkColor: [.01, .015, .08], inkWidth: 5, tone: 'flat', ao: 0, bloom: 0, vignette: 0, grain: 0, shutter: 0, fog: [0, 0, 0, 0] });
const flats = {}, flat = c => flats[c] ??= new THREE.MeshBasicMaterial({ color: c }), painted = new THREE.MeshBasicMaterial({ vertexColors: true });
const put = (g, c, parent, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(g, flat(c)); m.position.set(x, y, z); parent.add(m); return m; };
const set = () => { const g = new THREE.Group(); world.add(g); return g; }, limb = (r, l) => new THREE.CapsuleGeometry(r, l, 6, 14).translate(0, -l / 2, 0);

/* ---------- a runner ---------- faceless, 1 unit tall, runs towards +x; one full stride is two beats and a foot lands on every beat */
const THIGH = .25, SHIN = .25, G = { thigh: limb(.05, THIGH), shin: limb(.036, SHIN), arm: limb(.032, .15), fore: limb(.028, .14), body: new THREE.CapsuleGeometry(.088, .2, 6, 16), head: ball(.085, 20, 14), hair: new THREE.SphereGeometry(.094, 20, 10, 0, TAU, 0, 1.45), shoe: softBox(.17, .062, .075, .028, 3), sole: softBox(.18, .022, .08, .008), bib: softBox(.02, .12, .12, .005) };
const angles = p => { const a = .18 + .72 * Math.sin(p); return [a, .16 + 1.45 * Math.max(0, Math.cos(p + .45))]; }, drop = ([a, k]) => THIGH * Math.cos(a) + SHIN * Math.cos(a - k);
function runner(parent, { shirt = CORAL, shorts = INK, skin = SKIN[0], shoes = SUN, cap = INK } = {}) {
  const g = new THREE.Group(), hips = new THREE.Group(), top = new THREE.Group(); parent.add(g); g.add(hips); hips.add(top); top.rotation.z = -.14;
  put(G.body, shirt, top, 0, .19, 0); put(G.head, skin, top, .03, .46, 0); put(G.hair, cap, top, .015, .475, 0).rotation.z = .35; put(G.bib, WHITE, top, .085, .2, 0);
  const legs = [-1, 1].map(s => { const th = put(G.thigh, shorts, hips, 0, 0, s * .055), sh = put(G.shin, skin, th, 0, -THIGH, 0), foot = new THREE.Group(); sh.add(foot); foot.position.y = -SHIN; put(G.shoe, shoes, foot, .045, -.01, 0); put(G.sole, WHITE, foot, .045, -.045, 0); return [th, sh, foot]; });
  const arms = [-1, 1].map(s => { const u = put(G.arm, shirt, top, 0, .31, s * .115); return [u, put(G.fore, skin, u, 0, -.15, 0)]; });
  return { g, pose(t, x, z = 0, off = 0, cheer = 0) {
    const p = i => TAU * (t / (2 * BEAT) + off + i / 2) + 2.05, A = [0, 1].map(i => angles(p(i)));
    g.position.set(x, 0, z); hips.position.y = Math.max(...A.map(drop)) + .055 + .05 * Math.abs(Math.sin(p(0) - 2.05));
    legs.forEach(([th, sh, foot], i) => { const [a, k] = A[i]; th.rotation.z = a; sh.rotation.z = -k; foot.rotation.z = -(a - k) * .65; });
    arms.forEach(([u, f], i) => { u.rotation.z = mix(-.15 - .85 * Math.sin(p(i)), 2.75, cheer); u.rotation.x = cheer * (i ? .4 : -.4); f.rotation.z = mix(1.55, .15, cheer); }); } };
}

/* ---------- the city ---------- a road along x, houses on both sides that jump with the beat */
const city = set(), B = new Builder(), r = mulberry(7), slab = (w, d, x, z, c, y = 0) => B.add(softBox(w, .02, d, .002), M4(x, y - .01, z), { c });
slab(90, 60, 0, 0, MINT, -.03); slab(90, 3.6, 0, 0, CORAL); for (const s of [-1, 1]) slab(90, .5, 0, s * 2.05, CREAM, .03);
B.mesh({ parent: city, mat: painted }); const paint = new Builder(), mark = (w, d, x, z, c) => paint.add(plane(w, d), M4(x, .005, z, -Math.PI / 2), { c });      // paint on the road leaves no depth, so it gets no outline
mark(90, .09, 0, .35, BLUE); for (let x = -40; x < 40; x += 1.2) mark(.55, .05, x, -.9, CREAM); for (let i = 0; i < 9; i++) mark(.95, .24, 2.6, -1.6 + i * .4, CREAM); paint.mesh({ parent: city, mat: new THREE.MeshBasicMaterial({ vertexColors: true, depthWrite: false }) }).renderOrder = 1;
const houses = []; for (const s of [-1, 1]) for (let i = 0; i < 26; i++) {
  const w = mix(1.1, 1.7, r()), h = mix(1.6, 4.4, r()), b = new Builder(), c = [SUN, CREAM, BLUE, WHITE, CORAL][Math.floor(r() * 5)], win = c === BLUE ? CREAM : INK, z = s * 3.2;
  b.add(softBox(w, h, 1.5, .01), M4(0, h / 2, 0), { c }); b.add(softBox(w + .12, .12, 1.62, .01), M4(0, h, 0), { c: INK });
  for (let y = .5; y < h - .3; y += .55) for (let k = -1; k <= 1; k++) { b.add(softBox(.2, .28, .02, .003), M4(k * w * .3, y, -s * .75), { c: win }); b.add(softBox(.02, .28, .2, .003), M4(w / 2, y, k * .45), { c: win }); }
  const m = b.mesh({ parent: city, mat: painted }); m.position.set(-22 + i * 1.85, 0, z); houses.push(m); }
const COL = [SUN, BLUE, WHITE, MINT, INK], field = Array.from({ length: 34 }, (_, i) => ({ x: -(i % 17) * .62 + hash(i) * .3, z: (i < 17 ? -1 : 1) * mix(.3, 1.45, hash(i + 50)), off: Math.floor(hash(i + 9) * 2) / 2, who: runner(city, { shirt: COL[i % 5], shorts: i % 5 === 4 ? CORAL : INK, skin: SKIN[i % 4], shoes: i % 2 ? WHITE : SUN, cap: [INK, WHITE, CORAL, INK, SUN][i % 5] }) }));
const hero = runner(city, { shirt: CREAM, shorts: BLUE, cap: CORAL }), heroX = t => 2.5 * (t - SIDE) - 2;
const tapeX = heroX(TOUCH) + .13, tape = [-1, 1].map(s => { put(softBox(.09, .9, .09, .01), INK, city, tapeX, .45, s * 1.75); return put(softBox(.02, .1, 1, .003), BLUE, city); });      // two halves that meet at the chest

/* ---------- the title ---------- letters jump up as the runner passes */
await useFont('examples/marathon/assets/zcool-qingke-huangyou.ttf');      // cut down to the characters used
const title = set(), runX = t => mix(-4.5, 5.6, (t - TITLE) / (HIT - TITLE)), star = runner(title, { shirt: CREAM, shorts: BLUE, cap: CORAL, shoes: WHITE }); star.g.scale.setScalar(2.1);
const words = letters('城市马拉松 2027', { size: 1.26, parent: title, fill: i => i < 5 ? '#ffffff' : '#ff6550', line: '#1a2150', gap: .05 }), wide = words.width;
words.list.forEach(l => l.t = TITLE + BEAT * (1 + (l.i > 5 ? l.i - 1 : l.i) / 4));               // four letters to a beat
const under = put(softBox(1, .1, .1, .01), BLUE, title, 0, -.07, .2), blocks = Array.from({ length: 13 }, (_, i) => { const h = 1.5 + 1.7 * hash(i * 3 + 1), m = put(softBox(.72, h, .3, .01).translate(0, h / 2, 0), i % 2 ? 0xffd968 : 0xffb51f, title, -4.6 + i * .77, 0, -1.4 - (i % 2) * .5); m.t = HIT - BEAT + Math.abs(i - 6) * .05; return m; });
const paper = burst(u => [mix(-4, 4, u), mix(1.6, 3.4, hash(u * 977)), .4], { t: HIT, kind: 'confetti', n: 180, speed: 2.4, size: .1 });

/* ---------- movement ---------- */
function animate(t) {
  hero.pose(t, heroX(t), .35, 0, smooth(TOUCH - .2, TOUCH + .1, t)); const lead = t >= TAPE ? -1.1 : t >= CITY ? 0 : 2.5;
  field.forEach((f, i) => { f.who.pose(t, heroX(t) + f.x + lead, f.z, f.off); f.who.g.visible = (t >= ROAD && t < SIDE) || t >= CITY || (i < 17 && i % 2 === 0); });      // two shots belong to the hero
  tape.forEach((m, i) => { const z = i ? 1.75 : -1.75, x = Math.max(0, heroX(t) + .13 - tapeX), L = Math.hypot(x, z - .35); m.visible = t >= TAPE; m.scale.z = L; m.position.set(tapeX + x / 2, .74, (z + .35) / 2); m.rotation.y = Math.atan2(-x, z - .35); });
  houses.forEach((h, i) => { h.scale.y = 1 + (i % 2 ? .1 : .04) * kick(t); h.visible = h.position.z < 0 || t < SIDE || t >= CITY; });
  star.pose(t, runX(t), .8); words.list.forEach(l => l.mesh.scale.setScalar(pop(t - l.t) * (1 + .03 * kick(t) * (t >= HIT))));
  const e = clamp(runX(t), -wide / 2, wide / 2 + .1); under.scale.x = Math.max(.01, e + wide / 2 + .1); under.position.x = (e - wide / 2 - .1) / 2; blocks.forEach(b => { b.scale.y = pop(t - b.t); b.visible = t > b.t; });
}

/* ---------- camera ---------- */
const SHOTS = [
  { a: 0, b: ROAD, show: [city], bg: SUN, f: t => ({ pos: [heroX(t) + .25, .2, 1.75], look: [heroX(t) + .05, .22, .35], fov: 26, aperture: 0, near: .3 }) },                                                      // feet: the beat
  { a: ROAD, b: SIDE, show: [city], bg: CORAL, f: t => ({ pos: [heroX(t) - .2, 4.7 - kick(t) * .15, 0], look: [heroX(t) - .2, 0, 0], up: [Math.sin(.25), 0, -Math.cos(.25)], fov: 36, aperture: 0, near: .3 }) },          // the crowd from above
  { a: SIDE, b: CITY, show: [city], bg: 0x8fdcff, f: t => ({ pos: [heroX(t) + .5, .7, 3.5], look: [heroX(t) + .3, .72, 0], fov: 30, aperture: 0, near: .3 }) },                                                     // one runner and the city
  { a: CITY, b: TAPE, show: [city], bg: SUN, f: t => { const u = smooth(CITY, TAPE, t); return { pos: [heroX(t) + 3, mix(.5, 1.7, u), 1], look: [heroX(t) - 2, mix(.8, .9, u), 0], fov: 50, aperture: 0 }; } },   // everybody
  { a: TAPE, b: TITLE, show: [city], bg: MINT, f: t => ({ pos: [tapeX + 2, .7, 2.1], look: [tapeX + .1 + .3 * smooth(TOUCH, TITLE, t), .72, .3], fov: 36, aperture: 0, near: .3 }) },                 // the finish
  { a: TITLE, b: LEN + 1, show: [title, paper.mesh], bg: SUN, f: t => ({ pos: [0, 1.2, 10 + .5 * smooth(HIT, HIT + .3, t)], look: [0, 1.35, 0], fov: 28, aperture: 0, near: .3 }) }];
run({ LEN, SHOTS, animate, hero: t => t < TITLE ? [heroX(t), .5, .35] : null, fade: () => 1 });
