"""What Grandma does, frame by frame: where her hands, eyes and feet are, and how far the chair has rocked. No meshes here, only numbers.
Metres in the space of her chair, z up, she looks towards -y, her right hand is at -x. She is left-handed: the knife is at +x. See tools/grandma.py."""
import math, numpy as np
from timmy_act import ease, bump, lerp, unit, key, noise, sweep, FPS
SIT, PRE = 60, 40; LEAD = SIT + PRE                   # before the first picture she sits down, then works a moment so that her clothes hang as they will
ROCKS = 72                                            # frames for once there and back
PEEL, SWAP = 168, 120; WORK = PEEL + SWAP; LOOK = 2 * ROCKS      # one potato in one long curl, then it goes into the pot and she takes the next; or she looks up
TURNS = 5                                             # round the potato
SEAT = .405; RADIUS = 1.05; SWING = .026              # the chair: its seat, the curve of its rockers, how far it goes
HOLD = np.array([-.010, -.330, .775])                 # where she holds the potato
KNIFE = unit([-.86, -.34, .18])                       # from the handle to the tip
LONG = unit([.90, -.34, .10])                         # its long axis: across in front of her
UP = unit([.10, -.42, .90])                           # on this side of it the knife works
POT = np.array([-.585, -.080, .640]); BASKET = np.array([-.560, -.420, .640])      # both on the little table at her right: peeled ones, raw ones
def rock(f): return SWING * math.sin(2 * math.pi * f / ROCKS)
def rolled(f):        # the chair rolls on its rockers: a 4 x 4 matrix
    a = rock(f); c, s = math.cos(a), math.sin(a); R = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); C = np.array([0, .02, RADIUS]); m = np.eye(4); m[:3, :3] = R; m[:3, 3] = C + [0, -RADIUS * a, 0] - R @ C; return m
def turned(f):        # how far round she is, 0 .. TURNS + 1: thumb after thumb, not like a machine
    if f >= PEEL: return TURNS + 1.
    n = f / (PEEL - 6.) * (TURNS + 1); return min(TURNS + 1., n - .055 * math.sin(2 * math.pi * n * 2))
