"""Four cuts, 12.5 s, upright. One windowsill, one morning: the kettle before sunrise, the water, the drops, the sun.

c01 60   before sunrise: everything stands ready, a little steam at the spout
c02 72   the water: it starts, draws circles, the coffee swells
c03 60   the drops: one, two, three
c04 108  the sun comes over the hills and down to the sill; the line"""

from scene import *
from comp import field, title
import fx
from cast import kettle, dripper, server, coffee, curtain, kettle_at, GLASS_RGB, TIP, SEAT, LIP, inner

TITLE, LANG, POSTER = "慢一点，刚刚好", "zh", ("c04", 100)
ALT = "清晨的窗台，铜色细长嘴的手冲壶把热水慢慢浇进滤杯，咖啡一滴一滴落进玻璃壶，窗外天亮了。"

MORNING = dict(LIGHT["gold"], sun=(0.82, 0.10, -0.52), key=(1.12, 1.01, 0.84), sky=(0.80, 0.78, 0.82), amb=(0.66, 0.64, 0.74), dark=(0.48, 0.47, 0.58), glow=1.0)
BEFORE = dict(MORNING, key=(0.66, 0.72, 0.90), sky=(0.52, 0.58, 0.76), amb=(0.40, 0.46, 0.66), dark=(0.28, 0.33, 0.50), rim=(170, 190, 226), ink=(22, 22, 40), inklit=(52, 42, 56), glow=0.62)
ROSE = dict(MORNING, key=(1.06, 0.92, 0.84), sky=(0.70, 0.68, 0.80), amb=(0.58, 0.56, 0.70), dark=(0.42, 0.41, 0.56), glow=0.92)

POT = (-1.42, 0.0, 0.0)  # where the server stands, and the dripper on it
KET = (1.00, -0.10, 0.0)  # where the kettle stands
STEAM = [(1.0, 0.985, 0.955), (0.965, 0.945, 0.925), (0.90, 0.885, 0.89), (0.83, 0.825, 0.85)]


