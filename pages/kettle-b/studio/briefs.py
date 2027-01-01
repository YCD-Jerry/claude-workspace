"""The paintings of the kettle film: one windowsill, painted upright.  ./py briefs.py"""

import sys

STYLE = " Hand-painted background art from a 1990s Japanese animated feature film, opaque poster colour on paper, no outlines, no characters, no people, no animals, no text. Visible brushwork, natural colour variation, soft misty depth."


def brief(text, seed, w=640, h=1152, style=STYLE, **k):
    return dict(prompt=text + style, seed=seed, w=w, h=h, **k)


ROOM = "Tall upright view from inside a quiet kitchen, straight on, towards a large old wooden window. A broad plain wooden windowsill, seen slightly from above, fills the bottom quarter of the picture from side to side, completely open and empty, bare boards with soft grain. Above it one wide clear pane of glass in a slim dark wooden frame, a sheer pale linen curtain hanging at the left edge. "
BRIEFS = {
    "day": brief(
        ROOM + "Outside, far below, a misty green valley with a few small tiled farmhouse roofs and rounded trees, low blue hills in layers, and above them a tall, calm, empty morning sky, warm pale gold near the hills, turning soft clear blue at the top. The sun has just risen behind the hills at the left. Warm sunlight comes from the upper left and lies on the boards of the sill. Fresh, calm, tender early morning.",
        3,
    ),
    "dawn": brief(
        ROOM + "Outside, far below, a misty dark valley with a few small tiled farmhouse roofs and rounded trees, low hills in layers, and above them a tall, calm, empty sky before sunrise, deep slate blue at the top, only a thin band of pale peach light low over the hills. The room is dim and blue, the sill lies in cool blue shade. No sunlight yet, silent, still, cool blue hour.",
        3,
        init="day_dark.png",
        noise=[0.42, 0.2],
    ),
}

if __name__ == "__main__":
    from run import paint

    paint(BRIEFS, *sys.argv[1:])
