"""The bluetail: a small round bird, blue back, orange flank, white belly.
Faces -Y like the robot, stands on its toes at z = 0, about 1 unit long; scale on placement.
Body and head are one soft form; the plumage is painted per pixel in plumage(), called by cel."""
import numpy as np, math
from geo import *

BB, BO, BW, BD, BF, BK, BP, BG, BL = 21, 22, 23, 24, 25, 26, 27, 28, 29      # blue, orange, white, dark, flight feather, beak, pale and grey underwing, bright blue
PLUM, WING = 40, 41                                                        # painted later: body, folded wing
C0, AX, UP2, HB = np.array([0, -.02, .395]), np.array([0, -.88, .475]), np.array([0, .475, .88]), np.array([0, -.225, .695])


def _smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def _sdf(P, hb):
    """soft union of breast, rump and head"""
    def el(c, ax, r): q = P - c; a = np.asarray(ax, float); a = a / np.linalg.norm(a); u = np.array([0, -a[2], a[1]]); k = np.sqrt((q[..., 0] / r[1]) ** 2 + ((q @ a) / r[0]) ** 2 + ((q @ u) / r[2]) ** 2); return (k - 1) * min(r)
    b = _smin(el(C0, AX, (.335, .258, .240)), el(np.array([0, .205, .300]), (0, .90, -.40), (.245, .150, .118)), .10)
    return _smin(b, np.linalg.norm((P - hb) / np.array([.196, .206, .194]), axis=-1) * .196 - .196, .105)


def body(hb, Hd):
    """one soft form. ed, up carry the height and depth seen from the head, for painting the cap"""
    from skimage.measure import marching_cubes
    h = .0125; x, y, z = np.arange(-.325, .33, h), np.arange(-.50, .52, h), np.arange(.08, .96, h); G = np.stack(np.meshgrid(x, y, z, indexing="ij"), -1); D = _sdf(G, hb)
    V, F, *_ = marching_cubes(D, 0.0); V = V * h + [x[0], y[0], z[0]]; e = 1e-3; g = np.stack([_sdf(V + d, hb) - _sdf(V - d, hb) for d in np.eye(3) * e], 1); n = unit(g)
    if (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * n[F[:, 0]]).sum(1).mean() < 0: F = F[:, ::-1]
    q = (V - Hd[:3, 3]) @ Hd[:3, :3]; m = M(); m.add(V, F.astype(np.int32), PLUM, 0, unit(.62 * n + .38 * unit(V - np.array([0, -.08, .47]))), ed=q[:, 2], up=q[:, 1]); return m


