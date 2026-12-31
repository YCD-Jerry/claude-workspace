"""The closing title, おわり, written with a brush: centre lines with pressure."""
import numpy as np, cv2

# (points, pressure along the stroke) in a 100 x 100 box per character
OWARI = [
    [([(14, 33), (34, 31), (60, 26)], [.9, .62, .8]),
     ([(38, 9), (39.5, 30), (39, 56), (37, 76), (30, 83), (20, 79), (17, 69), (26, 58), (44, 50), (64, 49), (78, 57), (80, 71), (70, 83), (54, 89)], [1.0, .85, .82, .85, .8, .7, .66, .62, .64, .74, .9, .95, .75, .25]),
     ([(68, 17), (78, 23), (87, 33)], [.55, .85, 1.0])],
    [([(31, 8), (32, 34), (31, 62), (30, 92)], [1.0, .84, .84, .95]),
     ([(12, 31), (24, 30), (39, 25), (36, 36), (24, 56), (10, 75), (16, 70), (32, 53), (50, 42), (68, 39), (82, 48), (85, 63), (76, 79), (57, 90)], [.8, .6, .85, .7, .6, .72, .5, .56, .62, .78, .95, .98, .75, .22])],
    [([(27, 17), (24, 34), (25, 50), (30, 60), (37, 49)], [.95, .85, .85, .75, .2]),
     ([(66, 10), (69, 30), (68, 52), (60, 74), (43, 94)], [1.0, .88, .86, .7, .18])]]


def spline(P, n=160):
    P = np.array(P, float); P = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); o = []
    for i in range(1, len(P) - 2):                                                       # centripetal Catmull-Rom
        p0, p1, p2, p3 = P[i - 1:i + 3]; t0 = 0; t1 = t0 + np.linalg.norm(p1 - p0) ** .5; t2 = t1 + np.linalg.norm(p2 - p1) ** .5; t3 = t2 + np.linalg.norm(p3 - p2) ** .5; t = np.linspace(t1, t2, n)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1; a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2; a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2; b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3; o.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    return np.concatenate(o)


def owari(size=92, gap=1.10, w=7.6, seed=3):
    """alpha mask of the title, `size` px per character"""
    S = 4; k = size * S / 100; W, H = int((gap * 200 + 110) * k), int(108 * k); m = np.zeros((H, W), np.uint8); g = np.random.default_rng(seed)
    for c, strokes in enumerate(OWARI):
        for P, q in strokes:
            L = spline(P); q = np.interp(np.linspace(0, len(P) - 1, len(L)), range(len(P)), q); n = np.linspace(0, 1, len(L)); wob = np.interp(n, np.linspace(0, 1, 14), g.normal(0, .045, 14)); r = w * .5 * (q + wob) * k; r[:40] *= np.linspace(.55, 1, 40)[:len(r[:40])]
            for (x, y), a in zip((L + [4 + c * 100 * gap, 4]) * k, r): cv2.circle(m, (int(x * 16), int(y * 16)), int(max(a, .6) * 16), 255, -1, cv2.LINE_AA, 4)
    m = m.astype(np.float32) / 255; n = cv2.GaussianBlur(g.normal(size=m.shape).astype(np.float32), (0, 0), 2.2 * S); n /= n.std(); e = cv2.GaussianBlur(m, (0, 0), 1.3 * S); m = np.clip((e + n * .035 - .5) * 6 + .5, 0, 1)      # soft paper edge
    return cv2.resize(m, (W // S, H // S), interpolation=cv2.INTER_AREA)


if __name__ == "__main__": import sys; cv2.imwrite(sys.argv[1], (255 - owari(220) * 225).astype(np.uint8))
