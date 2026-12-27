"""What the Fry Cart does, in numbers only: its measures, how it rocks on its wobbly wheel, how the wind moves it, what turns and swings.
Metres in its own space: it stands on the ground at the origin, x right, y away from whoever buys, z up.
Two clips, as src/world/sitter.gd wants them. WORK goes round and round: a breeze in the umbrella, the pinwheel, the rack of cartons that turns in its warmer, fries that drip.
In LOOK somebody gives the cart a push: it rolls off, comes back and bumps into its chock, everything rattles, the bell rings, the bulbs flicker, and the basket goes down into the oil, boils up in a cloud of steam and comes out again.
Basket, fries, oil and steam are those of the deep fryer (tools/deepfryer_act.py), a little smaller. WORK and LOOK are equally long, so whatever sways just goes on."""
import math, os, numpy as np
import deepfryer_act as df
from pan_act import ease, curve, turn
FPS, WORK, LOOK, MIX = 24., 216, 216, 14
STILL = bool(os.environ.get("MOON"))            # no wind up there, and everything that swings takes its time
LONG, DEEP, Z0, Z1, TOP = 1.30, .62, .40, .885, .920       # the box: length, depth, bottom and top; and the steel on it
AXLE, BIGR, TREAD = -.385, .245, .365           # the big wheels: where along the cart, how big, how far out
CAST, SMALL = .500, .078                        # the casters at the other end. The one in front wobbles
POLE = np.array([-.135, .215, 0.]); RIM, APEX, REACH = 1.715, 1.985, .900      # the umbrella: its pole, how high its edge and its tip are, how far its ribs reach
VAT = np.array([-.430, -.010]); FIT = .82       # where the fry well is, and how much smaller than the deep fryer's
WARM = np.array([.165, .070]); WARMER = (.400, .340, .430)      # the glass warmer: middle, and width, depth, height
SIGN = np.array([.4585, -DEEP / 2 - .0165, .640]); SIGN_W, SIGN_H = .262, .196      # the enamel plate with the number on it: the game writes it
LEAD = LOOK - df.LOOK                           # so long after the push the basket sets off
def when(clip, k): return k - LOOK if clip == "look" else k       # one clock for both: LOOK comes just before the round begins
def fry(clip, k): return ("look", max(0., k - LEAD)) if clip == "look" else ("work", k)      # the same moment on the deep fryer's clock
def gas(clip, k): return when(clip, k)
# what hits it, in seconds of LOOK, and how hard: the push; the chock; the basket that drops, comes up, and is shaken
B = LEAD / FPS; HITS = [(.04, 1.), (1.86, .55), (B + 1.40, .10), (B + 5.22, .16)] + [(B + q, .20) for q in (5.46, 5.66, 5.86)]
def ring(clip, k, f, tau, phase=0., hits=HITS):       # something that swings f times a second and calms down within tau, after everything that hit it
    if clip != "look": return 0.
    if STILL: f, tau = f * .48, tau * 1.5
    t = k / FPS; s = sum(a * math.exp(-(t - t0) / tau) * math.sin(2 * math.pi * f * (t - t0) + phase * min(1, (t - t0) * 9)) for t0, a in hits if t > t0); return s * float(1 - ease(t, 8.0, 8.9))
_r = np.random.default_rng(3)
def wind(clip, k, seed=0):      # -1..1, round after round the same
    if STILL: return 0.
    r = np.random.default_rng(70 + seed); w = 2 * math.pi * when(clip, k) / WORK; return sum(a * math.sin(n * w + p) for n, a, p in zip((1, 2, 3, 5, 7), (.34, .30, .22, .14, .10), r.uniform(0, 6.283, 5)))
def gust(clip, k): return .62 + .38 * wind(clip, k, 9) if not STILL else 0.
PUSH = [(0, 0), (.10, .024), (.52, .138), (.72, .145), (1.30, .072), (1.86, 0), (2.02, .013), (2.24, 0), (9, 0)]      # how far it rolls. The wheel comes back to the chock behind it
SLIDES = (0., .036, .073, .109, .145)           # where on its way its shadow is photographed: the game goes over from one to the next
def roll(clip, k): return float(curve(PUSH, k / FPS)[0][0]) if clip == "look" else 0.
def mat(R=None, at=(0, 0, 0), about=(0, 0, 0)): m = np.eye(4); R = np.eye(3) if R is None else R; c = np.asarray(about, float); m[:3, :3] = R; m[:3, 3] = np.asarray(at, float) + c - R @ c; return m
def body(clip, k):               # it rocks about its big wheels: the wobbly end hops; and it leans a little to and fro
    hop = abs(ring(clip, k, 1.75, .55)) * .032 + ring(clip, k, 5.5, .22) * .007; lean = ring(clip, k, 2.3, .60, .6) * .017 + wind(clip, k, 1) * .0016
    return mat(turn([1, 0, 0], lean) @ turn([0, 1, 0], -hop), (roll(clip, k), 0, 0), (AXLE, 0, BIGR))
