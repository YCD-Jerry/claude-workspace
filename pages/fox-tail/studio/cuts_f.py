"""9 塞尾巴: it was never luck. 10 远景: a flock of sheep, like any other."""

from cuts_0 import *
from cuts_b import Tail


class Morning(Scene):
    """dawn, under the tree. They have crept together in the night, their fleeces anyhow"""

    PIC, SUN, SNOWY, SKYLINE = "treedawn", DAWN, True, 600
    AIR = (-0.25, 0.1, 0)
    SINK, DARK = 9, 0.36

    def over(s, a, f):
        return flakes(a, f, n=36, wind=-14, op=0.6, tone=(1.0, 0.97, 0.94))


class Beside:
    """the shadow of the lamb falls on the snow, not in a band across whoever lies behind it"""

    def plant(s, a, C, A, y, f, name=""):
        b = super().plant(a, C, A, y, f, name)
        if name != "lamb":
            return b
        F = np.max([s.layer(n, f, k[0] if k else 1)[1] for n, _, _, *k in s.ROWS if n != name], 0)
        m = (F * (1 - A))[..., None]
        return b * (1 - m) + a * m


def askew(x, y, heading, f, seed, side=0.0, hood=0.0, base="sleep", **k):
    return dict(asleep(stay(base, x, y, heading), f, seed), coat=1.0, hood=hood, slip=(side, 0.0), **{"out": 1.0, **k})


@cut("c901", 120)
class C901(Morning):
    """a heap of beasts of prey, asleep. One small head comes up"""

    AT, M, DOWN = (880, 920), 440, 8
    WHO = (kid, bear, elder, lynx, badger, lamb)
    ROWS = (("bear", ("bear",), 0.85, 4), ("elder", ("elder",), 0.42, 4), ("lynx", ("lynx",), 0.30, 4), ("badger", ("badger",), -0.05, 4), ("lamb", ("lamb",), 0.05), ("kid", ("kid",), -0.18, 2))
    LENSMOVE = [(0, (960, 540, 1.0)), (119, (930, 580, 1.14))]

    def play(s, f):
        up = ease((f - 74) / 8, "over") if f < 82 else 1.0
        up = 0.0 if f < 74 else up
        a, b = stay("sleep", 0.10, 0.05, -80), stay("lie", 0.10, 0.05, -80, neck=(-6, 0, 0))
        l = {k: (lerp(a[k], b[k], up) if k != "legs" else 4) for k in b if k in a}
        look = turns([(0, 0.0), (92, 40.0), (108, -12.0)], f, 6)
        l = add(l, neck=(0, 0, 0.4 * look), head=(0, 0, 0.6 * look))
        return dict(bear=askew(0.52, 0.85, -72, f, 1, 0.10), elder=askew(-1.02, 0.42, -84, f, 2, 0.06), lynx=askew(1.62, 0.30, -96, f, 3, 0.12), badger=askew(0.92, -0.05, -78, f, 4, 0.10),
                    kid=dict(askew(-0.62, -0.18, 82, f, 5, 0.0, hood=1.0), **Tail.LYING), lamb=dict(l, eyes=float(up > 0.5)))  # fmt: skip


@cut("c902", 84)
class C902(Morning):
    """something is walking about. One eye, by a crack"""

    AT, M, DOWN = (830, 1000), 1650, 4
    LOOK, BLUR = (900, 720, 2.1), 6.0
    WHO, ROWS = (kid, bear), (("far", ("bear",), 2.2, 60), ("kid", ("kid",), -0.07))
    SOFT = dict(far=7.0)

    def play(s, f):
        o = path([(0, [0]), (30, [0]), (38, [0.30]), (48, [0.26]), (56, [0.48]), (84, [0.48])], f)[0]
        look = path([(0, [0]), (56, [0]), (64, [0.8]), (84, [0.8])], f)[0]
        ear = path([(0, [0]), (14, [0]), (17, [0.5]), (22, [0]), (84, [0])], f)[0]
        p = dict(asleep(stay("sleep", 0.0, 0, 70), f), neck=(0, 0, -14), head=(0, 0, -26))
        return dict(kid=worn(p, **{**Tail.LYING, "out": 1.35}, eyes=float(o), look=(float(look), 0.1), flop=0.5 * float(ear)), bear=askew(1.34, 2.2, -96, 0, 1, 0.10))


