"""A girl, her father, a postman; the letter with its red ribbon; and everything green that carries it: box, bicycle, sack, ferry, train, van."""

from birds import *
from geo import *
from people import *
from rig import Puppet, prop, rot

c = lambda n, rgb, **k: mat(n, rgb, ink=tuple(0.45 * v for v in rgb), **{"smooth": True, **k})
GREEN, DEEP, CREAM, YEL = (38, 132, 84), (24, 98, 66), (250, 240, 214), (252, 200, 62)
POST, POST2, TRIM, GOLD = c("post green", GREEN), c("post deep", DEEP), c("post cream", CREAM), c("post yellow", YEL)
RUB, STEEL, DIM = c("rubber", (52, 56, 70)), c("steel", (196, 204, 206)), c("dim", (40, 60, 62), kind="inside")
RED = c("ribbon", (226, 44, 48))
WOOD, WOOD2 = c("wood", (196, 132, 80)), c("wood dark", (150, 92, 58))
GLASS, LIT = c("pane", (150, 206, 216)), c("pane lit", (255, 218, 120), kind="glow")
TALL = 1.20  # how tall she is now: the length of the ribbon
OLD = (0.86, 0.95, 1.035)  # how tall she was


def girl(name="girl"):
    return person(name, **dict(GIRL, size=TALL, heads=4.8, top=("dress", (255, 190, 36)), hair=("braids", (92, 54, 46)), shoes=(232, 92, 66), blush=0.7))


def ghost():
    """she as he sees her: her own colours, a little lighter"""
    return person("ghost", **dict(GIRL, size=TALL, heads=4.8, top=("dress", (255, 204, 74)), hair=("braids", (126, 84, 72)), shoes=(240, 124, 98), ink=(150, 100, 84), blush=0.7))


def dad():
    p = person("dad", **dict(MAN, size=1.74, glasses=(70, 62, 72), top=("sweater", (250, 244, 228)), legs=("trousers", (52, 70, 112)), shoes=(92, 58, 46), hair=("short", (50, 42, 50))))
    BAG, STRAP = c("dad bag", (184, 116, 66)), c("dad strap", (150, 90, 52))
    b = M().join(rbox(0.060, 0.200, 0.150, 0.02, BAG, 0), T(-0.150, 0.01, -0.285)).join(rbox(0.066, 0.206, 0.066, 0.02, STRAP, 2), T(-0.150, 0.01, -0.235))
    b.join(tube(spline([(-0.138, -0.07, -0.24), (-0.075, -0.092, -0.09), (0.015, -0.085, 0.035), (0.056, -0.030, 0.104), (0.060, 0.030, 0.118), (0.045, 0.082, 0.07), (-0.05, 0.100, -0.06), (-0.138, 0.085, -0.24)], 6), 0.007, STRAP, 3, 8))
    p.live["bag"] = lambda W, pose: M().join(b, W["chest"]) if pose.get("bag", 0) else M().join(sphere(0.001, BAG), W["chest"])
    return p


def postman():
    return person("postman", **dict(MAN, size=1.70, heads=6.3, build=1.1, top=("sweater", GREEN), legs=("trousers", DEEP), shoes=(60, 50, 54), hair=("short", (96, 84, 84)), beard=2))


def cap():
    return hat("cap", "cap", col=DEEP, band=YEL, r=postman())


# the letter ------------------------------------------------------------------------------------------
LW, LH = 0.27, 0.18  # rather large, so that it can be seen from far


def envelope_():
    PAPER, LINE, STAMP, SEA = c("paper", (255, 250, 236)), c("paper edge", (66, 120, 190)), c("stamp", (36, 160, 170)), c("writing", (120, 130, 150))
    m = M().join(plate([(-LW / 2, -LH / 2), (LW / 2, -LH / 2), (LW / 2, LH / 2), (-LW / 2, LH / 2)], 0.012, PAPER, 0, bev=0.0))

    def skin(P, cls, pid):
        x, z = P[:, 0], P[:, 2]
        edge = (z < LH / 2 + 0.004) & (cls == PAPER) & ((abs(x) > LW / 2 - 0.013) | (abs(z) > LH / 2 - 0.013))
        stripe = np.floor((x + z) / 0.022) % 3
        stamp = (abs(x - 0.088) < 0.024) & (abs(z - 0.042) < 0.028)
        words = (x > -0.085) & (((abs(z + 0.005) < 0.005) & (x < 0.05)) | ((abs(z + 0.035) < 0.005) & (x < 0.075)))
        return np.select([edge & (stripe == 0), edge & (stripe == 1), stamp, words], [LINE, RED, STAMP, SEA], cls), np.select([stamp, words], [4, 5], pid)

    m.skin = skin
    return m


