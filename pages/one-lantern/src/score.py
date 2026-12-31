#!/usr/bin/env python3
"""One Lantern - 44 s score and sound design. The sheep are real: recordings in voices/
(CC0, see the README); all the rest is synthesised here from numbers. Writes music.wav, fx.wav, mix.wav (48 kHz/16 bit/stereo).
music.wav + fx.wav == mix.wav (the stems carry the same ducking and master gain).
Run:  python3 score.py [--stems]      (--stems also saves analysis/stems.npz)"""
import os
for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[k] = "1"
import sys, time, zlib, wave, json
import numpy as np
from scipy.signal import lfilter, butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d, maximum_filter1d
T0 = time.time(); HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000; DUR = 44.0; N = int(SR * DUR); TAIL = SR * 4; PI2 = 2 * np.pi
R = np.random.default_rng(2027)
def seed(name):
    """Every section draws from its own stream, so that editing one leaves the others alone."""
    global R; R = np.random.default_rng([2027, zlib.crc32(name.encode())])
hz = lambda m: 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)
tt = lambda d: np.arange(int(d * SR)) / SR
db = lambda x: 10 ** (np.asarray(x, float) / 20)
sm = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
def pts(t, *p): p = np.array(p, float); return np.interp(t, p[:, 0], p[:, 1])

# ------------------------------------------------------------------ buses
BUS = {}; NOTES = []
def bus(k):
    if k not in BUS: BUS[k] = np.zeros((2, N + TAIL), np.float32)
    return BUS[k]
def place(k, x, t, g=1.0, pan=0.0):
    """Add a mono or stereo sound at time t. Mono: equal power pan plus a small time difference."""
    b = bus(k); i = int(round(t * SR))
    if x.ndim == 1:
        a = (pan + 1) * np.pi / 4; itd = int(abs(pan) * .00035 * SR)
        chans = ((0, np.cos(a), itd if pan > 0 else 0), (1, np.sin(a), itd if pan < 0 else 0))
        for c, w, d in chans:
            j = i + d; s = max(0, -j); n = min(len(x), N + TAIL - j)
            if n > s: b[c, j + s:j + n] += (x[s:n] * (w * g * 1.0)).astype(np.float32)
    else:
        s = max(0, -i); n = min(x.shape[1], N + TAIL - i)
        if n > s: b[:, i + s:i + n] += (x[:, s:n] * g).astype(np.float32)

# ------------------------------------------------------------------ filters
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, 23000)], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def peak(f, q, g):
    A = 10 ** (g / 40); w = PI2 * f / SR; a = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + a * A, -2 * c, 1 - a * A]); d = np.array([1 + a / A, -2 * c, 1 - a / A]); return np.r_[b / d[0], d / d[0]]
def shelf(f, g, high):
    A = 10 ** (g / 40); w = PI2 * f / SR; c = np.cos(w); al = np.sin(w) / 2 * np.sqrt(2); s = 2 * np.sqrt(A) * al; k = -1 if high else 1
    b = np.array([A * ((A + 1) - k * (A - 1) * c + s), k * 2 * A * ((A - 1) - k * (A + 1) * c), A * ((A + 1) - k * (A - 1) * c - s)])
    a = np.array([(A + 1) + k * (A - 1) * c + s, k * -2 * ((A - 1) + k * (A + 1) * c), (A + 1) + k * (A - 1) * c - s]); return np.r_[b / a[0], a / a[0]]
def eq(x, *secs): return sosfilt(np.array(secs), x)
def tvfilt(x, fn, n=1024):
    """Filter whose shape moves in time. fn(freqs[1,F], times[T,1]) -> gain."""
    h = n // 4; L = len(x); p = np.r_[np.zeros(n), x, np.zeros(2 * n)]; w = np.sqrt(np.hanning(n + 1)[:-1])
    k = (len(p) - n) // h; F = np.lib.stride_tricks.sliding_window_view(p, n)[::h][:k] * w
    X = np.fft.rfft(F, axis=1); f = np.fft.rfftfreq(n, 1 / SR)[None]; t = ((np.arange(k) * h - n / 2) / SR)[:, None]
    Y = np.fft.irfft(X * fn(f, t), n, axis=1) * w * .5; out = np.zeros(len(p))
    for q in range(4):
        S = Y[q::4]; out[q * h:q * h + S.size] += S.reshape(-1)
    return out[n:n + L]
def noise(n): return R.standard_normal(int(n))
def drift(n, rate, amt=1.0):
    """Slow smooth random wander, about `rate` changes a second, unit variance times amt."""
    m = max(4, int(n / SR * rate) + 4); return np.interp(np.arange(n), np.linspace(0, n, m), R.standard_normal(m)) * amt
def modes(f, a, alpha, n, ph=None):
    """Sum of decaying sinusoids by two-pole recursion (cheap)."""
    y = np.zeros(n); imp = np.zeros(n); imp[0] = 1
    for i in range(len(f)):
        if f[i] > 21000 or f[i] < 15: continue
        m = min(n, int(9.2 / alpha[i] * SR) + 64); r = np.exp(-alpha[i] / SR); w = PI2 * f[i] / SR; p = 0 if ph is None else ph[i]
        y[:m] += lfilter([a[i] * np.sin(p), a[i] * r * np.sin(w - p)], [1, -2 * r * np.cos(w), r * r], imp[:m])
    return y
def fade(x, a=.002, b=.02):
    n = x.shape[-1]; i = min(n, int(a * SR)); j = min(n, int(b * SR)); x = x.copy()
    if i: x[..., :i] *= np.sin(np.linspace(0, np.pi / 2, i)) ** 2
    if j: x[..., -j:] *= np.cos(np.linspace(0, np.pi / 2, j)) ** 2
    return x

# ------------------------------------------------------------------ plucked strings
PK = { # a0,a1: losses; p: plucking point; fc: brightness; B: stiffness; body: (freq, width, gain); nail, knock
 'zheng': dict(a0=.75, a1=1.25, p=.13, fc=2600, B=.00011, n=34, nail=.16, knock=.22, body=((190, 60, 1.0), (290, 80, .9), (430, 110, .8), (720, 200, .8), (1250, 420, .7), (2600, 1100, .55))),
 'pipa':  dict(a0=2.6, a1=2.3, p=.085, fc=3100, B=.00016, n=30, nail=.34, knock=.30, body=((330, 90, .8), (520, 130, 1.1), (850, 230, 1.1), (1500, 520, .9), (2900, 1200, .75))),
 'ruan':  dict(a0=1.9, a1=3.6, p=.20, fc=1100, B=.0001, n=22, nail=.06, knock=.45, body=((105, 45, 1.3), (190, 70, 1.1), (330, 120, .8), (700, 300, .5))),
 'bass':  dict(a0=1.7, a1=6.0, p=.24, fc=520, B=.00008, n=18, nail=.02, knock=.4, body=((62, 40, 1.4), (105, 45, 1.2), (200, 90, .8), (420, 220, .5)))}
_cache = {}
def pluck(m, dur, vel, kind, bend=None, ring=.25):
    """One plucked string: stiff modes, two polarisations that beat, plucking-point comb, body, nail and board noise."""
    v = round(float(np.clip(vel, .05, 1)) * 8) / 8; key = (round(float(m), 2), round(dur, 2), v, kind, int(R.integers(2)))
    if bend is None and key in _cache: return _cache[key]
    P = PK[kind]; f0 = float(hz(m)); n = np.arange(1, P['n'] + 1); f = n * f0 * np.sqrt(1 + P['B'] * n * n); n = n[f < 11000]; f = f[f < 11000]
    p = P['p'] * R.uniform(.9, 1.1); fc = P['fc'] * (.55 + .9 * v)
    a = np.abs(np.sin(np.pi * n * p)) / n ** .95 / np.sqrt(1 + (f / fc) ** 2.6)
    a *= .22 + sum(g / (1 + ((f - q) / w) ** 2) for q, w, g in P['body']); a *= R.uniform(.8, 1.2, len(a)); a /= np.sqrt((a * a).sum())
    al = P['a0'] * (f0 / 300) ** .35 + P['a1'] * (f / 1000) ** 1.15; L = int((dur + ring + .12) * SR)
    ph = R.uniform(-.4, .4, len(f)); det = 1 + R.uniform(1.5e-4, 5e-4)
    if bend is None: y = modes(f, a * .72, al * 1.55, L, ph) + modes(f * det, a * .42, al * .55, L, ph + .5)
    else:
        t = np.arange(L) / SR; phi = PI2 * np.cumsum(2 ** (bend(t) / 12)) / SR; y = np.zeros(L)
        for i in range(len(f)): y += a[i] * np.exp(-al[i] * .8 * t) * np.sin(f[i] * phi + ph[i])
    y[:24] *= np.linspace(0, 1, 24)
    k = int(.022 * SR); e = np.arange(k) / SR
    y[:k] += bp(noise(k), 1500, 5500 if kind != 'bass' else 2200) * np.exp(-e * 420) * P['nail'] * (.4 + v) * .8
    k = min(L, int(.12 * SR)); kf = np.array([P['body'][0][0], P['body'][1][0], P['body'][2][0]]) * R.uniform(.97, 1.03, 3)
    y[:k] += modes(kf, np.array([.5, .3, .2]) * P['knock'], np.array([38., 52, 70]), k)
    r = int(ring * SR); s = int(dur * SR); g = np.ones(L); g[s:] = np.exp(-np.arange(L - s) / SR * (4.6 / ring)); y = fade(y * g, 0, .02) * v ** 1.45 * .5
    if bend is None: _cache[key] = y
    return y

# ------------------------------------------------------------------ continuous-pitch lines (flute, bowed)
def contour(notes, t0, L, glide, scoop=0.0, vib=(5.4, .25, .22), wob=.03):
    """notes: (t, dur, midi, vel, opt) -> pitch (midi) and level curves over a whole phrase."""
    t = t0 + np.arange(L) / SR; p = np.full(L, float(notes[0][2])); a = np.zeros(L); vd = np.zeros(L)
    for i, (s, d, m, v, o) in enumerate(notes):
        k = t >= s - .004; p[k] = m
        if 'g' in o:                                   # grace note(s) before the main note
            for q, gm in enumerate(o['g']): j = (t >= s + q * .055 - .004) & (t < s + (q + 1) * .055 - .004); p[j] = gm
        if scoop and d > .3: j = (t >= s) & (t < s + .09); p[j] -= scoop * (1 - (t[j] - s) / .09)
        nxt = notes[i + 1][0] if i + 1 < len(notes) else s + d; tied = nxt - (s + d) < .03
        e = s + d; j = (t >= s - .01) & (t < (nxt - .004 if tied and i + 1 < len(notes) else e + .4)); u = t[j] - s
        shape = np.clip((u + .008) / o.get('atk', .03), 0, 1) ** .8 if not o.get('leg') else .72 + .28 * np.clip(u / .05, 0, 1)
        shape = shape * (1 + o.get('swell', .12) * np.sin(np.pi * np.clip(u / d, 0, 1))) * (1 - o.get('fall', .1) * np.clip(u / d, 0, 1))
        if not (tied and i + 1 < len(notes)): shape = shape * np.where(u > d - .03, np.exp(-np.clip(u - d + .03, 0, None) / o.get('rel', .05)), 1)
        elif not notes[i + 1][4].get('leg'): shape = shape * (1 - .55 * sm(d - .035, d, u))
        a[j] = shape * v; vd[j] = o.get('vib', 1) * sm(.12, .12 + vib[1], u) if d > .3 else .12
    c = 1 - np.exp(-1 / (glide * SR)); p = lfilter([c], [1, c - 1], p, zi=[p[0] * (1 - c)])[0]; p = lfilter([c], [1, c - 1], p, zi=[p[0] * (1 - c)])[0]
    c = 1 - np.exp(-1 / (.006 * SR)); a = lfilter([c], [1, c - 1], a)
    c = 1 - np.exp(-1 / (.05 * SR)); vd = lfilter([c], [1, c - 1], vd)
    rate = vib[0] * (1 + drift(L, 2, .05)); vph = PI2 * np.cumsum(rate) / SR
    return p + drift(L, 5, wob) , a, vd, np.sin(vph), vib[2]
