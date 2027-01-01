"""2 混进去: they all stop and stare. It eats grass to prove what it is.
3 第一夜: its mouth is open over the lamb, and the lamb leans on it."""

from cuts_0 import *
from cuts_0 import functools


def up_from(a, b, f, start, frames=7):
    """from pose a to b, quickly, beginning at a frame"""
    return change(a, b, (f - start) / frames)


@cut("c201", 96)
class C201(Scene):
    """in it walks, as sheep as it can"""

    PIC, AT, M, DOWN = "plain", (960, 880), 330, 7
    WHO = (kid, big, lank, trim, low, lamb)
    ROWS = (("back", ("trim",), 1.9, 2), ("mid", ("big",), 1.0, 2), ("lank", ("lank",), 0.45, 2), ("lamb", ("lamb",), 0.15, 1), ("front", ("low",), -0.25, 2), ("kid", ("kid",), 0.0))
    SKYLINE, BLADE = 560, 20
    LENSMOVE = [(0, (930, 545, 1.05)), (95, (985, 545, 1.05))]

    def play(s, f):
        t = f / 24
        p = gait(t, "walk", 0.42, heading=90, stop=3.35, to=(-0.75, 0, 0))
        p = add(p, neck=(-16, 0, 0), head=(12, 0, 0))  # chin up, very much a sheep
        side = path([(0, [0]), (40, [0]), (50, [1]), (66, [1]), (76, [0]), (95, [0])], f)[0]
        return dict(kid=worn(p, brow=-0.6, flop=0.15 * abs(math.sin(t * 6)), look=(0.4, 0), wide=0.25 * side), big=graze(1.75, 1.0, -78, f, 1), lank=graze(2.45, 0.45, 104, f, 2), trim=graze(0.62, 1.9, 66, f, 3),
                    low=graze(1.75, -0.25, -96, f, 4), lamb=dict(graze(0.72, 0.15, -60, f, 5)))  # fmt: skip


class Row(Scene):
    """the flock as the fox sees it: five faces"""

    PIC, LOOK, BLUR = "plain", (1346, 620, 1.35), 1.6
    AT, M, DOWN = (960, 930), 500, 6
    WHO = (big, lank, trim, low, lamb)
    ROWS = (("big", ("big",), 0.95), ("lank", ("lank",), 0.50), ("trim", ("trim",), 0.45), ("low", ("low",), -0.15), ("lamb", ("lamb",), -0.25))
    SKYLINE, BLADE = 600, 26
    PLACE = dict(big=(0.02, 0.95, 4), lank=(-1.12, 0.50, 16), trim=(1.02, 0.45, -14), low=(0.66, -0.15, -8), lamb=(-0.50, -0.25, 10))

    def up(s, n, **k):
        x, y, a = s.PLACE[n]
        return stay("stand", x, y, a, **k)

    def down(s, n, f, seed):
        x, y, a = s.PLACE[n]
        return graze(x, y, a, f, seed)


@cut("c202", 72)
class C202(Row):
    """as one"""

    START = dict(big=14, lank=15, trim=16, low=18, lamb=42)

    def play(s, f):
        q = {}
        for i, (n, b) in enumerate(s.START.items()):
            p = up_from(s.down(n, min(f, b), i), s.up(n), f, b, 8)
            u = path([(b, [0]), (b + 5, [1]), (b + 9, [0]), (b + 14, [0])], f)[0]
            q[n] = add(p, neck=(-7 * u, 0, 0), z=0.02 * u)
            q[n]["ears"] = -0.15 * u
        tilt = ease((f - 54) / 8)
        q["lamb"] = add(q["lamb"], head=(0, 17 * tilt, 0))
        return q


