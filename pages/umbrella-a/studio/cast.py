"""Granny, her grandson, the umbrella, the country bus and the stop. People come out of the kit; the rest is built here."""

from geo import *
from label import label
from people import *
from rig import Puppet, rot

c = lambda n, rgb, **k: mat(n, rgb, ink=k.pop("ink", tuple(0.42 * v for v in rgb)), smooth=True, **k)
fixed = lambda name, parts, **k: Puppet(name, {"root": (None, (0, 0, 0))}, parts, {}, lambda q, pup: {"root": q["M"] if "M" in q else T(*q.get("at", (0, 0, 0)), *q.get("turn", (0, 0, 0)))})


def soak(p, side, top):
    """pose["wet"] 0..1: rain eats into the sweater from this shoulder down the arm and the flank. A hard ragged edge, like a second colour painted on"""
    WET = c(p.name + " wet", tuple(0.56 * v for v in top))
    RIM = c(p.name + " damp", tuple(0.78 * v for v in top))
    TOP, trunk, x = mat(p.name + " top"), p.live["trunk"], 1 if side == "L" else -1

    def wet(W, pose):
        g, w = trunk(W, pose), float(pose.get("wet", 0.0))
        if w <= 0:
            return g
        near, z = g.skin, np.linalg.norm(W["chest"][:3, 0])
        sh, el, ha = (W[k + side][:3, 3] for k in ("ua", "fa", "ha"))
        I = np.linalg.inv(W["chest"])

        def skin(P, cls, pid):
            cls, pid = near(P, cls, pid)
            q = P @ I[:3, :3].T + I[:3, 3]  # in heights, in the chest
            d = np.minimum(np.linalg.norm((P - sh) / z * [1, 1, 0.8], axis=1), 0.02 + np.linalg.norm((P - (sh + el) / 2) / z * [1, 1, 0.55], axis=1))
            d = np.minimum(d, 0.05 + np.linalg.norm((P - (el + ha) / 2) / z * [1, 1, 0.55], axis=1))
            rag = 0.009 * np.sin(q[:, 2] * 62 + 1.6 * np.sin(q[:, 0] * 40)) + 0.003 * np.sin(q[:, 2] * 150 + 1)
            e = 0.145 * w - d + rag * min(1, 3 * w)
            e = np.where(x * q[:, 0] < 0.014 + 0.010 * np.sin(q[:, 2] * 55), -1, e)  # the other half stays dry
            return np.where((cls == TOP) & (e > 0.014), WET, np.where((cls == TOP) & (e > 0), RIM, cls)), pid

        g.skin = skin
        return g

    p.live["trunk"] = wet
    return p


HAIR_ = (206, 206, 212)
SKIN_ = (1.20, 1.06, 0.96)  # the kit warms the shade of skin for sunny days; in grey light it came out brighter than the lit side, like dirt on the face
def knot(p, hair):
    """the bun gets a colour and an outline of its own, or it melts into the head from behind"""
    HAIR, BUN, mop = mat(p.name + " hair"), c(p.name + " bun", tuple(0.90 * v for v in hair)), p.live["hair"]
    hz = dict(zip(mop.__code__.co_freevars, mop.__closure__))["hz"].cell_contents
    mid, r = hz(0, 0.90, 0.98), hz(1, 0, 0)[0] - hz(0, 0, 0)[0]

    def tied(W, pose):
        g = mop(W, pose)
        near, I = g.skin, np.linalg.inv(W["head"])

        def skin(P, cls, pid):
            cls, pid = near(P, cls, pid)
            on = np.linalg.norm(P @ I[:3, :3].T + I[:3, 3] - mid, axis=1) < 0.50 * r
            return np.where(on & (cls != BUN), BUN, cls), np.where(on, pid + 7, pid)

        g.skin = skin
        return g

    p.live["hair"] = tied
    return p


LILAC = (198, 174, 204)


def granny():
    p = person("granny", **dict(GRANNY, size=1.50, top=("sweater", LILAC), legs=("trousers", (78, 84, 108)), shoes=(70, 62, 66), hair=("bun", HAIR_)))
    SHADE[mat("granny skin")] = SKIN_
    RGB[mat("granny shine")] = np.float32(HAIR_) * 1.06  # a faint band of light: a white one looked like snow
    knot(p, HAIR_)
    return soak(p, "R", LILAC)


