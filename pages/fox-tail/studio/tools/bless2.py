"""bless2.py c101 ..: neither the drawings nor the frames of these cuts are touched by the last changes of the text"""
import sys, os
sys.path.insert(0, "/home/user/claude-workspace/pages/fox-tail/studio"); os.chdir(sys.path[0])
import film
film.modules("cuts")
from fingerprint import fingerprint
for c in sys.argv[1:]:
    for d, stage in (("cels", "cels"), ("frames", "shoot")):
        p = f"work/{d}/{c}/recipe"
        if not os.path.exists(p): print(c, d, "none"); continue
        t = os.path.getmtime(p); open(p, "w").write(fingerprint(film.CUTS[c], stage)); os.utime(p, (t, t))
    print(c, "ok", end=" ")
