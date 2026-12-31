"""Draws and shoots whole cuts in parallel, sized to this machine. Start it in the background, it can take an hour for a minute of film.

  python run.py                  every cut: missing cels, then all frames
  python run.py c01 c03          only these
  python run.py cels | shoot [cuts]   one stage.  FORCE=1 draws finished cels again.  WORKERS=3 overrides the count
Logs: work/log/. Two workers of two threads beat four of one: memory bandwidth is the limit, not cores."""

import os, subprocess, sys, time
import film
from comp import R, HERE


def alive():
    """is the painter running? it leaves its process number in work/painter.pid"""
    try:
        os.kill(int(open(f"{R}/painter.pid").read()), 0)
        return True
    except (OSError, ValueError):
        return False


def workers():
    if os.environ.get("WORKERS"):
        return int(os.environ["WORKERS"]), False
    free = (
        next(int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemAvailable")) / 1e6
        if os.path.exists("/proc/meminfo")
        else 8.0
    )
    painting = alive()
    n = max(1, min(8, (os.cpu_count() or 4) // 2, int((free - (9 if painting else 1)) / 1.7)))
    return (max(1, n // 2) if painting else n), painting  # the painter's memory shows as free, it is not


def go(stage, c, n):
    # without these three glibc keeps every freed picture
    env = dict(
        os.environ,
        THREADS="2",
        NUMBA_NUM_THREADS="2",
        OMP_NUM_THREADS="2",
        MALLOC_ARENA_MAX="2",
        MALLOC_MMAP_THRESHOLD_="4194304",
        MALLOC_TRIM_THRESHOLD_="67108864",
    )
    os.makedirs(f"{R}/log", exist_ok=True)
    t = time.time()
    N = film.CUTS[c].n
    J = []
    for k in range(n):
        log = open(f"{R}/log/{stage}_{c}_{k}.txt", "w")
        a = [str(k), str(n)] if stage == "cel" else [str(k), str(N), str(n)]
        J.append(
            (
                subprocess.Popen(
                    ["nice", "-n", "5", sys.executable, f"{HERE}/film.py", stage, c, *a], stdout=log, stderr=subprocess.STDOUT, env=env
                ),
                log.name,
            )
        )
    bad = [l for j, l in J if j.wait()]
    if bad:
        print(f"{stage} {c} FAILED\n" + "\n".join(open(l).read()[-1200:] for l in bad[:1]), flush=True)
        sys.exit(1)
    print(f"{time.strftime('%H:%M:%S')} {stage} {c} with {n} in {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    what = [a.pop(0)] if a and a[0] in ("cels", "shoot") else ["cels", "shoot"]
    film.modules("cuts")
    n, p = workers()
    print(f"{n} workers" + (", the painter is at work too" if p else ""), flush=True)
    for c in a or film.CUTS:
        for w in what:
            go("cel" if w == "cels" else "shoot", c, n)
