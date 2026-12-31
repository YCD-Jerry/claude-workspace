"""Cuts 12-15: the ring of wind, the launch, the golden sky, the empty clearing."""
import numpy as np, math, cv2, json, os
import film, fx
from film import cut, cel, glow, bg
from comp import *
from cuts_a import Perch, aim_px, hermite, snap, io, poly, wind, finish, X, Y
from cuts_b import GOLD, LAMP, BLUE, after, on, pts_save, pts_load, firelight

SMOKE = [(1.0, .95, .83), (.95, .84, .73), (.80, .745, .72), (.655, .64, .685)]           # gold where the sun is, lavender where it is not
FLAME = ((1., .56, .20), (1., .82, .42), (1., .985, .90))
BS = 1.0824                                                                            # size of the thruster bells


def flypose(k=0.0):
    """leaning into the climb. k: 0 upright launch .. 1 full flight"""
    from acting import K6
    from stage import spec, lerp
    a = dict(pel=(0, -.9, 4.5), pel_r=(0, 0, 0), torso=(-3, 0, 0), neck=(-8, 0, 0), head=(-26, 0, 0), leg_L=((3, 4, 0), (4, 0, 0), (34, 0, 6)), leg_R=((-2, -4, 0), (9, 0, 0), (38, 0, -6)), arm_L=((10, -10, 0), (-14, 0, 0), (-6, 0, 0)), arm_R=((12, 10, 0), (-18, 0, 0), (-6, 0, 0)),
             curl_L=(16, 20, 16), curl_R=(18, 24, 18), bells=(20, 10), lid=.95, brow=6)
    b = dict(a, pel_r=(50, 0, 0), torso=(4, 0, 0), neck=(-14, 0, 0), head=(-34, 0, 0), leg_L=((6, 5, 0), (10, 0, 0), (40, 0, 6)), leg_R=((16, -5, 0), (22, 0, 0), (44, 0, -6)), arm_L=((26, -16, 0), (-10, 0, 0), (-4, 0, 0)), arm_R=((34, 14, 0), (-22, 0, 0), (-8, 0, 0)), bells=(17, 26))
    return {c: lerp(a[c], b[c], k) for c in a}


def jets(st, bl, legs=True, reach=6.0):
    """nozzles in frame pixels: [x, y, distance, end x, end y, radius px], far ones first"""
    o = []
    for n, z0, r in (("beL", -1.45 * BS, .70), ("beR", -1.45 * BS, .70)) + ((("ftL", -.80, .62), ("ftR", -.80, .62)) if legs else ()):
        w = st.W[n]; a = (w @ [0, 0, z0, 1])[:3]; d = w[:3, :3] @ np.array([0, 0, -1.0]) if n[0] == "b" else st.W["sn" + n[2]][:3, :3] @ np.array([0, 0, -1.0]); b = a + d * reach; q = bl.proj([a, b]); M_ = bl._S["cam"]; o.append([*q[0], *q[1], r * W * M_[1] / max(q[0, 2], .2), r * 1.5 * W * M_[1] / max(q[1, 2], .5), n])
    return sorted(o, key=lambda v: -v[2])


