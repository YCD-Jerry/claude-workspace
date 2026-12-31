"""The music of The Fox's Tail.  python score.py, then python sound.py

Two tunes. The fox has one (clarinet): it climbs, and lets itself down again. The lamb has three notes (celesta): pat, pat, there.
They are heard apart all through the film; the lamb's three notes turn up wherever a tail has "luckily" not slipped out.
When it tucks the tail in before our eyes, both sound together for the first time, and it turns out they were always two voices of one song."""

from midi import Part, play
from foley import at

cla = Part("wind", "clarinet", -0.15, 104)
flu = Part("wind", "flute", 0.25, 88)
obo = Part("wind", "oboe", 0.1, 84)
bsn = Part("wind", "bassoon", 0.3, 100)
hrn = Part("wind", "horn", -0.35, 92)
tba = Part("wind", "tuba", 0.1, 104)
piz = Part("pluck", "pizzicato", -0.2, 104)
bas = Part("pluck", "bass", 0.1, 96)
hrp = Part("pluck", "harp", -0.45, 100)
cel = Part("pluck", "celesta", 0.40, 100)
box = Part("pluck", "musicbox", 0.45, 92)
glk = Part("pluck", "glockenspiel", 0.4, 56)
tmp = Part("low", "timpani", 0.05, 104)
tko = Part("low", "taiko", -0.05, 104)
v1 = Part("strings", "slowstrings", -0.40, 100, bank=20)
v2 = Part("strings", "slowstrings", -0.15, 88, bank=25)
va = Part("strings", "slowstrings", 0.15, 92, bank=30)
vc = Part("strings", "slowstrings", 0.40, 100, bank=40)
cb = Part("strings", "slowstrings", 0.25, 96, bank=50)
trm = Part("strings", "tremolo", -0.1, 96, bank=25)
trl = Part("strings", "tremolo", 0.3, 100, bank=40)
BOWS = (v1, v2, va, vc, cb)

#        the fox                    the lamb                     bass  chord      strings underneath
SONG = [("B4:1 D5:1 G5:1", "-:1 D6:.5 D6:.5 B5:1", "G2", "B3 D4", "G2 D3 B3 D4"),
        ("F#5:1 E5:2", "-:1 B5:.5 B5:.5 G5:1", "E2", "G3 B3", "E2 B2 G3 B3"),
        ("E5:1 D5:1 C5:1", "-:1 C6:.5 C6:.5 G5:1", "C2", "G3 E4", "C3 G3 E4"),
        ("D5:3", "-:1 D6:.5 D6:.5 B5:1", "B1", "G3 D4", "B2 G3 D4"),
        ("C5:1 E5:1 A5:1", "-:1 E6:.5 E6:.5 C6:1", "A1", "C4 E4", "A2 E3 C4"),
        ("G5:1 D5:2", "-:1 D6:.5 D6:.5 B5:1", "B1", "G3 D4", "B2 G3 D4"),
        ("C5:1 B4:1 A4:1", "-:1 C6:.5 C6:.5 A5:1", "D2", "F#3 C4", "D3 F#3 C4"),
        ("G4:3", "-:1 B5:.5 D6:.5 G6:1", "G1", "B3 D4", "G2 D3 B3")]  # fmt: skip


def song(t, B, bars, fox=None, lamb=None, v=70, dance=0, under=0, tr=0, leg=1.0, low=0):
    """bars of the song from second t on, a beat of B seconds: who sings, how loud the plucked waltz and the held strings below it are"""
    for k, i in enumerate(bars):
        f, l, b, c, s = SONG[i]
        T = t + 3 * k * B
        fox and [p.line(T, B, f, v + d, leg, tr=r + tr) for p, d, r in fox]
        lamb and [p.line(T, B, l, v + d, 0.95, tr=r + tr) for p, d, r in lamb]
        if dance:
            bas.n(T, 0.4 * B + 0.1, b, dance + 6)
            [piz.n(T + j * B, 0.22, c, dance - 6) for j in (1, 2)]
        if under:
            q = s.split()
            vc.n(T, 3 * B * 1.03, " ".join(q[:2]), under)
            va.n(T, 3 * B * 1.03, " ".join(q[2:]), under - 4)
    return t + 3 * len(bars) * B


