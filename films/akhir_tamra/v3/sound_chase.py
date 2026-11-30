"""Sound for the 5 s teapot chase test (synced to chase_events.json). python3 sound_chase.py out.wav"""
import sys, os, json, numpy as np, wave
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, '..', 'sound.py')).read()
head = src[src.index('SR = 44100'):src.index('# ---------------------------------------------------------------- score')]
head = head.replace("EV = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'events.json')))", "").replace("DUR = 45.0", "DUR = 5.0")
exec(head)
EV = json.load(open(os.path.join(HERE, 'chase_events.json')))
h0, hm, h1 = EV['hop']
phrase(0.0, EV['jam'] - .05, 152, [0, 1, 2, 1, 3, 2, 4, 3, 5, 4, 6, 5, 7, 6, 4, 2], -12, .33, drums=['D', 't', 't', 'D', 't', None, 'D', 't'])
put(sfx, swish(h0 - .05), 0.0, .3); put(sfx, swish(.8), h1, .3)                 # rolling before and after the hop
put(sfx, boing(240, .35), h0 - .05, .45); put(sfx, slide(500, 1400, hm - h0), h0, .2); put(sfx, slide(1400, 600, h1 - hm), hm, .2)
put(sfx, pop(), h1, .4)                                                          # lands
for st in EV['steps']: put(sfx, wood(.9 + (st * 13) % .25), st, .4)             # Dahroor's feet on the table (contact frames)
def clank(f0=1900, dur=.22):                                              # short metallic tick (teapot)
    x = T(dur); sig = sum(np.sin(2 * np.pi * f0 * r * x + k) * np.exp(-x * (28 + 18 * k)) / (k + 1) for k, r in enumerate((1, 2.76, 5.4, 8.9)))
    return sig * np.minimum(1, x / .0015)
put(sfx, clank(), EV['jam'], .8)                                           # ON the contact frame
put(sfx, thunk(), EV['jam'], .6); put(sfx, boing(110, .6), EV['jam'] + .06, .35)
put(sfx, clank(2600, .08), EV['lid'][1], .35); put(sfx, clank(2900, .06), EV['lid'][2], .2)   # lid lands, little rattle
for st in EV['air_steps']: put(sfx, swish(.12), st, .25)                         # pedalling in the air
put(sfx, wood(1.3), EV['legs_stop'][0], .2); put(sfx, wood(1.1), EV['legs_stop'][1], .2)                      # one leg stops, then the other
put(sfx, chime(3200), EV['blinks'][0], .1); put(sfx, chime(3200), EV['blinks'][1], .1)
put(sfx, slide(1400, 300, .6), EV['realise'], .35)
mix = mus + sfx; mix *= np.clip((5.0 - np.arange(n) / SR) / .3, 0, 1)
mix = np.tanh(mix * .9); mix /= np.max(np.abs(mix)) + 1e-9; mix *= .9
st = np.stack([mix, np.roll(mix, 60)], 1)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok steps', len(EV['steps']), 'air', len(EV['air_steps']))