@cut("c903", 132)
class C903(Beside, Morning):
    """the lamb. It pulls the hood over the bear's face, as if it did so every morning"""

    AT, M, DOWN = (860, 930), 860, 5
    LOOK, BLUR = (1010, 700, 1.5), 2.6
    WHO = (bear, lamb)
    ROWS = (("bear", ("bear",), 0.35), ("lamb", ("lamb",), 0.0))
    TUG = (50, 72)

    def play(s, f):
        a, b = s.TUG
        on = path([(0, [0]), (a, [0]), (a + 10, [0.65]), (b, [0.65]), (b + 10, [1]), (132, [1])], f)[0]
        q = dict(askew(0.64, 0.40, -70, f, 1, 0.05, hood=float(on)), slip=(0.05, -0.15 * (1 - float(sm(0.6, 1.0, on)))))  # the edge of the wool lies by its ears: the lamb can just reach it
        q = add(q, head=(3 * path([(0, [0]), (b + 6, [0]), (b + 12, [1]), (b + 20, [0]), (132, [0])], f)[0], 0, 0))
        go = gait(f / 24, "walk", 0.31, heading=82, stop=(a - 18) / 24, to=(-0.21, -0.06, 0))
        # it gets up on its hind legs, its forefeet on that large nose, takes hold, and leans back
        pull = max(path([(0, [0]), (k - 1, [0]), (k + 9, [1]), (k + 16, [0]), (132, [0])], f)[0] for k in s.TUG)
        up = float(ease((f - a + 16) / 12)) if f < b + 12 else 1 - float(ease((f - b - 12) / 12))
        tall = dict(REAR, neck=(36 + 10 * pull, 0, 0), head=(0 + 14 * pull, 0, 0), mid=(-60 + 7 * pull, 0, 0), jaw=0.25 * (1 - float(pull)), paws=((0.05, -0.34, 1.02, 20), (-0.05, -0.26, 0.96, 20), (0.05, -0.26, 0, 0), (-0.05, -0.18, 0, 0)))
        l = dict(change(go, tall, up), turn=go["turn"])
        l = add(l, at=(-0.03 * pull * up, 0, 0))
        nod = path([(0, [0]), (b + 28, [0]), (b + 33, [1]), (b + 40, [0]), (132, [0])], f)[0]
        l = add(l, head=(14 * nod, 0, -26 * ease((f - b - 26) / 8)))
        return dict(bear=q, lamb=dict(l, eyes=blink(f, 100)))


@cut("c904", 156)
class C904(Beside, Morning):
    """the old wolf's tail. The lynx's ears. It knows them all"""

    AT, M, DOWN = (960, 930), 620, 5
    LOOK, BLUR = (1010, 644, 1.25), 1.6
    WHO = (elder, lynx, lamb, big)
    ROWS = (("far", ("big",), 1.9, 60), ("elder", ("elder",), 0.30, 2), ("lynx", ("lynx",), 0.28, 2), ("lamb", ("lamb",), 0.0))
    SOFT = dict(far=3.0)
    TAIL, EAR = 30, 100
    LENSMOVE = [(0, (900, 566, 1.07)), (52, (900, 566, 1.07)), (92, (1016, 566, 1.07)), (155, (1016, 566, 1.07))]

    def play(s, f):
        t0, e0 = s.TAIL, s.EAR
        out = path([(0, [1]), (t0, [1]), (t0 + 10, [0.35]), (t0 + 16, [0.35]), (t0 + 24, [0.0]), (156, [0.0])], f)[0]
        e = askew(-0.72, 0.34, -84, f, 1, 0.0, hood=0.0, out=float(out), wrap=0.0, up=-24, tail=(-4, 0, 0))
        hood = ease((f - e0) / 14)
        x = askew(1.28, 0.30, -76, f, 2, 0.0, hood=float(hood))
        # from the tail to the ears
        a = stay("stand", 0.25, 0.0, -80)
        w = gait((f - t0 - 32) / 24, "walk", 0.31, speed=0.50, heading=84, stop=30 / 24, to=(0.46, 0.0, 0))
        turn = ease((f - t0 - 24) / 10, "io")
        l = change(a, w, turn)
        l["turn"], l["at"] = (0, 0, lerp(-80, 84, turn)), (lerp(0.25, w["at"][0], turn), 0, 0)
        low = path([(0, [0.8]), (t0, [1]), (t0 + 24, [1]), (t0 + 32, [0]), (e0 - 14, [0]), (e0 - 4, [0.75]), (e0 + 16, [0.75]), (e0 + 26, [0]), (156, [0])], f)[0]
        n = max(path([(0, [0]), (k - 5, [0]), (k + 6, [1]), (k + 12, [0]), (156, [0])], f)[0] for k in (t0, t0 + 14, e0 + 2))
        l = add(l, neck=(40 * low, 0, 0), head=(-34 * low + 14 * n, 0, 0), graze=0.55 * low, at=((-0.09 if f < t0 + 28 else 0.09) * n, 0, 0))
        return dict(elder=e, lynx=x, lamb=dict(l, eyes=blink(f, 20, 74, 130)), big=stay("sleep", 0.28, 1.95, -84))  # the large one has been seen to already


