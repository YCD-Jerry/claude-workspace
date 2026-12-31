"""Effects animation, drawn flat like the cels. Each returns (colour, alpha): lay it with  a = over(a, *fx.smoke(...))
embers and fireflies return light: add it. Colours 0..1, sizes in pixels, times in seconds. Draw on twos: ask for t = f // 2 / 12, not f / 24.

  Plume, Cloud3 + smoke   smoke, dust, steam, cloud: few big overlapping puffs. Many small ones look like popcorn
  Soil, Leaves, jet       falling earth; leaves, petals, paper; flames
  rain, snow, embers, motes, ripples, windlines, strokes"""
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


def _un(C, A): return C / np.maximum(A, 1e-4)[..., None], A


def _smoke(puffs, tones, line=None, light=(.55, -.62, .55), lw=0.0, w=W, h=H, soft=2.2, calm=.65):
    C = np.zeros((h, w, 3), np.float32); A = np.zeros((h, w), np.float32)
    P = np.asarray(puffs, np.float64)
    if len(P) and P.shape[1] == 9: P = np.concatenate([P, ((P[:, 1] + P[:, 2] * .25) * .9)[:, None]], 1)
    if len(P): _puffs(C, A, np.full((h, w), -1e9, np.float32), P, np.asarray(tones, np.float32), np.asarray(tones[-1] if line is None else line, np.float32), *map(float, light), float(lw), float(calm))
    if len(P): _tidy(C, A, P)
    if soft and len(P): C, A = cv2.GaussianBlur(C, (0, 0), soft), cv2.GaussianBlur(A, (0, 0), soft)
    return C, A


def smoke(puffs, tones, line=None, light=(.55, -.62, .55), lw=0.0, w=W, h=H, soft=2.2, calm=.65):
    """puffs: what Plume.draw or Cloud3.draw return. tones: four flat colours, light to dark. light: towards the light, y down. lw: outline in px, 0 for none.
    calm 0..1: broad shapes instead of many small lumps. soft: airbrushed edge in px"""
    return _un(*_smoke(puffs, tones, line, light, lw, w, h, soft, calm))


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
    C, A = _smoke(puffs, veil, w=w, h=h, soft=5.0, calm=0.0); C *= op; A *= op; _grains(C, A, np.asarray(G, np.float64), np.asarray(cols, np.float32)); return _un(C, A)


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
        return _un(o[..., 2::-1] * 1.0, o[..., 3])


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
    """alpha only. paths: [(xy (n,2), max width, opacity)] tapered at both ends"""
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
    return C, A


def motes(t, n=90, seed=3, box=(0, 0, W, H), r=(1.0, 2.6), drift=(9, -6), w=W, h=H):
    """alpha of dust floating in the light:  a = a + motes(t)[..., None] * colour * light"""
    g = np.random.default_rng(seed); x = g.uniform(box[0], box[2], n) + drift[0] * t * g.uniform(.4, 1.6, n) + 14 * np.sin(t * g.uniform(.3, .9, n) + g.random(n) * 6)
    y = g.uniform(box[1], box[3], n) + drift[1] * t * g.uniform(.4, 1.6, n) + 10 * np.cos(t * g.uniform(.3, .8, n) + g.random(n) * 6); q = g.uniform(*r, n); tw = .45 + .55 * np.sin(t * g.uniform(.8, 2.4, n) + g.random(n) * 6) ** 2
    A = np.zeros((h, w), np.float32); x = (x - box[0]) % (box[2] - box[0]) + box[0]; y = (y - box[1]) % (box[3] - box[1]) + box[1]
    _stroke(A, np.stack([x, y, x + .1, y], 1), np.stack([q * 2, q * 2], 1), tw)
    return cv2.GaussianBlur(A, (0, 0), .7) * 1.2

