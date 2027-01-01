"""奶奶、孙子、一把红伞、站牌、乡下的公交车。"""

from geo import *
from people import *
from people import POSES, STAND
from rig import Puppet, rot
from label import label

c_ = lambda n, rgb, **k: mat(n, rgb, ink=k.pop("ink", tuple(0.42 * v for v in rgb)), smooth=k.pop("smooth", True), **k)
LILAC = (190, 170, 200)
WET = c_("wet wool", (104, 84, 130))


def nana():
    """她的右肩会湿：姿势里 wet=0..1，湿的那块从肩头往下、往里长"""
    p = person("nana", **dict(GRANNY, top=("sweater", LILAC), legs=("trousers", (92, 88, 108)), shoes=(66, 92, 84), socks=(66, 92, 84)))
    top = mat("nana top")
    key = next(k for k, v in p.live.items() if v.__name__ == "trunk")
    old = p.live[key]

    def trunk(W, pose):
        g = old(W, pose)
        u = pose.get("wet", 0.0)
        if u > 0:
            near, I, a = g.skin, np.linalg.inv(W["chest"]), np.linalg.inv(W["uaR"])

            def skin(P, cls, pid):
                c, q = near(P, cls, pid)
                X = P @ I[:3, :3].T + I[:3, 3]
                wave = 0.006 * np.sin(X[:, 2] * 70 + 1) + 0.007 * np.sin(X[:, 1] * 120)
                hit = (X[:, 0] < -0.088 + 0.062 * u + wave - 0.25 * np.maximum(0.03 - X[:, 2], 0)) & (X[:, 2] > 0.09 - 0.30 * u + 1.6 * wave)
                return np.where(hit & (c == top), WET, c), q

            g.skin = skin
        return g

    p.live[key] = trunk
    mat("nana shine", (238, 235, 233), smooth=True, rim=False)  # 白头发的高光压暗，不然像落了雪
    BUN, TIE, k = c_("nana bun", (214, 210, 210), ink=(104, 100, 106)), c_("nana tie", (150, 84, 92)), p.K["r"]
    p.parts.append(("bun", "head", M().join(sphere(0.56 * k, BUN, 1), T(0, 1.10 * k, 1.34 * k)).join(torus(0.50 * k, 0.09 * k, TIE, 2), T(0, 0.90 * k, 1.18 * k, rx=-50))))  # 从背后也看得见的发髻
    p.poses = [dict(POSES["hold"], wet=1.0), dict(STAND, wet=0.5)]
    p.close = ("head", (0, 0, 0), 0.62)
    return p


def boy():
    p = person("boy", **dict(BOY, shoes=(232, 176, 62), socks=(232, 176, 62)))
    BAG, FLAP, STRAP = c_("bag", (70, 122, 150)), c_("bag flap", (52, 96, 124)), c_("strap", (52, 96, 124))
    bag = M().join(rbox(0.175, 0.085, 0.205, 0.03, BAG), T(0, 0.112, -0.010)).join(rbox(0.180, 0.092, 0.085, 0.03, FLAP, 3), T(0, 0.114, 0.060)).join(rbox(0.11, 0.03, 0.07, 0.012, FLAP, 5), T(0, 0.158, -0.055))
    for x in (1, -1):
        bag.join(tube(spline([(x * 0.052, 0.080, 0.085), (x * 0.056, 0.035, 0.140), (x * 0.058, -0.030, 0.140), (x * 0.060, -0.078, 0.095), (x * 0.064, -0.085, 0.030), (x * 0.070, -0.080, -0.020), (x * 0.090, -0.034, -0.060), (x * 0.080, 0.070, -0.080)]), 0.0105, STRAP, 7))
    p.parts.append(("bag", "chest", bag))
    p.poses = [dict(STAND), dict(POSES["wave"])]
    p.close = ("head", (0, 0, 0), 0.62)
    return p


R_, RIM, TOP_ = 0.62, 0.59, 0.82  # 伞面半径，伞沿和伞顶离手多高