# the ring of wind ----------------------------------------------------------------------------
@cut("c12", 96)
class C12:
    TONE = [(1.0, .95, .84), (.90, .85, .81), (.71, .71, .78), (.52, .55, .67)]                         # sun from the upper right, forest shade below
    c, q, f0 = (984, 660), .50, 12                                                      # clearing in the painting (frame px), squash of the ground plane, blast

    def R(s, f): t = max(0.0, (f - s.f0) / 24); return 30 + 420 * (1 - math.exp(-3.0 * t)) + 330 * t + 62 * t * t      # sweeps out over the camera and off to the hills

    def __init__(s): s.fr = s.rk = None

    def burst(s, x, y, r):
        """the blast itself, two frames: a hard-edged star of light"""
        g = np.random.default_rng(5); n = 88; th = np.arange(n) * 2 * math.pi / n + g.normal(size=n) * .02; e = np.where(np.arange(n) % 2 == 0, g.uniform(.80, 1.55, n), g.uniform(.46, .64, n)); C, A = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)
        for k, c in ((1.0, (1.0, .82, .46)), (.70, (1.0, .97, .86))): m = poly([(x + math.cos(a) * r * k * v, y - 6 + math.sin(a) * r * k * v * .56) for a, v in zip(th, e)], 1.0); C = C * (1 - m[..., None]) + np.float32(c) * m[..., None]; A = A + (1 - A) * m
        return C, A

    def spray(s, d, zx, zy, z):
        """leaves torn off the crowns ride the front, lag behind it and drop"""
        g = np.random.default_rng(31); n = 900; T0, L, a, k, h, sz, w, ci = g.random(n) * 3.3, g.uniform(.45, 1.25, n), g.random(n) * 6.283, g.uniform(.45, 1.02, n), g.uniform(10, 46, n), g.uniform(1.5, 4.2, n), g.uniform(5, 16, n), g.integers(0, 3, n); t = (d - s.f0) / 24
        M = np.zeros((3, H * 2, W * 2), np.uint8)
        for i in np.flatnonzero((t >= T0) & (t < T0 + L)):
            u = (t - T0[i]) / L[i]; r0 = s.R(s.f0 + T0[i] * 24); r = (r0 + (s.R(d) - r0) * k[i]) * z; x, y = zx + math.cos(a[i]) * r, zy + math.sin(a[i]) * r * s.q - h[i] * z * 4 * u * (1 - u) * (.6 + r / 900); q = w[i] * t + i
            if -9 < x < W + 9 and -9 < y < H + 9: v = sz[i] * z * (.75 + r / 1400); cv2.ellipse(M[ci[i]], (int(x * 32), int(y * 32)), (int(v * 32), int(v * 32 * max(.18, abs(math.sin(q))) * .55)), math.degrees(q * .6), 0, 360, 255, -1, cv2.LINE_AA, 4)
        return [(cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, c) for m, c in zip(M, (np.float32([.16, .26, .17]), np.float32([.78, .80, .40]), np.float32([.88, .62, .27])))]

    def still(s):
        g = np.random.default_rng(4); T_ = fx.Plume(6); s.fr = []; cx, cy = s.c
        for f in range(s.n):
            t = f / 24
            if f >= s.f0 - 3:
                # a low heap that boils out of the clearing and spills between the trees
                b = max(f - s.f0, 0); n_ = 2 - f % 2; T_.emit(n_, cx, cy - 4, g.normal() * 60, -44 - 84 * g.random() * math.exp(-b / 80), (20, 40), (1.5, 2.9), 46, 9, 2.1, 1.0, 15, .10, t, .4)
                T_.emit(2, cx, cy + 18, (-1) ** f * g.uniform(20, 205), g.uniform(-16, 12), (17, 32), (1.5, 2.9), 52, 12, 2.1, 1.2, 5, .06, t, .35, flat=(.66, .92))
                for i, p in enumerate(T_.p[-n_ - 2:]):                             # no puff strays off alone, and the quick ones do not outlive the heap
                    up = i < n_; k = 78 if up else 112; p[0] = cx + float(np.clip(p[0] - cx, -k, k)); p[2] = float(np.clip(p[2], -k * .7, k * .7 if up else k * 1.5)) if up or p[2] > 0 else max(p[2], -150.0); p[5] *= min(1.0, 1.32 - abs(p[3]) / 190)
            T_.step(1 / 24, 28); s.fr.append(T_.draw(t))            # the breeze takes it to the right
        s.lv = fx.Leaves(46, 7, (0, 0, W, H), (3, 8), (-46, 10), (-60, 60), swirl=40); s.b = bg("bg12", 2208, 1242); l = s.b.mean(-1); s.lit = np.clip((l - cv2.GaussianBlur(l, (0, 0), 14)) * 3.2 + .42, 0, 1)
        # crowns that stand in front of the clearing hide the foot of the smoke (traced from the painting, x 2.2 from 640, 520)
        def tree(x, y0, y1, w, n=9):                                      # a spruce: boughs hang out and step back in
            u = np.linspace(0, 1, n); L = [(x - w * v * (1.0 if k else .55), y0 + (y1 - y0) * v + (5 if k else 0)) for v in u for k in (0, 1)]; return L[::-1] + [(2 * x - a, b) for a, b in L]
        P = [(-700, 420), (-300, 380), (40, 420), (48, 330), (82, 278), (132, 250), (205, 222), (240, 198), (262, 226), (285, 205), (300, 240), (330, 235), (350, 270), (385, 300), (366, 330), (392, 345), (360, 372), (352, 400), (322, 430), (350, 446), (392, 466), (438, 484), (456, 520), (482, 545), (500, 490), (515, 440), (533, 402), (552, 445), (566, 486), (578, 500), (592, 470),
             (606, 486), (640, 440), (690, 452), (742, 480), (800, 486), (840, 470), (862, 420), (890, 412), (918, 440), (955, 432), (968, 402), (1000, 385), (1050, 372), (1080, 384), (1110, 400), *tree(1137, 192, 430, 26), *tree(1172, 268, 440, 44), (1240, 440), *tree(1312, 96, 420, 66), (1400, 420), (1700, 400), (2400, 420), (2400, 1500), (-700, 1500)]
        m = np.zeros((1242, 2208), np.uint8); cv2.fillPoly(m, [np.array([((x / 2.2 + 784) * 16, (y / 2.2 + 601) * 16) for x, y in P], np.int32)], 255, cv2.LINE_AA, 4); q = field(9, 9, 0, 0, 0, 2, 5, 2208, 1242) - .5; yy, xx = np.mgrid[0:1242, 0:2208].astype(np.float32); s.front = cv2.remap(m.astype(np.float32) / 255, xx + q * 9, yy + q * 12, cv2.INTER_LINEAR)

    def shoot(s, f):
        from geo import fbm
        if s.fr is None: s.still()
        d = f - f % 2; t = (d - s.f0) / 24; cx, cy = s.c; ox, oy = (2208 - W) / 2, (1242 - H) / 2; a, fr = s.b, s.front; R_ = s.R(d); on = f >= s.f0
        z = 1.10 - .10 * io(0, 96, f); e = 0 if not on else 6 * math.exp(-(f - s.f0) / 9) + 4 * math.exp(-((f - 40) / 4.5) ** 2); sh = np.random.default_rng(d).normal(size=2) * e; zx, zy = (cx - 960) * z + 960 - sh[0], (cy - 540) * z + 540 - sh[1] - 30 * (z - 1) * z
        if on:
            yy, xx = np.mgrid[0:1242, 0:2208].astype(np.float32); dx, dy = xx - ox - cx, (yy - oy - cy) / s.q; r = np.hypot(dx, dy) + 1e-3; p = (np.abs(dx) ** 2.4 + np.abs(dy) ** 2.4) ** (1 / 2.4) - R_; w = 40 + R_ * .10; fade = math.exp(-t * .30)
            G = np.stack([(dx / r * 3.4).ravel(), (dy / r * 3.4).ravel(), (p / (90 + R_ * .22) + t * 1.2).ravel()], 1).astype(np.float64); n1 = fbm(G, 1.0, 3, 4).reshape(r.shape).astype(np.float32) - .5; n2 = field(22, 15, 0, 0, d * 1.9, 2, 9, 2208, 1242) - .5
            # the crowns bow outward under the front, spring back, and shiver after it has gone by
            wave = np.where(p > 0, np.exp(-(p / (w * .8)) ** 2), np.exp(p / (w * 2.6)) * np.cos(p / (w * .72))); shiver = np.exp(-np.clip(-p, 0, None) / (180 + R_ * .5)) * (p < 0)
            D = (wave * (12 + 17 * fade) * (1 + .7 * n1) + shiver * (n1 * 12 + n2 * 3) * fade); a = cv2.remap(a, xx - D * dx / r, yy - D * dy / r * s.q, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); lit, fr = (cv2.remap(v, xx - D * dx / r, yy - D * dy / r * s.q, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for v in (s.lit, s.front))
            # leaves turned over show pale undersides on the lit crowns; the hollow of the wave lies in shade
            pale = np.clip((np.exp(-((p + w * .30) / (w * .70)) ** 2) * 1.1 + shiver * np.clip(n2 * 2.4 + n1 * 1.6, 0, 1)) * np.clip((lit - .40) * 2.4, 0, 1), 0, 1); pale = np.where(pale > .62, 1, np.where(pale > .34, .55, 0)).astype(np.float32); pale = cv2.GaussianBlur(pale, (0, 0), 1.1) * fade
            low = np.exp(-((p + w * 2.2) / (w * 1.0)) ** 2) * .30 * fade; a = a * (1 - low[..., None] * np.float32([1, .82, .62])); a = a * (1 - pale[..., None] * .58) + np.float32([.93, .97, .74]) * (pale[..., None] * .58)
        a, fr = (view(v, 1104 + sh[0] / z, 621 + sh[1] / z + 30 * (z - 1), z) for v in (a, fr))
        if on:
            k = math.exp(-t * .34); th = float(sm(38, 60, d)); o = .97 * (1 - .82 * th) * (1 - float(sm(58, 66, d)))      # air again: it thins into mist as it spreads
            if s.rk != d: s.rg = fx.ring((cx - 960) * z + 960, (cy - 540) * z + 540, s.q, R_ * z, (26 + R_ * .040) * k * z, (16 + R_ * .038) * z, (70 + R_ * .24) * z, t, min(1.6, t * .62), seed=5) if R_ < 2300 else (np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)); s.rk = d
            C, A = (cv2.warpAffine(v, np.float32([[1, 0, zx - (cx - 960) * z - 960], [0, 1, zy - (cy - 540) * z - 540]]), (W, H), borderMode=cv2.BORDER_REPLICATE) for v in s.rg)
            if th > .05: C, A = (cv2.GaussianBlur(v, (0, 0), 6 * th) for v in (C, A))
            if d == s.f0: C, A = s.burst(zx, zy, 120)
            Sh = cv2.GaussianBlur(cv2.warpAffine(A, np.float32([[1, 0, -26 * k - 6], [0, 1, 12 * k + 4]]), (W, H)), (0, 0), 3) * (1 - A); a = a * (1 - Sh[..., None] * np.float32([.42, .34, .24]) * o); a = a * (1 - A[..., None] * o) + C * o
            for m, c in s.spray(d, zx, zy, z): a = a * (1 - m[..., None]) + c * m[..., None]
        g_ = 1 + 1.0 * (1 - float(sm(14, 30, d))); T_ = [((x - cx) * z + zx, (y - cy) * z + zy, r_ * z * g_, *k_) for x, y, r_, *k_ in s.fr[d]] if d > s.f0 else []          # born as one mass, not as single balls
        gl = np.exp(-(((X - zx) ** 2 + ((Y - zy + 6) / .75) ** 2) ** .5) / (30 + 44 * float(on))) * (.35 + .65 * float(sm(s.f0 - 8, s.f0 + 1, f)) - .52 * float(sm(s.f0 + 6, s.f0 + 26, f))) * (1 + .1 * math.sin(d * 2.1))
        if on:                                                          # dust creeps out between the trunks and hangs there; it seats the heap in the forest
            b = f - s.f0; u = ((X - zx) / (150 + 3.6 * b)) ** 2 + ((Y - zy - 14) / (46 + .95 * b)) ** 2; n = field(300, 74, -d * 2.4, 0, d * .012, 4, 12)
            h_ = np.exp(-u) * np.clip((n - .30) * 2.6, 0, 1) * min(1.0, b / 14) * (1 - .55 * fr); a = a * (1 - h_[..., None] * .62) + np.float32([.80, .79, .74]) * (h_[..., None] * .62)
        if T_: C, A = fx.smoke(T_, s.TONE, soft=1.6, calm=.7); k = (.96 * (1 - fr))[..., None]; a = a * (1 - A[..., None] * k) + C * k
        a = screen(a, np.float32([1.0, .80, .46]) * np.clip(gl * 1.15, 0, 1)[..., None])
        if f >= s.f0 + 6: C, A = s.lv.draw(d / 24, 1.0, (1.1, 1.05, .9), wrap=True); q = float(sm(18, 34, f)); a = a * (1 - A[..., None] * q) + C * A[..., None] * q
        if f in (s.f0, s.f0 + 1): a = screen(a, np.float32([1, .92, .72]) * (.42 if f == s.f0 else .18))
        return finish(a, f, .74, .32, con=1.02)