class Sill(Scene):
    PIC, HORIZON = "window", 1130
    AT, M = (540, 1610), 218
    GROUND = "floor"
    CAST = server, coffee, dripper, kettle
    LAYERS = "kettle", "coffee", "server", "dripper"
    FLY = ("coffee", "dripper")
    SUN, DARK, PRE = MORNING, 0.34, 24
    CLEAR = 0.20  # how much of the glass one sees

    def rest(s, st, wet=0.0, level=0.0, **k):
        st.pose("server", dict(at=POT))
        st.pose("coffee", dict(at=POT, level=level, **k))
        st.pose("dripper", dict(at=(POT[0], POT[1], SEAT), wet=wet, foam=wet, rise=wet))

    def layer(s, name, f):
        C, A = super().layer(name, f)
        if name == "server":  # glass: what has exactly the colour of the glass is clear, lines and shine stay
            g = GLASS_RGB * (0.42 * np.float32(s.SUN["amb"]) * (1 - s.SUN["glow"]) + s.SUN["glow"])
            A = A * (s.CLEAR + (1 - s.CLEAR) * sm(0.04, 0.16, np.abs(C - g).max(-1))).astype(np.float32)
        return C, A

    _plume = None

    def steam(s, a, f, x, y, size=1.0, seed=2, op=0.6, wind=30, rise=150, start=-90, every=5, tones=STEAM, stop=1e9):
        """recipes.steam, for a cup instead of a chimney: fewer and slower puffs, thin"""
        if s._plume is None:
            s._plume = {}
        if seed not in s._plume:
            p, g, out = fx.Plume(seed), np.random.default_rng(seed), {}
            for i in range(start, s.n):
                if i % every == 0 and i < stop:
                    X, Y = (x(i), y(i)) if callable(x) else (x, y)
                    p.emit(1, X, Y, 6 + g.normal() * 10 * size, -rise * size * (0.8 + 0.4 * g.random()), (13 * size, 20 * size), (2.0, 3.2), 5 * size, 4 * size, 3.4, 0.5, 5 * size, 0.06, i / 24, 0.10)
                p.step(1 / 24, wind)
                if i >= 0 and i % 2 == 0:
                    out[i // 2] = p.draw(i / 24)
            s._plume[seed] = out
        q = s._plume[seed].get(f // 2)
        return a if q is None or not len(q) else over(a, *fx.smoke(q, tones, soft=3.0, calm=0.75), op)


@cut("c01", 60)
class C01(Sill):
    """before sunrise, all is ready"""

    TINT, SUN = (0.36, 0.44, 0.68), BEFORE
    MOVE = [(0, (540, 960, 1.0)), (59, (556, 1020, 1.07))]

    def play(s, st, f):
        s.rest(st)
        st.pose("kettle", dict(at=KET))

    def under(s, a, f):
        x, y = s.px(KET[0] + TIP[0] - 0.04, KET[1], TIP[2] + 0.02)
        return s.steam(a, f, x, y, 1.0, op=0.55, tones=[tuple(np.multiply(c, (0.66, 0.74, 0.92))) for c in STEAM])


@cut("c02", 72)
class C02(Sill):
    """the water"""

    SUN, DOWN, HORIZON = ROSE, 33, None
    LOOK = (353, 1130, 2.0)
    LAYERS = "coffee", "server", "dripper", "kettle"
    FLY = ("coffee", "dripper", "server", "kettle")
    GO, LAND = 12, 17  # the water leaves the spout, and reaches the coffee

    def tip(s, f):
        u = max(0, f - s.GO) / 24
        k = ease((f - s.GO) / 16)
        a = 2 * math.pi * u / 1.55
        return np.array([POT[0] + 0.33 + 0.17 * k * math.sin(a), 0.02 + 0.15 * k * (math.cos(a) - 1) + 0.08 * k, SEAT + 1.62 + 0.02 * math.sin(a * 0.5)])

    def tilt(s, f):
        return 20 + 13 * ease((f + 6) / 20) + 0.7 * math.sin(f / 24 * 2.1)

    def play(s, st, f):
        w = ease((f - s.LAND) / 34, "out")
        s.rest(st, 0, 0.10 * ease((f - 48) / 24))
        st.pose("dripper", dict(at=(POT[0], POT[1], SEAT), wet=w, foam=ease((f - s.LAND - 5) / 42), rise=ease((f - s.LAND - 3) / 46), t=f / 24))
        st.pose("kettle", dict(tip=s.tip(f), tilt=s.tilt(f)))

    def back(s, f):
        """seen from above: behind it is the sill, and only at the top the foot of the window"""
        return s.ground_() * np.float32((0.86, 0.80, 0.90))

    @functools.lru_cache(1)
    def ground_(s):
        return cv2.GaussianBlur(view(bg(s.PIC), 560, 1440, 1.9), (0, 0), 9).astype(np.float32)

    def water(s, f):
        """the thread of water in the world: the points of it at frame f, as thrown from a spout that moves, and how thick it is there"""
        g, v = 70.0, 3.2
        P, R = [], []
        for k in np.linspace(0, 0.34, 60):  # age of the water in seconds
            b = f / 24 - k
            if b < s.GO / 24:
                break
            M_ = kettle_at(dict(tip=s.tip(b * 24), tilt=s.tilt(b * 24)))
            d = M_[:3, :3] @ unit_(np.array([-0.93, 0, -0.30]))
            p = (M_ @ np.append(TIP, 1))[:3] + d * v * k - np.array([0, 0, 0.5 * g * k * k])
            P.append(p)
            R.append(0.040 / (1 + 0.10 * (v + g * k)) ** 0.5 * 1.22)
            if p[2] < SEAT + 0.60 + 0.16 * ease((f - s.LAND - 3) / 46):
                break
        return np.array(P), np.array(R)

    def over(s, a, f):
        d = f // 2 * 2
        P, R = s.water(d)
        if len(P) < 2:
            return a
        q = np.array([s.px(*p) for p in P])
        z = s.M * s.nearness()[2]
        t = np.gradient(q, axis=0)
        n = np.stack([-t[:, 1], t[:, 0]], 1) / np.maximum(np.hypot(*t.T), 1e-6)[:, None]
        n *= np.where(n[:, :1] > 0, -1, 1)  # to the left, where the light is
        u = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        r = R * z * (1 + 0.10 * np.sin(u / 23 - d * 1.9) + 0.07 * np.sin(u / 9.5 - d * 2.7))
        a = over(a, np.float32([0.36, 0.40, 0.50]), ribbon(q, n, r + 2.6, -r - 2.6), 0.9)
        a = over(a, np.float32([0.74, 0.84, 0.90]), ribbon(q, n, r, -r), 0.93)
        a = over(a, np.float32([0.55, 0.66, 0.77]), ribbon(q, n, -0.25 * r, -r), 0.9)
        on = np.sin(u / 31 - d * 1.3) > -0.55
        a = over(a, np.float32([1, 1, 0.98]), ribbon(q, n, 0.72 * r * on, 0.22 * r * on))
        if d >= s.LAND:  # where it goes in: a dimple with a bright lip, a few beads
            x, y = q[-1]
            w = 1 + 0.12 * math.sin(d * 2.3)
            a = over(a, np.float32([0.42, 0.24, 0.17]), oval(x, y + 2, 30 * w, 11 * w))
            a = over(a, np.float32([0.97, 0.86, 0.70]), np.clip(oval(x, y + 2, 34 * w, 13 * w) - oval(x + 1, y + 1, 27 * w, 9 * w), 0, 1), 0.9)
        return s.steam(a, f, *s.px(POT[0] + 0.1, 0.25, SEAT + 0.70), 2.2, seed=5, op=0.40, start=s.LAND, every=5, wind=40, rise=130)


def unit_(v):
    return v / np.linalg.norm(v)


def ribbon(q, n, a, b):
    """a band along q between a and b pixels to the side, as a mask"""
    m = np.zeros((H, W), np.float32)
    P = np.r_[q + n * np.broadcast_to(a, len(q))[:, None], (q + n * np.broadcast_to(b, len(q))[:, None])[::-1]]
    cv2.fillPoly(m, [np.int32(P * 16)], 1.0, cv2.LINE_AA, 4)
    return m


def oval(x, y, rx, ry):
    m = np.zeros((H, W), np.float32)
    cv2.ellipse(m, (int(x * 16), int(y * 16)), (int(rx * 16), int(ry * 16)), 0, 0, 360, 1.0, -1, cv2.LINE_AA, 4)
    return m


@cut("c03", 60)
class C03(Sill):
    """the drops"""

    SUN = dict(MORNING, key=(1.10, 0.98, 0.84))
    DOWN, HORIZON = 13, None
    LOOK, BLUR = (232, 1430, 2.9), 7
    LAYERS = "coffee", "server", "dripper"
    CAST = server, coffee, dripper
    TINT = (0.94, 0.86, 0.86)
    LET, FALL = (6, 24, 42), 8  # drops let go at these frames and fall so long

    def level(s, f):
        return 0.34 + sum(0.022 * ease((f - q - s.FALL) / 10) for q in s.LET)

    def play(s, st, f):
        L, rings, drop, bead = s.level(f), [], None, None
        for i, q in enumerate((-13, *s.LET)):
            k = f - q
            if 0 <= k < s.FALL:
                u = k / s.FALL
                drop = (SEAT - 0.24 + (L + 0.03 - SEAT + 0.24) * u**1.8, u)
            k = (f - q - s.FALL) / 24
            if k >= 0:
                for d, e in ((0, 1.0), (0.14, 0.7)):
                    if k > d:
                        rings.append((0.0, 0.0, 0.05 + 0.62 * (k - d), e * max(0, 1 - (k - d) / 0.95)))
                if 0.06 < k < 0.36:
                    v = (k - 0.06) / 0.30
                    bead = (L + 0.02 + 0.17 * 4 * v * (1 - v), 0.026)
        nxt = min((q for q in (*s.LET, 62) if q > f), default=62)
        hang = ease(1 - (nxt - f) / 15) if nxt - f < 15 else 0.0
        st.pose("server", dict(at=POT))
        st.pose("coffee", dict(at=POT, level=L, rings=[r for r in rings if r[3] > 0.05], drop=drop, hang=hang, bead=bead))
        st.pose("dripper", dict(at=(POT[0], POT[1], SEAT), wet=1, foam=1, rise=0.6))


@cut("c04", 108)
class C04(Sill):
    """the sun, and the line"""

    MOVE = [(0, (560, 1030, 1.09)), (107, (540, 960, 1.0))]
    LINE = 34

    def play(s, st, f):
        s.rest(st, 1, 0.66)
        st.pose("dripper", dict(at=(POT[0], POT[1], SEAT), wet=1, foam=0.8, rise=0.2))
        st.pose("kettle", dict(at=KET))

    def under(s, a, f):
        x, y = s.px(POT[0], 0.1, SEAT + 0.80)
        a = s.steam(a, f, x, y, 1.5, seed=7, op=0.62, every=5)
        x, y = s.px(KET[0] + TIP[0] - 0.04, KET[1], TIP[2] + 0.02)
        return s.steam(a, f, x, y, 0.8, seed=2, op=0.5, every=7)

    def over(s, a, f):
        """the light comes from the upper left down to the sill"""
        Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
        u = -0.35 + 2.1 * ease(f / 50)
        e = (Y + 0.35 * X) / (H + 0.35 * W) + 0.10 * (field(300, 200, 0, 0, 0, 3, 3) - 0.5)
        m = sm(0.34, 0.0, e - u)[..., None]
        a = a * (np.float32((0.70, 0.66, 0.84)) * (1 - m) + m)
        k = ease((f - s.LINE) / 16)
        if k > 0:
            a = over(a, np.float32([0.30, 0.17, 0.13]), lettering(), 0.95 * k)
        return a


@functools.lru_cache(1)
def lettering():
    return np.maximum(title("慢一点，", 104, "LXGW WenKai", x=0.44, y=0.16, gap=0.16), title("刚刚好", 104, "LXGW WenKai", x=0.58, y=0.235, gap=0.16)).astype(np.float32)
