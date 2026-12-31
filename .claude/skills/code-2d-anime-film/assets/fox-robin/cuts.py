"""One cut, 6 seconds: a fox trots up a hill and sits down to look out. A robin takes its head for a post. Uses the painting of the snail film."""

import math
import numpy as np
from film import cut, cel, bg
from stage import Stage
from cast import fox, robin
from animals import gait, change, POSES
from birds import wings, perk
from cel import LIGHT
from motion import ease, path, lerp
from comp import over, view, shadow, below, grassline, bloom

TITLE, LANG, POSTER = "The Post", "en", ("a1", 118)
ALT = "A fox sits on a hill. A robin lands on its head."
SUN = dict(LIGHT["noon"], key=(1.10, 1.05, 0.94), wk=1.6)


@cut("a1", 144)
class A1:
    """somebody takes its head for a post"""

    CAM = ((0, -3.5, 0.41), (0, 0, 0.41), 40)  # x = 0, z = 0 lies on the painted crest
    CREST = np.array([(0, 940), (400, 895), (700, 838), (1000, 785), (1267, 740), (1500, 698), (1750, 672), (1920, 652)], float)
    DOWN = 94  # the robin has landed

    def fox(s, f):
        t = f / 24
        p = gait(t, "trot", 0.42, heading=90, slope=9.8, stop=0.95, to=(-0.05, 0, 0))
        u = (t - 2.35) / 0.7
        if u > 0:
            p = change(p, POSES["sit"], u)
            p["turn"] = (lerp(-9.8, -4, ease(u)), 0, 90)  # it sits more upright than the hill
        # it hears something, looks up, dips under the weight, keeps very still, then looks at us
        dip = path([(66, [0]), (76, [-8]), (92, [-6]), (95, [9]), (101, [2]), (110, [3])], f)[0]
        look = path([(64, [0, 0, 0]), (74, [-10, 0, -20]), (92, [-6, 0, -26]), (112, [-6, 0, -26]), (122, [4, 10, -52])], f)
        p["neck"], p["head"] = tuple(np.add(p["neck"], (dip, 0, 0))), tuple(np.add(p["head"], look))
        p["ears"] = path([(88, [0]), (94, [0.7]), (106, [0.55]), (120, [0.15])], f)[0]
        p["eyes"] = 0.0 if s.DOWN < f < s.DOWN + 7 or 128 <= f < 132 else 1.0
        return p

    def robin(s, f, L):
        """L: where the crown of the fox is"""
        if f >= s.DOWN:
            return dict(at=tuple(L), turn=(0, 0, -82), **{**perk(f - s.DOWN, seed=4), "bob": -0.05 * (f < s.DOWN + 4)})
        P = path([(70, (1.9, -0.5, 1.75)), (84, L + [0.45, -0.10, 0.34]), (91, L + [0.06, 0, 0.09]), (s.DOWN, L)], f)
        brake = ease((f - 82) / 7)  # it rears up, beats without a pause, spreads its tail, puts its feet down
        q = dict(wings(f, off=0 if f > 80 else 5), tuck=float(f < 90), spread=0.2 + 0.7 * brake)
        return dict(q, at=tuple(P), turn=(12 - 58 * brake * (1 - ease((f - 91) / 3)), 0, -82))

    def cels(s, h):
        st = Stage(a := fox(), b := robin())
        st.camera(*s.CAM)
        for f in range(-24, s.n):
            st.pose(a, s.fox(f))
            st.pose(b, s.robin(f, st.at(*a.crown, a)))
            st.step(1 / 24, (-0.9 - 0.4 * math.sin(f / 9), 0.5, 0))
            if f < 0:
                continue
            if f % 2 == 0:  # the fox on twos; the robin with it once it has landed
                st.show(but=[] if f >= s.DOWN else ["robin"])
                h.draw(st, "fox", f // 2, SUN)
            if 70 <= f < s.DOWN:  # in flight on ones, on a sheet of its own
                st.show("robin")
                h.draw(st, "robin", f, SUN)

    def shoot(s, f):
        xs, ys = s.CREST.T
        g = bg("hill")
        C, A = cel("a1", "fox", f // 2)
        a = g * (1 - 0.40 * (shadow(A, 860) * grassline(xs, ys + 60, 5, 30, 0.2))[..., None])
        a = over(a, C, A)
        a = over(a, below(g, xs, ys), grassline(xs, ys + 7, 3, 26, 1.2, lean=0.45, thick=3.2))
        if 70 <= f < s.DOWN:
            a = over(a, *cel("a1", "robin", f))
        z = 1.0 + 0.10 * ease((f - 60) / 60)
        return bloom(view(a, 960 + 60 * (z - 1) / 0.10, 540 - 10 * (z - 1) / 0.10, z), 0.86, 0.2)
