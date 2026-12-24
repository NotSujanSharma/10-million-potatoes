"""Synthesises every sound in the game from scratch. usage: audio.py [sfx|kitchen|factory|space|finale|peeling ...]"""
import numpy as np, subprocess, sys, os, wave
SR = 44100; OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "audio")
rng = np.random.default_rng(7)
T = lambda d: np.arange(int(d * SR)) / SR
hz = lambda n: 440 * 2 ** ((n - 69) / 12)
def filt(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    if lo: X *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi: X *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X, len(x))
def noise(d, lo=None, hi=None): return filt(rng.standard_normal(int(d * SR)), lo, hi)
def env(n, a=.005, k=6.): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-k * t)
def fade(x, a=.004, r=.02): x = x.copy(); n = int(a * SR); x[:n] *= np.linspace(0, 1, n); n = int(r * SR); x[-n:] *= np.linspace(1, 0, n); return x
def tone(f, d, k=6, h=(1, .4, .2, .1), a=.004):
    t = T(d); return sum(A * np.sin(2 * np.pi * f * (i + 1) * t) for i, A in enumerate(h)) * env(len(t), a, k)
def bell(f, d, k=5): t = T(d); return (np.sin(2*np.pi*f*t) + .5*np.sin(2*np.pi*f*2.76*t)*np.exp(-6*t) + .25*np.sin(2*np.pi*f*5.4*t)*np.exp(-12*t)) * env(len(t), .002, k)
def sweep(f0, f1, d, k=0): t = T(d); f = f0 * (f1 / f0) ** (t / d); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-k * t)
def seq(notes, step, fn, d): 
    out = np.zeros(int((step * len(notes) + d) * SR))
    for i, n in enumerate(notes):
        if n: s = fn(hz(n), d); a = int(i * step * SR); out[a:a + len(s)] += s
    return out
def save(name, x, peak=.8, ogg=False):
    x = np.asarray(x); x = x / (np.abs(x).max() + 1e-9) * peak; ch = 1 if x.ndim == 1 else 2
    p = f"{OUT}/{name}.wav"
    with wave.open(p, "wb") as w: w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
    if ogg: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-c:a", "libvorbis", "-q:a", "4", f"{OUT}/{name}.ogg"], check=True); os.remove(p)
    print("AUDIO", name, round(len(x) / SR, 2), "s")

def loopable(x, x_d=.25):
    n = int(x_d * SR); y = x[n:].copy(); w = np.linspace(0, 1, n); y[-n:] = y[-n:] * (1 - w) + x[:n] * w; return y