def band(P, w=0.034, side=(0, 1, 0), th=0.004, pid=0):
    """a ribbon along the points P, flat against side"""
    P = np.asarray(P, float)
    d = unit(np.gradient(P, axis=0))
    s = np.cross(d, np.broadcast_to(np.asarray(side, float), d.shape))
    n = np.linalg.norm(s, axis=1, keepdims=True)
    s = np.where(n > 0.15, s / np.maximum(n, 1e-6), np.array([1.0, 0, 0]))
    for i in range(1, len(s)):
        if s[i] @ s[i - 1] < 0:
            s[i] = -s[i]
    G = np.stack([P + s * w * v for v in (-0.5, 0, 0.5)], 1)
    return sheet(G, RED, pid, RED, th=th)


def letter(name="letter", tail=0.23):
    """the envelope, and the end of a red ribbon that looks out of its corner and moves in every wind"""
    p = prop(name, envelope_())
    z = np.linspace(0, tail, 7)
    G = np.stack([np.stack([-0.06 + v + 0.05 * (z / tail), 0 * z + 0.004, LH / 2 - 0.012 + z], -1) for v in (-0.019, 0, 0.019)], 1)
    p.hangs = [dict(name=name + " tail", joint="root", P=G, pin=2, stiff=0.40, air=3.0, fall=0.30, loose=0.90, skin=lambda X: sheet(X, RED, 0, RED, th=0.005))]
    p.poses = [dict(turn=(-60, 0, 0)), dict(turn=(0, 20, 40))]
    return p


def sealed():
    """the closed envelope without its tail, where a ribbon of its own is pulled out of it"""
    return prop("sealed", envelope_())


def paper():
    """the envelope when it is open and empty"""
    PAPER = c("paper", (255, 250, 236))
    m = envelope_().join(plate([(-LW / 2, 0), (LW / 2, 0), (0, 0.085)], 0.006, c("flap", (238, 228, 206)), 9, bev=0.0), T(0, 0.006, LH / 2))
    return prop("paper", m)


SHELL = c("shell", (252, 172, 140))


def shell_(pid=7):
    """a cockle, its hinge at the origin, hanging down"""
    a = np.radians(np.linspace(-62, 62, 19))
    rim = [(0.075 * math.sin(t) * (1 + 0.05 * (i % 2)), -0.012 - 0.082 * math.cos(t) ** 0.55 * (1 + 0.05 * (i % 2))) for i, t in enumerate(a)]
    m = M().join(plate([(0.014, 0.0), (-0.014, 0.0)] + rim, 0.024, SHELL, pid, bev=0.5))
    RIB = c("shell rib", (206, 92, 78))  # laid on, not a skin: join() would lose that
    for w in np.radians((-44, -22, 0, 22, 44)):
        for y in (-0.0135, 0.0135):
            m.join(tube([(0.018 * math.sin(w), y, -0.022), (0.070 * math.sin(w), y, -0.010 - 0.078 * math.cos(w) ** 0.55)], [0.0016, 0.0044], RIB, pid + 1, 6))
    return m


def stub():
    """the red end that stays in the envelope while the rest falls out"""
    return ribbon("stub")


def ribbon(name="ribbon"):
    """as long as she is tall, a shell on its lower end. pose: line = its points in the world from the upper end down, shell = degrees it has swung, wide"""

    def body(W, q):
        P = np.asarray(q.get("line", [(0, 0, TALL), (0, 0, 0.6), (0, 0, 0.095)]), float)
        m = band(P, q.get("wide", 0.036), q.get("side", (0, 1, 0)))
        if q.get("knot", True):
            d = unit(P[-1] - P[-2])
            m.join(shell_(), T(*P[-1]) @ rot(*q.get("shell", (0, math.degrees(math.atan2(-d[0], -d[2] if d[2] < 0 else 1.0)), 0))))
        return m

    p = prop(name, live={"band": body})
    p.noshade = ("band",)
    return p


# at home ---------------------------------------------------------------------------------------------
def post():
    """the wooden post of the house: on its edge somebody has marked how tall she was"""
    MARK = c("mark", (74, 96, 150))
    m = M().join(rbox(0.17, 0.17, 3.4, 0.015, WOOD, 0, wob=0), T(0, 0, 1.7))

    def skin(P, cls, pid):
        x, z = P[:, 0], P[:, 2]
        f = np.zeros(len(P), bool)
        for i, h in enumerate(OLD):
            f |= (abs(z - h - 0.02 * (x - 0.02)) < 0.007) & (x > -0.02 - 0.012 * i)
        return np.where(f, MARK, cls), np.where(f, 5, pid)

    m.skin = skin
    m.join(rbox(0.24, 0.24, 0.16, 0.02, WOOD2, 2, wob=0), T(0, 0, 0.08))
    return prop("post", m)


