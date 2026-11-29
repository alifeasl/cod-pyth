"""Score + sound effects for «آخر تمرة». Reads events.json written by tamra.py.
python3 sound.py out.wav
Music: maqam Hijaz on D, plucked (Karplus-Strong 'oud/qanun') + doumbek. Silent film: no dialogue.
"""
import sys, os, json, wave
import numpy as np

SR = 44100; DUR = 45.0
n = int(SR * DUR); mus = np.zeros(n); sfx = np.zeros(n)
rng = np.random.default_rng(11)
EV = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'events.json')))

def put(buf, sig, at, g=1.):
    i = int(at * SR); j = min(n, i + len(sig))
    if 0 <= i < n: buf[i:j] += sig[:j - i] * g
def T(s): return np.arange(int(s * SR)) / SR
def lp(x, a):
    y = np.empty_like(x); s = 0.
    for i in range(len(x)): s += a * (x[i] - s); y[i] = s
    return y

# ---------------------------------------------------------------- instruments
def pluck(f, dur=.6, bright=.5, decay=.995):
    N = max(2, int(SR / f)); L = int(dur * SR)
    buf = rng.uniform(-1, 1, N); buf = lp(buf, bright) * 2
    out = np.empty(L); idx = 0
    for i in range(L):
        a = buf[idx]; b = buf[(idx + 1) % N]
        out[i] = a; buf[idx] = decay * .5 * (a + b); idx = (idx + 1) % N
    out *= np.minimum(1, (L - np.arange(L)) / (SR * .03))
    return out
def dum():
    x = T(.35); return np.sin(2 * np.pi * np.cumsum(55 + 70 * np.exp(-x * 30)) / SR) * np.exp(-x * 9) + lp(rng.standard_normal(len(x)), .05) * np.exp(-x * 25) * .4
def tek():
    x = T(.08); return np.diff(rng.standard_normal(len(x)), prepend=0) * np.exp(-x * 60) * .35 + np.sin(2 * np.pi * 900 * x) * np.exp(-x * 80) * .2
def wood(pitch=1.):
    x = T(.09); return (np.sin(2 * np.pi * 1350 * pitch * x) * .7 + np.sin(2 * np.pi * 2900 * pitch * x) * .3) * np.exp(-x * 70) + np.diff(rng.standard_normal(len(x)), prepend=0) * np.exp(-x * 200) * .2
def swish(dur):
    x = T(dur); s = rng.standard_normal(len(x)); s = lp(s, .25) - lp(s, .03)
    return s * (.6 + .4 * np.sin(2 * np.pi * 7 * x)) * np.minimum(1, x / .05) * np.minimum(1, (dur - x) / .08)
def slide(f0, f1, dur, wob=0.):
    x = T(dur); f = f0 * (f1 / f0) ** (x / dur) * (1 + wob * np.sin(2 * np.pi * 9 * x))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, x / .02) * np.minimum(1, (dur - x) / .05)
def boing(f=180, dur=.5):
    x = T(dur); f_ = f * (1 + .5 * np.sin(2 * np.pi * 14 * x) * np.exp(-x * 5))
    return np.sin(2 * np.pi * np.cumsum(f_) / SR) * np.exp(-x * 5)
def thunk():
    x = T(.4); return np.sin(2 * np.pi * np.cumsum(140 * np.exp(-x * 6) + 60) / SR) * np.exp(-x * 14) + lp(rng.standard_normal(len(x)), .1) * np.exp(-x * 40) * .5
def glass(dur=3.2, f=2150, g=1.):
    x = T(dur); s = np.zeros_like(x)
    for k, (r, d) in enumerate([(1, 1.1), (2.32, 1.6), (4.25, 2.6), (6.63, 3.8)]):
        s += np.sin(2 * np.pi * f * r * x + k) * np.exp(-x * d) / (k + 1)
    s *= 1 + .08 * np.sin(2 * np.pi * 5 * x)
    return s * np.minimum(1, x / .002) * g
def chomp():
    x = T(.18); return lp(rng.standard_normal(len(x)), .3) * (np.exp(-x * 30) + .6 * np.exp(-np.maximum(0, x - .07) * 40) * (x > .07))
def pop():
    x = T(.12); return np.sin(2 * np.pi * np.cumsum(400 + 1600 * x / .12) / SR) * np.exp(-x * 30)
def whirr(dur):
    x = T(dur); f = 300 + 500 * (1 - x / dur); return np.sin(2 * np.pi * np.cumsum(f) / SR) * (.5 + .5 * np.sin(2 * np.pi * 30 * (1 - x / dur) * x)) * (1 - x / dur)
def chime(f=2600):
    x = T(.9); return (np.sin(2 * np.pi * f * x) + .4 * np.sin(2 * np.pi * f * 1.5 * x)) * np.exp(-x * 5)

# Hijaz on D: D Eb F# G A Bb C D
HIJ = [62, 63, 66, 67, 69, 70, 72, 74, 75, 78, 79, 81]
def hz(m): return 440 * 2 ** ((m - 69) / 12)

def phrase(start, end, bpm, pattern, octave=0, g=.35, drums=None, step=.5):
    """pattern: list of scale degrees (None = rest), played in `step` beats"""
    b = 60 / bpm * step; t = start; i = 0
    while t < end - .05:
        d = pattern[i % len(pattern)]
        if d is not None: put(mus, pluck(hz(HIJ[d] + octave), .5), t, g)
        if drums:
            k = i % len(drums)
            if drums[k] == 'D': put(mus, dum(), t, .55)
            elif drums[k] == 't': put(mus, tek(), t, .45)
        t += b; i += 1

