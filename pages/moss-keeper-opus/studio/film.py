"""Runner. Draws cels and shoots frames, cut by cut.

  python film.py cel c03 [worker workers]     draw the cels of a cut (skips finished ones)
  python film.py shoot c03 [first last step]  composite frames
  python film.py look c03 f [f ...]           composite single frames into look/
"""
import sys, os, time, glob, importlib, functools
if __name__ == "__main__" and len(sys.argv) > 4 and sys.argv[1] in ("cel", "shoot"):
    for k in ("OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "THREADS"): os.environ.setdefault(k, os.environ.get("PER", "2"))
import numpy as np, cv2
from comp import R, W, H, img, save

FPS = 24
CUTS = {}                         # name -> (frames, shoot function, cel function)
FORCE = bool(os.environ.get("FORCE"))


def cut(name, n):
    def deco(cls): CUTS[name] = (n, cls); cls.name = name; cls.n = n; return cls
    return deco


def cpath(c, layer, i): return f"{R}/cels/{c}/{layer}_{i:04d}"


class Hand:
    """which drawings this worker inks"""
    def __init__(s, c, k=0, n=1): s.c, s.k, s.n, s.t = c, k, n, time.time()
    def mine(s, layer, i):
        o = os.environ.get("ONLY")                       # e.g. ONLY=robot:22,bird:46 for tests
        if o and f"{layer}:{i}" not in o.split(","): return False
        return i % s.n == s.k and (FORCE or not os.path.exists(cpath(s.c, layer, i) + ".png"))
    def draw(s, st, layer, i, scene, boil=None):
        if s.mine(layer, i): st.draw(cpath(s.c, layer, i), scene, i if boil is None else boil); print(f"{s.c} {layer} {i} {time.time()-s.t:.0f}s", flush=True)


def near(c, layer, i):
    """in look mode a missing cel is replaced by the closest one drawn"""
    if os.path.exists(cpath(c, layer, i) + ".png") or "look" not in sys.argv: return i
    h = [int(os.path.basename(p)[len(layer) + 1:-4]) for p in glob.glob(f"{R}/cels/{c}/{layer}_*.png") if not p.endswith("_g.png")]; return min(h, key=lambda q: abs(q - i)) if h else i


@functools.lru_cache(24)
def cel8(c, layer, i, glow=False): return cv2.imread(cpath(c, layer, i) + ("_g" if glow else "") + ".png", cv2.IMREAD_UNCHANGED)


def cel(c, layer, i, crop=None, w=W, h=H):
    """cel as float colour and alpha, laid back at its place in the frame"""
    i = near(c, layer, i)
    a = cel8(c, layer, i)
    if a is None: raise FileNotFoundError(cpath(c, layer, i))
    if crop == "auto": crop = tuple(int(v) for v in open(cpath(c, layer, i) + ".crop").read().split())
    if crop is None or (crop[2] == w and crop[3] == h): a = a.astype(np.float32) / 255; return np.ascontiguousarray(a[..., 2::-1]), a[..., 3]
    x, y, cw, ch = crop; C = np.zeros((h, w, 3), np.float32); A = np.zeros((h, w), np.float32); x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + cw, w), min(y + ch, h)
    if y1 <= y0 or x1 <= x0: return C, A
    b = a[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32) / 255; C[y0:y1, x0:x1] = b[..., 2::-1]; A[y0:y1, x0:x1] = b[..., 3]
    return C, A


def glow(c, layer, i, crop=None, w=W, h=H):
    i = near(c, layer, i); g = cel8(c, layer, i, True); o = np.zeros((h, w), np.float32)
    if g is None: return o
    if crop == "auto": crop = tuple(int(v) for v in open(cpath(c, layer, i) + ".crop").read().split())
    if crop is None: return g.astype(np.float32) / 255
    x, y, cw, ch = crop; x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + cw, w), min(y + ch, h); o[y0:y1, x0:x1] = g[y0 - y:y1 - y, x0 - x:x1 - x] / 255.
    return o


@functools.lru_cache(12)
def bg(name, w=W, h=H):
    """background painting, cut to size: a new one from the work folder, else the one kept with the code"""
    p = [p for p in (f"{R}/paint/{name}.png", os.path.join(os.path.dirname(os.path.abspath(__file__)), "paint", name + ".png")) if os.path.exists(p)]
    if not p: raise FileNotFoundError(name)
    a = cv2.imread(p[0])
    s = max(w / a.shape[1], h / a.shape[0]); a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA)
    y, x = (a.shape[0] - h) // 2, (a.shape[1] - w) // 2; a = np.ascontiguousarray(a[y:y + h, x:x + w, ::-1]).astype(np.float32) / 255
    if s > 1.15:                      # enlarged: the brush marks get their edges back, never past their neighbours, so no halos
        k = np.ones((3, 3), np.uint8); a = np.clip(a + 1.3 * (a - cv2.GaussianBlur(a, (0, 0), 1.7)), cv2.erode(a, k) - .01, cv2.dilate(a, k) + .01).clip(0, 1)
    return a


def main():
    for m in ("cuts_a", "cuts_b", "cuts_c"):
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m + ".py")): importlib.import_module(m)
    me = sys.modules.get("film", sys.modules["__main__"]); C = me.CUTS
    cmd, c, *a = sys.argv[1:]; n, cls = C[c]
    if cmd == "cel": k, w = (int(a[0]), int(a[1])) if a else (0, 1); cls().cels(Hand(c, k, w)); print(c, "cels done", k, flush=True)
    elif cmd == "shoot":
        a0, a1, st = int(a[0]) if a else 0, int(a[1]) if len(a) > 1 else n, int(a[2]) if len(a) > 2 else 1; o = cls(); os.makedirs(f"{R}/frames/{c}", exist_ok=True); t = time.time()
        for f in range(a0, min(a1, n), st):
            p = f"{R}/frames/{c}/{f:04d}.jpg"
            x = (np.clip(o.shoot(f), 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8); cv2.imwrite(p, x, [cv2.IMWRITE_JPEG_QUALITY, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
        print(c, a0, a1, f"shot in {time.time()-t:.0f}s", flush=True)
    elif cmd == "look":
        o = cls(); os.makedirs(f"{R}/look", exist_ok=True)
        for f in a: t = time.time(); save(f"{R}/look/{c}_{int(f):04d}.png", o.shoot(int(f))); print(c, f, f"{time.time()-t:.1f}s", flush=True)


if __name__ == "__main__":
    sys.modules["film"] = sys.modules["__main__"]; main()
