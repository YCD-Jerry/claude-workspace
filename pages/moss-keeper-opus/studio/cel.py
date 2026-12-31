"""Ink and paint. Turns data passes into a cel: traced lines with pressure and
taper over flat, hard-edged colour. No gradients anywhere on the cel."""
import numpy as np, cv2, math
from numba import njit, prange
from skimage.morphology import skeletonize
from geo import fbm, _vn, PAINT, IRON, VERM, BRASS, BRONZE, DARK, LENS, LID, LAMP, BARK, MOSS, LEAF, STEM, \
    FLW, FLY, FLB, SOIL, INK, GROUND, UNDER

FOL = np.zeros(64, bool); FOL[[MOSS, LEAF, STEM, FLW, FLY, FLB]] = True

# base colours (sRGB, neutral light): lit, shadow multiplier handled per scene
RUST, RUSTL, CHIP, PAINT2, MOSSF, GRIME, HL = range(30, 37)
BASE = np.zeros((64, 3), np.float32)
for k, v in {PAINT: (222, 214, 192), PAINT2: (209, 204, 184), IRON: (112, 104, 102), VERM: (186, 84, 62), BRASS: (196, 158, 92),
             BRONZE: (112, 146, 130), DARK: (34, 30, 34), LENS: (58, 66, 74), LID: (150, 142, 130), LAMP: (96, 84, 72),
             BARK: (118, 98, 78), MOSS: (122, 146, 66), LEAF: (110, 150, 74), STEM: (92, 116, 60), FLW: (246, 244, 236),
             FLY: (246, 206, 92), FLB: (128, 146, 214), SOIL: (112, 84, 62), INK: (40, 30, 28), GROUND: (110, 130, 80),
             UNDER: (128, 118, 112), RUST: (150, 92, 60), RUSTL: (192, 152, 112), CHIP: (128, 116, 108),
             MOSSF: (132, 146, 82), GRIME: (190, 182, 160), HL: (255, 252, 240),
             21: (92, 126, 178), 22: (226, 142, 74), 23: (244, 238, 224), 24: (44, 38, 42), 25: (74, 92, 128), 26: (86, 78, 74), 27: (206, 208, 214), 28: (150, 156, 172), 29: (120, 158, 208)}.items():
    BASE[k] = v


# edges --------------------------------------------------------------------------------
@njit(cache=True, parallel=True, fastmath=True)
def _edges(z, n, cls, pid, oid, fol, zthr, crease, leaf):
    """weight map: 0 none, else line strength .3...1, painted on the nearer side"""
    h, w = z.shape
    E = np.zeros((h, w), np.float32)
    for y in prange(1, h - 2):
        for x in range(1, w - 2):
            c0 = cls[y, x]
            for d in range(2):
                y1, x1 = (y, x + 1) if d == 0 else (y + 1, x)
                c1 = cls[y1, x1]
                if c0 == 0 and c1 == 0: continue
                z0, z1 = z[y, x], z[y1, x1]
                e = 0.0; near0 = True
                if c0 == 0 or c1 == 0:
                    e = 1.0; near0 = c0 != 0
                else:
                    f0, f1 = fol[c0], fol[c1]
                    zm = min(z0, z1); dz = abs(z0 - z1)
                    if d == 0: zz0 = z[y, x - 1]; zz1 = z[y, x + 2]
                    else: zz0 = z[y - 1, x]; zz1 = z[y + 2, x]
                    # jump not explained by the slope on either side
                    s = max(abs(z0 - zz0), abs(z1 - zz1)); s = min(s, dz)
                    jump = dz - 1.5 * s if (abs(z0 - zz0) < dz * .5 and abs(z1 - zz1) < dz * .5) else 0.0
                    near0 = z0 <= z1
                    if f0 and f1:
                        if jump > zthr * zm * 9 * leaf: e = .5
                    elif f0 != f1:
                        e = .55 if jump < zthr * zm else .75
                    elif oid[y, x] != oid[y1, x1]:
                        e = .92 if jump > zthr * zm * 2.5 else .72
                    elif jump > zthr * zm:
                        e = .85
                    elif pid[y, x] != pid[y1, x1]:
                        e = .55
                    else:
                        dt = n[y, x, 0] * n[y1, x1, 0] + n[y, x, 1] * n[y1, x1, 1] + n[y, x, 2] * n[y1, x1, 2]
                        if dt < crease and c0 != 8: e = .45
                if e > 0:
                    if near0: yy, xx = y, x
                    else: yy, xx = y1, x1
                    if e > E[yy, xx]: E[yy, xx] = e
    return E


