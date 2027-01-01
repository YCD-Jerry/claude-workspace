"""The sounds of The Fox's Tail, placed to the picture, and the mix.  python score.py && python sound.py

What must be heard: the lamb's nose and hooves at the tails (c306, c403, c903 .. c906), and the first fleece that falls (c601)."""

import math

import numpy as np

from foley import SR, T_, Bus, at, boom, bp, chirp, cloth, creak, grains, groan, leaves, lfo, mix, noise, pop, roar, shape, slide, voice, whoosh, wind

near, air, far = Bus(), Bus("wood", 0.26), Bus("valley", 0.40)


# small makers -------------------------------------------------------------------------------------
def pad(*parts):
    """[(second, sound)] -> one sound"""
    n = max(int(t * SR) + len(y) for t, y in parts)
    o = np.zeros(n)
    for t, y in parts:
        o[int(t * SR) : int(t * SR) + len(y)] += y
    return o


def baa(d=0.55, f=460, seed=0, open_=1.0):
    """a bleat: a buzzing voice that shakes nine times a second"""
    t = T_(d)
    q = f * (1 + 0.10 * np.sin(np.pi * t / d) - 0.10 * t / d) * (1 + 0.035 * np.sin(2 * np.pi * 9.5 * t))
    p = 2 * np.pi * np.cumsum(q) / SR
    y = sum(np.sin(k * p + k) / k**0.8 for k in range(1, 12))
    y = bp(y, 950 * open_, 1.6) + 0.7 * bp(y, 2100 * open_, 2.2) + 0.25 * y
    return y * (0.62 + 0.38 * np.sin(2 * np.pi * 9.5 * t + 1)) * np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.12) + 0.05 * noise(d, 900, 5000)


def growl(d, f=62, seed=0, up=1.0, k=1.0):
    """down in the throat: torn pulses through two hollow places. f: the size of the beast, small is large"""
    t = T_(d)
    q = f * (0.9 + 0.25 * lfo(d, 2.2, seed)) * np.linspace(1, up, len(t))
    ph = np.cumsum(q) / SR
    saw = (2 * (ph % 1) - 1) + 0.6 * (2 * ((ph * 0.5 + 0.2) % 1) - 1)
    x = saw * (0.55 + 0.9 * lfo(d, 26, seed + 1)) + 0.5 * noise(d, 80, 2400, -0.4) * np.maximum(0, np.sin(2 * np.pi * ph)) ** 2
    y = bp(x, f * 5.2, 1.4) + 0.8 * bp(x, f * 11, 1.6) + 0.35 * bp(x, f * 24, 1.5) + 0.3 * x
    return np.tanh(y * 0.9 * k) * np.minimum(1, t / (0.12 * d)) * np.minimum(1, (d - t) / (0.25 * d))


def yelp(f=900, d=0.22, seed=0):
    return voice(d, ((0, f * 0.8), (d * 0.25, f * 1.35), (d, f * 0.55)), seed, 1.6)


def sniff(k=0):
    return shape(noise(0.12, 1400, 6000, -0.2), (0, 0), (0.05, 1), (0.12, 0))


def snore(size=1.0, seed=0, d=2.8):
    """in with a rattle, out with a sigh"""
    a = growl(0.95, 34 / size + 14, seed, 1.15, 0.8) * 0.8
    b = shape(noise(1.1, 200, 1500 / size + 300, -0.5), (0, 0), (0.3, 1), (1.1, 0)) * 0.5
    return pad((0, a), (1.15, b), (d - 0.02, np.zeros(400)))


def crunch(size=1.0, seed=0):
    """a foot in snow"""
    d = 0.13 + 0.07 * size
    a = grains(d, 700, 900 / size + 500, 6500, (0.002, 0.012), ((0, 0.4), (d * 0.3, 1), (d, 0.1)), seed)
    b = boom(0.16 + 0.1 * size, 130 / size, 60 / size, 0.05)
    return pad((0, a), (0.01, 0.35 * size * b))