def pat(t, p=None, v=66, beat=0.24, notes="D6 D6 B5", hold=1.6):
    """the lamb's three notes, by themselves"""
    a, b, c = notes.split()
    for q in p or (cel,):
        q.n(t, beat, a, v, 0.003).n(t + beat, beat, b, v - 4, 0.003).n(t + 2 * beat, hold, c, v + 3, 0.003)


def swell(parts, *pts):
    [p.ex(*pts) for p in parts]


def fold():  # 1
    t = at("c101")
    vc.n(t, 10.6, "E2 B2", 58)
    va.n(t + 2, 8.6, "E3", 46)
    swell((vc, va), (t, 0.0), (t + 2.0, 0.55), (t + 5.2, 0.42), (t + 8.0, 0.55), (at("c103"), 0.0))
    cla.line(t + 0.7, 0.66, "G4:1 B4:1 E5:1.4 D5:.8 C5:2.4", 66)
    # one low note for every peg with nothing on it, and a light for the one that is not empty
    for f, q in ((10, "E3"), (32, "D3"), (54, "C3"), (76, "B2")):
        hrp.n(at("c102", f), 1.6, q, 62)
    c = at("c102", 98)
    cel.roll(c, 2.2, "G4 B4 D5 G5", 54, 0.07)
    hrp.n(c, 2.0, "G2 D3", 56)
    c = at("c103", 24)
    for i in range(7):
        bsn.n(c + i * 0.095, 0.10, ("E2", "F2")[i % 2], 74 - 4 * i)
    pat(at("c103", 47), (box,), 50, 0.26)
    t = at("c104", 4)
    song(t, 0.46, (0, 1, 2), fox=((obo, -2, 0),), lamb=((box, -8, 0),), v=58)
    hrp.roll(t, 2, "G2 D3 B3", 46).roll(t + 1.38, 2, "E2 B2 G3", 46).roll(t + 2.76, 2, "C3 G3 E4", 46)
    # it thinks. Oh!
    t = at("c105")
    for i, q in enumerate("E3 F#3 G3 A3 A#3".split()):
        piz.n(t + 0.42 + i * 0.42, 0.2, q, 58 + 4 * i, 0.003)
    glk.n(at("c105", 62), 1.6, "D6 G6", 62, 0.002)
    piz.n(at("c105", 62), 0.4, "G3 B3 D4 G4", 80, 0.004)
    # up, a bite, down
    t, b = at("c106", 24), at("c106", 38)
    for i, q in enumerate("D4 E4 F#4 A4 B4 D5 F#5".split()):
        piz.n(t + i * 0.075, 0.14, q, 62 + 4 * i, 0.002)
    for i, q in enumerate("G5 E5 D5 B4 A4 G4 E4 D4 B3 A3 G3".split()):
        hrp.n(b + 0.02 + i * 0.052, 0.7, q, 74 - 2 * i, 0.002)
    tmp.n(at("c106", 53), 0.9, "G2", 72, 0.002)
    for i, q in enumerate("B2 C3 B2 A#2 B2".split()):
        bsn.n(at("c106", 58) + i * 0.17, 0.13, q, 70)
    # a sheep, or so
    t = at("c107", 26)
    glk.n(t, 0.8, "D6", 50, 0.002)
    B = (at("c107", 64) - t) / 5
    bsn.line(t + 0.05, B, "B2:1 D3:1 G3:1 F#3:1 E3:1", 82, 0.5)
    for j, (b_, c_) in enumerate((("G1", ""), ("", "B3 D4"), ("", "B3 D4"), ("E1", ""), ("", "G3 B3"))):
        b_ and bas.n(t + j * B, 0.3, b_, 72)
        c_ and piz.n(t + j * B, 0.2, c_, 56)
    c = at("c107", 73)
    trm.n(c, 0.85, "D#5 E5", 66)
    trm.ex((c, 0.7), (c + 0.8, 0.0))
    cla.line(at("c107", 84), 0.055, "B4:1 A#4:1 A4:1 G#4:1 G4:1 F#4:1 F4:1 E4:1 D#4:1 D4:2", 66)
    piz.n(at("c107", 97), 0.3, "G2 D3 G3", 78, 0.003)
    bsn.line(at("c107", 112), 0.26, "D3:1 D3:1 G3:2", 72, 0.6)