def sfx():
    n = noise(1.25, 900, 6500); t = T(1.25); save("peel_loop", loopable(n * (.65 + .35 * np.sin(2 * np.pi * 14 * t) * np.sin(2 * np.pi * 5.2 * t)) + .25 * noise(1.25, 200, 700)), .6)
    n = noise(3.25, 1800, 9000); pops = np.zeros(len(n))
    for a in rng.integers(0, len(n) - 900, 130): pops[a:a + 800] += rng.uniform(.4, 2.2) * rng.standard_normal(800) * np.exp(-np.arange(800) / 110)
    save("sizzle_loop", loopable(n * .35 + filt(pops, 1000, 8000)), .5, True)
    save("pop", fade(sweep(260, 780, .11, 14) + .3 * noise(.11, 800, 5000) * env(int(.11 * SR), .001, 40)), .8)
    save("chop", fade(noise(.12, 500, 6000) * env(int(.12 * SR), .001, 38) + 1.2 * sweep(240, 90, .12, 26)), .8)
    save("splat", fade(noise(.2, 150, 2200) * env(int(.2 * SR), .002, 22) + sweep(180, 60, .2, 16)), .75)
    x = np.zeros(int(.4 * SR)); a = bell(1568, .3, 14); b = bell(2093, .32, 12); x[:len(a)] += a; o = int(.055 * SR); x[o:o + len(b)] += b; save("coin", fade(x), .6)
    save("buy", fade(np.concatenate([tone(523, .06, 14), tone(784, .2, 14)]) + 0), .65); save("click", fade(sweep(900, 500, .04, 60)), .5); save("deny", fade(np.concatenate([tone(196, .09, 8, (1, .6, .5, .4)), tone(155, .17, 10, (1, .6, .5, .4))])), .5)
    save("achieve", seq([72, 76, 79, 84], .085, lambda f, d: bell(f, d, 4), .9), .7); save("golden", seq([84, 88, 91, 96, 100, 103], .055, lambda f, d: bell(f, d, 5), .9), .6)
    save("perfect", seq([79, 83, 86, 91], .05, lambda f, d: bell(f, d, 7), .5), .6); save("order", seq([88, 88, 0, 88], .09, lambda f, d: bell(f, d, 8), .5), .55)
    br = lambda f, d: tone(f, d, 2.2, (1, .8, .6, .45, .3, .2), .02); save("era", sum(np.pad(seq(a, .16, br, 1.1), (0, 0)) for a in ([60, 64, 67, 72, 0, 72], [64, 67, 72, 76, 0, 76], [48, 48, 55, 60, 0, 60])) , .75)
    w = sweep(90, 1400, 1.5) * np.linspace(0, 1, int(1.5 * SR)) * .4 + noise(1.5, 300, 5000) * np.linspace(0, .5, int(1.5 * SR)) ** 2; save("prestige", fade(np.concatenate([w, bell(1046, 1.4, 3) + bell(784, 1.4, 3) + bell(523, 1.4, 3)])), .75)
    t = T(1.3); save("frenzy", fade(sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .5 * np.minimum(1, t * 1.6))) / SR) for f in (220, 277, 330)) * np.minimum(1, t * 9) * np.exp(-1.4 * t)), .6)
    save("boom", fade(sweep(120, 32, 1.4, 2.6) + .5 * noise(1.4, 40, 900) * env(int(1.4 * SR), .002, 4)), .9); save("thud", fade(sweep(150, 55, .14, 22)), .6)
    # roller shutter: slats clattering past the drum, then the rail hitting the sill
    n = int(1.05 * SR); x = np.zeros(n); k = 0.
    while k < .84:
        d = .05; hit = noise(d, 700, 5200) * env(int(d * SR), .001, 95) + .8 * bell(310 + 60 * rng.random(), d, 60)[:int(d * SR)]; a = int(k * SR); x[a:a + len(hit)] += hit * (.55 + .45 * rng.random()); k += .020 + .016 * abs(k / .42 - 1)
    a = int(.86 * SR); hit = sweep(140, 48, .19, 18) * 1.5 + noise(.19, 120, 1800) * env(int(.19 * SR), .001, 26); x[a:a + len(hit)] += hit[:n - a]; save("shutter", fade(x + .12 * noise(1.05, 60, 400)[:n]), .6)
    # till printer: seven quick line feeds
    x = np.zeros(int(.62 * SR))
    for i in range(7):
        d = .055; hit = noise(d, 1800, 7000) * env(int(d * SR), .001, 48) * (.7 + .3 * np.sign(np.sin(2 * np.pi * 190 * T(d)))); a = int(i * .08 * SR); x[a:a + len(hit)] += hit
    save("print", fade(x), .4)

def peeling():   # the close-up sounds of the blade: bite, crackle of the skin, tear, blade flipping over, peel landing
    n = int(.075 * SR); save("nick", fade(noise(.075, 1600, 8000) * env(n, .0008, 85) + .7 * sweep(420, 150, .075, 45) + .5 * noise(.075, 300, 1200) * env(n, .004, 50)), .7)
    n = int(.11 * SR); t = T(.11); save("snip", fade(noise(.11, 2200, 9500) * (t / .11) ** 1.6 * (t < .072) * 1.1 + noise(.11, 500, 3500) * env(n, .001, 55) * .5 + .35 * sweep(700, 220, .11, 40), .003, .03), .6)
    n = int(.2 * SR); save("flop", fade(noise(.2, 120, 1500) * env(n, .003, 30) + .8 * sweep(170, 62, .2, 24) + .25 * noise(.2, 1500, 5000) * env(n, .001, 70)), .7)
    save("swivel", fade(.6 * bell(3900, .05, 95)[:int(.05 * SR)] + .5 * noise(.05, 2500, 9000) * env(int(.05 * SR), .0006, 150), .0008), .5)
    n = int(2.25 * SR); x = np.zeros(n + 4000)
    for a in np.sort(rng.integers(0, n, 420)): k = int(rng.uniform(120, 900)); x[a:a + k] += rng.uniform(.15, 1.) ** 2 * rng.standard_normal(k) * np.exp(-np.arange(k) / (k * .22))
    save("crisp_loop", loopable(filt(x[:n], 1500, 8500) + .10 * noise(2.25, 2500, 9000)), .6)

