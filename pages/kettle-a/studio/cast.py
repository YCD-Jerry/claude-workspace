"""Who is in the film: a copper kettle, a dripper with its paper, a glass server with the coffee in it, a linen curtain.

1 unit = 10 cm, so that lines and noise of the engine are in proportion. Everything faces -Y; the spout of the kettle points to -X, to the left of the picture."""

import numpy as np, math
from geo import *
from cel import pen, dab
from rig import Puppet, rot

COPPER = mat("copper", (202, 116, 82), ink=(92, 40, 30), shade=(1.10, 0.98, 0.94), smooth=True)
COP_HI = mat("copper light", (240, 178, 134), on=COPPER, ink=(120, 58, 40), shade=(1.06, 1.0, 0.96), smooth=True)
COP_DK = mat("copper dark", (156, 76, 52), on=COPPER, ink=(84, 36, 30), smooth=True)
COP_RED = mat("copper warm", (190, 96, 60), on=COPPER, ink=(84, 36, 30), smooth=True)
SHINE = mat("copper shine", (255, 240, 214), on=COPPER, ink=(150, 84, 58), smooth=True, rim=False)
WALNUT = mat("walnut", (132, 82, 52), ink=(58, 32, 26), smooth=True)
GRAIN = mat("walnut grain", (104, 60, 40), on=WALNUT, ink=(58, 32, 26), smooth=True)
WAL_HI = mat("walnut light", (176, 118, 76), on=WALNUT, ink=(58, 32, 26), smooth=True)
HOLE = mat("spout inside", (70, 36, 30), "inside")
CERAM = mat("ceramic", (240, 236, 226), ink=(122, 104, 96), shade=(1.34, 1.24, 1.10), smooth=True)
CER_DK = mat("ceramic groove", (212, 206, 200), on=CERAM, ink=(122, 104, 96), shade=(1.34, 1.24, 1.10), smooth=True)
PAPER = mat("paper", (247, 232, 202), ink=(142, 108, 80), shade=(1.40, 1.26, 1.10), smooth=True)
PAP_WET = mat("paper wet", (206, 164, 116), on=PAPER, ink=(122, 82, 56), smooth=True)
GROUNDS = mat("grounds", (98, 62, 44), ink=(54, 32, 26), smooth=True)
WET = mat("wet grounds", (66, 38, 30), on=GROUNDS, ink=(40, 22, 20), smooth=True)
FOAM = mat("foam", (196, 142, 92), on=WET, ink=(96, 58, 38), smooth=True)
FOAM_HI = mat("foam light", (232, 192, 142), on=FOAM, ink=(120, 76, 48), smooth=True)
GLASS = mat("glass", (200, 222, 226), "glow", ink=(74, 96, 108), smooth=True, rim=False)  # a glow keeps exactly this colour in any light: cuts.py finds it by that and makes it clear
GLINT = mat("glass shine", (255, 252, 240), "glow", on=GLASS, ink=(160, 184, 190), smooth=True, rim=False)
COFFEE = mat("coffee", (92, 44, 28), ink=(44, 20, 18), smooth=True, rim=False)
COF_LIT = mat("coffee lit", (170, 78, 34), "glow", on=COFFEE, ink=(70, 30, 20), smooth=True, rim=False)
COF_TOP = mat("coffee top", (126, 68, 42), ink=(54, 26, 20), smooth=True, rim=False)
COF_RING = mat("coffee ring", (212, 150, 100), on=COF_TOP, ink=(84, 44, 30), smooth=True, rim=False)
LINEN = mat("linen", (250, 244, 230), ink=(150, 136, 130), smooth=True)

GLASS_RGB = np.float32([200, 222, 226]) / 255


def ang(P):
    """degrees round the axis: 0 towards the camera, + to the right"""
    return np.degrees(np.arctan2(P[:, 0], -P[:, 1]))


def wave(P, f=2.0, seed=3):
    return fbm(np.asarray(P, float), f, 2, seed) - 0.5


# kettle ------------------------------------------------------------------------------------------
TIP = np.array([-1.60, 0, 1.20])  # where the water leaves the spout, in the kettle's own space