def work(f):
    s = f / FPS; w = 2 * math.pi * f / WORK; d = {"f": f}; n = turned(f); a = min(1., n / (TURNS + 1.)); push = math.sin(2 * math.pi * n * 2) if f < PEEL else 0.
    live = np.array([.004 * math.sin(2 * w), .005 * math.sin(3 * w + 1), .005 * math.sin(4 * w)]) - np.array([0, 0, 0]); hold = HOLD + live + np.array([0, .002, .003]) * push
    d["turns"] = n; d["along"] = a; r = .036 * math.sqrt(max(.10, 1 - ((a - .5) * 1.86) ** 2)); d["blade"] = hold + LONG * (.047 - .094 * a) + UP * r
    d["hold"] = hold; d["left"] = None; d["right"] = hold; d["grip"] = .94 + .06 * push; d["tool"] = 1.; d["palm"] = 0.; d["reach"] = 0.; d["carry"] = True; d["fall"] = 0.; d["thumb"] = .5 + .5 * push
    d["breath"] = math.sin(2 * math.pi * f / (WORK / 4.)); d["lean"] = .015 * math.sin(w); d["side"] = .02 * math.sin(w + 1.); d["head"] = np.array([.025 * math.sin(2 * w + .5), .03 * math.sin(w + 2), .035 * math.sin(2 * w)])
    d["gaze"] = hold; d["smile"] = .18; d["brow"] = .1; d["purse"] = .25 + .15 * math.sin(3 * w); d["talk"] = 0.; q = f - PEEL
    if q >= 0:       # she turns it once in the light, lets it into the pot, and feels for the next one
        t = q / SWAP; over = POT + [.02, 0, .165]; box = BASKET + [.035, .02, .085]; show = HOLD + [-.02, .0, .05]
        d["right"] = key(t, (0., hold), (.12, show), (.18, show), (.38, over + [0, 0, .035]), (.44, over), (.49, over + [.01, 0, .02]), (.70, box + [0, 0, .05]), (.75, box), (.81, box + [0, 0, .08]), (1., hold))
        d["palm"] = bump(t, .20, .37, .83, .98); d["reach"] = bump(t, .20, .36, .48, .62) * -1. + bump(t, .52, .68, .80, .97)
        d["carry"] = t < .44 or t > .75; d["fall"] = float(np.clip((t - .44) / .06, 0, 1)) if t < .62 else 0.; d["drop"] = over; d["turns"] = TURNS + 1. if t < .62 else 0.; d["along"] = 1. if t < .62 else 0.
        d["grip"] = 1 - .6 * bump(t, .39, .46, .66, .76); d["side"] += -.12 * bump(t, .18, .37, .46, .58) - .13 * bump(t, .52, .70, .78, .97); d["lean"] += .06 * bump(t, .52, .70, .78, .95)
        d["head"] = d["head"] * (1 - bump(t, .05, .2, .8, 1.)); see = POT + [0, 0, .1]; d["gaze"] = key(t, (0., hold), (.12, show), (.17, show), (.33, see), (.46, see)) if t < .46 else key(t, (.46, see), (.64, BASKET + [0, 0, .06]), (.78, BASKET + [0, 0, .06]), (1., hold)); d["smile"] = .18 + .35 * bump(t, .03, .14, .26, .44); d["purse"] *= 1 - bump(t, .0, .1, .8, 1.)
        rest = np.array([.105, -.250, .700]); d["blade"] = key(t, (0., HOLD + LONG * -.047 + UP * .012), (.16, rest), (.80, rest), (1., HOLD + LONG * .047 + UP * .012)) + live; d["thumb"] = 0.
    d["blink"] = max(bump((f - c) / FPS, 0, .08, .12, .27) for c in (24, 93, 141, PEEL + 30, PEEL + 74)); return d
"""She lets the potato sink into her lap, looks at you over her glasses, shakes her head a little at how you do it, and then she smiles after all."""
def look(f):
    d, b = work(0), work(0); t = f / LOOK; up = bump(t, .04, .20, .80, .97); w = 2 * math.pi * f / LOOK; no = bump(t, .22, .28, .44, .52); kind = bump(t, .46, .58, .82, .95); d["f"] = f
    live = np.array([.004 * math.sin(w), .005 * math.sin(2 * w), .005 * math.sin(w)]); d["hold"] = b["hold"] + np.array([.0, .015, -.035]) * up + live; d["right"] = d["hold"]; d["blade"] = b["blade"] + np.array([.045, .02, -.010]) * up + live; d["thumb"] = .5 * (1 - up)
    d["breath"] = math.sin(2 * w); d["gaze"] = lerp(b["gaze"], [1.92, -5.64, 2.64], bump(t, .03, .16, .82, .97)); d["lean"] = b["lean"] - .07 * up
    d["head"] = b["head"] * (1 - up) + np.array([-.05 * up + .05 * bump(t, .56, .62, .66, .74), .07 * kind + .02 * math.sin(2 * w) * up, .085 * math.sin(2 * math.pi * (t - .22) / .115) * no]); d["smile"] = .18 + 1.0 * kind; d["brow"] = .1 + .9 * no; d["purse"] = .25 * (1 - up) + .75 * no; d["blink"] = max(bump(f / FPS, c, c + .08, c + .12, c + .27) for c in (.35, 1.9, 3.35, 5.2)); d["side"] = b["side"] + .02 * up; return d
def act(clip, f): return work(f % WORK) if clip == "work" else look(f)
def at(k): return act("work", k) if k < WORK else act("look", k - WORK)
CLIPS = {"work": WORK, "look": LOOK}
