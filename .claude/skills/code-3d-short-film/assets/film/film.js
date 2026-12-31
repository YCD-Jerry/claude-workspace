/* A FILM IN GREY BOXES. Everything here is a stand-in that is meant to be thrown away: get times, camera and rhythm right with boxes, then build the real things.
   Keep the order: times, look, things, movement, camera, run(). The same times stand in sound/score.py.
   Every picture is a function of t alone: no Math.random(), no state kept from the frame before. */
import { K, M4, mix, smooth, look, Builder, softBox, mesh, std, setSky, run } from './kit/core.js';

/* ---------- times, in seconds ---------- what happens when */
const LEN = 6, TURN = 2, REVEAL = 4;

/* ---------- look ---------- decide this before building anything: light, colours, lens, how real or how drawn */
setSky('studio'); Object.assign(look, { vignette: .2, grain: 0 });

/* ---------- things ---------- what stands still goes into a Builder; what moves gets its own mesh */
const B = new Builder();
B.add(softBox(60, .2, 60, .02), M4(0, -.1, 0), { c: 0xb8b8b8 });
for (const [x, z, h] of [[-2.2, -1.4, 1.6], [4.7, -2.4, 2.3], [-3.2, 2.6, .8]]) B.add(softBox(.8, h, .8, .03), M4(x, h / 2, z), { c: 0x8c8c8c });
B.mesh({ mat: std(0xffffff, .9, 0, { vertexColors: true }) });
const subject = mesh(softBox(.7, .7, .7, .06), std(0x5a5a5a, .5));

/* ---------- movement ---------- */
const rise = K([[0, .35], [TURN, .35], [TURN + .5, 1.1], [REVEAL, .9]]), at = t => [0, rise(t), 0];
function animate(t) { subject.position.set(...at(t)); subject.rotation.y = mix(.3, 2.4, smooth(TURN, REVEAL, t)); }

/* ---------- camera ---------- one function per shot, t is film time. Positions: K(keys, false); lens, focus: K(keys) */
const orbit = K([[TURN, 2.6, 1.0, 2.6], [3, 3.4, 1.3, -.6], [REVEAL, 2.0, 1.6, -3.2]], false);
const SHOTS = [
  { a: 0, b: TURN, f: t => ({ pos: [1.2 + t * .15, .7, 2.2], look: at(t), fov: 30 }) },
  { a: TURN, b: REVEAL, f: t => ({ pos: orbit(t), look: at(t), fov: 45 }) },
  { a: REVEAL, b: LEN, f: t => { const u = smooth(REVEAL, LEN, t); return { pos: [mix(3, 5, u), mix(1.4, 3.2, u), mix(4, 7.5, u)], look: [0, .9, 0], fov: 38 }; } }];
run({ LEN, SHOTS, animate, hero: at, fade: t => smooth(0, .3, t) * (1 - smooth(LEN - .4, LEN - .05, t)) });
