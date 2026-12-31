"""The lantern keeper: parts, joints, posing.

Robot faces -Y, its left is +X, up is +Z. About 10.5 units tall standing
(1 unit = 2 m). Limbs hang along -Z in the rest pose.
"""
import numpy as np, math
from geo import *

d2r = math.radians


def ang(c, w):
    """faces whose angle from the front (-Y) is within w of c (degrees)"""
    return lambda a: np.abs((np.degrees(a) - c + 180) % 360 - 180) < w


# proportions: big bell body, heavy forearms and hands, smaller head ----------------
TS, HS, SS = (1.17, 1.17, 1.06), .90, 1.16
AT, HA, LT, FS, BS = 1.24, 1.24, 1.15, 1.14, 1.08
UA, FA, TH, SN = 1.80, 2.45, 1.55, 2.10
SOLE = .74 * FS                                    # ankle height above the ground

# joint tree: name -> (parent, offset)
J = {
    "root": (None, (0, 0, 0)),
    "pelvis": ("root", (0, 0, 0)),
    "torso": ("pelvis", (0, 0, .48)),
    "neck": ("torso", (0, -.05, 3.66)),
    "head": ("neck", (0, 0, .24)),
}
for s, x in (("L", 1), ("R", -1)):
    J[f"lidU{s}"] = ("head", (x * .39 * HS, -.775 * HS, .66 * HS))
    J[f"lidD{s}"] = ("head", (x * .39 * HS, -.775 * HS, .66 * HS))
    J[f"sh{s}"] = ("torso", (x * 2.26, 0, 2.95))
    J[f"ua{s}"] = (f"sh{s}", (x * .48, 0, -.14))
    J[f"fa{s}"] = (f"ua{s}", (0, 0, -UA))
    J[f"ha{s}"] = (f"fa{s}", (0, 0, -FA))
    for i, fx in enumerate((-.34, 0, .34)):
        J[f"f{i}a{s}"] = (f"ha{s}", (fx * HA, 0, -1.02 * HA))
        J[f"f{i}b{s}"] = (f"f{i}a{s}", (0, 0, -.44 * HA))
        J[f"f{i}c{s}"] = (f"f{i}b{s}", (0, 0, -.38 * HA))
    J[f"t0{s}"] = (f"ha{s}", (-x * .46 * HA, .06 * HA, -.42 * HA))
    J[f"t1{s}"] = (f"t0{s}", (0, 0, -.46 * HA))
    J[f"th{s}"] = ("pelvis", (x * .95, 0, -.10))
    J[f"sn{s}"] = (f"th{s}", (0, 0, -TH))
    J[f"ft{s}"] = (f"sn{s}", (0, 0, -SN))
    J[f"be{s}"] = ("torso", (x * 1.08, 1.82, 3.15))
ORDER = list(J)


def rot(rx=0, ry=0, rz=0):
    return T(rx=rx, ry=ry, rz=rz)


def fk(pose, root=np.eye(4)):
    """pose: joint -> 4x4 local rotation (or rotation+translation). Returns world matrices."""
    W = {}
    for j in ORDER:
        p, o = J[j]
        L = np.eye(4); L[:3, 3] = o
        L = L @ pose.get(j, np.eye(4))
        W[j] = (root if p is None else W[p]) @ L
    return W


def aim(d, hinge):
    """rotation whose -Z runs along d and whose X stays near hinge"""
    z = -unit(np.asarray(d, float)); x = np.asarray(hinge, float)
    x = unit(x - z * np.dot(x, z)); y = np.cross(z, x)
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = x, y, z
    return m


def ik2(o, t, l1, l2, pole):
    """two-bone solve: returns world directions of both bones and the hinge"""
    o, t, pole = (np.asarray(v, float) for v in (o, t, pole))
    d = t - o; L = np.linalg.norm(d); L2 = np.clip(L, abs(l1 - l2) + .02, l1 + l2 - .005)
    u = d / max(L, 1e-6)
    p = unit(pole - u * np.dot(pole, u))
    a = math.acos(np.clip((l1 * l1 + L2 * L2 - l2 * l2) / (2 * l1 * L2), -1, 1))
    k = o + l1 * (u * math.cos(a) + p * math.sin(a))
    e = o + u * L2
    return unit(k - o), unit(e - k), unit(np.cross(p, u))


