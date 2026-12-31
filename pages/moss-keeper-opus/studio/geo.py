"""Small mesh toolkit for the robot: lathes, tubes, shells, noise.

Every face carries: cls (material class), pid (panel id, a change of panel id
draws an ink line), rnd (random per tuft). Every vertex carries sn, the
"drawing normal": the form a painter would shade, much simpler than the mesh.
"""
import numpy as np, math
from numba import njit, prange

# material classes -----------------------------------------------------------
PAINT, IRON, VERM, BRASS, BRONZE, DARK, LENS, LID, LAMP, BARK, MOSS, LEAF, \
    STEM, FLW, FLY, FLB, SOIL, INK, GROUND, UNDER = range(1, 21)


# noise ------------------------------------------------------------------------
@njit(cache=True, fastmath=True)
def _h(ix, iy, iz, s):
    n = (ix * 374761393 + iy * 668265263 + iz * 1274126177 + s * 974634777) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffffff) / 16777215.0


@njit(cache=True, fastmath=True)
def _vn(x, y, z, s):
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    ix, iy, iz = int(ix), int(iy), int(iz)
    u = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
    v = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    w = fz * fz * fz * (fz * (fz * 6 - 15) + 10)
    r = 0.0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                r += (_h(ix + a, iy + b, iz + c, s)
                      * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w))
    return r


@njit(cache=True, parallel=True, fastmath=True)
def fbm(P, freq, octv, seed):
    """P (N,3) -> value noise fbm, roughly 0..1, mean 0.5"""
    n = P.shape[0]
    out = np.empty(n, np.float32)
    for i in prange(n):
        a, f, t, m = 0.5, freq, 0.0, 0.0
        for o in range(octv):
            t += a * _vn(P[i, 0] * f + 17.3 * o, P[i, 1] * f - 9.1 * o, P[i, 2] * f + 4.7 * o, seed + o)
            m += a
            a *= 0.5
            f *= 2.03
        out[i] = t / m
    return out


def nvec(P, freq, seed):
    P = np.asarray(P, np.float64)
    return np.stack([fbm(P, freq, 2, seed + 31 * k) - .5 for k in range(3)], 1) * 2


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# mesh accumulator ---------------------------------------------------------------
class M:
    """tri and quad soup with per-face cls/pid/rnd and per-vertex sn, ed, up"""
    def __init__(s):
        s.V, s.sn, s.ed, s.up = [], [], [], []
        s.Q, s.T3 = [], []                 # (faces, cls, pid, rnd)
        s.n = 0

    def add(s, V, F, cls, pid=0, sn=None, rnd=0.0, ed=None, up=None):
        V = np.asarray(V, float).reshape(-1, 3)
        k = len(F)
        if k == 0: return s
        full = lambda a: np.broadcast_to(np.asarray(a, float), (k,)).copy()
        c, p, r = full(cls), full(pid), full(rnd)
        if isinstance(F, np.ndarray):
            F = F.astype(np.int64) + s.n
            (s.Q if F.shape[1] == 4 else s.T3).append((F, c, p, r))
        else:
            ln = np.array([len(f) for f in F])
            for n, L in ((4, s.Q), (3, s.T3)):
                i = np.flatnonzero(ln == n)
                if len(i): L.append((np.array([F[j] for j in i], np.int64) + s.n, c[i], p[i], r[i]))
        s.V.append(V)
        s.sn.append(unit(V - V.mean(0)) if sn is None else np.asarray(sn, float).reshape(-1, 3))
        s.ed.append(np.full(len(V), 9.0) if ed is None else np.asarray(ed, float))
        s.up.append(np.zeros(len(V)) if up is None else np.asarray(up, float))
        s.n += len(V)
        return s

    def join(s, o, T=None, pid0=0):
        V, sn = o.arr()
        if T is not None:
            R = T[:3, :3]
            V = V @ R.T + T[:3, 3]
            sn = unit(sn @ np.linalg.inv(R))
        base = s.n
        s.V.append(V); s.sn.append(sn); s.ed += o.ed; s.up += o.up; s.n += len(V)
        for L, K in ((s.Q, o.Q), (s.T3, o.T3)):
            for f, c, p, r in K: L.append((f + base, c, p + pid0, r))
        return s

    def scaled(s, x, y=None, z=None):
        return M().join(s, T(sx=x, sy=x if y is None else y, sz=x if z is None else z))

    def arr(s):
        return np.concatenate(s.V), np.concatenate(s.sn)

    def faces(s):
        """quads then tris, with attributes in the same order"""
        cat = lambda L, i, d: np.concatenate([q[i] for q in L]) if L else np.zeros(d)
        q, t = cat(s.Q, 0, (0, 4)).astype(np.int32), cat(s.T3, 0, (0, 3)).astype(np.int32)
        return q, t, *(np.concatenate([cat(s.Q, i, 0), cat(s.T3, i, 0)]) for i in (1, 2, 3))

    def wear(s):
        """distance from every vertex to the nearest seam, rim or material change"""
        from scipy.spatial import cKDTree
        V, _ = s.arr(); q, t, c, p, _ = s.faces()
        e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]], t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        nq, nt = len(q), len(t)
        fi = np.concatenate([np.tile(np.arange(nq), 4), np.tile(np.arange(nt) + nq, 3)])
        e = np.sort(e, 1); o = np.lexsort((e[:, 1], e[:, 0])); e, fi = e[o], fi[o]
        same = np.all(e[1:] == e[:-1], 1)
        i = np.flatnonzero(same)
        a, b = fi[i], fi[i + 1]
        P = V
        def fn(f):
            idx = np.where((f < nq)[:, None], q[np.minimum(f, max(nq - 1, 0))][:, :3] if nq else 0, 0)
            if nt: idx = np.where((f < nq)[:, None], idx, t[np.clip(f - nq, 0, nt - 1)])
            return unit(np.cross(P[idx[:, 1]] - P[idx[:, 0]], P[idx[:, 2]] - P[idx[:, 0]]))
        hot = (c[a] != c[b]) | (p[a] != p[b]) | (np.sum(fn(a) * fn(b), 1) < .72)
        single = np.ones(len(e), bool); single[i] = False; single[i + 1] = False
        ev = np.concatenate([e[i][hot], e[single]])
        if len(ev) == 0: s.ed = [np.full(len(V), 9.0)]; return s
        pts = np.concatenate([V[ev[:, 0]], V[ev[:, 1]], V[ev].mean(1)])
        s.ed = [cKDTree(pts).query(V, workers=-1)[0]]
        return s


