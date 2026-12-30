// Moss Keeper — complete synthesized soundtrack (score + sound design) for the 82 s film.
// Pure Web Audio, no samples. All timing is read from timeline.js.
import { CUES as C, DURATION } from './timeline.js';
import { Sched, Track, lerp } from './audio/core.js';
import { getLib } from './audio/buffers.js';
import { Keys, Strings, Horns, Bass, Timp, Cymbal, PIANO, HARP, CELESTA } from './audio/instruments.js';
import { buildScore } from './audio/score.js';
import { buildSfx } from './audio/sfx.js';

const MIX = { piano: 1.0, harp: 0.45, celesta: 0.7, strings: 1.3, horns: 0.9, bass: 0.5, timp: 0.55, cymbal: 0.14, music: 0.42, sfx: 1.0, amb: 1.0, reverb: 0.9, master: 1.0 };
const CEIL = 0.88; // hard output ceiling, about -1.1 dBFS

let curve = null;
function softClip() {
  if (curve) return curve;
  const n = 8193, T = 0.62;
  curve = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const x = (i / (n - 1)) * 2 - 1, a = Math.abs(x);
    const y = a <= T ? a : T + (CEIL - T) * Math.tanh((a - T) / (CEIL - T));
    curve[i] = Math.sign(x) * y;
  }
  return curve;
}

function buildMusic(S, B, skip = []) {
  const sc = buildScore();
  // each instrument is built into its own input gain (pre fader)
  const mk = (level, wet) => {
    const input = S.gain(1), d = S.gain(level), w = S.gain(level * wet);
    input.connect(d); d.connect(B.music); input.connect(w); w.connect(B.rev);
    return input;
  };
  const piano = new Keys(18, PIANO), harp = new Keys(10, HARP), cel = new Keys(6, CELESTA);
  const str = new Strings(16), horn = new Horns(5), bass = new Bass(4), timp = new Timp(3), cym = new Cymbal();
  for (const n of sc.piano) piano.note(n.t, n.d, n.m, n.v);
  for (const n of sc.harp) harp.note(n.t, n.d, n.m, n.v);
  for (const n of sc.cel) cel.note(n.t, n.d, n.m, n.v);
  for (const n of sc.str) str.note(n.t, n.d, n.m, n.v, n.o);
  for (const n of sc.horn) horn.note(n.t, n.d, n.m, n.v, n.o);
  for (const n of sc.bass) bass.note(n.t, n.d, n.m, n.v, n.o);
  for (const n of sc.timp) timp.hit(n.t, n.m, n.v);
  for (const op of sc.cymOps) cym[op.kind](...op.a);
  if (!skip.includes('piano')) piano.build(S, mk(MIX.piano, 0.5));
  if (!skip.includes('harp')) harp.build(S, mk(MIX.harp, 0.5));
  if (!skip.includes('cel')) cel.build(S, mk(MIX.celesta, 0.7));
  if (!skip.includes('str')) str.build(S, mk(MIX.strings, 0.55), sc.cut, sc.trem);
  if (!skip.includes('horn')) horn.build(S, mk(MIX.horns, 0.7));
  if (!skip.includes('bass')) bass.build(S, mk(MIX.bass, 0.15));
  if (!skip.includes('timp')) timp.build(S, mk(MIX.timp, 0.45));
  if (!skip.includes('cym')) cym.build(S, mk(MIX.cymbal, 0.5));
  return { piano: piano.pool.steals, harp: harp.pool.steals, celesta: cel.pool.steals, strings: str.pool.steals, horns: horn.pool.steals, bass: bass.pool.steals, timp: timp.pool.steals };
}

/**
 * Schedules the whole soundtrack on `ctx` (AudioContext or OfflineAudioContext) so that film time `offset` (seconds)
 * plays at ctx time `when`. Returns { stop() }.
 */
