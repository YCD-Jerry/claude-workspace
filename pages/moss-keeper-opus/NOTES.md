# 灯守 · The Lantern Keeper — production notes

One short film (98.7 s, 24 fps), delivered as a single `index.html`.
Made the way a cel film is made: layout → painted background → inked and
painted cels on twos and threes → multiplane and camera effects → sound.

## Main character

A twenty-metre guardian whose silhouette comes from a Japanese stone lantern
(石灯籠) and the hat-wearing Jizō of folk tales (笠地蔵).

- **Hat**: wide lantern roof with a jewel finial, brim notched on one side. The
  brim keeps the face in shadow until the robot lifts its head.
- **Face**: lantern fire-box. Two round eye windows with metal lids, three short
  slits below. Emotion comes from the lids, the head angle and the light.
- **Chest**: round barred stove-door window with the light deep inside.
- **Body**: bell-shaped torso, bowl shoulders, long arms, big quiet hands,
  short legs, bell-bottom shins that hold the engines, two bell thrusters behind.
- **Palette**: ivory enamel, umber iron, faded vermilion bands, brass rims,
  rust and moss on top. Inner light is amber.
- **Marks that never change**: brim notch (its left), cracked left shoulder bowl,
  vermilion collar band, three slits.

Bird: a small red-flanked bluetail (瑠璃鶲). Blue back, orange flank, white belly.

## Screen direction and light

The robot faces screen right. The sun rises from the right. It leaves to the
upper right. Light goes from blue-green before dawn, to one warm ray, to full
gold.

## Cuts

| # | Length | Picture |
|---|---|---|
| 1 | 9 s | Wide. Mist, giant trees, a mossy hill that is a kneeling robot. |
| 2 | 4.5 s | Its hand in the moss, white flowers, drifting mist. |
| 3 | 7.5 s | Head and shoulder. The bird lands, hops, looks. |
| 4 | 6 s | Face. The first ray crosses it through the leaves. |
| 5 | 5 s | Chest window behind vines. The light catches, fails, catches. |
| 6 | 5 s | Eyes. The lids open, it finds the bird. |
| 7 | 4.5 s | The ground shakes. Birds burst from the treetops. |
| 8 | 4 s | The hand grips and tears out of the earth. |
| 9 | 10.5 s | Full figure. It rises, soil and vines pouring off. |
| 10 | 6 s | It lifts its head to the gap in the canopy. |
| 11 | 4 s | Bells swing out, engines cough and light. |
| 12 | 4 s | From the air. A ring of wind crosses the forest. |
| 13 | 4.2 s | From the ground. It goes up between the trunks. |
| 13b | 2 s | Straight up, through the leaves into the gold. |
| 14a | 4.5 s | Beside it in the air. The bird has kept up. |
| 14b | 8 s | Golden sky. A curving trail of light and mist. |
| 15 | 10 s | The empty clearing. A piece of its hat, a bird, leaves in the beams. X logo, @ycdjry |

## Learned on the way

- Smoke is drawn wrong before it is lit wrong. Small puffs read as popcorn. Few flat tones, big
  overlapping puffs, broad light and shade, and a birth hidden behind grass or the frame edge read as smoke.
- A trail should age, not tear: the edge softens, it spreads on the wind, then it takes on the colour of the sky.
- Shake angles in degrees and places in metres. Mixed up, a hand jumps between two poses, and an average
  difference check does not see it. `check.py swing` does.
- Smoke also needs an inker's eraser: no crumbs, no pinholes. Small is measured against the puffs around it,
  so a thin far trail survives. A ring of wind must thin into mist before it leaves the frame, or it freezes into icicles.
- A small bird needs the same care as the giant. One soft form for body and head, plumage painted by the pixel,
  four wing drawings (up, coming down, down, wrists bent), and an angle where eye and beak stay in sight.
- Look at stills full size. Contact sheets hide half of the faults.
