"""which drawings would the new rule draw that the old one held? holds2.py out.json [cuts]"""
import sys, json
sys.path.insert(0, "/home/user/claude-workspace/pages/fox-tail/studio")
import numpy as np, film
film.modules("cuts")
class H:
    k, n, t, born, c = 0, 1, 0, 0, ""
    def draw(s, *a, **k): pass
    def keep(s, *a, **k): pass
res = {}
for c in sys.argv[2:] or film.CUTS:
    k = film.CUTS[c]()
    if not k.ROWS: continue
    A, B, src = {}, {}, {}
    def ink(h, st, _l, name, who, i, k=k):
        new = k.mark(st, who)
        now = {n: st.cast[n].now for n in who}
        for n in who:  # the old rule: without the feet
            st.cast[n].now = {a: b for a, b in (now[n] or {}).items() if a != "paws"}
        old = k.mark(st, who)
        for n in who:
            st.cast[n].now = now[n]
        for D, m in ((A, old), (B, new)):
            o = D.get(name)
            if o is None or len(o[1]) != len(m) or np.abs(m - o[1]).max() > k.STILL:
                D[name] = (i, m)
        src.setdefault(name, []).append((i, A[name][0], B[name][0]))
    k.ink = ink
    try:
        k.cels(H())
    except Exception as e:
        print(c, "ERROR", type(e).__name__, e, flush=True); continue
    for n, L in src.items():
        d = [(i, a, b) for i, a, b in L if a != b]
        if d:
            res.setdefault(c, {})[n] = d
            print(c, n, len(d), "of", len(L), " ".join(f"f{2*i}" for i, _, _ in d[:16]), flush=True)
    json.dump(res, open(sys.argv[1], "w"))
print("done")