# part library ------------------------------------------------------------------------
def head():
    m = M()
    # fire-box
    def pid(r, z, a):
        front = ang(0, 60)(a)
        return np.where(z < .17, 1, np.where(z > 1.02, 2, np.where(front, 3, 4 + (a > 0))))
    def cls(r, z, a):
        return np.where(z < .17, IRON, np.where(z > 1.02, IRON, PAINT))
    ey = [(s * math.sin(d2r(26)) * 1.0, -math.cos(d2r(26)) * .95, .66) for s in (1, -1)]
    drop = lambda P: np.any([np.hypot(P[:, 0] - e[0], P[:, 2] - e[2]) < .235 for e in ey], 0) & (P[:, 1] < 0)
    m.join(lathe([(.5, .0), (.84, .0), (.94, .05), (.97, .16), (1.0, .2), (1.03, .5), (1.01, .82), (.95, 1.0),
                  (.93, 1.06), (.6, 1.1)], 160, cls, pid, per=6, sy=.95, wob=.015, seed=2, drop=drop, k=.75))
    for s in (1, -1):
        R = T(s * .40, -.80, .66, rz=s * 21) @ T(rx=90)      # local +Z looks out of the face
        m.join(torus(.255, .052, BRASS, 20 + s, 48, 10, wob=.01), T(s * .425, -.865, .66, rz=s * 21) @ T(rx=90))
        sock = lathe([(.25, .10), (.245, -.05), (.24, -.30), (.02, -.31)], 40, DARK, 24, smooth=False, wob=0)
        m.join(sock, T(s * .425, -.865, .66, rz=s * 21) @ T(rx=90))
        m.join(sphere(.190, LENS, 26 + s, 20, 40), T(s * .39, -.775, .66))
    # three slits
    for i, x in enumerate((-.15, 0, .15)):
        y = -math.sqrt(max(0, 1.0 - x * x)) * .95 - .012
        m.join(rbox(.055, .05, .2, .02, DARK, 30 + i, 3, wob=0), T(x, y + .01, .33, rz=math.degrees(x)))
    # ear discs, one broken aerial on its left
    for s in (1, -1):
        m.join(cyl(.27, .2, IRON, 40 + s, 32, .05), T(s * 1.03, .05, .58, ry=90))
        m.join(cyl(.13, .27, BRASS, 43 + s, 20, .03), T(s * 1.03, .05, .58, ry=90))
    m.join(tube([(1.14, .05, .62), (1.24, .08, .9), (1.42, .12, 1.0)], [.035, .03, .024], IRON, 46))
    return m


def hat():
    """roof: bell-shaped, with a notch in the brim on its left front"""
    m = M()
    def hc(r, z, a):
        return np.where(z > 1.19, BRASS, np.where(r > 1.80, VERM, PAINT))
    def hp(r, z, a):
        rib = np.floor(((np.degrees(a) + 22.5) % 360) / 45) % 2
        return np.where(z > 1.19, 60, np.where(r > 1.80, 61, 50 + rib + 2 * (r < .62)))
    fl = lambda A, Z: 1 + .018 * np.abs(np.cos(4 * (A + math.pi / 8))) * np.clip(1.15 - Z, 0, 1)
    def notch(P):
        a = np.degrees(np.arctan2(P[:, 0], -P[:, 1])); r = np.hypot(P[:, 0], P[:, 1])
        c = 41; w = 8.5 * np.clip((r - 1.48) / .5, 0, 1) ** .7
        jag = 3.2 * (fbm(P.astype(float), 5.5, 2, 8) - .5)
        return (np.abs(a - c + jag * 2) < w) & (r > 1.48)
    m.join(lathe([(2.02, .0), (2.0, .03), (1.86, .10), (1.66, .19), (1.47, .37), (1.30, .62), (1.05, .85), (.72, 1.03),
                  (.40, 1.13), (.22, 1.17), (.22, 1.17), (.27, 1.21), (.27, 1.27), (.17, 1.32), (.19, 1.40),
                  (.235, 1.50), (.19, 1.62), (.08, 1.72), (.0, 1.76)], 256, hc, hp, per=5, flute=fl, wob=.03, seed=11,
                 drop=notch, thick=.09, under=UNDER, k=.7, proxy=(1.9, 1.9, 1.3)), T(z=.98))
    return m


