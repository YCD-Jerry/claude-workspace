"""The score: piano, strings, horns, choir, written to the picture. Original music.

Every time is in film seconds. Parts become MIDI, FluidSynth plays them with the
MuseScore General soundfont (MIT / CC0 samples), hall and mix are done in sound.py.
"""
import struct, subprocess, os, sys, math
import numpy as np

SF = "/usr/share/sounds/sf3/MuseScore_General.sf3"
OUT = os.environ.get("STUDIO", "/tmp/claude-0/s/148036023635/scratchpad") + "/snd"
BT = 2.115 / 4                      # one beat of the big theme
rng = np.random.default_rng(4)


def P(s):
    """'F#4' -> midi number"""
    k = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[s[0]]; r = s[1:]
    if r[0] == "#": k += 1; r = r[1:]
    elif r[0] == "b": k -= 1; r = r[1:]
    return k + 12 * (int(r) + 1)


class Part:
    all = []

    def __init__(s, stem, bank, prog, pan=0.0, vol=100, drum=False):
        s.stem, s.bank, s.prog, s.pan, s.vol, s.drum, s.ev, s.cc = stem, bank, prog, pan, vol, drum, [], []; Part.all.append(s)

    def n(s, t, d, p, v=70, loose=.012):
        """one note or a chord 'D3 A3 F#4'"""
        for q in p.split(): s.ev.append((max(0, t + rng.normal() * loose), d, P(q) if not s.drum else int(q), int(np.clip(v + rng.normal() * 3, 8, 125))))
        return s

    def roll(s, t, d, p, v=60, gap=.05):
        """broken chord, bottom to top"""
        for i, q in enumerate(p.split()): s.n(t + i * gap, d - i * gap, q, v + i, .005)
        return s

    def line(s, t0, bt, txt, v=70, leg=1.02, tr=0):
        """'B4:1 D5:1 F#5:2 -:1' in beats; notes overlap a little (legato)"""
        t = t0
        for w in txt.split():
            q, b = w.split(":"); b = float(b)
            if q != "-":
                for x in q.split("+"): s.ev.append((max(0, t + rng.normal() * .008), b * bt * leg, P(x) + tr, int(np.clip(v + rng.normal() * 4, 8, 125))))
            t += b * bt
        return s

    def ex(s, *pts):
        """expression curve: (time, 0..1) points joined smoothly"""
        for (a, x), (b, y) in zip(pts[:-1], pts[1:]):
            n = max(2, int((b - a) * 16))
            for i in range(n): u = i / n; u = u * u * (3 - 2 * u); s.cc.append((a + (b - a) * i / n, 11, int(127 * (x + (y - x) * u))))
        s.cc.append((pts[-1][0], 11, int(127 * pts[-1][1]))); return s

    def ped(s, *spans):
        for a, b in spans: s.cc += [(a, 64, 127), (b, 64, 0)]
        return s


def vlq(n):
    b = [n & 127]; n >>= 7
    while n: b.append((n & 127) | 128); n >>= 7
    return bytes(b[::-1])


def smf(parts, path):
    """1 tick = 1 ms"""
    trk = [b"\x00\xff\x51\x03" + struct.pack(">I", 1000000)[1:] + b"\x00\xff\x2f\x00"]; ch = 0
    for p in parts:
        c = 9 if p.drum else ch
        if not p.drum: ch += 1; ch += ch == 9
        e = [(0, 0, bytes([0xB0 | c, 0, p.bank])), (0, 0, bytes([0xB0 | c, 32, 0])), (0, 1, bytes([0xC0 | c, p.prog])), (0, 2, bytes([0xB0 | c, 7, p.vol])), (0, 2, bytes([0xB0 | c, 10, int(64 + 63 * p.pan)])), (0, 2, bytes([0xB0 | c, 11, 127 if not p.cc else p.cc[0][2]]))]
        for t, d, k, v in p.ev: e += [(int(t * 1000), 5, bytes([0x90 | c, k, v])), (int((t + d) * 1000), 4, bytes([0x80 | c, k, 0]))]
        for t, n, v in p.cc: e.append((int(t * 1000), 3, bytes([0xB0 | c, n, max(0, min(127, v))])))
        e.sort(key=lambda x: (x[0], x[1])); b = b""; t0 = 0
        for t, _, m in e: b += vlq(t - t0) + m; t0 = t
        trk.append(b + vlq(3000) + b"\xff\x2f\x00")
    with open(path, "wb") as f:
        f.write(b"MThd" + struct.pack(">IHHH", 6, 1, len(trk), 1000))
        for b in trk: f.write(b"MTrk" + struct.pack(">I", len(b)) + b)