def rustle(size=1.0, seed=0):
    """a foot in dry grass"""
    d = 0.16
    return shape(noise(d, 1500, 7500, -0.3), (0, 0), (0.03, 1), (d, 0)) * 0.5 + grains(d, 320, 1800, 8000, (0.001, 0.005), None, seed)[: int(d * SR)]


def chew(seed=0):
    d = 0.24
    return shape(grains(d, 260, 700, 4200, (0.002, 0.010), None, seed), (0, 0), (0.05, 1), (0.15, 0.7), (d, 0))


def fump(size=1.0, seed=0):
    """a fleece comes down in the snow"""
    d = 0.75
    a = shape(noise(d, 60, 900 / size + 300, -0.6), (0, 0), (0.02, 1), (0.14, 0.5), (d, 0))
    b = boom(0.6, 120 / size, 42 / size, 0.04)
    c = shape(grains(d, 260, 1500, 7000, (0.001, 0.006), None, seed), (0, 0.1), (0.05, 0.7), (d, 0))
    return pad((0, a * 0.9), (0, 0.9 * size**0.4 * b), (0.02, 0.35 * c))


def walk(bus, cut, a, b, every, size, level, pan=(0, 0), snow=True, seed=0):
    """footsteps from frame a to b of a cut"""
    n = max(1, int((b - a) / every))
    for i in range(n):
        f = a + i * every
        p = pan[0] + (pan[1] - pan[0]) * i / max(1, n - 1)
        bus.add(at(cut, f), (crunch if snow else rustle)(size, seed + i), level - (i % 2) * 1.5, max(-1, min(1, p)))


def blow(a, b, level, f=320, fade=0.6, bus=near):
    d = b - a
    bus.bed(a, b, lambda s: wind(d, f, s), level, fade)


# the film -------------------------------------------------------------------------------------------
def fold():  # 1
    blow(at("c101"), at("c102", 6), -29, 300)
    air.add(at("c101", 8), creak(1.4, 6, 16, 1.6, 2, 0.05), -31, 0.5)
    walk(near, "c101", 2, 78, 8, 0.4, -33, (-0.7, -0.4), False)
    blow(at("c102"), at("c107", 143), -35, 460, 0.8)
    air.add(at("c102", 40), creak(2.0, 5, 12, 1.2, 5, 0.06), -31, -0.4)
    walk(near, "c102", 2, 92, 8, 0.4, -34, (-0.4, 0.2), False, 10)
    for i, f in enumerate((8, 14, 20, 48, 54, 60, 108, 113, 130)):
        near.add(at("c102", f), sniff(i), -31, -0.3 + 0.06 * i)
    near.add(at("c103", 22), groan(0.95, 58, 88, 0.6, 3, 0.9), -21, -0.1)  # its belly speaks
    far.add(at("c103", 45), baa(0.5, 520, 1), -26, 0.6)
    far.add(at("c104", 16), baa(0.6, 500, 2), -26, 0.3)
    far.add(at("c104", 62), baa(0.7, 230, 3, 0.7), -29, 0.5)
    blow(at("c104"), at("c105"), -31, 340)
    near.add(at("c105", 16), slide(0.35, 2), -31, 0.1)
    near.add(at("c105", 32), pop(320, 140, 0.13), -24, 0.0)  # gulp
    c = "c106"
    near.add(at(c, 10), rustle(1, 4), -29, -0.2)
    near.add(at(c, 27), whoosh(0.5, 240, 1700, 400, 0.6, 0.9, 2), -24, -0.2, 0.1)
    near.add(at(c, 36), pop(500, 220, 0.06), -23, 0.1)  # it bites
    near.add(at(c, 37), cloth(0.5, 10, 5, 1.4), -22, 0.1)
    near.add(at(c, 44), fump(0.8, 3), -17, 0.1)  # down
    near.add(at(c, 49), cloth(0.7, 9, 6, 1.0), -23, 0.1)  # the fleece comes down over it
    near.add(at(c, 64), cloth(0.8, 9, 26, 0.5), -28, -0.1)  # a tail wags
    c = "c107"
    near.add(at(c, 0), cloth(1.0, 9, 7, 0.9), -25, 0)
    near.add(at(c, 26), pop(260, 900, 0.10), -19, 0.1)
    near.add(at(c, 33), cloth(0.5, 16, 8, 0.7), -23, 0.1)
    near.add(at(c, 46), rustle(1, 9), -29, 0)
    near.add(at(c, 85), slide(0.55, 5), -25, -0.4)
    near.add(at(c, 97), pop(700, 300, 0.07), -21, -0.4)


