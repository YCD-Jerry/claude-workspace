"""Effects animation, drawn flat like the cels: smoke, soil, leaves, jets, wind."""
import numpy as np, cv2, math
from numba import njit, prange
from geo import _vn
from comp import W, H, sm


# smoke ------------------------------------------------------------------------------
@njit(cache=True, fastmath=True)
def _puffs(C, A, P, tones, line, Lx, Ly, Lz, lw):
    """P rows: x y r seed squash rot shade dissolve alpha.  tones: 4 flat colours light->dark"""
    h, w = A.shape
    for i in range(P.shape[0]):
        x0, y0, r, sd, sq, rot, shd, dis, op = P[i]
        if r < .8 or op <= 0: continue
        R = r * 1.35 + 2; ya, yb = int(max(0, y0 - R)), int(min(h - 1, y0 + R + 1)); xa, xb = int(max(0, x0 - R)), int(min(w - 1, x0 + R + 1))
        c, s = math.cos(rot), math.sin(rot); s1 = int(sd * 1000) % 9973
        for y in range(ya, yb + 1):
            for x in range(xa, xb + 1):
                dx, dy = x - x0, y - y0; u, v = (dx * c + dy * s), (-dx * s + dy * c) / sq
                q = math.sqrt(u * u + v * v)
                if q > R: continue
                iu, iv = u / (q + 1e-6), v / (q + 1e-6)
                # scalloped outline: big lobes and small ones
                lob = 1 + .30 * (_vn(iu * 1.6 + 9, iv * 1.6 + 9, sd, s1) - .5) + .16 * (_vn(iu * 4.2 + 9, iv * 4.2 + 9, sd, s1 + 1) - .5)
                e = (r * lob - q)
                a = e + .5
                if a <= 0: continue
                a = 1.0 if a > 1 else a
                if dis > 0:
                    # breaks up into holes and shreds as it thins out
                    n = .62 * _vn(u / r * 2.3 + 5, v / r * 2.3 + 5, sd + 3, s1 + 2) + .38 * _vn(u / r * 6.1, v / r * 6.1, sd + 5, s1 + 3)
                    k = (n + (1 - q / (r * lob)) * .55 - dis * 1.25) * r * .5
                    if k <= 0: continue
                    if k < 1: a *= k
                d = q / (r * lob); nz = math.sqrt(max(0.0, 1 - d * d)); wob = _vn(u / r * 2.7 + 3, v / r * 2.7 + 3, sd + 1, s1 + 4) - .5
                l = (dx / r) * Lx + (dy / r) * Ly + nz * Lz + wob * .55 - shd
                t = 0 if l > .42 else (1 if l > -.02 else (2 if l > -.52 else 3))
                b0, b1, b2 = tones[t, 0], tones[t, 1], tones[t, 2]
                if lw > 0 and e < lw * (1.3 - .9 * l):
                    b0, b1, b2 = line[0], line[1], line[2]
                a *= op
                C[y, x, 0] = C[y, x, 0] * (1 - a) + b0 * a; C[y, x, 1] = C[y, x, 1] * (1 - a) + b1 * a; C[y, x, 2] = C[y, x, 2] * (1 - a) + b2 * a
                A[y, x] = A[y, x] + (1 - A[y, x]) * a


def smoke(puffs, tones, line=None, light=(.55, -.62, .55), lw=0.0, w=W, h=H):
    """returns premultiplied colour and alpha"""
    C = np.zeros((h, w, 3), np.float32); A = np.zeros((h, w), np.float32)
    P = np.asarray(puffs, np.float64)
    if len(P): _puffs(C, A, P, np.asarray(tones, np.float32), np.asarray(tones[-1] if line is None else line, np.float32), *map(float, light), float(lw))
    return C, A


class Plume:
    """a cloud of puffs that is born, billows, rolls and breaks up. px units, seconds."""
    def __init__(s, seed=0): s.r = np.random.default_rng(seed); s.p = []

    def emit(s, n, x, y, vx, vy, r=(20, 60), life=(1.5, 3), sx=20, sy=10, grow=1.6, drag=1.2, rise=0.0, shade=0.0, t=0.0, vj=.35):
        for _ in range(n):
            g = s.r; k = g.random()
            s.p.append([x + g.normal() * sx, y + g.normal() * sy, vx * (1 + g.normal() * vj), vy * (1 + g.normal() * vj), g.uniform(*r), g.uniform(*life), t, g.random() * 100,
                        g.uniform(.82, 1.0), g.random() * 6.28, g.normal() * .5, grow, drag, rise, shade + g.normal() * .08])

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
        o.sort(key=lambda v: v[1] + v[2] * .25)
        return o


