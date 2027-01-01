"""In town, and the way back."""

from cast import OLD, boxes, dad, ghost, girl, letter, mark, paper, post, postbox, rail, ribbon, stub, suitcase
from cuts_b import Deck
from places import *

@cut("c1", 120)
class C1(Hall):
    """he comes home from work, tired, and is nearly past: red?"""
    CAST, LAYERS = (boxes, letter, dad), ("boxes letter", "dad")
    FLY = ("boxes+letter",)
    LOOK = (900, 590, 1.22)
    MOVE = [(0, (960, 540, 1.0)), (60, (960, 540, 1.0)), (96, (1030, 440, 1.30)), (120, (1030, 438, 1.33))]
    WALL = 0.62

    def set(s):
        return super().set()

    def play(s, st, f):
        t = f / 24
        st.pose("boxes", dict(at=(0.25, s.WALL, 0.10)))
        slot = np.array([0.25 + 0.205, s.WALL - 0.15, 0.10 + 0.95 + 0.33 + 0.075])
        stop = (0.30, 0, 0)
        p = gait(t, "walk", 1.74, speed=0.92, heading=90, stop=2.15, to=stop, swing=0.6, beat=0.5)
        see = up(f, 50, 60)
        p = add(p, torso=(9 * (1 - see), 0, 0), head=(16 * (1 - see) + 4 * see, 0, -14 + 4 * see), bag=1, look=(0.35 * see, -0.2), smile=-0.35 * (1 - up(f, 92, 102)), eyes=min(blink(f, 30, 64), 0.72 + 0.28 * see), wide=0.55 * see * (1 - up(f, 88, 98)), brow=0.15 * see)
        if f > 62:
            p = change(p, dict(STAND, at=(0.34, 0.02, 0), turn=(0, 0, 128), bag=1, eyes=blink(f, 64), look=(0, 0.1), head=(4, 0, -30)), (f - 62) / 14, 1.74)
        glad = up(f, 92, 102)
        if f > 88:
            p = change(p, dict(STAND, at=(0.34, 0.0, 0), turn=(0, 0, 62), bag=1, head=(20, 0, -16), look=(0, -0.5), smile=0.8, eyes=blink(f, 110), blush=0.3), (f - 88) / 14, 1.74)
        st.pose("dad", p)
        man = st.cast["dad"]
        take = up(f, 66, 78)
        hold = lerp(tuple(slot + [0.03, -0.16, 0.05]), (0.56, -0.36, 1.26), up(f, 84, 100))
        m_ = math.sin(math.pi * up(f, 82, 100))
        hold = (hold[0] + 0.16 * m_, hold[1], hold[2] - 0.10 * m_)  # round his face
        p = reach(man, p, "R", hold, take, grip=0.6 * take)
        if f > 94:
            p = reach(man, p, "L", (0.72, -0.28, 1.24), up(f, 94, 104), grip=0.5)
        st.pose("dad", p)
        palm = np.array(st.at(*man.palm["R"], "dad"))
        A = T(*(slot + [0, -0.060, 0.062])) @ rot(-16, 0, 0) @ rot(0, -7, 0)  # it stands in the slot, its red end up
        out = T(*(palm + [0.06, -0.03, 0.06]), rx=-60)
        B = T(*(palm + [0.10, -0.03, 0.04]), rx=-20, rz=14)
        M_ = A if f < 78 else between(A, out, up(f, 78, 86)) if f < 86 else between(out, B, up(f, 86, 100))
        st.pose("letter", dict(M=M_))


def fall_(f, z0, z1, f0, g=9.8):
    """height of what drops at f0 from z0 to z1 and bounces twice; the frame it lands"""
    t = max(f - f0, 0) / 24
    T_ = math.sqrt(2 * (z0 - z1) / g)
    if t < T_:
        return z0 - g * t * t / 2
    t, v = t - T_, 0.34 * g * T_
    for _ in range(2):
        if t < 2 * v / g:
            return z1 + v * t - g * t * t / 2
        t, v = t - 2 * v / g, v * 0.4
    return z1


