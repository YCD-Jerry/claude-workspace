// Sound design: forest ambience, birds, and every picture cue. All times come from CUES / SHOTS.
import { CUES as C, SHOTS } from '../timeline.js';
import { Track, Rng, clamp, lerp } from './core.js';

const shot = (id) => SHOTS.find((s) => s.id === id) || { t0: 0, t1: 0 };

// relative levels of every element, in one place for mixing
const LV = {
  air: 0.1, gust: 0.07, birdsNear: 0.11, birdsFar: 0.05, hero: 0.13, flutter: 0.5, burstFlutter: 1.4,
  shimmer: 0.05, tick: 0.3, buzz: 0.6, hum: 0.065, heart: 0.18, eyes: 0.1, servo: 0.64,
  rumble: 0.2, rattle: 3.2, burstWash: 1.0, cries: 0.16,
  groan: 4.6, moan: 0.21, soil: 0.8, gravel: 3.4, leaves: 0.7, twang: 0.27, thud: 0.4,
  turbine: 0.063, whoomp: 0.6, wind: 1.9, roar: 0.4, crackle: 1.1, sub: 0.4, rustle: 0.7,
};

/** dry + reverb send */
function route(S, node, B, dry, wet, bus = 'sfx') {
  const d = S.gain(dry); node.connect(d); d.connect(B[bus]);
  if (wet > 0) { const w = S.gain(wet); node.connect(w); w.connect(B.rev); }
}

// ---------- generic gesture writers ----------
function chirp(v, t, f0, f1, dur, amp, att = 0.012) {
  v.f.set(t, f0).exp(t + dur, f1);
  const a = Math.min(att, dur * 0.35);
  v.g.hold(t).lin(t + a, amp).hold(t + dur * 0.65).lin(t + dur, 0);
  return t + dur;
}
function flutter(tr, r, t0, dur, rate, amp, shape) {
  let t = t0;
  tr.hold(t0);
  while (t < t0 + dur) {
    const per = (1 / rate) * r.range(0.8, 1.25), x = (t - t0) / dur;
    const a = amp * shape(x) * r.range(0.55, 1);
    tr.lin(t + per * 0.3, a).lin(t + per * 0.85, a * 0.07);
    t += per;
  }
  tr.lin(t + 0.04, 0);
}
function grains(tr, r, t0, t1, dens, amp, d0, d1) {
  let t = t0;
  while (t < t1) {
    const x = (t - t0) / (t1 - t0), d = dens(x);
    if (d < 0.05) { t += 0.04; continue; }
    const gd = r.range(d0, d1), a = amp(x) * (0.15 + 0.85 * Math.pow(r.next(), 2));
    tr.hold(t).lin(t + gd * 0.2, a).lin(t + gd, 0);
    t += Math.max(gd + 0.001, -Math.log(1 - r.next() * 0.999) / d);
  }
}
/** continuous, randomly fluctuating level following env(x) */
function rough(tr, r, t0, t1, env, step, depth) {
  tr.hold(t0);
  for (let t = t0; t < t1; t += step * r.range(0.6, 1.4)) tr.lin(t, env((t - t0) / (t1 - t0)) * (1 - depth * r.next()));
  tr.lin(t1, env(1));
}
const bump = (x, c, w) => Math.exp(-Math.pow((x - c) / w, 2));

// =====================================================================================================
const LV0 = { ...LV };
export function buildSfx(S, B, lv) {
  // mixing aid: `lv` = per-element level multipliers, {only: true} mutes everything not listed
  for (const k in LV0) LV[k] = LV0[k] * (lv ? (lv[k] ?? (lv.only ? 0 : 1)) : 1);
  ambience(S, B);
  birds(S, B);
  shimmer(S, B);
  chest(S, B);
  eyes(S, B);
  tremble(S, B);
  burst(S, B);
  rise(S, B);
  engines(S, B);
  quietLeaves(S, B);
}

// ---------- forest air ----------
function ambience(S, B) {
  const r = new Rng(11), end = C.end;
  const env = new Track(0);
  env.set(0, 0).lin(1.2, 1).hold(C.trembleStart).lin(C.trembleStart + 1.5, 0.55).hold(C.riseStart).lin(C.riseStart + 2, 0.35)
    .hold(C.headUp).lin(C.headUp + 2.5, 0.5).hold(C.ignite).lin(C.windRing, 0.2).hold(C.quiet - 1.5).lin(C.quiet + 2.5, 0.85)
    .hold(end - 3).lin(end - 0.2, 0);
  const g = new Track(0), fc = new Track(800);
  for (let t = 0; t < end; t += r.range(0.5, 1.1)) g.lin(t, env.valueAt(t) * r.range(0.72, 1));
  g.lin(end, 0);
  for (let t = 0; t < end; t += r.range(1.5, 3.5)) fc.lin(t, r.range(480, 1350));
  const nz = S.noise('pink', 0, end), lp = S.biquad('lowpass', 800, 0.5), hp = S.biquad('highpass', 90, 0.5), gn = S.gain(0);
  S.chain(nz, hp, lp, gn); S.auto(lp.frequency, fc); S.auto(gn.gain, g);
  route(S, gn, B, LV.air, 0.0, 'amb');

  // leafy gusts
  const gg = new Track(0), gf = new Track(3000), gp = new Track(0);
  let t = 2.5;
  while (t < end - 4) {
    const up = r.range(1.2, 2.8), dn = r.range(1.8, 3.5), a = r.range(0.35, 1) * env.valueAt(t + up);
    gg.hold(t).lin(t + up, a).lin(t + up + dn, 0.04 * a);
    gf.lin(t, r.range(2200, 3200)).lin(t + up, r.range(3200, 5200));
    gp.lin(t, r.range(-0.6, 0.6));
    t += up + dn + r.range(1.5, 6);
  }
  gg.lin(end - 0.3, 0);
  const n2 = S.noise('white', 0, end, 0.9), bp = S.biquad('bandpass', 3000, 0.7), g2 = S.gain(0), pn = S.pan(0);
  S.chain(n2, bp, g2, pn); S.auto(bp.frequency, gf); S.auto(g2.gain, gg); S.auto(pn.pan, gp);
  route(S, pn, B, LV.gust, 0.1, 'amb');
}