# the players ------------------------------------------------------------------------------
pno = Part("piano", 0, 0, 0, 104); cel = Part("piano", 0, 8, .3, 74); hrp = Part("harp", 0, 46, -.35, 96); glk = Part("harp", 0, 9, .35, 56)
v1 = Part("strings", 20, 49, -.45, 104); v1f = Part("strings", 20, 48, -.45, 84); v2 = Part("strings", 25, 49, -.2, 96); v2f = Part("strings", 25, 48, -.2, 78); va = Part("strings", 30, 49, .2, 98); vc = Part("strings", 0, 49, .4, 100); vcf = Part("strings", 0, 48, .4, 92); cb = Part("strings", 50, 49, .5, 108)
trm = Part("trem", 30, 44, .15, 92); trc = Part("trem", 40, 44, .35, 100); trv = Part("trem", 20, 44, -.4, 80); cho = Part("choir", 0, 52, 0, 88)
hrn = Part("brass", 0, 60, -.3, 108); hr2 = Part("brass", 0, 60, -.2, 96); tbn = Part("brass", 0, 57, .3, 86); tba = Part("brass", 0, 58, .35, 86); tpt = Part("brass", 0, 56, .25, 70); fl = Part("wind", 0, 73, -.1, 82); ob = Part("wind", 0, 68, .1, 74)
tim = Part("perc", 0, 47, .05, 112); bdr = Part("perc", 8, 116, 0, 110); cym = Part("perc", 0, 48, .15, 92, drum=True)


def dawn():
    """0-21: the forest asleep"""
    for t, lh, rh in ((1.0, "G2 D3 A3 B3", ((1.9, "D5", 2.0, 46), (2.45, "F#5", 2.6, 52))), (5.0, "F#2 D3 A3", ((.95, "E5", 2.4, 50), (2.0, "D5", 1.6, 44), (2.9, "A4", 1.9, 42))),
                      (9.0, "E2 B2 F#3 G3", ((1.45, "B4", 1.4, 44), (1.95, "D5", 1.4, 48), (2.5, "F#5", 1.9, 54), (3.35, "A5", 2.2, 52))), (13.5, "B1 F#2 D3 A3", ((1.0, "C#6", 2.6, 52), (1.5, "B5", 2.2, 48), (2.55, "F#5", 1.8, 46))),
                      (17.25, "G2 D3 F#3 B3", ((.9, "A5", 2.4, 50), (1.4, "F#5", 2.0, 46), (2.35, "E5", 1.8, 46), (2.9, "D5", 1.4, 42)))):
        for i, q in enumerate(lh.split()): pno.n(t + i * .46, 3.4, q, 44 - i * 2 + (i == 0) * 5)
        for d, q, l, v in rh: pno.n(t + d, l, q, v)
        pno.ped((t - .02, t + 3.9))
    vc.n(9.0, 4.6, "E2 B2", 50).n(13.5, 3.8, "B2 F#3", 50).n(17.25, 3.8, "G2 D3", 52); va.n(9.4, 4.2, "G3 D4", 48).n(13.5, 3.8, "A3 D4", 48).n(17.25, 3.8, "B3 F#4", 50)
    for p in (vc, va): p.ex((8.5, 0), (10.5, .34), (13.2, .26), (15, .36), (17, .28), (19, .38), (20.8, .36))
    # the bird: two bright drops
    for t, q in ((14.62, "A6"), (14.76, "B6"), (18.9, "F#6"), (19.02, "A6")): cel.n(t, .8, q, 40, .004)


