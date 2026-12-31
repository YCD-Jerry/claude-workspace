"""Who is in the film. Every one of them goes on four legs and comes from animals.beast(); what is new here is what they wear.

  kid       the little fox, bare or under the last fleece       film.py sheet kid / sheet kid_worn
  lamb      the only sheep there is
  ewes      big, lank, trim, low: how the flock looks to anybody who does not look twice
  beasts    bear, elder (the old wolf), lynx, badger: what they are, with or without a fleece thrown over
  packs     wolf1, wolf2, wolf3
  props     peg, hide (a fleece by itself: on its peg, falling, lying), straw (a mouthful of grass)

Pose keys beyond those of the kit, all of them optional:
  coat 0..1 the fleece is worn    hood 0..1 over the head    slip (sideways, back) it has slid, in shoulder heights    flop 0..1 sheep ears up
  out 0..1 how much of the tail looks out    brow -1 worried .. 1 fierce    wide 0..1 frightened white round the eye    look (x, z) of that pupil    tear 0..1"""

import math

import numpy as np
from animals import *
from birds import *
from animals import smooth
from cel import dab, pen
from geo import *
from motion import ease, lerp, sm
from rig import Puppet, rot

OLD = (243, 232, 206)  # wool that has hung on a peg for years
NEW = (255, 254, 250)  # the lamb's
FLEECE = mat("fleece", OLD, ink=(116, 96, 84), smooth=True)
LINING = mat("fleece lining", (206, 178, 146), ink=(110, 84, 68), smooth=True)
FLAP = mat("fleece ear", (226, 208, 180), ink=(116, 92, 78), smooth=True)
WOOD = mat("peg", (138, 104, 78), ink=(66, 46, 40))
STRAW = mat("straw", (214, 184, 96), ink=(110, 86, 44), smooth=True)
STRIPE = mat("badger stripe", (50, 44, 52), ink=(30, 26, 34), smooth=True)
BLAZE = mat("badger white", (246, 242, 236), ink=(70, 62, 70), smooth=True)
CLAW = mat("claw", (222, 212, 196), ink=(60, 48, 46), smooth=True)
TUFT = mat("lynx tuft", (52, 40, 44), ink=(30, 24, 28), smooth=True)

NONE = M().add(np.zeros((3, 3)), np.array([[0, 1, 2]]), DARK)


def fib(n):
    """n points spread evenly over a ball"""
    i = np.arange(n) + 0.5
    g, a = math.pi * (1 + 5**0.5) * i, np.arccos(1 - 2 * i / n)
    return np.stack([np.cos(g) * np.sin(a), np.cos(a), np.sin(g) * np.sin(a)], 1)