def torn(m, segs=256, it=9):
    """the break in the brim as one ragged edge, not the steps of the modelling grid. Done after planting, so the moss stays put"""
    V = m.arr()[0].copy(); q, t, c, p, rd = m.faces(); n = len(V) // 2; nb = {}
    for a, b in q[p[:len(q)] == 91][:, :2]:
        if not ((a < segs and b < segs) or (a >= n - segs and b >= n - segs)): nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    I = np.array([v for v, l in nb.items() if len(l) == 2]); N = np.array([nb[v] for v in I]); P = V[:n].copy()
    for _ in range(it): P[I] = .5 * P[I] + .25 * (P[N[:, 0]] + P[N[:, 1]])
    V[n:] += P - V[:n]; V[:n] = P; return V


def lid(side, up):
    """metal shutter: a dome over the lens, axis out of the face; the lower one sits just inside the upper"""
    b = 80 if up > 0 else 50
    s = sphere(.222 if up > 0 else .213, LID, 1, 22, 44, zmin=math.cos(d2r(b)))
    return M().join(s, T(rx=90))


def torso():
    m = M()
    def cls(r, z, a):
        return np.where((z > 2.70) & (z < 2.98), VERM, np.where(z < .34, IRON, np.where(z > 3.36, IRON, PAINT)))
    def pid(r, z, a):
        d = np.degrees(a)
        side = np.where(np.abs(d) < 52, 0, np.where(np.abs(d) < 128, 1 + (d > 0), 3))
        hatch = (np.abs(d + 96) < 15) & (z > 1.05) & (z < 2.15)
        port = (np.abs(d - 90) < 9) & (z > 1.9) & (z < 2.35)
        return np.where(hatch, 60, np.where(port, 61, np.where(z < .34, 1, np.where(z < .95, 2, np.where((z > 2.70) & (z < 2.98), 3,
               np.where(z > 3.36, 4, np.where(z > 2.98, 5, 6 + side)))))))
    win = lambda P: (np.hypot(P[:, 0], P[:, 2] - 1.72) < .80) & (P[:, 1] < 0)
    m.join(lathe([(1.15, -.12), (1.6, -.04), (1.76, .06), (1.78, .26), (1.66, .34), (1.62, .36), (1.70, .8), (1.82, 1.4),
                  (1.87, 2.0), (1.80, 2.5), (1.70, 2.72), (1.60, 2.96), (1.42, 3.18), (1.12, 3.36), (.98, 3.42),
                  (.96, 3.58), (.6, 3.62)], 192, cls, pid, per=6, sy=.88, wob=.045, seed=21, drop=win, k=.72))
    F = T(0, -1.50, 1.72, rx=90)                                     # +Z looks out of the chest
    m.join(torus(.86, .10, IRON, 20, 80, 12, wob=.02), T(0, -1.53, 1.72, rx=90))
    m.join(torus(.77, .045, BRASS, 21, 80, 10), T(0, -1.60, 1.72, rx=90))
    m.join(lathe([(.84, .06), (.82, -.2), (.80, -1.25), (.01, -1.27)], 64, DARK, 22, smooth=False, wob=0), F)
    for i in range(8):
        a = d2r(22.5 + 45 * i)
        m.join(sphere(.062, IRON, 30 + i, 8, 14, 0), T(.86 * math.cos(a), -1.63, 1.72 + .86 * math.sin(a), rx=90))
    for i, x in enumerate((-.45, -.15, .15, .45)):
        h = math.sqrt(.78 ** 2 - x * x)
        m.join(tube([(x, -1.60, 1.72 - h), (x, -1.66, 1.72), (x, -1.60, 1.72 + h)], .043, IRON, 40 + i))
    m.join(tube([(-.77, -1.60, 1.72), (0, -1.70, 1.72), (.77, -1.60, 1.72)], .05, IRON, 45))
    # the lamp: glass bud in a brass flower
    m.join(sphere(.27, LAMP, 50, 18, 28, scale=(1, 1, 1.18)), T(0, -.75, 1.74))
    for i in range(6):
        a = d2r(60 * i)
        pt = [(.12 * math.cos(a), -.62 + .02, 1.40 + .12 * math.sin(a) * 0),
              (.33 * math.cos(a), -.75 + .33 * math.sin(a), 1.50), (.36 * math.cos(a), -.75 + .36 * math.sin(a), 1.80),
              (.20 * math.cos(a), -.75 + .20 * math.sin(a), 2.10)]
        m.join(tube(spline([(p[0], p[2]) for p in pt], 1)[:, [0, 0, 1]] * 0 + np.array(pt), .026, BRASS, 52 + i))
    m.join(cyl(.2, .5, BRASS, 60, 24), T(0, -.75, 1.22))
    for i, (x, z, R, n) in enumerate(((.46, 2.02, .27, 12), (.60, 1.52, .20, 9), (-.50, 1.36, .31, 14), (-.52, 2.06, .19, 9))):
        a = np.linspace(0, 2 * np.pi, n * 4, endpoint=False); q = np.where(np.arange(n * 4) % 4 < 2, 1.0, .82) * R
        ring = np.stack([q * np.cos(a), q * np.sin(a), np.zeros(n * 4)], 1); V = np.concatenate([ring, ring + [0, 0, .09], [[0, 0, .09]]]); k = n * 4
        F = [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)] + [(k + j, k + (j + 1) % k, 2 * k) for j in range(k)]
        m.join(M().add(V, F, BRASS if i % 2 else IRON, 100 + i, np.concatenate([unit(ring), unit(ring), [[0, 0, 1.0]]])), T(x, -.42, z, rx=90)); m.join(cyl(.06, .2, BRASS, 110 + i, 12, .02), T(x, -.50, z, rx=90))
    for x, z0, z1 in ((.70, 1.0, 1.35), (-.16, 2.15, 2.5), (.16, 2.15, 2.5)): m.join(cyl(.045, z1 - z0, IRON, 120, 12, .01), T(x, -.45, (z0 + z1) / 2))
    # studs, like the bosses on a temple bell
    for s in (1, -1):
        for r_, z in enumerate((1.02, 1.42)):
            for c_, a in enumerate((58, 74, 90)):
                R = 1.78 + .06 * r_
                x, y = s * R * math.sin(d2r(a)), -R * math.cos(d2r(a)) * .88
                m.join(lathe([(.075, -.03), (.075, .02), (.05, .07), (0, .085)], 14, IRON, 70 + r_ * 3 + c_, wob=0, k=.3),
                       T(x, y, z, rz=math.degrees(math.atan2(y, x))) @ T(ry=90))
    skin = lambda z: np.interp(z, [.36, .8, 1.4, 2.0, 2.5, 2.72, 2.96, 3.18], [1.63, 1.70, 1.82, 1.87, 1.80, 1.70, 1.60, 1.42])
    def at(a, z, out=0.0):
        R = skin(z) + out
        return R * math.sin(d2r(a)), -R * math.cos(d2r(a)) * .88, z
    def rung(a, z, w=6, out=.13):
        return tube([at(a - w, z, -.02), at(a - w, z, out), at(a + w, z, out), at(a + w, z, -.02)], .026, IRON, 64, 8)
    for i in range(6): m.join(rung(62, .62 + .30 * i, 5.0))              # climbing rungs, for people long gone
    m.join(rung(-87, 1.62, 0.1, .10)); m.join(tube([at(-87, 1.45, .0), at(-87, 1.45, .1), at(-87, 1.78, .1), at(-87, 1.78, .0)], .026, IRON, 65, 8))
    for z, n, o in ((.62, 40, .005), (2.60, 40, .005), (3.07, 28, .01)):
        for i in range(n):
            a = 360 / n * (i + .5)
            if z < 3 and abs((a + 180) % 360 - 180) < 30 and z > 1: continue
            m.join(sphere(.034, IRON, 66, 5, 8, 0), T(*at(a, z, o), rx=90, rz=a))
    # spine column and hoses
    m.join(rbox(.75, .55, 2.6, .16, IRON, 90, 6), T(0, 1.62, 1.75, rx=4))
    m.join(rbox(2.5, .34, .5, .14, IRON, 91, 6), T(0, 1.62, 2.95))
    for s in (1, -1):
        m.join(tube(spline([(0, 0)], 1)[:, [0, 0, 1]] * 0 + np.array(
            [(s * .35, 1.7, .5), (s * .75, 1.75, .35), (s * 1.15, 1.45, .55), (s * 1.3, 1.25, 1.0)]), .10, IRON, 95 + s, 12))
    return m