# transforms ----------------------------------------------------------------------
def T(x=0, y=0, z=0, rx=0, ry=0, rz=0, s=1.0, sx=1, sy=1, sz=1):
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    m = np.eye(4)
    m[:3, :3] = Z @ Y @ X @ np.diag([s * sx, s * sy, s * sz])
    m[:3, 3] = (x, y, z)
    return m


def grid_faces(r, c, wrap=True):
    F = []
    for i in range(r - 1):
        for j in range(c if wrap else c - 1):
            k = (j + 1) % c
            F.append((i * c + j, i * c + k, (i + 1) * c + k, (i + 1) * c + j))
    return F


def spline(prof, per=5):
    """Catmull-Rom through profile points, keeps repeated points as corners."""
    P = np.asarray(prof, float)
    out = []
    n = len(P)
    for i in range(n - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        if np.allclose(p1, p2):
            continue
        if np.allclose(p0, p1): p0 = p1
        if np.allclose(p2, p3): p3 = p2
        for t in np.linspace(0, 1, per, endpoint=False):
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                             + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1])
    out = np.array(out); out[:, 0] = np.maximum(out[:, 0], 0)
    return out


def lathe(prof, segs=96, cls=PAINT, pid=0, per=4, smooth=True, flute=None, sy=1.0,
          wob=0.02, seed=0, k=0.65, proxy=None, drop=None, thick=None, under=None):
    """Surface of revolution round Z.
    cls, pid: value or f(r, z, ang) on face centres. drop: f(P) -> bool faces to remove.
    thick: turn the sheet into a shell. k: how far sn leans to the proxy ellipsoid."""
    p = spline(prof, per) if smooth else np.asarray(prof, float)
    a = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    R = np.repeat(p[:, :1], segs, 1); Z = np.repeat(p[:, 1:], segs, 1)
    A = np.repeat(a[None], len(p), 0)
    if flute: R = R * flute(A, Z)
    V = np.stack([R * np.sin(A), -R * np.cos(A) * sy, Z], -1).reshape(-1, 3)
    F = grid_faces(len(p), segs)
    V = V + nvec(V, 0.9, seed) * wob + nvec(V, 2.7, seed + 5) * wob * .35
    # geometric normals of the grid
    G = V.reshape(len(p), segs, 3)
    du = np.roll(G, -1, 1) - np.roll(G, 1, 1)
    dv = np.gradient(G, axis=0)
    ng = unit(np.cross(du, dv).reshape(-1, 3))
    c = V.mean(0)
    ext = np.maximum(np.ptp(V, axis=0) / 2, 1e-3) if proxy is None else np.asarray(proxy, float)
    if proxy is None: c = (V.max(0) + V.min(0)) / 2
    np_ = unit((V - c) / ext ** 2)
    if (ng * np_).sum() < 0: ng = -ng; F = [f[::-1] for f in F]
    sn = unit(ng * (1 - k) + np_ * k)
    fc = V[np.array(F)].mean(1)
    fr, fa = np.hypot(fc[:, 0], fc[:, 1] / sy), np.arctan2(fc[:, 0], -fc[:, 1])
    cl = np.broadcast_to(cls(fr, fc[:, 2], fa) if callable(cls) else cls, (len(F),)).astype(float)
    pd = np.broadcast_to(pid(fr, fc[:, 2], fa) if callable(pid) else pid, (len(F),)).astype(float)
    if drop is not None:
        keep = ~drop(fc)
        F = [f for f, q in zip(F, keep) if q]; cl, pd = cl[keep], pd[keep]
    m = M()
    if thick:
        n = len(V)
        inner = V - ng * thick
        FI = [tuple(i + n for i in f[::-1]) for f in F]
        # rim faces along open edges
        cnt = {}
        for q, f in enumerate(F):
            for i in range(len(f)):
                e = (f[i], f[(i + 1) % len(f)])
                key = (min(e), max(e))
                cnt.setdefault(key, []).append((e, q))
        rim, rc = [], []
        for key, l in cnt.items():
            if len(l) == 1:
                (x, y), q = l[0]
                rim.append((y, x, x + n, y + n)); rc.append(cl[q])
        uc = under if under is not None else cls
        m.add(np.concatenate([V, inner]), F + FI + rim,
              np.concatenate([cl, np.full(len(FI), uc) if not callable(uc) else cl, rc]),
              np.concatenate([pd, np.full(len(FI), 90), np.full(len(rim), 91)]),
              np.concatenate([sn, -sn]))
    else:
        m.add(V, F, cl, pd, sn)
    return m


