"""1 羊圈: an empty fold, one fleece left, a flock far off. A hungry fox has an idea."""

from cuts_0 import *

TITLE, LANG, POSTER = "狐狸尾巴", "zh", ("c107", 78)
ALT = "旧谷仓里，一只瘦瘦的小狐狸披上了羊皮，红尾巴还露在外面。"


def hungry(p):
    return dict(p, ribs=1.0)


@cut("c101", 120)
class C101(Scene):
    """Nobody lives here any more. Something small and red comes along"""

    PIC, SHADE, AT, M, DOWN = "fold", None, (560, 930), 250, 6
    WHO, ROWS = (kid,), (("kid", ("kid",), 0.0),)
    SKYLINE, BLADE, AIR = 640, 20, (1.2, 0.2, 0)
    LENSMOVE = [(0, (960, 540, 1.0)), (119, (985, 552, 1.07))]
    STOP = 78

    def play(s, f):
        t = f / 24
        p = gait(t, "walk", 0.42, heading=90, stop=s.STOP / 24, to=(0.25, 0, 0))
        tired = 1 - ease((f - 86) / 14)
        up = ease((f - 88) / 12)
        p = add(p, neck=(24 * tired - 6 * up, 0, 0), head=(6 * tired - 6 * up, 0, -8 * up))
        return dict(kid=dict(hungry(p), ears=0.75 * tired, up=-34 * tired - 10))

    def over(s, a, f):
        t = f // 2 / 12
        return over(a, *fx.windlines(t, 5, 4, speed=1500, length=(300, 700), wd=2.2, op=0.35)) if 20 < f < 70 else a


class Wall(Scene):
    """inside the shed, along the wall"""

    PIC, WIDE, FLOOR = "wall", 2592, 968
    PEGS, HIGH = (-2.42, -1.69, -0.96, -0.23, 0.50), 1.16  # five pegs. One fleece
    M, DOWN, SKYLINE = 640, 4, 880
    AIR = (0, 0, 0)

    def hung(s, x):
        """the fleece on its peg, this far to the right of the middle of the fox"""
        return dict(at=(x, 0.42, s.HIGH - 0.02), hang=1, size=0.52)

    def plant(s, a, C, A, y, f, name=""):
        if name != "hide":
            return super().plant(a, C, A, y, f, name)
        k = s.M / 640  # its shadow is on the wall
        q = cv2.GaussianBlur(cv2.warpAffine(A, np.float32([[1, 0, 16 * k], [0, 1, 14 * k]]), (W, H)), (0, 0), 5 * k)
        return over(a * (1 - 0.40 * q[..., None]), C, A)