# weather and small light -----------------------------------------------------------------------
def rain(t, n=420, wind=.12, speed=2600., col=(.86, .92, .98), op=.34, seed=5, floor=None, w=W, h=H):
    """three depths of falling strokes, new places on every drawing: the eye reads rain, not lines that travel. floor: (y0, y1) band of ground where drops burst"""
    k = int(round(t * 12)); L = []; g = np.random.default_rng(seed * 1009 + k)
    for d, (m, ln, wd, o) in enumerate(((.55, 46, 1.1, .45), (.30, 92, 1.7, .75), (.15, 190, 2.8, 1.0))):
        q = int(n * m); x, y, s = g.uniform(-60, w + 60, q), g.uniform(-160, h, q), ln * g.uniform(.6, 1.3, q); L += [(np.stack([x[i] + wind * s[i] * np.linspace(0, 1, 5), y[i] + s[i] * np.linspace(0, 1, 5)], 1), wd, o * op * g.uniform(.6, 1)) for i in range(q)]
    if floor:
        for i in range(int(n * .22)):
            x, y = g.uniform(0, w), g.uniform(*floor); z = 3 + 13 * (y - floor[0]) / max(1, floor[1] - floor[0]); a = np.linspace(-.9, .9, 7)
            if g.random() < .55: L.append((np.stack([x + z * np.sin(a), y + z * .34 * -np.cos(a)], 1), 1.2 + z * .07, op * 1.2))
            else: L += [(np.array([[x, y], [x + z * u, y - z * v]]), 1.2 + z * .06, op * 1.3) for u, v in ((-.6, .7), (.1, 1.0), (.65, .6))]
    A = strokes(L, w, h); return np.float32(col), A


def snow(t, n=520, wind=30., fall=70., col=(.99, .99, 1.), seed=6, size=(1.2, 7.5), w=W, h=H):
    """flakes at every depth: the near ones large, soft and quick"""
    g = np.random.default_rng(seed); z = g.random(n) ** 3.2; r = size[0] + (size[1] - size[0]) * z; v = .5 + 1.5 * z; p = g.random(n) * 6.28; x = (g.uniform(0, w, n) + wind * v * t + 16 * v * np.sin(t * g.uniform(.7, 1.6, n) + p)) % (w + 80) - 40; y = (g.uniform(0, h, n) + fall * v * t) % (h + 80) - 40; A = np.zeros((h, w), np.float32)
    far = z < .35
    for m, b in ((far, .6), (~far, 1.9)): Q = np.zeros((h, w), np.float32); _stroke(Q, np.stack([x[m], y[m], x[m] + .1, y[m]], 1), np.stack([r[m] * 2, r[m] * 2], 1), g.uniform(.65, 1, m.sum())); A = np.maximum(A, cv2.GaussianBlur(Q, (0, 0), b))
    return np.float32(col), A


def embers(t, x, y, n=60, rise=(90, 260), spread=60, life=(.8, 2.4), wind=20., cols=((1., .93, .62), (1., .62, .22), (.86, .26, .10)), size=(1.4, 4.2), seed=8, t0=0.0, t1=1e9, w=W, h=H):
    """sparks that go up from a fire, wander, cool and go out. add the picture to the frame, and a blurred copy for the glow"""
    g = np.random.default_rng(seed); C = np.zeros((h, w, 3), np.float32); L = g.uniform(*life, n); s = g.random(n) * L; q = g.uniform(*rise, n); a, b = g.random(n) * 6.28, g.uniform(1.5, 4, n); u0 = g.normal(size=n) * spread * .3; z = g.uniform(*size, n)
    for i in range(n):
        k = (t - s[i]) // L[i]; u = (t - s[i]) - k * L[i]; born = s[i] + k * L[i]
        if born < t0 or born > t1: continue
        f = u / L[i]; pos = lambda u: (x + u0[i] * (1 + 2 * u / L[i]) + wind * u + spread * .22 * math.sin(b[i] * u + a[i] + k) * min(1, u * 2), y - q[i] * u + 9 * math.sin(b[i] * 2 * u + a[i])); P = np.array([pos(max(0, u - d)) for d in (0, .025, .05)]); c = np.float32(cols[min(len(cols) - 1, int(f * len(cols)))]); A = np.zeros((1, 1), np.float32); r = z[i] * (1 - f) ** .6
        x0, y0 = int(P[:, 0].min() - 8), int(P[:, 1].min() - 8); x1, y1 = int(P[:, 0].max() + 9), int(P[:, 1].max() + 9); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
        if x1 <= x0 or y1 <= y0: continue
        A = np.zeros((y1 - y0, x1 - x0), np.float32); _stroke(A, np.concatenate([P[:-1], P[1:]], 1) - [x0, y0, x0, y0], np.full((2, 2), r), np.full(2, 1.0)); C[y0:y1, x0:x1] = np.maximum(C[y0:y1, x0:x1], c * A[..., None])
    return C


