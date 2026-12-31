#!/usr/bin/env python3
"""soundkit - music, effects and mix for a short film, in code. Needs numpy, scipy and the ffmpeg program.

    from soundkit import *
    tempo = tempo_map([1.5, 3.2, 5.4, 7.0], bpm=(95, 130))         # every cut of the film falls on a beat
    S = Score(12.0, tempo=tempo, key=Key('D', 'major'))            # 12.0 = exact length of the film in seconds
    S.play(flute, S.melody('1 .5, 3 .5, 5 1', at=0), gain=.8)      # scale steps, lengths in beats; or 'D5 .5, F#5 .5, A5 1'
    S.play(strings, S.chords('1 2, 4 2, 5 4', at=0), gain=.6)      # or 'D 2, G 2, A7/C# 4'
    S.rhythm(block, 'X.x.o.x.', 0, 8, step=.5, gain=.4)
    S.place('steps', footstep('wood'), t=2.31, gain=.4, pan=-.1)
    S.place('voice', sample('sounds/fox.mp3', 1.2, 2.0, credit='Fox by A. Person, CC0, https://...'), t=9.5)
    S.master('out')                                                # out/mix.wav, music.wav, fx.wav: -14 LUFS, true peak < -1 dB
    check('out/mix.wav', cues=[(3.2, 'door'), (9.5, 'lights back')], dur=12.0)

    ffmpeg -i film_silent.mp4 -i out/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest film.mp4

REAL RECORDINGS FIRST. The ear knows animals, voices, crowds, rain, sea, doors, engines and glass, and it hears at once
that a synthetic one is false. Find free recordings first (scripts/find_assets.py sound "door creak"; sources and licences:
references/open-assets.md), note author and address in credit=, and use sample(), best_hits() and loop(). Synthesis is for music, for things nobody has recorded, for soft room noise, and for layers under a recording.

LEVELS. You may be unable to hear the result, so everything here is made equally loud: at vel=.8 the loudest 0.4 s of a
sound is about -20 LUFS, whether it is a harp note, a step or your recording. gain is therefore the balance itself:
  1 the thing the picture is about now | .6-.8 tune | .35-.6 accompaniment, steps close by | .2-.35 small detail
  | .05-.15 wind and room tone under everything.   (.5 = 6 dB less.)  Chords and dense patterns add up: give them less.
master() prints for every stem how loud it is and whether it stands out from the rest. Read that table.

Times are seconds, notes are MIDI numbers (60 = C4) as tuples (t, length, midi or list of midi, vel, {options}),
pan is -1 left .. 1 right. Mono arrays are (n,), stereo (2, n), 48 kHz. seed('scene name') makes a scene repeatable
on its own: call it at the start of each scene, then editing one scene does not change the others."""
import os
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(_k, "1")
import re, subprocess, time, wave, zlib
from fractions import Fraction
import numpy as np
from scipy.signal import lfilter, butter, sosfilt, fftconvolve, resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d, maximum_filter1d, median_filter

SR = 48000; PI2 = 2 * np.pi; REF = -20.0
R = np.random.default_rng(1)
def seed(name):
    """Start a repeatable stream of random numbers for one scene or layer."""
    global R; R = np.random.default_rng([1, zlib.crc32(str(name).encode())])
def hz(m): return 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)
def db(x): """Decibels to factor."""; return 10 ** (np.asarray(x, float) / 20)
def smooth(a, b, x): """0 before a, 1 after b, an S-curve between."""; q = np.clip((x - a) / (b - a), 0, 1); return q * q * (3 - 2 * q)
def pts(t, *p): """Curve through points: pts(t, (0, 0), (.1, 1), (2, 0))."""; p = np.array(p, float); return np.interp(t, p[:, 0], p[:, 1])
def pick(table, name, what):
    if name not in table: raise ValueError(f"unknown {what} {name!r}; there are: {', '.join(map(str, table))}")
    return table[name]

# ------------------------------------------------------------------ filters and small tools
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, 23000)], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, min(f, 23000), 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def peak(f, q, g):
    """Equaliser band: g dB at f Hz, q = narrowness. For eq=[...]."""
    A = 10 ** (g / 40); w = PI2 * f / SR; a = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + a * A, -2 * c, 1 - a * A]); d = np.array([1 + a / A, -2 * c, 1 - a / A]); return np.r_[b / d[0], d / d[0]]
def shelf(f, g, high=True):
    """Equaliser shelf: g dB above f Hz (high=True) or below it."""
    A = 10 ** (g / 40); w = PI2 * f / SR; c = np.cos(w); s = 2 * np.sqrt(A) * np.sin(w) / 2 * np.sqrt(2); k = -1 if high else 1
    b = np.array([A * ((A + 1) - k * (A - 1) * c + s), k * 2 * A * ((A - 1) - k * (A + 1) * c), A * ((A + 1) - k * (A - 1) * c - s)])
    a = np.array([(A + 1) + k * (A - 1) * c + s, k * -2 * ((A - 1) + k * (A + 1) * c), (A + 1) + k * (A - 1) * c - s])
    return np.r_[b / a[0], a / a[0]]
def eq(x, *sections): return sosfilt(np.array(sections), x)
def tvfilt(x, fn, n=1024):
    """Filter whose shape moves in time. fn(freqs[1,F], times[T,1]) -> gain."""
    h = n // 4; L = len(x); p = np.r_[np.zeros(n), x, np.zeros(2 * n)]; w = np.sqrt(np.hanning(n + 1)[:-1])
    k = (len(p) - n) // h; F = np.lib.stride_tricks.sliding_window_view(p, n)[::h][:k] * w
    X = np.fft.rfft(F, axis=1); f = np.fft.rfftfreq(n, 1 / SR)[None]; t = ((np.arange(k) * h - n / 2) / SR)[:, None]
    Y = np.fft.irfft(X * fn(f, t), n, axis=1) * w * .5; out = np.zeros(len(p))
    for q in range(4):
        s = Y[q::4]; out[q * h:q * h + s.size] += s.reshape(-1)
    return out[n:n + L]
def _band(fc, oct_):
    """Bell-shaped band for tvfilt; fc a number or a function of time."""
    return lambda f, t: np.exp(-(np.log2((f + 1) / (fc(t) if callable(fc) else fc)) / oct_) ** 2)
def noise(n): return R.standard_normal(int(n))
def drift(n, rate, amt=1.0):
    """Slow smooth random wander, about `rate` changes a second, unit variance times amt."""
    m = max(4, int(n / SR * rate) + 4); return np.interp(np.arange(n), np.linspace(0, n, m), R.standard_normal(m)) * amt
def modes(f, a, alpha, n, ph=None):
    """Sum of decaying sinusoids (frequency, level, decay per second): the core of everything struck or plucked."""
    y = np.zeros(n); imp = np.zeros(n); imp[0] = 1
    for i in range(len(f)):
        if f[i] > 21000 or f[i] < 15: continue
        m = min(n, int(9.2 / alpha[i] * SR) + 64); r = np.exp(-alpha[i] / SR); w = PI2 * f[i] / SR; p = 0 if ph is None else ph[i]
        y[:m] += lfilter([a[i] * np.sin(p), a[i] * r * np.sin(w - p)], [1, -2 * r * np.cos(w), r * r], imp[:m])
    return y
def fade(x, a=.002, b=.02):
    """Fade the first a and the last b seconds."""
    n = x.shape[-1]; i = min(n, int(a * SR)); j = min(n, int(b * SR)); x = np.array(x, float)
    if i: x[..., :i] *= np.sin(np.linspace(0, np.pi / 2, i)) ** 2
    if j: x[..., -j:] *= np.cos(np.linspace(0, np.pi / 2, j)) ** 2
    return x
def _pan(p): a = (np.clip(p, -1, 1) + 1) * np.pi / 4; return np.cos(a), np.sin(a)
def _kw(x):
    return sosfilt(np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585],
                             [1, -2, 1, 1, -1.99004745483398, .99007225036621]]), x)
def _blocks(x):
    x = np.atleast_2d(x); x = np.concatenate([x, x]) / np.sqrt(2) if len(x) == 1 else x; h = int(.1 * SR)
    if x.shape[1] < 4 * h: x = np.pad(x, ((0, 0), (0, 4 * h - x.shape[1])))
    c = np.cumsum(np.pad((_kw(x) ** 2).sum(0), (1, 0))); i = np.arange(0, x.shape[1] - 4 * h + 1, h); return (c[i + 4 * h] - c[i]) / (4 * h)
def lufs(x):
    """Integrated loudness (ITU-R BS.1770, gated) of a mono or stereo array."""
    z = _blocks(x); l = -.691 + 10 * np.log10(z + 1e-12)
    if not (l > -70).any(): return -120.
    g = -.691 + 10 * np.log10(z[l > -70].mean()) - 10; return float(-.691 + 10 * np.log10(z[(l > -70) & (l > g)].mean()))
def loudest(x): """Loudness of the loudest 0.4 s."""; return float(-.691 + 10 * np.log10(_blocks(x).max() + 1e-12))
def level(x, target=REF):
    """Bring any sound to the common loudness (loudest 0.4 s = target LUFS). Peaks of very short ticks are rounded off below 1.2, so ticks stay a little quieter."""
    y = x * min(db(target - loudest(x)), 2.5 / max(np.abs(x).max(), 1e-9)); a = np.abs(y)
    return np.where(a > .6, np.sign(y) * (.6 + .6 * np.tanh((a - .6) / .6)), y) if a.max() > 1.0 else y
def _out(y, vel): return level(y) * (vel / .8) ** 1.3

# ================================================================== INSTRUMENTS, one note: f(midi, dur, vel) -> mono array
PLUCKS = { # a0, a1 losses (low, high tones); p plucking point; fc brightness; B stiffness; n partials; nail, knock noises; body (freq, width, gain)
 'guitar': dict(a0=1.15, a1=2.6, p=.17, fc=1500, B=.00006, n=30, nail=.07, knock=.42, body=((102, 40, 1.1), (205, 60, 1.1), (400, 130, .8), (800, 300, .6),
 (2100, 900, .4))),
 'steel':  dict(a0=.80, a1=1.7, p=.12, fc=2900, B=.0001, n=36, nail=.20, knock=.28, body=((105, 45, 1.0), (215, 70, 1.0), (430, 140, .8), (1100, 500, .6),
 (2900, 1400, .55))),
 'harp':   dict(a0=.62, a1=2.3, p=.34, fc=1700, B=.00004, n=26, nail=.03, knock=.16, body=((150, 80, .9), (300, 130, .9), (620, 260, .8), (1500, 800, .5))),
 'ukulele':dict(a0=3.0, a1=3.2, p=.20, fc=1700, B=.00005, n=22, nail=.08, knock=.40, body=((270, 80, 1.1), (430, 110, 1.1), (900, 300, .8), (2200, 900, .5))),
 'pizz':   dict(a0=5.2, a1=5.5, p=.23, fc=1300, B=.00008, n=22, nail=.05, knock=.40, body=((280, 70, 1.1), (460, 110, 1.1), (850, 280, .8), (2300, 900, .4))),
 'zither': dict(a0=.75, a1=1.25, p=.13, fc=2600, B=.00011, n=34, nail=.16, knock=.22, body=((190, 60, 1.0), (290, 80, .9), (430, 110, .8), (720, 200, .8),
 (1250, 420, .7), (2600, 1100, .55))),
 'lute':   dict(a0=2.6, a1=2.3, p=.085, fc=3100, B=.00016, n=30, nail=.34, knock=.30, body=((330, 90, .8), (520, 130, 1.1), (850, 230, 1.1), (1500, 520, .9),
 (2900, 1200, .75))),
 'lowlute':dict(a0=1.9, a1=3.6, p=.20, fc=1100, B=.0001, n=22, nail=.06, knock=.45, body=((105, 45, 1.3), (190, 70, 1.1), (330, 120, .8), (700, 300, .5))),
 'bass':   dict(a0=1.7, a1=6.0, p=.24, fc=520, B=.00008, n=18, nail=.02, knock=.4, body=((62, 40, 1.4), (105, 45, 1.2), (200, 90, .8), (420, 220, .5)))}
