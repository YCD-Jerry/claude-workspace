"""The way: bicycle, ferry, train, van. In every cut the red end of the ribbon looks out, and the light goes from noon to dusk."""

from cast import BB, WR, bike, cap, crate, ferry, gull, letter, paper, postman, rail, ribbon, sack, sealed, train, van
from people import on
from places import *
from birds import perk


def rider(s, st, f, v, lean=0.0):
    """the postman on his bicycle at the origin, v metres a second"""
    roll = v * f / 24
    crank = math.degrees(roll / WR) / 2.6
    st.pose("bike", dict(at=(0, 0, 0.006 * math.sin(f * 1.3)), turn=(lean, 0, 90), roll=roll, crank=crank))
    man = st.cast["postman"]
    z, leg = man.K["size"], man.K["leg"]
    feet = []
    for sgn in (1, -1):  # left pedal, right pedal, in the bicycle
        a = math.radians(crank)
        y, h = BB[1] + 0.165 * sgn * math.sin(a), BB[2] - 0.165 * sgn * math.cos(a)
        feet.append((0.012 * sgn, (y - 0.02) / z, (h - 0.05) / z + 0.05, 10 + 12 * math.sin(a + (0 if sgn > 0 else math.pi))))
    p = dict(STAND, at=(0, 0, 0), turn=(0, 0, 90), hips=(0, 0.20 / z, -0.055), pelvis=(10, 2.0 * math.sin(math.radians(crank)), 0), torso=(20, 0, 0), head=(-20, 0, -16 + 4 * math.sin(f * 0.1)), feet=tuple(feet), smile=0.7, eyes=blink(f, 20, 70), look=(-0.1, 0))
    st.pose("postman", p)
    for side, x in (("L", 1), ("R", -1)):
        p = reach(man, p, side, st.at("root", (0.27 * x, -0.20, 1.08), "bike"), 1, grip=0.8, elbow=(0.5 * x, 0.6, -0.6))
    st.pose("postman", p)
    st.pose("cap", on(man))


@cut("b1", 84)
class B1(Ride):
    """along the coast road, the red end flying out of the saddlebag"""
    PIC = "coast"
    SUN = property(lambda s: poster("coast"))
    CAST, LAYERS = (bike, postman, cap, letter), ("letter bike postman cap",)
    PACE, DRIFT, M, AT = 5.0, 110, 420, (900, 960)
    WIND = (-5.0, 0.5, 0.3)
    MOVE = [(0, (985, 540, 1.0)), (84, (925, 560, 1.10))]

    def play(s, st, f):
        rider(s, st, f, s.PACE)
        w = math.sin(f * 1.3)
        st.pose("letter", dict(at=(-0.60, -0.135, 0.83 + 0.006 * w), turn=(0, -6 + 1.5 * w, 0), size=1.15))

    def under(s, a, f):
        a = glints(a, f / 24, 545, 700, n=50, pace=-90)
        for i in range(-3, 40):  # white stones along the road
            x, y = s.at_road(f, i * 2.3 - 3.1, 1.35)
            if -80 < x < W + 80:
                k = s.M * 0.93
                a = flat(a, (0.99, 0.95, 0.85), (x - 0.11 * k, y), (x - 0.09 * k, y - 0.42 * k), (x + 0.09 * k, y - 0.42 * k), (x + 0.11 * k, y))
                a = flat(a, (0.90, 0.34, 0.27), (x - 0.098 * k, y - 0.25 * k), (x - 0.092 * k, y - 0.35 * k), (x + 0.092 * k, y - 0.35 * k), (x + 0.098 * k, y - 0.25 * k))
                a = flat(a, (0.66, 0.68, 0.72), (x + 0.05 * k, y), (x + 0.045 * k, y - 0.42 * k), (x + 0.09 * k, y - 0.42 * k), (x + 0.11 * k, y), op=0.55)
        L = []
        g = np.random.default_rng(4)
        for i in range(60):  # the road goes by
            x, y = s.at_road(f, i * 0.9 - 4 + g.random(), g.uniform(-0.7, 0.9))
            L.append(([(x, y), (x + 60 + 90 * g.random(), y)], 3.5, 0.5))
        return over(a, np.float32((0.82, 0.74, 0.60)), strokes(L))

    def over(s, a, f):
        """flowers at the lens"""
        g = np.random.default_rng(9)
        for i in range(14):
            q, n = i * 1.35 - 2 + 0.7 * g.random(), int(g.integers(3, 6))
            x = s.px(0, -0.75)[0] + (q - s.way(f) * 1.25) * s.M * 1.35
            B = [(g.uniform(-60, 60), g.uniform(70, 150), g.uniform(-26, 10), g.random()) for _ in range(n + 5)]
            if not -200 < x < W + 200:
                continue
            a = over(a, np.float32((0.16, 0.46, 0.30)), strokes([([(x + b, H + 10), (x + b + d * 0.3, H - h * 0.6), (x + b + d, H - h)], 8, 1.0) for b, h, d, _ in B]))
            for b, h, d, r in B[:n]:
                m = np.zeros((H, W), np.float32)
                cv2.circle(m, (int((x + b + d) * 8), int((H - h) * 8)), int((13 + 7 * r) * 8), 1.0, -1, cv2.LINE_AA, 3)
                a = over(a, np.float32((0.99, 0.79, 0.22) if r < 0.6 else (0.97, 0.45, 0.33)), m)
        return a


