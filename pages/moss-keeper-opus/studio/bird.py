"""The bluetail: a small round bird, blue back, orange flank, white belly.
Faces -Y like the robot, stands on its toes at z = 0, about 1 unit long; scale on placement."""
import numpy as np, math
from geo import *
from growth import leafcards

BB, BO, BW, BD, BF, BK = 21, 22, 23, 24, 25, 26      # blue, orange, white, dark, flight feather, beak


def _ell(c, r, cls, n=22, m=34, rx=0, k=.2, pid=0):
    s = sphere(1.0, 1, pid, n, m)
    o = M().join(s, T(*c, rx=rx) @ T(sx=r[0], sy=r[1], sz=r[2]))
    return o


def body(pitch=0):
    """egg of a body with painted colour areas"""
    a = lathe([(0, -.40), (.10, -.385), (.20, -.31), (.262, -.17), (.275, 0), (.245, .16), (.185, .29), (.13, .36), (.0, .40)], 180,
              PAINT, 0, per=22, wob=0, k=.5)
    # axis: tail at -z, chest at +z, tilt so the chest leads and lifts
    m = M().join(a, T(0, 0, .40, rx=62))
    V, sn = m.arr(); q, t, c, p, r = m.faces()
    f = np.concatenate([V[q].mean(1), V[t].mean(1) if len(t) else np.zeros((0, 3))])
    x, y, z = np.abs(f[:, 0]), f[:, 1], f[:, 2]
    lo = z - (.40 - y * .42)                                   # height above the long axis
    cl = np.where(lo > .02 + x * .1, BB, np.where((lo > -.13) & (x > .13) & (y < .14), BO, BW))
    o = M(); o.add(V, q, cl[:len(q)], 0, sn)
    if len(t): o.add(V, t, cl[len(q):], 0, sn)
    return o


def head():
    m = M(); s = sphere(.205, 1, 1, 60, 96); V, sn = s.arr(); q, t, *_ = s.faces(); f = V[q].mean(1)
    # white throat and brow, blue cap
    cl = np.where((f[:, 2] < -.035) & (f[:, 1] < .05), BW, BB)
    m.add(V, q, cl, 1, sn)
    if len(t): m.add(V, t, BB, 1, sn)
    for x in (1, -1):
        m.join(sphere(.036, BD, 3, 10, 16), T(x * .165, -.105, .025))
        m.join(sphere(.011, HL_ if False else BW, 0, 6, 8), T(x * .196, -.122, .042))
    m.join(lathe([(.045, 0), (.030, .06), (.0, .13)], 14, BK, 4, wob=0, k=.2), T(0, -.19, -.015, rx=96))
    return m


HL_ = 36


def wing_folded(s):
    m = M()
    V = []
    m.join(_ell((s * .232, .06, .47), (.055, .24, .13), 1, 16, 24, rx=24))
    V, sn = m.arr(); q, t, c, p, r = m.faces(); o = M()
    o.add(V, q, BB, 6 + s, sn)
    if len(t): o.add(V, t, BB, 6 + s, sn)
    n = 5; u = np.linspace(0, 1, n)
    B = np.stack([np.full(n, s * .235), .10 + .05 * u, .50 - .11 * u], 1)
    D = np.tile([s * -.10, 1, -.42], (n, 1)) + np.stack([u * 0, u * 0, -u * .12], 1)
    o.join(leafcards(B, D, np.tile([s * 1.0, .1, .25], (n, 1)), .44 - .05 * u, .085, BF, u * .5, [s, 0, .4], 0, 0), None, 10)
    return o