_LV = { # dB that bring every instrument to the common loudness (measured at vel=.8 in its middle register)
 'bass': -9.3, 'lowlute': -9.6, 'guitar': -10.1, 'steel': -10.8, 'harp': -10.6, 'ukulele': -7.2, 'pizz': -5.2, 'zither': -10.7, 'lute': -7.6, 'piano': -14.2,
 'epiano': -14.7,
 'celesta': -9.1, 'small': -10.8, 'musicbox': -6.9, 'glocken': -10.9, 'flute': -11.0, 'clarinet': -17.5, 'strings': -13.4, 'violin': -16.2, 'cello': -15.5,
 'fiddle': -16.3, 'pad': -25.9, 'reeds': -23.5,
 'drum': -4.8, 'taiko': -4.6, 'block': 1.9, 'rim': 5.3, 'shaker': -11.5, 'brush': -5.4, 'cymbal': -10.0, 'swell': -10.9, 'gong': -24.8}
_cache = {}
def pluck(m, dur=.6, vel=.8, kind='guitar', ring=.25, bend=None):
    """One plucked string: stiff partials, two polarisations that beat, body, nail and board noise.
    ring: seconds of ringing after the finger is off. bend: function of time -> semitones (slides, vibrato)."""
    P = pick(PLUCKS, kind, 'plucked string'); v = round(float(np.clip(vel, .05, 1)) * 8) / 8
    key = (round(float(m), 2), round(dur, 2), v, kind, ring, int(R.integers(2)))
    if bend is None and key in _cache: return _cache[key]
    f0 = float(hz(m)); n = np.arange(1, P['n'] + 1); f = n * f0 * np.sqrt(1 + P['B'] * n * n); n = n[f < 11000]; f = f[f < 11000]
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
    k = min(L, int(.12 * SR)); kf = np.array([P['body'][i][0] for i in (0, 1, 2)]) * R.uniform(.97, 1.03, 3)
    y[:k] += modes(kf, np.array([.5, .3, .2]) * P['knock'], np.array([38., 52, 70]), k)
    s = int(dur * SR); g = np.ones(L); g[s:] = np.exp(-np.arange(L - s) / SR * (4.6 / ring)); y = fade(y * g, 0, .02) * v ** 1.45 * db(_LV.get(kind, 0))
    if bend is None: _cache[key] = y
    return y
def _plucked(kind, doc):
    def f(m, dur=.6, vel=.8, ring=None, bend=None): return pluck(m, dur, vel, kind, RING.get(kind, .25) if ring is None else ring, bend)
    f.__name__ = kind; f.__doc__ = doc; return f
RING = {'harp': .9, 'zither': .4, 'pizz': .12, 'bass': .12}
guitar = _plucked('guitar', 'Nylon guitar.');            steel = _plucked('steel', 'Steel-string guitar.')
harp = _plucked('harp', 'Harp; rings on for .9 s.');     ukulele = _plucked('ukulele', 'Small, short, cheerful.')
pizz = _plucked('pizz', 'Plucked violins and violas: light, sneaking, comic.'); zither = _plucked('zither', 'Long bright zither.')
lute = _plucked('lute', 'Bright nail-plucked lute (pipa, banjo-like bite).');   lowlute = _plucked('lowlute', 'Soft low lute.')
bass = _plucked('bass', 'Plucked double bass; midi 28-50.')
def piano(m, dur=.8, vel=.6, felt=.6, ring=.3):
    """Soft upright piano. felt 0..1: 1 = very muted. Keep vel below .8: it is a quiet instrument, not a grand."""
    v = float(np.clip(vel, .05, 1)); f0 = float(hz(m)); B = .00035 * 2 ** ((m - 60) / 14); n = np.arange(1, 41); f = n * f0 * np.sqrt(1 + B * n * n); n = n[f < 9000]
    f = f[f < 9000]
    fc = (700 + 1500 * v) * (1.5 - felt) * (f0 / 262) ** .35; a = np.abs(np.sin(np.pi * n * .122)) / n ** .75 / (1 + (f / fc) ** 2) * R.uniform(.75, 1.2, len(f))
    a /= np.sqrt((a * a).sum())
    al = .55 * (f0 / 262) ** .75 + .9 * (f / 1000) ** 1.1; L = int((dur + ring + .15) * SR); y = np.zeros(L)
    # 3 strings: fast then slow decay
    for c, w, q in ((-.35, .5, 3.6), (.05, .45, 2.4), (.4, .3, .8)):
        y += modes(f * 2 ** (c * R.uniform(.7, 1.3) / 1200), a * w, al * q, L, R.uniform(-.25, .25, len(f)))
    k = int(.003 * SR * (1 + felt)); y[:k] *= np.linspace(0, 1, k) ** 1.5; k = int(.09 * SR); e = np.arange(k) / SR
    # key and hammer
    y[:k] += (lp(noise(k), 380) * np.exp(-e * 55) * .30 + bp(noise(k), 500, 2500) * np.exp(-e * 160) * .05 * (1.3 - felt)) * (.4 + v)
    s = int(dur * SR); g = np.ones(L); g[s:] = np.exp(-np.arange(L - s) / SR * 4.6 / ring); return fade(y * g, 0, .03) * (v / .8) ** 1.5 * db(_LV.get('piano', 0))
def epiano(m, dur=.8, vel=.7, trem=.15, ring=.2):
    """Electric piano: a tine and a tone bar in front of a pickup, which growls when hit harder. trem: slow volume wave."""
    v = float(np.clip(vel, .05, 1)); f = float(hz(m)); L = int((dur + ring + .15) * SR); t = np.arange(L) / SR; al = .9 * (f / 262) ** .5
    x = modes(np.array([f, f * 1.0007]), np.array([.7, .3]), np.array([al * 1.5, al * .7]), L); y = np.tanh((x * (.5 + 1.1 * v) + .32) * 1.25)
    y = hp(y - np.tanh(.4), 25, 1)
    y += modes(np.array([f * 6.27, f * 17.5]), np.array([.10, .03]) * v ** 1.5, np.array([16., 45]), L); y[:20] *= np.linspace(0, 1, 20)
    y *= 1 - trem * (.5 + .5 * np.sin(PI2 * 4.6 * t)); s = int(dur * SR); g = np.ones(L); g[s:] = np.exp(-np.arange(L - s) / SR * 4.6 / ring)
    return fade(lp(y, 5200, 1) * g, 0, .03) * (v / .8) ** 1.2 * db(_LV.get('epiano', 0))
def bell(m, dur=1, vel=.7, kind='celesta'):
    """kind: celesta | small (metal bell) | musicbox | glocken. Good between midi 72 and 100. Rings out by itself; dur is ignored."""
    f = float(hz(m)); v = max(vel, .05)
    q, a, al = pick({'celesta': ([1, 1.0009, 2.003, 3.98, 6.6, 10.1], [.7, .3, .10, .16 * v, .06 * v, .035 * v], np.array([3.4, 2.6, 5, 11, 26, 45]) * (f / 900) ** .35),
        'small': ([1, 1.0016, 2.72, 2.728, 5.18, 5.2, 8.3], [.6, .4, .28, .2, .13 * v, .1 * v, .07 * v], np.array([1.5, 1.2, 2.6, 2.2, 5.5, 5, 11]) * (f / 1100) ** .3),
        'musicbox': ([1, 1.0012, 2.01, 5.9, 6.27, 11.2], [.62, .3, .05, .16 * v, .12 * v, .05 * v], np.array([5.2, 4, 9, 14, 17, 40]) * (f / 1000) ** .3),
        'glocken': ([1, 1.0006, 2.76, 5.40, 8.93], [.75, .25, .20 * v + .05, .12 * v, .05 * v], np.array([2.4, 1.9, 5, 12, 25]) * (f / 1000) ** .3)}, kind, 'bell')
    q = np.array(q); y = modes(f * q, np.array(a), al, int(3.4 * SR), R.uniform(0, 1, len(q))); k = 200
    y[:k] += bp(noise(k), 3000, 9000) * np.linspace(1, 0, k) ** 2 * .06 * v; y[:12] *= np.linspace(0, 1, 12); return fade(y, 0, .3) * v ** 1.4 * db(_LV.get(kind, 0))
def celesta(m, dur=1, vel=.7): """Soft shining keyboard of bells."""; return bell(m, dur, vel, 'celesta')
def musicbox(m, dur=1, vel=.7): """Plucked steel comb: childhood, memory."""; return bell(m, dur, vel, 'musicbox')

# ================================================================== INSTRUMENTS, whole phrases: f(notes) -> array that starts at the first note
def _contour(notes, t0, L, glide, scoop=0.0, vib=(5.4, .25, .22), wob=.03):
    """notes -> pitch and level curves over a phrase, so that notes are joined as a player joins them."""
    t = t0 + np.arange(L) / SR; p = np.full(L, float(notes[0][2])); a = np.zeros(L); vd = np.zeros(L)
    for i, (s, d, m, v, o) in enumerate(notes):
        k = t >= s - .004; p[k] = m
        for q, gm in enumerate(o.get('g', ())): j = (t >= s + q * .055 - .004) & (t < s + (q + 1) * .055 - .004); p[j] = gm
        if scoop and d > .3: j = (t >= s) & (t < s + .09); p[j] -= scoop * (1 - (t[j] - s) / .09)
        last = i + 1 >= len(notes); nxt = s + d if last else notes[i + 1][0]; tied = not last and nxt - (s + d) < .03; e = s + d
        j = (t >= s - .01) & (t < (nxt - .004 if tied else e + .4 if last else min(e + .4, nxt - .004))); u = t[j] - s
        shape = np.clip((u + .008) / o.get('atk', .03), 0, 1) ** .8 if not o.get('leg') else .72 + .28 * np.clip(u / .05, 0, 1)
        shape = shape * (1 + o.get('swell', .12) * np.sin(np.pi * np.clip(u / d, 0, 1))) * (1 - o.get('fall', .1) * np.clip(u / d, 0, 1))
        if not tied: shape = shape * np.where(u > d - .03, np.exp(-np.clip(u - d + .03, 0, None) / o.get('rel', .05)), 1)
        elif not notes[i + 1][4].get('leg'): shape = shape * (1 - .55 * smooth(d - .035, d, u))
        a[j] = shape * v; vd[j] = o.get('vib', 1) * smooth(.12, .12 + vib[1], u) if d > .3 else .12
    for tau in (glide, glide): c = 1 - np.exp(-1 / (tau * SR)); p = lfilter([c], [1, c - 1], p, zi=[p[0] * (1 - c)])[0]
    c = 1 - np.exp(-1 / (.006 * SR)); a = lfilter([c], [1, c - 1], a); c = 1 - np.exp(-1 / (.05 * SR)); vd = lfilter([c], [1, c - 1], vd)
    vph = PI2 * np.cumsum(vib[0] * (1 + drift(L, 2, .05))) / SR; return p + drift(L, 5, wob), a, vd, np.sin(vph), vib[2]
def _span(notes, tail, opts):
    notes = [(n[0], n[1], n[2], n[3] if len(n) > 3 else .8, {**opts, **(n[4] if len(n) > 4 else {})}) for n in notes]
    if not notes: raise ValueError('a phrase needs at least one note (t, length, midi, vel)')
    return notes, notes[0][0], int((notes[-1][0] + notes[-1][1] + tail + 4 * notes[-1][4].get('rel', .05) - notes[0][0]) * SR)
def _saw(f, ph0=0.0):
    d = f / SR; q = (ph0 + np.cumsum(d)) % 1.0; y = 2 * q - 1; j = q < d; u = q[j] / d[j]; y[j] -= u + u - u * u - 1
    j = q > 1 - d; u = (q[j] - 1) / d[j]; y[j] -= u * u + u + u + 1; return y
def _bright(f, k, y): return y * (1 - smooth(13000, 17000, f * k))
FLUTES = {'concert': ([1, .58, .26, .11, .06, .03, .02, .01], 0., .8), 'bamboo': ([1, .62, .40, .16, .15, .07, .06, .035, .025, .015], .10, 1.),
          'recorder': ([1, .16, .28, .06, .08, .02, .02], 0., .5), 'low': ([1, .8, .35, .12, .05, .02], .02, 1.4)}
