"""The set: robot, overgrowth, vines, ground plants, debris. Draws one cel at a time.

Time is in seconds. Drawings are exposed on twos and threes by the cut scripts;
physics runs at 24 fps between them so weight and overlap stay true.
"""
import numpy as np, math, cv2, os, time
import bl, robot, growth, cel
from geo import *
from geo import grid_faces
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
        if k in q: q[k] = tuple(np.array(q[k]) + r.normal(size=3) * amp * (.5 if k in ("torso", "head", "neck", "bells") else .022))          # angles in degrees, places in units of 2 m
    return q


# ground plants ---------------------------------------------------------------------
def flora(spots, seed=1, lush=1.0, fs=1.0):
    """cel plants round the contact points. spots: (x, y, radius, amount)"""
    rng = np.random.default_rng(seed); m = M(); up = np.array([0, 0, 1.0])
    for x, y, r, k in spots:
        n = int(260 * k * r * lush / fs ** 1.4); a = rng.random(n) * 6.283; q = r * np.sqrt(rng.random(n)) * 1.05
        P = np.stack([x + np.cos(a) * q, y + np.sin(a) * q, np.full(n, -.04)], 1); U = np.tile(up, (n, 1))
        P[:, 2] += .10 * np.clip(1 - q / r, 0, 1) + .05 * (fbm(P, 1.3, 2, 3) - .5)
        m.join(tufts(P, U, rng, .13 * fs, 5, MOSS))
        i = rng.random(n) < .45; b = 5; c = i.sum()
        B = np.repeat(P[i], b, 0) + rnddir(rng, c * b) * .07 * fs; D = unit(np.tile(up, (c * b, 1)) + rnddir(rng, c * b) * rng.uniform(.1, .75, (c * b, 1)))
        m.join(blades(B, D, np.cross(D, rnddir(rng, c * b, .2)), rng.uniform(.25, .75, c * b) * fs, .034 * fs, rng.uniform(.08, .45, c * b), LEAF, rng.random(c * b), up))
        i = rng.random(n) < .035
        if i.sum(): m.join(flowers(P[i], U[i], rng, (.25 * fs, .55 * fs), .075 * fs))
        i = np.flatnonzero(rng.random(n) < .012 * lush)
        for z in i[:14]: m.join(fern(P[z], up, rng, rng.uniform(.7, 1.35) * fs, 7))
    return m


def turf(x0, y0, x1, y1, step=.12, bump=.16, seed=2, hills=()):
    """mossy ground sheet. hills: (x, y, r, h) humps of earth"""
    X, Y = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step), indexing="ij"); r, c = X.shape
    P = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1); z = (fbm(P, .55, 3, seed) - .5) * bump * 2.2 - .07
    for x, y, q, h in hills: z += h * np.exp(-((P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2) / q ** 2)
    P[:, 2] = z; G = P.reshape(r, c, 3); n = unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)).reshape(-1, 3))
    F = np.array(grid_faces(r, c, wrap=False)); m = M(); m.add(P, F, MOSS, 0, unit(n + [0, 0, .4]), .30, np.full(len(P), 5.0)); m.z = z.reshape(r, c); m.g = (x0, y0, step)
    return m


def gobo(L, at_, u0=-22, soft=3.2, n=620, seed=4, size=(.25, .62)):
    """leaves between the sun and the subject: solid for u < 0, thinning out over `soft`. L: light travel direction"""
    d = unit(np.asarray(L, float)); u = unit(np.cross(d, [0, 0, 1.0])); v = np.cross(u, d); g = np.random.default_rng(seed); o = np.asarray(at_, float) - d * 14
    m = M(); m.add(np.array([o + u * a + v * b for a, b in ((u0, -14), (0, -14), (0, 14), (u0, 14))]), [(0, 1, 2, 3)], DARK, 0, np.tile(-d, (4, 1)))
    a = soft * g.random(n) ** 1.7; b = g.uniform(-9, 9, n); s = g.uniform(*size, n); f = unit(u[None] * g.normal(size=(n, 1)) + v[None] * g.normal(size=(n, 1)))
    m.join(leafcards(o + u * a[:, None] + v * b[:, None] - f * s[:, None] * .5, f, np.tile(-d, (n, 1)) + rnddir(g, n) * .3, s, s * .62, DARK, .5, -d)); m.u = u; return m