def reflect(P, cls, pid):
    """a polished body is known by what it mirrors: the window as a pale band with its bars, the dark room, a warm glow from the sill. Flat areas, wandering a little"""
    a, z = ang(P) + 16 * wave(P, 1.3), P[:, 2]
    c = np.full(len(P), int(COPPER))
    c[(a > 34) & (a < 74)] = COP_DK
    c[(a > 74) & (a < 100)] = COP_RED
    c[z < 0.16 + 0.05 * wave(P, 2.2, 5)] = COP_RED
    c[(a > -66) & (a < -26) & (z > 0.14)] = COP_HI
    bar = (np.abs(z - 0.56) < 0.016) | (np.abs(a + 42.5) < 1.6)
    c[(a > -53) & (a < -33) & (z > 0.30) & (z < 0.84) & ~bar] = SHINE
    return c, pid


def grain_skin(P, cls, pid):
    w = np.sin(P[:, 2] * 5 + 46 * (P[:, 0] * 0.30 + P[:, 1] * 0.9) + 7 * wave(P, 1.6, 9))
    c = np.where(w > 0.80, GRAIN, WALNUT)
    return c, pid


def spline3(P, n=40):
    from scipy.interpolate import make_interp_spline

    P = np.asarray(P, float)
    return make_interp_spline(np.linspace(0, 1, len(P)), P, min(3, len(P) - 1))(np.linspace(0, 1, n))


def kettle():
    K = dict(wob=0.0)
    body = lathe([(0.001, 0), (0.60, 0), (0.60, 0), (0.645, 0.05), (0.645, 0.13), (0.60, 0.36), (0.52, 0.66), (0.455, 0.90), (0.43, 0.97), (0.43, 0.97), (0.40, 0.985)], 96, COPPER, 0, k=0.35, **K)
    body.skin = reflect
    rim = torus(0.428, 0.022, COP_HI, 1, 72, 10)
    lid = lathe([(0.41, 0.985), (0.395, 1.03), (0.30, 1.085), (0.16, 1.125), (0.06, 1.14), (0.001, 1.14)], 72, COPPER, 2, k=0.4, **K)

    def lid_skin(P, cls, pid):
        a = ang(P) + 14 * wave(P, 2.0)
        return np.select([(a > -58) & (a < -38), (a > -74) & (a < -20), (a > 30) & (a < 84)], [SHINE, COP_HI, COP_DK], COPPER), pid

    lid.skin = lid_skin
    knob = lathe([(0.045, 1.12), (0.05, 1.17), (0.105, 1.22), (0.115, 1.28), (0.08, 1.335), (0.001, 1.35)], 40, WALNUT, 3, k=0.5, **K)
    knob.skin = lambda P, cls, pid: (np.where((ang(P) > -70) & (ang(P) < -30) & (P[:, 2] > 1.24) & (P[:, 2] < 1.31), WAL_HI, WALNUT), pid)
    neck = spline3([(-0.52, 0, 0.20), (-0.82, 0, 0.20), (-1.03, 0, 0.42), (-1.09, 0, 0.76), (-1.18, 0, 1.06), (-1.38, 0, 1.24), TIP], 60)
    r = np.interp(np.linspace(0, 1, 60), (0, 0.16, 0.45, 0.8, 0.96, 1), (0.150, 0.118, 0.078, 0.052, 0.048, 0.056))
    spout = tube(neck, r, COPPER, 4, 20, cap=False)

    def spout_skin(P, cls, pid):  # light runs along its upper left side
        q = P[:, None] - neck[None, ::3]
        j = (q**2).sum(-1).argmin(1)
        o = P - neck[::3][j]
        t = unit(np.gradient(neck, axis=0))[::3][j]
        s = np.stack([-t[:, 2], 0 * t[:, 0], t[:, 0]], 1)  # across it, in the plane of the picture
        k = (o * s).sum(1) / r[::3][j] * np.where(s[:, 2] >= 0, 1, -1)
        u = j / (len(neck) / 3)
        return np.select([(k > 0.30) & (k < 0.62) & (np.sin(u * 19 + 1) > -0.72), k > 0.10, k < -0.52], [SHINE, COP_HI, COP_DK], COPPER), pid

    spout.skin = spout_skin
    d = unit(neck[-1] - neck[-3])
    lip = M().join(torus(0.056, 0.012, COP_HI, 5, 28, 8), _along(d, neck[-1])).join(disc(0.052, HOLE, 6, 24), _along(d, neck[-1] - d * 0.004))
    foot = lathe([(0.17, 0), (0.165, 0.03), (0.13, 0.05)], 32, COP_RED, 7, **K)
    seat = M().join(foot, _along(unit(np.array([-1, 0, 0.0])), np.array([-0.60, 0, 0.20])))
    # the handle: a copper strap out of the shoulder, a grip of walnut that hangs from it like a comma
    strap = tube(spline3([(0.43, 0, 0.86), (0.60, 0, 0.98), (0.78, 0, 1.02), (0.90, 0, 0.98)], 20), 0.040, COPPER, 8, 14)
    strap.skin = lambda P, cls, pid: (np.where(P[:, 2] > np.interp(P[:, 0], (0.43, 0.60, 0.78, 0.90), (0.87, 0.99, 1.03, 0.99)), COP_HI, COPPER), pid)
    g = spline3([(0.84, 0, 1.01), (1.00, 0, 0.94), (1.09, 0, 0.76), (1.12, 0, 0.52), (1.10, 0, 0.28), (1.13, 0, 0.16)], 40)
    gr = np.interp(np.linspace(0, 1, 40), (0, 0.06, 0.35, 0.7, 0.93, 1), (0.055, 0.070, 0.080, 0.092, 0.080, 0.045))
    grip = tube(g, gr, WALNUT, 9, 20)
    grip.skin = lambda P, cls, pid: (np.where((P[:, 0] - np.interp(-P[:, 2], -g[::-1, 2][::-1], g[:, 0]) < -0.022) & (P[:, 2] < 0.86) & (P[:, 2] > 0.30), WAL_HI, grain_skin(P, cls, pid)[0]), pid)
    cap = M().join(torus(0.068, 0.018, COP_HI, 10, 28, 8), _along(unit(g[3] - g[1]), g[2])).join(sphere(0.022, COP_HI, 11), T(1.11, -0.085, 0.42))
    p = Puppet(
        "kettle",
        {"root": (None, (0, 0, 0))},
        [(n, "root", m) for n, m in dict(body=body, rim=rim, lid=lid, knob=knob, spout=spout, seat=seat, lip=lip, strap=strap, grip=grip, cap=cap).items()],
        {},
        lambda q, pup: {"root": kettle_at(q)},
    )
    p.rest = dict(at=(0, 0, 0))
    p.poses = [dict(tilt=0), dict(tilt=24), dict(tilt=38)]
    return p


