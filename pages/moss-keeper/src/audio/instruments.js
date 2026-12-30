// Synthesized orchestra. Every instrument is a small pool of persistent voices driven by automation tracks,
// so a whole cue costs a few dozen nodes instead of a few per note.
import { Track, Pool, mtof, clamp } from './core.js';

const panFor = (m, lo, hi, width) => clamp(((m - lo) / (hi - lo)) * 2 - 1, -1, 1) * width;

/** Struck / plucked instruments: felt piano, harp, celesta. Bright wave -> envelope-swept lowpass -> gain. */
export class Keys {
  constructor(n, P) {
    this.P = P;
    this.pool = new Pool(n, () => {
      const v = { f: new Track(440), g: new Track(0), c: new Track(2000), p: new Track(0) };
      v.cont = [v.g, v.c]; v.gains = [v.g];
      return v;
    });
    this.ham = new Track(0); this.hamEnd = -1;
  }
  note(t, dur, m, vel) {
    const P = this.P, f = mtof(m);
    const tau = P.tau(m), rel = P.rel, a = P.att;
    const v = this.pool.alloc(t, t + dur + rel);
    v.f.set(t, f);
    v.p.set(t, panFor(m, 36, 96, P.width));
    const peak = P.level * Math.pow(vel, 1.5) * clamp(1.25 - (m - 48) / 90, 0.6, 1.3);
    v.g.hold(t).lin(t + a, peak);
    let lvl;
    if (dur > a + P.d1) {
      v.g.exp(t + a + P.d1, peak * P.drop);
      lvl = Math.max(peak * P.drop * Math.exp(-(dur - a - P.d1) / tau), 1e-4);
      v.g.exp(t + dur, lvl);
    } else {
      lvl = Math.max(peak * Math.pow(P.drop, Math.max(0, dur - a) / P.d1), 1e-4);
      v.g.exp(Math.max(t + dur, t + a + 0.002), lvl);
    }
    v.g.exp(t + dur + rel * 0.8, Math.max(lvl * 0.03, 1e-4)).lin(t + dur + rel, 0);
    const c0 = Math.min(f * (P.c0 + P.cv * vel), 11000);
    const c1 = Math.min(Math.max(f * P.c1, P.cmin), c0);
    v.c.set(t, c0).exp(t + P.ct, c1);
    if (P.hammer && t > this.hamEnd) {
      this.ham.hold(t).lin(t + 0.004, P.hammer * vel).exp(t + 0.035, P.hammer * vel * 0.02).lin(t + 0.05, 0);
      this.hamEnd = t + 0.055;
    }
  }
  build(S, out) {
    const P = this.P;
    let any = false;
    for (const v of this.pool.voices) {
      if (v.t0 === Infinity || S.dead(v.t1)) continue;
      any = true;
      const lp = S.biquad('lowpass', 2000, P.q || 0.5), g = S.gain(0), pn = S.pan(0);
      for (const [a, b] of S.spans(v)) {
        const o1 = S.osc(P.wave, 440, a - 0.03, b + 0.05);
        S.auto(o1.frequency, v.f, a, b); o1.connect(lp);
        if (P.det) {
          const o2 = S.osc(P.wave, 440, a - 0.03, b + 0.05, P.det);
          S.auto(o2.frequency, v.f, a, b); o2.connect(lp);
        }
      }
      S.chain(lp, g, pn, out);
      S.auto(lp.frequency, v.c); S.auto(g.gain, v.g); S.auto(pn.pan, v.p);
    }
    if (any && P.hammer && this.ham.p.length && !S.dead(this.ham.lastT)) {
      const nz = S.noise('brown', this.ham.firstActive - 0.05, this.ham.lastT + 0.1);
      const lp = S.biquad('lowpass', 900, 0.5), g = S.gain(0);
      S.chain(nz, lp, g, out); S.auto(g.gain, this.ham);
    }
  }
}

