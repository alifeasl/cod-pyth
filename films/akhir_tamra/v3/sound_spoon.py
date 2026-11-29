"""Sound for the 5 s spoon shot. python3 sound_spoon.py out.wav"""
import sys, wave, numpy as np
SR = 44100; DUR = 5.0; n = int(SR * DUR); mix = np.zeros(n); rng = np.random.default_rng(3)
def put(sig, at, g=1.):
    i = int(at * SR); j = min(n, i + len(sig)); mix[i:j] += sig[:j - i] * g
def T(s): return np.arange(int(s * SR)) / SR
def lp(x, a):
    y = np.empty_like(x); s = 0.
    for i in range(len(x)): s += a * (x[i] - s); y[i] = s
    return y
def creak(d=.25, f=180):
    x = T(d); return np.sign(np.sin(2 * np.pi * (f + 40 * np.sin(2 * np.pi * 9 * x)) * x)) * .3 * np.sin(np.pi * x / d) * (.5 + .5 * rng.random(len(x)))
def wood(p=1.):
    x = T(.09); return (np.sin(2 * np.pi * 1300 * p * x) + .3 * np.sin(2 * np.pi * 2900 * p * x)) * np.exp(-x * 70)
def thump():
    x = T(.25); return np.sin(2 * np.pi * np.cumsum(120 * np.exp(-x * 10) + 50) / SR) * np.exp(-x * 14)
def pluck(f, d=.6):
    N = int(SR / f); buf = rng.uniform(-1, 1, N); out = np.empty(int(d * SR)); k = 0
    for i in range(len(out)):
        a = buf[k]; b = buf[(k + 1) % N]; out[i] = a; buf[k] = .996 * .5 * (a + b); k = (k + 1) % N
    return out
def slide(f0, f1, d):
    x = T(d); f = f0 * (f1 / f0) ** (x / d); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * x / d)
def swish(d):
    x = T(d); s = rng.standard_normal(len(x)); s = lp(s, .25) - lp(s, .03); return s * np.minimum(1, x / .04) * np.minimum(1, (d - x) / .1)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
put(creak(.2, 160), .3, .5)                                   # light tug - nothing moves
put(pluck(hz(74), .4), .6, .35)                               # surprise plink
for k, m in enumerate([69, 67, 66]): put(pluck(hz(m), .3), 1.05 + k * .12, .25)   # eye travels down the handle
put(pluck(hz(62), .5), 1.5, .3)                              # suspicion
put(thump(), 2.0, .7); put(thump(), 2.15, .7)                # stomp stomp
x = T(1.0); put(np.sin(2 * np.pi * hz(63) * x) * (.5 + .5 * np.sin(2 * np.pi * 14 * x)) * np.minimum(1, x / .2), 2.6, .18)   # strain tremolo
put(creak(.9, 120), 2.65, .45)
put(wood(2.2), 3.3, .35)                                     # foot leaves the spoon first: tink
put(slide(900, 250, .4), 3.45, .35); put(swish(.5), 3.47, .6)   # then he flies back, spoon in hand
put(thump(), 3.95, .8)                                        # lands on his back
for k, m in enumerate([62, 66, 69, 74]): put(pluck(hz(m), .9), 4.45 + k * .09, .3)   # chuckle
mix = np.tanh(mix * 1.2); mix /= np.max(np.abs(mix)) + 1e-9; mix *= .85
st = np.stack([mix, mix], 1)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok')