KNEEL = dict(hips=(0, 0.0, -0.262), feet=((0.0, 0.17, 0.02, 84), (-0.02, -0.165, 0, 0)))  # on his left knee, the one near us; so his arm goes over her head, not before her face


SH = 0.096  # from the end of the ribbon to the lip of the shell


@cut("c2", 84)
class C2(Flat):
    """he opens it, tips it over: a shell drops out and draws a long red ribbon after it"""
    CAST, LAYERS = (dad, ribbon, stub, paper, letter), ("ribbon stub letter paper dad",)
    LOOK = (1060, 595, 1.12)
    DROP = 42

    def play(s, st, f):
        tip = up(f, 30, 42)
        look = up(f, 42, 50)
        p = dict(STAND, at=(0.62, 0, 0), turn=(0, 0, -66), torso=(6 + 4 * tip, 0, 0), head=(14 + 16 * look, 0, 12), look=(0.1, -0.5), eyes=blink(f, 12, 66), smile=0.4, mouth=0.25 * up(f, 46, 52), wide=0.5 * up(f, 46, 52))
        low_ = up(f, 66, 88)  # he is already on his way down
        p = add(p, hips=(0, 0.03 * low_, -0.13 * low_), torso=(12 * low_, 0, 0))
        man = st.cast["dad"]
        R = lerp((0.06 + 0.08, -0.12, 1.28), (0.20, -0.12, 1.37 - 0.22 * low_), tip)
        tear = up(f, 8, 14) * (1 - up(f, 24, 30))
        st.pose("dad", p)
        p = reach(man, p, "R", tuple(np.array(R)), 1, grip=0.6)
        p = reach(man, p, "L", lerp((0.19, -0.30, 1.27), (0.10 + 0.10 * up(f, 14, 22), -0.27, 1.38), tear), 1, grip=0.5)
        st.pose("dad", p)
        c_ = np.array(st.at(*man.palm["R"], "dad")) + lerp((-0.09, -0.06, 0.03), (-0.10, -0.06, 0.02), tip)
        M_ = T(*c_, rx=-8, rz=-8, ry=lerp(0, -128, tip))
        opened = f >= 20
        st.pose("letter", GONE if opened else dict(M=M_))
        st.pose("paper", dict(M=M_) if opened else GONE)
        mouth = (M_ @ np.array([0, 0.002, LH / 2 - 0.02, 1]))[:3]
        e = [(M_ @ np.array([-0.065 + 0.02 * v, 0.014, LH / 2 - 0.05 + 0.26 * v * (1 - 0.45 * tip), 1]))[:3] - [0, 0, (0.03 + 0.10 * tip) * v * v] for v in np.linspace(0, 1, 8)]
        st.pose("stub", dict(line=[tuple(q) for q in e], knot=False, wide=0.038) if opened else NONE)  # its red end looks out all the while
        if f < s.DROP:
            st.pose("ribbon", NONE)
            return
        z = fall_(f, mouth[2] - 0.02, SH, s.DROP)
        L = TALL - SH
        x = mouth[0] - 0.06 * up(f, 42, 54)
        # the ribbon between them: taut while it falls, then the rest slides out and settles in loops
        slack = up(f, 54, 66)
        u = np.linspace(0, 1, 40)
        span = mouth[2] - z
        amp = 0.02 + 0.055 * slack
        P = np.stack([mouth[0] + (x - mouth[0]) * u + amp * np.sin(u * 13 + f * 0.25 * (1 - 0.8 * slack)) * u * (1 - u) * 2.2, mouth[1] + 0.03 * np.sin(u * 9) * slack, mouth[2] - span * u], 1)
        st.pose("ribbon", dict(line=[tuple(q) for q in P], shell=(0, 24 * math.sin(f * 0.9) * math.exp(-max(f - 54, 0) / 6), 0)))


RX = 0.12  # where the ribbon hangs