def pelvis():
    m = M()
    m.join(lathe([(.3, -.62), (.75, -.55), (1.08, -.25), (1.14, .1), (1.06, .38), (.9, .56), (.4, .6)], 72, IRON, 1,
                 sy=.86, wob=.03, seed=31, k=.7))
    m.join(rbox(.95, .30, .95, .14, PAINT, 5, 6, wob=.02), T(0, -.98, -.12, rx=-10))
    m.join(cyl(.2, .36, BRASS, 6, 28), T(0, -1.05, -.02, rx=90))
    for s in (1, -1):
        m.join(rbox(.34, 1.1, .85, .14, PAINT, 8 + s, 6, wob=.02), T(s * 1.22, 0, -.02, ry=s * -9))
    return m


def neck():
    m = M()
    for i in range(3):
        m.join(torus(.62 - .03 * i, .11, IRON, 1 + i, 48, 10, sy=.95), T(z=.02 + .13 * i))
    m.join(cyl(.55, .5, IRON, 9, 40), T(z=.12))
    return m


def shoulder(s):
    m = M()
    m.join(sphere(.52, IRON, 1, 16, 28), T(s * .35, 0, -.12))
    m.join(cyl(.40, .9, IRON, 2, 36), T(-s * .15, 0, -.05, ry=90))
    cr = None
    if s > 0:            # its left bowl is cracked
        def cr(P):
            a = np.degrees(np.arctan2(P[:, 0], -P[:, 1]))
            j = 16 * (fbm(P.astype(float), 3.2, 3, 5) - .5)
            w = 5 + 24 * np.clip((.52 - P[:, 2]) / .5, 0, 1)
            return (np.abs(a - 20 + j * 2) < w) & (P[:, 2] < .50)
    def bc(r, z, a):
        c = np.where(z < .145, IRON, PAINT)
        return c
    b = lathe([(1.13, -.06), (1.17, .0), (1.17, .12), (1.09, .17), (1.09, .17), (1.06, .38), (.93, .66), (.68, .89),
               (.36, 1.02), (0, 1.06)], 128, bc,
              lambda r, z, a: np.where(z < .145, 10, 11 + (z > .92)), per=5, wob=.035, seed=41 + s, drop=cr, thick=.09,
              under=UNDER, k=.72, proxy=(1.15, 1.15, 1.1))
    m.join(b, T(s * .28, 0, -.30, ry=s * 27))
    return m


