"""The sounds, placed to the picture, and the mix.  ./py score.py && ./py sound.py each"""

import numpy as np
from foley import Bus, at, bp, brook, chirp, clank, drip, grains, hp, leaves, lfo, lp, mix, modal, noise, norm, shape, wind, SR, T_

near, air = Bus("room", 0.22), Bus("wood", 0.34)


def simmer(d, s):
    """hot water that has just stopped boiling: a low breath and small ticks"""
    return 0.5 * bp(noise(d, 200, 6000, -0.4), 900 + 300 * lfo(d, 1.5, s), 0.7) + 0.25 * grains(d, 14, 900, 3000, (0.004, 0.012), seed=s)


def steam(d, s):
    return hp(noise(d, 2500, 11000, -0.5), 2500) * (0.35 + 0.65 * lfo(d, 1.2, s))


def pouring(d, s=3):
    """a thin stream into wet coffee: soft, round, full of small bubbles; its pitch climbs as the dripper fills"""
    t = T_(d)
    f = 620 + 420 * t / d + 160 * lfo(d, 7, s)
    a = bp(noise(d, 250, 7000, -0.35), f, 2.6) * (0.55 + 0.6 * lfo(d, 11, s + 1))
    b = brook(d, s)[: len(t)]
    c = bp(noise(d, 1800, 9000, -0.3), 3600 + 900 * lfo(d, 5, s + 2), 1.0) * (0.3 + 0.4 * lfo(d, 9, s + 3))
    return shape(0.9 * norm(a) + 0.9 * norm(b) + 0.22 * norm(c), (0, 0), (0.07, 1), (d - 0.12, 1), (d, 0))


def plip(f, s=0):
    """a drop into a glass half full: a bubble that rings upward, and the glass answers"""
    n = int(0.9 * SR)
    y = np.zeros(n)
    q = drip(f)
    y[: len(q)] += q
    q = drip(f * 1.42) * 0.45
    k = int(0.075 * SR)
    y[k : k + len(q)] += q
    x = np.zeros(n)
    x[:40] = np.hanning(40)
    return y + 0.16 * norm(modal(x, [1870 + 30 * s, 3110, 4730], [0.30, 0.18, 0.10], [1, 0.5, 0.25]))


def dark():
    near.bed(0, at("c02", 6), lambda s: simmer(2.8, s), -33, 0.5)
    near.bed(at("c01", 4), at("c01", 58), lambda s: steam(2.4, s), -36, 0.7)
    air.bed(0, at("c03", 0), lambda s: wind(5.6, 260, s), -38, 0.8)
    air.add(at("c01", 34), chirp(2, 4), -32, -0.7)  # the first bird, far away


def water():
    near.add(at("c02", 2), clank(2.6, 0.5, 3, 0.4), -33, 0.35)  # the lid moves as the kettle tips
    for i, f in enumerate((39, 47, 54, 60, 66, 72)):
        near.add(at("c02", f), drip(1500 + 130 * (i * 3 % 4)), -27, -0.25)  # the first drops on bare glass
    near.add(at("c02", 15), pouring((72 - 15) / 24 + 0.10), -19, -0.15)


def drops():
    near.bed(at("c03", 0), at("c03", 58), lambda s: lp(noise(2.5, 60, 900, -0.5), 500), -42, 0.5)
    for i, (f, p) in enumerate(((12, 900), (30, 1010), (42, 940), (54, 1120))):
        near.add(at("c03", f), plip(p, i), -19, -0.05)
        near.add(at("c03", min(f + 7, 60)), drip(p * 1.7), -30, 0.1)  # the bead falls back


def sun():
    air.bed(at("c04", 0), at("c04", 108), lambda s: wind(4.6, 330, s) + 0.5 * leaves(4.6, s), -33, 0.8)
    air.add(at("c04", 8), chirp(1, 2), -26, -0.6)
    air.add(at("c04", 27), chirp(3, 5), -27, 0.6)
    air.add(at("c04", 62), chirp(0, 9), -28, -0.2)
    near.bed(at("c04", 4), at("c04", 100), lambda s: steam(4.1, s), -39, 0.9)


dark()
water()
drops()
sun()
if __name__ == "__main__":
    mix([near, air], music=dict(keys=1.1, pluck=0.9, strings=0.62, wind=0.7), duck=((0, 1), (at("c02", 10), 1), (at("c02", 20), 0.72), (at("c03", 55), 0.78), (at("c04", 4), 0.82)))