def wing_open(s, up, fold=0.0, sweep=0.0):
    """spread wing. up: flap angle in degrees, fold: 0 straight..1 folded wrist"""
    m = M(); n = 13; u = np.linspace(0, 1, n)
    # bones: shoulder -> wrist -> tip
    a1, a2 = math.radians(up), math.radians(up * .55 - 58 * fold + (12 if up < 0 else -10))
    S = np.array([s * .17, -.05, .52]); d1 = np.array([s * math.cos(a1), -.12 + sweep, math.sin(a1)]); d2 = np.array([s * math.cos(a2), .30 + sweep, math.sin(a2)])
    wr = S + unit(d1) * .34; tip = wr + unit(d2) * .34
    lead = np.where(u[:, None] < .5, S + (wr - S) * (u[:, None] * 2), wr + (tip - wr) * (u[:, None] * 2 - 1))
    back = np.array([0, 1.0, -.05]); L = np.interp(u, [0, .35, .7, 1], [.36, .40, .52, .50])
    fan = np.stack([unit(back + (unit(d2) * 1.5 if k > .5 else unit(d1) * .2) * max(0, k - .35) * 1.6) for k in u])
    nr = np.cross(np.gradient(lead, axis=0), fan) * s
    nr = unit(np.where(nr[:, 2:] < 0, -nr, nr))
    m.join(leafcards(lead, fan, nr, L, .135, BF, u * .35 + .3, nr, .02, .04), None, 1)
    m.join(leafcards(lead - [0, .015, -.012], fan, nr, L * .52, .13, BB, u * .3 + .3, nr, .05, .02), None, 2)
    m.join(tube(np.concatenate([lead[:1] * 1.0, lead]), np.linspace(.042, .012, n + 1), BB, 3, 8))
    return m


def tail(spread=.25, lift=0.0):
    n = 5; u = np.linspace(-1, 1, n)
    B = np.stack([u * .035, np.full(n, .34), np.full(n, .235)], 1)
    a = math.radians(-20 + lift)
    D = np.stack([u * spread, np.full(n, math.cos(a)), np.full(n, math.sin(a))], 1)
    return leafcards(B, D, np.tile([0, .2, 1.0], (n, 1)) + np.stack([u * .4, u * 0, u * 0], 1), .40, .10, BF, .3 + .1 * np.abs(u), [0, 0, 1], .02, 0)


def legs(tuck=0.0, bend=0.0):
    m = M()
    for s in (1, -1):
        hip = np.array([s * .085, .02, .20]); 
        if tuck > .5: ft = np.array([s * .08, .20, .16])
        else: ft = np.array([s * .10, -.03, .0])
        kn = (hip + ft) / 2 + [0, .05, .0]
        m.join(tube([hip, kn, ft], .013, BD, 5, 6))
        if tuck <= .5:
            for a in (-.5, 0, .5): m.join(tube([ft, ft + [math.sin(a) * .10, -math.cos(a) * .10, .0]], [.011, .006], BD, 5, 5))
            m.join(tube([ft, ft + [0, .08, 0]], [.011, .006], BD, 5, 5))
    return m


def bird(pose="stand", head_yaw=0, head_pitch=0, head_tilt=0, flap=None, fold=0, tuck=0, bob=0, spread=.25, tlift=0, mouth=0):
    """one mesh for one drawing"""
    m = M()
    hb = (0, -.225, .70 + bob)
    m.join(body()); m.join(head(), T(*hb, rx=head_pitch, ry=head_tilt, rz=head_yaw))
    m.join(tail(spread, tlift))
    if flap is None:
        for s in (1, -1): m.join(wing_folded(s))
    else:
        for s in (1, -1): m.join(wing_open(s, flap, fold))
    m.join(legs(tuck))
    return m


def dove(up=0.0, tipup=0.0, spread=.6):
    """forest dove for flocks: slim body, arm and hand with separate flight feathers. up: shoulder angle, tipup: angle of the hand"""
    m = M(); P = [(-.56, .004, .03), (-.50, .030, .035), (-.455, .066, .045), (-.40, .082, .05), (-.34, .074, .035), (-.27, .098, .01), (-.14, .142, -.01), (.02, .150, -.01), (.18, .112, .0), (.32, .062, .01), (.42, .02, .02)]
    a = np.linspace(0, 2 * math.pi, 18, endpoint=False); V = np.array([[r * math.cos(t), y, z + r * .92 * math.sin(t)] for y, r, z in P for t in a]); k = len(a); F = np.array([[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(len(P) - 1) for j in range(k)])
    c = np.array([[0, y, z] for y, r, z in P for t in a]); m.add(V, F, BW, 0, unit(V - c)); smooth = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1))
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
