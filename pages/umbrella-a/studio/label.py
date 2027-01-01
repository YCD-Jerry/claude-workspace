"""Words and pictures on the skin of things: a sign, a book cover, the name on a tin, the print on a shirt, a phone that shows something.
They take the light of what they are on, and may be seen from as near as you like. Call it after the last join().

  label(board, "小卖部", at=(0, -.03, 0), wide=.8, col=(70, 48, 44))       words on a flat board that faces -Y. at: the middle, on its surface
  label(tin, "logo.png", at=(0, -.05, .06), wide=.07, roll=.05)            a picture beside this file, rolled round an upright tin of radius .05
  label(m, "7", at=(0, -.12, .05), wide=.1, on=W["chest"], deep=.05)       on a live part, whose points are in the world: on this joint, wherever it goes"""

import functools, os
import numpy as np, cv2
from rig import rot

HERE = os.path.dirname(os.path.abspath(__file__))


def words(txt, col=(60, 44, 44), font=None, size=220):
    """lettering as a picture with alpha, cut close. Lines are parted by \\n"""
    from PIL import Image, ImageDraw
    from comp import typeface

    F = typeface(txt.replace("\n", ""), font, size)
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    a, b, c, e = d.multiline_textbbox((0, 0), txt, F, spacing=size * 0.25, align="center")
    im = Image.new("L", (int(c - a) + 8, int(e - b) + 8))
    ImageDraw.Draw(im).multiline_text((4 - a, 4 - b), txt, 255, F, spacing=size * 0.25, align="center")
    im = np.asarray(im)
    return np.dstack([np.full_like(im, v) for v in col] + [im])


@functools.lru_cache(64)
def _steps(pic, col, font):
    """the picture and its halves, colours multiplied by alpha"""
    if isinstance(pic, str):
        p = next((p for p in (pic, os.path.join(HERE, pic)) if os.path.isfile(p)), None)
        if p is None and os.path.splitext(pic)[1].lower() in (".png", ".jpg", ".jpeg", ".webp"):
            raise FileNotFoundError(f"label: no picture {pic} in {HERE}")
        a = words(pic, col, font) if p is None else cv2.imread(p, cv2.IMREAD_UNCHANGED)
        if a is None:
            raise ValueError(f"label: {p} is no picture OpenCV can read")
        if p is not None:
            a = cv2.cvtColor(a, cv2.COLOR_GRAY2BGR) if a.ndim == 2 else a
            a = np.dstack([a[..., 2::-1], a[..., 3:]])
    else:
        a = np.frombuffer(pic[0], np.uint8).reshape(pic[1])
    a = np.dstack([a[..., :3], a[..., 3] if a.shape[2] > 3 else np.full(a.shape[:2], 255, np.uint8)])
    a = np.float32(a)
    a[..., :3] *= a[..., 3:] / 255
    L = [a]
    while min(L[-1].shape[:2]) > 8:
        L.append(cv2.resize(L[-1], (L[-1].shape[1] // 2, L[-1].shape[0] // 2), interpolation=cv2.INTER_AREA))
    return [np.uint8(np.round(x)) for x in L]


def label(m, pic, at=(0, 0, 0), turn=(0, 0, 0), wide=1.0, roll=None, deep=None, on=None, col=(60, 44, 44), font=None, glow=0.0):
    """pic: a file, an array (RGB or RGBA, 0..255), or words. turn: from facing -Y. wide: its width, the height follows. roll: the radius of an upright round thing it bends round.
    deep: how far the skin may lie before or behind it and still take it (default wide / 50, more on a belly). glow: 1 shines by itself, a screen, a neon sign. Returns m"""
    if not isinstance(pic, str):
        pic = np.ascontiguousarray(pic, np.uint8)
        pic = (pic.tobytes(), pic.shape)
    L, old, c = _steps(pic, tuple(col), font), m.brush, np.asarray(at, float)
    R = rot(*turn)[:3, :3]
    U, N, V = R[:, 0].copy(), -R[:, 1], R[:, 2].copy()
    h, w = L[0].shape[:2]
    high, deep = wide * h / w, wide / 50 if deep is None else deep
    I = None if on is None else np.linalg.inv(np.asarray(on, float))

    def brush(P, C, lum, px, scene):
        C = C if old is None else old(P, C, lum, px, scene)
        d = (P if I is None else P @ I[:3, :3].T + I[:3, 3]) - c
        u, v, n = d @ U, d @ V, d @ N
        if roll:
            u, n = np.arctan2(u, n + roll) * roll, np.where(n > -roll, np.hypot(u, n + roll) - roll, 9e9)
        x, y = u / wide + 0.5, 0.5 - v / high
        i = np.flatnonzero((np.abs(n) < (0.35 * roll if roll else deep)) & (x > 0) & (x < 1) & (y > 0) & (y < 1))
        if not len(i):
            return C
        fine = float(np.median(px[i])) * (1 if I is None else np.linalg.norm(I[:3, 0])) * w / wide  # pixels of the picture under one of the drawing
        a = L[int(np.clip(round(np.log2(max(fine, 1e-9))), 0, len(L) - 1))]
        k = -(-len(i) // 1024) * 1024
        X, Y = (np.resize(np.float32(q[i] * s - 0.5), k).reshape(-1, 1024) for q, s in ((x, a.shape[1]), (y, a.shape[0])))
        q = np.float32(cv2.remap(a, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)).reshape(-1, 4)[: len(i)]
        C = np.array(C)
        C[i] = C[i] * (1 - q[:, 3:] / 255) + q[:, :3] * (np.asarray(lum)[i] * (1 - glow) + glow)
        return C

    m.brush = brush
    return m