def mark(name="mark", h=TALL):
    """the new line, drawn in red"""
    return prop(name, M().join(rbox(0.125, 0.012, 0.016, 0.004, RED, 0, wob=0), T(0.024, -0.088, h)))


def pencil():
    m = M().join(tube([(0, 0, -0.075), (0, 0, 0.055)], 0.0085, c("pencil", (232, 60, 52)), 0, 8)).join(tube([(0, 0, 0.055), (0, 0, 0.082)], [0.0085, 0.002], c("pencil tip", (250, 220, 170)), 1, 8))
    return prop("pencil", m)


def table():
    TOP, LEG = c("table", (70, 164, 170)), c("table leg", (46, 124, 134))
    m = M().join(rbox(1.15, 0.62, 0.05, 0.02, TOP, 0, wob=0), T(0, 0, 0.60)).join(rbox(1.02, 0.5, 0.08, 0.01, LEG, 1, wob=0), T(0, 0, 0.545))
    for x in (-0.48, 0.48):
        for y in (-0.22, 0.22):
            m.join(rbox(0.06, 0.06, 0.56, 0.01, LEG, 2, wob=0), T(x, y, 0.27))
    PAPER = c("paper", (255, 250, 236))
    m.join(rbox(0.24, 0.17, 0.006, 0.002, PAPER, 5, wob=0), T(0.33, -0.10, 0.63, rz=14))
    for x, k, a in ((0.20, (60, 130, 200), 30), (0.24, (252, 190, 50), -12), (-0.45, (60, 160, 100), 60)):  # crayons
        m.join(tube([(-0.05, 0, 0), (0.05, 0, 0)], 0.010, c(f"crayon{k[0]}", k), 6, 8), T(x, -0.22, 0.637, rz=a))
    return prop("table", m)


def stool():
    m = M().join(cyl(0.17, 0.05, WOOD, 0), T(0, 0, 0.35))
    for a in (45, 135, 225, 315):
        x, y = 0.13 * math.cos(math.radians(a)), 0.13 * math.sin(math.radians(a))
        m.join(tube([(x, y, 0.34), (x * 1.25, y * 1.25, 0)], 0.018, WOOD2, 1, 8))
    return prop("stool", m)


def book():
    """the flat thing one lays on a head to be exact. Its lower side is z = 0"""
    B, P_ = c("book", (36, 128, 168)), c("leaves", (255, 246, 222))
    return prop("book", M().join(rbox(0.34, 0.22, 0.012, 0.004, B, 0, wob=0), T(0, 0, 0.006)).join(rbox(0.325, 0.205, 0.030, 0.002, P_, 1, wob=0), T(0, 0, 0.026)).join(rbox(0.34, 0.22, 0.012, 0.004, B, 2, wob=0), T(0, 0, 0.046)))


def crate():
    """a parcel, tied up"""
    K, S = c("parcel", (222, 166, 104)), c("string", (250, 240, 214))
    m = M().join(rbox(0.62, 0.42, 0.58, 0.02, K, 0, wob=0), T(0, 0, 0.29)).join(rbox(0.63, 0.43, 0.022, 0.006, S, 1, wob=0), T(0, 0, 0.33)).join(rbox(0.022, 0.43, 0.59, 0.006, S, 2, wob=0), T(-0.05, 0, 0.29))
    m.join(rbox(0.16, 0.01, 0.10, 0.004, TRIM, 3, wob=0), T(0.14, -0.212, 0.46)).join(rbox(0.045, 0.012, 0.05, 0.004, c("stamp", (36, 160, 170)), 4, wob=0), T(0.18, -0.215, 0.47))
    return prop("crate", m)


def scissors():
    S, H_ = c("blade", (190, 202, 210)), c("handles", (40, 90, 160))
    m = M()
    for x in (1, -1):
        m.join(rbox(0.018, 0.12, 0.006, 0.002, S, 0, wob=0), T(0.012 * x, 0.06, 0, rz=9 * x)).join(torus(0.026, 0.008, H_, 1, 24, 8), T(0.03 * x, -0.035, 0))
    return prop("scissors", m)


# the post --------------------------------------------------------------------------------------------
SLOT = 1.28


