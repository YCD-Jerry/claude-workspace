"""Twelve seconds of music, D major, unhurried.  ./py score.py, then ./py sound.py

One beat is half a second = 12 frames. Alone before sunrise, flowing with the water, then only the drops, each with its own note; with the sun the strings come in."""

from midi import Part, play
from foley import at
import cuts

pno = Part("keys", "piano", -0.15, 96)
hrp = Part("keys", "harp", 0.35, 88)
cel = Part("bells", "celesta", 0.2, 96)
vib = Part("bells", "vibraphone", -0.3, 78)
clr = Part("wind", "clarinet", 0.1, 88)
v1 = Part("strings", "slowstrings", -0.4, 92, bank=20)
va = Part("strings", "slowstrings", 0.15, 88, bank=30)
vc = Part("strings", "slowstrings", 0.4, 92, bank=40)

B = 0.5
a, b, c, d = (at(x, 0) for x in ("c01", "c02", "c03", "c04"))
pno.roll(a + 0.1, 2.4, "D2 A2 F#3 C#4", 50, 0.09)
pno.line(a + 0.5, B, "A4:1 D5:1 F#5:1.9", 56)
vc.n(a + 0.3, 2.4, "D2 A2", 48)
vc.ex((a, 0.15), (a + 1.6, 0.5), (b, 0.35))
for k, q in enumerate(("B2 F#3 B3 D4 F#4 D4", "G2 D3 G3 B3 D4 B3")):  # round and round, like the water
    for i, n in enumerate(q.split()):
        pno.n(b + k * 1.5 + i * 0.25, 0.9, n, 46 - 2 * (i % 3))
clr.line(b + 0.5, B, "F#5:1.5 E5:.5 D5:1 E5:.5 B4:1.4", 66, 0.98)
clr.ex((b, 0.3), (b + 1.4, 0.78), (b + 2.6, 0.5), (c, 0.05))
va.n(b, 1.5, "D4 F#4", 50).n(b + 1.5, 1.6, "D4 G4", 50)
va.ex((b, 0.2), (b + 1.5, 0.5), (c, 0.3))
for h, n in zip(cuts.C03.DROPS, ("D6", "A5", "F#5", "B5", "E6")):  # a drop, a note
    t = c + (h + cuts.C03.FALL) / 24
    cel.n(t, 1.4, n, 78, 0.0)
    vib.n(t, 1.6, n.replace("6", "5") if "6" in n else n.replace("5", "4"), 46, 0.0)
vc.n(c, 2.5, "A2 E3", 44)
va.n(c, 2.5, "C#4 G4", 40)
pno.roll(d, 2.0, "D2 A2 D3 F#3 A3 D4", 62, 0.045)
hrp.roll(d + 0.25, 2.0, "F#4 A4 D5 F#5 A5 D6", 54, 0.11)
v1.line(d, B, "A5:2 F#5:1 G5:1 F#5:4", 78)
va.n(d, 2.0, "D4 F#4", 70).n(d + 2.0, 2.0, "D4 A4", 64)
vc.n(d, 2.0, "D2 A2", 74).n(d + 2.0, 2.0, "D2 A2", 66)
for p in (v1, va, vc):
    p.ex((d, 0.55), (d + 0.9, 0.92), (d + 2.2, 0.74), (d + 3.3, 0.5), (d + 4, 0.08))
cel.n(d + 2.5, 1.5, "A5 D6", 60)  # the line is there
pno.roll(d + 2.5, 1.5, "D3 A3 F#4 D5", 50, 0.06)
if __name__ == "__main__":
    play()
