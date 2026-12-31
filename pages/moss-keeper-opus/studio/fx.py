"""Effects animation, drawn flat like the cels: smoke, soil, leaves, jets, wind."""
import numpy as np, cv2, math
from numba import njit, prange
from geo import _vn
from comp import W, H, sm


# smoke ------------------------------------------------------------------------------
@njit(cache=True, fastmath=True)
def _h3(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 1274126177 + s * 982451653) & 0x7fffffff
    n = ((n ^ (n >> 13)) * 1103515245 + 12345) & 0x7fffffff
    return n


@njit(cache=True, fastmath=True)
def _cell(x, y, z, s):
    """softly merged billow centres: distance to the nearest and blended offset from them"""
    i0, j0, k0 = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); b, bx, by, bz, sw = 9.0, 0.0, 0.0, 0.0, 1e-9
    for i in range(i0 - 1, i0 + 2):
        for j in range(j0 - 1, j0 + 2):
            for k in range(k0 - 1, k0 + 2):
                n = _h3(i, j, k, s); ex, ey, ez = x - i - .15 - .7 * (n & 255) / 255., y - j - .15 - .7 * ((n >> 8) & 255) / 255., z - k - .15 - .7 * ((n >> 16) & 255) / 255.; d = ex * ex + ey * ey + ez * ez
                if d > 1.4: continue
                w = math.exp(-14. * d); bx += ex * w; by += ey * w; bz += ez * w; sw += w
                if d < b: b = d
    return b, bx / sw, by / sw, bz / sw


@njit(cache=True, parallel=True, fastmath=True)
def _puffs(C, A, Zb, P, tones, line, Lx, Ly, Lz, lw, calm):
    """billowing smoke, puff by puff, back to front. every puff is a ball grown over with smaller billows
    that scallop the outline and carry their own hard-edged shade.
    neighbours grow into each other through a depth buffer, so a plume reads as one body.
    P rows: x y r seed squash rot shade dissolve alpha depth(px).  tones: 4 flat colours light->dark.
    calm 0-1: broad light and shade over each puff instead of many small flecks"""
    big, sml, fin = .55 + .75 * calm, 1.05 - .40 * calm, 1 - .75 * calm
    h, w = A.shape
    for i in range(P.shape[0]):
        x0, y0, r, sd, sq, rot, shd, dis, op, zc = P[i]
        if r < .8 or op <= 0: continue
        R = r * 1.30 + 2; ya, yb = int(max(0, y0 - R)), int(min(h - 1, y0 + R + 1)); xa, xb = int(max(0, x0 - R)), int(min(w - 1, x0 + R + 1))
        c, s = math.cos(rot), math.sin(rot); s1 = int(sd * 1000) % 9973; s2 = int(sd * 7) % 9973; fr = 1.05 if r < 34 else (1.35 if r < 90 else (1.7 if r < 170 else 1.7 + .7 * min(1.0, (r - 170) / 200))); mo = (sd * 7) % 1.0 * .12; k3 = min(1.0, max(0.0, (r - 200) / 160))      # big near puffs carry a third, finer crop of billows
        for y in prange(ya, yb + 1):
            for x in range(xa, xb + 1):
                dx, dy = x - x0, y - y0; u, v = (dx * c + dy * s), (-dx * s + dy * c) / sq
                q = math.sqrt(u * u + v * v)
                if q > R: continue
                iu, iv = u / (q + 1e-6), v / (q + 1e-6)
                e0, _, _, _ = _cell(iu * fr + 40, iv * fr + 40, mo + 40, s2)
                lob = 1.09 - .34 * min(e0, 1.0) + .07 * (_vn(iu * 3.6 + 9, iv * 3.6 + 9, sd, s1 + 1) - .5)
                if r > 70: e1, _, _, _ = _cell(iu * fr * 2.4 + 40, iv * fr * 2.4 + 40, mo + 40, s2 + 1); lob += .05 - .12 * min(e1, 1.0)
                if k3 > 0: e2, _, _, _ = _cell(iu * fr * 5.3 + 40, iv * fr * 5.3 + 40, mo + 40, s2 + 2); lob += k3 * (.020 - .05 * min(e2, 1.0))
                e = (r * lob - q); a = e + .5
                if a <= 0: continue
                a = 1.0 if a > 1 else a
                if dis > 0:
                    # breaks up into holes and shreds as it thins out
                    w6 = .38 * min(1.0, max(.25, r / 110)); n = (1 - w6) * _vn(u / r * 2.3 + 5, v / r * 2.3 + 5, sd + 3, s1 + 2) + w6 * _vn(u / r * 6.1, v / r * 6.1, sd + 5, s1 + 3)
                    if k3 > 0: n += k3 * .34 * (_vn(u / r * 14., v / r * 14., sd + 8, s1 + 6) - .5)
                    k = (n + (1 - q / (r * lob)) * .55 - dis * 1.25) * r * .5
                    if k <= 0: continue
                    if k < 1: a *= k
                d = q / (r * lob); nz = math.sqrt(max(0.0, 1 - d * d)); zs = zc + nz * r * .9
                if zs < Zb[y, x]: continue
                if a > .5: Zb[y, x] = zs
                X, Y = u / (r * lob), v / (r * lob)
                _, bx, by, bz = _cell(X * fr + 40, Y * fr + 40, nz * fr + mo + 40, s2); mx, my, mz = X * big + bx * sml, Y * big + by * sml, nz * big + bz * sml
                if r > 70: _, bx, by, bz = _cell(X * fr * 2.4 + 40, Y * fr * 2.4 + 40, nz * fr * 2.4 + mo + 40, s2 + 1); mx += bx * .34 * fin; my += by * .34 * fin; mz += bz * .34 * fin
                if k3 > 0: _, bx, by, bz = _cell(X * fr * 5.3 + 40, Y * fr * 5.3 + 40, nz * fr * 5.3 + mo + 40, s2 + 2); mx += bx * .24 * k3; my += by * .24 * k3; mz += bz * .24 * k3
                m = math.sqrt(mx * mx + my * my + mz * mz) + 1e-6; mx, my, mz = mx / m, my / m, mz / m
                gx, gy = mx * c - my * sq * s, mx * s + my * sq * c               # back to the picture
                l = gx * Lx + gy * Ly + mz * Lz + .26 * (X * c - Y * s) * Lx + .26 * (X * s + Y * c) * Ly - shd
                t = 0 if l > .60 else (1 if l > .10 else (2 if l > -.46 else 3))
                b0, b1, b2 = tones[t, 0], tones[t, 1], tones[t, 2]
                if lw > 0 and e < lw * (1.3 - .9 * l):
                    b0, b1, b2 = line[0], line[1], line[2]
                a *= op
                C[y, x, 0] = C[y, x, 0] * (1 - a) + b0 * a; C[y, x, 1] = C[y, x, 1] * (1 - a) + b1 * a; C[y, x, 2] = C[y, x, 2] * (1 - a) + b2 * a
                A[y, x] = A[y, x] + (1 - A[y, x]) * a