def umb():
    """原点在手握的地方，伞柄朝上"""
    RED, INN = c_("umb red", (206, 66, 54)), c_("umb in", (150, 52, 54), kind="inside")
    INN = c_("umb under", (168, 58, 54))
    SH, WOOD = c_("umb shaft", (120, 112, 112)), c_("umb wood", (150, 104, 66))
    u, a = np.meshgrid(np.linspace(0.02, 1, 15), np.linspace(0, 2 * np.pi, 96, endpoint=False), indexing="ij")
    k = np.abs(((a / (np.pi / 4)) % 1) - 0.5) * 2  # 1 在伞骨上，0 在两根之间
    r = R_ * u * (1 - 0.075 * u**2 * (1 - k**2))
    z = TOP_ - (TOP_ - RIM) * (1 - np.sqrt(np.maximum(1 - (0.93 * u) ** 2, 0))) / (1 - math.sqrt(1 - 0.93**2)) + 0.022 * u**2 * (1 - k**2)
    can = sheet(np.stack([r * np.cos(a), r * np.sin(a), z], -1), RED, 0, INN, wrap=True, th=0.006)
    can.skin = lambda P, cls, pid: (cls, 20 + np.floor((np.arctan2(P[:, 1], P[:, 0]) % (2 * np.pi)) / (np.pi / 4)) + 10 * (np.asarray(cls) == INN))
    st = M().join(tube([(0, 0, -0.10), (0, 0, TOP_ + 0.055)], 0.0085, SH)).join(tube(spline([(0, 0, 0.06), (0, 0, -0.14), (0, -0.018, -0.18), (0, -0.05, -0.185), (0, -0.065, -0.155)]), 0.014, WOOD, 2))
    for i in range(8):
        b = i * np.pi / 4
        n = np.linspace(0.05, 0.99, 9)
        zz = TOP_ - (TOP_ - RIM) * (1 - np.sqrt(1 - (0.93 * n) ** 2)) / (1 - math.sqrt(1 - 0.93**2)) - 0.010
        st.join(tube(np.stack([R_ * n * math.cos(b), R_ * n * math.sin(b), zz], 1), 0.0045, SH, 4 + i))
        st.join(tube([(0, 0, 0.50), (0.30 * math.cos(b), 0.30 * math.sin(b), float(np.interp(0.30 / R_, n, zz)))], 0.0035, SH, 14 + i))
    p = Puppet("umb", {"root": (None, (0, 0, 0))}, [("canopy", "root", can), ("stick", "root", st)], {}, lambda q, pup: {"root": q["M"] if "M" in q else T(*q.get("at", (0, 0, 0)), *q.get("turn", (0, 0, 0)))})
    p.rest = dict(at=(0, 0, 0), turn=(0, 0, 0))
    p.poses = [dict(turn=(0, 24, 0))]
    return p


def sign():
    """站牌：旧水泥墩、铁杆、白底蓝边的牌子"""
    POLE, WHITE, BLUE, CON = c_("pole", (134, 146, 150)), c_("board", (238, 236, 222)), c_("board blue", (62, 104, 142)), c_("concrete", (156, 156, 150))
    g = M().join(tube([(0, 0, 0), (0, 0, 2.32)], 0.034, POLE)).join(rbox(0.42, 0.34, 0.22, 0.05, CON, 1), T(0, 0, 0.09))
    bd = rbox(1.02, 0.045, 0.56, 0.02, WHITE, 2)
    bd.skin = lambda P, cls, pid: (np.where((P[:, 2] < 1.72) | (np.abs(P[:, 0]) > 0.475) | (P[:, 2] > 2.095), BLUE, cls), pid)
    b2 = M().join(bd, T(0, -0.05, 1.86))
    b2.skin = bd.skin
    label(b2, "青石桥", at=(0, -0.0725, 1.905), wide=0.80, col=(46, 54, 66), deep=0.03)
    p = Puppet("sign", {"root": (None, (0, 0, 0))}, [("post", "root", g), ("board", "root", b2)], {}, lambda q, pup: {"root": T(*q["at"], *q.get("turn", (0, 0, 0)))})
    p.rest = dict(at=(0, 0, 0), turn=(0, 0, 0))
    return p


DOOR = (1.62, 2.42)