def kettle_at(q):
    """at: where it stands; or tip: where its spout shall be. tilt: degrees, spout down"""
    R = rot(0, -q.get("tilt", 0), 0) @ rot(0, 0, 0)
    R = rot(0, 0, q.get("yaw", 0)) @ R
    p = np.asarray(q["tip"], float) - R[:3, :3] @ TIP if "tip" in q else np.asarray(q.get("at", (0, 0, 0)), float)
    return T(*p) @ R


def _along(d, p):
    """turns +Z along d and moves to p"""
    d = unit(np.asarray(d, float))
    x = unit(np.cross([0, 1.0, 0], d))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(d, x), d, p
    return m


# dripper -----------------------------------------------------------------------------------------
LIP = 1.16  # the rim of the server, where the dripper sits
SEAT = LIP + 0.03


def dripper():
    flange = lathe([(0.12, -0.02), (0.50, 0.0), (0.53, 0.025), (0.50, 0.05), (0.20, 0.065)], 72, CERAM, 1, wob=0.0, k=0.3)
    cone = lathe([(0.185, 0.05), (0.21, 0.10), (0.62, 0.72), (0.655, 0.755), (0.64, 0.785), (0.60, 0.77)], 96, CERAM, 2, wob=0.0, k=0.3)

    def ribs(P, cls, pid):  # shallow grooves that wind round the cone
        z = P[:, 2]
        a = ang(P) + 34 * (z - 0.1)
        g = np.abs(((a / 20) % 1) - 0.5) < 0.085
        return np.where(g & (z > 0.13) & (z < 0.66), CER_DK, CERAM), pid

    cone.skin = ribs
    nozzle = lathe([(0.13, 0.0), (0.115, -0.13), (0.09, -0.14)], 40, CERAM, 3, wob=0.0)
    ear = tube(spline3([(-0.595, 0, 0.63), (-0.76, 0, 0.645), (-0.84, 0, 0.50), (-0.73, 0, 0.34), (-0.385, 0, 0.30)], 30), 0.044, CERAM, 4, 14)
    p = Puppet(
        "dripper",
        {"root": (None, (0, 0, 0))},
        [("flange", "root", flange), ("cone", "root", cone), ("nozzle", "root", nozzle), ("ear", "root", ear)],
        {"paper": paper, "bed": bed},
        lambda q, pup: {"root": T(*q.get("at", (0, 0, SEAT)))},
    )
    p.rest = dict(at=(0, 0, 0))
    p.poses = [dict(wet=0.0), dict(wet=0.3, foam=0.3, rise=0.5), dict(wet=1.0, foam=1.0, rise=1.0)]
    return p