def tube(path, rad, cls=IRON, pid=0, segs=10, cap=True, rnd=0.0, wob=0):
    """Tube along a polyline. rad: scalar or per point."""
    P = np.asarray(path, float); n = len(P)
    rad = np.broadcast_to(np.asarray(rad, float), (n,))
    t = unit(np.gradient(P, axis=0))
    ref = np.array([0, 0, 1.0]) if abs(t[0][2]) < .9 else np.array([1.0, 0, 0])
    u = unit(np.cross(t[0], ref)); U = [u]
    for i in range(1, n):
        u = U[-1] - t[i] * np.dot(U[-1], t[i]); U.append(unit(u))
    U = np.array(U); W = np.cross(t, U)
    a = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    N = (U[:, None] * np.cos(a)[None, :, None] + W[:, None] * np.sin(a)[None, :, None])
    V = (P[:, None] + N * rad[:, None, None]).reshape(-1, 3)
    if wob: V = V + nvec(V, 2.0, 3) * wob
    F = grid_faces(n, segs)
    F = [f[::-1] for f in F]
    sn = N.reshape(-1, 3)
    if cap:
        V = np.concatenate([V, P[:1], P[-1:]]); sn = np.concatenate([sn, -t[:1], t[-1:]])
        a0, a1 = n * segs, n * segs + 1
        F += [(a0, j, (j + 1) % segs) for j in range(segs)]
        o = (n - 1) * segs
        F += [(a1, o + (j + 1) % segs, o + j) for j in range(segs)]
    if cls == BARK:                                          # length and girth, so that the bark can be inked along the grain
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]) + 20 + 7 * (pid % 13); ed = np.repeat(L, segs); up = (np.abs(a - np.pi)[None] * rad[:, None]).ravel()
        if cap: ed = np.concatenate([ed, L[:1], L[-1:]]); up = np.concatenate([up, [0, 0]])
        return M().add(V, F, cls, pid, sn, rnd, ed=ed, up=up)
    return M().add(V, F, cls, pid, sn, rnd)