def span(notes, tail=.45): t0 = notes[0][0] - .05; return t0, int((notes[-1][0] + notes[-1][1] + tail - t0) * SR)
def dizi(notes):
    """Bamboo flute: harmonics that brighten with breath, membrane buzz, turbulent noise that follows the tone."""
    t0, L = span(notes); p, a, vd, vs, dep = contour(notes, t0, L, .008, .35, (5.6, .22, .27), .035)
    f = hz(p + vd * vs * dep); ph = PI2 * np.cumsum(f) / SR; a = a * (1 + .16 * vd * vs + drift(L, 14, .035)); lev = np.clip(a, 0, 1.3)
    H = [1, .62, .40, .16, .15, .07, .06, .035, .025, .015]; y = np.zeros(L)
    for k, h in enumerate(H, 1):
        ok = 1 - sm(13000, 17000, f * k); y += h * lev ** (.75 + .30 * k) * ok * np.sin(k * ph + .7 * k * k)
    buzz = bp(np.tanh(3.0 * y) - 2.0 * y * .5, 3200, 7500) * .10 * lev               # the dimo membrane
    n = noise(L); br = bp(n, 1400, 9000) * .035 + bp(n, 500, 1800) * .02
    tone_n = lp(noise(L), 110, 1) * 5.0 * np.sin(ph) * .06 + lp(noise(L), 160, 1) * 4.0 * np.sin(2 * ph) * .035
    da = np.clip(np.gradient(a) * SR / 22, 0, 1.2); chiff = bp(noise(L), 900, 5200) * da * .09
    return t0, (y * .5 + buzz + (br + tone_n) * lev ** .6 + chiff) * .7
def saw(f, ph0=0.0):
    d = f / SR; q = (ph0 + np.cumsum(d)) % 1.0; y = 2 * q - 1; j = q < d; u = q[j] / d[j]; y[j] -= u + u - u * u - 1
    j = q > 1 - d; u = (q[j] - 1) / d[j]; y[j] -= u * u + u + u + 1; return y
def section(notes, voices=6, width=.7, centre=0.0, glide=.0085, vib=(5.3, .3, .16), bright=1.0, trem=0.0, det=.07):
    """A bowed section: each player has an own pitch, vibrato, timing and seat; band-limited saws, bow noise."""
    t0, L = span(notes, .7); out = np.zeros((2, L)); fc = 0
    for v in range(voices):
        jit = [(s + (R.normal(0, .009) if v else 0), d, m, w, o) for s, d, m, w, o in notes]
        p, a, vd, vs, dep = contour(jit, t0, L, glide * R.uniform(.8, 1.3), 0, (vib[0] * R.uniform(.92, 1.08), vib[1], vib[2] * R.uniform(.7, 1.2)), .04)
        f = hz(p + R.normal(0, det) + vd * vs * dep); y = saw(f, R.random())
        if trem: y = y * (1 - trem * (.5 + .5 * np.sin(PI2 * np.cumsum(11.5 + drift(L, 6, .8)) / SR + R.random() * 6)))
        y = y * a * (1 + drift(L, 9, .06)) + bp(noise(L), 1800, 6000) * a * .018
        # gentle bow: the brightness follows the level
        lo = lp(y, 2300 * bright, 1); y = lo + (y - lo) * np.clip(a, 0, 1) * .55
        pan = centre + width * ((v + .5) / voices * 2 - 1) * (.75 + .25 * R.random()); g = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        out[0] += y * np.cos(g); out[1] += y * np.sin(g)
    return t0, out / np.sqrt(voices) * .42
def erhu(notes):
    t0, L = span(notes); p, a, vd, vs, dep = contour(notes, t0, L, .011, .5, (5.9, .3, .34), .04); f = hz(p + vd * vs * dep)
    y = saw(f) + bp(noise(L), 1500, 7000) * .05; y = y * a * (1 + .1 * vd * vs + drift(L, 11, .05)); return t0, y * .4
def sheng(ms, dur, vel, atk=.04, rel=.09):
    """Mouth organ chord: beating free reeds (two per note), odd-rich spectrum, breath swell."""
    L = int((dur + rel * 5) * SR); t = np.arange(L) / SR; out = np.zeros((2, L)); e = np.clip(t / atk, 0, 1) ** 1.2 * np.where(t > dur, np.exp(-(t - dur) / rel), 1) * (1 + .1 * np.sin(np.pi * np.clip(t / dur, 0, 1)))
    for i, m in enumerate(ms):
        for q in (0, 1):
            f = hz(m + R.normal(0, .025)) * (1 + drift(L, 4, .0006)); u = R.random(); y = saw(f, u) - .85 * saw(f, u + .36); g = ((i / max(1, len(ms) - 1) - .5) * .9 + (q - .5) * .5 + 1) * np.pi / 4
            out[0] += y * np.cos(g); out[1] += y * np.sin(g)
    return out * e * vel ** 1.2 * .13
# ------------------------------------------------------------------ bells and percussion
def bell(m, vel=.6, kind='cel'):
    f = float(hz(m)); v = vel ** 1.4
    if kind == 'cel': q, a, al = [1, 1.0009, 2.003, 3.98, 6.6, 10.1], [.7, .3, .10, .16 * vel, .06 * vel, .035 * vel], np.array([3.4, 2.6, 5, 11, 26, 45]) * (f / 900) ** .35
    else: q, a, al = [1, 1.0016, 2.72, 2.728, 5.18, 5.2, 8.3], [.6, .4, .28, .2, .13 * vel, .1 * vel, .07 * vel], np.array([1.5, 1.2, 2.6, 2.2, 5.5, 5, 11]) * (f / 1100) ** .3
    q = np.array(q); a = np.array(a); y = modes(f * q, a, al, int(3.4 * SR), R.uniform(0, 1, len(q))); k = 200; y[:k] += bp(noise(k), 3000, 9000) * np.linspace(1, 0, k) ** 2 * .06 * vel; y[:12] *= np.linspace(0, 1, 12)
    return fade(y, 0, .3) * v * .5
def block(f=980, vel=.6):
    n = int(.2 * SR); r = np.array([1, 1.51, 2.42, 3.9]) * f * R.uniform(.992, 1.008); y = modes(r, np.array([.8, .45, .25, .1 * vel]), np.array([46, 62, 95, 160.]), n); k = int(.004 * SR); y[:k] += bp(noise(k), 1500, 8000) * np.linspace(1, 0, k) * .35
    return fade(y, .0003, .05) * vel ** 1.4 * .6
def tanggu(vel=.7, f=92., size=1.0, stick=1.0):
    """Barrel drum: the pitch falls after the blow, membrane modes, air mode, stick and skin noise."""
    d = 1.1 * size; n = int(d * SR); t = np.arange(n) / SR; f = f * R.uniform(.985, 1.015); gl = 1 + (.22 + .22 * vel) * np.exp(-t * 34); ph = PI2 * np.cumsum(f * gl) / SR; y = np.zeros(n)
    for q, a, al in ((1, 1, 5.2), (1.593, .55, 8.5), (2.135, .34, 12), (2.296, .25, 13), (2.653, .2, 16), (2.917, .16, 18), (3.5, .12, 24), (4.23, .08, 32)): y += a * (.55 + .45 * vel if q > 1 else 1) * np.exp(-al * t / size) * np.sin(q * ph + (0 if q == 1 else R.uniform(0, 1.2)))
    nz = noise(n); y += lp(nz, 900) * np.exp(-t * 60) * .9 * vel; y += bp(nz, 1100, 4200) * np.exp(-t * 150) * .75 * vel * stick
    return fade(np.tanh(y * .9), .0004, .1) * vel ** 1.5 * .8
def rim(vel=.5):
    n = int(.12 * SR); return fade(modes(np.array([430, 780, 1330, 2100.]) * R.uniform(.98, 1.02), np.array([.5, .6, .4, .2]), np.array([75, 85, 110, 150.]), n) + bp(noise(n), 1500, 6000) * np.exp(-np.arange(n) / SR * 420) * .3, .0003, .04) * vel ** 1.4 * .6
def bo(vel=.7, damp=0.0):
    """Pair of small Chinese cymbals: a dense cloud of modes plus a clash of noise. damp: held after the clash."""
    d = 2.0 if not damp else .4; n = int(d * SR); t = np.arange(n) / SR; m = 130; f = 340 * (13500 / 340) ** (np.sort(R.random(m)) ** .8); a = R.uniform(.3, 1, m) * np.exp(-((np.log2(f / 3200)) / 1.9) ** 2); al = 1.9 + 1.5 * (f / 4000) + damp * 14
    y = modes(f, a, al, n, R.uniform(0, 6.28, m)) * .13; nz = noise(n); y += bp(nz, 2600, 12000) * (np.exp(-t * (7 + damp * 20)) * .24 + np.exp(-t * 60) * .3); y += bp(nz, 500, 1600) * np.exp(-t * 40) * .3
    return fade(y, .0008, .1) * vel ** 1.4 * .55
def xiaoluo(vel=.6):
    """Small opera gong: its pitch climbs after the stroke."""
    n = int(1.2 * SR); t = np.arange(n) / SR; ph = PI2 * np.cumsum(587.3 * (1 - (.05 + .05 * vel) * np.exp(-t * 13))) / SR; y = np.zeros(n)
    for q, a, al in ((1, 1, 4.2), (1.006, .5, 3.4), (1.52, .3, 7), (2.03, .5, 6.5), (2.71, .33, 9), (3.4, .28, 12), (4.13, .2, 15), (5.3, .13, 21), (6.7, .09, 28)): y += a * np.exp(-al * t) * np.sin(q * ph + R.uniform(0, 6))
    y += bp(noise(n), 1200, 6000) * np.exp(-t * 90) * .3; return fade(y, .001, .2) * vel ** 1.4 * .3
def gong(vel=.7, d=6.0, bright=1.0, f0=73.4):
    """Big gong: 260 modes; the high ones bloom late, as energy climbs from the low ones."""
    n = int(d * SR); t = np.arange(n) / SR; m = 260; f = np.r_[f0 * np.array([1, 1.003, 1.49, 2.0, 2.006, 2.51, 3.02, 3.98, 4.6]), 260 * (7500 / 260) ** (np.sort(R.random(m)))]; a = R.uniform(.35, 1, len(f)); a[:9] = [2.6, 1.4, .9, 1.5, .9, .8, .8, .6, .5]; a[9:] *= .20 * (f[9:] / 400) ** -.35
    y = np.zeros(n); ph = R.uniform(0, 6.28, len(f)); e = [0, 160, 350, 700, 1300, 2400, 4200, 8000]
    for i in range(7):
        j = (f >= e[i]) & (f < e[i + 1]); tau = [.004, .02, .05, .10, .17, .25, .32][i]; g = [1, 1, .9, .9, .85, .7, .5][i] * (bright if i > 2 else 1)
        y += modes(f[j], a[j], .45 + 1.5 * (f[j] / 2000) ** .9, n, ph[j]) * (1 - np.exp(-t / tau)) * g
    y += lp(noise(n), 500) * np.exp(-t * 28) * .9; return fade(y, .001, min(1.5, d * .4)) * vel ** 1.3 * .17
