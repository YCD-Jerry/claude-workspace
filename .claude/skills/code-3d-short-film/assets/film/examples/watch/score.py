#!/usr/bin/env python3
"""NOCTA, 8 s of sound. Run: python3 score.py [folder]. The same times as in film.js.
The watch is the drummer: a real recording of a wristwatch, five beats a second. Under it one low chord; when the light goes out only the watch is left."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../sound'))
from soundkit import *
HERE = os.path.dirname(os.path.abspath(__file__))
DUR, MOVEMENT, DIAL, WHOLE, DARK, NAME = 8.0, 1.8, 3.4, 5.0, 6.0, 6.4
S = Score(DUR, steady(75), Key('D', 'minor'))

seed('watch')
S.stem('watch', 'fx', space='room', wet=.10)
tick = best_hits(f'{HERE}/assets/wristwatch.mp3', 8, longest=.12, low=300)
near = lambda t: .30 if t < MOVEMENT else .62 if t < DIAL else .42 if t < WHOLE else .26 if t < DARK else .55 if t < NAME else .32
for i in range(int(DUR * 5) - 2): S.place("watch", tick[i % len(tick)], i / 5, .6 * near(i / 5 + .01) * (1 if i % 2 else .8), .12 * (-1) ** i)

seed('music')                                                   # (time, length, note, loudness)
S.play(pad, [(0, 1.9, [38, 45], .5), (MOVEMENT, 1.7, [38, 45, 53], .55), (DIAL, 1.7, [34, 46, 53], .6), (WHOLE, 1.0, [38, 45, 57, 64], .7)], .85, atk=.25, rel=.15, bright=.4)
S.play(pad, [(NAME, 1.5, [38, 50, 57, 64, 69], .6)], .5, atk=.3, rel=.4, bright=.7)
S.play(piano, [(MOVEMENT, 1.4, 62, .6), (DIAL, 1.4, 65, .6), (WHOLE, .9, 69, .7)], .4)
S.play(bell, [(NAME, 1.5, 81, .55), (NAME + .2, 1.3, 88, .4)], .3)

seed('hits')
S.stem('boom', 'fx', space='hall', wet=.25)
for t, g in ((MOVEMENT, .35), (DIAL, .3), (WHOLE, .4)): S.place('boom', thump(58, .8), t, g)
S.place('fx', whoosh(1.0, 200, 1500, .8), WHOLE - .8, .28); S.place('fx', click(.7, 1500), DARK, .5); S.place('boom', thump(44, 1.0), DARK, .5)
S.place('ambience', room_tone(DUR), 0, .04)
S.hush(DARK, NAME, to=-40)
out = sys.argv[1] if len(sys.argv) > 1 else 'out'
S.master(out, fade_out=.35, target=-16)
check(os.path.join(out, 'mix.wav'), [(MOVEMENT, 'movement'), (DIAL, 'dial'), (WHOLE, 'whole watch'), (DARK, 'light out')], DUR, target=-16)
