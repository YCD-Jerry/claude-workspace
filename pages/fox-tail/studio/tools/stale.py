"""which cuts have another recipe now than when they were drawn / shot"""
import sys, os
sys.path.insert(0, "/home/user/claude-workspace/pages/fox-tail/studio"); os.chdir(sys.path[0])
import film
film.modules("cuts")
from fingerprint import fingerprint
for d, stage in (("cels", "cels"), ("frames", "shoot")):
    print(stage, *[c for c in film.CUTS if not os.path.exists(f"work/{d}/{c}/recipe") or open(f"work/{d}/{c}/recipe").read() != fingerprint(film.CUTS[c], stage)])
