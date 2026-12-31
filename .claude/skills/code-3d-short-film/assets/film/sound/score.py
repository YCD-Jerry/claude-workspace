#!/usr/bin/env python3
"""The sound of the film. Run: python3 score.py [folder]  ->  folder/mix.wav (+ music.wav, fx.wav).
A frame to fill: what is here is as plain as the grey boxes in film.js. Not every film wants a tune: silence, one long note or only noises may be right."""
import os, sys
from soundkit import *

DUR, TURN, REVEAL = 6.0, 2.0, 4.0                              # the same times as in film.js
CUES = [(TURN, 'it rises'), (REVEAL, 'the whole view')]

# the music: speed, key and instruments decide what the film feels like. Help: python3 -c "import soundkit; help(soundkit)"
KEY = Key('A', 'minor')                                        # 'major' 'minor' 'dorian' 'lydian' 'pentatonic' 'hirajoshi' 'spanish' ...
tempo = tempo_map([TURN, REVEAL], bpm=(80, 120)); print(tempo)       # both cuts fall on a beat. A film led by rhythm: tempo = steady(150), and cut on beats
S = Score(DUR, tempo, KEY); b1, b2 = round(tempo.beat(TURN)), round(tempo.beat(REVEAL))

seed('music')
S.play(pad, S.chords('1 %d, 6 %d, 1 4' % (b1, b2 - b1), 0), .5)
S.play(piano, S.melody('1 1, 3 1, 5 1, 8 1', at=b1), .6)              # step and length in beats: '1 .5, - .5, 5- 1, 1! 1' (- alone is a rest, 5- an octave down, ! accent)

seed('effects')                                                # what people know by ear should be a recording: sample('sounds/x.mp3', credit=...), found with scripts/find_assets.py
S.place('ambience', room_tone(DUR), 0, .07)                    # the first word is the stem: S.stems lists them, S.stem('crowd', 'ambience', space='square') makes a new one. Spaces: room, hall, square
S.place('fx', whoosh(.5), TURN - .25, .5)
S.place('boom', thump(), REVEAL, .6)

out = sys.argv[1] if len(sys.argv) > 1 else 'out'
S.master(out, fade_out=.5)
check(os.path.join(out, 'mix.wav'), CUES, DUR)
