"""Every effect at settings that have been judged good, each as short as it can be. Copy from here, then change place and timing, not the nature of it.

  python recipes.py [name ..]      draws them over the sample's paintings -> work/look/recipes.png

a is the picture so far, f the frame. The places are those of a frame of 1920 x 1080: give your own. A cut runs its simulation once and keeps p.draw(..) of every second frame."""

import functools, math, os, sys
import cv2, numpy as np
import fx
from comp import H, R, W, Track, beams, bloom, over, patch, screen, shadow, sm, streaks, view
from film import bg
from light import halo, lamplight, pool, strokes

# dust, steam, blast in sunlight: four flat tones, light to dark
SUNLIT = [
    (1.0, 0.95, 0.83),
    (0.95, 0.84, 0.73),
    (0.80, 0.745, 0.72),
    (0.655, 0.64, 0.685),
]
# chimney smoke: warmer and darker than painted clouds, or it is lost among them
SMOKE = [
    (0.99, 0.965, 0.92),
    (0.90, 0.875, 0.86),
    (0.76, 0.75, 0.78),
    (0.62, 0.63, 0.70),
]
NIGHT = np.float32([0.20, 0.27, 0.46])  # times a day painting = that place at night
HILL = (
    (0, 940),
    (400, 895),
    (700, 838),
    (1000, 785),
    (1267, 740),
    (1500, 698),
    (1920, 652),
    (1920, 1080),
    (0, 1080),
)  # the crest of its hill, measured with film.py grid


def grass(a):
    """what the light may fall on: the hill, and along its crest only what has the colour of grass. A straight edge there would give everything away"""
    hill = lambda d: patch(*[(x, y + d * (y < 1080)) for x, y in HILL])
    return np.maximum(hill(26), hill(-44) * sm(0.14, 0.24, a[..., 1] - a[..., 2]))


