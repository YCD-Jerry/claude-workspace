"""One letter, from the sea to the town. A girl stands against the post of the house: she has grown, and the one who always marked it is not there. So she sends him a red ribbon as long as she is tall, a shell on its end.
Box, bicycle, ferry, train, van; he comes home from work, the ribbon falls out of the envelope, and he knows at once. 24 frames a second, music at 120: a beat is 12 frames.
This file: the village."""

from cast import OLD, SLOT, bike, book, cap, girl, letter, mark, paper, pencil, post, postbox, postman, ribbon, stool, table
from people import on
from places import *

TITLE, LANG, POSTER = "量身高", "zh-CN", ("c3", 150)
ALT = "海边小村的女孩给在大城市上班的爸爸寄了一封信。信坐邮递员的自行车、渡轮、火车、邮车到了城里。爸爸拆开，掉出来一条红丝带，坠着贝壳：丝带正好和女孩现在一样高。"


@cut("a1", 60)
class A1(Village):
    """morning. she runs home along the lane, a red ribbon flying from her hand"""
    CAST, LAYERS = (girl, ribbon, postbox), ("postbox", "girl ribbon")
    AT, M = (290, 872), 84
    MOVE = [(0, (1115, 628, 1.20)), (14, (1100, 633, 1.21)), (60, (640, 700, 1.48))]

    def play(s, st, f):
        t = f / 24
        st.pose("postbox", dict(at=s.on(1235, 905), turn=(0, 0, -6), door=0))  # the same green box as in a4
        x0, y0, _ = s.on(1640, 1012)
        x1, y1, _ = s.on(285, 872)
        u = ease(min(max(f / 54, -0.3), 1), "") if f < 54 else 1
        way = math.degrees(math.atan2(x1 - x0, -(y1 - y0)))
        far = math.hypot(x1 - x0, y1 - y0)
        p = gait(t, "run", TALL, speed=far / 2.35, heading=way, stop=2.0, to=(x1, y1, 0))
        p = add(p, hand_L=(0.10, 0.14, 0.30), smile=0.8, mouth=0.3, head=(0, 0, 16))
        st.pose("girl", p)
        h = st.at(*st.cast["girl"].palm["L"], "girl")
        st.pose("ribbon", dict(line=flag(h, (1, 0.1, 0.16), t, L=1.05, n=16, amp=0.12), knot=True, wide=0.075, side=(0, 1, 0)))

    def under(s, a, f):
        a = glints(a, f / 24, 542, 745, n=70, seed=5)
        t = f / 24
        return gulls(a, f, (930 + 34 * t, 305, 46, 1, 0), (1040 + 30 * t, 262, 34, 1, 21), (1010 + 26 * t, 430, 28, 1, 38))


