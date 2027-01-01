"""4 日复一日: snow comes. Eating it turns into feeding it. Every night a mouth stays open over the lamb, every night a little shorter."""

from cuts_0 import *
from cuts_b import Tail, Two, in_mouth


class Snowed(Scene):
    PIC, SUN, SNOWY, SKYLINE = "snowday", SNOW, True, 600
    AIR = (-0.8, 0.3, 0)
    SINK, DARK = 9, 0.42


def row(n, x0, x1, y=0.0, dy=0.05):
    """places of footprints: a line of pairs"""
    return [(x0 + (x1 - x0) * i / (n - 1), y + dy * (1 if i % 2 else -1)) for i in range(n)]


def dug(a, x, y, g, f, z=1.0):
    """bare ground with yellow grass in the snow. g: how much of it is free, 0..1; z: how large"""
    if g <= 0:
        return a
    u = (X_ - x) / (150 * g + 20) / z
    v = (Y_ - y + 2) / (34 * g + 6) / z
    q = u * u + v * v + 0.22 * np.sin(np.arctan2(v, u) * 7 + 1) + 0.10 * np.sin(np.arctan2(v, u) * 17)
    m = sm(1.05, 0.90, q).astype(np.float32)
    rim = (sm(1.5, 1.05, q) * (1 - m)).astype(np.float32)
    a = a * (1 + 0.05 * rim[..., None])
    a = over(a, np.float32([0.46, 0.38, 0.30]) * (0.85 + 0.3 * field(30, 14, 5)[..., None]), m)
    P = []
    r = np.random.default_rng(4)
    for i in range(70):
        k = r.uniform(-1, 1)
        if abs(k) > g:
            continue
        bx, by = x + k * 128 * z, y + r.uniform(-16, 20) * (1 - k * k * 0.6) * z
        h = r.uniform(26, 58) * min(1.0, g * 1.4) * z
        l = (r.normal() * 14 + 5 * math.sin(f / 9 + i)) * z
        P.append((np.array([[bx, by], [bx + l * 0.3, by - h * 0.55], [bx + l, by - h]]), 6.0 * z, 1.0, i % 3))
    for c, tone in enumerate(((0.80, 0.66, 0.36), (0.70, 0.55, 0.28), (0.90, 0.78, 0.48))):
        a = over(a, np.float32(tone), fx.strokes([(p, w, o) for p, w, o, k in P if k == c]))
    return a


@cut("c401", 120)
class C401(Snowed):
    """wherever the fox goes, somebody steps in its footprints"""

    AT, M, DOWN = (960, 900), 520, 7
    WHO = (kid, lamb)
    ROWS = (("lamb", ("lamb",), 0.0), ("kid", ("kid",), 0.0))
    STOP, HIT, LOOK_ = 66, 82, 92

    def play(s, f):
        t = f / 24
        p = gait(t, "walk", 0.42, heading=90, stop=s.STOP / 24, to=(0.72, 0, 0))
        q = gait(t, "trot", 0.31, speed=0.86, heading=90, stop=s.HIT / 24, to=(0.13, 0, 0))
        q = add(q, z=0.03 * abs(math.sin(t * 9)) * (f < s.HIT - 6), neck=(16, 0, 0), head=(8, 0, 0))
        bump = path([(0, [0]), (s.HIT, [0]), (s.HIT + 3, [1]), (s.HIT + 12, [0]), (120, [0])], f)[0]
        q = add(q, neck=(-18 * bump, 0, 0), head=(-14 * bump, 0, 0), at=(-0.03 * bump, 0, 0))
        q = add(q, head=(-10 * ease((f - s.LOOK_) / 8), 0, 0))
        round_ = path([(0, [0]), (s.LOOK_ - 6, [0]), (s.LOOK_ + 3, [1]), (120, [1])], f)[0]
        p = add(p, neck=(8 * round_, 0, -52 * round_), head=(14 * round_, 0, -78 * round_), at=(0.05 * bump, 0, 0))
        return dict(kid=worn(p, brow=0.4 * float(round_), eyes=blink(f, s.LOOK_ + 16) * (1 - 0.35 * float(round_)), flop=0.6 * float(bump)), lamb=q)

    def under(s, a, f):
        P = []
        v = 0.42 * 1.30  # how fast it walks, about
        for x, y in row(26, -2.2, 0.80):
            px, py = s.xy(x, y)
            P.append((px, py - 5, 1.0, s.STOP - (0.72 + 0.13 - x) / 0.55 * 24))
        return tracks(a, P, 13, f)

    def over(s, a, f):
        return flakes(a, f, n=70, op=0.7)


