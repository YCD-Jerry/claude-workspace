"""What every cut of this film has in common: a painting, a camera set by it, animals planted in it row by row, weather, a slow move of the lens.

A cut says what is different: PIC, LOOK, BLUR (which part of which painting), AT, M, DOWN (the camera), SUN, WHO, ROWS (far to near), play(f), and if it needs them under(a, f) and over(a, f)."""

import functools
import math
import os
import time

import cv2
import numpy as np

import fx
from cast import *
from cast import NONE
from cel import LIGHT
from comp import H, W, bend, bloom, field, gusts, over, patch, screen, shadow, sm, stand, sway, title, view
from film import FORCE, bg, cel, cpath, cut, kept
from motion import at, blink, breath, ease, lerp, path, snap
from stage import Stage

# one light for every hour of the story; sun and moon stand upper left
DAY = dict(LIGHT["gold"], key=(1.10, 0.99, 0.80), amb=(0.55, 0.58, 0.70), dark=(0.38, 0.42, 0.54), wear=0)
SNOW = dict(LIGHT["noon"], key=(1.04, 1.02, 0.98), amb=(0.68, 0.74, 0.90), dark=(0.50, 0.56, 0.74), wear=0)
NIGHT = dict(LIGHT["night"], key=(0.74, 0.76, 0.92), amb=(0.38, 0.42, 0.64), dark=(0.25, 0.28, 0.48), rim=(196, 214, 244), ink=(18, 18, 36), inklit=(40, 36, 60), wear=0)
DAWN = dict(LIGHT["gold"], key=(1.12, 0.95, 0.86), amb=(0.64, 0.61, 0.80), dark=(0.46, 0.44, 0.64), rim=(255, 222, 196), wear=0)

DUSK = (0.26, 0.33, 0.58)  # a painting of the day times this is the same place by moonlight
def turns(keys, f, n=6):
    """like snap, but it takes n frames to get there: a small head is quick, a bear's is not"""
    v = keys[0][1]
    for k, x in keys[1:]:
        v = v + (x - v) * float(ease((f - k) / n))
    return v


BLUE = np.float32([0.60, 0.70, 0.92])  # what a shadow does to snow
MOON = np.float32([0.82, 0.88, 1.01])  # what the night does to a colour
Y_ = np.arange(H, dtype=np.float32)[:, None]
X_ = np.arange(W, dtype=np.float32)[None]


BROAD = ("wall", "plain", "snowday", "snownight")  # painted 2592 wide


@functools.lru_cache(6)
def picture(name, look=None, blur=0.0, night=None):
    """a painting, the part of it round (cx, cy) at z, out of focus by blur, darkened to a night"""
    w = 2592 if name in BROAD else W
    a = bg(name, w, H)
    if night is not None:
        a = a * np.float32(night)
    if look is not None or w > W:
        a = view(a, *(look or (w / 2, H / 2, 1.0)))
    return (cv2.GaussianBlur(a, (0, 0), blur) if blur else a).astype(np.float32)


GRASS = ("plain", "tree")


@functools.lru_cache(4)
def meadow(name, look, sky):
    """1 where painted grass is free to move, more of it near us; 0 in the sky and on the snow between it"""
    a = picture(name, look)
    m = sm(0.24, 0.42, cv2.GaussianBlur(1 - a.min(2) / np.maximum(a.max(2), 1e-3), (0, 0), 5)).astype(np.float32)
    m = cv2.GaussianBlur(cv2.erode(m, np.ones((17, 17), np.uint8)), (0, 0), 12)
    return m * np.clip((Y_ - sky - 20) / (H - sky), 0, 1) ** 0.8


def drift(a, C, A, foot, sink=7.0, dark=0.75, lean=0.7, squash=0.16, seed=1, tint=BLUE):
    """a character set down in snow: its blue shadow, the dent it makes, and the snow back over its feet"""
    k = np.arange(W, dtype=np.float32)
    edge = foot - sink + 2.2 * np.sin(k / 37 + seed) + 1.6 * np.sin(k / 13 + 2 * seed) + 1.0 * np.sin(k / 5.3)
    s = shadow(A, foot, lean, squash, 5.0)
    near = cv2.GaussianBlur(np.roll(A, 9, 0) * (Y_ > foot - 46), (0, 0), 8)
    s = np.clip(np.maximum(s, 0.9 * near), 0, 1) * sm(foot - 60, foot - 30, Y_)
    g = (a * (1 - dark * s[..., None] * (1 - tint))).astype(np.float32)
    lip = sm(-2.0, 2.0, Y_ - edge[None]).astype(np.float32)
    return over(over(g, C, A), g, lip)