def flock():  # 2
    blow(at("c201"), at("c202", 14), -33, 320)
    blow(at("c202", 10), at("c301"), -39, 280)
    walk(near, "c201", 0, 80, 8, 0.4, -31, (-0.8, -0.3), False, 20)
    for i in range(6):
        air.add(at("c201", 8 + i * 14), chew(i), -32, 0.3 + 0.1 * (i % 4))
    near.add(at("c203", 26), voice(0.5, ((0, 1500), (0.5, 900)), 2, 0.3), -33, 0.2)  # a drop runs down
    near.add(at("c204", 12), whoosh(0.8, 120, 700, 160, 0.4, 0.8, 4), -24, 0.0)  # the big one breathes in
    c = "c205"
    near.add(at(c, 40), pad((0, grains(0.25, 500, 900, 6000, (0.002, 0.010), None, 3)), (0.02, 0.4 * noise(0.1, 800, 4000))), -21, 0.1)
    for i in range(6):
        near.add(at(c, 63 + i * 10), chew(30 + i), -23, 0.15)
    for i, f in enumerate((12, 16, 19, 26)):
        air.add(at("c206", f), grains(0.25, 420, 800, 5000, (0.002, 0.010), None, 40 + i), -26, (0, 0.6, -0.6, 0.4)[i])
    for i in range(5):
        air.add(at("c206", 34 + i * 8), chew(50 + i), -29, (0, 0.6, -0.6, 0.4, 0)[i])
    c = "c207"
    near.add(at(c, 14), growl(0.3, 150, 4, 1.4, 0.7), -27, -0.2)
    near.add(at(c, 22), pad((0, pop(700, 240, 0.07)), (0.0, shape(noise(0.16, 900, 6000), (0, 0), (0.02, 1), (0.16, 0)))), -19, -0.4)
    near.add(at(c, 34), shape(noise(0.5, 500, 3000, -0.4), (0, 0), (0.1, 1), (0.2, 0.2), (0.32, 0.9), (0.5, 0)), -28, -0.3)
    near.add(at(c, 74), whoosh(0.28, 500, 2600, 700, 0.6, 1.0, 5), -27, 0)  # it catches its breath
    near.add(at(c, 86), baa(0.34, 560, 5), -24, 0.35)