# from the ground ------------------------------------------------------------------------------
@cut("c13", 100)
class C13:
    """it gathers itself between the great trunks and goes"""
    cam, jump = ((-4.4, 17.6, 1.0), (.30, -1.2, 6.05), 28), 42
    sc = dict(GOLD, sun=(.34, .78, -.40), key=(1.20, 1.04, .76), sky=(.66, .72, .82), skydir=(0, -.2, -1), amb=(.50, .55, .66), dark=(.34, .39, .50), rim=(255, 232, 172), rimdir=(.55, -.85, 3.6), moss=.16, eyes=1.0, weight=.95)

    def lift(s, f): t = max(0.0, (f - s.jump) / 24); return .55 * t + 1.1 * (math.exp(7.2 * t) - 1) - 1.1 * 7.2 * t * .55

    def key(s):
        from acting import K6
        from stage import spec
        a = spec(K6, head=(-14, 0, -2), neck=(-5, 0, 0), torso=(3, 0, 0), bells=(27, 18), lid=.95, hand_R=(-3.75, -1.0, 2.75), hand_L=(3.75, -1.0, 2.75), hand_Rr=(-4, 0, 16), hand_Lr=(-4, 0, -16)); a2 = spec(a, pel=(0, -1.0, 4.36))
        b = spec(a, pel=(0, -.62, 3.20), pel_r=(10, 0, 0), torso=(4, 0, 0), neck=(-8, 0, 0), head=(-18, 0, -2), hand_R=(-3.95, .75, 2.55), hand_L=(3.95, .75, 2.55), hand_Rr=(26, 0, 14), hand_Lr=(26, 0, -14), curl_R=(30, 34, 28), curl_L=(30, 34, 28), bells=(25, 14)); c = spec(b, pel=(0, -.60, 3.06), torso=(6, 0, 0))
        d = spec(b, pel=(0, -1.0, 4.95), pel_r=(0, 0, 0), torso=(-5, 0, 0), neck=(-12, 0, 0), head=(-30, 0, -2), hand_R=(-3.5, -.2, 3.0), hand_L=(3.5, -.2, 3.0), bells=(18, 10), curl_R=(14, 18, 14), curl_L=(14, 18, 14))
        return [(f / 24, k, e) for f, k, e in ((0, a, "io"), (10, a2, "io"), (33, b, "io"), (41, c, "io"), (46, d, "out"), (100, d, "io"))]

    def cels(s, h):
        import stage, bl
        st = after(fine=.9); K = s.key(); st.pose(stage.at(K, 0)); st.settle(24); st.camera(*s.cam); J = {}; rg = np.random.default_rng(3); ids = [st.obj("beL").pass_index, st.obj("beR").pass_index]; F = flypose(0)
        for f in range(62):
            t = f / 24; z = s.lift(f); q = stage.at(K, t, dict(head=.06, hand_L=.05, hand_R=.03))
            if f > s.jump + 4: u = min(1.0, (f - s.jump - 4) / 6); G_ = dict(F, pel=(0, -1.0, 4.95), pel_r=(6, 0, 0)); q = {k: (stage.lerp(q[k], v, u) if k in q else v) for k, v in G_.items()}
            q = dict(q, pel=(q["pel"][0], q["pel"][1] - .22 * z, q["pel"][2] + z)); q = stage.shake(q, (f - f % 2) / 24, .30 + .9 * on(f, 30, 44, 8, 8), 0, ("torso", "head")); st.pose(q); v = (s.lift(f + 1) - z) * 24
            st.step(1 / 24, wind(t, 3.0, (.8, .3, 0)) + np.array([1.5 * math.sin(f * 1.7), 5.5, 2.5 - min(v * 2.4, 70)]))
            if 12 <= f < 60 and rg.random() < .5: st.crumble(1, (st.W[rg.choice(["torso", "ftL", "ftR", "faL", "faR"])] @ [rg.uniform(-.9, .9), rg.uniform(-.6, .9), .1, 1])[:3], (.05, .16), (0, 0, -.4), .5, .3)
            J[f] = dict(jets=jets(st, bl, f >= s.jump, 6.0), d=float(bl.proj([(0, -1 - .22 * z, 6 + z)])[0, 2]), mouth=[(st.W[k] @ [0, 0, -1.7, 1])[:3].tolist() for k in ("beL", "beR", "ftL", "ftR")], y=float(bl.proj([(0, -1 - .22 * z, 5 + z)])[0, 1]))
            if f % 2 == 0 or f > 44: h.draw(st, "robot", f, dict(s.sc, engine=(1.1, ids)))
        pts_save(h, "pts", J)

    def __init__(s): s.J = None

    def still(s):
        import bl
        s.J = pts_load("c13", "pts"); bl.camera(*s.cam); s.fpx = W * s.cam[2] / 36; T_ = fx.Cloud3(3); g = np.random.default_rng(5); s.fr = []
        for f in range(-30, s.n):
            t = f / 24; q = s.J[str(min(max(f, 0), 61))]; b = f - s.jump
            # jets hit the ground and the dust rolls out low, curling up here and there; at lift-off the whole floor bursts outward
            if b < 0:
                for _ in range(9):
                    # it also comes right under the camera, so the bank has no lower edge
                    a = g.uniform(0, 6.283); u = max(0, math.sin(a)); v = 10.5 * (1 + .25 * u) * g.uniform(.40, 1.1); T_.emit(1, (math.cos(a) * 1.7, .4 + math.sin(a) * 1.3, .10 - .55 * u * g.random()), (math.cos(a) * v, math.sin(a) * v, (g.uniform(0, .5) + 1.5 * (g.random() < .18)) * (1 - .6 * u)), (.15, .50), (.9, 1.9), (.5, .5, .05), (.12, .12, .05), 2.3, 1.7, .14, .05, t, flat=(.60, .92))
            else:
                for _ in range(26 if b < 5 else (9 if b < 16 else (3 if b < 30 else 0))): a = g.uniform(0, 6.283); v = 27 * g.uniform(.25, 1.2) * math.exp(-max(b - 4, 0) / 12) * (1 - .45 * max(0, math.sin(a))); T_.emit(1, (math.cos(a) * 1.8, .4 + math.sin(a) * 1.4, .10), (math.cos(a) * v, math.sin(a) * v, g.uniform(.3, 2.2)), (.55, 1.35), (2.7, 4.2), (.5, .5, .10), (.14, .14, .05), 2.1, 1.7, .26, .06, t, whole=.99)
            # the column it climbs on: one thick plume along its axis, formed past the tips of the flames, so never in front of the body
            if 0 <= b < 19:
                (M0, l0), (M1, l1) = ((np.mean(p, 0), min(v[2] for v in p)) for p in (s.J[str(min(max(k, 0), 61))]["mouth"] for k in (f - 1, f))); n = int(np.clip((l1 - l0) / .17, 3, 70))
                for i in range(n):
                    u = (i + g.random()) / n; a, r = g.uniform(0, 6.283), 1.9 * g.random() ** .5; P = M0 + (M1 - M0) * u + [math.cos(a) * r, math.sin(a) * r, 0]; P[2] = l0 + (l1 - l0) * u - 2.7 - 1.0 * g.random()
                    if P[2] < 30: h_ = max(P[2], 0); T_.emit(1, P, (g.normal() * 1.3 - .13 * h_, g.normal() * 1.1, -4), (.7, 1.7), (2.4, 4.6), (.2, .2, .2), .35, 2.1, 1.5, .3, .0, t)      # it leans off with the morning air
            T_.step(1 / 24, (.25, .1, .10))
            if f >= 0: d = q["d"] if f < 62 else 60.; s.fr.append((T_.draw(t, bl.proj, s.fpx, near=d + .5, dis=.5), T_.draw(t, bl.proj, s.fpx, near=8.5, far=d + .5, dis=.5), T_.draw(t, bl.proj, s.fpx, near=1.5, far=8.5, dis=.5, press=4.6)))
        s.b = bg("bg13", 2208, 1242); s.m = s.front(s.b); s.lv = fx.Leaves(90, 31, (0, -200, W, H), (10, 28), (60, 190), (-60, 60), swirl=100); s.lu = fx.Leaves(120, 33, (300, 500, 1600, 1100), (8, 26), (-1500, -300), (-1100, 1100), swirl=80)

    def front(s, b):
        """the great trunks on both sides and the plants at their feet, cut out of the painting: the dust passes behind them"""
        m = np.zeros(b.shape[:2], np.uint8); k = lambda n: np.ones((n, n), np.uint8); y0 = 560; img = (b[y0:, :, ::-1] * 255).clip(0, 255).astype(np.uint8)
        for p in ([(-144, 440), (470, 440), (440, 560), (408, 660), (385, 800), (352, 930), (330, 1180), (-144, 1180)], [(296, 905), (360, 888), (414, 945), (405, 964), (330, 960)], [(1372, 825), (1440, 785), (1500, 770), (1520, 850), (1500, 850), (1450, 800), (1385, 822)],
                  [(1440, 440), (1462, 660), (1505, 760), (1552, 860), (1560, 930), (1502, 985), (1530, 1010), (1470, 1050), (1460, 1180), (2070, 1180), (2070, 440)]): cv2.fillPoly(m, [np.int32(p) + np.int32([144, 101])], 1)
        g = np.where(m > 0, 3, 2).astype(np.uint8); g[cv2.erode(m, k(61)) > 0] = 1; g[cv2.dilate(m, k(45)) == 0] = 0; g = g[y0:]; cv2.setRNGSeed(1); cv2.grabCut(img, g, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK)
        m[y0:] = np.isin(g, (1, 3)); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, k(5)), cv2.MORPH_CLOSE, k(9)); return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.4)

    def pan(s, f): return 150 * float(sm(s.jump + 5, s.jump + 24, f)) - 60 * float(sm(s.jump + 30, 100, f))

    def shoot(s, f):
        if s.J is None: s.still()
        d = f - f % 2; t = d / 24; i = min(f if f > 44 else d, 61); q = s.J[str(i)]; b_ = f - s.jump; bw = .22 + (0 if b_ < 0 else .9 * math.exp(-b_ / 26)); py = s.pan(f)
        n1 = field(60, 60, 0, 0, d * .8, 2, 5, 2208, 1242, 2) - .5; yy, xx = np.mgrid[0:1242, 0:2208].astype(np.float32); dx, dy = xx - 1073, yy - 440; r = np.hypot(dx, dy) + 1; k = n1 * 22 * bw * sm(120, 420, r) + (14 * bw * np.exp(-((r - 560) / 420) ** 2) if b_ > 0 else 0)
        a = cv2.remap(s.b, xx - k * dx / r, yy - k * dy / r, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); m = view(cv2.remap(s.m, xx - k * dx / r, yy - k * dy / r, cv2.INTER_LINEAR), 1104, 621 + 20 - py * .54, 1.0)[..., None].clip(0, 1); a = view(a, 1104, 621 + 20 - py * .54, 1.0); ox, oy = 933 * 1.0, 372 + py * .54
        gl = np.exp(-(((X - ox) / 1.0) ** 2 + ((Y - oy) / 1.25) ** 2) ** .5 / 330); a = screen(a, np.float32([.86, .66, .34]) * (gl * (.42 + .30 * float(sm(s.jump, s.jump + 20, f))))[..., None])
        near = a; Fa, Ne, Fr = s.fr[d]; mv = lambda L: [(x, y + py, *k_) for x, y, *k_ in L]; C, A = fx.smoke(mv(Fa), SMOKE, light=(.35, -.75, .15), soft=2.2, calm=.6); a = a * (1 - A[..., None]) + C
        seed = dict(beL=1, beR=5, ftL=9, ftR=13); J = [[j[0], j[1] + py, j[2], j[3], j[4] + py, *j[5:]] for j in q["jets"]]; pw = 1.0 + .35 * float(b_ > -2) - .25 * on(f, 34, 40, 4, 2)
        if f < 62:
            C, A = cel("c13", "robot", i); A = A if not py else cv2.warpAffine(A, np.float32([[1, 0, 0], [0, 1, py]]), (W, H)); C = C if not py else cv2.warpAffine(C, np.float32([[1, 0, 0], [0, 1, py]]), (W, H)); hz = (.10 + .10 * float(sm(6, 30, s.lift(f)))) * np.clip(1.4 - Y / 900, .3, 1)[..., None]; a = over(a, C * (1 - hz) + np.float32([1.0, .84, .56]) * hz, A)
            a = firelight(a, C @ np.float32([.3, .6, .1]), A, [(j[0], j[1], j[6]) for j in J], min(pw, 1.2))
            for j in J:
                L = max(math.hypot(j[3] - j[0], j[4] - j[1]), j[6] * 2.6) * pw; C2, A2 = fx.jet(j[0], j[1], j[3] - j[0], j[4] - j[1] + 1e-3, L, j[6] * .80, j[6] * 1.0, t, seed[j[8]], FLAME); a = a * (1 - A2[..., None]) + C2
            l = sum(np.exp(-(((X - j[0]) ** 2 + (Y - j[1] - j[6]) ** 2) ** .5) / (j[6] * 2.4 + 10)) for j in J); a = screen(a, np.float32([1.0, .62, .26]) * np.clip(l * .46, 0, 1)[..., None])
        C, A = fx.smoke(mv(Ne), SMOKE, light=(.35, -.80, .05), soft=2.0, calm=.6); a = a * (1 - A[..., None]) + C; a = a * (1 - m) + near * m
        C, A = fx.smoke(mv(Fr), SMOKE, light=(.35, -.80, .05), soft=2.6, calm=.6); a = a * (1 - A[..., None]) + C
        # light pours through the hole it leaves behind
        bm = beams((ox + 60, oy - 420), 96, 46, 2 + t * .4, 9, reach=2100, soft=16); a = screen(a, np.float32([.86, .66, .34]) * bm[..., None] * (.22 + .50 * float(sm(s.jump + 8, s.jump + 34, f))))
        for L, o, u in ((s.lv, float(sm(s.jump + 12, s.jump + 30, f)), t), (s.lu, float(b_ >= 1) * (1 - float(sm(20, 34, b_))), max(d - s.jump, 0) / 24)):
            if o > 0: C, A = L.draw(u, 1.0, (1.05, .98, .74), wrap=L is s.lv); a = a * (1 - A[..., None] * o) + C * A[..., None] * o
        if b_ in (0, 1): a = screen(a, np.float32([1.0, .90, .66]) * (.5 if b_ == 0 else .22))
        e = 1.1 + .9 * on(f, 28, 42, 8, 2) + (8.0 * math.exp(-b_ / 11) if b_ >= 0 else 0); sh = np.random.default_rng(f if b_ >= 0 and b_ < 18 else d).normal(size=2) * e * np.array([1.2, 1.8]); a = view(a, 960 + sh[0], 540 + sh[1], 1.024 + .012 * (b_ >= 0)); return finish(a, f, .78, .36, con=1.03)