@njit(cache=True)
def _trace(sk, maxn):
    """skeleton -> polylines. returns pts (y,x), start offsets, closed flags"""
    h, w = sk.shape
    pts = np.empty((maxn, 2), np.int32); off = [0]; closed = [False]; off.pop(); closed.pop()
    off.append(0); n = 0
    dy = np.array([0, 0, 1, -1, 1, 1, -1, -1]); dx = np.array([1, -1, 0, 0, 1, -1, 1, -1])
    deg = np.zeros((h, w), np.uint8)
    ys, xs = np.nonzero(sk)
    for i in range(len(ys)):
        y, x = ys[i], xs[i]
        c = 0
        for k in range(8):
            yy, xx = y + dy[k], x + dx[k]
            if 0 <= yy < h and 0 <= xx < w and sk[yy, xx]:
                if k >= 4 and (sk[y, xx] or sk[yy, x]): continue   # diagonal already 4-connected
                c += 1
        deg[y, x] = c
    used = np.zeros((h, w), np.uint8)
    for phase in range(2):
        for i in range(len(ys)):
            y, x = ys[i], xs[i]
            if phase == 0 and deg[y, x] == 2: continue
            if phase == 1 and used[y, x]: continue
            for k0 in range(8):
                yy, xx = y + dy[k0], x + dx[k0]
                if not (0 <= yy < h and 0 <= xx < w) or not sk[yy, xx]: continue
                if k0 >= 4 and (sk[y, xx] or sk[yy, x]): continue
                if used[yy, xx] and deg[yy, xx] == 2: continue
                if deg[yy, xx] != 2 and (yy * w + xx) < (y * w + x): continue
                s = n
                if n + 4 >= maxn: break
                pts[n, 0], pts[n, 1] = y, x; n += 1
                py, px, cy, cx = y, x, yy, xx
                isc = False
                while True:
                    if n + 4 >= maxn: break
                    pts[n, 0], pts[n, 1] = cy, cx; n += 1
                    if deg[cy, cx] != 2: break
                    if used[cy, cx]: break
                    used[cy, cx] = 1
                    fnd = False
                    for k in range(8):
                        ny, nx = cy + dy[k], cx + dx[k]
                        if not (0 <= ny < h and 0 <= nx < w) or not sk[ny, nx]: continue
                        if ny == py and nx == px: continue
                        if k >= 4 and (sk[cy, nx] or sk[ny, cx]): continue
                        if ny == y and nx == x and phase == 1:
                            isc = True
                            break
                        if used[ny, nx] and deg[ny, nx] == 2: continue
                        py, px, cy, cx = cy, cx, ny, nx; fnd = True
                        break
                    if isc or not fnd: break
                if phase == 1: used[y, x] = 1
                if n - s >= 2:
                    off.append(n); closed.append(isc)
                else: n = s
                if phase == 1: break
    return pts[:n], np.array(off), np.array(closed)


def _join(segs, closed, maxang=38):
    """link strokes that meet and carry on in the same direction"""
    ends = {}
    for i, s in enumerate(segs):
        if closed[i]: continue
        ends.setdefault((int(s[0][0]) >> 1, int(s[0][1]) >> 1), []).append((i, 0))
        ends.setdefault((int(s[-1][0]) >> 1, int(s[-1][1]) >> 1), []).append((i, 1))
    link = {}
    def out(i, e):
        s = segs[i]; k = min(9, len(s) - 1)
        v = (s[0] - s[k]) if e == 0 else (s[-1] - s[-1 - k])
        return v / (np.linalg.norm(v) + 1e-6)
    cm = -math.cos(math.radians(maxang))
    for c, L in ends.items():
        if len(L) < 2 or len(L) > 8: continue
        cand = []
        D = [out(i, e) for i, e in L]
        for a in range(len(L)):
            for b in range(a + 1, len(L)):
                if L[a][0] == L[b][0]: continue
                d = float(D[a] @ D[b])
                if d < cm: cand.append((d, a, b))
        took = set()
        for d, a, b in sorted(cand):
            if a in took or b in took: continue
            took |= {a, b}; link[L[a]] = L[b]; link[L[b]] = L[a]
    seen, res = set(), []
    for i in range(len(segs)):
        if i in seen: continue
        if closed[i]:
            res.append((segs[i], True)); seen.add(i); continue
        # walk to one end
        cur, e = i, 0; guard = 0; loop = False
        while (cur, e) in link and guard < 500:
            nx, ne = link[(cur, e)]
            cur, e = nx, 1 - ne; guard += 1
            if cur == i: loop = True; break
        chain = []; c2, e2 = cur, e; guard = 0
        while guard < 500:
            if c2 in seen: break
            seen.add(c2)
            s = segs[c2]
            chain.append(s if e2 == 0 else s[::-1])
            o = (c2, 1 - e2)
            if o not in link: break
            nx, ne = link[o]; c2, e2 = nx, ne; guard += 1
        if chain:
            res.append((np.concatenate([chain[0]] + [c[1:] for c in chain[1:]]), loop and len(chain) > 1))
    return res


