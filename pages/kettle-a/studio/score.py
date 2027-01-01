"""The music: a piano that is not in a hurry, 12.5 s.  ./py score.py, then ./py sound.py

A beat is 12 frames, half a second. Four drops in c03 are four notes of the music; when the sun comes the strings open under it."""

from midi import Part, play
from foley import at

B = 0.5
pno = Part("keys", "piano", -0.1, 104)
mbx = Part("keys", "celesta", 0.35, 74)
hrp = Part("pluck", "harp", -0.35, 84)
v1 = Part("strings", "slowstrings", -0.35, 92, bank=20)
va = Part("strings", "slowstrings", 0.2, 88, bank=30)
vc = Part("strings", "slowstrings", 0.35, 92, bank=40)
flu = Part("wind", "flute", 0.15, 84)


def dark():
    t = at("c01", 0)
    pno.n(t + 0.15, 2.3, "D3 A3", 46).line(t + 0.15, B, "-:1 E5:1 F#5:1 A5:1.6", 52)
    vc.n(t, 2.7, "D2", 44).ex((t, 0.10), (t + 1.6, 0.42), (t + 2.6, 0.30))


def pour():
    t = at("c02", 0)
    w = at("c02", 17)  # the water touches the coffee
    pno.n(t, 2.9, "B2 F#3", 48)
    pno.line(w, B / 2, "B4:1 D5:1 F#5:1 A5:2 F#5:1 D5:1 E5:1 G5:1.6", 50)
    hrp.line(w, B / 2, "B3:1 F#4:1 A4:1 D5:1 G3:1 D4:1 A4:1 B4:1", 40)
    vc.n(t, 1.55, "B1", 46).n(t + 1.5, 1.6, "G2", 46)
    vc.ex((t, 0.25), (t + 1.5, 0.45), (t + 2.9, 0.2))


def drops():
    for f, q, h in ((12, "A5", "A2 E3"), (30, "D6", "G2 D3"), (42, "B5", "B2"), (54, "E6", "A2 G3")):
        t = at("c03", f)
        mbx.n(t, 1.0, q, 76, 0.002)
        pno.n(t + 0.01, 0.8, h, 40, 0.004)


def sun():
    t = at("c04", 0)
    for i, q in enumerate("D2 A2 D3 F#3 A3 D4 F#4 A4".split()):
        hrp.n(t + 0.1 + i * 0.07, 2.0, q, 48 + 2 * i, 0.004)
    pno.n(t + 0.1, 2.0, "D2 A2", 60)
    v1.n(t + 0.1, 1.9, "F#5", 74).n(t + 2.0, 2.3, "D5 A5", 70)
    va.n(t + 0.1, 1.9, "A4 D4", 72).n(t + 2.0, 2.3, "F#4 A4", 68)
    vc.n(t + 0.1, 1.9, "G2 D3", 76).n(t + 2.0, 2.3, "D2 A2", 74)
    for p in (v1, va, vc):
        p.ex((t, 0.12), (t + 1.5, 0.82), (t + 2.6, 0.66), (t + 4.35, 0.03))
    pno.line(at("c04", 34), B / 2, "F#5:1 A5:1 D6:2 -:1 A5:1 F#5:1 E5:1 D5:5", 62)  # with the words: slowly .. just right
    flu.line(t + 0.55, B, "A5:1 B5:.5 D6:1.5", 54).ex((t + 0.5, 0.3), (t + 1.3, 0.7), (t + 2.1, 0.1))
    mbx.n(at("c04", 80), 1.2, "D7", 40)
    pno.ped((t + 0.05, t + 1.95), (t + 2.02, t + 4.4))


dark()
pour()
drops()
sun()
if __name__ == "__main__":
    play()
