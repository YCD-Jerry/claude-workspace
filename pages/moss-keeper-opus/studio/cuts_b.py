"""Cuts 7-11: the ground shakes, it rises, it looks up, the engines wake."""
import numpy as np, math, cv2, json, os
import film
from film import cut, cel, glow, bg
from comp import *
from cuts_a import Perch, aim_px, hermite, snap, io, poly, wind, finish, X, Y, PRE
import fx

GOLD = dict(sun=(-.80, .24, -.50), key=(1.14, 1.01, .78), sky=(.70, .72, .80), skydir=(-.2, .1, -1), amb=(.53, .57, .69), dark=(.35, .40, .52), rim=(255, 234, 182), rimdir=(.8, -.6, 3.0), moss=.25,
            weight=.78, ink=(36, 30, 38), inklit=(104, 62, 40), inkgreen=(30, 48, 34), leafrnd=.45, leafrim=False, fol=(1.02, 1.0, .95), soft=4.5)
BLUE = (1.10, 1.06, .98)                                                    # the bird's back stays blue in golden light
LAMP = dict(eyes=1.0, lamp=.95, lampat=(0, -.8775, 1.844, 2, -1.62))
SOIL_L, SOIL_D = (.56, .40, .27), (.33, .23, .20)


def rootball(seed=3, r=.62):
    """the piece of ground a hand has lain on for a hundred years"""
    from geo import M, T, tube, SOIL, BARK, nvec, sphere, unit
    g = np.random.default_rng(seed); m = M()
    for i in range(34):
        s = sphere(1.0, SOIL, i, 8, 11); V, sn = s.arr(); k = 1 + nvec(V * 1.0 + g.random(3) * 50, 1.7, 5)[:, :1] * .8; q = r * g.uniform(.20, .40); a_ = g.random() * 6.28; e = r * 1.05 * g.random() ** .5; s.V = [V * k * q * [1, .85, 1]]; s.sn = [unit(V)]; m.join(s, T(math.cos(a_) * e, g.uniform(-.10, .24) * (1.2 - e / r), math.sin(a_) * e * 1.15))
    for i in range(26):
        p = np.array([g.uniform(-1, 1) * r * .9, .12, g.uniform(-1, 1) * r * .9]); n = 9; L = g.uniform(.35, 1.15); d = np.array([g.normal() * .28, 1.0, g.normal() * .28]); u = np.linspace(0, 1, n)[:, None]; P = p + d * L * u + nvec(p + d * u * 2 + i, 1.6, 7) * .20 * u; m.join(tube(P, .028 * (1 - .85 * u[:, 0]), BARK, 20 + i, 5))
    return m


def pts_save(h, name, d):
    if h.k == 0: os.makedirs(f"{R}/cels/{h.c}", exist_ok=True); json.dump(d, open(f"{R}/cels/{h.c}/{name}.json", "w"))


def pts_load(c, name): return json.load(open(f"{R}/cels/{c}/{name}.json"))


def on(f, a, b, up=8, dn=16):
    """strength of a pour that starts at a, stops at b"""
    return float(sm(a, a + up, f) * (1 - sm(b, b + dn, f)))


def firelight(a, lum, A, J, hot, k=4.2):
    """light of the jets on whatever stands near them: three flat steps, whose edges wander and follow the forms"""
    l = np.zeros((H, W), np.float32)
    for x, y, r in J: l += np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (r * k) ** 2)
    l = l * np.clip(1 + 1.3 * (field(210, 160, 60, 20, 0, 3, 41) - .5) + 1.5 * (cv2.GaussianBlur(lum * A, (0, 0), 3) - .36), .25, 2.2)
    l = np.where(l > .66, 1.0, np.where(l > .30, .48, np.where(l > .12, .16, 0))).astype(np.float32); l = cv2.GaussianBlur(l, (0, 0), 1.2)
    return a + np.float32([1.0, .52, .16]) * (l * A * (.12 + lum) * .50 * hot)[..., None]


