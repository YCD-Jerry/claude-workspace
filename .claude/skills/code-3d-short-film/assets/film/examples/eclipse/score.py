#!/usr/bin/env python3
"""Sound of the eclipse film: python3 score.py [folder]. Wonder that climbs to the last ray of the sun, a breath of silence, then one wide chord."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../sound'))
from soundkit import *

DUR, SHADOW, SIZES, GROUND, TOTAL = 12.0, 2.7, 5.4, 8.0, 9.9           # the same times as in film.js
CUES = [(SHADOW, 'the shadow'), (SIZES, 'the sizes'), (GROUND, 'on the ground'), (TOTAL + .1, 'totality')]
HERE = os.path.dirname(os.path.abspath(__file__)); A = lambda f: os.path.join(HERE, 'assets', f)

tempo = tempo_map([0, SHADOW, SIZES, GROUND, TOTAL + .1], bpm=(80, 110)); print(tempo)
S = Score(DUR, tempo, Key('D', 'lydian')); b = [round(tempo.beat(x)) for x in (SHADOW, SIZES, GROUND, TOTAL + .1)]
seed('music')
S.play(pad, S.chords(f'1 {b[0]}, 6 {b[1] - b[0]}, 2 {b[2] - b[1]}, 5sus4 {b[3] - b[2]}, 1 5', 0), .5)
S.play(harp, S.melody('1 .5, 5 .5, 8 1, 9 .5, 8 .5, 5 1, 6- .5, 3 .5, 6 1, 8 .5, 6 .5, 3 1, 2 .5, 6 .5, 9 1, 11 .5, 9 .5, 6 1', 0), .5)
S.play(celesta, S.melody('8 .5, 12 .5, 15 2', at=b[3]), .45)
S.ride((0, -8), (SIZES, -4), (TOTAL - .4, 0), (DUR, 0)); S.hush(TOTAL - .35, TOTAL + .1)

seed('effects')
S.place('ambience', fade(loop(sample(A('birds.mp3'), 0, 4, trim=False, low=300, credit='cybergrrl, CC0'), 2.2), .1, .8), GROUND, .3)   # birds fall silent as it gets dark
S.place('ambience', wind(3.2, howl=.1), GROUND + .8, .1)
for t in (SHADOW, SIZES): S.place('fx', whoosh(.9), t - .45, .28)
S.place('fx', swell(1.2), TOTAL + .1 - 1.2, .25); S.place('boom', taiko(.8), TOTAL + .1, .6)
S.place('fx', sample(A('crowd-gasp.mp3'), credit='Adam_N, CC0'), TOTAL + .25, .3, space='square')

out = sys.argv[1] if len(sys.argv) > 1 else 'out'
S.master(out, fade_out=.8)
check(os.path.join(out, 'mix.wav'), CUES, DUR)