def oid(i, name): return 4 if name == "hat" else i + 1


def mark_frame():
    """object id of the right shoulder and the transform back to its bowl, for painting the keeper's mark"""
    n = 4 + 21 + 3
    return n, np.linalg.inv(T(-.28, 0, -.30, ry=-27)) @ T(s=1 / SS)


def upper_arm(s):
    m = M()
    m.join(cyl(.30, 1.7, IRON, 1, 36), T(z=-.85))
    for i in range(4):
        m.join(torus(.35, .085, IRON, 2 + i, 40, 10), T(z=-.55 - .22 * i))
    m.join(cyl(.40, .74, IRON, 8, 36, .06), T(z=-1.75, ry=90))
    m.join(cyl(.22, .84, BRASS, 9, 28, .05), T(z=-1.75, ry=90))
    return m


def forearm(s):
    m = M()
    def cls(r, z, a): return np.where(z < -1.74, np.where(z < -1.98, IRON, VERM), np.where(z > -.22, IRON, PAINT))
    def pid(r, z, a):
        h = (np.degrees(a) % 360 > 180) * 1
        return np.where(z < -1.74, 1, np.where(z > -.22, 2, np.where(z < -1.22, 3 + h, 5 + h)))
    m.join(lathe([(.34, -.08), (.48, -.1), (.58, -.2), (.68, -.36), (.76, -.7), (.79, -1.05), (.76, -1.4), (.70, -1.72),
                  (.70, -1.72), (.76, -1.76), (.76, -1.96), (.70, -2.0), (.4, -2.02)], 96, cls, pid, per=5, wob=.03,
                 seed=51 + s, k=.72, sy=.95))
    for z, R in ((-.42, .705), (-1.60, .735)):
        for i in range(18):
            a = 20 * i
            m.join(sphere(.030, IRON, 14, 5, 8, 0), T(R * math.sin(d2r(a)), -R * math.cos(d2r(a)) * .95, z, rx=90, rz=a))
    m.join(rbox(.34, .10, .46, .04, IRON, 15, 4, wob=.004), T(s * .02, -.76, -.98))         # service box
    m.join(sphere(.27, IRON, 12, 14, 24), T(z=-2.15))
    return m


def finger_seg(L, r, plate, pid):
    m = M()
    m.join(lathe([(0, r * .75), (r * .7, r * .55), (r, 0), (r * 1.02, -L * .35), (r * .92, -L * .8), (r * .55, -L - r * .15),
                  (0, -L - r * .3)][::-1], 28, IRON, pid, per=4, wob=.008, seed=pid, k=.5))
    if plate:
        m.join(rbox(r * 1.75, r * .7, L * .72, r * .28, PAINT, pid + 3, 4, wob=.006), T(0, -r * .78, -L * .42, rx=-3))
    return m