@cut("c09", 252)
class C09:
    w, h, cam, shift, crop = 1920, 2146, ((-9.4, -11.2, 1.1), (-.35, -.5, 4.75), 35), (.034, 0), (0, 0, 1660, 1960)
    sc = dict(GOLD, **LAMP)
    # pours: part joint, lip from / to in joint space, first and last frame, length px, strength
    POUR = [("head", (-1.7, .5, .95), (-.5, 1.65, .95), 40, 128, 900, .9), ("head", (-1.75, -.4, .92), (-1.2, -1.3, .92), 160, 192, 760, .5), ("shR", (-1.55, -.6, .25), (-.5, -1.35, -.2), 34, 150, 860, 1.0),
            ("shR", (-1.7, .7, .3), (-1.5, -.5, .25), 92, 176, 900, .8), ("shL", (.3, -1.35, -.1), (1.5, -.7, .3), 120, 206, 800, .85), ("faR", (-1.0, -.5, -2.3), (.9, -.6, -2.3), 56, 118, 620, 1.0),
            ("torso", (-1.3, -1.3, .05), (1.2, -1.4, .05), 150, 222, 700, .8), ("torso", (-1.1, -1.65, 2.9), (.9, -1.7, 2.9), 166, 196, 640, .5), ("haR", (-.7, -.2, -.9), (.6, -.3, -1.3), 84, 134, 560, .9)]

    def keys(s):
        from acting import K0, K1, K2, K3, K4, K5, K6
        from stage import spec
        A = spec(K0, pel=(0, 1.08, 1.80), torso=(23, 0, -3), head=(5, 0, -8), lid=.34)
        q = lambda k, **d: spec(k, pel=tuple(np.array(k["pel"]) + d.pop("dp", (0, 0, 0))), **d)
        L = [(0, spec(K0, lid=.62), "io"), (22, A, "io"), (58, K1, "heave"), (72, q(K1, dp=(0, -.03, .04)), "io"), (112, K2, "heave"), (122, q(K2, dp=(0, -.02, -.03)), "io"), (140, K3, "io"), (152, K4, "in"), (160, q(K4, dp=(0, 0, -.16), torso=(20, 0, -2)), "out"),
             (206, K5, "io5"), (228, K6, "io"), (252, q(K6, dp=(0, 0, -.01)), "io")]
        return [(f / 24, k, e) for f, k, e in L]

    def cels(s, h):
        import stage, bl
        st = stage.Stage(fine=1.05, density=1.0, res=(s.w, s.h), pct=125, floor=-1.0); key = s.keys(); st.pose(stage.at(key, 0)); st.settle(20); st.camera(*s.cam, shift=s.shift, crop=s.crop)
        rg = np.random.default_rng(9); lag = {k: v for k, v in dict(head=.14, neck=.08, hand_R=.06, hand_L=.12, hand_Rr=.10, hand_Lr=.16, curl_R=.2, curl_L=.24).items()}
        win = dict(haR=(66, 100), f0=(70, 118), f1=(70, 118), f2=(70, 118), t0=(66, 100), t1=(66, 100), faR=(48, 118), uaR=(60, 130), thR=(40, 128), snR=(36, 136), ftR=(30, 142), pelvis=(96, 176), torso=(110, 188), thL=(70, 176), snL=(110, 200), ftL=(90, 170),
                   haL=(104, 170), faL=(112, 180), uaL=(126, 184), shL=(136, 188), shR=(84, 176), hat=(110, 184), head=(110, 180))
        when = {}
        for o, j, g, n, c in st.rigid:
            if g == "shed": a, b = win.get(n.split("_")[0], win.get(n[:2], (90, 200))); when.setdefault(int(rg.uniform(a, b)), []).append(n)
        cuts = {60: ["v181"], 78: ["v180", "v182"], 104: ["v122", "v124"], 146: ["v141"], 170: ["v161"], 186: ["v101", "v108"], 196: ["v163", "v190", "v192"]}; J = {}
        for f in range(0, s.n):
            t = f / 24; amp = .5 * on(f, 6, 54, 14, 10) + .8 * on(f, 34, 52, 4, 8) + .8 * on(f, 84, 104, 4, 10) + 1.6 * on(f, 151, 155, 1, 10) + .35 * on(f, 170, 200, 10, 10)
            p = stage.at(key, t, lag); p = stage.shake(p, (f - f % 2) / 24, amp); st.pose(p)
            if f in when: st.release(when[f], v=(0, 0, .2))
            if f in cuts: st.cut_vines(cuts[f])
            if f == 86: st.fell(("tree_wood", "tree_crown"), (st.W["torso"] @ np.array([-1.30, 1.55, 3.05, 1]))[:3], (-.86, .42, 0))
            if f == 96: st.release(["tree_roots"], v=(-.5, 1.0, .3))
            for jn, pt, a, b, n, r in (("shR", (-1.1, -.8, .3), 36, 170, .5, (.05, .17)), ("faR", (0, -.6, -2.2), 56, 120, .7, (.05, .2)), ("haR", (0, -.2, -.8), 80, 130, .8, (.06, .24)), ("head", (-.9, .9, 1.1), 44, 200, .35, (.04, .13)), ("torso", (0, -1.2, .2), 130, 220, .5, (.05, .18)),
                                       ("snR", (0, .2, -1.0), 30, 150, .7, (.06, .26)), ("torso", (-1.2, 1.2, 2.9), 84, 140, 1.0, (.06, .28)), ("shL", (1.0, -.8, .2), 130, 210, .5, (.05, .15))):
                if a <= f < b and rg.random() < n: st.crumble(1 + (rg.random() < .4), (st.W[jn] @ np.append(pt, 1))[:3], r, (0, 0, -.3), .7, .42)
            st.step(1 / 24, wind(t, 3.0, (.7, .3, 0)))
            pr = lambda jn, q: bl.proj([(st.W[jn] @ np.append(q, 1))[:3]])[0].round(1).tolist()
            J[f] = dict(pour=[[*pr(jn, a)[:2], *pr(jn, b)[:2], ln, k * on(f, f0, f1), 3.7 * i + 1] for i, (jn, a, b, f0, f1, ln, k) in enumerate(s.POUR)], footR=pr("ftR", (0, -.3, -.7)), footL=pr("ftL", (0, -.3, -.7)), hand=pr("haR", (0, 0, -.8)), knee=pr("snR", (0, 0, 0)), head=pr("head", (0, -.6, .5)), lamp=pr("torso", (0, -1.6, 1.84)))
            if f % 2 == 0: h.draw(st, "robot", f // 2, s.sc)
        pts_save(h, "pts", J)

    def __init__(s): s.J = None

    def still(s):
        s.J = pts_load("c09", "pts"); b = s.b = bg("bg09t", s.w, s.h); k = 1920 / 1088; g = np.mgrid[0:s.h, 0:s.w].astype(np.float32); s.Y, s.X = g
        P = lambda *q: poly([(x * k, y * k) for x, y in q], 1.0, s.w, s.h)
        s.m = np.clip(P((0, 0), (302, 0), (270, 140), (262, 330), (246, 520), (222, 720), (232, 860), (268, 960), (300, 985), (0, 1216)) + P((822, 0), (1088, 0), (1088, 1216), (760, 1216), (770, 985), (852, 950), (896, 860), (900, 700), (884, 520), (846, 270)), 0, 1)
        n1, n2 = (field(13, 13, 0, 0, q, 2, 60 + q, s.w, s.h) - .5 for q in (0, 7)); s.m = cv2.remap(s.m, s.X + n1 * 22, s.Y + n2 * 22, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)      # mossy bark, not a cut
        s.g = grassline([0, 480, 620, 800, 960, 1120, 1300, 1480, 1700, 1920], [1740, 1712, 1742, 1770, 1792, 1764, 1752, 1722, 1700, 1690], seed=7, blade=40, thick=3.6, dens=1.2, w=s.w, h=s.h); s.low = np.concatenate([b[44:], b[-1:].repeat(44, 0)])
        # dust, simulated once
        D, F = fx.Plume(3), fx.Plume(8); E = [fx.Soil(20 + i) for i in range(2)]; s.dust = []; s.earth = []
        for f in range(s.n):
            q = s.J[str(f)]; t = f / 24
            for a, b_, key, n, vy, r in ((26, 112, "knee", 1.4, -26, (34, 82)), (70, 116, "hand", 1.4, -40, (34, 78)), (118, 134, "footR", 1.2, -30, (34, 76))):
                if a <= f < b_ and (f * 7) % 10 < n * 7: D.emit(1 + (f % 3 == 0), q[key][0], min(q[key][1] + 40, 1800), -10, vy, r, (1.4, 2.8), 100, 18, 2.0, 1.0, 8, .12, t, .8, flat=(.55, .85))
            if 152 <= f < 163:                                          # the foot comes down: a low bank rolls away from it to both sides, out from behind the grass
                x = q["footR"][0]; k = 1 - (f - 152) / 13
                for d in (-1, 1): F.emit(4, x + d * 130, 1810, d * 1050 * k, -26 * k, (62, 128), (1.0, 2.1), 120, 9, 2.2, 2.2, 12, .08, t, .55, flat=(.48, .76)); F.emit(2, x + d * 60, 1800, d * 300 * k, -190 * k, (60, 120), (.9, 1.8), 90, 12, 1.9, 2.4, 16, .08, t, .5, flat=(.62, .88))
            if 126 <= f < 133: D.emit(4, 400, 1740, 60, -110 * (1 - (f - 126) / 9), (54, 118), (1.5, 2.8), 130, 26, 2.0, 1.3, 12, .12, t, .7, flat=(.6, .9))      # the old tree goes down behind it
            for x0, y0, x1, y1, ln, k, ph in q["pour"]:
                if k > .03: E[0].emit(64 * k * abs(x1 - x0) / 220 + 10 * k, (x0, y0), (x1, y1), (0, 40), (.9, 5.4), t, 5, ph, .42 * k)
            E[0].step(1 / 24, 6, 1790); D.step(1 / 24, 5); F.step(1 / 24, 5); s.dust.append((D.draw(t), F.draw(t))); s.earth.append((E[0].G.astype(np.float32).copy(), E[0].d.draw(t)))
        s.lv = fx.Leaves(64, 4, (100, -900, 1800, 1500), (9, 24), (70, 150), (-50, 30), swirl=70); s.lt = fx.Leaves(90, 6, (150, 300, 900, 900), (10, 26), (110, 240), (-90, 60), swirl=60)
        s.bm = None

    def y0(s, f): return 792 - 640 * float(.15 * sm(30, 70, f) + .09 * sm(84, 124, f) - .17 * sm(128, 151, f) + .93 * sm(160, 226, f))

    def shoot(s, f):
        if s.J is None: s.still()
        i = f // 2; d = f - f % 2; t = d / 24; q = s.J[str(d)]; w, h = s.w, s.h; a = s.b
        tone = [(.98, .88, .70), (.88, .77, .63), (.72, .63, .57), (.58, .51, .52)]
        Db, Df = s.dust[d]; C, A = fx.smoke(Db, [tuple(v * .90 for v in q_) for q_ in tone], w=w, h=h, soft=3.0, calm=.75); k = 1 - s.m; q_ = (.84 * k)[..., None]; a = a * (1 - A[..., None] * q_) + C * q_
        C, A = cel("c09", "robot", i, "auto", w, h)
        # air between us and it, warm toward the gap in the leaves
        hz = np.clip(.03 + .20 * sm(1350, 1820, s.Y) + (field(560, 200, t * 14, 0, t * .15, seed=4, w=w, h=h) - .5) * .20, 0, .6)[..., None]; air = np.float32([.80, .71, .52]) * (1 - .22 * sm(900, 1700, s.Y))[..., None]
        a = over(a, C * (1 - hz) + air * hz, A * k)
        G, pf = s.earth[d]
        if len(G): C, Ap = fx.soil(G, pf, ((.33, .23, .19), (.52, .37, .26), (.82, .62, .39)), ((.90, .76, .55), (.78, .64, .48), (.62, .51, .43), (.52, .43, .39)), .40, w, h); a = a * (1 - (Ap * k)[..., None]) + C * k[..., None]
        g = cv2.resize(glow("c09", "robot", i, "auto", w, h), (w // 4, h // 4), interpolation=cv2.INTER_AREA); g = cv2.GaussianBlur(g, (0, 0), 4) * .5 + cv2.GaussianBlur(g, (0, 0), 14) * .9; a = screen(a, np.float32([.95, .55, .20]) * (np.clip(cv2.resize(g, (w, h)), 0, 1) * k)[..., None])
        if Df: C, A = fx.smoke(Df, tone, w=w, h=h, soft=2.6, calm=.75); o = .92 * (1 - float(sm(172, 198, d))); a = a * (1 - A[..., None] * o) + C * o
        a = over(a, s.low, s.g)
        if s.bm is None or s.bk != d // 6: s.bk = d // 6; s.bm = beams((1560, -260), 118, 30, 2 + d / 24 * .25, 8, reach=2700, w=w, h=h, soft=16)
        a = screen(a, np.float32([.62, .47, .25]) * s.bm[..., None] * .42)
        for L, o in ((s.lv, 1.0), (s.lt, float(sm(88, 104, f)) * (1 - float(sm(190, 230, f))))):
            if o > 0: C, A = L.draw(t + 2, 1.0, (1.05, .98, .80), w=w, h=h, wrap=True); a = a * (1 - A[..., None] * o) + C * A[..., None] * o
        y = s.y0(f); sh = np.zeros(2); e = .35 * on(f, 6, 56, 14, 10) + .5 * on(f, 84, 104, 4, 12) + 2.2 * on(f, 151, 153, 1, 14) + .7 * on(f, 126, 130, 2, 14)
        if e > .01: r = np.random.default_rng(d); sh = r.normal(size=2) * e * np.array([2.0, 5.0])
        a = view(a, 960 + sh[0], y + 540 + sh[1], 1.012)
        return finish(a, f, .74, .34, con=1.02)


SHED = ("v181", "v180", "v182", "v122", "v124", "v141", "v161", "v101", "v108", "v163", "v190", "v192")       # vines gone after the rise


def after(res=(W, H), pct=150, fine=.9, **k):
    """the robot as the rise left it: only the plants that hold on"""
    import stage
    st = stage.Stage(fine=fine, res=res, pct=pct, keep=("stay",), trees=False, **k); st.vines = [v for v in st.vines if v.name not in SHED or st._hide(v)]; return st


# birds ------------------------------------------------------------------------------------
@cut("c07", 108)
class C07:
    cam, NP = ((0, 0, 0), (0, 10, 0), 42), 6
    sc = dict(GOLD, sun=(-.75, .35, -.35), key=(1.12, 1.03, .88), weight=.42, rim=None, soft=1.0, wander=.05, moss=0, wear=0)
    crowd = 1.6
    SPOT = [(330, 640, 15, 34), (1500, 590, 19, 34), (900, 610, 26, 28), (640, 470, 44, 36), (1240, 500, 40, 28), (1560, 900, 10, 12)]      # treetop px, distance, birds

    def flock(s):
        g = np.random.default_rng(12); B = []
        for q, (x, y, z, n) in enumerate(s.SPOT):
            U = []
            for i in range(n): C = g.normal(size=(24, 2)); U.append(C[0] if not U else C[np.argmax([min(np.hypot(*(c - u)) for u in U) for c in C])])      # room for every bird
            for u in U:
                # they leave the crown like a fan opening, so the paths do not cross
                zz = z * g.uniform(.86, 1.25); k = 12 / zz; f0 = 34 + [0, 5, 9, 12, 15, 3][q] + g.gamma(2.0, 3.6); an = math.radians([-98, -112, -104, -100, -110, -120][q] + 19 * u[0] + g.normal() * 6); v = g.uniform(330, 640) * k * 1.15
                B.append(dict(p=np.array([x + u[0] * 150 * k, y + u[1] * 44 * k]), v=np.array([math.cos(an), math.sin(an)]) * v, z=zz, f0=f0, ph=g.integers(0, 6), turn=-.55 + .16 * u[1] + g.normal() * .05, sp=g.uniform(.85, 1.2), al=g.random() * 9, s=g.uniform(.9, 1.15), c=k))
        # two birds that would melt into one shape: the one that hides more stays home
        Q = np.full((37, len(B), 2), np.nan); r = np.array([2240 / b["z"] * .46 * b["s"] * .62 for b in B])
        for f in range(0, 74, 2):
            for i, b in enumerate(B):
                q = s.at(b, 34 + f)
                if q and -80 < q[0][0] < W + 80 and -80 < q[0][1] < H + 80: Q[f // 2, i] = q[0]
        with np.errstate(invalid="ignore"): d = np.linalg.norm(Q[:, :, None] - Q[:, None], axis=-1)
        lo, hi = np.minimum(r[:, None], r[None]), np.maximum(r[:, None], r[None]); o = np.nan_to_num(np.clip((lo + hi) * .80 - d, 0, None) / lo) * np.clip((lo / hi - .40) * 3, 0, 1) * np.clip((hi - 16) / 26, 0, 1)
        for i in range(len(B)): o[:, i, i] = 0
        o[:6] *= .3; keep = np.ones(len(B), bool)                                  # while they burst out of the crown they may crowd
        while True:
            v = (o * keep[:, None] * keep[None]).max(2).sum(0)
            if v.max() < s.crowd or keep.sum() < 90: break
            keep[int(v.argmax())] = False
        return [b for b, k in zip(B, keep) if k]

    def at(s, b, f):
        """position and heading of one bird, px; None before it leaves"""
        t = (f - b["f0"]) / 24
        if t <= 0: return None
        # a burst upward, then the whole flock leans left with the wind it makes
        d = b["v"]; k = b["c"]; a = b["turn"] * min(t, 2.2) * .75; e = (1 - math.exp(-1.5 * t)) / 1.5; ca, sa = math.cos(a), math.sin(a); v = np.array([d[0] * ca - d[1] * sa, d[0] * sa + d[1] * ca])
        p = b["p"] + d * e * .55 + v * t * .52 + np.array([-60 * k * t * t, 26 * math.sin(t * 5 + b["al"]) * k]); return p, v

    def cels(s, h):
        import bl, bird, cel
        bl.reset(); Ph = [(58, -4), (26, 26), (-8, 24), (-34, 4), (-20, -46), (22, -58)]; M_ = [bl.add("b", bird.dove(a, o), 90) for a, o in Ph]
        for m in M_: m.hide_render = True
        B = s.flock(); I = [[bl.instance(m, index=100 + i) for m in M_] for i in range(len(B))]; bl.camera(*s.cam, res=(W, H), pct=150); bl.sun(s.sc["sun"]); fx_ = W * s.cam[2] / 36
        from geo import T
        import os as _o
        for f in range(34, s.n, 2):
            i = f // 2
            if not h.mine("birds", i): continue
            for b, o in zip(B, I):
                for m in o: m.hide_render = True
                r = s.at(b, f)
                if r is None: continue
                p, v = r; m = o[(i + b["ph"]) % 6]; m.hide_render = False; z = b["z"]; x, y = (p[0] - W / 2) / fx_ * z, -(p[1] - H / 2) / fx_ * z; hd = math.degrees(math.atan2(v[0], abs(v[1]) * .55 + 60)); up = math.degrees(math.atan2(-v[1], abs(v[0]) + 80))      # beak is -Y
                m.W = T(x, z, y, rx=-min(48, up * .62), rz=180 - hd, ry=hd * .25, s=.46 * b["s"])
            d = bl.render(); C, A, _ = cel.cel(d, dict(s.sc, zthr=.006, crease=-1), 1.5, i); z_ = cv2.erode(np.where(d["z"] > 1e6, 99, d["z"]).astype(np.float32), np.ones((5, 5), np.uint8)); q_ = (.62 * sm(17, 60, z_))[..., None]; C = C * (1 - q_) + np.float32([232, 214, 196]) * q_; c, a = cel.down(C, A, (W, H)); _o.makedirs(f"{R}/cels/c07", exist_ok=True); cv2.imwrite(film.cpath("c07", "birds", i) + ".png", np.dstack([c[..., ::-1], a * 255]).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2]); print("c07 birds", i, flush=True)

    def shoot(s, f):
        d = f - f % 2; t = d / 24; b = bg("bg07", 2016, 1134); k = float(sm(6, 22, f)) * (1 - .45 * float(sm(60, 108, f)))
        # leaves shiver: a boiling warp on the near trees only
        n1, n2 = (field(34, 30, 0, 0, d * .9 + q, 2, 30 + q, 2016, 1134) - .5 for q in (0, 7)); g = cv2.resize(sm(560, 760, Y), (2016, 1134)); mx, my = np.meshgrid(np.arange(2016, dtype=np.float32), np.arange(1134, dtype=np.float32))
        a = cv2.remap(b, mx + n1 * 15 * k * g, my + n2 * 11 * k * g, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        r = np.random.default_rng(d); sh = r.normal(size=2) * 2.6 * k; a = view(a, 1008 + sh[0] + 10 * math.sin(t), 567 + sh[1] + 18 - 26 * float(sm(30, 108, f)), 1.0)
        m = np.clip(field(640, 90, t * 26, 0, t * .3, seed=3) * 1.7 - .55, 0, 1) * sm(330, 430, Y) * (1 - sm(560, 690, Y)); a = over(a, np.float32([.95, .84, .72]), m * .45)
        if f >= 36:
            # leaves shaken loose
            if not hasattr(s, "lv"): s.lv = [fx.Leaves(26, 40 + i, (x - 190, y - 40, x + 190, y + 60), (6, 13), (-110, 40), (-120, 90), swirl=46) for i, (x, y, z, n) in enumerate(s.SPOT[:3])]
            C, A = cel("c07", "birds", d // 2); a = over(a, C, A); u = (d - 36) / 24
            for L in s.lv: C, A = L.draw(u * 1.25, 1.0, (.98, .96, .84)); q = float(sm(0, .2, u)); a = a * (1 - A[..., None] * q) + C * A[..., None] * q
        return finish(a, f, .74, .30, con=1.02)


# the hand ----------------------------------------------------------------------------------
@cut("c08", 96)
class C08:
    cam = ((-7.6, -9.4, 1.0), (-2.60, -2.35, 1.30), 62)
    sc = dict(GOLD, sun=(-.72, .55, -.42), weight=1.0, moss=.16, leafrnd=.45, **LAMP)

    def key(s):
        from acting import K0
        from stage import spec
        g = spec(K0, curl_R=(16, 34, 34), thumb_R=(16, 34, 24), hand_R=(-2.62, -1.74, .47), torso=(21.5, 0, -3)); u = spec(g, curl_R=(26, 46, 46), thumb_R=(26, 28, 34), hand_R=(-2.62, -1.80, .56), hand_Rr=(-82, 0, 12), torso=(23, 0, -3), pel=(0, 1.02, 1.95))
        l = spec(u, hand_R=(-2.74, -1.95, 1.72), hand_Rr=(-62, 0, 14), curl_R=(20, 34, 32), torso=(24, 0, -3), pel=(0, .82, 2.25)); return [(f / 24, k, e) for f, k, e in ((0, K0, "io"), (10, K0, "io"), (26, g, "io"), (44, u, "io"), (50, u, "io"), (84, l, "heave"), (96, spec(l, hand_R=(-2.74, -1.96, 1.80)), "io"))]

    def cels(s, h):
        import stage, bl, robot
        fl = stage.flora([(-2.6, -2.6, 2.0, .42), (-1.0, -3.4, 1.6, .5), (1.3, -2.2, 1.5, .5), (-4.6, -3.9, 1.7, .42), (-5.6, -2.0, 1.7, .42), (-4.4, -5.6, 1.4, .34), (-7.2, -3.6, 1.6, .4), (-6.4, -5.2, 1.3, .34), (-7.6, -.6, 1.8, .36)], 3, fs=.72); tf = stage.turf(-13, -9, 7, 9, hills=((-2.62, -2.2, .9, .10),))
        st = stage.Stage(fl.join(tf), fine=.75, trees=False, floor=-.35, only=("thR", "snR", "ftR", "faR", "haR", "uaR", "torso", "snL", "ftL", "thL", "haL", "faL", "pelvis") + tuple(f"f{i}{j}{k}" for i in range(3) for j in "abc" for k in "LR"))
        key = s.key(); st.pose(stage.at(key, 0)); st.settle(20); st.camera(*s.cam); rg = np.random.default_rng(8); lag = dict(curl_R=.05); J = {}; from geo import T; rb = st.add("rootball", rootball())
        sh = {}
        for n in st.shed("haR") + [x for x in st.shed("f") if x[3:4] == "R" or "R_" in x]: sh.setdefault(int(rg.uniform(46, 74)), []).append(n)
        for f in range(s.n):
            t = f / 24; amp = .25 * on(f, 8, 24, 8, 10) + .9 * on(f, 30, 50, 10, 8) + .5 * on(f, 52, 80, 2, 16); p = stage.shake(stage.at(key, t, lag), (f - f % 2) / 24, amp, 0, ("torso", "hand_R")); st.pose(p)
            if f in sh: st.release(sh[f], v=(0, 0, .3))
            bl.place(rb, st.W["haR"] @ T(0, .52, -.80, rz=4 * math.sin(t * 5) * on(f, 52, 90, 4, 6)))
            H_ = lambda q: (st.W["haR"] @ np.append(q, 1))[:3]
            if 50 <= f < 84 and rg.random() < .9: st.crumble(2 + (f < 62), H_((rg.uniform(-.7, .7), .75, rg.uniform(-1.3, -.3))), (.04, .17) if f > 56 else (.05, .24), (0, 0, 1.1 if f < 56 else -.1), .8, .22)
            st.sway(t, .05, blast=((-2.6, -2.3), .16 * on(f, 48, 60, 4, 14))); st.step(1 / 24, wind(t, 3.0, (.8, .3, 0)))
            pr = lambda q: bl.proj([q])[0].round(1).tolist(); J[f] = dict(palm=[pr(H_((-.70, .95, -.55))), pr(H_((.65, .95, -1.0)))], tips=[pr((st.W[f"f{i}cR"] @ [0, -.1, -.3, 1])[:3]) for i in range(3)], base=pr((-2.6, -2.3, .05)))
            if f % 2 == 0: h.draw(st, "hand", f // 2, s.sc)
        pts_save(h, "pts", J)

    def still(s):
        s.J = pts_load("c08", "pts"); D, E = fx.Plume(4), fx.Soil(6); s.fr = []
        for f in range(s.n):
            q = s.J[str(f)]; t = f / 24; (ax, ay, _), (bx, by, _) = q["palm"]
            if 49 <= f < 92:
                k = on(f, 50, 74, 3, 18); E.emit(330 * k * E.r.uniform(.45, 1.5), (ax, ay), (bx, by), (0, 170), (.8, 7.5), t, 7, 1.0, 0, (-14, 64))      # uneven, so it never falls in rows
                for x, y, _ in q["tips"]: E.emit(20 * k, (x - 26, y), (x + 26, y), (0, 120), (.8, 4), t, 2, 2.0, 0, (-6, 40))
            # the grip breaks: dust rolls out low to both sides behind the front grass, and thins as it goes
            if 50 <= f < 60:
                k = 1 - (f - 50) / 11; bx_, by_ = q["base"][:2]
                for sg in (-1, 1):
                    D.emit(3, bx_ + sg * 90, by_ + 62, sg * 760 * k, -34 * k, (44, 92), (.8, 1.7), 90, 8, 2.3, 2.7, 10, .10, t, .5, flat=(.50, .78)); D.emit(2, bx_ + sg * 40, by_ + 50, sg * 210 * k, -190 * k, (50, 96), (.7, 1.5), 60, 10, 1.9, 2.8, 16, .10, t, .5, flat=(.66, .9))
            E.step(1 / 24, 4, q["base"][1] + 60); D.step(1 / 24, 4); s.fr.append((D.draw(t), E.G.astype(np.float32).copy(), E.d.draw(t)))
        s.back = 1 - grassline([0, 300, 700, 1050, 1400, 1700, 1920], [1034, 1046, 1052, 1048, 1040, 1026, 1012], seed=5, blade=46, thick=4.2, dens=1.2)

    def __init__(s): s.J = None

    def shoot(s, f):
        if s.J is None: s.still()
        d = f - f % 2; t = d / 24; b = bg("bg02", 2016, 1134); a = cv2.GaussianBlur(view(b, 1008 + 8 * t, 560, 1.0), (0, 0), 1.6); a = a * np.float32([1.10, .98, .80]) + np.float32([.05, .03, .0]); a = screen(a, np.float32([.60, .43, .20]) * (np.exp(-((X - 1650) / 700) ** 2 - ((Y - 200) / 420) ** 2) * .75)[..., None])
        m = np.clip(field(700, 130, t * 30, 0, t * .16, seed=4) * 1.6 - .5, 0, 1) * sm(200, 420, Y) * (1 - sm(560, 720, Y)); a = over(a, np.float32([.92, .80, .62]), m * .4)
        C, A = cel("c08", "hand", d // 2); a = over(a, C, A); P, G, V = s.fr[d]
        tone = [(1.0, .92, .74), (.93, .82, .66), (.79, .69, .60), (.66, .58, .56)]; C, A = fx.smoke(P, tone, soft=2.4, calm=.7); o = .90 * (1 - float(sm(66, 82, d)))      # it settles
        if o > 0 and P: a = a * (1 - (A * s.back)[..., None] * o) + C * (s.back[..., None] * o)
        if len(G): C, A = fx.soil(G, V, ((.33, .23, .19), (.52, .37, .26), (.82, .62, .39)), tone, .45); a = a * (1 - A[..., None]) + C
        a = screen(a, np.float32([.60, .44, .22]) * beams((2300, -500), 142, 26, 3 + t * .3, 5, reach=3200, soft=14)[..., None] * .34)
        e = .8 * on(f, 8, 24, 8, 10) + 1.5 * on(f, 30, 50, 10, 6) + 2.8 * on(f, 50, 54, 1, 12); sh = np.random.default_rng(d).normal(size=2) * e * np.array([1.6, 3.0]); z = 1.012 + .03 * io(0, 96, f); a = view(a, 960 + sh[0], 540 + sh[1] - 6 * io(50, 96, f), z)
        return finish(a, f, .72, .32, con=1.03)


# looking up ---------------------------------------------------------------------------------
@cut("c10", 144)
class C10:
    cam = ((-6.6, -8.4, 6.5), (-.10, -1.5, 9.30), 58)
    sc = dict(GOLD, sun=(-.60, .60, -.46), weight=.95, moss=.05, eyes=1.0)

    def key(s):
        from acting import K6
        from stage import spec
        a = spec(K6, head=(12, 0, -6), neck=(5, 0, 0), torso=(5, 0, 0), lid=.46, brow=0, lx=-.05, ly=-.15); b = spec(a, lid=.62, lx=-.30, ly=-.05, brow=5); m = spec(b, head=(4, 0, -2), neck=(2, 0, 0), lx=.05, ly=.20, lid=.66)
        u = spec(m, head=(-25, 0, 6), neck=(-9, 0, 0), torso=(0, 0, 0), lx=.16, ly=.26, lid=.84, brow=8); v = spec(u, head=(-23, 0, 6), neck=(-8, 0, 0)); w = spec(v, lid=1.0, brow=11, lx=.14, ly=.22)
        return [(f / 24, k, e) for f, k, e in ((0, a, "io"), (16, a, "io"), (22, b, "out"), (32, b, "io"), (44, m, "io"), (88, u, "slip"), (96, v, "io"), (104, v, "io"), (112, w, "out"), (144, spec(w, head=(-23.6, 0, 6)), "io"))]

    def path(s, f):
        """the bird leads the way: up past the face and out through the leaves"""
        c = s.cam; return hermite([(12, aim_px(c, -90, 820, 7.6)), (22, aim_px(c, 330, 640, 7.4)), (31, aim_px(c, 760, 560, 7.6)), (40, aim_px(c, 1130, 470, 8.2)), (50, aim_px(c, 1370, 330, 9.6)), (62, aim_px(c, 1530, 170, 12.5)), (74, aim_px(c, 1640, 40, 17.0)), (84, aim_px(c, 1700, -70, 22.0))], f)

    def cels(s, h):
        import stage, bl
        st = after(fine=.8); key = s.key(); st.pose(stage.at(key, 0)); st.settle(24); st.camera(*s.cam); J = {}; rg = np.random.default_rng(5)
        for f in range(s.n):
            t = f / 24; q = stage.at(key, t, dict(neck=-.08, hat=.1)); amp = .16 * on(f, 44, 86, 10, 10); p = stage.shake(q, (f - f % 2) / 24, amp, 0, ("head", "neck")); st.pose(p); st.step(1 / 24, wind(t, 3.0, (.9, .4, 0)))
            if 46 <= f < 92 and rg.random() < .30: a = rg.uniform(.2, 2.6); st.crumble(1, (st.W["head"] @ [-1.7 * math.sin(a), 1.7 * math.cos(a), .95, 1])[:3], (.03, .10), (0, 0, 0), .3, .1)
            # lowest stretch of the brim, where loose earth runs off
            an = np.linspace(-math.pi, math.pi, 49); B = np.stack([1.80 * np.cos(an), 1.80 * np.sin(an), np.full(49, .90), np.ones(49)], 1) @ st.W["head"].T; o = np.argsort(B[:, 2])[:14]; k = np.linalg.norm(B[:, :3] - np.array(s.cam[0]), axis=1); P = bl.proj(B[:, :3]); i0 = min(o, key=lambda i: P[i, 0]); i1 = max(o, key=lambda i: P[i, 0])
            J[f] = dict(brim=[*P[i0, :2].round(1).tolist(), *P[i1, :2].round(1).tolist()], head=bl.proj([(st.W["head"] @ [0, -.7, .6, 1])[:3]])[0].round(1).tolist())
            if f % 2 == 0: h.draw(st, "robot", f // 2, dict(s.sc, look=(q["lx"], q["ly"])))
        pts_save(h, "pts", J); b = Perch(st, h, "c10", *s.cam); st.solo(True)
        from bird import BEAT
        for f in range(12, 84):
            P, Q = s.path(f), s.path(f + 1); d = Q - P; yaw = math.degrees(math.atan2(d[0], -d[1])); fl, fo = BEAT[f % 4] if not 33 <= f < 38 else (0, 1)
            b.draw(f, P, yaw=yaw, pitch=-math.degrees(math.atan2(d[2], np.hypot(d[0], d[1]))) * .8 + 6, roll=-12, scene=dict(s.sc, key=BLUE), flap=fl, fold=fo, tuck=1, spread=.4)

    def still(s):
        s.J = pts_load("c10", "pts"); E = fx.Soil(9); s.fr = []
        for f in range(s.n):
            x0, y0, x1, y1 = s.J[str(f)]["brim"]; t = f / 24; k = on(f, 46, 80, 8, 18); E.emit(46 * k, (x0, y0), (x1, y1), (0, 30), (.9, 5.5), t, 6, .5, .3 * k); E.step(1 / 24, 4, 1160); s.fr.append((E.G.astype(np.float32).copy(), E.d.draw(t)))
        s.lv = fx.Leaves(46, 14, (0, -300, W, H), (10, 24), (60, 130), (-60, 10), swirl=70)

    def __init__(s): s.J = None

    def shoot(s, f):
        if s.J is None: s.still()
        d = f - f % 2; t = d / 24; w = io(40, 112, f); b = bg("bg10", 2112, 1188); a = cv2.GaussianBlur(view(b, 1056 - 20 * w, 640 - 62 * w, 1.0), (0, 0), 2.4); a = screen(a, np.float32([.62, .47, .22]) * (np.exp(-((X - 1560) / 640) ** 2 - ((Y - 150) / 430) ** 2) * (.25 + .55 * w))[..., None])
        bm = beams((1900, -420), 128, 30, 2 + t * .3, 9, reach=2900, soft=15); a = screen(a, np.float32([.62, .46, .23]) * bm[..., None] * (.25 + .30 * w)); C, A = cel("c10", "robot", d // 2); G, V = s.fr[d]
        a = over(a, C, A)
        if len(G): C, Q = fx.soil(G, V, ((.36, .25, .20), (.55, .39, .27), (.86, .66, .42)), ((.93, .80, .60), (.80, .67, .52), (.64, .54, .46), (.54, .45, .41)), .42); a = a * (1 - Q[..., None]) + C
        g = cv2.resize(glow("c10", "robot", d // 2), (W // 4, H // 4), interpolation=cv2.INTER_AREA); g = cv2.GaussianBlur(g, (0, 0), 6) * .5 + cv2.GaussianBlur(g, (0, 0), 24) * .7; a = screen(a, np.float32([.95, .56, .20]) * np.clip(cv2.resize(g, (W, H)), 0, 1)[..., None])
        if 12 <= f < 84: C, A = cel("c10", "bird", f, "auto"); a = over(a, C, A)
        C, A = s.lv.draw(t, 1.0, (1.05, .98, .80), wrap=True); a = a * (1 - A[..., None]) + C * A[..., None]
        a = screen(a, np.float32([.60, .45, .23]) * bm[..., None] * (.10 + .26 * w)); a = screen(a, np.float32([1.0, .86, .56]) * (fx.motes(t, 80, 6, r=(1.0, 2.8), drift=(-10, 7)) * np.clip(bm * 2, 0, 1) * .8 * w)[..., None])
        z = 1 + .05 * io(20, 150, f); a = view(a, 960 + 14 * (z - 1) / .05, 540 - 16 * (z - 1) / .05, z)
        return finish(a, f, .74, .36, con=1.03)


# ignition ----------------------------------------------------------------------------------
@cut("c11", 96)
class C11:
    cam = ((-10.6, 6.2, 5.6), (-.85, .15, 7.35), 50)
    sc = dict(GOLD, sun=(-.70, .20, -.62), weight=.9, moss=.2, rim=(255, 228, 170), rimdir=(.7, -.7, 3.0))
    TONE = [(1.0, .94, .79), (.97, .84, .69), (.82, .72, .69), (.64, .57, .64)]          # the same smoke as in the next shots, a little warmer from the fire

    def power(s, f): k = [(0, 0), (39, 0), (40, .40), (42, .30), (45, .06), (47, 0), (54, 0), (55, .55), (57, .42), (60, .10), (63, .02), (66, 0), (67, .25), (68, 1.0), (70, 1.45), (75, 1.05), (96, 1.18)]; return float(np.interp(f, [q[0] for q in k], [q[1] for q in k]))

    def key(s):
        from acting import K6
        from stage import spec
        a = spec(K6, head=(-20, 0, 5), neck=(-7, 0, 0), torso=(1, 0, 0), bells=(0, 0), lid=.95, hand_R=(-3.7, -1.1, 2.75), hand_L=(3.7, -1.1, 2.75), hand_Rr=(-4, 0, 16)); b = spec(a, bells=(26, 16)); c = spec(b, bells=(24, 13)); r = spec(c, bells=(31, 24), torso=(-3, 0, 0), pel=(0, -1.0, 4.36)); q = spec(c, bells=(27, 18), torso=(4, 0, 0), pel=(0, -1.0, 4.18))
        return [(f / 24, k, e) for f, k, e in ((0, a, "io"), (6, a, "io"), (30, b, "slip"), (36, c, "io"), (66, c, "io"), (70, r, "out"), (80, q, "io"), (96, spec(q, pel=(0, -1.0, 4.14)), "io"))]

    def cels(s, h):
        import stage, bl
        st = after(fine=1.0); key = s.key(); st.pose(stage.at(key, 0)); st.settle(24); st.camera(*s.cam); J = {}; rg = np.random.default_rng(3); BS = 1.0824; ids = [st.obj("beL").pass_index, st.obj("beR").pass_index]
        z_, r_ = np.array([(-1.92, .90), (-1.70, .83), (-1.60, .84), (-1.46, .82), (-1.42, .76), (-1.25, .68), (-.9, .64), (-.42, .61), (-.26, .57), (-.08, .46), (0, .26)]).T * BS; bl._S["hollow"] = {i: (z_, r_) for i in ids}      # the back makes room for the bells
        for f in range(s.n):
            t = f / 24; pw = s.power(f - f % 2); p = stage.shake(stage.at(key, t), (f - f % 2) / 24, .25 * on(f, 6, 32, 4, 6) + .9 * pw * (f > 66) + .5 * pw, 0, ("torso", "head", "bells") if 0 else ("torso", "head")); st.pose(p)
            st.step(1 / 24, wind(t, 3.0, (.7, .3, 0)) + np.array([-3.5, 6.0, 3.0]) * pw * (f > 66) * (1 + .5 * math.sin(f * 1.9)))
            if 8 <= f < 34 and rg.random() < .5: q = rg.choice(["L", "R"]); st.crumble(1, (st.W["be" + q] @ [rg.uniform(-.7, .7), rg.uniform(-.7, .7), -1.7, 1])[:3], (.03, .10), (0, 0, 0), .3, .1)
            J[f] = {q: [bl.proj([(st.W["be" + q] @ [0, 0, z * BS, 1])[:3]])[0].round(1).tolist() for z in (-1.1, -1.70, -4.2)] + [float(np.linalg.norm(bl.proj([(st.W["be" + q] @ [0, 0, -1.7 * BS, 1])[:3]])[0, :2] - bl.proj([(st.W["be" + q] @ [0, 0, -1.7 * BS, 1])[:3] + np.array([0, 0, .8 * BS])])[0, :2]))] for q in "LR"}
            if f % 2 == 0: h.draw(st, "robot", f // 2, dict(s.sc, engine=(pw, ids)))
        pts_save(h, "pts", J)

    def still(s):
        s.J = pts_load("c11", "pts"); D, S_ = fx.Plume(4), dict(L=fx.Plume(9), R=fx.Plume(12)); s.fr = []; g = np.random.default_rng(2)
        for f in range(s.n):
            q = s.J[str(f)]; t = f / 24; pw = s.power(f)
            for w in "LR":
                a, m, e, r = q[w]; dx, dy = e[0] - m[0], e[1] - m[1]; n = math.hypot(dx, dy); dx, dy = dx / n, dy / n
                b = next((f - k0 for k0 in (44, 58) if 0 <= f - k0 < 8), None)              # as each cough of fire dies, soot rolls out of the mouth after it
                if b is not None: k = 1 - b / 9; S_[w].emit(3 if f < 54 else 2, m[0] - dx * r * .05, m[1] - dy * r * .05, dx * 560 * k, dy * 560 * k, (.26 * r, .46 * r), (.42, .80), r * .24, r * .09, 1.9, 2.4, 60, .06, t, .35)
                if f >= 68: D.emit(3, m[0] + dx * 640, 1200, g.normal() * 420 - 60, -120, (60, 120), (1.4, 2.6), 90, 30, 1.9, 1.5, 70, .30, t, .5)
            if f >= 68:                                                                      # one rolling bank, all along the lower edge
                for i in range(7): D.emit(1, ((f * .618 + i / 7) % 1) * (W + 300) - 150, 1215, g.normal() * 90, -150 - 210 * g.random(), (80, 160), (1.6, 2.8), 50, 20, 1.8, 1.15, 60, .30, t, .3)
            D.step(1 / 24, -60); [v.step(1 / 24, -30) for v in S_.values()]; s.fr.append((D.draw(t), {w: v.draw(t) for w, v in S_.items()}))
        s.lv = fx.Leaves(70, 24, (0, -100, W, H + 100), (9, 24), (50, 120), (-50, 20), swirl=60); s.lb = fx.Leaves(54, 25, (300, 560, 1500, 1200), (9, 24), (-760, -160), (-1500, 900), swirl=80)

    def __init__(s): s.J = None

    def shoot(s, f):
        if s.J is None: s.still()
        d = f - f % 2; t = d / 24; q = s.J[str(d)]; pw = s.power(d); hot = pw * (1.0 if f > 66 else .7); b = bg("bg11", 2016, 1134); a = cv2.GaussianBlur(view(b, 1008 + 5 * t, 560, 1.0), (0, 0), 2.0)
        tone = s.TONE; Db, Sb = s.fr[d]
        def flame(w):
            nonlocal a
            if pw < .03: return
            i, m, e, r = q[w]; i, m, e = (np.float32(v[:2]) for v in (i, m, e)); L = float(np.hypot(*(e - m))) * (.45 + 1.0 * pw) * (2.4 if f > 66 else 1.0); u = (e - m) / np.hypot(*(e - m))
            # it is born deep in the throat: seen through the mouth (an ellipse), then in front of the lower lip
            o = m + (i - m) * 1.5; dp = float(np.hypot(*(o - m))); C, A = fx.jet(*o, *u, L + dp, r * .66, r * (1.0 + .34 * pw), t, 3 if w == "L" else 8, ((.98, .50, .17), (1., .80, .38), (1., .985, .90)), hot=dp * .75)
            al, ac = (X - m[0]) * u[0] + (Y - m[1]) * u[1], (Y - m[1]) * u[0] - (X - m[0]) * u[1]; mn = math.sqrt(max(.04, 1 - min(1.0, float(np.hypot(*(m - i))) / (.75 * r)) ** 2)); M = np.where(al > 0, 1, sm(1.02, .98, np.hypot(al / (mn * r * .93), ac / (r * .93)))); A = A * M; a = a * (1 - A[..., None]) + C * M[..., None]
        def soot(w):
            nonlocal a
            if Sb[w]: C, A = fx.smoke(Sb[w], [(.76, .69, .60), (.62, .56, .52), (.47, .43, .44), (.35, .33, .37)], soft=2.6, calm=.75); o = .93 * (1 - float(sm(67, 70, d))); a = a * (1 - A[..., None] * o) + C * o
        soot("L"); flame("L"); C, A = cel("c11", "robot", d // 2)
        a = over(a, C, A)
        # firelight on whatever is near the mouths
        if hot > .02:
            a = firelight(a, C @ np.float32([.3, .6, .1]), A, [(*q[w][1][:2], q[w][3]) for w in "LR"], min(hot, 1.2))
        soot("R"); flame("R")
        if hot > .02:
            for w in "LR": m, r = q[w][1], q[w][3]; e = np.exp(-(((X - m[0]) ** 2 + (Y - m[1] - r) ** 2) ** .5) / (r * 1.7)); a = screen(a, np.float32([1.0, .56, .20]) * (e * min(hot, 1.3) * .40)[..., None])
        C, A = fx.smoke(Db, tone, soft=1.6, calm=.25); a = a * (1 - A[..., None] * .97) + C * .97
        if hot > .02 and f > 66:
            for w in "LR": i, m, e, r = q[w]; ux, uy = e[0] - m[0], e[1] - m[1]; n = math.hypot(ux, uy); c = ((X - m[0]) * uy - (Y - m[1]) * ux) / n; a = screen(a, np.float32([1.0, .62, .26]) * (np.exp(-(np.abs(c) / (r * 1.5)) ** 1.5) * A * .42)[..., None])          # lit by the jets that raise it
        for L, o, u in ((s.lv, 1.0 - float(sm(68, 74, f)), t), (s.lb, float(f >= 68), (d - 68) / 24)):
            if o > 0: C, A = L.draw(u, 1.0, (1.05, .96, .76) if L is s.lv else (1.5, 1.2, .8), line=(.20, .17, .12) if L is s.lv else (.46, .28, .14), wrap=L is s.lv); a = a * (1 - A[..., None] * o) + C * A[..., None] * o
        if f in (68, 69): a = screen(a, np.float32([1.0, .90, .66]) * (.62 if f == 68 else .30))
        e = .7 * on(f, 6, 30, 4, 6) + 2.0 * (f in (40, 41, 55, 56, 57)) + (0 if f < 67 else 5.0 * math.exp(-(f - 68) / 7) + 2.2); sh = np.random.default_rng(d).normal(size=2) * e * np.array([1.6, 2.0]); z = 1.015 + .03 * io(0, 66, f) + (.02 * (1 - math.exp(-(f - 68) / 3)) if f >= 68 else 0); a = view(a, 960 + sh[0], 540 + sh[1], z)
        return finish(a, f, .80, .30 + .06 * min(hot, 1), con=1.04)
