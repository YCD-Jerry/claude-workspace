"""Foley, atmosphere and mix. Everything here is synthesised; the music stems come from score.py.

python sound.py          -> snd/film.wav (48 kHz stereo)
"""
import numpy as np, math, os, sys
from numba import njit
from scipy.signal import fftconvolve, butter, sosfilt
import soundfile as sf

SR = 48000
ROOT = os.environ.get("STUDIO", "/tmp/claude-0/s/148036023635/scratchpad") + "/snd"
CUTS = [("c01", 216), ("c02", 108), ("c03", 180), ("c04", 144), ("c05", 120), ("c06", 120), ("c07", 108), ("c08", 96), ("c09", 252), ("c10", 144), ("c11", 96), ("c12", 96), ("c13", 100), ("c13b", 48), ("c14a", 108), ("c14b", 192), ("c15", 240)]
S0 = {}; _t = 0
for c, n in CUTS: S0[c] = _t; _t += n
DUR = _t / 24
N = int((DUR + .5) * SR)
g = np.random.default_rng(12)


def at(c, f): return (S0[c] + f) / 24


# tools ------------------------------------------------------------------------------------
def T_(d): return np.arange(int(d * SR)) / SR


def noise(d, lo=20, hi=20000, tilt=0.0):
    n = int(d * SR); F = np.fft.rfftfreq(n, 1 / SR); X = np.exp(2j * np.pi * g.random(len(F))); k = np.exp(-np.clip(lo - F, 0, None) / (lo * .18 + 1)) * np.exp(-np.clip(F - hi, 0, None) / (hi * .18 + 1)) * (np.maximum(F, 20) / 1000.) ** tilt
    x = np.fft.irfft(X * k, n); return (x / (x.std() + 1e-9)).astype(np.float64)


def env(d, *pts):
    """piecewise smooth envelope: (time, gain)"""
    t = T_(d); return np.interp(t, [p[0] for p in pts], [p[1] for p in pts])


def lfo(d, rate, seed=0):
    """slow random wander 0..1"""
    r = np.random.default_rng(seed); n = max(4, int(d * rate) + 4); x = r.random(n); t = T_(d) * rate; i = t.astype(int); u = t - i; u = u * u * (3 - 2 * u); return x[np.minimum(i, n - 1)] * (1 - u) + x[np.minimum(i + 1, n - 1)] * u


@njit(cache=True, fastmath=True)
def _svf(x, fc, q, mode):
    y = np.empty_like(x); a = b = 0.0
    for i in range(len(x)):
        k = math.tan(math.pi * min(fc[i], 20000.) / 48000.); r = 1 / q[i]; h = (x[i] - (r + k) * a - b) / (1 + r * k + k * k); v = k * h + a; a = k * h + v; l = k * v + b; b = k * v + l
        y[i] = v * r if mode == 0 else (l if mode == 1 else h)
    return y


def bp(x, fc, q=2.0): return _svf(np.asarray(x, float), np.broadcast_to(np.asarray(fc, float), x.shape).copy(), np.broadcast_to(np.asarray(q, float), x.shape).copy(), 0)
def lp(x, fc, q=.7): return _svf(np.asarray(x, float), np.broadcast_to(np.asarray(fc, float), x.shape).copy(), np.broadcast_to(np.asarray(q, float), x.shape).copy(), 1)
def hp(x, fc, q=.7): return _svf(np.asarray(x, float), np.broadcast_to(np.asarray(fc, float), x.shape).copy(), np.broadcast_to(np.asarray(q, float), x.shape).copy(), 2)


@njit(cache=True, fastmath=True)
def _modal(x, f, d, a):
    y = np.zeros_like(x)
    for m in range(len(f)):
        r = math.exp(-1 / (d[m] * 48000.)); w = 2 * math.pi * f[m] / 48000.; c1 = 2 * r * math.cos(w); c2 = -r * r; y1 = y2 = 0.0; k = a[m] * math.sin(w)
        for i in range(len(x)):
            v = k * x[i] + c1 * y1 + c2 * y2; y2 = y1; y1 = v; y[i] += v
    return y


def modal(x, f, d, a): return _modal(np.asarray(x, float), np.asarray(f, float), np.asarray(d, float), np.asarray(a, float))


class Bus:
    def __init__(s): s.x = np.zeros((N, 2))

    def add(s, t, y, gain=1.0, pan=0.0, pan2=None):
        i = int(t * SR); y = np.asarray(y, float); j = max(0, -i); i = max(0, i); n = min(len(y) - j, N - i)
        if n <= 0: return
        p = np.full(n, pan) if pan2 is None else np.linspace(pan, pan2, len(y))[j:j + n]; a = (p + 1) * math.pi / 4; y = y[j:j + n] * gain; s.x[i:i + n, 0] += y * np.cos(a) * 1.3; s.x[i:i + n, 1] += y * np.sin(a) * 1.3


