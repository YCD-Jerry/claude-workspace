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

    @staticmethod
    def thrown(x, y=0.30):
        """what it has thrown off lies where it fell, from now on"""
        return dict(at=(x, y, 0.01), turn=(0, 0, 100), flat=0.85, size=0.46)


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
            p = gait(f / 24, "walk", 0.84, heading=-62, stop=b / 24, to=(x, dict(wolf1=0, wolf2=0.2, wolf3=0.4)[n], 0))
            u = ease((f - b) / 12)
            climb = min(max((b - 2 - f) / 50, 0.0), 1.0)  # how much of the way up is still before it
            # up from behind the hill
            top = (s.AT[1] - np.interp(s.AT[0] + s.M * p["at"][0], *s.CREST)) / s.M
            bob = 0.035 * abs(math.sin(f * 0.42 + x)) * min(1.0, 4 * climb)
            p = dict(p, at=tuple(np.add(p["at"], [0.42 * climb, 0, top - 1.30 * climb - 0.25 * climb * (1 - climb) - bob])))
            p = dict(p, turn=(-13 * min(1.0, 3 * climb), 0, -62))
            q[n] = add(p, neck=(20 - 6 * u, 0, 0), head=(-14 + 2 * u, 0, 22 * u))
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
        come = lambda n, x, y, a, z, v, end: (n, gait(f / 24, "walk", z, speed=v, heading=a, stop=end / 24, to=(x, y, 0)))
        q = dict((come("big", -0.25, 0.80, 58, 0.98, 0.34, 26), come("trim", -1.02, 0.40, 72, 0.60, 0.36, 30), come("low", -0.62, -0.10, 76, 0.42, 0.32, 28)),
                 lank=change(stay("stand", 1.06, 0.66, 62), dict(STAND), (f - 2) / 30, -0.46, 0.80), lamb=stay("cower", -0.16, 0.0, 70), kid=stay("stand", 0.52, -0.15, 82, neck=(-6, 0, 0)))  # fmt: skip
        for i, (n, p) in enumerate(q.items()):
            q[n] = add(p, z=0.004 * math.sin(f * 2.1 + i), neck=(dict(big=-6, trim=-6, lank=-8).get(n, 0), 0, 0), head=(0, 0, -10 * u))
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
        for i, (n, x, y, v) in enumerate((("wolf1", 0.72, 0.0, 0.40), ("wolf2", 1.95, 0.75, 0.36), ("wolf3", -0.62, 1.05, 0.36))):
            p = gait(f / 24 + i * 0.4, "walk", 0.84, speed=v, heading=-62 - 8 * i, phase=0.3 * i)
            p = dict(p, at=(x + 0.45 - v * f / 24 * 0.8, y - v * f / 24 * 0.25, 0))
            q[n] = add(p, neck=(36, 0, 0), head=(-26, 0, 16), z=-0.05)
        lip = path([(0, [0]), (40, [0]), (52, [1]), (96, [1])], f)[0]
        q["wolf1"]["jaw"] = 0.30 * float(lip)
        return q