def _tidy(C, A, P):
    """what nobody would ink: crumbs along the edge, cracks and pinholes in the body. a gap takes the colour next to it.
    small is measured against the puffs around it, so the thin far end of a trail stays"""
    def small(m, con, share, top):
        n, L, S, c = cv2.connectedComponentsWithStats(m, connectivity=con); k = np.flatnonzero(S[:, 4] < top); k = k[k > 0]
        if not len(k): return None
        r = np.where(np.hypot(c[k, None, 0] - P[None, :, 0], c[k, None, 1] - P[None, :, 1]) < 1.4 * P[None, :, 2], P[None, :, 2], 0).max(1); k = k[S[k, 4] < share * math.pi * r * r]; t = np.zeros(n, bool); t[k] = True; return t[L] if len(k) else None
    z = (A.size / 2073600) ** .5; m = (A > .5).astype(np.uint8); grow = np.ones((3, 3), np.uint8); k = small(m, 8, .16, 1500 * z)
    if k is not None: q = (cv2.dilate(k.astype(np.uint8), grow) > 0) & ((m == 0) | k); A[q] = 0; C[q] = 0; m[k] = 0
    e = int(min(5, .05 * np.median(P[:, 2]))); u = m
    if e > 0: u = cv2.morphologyEx(cv2.copyMakeBorder(m, 9, 9, 9, 9, cv2.BORDER_REPLICATE), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * e + 1, 2 * e + 1)))[9:-9, 9:-9]
    k = small(1 - u, 4, .30, 2600 * z); f = (u > 0) & (m == 0)
    if k is not None: f |= k
    if not f.any(): return
    q = cv2.dilate(f.astype(np.uint8), grow); b = (q > 0) | (A <= .5); g = np.flatnonzero(~b)
    if not len(g): return
    _, N = cv2.distanceTransformWithLabels(b.astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); src = np.zeros(N.max() + 1, np.int64); src[N.ravel()[g]] = g      # nearest solid pixel
    i = np.flatnonzero(f); j = src[N.ravel()[i]]; a_ = A.ravel()[j]; C.reshape(-1, 3)[i] = C.reshape(-1, 3)[j]; A.ravel()[i] = a_