// ---------- birds ----------
const SPECIES = {
  tit(v, r, t, a) { // two or three falling whistles
    const n = r.next() < 0.3 ? 3 : 2, base = r.range(4100, 4600);
    for (let i = 0; i < n; i++) t = chirp(v, t, base * (1 - 0.2 * i), base * (0.985 - 0.2 * i), r.range(0.22, 0.32), a, 0.03) + r.range(0.07, 0.12);
    return t;
  },
  warbler(v, r, t, a) {
    const n = r.int(5, 10);
    for (let i = 0; i < n; i++) {
      const f0 = r.range(2800, 5600);
      t = chirp(v, t, f0, f0 * r.range(0.72, 1.38), r.range(0.05, 0.13), a * r.range(0.6, 1)) + r.range(0.025, 0.08);
    }
    return t;
  },
  trill(v, r, t, a) {
    const n = r.int(9, 18), f = r.range(5600, 6600);
    for (let i = 0; i < n; i++) t = chirp(v, t, f, f * 0.78, 0.038, a * (0.4 + 0.6 * Math.sin((Math.PI * (i + 1)) / (n + 1))), 0.006) + 0.03;
    return t;
  },
  dove(v, r, t, a) {
    const f = r.range(470, 540);
    for (const [d, k] of [[0.34, 1], [0.62, 1.04], [0.3, 0.97]]) t = chirp(v, t, f * k * 1.05, f * k * 0.95, d, a, 0.09) + 0.13;
    return t;
  },
  chiff(v, r, t, a) {
    const n = r.int(2, 4), f = r.range(2900, 3400);
    for (let i = 0; i < n; i++) t = chirp(v, t, f, f * 1.7, 0.07, a, 0.008) + r.range(0.14, 0.22);
    return t;
  },
  robin(v, r, t, a) { // slow fluting phrases
    const n = r.int(3, 5);
    let f = r.range(2200, 3000);
    for (let i = 0; i < n; i++) {
      const f1 = clamp(f * r.pick([0.8, 0.89, 1.12, 1.26, 1.5]), 1800, 3900);
      t = chirp(v, t, f, f1, r.range(0.14, 0.3), a * r.range(0.7, 1), 0.03) + r.range(0.04, 0.12);
      f = f1 * r.pick([1, 0.94, 1.06]);
    }
    return t;
  },
};

function birds(S, B) {
  const stopAt = C.trembleStart, Q = C.quiet, end = C.end;
  const mk = () => ({ f: new Track(3000), g: new Track(0) });
  // [species, pan, far?, first call, min gap, max gap, level]
  const cast = [
    ['robin', -0.65, true, 1.4, 5, 10, 1.0],
    ['trill', -0.15, true, 3.2, 6, 12, 0.8],
    ['dove', 0.35, true, 4.6, 8, 14, 1.3],
    ['tit', -0.5, false, 6.3, 5, 10, 0.9],
    ['warbler', 0.55, false, 9.4, 4, 9, 0.8],
    ['chiff', 0.2, true, 12.5, 5, 11, 0.9],
  ];
  const voices = cast.map(([sp, pan, far, first, g0, g1, lv], i) => {
    const v = mk(), r = new Rng(1000 + i * 37);
    let t = first;
    while (t < stopAt + 1) {
      const thin = t > C.sunHitsFace ? 1.35 : 1; // make room for the piano
      t = SPECIES[sp](v, r, t, lv) + r.range(g0, g1) * thin;
    }
    // the forest falls silent the instant the ground moves
    v.g.cut(stopAt).lin(stopAt + 0.012, 0);
    v.f.cut(stopAt);
    return { v, sp, pan, far, lv, r };
  });
  // a couple of them come back, shyly, in the last shot
  const back = [[0, 0.22, 0.75], [3, 0.5, 0.6], [1, 0.36, 0.45], [0, 0.68, 0.5]];
  for (const [i, f, a] of back) {
    const o = voices[i];
    SPECIES[o.sp](o.v, o.r, Q + f * (end - Q), o.lv * a);
  }
  const farBus = S.gain(1), nearBus = S.gain(1);
  const flp = S.biquad('lowpass', 5200, 0.5);
  farBus.connect(flp);
  route(S, flp, B, LV.birdsFar, LV.birdsFar * 2.2);
  route(S, nearBus, B, LV.birdsNear, LV.birdsNear * 0.5);
  for (const { v, pan, far, sp } of voices) {
    if (S.dead(v.g.lastT)) continue;
    const o = S.osc(sp === 'dove' ? 'sine' : 'bird', 3000, v.g.firstActive - 0.05, v.g.lastT + 0.1), g = S.gain(0), pn = S.pan(pan);
    S.auto(o.frequency, v.f); S.auto(g.gain, v.g);
    S.chain(o, g, pn, far ? farBus : nearBus);
  }

  // ---- the hero bird: lands, chirps, later bolts ----
  const r = new Rng(4242);
  const h = mk(), fl = new Track(0), fp = new Track(0.25), flf = new Track(2600);
  const L = C.birdLand;
  // wings in: decelerating flutter, arriving from the left
  flutter(fl, r, L - 0.75, 0.72, 19, 1, (x) => 0.35 + 0.65 * Math.sin(Math.PI * Math.min(1, x * 1.1)));
  fp.set(0, -0.5).hold(L - 0.75).lin(L, 0.25);
  flf.set(0, 2600);
  let t = L + 0.28;
  for (const [f0, f1, d, gap] of [[3600, 4700, 0.07, 0.07], [4300, 3500, 0.09, 0.2], [3700, 4900, 0.06, 0.06], [4600, 4000, 0.05, 0.05], [4000, 5200, 0.1, 0]])
    t = chirp(h, t, f0, f1, d, 1) + gap;
  t += 0.55;
  for (const [f0, f1, d, gap] of [[4200, 5000, 0.06, 0.06], [4800, 3900, 0.1, 0]]) t = chirp(h, t, f0, f1, d, 0.8) + gap;
  // a little commentary while the sun arrives
  for (const tt of [lerp(L, C.sunHitsFace, 0.55), C.sunHitsFace + 2.4, lerp(C.chestOn, C.eyesOn, 0.6)]) {
    if (tt < h.g.lastT + 0.3 || tt > C.trembleStart - 0.6) continue;
    let q = tt;
    for (let i = 0, n = r.int(2, 3); i < n; i++) { const f = r.range(3600, 4600); q = chirp(h, q, f, f * r.range(0.8, 1.3), r.range(0.05, 0.09), 0.55) + r.range(0.05, 0.1); }
  }
  // alarm: sharp, repeated, then gone
  const Fz = C.birdFlees;
  t = Fz - 0.1;
  for (let i = 0; i < 5; i++) t = chirp(h, t, 6400 - i * 150, 3600, 0.055, 1.25, 0.004) + 0.045;
  flutter(fl, r, Fz + 0.05, 1.15, 23, 1.3, (x) => Math.pow(1 - x, 1.2));
  fp.hold(Fz).lin(Fz + 1.2, 0.95);
  flf.hold(Fz).lin(Fz + 1.2, 1700);
  if (!S.dead(h.g.lastT)) {
    const o = S.osc('bird', 4000, h.g.firstActive - 0.05, h.g.lastT + 0.1), g = S.gain(0), pn = S.pan(0.22);
    S.auto(o.frequency, h.f); S.auto(g.gain, h.g); S.chain(o, g, pn);
    route(S, pn, B, LV.hero, LV.hero * 0.35);
  }
  if (!S.dead(fl.lastT)) {
    const nz = S.noise('white', fl.firstActive - 0.05, fl.lastT + 0.1), bp = S.biquad('bandpass', 2600, 0.8), hp = S.biquad('highpass', 500, 0.5), g = S.gain(0), pn = S.pan(0);
    S.chain(nz, bp, hp, g, pn); S.auto(g.gain, fl); S.auto(pn.pan, fp); S.auto(bp.frequency, flf);
    route(S, pn, B, LV.flutter, LV.flutter * 0.2);
  }
}