class Sea(Scene):
    PIC, HORIZON = "sea", 540
    AT, M, LENS = (960, 700), 44, 50
    SUN = property(lambda s: poster("village"))  # lit from the sea itself everybody turns green


@cut("b2", 60)
class B2(Sea):
    """noon. the ferry crosses between the islands"""
    CAST = (ferry,)
    LAYERS = FLY = ("ferry",)
    WIND = (-1.5, 0, 0)
    MOVE = [(0, (960, 540, 1.0)), (60, (980, 548, 1.05))]

    def x(s, f):
        return -6.5 + 3.3 * f / 24

    def play(s, st, f):
        t = f / 24
        st.pose("ferry", dict(at=(s.x(f), 0, 0.10 * math.sin(t * 2.0)), turn=(0, 0.5 * math.sin(t * 1.7), 0)))

    def under(s, a, f):
        a = glints(a, f / 24, s.HORIZON + 8, n=110)
        t = f / 24
        a = gulls(a, f, (1330 + 70 * t, 330, 46, 1, 0), (1480 + 64 * t, 250, 34, 1, 25))
        x, y = s.px(s.x(f) - 3.75, 0, 8.9)
        return funnel(a, f, x, y, -1)

    def over(s, a, f):
        """the sea closes over the keel; foam at the bow and a wake"""
        t, (x0, y), (x1, _) = f / 24, s.px(s.x(f) - 12.2, -2.5, 0), s.px(s.x(f) + 11.0, -2.5, 0)
        P = [(x0 - 30, y + 90)] + [(x, y - 3 + 7 * math.sin(x * 0.030 + t * 5) + 3 * math.sin(x * 0.011 - t * 3)) for x in np.linspace(x0 - 30, x1 + 60, 60)] + [(x1 + 60, y + 90)]
        a = over(a, glints(s.back(f), t, s.HORIZON + 8, n=110), patch(*P, soft=1.0))
        k = f // 2
        foam = np.float32((0.99, 0.98, 0.92))
        a = flat(a, foam, *[(x1 - 20 + 90 * u, y + 2 - (34 + 8 * math.sin(k * 1.9)) * math.sin(math.pi * u) ** 0.8 * (1 - 0.5 * u)) for u in np.linspace(0, 1, 14)], (x1 + 60, y + 12), (x1 - 40, y + 12))
        L = []
        g = np.random.default_rng(2)
        for i in range(26):
            u = (g.random() + t * 0.25) % 1
            v = g.uniform(-1, 1)
            x = x0 + 60 - 620 * u
            L.append(([(x - 50 * (1 - u) - 14, y + 16 + v * (8 + 46 * u)), (x + 40 * (1 - u) + 8, y + 15 + v * (8 + 46 * u))], 5.5 * (1 - u) + 2, 1 - u ** 2))
        for i in range(12):
            u = (i / 12 + t * 0.5) % 1
            x = lerp(x1, x0, u)
            L.append(([(x - 46, y + 11 + 5 * math.sin(i * 2.1)), (x + 46, y + 9 + 5 * math.sin(i * 2.1))], 4.5, 0.9))
        return over(a, foam, strokes(L))


