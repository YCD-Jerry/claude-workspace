"""《青石桥》七镜 22.5 秒。96 拍一分钟，一拍 15 帧，一小节 60 帧：剪辑点和脚步都踩在拍子上。"""

import fx
from fx import mirror as wetground
from scene import *
from cast import DOOR, boy, bus, nana, sign, umb
from people import POSES, STAND, add, change, gait, reach
from record import beats
from rig import rot
from geo import T

B = beats()
TITLE, LANG, POSTER = "青石桥", "zh-CN", ("c06", 70)
ALT = "下雨天，奶奶打着红伞在青石桥站等孙子放学。两个人打一把伞走回家，伞一直往孙子那边歪，孙子悄悄把它推回去一点。"
up = lambda f, a, b: ease((f - a) / (b - a))  # a 帧以前是 0，b 帧以后是 1
STEP = 1.25  # 秒，左右各一步：正好两拍
PACE = 0.708  # 这个速度，奶奶的步子正好两拍一轮


class Rain(Scene):
    """三张画共用：雨、地上的水花、伞沿滴下的水、湿地上的倒影"""

    SUN = dict(LIGHT["cloudy"])
    DARK, WIND, GROUND = 0.15, (-0.5, 0.2, 0.0), "floor"
    HEAVY, LAND, GLEAM = 1.0, (700, H), 0.20  # 雨多大；画里哪一段是地面；倒影多亮
    CAST = nana, boy, umb
    LAYERS = "nana boy umb"

    def mist(s, a, f, n, op, seed, floor=None):
        y = None
        if floor:
            y0, y1 = (s.seat(0, v)[1] for v in s.LAND)
            y = (max(y0, 0), H + 20) if y0 < H else None
        return over(a, *fx.rain(f // 2 / 12, n=int(n * s.HEAVY), wind=-0.10, op=op, seed=seed, floor=y))

    def under(s, a, f):
        d = f - f % s.ON
        if s.GLEAM:
            for name, q in kept(s.name, "feet").items():
                if str(d) in q and q[str(d)][1] < H - 8 and name not in s.FLY:
                    a = over(a, *wetground(*s.layer(name, f), q[str(d)][1] + 6, f / 24, calm=0.5, op=s.GLEAM, fade=330.0))
        return s.mist(a, f, 260, 0.26, 3)

    def over(s, a, f):
        L, z = [], s.nearness()[2] * s.M / 300
        k = f - f % s.ON
        g = np.random.default_rng(900 + k)
        rim = [s.noted(f"rim{i}", k) for i in range(8)]
        if rim[0]:
            for i, p in enumerate(rim):  # 伞骨尖上一滴一滴往下掉
                u = ((f + i * 11) % 30) / 30
                if u < 0.8:
                    y = p[1] + 1.5 * 300 * z * (u / 0.8) ** 2
                    L.append((np.array([[p[0], y], [p[0] - 1.5 * z, y + (6 + 26 * u) * z]]), 2.6 * z**0.6, 0.85))
            top = s.noted("top", k)
            for _ in range(int(7 * s.HEAVY)):  # 伞面上溅起来的
                i, v = g.integers(8), g.uniform(0.15, 0.95)
                q = np.array(rim[i][:2]) * v + np.array(rim[(i + 1) % 8][:2]) * (1 - v)
                c = np.array(top[:2]) + (q - top[:2]) * g.uniform(0.2, 0.9) - [0, 12 * z]
                L += [(np.array([c, c + np.array([a_, -b_]) * g.uniform(3, 7) * z**0.7]), 1.5 * z**0.4, 0.6) for a_, b_ in ((-0.9, 0.6), (0.8, 0.7))]
        sh = s.noted("wet", k)
        if sh:  # 打在她肩上的
            for _ in range(2):
                x_ = g.uniform(-16, 34)
                c = np.array(sh[:2]) + [x_ * z, (g.uniform(0, 8) - 0.28 * max(x_, 0)) * z]
                r_ = g.uniform(0.6, 1.2) * z**0.75
                L += [(c + np.array([[a_ * v * r_, (-b_ * v + 0.028 * v * v) * r_] for v in (7, 12, 17, 22)]), 2.4 * z**0.4, 1.0) for a_, b_ in ((-1.0, 0.9), (-0.35, 1.3), (0.4, 1.2), (1.0, 0.8))]
                L.append((np.array([c - [-12 * z, 110 * z], c - [-1.5 * z, 16 * z]]), 2.4 * z**0.5, 0.6))
        if L:
            a = over(a, np.float32([0.93, 0.97, 1.0]), fx.strokes(L))
        hits = [(p[0], p[1], t0 / 24, 0.55 * z) for t0, p in s.steps(f)]
        if hits:
            a = over(a, *fx.ripples(f / 24, hits, squash=0.24, life=0.9))
        return s.mist(a, f, 330, 0.34, 5, floor=True)

    def steps(s, f):
        """踩下去的每一脚：(第几帧, 画面里的位置)"""
        q = kept(s.name, "notes").get("step", {})
        return [(int(k), p) for k, p in q.items() if 0 <= f - int(k) < 24]

    # 两个人一把伞 --------------------------------------------------------------------------------
    def brolly(s, st, G, heading, lean, fore=0.0):
        M_ = T(*G) @ rot(0, 0, heading) @ rot(fore, lean, 0)
        st.pose("umb", dict(M=M_))
        for i in range(8):
            a = i * math.pi / 4
            s.note(f"rim{i}", (M_ @ [0.60 * math.cos(a), 0.60 * math.sin(a), 0.585, 1])[:3])
        s.note("top", (M_ @ [0, 0, 0.84, 1])[:3])
        return M_

    def pair(s, st, f, to, heading=0.0, lean=20.0, wet=0.0, n=None, b=None, push=0.0, apart=0.50, stay=False, gaze=0.0):
        """奶奶和孙子并排走，孙子在她左手边。第 f 帧走到 to 之前 / 之后，脚跟落地都在拍子上。n, b：各自加的戏。push：孙子的手在伞柄上"""
        t = f / 24 + s.__class__.PH
        h = math.radians(heading)
        R = lambda x, y: np.array([x * math.cos(h) - y * math.sin(h), x * math.sin(h) + y * math.cos(h), 0.0])
        way = np.array([math.sin(h), -math.cos(h), 0.0])
        at_ = np.array(to, float) + (0 if stay else 1) * way * PACE * f / 24
        q = gait(t, "walk", 1.5, PACE, heading=heading, swing=0.55)
        q["at"] = tuple(at_)
        q = add(q, **(n or {}))
        q.update(wet=wet)
        k = gait(t + 0.02, "walk", 1.5, PACE, heading=heading, swing=0.8)
        k["feet"] = tuple((x, y * 1.2, z, r) for x, y, z, r in k["feet"])
        k["at"] = tuple(at_ + R(apart, -0.02))
        k = add(k, blush=0.25, **(b or {}))
        sway = 1.2 * math.sin(2 * math.pi * f / 30)
        G = at_ + R(0.215, -0.20) + [0, 0, 0.99 + 0.010 * math.cos(4 * math.pi * t / STEP)]
        M_ = s.brolly(st, G, heading, lean + sway, 2.0)
        st.pose("nana", q)
        st.pose("nana", reach(st.cast["nana"], q, "L", G, 1.0, grip=0.95))
        st.pose("boy", k)
        if push > 0:
            st.pose("boy", reach(st.cast["boy"], k, "R", (M_ @ [0.012, -0.01, -0.03 + 0.15, 1])[:3], push, grip=0.75 * push))
        u = (t / (STEP / 2)) % 1
        if not hasattr(s, "beat") or int(t / (STEP / 2)) != s.beat:
            s.beat = int(t / (STEP / 2))
            if f >= 0 and not stay:
                i = s.beat % 2
                s.note("step", st.at("ft" + "LR"[i], (0, -0.03, -0.03), "nana"))
        if wet > 0.05 and lean > 9 and abs(heading) < 90:
            s.note("wet", st.at("uaR", (-0.015, 0, 0.03), "nana"))
        return q, k

    PH = 0.0


class Stop(Rain):
    PIC, HORIZON, TINT = "stop", 560, (0.80, 0.85, 0.90)
    AT, M = (960, 985), 290
    LAND = (740, H)
    HERE, POST, ROAD = (-0.30, 0.0, 0), (-1.85, 0.25, 0), 5.6  # 奶奶、站牌，车的中线离镜头多远
    HALT = -1.15  # 车停下时的中点，车门在它右边 2 米


@cut("c01", B[8])
class C01(Stop):
    """奶奶在站牌下等，踮脚往来车的方向望；车来了"""

    CAST = nana, umb, sign, bus
    LAYERS = "bus", "sign", "nana umb"
    LOOK = (915, 590, 1.12)
    MOVE = [(0, (960, 540, 1.0)), (120, (965, 555, 1.06))]

    def play(s, st, f):
        t = f / 24
        # 车：第 66 帧车头进画面，第 112 帧停稳
        u = np.clip((f - 58) / 54, 0, 1)
        x = s.HALT - 8.6 * (1 - u) ** 2.0
        st.pose("bus", dict(at=(x, s.ROAD, 0), roll=math.degrees((x - s.HALT) / 0.38), dive=0.9 * up(f, 92, 108) - 0.9 * up(f, 112, 118), bob=0.006 * math.sin(f * 1.7)))
        st.pose("sign", dict(at=s.POST))
        tip = up(f, 14, 24) * (1 - up(f, 44, 54))  # 踮脚
        see = up(f, 8, 16) * (1 - up(f, 46, 56)) + up(f, 64, 70) * (1 - up(f, 84, 104))
        face = 14 - 20 * tip + 80 * up(f, 86, 112)
        p = dict(STAND, at=s.HERE, turn=(0, 0, face), feet=((0, 0, 0, 30 * tip), (0, 0.02, 0, 30 * tip)), hips=(-0.03 * tip, 0, 0.026 * tip))
        p = add(p, torso=(3 * tip + breath(t), -5 * tip, -7 * see), neck=(0, 0, -12 * see), head=(3 - 6 * see + 9 * up(f, 50, 58) * (1 - up(f, 62, 68)), 0, -22 * see + 12 * up(f, 92, 108)))
        p.update(eyes=blink(f, 4, 56, 100), brow=-0.35 * (1 - up(f, 66, 74)), smile=0.0 + 0.75 * up(f, 68, 80), look=(-0.5 * see, 0.1))
        if 86 <= f < 112:  # 转身时脚跟着挪
            i = int((f - 86) / 13)
            w = math.sin(math.pi * ((f - 86) % 13) / 13)
            p["feet"] = tuple((0, 0, 0.03 * w, 16 * w) if j == i else (0, 0, 0, 0) for j in (0, 1))
        h = math.radians(face)
        G = np.array(s.HERE) + [0.13 * math.cos(h) + 0.20 * math.sin(h), 0.13 * math.sin(h) - 0.20 * math.cos(h), 1.0 + 0.03 * tip]
        s.brolly(st, G, face, -4 + 5 * tip + 1.5 * math.sin(t * 2.1), -3)
        st.pose("nana", p)
        st.pose("nana", reach(st.cast["nana"], p, "L", G, grip=0.95))


@cut("c02", B[14] - B[8])
class C02(Stop):
    """车门开了，孙子跳下来跑进伞底，伞马上歪向他，奶奶摸摸他的头"""

    CAST, GLEAM = (nana, boy, umb, bus), 0.0
    LAYERS = "nana boy umb bus"  # 同一层：他得从车门里面出来，车身要挡得住他
    LOOK = (1130, 682, 1.7)

    def play(s, st, f):
        t = f / 24
        st.pose("bus", dict(at=(s.HALT, s.ROAD, 0), door=up(f, -6, 9), bob=0.005 * math.sin(f * 1.7) - 0.02 * math.exp(-max(f - 20, 0) / 5) * (f >= 20)))
        door = np.array([s.HALT + sum(DOOR) / 2, s.ROAD - 0.75, 0])
        goal = np.array(s.HERE) + [0.56, -0.02, 0]
        d = goal - door
        far, hd = float(np.hypot(*d[:2])), math.degrees(math.atan2(d[0], -d[1]))
        v, end = 3.35, 54  # 第几帧站定
        k = gait((max(f, 6) - 6) / 24, "run", 1.25, v, heading=hd, stop=(end - 6) / 24 - 0.75, to=tuple(goal))
        if f < 10:  # 门还在开，他站在门里等
            k = dict(STAND, at=gait(0, "run", 1.25, v, heading=hd, stop=(end - 6) / 24 - 0.75, to=tuple(goal))["at"], turn=(0, 0, hd))
        y = k["at"][1]
        z = float(np.interp(y, (s.ROAD - 1.55, s.ROAD - 1.15, s.ROAD - 0.85, s.ROAD - 0.6), (0, 0.44, 0.55, 0.78)))
        k["at"] = (k["at"][0], y, z)
        k = change(k, dict(STAND, turn=(0, 0, -52)), (f - 46) / 12, 1.25)
        k = add(k, smile=0.75, mouth=0.45 * (1 - up(f, 46, 56)), blush=0.3, head=(-16 * up(f, 40, 50) + 10 * up(f, 62, 68), 0, 0), glad=1.0 * (f >= 66), look=(0, 0.3))
        k["eyes"] = 0.0 if f >= 66 else blink(f, 46)
        near = up(f, 28, 47)
        face = 88 - 26 * up(f, 30, 48)
        p = dict(STAND, at=s.HERE, turn=(0, 0, face))
        p = add(p, torso=(7 * near + breath(t), 0, 0), head=(3 + 11 * near, 0, -4), smile=0.55 + 0.3 * near)
        p.update(eyes=blink(f, 12, 56), wet=0.25 * up(f, 50, 88))
        h = math.radians(face)
        G = np.array(s.HERE) + [0.10 * math.cos(h) + (0.20 + 0.06 * near) * math.sin(h), 0.10 * math.sin(h) - (0.20 + 0.06 * near) * math.cos(h) + 0.02, 1.0 + 0.02 * near]
        s.brolly(st, G, 0, 2 + 22 * up(f, 28, 45) + 2.5 * math.exp(-max(f - 45, 0) / 6) * math.sin((f - 45) * 0.8) * (f > 45), 0)
        st.pose("boy", k)
        st.pose("nana", p)
        p = reach(st.cast["nana"], p, "L", G, grip=0.95)
        pat = up(f, 55, 63)
        if pat:
            c = st.at(*st.cast["boy"].crown, "boy") + [-0.03 + 0.035 * math.sin((f - 60) * 2 * math.pi / 15) * (f > 60), -0.05, 0.015]
            p = reach(st.cast["nana"], p, "R", c, pat, palm=(0, 0, -1), grip=-0.1)
        st.pose("nana", p)


class Lane(Rain):
    PIC, HORIZON, TINT = "lane", 560, (0.86, 0.90, 0.95)
    AT, M = (960, 980), 300
    LAND = (640, H)


@cut("c03", B[18] - B[14])
class C03(Lane):
    """两个人一把伞往回走，伞越来越歪向孙子"""

    LOOK = (930, 690, 1.45)

    def play(s, st, f):
        talk = 0.5 * abs(math.sin(f * 0.42)) * (f < 44)
        s.pair(st, f, (-0.34, 2.6, 0), 4, lean=lerp(12, 25, up(f, 6, 46)), wet=lerp(0.3, 0.55, f / s.n),
               n=dict(head=(4, 0, 16), smile=0.4, look=(0.5, -0.3)), b=dict(head=(-8, 0, -20 * up(f, 4, 14) + 6), look=(-0.4, 0.4), smile=0.7, mouth=talk, hand_L=(0.06, -0.10 + 0.03 * math.sin(f * 0.5), 0.26 * up(f, 6, 16) * (1 - up(f, 44, 56)))))  # fmt: skip


class Near(Lane):
    """近处的三镜：两个人走在原地，画虚掉"""

    BLUR, GLEAM = 4.0, 0.0
    SPOT = (-0.30, 0.0, 0)
    DOWN = 3

    def back(s, f):
        """他们往前走，身后的桥慢慢变远"""
        return view(super().back(f), W / 2, H / 2, lerp(1.09, 1.005, f / s.n))


@cut("c04", B[21] - B[18])
class C04(Near):
    """奶奶露在伞外的右肩，越来越湿；她只顾看着孙子"""

    FACE, BLUR = ((-0.46, 0, 1.20), 0, (800, 560), 4.5), 5.5

    def play(s, st, f):
        s.pair(st, f, s.SPOT, 6, lean=26, wet=lerp(0.55, 0.95, up(f, 2, 36)), stay=True, n=dict(head=(5, 0, 26), look=(0.5, -0.5), smile=0.55), b=dict(smile=0.5, head=(-2, 0, 0)))


@cut("c05", B[24] - B[21])
class C05(Near):
    """孙子抬头看伞，再看见奶奶的肩膀"""

    FACE, BLUR = ((0.14, 0, 1.11), 0, (1010, 560), 3.5), 5.5
    PH = 1.25 * 1.5

    def play(s, st, f):
        look, side = up(f, 4, 12) * (1 - up(f, 16, 24)), up(f, 17, 25)
        b = dict(head=(-16 * look - 7 * side, 0, 8 * look - 42 * side), neck=(0, 0, -10 * side), look=(-0.55 * side, 0.6 * look + 0.35 * side), smile=0.35 - 0.75 * side, brow=-0.75 * side, wide=0.45 * up(f, 23, 27), mouth=0.16 * up(f, 24, 28))
        s.pair(st, f, s.SPOT, 4, lean=26, wet=1.0, stay=True, n=dict(head=(3, 0, 4), smile=0.35, look=(0, 0)), b=b)


@cut("c06", B[30] - B[24])
class C06(Near):
    """他悄悄把伞柄推回去一点，装作没事；奶奶发现了，笑了"""

    FACE, BLUR = ((0.02, 0, 1.22), 0, (960, 545), 2.5), 4.0

    def play(s, st, f):
        push = up(f, 8, 20) * (1 - up(f, 52, 62))
        lean = 26 - 7 * up(f, 20, 29) - 16 * up(f, 31, 46)  # 推一下，停一下，再推
        side = 1 - up(f, 46, 54)  # 推完就看前面
        peek = up(f, 70, 75) * (1 - up(f, 82, 88))
        b = dict(head=(-7 * side - 3, 0, -34 * side - 6 * peek), look=(-0.45 * side - 0.7 * peek, 0.3 * side + 0.2 * peek), brow=-0.45 * (1 - up(f, 40, 50)), smile=-0.25 + 0.95 * up(f, 44, 58))
        seen = up(f, 50, 57) * (1 - up(f, 62, 69))  # 先抬头看伞，再看他
        him = up(f, 62, 70)
        n = dict(head=(3 - 15 * seen + 3 * him, 5 * him, 4 + 10 * seen + 26 * him), look=(0.2 * seen + 0.4 * him, 0.7 * seen - 0.4 * him), wide=0.4 * seen, smile=0.3 + 0.6 * him)
        q = dict(n)
        if f >= 72:
            q["glad"] = 1.0
            q["eyes"] = -1.0
        s.pair(st, f, s.SPOT, 3, lean=lean, wet=1.0, stay=True, push=push, n=q, b=b)


class Home(Rain):
    PIC, HORIZON, TINT = "home", 560, (0.80, 0.85, 0.93)
    AT, M = (960, 980), 300
    LAND, HEAVY = (640, H), 0.7


@cut("c07", B[36] - B[30])
class C07(Home):
    """背影，往亮着灯的家走。伞又慢慢歪过去，又被轻轻推回来"""

    LOOK = (980, 660, 1.35)
    MOVE = [(0, (960, 540, 1.04)), (90, (960, 530, 1.0))]

    def play(s, st, f):
        lean = 3 + 15 * up(f, 20, 42) - 14 * up(f, 52, 64)
        push = up(f, 44, 52) * (1 - up(f, 66, 76))
        s.pair(st, f, (0.30, 0.9, 0), 178, lean=lean, wet=1.0, push=push, apart=0.50 - 0.07 * up(f, 62, 78), n=dict(head=(0, 0, 8 + 14 * up(f, 62, 72))), b=dict(head=(-4, 0, -24 * push - 6)))

    def after(s, a, f):
        return a * (1 - 0.92 * up(f, s.n - 14, s.n))
