"""What the background painter is asked for.  python briefs.py hill valley   puts these briefs in its queue (no names: all of them).

One brief = view + what stands where, near to far + light and its direction + palette + mood. STYLE is added to every one,
so the whole film looks painted by one hand. Leave room where the character will stand: say "open and empty"."""

import json, os, sys

STYLE = " Hand-painted background art from a 1990s Japanese animated feature film, opaque poster colour on paper, no outlines, no characters, no people, no animals. Foliage built from many small brush dabs, visible brushwork, natural colour variation, soft misty depth."


def brief(text, seed, w=1152, h=640, style=STYLE, **k):
    return dict(prompt=text + style, seed=seed, w=w, h=h, **k)


BRIEFS = {
    "hill": brief(
        "Wide low-angle view from a grassy hilltop on a bright summer afternoon. A gentle slope of tall fresh green grass fills the bottom quarter of the picture, open and empty, its crest running across the lower third. Beyond it, far below, a hazy green valley with rice terraces, tiny clustered farmhouse roofs and a strip of blue sea on the horizon. Above, an immense deep blue sky with towering white cumulus clouds, soft lavender blue in their shadows, lit from the upper left. Clear air, wide open space, quiet summer wind.",
        3,
    ),
    "valley": brief(
        "High view from the air over a wide green summer valley in late afternoon sunlight. Rice terraces and patchwork fields, a winding pale river, small clusters of dark tiled farmhouse roofs, round broadleaf trees, wooded hills fading into blue haze, a strip of glittering sea at the horizon. Big white cumulus clouds float at eye level on both sides, lit warm from the upper left with lavender blue undersides, their shadows lying on the fields. Open sky in the middle. Immense scale, clear air, joyful, free.",
        7,
    ),
}


def send(*names):
    from comp import R, PAINT

    os.makedirs(f"{R}/queue", exist_ok=True)
    for n in names or BRIEFS:
        j = dict(BRIEFS[n], name=n)
        if "init" in j and not os.path.isabs(j["init"]):
            j["init"] = f"{PAINT}/{j['init']}"
        json.dump(j, open(f"{R}/queue/{n}.json", "w"))
        print("queued", n)


if __name__ == "__main__":
    send(*sys.argv[1:])
