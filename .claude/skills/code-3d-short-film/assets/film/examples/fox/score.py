#!/usr/bin/env python3
"""Example: twelve seconds of sound for the fox film beside this file. Run: python3 score.py [folder]  ->  folder/mix.wav (+ music, fx).
The film: 0 close-up, quiet | 1.5-7 running along a street and through a house, doors at 3.2 and 5.4 | 7-8.2 four lights go out | dark | 9.5 light and joy | 11 end.
Replace CUES by the times of your own film (the same numbers that move the pictures), then write scene by scene."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../sound'))
from soundkit import *

DUR = 12.0
START, DOOR1, DOOR2, DARK, BACK, END = 1.5, 3.2, 5.4, 7.0, 9.5, 11.0
LAMPS = [7.0, 7.3, 7.6, 7.9]
CUES = [(START, 'run'), (DOOR1, 'door 1'), (DOOR2, 'door 2'), *[(t, f'lamp {i + 1} out') for i, t in enumerate(LAMPS)], (BACK, 'lights back'), (END, 'last chord')]

# ---- the character of the music: change these three lines and nothing else
KEY = Key('D', 'major')                    # sad: 'minor' | wondering: 'lydian' | folk: 'dorian' | East Asian: 'pentatonic', 'hirajoshi' | hot: 'spanish'
TUNE, SPARK = clarinet, musicbox           # flute, bowed, strings | celesta, bell, harp
PLUCK, STRUM = pizz, guitar                # harp, lute, zither, piano | ukulele, epiano, steel, reeds, pad

tempo = tempo_map([START, DOOR1, DOOR2, DARK, BACK, END], bpm=(100, 130)); print(tempo)
S = Score(DUR, tempo, KEY); B = tempo.beat; T = tempo.t
b1, b2, b3, bd, bb, be = (round(B(t)) for t in (START, DOOR1, DOOR2, DARK, BACK, END))      # beats 0 3 7 10 15 18

def opening():
    seed('opening')
    S.play(pad, [(.05, 1.3, chord('1', KEY, 4), .6)], .30, atk=.6, rel=.25, bright=.35)
    S.play(SPARK, S.melody('5- .75, 1 .5, 3 .25, 2 .5', at=b1 - 2), .50, .2)
    S.play(PLUCK, S.melody('5- .5, 7- .5', at=b1 - 1), .5, -.1)                               # two notes that lean into the run

def run():
    seed('run')                                                                              # every door brings a new instrument
    tune = '3 .5, 5 .5, 5 .5, 6 .5, 5 1 |  6 .5, 8 .5, 6 .5, 4 .5, 5 .5, 3 .5, 1 1 |  2 .5, 3 .5, 4 .5, 5 .5, 6 .25, 7 .25, 8 .25, 9 .25'
    N = S.melody(tune, at=b1); room2 = [n for n in N if n[0] >= DOOR1 - .01]; room3 = [n for n in N if n[0] >= DOOR2 - .01]
    S.play(PLUCK, N, .75, -.1)
    S.play(TUNE, [(t, d, m - 12, v, o) for t, d, m, v, o in room2], .55, .15, atk=.02)
    S.play(strings, room3, .50, atk=.03, bright=1.2); S.play(SPARK, [(t, d, m + 12, v * .9, o) for t, d, m, v, o in room3], .28, .4)
    harmony = '1 3 | 4 2, 1 2 | 2 1.5, 57 1.5'
    S.play(bass, [(t + k * (T(1) - T(0)), .4, m, v - .12 * (k % 2), {}) for t, d, m, v, _ in S.chords(harmony, b1, bass=True) for k in range(max(1, round(d / .55)))], .55)
    for b in range(b1, bd):                                                                  # off-beat chords: the skip in the step
        c = [n for n in S.chords(harmony, b1) if n[0] <= T(b + .5)][-1]
        S.play(STRUM, [(T(b + .5), .14, c[2], .55)], .24, .35, ring=.08) if STRUM not in (pad, reeds) else S.play(STRUM, [(T(b + .5), .16, c[2], .5)], .3, atk=.02)
    S.rhythm(block, 'x.ox', b1, bd, .5, .22, .4); S.rhythm(shaker, 'oxoo', b2, bd, .25, .16, -.4); S.rhythm(drum, 'x..o', b2, bd, .5, .42, f=100, size=.7)
    S.place('perc', swell(T(bd) - T(bd - 2), .7), T(bd - 2), .30)

def dark():
    seed('dark')                                                                             # the chord of the run stays behind, each lamp takes one voice with it
    for m, end in zip([KEY.step(9, True), KEY.step(7, True), KEY.step(4, True), KEY.step(5, True) - 12], LAMPS[1:] + [8.15]):
        S.play(strings, [(DARK, end - DARK, m, .6, dict(atk=.01, rel=.05, swell=0))], .26, voices=3, bright=.7, trem=.3)
    S.play(SPARK, [(8.75, 1, KEY.step(5) , .5, {}), (9.1, 1, KEY.step(6), .55, {})], .28, .1)                    # one small thought in the dark
    S.place('perc', swell(.42, .6), BACK - .42, .30)

def joy():
    seed('joy')
    tune = S.melody('8! .5, 5 .5, 6 .5, 8 .5, 7 .5, 9 .5, 8! 1.3', at=bb); harmony = '1 1, 4 1, 57 1, 1 1.4'
    S.play(strings, tune, .62, atk=.03, bright=1.2, rel=.2); S.play(TUNE, [(t, d, m - 12, v, o) for t, d, m, v, o in tune], .5, .15, atk=.02, rel=.15)
    S.play(SPARK, [(t, d, m + 12, v, o) for t, d, m, v, o in tune[::2]], .32, .4)
    S.play(strings, S.chords(harmony, bb, centre=60), .30, atk=.05, rel=.25); S.play(bass, S.chords(harmony, bb, bass=True), .6, ring=.4)
    S.play(STRUM, S.chords(harmony, bb), .28, -.3, strum=.02)
    S.play(harp, [(END + .045 * i, 1., m, .7) for i, m in enumerate(chord('1', KEY, 3) + chord('1', KEY, 4) + chord('1', KEY, 5))], .32, strum=0)
    S.rhythm(shaker, 'xoxo', bb, be, .25, .16, -.4); S.rhythm(drum, 'x.oo', bb, be, .5, .45, f=100, size=.7)
    for t, g in ((BACK, .5), (END, .55)): S.place('perc', taiko(.8), t, g); S.place('perc', cymbal(.6), t, .22, .2)

def real(name, stand_in, **k):
    """Recordings from sounds/<name>.* if you have found some (the better way), else synthetic stand-ins."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sounds')
    f = [x for x in sorted(os.listdir(here)) if x.startswith(name + '.')] if os.path.isdir(here) else []
    return best_hits(os.path.join(here, f[0]), 6, **k) if f else stand_in and stand_in()

