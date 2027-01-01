"""before anything is drawn: joints that jump out of the flow. leaps.py [cuts]"""
import sys
sys.path.insert(0, "/home/user/claude-workspace/pages/fox-tail/studio")
import numpy as np, film
film.modules("cuts")
class H:
    k, n, t, born, c = 0, 1, 0, 0, ""
    def draw(s, *a, **k): pass
    def keep(s, *a, **k): pass
for c in sys.argv[1:] or film.CUTS:
    k = film.CUTS[c]()
    if not k.ROWS: continue
    P = {}
    def ink(h, st, last, name, who, i, k=k):
        for w in who:
            p = st.cast[w]
            P.setdefault(w, {})[i] = np.array([T[:3, 3] for T in p.W.values()]) * k.M
    k.ink = ink
    try:
        k.cels(H())
    except Exception as e:
        print(c, "ERROR", type(e).__name__, e, flush=True); continue
    out = []
    for w, q in P.items():
        I = sorted(q)
        d = {b: np.linalg.norm(q[b] - q[a], axis=1).max() for a, b in zip(I, I[1:]) if b - a <= 4}
        D = [(i, d[i]) for i in I if i in d]
        for j, (i, v) in enumerate(D):
            near = [x for _, x in D[max(0, j - 3):j] + D[j + 1:j + 4]]
            m = max(near) if near else 0
            if v > 1.9 * m + 45:
                out.append(f"{w} f{2*i}: {v:.0f}px (around it {m:.0f})")
    print(c, "; ".join(out) or "-", flush=True)