@cut("c3", 204)
class C3(Flat):
    """he draws it straight from the floor up. So tall she was. So tall she is. His hand lies down flat on the air, and there she stands"""
    CAST, LAYERS = (dad, ribbon, ghost, paper), ("ghost", "paper ribbon dad")
    FLY = ("ghost",)
    LOOK = (1120, 660, 1.36)
    MOVE = [(0, (960, 540, 1.0)), (110, (960, 540, 1.0)), (204, (930, 500, 1.16))]
    SEE = 112

    def seen(s, name, f):
        return name != "ghost" or f >= s.SEE - 6

    def play(s, st, f):
        t = f / 24
        man = st.cast["dad"]
        rise = up(f, 0, 62)
        top = lerp(0.42, TALL, rise) + 0.012 * math.sin((f - 62) * 0.9) * math.exp(-max(f - 62, 0) / 6) * (f > 62)
        pat = sum(math.sin(math.pi * min(max((f - a) / 12, 0), 1)) for a in (136, 152))
        palmz = path([(40, 0.55), (58, OLD[2] + 0.02), (76, OLD[2] + 0.02), (92, TALL + 0.03), (204, TALL + 0.03)], f) - 0.030 * pat
        soft_ = up(f, 168, 186)
        lookup = up(f, 62, 76)
        p = dict(STAND, at=(0.555, 0.02, 0), turn=(0, 0, -86), **KNEEL, torso=(lerp(34, 4, rise) + 4 * soft_, 0, 0),
                 head=(lerp(24, -2, rise) + 3 * pat + 4 * soft_, 0, 12), look=(0.0, lerp(-0.7, 0.1, rise)), eyes=blink(f, 30, 84, 126) * lerp(1, 0.0, up(f, 178, 186)), glad=True,
                 smile=lerp(0.1, 0.9, up(f, 96, 118)), brow=-0.55 * up(f, 84, 104), wide=0.5 * up(f, 66, 74) * (1 - up(f, 88, 100)), mouth=0.25 * up(f, 66, 74) * (1 - up(f, 90, 102)), blush=0.3 * up(f, 100, 130))
        p = reach(man, p, "R", (RX + 0.01, 0.03, top - 0.01), 1, grip=0.8)
        p = reach(man, p, "L", (-0.03, -0.05, palmz), up(f, 34, 52), palm=(0, 0, -1), grip=-0.2, elbow=(0.3, 0.1, -1.0))
        st.pose("dad", p)
        h = np.array(st.at(*man.palm["R"], "dad"))
        zlow = max(SH + 0.002, h[2] - (TALL - SH)) if rise >= 1 else SH * 0.6
        free = TALL - SH - (h[2] - zlow)
        u = np.linspace(0, 1, 40)
        k = math.sqrt(max(free, 0)) * 0.42 * (1 - up(f, 54, 62))
        z0 = lerp(h[2] + 0.02, max(TALL, h[2] + 0.02), up(f, 50, 62))
        P = np.stack([h[0] + (RX - h[0]) * u + k * np.sin(u * 15) * u * (1.15 - u), h[1] * (1 - u) + 0.02 * u + 0.25 * k * np.cos(u * 11) * u * (1 - u), z0 - (z0 - zlow) * u ** (1 + 0.5 * k)], 1)
        st.pose("ribbon", dict(line=[tuple(q) for q in P], shell=(0, 76 * (1 - up(f, 40, 58)) + 9 * math.sin((f - 62) * 0.7) * math.exp(-max(f - 62, 0) / 9) * (f > 58), 0)))
        g = dict(STAND, at=(-0.025, 0.05, 0), turn=(0, 0, 84), smile=0.9, head=(-12 * up(f, 120, 132) + 4 * pat, 0, -6), look=(0, 0.6), eyes=blink(f, 130) * (1 - 0.0 * soft_), glad=True, hips=(0, 0, -0.006 * pat))
        st.pose("ghost", g)
        st.pose("paper", dict(at=(0.98, -0.34, 0.012), turn=(-84, 0, 24)))  # he has let the envelope fall

    def layer(s, name, f):
        """she is there, half air: the wall shines through"""
        C, A = super().layer(name, f)
        return (C, A * 0.72 * up(f, s.SEE, s.SEE + 16) * (1 - up(f, 182, 202))) if name == "ghost" else (C, A)


