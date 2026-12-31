"""Repairs to a painting, spot by spot, instead of throwing it away. Spots are x,y,r in the 1920 x 1080 frame, as film.py grid shows them.

  python retouch.py cover valley 1580,112,24 1536,182,20     small stray dabs are closed from their edges, at once
  python retouch.py redo valley 640,300,160                  larger mistakes: melted into soft colour, then the painter works the picture out again ..
  python retouch.py paste valley                             .. and, when valley_redo.png is there, only the spots are pasted back
The first version stays in paint/raw/."""

import json, os, shutil, sys
import cv2, numpy as np
from comp import R, PAINT, W, H


def load(n):
    os.makedirs(f"{PAINT}/raw", exist_ok=True)
    p, j = f"{PAINT}/{n}.png", f"{PAINT}/{n}.jpg"
    if not os.path.exists(p):
        cv2.imwrite(p, cv2.imread(j))  # a png goes before a jpg from here on
    if not os.path.exists(f"{PAINT}/raw/{n}.png"):
        shutil.copy(p, f"{PAINT}/raw/{n}.png")
    a = cv2.imread(p).astype(np.float32)
    h, w = a.shape[:2]
    s = max(W / w, H / h)
    return a, lambda q: ((q[0] + (w * s - W) / 2) / s, (q[1] + (h * s - H) / 2) / s, q[2] / s)


def mask(a, S):
    m = np.zeros(a.shape[:2], np.uint8)
    for x, y, r in S:
        cv2.circle(m, (round(x), round(y)), max(2, round(r)), 255, -1, cv2.LINE_AA)
    return m


def cover(n, *spots):
    a, to = load(n)
    m = mask(a, [to([float(v) for v in q.split(",")]) for q in spots])
    b = cv2.inpaint(a.astype(np.uint8), (m > 0).astype(np.uint8), 7, cv2.INPAINT_TELEA).astype(np.float32)
    g = np.random.default_rng(3).normal(size=m.shape).astype(np.float32)
    b += (cv2.GaussianBlur(g, (0, 0), 1.2, sigmaY=3) * 12)[..., None]
    q = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.2)[..., None]
    cv2.imwrite(f"{PAINT}/{n}.png", (a * (1 - q) + b * q).clip(0, 255).astype(np.uint8))
    print("covered", len(spots), "spots on", n)


def redo(n, *spots):
    from briefs import BRIEFS

    a, to = load(n)
    S = [to([float(v) for v in q.split(",")]) for q in spots]
    m = mask(a, S)[..., None] > 0
    s = max(r for *_, r in S) * 0.45
    b = cv2.GaussianBlur(a * m, (0, 0), s) / np.maximum(cv2.GaussianBlur(m.astype(np.float32), (0, 0), s), 1e-3)[..., None]
    q = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 4)[..., None]
    f = f"{R}/cache/{n}_fill.png"
    os.makedirs(f"{R}/cache", exist_ok=True)
    os.makedirs(f"{R}/queue", exist_ok=True)
    cv2.imwrite(f, (a * (1 - q) + b * q).clip(0, 255).astype(np.uint8))
    json.dump(S, open(f"{R}/cache/{n}_spots.json", "w"))
    j = dict(BRIEFS[n], name=f"{n}_redo", init=f, noise=[0.62, 0.45, 0.25], h=a.shape[0], w=a.shape[1])
    j["seed"] += 1
    json.dump(j, open(f"{R}/queue/{n}_redo.json", "w"))
    print("queued; then: python retouch.py paste", n)


def paste(n):
    a, _ = load(n)
    b = cv2.imread(f"{PAINT}/{n}_redo.png").astype(np.float32)
    q = cv2.GaussianBlur(
        cv2.dilate(mask(a, json.load(open(f"{R}/cache/{n}_spots.json"))), np.ones((9, 9), np.uint8)).astype(np.float32) / 255, (0, 0), 5
    )
    # the painter's drift in tone taken back
    d = cv2.GaussianBlur((a - b) * (1 - q)[..., None], (0, 0), 18) / np.maximum(cv2.GaussianBlur(1 - q, (0, 0), 18), 0.05)[..., None]
    cv2.imwrite(f"{PAINT}/{n}.png", (a * (1 - q[..., None]) + (b + d) * q[..., None]).clip(0, 255).astype(np.uint8))
    print("pasted", n)


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