def night():  # 3
    blow(at("c301"), at("c306"), -38, 240, 1.0)
    for i, (t, z) in enumerate(((0.2, 1.0), (1.4, 0.55), (3.2, 1.0), (4.6, 0.5), (6.2, 0.95))):
        air.add(at("c301") + t, snore(z, i), -30, (0.3, -0.2, 0.3, 0.7, 0.3)[i])
    walk(near, "c302", 4, 44, 9, 0.35, -33, (-0.5, -0.2), False, 60)
    near.add(at("c302", 40), cloth(0.25, 14, 3, 0.4), -30, 0.4)  # an ear
    walk(near, "c302", 67, 95, 9, 0.35, -33, (-0.1, 0.0), False, 70)
    c = "c303"
    near.add(at(c, 22), shape(noise(2.6, 250, 1500, -0.5), (0, 0), (1.2, 0.8), (2.3, 1), (2.6, 0)), -27, -0.2)
    near.add(at(c, 93), cloth(0.5, 6, 9, 0.8), -22, 0.1)  # and somebody leans on it
    near.add(at(c, 104), voice(0.7, ((0, 480), (0.3, 520), (0.7, 380)), 4, 0.5), -27, 0.2)
    near.add(at(c, 166), pop(300, 170, 0.09), -28, 0)
    near.add(at(c, 187), pop(300, 140, 0.12), -26, 0)
    near.add(at("c304", 38), shape(noise(0.9, 200, 1400, -0.5), (0, 0), (0.2, 1), (0.9, 0)), -25, 0)
    near.add(at("c304", 66), cloth(0.6, 7, 11, 0.9), -27, 0)
    c = "c305"
    near.add(at(c, 0), snore(0.42, 9), -29, 0.4)
    near.add(at(c, 24), pad((0, slide(0.6, 3)), (0.15, grains(0.6, 260, 1500, 7000, (0.001, 0.006), None, 5))), -24, -0.2, -0.4)
    near.add(at(c, 50), pad((0, slide(0.9, 4)), (0.1, grains(0.9, 260, 1500, 7000, (0.001, 0.006), None, 6))), -23, -0.3, -0.6)
    near.add(at(c, 70), snore(0.42, 10), -30, 0.4)
    c = "c306"
    blow(at(c), at("c401"), -34, 300)
    far.add(at(c, 6), chirp(1, 3), -31, -0.6)
    near.add(at(c, 30), pad((0, whoosh(0.3, 500, 3000, 800, 0.6, 1.0, 6)), (0.02, cloth(0.4, 14, 12, 0.8))), -21, 0.2)
    near.add(at(c, 49), cloth(0.35, 13, 13, 0.7), -23, 0.1)
    near.add(at(c, 84), shape(noise(0.8, 250, 1700, -0.5), (0, 0), (0.15, 1), (0.8, 0)), -24, 0.1)
    walk(air, c, 34, 112, 11, 0.3, -30, (-0.5, -0.95), False, 80)
    far.add(at(c, 104), chirp(2, 5), -32, 0.5)


def days():  # 4
    blow(at("c401"), at("c402"), -36, 300)
    walk(near, "c401", 2, 66, 8, 0.42, -28, (-0.4, 0.3))
    walk(near, "c401", 4, 82, 6, 0.28, -31, (-0.9, 0.1), True, 30)
    near.add(at("c401", 82), pad((0, boom(0.2, 170, 90, 0.05)), (0, cloth(0.2, 12, 3, 0.8))), -20, 0.2)
    near.add(at("c401", 88), baa(0.24, 600, 7), -25, 0.1)
    blow(at("c402"), at("c403"), -36, 240)
    near.add(at("c402", 10), shape(noise(1.2, 250, 1500, -0.5), (0, 0), (0.6, 1), (1.2, 0)), -29, -0.1)
    near.add(at("c402", 48), shape(noise(0.8, 200, 1300, -0.5), (0, 0), (0.15, 1), (0.8, 0)), -25, 0)
    near.add(at("c403", 18), cloth(0.35, 12, 14, 0.7), -26, 0.2)
    walk(air, "c403", 4, 60, 11, 0.3, -28, (-0.5, -0.9), True, 90)
    near.add(at("c403", 48), voice(0.75, ((0, 420), (0.25, 640), (0.75, 260)), 6, 0.7), -27, 0.3)  # a yawn
    c = "c404"
    blow(at(c), at("c406"), -36, 300)
    for i, f in enumerate(range(12, 74, 6)):
        near.add(at(c, f), pad((0, crunch(0.6, 100 + i)), (0.03, 0.5 * grains(0.2, 400, 1200, 7000, (0.001, 0.007), None, i))), -24 - (i % 2), -0.1)
    walk(near, c, 91, 107, 5, 0.42, -27, (-0.2, -0.4), True, 44)
    walk(near, c, 100, 124, 6, 0.28, -29, (0.8, 0.35), True, 40)
    for i in range(4):
        near.add(at(c, 128 + i * 7), chew(70 + i), -27, 0.35)
    c = "c405"
    near.add(at(c, 48), grains(0.12, 400, 1500, 7000, (0.001, 0.006), None, 2), -26, 0)
    for i in range(5):
        near.add(at(c, 63 + i * 9), chew(80 + i), -25, -0.2)
    near.add(at(c, 109), pop(320, 140, 0.13), -23, -0.2)
    near.add(at(c, 118), baa(0.30, 580, 8), -26, 0.35)
    c = "c406"
    blow(at(c), at("c407"), -34, 380)
    walk(near, c, 2, 40, 8, 0.42, -28, (-0.8, -0.3), True, 50)
    for i, f in enumerate((50, 55, 60, 65)):
        near.add(at(c, f), sniff(i), -26, -0.1)
    air.add(at(c, 92), voice(0.5, ((0, 150), (0.5, 170)), 3, 0.6), -29, 0.4)  # "lovely weather"
    c = "c407"
    blow(at(c), at("c501", 6), -30, 330)
    near.add(at(c, 20), snore(0.35, 12, 2.0), -31, 0.3)
    near.add(at(c, 60), whoosh(0.3, 400, 2400, 700, 0.6, 1.0, 7), -25, 0)


