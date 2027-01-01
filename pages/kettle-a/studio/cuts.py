"""Four cuts, 12.5 s, upright. One windowsill, one morning: the kettle before sunrise, the water, the drops, the sun.

c01 60   before sunrise: everything stands ready, a little steam at the spout
c02 72   the water: it starts, draws circles, the coffee swells
c03 60   the drops: one, two, three
c04 108  the sun comes over the hills and down to the sill; the line"""

from scene import *
from comp import field, title
import fx
from cast import bed_top, kettle, dripper, server, coffee, curtain, kettle_at, GLASS_RGB, TIP, SEAT, LIP, inner

TITLE, LANG, POSTER = "慢一点，刚刚好", "zh", ("c04", 100)
ALT = "清晨的窗台，铜色细长嘴的手冲壶把热水慢慢浇进滤杯，咖啡一滴一滴落进玻璃壶，窗外天亮了。"

MORNING = dict(LIGHT["gold"], sun=(0.82, 0.10, -0.52), key=(1.12, 1.01, 0.84), sky=(0.80, 0.78, 0.82), amb=(0.66, 0.64, 0.74), dark=(0.48, 0.47, 0.58), glow=1.0)
BEFORE = dict(MORNING, key=(0.66, 0.72, 0.90), sky=(0.52, 0.58, 0.76), amb=(0.40, 0.46, 0.66), dark=(0.28, 0.33, 0.50), rim=(170, 190, 226), ink=(22, 22, 40), inklit=(52, 42, 56), glow=0.62)
VIOLET = dict(MORNING, key=(0.86, 0.82, 0.92), sky=(0.66, 0.66, 0.82), amb=(0.54, 0.54, 0.72), dark=(0.38, 0.39, 0.56), rim=(216, 206, 226), glow=0.80)
ROSE = dict(MORNING, key=(1.02, 0.90, 0.86), sky=(0.74, 0.70, 0.82), amb=(0.62, 0.59, 0.73), dark=(0.45, 0.43, 0.58), glow=0.92)

POT = (-1.20, 0.0, 0.0)  # where the server stands, and the dripper on it
KET = (1.02, -0.10, 0.0)  # where the kettle stands