@cut("c4", 72)
class C4(Flat):
    """he looks out of the window, over all the roofs, to where the sea is"""
    CAST, LAYERS = (dad, ribbon), ("ribbon dad",)
    FLY = ("ribbon+dad",)
    FACE = ("dad", 40, (1180, 300), 2.5)
    BLUR = 3.0

    def play(s, st, f):
        g = up(f, 20, 32)
        p = dict(STAND, at=(-0.72, 0, 0), turn=(0, 0, -58), torso=(4 - 4 * g + breath(f / 24), 0, 0), head=(lerp(20, -5, g), 0, lerp(8, -4, g)), look=(0, lerp(-0.6, 0.2, g)), eyes=lerp(0.35, 1, up(f, 14, 20)) * blink(f, 44), glad=False, brow=-0.45, smile=lerp(0.5, 0.95, up(f, 34, 48)), tear=0.9 * up(f, 40, 64, ""), blush=0.4)
        man = st.cast["dad"]
        st.pose("dad", p)
        for side, q in (("R", (-1.02, -0.10, 1.33)), ("L", (-0.84, -0.27, 1.30))):
            p = reach(man, p, side, q, 1, grip=0.7)
        st.pose("dad", p)
        a, b = (np.array(st.at(*man.palm[k], "dad")) for k in "RL")
        u = np.linspace(0, 1, 16)
        m = [tuple(a + (b - a) * v + [0, -0.03, 0.01 - 0.12 * 4 * v * (1 - v)]) for v in u]
        tail = [tuple(b + [0.02 * math.sin(v * 5), -0.02, -0.5 * v]) for v in np.linspace(0.1, 1, 8)]
        st.pose("ribbon", dict(line=m + tail))


@cut("d1", 60)
class D1(Deck):
    """early morning, the ferry, the other way"""
    DAWN = (1.06, 0.93, 0.80)
    SUN = property(lambda s: poster("village", tint=s.DAWN))

    def back(s, f):
        return np.clip(super().back(f) * np.float32(s.DAWN), 0, 1)

    CAST, LAYERS = (rail, dad, suitcase, ribbon), ("rail dad case ribbon",)
    FLY = ("rail+dad+case+ribbon",)
    WAY = 1
    AT, M = (1060, 985), 395
    WIND = (2, 0, 0)

    def play(s, st, f):
        t = f / 24
        st.pose("rail", dict(at=(0, 0, 0)))
        st.pose("case", dict(at=(0.62, 0.35, 0)))
        p = dict(STAND, at=(0.10, 0.62, 0), turn=(0, 0, -72), torso=(3 + breath(t), 0, 0), head=(-4, 0, 14), smile=0.9, eyes=blink(f, 22), look=(0, 0.1), blush=0.3)
        man = st.cast["dad"]
        st.pose("dad", p)
        p = reach(man, p, "R", (-0.34, 1.10, 1.05), 1, grip=0.5)
        p = reach(man, p, "L", (-0.26, 0.40, 1.24), 1, grip=0.8)
        st.pose("dad", p)
        h = st.at(*man.palm["L"], "dad")
        st.pose("ribbon", dict(line=flag(h, (1, -0.20, 0.06), t, L=1.0, n=22, amp=0.085), knot=True, wide=0.042))

    def under(s, a, f):
        t = f / 24
        return gulls(a, f, (620 - 20 * t, 250, 74, -1, 0), (420 - 30 * t, 360, 46, -1, 27))


