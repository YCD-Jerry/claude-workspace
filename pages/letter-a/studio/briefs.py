"""What the background painter is asked for.  ./py briefs.py village sea   queues these (no names: all of them) and starts the painter in the background.

A letter goes from a fishing village to a big city. One day: bright morning at the sea, noon on the water, afternoon on the rails, dusk in town.
Flat poster gouache, bright colours. Light always from the upper left. Everything that belongs to the post is green and is built in code, never painted."""

import sys
from comp import H, W

STYLE = " Mid-century travel poster in flat matte gouache, large simple shapes with clean edges, few colours, bright and cheerful: turquoise, coral, warm yellow, cream, fresh green. No gradients, no outlines, slight dry-brush texture where two shapes meet. The scene runs on past every side of the picture. No people, no animals, no vehicles, no boats, no lettering, no text, no border, no frame."


def brief(text, seed, w=1152 if W > H else 640, h=640 if W > H else 1152, style=STYLE, **k):
    return dict(prompt=text + style, seed=seed, w=w, h=h, **k)


BRIEFS = {
    "village": brief(
        "Eye-level view of a small seaside fishing village on a bright summer morning. A wide lane of pale sand-coloured earth, open and empty, fills the bottom third of the picture. The camera stands high, so the sea rises far up the picture: the sea horizon is one level line exactly halfway up, as much picture below it as above it. The sea is two flat bands, deep teal blue at the horizon and bright turquoise nearer. On the left stands a whitewashed cottage with a coral red tiled roof, a blue wooden door and a blue window. To the right of it a low white wall, and beyond the wall a wide turquoise bay with a green headland. A few small cottages with coral roofs step down the green hillside in the distance. Big simple cream clouds in a light blue sky, sunlight from the upper left.",
        3,
    ),
    "room": brief(
        "Interior of a simple seaside cottage on a bright summer morning, seen straight on from standing height. A wide floor of honey-coloured wooden boards, open and empty, fills the bottom third of the picture, the wall meets the floor in one level line well above the bottom edge. A plain flat wall of pale cream plaster fills the rest, bare and empty in the middle and on the right. On the left side of the wall one large square window with a blue wooden frame looks out on a turquoise sea, a green headland and a light blue sky. Sunlight comes in from the upper left. No furniture, nothing stands on the floor, nothing hangs on the wall.",
        5,
        init="room_layout.png",  # words alone leave the floor at a sixth
        noise=[0.5, 0.3],
    ),
    "coast": brief(
        "Side view of a coast road on a bright summer morning. A flat straight road of pale cream asphalt, open and empty, runs level from the left edge to the right edge and fills the bottom fifth of the picture. Just behind the road a narrow strip of fresh green grass with a few small yellow flowers. Behind it the wide open sea, and far green headlands with a tiny white lighthouse. The sea horizon is one level line exactly halfway up the picture, as much picture below it as above it. The sea is two flat bands, deep teal blue at the horizon and bright turquoise nearer. Above it a light blue sky with big simple cream clouds, sunlight from the upper left.",
        7,
        w=1536,
    ),
    "sea": brief(
        "View over the open sea at noon on a bright summer day. The sea horizon is one level line exactly halfway up the picture, as much picture below it as above it. The lower half is calm flat water, completely open and empty. The sea is three flat level bands: deep teal blue at the horizon, then teal, then bright turquoise nearest and widest. On the horizon several small rounded green islands in two or three flat greens, paler with distance, one with tiny white houses with coral roofs. The upper half is a light blue sky with big simple cream cumulus clouds floating high, clear blue sky between them and the islands, sunlight from the upper left.",
        9,
        init="sea_layout.png",
        noise=[0.87, 0.76, 0.62, 0.43, 0.22],
    ),
    "rail": brief(
        "Side view of wide countryside on a sunny summer afternoon. A long low railway viaduct of pale stone with many round arches crosses the whole picture from the left edge to the right edge, perfectly level and straight, its flat empty top exactly across the middle of the picture. Below and in front of it patchwork fields: yellow rapeseed, fresh green rice, a small blue river, a few round trees. Behind it rounded green hills and far blue mountains, paler with distance. Light yellow-blue sky with big simple cream clouds, sunlight from the upper left. No train, no wires, no poles.",
        11,
        w=1536,
    ),
    "city": brief(
        "Side view of a wide street in a big modern city at dusk. A flat straight road of blue-violet asphalt, open and empty, runs level from the left edge to the right edge and fills the bottom quarter of the picture, one plain colour without any lane markings. Behind it a pale pavement with four small round street trees. Right behind the pavement about twenty tall narrow apartment towers and office blocks stand shoulder to shoulder in an unbroken wall from edge to edge, all of different heights, the tallest almost touching the top of the picture, in coral, ochre, teal and plum, with hundreds of small square windows glowing warm yellow. Above their roofs a second, farther row of skyscrapers in flat paler violet. Between the roofs a clear peach and pink sky, evening light from the upper left. No shop signs.",
        13,
        init="city_layout.png",  # the first try, which had the road level, with more towers set into its gaps
        noise=[0.6, 0.42, 0.22],
        w=1536,
    ),
    "entrance": brief(
        "Interior of the ground-floor entrance hall of an old city apartment block in the evening, seen straight on from standing height. A floor of pale cream and terracotta tiles, open and empty, fills the bottom quarter of the picture. A plain flat wall fills the rest, the lower half painted soft teal green, the upper half cream, completely bare and empty in the middle. On the far left an open glass street door shows a peach pink evening sky and a few violet towers outside. On the far right the first steps of a staircase with a simple coral handrail. Warm evening light from the upper left. No letter boxes, no signs, no furniture.",
        17,
        init="entrance_layout.png",
        noise=[0.55, 0.35],
    ),
    "flat": brief(
        "Interior of a very small plain rented room high up in a big city in the evening, seen straight on from standing height. A wide wooden floor of warm brown boards, open and empty, fills the bottom third of the picture, the wall meets the floor in one level line well above the bottom edge. A plain flat wall in soft dusty blue fills the rest, bare and empty in the middle and on the right. On the left side of the wall one large square window with a cream frame looks out on many tall city towers in plum and violet with hundreds of small glowing yellow windows under a deep pink and violet evening sky. At the far right edge the end of a narrow single bed with a coral blanket. Nothing stands on the floor, nothing hangs on the wall.",
        19,
        init="flat_layout.png",
        noise=[0.5, 0.3],
    ),
}


if __name__ == "__main__":
    from run import paint

    paint(BRIEFS, *sys.argv[1:])