class Sill(Scene):
    PIC, HORIZON = "window", 1040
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

    def steam(s, a, f, x, y, size=1.0, seed=2, op=0.5, lean=0.25, tint=(1, 1, 1), since=-99, high=520, strands=3):
        """what rises from something hot: a few ribbons that climb, swing wider and tear. recipes.steam is a chimney, this is a cup.
        Two flat tones, thin. since: the frame at which it begins"""
        C, A = wisps(f // 2, x, y, size, seed, lean, since, high, strands)
        return over(a, C * np.float32(tint), A, op)


@functools.lru_cache(8)
def _grid(k=2):
    return np.mgrid[0:H:k, 0:W:k].astype(np.float32)


def wisps(d, x, y, size, seed, lean, since, high, strands):
    t, L = d / 12, high * size
    Y, X = _grid()
    h = (y - Y) / L  # 0 at the source, 1 where it is gone
    k = H // 2, W // 2
    n1 = cv2.resize(field(90 * size, 150 * size, 0, t * 150 * size, t * 0.35, 3, seed), k[::-1]) - 0.5
    n2 = cv2.resize(field(70 * size, 130 * size, 0, t * 170 * size, t * 0.5, 2, seed + 7), k[::-1]) - 0.5
    hh = np.clip(h, 0, 1.3)
    best = np.full(k, -9.0, np.float32)
    front = (t - since / 24) * 170 * size / L  # how far the first of it has come
    for i in range(strands):
        p = seed * 1.7 + i * 2.4
        c = x + size * (16 * (i - (strands - 1) / 2) * (0.3 + hh) + lean * 150 * hh**1.5 + (8 + 62 * hh) * hh**0.5 * np.sin(5.2 * hh + p - t * 1.5) + 90 * n1 * hh)
        w = size * (9 + 62 * hh) * (0.85 + 0.4 * np.sin(6.0 * hh - t * 2.0 + 2 * p)) * (1 - 0.62 * hh)
        tip = 2.2 * np.clip((h - front + 0.34 + 0.07 * i) / 0.34, 0, 2)  # the first of it ends in a point
        best = np.maximum(best, 1 - np.abs(X - c) / np.maximum(w, 1.0) - 1.5 * np.clip(hh - 0.30 - 0.12 * i, 0, 1) - tip + 0.9 * n2 * hh**0.5)
    best = np.where((h > -0.004) & (h < np.minimum(front + 0.25 * n1, 1.1)), best - 3 * np.clip(hh - 0.85, 0, 1), -9)
    best = cv2.GaussianBlur(np.clip(best, -1.2, 1.0), (0, 0), 6 * size)  # no corners: this is air
    out = cv2.GaussianBlur((best > 0.0).astype(np.float32), (0, 0), 1.3)
    ins = cv2.GaussianBlur((best > 0.42).astype(np.float32), (0, 0), 1.0)
    root = sm(-0.004, 0.06, h)
    A = cv2.resize(((0.50 * out + 0.50 * ins) * root).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    q = cv2.resize(ins, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    return (np.float32([0.93, 0.92, 0.94]) * (1 - q) + np.float32([1.0, 0.99, 0.97]) * q).astype(np.float32), A


@cut("c01", 60)
class C01(Sill):
    """before sunrise, all is ready"""

    TINT, SUN = (0.36, 0.44, 0.68), BEFORE
    MOVE = [(0, (540, 960, 1.0)), (59, (544, 998, 1.045))]

    def play(s, st, f):
        s.rest(st)
        st.pose("kettle", dict(at=KET))

    def under(s, a, f):
        x, y = s.px(KET[0] + TIP[0] - 0.04, KET[1], TIP[2] + 0.02)
        return s.steam(a, f, x, y, 0.8, op=0.62, tint=(0.70, 0.78, 0.94), lean=1.0, strands=2)


@cut("c02", 72)
class C02(Sill):
    """the water"""

    SUN, DOWN, HORIZON = VIOLET, 42, None
    LOOK = (428, 1120, 1.45)
    LAYERS = "coffee", "server", "dripper", "kettle"
    FLY = ("coffee", "dripper", "kettle")
    DRIPS = (34, 42, 49, 55, 61, 67)  # the first of it comes through
    GO, LAND = 12, 17  # the water leaves the spout, and reaches the coffee

    def tip(s, f):
        u = max(0, f - s.GO) / 24
        k = ease((f - s.GO) / 16)
        a = 2 * math.pi * u / 2.1
        return np.array([POT[0] + 0.33 + 0.17 * k * math.sin(a), 0.16 + 0.13 * k * (math.cos(a) - 1) + 0.10 * k, SEAT + 1.78 + 0.02 * math.sin(a * 0.5)])

    def tilt(s, f):
        return 20 + 13 * ease((f + 6) / 20) + 0.7 * math.sin(f / 24 * 2.1)

    def play(s, st, f):
        w = ease((f - s.LAND) / 34, "out")
        s.rest(st, 0, 0.050 + 0.13 * ease(max(0, f - s.DRIPS[0] - 5) / 38, "out"), drop=next(((SEAT - 0.30 - 0.80 * ((f - q) / 5) ** 1.7, (f - q) / 5) for q in s.DRIPS if 0 <= f - q < 5), None))
        st.pose("dripper", dict(at=(POT[0], POT[1], SEAT), wet=w, foam=ease((f - s.LAND - 5) / 42), rise=ease((f - s.LAND - 3) / 46), t=f / 24))
        st.pose("kettle", dict(tip=s.tip(f), tilt=s.tilt(f)))

    def back(s, f):
        """seen from above: behind it is the sill, and only at the top the foot of the window"""
        return s.ground_() * np.float32((0.66, 0.64, 0.82))

    @functools.lru_cache(1)
    def ground_(s):
        M_ = np.float32([[1.7, 0, W / 2 - 1.7 * 560], [0, 3.1, 800 - 3.1 * 1400]])  # from above the sill is deeper: drawn out until it fills the lower half
        return cv2.GaussianBlur(cv2.warpAffine(bg(s.PIC), M_, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), (0, 0), 9).astype(np.float32)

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
            R.append(0.031 / (1 + 0.10 * (v + g * k)) ** 0.5 * 1.22)
            if p[2] < SEAT + bed_top(ease((f - s.LAND - 3) / 46)):
                break
        return np.array(P), np.array(R)

    def between(s, a, name, f):
        """the steam of the coffee goes up behind the spout"""
        return s.steam(a, f, *s.px(POT[0] - 0.10, 0.15, SEAT + 0.72), 1.35, seed=9, op=0.50, lean=0.5, strands=2, high=620, since=s.LAND - 12, tint=(0.90, 0.88, 0.98)) if name == "kettle" else a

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
        return a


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

    SUN = ROSE
    DOWN, HORIZON = 13, None
    LOOK, BLUR = (540 + 218 * POT[0] - 14, 1462, 3.0), 7
    LAYERS = "coffee", "server", "dripper"
    CAST = server, coffee, dripper
    TINT = (0.84, 0.76, 0.86)
    MOVE = [(0, (540, 960, 1.0)), (59, (540, 1000, 1.05))]
    LET, FALL = (4, 22, 34, 46), 8  # drops let go at these frames and fall so long

    def level(s, f):
        return 0.22 + 0.05 * f / s.n + sum(0.035 * ease((f - q - s.FALL) / 10) for q in s.LET)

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
                        rings.append((0.035 * math.sin(i * 2.3), 0.05 * math.cos(i * 1.7), 0.05 + 0.62 * (k - d), e * max(0, 1 - (k - d) / 0.95)))
                if 0.06 < k < 0.36:
                    v = (k - 0.06) / 0.30
                    bead = (L + 0.02 + (0.17, 0.12, 0.20, 0.10, 0.16)[i] * 4 * v * (1 - v), (0.026, 0.020, 0.028, 0.018, 0.024)[i])
        nxt = min((q for q in (*s.LET, 62) if q > f), default=62)
        hang = ease(1 - (nxt - f) / 15) if nxt - f < 15 else 0.0
        st.pose("server", dict(at=POT))
        st.pose("coffee", dict(at=POT, level=L, rings=[r for r in rings if r[3] > 0.05], drop=drop, hang=hang, bead=bead))
        st.pose("dripper", dict(at=(POT[0], POT[1], SEAT), wet=1, foam=1, rise=0.6))

    def back(s, f):
        """the night leaves the window first: the next cut opens on a rose sky"""
        k = ease(f // 2 * 2 / s.n) * (0.06 + 0.94 * sm(0.38, 0.26, np.arange(H)[:, None, None] / H))  # the wood has the warmth already
        return (super().back(f) * (1 + np.float32((0.62, 0.20, 0.0)) * k)).astype(np.float32)

    def over(s, a, f):
        """the morning goes on meanwhile"""
        k = ease(f / s.n)
        return a * (np.float32((0.84, 0.82, 0.96)) * (1 - k) + np.float32((1.0, 0.97, 0.98)) * k)


@cut("c04", 108)
class C04(Sill):
    """the sun, and the line"""

    MOVE = [(0, (540, 1012, 1.06)), (107, (540, 960, 1.0))]
    LINE = 34

    def play(s, st, f):
        s.rest(st, 1, 0.54)
        st.pose("dripper", dict(at=(POT[0], POT[1], SEAT), wet=1, foam=0.8, rise=0.2))
        st.pose("kettle", dict(at=KET))

    def under(s, a, f):
        x, y = s.px(POT[0], 0.1, SEAT + 0.80)
        a = s.steam(a, f, x, y, 1.15, seed=7, op=0.60, high=440)
        x, y = s.px(KET[0] + TIP[0] - 0.04, KET[1], TIP[2] + 0.02)
        return s.steam(a, f, x, y, 0.6, seed=2, op=0.5, strands=2)

    def over(s, a, f):
        """the light comes from the upper left down to the sill"""
        Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
        u = -0.30 + 1.75 * ease((f + 6) / 84)
        e = (Y + 0.35 * X) / (H + 0.35 * W) + 0.10 * (field(300, 200, 0, 0, 0, 3, 3) - 0.5)
        m = sm(0.62, 0.0, e - u)[..., None]
        a = a * (np.float32((0.78, 0.71, 0.84)) * (1 - m) + m)
        a = over(a, np.float32([0.25, 0.22, 0.34]), flock(f // 2 / 12 - 0.9), 0.7)
        k = ease((f - s.LINE) / 14), ease((f - s.LINE - 16) / 14)  # one pane, a breath, the other pane
        for q, m in zip(k, lettering()):
            a = over(a, np.float32([0.24, 0.17, 0.20]), m, 0.96 * q) if q > 0 else a
        return a


def flock(t):
    """three birds, far off, over the hills"""
    m = np.zeros((H, W), np.float32)
    for i, (dx, dy, z, p) in enumerate(((0, 0, 1.0, 0), (-58, 24, 0.85, 1.7), (-96, -20, 0.75, 3.1))):
        x, y = 90 + 205 * t + 0.8 * dx, 800 - 46 * t + 0.8 * dy + 5 * math.sin(t * 2 + p)
        if not (135 < x < 515 or 560 < x < 940):  # behind the frame of the window
            continue
        w = math.sin(t * 15 + p) if math.sin(t * 1.9 + p) > -0.5 else 0.25
        s, u = 13 * z, 8 * z * w
        v = np.linspace(-1, 1, 21)
        b = np.abs(v)
        P = np.stack([x + s * v * (1 + 0.12 * (v < 0)) - 3 * z * b, y - u * b**1.4 - 5 * z * np.sin(b * np.pi)], 1)
        q = np.stack([0 * v, 2.9 * z * (1 - b) ** 0.6 + 0.3], 1)  # wings that end in points
        cv2.fillPoly(m, [np.int32(np.r_[P - 0.5 * q, (P + 0.5 * q)[::-1]] * 16)], 1.0, cv2.LINE_AA, 4)
        cv2.ellipse(m, (int((x + 1.5 * z) * 16), int((y + 0.5) * 16)), (int(5.2 * z * 16), int(1.9 * z * 16)), -8, 0, 360, 1.0, -1, cv2.LINE_AA, 4)
    return cv2.GaussianBlur(m, (0, 0), 0.7)


@functools.lru_cache(1)
def lettering():
    """on the two panes of the window; its bar is the pause"""
    return [title(t, 94, "LXGW WenKai", x=x / W, y=300 / H, gap=0.10).astype(np.float32) for t, x in (("慢一点，", 350), ("刚刚好", 752))]