@cut("d1b", 60)
class D1b(Village):
    """the same lane as on the first morning. Somebody comes up it with a suitcase, and out of the blue door she runs"""
    CAST, LAYERS = (girl, dad, suitcase, ribbon, postbox), ("postbox", "girl", "case dad ribbon")
    AT, M = (290, 872), 92
    MOVE = [(0, (1000, 690, 1.40)), (20, (980, 695, 1.42)), (72, (925, 765, 1.74))]

    def play(s, st, f):
        t = f / 24
        x0, y0, _ = s.on(1700, 985)
        x1, y1, _ = s.on(1075, 965)
        deg = lambda a, b: math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))
        far = math.hypot(x1 - x0, y1 - y0)
        p = gait(t, "walk", 1.74, speed=1.75, heading=deg((x0, y0), (x1, y1)), stop=1.5, to=(x1, y1, 0), swing=0.5)
        see, open_ = up(f, 22, 30), up(f, 40, 52)
        p = add(p, head=(-4 * see, 0, 0), smile=0.5 + 0.5 * see, mouth=0.4 * see, wide=0.4 * see, glad=True)
        if f > 46:
            p = change(p, dict(STAND, at=(x1, y1, 0), turn=(0, 0, -84), hips=(0, 0.02, -0.16), torso=(18, 0, 0), head=(-10, 0, 10), smile=1.0, mouth=0.5, glad=True, feet=((0.0, 0.14, 0.01, 50), (0, -0.16, 0, 0))), (f - 46) / 12, 1.74)
        man = st.cast["dad"]
        st.pose("dad", p)
        here = np.array(p["at"][:2])
        p = reach(man, p, "L", (here[0] - 0.42, here[1] - 0.34, 1.02), open_, grip=-0.3)
        p = reach(man, p, "R", (here[0] - 0.42, here[1] + 0.34, 1.02), open_, grip=-0.3)
        st.pose("dad", p)
        drop = up(f, 38, 44, "in")
        st.pose("postbox", dict(at=s.on(1235, 905), turn=(0, 0, -6), door=0))
        hand_ = np.array(st.at(*man.palm["R"], "dad"))
        if f <= 38:
            s.case = hand_ + [0.02, 0.03, -0.47]
        q = getattr(s, "case", np.array([x1 + 0.3, y1 - 0.2, 0.3]))
        st.pose("case", dict(at=(q[0], q[1], max(q[2], 0.02) * (1 - drop)), turn=(0, 0, -6)))
        h = st.at(*man.palm["L"], "dad")
        st.pose("ribbon", dict(line=flag(h, (1, -0.15, 0.10), t, L=1.05, n=16, amp=0.10), wide=0.065))
        a, b = s.on(262, 862), s.on(905, 968)
        r = math.hypot(b[0] - a[0], b[1] - a[1])
        g = gait(t - 0.55, "run", TALL, speed=r / 2.1, heading=deg(a, b), stop=3.0, to=None, at=(a[0], a[1], 0)) if f > 13 else dict(STAND, at=(a[0], a[1], 0), turn=(0, 0, 60))
        up_ = up(f, 36, 50)
        g = add(g, smile=1.0, mouth=0.5, glad=True, hand_L=(0.10 * up_, -0.16 * up_, 0.40 * up_), hand_R=(-0.10 * up_, -0.16 * up_, 0.40 * up_))
        st.pose("girl", g)

    def under(s, a, f):
        t = f / 24
        a = glints(a, t, 542, 745, n=70, seed=5)
        return gulls(a, f, (1060 - 34 * t, 330, 40, -1, 0), (930 - 30 * t, 400, 30, -1, 21))