def postbox():
    """a green pillar; its slot and its little door look to -Y. pose door: 0..1"""
    m = M().join(lathe([(0.001, 0), (0.27, 0), (0.27, 0.16), (0.235, 0.18), (0.235, 1.44), (0.001, 1.44)], 48, POST, smooth=False))
    m.join(lathe([(0.29, 1.44), (0.29, 1.50), (0.25, 1.57), (0.15, 1.635), (0.001, 1.66)], 48, POST2, 1))
    m.skin = lambda P, cls, pid: (np.where((P[:, 2] < 0.17) & (cls == POST), POST2, np.where((P[:, 2] > 1.06) & (P[:, 2] < 1.10), GOLD, cls)), pid + 3 * ((P[:, 2] > 1.06) & (P[:, 2] < 1.10)))
    m.join(rbox(0.32, 0.16, 0.11, 0.02, TRIM, 4, wob=0), T(0, -0.20, SLOT)).join(rbox(0.26, 0.03, 0.036, 0.01, DIM, 5, wob=0), T(0, -0.272, SLOT))
    hole = M().join(rbox(0.28, 0.03, 0.46, 0.01, DIM, 6, wob=0), T(0, -0.228, 0.72))
    d = M().join(rbox(0.30, 0.03, 0.50, 0.015, POST2, 0, wob=0), T(0.15, 0, 0)).join(sphere(0.016, GOLD, 1), T(0.265, -0.022, 0)).join(rbox(0.16, 0.012, 0.09, 0.004, TRIM, 2, wob=0), T(0.14, -0.018, 0.12))
    p = Puppet("postbox", {"root": (None, (0, 0, 0)), "door": ("root", (-0.15, -0.248, 0.72))}, [("body", "root", m), ("hole", "root", hole), ("door", "door", d)], {},
                  lambda q, pup: {"root": T(*q.get("at", (0, 0, 0)), *q.get("turn", (0, 0, 0))), "door": rot(0, 0, -115 * q.get("door", 0.0))})  # fmt: skip
    p.rest = dict(at=(0, 0, 0), turn=(0, 0, 0))
    return p


WR, BB, SEAT, BAR = 0.335, (0, 0.02, 0.29), (0, 0.23, 0.90), (0, -0.40, 1.04)  # wheel, pedals' axle, saddle, handlebar


def bike():
    """faces -Y. pose: roll = metres it has gone, crank = turns of the pedals in degrees"""
    F, AX = 0.60, 0.52
    m = M()
    k = lambda P, r=0.021, K=POST, pid=0: m.join(tube(P, r, K, pid, 10))
    k([BB, (0, 0.20, 0.80)]), k([(0, 0.17, 0.70), (0, -0.36, 0.80)]), k([BB, (0, -0.37, 0.70)]), k([(0, -0.34, 0.92), (0, -0.40, 0.62), (0, -F, WR)])
    for x in (0.045, -0.045):
        k([BB, (x, AX, WR)], 0.013), k([(0, 0.19, 0.74), (x, AX, WR)], 0.013)
    k([(0, -0.34, 0.90), (0, -0.36, 1.02)], 0.018, STEEL, 1), k([(-0.27, -0.27, 1.06), (-0.16, -0.40, 1.05), (0.16, -0.40, 1.05), (0.27, -0.27, 1.06)], 0.014, STEEL, 1)
    for x in (1, -1):
        k([(0.27 * x, -0.28, 1.06), (0.27 * x, -0.17, 1.05)], 0.02, RUB, 2)
    k([(0, 0.20, 0.78), (0, 0.22, 0.87)], 0.016, STEEL, 1)
    m.join(rbox(0.16, 0.27, 0.07, 0.03, WOOD2, 3, wob=0), T(0, 0.24, 0.885))
    k([(0, 0.24, 0.72), (0, 0.80, 0.73)], 0.014, STEEL, 1)
    m.join(rbox(0.16, 0.44, 0.03, 0.01, STEEL, 4, wob=0), T(0, 0.58, 0.735))
    for x in (1, -1):  # two saddlebags
        m.join(rbox(0.12, 0.44, 0.38, 0.03, POST2, 5 + x, wob=0), T(0.15 * x, 0.58, 0.55)).join(rbox(0.135, 0.455, 0.12, 0.03, POST, 8 + x, wob=0), T(0.15 * x, 0.58, 0.70)).join(rbox(0.145, 0.07, 0.07, 0.01, GOLD, 11 + x, wob=0), T(0.15 * x, 0.58, 0.64))
    m.join(rbox(0.10, 0.07, 0.10, 0.03, GOLD, 15, wob=0), T(0, -0.47, 0.90))
    for y, s in ((AX, 1), (-F, 1)):  # mudguards
        a = np.radians(np.linspace(20, 165, 16))
        k([(0, y + (WR + 0.035) * math.cos(t), WR + (WR + 0.035) * math.sin(t)) for t in a], 0.016, POST2, 16)
    w = M().join(torus(WR - 0.022, 0.022, RUB, 0, 44, 8)).join(torus(WR - 0.05, 0.010, STEEL, 1, 44, 6)).join(cyl(0.03, 0.08, STEEL, 2))
    for i in range(8):
        a = math.pi * i / 4
        w.join(tube([(0, 0, 0), ((WR - 0.05) * math.cos(a), (WR - 0.05) * math.sin(a), 0)], 0.0035, STEEL, 3, 5))
    cr = M().join(torus(0.075, 0.012, GOLD, 0, 24, 6), T(-0.06, 0, 0, ry=90))
    for s in (1, -1):
        cr.join(tube([(0.07 * s, 0, 0), (0.07 * s, 0, -0.165 * s)], 0.011, STEEL, 1, 8)).join(rbox(0.09, 0.05, 0.02, 0.006, RUB, 2, wob=0), T(0.12 * s, 0, -0.165 * s))
    J = {"root": (None, (0, 0, 0)), "front": ("root", (0, -F, WR)), "back": ("root", (0, AX, WR)), "crank": ("root", BB)}
    p = Puppet("bike", J, [("frame", "root", m), ("front", "front", w), ("back", "back", w), ("crank", "crank", cr)], {},
               lambda q, pup: {"root": T(*q.get("at", (0, 0, 0)), *q.get("turn", (0, 0, 0))), **{n: rot(math.degrees(q.get("roll", 0) / WR)) @ T(ry=90) for n in ("front", "back")}, "crank": rot(q.get("crank", 0))})
    p.rest = dict(at=(0, 0, 0), turn=(0, 0, 0))
    return p