@cut("c504", 144)
class C504(Cold):
    """the wolves. The lamb. The fleece. It makes up its mind"""

    AT, M, DOWN = (1090, 1270), 1380, 3
    LOOK, BLUR = (1096, 640, 1.8), 6.0
    WHO = (kid, lamb, big, trim)
    ROWS = (("far", ("big", "trim"), 1.0, 60), ("lamb", ("lamb",), 0.06), ("kid", ("kid",), 0.0))
    SOFT = dict(far=5.0)

    def play(s, f):
        # right: wolves; over its shoulder: the lamb, close against it; what it has on; and right again
        yaw = path([(0, [0]), (26, [0]), (35, [-112]), (58, [-112]), (68, [-56]), (94, [-56]), (104, [4]), (144, [4])], f)[0]
        dn = path([(0, [0]), (26, [0]), (35, [18]), (58, [18]), (68, [28]), (94, [28]), (104, [-4]), (144, [-4])], f)[0]
        shut = path([(0, [1]), (80, [1]), (85, [0]), (98, [0]), (103, [1]), (144, [1])], f)[0]
        fear = path([(0, [1]), (60, [0.8]), (84, [0.4]), (104, [0]), (144, [0])], f)[0]
        sigh = path([(0, [0]), (86, [0]), (92, [1]), (102, [0]), (144, [0])], f)[0]
        p = stay("stand", 0.0, 0.0, 52, neck=(-4 + 0.5 * dn + 5 * sigh, 0, 0.4 * yaw), head=(4 + 0.5 * dn, 0, 0.6 * yaw + 8), thick=1.16)
        p = add(p, z=0.004 * math.sin(f * 2.4) * float(fear))
        l = add(stay("cower", -0.66, 0.06, 78, neck=(-26, 0, 0), head=(-16, 0, -14)), z=0.005 * math.sin(f * 2.7))
        return dict(big=stay("stand", -0.42, 1.0, 62), trim=stay("stand", -1.20, 0.80, 70), lamb=dict(l, eyes=blink(f, 74), ears=0.5), kid=worn(p, wide=float(0.85 * fear), brow=float(-1.0 * fear + 0.9 * (1 - fear) * (f > 100)), eyes=float(shut), flop=0.8 * float(fear), look=(0.3 if f < 26 else 0, 0)))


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
        for k, (n, wx, wy, a) in enumerate((("wolf1", 1.06, 0.35, -86), ("wolf2", 2.18, -0.25, -82), ("wolf3", 2.62, 1.00, -84))):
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


def hurl(base, x, z, turn, y=0.0, size=0.42, up=0.70, **more):
    """an animal in the air or on its side: where the middle of its body is, and how it is turned round that. turn: (nose down, over on its side, heading)"""
    c = rot(*turn)[:3, :3] @ [0, 0, up * size]
    return dict(base, at=(x - c[0], y - c[1], z - c[2]), turn=turn, **more)


def steps(f, x, at, size, *paws):
    """four paws that stay where they are while the body goes from place to place, for an animal that looks left. x: where the body is now, at: where it was when
    the paws were set down; for each paw [(from frame, to frame, where the body stands over it), ..]"""
    P = []
    for S in paws:
        w, h = at, 0.0
        for a, b, to in S:
            u = min(max((f - a) / (b - a), 0.0), 1.0)
            w, h = lerp(w, to, u * u * (3 - 2 * u)), max(h, 0.20 * math.sin(math.pi * u))
        P.append((0.0, (w - x) / size, h, 60 * h))
    return tuple(P)


LIMP = dict(STAND, neck=(26, 0, 0), head=(20, 0, 0), ears=0.9, eyes=0.0, up=-40.0, flat=0.6, paws=((0, -0.16, 0.14, 26), (0, -0.30, 0.06, 26), (0, 0.10, 0.12, 30), (0, 0.24, 0.05, 30)))  # legs that nobody holds
FAR = [(0.62, 0.68, 0.88), (0.50, 0.57, 0.80), (0.40, 0.46, 0.70), (0.33, 0.38, 0.60)]  # flying snow at night