def run(p, f, emit, wind=0.0, pre=0):
    for i in range(-pre, f + 1):
        emit(i, i / 24)
        p.step(1 / 24, wind)
    return p.draw(f // 2 / 12)


def landing(a, f, x=960, y=930):
    """a great weight comes down, or a blast hits the ground: a low wave runs out to both sides. few big puffs, flat ones"""
    p = fx.Plume(1)

    def emit(i, t):
        k = math.exp(-i / 6)
        for d in (-1, 1) * (0 <= i < 12):
            p.emit(4, x + d * 130, y, d * 1050 * k, -26 * k, (62, 128), (1, 2.1), 120, 9, 2.2, 2.2, 12, 0.08, t, 0.55, flat=(0.48, 0.76))
            p.emit(
                2, x + d * 60, y - 10, d * 300 * k, -190 * k, (60, 120), (0.9, 1.8), 90, 12, 1.9, 2.4, 16, 0.08, t, 0.5, flat=(0.62, 0.88)
            )

    return over(a, *fx.smoke(run(p, f, emit), SUNLIT, soft=2.8, calm=0.75))


def steam(a, f, x=1000, y=800):
    """a chimney, a kettle, a warm spring: one puff a drawing, born small and out of sight, it climbs, swells and leans with the wind"""
    p = fx.Plume(2)
    g = np.random.default_rng(3)
    emit = lambda i, t: (
        i % 2 == 0
        and p.emit(1, x, y, 10 + g.normal() * 14, -260 - 60 * g.random(), (30, 46), (2.4, 3.8), 7, 5, 3.0, 0.55, 6, 0.06, t, 0.10)
    )
    return over(a, *fx.smoke(run(p, f, emit, 110, 80), SMOKE, soft=1.8, calm=0.7), 0.95)


def launch(a, f, x=960, y=430, r=62):
    """an engine: the flame begins inside the mouth and is white there, the lip is drawn over it, the smoke is born where the flame ends. r: radius of the mouth"""
    p = fx.Plume(4)

    def emit(i, t):
        p.emit(3, x, y + r * 8, 0, 560, (0.8 * r, 1.5 * r), (0.5, 1.0), r * 0.8, r * 0.5, 1.9, 2.4, 60, 0.06, t, 0.35)
        [
            p.emit(2, x + d * r * 2, 960, d * 760, -34, (60, 120), (0.8, 1.7), 90, 8, 2.3, 2.7, 10, 0.10, t, 0.5, flat=(0.50, 0.78))
            for d in (-1, 1)
        ]

    a = over(a, *fx.smoke(run(p, f, emit, 0, 20), SUNLIT, soft=2.6, calm=0.75))
    C, A = fx.jet(x, y - r * 0.5, 0, 1, r * 8.5, r * 0.92, r * 1.5, f // 2 / 12, hot=r * 1.8)
    a = over(a, C, A)
    a = screen(a, cv2.GaussianBlur(A, (0, 0), 60)[..., None] * np.float32([1, 0.62, 0.26]) * 0.8)
    m = np.zeros(a.shape[:2], np.float32)
    cv2.fillPoly(
        m, [np.int32([(x - r * 0.62, y - r * 2.2), (x + r * 0.62, y - r * 2.2), (x + r * 1.12, y), (x - r * 1.12, y)])], 1, cv2.LINE_AA
    )
    return over(a, np.float32([0.27, 0.25, 0.29]), m)


def soil(a, f, x0=560, x1=1360, y=250):
    """earth runs off an edge that lifts: chips and dashes, uneven along the edge, a thin veil of dust. never drops, never even rows"""
    p = fx.Soil(3)
    emit = lambda i, t: p.emit(150 + 110 * math.sin(i * 0.5), (x0, y), (x1, y - 40), (0, 40), (0.9, 6.5), t, 5, 0, 0.5)
    a = over(a, *run(p, f, emit, 0, 40))
    m = np.zeros(a.shape[:2], np.float32)
    X = np.arange(x0 - 60, x1 + 61, 12)
    cv2.fillPoly(
        m,
        [
            np.int32(
                np.r_[
                    np.c_[X, y - 40 * (X - x0) / (x1 - x0) + 14 * np.sin(X * 0.05) + 7 * np.sin(X * 0.17)], [(x1 + 60, 120), (x0 - 60, 160)]
                ]
            )
        ],
        1,
        cv2.LINE_AA,
    )
    return over(a, np.float32([0.30, 0.24, 0.22]), m)


def gust(a, f):
    """wind: a few long lines, some with a loop, and leaves that go the same way. two seconds of it, not a whole cut"""
    t = f // 2 / 12
    L = fx.Leaves(60, 5, (0, -200, W, H), (14, 34), (10, 90), (420, 760))
    a = over(a, *fx.windlines(t, 11, 3, speed=2400, length=(600, 1200), wd=5, op=0.9))
    return over(a, *L.draw(t, wrap=True))


def rain(a, f):
    """new strokes on every drawing. wash the colour out of the painting, the ground shines and splashes"""
    t = f // 2 / 12
    g = a.mean(2, keepdims=True)
    a = (a * 0.45 + g * 0.55) * np.float32([0.62, 0.70, 0.78])
    return over(
        over(a, *fx.ripples(t, [(300 + i * 170 % 1500, 900 + i * 53 % 160, i * 0.21 % 1.6, 0.8) for i in range(14)])),
        *fx.rain(t, floor=(0.7 * H, H)),
    )


def snow(a, f):
    g = a.mean(2, keepdims=True)
    return over((a * 0.4 + g * 0.6) * np.float32([0.80, 0.86, 0.95]), *fx.snow(f // 2 / 12))


def campfire(a, f, x=960, y=930):
    """a small flame is a jet that points up. It lights the ground, not the sky"""
    t = f // 2 / 12
    p = pool(x, y, 760, t, 1.9, brush=strokes(a)) * grass(a)
    a = lamplight(a * NIGHT, 0.85 * p, own=a)
    for d, z in ((-40, 0.62), (38, 0.74), (-4, 1.0)):
        a = over(a, *fx.jet(x + d, y + 6, d * 0.003, -1, 210 * z, 46 * z, 15 * z, t + d, seed=d))
    E = fx.embers(t, x, y - 60, 46)
    a = screen(a, E + cv2.GaussianBlur(E, (0, 0), 7) * 1.4)
    m = np.zeros(a.shape[:2], np.float32)
    for u, v, q, w in ((-96, 26, 60, -2), (96, 26, -60, -2), (-80, 34, 84, 36)):
        cv2.line(m, (x + u, y + v), (x + q, y + w), 1, 26, cv2.LINE_AA)
    return bloom(over(a, np.float32([0.20, 0.12, 0.11]), m), 0.8, 0.3)


def lantern(a, f, x=1180, y=600, r=30):
    """a lamp in the dark: nearly white itself, light on the ground below, warm air round it, breathing a little. For a glowing part of a character take film.glow() in place of m"""
    m = np.zeros(a.shape[:2], np.float32)
    cv2.ellipse(m, (x, y), (r, int(r * 1.35)), 0, 0, 360, 1, -1, cv2.LINE_AA)
    k = 1 + 0.05 * math.sin(f * 0.7) * math.sin(f * 0.23)
    p = pool(x, y + 330, 640, f / 24, 2.2, brush=strokes(a)) * grass(a)
    a = lamplight(a * NIGHT, 0.7 * k * p, own=a)
    pole = np.zeros(a.shape[:2], np.float32)
    cv2.polylines(
        pole, [np.int32([(x + 72, 1010), (x + 66, y - 110), (x + 40, y - 134), (x, y - 122), (x, y - r)])], False, 1, 7, cv2.LINE_AA
    )
    a = over(a, np.float32([0.13, 0.10, 0.14]), pole)
    return over(halo(a, m * k, 1, 0.6, 1.5, 5.0), np.float32([1, 0.93, 0.70]), m)


def fireflies(a, f):
    return screen(a * NIGHT, fx.fireflies(f // 2 / 12, 40, (0, 0.35 * H, W, 0.96 * H), (3.0, 7.0)))


def sunbeams(a, f):
    t = f / 24
    b = beams((260, -200), 58, 34, t, soft=14)
    return screen(
        screen(a * 0.82, b[..., None] * np.float32([1, 0.92, 0.66]) * 0.55),
        fx.motes(t, 120)[..., None] * b[..., None] * np.float32([1, 0.95, 0.8]) * 1.6,
    )


def flight(a, f):
    """torn cloud rushes past the lens: speed without a single line"""
    A, S = streaks(172, 2600, 900, 150, f / 24, 0.54, 5.0)
    return over(a, np.float32([0.98, 0.98, 1.0]) - S[..., None] * np.float32([0.20, 0.16, 0.08]), A, 0.92)


@functools.lru_cache(4)
def track(**k):
    return Track(bg("hill"), *np.array(HILL[:7], float).T, **k)


def alongside(a, f, C=None, A=None, foot=850, pace=2450, slope=0.05):
    """the camera runs beside an animal: the land behind it drifts, the ground tears past under its feet, the grass at the lens faster still.
    C, A: its cel, running on the spot: dict(gait(t, "run", size, heading=90), at=(0, 0, 0)). pace: its speed in units a second times the pixels of a unit"""
    gone, edge = pace * f / 24, foot - 36 - slope * W / 2
    a = cv2.GaussianBlur(view(a, 760 + 9 * f, 470, 1.5), (0, 0), 5, sigmaY=3)
    a = track()(a, gone, edge, 1.5, slope)
    if A is not None:
        s = shadow(A, foot + 6, 1.0, 0.10, 6) * (np.arange(len(a))[:, None] > edge + slope * np.arange(a.shape[1]) + 8)
        a = over(a * (1 - 0.42 * s[..., None]), C, A)
        a = track(seed=8, blade=40)(a, gone + 700, edge + 34, 1.5, slope)
    return track(blur=121, seed=11, blade=60, thick=6.0)(a, gone * 1.9, foot + 160, 3.0, slope)


def lake(a, f, C=None, A=None, y=600, foot=886, sun=1450, rings=()):
    """all below y becomes water and mirrors what is above it: any painting gets a lake. C, A: the cel of somebody standing in it, soles a little below foot.
    rings: [(x, y, second, strength)], one for every step"""
    t = f // 2 / 12
    a = fx.water(a, y, t, sun=sun)
    if A is not None:
        a = over(over(a, *fx.mirror(C, A, foot, t)), C, A * np.clip((foot - np.arange(len(a))[:, None]) / 2, 0, 1))
    return over(a, *fx.ripples(t, list(rings))) if len(rings) else a


ALL = dict(
    landing=("hill", 14),
    steam=("hill", 60),
    launch=("valley", 40),
    soil=("valley", 40),
    gust=("hill", 30),
    rain=("valley", 20),
    snow=("valley", 20),
    campfire=("hill", 20),
    lantern=("hill", 20),
    fireflies=("hill", 40),
    sunbeams=("valley", 20),
    flight=("valley", 20),
    alongside=("hill", 20),
    lake=("valley", 20),
)
if __name__ == "__main__":
    out = []
    for n in sys.argv[1:] or ALL:
        a_name, f = ALL[n]
        a = np.clip(globals()[n](bg(a_name).copy(), f), 0, 1)
        q = np.ascontiguousarray((cv2.resize(a, (960, 540), interpolation=cv2.INTER_AREA)[..., ::-1] * 255 + 0.5).astype(np.uint8))
        print(n, flush=True)
        for c, w in (((0, 0, 0), 5), ((255, 255, 255), 2)):
            cv2.putText(q, n, (16, 520), 0, 0.8, c, w, cv2.LINE_AA)
        out.append(q)
    c = 1 if len(out) == 1 else 2 if len(out) < 5 else 3
    out += [np.zeros_like(out[0])] * (-len(out) % c)
    os.makedirs(f"{R}/look", exist_ok=True)
    cv2.imwrite(p := f"{R}/look/recipes.png", np.vstack([np.hstack(out[i : i + c]) for i in range(0, len(out), c)]))
    print(p)
