"""The sounds of the letter, each tied to a drawing, and the mix.  python score.py && python sound.py each"""

import numpy as np
from foley import SR, Bus, T_, at, bell, bp, boom, brook, chirp, clank, cloth, creak, grains, groan, leaves, lfo, lp, mix, modal, noise, norm, paper, pop, rumble, shape, slide, voice, whoosh, wind

near, air, room = Bus(), Bus("valley", 0.30), Bus("wood", 0.30)


def surf(d, s=0, every=4.2):
    """a small sea on a beach: each wave comes, breaks and runs back"""
    t = T_(d)
    u = (t / every + 0.37 * s) % 1
    e = np.where(u < 0.35, (u / 0.35) ** 2, (1 - (u - 0.35) / 0.65) ** 1.6)
    return noise(d, 200, 5200, -0.35) * (0.16 + e) + 0.5 * noise(d, 60, 400, -0.4)


def step(seed=0, hard=1.0):
    d = 0.11
    t = T_(d)
    return (noise(d, 120, 2200 * hard, -0.5) * np.exp(-t * 60) + 0.9 * np.sin(2 * np.pi * (95 + 9 * (seed % 3)) * t) * np.exp(-t * 48)) * np.minimum(1, t / 0.003)


def knock(f=420, d=0.16, seed=0):
    """wood on wood"""
    t = T_(d)
    return modal(noise(d, 200, 7000) * np.exp(-t * 700), np.array([f, f * 2.3, f * 3.9]), np.array([0.05, 0.03, 0.02]), np.array([1, 0.5, 0.3]))


def horn(d, f=110):
    """a ferry's horn, two notes at once"""
    t = T_(d)
    x = sum(np.tanh(1.6 * sum(np.sin(2 * np.pi * k * q * t * (1 + 0.0015 * np.sin(5 * t))) / k for k in range(1, 9))) for q in (f, f * 1.5))
    return lp(x, 900, 0.7) * np.minimum(1, t / 0.09) * np.minimum(1, (d - t) / 0.25)


def mew(seed=0, n=3):
    """a gull: long calls that fall"""
    r = np.random.default_rng(seed)
    o = np.zeros(int((0.36 * n + 0.35) * SR))
    for i in range(n):
        d = r.uniform(0.26, 0.36)
        k = r.uniform(0.94, 1.06)
        y = voice(d, ((0, 820 * k), (0.06, 1320 * k), (d * 0.6, 1160 * k), (d, 760 * k)), seed + i, 2.6)
        a = int(i * 0.34 * SR)
        o[a : a + len(y)] += y * (1 - 0.12 * i)
    return o


def engine(d, f0=44, f1=None, seed=0):
    t = T_(d)
    f = np.interp(t, (0, d), (f0, f1 or f0)) * (1 + 0.03 * (lfo(d, 3, seed) - 0.5))
    ph = np.cumsum(f) / SR
    return lp(np.tanh(2 * (2 * (ph % 1) - 1)) + 0.7 * np.sin(4 * np.pi * ph) + 0.35 * noise(d, 60, 900, -0.4), 420)


def freewheel(d, rate=17, seed=0):
    """the chain and the hub"""
    o = np.zeros(int(d * SR))
    for i in range(int(d * rate)):
        y = knock(2300 + 240 * (i % 3), 0.03, i)
        a = int((i + 0.12 * (i % 2)) / rate * SR)
        o[a : a + len(y)] += y[: len(o) - a]
    return o


def joint(seed=0):
    """two axles over the gap between two rails"""
    o = np.zeros(int(0.40 * SR))
    for a in (0, 0.13):
        y = boom(0.16, 150, 70, 0.9) + 0.35 * clank(1.4, 0.16, seed, 0.6)[: int(0.16 * SR)]
        o[int(a * SR) : int(a * SR) + len(y)] += y
    return o