@cut("a2", 132)
class A2(Home):
    """back to the post, a book flat on her head, a line. She has grown. She looks up to where his face would be: nobody"""
    CAST, LAYERS = (girl, post, mark, book, ribbon, pencil), ("post mark girl book ribbon pencil",)
    LOOK = (1040, 600, 1.22)
    MOVE = [(0, (985, 500, 1.28)), (54, (985, 500, 1.28)), (80, (925, 548, 1.14)), (132, (915, 545, 1.16))]

    def play(s, st, f):
        st.pose("post", dict(at=(-0.225, 0.02, 0)))
        st.pose("mark", dict(at=(-0.225, 0.02, 0)) if f >= 38 else GONE)
        g = st.cast["girl"]
        p = dict(STAND, turn=(0, 0, 90), at=(0, 0, 0), head=(0, 0, -16), look=(-0.3, 0.9 * up(f, 0, 6) * (1 - up(f, 44, 50))), eyes=blink(f, 20, 66, 108), smile=0.5, mouth=0.0)
        away = dict(STAND, at=(0.235, -0.02, 0), turn=(0, 0, -58), head=(-3, 0, 0), look=(0.1, 0.35), smile=0.9)
        if f > 50:
            p = change(p, add(away, eyes=p["eyes"]), (f - 50) / 24, TALL)
        j = up(f, 74, 82)
        p = add(p, mouth=0.5 * j * (1 - up(f, 104, 110)), wide=0.4 * j * (1 - up(f, 98, 106)), blush=0.3 * j)
        p = add(p, head=(10 * up(f, 84, 92) * (1 - up(f, 104, 112)) - 15 * up(f, 106, 116), 0, 0), smile=-0.45 * up(f, 112, 122), brow=-0.5 * up(f, 112, 122))
        st.pose("girl", p)
        lay_ = up(f, 2, 12, "in")  # the book comes down on her head
        tap = 0.014 * abs(math.sin((f - 14) * 0.55)) * (14 < f < 26)
        z = lerp(TALL + 0.045, TALL + 0.004, lay_) + tap
        push = 0.0
        off = up(f, 42, 56)
        if f < 60:
            B = lerp((-0.02 + push, -0.03, z), (0.16, -0.20, 0.52), off)
            B = (B[0] + 0.30 * math.sin(math.pi * off), B[1] - 0.10 * math.sin(math.pi * off), B[2])  # round her face, not across it
            p = reach(g, p, "R", (B[0] + 0.10 - 0.04 * off, B[1] - 0.10, B[2] + 0.03), 1, grip=0.6, elbow=(-1.0, -0.25, -0.1))
            if off < 0.6:
                p = reach(g, p, "L", lerp((B[0] + 0.10, -0.03 + 0.10, B[2] + 0.03), (-0.095 + 0.02 * math.sin(f * 1.5) * (28 <= f < 40), -0.13, TALL + 0.005), up(f, 16, 25)), 1 - up(f, 41, 50), grip=0.6, elbow=(1.0, -0.25, -0.1))
            st.pose("girl", p)
            st.pose("book", dict(at=B, turn=(0, 60 * off, 0)))
        else:
            k = min(1, (f - 60) / 14)
            p = reach(g, p, "R", lerp((0.22, -0.30, 0.55), tuple(st.at("chest", (-0.17, -0.06, -0.20), "girl")), ease(k)), 1, grip=0.7)
            st.pose("girl", p)
            q = np.array(st.at(*g.palm["R"], "girl"))
            st.pose("book", dict(at=tuple(q + np.array(lerp((-0.06, 0.06, -0.03), (0.0, -0.03, -0.10), ease(k)))), turn=(0, lerp(60, 78, k), -20 * k)))
        # the ribbon lies round her neck; then it hangs from the red line to the floor: exactly so long
        D_ = [st.at("neck", q, "girl") for q in ((0.060, -0.100, -0.24), (0.062, -0.100, -0.18), (0.060, -0.085, -0.09), (0.056, -0.040, 0.0), (0.030, 0.035, 0.03), (-0.030, 0.035, 0.03), (-0.056, -0.040, 0.0), (-0.060, -0.085, -0.10), (-0.066, -0.118, -0.20), (-0.070, -0.145, -0.30))]
        D_ = np.stack([np.interp(np.linspace(0, 9, 28), np.arange(10), [q[i] for q in D_]) for i in range(3)], 1)
        k, hang = up(f, 70, 84), up(f, 80, 88)
        v = np.linspace(0, 1, 28)
        L_ = np.stack([-0.195 + 0.03 * np.sin(9 * v + f * 0.3) * v * (1 - hang) + 0.018 * math.sin((f - 86) * 0.8) * math.exp(-max(f - 86, 0) / 7) * v, -0.125 + 0 * v, TALL - (TALL - 0.096) * v], 1)
        line = D_ + (L_ - D_) * (k * np.ones(28) if k in (0, 1) else np.clip(k * 1.6 - 0.6 * v, 0, 1))[:, None]
        if f > 62:
            p = reach(g, p, "L", tuple(line[0] + [0.015, -0.02, 0.0]), up(f, 62, 70) * (1 - up(f, 92, 106)), grip=0.5, elbow=(0.9, -0.2, -0.7))
            st.pose("girl", p)
            if k == 1:
                h = np.array(st.at(*g.palm["L"], "girl"))
        st.pose("ribbon", dict(line=[tuple(q) for q in line], wide=0.040, side=(0, 1, 0), shell=(0, 0, 0)))
        pl = np.array(st.at(*g.palm["L"], "girl")) + [-0.03, -0.01, 0.01]
        st.pose("pencil", dict(at=tuple(pl), turn=(0, lerp(-90, -20, up(f, 42, 52)), 0), size=1.3) if f < 62 else GONE)