def ks(f, d, bright=.5, decay=.996):   # plucked string (vectorised Karplus-Strong, one period per step)
    p = int(SR / f); n = int(d * SR); buf = filt(rng.uniform(-1, 1, p * 4), None, 1200 + 7000 * bright)[:p]; out = np.empty(n + p); i = 0
    while i < n: out[i:i + p] = buf; buf = decay * (.5 * buf + .5 * np.roll(buf, 1)); i += p
    return out[:n] * np.minimum(1, (n - np.arange(n)) / (.03 * SR))
def marimba(f, d): t = T(d); return (np.sin(2*np.pi*f*t) + .35*np.sin(2*np.pi*f*3.98*t)*np.exp(-22*t)) * env(len(t), .003, 6)
def bass(f, d): t = T(d); return np.tanh(1.6 * (np.sin(2*np.pi*f*t) + .3*np.sin(4*np.pi*f*t))) * env(len(t), .006, 3) * np.minimum(1, (d - t) / .03)
def pad(f, d):
    t = T(d); e = np.minimum(1, t / (d * .3)) * np.minimum(1, (d - t) / (d * .3)); return sum(np.sin(2*np.pi*f*k*(1+c)*t + c * 900) / k for k in (1, 2, 3) for c in (-.003, 0, .0035)) * e
def lead(f, d): t = T(d); v = f * (1 + .005 * np.sin(2*np.pi*5.5*t) * np.minimum(1, t * 3)); ph = 2*np.pi*np.cumsum(v)/SR; return (np.sin(ph) + .3*np.sin(2*ph) + .15*np.sin(3*ph)) * np.minimum(1, t/.03) * np.minimum(1, (d-t)/.06)
KICK = sweep(140, 45, .22, 16); HAT = noise(.05, 6000) * env(int(.05*SR), .001, 80) * .35; SNARE = (noise(.16, 900, 8000) * .5 + sweep(220, 150, .16, 12) * .5) * env(int(.16*SR), .001, 18); SHAK = noise(.07, 4500, 11000) * np.hanning(int(.07 * SR)) * .3
class Song:
    def __init__(s, bpm, bars): s.b = 60 / bpm; s.n = int(bars * 4 * s.b * SR); s.x = np.zeros((s.n + SR * 5, 2))
    def add(s, beat, y, g=1., p=0.): a = int(beat * s.b * SR); y = y * g; s.x[a:a+len(y), 0] += y * (1 - max(0, p)); s.x[a:a+len(y), 1] += y * (1 + min(0, p))
    def done(s, name, wet=.18):
        x = s.x; r = x.copy()
        for d, g in ((.031, .5), (.047, .42), (.083, .33), (.131, .25), (.21, .16)): k = int(d * SR); r[k:] += x[:-k, ::-1] * g
        x = x * (1 - wet) + r * wet; y = x[:s.n].copy(); tail = x[s.n:]; y[:len(tail)] += tail   # wrap the tail so the loop is seamless
        save(name, np.tanh(y / np.abs(y).max() * 1.3), .72, True)