@cut("c203", 72)
class C203(Scene):
    """not one step more"""

    PIC, LOOK, BLUR = "plain", (896, 640, 1.9), 5.0
    AT, M, DOWN = (900, 1330), 1400, 3
    WHO, ROWS = (kid,), (("kid", ("kid",), 0.0),)
    SKYLINE, BLADE = 640, 60
    LENSMOVE = [(0, (960, 540, 1.0)), (71, (930, 510, 1.12))]

    def play(s, f):
        look = snap([(0, 0.0), (22, 0.75), (34, -0.75), (46, 0.0)], f)
        jolt = path([(0, [1]), (4, [1.25]), (9, [1]), (72, [1])], f)[0]
        p = stay("stand", 0, 0, 34, neck=(-8, 0, 0), head=(3, 0, 3), paws=((0, -0.16, 0.16, 34), (0, 0.02, 0, 0), (0, 0.06, 0, 0), (0, -0.05, 0, 0)))
        p = add(p, z=0.004 * math.sin(f * 2.6))
        return dict(kid=worn(p, wide=min(1.0, jolt), look=(look, 0.0), brow=-1.0, flop=0.75 * min(1, jolt) - 0.75 * ease((f - 50) / 8)))

    def cels(s, h):
        super().cels(h)
        st = s.set()
        B = []
        for f in range(s.n):
            st.pose(s.play(f)["kid"])
            r = 0.25
            B.append(st.px([st.at("head", (0.62 * r, -0.62 * r, (0.86 - 1.25 * ease((f - 26) / 34)) * r))])[0][:2])
        h.keep("sweat", B)

    def over(s, a, f):
        if f < 24:
            return a
        x, y = kept(s.name, "sweat")[f]
        k = 15 * min(1, (f - 24) / 5)
        g = np.linspace(0, 2 * np.pi, 24)
        P = np.stack([x + k * np.sin(g) * np.where(np.cos(g) > 0, (1 - np.cos(g)) ** 0.8, 1), y - k * 1.5 * np.cos(g)], 1)
        m, l = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
        cv2.fillPoly(m, [np.int32(P * 16)], 1.0, cv2.LINE_AA, 4)
        cv2.polylines(l, [np.int32(P * 16)], True, 1.0, 3, cv2.LINE_AA, 4)
        a = over(a, np.float32([0.80, 0.92, 1.0]), m)
        cv2.circle(m := np.zeros((H, W), np.float32), (int(x - k * 0.3), int(y + k * 0.35)), int(k * 0.28) + 1, 1.0, -1, cv2.LINE_AA)
        return over(over(a, np.float32([1, 1, 1]), m), np.float32([0.30, 0.38, 0.52]), l)


@cut("c204", 48)
class C204(Row):
    """still looking. The big one comes a little nearer"""

    LENSMOVE = [(0, (960, 560, 1.06)), (47, (960, 520, 1.14))]

    def play(s, f):
        q = {n: alive(s.up(n), 0, i, 0) for i, n in enumerate(s.PLACE)}
        near = ease((f - 10) / 20)
        q["big"] = add(q["big"], neck=(16 * near, 0, 0), head=(-12 * near, 0, 0), at=(0, -0.10 * near, 0))
        q["lamb"] = add(q["lamb"], head=(0, 17, 0))
        q["trim"]["eyes"] = blink(f, 30)
        return q


@cut("c205", 132)
class C205(Scene):
    """see? Grass. Lovely"""

    PIC, LOOK, BLUR = "plain", (976, 700, 1.7), 3.0
    AT, M, DOWN = (800, 1010), 1120, 4
    WHO, ROWS = (kid, straw), (("kid", ("kid", "straw"), 0.0),)
    SKYLINE, BLADE = 600, 52
    BITE = 40

    def play(s, f):
        d = path([(0, [0]), (10, [0]), (30, [1]), (s.BITE + 6, [1]), (s.BITE + 20, [0]), (132, [0])], f)[0]
        chew = (f > s.BITE + 22) * math.sin((f - s.BITE - 22) * 0.62)
        done = ease((f - s.BITE - 30) / 20)
        nip = path([(0, [0]), (s.BITE - 8, [0]), (s.BITE - 3, [0.35]), (s.BITE + 1, [0]), (132, [0])], f)[0]
        p = stay("stand", 0, 0, 62, graze=float(d), z=-0.08 * d, mid=(8 * d, 0, 0), neck=(-4, 0, 0), head=(4 - 6 * done, 0, 6 * (1 - d)))
        p = add(p, neck=(1.5 * chew, 0, 0), head=(0, 5 * chew, 0))
        q = worn(p, jaw=float(nip + 0.13 * max(0, chew)), wide=0.8 * (1 - 0.35 * done), look=(0.5, 0.5 * d), brow=-1.0, tear=0.55 * float(done), flop=0.25 * abs(chew))
        q["eyes"] = blink(f, 84, 112)
        has = f >= s.BITE
        return dict(kid=q, straw=lambda st: dict(W=in_mouth(st) if has else T(z=-9)))


