"""The music of the letter, 73 s in D, four beats to two seconds.  python score.py, then python sound.py

Everything grows out of four notes, D E F# and then A: the three blue marks on the post and the red one above them. She draws it (a2), he measures it (c3), and it ends the film (d2).
On the way each carrier has its own player: accordion for the bicycle, horn for the ferry, bassoon for the gull, marimba for the train, vibraphone for the town at dusk."""

from midi import Part, play
from foley import at

B = 0.5
gtr = Part("pluck", "guitar", -0.25, 92)
piz = Part("pluck", "pizzicato", 0.2, 96)
bas = Part("pluck", "bass", 0.05, 92)
hrp = Part("pluck", "harp", -0.4, 96)
glk = Part("bells", "glockenspiel", 0.4, 62)
box = Part("bells", "musicbox", 0.15, 96)
mar = Part("bells", "marimba", -0.3, 84)
vib = Part("bells", "vibraphone", 0.3, 88)
pno = Part("keys", "piano", 0.0, 96)
cla = Part("wind", "clarinet", 0.15, 104)
flu = Part("wind", "flute", -0.2, 94)
bsn = Part("wind", "bassoon", 0.25, 100)
acc = Part("wind", "accordion", -0.15, 84)
hrn = Part("wind", "horn", -0.3, 92)
v1 = Part("strings", "slowstrings", -0.45, 104, bank=20)
v2 = Part("strings", "slowstrings", -0.15, 92, bank=25)
va = Part("strings", "slowstrings", 0.2, 92, bank=30)
vc = Part("strings", "slowstrings", 0.45, 98, bank=40)
trm = Part("strings", "tremolo", -0.1, 84, bank=25)


def bounce(t, beats, root, chord, v=62, low=bas, high=gtr):
    """bass on the strong beats, a chord on the weak ones"""
    for k in range(beats):
        (low.n(t + k * B, 0.40, root, v + 10) if k % 2 == 0 else high.n(t + k * B, 0.32, chord, v - 4))


def broken(t, beats, notes, v=54, p=hrp, step=0.5):
    q = notes.split()
    for i in range(int(beats / step)):
        p.n(t + i * step * B, 1.3, q[i % len(q)], v - (i % 2) * 6, 0.004)


def pad(t, beats, hi, mid, low, v=72):
    v2.n(t, beats * B * 1.03, hi, v)
    va.n(t, beats * B * 1.03, mid, v)
    vc.n(t, beats * B * 1.03, low, v + 2)


def sea_side():
    t = at("a1")
    bounce(t, 3, "D2", "F#3 A3 D4")
    bounce(t + 3 * B, 2, "A2", "G3 A3 C#4")
    flu.line(t, B, "A5:.5 B5:.5 A5:.5 F#5:.5 A5:1 D6:1 C#6:.5 A5:.5", 84, 0.9)
    t = at("a2")
    bounce(t, 4, "D2", "F#3 A3 D4", 54)
    flu.line(t, B, "D6:.9", 70)
    piz.n(at("a2", 12), 0.2, "D4 A4", 78, 0.002)  # the book lies on her head
    for f, n, v in ((48, "D5", 74), (60, "E5", 76), (72, "F#5", 80), (90, "A5", 92)):  # last time, and now
        box.n(at("a2", f), 1.4, n, v, 0.002)
    glk.n(at("a2", 90), 1.6, "A6", 54, 0.002)
    hrp.n(at("a2", 48), 1.4, "D3 A3", 50).n(at("a2", 72), 1.4, "B2 F#3", 50).n(at("a2", 90), 1.8, "G2 D3 B3", 54)
    cla.n(at("a2", 110), 1.5, "E4", 62).ex((at("a2", 108), 0.3), (at("a2", 118), 0.75), (at("a3", 0) - 0.05, 0.25))  # and nobody there