@njit(cache=True, fastmath=True)
def _raster(A, S, W, a0, grain, seed):
    """A alpha image; S (N,4) segments y0 x0 y1 x1; W (N,2) widths"""
    h, w = A.shape
    for i in range(S.shape[0]):
        y0, x0, y1, x1 = S[i]
        r = max(W[i, 0], W[i, 1]) * .5 + 1.2
        ya, yb = int(max(0, min(y0, y1) - r)), int(min(h - 1, max(y0, y1) + r + 1))
        xa, xb = int(max(0, min(x0, x1) - r)), int(min(w - 1, max(x0, x1) + r + 1))
        dy, dx = y1 - y0, x1 - x0; L2 = dy * dy + dx * dx + 1e-6
        for y in range(ya, yb + 1):
            for x in range(xa, xb + 1):
                t = ((y - y0) * dy + (x - x0) * dx) / L2
                t = 0.0 if t < 0 else (1.0 if t > 1 else t)
                ex, ey = x - x0 - t * dx, y - y0 - t * dy
                rr = (W[i, 0] * (1 - t) + W[i, 1] * t) * .5
                if grain > 0: rr += grain * (_vn(x * .33, y * .33, 0.0, seed) - .5)
                v = (rr + .5 - math.sqrt(ex * ex + ey * ey)) * min(1.0, a0[i])
                if v > A[y, x]: A[y, x] = min(1.0, v)


@njit(cache=True, fastmath=True)
def n1(s, seed):
    """smooth 1-D noise -1..1"""
    o = np.empty(len(s)); y = seed * 7.13 % 1000
    for i in range(len(s)): o[i] = ((.5 * _vn(s[i], y, 0., 77) + .25 * _vn(s[i] * 2.03 + 17.3, y * 2.03 - 9.1, 4.7, 78)) / .75 - .5) * 2.6
    return o