def flute(notes, kind='concert', breath=1.0, **o):
    """Flute phrase; kind: concert | bamboo (buzzing membrane) | recorder | low. Notes midi 60-96.
    Note options (here for all, or in a note's own dict): atk, rel seconds; leg=1 slur into this note; g=[midi] grace notes; swell, fall, vib 0..1."""
    H, bz, air = pick(FLUTES, kind, 'flute'); notes, t0, L = _span(notes, .3, o)
    p, a, vd, vs, dep = _contour(notes, t0, L, .008, .35 if kind == 'bamboo' else .12, (5.4, .22, .24), .03)
    f = hz(p + vd * vs * dep); ph = PI2 * np.cumsum(f) / SR; a = a * (1 + .16 * vd * vs + drift(L, 14, .035)); lev = np.clip(a, 0, 1.3); y = np.zeros(L)
    for k, h in enumerate(H, 1): y += _bright(f, k, h * lev ** (.75 + .30 * k) * np.sin(k * ph + .7 * k * k))
    buzz = bp(np.tanh(3.0 * y) - y, 3200, 7500) * bz * lev if bz else 0
    br = bp(noise(L), 1400, 9000) * .035 + bp(noise(L), 500, 1800) * .02; tn = lp(noise(L), 110, 1) * .30 * np.sin(ph) + lp(noise(L), 160, 1) * .14 * np.sin(2 * ph)
    da = np.clip(np.gradient(a) * SR / 22, 0, 1.2); chiff = bp(noise(L), 900, 5200) * da * .09
    return fade(y * .5 + buzz + ((br + tn) * lev ** .6 + chiff) * breath * air, .001, .02) * db(_LV.get('flute', 0))
def clarinet(notes, bright=1.0, **o):
    """Clarinet phrase, midi 50-84: round, a little comic low down, singing high up. Options as in flute()."""
    notes, t0, L = _span(notes, .3, o); p, a, vd, vs, dep = _contour(notes, t0, L, .007, .06, (5.0, .4, .10), .025); f = hz(p + vd * vs * dep)
    y = _saw(f, .1) - .93 * _saw(f, .6); lev = np.clip(a * (1 + drift(L, 10, .03)), 0, 1.3); lo = lp(y, 900, 1); y = lo + (lp(y, 3600 * bright, 2) - lo) * lev * .75
    y = eq(y, peak(1500, 1, 3), peak(3300, 1.5, 2)) * lev + bp(noise(L), 1500, 7000) * .012 * lev ** .6; return fade(y, .002, .02) * db(_LV.get('clarinet', 0))
def strings(notes, voices=6, width=.7, centre=0.0, bright=1.0, trem=0.0, det=.07, glide=.0085, **o):
    """String section phrase, stereo. voices = players; trem 0..1 = trembling bows (fear, expectation);
    atk=.03 for lively tunes, .3-1 for soft chords; rel. In chords use voices=3 (Score.play does)."""
    notes, t0, L = _span(notes, .6, o); out = np.zeros((2, L))
    for v in range(voices):
        jit = [(max(t0, s + (R.normal(0, .009) if v else 0)), d, m, w, q) for s, d, m, w, q in notes]
        p, a, vd, vs, dep = _contour(jit, t0, L, glide * R.uniform(.8, 1.3), 0, (5.3 * R.uniform(.92, 1.08), .3, .16 * R.uniform(.7, 1.2)), .04)
        f = hz(p + R.normal(0, det) + vd * vs * dep); y = _saw(f, R.random())
        if trem: y = y * (1 - trem * (.5 + .5 * np.sin(PI2 * np.cumsum(11.5 + drift(L, 6, .8)) / SR + R.random() * 6)))
        y = y * a * (1 + drift(L, 9, .06)) + bp(noise(L), 1800, 6000) * a * .018; lo = lp(y, 2300 * bright, 1); y = lo + (y - lo) * np.clip(a, 0, 1) * .55
        c, s = _pan(centre + width * ((v + .5) / voices * 2 - 1) * (.75 + .25 * R.random())); out[0] += y * c; out[1] += y * s
    return fade(np.stack([eq(c, peak(350, .8, -1), peak(2600, 1.2, -1), shelf(6500, -2)) for c in out]), .003, .05) / np.sqrt(voices) * db(_LV.get('strings', 0))
BOWS = {'violin': (peak(290, 1.5, 3), peak(480, 1.5, 3), peak(1100, 1.2, 1), peak(2700, 1, 4), shelf(6000, -4)), 'cello': (peak(110, 1.3, 3), peak(220, 1.3, 3),
    peak(620, 1, 2), peak(1900, 1, 1), shelf(3500, -7)),
        'fiddle': (peak(420, 1.2, 3), peak(1100, 1.2, 4), shelf(6000, -3))}
def bowed(notes, kind='violin', **o):
    """One bowed player; kind: violin (midi 55-90) | cello (36-70) | fiddle (nasal, like an erhu or a folk fiddle). Better a little behind other instruments."""
    E = pick(BOWS, kind, 'bow'); notes, t0, L = _span(notes, .4, o)
    p, a, vd, vs, dep = _contour(notes, t0, L, .011, .3 if kind != 'fiddle' else .5, (5.8, .3, .26 if kind != 'fiddle' else .34), .04)
    f = hz(p + vd * vs * dep); y = _saw(f) + bp(noise(L), 1500, 7000) * .05; y = y * a * (1 + .1 * vd * vs + drift(L, 11, .05)); lo = lp(y, 2600, 1)
    y = lo + (y - lo) * np.clip(a, 0, 1) * .8
    return fade(eq(y, *E), .003, .03) * db(_LV.get(kind, 0))
def _unphrase(f): f.phrase = True; return f
for _f in (flute, clarinet, strings, bowed): _unphrase(_f)

# ================================================================== INSTRUMENTS, whole chords: f([midi, ...], dur, vel) -> stereo array
def pad(ms, dur=2, vel=.6, atk=.5, rel=.6, bright=.5):
    """Warm still chord, wide, no beginning to notice. bright .2 dark .. 1 open."""
    ms = np.atleast_1d(ms); L = int((dur + rel * 2) * SR); t = np.arange(L) / SR; out = np.zeros((2, L))
    for m in ms:
        for q in range(4):
            f = hz(m + R.normal(0, .055) + drift(L, .6, .03)); y = _saw(f, R.random()) * .6 + np.sin(PI2 * np.cumsum(f) / SR) * .7; c, s = _pan(R.uniform(-.9, .9))
            out += np.stack([y * c, y * s])
    e = smooth(0, atk, t) * (1 - smooth(dur, dur + rel * 2, t)); fc = 500 + 2600 * bright; lfo = 1 + .25 * np.sin(PI2 * .17 * t + R.random() * 6)
    out = np.stack([lp(c, fc, 2) * lfo + lp(c, fc * .45, 2) * (1.6 - lfo) for c in out])
    return fade(out * e, .005, .05) / np.sqrt(len(ms)) * (vel / .8) ** 1.2 * db(_LV.get('pad', 0))
def reeds(ms, dur=.5, vel=.6, atk=.04, rel=.09):
    """Beating free reeds: accordion, harmonium, mouth organ. Short for off-beats, long for warm chords."""
    ms = np.atleast_1d(ms); L = int((dur + rel * 5) * SR); t = np.arange(L) / SR; out = np.zeros((2, L))
    e = np.clip(t / atk, 0, 1) ** 1.2 * np.where(t > dur, np.exp(-(t - dur) / rel), 1) * (1 + .1 * np.sin(np.pi * np.clip(t / dur, 0, 1)))
    for i, m in enumerate(ms):
        for q in (0, 1):
            f = hz(m + R.normal(0, .025)) * (1 + drift(L, 4, .0006)); u = R.random(); y = _saw(f, u) - .85 * _saw(f, u + .36)
            c, s = _pan((i / max(1, len(ms) - 1) - .5) * .9 + (q - .5) * .5); out += np.stack([y * c, y * s])
    return fade(np.stack([eq(c, peak(1300, .9, 2), shelf(4500, -4)) for c in out]) * e, .002, .02) / np.sqrt(len(ms)) * (vel / .8) ** 1.2 * db(_LV.get('reeds', 0))
pad.chord = reeds.chord = True

# ================================================================== DRUMS AND METAL: f(vel, ...) -> array
def drum(vel=.7, f=92., size=1.0, stick=1.0):
    """Skin drum: f = pitch Hz, size = length of ringing, stick 0..1 = click of the stick. f=110, size=.6 a small hand drum."""
    n = int(1.1 * size * SR); t = np.arange(n) / SR; f = f * R.uniform(.985, 1.015); ph = PI2 * np.cumsum(f * (1 + (.22 + .22 * vel) * np.exp(-t * 34))) / SR
    y = np.zeros(n)
    for q, a, al in ((1, 1, 5.2), (1.593, .55, 8.5), (2.135, .34, 12), (2.296, .25, 13), (2.653, .2, 16), (2.917, .16, 18), (3.5, .12, 24), (4.23, .08, 32)):
        y += a * (.55 + .45 * vel if q > 1 else 1) * np.exp(-al * t / size) * np.sin(q * ph + (0 if q == 1 else R.uniform(0, 1.2)))
    nz = noise(n); y += lp(nz, 900) * np.exp(-t * 60) * .9 * vel + bp(nz, 1100, 4200) * np.exp(-t * 150) * .75 * vel * stick
    return fade(np.tanh(y * .9), .0004, .1) * vel ** 1.5 * db(_LV.get('drum', 0))
def taiko(vel=.9, f=58., size=1.4):
    """Big drum, felt in the chest: arrivals, danger, heartbeats (vel .5)."""; return drum(vel, f, size, .7) * db(_LV.get('taiko', 0) - _LV.get('drum', 0))
def block(vel=.6, f=980):
    """Wood block; f 700-1200. Two pitches in turn make a clip-clop."""
    n = int(.2 * SR); y = modes(np.array([1, 1.51, 2.42, 3.9]) * f * R.uniform(.992, 1.008), np.array([.8, .45, .25, .1 * vel]), np.array([46, 62, 95, 160.]), n)
    k = int(.004 * SR)
    y[:k] += bp(noise(k), 1500, 8000) * np.linspace(1, 0, k) * .35; return fade(y, .0003, .05) * vel ** 1.4 * db(_LV.get('block', 0))
def rim(vel=.5):
    """Stick on the edge of a drum: small and dry."""
    n = int(.12 * SR)
    y = modes(np.array([430, 780, 1330, 2100.]) * R.uniform(.98, 1.02), np.array([.5, .6, .4, .2]), np.array([75, 85, 110, 150.]), n) + bp(noise(n), 1500,
        6000) * np.exp(-np.arange(n) / SR * 420) * .3
    return fade(y, .0003, .04) * vel ** 1.4 * db(_LV.get('rim', 0))
def shaker(vel=.6, d=.09):
    """Seeds in a shell; vel .6 / .3 in turn on eighth or sixteenth notes."""
    n = int(d * 1.6 * SR); t = np.arange(n) / SR; g = np.zeros(n); k = (np.clip(R.beta(3, 4, 60), 0, .99) * d * SR).astype(int); g[k] = R.uniform(.3, 1, 60)
    y = noise(n) * lfilter([1], [1, -np.exp(-1 / (.0022 * SR))], g)
    return fade(bp(y, 3800, 12500) + .25 * bp(y, 1500, 3800), .004, .02) * vel ** 1.3 * db(_LV.get('shaker', 0))
def brush(vel=.6, d=.16):
    """Wire brush on a snare drum."""
    n = int((d + .1) * SR); t = np.arange(n) / SR
    y = bp(noise(n), 900, 9000) * (np.clip(t / .006, 0, 1) * np.exp(-t * 22) + .25 * np.sin(np.pi * np.clip(t / d, 0, 1))) + modes(np.array([190., 330]),
        np.array([.35, .2]), np.array([28., 40]), n) * vel
    return fade(y, .001, .05) * vel ** 1.4 * db(_LV.get('brush', 0))