def hand(s):
    m = M()
    m.join(rbox(1.08, .50, .92, .20, IRON, 1, 7, wob=.02, k=.55), T(0, 0, -.60))
    m.join(rbox(.98, .20, .74, .09, PAINT, 2, 6, wob=.02), T(0, -.24, -.56, rx=-3))
    m.join(cyl(.17, .16, BRASS, 3, 24), T(0, -.33, -.52, rx=90))
    for i, x in enumerate((-.34, 0, .34)):
        m.join(sphere(.19, IRON, 4 + i, 10, 18), T(x, 0, -1.0))
    return m


def thigh(s):
    m = M()
    m.join(sphere(.50, IRON, 1, 16, 28))
    m.join(cyl(.36, 1.4, IRON, 2, 36), T(z=-.8))
    m.join(lathe([(.50, -.22), (.62, -.24), (.68, -.42), (.69, -.8), (.64, -1.12), (.56, -1.2), (.4, -1.2)], 72, PAINT,
                 lambda r, z, a: 3 + (np.degrees(a) % 360 > 180), per=5, wob=.03, seed=61 + s, k=.7))
    return m


def shin(s):
    m = M()
    m.join(cyl(.44, .92, IRON, 1, 40, .07), T(ry=90))
    m.join(cyl(.24, 1.02, BRASS, 2, 28, .05), T(ry=90))
    m.join(lathe([(.0, .22), (.24, .19), (.42, .08), (.52, -.12), (.52, -.2)], 48, PAINT, 3, per=4, wob=.02, thick=.07,
                 under=UNDER, k=.6), T(0, -.34, .02, rx=68))
    def cls(r, z, a): return np.where((z < -1.62) & (z > -1.86), VERM, np.where(z < -1.99, IRON, PAINT))
    def pid(r, z, a):
        h = (np.abs(np.degrees(a)) > 90) * 1
        return np.where(z < -1.99, 9, np.where((z < -1.62) & (z > -1.86), 8, np.where(z < -1.8, 7, 5 + h)))
    m.join(lathe([(.36, -.22), (.52, -.26), (.62, -.42), (.68, -.8), (.77, -1.2), (.93, -1.58), (1.07, -1.84), (1.14, -1.97),
                  (1.14, -1.97), (1.12, -2.10), (.98, -2.12), (.85, -1.9)], 112, cls, pid, per=6, wob=.03, seed=71 + s, k=.72))
    return m


def shin_extra(m, s):
    R = lambda z: np.interp(-z, [.42, .8, 1.2, 1.58], [.62, .68, .77, .93])
    for i in range(4):
        z = -.55 - .27 * i; r = R(z)
        q = lambda a, o: ((r + o) * math.sin(d2r(a)), -(r + o) * math.cos(d2r(a)), z)
        a = s * 80
        m.join(tube([q(a - 11, -.02), q(a - 11, .11), q(a + 11, .11), q(a + 11, -.02)], .024, IRON, 31, 8))
    for i in range(24):
        a = 15 * i; r = .915
        m.join(sphere(.032, IRON, 32, 5, 8, 0), T(r * math.sin(d2r(a)), -r * math.cos(d2r(a)), -1.555, rx=90, rz=a))
    return m


def foot(s):
    m = M()
    m.join(sphere(.42, IRON, 1, 14, 28), T(z=-.02))
    def pid(r, z, a):
        d = np.degrees(a)
        toe = np.where(np.abs(d) < 16, 1, np.where(np.abs(d) < 50, 2 + (d > 0), 4))
        return np.where(z < -.58, 9, 4 + toe)
    m.join(lathe([(.62, -.72), (.98, -.72), (1.04, -.66), (1.04, -.58), (1.0, -.56), (.98, -.40), (.80, -.20), (.5, -.08),
                  (.2, -.04)], 96, lambda r, z, a: np.where(z < -.58, IRON, PAINT), pid, per=5, sy=1.22, wob=.03,
                 seed=81 + s, k=.7), T(0, -.22, 0))
    m.join(torus(.60, .09, BRASS, 20, 56, 10), T(0, -.1, -.74))
    m.join(disc(.60, DARK, 21, 48, up=-1), T(0, -.1, -.70))
    return m