def ink(E, d, scale, weight=1.0, boil=0, light2d=(.6, -.8), minlen=7, wob=.45, shade=None):
    """E edge weights -> dict of alpha layers. scale: pass pixels per final pixel."""
    sk = skeletonize(E > 0)
    ys, xs = np.nonzero(sk)
    if len(ys) == 0: return np.zeros(E.shape, np.float32), np.zeros(E.shape, np.float32)
    pts, off, clo = _trace(sk, len(ys) * 3 + 1000)
    segs = [pts[off[i]:off[i + 1]].astype(np.float64) for i in range(len(off) - 1)]
    st = _join(segs, clo)
    h, w = E.shape
    Ew = cv2.dilate(E, np.ones((3, 3), np.uint8))
    AI = np.zeros(E.shape, np.float32); AG = np.zeros(E.shape, np.float32)
    fol = FOL[d["cls"]]
    folD = cv2.dilate(fol.astype(np.uint8), np.ones((3, 3), np.uint8))
    SI, WI, OI, SG, WG, OG = [], [], [], [], [], []
    rng = np.random.default_rng(1234 + boil)
    for q, (p, cl) in enumerate(st):
        # length along the line, even resampling
        dl = np.hypot(*np.diff(p, axis=0).T); L = dl.sum()
        if L < minlen * scale and not cl: continue
        if L < 4 * scale: continue
        s = np.concatenate([[0], np.cumsum(dl)])
        step = 1.6 * scale
        m = max(4, int(L / step))
        t = np.linspace(0, L, m)
        P = np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)
        # iron out the pixel staircase, ends stay put
        sg = 2.1 if L > 30 * scale else 1.2
        k = int(3 * sg); g = np.exp(-.5 * (np.arange(-k, k + 1) / sg) ** 2); g /= g.sum()
        if cl:
            Q = np.concatenate([P[-k - 1:-1], P, P[1:k + 1]]) if m > k + 2 else np.pad(P, ((k, k), (0, 0)), "wrap")
        else:
            Q = np.concatenate([2 * P[0] - P[min(k, m - 1):0:-1], P, 2 * P[-1] - P[-2:-k - 2:-1]]) if m > k + 1 else None
        if Q is not None and len(Q) == m + 2 * k:
            P = np.stack([np.convolve(Q[:, 0], g, "valid"), np.convolve(Q[:, 1], g, "valid")], 1)
        iy = np.clip(P[:, 0].astype(int), 0, h - 1); ix = np.clip(P[:, 1].astype(int), 0, w - 1)
        e = Ew[iy, ix]
        e = np.convolve(np.pad(e, 4, "edge"), np.ones(9) / 9, "valid")
        green = folD[iy, ix].mean() > .5
        sd = (int(P[0, 0] * 3 + P[0, 1] * 7) % 997)
        tg = np.gradient(P, axis=0); tg /= np.hypot(*tg.T)[:, None] + 1e-6
        nr = np.stack([-tg[:, 1], tg[:, 0]], 1)
        # pressure: slow swell + faster tremor, thinner toward the light
        base = (0.55 + 2.15 * np.clip(e, 0, 1) ** 1.6) * weight
        pr = .92 + .26 * n1(t / (95 * scale), sd) + .10 * n1(t / (22 * scale), sd + 5)
        if shade is not None: pr *= .84 + .34 * shade[iy, ix]
        if not cl:
            r = min(26 * scale, L * .42)
            a = np.clip(t / r, 0, 1); b = np.clip((L - t) / r, 0, 1)
            pr *= (.28 + .72 * np.sin(a * np.pi / 2)) * (.28 + .72 * np.sin(b * np.pi / 2))
        W_ = np.maximum(base * pr, .5) * scale
        P = P + nr * (wob * scale * n1(t / (60 * scale), sd + 11 + boil * 13) + .18 * scale * n1(t / (15 * scale), sd + 3 + boil * 7))[:, None]
        op = np.full(m, 1.0)
        S = np.concatenate([P[:-1], P[1:]], 1); Wd = np.stack([W_[:-1], W_[1:]], 1)
        if green: SG.append(S); WG.append(Wd); OG.append(op[:-1])
        else: SI.append(S); WI.append(Wd); OI.append(op[:-1])
    if SI: _raster(AI, np.concatenate(SI), np.concatenate(WI), np.concatenate(OI), .55 * scale, 3 + boil)
    if SG: _raster(AG, np.concatenate(SG), np.concatenate(WG) * .8, np.concatenate(OG), .7 * scale, 5 + boil)
    return AI, AG


# fill ------------------------------------------------------------------------------------
def nblur(m, v, s):
    """blur inside the valid area only"""
    k = (0, 0)
    a = cv2.GaussianBlur(m * v, k, s); b = cv2.GaussianBlur(v, k, s)
    return a / np.maximum(b, 1e-4)


@njit(cache=True, parallel=True, fastmath=True)
def _weather(cls, oid, op, up, ed, out, amt, moss, old=0.0):
    """paint wear from object-space noise: chips and rust gather at rims and
    seams, runs hang below them, moss film sits where rain used to stand"""
    h, w = cls.shape
    for y in prange(h):
        for x in range(w):
            c = cls[y, x]
            if c == 0: continue
            o = oid[y, x]
            X, Y, Z = op[y, x, 0] + o * 3.17, op[y, x, 1] - o * 1.73, op[y, x, 2] + o * .91
            e1, e2 = math.exp(-ed[y, x] / .07), math.exp(-ed[y, x] / .34)
            r = c
            if c == 1 or c == 3 or c == 8:                       # enamel
                a = (_vn(X * 1.3, Y * 1.3, Z * 1.3, 11) * .42 + _vn(X * 3.1, Y * 3.1, Z * 3.1, 12) * .30
                     + _vn(X * 7.3, Y * 7.3, Z * 7.3, 13) * .19 + _vn(X * 15., Y * 15., Z * 15., 14) * .09)
                lim = .775 - old - .20 * e1 * amt - .045 * e2 - (.07 if c == 3 else 0.0)
                run = _vn(X * 6.2, Y * 6.2, Z * .42, 21) * .60 + _vn(X * 14.5, Y * 14.5, Z * 1.1, 22) * .40
                big = _vn(X * .75, Y * .75, Z * .75, 23)
                if a > lim: r = 32 if a < lim + .030 else 30
                elif run > .80 - old * .7 - .16 * e2 * amt - .10 * (big - .5): r = 31
                elif c == 1 and _vn(X * .62, Y * .62, Z * .62, 31) * .72 + _vn(X * 2.6, Y * 2.6, Z * 2.6, 32) * .28 > .585: r = 33
                elif c == 1 and _vn(X * 1.0, Y * 1.0, Z * .45, 41) * .6 + _vn(X * 3.9, Y * 3.9, Z * 1.5, 42) * .4 > .70 - .08 * e2: r = 35
            elif c == 2 or c == 20:                                  # iron
                a = _vn(X * 1.9, Y * 1.9, Z * 1.9, 51) * .6 + _vn(X * 6.1, Y * 6.1, Z * 6.1, 52) * .4
                if a > .70 - .07 * e1 * amt: r = 30
            if moss > 0 and (c <= 5 or c == 8 or c == 20):
                g = (_vn(X * 1.2, Y * 1.2, Z * 1.2, 61) * .5 + _vn(X * 3.7, Y * 3.7, Z * 3.7, 62) * .3
                     + _vn(X * 11., Y * 11., Z * 11., 63) * .2)
                if g + .42 * (up[y, x] - .5) + .05 * e1 > .74 - .16 * moss: r = 34
            out[y, x] = r