def village():
    near.bed(0, at("a2"), lambda s: surf(4, s), -28, 0.3)
    air.add(at("a1", 4), mew(1, 3), -25, 0.5)
    for k in range(9):
        near.add(at("a1", 1 + k * 6), step(k), -29 + 0.25 * k, 0.7 - 0.13 * k)
    near.add(at("a1", 2), cloth(2.2, 9, 2, 0.6), -28, 0.6, -0.5)
    room.bed(at("a2"), at("a4"), lambda s: surf(6, s), -37, 0.3)
    room.add(at("a2", 12), knock(330) + 0, -20, 0.05)
    for f in (28, 32, 36):
        room.add(at("a2", f), grains(0.14, 420, 2200, 7000, (0.001, 0.003), None, f), -25, -0.1)
    room.add(at("a2", 50), step(1), -28, 0.0)
    room.add(at("a2", 58), step(2), -27, 0.1)
    room.add(at("a2", 70), cloth(0.6, 9, 21, 0.7), -25, 0.0)  # the ribbon comes off her neck
    room.add(at("a2", 87), knock(1250, 0.10, 5), -20, 0)  # its shell on the boards
    air.add(at("a2", 112), mew(5, 2), -33, -0.7)
    room.add(at("a3", 16), cloth(0.5, 9, 4, 0.5), -28, -0.1)
    room.add(at("a3", 30), paper(0.9, 3), -23, -0.1)
    room.add(at("a3", 44), knock(900, 0.08) , -24, -0.1)  # the shell on the bottom of the envelope
    for f in (60, 67, 74):
        room.add(at("a3", f), paper(0.22, f, 260), -24, -0.1)
    near.bed(at("a4"), at("b1"), lambda s: surf(8, s), -30, 0.3)
    for f in (4, 9, 14, 19):
        near.add(at("a4", f), step(f), -27, -0.4)
    near.add(at("a4", 42), paper(0.25, 7, 220), -24, 0)
    near.add(at("a4", 62), clank(0.9, 0.5, 2, 0.5), -21, 0.1)
    near.add(at("a4", 68), boom(0.22, 210, 110, 0.6), -19, 0.1)  # it lies on the others
    near.add(at("a4", 76), step(3), -29, 0)
    air.add(at("a4", 76), bell(2350, 0.9), -25, -0.8)  # somebody is coming
    air.add(at("a4", 83), bell(2350, 1.1), -22, -0.7)
    near.add(at("a5", 3), paper(0.35, 9), -24, 0)
    near.add(at("a5", 31), creak(0.3, 12, 26, 2.0, 3, 0.03), -27, 0)
    near.add(at("a5", 40), clank(0.7, 0.6, 5, 0.7), -21, 0)
    for f in (47, 55):
        near.add(at("a5", f), step(f), -27, 0.2)
    near.add(at("a5", 69), cloth(0.3, 9, 5, 0.9), -23, 0.4)