// ---------- sunHitsFace: glassy shimmer ----------
function shimmer(S, B) {
  const t = C.sunHitsFace, t1 = t + 5.2;
  if (S.dead(t1)) return;
  const g = new Track(0);
  g.set(0, 0).hold(t - 0.5).lin(t + 0.9, 1).lin(t + 2.2, 0.55).lin(t1, 0);
  const sum = S.gain(0); S.auto(sum.gain, g);
  // partials from the D major overtone glow, each a slowly beating pair
  [[2349.3, 1], [3520, 0.8], [4698.6, 0.55], [5919.9, 0.4], [7040, 0.22]].forEach(([f, a], i) => {
    for (const [d, p] of [[-1.3 - i * 0.4, -0.7], [1.1 + i * 0.5, 0.7]]) {
      const o = S.osc('sine', f + d, t - 0.6, t1 + 0.1), og = S.gain(a * 0.5), pn = S.pan(p * (i % 2 ? 1 : -1));
      S.chain(o, og, pn, sum);
    }
  });
  const ag = new Track(0);
  ag.set(0, 0).hold(t - 0.4).lin(t + 1.0, 0.5).lin(t + 3.5, 0);
  const nz = S.noise('white', t - 0.6, t + 3.7), hp = S.biquad('highpass', 7500, 0.7), ng = S.gain(0);
  S.chain(nz, hp, ng, sum); S.auto(ng.gain, ag);
  route(S, sum, B, LV.shimmer, LV.shimmer * 2.5);
}

// ---------- chest: flickers, then the hum and heartbeat ----------
function chest(S, B) {
  const r = new Rng(555);
  const tick = new Track(0), buzz = new Track(0), bf = new Track(100), bq = new Track(900);
  const fl = [].concat(C.chestFlicker);
  fl.forEach((t, i) => {
    const d = r.range(0.07, 0.16) + i * 0.02, f = 92 + i * 9;
    tick.hold(t - 0.002).lin(t, 1).exp(t + 0.012, 0.02).lin(t + 0.02, 0);
    bf.set(t, f * 0.8).lin(t + d, f * (1.1 + 0.05 * i));
    bq.set(t, r.range(700, 1500));
    // sputter: the lamp tries, stutters, dies
    buzz.hold(t).lin(t + 0.006, 0.9);
    let q = t + 0.02;
    while (q < t + d) { buzz.lin(q, r.range(0.25, 1)); q += r.range(0.008, 0.02); }
    buzz.lin(t + d, 0.5).lin(t + d + 0.03, 0);
    if (i === fl.length - 1 || r.next() < 0.5) { tick.hold(t + d).lin(t + d + 0.002, 0.5).exp(t + d + 0.012, 0.02).lin(t + d + 0.02, 0); }
  });
  const on = C.chestOn, off = C.riseStart + 2.5;
  // the catch: one firm clunk as it finally stays lit
  tick.hold(on - 0.004).lin(on, 1.2).exp(on + 0.02, 0.02).lin(on + 0.03, 0);
  bf.set(on, 110); bq.set(on, 600);
  buzz.hold(on).lin(on + 0.01, 0.8).exp(on + 0.5, 0.05).lin(on + 0.7, 0);
  if (!S.dead(buzz.lastT)) {
    const t0 = fl.length ? Math.min(fl[0], on) : on;
    const o = S.osc('sawtooth', 100, t0 - 0.1, buzz.lastT + 0.1), bp = S.biquad('bandpass', 900, 1.2), g = S.gain(0);
    S.auto(o.frequency, bf); S.auto(bp.frequency, bq); S.auto(g.gain, buzz); S.chain(o, bp, g);
    route(S, g, B, LV.buzz, LV.buzz * 0.25);
    const nz = S.noise('white', t0 - 0.1, on + 0.2), hp = S.biquad('highpass', 2500, 0.7), tg = S.gain(0), pn = S.pan(0.05);
    S.chain(nz, hp, tg, pn); S.auto(tg.gain, tick);
    route(S, pn, B, LV.tick, LV.tick * 0.3);
  }
  if (S.dead(off)) return;
  // warm hum fades up and settles
  const hg = new Track(0);
  hg.set(0, 0).hold(on).lin(on + 0.5, 0.55).lin(on + 1.6, 1).lin(on + 3, 0.7).hold(C.trembleStart).lin(C.riseStart, 0.9).lin(off, 0);
  const hf = new Track(55);
  hf.set(0, 50).hold(on).lin(on + 1.6, 55).hold(C.trembleStart).lin(C.riseStart, 61);
  const ho = S.osc('hum', 55, on - 0.05, off + 0.1), ho2 = S.osc('hum', 110.4, on - 0.05, off + 0.1), g2 = S.gain(0.5), lp = S.biquad('lowpass', 520, 0.6), g = S.gain(0);
  S.auto(ho.frequency, hf); S.auto(ho2.frequency, hf.scaled(2.007));
  S.chain(ho, lp); S.chain(ho2, g2, lp); S.chain(lp, g); S.auto(g.gain, hg);
  route(S, g, B, LV.hum, LV.hum * 0.3);
  // heartbeat: lub-dub, quickening as the ground begins to shake
  const hb = new Track(0), hbf = new Track(60);
  let t = on + 0.9;
  while (t < C.riseStart - 0.3) {
    const x = clamp((t - C.trembleStart) / Math.max(0.1, C.riseStart - C.trembleStart), 0, 1);
    const a = t < C.trembleStart ? 1 : 1 - 0.3 * x;
    for (const [dt, k, f] of [[0, 1, 74], [0.19, 0.7, 62]]) {
      hbf.set(t + dt, f * 1.5).exp(t + dt + 0.05, f);
      hb.hold(t + dt).lin(t + dt + 0.012, a * k).exp(t + dt + 0.15, a * k * 0.05).lin(t + dt + 0.17, 0);
    }
    t += lerp(1.18, 0.78, x);
  }
  const bo = S.osc('sine', 60, on, C.riseStart + 0.2), bo2 = S.osc('triangle', 120, on, C.riseStart + 0.2), b2g = S.gain(0.35), bg = S.gain(0);
  S.auto(bo.frequency, hbf); S.auto(bo2.frequency, hbf.scaled(2));
  S.chain(bo, bg); S.chain(bo2, b2g, bg); S.auto(bg.gain, hb);
  route(S, bg, B, LV.heart, LV.heart * 0.12);
}

