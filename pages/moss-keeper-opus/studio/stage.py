"""The set: robot, overgrowth, vines, ground plants, debris. Draws one cel at a time.

Time is in seconds. Drawings are exposed on twos and threes by the cut scripts;
physics runs at 24 fps between them so weight and overlap stay true.
"""
import numpy as np, math, cv2, os, time
import bl, robot, growth, cel
from geo import *
from growth import leafcards, blades, tufts, flowers, fern, rnddir

G = 4.9           # gravity in units/s^2 (1 unit = 2 m), so big things fall slowly


# timing ----------------------------------------------------------------------------
def ease(u, k="io"):
    u = min(max(u, 0.0), 1.0)
    if k == "io": return u * u * (3 - 2 * u)
    if k == "io5": return u ** 3 * (u * (u * 6 - 15) + 10)
    if k == "in": return u ** 2.4
    if k == "out": return 1 - (1 - u) ** 2.4
    if k == "over":                          # past the pose, then back
        return 1 - math.cos(u * math.pi * 1.5) * (1 - u) ** 1.6
    if k == "heave":                         # stuck, breaks loose, eases down
        return .06 * u / .3 if u < .3 else .06 + .94 * (1 - (1 - (u - .3) / .7) ** 2.2)
    if k == "slip":                          # old joints: three catches on the way
        v = u * u * (3 - 2 * u); n = 3
        s = (math.floor(v * n) + ease(v * n - math.floor(v * n), "io5")) / n
        return .55 * v + .45 * s
    if k == "hold": return 0.0 if u < 1 else 1.0
    return u


def lerp(a, b, u):
    if isinstance(a, (tuple, list)): return tuple(lerp(x, y, u) for x, y in zip(a, b))
    return a + (b - a) * u


def at(keys, t, lag=None):
    """keys: [(time, spec, ease into this key)], every channel may lag behind"""
    lag = lag or {}; full = {}
    for _, s, _ in keys: full.update(s)
    out = {}
    for c in full:
        tt = t - lag.get(c, 0); prev = None
        ks = [(q, s[c], e) for q, s, e in keys if c in s]
        if tt <= ks[0][0]: out[c] = ks[0][1]; continue
        for (t0, a, _), (t1, b, e) in zip(ks[:-1], ks[1:]):
            if tt <= t1: out[c] = lerp(a, b, ease((tt - t0) / max(t1 - t0, 1e-6), e)); break
        else: out[c] = ks[-1][1]
    return out


def spec(base, **k):
    d = dict(base); d.update(k); return d


def shake(p, t, amp, seed=0, keys=("pel", "torso", "head")):
    """tremor on the drawings themselves"""
    r = np.random.default_rng(int(t * 24) * 7 + seed); q = dict(p)
    for k in keys:
        if k in q: q[k] = tuple(np.array(q[k]) + r.normal(size=3) * amp * (.03 if k == "pel" else .5))
    return q


# ground plants ---------------------------------------------------------------------
def flora(spots, seed=1, lush=1.0, soil=True):
    """cel plants round the contact points. spots: (x, y, radius, amount)"""
    rng = np.random.default_rng(seed); m = M(); up = np.array([0, 0, 1.0])
    for x, y, r, k in spots:
        n = int(260 * k * r * lush); a = rng.random(n) * 6.283; q = r * np.sqrt(rng.random(n)) * 1.05
        P = np.stack([x + np.cos(a) * q, y + np.sin(a) * q, np.full(n, -.04)], 1); U = np.tile(up, (n, 1))
        P[:, 2] += .10 * np.clip(1 - q / r, 0, 1) + .05 * (fbm(P, 1.3, 2, 3) - .5)
        m.join(tufts(P, U, rng, .13, 5, MOSS))
        i = rng.random(n) < .45; b = 5; c = i.sum()
        B = np.repeat(P[i], b, 0) + rnddir(rng, c * b) * .07; D = unit(np.tile(up, (c * b, 1)) + rnddir(rng, c * b) * rng.uniform(.1, .75, (c * b, 1)))
        m.join(blades(B, D, np.cross(D, rnddir(rng, c * b, .2)), rng.uniform(.25, .75, c * b), .034, rng.uniform(.08, .45, c * b), LEAF, rng.random(c * b), up))
        i = rng.random(n) < .035
        if i.sum(): m.join(flowers(P[i], U[i], rng, (.25, .55), .075))
        i = np.flatnonzero(rng.random(n) < .012 * lush)
        for z in i[:14]: m.join(fern(P[z], up, rng, rng.uniform(.7, 1.35), 7))
    return m


