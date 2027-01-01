"""sheets.py outdir every cols rows width: the finished frames of the whole film on pages, in the order of the story"""
import sys, os
sys.path.insert(0, "/home/user/claude-workspace/pages/fox-tail/studio"); os.chdir(sys.path[0])
import cv2, numpy as np, film
film.modules("cuts")
out, every, cols, rows, w = sys.argv[1], *map(int, sys.argv[2:6])
only = sys.argv[6].split(",") if len(sys.argv) > 6 else list(film.CUTS)
os.makedirs(out, exist_ok=True)
h = w * 9 // 16
cell = []
t = 0
for c, k in film.CUTS.items():
    if c in only:
        for f in range(0, k.n, every):
            I = cv2.imread(f"work/frames/{c}/{f:04d}.jpg", cv2.IMREAD_REDUCED_COLOR_2)
            I = np.zeros((h, w, 3), np.uint8) if I is None else cv2.resize(I, (w, h), interpolation=cv2.INTER_AREA)
            s = f"{c} f{f}"
            for col, th in (((0, 0, 0), 4), ((255, 255, 255), 1)):
                cv2.putText(I, s, (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, col, th, cv2.LINE_AA)
            cell.append(I)
    t += k.n
n = cols * rows
for i in range(0, len(cell), n):
    p = cell[i : i + n]
    p += [np.zeros((h, w, 3), np.uint8)] * (-len(p) % cols)
    cv2.imwrite(f"{out}/page{i // n + 1:02d}.jpg", np.vstack([np.hstack(p[j : j + cols]) for j in range(0, len(p), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
print(len(cell), "pictures on", (len(cell) + n - 1) // n, "pages")
