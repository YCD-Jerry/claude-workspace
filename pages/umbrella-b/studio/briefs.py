"""The three places of the film.  ./py briefs.py   queues them all and starts the painter in the background."""

import sys
from comp import H, W

STYLE = " Hand-painted background art from a 1990s Japanese animated feature film, opaque poster colour on paper, no outlines, no characters, no people, no animals. Foliage built from many small brush dabs, visible brushwork, natural colour variation, soft misty depth."


def brief(text, seed, w=1152 if W > H else 640, h=640 if W > H else 1152, style=STYLE, **k):
    return dict(prompt=text + style, seed=seed, w=w, h=h, **k)


BRIEFS = {
    # the stop: the bus drives across from left to right behind the one who waits
    "stop": brief(
        "Eye-level view straight across a narrow country road on a rainy afternoon in early summer. The wet grey asphalt road runs perfectly horizontal from the left edge to the right edge across the lower part of the picture, open and empty, with pale reflections of the sky on it. In front of it, along the bottom of the picture, a flat verge of wet earth and small gravel, open and empty. Beyond the road a row of low wild grass, then wide flooded rice paddies with young green shoots, two small far away farmhouses with dark tiled roofs, a clump of bamboo on the right, and round wooded hills fading into white mist. The horizon lies at the middle of the picture. Low soft grey clouds, pale diffuse light from the upper left. Muted jade green, blue grey and silver. Quiet, wet, lonely, tender.",
        3,
    ),
    # the lane: they come towards us
    "lane": brief(
        "Eye-level view straight along a country lane on a rainy afternoon in early summer. A wide flat lane of wet pale earth, open and empty, with a few shallow puddles reflecting the grey sky, fills the bottom middle of the picture and runs straight away from us to the middle of the picture, where it crosses a small old arched bridge of grey-blue stone. On both sides of the lane low wild grass and wide flooded rice paddies with young green shoots. Beyond the bridge a few willows, and round wooded hills fading into white mist. The horizon lies at the middle of the picture. Low soft grey clouds, pale diffuse light from the upper left. Muted jade green, blue grey and silver. Quiet, wet, tender.",
        4,
    ),
    # home: they walk away from us
    "home": brief(
        "Eye-level view along a country lane at the end of a rainy afternoon. A wide flat lane of wet pale earth, open and empty, with a few shallow puddles reflecting the sky, fills the bottom middle of the picture and runs straight away from us to a small old farmhouse in the middle distance, a little right of the middle of the picture, with white walls, a dark grey tiled roof, one window and an open door glowing warm yellow, thin smoke from its chimney. On both sides of the lane low wild grass, flooded rice paddies with young green shoots, a big persimmon tree beside the house. Behind it round wooded hills fading into white mist. The horizon lies at the middle of the picture. Low soft grey clouds with a paler gap on the left, diffuse light from the upper left. Muted jade green and blue grey with one small touch of warm yellow. Quiet, wet, coming home.",
        6,
    ),
}


if __name__ == "__main__":
    from run import paint

    paint(BRIEFS, *sys.argv[1:])