// ---------- eyes: two rising tones + a small servo ----------
function eyes(S, B) {
  const t = C.eyesOn;
  if (S.dead(t + 3)) return;
  const tones = [[t, 440, 587.33, -0.25], [t + 0.42, 587.33, 739.99, 0.25]];
  for (const [t0, f0, f1, p] of tones) {
    const f = new Track(f0), g = new Track(0);
    f.set(0, f0).hold(t0).exp(t0 + 0.5, f1);
    g.set(0, 0).hold(t0).lin(t0 + 0.18, 1).lin(t0 + 0.6, 0.6).exp(t0 + 1.7, 0.01).lin(t0 + 1.9, 0);
    const o = S.osc('sine', f0, t0 - 0.05, t0 + 2), o2 = S.osc('triangle', f0 * 2, t0 - 0.05, t0 + 2), g2 = S.gain(0.12), gn = S.gain(0), pn = S.pan(p);
    S.auto(o.frequency, f); S.auto(o2.frequency, f.scaled(2.003)); S.auto(gn.gain, g);
    S.chain(o, gn); S.chain(o2, g2, gn); S.chain(gn, pn);
    route(S, pn, B, LV.eyes, LV.eyes * 1.2);
  }
  servoVoice(S, B, [[t - 0.05, 0.75, 180, 420, 0.55], [t + 0.42, 0.6, 240, 520, 0.45]], 0.0);
}

/** small/large servo whirr: [t, dur, f0, f1, amp] */
function servoVoice(S, B, evs, pan, q = 4, mult = 6) {
  const f = new Track(200), g = new Track(0), r = new Rng(909 + Math.floor(evs[0][0] * 10));
  let t1 = 0;
  for (const [t, d, f0, f1, a] of evs) {
    f.set(t, f0);
    for (let x = 0.1; x <= 1.001; x += 0.1) f.lin(t + d * x, lerp(f0, f1, Math.pow(x, 0.7)) * (1 + 0.025 * r.bi()));
    g.hold(t).lin(t + Math.min(0.08, d * 0.2), a).hold(t + d * 0.8).lin(t + d, 0);
    t1 = t + d;
  }
  if (S.dead(t1)) return;
  const o = S.osc('sawtooth', 200, evs[0][0] - 0.05, t1 + 0.1), o2 = S.osc('square', 200, evs[0][0] - 0.05, t1 + 0.1), o2g = S.gain(0.4);
  const bp = S.biquad('bandpass', 1200, q), gn = S.gain(0), pn = S.pan(pan);
  S.auto(o.frequency, f); S.auto(o2.frequency, f.scaled(1.498)); S.auto(bp.frequency, f.scaled(mult)); S.auto(gn.gain, g);
  S.chain(o, bp); S.chain(o2, o2g, bp); S.chain(bp, gn, pn);
  route(S, pn, B, LV.servo, LV.servo * 0.5);
}