def effects():
    seed('effects')
    S.place('ambience', room_tone(DUR), 0, .07)
    floor = {k: real('steps_' + k, lambda: [footstep(k, .8, side=i % 2) for i in range(6)], longest=.3) for k in ('wood', 'stone')}
    door = real('door', None, longest=1.)                                                    # put a real door into sounds/; the stand-in is only passing air
    # here: two steps to a beat. In a film: the times at which the feet touch the floor
    for i in range(2 * bd):
        t = T(i / 2); room = 'wood' if DOOR1 <= t < DOOR2 else 'stone'
        S.place('steps', floor[room][i % 6 % len(floor[room])], t, .36 * (1.1 if i % 2 == 0 else .9), -.1 if i % 2 else .1, wet=.30 if room == 'stone' else .12)
    for i, t in enumerate((DOOR1, DOOR2)):
        if door: S.place('fx', door[i % len(door)], t, .55)
        S.place('fx', whoosh(.45, 300, 1900, .5), t - .225, .3 if door else .55); S.place('fx', knock(.7, 170), t + .02, .22, .4)
    for i, t in enumerate(LAMPS):                                                            # each lamp lower than the one before
        p = (-1) ** i * (.5 - .1 * i); S.place('fx', click(.8), t, .45, p); S.place('boom', thump(130 * .78 ** i, .45, .8), t, .70 - .06 * i, p)
        S.place('boom', puff(.4, .8), t, .28, p)
    S.place('fx', click(.8, 2600), BACK, .5)
    for i, t in enumerate((.35, .9, 1.4)):                                                    # fireworks far away: the low blow, then the crackle
        S.place('boom', thump(70, .7, .8), BACK + t, .38, .2 * (i - 1)); S.place('fx', crackle(.9, .6, 60, 0), BACK + t + .25, .16)

for scene in (opening, run, dark, joy, effects): scene()
S.ride((0, -7), (START - .03, -4), (START, 0), (BACK, 0), (BACK + .1, 1))
out = sys.argv[1] if len(sys.argv) > 1 else 'out'
S.master(out, fade_out=.6)
check(os.path.join(out, 'mix.wav'), CUES, DUR)