@cut("a3", 96)
class A3(Home):
    """at the table: the ribbon with its shell goes into the envelope"""
    CAST, LAYERS = (girl, table, paper, letter, ribbon, stool), ("stool girl table ribbon paper", "letter")
    LOOK = (575, 512, 2.15)
    BLUR = 2.0
    X = -1.08

    def seen(s, name, f):
        return name != "letter" or f >= 50

    def play(s, st, f):
        t, x = f / 24, s.X
        st.pose("table", dict(at=(x - 0.05, -0.10, 0)))
        st.pose("stool", dict(at=(x + 0.02, 0.40, 0)))
        down, over_ = up(f, 26, 48), up(f, 14, 26)  # first the shell hangs beside the envelope, for us to see
        p = dict(STAND, at=(x, 0.40, 0), turn=(0, 0, -12), hips=(0, 0.0, -0.035), feet=((0, -0.12, 0.05, 0), (0, -0.12, 0.05, 0)), torso=(6, 0, 0), head=(9 + 7 * down - 12 * up(f, 74, 84), 5 * math.sin(f * 0.05), -6 + 4 * up(f, 74, 84)), look=(-0.25 * (1 - up(f, 76, 82)), -0.5 + 0.9 * up(f, 76, 82)), eyes=blink(f, 8, 60, 82), smile=0.5 + 0.5 * up(f, 72, 82), blush=0.6)
        g = st.cast["girl"]
        k = 0.92  # the envelope, standing on the table, leaning a little
        E = np.array([x - 0.155, -0.13, 0.715 + 0.0])
        top = E[2] + k * LH / 2
        hz = lerp(1.24, top + 0.035, down)
        hx = E[0] - 0.045 - 0.135 * (1 - over_) + 0.010 * math.sin(f * 0.4) * (1 - down)
        tuck = up(f, 52, 60)
        p = reach(g, p, "L", (E[0] + k * LW / 2 - 0.01, E[1] + 0.03, E[2] + 0.01), 1, grip=0.7)
        p = reach(g, p, "R", lerp((hx, E[1] + 0.03, hz), (E[0] + 0.05, E[1] + 0.02, top + 0.012 + 0.03 * abs(math.sin((f - 60) * 0.42)) * (60 <= f < 75)), tuck), 1 - 0.0, grip=0.6 * (1 - tuck), elbow=(-1.0, 0.1, -0.5))
        st.pose("girl", p)
        open_ = f < 50
        st.pose("paper", dict(at=tuple(E), turn=(-5, 0, 0), size=k) if open_ else GONE)
        st.pose("letter", dict(at=tuple(E), turn=(-5, 0, 0), size=k))
        if not open_:
            st.pose("ribbon", NONE)
            return
        h = np.array(st.at(*g.palm["R"], "girl"))
        ends = max(E[2] + 0.03, h[2] - path([(0, 0.075), (26, 0.075), (36, 0.27)], f))
        sway = 0.035 * math.sin(t * 5.2) * (1 - up(f, 18, 30))
        y = E[1] + lerp(-0.07, 0.035, up(f, 19, 25))
        line = [(h[0] + sway * v**1.5, lerp(h[1], y, v), lerp(h[2], ends, v)) for v in np.linspace(0, 1, 10)]
        loop = [(h[0] - 0.055 * math.sin(v * math.pi) - 0.02 * v, h[1] + 0.03, h[2] + 0.02 - 0.15 * v * (1 - 0.45 * down)) for v in np.linspace(1, 0, 7)]  # what is still to come hangs over her hand
        stay = up(f, 38, 47)  # and its end stays outside, standing in the corner, as the closed letter has it
        loop = [lerp(q, (E[0] + k * (-0.06 + 0.05 * v), E[1] + 0.012, E[2] + k * (LH / 2 - 0.012 + 0.23 * v)), stay) for q, v in zip(loop, np.linspace(1, 0, 7))]
        st.pose("ribbon", dict(line=loop[:-1] + line, side=(0, 1, 0), wide=0.030, shell=(0, 14 * math.sin(t * 5.2 - 0.8) * (1 - up(f, 24, 36)), 0)))