def bell(s):
    m = M()
    def cls(r, z, a): return BRONZE
    def pid(r, z, a): return np.where(z > -.42, 1, np.where(z > -.55, 2, np.where(z < -1.42, 3, 4)))
    m.join(lathe([(.0, .02), (.28, .0), (.48, -.08), (.58, -.26), (.60, -.42), (.60, -.42), (.63, -.44), (.63, -.53), (.60, -.55),
                  (.60, -.55), (.62, -.9), (.66, -1.25), (.74, -1.42), (.80, -1.46), (.82, -1.60), (.80, -1.70)], 96, cls, pid,
                 per=4, wob=.02, seed=91 + s, thick=.10, under=DARK, k=.72))
    m.join(torus(.16, .055, IRON, 10, 28, 8), T(z=.12, ry=90))
    m.join(disc(.60, DARK, 12, 40, up=-1), T(z=-1.05))
    m.join(cyl(.16, .9, IRON, 13, 20), T(0, -.42, -.05, rx=90))
    return m


def parts():
    """list of (name, joint, M)"""
    P = [("pelvis", "pelvis", pelvis().scaled(1.12)), ("torso", "torso", torso().scaled(*TS)),
         ("neck", "neck", neck().scaled(1.02)), ("head", "head", head().scaled(HS))]
    for s, x in (("L", 1), ("R", -1)):
        P += [(f"lidU{s}", f"lidU{s}", lid(x, 1).scaled(HS)), (f"lidD{s}", f"lidD{s}", lid(x, -1).scaled(HS)),
              (f"sh{s}", f"sh{s}", shoulder(x).scaled(SS)), (f"ua{s}", f"ua{s}", upper_arm(x).scaled(AT, AT, UA / 1.75)),
              (f"fa{s}", f"fa{s}", forearm(x).scaled(AT, AT, FA / 2.15)), (f"ha{s}", f"ha{s}", hand(x).scaled(HA)),
              (f"th{s}", f"th{s}", thigh(x).scaled(LT, LT, 1)), (f"sn{s}", f"sn{s}", shin_extra(shin(x), x).scaled(LT, LT, 1)),
              (f"ft{s}", f"ft{s}", foot(x).scaled(FS)), (f"be{s}", f"be{s}", bell(x).scaled(BS))]
        for i in range(3):
            P += [(f"f{i}a{s}", f"f{i}a{s}", finger_seg(.44, .175, True, 1).scaled(HA)),
                  (f"f{i}b{s}", f"f{i}b{s}", finger_seg(.38, .16, True, 1).scaled(HA)),
                  (f"f{i}c{s}", f"f{i}c{s}", finger_seg(.32, .145, False, 1).scaled(HA))]
        P += [(f"t0{s}", f"t0{s}", finger_seg(.46, .19, True, 1).scaled(HA)),
              (f"t1{s}", f"t1{s}", finger_seg(.38, .165, False, 1).scaled(HA))]
    P.append(("hat", "head", hat().scaled(HS)))
    # how each surface faced the sky while it knelt: that is where moss grew
    W = fk(solve(KNEEL))
    for n, j, m in P:
        m.wear()
        _, sn = m.arr()
        m.up = [(sn @ W[j][:3, :3].T)[:, 2] * .5 + .5]
    return P


