// The composition. "The Keeper Wakes" — D major, compound time. Everything is anchored to CUES so the music follows
// the picture when cue times are nudged: each section is a fixed number of eighth-note units stretched between two cues.
import { CUES as C } from '../timeline.js';
import { N, Track, Rng, lerp } from './core.js';

const seg = (t0, t1, n) => (u) => t0 + ((t1 - t0) * u) / n;

export function buildScore() {
  const sc = { piano: [], harp: [], cel: [], str: [], horn: [], bass: [], timp: [], cymOps: [] };
  const rng = new Rng(77);
  const P = (t, d, n, v) => sc.piano.push({ t, d, m: N(n), v });
  const Hp = (t, d, n, v) => sc.harp.push({ t, d, m: N(n), v });
  const Ce = (t, d, n, v) => sc.cel.push({ t, d, m: N(n), v });
  const St = (t, d, n, v, o) => sc.str.push({ t, d, m: N(n), v, o });
  const Hn = (t, d, n, v, o) => sc.horn.push({ t, d, m: N(n), v, o });
  const Bs = (t, d, n, v, o) => sc.bass.push({ t, d, m: N(n), v, o });
  const Ti = (t, n, v) => sc.timp.push({ t, m: N(n), v });
  const roll = (t0, t1, n, v0, v1) => {
    let t = t0;
    while (t < t1 - 0.02) {
      const x = (t - t0) / (t1 - t0);
      Ti(t, n, (v0 + (v1 - v0) * x * x) * (0.9 + 0.1 * rng.next()));
      t += (1 / 13.5) * (0.9 + 0.2 * rng.next());
    }
  };
  const cym = (kind, ...a) => sc.cymOps.push({ kind, t: a[0], a });

  // ---------- A: first light. Solo felt piano, the theme half-remembered (sunHitsFace -> chestOn) ----------
  {
    const A = seg(C.sunHitsFace, C.chestOn, 18), u = (C.chestOn - C.sunHitsFace) / 18;
    for (const [s, d, n, v] of [[0, 3, 'F#5', 0.52], [3, 1, 'E5', 0.38], [4, 1, 'F#5', 0.42], [5, 1, 'A5', 0.5],
      [6, 4, 'F#5', 0.46], [10, 2, 'D5', 0.4], [12, 3, 'E5', 0.46], [15, 1, 'G5', 0.4], [16, 1, 'F#5', 0.4], [17, 1, 'E5', 0.36]])
      P(A(s), (d + 1.6) * u, n, v);
    for (const [s, e, n, v] of [[0, 6, 'G2', 0.36], [1, 6, 'D3', 0.28], [2, 6, 'A3', 0.26], [3, 6, 'B3', 0.24],
      [6, 12, 'F#2', 0.33], [7, 12, 'D3', 0.27], [8, 12, 'A3', 0.25],
      [12, 15, 'E2', 0.33], [13, 15, 'B2', 0.27], [14, 15.5, 'G3', 0.25], [15, 18, 'A2', 0.31], [16, 18, 'E3', 0.26], [17, 18.3, 'G3', 0.24]])
      P(A(s), (e - s + 0.8) * u, n, v);
  }
  // ---------- B: the chest light catches — strings enter, warmth (chestOn -> eyesOn -> trembleStart) ----------
  {
    const B = seg(C.chestOn, C.eyesOn, 6), u = (C.eyesOn - C.chestOn) / 6;
    for (const [s, d, n, v] of [[0, 3, 'F#5', 0.54], [3, 1, 'E5', 0.4], [4, 1, 'F#5', 0.45], [5, 1, 'A5', 0.54]]) P(B(s), (d + 1.6) * u, n, v);
    for (const [s, n, v] of [[0, 'D2', 0.4], [1, 'A2', 0.3], [2, 'F#3', 0.28], [3, 'D4', 0.26], [4, 'A3', 0.22]]) P(B(s), (6.6 - s) * u, n, v);
    for (const n of ['D3', 'A3', 'F#4']) St(C.chestOn, C.eyesOn - C.chestOn + 0.25, n, 0.34, { att: 1.5, rel: 0.9 });
    Bs(C.chestOn, C.eyesOn - C.chestOn + 0.1, 'D2', 0.3, { att: 1.4, rel: 0.8 });
    Ce(C.chestOn + 0.05, 1.5, 'F#6', 0.22);

    const B2 = seg(C.eyesOn, C.trembleStart, 6), u2 = (C.trembleStart - C.eyesOn) / 6;
    for (const [s, d, n, v] of [[0, 3, 'B5', 0.58], [3, 1, 'A5', 0.42], [4, 1, 'F#5', 0.44], [5, 5, 'D5', 0.46]]) P(B2(s), (d + 1.6) * u2, n, v);
    for (const [s, n, v] of [[0, 'B1', 0.4], [1, 'F#3', 0.3], [2, 'D4', 0.28], [3, 'F#4', 0.26]]) P(B2(s), (6.6 - s) * u2, n, v);
    for (const n of ['B2', 'F#3', 'D4', 'A4']) St(C.eyesOn, C.trembleStart - C.eyesOn + 0.1, n, 0.42, { att: 0.7, rel: 0.9 });
    Bs(C.eyesOn, C.trembleStart - C.eyesOn, 'B1', 0.36, { att: 0.6, rel: 0.6 });
    Ce(B2(0.6), 1.6, 'A6', 0.3); Ce(B2(2.1), 1.8, 'D7', 0.27);
  }
  // ---------- C: the ground shivers — suspended, unresolved, tremolo (trembleStart -> riseStart) ----------
  {
    const T0 = C.trembleStart, T1 = C.birdsBurst, T2 = C.riseStart;
    for (const n of ['Bb2', 'D4', 'F#4', 'A4']) St(T0, T1 - T0 + 0.15, n, 0.3, { att: 1.0, rel: 0.7, to: 0.52 });
    Bs(T0, T1 - T0 + 0.1, 'Bb1', 0.45, { att: 0.5, rel: 0.5, to: 0.6 });
    P(T0, 4, 'Bb1', 0.5); P(T0 + 0.01, 4, 'Bb2', 0.42);
    P(lerp(T0, T1, 0.26), 3, 'A5', 0.3); P(lerp(T0, T1, 0.62), 3, 'D6', 0.28);
    for (const n of ['C3', 'E4', 'G#4', 'B4', 'D5']) St(T1, T2 - T1 - 0.28, n, 0.45, { att: 0.5, rel: 0.25, to: 0.8 });
    Bs(T1, T2 - T1 - 0.2, 'C2', 0.55, { att: 0.3, rel: 0.2, to: 0.85 });
    P(T1, 4, 'C2', 0.58); P(T1 + 0.01, 4, 'C3', 0.5);
    P(lerp(T1, T2, 0.22), 3, 'B5', 0.33); P(lerp(T1, T2, 0.48), 3, 'E6', 0.31); P(lerp(T1, T2, 0.72), 2, 'G#5', 0.32);
    roll(T2 - Math.min(1.7, (T2 - T1) * 0.4), T2 - 0.03, 'B2', 0.12, 0.6);
  }
  // ---------- D: the rise — climbing ostinato, bass walks up B..G, arrives on A (riseStart -> riseEnd) ----------
  {
    const R = seg(C.riseStart, C.riseEnd, 36), u = (C.riseEnd - C.riseStart) / 36;
    const bars = [
      { b: 'B1', o: ['B2', 'F#3', 'B3', 'D4'], mid: ['F#3', 'B3', 'D4'], top: 'D5' },
      { b: 'C#2', o: ['C#3', 'A3', 'C#4', 'E4'], mid: ['A3', 'C#4', 'E4'], top: 'E5' },
      { b: 'D2', o: ['D3', 'A3', 'D4', 'F#4'], mid: ['A3', 'D4', 'F#4'], top: 'F#5' },
      { b: 'E2', o: ['E3', 'B3', 'E4', 'G4'], mid: ['B3', 'E4', 'G4'], top: 'G5' },
      { b: 'F#2', o: ['F#3', 'D4', 'F#4', 'A4'], mid: ['D4', 'F#4', 'A4'], top: 'A5' },
      { b: 'G2', o: ['G3', 'D4', 'G4', 'B4'], mid: ['D4', 'G4', 'B4'], top: 'B5' },
    ];
    Ti(R(0), 'B2', 0.6);
    bars.forEach((bar, k) => {
      const x = k / 5, t = R(k * 6), len = 6 * u;
      const pat = [0, 1, 2, 3, 2, 1];
      pat.forEach((pi, j) => {
        const v = lerp(0.36, 0.8, x) + (j === 0 ? 0.12 : j === 3 ? 0.05 : 0);
        Hp(R(k * 6 + j), 1.2, bar.o[pi], v);
        if (k >= 3) Hp(R(k * 6 + j), 1.0, N(bar.o[pi]) + 12, v * 0.7);
        if (k >= 1 && (j === 0 || j === 3)) P(R(k * 6 + j), 1.4, N(bar.o[pi]) - (j === 0 ? 12 : 0), lerp(0.4, 0.8, x));
        if (k >= 4 && j % 2 === 1) P(R(k * 6 + j), 0.8, bar.o[pi], lerp(0.4, 0.7, x));
      });
      for (const n of bar.mid) St(t, len + 0.08, n, lerp(0.24, 0.62, x), { att: 0.4, rel: 0.45, to: lerp(0.3, 0.7, x) });
      St(t, len + 0.05, bar.top, lerp(0.3, 0.8, x), { att: 0.3, rel: 0.4, to: lerp(0.36, 0.88, x) });
      St(t, len + 0.05, N(bar.top) - 12, lerp(0.22, 0.6, x), { att: 0.3, rel: 0.4 });
      if (k >= 4) St(t, len + 0.05, N(bar.top) + 12, lerp(0.2, 0.5, x), { att: 0.3, rel: 0.4 });
      Bs(t, len - 0.05, bar.b, lerp(0.45, 0.9, x), { att: 0.12, rel: 0.25 });
      if (k >= 2) Bs(t, len - 0.05, N(bar.b) + 12, lerp(0.3, 0.6, x), { att: 0.12, rel: 0.25 });
    });
    for (const [s, d, n, v] of [[12, 3, 'F#4', 0.5], [15, 1, 'E4', 0.45], [16, 1, 'F#4', 0.5], [17, 1, 'A4', 0.55], [18, 3, 'B4', 0.62],
      [21, 3, 'G4', 0.6], [24, 6, 'A4', 0.68], [30, 3, 'B4', 0.75], [33, 3, 'D5', 0.85]])
      Hn(R(s), d * u + 0.03, n, v, { to: v * 1.1 });
    Hn(R(24), 6 * u, 'D4', 0.5); Hn(R(30), 6 * u, 'G3', 0.6, { to: 0.75 });
    Ti(R(18), 'E2', 0.5); Ti(R(24), 'F#2', 0.62); Ti(R(30), 'G2', 0.72);
    roll(R(33), R(36) - 0.03, 'A2', 0.3, 0.85);
    cym('swell', R(31), R(36), 0.5, 0.2);

    // arrival: A major, standing tall; then it thins to nothing
    const t = C.riseEnd, hold = C.headUp - C.riseEnd + 1.4;
    for (const [n, v] of [['A2', 0.7], ['E3', 0.7], ['A3', 0.7], ['C#4', 0.72], ['E4', 0.72], ['A4', 0.75], ['C#5', 0.8], ['E5', 0.7], ['C#6', 0.5]])
      St(t, hold, n, v, { att: 0.09, rel: 2.2, to: 0.14 });
    Bs(t, hold, 'A1', 0.95, { att: 0.06, rel: 1.5, to: 0.2 }); Bs(t, hold * 0.8, 'A2', 0.6, { att: 0.06, rel: 1.2, to: 0.1 });
    for (const n of ['A3', 'E4', 'C#5']) Hn(t, Math.min(2.8, hold), n, 0.78, { att: 0.07, rel: 0.9, to: 0.15 });
    Ti(t, 'A2', 0.95); cym('crash', t, 0.5, 2.4);
    ['A1', 'A2', 'E3', 'A3', 'C#4'].forEach((n, i) => P(t + i * 0.012, 3.5, n, 0.78));
    ['A3', 'C#4', 'E4', 'A4', 'C#5', 'E5', 'A5'].forEach((n, i) => Hp(t + i * 0.035, 2.5, n, 0.6));
  }
  // ---------- E: it looks up — a few lone piano notes climbing into the gap, then a held breath ----------
  {
    const H = C.headUp, g = C.ignite - C.headUp;
    [['E5', 0.12, 0.42], ['A5', 0.25, 0.4], ['D6', 0.38, 0.38], ['E6', 0.53, 0.34]].forEach(([n, f, v]) => P(H + f * g, Math.min(2.4, g * (0.92 - f)), n, v));
    Ce(H + 0.53 * g + 0.02, 1.6, 'E7', 0.16);
  }
  // ---------- F: ignition — nothing but a roll and a tremolo growing out of the silence (windRing -> launch) ----------
  {
    const W = C.windRing, L = C.launch;
    roll(W + 0.25, L - 0.04, 'A2', 0.1, 0.9);
    for (const n of ['A3', 'E4', 'A4', 'E5']) St(W + 0.2, L - W - 0.27, n, 0.08, { att: 0.3, rel: 0.1, to: 0.62 });
    Bs(W + 0.2, L - W - 0.27, 'A1', 0.1, { att: 0.3, rel: 0.1, to: 0.8 });
    cym('swell', lerp(W, L, 0.35), L, 0.6, 0.15);
  }
  // ---------- G: launch — one broad bar on the dominant, pickup into the theme (launch -> skyEnter) ----------
  {
    const G = seg(C.launch, C.skyEnter, 6), u = (C.skyEnter - C.launch) / 6;
    Ti(G(0), 'A2', 1.0); cym('crash', G(0), 0.7, 2.0);
    Bs(G(0), 6 * u - 0.05, 'A1', 0.95, { att: 0.04, rel: 0.2 }); Bs(G(0), 6 * u - 0.05, 'A2', 0.7, { att: 0.04, rel: 0.2 });
    for (const n of ['A2', 'E3', 'A3', 'D4', 'E4', 'G4']) St(G(0), 6 * u - 0.03, n, 0.7, { att: 0.07, rel: 0.2, to: 0.9 });
    for (const n of ['A3', 'E4', 'G4']) Hn(G(0), 3 * u, n, 0.8, { att: 0.06, rel: 0.25, to: 0.7 });
    ['A1', 'A2', 'E3', 'A3'].forEach((n, i) => P(G(0) + i * 0.01, 3, n, 0.85));
    [['A4', 3], ['D5', 4], ['E5', 5]].forEach(([n, s]) => {
      St(G(s), u + 0.04, n, 0.85, { att: 0.07, rel: 0.2 }); St(G(s), u + 0.04, N(n) + 12, 0.6, { att: 0.07, rel: 0.2 });
      Hn(G(s), u + 0.02, n, 0.85, { att: 0.06, rel: 0.2 }); Hn(G(s), u + 0.02, N(n) - 12, 0.7, { att: 0.06, rel: 0.2 });
    });
    const scale = ['A3', 'B3', 'C#4', 'D4', 'E4', 'F#4', 'G4', 'A4', 'B4', 'C#5', 'D5', 'E5', 'F#5', 'G5', 'A5', 'B5', 'C#6'];
    scale.forEach((n, i) => Hp(G(3.2 + (2.7 * i) / scale.length), 0.9, n, lerp(0.4, 0.75, i / scale.length)));
    roll(G(3.4), G(6) - 0.03, 'A2', 0.4, 0.95);
    cym('swell', G(2.6), G(6), 0.8, 0.1);
  }
  // ---------- SKY: the full theme, tutti (skyEnter -> quiet) ----------
  {
    const K = seg(C.skyEnter, C.quiet, 24), u = (C.quiet - C.skyEnter) / 24;
    const dyn = (s) => (s < 18 ? 1 : lerp(1, 0.5, (s - 18) / 6)); // last bar melts away
    const mel = [[0, 3, 'F#5'], [3, 1, 'E5'], [4, 1, 'F#5'], [5, 1, 'A5'], [6, 3, 'B5'], [9, 1, 'A5'], [10, 1, 'F#5'], [11, 1, 'D5'],
      [12, 1, 'D5'], [13, 1, 'G5'], [14, 1, 'B5'], [15, 3, 'D6'], [18, 2, 'E6'], [20, 1, 'D6'], [21, 1, 'C#6'], [22, 1, 'A5'], [23, 1, 'G5']];
    for (const [s, d, n] of mel) {
      const v = dyn(s), o = { att: 0.07, rel: 0.22 };
      St(K(s), d * u + 0.05, n, 0.95 * v, o);
      St(K(s), d * u + 0.05, N(n) + 12, 0.5 * v, o);
      St(K(s), d * u + 0.05, N(n) - 12, 0.62 * v, o);
      Ce(K(s), 1.2, N(n) + 12, (d >= 2 || s % 6 === 0 ? 0.6 : 0.42) * v);
      P(K(s), d * u + 0.35, n, 0.74 * v); P(K(s) + 0.006, d * u + 0.35, N(n) + 12, 0.6 * v);
    }
    const harm = [
      { b: 'D2', ch: ['A3', 'D4', 'F#4'], arp: ['D4', 'A4', 'D5', 'F#5', 'A5', 'D6'], h: ['D4', 'A3'] },
      { b: 'C#2', ch: ['A3', 'C#4', 'E4'], arp: ['C#4', 'A4', 'C#5', 'E5', 'A5', 'C#6'], h: ['E4', 'C#4'] },
      { b: 'B1', ch: ['B3', 'D4', 'F#4'], arp: ['B3', 'F#4', 'B4', 'D5', 'F#5', 'B5'], h: ['F#4', 'D4'] },
      { b: 'A1', ch: ['A3', 'D4', 'F#4'], arp: ['A3', 'F#4', 'A4', 'D5', 'F#5', 'A5'], h: ['F#4', 'D4'] },
      { b: 'G1', ch: ['B3', 'D4', 'G4'], arp: ['G3', 'D4', 'G4', 'B4', 'D5', 'G5'], h: ['G4', 'D4'] },
      { b: 'F#1', ch: ['A3', 'D4', 'F#4'], arp: ['F#3', 'D4', 'F#4', 'A4', 'D5', 'F#5'], h: ['A4', 'F#4'] },
      { b: 'E2', ch: ['B3', 'D4', 'G4'], arp: ['E3', 'B3', 'E4', 'G4', 'B4', 'D5'], h: ['B4', 'G4'] },
      { b: 'A1', ch: ['A3', 'C#4', 'G4'], arp: ['A3', 'E4', 'G4', 'A4', 'C#5', 'E5'], h: ['A4', 'E4'] },
    ];
    harm.forEach((hh, i) => {
      const s = i * 3, t = K(s), v = dyn(s), len = 3 * u;
      for (const n of hh.ch) St(t, len + 0.06, n, 0.44 * v, { att: 0.12, rel: 0.3 });
      Bs(t, len - 0.03, hh.b, 0.95 * v, { att: 0.05, rel: 0.2 }); Bs(t, len - 0.03, N(hh.b) + 12, 0.7 * v, { att: 0.05, rel: 0.2 });
      hh.arp.forEach((n, j) => Hp(K(s + j * 0.5), 1.1, n, (0.55 + (j === 0 ? 0.12 : 0)) * v));
      Hn(t, len + 0.02, hh.h[0], 0.62 * v, { att: 0.08, rel: 0.25 }); Hn(t, len + 0.02, hh.h[1], 0.5 * v, { att: 0.08, rel: 0.25 });
      P(t, 1.1, hh.b, 0.8 * v); P(t + 0.008, 1.1, N(hh.b) + 12, 0.75 * v);
      hh.ch.forEach((n, j) => P(t + 0.012 + j * 0.006, 1.0, n, 0.55 * v));
    });
    Ti(K(0), 'D2', 1.0); Ti(K(0) + 0.01, 'D3', 0.6); Ti(K(12), 'G2', 0.8); Ti(K(18), 'E2', 0.7);
    roll(K(10.6), K(12) - 0.03, 'G2', 0.2, 0.6);
    cym('crash', K(0), 0.95, 3.2); cym('swell', K(10.2), K(12), 0.4, 0.1); cym('crash', K(12), 0.45, 2.2);
  }
  // ---------- H: quiet — resolution, the piano remembers the tune once more (quiet -> end) ----------
  {
    const Q = C.quiet, span = C.end - C.quiet;
    for (const n of ['D3', 'A3', 'D4', 'F#4']) St(Q, span * 0.4, n, 0.4, { att: 0.2, rel: 2.0, to: 0.13 });
    St(Q, span * 0.3, 'F#5', 0.46, { att: 0.12, rel: 1.6, to: 0.1 });
    St(Q, span * 0.26, 'F#4', 0.3, { att: 0.12, rel: 1.6, to: 0.08 });
    Bs(Q, span * 0.36, 'D2', 0.6, { att: 0.08, rel: 1.5, to: 0.12 });
    Hn(Q, 2.0, 'D4', 0.4, { att: 0.12, rel: 1.2, to: 0.1 }); Hn(Q, 2.0, 'A3', 0.35, { att: 0.12, rel: 1.2, to: 0.1 });
    ['D3', 'A3', 'D4', 'F#4', 'A4', 'D5'].forEach((n, i) => Hp(Q + i * 0.085, 2.6, n, 0.46));
    Ce(Q + 0.02, 2, 'F#6', 0.34); Ti(Q, 'D2', 0.4);
    const M = seg(Q + 0.18 * span, Q + 0.48 * span, 6), u = (0.3 * span) / 6;
    for (const [s, d, n, v] of [[0, 3, 'F#5', 0.44], [3, 1, 'E5', 0.33], [4, 1, 'F#5', 0.37], [5, 2.5, 'A5', 0.43]]) P(M(s), (d + 1.8) * u, n, v);
    for (const [s, n, v] of [[0, 'G2', 0.34], [1, 'D3', 0.26], [2, 'B3', 0.24], [3, 'D4', 0.2]]) P(M(s), (6.8 - s) * u, n, v);
    const F = M(6.4), ring = Math.max(1, C.end - F - 0.4);
    [['D2', 0.36], ['A2', 0.29], ['F#3', 0.27], ['D4', 0.27], ['A4', 0.27]].forEach(([n, v], i) => P(F + i * 0.07, ring, n, v));
    P(F + 0.55, ring - 0.55, 'D6', 0.36);
    Ce(F + 1.15, 2, 'A6', 0.24); Ce(F + 1.75, 2, 'D7', 0.2);
    for (const n of ['D3', 'A3', 'F#4']) St(F - 0.3, Math.max(0.5, C.end - F - 2.3), n, 0.17, { att: 1.0, rel: 1.6 });
  }

  // tone / tremolo lanes for the string section
  const cut = new Track(1900);
  cut.set(0, 1900).hold(C.trembleStart).lin(C.birdsBurst, 2500).hold(C.riseStart).lin(C.riseEnd, 5000)
    .lin(C.headUp, 2400).hold(C.windRing).lin(C.launch, 4600).lin(C.skyEnter, 6800).hold(lerp(C.skyEnter, C.quiet, 0.75)).lin(C.quiet + 0.6, 2300);
  const trem = new Track(0);
  trem.set(0, 0).hold(C.trembleStart - 0.2).lin(C.trembleStart + 0.6, 0.7).hold(C.riseStart - 0.3).lin(C.riseStart + 0.4, 0)
    .hold(C.windRing).lin(C.windRing + 0.3, 0.9).hold(C.launch - 0.05).lin(C.launch + 0.35, 0);
  sc.cut = cut; sc.trem = trem;
  const byT = (a, b) => a.t - b.t;
  for (const k of ['piano', 'harp', 'cel', 'str', 'horn', 'bass', 'timp', 'cymOps']) sc[k].sort(byT);
  return sc;
}