class Lane(Village):
    """the green box by the lane"""
    BOX = (0.55, 0.20, 0)
    FACING = -30

    def slot(s, out=0.0, side=0.0, z=0.0):
        """a place before the slot, out metres from it"""
        a = math.radians(s.FACING)
        n, l = np.array([math.sin(a), -math.cos(a)]), np.array([math.cos(a), math.sin(a)])
        q = np.array(s.BOX[:2]) + n * (0.25 + out) + l * side
        return q[0], q[1], SLOT + z

    def under(s, a, f):
        return glints(a, f / 24, 542, 745, n=60, seed=5)


@cut("a4", 96)
class A4(Lane):
    """she is just tall enough: on tiptoe, and it is in"""
    CAST, LAYERS = (girl, postbox, letter), ("girl letter postbox",)
    LOOK = (1230, 742, 1.60)

    def play(s, st, f):
        t = f / 24
        st.pose("postbox", dict(at=s.BOX, turn=(0, 0, s.FACING)))
        to = (-0.02, -0.12, 0)
        p = gait(t, "run", TALL, heading=82, stop=0.34, to=to, swing=0.7)
        toe = up(f, 34, 44) * (1 - up(f, 70, 80))
        if f > 22:
            p = change(p, dict(STAND, at=to, turn=(0, 0, 96)), (f - 22) / 12, TALL)
            hop_ = 0.012 * math.sin(f * 0.9) * (44 < f < 66)
            p = dict(p, feet=tuple((a, b, c + 0.0, d + 34 * toe) for a, b, c, d in p["feet"]))
            p = add(p, hips=(0, -0.02 * toe, 0.046 * toe + hop_ * 0.3), torso=(4 * toe, 0, 0), head=(-20 * toe, 0, -10 - 62 * up(f, 80, 87)))
        p = add(p, smile=0.5 + 0.5 * up(f, 74, 80), wide=0.5 * up(f, 82, 88), eyes=blink(f, 30, 80), look=(-0.2, 0.6 * toe))
        g = st.cast["girl"]
        st.pose("girl", p)
        carry = st.at("chest", (-0.10, -0.20, -0.02), "girl")
        put, drop = up(f, 30, 46), up(f, 52, 66)
        aim_ = np.array(s.slot(0.20 - 0.30 * min(drop, 0.62), 0.0))
        h = lerp(tuple(carry), tuple(aim_), put)
        p = reach(g, p, "R", h, 1 - up(f, 68, 82), grip=0.6 * (1 - up(f, 64, 68)))
        st.pose("girl", p)
        palm = st.at(*g.palm["R"], "girl")
        into = np.array(s.slot(0.09 - 0.36 * drop, 0.0, 0.0))
        c_ = lerp(tuple(np.array(palm) + [0.06, -0.02, 0.03]), tuple(into), up(f, 40, 48))
        if drop < 1:
            A, B = T(*c_, rz=-18), T(*c_, rz=s.FACING) @ rot(-62, 0, 0)
            M_ = between(A, B, put)
            M_[:3, 3] = c_
            st.pose("letter", dict(M=M_))
        else:
            st.pose("letter", GONE)


