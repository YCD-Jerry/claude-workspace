// What the giant is doing at film time t. Independent of the camera, so every
// shot films the same performance.
import { POSES, mixPose, pose } from './robot.js';
import { CUES } from './timeline.js';
import { clamp, lerp, smooth, smoother, easeIn, easeOut, easeInOut, hash1, sstep } from './util.js';

const K = POSES.kneel, S = POSES.stand;
// --- the rise, as key drawings (u = 0..1 through riseStart..riseEnd) -----------
const RISE = [
  [0.00, K, 'hold'],
  // anticipation: sinks, leans on the right fist
  [0.10, pose(K, { py: 3.82, wPitch: 0.44, hPitch: 0.4, aRx: -0.1, eR: -0.1, cR: 1.0, aLx: -0.58, eL: -0.95 }), 'io'],
  [0.15, pose(K, { py: 3.8, wPitch: 0.46, hPitch: 0.36, aRx: -0.1, eR: -0.08, cR: 1.0, aLx: -0.6, eL: -0.97 }), 'hold'],
  // weight rolls forward onto the planted left foot; the right knee tears free of the soil
  [0.30, pose(K, { px: 0.7, py: 5.0, pz: 1.5, pPitch: 0.36, pRoll: -0.05, wPitch: 0.5, wYaw: 0.1, hPitch: 0.2, aRx: -0.5, eR: -0.5, cR: 0.7, aLx: -0.75, aLz: 0.25, eL: -1.0, cL: 0.6,
    fRy: 1.3, fRz: -2.7, fRp: 1.25, kRdown: 0.6 }), 'io'],
  // right leg swings through
  [0.38, pose(K, { px: 0.9, py: 5.35, pz: 1.7, pPitch: 0.4, pRoll: -0.07, wPitch: 0.5, wYaw: 0.12, hPitch: 0.14, aRx: -0.2, eR: -0.75, cR: 0.6, aLx: -0.7, aLz: 0.3, eL: -0.9, cL: 0.6,
    fRx: -1.9, fRy: 2.5, fRz: -0.6, fRp: 0.55, fRyaw: -0.12, kRdown: 0, kRout: 0.3 }), 'io'],
  // right foot slams down (thud 1)
  [0.45, pose(K, { px: 0.5, py: 5.1, pz: 1.5, pPitch: 0.42, pRoll: 0, wPitch: 0.52, wYaw: 0.04, hPitch: 0.18, aRx: 0.1, eR: -0.5, cR: 0.6, aLx: -0.45, aLz: 0.32, eL: -0.7, cL: 0.6,
    fRx: -1.95, fRy: 1.0, fRz: 1.2, fRp: 0, fRyaw: -0.16, kRdown: 0, kRout: 0.3 }), 'in'],
  [0.49, pose(K, { px: 0.45, py: 4.85, pz: 1.5, pPitch: 0.45, wPitch: 0.56, wYaw: 0.03, hPitch: 0.24, aRx: 0.16, eR: -0.42, cR: 0.6, aLx: -0.35, aLz: 0.34, eL: -0.6, cL: 0.6,
    fRx: -1.95, fRy: 1.0, fRz: 1.2, fRp: 0, fRyaw: -0.16, kRdown: 0, kRout: 0.3 }), 'out'],
  // the long push: legs straighten, back uncurls
  [0.72, pose(S, { px: 0.2, py: 6.5, pz: 1.5, pPitch: 0.2, wPitch: 0.3, hPitch: 0.1, aLx: -0.12, aLz: 0.3, eL: -0.35, aRx: -0.05, aRz: 0.3, eR: -0.32,
    fLx: 1.95, fLz: 2.85, fLyaw: 0.12, fRx: -1.95, fRz: 1.2 }), 'io'],
  // left foot draws back under it
  [0.79, pose(S, { px: -0.25, py: 6.75, pz: 1.3, pPitch: 0.1, pRoll: 0.05, wPitch: 0.2, hPitch: 0.06, aLx: 0.1, aLz: 0.3, eL: -0.4, aRx: -0.1, aRz: 0.28, eR: -0.3,
    fLx: 1.9, fLy: 2.0, fLz: 2.0, fLp: 0.3, fRx: -1.95, fRz: 1.2 }), 'io'],
  [0.85, pose(S, { px: 0, py: 6.7, pz: 1.2, pPitch: 0.06, wPitch: 0.16, hPitch: 0.1, aLx: 0.08, aLz: 0.26, eL: -0.3, aRx: 0.05, aRz: 0.26, eR: -0.3,
    fLx: 1.9, fLy: 1.0, fLz: 1.35, fRx: -1.95, fRz: 1.2 }), 'in'],
  // overshoot and settle
  [0.92, pose(S, { py: 7.08, pz: 1.25, pPitch: -0.03, wPitch: -0.05, hPitch: -0.02, aLx: 0.12, aLz: 0.3, eL: -0.12, aRx: 0.12, aRz: 0.3, eR: -0.12, fLz: 1.35, fRz: 1.2 }), 'io'],
  [1.00, pose(S, { pz: 1.25, fLz: 1.35, fRz: 1.2 }), 'io'],
];
const STAND = RISE[RISE.length - 1][1];
function keyed(keys, u) {
  if (u <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (u <= keys[i][0]) {
      const a = keys[i - 1], b = keys[i]; let t = (u - a[0]) / (b[0] - a[0]);
      const e = b[2];
      t = e === 'hold' ? smooth(t) : e === 'in' ? easeIn(t, 2.2) : e === 'out' ? easeOut(t, 2.2) : easeInOut(t, 2.2);
      return mixPose(a[1], b[1], t);
    }
  }
  return keys[keys.length - 1][1];
}
const LOOKUP = pose(STAND, { wPitch: -0.14, hPitch: -0.62, hYaw: 0.05, aLz: 0.3, aRz: 0.3, aLx: 0.1, aRx: 0.1, eL: -0.25, eR: -0.25, cL: 0.3, cR: 0.3 });
const CROUCH = pose(STAND, { py: 6.1, pPitch: 0.12, wPitch: 0.05, hPitch: -0.55, aLx: 0.55, aRx: 0.55, aLz: 0.42, aRz: 0.42, eL: -0.7, eR: -0.7, cL: 1, cR: 1, kLout: 0.35, kRout: 0.35 });
export const FLY = pose(STAND, { py: 7.3, pPitch: 0.1, wPitch: -0.1, hPitch: -0.5, aLx: 0.75, aRx: 0.75, aLz: 0.5, aRz: 0.5, eL: -0.15, eR: -0.15, cL: 1, cR: 1,
  fLx: 1.3, fRx: -1.3, fLz: 0.9, fRz: 0.6, fLy: 0.75, fRy: 0.75, fLp: 0.9, fRp: 0.9, fLyaw: 0.05, fRyaw: -0.05, kLout: 0.1, kRout: 0.1 });