def face():
    """eyes and beak, in the frame of the head"""
    m = M()
    for x in (1, -1):
        c = np.array([x * .163, -.108, .030]); n = unit(c); t = unit(np.cross([0, 0, 1.0], n)); R = np.eye(4); R[:3, :3] = np.stack([t, np.cross(n, t), n], 1); R[:3, 3] = c * .985
        m.join(sphere(1.0, BD, 3, 14, 24), R @ T(sx=.040, sy=.043, sz=.020)); m.join(sphere(1.0, BW, 5, 8, 12), R @ T(-.012 * x, .015, .017, sx=.011, sy=.011, sz=.006))
    a = np.linspace(0, 2 * math.pi, 16, endpoint=False)
    for q, (h0, h1, L) in enumerate(((.034, .004, .118), (.004, -.026, .100))):                # upper and lower mandible, a line between them
        u = np.linspace(0, 1, 7); V = np.array([[.032 * (1 - v ** 1.5) * math.cos(t), -.178 - L * v, -.014 + (h0 + h1) / 2 * (1 - v) + ((h0 - h1) / 2 * (1 - v ** 1.6) + .002) * math.sin(t) - .010 * v * v] for v in u for t in a]); k = 16
        m.add(V, np.array([[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(6) for j in range(k)]), BK, 4 + q * 4)
    return m


W_ = np.array([.45, .74, .92, 1.0, 1.0, .93, .70, .16]); T_ = np.linspace(0, 1, 8)


def blade(m, p, d, e, n, L, w, cls, pid, bow=.05, W=W_):
    """one feather: base, direction, across, normal. round tip, a little bowed"""
    c = p + d * (L * T_[:, None]) - n * (bow * L * T_[:, None] ** 2); q = len(T_)
    m.add(np.concatenate([c - e * (w * W[:, None]), c + e * (w * W[:, None])]), np.array([[i, i + 1, q + i + 1, q + i] for i in range(q - 1)]), cls, pid, np.tile(unit(n + d * .25), (2 * q, 1)))


def wing_folded(s, hb):
    """a shell on the flank. ed along the wing 0..1, up across it -1..1"""
    a = np.linspace(0, 1, 49); b = np.linspace(-1, 1, 21); k = [0, .04, .13, .30, .45, .60, .75, .90, 1]
    hi = np.interp(a, k, [.012, .052, .086, .096, .086, .068, .050, .031, .006]); lo = np.interp(a, k, [.012, .058, .098, .118, .107, .082, .055, .030, .006]); g = np.ones(5) / 5; sm = lambda v: np.convolve(np.pad(v, 2, "edge"), g, "valid"); hi, lo = sm(hi), sm(lo)
    e, n = np.array([.915, -.403]), np.array([.403, .915]); A, B = np.meshgrid(a, b, indexing="ij"); wd = np.where(B > 0, B * hi[:, None], B * lo[:, None]); Y = -.185 + .66 * A * e[0] + wd * n[0]; Z = .515 + .66 * A * e[1] + wd * n[1]
    xs = np.linspace(0, .36, 73); D = _sdf(np.stack(np.broadcast_arrays(xs[None, None], Y[..., None], Z[..., None]), -1), hb) - .012; ins = D < 0; xb = np.where(ins.any(-1), xs[ins.shape[-1] - 1 - np.argmax(ins[..., ::-1], -1)], 0)
    xc = np.interp(A, k, [.165, .200, .240, .262, .250, .220, .175, .115, .070]) - .055 * B * B; X = np.maximum(xb, xc); X = np.pad(X, 2, "edge"); X = sum(X[i:i + X.shape[0] - 4, j:j + X.shape[1] - 4] for i in range(5) for j in range(5)) / 25 + .006
    V = np.stack([s * X, Y, Z], -1); N = unit(np.cross(np.gradient(V, axis=0), np.gradient(V, axis=1))); N = N * np.sign(N[..., :1] * s + 1e-9); nr, nc = A.shape; i = (np.arange(nr - 1)[:, None] * nc + np.arange(nc - 1)).ravel()
    m = M(); m.add(V.reshape(-1, 3), np.stack([i, i + 1, i + nc + 1, i + nc], 1), WING, 40 + (s > 0) * 8, unit(N.reshape(-1, 3) + [0, 0, .25]), ed=A.ravel(), up=B.ravel()); return m


def wing_open(s, up, tip=None, flex=0.0, twist=0.0, sweep=0.0):
    """spread wing. up, tip: height of arm and hand in degrees; flex 0 open .. 1 wrist bent, hand trailing; twist: leading edge down; sweep: forward"""
    m = M(); tip = up if tip is None else tip; f = flex; al, be = math.radians(10 + 34 * f), math.radians(6 + 74 * f); La, Lh = .285 * (1 - .22 * f), .150
    wr = La * np.array([math.cos(al), -math.sin(al)]); hd = np.array([math.cos(be), math.sin(be)]); X_ = .60 * (1 - .45 * f)
    g = np.linspace(0, 1.3, 53); sm = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1)); an = np.radians(up) + np.radians(tip - up) * sm((g / X_ - .22) / .55); dg = g[1]; cx, cz = np.r_[0, np.cumsum(np.cos(an))[:-1]] * dg, np.r_[0, np.cumsum(np.sin(an))[:-1]] * dg
    Rw = T(rz=-s * sweep)[:3, :3] @ T(rx=twist)[:3, :3]; S = np.array([s * (.125 + .045 * f), -.085, .545 - .075 * f])

    def pt(X, Y, off=0.0):
        """wing plane -> bird: bent along the span, turned at the shoulder"""
        X = np.asarray(X, float); q = np.interp(X, g, an); return np.stack([s * (np.interp(X, g, cx) - off * np.sin(q)), np.broadcast_to(Y, X.shape), np.interp(X, g, cz) + off * np.cos(q)], -1) @ Rw.T + S
    def nm(X): q = np.interp(X, g, an); return np.array([-s * math.sin(q), 0, math.cos(q)]) @ Rw.T
    fe = []                                                                     # base in the plane, direction, length, half width
    for i in range(7): v = i / 6; th = math.radians(97 - 8 * v); fe.append((wr * (.10 + .86 * v), (math.cos(th), math.sin(th)), .285 + .02 * math.sin(v * 3), .040))
    for i in range(9): v = i / 8; th = math.radians(88 - (88 - math.degrees(be)) * v ** 1.12); fe.append((wr + hd * (Lh * v), (math.cos(th), math.sin(th)), .300 + .115 * math.sin(min(1.0, v * 1.25) * 1.6) - .070 * v ** 4, .036))
    for i, (b, d, L, w) in enumerate(fe):
        t = T_ * L; X, Y = b[0] + d[0] * t, b[1] + d[1] * t; ex, ey = d[1], -d[0]; c0 = pt(np.maximum(X - ex * w * W_, 0), Y - ey * w * W_, .002 * (i % 2)); c1 = pt(np.maximum(X + ex * w * W_, 0), Y + ey * w * W_, .002 * (i % 2)); n = nm(float(X[4])); q = len(T_)
        F = np.array([[j, j + 1, q + j + 1, q + j] for j in range(q - 1)]); V = np.concatenate([c0, c1]); m.add(V, F, BF, 10 + i // 2, np.tile(n, (2 * q, 1))); m.add(V - n * .007, F, BG, 20 + i // 2, np.tile(-n, (2 * q, 1)))
    # coverts, above blue, below pale: from the leading edge back over the feather roots, scalloped
    le = np.concatenate([np.outer(np.linspace(0, 1, 26), wr), wr + np.outer(np.linspace(0, 1, 15)[1:], hd * (Lh * 1.35))]); k = len(le); u = np.linspace(0, 1, k); kn = np.ones(7) / 7; le = np.stack([np.convolve(np.pad(le[:, j], 3, mode="reflect", reflect_type="odd"), kn, "valid") for j in (0, 1)], 1)
    bk = np.interp(u, [0, .64, 1], [math.radians(96), math.radians(88 - 20 * f), be + math.radians(16)]); ch = np.interp(u, [0, .10, .60, .85, 1], [.150, .168, .165, .125, .030]); nose = np.interp(u, [0, .5, 1], [.030, .020, .006])
    for lay, (cl, off, r, pid) in enumerate(((BB, .010, 1.0, 1), (BL, .015, .50, 2), (BP, -.018, 1.02, 3))):
        c = ch * r * (1 + .10 * np.abs(np.sin(u * math.pi * (6 if lay != 1 else 4)))); v = np.linspace(0, 1, 7); A = np.stack([le[:, :1] - nose[:, None] * -0 + np.cos(bk)[:, None] * c[:, None] * v, le[:, 1:] - nose[:, None] * (1 - v) + np.sin(bk)[:, None] * c[:, None] * v], -1)
        arch = np.sin(v * math.pi * .85) * .022; P = np.stack([pt(np.maximum(A[:, j, 0], 0), A[:, j, 1], (off + arch[j] * (1 if lay != 2 else .4))) for j in range(7)], 1); N = np.array([nm(float(a)) for a in np.maximum(A[:, 3, 0], 0)]) * (1 if lay != 2 else -1); N = unit(N[:, None] + (np.array([0, 1.0, 0]) @ Rw.T) * ((v - .45) * 1.1)[None, :, None])
        i = (np.arange(k - 1)[:, None] * 7 + np.arange(6)).ravel(); m.add(P.reshape(-1, 3), np.stack([i, i + 1, i + 8, i + 7], 1), cl, pid, N.reshape(-1, 3))
    return m


BEAT = [(66, 0), (34, 0), (-50, 0), (0, .45)]                                # four drawings to a wingbeat: up, coming down, down, wrists bent on the way up


def beat(flap, fold=0.0):
    """wing pose for a height of the beat: tips lag behind the arm, wings reach forward at the bottom; with bent wrists they hang along the flank"""
    f = min(1.0, fold * 1.75); k = [-55, -10, 34, 70]; return dict(up=flap * (1 - f) - 66 * f, tip=(flap + np.interp(flap, k, [12, 28, 24, 8])) * (1 - f) - 76 * f, flex=f, twist=np.interp(flap, k, [0, 14, 18, 2]) * (1 - f) - 4 * f, sweep=np.interp(flap, k, [26, 22, 4, -10]) * (1 - f) - 6 * f)


def tail(spread=.25, lift=0.0):
    m = M(); a = math.radians(-24 + lift); f = np.array([0, math.cos(a), math.sin(a)]); up = np.array([0, -math.sin(a), math.cos(a)]); W = np.array([.55, .78, .90, .97, 1.0, 1.0, .90, .42])
    for i, u in enumerate(np.linspace(-1, 1, 7)):
        d = unit(f + np.array([u * .62 * spread, 0, 0])); e = unit(np.cross(d, up)) + up * (-.62 * u); p = np.array([u * .030, .345, .262]) + up * (.010 - .004 * abs(i - 3)); n = unit(up + np.array([u * .5, 0, 0])); L = .345 + .018 * u * u
        blade(m, p, d, unit(e), n, L, .036, BB if abs(i - 3) != 1 else BF, 30 + i, .04, W); blade(m, p - n * .006, d, unit(e), -n, L, .036, BF, 37 + (i > 3), -.04, W)
    return m


def legs(tuck=0.0):
    m = M()
    for s in (1, -1):
        hip = np.array([s * .085, .0, .20])
        if tuck > .5: ft = np.array([s * .07, .21, .185]); m.join(tube([hip, (hip + ft) / 2 + [0, .02, -.022], ft], .012, BD, 5, 6)); m.join(tube([ft, ft + [0, .055, -.008]], [.012, .005], BD, 5, 5)); continue
        ft = np.array([s * .10, -.03, .0]); m.join(tube([hip, (hip + ft) / 2 + [0, .045, .0], ft], .012, BD, 5, 6))
        for a in (-.5, 0, .5): m.join(tube([ft, ft + [math.sin(a) * .10, -math.cos(a) * .10, .0]], [.011, .005], BD, 5, 5))
        m.join(tube([ft, ft + [0, .08, 0]], [.011, .005], BD, 5, 5))
    return m


def bird(head_yaw=0, head_pitch=0, head_tilt=0, flap=None, fold=0, tuck=0, bob=0, spread=.25, tlift=0):
    """one mesh for one drawing"""
    hb = HB + [0, 0, bob]; Hd = T(*hb, rx=head_pitch, ry=head_tilt, rz=head_yaw); m = M(); m.join(body(hb, Hd)); m.join(face(), Hd); m.join(tail(spread, tlift)); m.join(legs(tuck))
    for s in (1, -1): m.join(wing_folded(s, hb) if flap is None or fold > .5 else wing_open(s, **beat(flap, fold)))
    return m


def plumage(d):
    """colour areas of the body and the folded wing, pixel by pixel, and the few feather lines worth drawing"""
    cls, pid = d["cls"], d["pid"]; m = cls == PLUM
    if m.any():
        p = d["op"][m].astype(np.float64); hz, hy = d["ed"][m], d["up"][m]; x = np.abs(p[:, 0]); q = p - C0; s, h = q @ AX, q @ UP2; n = fbm(p, 9.0, 2, 77) - .5; tri = lambda v: np.abs((v % 1) - .5) * 2
        blue = np.interp(s, [-.42, -.2, .05, .16, .24, .33], [-.02, .025, .03, .02, .055, .13]) + .012 * n; o = np.interp(s, [-.37, -.27, -.12, .02, .14, .22, .265], [.03, -.050, -.112, -.132, -.108, -.045, .07]) + .022 * (tri(s * 11) - .5) + .02 * n
        c = np.where(h > blue, BB, np.where((h > o) & (x > .045), BO, BW)); c = np.where((s < -.20) & (h > .055) & (c == BB), BL, c)
        t = np.interp(hy, [-.25, -.15, -.08, .0, .05, .09, .13], [-.030, -.044, -.060, -.082, -.125, -.20, -.34]) + .008 * n
        brow = (np.abs(hz - .088 - .10 * (hy + .10)) < .013 * np.clip(1 - ((hy + .085) / .075) ** 2, 0, 1)) & (x > .06); hc = np.where(hz < t, BW, np.where(brow, BL, BB)); r = np.linalg.norm(p - HB, axis=1) - .02 * n; hd = (r < .222) | ((hz < t) & (r < .222 + .09 * np.clip((.07 - hy) / .12, 0, 1)))      # the white throat turns with the head
        cls[m] = np.where(hd, hc, c)
    m = cls == WING
    if m.any():
        a, b = d["ed"][m], d["up"][m]; sc = .035 * np.abs(np.sin((b + 1) * 4.7)); c1 = .43 - .07 * b + sc; c2 = .20 - .05 * b + sc * .6; st = np.clip(np.floor((b + 1.0) * 1.5 + .35 * (a - .7)), 0, 2)
        cls[m] = np.where(a < c2, BL, np.where(a < c1, BB, BF)); pid[m] = pid[m] + np.where(a < c2, 0, np.where(a < c1, 1, 2 + st)).astype(pid.dtype)


def dove(up=0.0, tipup=0.0, spread=.6):
    """forest dove for flocks: slim body, arm and hand with separate flight feathers. up: shoulder angle, tipup: angle of the hand"""
    m = M(); P = [(-.500, .008, .052), (-.490, .040, .054), (-.462, .070, .058), (-.420, .090, .062), (-.372, .092, .058), (-.325, .082, .042), (-.27, .096, .016), (-.15, .142, -.012), (.02, .152, -.014), (.18, .112, .0), (.32, .062, .01), (.42, .02, .02)]
    a = np.linspace(0, 2 * math.pi, 18, endpoint=False); V = np.array([[r * math.cos(t), y, z + r * .92 * math.sin(t)] for y, r, z in P for t in a]); k = len(a); F = np.array([[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(len(P) - 1) for j in range(k)])
    c = np.array([[0, y, z] for y, r, z in P for t in a]); m.add(V, F, BW, 0, unit(V - c))
    for x in (1, -1): m.join(sphere(1.0, BD, 3, 8, 12), T(x * .079, -.435, .076, sx=.012, sy=.023, sz=.023))      # eye and beak
    b = np.array([[.026 * (1 - v ** 1.4) * math.cos(t), -.482 - .092 * v, .046 - .020 * v + .021 * (1 - v ** 1.4) * math.sin(t)] for v in np.linspace(0, 1, 5) for t in a]); m.add(b, np.array([[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(4) for j in range(k)]), BK, 4)
    smooth = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1))
    T_, W_ = np.linspace(0, 1, 8), np.array([.42, .72, .92, 1.0, 1.0, .90, .62, .10])

    def feather(p, d, e, n, L, w, cls, pid):
        """one flight feather: base, direction, across, normal. round-tipped blade, a little bowed"""
        c = p + d * (L * T_[:, None]) - n * (.05 * L * T_[:, None] ** 2); V = np.concatenate([c - e * (w * W_[:, None]), c + e * (w * W_[:, None])]); q = len(T_)
        m.add(V, np.array([[i, i + 1, q + i + 1, q + i] for i in range(q - 1)]), cls, pid, np.tile(unit(n + d * .30), (2 * q, 1)))
    for i, u in enumerate(np.linspace(-1, 1, 7)):                                            # tail fan
        d = unit(np.array([u * .46 * spread, 1.0, 0])); feather(np.array([u * .035, .30, .015 + .004 * (3 - abs(i - 3))]), d, unit(np.array([d[1], -d[0], .40 * u + .34 * (-1) ** i])), np.array([0, 0, 1.0]), .44 - .05 * u * u, .046, 28, 1)      # twisted a little, never a bare edge
    a1, a2 = math.radians(up), math.radians(up + tipup); N = 33; g = np.linspace(0, 1, N); b = a1 + (a2 - a1) * smooth((g - .30) / .34); x, z = .06 + np.r_[0, np.cumsum(np.cos(b))[:-1]] * .86 / (N - 1), .05 + np.r_[0, np.cumsum(np.sin(b))[:-1]] * .86 / (N - 1)
    k = np.ones(5) / 5; cur = lambda v: np.convolve(np.pad(np.interp(g, *zip(*v)), 2, "edge"), k, "valid"); le, te = cur([(0, -.15), (.20, -.25), (.45, -.35), (.60, -.30), (.80, -.15), (1, .03)]), cur([(0, .12), (.25, .10), (.48, .00), (.65, -.06), (.85, -.02), (1, .06)])
    for s in (1, -1):
        at_ = lambda q: (np.interp(q, g, x), np.interp(q, g, z), np.interp(q, g, b)); C_ = np.array([0, 1.0, 0])
        # the covered arm: cambered, so its shade runs along the wing
        w = 6; v = np.linspace(0, 1, w); V = np.array([[s * x[i], le[i] + (te[i] - le[i]) * q, z[i] + .045 * math.sin(q * 3.1) * (1 - .6 * g[i])] for i in range(N) for q in v]); nr = np.array([unit(np.array([-math.sin(b[i]) * s, (q - .42) * .95, math.cos(b[i])])) for i in range(N) for q in v])
        m.add(V, np.array([[i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j] for i in range(N - 1) for j in range(w - 1)]), BW, 2, nr)
        for i in range(18):                                                                        # ten along the arm, eight fingers on the hand
            j = max(0, i - 9) / 8; q = .03 + .052 * i if i < 10 else .53 + .055 * (i - 9); q = min(q, .97); X_, Z_, b_ = at_(q); S_ = np.array([math.cos(b_) * s, 0, math.sin(b_)]); n = np.array([-math.sin(b_) * s, 0, math.cos(b_)]); th = math.radians(86 - 8 * i / 9 if i < 10 else 78 - 66 * j ** 1.05)
            d = C_ * math.sin(th) + S_ * math.cos(th); e = S_ * math.sin(th) - C_ * math.cos(th); y = np.interp(q, g, le) * .45 + np.interp(q, g, te) * .55; L = .27 - .004 * i if i < 10 else .27 + .22 * math.sin(min(1.0, j * 1.15) * 1.6) - .05 * j ** 4
            feather(np.array([s * X_, y, Z_ - .006]), d, e, n, L, .046 if i < 10 else .040, BW if i < 8 else 28, 2)
    return m
