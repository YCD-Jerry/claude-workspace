"""Who is in the film.  ./py film.py sheet kettle gold

kettle: copper, a long thin swan neck to the left (-X), a wooden grip to the right. The hero.
server: the glass jug with its handle. Drawn opaque; cuts.py turns its flat parts into glass and keeps lines and highlights.
brew:   the coffee in it, as high as q["level"]
dripper: a cream cone with its paper and the coffee bed in it; q["wet"] 0..1, q["pour"] where the water lands
1 unit = 10 cm. Z up, seen from -Y."""

import numpy as np, math
from geo import *
from rig import Puppet, rot

LINE = (98, 42, 34)
COPPER = mat("copper", (200, 118, 84), "metal", ink=LINE, shade=(1.12, .96, .92), smooth=True)
BAND = mat("copper band", (226, 156, 108), on=COPPER, ink=LINE, shade=(1.1, .97, .93), smooth=True)
DEEP = mat("copper deep", (150, 80, 62), on=COPPER, ink=LINE, shade=(1.1, .96, .94), smooth=True)
MOUTH = mat("spout mouth", (70, 34, 30), "inside", ink=(54, 24, 24))
WOOD = mat("wood", (158, 98, 58), ink=(72, 38, 28), shade=(1.08, .98, .92), smooth=True)
GRAIN = mat("wood grain", (126, 72, 44), on=WOOD, ink=(72, 38, 28), shade=(1.08, .98, .92), smooth=True)
GLASS = mat("glass", (206, 226, 230), "metal", ink=(74, 98, 112), smooth=True)
GLINT = mat("glint", (255, 244, 214), on=GLASS, ink=(255, 244, 214), smooth=True)
JUGTURN = 156  # handles point to the back left
CREAM = mat("cream", (246, 234, 212), ink=(128, 100, 86), shade=(1.12, 1.03, .94), smooth=True)
PAPER = mat("paper", (252, 246, 232), ink=(150, 124, 104), shade=(1.04, 1, .96), smooth=True)
PAPER2 = mat("paper inside", (222, 204, 178), on=PAPER, ink=(150, 124, 104), smooth=True)
COFFEE = mat("coffee", (92, 46, 28), ink=(48, 22, 18), shade=(1.1, .95, .9), smooth=True)
AMBER = mat("coffee amber", (164, 84, 36), on=COFFEE, ink=(48, 22, 18), shade=(1.1, .95, .9), smooth=True)
SURF = mat("coffee top", (112, 60, 38), ink=(64, 30, 22), smooth=True)
BED = mat("grounds", (86, 54, 38), ink=(52, 28, 22), smooth=True)
WET = mat("grounds wet", (62, 34, 26), on=BED, ink=(52, 28, 22), smooth=True)
FOAM = mat("crema", (206, 154, 100), on=BED, ink=(112, 66, 42), smooth=True)
FOAM2 = mat("crema light", (232, 192, 140), on=BED, ink=(112, 66, 42), smooth=True)

NECK = spline([(-.58, .30), (-.88, .30), (-1.13, .52), (-1.22, .88), (-1.25, 1.22), (-1.40, 1.52), (-1.68, 1.62), (-1.92, 1.52)], 7)
NECK[:, 0] = spline([(3 - .58, 0), (3 - .88, 0), (3 - 1.13, 0), (3 - 1.22, 0), (3 - 1.25, 0), (3 - 1.40, 0), (3 - 1.68, 0), (3 - 1.92, 0)], 7)[:, 0] - 3  # spline() clips at 0
TIP = np.array([NECK[-1, 0], 0, NECK[-1, 1]])