/** String section: detuned saw-ish trios per voice, shared tone filter, bow tremolo, stereo ensemble chorus. */
export class Strings {
  constructor(n) {
    this.pool = new Pool(n, () => {
      const v = { f: new Track(220), g: new Track(0), p: new Track(0) };
      v.cont = [v.g]; v.gains = [v.g];
      return v;
    });
  }
  /** o: {att, rel, to} — `to` = velocity reached at the end of the note (crescendo / diminuendo) */
  note(t, dur, m, vel, o = {}) {
    const att = o.att ?? 0.35, rel = o.rel ?? 0.6;
    const v = this.pool.alloc(t, t + dur + rel);
    v.f.set(t, mtof(m));
    v.p.set(t, -panFor(m, 40, 88, 0.6));
    const k = 0.085 * clamp(1.15 - (m - 55) / 80, 0.7, 1.3);
    v.g.hold(t).lin(t + Math.min(att, dur), vel * k);
    if (o.to !== undefined) v.g.lin(t + dur, o.to * k); else v.g.hold(t + dur);
    v.g.lin(t + dur + rel, 0);
  }
  build(S, out, cut, trem) {
    const end = S.endT, begin = Math.min(...this.pool.voices.map((v) => v.t0)) - 0.5;
    const sum = S.gain(1), lp = S.biquad('lowpass', 2400, 0.4), body = S.biquad('peaking', 520, 0.9, 3);
    const air = S.biquad('highshelf', 5000, 0.7, -4), tg = S.gain(1);
    S.chain(sum, lp, body, air, tg);
    S.auto(lp.frequency, cut);
    // bow tremolo: two slightly different LFOs so it never sounds mechanical
    S.auto(tg.gain, trem.scaled(-0.42).shift(1));
    for (const [hz, k] of [[11.3, 0.27], [8.7, 0.15]]) {
      const l = S.osc('triangle', hz, trem.firstActive - 0.1, end), lg = S.gain(0);
      S.auto(lg.gain, trem.scaled(k)); S.chain(l, lg); lg.connect(tg.gain);
    }
    // ensemble chorus
    const dry = S.gain(0.5); S.chain(tg, dry, out);
    // the modulated delays also carry the section vibrato (cheaper than modulating 48 oscillators)
    for (const [dt, hz, depth, pan, vhz] of [[0.019, 0.53, 0.0022, -0.8, 5.3], [0.027, 0.71, 0.0026, 0.8, 5.9], [0.034, 0.37, 0.003, 0.1, 4.8]]) {
      const d = S.delay(dt, 0.08), l = S.osc('sine', hz, begin, end), lg = S.gain(depth), pn = S.pan(pan), g = S.gain(0.5);
      const vl = S.osc('sine', vhz, begin, end), vlg = S.gain(0.00011);
      S.chain(l, lg); lg.connect(d.delayTime); S.chain(vl, vlg); vlg.connect(d.delayTime);
      S.chain(tg, d, g, pn, out);
    }
    for (const v of this.pool.voices) {
      if (v.t0 === Infinity || S.dead(v.t1)) continue;
      const g = S.gain(0), pn = S.pan(0);
      const dets = [-9 - v.idx % 3, 2 + (v.idx % 4), 11 - (v.idx % 2) * 3];
      for (const [a, b] of S.spans(v)) dets.forEach((d, i) => {
        const o = S.osc(i === 1 ? 'strings' : 'sawtooth', 220, a - 0.03, b + 0.05, d);
        S.auto(o.frequency, v.f, a, b);
        o.connect(g);
      });
      S.chain(g, pn, sum);
      S.auto(g.gain, v.g); S.auto(pn.pan, v.p);
    }
  }
}
// small extension used above: value offset
Track.prototype.shift = function (dv) { this.v0 += dv; for (const q of this.p) q.v += dv; return this; };