CH = dict(C=(48, 52, 55), F=(53, 57, 60), G=(55, 59, 62), Am=(57, 60, 64), Dm=(50, 53, 57), Em=(52, 55, 59), E=(52, 56, 59), Bb=(58, 62, 65), D7=(50, 54, 60), Ab=(56, 60, 63), Eb=(51, 55, 58), Cm=(48, 51, 55), Fm=(53, 56, 60), Gm=(55, 58, 62))
def melody(s, bars, chords, scale, fn, g, dens=.62, seed=1, octv=72, step=.5, p=.15):
    r = np.random.default_rng(seed); motif = [(r.random() < dens, int(r.integers(-2, 3))) for _ in range(int(4 / step) * 2)]; cur = 0
    for b in range(bars):
        c = CH[chords[b % len(chords)]]; k = int(4 / step)
        for i in range(k):
            on, mv = motif[(b % 2) * k + i]
            if b % 8 == 7 and i > k // 2: continue
            if not on: continue
            cur = max(-3, min(7, cur + mv)); n = octv + scale[cur % len(scale)] + 12 * (cur // len(scale))
            if i % (k // 2) == 0: n = min((q + 12 * o for q in c for o in range(1, 4)), key=lambda z: abs(z - n)); cur = min(range(-3, 8), key=lambda z: abs(octv + scale[z % len(scale)] + 12 * (z // len(scale)) - n))
            s.add(b * 4 + i * step, fn(hz(n), step * s.b * 1.7), g, p)
def kitchen():   # sunny ukulele shuffle
    s = Song(112, 24); prog = ["C", "Am", "F", "G", "C", "Am", "Dm", "G", "F", "C", "F", "C", "Dm", "G", "C", "G"]; r = np.random.default_rng(3)
    for b in range(24):
        c = CH[prog[b % 16]]
        for i, (o, up) in enumerate(((0, 0), (1, 0), (1.5, 1), (2.5, 1), (3, 0), (3.5, 1))):
            for j, n in enumerate((c[0] + 12, c[1] + 12, c[2] + 12, c[0] + 24)[::-1 if up else 1]): s.add(b * 4 + o + j * .022, ks(hz(n), .75, .5, .991), .2 if up else .27, -.25)
        s.add(b * 4, bass(hz(c[0] - 12), s.b * 1.4), .34); s.add(b * 4 + 2, bass(hz(c[2] - 24), s.b * 1.2), .3)
        for i in range(8): s.add(b * 4 + i * .5 + (.04 if i % 2 else 0), SHAK, .5 if i % 2 else .8, .4)
        if b >= 8: s.add(b * 4, KICK, .4); s.add(b * 4 + 2, KICK, .35); [s.add(b * 4 + k, SNARE, .14) for k in (1, 3)]
    melody(s, 24, prog, [0, 2, 4, 7, 9], marimba, .34, .6, 5); s.done("music_kitchen")
def factory():   # funky machine groove
    s = Song(104, 24); prog = ["Am", "Am", "Dm", "Dm", "F", "G", "Am", "E"]
    for b in range(24):
        c = CH[prog[b % 8]]
        for o, n in ((0, 0), (.75, 0), (1.5, 12), (2, 0), (2.75, 7), (3.25, 10), (3.5, 12)): s.add(b * 4 + o, bass(hz(c[0] - 24 + n), s.b * .55), .42)
        for o in (0, 1.75, 2.5): s.add(b * 4 + o, KICK, .62)
        for o in (1, 3): s.add(b * 4 + o, SNARE, .42)
        for i in range(16): s.add(b * 4 + i * .25, HAT, (.6, .25, .45, .25)[i % 4], .35)
        for o in (.5, 1.5, 2.5, 3.25): [s.add(b * 4 + o, ks(hz(n + 12), .16, .9, .985), .17, -.35) for n in c]
        for i, o in enumerate((0, .5, 1.25, 2, 2.5, 3.5)): b >= 4 and s.add(b * 4 + o, bell(hz(c[i % 3] + 24), .3, 12), .1, .5)
    melody(s, 24, prog, [0, 3, 5, 7, 10], marimba, .3, .5, 9, 69, .5); s.done("music_factory", .14)
def space():   # slow drifting synths
    s = Song(76, 16); prog = ["F", "C", "Am", "G", "F", "Em", "Dm", "C"]
    for b in range(16):
        c = CH[prog[b % 8]]
        for j, n in enumerate((c[0] - 12, c[1], c[2], c[0] + 12)): s.add(b * 4, pad(hz(n), 4.8 * s.b), .085, (j - 1.5) * .3)
        for i in range(8): s.add(b * 4 + i * .5, bell(hz(c[(i * 2) % 3] + 24 + 12 * (i % 2)), .9, 5), .09, .6 if i % 2 else -.6)
        s.add(b * 4, bass(hz(c[0] - 24), s.b * 3), .3); s.add(b * 4, KICK, .3); s.add(b * 4 + 2.5, KICK, .2); [s.add(b * 4 + k, HAT, .18, .3) for k in (1, 2, 3)]
    melody(s, 16, prog, [0, 2, 4, 7, 9], lead, .13, .42, 21, 72, 1.); s.done("music_space", .4)
def finale():   # hymn to the last potato
    s = Song(66, 8); prog = ["C", "G", "Am", "F", "C", "F", "G", "C"]; mel = [67, 72, 71, 74, 72, 76, 72, 69, 67, 72, 77, 76, 74, 71, 72, 0]
    for b in range(8):
        c = CH[prog[b]]
        for j, n in enumerate((c[0] - 12, c[0], c[1], c[2], c[0] + 12)): s.add(b * 4, pad(hz(n), 4.5 * s.b), .1, (j - 2) * .25)
        for i in range(8): s.add(b * 4 + i * .5, ks(hz(c[i % 3] + 12 + 12 * (i // 4)), 1.2, .4, .995), .13, -.3)
        for i in (0, 1): mel[b * 2 + i] and s.add(b * 4 + i * 2, lead(hz(mel[b * 2 + i]), 2 * s.b), .2)
    s.done("music_finale", .4)
if __name__ == "__main__":
    for n in sys.argv[1:] or ["sfx", "kitchen", "factory", "space", "finale", "peeling"]: globals()[n]()