@cut("c507", 60)
class C507(Cold):
    """one swing of a head is enough"""

    AT, M, DOWN = (1090, 905), 520, 6
    LOOK, BLUR = (1296, 590, 1.15), 0.8
    WHO = (kid, wolf1, hide)
    ROWS = (("hide", ("hide",), 0.22, 60), ("kid", ("kid",), 0.06), ("wolf", ("wolf1",), 0.0))
    HIT, LAND = 18, 32

    def play(s, f):
        h = s.HIT
        x = path([(0, [1.14]), (4, [1.14]), (h - 6, [1.25]), (h - 2, [1.06]), (h, [0.82]), (h + 6, [0.62]), (60, [0.65])], f)[0]
        nk = path([(0, [20]), (4, [20]), (h - 6, [58]), (h, [48]), (h + 2, [24]), (h + 4, [-6]), (h + 7, [-20]), (h + 13, [-12]), (h + 27, [26]), (60, [30])], f)[0]
        hd = path([(0, [-10]), (h - 6, [-14]), (h, [-30]), (h + 5, [-34]), (h + 13, [-8]), (h + 27, [2]), (60, [4])], f)[0]
        low = path([(0, [0]), (4, [0]), (h - 6, [1]), (h + 1, [0]), (60, [0])], f)[0]
        w = stay("stand", x, 0.0, -88, neck=(nk, 0, 0), head=(hd, 0, 0), z=-0.10 * low, mid=(5 * low, 0, 0), jaw=0.35 * float(sm(h - 8, h - 2, f) * (1 - sm(h + 4, h + 14, f))), ears=0.7)
        w["paws"] = steps(f, x, 1.14, 0.86, [(h - 5, h + 1, 0.64)], [(h - 2, h + 5, 0.68)], [(h + 3, h + 11, 0.66)], [(h + 9, h + 17, 0.60)])
        if f < h:
            k = add(stay("snarl", -0.40, 0.06, 88), z=0.006 * math.sin(f * 2.7), at=(0.03 * ease((f - 4) / 10), 0, 0))
            k["jaw"] = float(path([(0, [0.75]), (6, [0.4]), (12, [0.8]), (h, [0.8])], f)[0])
        else:
            v = min(1.0, (f - h) / (s.LAND - h))
            j = float(ease((f - s.LAND) / 14, "out"))
            hop = max(0.0, math.sin(math.pi * min(1.0, (f - s.LAND) / 6))) if f > s.LAND else 0.0
            k = hurl(mix(dict(stay("snarl"), neck=(40, 0, 0), head=(26, 0, 0), eyes=0.0), LIMP, ease(v * 2.2)), -0.37 - 0.88 * v - 0.20 * j, 0.30 + 1.62 * v - 1.80 * v * v - 0.03 * j + 0.05 * hop, (-46 * math.sin(math.pi * min(1, v * 0.9)), 88 * float(ease(v)), 88 + 10 * j), 0.06)
        return dict(kid=dict(k, ribs=1.0, brow=0.6), wolf1=w, hide=s.thrown(-0.95, 0.22))

    def under(s, a, f):
        P = [(*s.xy(-1.22 - 0.018 * i, 0.02), 1.5 - 0.04 * i, s.LAND + i) for i in range(14)]  # the furrow it leaves
        return tracks(a, P, 15, f, dark=0.55)

    def over(s, a, f):
        x, y = s.xy(-1.26, 0)
        q = puff(f, [(s.LAND + i, x - 22 * i, y - 6, 1.35 - 0.12 * i, 0 if i < 2 else -1) for i in range(6)], FAR, seed=5)
        a = over(a, *q) if q else a
        a = over(a, np.float32([0.68, 0.74, 0.92]), crumbs(f, [(s.LAND, x, y - 8, 34, (-160, -470), 300, 9.0)]))
        if s.HIT <= f < s.HIT + 2:
            a = np.clip(a * 1.25 + 0.06, 0, 1)
        k = f - s.LAND
        a = super().over(a, f)
        return view(a, 960, 540 + 8 * math.exp(-k / 4) * math.sin(k * 2.4), 1.02) if 0 <= k < 14 else view(a, 960, 540, 1.02)


class Rising(Cold):
    """on its feet again"""

    AT, M, DOWN = (900, 960), 900, 5
    LOOK, BLUR = (1096, 620, 1.5), 3.0
    WHO = (kid, hide)
    ROWS = (("hide", ("hide",), 0.34, 60), ("kid", ("kid",), 0.0))
    SOFT = dict(hide=1.2)
    X = -0.10

    ROLL = (14, 30)

    def down(s, f=0):
        """on its side in the snow, then on its belly"""
        p = dict(stay("sleep", s.X, 0, 74, neck=(16, 0, 0), head=(10, 0, -16)))
        u = 1 - float(ease((f - s.ROLL[0]) / (s.ROLL[1] - s.ROLL[0])))
        if u > 0:
            c = 0.70 * 0.42 * u
            p = dict(mix(p, LIMP, 0.8 * u), turn=(0, 80 * u, 74), at=(s.X, 0.0, 0.0))
            r = rot(0, 80 * u, 74)[:3, :3] @ [0, 0, c]
            p["at"] = (s.X - r[0], -r[1], c - r[2] - 0.72 * c)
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
        return dict(kid=dict(add(p, neck=(-14 * up, 0, 0)), ribs=1.0, eyes=float(eyes), brow=0.9 * float(ease((f - 60) / 20)), ears=0.7, jaw=0.45 * float(up), up=-20 + 40 * float(up)), hide=s.thrown(0.58, 0.34))