def swell(d, vel=.6, end=.02):
    """Suspended cymbal roll that grows and is choked."""
    n = int(d * SR); t = np.arange(n) / SR; u = t / d; a = noise(n); lowb = bp(a, 700, 3000); hib = bp(noise(n), 3000, 11000); w = np.stack([lowb * u ** 1.6 * .5 + np.roll(hib, 37 * c) * u ** 2.8 * .55 for c in (0, 1)]) * (1 + .15 * np.sin(PI2 * 17 * t)); return fade(w, .02, end) * vel * .4

# ================================================================== THE MUSIC
# Beats of the one take: the tempo breathes around 130 so that every door falls on a beat.
_B = np.array([-1, 0, 7, 13, 18, 26, 30.]); _T = np.array([3.543, 4, 7.2, 10, 12.3, 16, 18.])
bt = lambda b: float(np.interp(b, _B, _T))
hum = lambda s=.006: float(np.clip(R.normal(0, s), -.014, .014))
def P(stem, kind, t, m, d, v, pan=0., g=1., role='acc', bend=None, tight=False, ring=.25):
    NOTES.append((round(t, 4), round(d, 3), m, stem, role)); place(stem + '_' + role, pluck(m, d, v * R.uniform(.93, 1.05), kind, bend, ring), t + (0 if tight else hum()), g, pan)
def LINE(stem, fn, notes, g=1., role='mel', pan=None, **k):
    for n in notes: NOTES.append((round(n[0], 4), round(n[1], 3), n[2], stem, role))
    t0, y = fn(notes, **k); place(stem + '_' + role, y, t0, g, pan or 0.)
def BELL(t, m, v, pan=0., kind='cel', g=1., role='acc', tight=False): NOTES.append((round(t, 4), 1., m, 'bells', role)); place('bells_' + role, bell(m, v, kind), t + (0 if tight else hum()), g, pan)
def D(x, t, g=1., pan=0., tight=False, k='perc_acc'): place(k, x, t + (0 if tight else hum(.004)), g, pan)
def gliss(kind, t0, t1, m0, m1, v0, v1, pan=0., g=1.):
    s = [m for m in range(30, 100) if m % 12 in (2, 4, 6, 9, 11)]; run = [m for m in s if min(m0, m1) <= m <= max(m0, m1)]; run = run[::-1] if m1 < m0 else run
    for i, m in enumerate(run): u = i / max(1, len(run) - 1); P('zheng', kind, t0 + (t1 - t0) * u ** .85, m, .7, v0 + (v1 - v0) * u, pan + (u - .5) * .5, g)
def CH(ms, t, d, v, stem='str', atk=.09, rel=.12, bright=.8, g=1., voices=3, trem=0., swell_=.15, width=.8, det=.07):
    for i, m in enumerate(ms):
        NOTES.append((round(t, 4), round(d, 3), m, stem, 'acc')); t0, y = section([(t, d, m, v, dict(atk=atk, rel=rel, swell=swell_))], voices, width * .8, (i / max(1, len(ms) - 1) - .5) * -.5, bright=bright, trem=trem, det=det); place(stem + '_acc', y, t0, g)

THEME = [(0, .5, 74), (.5, .25, 74), (.75, .25, 76), (1, .5, 78), (1.5, .5, 76), (2, .5, 74), (2.5, .5, 71), (3, 1, 69), (4, .5, 71), (4.5, .5, 74), (5, .25, 76), (5.25, .25, 78), (5.5, .25, 76), (5.75, .25, 74), (6, 1, 76)]
ACC = {0: .92, .5: .66, .25: .55, .75: .60}
def vel_at(b, top=0): return ACC.get(round(b % 1, 2), .6) * (1.0 if int(b) % 2 == 0 else .88) + top

def m_open():
    seed('open')
    for i, (t, m) in enumerate([(.30, 50), (.42, 57), (.55, 62), (.69, 66)]): P('zheng', 'zheng', t, m, 2.0 - t * .5, .42 + .03 * i, -.25 + .1 * i, .9, ring=.7)
    CH([50, 57, 62, 66], .12, 1.95, .30, atk=.9, rel=.35, bright=.55, g=.62); CH([43, 55, 59, 62, 69], 2.0, 1.7, .32, atk=.5, rel=.25, bright=.55, g=.60)
    for t, m, v, p in [(.82, 81, .5, .3), (1.15, 83, .42, .15), (1.52, 86, .5, .4), (2.55, 93, .3, -.3), (3.05, 90, .28, .35)]: BELL(t, m, v, p, 'cel', .75, 'mel' if t < 2 else 'acc')
    P('zheng', 'zheng', 2.02, 43, 1.5, .45, -.2, .9, ring=.5); P('zheng', 'zheng', 2.14, 55, 1.4, .36, -.1, .9); 
    up = lambda t: 2 * sm(.10, .20, t) + .22 * np.sin(PI2 * 5.6 * t) * sm(.2, .32, t)
    P('zheng', 'zheng', 2.27, 76, .5, .56, .05, 1, 'mel', up)
    for t, m, d, v in [(2.66, 74, .3, .46), (2.90, 71, .3, .42), (3.13, 69, .42, .38)]: P('zheng', 'zheng', t, m, d, v, .05, 1, 'mel')
def m_run():
    seed('run')
    # upbeat and lane: pipa and woodblock
    for b, m in [(-1, 69), (-.5, 71)]: P('pipa', 'pipa', bt(b), m, .2, .74, -.08, 1, 'mel', tight=b == -1)
    D(block(820, .7), bt(-1), .55, .35, True); D(block(980, .6), bt(-.5), .5, .35)
    for b, d, m in THEME:
        L = bt(b + d) - bt(b)
        if d >= 1:                                      # long notes: lunzhi, the pipa's five-finger tremolo
            n = int(L / .062)
            for i in range(n): P('pipa', 'pipa', bt(b) + i * L / n, m, .07, (.85 if i == 0 else .46 + .12 * np.sin(np.pi * i / n)), -.08, .95, 'mel', ring=.05)
        else: P('pipa', 'pipa', bt(b), m, L * .9, vel_at(b), -.08, 1, 'mel', ring=.14)
    for b, m in [(0, 74), (2.5, 71), (4, 71)]: P('pipa', 'pipa', bt(b) - .055, m + 2 if m != 71 else 74, .05, .42, -.08, .8, 'mel', ring=.03)   # grace notes
    LN = {0: (50, 57, 62, 66), 2: (47, 54, 59, 62), 4: (43, 50, 59, 62), 6: (45, 52, 57, 62)}
    for b, c in LN.items():
        P('ruan', 'bass', bt(b), c[0] - (12 if c[0] > 47 else 0), .42, .8, 0, 1.1); P('ruan', 'ruan', bt(b), c[0], .3, .6, .25); P('ruan', 'ruan', bt(b + 1), c[1], .3, .55, .25)
        for q, i in [(.5, 2), (.5, 3), (1.5, 2), (1.5, 3)]:
            if b + q < 7: P('ruan', 'ruan', bt(b + q) + i * .008, c[i], .13, .46, .38, .85, ring=.07)
    for b in np.arange(0, 7, .5):
        D(block(980 if b % 1 else 760, .62 if b % 2 == 0 else .42 + .1 * (b % 1 > 0)), bt(b), .5, .42)
        if b % 2 == 1.5: D(block(980, .34), bt(b + .25), .5, .42)
    for b in (0, 2, 4, 6): D(tanggu(.42, 108, .7), bt(b), .55, -.15)
    CH([57, 62], bt(0), bt(4) - bt(0), .28, atk=.25, bright=.55, g=.5); CH([59, 62], bt(4), bt(6) - bt(4), .3, atk=.12, bright=.55, g=.5); CH([57, 64], bt(6), bt(7) - bt(6), .32, atk=.12, bright=.55, g=.5)
    D(xiaoluo(.42), bt(7) - .0, .5, .3)
    # kitchen: warm, low, close. The tune goes to the middle strings and the zheng an octave down.
    K = [(7, .5, 78), (7.5, .5, 81), (8, .5, 83), (8.5, .25, 81), (8.75, .25, 83), (9, .5, 81), (9.5, .5, 78), (10, .5, 76), (10.5, .25, 78), (10.75, .25, 76), (11, 1, 74), (12, .5, 71), (12.5, .5, 74)]
    for b, d, m in K: P('zheng', 'zheng', bt(b), m - 12, (bt(b + d) - bt(b)) * 1.1, vel_at(b), -.1, 1.15, 'mel', ring=.2)
    LINE('erhu', erhu, [(bt(b), (bt(b + d) - bt(b)) * .97, m - 12, .62 + .2 * (d >= 1) + .1 * (b % 1 == 0), dict(atk=.045, leg=1) if b % 1 else dict(atk=.05)) for b, d, m in K], .85)
    KH = {7: (45, 57, 61 + 1, 64), 8: (43, 55, 59, 62), 10: (40, 55, 59, 64), 11: (45, 57, 62, 64), 12: (43, 55, 59, 62)}
    for b, c in KH.items():
        P('ruan', 'bass', bt(b), c[0], .5, .85, 0, 1.15)
        for q in ((.5,) if b in (7, 11, 12) else (.5, 1, 1.5)):
            for i in (1, 2, 3): P('ruan', 'ruan', bt(b + q) + i * .007, c[i], .15, .48 if q != 1 else .36, .3 - .15 * i, .85, ring=.09)
        e = min([x for x in list(KH) + [13] if x > b]); place('sheng_acc', sheng(c[1:], bt(e) - bt(b) - .04, .5, .07), bt(b), .55)
        for m in c[1:]: NOTES.append((bt(b), .4, m, 'sheng', 'acc'))
    for b in np.arange(7, 13, .5): D(rim(.5 if b % 1 else .34), bt(b), .38, -.35)
    for b in (8, 10, 12): D(tanggu(.45, 98, .7, .3), bt(b), .6, .1)
    # courtyard: only the flute and bells, and air
    Cn = [(13, 1.5, 81, .80, dict(atk=.022, g=[83], swell=.25)), (14.5, .5, 83, .66, dict(leg=1)), (15, 1.25, 86, .88, dict(leg=1, swell=.2, g=[83])), (16.25, .25, 83, .66, dict(leg=1)), (16.5, .5, 81, .66, dict(leg=1)), (17, .5, 81, .72, dict(atk=.03)), (17.5, .5, 83, .80, dict(leg=1))]
    LINE('dizi', dizi, [(bt(b) + (.0 if b == 13 else hum()), bt(b + d) - bt(b), m, v, o) for b, d, m, v, o in Cn], .62, pan=.12)
    for b, m, v, p in [(13, 74, .6, -.45), (13, 81, .5, .45), (13.75, 90, .42, .3), (14.25, 93, .36, -.3), (15, 78, .5, .5), (15.02, 86, .42, -.5), (15.75, 93, .38, .2), (16.25, 98, .3, -.2)]: BELL(bt(b), m, v, p, 'small' if b in (13, 15) else 'cel', .62, tight=b == 13)
    gliss('zheng', bt(17), bt(18) - .03, 50, 86, .3, .72, 0, .8); place('perc_acc', swell(bt(18) - bt(16.7), .5, .05), bt(16.7), .55)
    for i, b in enumerate((17, 17.25, 17.5, 17.75)): D(tanggu(.35 + .12 * i, 104, .7), bt(b), .6, -.1)
    # hall: everybody plays
    H = [(b + 18, d, m) for b, d, m in THEME[:-1]] + [(24, 1, 76), (25, .5, 78), (25.5, .5, 81), (26, .5, 83), (26.5, .25, 81), (26.75, .25, 83), (27, .5, 86), (27.5, .5, 83)]
    hv = lambda b: .78 + .14 * (b % 1 == 0) + .05 * (b % 2 == 0) + (.012 * (b - 24) if b > 24 else 0)
    orn = {18: [90], 20: [88], 22: [86], 26: [93]}
    LINE('dizi', dizi, [(bt(b), (bt(b + d) - bt(b)) * (.96 if d > .25 else 1), min(m + 12, 95), hv(b), dict(atk=.02, **({'g': orn[b]} if b in orn else {}), **({'leg': 1} if b % .5 else {}))) for b, d, m in H] + [(bt(28), bt(30) - bt(28) - .03, 88, .95, dict(atk=.03, swell=.25, fall=-.15, rel=.012))], .62, pan=.18)
    LINE('strmel', section, [(bt(b), (bt(b + d) - bt(b)) * .97, m, hv(b), dict(atk=.035)) for b, d, m in H] + [(bt(28), bt(30) - bt(28) - .02, 76, .95, dict(atk=.05, swell=.1, fall=-.25, rel=.012))], 1.18, voices=8, width=.75, centre=-.2, bright=1.25)
    for b, d, m in H:
        L = bt(b + d) - bt(b); n = max(1, int(L / .075)) if d >= .5 else 1
        for i in range(n): P('pipa', 'pipa', bt(b) + i * L / n, m, L / n * .9, hv(b) * (1 if i == 0 else .6), .1, .72, 'mel', ring=.06)
    HH = {18: (38, 50, 57, 62, 66, 69), 20: (35, 47, 54, 62, 66, 71), 22: (43, 43, 55, 59, 62, 71), 24: (45, 45, 52, 57, 62, 69), 26: (43, 43, 55, 59, 62, 69), 27: (47, 47, 54, 62, 66, 71)}
    for b, c in HH.items():
        e = min([x for x in list(HH) + [28] if x > b]); L = bt(e) - bt(b)
        CH(c[2:5], bt(b), L - .03, .55, atk=.05, rel=.08, bright=.95, g=.62); CH([c[1]], bt(b), L - .03, .7, stem='low', atk=.04, rel=.08, bright=.8, g=.85, voices=4, width=.35)
        for q in np.arange(0, e - b, 1.): P('ruan', 'bass', bt(b + q), c[0] if q % 2 == 0 else c[1], .36, .9 - .15 * (q % 2), 0, 1.15)
        for q in np.arange(.5, e - b, 1.):
            place('sheng_acc', sheng(c[3:], .13, .62, .015, .04), bt(b + q), .72); [NOTES.append((bt(b + q), .13, m, 'sheng', 'acc')) for m in c[3:]]
        for q in np.arange(0, e - b, .25):
            P('zheng', 'zheng', bt(b + q), (c[2:] + tuple(x + 12 for x in c[3:]))[[0, 2, 3, 1, 4, 3, 2, 1][int(q * 4) % 8]], .16, .5 if q % 1 else .62, -.45, .55, ring=.12)
    LINE('inner', section, [(bt(b), (bt(b + d) - bt(b)) * .97, m, .7, dict(atk=.05)) for b, d, m in [(18, 1, 66), (19, 1, 69), (20, 1, 66), (21, 1, 62), (22, 1.5, 67), (23.5, .5, 66), (24, 1, 64), (25, 1, 69), (26, 1, 71), (27, 1, 66)]], .62, 'acc', voices=4, width=.4, centre=.35, bright=.8)
    pat = [(0, .85), (.75, .45), (1, .62), (1.5, .5), (1.75, .42)]
    for bar in range(18, 28, 2):
        for q, v in pat: D(tanggu(v, 94, .8), bt(bar + q), .85, -.12)
        for q, v in [(.5, .5), (1, .34), (1.5, .5)]: D(block(980, v), bt(bar + q), .42, .45)
        D(xiaoluo(.5), bt(bar + 1), .5, .35)
        D(bo(.62 if bar in (18, 22, 26) else .42, 0 if bar in (18, 22, 26) else .8), bt(bar), .55, -.3); D(bo(.34, 1), bt(bar + 1.5), .5, -.3)
    D(gong(.5, 3.0, .8), bt(18), .6, 0, True)
    for b, m, v in [(18, 86, .6), (18.5, 90, .5), (19, 93, .55), (20, 83, .5), (21, 81, .5), (22, 83, .55), (22.5, 86, .5), (24, 88, .55), (25, 93, .5), (26, 95, .55), (27, 98, .5)]: BELL(bt(b), m, v, .4, 'cel', .5)
    # the held, unresolved chord: cut at 18.0
    S = (45, 57, 62, 64, 69, 74); L = bt(30) - bt(28) - .015
    CH(S[1:], bt(28), L, .72, atk=.05, rel=.012, bright=1.1, g=.55, trem=.35, swell_=.3); CH([33 + 12, 45 - 12], bt(28), L, .8, stem='low', atk=.04, rel=.012, g=.7, voices=4, width=.3)
    P('ruan', 'bass', bt(28), 33, .8, .95, 0, 1.2, ring=.05); place('sheng_acc', sheng((62, 64, 69, 74), L, .7, .05, .008), bt(28), .7)
    n = 15
    for i in range(n): u = i / n; D(tanggu(.32 + .5 * u, 96, .7), bt(28) + L * u, .7, -.12)
    place('perc_acc', swell(L, .62, .01), bt(28), .7); D(bo(.6), bt(28), .5, -.3)

