"""What the background painter is asked for.  python briefs.py hill valley   queues these (no names: all of them) and starts the painter in the background.

One brief = view + what stands where, near to far + light and its direction + palette + mood. STYLE is added to every one,
so the whole film looks painted by one hand. Leave room where the character will stand: say "open and empty"."""

import sys

STYLE = " Hand-painted background art from a 1990s Japanese animated feature film, opaque poster colour on paper, no outlines, no characters, no people, no animals. Foliage built from many small brush dabs, visible brushwork, natural colour variation, soft misty depth."


def brief(text, seed, w=1152, h=640, style=STYLE, **k):
    return dict(prompt=text + style, seed=seed, w=w, h=h, **k)


BRIEFS = {
    "room": brief(
        "Interior of a small old country kitchen in the evening, seen from standing height. A wide wooden floor, open and empty, fills the bottom third of the picture. Against the back wall a low wooden cabinet with a kettle and stacked bowls; on the left a window with deep blue dusk and faint hills outside and a plain linen curtain. A paper lamp hangs from the ceiling in the upper left and throws warm light on the wall and the floor. Cream plaster walls, dark wooden beams. Warm amber light, blue shadows in the corners, cosy and quiet.",
        5,
    ),
    "street": brief(
        "Eye-level view across a quiet old-town lane on a late summer afternoon. A pale stone pavement, open and empty, fills the bottom third of the picture from side to side. Behind it stand two-storey wooden houses with dark tiled roofs, closed wooden shutters, potted plants along the walls, a bicycle leaning against a fence, and a green tree that leans over a white wall. Thin wires, a strip of blue sky with one white cloud. Sunlight from the upper left, long lavender shadows across the stones, warm and still.",
        11,
    ),
    "platform": brief(
        "A small rural railway platform at dawn in early autumn, seen from the side at eye level. A wide bare concrete platform, open and empty, fills the bottom quarter of the picture, with a simple wooden bench far to the right and one lamp post at the far left. Beyond the single track lie rice fields under low mist and dark blue hills. Pale pink and lavender sky with thin clouds, the first light comes from the upper left. Silent, cool, tender.",
        21,
    ),
}


if __name__ == "__main__":
    from run import paint

    paint(BRIEFS, *sys.argv[1:])