def boy():
    p = person("boy", **dict(BOY, size=1.14, heads=4.7, top=("shirt", (250, 246, 234)), legs=("shorts", (66, 96, 146)), shoes=(232, 232, 226)))
    SHADE[mat("boy skin")] = SKIN_
    SHADE[mat("boy top")] = (1.24, 1.24, 1.24)  # white stays white under the umbrella, it must not turn into a grey shirt
    BAG, FLAP, STRAP = c("bag", (244, 190, 72)), c("bag flap", (222, 156, 54)), c("bag strap", (206, 138, 48))
    b = M().join(rbox(0.205, 0.100, 0.230, 0.040, BAG, 0), T(0, 0.118, -0.012)).join(rbox(0.155, 0.040, 0.095, 0.018, BAG, 2), T(0, 0.172, -0.062))
    b.join(rbox(0.212, 0.108, 0.085, 0.034, FLAP, 3), T(0, 0.120, 0.070))
    for x in (1, -1):
        way = spline([(0.058, 0.085, 0.090), (0.064, 0.040, 0.118), (0.066, -0.020, 0.108), (0.066, -0.066, 0.050), (0.070, -0.070, -0.010), (0.088, -0.030, -0.070), (0.084, 0.070, -0.098)], 6)
        b.join(tube(way * [x, 1, 1], 0.011, STRAP, 5, 8))  # spline() keeps x above 0, so mirror afterwards
    p.live["bag"] = lambda W, pose: M().join(b, W["chest"])
    return p


R, SHAFT = 0.62, 0.84  # of the umbrella: half its width, and from the hand to the crown


def umbrella():
    """its origin is the place where it is held, its shaft is +Z"""
    RED, DEEP, IN, STEEL, WOOD = c("canopy", (222, 86, 62)), c("canopy b", (206, 70, 52)), c("canopy inside", (172, 74, 64), shade=(0.92, 0.84, 0.86)), c("steel", (122, 122, 130)), c("handle", (132, 86, 58))
    n, k = 8, 9
    a = -np.linspace(0, 2 * np.pi, n * k, endpoint=False)
    u = np.linspace(0.02, 1, 12)[:, None]
    s = np.sin(a * n / 2) ** 2  # 0 on a rib, 1 between two
    rad = R * u * (1 - 0.085 * u**3 * s)
    G = np.stack([rad * np.cos(a), rad * np.sin(a), SHAFT - 0.27 * u**2.1 + 0.030 * u**3 * s], -1)
    top = sheet(G, RED, 0, IN, True, th=0.012, per=1)

    def gores(P, cls, pid):
        g = np.floor((np.arctan2(P[:, 1], P[:, 0]) / (2 * np.pi) * n) % n)
        return np.where((cls == RED) & (g % 2 == 1), DEEP, cls), pid + g * (cls != IN)

    top.skin = gores
    m = M().join(tube([(0, 0, -0.10), (0, 0, SHAFT + 0.005)], 0.0085, STEEL, 20, 8)).join(tube([(0, 0, SHAFT - 0.01), (0, 0, SHAFT + 0.075)], [0.016, 0.006], STEEL, 21, 8))
    m.join(tube([(0, 0, 0.06), (0, 0, -0.10)] + [(0.044 - 0.044 * math.cos(q), 0, -0.166 - 0.046 * math.sin(q)) for q in np.linspace(0, np.pi, 13)] + [(0.088, 0, -0.15)], 0.0145, WOOD, 22, 10))
    for i in range(n):
        t = 2 * np.pi * i / n
        rib = [(R * v * math.cos(t) * 0.995, R * v * math.sin(t) * 0.995, SHAFT - 0.27 * v**2.1 - 0.012) for v in np.linspace(0.05, 1, 7)]
        m.join(tube(rib, 0.0035, STEEL, 23, 5)).join(tube([(0, 0, SHAFT - 0.30), rib[3]], 0.003, STEEL, 24, 5))
        m.join(sphere(0.009, STEEL, 25, 6, 8), T(R * math.cos(t), R * math.sin(t), SHAFT - 0.275))
    p = fixed("umbrella", [("canopy", "root", top), ("shaft", "root", m)])
    p.tips = [np.array([R * math.cos(t), R * math.sin(t), SHAFT - 0.285]) for t in 2 * np.pi * np.arange(n) / n]
    p.rest = dict(at=(0, 0, 0))
    p.poses = [dict(turn=(0, 24, 0)), dict(turn=(-30, 0, 0)), dict(turn=(50, 0, 0))]
    return p