LAMPS_T = [18.6, 19.0, 19.35, 19.65, 19.9, 20.1, 20.25, 20.4]
def m_dark():
    seed('dark')
    # the held chord lives on as eight ghost voices; every dying lamp takes the highest one with it
    for m, te in zip([88, 86, 83, 81, 76, 74, 69, 62], LAMPS_T):
        t0, L = 18.0, int((te + .5 - 18.0) * SR); t = 18 + np.arange(L) / SR; NOTES.append((18.0, te - 18, m, 'str', 'acc')); y = np.zeros((2, L)); p = m - 1.3 * sm(te - .02, te + .35, t); e = sm(18.0, 18.25, t) * (1 - sm(te, te + .3, t))
        for v in range(3): s = saw(hz(p + drift(L, 4, .05) + R.normal(0, .05)), R.random()); s = lp(s, 1500, 1); g = R.uniform(.15, .85) * np.pi / 2; y += np.stack([s * np.cos(g), s * np.sin(g)])
        place('str_acc', y * e * .06 * (1 if m < 80 else .7), 18.0)
    # one heartbeat in the silence
    D(tanggu(.55, 58, 1.1, .05), 21.15, .85, 0, True); D(tanggu(.40, 54, 1.1, .05), 21.40, .85, 0, True)
def m_nian():
    seed('nian')
    CH([35, 42], 21.9, 2.9, .75, stem='low', atk=1.2, rel=.35, bright=.42, g=1.05, voices=5, swell_=.0, width=.5); CH([38, 40], 22.3, 1.7, .6, stem='low', atk=.8, rel=.5, bright=.5, g=.62, voices=4, trem=.6)
    t0, y = section([(22.35, .85, 47, .8, dict(atk=.8, swell=0, fall=-.3)), (23.2, 1.3, 40, .75, dict(atk=.03, leg=1, fall=.8, rel=.3))], 5, .6, 0, .12, bright=.7, trem=.5); place('low_acc', y, t0, .7); NOTES.append((22.35, .85, 47, 'low', 'acc')); NOTES.append((23.2, 1.3, 40, 'low', 'acc'))
    D(gong(.42, 3.4, .25, 61.7), 21.95, .75, 0, True)
    for i in range(18): u = i / 18; D(tanggu(.14 + .45 * u * u, 62, 1., .2), 22.1 + 1.08 * u, .8, -.1)
    D(gong(.95, 3.2, .8, 61.7), 23.2, .62, 0, True); D(tanggu(1, 50, 1.5, .5), 23.2, 1, 0, True)
def m_brave():
    seed('brave')
    for t, v in [(25.05, .5), (25.29, .36), (25.92, .5), (26.16, .36)]: D(tanggu(v, 58, 1.1, .05), t, .8, 0, True)
    t0, y = section([(24.9, 1.62, 76, .40, dict(atk=.35, swell=.3, rel=.12))], 2, .15, -.2, bright=.8, trem=.85); place('str_acc', y, t0, .62); NOTES.append((24.9, 1.6, 76, 'str', 'acc'))
    for i, (t, m) in enumerate([(26.4, 69), (26.62, 71), (26.86, 74)]):
        P('zheng', 'zheng', t, m, .9, .55 + .07 * i, 0, 1.1, 'mel', tight=True, ring=.4); BELL(t, m + 12, .42 + .06 * i, .2, 'cel', .6, tight=True)
    LINE('dizi', dizi, [(26.4, .22, 69 + 12, .34, dict(atk=.05)), (26.62, .24, 83, .40, dict(leg=1)), (26.86, .62, 86, .5, dict(leg=1, swell=.2, rel=.12))], .5, pan=.1)
    CH([50, 57, 66], 26.84, .6, .35, atk=.12, rel=.25, bright=.5, g=.5)