def rock(rng, r):
    s = sphere(1.0, SOIL, 0, 7, 10); V, sn = s.arr()
    k = 1 + nvec(V + rng.random(3) * 50, 1.1, 5)[:, :1] * .75
    s.V = [V * k * r * rng.uniform(.65, 1.2, 3)]; s.sn = [unit(V)]
    return s


class Body:
    """free rigid clump"""
    def __init__(s, o, T0, v, w, c): s.o, s.T, s.v, s.w, s.c, s.live = o, T0.copy(), np.array(v, float), np.array(w, float), np.array(c, float), True

    def step(s, dt, floor):
        s.v[2] -= G * dt; s.v *= (1 - .10 * dt); c0 = s.c.copy(); s.c = s.c + s.v * dt
        a = np.linalg.norm(s.w) * dt
        if a > 1e-6:
            k = s.w / np.linalg.norm(s.w); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
            Rm = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
        else: Rm = np.eye(3)
        s.T[:3, :3] = Rm @ s.T[:3, :3]; s.T[:3, 3] = s.c + Rm @ (s.T[:3, 3] - c0)
        if s.c[2] < floor: s.live = False


class Stage:
    def __init__(s, plants=None, grown=True, res=(1920, 1080), pct=150, seed=5, density=1.0, fine=1.0, keep=("stay", "shed", "tree"), floor=-.6, vines=True, only=None, trees=True):
        bl.reset(); s.res, s.pct, s.floor = res, pct, floor; s.k = 100; s.t = 0.0
        s.parts = robot.parts(); s.rigid = []; s.free = []; s.loose = {}; s.vines = []; s.cl = []; s.lv = []
        for i, (n, j, m) in enumerate(s.parts): s.rigid.append((bl.add(n, m, i + 1), j, "body", n, np.zeros(3)))
        if grown:
            it, vn = growth.build(s.parts, seed, density, fine, only, trees)
            for n, j, m, g in it:
                if g in keep: s.rigid.append((bl.add(n, m, s._id()), j, g, n, m.arr()[0].mean(0)))
            if vines:
                W0 = robot.fk(robot.solve(robot.KNEEL)); 
                for v in vn:
                    v.anchor = (np.linalg.inv(W0[v.joint]) @ np.append(v.P0[0], 1))[:3]; v.o = bl.add(v.name, v.mesh(), s._id()); s.vines.append(v)
        s.flo = None
        if plants is not None: s.flo = bl.add("flora", plants, s._id()); s.fm = plants; s.fV, _ = plants.arr()
        s.W = None; s.rng = np.random.default_rng(77)

    def _id(s): s.k += 1; return s.k

    def add(s, name, m, W=np.eye(4)):
        o = bl.add(name, m, s._id()); bl.place(o, W); return o

    def camera(s, loc, look, lens=35, roll=0, shift=(0, 0)): bl.camera(loc, look, lens, roll, s.res, s.pct, shift)

    # motion ------------------------------------------------------------------------
    def pose(s, p):
        s.Wp = s.W; s.W = robot.fk(robot.solve(p))
        for o, j, g, n, c in s.rigid:
            if n in s.loose: continue
            bl.place(o, s.W[j])

    def release(s, names, v=(0, 0, 0), spin=1.6, push=.5):
        """let clumps go; they leave with the speed of the part they sat on"""
        for o, j, g, n, c in s.rigid:
            if n in names and n not in s.loose:
                T0 = s.W[j].copy(); cw = (T0 @ np.append(c, 1))[:3]
                vv = np.zeros(3) if s.Wp is None else ((cw - (s.Wp[j] @ np.append(c, 1))[:3]) * 12).clip(-3, 3)
                r = s.rng.normal(size=3); out = unit(cw - s.W["torso"][:3, 3]) * [1, 1, 0]
                b = Body(o, T0, vv * .5 + v + out * push + r * .25, s.rng.normal(size=3) * spin, cw); s.loose[n] = b; s.free.append(b)

    def crumble(s, n, where, r=(.04, .16), v=(0, 0, 0), jitter=.6, spread=.5):
        """clods of soil from around a point"""
        for _ in range(n):
            q = s.rng.uniform(*r) * s.rng.uniform(.5, 1.0); o = bl.add("clod", rock(s.rng, q), s._id()); c = np.asarray(where, float) + s.rng.normal(size=3) * spread
            T0 = np.eye(4); T0[:3, 3] = c; b = Body(o, T0, np.asarray(v, float) + s.rng.normal(size=3) * jitter, s.rng.normal(size=3) * 4, c); s.free.append(b)

    def step(s, dt, wind=(0, 0, 0), sub=2):
        """advance debris and vines"""
        for _ in range(sub):
            h = dt / sub
            for b in s.free:
                if b.live: b.step(h, s.floor)
            for v in s.vines:
                a = v.P + (v.P - v.Pv) * (1 - 1.7 * h) ; a[:, 2] -= G * h * h
                k = np.linspace(0, 1, len(a))[:, None]; a += np.asarray(wind, float) * h * h * k
                v.Pv = v.P.copy()
                for _ in range(10):
                    if v.cut is None: a[0] = (s.W[v.joint] @ np.append(v.anchor, 1))[:3]
                    d = a[1:] - a[:-1]; L = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; e = d * (1 - v.seg[:, None] / L) * .5
                    a[:-1] += e; a[1:] -= e
                if v.cut is None: a[0] = (s.W[v.joint] @ np.append(v.anchor, 1))[:3]
                v.P = a
        s.t += dt

    def settle(s, n=40):
        for _ in range(n): s.step(1 / 24)
        for v in s.vines: v.Pv = v.P.copy()

    def cut_vines(s, names):
        for v in s.vines:
            if v.name in names: v.cut = s.t

    def sway(s, t, amp=.05, wave=.9, blast=None):
        """wind through the ground plants: a travelling wave, more at the tips"""
        if s.flo is None: return
        V = s.fV.copy(); h = np.clip(V[:, 2] + .05, 0, 2.0) ** 1.4
        ph = V[:, 0] * wave + V[:, 1] * .4 - t * 2.4
        d = np.stack([np.sin(ph) + .45 * np.sin(ph * 2.3 + 1.1), .35 * np.cos(ph * 1.4), -.15 * np.abs(np.sin(ph))], 1) * amp
        if blast is not None:
            c, k = blast; o = V[:, :2] - np.asarray(c)[:2]; r = np.linalg.norm(o, axis=1, keepdims=True) + 1e-6
            q = k * (1 + .35 * np.sin(V[:, :1] * 5 + t * 31)); d[:, :2] += o / r * q; d[:, 2] -= .55 * q[:, 0]
        bl.move(s.flo, V + d * h[:, None])

    # drawing -----------------------------------------------------------------------
    def draw(s, path, scene, boil=0, keep_passes=False):
        for v in s.vines:
            m = v.mesh(); V, sn = m.arr(); bl.move(v.o, V, sn)
        for b in s.free:
            b.o.hide_render = not b.live; b.live and bl.place(b.o, b.T)
        bl.sun(scene["sun"]); tmp = f"{path}.exr"; os.makedirs(os.path.dirname(path), exist_ok=True)
        d = bl.load(bl.render(tmp)); os.remove(tmp)
        C, A, x = cel.cel(d, scene, s.pct / 100, boil); c, a = cel.down(C, A, s.res)
        out = np.dstack([c[..., ::-1], a * 255]).clip(0, 255).astype(np.uint8)
        cv2.imwrite(f"{path}.png", out, [cv2.IMWRITE_PNG_COMPRESSION, 2])
        g = x.get("glow")
        if g is not None and g.max() > 0:
            cv2.imwrite(f"{path}_g.png", (cv2.resize(g, s.res, interpolation=cv2.INTER_AREA) * 255).clip(0, 255).astype(np.uint8))
        return (d, C, A, x) if keep_passes else None
