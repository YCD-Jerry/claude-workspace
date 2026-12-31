"""The opening plate: the sleeping robot as part of the painting. The rig draws it (always on model), the trees,
roots, ferns and flowers come from the painted forest, then the painter goes over the whole once, lightly.
python plate01.py draw | mix <forest painting> | join <forest painting> <blended painting>"""
import numpy as np, cv2, math, os, sys
import film
from film import R
from comp import sm
W, H = 1920, 1080


def draw():
    import stage, robot
    from cuts_a import C01, PRE, wind
    s = C01(); st = stage.Stage(fine=1.6, density=.55, trees=False); st.pose(robot.KNEEL); st.settle(20); D, az = 26, math.radians(40)
    loc = (-D * math.sin(az), -D * math.cos(az), 1.2); st.camera(loc, (loc[0] + math.sin(az) * 10, loc[1] + math.cos(az) * 10, 1.2), 35, shift=(-.012, .155), crop=s.crop)
    for f in range(-40, 1): st.step(1 / 24, wind(f / 24, 3.0))
    os.makedirs(f"{R}/tmp/c01", exist_ok=True)
    st.draw(f"{R}/tmp/c01/body", dict(PRE, rimdir=(.85, -.5, 2.2), moss=.55, weight=.62), 0)


def load(p): return cv2.resize(cv2.imread(p), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)[..., ::-1] / 255
def poly(p, soft): m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.array(p, np.int32)], 255); return cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), soft)


def mix(src, out="init01s"):
    P, B = load(f"{R}/paint/{src}.png"), load(f"{R}/paint/bg01_c.png"); Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    q = cv2.imread(f"{R}/tmp/c01/body.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; T = np.zeros((H, W, 4), np.float32); T[0:900 - 104, 392:1392] = q[104:]; C, A = T[..., 2::-1], T[..., 3]; g0 = np.random.default_rng(5); wave = cv2.GaussianBlur(g0.random((1, W)).astype(np.float32), (0, 0), 22)[0]; wave = (wave - wave.mean()) / wave.std(); A = A * (1 - sm(752, 794, Y + 9 * wave[None]))
    # what the forest painter invented goes back to forest
    wipe = np.zeros((H, W), np.float32)
    for p in ([(690, 420), (800, 420), (830, 620), (1000, 680), (1010, 838), (676, 838), (676, 690), (752, 640)], [(1100, 420), (1262, 420), (1262, 640), (1222, 838), (1016, 838), (1020, 640), (1090, 560)], [(1046, 178), (1112, 178), (1112, 280), (1046, 280)], [(1100, 300), (1196, 310), (1196, 424), (1100, 420)]): wipe = np.maximum(wipe, poly(p, 7))
    # match the older forest to the new one there, then patch
    d = cv2.GaussianBlur((P - B) * (1 - wipe)[..., None], (0, 0), 60) / (cv2.GaussianBlur(1 - wipe, (0, 0), 60)[..., None] + 1e-3); a = P * (1 - wipe[..., None]) + np.clip(B + d, 0, 1) * wipe[..., None]
    # the robot in the shade of early morning, its feet in the mist
    hz = np.clip(.05 + .62 * sm(600, 822, Y), 0, .9)[..., None]; air = np.float32([.42, .53, .58]); c = C * np.float32([.84, .86, .86]); c = c * (1 - hz) + air * hz; a = a * (1 - A[..., None]) + c * A[..., None]
    # roots, ferns and flowers of the painting lie on top of it
    mx, mn = P.max(-1), P.min(-1); sat = (mx - mn) / (mx + 1e-3); green = ((P[..., 1] > P[..., 0] * 1.06) & (P[..., 1] > P[..., 2] * .98) & (sat > .22)).astype(np.uint8)
    white = ((mn > .62) & (P[..., 2] > P[..., 0] * .98)).astype(np.uint8); g = cv2.morphologyEx(np.maximum(green, white), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), .8)
    k = np.zeros((H, W), np.float32)
    for p in ([(722, 420), (752, 335), (830, 345), (952, 335), (975, 400), (945, 480), (900, 452), (868, 470), (828, 436), (778, 470), (728, 455)], [(890, 318), (912, 225), (960, 205), (1010, 190), (1050, 184), (1058, 250), (1010, 292), (990, 334), (935, 342)], [(1062, 610), (1080, 560), (1160, 560), (1250, 560), (1256, 640), (1240, 745), (1200, 735), (1165, 700), (1110, 690), (1070, 660)]): k = np.maximum(k, poly(p, 3))
    k = k * g
    for p in ([(742, 240), (800, 200), (880, 262), (925, 330), (962, 398), (946, 414), (905, 392), (880, 396), (842, 384), (806, 380), (802, 330), (760, 276)],): k = np.maximum(k, poly(p, 3) * np.clip((sat * (P[..., 0] > P[..., 2] * 1.05) > .10).astype(np.float32) + g, 0, 1))
    k = cv2.GaussianBlur(k, (0, 0), .7)[..., None]; a = a * (1 - k) + P * k
    # bushes of the same painting in front of its feet
    for x0, x1, to, dy in ((420, 700, 676, 6), (1232, 1440, 1040, 2), (440, 560, 905, 14)):
        S = P[722:850, x0:x1][:, ::-1]; h, w = S.shape[:2]; mx, mn = S.max(-1), S.min(-1); m = np.clip(((mx - mn) / (mx + 1e-3) - .20) * 7, 0, 1); yy, xx = np.mgrid[0:h, 0:w]; m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .9) * sm(4, 26, yy) * (1 - sm(h - 40, h - 8, yy)) * sm(0, 30, xx) * (1 - sm(w - 30, w, xx))
        q = a[722 + dy:722 + dy + h, to:to + w]; q[:] = q * (1 - m[..., None]) + S * m[..., None]
    cv2.imwrite(f"{R}/paint/{out}.png", (a.clip(0, 1)[..., ::-1] * 255 + .5).astype(np.uint8))