@cut("c509", 48)
class C509(Cold):
    """and again it is down: it goes for the face, and the face is quicker"""

    AT, M, DOWN = (1000, 905), 520, 6
    LOOK, BLUR = (1296, 590, 1.15), 0.8
    WHO = (kid, wolf1, wolf2, hide)
    ROWS = (("w2", ("wolf2",), 0.75), ("hide", ("hide",), 0.34, 60), ("w1", ("wolf1",), 0.10), ("kid", ("kid",), 0.0))
    HIT, LAND = 14, 24

    def play(s, f):
        h = s.HIT
        x = path([(0, [0.98]), (h - 5, [1.06]), (h, [0.84]), (h + 5, [0.78]), (48, [0.80])], f)[0]
        nk = path([(0, [4]), (h - 5, [-26]), (h, [16]), (h + 4, [46]), (h + 12, [40]), (48, [22])], f)[0]
        hd = path([(0, [-6]), (h - 5, [-20]), (h, [4]), (h + 4, [10]), (h + 14, [-4]), (48, [-8])], f)[0]
        w = stay("stand", x, 0.10, -88, neck=(nk, 0, 0), head=(hd, 0, 0), ears=0.8, jaw=0.5 * float(sm(h - 8, h - 2, f) * (1 - sm(h + 2, h + 10, f))))
        w["paws"] = steps(f, x, 0.98, 0.86, [(h - 4, h + 2, 0.78)], [(h + 1, h + 8, 0.82)], [], [(h + 5, h + 13, 0.84)])
        near = ease((f - h) / 26)
        w2 = gait(f / 24, "walk", 0.80, speed=0.30, heading=-84, stop=40 / 24, to=(2.10, 0.80, 0))
        w2 = add(w2, neck=(22, 0, 0), head=(-14, 0, 8 * near))
        if f < h:
            u = (f + 2) / (h + 2)
            k = dict(POSES["leap"], jaw=0.9, neck=(-4, 0, 0), head=(-8, 0, 0), eyes=1.0)
            k = hurl(k, lerp(-1.05, -0.14, u), 0.30 + 0.72 * u - 0.36 * u * u, (lerp(-34, -6, u), 0, 88))
        else:
            v = min(1.0, (f - h) / (s.LAND - h))
            j = float(ease((f - s.LAND) / 12, "out"))
            hop = max(0.0, math.sin(math.pi * min(1.0, (f - s.LAND) / 6))) if f > s.LAND else 0.0
            k = dict(LIMP, neck=(lerp(-20, 26, v), 0, 0), head=(lerp(-26, 20, v), 0, 0))
            k = hurl(k, -0.14 - 0.84 * float(ease(v, "out")) - 0.22 * j, 0.66 + 0.10 * v - 0.64 * v * v - 0.03 * j + 0.04 * hop, (30 * math.sin(math.pi * v), 88 * float(ease(v)), 88 + 8 * j))
        return dict(kid=dict(k, ribs=1.0), wolf1=w, wolf2=w2, hide=s.thrown(-0.50, 0.34))

    def under(s, a, f):
        P = [(*s.xy(-0.94 - 0.020 * i, -0.03), 1.4 - 0.04 * i, s.LAND + i) for i in range(13)]
        return tracks(a, P, 15, f, dark=0.55)

    def over(s, a, f):
        x, y = s.xy(-0.98, 0)
        q = puff(f, [(s.LAND + i, x - 22 * i, y - 6, 1.25 - 0.12 * i, 0 if i < 2 else -1) for i in range(5)], FAR, seed=7)
        a = over(a, *q) if q else a
        a = over(a, np.float32([0.68, 0.74, 0.92]), crumbs(f, [(s.LAND, x, y - 8, 28, (-150, -430), 290, 8.5)], seed=6))
        if s.HIT <= f < s.HIT + 2:
            a = np.clip(a * 1.22 + 0.05, 0, 1)
        return super().over(a, f)


