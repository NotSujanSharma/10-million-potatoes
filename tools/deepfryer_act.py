"""What the deep fryer does, in numbers only: how big it is, how its lifts move the baskets, how the fries jump in them, how hard each vat boils.
Metres in its own space: it stands on the ground at the origin, x right, y away from whoever fries, z up. Its measures are those of a Pitco floor fryer, two of them side by side.
Two clips, as src/world/sitter.gd wants them: in WORK the left basket fries and the right one hangs and drips; its lift gives the left one a shake.
In LOOK the right one goes down into the oil, boils up, comes out again and is shaken."""
import math, numpy as np
from pan_act import ease, curve, turn
FPS, WORK, LOOK, MIX = 24., 216, 168, 14       # MIX: over so many frames the end of the round melts into its beginning (tools/deepfryer_grade.py)
W, FRONT, BACK, DECK, TOP = .80, -.42, .30, .864, 1.17      # width, front, back of the cabinet, height of the deck and of the flue
VAT, HALF, OPEN, SLOPE = (-.196, .196), .166, (-.305, .195), .10       # the middle of each vat, half its width, from where to where it is open, how far its front leans
OIL = .803                                     # how high the oil stands
BASKET = (.288, .362, .128); BY = -.008        # width, length, depth; its middle
DOWN, UP = .694, .212                          # its bottom when it fries, and how much higher it hangs
FRIES, THICK, LONG_ = (225, 300), .0118, (.066, .128)
SHAKE = 98                                     # when in the round the left one is shaken
# seconds: height above DOWN, nod in degrees
DIP = [(0, UP, 0), (.22, UP, 0), (.32, UP + .003, .3), (.75, UP * .52, -.4), (1.22, .010, 0), (1.42, 0, 0), (4.10, 0, 0), (4.22, -.002, 0), (4.70, UP * .50, .5), (5.12, UP - .004, 0), (5.24, UP + .005, -.5), (5.36, UP, 0), (5.44, UP + .026, 1.3), (5.54, UP - .003, -1.2), (5.64, UP + .025, 1.2), (5.74, UP - .003, -1.), (5.84, UP + .019, .8), (5.94, UP - .001, -.5), (6.06, UP + .003, .2), (6.18, UP, 0), (7.1, UP, 0)]
JOG = [(0, 0, 0), (.30, .072, .3), (.40, .050, -1.), (.50, .078, 1.1), (.60, .050, -1.), (.70, .076, 1.), (.80, .052, -.6), (.90, .060, .2), (1.30, .004, 0), (1.45, 0, 0)]
def pose(side, clip, f):                       # frame (may be a broken number) -> height above DOWN, nod
    if side == 0: return curve(JOG, (f - SHAKE) / FPS)[0] if clip == "work" else np.zeros(2)
    return curve(DIP, f / FPS)[0] if clip == "look" else np.array([UP, 0.])
def basket(side, clip, f): h, a = pose(side, clip, f); m = np.eye(4); m[:3, :3] = turn([1, 0, 0], math.radians(a)); p = np.array([0, BASKET[1] / 2, BASKET[2]]); m[:3, 3] = np.array([VAT[side], BY, DOWN + h]) + p - m[:3, :3] @ p; return m       # it nods about its hooks
def deep(side, clip, f): return float(np.clip((OIL + .020 - DOWN - pose(side, clip, f)[0]) / .085, 0, 1))      # how much of the heap is under
def when(clip, k): return k - LOOK if clip == "look" else k                 # one clock for everything that bubbles: LOOK comes just before the round begins
def boil(side, clip, k):                       # how hard it boils, 0..1
    t = when(clip, k); w = 2 * math.pi * t / WORK; pulse = .06 * math.sin(3 * w + side) + .05 * math.sin(7 * w + 2)
    if side == 0: return float(np.clip(.74 + pulse - .20 * (1 - deep(0, clip, k)), 0, 1))
    if clip == "work": return .07 + .3 * pulse * .3
    s = k / FPS; return float(.07 + ease(s, .95, 1.35) * (1 - ease(s, 4.35, 5.2)) * (.66 + .34 * (1 - ease(s, 1.9, 3.6)) + pulse))
_r = np.random.default_rng(4); _f = _r.normal(0, 9., (3, 8, 2)); _n = _r.choice([4, 5, 7, 9, 11, 13, 16, 19], (3, 8)); _p = _r.uniform(0, 6.283, (3, 8))
def bob(p, k):                                 # the oil jostles what lies at p; after WORK frames it is back where it was
    p = np.asarray(p, float)[..., :2]; w = 2 * math.pi * k / WORK; return np.stack([sum(np.sin(p @ _f[c, i] + _n[c, i] * w + _p[c, i]) for i in range(8)) / 2.8 * (.0028, .0028, .0046)[c] for c in range(3)], -1)
def hops():
    """How far every layer of fries flies up off the one below while its basket is jerked about, for every frame of every clip: a stone on a shaken plate."""
    out = {}; lay = np.linspace(0, 1, 9)
    for side in (0, 1):
        for clip, n in (("look", LOOK), ("work", WORK)):
            sub = 24; dt = 1 / FPS / sub; z = np.array([pose(side, clip, i / sub)[0] for i in range(-1, n * sub + 2)]); acc = np.gradient(np.gradient(z, dt), dt); d = np.zeros(9); v = np.zeros(9); o = np.zeros((n, 9))
            for i in range(n * sub):
                wet = deep(side, clip, i / sub); v += -(9.8 + acc[i + 1] * (.45 + .55 * lay)) * dt * (1 - .75 * wet); v *= 1 - 5. * wet * dt; d += v * dt; hit = d < 0; v = np.where(hit, np.maximum(-.25 * v, 0) * (np.abs(v) > .06), v); d = np.where(hit, 0, d)
                if i % sub == 0: o[i // sub] = np.minimum(d, .030 + .03 * lay)
            out[side, clip] = o
    return out
if __name__ == "__main__":
    h = hops()
    for k, v in h.items(): print(k, "highest hop %.3f, at the end %.4f" % (v.max(), v[-1].max()))
    print("boil", [round(boil(1, "look", k), 2) for k in range(0, LOOK, 12)], [round(boil(0, "work", k), 2) for k in range(0, WORK, 24)]); print("deep", [round(deep(1, "look", k), 2) for k in range(0, LOOK, 8)])