def join(forest, whole, out="bg01r"):
    """robot from the blended painting, the trees around it from the first one, and its emblem put right by hand: three strokes"""
    P, S = load(f"{R}/paint/{forest}.png"), load(f"{R}/paint/{whole}.png")
    m = poly([(690, 340), (730, 250), (880, 196), (1060, 176), (1190, 250), (1296, 430), (1306, 700), (1296, 838), (1262, 868), (640, 868), (636, 690), (676, 430)], 16)[..., None]; a = P * (1 - m) + S * m
    y, x = slice(440, 510), slice(720, 795); q = (a[y, x].clip(0, 1) * 255).astype(np.uint8); red = (q[..., 0] > q[..., 1] * 1.12) & (q[..., 0] > 40); Y, X = np.mgrid[440:510, 720:795]; inner = ((X - 755.5) / 17) ** 2 + ((Y - 475) / 19.5) ** 2 < 1
    ring = np.median(q[red & ~inner], 0); q = cv2.inpaint(q, cv2.dilate((red & inner).astype(np.uint8), np.ones((3, 3), np.uint8)), 4, cv2.INPAINT_TELEA); k = np.zeros((70 * 8, 75 * 8), np.uint8)
    for (x0, y0), (x1, y1), w in (((748.2, 467), (745.6, 482), 21), ((755.2, 467.5), (752.4, 484.5), 23), ((762.0, 469), (759.3, 484), 20)): cv2.line(k, (int((x0 - 720) * 8), int((y0 - 440) * 8)), (int((x1 - 720) * 8), int((y1 - 440) * 8)), 235, w, cv2.LINE_AA)
    k = cv2.GaussianBlur(cv2.resize(k, (75, 70), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), .5)[..., None]; a[y, x] = (q * (1 - k) + ring * k) / 255
    cv2.imwrite(f"{R}/paint/{out}.png", (a.clip(0, 1)[..., ::-1] * 255 + .5).astype(np.uint8))


if __name__ == "__main__": globals()[sys.argv[1]](*sys.argv[2:])