@cut("c206", 72)
class C206(Row):
    """well then. Heads down, all at once, and rather quickly"""

    LENSMOVE = [(0, (960, 520, 1.14)), (71, (960, 550, 1.06))]
    START = dict(big=10, trim=14, lank=17, low=24)

    def play(s, f):
        q = {}
        for i, (n, b) in enumerate(s.START.items()):
            x, y, a = s.PLACE[n]
            way = dict(big=26, trim=-40, lank=44, low=-34)[n]
            down = graze(x, y, a, f, i)
            p = change(s.up(n), down, (f - b) / 13)
            q[n] = add(p, neck=(0, 0, way * 0.5 * ease((f - b) / 10)), head=(0, 0, way * 0.5 * ease((f - b - 2) / 10)))
        other = ease((f - 42) / 8)
        q["lamb"] = add(s.up("lamb"), head=(0, 17 - 32 * other, 0))
        q["lamb"]["eyes"] = blink(f, 34, 62)
        return q


@cut("c207", 108)
class C207(Scene):
    """ptooey. And somebody has been standing there all the time"""

    PIC, LOOK, BLUR = "plain", (856, 690, 1.6), 2.6
    AT, M, DOWN = (900, 1000), 900, 5
    WHO = (kid, lamb, straw)
    ROWS = (("lamb", ("lamb",), 0.30), ("kid", ("kid",), 0.0), ("straw", ("straw",), 0.0))
    SKYLINE, BLADE = 600, 44
    SPIT, SEES = 22, 66

    def seen(s, name, f):
        return name != "straw" or f < s.SPIT + 22

    def play(s, f):
        away = path([(0, [0]), (6, [0]), (16, [1]), (s.SEES - 6, [1]), (s.SEES + 5, [0]), (108, [0])], f)[0]
        heave = path([(0, [0]), (s.SPIT - 9, [0]), (s.SPIT - 3, [-1]), (s.SPIT + 2, [1]), (s.SPIT + 10, [0]), (108, [0])], f)[0]
        bleh = (s.SPIT + 10 < f < s.SEES - 8) * math.sin(f * 1.5)
        found = ease((f - s.SEES) / 9)
        p = stay("stand", -0.10, 0, -62, neck=(10 * away + 12 * heave, 0, 18 * away), head=(8 * away + 10 * heave, 9 * bleh, 16 * away))
        p = add(p, neck=(-10 * found, 0, 40 * found), head=(4 * found, 0, 74 * found))
        jaw = path([(0, [0]), (s.SPIT - 2, [0]), (s.SPIT + 1, [0.85]), (s.SPIT + 9, [0.45]), (s.SEES + 2, [0.45]), (s.SEES + 10, [0.32]), (108, [0.32])], f)[0]
        q = worn(p, jaw=float(jaw), eyes=0.0 if s.SPIT - 1 <= f < s.SPIT + 26 else 1.0, wide=float(found), brow=-1.0, flop=0.3 * abs(bleh) + 0.8 * float(found), look=(-0.3, 0))
        fly = (f - s.SPIT) / 24

        def grass(st):
            if fly < 0:
                return dict(W=in_mouth(st))
            return dict(at=(-0.40 - 2.3 * fly, -0.15, 0.27 + 0.9 * fly - 4.0 * fly * fly), turn=(500 * fly, 300 * fly, 40), s=1.0)

        tilt = ease((f - s.SEES - 14) / 8)
        l = stay("stand", 0.68, 0.30, -58, head=(0, 20 * tilt, 0))
        return dict(kid=q, lamb=dict(alive(l, f, 2), eyes=blink(f, 38, 92)), straw=grass)


# 3 ------------------------------------------------------------------------------------------------------
class Dark(Scene):
    """under the bare tree, at night"""

    PIC, SHADE = "tree", DUSK
    SUN, SKYLINE, AIR = NIGHT, 620, (-0.3, 0.1, 0)


