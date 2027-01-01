"""shots.py out.jpg cols width c105:0,24,48 c106:..: finished frames on one page"""
import sys, cv2, numpy as np, os
R="/home/user/claude-workspace/pages/fox-tail/studio/work/frames"
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
T=[]
for a in sys.argv[4:]:
    c,F=a.split(":")
    for f in F.split(","):
        p=f"{R}/{c}/{int(f):04d}.jpg"
        im=cv2.imread(p) if os.path.exists(p) else np.zeros((1080,1920,3),np.uint8)
        im=cv2.resize(im,(w,w*9//16),interpolation=cv2.INTER_AREA)
        cv2.putText(im,f"{c} {f}",(8,18),0,.5,(0,0,0),3); cv2.putText(im,f"{c} {f}",(8,18),0,.5,(255,255,255),1)
        T.append(im)
while len(T)%cols: T.append(np.zeros_like(T[0]))
cv2.imwrite(out,np.vstack([np.hstack(T[i:i+cols]) for i in range(0,len(T),cols)]))
