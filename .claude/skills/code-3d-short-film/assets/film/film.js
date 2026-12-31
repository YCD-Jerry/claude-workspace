/* SAMPLE FILM, 12 s: a fox runs home through a house, all lamps go out one by one, and it lights them again.
   Keep the order of this file and replace the contents: times, sky and sets, cast, effects, light, camera, run().
   The times below also stand in sound/score_example.py: picture and sound are written from the same list. */
import { V3, K, mix, smooth, pulse, power, Builder, setSky, run } from './kit/core.js';
import { makeCritter, moodAt } from './kit/critter.js';
import { room, street, route, streetLamp } from './kit/places.js';
import { fall, burst, fireworks } from './kit/fx.js';

/* ---------- the times of the story, in seconds ---------- */
const LEN = 12, START = 1.5, DOOR1 = 3.2, DOOR2 = 5.4, LAMPS = [7.0, 7.3, 7.6, 7.9], BACK = 9.5;

/* ---------- sky and sets ---------- first the sky, then the rooms, then the street that leads through them */
setSky('night');
const den = room({ style: 'cottage', use: 'study', x: 0, group: 1, way: [[-4, 0], [0, 1.4], [4, 0]], doors: [{ side: 'left', at: 0 }, { side: 'right', at: 0 }] });
const town = street({ style: 'cottage', way: route([[-24, 1.5], [-10, .5]], den, [[9, -.4], [13, 0], [28, 3]]), rooms: [den], lamps: 0, strings: .6, group: 2 });
const B = new Builder(), POSTS = [[17.6, -1.3], [15.6, 1.9], [13.6, -1.75], [11.5, 1.3]];             // the lamps go out from far to near: each has its own power group
POSTS.forEach(([x, z], i) => streetLamp(B, { style: 'cottage', x, z, group: 3 + i, light: 1.2 })); B.mesh();

/* ---------- cast ---------- */
const fox = makeCritter({ species: 'fox', outfit: 'sweater', color: 0x2f6f62, scarf: 0xe0b040, holds: 'lantern' });
const PATH = [[-9.6, 0, .5], [-7, 0, .25], [-4.2, 0, 0], [-2, 0, .85], [0, 0, 1.3], [2, 0, .85], [4.2, 0, 0], [7, 0, -.3], [10.6, 0, .35]];
const way = fox.walk(PATH, K([[START - .1, 0], [START + .45, 1.0], [DOOR1, 5.45], [DOOR2, 14.4], [6.6, 20.0], [7.15, 20.75]]), { t0: 0, t1: 8 });      // metres along the path: also where the door sounds come from
const mood = t => moodAt([[0, 'neutral'], [.6, 'happy'], [7.1, 'surprised'], [7.6, 'scared'], [8.75, 'brave'], [BACK, 'happy']], t);

/* ---------- effects ---------- */
fall('fireflies', { group: 2 }); fall('dust', { group: 1 });
burst([11.5, 2.75, 1.3], { t: BACK, n: 260, speed: 2.2 });
fireworks([{ t: BACK + .35, at: [34, 9.5, 1] }, { t: BACK + .9, at: [40, 13, 4], size: 6, kind: 'willow' }, { t: BACK + 1.4, at: [36, 8, 5], size: 4, kind: 'heart', color: 0xff5070 }]);

/* ---------- light is part of the story ---------- power[group] 0..1 */
const EYES = K([[0, -7.5, .7, 1.5], [START, -7.5, .7, 1.5], [START + .3, 0, .8, 0], [6.8, 17, 1.2, 0], [8.2, 17, 1.5, 0], [8.35, 13.2, .75, -.35], [8.8, 13.2, .8, -.2], [9.2, 11.6, 2.4, 1.2], [10.3, 11.5, 2.4, 1.3], [10.8, 6.5, 1.5, 0]]);      // the point it looks at
const gaze = t => t > 1.8 && t < 6.6 ? undefined : EYES(t);
function animate(t) {
  const out = i => 1 - smooth(LAMPS[i], LAMPS[i] + .1, t), on = d => smooth(BACK + d, BACK + d + .25, t);
  [0, 1, 2, 3].forEach(i => power[3 + i] = Math.max(out(i), on((3 - i) * .12)));                       // back from near to far
  power[1] = Math.max(out(1), on(.5)); power[2] = Math.max((out(0) + out(1) + out(2) + out(3)) / 4, on(.45));      // the whole street darkens in four steps
  const w = way(t), reach = pulse(t, 8.9, BACK - .1, 10.2, 10.7);
  fox.act(t, { ...w, heading: t < 7 ? w.heading : w.heading + smooth(8.85, 9.25, t) * -.6 + smooth(10.3, 10.8, t) * 2.6, mood: mood(t), cheer: pulse(t, 10.3, 10.6, 11.7, 12.2), lift: reach,
    lookAt: gaze(t) });
}

/* ---------- camera ---------- one function per shot; time inside is film time. Positions with K(keys, false), lens and focus with K(keys) */
const at = (t, y = .6) => { const p = way(t).at; return [p[0], y, p[2]]; };
const runPos = K([[1.5, -11.6, 1.0, 1.7], [2.4, -9.6, 1.05, 1.1], [3.2, -6.9, 1.05, .3], [3.9, -4.3, 1.15, .05], [4.6, -1.5, 1.5, .5], [5.4, 1.7, 1.35, .45], [5.95, 5.0, 1.0, -.15], [6.5, 9.6, .8, -1.5], [7.0, 12.6, .75, -.75]], false);
const SHOTS = [
  { a: 0, b: START, f: t => ({ pos: [-8.2 + t * .12, .72, 1.45 - t * .1], look: [-9.55, .68, .5], fov: 34, focus: at(t, .7), aperture: .5 }) },                               // who it is
  { a: START, b: 7, f: t => { const w = at(t + .12), f = at(t); return { pos: runPos(t), look: [mix(w[0] + 1.2, f[0], smooth(5.6, 6.6, t)), .72, mix(w[2], f[2], smooth(5.6, 6.6, t))], fov: 52, focus: f, aperture: .25 }; } },      // one take through the house
  { a: 7, b: 8.3, f: t => ({ pos: [8.3 - (t - 7) * .2, .75, -.6], look: [13, 1.35, .2], fov: 50, focus: at(t), aperture: .3 }) },                                             // what goes wrong
  { a: 8.3, b: BACK, f: t => ({ pos: [12.35, .74, -.2 + (t - 8.3) * .12], look: [10.75, .72, .3], fov: 34, focus: at(t, .7), aperture: .5 }) },                                  // how it feels, and what it decides
  { a: BACK, b: LEN + 1, f: ending }];                                  // what changed
function ending(t) { const u = smooth(BACK + .3, LEN, t); return { pos: [mix(8.3, 7.0, u), mix(.8, 1.45, u), mix(-.75, -.35, u)], look: [mix(11, 12.5, u), mix(1.05, 1.5, u), mix(.55, .3, u)], fov: mix(46, 52, u), focus: at(t), aperture: .2 }; }
run({ LEN, SHOTS, animate, hero: t => V3(...at(t)), fade: t => smooth(0, .35, t) * (1 - smooth(LEN - .5, LEN - .05, t)) });
