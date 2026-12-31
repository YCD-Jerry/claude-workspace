"""Retouching: odd spots in a painting are filled softly, the painter works them out again, only those spots are pasted back.
python retouch.py fill bg14_a | paste bg14_a bg14_b
Small stray dabs are covered at once, with the bark on one side of the trunk's edge and the wood behind on the other: python retouch.py touch bg09t_a bg09t_b"""
import json, sys
import cv2, numpy as np
from briefs import BRIEFS, brief
from film import R
SPOTS = {                                     # soft: colours melted together over the patch; spot: covered from its edges
    "bg14_a": (dict(text="Golden sunrise sky with towering soft cumulus clouds, warm cream and gold where the sun touches them, lavender and blue-violet in shadow, broad calm shapes with rounded billowing edges, smooth washes of colour.", seed=9, noise=[.62, .45, .25]),
               [("spot", [(632, 282), (662, 276), (712, 292), (724, 330), (706, 348), (672, 338), (640, 318)]), ("spot", [(484, 122), (546, 116), (548, 150), (500, 152)]), ("spot", [(524, 158), (604, 142), (610, 170), (562, 186), (530, 176)]),
                ("spot", [(318, 150), (362, 146), (368, 190), (322, 192)]), ("spot", [(624, 118), (652, 118), (652, 154), (626, 154)]), ("soft", [(228, 256), (300, 240), (360, 206), (424, 210), (420, 240), (376, 252), (372, 306), (300, 316), (236, 306)])]),
}


def masks(n, h, w):
    for kind, p in SPOTS[n][1]: m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.array(p, np.int32)], 255); yield kind, m


def fill(n):
    a = cv2.imread(f"{R}/paint/{n}.png"); h, w = a.shape[:2]
    for kind, m in masks(n, h, w):
        if kind == "spot": b = cv2.inpaint(a, m, 9, cv2.INPAINT_TELEA)
        else: k = cv2.GaussianBlur((m > 0).astype(np.float32), (0, 0), 26)[..., None]; b = (cv2.GaussianBlur(a.astype(np.float32) * (m > 0)[..., None], (0, 0), 26) / np.maximum(k, 1e-3)).clip(0, 255).astype(np.uint8)
        q = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 4)[..., None]; a = (a * (1 - q) + b * q).astype(np.uint8)
    cv2.imwrite(f"{R}/paint/{n}_fill.png", a); k = dict(SPOTS[n][0]); j = brief(k.pop("text"), k.pop("seed"), w, h, **k)
    json.dump(dict(j, name=n[:-1] + chr(ord(n[-1]) + 1), init=f"{R}/paint/{n}_fill.png"), open(f"{R}/queue/retouch_{n}.json", "w"))


def paste(n, new):
    a, b = (cv2.imread(f"{R}/paint/{k}.png").astype(np.float32) for k in (n, new)); q = np.zeros(a.shape[:2], np.float32)
    for _, m in masks(n, *a.shape[:2]): q = np.maximum(q, cv2.GaussianBlur(cv2.dilate(m, np.ones((9, 9), np.uint8)).astype(np.float32) / 255, (0, 0), 5))
    d = cv2.GaussianBlur((a - b) * (1 - q)[..., None], (0, 0), 18) / np.maximum(cv2.GaussianBlur(1 - q, (0, 0), 18), .05)[..., None]          # the painter's drift in tone taken back
    cv2.imwrite(f"{R}/paint/{new}.png", (a * (1 - q[..., None]) + (b + d) * q[..., None]).clip(0, 255).astype(np.uint8))



# bg09t_a, in quarters of a pixel from (121, 454): the trunk's right edge, then a wire, two white balls and a loop on it
EDGE = [(580, -40), (572, 20), (553, 180), (543, 270), (532, 360), (520, 480), (514, 600), (500, 720), (488, 800), (487, 850), (474, 920), (460, 980), (449, 1040), (446, 1090), (456, 1130), (460, 1170), (440, 1300)]
DABS = [[(392, 392), (390, 366), (470, 292), (560, 242), (622, 226), (638, 250), (560, 276), (484, 322), (424, 388)], [(404, 560), (424, 538), (436, 470), (456, 434), (470, 440), (462, 480), (452, 536), (480, 560), (482, 600), (462, 618), (436, 620), (408, 600)],
        [(470, 930), (490, 934), (502, 976), (488, 1016), (462, 1046), (448, 1034), (468, 1000), (478, 970)], [(384, 1106), (408, 1092), (444, 1096), (446, 1140), (424, 1160), (392, 1166), (380, 1140)], [(3772, -1128), (3856, -1128), (3856, -1024), (3772, -1024)]]


def touch(n, new):
    a = cv2.imread(f"{R}/paint/{n}.png"); h, w = a.shape[:2]; P = lambda p: [(np.array(p) / 4 * 16 + np.array([121, 454]) * 16).astype(np.int32)]; m = np.zeros((h, w), np.uint8); t = m.copy()
    for p in DABS: cv2.fillPoly(m, P(p), 255, shift=4)
    cv2.fillPoly(t, P([(-400, -40)] + EDGE + [(-400, 1300)]), 255, cv2.LINE_AA, shift=4); m = cv2.dilate(m, np.ones((3, 3), np.uint8)); out = a.astype(np.float32); near = cv2.dilate(m, np.ones((41, 41), np.uint8)) > 0
    side = [cv2.inpaint(a, np.where((m > 0) | (near & q), 255, 0).astype(np.uint8), 5, cv2.INPAINT_TELEA).astype(np.float32) for q in (t < 200, t > 55)]; k = t[..., None] / np.float32(255); f = side[0] * k + side[1] * (1 - k)
    g = np.random.default_rng(3).normal(size=(h, w)).astype(np.float32); f += (cv2.GaussianBlur(g, (0, 0), .8, sigmaY=5) * 34)[..., None]                    # a few dry strokes along the grain
    q = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), .8)[..., None]; cv2.imwrite(f"{R}/paint/{new}.png", (out * (1 - q) + f * q).clip(0, 255).astype(np.uint8))


if __name__ == "__main__": globals()[sys.argv[1]](*sys.argv[2:])