@cut("c510", 144)
class C510(Rising):
    """nobody would blame it for staying down"""

    WHO = (kid, wolf1, hide)
    ROWS = (("hide", ("hide",), 0.34, 60), ("wolf", ("wolf1",), -0.20, 2), ("kid", ("kid",), 0.0))
    AT, M = (860, 940), 820

    def play(s, f):
        p = s.rise(f, 46, 112, 1.6)
        slip_ = path([(0, [0]), (70, [0]), (76, [1]), (86, [0]), (144, [0])], f)[0]  # one leg gives way
        p = add(p, z=-0.05 * slip_, neck=(12 * slip_, 0, 0))
        eyes = path([(0, [0]), (28, [0]), (44, [0.5]), (72, [0.5]), (76, [0]), (86, [0.6]), (144, [0.85])], f)[0]
        low = path([(0, [0]), (92, [0]), (116, [1]), (144, [1])], f)[0]
        w = stay("stand", 1.30, -0.20, -90, neck=(14 + 38 * low, 0, 0), head=(-4 - 14 * low, 0, 0), z=-0.03 * low, ears=0.7 * float(low), brow=0.7, jaw=0.16 * float(sm(112, 124, f)))
        w = add(w, z=0.005 * math.sin(f * 0.35))
        return dict(kid=dict(p, ribs=1.0, eyes=float(eyes), brow=-0.3 + 0.9 * float(ease((f - 96) / 20)), ears=0.7, up=-30.0), wolf1=w, hide=s.thrown(0.50, 0.34))


# 6 ------------------------------------------------------------------------------------------------------
@cut("c601", 84)
class C601(Cold):
    """fump. A fleece has come down beside somebody's feet. They are not hooves"""

    AT, M, DOWN = (900, 975), 1700, 4
    LOOK, BLUR = (1536, 640, 1.9), 6.0
    SUN = dict(NIGHT, sun=(0.40, 0.55, -0.73))
    WHO = (hide, lynx)
    ROWS = (("hide", ("hide",), 0.16), ("legs", ("lynx",), 0.0))
    SINK, LAND, LIFT, DOWN_ = 62, 30, 44, 60

    def seen(s, name, f):
        return name != "hide" or f >= s.LAND - 10

    def play(s, f):
        # it slides forward over the shoulder, faster and faster, and from there it falls
        u = float(np.clip((f - s.LAND + 10) / 10, 0, 1))
        off = float(np.clip((f - s.LAND + 24) / 14, 0, 1)) ** 2
        h = dict(at=(0.26 + 0.14 * u, 0.16, 0.44 * (1 - u * u) + 0.01), turn=(-16 * (1 - u), 20 * (1 - u), 78), flat=0.15 + 0.70 * float(ease((f - s.LAND + 2) / 9)), size=0.60, fine=0.7)
        go = float(np.clip((f - s.LIFT) / (s.DOWN_ - s.LIFT), 0, 1))
        far = float(ease(go))
        up = 0.40 * math.sin(math.pi * min(1.0, go * 1.02)) ** 0.8 + 0.17 * float(sm(0.45, 1.0, go))
        press = path([(0, [0]), (s.DOWN_ - 1, [0]), (s.DOWN_ + 4, [1]), (s.DOWN_ + 12, [0.5]), (84, [0.5])], f)[0]
        l = stay("stand", -0.20 + 0.07 * float(ease((f - s.LIFT - 4) / 16)), 0.0, 90, neck=(-10, 0, 0), z=-0.03 * press, coat=1.0 if f < s.LAND - 10 else 0.0, hood=0.0, slip=(0.55 * float(ease((f - s.LAND + 24) / 14)), -0.72 * off), fine=0.7,
                 paws=((0, 0, 0, 0), (0, -0.52 * far, up, 34 * math.sin(math.pi * go) - 6 * go), (0, 0, 0, 0), (0, 0.10, 0, 0)))  # fmt: skip
        return dict(hide=h, lynx=add(l, z=0.004 * math.sin(f * 0.4)))

    def over(s, a, f):
        x, y = s.xy(0.40, 0.10)
        q = puff(f, [(s.LAND, x - 200, y, 1.9, -1), (s.LAND, x + 200, y, 1.9, 1), (s.LAND + 1, x, y, 1.4, 0), (s.DOWN_, x - 60, y - 40, 0.8, 0)], FAR, seed=4)
        a = over(a, *q) if q else a
        x, y = s.xy(0.04, 0)
        a = over(a, np.float32([0.68, 0.74, 0.92]), crumbs(f, [(s.LIFT + 2, x, y - 70, 14, (120, -260), 150, 9.0)], seed=8))
        return super().over(a, f)


