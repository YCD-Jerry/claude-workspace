"""redo.py a.json ..: throw away only the drawings that the new rule wants made anew"""
import sys, json, os
os.chdir("/home/user/claude-workspace/pages/fox-tail/studio")
for p in sys.argv[1:]:
    for c, L in json.load(open(p)).items():
        for n, d in L.items():
            k = 0
            for i, a, b in d:
                if b == i:
                    for e in ("_g.png", ".crop", ".png"):
                        q = f"work/cels/{c}/{n}_{i:04d}{e}"
                        if os.path.exists(q): os.remove(q); k += e == ".png"
            print(c, n, "removed", k, "of", len(d))