def smoke(puffs, tones, line=None, light=(.55, -.62, .55), lw=0.0, w=W, h=H, soft=0.0, calm=0.0):
    """returns premultiplied colour and alpha. soft: airbrushed edge in px"""
    C = np.zeros((h, w, 3), np.float32); A = np.zeros((h, w), np.float32)
    P = np.asarray(puffs, np.float64)
    if len(P) and P.shape[1] == 9: P = np.concatenate([P, ((P[:, 1] + P[:, 2] * .25) * .9)[:, None]], 1)
    if len(P): _puffs(C, A, np.full((h, w), -1e9, np.float32), P, np.asarray(tones, np.float32), np.asarray(tones[-1] if line is None else line, np.float32), *map(float, light), float(lw), float(calm))
    if len(P): _tidy(C, A, P)
    if soft and len(P): C, A = cv2.GaussianBlur(C, (0, 0), soft), cv2.GaussianBlur(A, (0, 0), soft)
    return C, A


class Plume:
    """a cloud of puffs that is born, billows, rolls and breaks up. px units, seconds."""
    def __init__(s, seed=0): s.r = np.random.default_rng(seed); s.p = []

    def emit(s, n, x, y, vx, vy, r=(20, 60), life=(1.5, 3), sx=20, sy=10, grow=1.6, drag=1.2, rise=0.0, shade=0.0, t=0.0, vj=.35, flat=None):
        for _ in range(n):
            g = s.r; k = g.random()
            s.p.append([x + g.normal() * sx, y + g.normal() * sy, vx * (1 + g.normal() * vj), vy * (1 + g.normal() * vj), g.uniform(*r), g.uniform(*life), t, g.random() * 100,
                        g.uniform(*(flat or (.82, 1.0))), g.normal() * .10 if flat else g.random() * 6.28, 0.0 if flat else g.normal() * .5, grow, drag, rise, shade + g.normal() * .08])

    def step(s, dt, wind=0.0):
        for q in s.p:
            d = math.exp(-q[12] * dt); q[2] = q[2] * d + wind * (1 - d); q[3] = q[3] * d - q[13] * dt; q[0] += q[2] * dt; q[1] += q[3] * dt; q[9] += q[10] * dt

    def draw(s, t, xf=lambda x, y: (x, y, 1.0)):
        o = []
        for q in s.p:
            a = (t - q[6]) / q[5]
            if a < 0 or a >= 1: continue
            x, y, z = xf(q[0], q[1]); r = q[4] * (.35 + (q[11] - .35) * (1 - (1 - a) ** 2.4)) * z
            o.append((x, y, r, q[7] + math.floor(t * 12) * .013, q[8], q[9], q[14], max(0, (a - .42) / .58), 1.0))
        o.sort(key=lambda v: v[1] + v[2] * .25); return shaded(o)


def shaded(o, light=(.62, -.78), k0=.85):
    """puffs hidden from the light by their neighbours fall into shade"""
    if len(o) < 4: return o
    a = np.array(o); q = a[:, :2] + np.array(light) * a[:, 2:3] * 1.15; k = np.exp(-(((q[:, None] - a[None, :, :2]) ** 2).sum(-1)) / (a[None, :, 2] * .95) ** 2) * (a[None, :, 7] < .5); np.fill_diagonal(k, 0)
    a[:, 6] += k0 * np.clip(k.sum(1) * .55, 0, 1) - .16; return [tuple(v) for v in a]


class Cloud3:
    """smoke that lives in the scene: puffs in world space, seen through any camera"""
    def __init__(s, seed=0): s.r = np.random.default_rng(seed); s.p = []

    def emit(s, n, P, V, r=(.6, 1.2), life=(1.5, 3), jp=.3, jv=.3, grow=2.2, drag=1.2, rise=0.0, shade=0.0, t=0.0, flat=None, whole=None):
        """flat: (lo, hi) squash of puffs that hug the ground. whole: share of its life before a puff starts to tear"""
        g = s.r; P, V = np.asarray(P, float), np.asarray(V, float)
        for _ in range(n): s.p.append(dict(P=P + g.normal(size=3) * jp, V=V + g.normal(size=3) * jv * (np.linalg.norm(V) + .5), r=g.uniform(*r), life=g.uniform(*life), t=t, sd=g.random() * 100, sq=g.uniform(*(flat or (.82, 1))), rot=g.normal() * .10 if flat else g.random() * 6.28, spin=0.0 if flat else g.normal() * .4, grow=grow, drag=drag, rise=rise, sh=shade + g.normal() * .08, dis=whole))

    def step(s, dt, wind=(0, 0, 0)):
        w = np.asarray(wind, float)
        for q in s.p: d = math.exp(-q["drag"] * dt); q["V"] = q["V"] * d + w * (1 - d); q["V"][2] += q["rise"] * dt; q["P"] = q["P"] + q["V"] * dt; q["rot"] += q["spin"] * dt

    def draw(s, t, proj, f, light=(.62, -.78), near=1.0, k0=.85, dis=.42, far=1e9, age=(0, 1e9), press=0.0):
        """proj: world -> (x px, y px, distance), f: focal length in px. only puffs between near and far, and of that age in seconds.
        press: nearer than this they spread but no longer swell"""
        A = [q for q in s.p if 0 <= (t - q["t"]) / q["life"] < 1 and age[0] <= t - q["t"] < age[1]]
        s.ages = []
        if not A: return []
        X = proj(np.array([q["P"] for q in A])); o = []
        for q, (x, y, d) in zip(A, X):
            if d < near or d >= far: continue
            a = (t - q["t"]) / q["life"]; r = q["r"] * (.55 + (q["grow"] - .55) * (1 - (1 - a) ** 2.4)) * f / max(d, press); u = q["dis"] or dis
            if r > 1400 or not (-r < x < W + r and -r < y < H + r): continue
            o.append((x, y, r, q["sd"] + math.floor(t * 12) * .013, q["sq"], q["rot"], q["sh"], max(0, (a - u) / (1 - u)), 1.0, -f * math.log(d), t - q["t"]))
        o.sort(key=lambda v: v[9]); s.ages = [v[10] for v in o]; return shaded([v[:10] for v in o], light, k0)


