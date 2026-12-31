"""Eyes for finished frames. Pages of small pictures hide half the faults, so open single frames as well.

python check.py pops [cuts]        drawings that jump out of the flow, and frozen stretches
python check.py swing [cuts]       parts that swing back and forth between drawings: a trembling joint, two versions of one cel
python check.py sweep c03 [6]      a whole cut on one page, every 6th frame -> work/look/sweep.png: after any change to a character look at every cut like this, not only at the place you changed
python check.py stills 7 6         names six frames of the film by chance (seed, how many): open them one by one, full size
python check.py strip c02 20 6 [2 [x,y,w,h]]   six drawings in a row from frame 20, every 2nd frame -> work/look/strip.png: judge motion here; with a box, only that part
                                   of the picture, large: feet, a hand over, a face
python check.py board              one still of every cut on one page, the newest of film.py still or look -> work/look/board.png: does the story read, is the light one light?
python check.py count              frames on disk against the length of every cut, and the cuts that are out of date"""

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


def stills(seed="1", n="6"):
    print(*sorted(random.Random(int(seed)).sample(sorted(glob.glob(f"{R}/frames/*/*.jpg")), int(n))), sep="\n")


def sweep(c, step="6"):
    P = files(c)
    film.page(P[:: int(step)] + P[-1:] * ((len(P) - 1) % int(step) > 0), 480, 4, f"{R}/look/sweep.png")


def strip(c, f="0", n="6", step="2", box=None):
    P = [f"{R}/frames/{c}/{i:04d}.jpg" for i in range(int(f), int(f) + int(n) * int(step), int(step)) if i < film.CUTS[c].n]
    box = box and [int(v) for v in box.split(",")]
    k = 2 if not box else 3 if box[2] > 1.2 * box[3] else 4
    film.page(P, 1920 // k, k, f"{R}/look/strip.png", box)


def board():
    P = []
    for c, k in film.CUTS.items():
        q = sorted(glob.glob(f"{R}/look/{c}_[0-9][0-9][0-9][0-9].png"), key=os.path.getmtime) or files(c)[k.n // 2 :][:1]
        P += q[-1:]
        q or print(c, "has no still yet: film.py still", c, k.n // 2)
    P and film.page(P, 960, 2, f"{R}/look/board.png")


def count():
    bad = [
        (c, len(files(c)), k.n)
        for c, k in film.CUTS.items()
        if [os.path.basename(f) for f in files(c)] != [f"{i:04d}.jpg" for i in range(k.n)]
    ]
    print("frames", sum(len(files(c)) for c in film.CUTS), "of", sum(k.n for k in film.CUTS.values()), "  wrong:", bad or "none")
    for c in film.CUTS:
        p = f"{R}/cels/{c}/recipe"
        if (os.path.exists(p) and open(p).read() != film.fingerprint(film.CUTS[c], "cels")) or film.stale(c):
            print(f"{c} is out of date: run.py {c}")


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:]) if sys.argv[1:] else print(__doc__)