def post():
    """the stop: a pole, a board with the name of the place, a stone foot"""
    IRON_, WHITE, BLUE, STONE = c("post", (106, 116, 124)), c("board", (240, 238, 226)), c("board blue", (58, 104, 148)), c("stone", (150, 150, 144))
    m = M().join(rbox(0.34, 0.30, 0.13, 0.04, STONE, 0), T(0, 0, 0.055)).join(tube([(0, 0, 0.1), (0, 0, 2.28)], 0.028, IRON_, 1, 12))
    b = M().join(plate([(-0.46, -0.20), (0.46, -0.20), (0.46, 0.20), (-0.46, 0.20)], 0.035, WHITE, 2))
    b.skin = lambda P, cls, pid: (np.where((abs(P[:, 2]) > 0.165) | (abs(P[:, 0]) > 0.43), BLUE, cls), pid)
    label(b, "青石桥", at=(0, -0.0175, 0), wide=0.74, col=(36, 50, 74), font="/usr/share/fonts/truetype/lxgw-wenkai/LXGWWenKai-Bold.ttf", deep=0.03)
    p = Puppet("post", {"root": (None, (0, 0, 0)), "board": ("root", (0, -0.045, 1.98))}, [("pole", "root", m), ("board", "board", b)], {}, lambda q, pup: {"root": T(*q.get("at", (0, 0, 0)), *q.get("turn", (0, 0, 0)))})
    p.rest = dict(at=(0, 0, 0))
    return p


DOOR = (-2.38, -1.56)  # of the bus, from its middle, front edge and back edge
SILL = 0.40  # how high its floor is at the door