def _put(m, W):
    o = M().join(m, W)
    return o


def paper(W, pose):
    """the filter: a cone of paper, a little uneven at its edge, a fold down one side; the wet climbs it"""
    w = pose.get("wet", 0)
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    rows = []
    for u in np.linspace(0, 1, 9):
        r = 0.18 + (0.655 - 0.18) * u
        z = 0.07 + 0.77 * u + (0.016 * np.sin(3 * a + 1) + 0.010 * np.sin(7 * a)) * u
        rows.append(np.stack([r * np.sin(a), -r * np.cos(a), np.broadcast_to(z, a.shape)], -1))
    m = sheet(np.array(rows), PAPER, 0, PAPER, wrap=True, th=0.012, per=2)
    R, p = W["root"][:3, :3], W["root"][:3, 3]

    def skin(P, cls, pid):
        q = (P - p) @ R
        edge = 0.50 + 0.25 * min(w * 1.3, 1) + 0.05 * wave(q, 3.1, 4)
        return np.where((q[:, 2] < edge) & (w > 0.02), PAP_WET, PAPER), pid

    o = _put(m, W["root"])
    o.skin = skin
    return o


def bed_top(up):
    """how high the middle of the coffee stands, above the foot of the dripper"""
    return 0.53 + 0.13 * up + 0.05 * up


def bed(W, pose):
    """the coffee: dry grounds, then the water darkens them from the middle and they swell and foam. wet, foam, rise: 0..1, t: seconds (bubbles)"""
    w, fo, up, t = (pose.get(k, 0.0) for k in ("wet", "foam", "rise", "t"))
    z0 = 0.53 + 0.13 * up
    R1 = 0.18 + (0.655 - 0.18) * (z0 - 0.07) / 0.77 - 0.006
    rr = np.linspace(0, 1, 14)
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    V = np.array([np.stack([q * R1 * np.sin(a), -q * R1 * np.cos(a), np.full(72, z0 + 0.075 * up * (1 - q**2) ** 1.0)], -1) for q in np.maximum(rr, 0.0006)])
    V[..., 2] += 0.016 * (fbm(V.reshape(-1, 3), 7.0, 2, 3).reshape(V.shape[:2]) - 0.5) * 2
    m = M().add(V.reshape(-1, 3), np.array(grid_faces(14, 72)), GROUNDS, 5, unit(np.stack([V[..., 0] * 0.3, V[..., 1] * 0.3, 0 * V[..., 0] + 1], -1)).reshape(-1, 3))
    o = _put(m, W["root"])
    R, p = W["root"][:3, :3], W["root"][:3, 3]
    g = np.random.default_rng(4)
    bub = [(0.10 + 0.34 * math.sqrt(g.random()), g.uniform(0, 6.28), g.uniform(0.012, 0.034), g.uniform(0, 1)) for _ in range(34)]

    def skin(P, cls, pid):
        q = (P - p) @ R
        r = np.hypot(q[:, 0], q[:, 1]) / R1
        n = wave(np.c_[q[:, :2], 0 * r + t * 0.25], 4.2, 6)
        n2 = wave(np.c_[q[:, :2], 0 * r + t * 0.35 + 5], 9.0, 8)
        rw, rf = 1.25 * w, 0.95 * fo
        c = np.where(r + 0.45 * n < rw, WET, GROUNDS)
        c = np.where((r + 0.55 * n < rf) & (r > -1), FOAM, c)
        c = np.where((np.abs(r + 0.5 * n - rf * 0.55) < 0.11 * fo) & (n2 > -0.05) & (r > 0.14), FOAM_HI, c)
        return c, pid

    def brush(P, C, lum, px, scene):
        if fo < 0.15:
            return C
        q = (P - p) @ R
        for r, a_, s, ph in bub:
            if r > 0.9 * fo * R1:
                continue
            s = s * (0.5 + 0.5 * ((t * 0.8 + ph) % 1))
            d = np.hypot(q[:, 0] - r * math.cos(a_), q[:, 1] - r * math.sin(a_)) - s
            C = dab(C, np.abs(d) - 0.0035, px, (250, 222, 180), lum)
        return C

    o.skin, o.brush = skin, brush
    return o


