"""Water, drops, morning: placed to the picture, and the mix.  ./py score.py && ./py sound.py each"""

import numpy as np
from foley import *
from foley import T_, hp
import cuts

near, room_, out = Bus(), Bus("room", 0.5), Bus("valley", 0.30)
END = at("c04", 96)


def pour(d, seed=0):
    """a thin stream into wet coffee: small bubbles of one size, close together, and a soft hiss"""
    r = np.random.default_rng(seed)
    y = 0.10 * bp(noise(d + 0.3, 400, 7000, -0.5), 1500 + 900 * lfo(d + 0.3, 5, seed), 1.1)[: int((d + 0.3) * SR)]
    for t in np.cumsum(r.exponential(1 / 55, int(55 * d))):
        if t < d:
            i, q = int(t * SR), drip(r.uniform(620, 1900))[: int(0.10 * SR)]
            n = min(len(q), len(y) - i)
            y[i : i + n] += q[:n] * r.lognormal(-1.7, 0.6)
    return y[: int(d * SR)]


def drop(f=900):
    """one drop into a glass: the tick, the bubble that closes over it, and the glass that answers"""
    a, b = drip(f), bell(f * 2.9, 0.7)
    y = np.zeros(int(0.8 * SR))
    y[: int(0.004 * SR)] += 0.3 * np.hanning(int(0.004 * SR))
    y[int(0.018 * SR) : int(0.018 * SR) + len(a)] += a
    y[: len(b)] += 0.16 * b[: len(y)]
    return y


out.bed(0, END, lambda s: wind(END, 260, s), -35, 0.8)
near.bed(0.0, at("c02", 0), lambda s: hp(noise(2.5, 2500, 9000, -0.6), 2500) * (0.5 + 0.5 * lfo(2.5, 3, s)), -33, 0.5)  # the kettle still sings a little
out.add(at("c01", 26), chirp(2, 4), -27, 0.5)
w0, w1 = at("c02", cuts.C02.START + 2), at("c03", 4)
near.bed(w0, w1, lambda s: pour(w1 - w0, s), -19, 0.16)
near.add(at("c02", cuts.C02.START - 7), cloth(0.25, 5, 3, 0.8), -32, 0.5)
for i, h in enumerate(cuts.C02.DROPS[:-1]):
    room_.add(at("c02", min(h + 7, 71)), drop((1080, 1180, 1120)[i % 3]), -27 + 0.8 * i, -0.15)
for i, h in enumerate(cuts.C03.DROPS):
    room_.add(at("c03", h + cuts.C03.FALL), drop((640, 1060, 940, 820, 1060)[i]), -15.5, -0.1)
for t, k, l, p in ((6, 1, -26, 0.6), (30, 3, -25, -0.6), (62, 0, -27, 0.3), (74, 1, -28, 0.7)):
    out.add(at("c04", t), chirp(k, t), l, p)
if __name__ == "__main__":
    mix([near, room_, out], music=dict(keys=1.1, bells=1.1, wind=0.9, strings=0.95), duck=((0, 1), (5.3, 1), (5.6, 0.82), (7.9, 0.82), (8.2, 1)))