@cut("c602", 108)
class C602(Cold):
    """one, two. And then one as large as a tent, and a paw like a tree stump"""

    AT, M, DOWN = (960, 985), 1180, 5  # legs, no heads: who they are is not said yet
    LOOK, BLUR = (1536, 640, 1.7), 4.5
    SUN = dict(NIGHT, sun=(0.40, 0.55, -0.73))  # no odd shadow on that large belly
    WHO = (hide, functools.partial(hide, "hide2"), functools.partial(hide, "hide3"), bear, elder, badger)
    ROWS = (("badger", ("badger",), 1.05), ("hide", ("hide",), 0.95), ("elder", ("elder",), 0.55), ("hide2", ("hide2",), 0.45), ("hide3", ("hide3",), 0.10), ("bear", ("bear",), -0.12))
    A, B, C, LIFT, DOWN_ = 12, 34, 64, 74, 90
    SINK = 40

    def seen(s, name, f):
        T = dict(hide=s.A, hide2=s.B, hide3=s.C)
        return name not in T or f >= T[name] - 9

    def play(s, f):
        q = {}
        # each comes off the back of its wearer, on this side of it. The largest is seen only when it is already falling
        for n, b, x0, x, y, top, z, a in (("hide", s.A, 0.92, 0.70, 0.95, 0.28, 0.40, 60), ("hide2", s.B, 0.26, 0.30, 0.45, 0.50, 0.74, 110), ("hide3", s.C, 0.30, 0.30, 0.10, 1.30, 1.10, 82)):
            u = float(np.clip((f - b + 9) / 9, 0, 1))
            q[n] = dict(at=(lerp(x0, x, u), y, top * (1 - u * u) + 0.01), turn=(-30 * (1 - u), 24 * (1 - u), a), flat=0.15 + 0.7 * float(ease((f - b + 1) / 10)), size=z)
        go = float(np.clip((f - s.LIFT) / (s.DOWN_ - s.LIFT), 0, 1))
        press = path([(0, [0]), (s.DOWN_ - 1, [0]), (s.DOWN_ + 4, [1]), (s.DOWN_ + 12, [0.4]), (108, [0.4])], f)[0]
        up = 0.22 * math.sin(math.pi * go) ** 0.8 + 0.13 * float(sm(0.45, 1.0, go))
        q["bear"] = stay("stand", -0.72 + 0.10 * float(ease((f - s.LIFT - 2) / 18)), -0.12, 90, neck=(-16, 0, 0), z=-0.03 * press, coat=1.0 if f < s.C - 9 else 0.0, hood=0.0, slip=(-0.5 * float(ease((f - s.C + 22) / 13)), 0.0),
                         paws=((0, 0, 0, 0), (0, -0.40 * float(ease(go)), up, 30 * math.sin(math.pi * go) - 6 * go), (0, 0, 0, 0), (0, 0, 0, 0)))  # fmt: skip
        q["elder"] = stay("stand", 0.24, 0.55, 90, neck=(-20, 0, 0), coat=1.0 if f < s.B - 9 else 0.0, hood=0.0, slip=(-0.75 * float(np.clip((f - s.B + 22) / 13, 0, 1)) ** 2, 0.0))
        q["badger"] = stay("stand", 0.98, 1.05, 82, neck=(-4, 0, 0), coat=1.0 if f < s.A - 9 else 0.0, hood=0.0, slip=(-0.75 * float(np.clip((f - s.A + 22) / 13, 0, 1)) ** 2, 0.0))
        return q

    def over(s, a, f):
        B = []
        for b, x, y, k in ((s.A, 0.70, 0.95, 0.7), (s.B, 0.30, 0.45, 1.1), (s.C, 0.30, 0.10, 2.6), (s.DOWN_, 0.05, 0.0, 1.0)):
            px, py = s.xy(x, y)
            B += [(b, px - 90 * k, py, k, -1), (b, px + 90 * k, py, k, 1)]
        q = puff(f, B, FAR, seed=8)
        a = over(a, *q) if q else a
        a = super().over(a, f)
        dy = sum(h * math.exp(-(f - b) / 4) * math.sin((f - b) * 2.2) for b, h in ((s.C, 9), (s.DOWN_, 12)) if 0 <= f - b < 16)
        return view(a, 960, 540 + dy, 1.025)