def twigs(L, at_, n=30, seed=4, reach=(1.0, 3.6), leaf=(.26, .44), span=6.5, u0=-22):
    """shade of real branches: solid for u < 0, and leafy twigs that reach out of it into the light"""
    d = unit(np.asarray(L, float)); u = unit(np.cross(d, [0, 0, 1.0])); v = np.cross(u, d); g = np.random.default_rng(seed); o = np.asarray(at_, float) - d * 14; at2 = lambda a, b: o + u * np.asarray(a)[..., None] + v * np.asarray(b)[..., None]
    m = M(); m.add(np.array([o + u * a + v * b for a, b in ((u0, -14), (0, -14), (0, 14), (u0, 14))]), [(0, 1, 2, 3)], DARK, 0, np.tile(-d, (4, 1))); B, D, S = [], [], []
    def twig(a, b, an, cv, ln, big):
        k = max(3, int(ln / .06)); s = np.linspace(0, ln, k); q = an + cv * s; A, C = a + np.cumsum(np.cos(q)) * ln / k, b + np.cumsum(np.sin(q)) * ln / k; w = .030 * (1 - .75 * s / ln); P = at2(A, C); nn = u[None] * -np.sin(q)[:, None] + v[None] * np.cos(q)[:, None]
        m.add(np.concatenate([P - nn * w[:, None], P + nn * w[:, None]]), [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)], DARK, 0, np.tile(-d, (2 * k, 1)))
        for j, x in enumerate(np.arange(.16, ln, .155)):
            i = min(int(x / ln * k), k - 1); an2 = q[i] + (1 if j % 2 else -1) * g.uniform(.55, 1.05); B.append(P[i]); D.append(u * math.cos(an2) + v * math.sin(an2)); S.append(g.uniform(*leaf) * big * (1 - .35 * x / ln))
        B.append(P[-1]); D.append(u * math.cos(q[-1]) + v * math.sin(q[-1])); S.append(leaf[1] * .8 * big); return A, C, q
    for b in np.linspace(-span, span, n) + g.normal(size=n) * span / n * .9:
        ln = g.uniform(*reach) * (1 if g.random() < .62 else .45); A, C, q = twig(-.25, b, g.normal() * .34 - .12, g.normal() * .16 - .06, ln, 1.0)
        for sd in (-1, 1):
            if ln > 1.6 and g.random() < .7: i = int(len(A) * g.uniform(.25, .6)); twig(A[i], C[i], q[i] + sd * g.uniform(.5, .9), -sd * .25, ln * g.uniform(.25, .45), .85)
    # a ragged edge of single leaves
    k = 260; B += list(at2(g.uniform(-.2, .22, k), g.uniform(-9, 9, k))); an = g.uniform(-1.2, 1.2, k); D += list(u[None] * np.cos(an)[:, None] + v[None] * np.sin(an)[:, None]); S += list(g.uniform(*leaf, k)); B, D, S = np.array(B), np.array(D), np.array(S)
    m.join(leafcards(B, D, np.tile(-d, (len(B), 1)) + rnddir(g, len(B)) * .22, S, S * .46, DARK, .5, -d)); m.u = u; return m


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
        for i, (n, j, m) in enumerate(s.parts): s.rigid.append((bl.add(n, m, robot.oid(i, n)), j, "body", n, np.zeros(3)))
        if grown:
            it, vn = growth.build(s.parts, seed, density, fine, only, trees)
            for n, j, m, g in it:
                if g in keep: s.rigid.append((bl.add(n, m, s._id()), j, g, n, m.arr()[0].mean(0)))
            if vines:
                W0 = robot.fk(robot.solve(robot.KNEEL)); 
                for v in vn:
                    v.anchor = np.concatenate([v.P0[:v.pin], np.ones((v.pin, 1))], 1) @ np.linalg.inv(W0[v.joint])[:3].T; v.o = bl.add(v.name, v.mesh(), s._id()); s.vines.append(v)
        for n, j, m in s.parts:
            if n == "hat": bl.move(s.obj("hat"), robot.torn(m))
        s.flo = None
        if plants is not None: s.flo = bl.add("flora", plants, s._id()); s.fm = plants; s.fV, _ = plants.arr()
        s.W = None; s.rng = np.random.default_rng(77); s.cr = None
        s.leafy = [(o, j, *next(m.arr() for q, _, m, _ in it if q == n), len(n)) for o, j, g, n, _ in s.rigid if n.endswith("crown")] if grown else []

    def _id(s): s.k += 1; return s.k

    def add(s, name, m, W=np.eye(4)):
        o = bl.add(name, m, s._id()); bl.place(o, W); return o

    def rustle(s, t, amp=.05, T=3.0):
        """wind in the crowns, repeats every T seconds"""
        w = 2 * math.pi / T
        for o, j, V, sn, k in s.leafy:
            p = V @ np.array([[1.1, .7, 0], [.4, 1.3, .3], [.2, .5, 1.0]]); a = amp * (1.0 if k > 9 else .35)
            d = np.stack([np.sin(w * t + p[:, 0] * 1.2) + .4 * np.sin(2 * w * t + p[:, 1] * 3.1), .5 * np.sin(w * t + p[:, 1] * 1.4 + 1), .4 * np.sin(2 * w * t + p[:, 2] * 2.2)], 1)
            bl.move(o, V + d * a)

    def _hide(s, v): v.o.hide_render = True; return False

    def shed(s, prefix): return [n for o, j, g, n, c in s.rigid if g == "shed" and n.startswith(prefix)]

    def obj(s, name): return next(o for o, j, g, n, c in s.rigid if n == name)

    def solo(s, on=True):
        """hide the robot and everything on it, to draw another character alone"""
        for o, *_ in s.rigid: o.hide_render = on
        for v in s.vines: v.o.hide_render = on
        if s.flo: s.flo.hide_render = on

    def camera(s, loc, look, lens=35, roll=0, shift=(0, 0), crop=None):
        s.cr = crop; s.out = (crop[2], crop[3]) if crop else s.res; bl.camera(loc, look, lens, roll, s.res, s.pct, shift, crop)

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

    def fell(s, names, pivot, dirn, T=1.9, ang=112, slide=.55):
        """a tree tears loose and topples about its foot toward dirn; its foot drops away behind"""
        p = np.asarray(pivot, float); d = unit(np.asarray(dirn, float)); ax = np.cross([0, 0, 1.0], d)
        for o, j, g, n, c in s.rigid:
            if n in names and n not in s.loose:
                s.loose[n] = True; T0 = s.W[j].copy()
                s.falls = getattr(s, "falls", []) + [(o, T0, p, d, ax, s.t, T, math.radians(ang), slide)]

    def _falls(s):
        for o, T0, p, d, k, t0, T, ang, sl in getattr(s, "falls", []):
            u = max(0.0, (s.t - t0) / T); a = min(ang * u ** 2.3, ang); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
            Rm = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K; q = max(0.0, u - .35) * T; M_ = np.eye(4); M_[:3, :3] = Rm @ T0[:3, :3]
            M_[:3, 3] = p + Rm @ (T0[:3, 3] - p) + d * sl * q * 1.6 - np.array([0, 0, .5 * G * q * q]); bl.place(o, M_); o.hide_render = bool(M_[2, 3] < -14)

    def step(s, dt, wind=(0, 0, 0), sub=2):
        """advance debris and vines"""
        for _ in range(sub):
            h = dt / sub
            for b in s.free:
                if b.live: b.step(h, s.floor)
            for v in s.vines:
                a = v.P + (v.P - v.Pv) * (1 - 1.7 * h) ; a[:, 2] -= G * h * h
                k = np.linspace(0, 1, len(a))[:, None]; a += np.asarray(wind, float) * h * h * k
                v.Pv = v.P.copy(); w = s.W[v.joint]; pin = v.anchor @ w[:3, :3].T + w[:3, 3]
                for _ in range(10):
                    if v.cut is None: a[:v.pin] = pin
                    d = a[1:] - a[:-1]; L = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; e = d * (1 - v.seg[:, None] / L) * .5
                    a[:-1] += e; a[1:] -= e
                if v.cut is None: a[:v.pin] = pin
                v.P = a
        s.t += dt; s._falls()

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
        bl.sun(scene["sun"]); os.makedirs(os.path.dirname(path), exist_ok=True); d = bl.render()
        C, A, x = cel.cel(d, scene, s.pct / 100, boil); c, a = cel.down(C, A, s.out)
        out = np.dstack([c[..., ::-1], a * 255]).clip(0, 255).astype(np.uint8)
        cv2.imwrite(f"{path}.png", out, [cv2.IMWRITE_PNG_COMPRESSION, 2])
        if s.cr: open(f"{path}.crop", "w").write(" ".join(str(int(v)) for v in s.cr))
        g = x.get("glow")
        if g is not None and g.max() > 0:
            cv2.imwrite(f"{path}_g.png", (cv2.resize(g, s.out, interpolation=cv2.INTER_AREA) * 255).clip(0, 255).astype(np.uint8))
        return (d, C, A, x) if keep_passes else None
