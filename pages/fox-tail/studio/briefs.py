"""What the background painter is asked for.  python briefs.py fold wall   queues these (no names: all of them) and starts the painter in the background.

The fox's tail: one place, four weathers. Early winter (pale gold), first night, deep snow by day, the coldest night, dawn.
The sun and the moon stand upper left in every picture."""

import sys

STYLE = " Hand-painted background art from a 1990s Japanese animated feature film, opaque poster colour on paper, no outlines, no characters, no people, no animals. Foliage built from many small brush dabs, visible brushwork, natural colour variation, soft misty depth."


def brief(text, seed, w=1152, h=640, style=STYLE, **k):
    return dict(prompt=text + style, seed=seed, w=w, h=h, **k)


BRIEFS = {
    # 1  the empty fold
    "fold": brief(
        "Wide view of a small abandoned sheepfold on an immense empty grassland in early winter, late afternoon. On the right third of the picture a low old shed of weathered grey-brown planks with a sagging thatched roof and one wide dark open doorway, a broken wooden fence running from it to the right edge. All around it short dry yellow grass with thin patches of the first snow in the hollows, open and empty in the left half and along the bottom quarter. Far away low blue-grey hills under a huge pale sky with long cold grey clouds, weak golden sunlight from the upper left. Lonely, windy, quiet.",
        11,
    ),
    "wall": brief(
        "Straight-on eye-level view inside an old abandoned sheep shed: one long bare wall of wide weathered grey-brown wooden planks fills the whole picture from edge to edge, nothing hanging on it, empty and plain. One heavy horizontal beam runs across the wall at the height of the upper third. Along the bottom fifth an earth floor covered with old pale straw, open and empty. Thin slanting rays of pale golden winter light fall from the upper left through gaps between the boards. Dusty, still, abandoned.",
        5,
        w=1536,
    ),
    # 2  the plain
    "plain": brief(
        "Wide eye-level view over an immense empty grassland in early winter, late afternoon. The bottom half of the picture is short dry yellow and ochre grass with thin patches of the first snow, flat, open and empty. Behind it the plain runs back in soft bands to low blue-grey hills on a straight horizon at the middle of the picture. Above, a huge pale sky with long cold grey-lavender clouds, weak golden sunlight from the upper left. Wide, windy, quiet.",
        21,
        w=1536,
    ),
    # 3  where the flock sleeps
    "tree": brief(
        "Early winter morning on an immense grassland: one single big old bare oak tree with a thick short trunk and wide spreading leafless branches stands on a low rise at the right third of the picture. Under it and all along the bottom half short pale yellow grass white with frost, flat, open and empty. Behind it low misty blue hills on a straight horizon. Pale clear sky, cream near the horizon, first soft sunlight from the upper left. Cold, silent, tender.",
        31,
    ),
    # 4  deep snow by day
    "snowday": brief(
        "Wide eye-level view over an immense empty plain under deep fresh snow on a bright winter day. The bottom half of the picture is smooth untouched snow with soft pale blue shadows and a few thin tips of yellow grass, flat, open and empty. Behind it low white hills with small dark pine woods on a straight horizon at the middle of the picture. Pale blue sky with thin white clouds, soft sunlight from the upper left. Clean, quiet, cold air.",
        41,
        w=1536,
    ),
    # 5  the coldest night
    "ridge": brief(
        "Wide view of a snowy plain at night under a bright moon standing high in the upper left. One long smooth snow ridge crosses the whole picture a little below the middle, its crest a clean curved line against the deep blue starry sky, open and empty. In front of it the bottom half of the picture is smooth moonlit snow in blue and pale violet, open and empty. No trees. Hard frost, absolute silence, cold deep blue.",
        51,
    ),
    "snownight": brief(
        "Wide eye-level view over an immense empty snowfield at night in bright moonlight from the upper left. The bottom half of the picture is smooth snow in soft blue and pale violet with gentle long drifts, flat, open and empty. Behind it a low far line of dark pine forest in mist on a straight horizon at the middle of the picture. Above, a deep blue night sky with small stars and thin pale clouds. Freezing, tense, silent.",
        61,
        w=1536,
    ),
    "lowsky": brief(
        "Very low view from the ground upwards: only a narrow strip of moonlit snow along the bottom sixth of the picture, open and empty, and above it an immense deep blue night sky full of small stars with a few thin torn silver clouds, moonlight from the upper left. No trees, no hills. Vast, solemn, clear.",
        71,
    ),
    # 9, 10  morning
    "treedawn": brief(
        "Winter dawn on an immense plain under deep snow: one single big old bare oak tree with a thick short trunk and wide spreading leafless branches, snow on its branches, stands on a low rise at the right third of the picture. Under it and all along the bottom half smooth untouched snow, pink where the first light touches it, soft lavender blue in the shade, flat, open and empty. Behind it low misty violet hills on a straight horizon. The sky glows peach and rose near the horizon and pale blue above, soft light from the left. Silent, warm, tender.",
        31,
    ),
    "sunrise": brief(
        "Very wide view over an immense snow-covered plain at sunrise, seen from far away and a little above. The sun has just risen over a long low line of violet hills at the left third of the picture, a small pale golden disc in a peach and rose sky. The bottom two thirds of the picture is one endless gentle white snowfield, gold and pink in the light with long soft blue shadows of the drifts, open and empty. Far off at the right one tiny bare oak tree on a low rise. Peaceful, joyful, clear cold air.",
        81,
    ),
}


if __name__ == "__main__":
    from run import paint

    paint(BRIEFS, *sys.argv[1:])