def cymbal(vel=.7, damp=0.0):
    """Clash or ride: a dense cloud of partials and noise. damp=1: gripped at once (chick)."""
    d = 2.0 if not damp else .4; n = int(d * SR); t = np.arange(n) / SR; m = 130; f = 340 * (13500 / 340) ** (np.sort(R.random(m)) ** .8)
    a = R.uniform(.3, 1, m) * np.exp(-((np.log2(f / 3200)) / 1.9) ** 2)
    y = modes(f, a, 1.9 + 1.5 * (f / 4000) + damp * 14, n, R.uniform(0, 6.28, m)) * .13; nz = noise(n)
    y += bp(nz, 2600, 12000) * (np.exp(-t * (7 + damp * 20)) * .24 + np.exp(-t * 60) * .3) + bp(nz, 500, 1600) * np.exp(-t * 40) * .3
    return fade(y, .0008, .1) * vel ** 1.4 * db(_LV.get('cymbal', 0))
def swell(d=1.0, vel=.7, end=.02):
    """Cymbal roll that grows for d seconds and is choked: place it so that it ends on the cut, t = cut - d. Stereo."""
    n = int(d * SR); t = np.arange(n) / SR; u = t / d; lo = bp(noise(n), 700, 3000); hi = bp(noise(n), 3000, 11000)
    w = np.stack([lo * u ** 1.6 * .5 + np.roll(hi, 37 * c) * u ** 2.8 * .55 for c in (0, 1)]) * (1 + .15 * np.sin(PI2 * 17 * t))
    return fade(w, .02, end) * vel * db(_LV.get('swell', 0))
def gong(vel=.7, d=6.0, bright=1.0, f0=73.4):
    """Big gong: 260 partials; the high ones bloom late, as energy climbs from the low ones. bright .25 = dark threat."""
    n = int(d * SR); t = np.arange(n) / SR; m = 260
    f = np.r_[f0 * np.array([1, 1.003, 1.49, 2.0, 2.006, 2.51, 3.02, 3.98, 4.6]), 260 * (7500 / 260) ** (np.sort(R.random(m)))]
    a = R.uniform(.35, 1, len(f)); a[:9] = [2.6, 1.4, .9, 1.5, .9, .8, .8, .6, .5]; a[9:] *= .20 * (f[9:] / 400) ** -.35; y = np.zeros(n)
    ph = R.uniform(0, 6.28, len(f)); e = [0, 160, 350, 700, 1300, 2400, 4200, 8000]
    for i in range(7):
        j = (f >= e[i]) & (f < e[i + 1]); tau = [.004, .02, .05, .10, .17, .25, .32][i]; g = [1, 1, .9, .9, .85, .7, .5][i] * (bright if i > 2 else 1)
        y += modes(f[j], a[j], .45 + 1.5 * (f[j] / 2000) ** .9, n, ph[j]) * (1 - np.exp(-t / tau)) * g
    y += lp(noise(n), 500) * np.exp(-t * 28) * .9; return fade(y, .001, min(1.5, d * .4)) * vel ** 1.3 * db(_LV.get('gong', 0))

# ================================================================== EFFECTS (all at the common loudness at vel=.8)
SURFACES = ('snow', 'gravel', 'leaves', 'grass', 'stone', 'wood', 'carpet', 'metal')
def footstep(surface='wood', vel=.8, foot='shoe', size=1.0, side=0):
    """One step. surface: snow gravel leaves grass stone wood carpet metal. foot: hard (hoof, claw, robot) | shoe | soft (paw, bare).
    size 1 = child, 2 = heavy (lower, longer). side 0/1 for the left/right foot: change it at every step."""
    if surface not in SURFACES: pick(dict.fromkeys(SURFACES), surface, 'surface')
    if foot not in ('hard', 'shoe', 'soft'): pick(dict.fromkeys(('hard', 'shoe', 'soft')), foot, 'foot')
    k = (1.05 if side else .95) * R.uniform(.97, 1.03) / size ** .6; n = int(.22 * size ** .4 * SR); t = np.arange(n) / SR
    if surface in ('snow', 'gravel', 'leaves', 'grass'):                                     # many grains that break
        num, lo, hi, dec, thud, spread, glen = {'snow': (26, 700, 4200, 26, 1.4, .02, .005), 'gravel': (20, 900, 7500, 24, .9, .03, .0025),
            'leaves': (34, 1500, 9000, 17, .5, .045, .004), 'grass': (30, 900, 5000, 28, .8, .025, .008)}[surface]
        g = np.zeros(n)
        for _ in range(num):
            i = int(abs(R.normal(.022, spread)) * size ** .4 * SR); m = min(int(R.uniform(.2, 1) * glen * SR), n - i)
            if m > 0: g[i:i + m] += R.uniform(.3, 1) * np.linspace(1, 0, m)
        y = bp(noise(n), lo * k, hi * k) * g * np.exp(-t * dec) * .6 + lp(noise(n), 420 * k) * np.exp(-t * 70) * thud
        y += np.sin(PI2 * 125 * k * t) * np.exp(-t * 60) * .5 * thud / 1.4
    else:
        def tap(v):
            q = {'stone': 580, 'wood': 330, 'carpet': 160, 'metal': 460}[surface] * k; w = {'stone': 1, 'wood': .8, 'carpet': 1.3, 'metal': .16}[surface]
            body = modes(q * np.array([1, 1.62, 2.7, 4.3]), np.array([.7, .5, .3, .12]) * (.35 if surface == 'carpet' else 1), np.array([85, 105, 150, 220.]) * w, n)
            low, dec = (95, 38) if surface == 'wood' else (170, 70)
            edge = bp(noise(n), 1200, 5200) * np.exp(-t * 300) * (.5 if surface != 'carpet' else .08)
            return (body + edge + np.sin(PI2 * low * k * t) * np.exp(-t * dec) * .5) * v
        y = tap(1.)
        if foot == 'shoe':                                                                   # heel, sole, toe
            i = int(R.uniform(.045, .06) * SR); y[i:] += (lp(tap(1.), 2600, 1) * .4)[:n - i]; y += bp(noise(n), 1500, 6000) * np.exp(-((t - .035) / .02) ** 2) * .035
    if foot == 'soft': y = lp(y, 1300, 1) + lp(noise(n), 300) * np.exp(-t * 60) * .8
    elif foot == 'shoe': y = lp(y, 4500, 1)
    return _out(fade(y, .0006, .04), vel) * R.uniform(.88, 1.08)
def thump(f=90, d=.5, vel=.8, drop=.7):
    """Low body blow: something heavy lands, power dies, a door shuts far away. f = end pitch in Hz, drop = how far it falls."""
    n = int(d * SR); t = np.arange(n) / SR; ph = PI2 * np.cumsum(f * (1 + drop * np.exp(-t * 26))) / SR; e = np.exp(-t * 4.2 / d)
    y = np.sin(ph) * e + .42 * np.sin(2.02 * ph) * e ** 2 + .22 * np.sin(3.1 * ph) * e ** 3 + lp(noise(n), 420) * np.exp(-t * 20) * 1.5
    return _out(fade(np.tanh(y * 1.3), .003, .15), vel)
def puff(d=.4, vel=.8, f=1500):
    """Short breath of air that sinks: a candle or lamp goes out, dust, a cushion."""
    n = int(d * SR); t = np.arange(n) / SR
    y = tvfilt(noise(n), _band(lambda x: f * np.exp(-np.clip(x, 0, 9) * 5) + 250, .9)) * np.exp(-t * 4.4 / d) * np.clip(t / .006, 0, 1)
    return _out(fade(y, .001, .05), vel)