def bus():
    """车头朝 +X，车门朝镜头（-Y）。姿势：at，roll 轮子转多少度，door 0 关 1 开，bob 车身起伏"""
    CREAM, TEAL, STRIPE = c_("bus cream", (238, 228, 200)), c_("bus teal", (72, 128, 122)), c_("bus stripe", (214, 150, 74))
    GLASS, SHEEN, DARK_, TYRE, HUB, LAMP, GREY = c_("bus glass", (112, 140, 152)), c_("bus sheen", (162, 188, 194)), c_("bus dark", (58, 62, 74)), c_("tyre", (52, 52, 60)), c_("hub", (176, 176, 170)), c_("headlamp", (255, 240, 190), kind="glow"), c_("bumper", (120, 126, 130))
    a, b = DOOR
    out = [(-3.25, 0.42), (-2.62, 0.42), (-2.50, 0.72), (-2.22, 0.90), (-1.88, 0.90), (-1.60, 0.72), (-1.48, 0.42), (a, 0.42), (a, 2.28), (b, 2.28), (b, 0.42), (2.50, 0.42), (2.58, 0.72), (2.72, 0.84), (3.00, 0.84), (3.16, 0.72), (3.22, 0.42), (3.40, 0.44), (3.44, 1.20), (3.34, 1.75), (3.20, 2.50), (2.95, 2.68), (-3.05, 2.68), (-3.25, 2.50)]
    body = plate(out, 2.0, CREAM, 0, 0.06)
    body.skin = lambda P, cls, pid: (np.where(P[:, 2] < 1.18, TEAL, np.where(P[:, 2] < 1.27, STRIPE, cls)), pid)
    inn = M().join(rbox(1.3, 0.5, 2.0, 0.05, DARK_, 1), T(2.02, 0.75, 1.45)).join(rbox(0.9, 1.2, 0.10, 0.02, DARK_, 4), T(2.02, 0.15, 0.73)).join(rbox(6.3, 0.9, 0.5, 0.05, DARK_, 1), T(0, 0.2, 0.72)).join(rbox(b - a - 0.02, 0.5, 0.10, 0.02, GREY, 2), T((a + b) / 2, -0.62, 0.50)).join(rbox(b - a - 0.02, 0.3, 0.10, 0.02, GREY, 3), T((a + b) / 2, -0.48, 0.74))
    glass = M()
    for i, (x0, x1) in enumerate(((-3.0, -2.15), (-2.03, -1.18), (-1.06, -0.21), (-0.09, 0.76), (0.88, 1.50), (2.54, 3.06))):
        glass.join(rbox(x1 - x0, 0.05, 0.72, 0.03, GLASS, 30 + i), T((x0 + x1) / 2, -1.0, 1.86))
    glass.join(rbox(0.05, 1.7, 0.62, 0.02, GLASS, 39), T(3.305, 0, 2.08, ry=-10.6))
    glass.skin = lambda P, cls, pid: (np.where(np.abs((P[:, 0] * 1.18 - P[:, 2] * 0.55 + 0.35) % 0.97 - 0.30) < 0.10, SHEEN, cls), pid)
    trim_ = M().join(rbox(0.10, 1.9, 0.16, 0.03, GREY, 50), T(3.44, 0, 0.55)).join(sphere(0.10, LAMP, 51), T(3.42, -0.70, 0.95)).join(rbox(5.2, 0.5, 0.07, 0.03, GREY, 52), T(-0.3, 0, 2.72))
    leaf = lambda: M().join(rbox(0.38, 0.04, 1.84, 0.02, TEAL, 60), T(0.19, 0, 1.34)).join(rbox(0.25, 0.06, 1.05, 0.02, GLASS, 61), T(0.19, 0, 1.55))
    wheel = lambda: M().join(cyl(0.38, 0.24, TYRE, 70), T(0, 0.12, 0, rx=90)).join(cyl(0.19, 0.10, HUB, 71), T(0, -0.02, 0, rx=90)).join(cyl(0.05, 0.05, GREY, 72), T(0.10, -0.07, 0, rx=90)).join(cyl(0.05, 0.05, GREY, 73), T(-0.06, -0.07, 0.08, rx=90)).join(cyl(0.05, 0.05, GREY, 74), T(-0.06, -0.07, -0.08, rx=90))
    J = {"root": (None, (0, 0, 0)), "body": ("root", (0, 0, 0)), "w1": ("root", (-2.05, -0.86, 0.38)), "w2": ("root", (2.86, -0.86, 0.38)), "d1": ("body", (a + 0.01, -0.97, 0)), "d2": ("body", (b - 0.01, -0.97, 0))}

    def solve(q, pup):
        d, r = 86 * q.get("door", 0.0), q.get("roll", 0.0)
        return {"root": T(*q["at"]), "body": T(0, 0, q.get("bob", 0.0), ry=q.get("dive", 0.0)), "w1": rot(0, r, 0), "w2": rot(0, r, 0), "d1": rot(0, 0, -d), "d2": T(sx=1) @ rot(0, 0, 180 + d)}

    p = Puppet("bus", J, [("shell", "body", body), ("inner", "body", inn), ("glass", "body", glass), ("trim", "body", trim_), ("leaf1", "d1", leaf()), ("leaf2", "d2", leaf()), ("wheel1", "w1", wheel()), ("wheel2", "w2", wheel())], {}, solve)
    p.rest = dict(at=(0, 0, 0))
    p.poses = [dict(door=1.0), dict(door=0.5, roll=40)]
    return p
