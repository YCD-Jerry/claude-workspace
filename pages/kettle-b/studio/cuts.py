"""Twelve seconds at a window. Four cuts, one sill, painted before and after sunrise; the morning is a mix of the two (Sill.sun)."""

from scene import *
from cast import kettle, server, brew, dripper, tip, pouring, BEDZ
from comp import _fld
import fx

TITLE, LANG, POSTER = "慢一点，刚刚好", "zh", ("c04", 80)
ALT = "清晨的窗台，铜色细长嘴的手冲壶把热水细细浇下，咖啡一滴一滴落进玻璃壶，天亮了。"
SUNDIR = (0.80, -0.12, -0.52)
DAY = dict(LIGHT["gold"], sun=SUNDIR, key=(1.13, 1.03, 0.86), sky=(0.78, 0.79, 0.86), amb=(0.62, 0.61, 0.70), dark=(0.44, 0.45, 0.57))
DIM = dict(LIGHT["night"], sun=SUNDIR, key=(0.58, 0.67, 0.86), sky=(0.45, 0.54, 0.75), skydir=(-0.2, 0.1, -1), amb=(0.37, 0.45, 0.65), dark=(0.25, 0.32, 0.50), rim=(168, 190, 224), ink=(20, 20, 36), inklit=(40, 40, 60))
CLEAR = dict(DAY, key=(1, 1, 1), sky=(1, 1, 1), amb=(1, 1, 1), dark=(1, 1, 1), rim=None)  # for glass: one flat tone, lines, highlights
JUGX, LIFT = -1.35, 1.19
HOME = dict(at=(0.95, 0, 0), turn=(0, 0, 28))
CURTAIN = ((20, 300), (262, 300), (250, 1505), (40, 1505))


class Both:
    """every drawing twice, by the light before sunrise and after it"""

    def __init__(s, h):
        s.h = h

    def draw(s, st, name, i, scene):
        if name == "server":
            return s.h.draw(st, name, i, CLEAR)
        s.h.draw(st, name, i, DAY)
        s.h.draw(st, name + "_dim", i, DIM)

    def __getattr__(s, k):
        return getattr(s.h, k)


@functools.lru_cache(1)
def drape():
    """how freely the curtain hangs: fast at the rod, loose at the hem"""
    return patch(*CURTAIN, soft=22) * sm(150, 1400, np.arange(H, dtype=np.float32))[:, None] ** 0.8


def wisp(a, x, y, f, high=420, wide=34, seed=0, op=1.0, tint=(1, 1, 1)):
    """steam from a cup, not from a chimney: one thin ribbon that curls and tears, two flat tones with a clean edge"""
    t = f // 2 / 12
    x0, x1, y0, y1 = (int(v) for v in (max(x - 5 * wide, 0), min(x + 5 * wide, W), max(y - high, 0), min(y + 4, H)))
    if x1 - x0 < 8 or y1 - y0 < 8 or op <= 0:
        return a
    X, Y = np.meshgrid(np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32))
    h = (y - Y) / high
    c = x + wide * (1.5 * np.sin(h * 4.6 - t * 2.1 + seed) * h + 0.5 * np.sin(h * 10 - t * 3.3 + 2 * seed) * h + 0.9 * h)
    n = _fld(y1 - y0, x1 - x0, wide * 1.3, high * 0.24, 700.0 * seed, 5000 + y0 - y + t * high * 0.62, t * 0.5, 3, 11 + seed, 1)[: y1 - y0, : x1 - x0]
    q = np.abs(X - c) / (wide * (0.20 + 1.25 * np.clip(h, 0, 1)))
    v = 0.92 - q + 1.5 * (n - 0.5) - 0.75 * np.clip(h, 0, 1) ** 1.5
    m = (0.34 * sm(0.20, 0.27, v) + 0.30 * sm(0.58, 0.65, v)) * sm(0.0, 0.05, h) * sm(1.0, 0.75, h) * op
    a = a.copy()
    a[y0:y1, x0:x1] = over(a[y0:y1, x0:x1], np.float32(tint), m.astype(np.float32))
    return a


def line(P, w, soft=0.0):
    """a ribbon through the points P, w wide at each of them, as a mask"""
    P, w = np.asarray(P, float), np.broadcast_to(np.asarray(w, float), (len(P),))
    d = np.gradient(P, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(*d.T)[:, None] + 1e-6)
    m = np.zeros((H, W), np.float32)
    q = np.concatenate([P + n * w[:, None] / 2, (P - n * w[:, None] / 2)[::-1]])
    cv2.fillPoly(m, [np.int32(q * 16)], 1.0, cv2.LINE_AA, 4)
    return cv2.GaussianBlur(m, (0, 0), soft) if soft else m


