"""5 狼来: the only thing it has is a fleece, and it takes it off.
6 羊皮落地: the wolves look up. And up."""

from cuts_0 import *
from cuts_c import row


class Cold(Scene):
    """the coldest night"""

    PIC, SUN, SNOWY, SKYLINE = "snownight", NIGHT, True, 600
    AIR = (-1.6, 0.4, 0)
    SINK, DARK = 9, 0.42

    def over(s, a, f):
        a = flakes(a, f, n=240, wind=-150, fall=80, op=0.7)
        return flakes(a, f, True, n=20, wind=-190, op=0.6)


def yellow(a, eyes, r=5.0, k=1.0):
    """eyes in the dark: [(x, y)]"""
    if not eyes:
        return a
    X = np.zeros((H, W), np.float32)
    for x, y in eyes:
        cv2.circle(X, (int(x * 16), int(y * 16)), int(r * 16), 1.0, -1, cv2.LINE_AA, 4)
    g = cv2.GaussianBlur(X, (0, 0), r * 2.2) * 3.0 + cv2.GaussianBlur(X, (0, 0), r * 7) * 5.0
    a = screen(a, np.float32([1.0, 0.78, 0.25]) * np.clip(g * 0.55 * k, 0, 0.8)[..., None])
    return over(a, np.float32([1.0, 0.90, 0.50]), X * k)


