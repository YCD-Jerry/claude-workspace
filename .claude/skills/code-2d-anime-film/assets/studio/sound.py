"""The sounds of the sample, placed to the picture, and the mix.  python score.py && python sound.py"""

from foley import Bus, at, boom, chirp, cicadas, cloth, creak, grains, leaves, mix, pop, shape, slide, whoosh, wind

near, air = Bus(), Bus("wood", 0.30)


def climb():
    near.bed(0, 4.4, lambda s: wind(4.4, 300, s), 0.060)
    air.bed(0, 4.4, lambda s: cicadas(4.4, s), 0.016, 0.3)
    air.add(0.2, chirp(1, 2), 0.05, 0.7)
    air.add(2.5, chirp(3, 5), 0.04, -0.8)
    for k in range(5):
        near.add(at("c01", 6 + k * 19), slide(0.7, k), 0.10, -0.2)
        air.add(at("c01", 12 + k * 19), creak(0.35, 9, 16, 1.9, k, 0.03), 0.030, -0.1)  # it creeps, the house on its back creaks
    air.add(at("c01", 4), cloth(3.6, 3.2, 1, 0.8), 0.035, -0.4)


def gust():
    near.add(at("c02", 4), whoosh(2.6, 180, 2400, 700, 0.40, 0.9, 3), 0.15, 0.9, -0.7)
    near.bed(at("c02", 0), at("c03", 30), lambda s: wind(4, 560, s) + 0.5 * leaves(4, s), 0.050, 0.4)
    air.add(at("c02", 12), cloth(3.0, 9, 4, 1.1), 0.14, -0.5)
    air.add(at("c02", 14), creak(1.1, 8, 34, 1.4, 9, 0.04), 0.06, -0.3)
    near.add(at("c02", 24), pop(820, 300, 0.10), 0.26, 0.25)
    near.add(at("c02", 27), pop(900, 340, 0.09), 0.20, 0.4)  # two eyes go in ..
    near.add(at("c02", 42), pop(300, 760, 0.11), 0.12, 0.25)
    near.add(at("c02", 45), pop(330, 820, 0.10), 0.12, 0.4)  # .. and look out again


def away():
    near.add(at("c03", 9), pop(500, 1500, 0.05), 0.20, 0.3)
    near.add(at("c03", 9), boom(0.30, 190, 90, 0.6), 0.16, 0.3)
    air.add(at("c03", 9), shape(cloth(2.8, 6, 7, 1.6), (0, 1), (3.1, 0.1)), 0.26, 0.35, -0.5)  # the peg gives, the sheet claps and is gone
    near.add(at("c03", 6), whoosh(1.8, 200, 1900, 300, 0.35, 0.9, 8), 0.24, 0.7, -0.8)
    near.bed(at("c03", 24), at("c03", 95), lambda s: wind(2.9, 360, s), 0.07)
    air.add(at("c03", 14), grains(1.4, 60, 2500, 9000, (0.002, 0.014), ((0, 0), (0.4, 1), (1.4, 0)), 3), 0.06, -0.2, -0.8)
    air.add(at("c03", 60), chirp(0, 9), 0.05, -0.6)


climb()
gust()
away()
if __name__ == "__main__":
    mix([near, air], music=dict(pluck=1.25, wind=1.2, strings=1.1), duck=((0, 1), (4, 1), (4.3, 0.85), (6.3, 0.9), (6.6, 1)))
