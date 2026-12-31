"""Everything that grew on the robot while it knelt.

Items are (name, joint, M, group): group "stay" survives the flight, "shed"
falls off in clumps, "tree" breaks away as one piece. Geometry is stored in
joint space, placed from the kneeling pose.
"""
import numpy as np, math
from geo import *
from geo import _vn
import robot
from numba import njit, prange


def leafcards(B, D, N, L, W, cls, rnd, sn, fold=.12, bend=.18):
    """leaf shapes: B base, D direction, N face normal, all (n,3)"""
    n = len(B); D = unit(D); S = unit(np.cross(D, N)); N = unit(np.cross(S, D))
    L = np.broadcast_to(L, (n,))[:, None]; W = np.broadcast_to(W, (n,))[:, None]
    p = lambda t, s, h: B + D * L * t + S * W * s + N * L * h
    V = np.stack([p(0, 0, 0), p(.32, -.46, fold * .5), p(.32, .46, fold * .5), p(.68, -.38, -bend * .3 + fold * .4),
                  p(.68, .38, -bend * .3 + fold * .4), p(1, 0, -bend)], 1).reshape(-1, 3)
    o = np.arange(n)[:, None] * 6
    t = np.concatenate([o + [[0, 2, 1]], o + [[3, 4, 5]]]); q = o + [[1, 2, 4, 3]]
    r = np.broadcast_to(rnd, (n,))
    m = M(); m.V.append(V); m.sn.append(np.repeat(unit(np.broadcast_to(sn, (n, 3))), 6, 0))
    m.ed.append(np.full(n * 6, 9.)); m.up.append(np.zeros(n * 6)); m.n = n * 6
    c = np.broadcast_to(cls, (n,)).astype(float)
    m.Q.append((q, c.copy(), np.zeros(n), r.copy())); m.T3.append((t, np.tile(c, 2), np.zeros(2 * n), np.tile(r, 2)))
    return m


def blades(B, D, side, L, W, droop, cls, rnd, sn, k=4):
    """grass: tapered strips that bow under their own weight"""
    n = len(B); D = unit(D); side = unit(side)
    L = np.broadcast_to(L, (n,))[:, None]; W = np.broadcast_to(W, (n,))[:, None]; droop = np.broadcast_to(droop, (n,))[:, None]
    out = unit(D * [1, 1, 0] + 1e-6)
    V = []
    for i in range(k + 1):
        t = i / k
        P = B + D * L * t + (out * .55 - [0, 0, 1]) * L * droop * t * t
        w = W * (1 - t) ** .7 * .5
        V += [P - side * w, P + side * w]
    V = np.stack(V, 1).reshape(-1, 3); q = 2 * (k + 1)
    o = np.arange(n)[:, None] * q
    Q = np.concatenate([o + [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2]] for i in range(k)])
    m = M(); m.V.append(V); m.sn.append(np.repeat(unit(np.broadcast_to(sn, (n, 3))), q, 0))
    m.ed.append(np.full(n * q, 9.)); m.up.append(np.zeros(n * q)); m.n = n * q
    r = np.broadcast_to(rnd, (n,))
    m.Q.append((Q, np.full(n * k, float(cls)), np.zeros(n * k), np.tile(r, k)))
    return m


def sample(V, q, t, n, rng):
    """area-weighted points on a mesh: positions, normals"""
    tri = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]], t]) if len(t) else np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    a, b, c = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
    cr = np.cross(b - a, c - a); ar = np.linalg.norm(cr, axis=1)
    i = rng.choice(len(tri), n, p=ar / ar.sum())
    u, v = rng.random(n), rng.random(n); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    return a[i] + (b - a)[i] * u[:, None] + (c - a)[i] * v[:, None], unit(cr[i]), ar.sum() / 2


@njit(cache=True)
def mossfn(P, oid):
    r = np.empty(len(P))
    for i in range(len(P)):
        X, Y, Z = P[i, 0] + oid * 3.17, P[i, 1] - oid * 1.73, P[i, 2] + oid * .91
        r[i] = (_vn(X * 1.2, Y * 1.2, Z * 1.2, 61) * .5 + _vn(X * 3.7, Y * 3.7, Z * 3.7, 62) * .3 + _vn(X * 11., Y * 11., Z * 11., 63) * .2)
    return r