def letter():
    t = at("a3")
    broken(t, 4, "D3 A3 D4 F#4 A4 F#4 D4 A3", 52)
    broken(t + 4 * B, 4, "G2 D3 G3 B3 D4 B3 G3 D3", 52)
    cla.line(t, B, "D5:1 E5:1 F#5:1 A5:1 B5:1.5 A5:.5 F#5:1.9", 82)
    cla.ex((t, 0.66), (t + 2, 0.88), (t + 3.9, 0.55))
    pad(t, 4, "F#4", "D4", "D3", 50)
    pad(t + 4 * B, 4, "G4", "D4", "G2", 50)
    t = at("a4")
    broken(t, 2, "E3 B3 E4 G4", 52)
    broken(t + 2 * B, 2, "A2 E3 A3 C#4", 52)
    broken(t + 4 * B, 4, "D3 A3 D4 F#4 A4 F#4 D4 A3", 50)
    pad(t, 2, "G4", "E4", "E3", 50)
    pad(t + 2 * B, 2, "G4", "C#4", "A2", 52)
    pad(t + 4 * B, 4, "F#4", "D4", "D3", 48)
    cla.line(t, B, "E5:1 F#5:1 G5:1 E5:1 D5:2.5", 82)
    cla.ex((t, 0.66), (t + 1.6, 0.9), (t + 3.4, 0.4))
    glk.n(at("a4", 62), 1.0, "D6", 56, 0.002).n(at("a4", 68), 1.4, "A6", 54, 0.002)
    t = at("a5")
    bounce(t, 4, "B2", "F#3 B3 D4", 58)
    bounce(t + 4 * B, 3, "A2", "G3 C#4 E4", 62)
    flu.line(t, B, "F#5:.5 B5:.5 D6:1 C#6:.5 B5:.5 F#5:1 A5:.5 B5:.5 C#6:1 E6:.9", 80, 0.92)
    piz.n(t + 6 * B, 0.2, "A3 E4", 70).n(t + 6.5 * B, 0.2, "A3 G4", 76)


def road():
    t = at("b1")
    bounce(t, 4, "D2", "F#3 A3 D4", 72)
    bounce(t + 4 * B, 3, "G2", "G3 B3 D4", 72)
    for k in range(7):
        piz.n(t + (k + 0.5) * B, 0.16, ("A4", "D5", "F#5", "A5", "G4", "B4", "D5")[k], 62)
    acc.line(t, B, "D5:1 E5:1 F#5:1 A5:1 B5:1.5 A5:.5 F#5:.95", 92, 0.94)
    acc.n(t, 4 * B, "F#3 A3", 46).n(t + 4 * B, 3 * B, "G3 B3", 46)
    t = at("b2")
    pad(t, 2, "B4", "G4", "E2 B2", 84)
    pad(t + 2 * B, 3, "A4", "E4", "A2 E3", 84)
    hrn.line(t, B, "E4:1 G4:1 B4:1.5 A4:.5 E4:.95", 96)
    hrn.ex((t, 0.75), (t + 1, 1), (t + 2.5, 0.7))
    broken(t, 5, "E3 B3 E4 G4 A3 C#4 E4 A4 C#5 E5", 58)
    bas.n(t, 0.9, "E2", 72).n(t + 2 * B, 1.3, "A2", 74)


def gull():
    t = at("b3")
    for k, (r, c) in enumerate((("B2", "D4 F#4"), ("F#2", "C#4 E4"))):
        bounce(t + 2 * k * B, 2, r, c, 58, bas, piz)
    bsn.line(t, B, "B2:.5 D3:.5 F#3:.5 D3:.5 C#3:.5 E3:.5 F#3:1", 90, 0.5)
    cla.line(at("b3", 26), B, "F#5:.25 G5:.25 F#5:.4", 70, 0.6)
    for i, f in enumerate((48, 58, 69)):  # it pulls, it pulls, it pulls
        bsn.n(at("b3", f), 0.16, ("E3", "F3", "F#3")[i], 96 + 5 * i, 0.002)
        piz.n(at("b3", f), 0.2, ("G3 C#4", "G#3 D4", "A#3 E4")[i], 82 + 8 * i, 0.002)
    for i, n in enumerate("B5 A5 F#5 E5 D5 B4 A4 F#4".split()):  # off it goes, the letter falls back
        piz.n(at("b3", 76) + i * 0.060, 0.15, n, 74 - 3 * i, 0.003)
    bsn.n(at("b3", 85), 0.2, "A2", 88, 0.002)
    bounce(at("b3", 96), 1, "A2", "E4 G4", 70)


def rails():
    t = at("b4")
    for k in range(24):
        mar.n(t + k * B / 4, 0.14, ("D4", "A4", "F#4", "A4")[k % 4] if k < 12 else ("D4", "B4", "G4", "B4")[k % 4], 66 if k % 4 == 0 else 48, 0.003)
    bounce(t, 3, "D2", "F#3 A3 D4", 74)
    bounce(t + 3 * B, 3, "G2", "G3 B3 D4", 74)
    hrn.line(t, B, "A3:1 D4:1 E4:1 F#4:1 A4:2", 88)
    hrn.ex((t, 0.85), (t + 2, 1), (t + 2.95, 0.6))
    v1.line(t, B, "F#5:3 G5:2.9", 78)
    v1.ex((t, 0.4), (t + 1.5, 0.75), (t + 2.95, 0.5))
    pad(t, 3, "A4", "F#4", "D3", 70)
    pad(t + 3 * B, 3, "B4", "G4", "G2", 70)
    t, i_, o = at("b5"), at("b5", 44), at("b5", 62)
    for k in range(14):
        mar.n(t + k * B / 4, 0.14, ("E4", "B4", "G4", "B4")[k % 4], 64 - k, 0.003)
    acc.line(t, B, "B4:1.5 A4:.5 G4:1 E4:.7", 66)
    bounce(t, 3, "E2", "G3 B3 E4", 60)
    trm.n(i_, o - i_ + 0.1, "E3 A3", 62)
    trm.ex((i_, 0.3), (i_ + 0.35, 0.6), (o, 0.15))
    vib.n(o, 2.4, "G3 B3 D4 F#4", 74, 0.01).n(o + B, 1.6, "A4", 62).n(o + 2 * B, 1.2, "B4", 58)
    bas.n(o, 1.2, "G2", 66)


