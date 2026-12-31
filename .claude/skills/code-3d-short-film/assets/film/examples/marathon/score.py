#!/usr/bin/env python3
"""City marathon, 8 s at 150 beats a minute: every footfall is a beat, every cut is a beat. Run: python3 score.py [folder]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../sound'))
from soundkit import *
DUR, BEAT = 8.0, .4; ROAD, SIDE, CITY, TAPE, TOUCH, TITLE, HIT = (n * BEAT for n in (2, 4, 8, 10, 11, 12, 16))
CUES = [(ROAD, 'from above'), (SIDE, 'one runner'), (CITY, 'the street'), (TOUCH, 'the tape'), (TITLE, 'title starts'), (HIT, 'title complete')]
S = Score(DUR, steady(150), Key('G', 'major'))

seed('music')
S.rhythm(taiko, 'X.x.', 4, 16, step=1, gain=.5, stem='perc'); S.rhythm(brush, '.X', 4, 16, step=1, gain=.4); S.rhythm(shaker, 'xoXo', 2, 16, step=.5, gain=.25)
S.play(pluck, S.melody('1, 1, 1, 5, 4, 4, 5, 5, 1, 1, 5, 5'.replace(',', ' .5, - .5,') + ' .5', at=4, octave=2), .5, kind='bass')
S.play(reeds, S.chords('- .5, 1 .5, - .5, 1 .5, - .5, 1 .5, - .5, 1 .5, - .5, 4 .5, - .5, 4 .5, - .5, 5 .5, - .5, 5 .5, - .5, 1 .5, - .5, 1 .5, - .5, 5 .5, - .5, 5 .5, 1 3', at=4), .3)
S.play(piano, S.melody('5 .5, 5 .5, 6 .5, 5 .5, 8 1, 5 1, 6 .5, 6 .5, 8 .5, 6 .5, 9 1, 7 1, 8 .5, 9 .5, 10 .5, 8 .5, 9 .5, 10 .5, 11 .5, 9 .5, 12 2', at=4), .6)

seed('effects')
for i in range(15): S.place('steps', footstep('stone', .9 if i < 4 else .6, side=i % 2, size=1.4), i * BEAT, .8 if i < 4 else .3)
for t in (ROAD, SIDE, CITY, TITLE): S.place('fx', whoosh(.3), t - .15, .35)
S.place('fx', puff(.3), TOUCH, .6); S.place('boom', thump(), HIT, .6); S.place('fx', cymbal(.8), HIT, .5)
for i, t in enumerate([TITLE + BEAT * (1 + i / 4) for i in range(9)]): S.place('fx', bell(79 + [0, 2, 4, 7, 9, 12, 14, 16, 19][i], vel=.6, kind='glocken'), t, .3)
S.stem('crowd', 'ambience', space='square'); cheer = sample(os.path.dirname(os.path.abspath(__file__)) + '/assets/crowd-cheering.mp3', 0, 5, credit='Crowd Cheering by SoundsExciting, CC0, https://freesound.org/s/365132/')
S.place('crowd', fade(cheer[..., :int(4.8 * SR)], 1.6, .8), 3.2, .4)

out = sys.argv[1] if len(sys.argv) > 1 else 'out'
S.master(out, fade_out=.4); check(os.path.join(out, 'mix.wav'), CUES, DUR)