def m_fuse():
    seed('fuse'); up = [69, 71, 74, 76, 78]
    for i in range(20):
        t = 27.2 + .1 * i; u = i / 19; m = up[min(4, i // 4)]
        P('pipa', 'pipa', t, m if i % 2 == 0 else m - 12, .09, .34 + .5 * u + (.1 if i % 4 == 0 else 0), -.1, .85, 'mel', ring=.04)
        if i % 2 == 0 or u > .55: D(tanggu(.18 + .55 * u ** 1.4, 80 + 20 * u, .8, .7), t, .8, .1)
    for i, m in enumerate(up): CH([m - 12, m - 24], 27.2 + .4 * i, .39, .32 + .13 * i, atk=.04, rel=.03, bright=.8 + .1 * i, trem=.8, g=.62)
    CH([45, 33], 27.2, 1.92, .5, stem='low', atk=1.5, rel=.02, bright=.5, trem=.5, g=.8); place('perc_acc', swell(1.45, .8, .03), 27.68, .75)
    for i in range(7): D(tanggu(.55 + .05 * i, 98, .7), 28.80 + .05 * i, .6, .1)
def hit(t, v=1.0, g=True):
    D(tanggu(v, 58, 1.4), t, .95, 0, True); D(tanggu(v, 92, 1.), t, .7, -.2, True); D(bo(v), t, .62, .25, True)
    if g: D(gong(v * .8, 4, .8), t, .5, 0, True)
def m_crack():
    seed('crack'); q = .2                              # luogu dian: the gong-and-drum pattern of the lion dance
    hit(29.2)
    for k, s in enumerate('C.qCq.CCqCqC'):
        t = 29.2 + k * q
        if s == 'C' and k: D(bo(.72), t, .55, .25); D(tanggu(.85, 62, 1.1), t, .85); D(xiaoluo(.6), t, .45, -.3)
        if s == 'q': D(bo(.55, 1), t, .5, .3); D(tanggu(.6, 96, .8), t, .7, -.1)
        for j in (0, .5): D(tanggu(.42 + .12 * (j == 0) + .012 * k, 112, .6), t + j * q, .62, -.35)
    for k in (0, 3, 6, 7, 9, 11): CH([50, 57, 62, 69], 29.2 + k * q, .13, .75, atk=.012, rel=.05, bright=1.2, g=.42); P('ruan', 'bass', 29.2 + k * q, 38, .25, .95, 0, 1.2)
    ML = [(29.2, 81), (29.8, 83), (30.0, 81), (30.4, 78), (30.6, 81), (30.8, 78), (31.0, 81), (31.2, 83), (31.4, 86)]
    LINE('dizi', dizi, [(t, .17 if t < 31.2 else .19, m, .85, dict(atk=.015)) for t, m in ML], .55, pan=.2)
    for t, m in ML: P('pipa', 'pipa', t, m, .15, .85, -.1, .9, 'mel', ring=.08); P('pipa', 'pipa', t, m - 12, .15, .8, -.1, .8, 'mel', ring=.08)
def m_triumph():
    seed('triumph'); TB = lambda b: 32.6 + .4 * b if b >= 0 else 32.6 + .5 * b       # broad upbeat 31.6-32.6, then fireworks on every bar
    hit(31.6, .95)
    M = [(-2, 1, 69), (-1, 1, 71), (0, .5, 74), (.5, .25, 74), (.75, .25, 76), (1, .5, 78), (1.5, .5, 81), (2, .75, 83), (2.75, .25, 86), (3, 1, 81), (4, .5, 83), (4.5, .5, 81), (5, .25, 78), (5.25, .25, 81), (5.5, .5, 78), (6, 1.5, 76), (7.5, .5, 74), (8, .5, 76), (8.5, .5, 78), (9, .5, 81), (9.5, .5, 83), (10, 1.05, 88)]
    mv = lambda b: .86 + .1 * (b % 1 == 0) + .05 * (b % 2 == 0)
    g = {0: [90], 2: [98], 4: [98], 6: [90]}
    seg = [(TB(b), TB(b + d) - TB(b), b, d, m) for b, d, m in M]
    LINE('dizi', dizi, [(t, L * .97, min(m + 12, 98) if b != 10 else 88, mv(b), dict(atk=.02, **({'leg': 1} if b % .5 else {}))) for t, L, b, d, m in seg], .62, pan=.2)
    LINE('strmel', section, [(t, L * .97, m, mv(b), dict(atk=.035, swell=.2)) for t, L, b, d, m in seg], 1.3, voices=9, width=.8, centre=-.15, bright=1.35)
    LINE('strmel', section, [(t, L * .97, m - 12, mv(b), dict(atk=.04, swell=.2)) for t, L, b, d, m in seg], .8, voices=5, width=.5, centre=.15, bright=1.1)
    for t, L, b, d, m in seg:
        n = max(1, int(L / .08))
        for i in range(n): P('pipa', 'pipa', t + i * L / n, m, L / n * .9, mv(b) * (1 if i == 0 else .62), .1, .75, 'mel', ring=.06)
    HH = {-2: (45, 33, 57, 62, 64, 69), 0: (38, 38, 57, 62, 66, 69), 2: (43, 31, 55, 59, 62, 69), 4: (42, 42, 57, 62, 66, 69), 6: (45, 33, 57, 62, 64, 71), 8: (43, 31, 55, 59, 62, 64), 9: (47, 35, 54, 59, 62, 66), 10: (45, 33, 57, 62, 64, 69)}
    ks = list(HH) + [11]
    for b, e in zip(ks, ks[1:]):
        c = HH[b]; t = TB(b); L = TB(e) - t
        CH(c[2:], t, L - .02, .74, atk=.04, rel=.09, bright=1.0, g=.43); CH([c[0], c[1]], t, L - .02, .85, stem='low', atk=.035, rel=.09, bright=.8, g=.72, voices=4, width=.35); P('ruan', 'bass', t, c[1] if c[1] > 30 else c[0], .5, 1, 0, 1.25)
        for q in np.arange(1, e - b, 1.): P('ruan', 'bass', TB(b + q), c[0], .3, .85, 0, 1.1)
        for q in np.arange(.5, e - b, 1.): place('sheng_acc', sheng(c[3:], .15, .72, .015, .04), TB(b + q), .7); [NOTES.append((TB(b + q), .15, m, 'sheng', 'acc')) for m in c[3:]]
        if b >= 0:
            for q in np.arange(0, e - b, .25): P('zheng', 'zheng', TB(b + q), (c[2:] + tuple(x + 12 for x in c[3:]))[[0, 2, 3, 5, 6, 5, 3, 1][int(q * 4) % 8]], .16, .55 if q % 1 else .7, -.45, .55, ring=.12)
    LINE('inner', section, [(TB(b), (TB(b + d) - TB(b)) * .98, m, .85, dict(atk=.06, swell=.25)) for b, d, m in [(-2, 1, 57), (-1, 1, 62), (0, 1, 66), (1, 1, 69), (2, 1, 71), (3, 1, 67), (4, 1, 66), (5, 1, 62), (6, 1, 64), (7, 1, 69), (8, 1, 71), (9, 1, 66), (10, 1, 69)]], .8, 'acc', voices=5, width=.35, centre=.4, bright=.85)
    gliss('zheng', 31.98, 32.57, 50, 93, .35, .8, 0, .75); place('perc_acc', swell(.62, .55, .04), 31.96, .6)
    for i in range(9): D(tanggu(.4 + .05 * i, 98, .7), 31.7 + .1 * i, .7, -.1)
    for k in range(6):
        t = 32.6 + .8 * k; hit(t, .92 if k in (0, 5) else .78, k in (0, 2, 5))
        for q, v in [(.75, .5), (1, .68), (1.5, .55), (1.75, .5)]:
            if k < 5: D(tanggu(v, 96, .8), t + q * .4, .85, -.12)
        if k < 5: D(bo(.45, .9), t + .4, .5, .3); D(xiaoluo(.55), t + .4, .5, .4); D(block(980, .55), t + .2, .42, .5); D(block(980, .55), t + .6, .42, .5)
    for b, m in [(0, 86), (.5, 90), (1, 93), (2, 95), (3, 93), (4, 95), (5, 90), (6, 88), (7, 93), (8, 90), (9, 93), (10, 100)]: BELL(TB(b), m, .62, .35, 'cel', .55)
def m_end():
    seed('end')
    # reveal: the chord opens at 37.0 and every beat is longer than the last
    hit(37.0, .8)
    MEL = [(37.0, .80, 86, .95), (37.8, .42, 83, .80), (38.22, .60, 81, .84), (38.82, .32, 83, .7), (39.14, .52, 81, .70), (39.66, .5, 78, .62), (40.18, .80, 76, .50), (40.98, 1.7, 74, .56)]
    LINE('strmel', section, [(t, d * .99, m, v, dict(atk=.07, swell=.18, leg=int(i > 0), rel=.35 if i == 7 else .1)) for i, (t, d, m, v) in enumerate(MEL)], 1.1, voices=9, width=.8, centre=-.1, bright=1.05)
    LINE('erhu', erhu, [(t, d * .99, m - 12, v, dict(atk=.07, leg=int(i > 0), swell=.2, rel=.3 if i == 7 else .1)) for i, (t, d, m, v) in enumerate(MEL)], .85, pan=.12)
    LINE('dizi', dizi, [(t, d * .97, m, v * .7, dict(atk=.06, leg=int(i > 0), swell=.2, rel=.2)) for i, (t, d, m, v) in enumerate(MEL[:6])], .5, pan=.2)
    HE = [(37.0, 1.2, (38, 50, 57, 62, 66, 69), .85), (38.22, .9, (43, 50, 59, 62, 66, 69), .74), (39.14, .98, (40, 52, 57, 59, 62, 66), .62), (40.18, .78, (45, 52, 57, 62, 64, 69), .48), (40.98, 2.0, (38, 50, 57, 62, 66, 69), .56)]
    for t, d, c, v in HE:
        CH(c[2:], t, d, v, atk=.10, rel=.45 if t > 40.5 else .2, bright=.7, g=.44, swell_=.1); CH(c[:2], t, d, v, stem='low', atk=.08, rel=.45 if t > 40.5 else .18, bright=.65, g=.68, voices=4, width=.35); P('ruan', 'bass', t, c[0] if c[0] > 37 else c[0] + 12, .9, v, 0, 1.1, ring=.4)
        arp = c + tuple(x + 12 for x in c[3:]); st = min(.13, d / 9) * (1 + (t - 37) * .05)
        if t < 40.9:
            for i, m in enumerate(arp[1:]):
                if i * st < d: P('zheng', 'zheng', t + .02 + i * st, m, .8, (.62 - .025 * i) * (v + .1), -.35 + .08 * i, .58, ring=.4)
        else:
            for i, m in enumerate((38, 45, 50, 57, 62, 66, 69, 74)): P('zheng', 'zheng', t + i * .045, m, 1.6, .55 - .02 * i, -.3 + .08 * i, .8, ring=.8)
    for t, m, v, p in [(37.02, 93, .6, .3), (37.4, 90, .5, -.3), (38.25, 95, .5, .4), (38.85, 93, .42, -.2), (39.2, 91 - 1, .42, .3)]: BELL(t, m, v, p, 'cel', .6)
    for t, m, v, p in [(41.62, 81, .50, -.2), (41.95, 83, .46, .1), (42.34, 86, .50, .3)]: BELL(t, m, v, p, 'small' if m == 86 else 'cel', .8, 'mel')
    D(gong(.62, 3.4, 1.1), 41.0, .8, 0, True); D(tanggu(.4, 56, 1.3, .1), 41.0, .8, 0, True)

for f in (m_open, m_run, m_dark, m_nian, m_brave, m_fuse, m_crack, m_triumph, m_end): f()
print('music notes', len(NOTES), '%.1f s' % (time.time() - T0))

# ================================================================== THE EFFECTS
def voice(f0, amp, forms, rough=0., breath=.06, tilt=1200, n=1024, jit=.01):
    """Animal voice: a jittered pulse train through moving formants. forms: [(freq(t), width, gain)], callables of time."""
    L = len(f0); t = np.arange(L) / SR; f = f0 * (1 + drift(L, 45, jit)); y = saw(f, R.random())
    if rough: y = y * (1 - rough * (.5 + .5 * np.sin(np.pi * np.cumsum(f) / SR * 2 * .5))) 
    y = lp(y, tilt, 1) + noise(L) * breath
    def fn(q, u):
        g = np.zeros((len(u), q.shape[1]))
        for F, w, a in forms: F = F(u) if callable(F) else F; g = g + a / np.sqrt(1 + ((q - F) / (w / 2)) ** 2)
        return g
    return fade(tvfilt(y * amp, fn, n), .003, .02)
def lamb(d=.45, f=640., bend=((0, .86), (.2, 1.06), (.55, 1.0), (1, .84)), vib=.055, open_=.22, rate=13.5, breath=.05):
    """'Meh': lips closed (mm), then open to a bright e, with the quick bleating tremble."""
    n = int(d * SR); t = np.arange(n) / SR; u = t / d; tr = np.sin(PI2 * rate * t); w = sm(.18, .4, u); f0 = f * pts(u, *bend) * (1 + vib * tr * w)
    amp = pts(u, (0, 0), (.05, .5), (open_, .6), (open_ + .12, 1), (.75, .85), (1, 0)) * (1 - .33 * (1 - tr) * w * .8); o = lambda x: sm(open_ - .06, open_ + .12, x / d)
    y = voice(f0, amp, [(lambda x: 420 + 520 * o(x), 320, 1.), (lambda x: 1500 + 1000 * o(x), 420, .44), (3700, 700, .28)], .0, breath, 3800); return y / np.abs(y).max()
def real(name, speed=1.0, a=0., b=9.):
    """A real sheep from voices/. speed bends pitch and length together: over 1 a smaller animal, under 1 a bigger one."""
    with wave.open(os.path.join(HERE, 'voices', name + '.wav')) as w: x = np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768
    x = x[int(a * SR):int(b * SR)]; y = np.interp(np.arange(0, len(x) - 1, speed), np.arange(len(x)), lp(x, min(20000, 21000 / speed))); return fade(y / np.abs(y).max(), .006, .05)
FLOCK = ('ewe1', 'ewe2', 'ram1', 'ram2', 'lamb1', 'lamb2', 'lamb3')
def crack(v):
    """One firecracker: a pressure spike, a very short burst of noise and a small thump."""
    n = int(.09 * SR); t = np.arange(n) / SR; a = R.uniform(90, 240); y = noise(n) * np.exp(-t * a) * .55; y = lp(y, R.uniform(5000, 15000), 1); k = int(R.uniform(.0005, .0013) * SR); s = np.arange(n) / k; y += 1.3 * (1 - s) * np.exp(-s * 1.1) * (s < 9)
    y += np.sin(PI2 * R.uniform(110, 210) * t) * np.exp(-t * 55) * .22; return fade(y, .0001, .03) * v
def thump(f, d=.7, v=1., drop=.7, soft=.004):
    n = int(d * SR); t = np.arange(n) / SR; ph = PI2 * np.cumsum(f * (1 + drop * np.exp(-t * 26))) / SR; e = np.exp(-t * 4.2 / d); y = np.sin(ph) * e + .42 * np.sin(2.02 * ph) * e ** 2 + .22 * np.sin(3.1 * ph) * e ** 3 + lp(noise(n), 420) * np.exp(-t * 20) * 1.5; return fade(np.tanh(y * 1.3), soft, .15) * v
def snowstep(v, side):
    """A small hoof into snow: a soft thud and the squeak-crunch of packed grains."""
    n = int(.13 * SR); t = np.arange(n) / SR; g = np.zeros(n)
    for _ in range(26): i = int(abs(R.normal(.022, .02)) * SR); m = min(int(R.uniform(.001, .005) * SR), n - i); g[i:i + m] += R.uniform(.3, 1) * np.linspace(1, 0, m) if m > 0 else 0
    y = bp(noise(n), 700 * side, 4200 * side) * g * np.exp(-t * 26) * .6 + lp(noise(n), 420) * np.exp(-t * 70) * 1.4 + np.sin(PI2 * 125 * side * t) * np.exp(-t * 60) * .5; return fade(y, .0008, .03) * v
def clop(v, f):
    n = int(.12 * SR); t = np.arange(n) / SR; q = f * R.uniform(.96, 1.04); y = modes(np.array([q, q * 1.62, q * 2.7, q * 4.3]), np.array([.7, .5, .3, .12]), np.array([85, 105, 150, 220.]), n) + bp(noise(n), 1200, 5200) * np.exp(-t * 300) * .5 + np.sin(PI2 * 170 * t) * np.exp(-t * 70) * .4; return fade(y, .0004, .03) * v
def jingle(v):
    n = int(.42 * SR); f = np.array([2710, 2722, 4130, 5480, 6920, 9100.]) * R.uniform(.985, 1.015); y = modes(f, np.array([.3, .2, .4, .3, .22, .12]) * R.uniform(.2, 1.4, 6), np.array([20, 18, 24, 28, 34, 44.]), n, R.uniform(0, 3, 6)); return fade(y, .001, .05) * v * .4
def clink(v, f=2300.):
    q = f * R.uniform(.85, 1.3); n = int(.5 * SR); y = modes(q * np.array([1, 1.007, 1.58, 2.35, 3.2]), np.array([.6, .3, .35, .2, .1]), np.array([14, 11, 20, 30, 48.]), n, R.uniform(0, 3, 5)); return fade(y, .0006, .05) * v * .4
STEPS = 3.5 + np.arange(0, 1000) / 4.8; STEPS = STEPS[STEPS < 17.62]
def f_run():
    seed('run_fx')
    # snow air under everything, with tiny flakes
    n = N; t = np.arange(n) / SR; a = np.stack([bp(noise(n), 260, 1500, 1) + .35 * bp(noise(n), 1500, 6000, 1) for _ in (0, 1)]); inside = 1 - .75 * (sm(7.0, 7.4, t) * (1 - sm(9.9, 10.2, t)) + sm(12.1, 12.5, t) * (1 - sm(15.8, 16.2, t)))
    lev = pts(t, (0, 0), (.5, 1), (18, .9), (20, 1.1), (29, .8), (29.3, .3), (37, .6), (41, .8), (43.0, .5), (43.8, 0), (44, 0)); place('amb', a * lev * inside * (1 + drift(n, .7, .18)) * .011, 0)
    for _ in range(90):
        s = R.uniform(.3, 43); 
        if not (7 < s < 10 or 12.2 < s < 16 or 29 < s < 32): place('amb', bell(R.choice([98, 100, 102, 105]), .12, 'cel')[:9000] * np.linspace(1, 0, 9000), s, R.uniform(.03, .10), R.uniform(-.9, .9))
    # lantern flame at 0.8
    d = 1.0; n = int(d * SR); u = np.arange(n) / SR; fl = np.abs(np.sin(PI2 * np.cumsum(9 + drift(n, 8, 2.5)) / SR / 2)) ** 1.6 * (1 + drift(n, 14, .35)); y = lp(noise(n), 520) * fl * pts(u, (0, 0), (.012, 1), (.35, .8), (1, 0)) * 1.6 + bp(noise(n), 900, 3500) * fl ** 2 * pts(u, (0, 0), (.01, .22), (.3, .1), (1, 0)); place('fx', y, .8, .20, -.1)
    n = int(3.6 * SR); y = lp(noise(n), 380) * (1 + drift(n, 9, .4)); place('fx', fade(y, .5, .6), .1, .018, -.1)
    place('voice', real('lamb3', 1.5), 1.82, .32, .05)
    # hooves and the gold bell
    for i, s in enumerate(STEPS):
        v = R.uniform(.8, 1.05) * (1.1 if i % 2 == 0 else .88); pan = .10 if i % 2 else -.10; h = float(hum(.004)) if i else 0
        if 7.2 <= s < 10: place('fxroom', clop(v, 620 if i % 2 else 540), s + h, .19, pan)                  # kitchen: stone
        elif 12.3 <= s < 16: place('fxroom', clop(v, 430 if i % 2 else 370), s + h, .19, pan)               # hall: boards
        else: place('fx', snowstep(v, 1.06 if i % 2 else .95), s + h, .40, pan)
        place('fx', jingle(R.uniform(.5, 1) * (1 if i % 2 == 0 else .7)), s + h + .012, .17, .05)
        if R.random() < .5: place('fx', jingle(R.uniform(.2, .5)), s + h + .085, .10, .05)
    # skid in the snow
    n = int(.62 * SR); u = np.arange(n) / SR; y = noise(n) * (1 + .5 * np.sign(drift(n, 160, 1)) * drift(n, 90, .8)); y = tvfilt(y, lambda f, q: np.exp(-(np.log2((f + 1) / (2600 - 3400 * np.clip(q, 0, .5))) / 1.0) ** 2)); y = y * pts(u, (0, 0), (.02, 1), (.2, .8), (.38, .5), (.62, 0)); place('fx', y, 17.6, .27, 0)
    place('fx', snowstep(1.3, .8), 17.62, .3, 0)
    for _ in range(6): place('fx', jingle(R.uniform(.4, .9)), 17.6 + R.uniform(0, .4), .10, .05)
    place('fx', jingle(1.), 18.02, .09, .05)
def f_rooms():
    seed('rooms')
    n = int(3.3 * SR); t = 7.0 + np.arange(n) / SR; e = sm(7.05, 7.35, t) * (1 - sm(9.75, 10.2, t))
    for c, p in ((0, -.6), (1, .55)):
        siz = bp(noise(n), 2600, 9500, 1) * (.75 + .25 * drift(n, 22, 1)); pops = np.zeros(n); k = R.integers(0, n, 260); pops[k] = R.exponential(1, 260) * R.choice([-1, 1], 260); siz = siz * .45 + bp(pops, 1800, 8000) * 5; place('fxroom', siz * e, 7.0, .030, p)
    st = noise(n); y = tvfilt(st, lambda f, q: np.exp(-(np.log2((f + 1) / 1700) / 1.3) ** 2) * (.4 + .6 * np.sin(PI2 * .8 * q + 1) ** 2)); place('fxroom', y * e, 7.0, .035, .1)
    lb = lp(noise(n), 260) * np.abs(drift(n, 18, 1)); place('fxroom', lb * e, 7.0, .05, .2)               # boiling pot
    def chop(v): m = int(.11 * SR); u = np.arange(m) / SR; return fade(modes(np.array([235, 410, 690, 1180.]) * R.uniform(.96, 1.04), np.array([.8, .6, .4, .3]), np.array([60, 75, 95, 140.]), m) + bp(noise(m), 1800, 7000) * np.exp(-u * 260) * .5, .0004, .03) * v
    for b in np.arange(7.5, 13, .25):
        if b % 2 < 1.5: place('fxroom', chop(.9 if b % .5 == 0 else .6), bt(b) + hum(), .15, -.45)
    for b, v in [(7, .8), (8, .6), (8.5, .4), (9, .7), (10, .6), (10.75, .45), (11, .8), (12, .6), (12.5, .55)]: place('fxroom', clink(v, 1900 + 300 * (b % 1 > 0)), bt(b) + hum(), .16, .5)
    # family dinner: a warm crowd of sheep
    n = int(4.0 * SR); t = 12.1 + np.arange(n) / SR; e = sm(12.15, 12.6, t) * (1 - sm(15.7, 16.25, t))
    for c in range(12):
        f = R.uniform(150, 420); L = n; sy = np.clip(np.sin(PI2 * np.cumsum(R.uniform(2.6, 4.2) + drift(L, 3, .6)) / SR + R.random() * 6), 0, 1) ** .7 * (drift(L, 1.6, 1) > -.2); sy = lfilter([.002], [1, -.998], sy)
        va, vb = R.uniform(430, 750), R.uniform(1100, 2100); y = voice(f * (1 + drift(L, 4, .10)), sy, [(lambda x, va=va: va * (1 + .25 * np.sin(x * 9 + va)), 220, 1), (lambda x, vb=vb: vb * (1 + .2 * np.sin(x * 7 + vb)), 350, .5), (3000, 900, .12)], 0, .03, 1500); place('crowd', y * e, 12.1, .055, R.uniform(-.95, .95))
    for i in range(16):
        s = 12.32 + i * .225 + R.uniform(-.07, .07); y = real(FLOCK[i % 7], R.uniform(1.15, 1.6)); place('crowd', lp(y, 3200, 1), s, R.uniform(.025, .07), R.uniform(-.9, .9))
    for s, f, p in ((13.2, 480, -.6), (14.3, 620, .6), (15.0, 400, -.2)):                       # laughter: he-he-he
        for j in range(5): y = lamb(.13, f * (1.12 - .045 * j), ((0, .95), (.3, 1.05), (1, .8)), 0, .05, breath=.2); place('crowd', y, s + j * .135, .065 * (1 - .1 * j), p)
    for _ in range(13): place('fxroom', clink(R.uniform(.4, .9), R.uniform(1700, 2600)), R.uniform(12.35, 15.8), .10, R.uniform(-.8, .8))
def f_dark():
    seed('dark_fx')
    n = int(7.9 * SR); t = 17.9 + np.arange(n) / SR; e = pts(t, (17.9, 0), (18.4, .55), (20.6, 1), (21.6, .85), (22.4, 1), (23.1, .7), (24.6, .9), (25.2, .25), (25.8, 0))
    for c in (0, 1):
        c1 = 420 * 2 ** drift(n, .8, .35); c2 = 900 * 2 ** drift(n, .9, .22); T = lambda q: np.clip((q * SR).astype(int), 0, n - 1)
        y = tvfilt(noise(n), lambda f, q: .8 * np.exp(-(np.log2((f + 1) / c1[T(q)]) / .55) ** 2) + .30 * np.exp(-((f - c2[T(q)]) / 70) ** 2) + .1 * np.exp(-(np.log2((f + 1) / 3000) / 1) ** 2), 2048); place('fx', y * e * (1 + drift(n, 1.3, .22)), 17.9, .13, -.5 if c == 0 else .5)
    for i, s in enumerate(LAMPS_T):
        f = 150 * (56 / 150) ** (i / 7); v = .55 + .45 * i / 7; pan = (-1) ** i * (.55 - .06 * i); place('boom', thump(f, (.42, .36, .32, .27, .23, .2, .2, .8)[i], v, .9, .0015), s, .62, pan)
        m = int(.4 * SR); u = np.arange(m) / SR; puff_ = tvfilt(noise(m), lambda q, x: np.exp(-(np.log2((q + 1) / (1500 * np.exp(-x * 5) + 250)) / .9) ** 2)); place('boom', puff_ * np.exp(-u * 11) * np.clip(u / .006, 0, 1), s, .16 * v, pan)
    # Nian breathes, then roars
    n = int(2.6 * SR); t = np.arange(n) / SR; lev = pts(t, (0, 0), (.5, .35), (.95, .5), (1.15, .25), (1.7, .7), (2.1, 1), (2.6, .5)); f0 = pts(t, (0, 40), (.8, 46), (1.2, 40), (2.2, 56), (2.6, 60)); y = voice(f0, lev, [(280, 180, 1), (640, 280, .8), (1200, 500, .45)], .5, .05, 1100, 2048, .02); y = y * (.6 + .4 * np.sin(PI2 * np.cumsum(21 + drift(n, 6, 2)) / SR)); y = np.tanh(y / np.abs(y).max() * 2.2); place('beast', y, 21.0, .20, 0)
    d = 1.5; n = int(d * SR); t = np.arange(n) / SR; amp = pts(t, (0, 0), (.02, .75), (.22, 1), (.85, .95), (1.2, .5), (1.5, 0)); out = np.zeros((2, n))
    for k, (fm, g, ro) in enumerate(((1.0, 1.0, .7), (1.49, .6, .5), (2.02, .45, .3), (.5, .7, .2))):
        f0 = fm * R.uniform(.985, 1.015) * pts(t, (0, 82), (.20, 146), (.5, 134), (.95, 104), (1.5, 60)); y = voice(f0, amp, [(lambda x: pts(x, (0, 300), (.25, 760), (.9, 620), (1.5, 330)), 260, 1), (lambda x: pts(x, (0, 800), (.25, 1350), (.9, 1100), (1.5, 700)), 380, .9), (2600, 900, .45)], ro, .05, 3800, 2048, .014); y = y * (1 + .32 * np.sin(PI2 * np.cumsum(27 + drift(n, 9, 4)) / SR)); y /= np.abs(y).max(); q = R.uniform(-.4, .4); a = (q + 1) * np.pi / 4; out += np.stack([y * np.cos(a), y * np.sin(a)]) * g
    air = tvfilt(noise(n), lambda f, q: np.exp(-(np.log2((f + 1) / pts(q, (0, 500), (.25, 1700), (1.5, 500))) / .9) ** 2)) * amp ** 1.5; sub = np.sin(PI2 * np.cumsum(pts(t, (0, 62), (.3, 48), (1.5, 34))) / SR) * amp; out = np.tanh((out * 1.0 + air * .17 + sub * .4) * 1.0); place('beast', fade(out, .004, .1), 23.2, .60)
    place('boom', thump(60, .8, 1., .6), 23.2, .5)
def f_brave():
    seed('brave_fx')
    # the shaky breath: in, out, in - it trembles
    for s, d, fc, g, tr in ((25.0, .42, 2100, .8, .7), (25.48, .40, 1300, .7, .8), (25.98, .30, 2300, .6, .5)):
        n = int(d * SR); t = np.arange(n) / SR; y = tvfilt(noise(n), lambda f, q: np.exp(-(np.log2((f + 1) / (fc * (1 + (q / d - .5) * (.35 if fc > 2000 else -.35)))) / .45) ** 2) + .35 * np.exp(-((f - 3400) / 500) ** 2)); y *= np.sin(np.pi * np.clip(t / d, 0, 1)) ** .7 * (1 - tr * (.5 + .5 * np.sin(PI2 * 9.5 * t))); place('voice', y, s, .17 * g, .05)
    place('voice', lamb(.30, 560, ((0, 1), (.5, 1.04), (1, .8)), .05, .9, 10, .25), 25.50, .035, .05)
    # match flare and running fuse
    n = int(.5 * SR); t = np.arange(n) / SR; y = tvfilt(noise(n), lambda f, q: np.exp(-(np.log2((f + 1) / (1800 + 4200 * np.clip(q * 4, 0, 1))) / 1.0) ** 2)) * pts(t, (0, 0), (.006, 1), (.05, .5), (.13, .95), (.5, 0)); place('fx', y, 27.4, .15, -.5); place('fx', thump(120, .2, .5), 27.4, .25, -.5)
    d = 1.8; n = int(d * SR); t = np.arange(n) / SR; u = t / d; pops = np.zeros(n); k = R.integers(0, n, 420); pops[k] = R.exponential(1, 420) * R.choice([-1, 1], 420); y = tvfilt(noise(n), lambda f, q: np.exp(-(np.log2((f + 1) / (4200 + 1700 * q / d)) / .62) ** 2)) * (.7 + .3 * drift(n, 30, 1)) + bp(pops, 1600, 9000) * 5.5; y *= pts(u, (0, 0), (.05, .55), (.8, 1), (.995, 1.15), (1, 0)); a = (np.interp(u, [0, 1], [-.7, .65]) + 1) * np.pi / 4; place('fx', np.stack([y * np.cos(a), y * np.sin(a)]), 27.4, .125)
def f_crackers():
    seed('crackers'); d = 2.4; t = 29.2; place('crack', crack(1.0), 29.2, .75, 0); place('crack', crack(.9), 29.2, .5, -.5); place('boom', thump(66, .5, 1., 1.), 29.2, .55)
    while t < 31.55:
        u = (t - 29.2) / d; rate = 80 * pts(u, (0, 1), (.15, 1.15), (.5, .9), (.62, 1.2), (.85, .6), (1, .12)); t += R.exponential(1 / rate); v = np.clip(R.lognormal(-1.55, .85), .03, 1.35) * pts(u, (0, 1), (.7, 1), (1, .55)); place('crack', crack(v), t, .85, np.clip(R.normal(0, .5), -.95, .95))
    for s in (29.47, 29.71, 29.98, 30.3, 30.52, 30.83, 31.14): place('boom', thump(R.uniform(58, 92), .35, R.uniform(.6, .95), 1.), s, .30, R.uniform(-.4, .4)); place('crack', crack(1.), s, .6, R.uniform(-.6, .6))
    n = int(3 * SR); q = np.arange(n) / SR; place('fx', bp(noise(n), 300, 2500, 1) * pts(q, (0, 0), (.1, 1), (2.2, .7), (3, 0)), 29.2, .03)   # smoke and paper
    # the beast's comic yelp and flight
    n = int(.62 * SR); t = np.arange(n) / SR; u = t / .62; y = voice(pts(u, (0, 230), (.16, 640), (.3, 560), (1, 250)) * (1 + .05 * np.sin(PI2 * 12 * t) * sm(.3, .5, u)), pts(u, (0, 0), (.04, 1), (.6, .8), (1, 0)), [(lambda x: pts(x, (0, 420), (.1, 950), (.6, 480)), 260, 1), (lambda x: pts(x, (0, 1100), (.1, 1750), (.6, 1000)), 350, .75), (2900, 700, .25)], .35, .08, 2200, 1024, .025); place('beast', y / np.abs(y).max(), 30.0, .50, .2)
    s = 30.3; k = 0
    while s < 31.6: u = (s - 30.3) / 1.3; place('boom', lp(thump(86 - 10 * (k % 3), .22, .9, .8), 1500 - 1100 * u, 1), s, .36 * (1 - .75 * u), .2 + .6 * u); s += (.085, .085, .15)[k % 3]; k += 1
FW = [(32.6, 1., -.5), (33.4, .8, .45), (34.2, .95, -.15), (35.0, .82, .6), (35.8, .9, -.6), (36.6, 1.1, .1), (37.8, .5, .5), (38.9, .42, -.5), (40.1, .30, .3), (42.0, .28, -.3)]
def f_sky():
    seed('sky')
    for i, (s, v, pan) in enumerate(FW):
        far = s > 37; d = R.uniform(.5, .62); n = int(d * SR); u = np.arange(n) / n; f = 700 * (R.uniform(2.6, 3.2)) ** (u ** .7) * (1 + .012 * np.sin(PI2 * 27 * u * d)); y = (np.sin(PI2 * np.cumsum(f) / SR) * .5 + bp(noise(n), 1200, 5000) * .22) * np.sin(np.pi * u ** .7) ** 1.2; place('sky', y, s - d - .03, .055 * v, pan * .6)
        n = int(1.6 * SR); t = np.arange(n) / SR; y = thump(R.uniform(58, 76), .75, 1., .9, .001); b = noise(n); z = lp(b, 750 if not far else 330) * np.exp(-t * 5.0) * 1.9 + bp(b, 700, 3200) * np.exp(-t * 26) * (.6 if not far else .08); z[:len(y)] += y[:n] * .95; z[:60] *= np.linspace(0, 1, 60); place('sky', fade(z, 0, .3), s, .50 * v, pan * .7)
        k = int((150 if not far else 60) * R.uniform(.8, 1.2)); g = np.zeros((2, int(1.7 * SR)))
        for _ in range(k):
            q = .16 + R.gamma(2.2, .17); j = int(q * SR); m = 260
            if j + m < g.shape[1]: w = R.uniform(.2, 1) * np.exp(-q * 1.2); a = np.clip(pan + R.normal(0, .35), -1, 1); a = (a + 1) * np.pi / 4; p = noise(m) * np.exp(-np.arange(m) / R.uniform(20, 70)); g[0, j:j + m] += p * w * np.cos(a); g[1, j:j + m] += p * w * np.sin(a)
        g = np.stack([bp(c, 1700 if not far else 900, 8500 if not far else 3000, 1) for c in g]); place('sky', g, s, .42 * v)
def f_sheep():
    seed('sheep')
    # the giant: a real ram, slowed until he is as big as a hill, over his own octave below; then the lamb answers
    y = real('ram1', .43); lo = np.interp(np.arange(0, len(y) - 1, .5), np.arange(len(y)), lp(y, 700))[:len(y)]; y = np.tanh(1.3 * (lp(y, 3400, 1) + .45 * lo)); y = y / np.abs(y).max() * pts(np.arange(len(y)) / len(y), (0, .6), (.12, 1), (.6, .95), (1, .2))
    dly = int(.011 * SR); st = np.stack([y + .25 * np.r_[np.zeros(dly), y[:-dly]], y + .25 * np.r_[np.zeros(dly * 2), y[:-2 * dly]]]); place('giant', fade(st, .004, .15), 40.2, .33)
    place('voice', real('lamb1', 1.45), 41.02, .11, .12)
for f in (f_run, f_rooms, f_dark, f_brave, f_crackers, f_sky, f_sheep): f()
print('effects done %.1f s' % (time.time() - T0))

# ================================================================== SPACE
def make_ir(rt, d, pre, early, seed_, build=.03):
    """Room response: early reflections and a tail whose octaves die at their own speed."""
    seed(seed_); n = int(d * SR); t = np.arange(n) / SR; ir = np.zeros((2, n)); bands = [(20, 180), (180, 355), (355, 710), (710, 1400), (1400, 2800), (2800, 5600), (5600, 16000)]
    for c in (0, 1):
        for (lo, hi), r in zip(bands, rt): ir[c] += bp(noise(n), lo, hi, 2) * np.exp(-6.91 * t / r) * (1 - np.exp(-t / build))
        if c: ir[1] = .5 * ir[0] + .866 * ir[1]
    F = np.abs(np.fft.rfft(ir, axis=1)); q_ = np.fft.rfftfreq(n, 1 / SR); ir /= np.sqrt((F[:, (q_ > 300) & (q_ < 2000)] ** 2).mean())
    for c in (0, 1):
        for q, a in early: i = int((q + R.uniform(-.0025, .0025)) * SR); ir[c, i:i + 40] += a * R.choice([-1, 1]) * np.hanning(40) * .03
    p = int(pre * SR); return np.concatenate([np.zeros((2, p)), ir], 1)
def reverb(x, ir, width=.35):
    mid = x.astype(float); L = mid[0] + width * mid[1]; Rr = mid[1] + width * mid[0]; M = x.shape[1]; return np.stack([fftconvolve(L, ir[0])[:M], fftconvolve(Rr, ir[1])[:M]])
HALL = make_ir((2.5, 2.4, 2.2, 1.95, 1.6, 1.15, .7), 2.8, .018, [(.004, .9), (.011, .8), (.017, .7), (.023, .6), (.031, .55), (.041, .45), (.053, .4), (.068, .3)], 'hall')
SQUARE = make_ir((1.5, 1.5, 1.4, 1.2, .95, .7, .4), 1.8, .03, [(.03, 1.6), (.075, 1.3), (.12, 1.1), (.19, .8), (.27, .5), (.36, .35)], 'square', .08)
ROOM = make_ir((.5, .55, .55, .5, .42, .34, .25), .7, .004, [(.003, 1.2), (.008, 1), (.013, .9), (.019, .7)], 'room', .006)
tm = np.arange(N + TAIL) / SR
# --------- stem levels (gain dB, reverb send, eq)
MIX = {'zheng': (-3.0, .17, [peak(260, .8, -2.5), shelf(3000, 3, True)]), 'pipa': (-4.0, .13, [peak(260, .8, -1.5), shelf(4500, 2.5, True)]), 'ruan': (-4.0, .06, [peak(1500, .7, 3)]), 'dizi': (-7.0, .24, [shelf(5000, 3, True)]),
       'strmel': (-6.0, .24, [peak(420, 1, 1.5), peak(1100, 1, 1), peak(2600, 1.2, -1)]), 'str': (-8.0, .24, [peak(350, .8, -1.5), peak(1100, .6, -2.5), shelf(5500, -2, True)]), 'low': (-7.0, .12, [peak(180, .8, 1.5), peak(900, .8, 2)]),
       'inner': (-9.0, .20, [peak(500, .8, 2), peak(1300, .7, -2)]), 'erhu': (-9.0, .20, [peak(420, 1.2, 3), peak(1100, 1.2, 4), shelf(6000, -3, True)]), 'sheng': (-12.0, .17, [peak(1300, .9, 2), shelf(4500, -3, True)]), 'bells': (-9.0, .28, []), 'perc': (-4.5, .14, [shelf(3000, 2.5, True)])}
kitchen = sm(7.12, 7.35, tm) * (1 - sm(9.9, 10.02, tm)); court = sm(9.95, 10.05, tm) * (1 - sm(12.2, 12.35, tm)); sendm = 1 - .55 * kitchen + 1.1 * court
STEM = {}; dry = np.zeros((2, N + TAIL)); snd = np.zeros((2, N + TAIL));
for k, b in BUS.items():
    base, _, role = k.rpartition('_')
    if base not in MIX: continue
    g, s, e = MIX[base]; x = b.astype(float) * db(g)
    if e: x = eq(x, *e)
    x = x * (1 - kitchen) + lp(x, 2100, 1) * kitchen * 1.12              # through the kitchen the band is heard from inside warm air
    if role == 'acc' and base in ('zheng', 'str', 'sheng', 'inner', 'bells'): x = x * db(-2.2 * np.maximum(sm(12.25, 12.4, tm) * (1 - sm(16.9, 17.0, tm)), sm(31.6, 31.8, tm)))   # leave room for the tune
    STEM[k] = x; dry += x; snd += x * s * 1.35 * sendm
wet = reverb(np.stack([hp(c, 180, 1) for c in snd]), HALL) * 1.0
wet *= 1 - .6 * sm(17.99, 18.10, tm) * (1 - sm(20.5, 21, tm))
music = dry + wet; side = hp((music[0] - music[1]) / 2, 220, 1) * .55; music = music + np.stack([side, -side])      # a wider stage above the bass
fxd = np.zeros((2, N + TAIL)); sq = np.zeros_like(fxd); rm = np.zeros_like(fxd); hl = np.zeros_like(fxd)
for k, (g, a, b, c) in {'amb': (3, 0, 0, 0), 'fx': (2.5, .07, 0, 0), 'voice': (1.5, .05, 0, .08), 'fxroom': (4, 0, .25, 0), 'crowd': (4.5, 0, .35, .08), 'boom': (4, .10, 0, .18), 'beast': (2.5, .22, 0, .10), 'crack': (3.5, .20, .08, 0), 'sky': (3.5, .28, 0, .10), 'giant': (3, .05, 0, .25)}.items():
    x = bus(k).astype(float) * db(g); fxd += x; sq += a * x; rm += b * x; hl += c * x
fx = fxd + reverb(hp(sq, 160, 1), SQUARE) + reverb(hp(rm, 160, 1), ROOM) + reverb(hp(hl, 160, 1), HALL)
music, fx = music[:, :N], fx[:, :N]; tm = tm[:N]

# ================================================================== MASTER
def kw(x): return sosfilt(np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585], [1, -2, 1, 1, -1.99004745483398, .99007225036621]]), x)
def lufs(x):
    k = kw(x); h = int(.1 * SR); c = np.cumsum(np.pad((k ** 2).sum(0), (1, 0))); i = np.arange(0, x.shape[1] - 4 * h + 1, h); z = (c[i + 4 * h] - c[i]) / (4 * h); l = -.691 + 10 * np.log10(z + 1e-12); a = z[l > -70]; g = -.691 + 10 * np.log10(a.mean()) - 10; return -.691 + 10 * np.log10(z[(l > -70) & (l > g)].mean())