STAY = ("hat", "shL", "shR", "torso")


def rnddir(rng, n, z=0.0):
    a = rng.random(n) * 2 * np.pi
    return np.stack([np.cos(a), np.sin(a), np.full(n, z)], 1)


def tufts(P, N, rng, size=.10, per=5, cls=MOSS, lush=1.0):
    """little rosettes of moss leaves"""
    n = len(P); P = np.repeat(P, per, 0); N = np.repeat(N, per, 0); m = n * per
    D = unit(N * .55 + rnddir(rng, m, .25) * rng.uniform(.5, 1.1, (m, 1)))
    L = size * rng.uniform(.6, 1.35, m) * lush
    r = np.clip(np.repeat(rng.random(n), per) * .55 + rng.random(m) * .45, 0, .999)
    return leafcards(P - N * .01 + rnddir(rng, m) * size * .25, D, N + rnddir(rng, m) * .3, L, L * rng.uniform(.42, .7, m), cls, r,
                     unit(N + rnddir(rng, m) * .35))


FACE = np.array([-.62, -.74, .26])       # the side the camera is on


def flowers(P, U, rng, h=(.12, .34), r=.062, cls=FLW, petals=5):
    """small star flowers on thin stems, U is up"""
    n = len(P); H = rng.uniform(*h, n)[:, None]
    lean = rnddir(rng, n) * rng.uniform(.05, .35, (n, 1))
    top = P + (U + lean) * H
    m = blades(P, U + lean, unit(np.cross(U + lean, rnddir(rng, n))), H[:, 0], .016, .02, STEM, rng.random(n) * .5 + .3, U, k=3)
    F = unit(U * .38 + FACE * .85 + rnddir(rng, n) * .5)        # flower facing
    A = unit(np.cross(F, rnddir(rng, n))); Bq = np.cross(F, A)
    ph = rng.random(n) * 6.28; sz = r * rng.uniform(.75, 1.2, n)
    for k in range(petals):
        a = ph + 2 * np.pi * k / petals
        D = A * np.cos(a)[:, None] + Bq * np.sin(a)[:, None]
        m.join(leafcards(top, unit(D + F * .18), F, sz, sz * .86, cls, rng.random(n), F, fold=.05, bend=.10))
    m.join(leafcards(top + F * sz[:, None] * .10 - A * sz[:, None] * .22, A, F, sz * .44, sz * .5, FLY, rng.random(n), F, 0, 0))
    # a pair of leaves low on the stem
    for s in (1, -1):
        d = unit(rnddir(rng, n) * s + U * .5)
        m.join(leafcards(P + (U + lean) * H * .25, d, U, sz * 1.5, sz * .7, LEAF, rng.random(n), U))
    return m


def fern(P, U, rng, L=.9, fronds=7, cls=LEAF):
    m = M(); a0 = rng.random() * 6.28
    for i in range(fronds):
        a = a0 + 6.28 * i / fronds + rng.normal() * .25; l = L * rng.uniform(.65, 1.1)
        out = np.array([math.cos(a), math.sin(a), 0]); k = 15
        t = np.linspace(0, 1, k)[:, None]
        C = P + (out * .85 * t + U * (1.05 * t - 1.15 * t ** 2.1)) * l
        tg = unit(np.gradient(C, axis=0)); sd = unit(np.cross(tg, U)); nr = unit(np.cross(sd, tg))
        r = rng.random()
        m.join(tube(C, np.linspace(.013, .004, k) * L / .9, STEM, 0, 5, rnd=.3))
        w = np.sin(np.clip(t[:, 0] * 1.08 + .10, 0, 1) * np.pi) ** .8 * .30 * l
        for s in (1, -1):
            m.join(leafcards(C[1:-1], unit(sd[1:-1] * s + tg[1:-1] * .55 - nr[1:-1] * .12), nr[1:-1], w[1:-1], .072 * l, cls,
                             np.clip(r + rng.normal(size=k - 2) * .08 + .1 * s, 0, .99), unit(nr[1:-1] + sd[1:-1] * s * .3), bend=.25))
    return m