def kettle():
    body = lathe([(.001, 0), (.70, 0), (.70, 0), (.76, .05), (.74, .20), (.66, .62), (.57, 1.02), (.54, 1.12), (.54, 1.12)], 96, COPPER, per=6, wob=0)
    body.skin = lambda P, c, p: (np.select([P[:, 2] < .075, abs(P[:, 2] - 1.065) < .035], [DEEP, BAND], c), np.select([P[:, 2] < .075, abs(P[:, 2] - 1.065) < .035], [1, 2], p))
    lid = lathe([(.56, 1.12), (.56, 1.12), (.55, 1.16), (.40, 1.235), (.14, 1.29), (.001, 1.30)], 80, COPPER, 5, per=5, wob=0)
    knob = lathe([(.055, 1.28), (.05, 1.35), (.05, 1.35), (.13, 1.38), (.155, 1.45), (.11, 1.52), (.001, 1.54)], 40, WOOD, 7, per=5, wob=0)
    u = np.linspace(0, 1, len(NECK))
    path = np.c_[NECK[:, 0], 0 * u, NECK[:, 1]]
    neck = tube(path, np.interp(u, (0, .10, .5, .93, 1), (.155, .115, .072, .056, .068)), COPPER, 9, 20, cap=False)
    d = unit(path[-1] - path[-2])
    neck.join(tube([path[-1] - d * .02, path[-1] - d * .012], [.056, .056], MOUTH, 10, 20))
    neck.join(torus(.15, .022, BAND, 11, 40, 10), T(-.655, 0, .30, ry=90))
    arm = tube(spline3([(.50, 1.09), (.74, 1.20), (.98, 1.22)]), .05, BAND, 12, 14)
    arm.join(tube(spline3([(1.13, .40), (.92, .30), (.69, .30)]), .045, BAND, 13, 14))
    g = spline3([(.92, 1.225), (1.12, 1.20), (1.25, 1.03), (1.25, .74), (1.13, .38)])
    v = np.linspace(0, 1, len(g))
    grip = tube(g, np.interp(v, (0, .05, .3, .6, .95, 1), (.065, .09, .10, .115, .088, .065)), WOOD, 14, 20)
    grip.skin = lambda P, c, p: (np.where(np.sin(P[:, 1] * 52 + 2.2 * np.sin(P[:, 2] * 4.1) + 3 * P[:, 0]) > .80, GRAIN, c), p)
    p = Puppet("kettle", {"root": (None, (0, 0, 0))}, [("body", "root", body), ("lid", "root", lid), ("knob", "root", knob), ("neck", "root", neck), ("arm", "root", arm), ("grip", "root", grip)], {}, lambda q, pup: {"root": T(*q["at"], *q.get("turn", (0, 0, 0)))})
    p.rest = dict(at=(0, 0, 0), turn=(0, 0, 0))
    p.poses = [dict(turn=(0, -28, 0))]
    return p


def spline3(P, per=7):
    """smooth way through (x, z) points, in the plane y = 0"""
    q = spline(np.array(P) + [5, 0], per)
    return np.c_[q[:, 0] - 5, 0 * q[:, 0], q[:, 1]]


def tip(q):
    """where the water leaves the spout, and which way, for a pose of the kettle"""
    W = T(*q["at"], *q["turn"])
    return (W @ np.append(TIP, 1))[:3], W[:3, :3] @ unit(np.array([NECK[-1, 0] - NECK[-4, 0], 0, NECK[-1, 1] - NECK[-4, 1]]))


def pouring(where, tilt, yaw=0.0):
    """the pose that has its spout at a place"""
    q = dict(at=(0, 0, 0), turn=(0, -tilt, yaw))
    return dict(q, at=tuple(np.asarray(where) - tip(q)[0]))


JUG = [(.001, .02), (.56, .02), (.56, .02), (.66, .08), (.685, .22), (.63, .52), (.50, .84), (.40, 1.02), (.385, 1.10), (.43, 1.17)]
WALL = spline(JUG, 6)


def radius(z):
    w = WALL[WALL[:, 1] > .05]
    return float(np.interp(z, w[:, 1], w[:, 0]))


def server():
    m = lathe(JUG, 96, GLASS, 1, per=6, wob=0, k=.3)
    m.join(torus(.43, .018, GLASS, 2, 72, 10), T(0, 0, 1.17))
    m.join(tube(spline3([(.44, 1.00), (.66, 1.06), (.90, .98), (.99, .74), (.90, .48), (.66, .36)]), .05, GLASS, 3, 14))

    def skin(P, c, p):  # the window in the glass: a long hard gleam and a short one beside it
        b = np.arctan2(P[:, 0], -P[:, 1]) + math.radians(JUGTURN)
        b, z = np.degrees(np.arctan2(np.sin(b), np.cos(b))), P[:, 2]
        g = (abs(b + 47 - 4 * np.sin(z * 4)) < 6.5) & (z > .17) & (z < .92) | (abs(b + 31) < 2.4) & (z > .20) & (z < .55) | (abs(b - 52) < 3) & (z > .45) & (z < .88)
        return np.where((p == 1) & g, GLINT, c), p

    m.skin = skin
    return Puppet("server", {"root": (None, (0, 0, 0))}, [("jug", "root", m)], {}, lambda q, pup: {"root": T(*q["at"], *q.get("turn", (0, 0, 0)))})