DRY, AIR, VAL = Bus(), Bus(), Bus()          # close sounds, sounds with forest air round them, big sounds that roll through the valley


# sources ------------------------------------------------------------------------------------
METAL = np.array([61, 97, 143, 208, 291, 377, 512, 689, 905, 1240, 1610.])


def groan(d, f0=52, f1=38, bright=1.0, seed=0, rough=.5):
    """a voice made of plate: slow stick-slip under load, through moving resonances"""
    t = T_(d); u = t / d; r = np.random.default_rng(seed); w = lfo(d, 5, seed) - .5; w2 = lfo(d, 17, seed + 1) - .5
    f = (f0 + (f1 - f0) * u) * (1 + .16 * w + .05 * w2 * rough * 2); ph = np.cumsum(f) / SR; saw = 2 * (ph % 1) - 1; saw2 = 2 * ((ph * 1.503 + .3) % 1) - 1; x = np.tanh((saw + .55 * saw2) * 1.5) * (1 + rough * .8 * (lfo(d, 34, seed + 2) - .5)) + .10 * r.normal(size=len(t)); y = 0
    for k, (a, b, q, m) in enumerate(((150, 105, 5, 1.0), (330, 240, 7, .8), (610, 760, 9, .42 * bright), (1250, 980, 11, .22 * bright), (2300, 2700, 12, .07 * bright))): y = y + bp(x, (a + (b - a) * u) * (1 + .22 * (lfo(d, 2.2, seed + 5 + k) - .5)), q) * m
    e = np.minimum(1, t / (.16 * d + .05)) * np.minimum(1, (d - t) / (.30 * d + .05)); return y * e ** 1.3 * (.6 + .5 * lfo(d, 3, seed + 9))


def creak(d, r0=9, r1=30, pitch=1.0, seed=0, decay=.05):
    """dry stick-slip of a joint that has not moved for a century"""
    r = np.random.default_rng(seed); n = int(d * SR); x = np.zeros(n); t = 0.0
    while t < d:
        u = t / d; x[int(t * SR)] += r.choice([-1, 1]) * r.uniform(.35, 1.0) * (.4 + .6 * math.sin(math.pi * min(1, u * 1.05)) ** .6); t += 1 / (r0 + (r1 - r0) * math.sin(u * math.pi * .62) ** 2) * r.uniform(.55, 1.6)
    f = METAL[3:] * pitch * r.uniform(.96, 1.05, len(METAL) - 3); y = modal(x, f, np.linspace(decay * 1.6, decay * .35, len(f)), np.linspace(1, .55, len(f))); return y / (np.abs(y).max() + 1e-9)


def clank(pitch=1.0, d=1.4, seed=0, soft=1.0):
    r = np.random.default_rng(seed); n = int(d * SR); x = np.zeros(n); k = int(.0022 * SR * soft); x[:k] = np.hanning(k) * r.uniform(.7, 1, k); f = METAL * pitch * r.uniform(.95, 1.06, len(METAL)); y = modal(x, f, np.linspace(.42, .05, len(f)) * d / 1.4, np.linspace(1, .35, len(f))); return y / (np.abs(y).max() + 1e-9)


def rumble(d, lo=22, hi=95, seed=0): return noise(d, lo, hi) * (.55 + .9 * lfo(d, 7, seed)) * .5


def boom(d=3.2, f0=78, f1=27, click=.5):
    t = T_(d); f = f1 + (f0 - f1) * np.exp(-t * 7); y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.0); n = noise(d, 40, 700, -.6) * np.exp(-t * 6.5) * .5; c = noise(d, 300, 5000) * np.exp(-t * 34) * click; return np.tanh((y * 1.3 + n + c) * 1.25)