class Vine:
    """hanging creeper: a chain of nodes that can be simulated, plus its leaves.
    The first `pin` nodes stay fixed to the armour so it grows out of the moss."""
    def __init__(s, P, rng, r=.022, leaf=.12, joint=None, name="vine", pin=1):
        s.P0 = np.asarray(P, float); s.P = s.P0.copy(); s.Pv = s.P0.copy(); s.r, s.leaf, s.joint, s.name, s.pin = r, leaf, joint, name, pin
        s.seg = np.linalg.norm(np.diff(s.P0, axis=0), axis=1)
        L = s.seg.sum(); n = max(4, int(L / (leaf * .50)))
        s.t = np.sort(rng.random(n)) * .97 + .03; s.sd = np.where(np.arange(n) % 2, 1, -1) * rng.uniform(.7, 1.3, n)
        s.lr = np.clip(rng.random(n) * .7 + .3 * s.t, 0, .99); s.ls = rng.uniform(.65, 1.35, n) * leaf * (1.2 - .55 * s.t); s.ja = rng.normal(size=(n, 3)) * .35
        s.ph = rng.random(6) * 6.28; s.am = rng.uniform(.6, 1.3); s.cut = None

    def mesh(s):
        k = len(s.P); u = np.linspace(0, 1, k); uu = np.linspace(0, 1, k * 4)
        C = np.stack([np.interp(uu, u, s.P[:, i]) for i in range(3)], 1)
        for _ in range(3): C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4
        # the wander of a stem that grew toward light, kept while it swings
        l = uu * s.seg.sum(); w = np.clip((uu - s.pin / k) * 5, 0, 1) * s.am
        tg = unit(np.gradient(C, axis=0)); e1 = unit(np.cross(tg, [.6, -.8, .05])); e2 = np.cross(tg, e1); p = s.ph
        C = C + e1 * (w * (.050 * np.sin(l * 5.1 + p[0]) + .026 * np.sin(l * 11.7 + p[1])))[:, None] + e2 * (w * (.040 * np.sin(l * 4.3 + p[2]) + .02 * np.sin(l * 9.1 + p[3])))[:, None]
        m = tube(C, np.linspace(s.r, s.r * .35, len(C)), STEM, 0, 6, rnd=.35)
        B = np.stack([np.interp(s.t, uu, C[:, i]) for i in range(3)], 1)
        tg = unit(np.stack([np.interp(s.t, uu, np.gradient(C[:, i])) for i in range(3)], 1))
        side = unit(np.cross(tg, [0.35, 1, 0.2]) + 1e-6)
        D = unit(side * s.sd[:, None] * .9 + tg * .35 + [0, 0, -.35] + s.ja * .5)
        N = unit(np.cross(D, tg) * s.sd[:, None] + [0, -.4, .55] + s.ja)
        m.join(leafcards(B, D, N, s.ls, s.ls * .78, LEAF, s.lr, unit(N + [0, 0, .5]), bend=.22))
        return m


