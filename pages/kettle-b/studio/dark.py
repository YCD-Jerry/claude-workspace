"""day.png -> day_dark.png: the same window an hour earlier, roughly, for the painter to melt together (brief "dawn").  ./py dark.py"""

import cv2, numpy as np
from comp import PAINT, H, W, sm, over, patch
from film import bg

a = bg("day")
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
l = a @ np.float32([0.3, 0.59, 0.11])
pane = patch((283, 222), (916, 222), (916, 1412), (262, 1412), (268, 1000), (283, 600))
sky = pane * sm(0.62, 0.72, l) * (Y < 925)
sky = cv2.GaussianBlur(cv2.medianBlur((sky * 255).astype(np.uint8), 5).astype(np.float32) / 255, (0, 0), 1.0)
# in the room: the lit boards are brought down to those in the shade, then all goes blue
k = np.clip(0.52 / np.maximum(cv2.GaussianBlur(l, (0, 0), 30), 0.3), 0.5, 1)[..., None]
g = l[..., None]
room = (a * 0.45 + g * 0.55) * k * np.float32([0.50, 0.62, 0.84])
land = (a * 0.5 + g * 0.5) * np.float32([0.40, 0.53, 0.72])
b = over(room, land, pane)
ys = (222, 420, 640, 780, 850, 920)
c = np.stack([np.interp(Y[:, 0], ys, [v[i] for v in ((.20, .29, .47), (.26, .37, .55), (.40, .49, .64), (.60, .59, .67), (.80, .67, .64), (.90, .72, .62))]) for i in range(3)], -1)[:, None].astype(np.float32)
d = (l - cv2.GaussianBlur(l, (0, 0), 25))[..., None] * 0.7
b = over(b, np.broadcast_to(c, a.shape) + d, sky)
cv2.imwrite(f"{PAINT}/day_dark.png", cv2.copyMakeBorder(cv2.resize((b[..., ::-1].clip(0, 1) * 255).astype(np.uint8), (640, 1138), interpolation=cv2.INTER_AREA), 7, 7, 0, 0, cv2.BORDER_REPLICATE))