def road():
    near.bed(at("b1"), at("b2"), lambda s: surf(4, s) + 0.7 * wind(4, 420, s), -30, 0.2)
    near.add(at("b1", 0), freewheel(3.5), -29, 0)
    near.add(at("b1", 8), bell(2350, 0.9), -19, 0.15)
    near.add(at("b1", 13), bell(2350, 1.1), -18, 0.15)
    near.add(at("b1", 0), cloth(3.4, 11, 3, 0.45), -29, -0.3)
    air.add(at("b1", 50), chirp(3, 4), -27, 0.7)
    near.bed(at("b2"), at("b4"), lambda s: surf(5, s, 3.1), -28, 0.3)
    near.add(at("b2"), shape(engine(7.0, 31, None, 2), (0, 1), (2.5, 1), (2.9, 0.5), (7, 0.4)), -30, 0)
    air.add(at("b2", 30), mew(11, 3), -26, 0.6)
    near.add(at("b3", 6), cloth(0.75, 8, 6, 0.7), -24, 0.7, 0.3)
    near.add(at("b3", 24), knock(300), -25, 0.3)
    near.add(at("b3", 34), voice(0.16, ((0, 900), (0.16, 1250)), 3, 2.2), -23, 0.3)  # what is that?
    for f, v in ((48, -25), (58, -24), (69, -22)):
        near.add(at("b3", f), paper(0.26, f, 260), v, 0.1)
        near.add(at("b3", f), pop(260, 420, 0.07), v, 0.2)
    air.add(at("b3", 73), horn(1.15, 92), -15, -0.4)
    near.add(at("b3", 76), cloth(0.9, 11, 8, 0.8), -22, 0.3, 0.8)
    near.add(at("b3", 77), mew(21, 2), -21, 0.5, 0.9)
    near.add(at("b3", 79), paper(0.3, 5), -23, 0.1)
    near.add(at("b4"), shape(rumble(3.0, 40, 180, 3), (0, 0.5), (1.4, 1), (3, 0.7)), -26, -0.3, 0.3)
    for k in range(6):
        near.add(at("b4", 2 + 12 * k), joint(k), -25 + 0.4 * k, -0.4 + 0.15 * k)
    air.add(at("b4", 24), norm(voice(0.34, ((0, 740), (0.34, 735)), 1, 2.5)) + norm(voice(0.34, ((0, 932), (0.34, 925)), 2, 2.5)), -21, 0.2)
    air.add(at("b4", 36), norm(voice(0.7, ((0, 740), (0.7, 720)), 3, 2.5)) + norm(voice(0.7, ((0, 932), (0.7, 905)), 4, 2.5)), -20, 0.2)
    room.bed(at("b5"), at("b6"), lambda s: rumble(4, 45, 260, s) + 0.25 * noise(4, 200, 1400, -0.5), -30, 0.2)
    for k in range(8):
        room.add(at("b5", 2 + 12 * k), joint(k + 6), -27, 0.5 - 0.14 * k)
    near.add(at("b5", 42), shape(noise(0.95, 50, 1500, -0.35), (0, 0), (0.12, 1), (0.75, 0.85), (0.95, 0)), -18, 0)  # the tunnel
    near.add(at("b5", 42), boom(0.5, 120, 50, 0.4), -19, 0)
    near.add(at("b5", 60), whoosh(0.5, 2200, 1400, 260, 0.15, 0.8, 4), -21, 0.1)
    near.bed(at("b6"), at("c1"), lambda s: lp(noise(4, 60, 2400, -0.5), 900), -34, 0.3)  # the town
    near.add(at("b6"), shape(engine(3.0, 58, 40, 5), (0, 0.9), (1.9, 1), (2.5, 0.5), (3, 0.35)), -25, -0.2, 0.1)
    near.add(at("b6", 46), shape(bp(noise(0.55, 900, 5000), 2300, 6), (0, 0), (0.3, 1), (0.55, 0)), -29, 0.1)
    air.add(at("b6", 26), voice(0.16, ((0, 415), (0.16, 415)), 6, 3) , -27, 0.8)
    air.add(at("b6", 31), voice(0.24, ((0, 415), (0.24, 412)), 7, 3), -27, 0.8)
    for k in range(4):
        near.add(at("b6", 10 + 14 * k), pop(1900, 2100, 0.03), -29, 0.6 - 0.3 * k)  # the lamps