def dusk():
    t = at("b6")
    for k, (r, c) in enumerate((("E2", "G3 B3 D4"), ("A2", "G3 C#4 E4"), ("D2", "F#3 A3 C#4"))):
        bas.n(t + 2 * k * B, 0.8, r, 76).n(t + (2 * k + 1.5) * B, 0.22, r, 60)
        vib.n(t + 2 * k * B, 0.9, c, 64).n(t + (2 * k + 1) * B, 0.7, c, 52)
    flu.line(t, B, "B4:1 D5:.5 E5:.5 C#5:1.5 A4:.5 F#4:1.9", 72)
    flu.ex((t, 0.6), (t + 1.2, 0.8), (t + 2.9, 0.3))


def home():
    t = at("c1")
    pno.n(t, 1.9, "B2 F#3", 46).line(t + B, B, "D4:1 F#4:1 E4:1", 46)  # a long day
    pno.n(t + 4 * B, 1.0, "G2 D3", 44)
    cla.line(t + 2 * B, B, "F#4:1 E4:.7", 50)
    for f, n, v in ((54, "D6", 52), (66, "E6", 56), (80, "F#6", 60)):  # red?
        box.n(at("c1", f), 1.5, n, v, 0.002)
    vc.n(at("c1", 84), 1.6, "G2 D3", 56).ex((at("c1", 84), 0.2), (at("c1", 104), 0.7), (at("c2", 0), 0.5))
    hrp.n(at("c1", 92), 1.6, "G3 B3 D4 A4", 50, 0.02)
    t = at("c2")
    pad(t, 3, "A4", "E4", "A2", 44)
    broken(t, 3, "A3 E4 A4 B4 E4 A4", 44)
    for i, n in enumerate("E6 D6 A5 F#5 D5 A4 F#4 D4".split()):  # the shell draws the ribbon after it
        hrp.n(at("c2", 42) + i * 0.058, 1.2, n, 64 - 2 * i, 0.002)
    t = at("c3")
    trm.n(t, 2.3, "A4", 40)
    trm.ex((t, 0.1), (t + 1.2, 0.5), (t + 2.3, 0.2))
    for f, n, v in ((36, "D5", 56), (48, "E5", 58), (60, "F#5", 62)):  # so tall she was
        pno.n(at("c3", f), 2.0, n, v, 0.002)
        box.n(at("c3", f), 1.6, n, v - 6, 0.002)
    vc.n(at("c3", 60), 1.35, "B2 F#3", 56)
    pno.n(at("c3", 92), 2.6, "A5", 78, 0.002)  # so tall she is
    box.n(at("c3", 92), 2.2, "A5", 82, 0.002)
    glk.n(at("c3", 92), 2.2, "A6", 52, 0.002)
    pno.n(at("c3", 92), 2.0, "G2 D3 B3", 50)


