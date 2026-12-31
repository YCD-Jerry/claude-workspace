"""Cuts 1-6: before dawn, the bird, the first ray, the light inside."""
import numpy as np, math, cv2, os
import film
from film import cut, cel, glow, bg, R
from comp import *
import comp, fx

PRE = dict(sun=(-.8, .25, -.55), key=(.70, .80, .80), amb=(.43, .55, .61), dark=(.29, .40, .47), rim=(190, 204, 196), rimdir=(.85, -.5, 2.6),
           moss=.55, weight=.95, ink=(22, 30, 34), inklit=(44, 46, 46), inkgreen=(18, 40, 36), leafrnd=.5, leafrim=False, fol=(.80, .96, 1.12))
YX = np.mgrid[0:H, 0:W].astype(np.float32); Y, X = YX


def wind(t, T, a=(1.3, .5, 0)):
    w = 2 * math.pi / T; return np.array(a) * (math.sin(w * t) + .5 * math.sin(2 * w * t + 1))


def io(a, b, f):
    """eased 0..1 between frames a and b"""
    return float(sm(a, b, f))


def poly(pts, blur=0, w=W, h=H):
    m = np.zeros((h, w), np.float32); cv2.fillPoly(m, [np.int32(np.array(pts) * 8)], 1, cv2.LINE_AA, 3); return cv2.GaussianBlur(m, (0, 0), blur) if blur else m


def finish(a, f, thr=.66, amt=.28, vig=.16, **g):
    a = bloom(a, thr, amt); a = grade(a, **g) if g else a
    if vig: a = a * (1 - vig * np.clip(((X - W / 2) / W * 1.15) ** 2 + ((Y - H / 2) / H * 1.15) ** 2, 0, 1) * 1.6)[..., None]
    return grain(a, f, .005)