def fleece(K, puff=0.128, over=1.0, n=64, reach=(1.0, 1.0), low=-0.80, fat=None):
    """a sheepskin that is worn: a crowd of small clouds round the trunk, a hood of them round the head. K: the measures of the wearer.
    reach: how far it covers the fore and the hind end, low: how far down the flanks"""
    r, z, L = K["r"], K["size"], K["long"]
    K = dict(K, **(fat or {}))  # a small animal in a big fleece: measures of the fleece, not of the wearer
    P = fib(n)
    P = P[P[:, 2] > low]
    top = [(0, -0.30, 0.92, 0.40), (0.50, -0.06, 0.80, 0.42), (-0.50, -0.06, 0.80, 0.42), (0, 0.36, 1.00, 0.46), (0.86, 0.20, 0.34, 0.42), (-0.86, 0.20, 0.34, 0.42),
           (0.80, 0.26, -0.26, 0.42), (-0.80, 0.26, -0.26, 0.42), (0.50, 0.70, 0.62, 0.46), (-0.50, 0.70, 0.62, 0.46), (0, 0.98, 0.30, 0.50), (0.46, 0.92, -0.20, 0.50), (-0.46, 0.92, -0.20, 0.50)]  # fmt: skip

    def live(W, pose):
        on = pose.get("coat", 0.0)
        if on < 0.5:
            return NONE
        sx, sy = pose.get("slip", (0.0, 0.0))
        at = lambda j, *p: (W[j] @ np.append(p, 1))[:3]
        X = lambda j: W[j][:3, :3] / z
        a = sx * 1.6  # slid round the trunk
        c, s = math.cos(a), math.sin(a)
        S = [
            ball(at("chest", 0, 0.05, -0.03), np.array([1.06, 1.24, 1.12]) * K["chest"] * over * z, FLEECE, X("chest"), k=0.12 * z),
            limb(at("chest", 0, 0.03, -0.03), at("mid", 0, 0, -0.02), K["chest"] * 1.04 * over * z, K["belly"] * 1.10 * over * z, FLEECE, k=0.10 * z),
            limb(at("mid", 0, 0, -0.02), at("hips", 0, 0.0, -0.03), K["belly"] * 1.10 * over * z, K["rump"] * 1.05 * over * z, FLEECE, k=0.10 * z),
            ball(at("hips", 0, 0.03, -0.03), np.array([1.06, 1.16, 1.10]) * K["rump"] * over * z, FLEECE, X("hips"), k=0.12 * z),
        ]
        if sx or sy or low > -0.7:  # lying loosely: only what is on top of the wearer, so that the trunk is seen below it
            S = [ball(at(j, q[0] * K[g] * 0.55, q[1], K[g] * 0.62), np.array([0.70, 0.95, 0.62]) * K[g] * z, FLEECE, X(j), k=0.10 * z)
                 for j, g, q in (("chest", "chest", (s, 0.06 + sy)), ("mid", "belly", (s, sy)), ("hips", "rump", (s, sy)))]  # fmt: skip
        for dx, dy, dz in P:
            y = dy * (L / 2 + 0.15)
            y = y * (reach[0] if y < 0 else reach[1]) + sy
            j, g, y = ("chest", "chest", y + L / 2) if y < -L / 3 else ("hips", "rump", y - L / 2) if y > L / 3 else ("mid", "belly", y)
            dx, dz = dx * c + dz * s, dz * c - dx * s
            S.append(ball(at(j, dx * K[g] * over, y, dz * K[g] * over - 0.03), puff * z, FLEECE, k=0.022 * z))
        h = pose.get("hood", 1.0)
        if 0.02 < h < 0.98:  # on its way: the wool rolls up from the neck, over the top of the head and down to the brow
            nape = lambda x, u: at("neck", x * r, 0.10 + 0.4 * r, u * r)
            S += [limb(at("chest", 0, -0.04, 0.03), (1 - h) * nape(0, 0.35) + h * at("head", 0, 0.62 * r, -0.10 * r), K["chest"] * 0.92 * z, r * 0.92 * z, FLEECE, k=0.08 * z)]
            for x, y, u, q in top:
                w = float(ease(2.0 * h - 0.75 * (0.98 - y) / 1.28 - 0.2))  # what lies over the brow comes last
                p = (1 - w) * nape(0.85 * x, 0.30 + 0.5 * u) + w * at("head", x * r, y * r, u * r)
                S.append(ball(p + [0, 0, 0.30 * r * z * math.sin(math.pi * w)], q * r * z, FLEECE, k=0.022 * z))
        elif h > 0.5:
            t = pose.get("thick", 1.0)
            S += [limb(at("chest", 0, -0.04, 0.03), at("head", 0, 0.62 * r, -0.10 * r), K["chest"] * 0.92 * z * t, r * 0.92 * z * t, FLEECE, k=0.08 * z)]
            S += [ball(at("head", x * r, y * r, u * r), q * r * z, FLEECE, k=0.022 * z) for x, y, u, q in top]
        else:  # thrown back: a roll of wool behind the neck
            S += [ball(at("neck", x * r, 0.10 + 0.4 * r, u * r), 0.50 * r * z, FLEECE, k=0.03 * z) for x, u in ((0, 0.75), (0.6, 0.45), (-0.6, 0.45), (0.8, -0.1), (-0.8, -0.1))]
        m = soft(S, k=0.04 * z, h=0.027 * z * pose.get("fine", 1.0), lean=0.30)
        # curls: a few small hooks, always at the same places of the wool
        C0 = np.array([at(*q) for q in curls(W, K, P, over, puff, reach, c, s, sy)])
        m.brush = lambda Q, C, lum, px, scene: curly(Q, C, lum, px, C0, z)
        return m

    return live


def curls(W, K, P, over, puff, reach, c, s, sy):
    L = K["long"]
    for i, (dx, dy, dz) in enumerate(P):
        if i % 3 or dz < -0.35:
            continue
        y = dy * (L / 2 + 0.15)
        y = y * (reach[0] if y < 0 else reach[1]) + sy
        j, g, y = ("chest", "chest", y + L / 2) if y < -L / 3 else ("hips", "rump", y - L / 2) if y > L / 3 else ("mid", "belly", y)
        dx, dz = dx * c + dz * s, dz * c - dx * s
        k = 1 + puff * 0.92 / max(K[g] * over, 1e-3)
        yield j, dx * K[g] * over * k, y + dy * puff * 0.9, dz * K[g] * over * k - 0.03


def curly(Q, C, lum, px, C0, z, col=(150, 126, 104)):
    """small hooks drawn on wool, seen from the camera's side: x and height are enough to draw them"""
    if not len(C0):
        return C
    d = np.linalg.norm(Q[:, None] - C0[None], axis=2)
    i = d.argmin(1)
    f = np.flatnonzero(d[np.arange(len(Q)), i] < 0.07 * z)
    if not len(f):
        return C
    q = (Q[f] - C0[i[f]]) / z
    u, v = q[:, 0] * np.where(i[f] % 2, 1, -1), q[:, 2]
    g = np.linspace(0.3, 3.6, 9)
    e = pen(u, v, np.stack([0.030 * np.cos(g), 0.026 * np.sin(g)], 1), 0.0065 * np.sin(np.linspace(0.25, math.pi - 0.1, 9)))
    C[f] = dab(C[f], e, px[f] / z, col, np.asarray(lum[f]).reshape(-1, 1) if np.ndim(lum[f]) == 1 else lum[f], 0.8)
    return C