def there():
    """she stands before him: the whole tune at last, in the strings"""
    t = at("c3", 108)
    v1.line(t, B, "D5:1 E5:1 F#5:1 A5:1 B5:1.5 A5:.5 F#5:2", 104)
    v1.ex((t, 0.55), (t + 1.5, 0.80), (t + 2.5, 0.92), (t + 3.9, 0.70), (at("c4", 24), 0.9), (at("c4", 70), 0.92), (at("d1", 10), 0.82), (at("d1b", 58), 0.86))
    for p in (v2, va, vc):
        p.ex((t, 0.40), (t + 2.5, 0.80), (t + 3.9, 0.66), (at("c4", 70), 0.88), (at("d1", 10), 0.76), (at("d1b", 58), 0.82))
    pad(t, 4, "F#4 A4", "D4", "D2 A2", 90)
    pad(t + 4 * B, 4, "G4 B4", "D4", "G2 D3", 92)
    broken(t, 4, "D3 A3 D4 F#4 A4 D5 A4 F#4", 54)
    broken(t + 4 * B, 4, "G2 D3 G3 B3 D4 G4 D4 B3", 54)
    t = at("c4")
    v1.line(t, B, "E5:1 F#5:1 G5:1 B5:1 C#6:1 E6:1", 94)
    pad(t, 3, "G4 B4", "E4", "E2 B2", 82)
    pad(t + 3 * B, 3, "G4 C#5", "E4", "A2 E3", 88)
    hrn.n(t + 3 * B, 1.5, "A3 E4", 84).ex((t + 3 * B, 0.3), (at("d1"), 0.85), (at("d1", 58), 0.7))
    broken(t, 3, "E3 B3 E4 G4 B4 E5", 58)
    for i, n in enumerate("A3 C#4 E4 G4 A4 C#5 E5 G5 A5 C#6 E6 G6".split()):
        hrp.n(at("d1") - 0.72 + i * 0.058, 1.0, n, 58 + 3 * i, 0.002)
    t = at("d1")
    v1.line(t, B, "F#6:1.5 E6:.5 D6:1 A5:1 B5:.95", 84)
    flu.line(t, B, "F#6:1.5 E6:.5 D6:1 A5:1 B5:.95", 56)
    pad(t, 3, "F#4 A4 D5", "D4", "D2 A2", 76)
    pad(t + 3 * B, 2, "G4 B4", "D4", "G2 D3", 74)
    hrn.n(t, 1.5, "D4 F#4", 62).n(t + 3 * B, 0.95, "D4 G4", 60)
    bounce(t, 3, "D2", "F#3 A3 D4", 60)
    bounce(t + 3 * B, 2, "G2", "G3 B3 D4", 60)
    glk.n(t, 1.6, "F#6", 54)


def lane():
    """the same lane: the three notes run up to the fourth, and wait for it"""
    t = at("d1b")
    bounce(t, 3, "E2", "G3 B3 E4", 66)
    bounce(t + 3 * B, 2, "A2", "G3 C#4 E4", 72)
    flu.line(t, B, "G5:1 B5:1 D6:.5 E6:.5 F#6:.5 G6:.5 E6:.9", 78)
    v1.line(t, B, "G5:1 B5:1 D6:1 E6:1.9", 82)
    pad(t, 3, "G4 B4", "E4", "E2 B2", 74)
    pad(t + 3 * B, 2, "G4 C#5", "E4", "A2 E3", 82)
    glk.n(at("d1b", 22), 1.2, "B6", 56)  # she has seen him


def measured():
    t = at("d2")
    hrp.roll(t, 2.0, "A2 E3 A3 C#4 G4", 56)
    for i, n in enumerate("A4 A#4 B4 C5 C#5".split()):  # up on her toes
        piz.n(at("d2", 22) + i * 0.085, 0.15, n, 66 + 4 * i, 0.002)
    bsn.n(at("d2", 50), 0.5, "A3", 76).n(at("d2", 58), 0.35, "D3", 84, 0.002)  # and down again
    piz.n(at("d2", 62), 0.25, "D3 A3", 82, 0.002)
    for f, n, v in ((68, "D5", 74), (74, "E5", 78), (80, "F#5", 82), (92, "A5", 94)):
        box.n(at("d2", f), 1.6, n, v, 0.002)
    t = at("d2", 92)
    glk.n(t, 1.8, "A6", 52)
    v1.line(t, B, "A5:1 B5:1.5 A5:.5 F#5:1 E5:1 D5:2.2", 92)
    cla.line(t, B, "F#4:1 G4:2 A4:2 F#4:2.2", 66)
    pad(t, 1, "F#4 D5", "A3", "D3", 78)
    pad(t + B, 2, "G4 D5", "B3", "G2 D3", 82)
    pad(t + 3 * B, 2, "G4", "C#4", "A2 E3", 76)
    pad(t + 5 * B, 2.3, "F#4", "D4 A3", "D2 A2", 72)
    end = at("d2", 190)
    for p in (v1, v2, va, vc):
        p.ex((t, 0.7), (t + 1, 0.95), (t + 2.2, 0.75), (end, 0.05))
    cla.ex((t, 0.5), (t + 1.2, 0.7), (end, 0.05))
    hrp.roll(t, 2, "D3 A3 D4 F#4", 56).roll(t + B, 2, "G2 D3 G3 B3", 56).roll(t + 3 * B, 2, "A2 E3 G3 C#4", 52).roll(t + 5 * B, 1.4, "D2 A2 D3 F#3 A3 D4", 50)
    box.n(at("d2", 156), 1.5, "D6", 64, 0.002)


for part in (sea_side, letter, road, gull, rails, dusk, home, there, lane, measured):
    part()
if __name__ == "__main__":
    play()