@cut("c402", 96)
class C402(Two):
    """another night. The same mouth, the same lamb, and it is not even trying"""

    PIC, SHADE, SNOWY, LOOK, SKYLINE = "treedawn", DUSK, True, (900, 760, 2.0), 600

    def play(s, f):
        o = path([(-24, [0]), (6, [0]), (22, [0.75]), (34, [0.75]), (48, [0]), (96, [0])], f)[0]
        rest = ease((f - 54) / 24)
        k = s.fox(float(0.8 * o))
        k = add(k, neck=(30 * rest, 0, 0), head=(-14 * rest, 0, 0), z=-0.11 * rest)
        eyes = path([(0, [1]), (56, [1]), (68, [0]), (96, [0])], f)[0]
        return dict(kid=worn(k, jaw=float(o), brow=0.6 * float(o) - 0.6 * float(rest), eyes=float(eyes)), lamb=s.lean(ease((f - 58) / 16), f), **s.far())

    def over(s, a, f):
        return flakes(a, f, n=120, op=0.6)


@cut("c403", 72)
class C403(Tail):
    """another morning. Not slipped out this time either. And there goes the lamb"""

    PIC, SUN, SNOWY, LOOK = "treedawn", DAWN, True, (1010, 700, 1.6)
    WHO = (kid, lamb, big, low)
    ROWS = (("far", ("big", "low"), 2.2, 60), ("lamb", ("lamb",), 1.05), ("kid", ("kid",), -0.07))

    def play(s, f):
        up = ease((f - 8) / 9)
        a, b = asleep(s.sleeper(), f), dict(stay("lie", 0, 0, 82), **s.LYING)
        p = {k: (lerp(a[k], b[k], up) if k != "legs" else 4) for k in b if k in a}
        back = path([(0, [0]), (16, [0]), (24, [1]), (42, [1]), (54, [0]), (72, [0])], f)[0]
        p = add(p, neck=(-4 * back, 0, -46 * back), head=(4 * back, 0, -74 * back))
        q = worn(p, eyes=float(path([(0, [0]), (8, [0]), (14, [0.7]), (42, [0.7]), (48, [0]), (72, [0])], f)[0]), jaw=float(path([(0, [0]), (46, [0]), (54, [0.7]), (62, [0.6]), (70, [0]), (72, [0])], f)[0]), look=(-0.4, 0))
        l = gait(f / 24, "walk", 0.31, speed=0.24, heading=-104, at=(-0.60, 1.05, 0), phase=0.2)
        return dict(kid=q, lamb=add(l, neck=(-6, 0, 0)), **s.far())


@cut("c404", 156)
class C404(Snowed):
    """it digs. Under the snow there is grass, and the grass is not for itself"""

    AT, M, DOWN = (880, 905), 700, 6
    LOOK, BLUR = (1316, 600, 1.2), 0.8
    WHO = (kid, lamb)
    ROWS = (("lamb", ("lamb",), 0.10), ("kid", ("kid",), 0.0))
    DIG, DONE = (10, 74), 90

    def play(s, f):
        a, b = s.DIG
        digging = sm(a - 6, a + 2, f) * (1 - sm(b, b + 8, f))
        w = (f - a) * 0.75
        p = stay("stand", -0.36, 0, 90, mid=(10 * digging, 0, 0), neck=(26 * digging, 0, 0), head=(8 * digging, 0, 0), z=-0.05 * digging)
        l, r = [(0.05 + 0.10 * math.sin(w + k), 0.10 * max(0, math.cos(w + k)), 30 * max(0, math.cos(w + k))) for k in (0, math.pi)]
        if digging > 0.4:
            p["paws"] = ((0, -l[0], l[1], l[2]), (0, -r[0], r[1], r[2]), (0, 0.04, 0, 0), (0, -0.04, 0, 0))
        # looks round, steps back, "there"
        step = ease((f - s.DONE) / 14)
        p = change(p, dict(STAND), (f - s.DONE) / 18, -0.24, 0.42) if f > s.DONE else p
        p = add(p, neck=(-6 * step, 0, 0), head=(6 * step, 0, -20 * step))
        nod = path([(0, [0]), (s.DONE + 12, [0]), (s.DONE + 17, [1]), (s.DONE + 24, [0]), (156, [0])], f)[0]
        p = add(p, neck=(16 * nod, 0, 0), head=(8 * nod, 0, 0))
        go = gait((f - s.DONE - 10) / 24, "walk", 0.31, heading=-90, stop=24 / 24, to=(0.36, 0.1, 0))
        eat = ease((f - s.DONE - 36) / 12)
        q = change(go, graze(0.36, 0.1, -90, f, 1), eat)
        return dict(kid=worn(p, look=(0.3, 0.4 * digging), eyes=blink(f, s.DONE + 6, s.DONE + 40), flop=0.35 * digging * abs(math.sin(w))), lamb=q)

    def hole(s):
        return s.xy(0.06, -0.02)

    def under(s, a, f):
        """bare ground and yellow grass come out where it has dug"""
        return dug(a, *s.hole(), float(sm(s.DIG[0] + 4, s.DIG[1], f)), f)

    def over(s, a, f):
        x, y = s.hole()
        B = [(b, x - 30, y - 10, 9, (-330, -420), 130, 7.0) for b in range(s.DIG[0] + 4, s.DIG[1], 4)]
        a = over(a, np.float32([0.94, 0.96, 1.0]), crumbs(f, B))
        q = puff(f, [(b, x - 60, y, 0.55, -1) for b in range(s.DIG[0] + 4, s.DIG[1], 9)], seed=3)
        a = over(a, *q) if q else a
        return flakes(a, f, n=80, op=0.7)