def sack(name="sack"):
    """a post sack, open at the top, letters looking out of it"""
    S, IN = c("sack", (46, 142, 92)), c("sack in", (30, 84, 62), kind="inside")
    m = M().join(lathe([(0.001, 0.0), (0.24, 0.0), (0.30, 0.10), (0.31, 0.28), (0.26, 0.46), (0.23, 0.52), (0.26, 0.60), (0.245, 0.60), (0.20, 0.50)], 48, S, 0))
    m.join(disc(0.235, IN, 9), T(0, 0, 0.545))
    m.skin = lambda P, cls, pid: (np.where((P[:, 2] > 0.20) & (P[:, 2] < 0.27) & (cls == S), GOLD, cls), pid + 3 * ((P[:, 2] > 0.20) & (P[:, 2] < 0.27)))
    m.join(torus(0.232, 0.014, TRIM, 4, 40, 8), T(0, 0, 0.515))
    for i, (x, y, r, k) in enumerate(((-0.14, 0.05, 16, (255, 236, 196)), (0.13, 0.08, -12, (196, 226, 236)), (-0.02, 0.13, 4, (255, 250, 236)), (-0.06, -0.10, -20, (250, 214, 160)))):
        m.join(rbox(0.22, 0.010, 0.17, 0.003, c(f"mail{i}", k), 10 + i, wob=0), T(x, y, 0.60, ry=r))
    return prop(name, m)


def gull(name="gull"):
    return bird(name, **dict(BLACKBIRD, size=0.52, back=(178, 194, 206), bright=(206, 218, 226), flank=(252, 250, 244), belly=(252, 250, 244), flight=(84, 92, 108), cap=(252, 250, 244), beak=(250, 166, 40), eye=(40, 34, 40), bill=1.5))


# ships and wheels ------------------------------------------------------------------------------------
def box(x, z, w, h, d, K, pid, r=0.05, y=0.0):
    """a block whose lower left corner, seen from -Y, is x, z"""
    return M().join(rbox(w, d, h, r, K, pid, wob=0), T(x + w / 2, y, z + h / 2))