if '--raw' in sys.argv: print('raw loudness music %.1f fx %.1f' % (lufs(music), lufs(fx)))
# the music steps back when the effects speak
key = np.sqrt(uniform_filter1d((bp(fx.sum(0), 180, 6000) ** 2), int(.04 * SR))); kd = 20 * np.log10(key + 1e-6); need = np.clip((kd + 24) * .45, 0, 5.5); need = maximum_filter1d(need, int(.09 * SR)); need = uniform_filter1d(need, int(.11 * SR))
man = pts(tm, (1.7, 0), (1.8, 4), (2.15, 4), (2.4, 0), (23.1, 0), (23.2, 3), (24.4, 2), (24.8, 0), (39.9, 0), (40.2, 4.0), (40.85, 4.0), (41.05, .5), (41.5, 0)); need *= pts(tm, (29.1, 1), (29.2, .45), (31.6, .45), (31.8, 1)); music = music * db(-np.maximum(need, man))
ride = pts(tm, (0, -2.5), (3.4, -2), (3.55, 0), (7.1, 0), (7.3, -3), (9.9, -3), (10, 0), (12.2, 0), (12.3, -1.6), (16, -1.2), (18, -.6), (18.02, 0), (26.3, 0), (26.4, -2), (27, -2), (27.2, 0), (29.1, 2.5), (29.2, 3), (31.5, 3), (31.6, 0), (32.6, .4), (37, .3), (39.5, -1), (41, -2.5), (44, -3)); music = music * db(ride)
end = 1 - sm(42.6, 43.88, tm); music *= end; fx *= end
EQ = [shelf(110, -2.5, False), shelf(2800, 3.0, True), shelf(9000, 2.0, True)]
for a in (music, fx):
    for c in (0, 1): a[c] = eq(hp(a[c] - a[c].mean(), 26, 2), *EQ)