def grains(d, rate, lo=900, hi=6500, size=(.0015, .010), e=None, seed=0):
    """falling earth and leaves"""
    r = np.random.default_rng(seed); n = int(d * SR); y = np.zeros(n + SR // 8); B = noise(2.0, lo, hi); t = 0.0
    while t < d:
        k = rate if e is None else rate * max(.02, float(np.interp(t, [p[0] for p in e], [p[1] for p in e]))); t += r.exponential(1 / k); i = int(t * SR)
        if i >= n: break
        m = int(r.uniform(*size) * SR * (1 + 2 * (r.random() < .08))) + 8; j = r.integers(0, len(B) - m); y[i:i + m] += B[j:j + m] * np.hanning(m) * r.lognormal(-1.1, .75)
    return y[:n]


def stones(d, rate, seed=0, e=None):
    r = np.random.default_rng(seed); y = np.zeros(int((d + 1) * SR)); t = 0.0
    while t < d:
        k = rate if e is None else rate * max(.02, float(np.interp(t, [p[0] for p in e], [p[1] for p in e]))); t += r.exponential(1 / k); i = int(t * SR); m = int(.22 * SR); q = T_(.22)
        if i + m >= len(y): break
        f = r.uniform(70, 190); y[i:i + m] += (np.sin(2 * np.pi * f * q * (1 - q * 1.2)) * np.exp(-q * r.uniform(18, 40)) + noise(.22, 200, 2200) * np.exp(-q * 60) * .35) * r.lognormal(-1.0, .7)
    return y


def chirp(kind=0, k=1.0, seed=0):
    """bluetail: thin whistles and a soft clicking call"""
    r = np.random.default_rng(seed); o = np.zeros(int(.9 * SR)); L = {0: ((0, .075, 5200, 6900), (.11, .10, 6400, 4800)), 1: ((0, .05, 4300, 5600), (.075, .05, 5600, 4500), (.15, .055, 4700, 6200), (.23, .12, 6300, 4400)), 2: ((0, .045, 3300, 2800), (.09, .045, 3300, 2800)), 3: ((0, .10, 4100, 6000), (.14, .07, 6100, 5200), (.24, .07, 5200, 6500), (.34, .16, 6700, 4600))}[kind]
    for a, d, f0, f1 in L:
        t = T_(d); u = t / d; f = (f0 + (f1 - f0) * u + 180 * np.sin(2 * np.pi * 34 * t)) * r.uniform(.98, 1.02); p = 2 * np.pi * np.cumsum(f) / SR; y = (np.sin(p) + .13 * np.sin(2 * p)) * np.sin(np.pi * u) ** 1.1; i = int(a * SR); o[i:i + len(y)] += y
    return o * k


def flutter(d, rate=13.5, e=((0, 1), (1, 1)), seed=0, lo=260, hi=3200):
    """small wings"""
    t = T_(d); r = np.random.default_rng(seed); ph = np.cumsum(rate * (1 + .12 * (lfo(d, 6, seed) - .5))) / SR; b = np.maximum(0, np.sin(2 * np.pi * ph)) ** 3 + .35 * np.maximum(0, np.sin(2 * np.pi * ph + 2.4)) ** 6; return noise(d, lo, hi, -.4) * b * np.interp(t / d, [p[0] for p in e], [p[1] for p in e]) * .5


def roar(d, seed=0, body=1.0):
    """burning engines: torn low noise, a hollow bell tone, crackle"""
    t = T_(d); a = noise(d, 28, 260, -.55) * (.7 + .6 * lfo(d, 24, seed)); b = noise(d, 260, 2400, -.5) * (.45 + .8 * lfo(d, 41, seed + 1)) * .42; c = bp(noise(d, 60, 900), 118 * (1 + .03 * (lfo(d, 9, seed + 2) - .5)), 9) * .55 + bp(noise(d, 60, 900), 191, 11) * .30; r = np.random.default_rng(seed + 3); k = np.zeros(len(t)); m = r.random(len(t)) < 90 / SR; k[m] = r.normal(size=m.sum()) * r.lognormal(0, .8, m.sum()); k = bp(k, 1500, .8) * 2.2; s = np.sin(2 * np.pi * np.cumsum(41 + 5 * (lfo(d, 5, seed + 4) - .5)) / SR) * .55
    return np.tanh((a * .8 + b + c + k * .5 + s) * .8 * body)


def whoosh(d, f0, fm, f1, peak=.5, q=1.1, seed=0):
    t = T_(d); u = t / d; f = np.where(u < peak, f0 + (fm - f0) * (u / peak) ** 1.6, f1 + (fm - f1) * (1 - (u - peak) / (1 - peak)) ** 1.8); e = np.where(u < peak, (u / peak) ** 2.2, (1 - (u - peak) / (1 - peak)) ** 1.7); return (bp(noise(d, 60, 9000, -.35), f, q) + .4 * noise(d, 40, 300, -.3)) * e


# the film ---------------------------------------------------------------------------------------
def forest():
    """air, leaves, far birds, drops"""
    lv = [(0, 0), (2.0, .7), (9, .72), (21, .85), (32, .7), (37, .5), (46, .32), (56.5, .55), (62, .5), (64.6, .35), (66, .0), (74, .0), (76.2, .0), (88.2, 0), (89.6, .85), (95.5, .8), (98.4, 0)]
    e = np.interp(np.arange(N) / SR, [p[0] for p in lv], [p[1] for p in lv]); D = N / SR
    for ch, sd in ((0, 1), (1, 31)):
        w = bp(noise(D, 60, 3000, -.4), 210 + 330 * lfo(D, .22, sd), .8) * (.35 + .9 * lfo(D, .3, sd + 1)); l = hp(noise(D, 1800, 9000, -.5), 1800) * (.12 + .9 * lfo(D, .42, sd + 2) ** 2.2) * .22; x = (w[:N] * .050 + l[:N] * .055) * e; DRY.x[:, ch] += x
    r = np.random.default_rng(5)
    for t in np.concatenate([r.uniform(2.5, 34, 22), r.uniform(57.5, 63, 3), r.uniform(90.2, 97, 6)]):                       # far away, never the same call twice
        k = r.integers(0, 4); y = chirp(k, 1, int(t * 100)); y = np.interp(np.arange(0, len(y), r.uniform(.62, .95)), np.arange(len(y)), y); n = r.integers(1, 4)
        for j in range(n): AIR.add(t + j * r.uniform(.30, .55), lp(y, 5200), r.uniform(.006, .020) * (1.25 if t < 21 else 1), r.uniform(-.95, .95))
    for t in (3.1, 5.7, 8.3, 9.9, 11.2, 12.6, 15.6, 19.4, 28.9):                                                                  # dew
        q = T_(.22); f = r.uniform(900, 1700); AIR.add(t, np.sin(2 * np.pi * f * q * (1 + q * 1.6)) * np.exp(-q * 38), r.uniform(.012, .026), r.uniform(-.7, .7))
    for t, d in ((90.5, 5), (59.8, 2.2)): AIR.add(t, grains(d, 60, 2500, 9000, (.002, .014), ((0, 0), (d * .4, 1), (d, 0)), int(t)), .05, -.2, .3)


def bird():
    c = "c03"; AIR.add(at(c, 46), flutter(.50, 14, ((0, .2), (.6, 1), (1, .5)), 1), .10, .95, .55); AIR.add(at(c, 65), flutter(.55, 14, ((0, .3), (.4, 1), (1, .8)), 2), .15, .1, -.25); AIR.add(at(c, 83), flutter(.42, 17, ((0, .5), (.5, 1), (1, .2)), 3), .19, -.30, -.36)
    tick = lambda k: clank(9.0, .10, 3 + k, .5) * .5 + grains(.10, 300, 1500, 7000, seed=k) * .4
    for f, k in ((92, .10), (94, .05), (128, .035), (130, .06), (142, .035), (144, .06)): AIR.add(at(c, f), tick(f), k, -.36)
    for f, q, k in ((40, 0, .035), (110, 0, .075), (120, 1, .085), (157, 3, .080)): AIR.add(at(c, f), chirp(q, 1, f), k, -.34 if f > 50 else .9)
    AIR.add(at("c04", 62), chirp(0, 1, 7), .055, -.5); AIR.add(at("c04", 100), chirp(2, 1, 8), .045, -.5); AIR.add(at("c06", 19), chirp(2, 1, 9), .06, .55); AIR.add(at("c06", 100), chirp(1, 1, 10), .085, .55)
    AIR.add(at("c10", 10), flutter(.9, 14, ((0, .5), (.4, 1), (1, .3)), 21), .17, -.9, .35); AIR.add(at("c10", 38), flutter(1.1, 14, ((0, .5), (1, 0)), 22), .08, .4, .7); AIR.add(at("c10", 33), chirp(3, 1, 12), .085, .1); AIR.add(at("c10", 62), chirp(0, 1, 13), .04, .7)
    AIR.add(at("c14a", 48), chirp(1, 1, 14), .085, -.35); AIR.add(at("c14a", 68), chirp(3, 1, 15), .085, -.35); AIR.add(at("c14a", 30), flutter(2.6, 14, ((0, .4), (.3, 1), (.8, .8), (1, 0)), 23), .055, -.8, .2)
    c = "c15"; AIR.add(at(c, 83), flutter(1.2, 13.5, ((0, .25), (.7, 1), (.92, 1), (1, 0)), 24), .14, .95, .2); AIR.add(at(c, 116), creak(.55, 14, 7, 2.4, 40, .02), .022, .2); AIR.add(at(c, 116), grains(.8, 90, 2200, 8000, (.002, .01), ((0, 1), (.8, 0)), 41), .06, .2)
    for f, q, k in ((134, 0, .075), (164, 3, .085), (199, 1, .055)): AIR.add(at(c, f), chirp(q, 1, f), k, .2)


def waking():
    """lamp and eyes"""
    c = "c05"; buzz = lambda d, s: (bp(noise(d, 80, 4000), 100, 14) + .5 * bp(noise(d, 80, 4000), 300, 20) + .10 * hp(noise(d, 2000, 9000), 3000)) * (.6 + .8 * lfo(d, 30, s))
    for f, d, k in ((32, .22, .5), (52, .44, .75), (76, 2.0, 1.0)): DRY.add(at(c, f), clank(3.4, .5, f, .6), .035 * k, .15); DRY.add(at(c, f), buzz(d, f) * env(d, (0, 0), (.02, 1), (d * .5, .5 if d < 1 else .8), (d, 0)), .050 * k, .12)
    t = T_(3.4); hum = (np.sin(2 * np.pi * 110 * t) + .5 * np.sin(2 * np.pi * 165.3 * t) + .25 * np.sin(2 * np.pi * 277 * t)) * env(3.4, (0, 0), (.9, 1), (2.4, .8), (3.4, 0)) * (.8 + .3 * np.sin(2 * np.pi * 1.1 * t)); AIR.add(at(c, 76), hum, .030, .1); AIR.add(at(c, 88), groan(1.7, 34, 40, .4, 3, .2), .045, .1)
    c = "c06"
    for f, d, r0, r1, p, k in ((13, .42, 26, 60, 3.2, .040), (29, .40, 24, 55, 3.6, .036), (44, .62, 20, 70, 2.6, .055)): AIR.add(at(c, f), creak(d, r0, r1, p, f, .018), k, .1)
    for f, k in ((18, .02), (34, .02), (54, .035), (64, .05), (68, .035)): AIR.add(at(c, f), clank(2.6, .35, f + 5, .8), k, .1)
    AIR.add(at(c, 77), creak(.22, 60, 90, 3.8, 9, .012), .02, .1); AIR.add(at(c, 82), groan(1.5, 62, 78, .8, 11, .3), .060, .05)


def tremor():
    d = 9.2; VAL.add(at("c07", -14), rumble(d, 20, 88, 1) * env(d, (0, 0), (.7, .9), (2.0, .75), (5, .65), (8.4, .9), (d, .4)), .155); VAL.add(at("c07", -2), groan(2.6, 40, 33, .5, 21, .6), .15, -.1); DRY.add(at("c07", 0), hp(rumble(4.2, 90, 420, 2), 90) * env(4.2, (0, 0), (.3, 1), (4.2, .2)), .07)
    r = np.random.default_rng(8)
    for i in range(150):                                                                                             # a hundred wings out of the treetops
        t = at("c07", 6) + abs(r.normal()) * .9 + r.uniform(0, .5); q = r.uniform(.7, 2.6); p = r.uniform(-.9, .6); k = r.lognormal(-.4, .5); DRY.add(t, flutter(q, r.uniform(8, 12), ((0, 1), (.4, .7), (1, 0)), i, 220, r.uniform(1400, 3600)), .020 * k, p, min(1, p + r.uniform(.2, .7)))
        if r.random() < .35: AIR.add(t, grains(.05, 700, 600, 3000, seed=i), .05 * k, p)
    AIR.add(at("c07", 4), grains(3.6, 420, 1800, 9000, (.002, .012), ((0, .2), (.4, 1), (3.6, .1)), 5), .10, -.2, .2)
    c = "c08"; AIR.add(at(c, 2), groan(2.0, 58, 47, .9, 31, .8), .17, -.2); AIR.add(at(c, 8), creak(1.5, 7, 34, .9, 32, .05), .060, -.15)
    n = 1.5; rip = noise(n, 250, 5200, -.4) * (lfo(n, 60, 3) ** 3 * 2.2) * env(n, (0, 0), (.4, .7), (1.1, 1), (n, 0)); AIR.add(at(c, 28), rip, .20, -.1); VAL.add(at(c, 54), boom(1.6, 64, 34, .3), .16, -.1)
    AIR.add(at(c, 26), grains(3.4, 700, 700, 5200, (.002, .012), ((0, .1), (1.2, 1), (3.4, .35)), 6) * (.2 + 1.1 * lfo(3.4, 2.2, 45) ** 2), .13, -.1, 0); AIR.add(at(c, 40), stones(2.4, 9, 7), .10, -.1)


def rising():
    c = "c09"; VAL.add(at(c, 0), rumble(10.5, 20, 80, 5) * env(10.5, (0, .8), (3, .9), (6.2, 1), (8.6, .6), (10.5, .1)), .135)
    for f, d, a, b, br, k, p in ((16, 2.4, 50, 63, 1.0, .24, -.2), (30, 1.8, 82, 66, .8, .10, .2), (70, 2.5, 46, 60, 1.1, .27, 0), (128, 1.2, 70, 52, .9, .15, -.1), (160, 3.4, 44, 76, 1.2, .30, 0), (176, 2.2, 88, 112, .8, .11, .2), (226, 1.5, 60, 36, .7, .17, 0)): AIR.add(at(c, f), groan(d, a, b, br, f, .7), k, p)
    for f, d, r0, r1, p, k in ((22, 1.5, 6, 26, .7, .085), (74, 1.6, 8, 30, .6, .095), (112, .9, 14, 34, 1.0, .06), (162, 2.1, 6, 38, .75, .10), (214, .8, 24, 8, .9, .06)): AIR.add(at(c, f), creak(d, r0, r1, p, f + 3, .07), k, g.uniform(-.3, .3))
    for f, p, k in ((58, .8, .05), (112, .62, .07), (140, .9, .05), (206, .7, .08), (228, .55, .10)): AIR.add(at(c, f), clank(p, 1.8, f, 2.4), k, g.uniform(-.2, .2))
    AIR.add(at(c, 24), grains(9.0, 620, 500, 4600, (.002, .013), ((0, .2), (1.0, .8), (3.2, 1), (5.4, 1), (7.0, .6), (9.0, .1)), 16) * (.18 + 1.15 * lfo(9.0, 1.5, 44)[:int(9.0 * SR)] ** 2), .17, -.15, .15); AIR.add(at(c, 154), grains(2.2, 900, 400, 4200, (.003, .016), ((0, 1), (2.2, .05)), 18), .16, .1); AIR.add(at(c, 30), stones(8.0, 13, 17, ((0, .4), (3.5, 1), (5.4, 1.3), (8, .1))), .15, 0)
    n = 1.7; AIR.add(at(c, 84), creak(n, 5, 60, 1.7, 50, .03), .10, -.5, -.7); AIR.add(at(c, 88), noise(n, 900, 8000, -.4) * env(n, (0, 0), (1.2, 1), (n, .4)) * (.4 + .8 * lfo(n, 20, 6)), .10, -.4, -.7); VAL.add(at(c, 126), boom(2.2, 90, 40, .8), .30, -.6); AIR.add(at(c, 126), noise(1.3, 700, 7000, -.4) * np.exp(-T_(1.3) * 4), .16, -.6)     # the tree
    VAL.add(at(c, 152), boom(4.0, 72, 24, .7), .58); AIR.add(at(c, 152), clank(.45, 2.6, 60, 3), .13); AIR.add(at(c, 153), stones(1.6, 26, 18, ((0, 1), (1.6, .1))), .16)                                                                                                                                 # the foot
    c = "c10"; AIR.add(at(c, 42), groan(2.1, 56, 74, .9, 71, .5), .16)
    for f, d, p in ((46, .42, .95), (60, .45, 1.05), (74, .5, 1.12)): AIR.add(at(c, f), creak(d, 18, 40, p, f, .06), .075, .1); AIR.add(at(c, f + 10), clank(1.1, .9, f, 2), .035, .1)
    AIR.add(at(c, 46), grains(2.0, 520, 900, 6000, (.002, .011), ((0, .2), (.6, 1), (2.0, .05)), 19), .16, .1); AIR.add(at(c, 104), creak(.34, 30, 70, 3.0, 77, .016), .028, .1); AIR.add(at(c, 112), clank(2.4, .4, 78, .8), .026, .1)


def fire():
    c = "c11"; AIR.add(at(c, 4), groan(1.3, 66, 58, .9, 81, .5), .12, -.3)
    for f, d in ((6, .36), (14, .36), (23, .34)): AIR.add(at(c, f), creak(d, 16, 44, .8, f + 80, .06), .085, -.25); AIR.add(at(c, f + 8), clank(.8, 1.3, f + 81, 2.2), .055, -.25)
    AIR.add(at(c, 36), clank(.55, 1.8, 90, 2.5), .10, -.2)
    for f, k in ((40, .6), (55, .9)): d = .5; AIR.add(at(c, f), np.tanh(roar(d, f) * 1.6) * env(d, (0, 0), (.015, 1), (.12, .5), (d, 0)), .34 * k, -.15); VAL.add(at(c, f), boom(.9, 95, 50, .6), .22 * k)
    AIR.add(at(c, 45), noise(.8, 1500, 7000, -.3) * env(.8, (0, .6), (.8, 0)), .035, -.15); w = 1.1; t = T_(w); AIR.add(at(c, 68) - w, np.sin(2 * np.pi * np.cumsum(120 * 2 ** (2.6 * (t / w) ** 2)) / SR) * (t / w) ** 3 * .5 + whoosh(w, 200, 3000, 200, .97, 1.4, 4) * .5, .10, -.1)
    # one long burn, from ignition to the last glint in the sky
    b0 = at(c, 68); j = at("c13", 42); e_ = at("c14b", 150); d = e_ - b0; q = lambda x: x - b0
    lv = [(0, 1.0), (.25, .8), (q(66.0) - .01, .72), (q(66.0), .30), (q(66.5), .55), (q(70.0) - .01, .20), (q(70.0), .55), (j - b0 - .10, .85), (j - b0, 1.25), (j - b0 + .5, 1.05), (j - b0 + 1.3, .40), (q(at("c13b", 0)), .34), (q(at("c13b", 2)), .80), (q(at("c13b", 14)), .45), (q(at("c13b", 47)), .12), (q(at("c14a", 0)), .55), (q(at("c14a", 14)), .42), (q(at("c14a", 92)), .36), (q(at("c14a", 104)), .60), (q(at("c14b", 0)), .20), (q(at("c14b", 60)), .10), (d, 0)]
    e = np.interp(T_(d), [p[0] for p in lv], [p[1] for p in lv]); fc = np.interp(T_(d), [0, q(66), q(66.01), q(70), q(70.01), j - b0 + .4, j - b0 + 1.4, q(at("c13b", 2)), q(at("c13b", 30)), q(at("c14a", 2)), q(at("c14a", 100)), q(at("c14b", 5)), d], [9000, 7000, 1100, 700, 5500, 8000, 900, 4200, 420, 3600, 3000, 520, 180])
    for ch, sd in ((0, 100), (1, 140)): x = lp(roar(d, sd), fc) * e; i = int(b0 * SR); m = min(len(x), N - i); VAL.x[i:i + m, ch] += x[:m] * .22
    VAL.add(b0, boom(3.6, 105, 26, 1.0), .62); AIR.add(b0, noise(1.6, 300, 6000, -.4) * np.exp(-T_(1.6) * 3.2), .24)
    # the ring of wind comes over us and is gone
    c = "c12"; AIR.add(at(c, 6), whoosh(3.6, 90, 1500, 160, .42, .8, 7), .38, -.1, .1); DRY.add(at(c, 14), whoosh(2.6, 200, 3800, 500, .45, .7, 8), .16, .9, -.9); DRY.add(at(c, 16), whoosh(2.6, 200, 3600, 500, .5, .7, 9), .16, -.9, .9); AIR.add(at(c, 14), grains(3.4, 900, 1600, 9000, (.002, .012), ((0, .1), (1.0, 1), (3.4, .1)), 26), .16, -.3, .3); VAL.add(at(c, 12), boom(3.0, 60, 22, .1), .50)
    # it gathers itself
    c = "c13"; AIR.add(at(c, 8), groan(1.5, 48, 36, 1.0, 91, .7), .20); AIR.add(at(c, 12), creak(1.0, 10, 40, .6, 92, .07), .085); AIR.add(at(c, 33), clank(.5, 1.0, 93, 3), .09); w = .62; t = T_(w); AIR.add(j - w, whoosh(w, 300, 5200, 400, .96, 1.2, 14), .20)
    VAL.add(j, boom(4.4, 125, 24, 1.0), .74); AIR.add(j, noise(2.4, 200, 7000, -.45) * np.exp(-T_(2.4) * 2.0) * (.6 + .6 * lfo(2.4, 30, 15)), .34); DRY.add(j + .10, whoosh(1.5, 1500, 5200, 240, .16, 1.0, 16), .30, 0); AIR.add(j + .3, stones(2.0, 15, 27, ((0, 1), (2, .1))), .14); AIR.add(j + .5, grains(3.8, 420, 1500, 9000, (.002, .014), ((0, .5), (.8, 1), (3.8, .1)), 28), .18, -.3, .3)
    c = "c13b"; DRY.add(at(c, -3), whoosh(1.5, 300, 3800, 160, .18, .9, 17), .26); VAL.add(at(c, 20), rumble(2.4, 24, 90, 18) * env(2.4, (0, .3), (.6, 1), (2.4, 0)), .16)
    # in the open air
    c = "c14a"; d = 13.5
    for ch, sd in ((0, 61), (1, 62)): w = (bp(noise(d, 80, 7000, -.4), 420 + 700 * lfo(d, .7, sd), .8) * (.5 + .7 * lfo(d, .9, sd + 4)) + .25 * noise(d, 2500, 9000, -.4) * lfo(d, 1.3, sd + 8)) * env(d, (0, 0), (.3, 1), (4.2, .85), (5.2, .55), (11, .34), (d, 0)); i = int(at(c, 0) * SR); m = min(len(w), N - i); DRY.x[i:i + m, ch] += w[:m] * .085
    DRY.add(at(c, 0), whoosh(1.0, 300, 2600, 240, .3, .9, 19), .22, -.8, .1); DRY.add(at(c, 88), whoosh(1.1, 240, 3400, 300, .6, .9, 20), .26, -.1, .9)


# rooms -------------------------------------------------------------------------------------------
def ir(rt_lo, rt_hi, pre, d, seed, early=(), dark=1.0):
    r = np.random.default_rng(seed); n = int(d * SR); t = np.arange(n) / SR; o = np.zeros((n, 2)); B = [(20, 250, rt_lo * 1.08), (250, 1000, rt_lo), (1000, 4000, (rt_lo + rt_hi) / 2 * dark), (4000, 14000, rt_hi * .7 * dark)]
    for c in (0, 1):
        for lo, hi, rt in B: s = butter(2, [lo / (SR / 2), min(hi, 23000) / (SR / 2)], "band", output="sos"); o[:, c] += sosfilt(s, r.normal(size=n)) * 10 ** (-3 * t / rt)
        o[:, c] *= 1 - np.exp(-t * 90); o[:, c] = np.roll(o[:, c], int(pre * SR)); o[:int(pre * SR), c] = 0
        for a, k in early: o[int((a + r.uniform(-.002, .002)) * SR), c] += k * r.choice([-1, 1]) * 6
    return o / np.sqrt((o ** 2).sum(0).mean())


def room(x, h): return np.stack([fftconvolve(x[:, c], h[:, c])[:N] for c in (0, 1)], 1)


def wav(k):
    a, r = sf.read(f"{ROOT}/{k}.wav"); o = np.zeros((N, 2)); n = min(N, len(a)); o[:n] = a[:n]; return o


@njit(cache=True)
def _limit(x, thr, look, rel):
    n = len(x); p = np.abs(x[:, 0]); p2 = np.abs(x[:, 1]); g_ = np.ones(n)
    for i in range(n): m = max(p[i], p2[i]); g_[i] = thr / m if m > thr else 1.0
    e = 1.0; o = np.empty(n)
    for i in range(n - 1, -1, -1): e = min(g_[i], e + (1 - e) * look); o[i] = e
    e = 1.0
    for i in range(n): e = min(o[i], e + (1 - e) * rel); o[i] = e
    return o


def main():
    for f in (forest, bird, waking, tremor, rising, fire): f()
    from concurrent.futures import ThreadPoolExecutor as TP
    hall = ir(2.7, 1.5, .022, 3.6, 3, ((.019, .30), (.031, .24), (.043, .2), (.061, .15))); wood = ir(1.15, .55, .010, 1.8, 4, ((.023, .4), (.037, .3), (.071, .22)), .8); val = ir(3.2, .7, .055, 4.4, 5, ((.21, .5), (.47, .34), (.83, .2)), .5)
    gain = dict(piano=2.05, harp=1.25, strings=1.10, trem=.95, choir=1.05, brass=1.05, wind=1.35, perc=1.10); send = dict(piano=.34, harp=.40, strings=.42, trem=.40, choir=.62, brass=.46, wind=.45, perc=.42)
    with TP(3) as ex: M = dict(zip(gain, ex.map(wav, gain)))
    dry = sum(M[k] * gain[k] for k in gain); wet = sum(M[k] * gain[k] * send[k] for k in gain)
    with TP(3) as ex: R = list(ex.map(lambda q: room(*q), ((wet, hall), (AIR.x, wood), (VAL.x, val))))
    mus = dry * .86 + R[0] * .92; fx = DRY.x + AIR.x + R[1] * .34 + VAL.x + R[2] * .30
    # the music steps back a little under the big blasts, then takes over in the sky
    tt = np.arange(N) / SR; duck = np.interp(tt, [0, 36.8, 37.2, 45, 64.7, 64.85, 65.8, 71.7, 71.76, 72.6, 76, 88, 90, 99], [1.6, 1.45, 1.15, 1.05, 1, .78, .92, .92, .78, .95, .98, .98, 1.5, 1.6]); fxl = np.interp(tt, [0, 36, 38, 64, 72.5, 74, 76.2, 80.5, 88.6, 90, 99], [1.6, 1.4, 1.0, 1.0, 1.0, .85, .85, .8, 1.2, 1.6, 1.6])
    x = mus * duck[:, None] * 2.1 + fx * fxl[:, None]; sos = butter(2, 24 / (SR / 2), "high", output="sos"); x = sosfilt(sos, x, axis=0); print("peak before limit", np.abs(x).max().round(2), "music rms", np.sqrt((mus ** 2).mean()).round(3), "fx rms", np.sqrt((fx ** 2).mean()).round(3))
    x = np.tanh(x * 1.05 / 1.35) * 1.35; x = x * _limit(x, .88, .004, .00012)[:, None]; x *= np.interp(tt, [0, .05, DUR - .5, DUR], [0, 1, 1, 0])[:, None]; sf.write(f"{ROOT}/film.wav", x[:int(DUR * SR)].astype(np.float32), SR, subtype="PCM_24")
    if "stems" in sys.argv: sf.write(f"{ROOT}/fx_only.wav", (fx * fxl[:, None]).astype(np.float32), SR); sf.write(f"{ROOT}/music_only.wav", (mus * duck[:, None] * 2.1).astype(np.float32), SR)
    print("wrote", f"{DUR:.2f}s", "peak", np.abs(x).max().round(3))


if __name__ == "__main__": main()