def ferry():
    """its bow to +X, its water line at z = 0. about 24 long"""
    HULL, BAND_, WHITE, CORAL, DARK, LIFE = c("hull", (28, 92, 124)), c("hull band", (250, 240, 214)), c("ship white", (255, 250, 238)), c("funnel", (238, 104, 78)), c("ship pane", (54, 96, 120)), c("lifebelt", (244, 120, 70))
    m = M().join(plate([(-11.5, -1.2), (10.0, -1.2), (11.6, 0.6), (13.2, 3.2), (9.0, 2.5), (-11.8, 2.5), (-12.2, 1.0)], 5.0, HULL, 0, bev=0.02))
    m.skin = lambda P, cls, pid: (np.where((cls == HULL) & (P[:, 2] > 1.55) & (P[:, 2] < 2.0), BAND_, cls), pid + 20 * ((P[:, 2] > 1.55) & (P[:, 2] < 2.0) & (cls == HULL)))
    m.join(box(-9.6, 2.4, 15.6, 2.0, 4.2, WHITE, 1, 0.12)).join(box(-7.4, 4.4, 11.0, 1.8, 3.6, WHITE, 2, 0.12)).join(box(0.6, 6.2, 3.4, 1.5, 3.0, WHITE, 3, 0.12))
    m.join(box(-10.2, 4.35, 16.8, 0.16, 4.8, CORAL, 4, 0.03)).join(box(-8.0, 6.12, 12.2, 0.16, 4.2, CORAL, 5, 0.03)).join(box(0.3, 7.66, 4.1, 0.16, 3.4, CORAL, 6, 0.03))
    for i in range(9):
        m.join(box(-9.0 + 1.62 * i, 3.0, 1.0, 0.8, 0.1, DARK, 7 + i % 2, 0.1, y=-2.1))
    for i in range(6):
        m.join(box(-6.7 + 1.72 * i, 4.95, 1.05, 0.75, 0.1, DARK, 7 + i % 2, 0.1, y=-1.8))
    m.join(box(1.3, 6.65, 2.5, 0.65, 0.1, DARK, 9, 0.08, y=-1.5))
    f = M().join(cyl(0.75, 2.5, CORAL, 10), T(-3.6, 0, 7.4, ry=-6))
    f.skin = lambda P, cls, pid: (np.where((P[:, 2] > 7.5) & (P[:, 2] < 7.95), BAND_, np.where(P[:, 2] > 8.25, HULL, cls)), pid + (P[:, 2] > 7.5) + (P[:, 2] > 7.95) + (P[:, 2] > 8.25))
    m.join(f) if False else None
    for x in (-9.2, 6.9):
        m.join(tube([(x, 0, 4.4 if x < 0 else 2.5), (x, 0, 9.6 if x < 0 else 8.2)], 0.07, BAND_, 12, 8))
    for i in range(13):  # rail on the upper deck aft and along the bow
        m.join(tube([(-10.0 + 0.2 * i, -2.3, 4.4), (-10.0 + 0.2 * i, -2.3, 5.1)], 0.03, WHITE, 13, 6)) if i % 2 == 0 else None
    m.join(tube([(-10.1, -2.3, 5.1), (-7.5, -2.3, 5.1)], 0.045, WHITE, 13, 6)).join(tube([(6.1, -2.2, 3.35), (9.2, -2.0, 3.45), (12.6, -0.6, 4.0)], 0.045, WHITE, 13, 6))
    for i, x in enumerate(np.linspace(6.2, 12.2, 7)):
        m.join(tube([(x, -2.1 + 0.2 * i, 2.5 + 0.08 * i), (x, -2.1 + 0.2 * i, 3.36 + 0.09 * i)], 0.03, WHITE, 13, 6))
    for x in (-4.9, 2.4):
        m.join(torus(0.32, 0.10, LIFE, 14, 32, 8), T(x, -2.25, 2.72 + 0.0, rx=90))
    p = prop("ferry", ("hull", m), ("funnel", f))
    p.top = (-3.75, 0, 8.7)
    return p


def rail():
    """deck and rail of the ferry, near: its boards at z = 0"""
    DECK, WHITE, LIFE = c("deck", (226, 178, 120)), c("ship white", (255, 250, 238)), c("lifebelt", (244, 110, 66))
    m = M().join(rbox(7.0, 2.2, 0.10, 0.02, DECK, 0, wob=0), T(0, 0.2, -0.05))
    m.skin = lambda P, cls, pid: (cls, np.where(cls == DECK, 20 + np.floor(P[:, 1] / 0.24), pid))
    for z, r in ((1.02, 0.035), (0.70, 0.018), (0.40, 0.018)):
        m.join(tube([(-3.5, 1.15, z), (3.5, 1.15, z)], r, WHITE, 1, 8))
    for x in np.arange(-3.15, 3.3, 0.9):
        m.join(tube([(x, 1.15, 0), (x, 1.15, 1.02)], 0.026, WHITE, 2, 8))
    t = M().join(torus(0.25, 0.075, WHITE, 3, 40, 10), T(1.42, 1.08, 0.62, rx=90))
    four = lambda P: np.cos(4 * np.arctan2(P[:, 2] - 0.62, P[:, 0] - 1.42)) > 0.35
    t.skin = lambda P, cls, pid: (np.where(four(P), LIFE, cls), pid + four(P))
    b = M().join(rbox(7.0, 0.1, 0.16, 0.02, c("deck edge", (28, 92, 124)), 4, wob=0), T(0, 1.2, 0.05))
    return prop("rail", ("rail", m), ("belt", t), ("edge", b))