TARGET, CEIL = -14.0, db(-1.45)
def glue(m):                                                   # slow 2:1 compressor on the sum, applied to both stems
    l = 10 * np.log10(uniform_filter1d((kw(m) ** 2).sum(0), int(.35 * SR)) + 1e-9); return db(-uniform_filter1d(np.clip(l + 13.0, 0, 12) * .4, int(.2 * SR)))
def limiter(m):
    pk = np.zeros(N)
    for c in (0, 1): u = np.abs(resample_poly(m[c], 4, 1))[:4 * N].reshape(N, 4).max(1); pk = np.maximum(pk, u)
    g = np.minimum(1, CEIL / np.maximum(maximum_filter1d(pk, 3), 1e-9)); w = int(.004 * SR) | 1; g = minimum_filter1d(g, w)
    rel = np.exp(-1 / (.07 * SR)); gd = -20 * np.log10(g); hold = gd.copy(); B = 48                       # block release (1 ms) is smooth enough after the average
    m1 = gd.reshape(-1, B).max(1); r = rel ** B; q = 0.
    for i in range(len(m1)): q = max(m1[i], q * r); m1[i] = q
    hold = np.maximum(gd, np.repeat(m1, B)); hold = maximum_filter1d(hold, w); return db(-uniform_filter1d(hold, w))