# ---------------------------------------------------------------- score
put(sfx, chime(), .2, .25)                                       # the date twinkles
phrase(.6, 6.0, 92, [0, None, 2, None, 3, None, 2, None, 0, None, None, None, 4, None, 3, None], -12, .4,
       drums=['D', None, None, None, 't', None, None, None])     # tiptoe
phrase(6.0, 8.6, 104, [0, None, 1, None, 2, None, 3, None, 4, None, 3, None], -12, .4, drums=['D', None, 't', None])
put(sfx, wood(.8), 8.6, .7)                                      # toe pins the spoon - music stops dead
for k in range(14):                                              # tug-of-war tremolo
    put(mus, pluck(hz(HIJ[4 + (k % 2)] - 12), .2, .7), 9.0 + k * .085, .3)
put(sfx, boing(160, .6), 10.2, .6); put(sfx, whirr(1.35), 10.25, .25)
put(sfx, wood(1.6), 11.6, .5)                                    # beak tip stops the spin
for k, d in enumerate([4, 7, 9]): put(mus, pluck(hz(HIJ[d]), .9, .7), 12.0 + k * .16, .45)   # proud fanfare
phrase(13.0, 14.3, 170, [7, 6, 5, 4, 3, 2, 1, 0], 0, .3)          # snatch!
put(sfx, thunk(), 14.33, .9); put(sfx, glass(.6, 2400, .5), 14.33, .5)
for k, d in enumerate([4, 7, 9]): put(mus, pluck(hz(HIJ[d]), .9, .7), 14.6 + k * .16, .4)
phrase(15.0, 16.2, 80, [0, None, None, 1, None, None], -12, .3)    # ... then SILENCE 16.2-18.6
put(sfx, slide(1400, 300, .6, .05), 18.55, .35)                  # eyes pop: slide whistle down
for k, d in enumerate([7, 9, 7]): put(mus, pluck(hz(HIJ[d] + 12), .3, .7), 19.25 + k * .22, .3)  # cheeky wave
put(sfx, chomp(), 20.5, .5)
put(sfx, pop(), 21.0, .4)
# chase
phrase(21.2, 24.9, 152, [0, 1, 2, 1, 3, 2, 4, 3, 5, 4, 6, 5, 7, 6, 4, 2], -12, .33, drums=['D', 't', 't', 'D', 't', None, 'D', 't'])
put(sfx, thunk(), 24.9, .8); put(sfx, boing(110, .7), 24.92, .5)
for k in range(int((28.4 - 25.2) / .09)):                       # legs flutter in the air, then stop one by one
    t0 = 25.2 + k * .09
    if t0 < 27.7 or (t0 < 28.4 and k % 2): put(sfx, wood(1.2 + (k % 2) * .2), t0, .25)
put(sfx, chime(3200), 28.85, .08); put(sfx, chime(3200), 29.15, .08)   # blink blink (tiny)
put(sfx, pop(), 29.8, .7)                                        # head pops out
phrase(30.6, 32.0, 160, [0, 2, 4, 2, 5, 4, 7, 5], -12, .33, drums=['D', 't', 'D', 't'])
# trap
put(sfx, swish(.35), 32.0, .5); put(sfx, pop(), 32.3, .5)
for k in range(4): put(sfx, wood(2.0 - k * .2), 32.95 + k * .1, .3)
put(sfx, wood(.6), 34.0, .9); put(sfx, slide(300, 1500, 1.8), 34.05, .25)
x = T(1.7); put(mus, np.sin(2 * np.pi * hz(HIJ[9]) * x) * (.5 + .5 * np.sin(2 * np.pi * 7 * x)) * np.minimum(1, x / .3), 34.2, .12)  # suspense
put(sfx, slide(1600, 400, 1.4), 37.6, .25)                       # falling
put(sfx, pop(), 39.0, .6)
put(sfx, pluck(hz(HIJ[4]), .4), 39.6, .35); put(sfx, pluck(hz(HIJ[5]), .4), 40.2, .35); put(sfx, pluck(hz(HIJ[4]), .4), 40.8, .3)
put(sfx, chime(1800), 41.4, .3)                                  # idea! spike up
put(sfx, slide(200, 600, .6), 41.2, .15)                         # wind-up
put(sfx, glass(4.0, 2150, 1.), 42.05, 1.0)                       # TINNN - left alone, clearly audible
put(sfx, chomp(), 43.35, .55)
for k, d in enumerate([7, 9, 11]): put(mus, pluck(hz(HIJ[d] + 12), 1.2, .7), 43.85 + k * .18, .35)   # tiny proud fanfare
for d in (0, 4, 7): put(mus, pluck(hz(HIJ[d]), 1.5, .6), 44.4, .3)

# foley from the animation
for s in EV['steps']:
    if not (16.0 < s < 18.6): put(sfx, wood(.9 + rng.random() * .2), s, .35)
for a, b in EV['rolls']:
    put(sfx, swish(max(.1, b - a)), a, .35)

# ducking: keep the glass ring and the silence clean
env = np.ones(n)
def duck(a, b, lvl):
    i, j = int(a * SR), int(b * SR); env[i:j] = np.minimum(env[i:j], lvl)
duck(16.2, 18.6, 0.)          # music silence while he peers through the glass
duck(42.0, 43.8, .0)          # only the TINNN
mix = mus * env + sfx
mix[:int(.02 * SR)] *= np.linspace(0, 1, int(.02 * SR))
mix *= np.clip((DUR - np.arange(n) / SR) / .4, 0, 1)
mix = np.tanh(mix * .9); mix /= np.max(np.abs(mix)) + 1e-9; mix *= .9
st = np.stack([mix, np.roll(mix, 60)], 1)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('wrote', sys.argv[1], 'steps', len(EV['steps']), 'rolls', len(EV['rolls']))