def light():
    """21-27: the first ray finds the face"""
    vc.n(21.0, 3.1, "A2 D3", 62).n(24.0, 1.6, "B2 F#3", 62).n(25.5, 1.7, "A2 E3", 60); va.n(21.0, 3.1, "F#3 A3 E4", 62).n(24.0, 1.6, "A3 D4", 62).n(25.5, 1.7, "B3 D4", 60); v2.n(21.4, 2.7, "E4 A4", 58).n(24.0, 1.6, "D4 F#4", 60).n(25.5, 1.6, "E4 G4", 58); v1.line(21.6, .8, "A4:1 D5:1 E5:1 F#5:1.6 A5:3", 62); cb.n(21.0, 3.1, "D2", 56).n(24.0, 1.6, "B1", 56).n(25.5, 1.7, "A1", 54)
    for p in (vc, va, v2, v1, cb): p.ex((21.0, .22), (24.4, .80), (25.6, .72), (27.3, .20))
    for i, q in enumerate("D4 F#4 A4 D5 E5 F#5 A5 D6 E6 F#6".split()): hrp.n(23.45 + i * .075, 2.2, q, 46 + i * 2, .004)
    hrp.roll(21.0, 3, "D2 A2 F#3", 52, .07); fl.line(24.35, .8, "A5:.9 F#5:.5 E5:1.6", 54); fl.ex((24, .35), (25, .6), (26.8, .2)); cym.n(23.0, 2.0, "49", 18)


def lamp():
    """27-32: something still beats in there"""
    for t in (28.0, 29.65, 30.9): bdr.n(t, .5, "C3", 34).n(t + .27, .5, "C3", 26); tim.n(t, .5, "B1", 26); tim.n(t + .27, .5, "B1", 20)
    vc.n(27.2, 4.9, "B1 F#2", 52); va.n(28.2, 3.9, "C#4 F#3", 48); cb.n(27.2, 4.9, "B1", 50)
    vc.ex((27.35, .20), (29.5, .42), (31.8, .34)); va.ex((27.6, 0), (30, .36), (31.8, .3)); cb.ex((27.35, .2), (30, .42), (31.8, .3))
    for t, q, v in ((28.05, "F#6", 40), (28.6, "D6", 36), (29.15, "B5", 36), (29.7, "C#6", 42), (30.45, "F#6", 44), (30.9, "A6", 46), (31.3, "E6", 42)): cel.n(t, 1.6, q, v); glk.n(t + .01, 1.4, q, v - 16)


def eyes():
    """32-37: it sees the bird. the theme, small"""
    b = .625
    pno.line(32.0, b, "B4:1 D5:1 F#5:2 E5:2.6 D5:.5 E5:.5", 62); pno.line(32.0, b, "G2:.5 D3:.5 G3:.5 B3:.5 D4:.5 B3:.5 G3:.5 D3:.5 A2:.5 E3:.5 A3:.5 C#4:.5 E4:.5 C#4:.5 A3:.5 E3:.5", 42); pno.ped((31.98, 34.45), (34.5, 36.9))
    va.n(32.0, 2.5, "G3 D4", 54).n(34.5, 2.5, "A3 C#4", 54); vc.n(32.0, 2.5, "G2 B2", 54).n(34.5, 2.5, "A2 E3", 54); v2.n(32.0, 2.5, "B3 F#4", 50).n(34.5, 2.5, "C#4 E4", 50); fl.line(32.0, b, "-:2 F#5:2 E5:2.6 D5:.5 E5:.5", 46)
    for p in (va, vc, v2): p.ex((32.0, .30), (33.4, .52), (34.6, .42), (36.0, .55), (36.95, .34))
    fl.ex((32, .3), (33.6, .55), (36.9, .3))