@cut("a5", 84)
class A5(Lane):
    """the postman takes it out, looks at the red end, and puts it in his saddlebag"""
    CAST, LAYERS = (girl, postbox, postman, cap, letter, bike), ("girl", "postbox postman cap letter bike")
    AT, LOOK = (1050, 1036), (1190, 668, 1.32)
    BIKE = (2.32, 0.10, 0)

    def play(s, st, f):
        t = f / 24
        st.pose("postbox", dict(at=s.BOX, turn=(0, 0, -6), door=1 - up(f, 30, 40)))
        st.pose("bike", dict(at=s.BIKE, turn=(0, 0, 90), crank=20))
        g = dict(STAND, at=(-0.20, -0.15, 0), turn=(0, 0, 80), smile=0.8, head=(-10, 0, -14), look=(-0.2, 0.3), eyes=blink(f, 14, 58))
        wave = up(f, 50, 58)
        g = add(g, hand_R=(-0.10 * wave, (-0.04 + 0.15 * math.sin(f * 0.8)) * wave, 0.80 * wave), elbow_R=(-0.5, 0, -0.5), mouth=0.35 * wave, hips=(0, 0, 0.012 * abs(math.sin(f * 0.5)) * wave))
        st.pose("girl", g)
        P0 = np.array([1.08, -0.22, 0])
        bow = 1 - up(f, 6, 18)
        p = dict(STAND, at=tuple(P0), turn=(0, 0, -68), torso=(16 * bow, 0, 0), pelvis=(14 * bow, 0, 0), hips=(0, 0.03 * bow, -0.03 * bow), head=(12 + 6 * bow, 0, 22), look=(0.2, -0.3), eyes=blink(f, 22), smile=0.3 + 0.5 * up(f, 20, 28))
        turn_ = dict(STAND, at=(1.25, -0.25, 0), turn=(0, 0, 84), torso=(10, 0, 0), head=(14, 0, -18), smile=0.6)
        if f > 40:
            p = change(p, turn_, (f - 40) / 20, 1.7)
        man = st.cast["postman"]
        A = (s.BOX[0] + 0.08, -0.24, 0.80)
        B = (0.76, -0.48, 1.00)
        C = (s.BIKE[0] - 0.64, -0.24, 1.06)
        D = (s.BIKE[0] - 0.64, -0.20, 0.92)
        h = lerp(A, B, up(f, 4, 18)) if f < 40 else lerp(lerp(B, C, up(f, 42, 62)), D, up(f, 62, 70))
        arm = up(f, -8, 0) * (1 - up(f, 74, 84))
        st.pose("postman", p)
        side = "L" if f < 40 else "L"
        p = reach(man, p, side, h, arm, grip=0.6 * (f < 72))
        st.pose("postman", p)
        door = up(f, 24, 30) * (1 - up(f, 40, 46))  # the other hand shuts the door
        if door > 0:
            a = math.radians(-6)
            p = reach(man, p, "R", lerp((0.95, -0.40, 0.86), (0.66, -0.20, 0.86), up(f, 30, 40)), door, grip=-0.1)
            st.pose("postman", p)
        st.pose("cap", on(man))
        palm = np.array(st.at(*man.palm[side], "postman"))
        home = np.array([s.BIKE[0] - 0.58, -0.07, 0.80])
        c_ = lerp(tuple(palm + [-0.06, -0.03, 0.05]), tuple(home), up(f, 60, 70))
        st.pose("letter", dict(at=tuple(c_), turn=(0, lerp(-14, 6, up(f, 40, 66)), lerp(20, 0, up(f, 40, 60)))))