def wheel(clip, k): return roll(clip, k) / BIGR
def caster(i, clip, k):          # how far it is turned about its post, and how far it has rolled. The front one shimmies
    s = ring(clip, k, 6.5, .60, .9) * .50 if i == 0 else 0.; return (.42 if i == 0 else -.20) + s, roll(clip, k) / SMALL
def canopy(clip, k):             # the umbrella on its pole
    ax = wind(clip, k, 2) * .024 + ring(clip, k, 1.35, 1.0, .4) * .050; ay = wind(clip, k, 3) * .036 + ring(clip, k, 1.45, 1.1) * .080; return mat(turn([1, 0, 0], ax) @ turn([0, 1, 0], ay), about=(POLE[0], POLE[1], TOP))
def cloth(a, s, clip, k):        # how far the canvas stands off its rest at angle a and s from the tip (0) to the rim (1); and how far out the valance swings
    w = 2 * math.pi * when(clip, k) / WORK; g = gust(clip, k); j = ring(clip, k, 2.6, .8, .5); a = np.asarray(a, float)
    puff = (.0150 * g * (1 + .8 * np.sin(5 * w - 1.0 * a + .6)) + .0070 * g * np.sin(11 * w - 3 * a) + .022 * j) * s
    val = g * (.30 * np.sin(8 * w - 2 * a) + .24 * np.sin(13 * w - 5 * a + 1.3) + .17 * np.sin(21 * w + 7 * a + .4) + .16 * np.sin(17 * w - 11 * a)) + 1.1 * ring(clip, k, 1.9, .8) * np.cos(a) + .5 * ring(clip, k, 3.1, .6, .7) * np.sin(2 * a); return puff, val
def pinwheel(clip, k):           # seven times round, faster when it blows
    if STILL: return .35 + .9 * ring(clip, k, .8, 1.2)
    w = 2 * math.pi * when(clip, k) / WORK; return 7 * w + 1.5 * math.sin(w + .4) + .7 * math.sin(2 * w + 2.) + 2.4 * ring(clip, k, .5, 1.)
def rack(clip, k): return 2 * math.pi * when(clip, k) / WORK      # the cartons go round once
def bell(clip, k): return ring(clip, k, 2.4, 1.25) * .80 + wind(clip, k, 4) * .06
def clapper(clip, k): return -ring(clip, k, 2.4, 1.25, .9) * .85 + wind(clip, k, 5) * .03
def bulb(i, clip, k): return ring(clip, k, 1.7 + .13 * (i % 4), 1.1, i * .8) * .42 + wind(clip, k, 20 + i) * .17, ring(clip, k, 1.6 + .11 * (i % 3), 1.1, i * 1.7) * .36 + wind(clip, k, 40 + i) * .15
def lit(i, clip, k):             # how bright each bulb is: every fourth one is out, and the dark runs round. A push, and the contacts are loose for a moment
    t = (when(clip, k) / 9. - i) % 4.; b = 1 - .86 * float(ease(t, 0., .35) * (1 - ease(t, .95, 1.6))); s = k / FPS
    if clip == "look" and (s < 1.0 or 1.86 < s < 2.3): b *= .12 + .88 * (math.sin(s * 71. + i * 2.4) + .8 * math.sin(s * 47. + i * 5.1) > -.25)
    return b
def well(): m = np.eye(4) * FIT; m[3, 3] = 1; m[:3, 3] = np.array([VAT[0], VAT[1], TOP]) - FIT * np.array([df.VAT[1], df.BY, df.DECK]); return m      # from the deep fryer's space to the cart's
if __name__ == "__main__":        # what the game has to know: where the body is on every picture, so that the number on its plate goes along
    import sys
    q = [body("work", k) for k in range(WORK)] + [body("look", k) for k in range(LOOK)]; print("hop up to %.3f degrees, rolls %.3f m" % (math.degrees(max(math.asin(abs(m[0, 2])) for m in q)), max(abs(m[0, 3]) for m in q)))