def coach(n, engine=False):
    """one carriage, its middle at the origin, 9 long, its wheels on z = 0"""
    L, K = 9.0, c("train", (34, 124, 84))
    ROOF, PANE, WHO = c("train roof", (206, 212, 200)), c("train pane", (196, 232, 236)), c("traveller", (70, 110, 120))
    m = M().join(rbox(L, 2.8, 2.55, 0.16, K, 0, wob=0), T(0, 0, 1.95))
    wins = np.linspace(-3.5, 3.5, 7) if not engine else np.array([2.9])

    def skin(P, cls, pid):
        x, y, z = P.T
        col, q = np.select([(z > 1.28) & (z < 1.46), (z < 0.86)], [GOLD, POST2], cls), pid * 1.0 + ((z > 1.28) & (z < 1.46)) * 2
        for i, w in enumerate(wins):
            f = (y < 0) & (abs(x - w) < (0.34 if not engine else 0.62)) & (z > 1.84) & (z < 2.66)
            who = (np.hypot(x - w - 0.06, z - 2.18) < 0.15) | (np.hypot((x - w - 0.06) / 0.24, (z - 1.82) / 0.22) < 1)
            col, q = np.where(f, np.where(who & ((i * 5 + n * 3) % 4 != 1), WHO, PANE), col), np.where(f, 30 + i, q)
        if engine:
            f = (y < 0) & (x < 1.6) & (x > -3.9) & (z > 1.84) & (z < 2.5) & (np.floor(z / 0.11) % 2 == 0)
            col, q = np.where(f, POST2, col), np.where(f, 50, q)
        return col, q

    m.skin = skin
    m.join(rbox(L - 0.1, 2.5, 0.34, 0.14, ROOF, 6, wob=0), T(0, 0, 3.26))
    m.join(rbox(0.5, 1.6, 0.3, 0.02, RUB, 7, wob=0), T(-L / 2 - 0.1, 0, 1.1))
    for x in (-3.3, -2.3, 2.3, 3.3):
        m.join(cyl(0.40, 0.14, RUB, 8), T(x, -1.1, 0.40, rx=90)).join(cyl(0.18, 0.16, STEEL, 9), T(x, -1.12, 0.40, rx=90))
    m.join(rbox(2.6, 2.0, 0.34, 0.04, RUB, 10, wob=0), T(0, 0, 0.52))
    if engine:
        m.join(rbox(0.16, 0.5, 0.34, 0.05, LIT, 12, wob=0), T(L / 2 + 0.02, -0.9, 1.15)).join(rbox(0.22, 2.7, 0.36, 0.04, c("bumper", (238, 104, 78)), 13, wob=0), T(L / 2 + 0.05, 0, 0.72))
    return m


def train():
    """the engine at the origin, pulling to +X"""
    J = {"root": (None, (0, 0, 0)), **{f"c{i}": ("root", (-9.45 * i, 0, 0)) for i in range(6)}}
    p = Puppet("train", J, [(f"car{i}", f"c{i}", coach(i, i == 0)) for i in range(6)], {}, lambda q, pup: {"root": T(*q.get("at", (0, 0, 0)), *q.get("turn", (0, 0, 0)))})
    p.rest = dict(at=(0, 0, 0), turn=(0, 0, 0))
    return p