@cut("c603", 120)
class C603(Cold):
    """what is that on the snow in front of them? It has round ears, and it is growing"""

    AT, M, DOWN = (1290, 600), 360, 50
    LOOK, BLUR, SKYLINE = (1296, 862, 2.7), 1.2, -900
    WHO = (wolf1, wolf2, wolf3, kid, hide)
    ROWS = (("w2", ("wolf2",), 0.70), ("hide", ("hide",), 0.02, 60), ("kid", ("kid",), -0.12), ("w1", ("wolf1",), -0.24), ("w3", ("wolf3",), -1.30))
    SINK = 5

    def ground(s, dy=0.0):
        """which place of the snow is seen at each pixel"""
        a, d = math.radians(s.DOWN), W * s.LENS / 36 / s.M
        q = s.AT[1] - (Y_ + dy)
        y = q * d / (s.M * d * math.sin(a) - q * math.cos(a))
        return (X_ - s.AT[0]) * (d + y * math.cos(a)) / (s.M * d), np.broadcast_to(y, (H, W))

    def giants(s, f, dy=0.0):
        """the shadow of somebody who stands up on his hind legs, between two others -> 0..1"""
        x, y = s.ground(dy)
        c = -5.4 + 5.0 * float(ease((f - 8) / 82, "io"))
        r = lambda cx, cy, a, b: (np.hypot((x - cx) / a, (y - cy) / b) - 1) * min(a, b)

        def seg(x0, y0, x1, y1, w0, w1):
            t = np.clip(((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
            return np.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)) - (w0 + (w1 - w0) * t)

        q = [r(c, 0, 0.60, 0.62), r(c + 0.42, 0.46, 0.22, 0.23), r(c + 0.42, -0.46, 0.22, 0.23), seg(c - 0.5, 0, c - 1.7, 0, 0.50, 0.95), seg(c - 1.7, 0, c - 10, 0, 0.95, 1.25)]
        for i in (1, -1):  # its arms are up, and there is something at the end of them
            q += [seg(c - 1.6, i * 0.75, c - 0.9, i * 1.45, 0.36, 0.28), seg(c - 0.9, i * 1.45, c + 0.05, i * 1.42, 0.27, 0.25)]
            q += [seg(c + 0.12, i * (1.42 + d), c + 0.50, i * (1.42 + 1.25 * d), 0.062, 0.008) for d in (-0.19, -0.065, 0.065, 0.19)]
        for e, j, k in ((c - 1.9, 3.0, 1.0), (c - 2.3, -2.75, 0.85)):  # one with pointed ears on each side
            q += [r(e, j, 0.46 * k, 0.42 * k), seg(e + 0.20 * k, j + 0.25 * k, e + 0.80 * k, j + 0.36 * k, 0.17 * k, 0.01), seg(e + 0.20 * k, j - 0.25 * k, e + 0.80 * k, j - 0.36 * k, 0.17 * k, 0.01), seg(e, j, e - 6, j, 0.30 * k, 0.62 * k)]
        q = np.min(q, 0) + 0.02 * np.sin(y * 11 + 1) + 0.02 * np.sin(x * 9)
        return sm(0.05, -0.05, q).astype(np.float32)

    def play(s, f):
        q = {}
        for i, (n, x, y, a) in enumerate((("wolf1", 0.10, 0.0, -84), ("wolf2", 1.05, 0.95, -74), ("wolf3", 0.92, -1.05, -96))):
            b = 34 + 6 * i
            sniff = path([(0, [0]), (b, [0]), (b + 10, [1]), (b + 20, [1]), (b + 34, [0]), (120, [0])], f)[0]
            up = float(ease((f - b - 22) / 22))
            shrink = float(ease((f - b - 42) / 12))
            p = gait(f / 24, "walk", 0.84, speed=0.34, heading=a, stop=(b - 6) / 24, to=(x, y, 0), phase=0.3 * i) if i else stay("stand", x, y, a)
            p = add(p, neck=(24 + 14 * sniff - 26 * up, 0, 0), head=(-16 + 4 * sniff - 20 * up, 0, 16 * up), z=-0.10 * shrink + 0.004 * math.sin(f * 2.4 + i) * shrink)
            back = 0.16 * shrink
            m = rot(0, 0, a)[:3, :3] @ [0, back, 0]
            p["paws"] = tuple((w, d - back / 0.84, h, k) for w, d, h, k in p["paws"])
            p["at"] = tuple(np.add(p["at"], m))
            q[n] = dict(p, ears=0.95 * up, wide=0.9 * up, brow=0.7 - 1.7 * up, up=-10 - 55 * shrink, jaw=0.22 * up, look=(0.2 * up, 0.5 * up))
        # the fox has shut its eyes and waits for the bite: it does not see what they see
        k = stay("stand", -1.34, -0.10, 86, neck=(14, 0, 0), head=(4, 0, 0), z=-0.03 + 0.007 * math.sin(f * 2.6))
        q["kid"] = dict(k, ribs=1.0, eyes=float(path([(0, [0.85]), (10, [0.85]), (14, [0]), (120, [0])], f)[0]), brow=0.8, ears=0.9, up=-34.0, jaw=0.22)
        q["hide"] = s.thrown(-0.50, 0.04)
        return q

    def under(s, a, f):
        return a * (1 - s.giants(f)[..., None] * np.float32([0.60, 0.55, 0.42]))

    def plant(s, a, C, A, y, f, name=""):
        if getattr(s, "now", (None,))[0] != f:
            s.now = (f, s.giants(f, 70.0))
        k = float((s.now[1] * A).sum() / max(1.0, A.sum()))  # how much of it stands in that shadow
        return super().plant(a, C * (1 - 0.42 * float(sm(0.1, 0.6, k))), A, y, f, name)


@cut("c604", 60)
class C604(Cold):
    """gone, with their tails between their legs"""

    AT, M, DOWN = (960, 860), 400, 7
    WHO = (wolf1, wolf2, wolf3, kid, hide)
    ROWS = (("w3", ("wolf3",), 1.0), ("w2", ("wolf2",), 0.55), ("hide", ("hide",), 0.34, 60), ("w1", ("wolf1",), 0.0), ("kid", ("kid",), -0.10))

    def play(s, f):
        q = {}
        for i, (n, x, y) in enumerate((("wolf1", -0.45, 0.0), ("wolf2", 0.80, 0.55), ("wolf3", -1.60, 1.0))):
            p = gait(max(0, f - 2 * i) / 24, "run", 0.84, speed=3.4, heading=90, at=(x, y, 0), phase=0.3 * i)
            q[n] = dict(add(p, neck=(10, 0, 0)), ears=1.0, up=-70.0, wag=0)
        # no bite. It opens its eyes: they are running away. From it?
        see, up = float(ease((f - 14) / 5)), float(ease((f - 24) / 12))
        k = stay("stand", -1.72, -0.10, 84, neck=(14 - 24 * up, 0, 0), head=(4 - 8 * up, 0, 0), z=(-0.03 + 0.007 * math.sin(f * 2.6)) * (1 - up))
        q["kid"] = dict(k, ribs=1.0, eyes=see, brow=0.8 - 1.2 * see + 0.9 * up, ears=0.9 * (1 - up), up=-34.0 + 50 * up, jaw=0.22 * (1 - see), wide=0.5 * see * (1 - up))
        q["hide"] = s.thrown(-1.16, 0.34)
        return q

    def over(s, a, f):
        B, r = [], np.random.default_rng(4)
        for x, y, i in ((-0.45, 0.0, 0), (0.80, 0.55, 1), (-1.60, 1.0, 2)):
            b = 2 * i
            while b < 46:  # a heavy push of the hind feet, a light touch of the forefeet
                for d, k in ((0, 0.85), (5, 0.40)):
                    j = b + d + int(r.integers(-1, 2))
                    px, py = s.xy(x + 3.4 * max(0, j - 2 * i) / 24 - 0.3 + r.uniform(-0.12, 0.12), y)
                    B.append((max(0, j), px, py, k * r.uniform(0.7, 1.15) * s.big(y) / s.M, -1))
                b += 11
        q = puff(f, B, [(0.62, 0.68, 0.88), (0.50, 0.57, 0.80), (0.40, 0.46, 0.70), (0.33, 0.38, 0.60)], seed=9)
        return super().over(over(a, *q) if q else a, f)