def fireflies(t, n=26, box=(0, 0, W, H), r=(2., 5.), col=(1., .92, .48), seed=9, w=W, h=H):
    """little lamps that drift and breathe: light to be added to the frame"""
    g = np.random.default_rng(seed); p, q = g.random((2, n)) * 6.28, g.uniform(.16, .5, (2, n)); a = g.uniform(30, 120, (2, n)); x = g.uniform(box[0], box[2], n) + a[0] * np.sin(t * q[0] + p[0]) + .4 * a[0] * np.sin(t * q[0] * 2.7 + p[1]); y = g.uniform(box[1], box[3], n) + .6 * a[1] * np.sin(t * q[1] + p[1]); b = np.clip(np.sin(t * g.uniform(.8, 1.7, n) + p[0]) * 1.3, 0, 1) ** 1.4; A = np.zeros((h, w), np.float32); z = g.uniform(*r, n); m = b > .02
    _stroke(A, np.stack([x, y, x + .1, y], 1)[m], np.stack([z * 2, z * 2], 1)[m], b[m]); G = cv2.GaussianBlur(A, (0, 0), 14) * 5 + cv2.GaussianBlur(A, (0, 0), 40) * 9; return np.float32(col) * G[..., None] * .55 + cv2.GaussianBlur(A, (0, 0), .8)[..., None] * np.float32([1., 1., .86])


def ripples(t, hits, squash=.28, speed=70., life=1.6, col=(.95, .98, 1.), wd=2.4, w=W, h=H):
    """rings on water. hits: [(x, y, time, strength)]"""
    L = []
    for i, (x, y, t0, k) in enumerate(hits):
        for j in range(3):
            u = (t - t0 - j * .16) / life
            if not 0 < u < 1: continue
            r = speed * k * life * (1 - (1 - u) ** 1.7); a = np.linspace(0, 6.283, 61)
            for m in range(4): q = a[int(m * 15 + 2 + 3 * math.sin(i + m + j)):int(m * 15 + 14 - 9 * u)]; len(q) > 2 and L.append((np.stack([x + r * np.cos(q), y + squash * r * np.sin(q)], 1), wd * k * (1 - .6 * u), (1 - u) * (.95 - .2 * j)))
    A = strokes(L, w, h); return np.float32(col), A


def windlines(t, n=7, seed=4, box=(0, 0, W, H), length=(380, 900), speed=1500., wd=2.6, op=.55, col=(1., 1., 1.), slope=-.05, curl=.5, w=W, h=H):
    """wind as an animator draws it: a few long tapering lines that race through, some with a loop at the end. Negative speed: to the left. Sparing: it is an accent"""
    g = np.random.default_rng(seed); L = []
    for i in range(n):
        T0, D, y0, l = g.uniform(0, 1.6), g.uniform(1.4, 2.4), g.uniform(box[1], box[3]), g.uniform(*length); u = ((t + T0) % D) / D; x = box[0] - l + u * D * abs(speed) * g.uniform(.8, 1.2)
        s = np.linspace(0, 1, 60); X = x + s * l; Y = y0 + slope * (X - box[0]) + 16 * np.sin(s * 5 + i * 2 + t * 2); 
        if g.random() < curl: k = np.clip((s - .72) / .28, 0, 1); a = k * 6.6; R = 46 * (1 - .45 * k); X += R * np.sin(a) * (k > 0) - k * l * .28; Y -= R * (1 - np.cos(a))
        L.append((np.stack([w - X if speed < 0 else X, Y], 1), wd * g.uniform(.6, 1.2), op * math.sin(math.pi * min(1, max(0, u)))))
    A = strokes(L, w, h); return np.float32(col), A