def torus(R, r, cls=BRASS, pid=0, segs=64, rs=12, sy=1.0, wob=0.0):
    a = np.linspace(0, 2 * np.pi, segs, endpoint=False); b = np.linspace(0, 2 * np.pi, rs, endpoint=False)
    A, B = np.meshgrid(a, b, indexing="ij")
    V = np.stack([(R + r * np.cos(B)) * np.cos(A), (R + r * np.cos(B)) * np.sin(A) * sy, r * np.sin(B)], -1)
    N = np.stack([np.cos(B) * np.cos(A), np.cos(B) * np.sin(A), np.sin(B)], -1)
    F = []
    for i in range(segs):
        for j in range(rs):
            i2, j2 = (i + 1) % segs, (j + 1) % rs
            F.append((i * rs + j, i2 * rs + j, i2 * rs + j2, i * rs + j2))
    V = V.reshape(-1, 3)
    if wob: V = V + nvec(V, 1.5, 9) * wob
    return M().add(V, F, cls, pid, unit(N.reshape(-1, 3)))


def sphere(r=1.0, cls=IRON, pid=0, n=20, m=32, zmin=-1.0, scale=(1, 1, 1), rnd=0.0):
    th = np.linspace(math.acos(max(-1, zmin)), 0, n)
    a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    TH, A = np.meshgrid(th, a, indexing="ij")
    N = np.stack([np.sin(TH) * np.cos(A), np.sin(TH) * np.sin(A), np.cos(TH)], -1).reshape(-1, 3)
    V = N * r * np.asarray(scale)
    return M().add(V, grid_faces(n, m), cls, pid, unit(N / np.asarray(scale)), rnd)


def rbox(sx, sy, sz, r=0.1, cls=IRON, pid=0, n=6, wob=0.012, seed=0, k=.6):
    """Rounded box as a superellipsoid-like cube sphere. Full sizes sx, sy, sz."""
    hs = np.array([sx, sy, sz]) / 2
    m = M(); g = np.linspace(-1, 1, 2 * n + 1); q = len(g)
    # denser near the edges
    g = np.sign(g) * (1 - (1 - np.abs(g)) ** 1.6)
    for ax in range(3):
        for s in (-1, 1):
            A, B = np.meshgrid(g, g, indexing="ij")
            P = np.zeros((q, q, 3)); o = [i for i in range(3) if i != ax]
            P[..., ax] = s; P[..., o[0]] = A; P[..., o[1]] = B
            P = P.reshape(-1, 3) * hs
            c = np.clip(P, -(hs - r), hs - r); d = P - c
            N = unit(d + 1e-9 * np.sign(P))
            V = c + N * r
            sn = unit(N * (1 - k) + unit(V / hs ** 2) * k)
            F = grid_faces(q, q, wrap=False)
            # orient outward
            a, b, cc = V[F[0][0]], V[F[0][1]], V[F[0][2]]
            mid = F[len(F) // 2]
            nn = np.cross(V[mid[1]] - V[mid[0]], V[mid[2]] - V[mid[0]])
            if nn[ax] * s < 0: F = [f[::-1] for f in F]
            V = V + nvec(V, 1.3, seed) * wob
            m.add(V, F, cls, pid, sn)
    return m


def disc(r, cls=DARK, pid=0, segs=48, z=0.0, up=1):
    a = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    V = np.concatenate([[[0, 0, z]], np.stack([r * np.cos(a), r * np.sin(a), np.full(segs, z)], 1)])
    F = [(0, 1 + i, 1 + (i + 1) % segs) if up > 0 else (0, 1 + (i + 1) % segs, 1 + i) for i in range(segs)]
    return M().add(V, F, cls, pid, np.tile([0, 0, float(up)], (segs + 1, 1)))


def cyl(r, h, cls=IRON, pid=0, segs=40, bev=0.04, wob=0.008, seed=0, k=.35):
    """Capped cylinder centred on origin along Z with softened rims."""
    H = h / 2
    pr = [(0.001, -H), (r - bev, -H), (r - bev * .3, -H + bev * .3), (r, -H + bev), (r, H - bev),
          (r - bev * .3, H - bev * .3), (r - bev, H), (0.001, H)]
    return lathe(pr, segs, cls, pid, smooth=False, wob=wob, seed=seed, k=k)