def bus():
    """an old country minibus, its nose towards -Y. Its door, on its right, slides back along the side: pose["door"] 0..1. pose["roll"]: how far the wheels have gone, pose["nod"]: degrees"""
    CREAM, TEAL, BAND, GLASS, SHINE, DIM, RUB, TYRE, HUB, LAMP, TAIL = (
        c("bus cream", (238, 228, 202)), c("bus teal", (82, 134, 128)), c("bus band", (212, 110, 74)), c("bus glass", (120, 146, 160)), c("bus shine", (176, 198, 204)), c("bus dim", (84, 80, 88), kind="inside"),
        c("bus rubber", (70, 72, 80)), c("bus tyre", (62, 62, 70)), c("bus hub", (176, 178, 180)), c("bus lamp", (255, 236, 180), kind="glow"), c("bus tail", (206, 70, 56)))  # fmt: skip
    L, B = 2.8, 1.05
    prism = lambda P, z0, z1, pid: M().join(plate(P, z1 - z0, CREAM, pid, bev=0.02), T(0, 0, (z0 + z1) / 2, rx=-90))
    arc = lambda cx, cy, r, a0, a1: [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.radians(np.linspace(a0, a1, 7))]
    far = arc(B - 0.3, L - 0.3, 0.3, 0, 90)
    low = arc(B - 0.3, -L + 0.3, 0.3, -90, 0) + far + arc(-B + 0.25, L - 0.25, 0.25, 90, 180) + [(-B, DOOR[1]), (-B + 0.75, DOOR[1]), (-B + 0.75, DOOR[0]), (-B, DOOR[0])] + arc(-B + 0.3, -L + 0.3, 0.3, 180, 270)
    full = arc(B - 0.3, -L + 0.3, 0.3, -90, 0) + far + arc(-B + 0.25, L - 0.25, 0.25, 90, 180) + arc(-B + 0.3, -L + 0.3, 0.3, 180, 270)
    WHEELS = (-1.02, 1.75)
    m = M().join(prism(low, SILL - 0.08, 2.16, 0)).join(prism(full, 2.16, 2.50, 0)).join(rbox(2 * B - 0.06, 2 * L - 0.10, 0.26, 0.12, CREAM, 1, wob=0), T(0, 0, 2.52))
    m.join(rbox(0.76, DOOR[1] - DOOR[0], 0.05, 0.01, RUB, 9, wob=0), T(-B + 0.39, sum(DOOR) / 2, SILL - 0.03))
    wins = [(-1.42, -0.46), (-0.34, 0.62), (0.74, 1.66), (1.78, 2.56)]

    def paint(P, cls, pid):
        x, y, z = P.T
        side, front = x < -B + 0.02, y < -L + 0.16
        hole = (x > -B + 0.03) & (x < -B + 0.77) & (y > DOOR[0] - 0.02) & (y < DOOR[1] + 0.02) & (z < 2.17) & (z > 0.3) & (abs(y) < L - 0.3)
        col = np.where(z < 0.98, TEAL, CREAM)
        col = np.where((z > 0.98) & (z < 1.06), BAND, col)
        col = np.where(z < SILL + 0.02, RUB, col)
        q = pid * 1.0
        for i, (a, b) in enumerate(wins):
            f = side & (y > a) & (y < b) & (z > 1.24) & (z < 2.0)
            g = ((y * 0.8 + z + 0.3 * i) % 0.9 < 0.16) | ((y * 0.8 + z + 0.3 * i) % 0.9 > 0.80)
            col, q = np.where(f, np.where(g, SHINE, GLASS), col), np.where(f, 30 + i, q)
        f = ((x + 1.6 * 0 + 0.0) < 9) & front & (z > 1.16) & (z < 2.10) & (abs(x) < B - 0.05)
        col, q = np.where(f, GLASS, col), np.where(f, 40, q)
        for w in WHEELS:
            f = side & (np.hypot(y - w, z - 0.42) < 0.54)
            col, q = np.where(f, DIM, col), np.where(f, 41, q)
        col, q = np.where(hole, DIM, col), np.where(hole, 42, q)
        return np.where(cls == CREAM, col, cls), np.where(cls == CREAM, q, pid)

    m.skin = paint
    m.join(rbox(0.30, 0.16, 0.20, 0.06, LAMP, 11, wob=0), T(-B + 0.30, -L + 0.03, 0.74)).join(rbox(0.30, 0.16, 0.20, 0.06, LAMP, 12, wob=0), T(B - 0.30, -L + 0.03, 0.74))
    m.join(rbox(0.07, 0.16, 0.22, 0.03, TAIL, 13, wob=0), T(-B + 0.07, L - 0.12, 0.80))
    m.join(rbox(2 * B + 0.04, 0.16, 0.20, 0.05, RUB, 14, wob=0), T(0, -L, 0.45))
    m.join(tube([(-B + 0.1, -L + 0.12, 2.16), (-B - 0.16, -L - 0.14, 2.10), (-B - 0.18, -L - 0.16, 1.92)], 0.014, RUB, 15, 8)).join(rbox(0.06, 0.13, 0.30, 0.03, RUB, 16, wob=0), T(-B - 0.18, -L - 0.16, 1.80))
    d = M().join(plate([(DOOR[0], SILL - 0.06), (DOOR[1], SILL - 0.06), (DOOR[1], 2.18), (DOOR[0], 2.18)], 0.05, CREAM, 50), T(rz=90, x=-B - 0.03))

    def leaf(P, cls, pid):
        y, z = P[:, 1], P[:, 2]
        a, b = y.min(), y.max()
        f = (y > a + 0.11) & (y < b - 0.11) & (z > 1.14) & (z < 2.04)
        col = np.where(z < 0.98, TEAL, np.where(z < 1.06, BAND, CREAM))
        return np.where(f, np.where((y * 0.8 + z) % 0.9 < 0.16, SHINE, GLASS), col), np.where(f, 51, pid)

    d.skin = leaf
    wheel = M().join(lathe([(0.001, -0.10), (0.20, -0.10), (0.25, -0.115), (0.40, -0.11), (0.42, -0.07), (0.42, 0.10), (0.001, 0.10)], 40, TYRE, smooth=False))
    wheel.skin = lambda P, cls, pid: (lambda r, a: (np.where((r < 0.24) & ~((abs(r - 0.15) < 0.03) & (np.cos(a * 6) > 0.5)), HUB, TYRE), np.where(r < 0.24, 3, pid)))(np.hypot(P[:, 0], P[:, 1]), np.arctan2(P[:, 1], P[:, 0]))
    J = {"root": (None, (0, 0, 0)), "body": ("root", (0, 0, 0)), "door": ("body", (0, 0, 0)), **{f"w{i}": ("root", (-B + 0.06, w, 0.42)) for i, w in enumerate(WHEELS)}}

    def solve(q, pup):
        u = float(q.get("door", 0.0))
        out = min(1.0, u * 5)
        r = -math.degrees(q.get("roll", 0.0) / 0.42)
        return {"root": T(*q.get("at", (0, 0, 0)), *q.get("turn", (0, 0, 0))), "body": T(0, 0, q.get("sink", 0.0), rx=q.get("nod", 0.0)), "door": T(-0.05 * out, 0.86 * max(0, (u - 0.1) / 0.9), 0), **{f"w{i}": T(rx=-r) @ T(ry=90) for i in (0, 1)}}

    p = Puppet("bus", J, [("body", "body", m), ("door", "door", d), ("w0", "w0", wheel), ("w1", "w1", wheel)], {}, solve)
    p.rest = dict(at=(0, 0, 0), turn=(0, 0, 0))
    p.poses = [dict(door=1.0), dict(door=0.5)]
    return p