def van():
    """the post van, its nose to +X. pose roll: metres"""
    m = M().join(rbox(3.6, 1.95, 2.05, 0.10, POST, 0, wob=0), T(-0.85, 0, 1.55))
    m.skin = lambda P, cls, pid: (np.where((cls == POST) & (P[:, 2] > 1.10) & (P[:, 2] < 1.32), GOLD, np.where((cls == POST) & (P[:, 2] < 0.78), POST2, cls)), pid + 3 * ((P[:, 2] > 1.10) & (P[:, 2] < 1.32)))
    cab = M().join(plate([(0.9, 0.5), (2.75, 0.5), (2.78, 1.15), (2.45, 1.32), (1.95, 2.22), (0.9, 2.26)], 1.85, POST, 1, bev=0.05))
    WHO = c("driver", (60, 90, 96))

    def skin(P, cls, pid):
        x, y, z = P.T
        f = (y < 0) & (x > 1.18) & (z > 1.36) & (z < 2.06) & (x + 0.56 * (z - 1.36) < 2.24)
        who = (np.hypot(x - 1.56, z - 1.76) < 0.16) | (np.hypot((x - 1.50) / 0.26, (z - 1.34) / 0.24) < 1)
        s = (z > 1.10) & (z < 1.28)
        return np.where(f, np.where(who, WHO, LIT), np.where(s, GOLD, np.where(z < 0.78, POST2, cls))), np.where(f, 20, pid + 3 * s)

    cab.skin = skin
    m2 = M().join(rbox(0.10, 0.34, 0.22, 0.05, LIT, 4, wob=0), T(2.78, -0.66, 0.92)).join(rbox(0.16, 1.9, 0.2, 0.05, RUB, 5, wob=0), T(2.74, 0, 0.55))
    m2.join(rbox(1.0, 0.03, 0.62, 0.02, TRIM, 6, wob=0), T(-0.85, -0.985, 1.92))  # a white field with an envelope on it
    m2.join(plate([(-0.26, -0.17), (0.26, -0.17), (0.26, 0.17), (-0.26, 0.17)], 0.03, POST, 7, bev=0), T(-0.85, -1.005, 1.92)).join(tube([(-0.24, 0, 0.15), (0, 0, -0.02), (0.24, 0, 0.15)], 0.018, TRIM, 8, 6), T(-0.85, -1.03, 1.92))
    w = M().join(lathe([(0.001, -0.11), (0.38, -0.11), (0.40, -0.06), (0.40, 0.11), (0.001, 0.11)], 36, RUB, smooth=False))
    w.skin = lambda P, cls, pid: (lambda r, a: (np.where((r < 0.22) & ~((abs(r - 0.13) < 0.035) & (np.cos(5 * a) > 0.4)), STEEL, RUB), np.where(r < 0.22, 3, pid)))(np.hypot(P[:, 0], P[:, 1]), np.arctan2(P[:, 1], P[:, 0]))
    J = {"root": (None, (0, 0, 0)), "body": ("root", (0, 0, 0)), "w0": ("root", (-1.75, -0.92, 0.40)), "w1": ("root", (1.72, -0.92, 0.40))}
    p = Puppet("van", J, [("box", "body", m), ("cab", "body", cab), ("bits", "body", m2), ("w0", "w0", w), ("w1", "w1", w)], {},
               lambda q, pup: {"root": T(*q.get("at", (0, 0, 0)), *q.get("turn", (0, 0, 0))), "body": T(0, 0, q.get("sink", 0), ry=q.get("nod", 0)), **{k: rot(0, math.degrees(q.get("roll", 0) / 0.40)) @ T(rx=90) for k in ("w0", "w1")}})
    p.rest = dict(at=(0, 0, 0), turn=(0, 0, 0))
    return p


# in town ---------------------------------------------------------------------------------------------
HIS = (0.0, 1.30)  # where the slot of his box is, from the middle of the board


def boxes():
    """twelve letter boxes on a wall. The wall is y = 0"""
    B, B2, FRAME = c("box a", (74, 128, 170)), c("box b", (58, 108, 152)), c("box frame", (36, 66, 104))
    m = M().join(rbox(1.72, 0.10, 1.06, 0.02, FRAME, 0, wob=0), T(0, -0.05, 1.28))
    for j in range(3):
        for i in range(4):
            x, z = -0.615 + 0.41 * i, 0.95 + 0.33 * j
            m.join(rbox(0.37, 0.10, 0.29, 0.02, B if (i + j) % 2 else B2, 1 + i + 4 * j, wob=0), T(x, -0.09, z)).join(rbox(0.25, 0.02, 0.035, 0.005, DIM, 14, wob=0), T(x, -0.14, z + 0.075)).join(sphere(0.014, GOLD, 15), T(x + 0.13, -0.145, z - 0.06))
    m.join(rbox(0.31, 0.03, 0.07, 0.01, B2, 30, wob=0), T(0.205, -0.245, 0.95 + 0.33 + 0.040))  # the lip under his slot
    return prop("boxes", m)


def lampshade():
    SH, CORD, BULB = c("shade", (238, 104, 78)), c("cord", (70, 60, 76)), c("bulb", (255, 240, 180), kind="glow")
    m = M().join(lathe([(0.05, 0.0), (0.30, -0.22), (0.285, -0.22), (0.04, -0.02)], 48, SH, 0)).join(tube([(0, 0, 0), (0, 0, 2.0)], 0.010, CORD, 1, 6)).join(sphere(0.07, BULB, 2), T(0, 0, -0.17))
    return prop("lamp", m)


def suitcase():
    K, K2 = c("case", (184, 116, 66)), c("case trim", (132, 78, 48))
    m = M().join(rbox(0.56, 0.20, 0.40, 0.04, K, 0, wob=0), T(0, 0, 0.21)).join(tube([(-0.09, 0, 0.41), (-0.08, 0, 0.47), (0.08, 0, 0.47), (0.09, 0, 0.41)], 0.014, K2, 1, 8))
    for x in (-0.16, 0.16):
        m.join(rbox(0.05, 0.215, 0.415, 0.02, K2, 2, wob=0), T(x, 0, 0.21))
    return prop("case", m)
