"""probe.py cut f1,f2,..: pixel of each animal's nose, and of the visible end of its tail"""
import sys
sys.path.insert(0, "/home/user/claude-workspace/pages/fox-tail/studio")
import numpy as np, film
film.modules("cuts")
k = film.CUTS[sys.argv[1]]()
st = k.set()
F = [int(v) for v in sys.argv[2].split(",")]
import passes
for f in range(-k.PRE, max(F) + 1):
    q = k.play(f)
    for n, p in st.cast.items():
        st.pose(p, q[n](st) if callable(q[n]) else q[n])
    for g in st.hangs:
        if g.name == "tail": g.short = max(0.08, (g.pup.now or {}).get("out", 1.0))
    st.step(1 / 24, k.wind(f / 24))
    if f in F:
        o = [f"f{f}"]
        for n, p in st.cast.items():
            if hasattr(p, "K") and p.K is not None:
                for key in ("mouth", "nose", "muzzle"):
                    if isinstance(p.K, dict) and key in p.K:
                        o.append(f"{n}.{key} {np.round(st.px([st.at('head', p.K[key], p)])[0])}")
            else:
                o.append(f"{n} head {np.round(st.px([st.at('head', (0, 0, 0), p)])[0])}")
        for g in st.hangs:
            if g.name == "tail": o.append(f"{g.pup.name}.tail {np.round(st.px([g.P[-1]])[0])} root {np.round(st.px([g.P[0]])[0])}")
        print(*o)