@cut("c905", 96)
class C905(Morning):
    """every morning. It was never luck. .. And now it is coming this way"""

    AT, M, DOWN = (840, 1010), 1760, 4
    LOOK, BLUR = (900, 720, 2.2), 6.0
    WHO, ROWS = (kid, big), (("far", ("big",), 2.2, 60), ("kid", ("kid",), -0.07))
    SOFT = dict(far=7.0)
    SHUT = 74

    def play(s, f):
        o = path([(0, [0.5]), (22, [0.5]), (32, [1]), (s.SHUT - 2, [1]), (s.SHUT + 2, [0]), (96, [0])], f)[0]
        shock = path([(0, [0]), (24, [0]), (34, [1]), (s.SHUT - 4, [0.8]), (s.SHUT, [0]), (96, [0])], f)[0]
        # its eyes go to its own tail, and back
        look = snap([(0, 0.7), (44, -0.9), (60, 0.8)], f)
        p = dict(asleep(stay("sleep", 0.0, 0, 70), f), neck=(0, 0, -14), head=(-3 * shock, 0, -26))
        tight = ease((f - s.SHUT) / 4)
        return dict(kid=worn(p, **{**Tail.LYING, "out": 1.35}, eyes=float(o), wide=0.8 * float(shock), look=(look, 0.0), brow=-0.8 * float(max(shock, tight)), flop=0.6 * float(shock)), big=stay("sleep", 1.34, 2.2, -96))