@cut("c501", 108)
class C501(Cold):
    """three shapes on the ridge, and six lights"""

    PIC, SKYLINE = "ridge", 640
    AT, M, DOWN = (1090, 560), 215, 2
    CREST = ((0, 240, 480, 720, 960, 1200, 1440, 1680, 1920), (612, 588, 562, 543, 537, 547, 567, 590, 612))
    WHO = (wolf1, wolf2, wolf3)
    ROWS = (("w3", ("wolf3",), 0.4), ("w2", ("wolf2",), 0.2), ("w1", ("wolf1",), 0.0))
    LENSMOVE = [(0, (960, 540, 1.0)), (107, (1010, 560, 1.10))]
    COME = dict(wolf1=(0.0, 38), wolf2=(2.05, 56), wolf3=(-2.15, 68))  # where, and when it stands there
    SHAPE = dict(NIGHT, key=(0.20, 0.22, 0.34), amb=(0.10, 0.11, 0.20), dark=(0.06, 0.07, 0.14), rim=(190, 210, 240))

    def play(s, f):
        q = {}
        for n, (x, b) in s.COME.items():
            p = gait(f / 24, "walk", 0.84, heading=-78, stop=b / 24, to=(x, dict(wolf1=0, wolf2=0.2, wolf3=0.4)[n], 0))
            u = ease((f - b) / 12)
            # up from behind the hill
            top = (s.AT[1] - np.interp(s.AT[0] + s.M * p["at"][0], *s.CREST)) / s.M
            p = dict(p, at=tuple(np.add(p["at"], [0, 0, top - 1.25 * (1 - ease((f - b + 34) / 32))])))
            q[n] = add(p, neck=(20 - 6 * u, 0, 0), head=(-14 + 2 * u, 0, 34 * u))
        return q

    def cels(s, h):
        s.SUN = s.SHAPE
        super().cels(h)
        st, E = s.set(), []
        for f in range(0, s.n, 2):
            q, e = s.play(f), []
            for n, p in st.cast.items():
                st.pose(p, q[n])
                for i in (0, 1):
                    P = p.E[i][0][0]
                    (x, y, z), (bx, by, bz) = st.px([st.at("head", P, p), st.at("head", (0, 0.1, 0), p)])
                    e.append((float(x), float(y), 1.0 if i == 0 else 0.55))
            E.append(e)
        h.keep("eyes", E)

    def plant(s, a, C, A, y, f, name=""):
        # the moon draws their backs; the hill hides what is behind it
        lit = np.clip(A - np.roll(np.roll(A, 3, 1), 3, 0), 0, 1)
        C = C + (0.55 * cv2.GaussianBlur(lit, (0, 0), 0.8) * A)[..., None] * np.float32([0.62, 0.72, 0.95])
        lip = sm(-1.5, 1.5, Y_ - np.interp(X_, *s.CREST) - 5 - 2 * np.sin(X_ / 41) - 1.2 * np.sin(X_ / 13)).astype(np.float32)
        return over(over(a, C, A), a, lip)

    def over(s, a, f):
        e = kept(s.name, "eyes")[f // 2]
        k = ease((f - 60) / 16)
        a = yellow(a, [(x, y) for x, y, w in e if w == 1.0], 4.6, float(k)) if k > 0 else a
        return super().over(a, f)


@cut("c502", 84)
class C502(Cold):
    """they close round the lamb. They are afraid as well, of something"""

    AT, M, DOWN = (980, 900), 440, 7
    LOOK, BLUR = (1296, 590, 1.15), 0.8
    WHO = (kid, big, lank, trim, low, lamb)
    ROWS = (("big", ("big",), 0.80), ("lank", ("lank",), 0.45), ("trim", ("trim",), 0.40), ("lamb", ("lamb",), 0.0), ("low", ("low",), -0.10), ("kid", ("kid",), -0.15))

    def play(s, f):
        u = ease((f - 8) / 26)
        v = 1 - u
        back = -8 * v
        q = dict(big=stay("stand", -0.25 - 0.35 * v, 0.80 + 0.2 * v, 58, neck=(-6, 0, 0)), lank=stay("stand", 0.62 + 0.5 * v, 0.45, 62, neck=(-8, 0, 0)), trim=stay("stand", -1.02 - 0.45 * v, 0.40, 72, neck=(-6, 0, 0)),
                 low=stay("stand", -0.62 - 0.4 * v, -0.10, 76), lamb=stay("cower", -0.16, 0.0, 70), kid=stay("stand", 0.52, -0.15, 82, neck=(-6, 0, 0)))  # fmt: skip
        for i, (n, p) in enumerate(q.items()):
            q[n] = add(p, z=0.004 * math.sin(f * 2.1 + i), at=(0, 0.015 * math.sin(f * 0.6 + i) * v, 0), head=(0, 0, -10 * u))
        q["kid"] = worn(q["kid"], wide=0.9, brow=-1.0, flop=0.8, look=(0.4, 0))
        return q


@cut("c503", 96)
class C503(Cold):
    """slowly. There is no hurry"""

    AT, M, DOWN = (960, 930), 600, 5
    LOOK, BLUR = (1736, 590, 1.2), 1.0
    WHO = (wolf1, wolf2, wolf3)
    ROWS = (("w3", ("wolf3",), 1.1), ("w2", ("wolf2",), 0.7), ("w1", ("wolf1",), 0.0))
    LENSMOVE = [(0, (960, 540, 1.0)), (95, (985, 560, 1.06))]

    def play(s, f):
        q = {}
        for i, (n, x, y, v) in enumerate((("wolf1", 0.42, 0.0, 0.40), ("wolf2", 1.05, 0.7, 0.36), ("wolf3", -0.62, 1.1, 0.36))):
            p = gait(f / 24 + i * 0.4, "walk", 0.84, speed=v, heading=-62 - 8 * i, phase=0.3 * i)
            p = dict(p, at=(x + 0.45 - v * f / 24 * 0.8, y - v * f / 24 * 0.25, 0))
            q[n] = add(p, neck=(36, 0, 0), head=(-26, 0, 16), z=-0.05)
        lip = path([(0, [0]), (40, [0]), (52, [1]), (96, [1])], f)[0]
        q["wolf1"]["jaw"] = 0.30 * float(lip)
        return q


@cut("c504", 144)
class C504(Cold):
    """the wolves. The lamb. The fleece. It makes up its mind"""

    AT, M, DOWN = (900, 1360), 1560, 3
    LOOK, BLUR = (1096, 640, 1.8), 6.0
    WHO, ROWS = (kid,), (("kid", ("kid",), 0.0),)

    def play(s, f):
        # right: wolves; down left: the lamb; its own shoulder; and right again
        yaw = path([(0, [0]), (26, [0]), (34, [-62]), (54, [-62]), (62, [-40]), (94, [-40]), (104, [4]), (144, [4])], f)[0]
        dn = path([(0, [0]), (26, [0]), (34, [14]), (54, [14]), (62, [26]), (94, [26]), (104, [-4]), (144, [-4])], f)[0]
        shut = path([(0, [1]), (80, [1]), (85, [0]), (98, [0]), (103, [1]), (144, [1])], f)[0]
        fear = path([(0, [1]), (60, [0.8]), (84, [0.4]), (104, [0]), (144, [0])], f)[0]
        sigh = path([(0, [0]), (86, [0]), (92, [1]), (102, [0]), (144, [0])], f)[0]
        p = stay("stand", 0.0, 0.0, 52, neck=(-4 + 0.5 * dn + 5 * sigh, 0, 0.4 * yaw), head=(4 + 0.5 * dn, 0, 0.6 * yaw + 8))
        p = add(p, z=0.004 * math.sin(f * 2.4) * float(fear))
        return dict(kid=worn(p, wide=float(0.85 * fear), brow=float(-1.0 * fear + 0.9 * (1 - fear) * (f > 100)), eyes=float(shut), flop=0.8 * float(fear), look=(0.3 if f < 26 else 0, 0)))


@cut("c505", 144)
class C505(Cold):
    """out of the flock, out of the fleece. This small"""

    AT, M, DOWN = (960, 915), 330, 8
    WHO = (kid, hide, wolf1, wolf2, wolf3)
    ROWS = (("w3", ("wolf3",), 0.95), ("w1", ("wolf1",), 0.35), ("w2", ("wolf2",), -0.25), ("hide", ("hide",), 0.0), ("kid", ("kid",), 0.0))
    OFF = 58  # the fleece slides
    LENSMOVE = [(0, (960, 556, 1.04)), (60, (960, 556, 1.04)), (143, (960, 575, 1.07))]

    def play(s, f):
        t = f / 24
        p = gait(t, "walk", 0.42, heading=90, stop=84 / 24, to=(-0.28, 0, 0))
        low = 1 - ease((f - 84) / 10)
        x = p["at"][0]
        slide = ease((f - s.OFF) / 16)
        up = ease((f - 90) / 12)
        p = add(p, neck=(10 * low - 8 * up, 0, 0), head=(4 * low, 0, 0))
        on = 1 - sm(0.45, 0.60, slide)
        q = dict(p, coat=float(on > 0.5), hood=1.0 - float(ease((f - s.OFF) / 7)), out=1.0 if f > s.OFF + 4 else 0.0, slip=(0.0, 0.55 * float(slide)), brow=0.9 * float(up), up=-10 + 24 * float(up), ribs=0.8, flop=0.3)
        i = s.OFF + 9
        x0 = -0.28 - 1.02 * (84 - i) / 84 * 1.9
        u = np.clip((f - i) / 8, 0, 1)
        fall = u * u
        h = dict(at=(x0 - 0.14, 0.0, 0.34 * (1 - fall) + 0.01), turn=(-30 * (1 - u), 0, 100), flat=0.25 + 0.60 * float(ease((f - i - 5) / 9)), size=0.46)
        w = {}
        for k, (n, wx, wy, a) in enumerate((("wolf1", 1.15, 0.35, -86), ("wolf2", 1.90, -0.25, -82), ("wolf3", 2.02, 0.95, -84))):
            stopped = ease((f - 64 - 5 * k) / 14)
            z = gait(t, "walk", 0.84, speed=0.42, heading=a, stop=(70 + 6 * k) / 24, to=(wx, wy, 0), phase=0.3 * k)
            tilt = path([(0, [0]), (108 + 5 * k, [0]), (116 + 5 * k, [1]), (144, [1])], f)[0]
            w[n] = add(z, neck=(26 - 10 * stopped, 0, 0), head=(-18 + 6 * stopped, (13 if k == 0 else 0) * tilt, 0))
        return dict(kid=q, hide=h, **w)

    def seen(s, name, f):
        return name != "hide" or f >= s.OFF + 9

    def under(s, a, f):
        P = [(*s.xy(x, y - 0.02), 1.0, (x + 1.95) / 1.66 * 84) for x, y in row(15, -2.7, -0.42)]
        return tracks(a, P, 9, f, dark=0.55)


@cut("c506", 72)
class C506(Cold):
    """all its teeth. All its ribs"""

    AT, M, DOWN = (800, 1120), 1240, 3
    LOOK, BLUR = (1096, 640, 1.7), 5.0
    WHO, ROWS = (kid,), (("kid", ("kid",), 0.0),)
    LENSMOVE = [(0, (960, 540, 1.0)), (71, (1000, 520, 1.10))]

    def play(s, f):
        go = ease((f - 10) / 8)
        bark = path([(0, [0.0]), (10, [0.1]), (18, [0.8]), (28, [0.55]), (34, [0.95]), (46, [0.6]), (52, [0.9]), (72, [0.7])], f)[0]
        p = change(stay("stand", -0.10, 0, 68), stay("snarl", -0.10, 0, 68, neck=(-16, 0, 0), head=(6, 0, -10)), go)
        p = add(p, z=0.006 * math.sin(f * 2.7) * go)
        return dict(kid=dict(p, jaw=float(bark), ribs=1.0, brow=0.9 * float(go), up=30.0, ears=0.8 * float(go)))


@cut("c507", 60)
class C507(Cold):
    """one swing of a head is enough"""

    AT, M, DOWN = (1090, 905), 520, 6
    LOOK, BLUR = (1296, 590, 1.15), 0.8
    WHO = (kid, wolf1)
    ROWS = (("wolf", ("wolf1",), 0.06), ("kid", ("kid",), 0.0))
    HIT, LAND = 18, 32

    def play(s, f):
        u = f - s.HIT
        lunge = path([(0, [0]), (s.HIT - 9, [-0.25]), (s.HIT, [1]), (s.HIT + 10, [0.8]), (60, [0.25])], f)[0]
        w = stay("stand", 0.66 - 0.36 * lunge, 0.06, -88, neck=(30 + 6 * lunge, 0, 26 * lunge), head=(-10 * lunge, 24 * lunge, 34 * lunge), jaw=0.45 * float(max(0, lunge)))
        w = add(w, mid=(6 * lunge, 0, 0))
        if u < 0:
            k = dict(stay("snarl", -0.30, 0, 88), jaw=0.8)
        else:
            v = min(1.0, u / (s.LAND - s.HIT))
            j = min(1.0, max(0.0, (f - s.LAND) / 12))
            k = stay("cower", -0.30 - 0.95 * ease(v, "out") - 0.28 * ease(j, "out"), 0, 88, neck=(10, 0, 0), head=(10, 0, 30))
            k["turn"] = (0.0, -74.0 * ease(v, "io"), 88.0)
            k["z"] = k.get("z", 0) + 0.34 * math.sin(math.pi * v) + 0.10 * ease(v)
            k["eyes"] = 0.0
        return dict(kid=dict(k, ribs=1.0, brow=0.6), wolf1=w)

    def over(s, a, f):
        x, y = s.xy(-1.28, 0)
        b = [(s.LAND - 1 + i, x - 26 * i, y - 6, 1.0 - 0.10 * i, -1) for i in range(5)]
        q = puff(f, b, [(0.62, 0.68, 0.88), (0.50, 0.57, 0.80), (0.40, 0.46, 0.70), (0.33, 0.38, 0.60)], seed=5)
        a = over(a, *q) if q else a
        a = over(a, np.float32([0.68, 0.74, 0.92]), crumbs(f, [(s.LAND, x, y - 8, 26, (-260, -420), 260, 8.0)]))
        if s.HIT <= f < s.HIT + 3:
            a = np.clip(a * 1.25 + 0.06, 0, 1)
        return super().over(a, f)


class Rising(Cold):
    """on its feet again"""

    AT, M, DOWN = (900, 960), 900, 5
    LOOK, BLUR = (1096, 620, 1.5), 3.0
    WHO, ROWS = (kid,), (("kid", ("kid",), 0.0),)
    X = -0.10

    def down(s, f=0):
        """on its side in the snow"""
        p = stay("sleep", s.X, 0, 74, neck=(16, 0, 0), head=(10, 0, -16))
        return add(p, z=0.006 * math.sin(f * 0.5))

    def rise(s, f, a, b, shake=1.0):
        """first the forelegs, then all of it"""
        u, v = ease((f - a) / (b - a) * 1.6), ease(((f - a) / (b - a) - 0.45) / 0.55)
        half = stay("sit", s.X, 0, 74, neck=(24, 0, 0), head=(4, 0, -12))
        full = stay("stand", s.X, 0, 74, neck=(16, 0, 0), head=(-6, 0, -14))
        p = change(change(s.down(f), half, u), full, v)
        return add(p, z=0.008 * math.sin(f * 2.6) * shake * (0 < v), neck=(1.5 * math.sin(f * 2.2) * shake, 0, 0))


@cut("c508", 108)
class C508(Rising):
    """it gets up"""

    def play(s, f):
        p = s.rise(f, 26, 72)
        shake = (70 < f < 92) * math.sin(f * 1.8)
        p = add(p, head=(0, 22 * shake, 0), neck=(0, 6 * shake, 0))
        eyes = path([(0, [0]), (14, [0]), (24, [0.6]), (60, [0.8]), (108, [1])], f)[0]
        up = ease((f - 88) / 10)
        return dict(kid=dict(add(p, neck=(-14 * up, 0, 0)), ribs=1.0, eyes=float(eyes), brow=0.9 * float(ease((f - 60) / 20)), ears=0.7, jaw=0.45 * float(up), up=-20 + 40 * float(up)))


@cut("c509", 48)
class C509(Cold):
    """and again it is down. This time we only see the shadow of it"""

    AT, M, DOWN = (1000, 905), 520, 6
    LOOK, BLUR = (1296, 590, 1.15), 0.8
    WHO = (kid, wolf1, wolf2)
    ROWS = (("w1", ("wolf1",), 0.35), ("kid", ("kid",), 0.0), ("w2", ("wolf2",), -0.30))
    HIT = 14

    def play(s, f):
        u = path([(0, [-0.2]), (s.HIT - 6, [-0.3]), (s.HIT, [1]), (s.HIT + 10, [0.8]), (48, [0.4])], f)[0]
        w = stay("stand", 0.95 - 0.30 * u, -0.30, -88, neck=(30, 0, -20 * u), head=(-6, -18 * u, -26 * u), jaw=0.4 * float(max(0, u)))
        v = np.clip((f - s.HIT) / 9, 0, 1)
        k = change(stay("snarl", -0.05, 0, 88), stay("sleep", -0.62, 0, 88, neck=(16, 0, 0), head=(12, 0, 20)), ease(v, "out"))
        k["at"] = (lerp(-0.05, -0.62, ease(v, "out")), 0, 0)
        k = add(k, z=0.16 * math.sin(math.pi * v))
        return dict(kid=dict(k, ribs=1.0, eyes=1.0 if f < s.HIT else 0.0, ears=0.8), wolf1=stay("stand", 1.05, 0.35, -86, neck=(24, 0, 0), head=(-12, 0, 0)), wolf2=w)

    def over(s, a, f):
        x, y = s.xy(-0.62, 0)
        q = puff(f, [(s.HIT + 6 + i, x - 20 * i, y - 6, 1.1 - 0.12 * i, 0) for i in range(4)], [(0.62, 0.68, 0.88), (0.50, 0.57, 0.80), (0.40, 0.46, 0.70), (0.33, 0.38, 0.60)], seed=7)
        a = over(a, *q) if q else a
        a = over(a, np.float32([0.68, 0.74, 0.92]), crumbs(f, [(s.HIT + 6, x, y - 8, 24, (-160, -400), 280, 8.0)], seed=6))
        return super().over(a, f)


@cut("c510", 144)
class C510(Rising):
    """nobody would blame it for staying down"""

    WHO = (kid, wolf1)
    ROWS = (("kid", ("kid",), 0.0), ("wolf", ("wolf1",), -0.55, 2))
    AT = (860, 940)

    def play(s, f):
        p = s.rise(f, 46, 112, 1.6)
        slip_ = path([(0, [0]), (70, [0]), (76, [1]), (86, [0]), (144, [0])], f)[0]  # one leg gives way
        p = add(p, z=-0.05 * slip_, neck=(12 * slip_, 0, 0))
        eyes = path([(0, [0]), (28, [0]), (44, [0.5]), (72, [0.5]), (76, [0]), (86, [0.6]), (144, [0.85])], f)[0]
        w = stay("stand", 0.98, -0.55, -90, neck=(20, 0, 0))
        w = add(w, at=(-0.10 * ease((f - 100) / 30), 0, 0))
        return dict(kid=dict(p, ribs=1.0, eyes=float(eyes), brow=-0.3 + 0.9 * float(ease((f - 96) / 20)), ears=0.7, up=-30.0), wolf1=w)


# 6 ------------------------------------------------------------------------------------------------------
@cut("c601", 84)
class C601(Cold):
    """fump. Another fleece has come down behind it, and the paws beside that are not hooves"""

    AT, M, DOWN = (960, 930), 900, 4
    LOOK, BLUR = (1536, 620, 1.5), 3.0
    WHO = (hide, elder, lank)
    ROWS = (("wool", ("lank",), 0.18, 60), ("legs", ("elder",), 0.18, 2), ("hide", ("hide",), 0.0))
    LAND = 30

    def seen(s, name, f):
        return dict(wool=f < s.LAND, legs=f >= s.LAND - 12, hide=f >= s.LAND - 12)[name]

    def slide(s, f):
        """the fleece goes back along it and off over its tail -> how far, where, how high"""
        v = float(np.clip((f - s.LAND + 12) / 12, 0, 1))
        return v, 0.95 - 1.37 * float(ease(v)), 0.60 * (1 - max(0.0, 2 * v - 1) ** 2) + 0.01

    def plant(s, a, C, A, y, f, name=""):
        if name != "hide":  # a sheep where it still lies, and before it what was under it
            v, x, _ = s.slide(f // 2 * 2)
            line = 960 + (x + 0.25 - 1.2 * v * v) * s.M
            m = sm(line + 14, line - 14, X_ + 0.25 * (Y_ - 540)).astype(np.float32)
            A = A * (m if name == "wool" else 1 - m)
        return super().plant(a, C, A, y, f, name)

    def play(s, f):
        v, x, z = s.slide(f)
        h = dict(at=(x, 0.0, z), turn=(-30 * math.sin(math.pi * v), 26 * (1 - v), 70), flat=0.15 + 0.7 * float(ease((f - s.LAND + 2) / 9)), size=0.80)
        step = ease((f - s.LAND - 18) / 14)
        e = stay("stand", 0.30, 0.18, 90, paws=((0, -0.14 * step, 0.10 * math.sin(math.pi * step), 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)))
        return dict(hide=h, elder=e, lank=stay("stand", 0.30, 0.18, 90))

    def over(s, a, f):
        x, y = s.xy(-0.42, 0)
        q = puff(f, [(s.LAND, x - 60, y, 1.1, -1), (s.LAND, x + 60, y, 1.1, 1), (s.LAND + 1, x, y, 0.9, 0)], [(0.62, 0.68, 0.88), (0.50, 0.57, 0.80), (0.40, 0.46, 0.70), (0.33, 0.38, 0.60)], seed=4)
        return super().over(over(a, *q) if q else a, f)


@cut("c602", 108)
class C602(Cold):
    """one, two. And then one as large as a tent, and a paw like a tree stump"""

    AT, M, DOWN = (960, 948), 1010, 5  # legs, no heads: who they are is not said yet
    LOOK, BLUR = (1536, 640, 1.7), 4.5
    SUN = dict(NIGHT, sun=(0.40, 0.55, -0.73))  # no odd shadow on that large belly
    WHO = (hide, functools.partial(hide, "hide2"), functools.partial(hide, "hide3"), bear, lynx, badger, big, trim, low)
    ROWS = (("trim", ("trim",), 0.50, 60), ("lynx", ("lynx",), 0.50, 2), ("low", ("low",), 0.40, 60), ("badger", ("badger",), 0.40, 2), ("big", ("big",), 0.35, 60), ("bear", ("bear",), 0.35), ("hide2", ("hide2",), 0.10), ("hide", ("hide",), 0.0), ("hide3", ("hide3",), -0.05))
    A, B, C = 12, 34, 64

    def seen(s, name, f):
        T = dict(hide=s.A, hide2=s.B, hide3=s.C)
        if name in T:
            return f >= T[name] - 9
        b, wool = s.UNDER[name]
        return f < b if wool else f >= b - 8

    # a sheep below the edge of the falling fleece, and above it what was under it
    UNDER = dict(trim=(A, 1), lynx=(A, 0), low=(B, 1), badger=(B, 0), big=(C, 1), bear=(C, 0))

    def plant(s, a, C, A, y, f, name=""):
        if name in s.UNDER:
            b, wool = s.UNDER[name]
            u = float(np.clip((f // 2 * 2 - b + 9) / 9, 0, 1))
            line = s.AT[1] - (1.2 * (1 - u * u) + 0.22) * s.M + 30 * np.sin(X_ / 70) if u < 1 else H + 99.0
            m = sm(-14, 14, Y_ - line).astype(np.float32)
            A = A * (m if wool else 1 - m)
        return super().plant(a, C, A, y, f, name)

    def play(s, f):
        q = {}
        for n, b, x, y, z, a in (("hide", s.A, -0.62, 0.0, 0.50, 60), ("hide2", s.B, 0.66, 0.10, 0.40, 120), ("hide3", s.C, 0.02, -0.08, 1.12, 84)):
            u = np.clip((f - b + 9) / 9, 0, 1)
            q[n] = dict(at=(x, y, 1.2 * (1 - u * u) + 0.01), turn=(-30 * (1 - u), 24 * (1 - u), a), flat=0.15 + 0.7 * float(ease((f - b + 1) / 10)), size=z)
        step = path([(0, [0]), (s.C + 10, [0]), (s.C + 24, [1]), (108, [1])], f)[0]
        q["bear"] = stay("stand", 0.40 - 0.10 * step, 0.35, 88, paws=((0, -0.22 * step, 0.18 * math.sin(math.pi * step), 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)))
        q["lynx"] = stay("stand", -0.80, 0.50, 90)
        q["badger"] = stay("stand", 0.98, 0.36, 90)
        for n, m in (("trim", "lynx"), ("low", "badger")):
            q[n] = dict(q[m])
        q["big"] = stay("stand", 0.40, 0.35, 88)
        return q

    def over(s, a, f):
        N = [(0.62, 0.68, 0.88), (0.50, 0.57, 0.80), (0.40, 0.46, 0.70), (0.33, 0.38, 0.60)]
        B = []
        for b, x, k in ((s.A, -0.62, 0.9), (s.B, 0.66, 0.8), (s.C, 0.0, 2.2)):
            px, py = s.xy(x, 0)
            B += [(b, px - 60 * k, py, k, -1), (b, px + 60 * k, py, k, 1)]
        q = puff(f, B, N, seed=8)
        a = over(a, *q) if q else a
        a = super().over(a, f)
        k = f - s.C
        return view(a, 960, 540 + 9 * math.exp(-k / 4) * math.sin(k * 2.2), 1.02) if 0 <= k < 16 else view(a, 960, 540, 1.02)


@cut("c603", 120)
class C603(Cold):
    """what do the wolves see, over the head of a very small fox?"""

    AT, M, DOWN = (960, 960), 640, 5
    LOOK, BLUR = (1736, 590, 1.3), 1.4
    WHO = (wolf1, wolf2, wolf3)
    ROWS = (("w3", ("wolf3",), 0.80), ("w2", ("wolf2",), 0.55), ("w1", ("wolf1",), 0.0))

    def play(s, f):
        q = {}
        for i, (n, x, y, a) in enumerate((("wolf1", -0.05, 0.0, -48), ("wolf2", -1.0, 0.55, -36), ("wolf3", 0.95, 0.80, -56))):
            b = 18 + 7 * i
            up = path([(-24, [0]), (b, [0]), (b + 34, [0.75]), (b + 56, [1]), (120, [1])], f)[0]
            shrink = path([(0, [0]), (b + 40, [0]), (b + 60, [1]), (120, [1])], f)[0]
            p = stay("stand", x, y, a, neck=(24 - 44 * up, 0, 0), head=(-14 - 22 * up, 0, 22))
            q[n] = add(p, z=-0.09 * shrink, mid=(0, 0, 0), at=(0.10 * shrink, 0.05 * shrink, 0))
            q[n]["ears"] = 0.95 * float(shrink)
            q[n]["wide"] = float(shrink)
        return q

    def over(s, a, f):
        # something gets up between them and the moon. It has a very large head, and round ears
        k = ease((f - 24) / 56)
        g = lambda y, w: np.exp(-(((Y_ - y) / w) ** 2))
        edge = -760 + 2900 * k + 330 * g(560, 250) + 110 * g(330, 62) + 110 * g(800, 62) + 10 * np.sin(Y_ / 23)
        m = sm(46, -46, X_ - edge)
        a = a * (1 - 0.50 * m[..., None] * np.float32([1.0, 0.95, 0.80]))
        return super().over(a, f)


@cut("c604", 60)
class C604(Cold):
    """gone, with their tails between their legs"""

    AT, M, DOWN = (960, 860), 400, 7
    WHO = (wolf1, wolf2, wolf3)
    ROWS = (("w3", ("wolf3",), 0.9), ("w2", ("wolf2",), 0.45), ("w1", ("wolf1",), 0.0))

    def play(s, f):
        q = {}
        for i, (n, x, y) in enumerate((("wolf1", -0.55, 0.0), ("wolf2", 0.35, 0.45), ("wolf3", -1.25, 0.9))):
            p = gait(max(0, f - 2 * i) / 24, "run", 0.84, speed=3.4, heading=90, at=(x, y, 0), phase=0.3 * i)
            q[n] = dict(add(p, neck=(10, 0, 0)), ears=1.0, up=-70.0, wag=0)
        return q

    def over(s, a, f):
        B, r = [], np.random.default_rng(4)
        for x, y, i in ((-0.55, 0.0, 0), (0.35, 0.45, 1), (-1.25, 0.9, 2)):
            b = 2 * i
            while b < 46:  # a heavy push of the hind feet, a light touch of the forefeet
                for d, k in ((0, 0.85), (5, 0.40)):
                    j = b + d + int(r.integers(-1, 2))
                    px, py = s.xy(x + 3.4 * max(0, j - 2 * i) / 24 - 0.3 + r.uniform(-0.12, 0.12), y)
                    B.append((max(0, j), px, py, k * r.uniform(0.7, 1.15) * s.big(y) / s.M, -1))
                b += 11
        q = puff(f, B, [(0.62, 0.68, 0.88), (0.50, 0.57, 0.80), (0.40, 0.46, 0.70), (0.33, 0.38, 0.60)], seed=9)
        return super().over(over(a, *q) if q else a, f)