class Sill(Scene):
    PIC, AT, M, HORIZON = "day", (540, 1640), 195, 1170
    CAST = brew, server, dripper, kettle
    LAYERS = "brew", "server", "dripper", "kettle"
    SUN, PRE = DAY, 0
    LOOK = (540, 1000, 1.10)
    MORNING = (0.0, 0.0)  # how much of the day is there at the beginning and at the end of the cut
    SWEEP = None  # (from, to): in these frames the sun comes in from the left

    def cels(s, h):
        super().cels(Both(h))

    def sun(s, f, edge):
        """0 before sunrise .. 1 day, for every pixel of the picture. Where the sun comes in it has an edge"""
        b = lerp(*s.MORNING, f / s.n)
        if not s.SWEEP:
            return np.full((H, W), b, np.float32)
        u = ease((f - s.SWEEP[0]) / (s.SWEEP[1] - s.SWEEP[0]))
        q = (0.72 * np.arange(W, dtype=np.float32)[None] / W + 0.28 * np.arange(H, dtype=np.float32)[:, None] / H)
        return (b + (1 - b) * sm(-edge, edge, u * (1 + 2 * edge) - edge - q)).astype(np.float32)

    def back(s, f):
        a = [sway(bg(n), f / 24, drape(), 15, 1) for n in ("dawn", "day")]
        a = over(*[view(q, *s.nearness()) for q in a], s.sun(f, 0.30))
        return (cv2.GaussianBlur(a, (0, 0), s.BLUR) if s.BLUR else a).astype(np.float32)

    def layer(s, name, f):
        if name == "server":
            C, A = super().layer(name, f)
            l = C @ np.float32([0.3, 0.59, 0.11])
            ink, lit = sm(0.74, 0.50, l), sm(0.03, 0.10, C[..., 0] - C[..., 2])
            k = s.sun(f, 0.08)[..., None]
            C = over(np.float32([0.86, 0.94, 0.97]) * C ** 0, C, ink)
            C = (C * (1 - lit[..., None]) + lit[..., None]) * (np.float32([0.56, 0.66, 0.86]) * (1 - k) + np.float32([1.0, 0.98, 0.93]) * k)
            return C.astype(np.float32), (A * np.maximum(np.maximum(0.15, 0.92 * ink), 0.72 * lit)).astype(np.float32)
        (C, A), (D, B) = super().layer(name, f), super().layer(name + "_dim", f)
        return over(D, C, s.sun(f, 0.08)), np.maximum(A, B)

    def shoot(s, f):
        s.DARK = lerp(0.20, 0.42, float(s.sun(f, 0.08).mean()))
        return super().shoot(f)

    def air(s, f):
        """the colour of steam"""
        k = float(s.sun(f, 0.3).mean())
        return tuple(lerp((0.70, 0.78, 0.92), (1.0, 0.97, 0.91), k))

    def ware(s, st, level, **q):
        st.pose("brew", dict(at=(JUGX, 0, 0), level=level))
        st.pose("server", dict(at=(JUGX, 0, 0), turn=(0, 0, 200)))
        st.pose("dripper", dict(at=(JUGX, 0, LIFT), **q))


@cut("c01", 60)
class C01(Sill):
    """before sunrise: the kettle waits at the window, hot"""

    MORNING = (0.0, 0.10)
    MOVE = [(0, (540, 960, 1.0)), (60, (540, 1000, 1.055))]

    def play(s, st, f):
        s.ware(st, 0.0, wet=0, foam=0)
        st.pose("kettle", HOME)

    def over(s, a, f):
        x, y = s.px(*tip(HOME)[0])
        return wisp(a, x - 4, y - 2, f + 50, 430, 30, 1, 1.0, s.air(f))