def tidy(cc, ids, s):
    """round off every colour patch the way a loaded brush would"""
    pres = [k for k in ids if (cc == k).any()]
    if not pres: return cc, np.zeros(cc.shape, bool)
    best = np.full(cc.shape, -1.0, np.float32); out = cc.copy()
    rest = cv2.GaussianBlur((~np.isin(cc, pres) & (cc > 0)).astype(np.float32), (0, 0), s) * .6
    for k in pres:
        b = cv2.GaussianBlur((cc == k).astype(np.float32), (0, 0), s)
        m = b > best; best[m] = b[m]; out[m] = k
    return out, best > rest


def paint(d, scene, scale, boil=0):
    """returns premultiplied-free RGB float (0..255) and alpha at pass resolution, plus masks"""
    cls, oid = d["cls"], d["oid"]
    h, w = cls.shape
    A = (cls > 0)
    L = np.asarray(scene["sun"], np.float32); L = -L / np.linalg.norm(L)
    sn = d["sn"]; sn = sn / np.maximum(np.linalg.norm(sn, axis=-1, keepdims=True), 1e-6)
    ndl = sn @ L
    v = A.astype(np.float32)
    # terminator wanders a little, as if inked by hand
    P = d["op"].reshape(-1, 3).astype(np.float64) + oid.reshape(-1, 1) * 1.37
    wv = np.zeros(h * w, np.float32); ii = np.flatnonzero(A.ravel())
    wv[ii] = fbm(P[ii], 1.7, 2, 5) - .5
    wv = wv.reshape(h, w)
    key = ((ndl + wv * scene.get("wander", .22)) > scene.get("term", .12)) & (d["lit"] > 1e-4)
    fol = FOL[cls]
    s = scene.get("soft", 3.2) * scale
    key = np.where(fol, key, nblur(key.astype(np.float32), v, s) > .5)
    deep = (ndl + wv * .25) < scene.get("deep", -.62)
    deep = nblur(deep.astype(np.float32), v, s) > .5
    # colour classes
    cls = _mark(cls, oid, d["op"])
    cc = np.zeros(cls.shape, np.int32)
    _weather(cls.astype(np.int32), oid.astype(np.int32), d["op"].astype(np.float32) * np.float32(scene.get("wk", 1.0)), d["up"].astype(np.float32),
             d["ed"].astype(np.float32), cc, scene.get("wear", 1.0), scene.get("moss", .5), scene.get("old", 0.0))
    sm = scene.get("clean", .95) * scale
    W = (RUST, RUSTL, CHIP, PAINT2, MOSSF, GRIME, VERM)
    cls = np.where(cls == VERM, PAINT, cls)
    if np.isin(cc, W).any():
        t, wins = tidy(cc, W, sm)
        worn = np.isin(cc, W)
        ok = np.isin(cls, (PAINT, IRON, VERM, BRASS, BRONZE, LID, UNDER))
        # a patch keeps or gains a pixel only where the blurred patch outweighs bare paint
        cc = np.where(ok & wins & (cv2.GaussianBlur(worn.astype(np.float32), (0, 0), sm) > .5), t, np.where(worn, cls, cc))
    C = BASE[cc].copy()
    # foliage: three or four tones by form + luck
    r = d["rnd"]
    lr = scene.get("leafrnd", .75); f = np.clip(ndl * (.55 + .5 * (.75 - lr)) + (r - .5) * lr + .18, -1, 1)
    mass = fol & (np.abs(d["ed"] - 5) < .5)                       # crown hearts and turf: leafy patches from noise
    if mass.any():
        q = P[mass.ravel()]; nz = (fbm(q, 5.5, 2, 71) - .5) * 1.5 + (fbm(q, 1.6, 2, 72) - .5) * 1.2; f[mass] = np.clip(ndl[mass] * .55 - .12 + nz, -1, 1)
    tone = np.where(f > .62, 1.24, np.where(f > .22, 1.04, np.where(f > -.18, .84, .66)))
    tint = np.stack([tone * (1 + .06 * (r - .5)), tone, tone * (1 - .10 * (r - .5))], -1)
    k = fol & (cls != FLW) & (cls != FLY) & (cls != FLB); C[k] *= tint[k] * np.float32(scene.get("fol", (1, 1, 1)))
    _bark(C, d, cls, sn, scale)
    K = np.asarray(scene["key"], np.float32); S_ = np.asarray(scene["amb"], np.float32); D_ = np.asarray(scene.get("dark", np.array(scene["amb"]) * .72), np.float32)
    if "sky" in scene:
        q = -np.asarray(scene["skydir"], np.float32); q /= np.linalg.norm(q)
        k2 = nblur(((sn @ q + wv * .22) > scene.get("skyterm", .30)).astype(np.float32), v, s) > .5; S_ = np.where((k2 & ~deep)[..., None], np.float32(scene["sky"]), S_)
    lum = np.where(key[..., None], K, np.where(deep[..., None], D_, S_))
    under = (cls == UNDER) | (cls == DARK)
    lum = np.where(under[..., None], np.where(key[..., None], S_ * 1.05, D_), lum)
    C = C * lum
    glow = np.zeros((h, w), np.float32)
    pe, pl = scene.get("eyes", 0.0), scene.get("lamp", 0.0)          # eyes: one level, or (left, right)
    def box(m, pad=0):
        """window around a mask"""
        r, c = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0)); return slice(max(r[0] - pad, 0), r[-1] + 1 + pad), slice(max(c[0] - pad, 0), c[-1] + 1 + pad)
    m = cls == LENS
    if m.any():
        z = box(m); m = m[z]; o = d["op"][z]; r = _eye_r(o, m); lk = scene.get("look", (0, 0)); ri = _eye_r(o, m, lk); hl = m & (_eye_r(o, m, (.36, .42)) < .17)
        eL, eR = pe if isinstance(pe, (tuple, list)) else (pe, pe); q = np.where(o[..., 0] > 0, eL, eR).astype(np.float32).clip(0, 1); q3 = q[..., None]
        am = np.asarray(scene["amb"], np.float32)
        off = np.where((r > .76)[..., None], np.float32([26, 30, 36]), np.float32([62, 74, 82]) * am); off = np.where(hl[..., None], np.float32([206, 220, 214]) * K, off)
        rim, mid, hot = np.float32(scene.get("eyecol", ((206, 104, 40), (255, 178, 74), (255, 240, 190)))); g = .35 + .65 * q
        on = np.where((r > .90)[..., None], rim * .55, rim); on = np.where((ri < .74 * g)[..., None], mid, on); on = np.where((ri < .42 * g)[..., None], hot, on)
        on = np.where(hl[..., None], np.float32([255, 253, 240]), on); C[z] = np.where(m[..., None], off * (1 - q3) + on * q3, C[z]); glow[z] = np.maximum(glow[z], m * q)
    if pl > 0 and "lampat" in scene and (oid == scene["lampat"][3]).any():
        # everything inside the chest is lit from the lamp, in three flat steps
        tor = oid == scene["lampat"][3]; ins = tor & (d["op"][..., 1] > scene["lampat"][4]) & np.isin(cls, (DARK, BRASS, IRON, UNDER)); z = box(ins | (cls == LAMP) | (np.arange(h * w).reshape(h, w) == 0)); m = cls[z] == LAMP; ins = ins[z]; c = np.float32(scene["lampat"][:3])
        dv = d["op"][z] - c; r = np.linalg.norm(dv, axis=-1) * (1 + .5 * wv[z]); Cz = C[z]
        w3 = np.float32(((255, 206, 118), (226, 138, 62), (138, 70, 42))); q = min(pl, 1.0); base = BASE[cc[z]] / 255 * .55 + .45
        for lim, col in ((1.9, w3[2]), (1.05, w3[1]), (.62, w3[0])):
            k = ins & (r < lim * (.45 + .55 * q)); Cz = np.where(k[..., None], Cz * (1 - q) + col * base * q, Cz)
        Cz = np.where(m[..., None], np.float32([120, 100, 84]) * (1 - q) + np.float32([255, 214, 120]) * q, Cz)
        C[z] = np.where((m & (r < .30))[..., None] & (sn[z][..., 1:2] < -.35), Cz * (1 - q) + np.float32([255, 250, 222]) * q, Cz)
        glow[z] = np.maximum(glow[z], np.maximum(m * q, (ins & (r < 1.05)) * q * .35))
    if scene.get("engine", (0,))[0] > .02:                          # fire inside the bells: hottest deep in the throat
        q, ids = scene["engine"]; m = np.isin(oid, ids) & (cls == DARK)
        if m.any(): k = min(q, 1.0); v_ = np.where((d["op"][..., 2] > -1.2)[..., None], np.float32([255, 232, 150]), np.where((d["op"][..., 2] + .25 * wv > -1.55)[..., None], np.float32([255, 170, 74]), np.float32([206, 98, 44]))); C = np.where(m[..., None], C * (1 - k) + v_ * k, C); glow = np.maximum(glow, m * k * .8)
    if BRASS in cls:
        C[(cls == BRASS) & (ndl + wv * .15 > .93) & key] = np.float32([255, 240, 200]) * K
    return C, A.astype(np.float32), dict(key=key, deep=deep, ndl=ndl, cc=cc, fol=fol, glow=glow)