def tremor():
    """37-45.5: the ground shakes, birds burst out, the hand tears loose"""
    t = 37.0; b = BT
    trc.n(t - .5, 4 * b + .6, "B2 F#3", 74).n(t + 4 * b, 4 * b, "G2 D3", 76).n(t + 8 * b, 4 * b, "E2 B2", 80).n(t + 12 * b, 4 * b, "F#2 C#3", 84); trm.n(t, 4 * b, "D4 F#4", 66).n(t + 4 * b, 4 * b, "B3 D4", 68).n(t + 8 * b, 4 * b, "B3 E4", 72).n(t + 12 * b, 4 * b, "C#4 E4", 78)
    trc.ex((36.5, .05), (38.0, .62), (41.2, .50), (45.3, .96)); trm.ex((37, .2), (38.4, .55), (41.2, .44), (45.3, .92))
    for i in range(16): v1f.n(t + .02 + i * .062, .11, ["B4", "C#5", "D5", "F#5", "B5", "C#6", "D6", "F#6"][i % 8 if i < 8 else 7 - (i % 8) // 2], 66 + i, .004); v2f.n(t + .05 + i * .062, .11, ["F#4", "B4", "C#5", "D5", "F#5", "B5", "C#6", "D6"][i % 8 if i < 8 else 7 - (i % 8) // 2], 58 + i, .004)
    fl.line(t, b / 4, " ".join(f"{q}:1" for q in ("B5 C#6 D6 C#6 " * 3 + "B5 A5 F#5 D5").split()), 70); fl.ex((37, .7), (39.5, .25))
    cym.n(37.0, 3, "49", 62); bdr.n(37.0, 1, "C3", 84)
    for k in range(4, 16):
        for j in (0, .5): vcf.n(t + (k + j) * b, .20, ("G2" if k < 8 else ("E2" if k < 12 else "F#2")) if j == 0 else ("G3" if k < 8 else ("E3" if k < 12 else "F#3")), 62 + k * 2 + (j == 0) * 8, .006)
    vcf.ex((37, .6), (45.3, .9)); cb.n(t, 4 * b, "B1", 70).n(t + 4 * b, 4 * b, "G1", 70).n(t + 8 * b, 4 * b, "E1", 74).n(t + 12 * b, 4 * b, "F#1", 78); cb.ex((36.9, .3), (45.3, .92))
    hrn.line(t + 4 * b, b, "D3:3 E3:1 G3:3.6 -:.4 F#3:2 A#3:2", 66); hr2.line(t + 4 * b, b, "B2:4 E3:4 C#3:4", 60); hrn.ex((39, .35), (45.3, .85)); hr2.ex((39, .3), (45.3, .8))
    for i in range(30): tim.n(41.3 + i * .138, .16, "B1" if i < 15 else "F#2", 26 + i * 1.9, .006)
    cym.n(43.4, 2.2, "57", 34)


def rise():
    """45.46-56: it gets up"""
    t = 37.0 + 16 * BT; b = BT
    ch = (("B1", "B2 F#3", "D4 F#4", "B"), ("C#2", "A2 E3", "C#4 E4", "A"), ("D2", "D3 A3", "F#4 A4", "D"), ("G1", "G2 D3", "G4 B4", "G"), ("A1", "A2 E3", "A4 C#5", "A"))
    for i, (r, lo, mid, k) in enumerate(ch):
        q = t + i * 4 * b; cb.n(q, 4 * b, r, 82); vc.n(q, 4 * b, lo, 76); va.n(q, 4 * b, mid, 72); tbn.n(q, 3.9 * b, lo.split()[1], 60 + 5 * i); tba.n(q, 3.9 * b, r, 62 + 5 * i)
        for j in range(8): vcf.n(q + j * b / 2, .19, lo.split()[j % 2] if j % 4 else lo.split()[0], 74 + i * 4 + (j % 4 == 0) * 10, .006); v2f.n(q + j * b / 2, .18, mid.split()[j % 2], 62 + i * 5, .006)
        tim.n(q, .8, {"B": "B1", "A": "A1", "D": "D2", "G": "G1"}[k], 70 + i * 6)
    hrn.line(t, b, "B3:1 D4:1 F#4:2 E4:3 D4:.5 E4:.5 F#4:1 A4:1 C#5:2 B4:3 A4:1 G4:1 A4:1 B4:1 C#5:1", 92); hr2.line(t, b, "F#3:1 B3:1 D4:2 C#4:3 B3:.5 C#4:.5 D4:1 F#4:1 A4:2 G4:3 D4:1 E4:1 F#4:1 G4:1 A4:1", 80)
    v1.line(t + 8 * b, b, "D5:2 E5:1 F#5:1 G5:3 A5:1 B5:1 C#6:1 D6:1 E6:1", 80); trv.n(t + 12 * b, 4 * b, "D5 G5", 70).n(t + 16 * b, 4 * b, "E5 A5", 76)
    for p, x, y in ((cb, .62, 1), (vc, .56, 1), (va, .5, .96), (hrn, .60, 1), (hr2, .55, .95), (tbn, .4, 1), (tba, .4, 1), (vcf, .6, .95), (v2f, .45, .9)): p.ex((45.4, x), (51.7, .5 * x + .5 * y), (55.9, y))
    v1.ex((49.5, .35), (52, .7), (55.9, 1)); trv.ex((51.7, .3), (55.9, .85))
    s = t + 12 * b                                                                    # the foot comes down
    bdr.n(s, 2, "C3", 118); cym.n(s, 3, "49", 78); tim.n(s, 1.2, "G1", 108)
    for i in range(24): tim.n(s + 4 * b + i * .087, .12, "A1", 38 + i * 2.6, .005)
    cym.n(s + 6 * b, 2, "57", 44)


def stand():
    """56-64.8: upright under the leaves, looking up. everything holds its breath"""
    t = 37.0 + 36 * BT
    bdr.n(t, 2, "C3", 92); cym.n(t, 4, "49", 70); tim.n(t, 1.5, "D2", 92); cb.n(t, 5.6, "D1 D2", 82).n(t + 5.6, 3.1, "A1", 52); vc.n(t, 2.9, "D3 A3", 80).n(t + 2.9, 2.8, "G2 D3", 66).n(t + 5.7, 3.0, "A2 E3", 50); va.n(t, 2.9, "F#4 A3", 78).n(t + 2.9, 2.8, "B3 F#4", 64).n(t + 5.7, 3.0, "B3 D4", 48)
    v2.n(t, 2.9, "D5 F#5", 76).n(t + 2.9, 2.8, "D5 A4", 62).n(t + 5.7, 3.0, "E5 A4", 46); v1.n(t, 2.9, "A5 D6", 80).n(t + 2.9, 2.8, "F#5 B5", 62).n(t + 5.7, 3.05, "A5 E6", 46); hr2.n(t, 2.2, "D4 F#4", 82); tbn.n(t, 1.9, "A3", 78); tba.n(t, 1.9, "D2", 78)
    for p in (cb, vc, va, v2, v1): p.ex((t, .96), (t + 1.6, .60), (t + 3.4, .52), (t + 5.4, .40), (t + 6.8, .20), (t + 8.2, .24), (t + 8.75, .12))
    for p in (hr2, tbn, tba): p.ex((t, .95), (t + 1.9, .2))
    hrn.line(t + .95, .56, "A3:1 D4:1 E4:1 F#4:2.6 E4:.7 D4:.7 A4:3.4", 80); hrn.ex((t + .5, .55), (t + 3.2, .72), (t + 5.8, .18)); hrp.roll(t + 2.9, 2.6, "G2 D3 B3 F#4 A4 D5", 52, .11); hrp.roll(t + 4.9, 2.6, "A2 E3 B3 D4 A4 E5", 46, .12)
    for i, q in enumerate(("A5", "D6", "E6", "A6")): cel.n(t + 4.35 + i * .33, 1.6, q, 38)


def wind():
    """64.83-71.75: fire, then the ring of wind, then the crouch"""
    t = 64.83
    bdr.n(t, 2, "C3", 122); cym.n(t, 4, "49", 104).n(t, 4, "57", 90); tim.n(t, 1.4, "A1", 114); tba.n(t, 1.75, "A1", 100); tbn.n(t, 1.7, "E3 A3", 98); hrn.n(t, 1.7, "A4", 104); hr2.n(t, 1.7, "E4", 98); tpt.n(t, 1.6, "E5 A5", 86)
    cb.n(t, 1.75, "A1 A2", 100); vc.n(t, 1.75, "A2 E3", 96); va.n(t, 1.75, "A3 E4", 92); v2.n(t, 1.75, "A4 E5", 90); v1.n(t, 1.75, "A5 E6", 92)
    r = 66.5; q = 68.45; s = 70.0
    for x, d, c in ((r, q - r, ("Bb1", "Bb2 F3", "D4 F4", "A4 D5", "F5 A5", "D4", "F4")), (q, s - q, ("C2", "C3 G3", "E4 G4", "C5 E5", "G5 D6", "E4", "G4")), (s, 1.62, ("A1", "A2 E3", "D4 E4", "G4 D5", "E5 A5", "D4", "E4"))):
        k = 92 if x < s else 78; cb.n(x, d, c[0], k); vc.n(x, d, c[1], k); va.n(x, d, c[2], k - 4); v2.n(x, d, c[3], k - 4); v1.n(x, d, c[4], k); hr2.n(x, d * .97, c[5], k); hrn.n(x, d * .97, c[6], k); tba.n(x, d * .97, c[0], k - 6); tbn.n(x, d * .97, c[1].split()[1], k - 6); cho.n(x, d, c[2] + " " + c[3], 82)
    for i, w in enumerate("Bb2 D3 F3 A3 C4 D4 F4 A4 C5 D5 F5 A5 C6 D6 F6 A6".split()): hrp.n(r - .10 + i * .052, 2.0, w, 62 + i * 2, .003)
    for i, w in enumerate("C3 E3 G3 B3 C4 D4 E4 G4 B4 C5 D5 E5 G5 B5 C6 E6".split()): hrp.n(q - .05 + i * .052, 1.6, w, 60 + i * 2, .003)
    cym.n(r, 4, "49", 84); bdr.n(r, 2, "C3", 100); tim.n(r, 1.2, "Bb1", 96); tim.n(q, 1.2, "C2", 92); glk.n(r + .7, 1.5, "D6 A6", 52)
    for p in (cb, vc, va, v2, v1): p.ex((64.8, 1), (65.8, .72), (66.45, .7), (67.2, 1), (68.4, .82), (69.2, .95), (70.0, .40), (71.55, .95))
    for p in (hrn, hr2, tba, tbn): p.ex((64.8, 1), (66.2, .55), (66.5, .8), (68.4, .8), (69.9, .7), (70.0, .3), (71.55, .9))
    tpt.ex((64.8, .9), (66.4, .5)); cho.ex((66.4, .3), (67.6, .9), (69.8, .8), (70.0, .3), (71.5, .8))
    for i in range(21): tim.n(70.0 + i * .074, .1, "A1", 34 + i * 3.6, .004)
    cym.n(69.9, 1.8, "57", 40); trc.n(70.0, 1.6, "A2 E3", 86); trc.ex((70.0, .25), (71.55, 1)); trm.n(70.0, 1.6, "D4 G4", 82); trm.ex((70.0, .2), (71.55, 1))


def flight():
    """71.75-88.67: the theme, whole"""
    t = 71.75; b = BT
    T1 = "B4:1 D5:1 F#5:2 E5:3 D5:.5 E5:.5 F#5:1 A5:1 C#6:2 B5:3 A5:1 G5:1.5 F#5:.5 G5:1 B5:1 A5:2 F#5:1 E5:1 D5:1 E5:1 F#5:1 A5:1 E5:3.85"
    v1.line(t, b, T1, 104, tr=12); v2.line(t, b, T1, 98); hrn.line(t, b, T1, 98, tr=-12); tpt.line(t, b, "-:4 -:3 D5:.5 E5:.5 F#5:1 A5:1 C#6:2 B5:3 A5:1 -:8 D5:1 E5:1 F#5:1 A5:1 E5:3.85", 82, tr=0); fl.line(t, b, T1, 78, tr=12)
    hr2.line(t, b, "D4:2 F#4:2 E4:2 C#4:2 E4:2 A4:2 F#4:2 D4:2 G4:2 E4:2 F#4:2 D4:2 B3:2 C#4:2 D4:2 C#4:1.8", 84)
    ch = (("G1", "G2 D3", "B3 F#4", "G2 D3 G3 B3 D4 F#4 B4 D5"), ("A1", "A2 E3", "C#4 E4", "A2 E3 A3 C#4 E4 A4 C#5 E5"), ("F#1", "F#2 C#3", "A3 E4", "F#2 C#3 F#3 A3 C#4 E4 A4 C#5"), ("B1", "B2 F#3", "D4 F#4", "B2 F#3 B3 D4 F#4 A4 D5 F#5"),
          ("E1", "E2 B2", "G3 D4", "E2 B2 E3 G3 B3 D4 G4 B4"), ("F#1", "D3 A3", "D4 F#4", "F#2 A2 D3 F#3 A3 D4 F#4 A4"), ("G1", "G2 D3", "B3 D4", "G2 D3 G3 B3 D4 F#4 B4 D5"), ("A1", "A2 E3", "D4 E4", "A2 E3 A3 D4 E4 A4 D5 E5"))
    for i, (r, lo, mid, arp) in enumerate(ch):
        q = t + i * 4 * b; e = 4 * b * (1 if i < 7 else .97)
        cb.n(q, 2 * b, r, 100).n(q + 2 * b, 2 * b, r, 90); tba.n(q, e * .96, r, 78); tbn.n(q, e * .96, lo.split()[1], 80); va.n(q, e, mid, 90); cho.n(q, e, mid + " " + mid.split()[0].replace("3", "4"), 84)
        for j in range(8): vcf.n(q + j * b / 2, .24, lo.split()[(j % 4) in (2, 3)] if j % 2 == 0 else lo.split()[1], 88 + (j % 4 == 0) * 10, .006)
        for j in range(16): w = arp.split(); hrp.n(q + j * b / 4, 1.0, w[j if j < 8 else 15 - j], 66 + (j == 0) * 14, .004)
        for j in range(8): w = arp.split(); pno.n(q + j * b / 2, .9, w[(j + 2) % 8 if j < 6 else 7 - (j - 6)], 58, .006)
        tim.n(q, .9, {"G1": "G1", "A1": "A1", "F#1": "F#2", "B1": "B1", "E1": "E2"}[r], 92); tim.n(q + 3 * b, .4, {"G1": "G1", "A1": "A1", "F#1": "F#2", "B1": "B1", "E1": "E2"}[r], 64)
        pno.ped((q - .01, q + e - .05))
        if i in (0, 4): cym.n(q, 5, "49", 108 if i == 0 else 88); bdr.n(q, 2, "C3", 124 if i == 0 else 100)
        if i in (2, 6): cym.n(q, 3, "57", 60)
    cym.n(t + 14.6 * b, 1.2, "57", 44)
    for i in range(20): tim.n(t + 28 * b + i * .098, .12, "A1", 88 - i * 2.6, .005)
    for p in (v1, v2, hrn, tpt, fl): p.ex((t, 1), (t + 8 * b, .90), (t + 14 * b, 1), (t + 17 * b, .88), (t + 27 * b, 1), (t + 29 * b, .85), (t + 32 * b, .26))
    for p in (cb, vcf, tba, tbn, va, hr2, cho): p.ex((t, .95), (t + 8 * b, .82), (t + 15 * b, .95), (t + 27 * b, .92), (t + 32 * b, .20))


def after():
    """88.67-98.7: the clearing, empty and light"""
    t = 88.67
    pno.roll(t, 4.2, "D2 A2 F#3 A3", 50, .16).n(t + .30, 3.0, "D5", 54); pno.line(t + 1.95, .56, "A4:1 D5:1 E5:1 F#5:3", 50); pno.roll(t + 3.9, 3.2, "G2 D3 B3 D4", 44, .15); pno.line(t + 5.45, .62, "E5:1.5 D5:1 -:.0", 44); pno.roll(t + 7.0, 3.2, "D2 A2 F#3 A3 E4", 42, .17); pno.n(t + 8.05, 2.2, "A5", 38).n(t + 8.4, 2.0, "D6", 36)
    pno.ped((t, t + 3.85), (t + 3.9, t + 6.95), (t + 7.0, t + 10.6))
    va.n(t, 3.95, "F#4 A3", 56).n(t + 3.9, 3.2, "G3 D4", 50).n(t + 7.0, 3.0, "A3 E4", 48); vc.n(t, 3.95, "D3 A3", 56).n(t + 3.9, 3.2, "G2 D3", 50).n(t + 7.0, 3.0, "D2 A2", 48); v1.n(t, 4.4, "A5", 50).n(t + 3.9, 3.2, "B5", 44).n(t + 7.0, 3.0, "A5", 42)
    for p in (va, vc): p.ex((t + .02, .32), (t + 1.6, .48), (t + 5, .38), (t + 7.4, .34), (t + 9.7, 0))
    v1.ex((t + .02, .26), (t + 2, .34), (t + 7.4, .22), (t + 9.6, 0))
    for d, q in ((2.4, "A6"), (2.53, "B6"), (6.3, "F#6")): cel.n(t + d, 1, q, 32, .004)


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in (dawn, light, lamp, eyes, tremor, rise, stand, wind, flight, after): f()
    stems = {}
    for p in Part.all: stems.setdefault(p.stem, []).append(p)
    J = []
    for k, ps in stems.items():
        smf(ps, f"{OUT}/{k}.mid"); J.append(subprocess.Popen(["fluidsynth", "-ni", "-q", "-g", "0.5", "-r", "48000", "-o", "synth.reverb.active=0", "-o", "synth.chorus.active=0", "-o", "synth.dynamic-sample-loading=1", "-o", "synth.polyphony=512", "-O", "float", "-T", "wav", "-F", f"{OUT}/{k}.wav", SF, f"{OUT}/{k}.mid"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE))
        if len(J) % 2 == 0: [j.wait() for j in J]
    for j in J:
        j.wait(); e = j.stderr.read().decode()
        if j.returncode or "error" in e.lower(): print(e[:300])
    print("stems:", ", ".join(stems), "notes:", sum(len(p.ev) for p in Part.all))


if __name__ == "__main__": main()
