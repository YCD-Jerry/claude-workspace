"""The paintings. Upright, 640 x 1152, for a film of 1080 x 1920.  ./py briefs.py [name ..] queues them and starts the painter.

One place, one painting: the window. Every cut is taken from it, the hour before sunrise is the same picture times a colour (TINT)."""

import sys

STYLE = " Hand-painted background art from a 1990s Japanese animated feature film, opaque poster colour on paper, no outlines, no characters, no people, no animals. Visible brushwork, many small brush dabs, natural colour variation, soft misty depth."


def brief(text, seed, w=640, h=1152, style=STYLE, **k):
    return dict(prompt=text + style, seed=seed, w=w, h=h, **k)


BRIEFS = {
    "window": brief(
        "Upright picture. Inside a quiet kitchen in the early morning, looking straight at a tall window with a slim dark wooden frame, two panes side by side. The bottom quarter of the picture is a wide, deep windowsill of smooth warm honey-coloured wood seen slightly from above, completely open and empty, nothing stands on it. Through the glass, far away, low rounded hills in layers of blue and lilac mist, with a few tiny village roofs and small round trees at their feet. Above them a vast calm sky fills the upper half: pale gold and peach just above the hills, turning to soft clear blue at the top, with a few thin long clouds lit pink and gold from the left. The sun has just come up low on the left. Sunlight enters from the upper left and lies in a long soft patch across the wooden sill. Calm, tender, fresh, quiet.",
        5,
    ),
    "window2": brief(
        "Upright picture. View from inside a small wooden house at sunrise through one large open window without any glass divisions, only a thin wooden frame along the left and the right edge. Across the bottom quarter of the picture runs a broad wooden table top of warm honey-coloured planks seen slightly from above, completely open and empty, nothing stands on it. Behind it, far below, a misty valley with low blue hills in soft layers, tiny village roofs and small round trees. An immense quiet sky fills the upper half, glowing pale gold and peach over the hills, clear soft blue at the top, a few thin long clouds lit pink from the left. The sun has just risen low on the left and its light falls from the upper left in a long soft patch over the planks. Calm, tender, fresh, quiet.",
        11,
    ),
}


if __name__ == "__main__":
    from run import paint

    paint(BRIEFS, *sys.argv[1:])
