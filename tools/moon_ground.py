"""The ground of the Moon behind the third location, as heights: numbers only, no Blender. tools/moon.py makes a place of it.
python3 tools/moon_ground.py <folder with the scans, see tools/moon_get.py> <out folder> [coarse=1]
near.npy, far.npy    (4, rows, columns): x, y, z in metres and how much a spot has been walked and driven on. Seen from the game's camera
                     the rows and columns are as wide as a dot of the picture, so every bootprint near the stall is real geometry.
Craters follow the size distribution counted on the maria, soil, bootprints and wheel tracks are scans from Poly Haven at their true height,
the mountains on the horizon are the foot of Mons Hadley as NASA measured it."""
import sys, os, numpy as np
A = dict(a.split("=", 1) for a in sys.argv[3:]); IN, OUT = sys.argv[1:3]; Q = float(A.get("coarse", 1)); os.makedirs(OUT, exist_ok=True)
EX, EY, EZ = 1.65, -9.75, 5.35                     # the camera, as in src/world/world.gd (y here is -z there)
R = np.random.default_rng(15); F = np.float32; NEAR, FAR, SIDE = 5.4, 60., 2.2
STALL, STAGE = (-7., 13., -3., 5.5), (-11.8, 7.2, 11.8, 23.5)      # left, right, front, back: here the ground is level, because the game puts things on it
LANDER, ROVER, GREEN = (-15.5, 24.), (-7.6, 6.6), (20.7, 20.4)

# ------------------------------------------------------------------ noise
_G = np.random.default_rng(99).random((256, 256)).astype(F)
def vnoise(x, y):
    a, b = np.floor(x), np.floor(y); u, v = (x - a).astype(F), (y - b).astype(F); a, b = a.astype(np.int32) & 255, b.astype(np.int32) & 255; c, d = (a + 1) & 255, (b + 1) & 255; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (_G[a, b] * (1 - u) + _G[c, b] * u) * (1 - v) + (_G[a, d] * (1 - u) + _G[c, d] * u) * v
def fbm(x, y, o=4):
    s, a, t = 0., .5, 0.
    for i in range(o): s = s + a * vnoise(x + 17.3 * i, y - 9.1 * i); t += a; a *= .5; x, y = x * 2.03, y * 2.03
    return s / t