def tree(base, up, rng, H=4.6, spread=2.3, leaves=5200, lean=(-.55, .35), r0=.42, big=1.0):
    """gnarled old tree. returns trunk/branches mesh and crown mesh"""
    k = 16; t = np.linspace(0, 1, k)
    c = np.stack([base[0] + lean[0] * H * t ** 1.5 + .22 * np.sin(t * 5.2 + 1), base[1] + lean[1] * H * t ** 1.4 + .16 * np.sin(t * 4.1),
                  base[2] + H * t * .82], 1)
    wood = tube(c, r0 * (1 - .72 * t) * (1 + .12 * np.sin(t * 19)) * (1 + 1.0 * np.exp(-t * 15)), BARK, 1, 26, wob=.10)
    tips = []
    for i in range(11):
        j = int(5 + i * .9); a = i * 2.4 + rng.normal() * .3; L = spread * rng.uniform(.65, 1.15) * (1.15 - .4 * i / 11)
        d = np.array([math.cos(a), math.sin(a), rng.uniform(.25, .75)]); u = np.linspace(0, 1, 9)[:, None]
        b = c[min(j, k - 1)] + d * L * u + np.array([0, 0, 1]) * L * .28 * u ** 2 + nvec(d * L * u + i, 1.3, 7) * .22 * u
        wood.join(tube(b, r0 * .34 * (1 - .8 * u[:, 0]), BARK, 2 + i, 10, wob=.04))
        tips += [b[-1], b[5]]
        for q in range(2):
            a2 = a + rng.normal() * 1.0; d2 = np.array([math.cos(a2), math.sin(a2), rng.uniform(.1, .8)])
            b2 = b[4 + q * 2] + d2 * L * .5 * u; wood.join(tube(b2, r0 * .15 * (1 - .8 * u[:, 0]), BARK, 20 + i, 8)); tips.append(b2[-1])
    tips = np.array(tips); crown = M(); per = int(leaves / big ** 1.6) // len(tips)
    for q in tips:
        R = spread * rng.uniform(.26, .42); n = per; off = rng.random(3) * 40
        lump = lambda d: 1 + nvec(d + off, 1.5, 9)[:, :1] * .7
        # a dark heart so the crown reads as a mass, not as loose leaves
        b = sphere(1.0, LEAF, 0, 26, 40); V, sn = b.arr()
        b.V = [q + V * lump(V) * R * [1.02, 1.02, .60]]; b.sn = [unit(V)]; b.ed = [np.full(len(V), 5.0)]; crown.join(b)
        d = unit(rng.normal(size=(n, 3)) + [0, 0, .15]); rr = np.where(rng.random(n) < .8, rng.uniform(.93, 1.12, n), rng.uniform(1.1, 1.3, n))
        P = q + d * lump(d) * rr[:, None] * R * [1.05, 1.05, .64]
        form = unit(d * [1, 1, 1.3] + [0, 0, .25])
        s = rng.uniform(.10, .19, n) * big; cl = fbm(P, 2.6, 1, 14)
        crown.join(leafcards(P, unit(d * .55 + rnddir(rng, n, -.35)), unit(form + rng.normal(size=(n, 3)) * .35), s, s * .62, LEAF,
                             np.clip(.12 + .75 * cl + .25 * (d[:, 2] * .5) + rng.normal(size=n) * .10, 0, .99), form))
    return wood, crown


def roots(V, q, t, base, ends, rng, r=.15):
    """roots that creep over the surface from base toward each end point"""
    import bpy; from mathutils.bvhtree import BVHTree
    bv = BVHTree.FromPolygons(V.tolist(), q.tolist() + t.tolist()); m = M()
    for i, (e, rr) in enumerate(ends):
        k = 34; u = np.linspace(0, 1, k); e = np.asarray(e, float)
        path = base + (e - base) * u[:, None] + nvec(np.stack([u * 3, u * 0 + i * 3.1, u * 0], 1), 1.6, 40 + i) * .42 * np.sin(u * np.pi)[:, None]
        R = r * rr * (1 - .80 * u) * (1 + .16 * np.sin(u * 23 + i))
        for j in range(k):
            co, no, _, dist = bv.find_nearest(path[j].tolist())
            if co is None: continue
            co, no = np.array(co), np.array(no)
            if u[j] > .06: path[j] = co + no * R[j] * .35
        for _ in range(3): path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
        m.join(tube(path, R, BARK, 40 + i, 12, wob=.03))
    return m