export function scheduleSoundtrack(ctx, { when = ctx.currentTime, offset = 0, destination = ctx.destination, _solo = null, _lv = null, _raw = false, _skip = [] } = {}) {
  offset = Math.max(0, +offset || 0);
  if (offset >= DURATION - 0.01) return { stop() {}, nodeCount: 0 };
  const S = new Sched(ctx, when, offset, getLib(ctx));

  // ----- master bus -----
  const gate = S.gain(0); // de-click on start / stop
  gate.gain.setValueAtTime(0, when);
  gate.gain.linearRampToValueAtTime(1, when + 0.015);
  gate.connect(destination);
  const fade = S.gain(1);
  const fadeT = new Track(1);
  fadeT.set(0, 1).hold(C.end - 2.6).lin(C.end - 1.0, 0.25).lin(C.end - 0.12, 0);
  S.auto(fade.gain, fadeT);
  const shaper = S.reg(ctx.createWaveShaper()); shaper.curve = softClip(); shaper.oversample = 'none';
  const post = S.gain(0.8);
  const lim = S.reg(ctx.createDynamicsCompressor());
  lim.threshold.value = -3; lim.knee.value = 2; lim.ratio.value = 12; lim.attack.value = 0.002; lim.release.value = 0.14;
  const comp = S.reg(ctx.createDynamicsCompressor());
  comp.threshold.value = -12; comp.knee.value = 10; comp.ratio.value = 2; comp.attack.value = 0.025; comp.release.value = 0.35;
  const hp = S.biquad('highpass', 24, 0.707);
  const pre = S.gain(MIX.master);
  if (_raw) S.chain(pre, hp, fade, gate); else S.chain(pre, hp, comp, lim, post, shaper, fade, gate);

  // ----- buses -----
  const B = { music: S.gain(1), sfx: S.gain(1), amb: S.gain(1), rev: S.gain(1) };
  const solo = (k) => (_solo && _solo !== k ? 0 : 1);
  const mg = S.gain(MIX.music * solo('music')), sg = S.gain(MIX.sfx * solo('sfx')), ag = S.gain(MIX.amb * solo('amb'));
  // music makes room for the launch blast, then takes over
  const duck = new Track(1);
  duck.set(0, 0.72).hold(C.trembleStart).lin(C.birdsBurst, 1.1).hold(C.riseStart - 0.2).lin(C.riseStart + 0.3, 0.85).lin(C.riseEnd - 0.3, 1.15)
    .lin(C.riseEnd + 0.5, 1.05).hold(C.headUp - 0.5).lin(C.headUp + 0.3, 0.75).hold(C.ignite).lin(C.windRing, 1.2)
    .hold(C.launch - 0.06).lin(C.launch + 0.02, 0.7).lin(lerp(C.launch, C.skyEnter, 0.5), 0.9).lin(C.skyEnter - 0.15, 1.08)
    .hold(C.quiet).lin(C.quiet + 1.2, 0.95);
  S.auto(B.music.gain, duck);
  // effects step back under the theme
  const sduck = new Track(1);
  sduck.set(0, 1).hold(C.skyEnter - 0.6).lin(C.skyEnter + 0.8, 0.6).hold(C.quiet - 0.5).lin(C.quiet + 1, 1);
  S.auto(B.sfx.gain, sduck);
  S.chain(B.music, mg, pre); S.chain(B.sfx, sg, pre); S.chain(B.amb, ag, pre);
  // reverb: one procedurally generated hall for forest and orchestra
  const conv = S.reg(ctx.createConvolver()); conv.buffer = S.lib.ir;
  const rvHp = S.biquad('highpass', 140, 0.6), rvG = S.gain(MIX.reverb);
  S.chain(B.rev, rvHp, conv, rvG, pre);
  // reverb sends are post-source, so honour solo by soloing sources: rebuild buses per group
  const group = (k) => {
    if (solo(k)) return B;
    const dead = S.gain(0);
    return { music: dead, sfx: dead, amb: dead, rev: dead };
  };

  const steals = buildMusic(S, group('music'), _skip);
  const sb = _solo && _solo !== 'sfx' && _solo !== 'amb' ? group('none') : B;
  buildSfx(S, _solo === 'sfx' ? { ...B, amb: S.gain(0) } : _solo === 'amb' ? { ...B, sfx: S.gain(0), rev: S.gain(0) } : sb, _lv);

  // ----- stop -----
  let stopped = false;
  const cleanup = () => {
    for (const n of S.nodes) { try { n.disconnect(); } catch (e) { /* already gone */ } }
    S.nodes.length = 0; S.srcs.length = 0;
  };
  return {
    nodeCount: S.nodes.length,
    voiceSteals: steals,
    stop() {
      if (stopped) return;
      stopped = true;
      const now = ctx.currentTime, tEnd = now + 0.09;
      gate.gain.cancelScheduledValues(now);
      gate.gain.setTargetAtTime(0, now, 0.012);
      gate.gain.setValueAtTime(0, tEnd - 0.005);
      for (const s of S.srcs) { try { s.stop(tEnd); } catch (e) { /* not started */ } }
      let done = false;
      const fin = () => { if (!done) { done = true; cleanup(); } };
      try {
        const sentinel = ctx.createConstantSource();
        sentinel.offset.value = 0; sentinel.connect(gate);
        sentinel.onended = () => { try { sentinel.disconnect(); } catch (e) { /* */ } fin(); };
        sentinel.start(now); sentinel.stop(tEnd + 0.01);
      } catch (e) { fin(); }
      if (typeof setTimeout === 'function') setTimeout(fin, 1500);
    },
  };
}