# pouring soil --------------------------------------------------------------------------
@njit(cache=True, parallel=True, fastmath=True)
def _pour(h, w, S, t):
    """S rows: x0 y0 x1 y1 (lip of the pour), length, strength, seed. value 0..1 = light/dark soil"""
    A = np.zeros((h, w), np.float32); T = np.zeros((h, w), np.float32)
    for x in prange(w):
        for i in range(S.shape[0]):
            x0, y0, x1, y1, L, k, sd = S[i]
            if k <= 0: continue
            lo, hi = min(x0, x1), max(x0, x1); m = 6 + L * .03
            if x < lo - m or x > hi + m: continue
            u = (x - x0) / (x1 - x0 + 1e-6); u = 0.0 if u < 0 else (1.0 if u > 1 else u); top = y0 + (y1 - y0) * u
            ed = 1.0 if lo <= x <= hi else 1 - (lo - x if x < lo else x - hi) / m
            for y in range(int(max(0, top)), int(min(h, top + L))):
                d = (y - top) / L; fall = math.sqrt(d + .02)
                X = x + (d * 10) * (_vn(x * .02, y * .006, t, 5) - .5) * 3
                n = .55 * _vn(X * .085, fall * 7.5 - t * 3.4, sd, 11) + .30 * _vn(X * .23, fall * 15 - t * 7.0, sd, 12) + .15 * _vn(X * .6, fall * 34 - t * 15, sd, 13)
                th = 1.02 - k * ed * (.62 - .42 * d)
                if n > th:
                    v = min(1.0, (n - th) * 28)
                    if v > A[y, x]:
                        A[y, x] = v; T[y, x] = 1.0 if _vn(X * .05, fall * 5 - t * 3.2, sd + 4, 14) > .52 else 0.0
    return A, T


def pour(S, t, light=(.50, .37, .26), dark=(.31, .22, .17), w=W, h=H):
    if len(S) == 0: return np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)
    A, T = _pour(h, w, np.asarray(S, np.float64), float(t))
    return (np.float32(light) * T[..., None] + np.float32(dark) * (1 - T[..., None])) * A[..., None], A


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
def _jet(h, w, x0, y0, dx, dy, L, R0, R1, t, sd, k):
    """0 outside, 1 outer flame, 2 middle, 3 core: jagged tongues that tear off at the end"""
    o = np.zeros((h, w), np.float32); m = math.hypot(dx, dy); dx /= m; dy /= m
    for y in prange(h):
        for x in range(w):
            a = (x - x0) * dx + (y - y0) * dy
            if a < -R0 * .3 or a > L * 1.25: continue
            b = -(x - x0) * dy + (y - y0) * dx; u = a / L; U = max(u, 0.0)
            r = R0 + (R1 - R0) * (U ** .6) if u < .35 else (R0 + (R1 - R0) * (.35 ** .6)) * max(0.0, 1 - (u - .35) / .80) ** .55
            n = .6 * _vn(b / R1 * 1.6 + 7, u * 3.2 - t * 5.5, sd, 3) + .4 * _vn(b / R1 * 4.0, u * 8.0 - t * 11.0, sd + 3, 4)
            q = abs(b) / (r + 1e-6) + (n - .5) * (.35 + 1.5 * U) + max(0.0, U - .62) * 1.35
            if a < 0: q += (a / (R0 * .3)) ** 2
            o[y, x] = 0 if q > 1 else (1 if q > .70 else (2 if q > .40 else 3))
    return o


def jet(x, y, dx, dy, L, R0, R1, t, seed=0, cols=((1., .62, .22), (1., .86, .46), (1., .99, .90)), w=W, h=H):
    o = _jet(h, w, float(x), float(y), float(dx), float(dy), float(L), float(R0), float(R1), float(t), float(seed), 1.0)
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