@functools.lru_cache(2)
def night_sky(n=130, moon=(330, 178, 40), low=640):
    """-> three layers of stars, the moon, its halo"""
    r, S = np.random.default_rng(12), []
    for k in range(3):
        m = np.zeros((H, W), np.float32)
        for _ in range(n // 3):
            x, y = r.uniform(0, W), low * r.uniform(0, 1) ** 1.5
            q = r.uniform(0.6, 1.0) if r.random() < 0.15 else r.uniform(0.25, 0.55)
            if math.hypot(x - moon[0], y - moon[1]) > 5 * moon[2]:
                cv2.circle(m, (int(x * 16), int(y * 16)), int((0.7 + 1.5 * q) * 16), float(q * (1 - 0.7 * y / low)), -1, cv2.LINE_AA, 4)
        S.append(cv2.GaussianBlur(m, (0, 0), 0.7))
    d = np.hypot(X_ - moon[0], Y_ - moon[1])
    disc = sm(moon[2] + 1.2, moon[2] - 1.2, d).astype(np.float32)
    seas = 0.90 + 0.16 * field(26, 24, 40, 7)
    halo = (0.34 * np.exp(-np.clip(d - moon[2], 0, None) / 52) + 0.16 * np.exp(-np.clip(d - moon[2], 0, None) / 230)).astype(np.float32)
    return S, disc, seas.astype(np.float32), halo


def heavens(a, f):
    """a moon and stars in the sky of a painting, behind its branches"""
    S, disc, seas, halo = night_sky()
    free = sm(0.17, 0.27, a.mean(2)).astype(np.float32)
    t = f // 2 / 12
    for i, m in enumerate(S):
        a = screen(a, np.float32([0.92, 0.95, 1.0]) * (m * free * (0.80 + 0.20 * math.sin(t * (1.7 + 0.6 * i) + 2 * i)))[..., None])
    a = screen(a, np.float32([0.62, 0.72, 0.95]) * (halo * (0.35 + 0.65 * free))[..., None])
    return over(a, np.float32([0.97, 0.97, 0.90]) * np.clip(seas, 0, 1.03)[..., None], disc * free)


@cut("c301", 96)
class C301(Dark):
    """everybody sleeps. Nearly"""

    def back(s, f):
        return heavens(super().back(f), f)

    AT, M, DOWN = (900, 900), 330, 7
    WHO = (kid, big, lank, trim, low, lamb)
    ROWS = (("lank", ("lank",), 1.45, 4), ("big", ("big",), 0.95, 4), ("trim", ("trim",), 0.35, 4), ("low", ("low",), 0.55, 4), ("lamb", ("lamb",), -0.25, 4), ("kid", ("kid",), -0.15))
    BLADE = 16
    LENSMOVE = [(0, (960, 540, 1.0)), (95, (880, 580, 1.10))]

    def play(s, f):
        wake = path([(-24, [0]), (34, [0]), (42, [1]), (96, [1])], f)[0]
        look = ease((f - 50) / 10)
        k = change(stay("sleep", -1.45, -0.15, 78), stay("lie", -1.45, -0.15, 78, neck=(12, 0, 0)), (f - 44) / 16)
        k = add(k, head=(0, 0, 14 * look))
        return dict(kid=worn(k, eyes=float(wake)), big=asleep(stay("sleep", 0.55, 0.95, -100), f, 1), lank=asleep(stay("tuck", -0.75, 1.45, 90), f, 2),
                    trim=asleep(stay("tuck", 2.05, 0.35, -84), f, 3), low=asleep(stay("sleep", -0.42, 0.55, 70), f, 4), lamb=asleep(stay("sleep", 0.62, -0.25, -80), f, 5))  # fmt: skip


@cut("c302", 96)
class C302(Dark):
    """on its toes"""

    LOOK, BLUR = (980, 640, 1.35), 1.0
    AT, M, DOWN = (1010, 925), 600, 6
    WHO = (kid, lamb, big, trim)
    ROWS = (("far", ("big", "trim"), 1.6, 60), ("lamb", ("lamb",), 0.0), ("kid", ("kid",), 0.05))
    BLADE = 26
    STIR = (44, 66)  # the lamb moves an ear, and the fox is a stone

    def play(s, f):
        a, b = s.STIR
        t = (f if f < a else a if f < b else a + (f - b)) / 24
        p = gait(t, "walk", 0.42, speed=0.34, heading=90, at=(-1.42, 0.05, 0))
        p = add(p, z=-0.17, mid=(4, 0, 0), neck=(30, 0, 0), head=(-22, 0, 0))
        hush = path([(0, [0]), (a, [0]), (a + 3, [1]), (b, [1]), (b + 8, [0]), (96, [0])], f)[0]
        ear = max(path([(0, [0]), (a - 5, [0]), (a - 2, [1]), (a + 1, [0]), (a + 4, [1]), (a + 8, [0]), (96, [0])], f)[0], 0)
        l = asleep(stay("sleep", 0.52, 0.0, -84), f, 1)
        return dict(kid=worn(p, wide=0.5 * float(hush), brow=0.7 - 1.4 * float(hush), flop=0.4 * float(hush)), lamb=add(l, ears=-0.6 * float(ear)), big=stay("sleep", 1.66, 1.75, -100), trim=stay("tuck", 0.30, 3.2, 84))


class Two(Dark):
    """the fox over the lamb: this frame comes back twice, on another night and when everything is known"""

    LOOK, BLUR = (900, 760, 2.0), 5.0
    AT, M, DOWN = (1000, 1010), 1180, 4
    WHO = (kid, lamb, big, low)
    ROWS = (("far", ("big", "low"), 2.3, 60), ("both", ("lamb", "kid"), -0.06))
    SOFT = dict(far=3.0)
    BLADE = 50
    X = -0.46

    @staticmethod
    def far():
        """the others sleep not far off"""
        return dict(big=stay("sleep", 1.42, 2.35, -100), low=stay("sleep", -1.62, 2.6, 80))

    def fox(s, bend=0.0, **k):
        return stay("stand", s.X, -0.05, 84, z=-0.12 - 0.06 * bend, neck=(6 + 20 * bend, 0, 0), head=(16 + 8 * bend, 0, -6), paws=((0, -0.05, 0, 0), (0, 0.05, 0, 0), (0.02, -0.10, 0, 0), (-0.02, 0.0, 0, 0)), **k)

    def lean(s, u, f):
        """u: 0 asleep by itself .. 1 its head against the fox. It wriggles nearer in two pushes"""
        a = stay("sleep", 0.20, 0.05, -80)
        b = stay("lie", 0.12, 0.06, -84, neck=(4, 16, 0), head=(16, 24, 8), eyes=0.0, ears=0.45)
        p = {k: lerp(a[k], b[k], u) for k in b if k in a}
        p["at"] = tuple(lerp(np.array(a["at"]), np.array(b["at"]), 0.5 * float(sm(0.05, 0.42, u) + sm(0.55, 0.95, u))))
        push = max(0.0, math.sin(math.pi * (u - 0.05) / 0.37)) * (0.05 < u < 0.42) + max(0.0, math.sin(math.pi * (u - 0.55) / 0.40)) * (0.55 < u < 0.95)
        return asleep(add(dict(p, eyes=0.0), z=0.05 * push, mid=(-5 * push, 0, 0)), f, 1)


@cut("c303", 204)
class C303(Two):
    """one bite. The lamb turns over in its sleep, and leans"""

    OPEN, LEAN, SHUT = 26, 92, 164

    def play(s, f):
        O, L, S_ = s.OPEN, s.LEAN, s.SHUT
        bend = path([(-24, [0]), (O - 14, [0]), (O + 30, [1]), (L + 4, [1]), (L + 12, [0.35]), (S_, [0.35]), (S_ + 20, [0.1]), (204, [0.1])], f)[0]
        jaw = path([(-24, [0]), (O, [0]), (O + 34, [1.0]), (L + 2, [1.0]), (L + 8, [0.8]), (S_, [0.8]), (S_ + 18, [0]), (204, [0])], f)[0]
        gulp = path([(0, [0]), (S_ + 22, [0]), (S_ + 27, [1]), (S_ + 33, [0]), (204, [0])], f)[0]
        shock = path([(0, [0]), (L + 3, [0]), (L + 7, [1]), (S_ - 8, [1]), (S_ + 12, [0]), (204, [0])], f)[0]
        eye = path([(0, [0]), (L + 30, [0]), (L + 38, [1]), (204, [1])], f)[0]
        u = ease((f - L) / 14, "io5")
        k = s.fox(float(bend), jaw=float(jaw))
        k = add(k, neck=(6 * gulp, 0, 0), z=0.006 * math.sin(f * 2.2) * (L + 8 < f < S_))
        lick = 0
        return dict(kid=worn(k, wide=float(shock), look=(0.15 * eye, -0.7 * eye), brow=0.9 - 1.9 * float(shock) - 0.9 * ease((f - S_) / 16), flop=0.9 * float(shock) + lick), lamb=add(s.lean(u, f), head=(0, 0, 5 * math.sin((f - L) * 0.5) * (0 < f - L < 30))), **s.far())


@cut("c304", 108)
class C304(Two):
    """tomorrow, then"""

    LOOK, BLUR = (860, 740, 2.1), 5.5
    AT, M = (1050, 1030), 1360

    def play(s, f):
        up = path([(-24, [0]), (12, [0]), (26, [1]), (44, [1]), (64, [0]), (108, [0])], f)[0]
        rest = ease((f - 50) / 26)
        k = s.fox(0.1)
        k = add(k, neck=(-14 * up + 26 * rest, 0, 0), head=(-20 * up - 6 * rest, 0, 16 * up), z=-0.10 * rest)
        eyes = path([(0, [1]), (64, [1]), (74, [0]), (84, [0]), (88, [0.55]), (96, [0.55]), (100, [0]), (108, [0])], f)[0]
        sigh = path([(0, [0]), (40, [0]), (46, [0.16]), (54, [0]), (108, [0])], f)[0]
        return dict(kid=worn(k, brow=-0.7 * (1 - float(rest)), eyes=float(eyes), jaw=float(sigh)), lamb=s.lean(1.0, f), **s.far())


class Tail(Scene):
    """the fox asleep, its face to the right, its tail to the left: the frame that everything comes down to"""

    LOOK, BLUR = (1010, 700, 1.6), 2.6
    AT, M, DOWN, SKYLINE = (1165, 905), 1010, 7, 600  # room on the left: something comes out there, somebody leaves there, somebody comes from there
    WHO, ROWS = (kid,), (("kid", ("kid",), -0.07),)
    SOFT = dict(far=2.0)
    BLADE = 46
    LYING = dict(tail=(-4, 0, -30), wrap=0.0, up=-24, flat=0.35)

    @staticmethod
    def far():
        """the others sleep not far off"""
        return dict(big=stay("sleep", 1.34, 2.2, -96), low=stay("sleep", -1.78, 2.7, 80))

    def sleeper(s, **k):
        return dict(stay("sleep", 0, 0, 82), neck=(0, 0, -16), head=(0, 0, -30), **{**s.LYING, **k})


@cut("c305", 108)
class C305(Tail):
    """fast asleep. Something red comes out into the moonlight"""

    PIC, SUN, SHADE = "tree", NIGHT, DUSK
    AIR = (-0.2, 0.1, 0)
    WHO = (kid, lamb, big, low)
    ROWS = (("far", ("big", "low"), 2.2, 60), ("kid", ("kid",), -0.07), ("lamb", ("lamb",), -0.42, 4))
    LENSMOVE = [(0, (960, 540, 1.0)), (30, (960, 540, 1.0)), (107, (900, 575, 1.12))]

    def play(s, f):
        out = path([(-24, [0]), (22, [0]), (38, [0.5]), (50, [0.55]), (72, [1.35]), (108, [1.35])], f)[0]
        wag = 10 * math.sin(max(0, f - 76) * 0.24) * (f > 76) * math.exp(-max(0, f - 76) / 22)
        return dict(kid=worn(asleep(s.sleeper(), f), out=float(out), wag=float(wag)), lamb=asleep(stay("sleep", 0.02, -0.40, 78), f, 2), **s.far())


@cut("c306", 132)
class C306(Tail):
    """morning. The tail! .. It has not slipped out at all. What luck"""

    PIC = "tree"
    WHO = (kid, lamb, big, low)
    ROWS = (("far", ("big", "low"), 2.2, 60), ("lamb", ("lamb",), 1.15), ("kid", ("kid",), -0.07))
    START, BACK, CALM = 30, 48, 84

    def play(s, f):
        up = ease((f - s.START) / 8)
        a = asleep(s.sleeper(), f)
        b = dict(stay("lie", 0, 0, 82), **s.LYING)
        p = {k: (lerp(a[k], b[k], up) if k != "legs" else 4) for k in b if k in a}
        back = path([(0, [0]), (s.BACK, [0]), (s.BACK + 7, [1]), (s.CALM + 8, [1]), (s.CALM + 24, [0]), (132, [0])], f)[0]
        p = add(p, neck=(-8 * up - 4 * back, 0, -46 * back), head=(4 * back, 0, -74 * back - 28 * ease((f - s.CALM - 14) / 14)))
        shock = path([(0, [0]), (s.START, [0]), (s.START + 4, [1]), (s.CALM - 12, [1]), (s.CALM, [0]), (132, [0])], f)[0]
        glad = f >= s.CALM + 10
        sigh = path([(0, [0]), (s.CALM - 2, [0]), (s.CALM + 4, [0.2]), (s.CALM + 14, [0]), (132, [0])], f)[0]
        q = worn(p, eyes=0.0 if f < s.START or glad else 1.0, wide=float(shock), brow=-float(shock), flop=0.8 * float(shock), jaw=float(sigh), look=(-0.4, -0.2), glad=1 if glad else 0)
        # and the lamb is just going somewhere else
        l = gait(f / 24, "walk", 0.31, speed=0.20, heading=-104, at=(-0.34, 1.15, 0), phase=0.2)
        return dict(kid=q, lamb=add(l, neck=(-6, 0, 0)), **s.far())
