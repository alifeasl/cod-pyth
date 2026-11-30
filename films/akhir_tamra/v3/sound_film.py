"""Soundtrack for the full «آخر تمرة» (v3). python3 sound_film.py out.wav
Reuses the instruments of ../sound.py (Hijaz on D: plucked oud/qanun + doumbek, wood, glass, foley)
and syncs to film_events.json written by film.py (pull creaks, Dahroor's steps, the beak-glass hit)."""
import sys, os, json, wave, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, '..', 'sound.py')).read()
head = src[src.index('SR = 44100'):src.index('# ---------------------------------------------------------------- score')]
head = head.replace("EV = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'events.json')))", "")
exec(head)
EV = json.load(open(os.path.join(HERE, 'film_events.json')))
HIT = EV['hits'].get('glass', 41.6)

# 1. the last date (0-6)
put(sfx, chime(), .2, .25)
put(sfx, swish(.9), 2.3, .25); put(sfx, chime(3400), 3.35, .12)                               # (cut to close-up) feather flick, dust
phrase(.8, 6.0, 92, [0, None, 2, None, 3, None, 2, None, 0, None, None, None, 4, None, 3, None], -12, .38,
       drums=['D', None, None, None, 't', None, None, None])
put(sfx, pluck(hz(HIJ[7]), .4), 4.6, .3); put(sfx, pluck(hz(HIJ[9]), .4), 5.3, .3)            # he spots the date ... then the spoon
# 2. the spoon (6-13)
phrase(6.0, 7.6, 104, [0, None, 1, None, 2, None, 3, None], -12, .38, drums=['D', None, 't', None])
put(sfx, wood(.8), 7.6, .7)                                                                  # toe on the bowl
put(sfx, pluck(hz(HIJ[7]), .4), 8.05, .35)                                                   # surprise plink
for k in range(3): put(sfx, pluck(hz(HIJ[4 - k]), .3), 8.6 + k * .12, .25)                  # eye travels to the toe
put(sfx, dum(), 9.55, .6); put(sfx, dum(), 9.72, .6)                                         # heels dig in
for c in EV['creak']: put(sfx, wood(.45 + .1 * ((c * 7) % 1)), c, .35)                     # wood creaks with the heave
x = T(1.05); put(mus, np.sin(2 * np.pi * hz(63) * x) * (.5 + .5 * np.sin(2 * np.pi * 14 * x)) * np.minimum(1, x / .2), 9.8, .16)
put(sfx, wood(2.2), 10.88, .4)                                                              # the toe lifts: tink
put(sfx, slide(900, 250, .45), 11.0, .35); put(sfx, swish(.5), 11.02, .5); put(sfx, thunk(), 11.5, .7)
put(sfx, wood(.7), 12.0, .45)                                                                # spoon lands on the plate rim
for k, d in enumerate([4, 7, 9]): put(mus, pluck(hz(HIJ[d]), .9, .7), 12.25 + k * .16, .45)  # proud fanfare, eyes shut
# 3. the istikan (13-21)
phrase(13.35, 14.15, 150, [0, None, 2, None, 1, None, 3, None], 0, .28)                     # tiptoe
put(sfx, pop(), 14.15, .5); put(sfx, slide(1500, 500, .35), 14.3, .3)                      # snatch! eye pops open
put(sfx, swish(.35), 14.45, .4); put(sfx, thunk(), 14.8, .9); put(sfx, glass(.7, 2400, .5), 14.8, .5)
for k, d in enumerate([4, 7, 9]): put(mus, pluck(hz(HIJ[d]), .9, .7), 15.05 + k * .16, .38)
phrase(15.0, 15.9, 80, [0, None, None, 1, None, None], -12, .28)                             # ... silence while he peers 15.9-17.0
put(sfx, slide(1400, 300, .6), 18.1, .35)                                                    # the shock
for k, d in enumerate([7, 9, 7]): put(mus, pluck(hz(HIJ[d] + 12), .3, .7), 17.45 + k * .22, .3)   # cheeky wave
put(sfx, chomp(), 19.2, .35)
put(sfx, swish(.6), 18.35, .5); put(sfx, pop(), 18.75, .4); put(sfx, slide(500, 150, .9), 20.4, .3)   # glass yanked up / he curls / Dahroor deflates                                  # glass whisked up, he curls
# 4. the chase (21-31)
phrase(20.0, 23.55, 152, [0, 1, 2, 1, 3, 2, 4, 3, 5, 4, 6, 5, 7, 6, 4, 2], -12, .33, drums=['D', 't', 't', 'D', 't', None, 'D', 't'])
put(sfx, thunk(), 23.6, .8); put(sfx, boing(110, .7), 23.62, .5)
put(sfx, chime(3200), 26.92, .08); put(sfx, chime(3200), 27.22, .08)                        # awkward blinks
put(sfx, pop(), 27.95, .7)
phrase(28.45, 31.0, 160, [0, 2, 4, 2, 5, 4, 7, 5], -12, .33, drums=['D', 't', 'D', 't'])
for st in EV['steps']: put(sfx, wood(.9 + ((st * 13) % 1) * .25), st, .32)                  # Dahroor's footsteps (incl. legs in the air)
put(sfx, swish(31.25 - 19.75), 19.75, .25)                                                   # the roll
# 5. the date takes off (31-39)
put(sfx, swish(.35), 31.0, .5); put(sfx, pop(), 31.4, .5)
for k in range(4): put(sfx, wood(2.0 - k * .2), 31.95 + k * .1, .3)
put(sfx, wood(.6), 32.68, .9); put(sfx, slide(300, 1500, 1.55), 32.75, .25); put(sfx, chime(2400), 34.3, .18)   # up ... top of the flight
x = T(3.0); put(mus, np.sin(2 * np.pi * hz(HIJ[9]) * x) * (.5 + .5 * np.sin(2 * np.pi * 7 * x)) * np.minimum(1, x / .3) * np.minimum(1, (3 - x) / .3), 33.0, .12)
put(sfx, slide(1500, 1200, .8), 34.4, .12)                                                  # hangs, starts to fall
put(sfx, slide(1600, 400, .7), 38.3, .3); put(sfx, pop(), 39.0, .6)                      # drops onto the spike
# 6. the punchline (39-45)
put(sfx, pluck(hz(HIJ[4]), .4), 39.65, .35); put(sfx, pluck(hz(HIJ[5]), .4), 40.3, .35)
put(sfx, chime(1800), 40.8, .3)                                                              # he spots the reflection
put(sfx, slide(200, 600, .7), 40.4, .15)                                                     # Dahroor winds up
put(sfx, glass(4.0, 2150, 1.), HIT, 1.0)                                                     # TINNN - on the frame the beak meets the glass
put(sfx, chomp(), 42.75, .55)
for k, d in enumerate([7, 9, 11]): put(mus, pluck(hz(HIJ[d] + 12), 1.2, .7), 43.15 + k * .18, .35)
for d in (0, 4, 7): put(mus, pluck(hz(HIJ[d]), 1.5, .6), 44.2, .3)

env = np.ones(n)
def duck(a, b, lvl):
    i, j = int(a * SR), int(b * SR); env[i:j] = np.minimum(env[i:j], lvl)
duck(15.9, 18.1, 0.); duck(HIT - .05, HIT + 1.6, 0.)
mix = mus * env + sfx
mix *= np.clip((45.0 - np.arange(n) / SR) / .4, 0, 1)
mix = np.tanh(mix * .9); mix /= np.max(np.abs(mix)) + 1e-9; mix *= .9
st = np.stack([mix, np.roll(mix, 60)], 1)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('wrote', sys.argv[1], 'creaks', len(EV['creak']), 'steps', len(EV['steps']), 'hit', HIT)