// ---------- tremble + rise rumble, rattles ----------
function tremble(S, B) {
  const T0 = C.trembleStart, R0 = C.riseStart, R1 = C.riseEnd, D = R1 - R0, off = R1 + 2.2;
  if (S.dead(off)) return;
  const r = new Rng(321);
  const env = new Track(0);
  env.set(0, 0).hold(T0).lin(T0 + 0.25, 0.16).lin(C.birdsBurst, 0.42).lin(R0, 0.62).lin(R0 + 0.4, 0.85).hold(R1 - 0.5).lin(R1 + 0.4, 0.4).lin(off, 0);
  const g = new Track(0);
  g.set(0, 0).hold(T0);
  for (let t = T0 + 0.05; t < off; t += r.range(0.07, 0.16)) g.lin(t, env.valueAt(t) * r.range(0.6, 1));
  g.lin(off, 0);
  // sub layer (felt)
  const nz = S.noise('brown', T0 - 0.1, off + 0.1), lp = S.biquad('lowpass', 95, 0.9), sg = S.gain(0);
  S.chain(nz, lp, sg); S.auto(sg.gain, g.scaled(1.7));
  // body layer 80–200 Hz (heard on small speakers)
  const n2 = S.noise('brown', T0 - 0.1, off + 0.1, 1.3), bp = S.biquad('bandpass', 135, 0.9), bg = S.gain(0);
  S.chain(n2, bp, bg); S.auto(bg.gain, g.scaled(3.2));
  // two slow beating sines, like a huge mass shifting
  const og = S.gain(0); S.auto(og.gain, env.scaled(0.22));
  for (const [f, a] of [[41, 1], [47.5, 0.8], [83, 0.4], [97, 0.3]]) { const o = S.osc('sine', f, T0 - 0.1, off + 0.1), a2 = S.gain(a); S.chain(o, a2, og); }
  const sum = S.gain(1); sg.connect(sum); bg.connect(sum); og.connect(sum);
  route(S, sum, B, LV.rumble, LV.rumble * 0.1);

  // rattles: pebbles, loose plates
  const rt = new Track(0), rf = new Track(3200), rp = new Track(0);
  rt.set(0, 0).hold(T0);
  let t = T0 + 0.15;
  while (t < R0 + D * 0.3) {
    const n = r.int(3, 9), a = clamp(0.3 + (t - T0) / (R0 - T0) * 0.7, 0, 1);
    rf.set(t, r.pick([1100, 1900, 2600, 3400, 4300])); rp.set(t, r.range(-0.7, 0.7));
    let q = t;
    for (let i = 0; i < n; i++) { const d = r.range(0.012, 0.03); rt.hold(q).lin(q + 0.002, a * r.range(0.3, 1)).lin(q + d, 0); q += d + r.range(0.01, 0.05); }
    t = q + r.range(0.12, 0.6);
  }
  const n3 = S.noise('white', T0, t + 0.1), rb = S.biquad('bandpass', 3200, 6), rg = S.gain(0), pn = S.pan(0);
  S.chain(n3, rb, rg, pn); S.auto(rb.frequency, rf); S.auto(rg.gain, rt); S.auto(pn.pan, rp);
  route(S, pn, B, LV.rattle, LV.rattle * 0.25);
}

// ---------- birdsBurst ----------
function burst(S, B) {
  const t = C.birdsBurst, t1 = t + 4.2;
  if (S.dead(t1)) return;
  const r = new Rng(808);
  // three layers of wings at different distances
  [[13, -0.75, 1700, 1.0, 0], [16.5, 0.1, 2300, 0.8, 0.12], [19, 0.7, 2900, 0.7, 0.3], [11, 0.4, 1200, 0.8, 0.5]].forEach(([rate, pan, fc, a, dl]) => {
    const tr = new Track(0), pp = new Track(pan);
    tr.set(0, 0);
    flutter(tr, r, t + dl, 3.2, rate, a, (x) => Math.min(1, x * 5) * Math.pow(1 - x, 1.4));
    pp.set(0, pan).hold(t).lin(t + 3.4, pan * 0.3);
    const nz = S.noise('white', t, t1), bp = S.biquad('bandpass', fc, 0.9), g = S.gain(0), pn = S.pan(pan);
    S.chain(nz, bp, g, pn); S.auto(g.gain, tr); S.auto(pn.pan, pp);
    route(S, pn, B, LV.burstFlutter, LV.burstFlutter * 0.5);
  });
  // the wash: hundreds of wings as one rising rush
  const wg = new Track(0), wf = new Track(900);
  wg.set(0, 0).hold(t - 0.05).lin(t + 0.35, 1).lin(t + 1.4, 0.6).lin(t + 3.8, 0);
  wf.set(0, 700).hold(t).exp(t + 1.2, 2600).exp(t + 3.8, 4200);
  const nz = S.noise('pink', t - 0.1, t1), bp = S.biquad('bandpass', 900, 0.6), g = S.gain(0);
  S.chain(nz, bp, g); S.auto(bp.frequency, wf); S.auto(g.gain, wg);
  route(S, g, B, LV.burstWash, LV.burstWash * 0.5);
  // distant cries scattering
  for (let k = 0; k < 3; k++) {
    const v = { f: new Track(2500), g: new Track(0) }, p = new Track(0);
    let q = t + 0.1 + k * 0.17;
    while (q < t + 3.3) {
      const f = r.range(1900, 3300), a = Math.pow(1 - (q - t) / 3.4, 0.8) * r.range(0.5, 1);
      p.set(q, r.range(-0.9, 0.9));
      q = chirp(v, q, f * 1.25, f * 0.8, r.range(0.09, 0.2), a, 0.015) + r.range(0.12, 0.55);
    }
    const o = S.osc('bird', 2500, t, q + 0.1), gn = S.gain(0), pn = S.pan(0);
    S.auto(o.frequency, v.f); S.auto(gn.gain, v.g); S.auto(pn.pan, p); S.chain(o, gn, pn);
    route(S, pn, B, LV.cries, LV.cries * 1.6);
  }
}

