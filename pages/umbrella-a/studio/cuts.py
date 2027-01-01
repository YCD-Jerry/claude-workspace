"""One umbrella. Granny waits at the country stop in the rain, her grandson comes, they walk home under one umbrella that always leans his way.
22 seconds, six cuts, three paintings. The song goes at 96: a beat is 15 frames, a bar 60. Every step of both of them falls on a beat."""

import people
import passes
import recipes
from cast import DOOR, SHAFT, SILL, boy, bus, granny, post, umbrella, R as WIDE_
from fx import rain, strokes
from geo import T
from people import POSES, STAND, add, change, reach
from rig import rot
from scene import *

TITLE, LANG, POSTER = "一把伞", "zh-CN", ("c03", 76)
ALT = "雨天，奶奶在青石桥小站接孙子回家。伞一直歪向孙子，奶奶湿了半边肩膀，孙子悄悄把伞推了回去。"
up = lambda f, a, b, k="io": ease((f - a) / (b - a), k)  # 0 until frame a, 1 from frame b on
WET = (0.0, 0.50, 0.85, 1.0)  # how far the rain has got into her shoulder when c03, c04, c05 begin, and from then on


def stroll(f, pup_size, phase, speed=0.71, heading=0.0, at=(0, 0, 0), swing=0.7):
    """a walk in step with the song: one step a beat, whatever the length of the legs, so that two people of different size keep together and no foot slides"""
    _, duty, _, lift, bounce, lean = people.GAITS["walk"]
    T_ = 1.25  # seconds for both legs: two beats
    people.GAITS["walk"] = (speed * T_ / pup_size, duty, T_ / math.sqrt(pup_size / 1.6), lift, bounce, lean)
    try:
        return people.gait(f / 24, "walk", pup_size, at=at, heading=heading, phase=phase, swing=swing)
    finally:
        people.GAITS["walk"] = (0.84, duty, 1.02, lift, bounce, lean)


def dash(x0, y0, x1, y1, wd, op):
    """a short stroke for fx.strokes: it tapers at both ends, so two points alone would have no width at all"""
    u = np.linspace(0, 1, 5)
    return np.stack([x0 + (x1 - x0) * u, y0 + (y1 - y0) * u], 1), wd, op