def funnel(a, f, x, y, way=-1, tones=((0.99, 0.95, 0.86), (0.93, 0.88, 0.82))):
    """smoke of a poster: a string of flat discs that grow as they drift away"""
    for k, (c, d) in enumerate(((tones[1], 9), (tones[0], 0))):
        m = np.zeros((H, W), np.float32)
        for i in range(11):
            u = (i + (f / 24 * 2.2) % 1) / 11
            r = (11 + 52 * u ** 0.8) * (1 - sm(0.75, 1.0, u)) * (1 + 0.16 * math.sin(i * 2.4 - int(f / 24 * 2.2) * 2.4))
            cx, cy = x + way * (380 * u ** 1.1), y - 6 - 120 * u ** 0.7 + 10 * math.sin(i - int(f / 24 * 2.2))
            r > 1 and cv2.circle(m, (int((cx - d * 0.4) * 8), int((cy + (d * 0.6 if k == 0 else -3)) * 8)), int(r * (1.0 if k == 0 else 0.86) * 8), 1.0, -1, cv2.LINE_AA, 3)
        a = over(a, np.float32(c), m)
    return a


class Deck(Scene):
    """on the ferry, by the rail. The deck is built, only sea and sky are painted"""
    PIC, HORIZON = "sea", 540
    AT, M = (960, 960), 470
    SUN = property(lambda s: poster("village"))  # lit from the sea itself everybody turns green
    WAY = -1  # the sea goes by to the left

    def heave(s, f):
        t = f / 24
        return 9 * math.sin(t * 2.0), 0.35 * math.sin(t * 1.6 + 1)

    def back(s, f):
        d, r = s.heave(f)
        a = glints(bg("sea"), f / 24, 548, n=120, pace=260 * s.WAY, seed=12)
        return view(a, 960 - s.WAY * 22 * f / 24, 600 + d, 1.18, rot=r)