def home():
    room.bed(at("c1"), at("d1"), lambda s: lp(noise(4, 50, 700, -0.5), 320), -38, 0.3)
    for k, t in enumerate((0.0, 0.5, 1.0, 1.5, 2.0, 2.5)):
        room.add(at("c1", int(t * 24)), step(k, 1.6), -22 - 0.6 * k, -0.6 + 0.1 * k)
    for f in (68, 75, 92, 99):
        room.add(at("c1", f), step(f, 1.5), -26, 0.1)
    room.add(at("c1", 80), paper(0.4, 12), -21, 0.1)
    room.add(at("c1", 82), clank(1.5, 0.4, 7, 0.5), -25, 0.1)
    near.add(at("c2", 12), paper(0.5, 15, 320), -20, -0.1)  # he tears it open
    near.add(at("c2", 32), paper(0.4, 16), -24, -0.1)
    near.add(at("c2", 42), slide(0.5, 3), -23, -0.1)
    near.add(at("c2", 54), knock(1250, 0.14, 1) + 0.5 * knock(620, 0.14, 2), -15, -0.1)  # the shell on the boards
    near.add(at("c2", 60), knock(1400, 0.12, 3), -19, -0.1)
    near.add(at("c2", 63), knock(1500, 0.10, 4), -23, -0.1)
    near.add(at("c3", 2), cloth(0.4, 7, 9, 0.9), -27, 0.2)
    near.add(at("c3", 24), cloth(1.3, 6, 11, 0.45), -27, 0)
    near.add(at("c3", 58), knock(1250, 0.10, 5), -25, 0)
    near.add(at("c3", 62), pop(190, 150, 0.10), -23, 0)  # it is straight
    near.add(at("c3", 74), cloth(0.6, 6, 12, 0.5), -29, 0)
    air.add(at("c3", 112), surf(4.0, 1, 4.4), -30, 0)  # the sea comes into the room
    for f in (140, 156):
        near.add(at("c3", f), cloth(0.14, 9, f, 0.4), -27, -0.1)
    near.add(at("c3", 176), shape(noise(0.9, 500, 3200, -0.3), (0, 0), (0.35, 1), (0.45, 0.1), (0.6, 0.6), (0.9, 0)), -24, 0.1)  # a breath
    air.add(at("c4", 18), surf(3.0, 2, 3.0), -31, -0.6)


def back():
    near.bed(at("d1"), at("d1b"), lambda s: surf(4, s, 3.0) + 0.5 * wind(4, 420, s), -27, 0.2)
    air.add(at("d1", 2), horn(1.3, 92), -17, 0.5)
    near.add(at("d1"), cloth(2.4, 12, 14, 0.8), -25, 0.3)
    air.add(at("d1", 34), mew(31, 3), -23, -0.5)
    near.bed(at("d1b"), at("d2"), lambda s: surf(4, s), -28, 0.3)
    for k in range(4):
        near.add(at("d1b", 2 + 12 * k), step(k, 1.5), -25, 0.5)
    for k in range(8):
        near.add(at("d1b", 16 + 5 * k), step(k + 3), -28 + 0.6 * k, -0.8 + 0.08 * k)
    near.add(at("d1b", 43), boom(0.18, 200, 110, 0.5), -21, 0.3)  # down with the suitcase
    near.add(at("d1b"), cloth(2.3, 10, 15, 0.6), -28, 0.4)
    air.add(at("d1b", 30), mew(33, 2), -27, 0.1)
    room.bed(at("d2"), at("d2", 168), lambda s: surf(5, s), -34, 0.4)
    near.add(at("d2", 24), creak(0.35, 14, 30, 1.8, 11, 0.03), -24, -0.1)
    near.add(at("d2", 60), step(4), -23, -0.1)
    near.add(at("d2", 60), cloth(0.15, 9, 17, 0.5), -26, -0.1)
    near.add(at("d2", 96), step(5), -26, 0)
    near.add(at("d2", 100), cloth(0.45, 7, 18, 1.0), -22, 0.1)
    air.add(at("d2", 128), mew(41, 2), -31, -0.7)


village()
road()
home()
back()
if __name__ == "__main__":
    mix(
        [near, air, room],
        music=dict(pluck=1.1, bells=0.9, keys=1.1, wind=1.1, strings=1.15),
        duck=((0, 1), (27.9, 1), (28.4, 0.75), (29.4, 0.8), (29.8, 1), (34.6, 1), (34.9, 0.75), (35.7, 1), (46.9, 1), (47.15, 0.7), (47.9, 0.9), (48.5, 1)),
    )