def build(parts, seed=5, density=1.0, fine=1.0, only=None, trees=True):
    """parts: robot.parts(). returns items, vines"""
    rng = np.random.default_rng(seed); W = robot.fk(robot.solve(robot.KNEEL)); out, vines = [], []; fs = min(fine, 1.25)
    allV, allQ, allT, n0 = [], [], [], 0
    for i, (name, j, m) in enumerate(parts):
        V, _ = m.arr(); q, t, c, p, _ = m.faces(); oid = robot.oid(i, name)
        w = W[j]; Vw = V @ w[:3, :3].T + w[:3, 3]
        allV.append(Vw); allQ.append(q + n0); allT.append(t + n0); n0 += len(V)
        if name.startswith(("lid", "neck", "be")) or (only and name not in only): continue
        P, N, area = sample(V, q, t, int(1500 * density * max(1, np.linalg.norm(np.ptp(V, axis=0)) ** 2) / fine ** 1.4), rng)
        Nw = N @ w[:3, :3].T; Pw = P @ w[:3, :3].T + w[:3, 3]
        up = Nw[:, 2] * .5 + .5
        g = mossfn(P, oid) + .42 * (up - .5)
        lim = .645
        ok = (g > lim) & (up > .52)
        if name in ("head", "hat"): ok &= P[:, 2] > .98 * robot.HS + .10          # hat only, the face stays clear
        if name == "torso": ok &= ~((np.hypot(P[:, 0], P[:, 2] - 1.82) < 1.15) & (P[:, 1] < -1))
        P, N, Nw, Pw, g = P[ok], N[ok], Nw[ok], Pw[ok], g[ok]
        if len(P) < 6: continue
        inv = w[:3, :3].T
        U = unit(Nw * .6 + [0, 0, .8])                                   # growth direction in world
        gj = lambda v: v @ w[:3, :3]                                     # world vector -> joint
        thick = np.clip((g - lim) / .12, 0, 1)
        clump = np.floor(fbm(P + oid * 3.1, 1.15, 1, 91) * 9).astype(int)
        for cl in np.unique(clump):
            k = clump == cl
            grp = "stay" if (name in STAY and cl % 3 == 0) or cl % 4 == 1 else "shed"
            Pk, Uk, Nk, tk = P[k], gj(U[k]), N[k], thick[k]
            mm = tufts(Pk + Nk * (.02 + .07 * tk[:, None]), unit(Nk + Uk), rng, .085 * fine, 5, MOSS)
            s = rng.random(k.sum())
            i1 = (s < .10) & (tk > .25)
            if i1.sum(): 
                a = i1.sum(); b = 6
                B = np.repeat(Pk[i1], b, 0) + rnddir(rng, a * b) * .05; D = unit(np.repeat(Uk[i1], b, 0) + rnddir(rng, a * b) * .55)
                mm.join(blades(B, D, np.cross(D, rnddir(rng, a * b, .3)), rng.uniform(.14, .42, a * b) * fs, .024 * fs, rng.uniform(.05, .35, a * b), LEAF, rng.random(a * b), np.repeat(Uk[i1], b, 0)))
            i2 = (s > .965) & (tk > .15)
            if i2.sum(): mm.join(flowers(Pk[i2], Uk[i2], rng, (.12 * fs, .34 * fs), .062 * fs))
            i3 = (s > .955) & (s < .965)
            if i3.sum(): mm.join(flowers(Pk[i3], Uk[i3], rng, (.10 * fs, .22 * fs), .045 * fs, FLY, 5))
            i4 = (s > .28) & (s < .29) & (tk > .3)
            for z in np.flatnonzero(i4)[:3]: mm.join(fern(Pk[z], Uk[z], rng, rng.uniform(.35, .75) * fs ** .5, 6))
            out.append((f"{name}_g{cl}", j, mm, grp))
    V, Q, T_ = np.concatenate(allV), np.concatenate(allQ), np.concatenate(allT)
    # creepers
    def hang(j, p, L, seed, sway=.18, n=None, rise=.14):
        r = np.random.default_rng(seed); p = np.array(p, float); c = np.array([0, 0, p[2]]) if j != "torso" else np.array([p[0], 0, p[2]])
        o = unit(p - c); w = W[j]; q = [p - o * .34 + [0, 0, rise], p - o * .14 + [0, 0, rise * 1.25], p + [0, 0, rise * .55], p + o * .05]
        q = np.array([(w @ np.append(v, 1))[:3] for v in q]); n = n or max(7, int(L / .15)); u = np.linspace(0, 1, n)[1:, None]
        path = q[-1] + np.array([0, 0, -1]) * L * u + nvec(np.concatenate([u * 2.2, u * 0 + seed, u * 0], 1), 1.4, seed) * sway * u ** .6 * [1, 1, .2]
        vines.append(Vine(np.concatenate([q, path]), r, r.uniform(.011, .017), r.uniform(.11, .17), j, f"v{seed}", 4))
    HB = 1.80
    for i, (a, L) in enumerate(((-152, 1.3), (-128, 2.1), (-104, 1.0), (-84, 1.7), (-70, .7), (62, .8), (96, 1.6), (130, 1.2), (160, 1.8), (182, 1.5))):
        hang("head", (HB * math.sin(math.radians(a)), -HB * math.cos(math.radians(a)), .93), L, 100 + i)
    for i, (a, L) in enumerate(((-150, 1.2), (-120, 2.0), (-92, 1.4), (-60, 1.0), (-28, 1.6), (150, 1.7))):
        c = W["shR"]; q = (robot.T(-.28 * robot.SS, 0, -.30 * robot.SS, ry=-27) @ np.array([1.3 * math.sin(math.radians(a)), -1.3 * math.cos(math.radians(a)), 0, 1]))[:3]
        hang("shR", q, L, 120 + i)
    for i, (a, L) in enumerate(((60, 1.3), (95, 1.8), (130, 1.1), (-40, .9))):
        q = (robot.T(.28 * robot.SS, 0, -.30 * robot.SS, ry=27) @ np.array([1.3 * math.sin(math.radians(a)), -1.3 * math.cos(math.radians(a)), 0, 1]))[:3]
        hang("shL", q, L, 140 + i)
    for i, (x, z, L) in enumerate(((-.78, 2.55, 1.5), (-.42, 2.83, 1.1), (.10, 2.92, .8), (.62, 2.72, 1.7))):
        hang("torso", (x, -1.93, z), L, 160 + i, .10)
    for i, (a, L) in enumerate(((-70, .9), (30, .7), (110, 1.1))):
        hang("faR", (.93 * math.sin(math.radians(a)), -.9 * math.cos(math.radians(a)), -.75), L, 180 + i)
    for i, (a, L) in enumerate(((-60, 1.0), (10, .8), (70, 1.2))):
        hang("faL", (.93 * math.sin(math.radians(a)), -.9 * math.cos(math.radians(a)), -1.3), L, 190 + i)
    if not trees: return out, vines
    # the old tree: grew behind its right shoulder, roots over the bowl and down the chest
    Wt = W["torso"]; base = (Wt @ np.array([-1.30, 1.55, 3.05, 1]))[:3]
    wood, crown = tree(base, None, rng, big=1 + .35 * (fine - 1))
    sh, el, ws = W["shR"][:3, 3], W["faR"][:3, 3], (Wt @ np.array([-1.3, -1.7, 1.2, 1]))[:3]
    rt = roots(V, Q, T_, base, [(sh + [-.7, -1.0, .2], 1.0), (sh + [-1.3, .3, -.3], .9), (el + [-.2, -.5, .4], .8), (ws, .85),
                                ((Wt @ np.array([.4, -1.4, 3.4, 1]))[:3], .7), ((Wt @ np.array([-1.7, 1.2, .2, 1]))[:3], 1.0),
                                ((Wt @ np.array([.3, 2.0, .4, 1]))[:3], .9)], rng)
    iw = np.linalg.inv(Wt)
    out += [("tree_wood", "torso", M().join(wood, iw), "tree"), ("tree_crown", "torso", M().join(crown, iw), "tree"),
            ("tree_roots", "torso", M().join(rt, iw), "tree")]
    # a sapling on the hat, this one it keeps
    Wh = W["head"]; hb = (Wh @ np.array([.55, .35, 1.78, 1]))[:3]
    sw, sc = tree(hb, None, np.random.default_rng(3), H=.95, spread=.42, leaves=700, lean=(.12, .2), r0=.05)
    ih = np.linalg.inv(Wh)
    sc.V = [hb + (v - hb) * 1.0 for v in sc.V]
    out += [("sap_wood", "head", M().join(sw, ih), "stay"), ("sap_crown", "head", M().join(sc, ih), "stay")]
    return out, vines
