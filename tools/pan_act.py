"""What the frying pan does, in numbers only: how it moves on its trivet, how the oil swings in it, how the fries jostle.
Metres in its own space, as in tools/timmy_set.py: the middle of the fire is the origin, x right, y away from the camera, z up.
Two clips, as src/world/sitter.gd wants them: WORK goes round and round (it fries, and gives itself a shake half way), LOOK is the toss."""
import math, numpy as np
FPS, WORK, LOOK, MIX = 24., 192, 96, 14        # MIX: over so many frames the end of the round melts into its beginning (tools/pan_grade.py)
SHAKE = 92                                    # when in the round the shake comes
HANDLE = math.radians(-24.); H = np.array([math.cos(HANDLE), math.sin(HANDLE), 0.]); SIDE = np.array([-H[1], H[0], 0.])      # where the handle points; and the axis the pan tips about: + is the far rim up
SEAT = .372                                   # how high the trivet holds it
# the pan from the inside, from the middle outwards: radius, height above its seat
INNER = np.array([(0, .013), (.270, .013), (.292, .017), (.305, .028), (.352, .092), (.372, .116)]); RIM, DEEP = .378, .118
OIL = .046                                    # how high the oil stands
FRIES, THICK, LONG_ = 138, .0200, (.100, .155)

def ease(x, a=0., b=1.): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def curve(keys, t):            # through every key without overshooting between them
    k = np.array(keys, float); x, y = k[:, 0], k[:, 1:]; t = np.clip(np.atleast_1d(np.asarray(t, float)), x[0], x[-1]); h = np.diff(x)[:, None]; d = np.diff(y, axis=0) / h; m = np.zeros_like(y); same = d[1:] * d[:-1] > 0; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    with np.errstate(divide="ignore", invalid="ignore"): m[1:-1] = np.where(same, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0.)
    i = np.clip(np.searchsorted(x, t, "right") - 1, 0, len(x) - 2); u = ((t - x[i]) / h[i, 0])[:, None]; H_ = h[i]
    return (2 * u ** 3 - 3 * u ** 2 + 1) * y[i] + (u ** 3 - 2 * u ** 2 + u) * H_ * m[i] + (-2 * u ** 3 + 3 * u ** 2) * y[i + 1] + (u ** 3 - u ** 2) * H_ * m[i + 1]
# seconds: slide along the handle, lift, far rim up in degrees, lean to the side in degrees
TOSS = [(0, 0, 0, 0, 0), (.16, .016, 0, .6, 0), (.36, -.050, .012, -6.5, .6), (.39, -.050, .018, -7.0, .6), (.52, .012, .160, 11.0, -.8), (.62, .030, .156, 10.0, -1.0), (.86, .018, .102, 4.5, -.4), (1.02, .008, .070, 1.0, 0), (1.20, 0, .0, -2.2, .9), (1.29, .002, .014, 1.6, -1.1), (1.38, .001, .001, -.9, .7), (1.47, 0, .006, .5, -.4), (1.56, 0, 0, -.2, .15), (1.68, 0, 0, 0, 0)]
WAG = [(0, 0, 0, 0, 0), (.08, .024, .003, .8, 0), (.17, -.026, .001, -.8, .5), (.26, .026, .006, 1., -.5), (.35, -.022, .001, -.7, .4), (.44, .016, .004, .5, -.2), (.54, -.006, 0, -.2, 0), (.64, 0, 0, 0, 0)]
def pose(clip, f):             # frame (may be a broken number) -> slide, lift, tip, lean
    t = (f if clip == "look" else f - SHAKE) / FPS; return curve(TOSS if clip == "look" else WAG, t)[0]
def turn(axis, a): x, y, z = axis; c, s = math.cos(a), math.sin(a); k = 1 - c; return np.array([[c + x * x * k, x * y * k - z * s, x * z * k + y * s], [y * x * k + z * s, c + y * y * k, y * z * k - x * s], [z * x * k - y * s, z * y * k + x * s, c + z * z * k]])
def pan(clip, f): s, z, a, b = pose(clip, f); m = np.eye(4); m[:3, :3] = turn(SIDE, math.radians(a)) @ turn(H, math.radians(b)); m[:3, 3] = H * s + [0, 0, SEAT + z]; return m
def inner(z): return np.interp(z, INNER[1:, 1], INNER[1:, 0])              # how wide it is at this height
_r = np.random.default_rng(11); _f = _r.normal(0, 7., (3, 9, 2)); _n = _r.choice([3, 4, 5, 6, 7, 9, 11, 14, 17], (3, 9)); _p = _r.uniform(0, 6.283, (3, 9)); _n2 = _r.choice([23, 29, 34, 41, 47], (3, 9))
def boil(p, k):                # how far the oil moves a fry lying at p, on frame k of the round: it comes back to where it was after WORK frames
    p = np.asarray(p, float)[..., :2]; w = 2 * math.pi * k / WORK; o = [sum(np.sin(p @ _f[c, i] + _n[c, i] * w + _p[c, i]) for i in range(9)) / 3. * (.0030, .0030, .0044)[c] + sum(np.sin(p @ _f[c, i] * 3 + _n2[c, i] * w + _p[c, i] * 2) for i in range(9)) / 3. * (.0008, .0008, .0013)[c] for c in range(3)]; return np.stack(o, -1)
def slosh():                   # the slope of the oil in the pan's own space for every frame of both clips, as a weight on a spring
    out = {}
    for clip, n in (("look", LOOK), ("work", WORK)):
        sub = 20; dt = 1 / FPS / sub; T = np.arange(-2, n * sub + 3); q = np.array([pose(clip, i / sub) for i in T]); x = q[:, 0]; acc = np.gradient(np.gradient(x, dt), dt); lift = np.gradient(np.gradient(q[:, 1], dt), dt); s = np.zeros(2); v = np.zeros(2); o = []
        for i in range(2, len(T) - 3):
            g = max(2.5, 9.8 + lift[i]); want = np.array([-acc[i] / g - math.tan(math.radians(-q[i, 2])), -math.tan(math.radians(q[i, 3]))]); v += (160. * (np.clip(want, -.16, .16) - s) - 9. * v) * dt; s = s + v * dt
            if (i - 2) % sub == 0: o.append(np.clip(s, -.15, .15))
        out[clip] = np.array(o)
    return out
def when(clip, k): return k - LOOK if clip == "look" else k                # one clock for everything that burns and bubbles: the toss comes just before the round begins