# poses ---------------------------------------------------------------------------------------
def solve(spec):
    """Turn a compact pose spec into joint rotations.

    spec keys: pel (x,y,z), pel_r (rx,ry,rz), torso, neck, head (deg triples),
    foot_L/R (x,y,z ankle), foot_Lr/Rr (deg), knee_L/R pole,
    hand_L/R (x,y,z wrist, world) with hand_Lr/Rr world rotation (deg), elbow_L/R pole,
    or arm_L/R FK triples ((ua),(fa),(ha)). curl_L/R (a,b,c), sh_L/R, lid (0 shut..1 wide), low (lower lid, follows lid), brow, bells (out, back).
    """
    s = spec
    P = {"root": T(*s.get("pel", (0, 0, 4.35)))}
    P["pelvis"] = rot(*s.get("pel_r", (0, 0, 0)))
    P["torso"] = rot(*s.get("torso", (0, 0, 0)))
    P["neck"] = rot(*s.get("neck", (0, 0, 0)))
    P["head"] = rot(*s.get("head", (0, 0, 0)))
    for q, x in (("L", 1), ("R", -1)):
        P[f"sh{q}"] = rot(*s.get(f"sh_{q}", (0, 0, 0)))
        o, b = s.get("bells", (0, 0))
        P[f"be{q}"] = rot(b, -x * o, 0)
        lu = s.get(f"lid_{q}", s.get("lid", .5))
        yaw = x * 21
        # upper rim sits at -35 deg when shut and +65 when wide; brow > 0 is gentle, < 0 is stern
        P[f"lidU{q}"] = rot(0, 0, yaw) @ rot(0, x * s.get("brow", 0), 0) @ rot(-(45 + 100 * lu), 0, 0)
        P[f"lidD{q}"] = rot(0, 0, yaw) @ rot(75 + 48 * s.get(f"low_{q}", s.get("low", lu)), 0, 0)
    W = fk(P)
    inv = np.linalg.inv
    for q, x in (("L", 1), ("R", -1)):
        # legs
        if f"foot_{q}" in s:
            hip = W["pelvis"] @ np.array([x * .95, 0, -.10, 1])
            a, b, h = ik2(hip[:3], s[f"foot_{q}"], TH, SN, s.get(f"knee_{q}", (x * .25, -1, .1)))
            A, B = aim(a, h), aim(b, h)
            if A[0, 0] < 0: A, B = aim(a, -h), aim(b, -h)
            P[f"th{q}"] = _r(inv(_r(W["pelvis"])) @ A)
            P[f"sn{q}"] = _r(inv(A) @ B)
            P[f"ft{q}"] = _r(inv(B) @ rot(*s.get(f"foot_{q}r", (0, 0, 0))))
        else:
            for n, v in zip((f"th{q}", f"sn{q}", f"ft{q}"), s.get(f"leg_{q}", ((0, 0, 0),) * 3)): P[n] = rot(*v)
        # arms
        Wq = fk(P)
        if f"hand_{q}" in s:
            sh = Wq[f"sh{q}"] @ np.array([x * .48, 0, -.14, 1])
            a, b, h = ik2(sh[:3], s[f"hand_{q}"], UA, FA, s.get(f"elbow_{q}", (x, 1, 0)))
            A, B = aim(a, h), aim(b, h)
            if A[0, 0] < 0: A, B = aim(a, -h), aim(b, -h)
            P[f"ua{q}"] = _r(inv(_r(Wq[f"sh{q}"])) @ A)
            P[f"fa{q}"] = _r(inv(A) @ B)
            P[f"ha{q}"] = _r(inv(B) @ rot(*s.get(f"hand_{q}r", (0, 0, 0))))
        else:
            for n, v in zip((f"ua{q}", f"fa{q}", f"ha{q}"), s.get(f"arm_{q}", ((0, 0, 0),) * 3)): P[n] = rot(*v)
        c = s.get(f"curl_{q}", (18, 22, 18))
        for i in range(3):
            sp = (i - 1) * s.get(f"spread_{q}", 5)
            P[f"f{i}a{q}"] = rot(0, -sp, 0) @ rot(c[0], 0, 0)
            P[f"f{i}b{q}"] = rot(c[1], 0, 0)
            P[f"f{i}c{q}"] = rot(c[2], 0, 0)
        th = s.get(f"thumb_{q}", (20, 38, 25))
        P[f"t0{q}"] = rot(th[0], x * th[1], 0)
        P[f"t1{q}"] = rot(th[2], x * th[2] * -.3, 0)
    return P


def _r(m):
    r = np.eye(4); r[:3, :3] = m[:3, :3]
    return r


STAND = dict(pel=(0, 0, 4.50), foot_L=(1.20, -.1, SOLE), foot_R=(-1.20, .1, SOLE), foot_Lr=(0, 0, 10), foot_Rr=(0, 0, -10),
             torso=(5, 0, 0), arm_L=((2, -15, 0), (-16, 0, 0), (0, 0, 0)), arm_R=((2, 15, 0), (-16, 0, 0), (0, 0, 0)), lid=.9)

# one knee down (its right), left foot planted, right hand on the ground, head bowed
KNEEL = dict(pel=(0, 1.05, 1.86), pel_r=(12, 0, 0), torso=(20, 0, -3), neck=(1, 0, 0), head=(2, 0, -8),
             foot_L=(1.35, -1.45, SOLE), foot_Lr=(0, 0, 8), knee_L=(.22, -1, .6),
             foot_R=(-1.15, 2.05, .84), foot_Rr=(70, 0, -4), knee_R=(-.12, -1, -.5),
             hand_R=(-2.62, -1.72, .50), hand_Rr=(-88, 0, 12), elbow_R=(-1, .5, .25), curl_R=(-2, 6, 10), thumb_R=(4, 46, 10),
             hand_L=(1.10, -2.55, 3.05), hand_Lr=(-42, 0, -20), elbow_L=(1, .35, .1), curl_L=(24, 30, 24), lid=0.)