/** Horns / low brass: mellow harmonic wave, lowpass that opens with loudness. */
export class Horns {
  constructor(n) {
    this.pool = new Pool(n, () => {
      const v = { f: new Track(220), g: new Track(0), c: new Track(600) };
      v.cont = [v.g, v.c]; v.gains = [v.g];
      return v;
    });
  }
  note(t, dur, m, vel, o = {}) {
    const att = o.att ?? 0.11, rel = o.rel ?? 0.3, f = mtof(m);
    const v = this.pool.alloc(t, t + dur + rel);
    const to = o.to ?? vel;
    v.f.set(t, f * 0.985).exp(t + 0.06, f);
    v.g.hold(t).lin(t + Math.min(att, dur), vel * 0.2).lin(t + dur, to * 0.2).lin(t + dur + rel, 0);
    const cf = (x) => Math.min(f * (1.3 + 4.2 * x), 5200);
    v.c.cut(t).lin(t + 0.001, cf(vel * 0.5)).lin(t + Math.min(att * 1.5, dur), cf(vel)).lin(t + dur, cf(to)).lin(t + dur + rel, cf(to * 0.3));
  }
  build(S, out) {
    for (const v of this.pool.voices) {
      if (v.t0 === Infinity || S.dead(v.t1)) continue;
      const lp = S.biquad('lowpass', 600, 0.8), g = S.gain(0), pn = S.pan(-0.3 + 0.2 * v.idx);
      for (const [a, b] of S.spans(v)) { const o = S.osc('horn', 220, a - 0.03, b + 0.05); S.auto(o.frequency, v.f, a, b); o.connect(lp); }
      S.auto(lp.frequency, v.c); S.auto(g.gain, v.g);
      S.chain(lp, g, pn, out);
    }
  }
}

/** Contrabass / cello bass line with a sine fundamental. */
export class Bass {
  constructor(n) {
    this.pool = new Pool(n, () => {
      const v = { f: new Track(60), g: new Track(0) };
      v.cont = [v.g]; v.gains = [v.g];
      return v;
    });
  }
  note(t, dur, m, vel, o = {}) {
    const att = o.att ?? 0.18, rel = o.rel ?? 0.5;
    const v = this.pool.alloc(t, t + dur + rel);
    v.f.set(t, mtof(m));
    v.g.hold(t).lin(t + Math.min(att, dur), vel * 0.3).lin(t + dur, (o.to ?? vel) * 0.3).lin(t + dur + rel, 0);
  }
  build(S, out) {
    for (const v of this.pool.voices) {
      if (v.t0 === Infinity || S.dead(v.t1)) continue;
      const lp = S.biquad('lowpass', 420, 0.6), g = S.gain(0), sg = S.gain(0.9), hg = S.gain(0.5);
      for (const [a, b] of S.spans(v)) {
        const o = S.osc('sawtooth', 60, a - 0.03, b + 0.05, 4), o2 = S.osc('sawtooth', 60, a - 0.03, b + 0.05, -5);
        const s = S.osc('sine', 60, a - 0.03, b + 0.05);
        for (const x of [o, o2, s]) S.auto(x.frequency, v.f, a, b);
        o.connect(hg); o2.connect(hg); s.connect(sg);
      }
      hg.connect(lp); sg.connect(g); lp.connect(g);
      S.auto(g.gain, v.g); g.connect(out);
    }
  }
}

