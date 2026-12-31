# 灯守 · The Lantern Keeper

A 99-second hand-drawn-style anime short in one file. Open [`index.html`](index.html), click once for sound.
Space pauses, ← → jump, F goes full screen.
The file is large (74 MB): download it, then open it in a browser.

![Sixteen stills from the film](stills.jpg)

## How it was made

The page plays a finished film (1920×1080, 24 fps, H.264 + AAC, embedded in the HTML) and adds a little live film grain.
The film was made the way a cel film is made, by the programs in [`studio/`](studio):

| Step | How | Code |
|---|---|---|
| Robot, plants, bird | own designs, posed on key frames, drawn on twos and threes | `robot.py` `growth.py` `bird.py` `acting.py` `stage.py` |
| Ink and paint | outlines are traced and redrawn as strokes with changing pressure; paint is flat colour with hard-edged shadow, rust, chips and moss | `bl.py` `cel.py` |
| Smoke, fire, soil, leaves, wind ring | own drawn effects | `fx.py` `title.py` |
| Backgrounds | painted from written briefs and own layouts by an open-weights image model (Z-Image-Turbo, Apache-2.0) run locally; odd spots are covered and painted again | `briefs.py` `layouts.py` `paintd.py` `retouch.py` |
| Opening picture | the robot is drawn by its rig; the tree, roots, ferns and flowers on it come from the painted forest; then the painter goes over the whole once, lightly | `plate01.py` |
| Camera, light, mist, grading | own compositing, cut by cut | `comp.py` `cuts_a.py` `cuts_b.py` `cuts_c.py` |
| Checks | jumps between drawings, trembling joints, random stills, page test in a browser | `check.py` `play_test.js` |
| Music and sound | original score played by the free MuseScore General soundfont; every other sound is synthesised | `score.py` `sound.py` |

No frame, character or melody comes from an existing film. Studio Ghibli was a reference for style only.
The design, light plan and cut list are in [`NOTES.md`](NOTES.md).

## Rebuild

```
python film.py cel  c09 [k n]   # draw the cels of a cut (worker k of n)
python film.py shoot c09        # film it
python score.py && python sound.py
python build.py film && python build.py html
```