class Rain(Scene):
    """what all cuts share: the light, the rain behind and in front of them, the drops that burst on the canopy and run off its ribs"""

    SUN = dict(LIGHT["cloudy"])
    TINT = (0.86, 0.90, 0.95)  # a shade darker than painted, or the rain is lost against the sky
    WIND = (-0.5, 0.2, 0.0)
    DARK = 0.32  # an overcast sky throws hardly a shadow
    FAR, NEAR, FLOOR = 300, 70, (0.72, 1.0)  # strokes behind, strokes in front, where on the picture drops burst on the ground

    def brolly(s, st, M, f):
        """opens nothing, carries everything: puts the umbrella there and remembers where its skin is in the picture"""
        st.pose("umbrella", dict(M=M))
        for o in passes.objects():  # no sun, no edge of a shadow across a face, white hair or a white shirt
            if o.name.startswith("umbrella"):
                o.casts = False
        g = np.random.default_rng(900 + f // 2)
        u, a = np.sqrt(g.uniform(0.05, 1, 9)), g.uniform(0, 2 * np.pi, 9)
        P = np.stack([WIDE_ * u * np.cos(a), WIDE_ * u * np.sin(a), SHAFT - 0.27 * u**2.1 + 0.01], 1)
        far = (M @ np.append(P, np.ones((9, 1)), 1).T).T[:, :3]
        N = np.stack([0.91 * u**1.1 * np.cos(a), 0.91 * u**1.1 * np.sin(a), np.ones(9)], 1) @ M[:3, :3].T
        far = far[((np.asarray(st.cam[0]) - far) * N).sum(1) > 0]  # only where we see the cloth from outside
        tips = np.array([(M @ np.append(p, 1))[:3] for p in st.cast["umbrella"].tips])
        s.notes.setdefault("skin", {})[f] = st.px(far)[:, :2].round(1).tolist() if len(far) else []
        s.notes.setdefault("tips", {})[f] = st.px(tips)[:, :2].round(1).tolist()

    def under(s, a, f):
        y0, y1 = s.FLOOR
        age, R_ = f % 15, []
        for x, y in (s.noted("step", f - age) or []) if age < 12 and y0 < 1 else []:  # a ring goes out from every step
            u, z, a_ = (age // 2 + 1) / 7, 0.075 * s.M * s.nearness()[2], np.linspace(0, 2 * np.pi, 25)
            R_.append((np.stack([x + z * (1 + 2.4 * u) * np.cos(a_), y + 0.26 * z * (1 + 2.4 * u) * np.sin(a_)], 1), 3.0, 0.75 * (1 - u)))
        a = over(a, np.float32((0.93, 0.97, 1.0)), strokes(R_)) if R_ else a
        return over(a, *rain(f / 24, n=s.FAR, wind=-0.10, op=0.46, floor=(y0 * H, y1 * H) if y0 < 1 else None))

    def over(s, a, f):
        C, A = rain(f / 24 + 7, n=s.NEAR, wind=-0.10, op=0.50, seed=8)
        tips, L = s.noted("tips", f), []
        k = s.M * s.nearness()[2]  # pixels to a metre
        if tips:
            t = np.array(tips)
            l, r = t[t[:, 0].argmin()], t[t[:, 0].argmax()]
            dry = np.zeros((H, W), np.float32)
            cv2.fillPoly(dry, [np.int32([l, t[:, :2].mean(0), r, (r[0] - 0.1 * (H - r[1]), H + 9), (l[0] - 0.1 * (H - l[1]), H + 9)])], 1.0)
            A = A * (1 - 0.95 * cv2.GaussianBlur(dry, (0, 0), 5))  # under the umbrella it does not rain
            g = np.random.default_rng(70 + f // 2)
            for x, y in s.noted("skin", f):  # every drop that hits the cloth: two or three short strokes
                z = k * g.uniform(0.018, 0.036)
                L += [dash(x + 0.3 * z * v, y - 0.2 * z, x + z * v, y - z * w, max(1.5, 0.0040 * k), 0.8) for v, w in ((-0.9, 0.7), (0.1, 1.1), (0.9, 0.6))]
            for i in range(len(t)):  # and it runs to the ends of the ribs and falls
                age = (f + i * 7) % 15
                was = s.noted("tips", f - age)
                if was and age < 13 and abs(was[i][0] - np.mean([p[0] for p in was])) > 0.46 * k:  # those in the middle would fall across their faces
                    x, y = was[i]
                    y = y + 0.5 * 9.8 * (age / 24) ** 2 * k
                    n = (0.02 + 0.10 * age / 24) * k
                    L.append(dash(x, y - n, x, y + 0.01 * k, max(2.0, 0.0065 * k), 0.85))
        a = over(a, C, A)
        L += s.hits(f, k)
        age = f % 15
        for x, y in (s.noted("step", f - age) or []) if age < 9 and s.FLOOR[0] < 1 else []:  # the puddle jumps aside
            u, z = (age // 2 + 1) / 5, 0.075 * k
            for v, w in ((-1.5, 0.35), (-1.0, 0.8), (1.0, 0.8), (1.5, 0.35)):
                r = 0.5 + 0.8 * u
                L.append(dash(x + z * v * r, y - z * w * 4 * r * (1.25 - r) - 0.1 * z, x + z * v * (r + 0.28), y - z * w * 4 * (r + 0.28) * max(0.97 - r, 0), max(1.8, 0.008 * k), 0.9 * (1 - u) + 0.1))
        return over(a, np.float32((0.93, 0.97, 1.0)), strokes(L)) if L else a

    def hits(s, f, k):
        """drops on a shoulder"""
        q, L = s.noted("shoulder", f), []
        if not q or not s.bare(f):
            return L
        g = np.random.default_rng(40 + f // 2)
        big = (f % 15) < 4  # on the beat a heavy one
        for _ in range(2 if big else 1):
            x, y, z = q[0] + 0.012 * k + g.normal() * 0.022 * k, q[1] + g.uniform(0.0, 0.03) * k, k * g.uniform(0.022, 0.032) * (1.6 if big else 1)
            L += [dash(x + 0.4 * z * v, y - 0.35 * z, x + z * v, y - z * w, max(1.6, 0.0032 * k), 0.85) for v, w in ((-1.0, 0.55), (-0.3, 1.05), (0.5, 0.95), (1.1, 0.5))]
            L += [dash(x + 1.5 * z * v, y - 1.3 * z * w, x + 1.58 * z * v, y - 1.42 * z * w, max(2.2, 0.0055 * k), 0.9) for v, w in ((-0.8, 0.8), (0.1, 1.2), (0.8, 0.6))]  # beads that fly off
            L.append(dash(x + 0.018 * k, y - 0.20 * k, x + 0.003 * k, y - 0.05 * k, max(1.6, 0.0030 * k), 0.7))
        return L

    def bare(s, f):
        """is her shoulder in the rain?"""
        return True


# the stop ---------------------------------------------------------------------------------------------
class Stop(Rain):
    PIC, HORIZON = "station", 535  # the painted road lies between rows 660 and 742: the bus has to roll there, three metres behind her
    AT, M = (1130, 775), 235
    FLOOR = (0.62, 1.0)
    POST = (1.04, 0.25, 0)

    def alone(s, st, f, p, tilt=(-11, 0, 0), grip=(0.16, -0.25, 1.0)):
        """she holds the umbrella upright before her"""
        A = T(*p["at"], *p["turn"])
        st.pose("granny", p)
        M_ = A @ T(*grip) @ rot(*tilt)
        s.brolly(st, M_, f)
        return reach(st.cast["granny"], p, "L", M_[:3, 3], grip=0.9)


@cut("c01", 60)
class C01(Stop):
    """she waits, and looks down the road"""

    LOOK, FLOOR = (1225, 457, 2.3), (0.95, 1.0)
    MOVE = [(0, (960, 540, 1.0)), (60, (945, 530, 1.035))]
    CAST, LAYERS = (granny, post, umbrella), ("post", "granny umbrella")

    def play(s, st, f):
        lean = up(f, 13, 25) - 0.5 * up(f, 44, 54)
        p = dict(STAND, at=(0.10, 0, 0), turn=(0, 0, -34), torso=(3 + 12 * lean + breath(f / 24), 0, -4 * lean), head=(4 - 4 * up(f, 10, 18), 3 * lean, 10 - 32 * up(f, 10, 20)),
                 hips=(-0.01 * lean, -0.035 * lean, 0), look=(-0.6 * up(f, 8, 12), 0.1), eyes=blink(f, 9, 40), brow=-0.3 * up(f, 20, 30) * (1 - up(f, 44, 48)), smile=0.1 + 0.8 * up(f, 44, 52), wide=0.4 * up(f, 42, 46))
        p = add(p, hand_R=(0.03, -0.05 * lean, 0.02 * lean))
        st.pose("post", dict(at=s.POST))
        st.pose("granny", s.alone(st, f, p, tilt=(-11 + 3 * lean, -3 * lean, 0), grip=(0.16 - 0.03 * lean, -0.25 - 0.09 * lean, 1.0)))

    def over(s, a, f):
        """the lamps of the bus reach her before it does"""
        a = super().over(a, f)
        u = up(f, 40, 58)
        if u:
            x = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
            y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
            a = screen(a, np.float32((1.0, 0.86, 0.58)) * 0.62 * u * np.clip(1 - x * 1.7, 0, 1) ** 1.6 * np.exp(-(((y - 0.90) / 0.22) ** 2)))
        return a


@cut("c02", 120)
class C02(Stop):
    """the bus comes in, the door slides, he jumps down and the umbrella is there"""

    LOOK = (925, 582, 1.42)
    CAST = (bus, boy, post, granny, umbrella)
    LAYERS = ("bus boy", "bus", "boy", "post", "granny umbrella")
    HALT = -3.45  # where the middle of the bus comes to rest
    DOORX = property(lambda s: s.HALT - sum(DOOR) / 2)

    def middle(s, f):
        """of the bus: on the second beat it stands"""
        left = 1 - f / 30
        return s.HALT - (4.6 * left**2 if 0 < left <= 1 else 4.6 + 9.2 * (left - 1) if left > 1 else 0)

    def under(s, a, f):
        """the dark under the bus, and its blurred colours on the wet road"""
        x = s.middle(f)
        m = patch(*(s.px(x + u, v) for u, v in ((-2.9, 2.15), (2.85, 2.15), (2.8, 4.2), (-2.9, 4.2))), soft=5)
        a = a * (1 - 0.58 * m[..., None])
        m = patch(*(s.px(x + u, v) for u, v in ((-2.9, 1.25), (2.75, 1.25), (2.85, 2.3), (-2.9, 2.3))), soft=14)
        a = over(a, np.float32((0.30, 0.44, 0.43)), m, 0.34)
        return super().under(a, f)

    def seen(s, name, f):
        out = f >= 58  # he has left the bus: from now on he is a layer of his own, with a shadow of his own
        return {"bus+boy": not out, "bus": out, "boy": out}.get(name, True)

    def play(s, st, f):
        x = s.middle(f)
        rock = math.exp(-max(f - 30, 0) / 5) * math.cos(max(f - 30, 0) * 0.75) if f >= 30 else min(1, max(0, (f + 4) / 16))
        st.pose("bus", dict(at=(x, 3.25, 0), turn=(0, 0, 90), roll=x, nod=1.3 * rock, sink=0.006 * math.sin(f * 1.1), door=up(f, 33, 45, "heave")))
        # he stands on the step, looks for her, and jumps
        inside = dict(STAND, at=(x - sum(DOOR) / 2, 2.52, SILL + 0.03), turn=(0, 0, 10), smile=0.6, look=(0.6, 0), head=(0, 0, 22 * up(f, 40, 46)), hand_L=(0, -0.03, 0.02))
        land = dict(STAND, at=(s.DOORX + 0.10, 1.72, 0), turn=(0, 0, 24), smile=0.9, head=(-10, 0, 12), look=(0.3, 0.5))
        p = change(inside, land, (f - 47) / 13, 1.14)
        air = math.sin(math.pi * min(max((f - 47) / 13, 0), 1))
        bend = up(f, 42, 47) * (1 - up(f, 47, 52)) + math.exp(-(((f - 62) / 3.0) ** 2))  # down before it, down after it
        p["at"] = (p["at"][0], p["at"][1], p["at"][2] + 0.10 * air)
        p = add(p, hips=(0, 0.01 * bend, -0.055 * bend), torso=(9 * bend, 0, 0), hand_L=(0.10 * air, -0.05 * air, 0.16 * air), hand_R=(-0.10 * air, -0.05 * air, 0.16 * air))
        for a, x_, y_, r in ((64, 0.26, 1.36, 36), (74, 0.42, 1.04, 50)):  # two quick steps to her
            p = change(p, dict(land, at=(s.DOORX + x_, y_, 0), turn=(0, 0, r)), (f - a) / 12, 1.14) if f > a else p
        p.update(mouth=0.35 * up(f, 62, 66) * (1 - up(f, 92, 100)), eyes=blink(f, 66, 104), glad=False)
        st.pose("boy", p)
        # she goes to meet him, the umbrella first
        g = dict(STAND, at=(0.10, 0, 0), turn=(0, 0, -34), head=(2, 0, -14), look=(-0.5, 0), smile=0.9, eyes=blink(f, 24, 88))
        to = dict(g, at=(-0.52, 0.86, 0), turn=(0, 0, -74), torso=(8, 0, 0), head=(15, 0, -8), look=(-0.2, -0.4))
        mid = dict(to, at=(-0.20, 0.42, 0), turn=(0, 0, -62))
        q = change(g, mid, (f - 45) / 15)
        q = change(q, to, (f - 60) / 15) if f > 60 else q
        reachout = up(f, 58, 76)
        q["torso"] = tuple(np.add(q["torso"], (4 * math.sin(math.pi * up(f, 46, 76)), 0, 0)))
        q = add(q, hand_R=(0.02, -0.10 * up(f, 84, 96), 0.05 * up(f, 84, 96)))
        st.pose("post", dict(at=s.POST))
        st.pose("granny", s.alone(st, f, q, tilt=(-11 + 25 * reachout, -3 * reachout, 0), grip=(0.16 - 0.12 * reachout, -0.25 - 0.12 * reachout, 1.0 + 0.02 * reachout)))


# the way home -----------------------------------------------------------------------------------------
class Pair(Rain):
    """side by side and face to face with us: her on the left of the picture, him on the right, the shaft between them"""

    CAST, LAYERS = (granny, boy, umbrella), "granny boy umbrella"
    SHAFT_, G, B = (-0.015, -0.17, 1.01), (-0.265, 0, 0), (0.245, 0.02, 0)
    LEAN = -9  # degrees the umbrella leans back over them

    def after(s, a, f):
        """he was on the left at the stop, so he walks on the left: these cuts are staged the other way round and turned over at the very end"""
        return np.ascontiguousarray(a[:, ::-1])

    def both(s, st, f, tilt, way, lift=0.0, hand=0.0, heading=0.0, g={}, b={}, wet=0.0, still=False):
        """tilt: degrees towards him. way: matrix of the middle of the two on the ground. hand: 0..1, his on the shaft. g, b: more of their faces"""
        nod = 0.010 * math.cos(4 * math.pi * (f / 30 - 0.15))
        p = stroll(f, 1.50, 0.0, heading=heading, swing=0.55)
        q = stroll(f, 1.14, 0.5, heading=heading)
        p["at"], q["at"] = tuple((way @ np.append(s.G, 1))[:3]), tuple((way @ np.append(s.B, 1))[:3])
        p, q = add(p, **g), add(q, **b)
        p["wet"] = wet
        x, y, z = s.SHAFT_
        M_ = way @ T(x - 0.05 * tilt / 24, y, z + nod + lift) @ rot(s.LEAN, tilt, 0)
        st.pose("granny", p)
        st.pose("boy", q)
        s.brolly(st, M_, f)
        st.pose("granny", reach(st.cast["granny"], p, "L", M_[:3, 3], grip=0.9))
        if hand > 0:
            st.pose("boy", reach(st.cast["boy"], q, "R", (M_ @ np.array([0, -0.01, -0.085, 1]))[:3], hand, grip=0.85))
        if f % 15 == 0:  # a foot of each comes down, on the beat
            x = 0.085 if f % 30 == 0 else -0.085
            s.notes.setdefault("step", {})[f] = st.px(np.array([(way @ np.array([a[0] + u, a[1] - 0.27, 0, 1]))[:3] for a, u in ((s.G, x), (s.B, -0.8 * x))]))[:, :2].round(1).tolist()
        s.notes.setdefault("shoulder", {})[f] = st.px(st.at("uaR", (-0.012, 0, 0.030), "granny"))[0].round(1).tolist()


@cut("c03", 90)
class C03(Pair):
    """they come along the lane, and with every other step the umbrella leans a little more to his side"""

    PIC, HORIZON = "road", 540
    AT, M = (960, 985), 455
    FLOOR = (0.60, 1.0)

    def bare(s, f):
        return f > 56

    def play(s, st, f):
        tilt = 11 + 5 * up(f, 20, 32) + 10 * up(f, 50, 62)
        way = T(0, 2.35 - 0.71 * f / 24, 0)
        s.both(st, f, tilt, way, wet=WET[1] * up(f, 52, 90),
               g=dict(head=(7 * up(f, 8, 18), 3, 20 * up(f, 8, 18) - 6 * up(f, 66, 76)), look=(0.4, -0.2), smile=0.6, torso=(0, 2 * up(f, 20, 60), 0)),
               b=dict(head=(-8 * up(f, 14, 24) * (1 - up(f, 58, 68)), 0, -14 * up(f, 14, 24) * (1 - up(f, 58, 68))), smile=0.7, mouth=0.28 * up(f, 20, 24) * (1 - up(f, 52, 56)), blush=0.2))  # fmt: skip


class Close(Pair):
    """they walk, the lens goes before them: the lane behind grows smaller, out of focus"""

    LEAN = -4
    PIC, DOWN, FLY = "road", 6, ("granny+boy+umbrella",)
    FLOOR, FAR, NEAR, GONE = (1.0, 1.0), 260, 46, 0  # GONE: frames since the first of these cuts began

    def under(s, a, f):
        z = s.ZOOM - 0.0016 * (f + s.GONE)
        b = view(picture(s.PIC, W, (W / 2, H / 2, 1.0), 4.5, s.TINT), 960 + s.ASIDE, 520, z)
        return super().under(b, f)

    ASIDE, ZOOM = 0, 1.62


@cut("c04", 60)
class C04(Close):
    """her shoulder is out in the rain. He sees it"""

    AT, M, ZOOM = (1102, 2212), 1484, 1.95  # nearer than the next one: the wet shoulder and his eyes, of her just the smile

    def play(s, st, f):
        see = up(f, 18, 26)
        s.both(st, f, 26, T(0, 0, 0), wet=lerp(WET[1], WET[2], f / 60),
               g=dict(head=(7, 3, 6), look=(0.1, 0.0), smile=0.6, torso=(0, 2, 0), eyes=blink(f, 44) - 1),
               b=dict(head=(5 - 11 * see, 0, -30 * see), look=(-0.75 * up(f, 14, 17), 0.35 * up(f, 14, 17)), smile=0.5 - 0.95 * up(f, 24, 32), brow=-0.85 * up(f, 24, 32), wide=0.35 * up(f, 16, 20), eyes=blink(f, 13) - 1, blush=0.2))  # fmt: skip


@cut("c05", 90)
class C05(Close):
    """and without a word he pushes the umbrella back"""

    AT, M, GONE = (1000, 1700), 930, 60

    def bare(s, f):
        return f < 36

    def play(s, st, f):
        push = up(f, 31, 46)
        sees = up(f, 60, 70)  # she has felt it, and looks down at him
        sly = 1 - up(f, 50, 58)  # then he looks ahead as if nothing had been
        s.both(st, f, 26 - 21 * push + 1.5 * math.sin(f * 0.5) * push * (1 - up(f, 46, 62)), T(0, 0, 0), wet=lerp(WET[2], WET[3], f / 90), hand=up(f, 8, 24),
               g=dict(head=(7 + 9 * sees, 3 - 2 * push + 5 * sees, 6 + 24 * sees), look=(0.1 + 0.5 * sees, -0.5 * sees), smile=0.6 + 0.4 * sees, torso=(0, 2, 0), eyes=blink(f, 60) - 1),
               b=dict(head=(5 - 11 * sly, 0, -30 * sly * (1 - 0.35 * up(f, 6, 12) * (1 - up(f, 46, 50)))), look=(-0.5 * sly, 0.5 * sly), smile=-0.45 + 1.25 * up(f, 48, 60), brow=-0.85 * (1 - up(f, 40, 52)), eyes=blink(f, 52) - 1, blush=0.2 + 0.4 * up(f, 50, 60), torso=(0, 0, 5 * push)))  # fmt: skip


@cut("c06", 108)
class C06(Pair):
    """home"""

    PIC, HORIZON = "home", 645  # measured on the door of the painted house: 2 metres are 95 pixels there
    AT, M, LOOK = (1215, 1000), 270, (985, 572, 1.15)  # on the right of the lane, so that the lit windows stay in sight
    TINT = (0.78, 0.83, 0.92)  # later in the day
    MOVE = [(0, (960, 540, 1.0)), (108, (935, 555, 1.05))]
    FLOOR = (0.78, 1.0)

    def bare(s, f):
        return False

    def under(s, a, f):
        """smoke from the chimney, and the windows shine on a little into the dusk"""
        x, y = s.seat(906, 478)
        a = recipes.wisp(a, f, x, y, high=230, wide=30, tint=(0.95, 0.97, 1.0), op=0.55)
        g = np.zeros((H, W), np.float32)
        for q, w in ((890, 646), 1.0), ((977, 650), 0.6):
            u, v = s.seat(*q)
            cv2.circle(g, (int(u), int(v)), 17, w, -1, cv2.LINE_AA)
        g = 2.2 * cv2.GaussianBlur(g, (0, 0), 24) + 3.5 * cv2.GaussianBlur(g, (0, 0), 70)
        return super().under(screen(a, np.float32((1.0, 0.62, 0.28)) * 0.62 * g[..., None].clip(0, 1)), f)

    def play(s, st, f):
        d, a = 0.71 * f / 24, 9.0  # a little to the left, towards the door
        way = T(-d * math.sin(math.radians(a)), -1.05 + d * math.cos(math.radians(a)), 0, rz=180 + a)
        near = up(f, 40, 66)
        s.both(st, f, 4, way, hand=1.0, heading=180 + a, wet=WET[3],
               g=dict(head=(6 * near, 5 * near, 22 * near), smile=0.7, torso=(0, 2 * near, 0)),
               b=dict(head=(-6 * near, -7 * near, -16 * near), smile=0.7))  # fmt: skip