_MK = None


def _bark(C, d, cls, sn, scale):
    """old bark: ridges and crevices inked along the grain, pale worn ridges, moss on the upper side"""
    m = (cls == BARK) & (d["ed"] > 15)
    if m.sum() < 400: return
    ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; B = m[y0:y1, x0:x1]; s, g, o = d["ed"][y0:y1, x0:x1], d["up"][y0:y1, x0:x1], d["oid"][y0:y1, x0:x1].astype(np.float64)
    e = np.abs(np.diff(g, axis=1, prepend=0))[B]; px = float(np.median(e)) + 1e-6                             # girth per pixel: too far away, no lines
    P = np.stack([g[B], s[B], o[B] * 1.3], 1).astype(np.float64); wv = (fbm(P * [1.4, 1.4, 1], 1.0, 2, 41) - .5)[:, None] * [.16, 0, 0]
    def F(ks, oc, sd): f = np.full(B.shape, .5, np.float32); f[B] = fbm((P + wv) * ks, 1.0, oc, sd); return f
    n2 = F([5.0, .75, 1], 2, 43); up = sn[y0:y1, x0:x1, 2]; c = C[y0:y1, x0:x1]; soft = lambda q: cv2.GaussianBlur(q.astype(np.float32), (0, 0), 1.1 * scale) > .5
    if px < .02: c[soft((n2 > .60) & B) & B] *= np.float32([1.22, 1.20, 1.16]); c[soft((n2 < .385) & B) & B] *= np.float32([.74, .75, .80])
    n3 = F([1.9, 1.5, 1], 3, 47); c[soft((n3 + .20 * up > .63) & B) & B] = np.float32([112, 136, 70])
    if px < .012:
        l = np.zeros(B.shape, np.float32)
        for ks, sd, w in (([7.5, .62, 1], 44, 1.0), ([15., 1.5, 1], 45, .62)):
            n = F(ks, 2, sd); gy, gx = np.gradient(cv2.GaussianBlur(n, (0, 0), .8 * scale)); q = np.abs(n - .5) / np.maximum(np.hypot(gx, gy), 1e-5); pr = np.clip((F([2.6, 1.7, 1], 2, sd + 5) - .40) * 5, 0, 1.25); l = np.maximum(l, np.clip(w * 1.5 * scale * pr - q + .5, 0, 1) * (pr > .12))
        l = l * cv2.erode(B.astype(np.uint8), np.ones((3, 3), np.uint8)); c[...] = c * (1 - .74 * l[..., None]) + np.float32([44, 36, 36]) * .74 * l[..., None]


