"""The closing title: the X logo and a handle written with a brush, centre lines with pressure."""
import numpy as np, cv2

# brush letters: (advance, [(points, pressure along the stroke)]); x-height 40, baseline 76, descender 99
HAND = {
    "@": (88, [([(50, 47), (39, 41), (28, 47), (24, 59), (30, 69), (41, 66), (49, 54)], [.7, .75, .85, .9, .85, .7, .6]),
               ([(52, 41), (50, 57), (53, 68), (62, 68), (71, 58), (73, 43), (63, 25), (43, 16), (21, 23), (7, 44), (8, 70), (25, 89), (47, 93), (64, 87)], [.9, .85, .75, .7, .75, .8, .8, .75, .8, .9, .9, .8, .7, .25])]),
    "y": (48, [([(4, 40), (11, 57), (20, 73)], [1.0, .85, .7]), ([(38, 39), (30, 60), (19, 83), (4, 99)], [1.0, .85, .75, .22])]),
    "c": (45, [([(36, 47), (25, 40), (11, 46), (5, 59), (11, 72), (23, 76), (38, 69)], [1.0, .75, .85, .95, .85, .75, .25])]),
    "d": (52, [([(36, 47), (24, 40), (10, 46), (5, 59), (10, 72), (21, 76), (32, 69), (38, 57)], [.75, .75, .85, .95, .85, .75, .7, .6]), ([(39, 9), (38.5, 36), (39, 62), (44, 76)], [1.0, .85, .85, .6])]),
    "j": (30, [([(16, 40), (16.5, 66), (14, 88), (5, 99), (-5, 95)], [1.0, .85, .8, .65, .22]), ([(15.5, 22), (17.5, 25)], [1.05, 1.1])]),
    "r": (39, [([(7, 39), (8, 57), (7, 76)], [1.0, .85, .9]), ([(8, 56), (15, 45), (25, 40), (34, 44)], [.55, .7, .85, .95])])}
# outline of the X logo in its 24 x 24 box, and the slot in its broad bar
XLOGO = [[(18.901, 1.153), (22.581, 1.153), (14.541, 10.343), (24, 22.846), (16.594, 22.846), (10.794, 15.262), (4.156, 22.846), (.474, 22.846), (9.074, 13.016), (0, 1.154), (7.594, 1.154), (12.837, 8.086)],
         [(17.61, 20.644), (19.649, 20.644), (6.486, 3.24), (4.298, 3.24)]]


def spline(P, n=160):
    P = np.array(P, float); P = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); o = []
    for i in range(1, len(P) - 2):                                                       # centripetal Catmull-Rom
        p0, p1, p2, p3 = P[i - 1:i + 3]; t0 = 0; t1 = t0 + np.linalg.norm(p1 - p0) ** .5; t2 = t1 + np.linalg.norm(p2 - p1) ** .5; t3 = t2 + np.linalg.norm(p3 - p2) ** .5; t = np.linspace(t1, t2, n)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1; a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2; a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2; b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3; o.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    return np.concatenate(o)


def handle(text="@ycdjry", size=92, w=7.6, seed=3, logo=64, space=30):
    """alpha mask of the X logo and a brush-written handle, `size` px per 100 units"""
    S = 4; k = size * S / 100; W, H = int((logo + space + sum(HAND[c][0] for c in text) + 8) * k), int(108 * k); m = np.zeros((H, W), np.uint8); g = np.random.default_rng(seed)
    cv2.fillPoly(m, [np.int32((np.array(q) * logo / 24 + [4, 80 - logo]) * k * 16) for q in XLOGO], 255, cv2.LINE_AA, 4); x0 = 4 + logo + space
    for c in text:
        for P, q in HAND[c][1]:
            L = spline(P); q = np.interp(np.linspace(0, len(P) - 1, len(L)), range(len(P)), q); n = np.linspace(0, 1, len(L)); wob = np.interp(n, np.linspace(0, 1, 14), g.normal(0, .045, 14)); r = w * .5 * (q + wob) * k; r[:40] *= np.linspace(.55, 1, 40)
            for (x, y), a in zip((L + [x0, 4]) * k, r): cv2.circle(m, (int(x * 16), int(y * 16)), int(max(a, .6) * 16), 255, -1, cv2.LINE_AA, 4)
        x0 += HAND[c][0]
    m = m.astype(np.float32) / 255; n = cv2.GaussianBlur(g.normal(size=m.shape).astype(np.float32), (0, 0), 2.2 * S); n /= n.std(); e = cv2.GaussianBlur(m, (0, 0), 1.3 * S); m = np.clip((e + n * .035 - .5) * 6 + .5, 0, 1)      # soft paper edge
    return cv2.resize(m, (W // S, H // S), interpolation=cv2.INTER_AREA)


if __name__ == "__main__": import sys; cv2.imwrite(sys.argv[1], (255 - handle(size=220) * 225).astype(np.uint8))