@cut("b3", 108)
class B3(Deck):
    """a gull has seen the red end: it pulls, the letter comes up out of the sack, the horn blows, off it goes"""
    CAST, LAYERS = (rail, sack, crate, sealed, ribbon, gull), ("rail ribbon sealed sack crate gull",)
    FLY = ("rail+ribbon+sealed+sack+crate+gull",)
    LOOK = (960, 690, 1.42)
    SACK = (-0.10, 0.30, 0)
    WIND = (-2, 0.3, 0)

    def set(s):
        st = super().set()
        return st

    def play(s, st, f):
        t = f / 24
        st.pose("rail", dict())
        st.pose("sack", dict(at=s.SACK, turn=(0, 0, 0)))
        st.pose("crate", dict(at=(0.56, 0.42, 0), turn=(0, 0, 8)))
        pull = max(up(f, 44, 48) * 0.35, 0) + 0.35 * up(f, 54, 58) + 0.45 * up(f, 64, 69)
        back_ = up(f, 74, 80, "in")
        rise = 0.17 * pull * (1 - back_) + 0.018 * math.sin((f - 80) * 1.1) * math.exp(-max(f - 80, 0) / 5) * (f > 80)
        E = np.array([s.SACK[0] + 0.02, 0.23, 0.655 + rise])
        st.pose("sealed", dict(at=tuple(E), turn=(0, 7 - 10 * pull * (1 - back_), 0)))
        root = E + [-0.055, -0.012, LH / 2 - 0.02]
        # the gull: flies in, lands on the rim, looks, takes it, pulls three times, flies off
        rim = np.array([0.36, 0.34, 0.585])
        step = np.array([0.050, 0, 0]) * 0
        if f < 24:
            u = ease(f / 24, "out")
            at_ = lerp((2.1, 0.0, 1.55), tuple(rim), u)
            b = dict(at=(at_[0], at_[1], at_[2] + 0.10 * math.sin(math.pi * u)), turn=(-34 * up(f, 12, 22), 0, -84), tuck=1 - up(f, 15, 21), flap=(60, 20, -44, 0)[(f // 2) % 4], spread=0.9)
        elif f < 74:
            tug = 0.5 * up(f, 40, 43) + pull * 1.0
            jerk = sum(math.exp(-(((f - k) / 2.4) ** 2)) for k in (48, 58, 69))
            b = dict(at=tuple(rim + [0.03 * pull, 0, 0]), turn=(10 * up(f, 36, 42) - 16 * jerk - 8 * pull, 0, -84), **{**perk(f if f < 34 else 34, seed=6), **(dict(head=(lerp(20, -8, pull) * up(f, 36, 42), 0, 0), eyes=1.0) if f >= 34 else {})}, spread=0.25 + 0.5 * jerk)
            if f >= 70:
                b.update(head=(-25, 0, 0), eyes=1.0)
        else:
            u = (f - 74) / 24
            p = np.array(rim) + [0.06 + 2.6 * u ** 1.25, -0.1 * u, 0.15 * u + 1.55 * u ** 1.1]
            b = dict(at=tuple(p), turn=(-26, 0, lerp(-84, 84, up(f, 74, 80))), tuck=up(f, 76, 82), flap=(66, 24, -50, 0)[f // 2 % 4], spread=0.8)
        st.pose("gull", b)
        beak = np.array(st.at("eye", (0, -0.30, -0.02), "gull"))
        if 42 <= f < 74:
            u = np.linspace(0, 1, 9)
            sag = 0.05 * (1 - min(pull * 1.2, 1))
            line = [tuple(root + (beak - root) * v - np.array([0, 0, sag * 4 * v * (1 - v)])) for v in u]
            line += [tuple(beak + np.array([0.05 * w, -0.02, -0.07 * w])) for w in (0.5, 1.0)]
        else:
            loose = up(f, 74, 80) if f >= 74 else 1
            line = flag(root, (lerp(-0.25, 0.8, up(f, 34, 42)) if f < 74 else lerp(0.8, -0.25, up(f, 74, 86)), -0.1, 0.9), t, L=0.24, amp=0.035, side=(1, 0, -0.5))
        st.pose("ribbon", dict(line=line, knot=False, wide=0.036, side=(0, 1, 0)))


@cut("b4", 72)
class B4(Scene):
    """afternoon. the green train on the viaduct"""
    PIC, HORIZON = "rail", 540
    AT, M = (960, 640), 33
    DOWN = 1
    CAST = (train,)
    LAYERS = FLY = ("train",)
    SUN = property(lambda s: poster("rail"))

    def back(s, f):
        return view(bg("rail", 2592, H), 1120 + 150 * f / 72, H / 2, 1.0, w=W)

    def play(s, st, f):
        st.pose("train", dict(at=(-22 + 15.5 * f / 24, 0, 0.03 * (f % 4 < 2))))


@cut("b5", 96)
class B5(Scene):
    """in the mail van of the train: fields at the window, a tunnel, and behind it the town at dusk"""
    PIC, HORIZON = "rail", 540
    AT, M = (960, 980), 560
    DOWN = 5
    CAST, LAYERS = (sack, letter), ("letter sack",)
    FLY = ("letter+sack",)
    WIND = (-1.6, 0.3, 0.2)
    SUN = property(lambda s: poster("rail"))
    THEN = property(lambda s: dict(SUN=poster("city")))
    IN, OUT = 44, 62  # the tunnel

    def then(s, f):
        return 0.0 if f < (s.IN + s.OUT) / 2 else 1.0

    def dark(s, f):
        return up(f, s.IN, s.IN + 4) * (1 - up(f, s.OUT, s.OUT + 5))

    def play(s, st, f):
        k = 0.006 * math.sin(f * 1.6) + 0.010 * (f % 24 < 2)
        st.pose("sack", dict(at=(0.10, 0, 0.16 + k), turn=(0, 1.2 * math.sin(f * 0.26), 0), size=1.30))
        st.pose("letter", dict(at=(0.04, -0.05, 1.035 + 1.3 * k), turn=(0, -8 + 2.0 * math.sin(f * 0.26 - 0.6), 0), size=1.45))

    def back(s, f):
        t = f / 24
        if f < (s.IN + s.OUT) / 2:
            p = bg("rail", 2592, H)
            p = np.vstack([p[60:636], p[806:]])  # the same land without the viaduct: the train stands on that
            v = cv2.warpAffine(p, np.float32([[1.2, 0, -1.2 * (60 + 300 * t)], [0, 1.2, 110 - 1.2 * 262]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        else:
            v = view(bg("city", 2592, H), 1000 + 150 * (t - 2), 400, 1.25, w=W)
        L = []
        for i in range(12):  # what stands close by the line
            x = 2300 + i * 1150 + 260 * (i % 3) - 2300 * t
            if -60 < x < W + 60 and not s.IN < f < s.OUT:
                v = flat(v, (0.30, 0.36, 0.40) if f < 50 else (0.28, 0.20, 0.36), (x - 13, 0), (x + 13, 0), (x + 13, H), (x - 13, H), soft=6)
        X = np.arange(W, dtype=np.float32)
        k = X > W - (f - s.IN) * 420 if f < (s.IN + s.OUT) / 2 else X < W - (f - s.OUT) * 420  # the mouth of the tunnel runs over the window, and the daylight after it
        if k.any():
            v = np.where(k[None, :, None], np.float32((0.07, 0.09, 0.14)), v).astype(np.float32)
        if s.IN + 4 < f < s.OUT:
            d = 1.0
            for i in range(8):  # lamps in the tunnel
                x = (i * 760 - 3800 * t) % 6080 - 700
                v = flat(v, (1.0, 0.82, 0.42), (x, 330), (x + 210, 330), (x + 210, 346), (x, 346), soft=5, op=d)
        # the wall of the van, flat as paper, with its window
        wall, lip, shelf, edge = np.float32((0.21, 0.52, 0.42)), np.float32((0.97, 0.90, 0.74)), np.float32((0.78, 0.50, 0.30)), np.float32((0.58, 0.34, 0.22))
        x0, x1, y0, y1, r = 250, 1670, 120, 790, 60
        rr = lambda q: [(cx + (r + q) * math.cos(w), cy + (r + q) * math.sin(w)) for cx, cy, w0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)) for w in np.radians(np.linspace(w0, w0 + 90, 8))]
        shake_ = 2.5 * math.sin(f * 1.6)
        a = np.empty_like(v)
        a[:] = wall
        for i in range(0, 20):
            a[:, i * 110 : i * 110 + 4] = wall * 0.86
        a = flat(a, lip, *rr(26))
        a = over(a, v, patch(*rr(0)))
        a = flat(a, lip, (952, y0), (968, y0), (968, y1), (952, y1)) if False else a
        a = flat(a, shelf, (0, 860 + shake_), (W, 860 + shake_), (W, 1010 + shake_), (0, 1010 + shake_))
        a = flat(a, edge, (0, 1010 + shake_), (W, 1010 + shake_), (W, H), (0, H))
        # light falls through the window on the shelf
        if f < s.IN + 2 or f > s.OUT:
            c = (1.0, 0.93, 0.70) if f < 50 else (1.0, 0.70, 0.52)
            a = flat(a, c, (430, 862 + shake_), (1560, 862 + shake_), (1760, 1008 + shake_), (560, 1008 + shake_), op=0.35)
        return a

    def after(s, a, f):
        d = s.dark(f)
        late = up(f, s.OUT, s.OUT + 6)
        a = a * (1 - 0.06 * late * np.float32((0.0, 1.4, 1.0)))
        return a * (1 - d * np.float32((0.62, 0.60, 0.46)))


@cut("b6", 72)
class B6(Ride):
    """dusk. the post van in the big town, the lamps come on"""
    PIC = "city"
    SUN = property(lambda s: poster("city", tint=s.DUSK))
    CAST, LAYERS = (van, ribbon), ("van ribbon",)
    PACE, DRIFT, M, AT, X0 = 8.0, 190, 190, (900, 950), 970
    KERB = 812
    DUSK = (0.90, 0.78, 0.88)

    def back(s, f):
        return super().back(f) * np.float32(s.DUSK)

    WIND = (-7, 0, 0.5)

    def way(s, f):
        """it brakes at the end"""
        t, t0 = f / 24, 46 / 24
        return 8.0 * t if t < t0 else 8.0 * t0 + 8.0 * (t - t0) - 2.9 * (t - t0) ** 2

    def play(s, st, f):
        brake = up(f, 46, 54)
        st.pose("van", dict(at=(0.5 * up(f, 0, 50), 0, 0), roll=s.way(f), nod=0.9 * brake + 0.25 * math.sin(f * 0.9), sink=0.012 * math.sin(f * 1.1)))
        q = lerp(1.0, 0.25, up(f, 46, 66))  # its red end is caught in the door at the back
        st.pose("ribbon", dict(line=flag((-2.58 + 0.5 * up(f, 0, 50), 0.0, 1.62), (-1, 0, -0.1 - 1.6 * (1 - q)), f / 24, L=0.62, n=14, amp=0.07 * q + 0.01, side=(0, 0, 1)), knot=False, wide=0.085, side=(0, 1, 0)))

    def under(s, a, f):
        L = []
        for i in range(30):
            x, y = s.at_road(f, i * 2.6 - 5, 1.9)
            x2, _ = s.at_road(f, i * 2.6 - 3.9, 1.9)
            L.append(([(x, y), (x2, y)], 9, 0.9))
        a = over(a, np.float32((0.98, 0.86, 0.66)), strokes(L))
        g = np.zeros((H, W), np.float32)
        for i in range(8):  # lamps: each goes on as the van comes by
            x, y = s.at_road(f, i * 5.2 - 3.2, 3.0)[0], s.KERB
            if -260 < x < W + 260:
                top = y - 4.6 * s.M * 0.84
                a = flat(a, (0.25, 0.19, 0.36), (x - 7, y), (x - 5, top), (x + 5, top), (x + 7, y))
                a = flat(a, (0.25, 0.19, 0.36), (x - 5, top), (x + 90, top - 12), (x + 90, top - 2), (x + 5, top + 12))
                on_ = f > 8 + 7 * i
                a = flat(a, (1.0, 0.90, 0.56) if on_ else (0.62, 0.50, 0.58), (x + 54, top - 2), (x + 108, top - 2), (x + 100, top + 18), (x + 62, top + 18))
                if on_:
                    a = flat(a, (1.0, 0.86, 0.52), (x + 62, top + 18), (x + 100, top + 18), (x + 250, y), (x - 90, y), soft=3, op=0.22)
        return a
