// Shared timeline: picture and sound both read this. Times in seconds.
export const FPS = 24;
export const W = 1920, H = 1040;
export const SHOTS = [
  { id: 'wide_dawn',     t0: 0,    t1: 8 },    // misty forest before sunrise, kneeling giant far off
  { id: 'shoulder_bird', t0: 8,    t1: 15 },   // small bird lands on the mossy shoulder
  { id: 'face_sun',      t0: 15,   t1: 21.5 }, // first sun ray creeps over the weathered face
  { id: 'chest_light',   t0: 21.5, t1: 26.5 }, // faint light flickers on deep in the chest
  { id: 'eyes_open',     t0: 26.5, t1: 30 },   // eyes glow awake
  { id: 'tremble',       t0: 30,   t1: 34 },   // ground trembles, the bird flees
  { id: 'birds_burst',   t0: 34,   t1: 38 },   // flocks burst from the treetops
  { id: 'rise',          t0: 38,   t1: 51 },   // slow, heavy rise; soil, vines, leaves pour off
  { id: 'look_up',       t0: 51,   t1: 57 },   // lifts its head to the gap in the canopy
  { id: 'ignite',        t0: 57,   t1: 61 },   // engines ignite, ring of wind
  { id: 'launch',        t0: 61,   t1: 65 },   // explosive launch
  { id: 'sky',           t0: 65,   t1: 73 },   // tearing into the golden sky, curving trail
  { id: 'leaves',        t0: 73,   t1: 82 },   // leaves spiral down through sunbeams; quiet
];
export const CUES = {
  birdLand: 11.2,
  sunHitsFace: 17.0,
  chestFlicker: [22.6, 23.1, 23.45, 24.2],
  chestOn: 24.6,
  eyesOn: 27.6,
  trembleStart: 30.3,
  birdFlees: 31.2,
  birdsBurst: 34.2,
  riseStart: 38.8,
  riseEnd: 50.0,
  headUp: 53.0,
  ignite: 58.2,
  windRing: 59.4,
  launch: 61.8,
  skyEnter: 65.0,
  quiet: 73.0,
  end: 82.0,
};
export const DURATION = CUES.end;
export function shotAt(t) {
  for (const s of SHOTS) if (t >= s.t0 && t < s.t1) return s;
  return SHOTS[SHOTS.length - 1];
}
