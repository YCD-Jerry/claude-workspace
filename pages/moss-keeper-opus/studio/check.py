"""eyes for the finished frames.
check.py pops c01 c02 ..    drawings that jump out of the flow, and frozen stretches
check.py swing c08 ..       parts that swing back and forth from drawing to drawing (a trembling joint, two versions of one cel)
check.py stills 7 8         random frames as a contact sheet -> look/pick.png (seed, how many)
check.py count              frames on disk against the length of every cut"""
import glob, os, random, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
R = os.environ.get("MOSS_SCRATCH") or __import__("film").R; cv2.setNumThreads(1)
grey = lambda p: cv2.cvtColor(cv2.imread(p, cv2.IMREAD_REDUCED_COLOR_4), cv2.COLOR_BGR2GRAY)
files = lambda c: sorted(glob.glob(f"{R}/frames/{c}/*.jpg"))


def pops(*cuts):
    for c in cuts:
        with ThreadPoolExecutor(3) as e: I = list(e.map(lambda p: grey(p).astype(np.float32), files(c)))
        d = np.array([0] + [np.abs(a - b).mean() for a, b in zip(I, I[1:])]); out = []
        for i in range(2, len(d)):
            w = np.concatenate([d[max(1, i - 10):max(1, i - 1)], d[i + 2:i + 11]]); m = np.percentile(w, 80) if len(w) else 0
            if d[i] > 2.6 * m + .35: out.append((i, round(float(d[i]), 1), round(float(m), 1)))
        print(c, len(d), "frames, still", int((d[1:] < .02).sum()), "jumps", out, flush=True)


def swing(*cuts):
    """optical flow between drawings on twos: the share of the picture that turns round by more than 6 px and comes back"""
    for c in cuts:
        F = files(c)[::2]; p = grey(F[0]); V = []
        for f in F[1:]: q = grey(f); V.append(cv2.resize(cv2.calcOpticalFlowFarneback(p, q, None, .5, 3, 21, 2, 7, 1.5, 0), (48, 27), interpolation=cv2.INTER_AREA)); p = q
        a, b = np.array(V[:-1]), np.array(V[1:]); na, nb = np.linalg.norm(a, axis=-1), np.linalg.norm(b, axis=-1)
        s = (((a * b).sum(-1) < -.35 * na * nb - 1e-6) & (np.minimum(na, nb) > 1.6)).mean((1, 2)) * 100; top = np.argsort(-s)[:6]
        print(c, "mean %.1f %%" % s.mean(), [(int(i) * 2 + 2, round(float(s[i]), 1)) for i in top if s[i] > 1], flush=True)


def stills(seed="1", n="8"):
    P = sorted(random.Random(int(seed)).sample(sorted(glob.glob(f"{R}/frames/*/*.jpg")), int(n))); q = []
    for p in P: a = cv2.resize(cv2.imread(p), (1280, 720), interpolation=cv2.INTER_AREA); cv2.putText(a, p.split("frames/")[1][:-4], (14, 704), 0, .7, (255, 255, 255), 2, cv2.LINE_AA); q.append(a)
    cv2.imwrite(f"{R}/look/pick.png", np.vstack([np.hstack(q[i:i + 2]) for i in range(0, len(q) // 2 * 2, 2)])); print(P)


def count():
    import build
    from sound import CUTS
    L = dict(CUTS); bad = [(c, len(files(c)), L[c]) for c in build.CUTS if [os.path.basename(f) for f in files(c)] != [f"{i:04d}.jpg" for i in range(L[c])]]; print("frames", sum(len(files(c)) for c in build.CUTS), "of", sum(L.values()), "wrong", bad)


if __name__ == "__main__": globals()[sys.argv[1]](*sys.argv[2:])