// ---------- the rise ----------
function rise(S, B) {
  const R0 = C.riseStart, R1 = C.riseEnd, D = R1 - R0, at = (x) => R0 + x * D;
  const H = C.headUp;
  const r = new Rng(2024);
  const plants = [0.45, 0.85];

  // --- groans: a slow irregular sawtooth (stick-slip) through sliding high-Q steel resonances ---
  const groanVoice = (evs, res, pan, seed) => {
    const rr = new Rng(seed);
    const f = new Track(50), g = new Track(0), k = new Track(1);
    let tEnd = 0;
    for (const [t, d, path, a] of evs) {
      f.set(t, path[0]);
      const n = Math.floor(d / 0.11);
      for (let i = 1; i <= n; i++) {
        const x = i / n, pos = x * (path.length - 1), j = Math.min(path.length - 2, Math.floor(pos));
        const base = lerp(path[j], path[j + 1], pos - j);
        const tt = t + d * x;
        if (rr.next() < 0.14) f.set(tt, base * rr.range(0.82, 1.2)); // the steel slips
        else f.lin(tt, base * rr.range(0.94, 1.06));
      }
      k.set(t, rr.range(0.85, 1.1)).lin(t + d * 0.5, rr.range(0.9, 1.3)).lin(t + d, rr.range(0.75, 1.1));
      g.hold(t).lin(t + Math.min(0.35, d * 0.25), a);
      for (let q = t + 0.4; q < t + d * 0.8; q += rr.range(0.1, 0.25)) g.lin(q, a * rr.range(0.55, 1));
      g.lin(t + d, 0);
      tEnd = t + d;
    }
    if (S.dead(tEnd)) return;
    const t0 = evs[0][0];
    const o = S.osc('sawtooth', 50, t0 - 0.05, tEnd + 0.1), pre = S.gain(1), gn = S.gain(0), pn = S.pan(pan);
    S.auto(o.frequency, f); o.connect(pre);
    for (const [fr, q, a] of res) {
      const bp = S.biquad('bandpass', fr, q), bg = S.gain(a);
      S.auto(bp.frequency, k.scaled(fr)); S.chain(pre, bp, bg, gn);
    }
    S.auto(gn.gain, g); S.chain(gn, pn);
    route(S, pn, B, LV.groan, LV.groan * 0.55);
  };
  groanVoice([
    [at(0.0), D * 0.25, [44, 36, 57, 49, 40], 1],
    [at(0.33), D * 0.24, [38, 61, 50, 68, 43], 1],
    [at(0.63), D * 0.21, [52, 36, 45, 72], 0.9],
    [H - 0.1, 2.6, [58, 74, 66, 88, 80], 0.2], // headUp: one long gentle creak
  ], [[190, 14, 1], [430, 18, 0.9], [760, 20, 0.7], [1240, 22, 0.5], [2100, 16, 0.22]], -0.35, 71);
  groanVoice([
    [at(0.14), D * 0.2, [72, 96, 82, 61], 0.8],
    [at(0.5), D * 0.17, [88, 62, 104, 77], 0.85],
    [at(0.79), D * 0.2, [112, 84, 62, 47], 0.9],
  ], [[310, 16, 1], [640, 20, 0.8], [1080, 24, 0.7], [1730, 22, 0.5], [2900, 14, 0.2]], 0.4, 72);

  // --- whale / old-ship moans ---
  {
    const f = new Track(90), g = new Track(0), evs = [
      [at(0.06), D * 0.27, [82, 123, 110, 92], 1],
      [at(0.42), D * 0.26, [65, 98, 73, 110], 1],
      [at(0.71), D * 0.27, [98, 147, 131, 165], 0.9],
    ];
    for (const [t, d, path, a] of evs) {
      f.set(t, path[0]);
      const n = Math.floor(d / 0.09);
      for (let i = 1; i <= n; i++) {
        const x = i / n, pos = x * (path.length - 1), j = Math.min(path.length - 2, Math.floor(pos));
        const s = pos - j, sm = s * s * (3 - 2 * s);
        f.lin(t + d * x, lerp(path[j], path[j + 1], sm) * (1 + 0.012 * Math.sin(i * 1.9) + 0.01 * r.bi()));
      }
      g.hold(t).lin(t + d * 0.3, a).lin(t + d * 0.7, a * 0.8).lin(t + d, 0);
    }
    if (!S.dead(R1 + 0.5)) {
      const o = S.osc('moan', 90, R0 - 0.05, R1 + 0.6), o2 = S.osc('moan', 90, R0 - 0.05, R1 + 0.6, 14), lp = S.biquad('lowpass', 1100, 1.5), gn = S.gain(0);
      S.auto(o.frequency, f); S.auto(o2.frequency, f.scaled(1.503)); S.auto(gn.gain, g);
      const o2g = S.gain(0.35); S.chain(o, lp); S.chain(o2, o2g, lp); S.chain(lp, gn);
      route(S, gn, B, LV.moan, LV.moan * 0.9);
    }
  }

  // --- servo strain: two long pushes that sag at each foot plant ---
  servoVoice(S, B, [
    [at(0.02), D * 0.42, 62, 118, 0.9], [at(0.45) + 0.05, D * 0.08, 118, 70, 0.5],
    [at(0.52), D * 0.32, 70, 140, 1.0], [at(0.85) + 0.05, D * 0.12, 140, 60, 0.6],
    [H, 2.2, 150, 230, 0.45],
  ], -0.1, 3, 9);

  // --- debris: soil pours, gravel skitters, leaves hiss ---
  const dens = (x) => 0.25 + bump(x, 0.07, 0.09) + 0.8 * bump(x, 0.3, 0.12) + 1.0 * bump(x, 0.5, 0.07) + 0.7 * bump(x, 0.7, 0.1) + 0.9 * bump(x, 0.9, 0.06);
  const tail = R1 + 1.6;
  if (!S.dead(tail)) {
    const fade = (t) => (t > R1 ? Math.max(0, 1 - (t - R1) / 1.5) : 1);
    // soil: continuous dull pouring
    const so = new Track(0);
    so.set(0, 0); rough(so, r, R0, tail, (x) => { const t = R0 + x * (tail - R0); return 0.55 * dens((t - R0) / D) * fade(t) * Math.min(1, x * 12); }, 0.045, 0.75);
    so.lin(tail + 0.1, 0);
    const n1 = S.noise('brown', R0 - 0.05, tail + 0.2, 1.6), bp1 = S.biquad('bandpass', 520, 0.6), g1 = S.gain(0), p1 = S.pan(-0.2);
    S.chain(n1, bp1, g1, p1); S.auto(g1.gain, so.scaled(3));
    route(S, p1, B, LV.soil, LV.soil * 0.15);
    // gravel: two grain streams left/right
    for (const [pan, fc, seed] of [[-0.6, 1900, 1], [0.55, 2700, 2]]) {
      const rr = new Rng(600 + seed), tr = new Track(0), ff = new Track(fc);
      tr.set(0, 0);
      grains(tr, rr, R0 + 0.1, tail, (x) => 38 * dens(x * (tail - R0) / D), (x) => dens(x * (tail - R0) / D) * fade(R0 + x * (tail - R0)), 0.006, 0.03);
      for (let t = R0; t < tail; t += 0.15) ff.set(t, fc * rr.range(0.6, 1.6));
      const nz = S.noise('white', R0, tail + 0.2), bp = S.biquad('bandpass', fc, 2.2), g = S.gain(0), pn = S.pan(pan);
      S.chain(nz, bp, g, pn); S.auto(g.gain, tr); S.auto(bp.frequency, ff);
      route(S, pn, B, LV.gravel, LV.gravel * 0.2);
    }
    // leaves: bright soft swishes
    const lv = new Track(0);
    lv.set(0, 0); rough(lv, r, R0 + 0.3, tail, (x) => { const t = R0 + 0.3 + x * (tail - R0 - 0.3); return 0.6 * dens((t - R0) / D) * fade(t) * Math.min(1, x * 8); }, 0.07, 0.85);
    lv.lin(tail + 0.1, 0);
    const n3 = S.noise('white', R0, tail + 0.2, 1.1), hp3 = S.biquad('highpass', 4200, 0.6), g3 = S.gain(0), p3 = S.pan(0.25);
    S.chain(n3, hp3, g3, p3); S.auto(g3.gain, lv);
    route(S, p3, B, LV.leaves, LV.leaves * 0.25);
  }

  // --- vines snapping ---
  {
    const f = new Track(500), g = new Track(0), p = new Track(0), sn = new Track(0);
    const xs = [0.09, 0.2, 0.27, 0.38, 0.47, 0.58, 0.66, 0.76, 0.88, 0.93];
    for (const x of xs) {
      const t = at(x + r.range(-0.012, 0.012)), f0 = r.range(420, 980), a = r.range(0.6, 1);
      p.set(t, r.range(-0.8, 0.8));
      f.set(t, f0 * 1.6).exp(t + 0.035, f0).exp(t + 0.3, f0 * 0.62);
      g.hold(t).lin(t + 0.002, a).exp(t + 0.09, a * 0.25).exp(t + 0.32, 0.004).lin(t + 0.34, 0);
      sn.hold(t).lin(t + 0.001, a).exp(t + 0.02, 0.01).lin(t + 0.026, 0);
    }
    if (!S.dead(R1)) {
      const o = S.osc('triangle', 500, R0, R1 + 0.5), o2 = S.osc('sawtooth', 500, R0, R1 + 0.5), o2g = S.gain(0.25), gn = S.gain(0), pn = S.pan(0);
      const nz = S.noise('white', R0, R1 + 0.5), hp = S.biquad('highpass', 1800, 0.7), ng = S.gain(0);
      S.auto(o.frequency, f); S.auto(o2.frequency, f.scaled(2.76)); S.auto(gn.gain, g); S.auto(ng.gain, sn); S.auto(pn.pan, p);
      S.chain(o, gn); S.chain(o2, o2g, gn); S.chain(gn, pn); S.chain(nz, hp, ng, pn);
      route(S, pn, B, LV.twang, LV.twang * 0.5);
    }
  }

  // --- foot plants: big low thuds ---
  if (!S.dead(R1 + 2)) {
    const f = new Track(60), g = new Track(0), ng = new Track(0), nf = new Track(300);
    plants.forEach((x, i) => {
      const t = at(x), a = i ? 1 : 0.9;
      f.set(t, 105).exp(t + 0.09, 52).exp(t + 0.7, 31);
      g.hold(t).lin(t + 0.006, a).exp(t + 0.35, a * 0.4).exp(t + 1.3, 0.004).lin(t + 1.4, 0);
      nf.set(t, 1400).exp(t + 0.25, 180);
      ng.hold(t).lin(t + 0.004, a).exp(t + 0.18, a * 0.25).exp(t + 0.7, 0.004).lin(t + 0.75, 0);
    });
    const t0 = at(plants[0]) - 0.05, t1 = at(plants[1]) + 1.6;
    const o = S.osc('sine', 60, t0, t1), o2 = S.osc('triangle', 120, t0, t1), o2g = S.gain(0.45), gn = S.gain(0);
    const nz = S.noise('brown', t0, t1, 1.5), lp = S.biquad('lowpass', 300, 0.7), nn = S.gain(0), sum = S.gain(1);
    S.auto(o.frequency, f); S.auto(o2.frequency, f.scaled(2)); S.auto(gn.gain, g);
    S.auto(lp.frequency, nf); S.auto(nn.gain, ng.scaled(3.5));
    S.chain(o, gn); S.chain(o2, o2g, gn); S.chain(gn, sum); S.chain(nz, lp, nn, sum);
    route(S, sum, B, LV.thud, LV.thud * 0.3);
  }
}