def click(vel=.8, f=2100):
    """Switch or latch: two tiny contacts 25 ms apart."""
    n = int(.09 * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for s, a in ((0, 1), (.025, .55)):
        i = int(s * SR)
        y[i:] += (modes(f * np.array([1, 1.7, 2.9]) * R.uniform(.95, 1.05), np.array([.6, .5, .3]) * a, np.array([260., 330, 420]), n)
            + bp(noise(n), 1500, 9000) * np.exp(-t * 700) * .5 * a)[:n - i]
    return _out(fade(y, .0003, .02), vel)
def whoosh(d=.5, lo=350, hi=2400, top=.5, vel=.8, pan=(-.6, .6)):
    """Something passes: air whose pitch rises to `top` (0..1 of its length) and falls. pan = from, to. Place at cut - d * top. Stereo."""
    n = int(d * SR); u = np.arange(n) / n; e = np.where(u < top, np.clip(u / top, 0, 1) ** 2.2, np.clip((1 - u) / (1 - top), 0, 1) ** 1.6)
    y = tvfilt(noise(n), _band(lambda x: pts(x / d, (0, lo), (top, hi), (1, lo * 1.3)), .75)) * e; y += tvfilt(noise(n), _band(lo * .7, .8)) * e * .5
    a, b = _pan(np.interp(u, [0, 1], pan)); return _out(fade(np.stack([y * a, y * b]), .01, .03), vel)
def scrape(d=.6, vel=.8, f=1700):
    """Skid or drag: rough noise that sinks and stops."""
    n = int(d * SR); u = np.arange(n) / n; y = noise(n) * (1 + .5 * np.sign(drift(n, 160)) * drift(n, 90, .8))
    y = tvfilt(y, _band(lambda q: f * (1.5 - np.clip(q / d, 0, 1)), 1.)) * pts(u, (0, 0), (.04, 1), (.35, .8), (.65, .5), (1, 0))
    return _out(fade(y, .002, .03), vel)
def jingle(vel=.8, f=2710):
    """Small harness bell, key ring, coin. One shake; call twice 85 ms apart for a rattle."""
    n = int(.42 * SR)
    return _out(fade(modes(f * np.array([1, 1.0044, 1.524, 2.022, 2.554, 3.358]) * R.uniform(.985, 1.015), np.array([.3, .2, .4, .3, .22, .12]) * R.uniform(.2, 1.4,
        6), np.array([20, 18, 24, 28, 34, 44.]), n, R.uniform(0, 3, 6)), .001, .05), vel)
def clink(vel=.8, f=2300.):
    """Glass or porcelain touches."""
    n = int(.5 * SR)
    return _out(fade(modes(f * R.uniform(.85, 1.3) * np.array([1, 1.007, 1.58, 2.35, 3.2]), np.array([.6, .3, .35, .2, .1]), np.array([14, 11, 20, 30, 48.]), n,
        R.uniform(0, 3, 5)), .0006, .05), vel)
def knock(vel=.8, f=235):
    """Wood on wood: a knock, a knife on a board, a box set down."""
    n = int(.14 * SR); t = np.arange(n) / SR
    return _out(fade(modes(f * np.array([1, 1.74, 2.94, 5.02]) * R.uniform(.96, 1.04), np.array([.8, .6, .4, .3]), np.array([60, 75, 95, 140.]), n)
        + bp(noise(n), 1800, 7000) * np.exp(-t * 260) * .5, .0004, .03), vel)
def pop(vel=.8):
    """Firecracker, cork, spark: a pressure spike and a very short burst."""
    n = int(.09 * SR); t = np.arange(n) / SR; y = lp(noise(n) * np.exp(-t * R.uniform(90, 240)) * .55, R.uniform(5000, 15000), 1)
    k = int(R.uniform(.0005, .0013) * SR); s = np.arange(n) / k
    y += 1.3 * (1 - s) * np.exp(-s * 1.1) * (s < 9) + np.sin(PI2 * R.uniform(110, 210) * t) * np.exp(-t * 55) * .22; return _out(fade(y, .0001, .03), vel)
def crackle(d=3.0, vel=.8, rate=80, fire=1.0):
    """Fire, fuse or old record: pops over hiss and a low flutter (fire=0: pops only). rate = pops a second. Stereo, soft ends."""
    n = int(d * SR); out = []; fl = np.abs(np.sin(PI2 * np.cumsum(9 + drift(n, 8, 2.5)) / SR / 2)) ** 1.6 * (1 + drift(n, 14, .35))
    low = lp(noise(n), 520) * fl * .8 * fire
    for c in (0, 1):
        k = R.integers(0, n, int(rate * d)); pp = np.zeros(n); pp[k] = np.clip(R.exponential(1, len(k)), 0, 2.2) * R.choice([-1, 1], len(k))
        out.append(bp(noise(n), 2600, 9500, 1) * (.75 + .25 * drift(n, 22)) * .12 * fire + bp(pp, 1100, 8000) * 6 + low)
    return _out(fade(np.stack(out), min(.3, d / 4), min(.4, d / 4)), vel)
def wind(d=5.0, vel=.8, howl=.3, f=420):
    """Moving air, stereo, soft ends. howl 0..1 = whistling round corners."""
    n = int(d * SR); out = []; ix = lambda q: np.clip((q * SR).astype(int), 0, n - 1); gust = 1 + drift(n, .5, .3)
    for c in (0, 1):
        c1 = f * 2 ** drift(n, .8, .35); c2 = f * 2.1 * 2 ** drift(n, .9, .22)
        out.append(tvfilt(noise(n), lambda w, q: .8 * np.exp(-(np.log2((w + 1) / c1[ix(q)]) / .55) ** 2) + howl * np.exp(-((w - c2[ix(q)]) / 70) ** 2)
            + .1 * np.exp(-(np.log2((w + 1) / 3000)) ** 2), 2048) * gust)
    return _out(fade(np.stack(out), min(.6, d / 4), min(.8, d / 4)), vel)
def room_tone(d=5.0, vel=.8, dark=.5):
    """The almost-silence of a room, without people: put it under a quiet scene at gain .04-.08, digital silence sounds like a fault. Stereo."""
    n = int(d * SR)
    out = np.stack([lp(noise(n), 900 - 600 * dark, 1) + bp(noise(n), 200, 2500, 1) * .25 * (1 - dark) + bp(noise(n), 2500, 9000, 1) * .05 for _ in (0, 1)])
    return _out(fade(np.stack([hp(c, 45, 1) for c in out]) * (1 + drift(n, .7, .12)), min(.3, d / 4), min(.4, d / 4)), vel)
def creature(d=.45, f=520, vel=.8, bend=((0, .86), (.2, 1.06), (.55, 1), (1, .84)), mouth=((0, 0), (.25, 0), (.4, 1), (1, .8)), size=1.0, tremble=0., rough=0., breath=.05):
    """Voice of something that does NOT exist (for real animals use a recording). A pulse train through moving formants. f = pitch Hz; bend = pitch curve
    (0..1 of the length, factor); mouth 0 shut .. 1 open; size 2 = big throat; tremble 0..1; rough 0..1 = growl."""
    n = int(d * SR); t = np.arange(n) / SR; u = t / d; tr = np.sin(PI2 * 12 * t); w = tremble * smooth(.18, .4, u)
    f0 = f * pts(u, *bend) * (1 + .055 * tr * w) * (1 + drift(n, 45, .01)); o = lambda x: pts(x / d, *mouth)
    y = _saw(f0, R.random())
    if rough: y = y * (1 - rough * (.5 + .5 * np.sin(np.pi * np.cumsum(f0) / SR)))
    y = lp(y, 3000 / size ** .7, 1) + noise(n) * breath; amp = pts(u, (0, 0), (.06, .7), (.3, 1), (.75, .85), (1, 0)) * (1 - .3 * (1 - tr) * w)
    fm = [(lambda x: (420 + 520 * o(x)) / size, 320 / size, 1.), (lambda x: (1100 + 900 * o(x)) / size, 420 / size, .5), (lambda x: 3400 / size, 700, .25)]
    return _out(fade(tvfilt(y * amp, lambda q, x: sum(a / np.sqrt(1 + ((q - F(x)) / (b / 2)) ** 2) for F, b, a in fm)), .003, .02), vel)

# ================================================================== REAL RECORDINGS
CREDITS = {}
def _ff(args, data=None):
    try: r = subprocess.run(['ffmpeg', '-v', 'error'] + args, input=b'' if data is None else data, capture_output=True)
    except FileNotFoundError: raise RuntimeError('the program ffmpeg is needed: install it (apt install ffmpeg / brew install ffmpeg)') from None
    if r.returncode: raise ValueError('ffmpeg: ' + r.stderr.decode(errors='replace').strip()[-400:])
    return r.stdout
def load(path, start=None, end=None):
    """Any audio or video file (wav mp3 ogg flac m4a mp4) as a (2, n) array at 48 kHz, untouched."""
    if not os.path.exists(path):
        d = os.path.dirname(path) or '.'; there = ', '.join(sorted(os.listdir(d))[:20]) if os.path.isdir(d) else 'no such folder'
        raise FileNotFoundError(f'{path}: no such file (folder has: {there})')
    a = (['-ss', str(start)] if start else []) + (['-to', str(end)] if end is not None else [])
    x = np.frombuffer(_ff(a + ['-i', path, '-map', '0:a:0', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-']), '<f4').reshape(-1, 2).T.astype(float)
    if not x.size: raise ValueError(f'{path}: no sound between {start} and {end} s')
    return x
def stretch(x, length):
    """Make a sound longer (1.3) or shorter (.8) without changing its pitch. Beyond .7-1.5 it begins to warble."""
    x = np.asarray(x, float); two = np.atleast_2d(x); r = 1 / length; ch = []
    while r > 2: ch.append('atempo=2'); r /= 2
    while r < .5: ch.append('atempo=.5'); r *= 2
    b = np.frombuffer(_ff(['-f', 'f32le', '-ar', str(SR), '-ac', str(len(two)), '-i', '-', '-af', ','.join(ch + [f'atempo={r:.6f}']), '-f', 'f32le', '-'],
        two.T.astype('<f4').tobytes()), '<f4').reshape(-1, len(two)).T.astype(float)
    return b if x.ndim == 2 else b[0]
def _denoise(x, amount):
    """Lower the steady hiss: every frequency is compared with its own level in the quietest tenth of the recording."""
    n = 2048; h = 512; w = np.sqrt(np.hanning(n + 1)[:-1]); p = np.pad(x, (n, 2 * n)); k = (len(p) - n) // h
    X = np.fft.rfft(np.lib.stride_tricks.sliding_window_view(p, n)[::h][:k] * w, axis=1)
    P = np.abs(X); inside = P[4:max(5, len(x) // h)]; e = inside.sum(1); fl = np.sqrt((inside[e <= np.quantile(e, .1)] ** 2).mean(0))
    s = uniform_filter1d(uniform_filter1d(P, 5, axis=1), 3, axis=0)
    g = np.clip((s / (fl * 1.6 + 1e-9)) ** 2 - .6, db(-24 * amount), 1); Y = np.fft.irfft(X * g, n, axis=1) * w * .5; out = np.zeros(len(p))
    for i in range(k): out[i * h:i * h + n] += Y[i]
    return out[n:n + len(x)]
def _env(x, win=.01):
    """Level in dB every 5 ms, rumble left out."""; m = hp(np.atleast_2d(x).mean(0), 120); h = int(.005 * SR); e = uniform_filter1d(m * m, int(win * SR))[::h]
    return 10 * np.log10(e + 1e-12), h
def _trim(x, thresh=38, pre=.008, post=.06):
    e, h = _env(x); fl = np.quantile(e, .05); on = np.where(e > max(e.max() - thresh, min(fl + 8, e.max() - 12)))[0]
    return x[..., max(0, on[0] * h - int(pre * SR)):min(x.shape[-1], on[-1] * h + int(post * SR))]
def credit_near(path):
    f = os.path.join(os.path.dirname(path), 'CREDITS.md')
    return next((l.strip('- \n') for l in open(f, encoding='utf8') if f'`{os.path.basename(path)}`' in l), None) if os.path.exists(f) else None
def sample(path, start=None, end=None, pitch=1.0, gain=1.0, length=1.0, low=80, trim=True, denoise=0.0, fades=(.004, .04), stereo=False, credit=None):
    """A recording, ready for place(): cut start..end (seconds in the file), trimmed, rumble below `low` Hz removed, brought to the common loudness, ends faded.
    pitch 1.2 = smaller animal, .8 = bigger (also shorter / longer, like a tape); length 1.2 = longer at the same pitch; denoise 0..1 against hiss;
    stereo=True for ambiences. credit = 'title by author, licence, address': master() writes them all to credits.txt.
    Without credit it looks for the file name in CREDITS.md beside the recording (find_assets.py writes one)."""
    if not .2 <= pitch <= 5: raise ValueError(f'pitch is a factor near 1 (1.2 = higher), got {pitch}')
    x = load(path, start, end); CREDITS[path] = credit or CREDITS.get(path) or credit_near(path)
    if not stereo: a, b = x; x = (a + b) / 2 if (a * b).sum() > -.1 * (a * a).sum() else a                # out-of-phase stereo would cancel
    if np.abs(x).max() < 1e-4: raise ValueError(f'{path}: silent between {start} and {end} s')
    f = (lambda q: np.stack([q(c) for c in x]) if x.ndim == 2 else q(x))
    if low: x = f(lambda c: hp(c - c.mean(), low, 2))
    if denoise: x = f(lambda c: _denoise(c, denoise))
    if trim: x = _trim(x)
    if pitch != 1: r = Fraction(1 / pitch).limit_denominator(200); x = resample_poly(x, r.numerator, r.denominator, axis=-1)
    if length != 1: x = stretch(x, length)
    return level(fade(x, *fades)) * gain
def best_hits(path, n=6, longest=1.2, gap=.12, start=None, end=None, times=False, **k):
    """Find separate events (barks, knocks, steps, bleats) in a long recording and cut out the n that stand clearest above the background,
    in their order in the file, each at the common loudness. Use them in turn: the same step twice in a row is heard at once.
    longest = greatest length, gap = least time between two events (heel and toe of one step stay together), both in seconds. times=True also returns [(from, to, dB
    above background)].
    Other options as in sample(). Fewer than n may come back."""
    x = load(path, start, end); e, h = _env(x, .015); w = int(gap / .005); g = w // 2; top = np.quantile(e, .998); fl = max(np.quantile(e, .15), top - 60)
    e = np.maximum(e, fl - 10)
    th = fl + max(6, .38 * (top - fl)); on = np.r_[0, (maximum_filter1d(e, w | 1) > th).astype(int), 0]; ev = []; off = start or 0; sc = []
    if top - fl < 9:
        raise ValueError(f'{path}: nothing stands out (background {fl:.0f} dB, loudest {top:.0f} dB): it is an ambience, use sample(stereo=True) and loop()')
    for i, j in zip(np.where(np.diff(on) == 1)[0], np.where(np.diff(on) == -1)[0]):
        i = min(i + g, len(e) - 1) if i else 0; j = max(j - g, i + 1) if j < len(e) else j; m = i + w
        # a new blow inside the ringing of the last one starts a new event
        while m < j - 4:
            if e[m + 4] - e[m] > 9 and e[m] < e[i:m].max() - 9: ev.append((i, m)); i = m; m += w
            m += 1
        # too long: part it at its quietest moment
        while (j - i) * .005 > longest:
            m = i + w + int(np.argmin(e[i + w:i + int(longest / .005)])); ev.append((i, m)); i = m
        ev.append((i, j))
    for q, (i, j) in enumerate(ev):
        pk = e[i:j].max(); before = e[max(0, i - 16):max(1, i - 2)].mean(); bad = (np.abs(x[:, i * h:j * h]) > .985).sum() > 8
        end = min(j * .005 + .03, ev[q + 1][0] * .005 - .012 if q + 1 < len(ev) else 1e9)
        if pk > th and end - i * .005 > .015: sc.append((min(pk - fl, 45) + .5 * min(pk - before, 30) - 15 * bad, max(0, i * .005 - .012), end, pk - fl))
    if not sc: raise ValueError(f'{path}: no separate events found; try a smaller gap or start/end')
    T_ = [(round(float(off + p), 3), round(float(off + q), 3), round(float(v), 1)) for _, p, q, v in sorted(sorted(sc, reverse=True)[:n], key=lambda q: q[1])]
    k.setdefault('trim', False); k.setdefault('fades', (.004, .03)); out = [sample(path, p, q, **k) for p, q, _ in T_]; return (out, T_) if times else out
def loop(x, seconds, xfade=1.0):
    """An ambience of any length from a shorter recording: pieces from changing places, joined by equal-power cross-fades, ends faded."""
    x = np.asarray(x, float); n = int(seconds * SR); L = x.shape[-1]; f = int(min(xfade, L / SR / 3) * SR); out = np.zeros(x.shape[:-1] + (n + L,)); pos = 0
    w = np.sin(np.linspace(0, np.pi / 2, f)); first = True
    if L < int(.2 * SR): raise ValueError('loop: the sample is shorter than .2 s')
    while pos < n + f:
        s = 0 if first else int(R.uniform(0, .35) * (L - 3 * f)) if L > 3 * f else 0; p = x[..., s:].copy(); m = p.shape[-1]
        if not first: p[..., :f] *= w
        p[..., -f:] *= w[::-1]; m = min(m, out.shape[-1] - pos); out[..., pos:pos + m] += p[..., :m]; pos += p.shape[-1] - f; first = False
    return fade(out[..., :n], min(.05, seconds / 4), min(.3, seconds / 4))

# ================================================================== TIME AND NOTES
class Tempo:
    """Beats on the film's clock: t(beat) -> seconds, beat(seconds) -> beat."""
    def __init__(self, beats, times): self.B = np.array(beats, float); self.T = np.array(times, float)
    def _x(self, x, X, Y):
        a = np.interp(x, X, Y); s0 = (Y[1] - Y[0]) / (X[1] - X[0]); s1 = (Y[-1] - Y[-2]) / (X[-1] - X[-2])
        return float(np.where(x < X[0], Y[0] + (x - X[0]) * s0, np.where(x > X[-1], Y[-1] + (x - X[-1]) * s1, a)))
    def t(self, beat): return self._x(beat, self.B, self.T)
    def beat(self, seconds): return self._x(seconds, self.T, self.B)
    def __repr__(self):
        return 'Tempo(' + ', '.join(f'{b:g} beats {a:.2f}-{c:.2f}s = {60 * b / (c - a):.0f} bpm' for a, c, b in zip(self.T, self.T[1:], np.diff(self.B))) + ')'
def steady(bpm, start=0.0): """An unchanging tempo; beat 0 at `start` seconds."""; return Tempo([0, 1], [start, start + 60 / bpm])
def tempo_map(cuts, bpm=(95, 135), step=1):
    """A tempo whose beats fall exactly on all the given times (cuts, doors, landings). Beat 0 = first time. The tempo between two cuts is stretched a little;
    with a range of bpm the least uneven one is taken. step=2 or 4: whole bars between cuts; step=.5: a cut may fall on a half beat. print() it to see the tempi:
    more than about 12 % between neighbours is heard as a stumble; then leave a cut out or take step=.5."""
    c = np.array(sorted(cuts), float); d = np.diff(c); lo, hi = (bpm, bpm) if np.isscalar(bpm) else bpm
    if len(c) < 2: return steady((lo + hi) / 2, c[0] if len(c) else 0)
    if d.min() < .05: raise ValueError('two cuts are closer than .05 s: leave one out')
    best = None
    for q in np.arange(lo, hi + .25, .5):
        n = np.maximum(1, np.round(d * q / 60 / step)) * step; r = 60 * n / d; e = np.log(r / q)
        s = np.abs(e).max() + (np.abs(np.diff(np.log(r))).max() if len(r) > 1 else 0) + .02 * abs(np.log(q / np.sqrt(lo * hi)))
        if best is None or s < best[0]: best = (s, n)
    return Tempo(np.r_[0, np.cumsum(best[1])], c)

_PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def note(name):
    """'C4' -> 60, 'F#5' -> 78, 'Bb3' -> 58."""
    g = re.fullmatch(r'([A-G])([#b]*)(-?\d)', name.strip())
    if not g: raise ValueError(f'note {name!r}: write it like C4, F#5, Bb3')
    return 12 * (int(g[3]) + 1) + _PC[g[1]] + g[2].count('#') - g[2].count('b')
SCALES = { # seven steps each, so that one tune can be read in any scale; the second row is used for chords
 'major': ((0, 2, 4, 5, 7, 9, 11),) * 2, 'minor': ((0, 2, 3, 5, 7, 8, 10),) * 2, 'dorian': ((0, 2, 3, 5, 7, 9, 10),) * 2, 'lydian': ((0, 2, 4, 6, 7, 9, 11),) * 2,
 'mixolydian': ((0, 2, 4, 5, 7, 9, 10),) * 2, 'harmonic': ((0, 2, 3, 5, 7, 8, 11),) * 2, 'spanish': ((0, 1, 4, 5, 7, 8, 10),) * 2,
 'pentatonic': ((0, 2, 4, 4, 7, 9, 9), (0, 2, 4, 5, 7, 9, 11)), 'minor pentatonic': ((0, 3, 3, 5, 7, 7, 10), (0, 2, 3, 5, 7, 8, 10)),
 'hirajoshi': ((0, 2, 3, 3, 7, 8, 8), (0, 2, 3, 5, 7, 8, 10))}
QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'maj7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10), 'dim': (0, 3, 6), 'aug': (0, 4, 8), 'sus4': (0, 5, 7),
    'sus2': (0, 2, 7), '6': (0, 4, 7, 9), 'm6': (0, 3, 7, 9), 'add9': (0, 4, 7, 14), 'm9': (0, 3, 7, 10, 14), 'm7b5': (0, 3, 6, 10), 'dim7': (0, 3, 6, 9)}
class Key:
    """Key('D', 'major'): the home of tunes and chords written as numbers. Scales: major minor dorian lydian mixolydian harmonic spanish pentatonic, 'minor
    pentatonic', hirajoshi."""
    def __init__(self, tonic='C', scale='major', octave=5):
        self.root = note(f'{tonic}{octave}'); self.steps, self.harm = pick(SCALES, scale, 'scale'); self.name = f'{tonic} {scale}'
    def step(self, s, harm=False): s = int(s) - 1; return self.root + 12 * (s // 7) + (self.harm if harm else self.steps)[s % 7]
def _tokens(text):
    for w in re.split(r'[,\n|]+', text):
        w = w.split()
        if not w: continue
        if len(w) > 2: raise ValueError(f"{' '.join(w)!r}: write 'note length', with commas between: 'D5 .5, E5 .25'")
        yield w[0], float(Fraction(w[1])) if len(w) > 1 else 1.0
def melody(text, at=0, tempo=None, key=None, vel=.75, gate=.96, octave=0, accent=.12):
    """Text -> notes in seconds. 'D5 .5, E5 .25, - .5, F#5 1': name and length in beats, - is a rest, | or new line may stand between bars.
    With a key: scale steps '1 .5, 3 .5, 5 1, 8 2' (8 = the octave, 9.. above, 5- an octave lower, 5+ higher, #4 b7). Marks after the note: ! louder, ? softer, ~
    slurred from the note before.
    A grace note stands before a slash: 'E5/D5 1'. at = beat where it begins. accent = weight of on-beat notes."""
    tempo = tempo or steady(120); b = float(at); out = []
    def pitch(s):
        g = re.fullmatch(r'([#b]?)(\d+)([+-]*)', s)
        if g:
            if key is None: raise ValueError(f'{s!r} is a scale step: give key=Key(...)')
            return key.step(int(g[2])) + (g[1] == '#') - (g[1] == 'b') + 12 * (g[3].count('+') - g[3].count('-'))
        return note(s)
    for w, d in _tokens(text):
        if w != '-':
            mark = re.search(r'[!?~]*$', w)[0]; *gr, main = w[:len(w) - len(mark)].split('/'); f = b % 1
            v = vel + (accent if abs(f) < .01 else -accent * .2 if abs(f - .5) < .01 else -accent * .6) + (accent * .3 if abs(b % 2) < .01 else 0)
            v = float(np.clip(v + .15 * mark.count('!') - .15 * mark.count('?'), .1, 1)); o = {}
            if '~' in mark: o['leg'] = 1
            if gr: o['g'] = [pitch(x) + 12 * octave for x in gr]
            t = tempo.t(b); out.append((t, (tempo.t(b + d) - t) * gate, pitch(main) + 12 * octave, v, o))
        b += d
    return out
def chord(name, key=None, octave=4):
    """'Dm7' or 'A7/C#' -> list of MIDI notes; with a key also steps: '1', '5', '27' (second step with a seventh), '4sus4', '5/7' (over the 7th step)."""
    top, _, low = name.partition('/'); g = re.fullmatch(r'([1-7])(7|9|sus4|sus2)?', top)
    if g:
        if key is None: raise ValueError(f'{name!r} is a scale step: give key=Key(...)')
        s = int(g[1]); ks = {None: (0, 2, 4), '7': (0, 2, 4, 6), '9': (0, 2, 4, 8), 'sus4': (0, 3, 4), 'sus2': (0, 1, 4)}[g[2]]
        sh = 12 * (octave - (key.root // 12 - 1)); ms = [key.step(s + i, True) + sh for i in ks]; bs = key.step(int(low), True) + sh if low else None
    else:
        g = re.fullmatch(r'([A-G][#b]?)(.*)', top)
        if not g: raise ValueError(f'chord {name!r}: write it like D, Dm7, A7/C# or, with a key, 1, 5, 27')
        r = note(g[1] + str(octave)); ms = [r + i for i in pick(QUAL, g[2], 'chord type')]; bs = note(low + str(octave)) if low else None
    return ([bs - 12] if bs is not None else []) + ms
def chords(text, at=0, tempo=None, key=None, vel=.7, gate=.98, centre=62, bass=False):
    """'D 2, G 2, A7/C# 4' or, with a key, '1 2, 4 2, 5 4' -> notes whose third item is a list. Voices move by the smallest steps around `centre` (midi).
    bass=True: only the bass notes (midi 28-47), single, for bass() or low strings."""
    tempo = tempo or steady(120); b = float(at); out = []; prev = None
    for w, d in _tokens(text):
        if w != '-':
            c = chord(w, key); t = tempo.t(b); L = (tempo.t(b + d) - t) * gate
            if bass: m = c[0]; m = 28 + (m - 28) % 12; out.append((t, L, m + 12 if m < 33 else m, vel, {}))
            else:
                pc = sorted({m % 12 for m in (c[1:] if '/' in w else c)}); opts = []
                for lo in range(centre - 12, centre + 4):                                                # every close position; the nearest to the chord before
                    v = sorted(lo + (q - lo) % 12 for q in pc); mv = sum(min(abs(x - y) for y in prev) for x in v) if prev else 0
                    opts.append((mv + .35 * abs(np.mean(v) - centre), v))
                prev = min(opts)[1]; out.append((t, L, prev, vel, {}))
        b += d
    return out

# ================================================================== SPACE
SPACES = { # seconds of ringing in 7 bands from low to high; length; pre-delay; early reflections (time, level); build-up
 'room':   ((.5, .55, .55, .5, .42, .34, .25), .7, .004, [(.003, 1.2), (.008, 1), (.013, .9), (.019, .7)], .006),
 'hall':   ((2.5, 2.4, 2.2, 1.95, 1.6, 1.15, .7), 2.8, .018, [(.004, .9), (.011, .8), (.017, .7), (.023, .6), (.031, .55), (.041, .45), (.053, .4), (.068, .3)], .03),
 'square': ((1.5, 1.5, 1.4, 1.2, .95, .7, .4), 1.8, .03, [(.03, 1.6), (.075, 1.3), (.12, 1.1), (.19, .8), (.27, .5), (.36, .35)], .08)}
_IR = {}
def _ir(name):
    if name in _IR: return _IR[name]
    global R; keep = R; seed('ir ' + name); rt, d, pre, early, build = SPACES[name]; n = int(d * SR); t = np.arange(n) / SR; ir = np.zeros((2, n))
    bands = [(20, 180), (180, 355), (355, 710), (710, 1400), (1400, 2800), (2800, 5600), (5600, 16000)]
    for c in (0, 1):
        for (lo, hi), r in zip(bands, rt): ir[c] += bp(noise(n), lo, hi, 2) * np.exp(-6.91 * t / r) * (1 - np.exp(-t / build))
        if c: ir[1] = .5 * ir[0] + .866 * ir[1]
    F = np.abs(np.fft.rfft(ir, axis=1)); q = np.fft.rfftfreq(n, 1 / SR); ir /= np.sqrt((F[:, (q > 300) & (q < 2000)] ** 2).mean())
    for c in (0, 1):
        for s, a in early: i = int((s + R.uniform(-.0025, .0025)) * SR); i = max(i, 0); ir[c, i:i + 40] += a * R.choice([-1, 1]) * np.hanning(40) * .03
    ir[:, -int(.1 * SR):] *= np.linspace(1, 0, int(.1 * SR)); _IR[name] = np.concatenate([np.zeros((2, int(pre * SR))), ir], 1); R = keep; return _IR[name]
def reverb(x, space='hall', width=.35):
    """Only the ringing of a (2, n) array in a space: room | hall | square (outdoors between houses)."""
    pick(SPACES, space, 'space'); ir = _ir(space); M = x.shape[1]
    return np.stack([fftconvolve(x[0] + width * x[1], ir[0])[:M], fftconvolve(x[1] + width * x[0], ir[1])[:M]])

# ================================================================== THE MIX
_PLK = [peak(260, .8, -1.5), shelf(3500, 2)]
STEMS = { # kind, gain dB, space, how much of it, equaliser. Declare your own with Score.stem()
 **{k: ('music', 0, 'hall', .16, _PLK) for k in ('guitar', 'steel', 'ukulele', 'lute')}, 'lowlute': ('music', 0, 'hall', .08, []), 'harp': ('music', 0, 'hall', .24,
     _PLK), 'zither': ('music', 0, 'hall', .20, _PLK), 'pizz': ('music', 0, 'hall', .20, []),
 'bass': ('music', 0, 'hall', .04, [peak(700, .8, 3)]), 'piano': ('music', 0, 'hall', .18, []), 'epiano': ('music', 0, 'hall', .14, []),
 'bells': ('music', 0, 'hall', .28, []), 'flute': ('music', 0, 'hall', .24, [shelf(5000, 2)]), 'clarinet': ('music', 0, 'hall', .20, []),
 'strings': ('music', 0, 'hall', .26, []), 'bowed': ('music', 0, 'hall', .24, []), 'pad': ('music', 0, 'hall', .20, [peak(300, .8, -2)]),
 'reeds': ('music', 0, 'hall', .17, []), 'perc': ('music', 0, 'hall', .14, [shelf(3000, 2)]),
 'fx': ('fx', 0, 'room', .15, []), 'steps': ('fx', 0, 'room', .15, []), 'voice': ('fx', 0, 'room', .12, []), 'boom': ('fx', 0, 'hall', .18, []),
 'ambience': ('ambience', 0, None, 0, [])}
_HOME = {**{k: k for k in STEMS}, 'celesta': 'bells', 'musicbox': 'bells', 'bell': 'bells', **{k: 'perc' for k in ('drum', 'taiko', 'block', 'rim', 'shaker',
    'brush', 'cymbal', 'swell', 'gong')}}
class Score:
    """The whole sound of one film. dur = its exact length in seconds; tempo and key are used by melody(), chords(), rhythm()."""
    def __init__(self, dur, tempo=None, key=None):
        self.dur = dur; self.N = int(round(dur * SR)); self.M = self.N + 4 * SR; self.tempo = tempo or steady(120); self.key = key; self.defs = dict(STEMS)
        self.bus = {}; self.moves = []
        seed('score')
    # ---- writing down
    def stem(self, name, kind='fx', gain=0, space='room', wet=.15, eq=()):
        """Declare or change a stem. kind: music | fx (music steps back under it) | ambience. gain in dB; wet = part sent to the space."""
        pick(dict.fromkeys(('music', 'fx', 'ambience')), kind, 'kind')
        if space: pick(SPACES, space, 'space')
        self.defs[name] = (kind, gain, space, wet, list(eq)); return name
    def place(self, stem, x, t, gain=1.0, pan=0.0, space=None, wet=None):
        """Add a sound at time t. space/wet: for this sound only, e.g. steps in the hall: space='hall', wet=.3."""
        d = pick(self.defs, stem, 'stem (declare new ones with Score.stem)')
        if space: pick(SPACES, space, 'space')
        k = (stem, space or d[2], d[3] if wet is None else wet)
        if k not in self.bus: self.bus[k] = np.zeros((2, self.M), np.float32)
        b = self.bus[k]; i = int(round(t * SR)); x = np.asarray(x)
        if x.ndim == 1:                                                                                   # equal power and a tiny time difference between the ears
            w = _pan(pan); it = int(abs(pan) * .00035 * SR); ch = [(0, x * w[0], it if pan > 0 else 0), (1, x * w[1], it if pan < 0 else 0)]
        else: w = np.clip([1 - pan, 1 + pan], 0, 1); ch = [(c, x[c] * w[c], 0) for c in (0, 1)]
        for c, y, dl in ch:
            j = i + dl; s = max(0, -j); n = min(len(y), self.M - j)
            if n > s: b[c, j + s:j + n] += (y[s:n] * gain).astype(np.float32)
    def melody(self, text, at=0, **k): """melody() on this film's tempo and key; at = beat."""; return melody(text, at, self.tempo, k.pop('key', self.key), **k)
    def chords(self, text, at=0, **k): """chords() on this film's tempo and key; at = beat."""; return chords(text, at, self.tempo, k.pop('key', self.key), **k)
    def play(self, instrument, notes, gain=.7, pan=0.0, stem=None, strum=.012, loose=.005, **o):
        """Play notes from melody() or chords() on any instrument of this file. strum = seconds between the strings of a chord (negative: from the top),
        loose = human unevenness in seconds. Other options go to the instrument (kind=, atk=, bright=, voices=, ring=...)."""
        stem = stem or _HOME.get(instrument.__name__, 'fx')
        if not notes: return
        if getattr(instrument, 'phrase', False):                                                          # chords become one line for each voice
            many = max(len(np.atleast_1d(n[2])) for n in notes)
            if many > 1 and instrument is strings: o.setdefault('voices', 3); o.setdefault('width', .6)
            for v in range(many):
                line = [(n[0], n[1], float(np.atleast_1d(n[2])[v]), *n[3:]) for n in notes if len(np.atleast_1d(n[2])) > v]
                if many > 1 and instrument is strings: o['centre'] = (.5 - v / (many - 1)) * .5
                y = instrument(line, **o); self.place(stem, y, line[0][0], gain, pan if y.ndim == 1 else pan)
            return
        for n in notes:
            t, d, m = n[:3]; v = (n[3] if len(n) > 3 else .8) * R.uniform(.94, 1.05); h = float(np.clip(R.normal(0, loose), -.012, .012)) if loose else 0
            if getattr(instrument, 'chord', False): self.place(stem, instrument(np.atleast_1d(m), d, v, **o), t + h, gain, pan); continue
            ms = np.atleast_1d(m)
            for i, q in enumerate(ms if strum >= 0 else ms[::-1]): self.place(stem, instrument(float(q), d, v, **o), t + h + i * abs(strum), gain, pan)
    def rhythm(self, sound, pattern, start, end, step=.5, gain=.5, pan=0.0, stem=None, loose=.004, **o):
        """A pattern repeated from beat `start` to beat `end`: X loud, x middle, o soft, . rest; step = beats for one sign. sound = drum, block, shaker ... or any
        function of vel."""
        stem = stem or _HOME.get(getattr(sound, '__name__', ''), 'perc'); p = re.sub(r'[\s|]', '', pattern); b = start; i = 0
        if set(p) - set('Xxo.'): raise ValueError(f'pattern {pattern!r}: only X x o . are allowed')
        while b < end - 1e-6:
            s = p[i % len(p)]
            if s != '.':
                self.place(stem, sound({'X': .9, 'x': .65, 'o': .42}[s] * R.uniform(.94, 1.05), **o), self.tempo.t(b)
                    + float(np.clip(R.normal(0, loose), -.01, .01)), gain, pan)
            i += 1; b = start + i * step
    # ---- shaping
    def ride(self, *points):
        """Volume of the music over time in dB: ride((0, -3), (1.5, 0), (9, 2)). Points are joined by straight lines."""; self.moves.append(('ride', points))
    def hush(self, a, b, to=-60, dip=.03, back=.03):
        """The music (and its ringing) falls to `to` dB at a, returns at b. Silence just before or after a turn is the strongest effect there is."""
        self.moves.append(('ride', ((a, 0), (a + dip, to), (max(b - back, a + dip + .001), to), (b, 0))))
    def muffle(self, a, b, freq=1400): """From a to b the music is heard through a wall, a door or water."""; self.moves.append(('muffle', (a, b, freq)))
    # ---- the finished sound
    def master(self, folder='.', target=-14.0, ceiling=-1.5, duck=5.5, fade_out=.5, tone=True, report=True):
        """Write mix.wav, music.wav, fx.wav (music + fx = mix) exactly as long as the film, at `target` LUFS with the true peak below `ceiling` dB (AAC and MP3 add
        up to 1 dB), and credits.txt if recordings were used.
        duck = greatest step back of the music under effects in dB; fade_out = seconds at the end; tone = gentle final equaliser. Returns {'mix': array, ...}."""
        T0 = time.time(); N, M = self.N, self.M; tm = np.arange(M) / SR; dry = {}; send = {}
        if not self.bus: raise ValueError('nothing has been placed yet')
        for (stem, space, wet), b in self.bus.items():
            kind, g, _, _, e = self.defs[stem]; x = b.astype(float) * db(g); x = eq(x, *e) if e else x; dry[stem] = dry.get(stem, 0) + x
            if space and wet: k = (stem, space); send[k] = send.get(k, 0) + x * wet
        if not any(np.abs(x).max() > 0 for x in dry.values()): raise ValueError('all sounds lie outside the film')
        full = dict(dry)                                                                                 # every stem with its own ringing, for the report
        for sp in SPACES:                                                                                 # one reverb for each space and side of the mix
            for side in ('music', 'other'):
                s = [v for (st, p), v in send.items() if p == sp and (self.defs[st][0] == 'music') == (side == 'music')]
                if s: dry['~' + side + sp] = reverb(hp(sum(s), 170, 1), sp) * 1.35
        kind = lambda k: self.defs[k][0] if k in self.defs else 'music' if k.startswith('~music') else 'fx'
        z = np.zeros((2, M)); music = sum((v for k, v in dry.items() if kind(k) == 'music'), z); fx = sum((v for k, v in dry.items() if kind(k) != 'music'), z)
        loud = sum((v for k, v in full.items() if kind(k) == 'fx'), z)
        side = hp((music[0] - music[1]) / 2, 220, 1) * .45; music = music + np.stack([side, -side])         # a wider stage above the bass
        g0 = np.ones(M)
        for w, p in self.moves:
            if w == 'ride': g0 *= db(pts(tm, *p))
            else: q = smooth(p[0], p[0] + .15, tm) * (1 - smooth(p[1] - .1, p[1], tm)); music = music * (1 - q) + lp(music, p[2], 2) * q * 1.15
        pre = db(target - lufs((music * g0 + fx)[:, :N]))
        key = np.sqrt(np.maximum(uniform_filter1d(bp(loud.sum(0) * pre, 180, 6000) ** 2, int(.04 * SR)), 0))
        need = np.clip((20 * np.log10(key + 1e-6) + 27) * .5, 0, duck); need = uniform_filter1d(maximum_filter1d(need, int(.09 * SR)), int(.11 * SR))
        g0 = g0 * db(-need); end = np.clip((self.dur - .02 - tm) / max(fade_out, .02), 0, 1) ** 1.5; music = (music * g0 * end)[:, :N]; fx = (fx * end)[:, :N]
        tm = tm[:N]
        E = [shelf(110, -2.5, False), shelf(2800, 3), shelf(9000, 2)] if tone else [np.array([1., 0, 0, 1, 0, 0])]
        music, fx = [np.stack([eq(hp(c, 26, 2), *E) for c in a]) for a in (music, fx)]
        s = music + fx; G = db(target - lufs(s)) * np.ones(N)
        for i in range(4):
            g = _glue(s * G); lim = _limit(s * G * g, ceiling - .2); g = g * lim
            if i < 3: G = G * db(target - lufs(s * G * g))
        G = G * g; music *= G; fx *= G; dith = np.random.default_rng(5).random((2, 2, N)); dith = (dith[0] - dith[1]) / 32768 * (np.abs(s * G).max(0) > 1e-5)
        fx = np.round(np.clip(fx + dith, -1, 1) * 32767) / 32767; music = np.round(np.clip(music, -1, 1) * 32767) / 32767; mix = np.clip(music + fx, -1, 1)
        os.makedirs(folder, exist_ok=True)
        for n, x in (('mix', mix), ('music', music), ('fx', fx)): write(os.path.join(folder, n + '.wav'), x)
        if CREDITS:
            with open(os.path.join(folder, 'credits.txt'), 'w') as f:
                f.write('Recordings used:\n' + '\n'.join(f'{os.path.basename(p)}: {c or "NO SOURCE NOTED - find author and licence before publishing"}' for p,
                    c in CREDITS.items()) + '\n')
        if report:
            print(f'master: {lufs(mix):.1f} LUFS, true peak {true_peak(mix):.1f} dB, music alone {lufs(music):.1f}, effects alone {lufs(fx):.1f},',
                  f'music steps back up to {need.max():.1f} dB, {time.time() - T0:.1f} s')
            print(f'limiter up to {-20 * np.log10(lim.min()):.1f} dB, over 3 dB for {(lim < db(-3)).mean() * self.dur:.2f} s (much more than 5 % of the film = squashed: lower the loudest stems)')
            tot = {k: v[:, :N] * G * (g0[:N] if kind(k) == 'music' else 1) for k, v in full.items()}; self._table(tot, mix)
        return dict(mix=mix, music=music, fx=fx)
    def _table(self, tot, mix):
        n, h = 4096, 2048; w = np.hanning(n); f = np.fft.rfftfreq(n, 1 / SR); ed = 90 * 2 ** (np.arange(0, 15) / 2)
        B = np.stack([((f >= a) & (f < b)) for a, b in zip(ed, ed[1:])], 1).astype(float)
        def spec(x): v = np.lib.stride_tricks.sliding_window_view(np.pad(x.sum(0) / 2, (0, n)), n)[::h]; return (np.abs(np.fft.rfft(v * w, axis=1)) ** 2) @ B
        Sx = {k: spec(v) for k, v in tot.items()}
        print('  stem         loudest 0.4 s   heard for   stands out by (over everything else, in its own best band; under about -6 dB it is covered)')
        for k in sorted(Sx, key=lambda k: -loudest(tot[k])):
            e = Sx[k]; s = e.sum(1); on = s > s.max() * db(-20) ** 2; rest = spec(mix - tot[k]) + 1e-5; big = e > .08 * s[:, None]
            q = 10 * np.log10((np.where(big, e / rest, 1e-9)).max(1)[on] + 1e-9); m = float(np.median(q))
            print(f'  {k:12s} {loudest(tot[k]):7.1f} LUFS   {on.sum() * h / SR:6.1f} s   {m:+6.1f} dB'
                + ('   <- probably not heard' if m < -7 and self.defs[k][0] == 'fx' else ''))
def _glue(m):                                                        # slow compressor on the sum
    l = 10 * np.log10(uniform_filter1d((_kw(m) ** 2).sum(0), int(.35 * SR)) + 1e-9); return db(-uniform_filter1d(np.clip(l + 13.0, 0, 12) * .4, int(.2 * SR)))
def _over(x): u = np.abs(resample_poly(x, 4, 1)); n = len(x); return u[:4 * n].reshape(n, 4).max(1)
def _limit(m, ceil):
    N = m.shape[1]; pk = np.maximum(_over(m[0]), _over(m[1])); w = int(.004 * SR) | 1
    g = minimum_filter1d(np.minimum(1, db(ceil) / np.maximum(maximum_filter1d(pk, 3), 1e-9)), w)
    gd = -20 * np.log10(g); B = 48; m1 = np.pad(gd, (0, -N % B)).reshape(-1, B).max(1); r = np.exp(-B / (.07 * SR)); q = 0.
    for i in range(len(m1)): q = max(m1[i], q * r); m1[i] = q
    return db(-uniform_filter1d(maximum_filter1d(np.maximum(gd, np.repeat(m1, B)[:N]), w), w))
def true_peak(x): """dB, four times oversampled."""; return float(20 * np.log10(max(_over(c).max() for c in np.atleast_2d(x)) + 1e-9))
def write(path, x):
    """16-bit stereo wav."""
    x = np.atleast_2d(x); x = np.concatenate([x, x]) if len(x) == 1 else x
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).round().astype('<i2').T.tobytes())

# ================================================================== NUMBERS FOR A MIXER WITHOUT EARS
_FILM = (-5, -7, -5, -9, -15, -19)
def onsets(x):
    """(times, strength in dB) of the moments when something begins. Precise to about 5 ms."""
    m = np.atleast_2d(x).mean(0); n, h = 512, 120; v = np.lib.stride_tricks.sliding_window_view(np.pad(m, (n, n)), n)[::h] * np.hanning(n)
    P = np.abs(np.fft.rfft(v, axis=1)) ** 2; f = np.fft.rfftfreq(n, 1 / SR)
    ed = [60, 200, 400, 800, 1600, 3200, 6400, 13000]; E = 10 * np.log10(np.stack([P[:, (f >= a) & (f < b)].sum(1) for a, b in zip(ed, ed[1:])], 1) + 1e-3)
    r = np.zeros(len(E)); r[4:] = np.clip(E[4:] - E[:-4], 0, 40).mean(1)
    i = np.where((r == maximum_filter1d(r, 21)) & (r > 3))[0]; return (i * h - n / 2 - 2 * h) / SR, r[i]
def clicks(x):
    """Times of single-sample faults: a jump with calm on both sides, standing alone. Drums and steps have noise after the jump and are not counted;
    single pops of crackle() or of a fire recording are the same thing on purpose and may be counted."""
    out = []
    for c in np.atleast_2d(x):
        d = np.abs(np.diff(c, 4, prepend=c[:1], append=np.zeros(3))[:len(c)]); pk = maximum_filter1d(d, 9); a = int(.0035 * SR); loc = maximum_filter1d(d, a)
        bef = np.roll(loc, a // 2 + 12); aft = np.roll(loc, -a // 2 - 12); W = int(.016 * SR); far = maximum_filter1d(d, W); g = W // 2 + a
        far = np.maximum(np.roll(far, g), np.roll(far, -g))                                          # a bowed string or a voice has such spikes at every period
        i = np.where((d == pk) & (d > .012) & (d > 7 * bef) & (d > 7 * aft) & (d > 2.5 * far))[0]; out += (i / SR).tolist()
    out = sorted(out); return [t for i, t in enumerate(out) if i == 0 or t - out[i - 1] > .002]
def check(path, cues=(), dur=None, window=.12, target=-14):
    """Print length, loudness, true peak, balance, clicks, silences and the level of every second beside the cue list [(seconds, 'what happens'), ...]; dur = length
    of the film.
    Reads any audio or video file. Returns the numbers as a dict. Rows of cues tell how far the nearest beginning of a sound is from the cue and how the level changes there.
    THESE NUMBERS DO NOT REPLACE A LISTENER. They find faults (too loud, late, covered, broken); they cannot say whether it is beautiful, funny or moving,
    or whether a dog sounds like a dog. Ask a person to listen before you call it finished, and say so if nobody has."""
    x = load(path) if not isinstance(path, np.ndarray) else path; n = x.shape[1]; L = n / SR; I = lufs(x); tp = true_peak(x); ck = clicks(x); warn = []
    cues = sorted(cues.items() if isinstance(cues, dict) else cues)
    print(f'length {L:.3f} s ({n} samples)' + (f', film {dur:.3f} s, difference {1000 * (L - dur):+.0f} ms' if dur else '')
        + f' | loudness {I:.1f} LUFS | true peak {tp:.1f} dB | peak-to-loudness {tp - I:.1f}')
    if dur and abs(L - dur) > .02: warn.append('length differs from the film')
    if tp > -1: warn.append('true peak above -1 dB')
    if not target - 2 <= I <= target + 1.5: warn.append(f'loudness is far from {target} LUFS')
    m = x.mean(0); P = np.abs(np.fft.rfft(m)) ** 2; f = np.fft.rfftfreq(n, 1 / SR); ed = [20, 120, 350, 1000, 3000, 7000, 20000]
    sh = np.array([P[(f >= a) & (f < b)].sum() for a, b in zip(ed, ed[1:])]); sh = 10 * np.log10(sh / sh.sum() + 1e-9)
    print('balance, dB of the whole:  ' + '  '.join(f'{a}-{b} Hz {s:.0f}' for a, b, s in zip(ed, ed[1:], sh)))
    print('  a finished film for comparison: ' + '  '.join(f'{a}-{b} Hz {s}' for a, b, s in zip(ed, ed[1:], _FILM)))
    sd = (x[0] - x[1]) / 2; cor = float((x[0] * x[1]).sum() / np.sqrt((x[0] ** 2).sum() * (x[1] ** 2).sum() + 1e-12))
    width = 10 * np.log10((sd ** 2).mean() / ((m ** 2).mean() + 1e-12) + 1e-9)
    print(f'stereo: left/right likeness {cor:.2f} (1 = mono, below 0 = vanishes on a phone), width {width:.0f} dB')
    if cor < 0: warn.append('left and right cancel each other')
    print(f'clicks: {len(ck)}' + (' at ' + ', '.join(f'{t:.3f}' for t in ck[:12]) if ck else ''));  warn += [f'{len(ck)} clicks'] if ck else []
    h = int(.02 * SR); e = np.sqrt((x[:, :n // h * h].reshape(2, -1, h) ** 2).mean((0, 2))); q = np.r_[0, (e < db(-60)).astype(int), 0]
    gaps = [(a * .02, b * .02) for a, b in zip(np.where(np.diff(q) == 1)[0], np.where(np.diff(q) == -1)[0]) if b - a > 12]
    print('silence (below -60 dB for over .25 s): ' + (', '.join(f'{a:.2f}-{b:.2f}' for a, b in gaps) or 'none'))
    warn += ['digital silence inside the film: put room_tone under it'] if any(a > .05 and b < L - .1 for a, b in gaps) else []
    k = (_kw(x) ** 2).sum(0)
    lev = lambda a, b: float(-.691 + 10 * np.log10(k[max(0, int(a * SR)):max(1, int(b * SR))].mean() + 1e-12)) if b * SR > 1 and a * SR < n - 1 else -120.
    secs = [lev(s, min(s + 1, L)) for s in range(int(np.ceil(L - .02)))]
    print('level per second (LUFS)')
    for s, v in enumerate(secs):
        print(f'  {s:3d} s {v:6.1f} {"#" * int(np.clip((v + 45) * .9, 0, 40)):36s} ' + '; '.join(f'{t:.2f} {w}' for t, w in cues if s <= t < s + 1))
    ot, os_ = onsets(x); rows = []
    if cues:
        print('cue                              nearest beginning   strength   level .3 s before -> after')
        for t, w in cues:
            j = np.where(np.abs(ot - t) < window)[0]; b = j[np.argmax(os_[j] - 25 * np.abs(ot[j] - t))] if len(j) else None
            a0, a1 = lev(t - .32, t - .02), lev(t + .01, t + .31); rows.append((t, w, None if b is None else float(ot[b] - t), a0, a1))
            print(f'  {t:6.2f} {w[:24]:24s}' + (f' {1000 * (ot[b] - t):+7.0f} ms          {os_[b]:4.0f} dB' if b is not None else '   nothing begins here     ')
                + f'   {a0:6.1f} -> {a1:6.1f} ({a1 - a0:+.1f})')
        miss = [w for t, w, o, *_ in rows if o is None]; warn += [f'no sound begins at: {", ".join(miss)}'] if miss else []
    print('to look at: ' + ('; '.join(warn) if warn else 'nothing found by measuring'))
    print('Measured, not heard: let a person listen before calling it finished.')
    return dict(length=L, lufs=I, true_peak=tp, clicks=ck, gaps=gaps, seconds=secs, balance=sh.round(1).tolist(), cues=rows, warnings=warn)