@cut("c102", 144)
class C102(Wall):
    """four empty pegs, and one that is not"""

    AT = (2090 - 0.5 * 640, 968)  # on the wide painting: the last peg stands at 2090

    def cels(s, h):
        P = [peg() for _ in s.PEGS]
        for i, p in enumerate(P):
            p.name = f"peg{i}"
        st = Stage(k := kid(), w := hide(), *P, res=(s.WIDE, H))
        d = W * s.LENS / 36 / s.M
        a = math.radians(s.DOWN)
        st.camera((0, -d * math.cos(a), d * math.sin(a)), (0, 0, 0), s.LENS * W / s.WIDE, shift=(0.5 - s.AT[0] / s.WIDE, (s.AT[1] - H / 2) / s.WIDE))
        for p, x in zip(P, s.PEGS):
            st.pose(p, dict(at=(x, 0.55, s.HIGH), s=1.15))
        for f in range(-24, s.n):
            st.pose(w, dict(at=(s.PEGS[4], 0.42, s.HIGH - 0.02), turn=(0, 1.2 * math.sin(f / 20), 0), hang=1, size=0.52))
            # its nose goes along the wall, past what is not there any more. Then up
            up = float(ease((f - 88) / 12))
            sniff = 2.4 * abs(math.sin(f * 0.55)) * (0 <= (f - 6) % 40 < 24)
            p = gait(f / 24, "walk", 0.42, speed=0.42, heading=90, stop=80 / 24, to=(s.PEGS[4] - 0.62, 0, 0))
            p = add(p, neck=(18 - 38 * up + sniff, 0, -14 * up), head=(8 - 28 * up - sniff, 0, -12 * up))
            st.pose(k, dict(alive(p, f), ribs=1.0, up=-20))
            st.step(1 / 24, (0.2, 0.1, 0))
            if f == 0:
                st.show("peg")
                h.draw(st, "pegs", 0, DAY)
            if f >= 0 and f % 2 == 0:
                st.show("hide.")
                (f // 2) % 6 == 0 and h.draw(st, "hide", f // 2, DAY)
                st.show("kid.")
                h.draw(st, "kid", f // 2, DAY)
            st.show()

    def empty(s):
        """what has hung there for years leaves a pale place on the wall, and a wisp of wool on the peg"""
        a = bg("wall", s.WIDE, H).copy()
        Y, X = np.mgrid[0:H, 0 : s.WIDE].astype(np.float32)
        for i, x in enumerate(s.PEGS):
            px, py = s.AT[0] + x * s.M * 0.90, s.AT[1] - s.HIGH * s.M * 0.90 - 24
            u = (X - px) / 120
            v = (Y - py - 190) / 215
            q = np.abs(u) ** 2.6 * (1 + 0.5 * v) + np.abs(v) ** 3.0 + 0.10 * np.sin(X / 19 + i) + 0.08 * np.sin(Y / 23 + 2 * i)
            a *= 1 + 0.16 * sm(1.05, 0.92, q)[..., None] * np.float32([1.0, 0.95, 0.86])
        return a

    def shoot(s, f):
        a = s.empty()
        w = s.WIDE
        for name, d, sh in (("pegs", 0, 0.45), ("hide", f // 2 // 6 * 6, 0.40)):
            C, A = cel(s.name, name, d, w, H)
            q = cv2.GaussianBlur(np.roll(np.roll(A, 16, 1), 14, 0), (0, 0), 5)
            a = over(a * (1 - sh * q[..., None]), C, A)
        C, A = cel(s.name, "kid", f // 2, w, H)
        sh = shadow(A, s.foot(0), 0.7, 0.14, 6) * sm(s.foot(0) - 60, s.foot(0) - 20, Y_)
        a = over(a * (1 - 0.42 * sh[..., None]), C, A)
        cx, z = path([(0, [924, 1.04]), (10, [924, 1.04]), (104, [1632, 1.0]), (143, [1632, 1.0])], f)
        return bloom(view(a, cx, 540, z), 0.86, 0.2)


@cut("c103", 84)
class C103(Wall):
    """hungry. And then it hears something"""

    PIC, LOOK, BLUR = "wall", (1500, 600, 1.5), 3.0
    AT, M, DOWN, SKYLINE = (760, 1330), 1500, 3, 1070
    WHO, ROWS = (kid, hide), (("hide", ("hide",), 0.42, 60), ("kid", ("kid",), 0.0))
    SOFT = dict(hide=2.2)

    def play(s, f):
        # it looks at its belly, which speaks; then the ears are up before the head is
        down = path([(-24, [0]), (6, [0]), (20, [1]), (46, [1]), (56, [0]), (84, [0])], f)[0]
        out = ease((f - 50) / 9)
        p = stay("stand", 0.0, 0.0, 62, neck=(8 + 20 * down - 14 * out, 0, -26 * down), head=(6 + 14 * down - 10 * out, 6 * down, -44 * down + 8 * out))
        p = add(p, z=0.005 * math.sin(f * 1.9) * (24 < f < 40))
        return dict(hide=s.hung(0.62), kid=dict(p, ribs=1.0, up=-30, ears=float(path([(0, [0.75]), (42, [0.75]), (47, [-0.05]), (84, [0])], f)[0]), eyes=blink(f, 12, 66), brow=-0.8 * (1 - out)))


@cut("c104", 108)
class C104(Scene):
    """through the door: a few sheep, and a lamb among them"""

    PIC, AT, M, DOWN, LENS = "plain", (1060, 742), 112, 7, 60
    WHO = (big, lank, trim, low, lamb)
    ROWS = (("far", ("trim", "lank"), 1.0, 2), ("near", ("big", "low"), 0.0, 2), ("lamb", ("lamb",), -0.5))
    SKYLINE, BLADE, SINK = 545, 9, 3
    LENSMOVE = [(0, (960, 540, 1.0)), (107, (1010, 560, 1.10))]

    def play(s, f):
        t = f / 24
        go = lambda f: 1.25 / 24 * (min(f, 50) + sum(1 - i / 4 for i in range(1, 5) if f > 50 + i) - max(0, f - 60))  # there, a turn on the spot, and back
        hop = dict(gait(t, "trot", 0.31, speed=1.25), at=(-0.9 + go(f), -0.5, 0), turn=(0, 0, 90 - 180 * ease((f - 50) / 12)))
        return dict(big=graze(0.9, 0.0, -80, f, 1), lank=graze(2.6, 1.0, 100, f, 2), trim=graze(-1.6, 1.0, 70, f, 3), low=graze(-0.6 + 2.9, -0.1, -100, f, 4), lamb=add(hop, z=0.10 * abs(math.sin(t * 7))))

    def cels(s, h):
        super().cels(h)
        # the fox in front of us, a dark shape against the light
        st = Stage(k := kid())
        st.aim((560, 1290), 1150, 50, 4)
        for f in range(-24, s.n):
            up = ease((f - 40) / 10)
            st.pose(k, alive(stay("stand", 0, 0, 158, neck=(6 - 14 * up, 0, 4), head=(0, 6 * up, 8), ears=0.0, up=-30), f))
            st.step(1 / 24, (0.4, 0.1, 0))
            if f >= 0 and f % 2 == 0:
                h.draw(st, "watch", f // 2, dict(DAY, key=(0.52, 0.42, 0.42), amb=(0.30, 0.25, 0.30), dark=(0.20, 0.17, 0.22), rim=(255, 222, 170)))

    def over(s, a, f):
        # the frame of the door: the boards of the shed, against the light
        X, Y = X_ + 2.0 * np.sin(Y_ / 61) + 1.2 * np.sin(Y_ / 17), Y_ + 1.5 * np.sin(X_ / 71)
        m = np.maximum(sm(238, 234, X), sm(1718, 1722, X + 0.02 * Y_))
        m = np.maximum(m, sm(74, 70, Y))
        wood = picture("wall", (1310, 540, 1.0)) * np.float32([0.30, 0.24, 0.25])
        lit = np.maximum(sm(26, 0, 236 - X) * (X < 240), sm(26, 0, X + 0.02 * Y_ - 1720) * (X > 1600))
        lit = np.maximum(lit, sm(18, 0, 72 - Y) * (Y < 76))[..., None]
        a = over(a, wood * (1 + 1.6 * lit) + np.float32([0.10, 0.06, 0.02]) * lit, m)
        return over(a, *cel(s.name, "watch", f // 2))


@cut("c105", 96)
class C105(Wall):
    """it looks at the lamb, it looks at the fleece over its head. Oh"""

    PIC, LOOK, BLUR = "wall", (1500, 600, 1.7), 4.0
    AT, M, DOWN, SKYLINE = (600, 1560), 1900, 2, 1075
    WHO, ROWS = (kid, hide), (("hide", ("hide",), 0.42, 60), ("kid", ("kid",), 0.0))
    SOFT = dict(hide=3.0)

    def play(s, f):
        up = ease((f - 44) / 12)  # from the door to what hangs on the wall
        lick = path([(0, [0]), (14, [0]), (19, [0.42]), (26, [0.30]), (32, [0]), (96, [0])], f)[0]
        gulp = path([(0, [0]), (30, [0]), (35, [1]), (41, [0]), (96, [0])], f)[0]
        idea = path([(0, [0]), (58, [0]), (63, [1]), (96, [0.8])], f)[0]
        p = stay("stand", 0.0, 0.0, 40, neck=(2 + 6 * gulp - 8 * up, 0, 6 * up), head=(-2 + 5 * gulp - 24 * up, 0, 14 + 10 * up), jaw=lick)
        return dict(hide=s.hung(0.60), kid=dict(p, ears=0.15 - 0.2 * idea, eyes=blink(f, 46) * (1 + 0.12 * idea), brow=-0.5 * idea, wide=0.30 * idea, look=(0.1 * up, 0.3 + 0.4 * up)))


@cut("c106", 84)
class C106(Wall):
    """up, and down it comes"""

    PIC = "wall"
    LOOK = (1632 * 1.0, 540, 1.0)
    AT, WHO = (1098, 968), (kid, hide)  # the last peg, as in the wide picture
    ROWS = (("hide", ("hide",), 0.42), ("kid", ("kid",), 0.0), ("over", ("hide",), -0.1))
    HOLD, DOWN_, OVER = 36, 44, 58  # its teeth are in it; its feet are on the ground; it is under it

    def back(s, f):
        a = C102.empty(C102)
        return view(a, 1632, 540, 1.0)

    def seen(s, name, f):
        return dict(hide=f < s.HOLD + 4, over=f >= s.HOLD + 4, kid=True)[name]

    def play(s, f):
        t, x = f / 24, 0.5
        g = jump(None, (x - 0.52, 0, 0), (x + 0.04, 0, 0), 0.42, 0.52)
        t0 = s.HOLD / 24 - (g["off"] + g["down"]) / 2  # it bites at the top of its leap
        p = jump(t - t0, (x - 0.52, 0, 0), (x + 0.04, 0, 0), 0.42, 0.52) if t > t0 else stay("stand", x - 0.52, 0, 90)
        p = add(p, neck=(-22, 0, 0), head=(-16, 0, 0)) if f < s.HOLD else p
        # the thing is heavier than it thought, and larger
        u = ease((f - s.DOWN_ - 1) / 10)
        if u > 0:
            low = dict(STAND, z=-0.44, mid=(-6, 0, 0), neck=(62, 0, 0), head=(-8, 0, 0), ears=1.0, paws=tuple(map(tuple, POSES["lie"]["paws"])))
            p = dict(change(dict(p), low, u), turn=(0, 0, 90))
        wag = max(0, f - s.OVER - 6)
        p = dict(p, ribs=1.0, jaw=float(path([(0, [0]), (s.HOLD - 10, [0]), (s.HOLD - 4, [0.8]), (s.HOLD, [0.1]), (84, [0.1])], f)[0]))
        p.update(tail=(-6 * u, 0, 0), up=float(lerp(p.get("up", 0.0), 26.0, u)), wag=24 * math.sin(wag * 0.5) * min(1, wag / 6))

        def held(st):
            """in its mouth; then it comes down over its head"""
            if f < s.HOLD:
                return dict(at=(s.PEGS[4], 0.42, s.HIGH - 0.02), hang=1, size=0.52)
            m = in_mouth(st)[:3, 3]
            v = min(1.0, (f - s.HOLD) / 3)
            m = lerp(np.array([s.PEGS[4], 0.42, s.HIGH - 0.02]), m + [0.03, -0.10, 0.04], v)
            k = float(ease((f - s.DOWN_ + 2) / (s.OVER - s.DOWN_ + 2)))
            wob = 0.05 * math.sin((f - s.OVER) * 0.62) * (f > s.OVER)
            at = np.add(lerp(np.array(m), np.array([x + 0.17 + 0.3 * wob, -0.06, 0.02]), k), [0, 0, 0.16 * math.sin(math.pi * k)])
            return dict(at=tuple(at), turn=(-24 * math.sin(math.pi * k) + 30 * wob, 14 * math.sin((f - s.HOLD) * 0.5) * (1 - k) + 40 * wob, 90 * k), hang=max(0.0, min(1 - 2.6 * k, (at[2] - 0.08) / 0.60)), full=float(sm(0.35, 1.0, k)) * (1 + 0.9 * wob), size=lerp(0.52, 0.66, k))

        return dict(kid=p, hide=held)

    def plant(s, a, C, A, y, f, name=""):
        return super().plant(a, C, A, y, f, name) if name == "hide" else floor(a, C, A, s.foot(y))

    def under(s, a, f):
        C, A = cel("c102", "pegs", 0, s.WIDE, H)
        k = lambda q: view(q, 1632, 540, 1.0)
        return over(a, k(C), np.clip(k(np.ascontiguousarray(A)), 0, 1))


def floor(a, C, A, foot, dark=0.42, lean=0.7):
    """on boards or earth: a shadow, and the dark where it touches"""
    s = np.maximum(shadow(A, foot, lean, 0.14, 6), 0.9 * cv2.GaussianBlur(np.roll(A, 9, 0) * (Y_ > foot - 40), (0, 0), 8)) * sm(foot - 60, foot - 20, Y_)
    return over(a * (1 - dark * np.clip(s, 0, 1)[..., None]), C, A)


@cut("c107", 144)
class C107(Wall):
    """a sheep! But for the tail"""

    PIC, LOOK, BLUR = "wall", (1632, 622, 1.18), 1.2
    AT, M, DOWN, SKYLINE = (900, 995), 980, 4, 930
    WHO = (kid, hide)
    ROWS = (("kid", ("kid",), 0.0), ("heap", ("hide",), 0.0))
    POP, BACK, IN = 26, 64, 92  # its head comes out; it looks round; the tail goes in

    def seen(s, name, f):
        return f < s.POP or name == "kid"

    def plant(s, a, C, A, y, f, name=""):
        if name == "kid" and f < s.POP:  # all there is to see of it is the tail
            A = A * (X_ < s.xy(0.0, 0)[0])
        return floor(a, C, A, s.foot(y - 0.10))

    def play(s, f):
        wob = 0.05 * math.sin((f + 26) * 0.62) + 0.02 * math.sin(f * 1.4)
        hug = float(ease((f - s.POP + 9) / 8))  # it gets up on its elbows and the wool closes round it
        heap = dict(at=(0.13 + 0.3 * wob - 0.05 * hug, -0.06 + 0.05 * hug, 0.02), turn=(30 * wob, 40 * wob, 90), full=(1.0 + 0.9 * wob) * (1 - 0.26 * hug), size=0.66)
        u = (f - s.POP) / 7
        low = dict(z=-0.44, mid=(-6, 0, 0), neck=(-14, 0, 0), paws=POSES["lie"]["paws"])
        p = stay("stand", 0, 0, 90)
        rise = ease((f - s.POP - 20) / 12)
        shake = math.sin(f * 1.9) * (1 - rise) * (0 < f - s.POP - 6 < 13)
        p = dict(p, **{k: lerp(v, p[k], rise) if k != "paws" else p[k] for k, v in low.items()}) if rise > 0.99 else dict(change(dict(p, **low), p, rise), at=(0, 0, 0), turn=(0, 0, 90))
        up = ease(u, "over") if u < 1 else 1.0
        p = add(p, neck=(24 * (1 - up), 0, 0), head=(20 * (1 - up), 26 * shake, 0))
        # over its shoulder: there is the tail. A moment. Then it is gone, and nobody has seen it
        back = path([(0, [0]), (s.BACK, [0]), (s.BACK + 9, [1]), (s.IN + 8, [1]), (s.IN + 20, [0]), (143, [0])], f)[0]
        us = path([(0, [0]), (s.IN + 16, [0]), (s.IN + 26, [1]), (143, [1])], f)[0]
        p = add(p, neck=(-6 * back, 0, -44 * back), head=(4 * back, 0, -66 * back - 40 * us))
        out = path([(0, [1]), (s.IN - 8, [1]), (s.IN + 4, [0]), (143, [0])], f)[0]
        shock = path([(0, [0]), (s.BACK + 7, [0]), (s.BACK + 11, [1]), (s.IN - 6, [0.7]), (s.IN + 4, [0]), (143, [0])], f)[0]
        flop = path([(0, [0.9]), (s.POP + 6, [0.1]), (s.BACK + 7, [0]), (s.BACK + 11, [0.8]), (s.IN, [0.3]), (143, [0])], f)[0]
        if f < s.POP:
            under = dict(p, **low, turn=(0, 0, 90))
            under.update(neck=(62, 0, 0), head=(-8, 0, 0), ears=1.0)
            return dict(hide=heap, kid=dict(under, ribs=1.0, up=26.0, wag=24 * math.sin(f * 0.5)))
        return dict(hide=heap, kid=worn(p, thick=1.12, out=float(out), wag=26 * math.sin(f * 0.42) * (f < s.BACK + 6), up=20.0, flop=float(flop), wide=0.8 * float(shock), brow=-float(shock), look=(-0.2, 0), eyes=blink(f, s.POP + 12, s.IN + 34), jaw=float(path([(0, [0]), (s.IN + 28, [0]), (s.IN + 33, [0.22]), (s.IN + 42, [0]), (143, [0])], f)[0])))
