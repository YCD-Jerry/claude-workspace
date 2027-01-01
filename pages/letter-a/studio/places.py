"""The places of the film, each one painting measured once, and what several cuts share."""

from cast import LH, LW, TALL
from fx import strokes
from people import STAND, add, change, gait, reach
from rig import between, rot
from geo import T
from scene import *

up = lambda f, a, b, k="io": ease((f - a) / (b - a), k)  # 0 until frame a, 1 from frame b on
SUNNY = (0.62, 0.40, -0.66)  # the way the light goes, all through the film: from the upper left
INDOORS = (0.50, 0.22, -0.95)
poster = lambda pic, sun=SUNNY, **k: hand("flat", lit(pic, sun, k.pop("tint", None)), **k)
GONE = dict(at=(0, 0, -60), size=0.01)  # where a thing waits that is not in the picture
NONE = dict(line=[(0, 0, -60), (0, 0, -60.1), (0, 0, -60.2)])  # the same for a ribbon


def glints(a, t, top, low=H, n=90, pace=0.0, seed=3, col=(0.93, 0.98, 0.95), op=0.75, keep=None):
    """flat dashes of light on a painted sea, small at the horizon, long near us; each comes and goes on twos. pace: pixels a second the nearest drift by"""
    g, L = np.random.default_rng(seed), []
    k = int(t * 12)
    for i in range(n):
        u = g.random() ** 1.5
        x0, ph, life = g.random(), g.random() * 40, 14 + 14 * g.random()
        y = top + 6 + u * (low - top - 6)
        v = ((k + ph) % life) / life
        r = math.sin(math.pi * v) * (10 + 74 * u) * (0.6 + 0.6 * g.random())
        x = (x0 * (W + 200) + pace * t * (0.06 + 0.94 * u)) % (W + 200) - 100
        if r > 3:
            L.append(([(x - r, y), (x, y - 0.6), (x + r, y)], 1.2 + 4.2 * u, op))
    m = strokes(L)
    if keep is None:  # only where the painting has water
        keep = np.clip((cv2.GaussianBlur(a[..., 2] - a[..., 0], (0, 0), 3) - 0.16) * 12, 0, 1)
    return over(a, np.float32(col), m * keep)


def flat(a, col, *P, soft=1.0, op=1.0):
    """one flat shape of a poster"""
    return over(a, np.float32(col), patch(*P, soft=soft), op)


def flag(p, way, t, L=0.17, n=8, amp=0.03, side=(0, 0, 1)):
    """points of a ribbon's end that flies from p"""
    way = np.asarray(way, float) / np.linalg.norm(way)
    u = np.linspace(0, 1, n)
    return [tuple(np.asarray(p, float) + way * L * v + np.asarray(side, float) * amp * (0.3 + v) * v * 2 * math.sin(9 * t * 1.3 - 5.5 * v)) for v in u]


def gulls(a, f, *birds, col=(1.0, 0.99, 0.95), tip=(0.30, 0.34, 0.44)):
    """gulls as a poster has them, two white wings and a body. birds: (x, y, half the span, which way, where in its beat)"""
    k = f // 2 * 2
    for x, y, r, way, ph in birds:
        q = (k + ph) % 56
        u = math.sin(q * 0.56) if q < 34 else 0.35  # a few beats, then it glides
        y = y + 0.10 * r * math.sin(k * 0.11 + ph) - 0.10 * r * u * (q < 34)
        W_ = []
        for s, near in ((-1, 0.86), (1, 1.0)):
            P = np.array([(0, 0), (0.34 * s * near, -0.30 - 0.18 * u), (0.66 * s * near, -0.26 - 0.34 * u), (1.0 * s * near, -0.02 - 0.55 * u)]) * r + [x, y]
            v = np.linspace(0, 1, 14)[:, None]
            C = (1 - v) ** 3 * P[0] + 3 * (1 - v) ** 2 * v * P[1] + 3 * (1 - v) * v**2 * P[2] + v**3 * P[3]
            n = np.array([0, 1.0]) * (0.15 * r * (1 - v) ** 0.55)
            W_.append(np.concatenate([C, (C + n)[::-1]]))
            a = flat(a, col, *W_[-1], soft=0.8)
            a = flat(a, tip, *np.concatenate([C[10:], (C + n)[10:][::-1]]), soft=0.8)
        b = [(x + way * r * (0.42 * math.cos(t)) + 0.0, y + 0.075 * r + 0.085 * r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 20)]
        a = flat(a, col, *b, soft=0.8)
        a = flat(a, (0.98, 0.66, 0.18), (x + way * 0.40 * r, y + 0.045 * r), (x + way * 0.54 * r, y + 0.095 * r), (x + way * 0.40 * r, y + 0.115 * r), soft=0.8)
    return a


