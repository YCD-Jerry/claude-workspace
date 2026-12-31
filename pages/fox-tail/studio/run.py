"""Draws and shoots whole cuts in parallel, sized to this machine. Start it in the background, it can take an hour for a minute of film.

  python run.py                  every cut: missing cels, then all frames
  python run.py c01 c03          only these
  python run.py cels | shoot [cuts]   one stage.  FORCE=1 draws finished cels again.  WORKERS=3 overrides the count
Logs: work/log/. Two workers of two threads beat four of one: memory bandwidth is the limit, not cores."""

import json, os, subprocess, sys, time
import film
from comp import HERE, PAINT, R, painting


def paint(briefs, *names):
    """into the queue, and a painter in the background if none is at work. It leaves when the queue is empty"""
    os.makedirs(f"{R}/queue", exist_ok=True)
    for n in names or briefs:
        j = dict(briefs[n], name=n)
        if "init" in j and not os.path.isabs(j["init"]):
            j["init"] = f"{PAINT}/{j['init']}"
        json.dump(j, open(f"{R}/queue/{n}.json", "w"))
        print("queued", n)
    if not painting():
        subprocess.Popen(
            ["nice", "-n", "10", sys.executable, f"{HERE}/painter.py"],  # drawing comes first
            stdout=open(f"{R}/painter.log", "a"),
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
        )
        print("the painter is on its way, see work/painter.log")


def room():
    """GB of memory that programs can still take. A container often allows less than the machine has: files read back again and again are the first sign"""
    q = [8.0]
    if os.path.exists("/proc/meminfo"):
        q = [next(int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemAvailable")) / 1e6]
        g = dict(l.strip().split(":")[1:] for l in open("/proc/self/cgroup")) if os.path.exists("/proc/self/cgroup") else {}
        for top, key, cap, used in (
            ("/sys/fs/cgroup/memory", "memory", "memory.limit_in_bytes", "total_rss "),
            ("/sys/fs/cgroup", "", "memory.max", "anon "),
        ):
            for d in (top + g.get(key, ""), top):
                try:
                    n = int(open(f"{d}/{cap}").read())
                    q.append((n - next(int(l.split()[1]) for l in open(f"{d}/memory.stat") if l.startswith(used))) / 1e9)
                except (OSError, ValueError, StopIteration):
                    pass
    return min(q)


def workers():
    if os.environ.get("WORKERS"):
        return int(os.environ["WORKERS"]), False
    busy = painting()
    n = max(1, min(8, (os.cpu_count() or 4) // 2, int((room() - 1) / 1.7)))
    return (max(1, n // 2) if busy else n), busy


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
    for c in a or film.CUTS:
        for w in what:
            n, p = workers()  # asked every time: the painter may have left
            p and print("the painter is at work too, so this is slower now", flush=True)
            go("cel" if w == "cels" else "shoot", c, n)