# server ------------------------------------------------------------------------------------------
BULB = np.array([(0.001, 0.0), (0.44, 0.0), (0.56, 0.05), (0.625, 0.20), (0.63, 0.40), (0.575, 0.66), (0.455, 0.86), (0.385, 0.97), (0.38, 1.06), (0.43, LIP)])
IN = spline(BULB[1:], 8)
inner = lambda z: np.interp(z, IN[:, 1], IN[:, 0]) - 0.045


def server():
    bulb = lathe(BULB, 110, GLASS, 1, wob=0.0, k=0.2)

    def shine(P, cls, pid):
        a, z = ang(P) + 8 * wave(P, 1.2), P[:, 2]
        long = (a > -62) & (a < -47) & (z > 0.14) & (z < 0.74)
        bar = np.abs(z - 0.52) < 0.022
        thin = (a > -41) & (a < -37) & (z > 0.20) & (z < 0.66)
        right = (a > 61) & (a < 67) & (z > 0.12) & (z < 0.50)
        neck = (a > -52) & (a < -30) & (z > 0.98) & (z < 1.10)
        return np.where((long & ~bar) | thin | right | neck, GLINT, GLASS), pid

    bulb.skin = shine
    lip = torus(0.43, 0.018, GLASS, 2, 80, 10)
    ear = tube(spline3([(-0.44, 0, 0.90), (-0.70, 0, 0.98), (-0.95, 0, 0.84), (-0.96, 0, 0.58), (-0.80, 0, 0.38), (-0.60, 0, 0.34)], 40), 0.048, GLASS, 3, 16)
    ear.skin = lambda P, cls, pid: (np.where((P[:, 1] < -0.014) & (P[:, 1] > -0.040) & ((P[:, 2] > 0.945) & (P[:, 0] > -0.86) | (P[:, 0] < -0.955) & (P[:, 2] > 0.56) & (P[:, 2] < 0.80)), GLINT, GLASS), pid)
    p = Puppet("server", {"root": (None, (0, 0, 0))}, [("bulb", "root", bulb), ("lip", "root", M().join(lip, T(z=LIP))), ("ear", "root", ear)], {}, lambda q, pup: {"root": T(*q.get("at", (0, 0, 0)))})
    p.rest = {}
    p.scene = dict(glow=1.0)
    return p


def coffee():
    """what is in the server: the coffee up to level, its surface with rings, and the drop on its way"""
    p = Puppet("coffee", {"root": (None, (0, 0, 0))}, [], {"pool": pool_, "drop": drop_}, lambda q, pup: {"root": T(*q.get("at", (0, 0, 0)))})
    p.rest = dict(level=0.45, rings=[(0.0, 0.0, 0.25, 1)], drop=(0.9, 0.3))
    p.scene = dict(glow=1.0)
    return p


SPECK = lambda W: M().add(np.array([[0, 0, 0.2], [1e-5, 0, 0.2], [0, 1e-5, 0.2]]) + W["root"][:3, 3], np.array([[0, 1, 2]]), COFFEE)