def burnt(a, x, y, reach=520):
    """a drawing for one flash: too much light for the film, only the darkest shapes still hold colour"""
    q = cv2.GaussianBlur(a, (0, 0), 1.3) @ np.float32([.3, .59, .11]); lit = np.exp(-np.hypot(X - x, Y - y) / reach); o = np.ones_like(a) * np.float32([1.0, .985, .90])
    for k, c in ((.46, (1.0, .925, .66)), (.27, (1.0, .79, .43)), (.15, (.90, .56, .29))): m = sm(k * (1 - lit) + .02, k * (1 - lit) - .02, q)[..., None]; o = o * (1 - m) + np.float32(c) * m
    return o


@cut("c13b", 48)
class C13b:
    """straight up: a star leaving through the leaves"""
    lens = 22
    def cam(s):
        d = np.array([.293, .956]); o = np.array([0, -.9]) - 7.2 * d; a = math.radians(7); o = np.array([*o, .30]); return o, o + 10 * np.array([d[0] * math.sin(a), d[1] * math.sin(a), math.cos(a)]), s.lens

    def lift(s, f): t = f / 24; return 5.5 + 26 * t + 34 * t * t

    def cels(s, h):
        import stage, bl
        st = after(fine=1.6, floor=-3); p = flypose(0); st.pose(p); st.settle(12); st.camera(*s.cam()); J = {}
        for f in range(s.n):
            z = s.lift(f); q = dict(p, pel=(0, -.9, 4.5 + z), pel_r=(6, 5 * math.sin(f / 9), 1.1 * f - 14)); st.pose(q); st.step(1 / 24, np.array([0, 0, -40.0])); d = float(bl.proj([(0, -.9, 6 + z)])[0, 2]); J[f] = dict(jets=jets(st, bl, True, 7.0), d=d, mouth=[(st.W[k] @ [0, 0, -1.7, 1])[:3].tolist() for k in ("beL", "beR", "ftL", "ftR")])
            if f % 2 == 0: h.draw(st, "robot", f // 2, dict(GOLD, sun=(-.45, .30, -.84), sky=(.80, .66, .56), skydir=(0, 0, 1), moss=.1, eyes=1.0, engine=(1.0, [st.obj("beL").pass_index, st.obj("beR").pass_index]), weight=max(.34, min(1.0, 13 / d)), rimdir=(.6, -.7, 2.2)))
        pts_save(h, "pts", J)

    def __init__(s): s.J = None

    def still(s):
        import bl
        s.J = pts_load("c13b", "pts"); bl.camera(*s.cam()); s.fpx = W * s.lens / 36; T_ = fx.Cloud3(3); g = np.random.default_rng(5); s.fr = []
        for f in range(s.n):
            # the rope of smoke it pulls up behind it, laid down along the way
            t = f / 24; z, y = s.lift(f), s.lift(f - 1) if f else 1.0
            for q in np.arange(y, z, .34 + z / 130): k = 1 + q / 60; T_.emit(1, (g.normal() * .55 + .5 * math.sin(q / 9), -.9 + g.normal() * .55, 4.5 + q - 4.6), (g.normal() * .7, g.normal() * .7, -3), (.50 * k, .95 * k), (1.7, 3.2), .1, .2, 2.0, 1.4, .1, .06, t)
            T_.step(1 / 24, (.7, .3, .1)); s.fr.append(T_.draw(t, bl.proj, s.fpx, near=3.5, light=(.45, -.45)))
        s.b = bg("bg13b", 2208, 1242)

    def shoot(s, f):
        if s.J is None: s.still()
        d = max(f - f % 2, 2); t = d / 24; q = s.J[str(d)]; J = q["jets"]; vx, vy = 960, 540 - s.fpx * math.tan(math.radians(7)); n1 = field(46, 46, 0, 0, d * .8, 2, 5, 2208, 1242, 2) - .5; yy, xx = np.mgrid[0:1242, 0:2208].astype(np.float32); dx, dy = xx - 1035, yy - 456; r = np.hypot(dx, dy) + 1; k = n1 * 22 * math.exp(-f / 40) * sm(150, 420, r)
        a = view(cv2.remap(s.b, xx - k * dx / r, yy - k * dy / r, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 1035, 600, 1.0); a = screen(a, np.float32([.86, .66, .34]) * (np.exp(-(((X - vx) ** 2 + (Y - vy) ** 2) ** .5) / 260) * .55)[..., None])
        C, A = fx.smoke(s.fr[d], SMOKE, light=(.45, -.45, .45), soft=1.8, calm=.6); a = a * (1 - A[..., None] * .95) + C * .95; C, A = cel("c13b", "robot", d // 2); a = over(a, C, A); seed = dict(beL=1, beR=5, ftL=9, ftR=13)
        for j in J: C2, A2 = fx.jet(j[0], j[1], j[3] - j[0], j[4] - j[1] + 1e-3, max(math.hypot(j[3] - j[0], j[4] - j[1]), j[6] * 2.4) * 1.1, j[6] * .8, max(j[7], j[6]) * .9, t, seed[j[8]], FLAME); a = a * (1 - A2[..., None]) + C2
        l = sum(np.exp(-(((X - j[0]) ** 2 + (Y - j[1]) ** 2) ** .5) / (j[6] * 2.4 + 12)) for j in J); a = screen(a, np.float32([1.0, .68, .32]) * np.clip(l * .50, 0, 1)[..., None])
        # leaves come spiralling down out of the light
        g = np.random.default_rng(8); n = 70; u = ((t * g.uniform(.16, .40, n) + g.random(n)) % 1.0); an = g.uniform(0, 6.283, n) + u * 2.2 + t * .5; rr = 70 + 1250 * u ** 2.0; L = fx.Leaves(n, 31, (0, 0, W, H), (3, 5), (0, 1), (0, 1)); L.x[:], L.y[:], L.z[:] = vx + np.cos(an) * rr, vy + np.sin(an) * rr * .8, 3 + 38 * u ** 2; L.vx[:] = 0; L.vy[:] = 0; L.sw[:] = 0
        C, A = L.draw(t, 1.0, (1.0, .95, .70)); a = a * (1 - A[..., None]) + C * A[..., None]; bm = beams((vx, vy), 90, 400, 3 + t * .3, 12, reach=1500, soft=14); a = screen(a, np.float32([.80, .60, .30]) * bm[..., None] * .35)
        if f < 2: a = burnt(a, 960, 1000)
        e = 2.2 * math.exp(-f / 16); sh = np.random.default_rng(d).normal(size=2) * e; a = view(a, 960 + sh[0], 540 + sh[1], 1.01 + .02 * f / s.n); return finish(a, f, .78, .36, con=1.03)


# in the sky ---------------------------------------------------------------------------------------
@cut("c14a", 108)
class C14a:
    cam = ((-9.0, -14.0, 2.0), (.62, -2.05, 6.0), 31)
    sc = dict(GOLD, **LAMP, sun=(-.62, .50, -.60), key=(1.14, 1.02, .80), sky=(.80, .76, .80), skydir=(-.3, .2, -1), amb=(.60, .60, .74), dark=(.42, .43, .58), rim=(255, 240, 196), rimdir=(.75, -.65, 3.4), moss=.14, weight=.85, leafrnd=.45)

    def off(s, f):
        """where it hangs in the frame: surges in, settles, pulls away"""
        k = [(0, (-7.6, 5.6, -6.2)), (9, (-2.3, 1.7, -1.9)), (20, (.12, -.1, .12)), (40, (0, .05, -.16)), (62, (-.12, .1, .08)), (84, (.05, 0, -.05)), (94, (.7, -.6, .7)), (108, (7.4, -5.6, 7.0))]; return hermite([(a, b) for a, b in k], f)

    def key(s):
        from stage import spec
        p = flypose(1.0); a = spec(p, pel=(0, 0, 4.6), lx=.12, ly=.22, head=(-36, 0, 4), hr=0.); b = spec(a, head=(-30, 0, -16), lx=-.26, ly=.0, lid=.80, brow=9); c = spec(a, head=(-44, 0, 6), lid=1.0, lx=.10, ly=.24, brow=5, arm_R=((44, 10, 0), (-10, 0, 0), (-6, 0, 0)), leg_R=((22, -4, 0), (10, 0, 0), (46, 0, -6)))
        return [(x / 24, k, e) for x, k, e in ((0, spec(a, torso=(-4, 0, 0), arm_R=((18, 16, 0), (-26, 0, 0), (-8, 0, 0))), "io"), (24, a, "io"), (38, a, "io"), (50, b, "io"), (76, b, "io"), (90, c, "io"), (108, c, "io"))]

    def cels(s, h):
        import stage, bl
        st = after(fine=.9, floor=-99); K = s.key(); p = stage.at(K, 0); st.pose(p); st.camera(*s.cam); J = {}
        for f in range(-40, s.n):
            t = f / 24; q = stage.at(K, max(t, 0), dict(leg_R=.10, leg_L=.14, arm_L=.10)); o = s.off(max(f, 0)); q = dict(q, pel=tuple(np.array(q["pel"]) + o)); q = stage.shake(q, max(f - f % 2, 0) / 24, .10, 0, ("torso",)); st.pose(q)
            st.step(1 / 24, np.array([2, 30, -13]) + np.array([9 * math.sin(f * .9), 5 * math.sin(f * 1.3), 9 * math.sin(f * 1.1 + 1)]))
            if f < 0: continue
            J[f] = dict(jets=jets(st, bl, True, 5.2), mouth=[(st.W[k] @ [0, 0, -1.7, 1])[:3].tolist() for k in ("beL", "beR", "ftL", "ftR")])
            if f % 2 == 0: h.draw(st, "robot", f // 2, dict(s.sc, look=(q["lx"], q["ly"]), engine=(1.0, [st.obj("beL").pass_index, st.obj("beR").pass_index])))
        pts_save(h, "pts", J); b = Perch(st, h, "c14a", *s.cam, size=.52); st.solo(True)
        from bird import BEAT
        for f in range(26, 100):
            P, Q = s.bird(f), s.bird(f + 2); d = Q - P + np.array([0, -.10, .02]); beat = BEAT[f % 4]
            if f % 24 in (16, 17, 18, 19): beat = (0, 1)
            b.draw(f, P, yaw=58, pitch=2, roll=-16, scene=dict(s.sc, key=BLUE), flap=beat[0], fold=beat[1], tuck=1, spread=.35, head_yaw=snap([(0, 0), (48, 12), (58, -16), (66, 14), (82, 0)], f))

    def bird(s, f): c = s.cam; return hermite([(26, aim_px(c, -70, 640, 12.0)), (38, aim_px(c, 400, 330, 12.2)), (50, aim_px(c, 640, 205, 12.6)), (64, aim_px(c, 610, 172, 12.6)), (78, aim_px(c, 690, 190, 12.6)), (90, aim_px(c, 1120, 60, 13.0)), (100, aim_px(c, 1560, -100, 13.6))], f)

    def __init__(s): s.J = None

    def still(s):
        import bl
        s.J = pts_load("c14a", "pts"); bl.camera(*s.cam); s.fpx = W * s.cam[2] / 36; T_ = fx.Cloud3(3); s.fr = []; w = np.array([-2.0, 34, -24.0]); g0 = np.random.default_rng(1)
        for f in range(s.n):
            t = f / 24
            for m in s.J[str(f)]["mouth"]:
                for k in range(5): T_.emit(1, np.array(m) + w * (.10 + .042 * (k + g0.random()) / 5), w * .80, (.42, .78), (.7, 1.5), .16, .04, 2.7, .35, 0, .08, t)
            T_.step(1 / 24, w); s.fr.append(T_.draw(t, bl.proj, s.fpx, near=2.0))
        s.b = bg("bg14", 2500, 1389); s.fa = 1 - .62 * np.exp(-((X - 1040) / 330) ** 2 - ((Y - 260) / 210) ** 2)               # thinner over the face

    def shoot(s, f):
        if s.J is None: s.still()
        d = f - f % 2; t = d / 24; J = s.J[str(d)]["jets"]; a = view(s.b, 1130 + 150 * f / s.n, 800 - 150 * f / s.n, 1.0)
        # near cloud banks slide off faster than the far sky
        for sx, sy, vx, vy, o, sd in ((900, 300, 240, -90, .34, 3), (520, 170, 620, -240, .24, 9)): m = np.clip(field(sx, sy, 500 + f / 24 * vx, 400 + f / 24 * vy, t * .1, seed=sd) * 2.1 - .95, 0, 1); a = over(a, np.float32([1.0, .93, .82]), m * o)
        C, A = fx.smoke(s.fr[d], SMOKE, soft=2.2, calm=.6); a = a * (1 - A[..., None] * .92) + C * .92
        seed = dict(beL=1, beR=5, ftL=9, ftR=13); fl = lambda j: fx.jet(j[0], j[1], j[3] - j[0], j[4] - j[1], math.hypot(j[3] - j[0], j[4] - j[1]) * 1.15, j[6] * .84, j[6] * .95, t, seed[j[8]], FLAME)
        for j in J: C, A = fl(j); a = a * (1 - A[..., None]) + C
        C, A = cel("c14a", "robot", d // 2); a = over(a, C, A); a = firelight(a, C @ np.float32([.3, .6, .1]), A, [(j[0], j[1], j[6]) for j in J], .55, 3.0)
        l = sum(np.exp(-(((X - j[0]) ** 2 + (Y - j[1]) ** 2) ** .5) / (j[6] * 1.9)) for j in J); a = screen(a, np.float32([1.0, .62, .26]) * np.clip(l * .42, 0, 1)[..., None])
        g = cv2.resize(glow("c14a", "robot", d // 2), (W // 4, H // 4), interpolation=cv2.INTER_AREA); g = cv2.GaussianBlur(g, (0, 0), 5) * .4 + cv2.GaussianBlur(g, (0, 0), 20) * .5; a = screen(a, np.float32([.95, .56, .20]) * np.clip(cv2.resize(g, (W, H)), 0, 1)[..., None])
        if 26 <= f < 100: C, A = cel("c14a", "bird", f, "auto"); a = over(a, C, A)
        # torn cloud whips past the lens
        for v, su, sv, th, o, sd in ((2300, 1500, 210, .600, .62, 5), (3300, 2300, 330, .628, .74, 11)):
            m, lo = streaks(157, v, su, sv, t, th, 26, sd, 3100 * sd); a = over(a, np.float32([1.0, .955, .86]) * (1 - lo[..., None]) + np.float32([.93, .87, .84]) * lo[..., None], m * o * s.fa)
        a = screen(a, np.float32([.60, .44, .22]) * beams((2250, -300), 146, 30, 2 + t * .3, 9, reach=3000, soft=20)[..., None] * .38)
        sh = np.random.default_rng(d).normal(size=2) * 1.3; a = view(a, 960 + sh[0], 540 + sh[1], 1.012); return finish(a, f, .80, .34, con=1.03)


@cut("c14b", 192)
class C14b:
    cam = ((0, 0, 0), (0, 10, 0), 35)
    PATH = [(-10, (230, 1160, 62)), (6, (330, 960, 72)), (22, (520, 760, 92)), (42, (900, 610, 132)), (62, (1270, 560, 195)), (80, (1420, 420, 285)), (96, (1270, 285, 380)), (112, (1040, 262, 470)), (132, (1090, 170, 600)), (156, (1360, 88, 860)), (192, (1640, 30, 1500))]

    BANK = [(0, 20), (24, 8), (48, 16), (66, 50), (90, 100), (108, 140), (124, 196), (150, 180)]                  # chest to the lens at first, then it rolls away through the turns

    def P(s, f): return hermite([(k, aim_px(s.cam, *v)) for k, v in s.PATH], f)

    def frame(s, f):
        """orientation: it leans along its path"""
        f = max(f, -8.4); d = s.P(f + 1.5) - s.P(f - 1.5); return d / np.linalg.norm(d)

    def cels(s, h):
        import stage, bl
        # chin down in this pose, so that the eyes show under the hat from below
        st = after(fine=2.6, floor=-9999, density=.7); K = dict(flypose(1.0), pel=(0, 0, 0), neck=(2, 0, 0), head=(6, 0, 0)); st.pose(K); W0 = {k: v.copy() for k, v in st.W.items()}
        for v in st.vines: v.o.hide_render = True
        from types import SimpleNamespace; J = {}; fire = dict(engine=(1.0, [st.obj(k).pass_index for k in ("beL", "beR", "ftL", "ftR")]))
        for f in range(0, 150, 2):
            i = f // 2
            # in its own frame it flies toward -Y and up; turn that onto the path
            # head along the path, but with most of the flight into the distance taken out, as an animator would cheat it; front toward us, then rolled
            u = s.frame(f); P = s.P(f); v = P / np.linalg.norm(P); u = u - v * (u @ v) * .68; u /= np.linalg.norm(u); fr = -v - u * (-v @ u); fr /= np.linalg.norm(fr); ro = math.radians(float(np.interp(f, *zip(*s.BANK)))); fr = fr * math.cos(ro) + np.cross(u, fr) * math.sin(ro)
            q = math.radians(50); up0, fr0 = np.array([0, -math.sin(q), math.cos(q)]), np.array([0, -math.cos(q), -math.sin(q)]); Rm = np.eye(4); Rm[:3, :3] = np.stack([np.cross(u, fr), u, fr], 1) @ np.stack([np.cross(up0, fr0), up0, fr0], 1).T; M4 = np.eye(4); M4[:3, 3] = P
            bl.camera(*s.cam, res=(W, H), pct=150); J[i] = jets(SimpleNamespace(W={k: M4 @ Rm @ v for k, v in W0.items()}), bl, True, 5.4)
            if not h.mine("robot", i): continue
            for o, j, g, n, c in st.rigid: bl.place(o, M4 @ Rm @ W0[j])
            bl.camera(*s.cam, res=(W, H), pct=150); c = bl.proj([P])[0]; r = int(max(24, 9.5 * W * 35 / 36 / c[2])); st.camera(*s.cam, crop=(int(c[0]) - r, int(c[1]) - r, 2 * r, 2 * r)); st.pct = 200 if r < 90 else 150; st.camera(*s.cam, crop=(int(c[0]) - r, int(c[1]) - r, 2 * r, 2 * r))
            h.draw(st, "robot", i, dict(GOLD, **dict(LAMP, lamp=1.0), sun=(-.80, .30, -.45), moss=0, wear=.6, weight=max(.30, min(.7, r / 150)), rimdir=(.75, -.65, 2.0), soft=1.6, **fire), 0)
        pts_save(h, "pts", J)

    def __init__(s): s.fr = None

    def still(s):
        import bl
        bl.camera(*s.cam); s.fpx = W * 35 / 36; T_ = fx.Cloud3(4); s.fr = []; g = np.random.default_rng(4); s.J = pts_load("c14b", "pts")
        for f in range(-10, s.n):
            t = f / 24
            # the engines pulse: lumps, thin places and now and then a stray ball thrown off sideways
            for q in np.linspace(0, 1, 6)[:-1]:
                p = s.P(f + q); d = np.linalg.norm(p); k = d / 150; b = .5 + .5 * math.sin((f + q) * .46) * math.sin((f + q) * .173 + 1); w = .50 + .95 * b * g.random() + .20 * g.random(); u = s.frame(f + q)
                T_.emit(1, p - u * 7 * min(k, 2), (0, 0, .35), (1.15 * k ** .55 * w, 2.2 * k ** .55 * w), (6.0, 8.5) if g.random() < .45 else (8.0, 11.0), .42 * k ** .5, 1.35 * k ** .4, 3.5, .55, 0, .0, t)
                if g.random() < .08: T_.emit(2, p - u * 7 * min(k, 2) + g.normal(size=3) * .9 * k ** .5, g.normal(size=3) * 1.0 * k ** .4, (.5 * k ** .55, 1.1 * k ** .55), (4.5, 7.0), .8 * k ** .5, .4, 3.2, .7, 0, .0, t)
            T_.step(1 / 24, (-1.6, 0, .25))
            if f >= 0: s.fr.append((T_.draw(t, bl.proj, s.fpx, near=5, dis=.66), T_.ages))
        s.b = bg("bg14", 2208, 1242); s.lv = fx.Leaves(60, 9, (0, 200, W, H + 200), (5, 15), (24, 70), (-70, -10), swirl=50)

    def shoot(s, f):
        if s.fr is None: s.still()
        d = f - f % 2; t = d / 24; z = 1.09 - .09 * io(0, 192, f); py = 24 * (1 - f / s.n); a = view(s.b, 1104 - 26 * (1 - f / s.n), 621 + py, 1.0)
        for sx, sy, vx, o, sd in ((1300, 150, 16, .30, 3), (800, 90, 34, .26, 9)): m = np.clip(field(sx, sy, 500 + f / 24 * vx, 0, t * .06, seed=sd) * 1.9 - .72, 0, 1) * sm(620, 900, Y); a = over(a, np.float32([.99, .90, .80]), m * o)
        P, ag = s.fr[d]; q = np.dstack(fx.smoke(P, SMOKE, light=(.72, -.45, .5), soft=1.2, calm=.65)); w_, h_ = W // 4, H // 4; m = np.zeros((h_, w_), np.float32)
        # with age it loses its edge, spreads on the wind, thins to wisps and takes on the colour of the sky: mist again
        for p, g in zip(P, ag): cv2.circle(m, (int(p[0] / 4), int(p[1] / 4)), int(p[2] / 3.2) + 3, 1 + .85 * float(sm(2.0, 8.4, g)), -1)
        c = (m > 0).astype(np.float32); m = cv2.resize(cv2.GaussianBlur((m - 1) * c, (0, 0), 9) / (cv2.GaussianBlur(c, (0, 0), 9) + 1e-4), (W, H)); lo = cv2.resize(q, (w_, h_), interpolation=cv2.INTER_AREA)
        for v, k in ((cv2.GaussianBlur(lo, (0, 0), 1.7), np.clip(m * 2.2, 0, 1)), (cv2.GaussianBlur(lo, (0, 0), 5.5, sigmaY=2.8), np.clip(m * 1.9 - .55, 0, 1))): q = q * (1 - k[..., None]) + cv2.resize(v, (W, H), interpolation=cv2.INTER_CUBIC) * k[..., None]
        C, A = q[..., :3], q[..., 3]; C = C * (1 - .35 * m[..., None]) + A[..., None] * np.float32([1.0, .90, .77]) * (.35 * m[..., None])
        o = .95 * (1 - .26 * m) * (1 - m * np.clip((.54 - field(430, 66, 900 - d * 1.6, 0, t * .06, 4, 21)) * 3.0, 0, .75)); a = a * (1 - (A * o)[..., None]) + C * o[..., None]
        # the bright thread near its head, cooling behind it
        import bl
        bl.camera(*s.cam); n = 46; q = np.array([bl.proj([s.P(d - i * .9) - s.frame(d - i * .9) * 9])[0] for i in range(n)]); L = np.zeros((H, W), np.float32); wd = s.fpx * 2.3 / q[:, 2]
        S = np.stack([q[:-1, 0], q[:-1, 1], q[1:, 0], q[1:, 1]], 1); u = np.linspace(1, 0, n); fx._stroke(L, S, np.stack([wd[:-1] * u[:-1], wd[1:] * u[1:]], 1), (u[:-1] ** 1.3).copy())
        a = a * (1 - L[..., None]) + np.float32([1.0, .97, .84]) * L[..., None]; q4 = cv2.resize(L, (W // 4, H // 4), interpolation=cv2.INTER_AREA); gl = cv2.GaussianBlur(q4, (0, 0), 3) * 1.6 + cv2.GaussianBlur(q4, (0, 0), 12) * 2.6; a = screen(a, np.float32([1.0, .74, .36]) * np.clip(cv2.resize(gl, (W, H)), 0, 1)[..., None])
        if d < 150:
            for m, j in enumerate(s.J[str(d // 2)]):
                L = math.hypot(j[3] - j[0], j[4] - j[1])
                if L > 7: C, A = fx.jet(j[0], j[1], j[3] - j[0], j[4] - j[1], L * 1.3, j[6] * .84, j[6] * 1.0, t, 3 + 4 * m, FLAME); a = a * (1 - A[..., None]) + C
            C, A = cel("c14b", "robot", d // 2, "auto"); a = over(a, C, A)
        x, y, _ = bl.proj([s.P(d) - s.frame(d) * 9])[0]; r = np.hypot(X - x, Y - y); tw = (1 + .12 * math.sin(d * 1.9)) * float(sm(64, 124, f)); a = screen(a, np.float32([1.0, .84, .52]) * np.clip(np.exp(-r / (10 + 5 * float(sm(100, 190, f)))) * 1.1 * tw + np.exp(-r / 60) * .30, 0, 1)[..., None])
        C, A = s.lv.draw(t, 1.0, (1.08, .98, .76), wrap=True); o = 1 - float(sm(70, 130, f)); a = a * (1 - A[..., None] * o) + C * A[..., None] * o
        a = screen(a, np.float32([.60, .44, .22]) * beams((2150, 300), 176, 40, 4 + t * .2, 9, reach=2900, soft=22)[..., None] * .26)
        a = view(a, 960 + 40 * (z - 1), 540 - 60 * (z - 1), z); return finish(a, f, .82, .36, con=1.02)


# the clearing again ----------------------------------------------------------------------------------
@cut("c15", 240)
class C15:
    """what stayed behind: the piece missing from its hat brim, mossed over in the grass"""
    cam = ((0, -6.0, .42), (0, 0, .784), 60)
    sc = dict(GOLD, sun=(-.78, -.16, -.58), weight=.80, moss=.36, wear=1.1, wk=4.1, old=.03, zthr=.0008)
    foot = np.array([.80, .22, .705])

    def shard(s):
        """the notch in the brim, turned inside out: same profile, bands and break as robot.hat; stands on its point in the ground"""
        from geo import M, T, spline, unit, fbm, nvec, PAINT, VERM, UNDER, IRON, cyl
        p = spline([(2.02, .0), (2.0, .03), (1.86, .10), (1.66, .19), (1.47, .37), (1.30, .62)], 16); p = p[(p[:, 0] > 1.485)]; nr, nc = len(p), 61; u = np.linspace(-1, 1, nc); r = p[:, :1]
        jag = lambda sd: (fbm(np.stack([p[:, 0], p[:, 1], np.full(nr, sd)], 1).astype(float), 7.0, 3, 8) - .5)[:, None] * 5.5
        w = 8.5 * np.clip((r - 1.46) / .5, 0, 1) ** .7; a = np.radians(41 + u[None] * w + jag(.3) * np.clip(-u, 0, 1) ** 2 + jag(4.1) * np.clip(u, 0, 1) ** 2); G = np.stack([r * np.sin(a), -r * np.cos(a), np.repeat(p[:, 1:], nc, 1)], -1); G += (nvec(G.reshape(-1, 3), 2.2, 9) * .012).reshape(G.shape)
        N = unit(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)).reshape(-1, 3)); N = N if N[:, 2].mean() > 0 else -N; V = G.reshape(-1, 3); n = len(V); th = .075 + .02 * fbm(V * 1.0, 3.0, 2, 4)[:, None]
        i = (np.arange(nr - 1)[:, None] * nc + np.arange(nc - 1)).ravel(); F = np.stack([i, i + 1, i + nc + 1, i + nc], 1)
        if (np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 3]] - V[F[0, 0]]) @ N[0]) < 0: F = F[:, ::-1]
        ring = np.concatenate([np.arange(nc), np.arange(1, nr) * nc + nc - 1, (nr - 1) * nc + np.arange(nc - 2, -1, -1), np.arange(nr - 2, 0, -1) * nc]); q = np.roll(ring, -1); B = np.stack([ring, ring + n, q + n, q], 1); fr = np.hypot(V[F].mean(1)[:, 0], V[F].mean(1)[:, 1])
        cls = np.concatenate([np.where(fr > 1.80, VERM, PAINT), np.full(len(F), UNDER), np.full(len(B), IRON)]); pid = np.concatenate([np.where(fr > 1.80, 61, 50), np.full(len(F), 90), np.full(len(B), 91)]); m = M(); m.add(np.concatenate([V, V - N * th]), np.concatenate([F, F[:, ::-1] + n, B]), cls, pid, np.concatenate([N, -N])); m.wear()
        A = math.radians(41); er = np.array([math.sin(A), -math.cos(A), 0]); et = np.array([math.cos(A), math.sin(A), 0]); ez = np.array([0, 0, 1.0]); t1 = unit(.825 * er - .565 * ez); nn = unit(.565 * er + .825 * ez)
        for d in (-5.6, 0.2, 5.3): j = np.argmin(np.abs(np.degrees(np.arctan2(V[:, 0], -V[:, 1])) - 41 - d) + 40 * np.abs(np.hypot(V[:, 0], V[:, 1]) - 1.755)); R3 = np.eye(4); z = N[j]; x = unit(np.cross([0, 1.0, .2], z)); R3[:3, :3] = np.stack([x, np.cross(z, x), z], 1); R3[:3, 3] = V[j] - z * .012; m.join(cyl(.020, .034, IRON, 70, 20, bev=.010), R3, 0)
        S = np.stack([t1, nn, np.cross(t1, nn)], 1); D = np.stack([[0, 0, 1.0], [0, -1.0, 0], [1.0, 0, 0]], 1); Rm = np.eye(4); Rm[:3, :3] = D @ S.T; o = np.eye(4); o[:3, 3] = -(er * 1.50 + ez * .34)
        return M().join(m, T(.86, 0, -.10, rx=-17, ry=-12, rz=20, s=1.36) @ Rm @ o)

    def cels(s, h):
        import stage, bl
        from geo import M, MOSS, unit
        from growth import tufts, flowers, blades, rnddir, sample, mossfn
        g = np.random.default_rng(6); st = stage.Stage(grown=False, fine=1.0); st.solo(True)
        sh = s.shard(); V, _ = sh.arr(); q, t, *_ = sh.faces(); P, N, _ = sample(V, q, t, 15000, g); f = np.sum(N * [.1, -.75, .65], 1)
        # moss climbs out of the grass, and lies as a cushion along the rim; the perch stays free
        X_ = np.linspace(V[:, 0].min(), V[:, 0].max(), 60); top = np.interp(P[:, 0], X_, [V[np.abs(V[:, 0] - x) < .03, 2].max() if (np.abs(V[:, 0] - x) < .03).any() else 0 for x in X_]) - P[:, 2]
        k = mossfn(P * 1.5, 7) + .34 * np.exp(-top / .055) * (P[:, 0] < s.foot[0] - .13) + .30 * np.exp(-np.maximum(P[:, 2] - .05, 0) / .16) + .10 * np.clip((s.foot[0] - .30 - P[:, 0]) / .5, -1, 1); on_ = (f > .1) & (k > .70) & (np.hypot(P[:, 0] - s.foot[0], P[:, 2] - s.foot[2]) > .12); m = M()
        m.join(tufts(P[on_], unit(N[on_] + [0, 0, .5]), g, .040, 5, MOSS)); j = on_ & (g.random(len(P)) < .018); m.join(flowers(P[j], unit(N[j] * .4 + [0, 0, 1.0]), g, (.05, .13), .028))
        fl = stage.flora([(.75, -.10, .75, .55), (1.75, .15, .9, .5), (1.2, -.9, .9, .5), (-.35, -.35, .8, .30), (-1.4, -.2, .8, .22), (.1, -1.3, .8, .35), (2.1, -.8, .8, .5), (-1.0, -1.9, .8, .45), (.55, -2.0, .9, .45), (1.7, -1.8, .8, .45)], 8, fs=.42).join(stage.turf(-3.2, -2.9, 3.6, 1.6, .05, .06, 5, ((1.35, .1, 1.25, .20), (.75, -.05, .45, .07))))
        go = st.add("gobo", stage.gobo(s.sc["sun"], (.8, -1.62, 0), soft=1.35, n=420, size=(.07, .24), seed=9)); go.visible_camera = False                     # leaf shade over the near grass
        o1 = bl.add("shard", sh, 71); mo = bl.add("smoss", m, 96); st.flo = bl.add("flora", fl, 97); st.fV, _ = fl.arr(); st.camera(*s.cam); z = V[(np.abs(V[:, 0] - s.foot[0]) < .02)]; print("rim top", z[z[:, 2].argmax()].round(3), "x", V[:, 0].min().round(2), V[:, 0].max().round(2))
        for x, *_ in st.rigid: x.hide_render = True
        for f in range(0, s.n, 3): st.sway(f / 24, .10); go.location = np.array([.1, 1.0, 0]) * .045 * math.sin(f / 24 * 1.7) + np.array([0, 0, .02]) * math.sin(f / 24 * 2.9); h.draw(st, "ground", f // 3, s.sc, 0)
        o1.hide_render = mo.hide_render = True; st.flo.hide_render = True; go.hide_render = True; b = Perch(st, h, "c15", *s.cam, size=.30)
        for f in range(84, s.n):
            i = s.bi(f)
            if i == f: b.draw(i, scene=dict(s.sc, zthr=.0008, sun=(-.80, .06, -.60), key=BLUE), **s.act(f))

    def bi(s, f): return f if f < 122 else f - f % 2

    def act(s, f):
        c = s.cam; L = s.foot; path = [(84, aim_px(c, 2040, 150, 5.2)), (94, aim_px(c, 1800, 330, 5.6)), (104, aim_px(c, 1600, 440, 5.9)), (116, s.foot)]
        if f < 116: P = hermite(path, f); from bird import BEAT; fl, fo = BEAT[f % 4]; return dict(P=P, yaw=-118 + 30 * float(sm(104, 116, f)), pitch=float(np.interp(f, [84, 104, 112, 116], [8, -4, -34, -14])), roll=-8, flap=fl, fold=fo, tuck=1 if f < 106 else 0, spread=.3 if f < 104 else .7)
        k = dict(yaw=-88, head_yaw=0, spread=.25)
        if f < 118: k.update(flap=56, fold=.10, bob=-.04, spread=.6)
        elif f < 120: k.update(bob=-.06, spread=.45)
        else: k["head_yaw"] = snap([(0, 0), (128, -10), (130, -20), (142, 24), (144, 48), (160, 14), (162, 0), (178, 10)], f); k["head_pitch"] = snap([(0, 0), (160, -10), (162, -24), (206, -30)], f); k["head_tilt"] = snap([(0, 0), (144, 8), (150, 16), (160, 0), (196, 10), (198, 18)], f); k["tlift"] = snap([(0, 0), (132, 22), (136, 0), (186, 26), (190, 0)], f); k["bob"] = snap([(0, -.02), (124, 0), (160, .02)], f)
        return dict(P=L, **k)

    def __init__(s): s.b = None

    def still(s):
        s.b = bg("bg15", 2016, 1134) if any(os.path.exists(f"{R}/paint/bg15{x}.png") for x in ("", "_f")) else bg("bg01", 2016, 1134) * np.float32([1.35, 1.12, .82]) + np.float32([.08, .05, 0])
        s.l1 = fx.Leaves(46, 51, (0, -500, W, 900), (6, 15), (34, 70), (-16, 10), swirl=70, spiral=.55, centre=(1010, 0)); s.l2 = fx.Leaves(15, 52, (120, -900, 1500, 500), (17, 33), (60, 105), (-34, 6), swirl=120)

    def shoot(s, f):
        if s.b is None: s.still()
        d = f - f % 2; t = d / 24; a = view(s.b, 1008, 567 + 12, 1.0)
        for sx, sy, v, y0, y1, o, sd in ((900, 90, 12, 560, 860, .42, 3), (600, 60, -8, 640, 900, .32, 9)): m = np.clip(field(sx, sy, 100 + t * v, 0, t * .10, seed=sd) * 1.6 - .42, 0, 1) * sm(y0, y0 + 90, Y) * (1 - sm(y1 - 80, y1, Y)); a = over(a, np.float32([.99, .89, .72]), m * o)
        b1 = beams((1560, -380), 112, 34, 3 + t * .22, 12, reach=2500, soft=13); a = screen(a, np.float32([.80, .62, .34]) * b1[..., None] * .62)
        C, A = s.l1.draw(t, 1.0, (1.1, 1.0, .76)); li = np.clip(.55 + b1 * 1.2, 0, 1.25)[..., None]; a = a * (1 - A[..., None]) + C * A[..., None] * li
        a = screen(a, np.float32([1.0, .88, .58]) * (fx.motes(t, 120, 6, r=(.9, 2.6), drift=(-8, 8)) * np.clip(b1 * 2.4, 0, 1) * .85)[..., None])
        C, A = cel("c15", "ground", (f - f % 3) // 3); k = np.clip((C[..., 0] - np.maximum(C[..., 1], C[..., 2])) * 2.6 - .3, 0, 1)[..., None] * .34; C = C * (1 - k) + (C @ np.float32([.42, .46, .12]))[..., None] * np.float32([1.30, .94, .66]) * k      # old paint, sun-bleached
        C2, A2 = cel("c15", "bird", s.bi(f), "auto") if f >= 84 else (None, None); a = over(a, C, A)
        if A2 is not None: a = over(a, C2, A2)
        C, A = s.l2.draw(t, 1.0, (1.1, 1.0, .76)); a = a * (1 - A[..., None]) + C * A[..., None]; a = screen(a, np.float32([.70, .52, .27]) * b1[..., None] * .16)
        a = a * (1 - .20 * sm(830, 1080, Y))[..., None]; z = 1 + .035 * io(0, 250, f); a = finish(view(a, 960, 540 + 10 * (z - 1) / .035, z), f, .76, .36, con=1.02) * (1 - io(200, 231, f))
        if f > 182:                                                              # おわり
            if not hasattr(s, "ti"): from title import owari; s.ti = owari(78)
            h, w = s.ti.shape; y, x = 404 - h // 2, 960 - w // 2; o = float(sm(184, 208, f) * (1 - sm(228, 239, f))); q = (s.ti * o)[..., None]; a[y:y + h, x:x + w] = a[y:y + h, x:x + w] * (1 - q) + np.float32([.97, .95, .89]) * q
        return a
