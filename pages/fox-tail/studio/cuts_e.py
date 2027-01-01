"""7 反转: it looks up too. 8 它想走: a chain of tails, all of them out."""

from cuts_0 import *
from cuts_b import Two
from cuts_d import Cold


@cut("c701", 96)
class C701(Cold):
    """it did it! .. There is a warm breath on its neck"""

    AT, M, DOWN = (900, 1010), 1040, 4
    LOOK, BLUR = (1096, 620, 1.5), 3.4
    WHO = (kid, bear, hide)
    ROWS = (("bear", ("bear",), 1.25, 4), ("hide", ("hide",), 0.34, 60), ("kid", ("kid",), 0.0))
    SOFT = dict(bear=7.0, hide=1.2)
    BREATH, TURN = 40, 56

    def play(s, f):
        proud = 1 - ease((f - s.BREATH - 4) / 4)
        freeze = ease((f - s.BREATH - 2) / 4)
        turn = ease((f - s.TURN) / 9)
        up = ease((f - s.TURN - 10) / 14)
        p = stay("stand", 0.05, 0, 62, neck=(-14 * proud - 8 * up, 0, -58 * turn), head=(-6 * proud - 20 * up, 0, -8 - 58 * turn + 16 * up))
        p = add(p, z=0.004 * math.sin(f * 2.4) * freeze)
        return dict(kid=dict(p, ribs=0.8, brow=0.7 * float(proud) - float(freeze), wide=float(freeze), look=(0.7 * float(freeze) * float(1 - turn), 0.4 * float(up)), ears=0.35 * float(freeze), up=20.0 - 50 * float(freeze), wag=18 * math.sin(f * 0.5) * float(proud), eyes=1.0),
                    bear=add(dict(REAR, at=(-0.52, 1.25, 0), turn=(0, 0, 50)), z=0.012 * math.sin(f * 0.1)), hide=s.thrown(0.66, 0.34))  # fmt: skip

    def over(s, a, f):
        # warm air out of a very large nose, from above and behind
        q = []
        p = fx.Plume(3)
        for i in range(f + 1):
            for b in (s.BREATH - 6, s.BREATH + 34):
                if b <= i < b + 14:
                    p.emit(2, 850, -20, 400, 900, (34, 70), (0.7, 1.3), 30, 60, 2.6, 2.2, 26, 0, i / 24, 0.35)
            p.step(1 / 24, -30)
        q = p.draw(f // 2 / 12)
        if q:
            C, A = fx.smoke(q, [(0.72, 0.78, 0.94), (0.60, 0.67, 0.86), (0.50, 0.57, 0.78), (0.42, 0.49, 0.71)], soft=9.0, calm=0.7)
            a = over(a, C, A, 0.55)
        return super().over(a, f)


class Giants(Cold):
    """where the flock was"""

    WHO = (kid, bear, elder, lynx, badger)
    REARED = dict(REAR)
    FLEECES = tuple(functools.partial(hide, f"h{i}") for i in (1, 2, 3, 4))

    @staticmethod
    def shed(*where):
        """what they had on lies in the snow: (x, y, degrees, size)"""
        return {f"h{i + 1}": dict(at=(x, y, 0.0), turn=(0, 0, a), flat=0.85, size=z) for i, (x, y, a, z) in enumerate(where)}


@cut("c702", 156)
class C702(Giants):
    """a bear, a wolf, a lynx, a badger, and four fleeces in the snow"""

    PIC, LOOK, BLUR, SKYLINE = "lowsky", None, 0.0, 800
    AT, M, DOWN = (960, 985), 400, 2
    WHO = (*Giants.WHO, lamb, *Giants.FLEECES)
    ROWS = (("bear", ("bear",), 0.9), ("lamb", ("lamb",), 0.62), ("elder", ("elder",), 0.45), ("lynx", ("lynx",), 0.40), ("fleeces", ("h1", "h2", "h3", "h4"), 0.25, 60), ("badger", ("badger",), 0.10), ("kid", ("kid",), -0.45))
    LENSMOVE = [(0, (960, 700, 1.42)), (18, (960, 700, 1.42)), (92, (960, 540, 1.0)), (155, (960, 540, 1.0))]

    def play(s, f):
        t = f / 24
        roar = path([(0, [0.75]), (60, [0.95]), (100, [0.8]), (155, [0.6])], f)[0]
        # all of them look the same way, over its head: to where the wolves have run
        b = dict(REAR, at=(-0.12, 0.9, 0), turn=(0, 0, 50), jaw=0.72 * float(roar), neck=(34, 0, 0), head=(8, 0, 0))
        b = add(b, z=0.01 * math.sin(t * 2.4), head=(2.5 * math.sin(t * 5), 0, 0))
        e = stay("stand", -1.56, 0.45, 80, neck=(2, 0, 0), head=(-12, 0, -6), jaw=0.66 * float(roar), brow=0.9, ears=0.7, up=16, z=-0.04)
        l = stay("stand", 1.00, 0.40, 76, neck=(0, 0, 0), head=(-10, 0, -8), jaw=0.62 * float(roar), brow=0.9, ears=0.9, up=10, z=-0.03)
        g = stay("stand", 1.70, 0.10, 78, neck=(-6, 0, 0), head=(-12, 0, -8), jaw=0.55 * float(roar), brow=0.9, ears=0.6)
        k = stay("stand", 0.36, -0.45, -166, neck=(-14, 0, 0), head=(-20, 0, 4), up=-30, ears=0.3)
        y = stay("stand", -0.72, 0.62, 24, head=(-6, 0, -10), ears=0.2)
        out = dict(bear=b, elder=add(e, z=0.004 * math.sin(f * 2.3)), lynx=add(l, z=0.004 * math.sin(f * 2.1 + 1)), badger=add(g, z=0.004 * math.sin(f * 2.6 + 2)), kid=add(k, z=0.003 * math.sin(f * 2.5)), lamb=dict(y, eyes=blink(f, 120)))
        return dict(out, **s.shed((0.62, 0.30, 70, 1.0), (-1.95, 0.20, 110, 0.72), (1.36, 0.20, 60, 0.56), (2.20, 0.14, 100, 0.42)))


@cut("c703", 168)
class C703(Giants):
    """the wolves are gone. One after the other notices what it is standing next to"""

    AT, M, DOWN = (960, 940), 530, 6
    LOOK, BLUR = (1436, 580, 1.2), 1.0
    WHO = (*Giants.WHO, lamb, *Giants.FLEECES)
    ROWS = (("bear", ("bear",), 1.0), ("lamb", ("lamb",), 0.62), ("lynx", ("lynx",), 0.40), ("elder", ("elder",), 0.35), ("fleeces", ("h1", "h2", "h3", "h4"), 0.20, 84), ("badger", ("badger",), 0.0), ("kid", ("kid",), -0.30))
    BEATS = dict(badger=20, lynx=52, elder=84, bear=116)  # the fox stands before them with its face to us, and only its eyes dare to move

    def play(s, f):
        # who looks at whom, from the smallest to the largest
        Q = s.BEATS
        shut = lambda b: 0.55 * (1 - ease((f - b) / 6))
        jump_ = lambda b: path([(0, [0]), (b + 7, [0]), (b + 10, [1]), (b + 17, [0]), (168, [0])], f)[0]
        big_ = lambda b: float(ease((f - b - 6) / 3))
        u = ease((f - Q["badger"]) / 8)
        g = stay("stand", 1.26, 0.0, 58, neck=(0, 0, 0), jaw=float(shut(Q["badger"])))
        g = add(g, neck=(-4 * u, 0, -34 * u), head=(-10 * u, 0, -58 * u), z=0.05 * jump_(Q["badger"]))
        l = stay("stand", 0.94, 0.40, 66, neck=(-2, 0, 0), jaw=float(shut(Q["lynx"])))
        u = ease((f - Q["lynx"]) / 8)
        l = add(l, neck=(2 * u, 0, -42 * u), head=(-4 * u, 0, -66 * u), z=0.05 * jump_(Q["lynx"]))
        e = stay("stand", -1.36, 0.35, 62, neck=(0, 0, 0), jaw=float(shut(Q["elder"])))
        u = ease((f - Q["elder"]) / 8)
        e = add(e, neck=(0, 0, 8 * u), head=(-17 * u, 0, 6 * u), z=0.05 * jump_(Q["elder"]))
        u = ease((f - Q["bear"]) / 14)
        b = stay("stand", -0.04, 1.0, 8, jaw=float(shut(Q["bear"])), neck=(10, 0, 0), head=(6, 0, 0))
        look = turns([(0, 0.0), (Q["bear"] + 2, 38.0), (Q["bear"] + 18, -36.0), (Q["bear"] + 34, 0.0)], f, 10)
        b = add(b, neck=(10 * u, 0, 0.4 * look), head=(8 * u, 0, 0.6 * look))
        eye = turns([(0, 0.0), (Q["badger"] + 9, 0.9), (Q["elder"] + 9, -0.9), (Q["bear"] + 9, 0.0)], f, 3)
        up = turns([(0, 0.0), (Q["bear"] + 9, 0.9)], f, 3)
        low = sum(float(ease((f - b - 10) / 6)) for b in Q.values()) / 4  # with every one of them it gets a little smaller
        k = stay("stand", 0.44, -0.30, 12, neck=(-4 + 16 * low, 0, 0), head=(4 - 4 * low, 0, 7 * eye), z=-0.11 * low + 0.02 * max(jump_(b) for b in Q.values()) + 0.004 * math.sin(f * 2.5))
        k = dict(k, ears=0.45 + 0.45 * low, up=-30 - 14 * low, wide=1.0, brow=-1.0, look=(eye, up), ribs=0.8)
        y = stay("stand", -0.60, 0.62, 12, head=(-10, 0, turns([(0, 30.0), (Q["lynx"], 44.0), (Q["elder"] + 4, -30.0), (Q["bear"] + 8, 34.0)], f, 6)), eyes=blink(f, 70, 140))
        W_ = lambda n: dict(wide=big_(Q[n]), brow=-big_(Q[n]), ears=0.5 * big_(Q[n]))
        return dict(kid=k, bear=dict(b, **W_("bear")), elder=dict(e, **W_("elder")), lynx=dict(l, **W_("lynx")), badger=dict(g, **W_("badger")), lamb=y, **s.shed((0.42, 0.30, 70, 0.90), (-1.70, 0.16, 110, 0.60), (1.06, 0.20, 60, 0.50), (1.72, 0.12, 100, 0.38)))


# 8 ------------------------------------------------------------------------------------------------------
class After(Cold):
    """the wind has gone down"""

    AIR = (-0.4, 0.2, 0)

    def over(s, a, f):
        a = flakes(a, f, n=170, wind=-20, op=0.7)
        return flakes(a, f, True, n=16, wind=-22, op=0.6)


@cut("c801", 108)
class C801(After):
    """so there is one sheep. It stands in the middle, and nobody dares to look at it. The fox goes by behind it, as small as it can"""

    AT, M, DOWN = (960, 905), 430, 8
    WHO = (kid, bear, elder, lynx, badger, lamb, *Giants.FLEECES)
    ROWS = (("bear", ("bear",), 1.25, 2), ("elder", ("elder",), 0.75, 2), ("lynx", ("lynx",), 0.60, 2), ("fleeces", ("h1", "h2", "h3", "h4"), 0.48, 54), ("badger", ("badger",), 0.28, 2), ("kid", ("kid",), 0.18), ("lamb", ("lamb",), -0.14))
    LENSMOVE = [(0, (960, 540, 1.0)), (107, (960, 560, 1.05))]

    def play(s, f):
        away = ease((f - 14) / 18)
        q = dict(bear=stay("sit", 0.42, 1.25, 34, neck=(20 * away, 0, 26 * away), head=(16 * away, 0, 22 * away), ears=0.5 * float(away), eyes=blink(f, 60)),
                 elder=stay("stand", -1.25, 0.75, -52, neck=(26 * away, 0, 0), head=(8 * away, 0, -14 * away), ears=0.7 * float(away)),
                 lynx=stay("stand", 1.26, 0.60, 58, neck=(20 * away, 0, 0), head=(10 * away, 0, 18 * away), ears=0.6 * float(away)),
                 badger=stay("stand", 1.68, 0.28, 74, neck=(16 * away, 0, 0), head=(10 * away, 0, 0), ears=0.5 * float(away)),
                 )  # fmt: skip
        go = gait(f / 24, "walk", 0.42, speed=0.36, heading=-84, stop=90 / 24, to=(-1.00, 0.18, 0))
        q["kid"] = dict(add(go, neck=(30, 0, 0), head=(10, 0, 0)), ears=0.7, up=-46.0, ribs=0.8, brow=-0.7, eyes=0.8)
        look = turns([(0, 44.0), (22, 0.0), (40, -46.0), (66, 46.0), (90, 0.0)], f, 7)
        l = stay("stand", 0.0, -0.14, 4, neck=(-10, 0, 0.35 * look), head=(-10, 0, 0.65 * look), eyes=blink(f, 48, 92))
        return dict({n: alive(p, f, i, 0.7) for i, (n, p) in enumerate(q.items())}, lamb=l, **Giants.shed((-0.60, 0.80, 62, 0.95), (-1.98, 0.50, 110, 0.66), (1.62, 0.48, 60, 0.52), (2.16, 0.46, 100, 0.40)))


@cut("c802", 108)
class C802(After):
    """better to go, and to leave the fleece where it is. Not looking back"""

    AT, M, DOWN = (900, 915), 560, 6
    LOOK, BLUR = (1296, 590, 1.15), 0.8
    WHO = (kid, lamb, hide, bear, elder, lynx, badger, *Giants.FLEECES)
    ROWS = (("far", ("bear", "elder", "lynx", "badger", "h1", "h2", "h3", "h4"), 6.4, 60), ("hide", ("hide",), 0.50, 60), ("lamb", ("lamb",), 0.30), ("kid", ("kid",), 0.0))
    GO, STOP = 30, 84

    def shoot(s, f):
        return super().shoot(f) * (1 - float(ease((f - 97) / 10)))  # some time goes by, and some way

    def play(s, f):
        turn = ease((f - s.GO) / 14, "io")
        w = gait((f - s.GO - 10) / 24, "walk", 0.42, speed=0.36, heading=-90, stop=(s.STOP - s.GO - 10) / 24, to=(-1.05, 0, 0))
        a = stay("stand", -0.42, 0, 60, neck=(20, 0, 0), head=(8, 0, 0))
        p = change(a, add(w, neck=(34, 0, 0), head=(4, 0, 0)), turn)
        p = dict(p, turn=(0, 0, 60 - 150 * turn), at=(lerp(-0.42, w["at"][0], turn), 0, 0))
        back = path([(0, [0]), (s.STOP - 2, [0]), (s.STOP + 8, [1]), (108, [1])], f)[0]
        p = add(p, neck=(-10 * back, 0, 20 * back), head=(-6 * back, 0, 30 * back))
        l = stay("stand", 0.62, 0.30, -72, neck=(-4, 0, 0), eyes=blink(f, 44))
        step = gait((f - 66) / 24, "walk", 0.31, speed=0.30, heading=-80, at=(0.62, 0.30, 0))
        far = dict(elder=stay("stand", 1.95, 6.8, -52, neck=(20, 0, 0)), bear=stay("sit", 2.82, 7.2, 30, neck=(20, 0, 0), head=(14, 0, 10)), lynx=stay("sit", 3.42, 6.6, 40, neck=(14, 0, 0)), badger=stay("stand", 3.84, 6.3, 74, neck=(14, 0, 0)),
                   hide=s.thrown(0.16, 0.50), **Giants.shed((2.35, 6.3, 62, 0.95), (1.50, 6.3, 110, 0.66), (3.15, 6.0, 60, 0.52), (3.70, 5.9, 100, 0.40)))  # fmt: skip
        return dict(kid=dict(p, ribs=0.8, ears=0.75, up=-46.0, brow=-0.7, eyes=0.72 * blink(f, 64)), lamb=l if f < 66 else step, **far)

    def under(s, a, f):
        P = [(*s.xy(x, -0.02), 1.0, s.GO + 12 + (-0.5 - x) * 74) for x in np.arange(-0.52, -1.0, -0.12)]
        return tracks(a, P, 13, f, dark=0.55)


@cut("c803", 216)
class C803(Two, After):
    """the same frame as on the first night. It has nothing on now, and the lamb leans on it all the same"""

    PIC, SHADE, SNOWY, SKYLINE = "treedawn", DUSK, True, 600
    LOOK = (900, 760, 2.0)
    WHO = (kid, lamb)  # and nobody else this time
    ROWS = (("both", ("lamb", "kid"), -0.06),)
    LEAN, EASE = 62, 112

    def shoot(s, f):
        return super().shoot(f) * float(ease((f + 1) / 14))

    def play(s, f):
        L = s.LEAN
        come = gait(f / 24, "walk", 0.31, heading=-84, stop=(L - 8) / 24, to=(0.30, 0.06, 0))
        u = ease((f - L + 8) / 12)
        rest = stay("stand", 0.09, 0.06, -86, neck=(14, 14, 0), head=(6, 24, 0))
        l = change(come, rest, u)
        l["at"] = (lerp(come["at"][0], 0.09, u), 0.06, 0)
        nuz = math.sin((f - L) * 0.45) * (L < f < L + 28)
        l = add(l, head=(0, 5 * nuz, 5 * nuz))
        shut = ease((f - L - 6) / 10)
        stiff = path([(0, [0]), (L - 6, [0]), (L, [1]), (s.EASE, [1]), (s.EASE + 34, [0]), (216, [0])], f)[0]
        down = ease((f - s.EASE) / 40)
        # head hanging, turned away; then stiff; then its chin comes down on the lamb
        k = stay("stand", s.X, -0.06, 80, neck=(20 * (1 - stiff) * (1 - down) - 4 * stiff + 6 * down, 0, 0), head=(16 - 10 * stiff + 12 * down, 8 * down, -8 - 14 * (1 - down)))
        k = add(k, z=-0.02 * down + 0.003 * math.sin(f * 2.2) * stiff)
        eyes = path([(0, [0.6]), (L - 6, [0.6]), (L, [1]), (s.EASE + 6, [1]), (s.EASE + 36, [0]), (216, [0])], f)[0]
        return dict(kid=dict(k, ribs=0.7, eyes=float(eyes), wide=0.6 * float(stiff), brow=-0.9, ears=0.6 - 0.2 * float(stiff), up=-30.0, tear=float(sm(s.EASE + 30, s.EASE + 70, f)), look=(0.1, -0.6 * float(stiff))), lamb=dict(l, eyes=float(1 - shut), ears=0.3 * float(shut)))

    def over(s, a, f):
        a = flakes(a, f, n=150, wind=-16, op=0.7)
        return flakes(a, f, True, n=16, wind=-18, op=0.55)
