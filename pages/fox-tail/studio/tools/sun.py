import sys
sys.path.insert(0, "/home/user/claude-workspace/pages/fox-tail/studio")
import numpy as np, cv2, film
film.modules("cuts")
from cuts_0 import *
c, f, who = sys.argv[1], int(sys.argv[2]), sys.argv[3]
k = film.CUTS[c]()
st = k.set()
q = k.play(f)
for n, p in st.cast.items():
    v = q[n]; st.pose(p, v(st) if callable(v) else v)
st.show(*[w + "." for w in who.split(",")]) if False else st.show(who + ".")
print("sun", k.SUN["sun"])
T = []
for i, s in enumerate(sys.argv[4:]):
    d = dict(k.SUN, sun=tuple(map(float, s.split(","))))
    p = f"{sys.argv[0].rsplit('/',1)[0]}/try/{c}_{i}"
    st.draw(p, d)
    a = cv2.imread(p + ".png", cv2.IMREAD_UNCHANGED).astype(float)
    m = a[..., 3:] / 255
    b = a[..., :3] * m + 150 * (1 - m)
    b = cv2.resize(b.astype(np.uint8), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    cv2.putText(b, s, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    T.append(b)
h, w = max(t.shape[0] for t in T), max(t.shape[1] for t in T)
T = [cv2.copyMakeBorder(t, 0, h - t.shape[0], 0, w - t.shape[1], cv2.BORDER_CONSTANT, value=(150, 150, 150)) for t in T]
cv2.imwrite(sys.argv[0].rsplit('/', 1)[0] + "/sun.jpg", np.vstack([np.hstack(T[i:i+2]) for i in range(0, len(T) - 1, 2)]))