def pool_(W, pose):
    """rings: [(x, y, radius, strength)]"""
    L, rings = pose.get("level", 0.0), pose.get("rings", ())
    if L <= 0.0502:
        return SPECK(W)
    z = np.linspace(0.045, L, 16)
    m = lathe([(0.001, 0.045), *[(max(inner(q), 0.01) * min(1, (L - 0.045) / 0.045) ** 0.5, q) for q in z]], 96, COFFEE, 1, smooth=False, wob=0.0, k=0.2)
    R1 = inner(L) * min(1, (L - 0.045) / 0.045) ** 0.5  # the first of it is a puddle
    rr, a = np.linspace(0.0006, 1, 26), np.linspace(0, 2 * np.pi, 96, endpoint=False)
    X, Y = (rr[:, None] * R1 * f(a)[None] for f in (np.sin, lambda v: -np.cos(v)))
    Z = np.full(X.shape, L)
    for x, y, r, s in rings:
        q = np.hypot(X - x, Y - y)
        Z = Z + 0.006 * s * np.exp(-(((q - r) / 0.035) ** 2))
    m.add(np.stack([X, Y, Z], -1).reshape(-1, 3), np.array(grid_faces(26, 96)), COF_TOP, 2, np.tile([0, 0, 1.0], (X.size, 1)))
    p = W["root"][:3, 3]

    def skin(P, cls, pid):
        q = P - p
        top = np.round(pid) == 2
        r0 = np.hypot(q[:, 0], q[:, 1])
        lit = (ang(q) > 18 + 12 * np.sin(q[:, 2] * 9)) & (ang(q) < 70) & (q[:, 2] < L - 0.05) & (q[:, 2] > 0.07)  # the light that came in on the left gathers on the far side
        c = np.where(top, COF_TOP, np.where(lit, COF_LIT, COFFEE))
        if L < 0.10:  # a thin puddle: dark, no rim to it
            c = np.where(top, COFFEE, c)
        else:
            c = np.where(top & (r0 > R1 - 0.018), COF_RING, c)
        u, v = q[:, 0] / R1 + 0.42, q[:, 1] / R1 - 0.34  # the window lies on it
        c = c if rings else np.where(top & (np.abs(u + 0.5 * v) < 0.20) & (np.abs(v) < 0.24) & (np.abs(u + 0.5 * v) > 0.022), COF_RING if L >= 0.10 else COF_TOP, c)
        for x, y, r, s in rings:
            d = np.abs(np.hypot(q[:, 0] - x, q[:, 1] - y) - r)
            c = np.where(top & (d < 0.020 * s + 0.004) & (s > 0.08), COF_RING, c)
        return c, pid

    o = _put(m, W["root"])
    o.skin = skin
    return o


def drop_(W, pose):
    """drop: (height, stretch) or None; hang: 0..1 a drop that grows under the nozzle; crown: (height, width) a splash"""
    o = M()
    d, h, c = pose.get("drop"), pose.get("hang", 0), pose.get("bead")
    tear = lambda r, l: lathe([(0.001, -r), (r * 0.72, -r * 0.72), (r, 0), (r * 0.66, r * 0.9 + 0.3 * l), (r * 0.22, r * 1.6 + 0.8 * l), (0.001, r * 2.0 + l)], 28, COFFEE, 4, wob=0.0)
    any_ = False
    if d:
        o.join(tear(0.040, 0.09 * d[1]), T(z=d[0]))
        any_ = True
    if h > 0.04:
        o.join(tear(0.016 + 0.024 * h, 0.03), T(z=SEAT - 0.145 - 0.07 * h))
        any_ = True
    if c:  # the bead that jumps back out
        o.join(sphere(c[1], COFFEE, 5, 12, 20), T(z=c[0]))
        any_ = True
    if not any_:
        return SPECK(W)
    o.skin = lambda P, cls, pid: (np.where((P[:, 0] < -0.006) & (P[:, 1] < 0) & (np.abs(P[:, 0] + 0.020) < 0.009), COF_RING, COFFEE), pid)
    r = _put(o, W["root"])
    f = o.skin
    r.skin = lambda P, cls, pid: f(P - W["root"][:3, 3], cls, pid)
    return r


# curtain -----------------------------------------------------------------------------------------
def curtain(wide=1.5, high=6.4, folds=4, name="curtain"):
    """linen that hangs from above the picture, gathered, and moves in the morning air"""
    c, r = folds * 5 + 1, 14
    u, v = np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, r))
    G = np.stack([wide * (u - 0.5) * (0.86 + 0.14 * v), 0.13 * np.sin(u * folds * 2 * np.pi), -high * v], -1)
    p = Puppet(name, {"root": (None, (0, 0, 0))}, [], {}, lambda q, pup: {"root": T(*q.get("at", (0, 0, 0)))})
    p.hangs = [dict(name="cloth", joint="root", P=G, pin=1, air=1.6, loose=0.93, stiff=0.16, fall=1.0, skin=lambda X: sheet(X, LINEN, 0, LINEN, th=0.006))]
    p.rest = {}
    return p
