"""bless.py c101 c102: the text behind these drawings has changed in a way that does not touch the drawings. Their recipe says so, with its old date"""
import sys, os
sys.path.insert(0, "/home/user/claude-workspace/pages/fox-tail/studio"); os.chdir(sys.path[0])
import film
film.modules("cuts")
from fingerprint import fingerprint
for c in sys.argv[1:]:
    p = f"work/cels/{c}/recipe"
    t = os.path.getmtime(p)
    open(p, "w").write(fingerprint(film.CUTS[c], "cels"))
    os.utime(p, (t, t))
    print(c, "ok")