def step(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def inside(x, y, r, soft): return step(x, r[0] - soft, r[0]) * step(-x, -r[1] - soft, -r[1]) * step(y, r[2] - soft, r[2]) * step(-y, -r[3] - soft, -r[3])
def sample(T, u, v):                               # a picture that repeats, between its dots; u, v in dots
    h, w = T.shape; a, b = np.floor(u), np.floor(v); fu, fv = (u - a).astype(F), (v - b).astype(F); a, b = a.astype(np.int32) % w, b.astype(np.int32) % h; c, d = (a + 1) % w, (b + 1) % h
    return (T[b, a] * (1 - fu) + T[b, c] * fu) * (1 - fv) + (T[d, a] * (1 - fu) + T[d, c] * fu) * fv
def scan(n): return np.load("%s/np/%s.npy" % (IN, n), mmap_mode="r").astype(F)

# ------------------------------------------------------------------ the grid, and what is pressed into it
def grid(y0, y1, fine, most, cols):
    Y = [y0]
    while Y[-1] < y1: Y.append(Y[-1] + min(max(.004, fine * Y[-1] ** 2 / EZ), most * Y[-1]) * Q)
    Y = np.array(Y); s = np.linspace(-SIDE, SIDE, int(cols / Q)); return Y, s, (EX + Y[:, None] * s).astype(F), np.broadcast_to((EY + Y)[:, None], (len(Y), len(s))).astype(F)
def window(Y, s, x, y, r):                         # the rows and columns round a spot
    a, b = np.searchsorted(Y, [y - EY - r, y - EY + r]); d0, d1 = max(y - EY - r, Y[0]), max(y - EY + r, Y[0]); lo = min((x - r - EX) / d0, (x - r - EX) / d1); hi = max((x + r - EX) / d0, (x + r - EX) / d1); c, d = np.searchsorted(s, [lo, hi]); return slice(a, b), slice(c, d)
def crater(Z, X, YY, Y, s, x, y, D, f):            # D across, f how fresh: young ones are deep and have a rim, old ones are shallow dents
    w = window(Y, s, x, y, D * 1.35); p = X[w]
    if p.size < 6: return
    r = np.hypot(p - x, YY[w] - y) / (D / 2); wob = 1 + .10 * (vnoise(p / D * 3 + x, YY[w] / D * 3 + y) - .5); r = r * wob; k = np.minimum(r, 1.)
    bowl = -.19 * D * f * (1 - k * k) ** (1.2 + .9 * (1 - f)); rim = .040 * D * f * np.exp(-((r - 1) / np.where(r < 1, .20, .42)) ** 2); Z[w] += (bowl + rim * step(-r, -2.7, -2.0)).astype(F)
def craters(Z, X, YY, Y, s, bands):
    for y0, y1, d0, d1 in bands:
        n = int(.085 * (y1 - y0) * SIDE * (y0 + y1) * (d0 ** -2 - d1 ** -2)); g = np.random.default_rng(int(y0)); yy = np.sqrt(g.uniform(y0 ** 2, y1 ** 2, n)); xx = EX + yy * g.uniform(-SIDE, SIDE, n); D = (d0 ** -2 - g.random(n) * (d0 ** -2 - d1 ** -2)) ** -.5; fr = .13 + .87 * g.random(n) ** 2.6; yy += EY
        for a, b, d, f in zip(xx, yy, D, fr):
            near = max(inside(a, b, q, d * .9 + .4) for q in (STALL, STAGE)); green = np.hypot(a - GREEN[0], (b - GREEN[1]) * 1.6) < 8 + d
            if (near > 0 and d > .34) or (green and d > .8) or (np.hypot(a - LANDER[0], b - LANDER[1]) < 6 + d and d > .8): continue
            crater(Z, X, YY, Y, s, a, b, d, f)
HERO = [(17.6, 7.5, 4.6, .6), (-26., 12.5, 9., .55), (31., 6., 8.5, .75), (8.4, 7.8, 1.5, .85), (-13.4, 7.6, 2.6, .7), (-3.6, 9.2, .8, .9), (4.2, 8.4, 1.1, .6), (2., 34., 11., .6), (-14., 58., 16., .8), (44., 36., 19., .7), (14., 62., 24., .65), (-12., 90., 34., .7)]

def spline(P, n=.25):                              # a smooth way through the points, a dot every n metres
    P = np.array(P, float); K = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(K) - 2): t = np.linspace(0, 1, 40, endpoint=False)[:, None]; a, b, c, d = K[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    q = np.vstack(o + [P[-1:]]); l = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; u = np.linspace(0, l[-1], max(2, int(l[-1] / n) + 1)); return np.stack([np.interp(u, l, q[:, 0]), np.interp(u, l, q[:, 1])], 1)
def press(H, W, X, YY, Y, s, path, tex, dot, half, centre=None, shift=0., start=0., size=1.):
    """Lays a strip of a scan along a way. H collects its height, W how much it counts. `dot`: metres per dot, `half`: half its width."""
    d = np.gradient(path, axis=0); d /= np.hypot(*d.T)[:, None]; P = path + np.stack([d[:, 1], -d[:, 0]], 1) * shift; at = start; c = tex.shape[1] / 2 if centre is None else centre
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; L = np.hypot(*(b - a)); m = (a + b) / 2; w = window(Y, s, m[0], m[1], half + L); x = X[w]
        if x.size == 0: at += L; continue
        t = (b - a) / L; px, py = x - a[0], YY[w] - a[1]; al = px * t[0] + py * t[1]; ac = px * t[1] - py * t[0]; k = (al >= -.02) & (al < L + .02) & (np.abs(ac) < half)
        if k.any(): u = step(-np.abs(ac[k]), -half, -half * .72); g = u >= W[w][k]; hh, ww = H[w], W[w]; j = np.where(k); j = (j[0][g], j[1][g]); hh[j] = sample(tex, ac[k][g] / dot / size + c, -(al[k][g] + at) / dot / size) * size; ww[j] = u[g]
        at += L

def big(X, YY):                                    # slow swells of the plain, none where the stall and the stage stand
    lvl = np.maximum(np.maximum(inside(X, YY, STALL, 4.), inside(X, YY, STAGE, 5.)), .85 * step(-np.hypot(X - LANDER[0], YY - LANDER[1]), -11, -6)); lvl = np.maximum(lvl, .85 * step(-np.hypot(X - GREEN[0], (YY - GREEN[1]) * 1.5), -13, -8)); d = YY - EY
    z = (fbm(X / 23 + 40, YY / 23 + 7, 3) - .5) * 1.5 + (fbm(X / 6 + 4, YY / 6 + 70, 3) - .5) * .30; z = z * (1 - lvl) * step(d, 6, 26) + (fbm(X / 210 + 3, YY / 210 + 5, 3) - .5) * 9. * step(d, 90, 420); return z.astype(F), lvl

def near():
    Y, s, X, YY = grid(NEAR, FAR, .00062, .0065, 4300); print("near", X.shape, flush=True); Z, lvl = big(X, YY); craters(Z, X, YY, Y, s, [(NEAR, 15, .10, .9), (15, 26, .16, 4), (26, FAR + 10, .40, 9)])
    for h in HERO: crater(Z, X, YY, Y, s, *h)
    # soil: four scans, each turned and laid differently, so that nothing repeats
    soil = np.zeros_like(Z); wt = np.zeros_like(Z); d = YY - EY
    for i, (n, w, a) in enumerate([("moon_01", 3.1, .3), ("moon_02", 3.1, 1.9), ("moon_meteor_01", 3.2, 2.7), ("moon_meteor_02", 3.2, 4.1), ("moon_01", 4.3, 5.2)]):
        t = scan(n); k = t.shape[1] / w; c, q = np.cos(a), np.sin(a); m = np.maximum(vnoise(X / 1.7 + 31 * i, YY / 1.7 - 13 * i) - .32, 0) ** 2 + 1e-4; warp = vnoise(X / 5 + i, YY / 5) * .5; soil += m * sample(t, ((X + warp) * c + YY * q) * k + i * 700, (-X * q + YY * c) * k + i * 300) * (w / 3.1); wt += m
    soil = soil / wt * 1.75 * step(-d, -FAR, -40)
    # feet and wheels
    H, W = np.zeros_like(Z), np.zeros_like(Z); foot, busy = scan("moon_footprints_02"), scan("moon_footprints_01"); g = np.random.default_rng(4); fd, bd = 1.55 / foot.shape[1], 1.55 / busy.shape[1]
    G = (Y, s)
    for k in range(150):                            # people wander about: near the stall, round the stage, by the rover, the lander and the greenhouse
        c, r = [((4., 3.), (8., 3.)), ((-1., 9.5), (7., 2.)), (ROVER, (2.6, 2.)), (LANDER, (6.5, 5.)), ((13., 12.), (5., 4.)), ((8., 1.), (5., 3.))][k % 6]; p = np.array(c) + g.normal(0, .55, 2) * r; a = g.uniform(0, 2 * np.pi); l = g.uniform(1.5, 5.5); q = p + np.array([np.cos(a), np.sin(a)]) * l; m = (p + q) / 2 + g.normal(0, .3, 2)
        press(H, W, X, YY, *G, spline([p, m, q]), foot, fd, .34, shift=0, start=g.uniform(0, 3), size=1.)
    for p in ([(-3.6, 1.2), (-5., 3.6), (-6.4, 5.4)], [(-8.6, 8.2), (-11., 13.), (-13.2, 19.)], [(13., 16.5), (12.2, 11.2), (9.6, 6.4), (6.2, 3.0), (3.4, 1.6)], [(-2., 11.6), (-.4, 7.), (1.2, 1.4)], [(3.4, 11.5), (8., 13.2), (12.4, 16.)]): press(H, W, X, YY, *G, spline(p), foot, fd, .40, start=g.uniform(0, 3))
    for p in ([(24., 12.), (17.5, 7.6), (14.2, 5.2), (11.1, 2.9), (9.1, .8), (6.7, -1.1), (5., -1.6)], [(15., 5.9), (12.2, 3.8), (10., 1.9), (7.6, .4)]): press(H, W, X, YY, *G, spline(p), busy, bd, .70, start=g.uniform(0, 3))
    trod = np.clip(.30 - H * 42., 0, 1) * W; rut = np.zeros_like(Z)
    for j, (p, tr) in enumerate([(WAYS[2], 4), (WAYS[1], 3), (WAYS[0], 1)]):
        t = scan("moon_track_0%d" % tr); w = 2. / t.shape[1]; e = np.abs(np.diff(t, axis=0)).mean(0); e = np.convolve(e, np.ones(61) / 61, "same"); e = np.maximum(e - np.median(e), 0); mid = float((e * np.arange(len(e))).sum() / e.sum()); q = spline(p)
        for side in (-.915, .915): press(H, W, X, YY, *G, q, t, w, .27, centre=mid, shift=side, start=j * .7, size=.78)
    dig = np.zeros_like(Z); wdig = np.zeros_like(Z); lo = np.zeros((4, 512), F); u = np.linspace(-1, 1, 512); lo[:] = -.020 * np.exp(-(u / .42) ** 6) + .011 * np.exp(-((np.abs(u) - .62) / .15) ** 2)
    for p in WAYS:
        for side in (-.915, .915): press(dig, wdig, X, YY, *G, spline(p), lo, .54 / 512, .27, shift=side)
    Z += soil * (1 - .75 * W) + H * W * 1.25 + dig; many = np.maximum.reduce([np.exp(-(((X - a) / c) ** 2 + ((YY - b) / d) ** 2)) for a, b, c, d in ((9., 2., 6., 3.), (-1., 9.5, 8., 2.6), (ROVER[0], ROVER[1], 3., 2.4), (LANDER[0], LANDER[1], 6., 5.), (13., 12., 5., 3.5))]); trod = np.maximum(trod, .55 * W) * .75 + .45 * many * (.35 + .65 * fbm(X / 1.3, YY / 1.3, 4)); np.save(OUT + "/near.npy", np.stack([X, YY, Z, trod]).astype(F)); print("near", float(Z.min()), float(Z.max()), flush=True)
WAYS = [[(9., 10.7), (4., 10.2), (0., 9.9), (-4.4, 8.6), ROVER, (-9.6, 5.3)], [(100., 47.), (60., 28.), (34., 13.4), (24., 11.4), (16., 11.3), (10.5, 10.9), (5., 10.4), (0., 10.4), (-5., 10.5), (-10., 10.9), (-15.4, 13.), (-21., 19.5), (-25., 29.), (-36., 38.), (-60., 44.), (-108., 52.)], [(5., 10.6), (-2., 10.7), (-9., 11.2), (-14.6, 13.4), (-20.4, 20.6), (-25.4, 31.), (-34., 44.), (-52., 76.)]]

# ------------------------------------------------------------------ far away
def hadley(x, y, at, turn, wide, tall):            # x, y in metres; wide: metres the map covers here
    h = scan("hadley"); k = np.ones(5) / 5
    for ax in (0, 1): h = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 2, mode="edge"), k, "valid"), ax, h)
    h = np.maximum(h - np.percentile(h[:300, 350:], 60) - .6, 0); h /= h.max(); n = h.shape[0]; c, q = np.cos(turn), np.sin(turn); u, v = x - at[0], y - at[1]; a, b = (u * c - v * q) / wide + .5, (u * q + v * c) / wide + .5
    refl = lambda t: 1 - np.abs(1 - np.mod(t, 2.)); fade = step(-np.hypot(a - .5, b - .5), -.95, -.55); return sample(h, np.clip(refl(a), 0, .998) * (n - 1), np.clip(refl(b), 0, .998) * (n - 1)) * fade * tall
