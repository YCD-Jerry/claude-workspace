"""A cut said in a few lines: which painting, where the camera stands, who is there, what they do. All that every cut needs besides is done here: the run-up of the
physics, drawings of their own for everybody, the shadows and the grass round their feet, wind, a slow move of the lens, bloom.

  from scene import *                            also brings cut, cel, bg, kept, Stage, LIGHT, motion.py and comp.py
  @cut("c02", 72)
  class C02(Scene):
      '''it comes running and stops short'''
      PIC, LOOK = "hill", (1130, 420, 1.42)      the painting, and the part of it: centre x, y, how many times larger. Left out: all of it
      AT, M = (900, 905), 620                    the set: the world's origin stands on this pixel, and one unit there is 620 pixels long
      CAST = fox, robin                          makers from cast.py
      GROUND = "grass"
      def play(s, st, f):                        everybody's pose at frame f; it begins at -24, so that cloth and tails are already moving
          st.pose("fox", gait(f / 24, "trot", .42, heading=90, stop=1, to=(0, 0, 0)))
          st.pose("robin", dict(at=tuple(st.at(*st.cast["fox"].crown, "fox")), turn=(0, 0, -82), **perk(f)))

Everything else has a value below; a cut names only what is different in it. What the film has in common goes into a class of its own, class Night(Scene): SUN, TINT = ..
under() between() over() lay smoke, rain, a lamp, lettering behind everybody, behind one layer, in front of all. A cut that fits into none of this is written out with cels()
and shoot(), like cuts.py of the sample."""

import functools, math
import cv2, numpy as np
from cel import LIGHT
from comp import *
from comp import H, W
from film import bg, cel, cut, glow, kept
from motion import at, blink, breath, ease, flutter, lerp, path, snap, walk
from stage import Stage
import passes


@functools.lru_cache(8)
def picture(name, w, look, blur, tint):
    """a painting as a cut sees it, before anything moves in it"""
    a = bg(name, w, H)
    a = a * np.float32(tint) if tint else a
    a = view(a, *look, w=w) if look else a
    return (cv2.GaussianBlur(a, (0, 0), blur) if blur else a).astype(np.float32)