/** Timpani: tuned drum partials 1 : 1.5 : 2 with a pitch dip and a soft mallet thwack. */
export class Timp {
  constructor(n) {
    this.pool = new Pool(n, () => {
      const v = { f: new Track(100), g: new Track(0), g2: new Track(0) };
      v.cont = [v.g, v.g2, v.f]; v.gains = [v.g, v.g2];
      return v;
    });
    this.thw = new Track(0); this.thwEnd = -1;
  }
  hit(t, m, vel) {
    const f = mtof(m), pk = 0.75 * Math.pow(vel, 1.3);
    const v = this.pool.alloc(t, t + 1.7);
    v.f.set(t, f * (1 + 0.07 * vel)).exp(t + 0.07, f);
    v.g.hold(t).lin(t + 0.004, pk).exp(t + 0.3, pk * 0.42).exp(t + 1.6, 1e-4).lin(t + 1.7, 0);
    v.g2.hold(t).lin(t + 0.003, pk * 0.55).exp(t + 0.5, pk * 0.04).exp(t + 1.0, 1e-4).lin(t + 1.1, 0);
    if (t > this.thwEnd) {
      this.thw.hold(t).lin(t + 0.003, 0.9 * vel).exp(t + 0.05, 0.02 * vel).lin(t + 0.065, 0);
      this.thwEnd = t + 0.07;
    }
  }
  roll(t0, t1, m, v0, v1, rate = 13.5, rng) {
    let t = t0;
    while (t < t1 - 0.02) {
      const x = (t - t0) / (t1 - t0);
      this.hit(t, m, (v0 + (v1 - v0) * x * x) * (0.9 + 0.1 * rng.next()));
      t += (1 / rate) * (0.9 + 0.2 * rng.next());
    }
  }
  build(S, out) {
    let any = false;
    for (const v of this.pool.voices) {
      if (v.t0 === Infinity || S.dead(v.t1)) continue;
      any = true;
      const g = S.gain(0), g2 = S.gain(0);
      const f15 = v.f.scaled(1.5);
      for (const [a, b] of S.spans(v)) {
        const o = S.osc('sine', 100, a - 0.03, b + 0.05), o2 = S.osc('triangle', 150, a - 0.03, b + 0.05);
        S.auto(o.frequency, v.f, a, b); S.auto(o2.frequency, f15, a, b);
        o.connect(g); o2.connect(g2);
      }
      S.auto(g.gain, v.g); S.auto(g2.gain, v.g2);
      g.connect(out); g2.connect(out);
    }
    if (any && this.thw.p.length && !S.dead(this.thw.lastT)) {
      const nz = S.noise('pink', this.thw.firstActive - 0.05, this.thw.lastT + 0.1);
      const lp = S.biquad('lowpass', 1400, 0.6), g = S.gain(0);
      S.chain(nz, lp, g, out); S.auto(g.gain, this.thw);
    }
  }
}

/** Suspended cymbal: swells and crashes on one noise voice. */
export class Cymbal {
  constructor() { this.g = new Track(0); this.c = new Track(5000); }
  swell(t0, t1, pk, tail = 0.5) {
    this.g.cut(t0).lin(t0 + (t1 - t0) * 0.55, Math.max(this.g.lastV, pk * 0.18)).lin(t1, pk).exp(t1 + tail, Math.max(pk * 0.02, 1e-4)).lin(t1 + tail + 0.1, 0);
    this.c.cut(t0).lin(t1, 6500);
  }
  crash(t, pk, decay = 2.6) {
    this.g.cut(t).lin(t + 0.005, pk).exp(t + 0.25, pk * 0.5).exp(t + decay, 1e-4).lin(t + decay + 0.1, 0);
    this.c.cut(t).set(t, 3800).lin(t + decay, 7000);
  }
  build(S, out) {
    if (!this.g.p.length || S.dead(this.g.lastT)) return;
    const nz = S.noise('white', this.g.firstActive - 0.05, this.g.lastT + 0.1);
    const hp = S.biquad('highpass', 5000, 0.6), pk = S.biquad('peaking', 8200, 1.2, 5), g = S.gain(0);
    S.chain(nz, hp, pk, g, out);
    S.auto(hp.frequency, this.c); S.auto(g.gain, this.g);
  }
}

export const PIANO = { wave: 'piano', det: 3.5, att: 0.012, d1: 0.32, drop: 0.5, rel: 0.45, level: 0.5, width: 0.35,
  tau: (m) => clamp(5.5 * Math.pow(2, -(m - 36) / 20), 0.9, 6), c0: 2.2, cv: 7.5, c1: 1.9, cmin: 420, ct: 0.55, hammer: 0.5 };
export const HARP = { wave: 'harp', det: 0, att: 0.003, d1: 0.12, drop: 0.55, rel: 0.5, level: 0.5, width: 0.6,
  tau: (m) => clamp(2.4 * Math.pow(2, -(m - 48) / 24), 0.5, 3), c0: 4, cv: 8, c1: 2.2, cmin: 500, ct: 0.3, q: 0.7 };
export const CELESTA = { wave: 'celesta', det: 6, att: 0.002, d1: 0.08, drop: 0.5, rel: 0.6, level: 0.3, width: 0.5,
  tau: (m) => clamp(1.6 * Math.pow(2, -(m - 72) / 24), 0.4, 2), c0: 9, cv: 6, c1: 5, cmin: 2000, ct: 0.25 };