// ---------- ignite, wind ring, launch ----------
function engines(S, B) {
  const I = C.ignite, W = C.windRing, L = C.launch, K = C.skyEnter, Q = C.quiet;
  const off = Q + 2;
  if (S.dead(off)) return;
  const r = new Rng(6061);
  const WH = W - 0.1; // the whoomp lands a hair before the ring leaves

  // --- turbine whine: spool up, hold, scream away with the Doppler ---
  {
    const f = new Track(80), g = new Track(0);
    f.set(0, 80).hold(I).exp(lerp(I, WH, 0.55), 520).exp(WH, 1500).exp(L, 2500).exp(L + 0.4, 4300).exp(L + 1.6, 2100).exp(K + 1.5, 900).exp(K + 5, 500);
    g.set(0, 0).hold(I).lin(I + 0.25, 0.25).lin(WH, 1).lin(W + 0.3, 0.75).lin(L, 1).lin(L + 0.4, 1.3).exp(K, 0.25).exp(K + 3, 0.03).lin(K + 5, 0);
    const o = S.osc('sawtooth', 80, I - 0.05, K + 5.1), o2 = S.osc('sawtooth', 80, I - 0.05, K + 5.1), o2g = S.gain(0.6);
    const nz = S.noise('white', I - 0.05, K + 5.1), bp = S.biquad('bandpass', 400, 9), ng = S.gain(5);
    const lp = S.biquad('lowpass', 7000, 0.5), gn = S.gain(0);
    S.auto(o.frequency, f); S.auto(o2.frequency, f.scaled(1.507)); S.auto(bp.frequency, f.scaled(1.0)); S.auto(gn.gain, g);
    S.chain(o, lp); S.chain(o2, o2g, lp); S.chain(nz, bp, ng, lp); S.chain(lp, gn);
    route(S, gn, B, LV.turbine, LV.turbine * 0.8);
    // low mechanical spin underneath, so the spool-up has weight
    const sf = new Track(30), sg = new Track(0);
    sf.set(0, 28).hold(I).exp(WH, 150).exp(L, 210);
    sg.set(0, 0).hold(I).lin(I + 0.3, 0.6).lin(WH, 1).lin(L, 0.8).lin(L + 0.5, 0);
    const so = S.osc('sawtooth', 30, I - 0.05, L + 0.6), slp = S.biquad('lowpass', 600, 2), sgn = S.gain(0);
    S.auto(so.frequency, sf); S.auto(slp.frequency, sf.scaled(4)); S.auto(sgn.gain, sg); S.chain(so, slp, sgn);
    route(S, sgn, B, LV.turbine * 2.2, LV.turbine);
  }

  // --- roar: ignition whoomp -> burn -> launch explosion -> receding into the sky ---
  {
    const env = new Track(0), fc = new Track(200);
    env.set(0, 0).hold(WH - 0.02).lin(WH + 0.05, 0.55).exp(WH + 0.45, 0.2).lin(L - 0.05, 0.34)
      .lin(L + 0.03, 1).hold(L + 0.7).exp(K, 0.22).exp(K + 3, 0.05).exp(Q, 0.015).lin(off, 0);
    fc.set(0, 120).hold(WH - 0.02).exp(WH + 0.07, 1300).exp(WH + 0.5, 420).exp(L - 0.05, 620)
      .exp(L + 0.04, 8500).exp(L + 1.2, 3000).exp(K, 1300).exp(K + 4, 520).exp(Q, 300);
    const g = new Track(0);
    g.set(0, 0).hold(WH - 0.02);
    for (let t = WH; t < off; t += r.range(0.03, 0.07)) g.lin(t, env.valueAt(t) * r.range(0.72, 1));
    g.lin(off, 0);
    const n1 = S.noise('brown', WH - 0.1, off + 0.1, 1.4), n2 = S.noise('pink', WH - 0.1, off + 0.1), n2g = S.gain(0.8);
    const lp = S.biquad('lowpass', 200, 0.8), gn = S.gain(0), sh = S.biquad('lowshelf', 160, 0.7, 5);
    S.chain(n1, lp); S.chain(n2, n2g, lp); S.chain(lp, sh, gn);
    S.auto(lp.frequency, fc); S.auto(gn.gain, g.scaled(3));
    route(S, gn, B, LV.roar, LV.roar * 0.22);

    // whoomp body + launch sub drop on one sine pair
    const f = new Track(60), sg = new Track(0);
    f.set(0, 60).set(WH, 120).exp(WH + 0.12, 55).exp(WH + 0.7, 36).set(L, 130).exp(L + 0.25, 70).exp(L + 1.5, 29);
    sg.set(0, 0).hold(WH).lin(WH + 0.012, 0.7 * LV.whoomp).exp(WH + 0.5, 0.12).exp(WH + 1.0, 0.004).lin(WH + 1.05, 0)
      .hold(L).lin(L + 0.01, LV.sub).hold(L + 0.5).exp(L + 2.0, 0.08).exp(L + 2.8, 0.004).lin(L + 2.9, 0);
    const o = S.osc('sine', 60, WH - 0.05, L + 3), o2 = S.osc('triangle', 120, WH - 0.05, L + 3), o2g = S.gain(0.4), sgn = S.gain(0);
    S.auto(o.frequency, f); S.auto(o2.frequency, f.scaled(2)); S.auto(sgn.gain, sg);
    S.chain(o, sgn); S.chain(o2, o2g, sgn);
    route(S, sgn, B, 1, 0.12);
  }

  // --- wind ring: a wall of air leaving the centre and sweeping out past both ears ---
  {
    const g = new Track(0), fc = new Track(300), pw = new Track(0);
    g.set(0, 0).hold(W - 0.03).lin(W + 0.14, 1).lin(W + 0.6, 0.7).exp(W + 2.3, 0.03).lin(W + 2.6, 0);
    fc.set(0, 250).hold(W - 0.03).exp(W + 0.35, 2600).exp(W + 1.1, 1400).exp(W + 2.5, 500);
    pw.set(0, 0).hold(W).lin(W + 0.9, 1);
    for (const sgn of [-1, 1]) {
      const nz = S.noise(sgn < 0 ? 'white' : 'pink', W - 0.1, W + 2.7, sgn < 0 ? 1 : 1.7), bp = S.biquad('bandpass', 300, 0.55), gn = S.gain(0), pn = S.pan(0);
      const mono = S.gain(1); mono.channelCount = 1; mono.channelCountMode = 'explicit';
      S.chain(nz, mono, bp, gn, pn);
      S.auto(bp.frequency, fc.scaled(sgn < 0 ? 1 : 1.25)); S.auto(gn.gain, g.scaled(sgn < 0 ? 1 : 2.2)); S.auto(pn.pan, pw.scaled(sgn * 0.95));
      route(S, pn, B, LV.wind, LV.wind * 0.3);
    }
  }

  // --- crackle: afterburner tearing ---
  {
    const tr = new Track(0);
    tr.set(0, 0);
    grains(tr, new Rng(717), W, L, () => 14, (x) => 0.18 + 0.15 * x, 0.003, 0.012);
    grains(tr, new Rng(718), L, K + 2.5, (x) => 75 * Math.pow(1 - x, 1.5) + 4, (x) => Math.pow(1 - x, 1.7) + 0.03, 0.003, 0.014);
    const nz = S.noise('white', W - 0.05, K + 2.7), hp = S.biquad('highpass', 1300, 0.7), lp = S.biquad('lowpass', 9000, 0.5), gn = S.gain(0);
    S.chain(nz, hp, lp, gn); S.auto(gn.gain, tr.scaled(2.5));
    route(S, gn, B, LV.crackle, LV.crackle * 0.3);
  }
}

// ---------- last shot: leaves coming down ----------
function quietLeaves(S, B) {
  const Q = C.quiet, E = C.end, span = E - Q;
  if (S.dead(E)) return;
  const r = new Rng(9090);
  [[0.1, -0.5, 5200], [0.3, 0.45, 4300], [0.52, -0.1, 6000], [0.7, 0.6, 4800]].forEach(([x, pan, fc], i) => {
    const t = Q + x * span, tr = new Track(0);
    tr.set(0, 0);
    const d = r.range(0.7, 1.2), a = 1 - 0.18 * i;
    grains(tr, r, t, t + d, (y) => 30 * Math.sin(Math.PI * y) + 3, (y) => a * Math.sin(Math.PI * clamp(y, 0, 1)), 0.01, 0.045);
    const nz = S.noise('white', t - 0.05, t + d + 0.2, 0.8), bp = S.biquad('bandpass', fc, 1.1), g = S.gain(0), pn = S.pan(pan);
    S.chain(nz, bp, g, pn); S.auto(g.gain, tr);
    route(S, pn, B, LV.rustle, LV.rustle * 0.3);
  });
}