@cut("c01", 216)
class C01:
    crop, N = (420, 0, 1000, 900), 24
    sc = dict(PRE, rimdir=(.85, -.5, 2.2), moss=.7, weight=.55, leafrnd=.4, leafink=2.5)

    def cels(s, h):
        import stage, robot
        st = stage.Stage(fine=1.5, density=1.3); st.pose(robot.KNEEL); st.settle(20); D, az = 26, math.radians(40)
        loc = (-D * math.sin(az), -D * math.cos(az), 1.2); st.camera(loc, (loc[0] + math.sin(az) * 10, loc[1] + math.cos(az) * 10, 1.2), 35, shift=(-.012, .155), crop=s.crop)
        for f in range(-72, 72):
            st.step(1 / 24, wind(f / 24, 3.0))
            if f >= 0 and f % 3 == 0: st.rustle(f / 24, .05, 3.0); h.draw(st, "robot", f // 3, s.sc, 0)

    def __init__(s): s.b = None

    def still(s):
        b = s.b = bg("bg01"); s.low = cv2.remap(b, X, Y + 34 * (1 - sm(850, 1078, Y)), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        # low bushes and grass in front of it, cut from the painting itself
        s.g = grassline([0, 700, 760, 830, 900, 980, 1060, 1140, 1220, 1300, 1920], [812, 772, 776, 782, 792, 797, 794, 786, 773, 764, 812], seed=5, blade=20, thick=3.4, dens=1.3)

    def plate(s, f):
        """the sleeper painted into the forest: one picture, a slow push with real depth, mist passing in front"""
        if s.b is None:
            s.b = bg("bg01r"); s.low = cv2.remap(s.b, X, Y + 34 * (1 - sm(850, 1078, Y)), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            # how near each part of the picture is: framing trunks and bushes 1, the sleeper .45, sky 0
            e = np.maximum(sm(330, 860, np.abs(X - 965)), sm(800, 1040, Y)); s.near = cv2.GaussianBlur(np.clip(.45 + .55 * e - .30 * (1 - sm(0, 420, Y)) * (1 - e), 0, 1).astype(np.float32), (0, 0), 60)
            s.lv = fx.Leaves(5, 77, (300, -300, 1500, 300), (7, 13), (-26, -8), (34, 62), swirl=30)
        t = f / 24; a = s.b
        for sx, sy, v, y0, y1, y2, y3, op, sd in ((560, 90, 11, 470, 660, 800, 890, .50, 3), (430, 46, -7, 720, 800, 840, 910, .46, 12), (700, 120, 16, 250, 420, 560, 760, .20, 21)):
            m = np.clip(field(sx, sy, 100 + t * v, 0, t * .12, seed=sd) * 1.7 - .52, 0, 1) * sm(y0, y1, Y) * (1 - sm(y2, y3, Y)) * sm(380, 640, X) * (1 - sm(1280, 1540, X)); a = over(a, np.float32([.52, .63, .68]), m * op)
        a = screen(a, np.float32([.30, .17, .08]) * (np.exp(-((X - 880) / 420) ** 2 - ((Y - 90) / 170) ** 2) * (.06 + .34 * io(40, 216, f)))[..., None])
        u = io(-30, 236, f); z = 1 + u * (.050 + .070 * s.near); a = cv2.remap(a, (960 + (X - 960) / z).astype(np.float32), (560 + (Y - 560) / z).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        C, A = s.lv.draw((f - f % 2) / 24, 1.0, (.55, .68, .66)); q = io(30, 70, f); a = a * (1 - A[..., None] * q) + C * A[..., None] * q
        a = finish(a, f, .62, .32, con=1.02); return a * io(4, 46, f)

    def shoot(s, f):
        if os.path.exists(f"{R}/paint/bg01r.png"): return s.plate(f)
        if s.b is None: s.still()
        t = f / 24; x, y, w, h = s.crop; C, A = cel("c01", "robot", (f // 3) % s.N, (x - 28, y - 104, w, h)); a = s.b
        # it sits in the far mist: air over it, thickest near the ground
        n = field(420, 110, 300 + t * 9, 0, t * .10, seed=8); hz = np.clip(.20 + .55 * sm(500, 830, Y) + (n - .5) * .8 * sm(250, 700, Y), 0, .92)[..., None]
        air = np.float32([.30, .45, .52]) * (.90 + .22 * sm(300, 800, Y))[..., None]
        sh = np.exp(-((X - 955) / 330) ** 2 - ((Y - 822) / 26) ** 2) * .45; a = a * (1 - sh[..., None] * np.float32([1, .85, .75]))
        a = over(a, C * (1 - hz) + air * hz, A); a = over(a, s.low, s.g)
        for sx, sy, v, y0, y1, y2, y3, op, sd in ((620, 70, 12, 620, 740, 800, 880, .62, 3), (430, 46, -7, 740, 800, 830, 900, .50, 12)):
            m = np.clip(field(sx, sy, 100 + t * v, 0, t * .12, seed=sd) * 1.6 - .42, 0, 1) * sm(y0, y1, Y) * (1 - sm(y2, y3, Y)) * sm(420, 620, X) * (1 - sm(1300, 1500, X))
            a = over(a, np.float32([.50, .60, .67]), m * op)
        # the sky in the gap warms a little
        a = screen(a, np.float32([.30, .17, .08]) * (np.exp(-((X - 880) / 420) ** 2 - ((Y - 90) / 170) ** 2) * (.10 + .35 * io(40, 216, f)))[..., None])
        z = 1 + .085 * io(-30, 236, f); a = view(a, 960, 540 + 22 * (z - 1) / .085, z)
        a = finish(a, f, .62, .32, con=1.02); return a * io(4, 46, f)


@cut("c02", 108)
class C02:
    w, h = 2080, 1170
    sc = dict(PRE, weight=1.0, leafrnd=.45, moss=.22)

    def cels(s, h):
        import stage, robot
        fl = stage.flora([(-2.6, -2.6, 2.0, .5), (-1.0, -3.4, 1.6, .5), (1.3, -2.2, 1.5, .5), (-4.6, -3.9, 1.7, .42), (-6.0, -2.0, 1.7, .42), (-4.4, -6.0, 1.6, .34), (-6.6, -5.6, 1.4, .3)], 3, fs=.72).join(stage.turf(-13, -9, 7, 9))
        st = stage.Stage(fl, res=(s.w, s.h), pct=135, fine=.72, trees=False, only=("thR", "snR", "ftR", "faR", "haR", "torso", "snL", "ftL", "thL", "haL", "faL", "pelvis") + tuple(f"f{i}{j}{k}" for i in range(3) for j in "abc" for k in "LR"))
        st.pose(robot.KNEEL); st.settle(20); st.camera((-8.0, -9.6, 1.55), (-2.62, -2.75, .82), 66)
        for f in range(-24, s.n):
            st.step(1 / 24, wind(f / 24, 3.0))
            if f >= 0 and f % 3 == 0: st.sway(f / 24, .055); h.draw(st, "hand", f // 3, s.sc, 0)

    def rest(s):
        """the shade under the hand, where it has pressed the grass for centuries; its edge is broken by the blades"""
        P = np.array([(585, 676), (700, 713), (800, 735), (880, 742), (960, 733), (1060, 730), (1110, 724), (1180, 747), (1290, 759), (1330, 780), (1400, 810), (1440, 814), (1490, 793), (1512, 764), (1540, 777), (1590, 780), (1640, 752), (1720, 752), (1757, 722)], float) + [89, 58]
        x = np.arange(s.w); g = np.random.default_rng(3); n, m = ((lambda v: (v - v.mean()) / v.std())(cv2.GaussianBlur(g.random((1, s.w)).astype(np.float32), (0, 0), k)[0]) for k in (2.4, 15)); a, b = P[0, 0], P[-1, 0]
        top = np.interp(x, P[:, 0], P[:, 1]); d = np.clip(46 + 13 * n + 10 * m, 8, 110) * sm(a - 20, a + 90, x) * (1 - sm(b - 70, b, x)); bot = np.interp(x + 24, P[:, 0], P[:, 1]) + d
        y = np.arange(s.h)[:, None]; return cv2.GaussianBlur(((y > top[None] + 1) & (y < bot[None]) & (x[None] > a - 20) & (x[None] < b)).astype(np.float32), (0, 0), .9)

    def shoot(s, f):
        if not hasattr(s, "sh"): s.sh = s.rest()[..., None] * np.float32([.56, .46, .40])
        t = f / 24; C, A = cel("c02", "hand", f // 3, None); C = C * (1 - s.sh); p = f / s.n; q = np.dstack([C * A[..., None], A]); cx, cy = 960 + 160 * p, s.h - 540 - 14 - 40 * (1 - p)
        q = view(q, cx, cy, 1.0); C, A = q[..., :3], q[..., 3]; b = bg("bg02", 2112, 1188); a = view(b, 1000 + 70 * p, 600 - 20 * (1 - p), 1.0)
        a = over(a, np.float32([.42, .57, .62]), .25 * sm(700, 300, Y)); a = a * (1 - A[..., None]) + C
        for sx, sy, v, y0, y1, op, sd in ((800, 150, 26, 150, 620, .50, 3), (600, 90, 44, 420, 900, .26, 9)):
            m = np.clip(field(sx, sy, 100 + t * v + 160 * p, 0, t * .14, seed=sd) * 1.6 - .5, 0, 1) * sm(y0 - 160, y0 + 60, Y) * (1 - sm(y1 - 160, y1, Y)); a = over(a, np.float32([.47, .60, .645]), m * op)
        a = a * (1 - .24 * sm(760, 1120, Y))[..., None]; a = screen(a * 1.13, np.float32([.10, .17, .19]) * (np.exp(-((X - 60) / 760) ** 2 - ((Y - 120) / 520) ** 2) * (.7 + .3 * p))[..., None])     # day is coming, over there
        return finish(a, f, .62, .30, con=1.04)


# the bird ---------------------------------------------------------------------------------
class Perch:
    """draws the bluetail alone, cropped to where it is"""
    def __init__(s, st, h, c, loc, look, lens, res=(W, H), size=.26):
        import bl, bird; s.st, s.h, s.c, s.cam, s.res, s.size, s.bl, s.bird, s.o = st, h, c, (loc, look, lens), res, size, bl, bird, None

    def draw(s, i, P, yaw=0, pitch=0, roll=0, scene=PRE, **k):
        if not s.h.mine("bird", i): return
        from geo import T
        if s.o: s.bl.remove(s.o)
        Wb = T(*P, rx=pitch, ry=roll, rz=yaw, s=s.size); s.o = s.bl.add("bird", s.bird.bird(**k), 90); s.bl.place(s.o, Wb); s.st.solo(True)
        s.st.camera(*s.cam); q = s.bl.proj(np.array([[x, y, z, 1] for x in (-.8, .8) for y in (-.8, .9) for z in (-.1, 1.2)]) @ Wb.T[:, :3])
        x0, y0 = np.floor(q[:, :2].min(0)) - 8; x1, y1 = np.ceil(q[:, :2].max(0)) + 8; w, h = int(x1 - x0) // 4 * 4 + 4, int(y1 - y0) // 4 * 4 + 4
        s.st.camera(*s.cam, crop=(int(x0), int(y0), w, h)); s.st.draw(film.cpath(s.c, "bird", i), dict(scene, zthr=.0008), i); s.o.hide_render = True; s.st.solo(False); s.st.camera(*s.cam)


def aim_px(cam, px, py, z, w=W, h=H):
    """world point under a frame pixel at depth z"""
    l, k, f = cam; l = np.array(l, float); fw = np.array(k, float) - l; fw /= np.linalg.norm(fw); rt = np.cross(fw, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); q = 36 / f / w
    return l + fw * z + rt * (px - w / 2) * q * z - up * (py - h / 2) * q * z


def hermite(keys, f):
    """smooth path through (frame, point) keys"""
    t = [k[0] for k in keys]; P = np.array([k[1] for k in keys], float); f = min(max(f, t[0]), t[-1]); i = min(max(np.searchsorted(t, f) - 1, 0), len(t) - 2)
    m = np.gradient(P, np.array(t, float), axis=0); h = t[i + 1] - t[i]; u = (f - t[i]) / h
    return (2 * u ** 3 - 3 * u ** 2 + 1) * P[i] + (u ** 3 - 2 * u ** 2 + u) * h * m[i] + (-2 * u ** 3 + 3 * u ** 2) * P[i + 1] + (u ** 3 - u ** 2) * h * m[i + 1]


def snap(keys, f):
    """held values, birds move in jerks: last key at or before f"""
    v = keys[0][1]
    for k, x in keys:
        if f >= k: v = x
    return v


@cut("c03", 180)
class C03:
    cam, N = ((-9.6, -11.6, 4.7), (-1.5, -1.15, 5.72), 72), 20
    sc = dict(PRE, moss=.22)
    land = np.array([-2.66, -1.03, 5.66])

    def cels(s, h):
        import stage, robot
        st = stage.Stage(fine=.75, density=1.0); st.pose(robot.KNEEL); st.settle(20); st.camera(*s.cam)
        for f in range(-60, 60):
            st.step(1 / 24, wind(f / 24, 2.5))
            if f >= 0 and f % 3 == 0: st.rustle(f / 24, .035, 2.5); h.draw(st, "robot", f // 3, s.sc, 0)
        b = Perch(st, h, "c03", *s.cam); st.solo(True)
        for f in range(48, s.n):
            i = s.bi(f)
            if i == f: b.draw(i, scene=s.sc, **s.act(f))

    def bi(s, f): return f if f < 98 else f - f % 2                 # ones in flight, twos on its feet

    def act(s, f):
        c = s.cam; L = s.land
        path = [(48, aim_px(c, 2010, 40, 10.2)), (58, aim_px(c, 1560, 210, 10.8)), (66, aim_px(c, 1180, 330, 11.4)), (74, aim_px(c, 880, 330, 12.0)), (82, aim_px(c, 690, 350, 12.4)), (92, L)]
        beat = lambda q: [(62, 0), (14, 0), (-34, .05), (4, .45)][q % 4]
        if f < 92:
            P = hermite(path, f); yaw = np.interp(f, [48, 74, 84, 92], [-122, -118, -100, -62]); pitch = np.interp(f, [48, 60, 70, 80, 88, 92], [18, 10, -4, -20, -42, -20]); roll = np.interp(f, [48, 60, 74, 84, 92], [-24, -16, 10, 6, 0])
            if f < 57: fl, fo = beat(f)
            elif f < 65: fl, fo = (-6, .62)
            elif f < 78: fl, fo = beat(f)
            elif f < 84: fl, fo = (34, 0)
            else: fl, fo = [(66, 0), (24, 0), (-14, 0), (30, .2)][f % 4]
            return dict(P=P, yaw=yaw, pitch=pitch, roll=roll, flap=fl, fold=fo, tuck=1 if f < 80 else 0, spread=.25 if f < 78 else .7, head_pitch=-pitch * .7)
        d = np.array([.62, -.42, .02]); h1, h2 = L + d * .30, L + d * .62
        P = L.copy(); k = dict(yaw=-62, head_yaw=0, spread=.25)
        if f < 94: k.update(flap=44, fold=.35, bob=-.04, pitch=-8); P[2] -= .012
        elif f < 96: k.update(flap=16, fold=.8, bob=-.06); P[2] -= .018
        elif f < 98: k.update(bob=-.05, spread=.4); P[2] -= .012
        else:
            k["bob"] = snap([(0, -.02), (100, 0)], f); k["yaw"] = snap([(0, -62), (128, -30), (130, 0), (142, 25), (144, 46)], f)
            k["head_yaw"] = snap([(0, 0), (108, -18), (110, -40), (118, 12), (120, 38), (130, 20), (136, -20), (146, 20), (154, 30)], f); k["head_tilt"] = snap([(0, 0), (120, -10), (136, 0), (156, -14), (158, -24)], f)
            k["head_pitch"] = snap([(0, 0), (146, -6), (156, -14)], f); k["tlift"] = snap([(0, 0), (112, 22), (116, 0), (168, 26), (172, 0)], f)
            if 126 <= f < 128: k.update(bob=-.05); P[2] -= .015
            elif 128 <= f < 130: P = (L + h1) / 2 + [0, 0, .10]; k.update(pitch=-8, flap=18, fold=.85)
            elif 130 <= f < 140: P = h1.copy(); P[2] -= .012 * (f < 132)
            elif 140 <= f < 142: P = h1.copy(); k.update(bob=-.05); P[2] -= .015
            elif 142 <= f < 144: P = (h1 + h2) / 2 + [0, 0, .09]; k.update(pitch=-6)
            elif f >= 144: P = h2.copy(); P[2] -= .012 * (f < 146)
        return dict(P=P, **k)

    def shoot(s, f):
        t = f / 24; z = 1.0 + .03 * io(0, 180, f); C, A = cel("c03", "robot", (f // 3) % s.N); b = bg("bg03", 2112, 1188); a = cv2.GaussianBlur(view(b, 1056 + 14 * t / 7.5, 594, 1.0), (0, 0), 2.2)
        w = io(110, 180, f)                                             # the sky behind it warms
        a = screen(a, np.float32([.34, .22, .10]) * (np.exp(-((X - 1750) / 620) ** 2 - ((Y - 420) / 420) ** 2) * (.15 + .75 * w))[..., None])
        m = np.clip(field(700, 170, 100 + t * 14, 0, t * .12, seed=5) * 1.5 - .45, 0, 1); a = over(a, np.float32([.45, .59, .62]) + np.float32([.16, .08, -.02]) * w, m * .38)
        a = over(a, C, A)
        if f >= 48:
            i = s.bi(f); Cb, Ab = cel("c03", "bird", i, "auto")
            if f >= 90:                                                  # its shadow in the moss
                p = s.px(s.act(f)["P"]); e = np.exp(-((X - p[0] + 6) / 34) ** 2 - ((Y - p[1] - 2) / 10) ** 2) * .5; a = a * (1 - e * A)[..., None]
            a = over(a, Cb, Ab)
        a = view(a, 960 - 60 * (z - 1) / .03 * .3, 540 + 6 * (z - 1) / .03, z)
        m = np.clip(field(900, 130, 500 + t * 34, 0, t * .16, seed=15) * 1.6 - .55, 0, 1) * sm(700, 1000, Y); a = over(a, np.float32([.45, .58, .62]), m * .42)
        return finish(a, f, .62, .30, con=1.03)

    def px(s, P):
        l, k, fl = s.cam; l = np.array(l, float); fw = np.array(k, float) - l; fw /= np.linalg.norm(fw); rt = np.cross(fw, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); q = P - l; d = q @ fw
        return W / 2 + W * fl / 36 * (q @ rt) / d, H / 2 - W * fl / 36 * (q @ up) / d


SIT = np.array([-1.22, -1.43, 5.46])                                      # beside its cheek
RAY = dict(PRE, sun=(-.55, .80, -.15), key=(1.20, 1.0, .68), sky=(.66, .77, .78), skydir=(-.8, .25, -.55), term=.02, moss=.22, fol=(.84, .98, 1.06), inklit=(96, 58, 38), soft=3.0)


@cut("c04", 144)
class C04:
    cam = ((-4.9, -10.2, 2.9), (-.2, -1.7, 5.8), 72)

    def open(s, f): return 2.7 - 5.3 * float(sm(10, 118, f)) - .25 * math.sin(f / 24 * 1.3)      # where the shade ends

    def cels(s, h):
        import stage, robot, bl
        from geo import T
        st = stage.Stage(fine=.75, density=1.0); st.pose(robot.KNEEL); st.settle(20); st.camera(*s.cam); st.obj("hat").visible_shadow = False
        c = np.array([-.3, -1.7, 5.7]); g = stage.twigs(RAY["sun"], c); go = st.add("gobo", g); go.visible_camera = False; u = g.u
        # what is left of the brim's shade
        from geo import disc, DARK
        br = st.add("brim", disc(1.0, DARK, 0, 40, 0), st.W["head"] @ T(0, -.02, .93)); br.visible_camera = False; b = Perch(st, h, "c04", *s.cam)
        for f in range(-30, s.n):
            st.step(1 / 24, wind(f / 24, 3.0, (.9, .4, 0)))
            if f >= 0 and f % 3 == 0:
                o = u * s.open(f); bl.place(go, T(*o)); st.rustle(f / 24, .03, 3.0); h.draw(st, "robot", f // 3, RAY, 0)
        st.solo(True)
        for f in range(0, s.n, 3):
            go.location = u * s.open(f); k = dict(yaw=52, head_yaw=snap([(0, 14), (40, -30), (42, -52), (60, -20), (63, 8), (96, 24)], f), head_tilt=snap([(0, 0), (63, -12), (100, -20)], f), head_pitch=snap([(0, 0), (96, -12)], f))
            b.draw(f // 3, SIT, scene=RAY, **k)

    def shoot(s, f):
        t = f / 24; C, A = cel("c04", "robot", f // 3); Cb, Ab = cel("c04", "bird", f // 3, "auto"); w = io(6, 110, f)
        a = cv2.GaussianBlur(view(bg("bg03", 2112, 1188), 1180, 560, 1.12), (0, 0), 5); a = screen(a, np.float32([.52, .36, .17]) * (np.exp(-((X - 1950) / 760) ** 2 - ((Y - 260) / 560) ** 2) * (.25 + .75 * w))[..., None])
        a = over(a, C, A); e = np.exp(-((X - 452) / 60) ** 2 - ((Y - 672) / 14) ** 2) * .4; a = a * (1 - e * A)[..., None]; a = over(a, Cb, Ab)
        # the shaft of light itself
        bm = beams((2350, -420), 146, 26, t * .35, 5, reach=3300, soft=14) * w; a = screen(a, np.float32([.60, .44, .22]) * bm[..., None] * .55)
        from fx import motes
        a = screen(a, np.float32([1.0, .86, .56]) * (motes(t, 70, 4, r=(1.0, 2.8), drift=(-10, 7)) * np.clip(bm * 2.2, 0, 1) * .8)[..., None])
        z = 1 + .035 * io(0, 150, f); a = view(a, 960, 540 + 10 * (z - 1) / .035, z)
        return finish(a, f, .70, .34, con=1.03)


@cut("c05", 120)
class C05:
    cam = ((-4.6, -10.0, 2.7), (-.2, -1.35, 3.1), 78)

    def lamp(s, f):
        """old filament: two failed starts, then it holds"""
        k = [(0, 0), (30, 0), (32, .42), (34, .16), (36, .05), (38, 0), (50, 0), (52, .62), (54, .30), (56, .55), (58, .14), (62, .04), (70, 0), (74, .30), (76, .70), (80, .46), (84, .78), (92, .90), (104, 1.0), (119, .96)]
        return float(np.interp(f, [q[0] for q in k], [q[1] for q in k]))

    def cels(s, h):
        import stage, robot
        st = stage.Stage(fine=.75, density=1.0, trees=False); st.pose(robot.KNEEL); st.settle(20); st.camera(*s.cam)
        for f in range(-30, s.n):
            st.step(1 / 24, wind(f / 24, 3.0, (.8, .3, 0)))
            if f >= 0 and f % 2 == 0: h.draw(st, "robot", f // 2, dict(PRE, moss=.12, lamp=s.lamp(f), lampat=(0, -.8775, 1.844, 2, -1.62)), 0)

    def shoot(s, f):
        t = f / 24; i = f // 2; C, A = cel("c05", "robot", i); g = glow("c05", "robot", i); l = s.lamp(f - f % 2); a = cv2.GaussianBlur(bg("bg03"), (0, 0), 6); a = over(a, C, A)
        if l > 0:
            q = cv2.resize(g, (W // 4, H // 4), interpolation=cv2.INTER_AREA); q = cv2.GaussianBlur(q, (0, 0), 16) * 1.5 + cv2.GaussianBlur(q, (0, 0), 48) * 1.7 + cv2.GaussianBlur(q, (0, 0), 5) * .5
            a = screen(a, np.float32([.92, .55, .22]) * np.clip(cv2.resize(q, (W, H)), 0, 1)[..., None] * (.35 + .65 * l))
        a = a * (1 - .10 * (1 - l)); m = np.clip(field(900, 200, t * 20, 0, t * .14, seed=6) * 1.5 - .5, 0, 1); a = over(a, np.float32([.42, .55, .59]), m * .16)
        z = 1 + .06 * io(-10, 130, f); a = view(a, 960 - 14 * (z - 1) / .06, 540 + 26 * (z - 1) / .06, z)
        return finish(a, f, .66, .34, con=1.03)


@cut("c06", 120)
class C06:
    cam = ((-3.0, -9.8, .8), (-.32, -1.9, 5.45), 112)
    sc = dict(RAY, sun=(-.42, .86, .12), term=.10, soft=6.5)

    def act(s, f):
        from stage import at
        k = [(0, dict(lid_R=0., lid_L=0., eR=0., eL=0., lx=0., ly=-.05, brow=0., hz=0., hx=0.), "io"), (14, dict(lid_R=0., eR=0.), "io"), (18, dict(lid_R=.10, eR=.45), "out"), (28, dict(lid_R=.16, eR=.70), "io"),
             (30, dict(lid_L=0., eL=0.), "io"), (34, dict(lid_L=.10, eL=.5), "out"), (44, dict(lid_R=.24, lid_L=.20, eR=.85, eL=.8), "io"), (54, dict(lid_R=.56, lid_L=.52, eR=1., eL=1., hx=0.), "out"), (62, dict(lid_R=.58, lid_L=.56), "io"),
             (64, dict(lid_R=.08, lid_L=.06), "io"), (68, dict(lid_R=.62, lid_L=.62, lx=0., ly=-.05, brow=0., hz=0.), "out"), (76, dict(lx=0., ly=-.05, brow=0., hz=0.), "io"), (80, dict(lx=-.30, ly=-.10), "out"), (90, dict(brow=9., hz=-3.5, lid_R=.66, lid_L=.66), "io"), (120, dict(brow=9., hz=-3.8, lid_R=.68, lid_L=.68, lx=-.30, ly=-.10, eR=1., eL=1., hx=0.), "io")]
        return at(k, f)

    def cels(s, h):
        import stage, robot
        from stage import spec, shake
        st = stage.Stage(fine=.75, density=1.0); st.obj("hat").visible_shadow = False; K = robot.KNEEL; st.pose(K); st.settle(20); st.camera(*s.cam); b = Perch(st, h, "c06", *s.cam)
        for f in range(-30, s.n):
            q = s.act(max(f, 0)); p = spec(K, lid_R=q["lid_R"], lid_L=q["lid_L"], brow=q["brow"], head=(2 + q["hx"], 0, -8 + q["hz"])); st.pose(p); st.step(1 / 24, wind(f / 24, 3.0, (.9, .4, 0)))
            if f >= 0 and f % 2 == 0: h.draw(st, "robot", f // 2, dict(s.sc, eyes=(q["eL"], q["eR"]), look=(q["lx"], q["ly"])), 0)
        st.solo(True)
        for f in range(0, s.n, 2):
            k = dict(yaw=snap([(0, 52), (20, 52), (84, 40)], f), head_yaw=snap([(0, 24), (20, 40), (56, 48), (64, 30), (66, 48), (100, 10), (102, -24)], f), head_tilt=snap([(0, -20), (18, 0), (20, 6), (84, -12), (88, -26), (100, 0)], f),
                     head_pitch=snap([(0, -12), (20, -20), (100, 0)], f), bob=snap([(0, 0), (18, -.03), (20, .02), (56, -.04), (60, 0)], f), tlift=snap([(0, 0), (58, 24), (62, 0), (104, 22), (108, 0)], f))
            b.draw(f // 2, SIT, scene=dict(s.sc, key=(1.08, 1.04, .95)), **k)                  # its back stays blue in the warm light

    def shoot(s, f):
        t = f / 24; i = f // 2; C, A = cel("c06", "robot", i); g = glow("c06", "robot", i); Cb, Ab = cel("c06", "bird", i, "auto")
        a = cv2.GaussianBlur(view(bg("bg10"), 1000, 420, 1.15), (0, 0), 7); a = over(a, C, A)
        q = cv2.resize(g, (W // 4, H // 4), interpolation=cv2.INTER_AREA); q = cv2.GaussianBlur(q, (0, 0), 7) * .55 + cv2.GaussianBlur(q, (0, 0), 26) * .75 + cv2.GaussianBlur(q, (0, 0), 70) * .55; a = screen(a, np.float32([.95, .56, .20]) * np.clip(cv2.resize(q, (W, H)), 0, 1)[..., None])
        a = over(a, Cb, Ab); bm = beams((2300, -500), 140, 26, 6 + t * .35, 5, reach=3300, soft=16); a = screen(a, np.float32([.60, .44, .22]) * bm[..., None] * .30)
        z = 1 + .04 * io(-10, 130, f); a = view(a, 960, 540 - 8 * (z - 1) / .04, z)
        return finish(a, f, .70, .30, con=1.03)