def brew():
    def liquid(W, q):
        if q["level"] <= 0:  # an empty jug: a speck hidden in the cone
            return M().join(M().add(np.eye(3) * 1e-4 + [0, 0, 1.15], np.array([[0, 1, 2]]), CREAM), W["root"])
        h, k = max(q["level"], .06), q.get("spread", 1.0)
        zs = np.linspace(.05, h, 14)
        m = lathe([(.001, .045)] + [((radius(z) - .035) * k, z) for z in zs], 72, COFFEE, 1, smooth=False, wob=0, k=.3)
        m.join(disc((radius(h) - .037) * k, SURF, 2, 72, h))
        M_ = M().join(m, W["root"])
        o = W["root"][:3, 3]

        def skin(P, c, p):
            x, z = P[:, 0] - o[0], P[:, 2] - o[2]
            e = .10 + .05 * np.sin(z * 9 + 1) + .02 * np.sin(z * 23)
            edge = (x > radius(.2) * .62 - e) & (x < radius(.2) * .90) & (z > .10) & (z < h - .05)  # the light leaves on the far side of the jug
            return np.where((c == COFFEE) & edge, AMBER, c), p

        M_.skin = skin
        return M_

    return Puppet("brew", {"root": (None, (0, 0, 0))}, [("nozzle", "root", tube([(0, 0, 1.19), (0, 0, 1.09), (0, 0, 1.04)], [.15, .14, .11], CREAM, 5, 24))], {"liquid": liquid}, lambda q, pup: {"root": T(*q["at"])})


BEDZ = .62  # the coffee lies this high above the foot of the cone


def dripper():
    c = lathe([(.14, .0), (.52, .0), (.52, .0), (.54, .03), (.52, .06), (.20, .07), (.18, .10), (.30, .30), (.52, .62), (.64, .80), (.67, .82), (.655, .84)], 96, CREAM, lambda r, z, a: np.where(z < .07, 1, 2), per=4, wob=0)
    ear = tube(spline3([(.50, .62), (.74, .70), (.88, .56), (.78, .36), (.28, .31)]), .042, CREAM, 4, 14)
    c.join(ear, T(rz=JUGTURN))
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    zs = np.array([.34, .5, .66, .82, .92])
    R = np.interp(zs, (.10, .84, .92), (.16, .615, .665))
    Z = zs[:, None] + (zs[:, None] > .9) * (.028 * np.sin(a * 2 + 1) + .012 * np.sin(5 * a))[None]
    rim = np.stack([R[:, None] * np.sin(a), -R[:, None] * np.cos(a), Z], -1)
    paper = sheet(rim, PAPER, 6, PAPER2, wrap=True, th=.012, per=1)

    def bed(W, q):
        w, (px, py) = q.get("wet", 0), q.get("pour", (0, 0))
        r0 = np.interp(BEDZ + .1 * w, (.10, .84), (.16, .615)) - .01
        r = np.linspace(0, r0, 24)
        A, B = np.meshgrid(np.linspace(0, 2 * np.pi, 64, endpoint=False), r)
        z = BEDZ + .10 * w - .05 * np.cos(B / r0 * np.pi) * (1 - w) + .05 * w * np.cos(B / r0 * np.pi / 2)
        z = z - .05 * w * np.exp(-((B * np.sin(A) - px) ** 2 + (-B * np.cos(A) - py) ** 2) / .012)
        V = np.stack([B * np.sin(A), -B * np.cos(A), z], -1).reshape(-1, 3)
        m = M().add(V, np.array(grid_faces(24, 64)), BED, 8, np.tile([0, 0, 1.], (len(V), 1)))
        o, grow = W["root"][:3, 3], q.get("foam", 0.)

        def skin(P, c, p):
            x, y = P[:, 0] - o[0], P[:, 1] - o[1]
            n = fbm(np.ascontiguousarray(np.stack([x * 1., y, 0 * x + .25 * w], 1)), 9.0, 3, 5) - .5
            d = np.hypot(x - .5 * px, y - .5 * py) + .22 * n
            f = (d < .44 * grow) & (fbm(np.ascontiguousarray(np.stack([x, y, 0 * x + w], 1)), 24.0, 2, 9) > .30)
            l = (d < .25 * grow) & (np.hypot(x - px, y - py) > .07 + .05 * n)
            return np.select([c != BED, l, f, d < .62 * min(1, 3 * w)], [c, FOAM2, FOAM, WET], c), p

        mm = M().join(m, W["root"])
        mm.skin = skin
        return mm

    p = Puppet("dripper", {"root": (None, (0, 0, 0))}, [("cone", "root", c), ("paper", "root", paper)], {"bed": bed}, lambda q, pup: {"root": T(*q["at"])})
    p.rest = dict(at=(0, 0, 0), wet=1, foam=1, pour=(0, 0))
    return p