@cut("c405", 132)
class C405(Snowed):
    """the lamb gives it a blade. This time it does not spit"""

    AT, M, DOWN = (1060, 1010), 1060, 4
    LOOK, BLUR = (1096, 640, 1.6), 3.0
    WHO = (kid, lamb, straw)
    ROWS = (("lamb", ("lamb",), 0.03), ("kid", ("kid", "straw"), 0.0))
    GIVE, TAKE, CHEW = 26, 48, 62

    def under(s, a, f):
        return dug(a, *s.xy(0.02, -0.06), 1.0, f, 1.3)

    def play(s, f):
        reach = ease((f - s.GIVE + 14) / 14) * (1 - ease((f - s.TAKE - 2) / 12))
        q = stay("stand", 0.32, -0.06, -78, neck=(30 * reach, 0, 0), head=(-34 * reach, 0, 6))
        take = path([(0, [0]), (s.TAKE - 12, [0]), (s.TAKE - 2, [1]), (s.TAKE + 4, [1]), (s.TAKE + 14, [0]), (132, [0])], f)[0]
        doubt = path([(0, [0]), (12, [0]), (20, [1]), (s.TAKE - 10, [1]), (s.TAKE, [0]), (132, [0])], f)[0]
        chew = (f > s.CHEW) * (f < 108) * math.sin((f - s.CHEW) * 0.55)
        gulp = path([(0, [0]), (108, [0]), (113, [1]), (120, [0]), (132, [0])], f)[0]
        p = stay("stand", -0.46, 0, 74, neck=(30 * take + 4 + 8 * gulp - 8 * doubt, 0, 0), head=(-18 * take + 4 + 6 * gulp, 6 * chew, -8 * (1 - take)))
        nip = path([(0, [0]), (s.TAKE - 8, [0]), (s.TAKE - 3, [0.35]), (s.TAKE, [0]), (132, [0])], f)[0]
        mine = f >= s.TAKE
        gone = f >= 108

        def grass(st):
            if gone:
                return dict(W=T(z=-9))
            if mine:
                return dict(W=in_mouth(st))
            l = st.cast["lamb"]
            return dict(W=l.W["head"] @ T(*l.mouth[1]) @ T(s=1 / 0.42))

        happy = f > 114
        return dict(kid=worn(p, jaw=float(nip + 0.12 * max(0, chew)), wide=0.35 * float(doubt), brow=-0.7 * (1 - 0.5 * ease((f - 90) / 12)), glad=1 if happy else 0, eyes=0.0 if happy else blink(f, 78), look=(0.5, -0.3 * float(1 - take))),
                    lamb=dict(q, eyes=blink(f, 70, 100), ears=-0.1 * ease((f - 96) / 8)), straw=grass)  # fmt: skip

    def over(s, a, f):
        return flakes(a, f, n=70, op=0.7)