@cut("c02", 72)
class C02(Sill):
    """a thin stream of hot water on the coffee, round and round"""

    HORIZON, DOWN = None, 25
    LOOK, BLUR = (372, 1180, 2.0), 5
    MORNING = (0.28, 0.45)
    FLY = ("kettle",)
    G, V, START = 34.0, 1.5, 9  # the fall is slower than it would be: this film is about that

    def drop(s):
        return BEDZ + LIFT + 0.10

    def aimat(s, f):
        """where the water lands: a small circle, once in two seconds"""
        w, r = 2 * math.pi * f / 46, 0.04 + 0.13 * ease(f / 30)
        return np.array([JUGX + r * math.cos(w), -0.05 - r * math.sin(w), s.drop()])

    def kettle(s, f):
        tilt = 27 - 15 * (1 - ease((f + 3) / 14)) + 2 * ease(f / 72)
        q = dict(at=(0, 0, 0), turn=(0, -tilt, 20))
        d = tip(dict(q, turn=(0, -27, 20)))[1] * s.V
        h = 1.42
        t = (d[2] + math.sqrt(d[2] ** 2 + 2 * s.G * h)) / s.G
        return pouring(s.aimat(f) + [-d[0] * t, -d[1] * t, h + 0.16 * (1 - ease((f + 3) / 14))], tilt, 20)

    def stream(s, f):
        """the water that has left the spout, newest first: every drop goes on from where the spout was then"""
        o = []
        for a in np.linspace(0, 0.5, 90):
            e = f - a * 24
            if e < s.START:
                break
            p, d = tip(s.kettle(e))
            p = p + d * s.V * a + [0, 0, -s.G * a * a / 2]
            o.append(p)
            if p[2] < s.drop() - 0.02:
                break
        return o

    def play(s, st, f):
        g = s.aimat(f)
        u = ease((f - 14) / 52, "out")
        s.ware(st, 0.04 + 0.16 * ease((f - 30) / 42), wet=u, foam=u, pour=(g[0] - JUGX, g[1]))
        st.pose("kettle", s.kettle(f))

    def over(s, a, f):
        d = f - f % 2
        k = float(s.sun(f, 0.3).mean())
        P = s.stream(d)
        if len(P) > 2:
            q = np.array([s.px(*p) for p in P])
            v = np.linspace(0, 1, len(q))
            w = np.interp(v, (0, 0.12, 0.6, 1), (17, 12, 9, 8)) + 1.1 * np.sin(v * 21 - d * 1.9)
            tone = lambda lo, hi: np.float32(lerp(lo, hi, k))
            a = over(a, tone((0.20, 0.28, 0.42), (0.38, 0.50, 0.58)), line(q, w + 5) * 0.9)
            a = over(a, tone((0.66, 0.79, 0.93), (0.86, 0.95, 0.98)), line(q, w))
            a = over(a, tone((0.84, 0.92, 1.0), (1, 1, 0.98)), line(q - [1.5, 0], w * 0.34 * (0.45 + 0.55 * (np.sin(v * 15 - d * 1.25) > -0.2))))
            if P[-1][2] < s.drop() + 0.03:
                x, y = q[-1]
                for i in range(2):  # rings where it goes in
                    u = (d / 10 + i / 2) % 1
                    m = np.zeros((H, W), np.float32)
                    cv2.ellipse(m, (int(x * 16), int(y * 16)), (int((12 + 40 * u) * 16), int((5 + 17 * u) * 16)), 0, 0, 360, 1, 3, cv2.LINE_AA, 4)
                    a = over(a, tone((0.72, 0.70, 0.74), (0.98, 0.90, 0.74)), m * (1 - u) * 0.8)
        x, y = s.px(JUGX, 0, LIFT + 0.75)
        u = ease((f - 20) / 26)
        a = wisp(a, x - 120, y, f + 30, 620, 46, 2, u, s.air(f))
        return wisp(a, x + 105, y + 6, f + 90, 480, 38, 5, 0.9 * u, s.air(f))