def _mark(cls, oid, op):
    """ring round three strokes on the right shoulder bowl, brushed on by hand"""
    global _MK
    if _MK is None:
        import robot; _MK = robot.mark_frame()
    k, inv = _MK; m = (oid == k) & (cls == PAINT)
    if not m.any(): return cls
    q = op[m].astype(np.float64); P = q @ inv[:3, :3].T + inv[:3, 3]; r = np.hypot(P[:, 0], P[:, 1]); a = np.arctan2(P[:, 0], -P[:, 1])
    w = (fbm(q, 6.0, 2, 8) - .5) * .05; w2 = (fbm(q + 9, 6.0, 2, 8) - .5) * .05
    u, v = (a + math.radians(62)) * r + w, (P[:, 2] - .52) * 1.15 + w2; d = np.hypot(u, v)
    ring = np.abs(d - .27) < .030 + w * .35; st = (np.abs(v) < .105 + w) & (np.min([np.abs(u - x) for x in (-.10, 0, .10)], 0) < .026 + w2 * .2)
    c = cls.copy(); t = c[m]; t[ring | st] = VERM; c[m] = t
    return c


def _eye_r(op, m, look=(0, 0)):
    """0 at the middle of each lens as the robot faces, 1 at its edge"""
    r = np.ones(m.shape, np.float32); q = op[m]; s = np.where(q[:, 0] > 0, 1, -1)
    c = np.stack([s * .39 * .9, np.full(len(q), -.775 * .9), np.full(len(q), .66 * .9)], 1); v = (q - c) / (.190 * .9)
    f = np.stack([s * .358, np.full(len(q), -.934), np.zeros(len(q))], 1)
    v = v - np.stack([.934 * np.full(len(q), look[0]), s * .358 * look[0], np.full(len(q), look[1])], 1)
    r[m] = np.linalg.norm(v - f * (v * f).sum(1, keepdims=True), axis=1)
    return r