@cut("c406", 132)
class C406(Snowed):
    """one morning there are other prints about the camp. Large ones. The others know nothing about it"""

    AT, M, DOWN = (880, 860), 400, 9
    WHO = (kid, big, lank, trim, low)
    ROWS = (("lank", ("lank",), 1.9, 2), ("big", ("big",), 1.7, 2), ("trim", ("trim",), 1.5, 2), ("low", ("low",), 1.25, 2), ("kid", ("kid",), 0.0))
    SEES = 40

    def play(s, f):
        t = f / 24
        p = gait(t, "walk", 0.42, heading=90, stop=s.SEES / 24, to=(-0.62, 0, 0))
        sniff = path([(0, [0.3]), (s.SEES, [0.3]), (s.SEES + 10, [1]), (s.SEES + 26, [1]), (s.SEES + 32, [0]), (132, [0])], f)[0]
        p = add(p, neck=(34 * sniff, 0, 0), head=(12 * sniff + 2 * math.sin(f * 1.4) * (sniff > 0.9), 0, 0))
        up = ease((f - s.SEES - 30) / 5)
        look = turns([(0, 0.0), (s.SEES + 36, 44.0), (s.SEES + 62, -52.0)], f, 5)
        p = add(p, neck=(-8 * up, 0, look * 0.45), head=(0, 0, look))
        q = dict(kid=worn(p, wide=float(up), brow=-float(up), flop=0.7 * float(up)))
        # four sheep look at the sky, at their feet, anywhere
        for i, (n, x, y, a) in enumerate((("lank", 0.62, 1.9, 58), ("big", 2.02, 1.7, -28), ("trim", 2.92, 1.5, -62), ("low", 1.12, 1.25, 40))):
            glance = path([(0, [0]), (s.SEES + 30 + 3 * i, [0]), (s.SEES + 37 + 3 * i, [1]), (132, [1])], f)[0]
            way = (34, -46, -30, 44)[i]
            q[n] = alive(stay("stand", x, y, a, head=(-12 * glance, 0, way * glance), neck=(-6 * glance, 0, way * 0.4 * glance)), f, i, 0.6)
        return q

    PRINTS = [(-0.10, -0.16), (0.16, 0.04), (0.42, -0.14), (0.70, 0.08), (0.96, -0.06), (1.22, 0.20), (1.44, 0.14), (1.62, 0.46), (1.80, 0.50), (1.86, 0.86), (2.02, 0.98), (1.98, 1.32)]  # and where do they lead?

    def under(s, a, f):
        P = [(*s.xy(x, y), s.big(y) / s.M, -1) for x, y in s.PRINTS]
        a = tracks(a, P, 40, dark=0.72, toes=True)
        k = s.SEES - 8
        P = [(*s.xy(x, y - 0.02), 1.0, (x + 2.75) / (2.1 / k) ) for x, y in row(16, -2.6, -0.72)]
        return tracks(a, P, 11, f)

    def over(s, a, f):
        return flakes(a, f, n=60, op=0.7)


@cut("c407", 132)
class C407(Snowed):
    """so now somebody has to sit up and keep watch"""

    PIC, SUN, SHADE = "snownight", NIGHT, None
    LOOK, BLUR = (1466, 600, 1.35), 2.0
    AT, M, DOWN = (930, 960), 860, 5
    WHO = (kid, lamb)
    ROWS = (("both", ("lamb", "kid"), -0.05),)
    NOD = 58

    def play(s, f):
        n = s.NOD
        nod = path([(-24, [0]), (n - 26, [0]), (n, [1]), (n + 3, [0]), (n + 30, [0]), (132, [0.55])], f)[0]
        eyes = path([(0, [1]), (n - 40, [1]), (n - 16, [0.25]), (n, [0]), (n + 2, [1]), (n + 28, [1]), (124, [0.35]), (132, [0.35])], f)[0]
        jolt = path([(0, [0]), (n, [0]), (n + 4, [1]), (n + 18, [0]), (132, [0])], f)[0]
        look = path([(0, [0]), (n + 8, [0]), (n + 16, [1]), (n + 30, [1]), (n + 38, [0]), (132, [0])], f)[0]
        p = stay("sit", 0.14, -0.16, 70, neck=(6 + 30 * nod, 0, 0), head=(26 * nod - 4, 4 * nod, -24 + 34 * look))
        # its own tail, brought round over the lamb. Nobody is looking, it thinks
        p.update(tail=(-10, 0, 0), wrap=0.0, up=24, flat=0.5)
        l = asleep(stay("sleep", -0.42, 0.10, -84), f, 1)
        return dict(kid=worn(p, out=1.35, eyes=float(eyes), wide=0.7 * float(jolt), brow=-0.3 - 0.7 * float(jolt), flop=0.5 * float(jolt)), lamb=l)

    def over(s, a, f):
        a = flakes(a, f, n=260, op=0.75)
        return flakes(a, f, True, n=26, op=0.7)
