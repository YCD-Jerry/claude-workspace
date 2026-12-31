"""What the background painter was asked for. python briefs.py bg07_a … puts briefs in the painter's queue."""
import json, sys
STYLE = " Hand-painted background art from a 1990s Japanese animated feature film, opaque poster colour on paper, no outlines,%s no people, no animals. Foliage built from many small brush dabs, visible brushwork, natural colour variation, soft misty depth."


def brief(text, seed, w=1152, h=640, robot=False, **k): return dict(prompt=text + STYLE % ("" if robot else " no characters,"), seed=seed, w=w, h=h, **k)


BRIEFS = {
    "bg01_c": brief("Very wide establishing view of a huge open hollow in an ancient cedar forest just before sunrise, seen from a slight height. Dozens of towering cedars stand around the hollow, their trunks slender with distance, crowns reaching out of the frame, layer behind layer fading into pale blue-green mist. The floor of the hollow is far away, soft low bushes, young trees and pale grass half drowned in a lake of mist. Dark leafy branches frame the top left corner. Peach and gold sky shows through a gap in the canopy at the upper right. Cool teal and blue-green shadows, quiet, still, immense scale.",
        seed=15),
    "bg01r_a": brief("Very wide view of a huge open hollow in an ancient cedar forest just before sunrise. In the middle of the hollow kneels an enormous ancient robot like an old stone lantern, asleep for centuries: a wide bell-shaped hat with a red brim, round eye windows shut, a round barred window in its chest, ivory enamel armour stained with rust, thick moss, ferns, hanging vines and small white wildflowers growing all over it, and an old gnarled tree with a dense dark green leafy crown rooted on its shoulder. Its lower body is lost in pale blue-green mist. Towering cedars stand around the hollow, layer behind layer fading into mist, dark leafy branches frame the top corners. Peach and gold sky shows through a gap in the canopy. Cool teal and blue-green shadows, quiet, still, immense scale.",
        seed=15, w=1920, h=1088, init="init01r.png", strength=0.4, robot=True),
    "bg01s_a": brief("Very wide view of a huge open hollow in an ancient cedar forest just before sunrise. In the middle of the hollow kneels an enormous ancient robot like an old stone lantern, asleep for centuries: a wide bell-shaped hat with a red brim, small round brass eye windows shut under the brim, a big round shoulder bowl with a small red ring painted on it, a large round window with upright iron bars in its chest, a heavy hand resting on the ground, ivory enamel armour stained with rust, thick moss, ferns, hanging vines and small white wildflowers growing all over it, and an old gnarled tree with a dense dark green leafy crown rooted on its shoulder. Its lower body is lost in pale blue-green mist. Towering cedars stand around the hollow, layer behind layer fading into mist, dark leafy branches frame the top corners. Peach and gold sky shows through a gap in the canopy. Cool teal and blue-green shadows, quiet, still, immense scale.",
        seed=21, w=1920, h=1088, init="init01s.png", noise=[0.42, 0.2], robot=True),
    "bg02_a": brief("Close view near the ground of an ancient forest floor before sunrise, thick green moss, clover, small white star-shaped wildflowers and thin grass in the foreground, soft hazy teal and blue-green forest far behind with dim tree trunks dissolving in mist.",
        seed=41),
    "bg03_a": brief("View at the height of the lower branches inside an ancient misty forest at dawn, blurred giant trunks and soft masses of teal and green foliage, pale mist, a faint warm golden glow entering from the right side between the trees, calm open space in the middle.",
        seed=51),
    "bg07_a": brief("High view across the treetops of an endless ancient forest at the moment of sunrise. Rounded crowns of huge broadleaf trees and dark cedars in many greens, bands of white mist lying between them, distant blue mountain ridges, a low golden sun at the right edge lighting the tops of the trees, large quiet sky with thin peach clouds.",
        seed=5),
    "bg09t_a": brief("Tall vertical low angle view from the forest floor of a clearing in an ancient forest at sunrise. At the bottom mossy ground with ferns, grass and small white flowers. Gigantic moss-covered cedar trunks rise at the left and right edges. In the middle distance golden mist and smaller trees. At the top the leafy canopy opens at the upper right to a bright golden sky, broad soft sunbeams slanting down from the upper right through the mist.",
        seed=12, w=1088, h=1216),
    "bg10_a": brief("Low angle looking up from the forest floor toward the canopy of gigantic ancient trees, a bright opening in the leaves at the upper right with golden morning sky, soft diagonal sunbeams falling through mist from upper right to lower left, branches and layered leaves in light green and deep teal.",
        seed=4),
    "bg11_a": brief("Inside an ancient forest clearing at sunrise, seen from low on the ground, golden mist glowing between giant dark tree trunks, long warm light from the right, mossy roots and ferns at the bottom, open space in the middle.",
        seed=61),
    "bg12_c": brief("Bird's-eye view from very high in the air over an endless ancient forest at sunrise. Thousands of small rounded broadleaf tree crowns packed closely together, with stands of small dark pointed cedars between them, covering rolling hills to the far distance. Low golden sunlight from the upper right warms the tops of the ridges, the valleys lie in deep teal and blue-green shadow, thin veils of white mist drift between the hills, the far forest fades into pale golden haze. One small round grassy clearing in the middle. Natural varied greens, moss green, emerald, teal, a few ochre crowns. Immense scale, quiet.",
        seed=21, w=1920, h=1088, init="init12.png", strength=0.5),
    "bg13_a": brief("Looking straight up from the forest floor through a ring of gigantic ancient tree trunks that converge toward a bright round opening of golden morning sky in the middle, layered leafy branches around the opening, light green leaves glowing against the sky, dark teal leaves near the edges.",
        seed=31),
    "bg13_b": brief("Extreme worm's-eye view looking straight up at the sky from the ground of an ancient forest. The trunks of gigantic cedars enter from every edge of the picture, left, right, top and bottom, and all lean inward in strong perspective, converging on one round opening of glowing golden morning sky exactly in the centre. Rings of leafy crowns surround the opening, light yellow-green against the sky, dark teal toward the corners. No ground, no horizon.",
        seed=77),
    "bg14_a": brief("Vast golden sunrise sky above a sea of mist. Towering soft cumulus clouds lit gold and cream on their right sides with lavender blue shadows, tiny dark forest treetops and blue mountains emerging from the mist along the bottom, pale turquoise sky at the top, glowing sun low on the right.",
        seed=6),
    "bg15_a": brief("The open hollow in the ancient cedar forest in full golden morning sunlight. Broad soft sunbeams slant down from the upper right through the gap in the canopy, the sky in the gap is bright gold and cream, thin glowing mist floats over the meadow, leaves shine fresh yellow-green and emerald where the light touches them, warm light on the trunks, colourful blue-green shadows. In the grass in the middle lies a wide shallow hollow of dark bare earth. Peaceful, warm, quiet after something wonderful has left.",
        seed=15, init="init15.png", strength=0.62),
}


if __name__ == "__main__":
    from film import R
    for n in sys.argv[1:]:
        j = dict(BRIEFS[n], name=n)
        if "init" in j: j["init"] = f"{R}/paint/{j['init']}"
        json.dump(j, open(f"{R}/queue/{n}.json", "w"))