# a ring of wind, seen from above ----------------------------------------------------------
@njit(cache=True, fastmath=True)
def _rin(x, y0, z, q, up, R, hh, wf, lb, t, tear, sd):
    """is there mist at height z above this spot? also the distance behind the front"""
    gy = (y0 + z * up) / q; r = (abs(x) ** 2.4 + abs(gy) ** 2.4) ** (1 / 2.4) + 1e-6; p = r - R      # a little fuller than an ellipse, or its ends look like an eye's
    br = min(.52, max(0.0, (t - .7) * .52))
    if p > wf * (5.0 + 3.2 * br) or p < -lb * 3.4 - wf * 3 * br: return False, p
    a, b = x / r, gy / r; K = 7.5      # br: the tired wall wears through where it is thin, and the wind combs the rest into streaks
    am = .16 + 1.62 * max(0.0, _vn(a * K * .42 + 40, b * K * .42 + 40, t * .45 + 9, sd + 7) - .12) 
    if br > 0: am += br * (1.0 * (_vn(a * K * 1.25 + 60, b * K * 1.25 + 60, t * .30 + 5, sd + 11) - .5) - .22); p -= br * (_vn(a * K * .95 + 70, b * K * .95 + 70, t * .22 + 5, sd + 12) - .5) * wf * 4.0
    e = a * a * a * a; p -= (_vn(a * K * .5 + 40, b * K * .5 + 40, t * .4 + 3, sd + 8) - .5) * wf * 2.0 * (1 - .85 * e) - R * .02 * e * e
    if am <= 0: return False, p
    c0, _, _, _ = _cell(a * K + 40, b * K + 40, z / (hh * 1.5) + t * .7 + 40, sd); c1, _, _, _ = _cell(a * K * 2.4 + 40, b * K * 2.4 + 40, z / (hh * .62) + t * 1.2 + 40, sd + 1); b0, b1 = 1 - min(c0, 1.0), 1 - min(c1, 1.0); F = am * (.42 + .85 * b0 + .42 * b1)
    gap = r * q / math.sqrt(a * a + b * b * q * q) / K; h1 = min(1.0, max(0.0, (gap / 6.5 - 3.0) * .4)); h2 = min(1.0, max(0.0, (gap / 11.0 - 3.0) * .4))      # px between strands: no hair finer than a pencil line
    s = .30 * _vn(a * K * 2.4 + 9, b * K * 2.4 + 9, p / (lb * 2.6) + t * .8, sd + 3) + .36 * (.5 + h1 * (_vn(a * K * 6.5, b * K * 6.5, p / (lb * 2.2) + t * 1.1, sd + 4) - .5)) + .34 * (.5 + h2 * (_vn(a * K * 11.0, b * K * 11.0, p / (lb * 1.8) + t * 1.3, sd + 5) - .5))      # strands drawn out behind
    if br > 0: F *= 1 - br + br * min(1.25, max(0.0, (.45 * s + .55 * _vn(a * K * 9.0, b * K * 9.0, p / (lb * .9) + t * 1.1, sd + 6) - .33 - .16 * br) * 6.5))
    if F <= 0: return False, p
    if p >= 0: u, v = p / (wf * 1.5 * F + 1e-3), z / (hh * 1.35 * F + 1e-3); return u * u + v * v < 1, p
    e = hh * 1.35 * F * math.exp(p / lb) * min(1.2, max(0.0, (s - .33 - tear * .35 + p / lb * .10) * 4.5 + max(0.0, 1 + p / (wf * 1.2)))); return e > z + .4, p


