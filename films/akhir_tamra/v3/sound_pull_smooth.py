"""Sound for the 3 s smooth pull test. python3 sound_pull_smooth.py out.wav"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, '..', 'sound.py')).read()
head = src[src.index('SR = 44100'):src.index('# ---------------------------------------------------------------- score')]
head = head.replace("EV = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'events.json')))", "").replace("DUR = 45.0", "DUR = 3.0")
import numpy as np, wave
exec(head)
for k, d in enumerate([4, 3, 2]): put(mus, pluck(hz(HIJ[d]), .3), .1 + k * .14, .25)        # eye-line down to the toe
put(sfx, dum(), .55, .5); put(sfx, dum(), .68, .45)                                      # heels dig in
for k in range(9): put(sfx, wood(.45 + .05 * k), .85 + k * .12, .2 + .03 * k)            # wood creaks, rising with the strain
x = T(1.1); put(mus, np.sin(2 * np.pi * hz(63) * x) * (.5 + .5 * np.sin(2 * np.pi * 14 * x)) * np.minimum(1, x / .3), .85, .15)
put(sfx, wood(2.2), 1.84, .4)                                                           # toe lifts: tink
put(sfx, slide(900, 250, .35), 1.96, .35); put(sfx, swish(.34), 1.97, .5)               # recoil
put(sfx, thunk(), 2.30, .8)                                                             # lands
for k, d in enumerate([4, 7, 9]): put(mus, pluck(hz(HIJ[d]), .6), 2.55 + k * .1, .3)     # chuckle
mix = mus + sfx; mix = np.tanh(mix * .9); mix /= np.max(np.abs(mix)) + 1e-9; mix *= .9
st = np.stack([mix, mix], 1)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok')
