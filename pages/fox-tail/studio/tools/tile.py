"""tile.py out.jpg cols width img [img ..]: pictures on one page"""
import sys, cv2, numpy as np
out, cols, w, *P = sys.argv[1:]
cols, w = int(cols), int(w)
q = []
for p in P:
    a = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if a is None: print('no', p); continue
    if a.ndim == 3 and a.shape[2] == 4:
        k = a[..., 3:] / 255.; a = (a[..., :3] * k + 128 * (1 - k)).astype(np.uint8)
    a = cv2.resize(a, (w, a.shape[0] * w // a.shape[1]), interpolation=cv2.INTER_AREA)
    q.append(a)
h = max(a.shape[0] for a in q)
q = [np.pad(a, ((0, h - a.shape[0]), (0, 0), (0, 0))) for a in q]
q += [np.zeros_like(q[0])] * (-len(q) % cols)
cv2.imwrite(out, np.vstack([np.hstack(q[i:i + cols]) for i in range(0, len(q), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