def flap(K, x):
    """a sheep's ear that is only sewn on: long, soft, hanging. Its broad side looks forward and outward, so that it is seen from every side"""
    r = K["r"]
    u, v = np.meshgrid(np.linspace(0, 1, 14), np.linspace(-1, 1, 9), indexing="ij")
    f = 0.42 * r * np.sin(np.pi * np.clip(u * 0.82 + 0.13, 0, 1)) ** 0.75
    g = np.radians(12 + 42 * u)  # it leaves the head sideways and droops
    X, Z = np.cumsum(np.cos(g), 0) / 14 * 1.25 * r, -np.cumsum(np.sin(g), 0) / 14 * 1.25 * r
    m = M()
    out = np.array([x * 0.62, -0.78, 0.1])
    for k, c, pid in ((1.0, FLAP, 0), (0.62, mat("fleece ear inside", (232, 176, 154), on=FLAP, ink=(116, 92, 78), smooth=True), 1)):
        P = np.stack([x * (X * 0.80 + f * k * v * np.sin(g) * 0.8), X * 0.42 + 0.20 * f * v * v - (0.012 if k < 1 else 0), Z + f * k * v * np.cos(g)], -1)
        m.add(P.reshape(-1, 3), np.array(grid_faces(14, 9, False)), c, pid, np.tile(unit(out), (P.size // 3, 1)))
    P = np.stack([x * (X * 0.80 + f * v * np.sin(g) * 0.8), X * 0.42 + 0.20 * f * v * v + 0.016, Z + f * v * np.cos(g)], -1)
    m.add(P.reshape(-1, 3), np.array(grid_faces(14, 9, False)), FLAP, 2, np.tile(-unit(out), (P.size // 3, 1)))
    return m


def dress(p, **k):
    """give an animal of the kit a fleece to put on, sheep ears that go with the hood, and a face that can act"""
    K = p.K
    r = K["r"]
    p.live["fleece"] = fleece(K, **k)
    for s, x in (("L", 1), ("R", -1)):
        p.J["flap" + s] = ("head", (x * r * 0.98, r * 0.16, r * 0.52))
        p.parts.append(("flap" + s, "flap" + s, flap(K, x)))
    solve = p.solve

    def dressed(q, pup):
        o = solve(q, pup)
        up = q.get("coat", 0.0) > 0.5 and q.get("hood", 1.0) > 0.5
        big = T(s=float(ease(3 * q.get("hood", 1.0) - 1.5)))
        tiny = T(s=1e-4)
        if up:
            o["earL"], o["earR"] = tiny, tiny
        for s, x in (("L", 1), ("R", -1)):
            o["flap" + s] = rot(q.get("flopx", 0.0), -x * (lerp(-26, 40, q.get("flop", 0.0))), x * 12) @ big if up else tiny
        return o

    p.solve = dressed
    return p


def act(p, brow=None, ribs=None, skin=None):
    """a face that can act (brow, wide, look, tear), ribs that show, and patterns of its own. skin(h, P, cls) -> cls, h: the points as the head sees them"""
    body, K = p.live["body"], p.K
    z, (ew, eh), L = K["size"], K["eye"], K["long"]

    def live(W, pose):
        m = body(W, pose)
        inv = {j: np.linalg.inv(W[j]) for j in ("head", "mid", "chest")}
        loc = lambda j, P: P @ inv[j][:3, :3].T + inv[j][:3, 3]
        s0, b0 = m.skin, m.brush
        if skin:
            m.skin = lambda P, cls, pid: (lambda q: (skin(loc("head", P), P, q[0]), q[1]))(s0(P, cls, pid))

        def brush(P, C, lum, px, scene):
            C = b0(P, C, lum, px, scene)
            h, pz = loc("head", P), px / z
            bw, wide, tear, op = pose.get("brow", 0.0), pose.get("wide", 0.0), pose.get("tear", 0.0), pose.get("eyes", 1.0)
            for x, (e, n) in zip((1, -1), p.E):
                e, n = e[0], unit(n[0] + [0, -0.35, 0.05])
                t = unit(np.cross([0, 0, 1.0], n))
                b = np.cross(n, t)
                f = np.flatnonzero(np.linalg.norm(h - e, axis=1) < 4.5 * max(ew, eh))
                if not len(f):
                    continue
                d = h[f] - e
                u, v = d @ t, d @ b
                oval = lambda a, c, w, q: (np.hypot((u - a) / w, (v - c) / q) - 1) * min(w, q)
                if wide > 0.02 and op > 0.22:
                    lx, lz = pose.get("look", (0, 0))
                    k = 1 + 0.34 * wide
                    C[f] = dab(C[f], oval(0, 0, ew * k * 1.16, eh * k * 1.12), pz[f], (52, 36, 40))
                    C[f] = dab(C[f], oval(0, 0, ew * k, eh * k), pz[f], (255, 253, 246))
                    a, c, w, q = lx * ew * 0.60, lz * eh * 0.5, ew * lerp(1, 0.66, wide), eh * lerp(1, 0.62, wide)
                    C[f] = dab(C[f], oval(a, c, w, q), pz[f], (46, 34, 40))
                    C[f] = dab(C[f], oval(a - 0.3 * w, c + 0.38 * q, 0.32 * w, 0.30 * q), pz[f], (255, 254, 250))
                if abs(bw) > 0.05:  # a short stroke over the eye. x * u grows away from the nose
                    i = x * u if t[0] > 0 else -x * u
                    y = eh * (1.45 + 0.5 * wide)
                    tilt = 0.55 * eh * bw
                    C[f] = dab(C[f], pen(i, v, [(-1.15 * ew, y - tilt), (0, y + 0.16 * eh), (1.25 * ew, y + tilt * 0.8)], (0.010, 0.017, 0.004)), pz[f], brow or (70, 40, 40), 1.0)
                if tear > 0.02:
                    i = x * u if t[0] > 0 else -x * u
                    y = -eh * (1.15 + 1.6 * tear)
                    C[f] = dab(C[f], np.minimum(np.hypot(i - 0.35 * ew, v - y) - 0.40 * ew, pen(i, v, [(0.35 * ew, y), (0.35 * ew, y + 1.1 * ew)], (0.5 * ew, 0.002))), pz[f], (226, 240, 252))
            g = pose.get("ribs", ribs) if ribs is not None else 0
            if g:
                q = loc("mid", P)
                f = np.flatnonzero((np.abs(q[:, 1] + 0.10 * L) < 0.26 * L) & (np.abs(q[:, 0]) > 0.4 * K["belly"]))
                for i in range(4 if len(f) else 0):
                    y = L * (-0.27 + 0.105 * i)
                    d = pen(q[f, 1] + 0.12 * (q[f, 2] - 0.02) , q[f, 2], [(y, 0.095 - 0.012 * i), (y + 0.014, 0.02), (y - 0.004, -0.075 + 0.012 * i)], (0.004, 0.0135 * g, 0.004))
                    C[f] = dab(C[f], d, pz[f], brow or (150, 76, 44), np.asarray(lum[f]).reshape(len(f), -1), 0.85)
            return C

        m.brush = brush
        return m

    p.live["body"] = live
    if p.hangs:  # a tail that can be hidden
        q = p.hangs[0]
        tail = q["skin"]
        q["skin"] = lambda X: NONE if (p.now or {}).get("out", 1.0) < 0.06 else tail(X)
    return p


def claws(p, big=1.0, long=1.0, fur="legs", tone=CLAW):
    """real paws, over the plain ones that every animal of the kit has: a pad, four toes, a claw on each. big: against the size of the animal, long: the claws,
    fur: whose colour they have. The paw itself is part of the skin; this finds its place in the same way as animals.beast() does"""
    K = p.K
    z, L, chest, rump = K["size"], K["long"], K["chest"], K["rump"]
    FUR = NAMES[f"{p.name} {fur}"]

    def live(W, pose):
        m, R, g = M(), W["root"][:3, :3] / z, big * z
        at = lambda j, *q: (W[j] @ np.append(q, 1))[:3]
        for i, (x, dy, dz, lean) in enumerate((pose.get("paws") or ((0, 0, 0, 0),) * 4)[: int(pose.get("legs", 4) + 0.5)]):
            s, fore = 1 - 2 * (i % 2), i < 2
            w = chest * 0.58 if fore else rump * 0.60
            o = at("chest" if fore else "hips", s * w, -0.02 + 0.22 * dy if fore else 0.01, -0.07)
            q = at("root", s * w * (0.92 if fore else 1) + x, (-L / 2 + 0.01 if fore else L / 2 + 0.09) + dy, dz)
            up = rot(lean)[:3, :3] @ unit(unit(R.T @ (o - q)) * 0.55 + [0, 0.0 if fore else 0.26, 0.45])
            toe = R @ rot(np.clip(-lean * 0.6 - (up[1] - (0 if fore else 0.4)) * 30 * (dz > 0.02), -80, 80))[:3, :3]
            c = q + R @ [0, 0, 0.044 * g]
            here = lambda *v: c + toe @ (np.array(v) * g)
            S = [ball(here(0, -0.022, -0.002), np.array([0.066, 0.072, 0.044]) * g, FUR, toe, k=0.03 * g)]
            for j in (-1.5, -0.5, 0.5, 1.5):
                y = -0.088 - 0.012 * (abs(j) < 1)
                S.append(ball(here(j * 0.033, y, -0.010), np.array([0.0205, 0.038, 0.031]) * g, FUR, toe, k=0.010 * g))
                P = [here(j * 0.034, y - 0.024, 0.004), here(j * 0.035, y - 0.030 - 0.026 * long, 0.004), here(j * 0.036, y - 0.030 - 0.050 * long, -0.024 * long)]
                m.join(tube(np.array(P), np.array([0.0125, 0.0100, 0.001]) * g, tone, 50 + 8 * i + int(j + 1.5), 8))
            m.join(soft(S, k=0.03 * g, h=0.0125 * g, lean=0.1))
        return m

    p.live["claws"] = live
    return p


# the little fox -------------------------------------------------------------------------------
THIN = dict(FOX, size=0.42, long=0.90, chest=0.195, belly=0.135, rump=0.165, skull=0.25, snout=(0.150, 0.066), neck=(0.27, 48), eye=(0.046, 0.062), slim=0.86,
            ears=("point", 0.120, 0.30, 24), tail=("bush", 0.92, 0.135))  # fmt: skip
WORN = dict(coat=1.0, hood=1.0, out=0.0)


def kid():
    p = act(dress(beast("kid", **THIN), fat=dict(chest=0.235, belly=0.262, rump=0.255)), brow=(112, 50, 34), ribs=0.0)
    p.poses = [dict(ribs=1.0), dict(WORN), dict(WORN, out=1.0), dict(WORN, **{k: POSES["sleep"][k] for k in POSES["sleep"]}), dict(POSES["snarl"], brow=1, ribs=1), dict(POSES["stand"], wide=1, brow=-1), dict(POSES["sit"], **WORN), dict(POSES["graze"], **WORN)]
    return p


def kid_worn():
    p = kid()
    p.rest = dict(p.rest, **WORN)
    p.poses = [dict(WORN, wide=1, brow=-1, flop=1), dict(WORN, jaw=0.9), dict(gait(0.3, "walk", 0.42), at=(0, 0, 0), **WORN), dict(POSES["stalk"], **WORN), dict(POSES["curl"], **WORN), dict(POSES["sleep"], **{**WORN, "out": 1.0}), dict(POSES["cower"], **WORN), dict(POSES["lie"], **WORN)]
    return p


# the lamb ----------------------------------------------------------------------------------------
LAMB = dict(SHEEP, size=0.31, long=0.62, chest=0.215, belly=0.225, rump=0.215, neck=(0.24, 58), skull=0.235, snout=(0.085, 0.082), ears=("leaf", 0.085, 0.27, 98),
            eye=(0.046, 0.060), slim=0.95, hoof=(98, 84, 88), wool=NEW, coat=(250, 224, 204), under=(250, 224, 204), nose=((222, 128, 126), 0.030), ink=(120, 92, 92),
            inner=(246, 178, 170), tail=("stub", 0.22, 0.085))  # fmt: skip


def lamb():
    p = act(beast("lamb", **LAMB), brow=(140, 104, 100))
    p.poses = [dict(POSES["lie"]), dict(POSES["sleep"]), dict(POSES["graze"]), dict(head=(0, 24, 20)), dict(POSES["sit"]), dict(glad=1, eyes=0.0), dict(gait(0.2, "walk", 0.31), at=(0, 0, 0)), dict(gait(0.2, "trot", 0.31), at=(0, 0, 0))]
    return p


# the flock, as it wants to be seen ---------------------------------------------------------------
EWE = dict(SHEEP, wool=OLD, ink=(94, 80, 78))


def big():
    return act(beast("big", **dict(EWE, size=0.98, long=0.80, chest=0.315, belly=0.345, rump=0.315, skull=0.175, snout=(0.120, 0.105), slim=1.45, neck=(0.24, 36), coat=(92, 68, 58), under=(92, 68, 58), hoof=(70, 52, 46), eye=(0.019, 0.022), ears=("leaf", 0.055, 0.15, 100))))


def lank():
    return act(beast("lank", **dict(EWE, size=0.80, long=0.86, chest=0.215, belly=0.225, rump=0.215, skull=0.145, snout=(0.190, 0.066), slim=0.72, neck=(0.33, 42), coat=(104, 104, 114), under=(104, 104, 114), hoof=(66, 64, 74), eye=(0.020, 0.022))))


def trim():
    return act(beast("trim", **dict(EWE, size=0.60, long=0.76, chest=0.225, belly=0.235, rump=0.235, skull=0.180, snout=(0.075, 0.080), slim=0.95, neck=(0.26, 52), coat=(150, 118, 92), under=(150, 118, 92), hoof=(104, 80, 66), eye=(0.026, 0.030))))


def low():
    def blaze(h, P, cls):
        r = 0.215
        f = np.flatnonzero((cls == NAMES["low coat"]) & (np.abs(h[:, 0]) < 0.26 * r) & (h[:, 1] < 0) & (np.linalg.norm(h, axis=1) < 3 * r))
        cls = np.array(cls)
        cls[f] = BLAZE
        return cls

    return act(beast("low", **dict(EWE, size=0.42, long=0.98, chest=0.300, belly=0.350, rump=0.310, skull=0.215, snout=(0.150, 0.080), slim=1.05, neck=(0.20, 26), low=0.10, coat=(66, 58, 66), under=(66, 58, 66), hoof=(48, 42, 50), eye=(0.024, 0.026))), skin=blaze)


# what they are -------------------------------------------------------------------------------------
def bear():
    p = act(dress(claws(beast("bear", **dict(BEAR, size=1.0, ears=("round", 0.090, 0.130, 38), eye=(0.026, 0.030), skull=0.255)), 1.55, 1.5), puff=0.10, low=-0.1, n=112), brow=(66, 42, 36))
    p.poses = [dict(REAR), dict(POSES["sleep"]), dict(POSES["sleep"], coat=1, hood=0, slip=(0.2, 0.0)), dict(POSES["snarl"]), dict(REAR, jaw=0.7, brow=1), dict(POSES["sit"]), dict(POSES["curl"]), dict(wide=1, brow=-1)]
    return p


def elder():
    p = act(dress(claws(beast("elder", **dict(WOLF, size=0.80, coat=(172, 170, 172), under=(240, 236, 226), tip=(136, 134, 142), white=0.75, belly=0.165, ink=(70, 66, 76), tail=("bush", 0.78, 0.11))), 1.15, 1.0), low=-0.1, n=112), brow=(94, 90, 100))
    p.poses = [dict(POSES["sleep"]), dict(POSES["sleep"], coat=1, hood=0, slip=(0.2, 0.0)), dict(POSES["snarl"], brow=1), dict(POSES["sit"]), dict(POSES["lie"]), dict(wide=1, brow=-1), dict(POSES["curl"]), dict(POSES["howl"])]
    return p


LYNX = dict(CAT, size=0.60, long=0.80, chest=0.205, belly=0.170, rump=0.205, neck=(0.26, 52), skull=0.205, snout=(0.075, 0.080), cheeks=0.75, bib=1, ears=("point", 0.095, 0.21, 20),
            eye=(0.030, 0.036), iris=(222, 196, 96), sock=0.0, socks=None, tail=("stub", 0.24, 0.070), nose=((196, 118, 110), 0.026), coat=(212, 170, 124), under=(250, 240, 222),
            white=0.6, spots=(124, 84, 62), ink=(92, 58, 44), slim=1.15)  # fmt: skip


def lynx():
    p = dress(claws(beast("lynx", **LYNX), 1.35, 1.2), low=-0.1, n=112)
    for s in "LR":  # black brushes on the tips of its ears
        a = np.array([(0, 0.10 * 0.21, 0.19), (0, 0.03, 0.26), (0, 0.045, 0.335)])
        p.parts.append(("brush" + s, "ear" + s, tube(a, (0.020, 0.013, 0.001), TUFT, 0, 8)))
    p = act(p, brow=(110, 66, 48))
    p.poses = [dict(POSES["sleep"]), dict(POSES["sleep"], coat=1, hood=0, slip=(0.2, 0.0)), dict(POSES["snarl"], brow=1), dict(POSES["sit"]), dict(POSES["lie"]), dict(wide=1, brow=-1), dict(POSES["curl"]), dict(POSES["cower"])]
    return p


BADGER = dict(DOG, size=0.36, long=1.10, chest=0.300, belly=0.310, rump=0.290, neck=(0.22, 14), skull=0.225, snout=(0.180, 0.070), cheeks=0.12, ears=("round", 0.060, 0.080, 52), eye=(0.024, 0.027),
              sock=1.0, socks=(56, 48, 56), tail=("bush", 0.42, 0.085), tip=(220, 214, 206), nose=((44, 36, 42), 0.036), coat=(146, 140, 146), under=(70, 62, 70), white=0.30, slim=1.25,
              ink=(52, 46, 56), low=0.06)  # fmt: skip


def badger():
    def face(h, P, cls):
        """white, with a dark band from the nose through each eye to behind the ear"""
        r = BADGER["skull"]
        cls = np.array(cls)
        w = np.arctan2(h[:, 0], h[:, 2])
        f = np.flatnonzero((h[:, 1] < (0.42 + 0.10 * np.sin(5 * w + 1) + 0.05 * np.sin(13 * w)) * r) & (np.linalg.norm(h, axis=1) < 2.4 * r) & ((cls == NAMES["badger coat"]) | (cls == NAMES["badger under"])))
        x, y, u = np.abs(h[f, 0]) / r, h[f, 1] / r, h[f, 2] / r
        band = (x > 0.17 + 0.03 * np.sin(y * 9)) & (x < 0.70 + 0.05 * np.sin(y * 7)) & (u > -0.62 + 0.25 * x)
        cls[f] = np.where(band, STRIPE, BLAZE)
        return cls

    p = act(dress(claws(beast("badger", **BADGER), 1.25, 2.0, "socks"), low=-0.1, n=112), brow=(20, 16, 22), skin=face)
    p.poses = [dict(POSES["sleep"]), dict(POSES["sleep"], coat=1, hood=0, slip=(0.2, 0.0)), dict(POSES["snarl"], brow=1), dict(POSES["sit"]), dict(POSES["lie"]), dict(wide=1, brow=-1), dict(gait(0.2, "walk", 0.36), at=(0, 0, 0)), dict(POSES["cower"])]
    return p


# upright on its hind legs, forepaws hanging before the chest
REAR = dict(STAND, z=0.36, mid=(-64, 0, 0), neck=(50, 0, 0), head=(14, 0, 0), paws=((0.06, -0.12, 0.92, 40), (-0.06, -0.16, 0.86, 40), (0.05, -0.30, 0, 0), (-0.05, -0.22, 0, 0)))


# the pack -----------------------------------------------------------------------------------------------
def pack(name, size, coat, **k):
    d = dict(WOLF, size=size, coat=coat, under=tuple(int(0.45 * v + 62) for v in coat), tip=tuple(int(v * 0.62) for v in coat), ink=(24, 24, 36), iris=(246, 206, 84), eye=(0.026, 0.026), chest=0.255, white=0.35)
    p = act(beast(name, **{**d, **k}), brow=(22, 22, 32))
    p.poses = [dict(POSES["stalk"], brow=1), dict(POSES["snarl"], brow=1), dict(POSES["howl"]), dict(wide=1, brow=-1), dict(gait(0.2, "run", size), at=(0, 0, 0)), dict(POSES["cower"], wide=1, brow=-1), dict(gait(0.2, "walk", size), at=(0, 0, 0)), dict(POSES["stand"], brow=1)]
    return p


def wolf1():
    return pack("wolf1", 0.86, (78, 82, 102))


def wolf2():
    return pack("wolf2", 0.80, (96, 92, 104))


def wolf3():
    return pack("wolf3", 0.82, (64, 70, 92))


# things ---------------------------------------------------------------------------------------------------
def peg():
    """a wooden peg in a wall that faces us"""
    m = M().join(tube([(0, 0.02, 0), (0, -0.05, 0.004), (0, -0.10, 0.022)], (0.014, 0.013, 0.015), WOOD, 0, 12)).join(rbox(0.055, 0.02, 0.075, 0.008, WOOD, 1), T(0, 0.012, 0))
    return Puppet("peg", {"root": (None, (0, 0, 0))}, [("peg", "root", m)], {}, lambda q, pup: {"root": T(*q.get("at", (0, 0, 0)), s=q.get("s", 1.0))})


# the empty fleece as it hangs from its peg: x, height below the peg, radius. A hood, a neck, a trunk, four flaps where the legs were, a tail
SKIN = np.array(
    [(0.10, -0.12, 0.095), (-0.10, -0.12, 0.095), (0.13, -0.24, 0.100), (-0.13, -0.24, 0.100), (0, -0.08, 0.095), (0, -0.20, 0.120), (0.07, -0.37, 0.105), (-0.07, -0.37, 0.105), (0, -0.40, 0.115)]
    + [(x * w, v, 0.112) for v, w in ((-0.52, 0.24), (-0.67, 0.29), (-0.82, 0.28), (-0.97, 0.25)) for x in (-1, -0.33, 0.33, 1)]
    + [(-0.17, -1.10, 0.105), (0, -1.12, 0.105), (0.17, -1.10, 0.105), (0, -0.60, 0.130), (0, -0.78, 0.130), (0, -0.94, 0.130)]
    + [(0.36, -0.55, 0.080), (-0.36, -0.55, 0.080), (0.43, -0.66, 0.062), (-0.43, -0.66, 0.062), (0.29, -1.12, 0.080), (-0.29, -1.12, 0.080), (0.34, -1.23, 0.062), (-0.34, -1.23, 0.062), (0, -1.24, 0.060)]
)


CLOUD = np.array([c for c in fib(110) if c[2] > -0.25])


def hide(name="hide"):
    """a fleece without anybody in it. hang 1: on a peg by its hood; else flat 0: crumpled, in the air .. 1: spread on the ground, its hood towards -Y. size: that of the wearer"""
    g = np.random.default_rng(4)
    n = len(SKIN)
    x, v, rad = SKIN.T
    hung = np.stack([x, -0.09 - 0.07 * (1 - (x / 0.45) ** 2), v], 1)
    core = 1 - np.clip(np.abs(x) / 0.40, 0, 1) ** 2
    spread = np.stack([x * 1.10, -(v + 0.64), 0.045 + 0.070 * core + 0.035 * g.random(n)], 1)
    d = fib(2 * n)
    d = d[d[:, 2] > 0][:n]
    d = np.concatenate([d, d[: n - len(d)] * 0.7])
    mound = np.stack([d[:, 0] * 0.30, d[:, 1] * 0.52, 0.04 + d[:, 2] * 0.42], 1)[np.argsort(np.argsort(-(v + 0.64)))]  # somebody is under it
    crumpled = np.stack([x * 0.62 + g.normal(size=n) * 0.05, -(v + 0.64) * 0.50 + g.normal(size=n) * 0.06, 0.16 + 0.17 * np.cos((v + 0.64) * 4) + g.normal(size=n) * 0.06], 1)

    def live(W, pose):
        w = W["root"]
        z = pose.get("size", 0.42)
        fl, hg = pose.get("flat", 0.0), pose.get("hang", 0.0)
        P = (crumpled * (1 - fl) + spread * fl) * (1 - hg) + hung * hg
        full = pose.get("full", 0.0)
        P = P * (1 - full) + mound * full
        at = lambda p: (w[:3, :3] @ (np.asarray(p, float) * z)) + w[:3, 3]
        q = lerp(1.0, 0.62, fl * (1 - hg))
        S = [ball(at(p), np.array([r, r, r * q]) * z * (1 + 0.45 * full), FLEECE, w[:3, :3], k=0.05 * z) for p, r in zip(P, rad)]
        if fl > 0.4 and hg < 0.5 and full < 0.3:  # the wool stands up in small clouds
            S += [ball(at(p + [dx, dy, 0.055]), 0.066 * z, FLEECE, k=0.016 * z) for p in P for dx, dy in ((0.05, 0.05), (-0.05, -0.04))]
        if full > 0.3:
            S = [ball(at((0, 0, 0.10)), np.array([0.30, 0.46, 0.34]) * full * z, FLEECE, w[:3, :3], k=0.05 * z)]
            S += [ball(at(c * full * [0.31, 0.47, 0.36] + [0, 0, 0.10]), 0.118 * z, FLEECE, k=0.020 * z) for c in CLOUD]
        m = soft(S, k=0.05 * z, h=0.026 * z * pose.get("fine", 1.0), lean=0.3)
        for x in (1, -1):  # its two ears
            e = flap(dict(r=0.215 * z), x)
            a = T(x * 0.19 * z, -0.12 * z, -0.16 * z, ry=x * 22, rz=-x * 18)
            b = T(x * 0.17 * z, lerp(-0.20, -0.46, fl) * z, lerp(0.30, 0.13, fl) * z + 0.16 * full * z, rx=-20)
            m.join(e, w @ (a if hg > 0.5 else b))
        i = [9, 11, 12, 14, 15, 16, 18, 20, 21, 23, 25, 5, 27, 28, 30]
        up = [0, -0.112, 0] if hg > 0.5 else [0, -0.05, 0.07]
        C0 = np.array([at(P[k] + up) for k in i])
        m.brush = lambda Q, C, lum, px, scene: curly(Q, C, lum, px, C0, z)
        return m

    p = Puppet(name, {"root": (None, (0, 0, 0))}, [], {"wool": live}, lambda q, pup: {"root": T(*q.get("at", (0, 0, 0)), *q.get("turn", (0, 0, 0)))})
    p.hangs = []
    p.poses = [dict(hang=0), dict(hang=0, flat=0.5), dict(hang=0, flat=1), dict(hang=1)]
    p.rest = dict(hang=1)
    return p


def straw():
    """a mouthful of grass: put it at fox.mouth, turned like the head"""
    g = np.random.default_rng(2)
    m = M()
    for i in range(9):
        a = g.uniform(-1, 1)
        x = 1 if i % 2 else -1
        P = np.array([(0, 0.01, 0), (x * 0.03, -0.010 + 0.012 * a, 0.004 * a), (x * (0.055 + 0.012 * a), -0.012 + 0.02 * a, -0.014 - 0.012 * abs(a)), (x * (0.075 + 0.02 * a), -0.01 + 0.03 * a, -0.034 - 0.02 * abs(a))])
        m.join(tube(P, (0.0035, 0.0034, 0.0026, 0.0004), STRAW, i, 6))
    return Puppet("straw", {"root": (None, (0, 0, 0))}, [("straw", "root", m)], {}, lambda q, pup: {"root": q["W"] if "W" in q else T(*q.get("at", (0, 0, 0)), *q.get("turn", (0, 0, 0)), s=q.get("s", 1.0))})