def far():
    Y, s, X, YY = grid(FAR - 2, 52000., .0009, .0048, 2400); print("far", X.shape, flush=True); Z, _ = big(X, YY); d = (YY - EY).astype(np.float64)
    craters(Z, X, YY, Y, s, [(FAR - 10, 220, 1.4, 32), (220, 1100, 6, 110), (1100, 9000, 34, 600), (9000, 36000, 300, 2600)])
    for h in HERO: crater(Z, X, YY, Y, s, *h)
    m = hadley(X, YY, (-13500., 26000.), .55, 30000., 3900.) + hadley(X, YY, (19500., 31000.), 2.5, 26000., 3000.); low = np.maximum(fbm(X / 5200 + 9, YY / 5200 + 2, 5) - .47, 0) * 2600 * step(d, 15000, 30000); up = np.maximum(m, low)
    rough = (fbm(X / 900, YY / 900, 5) - .5) * 260 + (fbm(X / 170 + 5, YY / 170, 4) - .5) * 46; Z += (up + rough * step(up, 20, 500)).astype(F) - (d * d / (2 * 1737400.)).astype(F); np.save(OUT + "/far.npy", np.stack([X, YY, Z, np.zeros_like(Z)]).astype(F)); v = np.degrees(np.arctan2(Z - EZ, d)).max(0); print("horizon, degrees, left to right", np.round(v[::max(1, len(v) // 24)], 1), flush=True)

if __name__ == "__main__":
    from multiprocessing import Process
    W_ = [Process(target=f) for f in (near, far)]; [p.start() for p in W_]; [p.join() for p in W_]
    if any(p.exitcode for p in W_): sys.exit(1)
    if "way" in A:                                  # the drive that src/world/moon_base.gd follows: a point every metre, and the ground under the wheels on either side
        G = [np.load("%s/%s.npy" % (OUT, n), mmap_mode="r") for n in ("near", "far")]; Y = [g[1][:, 0] - EY for g in G]; s = [(g[0][0] - EX) / y[0] for g, y in zip(G, Y)]
        def at(x, y): d = y - EY; k = int(d >= FAR - 1); i = np.clip(np.searchsorted(Y[k], d), 0, len(Y[k]) - 1); j = np.clip(np.searchsorted(s[k], (x - EX) / d), 0, len(s[k]) - 1); q = 3 if k == 0 else 1; return float(np.median(G[k][2][max(0, i - q):i + q + 1, max(0, j - q * 3):j + q * 3 + 1]))
        P = spline(WAYS[1], 1.); d = np.gradient(P, axis=0); d /= np.hypot(*d.T)[:, None]; H = np.array([[at(*(p + np.array([t[1], -t[0]]) * o * .915)) for o in (-1, 1)] for p, t in zip(P, d)])
        with open(A["way"], "w") as f: f.write("class_name MoonWay\n## Written by tools/moon_ground.py: the way the rover takes across the Moon, a point every metre: x, z, how high the ground is under its left and its right wheels.\nconst WAY: PackedVector4Array = [%s]\n" % ", ".join("Vector4(%.2f, %.2f, %.3f, %.3f)" % (p[0], -p[1], *h) for p, h in zip(P, H)))