def photo(a, x, y, k=1.0):
    """he and she in a frame on the wall: black hair and glasses, two braids and a yellow dress"""
    q = lambda col, *P, **o: flat(a, col, *[(x + k * u, y + k * v) for u, v in P], **o)
    disc = lambda u, v, r, r2=None, a0=0, a1=360: [(u + r * math.cos(w), v + (r2 or r) * math.sin(w)) for w in np.radians(np.linspace(a0, a1, 24))]
    box_ = lambda l, t, r, b: [(l, t), (r, t), (r, b), (l, b)]
    a = q((0.86, 0.80, 0.69), *box_(-62, -74, 72, 88))
    a = q((0.60, 0.36, 0.23), *box_(-68, -82, 64, 80))
    a = q((0.99, 0.97, 0.91), *box_(-58, -72, 54, 70))
    a = q((0.55, 0.80, 0.84), *box_(-48, -62, 44, 60))
    a = q((0.18, 0.58, 0.62), *box_(-48, 8, 44, 60))
    a = q((0.97, 0.94, 0.87), (-44, 60), (-40, 22), (-26, 12), (0, 12), (12, 24), (16, 60))
    a = q((0.96, 0.76, 0.63), *disc(-14, -12, 20, 23))
    a = q((0.20, 0.16, 0.20), *disc(-14, -18, 22, 20, 180, 360))
    for u in (-22, -6):
        a = q((0.27, 0.24, 0.28), *disc(u, -8, 6.5))
        a = q((0.97, 0.82, 0.70), *disc(u, -8, 4.5))
    a = q((1.0, 0.75, 0.14), (4, 60), (12, 36), (28, 36), (38, 60))
    a = q((0.36, 0.21, 0.18), *box_(3, 20, 9, 46))
    a = q((0.36, 0.21, 0.18), *box_(31, 20, 37, 46))
    a = q((0.96, 0.78, 0.65), *disc(20, 20, 14, 15))
    a = q((0.36, 0.21, 0.18), *disc(20, 15, 16, 14, 180, 360))
    return a


class Village(Scene):
    PIC, HORIZON = "village", 540
    AT, M = (1120, 1036), 275
    WIND = (0.9, 0.2, 0.0)
    SUN = property(lambda s: poster("village"))


class Home(Scene):
    """the post stands at x = -.19; who leans on it stands at 0"""
    PIC, HORIZON = "room", 480
    AT, M = (1060, 930), 430
    SUN = property(lambda s: poster("room", INDOORS))
    DARK, EDGE = 0.26, ((0, 818), (W, 818))

    def under(s, a, f):
        if s.PIC != "room":
            return a
        x, y, z = s.LOOK
        return photo(a, (760 - x) * z + W / 2, (430 - y) * z + H / 2, z)  # always on the same spot of the wall


class Flat(Home):
    """the same room in town: he sees her standing at 0"""
    PIC, EDGE = "flat", ((0, 820), (W, 820))
    SUN = property(lambda s: poster("flat", INDOORS))


class Hall(Scene):
    PIC, HORIZON = "entrance", 560
    AT, M = (960, 930), 400
    SUN = property(lambda s: poster("entrance", INDOORS))
    DARK, EDGE = 0.30, ((0, 832), (W, 832))


class Ride(Scene):
    """the lens goes along with something that rolls to the right: it stays where it is, the land behind drifts, the road tears past"""
    AT, M, HORIZON = (960, 900), 300, 540
    PACE, DRIFT = 4.0, 150  # metres a second; pixels a second of the painting
    X0 = 980

    def way(s, f):
        """metres gone at frame f"""
        return s.PACE * f / 24

    def back(s, f):
        return view(bg(s.PIC, 2592, H), s.X0 + s.DRIFT * s.way(f) / s.PACE, H / 2, 1.0, w=W)

    def at_road(s, f, x, y):
        """a thing that stands by the road at x metres of the way, y deep -> its pixel now"""
        return s.px(x - s.way(f), y, 0)
