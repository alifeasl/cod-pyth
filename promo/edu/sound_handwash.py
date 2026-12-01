"""Soundtrack for «غسل اليدين»: gentle marimba music, pops on each step, water, a chime when the 20 s timer ends.
   python3 sound_handwash.py out.wav [voiceover.wav]
   If a voiceover file is given (recorded to the timings in voiceover_script.txt) it is mixed on top and the music ducks under it."""
import numpy as np, wave, sys
SR = 44100; DUR = 87.0
N = int(SR * DUR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)
def add(sig, t, g=1., pan=0.):
    i = int(t * SR); j = min(N, i + len(sig))
    if i >= N: return
    s = sig[:j - i] * g
    L[i:j] += s * (1 - max(0, pan)); R[i:j] += s * (1 + min(0, pan))
def env(n, a=.005, r=.3):
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na); e *= np.exp(-np.arange(n) / (SR * r)); return e
def marimba(f, dur=.9):
    n = int(SR * dur); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 18) + .15 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 40)) * env(n, .003, .22)
def bass(f, dur=.8):
    n = int(SR * dur); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env(n, .01, .4)
def pop(f0=900, f1=300, dur=.18):
    n = int(SR * dur); t = np.arange(n) / SR; f = f0 * (f1 / f0) ** (t / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .002, .06)
def chime(f=1568, dur=1.4):
    n = int(SR * dur); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.76 * t)) * env(n, .002, .5)
def water(dur):
    n = int(SR * dur); x = rng.standard_normal(n)
    x = np.convolve(x, np.ones(6) / 6, 'same'); x -= np.convolve(x, np.ones(400) / 400, 'same')   # band-ish
    return x * (1 + .35 * np.sin(2 * np.pi * 7 * np.arange(n) / SR)) * np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (SR * .3))
# ---- music: C D E G A pentatonic, 96 bpm, chords C Am F G
bpm = 96; beat = 60 / bpm
chords = [(261.63, [523.25, 659.25, 783.99]), (220.0, [440.0, 523.25, 659.25]), (174.61, [440.0, 523.25, 698.46]), (196.0, [392.0, 493.88, 587.33])]
pent = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
t = 0.; bar = 0
while t < DUR - 1:
    root, tri = chords[bar % 4]
    add(bass(root / 2, 1.4), t, .20); add(bass(root / 2, 1.4), t + 2 * beat, .14)
    for k in range(8):
        note = tri[k % 3] if k % 2 == 0 else pent[(bar * 3 + k * 5) % len(pent)]
        add(marimba(note), t + k * beat / 2, .07 + .02 * (k % 2 == 0), pan=(-.4 if k % 2 else .4))
    t += 4 * beat; bar += 1
# ---- effects
SC = [0, 6, 14, 22, 28, 67, 73.3, 79.5]
for s in SC: add(pop(700, 1500, .22), s + .05, .22)
for s in (28, 34.5, 41, 47.5, 54, 60.5):
    add(pop(500, 1100, .16), s + .05, .26); add(marimba(1046.5, .6), s + .12, .12)
add(water(4.6), 23.0, .06); add(water(3.2), 67.3, .06)
for k in range(6): add(pop(1800, 700, .1), 25.8 + k * .12, .1)
add(chime(), 85.3, .22); add(chime(2093, 1.6), 85.5, .12)
for k in range(5): add(marimba(pent[k % 6] * 2, .5), 79.8 + k * .12, .07)
# ---- optional voiceover
if len(sys.argv) > 2:
    with wave.open(sys.argv[2]) as w:
        sr = w.getframerate(); ch = w.getnchannels(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    a = a.reshape(-1, ch).mean(1)
    if sr != SR: a = np.interp(np.arange(int(len(a) * SR / sr)) / SR, np.arange(len(a)) / sr, a)
    v = np.zeros(N); v[:min(N, len(a))] = a[:N]
    sm = np.convolve(np.abs(v), np.ones(int(.25 * SR)) / int(.25 * SR), 'same'); duck = 1 - .6 * np.clip(sm / (sm.max() * .15 + 1e-9), 0, 1)
    L *= duck; R *= duck; L += v * .9; R += v * .9
m = max(np.abs(L).max(), np.abs(R).max(), 1e-6); g = .85 / m
out = np.stack([L, R], 1) * g
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype('<i2').tobytes())
print('wrote', sys.argv[1])