class Scene:
    PIC, LOOK, BLUR, TINT = None, None, 0.0, None  # TINT: times the painting. One of the day times (.26, .33, .58) is the same place by moonlight
    AT, M, LENS, DOWN = (W / 2, 0.82 * H), 0.27 * W, 50, 4  # DOWN: degrees the ground is looked down upon
    FACE = None  # ("fox", 40, (960, 430)) instead of AT: at frame 40 the fox has its head on this pixel. For close-ups
    SUN = LIGHT["noon"]
    CAST = ()
    LAYERS = ()  # far to near. "fox robin" in one string: they touch, and are drawn together. Left out: each by itself, the nearer in front
    FLY = ()  # layers with no ground under them: no shadow, no grass
    GROUND, EDGE, BLADE, DARK = "floor", None, 26, 0.42  # floor, grass or snow. EDGE: where the ground ends, ((x, y), ..) off film.py grid; all stand parallel to it. Left out: the horizon
    WIND, PRE, ON = (-0.9, 0.3, 0.0), 24, 2  # ON: frames to a drawing. 1 for what is very fast
    WIDE, MOVE = W, ()  # MOVE: [(frame, (centre x, y, times larger)), ..] the lens over the finished picture. WIDE: a set that is wider than the frame, like its painting, for MOVE to travel over
    SOFT = {}  # {layer: pixels out of focus}

    def play(s, st, f):
        """everybody's pose at frame f"""

    def wind(s, t):
        return np.array(s.WIND) * (1 + 0.45 * math.sin(t * 1.9) + 0.25 * math.sin(t * 4.3 + 1))

    def seen(s, name, f):
        """False while a layer is not there"""
        return True

    # the set ---------------------------------------------------------------------------------------
    def set(s):
        """the stage with everybody on it. More of a set: st = super().set(); st.add("cart", cart()); return st"""
        cast = type(s).CAST
        st = s.st = Stage(*[make() for make in (cast if isinstance(cast, (tuple, list)) else (cast,))], res=(s.WIDE, H))
        s.aim(st)
        if s.FACE:
            n, s.f, to = s.FACE
            s.play(st, s.f)
            p = st.cast[n]
            crown = getattr(p, "crown", None) or ("head" if "head" in p.W else next(iter(p.W)), (0, 0, 0))
            x, y = st.px(st.at(*crown, p))[0, :2]
            s.AT = s.AT[0] + to[0] - x, s.AT[1] + to[1] - y
            s.aim(st)
        return st

    def aim(s, st):
        st.aim(s.AT, s.M, s.LENS * W / s.WIDE, s.DOWN)

    def px(s, x, y=0.0, z=0.0):
        """a place of the set -> its pixel, in under() and over()"""
        at, a, d = kept(s.name, "set")["at"] if s.FACE else s.AT, math.radians(s.DOWN), W * s.LENS / 36 / s.M
        k = s.M * d / (d + y * math.cos(a) - z * math.sin(a))
        return at[0] + x * k, at[1] - (y * math.sin(a) + z * math.cos(a)) * k

    def note(s, name, P):
        """in play(): remembers where a place of the world is in the picture, a mouth, a lamp: s.note("lamp", st.at("hand", p, "girl"))"""
        s.notes.setdefault(name, {})[s.f] = s.st.px(P)[0].round(1).tolist()

    def noted(s, name, f):
        """in under() and over(): where it was at frame f -> x, y, distance; None if it was not there"""
        return kept(s.name, "notes").get(name, {}).get(str(f))

    # drawing ---------------------------------------------------------------------------------------
    def cels(s, h):
        s.notes, feet = {}, {}
        st = s.set()
        for f in range(-s.PRE, s.n):
            s.f = f
            s.play(st, f)
            st.step(1 / 24, s.wind(f / 24))
            if f < 0 or f % s.ON:
                continue
            own = lambda o: o.name.split(".")[0]
            for L in ((s.LAYERS,) if isinstance(s.LAYERS, str) else s.LAYERS) or dict.fromkeys(own(o) for o in passes.objects()):
                name, who = L.replace(" ", "+"), L.split()
                if not s.seen(name, f):
                    continue
                for o in passes.objects():
                    o.hidden = own(o) not in who
                h.draw(st, name, f // s.ON, s.SUN)
                W_ = next(iter(st.cast[who[0]].W.values())) if who[0] in st.cast else st.obj(who[0]).W
                feet.setdefault(name, {})[f] = st.px((*W_[:2, 3], s.floor(*W_[:2, 3])))[0].round(1).tolist()
            st.show()
        h.keep("feet", feet)
        h.keep("notes", {k: {f: p for f, p in v.items() if f >= 0} for k, v in s.notes.items()})
        h.keep("set", dict(at=s.AT))

    def floor(s, x, y):
        """how high the ground is there: a step, a roof"""
        return 0.0

    # shooting --------------------------------------------------------------------------------------
    def back(s, f):
        a = picture(s.PIC, s.WIDE, s.LOOK, s.BLUR, s.TINT)
        if s.GROUND != "grass":
            return a
        xs, ys = s.edge()
        y = np.interp(np.arange(s.WIDE), xs, ys)[None]
        return a * (1 + (gusts(f / 24, 0.11, s.to, w=s.WIDE) - 1) * sm(y, y + 70, np.arange(H)[:, None])[..., None].astype(np.float32))

    to = property(lambda s: 1 if s.WIND[0] > 0 else -1)

    def edge(s):
        """where the ground ends: xs, ys"""
        if s.EDGE:
            return np.array(s.EDGE, float).T
        y = s.AT[1] if not s.FACE else kept(s.name, "set")["at"][1]
        return np.array([0.0, s.WIDE]), np.full(2, max(y - math.tan(math.radians(s.DOWN)) * W * s.LENS / 36, -200.0))

    def layer(s, name, f):
        C, A = cel(s.name, name, f // s.ON, s.WIDE, H)
        k = s.SOFT.get(name)
        if k:
            B = cv2.GaussianBlur(np.dstack([C * A[..., None], A]), (0, 0), k)
            C, A = B[..., :3] / np.maximum(B[..., 3:], 1e-3), B[..., 3]
        return C, A

    def under(s, a, f):
        """something behind everybody"""
        return a

    def between(s, a, name, f):
        """something behind this layer, in front of those before it"""
        return a

    def over(s, a, f):
        """something in front of everybody"""
        return a

    def shoot(s, f):
        d, (xs, ys) = f - f % s.ON, s.edge()
        L = [(name, *q[str(d)]) for name, q in kept(s.name, "feet").items() if str(d) in q]
        L = L if s.LAYERS else sorted(L, key=lambda q: -q[3])
        a = g = s.under(s.back(f), f)
        out = []
        for name, x, y, _ in L:  # all the shadows first: they fall on the ground, not on those who stand there
            C, A = s.layer(name, f)
            foot = None if name in s.FLY else np.maximum(ys + y - np.interp(x, xs, ys), ys + 7.0 * (s.EDGE is not None))
            g = g if foot is None else shade(g, A, xs, ys, foot, s.DARK if s.GROUND != "snow" else 0.75, tint=(0.60, 0.70, 0.92) if s.GROUND == "snow" else (0, 0, 0))
            out.append((name, C, A, foot))
        a = g
        for i, (name, C, A, foot) in enumerate(out):
            a = over(s.between(a, name, f), C, A)
            a = a if foot is None else cover(a, g, xs, ys, foot, s.GROUND, s.BLADE, 3 + i, f / 24, s.to)
        a = s.over(a, f)
        if s.MOVE or s.WIDE != W:
            a = view(a, *(path(s.MOVE, f) if s.MOVE else (s.WIDE / 2, H / 2, 1.0)))
        return bloom(a, 0.86, 0.2)
