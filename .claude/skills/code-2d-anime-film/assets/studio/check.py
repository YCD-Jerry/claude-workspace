"""Eyes for finished frames. Contact sheets hide half the faults, so look at single stills full size as well.

python check.py pops [cuts]        drawings that jump out of the flow, and frozen stretches
python check.py swing [cuts]       parts that swing back and forth between drawings: a trembling joint, two versions of one cel
python check.py stills 7 6         six random frames of the whole film, two to a row -> work/look/pick.png (seed, how many)
python check.py strip c02 20 6 [2] six drawings in a row from frame 20, every 2nd frame -> work/look/strip.png: judge motion here
python check.py count              frames on disk against the length of every cut"""

import glob, os, random, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
import film
from comp import R

cv2.setNumThreads(1)
film.modules("cuts")
grey = lambda p: cv2.cvtColor(cv2.imread(p, cv2.IMREAD_REDUCED_COLOR_4), cv2.COLOR_BGR2GRAY)
files = lambda c: sorted(glob.glob(f"{R}/frames/{c}/*.jpg"))


def pops(*cuts):
    for c in cuts or film.CUTS:
        with ThreadPoolExecutor(3) as e:
            I = list(e.map(lambda p: grey(p).astype(np.float32), files(c)))
        d = np.array([0] + [np.abs(a - b).mean() for a, b in zip(I, I[1:])])
        out = []
        for i in range(2, len(d)):
            w = np.concatenate([d[max(1, i - 10) : max(1, i - 1)], d[i + 2 : i + 11]])
            m = np.percentile(w, 80) if len(w) else 0
            if d[i] > 2.6 * m + 0.35:
                out.append((i, round(float(d[i]), 1), round(float(m), 1)))
        print(c, len(d), "frames, still", int((d[1:] < 0.02).sum()), "  jumps (frame, change, usual):", out or "none", flush=True)


def swing(*cuts):
    """optical flow between drawings on twos: the share of the picture that turns round by more than 6 px and comes back"""
    for c in cuts or film.CUTS:
        F = files(c)[::2]
        p = grey(F[0])
        V = []
        for f in F[1:]:
            q = grey(f)
            V.append(cv2.resize(cv2.calcOpticalFlowFarneback(p, q, None, 0.5, 3, 21, 2, 7, 1.5, 0), (48, 27), interpolation=cv2.INTER_AREA))
            p = q
        a, b = np.array(V[:-1]), np.array(V[1:])
        na, nb = np.linalg.norm(a, axis=-1), np.linalg.norm(b, axis=-1)
        s = (((a * b).sum(-1) < -0.35 * na * nb - 1e-6) & (np.minimum(na, nb) > 1.6)).mean((1, 2)) * 100
        top = np.argsort(-s)[:6]
        print(
            c,
            "mean %.1f %%  worst (frame, share):" % s.mean(),
            [(int(i) * 2 + 2, round(float(s[i]), 1)) for i in top if s[i] > 1] or "none",
            flush=True,
        )


def _sheet(P, w, cols, out):
    q = []
    for p in P:
        a = cv2.resize(cv2.imread(p), (w, w * 9 // 16), interpolation=cv2.INTER_AREA)
        cv2.putText(a, p.split("frames/")[1][:-4], (14, w * 9 // 16 - 16), 0, 0.7, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(a, p.split("frames/")[1][:-4], (14, w * 9 // 16 - 16), 0, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
        q.append(a)
    q += [np.zeros_like(q[0])] * (-len(q) % cols)
    os.makedirs(f"{R}/look", exist_ok=True)
    cv2.imwrite(out, np.vstack([np.hstack(q[i : i + cols]) for i in range(0, len(q), cols)]))
    print(out)


def stills(seed="1", n="6"):
    _sheet(sorted(random.Random(int(seed)).sample(sorted(glob.glob(f"{R}/frames/*/*.jpg")), int(n))), 1280, 2, f"{R}/look/pick.png")


def strip(c, f="0", n="6", step="2"):
    _sheet(
        [f"{R}/frames/{c}/{i:04d}.jpg" for i in range(int(f), int(f) + int(n) * int(step), int(step)) if i < film.CUTS[c].n],
        960,
        2,
        f"{R}/look/strip.png",
    )


def count():
    bad = [
        (c, len(files(c)), k.n)
        for c, k in film.CUTS.items()
        if [os.path.basename(f) for f in files(c)] != [f"{i:04d}.jpg" for i in range(k.n)]
    ]
    print("frames", sum(len(files(c)) for c in film.CUTS), "of", sum(k.n for k in film.CUTS.values()), "  wrong:", bad or "none")


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