def wolves():  # 5
    blow(at("c501"), at("c505", 60), -27, 420, 0.8)
    far.add(at("c501", 10), voice(3.2, ((0, 240), (0.5, 420), (2.0, 455), (3.2, 270)), 5, 0.9), -21, 0.4)
    far.add(at("c501", 58), voice(2.4, ((0, 300), (0.4, 540), (1.5, 560), (2.4, 330)), 6, 0.8), -25, 0.7)
    air.add(at("c502", 6), baa(0.4, 520, 9), -25, 0)
    walk(air, "c502", 1, 30, 4, 0.8, -28, (-0.5, 0.4), True, 60)
    near.add(at("c502", 40), growl(1.8, 46, 6, 0.9), -27, 0.8)
    walk(near, "c503", 2, 92, 9, 1.0, -25, (0.5, 0.0), True, 70)
    near.add(at("c503", 38), growl(2.4, 42, 7, 1.1), -20, 0.2)
    near.add(at("c504", 28), whoosh(0.35, 400, 2000, 600, 0.6, 1.0, 8), -29, 0)
    near.add(at("c504", 82), shape(noise(1.1, 200, 1300, -0.5), (0, 0), (0.45, 1), (0.6, 0.3), (1.1, 0)), -24, 0)
    c = "c505"
    walk(near, c, 2, 84, 8, 0.42, -26, (-0.5, -0.15), True, 80)
    blow(at(c, 56), at("c506"), -32, 280, 0.5)
    near.add(at(c, 58), slide(0.45, 8), -25, -0.3)
    near.add(at(c, 72), fump(0.6, 11), -20, -0.35)
    near.add(at(c, 108), growl(1.3, 44, 8, 0.8), -28, 0.6)
    c = "c506"
    blow(at(c), at("c510"), -28, 460, 0.4)
    near.add(at(c, 12), growl(1.0, 128, 9, 1.3), -19, -0.1)
    near.add(at(c, 32), pad((0, growl(0.7, 150, 10, 1.2)), (0.02, 0.8 * yelp(620, 0.24, 2))), -18, 0)
    near.add(at(c, 50), pad((0, growl(0.8, 150, 11, 1.3)), (0.02, 0.8 * yelp(700, 0.24, 3))), -18, 0)
    c = "c507"
    near.add(at(c, 8), whoosh(0.55, 160, 1300, 300, 0.75, 0.9, 9), -19, 0.4, -0.1)
    near.add(at(c, 12), growl(0.5, 44, 12, 1.5), -18, 0.3)
    near.add(at(c, 18), boom(0.6, 130, 45, 0.7), -13, 0)
    near.add(at(c, 19), yelp(1000, 0.26, 4), -19, -0.2)
    near.add(at(c, 31), pad((0, fump(0.8, 12)), (0.02, grains(0.7, 500, 1200, 7000, (0.001, 0.009), ((0, 1), (0.7, 0)), 13))), -17, -0.6)
    c = "c508"
    for i in range(5):
        near.add(at(c, 6 + i * 13), shape(noise(0.32, 500, 2600, -0.3), (0, 0), (0.12, 1), (0.32, 0)), -26 + i // 3, 0)
    near.add(at(c, 30), crunch(0.4, 3), -25, 0)
    near.add(at(c, 52), crunch(0.4, 4), -25, 0)
    near.add(at(c, 70), pad((0, cloth(0.8, 18, 15, 0.6)), (0.05, grains(0.7, 200, 2000, 8000, (0.001, 0.005), None, 14))), -23, 0)
    near.add(at(c, 92), growl(0.6, 140, 13, 1.2), -20, 0)
    c = "c509"
    near.add(at(c, 6), whoosh(0.45, 160, 1300, 300, 0.75, 0.9, 10), -20, 0.4, 0)
    near.add(at(c, 14), boom(0.6, 125, 42, 0.7), -13, 0)
    near.add(at(c, 15), yelp(900, 0.24, 5), -20, 0)
    near.add(at(c, 24), pad((0, fump(0.8, 15)), (0.02, grains(0.6, 500, 1200, 7000, (0.001, 0.009), ((0, 1), (0.6, 0)), 16))), -18, -0.1)
    c = "c510"
    blow(at(c), at("c601", 20), -31, 300, 0.6)
    near.add(at(c, 10), growl(1.8, 40, 14, 0.9), -25, 0.6)
    for i in range(5):
        near.add(at(c, 14 + i * 18), shape(noise(0.42, 450, 2300, -0.3), (0, 0), (0.15, 1), (0.42, 0)), -25, -0.1)
    near.add(at(c, 52), crunch(0.4, 5), -24, 0)
    near.add(at(c, 74), crunch(0.5, 6), -23, 0)  # the leg gives way
    near.add(at(c, 100), crunch(0.4, 7), -24, 0)
    near.add(at(c, 106), growl(1.4, 36, 15, 1.2), -20, 0.35)  # nose to nose


def fleeces():  # 6, 7
    blow(at("c601"), at("c701"), -37, 260, 0.5)
    for c, f, d, big, dB, pan in (("c601", 8, 0.75, 1.1, -21, 0.0), ("c602", 0, 0.4, 0.8, -25, 0.6), ("c602", 15, 0.6, 0.6, -24, 0.1), ("c602", 53, 0.5, 1.8, -20, 0)):
        near.add(at(c, f), pad((0, slide(d, 40 + f)), (0.05, cloth(d, 8, 40 + f, big))), dB, pan)  # it slides off over a back
    near.add(at("c601", 28), fump(1.0, 21), -15, -0.3)  # the sound this film turns on
    near.add(at("c601", 60), pad((0, fump(0.8, 27)), (0, crunch(1.2, 8))), -19, 0.4)  # a paw on what it was
    near.add(at("c602", 11), fump(0.75, 22), -18, 0.5)
    near.add(at("c602", 33), fump(0.6, 23), -18, 0.1)
    near.add(at("c602", 63), pad((0, fump(1.9, 24)), (0, boom(1.6, 70, 26, 0.2))), -13, 0)
    near.add(at("c602", 90), pad((0, crunch(2.2, 9)), (0, boom(0.9, 66, 28, 0.25))), -15, 0.1)
    # something breathes, a long way up
    air.add(at("c603", 10), growl(2.6, 30, 16, 1.0), -21, -0.2)
    air.add(at("c603", 72), growl(1.8, 28, 17, 1.6, 1.3), -17, -0.1)
    near.add(at("c603", 84), voice(0.8, ((0, 520), (0.3, 640), (0.8, 380)), 7, 0.9), -23, 0.2)
    near.add(at("c603", 100), voice(0.6, ((0, 600), (0.2, 700), (0.6, 420)), 8, 0.9), -24, 0.5)
    for i in range(16):
        near.add(at("c604", 2 + i * 3.2), crunch(1.0, 40 + i), -21 - i * 0.8, min(1, -0.3 + i * 0.09))
    for f, q in ((4, 700), (18, 620), (30, 780)):
        near.add(at("c604", f), yelp(q, 0.26, f), -22, min(1, f / 40))
    near.add(at("c604", 36), sniff(3), -18, -0.6)  # from it?
    c = "c701"
    blow(at(c), at("c801"), -36, 260, 0.5)
    near.add(at(c, 6), pad((0, yelp(760, 0.18, 6)), (0.26, yelp(900, 0.20, 7))), -20, 0)
    near.add(at(c, 34), shape(pad((0, noise(1.7, 90, 900, -0.7)), (0, 0.6 * growl(1.7, 27, 18, 0.9))), (0, 0), (0.6, 1), (1.7, 0)), -18, -0.3, 0)
    c = "c702"
    near.add(at(c, 0), growl(2.2, 60, 19, 1.3), -21, -0.7)
    near.add(at(c, 4), growl(2.0, 105, 20, 1.2), -24, 0.7)
    r = pad((0, growl(3.0, 36, 21, 0.8, 2.4)), (0, 0.7 * roar(3.0, 3, 1.2)), (0.05, 0.35 * voice(2.7, ((0, 95), (0.5, 190), (1.8, 170), (2.7, 80)), 9, 2.0)))
    air.add(at(c, 50), shape(r, (0, 0), (0.18, 1), (1.9, 0.85), (3.0, 0)), -13, 0.1)
    # oh
    c = "c703"
    blow(at(c), at("c801"), -34, 260, 0.5)
    for f, q, p, k in ((27, 250, 0.7, 0), (59, 330, 0.5, 1), (91, 170, -0.5, 2), (124, 85, -0.1, 3)):
        near.add(at(c, f), voice(0.34, ((0, q), (0.12, q * 1.12), (0.34, q * 1.5)), k + 10, 1.4), -21, p)
        near.add(at(c, f + 1), crunch(0.5 + 0.5 * k, 60 + k), -25, p)
    near.add(at(c, 146), pop(200, 90, 0.18), -21, 0)  # a very large gulp


def going():  # 8
    blow(at("c801"), at("c901"), -40, 240, 1.0)
    for f, p in ((16, 0.1), (24, -0.6), (30, 0.7), (38, 0.5)):
        near.add(at("c801", f), crunch(0.8, f), -29, p)
    walk(near, "c801", 2, 90, 10, 0.42, -27, (0.15, -0.45), True, 92)  # it slinks by behind the lamb
    near.add(at("c801", 60), baa(0.36, 540, 11), -24, 0)
    walk(near, "c802", 40, 84, 11, 0.42, -26, (0, -0.4), True, 90)
    walk(near, "c802", 68, 106, 9, 0.28, -30, (0.6, 0.4), True, 95)
    walk(near, "c803", 4, 54, 9, 0.28, -27, (0.8, 0.3), True, 97)
    near.add(at("c803", 60), cloth(0.6, 5, 17, 0.8), -21, 0.1)
    near.add(at("c803", 124), shape(noise(1.5, 180, 1200, -0.5), (0, 0), (0.3, 1), (1.5, 0)), -25, -0.1)


def tail():  # 9
    blow(at("c901"), at("c1001"), -41, 240, 1.0)
    for i, (t, k, p) in enumerate(((1.0, 0, -0.7), (4.2, 2, 0.6), (8.8, 1, -0.5), (15.3, 0, 0.8), (22.0, 2, -0.8), (37.0, 1, 0.7))):
        far.add(at("c901") + t, chirp(k, 20 + i), -30, p)
    for i, (t, z, p) in enumerate(((0.3, 1.1, 0.3), (1.7, 0.75, -0.6), (3.4, 1.1, 0.3), (5.0, 0.4, 0.6), (6.6, 1.0, 0.3))):
        air.add(at("c901") + t, snore(z, 30 + i), -28, p)
    walk(near, "c902", 6, 80, 12, 0.28, -28, (0.9, 0.3), True, 110)
    c = "c903"
    walk(near, c, 2, 38, 9, 0.28, -27, (-0.8, -0.4), True, 120)
    near.add(at(c, 8), snore(1.2, 40), -25, 0.3)
    near.add(at(c, 44), pad((0, boom(0.22, 140, 74, 0.05)), (0, cloth(0.18, 12, 44, 0.6))), -21, -0.2)  # its forefeet on that large nose
    near.add(at(c, 50), pad((0, cloth(0.35, 7, 21, 1.1)), (0, slide(0.4, 9))), -19, 0)
    near.add(at(c, 71), pad((0, cloth(0.45, 7, 22, 1.2)), (0, slide(0.5, 10))), -18, 0.05)
    near.add(at(c, 95), crunch(0.4, 45), -27, -0.2)  # down again
    near.add(at(c, 86), snore(1.2, 41), -26, 0.3)
    c = "c904"
    near.add(at(c, 30), pad((0, cloth(0.3, 8, 23, 0.8)), (0, slide(0.4, 11))), -20, -0.3)
    near.add(at(c, 46), pad((0, cloth(0.35, 8, 24, 0.8)), (0, slide(0.4, 12))), -20, -0.3)
    walk(near, c, 62, 94, 8, 0.28, -27, (-0.2, 0.3), True, 130)
    near.add(at(c, 100), pad((0, cloth(0.45, 8, 25, 0.7)), (0, slide(0.4, 13))), -20, 0.4)
    near.add(at(c, 124), snore(0.6, 42), -28, 0.5)
    near.add(at("c905", 25), whoosh(0.35, 500, 2200, 700, 0.6, 1.0, 11), -27, 0)
    walk(near, "c905", 56, 94, 10, 0.28, -26, (0.9, 0.6), True, 140)
    c = "c906"
    walk(near, c, 2, 50, 9, 0.28, -26, (-0.95, -0.6), True, 150)
    for f, k in ((66, 26), (86, 27), (106, 28)):
        near.add(at(c, f), pad((0, cloth(0.35, 7, k, 0.8)), (0, slide(0.45, k))), -18, -0.35)
    for f in (134, 146):
        near.add(at(c, f), pad((0, boom(0.22, 150, 80, 0.04)), (0, cloth(0.15, 14, f, 0.8))), -17, -0.25)  # pat, pat
    near.add(at(c, 148), shape(noise(0.45, 500, 2600, -0.4), (0, 0), (0.35, 1), (0.45, 0)), -30, 0.35)  # it had held its breath
    near.add(at(c, 161), shape(noise(0.9, 260, 1500, -0.6), (0, 0), (0.12, 1), (0.9, 0)), -25, 0.35)
    c = "c907"
    walk(near, c, 14, 36, 7, 0.28, -27, (-0.6, -0.5), True, 160)
    near.add(at(c, 42), pad((0, cloth(0.6, 6, 29, 0.9)), (0.2, fump(0.5, 30) * 0.4)), -21, -0.2)
    near.add(at(c, 84), voice(0.8, ((0, 460), (0.3, 500), (0.8, 340)), 12, 0.5), -26, -0.2)
    near.add(at(c, 116), snore(0.36, 43, 2.2), -31, -0.2)


def away():  # 10
    c = "c1001"
    blow(at(c), at(c, 335), -33, 320, 1.0)
    for i, (t, k, p) in enumerate(((0.8, 1, -0.7), (3.4, 0, 0.6), (6.4, 2, -0.4), (9.6, 1, 0.7))):
        far.add(at(c) + t, chirp(k, 50 + i), -30, p)
    for i in range(38):
        far.add(at(c, 3 + i * 8), crunch((1.6, 0.6, 1.0, 0.4)[i % 4], 200 + i), -33, -0.3 + 0.015 * i)
    far.add(at(c, 200), baa(0.4, 540, 13), -28, -0.2)
    air.add(at(c, 268), pad((0, cloth(0.3, 9, 31, 0.7)), (0, slide(0.35, 14))), -21, -0.1)


for part in (fold, flock, night, days, wolves, fleeces, going, tail, away):
    part()
if __name__ == "__main__":
    d = lambda c, f=0: at(c, f)
    # the music makes room where a sound has to be heard
    duck = [(0, 1), (d("c601", 14), 1), (d("c601", 24), 0.45), (d("c601", 50), 0.6), (d("c602", 58), 0.8), (d("c603", 10), 1), (d("c702", 44), 0.9), (d("c703", 0), 1)]
    duck += [(d("c906", 56), 1), (d("c906", 66), 0.86), (d("c906", 160), 0.86), (d("c906", 190), 1)]
    mix([near, air, far], music=dict(pluck=1.2, wind=1.15, strings=1.05, low=1.0), duck=tuple(duck))