@cut("c03", 60)
class C03(Sill):
    """drop by drop into the glass"""

    HORIZON, DOWN = None, 13
    LOOK, BLUR = (292, 1492, 3.1), 7
    MORNING = (0.52, 0.70)
    DROPS, FALL = (3, 15, 27, 39, 51), 7  # one on every beat

    def level(s, f):
        return 0.34 + 0.12 * f / s.n

    def play(s, st, f):
        s.ware(st, s.level(f), wet=1, foam=1)
        st.pose("kettle", dict(HOME, at=(9, 0, 0)))  # in the hand, not in this picture

    def seen(s, name, f):
        return name != "kettle"

    def under(s, a, f):
        return a

    def between(s, a, name, f):
        if name != "server":
            return a
        k = float(s.sun(f, 0.3).mean())
        top, low = s.px(JUGX, 0, 1.03), s.px(JUGX, 0, s.level(f))
        dark, lit = np.float32(lerp((0.16, 0.10, 0.12), (0.30, 0.13, 0.07), k)), np.float32(lerp((0.50, 0.42, 0.44), (0.90, 0.55, 0.26), k))
        for n, hit in enumerate((-9, *s.DROPS, 63)):  # hit: the frame in which it lets go
            e = f - hit
            m, x = np.zeros((H, W), np.float32), top[0] + (-3, 2, 0, 4, -2, 1, 0)[n]
            if -8 <= e < 0:  # it gathers, hangs
                u = ease((e + 9) / 9)
                cv2.ellipse(m, (int(x * 16), int((top[1] + 9 * u) * 16)), (int(13 * u * 16), int(17 * u * 16)), 0, 0, 360, 1, -1, cv2.LINE_AA, 4)
            elif 0 <= e < s.FALL:
                y = top[1] + 14 + (low[1] - top[1] - 14) * ((e + 0.5) / s.FALL) ** 1.8
                r, t = 11.5, 26 + 4 * e
                q = [(x + r * math.sin(b), y - r * math.cos(b) if math.cos(b) < 0.45 else y - t * (math.cos(b) - 0.45) / 0.55 - 0.45 * r) for b in np.linspace(0, 2 * math.pi, 40)]
                cv2.fillPoly(m, [np.int32(np.array(q) * 16)], 1.0, cv2.LINE_AA, 4)
            if m.any():
                a = over(over(a, dark * 0.5, cv2.dilate(m, np.ones((5, 5)))), dark, m)
                a = over(a, lit, cv2.erode(m, np.ones((5, 5))) * (np.roll(m, 7, 1) < 0.5))
            e -= s.FALL
            if 0 <= e < 26:  # a ring runs out, and a second one after it
                for lag, z in ((0, 1.0), (5, 0.7)):
                    u = (e - lag) / 20
                    if not 0 <= u < 1:
                        continue
                    m = np.zeros((H, W), np.float32)
                    R = 18 + 300 * (1 - (1 - u) ** 1.7)
                    cv2.ellipse(m, (int(x * 16), int(low[1] * 16)), (int(R * 16), int(R * 0.225 * 16)), 0, 0, 360, 1, 5 if u < 0.4 else 3, cv2.LINE_AA, 4)
                    a = over(a, lit, m * (1 - u) ** 0.8 * z)
                if e < 6:  # the crown it throws up
                    for dx, hh in ((-26, 30), (24, 38), (4, 52)):
                        u = (e + 1) / 7
                        y = low[1] - 4 * hh * u * (1 - u)
                        m = np.zeros((H, W), np.float32)
                        cv2.circle(m, (int((x + dx * (0.5 + u)) * 16), int(y * 16)), int((6.5 - 3 * u) * 16), 1, -1, cv2.LINE_AA, 4)
                        a = over(a, dark, m)
        return a

    def over(s, a, f):
        x, y = s.px(JUGX - 0.52, 0, 1.2)
        return a


@cut("c04", 96)
class C04(Sill):
    """the sun is up, the coffee is there"""

    MORNING, SWEEP = (0.62, 0.72), (2, 34)
    MOVE = [(0, (540, 985, 1.055)), (96, (540, 960, 1.0))]

    def play(s, st, f):
        s.ware(st, 0.66, wet=1, foam=1)
        st.pose("kettle", HOME)

    def over(s, a, f):
        u = ease((f - 8) / 40)
        b = beams((-160, 120), 47, 26, f / 24, seed=4, reach=2300, soft=16) * (1 - 0.75 * patch((283, 222), (916, 222), (916, 1412), (262, 1412), soft=30))
        a = screen(a, b[..., None] * np.float32([1, 0.86, 0.58]) * 0.42 * u)
        a = screen(a, fx.motes(f / 24, 70)[..., None] * b[..., None] * np.float32([1, 0.92, 0.74]) * 1.4 * u)
        x, y = s.px(JUGX, 0, LIFT + 0.80)
        a = wisp(a, x - 30, y, f + 40, 470, 32, 3, 1.0, s.air(f))
        a = wisp(a, x + 48, y + 4, f + 95, 350, 26, 6, 0.9, s.air(f))
        x, y = s.px(*tip(HOME)[0])
        a = wisp(a, x - 4, y - 2, f + 20, 300, 22, 1, 0.7, s.air(f))
        m = lettering() * sm(0, 0.22, (f - 30) / 26 * 1.3 - np.linspace(0, 1, W, dtype=np.float32))[None]
        return over(a, np.float32([0.24, 0.16, 0.15]), m.astype(np.float32))


@functools.lru_cache(1)
def lettering():
    return title("慢一点，刚刚好", 80, "LXGW WenKai", 0.56, 0.262, 0.08)