@njit(cache=True, parallel=True, fastmath=True)
def _rim(z, cls, fol, dx, dy, wpx, zt, seed, op):
    h, w = z.shape
    R = np.zeros((h, w), np.float32)
    for y in prange(h):
        for x in range(w):
            if cls[y, x] == 0: continue
            k = wpx * (.35 + 1.1 * _vn(op[y, x, 0] * 1.1, op[y, x, 1] * 1.1, op[y, x, 2] * 1.1, seed))
            if fol[cls[y, x]]: k *= .7
            xx, yy = int(x + dx * k), int(y + dy * k)
            if xx < 0 or yy < 0 or xx >= w or yy >= h: continue
            if cls[yy, xx] == 0 or z[yy, xx] > z[y, x] * (1 + zt): R[y, x] = 1
    return R


def cel(d, scene, scale, boil=0, out_scale=None):
    """full cel. returns float RGB (0..255), alpha, extras at pass resolution"""
    if ((d["cls"] == 40) | (d["cls"] == 41)).any(): import bird; bird.plumage(d)
    E = _edges(d["z"], d["n"], d["cls"].astype(np.int32), d["pid"].astype(np.int32), d["oid"].astype(np.int32), FOL,
               scene.get("zthr", .0045), scene.get("crease", .74), scene.get("leafink", 1.0))
    C, A, x = paint(d, scene, scale, boil)
    if scene.get("rim") is not None:
        dx, dy, wpx = scene["rimdir"]
        R = _rim(d["z"], d["cls"].astype(np.int32), FOL, dx, dy, wpx * scale, .012, 17, d["op"].astype(np.float32))
        R = nblur(R, A, .9 * scale) > .5
        if not scene.get("leafrim", True): R &= ~x["fol"]
        R &= ~np.isin(d["cls"], (25, 28))                            # no glitter on feather tips
        rc = np.asarray(scene["rim"], np.float32)
        C = np.where(R[..., None], np.minimum(C * .35 + rc * (.35 + .65 * (BASE[x["cc"]] / 235.)), 255), C)
        x["rim"] = R
    sh = cv2.GaussianBlur(1 - x["key"].astype(np.float32), (0, 0), 3 * scale)
    I, G = ink(E, d, scale, scene.get("weight", 1.0), boil, wob=scene.get("wob", .45), shade=sh)
    ic = np.asarray(scene.get("ink", (44, 32, 32)), np.float32)
    il = np.asarray(scene.get("inklit", (92, 58, 44)), np.float32)
    gc = np.asarray(scene.get("inkgreen", (40, 58, 36)), np.float32)
    lineC = ic * sh[..., None] + il * (1 - sh[..., None])
    C = C * (1 - I[..., None]) + lineC * I[..., None]
    C = C * (1 - .85 * G[..., None]) + gc * .85 * G[..., None]
    A = np.maximum(A, np.maximum(I, G * .85))
    x["ink"] = I
    return C, A, x


def down(C, A, size):
    """premultiplied area downsample to (w, h)"""
    P = cv2.resize(C * A[..., None], size, interpolation=cv2.INTER_AREA)
    a = cv2.resize(A, size, interpolation=cv2.INTER_AREA)
    return P / np.maximum(a[..., None], 1e-4), a
