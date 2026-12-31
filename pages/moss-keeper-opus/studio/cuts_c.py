"""Cuts 12-15: the ring of wind, the launch, the golden sky, the empty clearing."""
import numpy as np, math, cv2, json, os
import film, fx
from film import cut, cel, glow, bg
from comp import *
from cuts_a import Perch, aim_px, hermite, snap, io, poly, wind, finish, X, Y
from cuts_b import GOLD, LAMP, after, on, pts_save, pts_load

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
    c, q, f0 = (960, 640), .50, 12                                                      # clearing in the painting (frame px), squash of the ground plane, blast

    def R(s, f): t = max(0.0, (f - s.f0) / 24); return 30 + 1750 * (1 - math.exp(-.62 * t)) + 60 * t

    def __init__(s): s.fr = None

    def still(s):
        g = np.random.default_rng(4); P = fx.Plume(5); T_ = fx.Plume(6); s.fr = []; cx, cy = s.c
        for f in range(s.n):
            t = f / 24
            if f >= s.f0:
                r = s.R(f); v = (s.R(f + 1) - r) * 24; n = int(5 + r / 46) if f < 80 else 6
                for a in g.uniform(0, 2 * math.pi, n):
                    k = .55 + .45 * (math.sin(a) + 1) / 2; P.emit(1, cx + math.cos(a) * r, cy + math.sin(a) * r * s.q, math.cos(a) * v * .80, math.sin(a) * v * s.q * .80, (9 * k + r * .012, 20 * k + r * .034), (.5, 1.15), 5, 4, 2.0, 1.4, 12, .12, t, .10)
                T_.emit(3, cx, cy - 4, g.normal() * 46, -150 - 60 * g.random(), (12, 30), (1.4, 2.8), 16, 8, 2.3, .9, 26, .18, t, .35)
            P.step(1 / 24, 0); T_.step(1 / 24, 14); s.fr.append((P.draw(t), T_.draw(t)))
        s.lv = fx.Leaves(150, 7, (0, 0, W, H), (3, 7), (-46, 10), (-30, 40), swirl=30); s.b = bg("bg12", 2208, 1242)

    def shoot(s, f):
        if s.fr is None: s.still()
        d = f - f % 2; t = d / 24; cx, cy = s.c; ox, oy = (2208 - W) / 2, (1242 - H) / 2; yy, xx = np.mgrid[0:1242, 0:2208].astype(np.float32); dx, dy = xx - ox - cx, (yy - oy - cy) / s.q; r = np.hypot(dx, dy) + 1e-3; an = np.arctan2(dy, dx); a = s.b
        if f >= s.f0:
            R_ = s.R(d); w = 60 + R_ * .07; st = cv2.resize(field(1, 1, 0, 0, 0, 1, 1, 8, 8), (8, 8))
            # streaks that run outward with the gust
            G = np.stack([(an * 26).ravel() * 1.0, (r / 210 - t * 2.6).ravel(), np.full(r.size, t * .8, np.float32)], 1).astype(np.float64)
            from geo import fbm
            n1 = fbm(G, 1.0, 2, 4).reshape(r.shape) - .5; n2 = field(26, 20, 0, 0, d * 1.7, 2, 9, 2208, 1242) - .5
            fr = np.exp(-((r - R_ - n1 * 90) / w) ** 2); be = np.exp(-np.clip(R_ - r, 0, None) / (150 + R_ * .30)) * (r < R_); fade = 1 - .55 * float(sm(50, 96, f)); k = (11 + 260 / (1 + R_ * .012)) * fade
            D = fr * k * .55 + be * (n1 * 16 + n2 * 9) * fade; a = cv2.remap(a, xx - D * dx / r, yy - D * dy / r * s.q, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            # leaves show their pale undersides in the front, shade gathers behind it
            pale = np.clip(fr * (.62 + 1.3 * n1) + be * np.clip(n2 * 2.0 + n1, 0, 1) * .34, 0, 1) * fade; low = np.exp(-((R_ - r - w * 1.5) / (w * 1.2)) ** 2) * .24 * fade; a = a * (1 - low[..., None] * np.float32([1, .8, .62])); a = a * (1 - pale[..., None] * .62) + np.float32([.90, .95, .72]) * (pale[..., None] * .62)
        z = 1.10 - .10 * io(0, 96, f); e = 0 if f < s.f0 else 5 * math.exp(-(f - s.f0) / 9); sh = np.random.default_rng(d).normal(size=2) * e; a = view(a, 1104 + sh[0], 621 + sh[1] + 30 * (z - 1), z)
        Q = lambda L: [((x - 960) * z + 960 - sh[0], (y - 540) * z + 540 - sh[1], r_ * z, *k_) for x, y, r_, *k_ in L]; P, T_ = s.fr[d]
        if P: C, A = fx.smoke(Q(P), [(1.0, .97, .88), (.95, .87, .78), (.80, .76, .78), (.62, .64, .72)], soft=2.0); a = a * (1 - A[..., None] * .80) + C * .80
        gl = np.exp(-(((X - cx) ** 2 + ((Y - cy + 8) / .8) ** 2) ** .5) / (34 + 40 * float(f >= s.f0))) * (.35 + .65 * float(sm(s.f0 - 8, s.f0 + 1, f))) * (1 + .1 * math.sin(d * 2.1))
        if T_: C, A = fx.smoke(Q(T_), SMOKE, soft=1.8); a = a * (1 - A[..., None] * .94) + C * .94
        a = screen(a, np.float32([1.0, .80, .46]) * np.clip(gl * 1.15, 0, 1)[..., None])
        if f >= s.f0 + 6: C, A = s.lv.draw(t, 1.0, (1.1, 1.05, .9), wrap=True); q = float(sm(18, 34, f)); a = a * (1 - A[..., None] * q) + C * A[..., None] * q
        if f in (s.f0, s.f0 + 1): a = screen(a, np.float32([1, .92, .72]) * (.42 if f == s.f0 else .18))
        return finish(a, f, .74, .32, con=1.02)


# from the ground ------------------------------------------------------------------------------
def firelight(a, lum, A, J, hot, k=4.2):
    """hard-edged light of the jets on whatever stands near them"""
    l = np.zeros((H, W), np.float32)
    for x, y, r in J: l += np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (r * k) ** 2)
    l = np.where(l > .66, 1.0, np.where(l > .30, .48, np.where(l > .12, .16, 0))).astype(np.float32); l = cv2.GaussianBlur(l, (0, 0), 1.2)
    return a + np.float32([1.0, .52, .16]) * (l * A * (.12 + lum) * .50 * hot)[..., None]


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
            # jets hit the ground and roll out in a low ring; at lift-off the whole floor bursts outward
            for _ in range(2 if b < 0 else (11 if b < 6 else (5 if b < 18 else (2 if b < 30 else 0)))):
                a = g.uniform(0, 6.283); v = 8.5 if b < 0 else 15 * math.exp(-max(b - 4, 0) / 14); v *= 1 - .45 * max(0, math.sin(a)); T_.emit(1, (math.cos(a) * 1.8, .4 + math.sin(a) * 1.4, .10), (math.cos(a) * v, math.sin(a) * v, .05 if b < 0 else 1.5), (.26, .60) if b < 0 else (.55, 1.25), (1.1, 1.9) if b < 0 else (2.4, 3.8), (.5, .5, .12), .16, 1.9 if b < 0 else 2.1, 1.9 if b < 0 else 1.5, .12 if b < 0 else .30, .06, t)
            # the column it climbs on
            if 0 <= b < 19:
                for m in q["mouth"]:
                    for _ in range(2): T_.emit(1, np.array(m) + [0, 0, -2.4 - 3.0 * g.random()], (g.normal() * 1.2, g.normal() * 1.2, -7), (.55, 1.1), (1.1, 2.3), .5, .3, 2.3, 1.6, .3, .0, t)
            T_.step(1 / 24, (.25, .1, .10))
            if f >= 0: d = q["d"] if f < 62 else 60.; s.fr.append((T_.draw(t, bl.proj, s.fpx, near=d + .5, dis=.5), T_.draw(t, bl.proj, s.fpx, near=4.2, far=d + .5, dis=.5)))
        s.b = bg("bg13", 2208, 1242); s.lv = fx.Leaves(90, 31, (0, -200, W, H), (10, 28), (60, 190), (-60, 60), swirl=100); s.lu = fx.Leaves(120, 33, (300, 500, 1600, 1100), (8, 26), (-1500, -300), (-1100, 1100), swirl=80)

    def pan(s, f): return 150 * float(sm(s.jump + 5, s.jump + 24, f)) - 60 * float(sm(s.jump + 30, 100, f))

    def shoot(s, f):
        if s.J is None: s.still()
        d = f - f % 2; t = d / 24; i = min(f if f > 44 else d, 61); q = s.J[str(i)]; b_ = f - s.jump; bw = .22 + (0 if b_ < 0 else .9 * math.exp(-b_ / 26)); py = s.pan(f)
        n1 = field(60, 60, 0, 0, d * .8, 2, 5, 2208, 1242, 2) - .5; yy, xx = np.mgrid[0:1242, 0:2208].astype(np.float32); dx, dy = xx - 1073, yy - 440; r = np.hypot(dx, dy) + 1; k = n1 * 22 * bw * sm(120, 420, r) + (14 * bw * np.exp(-((r - 560) / 420) ** 2) if b_ > 0 else 0)
        a = cv2.remap(s.b, xx - k * dx / r, yy - k * dy / r, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); a = view(a, 1104, 621 + 20 - py * .54, 1.0); ox, oy = 933 * 1.0, 372 + py * .54
        gl = np.exp(-(((X - ox) / 1.0) ** 2 + ((Y - oy) / 1.25) ** 2) ** .5 / 330); a = screen(a, np.float32([.86, .66, .34]) * (gl * (.42 + .30 * float(sm(s.jump, s.jump + 20, f))))[..., None])
        Fa, Ne = s.fr[d]; mv = lambda L: [(x, y + py, *k_) for x, y, *k_ in L]; C, A = fx.smoke(mv(Fa), SMOKE, light=(.35, -.75, .15), soft=2.2); a = a * (1 - A[..., None] * .95) + C * .95
        seed = dict(beL=1, beR=5, ftL=9, ftR=13); J = [[j[0], j[1] + py, j[2], j[3], j[4] + py, *j[5:]] for j in q["jets"]]; pw = 1.0 + .35 * float(b_ > -2) - .25 * on(f, 34, 40, 4, 2)
        if f < 62:
            C, A = cel("c13", "robot", i); A = A if not py else cv2.warpAffine(A, np.float32([[1, 0, 0], [0, 1, py]]), (W, H)); C = C if not py else cv2.warpAffine(C, np.float32([[1, 0, 0], [0, 1, py]]), (W, H)); hz = (.10 + .10 * float(sm(6, 30, s.lift(f)))) * np.clip(1.4 - Y / 900, .3, 1)[..., None]; a = over(a, C * (1 - hz) + np.float32([1.0, .84, .56]) * hz, A)
            a = firelight(a, C @ np.float32([.3, .6, .1]), A, [(j[0], j[1], j[6]) for j in J], min(pw, 1.2))
            for j in J:
                L = max(math.hypot(j[3] - j[0], j[4] - j[1]), j[6] * 2.6) * pw; C2, A2 = fx.jet(j[0], j[1], j[3] - j[0], j[4] - j[1] + 1e-3, L, j[6] * .80, j[6] * 1.0, t, seed[j[8]], FLAME); a = a * (1 - A2[..., None]) + C2
            l = sum(np.exp(-(((X - j[0]) ** 2 + (Y - j[1] - j[6]) ** 2) ** .5) / (j[6] * 2.4 + 10)) for j in J); a = screen(a, np.float32([1.0, .62, .26]) * np.clip(l * .46, 0, 1)[..., None])
        C, A = fx.smoke(mv(Ne), SMOKE, light=(.35, -.80, .05), soft=2.6); a = a * (1 - A[..., None] * .95) + C * .95
        # light pours through the hole it leaves behind
        bm = beams((ox + 60, oy - 420), 96, 46, 2 + t * .4, 9, reach=2100, soft=16); a = screen(a, np.float32([.86, .66, .34]) * bm[..., None] * (.22 + .50 * float(sm(s.jump + 8, s.jump + 34, f))))
        for L, o, u in ((s.lv, float(sm(s.jump + 12, s.jump + 30, f)), t), (s.lu, float(b_ >= 1) * (1 - float(sm(20, 34, b_))), max(d - s.jump, 0) / 24)):
            if o > 0: C, A = L.draw(u, 1.0, (1.05, .98, .74), wrap=L is s.lv); a = a * (1 - A[..., None] * o) + C * A[..., None] * o
        if b_ in (0, 1): a = screen(a, np.float32([1.0, .90, .66]) * (.5 if b_ == 0 else .22))
        e = 1.1 + .9 * on(f, 28, 42, 8, 2) + (8.0 * math.exp(-b_ / 11) if b_ >= 0 else 0); sh = np.random.default_rng(f if b_ >= 0 and b_ < 18 else d).normal(size=2) * e * np.array([1.2, 1.8]); a = view(a, 960 + sh[0], 540 + sh[1], 1.024 + .012 * (b_ >= 0)); return finish(a, f, .78, .36, con=1.03)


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
        d = f - f % 2; t = d / 24; q = s.J[str(d)]; J = q["jets"]; vx, vy = 960, 540 - s.fpx * math.tan(math.radians(7)); n1 = field(46, 46, 0, 0, d * .8, 2, 5, 2208, 1242, 2) - .5; yy, xx = np.mgrid[0:1242, 0:2208].astype(np.float32); dx, dy = xx - 1035, yy - 456; r = np.hypot(dx, dy) + 1; k = n1 * 22 * math.exp(-f / 40) * sm(150, 420, r)
        a = view(cv2.remap(s.b, xx - k * dx / r, yy - k * dy / r, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 1035, 600, 1.0); a = screen(a, np.float32([.86, .66, .34]) * (np.exp(-(((X - vx) ** 2 + (Y - vy) ** 2) ** .5) / 260) * .55)[..., None])
        C, A = fx.smoke(s.fr[d], SMOKE, light=(.45, -.45, .45), soft=1.8); a = a * (1 - A[..., None] * .95) + C * .95; C, A = cel("c13b", "robot", d // 2); a = over(a, C, A); seed = dict(beL=1, beR=5, ftL=9, ftR=13)
        for j in J: C2, A2 = fx.jet(j[0], j[1], j[3] - j[0], j[4] - j[1] + 1e-3, max(math.hypot(j[3] - j[0], j[4] - j[1]), j[6] * 2.4) * 1.1, j[6] * .8, max(j[7], j[6]) * .9, t, seed[j[8]], FLAME); a = a * (1 - A2[..., None]) + C2
        l = sum(np.exp(-(((X - j[0]) ** 2 + (Y - j[1]) ** 2) ** .5) / (j[6] * 2.4 + 12)) for j in J); a = screen(a, np.float32([1.0, .68, .32]) * np.clip(l * .50, 0, 1)[..., None])
        # leaves come spiralling down out of the light
        g = np.random.default_rng(8); n = 70; u = ((t * g.uniform(.16, .40, n) + g.random(n)) % 1.0); an = g.uniform(0, 6.283, n) + u * 2.2 + t * .5; rr = 70 + 1250 * u ** 2.0; L = fx.Leaves(n, 31, (0, 0, W, H), (3, 5), (0, 1), (0, 1)); L.x[:], L.y[:], L.z[:] = vx + np.cos(an) * rr, vy + np.sin(an) * rr * .8, 3 + 38 * u ** 2; L.vx[:] = 0; L.vy[:] = 0; L.sw[:] = 0
        C, A = L.draw(t, 1.0, (1.0, .95, .70)); a = a * (1 - A[..., None]) + C * A[..., None]; bm = beams((vx, vy), 90, 400, 3 + t * .3, 12, reach=1500, soft=14); a = screen(a, np.float32([.80, .60, .30]) * bm[..., None] * .35)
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
        for f in range(26, 100):
            P, Q = s.bird(f), s.bird(f + 2); d = Q - P + np.array([0, -.10, .02]); beat = [(62, 0), (20, 0), (-30, .05), (0, .42)][f % 4]
            if f % 24 in (14, 15, 16, 17, 18, 19): beat = (10, .55)
            b.draw(f, P, yaw=20, pitch=-14, roll=-8, scene=s.sc, flap=beat[0], fold=beat[1], tuck=1, spread=.35, head_yaw=snap([(0, 0), (48, 38), (58, 12), (66, 46), (82, 0)], f))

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
        s.b = bg("bg14", 2500, 1389); W_ = fx.Plume(12); g = np.random.default_rng(3); s.ws = []
        for f in range(-30, s.n):
            t = f / 24
            if g.random() < .55: y = g.uniform(-60, 1100); v = g.uniform(1500, 2600); W_.emit(4, W + 260, y, -v, v * .42, (60, 150), (1.2, 1.9), 150, 40, 1.25, .02, 0, .0, t, .04)
            W_.step(1 / 24, 0)
            if f >= 0: s.ws.append(W_.draw(t))

    def shoot(s, f):
        if s.J is None: s.still()
        d = f - f % 2; t = d / 24; J = s.J[str(d)]["jets"]; a = view(s.b, 1130 + 150 * f / s.n, 800 - 150 * f / s.n, 1.0)
        # near cloud banks slide off faster than the far sky
        for sx, sy, vx, vy, o, sd in ((900, 300, 240, -90, .34, 3), (520, 170, 620, -240, .24, 9)): m = np.clip(field(sx, sy, 500 + f / 24 * vx, 400 + f / 24 * vy, t * .1, seed=sd) * 2.1 - .95, 0, 1); a = over(a, np.float32([1.0, .93, .82]), m * o)
        C, A = fx.smoke(s.fr[d], SMOKE, soft=2.2); a = a * (1 - A[..., None] * .92) + C * .92
        seed = dict(beL=1, beR=5, ftL=9, ftR=13); fl = lambda j: fx.jet(j[0], j[1], j[3] - j[0], j[4] - j[1], math.hypot(j[3] - j[0], j[4] - j[1]) * 1.15, j[6] * .84, j[6] * .95, t, seed[j[8]], FLAME)
        for j in J: C, A = fl(j); a = a * (1 - A[..., None]) + C
        C, A = cel("c14a", "robot", d // 2); a = over(a, C, A); a = firelight(a, C @ np.float32([.3, .6, .1]), A, [(j[0], j[1], j[6]) for j in J], .55, 3.0)
        l = sum(np.exp(-(((X - j[0]) ** 2 + (Y - j[1]) ** 2) ** .5) / (j[6] * 1.9)) for j in J); a = screen(a, np.float32([1.0, .62, .26]) * np.clip(l * .42, 0, 1)[..., None])
        g = cv2.resize(glow("c14a", "robot", d // 2), (W // 4, H // 4), interpolation=cv2.INTER_AREA); g = cv2.GaussianBlur(g, (0, 0), 5) * .4 + cv2.GaussianBlur(g, (0, 0), 20) * .5; a = screen(a, np.float32([.95, .56, .20]) * np.clip(cv2.resize(g, (W, H)), 0, 1)[..., None])
        if 26 <= f < 100: C, A = cel("c14a", "bird", f, "auto"); a = over(a, C, A)
        C, A = fx.smoke(s.ws[d], [(1.0, .97, .90), (.99, .91, .83), (.90, .83, .84), (.80, .77, .85)], soft=26); a = a * (1 - A[..., None] * .50) + C * .50
        a = screen(a, np.float32([.60, .44, .22]) * beams((2250, -300), 146, 30, 2 + t * .3, 9, reach=3000, soft=20)[..., None] * .38)
        sh = np.random.default_rng(d).normal(size=2) * 1.3; a = view(a, 960 + sh[0], 540 + sh[1], 1.012); return finish(a, f, .80, .34, con=1.03)


@cut("c14b", 192)
class C14b:
    cam = ((0, 0, 0), (0, 10, 0), 35)
    PATH = [(-10, (250, 1130, 95)), (6, (330, 960, 105)), (22, (520, 760, 125)), (42, (900, 610, 165)), (62, (1270, 560, 225)), (80, (1420, 420, 300)), (96, (1270, 285, 380)), (112, (1040, 262, 470)), (132, (1090, 170, 600)), (156, (1360, 88, 860)), (192, (1640, 30, 1500))]

    def P(s, f): return hermite([(k, aim_px(s.cam, *v)) for k, v in s.PATH], f)

    def frame(s, f):
        """orientation: it leans along its path"""
        d = s.P(f + 1.5) - s.P(f - 1.5); u = d / np.linalg.norm(d); return u

    def cels(s, h):
        import stage, bl
        st = after(fine=2.6, floor=-9999, density=.7); K = dict(flypose(1.0), pel=(0, 0, 0)); st.pose(K); W0 = {k: v.copy() for k, v in st.W.items()}
        for v in st.vines: v.o.hide_render = True
        for f in range(0, 150, 2):
            i = f // 2
            if not h.mine("robot", i): continue
            # in its own frame it flies toward -Y and up; turn that onto the path
            u = s.frame(f); a0 = np.array([0, -.80, .60]); up = np.array([0, 0, 1.0]); B = lambda a: np.stack([(lambda x: x / np.linalg.norm(x))(np.cross(a, up)), a, np.cross((lambda x: x / np.linalg.norm(x))(np.cross(a, up)), a)], 1); Rm = np.eye(4); Rm[:3, :3] = B(u) @ B(a0).T; P = s.P(f); M4 = np.eye(4); M4[:3, 3] = P
            for o, j, g, n, c in st.rigid: bl.place(o, M4 @ Rm @ W0[j])
            bl.camera(*s.cam, res=(W, H), pct=150); c = bl.proj([P])[0]; r = int(max(24, 9.5 * W * 35 / 36 / c[2])); st.camera(*s.cam, crop=(int(c[0]) - r, int(c[1]) - r, 2 * r, 2 * r)); st.pct = 200 if r < 90 else 150; st.camera(*s.cam, crop=(int(c[0]) - r, int(c[1]) - r, 2 * r, 2 * r))
            h.draw(st, "robot", i, dict(GOLD, sun=(-.80, .30, -.45), moss=0, wear=.6, weight=max(.30, min(.7, r / 150)), rimdir=(.75, -.65, 2.0), eyes=1.0, soft=1.6), 0)

    def __init__(s): s.fr = None

    def still(s):
        import bl
        bl.camera(*s.cam); s.fpx = W * 35 / 36; T_ = fx.Cloud3(4); s.fr = []; g = np.random.default_rng(4)
        for f in range(-10, s.n):
            t = f / 24
            for q in np.linspace(0, 1, 5)[:-1]:
                p = s.P(f + q); d = np.linalg.norm(p); k = d / 150
                T_.emit(1, p - s.frame(f + q) * 7 * min(k, 2), (0, 0, 0), (1.5 * k ** .55, 2.7 * k ** .55), (5.5, 9.5), .5 * k ** .5, 0, 2.5, .6, 0, .05, t)
            T_.step(1 / 24, (-1.6, 0, .25))
            if f >= 0: s.fr.append(T_.draw(t, bl.proj, s.fpx, near=5, dis=.55))
        s.b = bg("bg14", 2208, 1242); s.lv = fx.Leaves(60, 9, (0, 200, W, H + 200), (5, 15), (24, 70), (-70, -10), swirl=50)

    def shoot(s, f):
        if s.fr is None: s.still()
        d = f - f % 2; t = d / 24; z = 1.09 - .09 * io(0, 192, f); py = 24 * (1 - f / s.n); a = view(s.b, 1104 - 26 * (1 - f / s.n), 621 + py, 1.0)
        for sx, sy, vx, o, sd in ((1300, 150, 16, .30, 3), (800, 90, 34, .26, 9)): m = np.clip(field(sx, sy, 500 + f / 24 * vx, 0, t * .06, seed=sd) * 1.9 - .72, 0, 1) * sm(620, 900, Y); a = over(a, np.float32([.99, .90, .80]), m * o)
        C, A = fx.smoke(s.fr[d], SMOKE, light=(.72, -.45, .5), soft=1.4); a = a * (1 - A[..., None] * .93) + C * .93
        # the bright thread near its head, cooling behind it
        import bl
        bl.camera(*s.cam); n = 46; q = np.array([bl.proj([s.P(d - i * .9) - s.frame(d - i * .9) * 5])[0] for i in range(n)]); L = np.zeros((H, W), np.float32); wd = s.fpx * 2.3 / q[:, 2]
        S = np.stack([q[:-1, 0], q[:-1, 1], q[1:, 0], q[1:, 1]], 1); u = np.linspace(1, 0, n); fx._stroke(L, S, np.stack([wd[:-1] * u[:-1], wd[1:] * u[1:]], 1), (u[:-1] ** 1.3).copy())
        a = a * (1 - L[..., None]) + np.float32([1.0, .97, .84]) * L[..., None]; q4 = cv2.resize(L, (W // 4, H // 4), interpolation=cv2.INTER_AREA); gl = cv2.GaussianBlur(q4, (0, 0), 3) * 1.6 + cv2.GaussianBlur(q4, (0, 0), 12) * 2.6; a = screen(a, np.float32([1.0, .74, .36]) * np.clip(cv2.resize(gl, (W, H)), 0, 1)[..., None])
        if d < 150: C, A = cel("c14b", "robot", d // 2, "auto"); a = over(a, C, A)
        x, y, _ = bl.proj([s.P(d) - s.frame(d) * 5])[0]; r = np.hypot(X - x, Y - y); tw = 1 + .12 * math.sin(d * 1.9); a = screen(a, np.float32([1.0, .84, .52]) * np.clip(np.exp(-r / (10 + 5 * float(sm(100, 190, f)))) * 1.1 * tw + np.exp(-r / 60) * .30, 0, 1)[..., None])
        C, A = s.lv.draw(t, 1.0, (1.08, .98, .76), wrap=True); o = 1 - float(sm(70, 130, f)); a = a * (1 - A[..., None] * o) + C * A[..., None] * o
        a = screen(a, np.float32([.60, .44, .22]) * beams((2150, 300), 176, 40, 4 + t * .2, 9, reach=2900, soft=22)[..., None] * .26)
        a = view(a, 960 + 40 * (z - 1), 540 - 60 * (z - 1), z); return finish(a, f, .82, .36, con=1.02)


# the clearing again ----------------------------------------------------------------------------------
@cut("c15", 240)
class C15:
    cam = ((-3.4, -7.2, 2.2), (-.15, 0, 1.95), 60)
    sc = dict(GOLD, sun=(-.60, .52, -.60), weight=1.0, moss=.2)
    foot = np.array([.62, -.10, 1.335])

    def cels(s, h):
        import stage, bl
        from geo import M, tube, BARK, MOSS, unit, nvec
        from growth import tufts, flowers, blades, rnddir, leafcards
        st = stage.Stage(grown=False, fine=1.0); st.solo(True); g = np.random.default_rng(6)
        # a mossy bough at the lower right, with a sprig
        n = 40; u = np.linspace(0, 1, n)[:, None]; P = np.array([[2.9, .5, .55]]) * (1 - u) + np.array([[-.55, -.45, 1.42]]) * u + np.array([0, 0, .28]) * np.sin(u * 3.1) + nvec(np.repeat(u, 3, 1) * 4, 1.1, 5) * .10 * (1 - u * .5); rad = .20 * (1 - .82 * u[:, 0]) + .012
        m = tube(P, rad, BARK, 1, 16, wob=.16); q = P[16]; w = np.linspace(0, 1, 16)[:, None]; m.join(tube(q + np.array([-.55, -.3, .85]) * w + nvec(np.repeat(w, 3, 1) * 3 + 5, 1.3, 7) * .10 * w, .055 * (1 - .8 * w[:, 0]), BARK, 2, 9))
        tg = unit(np.gradient(P, axis=0)); k = 900; i = g.integers(0, n - 7, k); a = g.normal(0, .75, k); e1 = unit(np.cross(tg, [0, 1.0, .1])); e1 = np.where(e1[:, 2:] < 0, -e1, e1); e2 = np.cross(tg, e1); N = e1[i] * np.cos(a)[:, None] + e2[i] * np.sin(a)[:, None]; B = P[i] + N * (rad[i] * .96)[:, None] + tg[i] * g.uniform(-.05, .05, (k, 1)); m.join(tufts(B, N, g, .055, 5, MOSS)); j = g.random(k) < .05; m.join(flowers(B[j], N[j], g, (.06, .13), .032)); j = g.random(k) < .45; D = unit(N[j] + rnddir(g, j.sum()) * .5); m.join(blades(B[j], D, np.cross(D, rnddir(g, j.sum(), .2)), g.uniform(.07, .22, j.sum()), .010, g.uniform(.1, .4, j.sum()), 12, g.random(j.sum()), np.array([0, 0, 1.0])))
        tips = [P[-1], q + np.array([-.55, -.3, .85]), P[-9], P[24]]
        for c in tips: r = 11; d = unit(rnddir(g, r) + [-.6, -.3, .5]); m.join(leafcards(np.asarray(c) + rnddir(g, r) * .05, d, unit(rnddir(g, r) * .6 + [0, -.4, .8]), g.uniform(.20, .36, r), g.uniform(.10, .17, r), 12, g.random(r), [0, 0, 1], bend=.2))
        o = bl.add("bough", m, 95); V0, sn = m.arr(); wt = np.clip((2.9 - V0[:, :1]) / 3.4, 0, 1) ** 2; st.camera(*s.cam)
        for f in range(0, s.n, 3):
            t = f / 24; dip = -.07 * math.exp(-max(f - 116, 0) / 15) * math.cos(max(f - 116, 0) * .42) * (f >= 116) - .012 * (f >= 116); V = V0 + wt * np.array([.012 * math.sin(t * 2.1), 0, .014 * math.sin(t * 2.1 + .6) + dip]); bl.move(o, V)
            for x, *_ in st.rigid: x.hide_render = True
            h.draw(st, "bough", f // 3, s.sc, 0)
        o.hide_render = True; b = Perch(st, h, "c15", *s.cam, size=.42)
        for f in range(84, s.n):
            i = s.bi(f)
            if i == f: b.draw(i, scene=s.sc, **s.act(f))

    def bi(s, f): return f if f < 122 else f - f % 2

    def dip(s, f): k = max(f - 116, 0); return (-.07 * math.exp(-k / 15) * math.cos(k * .42) - .012) * (f >= 116) * .42

    def act(s, f):
        c = s.cam; L = s.foot + [0, 0, s.dip(f)]; path = [(84, aim_px(c, 2020, 120, 6.4)), (94, aim_px(c, 1700, 250, 6.9)), (104, aim_px(c, 1460, 330, 7.3)), (116, s.foot)]
        if f < 116: P = hermite(path, f); fl, fo = [(62, 0), (14, 0), (-34, .05), (4, .45)][f % 4]; return dict(P=P, yaw=-118 + 30 * float(sm(104, 116, f)), pitch=float(np.interp(f, [84, 104, 112, 116], [8, -4, -34, -14])), roll=-8, flap=fl, fold=fo, tuck=1 if f < 106 else 0, spread=.3 if f < 104 else .7)
        k = dict(yaw=-88, head_yaw=0, spread=.25)
        if f < 118: k.update(flap=44, fold=.35, bob=-.04)
        elif f < 120: k.update(flap=16, fold=.8, bob=-.06)
        else: k["head_yaw"] = snap([(0, 0), (128, -30), (130, -44), (142, 14), (144, 30), (160, 0), (178, 10)], f); k["head_pitch"] = snap([(0, 0), (160, -10), (162, -24), (206, -30)], f); k["head_tilt"] = snap([(0, 0), (142, -12), (160, 0), (196, 10), (198, 18)], f); k["tlift"] = snap([(0, 0), (132, 22), (136, 0), (186, 26), (190, 0)], f); k["bob"] = snap([(0, -.02), (124, 0), (160, .02)], f)
        return dict(P=L, **k)

    def __init__(s): s.b = None

    def still(s):
        s.b = bg("bg15", 2016, 1134) if any(os.path.exists(f"{R}/paint/bg15{x}.png") for x in ("", "_f")) else bg("bg01", 2016, 1134) * np.float32([1.35, 1.12, .82]) + np.float32([.08, .05, 0])
        s.l1 = fx.Leaves(46, 51, (0, -500, W, 900), (6, 15), (34, 70), (-16, 10), swirl=70, spiral=.55, centre=(1010, 0)); s.l2 = fx.Leaves(15, 52, (120, -900, 1500, 500), (17, 33), (60, 105), (-34, 6), swirl=120)

    def shoot(s, f):
        if s.b is None: s.still()
        d = f - f % 2; t = d / 24; a = view(s.b, 1008 - 10 * f / s.n, 567 + 34 - 68 * io(0, 230, f), 1.0)
        for sx, sy, v, y0, y1, o, sd in ((900, 90, 12, 560, 860, .42, 3), (600, 60, -8, 640, 900, .32, 9)): m = np.clip(field(sx, sy, 100 + t * v, 0, t * .10, seed=sd) * 1.6 - .42, 0, 1) * sm(y0, y0 + 90, Y) * (1 - sm(y1 - 80, y1, Y)); a = over(a, np.float32([.99, .89, .72]), m * o)
        b1 = beams((1560, -380), 112, 34, 3 + t * .22, 12, reach=2500, soft=13); a = screen(a, np.float32([.80, .62, .34]) * b1[..., None] * .62)
        C, A = s.l1.draw(t, 1.0, (1.1, 1.0, .76)); li = np.clip(.55 + b1 * 1.2, 0, 1.25)[..., None]; a = a * (1 - A[..., None]) + C * A[..., None] * li
        a = screen(a, np.float32([1.0, .88, .58]) * (fx.motes(t, 120, 6, r=(.9, 2.6), drift=(-8, 8)) * np.clip(b1 * 2.4, 0, 1) * .85)[..., None])
        C, A = cel("c15", "bough", (f - f % 3) // 3); C2, A2 = cel("c15", "bird", s.bi(f), "auto") if f >= 84 else (None, None); a = over(a, C, A)
        if A2 is not None: a = over(a, C2, A2)
        C, A = s.l2.draw(t, 1.0, (1.1, 1.0, .76)); a = a * (1 - A[..., None]) + C * A[..., None]; a = screen(a, np.float32([.70, .52, .27]) * b1[..., None] * .16)
        a = finish(a, f, .76, .36, con=1.02); return a * (1 - io(204, 238, f))
