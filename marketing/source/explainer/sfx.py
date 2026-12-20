"""Synthesise the sound-effects track from sfx.json (event times exported by stage.html)."""
import json, sys, wave
import numpy as np

SR = 48000
rng = np.random.default_rng(7)
base = sys.argv[1]
events = json.load(open(base + '/sfx.json'))
dur = float(sys.argv[2])
out = np.zeros(int(SR * (dur + 1)))

def env(n, a, d):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d)
    return e

def lowpass(x, cutoff):
    # one-pole filter; cutoff may be an array
    y = np.zeros_like(x); a = np.exp(-2 * np.pi * np.asarray(cutoff) / SR) * np.ones_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a[i]) * x[i] + a[i] * acc; y[i] = acc
    return y

def pop():
    n = int(.12 * SR); t = np.arange(n) / SR
    f = 900 * np.exp(-t * 18) + 380
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .002, .035) * .6

def tick():
    n = int(.03 * SR); return rng.standard_normal(n) * env(n, .0005, .006) * .25

def click():
    n = int(.06 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2200 * t) * .3 + rng.standard_normal(n) * .2) * env(n, .0005, .01)

def whoosh(rev=False):
    n = int(.7 * SR); t = np.arange(n) / SR
    shape = np.sin(np.pi * t / t[-1]) ** 2
    cutoff = 300 + 5000 * shape
    x = lowpass(rng.standard_normal(n), cutoff) * shape * .9
    return x[::-1] if rev else x

def boom():
    n = int(1.2 * SR); t = np.arange(n) / SR
    f = 120 * np.exp(-t * 3) + 45
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .004, .35)
    shimmer = lowpass(rng.standard_normal(n), 3000) * env(n, .002, .25) * .25
    return (body * .9 + shimmer)

def chime():
    n = int(1.0 * SR); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * w for f, w in [(1318.5, .5), (1975.5, .3), (2637, .15)])
    y = np.zeros(n); d = int(.09 * SR)
    y += x * env(n, .002, .25); y[d:] += (np.sin(2 * np.pi * 1760 * t) * env(n, .002, .3))[:n - d] * .4
    return y * .35

GEN = {'pop': pop, 'tick': tick, 'click': click, 'whoosh': whoosh, 'whooshrev': lambda: whoosh(True), 'boom': boom, 'chime': chime}
cache = {}
for e in events:
    k = e['type']
    if k not in cache: cache[k] = GEN[k]()
    s = cache[k] * e['gain']
    start = int(e['t'] * SR) - (int(.55 * SR) if k == 'whooshrev' else 0)
    start = max(0, start)
    out[start:start + len(s)] += s[:len(out) - start]

out = out[:int(SR * dur)]
out = out / max(1e-9, np.max(np.abs(out))) * .7
pcm = (np.stack([out, out], 1) * 32767).astype('<i2')
with wave.open(base + '/audio/sfx.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('events', len(events), 'seconds', dur)