def flock():  # 2
    t, stop = at("c201"), at("c202", 14)
    B = 0.40
    # very much a sheep
    n = int((stop - t) / B)
    M = "B2 D3 G3 F#3 E3 - E3 D3 C3 D3 - D3".split()
    for i in range(n):
        q = M[i % 12]
        q != "-" and bsn.n(t + i * B, 0.17, q, 80, 0.004)
        i % 2 or bas.n(t + i * B, 0.25, "G1 D2 E1 B1 C2 G1".split()[(i // 2) % 6], 70, 0.004)
        i % 2 and piz.n(t + i * B, 0.16, "B3 D4" if i < 4 or i > 9 else "G3 B3", 56, 0.004)
    # nothing at all, but for a thin high note
    trm.n(stop + 0.35, at("c205") - stop - 0.35, "B5", 48)
    trm.ex((stop + 0.35, 0.0), (stop + 2.2, 0.42), (at("c204", 40), 0.65), (at("c205") - 0.03, 0.0))
    pat(at("c202", 46), (cel,), 46, 0.2, hold=0.9)
    for f in (4, 12, 30, 38, 56, 64):
        tmp.n(at("c203", f), 0.4, "E2", 44 if f % 26 == 4 else 36, 0.003)
    tba.n(at("c204", 10), 1.3, "E1", 70)
    tba.ex((at("c204", 10), 0.5), (at("c204", 34), 0.8), (at("c204", 44), 0.1))
    # grass
    piz.n(at("c205", 40), 0.3, "E3 B3 E4", 70, 0.003)
    for i in range(6):
        bsn.n(at("c205", 66) + i * 0.42, 0.22, ("B2", "A#2", "B2", "C3", "B2", "A#2")[i], 66 - 2 * i)
        piz.n(at("c205", 66) + i * 0.42 + 0.21, 0.15, "F#3", 46)
    v1.line(at("c205", 80), 0.5, "F#5:1 G5:.5 F#5:2", 46)
    v1.ex((at("c205", 80), 0.2), (at("c205", 100), 0.6), (at("c205", 130), 0.0))
    # four heads go down as one
    t = at("c206", 10)
    for i, q in enumerate("D5 B4 A4 G4 E4 D4 B3 A3 G3".split()):
        piz.n(t + i * 0.10, 0.16, q, 72 - 2 * i, 0.004)
    song(at("c206", 34), 0.36, (0,), dance=58)
    bsn.line(at("c206", 34), 0.36, "G3:.5 G3:.5 D3:1 -:1", 64, 0.6)
    # ptooey
    bsn.n(at("c207", 22), 0.16, "B1", 84, 0.003)
    piz.n(at("c207", 66), 0.3, "F#4 G4 C#5", 74, 0.003)
    pat(at("c207", 80), (cel,), 62, 0.22, hold=1.2)


def night():  # 3
    t = at("c301")
    vc.n(t, 8.0, "E2 B2", 54)
    va.n(t, 8.0, "G3", 44)
    v2.n(t + 1, 7.0, "F#4", 38)
    swell((vc, va, v2), (t, 0.1), (t + 2.5, 0.6), (t + 6.0, 0.45), (t + 8.0, 0.1))
    cel.n(at("c301", 36), 1.4, "F#5", 46).n(at("c301", 42), 1.6, "B5", 50)
    # on its toes, a stone, on its toes
    a, b = at("c302", 44), at("c302", 66)
    x, i = at("c302", 3), 0
    while x < at("c303", 18):
        if x < a or x > b:
            bas.n(x, 0.22, "E2 F2 E2 D#2".split()[i % 4], 58, 0.004)
            cla.n(x, 0.16, "E3 F3 G3 F3".split()[i % 4], 50, 0.004)
            i += 1
        x += 0.36
    # wider, and wider ..
    t, lean = at("c303", 6), at("c303", 92)
    trm.n(t, lean - t, "E4 F4 B4", 80)
    trl.n(t + 0.8, lean - t - 0.8, "E2 B2", 82)
    swell((trm, trl), (t, 0.05), (at("c303", 40), 0.35), (lean - 0.08, 0.95), (lean, 0.0))
    # .. and somebody leans on it
    pat(at("c303", 97), (cel, box), 60, 0.30, hold=2.6)
    s = at("c303", 112)
    e = at("c305")
    for p, q, d, k in ((vc, "G2 D3", 3.8, 60), (va, "B3 D4", 3.8, 54), (vc, "E2 B2", 2.2, 58), (va, "G3 B3", 2.2, 52), (vc, "C3 G3", 2.6, 56), (va, "E4 C4", 2.6, 52)):
        pass
    vc.n(s, 4.0, "G2 D3", 60).n(s + 4.0, e - s - 4.0, "C3 G3", 56)
    va.n(s, 4.0, "B3", 54).n(s + 4.0, e - s - 4.0, "E4", 50)
    v2.n(s + 1.0, 3.0, "D4", 50).n(s + 4.0, e - s - 4.0, "C4", 48)
    swell((vc, va, v2), (s, 0.0), (s + 2.0, 0.55), (s + 5, 0.62), (e - 0.6, 0.4), (e, 0.05))
    cla.line(at("c303", 160), 0.62, "B4:1 D5:1 G5:1.6 F#5:1 E5:2.2 E5:1 D5:1 C5:1", 60)
    # out it comes
    t = at("c305", 20)
    for i, q in enumerate("G3 D4 A4 B4 D5 F#5 A5".split()):
        hrp.n(t + i * 0.30, 2.4, q, 54, 0.004)
    va.n(at("c305"), 4.4, "D4 A4", 44)
    va.ex((at("c305"), 0.05), (at("c305", 50), 0.5), (at("c305", 104), 0.0))
    # the three notes, while nobody is looking
    pat(at("c305", 78), (box,), 58, 0.27, hold=1.2)
    # the tail!
    t = at("c306", 30)
    piz.n(t, 0.3, "D3 A3 D#4 A4", 88, 0.003)
    trm.n(t, 1.9, "D#5 A5", 70)
    trm.ex((t, 0.8), (at("c306", 48), 0.35), (at("c306", 74), 0.55), (at("c306", 80), 0.0))
    B = 0.34
    t = at("c306", 88)
    cla.line(t, B, "G5:1 F#5:.5 E5:.5 D5:1 B4:1 G4:1.6", 74, 0.8)
    bas.n(t, 0.3, "G1", 66).n(t + 3 * B, 0.3, "D2", 60)
    [piz.n(t + j * B, 0.2, "B3 D4", 54) for j in (1, 2, 4)]
    pat(at("c306", 100), (box,), 44, 0.24, hold=1.0)


def days():  # 4
    t = at("c401")
    B = (at("c402") - t) / 9
    song(t, B, (0, 1, 2), fox=((flu, 0, 0), (v1, -12, 0)), lamb=((cel, -10, 0),), v=74, dance=66)
    swell((v1,), (t, 0.4), (t + 4, 0.6), (at("c402"), 0.1))
    # the same night music, and it is already out of breath
    t = at("c402")
    trm.n(t + 0.1, 1.5, "E4 F4 B4", 70)
    trm.ex((t + 0.1, 0.05), (at("c402", 26), 0.6), (at("c402", 44), 0.0))
    cla.line(at("c402", 46), 0.42, "D5:1 B4:1 G4:3", 60)
    vc.n(at("c402", 46), 2.2, "G2 D3", 50)
    vc.ex((at("c402", 46), 0.1), (at("c402", 66), 0.5), (at("c403"), 0.1))
    pat(at("c403", 12), (box,), 52, 0.22, hold=1.0)
    bsn.line(at("c403", 44), 0.2, "D3:1 C3:1 B2:1 A2:3", 54)
    # there is grass
    t = at("c404")
    B = (at("c405") - t) / 12
    song(t, B, (4, 5, 6, 7), fox=((v1, 0, 0), (cla, 0, 0)), lamb=((cel, -12, 0),), v=72, dance=62, under=48)
    swell((v1, va, vc), (t, 0.45), (t + 3.2, 0.70), (at("c405"), 0.35))
    # and this blade is for you
    t = at("c405")
    B = (at("c406") - t) / 9
    song(t, B, (0, 1, 3), fox=((obo, 0, 0),), v=66, under=50)
    hrp.roll(t, 2, "G2 D3 B3 D4", 52).roll(t + 3 * B, 2, "E2 B2 G3 B3", 52).roll(t + 6 * B, 2, "B2 G3 D4", 52)
    swell((va, vc), (t, 0.3), (t + 3, 0.6), (at("c406"), 0.05))
    pat(at("c405", 112), (cel,), 58, 0.22, hold=1.0)
    # whose feet are these?
    t = at("c406")
    for i, q in enumerate("E3 - G3 A#3 - A3 E3 - D#3".split()):
        q != "-" and bsn.n(t + 0.2 + i * 0.30, 0.18, q, 66, 0.004)
    tba.n(at("c406", 52), 0.9, "E1", 72)
    piz.n(at("c406", 71), 0.3, "D#4 A4", 76, 0.003)
    for i, q in enumerate("G4 F#4 E4 D4".split()):  # one, two, three, four of them look elsewhere
        piz.n(at("c406", 74 + 5 * i), 0.18, q, 60, 0.003)
    bsn.line(at("c406", 104), 0.2, "G2:.7 -:.3 G2:.7", 62)
    # somebody has to stay awake
    t = at("c407")
    song(t, (at("c501") - t) / 9, (0, 1, 7), fox=((box, 0, 0),), v=56, under=46)
    swell((va, vc), (t, 0.1), (t + 2.5, 0.5), (at("c501"), 0.05))


def wolves():  # 5
    t, e = at("c501"), at("c504")
    trl.n(t, e - t, "E2 F2", 78)
    cb.n(t, e - t, "E1", 74)
    swell((trl, cb), (t, 0.1), (at("c501", 80), 0.6), (at("c502", 60), 0.5), (at("c503", 90), 0.95), (e, 0.05))
    for c, f, v in [("c501", f, 50 + f // 8) for f in range(20, 108, 22)] + [("c502", f, 58) for f in (10, 34, 58)] + [("c503", f, 66 + f // 6) for f in (0, 20, 40, 60, 78)]:
        tko.n(at(c, f), 0.8, "E2", v, 0.003)
    hrn.n(at("c501", 62), 1.6, "E3 F3 B3", 60)
    hrn.ex((at("c501", 62), 0.1), (at("c501", 86), 0.8), (at("c501", 104), 0.0))
    # what am I. What are you. What is this I have on
    t = at("c504", 6)
    cla.line(t, 0.58, "G4:1 B4:1 E5:1.5 -:.5 D5:1 C5:2 -:.6 A4:1 B4:2.2", 62)
    vc.n(t, 2.3, "E2 B2", 54).n(t + 2.35, 1.7, "C3 G3", 52).n(t + 4.0, 1.75, "B2 F#3", 56)
    vc.ex((t, 0.1), (t + 2, 0.5), (t + 5.0, 0.6), (at("c505", 8), 0.0))
    # nothing. The wind, the fleece; and one high thread
    v1.n(at("c505", 60), 3.2, "B5", 44)
    v1.ex((at("c505", 60), 0.0), (at("c505", 100), 0.5), (at("c505", 138), 0.65), (at("c506"), 0.0))
    cla.line(at("c505", 92), 0.52, "B4:1 D5:1 G5:2", 58)
    # teeth
    t = at("c506", 8)
    for i in range(13):
        vc.n(t + i * 0.2, 0.15, "E2 E3" if i % 4 else "E2 B2 E3", 88 - (i % 4 > 0) * 14, 0.003)
        i % 4 or tko.n(t + i * 0.2, 0.5, "E2", 82, 0.002)
    vc.ex((t, 0.85), (at("c507", 16), 1.0), (at("c507", 20), 0.0), (at("c507", 30), 0.0), (at("c507", 40), 0.8))
    trm.n(t, at("c507", 17) - t, "B4 E5", 72)
    trm.ex((t, 0.3), (at("c507", 17), 0.9), (at("c507", 18), 0.0))
    h = at("c507", 18)
    tko.n(h, 1.2, "C2 G2", 112, 0.001)
    tmp.n(h, 1.2, "E2", 104, 0.001)
    # three notes, that is as far as it gets. Up once more
    cla.line(at("c508", 26), 0.62, "B4:1 D5:1 G5:1.8", 62)
    va.n(at("c508", 40), 2.7, "E3 B3", 52)
    va.ex((at("c508", 40), 0.0), (at("c508", 96), 0.7), (at("c509", 12), 0.6), (at("c509", 14), 0.0))
    h = at("c509", 14)
    tko.n(h, 1.2, "C2 G2", 108, 0.001)
    tmp.n(h, 1.2, "D#2", 100, 0.001)
    # slower
    t = at("c510", 48)
    cla.line(t, 0.86, "B4:1 D5:1 G5:2.2", 58)
    vc.n(t, 4.0, "C2 G2", 60)
    va.n(t, 4.0, "E3 C4", 56)
    v2.n(t + 1.0, 3.0, "F#4 A4", 56)
    swell((vc, va, v2), (t, 0.0), (t + 1.6, 0.45), (at("c510", 138), 1.0), (at("c601", 4), 0.0))


def fleeces():  # 6, 7
    # fump
    hrp.n(at("c601", 30), 1.6, "E2", 60, 0.002)
    trl.n(at("c601", 40), at("c603", 100) - at("c601", 40), "E2 B2", 66)
    trl.ex((at("c601", 40), 0.0), (at("c602", 10), 0.3), (at("c602", 60), 0.35), (at("c602", 70), 0.8), (at("c603", 20), 0.35), (at("c603", 96), 0.9), (at("c603", 100), 0.0))
    hrp.n(at("c602", 12), 1.4, "G2", 66, 0.002)
    hrp.n(at("c602", 34), 1.4, "A2", 70, 0.002)
    c = at("c602", 64)
    tko.n(c, 1.6, "C2 G2", 112, 0.001)
    tba.n(c, 1.5, "E1", 96, 0.002)
    tmp.n(c, 1.4, "E2", 96, 0.002)
    # up, and up
    t = at("c603", 18)
    for i, q in enumerate("E3 F3 G3 A3 A#3 B3 C4 D4 D#4 E4 F4 G4".split()):
        trm.n(t + i * 0.30, 0.36, q + " " + q[:-1] + str(int(q[-1]) + 1), 60 + 3 * i)
        bsn.n(t + i * 0.30, 0.26, q[:-1] + str(int(q[-1]) - 1), 58 + 3 * i)
    trm.ex((t, 0.35), (at("c603", 100), 0.95), (at("c603", 104), 0.0))
    # and away, tails between their legs
    t = at("c604")
    for i, q in enumerate("E5 D5 B4 G4 E4 D4 B3 G3 E3 D3 B2 G2 E2".split()):
        piz.n(t + i * 0.13, 0.12, q, 84 - 2 * i, 0.003)
        i % 2 or bsn.n(t + i * 0.13, 0.12, q[:-1] + str(max(1, int(q[-1]) - 1)), 80 - 2 * i, 0.003)
    # I did that!
    t = at("c701", 2)
    flu.line(t, 0.24, "B4:.5 D5:.5 G5:1 D5:.5 G5:2.2", 74, 0.8)
    piz.n(t + 0.48, 0.25, "G3 B3 D4", 60).n(t + 1.0, 0.3, "G2 D3 B3", 64)
    tba.n(at("c701", 38), 2.2, "E1", 74)
    tba.ex((at("c701", 38), 0.0), (at("c701", 56), 0.7), (at("c701", 92), 0.15))
    # that is not a sheep
    t = at("c702", 16)
    trl.n(at("c702"), 2.2, "E2 B2", 80)
    trl.ex((at("c702"), 0.4), (at("c702", 50), 1.0), (at("c702", 54), 0.0))
    b = at("c702", 52)
    B = 0.50
    for p, q, v in ((hrn, "B3:1 D4:1 G4:1 F#4:1 E4:3", 92), (tba, "G1:3 E1:4", 90), (v1, "B4:1 D5:1 G5:1 F#5:1 E5:3", 86), (v2, "B3:1 D4:1 G4:1 F#4:1 E4:3", 80)):
        p.line(b, B, q, v)
    vc.n(b, 1.5, "G2 D3", 88).n(b + 1.5, 2.2, "E2 B2", 88)
    swell((v1, v2, vc, hrn), (b, 0.9), (b + 1.5, 1.0), (b + 3.2, 0.75), (at("c703", 6), 0.0))
    tko.n(b, 1.5, "C2 G2", 108, 0.001).n(b + 1.5, 1.5, "C2", 98, 0.001)
    tmp.n(b, 1.4, "G2", 98, 0.001).n(b + 1.5, 1.6, "E2", 94, 0.001)
    # nor is that. Nor that. Each of them has the tune, and each gets stuck
    for f, p, q, v in ((20, bsn, "B2:1 D3:1 G#3:2.4", 78), (52, obo, "B4:1 D5:1 G#5:2.4", 74), (84, hrn, "B2:1 D3:1 G#3:2.4", 80), (116, tba, "B1:1 D2:1 G#2:3.2", 92)):
        p.line(at("c703", f), 0.17, q, v, 0.8)
        piz.n(at("c703", f + 8), 0.25, "D3 G#3", 66, 0.003)
    hrn.ex((at("c703", 82), 0.9), (at("c703", 112), 0.8))
    piz.n(at("c703", 154), 0.3, "G2", 62)


def going():  # 8
    t = at("c801", 10)
    hrp.n(t, 2.4, "E3 B3", 48).n(at("c801", 50), 2.4, "D3 A3", 46).n(at("c801", 84), 2.6, "C3 G3", 46)
    v1.n(t, 4.0, "F#5", 36)
    v1.ex((t, 0.0), (t + 2, 0.4), (t + 4, 0.0))
    # the tune in the minor, walking off
    t = at("c802", 4)
    cla.line(t, 0.62, "G4:1 B4:1 E5:1 D5:1 C5:1.4 -:.4 A4:1 B4:1.8", 60)
    vc.n(t, 1.9, "E2 B2", 50).n(t + 1.86, 2.6, "C3 G3", 48)
    vc.ex((t, 0.1), (t + 2, 0.5), (t + 4.3, 0.1))
    # pat, pat, there
    s = at("c803", 60)
    pat(s, (cel, box), 60, 0.32, hold=2.6)
    t = at("c803", 108)
    B = (at("c901") - t) / 7.0
    song(t, B, (0, 1), fox=((v1, 4, 0), (cla, -4, 0)), v=66, under=62)
    v1.line(t + 6 * B, B, "E5:1", 60)
    swell((v1, va, vc), (t, 0.15), (t + 1.8, 0.75), (t + 3.6, 0.65), (at("c901", 12), 0.0))


def tail():  # 9
    t = at("c901")
    va.n(t, 5.2, "D4 A4", 48).n(t + 5.2, 3.4, "D4 B4", 46)
    vc.n(t, 5.2, "D3", 48).n(t + 5.2, 3.4, "G2 D3", 48)
    swell((va, vc), (t, 0.0), (t + 2.5, 0.55), (t + 6, 0.42), (at("c903"), 0.12))
    for i, q in enumerate("D4 A4 D5 F#5 A5".split()):
        hrp.n(t + 0.6 + i * 0.36, 2.4, q, 46)
    flu.line(at("c901", 74), 0.5, "A5:1 B5:1.5", 50)
    cel.n(at("c902", 30), 1.4, "F#5", 42)
    # the bear, the old wolf, the lynx: it has done this before
    c = "c903"
    pat(at(c, 50), (cel,), 62, 0.24, "D6 D6 B5", 0.9)
    pat(at(c, 70), (cel,), 60, 0.24, "B5 B5 G5", 1.2)
    piz.n(at(c, 40), 0.3, "G2", 56).n(at(c, 66), 0.3, "E2", 56).n(at(c, 100), 0.3, "C3", 54)
    [piz.n(at(c, f), 0.2, q, 44) for f, q in ((50, "B3 D4"), (57, "B3 D4"), (76, "G3 B3"), (84, "G3 B3"), (110, "G3 E4"), (120, "G3 E4"))]
    c = "c904"
    pat(at(c, 30), (cel,), 62, 0.24, "C6 C6 G5", 0.9)
    pat(at(c, 46), (cel,), 58, 0.22, "D6 D6 B5", 1.1)
    bas.n(at(c, 24), 0.3, "C2", 56).n(at(c, 42), 0.3, "B1", 56)
    flu.line(at(c, 62), 0.36, "C5:1 E5:1 A5:1", 56, 0.9)
    piz.n(at(c, 62), 0.3, "A2", 54).n(at(c, 71), 0.2, "C4 E4", 44).n(at(c, 80), 0.2, "C4 E4", 44)
    pat(at(c, 100), (cel,), 62, 0.26, "E6 E6 C6", 1.6)
    bas.n(at(c, 94), 0.3, "A1", 56)
    # every single morning
    t = at("c905", 6)
    va.n(t, 3.8, "F#4 C5", 46)
    vc.n(t, 3.8, "D3 A3", 48)
    swell((va, vc), (t, 0.0), (at("c905", 40), 0.62), (at("c905", 74), 0.4), (at("c906", 4), 0.1))
    box.n(at("c905", 30), 0.4, "D6", 44).n(at("c905", 38), 0.4, "D6", 40).n(at("c905", 46), 1.6, "B5", 46)
    # both tunes at once
    a = at("c906", 66)
    B = 20 / 24 / 3 * 1.5  # a push of the nose every two beats
    B = (at("c906", 86) - a) / 1.5
    t = a - B  # its first pat falls on the first push
    n = song(t, B, (0, 1, 2, 3), fox=((cla, 2, 0),), lamb=((cel, 2, 0), (box, -10, 0)), v=66, under=56)
    e = at("c1001")
    B2 = (e - n) / 12
    song(n, B2, (4, 5, 6, 7), fox=((v1, 6, 0), (cla, -6, 0)), lamb=((cel, 0, 0), (box, -10, 0)), v=70, under=66)
    v2.line(n, B2, "A4:3 B4:3 F#4:3 D4:3", 58)
    [hrp.roll(n + 3 * k * B2, 2.4, q, 50, 0.09) for k, q in enumerate(("A2 E3 C4 E4", "B2 G3 D4 G4", "D3 F#3 C4 F#4", "G2 D3 B3 D4"))]
    swell((v1, v2, va, vc), (t, 0.15), (t + 2.5, 0.5), (n, 0.72), (n + 5 * B2, 0.95), (n + 9 * B2, 0.70), (e + 0.4, 0.35))


def away():  # 10
    t = at("c1001", 6)
    tuck = at("c1001", 268)
    B = (tuck - 0.0 - t) / 22  # its last pat falls on the last tuck
    song(t, B, (0, 1, 2, 3, 4, 5, 6), fox=((flu, 0, 0), (v1, -4, 0)), v=74, dance=60, under=56)
    song(t + 9 * B, B, (3, 4, 5), lamb=((cel, -16, 0),), v=70)
    swell((v1, va, vc), (t, 0.35), (t + 9 * B, 0.75), (t + 18 * B, 0.6), (tuck, 0.25))
    pat(tuck, (cel, box), 68, 0.25, "D6 D6 G6", 2.6)
    f = tuck + 0.5
    vc.n(f, 2.6, "G2 D3", 56)
    va.n(f, 2.6, "B3 D4", 52)
    swell((vc, va), (f, 0.5), (f + 1.0, 0.55), (f + 2.5, 0.0))
    hrp.roll(f, 2.6, "G2 D3 G3 B3 D4 G4", 56, 0.06)
    piz.n(f + 1.5, 0.4, "G2 D3 G3", 58)


for part in (fold, flock, night, days, wolves, fleeces, going, tail, away):
    part()
if __name__ == "__main__":
    play()
