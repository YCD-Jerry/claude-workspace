"""how many drawings each cut really needs, and what keeps the rest moving"""
import sys, time
sys.path.insert(0, "/home/user/claude-workspace/pages/fox-tail/studio")
import numpy as np, film
film.modules("cuts")
class H: k, n, t, born = 0, 1, 0, 0
tot = [0, 0]
for c in sys.argv[1:] or film.CUTS:
    k = film.CUTS[c]()
    if not k.ROWS: continue
    try:
        cnt = {}
        def ink(h, st, last, name, who, i, k=k):
            m, o = k.mark(st, who), last.get(name)
            a = cnt.setdefault(name, [0, 0, len(who)])
            a[0] += 1
            if o is None or len(o[1]) != len(m) or np.abs(m - o[1]).max() > k.STILL:
                last[name] = (i, m, 0); a[1] += 1
        k.ink = ink
        k.cels(H())
        print(c, k.n, " ".join(f"{n}:{a[1]}/{a[0]}" for n, a in cnt.items()), flush=True)
        tot[0] += sum(a[0] * a[2] ** .5 for a in cnt.values()); tot[1] += sum(a[1] * a[2] ** .5 for a in cnt.values())
    except Exception as e:
        print(c, "ERROR", type(e).__name__, e)
print(tot)
