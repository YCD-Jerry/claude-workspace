// Core helpers for the Moss Keeper soundtrack: seeded PRNG, automation tracks in film time,
// voice pools and the scheduler that maps film time -> AudioContext time.
import { DURATION } from '../timeline.js';

export const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);
const NOTE = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
/** 'F#5' -> midi number */
export function N(s) {
  if (typeof s === 'number') return s;
  const m = /^([A-G])([#b]?)(-?\d)$/.exec(s);
  return NOTE[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0) + (parseInt(m[3], 10) + 1) * 12;
}
export const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
export const lerp = (a, b, x) => a + (b - a) * x;

/** Deterministic PRNG (mulberry32). */
export class Rng {
  constructor(seed) { this.s = seed >>> 0; }
  next() {
    let t = (this.s += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  range(a, b) { return a + (b - a) * this.next(); }
  int(a, b) { return Math.floor(this.range(a, b + 1)); }
  pick(arr) { return arr[Math.floor(this.next() * arr.length)]; }
  bi() { return this.next() * 2 - 1; }
}

/**
 * An automation lane described in FILM time. Points are {t, v, c}, c = 0 step, 1 linear ramp, 2 exponential ramp
 * (how the value arrives at this point from the previous one). Can be evaluated, cut, and applied to an AudioParam
 * with any seek offset.
 */
export class Track {
  constructor(v0 = 0) { this.v0 = v0; this.p = []; }
  _push(t, v, c) {
    const n = this.p.length;
    if (n && t < this.p[n - 1].t) t = this.p[n - 1].t;
    this.p.push({ t, v, c });
    return this;
  }
  get lastV() { const n = this.p.length; return n ? this.p[n - 1].v : this.v0; }
  get lastT() { const n = this.p.length; return n ? this.p[n - 1].t : -Infinity; }
  set(t, v) { return this._push(t, v, 0); }
  lin(t, v) { return this._push(t, v, 1); }
  exp(t, v) { return this._push(t, v, 2); }
  hold(t) { return this._push(t, this.lastV, 1); }
  valueAt(t) {
    const p = this.p;
    let i = p.length - 1;
    if (i < 0) return this.v0;
    if (t >= p[i].t) return p[i].v;
    while (i >= 0 && p[i].t > t) i--;
    // p[i] is last point with t <= time (or i = -1), p[i+1] the next one
    const b = p[i + 1];
    const av = i >= 0 ? p[i].v : this.v0;
    if (b.c === 0 || i < 0) return av;
    const at = p[i].t;
    const x = b.t > at ? (t - at) / (b.t - at) : 1;
    if (b.c === 2 && av > 1e-7 && b.v > 1e-7) return av * Math.pow(b.v / av, x);
    return av + (b.v - av) * x;
  }
  /** Forget everything after t; the lane ends at t with the value it had there. */
  cut(t) {
    const p = this.p;
    if (!p.length || t >= p[p.length - 1].t) return this.hold(t);
    const v = this.valueAt(t);
    let i = p.length - 1;
    while (i >= 0 && p[i].t > t) i--;
    const c = p[i + 1].c === 2 ? 2 : 1;
    p.length = i + 1;
    if (i < 0) { this.v0 = v; return this; }
    return this._push(t, v, c);
  }
  scaled(k) {
    const tr = new Track(this.v0 * k);
    tr.p = this.p.map((q) => ({ t: q.t, v: q.v * k, c: q.c }));
    return tr;
  }
  get firstActive() { return this.p.length ? this.p[0].t : Infinity; }
  /** Schedule on an AudioParam. Optional [a, b] film-time window: only what a source alive in that window needs. */
  apply(param, S, a = -Infinity, b = Infinity) {
    const p = this.p;
    const { when, offset } = S;
    if (!p.length) { param.value = this.v0; return; }
    const o = Math.max(offset, a - 0.1), end = b + 0.1;
    let i = 0;
    while (i < p.length && p[i].t <= o) i++;
    let prev = i === 0 ? this.v0 : this.valueAt(o);
    param.value = prev;
    param.setValueAtTime(prev, when + o - offset);
    for (; i < p.length; i++) {
      const q = p[i];
      if (q.t > end) {
        if (q.c !== 0) { // finish the ramp that crosses the window edge at its true value
          const v = this.valueAt(end), T2 = when + end - offset;
          if (q.c === 2 && prev > 1e-7 && v > 1e-7) param.exponentialRampToValueAtTime(v, T2); else param.linearRampToValueAtTime(v, T2);
        }
        break;
      }
      const T = when + q.t - offset;
      if (q.c === 0) param.setValueAtTime(q.v, T);
      else if (q.c === 2 && prev > 1e-7 && q.v > 1e-7) param.exponentialRampToValueAtTime(q.v, T);
      else param.linearRampToValueAtTime(q.v, T);
      prev = q.v;
    }
  }
}

/** Fixed set of voices; notes must be allocated in chronological order. Steals the voice that frees first. */
export class Pool {
  constructor(n, make, gap = 3) {
    this.voices = []; this.gap = gap; this.steals = 0;
    for (let i = 0; i < n; i++) {
      const v = make(i);
      v.free = -1e9; v.t0 = Infinity; v.t1 = -Infinity; v.idx = i; v.spans = [];
      this.voices.push(v);
    }
  }
  /** voice.cont: tracks to cut on steal, voice.gains: tracks to bring to zero on steal */
  alloc(t, tEnd) {
    let best = null;
    for (const v of this.voices) if (v.free <= t && (!best || v.free < best.free)) best = v;
    if (!best) {
      for (const v of this.voices) if (!best || v.free < best.free) best = v;
      this.steals++;
      for (const tr of best.cont) tr.cut(t - 0.008);
      for (const tr of best.gains) tr.lin(t - 0.001, 0);
    }
    best.free = tEnd;
    // spans of activity: oscillators only exist (and cost CPU) while the voice is actually sounding
    const sp = best.spans, last = sp[sp.length - 1];
    if (last && t <= last[1] + this.gap) last[1] = Math.max(last[1], tEnd); else sp.push([t, tEnd]);
    if (t < best.t0) best.t0 = t;
    if (tEnd > best.t1) best.t1 = tEnd;
    return best;
  }
}

/** Maps film time to context time, owns every node that gets created. */
export class Sched {
  constructor(ctx, when, offset, lib) {
    this.ctx = ctx; this.when = when; this.offset = offset; this.lib = lib;
    this.nodes = []; this.srcs = [];
    this.endT = DURATION + 0.25;
    this.nseed = 1;
  }
  T(t) { return this.when + Math.max(0, t - this.offset); }
  dead(t1) { return t1 <= this.offset + 0.001; }
  reg(n) { this.nodes.push(n); return n; }
  gain(v = 1) { const g = this.ctx.createGain(); g.gain.value = v; return this.reg(g); }
  biquad(type, f, q = 0.707, db = 0) {
    const b = this.ctx.createBiquadFilter();
    b.type = type; b.frequency.value = f; b.Q.value = q; b.gain.value = db;
    return this.reg(b);
  }
  pan(p = 0) { const n = this.ctx.createStereoPanner(); n.pan.value = p; return this.reg(n); }
  delay(t, max = 0.1) { const d = this.ctx.createDelay(max); d.delayTime.value = t; return this.reg(d); }
  run(src, t0, t1, bufOffset) {
    t1 = Math.min(t1, this.endT);
    if (this.dead(t1) || t1 <= t0) return false;
    if (bufOffset !== undefined) src.start(this.T(t0), bufOffset); else src.start(this.T(t0));
    src.stop(this.T(t1));
    this.srcs.push(src);
    return true;
  }
  /** type: 'sine' | 'sawtooth' | ... | name of a periodic wave in the library */
  osc(type, f, t0, t1, detune = 0) {
    const o = this.ctx.createOscillator();
    const w = this.lib.waves[type];
    if (w) o.setPeriodicWave(w); else o.type = type;
    o.frequency.value = f; o.detune.value = detune;
    this.reg(o);
    this.run(o, t0, t1);
    return o;
  }
  /** looping stereo noise: kind = 'white' | 'pink' | 'brown' */
  noise(kind, t0, t1, rate = 1) {
    const s = this.ctx.createBufferSource();
    const buf = this.lib.noise[kind];
    s.buffer = buf; s.loop = true; s.playbackRate.value = rate;
    this.reg(s);
    const off = ((this.nseed++ * 0.6180339887) % 1) * (buf.duration - 0.1);
    this.run(s, t0, t1, off);
    return s;
  }
  auto(param, track, a, b) { track.apply(param, this, a, b); return this; }
  /** live activity spans of a pool voice (skipping the ones entirely before the seek offset) */
  spans(v) { return v.spans.filter((s) => !this.dead(s[1] + 0.05)); }
  chain(...ns) { for (let i = 0; i < ns.length - 1; i++) ns[i].connect(ns[i + 1]); return ns[ns.length - 1]; }
}