@cut("c906", 216)
class C906(Beside, Tail):
    """the red tail. It tucks it in, and pats it. The fox holds its breath, lets it go, and is asleep again the moment the lamb looks"""

    PIC, SUN, SNOWY = "treedawn", DAWN, True
    AIR, DARK = (-0.2, 0.1, 0), 0.36
    WHO = (kid, lamb, big, lank)
    ROWS = (("far", ("big", "lank"), 2.2, 60), ("kid", ("kid",), -0.07), ("lamb", ("lamb",), -0.10))
    PUSH = (66, 86, 106)
    PAT = (134, 146)
    SIGH, LOOKS = 148, 182
    LENSMOVE = [(0, (960, 540, 1.0)), (215, (930, 560, 1.08))]

    @staticmethod
    def far():
        """who has been seen to already"""
        return dict(big=stay("sleep", 1.34, 2.2, -96), lank=stay("sleep", -1.95, 2.5, -84))

    def play(s, f):
        a, b, c = s.PUSH
        out = 1.35 * path([(0, [1]), (a, [1]), (a + 9, [0.66]), (b, [0.66]), (b + 9, [0.30]), (c, [0.30]), (c + 10, [0.0]), (216, [0.0])], f)[0]
        peek = path([(0, [0.35]), (18, [0.35]), (22, [0]), (216, [0])], f)[0]
        sigh = path([(0, [0]), (s.SIGH, [0]), (s.SIGH + 9, [0.050]), (s.SIGH + 13, [0.050]), (s.SIGH + 27, [-0.008]), (s.SIGH + 33, [0]), (216, [0])], f)[0]
        ease_up = float(sm(s.SIGH + 11, s.SIGH + 20, f) * (1 - sm(s.LOOKS, s.LOOKS + 3, f)))
        k = s.sleeper()
        k = add(k, z=0.014 * breath(f / 24) * float(1 - sm(16, 22, f)) + 0.004 * math.sin(f * 1.3) * (20 < f < 60) + float(sigh))
        q = worn(k, out=float(out), eyes=float(peek), brow=-0.7 * float(sm(18, 26, f)) * (1 - ease_up), look=(-0.6, 0))
        x0 = -0.655
        go = gait(f / 24, "walk", 0.31, heading=84, stop=(a - 16) / 24, to=(x0, -0.10, 0))
        low = path([(0, [0.15]), (a - 20, [0.2]), (a - 6, [1]), (c + 12, [1]), (c + 24, [0.35]), (166, [0.35]), (180, [0]), (216, [0])], f)[0]
        n = max(path([(0, [0]), (k_ - 6, [0]), (k_ + 8, [1]), (k_ + 15, [0.1]), (216, [0])], f)[0] for k_ in s.PUSH)
        l = go
        for k_, d in zip(s.PUSH, (0.095, 0.087, 0.05)):  # a small step with every push: its nose stays on the tail
            if f >= k_ - 3:
                l = change(l, dict(STAND, turn=go["turn"]), (f - k_ + 3) / 13, d, 0.31)
        l = add(l, neck=(40 * low, 0, 0), head=(-34 * low + 14 * n, 0, -6), at=(0.02 * n, 0, 0), graze=0.78 * low)
        p = max(path([(0, [0]), (k_ - 7, [0]), (k_ - 2, [1]), (k_ + 2, [0.25]), (k_ + 6, [0]), (216, [0])], f)[0] for k_ in s.PAT)
        if p > 0.01:
            l["paws"] = (tuple(l["paws"][0]), (0.0, -0.36 * p, 0.42 * p, 30 * p), *map(tuple, l["paws"][2:]))
        done = ease((f - 172) / 10)
        l = add(l, head=(-4 * done, 12 * done, -14 * done))
        return dict(kid=q, lamb=dict(l, eyes=blink(f, 60, 122, 190)), **s.far())

    def over(s, a, f):
        p = fx.Plume(5)
        for i in range(f + 1):
            if s.SIGH + 13 <= i < s.SIGH + 24:  # out of its nose, in the cold
                p.emit(2, 1664, 832, 190 - 11 * (i - s.SIGH - 13), 30, (8, 20), (0.4, 1.0), 7, 6, 3.0, 2.0, -16, 0, i / 24, 0.45)
            p.step(1 / 24, -10)
        q = p.draw(f // 2 / 12)
        if q:
            C, A = fx.smoke(q, [(1.0, 0.95, 0.94), (0.98, 0.90, 0.92), (0.93, 0.84, 0.90), (0.88, 0.79, 0.88)], soft=7.0, calm=0.7)
            a = over(a, C, A, 0.6)
        return flakes(a, f, n=30, wind=-14, op=0.6, tone=(1.0, 0.97, 0.94))


@cut("c907", 168)
class C907(Morning):
    """the lamb lies down where it always does. Only when its eyes are shut does the fox smile"""

    AT, M, DOWN = (1010, 985), 1300, 5
    LOOK, BLUR = (1010, 700, 1.9), 4.4
    WHO = (kid, lamb, big)
    ROWS = (("far", ("big",), 2.4, 60), ("both", ("kid", "lamb"), -0.16))
    SOFT = dict(far=3.5)
    LIE = 40
    LENSMOVE = [(0, (960, 540, 1.0)), (167, (985, 560, 1.08))]

    def play(s, f):
        k = dict(asleep(stay("sleep", -0.02, 0.04, 82), f), neck=(0, 0, -16), head=(0, 0, -30))
        smile = ease((f - 84) / 14)
        a = change(stay("stand", -0.47, -0.20, 80), dict(STAND), (f - 12) / 22, 0.05, 0.31)  # it stands where it has patted it, and steps from one foot to the other
        b = stay("sleep", -0.36, -0.24, 74, neck=(-14, 10, 4), head=(6, 14, 4))
        u = ease((f - s.LIE) / 20)
        l = change(a, b, u)
        shut = ease((f - s.LIE - 24) / 10)
        return dict(kid=worn(k, glad=1 if f > 84 else 0, eyes=0.0, brow=-0.7 * float(1 - smile), tear=float(sm(96, 150, f))), lamb=dict(add(l, z=0.010 * breath(f / 24) * u), eyes=float(1 - shut)), big=stay("sleep", 1.25, 2.4, -96))


# 10 -----------------------------------------------------------------------------------------------------
@cut("c1001", 336)
class C1001(Scene):
    """from here, a flock of sheep"""

    PIC, SUN, SNOWY, SKYLINE = "sunrise", dict(DAWN, amb=(0.52, 0.48, 0.68), key=(1.06, 0.86, 0.74)), True, 660
    AT, M, DOWN, LENS = (960, 900), 232, 6, 60
    WHO = (big, lank, trim, low, kid, lamb)
    ROWS = (("lank", ("lank",), 0.55, 1), ("big", ("big",), 0.20, 1), ("trim", ("trim",), 0.10, 1), ("low", ("low",), 0.0, 1), ("kid", ("kid",), 0.0), ("lamb", ("lamb",), 0.0))
    SINK, DARK, AIR = 4, 0.30, (-0.4, 0.1, 0)
    SLIP, TUCK = 214, 268
    LENSMOVE = [(0, (960, 540, 1.0)), (150, (960, 540, 1.0)), (252, (752, 640, 1.26)), (335, (752, 640, 1.26))]  # nearer to the two who walk last

    def play(s, f):
        t = f / 24
        v = 0.26
        X = lambda x: x - 2.4 + v * t
        q = {}
        for n, x, y, z, ph in (("lank", 2.6, 0.55, 0.80, 0.1), ("big", 1.35, 0.20, 0.98, 0.4), ("trim", 0.15, 0.10, 0.60, 0.7), ("low", -0.75, 0.0, 0.42, 0.2), ("kid", -1.55, 0.0, 0.42, 0.5)):
            p = gait(t, "walk", z, speed=v, heading=90, phase=ph)
            q[n] = dict(p, at=(X(x), y, 0))
        out = path([(0, [0]), (s.SLIP, [0]), (s.SLIP + 12, [1]), (s.TUCK, [1]), (s.TUCK + 8, [0.4]), (s.TUCK + 14, [0]), (336, [0])], f)[0]
        q["kid"] = worn(q["kid"], out=float(out), wag=14 * math.sin(f * 0.4) * float(out))
        near = ease((f - s.SLIP - 18) / 30, "io") - ease((f - s.TUCK - 18) / 26, "io")
        n = max(path([(0, [0]), (k - 5, [0]), (k + 5, [1]), (k + 10, [0]), (336, [0])], f)[0] for k in (s.TUCK, s.TUCK + 9))
        l = gait(t, "walk" if near < 0.05 else "trot", 0.31, speed=v * (1 + 0.6 * (0 < near < 1)), heading=90, phase=0.3)
        l = add(dict(l, at=(X(-2.50) + 0.36 * near, 0.0, 0)), neck=(18 * near, 0, 0), head=(-10 * near + 16 * n, 0, 0))
        q["lamb"] = l
        return q

    def under(s, a, f):
        P = []
        head = -2.4 + 0.26 * f / 24
        for x0, y, k in ((2.6, 0.55, 1.5), (1.35, 0.20, 2.0), (0.15, 0.10, 1.3), (-0.75, 0.0, 1.0), (-1.55, -0.02, 1.0)):
            for i, x in enumerate(np.arange(-5.5, x0 + head - 0.1, 0.17)):
                P.append((*s.xy(x, y + 0.03 * (i % 2)), k * 0.9, -1))
        return tracks(a, P, 4.0, dark=0.42, tint=np.float32([0.62, 0.62, 0.86]))

    def shoot(s, f):
        a = super().shoot(f)
        k = sm(84, 116, f) * (1 - sm(300, 330, f))
        if k > 0:  # it stays where it is while the picture moves
            a = over(a, np.float32([1.0, 0.985, 0.95]), title("狐狸尾巴", 118, "LXGW WenKai", 0.605, 0.235) * k)
        return a * (1 - float(sm(312, 335, f)))