@cut("d2", 192)
class D2(Home):
    """the post. This time it is his hand. She cheats a little, he presses her down; then the line may wait"""
    CAST, LAYERS = (girl, post, mark, dad, ribbon, suitcase), ("post mark ribbon girl dad", "case")
    LOOK = (1120, 630, 1.30)
    MOVE = [(0, (930, 500, 1.10)), (70, (960, 526, 1.03)), (168, (960, 540, 1.0))]
    HUG = 92

    def play(s, st, f):
        t = f / 24
        st.pose("post", dict(at=(-0.225, 0.02, 0)))
        st.pose("mark", dict(at=(-0.225, 0.02, 0)))
        st.pose("case", dict(at=(1.32, 0.10, 0), turn=(0, 0, 12)))
        # the ribbon hangs at the post, its top at the red line
        b = [(-0.225 - 0.012 + 0.02 * v * math.sin(t * 2.2 - 2 * v), -0.125, TALL - (TALL - SH) * v) for v in np.linspace(0, 1, 14)]
        st.pose("ribbon", dict(line=b, wide=0.032))
        toe = up(f, 22, 32) * (1 - up(f, 50, 62))
        run = up(f, s.HUG, s.HUG + 14)
        g = dict(STAND, at=(0, 0, 0), turn=(0, 0, 90), smile=0.95, blush=0.7, head=(-7, 0, -10), look=(-0.2, 0.8 - 0.8 * up(f, 30, 36) + 0.5 * up(f, 62, 68)), glad=True, eyes=blink(f, 12) * (1 - up(f, s.HUG + 6, s.HUG + 12)),
                 mouth=0.45 * up(f, 58, 64) * (1 - up(f, 84, 92)), feet=((0, 0, 0, 30 * toe),) * 2, hips=(0, 0, 0.042 * toe - 0.008 * up(f, 60, 64) * (1 - up(f, 66, 74))))
        D = np.array([0.545, 0.02, 0]) - np.array([0.045, 0, 0]) * up(f, s.HUG, s.HUG + 12)
        if f > s.HUG:
            g = change(g, dict(g, at=(0.27, -0.25, 0), feet=((0, 0, 0, 14),) * 2, torso=(8, 0, 0), head=(6, 8, -6), hips=(0, 0, 0.015)), (f - s.HUG) / 14, TALL)
        hug = up(f, s.HUG + 4, s.HUG + 20)
        p = dict(STAND, at=tuple(D), turn=(0, 0, -84), **KNEEL, torso=(4 + 7 * hug, 0, 0), head=(-2 + 8 * hug, 8 * hug, 14), smile=0.9, glad=True, look=(0, 0.1), eyes=blink(f, 44) * (1 - up(f, s.HUG + 12, s.HUG + 18)), mouth=0.35 * up(f, 62, 68) * (1 - up(f, 84, 92)), blush=0.3)
        man, kid = st.cast["dad"], st.cast["girl"]
        palm_ = TALL + 0.03 + 0.05 * toe
        swayx = 0.012 * math.sin(t * 1.9) * hug
        g, p = add(g, torso=(0, 1.5 * math.sin(t * 1.9) * hug, 0)), add(p, torso=(0, -1.5 * math.sin(t * 1.9) * hug, 0))
        held = 1 - up(f, 8, 20)  # she has pinned it to the red line herself, and lets go
        if held > 0:
            g = reach(kid, g, "R", (-0.20, -0.145, TALL - 0.03), held, grip=0.6, elbow=(-0.8, -0.6, -0.2))
        st.pose("girl", g)
        gone = 0.27 * ease(min(1, max(0, (f - s.HUG) / 14)))
        on_head = lerp((0.03 + gone, -0.05, palm_), (0.17, -0.28, 0.86), hug)
        p = reach(man, p, "L", on_head, 1, palm=(0, 0, -1) if hug < 0.3 else (0.8, 0.3, 0), grip=0.55 * hug, elbow=(0.3, 0.1, -1.0))
        p = reach(man, p, "R", lerp((0.36, 0.20, 0.62), (0.27, 0.13, 0.74), hug), 1, grip=0.1 + 0.5 * hug)
        st.pose("dad", p)
        if f > s.HUG:
            g = reach(kid, g, "R", (0.50, -0.20, 0.90), hug, grip=0.55, elbow=(0.2, -1.0, -0.4))
            g = reach(kid, g, "L", (0.48, 0.15, 0.92), hug, grip=0.55, elbow=(0.2, 1.0, -0.4))
        st.pose("girl", g)

    def after(s, a, f):
        # the room fades, the ribbon on its post is the last to be seen
        red = np.clip((a[..., 0] - np.maximum(a[..., 1], a[..., 2]) - 0.30) * 8, 0, 1)
        red[:, :690] = red[:, 810:] = 0
        box = (slice(884, 943), slice(700, 795))
        red[box] = np.maximum(red[box], np.clip((a[box][..., 0] - 0.74) * 12, 0, 1))  # and its shell
        red[:, :640] = red[:, 800:] = 0
        return a + (np.float32((1.0, 0.95, 0.85)) - a) * (up(f, 144, 158) * (1 - cv2.GaussianBlur(red, (0, 0), 1.0)))[..., None]