// drawings are held: `step` frames per drawing at 24 fps
export function drawingTime(t) {
  const f = Math.floor(t * 24 + 1e-4);
  let step = 2;
  if (t >= CUES.riseStart && t < CUES.riseEnd) step = 3;
  if (t >= CUES.launch - 0.3) step = 1;
  const q = Math.floor(f / step) * step;
  return { t: q / 24, index: Math.floor(q / step) + (step === 3 ? 5000 : 0) };
}

export function robotState(tRaw) {
  const { t, index } = drawingTime(tRaw);
  let P = K; let moving = false;
  // waking shudders before the rise
  if (t >= CUES.eyesOn + 0.6 && t < CUES.riseStart) {
    const u = sstep(CUES.eyesOn + 0.6, CUES.eyesOn + 2.2, t);
    P = pose(K, { hPitch: lerp(K.hPitch, 0.4, u), hYaw: lerp(K.hYaw, -0.02, u) });
    if (t >= CUES.trembleStart) {
      const v = sstep(CUES.trembleStart, CUES.trembleStart + 2.5, t); const sh = (hash1(index, 3) - 0.5) * 0.02 * v;
      P = pose(P, { wPitch: K.wPitch + sh - v * 0.03, cR: lerp(0.9, 1.0, v), cL: lerp(0.55, 0.75, v), hPitch: lerp(0.4, 0.33, v) + sh, eR: K.eR - v * 0.06 });
    }
    moving = true;
  }
  if (t >= CUES.riseStart) { P = keyed(RISE, clamp((t - CUES.riseStart) / (CUES.riseEnd - CUES.riseStart))); moving = t < CUES.riseEnd + 0.1; }
  if (t >= CUES.headUp - 0.4) { const u = easeInOut(clamp((t - (CUES.headUp - 0.4)) / 2.6), 2.4); P = mixPose(STAND, LOOKUP, u); moving = u > 0 && u < 1; }
  if (t >= CUES.ignite - 0.2) { const u = easeOut(clamp((t - (CUES.ignite - 0.2)) / 1.6), 2.5); P = mixPose(LOOKUP, CROUCH, u); moving = true; }
  if (t >= CUES.launch - 0.25) { const u = easeOut(clamp((t - (CUES.launch - 0.25)) / 0.3), 2); P = mixPose(CROUCH, FLY, u); moving = true; }

  // lights
  let heart = 0;
  for (const c of CUES.chestFlicker) if (tRaw >= c && tRaw < c + 0.13) heart = 0.55 + 0.35 * hash1(Math.floor(c * 10), 1);
  if (tRaw >= CUES.chestOn) { const u = clamp((tRaw - CUES.chestOn) / 1.2); heart = lerp(0.5, 0.92, u) + 0.08 * Math.sin((t - CUES.chestOn) * 5.2); }
  if (t >= CUES.riseStart) heart = 1.1;
  let eyes = 0, lids = 0;
  if (tRaw >= CUES.eyesOn - 0.25) {
    const e = tRaw - CUES.eyesOn;
    lids = e < 0 ? 0.12 : e < 0.35 ? 0.34 : e < 0.9 ? 0.5 : e < 1.3 ? 0.78 : 1;
    eyes = e < 0 ? 0 : e < 0.12 ? 0.6 : e < 0.25 ? 0.15 : e < 0.5 ? 0.7 : 1;
  }
  if (t >= CUES.headUp + 1.5) eyes = 1.25;
  if (t >= CUES.ignite) eyes = 1.5;
  let engines = 0;
  if (tRaw >= CUES.ignite) engines = clamp((tRaw - CUES.ignite) / 0.8) * 1.2 + (tRaw >= CUES.windRing - 0.2 ? 0.8 : 0);
  // how far down the sunlight has crept (world y of the terminator at the giant)
  const s0 = CUES.sunHitsFace - 1.4;
  const sunY = tRaw < s0 ? 60 : tRaw < s0 + 4.6 ? lerp(14.5, 9.0, smooth((tRaw - s0) / 4.6)) : tRaw < 27 ? lerp(9.0, 6.2, (tRaw - s0 - 4.6) / (27 - s0 - 4.6)) : lerp(6.2, -3, smooth(clamp((tRaw - 27) / 9)));
  return { P, heart, eyes, lids, engines, index, moving, sunY, t };
}