@njit(cache=True, parallel=True, fastmath=True)
def _ring(h, w, st, cx, cy, q, R, hh, wf, lb, t, tear, sd):
    """height map of a wall of mist rolling outward over the ground plane (squash q). each pixel looks down through the wall
    and stops at the first bit of mist. returns height above the trees (0 = none) and the distance behind the front"""
    Z = np.zeros((h // st, w // st), np.float32); D = np.zeros((h // st, w // st), np.float32); up = math.sqrt(1 - q * q); n = 13; top = hh * 2.6
    for j in prange(Z.shape[0]):
        for i in range(Z.shape[1]):
            x = float(i * st - cx); y0 = float(j * st - cy); g0 = y0 / q; g1 = (y0 + top * up) / q; r0 = math.sqrt(x * x + min(g0 * g0, g1 * g1) * (0.0 if g0 * g1 < 0 else 1.0)); r1 = math.sqrt(x * x + max(g0 * g0, g1 * g1))
            if r0 * .94 > R + wf * 7.0 or r1 < R - lb * 3.4 - wf * 3: continue
            for k in range(n + 1):
                z = top * (1 - k / n); ok, p = _rin(x, y0, z, q, up, R, hh, wf, lb, t, tear, sd)
                if ok:
                    lo, hi = z, z + top / n
                    for _ in range(4):
                        m = (lo + hi) * .5; o2, p2 = _rin(x, y0, m, q, up, R, hh, wf, lb, t, tear, sd)
                        if o2: lo = m; p = p2
                        else: hi = m
                    Z[j, i] = lo + .5; D[j, i] = p; break
    return Z, D


def ring(cx, cy, q, R, hh, wf, lb, t, tear=0.0, seed=3, tones=((1.0, .965, .86), (.93, .90, .82), (.74, .78, .79), (.58, .66, .72)), w=W, h=H):
    """flat-toned mist wall: premultiplied colour, alpha"""
    if R < 520 and w == W:                                                  # a small ring is drawn large and reduced, like a small drawing under the camera
        k = 3 if R < 260 else 2; S = int(R * 1.1 + wf * 8 + 40); x0, y0 = int(cx) - S, int(cy) - S; C, A = ring((cx - x0) * k, (cy - y0) * k, q, R * k * 1.0, hh * k, wf * k, lb * k, t, tear, seed, tones, 2 * S * k, 2 * S * k)
        M = np.float32([[1, 0, x0], [0, 1, y0]]); return tuple(cv2.warpAffine(cv2.resize(v, (2 * S, 2 * S), interpolation=cv2.INTER_AREA), M, (w, h)) for v in (C, A))
    Z, D = _ring(h, w, 1, float(cx), float(cy), q, float(R), hh, wf, lb, t, tear, seed); a = (Z > 0).astype(np.float32); A, Z = (cv2.resize(v, (w // 2, h // 2), interpolation=cv2.INTER_AREA) for v in (a, Z))
    V = cv2.GaussianBlur(A, (0, 0), 1.7) + 1e-4; B = cv2.GaussianBlur(Z, (0, 0), 1.7) / V; gx = cv2.Sobel(B, cv2.CV_32F, 1, 0, ksize=5) / 128; gy = cv2.Sobel(B, cv2.CV_32F, 0, 1, ksize=5) / 128
    m = np.sqrt(gx * gx + gy * gy + .5); l = (-gx * .90 + gy * .10) / m + B / (hh * 1.5) * .62 - .30; l = cv2.GaussianBlur(l * A, (0, 0), 1.4) / V; l = cv2.resize(l, (w, h), interpolation=cv2.INTER_CUBIC); T = np.asarray(tones, np.float32); C = np.where((l > .42)[..., None], T[0], np.where((l > .05)[..., None], T[1], np.where((l > -.42)[..., None], T[2], T[3])))
    a = cv2.GaussianBlur(a * np.interp(D / lb, [-2.2, -1.2, -.55, -.2], [.16, .42, .80, 1.0]).astype(np.float32), (0, 0), .85); return cv2.GaussianBlur(C, (0, 0), .8) * a[..., None], a


# pouring soil --------------------------------------------------------------------------
@njit(cache=True, fastmath=True)
def _grains(C, A, G, cols):
    """G rows: x y vx vy size tone. fine earth falls as thin dashes, clods as rough chips that turn"""
    h, w = A.shape
    for i in range(len(G)):
        x0, y0, vx, vy, r, tn = G[i]; t = int(tn); v = math.sqrt(vx * vx + vy * vy) + 1e-6; dx, dy = vx / v, vy / v; chip = r > 1.9
        L = 0.0 if chip else r * 2 + v * .013; m = r * 1.5 + 1.5; x1, y1 = x0 - dx * L, y0 - dy * L; an = y0 * .013 + i * 1.7; ca, sa = math.cos(an), math.sin(an)
        ya, yb = int(max(0, min(y0, y1) - m)), int(min(h - 1, max(y0, y1) + m)); xa, xb = int(max(0, min(x0, x1) - m)), int(min(w - 1, max(x0, x1) + m))
        for y in range(ya, yb + 1):
            for x in range(xa, xb + 1):
                ex, ey = x - x0, y - y0
                if chip:
                    # small rounded clod, no two alike
                    p, q = ex * ca + ey * sa, (-ex * sa + ey * ca) * (1.15 + .5 * math.sin(i * 2.3)); e = 9.0
                    for k in range(7):
                        f = k * .8976 + .22 * math.sin(i * 1.1 + k * 2.7); e = min(e, r * (.88 + .15 * math.sin(i * 3.1 + k * 4.1)) - p * math.cos(f) - q * math.sin(f))
                    a = e + .5; k0 = .72 if p * .6 + q > r * .1 else 1.0
                else:
                    q = -(ex * dx + ey * dy); p = abs(-ex * dy + ey * dx); u = q / L; k0 = 1.0
                    if u < 0 or u > 1: continue
                    a = r * .62 * math.sin(3.1416 * min(1.0, u * .8 + .16)) - p + .5; a = min(a, .85)
                if a <= 0: continue
                a = min(a, 1.0)
                for k in range(3): C[y, x, k] = C[y, x, k] * (1 - a) + cols[t, k] * k0 * a
                A[y, x] += (1 - A[y, x]) * a


class Soil:
    """earth running off an edge: ragged streams of grains, stray clods, a thin veil of dust. px, seconds"""
    def __init__(s, seed=0, g=980.): s.r = np.random.default_rng(seed); s.G = np.zeros((0, 6)); s.g = g; s.d = Plume(seed + 5)

    def emit(s, n, a, b, v=(0, 50), size=(.9, 5.0), t=0.0, k=5, ph=0.0, dust=.4, drop=(-4, 8)):
        r = s.r; n = int(n) + (r.random() < n % 1)
        if n <= 0: return
        j = r.integers(0, k, n); c = (j + .5) / k + .42 / k * np.sin(t * (1.1 + .37 * j) + j * 2.1 + ph); u = np.where(r.random(n) < .82, c + r.normal(size=n) * .13 / k, r.random(n)).clip(0, 1)
        z = size[0] + (size[1] - size[0]) * r.random(n) ** 5.5; q = r.random(n) / 24; vx = v[0] + r.normal(size=n) * 24; vy = v[1] * r.uniform(.2, 1.6, n)
        x = a[0] + (b[0] - a[0]) * u + vx * q; y = a[1] + (b[1] - a[1]) * u + r.uniform(*drop, n) + vy * q + .5 * s.g * q * q
        s.G = np.concatenate([s.G, np.stack([x, y, vx, vy + s.g * q, z, r.choice(3, n, p=(.52, .33, .15))], 1)])
        if r.random() < dust: u = r.random(); s.d.emit(1, a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + 20, v[0] * .5, 250, (14, 40), (.8, 1.7), 16, 10, 1.7, 1.1, -30, -.05, t, .3)

    def step(s, dt, wind=0.0, floor=1e9):
        G = s.G
        if len(G): G[:, 3] += s.g * dt; G[:, 3] = np.minimum(G[:, 3], 560 + 190 * G[:, 4]); G[:, 2] += (wind - G[:, 2]) * dt * .8 / G[:, 4]; G[:, :2] += G[:, 2:4] * dt; s.G = G[G[:, 1] < floor]
        s.d.step(dt, wind)

    def draw(s, t, cols=((.36, .25, .20), (.55, .39, .27), (.80, .60, .38)), veil=((.86, .72, .52), (.74, .60, .45), (.60, .49, .40), (.50, .41, .37)), op=.42, w=W, h=H): return soil(s.G, s.d.draw(t), cols, veil, op, w, h)


def soil(G, puffs, cols, veil, op=.42, w=W, h=H):
    C, A = smoke(puffs, veil, w=w, h=h, soft=5.0); C *= op; A *= op; _grains(C, A, np.asarray(G, np.float64), np.asarray(cols, np.float32)); return C, A


# leaves -----------------------------------------------------------------------------------
LEAF_SH = np.array([(0, 0), (.16, -.17), (.42, -.245), (.70, -.16), (1, 0), (.72, .15), (.42, .235), (.16, .16)], float) - [.5, 0]


class Leaves:
    """tumbling leaves with weight: swing, stall, slip. positions in px, drawn on twos"""
    def __init__(s, n, seed=1, box=(0, -200, W, H), size=(9, 20), vy=(60, 120), vx=(-40, 20), pal=None, swirl=60, spiral=0.0, centre=(960, 0)):
        g = s.r = np.random.default_rng(seed); s.n = n
        s.x = g.uniform(box[0], box[2], n); s.y = g.uniform(box[1], box[3], n); s.z = g.uniform(*size, n); s.vy = g.uniform(*vy, n); s.vx = g.uniform(*vx, n)
        s.ph = g.random(n) * 6.28; s.w = g.uniform(1.6, 3.4, n); s.sw = swirl * g.uniform(.5, 1.4, n); s.a = g.random(n) * 6.28; s.wa = g.normal(0, 2.2, n)
        s.pal = np.asarray(pal if pal is not None else [(.55, .70, .28), (.74, .76, .32), (.86, .66, .28), (.40, .58, .26)], float); s.c = g.integers(0, len(s.pal), n)
        s.box, s.spiral, s.ce = box, spiral, centre; s.t0 = g.random(n) * 100

    def pos(s, t):
        tt = t + s.t0 * 0; q = s.ph + s.w * tt
        x = s.x + s.vx * tt + s.sw * np.sin(q); y = s.y + s.vy * tt + .32 * s.sw * np.cos(2 * q)
        if s.spiral:
            r = (s.x - s.ce[0]) * (.55 + .45 * np.exp(-tt * .10)); an = s.ph + tt * s.spiral * (.7 + .6 * (s.w / 3.4))
            x = s.ce[0] + r * np.cos(an) + .15 * s.sw * np.sin(q); y = s.y + s.vy * tt + r * .16 * np.sin(an); s.dep = np.sin(an)
        return x, y, q

    def draw(s, t, lit=1.0, tint=(1, 1, 1), line=(.20, .17, .12), w=W, h=H, big=15, shade=(.62, .70, .74), wrap=False):
        m = np.zeros((h * 2, w * 2, 4), np.uint8); x, y, q = s.pos(t); ti = np.asarray(tint, float); X = []
        if wrap: x = (x - s.box[0]) % (s.box[2] - s.box[0]) + s.box[0]; y = (y - s.box[1]) % (s.box[3] - s.box[1]) + s.box[1]
        for i in range(s.n):
            if not (-60 < x[i] < w + 60 and -60 < y[i] < h + 60): continue
            z = s.z[i]; an = s.a[i] + s.wa[i] * t * .5 + .9 * math.sin(q[i]); f = math.cos(q[i] * 1.27 + s.ph[i]); f = math.copysign(max(abs(f), .14), f); c, si = math.cos(an), math.sin(an)
            P = LEAF_SH * [z, z * f]; P[:, 1] += np.sin((P[:, 0] / z + .5) * np.pi) * z * .10
            P = P @ np.array([[c, si], [-si, c]]) + [x[i], y[i]]
            col = s.pal[s.c[i]] * ti * (lit if f > 0 else np.asarray(shade)); k = lambda C: tuple(int(v) for v in (np.clip(C[::-1], 0, 1) * 255)) + (255,)
            poly = [(P * 32).astype(np.int32)]; cv2.fillPoly(m, poly, k(col), cv2.LINE_AA, 4)
            if z > big * .75:
                half = [np.concatenate([P[:5], P[:1]])]; cv2.fillPoly(m, [(half[0] * 32).astype(np.int32)], k(col * [.80, .86, .88]), cv2.LINE_AA, 4)
            if z > big:
                cv2.polylines(m, poly, True, k(np.asarray(line)), 2 if z < 26 else 3, cv2.LINE_AA, 4); cv2.line(m, tuple((P[0] * 32).astype(int)), tuple((P[4] * 32).astype(int)), k(np.asarray(line)), 2, cv2.LINE_AA, 4)
        o = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        return o[..., 2::-1] * 1.0, o[..., 3]


# strokes ------------------------------------------------------------------------------------
@njit(cache=True, fastmath=True)
def _stroke(A, S, Wd, O):
    h, w = A.shape
    for i in range(S.shape[0]):
        x0, y0, x1, y1 = S[i]; r = max(Wd[i, 0], Wd[i, 1]) * .5 + 1
        ya, yb = int(max(0, min(y0, y1) - r)), int(min(h - 1, max(y0, y1) + r + 1)); xa, xb = int(max(0, min(x0, x1) - r)), int(min(w - 1, max(x0, x1) + r + 1))
        dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy + 1e-6
        for y in range(ya, yb + 1):
            for x in range(xa, xb + 1):
                t = ((x - x0) * dx + (y - y0) * dy) / L2; t = 0. if t < 0 else (1. if t > 1 else t); ex, ey = x - x0 - t * dx, y - y0 - t * dy
                v = ((Wd[i, 0] * (1 - t) + Wd[i, 1] * t) * .5 + .5 - math.sqrt(ex * ex + ey * ey)); v = (1. if v > 1 else v) * O[i]
                if v > A[y, x]: A[y, x] = v


def strokes(paths, w=W, h=H):
    """paths: [(xy (n,2), max width, opacity)] tapered at both ends"""
    A = np.zeros((h, w), np.float32); S, D, O = [], [], []
    for P, wd, op in paths:
        P = np.asarray(P, float); n = len(P); u = np.linspace(0, 1, n); q = wd * np.sin(np.pi * u) ** .7
        S.append(np.concatenate([P[:-1], P[1:]], 1)); D.append(np.stack([q[:-1], q[1:]], 1)); O.append(np.full(n - 1, op))
    if S: _stroke(A, np.concatenate(S), np.concatenate(D), np.concatenate(O))
    return A


# jets ------------------------------------------------------------------------------------------
@njit(cache=True, parallel=True, fastmath=True)
def _jet(h, w, x0, y0, dx, dy, L, R0, R1, t, sd, hot):
    """0 outside, 1 outer flame, 2 middle, 3 core. long tongues drawn along the blast, torn at the end"""
    o = np.zeros((h, w), np.float32); m = math.hypot(dx, dy); dx /= m; dy /= m
    for y in prange(h):
        for x in range(w):
            a = (x - x0) * dx + (y - y0) * dy
            if a < -R0 * .25 or a > L * 1.2: continue
            b = -(x - x0) * dy + (y - y0) * dx; U = max(a / L, 0.0); D = max(a / R0, 0.0); r = R0 + (R1 - R0) * min(1.0, D / 5)
            c = b / r                                                   # streaks fan out with the flame
            if abs(c) > 1.7: continue
            n = .46 * _vn(c * 3.0 + 7, D * .52 - t * 8.5, sd, 3) + .33 * _vn(c * 7.5, D * .95 - t * 14.0, sd + 3, 4) + .21 * _vn(c * 17., D * 1.6 - t * 21., sd + 5, 5)
            q = abs(c) + (n - .5) * (.55 + 1.15 * min(1.0, D * .22)) + max(0.0, U - .55) * 2.0
            if a < 0: q += (a / (R0 * .25)) ** 2
            v = min(1.0, max(0.0, 1.2 - (a - hot) / (R0 * .9))) if hot > 0 else 0.0      # white-hot for its first `hot` px
            o[y, x] = 0 if q > .92 else (1 if q > .70 + .215 * v else (2 if q > .44 + .46 * v else 3))
    return o


def jet(x, y, dx, dy, L, R0, R1, t, seed=0, cols=((1., .62, .22), (1., .86, .46), (1., .99, .90)), w=W, h=H, hot=0.0):
    o = _jet(h, w, float(x), float(y), float(dx), float(dy), float(L), float(R0), float(R1), float(t), float(seed), float(hot))
    o2 = cv2.GaussianBlur(o, (0, 0), 1.0); c = np.zeros((h, w, 3), np.float32); A = np.clip(o2 * 1.6, 0, 1)
    a2, a3 = sm(1.2, 1.7, o2)[..., None], sm(2.2, 2.7, o2)[..., None]; C = np.float32(cols[0]) * (1 - a2) + np.float32(cols[1]) * a2; C = C * (1 - a3) + np.float32(cols[2]) * a3
    return C * A[..., None], A


def motes(t, n=90, seed=3, box=(0, 0, W, H), r=(1.0, 2.6), drift=(9, -6), w=W, h=H):
    """dust floating in the light"""
    g = np.random.default_rng(seed); x = g.uniform(box[0], box[2], n) + drift[0] * t * g.uniform(.4, 1.6, n) + 14 * np.sin(t * g.uniform(.3, .9, n) + g.random(n) * 6)
    y = g.uniform(box[1], box[3], n) + drift[1] * t * g.uniform(.4, 1.6, n) + 10 * np.cos(t * g.uniform(.3, .8, n) + g.random(n) * 6); q = g.uniform(*r, n); tw = .45 + .55 * np.sin(t * g.uniform(.8, 2.4, n) + g.random(n) * 6) ** 2
    A = np.zeros((h, w), np.float32); x = (x - box[0]) % (box[2] - box[0]) + box[0]; y = (y - box[1]) % (box[3] - box[1]) + box[1]
    _stroke(A, np.stack([x, y, x + .1, y], 1), np.stack([q * 2, q * 2], 1), tw)
    return cv2.GaussianBlur(A, (0, 0), .7) * 1.2