class Scene:
    PIC, LOOK, BLUR, SHADE = "plain", None, 0.0, None
    AT, M, LENS, DOWN = (960, 880), 520, 50, 5
    SUN, SNOWY, SKYLINE = DAY, False, 560  # SKYLINE: where the ground of the picture ends, no shadow falls above it
    WHO, ROWS = (), ()  # makers of the cast; (layer, ("kid", ..), depth in units, (every how many drawings))
    LENSMOVE = None  # [(frame, (cx, cy, z)), ..]
    AIR = (-0.9, 0.3, 0.0)
    BLADE, SINK, DARK, PRE = 26, 7, 0.42, 24
    SOFT = {}  # {layer: how many pixels out of focus}
    STILL = 1.5  # pixels: what has moved less than this since its last drawing is held, not drawn again

    def wind(s, t):
        return np.array(s.AIR) * (1 + 0.45 * math.sin(t * 1.9) + 0.25 * math.sin(t * 4.3 + 1))

    def play(s, f):
        return {}

    # places ---------------------------------------------------------------------------------------
    def xy(s, x, y=0.0, z=0.0):
        """a place of the set -> pixel"""
        a, d = math.radians(s.DOWN), W * s.LENS / 36 / s.M
        k = s.M * d / (d + y * math.cos(a) - z * math.sin(a))
        return s.AT[0] + x * k, s.AT[1] - (y * math.sin(a) + z * math.cos(a)) * k

    def foot(s, y):
        return s.xy(0, y)[1]

    def big(s, y=0.0):
        """pixels of a unit at depth y"""
        d = W * s.LENS / 36 / s.M
        return s.M * d / (d + y * math.cos(math.radians(s.DOWN)))

    # drawing ----------------------------------------------------------------------------------------
    def set(s):
        st = Stage(*[w() for w in s.WHO])
        st.aim(s.AT, s.M, s.LENS, s.DOWN)
        return st

    def cels(s, h):
        st, last = s.set(), {}
        for f in range(-s.PRE, s.n):
            q = s.play(f)
            for n, p in st.cast.items():
                st.pose(p, q[n](st) if callable(q[n]) else q[n])
            for g in st.hangs:
                if g.name == "tail":
                    g.short = max(0.08, (g.pup.now or {}).get("out", 1.0))
            st.step(1 / 24, s.wind(f / 24))
            if f < 0 or f % 2:
                continue
            for name, who, y, *k in s.ROWS:
                k = k[0] if k else 1
                if (f // 2) % k == 0 and s.seen(name, f):
                    s.ink(h, st, last, name, who, f // 2)

    def ink(s, h, st, last, name, who, i):
        """drawing i of a layer: made anew if something in it has moved, else the last one once more"""
        if "mine" in vars(h) or os.environ.get("ONLY"):  # a still wants this very one
            if h.mine(name, i):  # it may be a second name of another drawing, whose place in the picture must not change with it
                for e in ("_g.png", ".crop", ".png"):
                    q = cpath(s.name, name, i) + e
                    os.path.exists(q) and os.remove(q)
            st.show(*[w + "." for w in who])
            h.draw(st, name, i, s.SUN)
            return st.show()
        m, o = s.mark(st, who), last.get(name)
        if o is None or len(o[1]) != len(m) or np.abs(m - o[1]).max() > s.STILL:
            o = last[name] = (i, m, o[2] + 1 if o else 0)
        p, src = cpath(s.name, name, i), cpath(s.name, name, o[0])
        done = os.path.exists(p + ".png") and (i == o[0] or (os.path.exists(src + ".png") and os.path.samefile(p + ".png", src + ".png")))
        if o[2] % h.n != h.k or (done and not FORCE and os.path.getmtime(p + ".png") >= h.born):
            return
        if i == o[0]:
            st.show(*[w + "." for w in who])
            for e in ("_g.png", ".crop", ".png"):  # it may be a second name of another drawing
                os.path.exists(p + e) and os.remove(p + e)
            st.draw(p, s.SUN)
            print(f"{s.name} {name} {i} {time.time() - h.t:.0f}s", flush=True)
            return st.show()
        for e in ("_g.png", ".crop", ".png"):
            os.path.exists(p + e) and os.remove(p + e)
            os.path.exists(src + e) and os.link(src + e, p + e)

    def mark(s, st, who):
        """where everything of a layer is, in pixels"""
        v = []
        for n in who:
            p = st.cast[n]
            for T in p.W.values():
                v += [T[:3, 3] * s.M, T[:3, :3] * 0.2 * s.M]
            if "root" in p.W:  # a foot that is lifted while the body stands still: no joint shows that either
                for *q, lean in (p.now or {}).get("paws") or ():
                    v += [p.W["root"][:3, :3] @ q * s.M, [lean * 0.3]]
            for k, x in sorted((p.now or {}).items()):  # eyes, brows, clothes: all that no joint shows
                if k not in p.W and k not in ("at", "turn", "z", "paws") and isinstance(x, (int, float, np.number, tuple, list, np.ndarray)):
                    try:
                        v.append(np.asarray(x, float) * 60)
                    except (TypeError, ValueError):
                        pass
            v += [g.P * s.M for g in st.hangs if g.pup is p]
        return np.concatenate([np.ravel(x) for x in v])

    def seen(s, name, f):
        """False while a layer is not in the picture"""
        return True

    def layer(s, name, f, k=1):
        C, A = cel(s.name, name, f // 2 // k * k)
        if name in s.SOFT:
            B = cv2.GaussianBlur(np.dstack([C * A[..., None], A]), (0, 0), s.SOFT[name])
            C, A = B[..., :3] / np.maximum(B[..., 3:], 1e-3), B[..., 3]
        return (C * MOON if s.SUN["amb"] == NIGHT["amb"] else C), A

    # shooting ------------------------------------------------------------------------------------------
    BREEZE = 6.0  # pixels that the wind moves the nearest grass of the painting

    def back(s, f):
        a = picture(s.PIC, s.LOOK, s.BLUR, s.SHADE)
        if s.PIC not in GRASS or s.BLUR > 4 or not s.BREEZE:
            return a
        to = 1 if s.AIR[0] > 0 else -1
        lit = 1 + (gusts(f / 24, 0.11, to) - 1) * sm(s.SKYLINE, s.SKYLINE + 70, Y_)[..., None]
        return sway(a, f / 24, meadow(s.PIC, s.LOOK, s.SKYLINE), s.BREEZE, to) * lit

    def under(s, a, f):
        return a

    def over(s, a, f):
        return a

    def plant(s, a, C, A, y, f, name=""):
        foot = s.foot(y)
        if s.SNOWY:
            return drift(a, C, A, foot, s.SINK, s.DARK + 0.33, seed=len(name))
        return stand(a, C, A, [0, W], [s.SKYLINE, s.SKYLINE], foot, s.BLADE, s.SINK, s.DARK, t=f / 24, to=-1 if s.AIR[0] < 0 else 1)

    def between(s, a, name, f):
        """something behind the layer of this name"""
        return a

    def shoot(s, f):
        a = s.under(s.back(f), f)
        for name, who, y, *k in s.ROWS:
            a = s.between(a, name, f)
            if s.seen(name, f - f % 2):  # drawings change on even frames, layers too
                a = s.plant(a, *s.layer(name, f, k[0] if k else 1), y(f) if callable(y) else y, f, name)
        a = s.over(a, f)
        if s.LENSMOVE:
            a = view(a, *path(s.LENSMOVE, f))
        return bloom(a, 0.86, 0.2)


# acting -------------------------------------------------------------------------------------------------
def stay(base, x=0.0, y=0.0, heading=90, **more):
    """a pose of the kit at a place"""
    return dict(POSES[base], at=(x, y, 0), turn=(0, 0, heading), **more)


def worn(p, **more):
    """the same in the fleece, its tail hidden"""
    return dict(p, **{**dict(coat=1.0, hood=1.0, out=0.0), **more})


def mix(a, b, u):
    """from pose a to pose b with everything it has, the paws too, wherever they are"""
    return dict(a, **{n: lerp(a[n], b[n], float(u)) for n in STAND if n != "legs"})


def alive(p, f, seed=0, k=1.0):
    """nobody holds quite still: breath, and an ear now and then"""
    t = f / 24 + seed * 1.7
    e = max(0.0, math.sin(t * 1.3 + seed)) ** 24
    return add(p, z=0.006 * k * math.sin(t * 2.2), ears=0.25 * e, head=(0.8 * k * math.sin(t * 2.2 - 0.8), 0, 0))


def asleep(p, f, seed=0):
    """only the breath"""
    return add(p, z=0.014 * breath(f / 24 + seed * 0.8))


def graze(x, y, heading, f, seed=0):
    """head in the grass: it nibbles, and takes a step with its head now and then"""
    t = f / 24 + seed * 2.3
    return stay("graze", x, y, heading, head=(3 * math.sin(t * 9) * (math.sin(t * 1.1) > -0.4), 0, 5 * math.sin(t * 0.9)), neck=(1.5 * math.sin(t * 1.7), 0, 6 * math.sin(t * 0.7 + seed)))


def in_mouth(st):
    """the place and the turn of something the fox holds in its mouth"""
    k = st.cast["kid"]
    return k.W["head"] @ T(*k.mouth[1]) @ T(s=1 / 0.42)


def flakes(a, f, near=False, wind=-26.0, n=None, op=0.8, seed=6, fall=62.0, tone=(0.97, 0.98, 1.0)):
    size, u, v = ((3.0, 7.0), 1.8, 1.5) if near else ((0.9, 3.4), 1, 1)
    _, A = fx.snow(f / 24, n or (30 if near else 220), wind * u, fall * v, seed=seed + 40 * near, size=size)
    return over(a, np.float32(tone), A, op)


SPRAY = [(0.98, 0.985, 1.0), (0.90, 0.925, 0.98), (0.78, 0.83, 0.94), (0.66, 0.72, 0.88)]  # flying snow, light to dark


def puff(f, bursts, tones=SPRAY, k=1.0, soft=2.2, wind=0.0, seed=1):
    """bursts: [(frame, x, y, strength, way)] snow that is thrown up: -> colour, alpha. way -1 left, 1 right, 0 both"""
    p = fx.Plume(seed)
    first = min(b[0] for b in bursts)
    if f < first:
        return None
    for i in range(first, f + 1):
        for b, x, y, q, way in bursts:
            j = i - b
            if 0 <= j < 5:
                e = math.exp(-j / 2.5)
                for d in (-1, 1):
                    if way == -d:
                        continue
                    p.emit(1 + (j < 2), x + d * 16 * q, y, d * 330 * q * e * k, -120 * q * e, (18 * q, 40 * q), (0.45, 0.95), 14 * q, 5 * q, 1.9, 3.4, -240 * q, 0.02, i / 24, 0.5, flat=(0.55, 0.85))
        p.step(1 / 24, wind)
    o = p.draw(f // 2 / 12)
    return fx.smoke(o, [tuple(np.multiply(c, 1.0)) for c in tones], soft=soft, calm=0.7) if o else None


def crumbs(f, bursts, g=1500.0, seed=3, tone=(0.95, 0.97, 1.0)):
    """lumps of snow or earth in flight: [(frame, x, y, how many, (vx, vy), spread, size)] -> alpha"""
    A = np.zeros((H, W), np.float32)
    r = np.random.default_rng(seed)
    for b, x, y, n, (vx, vy), spread, size in bursts:
        q = r.normal(size=(n, 4))
        s = size * r.uniform(0.35, 1.0, n)
        t = (f // 2 * 2 - b) / 24
        if t < 0 or t > 1.6:
            continue
        px = x + q[:, 2] * 8 + (vx + q[:, 0] * spread) * t
        py = y + (vy + q[:, 1] * spread * 0.7) * t + g * t * t / 2
        for i in range(n):
            if py[i] < y + 30 + 40 * abs(q[i, 3]):
                cv2.circle(A, (int(px[i] * 16), int(py[i] * 16)), int(s[i] * 16), 1.0, -1, cv2.LINE_AA, 4)
    return A


def tracks(a, pts, size=10.0, upto=1e9, dark=0.62, tint=BLUE, toes=False):
    """footprints in snow: [(x, y, scale, frame)] pixels. toes: large ones, of something with claws"""
    m = np.zeros((H, W), np.float32)
    for x, y, k, when in pts:
        if when > upto:
            continue
        r = size * k
        cv2.ellipse(m, (int(x * 16), int(y * 16)), (int(r * 16), int(r * 0.42 * 16)), 0, 0, 360, 1.0, -1, cv2.LINE_AA, 4)
        if toes:
            for i in range(-2, 3):
                cv2.ellipse(m, (int((x + i * r * 0.46) * 16), int((y - r * (0.62 - 0.05 * i * i)) * 16)), (int(r * 0.20 * 16), int(r * 0.15 * 16)), 0, 0, 360, 1.0, -1, cv2.LINE_AA, 4)
    m = cv2.GaussianBlur(m, (0, 0), 1.1)
    return a * (1 - dark * m[..., None] * (1 - tint * 0.92))
