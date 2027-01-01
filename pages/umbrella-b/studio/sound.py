"""曲子是主角，音效只垫在下面：雨、车、脚步、伞。  ./py record.py && ./py sound.py"""

import numpy as np
from foley import Bus, DUR, T_, at, boom, cloth, creak, drip, grains, mix, noise, pop, rainfall, rumble, shape, whoosh

near, road = Bus(), Bus("wood", 0.28)
C = dict(c01=120, c02=90, c03=60, c04=46, c05=44, c06=90, c07=90)

# 一直在的雨；近景贴着伞，伞面上的点子更密
near.bed(0, DUR, lambda s: rainfall(DUR, s), -31, 0.8)
near.bed(at("c04"), at("c07"), lambda s: grains(7.6, 42, 700, 3200, (0.003, 0.012), None, s), -27, 0.5)

# 车来，停，开门；换到田埂那一镜时它已经开走了
eng = lambda d, s: rumble(d, 45, 150, s) + 0.25 * noise(d, 150, 700)
road.add(at("c01", 48), shape(eng(3.0, 2), (0, 0), (1.6, 1), (2.5, 0.8), (3.0, 0.35)), -22, -0.9, 0.1)
road.add(at("c01", 96), creak(0.6, 30, 12, 2.2, 4, 0.03), -27, 0.1)
road.add(at("c01", 111), shape(noise(0.7, 2500, 9000), (0, 0), (0.03, 1), (0.7, 0)), -25, 0.3)
road.add(at("c02", 0), shape(eng(3.7, 5), (0, 0.35), (3.0, 0.35), (3.7, 0)), -29, 0.2)
road.add(at("c02", 0), creak(0.45, 14, 26, 1.5, 8, 0.03), -25, 0.3)
road.add(at("c02", 9), boom(0.25, 160, 90, 0.4), -25, 0.3)

# 他跑过来：水花
splash = lambda k: shape(noise(0.22, 700, 6500), (0, 0), (0.012, 1), (0.22, 0)) + 0.6 * np.pad(drip(700 + 60 * k), (0, 48000))[: int(0.22 * 48000)]
for i, f in enumerate((20, 27, 34, 41, 49)):
    near.add(at("c02", f), splash(i), -26, 0.35 - 0.06 * i)
near.add(at("c02", 28), cloth(0.7, 7, 3, 0.8), -23, 0.0)
for f in (62, 70, 78):
    near.add(at("c02", f), cloth(0.25, 10, f, 0.4), -27, 0.05)

# 两个人的脚步，踩在拍子上
for c in ("c03", "c07"):
    for i, f in enumerate(range(0, C[c] - 8, 15)):
        near.add(at(c, f), splash(i % 3), -27 - (c == "c07") * i * 0.5, -0.1 if i % 2 else 0.1)

# 肩上的雨点；推伞柄的两下
for i, f in enumerate((4, 12, 19, 27, 34, 40)):
    near.add(at("c04", f), pop(420 + 70 * (i % 3), 210, 0.06), -28, -0.35)
near.add(at("c06", 20), creak(0.35, 12, 20, 2.4, 3, 0.03), -28, 0.1)
near.add(at("c06", 31), creak(0.55, 10, 22, 2.2, 6, 0.03), -23, 0.1)
near.add(at("c06", 32), cloth(0.6, 6, 9, 0.8), -25, 0.0)
near.add(at("c07", 52), creak(0.4, 10, 20, 2.3, 7, 0.03), -26, 0.0)

if __name__ == "__main__":
    mix([near, road])