mixd = music + fx; G = db(TARGET - lufs(mixd)) * np.ones(N)
for _ in range(3):
    m = mixd * G; g = glue(m); g = g * limiter(m * g); G = G * db(TARGET - lufs(mixd * G * g))
m = mixd * G; g = glue(m); G = G * g; G = G * limiter(mixd * G); music *= G; fx *= G
dith = np.random.default_rng(5).random((2, 2, N)); dith = (dith[0] - dith[1]) / 32768 * (tm > .01) * (tm < 43.88)
fx = np.round(np.clip(fx + dith, -1, 1) * 32767) / 32767; music = np.round(np.clip(music, -1, 1) * 32767) / 32767; mix = music + fx
def write(name, x):
    with wave.open(os.path.join(HERE, name), 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).round().astype('<i2').T.tobytes())
write('music.wav', music); write('fx.wav', fx); write('mix.wav', mix)
os.makedirs(os.path.join(HERE, 'analysis'), exist_ok=True); json.dump([[float(a), float(b), int(c), d, e] for a, b, c, d, e in NOTES], open(os.path.join(HERE, 'analysis', 'notes.json'), 'w'))
if '--stems' in sys.argv: np.savez(os.path.join(HERE, 'analysis', 'stems.npz'), G=G.astype(np.float32), wet=wet[:, :N].astype(np.float32), **{k: v[:, :N].astype(np.float32) for k, v in STEM.items()}, **{'FX_' + k: bus(k)[:, :N] for k in ('amb', 'fx', 'voice', 'fxroom', 'crowd', 'boom', 'beast', 'crack', 'sky', 'giant')}, dry=dry[:, :N].astype(np.float32))
print('mix %.2f LUFS, music %.2f, fx %.2f, sample peak %.2f dB, max gain cut %.1f dB, %.1f s' % (lufs(mix), lufs(music), lufs(fx), 20 * np.log10(np.abs(mix).max()), 20 * np.log10((G / G.max()).min()), time.time() - T0))
