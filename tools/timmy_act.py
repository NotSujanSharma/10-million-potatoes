"""What Cousin Timmy does, frame by frame: where his seat, hands, eyes and feet are. No meshes here, only numbers.
Metres, z up, he looks towards -y, his right hand is at -x. 24 pictures a second. See tools/timmy.py."""
import math, numpy as np
FPS = 24
SIT, PRE = 60, 30; LEAD = SIT + PRE                   # before the first picture he sits down (SIT), then works a moment (PRE) so that his clothes hang as they will
STROKES, BEAT = 9, 21                                 # strokes for one potato, frames for one stroke
PEEL = STROKES * BEAT; SWAP = 84; LOOK = 90           # then the potato goes into the basin and he takes the next; now and then he looks up instead
WORK = PEEL + SWAP                                    # the clip that goes round and round
SEAT = .300
def ease(t): t = np.clip(t, 0, 1); return t * t * t * (t * (6 * t - 15) + 10)
def bump(t, a, b, c, d): return ease((t - a) / max(b - a, 1e-6)) * (1 - ease((t - c) / max(d - c, 1e-6)))
def lerp(a, b, t): return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t
def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-9)
def key(t, *ks):       # smooth way through (time, value) pairs
    ks = sorted(ks, key=lambda k: k[0])
    if t <= ks[0][0]: return np.asarray(ks[0][1], float)
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if t <= b: return lerp(va, vb, ease((t - a) / (b - a)))
    return np.asarray(ks[-1][1], float)
def noise(t, s): return .5 * math.sin(t * 1.0 + s) + .3 * math.sin(t * 2.3 + s * 2.1) + .2 * math.sin(t * 4.1 + s * 3.7)

def sweep(a, b, u, mid=(0, -.22)):        # a look that goes round in front of him, not through him
    p, q = a[:2] - mid, b[:2] - mid; th = [math.atan2(v[0], -v[1]) for v in (p, q)]; w = th[0] * (1 - u) + th[1] * u; r = np.linalg.norm(p) * (1 - u) + np.linalg.norm(q) * u; return np.array([mid[0] + r * math.sin(w), mid[1] - r * math.cos(w), a[2] * (1 - u) + b[2] * u])
HOLD = np.array([.012, -.385, .535])                  # where he holds the potato
LONG = unit([.16, -.80, -.42])                        # the potato's long axis: away from him and down
CRATE = np.array([.45, -.12, .44]); BASIN = np.array([-.42, -.34, .42])     # raw ones on his left, the basin on his right
"""One potato, `f` counting from its first stroke. Everything closes: the last frame leads into the first."""
def work(f):
    s = f / FPS; w = 2 * math.pi * f / WORK; d = {}
    n = min(f / BEAT, STROKES); i = int(n) if n < STROKES else STROKES; u = n - i if n < STROKES else 0.     # which stroke, and how far
    pull = ease((u - .12) / .52) if f < PEEL else 0.; back = ease((u - .68) / .32); on = bump(u, .02, .12, .62, .74) if f < PEEL else 0.
    k = pull - back                                   # 0 at the far end of the potato, 1 at the near end
    d["done"] = i + (np.clip((u - .12) / .52, 0, 1) if f < PEEL else 0.); d["turn"] = -(i + ease((u - .70) / .26)) * 2 * math.pi / STROKES if f < PEEL else -2 * math.pi
    d["on"] = on; q = f - PEEL                        # frames since the last stroke
    live = np.array([.004 * math.sin(2 * w), .005 * math.sin(3 * w + 1), .006 * math.sin(3 * w)])
    hold = HOLD + live + np.array([.0, .010, .006]) * k * on
    d["blade"] = hold + LONG * (.058 - .116 * k) + np.array([0, .25, .97]) * (.040 * math.sqrt(max(.08, 1 - ((.058 - .116 * k) / .070) ** 2)) * .88 + .002 + .035 * bump(u, .60, .76, .84, 1.0)) if f < PEEL else hold
    d["hold"] = hold; d["see"] = "potato"
    d["breath"] = math.sin(2 * math.pi * f / (WORK / 3.)); d["lean"] = .02 * math.sin(w) + .018 * k * on; d["side"] = .02 * math.sin(w + 1.); d["head"] = np.array([.03 * math.sin(2 * w + .5) - .02 * k * on, .03 * math.sin(w + 2) + .012 * on, .04 * math.sin(2 * w)])
    d["gaze"] = hold; d["grip"] = 1.; d["tool"] = 1.; d["spud"] = 1.; d["smile"] = .25; d["tap"] = max(0., math.sin(2 * math.pi * f / 12.)) * bump(f, 40, 52, 112, 124)
    d["left"] = hold; d["right"] = None; d["palm"] = 0.; d["reach"] = 0.          # palm: 0 up, 1 down; reach: -1 over the basin, 1 over the crate
    if q >= 0:
        # look it over, lean across and let it into the basin, reach for the next one
        t = q / SWAP; end = np.array([0, .25, .97]) * .031; over = BASIN + [.05, 0, .10]; box = CRATE + [-.05, -.03, .010]
        d["left"] = key(t, (0., hold), (.10, HOLD + [0, .02, .05]), (.15, HOLD + [0, .02, .05]), (.33, over + [0, 0, .05]), (.40, over), (.45, over + [.01, 0, .02]), (.70, box + [0, 0, .06]), (.75, box), (.81, box + [0, 0, .08]), (1., hold))
        d["palm"] = bump(t, .16, .33, .82, .98); d["reach"] = bump(t, .50, .68, .80, .97) - bump(t, .12, .31, .44, .56)
        d["carry"] = t < .40 or t > .75; d["new"] = t > .60; d["fall"] = float(np.clip((t - .40) / .06, 0, 1)) if t < .60 else 0.; d["drop"] = over
        d["grip"] = 1 - .6 * bump(t, .35, .42, .66, .76); d["done"] = STROKES if t < .60 else 0.; d["turn"] = -2 * math.pi if t < .60 else 0.
        d["side"] += -.15 * bump(t, .14, .33, .43, .56) + .16 * bump(t, .50, .70, .78, .97); d["lean"] += -.05 * bump(t, .02, .12, .16, .3) + .03 * bump(t, .55, .70, .78, .95)
        d["head"] = d["head"] * (1 - bump(t, .05, .2, .8, 1.)) + np.array([-.10 * bump(t, .0, .1, .15, .26), .0, .0]); d["gaze"] = key(t, (0., hold), (.14, hold), (.30, BASIN + [0, 0, .1]), (.42, BASIN + [0, 0, .1])) if t < .42 else key(t, (.78, CRATE), (1., hold)) if t > .72 else sweep(BASIN + [0, 0, .1], CRATE, float(ease((t - .42) / .30))); d["smile"] = .25 + .3 * bump(t, .02, .12, .3, .5)
        rest = np.array([-.115, -.265, .50]); d["blade"] = key(t, (0., HOLD + LONG * .058 + end), (.12, rest + [.02, -.05, .03]), (.28, rest), (.82, rest), (1., HOLD + LONG * .058 + end)) + live
    d["blink"] = max(bump((f - c) / FPS, 0, .07, .10, .22) for c in (31, 88, 139, PEEL + 22, PEEL + 48))
    d["still"] = 0.; return d
"""He stops, looks up at you, blows the hair off his face with a grin and goes back to it. Starts and ends like the first frame of work()."""
def look(f):
    d, b = work(0), work(0); s = f / FPS; t = f / LOOK; up = bump(t, .04, .24, .74, .96); w = 2 * math.pi * f / LOOK
    d["breath"] = math.sin(2 * w); d["hold"] = b["hold"] + np.array([.0, .02, -.035]) * up + live0(w); d["left"] = d["hold"]; d["blade"] = b["blade"] + np.array([-.055, .03, -.02]) * up + live0(w)
    d["gaze"] = lerp(b["gaze"], [1.9, -4.6, 2.2], up); d["lean"] = b["lean"] - .13 * up; d["head"] = b["head"] * (1 - up) + np.array([.02 * math.sin(3 * w) * up, .10 * up + .03 * math.sin(2 * w) * up, .0]); d["smile"] = .25 + 1.0 * bump(t, .16, .34, .72, .92); d["on"] = 0.
    d["blink"] = max(bump(s, c, c + .07, c + .10, c + .22) for c in (.30, 1.35, 2.75, 2.75 + .32)); d["tap"] = 0.; d["side"] = b["side"] + .035 * up; return d
def live0(w): return np.array([.004 * math.sin(w), .005 * math.sin(2 * w), .006 * math.sin(w)])
def act(clip, f): return work(f % WORK) if clip == "work" else look(f)
CLIPS = {"work": WORK, "look": LOOK}
